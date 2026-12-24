# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models

AGENT = "tk_iso_compliance_ai.ai_agent_tk_iso_%s"


class TkIsoAiMixin(models.AbstractModel):
    """Opening an agent on a record, and the suggestions waiting for a decision there."""
    _name = "tk.iso.ai.mixin"
    _description = "ISO AI Agents on a Record"

    tk_iso_ai_suggestion_count = fields.Integer(string="Suggestions", compute="_compute_tk_iso_ai_suggestion_count")

    def _compute_tk_iso_ai_suggestion_count(self):
        Suggestion = self.env["tk.iso.ai.suggestion"]
        counts = dict(Suggestion._read_group([("res_model", "=", self._name), ("res_id", "in", self.ids),
                                              ("state", "=", "proposed")], ["res_id"], ["__count"])) \
            if self.ids and Suggestion.has_access("read") else {}
        for record in self:
            record.tk_iso_ai_suggestion_count = counts.get(record.id, 0)

    def _tk_iso_ai_open(self, agent):
        self.ensure_one()
        return self.env.ref(AGENT % agent)._tk_iso_open_on(self)

    def action_tk_iso_ai_suggestions(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Suggestions: %(record)s", record=self.display_name),
                "res_model": "tk.iso.ai.suggestion", "view_mode": "list,form",
                "domain": [("res_model", "=", self._name), ("res_id", "=", self.id)],
                "context": {"search_default_filter_proposed": 1}}


class TkIsoNonconformity(models.Model):
    _name = "tk.iso.nonconformity"
    _inherit = ["tk.iso.nonconformity", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_triage(self):
        return self._tk_iso_ai_open("ncr_triage")


class TkIsoRca(models.Model):
    _name = "tk.iso.rca"
    _inherit = ["tk.iso.rca", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_coach(self):
        return self._tk_iso_ai_open("rca_coach")


class TkIsoAudit(models.Model):
    _name = "tk.iso.audit"
    _inherit = ["tk.iso.audit", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_checklist(self):
        return self._tk_iso_ai_open("checklist_builder")


class TkIsoDocumentVersion(models.Model):
    _name = "tk.iso.document.version"
    _inherit = ["tk.iso.document.version", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_review(self):
        return self._tk_iso_ai_open("document_reviewer")


class TkIsoComplaint(models.Model):
    _name = "tk.iso.complaint"
    _inherit = ["tk.iso.complaint", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_answer(self):
        return self._tk_iso_ai_open("complaint_responder")


class TkIsoManagementReview(models.Model):
    _name = "tk.iso.management.review"
    _inherit = ["tk.iso.management.review", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_minutes(self):
        return self._tk_iso_ai_open("mr_drafter")


class TkIsoTransitionAssessment(models.Model):
    _name = "tk.iso.transition.assessment"
    _inherit = ["tk.iso.transition.assessment", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_transition(self):
        return self._tk_iso_ai_open("transition_analyst")


class TkIsoReadiness(models.Model):
    _name = "tk.iso.readiness"
    _inherit = ["tk.iso.readiness", "tk.iso.ai.mixin"]

    def action_tk_iso_ai_evidence(self):
        return self._tk_iso_ai_open("evidence_finder")
