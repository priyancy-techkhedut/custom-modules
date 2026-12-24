# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, _, api, fields, models

from ..models.engine.calendar import HOUR, epoch, to_datetime

REASONS = [
    ('moved', 'Waits for its resources'),
    ('alone', 'Over-allocates on its own'),
    ('constraint', 'Held by a constraint'),
    ('float', 'Would delay the project'),
    ('horizon', 'No room found'),
    ('cleared', 'No longer needs to wait'),
]
SAME = 60  # seconds: a delay within a minute of the one applied is the same delay


class TkGanttLevelWizard(models.TransientModel):
    """Resource levelling (plan 5.3): always a preview first, never a silent rewrite."""
    _name = 'tk.gantt.level.wizard'
    _description = 'Level Resources'

    project_id = fields.Many2one('project.project', string='Project', required=True, readonly=True)
    within_float = fields.Boolean(
        string='Only Within Float',
        help="Never delay a task past its late start: the project finish does not move, and the "
             "over-allocations that need a later finish stay (they are listed).")
    line_ids = fields.One2many('tk.gantt.level.wizard.line', 'wizard_id', string='Changes', readonly=True)
    moved_count = fields.Integer(string='Tasks That Wait', readonly=True)
    unresolved_count = fields.Integer(string='Over-allocations Left', readonly=True)
    lost_float_count = fields.Integer(
        string='Tasks Losing All Float', readonly=True,
        help="Tasks that had float before levelling and are critical after it.")
    finish_before = fields.Datetime(string='Finish Now', readonly=True)
    finish_after = fields.Datetime(string='Finish After', readonly=True)
    slip_days = fields.Float(string='Finish Slip (days)', readonly=True,
                             help="Working days on the project calendar.")
    cleared_count = fields.Integer(string='Delays Removed', readonly=True,
                                   help="Tasks delayed by an earlier levelling that no longer need it.")
    kept_count = fields.Integer(string='Already Levelled', readonly=True,
                                help="Tasks that already wait for their resources (an earlier levelling): unchanged.")
    previewed = fields.Boolean(readonly=True)

    def action_preview(self):
        """What Apply would change, against the plan as it is now: a delay already applied is not
        listed again (only new or changed delays, delays that can go, and what waiting cannot solve)."""
        self.ensure_one()
        Scheduler = self.env['tk.gantt.scheduler']
        outcome, built = Scheduler._tk_level_project(self.project_id, within_float=self.within_float)
        values = {'moved_count': 0, 'unresolved_count': 0, 'lost_float_count': 0, 'finish_before': False,
                  'finish_after': False, 'slip_days': 0.0, 'cleared_count': 0, 'kept_count': 0, 'previewed': True}
        lines = []
        if outcome:
            calendar = built.calendars[False]
            per_day = HOUR * calendar.hours_per_day
            resources = self.env['resource.resource'].sudo().with_context(active_test=False)
            applied = {task_id: epoch(task.tk_level_start) for task_id, task in built.tasks.items()
                       if task.tk_level_start}
            changed = {task_id for task_id, moment in outcome.level_starts.items()
                       if task_id not in applied or abs(applied[task_id] - moment) > SAME}
            kept = set(outcome.level_starts) - changed
            cleared = set(applied) - set(outcome.level_starts)
            leaves = [task_id for task_id in built.tasks if task_id in outcome.result.tasks
                      and not outcome.result.tasks[task_id].summary]
            now_start = {task_id: epoch(task.tk_start) if task.tk_start else outcome.reference.tasks[task_id].early_start
                         for task_id, task in built.tasks.items() if task_id in outcome.reference.tasks}
            finish_now = max((epoch(built.tasks[task_id].tk_end) for task_id in leaves if built.tasks[task_id].tk_end),
                             default=outcome.reference.project_finish)
            for task_id in sorted(changed | cleared | set(outcome.unresolved),
                                  key=lambda tid: outcome.result.tasks[tid].early_start):
                task, after = built.tasks[task_id], outcome.result.tasks[task_id]
                before = now_start[task_id]
                task_calendar = built.calendars.get(task.tk_calendar_effective_id.id) or calendar
                blocking = resources.browse(sorted(outcome.blocking.get(task_id, ())))
                shift = task_calendar.working_between(min(before, after.early_start), max(before, after.early_start))
                lines.append(Command.create({
                    'task_id': task_id,
                    'reason': outcome.unresolved.get(task_id) or ('cleared' if task_id in cleared else 'moved'),
                    'resource_names': ', '.join(blocking.mapped('name')) or ', '.join(task.tk_assignment_ids.resource_id.mapped('name')),
                    'old_start': to_datetime(before),
                    'new_start': to_datetime(after.early_start),
                    'new_end': to_datetime(after.early_finish),
                    'wait_days': round((shift if after.early_start >= before else -shift)
                                       / HOUR / task_calendar.hours_per_day, 2),
                    'total_float_days': round(after.total_float / HOUR / task_calendar.hours_per_day, 2),
                }))
            values.update(
                moved_count=len(changed),
                unresolved_count=len(outcome.unresolved),
                lost_float_count=sum(1 for task_id in leaves
                                     if (built.tasks[task_id].tk_total_float_hours or 0) > 0
                                     and outcome.result.tasks[task_id].critical),
                finish_before=to_datetime(finish_now),
                finish_after=to_datetime(outcome.result.project_finish),
                slip_days=round(calendar.working_between(min(finish_now, outcome.result.project_finish),
                                                         max(finish_now, outcome.result.project_finish)) / per_day
                                * (1 if outcome.result.project_finish >= finish_now else -1), 2),
                cleared_count=len(cleared),
                kept_count=len(kept),
            )
        values['line_ids'] = [Command.clear()] + lines
        self.write(values)
        return True

    def action_refresh(self):
        self.action_preview()
        return self._tk_reopen()

    def _tk_reopen(self):
        # views: the Gantt opens this through an RPC, which does not fill them in as a button would
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': self.id, 'view_mode': 'form',
                'views': [[False, 'form']], 'target': 'new',
                'name': _("Level Resources: %s", self.project_id.display_name)}

    def action_apply(self):
        self.ensure_one()
        outcome, _built = self.env['tk.gantt.scheduler']._tk_level_project(self.project_id,
                                                                            within_float=self.within_float)
        level_starts = outcome.level_starts if outcome else {}
        self.env['tk.gantt.scheduler']._tk_apply_levelling(self.project_id, level_starts)
        return self._tk_done(_("%s task(s) wait for their resources.", len(level_starts)) if level_starts
                             else _("No task needs to wait: nobody is over-allocated."))

    def action_clear(self):
        """Remove every levelling delay of the project (the plan goes back to its early dates)."""
        self.ensure_one()
        self.env['tk.gantt.scheduler']._tk_apply_levelling(self.project_id, {})
        return self._tk_done(_("Levelling cleared."))

    def _tk_done(self, message):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'title': _("%s levelled", self.project_id.display_name),
                'message': message,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }


class TkGanttLevelWizardLine(models.TransientModel):
    _name = 'tk.gantt.level.wizard.line'
    _description = 'Levelling Preview Line'
    _order = 'reason desc, new_start, id'

    wizard_id = fields.Many2one('tk.gantt.level.wizard', required=True, ondelete='cascade')
    task_id = fields.Many2one('project.task', string='Task', readonly=True)
    reason = fields.Selection(REASONS, string='Outcome', readonly=True)
    resource_names = fields.Char(string='Resources', readonly=True)
    old_start = fields.Datetime(string='Start Now', readonly=True)
    new_start = fields.Datetime(string='Start', readonly=True)
    new_end = fields.Datetime(string='Finish', readonly=True)
    wait_days = fields.Float(string='Moves (days)', readonly=True,
                             help="Working days, from the start now (negative: earlier).")
    total_float_days = fields.Float(string='Total Float (d)', readonly=True)
