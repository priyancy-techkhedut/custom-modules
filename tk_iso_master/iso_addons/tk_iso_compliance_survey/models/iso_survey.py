# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import logging

from odoo import _, api, fields, models

_logger = logging.getLogger(__name__)
COMPLAINT_SURVEY = "tk_iso_compliance_survey.survey_tk_iso_complaint"
CULTURE_SURVEY = "tk_iso_compliance_survey.survey_tk_iso_culture"


class TkIsoComplaint(models.Model):
    _inherit = "tk.iso.complaint"

    tk_iso_survey_input_id = fields.Many2one("survey.user_input", string="Satisfaction Survey", readonly=True,
                                             copy=False)
    tk_iso_survey_state = fields.Selection(related="tk_iso_survey_input_id.state", string="Survey Status")
    tk_iso_survey_score = fields.Float(related="tk_iso_survey_input_id.scoring_percentage",
                                       string="Satisfaction (%)")

    def _iso_lock_field_writable(self, field_name):
        # the survey follows the closing: linking it does not change the closed complaint
        return field_name == "tk_iso_survey_input_id" or super()._iso_lock_field_writable(field_name)

    def _iso_on_enter_closed(self):
        hook = getattr(super(), "_iso_on_enter_closed", None)
        if hook:
            hook()
        self._tk_iso_send_survey()

    def _tk_iso_send_survey(self):
        """Invite the customer to the company's complaint survey, once."""
        survey = self.company_id.tk_iso_complaint_survey_id.sudo()
        partner = self.partner_id
        if not (survey and survey.active and partner.email) or self.tk_iso_survey_input_id:
            return False
        template = self.env.ref("survey.mail_template_user_input_invite", raise_if_not_found=False)
        invite = self.env["survey.invite"].sudo().with_context(default_survey_id=survey.id).create({
            "survey_id": survey.id, "partner_ids": [fields.Command.set(partner.ids)],
            "template_id": template.id if template else False})
        invite.action_invite()
        self.sudo().tk_iso_survey_input_id = self.env["survey.user_input"].sudo().search(
            [("survey_id", "=", survey.id), ("partner_id", "=", partner.id)], order="id desc", limit=1)
        return True


class ResCompany(models.Model):
    _inherit = "res.company"

    tk_iso_complaint_survey_id = fields.Many2one(
        "survey.survey", string="Survey After a Complaint",
        default=lambda self: self.env.ref(COMPLAINT_SURVEY, raise_if_not_found=False),
        help="Sent to the customer when a complaint is closed. Empty: no survey.")

    @api.model
    def _tk_iso_survey_install(self):
        self.sudo().search([])._tk_iso_survey_setup()
        return True

    def _tk_iso_setup_company(self):
        super()._tk_iso_setup_company()
        self._tk_iso_survey_setup()

    def _tk_iso_survey_setup(self):
        """The complaint survey, the answers in the KPI allowlist, and two KPIs to approve."""
        survey = self.env.ref(COMPLAINT_SURVEY, raise_if_not_found=False)
        culture = self.env.ref(CULTURE_SURVEY, raise_if_not_found=False)
        self._tk_iso_extend_kpi_models(("survey.user_input",), companies=self)
        IrModel, IrField = self.env["ir.model"].sudo(), self.env["ir.model.fields"].sudo()
        Kpi = self.env["tk.iso.kpi"].sudo().with_context(active_test=False)
        for company in self.sudo():
            if not company.tk_iso_complaint_survey_id and survey:
                company.tk_iso_complaint_survey_id = survey
            for code, name, source, target in (("CSAT_SURVEY", _("Customer satisfaction after complaints"), survey, 80),
                                               ("CULTURE_SURVEY", _("Quality culture survey"), culture, 70)):
                if not source or Kpi.search_count([("company_id", "=", company.id), ("code", "=", code)]):
                    continue
                Kpi.create({
                    "code": code, "name": name, "company_id": company.id, "owner_id": False,
                    "model_id": IrModel._get_id("survey.user_input"),
                    "date_field_id": IrField._get("survey.user_input", "end_datetime").id,
                    "domain": f"[('survey_id', '=', {source.id}), ('state', '=', 'done')]",
                    "measure": "avg", "field_id": IrField._get("survey.user_input", "scoring_percentage").id,
                    "direction": "increase", "target": target, "period": "quarter", "unit": "%", "sequence": 90,
                })


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tk_iso_complaint_survey_id = fields.Many2one(related="company_id.tk_iso_complaint_survey_id", readonly=False)
