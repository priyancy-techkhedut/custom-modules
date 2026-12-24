# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, models
from odoo.exceptions import AccessError


class TkIsoDashboard(models.AbstractModel):
    """The dashboard's get-started checklist and the weekly digest (the figures come from controllers/dashboard.py)."""
    _name = "tk.iso.dashboard"
    _description = "ISO Dashboard"

    def _card_onboarding(self):
        company = self.env.company
        if company.tk_iso_onboarding_done:
            return None
        sudo = self.env(su=True)
        standards = sudo["tk.iso.company.standard"].search([("company_id", "=", company.id)])
        users = sudo.ref("tk_iso_compliance.group_iso_user").all_user_ids.filtered(
            lambda user: user.active and company in user.company_ids)
        steps = [
            ("standards", _("Choose your standards and editions"), bool(standards),
             "tk_iso_compliance.action_tk_iso_company_standard"),
            ("scope", _("Write the scope of each standard"), bool(standards) and all(standards.mapped("scope_statement")),
             "tk_iso_compliance.action_tk_iso_company_standard"),
            ("owners", _("Invite the process owners"), len(users) >= 2, "base.action_res_users"),
            ("processes", _("Map your processes (or load the template)"),
             sudo["tk.iso.process"].search_count([("company_id", "=", company.id)]) >= 3,
             "tk_iso_compliance.action_tk_iso_process"),
            ("documents", _("Import your documents"),
             bool(sudo["tk.iso.document"].search_count([("company_id", "=", company.id)])),
             "tk_iso_compliance.action_tk_iso_document"),
            ("programme", _("Plan the first audit programme"),
             bool(sudo["tk.iso.audit.programme"].search_count([("company_id", "=", company.id)])),
             "tk_iso_compliance.action_tk_iso_audit_programme"),
        ]
        done = sum(1 for step in steps if step[2])
        if done == len(steps):
            return None             # all set: the checklist leaves the dashboard by itself
        return {"steps": [{"key": key, "label": label, "done": step_done, "action": action}
                          for key, label, step_done, action in steps],
                "done": done, "total": len(steps)}

    def _check_manager(self):
        if not self.env.user.has_group("tk_iso_compliance.group_iso_manager"):
            raise AccessError(_("Only ISO managers set up the management system."))

    @api.model
    def action_dismiss_onboarding(self):
        self._check_manager()
        self.env.company.sudo().tk_iso_onboarding_done = True
        return True

    @api.model
    def action_load_process_template(self):
        self._check_manager()
        self.env.company._tk_iso_load_process_template()
        return True

    # ------------------------------------------------------------------
    # Weekly digest: the same numbers, by email, to the ISO managers
    # ------------------------------------------------------------------
    @api.model
    def _tk_iso_digest_values(self, company):
        """Digest content for ``company``: its latest snapshot and what needs attention now (system-wide view)."""
        env = self.env(su=True)
        today = company._tk_iso_today()
        base = [("company_id", "=", company.id)]
        snapshot = env["tk.iso.kpi.snapshot"].search(base, order="taken_at desc, id desc", limit=1)
        return {
            "snapshot": snapshot,
            "kpis": sorted(snapshot._tk_iso_values().values(), key=lambda item: item.get("sequence", 0))
            if snapshot else [],
            "open_ncs": env["tk.iso.nonconformity"].search_count(base + [("state", "not in", ("closed", "cancelled"))]),
            "checks_due": env["tk.iso.capa"].search_count(base + [("state", "=", "implemented"),
                                                                  ("effectiveness_check_on", "<=", today)]),
            "late_complaints": env["tk.iso.complaint"].search_count(base + [("deadline_missed", "=", True),
                                                                            ("state", "not in", ("closed",
                                                                                                 "cancelled"))]),
            "overdue_calibrations": env["tk.iso.equipment"].search_count(base + [("calibration_status", "=",
                                                                                  "overdue")]),
            "overdue_scars": env["tk.iso.scar"].search_count(base + [("overdue", "=", True)]),
            "audits_planned": env["tk.iso.audit"].search_count(base + [("state", "in", ("planned", "in_progress"))]),
        }

    @api.model
    def _cron_weekly_digest(self):
        """Weekly: one email per company to its ISO managers."""
        template = self.env.ref("tk_iso_compliance.mail_template_tk_iso_weekly_digest")
        sent = self.env["res.company"]
        for company in self.env["res.company"].sudo().search([]):
            emails = [user.email for user in company._tk_iso_concern_managers() if user.email]
            if not emails:
                continue
            template.with_context(tk_iso_digest=self._tk_iso_digest_values(company)).send_mail(
                company.id, email_values={"email_to": ",".join(emails)})
            sent |= company
        return sent
