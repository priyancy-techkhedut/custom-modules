# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon
from odoo.addons.tk_iso_compliance_spreadsheet import uninstall_hook


@tagged("post_install", "-at_install")
class TestSpreadsheetBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dashboard = cls.env.ref("tk_iso_compliance_spreadsheet.spreadsheet_dashboard_tk_iso_quality")
        cls.data = json.loads(cls.dashboard.spreadsheet_data)

    def charts(self):
        """(title, chart definition, field matching) of every chart in the dashboard."""
        for figure in self.data["sheets"][0]["figures"]:
            self.assertEqual(figure["tag"], "carousel")
            for chart_id, definition in figure["data"]["chartDefinitions"].items():
                yield figure["data"]["title"]["text"], definition, figure["data"]["fieldMatching"][chart_id]

    def test_dashboard_is_shipped(self):
        self.assertTrue(self.dashboard.is_published)
        self.assertEqual(self.dashboard.dashboard_group_id.name, "Quality")
        self.assertEqual(self.dashboard.main_data_model_ids.model, "tk.iso.nonconformity")
        self.assertEqual(len(list(self.charts())), 6)
        self.assertEqual([gf["label"] for gf in self.data["globalFilters"]], ["Period"])

    def test_charts_read_iso_fields(self):
        filter_ids = {gf["id"] for gf in self.data["globalFilters"]}
        for title, definition, matching in self.charts():
            with self.subTest(chart=title):
                meta = definition["dataSource"]["metaData"]
                Model = self.env[meta["resModel"]]
                for group_by in meta["groupBy"]:
                    field = Model._fields[group_by.split(":")[0]]
                    self.assertTrue(field.store, f"{group_by} must be stored to group by it")
                if meta["measure"] != "__count":
                    self.assertTrue(Model._fields[meta["measure"]].aggregator)
                for condition in definition["dataSource"]["searchParams"]["domain"]:
                    self.assertIn(condition[0], Model._fields)
                self.assertEqual(set(matching), filter_ids, "every chart follows the Period filter")
                for match in matching.values():
                    self.assertIn(Model._fields[match["chain"]].type, ("date", "datetime"))

    def test_managers_and_top_management_can_read_every_chart(self):
        for key in ("manager", "top_management"):
            user = self.iso_users[key]
            self.assertIn(self.dashboard, self.env["spreadsheet.dashboard"].with_user(user).search([]))
            for title, definition, _matching in self.charts():
                with self.subTest(user=key, chart=title):
                    meta = definition["dataSource"]["metaData"]
                    measure = meta["measure"] if meta["measure"] == "__count" else f"{meta['measure']}:sum"
                    self.env[meta["resModel"]].with_user(user).formatted_read_group(
                        definition["dataSource"]["searchParams"]["domain"], meta["groupBy"], [measure])
        self.assertNotIn(self.dashboard, self.env["spreadsheet.dashboard"].with_user(self.iso_users["reader"]).search([]),
                         "readers cannot see the cost of quality")

    def test_uninstall_removes_the_section(self):
        group = self.dashboard.dashboard_group_id
        uninstall_hook(self.env)
        self.assertFalse(self.dashboard.exists() or group.exists())

    def test_uninstall_keeps_a_section_people_use(self):
        group = self.dashboard.dashboard_group_id
        mine = self.env["spreadsheet.dashboard"].create({"name": "Our NCR Board", "dashboard_group_id": group.id})
        uninstall_hook(self.env)
        self.assertEqual((group.exists(), mine.dashboard_group_id), (group, group))
        self.assertFalse(group.get_external_id()[group.id], "the section is now theirs, so it can be deleted")
