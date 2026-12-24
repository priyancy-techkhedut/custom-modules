# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The ISO dashboard: every figure, chart, list and alert is prepared here, in one call.

Rules kept by every query below:
- it runs as the viewing user, so the ISO roles and record rules decide what is counted (only the trail, which ISO
  users may not read, is read with sudo, and only for records the user can already see);
- every model with a company is filtered on the companies selected in Odoo's company switcher;
- each clickable figure carries the records behind it (``open.ids``), so clicking opens exactly what was counted;
- the connections (Sales, Purchase, Inventory, Manufacturing, Maintenance, Product, Survey) are optional: a figure
  that needs one is left out when it is not installed, never invented.
"""
import json
import math
from datetime import date, datetime, time, timedelta
from statistics import median

from odoo import fields, http
from odoo.exceptions import AccessError
from odoo.http import request
from odoo.tools.misc import format_date

PERIOD_DAYS = {"today": 1, "week": 7, "month": 30, "quarter": 91, "year": 365}
TREND_BUCKETS = {"today": 12, "week": 12, "month": 12, "quarter": 8, "year": 5, "all": 8, "custom": 8}
# where "All time" starts: the first dated record of these (company filtered)
FIRST_DATES = (("tk.iso.nonconformity", "detected_on"), ("tk.iso.complaint", "received_at"),
               ("tk.iso.cost.entry", "date"), ("tk.iso.capa", "create_date"), ("tk.iso.audit", "date_start"))
COST_GROUPS = ("tk_iso_compliance.group_iso_manager", "tk_iso_compliance.group_iso_top_management")
OPEN_NC = ("draft", "contained", "investigating", "action", "verifying")
OPEN_CAPA = ("draft", "planned", "in_progress")
FAILURE = ("internal_failure", "external_failure")
SERIOUS = ("major", "critical")
DISPOSITION_GROUPS = {"rework": ("rework", "repair", "regrade"), "scrap": ("scrap",),
                      "use": ("use_as_is", "concession"), "returned": ("return",)}
INCIDENT_GROUPS = {"near": ("near_miss",), "first_aid": ("first_aid", "medical"),
                   "lost": ("lost_time", "illness", "dangerous_occurrence", "fatality")}
THEMES = ("pine_l", "pine_d", "iris_l", "azure_l", "ever_l", "orch_l", "grap_l", "ember_l",
          "iris_d", "azure_d", "ever_d", "orch_d", "grap_d", "ember_d")


def _open(model, name, ids):
    ids = list(ids)
    return {"model": model, "name": name, "ids": ids, "count": len(ids)}


def _rate(part, whole):
    return round(100.0 * part / whole, 1) if whole else None


def _in(day, start, end):
    return bool(day) and start <= day <= end


class TkIsoDashboardController(http.Controller):

    @http.route("/tk_iso_compliance/dashboard/data", type="json", auth="user", readonly=True)
    def dashboard_data(self, period="month", date_from=None, date_to=None, context=None, **kw):
        self._use_companies(context)
        _ = request.env._  # the user's language, also outside a web request
        env = request.env
        today = fields.Date.context_today(env.user)
        period = period if period in TREND_BUCKETS else "month"
        if period == "custom" and date_from and date_to:
            df, dt = date.fromisoformat(date_from[:10]), date.fromisoformat(date_to[:10])
            if df > dt:
                df, dt = dt, df
        elif period == "all":
            dt, df = today, self._first_day(env, today)
        else:
            period = "month" if period == "custom" else period
            dt, df = today, today - timedelta(days=PERIOD_DAYS[period] - 1)
        length = (dt - df).days + 1
        buckets = []
        if period == "all":
            # all time: the whole history cut into equal parts (nothing before the first record)
            step = max(1, math.ceil(length / TREND_BUCKETS["all"]))
            start = df
            while start <= dt:
                buckets.append((start, min(dt, start + timedelta(days=step - 1))))
                start += timedelta(days=step)
        else:
            for back in range(TREND_BUCKETS[period] - 1, -1, -1):
                end = dt - timedelta(days=back * length)
                buckets.append((end - timedelta(days=length - 1), end))
        ctx = Ctx(env, today, df, dt, buckets, period)
        sections = {}
        for key, builder in (("overview", self._overview), ("problems", self._problems),
                             ("customers", self._customers), ("suppliers", self._suppliers),
                             ("production", self._production), ("risk", self._risk), ("people", self._people)):
            try:
                sections[key] = builder(ctx)
            except AccessError:
                sections[key] = None        # a section the user may not read is left out
        company = env.company
        currency = company.currency_id
        theme = env["ir.config_parameter"].sudo().get_param("tk_iso_compliance.dashboard_theme") or "pine_l"
        return {
            "period": {"key": period, "compare": period != "all", "date_from": fields.Date.to_string(df), "date_to": fields.Date.to_string(dt),
                       "days": length, "label": self._range_label(env, period, df, dt),
                       "word": {"today": _("day"), "week": _("week"), "month": _("month"), "quarter": _("quarter"),
                                "year": _("year")}.get(period, _("period"))},
            "meta": {
                "theme": theme if theme in THEMES else "pine_l",
                "currency": {"symbol": currency.symbol, "position": currency.position, "name": currency.name},
                "user": env.user.name, "sees_costs": ctx.sees_costs,
                "settings": {"ack_hours": company.tk_iso_complaint_ack_hours or 24,
                             "answer_days": company.tk_iso_complaint_answer_days or 10,
                             "scar_days": company.tk_iso_scar_response_days or 14,
                             "min_score": company.tk_iso_supplier_min_score or 60,
                             "repeat_days": company.tk_iso_recurrence_days or 180},
            },
            "labels": [ctx.label(start, end) for start, end in buckets],
            "sections": sections,
        }

    @http.route("/tk_iso_compliance/dashboard/onboarding", type="json", auth="user")
    def dashboard_onboarding(self, step=None, context=None, **kw):
        """The two buttons of the "Get started" card (ISO managers only; the model checks it)."""
        self._use_companies(context)
        Dashboard = request.env["tk.iso.dashboard"]
        if step == "load_template":
            Dashboard.action_load_process_template()
        else:
            Dashboard.action_dismiss_onboarding()
        return True

    @staticmethod
    def _use_companies(context):
        """The companies of the company switcher (env.companies refuses any the user may not use)."""
        if context and context.get("allowed_company_ids"):
            request.update_context(allowed_company_ids=context["allowed_company_ids"])

    @staticmethod
    def _first_day(env, today):
        """The day of the first dated ISO record of the selected companies (a year back when there is none)."""
        days = []
        for model, field in FIRST_DATES:
            Model = env[model]
            if not Model.has_access("read"):
                continue
            first = Model.search_read([("company_id", "in", env.companies.ids), (field, "!=", False)], [field],
                                      order=f"{field} asc", limit=1)
            if first:
                value = first[0][field]
                days.append(value.date() if isinstance(value, datetime) else value)
        return min(days + [today]) if days else today - timedelta(days=364)

    @staticmethod
    def _range_label(env, period, df, dt):
        if period == "today":
            return format_date(env, dt, date_format="MMM d, yyyy")
        if period == "all":
            return env._("All time · since %(date)s", date=format_date(env, df, date_format="MMM yyyy"))
        # month and year are the last 30 and 365 days, so they show their dates like the others
        pattern = "MMM d" if df.year == dt.year else "MMM d, yyyy"
        return "%s – %s" % (format_date(env, df, date_format=pattern), format_date(env, dt, date_format=pattern))

    # ------------------------------------------------------------------
    # Overview
    # ------------------------------------------------------------------
    def _overview(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env, today = c.env, c.today
        readiness = c.readiness()
        lines = readiness["lines"]
        gaps = [line["id"] for line in lines if line["readiness"] in ("gap", "partial")]
        NC = env["tk.iso.nonconformity"]
        serious_open = NC.search(c.co([("state", "in", OPEN_NC), ("severity", "in", SERIOUS)])).ids
        audit = env["tk.iso.audit"].search(c.co([("party", "=", "third"), ("state", "in", ("draft", "planned")),
                                                ("date_start", ">=", today)]), order="date_start, id", limit=1)
        weeks = max(1, math.ceil((audit.date_start - today).days / 7)) if audit else None
        strip = [{
            "key": "readiness", "title": _("Clause readiness"), "sub": _("Ready for the auditor"), "unit": "pct",
            "th": "readiness", "value": readiness["score"], "prev": None,
            "open": _open("tk.iso.readiness", _("Clauses still to close"), gaps), "goto": "overview"}]
        strip.append({
            "key": "gaps", "title": _("Gaps to close per week"),
            "sub": (_("Until the audit on %(date)s", date=format_date(env, audit.date_start, date_format="MMM d"))
                    if audit else _("No certification audit planned")),
            "unit": "perwk", "th": "gapsPerWeek",
            "value": round((len(gaps) + len(serious_open)) / weeks, 1) if weeks else None, "prev": None,
            "open": _open("tk.iso.readiness", _("Clauses still to close"), gaps), "goto": "overview"})
        if c.sees_costs:
            fail, fail_prev = c.failure_cost(c.df, c.dt), c.failure_cost(c.prev_df, c.prev_dt)
            sales, sales_prev = c.sales(c.df, c.dt), c.sales(c.prev_df, c.prev_dt)
            costs = c.cost_ids(c.df, c.dt, FAILURE)
            if sales is not None:
                strip.append({"key": "copq", "title": _("Cost of poor quality"),
                              "sub": _("Failure cost as a share of sales"), "unit": "pct", "th": "copq",
                              "value": _rate(fail, sales), "prev": _rate(fail_prev, sales_prev),
                              "open": _open("tk.iso.cost.entry", _("Failure costs"), costs), "goto": "problems"})
            else:
                strip.append({"key": "copq", "title": _("Failure cost"), "sub": _("Internal and external failure"),
                              "unit": "money", "th": None, "value": fail, "prev": fail_prev,
                              "open": _open("tk.iso.cost.entry", _("Failure costs"), costs), "goto": "problems"})
        if c.can_read("tk.iso.capa"):       # a figure the role may not read is left out, the page stays
            overdue = c.capa_overdue()
            strip.append({"key": "overdue", "title": _("Corrective actions overdue"),
                          "sub": _("Share of open actions past due"), "unit": "pct", "th": "capaOverdue",
                          "value": overdue["value"], "prev": None,
                          "open": _open("tk.iso.capa", _("Overdue actions"), overdue["ids"]), "goto": "problems"})

        standards = []
        for standard in readiness["standards"]:
            standards.append({**standard, "open": _open("tk.iso.readiness", standard["name"], standard["line_ids"])})

        next_audit = None
        if audit:
            std = next((s for s in readiness["standards"] if s["id"] == audit.company_standard_id.id), None)
            next_audit = {
                "title": audit.title, "standard": audit.company_standard_id.display_name or "",
                "body": audit.partner_id.display_name or "", "auditors": len(audit.team_ids),
                "days_on_site": (audit.date_end - audit.date_start).days + 1 if audit.date_end else None,
                "date": format_date(env, audit.date_start, date_format="MMM d, yyyy"),
                "in_days": (audit.date_start - today).days,
                "ready": std["ready"] if std else readiness["ready"],
                "total": std["total"] if std else readiness["total"],
                "score": std["score"] if std else readiness["score"],
                "open": _open("tk.iso.audit", audit.title, audit.ids),
            }

        cost = None
        if c.sees_costs:
            Cost = env["tk.iso.cost.entry"]
            rows = Cost.search_read(c.co([("date", ">=", c.df), ("date", "<=", c.dt)]), ["category", "amount"])
            total = sum(row["amount"] for row in rows)
            prev_total = sum(Cost.search(c.co([("date", ">=", c.prev_df), ("date", "<=", c.prev_dt)])).mapped("amount"))
            sales = c.sales(c.df, c.dt)
            cost = {"total": total, "prev": prev_total,
                    "failure_share": _rate(sum(r["amount"] for r in rows if r["category"] in FAILURE), total),
                    "per_1k_sales": round(total / sales * 1000, 2) if sales else None,
                    "categories": [{"key": key, "label": label,
                                    "amount": sum(r["amount"] for r in rows if r["category"] == key),
                                    "open": _open("tk.iso.cost.entry", label,
                                                  [r["id"] for r in rows if r["category"] == key])}
                                   for key, label in Cost._fields["category"]._description_selection(env)]}

        flow = c.nc_flow()
        onboarding = None
        if env.user.has_group("tk_iso_compliance.group_iso_manager"):
            onboarding = env["tk.iso.dashboard"]._card_onboarding()
        return {"strip": strip, "standards": standards, "chapters": readiness["chapters"],
                "chapters_by_std": readiness["chapters_by_std"], "next_audit": next_audit, "cost": cost,
                "flow": flow, "attention": self._attention(c), "onboarding": onboarding,
                "can_create": {model: env[model].has_access("create") for model in (
                    "tk.iso.nonconformity", "tk.iso.audit", "tk.iso.calibration", "tk.iso.complaint")}}

    def _attention(self, c):
        """What needs someone now, worst first; each line opens its records."""
        _ = c.env._  # the user's language, also outside a web request
        env, today = c.env, c.today
        checks = [  # dict(...): a bare tuple after _() would be extracted as text by Odoo's extractor
            dict(tone="bad", model="tk.iso.nonconformity", title=_("Major problems not contained yet"),
                 domain=[("state", "=", "draft"), ("containment_verified", "=", False), ("severity", "in", SERIOUS)]),
            dict(tone="bad", model="tk.iso.scar", title=_("Supplier answers late"),
                 domain=[("state", "=", "sent"), ("overdue", "=", True)]),
            dict(tone="bad", model="tk.iso.equipment", title=_("Instruments out of tolerance"),
                 domain=[("state", "=", "oot")]),
            dict(tone="bad", model="tk.iso.capa", title=_("Corrective actions overdue"),
                 domain=[("state", "in", ("planned", "in_progress")), ("due_date", "<", today)]),
            dict(tone="warn", model="tk.iso.complaint", title=_("Complaints acknowledged late"),
                 domain=[("deadline_missed", "=", True), ("state", "not in", ("closed", "cancelled"))]),
            dict(tone="warn", model="tk.iso.capa", title=_("Effectiveness checks due"),
                 domain=[("state", "=", "implemented"), "|", ("effectiveness_check_on", "=", False),
                         ("effectiveness_check_on", "<=", today)]),
            dict(tone="warn", model="tk.iso.supplier.certificate", title=_("Supplier certificates expiring or expired"),
                 domain=[("status", "in", ("expiring", "expired"))]),
            dict(tone="warn", model="tk.iso.equipment", title=_("Calibrations overdue"),
                 domain=[("calibration_status", "=", "overdue"), ("state", "!=", "out_of_service")]),
            dict(tone="info", model="tk.iso.audit.finding", title=_("Audit findings without a nonconformity"),
                 domain=[("grade", "in", ("major", "minor")), ("nc_id", "=", False)]),
            dict(tone="info", model="tk.iso.compliance.obligation", title=_("Legal duties due for evaluation"),
                 domain=[("state", "=", "active"), ("evaluation_due", "=", True)]),
        ]
        lines = []
        for check in checks:
            try:
                records = env[check["model"]].search(c.co(check["domain"]), limit=200)
            except AccessError:
                continue
            if not records:
                continue
            lines.append({"key": "%s:%s" % (check["model"], len(lines)), "tone": check["tone"],
                          "title": check["title"], "count": len(records),
                          "detail": records[0].display_name if len(records) == 1
                          else _("%(count)s records", count=len(records)),
                          "open": _open(check["model"], check["title"], records.ids)})
        return lines

    # ------------------------------------------------------------------
    # Problem control
    # ------------------------------------------------------------------
    def _problems(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env, today = c.env, c.today
        Capa = env["tk.iso.capa"]
        has_capa = c.can_read("tk.iso.capa")
        ncs = c.ncs()
        overdue = c.capa_overdue() if has_capa else None

        def contain(start, end):
            rows = [r for r in ncs if r["severity"] in SERIOUS and r["containment_verified_on"]
                    and _in(r["detected_on"], start, end)]
            days = [(r["containment_verified_on"].date() - r["detected_on"]).days for r in rows]
            return (round(median(days), 1) if days else None), [r["id"] for r in rows]

        def repeat(start, end):
            rows = [r for r in ncs if _in(r["detected_on"], start, end)]
            again = [r["id"] for r in rows if r["recurrence_of_id"]]
            return _rate(len(again), len(rows)), again

        # counted on the day the check was done (not the planned check date, which corrections leave empty);
        # a failed check is kept as an earlier iteration, also after the action is planned again
        worked_rows = Capa.search_read(c.co([("state", "=", "effective"),
                                             ("state_date", ">=", c.dt_start(c.buckets[0][0]))]),
                                       ["state_date"]) if has_capa else []
        failed_rows = env["tk.iso.capa.iteration"].search_read(
            c.co([("checked_on", ">=", c.buckets[0][0])]), ["checked_on"]) if c.can_read("tk.iso.capa.iteration") else []

        def effective(start, end):
            worked = [r["id"] for r in worked_rows if _in(r["state_date"].date(), start, end)]
            failed = [r for r in failed_rows if _in(r["checked_on"], start, end)]
            return _rate(len(worked), len(worked) + len(failed)), worked

        open_capas = Capa.search_read(c.co([("state", "in", OPEN_CAPA)]), ["create_date"]) if has_capa else []
        old = [r["id"] for r in open_capas if r["create_date"].date() < today - timedelta(days=90)]
        kpis = [
            c.kpi_window("contain", _("Days to contain"), _("Median, major and critical"), "days", "containDays",
                         contain, _("From nonconformities"), "tk.iso.nonconformity", _("Contained problems")),
            c.kpi_window("repeat", _("Problems that came back"),
                         _("Repeats within %(days)s days", days=env.company.tk_iso_recurrence_days or 180), "pct",
                         "repeatRate", repeat, _("From nonconformities"), "tk.iso.nonconformity", _("Repeats")),
        ]
        if has_capa:
            kpis[:0] = [c.kpi("overdue", _("Corrective actions overdue"), _("Open actions past their due date"), "pct",
                              "capaOverdue", overdue["value"], None, None, _("From corrective actions"),
                              _open("tk.iso.capa", _("Overdue actions"), overdue["ids"]))]
            kpis += [
                c.kpi_window("effective", _("Actions that worked"), _("Met their effectiveness target"), "pct",
                             "effectiveness", effective, _("From effectiveness checks"), "tk.iso.capa",
                             _("Actions that worked")),
                c.kpi("age90", _("Actions older than 90 days"), _("Share of open actions"), "pct", "ageing90",
                      _rate(len(old), len(open_capas)), None, None, _("From corrective actions"),
                      _open("tk.iso.capa", _("Actions older than 90 days"), old)),
            ]
        if c.sees_costs:
            def cost_per(start, end):
                raised = [r for r in ncs if _in(r["detected_on"], start, end)]
                cost = c.failure_cost(start, end)
                return (round(cost / len(raised), 2) if raised else None), [r["id"] for r in raised]
            kpis.append(c.kpi_window("cost_per", _("Failure cost per problem"), _("Internal and external failure ÷ raised"),
                                     "money", "costPerNc", cost_per, _("From cost records and nonconformities"),
                                     "tk.iso.nonconformity", _("Problems raised")))

        severity = {key: [] for key in ("minor", "major", "critical")}
        for start, end in c.buckets:
            for key in severity:
                severity[key].append(_open("tk.iso.nonconformity", _("Nonconformities"),
                                           [r["id"] for r in ncs if r["severity"] == key and _in(r["detected_on"], start, end)]))
        by_process = {}
        for r in ncs:
            if r["severity"] in SERIOUS and r["containment_verified_on"] and r["detected_on"] >= c.buckets[0][0]:
                name = r["process_id"][1] if r["process_id"] else _("No process")
                entry = by_process.setdefault(name, {"days": [], "ids": []})
                entry["days"].append((r["containment_verified_on"].date() - r["detected_on"]).days)
                entry["ids"].append(r["id"])
        contain_chart = sorted(({"name": name, "value": round(median(entry["days"]), 1),
                                 "open": _open("tk.iso.nonconformity", name, entry["ids"])}
                                for name, entry in by_process.items()), key=lambda item: item["value"])
        ages = []
        for label, low, high in [] if not has_capa else ((_("0–30 days"), 0, 30), (_("31–60 days"), 31, 60), (_("61–90 days"), 61, 90),
                                 (_("Over 90 days"), 91, 100000)):
            ids = [r["id"] for r in open_capas if low <= (today - r["create_date"].date()).days <= high]
            ages.append({"name": label, "open": _open("tk.iso.capa", label, ids)})
        return {"kpis": kpis, "severity": severity, "contain": contain_chart, "ageing": ages,
                "queue": self._actions_at_risk(c) if has_capa else []}

    def _actions_at_risk(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env, today = c.env, c.today
        Capa = env["tk.iso.capa"]
        severity_labels = dict(env["tk.iso.nonconformity"]._fields["severity"]._description_selection(env))
        capas = Capa.search(c.co([("state", "in", ("planned", "in_progress", "implemented", "not_effective"))]))
        rows = []
        for capa in capas:
            late = (today - capa.due_date).days if capa.due_date and capa.state in ("planned", "in_progress") else 0
            check_late = ((today - capa.effectiveness_check_on).days if capa.state == "implemented"
                          and capa.effectiveness_check_on else 0)
            if capa.state == "not_effective":
                why, days = _("Not effective: a new action is needed"), max(late, 0)
            elif capa.iteration and capa.iteration > 1 and capa.state in ("planned", "in_progress"):
                why, days = _("Failed its effectiveness check %(count)s times", count=capa.iteration - 1), late
            elif late > 0:
                why, days = _("%(days)s days past its due date", days=late), late
            elif check_late > 0:
                why, days = _("Effectiveness check due %(days)s days ago", days=check_late), check_late
            elif capa.nc_id.recurrence_of_id:
                why, days = _("The same problem came back"), 0
            else:
                continue
            nc = capa.nc_id
            rows.append({"id": capa.id, "ref": capa.name, "title": capa.title, "nc": nc.name or "",
                         "severity": nc.severity or "", "severity_label": severity_labels.get(nc.severity, ""),
                         "owner": capa.owner_id.name or "", "days": days,
                         "cost": (nc.cost_total or 0.0) if c.sees_costs else None, "why": why,
                         "open": _open("tk.iso.capa", capa.name, capa.ids)})
        rows.sort(key=lambda row: (-row["days"], row["ref"]))
        return rows[:12]

    # ------------------------------------------------------------------
    # Customer response
    # ------------------------------------------------------------------
    def _customers(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env, now = c.env, fields.Datetime.now()
        Complaint = env["tk.iso.complaint"]
        has_sale = "sale_order_id" in Complaint._fields and c.can_read("sale.order")
        has_survey = "tk_iso_survey_score" in Complaint._fields
        has_product = "product_id" in Complaint._fields
        names = ["received_at", "ack_due_at", "acknowledged_at", "response_due_on", "responded_at", "justified",
                 "state", "process_id", "rating"]
        names += ["sale_order_id"] if has_sale else []
        names += ["tk_iso_survey_score", "tk_iso_survey_state"] if has_survey else []
        names += ["product_id"] if has_product else []
        rows = Complaint.search_read(c.co([("received_at", ">=", c.dt_start(c.buckets[0][0]))]), names)
        for row in rows:
            row["day"] = row["received_at"].date()
            # the closing survey's score, otherwise the customer's own rating (1 to 5 stars, out of 100)
            row["score"] = (row["tk_iso_survey_score"] if has_survey and row["tk_iso_survey_state"] == "done"
                            else int(row["rating"]) * 20 if row["rating"] else None)

        def ack(start, end):
            seen = [r for r in rows if _in(r["day"], start, end) and r["ack_due_at"]
                    and (r["acknowledged_at"] or r["ack_due_at"] < now)]
            late = [r["id"] for r in seen if not r["acknowledged_at"] or r["acknowledged_at"] > r["ack_due_at"]]
            return _rate(len(seen) - len(late), len(seen)), late

        def answered(start, end):
            seen = [r for r in rows if _in(r["day"], start, end) and r["response_due_on"]
                    and (r["responded_at"] or r["response_due_on"] < c.today)]
            late = [r["id"] for r in seen if not r["responded_at"] or r["responded_at"].date() > r["response_due_on"]]
            return _rate(len(seen) - len(late), len(seen)), late

        def justified(start, end):
            seen = [r for r in rows if _in(r["day"], start, end) and r["state"] in ("responded", "closed")]
            ours = [r["id"] for r in seen if r["justified"]]
            return _rate(len(ours), len(seen)), ours

        settings = env.company
        kpis = [
            c.kpi_window("ack", _("Acknowledged on time"),
                         _("Within %(hours)s hours", hours=settings.tk_iso_complaint_ack_hours or 24), "pct", "ackOnTime",
                         ack, _("From complaints"), "tk.iso.complaint", _("Complaints acknowledged late")),
            c.kpi_window("answered", _("Answered on time"),
                         _("Within %(days)s days", days=settings.tk_iso_complaint_answer_days or 10), "pct",
                         "answerOnTime", answered, _("From complaints"), "tk.iso.complaint", _("Complaints answered late")),
        ]
        if has_sale:
            def per100(start, end):
                linked = [r["id"] for r in rows if _in(r["day"], start, end) and r["sale_order_id"]]
                orders = c.order_count(start, end)
                return (round(100.0 * len(linked) / orders, 2) if orders else None), linked
            kpis.append(c.kpi_window("per100", _("Complaints per 100 orders"), _("Linked to confirmed sales orders"),
                                     "dec", "complaintsPer100", per100, _("From complaints and sales orders"),
                                     "tk.iso.complaint", _("Complaints on orders")))
        else:
            def received(start, end):
                ids = [r["id"] for r in rows if _in(r["day"], start, end)]
                return len(ids), ids
            kpis.append(c.kpi_window("received", _("Complaints received"), _("This period"), "int", None, received,
                                     _("From complaints"), "tk.iso.complaint", _("Complaints received")))
        def satisfaction(start, end):
            scored = [r for r in rows if _in(r["day"], start, end) and r["score"] is not None]
            return (round(sum(r["score"] for r in scored) / len(scored), 1) if scored else None,
                    [r["id"] for r in scored])
        kpis.append(c.kpi_window("satisfaction", _("Satisfaction after closing"), _("Customer rating, 0–100"),
                                 "score", "satisfaction", satisfaction, _("From customer feedback"),
                                 "tk.iso.complaint", _("Scored complaints")))
        kpis.append(c.kpi_window("justified", _("Complaints we caused"), _("Justified ÷ answered"), "pct", "justified",
                                 justified, _("From complaints"), "tk.iso.complaint", _("Justified complaints")))

        # complaints per 100 orders by product category, or by process without the Sales and Product connections
        by_group, per_orders = {}, False
        window = [r for r in rows if _in(r["day"], c.buckets[0][0], c.dt)]
        if has_sale and has_product:
            per_orders = True
            products = env["product.product"].browse({r["product_id"][0] for r in window if r["product_id"]})
            categ = {product.id: product.categ_id.display_name for product in products}
            for r in window:
                if r["product_id"]:
                    by_group.setdefault(categ.get(r["product_id"][0]) or _("Other"), []).append(r["id"])
            orders = c.orders_by_category(c.buckets[0][0], c.dt)
            groups = [{"name": name, "value": round(100.0 * len(ids) / orders[name], 2),
                       "open": _open("tk.iso.complaint", name, ids)}
                      for name, ids in by_group.items() if orders.get(name)]
        else:
            for r in window:
                by_group.setdefault(r["process_id"][1] if r["process_id"] else _("No process"), []).append(r["id"])
            groups = [{"name": name, "value": len(ids), "open": _open("tk.iso.complaint", name, ids)}
                      for name, ids in by_group.items()]
        groups.sort(key=lambda item: -item["value"])

        times = {"ack_hours": [], "answer_days": []}
        for start, end in c.buckets:
            acked = [r for r in rows if _in(r["day"], start, end) and r["acknowledged_at"]]
            answered_rows = [r for r in rows if _in(r["day"], start, end) and r["responded_at"]]
            times["ack_hours"].append(round(sum((r["acknowledged_at"] - r["received_at"]).total_seconds() / 3600
                                                for r in acked) / len(acked), 1) if acked else None)
            times["answer_days"].append(round(sum((r["responded_at"] - r["received_at"]).total_seconds() / 86400
                                                  for r in answered_rows) / len(answered_rows), 1)
                                        if answered_rows else None)
        scatter = [{"x": round((r["responded_at"] - r["received_at"]).total_seconds() / 86400, 1),
                    "y": round(r["score"]), "id": r["id"]}
                   for r in window if r["responded_at"] and r["score"] is not None]
        open_ids = Complaint.search(c.co([("state", "not in", ("closed", "cancelled"))])).ids
        return {"kpis": kpis, "groups": groups, "per_orders": per_orders, "times": times, "scatter": scatter,
                "open": _open("tk.iso.complaint", _("Open complaints"), open_ids)}

    # ------------------------------------------------------------------
    # Supplier quality
    # ------------------------------------------------------------------
    def _suppliers(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env, today = c.env, c.today
        Approval, NC, Scar = env["tk.iso.supplier.approval"], env["tk.iso.nonconformity"], env["tk.iso.scar"]
        has_stock = c.can_read("stock.move")
        has_purchase = c.can_read("purchase.order")
        has_otd = has_purchase and "on_time_rate" in env["res.partner"]._fields
        min_score = env.company.tk_iso_supplier_min_score or 60
        nc_rows = NC.search_read(c.co([("source", "=", "supplier"), ("detected_on", ">=", c.buckets[0][0])]),
                                 ["partner_id", "qty_affected", "detected_on"])
        for row in nc_rows:
            row["partner"] = row["partner_id"][0] if row["partner_id"] else False

        def defects(start, end):
            rows = [r for r in nc_rows if _in(r["detected_on"], start, end)]
            return sum(r["qty_affected"] or 0 for r in rows), [r["id"] for r in rows]

        kpis = []
        if has_stock:
            def ppm(start, end):
                qty, ids = defects(start, end)
                received = sum(c.received(start, end).values())
                return (round(qty / received * 1e6) if received else None), ids
            kpis.append(c.kpi_window("ppm", _("Supplier defects"), _("Parts per million received"), "ppm", "ppm", ppm,
                                     _("From nonconformities and receipts"), "tk.iso.nonconformity",
                                     _("Supplier nonconformities")))
        else:
            def nc_count(start, end):
                ids = defects(start, end)[1]
                return len(ids), ids
            kpis.append(c.kpi_window("supplier_nc", _("Supplier nonconformities"), _("Raised this period"), "int",
                                     None, nc_count, _("From nonconformities"), "tk.iso.nonconformity",
                                     _("Supplier nonconformities")))
        approvals = Approval.search(c.co([]))
        spend = c.purchases(c.df, c.dt) if has_purchase else {}
        if has_otd:
            # Odoo gives -1 when no receipt of the supplier was measured yet
            rated = [a for a in approvals if spend.get(a.partner_id.commercial_partner_id.id)
                     and a.partner_id.on_time_rate >= 0]
            weight = sum(spend[a.partner_id.commercial_partner_id.id] for a in rated)
            otd = (round(sum(a.partner_id.on_time_rate * spend[a.partner_id.commercial_partner_id.id] for a in rated)
                         / weight, 1) if weight else None)
            kpis.append(c.kpi("otd", _("On-time delivery"), _("Weighted by purchase value"), "pct", "otd", otd, None,
                              None, _("From receipts"), _open("tk.iso.supplier.approval", _("Suppliers"), [a.id for a in rated])))

        # who needs review, and why (first reason wins)
        expired = env["tk.iso.supplier.certificate"].search(c.co([("status", "=", "expired")]))
        expired_by = {}
        for cert in expired:
            expired_by.setdefault(cert.partner_id.commercial_partner_id.id, cert)
        has_scar = c.can_read("tk.iso.scar")
        late_scars = Scar.search(c.co([("state", "=", "sent"), ("overdue", "=", True)])) if has_scar else Scar
        scar_by = {}
        for scar in late_scars:
            scar_by.setdefault(scar.partner_id.commercial_partner_id.id, scar)
        open_orders = c.open_purchases() if has_purchase else {}
        state_labels = dict(Approval._fields["state"]._description_selection(env))
        queue, reasons = [], {}
        for approval in approvals:
            partner = approval.partner_id.commercial_partner_id
            why = days = reason = None
            if approval.state in ("evaluating", "probation", "disqualified"):
                reason = _("Not approved")
                why = _("Status: %(state)s", state=state_labels.get(approval.state, ""))
                days = (today - approval.create_date.date()).days
            elif approval.last_score and approval.last_score < min_score:
                reason = _("Score below %(min)s", min=min_score)
                why = _("Score %(score)s is below the minimum of %(min)s", score=round(approval.last_score), min=min_score)
                days = 0
            elif partner.id in expired_by:
                cert = expired_by[partner.id]
                reason = _("Certificate expired")
                days = (today - cert.expires_on).days if cert.expires_on else 0
                why = _("Certificate expired %(days)s days ago", days=days)
            elif partner.id in scar_by:
                scar = scar_by[partner.id]
                reason = _("Answer overdue")
                days = (today - scar.requested_response_by).days if scar.requested_response_by else 0
                why = _("Corrective action answer %(days)s days overdue", days=days)
            if not reason:
                continue
            value = open_orders.get(partner.id, 0.0)
            entry = reasons.setdefault(reason, {"value": 0.0, "ids": []})
            entry["value"] += value
            entry["ids"].append(approval.id)
            queue.append({"id": approval.id, "name": partner.display_name, "orders": value if has_purchase else None,
                          "score": round(approval.last_score) if approval.last_score else None, "days": days,
                          "why": why, "open": _open("tk.iso.supplier.approval", partner.display_name, approval.ids)})
        queue.sort(key=lambda row: (-(row["orders"] or 0), -row["days"]))
        if has_purchase:
            at_risk = sum(entry["value"] for entry in reasons.values())
            purchasing = sum(spend.values())
            kpis.append(c.kpi("var", _("Purchase value at risk"),
                              _("%(share)s of purchasing · needs review", share=("%s%%" % _rate(at_risk, purchasing))
                                if purchasing else "—"),
                              "money", "valueAtRisk", at_risk, None, None, _("From purchase orders and approvals"),
                              _open("tk.iso.supplier.approval", _("Suppliers to review"), [row["id"] for row in queue]),
                              thv=_rate(at_risk, purchasing) or 0))
        else:
            kpis.append(c.kpi("review", _("Suppliers to review"), _("Not approved, low score, expired or late"), "int",
                              None, len(queue), None, None, _("From supplier approvals"),
                              _open("tk.iso.supplier.approval", _("Suppliers to review"), [row["id"] for row in queue])))
        sent = Scar.search(c.co([("state", "=", "sent")])) if has_scar else Scar
        if has_scar:
            kpis.append(c.kpi("scar", _("Supplier answers overdue"),
                              _("Over the %(days)s-day answer time", days=env.company.tk_iso_scar_response_days or 14),
                              "pct", "scarOverdue", _rate(len(late_scars), len(sent)), None, None,
                              _("From supplier action requests"), _open("tk.iso.scar", _("Late answers"), late_scars.ids)))
        window = [r for r in nc_rows if _in(r["detected_on"], c.df, c.dt)]
        weights = {}
        for r in window:
            weights[r["partner"]] = weights.get(r["partner"], 0) + (r["qty_affected"] or 1)
        top = sorted(weights, key=lambda key: -weights[key])[:3]
        kpis.append(c.kpi("top3", _("Top 3 suppliers' share"), _("Of all supplier defects"), "pct", "top3Share",
                          _rate(sum(weights[key] for key in top), sum(weights.values())), None, None,
                          _("From nonconformities"),
                          _open("tk.iso.nonconformity", _("Defects from the top 3"), [r["id"] for r in window if r["partner"] in top])))

        # defects by supplier: PPM with Inventory, otherwise the number of nonconformities
        received = c.received(c.buckets[0][0], c.dt) if has_stock else {}
        by_partner = {}
        for r in nc_rows:
            if r["partner"]:
                entry = by_partner.setdefault(r["partner"], {"name": r["partner_id"][1], "qty": 0, "ids": []})
                entry["qty"] += r["qty_affected"] or 0
                entry["ids"].append(r["id"])
        bars = []
        for partner_id, entry in by_partner.items():
            value = round(entry["qty"] / received[partner_id] * 1e6) if has_stock and received.get(partner_id) else (
                None if has_stock else len(entry["ids"]))
            if value is not None:
                bars.append({"name": entry["name"], "value": value,
                             "open": _open("tk.iso.nonconformity", entry["name"], entry["ids"])})
        bars.sort(key=lambda item: item["value"])
        def on_time(approval):
            """Receipts on time (Inventory with Purchase), otherwise the delivery score of the last evaluation."""
            if has_otd and approval.partner_id.on_time_rate >= 0:
                return approval.partner_id.on_time_rate
            return approval.evaluation_ids.filtered(lambda e: e.state == "done").sorted(
                lambda e: (e.period_to, e.id))[-1:].delivery_score
        quadrant = [{"name": a.partner_id.display_name, "otd": round(on_time(a), 1),
                     "score": round(a.last_score), "spend": spend.get(a.partner_id.commercial_partner_id.id, 0.0),
                     "open": _open("tk.iso.supplier.approval", a.partner_id.display_name, a.ids)}
                    for a in approvals if a.last_score]
        return {"kpis": kpis, "defects": bars, "ppm": has_stock, "quadrant": quadrant, "money": has_purchase,
                "reasons": sorted(({"name": name, "value": entry["value"] if has_purchase else len(entry["ids"]),
                                    "open": _open("tk.iso.supplier.approval", name, entry["ids"])}
                                   for name, entry in reasons.items()), key=lambda item: item["value"]),
                "queue": queue[:12]}

    # ------------------------------------------------------------------
    # Production and delivery (needs the Inventory connection)
    # ------------------------------------------------------------------
    def _production(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env = c.env
        if not c.can_read("stock.move"):
            return None
        NC = env["tk.iso.nonconformity"]
        # defects in what we make and ship: goods found bad at receipt are the supplier's (Supplier Quality section)
        ncs = NC.search_read(c.co([("detected_on", ">=", c.buckets[0][0]), ("qty_affected", ">", 0),
                                   ("source", "!=", "supplier")]),
                             ["qty_affected", "detected_on"] + (["product_id"] if "product_id" in NC._fields else []))
        def defects_per1k(start, end):
            rows = [r for r in ncs if _in(r["detected_on"], start, end)]
            units = c.shipped(start, end)
            return (round(sum(r["qty_affected"] for r in rows) / units * 1000, 2) if units else None), [r["id"] for r in rows]
        series = [defects_per1k(start, end) for start, end in c.buckets]
        per1k, ids_by_bucket = [value for value, ids in series], [ids for value, ids in series]
        # the whole period against the period before, like the other figures (the chart shows the 6-period average)
        kpis = [c.kpi_window("per1k", _("Defects per 1,000 shipped"), _("Defective units per 1,000 shipped"), "dec",
                             "defectsPer1k", defects_per1k, _("From nonconformities and deliveries"),
                             "tk.iso.nonconformity", _("Nonconformities"))]
        if c.can_read("mrp.production"):
            def mo_rate(start, end):
                done = env["mrp.production"].search(c.co([("state", "=", "done"), ("date_finished", ">=", c.dt_start(start)),
                                                          ("date_finished", "<=", c.dt_end(end))]))
                bad = done.filtered(lambda production: production.tk_iso_nc_count)
                return _rate(len(bad), len(done)), bad.ids
            kpis.append(c.kpi_window("mo", _("Orders with a defect"), _("Share of production orders"), "pct", "moDefect",
                                     mo_rate, _("From production orders"), "mrp.production", _("Orders with a defect")))
        quants = c.quarantine()
        kpis.append(c.kpi("hold", _("Value on hold"),
                          _("%(units)s units in quarantine", units=int(sum(q.quantity for q in quants))), "money",
                          "quarantine", sum(q.quantity * q.product_id.standard_price for q in quants), None, None,
                          _("From the quarantine location"), _open("stock.quant", _("Stock on hold"), quants.ids)))
        if c.sees_costs:
            def scrap(start, end):
                units = c.shipped(start, end)
                return (round(c.failure_cost(start, end) / units * 1000, 2) if units else None), c.cost_ids(start, end, FAILURE)
            kpis.append(c.kpi_window("scrap", _("Scrap & rework per 1,000"), _("Failure cost per 1,000 units shipped"),
                                     "money", "scrapPer1k", scrap, _("From cost records and deliveries"),
                                     "tk.iso.cost.entry", _("Failure costs")))
        pareto = []
        if "product_id" in NC._fields:
            by_product = {}
            for r in ncs:
                if r["product_id"]:
                    by_product.setdefault(r["product_id"][1], []).append(r["id"])
            pareto = sorted(({"name": name, "value": len(ids), "open": _open("tk.iso.nonconformity", name, ids)}
                             for name, ids in by_product.items()), key=lambda item: -item["value"])[:10]
        Disposition = env["tk.iso.nc.disposition"]
        rows = Disposition.search_read(c.co([("state", "=", "executed"), ("executed_on", ">=", c.buckets[0][0])]),
                                       ["decision", "executed_on", "qty"])
        dispositions = {key: [] for key in DISPOSITION_GROUPS}
        for start, end in c.buckets:
            for key, decisions in DISPOSITION_GROUPS.items():
                ids = [r["id"] for r in rows if r["decision"] in decisions and _in(r["executed_on"], start, end)]
                dispositions[key].append(_open("tk.iso.nc.disposition", _("Decisions"), ids))
        return {"kpis": kpis, "per1k": per1k,
                "per1k_open": [_open("tk.iso.nonconformity", _("Nonconformities"), ids) for ids in ids_by_bucket],
                "pareto": pareto, "dispositions": dispositions}

    # ------------------------------------------------------------------
    # Risk, safety and obligations
    # ------------------------------------------------------------------
    def _risk(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env = c.env
        risks = env["tk.iso.risk"].search(c.co([("state", "!=", "closed")]))
        above = risks.filtered(lambda risk: risk.level in ("high", "critical"))
        treated = risks.filtered(lambda risk: risk.inherent_score and risk.residual_score)
        reduction = (round(sum((r.inherent_score - r.residual_score) / r.inherent_score * 100 for r in treated)
                           / len(treated), 1) if treated else None)
        kpis = [
            c.kpi("above", _("Risks above appetite"), _("High or critical now"), "pct", "riskAbove",
                  _rate(len(above), len(risks)), None, None, _("From the risk register"),
                  _open("tk.iso.risk", _("Risks above appetite"), above.ids)),
            c.kpi("reduction", _("Risk taken out by treatment"), _("Average fall in score"), "pct", "riskReduction",
                  reduction, None, None, _("From the risk register"), _open("tk.iso.risk", _("Treated risks"), treated.ids)),
        ]
        incidents = []
        if c.can_read("tk.iso.ohs.incident"):
            rows = env["tk.iso.ohs.incident"].search_read(
                c.co([("occurred_at", ">=", c.dt_start(c.buckets[0][0])), ("state", "!=", "cancelled")]),
                ["kind", "occurred_at"])
            for row in rows:
                row["day"] = row["occurred_at"].date() if row["occurred_at"] else None
            incidents = {key: [] for key in INCIDENT_GROUPS}
            for start, end in c.buckets:
                for key, kinds in INCIDENT_GROUPS.items():
                    incidents[key].append(_open("tk.iso.ohs.incident", _("Incidents"), [
                        r["id"] for r in rows if r["kind"] in kinds and _in(r["day"], start, end)]))

            def near_ratio(index):
                near = sum(item["count"] for item in incidents["near"][index:index + 3])
                hurt = sum(item["count"] for item in incidents["first_aid"][index:index + 3]) + \
                    sum(item["count"] for item in incidents["lost"][index:index + 3])
                return round(near / hurt, 1) if hurt else None
            size = len(c.buckets)
            kpis.append(c.kpi("near", _("Near misses per injury"), _("Last 3 periods · higher is better"), "ratio",
                              "nearMiss", near_ratio(size - 3), near_ratio(size - 6) if size >= 6 else None, None,
                              _("From incidents"), _open("tk.iso.ohs.incident", _("Near misses"), [
                                  i for item in incidents["near"][-3:] for i in item["ids"]])))
            lost = [i for item in incidents["lost"][-1:] for i in item["ids"]]
            hours = c.hours_worked(c.df, c.dt)
            kpis.append(c.kpi("ltifr", _("Lost-time injury rate"), _("Per million hours worked (estimated)"), "dec",
                              "ltifr", round(len(lost) * 1e6 / hours, 2) if hours else None, None, None,
                              _("From incidents and working time"), _open("tk.iso.ohs.incident", _("Lost-time injuries"), lost)))
        obligations = None
        if c.can_read("tk.iso.compliance.obligation"):
            Obligation = env["tk.iso.compliance.obligation"]
            active = Obligation.search(c.co([("state", "=", "active")]))
            due = active.filtered("evaluation_due")
            kpis.append(c.kpi("obl", _("Legal duties overdue"), _("Evaluations past due"), "pct", "oblOverdue",
                              _rate(len(due), len(active)), None, None, _("From compliance obligations"),
                              _open("tk.iso.compliance.obligation", _("Evaluations due"), due.ids)))
            labels = dict(Obligation._fields["compliance_status"]._description_selection(c.env))
            obligations = [{"key": key, "name": labels.get(key, key),
                            "open": _open("tk.iso.compliance.obligation", labels.get(key, key),
                                          active.filtered(lambda o, key=key: o.compliance_status == key).ids)}
                           for key in ("compliant", "partial", "non_compliant", "not_evaluated")]
            obligations.append({"key": "due", "name": _("Evaluation overdue"),
                                "open": _open("tk.iso.compliance.obligation", _("Evaluations due"), due.ids)})
        top = risks.filtered("inherent_score").sorted(lambda risk: -risk.inherent_score)[:8]
        return {"kpis": kpis, "incidents": incidents or None, "obligations": obligations,
                "risks": [{"name": risk.title, "inherent": risk.inherent_score, "residual": risk.residual_score,
                           "open": _open("tk.iso.risk", risk.title, risk.ids)} for risk in top]}

    # ------------------------------------------------------------------
    # People, documents and instruments
    # ------------------------------------------------------------------
    def _people(self, c):
        _ = c.env._  # the user's language, also outside a web request
        env, today = c.env, c.today
        env.flush_all()     # the competence matrix is a view over other tables
        Matrix = env["tk.iso.competence.matrix"]
        has_matrix = c.can_read("tk.iso.competence.matrix")
        matrix = Matrix.search_read(c.co([]), ["status", "role_id"]) if has_matrix else []
        held = [r["id"] for r in matrix if r["status"] in ("ok", "expiring")]
        gaps = [r["id"] for r in matrix if r["status"] not in ("ok", "expiring")]
        quals = env["tk.iso.qualification"].search(c.co([("expires_on", ">=", today),
                                                        ("expires_on", "<=", today + timedelta(days=60))]))
        Ack = env["tk.iso.document.ack"]
        acks = Ack.search_read(c.co([("version_id.state", "=", "effective")]), ["state", "version_id"])
        Equipment = env["tk.iso.equipment"]
        instruments = Equipment.search(c.co([("state", "in", ("in_service", "oot"))]))
        trusted = instruments.filtered(lambda e: e.state == "in_service" and e.calibration_status in ("ok", "due"))
        kpis = [] if not has_matrix else [
            c.kpi("comp", _("Competence coverage"), _("Required skills held, by role"), "pct", "competence",
                  _rate(len(held), len(matrix)), None, None, _("From the competence matrix"),
                  _open("tk.iso.competence.matrix", _("Competence gaps"), gaps))]
        kpis += [
            c.kpi("qual", _("Qualifications expiring"), _("In the next 60 days"), "int", "qualExpiring", len(quals),
                  None, None, _("From qualifications"), _open("tk.iso.qualification", _("Expiring qualifications"), quals.ids)),
            c.kpi("read", _("Read and understood"), _("Effective documents"), "pct", "readRate",
                  _rate(len([a for a in acks if a["state"] == "done"]), len(acks)), None, None,
                  _("From reading confirmations"),
                  _open("tk.iso.document.ack", _("Still to read"), [a["id"] for a in acks if a["state"] != "done"])),
            c.kpi("trust", _("Instruments you can trust"), _("In tolerance and not overdue"), "pct", "calibCompliance",
                  _rate(len(trusted), len(instruments)), None, None, _("From measuring equipment"),
                  _open("tk.iso.equipment", _("Instruments to check"), (instruments - trusted).ids)),
        ]
        has_requests = "maintenance_request_ids" in Equipment._fields and c.can_read("maintenance.request")
        horizon = today + timedelta(days=56)
        coming = instruments.filtered(lambda e: e.state == "in_service" and e.next_due_on and e.next_due_on <= horizon)

        def requested(equipment):
            # an open request: the Maintenance connection's own rule
            return bool(has_requests and equipment.maintenance_request_ids.filtered_domain(
                [("stage_id.done", "=", False), ("archive", "=", False)]))
        if has_requests:
            soon = instruments.filtered(
                lambda e: e.state == "in_service"
                          and (not e.next_due_on or e.next_due_on <= today + timedelta(days=14)))
            missing = soon.filtered(lambda e: not requested(e))
            kpis.append(c.kpi("calreq", _("Calibrations due, no request"), _("Due in 14 days, no maintenance request"),
                              "pct", "calibNoRequest", _rate(len(missing), len(soon)), None, None,
                              _("From equipment and maintenance"),
                              _open("tk.iso.equipment", _("No maintenance request yet"), missing.ids)))
        roles = {}
        for r in matrix:
            name = r["role_id"][1] if r["role_id"] else _("No role")
            entry = roles.setdefault(name, {"held": 0, "total": 0, "gaps": []})
            entry["total"] += 1
            if r["status"] in ("ok", "expiring"):
                entry["held"] += 1
            else:
                entry["gaps"].append(r["id"])
        coverage = sorted(({"name": name, "value": _rate(entry["held"], entry["total"]),
                            "open": _open("tk.iso.competence.matrix", name, entry["gaps"])}
                           for name, entry in roles.items()), key=lambda item: item["value"])
        versions = env["tk.iso.document.version"].browse({a["version_id"][0] for a in acks})
        type_of = {version.id: version.type_id.display_name or _("Other") for version in versions}
        types = {}
        for a in acks:
            entry = types.setdefault(type_of.get(a["version_id"][0], _("Other")), {"done": 0, "total": 0, "todo": []})
            entry["total"] += 1
            if a["state"] == "done":
                entry["done"] += 1
            else:
                entry["todo"].append(a["id"])
        reading = [{"name": name, "value": _rate(entry["done"], entry["total"]),
                    "open": _open("tk.iso.document.ack", name, entry["todo"])} for name, entry in types.items()]
        weeks = []
        for index in range(8):
            start, end = today + timedelta(days=7 * index), today + timedelta(days=7 * index + 6)
            due = coming.filtered(lambda e, s=start, t=end: (s <= e.next_due_on <= t) or (index == 0 and e.next_due_on < s))
            with_request = due.filtered(requested)
            weeks.append({"label": format_date(env, start, date_format="MMM d"),
                          "with": _open("tk.iso.equipment", _("Request open"), with_request.ids),
                          "without": _open("tk.iso.equipment", _("No request yet"), (due - with_request).ids)})
        oot = []
        for assessment in env["tk.iso.oot.assessment"].search(c.co([("state", "=", "open")]), order="create_date"):
            lots = assessment.lot_ids if "lot_ids" in assessment._fields else []
            days = (today - assessment.create_date.date()).days
            oot.append({"id": assessment.id, "ref": assessment.equipment_id.display_name,
                        "found": assessment.as_found_error, "limit": assessment.tolerance_used,
                        "unit": assessment.equipment_id.unit or "", "lots": len(lots), "days": days,
                        "why": _("Decision on the product open for %(days)s days", days=days),
                        "open": _open("tk.iso.oot.assessment", assessment.display_name, assessment.ids)})
        return {"kpis": kpis, "coverage": coverage, "reading": reading, "calibration": weeks,
                "requests": has_requests, "queue": oot}


class Ctx:
    """The period, the companies and the shared lookups of one dashboard call."""

    def __init__(self, env, today, df, dt, buckets, period):
        self.env, self.today, self.df, self.dt, self.buckets, self.period = env, today, df, dt, buckets, period
        length = (dt - df).days + 1
        self.prev_dt = df - timedelta(days=1)
        self.prev_df = self.prev_dt - timedelta(days=length - 1)
        self.companies = env.companies.ids
        self.company = env.company
        self.sees_costs = any(env.user.has_group(group) for group in COST_GROUPS)
        self._cache = {}

    def co(self, domain, field="company_id"):
        return [(field, "in", self.companies)] + list(domain)

    @staticmethod
    def dt_start(day):
        return datetime.combine(day, time.min)

    @staticmethod
    def dt_end(day):
        return datetime.combine(day, time.max)

    def label(self, start, end):
        if (end - start).days >= 27:
            return format_date(self.env, end, date_format="MMM yy")
        return format_date(self.env, end, date_format="MMM d")

    def can_read(self, model):
        return model in self.env and self.env[model].has_access("read")

    # -- figures --------------------------------------------------------
    def kpi(self, key, title, sub, unit, th, value, prev, spark, source, open_, thv=None):
        return {"key": key, "title": title, "sub": sub, "unit": unit, "th": th, "value": value, "prev": prev,
                "spark": spark, "source": source, "open": open_, "thv": thv}

    def kpi_window(self, key, title, sub, unit, th, measure, source, model, name):
        """A figure measured over the period, the period before and the trend periods (sparkline)."""
        value, ids = measure(self.df, self.dt)
        prev = measure(self.prev_df, self.prev_dt)[0] if self.period != "all" else None
        spark = [measure(start, end)[0] for start, end in self.buckets[-8:]]
        return self.kpi(key, title, sub, unit, th, value, prev, spark, source, _open(model, name, ids))

    # -- shared lookups -------------------------------------------------
    def readiness(self):
        _ = self.env._  # the user's language, also outside a web request
        env = self.env
        env.flush_all()     # the readiness view reads other models' tables
        lines = env["tk.iso.readiness"].search_read(
            self.co([("edition_id_is_current", "=", True), ("readiness", "in", ("ready", "partial", "gap"))]),
            ["company_standard_id", "clause_id", "readiness", "edition_id"])
        clauses = env["tk.iso.clause"].browse({line["clause_id"][0] for line in lines if line["clause_id"]})
        chapter_of = {clause.id: (clause.number or "").split(".")[0] for clause in clauses}
        editions = {line["edition_id"][0] for line in lines if line["edition_id"]}
        headings = env["tk.iso.clause"].search([("edition_id", "in", list(editions)), ("is_heading", "=", True),
                                                ("number", "in", list(set(chapter_of.values())))])
        chapter_title = {heading.number: heading.title for heading in headings}

        def score(rows):
            total = len(rows)
            ready = len([r for r in rows if r["readiness"] == "ready"])
            partial = len([r for r in rows if r["readiness"] == "partial"])
            return {"ready": ready, "partial": partial, "gap": total - ready - partial, "total": total,
                    "score": round(100.0 * (ready + partial / 2) / total, 1) if total else None}

        def chapters(rows):
            result = {}
            for r in rows:
                number = chapter_of.get(r["clause_id"][0]) if r["clause_id"] else ""
                result.setdefault(number, []).append(r)
            out = []
            for number in sorted(result, key=lambda n: (len(n), n)):
                part = score(result[number])
                out.append({**part, "no": number, "title": chapter_title.get(number, ""),
                            "open": _open("tk.iso.readiness", chapter_title.get(number, number),
                                          [r["id"] for r in result[number] if r["readiness"] != "ready"])})
            return out
        standards = []
        by_std = {}
        for line in lines:
            if line["company_standard_id"]:
                by_std.setdefault(line["company_standard_id"], []).append(line)
        names = {std.id: std.edition_id.display_name or std.display_name
                 for std in env["tk.iso.company.standard"].browse([key[0] for key in by_std])}
        for (std_id, _name), rows in by_std.items():
            standards.append({"id": std_id, "name": names.get(std_id, _name), **score(rows),
                              "line_ids": [r["id"] for r in rows]})
        return {"lines": lines, **score(lines), "standards": standards, "chapters": chapters(lines),
                "chapters_by_std": {str(std_id): chapters(rows) for (std_id, _n), rows in by_std.items()}}

    def ncs(self):
        if "ncs" not in self._cache:
            self._cache["ncs"] = self.env["tk.iso.nonconformity"].search_read(
                self.co([("detected_on", ">=", self.buckets[0][0] - timedelta(days=1))]),
                ["detected_on", "severity", "containment_verified_on", "recurrence_of_id", "process_id", "state"])
        return self._cache["ncs"]

    def nc_flow(self):
        """Raised and closed per period, and the open backlog at each period's end. Closing dates come from the
        trail (status changes), read with sudo for the nonconformities the user can see."""
        _ = self.env._  # the user's language, also outside a web request
        NC = self.env["tk.iso.nonconformity"]
        rows = NC.search_read(self.co([("state", "!=", "cancelled")]), ["detected_on", "severity"])
        visible = {row["id"]: row for row in rows}
        closed_at = {}
        for entry in self.env["tk.iso.audit.log"].sudo().search_read(
                [("company_id", "in", self.companies), ("res_model", "=", NC._name), ("event", "=", "transition"),
                 ("res_id", "in", list(visible))], ["res_id", "at", "payload"], order="at, id"):
            try:
                target = json.loads(entry["payload"]).get("to")
            except ValueError:
                continue
            if target == "closed":
                closed_at[entry["res_id"]] = entry["at"].date()
        flow = {}
        for key, severities in (("all", None), ("serious", SERIOUS)):
            raised, closed, backlog = [], [], []
            pick = [row for row in rows if not severities or row["severity"] in severities]
            for start, end in self.buckets:
                raised.append(_open(NC._name, _("Raised"), [r["id"] for r in pick if _in(r["detected_on"], start, end)]))
                closed.append(_open(NC._name, _("Closed"), [r["id"] for r in pick if _in(closed_at.get(r["id"]), start, end)]))
                backlog.append(len([r for r in pick if r["detected_on"] and r["detected_on"] <= end
                                    and not (closed_at.get(r["id"]) and closed_at[r["id"]] <= end)]))
            flow[key] = {"raised": raised, "closed": closed, "backlog": backlog}
        return flow

    def capa_overdue(self):
        Capa = self.env["tk.iso.capa"]
        open_count = Capa.search_count(self.co([("state", "in", OPEN_CAPA)]))
        late = Capa.search(self.co([("state", "in", ("planned", "in_progress")), ("due_date", "<", self.today)]))
        return {"value": _rate(len(late), open_count), "ids": late.ids}

    def cost_ids(self, start, end, categories):
        return self.env["tk.iso.cost.entry"].search(self.co([("date", ">=", start), ("date", "<=", end),
                                                             ("category", "in", categories)])).ids

    def failure_cost(self, start, end):
        return sum(self.env["tk.iso.cost.entry"].browse(self.cost_ids(start, end, FAILURE)).mapped("amount"))

    def _to_company(self, amount, currency, day):
        target = self.company.currency_id
        if not currency or currency == target:
            return amount
        return currency._convert(amount, target, self.company, day or self.today)

    def sales(self, start, end):
        """Confirmed sales (untaxed, company currency), or None without the Sales connection."""
        if not self.can_read("sale.order"):
            return None
        orders = self.env["sale.order"].search(self.co([("state", "=", "sale"), ("date_order", ">=", self.dt_start(start)),
                                                        ("date_order", "<=", self.dt_end(end))]))
        return sum(self._to_company(o.amount_untaxed, o.currency_id, o.date_order.date()) for o in orders)

    def order_count(self, start, end):
        return self.env["sale.order"].search_count(self.co([("state", "=", "sale"), ("date_order", ">=", self.dt_start(start)),
                                                            ("date_order", "<=", self.dt_end(end))]))

    def orders_by_category(self, start, end):
        lines = self.env["sale.order.line"].search(self.co([("order_id.state", "=", "sale"),
                                                            ("order_id.date_order", ">=", self.dt_start(start)),
                                                            ("order_id.date_order", "<=", self.dt_end(end))]))
        orders = {}
        for line in lines:
            orders.setdefault(line.product_id.categ_id.display_name or "", set()).add(line.order_id.id)
        return {name: len(ids) for name, ids in orders.items()}

    def purchases(self, start, end):
        orders = self.env["purchase.order"].search(self.co([("state", "in", ("purchase", "done")),
                                                            ("date_order", ">=", self.dt_start(start)),
                                                            ("date_order", "<=", self.dt_end(end))]))
        spend = {}
        for order in orders:
            partner = order.partner_id.commercial_partner_id.id
            spend[partner] = spend.get(partner, 0.0) + self._to_company(order.amount_untaxed, order.currency_id,
                                                                        order.date_order.date())
        return spend

    def open_purchases(self):
        domain = [("state", "=", "purchase")]
        if "receipt_status" in self.env["purchase.order"]._fields:
            domain.append(("receipt_status", "!=", "full"))
        spend = {}
        for order in self.env["purchase.order"].search(self.co(domain)):
            partner = order.partner_id.commercial_partner_id.id
            spend[partner] = spend.get(partner, 0.0) + self._to_company(order.amount_untaxed, order.currency_id,
                                                                        order.date_order.date())
        return spend

    def _moves(self, code, start, end):
        return self.env["stock.move"].search(self.co([("state", "=", "done"), ("picking_code", "=", code),
                                                      ("date", ">=", self.dt_start(start)), ("date", "<=", self.dt_end(end))]))

    def received(self, start, end):
        """Units received per supplier (commercial partner)."""
        result = {}
        for move in self._moves("incoming", start, end):
            partner = move.picking_id.partner_id.commercial_partner_id.id
            if partner:
                result[partner] = result.get(partner, 0.0) + move.quantity
        return result

    def shipped(self, start, end):
        return sum(self._moves("outgoing", start, end).mapped("quantity"))

    def quarantine(self):
        warehouses = self.env["stock.warehouse"].search(self.co([]))
        locations = warehouses.mapped("tk_iso_quarantine_location_id") if \
            "tk_iso_quarantine_location_id" in warehouses._fields else self.env["stock.location"]
        if not locations:
            return self.env["stock.quant"]
        return self.env["stock.quant"].search([("location_id", "child_of", locations.ids), ("quantity", ">", 0)])

    def hours_worked(self, start, end):
        """Estimated: people × the company's hours per day × working days (no timesheets are read)."""
        people = self.env["resource.resource"].search_count(self.co([("resource_type", "=", "user")])) \
            if self.can_read("resource.resource") else 0
        hours_per_day = self.company.resource_calendar_id.hours_per_day or 8
        workdays = sum(1 for offset in range((end - start).days + 1) if (start + timedelta(days=offset)).weekday() < 5)
        return people * hours_per_day * workdays
