# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


from ..mixins.iso_sql import create_indexes


class TkIsoProcess(models.Model):
    """A process of the management system (clause 4.4), shown as a turtle: inputs, outputs, resources,
    owner, risks and objectives. Every ISO record can be filtered by process."""
    _name = "tk.iso.process"
    _description = "Process"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin", "tk.iso.clause.mixin",
                "tk.iso.review.mixin"]
    _order = "sequence, code, name"
    _parent_store = True
    _check_company_auto = True
    _rec_names_search = ("code", "name")

    _iso_audited_fields = ("name", "code", "kind", "parent_id", "owner_id", "purpose", "resource_note")

    name = fields.Char(string="Process", required=True, tracking=True)
    code = fields.Char(string="Code", help="Short code used in document numbers, e.g. PUR")
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([
        ("management", "Management"),
        ("core", "Core (realisation)"),
        ("support", "Support"),
    ], string="Kind", required=True, default="core", tracking=True)
    parent_id = fields.Many2one("tk.iso.process", string="Parent Process", ondelete="restrict", index=True,
                                check_company=True)
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many("tk.iso.process", "parent_id", string="Sub-processes")
    owner_id = fields.Many2one("res.users", string="Process Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    purpose = fields.Text(string="Purpose")
    resource_note = fields.Text(string="Resources (With What)",
                                help="Equipment, systems, facilities and budget the process needs.")
    people_note = fields.Text(string="People (With Whom)", help="Roles and competence the process needs.")
    method_note = fields.Text(string="Methods (How)", help="Procedures and work instructions it follows.")
    io_ids = fields.One2many("tk.iso.process.io", "process_id", string="Inputs and Outputs")
    risk_ids = fields.One2many("tk.iso.risk", "process_id", string="Risks")
    opportunity_ids = fields.One2many("tk.iso.opportunity", "process_id", string="Opportunities")
    objective_ids = fields.One2many("tk.iso.objective", "process_id", string="Objectives")
    risk_count = fields.Integer(compute="_compute_counts", string="Risk Count")
    objective_count = fields.Integer(compute="_compute_counts", string="Objective Count")
    active = fields.Boolean(default=True)

    def init(self):
        super().init()
        create_indexes(self.env.cr, self._table, (("code_company_uniq", "(company_id, code) WHERE code IS NOT NULL", True),))

    @api.depends("code", "name")
    def _compute_display_name(self):
        for process in self:
            process.display_name = f"[{process.code}] {process.name}" if process.code else process.name

    @api.depends("risk_ids", "objective_ids")
    def _compute_counts(self):
        for process in self:
            process.risk_count = len(process.risk_ids)
            process.objective_count = len(process.objective_ids)

    @api.constrains("parent_id")
    def _check_parent(self):
        if self._has_cycle():
            raise ValidationError(_("A process cannot be its own sub-process."))


class TkIsoProcessIO(models.Model):
    """An input or output of a process, optionally linked to the process it comes from or goes to."""
    _name = "tk.iso.process.io"
    _description = "Process Input or Output"
    _inherit = ["tk.iso.parent.access.mixin"]
    _order = "process_id, direction, sequence, id"
    _iso_parent_access = ("process_id",)

    process_id = fields.Many2one("tk.iso.process", string="Process", required=True, ondelete="cascade",
                                 index=True)
    company_id = fields.Many2one(related="process_id.company_id", store=True, index=True)
    sequence = fields.Integer(default=10)
    direction = fields.Selection([("input", "Input"), ("output", "Output")], string="Direction", required=True,
                                 default="input")
    name = fields.Char(string="What", required=True)
    other_process_id = fields.Many2one("tk.iso.process", string="From / To Process", ondelete="set null",
                                       domain="[('id', '!=', process_id)]",
                                       help="The process this input comes from, or this output goes to.")
    party = fields.Char(string="From / To (External)", help="Customer, supplier or authority outside the company.")
