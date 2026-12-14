# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from .common import IsoCommon

CONNECTIONS = ("product", "sale_purchase", "stock", "mrp", "hr", "maintenance", "survey", "website", "spreadsheet",
               "quality", "helpdesk", "documents", "knowledge", "sign", "esg", "planning", "gantt")


@tagged("post_install", "-at_install")
class TestSettings(IsoCommon):
    """Settings is the one place to choose what the app does (D88): management systems and connections."""

    def switch(self, **values):
        self.env["res.config.settings"].create(values).execute()

    def visible(self, user, xmlid):
        self.env.invalidate_all()                            # the menus are cached by the user's groups
        return self.env.ref(xmlid).id in self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()

    def test_ehs_menus_follow_the_switches(self):
        manager = self.iso_users["manager"]
        self.switch(group_iso_ems=False, group_iso_ohs=False)
        self.assertFalse(self.visible(manager, "tk_iso_compliance.menu_tk_iso_ehs"))
        self.switch(group_iso_ems=True, group_iso_ohs=False)
        self.assertTrue(self.visible(manager, "tk_iso_compliance.menu_tk_iso_ehs"))
        self.assertTrue(self.visible(manager, "tk_iso_compliance.menu_tk_iso_env_aspect"))
        self.assertTrue(self.visible(manager, "tk_iso_compliance.menu_tk_iso_compliance_obligation"))
        self.assertFalse(self.visible(manager, "tk_iso_compliance.menu_tk_iso_ohs_hazard"))
        self.switch(group_iso_ems=False, group_iso_ohs=True)
        self.assertTrue(self.visible(manager, "tk_iso_compliance.menu_tk_iso_ohs_hazard"))
        self.assertFalse(self.visible(manager, "tk_iso_compliance.menu_tk_iso_env_aspect"))
        # a switch shows menus only: access stays with the ISO roles
        self.assertFalse(self.visible(self.env["res.users"].create({"name": "Employee", "login": "iso_switch_employee"}),
                                      "tk_iso_compliance.menu_tk_iso_ohs_hazard"))

    def test_every_connection_is_offered(self):
        settings = self.env["res.config.settings"].create({})
        for name in CONNECTIONS:
            self.assertIn(f"module_tk_iso_compliance_{name}", settings._fields)
        self.assertNotIn("module_tk_iso_compliance_ai", settings._fields, "the AI add-on is sold separately")
        self.assertFalse(settings.tk_iso_missing_connections, "every connection on this server is found")
