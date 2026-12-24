# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Front desk privacy: registration cards and reviews in a guest's export and erasure, ID photos removed a number
of days after departure (per property), and the arrival and departure lists on each property's business date."""
from datetime import timedelta

from odoo import api, fields, models

from ..base.tk_resort_privacy import ERASED

GONE = ('checked_out', 'cancelled', 'no_show')


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_id_retention_days = fields.Integer(
        string='Keep ID Photos', default=30,
        help="Days after departure the photos of guests' ID documents are kept, then removed every night. "
             "0: kept. The rest of the registration card stays (the law of many countries asks for it).")


class TkResortRegistration(models.Model):
    _inherit = 'tk.resort.registration'

    @api.model
    def _tk_cron_purge_id_photos(self):
        """Remove the ID photos of stays over for longer than their property keeps them."""
        for prop in self.env['tk.resort.property'].sudo().search([('tk_id_retention_days', '>', 0)]):
            limit = (prop.business_date or fields.Date.context_today(self)) - timedelta(days=prop.tk_id_retention_days)
            cards = self.sudo().search([
                ('property_id', '=', prop.id), ('document_image', '!=', False),
                ('reservation_id.state', 'in', GONE), ('reservation_id.date_to', '<', limit)])
            cards.write({'document_image': False, 'document_filename': False})
        return True


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _tk_guest_data(self):
        data = super()._tk_guest_data()
        cards = self.env['tk.resort.registration'].sudo().search([('partner_id', '=', self.id)])
        data['registration_cards'] = [{
            'stay': card.reservation_id.name, 'nationality': card.nationality_id.name or '',
            'date_of_birth': str(card.birthdate or ''), 'document': card.document_type or '',
            'document_number': card.document_number or '', 'issued_by': card.document_country_id.name or '',
            'valid_until': str(card.document_expiry or ''), 'arriving_from': card.arriving_from or '',
            'next_destination': card.going_to or '', 'purpose': card.purpose or '',
            'document_photo_kept': bool(card.document_image), 'signed_on': str(card.signed_on or ''),
        } for card in cards]
        ratings = self.env['rating.rating'].sudo().search([('partner_id', '=', self.id),
                                                           ('res_model', '=', 'tk.resort.reservation')])
        data['reviews'] = [{'stay': rating.res_name or '', 'stars': rating.rating, 'comment': rating.feedback or '',
                            'our_reply': rating.tk_reply or ''} for rating in ratings if rating.consumed]
        return data

    def _tk_forget(self):
        Card = self.env['tk.resort.registration'].sudo()
        for partner in self:
            Card.search([('partner_id', '=', partner.id)]).write({
                'nationality_id': False, 'birthdate': False, 'document_number': ERASED, 'document_country_id': False,
                'document_expiry': False, 'document_image': False, 'document_filename': False,
                'arriving_from': False, 'going_to': False, 'signature': False, 'details': {},
                'marketing_consent': False})
            self.env['rating.rating'].sudo().search([('partner_id', '=', partner.id)]).filtered(
                'feedback').write({'feedback': ERASED})
        return super()._tk_forget()


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_arrival_due = fields.Boolean(compute='_compute_tk_due', search='_search_tk_arrival_due',
                                    string='Arriving', help="Arrives on its property's business date or before.")
    tk_departure_due = fields.Boolean(compute='_compute_tk_due', search='_search_tk_departure_due',
                                      string='Leaving', help="Leaves on its property's business date or before.")

    def _compute_tk_due(self):
        for stay in self:
            day = stay.property_id.business_date
            stay.tk_arrival_due = bool(day and stay.state == 'confirmed' and stay.date_from and stay.date_from <= day)
            stay.tk_departure_due = bool(day and stay.state == 'checked_in' and stay.date_to and stay.date_to <= day)

    def _tk_due_domain(self, field):
        """Per property: the date field on or before that property's business date."""
        domain = []
        for prop in self.env['tk.resort.property'].sudo().search([]):
            if prop.business_date:
                clause = ['&', ('property_id', '=', prop.id), (field, '<=', prop.business_date)]
                domain = ['|'] + domain + clause if domain else clause
        return domain or [('id', '=', 0)]

    def _search_tk_arrival_due(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            return NotImplemented  # Odoo asks again with = / != (its 'in' form first)
        domain = self._tk_due_domain('date_from')
        return domain if (operator == '=') == bool(value) else ['!'] + domain

    def _search_tk_departure_due(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            return NotImplemented  # Odoo asks again with = / != (its 'in' form first)
        domain = self._tk_due_domain('date_to')
        return domain if (operator == '=') == bool(value) else ['!'] + domain
