# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _tk_guest_data(self):
        data = super()._tk_guest_data()
        folios = self._tk_guest_stays().folio_ids
        data['folios'] = [{
            'folio': folio.name, 'stay': folio.reservation_id.name, 'payer': folio.partner_id.name,
            'total': folio.amount_total, 'balance': folio.balance, 'currency': folio.currency_id.name,
            'invoices': folio.invoice_ids.filtered(lambda move: move.state == 'posted').mapped('name'),
        } for folio in folios]
        return data
