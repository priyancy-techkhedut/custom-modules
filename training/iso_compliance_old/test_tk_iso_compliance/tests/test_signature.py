# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import IsoRecordCommon


@tagged("post_install", "-at_install")
class TestSignature(IsoRecordCommon):

    def setUp(self):
        super().setUp()
        self.record = self.new_record()
        self.record._iso_move("open")

    def attempts(self, success=None):
        domain = [("user_id", "=", self.user.id)]
        if success is not None:
            domain.append(("success", "=", success))
        return self.env["tk.iso.signature.attempt"].sudo().search(domain)

    def test_sign_and_close(self):
        _wizard, result = self.sign(self.record, "closed")
        self.assertEqual(result["type"], "ir.actions.act_window_close")
        self.assertEqual(self.record.state, "closed")
        signature = self.env["tk.iso.signature"].sudo().search([("res_id", "=", self.record.id),
                                                                ("res_model", "=", self.record._name)])
        self.assertEqual((signature.user_id, signature.meaning_id.code, signature.method),
                         (self.user, "closed", "password"))
        self.assertEqual(signature.reason, "Checked and correct")
        self.assertTrue(signature.is_valid)
        self.assertEqual(self.record.signature_status, "valid")
        self.assertTrue(self.trail(self.record, "signature"))
        self.assertEqual(len(self.attempts(success=True)), 1)

    def test_wrong_login_with_the_right_password_fails(self):
        # F7: login and password every time, both checked
        wizard, result = self.sign(self.record, "closed", login=self.iso_users["admin"].login)
        self.assertEqual(result["res_id"], wizard.id, "the wizard is shown again")
        self.assertTrue(wizard.error_message)
        self.assertEqual(self.record.state, "open")
        self.assertFalse(self.env["tk.iso.signature"].sudo().search([("res_id", "=", self.record.id)]))
        self.assertEqual(len(self.attempts(success=False)), 1)
        self.assertTrue(self.trail(self.record, "signature_failed"))

    def test_wrong_password_fails(self):
        self.sign(self.record, "closed", password="not-the-password")
        self.assertEqual(self.record.state, "open")
        self.assertEqual(len(self.attempts(success=False)), 1)

    def test_lockout_after_three_failures(self):
        for _attempt in range(3):
            self.sign(self.record, "closed", password="wrong")
        activities = self.user.partner_id.sudo().activity_ids
        self.assertIn(self.iso_users["admin"], activities.user_id, "administrators are told")
        with self.assertRaises(UserError):
            self.sign(self.record, "closed")                 # even with the right password
        self.assertEqual(self.record.state, "open")

    def test_meaning_must_match_the_step(self):
        action = self.record._iso_action_move("closed")
        context = dict(action["context"], default_meaning_code="approved")
        wizard = self.env["tk.iso.sign.wizard"].with_user(self.user).with_context(context).create({"reason": "x"})
        with self.assertRaises(UserError):
            wizard.with_context(login=self.user.login, password=self.user.login).action_sign()

    def test_reason_is_required(self):
        with self.assertRaises(UserError):
            self.sign(self.record, "closed", reason="   ")

    def test_signature_breaks_when_signed_values_change(self):
        self.sign(self.record, "closed")
        self.assertEqual(self.record.signature_status, "valid")
        admin = self.iso_users["admin"]
        self.sign(self.record.with_user(admin), "open", user=admin, meaning="reopened", reason="Typo in amount")
        self.record.amount = 11.0
        self.record.invalidate_recordset(["signature_status"])
        self.assertEqual(self.record.signature_status, "broken", "the values no longer match the last signature")
        self.sign(self.record, "closed")
        self.record.invalidate_recordset(["signature_status"])
        self.assertEqual(self.record.signature_status, "valid")
        self.assertEqual(self.record.signature_count, 3)
