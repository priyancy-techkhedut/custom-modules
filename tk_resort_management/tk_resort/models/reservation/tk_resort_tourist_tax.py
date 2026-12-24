# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class TkResortTouristTax(models.Model):
    """City, tourist or green tax: rules the resort edits, nothing tied to one country."""
    _name = 'tk.resort.tourist.tax'
    _description = 'Tourist Tax'
    _order = 'property_id, sequence, id'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  ondelete='cascade', check_company=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    basis = fields.Selection([
        ('person_night', 'Per Guest per Night'),
        ('unit_night', 'Per Unit per Night'),
        ('percent', '% of the Room Price'),
        ('person_stay', 'Per Guest per Stay'),
    ], required=True, default='person_night')
    amount = fields.Monetary()
    percent = fields.Float(digits=(16, 4))
    children_exempt = fields.Boolean(default=True, help="Children do not pay this tax.")
    max_nights = fields.Integer(string='Up To', help="Nights charged at most per stay. 0: every night.")
    date_start = fields.Date(string='Valid From')
    date_end = fields.Date(string='Valid Until')
    unit_type_ids = fields.Many2many('tk.resort.unit.type', 'tk_resort_tourist_tax_unit_type_rel', 'tax_id',
                                     'unit_type_id', string='Unit Types', domain="[('property_id', '=', property_id)]",
                                     help="Empty: every unit type.")

    _positive = models.Constraint('CHECK(amount >= 0 AND percent >= 0 AND max_nights >= 0)',
                                  'Tax values cannot be negative.')

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for tax in self:
            if tax.date_start and tax.date_end and tax.date_start > tax.date_end:
                raise ValidationError(self.env._("%(tax)s ends before it starts.", tax=tax.name))

    def _tk_applies(self, unit_type, day):
        self.ensure_one()
        return ((not self.unit_type_ids or unit_type in self.unit_type_ids)
                and (not self.date_start or day >= self.date_start)
                and (not self.date_end or day <= self.date_end))

    @api.model
    def _tk_breakdown(self, unit_type, nights, adults, children):
        """{tax: {date: amount}}. `nights`: [(date, room amount)] in stay order. A per-stay tax falls on the
        first taxed night; nights past a cap pay nothing."""
        currency = unit_type.property_id.currency_id
        result = {}
        for tax in self.sudo().search([('property_id', '=', unit_type.property_id.id)]):
            taxed = [(day, amount) for day, amount in nights if tax._tk_applies(unit_type, day)]
            if tax.max_nights:
                taxed = taxed[:tax.max_nights]
            if not taxed:
                continue
            guests = adults + (0 if tax.children_exempt else children)
            per_night = {}
            for index, (day, amount) in enumerate(taxed):
                if tax.basis == 'person_night':
                    value = tax.amount * guests
                elif tax.basis == 'unit_night':
                    value = tax.amount
                elif tax.basis == 'percent':
                    value = amount * tax.percent / 100.0
                else:
                    value = tax.amount * guests if index == 0 else 0.0
                per_night[day] = currency.round(value)
            result[tax] = per_night
        return result

    @api.model
    def _tk_compute(self, unit_type, nights, adults, children):
        """Tourist tax of a stay: the sum of its taxes and nights."""
        currency = unit_type.property_id.currency_id
        breakdown = self._tk_breakdown(unit_type, nights, adults, children)
        return currency.round(sum(sum(per_night.values()) for per_night in breakdown.values()))
