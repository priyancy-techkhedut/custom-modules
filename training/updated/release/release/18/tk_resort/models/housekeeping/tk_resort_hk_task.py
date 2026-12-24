# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import UserError

KINDS = [
    ('departure', 'Departure Clean'),
    ('stayover', 'Stay-over Service'),
    ('arrival', 'Arrival Check'),
    ('deep', 'Deep Clean'),
    ('request', 'Guest Request'),
]


class TkResortHkChecklist(models.Model):
    """The steps of a kind of task, per unit type when they differ (a tent is not a villa)."""
    _name = 'tk.resort.hk.checklist'
    _description = 'Housekeeping Checklist'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    kind = fields.Selection(KINDS, required=True, default='departure')
    unit_type_ids = fields.Many2many('tk.resort.unit.type', 'tk_resort_hk_checklist_unit_type_rel', 'checklist_id',
                                     'unit_type_id', string='Unit Types', help="Empty: every unit type.")
    line_ids = fields.One2many('tk.resort.hk.checklist.line', 'checklist_id', string='Steps', copy=True)

    @api.model
    def _tk_steps_for(self, kind, unit_type):
        checklists = self.search([('kind', '=', kind)])
        specific = checklists.filtered(lambda checklist: unit_type in checklist.unit_type_ids)
        chosen = specific[:1] or checklists.filtered(lambda checklist: not checklist.unit_type_ids)[:1]
        return chosen.line_ids


class TkResortHkChecklistLine(models.Model):
    _name = 'tk.resort.hk.checklist.line'
    _description = 'Checklist Step'
    _order = 'sequence, id'

    checklist_id = fields.Many2one('tk.resort.hk.checklist', required=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True, translate=True)


class TkResortHkTask(models.Model):
    """A unit to clean or check today. Done on the staff app; the unit becomes clean, then inspected."""
    _name = 'tk.resort.hk.task'
    _description = 'Housekeeping Task'
    _inherit = ['mail.thread']
    _order = 'date desc, priority desc, route_sequence, id'
    _check_company_auto = True

    name = fields.Char(compute='_compute_name', store=True)
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', required=True, index=True, ondelete='cascade')
    property_id = fields.Many2one(related='unit_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='unit_id.company_id', store=True, index=True)
    zone_id = fields.Many2one(related='unit_id.zone_id', store=True, index=True)
    unit_type_id = fields.Many2one(related='unit_id.unit_type_id', store=True)
    route_sequence = fields.Integer(compute='_compute_route_sequence', store=True,
                                    help="Order of the round: by zone, then by unit.")
    date = fields.Date(required=True, index=True, compute='_compute_date', store=True, readonly=False, precompute=True,
                       help="The day of the work. New tasks: the business date of the unit's property.")
    on_business_date = fields.Boolean(compute='_compute_on_business_date', search='_search_on_business_date',
                                      string='Today', help="The task is for its property's business date.")
    kind = fields.Selection(KINDS, required=True, default='departure')
    priority = fields.Selection([('0', 'Normal'), ('1', 'Guest Arriving'), ('2', 'Urgent')], default='0',
                                required=True, tracking=True)
    state = fields.Selection([('todo', 'To Do'), ('in_progress', 'In Progress'), ('done', 'Cleaned'),
                              ('inspected', 'Inspected'), ('skipped', 'Skipped')], required=True, default='todo',
                             tracking=True, index=True, group_expand=True)
    user_id = fields.Many2one('res.users', string='Assigned To', tracking=True, index=True,
                              domain="['|', ('share', '=', False), ('tk_hk_portal', '=', True)]")
    reservation_id = fields.Many2one('tk.resort.reservation', string='Reservation', ondelete='set null',
                                     help="The stay that leaves (departure) or goes on (stay-over).")
    started_at = fields.Datetime(readonly=True)
    finished_at = fields.Datetime(readonly=True)
    duration = fields.Integer(string='Minutes', compute='_compute_duration', store=True)
    inspected_by_id = fields.Many2one('res.users', string='Inspected By', readonly=True)
    inspected_at = fields.Datetime(readonly=True)
    inspection_fails = fields.Integer(string='Inspections Failed', readonly=True, copy=False,
                                      help="Times a supervisor sent the unit back to be cleaned again.")
    check_ids = fields.One2many('tk.resort.hk.task.check', 'task_id', string='Checklist', copy=True)
    check_progress = fields.Float(compute='_compute_check_progress')
    note = fields.Text()
    photo = fields.Image(max_width=1280, max_height=1280, help="Proof of the work, from the phone.")

    _sql_constraints = [
        ('one_task', 'UNIQUE(unit_id, date, kind)', 'This unit already has this task on this day.'),
    ]

    def _tk_guide_url(self):
        """A page explaining how this task is done (shown on the staff app). Hook: here none."""
        self.ensure_one()
        return False

    @api.depends('unit_id.name', 'kind')
    def _compute_name(self):
        kinds = dict(KINDS)
        for task in self:
            task.name = f"{task.unit_id.name} · {kinds.get(task.kind)}"

    @api.depends('unit_id.sequence', 'zone_id.sequence', 'zone_id.parent_id.sequence')
    def _compute_route_sequence(self):
        for task in self:
            zone = task.zone_id
            task.route_sequence = (zone.parent_id.sequence or 0) * 1000000 + (zone.sequence or 0) * 1000 + \
                (task.unit_id.sequence or 0)

    @api.model
    def _tk_board_action(self):
        """The board as the menu opens it: a housekeeper's own tasks and the unassigned ones (a supervisor, the
        front desk and maintenance see every task)."""
        action = self.env['ir.actions.act_window']._for_xml_id('tk_resort.tk_resort_hk_task_action')
        user = self.env.user
        if not any(user.has_group(f'tk_resort.group_tk_resort_{role}')
                   for role in ('hk_supervisor', 'front_desk', 'maintenance')):
            action['domain'] = ['|', ('user_id', '=', user.id), ('user_id', '=', False)]
            action['name'] = action['display_name'] = self.env._("My Housekeeping")
        return action

    @api.depends('unit_id')
    def _compute_date(self):
        for task in self:
            if not task.date:
                task.date = task.unit_id.property_id.business_date

    @api.depends('date', 'property_id.business_date')
    def _compute_on_business_date(self):
        for task in self:
            task.on_business_date = task.date == task.property_id.business_date

    def _search_on_business_date(self, operator, value):
        """"Today" is each property's business date, not the calendar's: before the night audit, after
        midnight, the day being worked is still yesterday."""
        if operator not in ('=', '!=') or not isinstance(value, bool):
            return NotImplemented
        properties = self.env['tk.resort.property'].search([])
        today = ['|'] * (len(properties) - 1)
        for prop in properties:
            today += ['&', ('property_id', '=', prop.id), ('date', '=', prop.business_date)]
        today = today or [('id', '=', 0)]
        return today if (operator == '=') == value else ['!'] + today

    @api.depends('started_at', 'finished_at')
    def _compute_duration(self):
        for task in self:
            task.duration = int((task.finished_at - task.started_at).total_seconds() // 60) \
                if task.started_at and task.finished_at else 0

    @api.depends('check_ids.done')
    def _compute_check_progress(self):
        for task in self:
            task.check_progress = 100.0 * len(task.check_ids.filtered('done')) / len(task.check_ids) \
                if task.check_ids else 0.0

    @api.model_create_multi
    def create(self, vals_list):
        tasks = super().create(vals_list)
        # the checklist's steps, copied in one go (the night audit creates hundreds of tasks)
        Checklist = self.env['tk.resort.hk.checklist']
        steps_for = {}
        check_vals = []
        for task in tasks.filtered(lambda task: not task.check_ids):
            key = (task.kind, task.unit_type_id.id)
            if key not in steps_for:
                steps_for[key] = Checklist._tk_steps_for(task.kind, task.unit_type_id)
            check_vals += [{'task_id': task.id, 'name': step.name, 'sequence': step.sequence}
                           for step in steps_for[key]]
        if check_vals:
            self.env['tk.resort.hk.task.check'].create(check_vals)
        return tasks

    # ------------------------------------------------------------------ workflow

    def action_start(self):
        for task in self:
            if task.state not in ('todo', 'in_progress'):
                raise UserError(self.env._("%(task)s is already finished.", task=task.name))
            task.write({'state': 'in_progress', 'started_at': task.started_at or fields.Datetime.now(),
                        'user_id': task.user_id.id or self.env.user.id})
        return True

    def action_done(self):
        """Cleaned: the unit is clean; ready at once when the property does not inspect."""
        for task in self:
            if task.state in ('done', 'inspected'):
                continue
            now = fields.Datetime.now()
            task.write({'state': 'done', 'started_at': task.started_at or now, 'finished_at': now,
                        'user_id': task.user_id.id or self.env.user.id})
            if task.kind == 'request':  # towels brought: the unit's cleaning status does not change
                task.request_ids.action_done()
                continue
            task.unit_id._tk_set_hk_state('clean' if task.property_id.tk_hk_inspection else 'inspected')
        return True

    def action_inspect(self):
        """Inspected by a supervisor: the unit is ready for the next guest."""
        if not self.env.user.has_group('tk_resort.group_tk_resort_hk_supervisor'):
            raise UserError(self.env._("Only housekeeping supervisors inspect units."))
        for task in self:
            if task.state != 'done':
                raise UserError(self.env._("%(task)s is not cleaned yet.", task=task.name))
            task.write({'state': 'inspected', 'inspected_by_id': self.env.user.id,
                        'inspected_at': fields.Datetime.now()})
            task.unit_id._tk_set_hk_state('inspected')
        return True

    def action_reject(self):
        """The inspection failed: clean again."""
        if not self.env.user.has_group('tk_resort.group_tk_resort_hk_supervisor'):
            raise UserError(self.env._("Only housekeeping supervisors inspect units."))
        for task in self.filtered(lambda task: task.state in ('done', 'inspected')):
            task.write({'state': 'todo', 'finished_at': False, 'inspection_fails': task.inspection_fails + 1})
            task.unit_id._tk_set_hk_state('dirty')
            task.message_post(body=self.env._("Inspection failed: cleaned again."))
        return True

    def action_skip(self):
        """Do not disturb, or the guest declined the service."""
        self.filtered(lambda task: task.state in ('todo', 'in_progress')).write({'state': 'skipped'})
        return True

    def _tk_report_issue(self, description, image=False):
        self.ensure_one()
        result = self.unit_id._tk_report_issue(description, image=image, origin=self)
        self.message_post(body=self.env._("Issue reported on %(unit)s: %(description)s", unit=self.unit_id.name,
                                          description=description))
        return result


class TkResortHkTaskCheck(models.Model):
    _name = 'tk.resort.hk.task.check'
    _description = 'Task Checklist Step'
    _order = 'sequence, id'

    task_id = fields.Many2one('tk.resort.hk.task', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True)
    done = fields.Boolean()
