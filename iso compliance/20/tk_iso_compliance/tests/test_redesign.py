# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import Form, tagged

from ..models.iso_theme import PALETTES, contrast_ratio
from ..tools.permits import iso_permit
from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestRedesign(IsoCommon):
    """The redesigned back-office screens: theme, nonconformity board and header, dashboard lists, readiness by
    clause, audit runner, risk register and document header."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids))
        cls.manager = cls.iso_users["manager"]
        cls.today = fields.Date.context_today(cls.env["tk.iso.nonconformity"])

    def planned_capa(self, nc, due, **vals):
        """An action already planned (its own workflow is tested elsewhere)."""
        capa = self.env["tk.iso.capa"].create({"title": "Action", "nc_id": nc.id, "due_date": due, **vals})
        with iso_permit("transition", capa):
            capa.write({"state": "planned"})
        return capa

    # ---------- theme
    def test_theme(self):
        company = self.company
        self.assertEqual(company.tk_iso_theme_preset, "azure")
        theme = company._tk_iso_theme()
        self.assertEqual(theme["light"]["primary"], PALETTES["azure"][1]["c1"].lower())
        self.assertGreaterEqual(contrast_ratio(theme["light"]["primary_text"], theme["light"]["surf"]), 4.5)
        self.assertIn("--tki-ac: #2563eb", company._tk_iso_theme_style())
        with self.assertRaises(ValidationError):
            company.tk_iso_theme_color = "red; background: url(x)"
        settings = Form(self.env["res.config.settings"])
        settings.tk_iso_theme_preset = "ember"
        self.assertEqual(settings.tk_iso_theme_color, PALETTES["ember"][1]["c1"].lower())
        settings.tk_iso_theme_preset = "custom"
        settings.tk_iso_theme_color = "#123456"
        self.assertEqual(settings.tk_iso_theme_preset, "custom")
        self.assertIn("button text on this colour", settings.tk_iso_theme_check)

    # ---------- nonconformity: the next step lists exactly what its button checks
    def test_next_step_matches_the_buttons(self):
        nc = self.env["tk.iso.nonconformity"].create({"title": "Bent bracket", "severity": "minor"})
        title, checks = nc._tk_iso_next_checks()
        self.assertFalse(all(ok for ok, _text in checks))
        with self.assertRaises(ValidationError):
            nc.action_contain()
        nc.write({"containment": "Held 4 brackets", "owner_id": self.manager.id})
        self.assertTrue(all(ok for ok, _text in nc._tk_iso_next_checks()[1]))
        nc.action_contain()
        self.assertEqual(nc.state, "contained")
        self.assertEqual(nc._tk_iso_next_checks()[1], [(False, "Containment verified as working")])
        with self.assertRaises(ValidationError):
            nc.action_investigate()
        nc.action_verify_containment()
        self.assertTrue(all(ok for ok, _text in nc._tk_iso_next_checks()[1]))
        nc.action_investigate()
        checks = nc._tk_iso_next_checks()[1]
        self.assertFalse(all(ok for ok, _text in checks))
        with self.assertRaises(ValidationError):
            nc.action_plan()
        nc.no_rca_reason = "One-off bend, no pattern"
        self.env["tk.iso.capa"].create({"title": "Straighten", "nc_id": nc.id, "action_type": "correction"})
        nc.invalidate_recordset()
        self.assertTrue(all(ok for ok, _text in nc._tk_iso_next_checks()[1]))
        nc.action_plan()
        self.assertEqual(nc.state, "action")

    def test_header_and_board(self):
        nc = self.env["tk.iso.nonconformity"].create({"title": "Scratched frames", "severity": "major",
                                                       "containment": "Sorted", "owner_id": self.manager.id})
        html = str(nc.tk_iso_header_html)
        self.assertIn("o_tki_road", html)
        self.assertIn("Next step", html)
        self.assertIn("Cost", html, "admins see the cost")
        as_user = self.env["tk.iso.nonconformity"].with_user(self.iso_users["user"]).browse(nc.id)
        self.assertNotIn(">Cost<", str(as_user.tk_iso_header_html), "only cost roles see money")
        # every tile is a search filter of the same name
        search = etree.fromstring(self.env["tk.iso.nonconformity"].get_view(view_type="search")["arch"])
        names = {node.get("name") for node in search.xpath("//filter")}
        tiles = self.env["tk.iso.nonconformity"].get_tk_iso_board()["tiles"]
        self.assertFalse({tile["filter"] for tile in tiles} - names)
        self.assertEqual(next(tile for tile in tiles if tile["key"] == "filter_critical")["count"],
                         self.env["tk.iso.nonconformity"].search_count(
                             [("state", "not in", ("closed", "cancelled")), ("severity", "in", ("major", "critical"))]))
        # an overdue action marks its nonconformity
        capa = self.planned_capa(nc, self.today - timedelta(days=2))
        self.assertIn(nc, self.env["tk.iso.nonconformity"].search([("tk_iso_action_overdue", "=", True)]))
        capa.due_date = self.today + timedelta(days=2)
        self.assertNotIn(nc, self.env["tk.iso.nonconformity"].search([("tk_iso_action_overdue", "=", True)]))
        self.assertEqual(self.env["tk.iso.nonconformity"]._tk_iso_expand_states([], []),
                         ["draft", "contained", "investigating", "action", "verifying"])

    # ---------- readiness by clause
    def test_readiness_chapters(self):
        edition = self.env.ref("tk_iso_compliance.edition_iso_9001_2015")
        chapters = self.env["tk.iso.readiness"].get_tk_iso_chapters([edition.id])[edition.id]
        self.assertEqual(set(chapters), {"4", "5", "6", "7", "8", "9", "10"})
        readiness = self.env["tk.iso.readiness"].search([], limit=1)
        if readiness:
            self.assertEqual(readiness.clause_number, readiness.clause_id.number)
            # the Readiness view opens a line with orm.call: the action must carry its views itself
            self.assertEqual(readiness.action_open_line()["views"], [(False, "form")])

    def test_roles_open_for_every_role(self):
        # the Gaps count reads people's competence: shown only to roles that may read it, so the list opens for all
        role = self.env["tk.iso.role"].create({"name": "Welder", "company_id": self.company.id})
        for key in ("reader", "top_management", "user"):
            Role = self.env["tk.iso.role"].with_user(self.iso_users[key]).with_company(self.company)
            arch = etree.fromstring(Role.get_views([(False, "list")])["views"]["list"]["arch"])
            names = [node.get("name") for node in arch.iter("field")]
            self.assertTrue(Role.search_read([("id", "=", role.id)], names), key)

    # ---------- audit runner
    def test_runner_summary(self):
        audit = self.env["tk.iso.audit"].create({"title": "Runner audit", "scope": "Sales"})
        clause = self.env.ref("tk_iso_compliance.edition_iso_9001_2015").clause_ids.filtered(lambda c: c.number == "8.2.3")
        self.env["tk.iso.audit.line"].create([
            {"audit_id": audit.id, "question": "Orders reviewed?", "clause_id": clause.id},
            {"audit_id": audit.id, "question": "Records kept?", "clause_id": clause.id},
            {"audit_id": audit.id, "question": "Anything else?"}])
        summary = self.env["tk.iso.audit.line"].get_tk_iso_runner(audit.id)
        self.assertEqual((summary["total"], summary["scored"]), (3, 0))
        self.assertEqual([(entry["number"], entry["total"]) for entry in summary["clauses"]], [("8.2.3", 2), ("", 1)])
        self.assertEqual({count["key"] for count in summary["counts"]}, {"compliant", "nc", "observation", "na"})

    # ---------- documents
    def test_document_header(self):
        doc_type = self.env["tk.iso.document.type"].search([("company_id", "=", self.company.id)], limit=1) or \
            self.env["tk.iso.document.type"].create({"name": "Work Instruction", "prefix": "ZWI"})
        document = self.env["tk.iso.document"].create({"title": "Welding of frames", "type_id": doc_type.id,
                                                       "review_on": self.today + timedelta(days=800)})
        html = str(document.tk_iso_header_html)
        self.assertIn("Revision", html)
        self.assertIn("2 years", html)

    # ---------- the views use the new screens
    def test_views(self):
        def arch(model, view_type, xmlid=None):
            view = self.env.ref(xmlid).id if xmlid else None
            return etree.fromstring(self.env[model].get_view(view_id=view, view_type=view_type)["arch"])

        self.assertEqual(arch("tk.iso.nonconformity", "kanban").get("js_class"), "tk_iso_nc_board")
        self.assertEqual(arch("tk.iso.risk", "kanban").get("js_class"), "tk_iso_risk_register")
        self.assertEqual(arch("tk.iso.readiness", "kanban").get("js_class"), "tk_iso_readiness_clauses")
        self.assertEqual(arch("tk.iso.audit.line", "kanban", "tk_iso_compliance.tk_iso_audit_line_view_kanban_runner")
                         .get("js_class"), "tk_iso_audit_runner")
        for xmlid in ("tk_iso_compliance.action_tk_iso_readiness", "tk_iso_compliance.action_tk_iso_risk"):
            self.assertTrue(self.env.ref(xmlid).view_mode.startswith("kanban"))
        form = arch("tk.iso.nonconformity", "form")
        self.assertTrue(form.xpath("//field[@name='tk_iso_header_html']"))
        self.assertTrue(arch("tk.iso.document", "form").xpath("//field[@name='tk_iso_header_html']"))

    def test_record_links_have_their_model_in_the_view(self):
        # a record link (Many2oneReference) without its model field in the same view crashes the screen
        missing = []
        views = self.env["ir.ui.view"].search([("model", "=like", "tk.iso.%"), ("type", "in", ("form", "list"))])
        for view in views:
            Model = self.env.get(view.model)
            if Model is None:
                continue
            arch = etree.fromstring(Model.get_view(view.id, view.type)["arch"])
            names = {node.get("name") for node in arch.iter("field")}
            for name in names:
                field = Model._fields.get(name)
                if field is not None and field.type == "many2one_reference" and field.model_field not in names:
                    missing.append(f"{view.xml_id or view.name}: {name} needs {field.model_field}")
        self.assertFalse(missing, "\n".join(missing))
