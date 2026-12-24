# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ...tools.permits import has_permit

CAUSE_CATEGORIES = [
    ("people", "People"),
    ("machine", "Machine"),
    ("method", "Method"),
    ("material", "Material"),
    ("measurement", "Measurement"),
    ("environment", "Environment"),
]
MIN_WHYS = 3


class TkIsoRca(models.Model):
    """Root cause analysis, reusable by nonconformities, complaints and supplier corrective actions.

    5 Whys and the fishbone keep their answers as cause lines; 8D and is/is-not use their own fields.
    Root causes must be verified (backed by evidence) before the analysis is concluded."""
    _name = "tk.iso.rca"
    _description = "Root Cause Analysis"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin"]
    _order = "id desc"
    _check_company_auto = True

    _iso_initial_state = "analysing"
    _iso_transitions = {"analysing": ("concluded",)}
    _iso_locked_states = ("concluded",)
    _iso_reopen_state = "analysing"
    _iso_audited_fields = ("method", "problem", "conclusion", "root_cause_category", "owner_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    method = fields.Selection([
        ("five_whys", "5 Whys"),
        ("fishbone", "Fishbone (6M)"),
        ("eight_d", "8D"),
        ("is_is_not", "Is / Is not"),
    ], string="Method", required=True, default="five_whys", tracking=True)
    problem = fields.Text(string="Problem Statement", required=True)
    owner_id = fields.Many2one("res.users", string="Lead", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    team_ids = fields.Many2many("res.users", "tk_iso_rca_team_rel", "rca_id", "user_id", string="Team",
                                domain="[('share', '=', False)]")
    why_ids = fields.One2many("tk.iso.rca.cause", "rca_id", string="5 Whys", domain=[("kind", "=", "why")],
                              context={"default_kind": "why"})
    cause_ids = fields.One2many("tk.iso.rca.cause", "rca_id", string="Causes", domain=[("kind", "=", "cause")],
                                context={"default_kind": "cause"})
    # Is / Is not: what, where, when, how much
    what_is = fields.Text(string="What Is")
    what_is_not = fields.Text(string="What Is Not")
    where_is = fields.Text(string="Where Is")
    where_is_not = fields.Text(string="Where Is Not")
    when_is = fields.Text(string="When Is")
    when_is_not = fields.Text(string="When Is Not")
    extent_is = fields.Text(string="How Much Is")
    extent_is_not = fields.Text(string="How Much Is Not")
    distinction = fields.Text(string="What Is Different",
                              help="What distinguishes the cases with the problem from those without it.")
    # 8D: D1 team, D2 problem, D3 containment and D4 root cause live in the fields above and on the NCR
    d5_actions = fields.Text(string="D5 Permanent Corrective Actions")
    d6_validation = fields.Text(string="D6 Implementation and Validation")
    d7_prevention = fields.Text(string="D7 Prevent Recurrence", help="Systemic changes: procedures, FMEA, training.")
    d8_recognition = fields.Text(string="D8 Team Recognition")
    conclusion = fields.Text(string="Root Cause", help="The verified root cause, in one or two sentences.")
    root_cause_category = fields.Selection(CAUSE_CATEGORIES, string="Cause Category",
                                           compute="_compute_root_cause_category", store=True, readonly=False,
                                           tracking=True)
    nc_ids = fields.One2many("tk.iso.nonconformity", "rca_id", string="Nonconformities")
    complaint_ids = fields.One2many("tk.iso.complaint", "rca_id", string="Complaints")
    scar_ids = fields.One2many("tk.iso.scar", "rca_id", string="Supplier Corrective Actions")
    origin = fields.Char(string="For", compute="_compute_origin")
    state = fields.Selection([
        ("analysing", "Analysing"),
        ("concluded", "Concluded"),
    ], string="Status", required=True, readonly=True, copy=False, default="analysing", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.rca") or "/"
        return super().create(vals_list)

    @api.depends("why_ids.root_cause", "why_ids.category", "cause_ids.root_cause", "cause_ids.category")
    def _compute_root_cause_category(self):
        for rca in self:
            root = (rca.cause_ids | rca.why_ids).filtered(lambda line: line.root_cause and line.category)[:1]
            if root:
                rca.root_cause_category = root.category
            elif not rca.root_cause_category:
                rca.root_cause_category = False

    @api.depends("nc_ids", "complaint_ids", "scar_ids")
    def _compute_origin(self):
        for rca in self:
            names = rca.nc_ids.mapped("name") + rca.complaint_ids.mapped("name") + rca.scar_ids.mapped("name")
            rca.origin = ", ".join(names) or False

    def _iso_root_causes(self):
        return (self.why_ids | self.cause_ids).filtered("root_cause")

    def _iso_guard_concluded(self):
        if not (self.conclusion or "").strip():
            raise ValidationError(_("State the root cause."))
        if self.method == "five_whys" and len(self.why_ids.filtered("name")) < MIN_WHYS:
            raise ValidationError(_("Ask \"why\" at least %(count)s times.", count=MIN_WHYS))
        if self.method in ("five_whys", "fishbone"):
            roots = self._iso_root_causes()
            if not roots:
                raise ValidationError(_("Mark the root cause among the answers."))
            unverified = roots.filtered(lambda line: not line.verified)
            if unverified:
                raise ValidationError(_("Verify these root causes with evidence first: %(causes)s.",
                                        causes=", ".join(unverified.mapped("name"))))
        if self.method == "eight_d" and not ((self.d5_actions or "").strip() and (self.d7_prevention or "").strip()):
            raise ValidationError(_("An 8D needs its permanent actions (D5) and how recurrence is prevented (D7)."))
        if self.method == "is_is_not" and not (self.distinction or "").strip():
            raise ValidationError(_("Say what distinguishes the cases with the problem from those without it."))
        if not self.root_cause_category:
            raise ValidationError(_("Choose the category of the root cause (used to detect repeats)."))

    def _iso_on_enter_concluded(self):
        # a known cause may reveal that earlier nonconformities had the same one
        self.nc_ids._tk_iso_check_recurrence()

    def action_conclude(self):
        return self._iso_action_move("concluded")

    def action_print(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_rca").report_action(self)


class TkIsoRcaCause(models.Model):
    """One answer of a 5 Whys chain, or one cause on the fishbone. Locked with its analysis."""
    _name = "tk.iso.rca.cause"
    _description = "Root Cause Analysis Line"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "rca_id, sequence, id"
    _iso_parent_access = ("rca_id",)

    _iso_audited_fields = ("name", "category", "verified", "root_cause", "evidence")

    rca_id = fields.Many2one("tk.iso.rca", string="Analysis", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="rca_id.company_id", store=True, index=True)
    kind = fields.Selection([("why", "Why"), ("cause", "Cause")], string="Kind", required=True, default="cause")
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Answer", required=True)
    category = fields.Selection(CAUSE_CATEGORIES, string="Category")
    verified = fields.Boolean(string="Verified", help="Confirmed by data or a test, not only by opinion.")
    root_cause = fields.Boolean(string="Root Cause")
    evidence = fields.Text(string="Evidence")

    def _check_analysis_open(self, rcas):
        locked = rcas.filtered("is_locked")
        if locked and not has_permit("reopen", locked):
            raise UserError(_("%(rca)s is concluded. Reopen it to change its causes.", rca=locked[0].display_name))

    @api.model_create_multi
    def create(self, vals_list):
        self._check_analysis_open(self.env["tk.iso.rca"].browse(
            [vals["rca_id"] for vals in vals_list if vals.get("rca_id")]))
        return super().create(vals_list)

    def write(self, vals):
        self._check_analysis_open(self.rca_id)
        if "rca_id" in vals:
            self._check_analysis_open(self.env["tk.iso.rca"].browse(vals["rca_id"]))
        return super().write(vals)

    def unlink(self):
        self._check_analysis_open(self.rca_id)
        return super().unlink()
