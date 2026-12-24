# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models


class ProjectProject(models.Model):
    _inherit = 'project.project'

    tk_ai_report_count = fields.Integer(compute='_compute_tk_ai_report_count', string='AI Reports',
                                        groups='tk_gantt_neo.group_gantt_viewer')

    def _compute_tk_ai_report_count(self):
        counts = dict(self.env['tk.gantt.ai.report']._read_group(
            [('project_id', 'in', self.ids)], ['project_id'], ['__count']))
        for project in self:
            project.tk_ai_report_count = counts.get(project, 0)

    def action_tk_ai_ask(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_gantt_neo_ai.tk_gantt_ai_wizard_action')
        action['context'] = {'default_project_id': self.id}
        return action

    def action_tk_ai_reports(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_gantt_neo_ai.tk_gantt_ai_report_action')
        action.update(domain=[('project_id', '=', self.id)], name=_("AI Reports of %s", self.display_name))
        return action
