# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, models


class TkGanttAiDemo(models.AbstractModel):
    _name = 'tk.gantt.ai.demo'
    _description = 'Gantt Master AI Demo Data'

    @api.model
    def _load_demo(self):
        """A status report and a risk analysis of the demo tower, written from the figures (no AI provider
        has a key on a fresh database: no cost, nothing sent anywhere)."""
        tower = self.env.ref('tk_gantt_neo.demo_project_tower', raise_if_not_found=False)
        Report = self.env['tk.gantt.ai.report']
        if not tower or Report.search_count([('project_id', '=', tower.id)]):
            return
        manager = self.env.ref('tk_gantt_neo.demo_user_aarav', raise_if_not_found=False)
        for kind in ('status', 'risk'):
            (Report.with_user(manager) if manager else Report)._tk_create_report(tower, kind)
