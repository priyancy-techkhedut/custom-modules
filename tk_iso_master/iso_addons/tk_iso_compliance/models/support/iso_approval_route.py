# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TkIsoApprovalRoute(models.Model):
    """Who approves a document version: steps in sequence or in parallel, by user or by group with a quorum."""
    _name = "tk.iso.approval.route"
    _description = "Approval Route"
    _order = "name"
    _check_company_auto = True

    name = fields.Char(string="Route", required=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    mode = fields.Selection([
        ("sequential", "One step after the other"),
        ("parallel", "All steps at the same time"),
    ], string="Mode", required=True, default="sequential")
    step_ids = fields.One2many("tk.iso.approval.route.step", "route_id", string="Steps", copy=True)
    active = fields.Boolean(default=True)


class TkIsoApprovalRouteStep(models.Model):
    _name = "tk.iso.approval.route.step"
    _description = "Approval Route Step"
    _inherit = ["tk.iso.parent.access.mixin"]
    _order = "route_id, sequence, id"
    _iso_parent_access = ("route_id",)

    route_id = fields.Many2one("tk.iso.approval.route", string="Route", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="route_id.company_id", store=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Step", required=True)
    user_id = fields.Many2one("res.users", string="Approver", domain="[('share', '=', False)]")
    group_id = fields.Many2one("res.groups", string="Any Member Of")
    quorum = fields.Integer(string="Approvals Needed", default=1,
                            help="For a group: how many different members must approve (\"2 of 3\").")

    @api.constrains("user_id", "group_id", "quorum")
    def _check_approver(self):
        for step in self:
            if bool(step.user_id) == bool(step.group_id):
                raise ValidationError(_("Step %(step)s: choose either one approver or a group.", step=step.name))
            if step.quorum < 1 or (step.user_id and step.quorum != 1):
                raise ValidationError(_("Step %(step)s: a single approver approves once; a group needs at least one.",
                                        step=step.name))


class TkIsoDelegation(models.Model):
    """While someone is away, their delegate may approve in their place."""
    _name = "tk.iso.delegation"
    _description = "Approval Delegation"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "date_from desc, id desc"

    _iso_audited_fields = ("user_id", "delegate_id", "date_from", "date_to")

    user_id = fields.Many2one("res.users", string="Approver", required=True, default=lambda self: self.env.user,
                              domain="[('share', '=', False)]", tracking=True)
    delegate_id = fields.Many2one("res.users", string="Delegate", required=True, domain="[('share', '=', False)]",
                                  tracking=True)
    date_from = fields.Date(string="From", required=True, default=fields.Date.context_today, tracking=True)
    date_to = fields.Date(string="To", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    note = fields.Char(string="Reason")

    @api.depends("user_id", "delegate_id")
    def _compute_display_name(self):
        for delegation in self:
            delegation.display_name = _("%(user)s → %(delegate)s", user=delegation.user_id.name,
                                        delegate=delegation.delegate_id.name)

    @api.constrains("user_id", "delegate_id", "date_from", "date_to")
    def _check_delegation(self):
        for delegation in self:
            if delegation.user_id == delegation.delegate_id:
                raise ValidationError(_("Nobody can delegate to themselves."))
            if delegation.date_to < delegation.date_from:
                raise ValidationError(_("The delegation ends before it starts."))

    @api.model
    def _delegators_of(self, user, day=None):
        """Users whose approvals ``user`` may give on ``day``."""
        day = day or fields.Date.context_today(self)
        return self.sudo().search([("delegate_id", "=", user.id), ("date_from", "<=", day),
                                   ("date_to", ">=", day)]).user_id
