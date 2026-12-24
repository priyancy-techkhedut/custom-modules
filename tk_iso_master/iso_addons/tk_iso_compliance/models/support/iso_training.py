# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

EFFECTIVENESS_DAYS = 90


class TkIsoTrainingSession(models.Model):
    """A training given to people, and later whether it worked (clause 7.2 c: evaluate the effectiveness)."""
    _name = "tk.iso.training.session"
    _description = "Training Session"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin"]
    _order = "held_on desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "planned"
    _iso_transitions = {
        "planned": ("held", "cancelled"),
        "held": ("evaluated",),
    }
    _iso_locked_states = ("evaluated", "cancelled")
    _iso_reopen_state = "held"
    _iso_audited_fields = ("name", "competence_id", "level", "document_ids", "trainer", "held_on", "attendee_ids",
                           "effectiveness_due_on", "effectiveness_result", "effective")

    name = fields.Char(string="Training", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    competence_id = fields.Many2one("tk.iso.competence", string="Competence Gained", check_company=True,
                                    help="Attendees get this qualification when the training is held.")
    level = fields.Selection([("1", "Basic"), ("2", "Competent"), ("3", "Expert")], string="Level", default="2")
    document_ids = fields.Many2many("tk.iso.document", string="Documents Covered", check_company=True)
    trainer = fields.Char(string="Trainer")
    responsible_id = fields.Many2one("res.users", string="Responsible", default=lambda self: self.env.user,
                                     domain="[('share', '=', False)]")
    held_on = fields.Date(string="Held On")
    attendee_ids = fields.Many2many("resource.resource", "tk_iso_training_attendee_rel", "session_id", "resource_id",
                                    string="Attendees", check_company=True)
    effectiveness_due_on = fields.Date(string="Check Effectiveness By")
    effectiveness_method = fields.Char(string="How Effectiveness Is Checked",
                                       help="e.g. observation at work, test, fewer defects")
    effectiveness_result = fields.Text(string="Effectiveness Result")
    effective = fields.Selection([("yes", "Effective"), ("partly", "Partly effective"), ("no", "Not effective")],
                                 string="Verdict")
    qualification_ids = fields.One2many("tk.iso.qualification", "training_session_id", string="Qualifications")
    state = fields.Selection([
        ("planned", "Planned"),
        ("held", "Held"),
        ("evaluated", "Evaluated"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="planned", tracking=True)
    active = fields.Boolean(default=True)

    def _iso_guard_held(self):
        if not self.held_on or not self.attendee_ids:
            raise ValidationError(_("Record the date and the attendees."))

    def _iso_on_enter_held(self):
        if not self.effectiveness_due_on:
            self.effectiveness_due_on = self.held_on + timedelta(days=EFFECTIVENESS_DAYS)
        if self.competence_id:
            existing = self.qualification_ids.resource_id
            self.env["tk.iso.qualification"].create([{
                "resource_id": resource.id,
                "company_id": self.company_id.id,
                "competence_id": self.competence_id.id,
                "level": self.level,
                "obtained_on": self.held_on,
                "assessed_by_id": self.responsible_id.id,
                "training_session_id": self.id,
            } for resource in self.attendee_ids - existing])
        self.activity_schedule("tk_iso_compliance.mail_activity_type_tk_iso_effectiveness",
                               date_deadline=self.effectiveness_due_on, user_id=self.responsible_id.id,
                               summary=_("Check whether %(training)s worked", training=self.name))

    def _iso_guard_evaluated(self):
        if not self.effective or not (self.effectiveness_result or "").strip():
            raise ValidationError(_("Record how effective the training was, and why."))

    def _iso_on_enter_evaluated(self):
        self.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_effectiveness"])

    def action_held(self):
        return self._iso_action_move("held")

    def action_evaluated(self):
        return self._iso_action_move("evaluated")

    def action_cancel(self):
        return self._iso_action_move("cancelled")
