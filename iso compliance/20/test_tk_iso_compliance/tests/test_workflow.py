# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tools.permits import iso_permit

from .common import IsoRecordCommon


@tagged("post_install", "-at_install")
class TestWorkflow(IsoRecordCommon):

    def test_create_forces_the_first_status(self):
        # F2: imports, RPC and portal cannot create a record past its first status
        record = self.Record.create({"name": "x", "state": "closed"})
        self.assertEqual(record.state, "draft")
        self.assertTrue(record.state_date)

    def test_copy_starts_again(self):
        record = self.new_record()
        record._iso_move("open")
        self.assertEqual(record.copy().state, "draft")

    def test_allowed_and_refused_moves(self):
        record = self.new_record()
        with self.assertRaises(UserError):
            record._iso_move("closed")              # not allowed from draft
        record._iso_move("open")
        self.assertEqual(record.state, "open")
        move = self.trail(record, "transition")
        self.assertEqual(json.loads(move.payload), {"from": "draft", "to": "open", "reason": ""})

    def test_state_write_goes_through_the_guards(self):
        # kanban drags, imports and offline replays write the state directly
        record = self.new_record()
        record.write({"state": "open"})
        self.assertEqual(record.state, "open")
        self.assertEqual(len(self.trail(record, "transition")), 1)
        record.write({"state": "open"})                    # dropped in its own column: nothing happens
        self.assertEqual(len(self.trail(record, "transition")), 1)
        with self.assertRaises(UserError):
            record.write({"state": "draft"})               # not an allowed move
        with self.assertRaises(UserError):
            record.write({"state": "cancelled", "name": "y"})   # status must change on its own

    def test_forged_context_does_not_skip_guards(self):
        record = self.new_record()
        record._iso_move("open")
        forged = record.with_context(iso_transition=True, tk_iso_permit="transition", iso_agent_id=1)
        with self.assertRaises(UserError):
            forged.write({"state": "closed"})          # closing still needs a signature
        self.assertEqual(record.state, "open")

    def test_guard_blocks_the_move(self):
        with iso_permit("settings", self.company):
            self.company.tk_iso_signature_meaning_ids = [(5,)]      # no signature, so the guard is reached
        record = self.new_record(description=False)
        record._iso_move("open")
        with self.assertRaises(ValidationError):
            record._iso_move("closed")
        record.description = "Now described"
        record._iso_move("closed")
        self.assertEqual(record.state, "closed")

    def test_signature_needed_when_configured(self):
        record = self.new_record()
        record._iso_move("open")
        with self.assertRaises(UserError):
            record._iso_move("closed")
        action = record._iso_action_move("closed")
        self.assertEqual(action["res_model"], "tk.iso.sign.wizard")
        with iso_permit("settings", self.company):
            self.company.tk_iso_signature_meaning_ids = [(5,)]
        self.assertTrue(record._iso_action_move("closed"))
        self.assertEqual(record.state, "closed")

    def test_delete_only_in_first_status(self):
        draft = self.new_record()
        started = self.new_record()
        started._iso_move("open")
        with self.assertRaises(UserError):
            started.unlink()
        draft_id = draft.id
        draft.unlink()
        deleted = self.env["tk.iso.audit.log"].sudo().search(
            [("res_model", "=", "tk.iso.test.record"), ("res_id", "=", draft_id), ("event", "=", "unlink")])
        self.assertEqual(json.loads(deleted.payload)["values"]["name"], "NCR hold tag")
