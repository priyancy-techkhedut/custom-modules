# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Guest 360: everything about a guest on one panel, wherever the guest appears (contact, reservation, folio):
the profile, the stay now or next, past stays and spend, open requests, what is booked, loyalty, ratings."""
from odoo import api, fields, models

OPEN_REQUESTS = ('new', 'in_progress')


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def action_tk_guest360(self):
        self.ensure_one()
        return {'type': 'ir.actions.client', 'tag': 'tk_resort.guest360', 'target': 'new',
                'name': self.env._("Guest 360"), 'params': {'partner_id': self.id},
                'context': {'dialog_size': 'medium', 'footer': False}}

    @api.model
    def tk_guest360(self, partner_id):
        """The panel's data (RPC). Lists respect what the user may see; amounts are this guest's only."""
        partner = self.browse(partner_id).exists()
        if not partner:
            return {}
        partner.check_access('read')
        Reservation = self.env['tk.resort.reservation']
        stays = Reservation.search([('partner_id', '=', partner.id)], order='date_from desc, id desc')
        done = stays.filtered(lambda r: r.state in ('checked_in', 'checked_out'))  # stays that happened
        current = stays.filtered(lambda r: r.state == 'checked_in')[:1] or stays.filtered(
            lambda r: r.state in ('confirmed', 'hold') and r.date_from and r.date_from >= r.property_id.business_date
        ).sorted('date_from')[:1]
        currency = self.env.company.currency_id
        spend = sum(done.folio_ids.mapped('amount_total'))  # what was charged, room charges from the outlets included
        outlets = self._tk_guest360_outlets(partner, currency)
        ratings = self.env['rating.rating'].sudo().search(
            [('res_model', '=', Reservation._name), ('partner_id', '=', partner.id), ('consumed', '=', True)],
            order='write_date desc', limit=5)
        requests = self.env['tk.resort.guest.request'].search(
            [('partner_id', '=', partner.id), ('state', 'in', OPEN_REQUESTS)], order='deadline')
        return {
            'partner': self._tk_guest360_profile(partner),
            'kpis': {
                'stays': len(done), 'nights': sum(done.mapped('nights')),
                'spend': currency.round(spend + outlets), 'outlets': currency.round(outlets),
                'upcoming': len(stays.filtered(lambda r: r.state in ('confirmed', 'hold'))),
                'cancelled': len(stays.filtered(lambda r: r.state == 'cancelled')),
                'no_shows': len(stays.filtered(lambda r: r.state == 'no_show')),
                'rating': round(sum(ratings.mapped('rating')) / len(ratings), 1) if ratings else 0,
                'currency_id': currency.id,
            },
            'current': self._tk_guest360_stay(current) if current else False,
            'upgrades': self._tk_guest360_upgrades(current),
            'stays': [self._tk_guest360_stay(stay) for stay in stays[:8]],
            'requests': [{'id': r.id, 'name': r.name, 'type': r.type_id.name, 'description': r.description or '',
                          'state': r.state, 'late': r.is_late, 'unit': r.unit_id.name or ''} for r in requests],
            'bookings': self._tk_guest360_bookings(partner),
            'conversations': self._tk_guest360_conversations(partner),
            'loyalty': [{'program': card.program_id.name, 'kind': card.program_type, 'points': card.points_display}
                        for card in self.env['loyalty.card'].sudo().search(
                            [('partner_id', '=', partner.id), ('program_type', 'in', ('loyalty', 'ewallet')),
                             ('points', '>', 0)])],
            'ratings': [{'rating': r.rating, 'feedback': r.feedback or '', 'stay': r.res_name or '',
                         'date': fields.Date.to_string(r.write_date)} for r in ratings],
        }

    def _tk_guest360_conversations(self, partner):
        """The guest's conversations on another channel: [{id, name, last, date, icon, action}]. Hook: here none."""
        return []

    def _tk_guest360_profile(self, partner):
        age = False
        if partner.tk_birthdate:
            today = fields.Date.context_today(self)
            age = today.year - partner.tk_birthdate.year - (
                (today.month, today.day) < (partner.tk_birthdate.month, partner.tk_birthdate.day))
        lang = self.env['res.lang']._lang_get(partner.lang) if partner.lang else False
        return {
            'id': partner.id, 'name': partner.name, 'email': partner.email or '', 'phone': partner.phone or '',
            'image': f'/web/image/res.partner/{partner.id}/avatar_128',
            'vip': partner.tk_vip_level_id.name or '', 'vip_color': partner.tk_vip_level_id.color or 0,
            'tags': [{'name': tag.name, 'color': tag.color} for tag in partner.tk_guest_tag_ids],
            'nationality': partner.tk_nationality_id.name or '', 'age': age,
            'language': lang.name if lang else '', 'company': partner.parent_id.name or '',
            'preferences': partner.tk_preferences or '', 'allergies': partner.tk_allergies or '',
            'marketing': partner.tk_marketing_consent,
        }

    def _tk_guest360_stay(self, stay):
        return {
            'id': stay.id, 'name': stay.name, 'state': stay.state,
            'state_label': dict(stay._fields['state']._description_selection(self.env)).get(stay.state),
            'property': stay.property_id.name, 'date_from': fields.Date.to_string(stay.date_from),
            'date_to': fields.Date.to_string(stay.date_to), 'nights': stay.nights, 'units': stay.unit_names or '',
            'amount': stay.amount_total, 'balance': stay.balance, 'note': stay.guest_note or '',
        }

    def _tk_guest360_upgrades(self, stay):
        """Upgrades worth offering for the stay now or next, best first."""
        if not stay or stay.state not in ('confirmed', 'checked_in') \
                or not self.env['tk.resort.upsell.offer'].has_access('write'):
            return []
        return [{'id': offer.id, 'type': offer.to_type_id.name, 'price': offer.price, 'nights': offer.nights,
                 'chance': round(offer.chance), 'reason': offer.reason or '', 'currency_id': offer.currency_id.id}
                for offer in stay._tk_open_offers()]

    def _tk_guest360_outlets(self, partner, currency):
        """What the guest paid in the outlets (Point of Sale) there and then; orders charged to a room are on
        the folios already."""
        groups = self.env['pos.order'].sudo()._read_group(
            [('partner_id', '=', partner.id), ('state', 'in', ('paid', 'done')), ('tk_charged', '=', False)],
            [], ['amount_total:sum'])
        return currency.round(groups[0][0] or 0.0) if groups else 0.0

    def _tk_guest360_bookings(self, partner):
        """Activities and spa treatments to come."""
        now = fields.Datetime.now()
        result = []
        for booking in self.env['tk.resort.activity.booking'].sudo().search(
                [('partner_id', '=', partner.id), ('start', '>=', now), ('state', 'not in', ('cancelled',))],
                order='start', limit=5):
            result.append({'kind': 'activity', 'name': booking.activity_id.name,
                           'start': fields.Datetime.to_string(booking.start)})
        for booking in self.env['tk.resort.spa.booking'].sudo().search(
                [('partner_id', '=', partner.id), ('start', '>=', now), ('state', '=', 'confirmed')],
                order='start', limit=5):
            result.append({'kind': 'spa', 'name': booking.treatment_id.name,
                           'start': fields.Datetime.to_string(booking.start)})
        return sorted(result, key=lambda booking: booking['start'])


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    def action_tk_guest360(self):
        self.ensure_one()
        return self.partner_id.action_tk_guest360()


class TkResortFolio(models.Model):
    _inherit = 'tk.resort.folio'

    def action_tk_guest360(self):
        self.ensure_one()
        return (self.reservation_id.partner_id or self.partner_id).action_tk_guest360()
