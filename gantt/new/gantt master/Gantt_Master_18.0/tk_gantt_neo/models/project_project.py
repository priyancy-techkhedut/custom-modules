# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.tools import SQL

# A shared project (no company, common in Odoo 18 and 19) or its tasks may use the working time of any company
# the user works in; Odoo's usual "this company or none" would hide every calendar that has a company
CALENDAR_DOMAIN = "[('company_id', 'in', [company_id, False] if company_id else allowed_company_ids + [False])]"


class ProjectProject(models.Model):
    _inherit = 'project.project'

    tk_calendar_id = fields.Many2one(
        'resource.calendar', string='Scheduling Calendar',
        domain=CALENDAR_DOMAIN,
        help="Working time used to schedule the tasks of this project. "
             "Empty = the company's working time. A task can override it.")
    tk_status_date = fields.Datetime(
        string='Status Date', copy=False,
        help="Progress is reported up to this moment. Work that is not done yet "
             "is never scheduled before it.")
    tk_deadlines_drive_float = fields.Boolean(
        string='Deadlines Drive Float', default=True,
        help="A task deadline caps its late finish, so missing it shows as negative float.")
    tk_payload_version = fields.Integer(
        string='Schedule Payload Version', readonly=True, copy=False,
        help="Bumped on every schedule, link, assignment or baseline change. "
             "The Gantt uses it to know when to reload.")
    tk_baseline_ids = fields.One2many('tk.gantt.baseline', 'project_id', string='Baselines')
    tk_baseline_count = fields.Integer(compute='_compute_tk_baseline_count', string='Baseline Count')
    tk_current_baseline_id = fields.Many2one(
        'tk.gantt.baseline', compute='_compute_tk_current_baseline_id', string='Active Baseline')

    @api.depends('tk_baseline_ids')
    def _compute_tk_baseline_count(self):
        counts = dict(self.env['tk.gantt.baseline']._read_group(
            [('project_id', 'in', self.ids)], ['project_id'], ['__count']))
        for project in self:
            project.tk_baseline_count = counts.get(project._origin, 0)

    @api.depends('tk_baseline_ids.is_current')
    def _compute_tk_current_baseline_id(self):
        for project in self:
            project.tk_current_baseline_id = project.tk_baseline_ids.filtered('is_current')[:1]

    def write(self, vals):
        res = super().write(vals)
        if {'tk_calendar_id', 'tk_status_date', 'date_start', 'tk_deadlines_drive_float', 'company_id'} & vals.keys():
            self.env['tk.gantt.scheduler']._tk_queue(self.ids)
        return res

    def action_tk_open_gantt(self):
        """Open this project in the Gantt Master screen."""
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id('tk_gantt_neo.tk_gantt_neo_client_action')
        action['params'] = {'project_id': self.id}
        return action

    def action_tk_capture_baseline(self):
        """Open the baseline capture dialog (Phase 6)."""
        self.ensure_one()
        wizard = self.env['tk.gantt.baseline.wizard'].create({'project_id': self.id})
        return {'type': 'ir.actions.act_window', 'res_model': wizard._name, 'res_id': wizard.id, 'view_mode': 'form',
                'views': [[False, 'form']], 'target': 'new', 'name': _("Capture Baseline")}

    def action_tk_baseline_variance(self):
        """The variance of the active baseline, task by task (or the baselines when there is none)."""
        self.ensure_one()
        baseline = self.tk_current_baseline_id
        if not baseline:
            action = self.action_tk_view_baselines()
            action['views'] = [[False, 'list'], [False, 'form']]
            return action
        return baseline.action_view_lines()

    def action_tk_level(self):
        """Open the levelling preview (plan 5.3: preview first, Apply or Discard)."""
        self.ensure_one()
        wizard = self.env['tk.gantt.level.wizard'].create({'project_id': self.id})
        wizard.action_preview()
        return wizard._tk_reopen()

    def action_tk_reschedule(self):
        """Open the reschedule preview (plan 5.4: whole project, preview first)."""
        self.ensure_one()
        wizard = self.env['tk.gantt.reschedule.wizard'].create({'project_id': self.id})
        wizard.action_preview()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Reschedule %s", self.display_name),
            'res_model': 'tk.gantt.reschedule.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'views': [[False, 'form']],  # the Gantt opens it through an RPC: no button to fill them in
            'target': 'new',
        }

    def _tk_calendar(self):
        """Scheduling calendar of the project, falling back to the company's."""
        self.ensure_one()
        return self.tk_calendar_id or self.company_id.resource_calendar_id or self.env.company.resource_calendar_id

    @api.model
    def _tk_bump_payload_version(self, project_ids):
        """Tell open Gantt screens that something changed (ADR-004).

        Plain SQL: this is a counter, not a user edit, so it must not touch
        write_date or trigger recomputes.
        """
        project_ids = [pid for pid in set(project_ids or []) if pid]
        if not project_ids:
            return
        self.env.cr.execute(SQL(
            "UPDATE project_project SET tk_payload_version = COALESCE(tk_payload_version, 0) + 1 WHERE id = ANY(%s)",
            project_ids,
        ))
        self.browse(project_ids).invalidate_recordset(['tk_payload_version'])

    def action_tk_view_baselines(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_gantt_neo.tk_gantt_neo_baseline_action')
        action.update({
            'domain': [('project_id', '=', self.id)],
            'context': {'default_project_id': self.id},
            'name': _("Baselines of %s", self.display_name),
        })
        return action
