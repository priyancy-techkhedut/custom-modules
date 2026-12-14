# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from contextlib import closing
from datetime import timedelta

import psycopg2

from odoo import SUPERUSER_ID, api, fields, sql_db
from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged
from odoo.tools import mute_logger

from ..tools.integrity import GENESIS_HASH
from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestSeal(IsoCommon):

    def setUp(self):
        super().setUp()
        self.Log = self.env["tk.iso.audit.log"]
        self.Seal = self.env["tk.iso.audit.seal"]
        # entries written while the company was set up go into their own seal first
        self.Seal._seal_company(self.company)
        self.base = self.Seal.search([("company_id", "=", self.company.id)], order="seq desc", limit=1)
        self.entries = self.Log.browse()
        for number in range(3):
            self.entries |= self.Log._append(self.company, "verify", {"n": number})

    def test_seal_chains_entries(self):
        sealed = self.Seal._seal_company(self.company)
        self.assertEqual(sealed, 3)
        seal = self.entries.seal_id
        self.assertEqual(len(seal), 1)
        self.assertEqual((seal.seq, seal.prev_hash, seal.entry_count),
                         (self.base.seq + 1, self.base.hash or GENESIS_HASH, 3))
        second = self.Log._append(self.company, "verify", {"n": 3})
        self.Seal._seal_company(self.company)
        self.assertEqual(second.seal_id.seq, seal.seq + 1)
        self.assertEqual(second.seal_id.prev_hash, seal.hash)
        self.assertEqual(self.Seal._seal_company(self.company), 0, "nothing left to seal")
        result = self.Seal._verify_company(self.company)
        self.assertTrue(result["ok"], result["problems"])
        self.assertEqual(result["seals"], self.base.seq + 2)

    def test_late_committing_entry_joins_the_next_seal(self):
        # e1 was written first but committed late: the sealer only saw e2 and e3
        e1, e2, e3 = self.entries
        first = self.Seal._seal_entries(self.company, e2 | e3)
        second = self.Seal._seal_entries(self.company, e1)
        self.assertEqual((first.seq, second.seq), (self.base.seq + 1, self.base.seq + 2))
        self.assertEqual(e1.seal_id, second)
        self.assertTrue(self.Seal._verify_company(self.company)["ok"])

    def test_seals_are_written_by_the_sealer_only(self):
        self.Seal._seal_company(self.company)
        seal = self.entries.seal_id
        with self.assertRaises(AccessError):
            self.Seal.sudo().create({"company_id": self.company.id, "seq": 99, "sealed_at": fields.Datetime.now(),
                                     "entries_hash": "x", "prev_hash": "x", "hash": "x"})
        with self.assertRaises(UserError):
            seal.sudo().write({"hash": "x"})
        with self.assertRaises(UserError):
            seal.sudo().unlink()
        with self.assertRaises(UserError):
            self.entries[0].sudo().write({"seal_id": seal.id})

    # ------------------------------------------------------------------
    # Database triggers (F3)
    # ------------------------------------------------------------------
    def test_trigger_blocks_update_delete_truncate(self):
        self.env.flush_all()
        entry = self.entries[0]
        with self.assertTrailGuard():
            self.env.cr.execute("UPDATE tk_iso_audit_log SET payload = '{}' WHERE id = %s", [entry.id])
        with self.assertTrailGuard():
            self.env.cr.execute("DELETE FROM tk_iso_audit_log WHERE id = %s", [entry.id])
        for table in ("tk_iso_audit_log", "tk_iso_audit_seal", "tk_iso_signature"):
            with self.assertTrailGuard():
                self.env.cr.execute(f"TRUNCATE {table} CASCADE")

    def test_trigger_allows_only_the_sealer_update(self):
        e1, e2, _e3 = self.entries
        seal = self.Seal._seal_entries(self.company, e1)
        self.env.flush_all()
        # setting seal_id once, nothing else changed: allowed
        self.env.cr.execute("UPDATE tk_iso_audit_log SET seal_id = %s WHERE id = %s", [seal.id, e2.id])
        with self.assertTrailGuard():
            self.env.cr.execute("UPDATE tk_iso_audit_log SET seal_id = NULL WHERE id = %s", [e2.id])
        with self.assertTrailGuard():
            self.env.cr.execute("UPDATE tk_iso_audit_log SET seal_id = %s, payload = '{}' WHERE id = %s",
                                [seal.id, _e3.id])
        with self.assertTrailGuard():
            self.env.cr.execute("UPDATE tk_iso_audit_seal SET hash = 'x' WHERE id = %s", [seal.id])

    def test_triggers_survive_reinstall(self):
        for model in ("tk.iso.audit.log", "tk.iso.audit.seal", "tk.iso.signature"):
            self.env[model].init()          # what every -u runs
            self.env.cr.execute("""
                SELECT array_agg(tgname ORDER BY tgname) FROM pg_trigger
                 WHERE tgrelid = %s::regclass AND NOT tgisinternal
            """, [self.env[model]._table])
            self.assertEqual(self.env.cr.fetchone()[0], ["tk_iso_append_only_row", "tk_iso_append_only_truncate"],
                             model)

    def test_deleting_a_user_with_trail_rows_is_refused_cleanly(self):
        user = new_test_user(self.env, login="iso_trail_user", groups="base.group_user")
        self.Log.with_user(user)._append(self.company, "verify", {})
        self.env.flush_all()
        # refused by the foreign key (Odoo then offers to archive), not by the trigger
        with self.assertRaises(psycopg2.errors.ForeignKeyViolation) as caught, mute_logger("odoo.sql_db"), \
                self.env.cr.savepoint():
            self.env.cr.execute("DELETE FROM res_users WHERE id = %s", [user.id])
        self.assertIn("tk_iso_audit_log", str(caught.exception))

    # ------------------------------------------------------------------
    # Verification and tampering
    # ------------------------------------------------------------------
    def test_changed_entry_is_detected(self):
        self.Seal._seal_company(self.company)
        with self.trail_maintenance():
            self.env.cr.execute("UPDATE tk_iso_audit_log SET payload = '{\"n\":99}' WHERE id = %s", [self.entries[1].id])
        result = self.Seal._verify_company(self.company)
        self.assertFalse(result["ok"])
        self.assertIn(str(self.entries[1].id), " ".join(result["problems"]))

    def test_deleted_entry_is_detected(self):
        self.Seal._seal_company(self.company)
        seq = self.entries.seal_id.seq
        with self.trail_maintenance():
            self.env.cr.execute("DELETE FROM tk_iso_audit_log WHERE id = %s", [self.entries[2].id])
        problems = " ".join(self.Seal._verify_company(self.company)["problems"])
        self.assertIn(f"removed from seal {seq}", problems)

    def test_rewritten_chain_is_caught_by_the_anchor(self):
        self.Seal._seal_company(self.company)
        anchor = self.env["tk.iso.anchor"]._anchor_company(self.company)
        self.assertTrue(anchor)
        seal = self.entries.seal_id
        # an attacker rewrites the seal consistently, but cannot reach the anchor email
        with self.trail_maintenance():
            self.env.cr.execute("UPDATE tk_iso_audit_seal SET hash = %s WHERE id = %s", ["f" * 64, seal.id])
        problems = " ".join(self.Seal._verify_company(self.company)["problems"])
        self.assertIn("no longer matches the anchor", problems)
        self.assertIn(f"Seal {seal.seq} was changed", problems)

    def test_stale_unsealed_entries_are_reported(self):
        with self.trail_maintenance():
            self.env.cr.execute("UPDATE tk_iso_audit_log SET at = %s WHERE id = %s",
                                [fields.Datetime.now() - timedelta(hours=2), self.entries[0].id])
        problems = " ".join(self.Seal._verify_company(self.company)["problems"])
        self.assertIn("still unsealed", problems)

    def test_verify_records_result_and_alerts_admins(self):
        self.Seal._seal_company(self.company)
        result = self.Seal._verify_and_record(self.company)
        self.assertTrue(result["ok"])
        self.assertTrue(self.company.tk_iso_verify_ok)
        self.assertTrue(self.trail(self.company, "verify"))
        with self.trail_maintenance():
            self.env.cr.execute("UPDATE tk_iso_audit_log SET payload = '{}' WHERE id = %s", [self.entries[0].id])
        mails_before = self.env["mail.mail"].sudo().search_count([])
        self.Seal._verify_and_record(self.company)
        self.assertFalse(self.company.tk_iso_verify_ok)
        alert = self.env["mail.mail"].sudo().search([], order="id desc", limit=1)
        self.assertEqual(self.env["mail.mail"].sudo().search_count([]), mails_before + 1)
        self.assertIn("iso_admin@example.com", alert.email_to)

    # ------------------------------------------------------------------
    # Anchors
    # ------------------------------------------------------------------
    def test_anchor_once_a_day_and_emailed(self):
        Anchor = self.env["tk.iso.anchor"]
        self.assertFalse(Anchor._anchor_company(self.env["res.company"].create({"name": "New Co"})),
                         "a company without seals gets no anchor")
        self.Seal._seal_company(self.company)
        self.company.tk_iso_anchor_email = "anchors@example.com"
        anchor = Anchor._anchor_company(self.company)
        self.assertEqual(anchor.seal_hash, self.entries.seal_id.hash)
        self.assertEqual(anchor.exported_to, "anchors@example.com")
        mail = self.env["mail.mail"].sudo().search([("email_to", "=", "anchors@example.com")])
        self.assertIn(anchor.seal_hash, str(mail.body_html))
        self.assertFalse(Anchor._anchor_company(self.company), "one anchor per day")
        with self.assertRaises(UserError):
            anchor.sudo().write({"seal_hash": "x"})

    # ------------------------------------------------------------------
    # Concurrency (F4): writers in two real transactions never wait on each other
    # ------------------------------------------------------------------
    def test_two_transactions_append_without_waiting(self):
        dbname = self.env.cr.dbname
        created = []
        try:
            with closing(sql_db.db_connect(dbname).cursor()) as cr_a, closing(sql_db.db_connect(dbname).cursor()) as cr_b:
                for cr in (cr_a, cr_b):
                    cr.execute("SET LOCAL lock_timeout = '3s'")      # a wait would fail the test, not hang it
                env_a = api.Environment(cr_a, SUPERUSER_ID, {})
                env_b = api.Environment(cr_b, SUPERUSER_ID, {})
                company_a = env_a.ref("base.main_company")
                entry_a = env_a["tk.iso.audit.log"]._append(company_a, "verify", {"concurrency": "a"})
                entry_b = env_b["tk.iso.audit.log"]._append(env_b.ref("base.main_company"), "verify", {"concurrency": "b"})
                env_a.flush_all()
                env_b.flush_all()
                created = [entry_a.id, entry_b.id]
                cr_b.commit()                       # B commits while A is still open
                cr_a.commit()
            with closing(sql_db.db_connect(dbname).cursor()) as cr_check:
                cr_check.execute("SELECT count(*) FROM tk_iso_audit_log WHERE id = ANY(%s)", [created])
                self.assertEqual(cr_check.fetchone()[0], 2)
        finally:
            if created:
                with closing(sql_db.db_connect(dbname).cursor()) as cr_clean:
                    cr_clean.execute("SET LOCAL tk_iso.trail_maintenance = 'on'")
                    cr_clean.execute("DELETE FROM tk_iso_audit_log WHERE id = ANY(%s)", [created])
                    cr_clean.commit()
