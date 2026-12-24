# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Reports: from templates (no provider), from a (scripted) model with grounding and the what-if
tool, follow-up questions, rights, exports."""
import json

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from ..models.providers import Reply, ToolCall
from .test_client import Scripted

from .common import AiGanttCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestReport(AiGanttCase):

    def model_answer(self, **values):
        return json.dumps(dict({
            'answer': 'B drives the finish [%s].' % self.ref(self.task_b), 'analytics': 'Three critical tasks.',
            'alerts': [], 'forecast': 'On time.', 'recommendations': []}, **values))

    def test_without_provider(self):
        Report = self.env['tk.gantt.ai.report'].with_user(self.user_planner)
        report = Report._tk_create_report(self.project, 'risk')
        self.assertFalse(report.ai_used)
        self.assertEqual((report.cost, report.state), (0.0, 'done'))
        content = report.content
        self.assertIn('2026-10-12 17:00', content['answer'])
        self.assertIn('Chance of finishing by 2026-10-16 23:59: 100 %', content['forecast'])
        self.assertTrue(content['recommendations'])
        html = str(report.html)
        self.assertIn('href="/odoo/project.task/%s"' % self.task_b.id, html, "references become links")
        self.assertNotIn('[T', html)

    def test_written_by_the_model(self):
        self.provider()
        simulate = ToolCall('c1', 'gantt_neo_simulate', {'changes': [
            {'kind': 'duration', 'task': self.ref(self.task_b), 'value': 5, 'predecessor': ''}]})
        Scripted.script = [
            Reply(stop='tool', tool_calls=[simulate], input_tokens=3000, output_tokens=150),
            Reply(text=self.model_answer(
                answer='B drives the finish [%s]; see also [T999999].' % self.ref(self.task_b),
                alerts=[{'severity': 'high', 'text': 'C is critical [%s].' % self.ref(self.task_c),
                         'refs': [self.ref(self.task_c), 'T999999']}]),
                input_tokens=4000, output_tokens=600, model='claude-opus-5-5'),
        ]
        report = self.env['tk.gantt.ai.report'].with_user(self.user_planner)._tk_create_report(
            self.project, 'question', 'What if B takes five days?')
        self.assertTrue(report.ai_used)
        self.assertEqual(report.model_code, 'claude-opus-5-5')
        self.assertAlmostEqual(report.cost, (7000 * 4 + 750 * 20) / 1e6)
        self.assertNotIn('T999999', report.content['answer'], "an invented reference is removed")
        self.assertEqual(report.content['alerts'][0]['refs'], [self.ref(self.task_c)])
        sent = Scripted.seen[0]
        self.assertIn('"%s"' % self.ref(self.task_b), sent['system'], "the facts go in the system prompt")
        self.assertIn('What if B takes five days?', sent['messages'][-1]['content'])
        self.assertEqual(sent['tools'][0]['name'], 'gantt_neo_simulate')
        self.assertIn('2026-10-14 17:00', Scripted.seen[1]['messages'][-1]['content'],
                      "the simulation's result went back to the model")
        usage = self.env['tk.ai.usage'].sudo().search([('res_model', '=', report._name), ('res_id', '=', report.id)])
        self.assertEqual((len(usage), set(usage.mapped('feature'))), (2, {'tk_gantt_neo_ai.report'}))

    def test_follow_up(self):
        self.provider()
        Scripted.script = [Reply(text=self.model_answer(), input_tokens=100, output_tokens=10)]
        report = self.env['tk.gantt.ai.report'].with_user(self.user_planner)._tk_create_report(self.project)
        Scripted.script = [Reply(text='Yes: C has no float [%s] [T42].' % self.ref(self.task_c), input_tokens=200,
                                 output_tokens=20)]
        report.next_question = 'Is C critical?'
        report.action_ask()
        self.assertFalse(report.next_question)
        history = report._tk_ai_history()
        self.assertEqual([message['role'] for message in history], ['user', 'assistant'])
        self.assertEqual(history[1]['content'], 'Yes: C has no float [%s] .' % self.ref(self.task_c))
        self.assertEqual(Scripted.seen[-1]['messages'][-1], {'role': 'user', 'content': 'Is C critical?'})
        self.assertIn('Is C critical?', str(report.tk_ai_conversation))
        self.assertAlmostEqual(report.cost, (300 * 4 + 30 * 20) / 1e6)

    def test_rights(self):
        with self.assertRaises(AccessError):
            self.env['tk.gantt.ai.report'].with_user(self.user_viewer)._tk_create_report(self.project)
        report = self.env['tk.gantt.ai.report'].with_user(self.user_planner)._tk_create_report(self.project)
        self.assertTrue(report.with_user(self.user_viewer).html, "viewers read the reports")
        with self.assertRaises(UserError):
            report.with_user(self.user_planner)._tk_ask('Anything?')  # no provider is ready
        wizard = self.env['tk.gantt.ai.wizard'].with_user(self.user_planner).create({'project_id': self.project.id})
        self.assertFalse(wizard.ai_ready)
        self.assertIn('templates', str(wizard.preview))
        self.provider()
        wizard = self.env['tk.gantt.ai.wizard'].with_user(self.user_planner).create({'project_id': self.project.id})
        self.assertIn('Claude Opus 5.5', str(wizard.preview), "the estimate names the model")
        Scripted.script = [Reply(text=self.model_answer(), input_tokens=100, output_tokens=10)]
        action = wizard.action_run()
        self.assertEqual(action['res_model'], 'tk.gantt.ai.report')

    def test_exports(self):
        report = self.env['tk.gantt.ai.report'].with_user(self.user_planner)._tk_create_report(self.project)
        markdown = report._tk_markdown()
        self.assertTrue(markdown.startswith('# '))
        self.assertIn('## Forecast', markdown)
        self.assertNotIn('[T', markdown, "references become names")
        xlsx = report.action_export_xlsx()
        attachment = self.env['ir.attachment'].browse(int(xlsx['url'].split('/')[3].split('?')[0]))
        self.assertTrue(attachment.raw.content.startswith(b'PK'))
        self.render_pdf_offline()
        pdf, kind = self.env['ir.actions.report'].with_context(force_report_rendering=True)._render_qweb_pdf(
            'tk_gantt_neo_ai.action_report_ai_report', report.ids)
        self.assertEqual(kind, 'pdf')
        self.assertTrue(pdf.startswith(b'%PDF'))

    def test_prompts_are_records(self):
        prompts = self.env['tk.ai.prompt'].search([('app', '=', 'tk_gantt_neo_ai')])
        self.assertEqual(set(prompts.mapped('code')), {'tk_gantt_neo_ai.report', 'tk_gantt_neo_ai.chat'})
        self.assertIn('{facts}', prompts.filtered(lambda prompt: prompt.code.endswith('report')).system)
