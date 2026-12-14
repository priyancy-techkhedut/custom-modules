# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from ..tools.permits import iso_permit
from .common import IsoCommon


class OperationCommon(IsoCommon):
    """Nonconformities of the test company, handled by the ISO user and closed by the manager."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = cls.iso_users["user"]
        cls.manager = cls.iso_users["manager"]
        cls.welding = cls.env["tk.iso.process"].create({"code": "WLD", "name": "Welding", "company_id": cls.company.id})
        cls.supplier = cls.env["res.partner"].create({"name": "Castings Ltd", "is_company": True,
                                                      "email": "quality@castings.example.com"})
        cls.customer = cls.env["res.partner"].create({"name": "Machine Builder AG", "is_company": True,
                                                      "email": "buyer@machines.example.com"})

    def new_nc(self, user=None, **vals):
        return self.env["tk.iso.nonconformity"].with_user(user or self.user).create({
            "title": "Cracked fillet weld", "company_id": self.company.id, "process_id": self.welding.id,
            "owner_id": self.user.id, **vals})

    def contain(self, nc):
        nc.containment = "12 frames on hold, tagged red."
        nc.action_contain()
        nc.action_verify_containment()
        nc.action_investigate()

    def concluded_rca(self, nc, category="method"):
        nc.action_open_rca()
        rca = nc.rca_id
        rca.write({"method": "fishbone", "conclusion": "No preheat for plates over 25 mm.",
                   "cause_ids": [fields.Command.create({"name": "No preheat", "category": category, "verified": True,
                                                        "root_cause": True})]})
        rca.action_conclude()
        return rca

    def effective_capa(self, nc, action_type="correction"):
        capa = self.env["tk.iso.capa"].with_user(self.user).create({
            "title": "Reweld the frames", "company_id": self.company.id, "nc_id": nc.id, "action_type": action_type,
            "description": "Grind out and reweld", "due_date": fields.Date.today(),
            "effectiveness_criterion": "No crack in the next 50 frames", "effectiveness_check_on": fields.Date.today()})
        capa.action_plan()
        capa.action_start()
        capa.action_implemented()
        capa.action_check()
        capa.effectiveness_result = "All 12 frames passed the dye penetrant test."
        with iso_permit(("signed", "verified"), capa):
            capa._iso_move("effective")
        return capa


@tagged("post_install", "-at_install")
class TestNonconformity(OperationCommon):

    def test_numbering_and_containment(self):
        nc = self.new_nc()
        self.assertTrue(nc.name.startswith("NCR/"))
        self.assertEqual((nc.state, nc.severity, nc.rca_required), ("draft", "minor", False))
        with self.assertRaises(ValidationError):
            nc.action_contain()                                 # no containment yet
        nc.containment = "Frames on hold."
        nc.action_contain()
        with self.assertRaises(ValidationError):
            nc.action_investigate()                             # containment not verified
        nc.with_user(self.manager).action_verify_containment()
        self.assertEqual(nc.containment_verified_by_id, self.manager)
        nc.action_investigate()
        self.assertEqual(nc.state, "investigating")

    def test_minor_without_rca_needs_a_reason_and_an_action(self):
        nc = self.new_nc()
        self.contain(nc)
        with self.assertRaises(ValidationError):
            nc.action_plan()                                    # no RCA and no reason
        nc.no_rca_reason = "One mislabelled box, label printer fixed."
        with self.assertRaises(ValidationError):
            nc.action_plan()                                    # no action planned
        capa = self.effective_capa(nc)
        nc.action_plan()
        nc.action_verify()
        with self.assertRaises(ValidationError):
            nc._iso_move("closed")                              # costs neither entered nor waived
        nc.sudo().cost_waived = True
        with self.assertRaises(UserError):
            nc._iso_move("closed")                              # closing needs a signature
        self.sign(nc.with_user(self.manager).action_close(), self.manager, "Checked and closed")
        self.assertEqual((nc.state, nc.is_locked, nc.signature_status), ("closed", True, "valid"))
        self.assertEqual(capa.state, "effective")
        with self.assertRaises(UserError):
            nc.title = "changed after closing"
        # linking the closed record to the clause it evidences stays possible (audit preparation)
        standard = self.env["tk.iso.standard"].create({"code": "99002", "name": "Test standard"})
        edition = self.env["tk.iso.standard.edition"].create({"standard_id": standard.id, "year": 2015,
                                                              "status": "current"})
        clause = self.env["tk.iso.clause"].create({"edition_id": edition.id, "number": "10.2", "title": "NC"})
        nc.clause_ids = [fields.Command.link(clause.id)]
        self.assertEqual(nc.clause_ids, clause)

    def test_major_needs_a_concluded_rca(self):
        nc = self.new_nc(severity="major")
        self.assertTrue(nc.rca_required)
        self.contain(nc)
        nc.no_rca_reason = "Not a reason for a major NCR"
        self.effective_capa(nc, "corrective")
        with self.assertRaises(ValidationError):
            nc.action_plan()
        nc.action_open_rca()
        self.assertEqual(nc.rca_id.method, "fishbone")
        with self.assertRaises(ValidationError):
            nc.action_plan()                                    # analysis not concluded
        self.concluded_rca(nc)
        nc.action_plan()
        self.assertEqual(nc.root_cause, "No preheat for plates over 25 mm.")

    def test_close_waits_for_actions_and_dispositions(self):
        nc = self.new_nc()
        self.contain(nc)
        nc.no_rca_reason = "Isolated"
        capa = self.env["tk.iso.capa"].with_user(self.user).create({
            "title": "Reweld", "company_id": self.company.id, "nc_id": nc.id, "action_type": "correction",
            "description": "Reweld", "due_date": fields.Date.today()})
        nc.action_plan()
        with self.assertRaises(ValidationError):
            nc.action_verify()                                  # the action is still a draft
        capa.action_plan()
        capa.action_start()
        capa.action_implemented()
        line = self.env["tk.iso.nc.disposition"].with_user(self.user).create({
            "nc_id": nc.id, "item_description": "Frames B-12", "qty": 12, "decision": "rework"})
        with self.assertRaises(ValidationError):
            nc.action_verify()                                  # disposition not decided
        with iso_permit(("signed", "approved"), line):
            line._iso_move("approved")
        nc.action_verify()
        nc.sudo().cost_waived = True
        with iso_permit(("signed", "closed"), nc), self.assertRaises(ValidationError):
            nc._iso_move("closed")                              # action not effective, disposition not done
        capa.action_check()
        capa.effectiveness_result = "Frames pass"
        with iso_permit(("signed", "verified"), capa):
            capa._iso_move("effective")
        line.write({"executed_on": fields.Date.today(), "execution_note": "Reworked in cell 2", "reverified": True})
        line.action_execute()
        with iso_permit(("signed", "closed"), nc):
            nc._iso_move("closed")
        self.assertEqual(nc.state, "closed")

    def test_dispositions(self):
        nc = self.new_nc()
        Disposition = self.env["tk.iso.nc.disposition"].with_user(self.user)
        concession = Disposition.create({"nc_id": nc.id, "item_description": "Frames B-12", "qty": 4,
                                         "decision": "concession"})
        self.assertEqual(concession.uom_id, self.env.ref("uom.product_uom_unit"))
        with iso_permit(("signed", "approved"), concession), self.assertRaises(ValidationError):
            concession._iso_move("approved")                    # no concession reference
        concession.write({"concession_ref": "Customer deviation D-2026-14", "reason": "Cosmetic only"})
        with self.assertRaises(UserError):
            concession._iso_move("approved")                    # approving is signed
        self.sign(concession.with_user(self.manager).action_approve(), self.manager, "Customer agreed")
        self.assertEqual((concession.state, concession.approved_by_id), ("approved", self.manager))
        with self.assertRaises(UserError):
            concession.qty = 5                                  # the decision is locked
        concession.write({"executed_on": fields.Date.today(), "execution_note": "Shipped with deviation note"})
        concession.action_execute()
        rework = Disposition.create({"nc_id": nc.id, "item_description": "Frames B-12", "qty": 8, "decision": "rework"})
        with iso_permit(("signed", "approved"), rework):
            rework._iso_move("approved")
        rework.write({"executed_on": fields.Date.today(), "execution_note": "Rewelded"})
        with self.assertRaises(ValidationError):
            rework.action_execute()                             # reworked items must be checked again
        rework.reverified = True
        rework.action_execute()
        with self.assertRaises(ValidationError):
            Disposition.create({"nc_id": nc.id, "item_description": "x", "qty": 0, "decision": "scrap"})

    def test_reader_raises_and_sees_only_own(self):
        reader = self.iso_users["reader"]
        own = self.new_nc(user=reader, owner_id=False)
        other = self.new_nc()
        NC = self.env["tk.iso.nonconformity"].with_user(reader)
        self.assertEqual(NC.search([("id", "in", (own | other).ids)]), own)
        with self.assertRaises(AccessError):
            own.with_user(reader).title = "edited"

    def test_raise_from_concern_and_out_of_tolerance(self):
        concern, _code = self.env["tk.iso.concern"]._tk_iso_report(self.company, "quality", "Stamps applied early",
                                                                   reporter=self.user)
        concern = self.env["tk.iso.concern"].browse(concern.id)        # drop the report's company context
        concern.write({"triage_level": "medium", "assignee_id": self.manager.id})
        concern.action_triage()
        action = concern.with_user(self.manager).action_raise_ncr()
        nc = self.env["tk.iso.nonconformity"].browse(action["res_id"])
        self.assertEqual((nc.source, nc.concern_id, concern.nc_ids), ("concern", concern, nc))
        self.assertNotIn(self.user.name, nc.description or "", "the reporter is never copied to the NCR")

        gauge = self.env["tk.iso.equipment"].create({"code": "PG-9", "name": "Gauge", "tolerance": 0.25,
                                                     "company_id": self.company.id, "process_id": self.welding.id})
        calibration = self.env["tk.iso.calibration"].create({"equipment_id": gauge.id, "as_found_error": 0.6,
                                                              "as_left_error": 0.1})
        calibration.action_done()
        assessment = calibration.oot_assessment_id
        assessment.write({"affected_note": "Pressure tests 4410-4432", "decision": "recheck",
                          "decision_note": "Re-test the frames in stock"})
        with iso_permit(("signed", "verified"), assessment):
            assessment._iso_move("decided")
        action = assessment.action_raise_ncr()                   # also once the assessment is decided (locked)
        nc = self.env["tk.iso.nonconformity"].browse(action["res_id"])
        self.assertEqual((nc.source, nc.oot_assessment_id, nc.reference), ("calibration", assessment, gauge))
        self.assertEqual(assessment.nc_ids, nc)


@tagged("post_install", "-at_install")
class TestRecurrence(OperationCommon):

    def test_same_item_is_a_repeat_and_raises_severity_once(self):
        first = self.new_nc(item_ref="FR-B12", process_id=False)
        second = self.new_nc(item_ref="fr-b12 ", process_id=False)
        self.assertEqual(second.recurrence_of_id, first)
        self.assertEqual((second.severity, second.severity_escalated, second.rca_required), ("major", True, True))
        self.assertEqual(first.repeat_ids, second)
        self.assertTrue(self.trail(second, "recurrence"))
        third = self.new_nc(item_ref="FR-B12", process_id=False)
        self.assertEqual(third.recurrence_of_id, second, "linked to the latest earlier one")
        # the smart button counts and lists the whole chain, whichever NCR of it is open
        for nc in (first, second, third):
            nc.invalidate_recordset(["repeat_count"])
            self.assertEqual(nc.repeat_count, 2, nc.name)
            self.assertEqual(set(nc.action_open_repeats()["domain"][0][2]), {first.id, second.id, third.id})
        third.severity = "minor"
        third.action_check_recurrence()
        self.assertEqual(third.severity, "minor", "escalated once only")

    def test_keys_and_window(self):
        first = self.new_nc(nc_type="process")
        self.assertEqual(self.new_nc(nc_type="process").recurrence_of_id, first, "same process and type")
        self.assertFalse(self.new_nc(nc_type="system").recurrence_of_id, "same process, other type")
        supplier_nc = self.new_nc(process_id=False, partner_id=self.supplier.id, source="supplier")
        contact = self.env["res.partner"].create({"name": "QA desk", "parent_id": self.supplier.id})
        self.assertEqual(self.new_nc(process_id=False, partner_id=contact.id).recurrence_of_id, supplier_nc,
                         "a contact of the same supplier")
        self.company.tk_iso_recurrence_days = 30
        old = self.new_nc(process_id=False, item_ref="OLD-1", detected_on=fields.Date.today() - timedelta(days=60))
        self.assertFalse(self.new_nc(process_id=False, item_ref="OLD-1").recurrence_of_id, "outside the window")
        self.assertTrue(old)

    def test_same_cause_in_the_process_after_the_analysis(self):
        first = self.new_nc(severity="major", nc_type="product")
        self.contain(first)
        self.concluded_rca(first, category="machine")
        second = self.new_nc(severity="major", nc_type="system")      # same process, other type: no repeat yet
        self.assertFalse(second.recurrence_of_id)
        self.contain(second)
        second.action_open_rca()
        second.rca_id.write({"method": "fishbone", "conclusion": "Worn wire feeder",
                             "cause_ids": [fields.Command.create({"name": "Feeder", "category": "machine",
                                                                  "verified": True, "root_cause": True})]})
        second.rca_id.action_conclude()
        self.assertEqual(second.recurrence_of_id, first, "the concluded cause revealed the repeat")
        self.assertEqual(second.severity, "critical")
