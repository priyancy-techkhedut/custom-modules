# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    def _load_menus_blacklist(self):
        """A housekeeper sees their work, not the front desk. Groups cannot say it on the menu: every role includes
        the plain User, who does read the stays, and a supervisor includes Housekeeping and works with the stays."""
        hidden = super()._load_menus_blacklist()
        user = self.env.user
        if user.has_group('tk_resort.group_tk_resort_housekeeping') and not user.has_groups(
                'tk_resort.group_tk_resort_hk_supervisor,tk_resort.group_tk_resort_maintenance,'
                'tk_resort.group_tk_resort_fnb,tk_resort.group_tk_resort_activities,'
                'tk_resort.group_tk_resort_booking,tk_resort.group_tk_resort_front_desk,'
                'tk_resort.group_tk_resort_revenue,tk_resort.group_tk_resort_manager'):
            hidden.append(self.env.ref('tk_resort.tk_resort_menu_frontdesk').id)
        return hidden
