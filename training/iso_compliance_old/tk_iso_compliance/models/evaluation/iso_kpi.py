# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json
from datetime import datetime, time

from dateutil.relativedelta import relativedelta
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools.safe_eval import safe_eval

from ...tools.integrity import canonical_json, install_append_only_guard, sha256_hex
from ...tools.permits import has_permit, iso_permit

PERIODS = [("month", "Month"), ("quarter", "Quarter"), ("year", "Year")]
# a KPI's definition decides which records are counted: only ISO managers may change it (F6)
DEFINITION_FIELDS = ("model_id", "date_field_id", "domain", "numerator_domain", "measure", "field_id", "owner_id")
MANAGER_GROUP = "tk_iso_compliance.group_iso_manager"


def period_bounds(period, day):
    """First and last day of the month, quarter or year that contains ``day``."""
    if period == "year":
        start = day.replace(month=1, day=1)
        return start, start + relativedelta(years=1, days=-1)
    if period == "quarter":
        start = day.replace(month=3 * ((day.month - 1) // 3) + 1, day=1)
        return start, start + relativedelta(months=3, days=-1)
    start = day.replace(day=1)
    return start, start + relativedelta(months=1, days=-1)


def period_label(period, day):
    if period == "year":
        return f"{day.year}"
    if period == "quarter":
        return f"{day.year}-Q{(day.month - 1) // 3 + 1}"
    return f"{day.year}-{day.month:02d}"


class TkIsoKpi(models.Model):
    """A KPI measured from live Odoo data: records of an allowed model, filtered by a domain and a date field,
    counted, summed, averaged or as a percentage.

    F6: the definition (model, domain, field, owner) is writable by ISO managers only, the model must be in
    the company's allowlist, and any change clears the approval. On screen the KPI is evaluated as the viewing
    user (their record rules apply); snapshots and objective measurements use only approved KPIs, evaluated as
    the manager who approved them, and store only the result."""
    _name = "tk.iso.kpi"
    _description = "KPI"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "sequence, name"
    _check_company_auto = True

    _iso_audited_fields = ("name", "code", "model_id", "date_field_id", "domain", "numerator_domain", "measure",
                           "field_id", "target", "direction", "owner_id", "approved_by_id")

    name = fields.Char(string="KPI", required=True, translate=True, tracking=True)
    code = fields.Char(string="Code", required=True, help="Short stable key, used in snapshots, e.g. NCR_RAISED.")
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    description = fields.Text(string="What It Shows")
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]")
    model_id = fields.Many2one("ir.model", string="Records", required=True, ondelete="cascade",
                               domain="[('id', 'in', allowed_model_ids)]")
    allowed_model_ids = fields.Many2many(related="company_id.tk_iso_kpi_model_ids")
    model_name = fields.Char(related="model_id.model", string="Model Name")
    date_field_id = fields.Many2one("ir.model.fields", string="Dated By", required=True, ondelete="cascade",
                                    domain="[('model_id', '=', model_id), ('ttype', 'in', ('date', 'datetime')),"
                                           " ('store', '=', True)]")
    domain = fields.Char(string="Which Records", required=True, default="[]")
    measure = fields.Selection([
        ("count", "Count"),
        ("sum", "Sum of a field"),
        ("avg", "Average of a field"),
        ("ratio", "Percentage meeting a condition"),
    ], string="Measure", required=True, default="count")
    field_id = fields.Many2one("ir.model.fields", string="Field", ondelete="cascade",
                               domain="[('model_id', '=', model_id), ('ttype', 'in', ('integer', 'float', 'monetary')),"
                                      " ('store', '=', True)]")
    numerator_domain = fields.Char(string="Condition", default="[]",
                                   help="For a percentage: the records, among those above, that meet the condition.")
    unit = fields.Char(string="Unit")
    period = fields.Selection(PERIODS, string="Period", required=True, default="month")
    direction = fields.Selection([("increase", "Higher is better"), ("decrease", "Lower is better")],
                                 string="Direction", required=True, default="decrease")
    target = fields.Float(string="Target", tracking=True)
    show_on_dashboard = fields.Boolean(string="On the Dashboard", default=True)
    approved_by_id = fields.Many2one("res.users", string="Approved By", readonly=True, copy=False)
    approved_on = fields.Datetime(string="Approved On", readonly=True, copy=False)
    active = fields.Boolean(default=True)

    _company_code_uniq = models.UniqueIndex("(company_id, code)", "KPI codes are unique per company.")

    # ------------------------------------------------------------------
    # F6: definition guarded, approval cleared on change
    # ------------------------------------------------------------------
    def _check_definition_rights(self, vals):
        if set(vals) & set(DEFINITION_FIELDS) and not self.env.su and not self.env.user.has_group(MANAGER_GROUP):
            raise AccessError(_("Only ISO managers may define what a KPI measures."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._check_definition_rights(vals)
            vals.pop("approved_by_id", None)
            vals.pop("approved_on", None)
        return super().create(vals_list)

    def write(self, vals):
        self._check_definition_rights(vals)
        if set(vals) & set(DEFINITION_FIELDS):
            vals = {**vals, "approved_by_id": False, "approved_on": False}
        elif {"approved_by_id", "approved_on"} & set(vals) and not has_permit("kpi_approve", self):
            raise UserError(_("Use Approve to approve a KPI."))
        return super().write(vals)

    @api.constrains("model_id", "company_id")
    def _check_allowlist(self):
        for kpi in self:
            if kpi.model_id not in kpi.company_id.tk_iso_kpi_model_ids:
                raise ValidationError(_("%(model)s is not in the KPI model allowlist (Settings).",
                                        model=kpi.model_id.name))

    @api.constrains("measure", "field_id", "domain", "numerator_domain")
    def _check_definition(self):
        for kpi in self:
            if kpi.measure in ("sum", "avg") and not kpi.field_id:
                raise ValidationError(_("Choose the field to sum or average."))
            for text in (kpi.domain, kpi.numerator_domain):
                try:
                    domain = kpi._tk_iso_eval_domain(text)
                    self.env[kpi.model_name].sudo().search_count(domain, limit=1)
                except Exception as error:  # noqa: BLE001 - any parse or field error makes the definition invalid
                    raise ValidationError(_("The condition %(domain)s is not valid: %(error)s",
                                            domain=text, error=error)) from error

    def action_approve(self):
        """A manager confirms the definition; scheduled measurements then run as that manager."""
        if not self.env.user.has_group(MANAGER_GROUP):
            raise AccessError(_("Only ISO managers approve KPIs."))
        with iso_permit("kpi_approve", self):
            self.write({"approved_by_id": self.env.uid, "approved_on": fields.Datetime.now()})
        return True

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------
    def _tk_iso_eval_domain(self, text):
        return safe_eval(text or "[]", {"uid": self.env.uid, "user": self.env.user,
                                        "company_id": self.env.company.id, "company_ids": self.env.companies.ids})

    def _tk_iso_compute(self, date_from, date_to):
        """The KPI over [date_from, date_to], evaluated as the current user (their record rules apply)."""
        self.ensure_one()
        # the definition (ir.model, ir.model.fields) is read with sudo; the records are counted as the user
        definition = self.sudo()
        Model = self.env[definition.model_id.model]
        date_field = definition.date_field_id.name
        if definition.date_field_id.ttype == "datetime":
            bounds = [(date_field, ">=", datetime.combine(date_from, time.min)),
                      (date_field, "<=", datetime.combine(date_to, time.max))]
        else:
            bounds = [(date_field, ">=", date_from), (date_field, "<=", date_to)]
        domain = self._tk_iso_eval_domain(self.domain) + bounds
        if "company_id" in Model._fields:
            domain.append(("company_id", "=", self.company_id.id))
        if self.measure == "count":
            return float(Model.search_count(domain))
        if self.measure == "ratio":
            total = Model.search_count(domain)
            meeting = Model.search_count(domain + self._tk_iso_eval_domain(self.numerator_domain))
            return round(100.0 * meeting / total, 1) if total else 0.0
        aggregate = "sum" if self.measure == "sum" else "avg"
        [(value,)] = Model._read_group(domain, [], [f"{definition.field_id.name}:{aggregate}"])
        return round(float(value or 0.0), 2)

    def _tk_iso_value(self, date_from, date_to, as_approver=False):
        """None when the user may not read the records; as_approver evaluates as the approving manager."""
        self.ensure_one()
        kpi = self
        if as_approver:
            if not self.approved_by_id:
                return None
            kpi = self.with_user(self.approved_by_id).with_company(self.company_id)
        try:
            return kpi._tk_iso_compute(date_from, date_to)
        except AccessError:
            return None

    def _tk_iso_on_target(self, value):
        if value is None:
            return False
        return value >= self.target if self.direction == "increase" else value <= self.target

    def action_open_records(self):
        self.ensure_one()
        start, end = period_bounds(self.period, fields.Date.context_today(self))
        date_field = self.sudo().date_field_id.name
        return {
            "type": "ir.actions.act_window", "name": self.name, "res_model": self.sudo().model_id.model,
            "view_mode": "list,form",
            "domain": self._tk_iso_eval_domain(self.domain) + [(date_field, ">=", start), (date_field, "<=", end)],
        }

    @api.model
    def _cron_objective_measurements(self):
        """Daily: objectives measured by an approved KPI get one measurement per finished period."""
        Measurement = self.env["tk.iso.objective.measurement"].sudo()
        for objective in self.env["tk.iso.objective"].sudo().search([("state", "=", "in_progress"),
                                                                     ("kpi_id.approved_by_id", "!=", False)]):
            kpi = objective.kpi_id
            today = objective.company_id._tk_iso_today()
            last_start, _last_end = period_bounds(kpi.period, today)
            start, end = period_bounds(kpi.period, last_start - relativedelta(days=1))
            if objective.date_start and end < objective.date_start:
                continue
            label = period_label(kpi.period, start)
            if Measurement.search_count([("objective_id", "=", objective.id), ("period", "=", label)]):
                continue
            value = kpi._tk_iso_value(start, end, as_approver=True)
            if value is None:
                continue
            Measurement.create({"objective_id": objective.id, "date": end, "value": value, "period": label,
                                "kpi_id": kpi.id, "note": _("Measured by KPI %(kpi)s", kpi=kpi.code)})


class TkIsoKpiSnapshot(models.Model):
    """Approved KPI values of one company and period, frozen: append-only with a content hash.

    Management reviews and the weekly digest point at a snapshot, so their numbers never move. One scheduled
    snapshot per company and period; on-demand snapshots never collide with it (F10)."""
    _name = "tk.iso.kpi.snapshot"
    _description = "KPI Snapshot"
    _order = "taken_at desc, id desc"
    _rec_name = "period"

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True, index=True,
                                 ondelete="restrict")
    kind = fields.Selection([("scheduled", "Scheduled"), ("on_demand", "On demand")], string="Kind",
                            required=True, readonly=True)
    period = fields.Char(string="Period", required=True, readonly=True)
    date_from = fields.Date(string="From", required=True, readonly=True)
    date_to = fields.Date(string="To", required=True, readonly=True)
    values_json = fields.Text(string="Values", required=True, readonly=True)
    hash = fields.Char(string="Content Hash", required=True, readonly=True)
    taken_by_id = fields.Many2one("res.users", string="Taken By", required=True, readonly=True, ondelete="restrict")
    taken_at = fields.Datetime(string="Taken At", required=True, readonly=True)
    values_html = fields.Html(string="KPIs", compute="_compute_values_html", sanitize=False)
    hash_ok = fields.Boolean(string="Hash Verified", compute="_compute_hash_ok")

    _scheduled_uniq = models.UniqueIndex("(company_id, period) WHERE kind = 'scheduled'",
                                         "One scheduled snapshot per company and period.")

    def init(self):
        install_append_only_guard(self.env.cr, self._table)

    @api.depends("period", "kind", "taken_at")
    def _compute_display_name(self):
        kinds = dict(self._fields["kind"]._description_selection(self.env))
        for snapshot in self:
            snapshot.display_name = f"{snapshot.period} · {kinds.get(snapshot.kind, '')}"

    @api.model_create_multi
    def create(self, vals_list):
        if not has_permit("snapshot", self.browse()):
            raise AccessError(_("KPI snapshots are taken with Snapshot Now or by the monthly job."))
        return super().create(vals_list)

    def _tk_iso_values(self):
        self.ensure_one()
        return json.loads(self.values_json or "{}")

    @staticmethod
    def _tk_iso_hash(company_id, kind, period, values):
        return sha256_hex(canonical_json({"company": company_id, "kind": kind, "period": period, "values": values}))

    def _compute_hash_ok(self):
        for snapshot in self:
            snapshot.hash_ok = snapshot.hash == self._tk_iso_hash(snapshot.company_id.id, snapshot.kind,
                                                                  snapshot.period, snapshot._tk_iso_values())

    def _compute_values_html(self):
        for snapshot in self:
            rows = Markup("")
            for code, item in sorted(snapshot._tk_iso_values().items(), key=lambda pair: pair[1].get("sequence", 0)):
                value = item.get("value")
                status = _("on target") if item.get("on_target") else _("off target")
                rows += Markup("<tr><td>%s</td><td class='text-end'>%s %s</td><td class='text-end'>%s</td>"
                               "<td>%s</td></tr>") % (item.get("name", code), "-" if value is None else value,
                                                      item.get("unit") or "", item.get("target"), status)
            snapshot.values_html = Markup(
                "<table class='table table-sm'><thead><tr><th>%s</th><th class='text-end'>%s</th>"
                "<th class='text-end'>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table>"
            ) % (_("KPI"), _("Value"), _("Target"), _("Status"), rows)

    @api.model
    def _tk_iso_take(self, company, kind, day=None):
        """Evaluate the company's approved KPIs, each over its own period containing ``day``, and freeze them."""
        day = day or company._tk_iso_today()
        kpis = self.env["tk.iso.kpi"].sudo().search([("company_id", "=", company.id),
                                                    ("approved_by_id", "!=", False)])
        values = {}
        for kpi in kpis:
            start, end = period_bounds(kpi.period, day)
            value = kpi._tk_iso_value(start, end, as_approver=True)
            values[kpi.code] = {"name": kpi.name, "value": value, "target": kpi.target, "unit": kpi.unit or "",
                                "period": period_label(kpi.period, day), "direction": kpi.direction,
                                "on_target": kpi._tk_iso_on_target(value), "sequence": kpi.sequence}
        start, end = period_bounds("month", day)
        label = period_label("month", day)
        with iso_permit("snapshot", self.browse()):
            snapshot = self.sudo().create({
                "company_id": company.id, "kind": kind, "period": label, "date_from": start, "date_to": end,
                "values_json": canonical_json(values), "hash": self._tk_iso_hash(company.id, kind, label, values),
                "taken_by_id": self.env.uid, "taken_at": fields.Datetime.now(),
            })
        self.env["tk.iso.dashboard"]._tk_iso_invalidate()
        return snapshot

    @api.model
    def action_snapshot_now(self):
        if not self.env.user.has_group(MANAGER_GROUP):
            raise AccessError(_("Only ISO managers take KPI snapshots."))
        snapshot = self._tk_iso_take(self.env.company, "on_demand")
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": snapshot.id, "view_mode": "form"}

    @api.model
    def _cron_monthly(self):
        """Monthly: the scheduled snapshot of the month that just ended, per company, once."""
        taken = self.browse()
        for company in self.env["res.company"].sudo().search([]):
            day = company._tk_iso_today().replace(day=1) - relativedelta(days=1)
            if self.sudo().search_count([("company_id", "=", company.id), ("kind", "=", "scheduled"),
                                         ("period", "=", period_label("month", day))]):
                continue
            if self.env["tk.iso.kpi"].sudo().search_count([("company_id", "=", company.id),
                                                           ("approved_by_id", "!=", False)]):
                taken |= self._tk_iso_take(company, "scheduled", day)
        return taken
