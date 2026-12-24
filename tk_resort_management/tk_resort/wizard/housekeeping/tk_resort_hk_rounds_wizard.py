# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from markupsafe import Markup, escape

from odoo import api, fields, models


class TkResortHkRoundsWizard(models.TransientModel):
    _name = 'tk.resort.hk.rounds.wizard'
    _description = 'Plan the Housekeeping Rounds'

    property_id = fields.Many2one('tk.resort.property', required=True,
                                  default=lambda self: self.env['tk.resort.property'].search([], limit=1))
    date = fields.Date(related='property_id.business_date')
    user_ids = fields.Many2many('res.users', string='On Duty Today', domain="['|', ('share', '=', False), ('tk_hk_portal', '=', True)]",
                                compute='_compute_user_ids', store=True, readonly=False)
    shift_minutes = fields.Integer(string='Minutes per Shift', default=420,
                                   help="Cleaning time in a shift; rounds longer than that are shown in red.")
    replan = fields.Boolean(string='Share Again What Is Given',
                            help="Tasks given already but not started are shared again. Otherwise only the tasks "
                                 "nobody has are given, on top of what everyone has.")
    preview = fields.Html(compute='_compute_preview', sanitize=False)

    @api.depends('property_id')
    def _compute_user_ids(self):
        for wizard in self:
            wizard.user_ids = self.env['tk.resort.hk.task']._tk_housekeepers(wizard.property_id) \
                if wizard.property_id else False

    @api.depends('property_id', 'user_ids', 'shift_minutes', 'replan')
    def _compute_preview(self):
        Task = self.env['tk.resort.hk.task']
        for wizard in self:
            if not wizard.property_id or not wizard.user_ids:
                wizard.preview = Markup('<p class="text-muted">%s</p>') % self.env._("Choose who is on duty.")
                continue
            plan = Task._tk_plan_rounds(wizard.property_id, wizard.date, wizard.user_ids._origin or wizard.user_ids,
                                        wizard.shift_minutes, wizard.replan, apply=False)
            rows = Markup('').join(Markup(
                '<tr class="%s"><td>%s</td><td class="text-end">%s</td><td class="text-end">%s</td>'
                '<td class="text-end">%s</td><td>%s</td></tr>') % (
                    'text-danger' if row['over'] else '', row['user'].name, row['tasks'], row['arrivals'],
                    self._tk_hours(row['minutes']), row['zones']) for row in plan)
            wizard.preview = Markup(
                '<table class="table table-sm mb-0"><thead><tr><th>%s</th><th class="text-end">%s</th>'
                '<th class="text-end">%s</th><th class="text-end">%s</th><th>%s</th></tr></thead><tbody>%s</tbody>'
                '</table>') % (self.env._("Housekeeper"), self.env._("Units"), self.env._("Arrivals"),
                               self.env._("Time"), self.env._("Zones"), rows)

    @api.model
    def _tk_hours(self, minutes):
        return escape(f"{minutes // 60}:{minutes % 60:02d}")

    def action_plan(self):
        self.ensure_one()
        plan = self.env['tk.resort.hk.task']._tk_plan_rounds(self.property_id, self.date, self.user_ids,
                                                            self.shift_minutes, self.replan)
        board = self.env['ir.actions.act_window']._for_xml_id('tk_resort.tk_resort_hk_task_action')
        board['context'] = {'search_default_today': 1, 'group_by': ['user_id']}
        over = [row['user'].name for row in plan if row['over']]
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {
                'title': self.env._("Rounds planned"),
                'message': self.env._("Longer than a shift: %(names)s", names=', '.join(over)) if over else
                self.env._("%(count)s rounds, balanced.", count=len(plan)),
                'type': 'warning' if over else 'success', 'sticky': False, 'next': board,
            },
        }
