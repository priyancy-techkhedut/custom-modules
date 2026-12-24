# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command

GAP_STATUSES = ("missing", "expired", "below")


def level_from_progress(progress):
    """An Odoo skill level (0–100 %) as an ISO competence level: under 50 basic, under 90 competent, else expert."""
    return "1" if progress < 50 else "2" if progress < 90 else "3"


class TkIsoRole(models.Model):
    _inherit = "tk.iso.role"

    job_ids = fields.Many2many("hr.job", "tk_iso_role_job_rel", "role_id", "job_id", string="Job Positions",
                               check_company=True)

    def action_add_job_employees(self):
        """The employees holding the role's job positions become its members."""
        for role in self:
            if not role.job_ids:
                raise UserError(_("Choose the job positions of %(role)s first.", role=role.name))
            employees = self.env["hr.employee"].sudo().search([("job_id", "in", role.job_ids.ids),
                                                                ("company_id", "=", role.company_id.id)])
            role.resource_ids = [Command.link(resource.id) for resource in employees.resource_id]
        return True


class TkIsoCompetence(models.Model):
    _inherit = "tk.iso.competence"

    skill_id = fields.Many2one("hr.skill", string="Odoo Skill",
                               help="Qualifications follow the employees' levels of this skill and its validity.")

    def action_sync_from_skills(self):
        self._tk_iso_sync_from_skills()
        return True

    def _tk_iso_sync_from_skills(self):
        """Create or update the qualifications that come from employee skills. A qualification someone recorded by
        hand is never changed."""
        Qualification = self.env["tk.iso.qualification"].sudo().with_context(active_test=False)
        today = fields.Date.context_today(self)
        changed = Qualification.browse()
        for competence in self.sudo().filtered("skill_id"):
            EmployeeSkill = self.env["hr.employee.skill"].sudo()
            # a skill's validity dates exist in newer Odoo versions only; without them a skill never expires
            has_validity = "valid_to" in EmployeeSkill._fields
            domain = [("skill_id", "=", competence.skill_id.id), ("employee_id.company_id", "=", competence.company_id.id)]
            if has_validity:
                domain += ["|", ("valid_to", "=", False), ("valid_to", ">=", today)]
            employee_skills = EmployeeSkill.search(domain)
            for employee_skill in employee_skills:
                resource = employee_skill.employee_id.resource_id
                values = {"level": level_from_progress(employee_skill.level_progress),
                          "expires_on": (employee_skill.valid_to if has_validity else False) or False}
                existing = Qualification.search([("resource_id", "=", resource.id),
                                                 ("competence_id", "=", competence.id)], limit=1)
                if not existing:
                    changed |= Qualification.create({
                        **values, "resource_id": resource.id, "competence_id": competence.id,
                        "company_id": competence.company_id.id, "tk_iso_from_skill": True,
                        "obtained_on": (employee_skill.valid_from if has_validity else False) or today,
                        "note": _("From the employee's skills (%(skill)s, %(level)s).",
                                  skill=employee_skill.skill_id.name, level=employee_skill.skill_level_id.name)})
                elif existing.tk_iso_from_skill and any(existing[name] != value for name, value in values.items()):
                    existing.write(values)
                    changed |= existing
        return changed

    @api.model
    def _cron_sync_from_skills(self):
        return self.search([("skill_id", "!=", False)])._tk_iso_sync_from_skills()


class TkIsoQualification(models.Model):
    _inherit = "tk.iso.qualification"

    tk_iso_from_skill = fields.Boolean(string="From Employee Skills", readonly=True,
                                       help="Kept up to date from the employee's skills.")
    employee_id = fields.Many2one("hr.employee", string="Employee", compute="_compute_employee_id",
                                  search="_search_employee_id")

    @api.depends("resource_id")
    def _compute_employee_id(self):
        employees = self.env["hr.employee"].sudo().with_context(active_test=False).search(
            [("resource_id", "in", self.resource_id.ids)])
        by_resource = {employee.resource_id: employee for employee in employees}
        for qualification in self:
            qualification.employee_id = by_resource.get(qualification.resource_id, False)

    def _search_employee_id(self, operator, value):
        employees = self.env["hr.employee"].sudo().with_context(active_test=False).search(
            [("id", operator, value)] if not isinstance(value, str) else [("name", operator, value)])
        return [("resource_id", "in", employees.resource_id.ids)]


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    tk_iso_qualification_count = fields.Integer(string="ISO Qualifications", compute="_compute_tk_iso_competence")
    tk_iso_gap_count = fields.Integer(string="Competence Gaps", compute="_compute_tk_iso_competence")

    def _compute_tk_iso_competence(self):
        Qualification, Matrix = self.env["tk.iso.qualification"], self.env["tk.iso.competence.matrix"]
        readable = Qualification.has_access("read") and Matrix.has_access("read")
        for employee in self:
            if not (readable and employee.resource_id):
                employee.tk_iso_qualification_count = employee.tk_iso_gap_count = 0
                continue
            employee.tk_iso_qualification_count = Qualification.search_count(
                [("resource_id", "=", employee.resource_id.id)])
            employee.tk_iso_gap_count = Matrix.search_count([("resource_id", "=", employee.resource_id.id),
                                                             ("status", "in", GAP_STATUSES)])

    def action_tk_iso_qualifications(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Qualifications: %(employee)s", employee=self.name),
                "res_model": "tk.iso.qualification", "view_mode": "list,form",
                "domain": [("resource_id", "=", self.resource_id.id)],
                "context": {"default_resource_id": self.resource_id.id}}

    def action_tk_iso_gaps(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Competence: %(employee)s", employee=self.name),
                "res_model": "tk.iso.competence.matrix", "view_mode": "list",
                "domain": [("resource_id", "=", self.resource_id.id)]}
