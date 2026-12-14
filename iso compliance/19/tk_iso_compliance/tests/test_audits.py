# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from .common import IsoStandardsCommon


class AuditCommon(IsoStandardsCommon):
    """Audits of the test standard, run by a qualified lead auditor; the process owner owns welding and painting."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.auditor = cls.iso_users["auditor"]
        cls.owner = cls.iso_users["process_owner"]
        cls.manager = cls.iso_users["manager"]
        Process = cls.env["tk.iso.process"]
        cls.welding = Process.create({"code": "WLD", "name": "Welding", "company_id": cls.company.id,
                                      "owner_id": cls.owner.id})
        cls.painting = Process.create({"code": "PNT", "name": "Painting", "company_id": cls.company.id,
                                       "owner_id": cls.owner.id})
        cls.env["tk.iso.auditor.qualification"].create({
            "user_id": cls.auditor.id, "company_id": cls.company.id, "lead": True,
            "standard_ids": [Command.set(cls.standard.ids)]})
        cls.checklist = cls.env["tk.iso.audit.checklist"].create({
            "name": "Test checklist", "edition_id": cls.edition_old.id,
            "question_ids": [Command.create({"clause_id": cls.old["4.1"].id, "question": "Is the context known?"}),
                             Command.create({"clause_id": cls.old["8.3"].id, "question": "Is design controlled?"})]})

    def setUp(self):
        super().setUp()
        self.company_standard = self.make_company_standard()

    def new_audit(self, **vals):
        return self.env["tk.iso.audit"].with_user(self.auditor).create({
            "title": "Welding process audit", "company_id": self.company.id,
            "company_standard_id": self.company_standard.id, "process_ids": [Command.set(self.welding.ids)],
            "scope": "Welding of frames, all shifts.", "date_start": fields.Date.today(),
            "checklist_id": self.checklist.id,
            "team_ids": [Command.create({"user_id": self.auditor.id, "role": "lead"})], **vals})

    def start(self, audit):
        audit.action_plan()
        audit.action_load_checklist()
        audit.opening_at = fields.Datetime.now()
        audit.action_start()
        return audit

    def reporting_audit(self):
        """In reporting, with one compliant line and one minor nonconformity finding (clause 6.1)."""
        audit = self.start(self.new_audit(criteria_clause_ids=[Command.set((self.old["4.1"] | self.old["6.1"]).ids)]))
        compliant, gap = audit.line_ids
        compliant.action_compliant()
        gap.evidence_note = "No risk register for welding."
        gap.action_nc()
        audit.action_report()
        return audit


@tagged("post_install", "-at_install")
class TestAudits(AuditCommon):

    def test_plan_needs_scope_lead_independence_and_qualification(self):
        audit = self.new_audit(team_ids=[], scope=False)
        self.assertTrue(audit.name.startswith("AUD/"))
        with self.assertRaises(ValidationError):
            audit.action_plan()                                   # no scope
        audit.scope = "Welding of frames."
        with self.assertRaises(ValidationError):
            audit.action_plan()                                   # no lead auditor
        # ISO 19011: nobody audits a process they own
        audit.team_ids = [Command.create({"user_id": self.owner.id, "role": "lead"})]
        self.assertEqual(audit.lead_auditor_id, self.owner)
        self.assertFalse(audit.team_ids.independence_ok)
        with self.assertRaises(ValidationError) as caught:
            audit.action_plan()
        self.assertIn(self.owner.name, str(caught.exception))
        # independent, but an expired qualification does not count
        self.env["tk.iso.auditor.qualification"].create({
            "user_id": self.manager.id, "company_id": self.company.id, "lead": True,
            "valid_until": fields.Date.today() - timedelta(days=1)})
        audit.team_ids.user_id = self.manager
        self.assertTrue(audit.team_ids.independence_ok)
        self.assertFalse(audit.team_ids.qualified)
        with self.assertRaises(ValidationError):
            audit.action_plan()
        # observers need no qualification; a certification audit uses the body's own auditors
        audit.team_ids = [Command.create({"user_id": self.owner.id, "role": "observer"})]
        audit.party = "third"
        audit.action_plan()
        self.assertEqual(audit.state, "planned")

    def test_checklist_runner_and_findings(self):
        audit = self.new_audit(criteria_clause_ids=[Command.set((self.old["4.1"] | self.old["6.1"]).ids)])
        audit.action_plan()
        audit.action_load_checklist()
        # the 4.1 question, plus the guidance of 6.1 that has no question; 8.3 is outside the criteria
        self.assertEqual(audit.line_ids.mapped("clause_number"), ["4.1", "6.1"])
        self.assertEqual(audit.line_ids.mapped("question"), ["Is the context known?", "Guidance 6.1"])
        audit.action_load_checklist()
        self.assertEqual(len(audit.line_ids), 2, "loading twice adds nothing")
        self.assertEqual(audit.line_ids[0].display_name, "4.1 · Is the context known?")   # the runner's breadcrumb
        with self.assertRaises(UserError):
            audit.line_ids[0].action_compliant()                  # scored only while in progress
        with self.assertRaises(ValidationError):
            audit.action_start()                                  # no opening meeting yet
        audit.opening_at = fields.Datetime.now()
        audit.action_start()
        with self.assertRaises(UserError):
            audit.team_ids.role = "observer"                      # the team is fixed once started
        with self.assertRaises(UserError):
            audit.action_load_checklist()
        evidence = audit.line_ids[0].action_open_evidence()
        self.assertEqual((evidence["res_id"], evidence["target"]), (audit.line_ids[0].id, "new"))
        runner = audit.action_run()
        self.assertEqual(runner["views"][0][0],
                         self.env.ref("tk_iso_compliance.tk_iso_audit_line_view_kanban_runner").id)
        with self.assertRaises(ValidationError):
            audit.action_report()                                 # lines not scored
        compliant, gap = audit.line_ids
        compliant.action_compliant()
        gap.evidence_note = "No risk register for welding."
        gap.action_nc()
        gap.action_nc()
        finding = audit.finding_ids
        self.assertEqual(len(finding), 1, "scoring again opens no second finding")
        self.assertTrue(finding.name.startswith("FND/"))
        self.assertEqual((finding.grade, finding.clause_id, finding.evidence),
                         ("minor", self.old["6.1"], "No risk register for welding."))
        self.assertEqual((audit.compliance_rate, audit.nc_count, audit.scored_count), (50.0, 1, 2))
        # a score written on the form (or replayed after working offline) opens its finding too (D86)
        compliant.write({"score": "observation", "evidence_note": "Context review is two years old."})
        self.assertEqual(compliant.finding_ids.mapped("grade"), ["observation"])
        audit.action_report()
        self.assertEqual(audit.state, "reporting")

    def test_close_needs_ncrs_conclusion_and_the_lead_signature(self):
        audit = self.reporting_audit()
        finding = audit.finding_ids
        with self.assertRaises(ValidationError):
            audit.action_close()                                  # the finding has no NCR yet
        action = finding.action_raise_ncr()
        nc = finding.nc_id
        self.assertEqual(action["res_id"], nc.id)
        self.assertEqual((nc.source, nc.severity, nc.process_id, nc.owner_id, nc.reference),
                         ("audit", "minor", self.welding, self.owner, audit))
        self.assertEqual(nc.clause_ids, self.old["6.1"])
        finding.action_raise_ncr()
        self.assertEqual(finding.nc_id, nc, "raised once")
        with self.assertRaises(ValidationError):
            audit.action_close()                                  # no conclusion
        audit.write({"summary": "<p>Effective, with one gap in risk planning.</p>",
                     "closing_at": fields.Datetime.now()})
        with self.assertRaises(ValidationError):
            audit.with_user(self.manager).action_close()          # only the lead auditor signs
        self.sign(audit.action_close(), self.auditor)
        self.assertEqual(audit.state, "closed")
        signature = self.env["tk.iso.signature"].search([("res_model", "=", audit._name), ("res_id", "=", audit.id)])
        self.assertEqual((signature.user_id, signature.meaning_id.code), (self.auditor, "approved"))
        # the closed audit, its checklist and its findings are frozen
        with self.assertRaises(UserError):
            finding.statement = "Rewritten later"
        with self.assertRaises(UserError):
            audit.line_ids[0].evidence_note = "Rewritten later"
        with self.assertRaises(UserError):
            self.env["tk.iso.audit.finding"].with_user(self.auditor).create({"audit_id": audit.id,
                                                                            "statement": "Late finding"})
        report, _format = self.env["ir.actions.report"]._render_qweb_pdf(
            "tk_iso_compliance.action_report_tk_iso_audit_report", audit.ids)
        self.assertIn(audit.name.encode(), report)

    def test_observations_need_no_ncr(self):
        audit = self.start(self.new_audit())
        audit.line_ids[0].action_observation()
        audit.line_ids[1].action_na()
        self.assertEqual(audit.finding_ids.grade, "observation")
        with self.assertRaises(UserError):
            audit.finding_ids.action_raise_ncr()
        self.assertEqual(audit.compliance_rate, 0.0, "an observation is scored, not compliant")
        audit.action_report()
        audit.write({"summary": "<p>Conforming.</p>", "closing_at": fields.Datetime.now()})
        self.sign(audit.action_close(), self.auditor)
        self.assertEqual(audit.state, "closed")

    def test_programme_proposes_audits_by_risk(self):
        Programme = self.env["tk.iso.audit.programme"].with_user(self.auditor)
        programme = Programme.create({"name": "Audit programme", "company_id": self.company.id})
        with self.assertRaises(ValidationError):
            programme.action_activate()                           # no standard
        programme.company_standard_ids = [Command.set(self.company_standard.ids)]
        programme.action_activate()
        # months between audits: by the highest open risk, halved after three NCRs in a year
        matrix = self.env["tk.iso.risk.matrix"].search([("company_id", "=", self.company.id)])
        self.env["tk.iso.risk"].create({"title": "Porosity", "company_id": self.company.id, "matrix_id": matrix.id,
                                        "process_id": self.welding.id, "likelihood": 4, "impact": 4})
        self.assertEqual(programme._tk_iso_process_frequency(self.welding), 6)
        self.assertEqual(programme._tk_iso_process_frequency(self.painting), 12)
        for _number in range(3):
            self.env["tk.iso.nonconformity"].create({"title": "Paint runs", "company_id": self.company.id,
                                                     "process_id": self.painting.id, "owner_id": self.owner.id})
        self.assertEqual(programme._tk_iso_process_frequency(self.painting), 6)
        programme.frequency_basis = "fixed"
        self.assertEqual(programme._tk_iso_process_frequency(self.welding), 12)
        programme.frequency_basis = "risk_based"
        # painting was audited today, so it is next due in six months; welding was never audited
        self.start(self.new_audit(process_ids=[Command.set(self.painting.ids)], title="Painting audit"))
        today = fields.Date.today()
        proposed = programme.action_propose()
        if (today + relativedelta(months=6)).year > today.year:
            self.assertEqual(proposed.process_ids, self.welding)
        self.assertIn(self.welding, proposed.process_ids)
        audit = proposed.filtered(lambda proposal: proposal.process_ids == self.welding)
        self.assertEqual((audit.state, audit.proposed, audit.programme_id, audit.date_start),
                         ("draft", True, programme, today))
        self.assertFalse(programme.action_propose().filtered(lambda proposal: proposal.process_ids == self.welding),
                         "a process with a draft audit gets no second proposal")
        self.assertEqual(programme.audit_count, len(programme.audit_ids))
