# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""My Stays: all of a guest's bookings on one page, from a private link e-mailed on request (no account). The link
carries the guest, its end and a signature (no secret stored): it stops working after LINK_DAYS days, or when the
guest's e-mail address changes. The guest is everyone with that address (the booking site makes one guest per
address, the desk may make more)."""
import time
from datetime import timedelta

from odoo import api, fields, models
from odoo.tools import consteq, email_normalize
from odoo.tools.misc import hmac

LINK_DAYS = 30
SCOPE = 'tk_resort.my_stays'


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_my_stays_sent = fields.Datetime(string='My Stays Link Sent', readonly=True, copy=False)

    def _tk_my_stays_signature(self, until):
        return hmac(self.env(su=True), SCOPE, (self.id, until, self.email_normalized or ''))

    def _tk_my_stays_url(self, days=LINK_DAYS):
        """The private link to this guest's stays, for `days` days."""
        self.ensure_one()
        until = int(time.time()) + days * 86400
        return f"{self.get_base_url()}/resort/my-stays/{self.id}-{until}-{self._tk_my_stays_signature(until)}"

    @api.model
    def _tk_my_stays_guest(self, token):
        """The guest of a My Stays link when it is genuine and not too old, else none."""
        try:
            partner_id, until, signature = (token or '').split('-', 2)
            partner = self.sudo().browse(int(partner_id)).exists()
            until = int(until)
        except ValueError:
            return self.browse()
        if not partner or until < time.time() or not consteq(signature, partner._tk_my_stays_signature(until)):
            return self.browse()
        return partner

    def _tk_my_stays(self):
        """The guest's bookings (theirs under every record of their e-mail address), the newest first."""
        self.ensure_one()
        partner = self.sudo()
        guests = partner.search([('email_normalized', '=', partner.email_normalized)]) \
            if partner.email_normalized else partner
        return self.env['tk.resort.reservation'].sudo().search(
            [('partner_id', 'in', guests.ids), ('state', '!=', 'draft')], order='date_from desc, id desc')

    @api.model
    def _tk_send_my_stays(self, email):
        """E-mails the link to the guest of this address when they have stays (the visitor is told the same either
        way). One e-mail every few minutes at most."""
        normalized = email_normalize(email or '')
        if not normalized:
            return False
        guests = self.sudo().search([('email_normalized', '=', normalized)])
        stays = self.env['tk.resort.reservation'].sudo().search(
            [('partner_id', 'in', guests.ids), ('state', '!=', 'draft')], order='date_from desc, id desc', limit=1)
        template = self.env.ref('tk_resort.mail_template_my_stays', raise_if_not_found=False)
        guest = stays.partner_id
        now = fields.Datetime.now()
        if not stays or not template or (guest.tk_my_stays_sent and now - guest.tk_my_stays_sent < timedelta(minutes=2)):
            return False
        # the e-mail of the latest stay: in its resort's look
        template.sudo().with_context(lang=guest.lang).send_mail(
            stays.id, email_layout_xmlid='tk_resort.mail_layout_resort')
        guest.tk_my_stays_sent = now
        return True
