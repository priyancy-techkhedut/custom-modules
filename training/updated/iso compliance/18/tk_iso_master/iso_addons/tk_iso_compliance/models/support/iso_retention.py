# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TkIsoRetentionRule(models.Model):
    """How long records are kept. Never deletes anything: it shows what is past retention and asks for a decision.
    Disposal itself (archive, or deletion by a request with two approvals and a tombstone in the trail) comes with
    the evidence pack."""
    _name = "tk.iso.retention.rule"
    _description = "Retention Rule"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin"]
    _order = "model_id"
    _check_company_auto = True

    _iso_audited_fields = ("model_id", "date_field_id", "years", "legal_hold")

    name = fields.Char(string="Rule", required=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    model_id = fields.Many2one("ir.model", string="Records", required=True, ondelete="cascade",
                               domain="[('model', '=like', 'tk.iso.%'), ('transient', '=', False), ('model', 'not in', "
                                      "('tk.iso.audit.log', 'tk.iso.audit.seal', 'tk.iso.anchor', 'tk.iso.signature', "
                                      "'tk.iso.signature.attempt', 'tk.iso.kpi.snapshot', 'tk.iso.settings.change'))]")
    model_name = fields.Char(related="model_id.model")
    date_field_id = fields.Many2one("ir.model.fields", string="Counted From", required=True, ondelete="cascade",
                                    domain="[('model_id', '=', model_id), ('ttype', 'in', ('date', 'datetime')),"
                                           " ('store', '=', True)]")
    years = fields.Integer(string="Keep (Years)", required=True, default=10)
    legal_hold = fields.Boolean(string="Legal Hold", tracking=True,
                                help="Nothing under this rule may be disposed of, whatever its age.")
    due_count = fields.Integer(string="Past Retention", compute="_compute_due_count")
    
    @api.onchange("model_id")
    def _onchange_model_id(self):
        for rule in self:
            if rule.date_field_id.model_id != rule.model_id:
                rule.date_field_id = False
                
    @api.constrains("model_id", "date_field_id")
    def _check_date_field_model(self):
        for rule in self:
            if rule.sudo().date_field_id.model_id != rule.model_id:
                raise ValidationError(_("The date field must belong to the chosen kind of record."))

    @api.constrains("years")
    def _check_years(self):
        for rule in self:
            if rule.years < 1:
                raise ValidationError(_("Keep records for at least a year."))

    def _due_domain(self):
        self.ensure_one()
        limit = fields.Date.today() - relativedelta(years=self.years)
        domain = [(self.sudo().date_field_id.name, "<", limit)]
        if "company_id" in self.env[self.model_name]._fields:
            domain.append(("company_id", "=", self.company_id.id))
        return domain

    @api.depends("legal_hold", "years", "model_id", "date_field_id", "company_id")
    def _compute_due_count(self):
        for rule in self:
            date_field = rule.sudo().date_field_id
            # a new rule, not filled in yet, or a date field left over from another kind of record
            if (rule.legal_hold or not rule.model_name or not date_field
                    or date_field.model_id != rule.model_id or date_field.name not in self.env[rule.model_name]._fields):
                rule.due_count = 0
                continue
            Model = self.env[rule.model_name].sudo().with_context(active_test=False)
            rule.due_count = Model.search_count(rule._due_domain())

    def action_open_due(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Past retention: %(rule)s", rule=self.name),
            "res_model": self.model_name,
            "view_mode": "list,form",
            "domain": self._due_domain(),
            # the list shows old records only: a record created here would never appear in it
            "context": {"active_test": False, "create": False},
        }

    @api.model
    def _cron_retention_review(self):
        """Weekly: an activity for the ISO administrators when records under a rule are past retention."""
        for rule in self.sudo().search([("legal_hold", "=", False)]):
            if not rule.due_count or rule.activity_ids:
                continue
            for admin in rule.company_id._tk_iso_admins()[:1]:
                rule.activity_schedule(
                    "mail.mail_activity_data_todo", user_id=admin.id,
                    summary=_("%(count)s records past retention under %(rule)s: decide what to do",
                              count=rule.due_count, rule=rule.name))
