# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from ...tools.integrity import GENESIS_HASH, install_append_only_guard, sha256_hex
from ...tools.permits import has_permit, iso_permit

SEAL_BATCH = 10000
SEAL_LOCK_KEY = 1953066863      # pg advisory lock namespace ("tiso"), second key = company id
STALE_AFTER = timedelta(hours=1)


class TkIsoAuditSeal(models.Model):
    """Chains trail entries per company. Only the sealer writes seals (F4)."""
    _name = "tk.iso.audit.seal"
    _description = "ISO Audit Trail Seal"
    _order = "company_id, seq desc"
    _log_access = False

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True, index=True,
                                 ondelete="restrict")
    seq = fields.Integer(string="Seal No.", required=True, readonly=True)
    sealed_at = fields.Datetime(string="Sealed At", required=True, readonly=True)
    first_log_id = fields.Integer(string="First Entry", readonly=True)
    last_log_id = fields.Integer(string="Last Entry", readonly=True)
    entry_count = fields.Integer(string="Entries", readonly=True)
    entries_hash = fields.Char(string="Entries Hash", required=True, readonly=True)
    prev_hash = fields.Char(string="Previous Seal Hash", required=True, readonly=True)
    hash = fields.Char(string="Seal Hash", required=True, readonly=True)

    _sql_constraints = [
        ("company_seq_uniq", "unique(company_id, seq)", "Seal numbers are unique per company."),
    ]

    def init(self):
        install_append_only_guard(self.env.cr, self._table)

    @api.depends("seq")
    def _compute_display_name(self):
        for seal in self:
            seal.display_name = _("Seal %(seq)s", seq=seal.seq)

    @api.model_create_multi
    def create(self, vals_list):
        if not has_permit("seal", self):
            raise AccessError(_("Seals are written by the sealer only."))
        return super().create(vals_list)

    def write(self, vals):
        raise UserError(_("Seals cannot be changed."))

    def unlink(self):
        raise UserError(_("Seals cannot be deleted."))

    # ------------------------------------------------------------------
    # Sealing
    # ------------------------------------------------------------------
    @api.model
    def _seal_hash(self, prev_hash, company_id, seq, entries_hash):
        return sha256_hex(f"{prev_hash}|{company_id}|{seq}|{entries_hash}")

    @api.model
    def _seal_entries(self, company, entries):
        """Seal ``entries`` (unsealed entries of ``company``) as the company's next seal.

        Membership is recorded by ``seal_id``, not by id ranges: an entry with a lower id that
        commits after a seal was made simply joins the next seal, so there are no gaps.
        """
        entries = entries.sorted("id")
        if not entries:
            return self.browse()
        previous = self.search([("company_id", "=", company.id)], order="seq desc", limit=1)
        prev_hash = previous.hash or GENESIS_HASH
        seq = (previous.seq or 0) + 1
        entries_hash = sha256_hex("\n".join(f"{entry.id}:{entry.entry_hash}" for entry in entries))
        vals = {
            "company_id": company.id,
            "seq": seq,
            "sealed_at": fields.Datetime.now(),
            "first_log_id": entries[0].id,
            "last_log_id": entries[-1].id,
            "entry_count": len(entries),
            "entries_hash": entries_hash,
            "prev_hash": prev_hash,
            "hash": self._seal_hash(prev_hash, company.id, seq, entries_hash),
        }
        with iso_permit("seal", self.browse()), iso_permit("seal", entries):
            seal = self.sudo().create(vals)
            entries.sudo().write({"seal_id": seal.id})
        return seal

    @api.model
    def _seal_company(self, company, limit=SEAL_BATCH):
        """Seal up to ``limit`` unsealed entries; returns how many were sealed."""
        self.env.cr.execute("SELECT pg_try_advisory_xact_lock(%s, %s)", (SEAL_LOCK_KEY, company.id))
        if not self.env.cr.fetchone()[0]:
            return 0                    # another sealer is busy with this company
        entries = self.env["tk.iso.audit.log"].sudo().search(
            [("company_id", "=", company.id), ("seal_id", "=", False)], order="id", limit=limit)
        self._seal_entries(company, entries)
        return len(entries)

    @api.model
    def _cron_seal(self):
        total = 0

        for company in self.env["res.company"].sudo().search([]):
            while True:
                sealed = self._seal_company(company)
                total += sealed

                # Preserve batch commits in Odoo 18.
                if self.env.context.get("cron_id"):
                    self.env.cr.commit()

                if sealed < SEAL_BATCH:
                    break

        return total

    # @api.model
    # def _cron_seal(self):
    #     total = 0
    #     for company in self.env["res.company"].sudo().search([]):
    #         while True:
    #             sealed = self._seal_company(company)
    #             total += sealed
    #             if self.env.context.get("cron_id"):
    #                 self.env["ir.cron"]._commit_progress(sealed)
    #             if sealed < SEAL_BATCH:
    #                 break
    #     return total

    # ------------------------------------------------------------------
    # Verification
    # ------------------------------------------------------------------
    @api.model
    def _verify_company(self, company, stale_after=STALE_AFTER):
        """Recompute every entry hash, every seal and the chain, then check the anchors."""
        self.env.flush_all()
        cr = self.env.cr
        Log = self.env["tk.iso.audit.log"]
        problems = []
        prev_hash, expected_seq, last_seq = GENESIS_HASH, 1, 0
        seal_count = entry_count = 0
        while True:
            cr.execute("""
                SELECT id, seq, entries_hash, prev_hash, hash FROM tk_iso_audit_seal
                 WHERE company_id = %s AND seq > %s ORDER BY seq LIMIT 500
            """, (company.id, last_seq))
            seals = cr.fetchall()
            if not seals:
                break
            for seal_id, seq, entries_hash, stored_prev, stored_hash in seals:
                if seq != expected_seq:
                    problems.append(_("Seal %(seq)s is missing.", seq=expected_seq))
                if stored_prev != prev_hash:
                    problems.append(_("The chain is broken before seal %(seq)s.", seq=seq))
                cr.execute("""
                    SELECT id, company_id, at, user_id, actor_kind, actor_ref, res_model, res_id, event,
                           payload, entry_hash
                      FROM tk_iso_audit_log WHERE seal_id = %s ORDER BY id
                """, (seal_id,))
                lines = []
                for row in cr.dictfetchall():
                    entry = dict(row, at=fields.Datetime.to_string(row["at"]))
                    if Log._entry_hash(entry) != row["entry_hash"]:
                        problems.append(_("Entry %(id)s was changed after it was written.", id=row["id"]))
                    lines.append(f"{row['id']}:{row['entry_hash']}")
                if sha256_hex("\n".join(lines)) != entries_hash:
                    problems.append(_("Entries were added to or removed from seal %(seq)s.", seq=seq))
                if self._seal_hash(stored_prev, company.id, seq, entries_hash) != stored_hash:
                    problems.append(_("Seal %(seq)s was changed after it was written.", seq=seq))
                prev_hash, expected_seq, last_seq = stored_hash, seq + 1, seq
                seal_count += 1
                entry_count += len(lines)

        cr.execute("""
            SELECT a.date, a.seal_seq, a.seal_hash, s.hash FROM tk_iso_anchor a
              LEFT JOIN tk_iso_audit_seal s ON s.company_id = a.company_id AND s.seq = a.seal_seq
             WHERE a.company_id = %s
        """, (company.id,))
        for day, seal_seq, anchored_hash, current_hash in cr.fetchall():
            if anchored_hash != current_hash:
                problems.append(_("Seal %(seq)s no longer matches the anchor of %(day)s.", seq=seal_seq, day=day))

        cr.execute("""
            SELECT count(*) FROM tk_iso_audit_log
             WHERE company_id = %s AND seal_id IS NULL AND at < %s
        """, (company.id, fields.Datetime.now() - stale_after))
        stale = cr.fetchone()[0]
        if stale:
            problems.append(_("%(count)s entries are still unsealed after an hour: check the sealer.", count=stale))
        return {"ok": not problems, "problems": problems, "seals": seal_count, "entries": entry_count}

    @api.model
    def _verify_and_record(self, company):
        result = self._verify_company(company)
        message = "\n".join(result["problems"]) if result["problems"] else _(
            "%(entries)s entries in %(seals)s seals verified.", entries=result["entries"], seals=result["seals"])
        company.sudo().write({
            "tk_iso_verify_at": fields.Datetime.now(),
            "tk_iso_verify_ok": result["ok"],
            "tk_iso_verify_message": message,
        })
        self.env["tk.iso.audit.log"]._append(company, "verify", {
            "ok": result["ok"], "seals": result["seals"], "entries": result["entries"],
            "problems": result["problems"][:20],
        })
        if not result["ok"]:
            company._tk_iso_send_integrity_alert()
        return result

    @api.model
    def _cron_verify(self):
        for company in self.env["res.company"].sudo().search([]):
            self._verify_and_record(company)
            if self.env.context.get("cron_id"):
                self.env.cr.commit()

    # @api.model
    # def _cron_verify(self):
    #     for company in self.env["res.company"].sudo().search([]):
    #         self._verify_and_record(company)
    #         if self.env.context.get("cron_id"):
    #             self.env["ir.cron"]._commit_progress(1)
