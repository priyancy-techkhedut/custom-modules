# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta
import json

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

NC_SOURCES = [
    ("audit", "Audit"),
    ("complaint", "Customer complaint"),
    ("supplier", "Supplier"),
    ("process", "Process check"),
    ("product", "Product inspection"),
    ("incident", "Incident"),
    ("concern", "Concern"),
    ("calibration", "Calibration"),
    ("other", "Other"),
]
SEVERITIES = [("minor", "Minor"), ("major", "Major"), ("critical", "Critical")]
ESCALATION = {"minor": "major", "major": "critical"}
OPEN_CAPA_STATES = ("draft", "planned", "in_progress")
# states where a repeat still changes how the NCR is handled
RECURRENCE_STATES = ("draft", "contained", "investigating")
RECURRENCE_KEYS = ("process_id", "nc_type", "partner_id", "item_ref", "rca_id")


class TkIsoNonconformity(models.Model):
    """A nonconformity (8.7, 10.2): contain it, find the root cause, act, check the actions worked, close.

    The core has no product fields (F9): ``item_ref`` and ``item_description`` describe what is affected;
    the product and stock bridges add the product and lot."""
    _name = "tk.iso.nonconformity"
    _description = "Nonconformity"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.cost.mixin",
    ]
    _order = "id desc"
    _check_company_auto = True
    _rec_names_search = ("name", "title", "item_ref")

    _iso_initial_state = "draft"
    _iso_transitions = {
        "draft": ("contained", "cancelled"),
        "contained": ("investigating", "cancelled"),
        "investigating": ("action", "contained"),
        "action": ("verifying", "investigating"),
        "verifying": ("closed", "action"),
    }
    _iso_sign_on = {"closed": "closed"}
    _iso_locked_states = ("closed", "cancelled")
    _iso_reopen_state = "action"
    _iso_audited_fields = (
        "title", "description", "source", "nc_type", "severity", "process_id", "owner_id", "partner_id", "item_ref",
        "item_description", "qty_affected", "containment", "containment_verified", "rca_id", "no_rca_reason",
        "recurrence_of_id", "cost_waived",
    )
    _iso_signed_fields = ("name", "title", "severity", "containment", "rca_id", "no_rca_reason", "capa_ids",
                          "disposition_ids")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Nonconformity", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    description = fields.Text(string="What Was Found", help="Requirement, evidence and where it was found.")
    source = fields.Selection(NC_SOURCES, string="Source", required=True, default="process", tracking=True)
    nc_type = fields.Selection([
        ("product", "Product or service"),
        ("process", "Process"),
        ("system", "Management system"),
    ], string="Type", required=True, default="product", tracking=True)
    severity = fields.Selection(SEVERITIES, string="Severity", required=True, default="minor", tracking=True,
                                index=True)
    detected_on = fields.Date(string="Detected On", required=True, default=fields.Date.context_today, index=True)
    detected_by_id = fields.Many2one("res.users", string="Detected By", default=lambda self: self.env.user,
                                     domain="[('share', '=', False)]")
    owner_id = fields.Many2one("res.users", string="Responsible", domain="[('share', '=', False)]", tracking=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True, tracking=True)
    partner_id = fields.Many2one("res.partner", string="Customer or Supplier", tracking=True)
    item_ref = fields.Char(string="Item Reference", help="Part number, drawing or service reference. Repeats of the "
                                                         "same reference are flagged.")
    item_description = fields.Text(string="Item Description")
    qty_affected = fields.Float(string="Quantity Affected", digits="Product Unit")
    uom_id = fields.Many2one("uom.uom", string="Unit", default=lambda self: self.env.ref("uom.product_uom_unit",
                                                                                        raise_if_not_found=False))
    reference = fields.Reference(selection="_tk_iso_reference_models", string="Related Document",
                                 help="The order, transfer, task or other record this nonconformity is about.")
    complaint_id = fields.Many2one("tk.iso.complaint", string="Complaint", check_company=True, index="btree_not_null")
    concern_id = fields.Many2one("tk.iso.concern", string="Concern", check_company=True, index="btree_not_null")
    oot_assessment_id = fields.Many2one("tk.iso.oot.assessment", string="Out-of-Tolerance Assessment",
                                        check_company=True, index="btree_not_null")
    containment = fields.Text(string="Containment", help="What was done at once to stop the effect: hold, sort, "
                                                         "segregate, warn the customer.")
    containment_verified = fields.Boolean(string="Containment Verified", readonly=True, tracking=True)
    containment_verified_by_id = fields.Many2one("res.users", string="Verified By", readonly=True)
    containment_verified_on = fields.Datetime(string="Verified On", readonly=True)
    rca_required = fields.Boolean(string="Root Cause Analysis Needed", compute="_compute_rca_required")
    rca_id = fields.Many2one("tk.iso.rca", string="Root Cause Analysis", check_company=True, index="btree_not_null")
    root_cause = fields.Text(related="rca_id.conclusion", string="Root Cause")
    no_rca_reason = fields.Text(string="Why No Root Cause Analysis",
                                help="Minor, isolated cases may be corrected without a root cause analysis: say why.")
    capa_ids = fields.One2many("tk.iso.capa", "nc_id", string="Actions")
    capa_count = fields.Integer(compute="_compute_counts", string="Action Count")
    disposition_ids = fields.One2many("tk.iso.nc.disposition", "nc_id", string="Dispositions")
    scar_ids = fields.One2many("tk.iso.scar", "nc_id", string="Supplier Corrective Actions")
    scar_count = fields.Integer(compute="_compute_counts", string="SCAR Count")
    recurrence_of_id = fields.Many2one("tk.iso.nonconformity", string="Repeat Of", readonly=True,
                                       index="btree_not_null", check_company=True)
    repeat_ids = fields.One2many("tk.iso.nonconformity", "recurrence_of_id", string="Repeats")
    repeat_count = fields.Integer(compute="_compute_counts", string="Repeat Count")
    severity_escalated = fields.Boolean(string="Severity Raised for a Repeat", readonly=True, copy=False)
    state = fields.Selection([
        ("draft", "Raised"),
        ("contained", "Contained"),
        ("investigating", "Investigating"),
        ("action", "Action"),
        ("verifying", "Verifying"),
        ("closed", "Closed"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.model
    def _tk_iso_reference_models(self):
        """Records a nonconformity may point at; the bridges add orders, transfers and manufacturing orders."""
        return [("res.partner", _("Contact")), ("project.task", _("Task")), ("tk.iso.equipment", _("Equipment")),
                ("tk.iso.document", _("Document")), ("tk.iso.process", _("Process")), ("tk.iso.audit", _("Audit"))]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.nonconformity") or "/"
            if vals.get("item_ref"):
                vals["item_ref"] = vals["item_ref"].strip()
        records = super().create(vals_list)
        records._tk_iso_check_recurrence()
        return records

    def write(self, vals):
        if vals.get("item_ref"):
            vals = {**vals, "item_ref": vals["item_ref"].strip()}
        result = super().write(vals)
        if set(vals) & set(RECURRENCE_KEYS):
            self._tk_iso_check_recurrence()
        return result

    @api.depends("name", "title")
    def _compute_display_name(self):
        for nc in self:
            nc.display_name = f"{nc.name} {nc.title}" if nc.title else nc.name

    @api.depends("severity", "recurrence_of_id")
    def _compute_rca_required(self):
        for nc in self:
            nc.rca_required = nc.severity != "minor" or bool(nc.recurrence_of_id)

    @api.depends("capa_ids", "scar_ids", "repeat_ids", "recurrence_of_id")
    def _compute_counts(self):
        for nc in self:
            nc.capa_count = len(nc.capa_ids)
            nc.scar_count = len(nc.scar_ids)
            nc.repeat_count = len(nc._tk_iso_repeat_family() - nc) if nc.id else 0

    def _tk_iso_repeat_family(self):
        """Every NCR of the same recurrence chain: a repeat links to the latest earlier one, so A <- B <- C."""
        self.ensure_one()
        root = self
        while root.recurrence_of_id:        # always an earlier id, so the walk ends
            root = root.recurrence_of_id
        family = todo = root
        while todo:
            todo = todo.repeat_ids - family
            family |= todo
        return family

    # ------------------------------------------------------------------
    # Recurrence (P1): the same item, process, partner or cause again within the window
    # ------------------------------------------------------------------
    def _tk_iso_recurrence_domain(self):
        self.ensure_one()
        window = self.company_id.tk_iso_recurrence_days or 180
        keys = []
        if self.item_ref:
            keys.append([("item_ref", "=ilike", self.item_ref.strip())])
        if self.process_id:
            keys.append(["&", ("process_id", "=", self.process_id.id), ("nc_type", "=", self.nc_type)])
        if self.partner_id:
            keys.append([("partner_id", "child_of", self.partner_id.commercial_partner_id.id)])
        category = self.rca_id.root_cause_category
        if category and self.process_id:
            keys.append(["&", ("rca_id.root_cause_category", "=", category), ("process_id", "=", self.process_id.id)])
        if not keys:
            return None
        either = ["|"] * (len(keys) - 1) + [term for key in keys for term in key]
        return [("company_id", "=", self.company_id.id), ("id", "<", self.id), ("state", "!=", "cancelled"),
                ("detected_on", ">=", self.detected_on - timedelta(days=window))] + either

    def _tk_iso_check_recurrence(self):
        """Link a new NCR to the latest earlier one it repeats and raise its severity one level, once."""
        for nc in self.filtered(lambda nc: nc.state in RECURRENCE_STATES and not nc.recurrence_of_id):
            domain = nc._tk_iso_recurrence_domain()
            earlier = domain and self.sudo().search(domain, order="detected_on desc, id desc", limit=1)
            if not earlier:
                continue
            vals = {"recurrence_of_id": earlier.id}
            if not nc.severity_escalated and nc.severity in ESCALATION:
                vals.update(severity=ESCALATION[nc.severity], severity_escalated=True)
            old_severity = nc.severity
            # raised by a reader who cannot edit, or by a system write: the check itself is not the user's edit
            nc.sudo().write(vals)
            self.env["tk.iso.audit.log"]._append(nc, "recurrence", {
                "repeat_of": earlier.id, "severity": [old_severity, nc.severity]})
            nc.sudo().message_post(body=_("Repeat of %(earlier)s. Severity: %(old)s → %(new)s.",
                                          earlier=earlier.display_name, old=old_severity, new=nc.severity),
                                   subtype_xmlid="mail.mt_note")

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_guard_contained(self):
        if not (self.containment or "").strip():
            raise ValidationError(_("Record the containment: what was done at once to stop the effect."))
        if not self.owner_id:
            raise ValidationError(_("Choose who is responsible for %(nc)s.", nc=self.display_name))

    def _iso_guard_investigating(self):
        if not self.containment_verified:
            raise ValidationError(_("Verify that the containment works before investigating."))

    def _iso_guard_action(self):
        if self.rca_required:
            if not self.rca_id or self.rca_id.state != "concluded":
                raise ValidationError(_("%(severity)s and repeat nonconformities need a concluded root cause analysis.",
                                        severity=dict(SEVERITIES)[self.severity]))
        elif not self.rca_id and not (self.no_rca_reason or "").strip():
            raise ValidationError(_("Link a root cause analysis, or say why none is needed."))
        if not self.capa_ids.filtered(lambda capa: capa.state != "cancelled"):
            raise ValidationError(_("Plan at least one correction or corrective action."))

    def _iso_guard_verifying(self):
        open_capas = self.capa_ids.filtered(lambda capa: capa.state in OPEN_CAPA_STATES)
        if open_capas:
            raise ValidationError(_("These actions are not implemented yet: %(capas)s.",
                                    capas=", ".join(open_capas.mapped("display_name"))))
        undecided = self.disposition_ids.filtered(lambda line: line.state == "proposed")
        if undecided:
            raise ValidationError(_("Approve or cancel the proposed dispositions first."))

    def _iso_guard_closed(self):
        not_effective = self.capa_ids.filtered(lambda capa: capa.state not in ("effective", "cancelled"))
        if not_effective:
            raise ValidationError(_("These actions are not verified effective: %(capas)s.",
                                    capas=", ".join(not_effective.mapped("display_name"))))
        not_done = self.disposition_ids.filtered(lambda line: line.state not in ("executed", "cancelled"))
        if not_done:
            raise ValidationError(_("Carry out every disposition before closing."))
        if not self._iso_costs_settled():
            raise ValidationError(_("Record the cost of this nonconformity, or tick \"No Costs to Record\"."))

    def action_contain(self):
        return self._iso_action_move("contained")

    def action_verify_containment(self):
        for nc in self:
            if nc.state not in ("contained", "investigating"):
                raise UserError(_("Containment is verified once it is in place."))
            nc.write({"containment_verified": True, "containment_verified_by_id": self.env.uid,
                      "containment_verified_on": fields.Datetime.now()})
        return True

    def action_investigate(self):
        return self._iso_action_move("investigating")

    def action_plan(self):
        return self._iso_action_move("action")

    def action_verify(self):
        return self._iso_action_move("verifying")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_back(self):
        """One step back: verifying → action, action → investigating, investigating → contained."""
        self.ensure_one()
        previous = {"verifying": "action", "action": "investigating", "investigating": "contained"}.get(self.state)
        if not previous:
            raise UserError(_("%(nc)s cannot go back from here.", nc=self.display_name))
        return self._iso_action_move(previous)

    def action_check_recurrence(self):
        self._tk_iso_check_recurrence()
        return True

    def action_open_rca(self):
        """Open the root cause analysis, starting one when there is none."""
        self.ensure_one()
        if not self.rca_id:
            self.rca_id = self.env["tk.iso.rca"].create({
                "company_id": self.company_id.id,
                "problem": "\n".join(part for part in (self.title, self.description) if part),
                "method": "five_whys" if self.severity == "minor" else "fishbone",
                "owner_id": (self.owner_id or self.env.user).id,
            })
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.rca", "res_id": self.rca_id.id,
                "view_mode": "form"}

    def action_new_capa(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("New Action"),
            "res_model": "tk.iso.capa",
            "view_mode": "form",
            "context": {"default_nc_id": self.id, "default_company_id": self.company_id.id,
                        "default_process_id": self.process_id.id, "default_owner_id": (self.owner_id or self.env.user).id,
                        "default_title": self.title,
                        "default_action_type": "corrective" if self.rca_required else "correction"},
        }

    def action_open_capas(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Actions: %(nc)s", nc=self.name),
            "res_model": "tk.iso.capa",
            "view_mode": "list,form",
            "domain": [("nc_id", "=", self.id)],
            "context": {"default_nc_id": self.id, "default_company_id": self.company_id.id},
        }

    def action_new_scar(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError(_("Set the supplier on %(nc)s first.", nc=self.display_name))
        scar = self.env["tk.iso.scar"].create({
            "company_id": self.company_id.id,
            "partner_id": self.partner_id.commercial_partner_id.id,
            "nc_id": self.id,
            "problem": "\n".join(part for part in (self.title, self.description, self.item_ref) if part),
            "owner_id": (self.owner_id or self.env.user).id,
        })
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.scar", "res_id": scar.id, "view_mode": "form"}

    def action_open_scars(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("SCARs: %(nc)s", nc=self.name), "res_model": "tk.iso.scar",
                "view_mode": "list,form", "domain": [("nc_id", "=", self.id)]}

    def action_open_repeats(self):
        self.ensure_one()
        chain = self._tk_iso_repeat_family()
        return {"type": "ir.actions.act_window", "name": _("Repeats of %(nc)s", nc=self.name),
                "res_model": self._name, "view_mode": "list,form", "domain": [("id", "in", chain.ids)]}

    def action_print(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_nonconformity").report_action(self)

    @api.model
    def _tk_iso_action_for(self, field_name, record):
        """List of the nonconformities raised from ``record`` (through ``field_name``)."""
        return {"type": "ir.actions.act_window", "name": _("Nonconformities"), "res_model": self._name,
                "view_mode": "list,form", "domain": [(field_name, "=", record.id)]}

    @api.model
    def _tk_iso_raise(self, source, record, vals):
        """Create an NCR from another record (complaint, concern, out-of-tolerance assessment) and open it."""
        # a record shared between companies (a lot, a product) has none: the NCR goes to the current company
        nc = self.create({"source": source, "company_id": (record.company_id or self.env.company).id, **vals})
        return nc, {"type": "ir.actions.act_window", "res_model": self._name, "res_id": nc.id, "view_mode": "form"}


class TkIsoNcDisposition(models.Model):
    """What happens to the nonconforming items (8.7.1): use as is, rework, repair, regrade, scrap, return, concession.

    Approving a disposition is a signature: it records who had the authority to decide (8.7.2 d)."""
    _name = "tk.iso.nc.disposition"
    _description = "Disposition of Nonconforming Output"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin", "tk.iso.audited.mixin", "tk.iso.signable.mixin"]
    _order = "nc_id, sequence, id"
    _iso_parent_access = ("nc_id",)

    _iso_initial_state = "proposed"
    _iso_transitions = {
        "proposed": ("approved", "cancelled"),
        "approved": ("executed", "cancelled"),
    }
    _iso_sign_on = {"approved": "approved"}
    _iso_locked_states = ("approved", "executed", "cancelled")
    # recording the execution of an approved decision does not change the decision
    _iso_lock_writable_fields = ("executed_on", "execution_note", "reverified", "execution_ref")
    _iso_audited_fields = ("item_description", "qty", "uom_id", "decision", "concession_ref", "reason",
                           "executed_on", "execution_note", "reverified")
    _iso_signed_fields = ("nc_id", "item_description", "qty", "uom_id", "decision", "concession_ref", "reason")

    nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", required=True, ondelete="cascade",
                            index=True)
    company_id = fields.Many2one(related="nc_id.company_id", store=True, index=True)
    sequence = fields.Integer(default=10)
    item_description = fields.Char(string="Items", required=True)
    qty = fields.Float(string="Quantity", digits="Product Unit", default=1.0)
    uom_id = fields.Many2one("uom.uom", string="Unit", default=lambda self: self.env.ref("uom.product_uom_unit",
                                                                                        raise_if_not_found=False))
    decision = fields.Selection([
        ("use_as_is", "Use as is"),
        ("rework", "Rework"),
        ("repair", "Repair"),
        ("regrade", "Regrade"),
        ("scrap", "Scrap"),
        ("return", "Return to supplier"),
        ("concession", "Accept under concession"),
    ], string="Decision", required=True)
    concession_ref = fields.Char(string="Concession Reference",
                                 help="The customer's or authority's written acceptance.")
    reason = fields.Text(string="Reason")
    approved_by_id = fields.Many2one("res.users", string="Approved By", compute="_compute_approved_by")
    executed_on = fields.Date(string="Carried Out On")
    execution_note = fields.Text(string="How It Was Carried Out")
    reverified = fields.Boolean(string="Conformity Verified Again",
                                help="Reworked or repaired items were checked again against the requirements (8.7.1).")
    execution_ref = fields.Reference(selection="_tk_iso_execution_models", string="Execution Document")
    state = fields.Selection([
        ("proposed", "Proposed"),
        ("approved", "Approved"),
        ("executed", "Done"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="proposed")

    @api.model
    def _tk_iso_execution_models(self):
        """The stock and manufacturing bridges add scrap orders, returns and repair orders."""
        return [("project.task", _("Task"))]

    @api.depends("nc_id.name", "decision", "item_description")
    def _compute_display_name(self):
        decisions = dict(self._fields["decision"]._description_selection(self.env))
        for line in self:
            line.display_name = f"{line.nc_id.name} · {decisions.get(line.decision, '')} · {line.item_description or ''}"

    @api.depends("state")
    def _compute_approved_by(self):
        Signature = self.env["tk.iso.signature"].sudo()
        Trail = self.env["tk.iso.audit.log"].sudo()
        for line in self:
            user = False
            if line.id:
                signature = Signature.search([
                    ("res_model", "=", line._name), ("res_id", "=", line.id),
                    ("meaning_id.code", "=", "approved"),
                ], order="id desc", limit=1)
                user = signature.user_id
                if not user:
                    # no signature required in Settings: use who moved it to Approved, from the trail
                    for entry in Trail.search([
                        ("res_model", "=", line._name), ("res_id", "=", line.id), ("event", "=", "transition"),
                    ], order="id desc"):
                        try:
                            if json.loads(entry.payload or "{}").get("to") == "approved":
                                user = entry.user_id
                                break
                        except ValueError:
                            continue
            line.approved_by_id = user or False

    @api.constrains("qty")
    def _check_qty(self):
        for line in self:
            if line.qty <= 0:
                raise ValidationError(_("The quantity of a disposition must be positive."))

    def _iso_guard_approved(self):
        if self.nc_id.is_locked:
            raise ValidationError(_("%(nc)s is closed.", nc=self.nc_id.display_name))
        if self.decision == "concession" and not (self.concession_ref or "").strip():
            raise ValidationError(_("Record the customer's or authority's concession reference."))
        if self.decision in ("use_as_is", "concession", "regrade") and not (self.reason or "").strip():
            raise ValidationError(_("Explain why the items may be used as they are."))

    def _iso_guard_executed(self):
        if not self.executed_on or not (self.execution_note or "").strip():
            raise ValidationError(_("Record when and how the disposition was carried out."))
        if self.decision in ("rework", "repair") and not self.reverified:
            raise ValidationError(_("Reworked or repaired items must be verified again before use."))

    def action_approve(self):
        return self._iso_action_move("approved")

    def action_execute(self):
        return self._iso_action_move("executed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_open(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id, "view_mode": "form",
                "target": "new", "name": _("Disposition")}
