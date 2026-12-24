# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""What the nonconformity board and form show beyond the fields: the next step and what it waits for, the age,
the actions' progress and the tiles of the day. The checks are the workflow's own (``_iso_guard_*``), written as
a list so people see them before they press the button; tests keep the two in step."""
import json

from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.tools.misc import format_amount, format_date

from .iso_nonconformity import OPEN_CAPA_STATES, SEVERITIES

COST_GROUPS = ("tk_iso_compliance.group_iso_manager", "tk_iso_compliance.group_iso_top_management")
CLOSED_STATES = ("closed", "cancelled")
ROAD = ("draft", "contained", "investigating", "action", "verifying", "closed")


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    # the board shows every open status as a column, empty or not
    state = fields.Selection(group_expand="_tk_iso_expand_states")
    tk_iso_age_days = fields.Integer(string="Days Open", compute="_compute_tk_iso_board")
    tk_iso_next_step = fields.Char(string="Next Step", compute="_compute_tk_iso_board")
    tk_iso_capa_done = fields.Integer(string="Actions Effective", compute="_compute_tk_iso_board")
    tk_iso_capa_total = fields.Integer(string="Actions Not Cancelled", compute="_compute_tk_iso_board")
    tk_iso_action_overdue = fields.Boolean(string="Action Overdue", compute="_compute_tk_iso_board",
                                           search="_search_tk_iso_action_overdue")
    tk_iso_header_html = fields.Html(string="Where It Stands", compute="_compute_tk_iso_header_html",
                                     sanitize=False)

    @api.depends("state", "detected_on", "capa_ids.state", "capa_ids.due_date", "capa_ids.effectiveness_check_on",
                 "containment", "containment_verified", "owner_id", "rca_id.state", "no_rca_reason",
                 "disposition_ids.state")
    def _compute_tk_iso_board(self):
        today = fields.Date.context_today(self)
        for nc in self:
            capas = nc.capa_ids.filtered(lambda capa: capa.state != "cancelled")
            nc.tk_iso_capa_total = len(capas)
            nc.tk_iso_capa_done = len(capas.filtered(lambda capa: capa.state == "effective"))
            nc.tk_iso_age_days = (today - nc.detected_on).days if nc.detected_on and nc.state not in CLOSED_STATES \
                else 0
            nc.tk_iso_action_overdue = any(capa.state in ("planned", "in_progress") and capa.due_date
                                           and capa.due_date < today for capa in capas)
            nc.tk_iso_next_step = nc._tk_iso_next_checks()[0] if nc.id else False

    @api.model
    def _tk_iso_expand_states(self, states, domain):
        return [state for state in ROAD[:-1]] + [state for state in states if state not in ROAD[:-1]]

    @api.model
    def _search_tk_iso_action_overdue(self, operator, value):
        if operator not in ("=", "!=") or not isinstance(value, bool):
            return NotImplemented
        today = fields.Date.context_today(self)
        overdue = self.env["tk.iso.capa"]._search([("state", "in", ("planned", "in_progress")),
                                                   ("due_date", "<", today)])
        positive = (operator == "=") == value
        return [("capa_ids", "in" if positive else "not in", overdue)]

    # ------------------------------------------------------------------
    # The next step and what it waits for
    # ------------------------------------------------------------------
    def _tk_iso_next_checks(self):
        """(what to do next, [(done, text)]): the checks of the next forward step, the same as its guard."""
        self.ensure_one()
        capas = self.capa_ids.filtered(lambda capa: capa.state != "cancelled")
        checks = []
        if self.state == "draft":
            title = _("Contain it")
            checks = [(bool((self.containment or "").strip()), _("Containment recorded: what was done at once")),
                      (bool(self.owner_id), _("Someone is responsible"))]
        elif self.state == "contained":
            title = _("Start the investigation")
            checks = [(self.containment_verified, _("Containment verified as working"))]
        elif self.state == "investigating":
            title = _("Plan the actions")
            if self.rca_required:
                checks.append((bool(self.rca_id) and self.rca_id.state == "concluded",
                               _("Root cause analysis concluded (%(severity)s or repeat)",
                                 severity=dict(SEVERITIES)[self.severity].lower())))
            else:
                checks.append((bool(self.rca_id) or bool((self.no_rca_reason or "").strip()),
                               _("Root cause analysis linked, or why none is needed")))
            checks.append((bool(capas), _("At least one correction or corrective action")))
        elif self.state == "action":
            title = _("Verify the actions")
            for capa in capas:
                checks.append((capa.state not in OPEN_CAPA_STATES,
                               _("%(action)s implemented", action=capa.display_name)))
            if not capas:
                checks.append((False, _("At least one action")))
            checks.append((not self.disposition_ids.filtered(lambda line: line.state == "proposed"),
                           _("Proposed dispositions approved or cancelled")))
        elif self.state == "verifying":
            title = _("Close the nonconformity")
            for capa in capas:
                if capa.state == "effective":
                    text = _("%(action)s effective", action=capa.display_name)
                elif capa.effectiveness_check_on:
                    text = _("%(action)s: effectiveness check due %(date)s", action=capa.display_name,
                             date=self._tk_iso_date(capa.effectiveness_check_on))
                else:
                    text = _("%(action)s: effectiveness not checked yet", action=capa.display_name)
                checks.append((capa.state == "effective", text))
            checks.append((not self.disposition_ids.filtered(lambda line: line.state not in ("executed", "cancelled")),
                           _("Every disposition carried out")))
            checks.append((self._iso_costs_settled(), _("Costs recorded, or none to record")))
        elif self.state == "closed":
            title = _("Closed")
        else:
            title = _("Cancelled")
        return title, checks

    def _tk_iso_date(self, value):
        return format_date(self.env, value, date_format="MMM d") if value else ""

    def _tk_iso_step_dates(self):
        """When the record last entered each status, from the audit trail (raised = detected on)."""
        self.ensure_one()
        dates = {"draft": self.detected_on}
        entries = self.env["tk.iso.audit.log"].sudo().search(
            [("res_model", "=", self._name), ("res_id", "=", self.id), ("event", "=", "transition")], order="at, id")
        for entry in entries:
            try:
                target = json.loads(entry.payload).get("to")
            except ValueError:
                continue
            if target:
                dates[target] = fields.Datetime.context_timestamp(self, entry.at).date()
        return dates

    @api.depends_context("uid", "lang")
    @api.depends("state", "severity", "qty_affected", "uom_id", "capa_ids.state", "repeat_ids", "recurrence_of_id",
                 "containment", "containment_verified", "owner_id", "rca_id.state", "no_rca_reason",
                 "disposition_ids.state", "source")
    def _compute_tk_iso_header_html(self):
        sees_costs = any(self.env.user.has_group(group) for group in COST_GROUPS)
        sources = dict(self._fields["source"]._description_selection(self.env))
        for nc in self:
            if not nc.id:
                nc.tk_iso_header_html = False
                continue
            nc.tk_iso_header_html = nc._tk_iso_render_header(sees_costs, sources)

    def _tk_iso_render_header(self, sees_costs, sources):
        severity_tone = {"minor": "o_tki_info", "major": "o_tki_warn", "critical": "o_tki_bad"}[self.severity]

        def figure(label, value, note="", extra=Markup("")):
            return Markup('<div class="o_tki_card o_tki_kpi"><span class="o_tki_lbl">%s</span>'
                          '<span class="o_tki_v">%s</span>%s<span class="o_tki_s">%s</span></div>') % (
                label, value, extra, note)

        unit = self.uom_id.name or ""
        qty = ("%g" % self.qty_affected) if self.qty_affected else "-"
        figures = [figure(_("Severity"), Markup('<span class="o_tki_chip %s">%s</span>') % (
            severity_tone, dict(SEVERITIES)[self.severity]), sources.get(self.source, "")),
            figure(_("Affected"), Markup("%s <small>%s</small>") % (qty, unit), self.item_ref or "")]
        total, done = self.tk_iso_capa_total, self.tk_iso_capa_done
        bar = Markup('<span class="o_tki_bar"><i class="o_tki_ok" style="width: %s%%"></i></span>') % (
            round(100 * done / total) if total else 0)
        figures.append(figure(_("Actions"), Markup("%s / %s <small>%s</small>") % (done, total, _("effective")),
                              "", bar))
        if sees_costs:
            figures.append(figure(_("Cost"), format_amount(self.env, self.cost_total, self.cost_currency_id), ""))
        repeat_note = self.recurrence_of_id.display_name if self.recurrence_of_id else ""
        figures.append(figure(_("Repeats"), str(len(self.repeat_ids) + (1 if self.recurrence_of_id else 0)),
                              _("repeat of %(nc)s", nc=repeat_note) if repeat_note else ""))

        title, checks = self._tk_iso_next_checks()
        if checks:
            items = Markup("").join(Markup('<li class="%s">%s</li>') % ("o_tki_yes" if ok else "o_tki_no", text)
                                    for ok, text in checks)
            waiting = sum(1 for ok, _text in checks if not ok)
            note = _("Ready: press the button above.") if not waiting else \
                _("%(count)s still to do before the button works.", count=waiting)
            step = Markup('<div class="o_tki_next"><span class="o_tki_lbl">%s</span><strong>%s</strong>'
                          '<ul class="o_tki_checks">%s</ul><span class="o_tki_mut small">%s</span></div>') % (
                _("Next step"), title, items, note)
        else:
            step = Markup('<div class="o_tki_next"><span class="o_tki_lbl">%s</span><strong>%s</strong></div>') % (
                _("Status"), title)

        dates = self._tk_iso_step_dates()
        states = dict(self._fields["state"]._description_selection(self.env))
        reached = ROAD.index(self.state) if self.state in ROAD else -1
        road = Markup("").join(
            Markup('<li class="%s"><span>%s</span><small>%s</small></li>') % (
                "o_tki_done" if index < reached else "o_tki_now" if index == reached else "",
                states[state], self._tk_iso_date(dates[state]) if index <= reached and dates.get(state) else "")
            for index, state in enumerate(ROAD))
        return Markup('<div class="o_tk_iso_ui o_tk_iso_nc_header">'
                      '<ol class="o_tki_road" aria-label="%s">%s</ol>'
                      '<div class="o_tk_iso_nc_header_row"><div class="o_tki_kpis">%s</div>%s</div></div>') % (
            _("Steps"), road, Markup("").join(figures), step)

    # ------------------------------------------------------------------
    # The board's tiles of the day: each one is a search filter of the same name
    # ------------------------------------------------------------------
    @api.model
    def get_tk_iso_board(self):
        base = [("state", "not in", CLOSED_STATES)]
        tiles = [  # dict(...): a bare tuple after _() would be extracted as text by Odoo's extractor
            dict(name="filter_critical", label=_("Major and critical open"), tone="warn",
                 domain=[("severity", "in", ("major", "critical"))]),
            dict(name="filter_not_contained", label=_("Containment not verified"), tone="bad",
                 domain=[("state", "in", ("draft", "contained")), ("containment_verified", "=", False)]),
            dict(name="filter_verifying", label=_("Waiting for verification"), tone="",
                 domain=[("state", "=", "verifying")]),
            dict(name="filter_repeat", label=_("Repeats"), tone="warn",
                 domain=[("recurrence_of_id", "!=", False)]),
            dict(name="filter_action_overdue", label=_("Actions overdue"), tone="bad",
                 domain=[("tk_iso_action_overdue", "=", True)]),
        ]
        result = []
        for tile in tiles:
            name, label, domain, tone = tile["name"], tile["label"], tile["domain"], tile["tone"]
            count = self.search_count(base + domain)
            result.append({"key": name, "filter": name, "label": label, "count": count,
                           "tone": tone if count else "ok"})
        return {"tiles": result}

