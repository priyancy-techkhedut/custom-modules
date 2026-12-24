# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError

OPEN_VERSION_STATES = ("draft", "review", "approval", "approved")


class TkIsoDocument(models.Model):
    """A controlled document: number, owner, audience, and its versions. The effective version is the one in force."""
    _name = "tk.iso.document"
    _description = "Controlled Document"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin", "tk.iso.clause.mixin",
                "tk.iso.review.mixin"]
    _order = "code"
    _check_company_auto = True
    _rec_names_search = ("code", "title")

    _iso_audited_fields = ("title", "type_id", "process_id", "owner_id", "audience_user_ids", "audience_group_ids",
                           "issuer", "edition_ref")

    code = fields.Char(string="Number", readonly=True, copy=False, index=True)
    title = fields.Char(string="Title", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    type_id = fields.Many2one("tk.iso.document.type", string="Type", required=True, check_company=True, tracking=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True, tracking=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    external = fields.Boolean(related="type_id.external", store=True)
    issuer = fields.Char(string="Issued By", help="For external documents: standards body, customer, authority.")
    edition_ref = fields.Char(string="Edition", help="For external documents: the edition or date you hold.")
    external_url = fields.Char(string="Source Link")
    version_ids = fields.One2many("tk.iso.document.version", "document_id", string="Versions")
    current_version_id = fields.Many2one("tk.iso.document.version", string="Latest Version",
                                         compute="_compute_versions", store=True)
    effective_version_id = fields.Many2one("tk.iso.document.version", string="Effective Version",
                                           compute="_compute_versions", store=True)
    effective_on = fields.Date(related="effective_version_id.effective_on", string="Effective Since")
    revision_label = fields.Char(string="Revision", compute="_compute_versions", store=True)
    state = fields.Selection([
        ("draft", "Not yet effective"),
        ("effective", "Effective"),
        ("obsolete", "Obsolete"),
    ], string="Status", compute="_compute_versions", store=True, index=True)
    audience_user_ids = fields.Many2many("res.users", "tk_iso_document_audience_user_rel", "document_id", "user_id",
                                         string="Readers", domain="[('share', '=', False)]")
    audience_group_ids = fields.Many2many("res.groups", "tk_iso_document_audience_group_rel", "document_id",
                                          "group_id", string="Reader Groups")
    distribution_ids = fields.One2many("tk.iso.document.distribution", "document_id", string="Controlled Copies")
    change_request_ids = fields.Many2many("tk.iso.change.request", "tk_iso_change_document_rel", "document_id",
                                          "change_id", string="Change Requests", check_company=True)
    retention_years = fields.Integer(related="type_id.retention_years")
    ack_rate = fields.Integer(string="Read (%)", compute="_compute_ack_rate")
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        documents = super().create(vals_list)
        for document in documents:
            if not document.code:
                document.code = document.type_id._next_code(document.process_id)
        return documents

    def write(self, vals):
        result = super().write(vals)
        if {"audience_user_ids", "audience_group_ids"} & set(vals):
            # readers added after the version became effective must read it too (existing readers keep theirs)
            for document in self.filtered(lambda doc: doc.effective_version_id.type_id.training_required):
                document.effective_version_id._iso_create_acks()
        return result

    @api.depends("code", "title", "revision_label")
    def _compute_display_name(self):
        for document in self:
            label = f"{document.code} {document.title}" if document.code else document.title
            document.display_name = f"{label} ({document.revision_label})" if document.revision_label else label

    @api.depends("version_ids.state", "version_ids.revision")
    def _compute_versions(self):
        for document in self:
            versions = document.version_ids.sorted("revision")
            effective = versions.filtered(lambda version: version.state == "effective")[-1:]
            latest = versions[-1:]
            document.current_version_id = latest
            document.effective_version_id = effective
            document.revision_label = _("Rev. %(revision)s", revision=effective.revision) if effective else False
            if effective:
                document.state = "effective"
            elif latest and latest.state == "obsolete":
                document.state = "obsolete"
            else:
                document.state = "draft"

    @api.depends("effective_version_id.ack_ids.state")
    def _compute_ack_rate(self):
        for document in self:
            acks = document.effective_version_id.ack_ids
            document.ack_rate = round(100 * len(acks.filtered(lambda ack: ack.state == "done")) / len(acks)) if acks else 0

    def _audience_users(self):
        """Internal users who must read the document: the readers plus the members of the reader groups."""
        self.ensure_one()
        users = (self.audience_user_ids | self.audience_group_ids.sudo().users).sudo()
        company = self.sudo().company_id
        return users.filtered(lambda user: user.active and not user.share and company in user.company_ids).sudo(False)

    def action_new_version(self):
        """Start the next revision, copying the content of the latest one."""
        self.ensure_one()
        if self.version_ids.filtered(lambda version: version.state in ("draft", "review", "approval")):
            raise UserError(_("%(document)s already has a version in progress.", document=self.display_name))
        latest = self.current_version_id
        version = self.env["tk.iso.document.version"].create({
            "document_id": self.id,
            "revision": (latest.revision or 0) + 1,
            "body": latest.body if latest else False,
            "file": latest.file if latest and latest.file else False,
            "file_name": latest.file_name if latest else False,
        })
        return {"type": "ir.actions.act_window", "res_model": version._name, "res_id": version.id, "view_mode": "form"}

    def action_open_versions(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Versions of %(document)s", document=self.code),
            "res_model": "tk.iso.document.version",
            "view_mode": "list,form",
            "domain": [("document_id", "=", self.id)],
            "context": {"default_document_id": self.id},
        }

    def action_open_effective(self):
        self.ensure_one()
        if not self.effective_version_id:
            raise UserError(_("%(document)s has no effective version yet.", document=self.display_name))
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.document.version",
                "res_id": self.effective_version_id.id, "view_mode": "form"}

    def action_print_history(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_document_history").report_action(self)


class TkIsoDocumentDistribution(models.Model):
    """A controlled (paper or numbered) copy: who holds which revision, and when it came back."""
    _name = "tk.iso.document.distribution"
    _description = "Controlled Copy"
    _inherit = ["tk.iso.audited.mixin"]
    _order = "document_id, copy_no"

    _iso_audited_fields = ("holder", "location", "version_id", "issued_on", "retrieved_on")

    document_id = fields.Many2one("tk.iso.document", string="Document", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="document_id.company_id", store=True, index=True)
    copy_no = fields.Integer(string="Copy No.", required=True, default=1)
    holder = fields.Char(string="Held By", required=True)
    location = fields.Char(string="Location")
    version_id = fields.Many2one("tk.iso.document.version", string="Version Issued",
                                 domain="[('document_id', '=', document_id)]")
    issued_on = fields.Date(string="Issued On", default=fields.Date.context_today)
    retrieved_on = fields.Date(string="Retrieved On")
    outdated = fields.Boolean(string="To Retrieve", compute="_compute_outdated",
                              help="A newer version is effective and this copy was not retrieved yet.")

    _sql_constraints = [
        ("document_copy_uniq", "unique(document_id, copy_no)", "Copy numbers are unique per document."),
    ]

    @api.depends("version_id", "document_id.effective_version_id", "retrieved_on")
    def _compute_outdated(self):
        for copy in self:
            effective = copy.document_id.effective_version_id
            copy.outdated = bool(copy.version_id and effective and copy.version_id != effective and not copy.retrieved_on)
