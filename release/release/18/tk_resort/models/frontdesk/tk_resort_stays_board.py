# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The desk's stays (Arrivals, Departures, In House): a card per stay with its next step, under a strip of the
day at the desk (arrivals and departures done and to do, the stays in house) and of what needs care on the
screen shown (units to assign, balances owed, VIPs, late guest requests)."""
from odoo import api, fields, models

# the strip's flags and the search filters of the same names (views/frontdesk/tk_resort_frontdesk_views.xml)
STAY_FLAGS = {
    'to_assign': [('state', 'in', ('hold', 'confirmed')), ('line_ids', 'any', [('unit_id', '=', False)])],
    'owing': [('folio_ids.balance', '>', 0)],
    'vip': [('partner_id.tk_vip_level_id', '!=', False)],
    'late': [('request_ids.is_late', '=', True)],
}


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_vip_level_id = fields.Many2one(related='partner_id.tk_vip_level_id', string='VIP Level')
    tk_allergies = fields.Text(related='partner_id.tk_allergies', string='Allergies & Diet')
    tk_late_requests = fields.Integer(compute='_compute_tk_late_requests', string='Late Requests')
    tk_units_ready = fields.Boolean(compute='_compute_tk_units_ready', string='Units Ready',
                                    help="Every unit of the stay is assigned and ready for the guests.")
    tk_stay_label = fields.Char(compute='_compute_tk_stay_label', string='Nights and Guests')

    @api.depends('nights', 'adults', 'children')
    def _compute_tk_stay_label(self):
        _ = self.env._
        for stay in self:
            parts = []
            if stay.nights:
                parts.append(_("1 night") if stay.nights == 1 else _("%(count)s nights", count=stay.nights))
            if stay.adults:
                parts.append(_("1 adult") if stay.adults == 1 else _("%(count)s adults", count=stay.adults))
            if stay.children:
                parts.append(_("1 child") if stay.children == 1 else _("%(count)s children", count=stay.children))
            stay.tk_stay_label = ' · '.join(parts)

    @api.depends('request_ids.state', 'request_ids.deadline')
    def _compute_tk_late_requests(self):
        for stay in self:
            stay.tk_late_requests = len(stay.request_ids.filtered('is_late'))

    @api.depends('line_ids.unit_id.hk_state')
    def _compute_tk_units_ready(self):
        for stay in self:
            units = stay.line_ids.unit_id
            stay.tk_units_ready = bool(units) and not stay.tk_unassigned and all(units.mapped('hk_ready'))

    @api.model
    def tk_stays_summary(self, domain=None):
        """The strip above the desk's stays. `day`: the desk's day at every property (its business date), the same
        on the three screens. `here`: the stays of the screen shown (its search) that need care."""
        domain = list(domain or [])
        arrived = left = []
        for prop in self.env['tk.resort.property'].search([('business_date', '!=', False)]):
            arrived = self._tk_or(arrived, [('property_id', '=', prop.id), ('date_from', '=', prop.business_date)])
            left = self._tk_or(left, [('property_id', '=', prop.id), ('date_to', '=', prop.business_date)])
        in_house = [('state', '=', 'checked_in')]
        guests = self._read_group(in_house, [], ['adults:sum', 'children:sum'])[0]
        owing = self.search(domain + STAY_FLAGS['owing'])
        currencies = owing.currency_id
        return {
            'day': {
                'arrivals': {
                    'pending': self.search_count([('state', '=', 'confirmed'), ('tk_arrival_due', '=', True)]),
                    'done': self.search_count([('state', 'in', ('checked_in', 'checked_out'))] + arrived)
                    if arrived else 0,
                },
                'departures': {
                    'pending': self.search_count([('state', '=', 'checked_in'), ('tk_departure_due', '=', True)]),
                    'done': self.search_count([('state', '=', 'checked_out')] + left) if left else 0,
                },
                'in_house': {'stays': self.search_count(in_house), 'guests': sum(value or 0 for value in guests)},
            },
            'here': {
                'to_assign': self.search_count(domain + STAY_FLAGS['to_assign']),
                'owing': len(owing),
                # one amount when one currency: across currencies, a sum would mean nothing
                'owing_amount': sum(owing.mapped('balance')) if len(currencies) == 1 else False,
                'currency_id': currencies.id if len(currencies) == 1 else False,
                'vip': self.search_count(domain + STAY_FLAGS['vip']),
                'late': self.search_count(domain + STAY_FLAGS['late']),
            },
        }

    @api.model
    def _tk_or(self, domain, clause):
        clause = ['&'] + clause
        return ['|'] + domain + clause if domain else clause
