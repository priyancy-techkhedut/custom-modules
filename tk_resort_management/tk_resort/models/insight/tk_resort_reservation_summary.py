# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    def tk_summary(self):
        """The panel at the top of the reservation form (RPC): where the stay stands today, the money, what the
        team must know about the guest, and the next step."""
        self.ensure_one()
        self.check_access('read')
        today = self.property_id.business_date
        partner = self.partner_id
        Request = self.env['tk.resort.guest.request']
        requests = Request.search([('reservation_id', '=', self.id), ('state', 'in', ('new', 'in_progress'))])
        lines = self.line_ids
        unassigned = len(lines.filtered(lambda line: not line.unit_id))
        # the moment: before, on the day of arrival, in house (night n of N), on the day of departure, after
        moment, days = 'later', 0
        if self.date_from and self.date_to and today:
            if self.state == 'checked_in':
                moment = 'leaving' if today >= self.date_to else 'in_house'
                days = min((today - self.date_from).days + 1, self.nights or 1)
            elif self.state in ('draft', 'hold', 'confirmed'):
                moment = 'arriving' if today >= self.date_from else 'later'
                days = max((self.date_from - today).days, 0)
            else:
                moment = 'over'
        # the next step, as the desk would take it
        step = False
        if self.state in ('draft', 'hold'):
            step = 'action_confirm'
        elif self.state == 'confirmed' and moment == 'arriving':
            step = 'action_assign_units' if unassigned else 'action_check_in'
        elif self.state == 'checked_in' and moment == 'leaving':
            step = 'action_check_out'
        elif self.state == 'confirmed' and unassigned:
            step = 'action_assign_units'
        return {
            'state': self.state,
            'state_label': dict(self._fields['state']._description_selection(self.env)).get(self.state),
            'moment': moment,
            'days': days,
            'nights': self.nights,
            'unassigned': unassigned,
            'step': step,
            'guest': {
                'id': partner.id,
                'name': partner.name or '',
                'image': f'/web/image/res.partner/{partner.id}/avatar_128' if partner else False,
                'vip': partner.tk_vip_level_id.name or False,
                'allergies': partner.tk_allergies or '',
                'preferences': partner.tk_preferences or '',
                'email': partner.email or '',
                'phone': partner.phone or '',
            },
            'money': {
                'total': self.amount_total,
                'posted': self.amount_posted,
                'paid': max(self.amount_posted - self.balance, 0),
                'balance': self.balance,
                'currency_id': self.currency_id.id,
                'folios': self.folio_count,
            },
            'requests': {'open': len(requests), 'late': len(requests.filtered('is_late'))},
            'guest_note': self.guest_note or '',
        }
