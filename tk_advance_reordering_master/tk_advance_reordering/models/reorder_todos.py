# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""To-dos for the buyer: every night, a class A or B product that will run out before a delivery could arrive gets one
"Order or move today" to-do; it is removed on its own once the product is safe again."""
from odoo import _, api, fields, models

TODO = 'tk_advance_reordering.mail_activity_runs_out'


class TkReorderProfileTodos(models.Model):
    _name = 'tk.reorder.profile'
    _inherit = ['tk.reorder.profile', 'mail.thread', 'mail.activity.mixin']

    @api.model
    def _tk_schedule_todos(self, company):
        type_id = self.env.ref(TODO).id
        # switched off: no to-do is left behind either
        risky = self.search([('company_id', '=', company.id), ('runs_out_first', '=', True),
                             ('abc_class', 'in', ('A', 'B'))]) if company.tk_reorder_todos else self.browse()
        # products that are safe again lose their to-do
        safe = self.search([('company_id', '=', company.id), ('id', 'not in', risky.ids),
                            ('activity_ids.activity_type_id', '=', type_id)])
        safe.activity_unlink([TODO])
        if not company.tk_reorder_todos:
            return 0
        made = 0
        for profile in risky.filtered(lambda p: type_id not in p.activity_ids.activity_type_id.ids):
            user = company.tk_reorder_todo_user_id or profile.product_id.responsible_id
            if not user:
                continue
            profile.activity_schedule(
                TODO, date_deadline=fields.Date.context_today(self), user_id=user.id,
                summary=_("%(product)s runs out in %(days)s days, delivery takes %(lead)s days",
                          product=profile.product_id.display_name, days=profile.days_left, lead=profile.lead_days),
                note=profile.why or '')
            made += 1
        return made
