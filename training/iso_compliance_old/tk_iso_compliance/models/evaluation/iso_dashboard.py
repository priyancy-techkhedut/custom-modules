# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import time as clock
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

from .iso_kpi import period_bounds, period_label

CACHE_SECONDS = 300
# per (database, user, language, companies, period, generation); a snapshot bumps the generation (F6: never
# shared between users)
_CACHE = {}
_GENERATION = [0]
COST_GROUPS = ("tk_iso_compliance.group_iso_manager", "tk_iso_compliance.group_iso_top_management")


class TkIsoDashboard(models.AbstractModel):
    """Everything the dashboard shows, in one call, computed as the viewing user (their record rules apply)
    and cached per user for five minutes."""
    _name = "tk.iso.dashboard"
    _description = "ISO Dashboard"

    @api.model
    def _tk_iso_invalidate(self):
        _GENERATION[0] += 1
        _CACHE.clear()

    @api.model
    def dashboard_data(self, period="month"):
        period = period if period in ("month", "quarter", "year") else "month"
        # one process serves several databases: the database is part of the key, like the user and the language
        # (status and category labels are translated on the server)
        key = (self.env.cr.dbname, self.env.uid, self.env.lang, tuple(sorted(self.env.companies.ids)), period,
               _GENERATION[0], fields.Date.context_today(self))
        now = clock.monotonic()
        cached = _CACHE.get(key)
        if cached and now - cached[0] < CACHE_SECONDS:
            return cached[1]
        data = self._tk_iso_compute(period)
        if len(_CACHE) > 500:           # drop expired entries so the cache never grows without bound
            for old_key in [old_key for old_key, (at, _data) in _CACHE.items() if now - at >= CACHE_SECONDS]:
                _CACHE.pop(old_key, None)
        _CACHE[key] = (now, data)
        return data

    # ------------------------------------------------------------------
    # Computation
    # ------------------------------------------------------------------
    @staticmethod
    def _action(name, model, domain, view_mode="list,form"):
        return {"name": name, "res_model": model, "domain": domain, "view_mode": view_mode}

    def _family(self, method, *args):
        """A card family the viewer may not read is simply left out."""
        try:
            return method(*args)
        except AccessError:
            return None

    def _tk_iso_compute(self, period):
        today = fields.Date.context_today(self)
        start, end = period_bounds(period, today)
        companies = self.env.companies.ids
        is_manager = self.env.user.has_group("tk_iso_compliance.group_iso_manager")
        sees_costs = any(self.env.user.has_group(group) for group in COST_GROUPS)
        return {
            "period": {"key": period, "label": period_label(period, today), "date_from": fields.Date.to_string(start),
                       "date_to": fields.Date.to_string(end)},
            "user": {"is_manager": is_manager, "sees_costs": sees_costs},
            "nonconformities": self._family(self._card_nonconformities, start, end, companies),
            "actions": self._family(self._card_actions, today, companies),
            "complaints": self._family(self._card_complaints, start, end, companies),
            "audits": self._family(self._card_audits, companies),
            "documents": self._family(self._card_documents),
            "equipment": self._family(self._card_equipment, companies),
            "competence": self._family(self._card_competence, companies),
            "readiness": self._family(self._card_readiness, companies),
            "transitions": self._family(self._card_transitions, companies),
            "costs": self._family(self._card_costs, start, end, companies) if sees_costs else None,
            "kpis": self._family(self._card_kpis, today, companies),
            "heatmap": self._family(self._card_heatmap, companies),
            # setting the system up is the ISO managers' job: only they see the checklist
            "onboarding": self._family(self._card_onboarding) if is_manager else None,
        }

    def _card_nonconformities(self, start, end, companies):
        NC = self.env["tk.iso.nonconformity"]
        base = [("company_id", "in", companies)]
        open_domain = base + [("state", "not in", ("closed", "cancelled"))]
        by_severity = dict(NC._read_group(open_domain, ["severity"], ["__count"]))
        trend_start = start.replace(day=1) - relativedelta(months=11)
        months = NC._read_group(base + [("detected_on", ">=", trend_start)], ["detected_on:month"], ["__count"])
        counts = {month.strftime("%Y-%m") if hasattr(month, "strftime") else str(month): number
                  for month, number in months}
        trend = []
        for index in range(12):
            month = trend_start + relativedelta(months=index)
            trend.append({"label": month.strftime("%Y-%m"), "count": counts.get(month.strftime("%Y-%m"), 0)})
        period_domain = base + [("detected_on", ">=", start), ("detected_on", "<=", end)]
        return {
            "open": sum(by_severity.values()),
            "by_severity": [{"key": key, "label": label, "count": by_severity.get(key, 0)}
                            for key, label in NC._fields["severity"]._description_selection(self.env)],
            "raised": NC.search_count(period_domain),
            "repeats": NC.search_count(period_domain + [("recurrence_of_id", "!=", False)]),
            "trend": trend,
            "action_open": self._action(_("Open Nonconformities"), NC._name, open_domain),
            "action_period": self._action(_("Nonconformities"), NC._name, period_domain),
        }

    def _card_actions(self, today, companies):
        Capa = self.env["tk.iso.capa"]
        base = [("company_id", "in", companies)]
        open_domain = base + [("state", "not in", ("effective", "cancelled"))]
        due_domain = base + [("state", "=", "implemented"), "|", ("effectiveness_check_on", "=", False),
                             ("effectiveness_check_on", "<=", today)]
        failed_domain = base + [("state", "=", "not_effective")]
        overdue_domain = base + [("state", "in", ("planned", "in_progress")), ("due_date", "<", today)]
        return {
            "open": Capa.search_count(open_domain),
            "check_due": Capa.search_count(due_domain),
            "not_effective": Capa.search_count(failed_domain),
            "overdue": Capa.search_count(overdue_domain),
            "action_open": self._action(_("Open Actions"), Capa._name, open_domain),
            "action_check_due": self._action(_("Effectiveness Checks Due"), Capa._name, due_domain),
            "action_overdue": self._action(_("Overdue Actions"), Capa._name, overdue_domain),
        }

    def _card_complaints(self, start, end, companies):
        Complaint = self.env["tk.iso.complaint"]
        base = [("company_id", "in", companies)]
        open_domain = base + [("state", "not in", ("closed", "cancelled"))]
        late_domain = open_domain + [("deadline_missed", "=", True)]
        return {
            "open": Complaint.search_count(open_domain),
            "late": Complaint.search_count(late_domain),
            "received": Complaint.search_count(base + [("received_at", ">=", start),
                                                       ("received_at", "<=", fields.Datetime.to_datetime(end)
                                                        + timedelta(days=1))]),
            "action_open": self._action(_("Open Complaints"), Complaint._name, open_domain),
            "action_late": self._action(_("Complaints Acknowledged Late"), Complaint._name, late_domain),
        }

    def _card_audits(self, companies):
        Audit, Finding = self.env["tk.iso.audit"], self.env["tk.iso.audit.finding"]
        base = [("company_id", "in", companies)]
        active_domain = base + [("state", "in", ("planned", "in_progress", "reporting"))]
        proposed_domain = base + [("state", "=", "draft"), ("proposed", "=", True)]
        no_ncr_domain = base + [("grade", "in", ("major", "minor")), ("nc_id", "=", False)]
        return {
            "active": Audit.search_count(active_domain),
            "proposed": Audit.search_count(proposed_domain),
            "findings_without_ncr": Finding.search_count(no_ncr_domain),
            "action_active": self._action(_("Audits"), Audit._name, active_domain, "list,kanban,form"),
            "action_proposed": self._action(_("Proposed Audits"), Audit._name, proposed_domain),
            "action_findings": self._action(_("Findings Without NCR"), Finding._name, no_ncr_domain),
        }

    def _card_documents(self):
        Ack = self.env["tk.iso.document.ack"]
        mine = [("user_id", "=", self.env.uid), ("state", "=", "pending")]
        approve_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_approve")
        approvals = self.env["mail.activity"].search_count([("user_id", "=", self.env.uid),
                                                            ("activity_type_id", "=", approve_type.id)])
        return {
            "to_read": Ack.search_count(mine),
            "to_approve": approvals,
            "action_to_read": self._action(_("My Reading"), Ack._name, mine, "list"),
            "action_to_approve": self._action(_("Versions to Approve"), "tk.iso.document.version",
                                              [("state", "=", "approval")]),
        }

    def _card_equipment(self, companies):
        Equipment = self.env["tk.iso.equipment"]
        base = [("company_id", "in", companies), ("state", "!=", "out_of_service")]
        due, overdue = base + [("calibration_status", "=", "due")], base + [("calibration_status", "=", "overdue")]
        oot = [("company_id", "in", companies), ("state", "=", "oot")]
        return {
            "due": Equipment.search_count(due), "overdue": Equipment.search_count(overdue),
            "out_of_tolerance": Equipment.search_count(oot),
            "action_due": self._action(_("Calibration Due"), Equipment._name, due + [], "list,form"),
            "action_overdue": self._action(_("Calibration Overdue"), Equipment._name, overdue),
            "action_oot": self._action(_("Out of Tolerance"), Equipment._name, oot),
        }

    def _card_competence(self, companies):
        Matrix = self.env["tk.iso.competence.matrix"]
        self.env.flush_all()
        counts = dict(Matrix._read_group([("company_id", "in", companies)], ["status"], ["__count"]))
        total = sum(counts.values())
        gaps = [("company_id", "in", companies), ("status", "in", ("missing", "expired", "below"))]
        return {
            "total": total, "met": counts.get("ok", 0), "expiring": counts.get("expiring", 0),
            "gaps": sum(counts.get(status, 0) for status in ("missing", "expired", "below")),
            "rate": round(100.0 * counts.get("ok", 0) / total) if total else None,
            "action_gaps": self._action(_("Competence Gaps"), Matrix._name, gaps, "list"),
        }

    def _card_readiness(self, companies):
        Readiness = self.env["tk.iso.readiness"]
        self.env.flush_all()
        standards = []
        for standard in self.env["tk.iso.company.standard"].search([("company_id", "in", companies)]):
            domain = [("company_standard_id", "=", standard.id), ("edition_id_is_current", "=", True)]
            counts = dict(Readiness._read_group(domain, ["readiness"], ["__count"]))
            standards.append({
                "id": standard.id, "name": standard.display_name, "ready": counts.get("ready", 0),
                "partial": counts.get("partial", 0), "gap": counts.get("gap", 0),
                "action": self._action(standard.display_name, Readiness._name, domain, "list"),
            })
        return standards

    def _card_transitions(self, companies):
        transitions = []
        for assessment in self.env["tk.iso.transition.assessment"].search(
                [("company_id", "in", companies), ("state", "in", ("draft", "in_progress", "ready"))]):
            lines = assessment.line_ids
            done = len(lines.filtered(lambda line: line.status in ("done", "not_needed")))
            transitions.append({"id": assessment.id, "name": assessment.display_name, "done": done,
                                "total": len(lines),
                                "deadline": fields.Date.to_string(assessment.deadline) if assessment.deadline else False})
        return transitions

    def _card_costs(self, start, end, companies):
        Cost = self.env["tk.iso.cost.entry"]
        domain = [("company_id", "in", companies), ("date", ">=", start), ("date", "<=", end)]
        by_category = dict(Cost._read_group(domain, ["category"], ["amount:sum"]))
        company = self.env.company
        return {
            "currency": company.currency_id.symbol, "currency_position": company.currency_id.position,
            "total": round(sum(by_category.values()), 2),
            "by_category": [{"key": key, "label": label, "amount": round(by_category.get(key, 0.0), 2)}
                            for key, label in Cost._fields["category"]._description_selection(self.env)],
            "action": self._action(_("Cost of Quality"), Cost._name, domain, "pivot,graph,list"),
        }

    def _card_kpis(self, today, companies):
        result = []
        for kpi in self.env["tk.iso.kpi"].search([("company_id", "in", companies), ("show_on_dashboard", "=", True)]):
            start, end = period_bounds(kpi.period, today)
            value = kpi._tk_iso_value(start, end)
            result.append({"id": kpi.id, "name": kpi.name, "value": value, "target": kpi.target, "unit": kpi.unit or "",
                           "period": period_label(kpi.period, today), "direction": kpi.direction,
                           "on_target": kpi._tk_iso_on_target(value), "approved": bool(kpi.approved_by_id)})
        return result

    def _card_heatmap(self, companies):
        matrix = self.env["tk.iso.risk.matrix"].search([("company_id", "in", companies)], limit=1)
        if not matrix:
            return None
        Risk = self.env["tk.iso.risk"]
        base = [("company_id", "in", companies), ("state", "!=", "closed"), ("matrix_id", "=", matrix.id)]
        counts = {(likelihood, impact): number for likelihood, impact, number in Risk._read_group(
            base, ["current_likelihood", "current_impact"], ["__count"])}
        rows = []
        for likelihood in range(matrix.size, 0, -1):
            cells = []
            for impact in range(1, matrix.size + 1):
                cells.append({"likelihood": likelihood, "impact": impact, "count": counts.get((likelihood, impact), 0),
                              "level": matrix.level_for(likelihood * impact) or "low",
                              "domain": base + [("current_likelihood", "=", likelihood),
                                                ("current_impact", "=", impact)]})
            rows.append(cells)
        return {"size": matrix.size, "rows": rows, "res_model": Risk._name}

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
        self._tk_iso_invalidate()
        return True

    @api.model
    def action_load_process_template(self):
        self._check_manager()
        self.env.company._tk_iso_load_process_template()
        self._tk_iso_invalidate()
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
