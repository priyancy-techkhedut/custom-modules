# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import drop_view_if_exists

LEVELS = [("1", "Basic"), ("2", "Competent"), ("3", "Expert")]
EXPIRY_NOTICES = (60, 30, 7)


class TkIsoRole(models.Model):
    """A role or job in the management system and the people who hold it (clause 7.2).
    People are resources, so workers without a user account count; the hr bridge links jobs and employees."""
    _name = "tk.iso.role"
    _description = "ISO Role"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "name"
    _check_company_auto = True

    _iso_audited_fields = ("name", "process_ids", "resource_ids")

    name = fields.Char(string="Role", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    description = fields.Text(string="Responsibilities")
    process_ids = fields.Many2many("tk.iso.process", string="Processes", check_company=True)
    resource_ids = fields.Many2many("resource.resource", "tk_iso_role_resource_rel", "role_id", "resource_id",
                                    string="People", check_company=True)
    requirement_ids = fields.One2many("tk.iso.competence.requirement", "role_id", string="Required Competence")
    gap_count = fields.Integer(string="Gaps", compute="_compute_gap_count")
    active = fields.Boolean(default=True)

    @api.depends("resource_ids", "requirement_ids.level", "requirement_ids.competence_id")
    def _compute_gap_count(self):
        self.env.flush_all()
        counts = dict(self.env["tk.iso.competence.matrix"]._read_group(
            [("role_id", "in", self.ids), ("status", "in", ("missing", "expired", "below"))], ["role_id"], ["__count"]))
        for role in self:
            role.gap_count = counts.get(role, 0)

    def action_open_matrix(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Competence: %(role)s", role=self.name),
            "res_model": "tk.iso.competence.matrix",
            "view_mode": "list,pivot",
            "domain": [("role_id", "=", self.id)],
        }


class TkIsoCompetence(models.Model):
    """A skill, qualification, certificate or training the organisation relies on."""
    _name = "tk.iso.competence"
    _description = "Competence"
    _order = "name"
    _check_company_auto = True

    name = fields.Char(string="Competence", required=True, translate=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([
        ("skill", "Skill"),
        ("qualification", "Qualification"),
        ("certificate", "Certificate or licence"),
        ("training", "Training"),
        ("auditor", "Auditor qualification"),
    ], string="Kind", required=True, default="skill")
    description = fields.Text(string="Description")
    validity_months = fields.Integer(string="Valid For (Months)", help="Empty: does not expire.")
    active = fields.Boolean(default=True)


class TkIsoCompetenceRequirement(models.Model):
    _name = "tk.iso.competence.requirement"
    _description = "Required Competence"
    _inherit = ["tk.iso.parent.access.mixin"]
    _order = "role_id, competence_id"
    _iso_parent_access = ("role_id",)

    role_id = fields.Many2one("tk.iso.role", string="Role", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="role_id.company_id", store=True, index=True)
    competence_id = fields.Many2one("tk.iso.competence", string="Competence", required=True, ondelete="restrict")
    level = fields.Selection(LEVELS, string="Level Needed", required=True, default="2")
    mandatory = fields.Boolean(string="Mandatory", default=True)

    _sql_constraints = [
        ("role_competence_uniq", "unique(role_id, competence_id)", "A competence is required once per role."),
    ]


class TkIsoQualification(models.Model):
    """Evidence that a person holds a competence at a level, until an expiry date."""
    _name = "tk.iso.qualification"
    _description = "Qualification"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin"]
    _order = "expires_on, id desc"
    _check_company_auto = True

    _iso_audited_fields = ("resource_id", "competence_id", "level", "obtained_on", "expires_on", "assessed_by_id",
                           "evidence_ids")

    resource_id = fields.Many2one("resource.resource", string="Person", required=True, index=True,
                                  check_company=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    competence_id = fields.Many2one("tk.iso.competence", string="Competence", required=True, check_company=True)
    level = fields.Selection(LEVELS, string="Level", required=True, default="2")
    obtained_on = fields.Date(string="Obtained On", required=True, default=fields.Date.context_today)
    expires_on = fields.Date(string="Expires On", tracking=True)
    assessed_by_id = fields.Many2one("res.users", string="Assessed By", domain="[('share', '=', False)]")
    evidence_ids = fields.Many2many("ir.attachment", string="Evidence")
    training_session_id = fields.Many2one("tk.iso.training.session", string="From Training", ondelete="set null")
    note = fields.Text(string="Notes")
    status = fields.Selection([
        ("valid", "Valid"),
        ("expiring", "Expiring"),
        ("expired", "Expired"),
    ], string="Status", compute="_compute_status", search="_search_status")
    notified_days = fields.Integer(readonly=True, copy=False,
                                   help="Smallest expiry notice already sent (60, 30 or 7 days).")
    active = fields.Boolean(default=True)

    @api.depends("resource_id", "competence_id")
    def _compute_display_name(self):
        for qualification in self:
            qualification.display_name = f"{qualification.competence_id.name} · {qualification.resource_id.name}"

    @api.onchange("competence_id", "obtained_on")
    def _onchange_expiry(self):
        if self.competence_id.validity_months and self.obtained_on:
            self.expires_on = self.obtained_on + relativedelta(months=self.competence_id.validity_months)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "expires_on" not in vals and vals.get("competence_id"):
                competence = self.env["tk.iso.competence"].browse(vals["competence_id"])
                obtained = fields.Date.to_date(vals.get("obtained_on")) or fields.Date.context_today(self)
                if competence.validity_months:
                    vals["expires_on"] = obtained + relativedelta(months=competence.validity_months)
        return super().create(vals_list)

    @api.constrains("obtained_on", "expires_on")
    def _check_dates(self):
        for qualification in self:
            if qualification.expires_on and qualification.expires_on < qualification.obtained_on:
                raise ValidationError(_("A qualification cannot expire before it was obtained."))

    @api.depends("expires_on")
    def _compute_status(self):
        today = fields.Date.context_today(self)
        for qualification in self:
            if qualification.expires_on and qualification.expires_on < today:
                qualification.status = "expired"
            elif qualification.expires_on and qualification.expires_on <= today + timedelta(days=EXPIRY_NOTICES[0]):
                qualification.status = "expiring"
            else:
                qualification.status = "valid"

    def _search_status(self, operator, value):
        if operator != "=":
            return NotImplemented
        today = fields.Date.context_today(self)
        notice = today + timedelta(days=EXPIRY_NOTICES[0])
        if value == "expired":
            return [("expires_on", "<", today)]
        if value == "expiring":
            return [("expires_on", ">=", today), ("expires_on", "<=", notice)]
        return ["|", ("expires_on", "=", False), ("expires_on", ">", notice)]

    @api.model
    def _cron_expiry_notices(self):
        """Daily: activities 60, 30 and 7 days before a qualification expires, each notice once."""
        today = fields.Date.today()
        expiring = self.sudo().search([("expires_on", ">=", today),
                                       ("expires_on", "<=", today + timedelta(days=EXPIRY_NOTICES[0]))])
        for qualification in expiring:
            days_left = (qualification.expires_on - today).days
            notice = min(days for days in EXPIRY_NOTICES if days_left <= days)
            if qualification.notified_days and qualification.notified_days <= notice:
                continue
            user = qualification.resource_id.user_id or \
                (qualification.company_id._tk_iso_concern_managers()[:1]) or self.env.ref("base.user_admin")
            qualification.activity_schedule(
                "tk_iso_compliance.mail_activity_type_tk_iso_qualification", user_id=user.id,
                date_deadline=qualification.expires_on,
                summary=_("%(qualification)s expires in %(days)s days", qualification=qualification.display_name,
                          days=days_left))
            qualification.notified_days = notice


class TkIsoCompetenceMatrix(models.Model):
    """Read-only view: every person of every role against each required competence (clause 7.2)."""
    _name = "tk.iso.competence.matrix"
    _description = "Competence Matrix"
    _auto = False
    _order = "role_id, resource_id, competence_id"

    role_id = fields.Many2one("tk.iso.role", string="Role", readonly=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True)
    resource_id = fields.Many2one("resource.resource", string="Person", readonly=True)
    competence_id = fields.Many2one("tk.iso.competence", string="Competence", readonly=True)
    required_level = fields.Selection(LEVELS, string="Needed", readonly=True)
    mandatory = fields.Boolean(string="Mandatory", readonly=True)
    qualification_id = fields.Many2one("tk.iso.qualification", string="Qualification", readonly=True)
    held_level = fields.Selection(LEVELS, string="Held", readonly=True)
    expires_on = fields.Date(string="Expires On", readonly=True)
    status = fields.Selection([
        ("ok", "Met"),
        ("expiring", "Expiring"),
        ("below", "Below level"),
        ("expired", "Expired"),
        ("missing", "Missing"),
    ], string="Status", readonly=True)

    def init(self):
        drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(f"""
            CREATE VIEW {self._table} AS
            SELECT (row_number() OVER (ORDER BY r.id, rr.resource_id, req.competence_id))::integer AS id,
                   r.id AS role_id, r.company_id, rr.resource_id, req.competence_id,
                   req.level AS required_level, req.mandatory,
                   q.id AS qualification_id, q.level AS held_level, q.expires_on,
                   CASE WHEN q.id IS NULL THEN 'missing'
                        WHEN q.expires_on IS NOT NULL AND q.expires_on < CURRENT_DATE THEN 'expired'
                        WHEN q.level::integer < req.level::integer THEN 'below'
                        WHEN q.expires_on IS NOT NULL AND q.expires_on <= CURRENT_DATE + {EXPIRY_NOTICES[0]} THEN 'expiring'
                        ELSE 'ok' END AS status
              FROM tk_iso_role r
              JOIN tk_iso_role_resource_rel rr ON rr.role_id = r.id
              JOIN tk_iso_competence_requirement req ON req.role_id = r.id
              LEFT JOIN LATERAL (
                    SELECT q.id, q.level, q.expires_on FROM tk_iso_qualification q
                     WHERE q.resource_id = rr.resource_id AND q.competence_id = req.competence_id AND q.active
                     ORDER BY q.expires_on DESC NULLS FIRST, q.level DESC LIMIT 1) q ON TRUE
             WHERE r.active
        """)


class TkIsoAuditorQualification(models.Model):
    """Who may audit what: standards, lead auditor or not, until when (used by audits in Phase 4)."""
    _name = "tk.iso.auditor.qualification"
    _description = "Auditor Qualification"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "valid_until desc, id desc"
    _check_company_auto = True

    _iso_audited_fields = ("user_id", "standard_ids", "lead", "valid_until", "evidence_ids")

    user_id = fields.Many2one("res.users", string="Auditor", required=True, domain="[('share', '=', False)]",
                              tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    standard_ids = fields.Many2many("tk.iso.standard", string="Standards")
    lead = fields.Boolean(string="Lead Auditor", tracking=True)
    valid_until = fields.Date(string="Valid Until", tracking=True)
    evidence_ids = fields.Many2many("ir.attachment", "tk_iso_auditor_qualification_attachment_rel",
                                    "qualification_id", "attachment_id", string="Evidence")
    note = fields.Text(string="Training and Experience")
    is_valid = fields.Boolean(string="Valid", compute="_compute_is_valid")

    @api.depends("user_id")
    def _compute_display_name(self):
        for qualification in self:
            qualification.display_name = qualification.user_id.name

    @api.depends("valid_until")
    def _compute_is_valid(self):
        today = fields.Date.context_today(self)
        for qualification in self:
            qualification.is_valid = not qualification.valid_until or qualification.valid_until >= today
