# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import formatLang

from ..models.tk_gantt_ai_report import KINDS, SIMULATE_TOOL


class TkGanttAiWizard(models.TransientModel):
    """Ask the AI about a project: what it will cost (estimated) and where the budget stands, first."""
    _name = 'tk.gantt.ai.wizard'
    _description = 'Gantt Master: Ask the AI'

    project_id = fields.Many2one('project.project', string='Project', required=True)
    kind = fields.Selection(KINDS, string='Report', required=True, default='status')
    question = fields.Text()
    ai_ready = fields.Boolean(string='AI Ready', compute='_compute_preview')
    preview = fields.Html(compute='_compute_preview', sanitize=False)

    @api.depends('project_id', 'kind', 'question')
    def _compute_preview(self):
        Client = self.env['tk.ai.client']
        # dollars with four decimals under a dollar: a report often costs a few cents
        money = lambda amount: '%s USD' % formatLang(self.env, amount, digits=4 if 0 < amount < 1 else 2)
        for wizard in self:
            wizard.ai_ready = Client._tk_available()
            if not wizard.project_id:
                wizard.preview = False
                continue
            if not wizard.ai_ready:
                wizard.preview = Markup('<div class="alert alert-info mb-0">%s</div>') % _(
                    "No AI provider is ready: the report is written from the figures by templates, at no cost. "
                    "An administrator adds an API key in Settings > TechKhedut AI > Providers.")
                continue
            facts = self.env['tk.gantt.ai.analytics']._tk_facts(wizard.project_id, with_risk=False)
            values = {'facts': json.dumps(facts, ensure_ascii=False, default=str) + ' ' * 1500,  # room for the risk
                      'kind_instructions': '', 'question': wizard.question or _("Write the report."),
                      'language': '', 'today': ''}
            preview = Client._tk_preview(prompt_code='tk_gantt_neo_ai.report', values=values, tools=[SIMULATE_TOOL],
                                         rounds=2 if wizard.kind == 'question' else 1)
            lines = [_("%(model)s (%(provider)s): about %(typical)s, at most %(max)s.", model=preview['model'],
                       provider=preview['provider'], typical=money(preview['typical']), max=money(preview['max']))]
            budget = preview['budget']
            if budget:
                lines.append(_("This month: %(spent)s spent of %(limit)s.", spent=money(budget['spent']),
                               limit=money(budget['limit'])))
            kind = 'warning' if not preview['allowed'] or (budget and budget['warn']) else 'light'
            if not preview['allowed']:
                lines.append(_("Over the budget: the request will be refused."))
            wizard.preview = Markup('<div class="alert alert-%s mb-0">%s</div>') % (
                kind, Markup('<br/>').join(lines))

    def action_run(self):
        self.ensure_one()
        if self.kind == 'question' and not (self.question or '').strip():
            raise UserError(_("Type your question."))
        report = self.env['tk.gantt.ai.report']._tk_create_report(self.project_id, self.kind, self.question)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'tk.gantt.ai.report',
            'res_id': report.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }
