# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from ..tools.permits import iso_actor, iso_permit
from ..tools.permits import iso_permit
from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestTrail(IsoCommon):

    def test_append_writes_a_hashed_entry(self):
        Log = self.env["tk.iso.audit.log"]
        entry = Log._append(self.company, "verify", {"b": 2, "a": 1})
        self.assertEqual(entry.company_id, self.company)
        self.assertEqual(entry.res_model, "res.company")
        self.assertEqual(entry.res_id, self.company.id)
        self.assertEqual(entry.actor_kind, "user")
        self.assertEqual(entry.payload, '{"a":1,"b":2}', "canonical JSON: sorted keys, no spaces")
        self.assertEqual(len(entry.entry_hash), 64)
        recomputed = Log._entry_hash({
            "company_id": entry.company_id.id, "at": entry.at.strftime("%Y-%m-%d %H:%M:%S"),
            "user_id": entry.user_id.id, "actor_kind": entry.actor_kind, "actor_ref": entry.actor_ref,
            "res_model": entry.res_model, "res_id": entry.res_id, "event": entry.event, "payload": entry.payload,
        })
        self.assertEqual(recomputed, entry.entry_hash)
        self.assertFalse(entry.seal_id)

    def test_actor_is_recorded(self):
        with iso_actor("agent", 7):
            entry = self.env["tk.iso.audit.log"]._append(self.company, "verify", {})
        self.assertEqual((entry.actor_kind, entry.actor_ref), ("agent", "7"))

    def test_entries_are_written_by_append_only(self):
        Log = self.env["tk.iso.audit.log"]
        vals = {"company_id": self.company.id, "at": "2026-01-01 00:00:00", "user_id": self.env.uid,
                "actor_kind": "user", "res_model": "res.company", "res_id": self.company.id,
                "event": "verify", "payload": "{}", "entry_hash": "x"}
        with self.assertRaises(AccessError):
            Log.sudo().create(vals)
        with self.assertRaises(AccessError):
            Log.sudo().with_context(iso_transition=True, tk_iso_permit="trail").create(vals)
        entry = Log._append(self.company, "verify", {})
        with self.assertRaises(UserError):
            entry.sudo().write({"payload": "{}"})
        with self.assertRaises(UserError):
            entry.sudo().write({"seal_id": False})
        with self.assertRaises(UserError):
            entry.sudo().unlink()

    def test_readers_cannot_see_the_trail(self):
        Log = self.env["tk.iso.audit.log"]
        Log._append(self.company, "verify", {})
        self.assertFalse(Log.with_user(self.iso_users["user"]).has_access("read"))
        self.assertTrue(Log.with_user(self.iso_users["auditor"]).search_count([("company_id", "=", self.company.id)]))
        for operation in ("create", "write", "unlink"):
            self.assertFalse(Log.with_user(self.iso_users["admin"]).has_access(operation), operation)

    def test_settings_changes_are_logged(self):
        before = len(self.trail(self.company, "settings"))
        with iso_permit("settings", self.company):       # more attempts weakens the lockout: a signed change
            self.company.tk_iso_lockout_attempts = 5
        entries = self.trail(self.company, "settings")
        self.assertEqual(len(entries), before + 1)
        self.assertEqual(json.loads(entries[-1].payload)["changes"]["tk_iso_lockout_attempts"], [3, 5])
        with iso_permit("settings", self.company):
            self.company.tk_iso_lockout_attempts = 5
        self.assertEqual(len(self.trail(self.company, "settings")), before + 1, "unchanged values write nothing")

    def test_new_and_existing_companies_get_defaults(self):
        meanings = self.env["tk.iso.signature.meaning"].search([])
        self.assertEqual(len(meanings), 7)
        for company in (self.env.ref("base.main_company"), self.company):
            self.assertEqual(company.tk_iso_signature_meaning_ids, meanings, company.name)
            self.assertEqual(company.tk_iso_reopen_group_id, self.env.ref("tk_iso_compliance.group_iso_admin"))
            self.assertEqual(company.tk_iso_audit_profile, "standard")
            self.assertEqual((company.tk_iso_lockout_attempts, company.tk_iso_lockout_minutes), (3, 15))

    def test_signatures_need_the_sign_permit(self):
        Signature = self.env["tk.iso.signature"]
        vals = {"company_id": self.company.id, "res_model": "res.company", "res_id": self.company.id,
                "user_id": self.env.uid, "meaning_id": self.env.ref("tk_iso_compliance.signature_meaning_approved").id,
                "reason": "x", "method": "password", "signed_at": "2026-01-01 00:00:00", "payload_hash": "x"}
        with self.assertRaises(AccessError):
            Signature.sudo().with_context(iso_sign=True).create(vals)
        with iso_permit("sign", Signature.browse()):
            signature = Signature.sudo().create(vals)
        with self.assertRaises(UserError):
            signature.sudo().write({"reason": "changed"})
        with self.assertRaises(UserError):
            signature.sudo().unlink()
        self.env.flush_all()
        with self.assertTrailGuard():
            self.env.cr.execute("UPDATE tk_iso_signature SET reason = 'changed' WHERE id = %s", [signature.id])
