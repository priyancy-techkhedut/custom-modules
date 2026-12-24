# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class PortalEntry(models.Model):
    _inherit = "portal.entry"

    def _filter_visible_portal_cards(self):
        # a customer files their first complaint from this card: it shows before they have one
        complaints = self.env.ref("tk_iso_compliance.portal_entry_tk_iso_complaints", raise_if_not_found=False)
        return super()._filter_visible_portal_cards() | (self & (complaints or self.browse()))
