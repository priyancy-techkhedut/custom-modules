# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tools.permits import iso_permit

from .common import IsoRecordCommon


@tagged("post_install", "-at_install")
class TestLockAndHistory(IsoRecordCommon):

    def closed_record(self):
        with iso_permit("settings", self.company):
            self.company.tk_iso_signature_meaning_ids = [(5,)]
        record = self.new_record()
        record._iso_move("open")
        record._iso_move("closed")
        self.company.tk_iso_signature_meaning_ids = self.env["tk.iso.signature.meaning"].search([])
        return record

    def test_locked_record_refuses_edits(self):
        record = self.closed_record()
        self.assertTrue(record.is_locked)
        with self.assertRaises(UserError):
            record.name = "changed"
        with self.assertRaises(UserError):
            record.with_context(iso_reopen=True).name = "changed"
        with self.assertRaises(UserError):
            record.unlink()
        record.evidence_note = "Photo of the relabelled pallet"      # evidence stays writable
        record.message_post(body="Chatter still works")

    def test_reopen_needs_the_group_and_a_signature(self):
        record = self.closed_record()
        with self.assertRaises(UserError):
            self.sign(record, "open", meaning="reopened")        # a plain user may not reopen
        admin = self.iso_users["admin"]
        self.sign(record.with_user(admin), "open", user=admin, meaning="reopened", reason="Wrong lot recorded")
        self.assertEqual(record.state, "open")
        self.assertFalse(record.is_locked)
        signature = self.env["tk.iso.signature"].sudo().search(
            [("res_model", "=", record._name), ("res_id", "=", record.id)])
        self.assertEqual(signature.meaning_id.code, "reopened")
        self.assertEqual(json.loads(self.trail(record, "transition")[-1].payload)["reason"], "Wrong lot recorded")

    def test_field_history(self):
        tag = self.env["res.partner.category"].create({"name": "Supplier issue"})
        record = self.new_record()
        created = self.trail(record, "create")
        self.assertEqual(json.loads(created.payload)["values"]["amount"], 10.0)
        record.write({"amount": 12.5, "tag_ids": [(4, tag.id)], "evidence_note": "not audited"})
        change = self.trail(record, "write")
        self.assertEqual(json.loads(change.payload)["changes"], {"amount": [10.0, 12.5], "tag_ids": [[], [tag.id]]})
        record.write({"amount": 12.5})
        self.assertEqual(len(self.trail(record, "write")), 1, "no entry when nothing changed")

    def test_history_profiles(self):
        with iso_permit("settings", self.company):
            self.company.tk_iso_audit_profile = "minimal"
        record = self.new_record()
        record.amount = 99
        self.assertFalse(self.trail(record, "write"))
        self.assertEqual(json.loads(self.trail(record, "create").payload)["values"], {})
        self.company.tk_iso_audit_profile = "regulated"
        record.evidence_note = "now every stored field counts"
        self.assertIn("evidence_note", json.loads(self.trail(record, "write").payload)["changes"])
