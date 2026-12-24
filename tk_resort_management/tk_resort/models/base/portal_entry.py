# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class PortalEntry(models.Model):
    _inherit = 'portal.entry'

    def _filter_visible_portal_cards(self):
        """The Housekeeping card is for portal housekeepers only."""
        visible = super()._filter_visible_portal_cards()
        card = self.env.ref('tk_resort.portal_entry_housekeeping', raise_if_not_found=False)
        if card and card in visible and not self.env.user.has_group('tk_resort.group_tk_resort_hk_portal'):
            visible -= card
        return visible
