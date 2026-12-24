# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, _, api, fields, models

from ..models.engine.calendar import HOUR, epoch, to_datetime


class TkGanttRescheduleWizard(models.TransientModel):
    _name = 'tk.gantt.reschedule.wizard'
    _description = 'Reschedule Project'

    project_id = fields.Many2one('project.project', string='Project', required=True, readonly=True)
    status_date = fields.Datetime(
        string='Status Date', compute='_compute_status_date', store=True, readonly=False,
        help="Work that is not done yet is never planned before this moment.")
    line_ids = fields.One2many('tk.gantt.reschedule.wizard.line', 'wizard_id', string='Changes', readonly=True)
    moved_count = fields.Integer(string='Tasks Moved', readonly=True)
    finish_before = fields.Datetime(string='Finish Now', readonly=True)
    finish_after = fields.Datetime(string='Finish After', readonly=True)
    slip_days = fields.Float(string='Finish Slip (days)', readonly=True,
                             help="Working days on the project calendar; negative = earlier.")
    critical_count = fields.Integer(string='Critical Tasks', readonly=True)
    negative_float_count = fields.Integer(string='Tasks With Negative Float', readonly=True)
    previewed = fields.Boolean(readonly=True)

    @api.depends('project_id')
    def _compute_status_date(self):
        for wizard in self:
            wizard.status_date = wizard.project_id.tk_status_date

    def action_preview(self):
        """Run the scheduler without writing and show what would change (plan 5.3: never silent)."""
        self.ensure_one()
        Scheduler = self.env['tk.gantt.scheduler'].with_context(tk_gantt_status_date=self.status_date or False)
        outcome = Scheduler._tk_schedule_project(self.project_id, write=False)
        built, result = outcome['built'], outcome['result']
        values = {'moved_count': 0, 'finish_before': False, 'finish_after': False, 'slip_days': 0.0,
                  'critical_count': 0, 'negative_float_count': 0, 'previewed': True}
        lines = []
        if built:
            for task_id, change in outcome['changes'].items():
                dates = change['dates']
                if not dates.keys() & {'tk_start', 'tk_end'}:
                    continue
                task, task_result = built.tasks[task_id], result.tasks[task_id]
                calendar = built.calendars.get(task.tk_calendar_effective_id.id) or built.calendars[False]
                old_start = change['old'].get('tk_start', task.tk_start)
                new_start = dates.get('tk_start', task.tk_start)
                shift = 0.0
                if old_start and new_start:
                    shift = calendar.working_between(epoch(old_start), epoch(new_start)) / HOUR / calendar.hours_per_day
                lines.append(Command.create({
                    'task_id': task_id,
                    'old_start': old_start,
                    'new_start': new_start,
                    'old_end': change['old'].get('tk_end', task.tk_end),
                    'new_end': dates.get('tk_end', task.tk_end),
                    'shift_days': round(shift, 2),
                    'total_float_days': round(task_result.total_float / HOUR / calendar.hours_per_day, 2),
                    'is_critical': task_result.critical,
                    'is_summary': task_result.summary,
                }))
            finishes = [task.tk_end for task in built.tasks.values() if task.tk_end]
            leaf_results = [task_result for task_id, task_result in result.tasks.items()
                            if task_id in built.tasks and not task_result.summary]
            values.update(
                moved_count=sum(1 for line in lines if not line[2]['is_summary']),
                finish_before=max(finishes) if finishes else False,
                finish_after=to_datetime(result.project_finish),
                critical_count=sum(1 for task_result in leaf_results if task_result.critical),
                negative_float_count=sum(1 for task_result in leaf_results if task_result.total_float < 0),
            )
            if values['finish_before']:
                calendar = built.calendars[False]
                slip = calendar.working_between(epoch(values['finish_before']), result.project_finish)
                values['slip_days'] = round(slip / HOUR / calendar.hours_per_day, 2)
        values['line_ids'] = [Command.clear()] + lines
        self.write(values)
        return True

    def action_refresh(self):
        self.action_preview()
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': self.id,
                'view_mode': 'form', 'views': [[False, 'form']], 'target': 'new',
                'name': _("Reschedule %s", self.project_id.display_name)}

    def action_apply(self):
        self.ensure_one()
        project = self.project_id
        if self.status_date != project.tk_status_date:
            project.with_context(tk_gantt_no_schedule=True).tk_status_date = self.status_date
        outcomes = self.env['tk.gantt.scheduler']._tk_schedule_projects(project)
        moved = sum(1 for outcome in outcomes.values() for change in outcome['changes'].values()
                    if change['dates'].keys() & {'tk_start', 'tk_end'})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'title': _("%s rescheduled", project.display_name),
                'message': _("%s task(s) moved.", moved) if moved else _("The schedule was already up to date."),
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }


class TkGanttRescheduleWizardLine(models.TransientModel):
    _name = 'tk.gantt.reschedule.wizard.line'
    _description = 'Reschedule Preview Line'
    _order = 'is_summary, new_start, id'

    wizard_id = fields.Many2one('tk.gantt.reschedule.wizard', required=True, ondelete='cascade')
    task_id = fields.Many2one('project.task', string='Task', readonly=True)
    old_start = fields.Datetime(string='Start Now', readonly=True)
    new_start = fields.Datetime(string='New Start', readonly=True)
    old_end = fields.Datetime(string='Finish Now', readonly=True)
    new_end = fields.Datetime(string='New Finish', readonly=True)
    shift_days = fields.Float(string='Moves (days)', readonly=True, help="Working days; positive = later.")
    total_float_days = fields.Float(string='Total Float (d)', readonly=True)
    is_critical = fields.Boolean(string='Critical', readonly=True)
    is_summary = fields.Boolean(string='Summary', readonly=True)
