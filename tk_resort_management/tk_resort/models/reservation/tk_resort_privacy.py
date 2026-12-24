# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models

from ..base.tk_resort_privacy import ERASED


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _tk_guest_stays(self):
        return self.env['tk.resort.reservation'].sudo().with_context(active_test=False).search(
            [('partner_id', '=', self.id)])

    def _tk_guest_data(self):
        data = super()._tk_guest_data()
        stays = self._tk_guest_stays()
        data['stays'] = [{
            'reference': stay.name, 'property': stay.property_id.name, 'arrival': str(stay.date_from or ''),
            'departure': str(stay.date_to or ''), 'status': stay.state, 'units': stay.unit_names or '',
            'adults': stay.adults, 'children': stay.children, 'total': stay.amount_total,
            'currency': stay.currency_id.name, 'special_requests': stay.guest_note or '',
        } for stay in stays]
        data['requests'] = [{
            'stay': request.reservation_id.name, 'request': request.type_id.name,
            'details': request.description or '', 'status': request.state, 'date': str(request.create_date),
        } for request in stays.request_ids]
        return data

    def _tk_forget(self):
        for partner in self:
            stays = partner._tk_guest_stays()
            stays.write({'guest_note': False})
            stays.request_ids.filtered('description').write({'description': ERASED})
            # what the guest wrote on their stays (the guest app's chat): the words go, the trace stays
            self.env['mail.message'].sudo().search([
                ('model', '=', 'tk.resort.reservation'), ('res_id', 'in', stays.ids),
                ('author_id', '=', partner.id)]).write({'body': ERASED})
        return super()._tk_forget()
