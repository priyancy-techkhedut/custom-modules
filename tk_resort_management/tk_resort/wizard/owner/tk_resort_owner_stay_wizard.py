# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models


class TkResortOwnerStayWizard(models.TransientModel):
    _name = 'tk.resort.owner.stay.wizard'
    _description = 'Book an Owner Stay'

    contract_id = fields.Many2one('tk.resort.owner.contract', required=True, readonly=True)
    unit_id = fields.Many2one('tk.resort.unit', required=True, domain="[('id', 'in', allowed_unit_ids)]")
    allowed_unit_ids = fields.Many2many(related='contract_id.unit_ids')
    date_from = fields.Date(string='Arrival', required=True)
    date_to = fields.Date(string='Departure', required=True)
    adults = fields.Integer(default=2, required=True)
    children = fields.Integer(default=0, required=True)
    note = fields.Text(string='Wishes')
    nights_left = fields.Char(compute='_compute_nights_left', string='Owner Nights')

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        contract = self.env['tk.resort.owner.contract'].browse(values.get('contract_id'))
        if contract:
            start = contract.property_id.business_date
            values.setdefault('unit_id', contract.unit_ids[:1].id)
            values.setdefault('date_from', start)
            values.setdefault('date_to', start + timedelta(days=3))
        return values

    @api.depends('contract_id', 'date_from')
    def _compute_nights_left(self):
        for wizard in self:
            contract = wizard.contract_id
            if not contract.owner_nights:
                wizard.nights_left = self.env._("No limit")
                continue
            year = (wizard.date_from or fields.Date.context_today(self)).year
            used = contract._tk_owner_nights_used(year)
            wizard.nights_left = self.env._("%(used)s of %(allowed)s used in %(year)s", used=used,
                                            allowed=contract.owner_nights, year=year)

    def action_book(self):
        self.ensure_one()
        stay = self.contract_id._tk_book_owner_stay(self.unit_id, self.date_from, self.date_to, self.adults,
                                                     self.children, self.note)
        return {'type': 'ir.actions.act_window', 'res_model': 'tk.resort.reservation', 'res_id': stay.id,
                'view_mode': 'form'}
