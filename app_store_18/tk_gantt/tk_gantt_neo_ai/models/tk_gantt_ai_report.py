# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""An AI analysis of a project, kept (plan 7): the facts frozen when it was written, the
sections the model wrote from them, what it cost, and the follow-up conversation.

Grounding: the model gets the facts with references ([T12], [R4]) and must cite them; a
reference that is not in the facts is removed before anything is shown. Without an AI
provider the same sections are written from the facts by templates.
"""
import base64
import io
import json
import re

from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

REFERENCE = re.compile(r'\[([TR]\d+)\]')
KINDS = [
    ('status', 'Status Report'),
    ('risk', 'Risk Analysis'),
    ('delay', 'Delay Narrative'),
    ('question', 'Question'),
]
SECTIONS_SCHEMA = {
    'type': 'object',
    'properties': {
        'answer': {'type': 'string'},
        'analytics': {'type': 'string'},
        'alerts': {'type': 'array', 'items': {
            'type': 'object',
            'properties': {
                'severity': {'type': 'string', 'enum': ['high', 'medium', 'low']},
                'text': {'type': 'string'},
                'refs': {'type': 'array', 'items': {'type': 'string'}},
            },
            'required': ['severity', 'text', 'refs'], 'additionalProperties': False}},
        'forecast': {'type': 'string'},
        'recommendations': {'type': 'array', 'items': {
            'type': 'object',
            'properties': {'text': {'type': 'string'}, 'refs': {'type': 'array', 'items': {'type': 'string'}}},
            'required': ['text', 'refs'], 'additionalProperties': False}},
    },
    'required': ['answer', 'analytics', 'alerts', 'forecast', 'recommendations'],
    'additionalProperties': False,
}
SIMULATE_TOOL = {
    'name': 'gantt_neo_simulate',
    'description': (
        "Recompute this project's schedule with changes, without saving anything, and get the finish before "
        "and after and the new critical path. Use it for every what-if question instead of estimating. "
        "Kinds: duration (the task lasts `value` working days), add_people (`value` more people on the task, "
        "or on every task under a summary task: the work is shared, durations shrink), delay (the task "
        "starts `value` working days later), remove_link (no more link from `predecessor` to the task; "
        "`value` 0). `predecessor` is empty except for remove_link."),
    'parameters': {
        'type': 'object',
        'properties': {'changes': {'type': 'array', 'items': {
            'type': 'object',
            'properties': {
                'kind': {'type': 'string', 'enum': ['duration', 'add_people', 'delay', 'remove_link']},
                'task': {'type': 'string', 'description': "The task's reference, e.g. T12"},
                'value': {'type': 'number'},
                'predecessor': {'type': 'string'},
            },
            'required': ['kind', 'task', 'value', 'predecessor'], 'additionalProperties': False}}},
        'required': ['changes'], 'additionalProperties': False,
    },
}
KIND_INSTRUCTIONS = {
    'status': "Write a status report: where the project stands against its plan and deadline, what drives "
              "the finish date, and what needs attention this week.",
    'risk': "Analyse the schedule risk: the chance of meeting the target (risk.on_time_percent), what drives "
            "it (risk.drivers, near-critical and negative-float tasks), and how to reduce it.",
    'delay': "Draft a delay narrative for a claim, in 'answer': from the baseline to today, in date order, which "
             "recorded events moved dates and by how many working days (delay.events), who made them, and the "
             "resulting slip. Neutral and factual: it is a draft for review.",
    'question': "Answer the user's question first and fully, in 'answer'; keep the other sections short and "
                "about what bears on the question.",
}


class TkGanttAiReport(models.Model):
    _name = 'tk.gantt.ai.report'
    _inherit = ['tk.ai.thread.mixin']
    _description = 'Gantt Master AI Report'
    _order = 'id desc'

    name = fields.Char(required=True)
    project_id = fields.Many2one('project.project', string='Project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    user_id = fields.Many2one('res.users', string='Asked By', default=lambda self: self.env.user, readonly=True)
    kind = fields.Selection(KINDS, string='Kind', required=True, default='status')
    question = fields.Text()
    state = fields.Selection([('draft', 'Draft'), ('done', 'Done')], default='draft', required=True, readonly=True)
    facts = fields.Json(readonly=True, copy=False)
    content = fields.Json(readonly=True, copy=False)
    html = fields.Html(string='Report', compute='_compute_html', sanitize=False)
    ai_used = fields.Boolean(string='Written by AI', readonly=True,
                             help="Off: written from the figures by templates (no AI provider was ready).")
    model_code = fields.Char(string='Model', readonly=True)
    tokens = fields.Integer(readonly=True)
    cost = fields.Float(string='Cost (USD)', digits=(12, 4), readonly=True)
    next_question = fields.Text(string='Ask', copy=False)

    # ------------------------------------------------------------------
    # access: the reports of the projects you may open in Gantt Master; planners run them
    # ------------------------------------------------------------------

    def _tk_check_planner(self):
        if not self.env.user.has_group('tk_gantt_neo.group_gantt_planner'):
            raise AccessError(_("You need Gantt Master Planner rights to ask the AI (it has a cost)."))

    @api.model
    def _tk_project(self, project_id):
        self.env['tk.gantt.payload']._tk_check_viewer()
        project = self.env['project.project'].search([('id', '=', project_id)])
        if not project:
            raise AccessError(_("You cannot open this project in Gantt Master."))
        return project

    # ------------------------------------------------------------------
    # writing the report
    # ------------------------------------------------------------------

    @api.model
    def _tk_create_report(self, project, kind='status', question=False):
        self._tk_check_planner()
        project = self._tk_project(project.id)
        label = dict(self._fields['kind']._description_selection(self.env))[kind]
        report = self.create({
            'name': _("%(kind)s – %(project)s – %(date)s", kind=label, project=project.display_name,
                      date=fields.Date.to_string(fields.Date.context_today(self))),
            'project_id': project.id, 'kind': kind, 'question': question or False,
        })
        report._tk_generate()
        return report

    def _tk_all_facts(self):
        self.ensure_one()
        Analytics = self.env['tk.gantt.ai.analytics']
        facts = Analytics._tk_facts(self.project_id)
        if self.kind == 'delay':
            facts['delay'] = Analytics._tk_delay_facts(self.project_id)
            for event in facts['delay']['events']:
                if event['ref'] and event['ref'] not in facts['records']:
                    facts['records'][event['ref']] = {'model': 'project.task', 'id': int(event['ref'][1:]),
                                                      'name': event['task']}
        return facts

    def _tk_generate(self):
        """Facts, then the sections: written by the model when a provider is ready, else by templates."""
        self.ensure_one()
        facts = self._tk_all_facts()
        Client = self.env['tk.ai.client']
        values = {'facts': facts, 'state': 'done', 'ai_used': False, 'model_code': False, 'tokens': 0, 'cost': 0.0}
        if Client._tk_available():
            result = Client._tk_complete(
                feature='tk_gantt_neo_ai.report', prompt_code='tk_gantt_neo_ai.report', record=self,
                values=self._tk_prompt_values(facts), json_schema=SECTIONS_SCHEMA,
                tools=[SIMULATE_TOOL], tool_handler=self._tk_tool_handler())
            values.update(content=self._tk_grounded(result['json'], facts), ai_used=True,
                          model_code=result['model'], tokens=result['input_tokens'] + result['output_tokens'],
                          cost=result['cost'])
        else:
            values['content'] = self._tk_template_content(facts)
        self.write(values)
        return True

    def _tk_prompt_values(self, facts):
        self.ensure_one()
        lang = self.env['res.lang']._lang_get(self.env.lang or 'en_US')
        return {
            'facts': json.dumps(facts, ensure_ascii=False, default=str),
            'kind_instructions': KIND_INSTRUCTIONS[self.kind],
            'question': self.question or _("Write the report."),
            'language': lang.name if lang else 'English',
            'today': fields.Date.to_string(fields.Date.context_today(self)),
        }

    def _tk_tool_handler(self):
        project = self.project_id

        def handler(name, values):
            if name != 'gantt_neo_simulate':
                raise UserError(_("Unknown tool %s.", name))
            return self.env['tk.gantt.ai.analytics']._tk_simulate(project, values.get('changes') or [])
        return handler

    @api.model
    def _tk_grounded(self, content, facts):
        """The model's sections, with every reference not in the facts removed."""
        known = set(facts.get('records') or {})
        clean = lambda text: REFERENCE.sub(lambda match: match.group(0) if match.group(1) in known else '',
                                           text or '').replace('  ', ' ').strip()
        content = content or {}
        return {
            'answer': clean(content.get('answer')),
            'analytics': clean(content.get('analytics')),
            'forecast': clean(content.get('forecast')),
            'alerts': [{'severity': alert.get('severity') if alert.get('severity') in ('high', 'medium', 'low')
                        else 'medium', 'text': clean(alert.get('text')),
                        'refs': [ref for ref in alert.get('refs') or [] if ref in known]}
                       for alert in content.get('alerts') or [] if alert.get('text')],
            'recommendations': [{'text': clean(item.get('text')), 'refs': [ref for ref in item.get('refs') or []
                                                                            if ref in known]}
                                for item in content.get('recommendations') or [] if item.get('text')],
        }

    def _tk_template_content(self, facts):
        """The sections from the facts alone (no AI provider)."""
        project, progress, floats = facts['project'], facts['progress'], facts['float']
        risk = facts.get('risk') or {}
        answer = _("Planned finish %(finish)s. %(done)s %% of the work is done, %(planned)s %% was planned by the "
                   "status date (%(status)s).", finish=project['finish'] or '—', done=progress['percent_done'],
                   planned=progress['percent_planned'], status=project['status_date'] or '—')
        if project['baseline'] and project['slip_working_days'] is not None:
            answer += ' ' + _("Against the baseline “%(baseline)s”: %(slip)s working days.",
                              baseline=project['baseline'], slip=project['slip_working_days'])
        if self.kind == 'delay' and facts.get('delay'):
            delay = facts['delay']
            lines = [_("%(date)s: %(task)s, %(change)s moved %(shift)s working days (%(by)s).",
                       date=event['date'], task='[%s]' % event['ref'] if event['ref'] else event['task'],
                       change=event['change'], shift=event['shift_working_days'], by=event['by'] or event['source'])
                     for event in delay['events'][:20]]
            answer += '\n' + ('\n'.join(lines) if lines else _("No date change recorded since the baseline."))
        alerts = []
        for line in facts['negative_float'][:5]:
            alerts.append({'severity': 'high', 'refs': [line['ref']], 'text': _(
                "[%(ref)s] has %(days)s days of float: it already delays the finish.",
                ref=line['ref'], days=line['float_days'])})
        for line in facts['late_against_deadline'][:5]:
            alerts.append({'severity': 'high', 'refs': [line['ref']], 'text': _(
                "[%(ref)s] finishes %(finish)s, after its deadline.", ref=line['ref'], finish=line['finish'])})
        for line in facts['over_allocated'][:3]:
            alerts.append({'severity': 'medium', 'refs': [line['ref']], 'text': _(
                "[%(ref)s] is over-allocated by %(hours)s hours.", ref=line['ref'], hours=line['hours_over'])})
        if floats['near_critical']:
            alerts.append({'severity': 'medium', 'refs': [], 'text': _(
                "Near-critical tasks (up to %(days)s days of float): %(count)s.", count=floats['near_critical'],
                days=floats['near_critical_threshold_days'])})
        forecast = ''
        if risk:
            forecast = _("In %(runs)s simulations of the remaining work: half finish by %(p50)s, 80 %% by %(p80)s, "
                         "95 %% by %(p95)s.", runs=risk['runs'], p50=risk['p50_finish'], p80=risk['p80_finish'],
                         p95=risk['p95_finish'])
            if risk['on_time_percent'] is not None and risk.get('target_task'):
                forecast += ' ' + _("Chance that [%(ref)s] meets its deadline (%(date)s): %(percent)s %%.",
                                    ref=risk['target_task']['ref'], date=risk['target_date'],
                                    percent=risk['on_time_percent'])
            elif risk['on_time_percent'] is not None:
                forecast += ' ' + _("Chance of finishing by %(date)s: %(percent)s %%.", date=risk['target_date'],
                                    percent=risk['on_time_percent'])
        recommendations = [{'refs': [driver['ref']], 'text': _(
            "Watch [%(ref)s]: critical in %(percent)s %% of the simulations.", ref=driver['ref'],
            percent=driver['critical_in_percent_of_runs'])}
            for driver in risk.get('drivers', [])[:3]]
        analytics = _("Critical tasks: %(critical)s · near-critical: %(near)s · negative float: %(negative)s · "
                      "median float: %(median)s days.", critical=floats['critical'], near=floats['near_critical'],
                      negative=floats['negative'], median=floats['median_days'] if floats['median_days'] is not None
                      else '—')
        return {'answer': answer, 'analytics': analytics, 'alerts': alerts, 'forecast': forecast,
                'recommendations': recommendations}

    # ------------------------------------------------------------------
    # display
    # ------------------------------------------------------------------

    @api.depends('content', 'facts')
    def _compute_html(self):
        for report in self:
            if not report.content:
                report.html = False
                continue
            facts = report.facts or {}
            risk = facts.get('risk') or {}
            project = facts.get('project') or {}
            # whole sentences in the reader's language (a template would split them around the numbers)
            labels = {
                'chance': (_("Chance that %(task)s meets its deadline, %(date)s",
                             task=risk['target_task']['name'], date=risk.get('target_date'))
                           if risk.get('target_task') else
                           _("Chance of finishing by %s", risk.get('target_date') or '—')),
                'drivers': _("How often each task was critical in %(runs)s simulations of the remaining work "
                             "(worst case %(extra)s %% longer than planned).", runs=risk.get('runs', 0),
                             extra=risk.get('worst_case_extra_percent', 0)),
                'footer': (_("Written by %(model)s from the figures computed by Gantt Master. Status date %(date)s.",
                             model=report.model_code, date=project.get('status_date') or '—') if report.ai_used
                           else _("Written from the figures by Gantt Master (no AI provider was ready). "
                                  "Status date %s.", project.get('status_date') or '—')),
            }
            report.html = self.env['ir.qweb']._render('tk_gantt_neo_ai.ai_report_body', {
                'report': report, 'content': report.content, 'facts': facts, 'labels': labels,
                'text': report._tk_rich_text, 'chip': report._tk_chip,
            })

    def _tk_chip(self, ref):
        record = ((self.facts or {}).get('records') or {}).get(ref)
        if not record:
            return ''
        return Markup('<a class="o_tk_ai_chip" href="/odoo/%s/%s" data-ref="%s">%s</a>') % (
            record['model'], record['id'], ref, record['name'])

    def _tk_rich_text(self, text):
        """Escaped text, with its [T12] references as links and line breaks kept."""
        parts = []
        for line in (text or '').split('\n'):
            pieces, last = [], 0
            for match in REFERENCE.finditer(line):
                pieces.append(escape(line[last:match.start()]))
                pieces.append(self._tk_chip(match.group(1)) or escape(match.group(0)))
                last = match.end()
            pieces.append(escape(line[last:]))
            parts.append(Markup('').join(pieces))
        return Markup('<br/>').join(parts)

    # ------------------------------------------------------------------
    # follow-up questions
    # ------------------------------------------------------------------

    def action_ask(self):
        self.ensure_one()
        question = (self.next_question or '').strip()
        if not question:
            raise UserError(_("Type a question first."))
        self._tk_ask(question)
        self.next_question = False
        return True

    def _tk_ask(self, question):
        self.ensure_one()
        self._tk_check_planner()
        Client = self.env['tk.ai.client']
        if not Client._tk_available():
            raise UserError(_("No AI provider is ready: an administrator adds an API key in "
                              "Settings > TechKhedut AI > Providers."))
        values = self._tk_prompt_values(self.facts or {})
        history = self._tk_ai_history() + [{'role': 'user', 'content': question}]
        result = Client._tk_complete(
            feature='tk_gantt_neo_ai.chat', prompt_code='tk_gantt_neo_ai.chat', values=values, messages=history,
            tools=[SIMULATE_TOOL], tool_handler=self._tk_tool_handler(), record=self)
        answer = REFERENCE.sub(lambda match: match.group(0) if match.group(1) in (self.facts or {}).get(
            'records', {}) else '', result['text'] or '').strip()
        self._tk_ai_append('user', question)
        self._tk_ai_append('assistant', answer, cost=result['cost'], model_code=result['model'])
        self.write({'cost': self.cost + result['cost'],
                    'tokens': self.tokens + result['input_tokens'] + result['output_tokens']})
        return answer

    def action_regenerate(self):
        self.ensure_one()
        self._tk_check_planner()
        self._tk_generate()
        return True

    def action_open_gantt(self):
        self.ensure_one()
        return self.project_id.action_tk_open_gantt()

    # ------------------------------------------------------------------
    # exports
    # ------------------------------------------------------------------

    def _tk_markdown(self):
        self.ensure_one()
        content, facts = self.content or {}, self.facts or {}
        records = facts.get('records') or {}
        plain = lambda text: REFERENCE.sub(lambda match: records.get(match.group(1), {}).get('name', ''),
                                           text or '')
        lines = ['# %s' % self.name, '']
        lines += ['## %s' % _("Answer"), plain(content.get('answer')), '']
        lines += ['## %s' % _("Analytics"), plain(content.get('analytics')), '']
        if content.get('alerts'):
            lines += ['## %s' % _("Alerts")]
            lines += ['- **%s** %s' % (alert['severity'], plain(alert['text'])) for alert in content['alerts']]
            lines.append('')
        lines += ['## %s' % _("Forecast"), plain(content.get('forecast')), '']
        if content.get('recommendations'):
            lines += ['## %s' % _("Recommendations")]
            lines += ['- %s' % plain(item['text']) for item in content['recommendations']]
            lines.append('')
        lines += ['## %s' % _("Figures")]
        project, progress = facts.get('project') or {}, facts.get('progress') or {}
        for label, value in ((_("Status date"), project.get('status_date')), (_("Finish"), project.get('finish')),
                             (_("Deadline"), project.get('deadline')),
                             (_("Against baseline (working days)"), project.get('slip_working_days')),
                             (_("% done / planned"), '%s / %s' % (progress.get('percent_done'),
                                                                  progress.get('percent_planned')))):
            lines.append('- %s: %s' % (label, value if value not in (None, False) else '—'))
        for message in self._tk_ai_messages():
            lines += ['', '**%s**' % (_("Question") if message.role == 'user' else _("Answer")), message.content]
        return '\n'.join(lines) + '\n'

    def _tk_download(self, filename, data, mimetype):
        attachment = self.env['ir.attachment'].create({
            'name': filename, 'datas': base64.b64encode(data), 'mimetype': mimetype,
            'res_model': self._name, 'res_id': self.id,
        })
        return {'type': 'ir.actions.act_url', 'url': '/web/content/%s?download=true' % attachment.id,
                'target': 'self'}

    def _tk_filename(self, extension):
        stem = re.sub(r'[^\w\- ]+', '', self.name).strip().replace(' ', '_') or 'ai_report'
        return '%s.%s' % (stem, extension)

    def action_export_markdown(self):
        self.ensure_one()
        return self._tk_download(self._tk_filename('md'), self._tk_markdown().encode(), 'text/markdown')

    def action_export_xlsx(self):
        self.ensure_one()
        import xlsxwriter  # noqa: PLC0415 (only for exports)

        content, facts = self.content or {}, self.facts or {}
        records = facts.get('records') or {}
        plain = lambda text: REFERENCE.sub(lambda match: records.get(match.group(1), {}).get('name', ''),
                                           text or '')
        output = io.BytesIO()
        book = xlsxwriter.Workbook(output, {'in_memory': True})
        bold = book.add_format({'bold': True, 'bg_color': '#eaf4fc', 'border': 1})
        wrap = book.add_format({'text_wrap': True, 'valign': 'top'})
        sheet = book.add_worksheet(_("Report"))
        sheet.set_column(0, 0, 22)
        sheet.set_column(1, 1, 100)
        row = 0
        for label, text in ((_("Answer"), content.get('answer')), (_("Analytics"), content.get('analytics')),
                            (_("Forecast"), content.get('forecast'))):
            sheet.write(row, 0, label, bold)
            sheet.write(row, 1, plain(text), wrap)
            row += 1
        for alert in content.get('alerts') or []:
            sheet.write(row, 0, _("Alert (%s)", alert['severity']), bold)
            sheet.write(row, 1, plain(alert['text']), wrap)
            row += 1
        for item in content.get('recommendations') or []:
            sheet.write(row, 0, _("Recommendation"), bold)
            sheet.write(row, 1, plain(item['text']), wrap)
            row += 1
        figures = book.add_worksheet(_("Figures"))
        figures.set_column(0, 0, 30)
        figures.set_column(1, 1, 40)
        row = 0
        for group in ('project', 'progress', 'float', 'risk', 'earned_value'):
            for key, value in (facts.get(group) or {}).items():
                if isinstance(value, (list, dict)):
                    continue
                figures.write(row, 0, '%s.%s' % (group, key), bold)
                figures.write(row, 1, value if value is not None else '')
                row += 1
        tasks = book.add_worksheet(_("Records"))
        for column, header in enumerate((_("Reference"), _("Name"), _("Kind"))):
            tasks.write(0, column, header, bold)
        tasks.set_column(1, 1, 50)
        for index, (ref, record) in enumerate(sorted(records.items()), start=1):
            tasks.write_row(index, 0, (ref, record['name'], record['model']))
        book.close()
        return self._tk_download(self._tk_filename('xlsx'), output.getvalue(),
                                 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    def action_export_pdf(self):
        self.ensure_one()
        return self.env.ref('tk_gantt_neo_ai.action_report_ai_report').report_action(self)
