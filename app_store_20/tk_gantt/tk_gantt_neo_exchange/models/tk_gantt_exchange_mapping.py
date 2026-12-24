# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models

RESOURCE_KINDS = [
    ('work', 'Person'),
    ('equipment', 'Equipment'),
    ('material', 'Material'),
    ('cost', 'Cost'),
]


class TkGanttExchangeSource(models.Model):
    """A project of an import file (a Primavera file can hold several)."""
    _name = 'tk.gantt.exchange.source'
    _description = 'Gantt Master Import: Project in the File'
    _order = 'id'

    job_id = fields.Many2one('tk.gantt.exchange.job', required=True, ondelete='cascade', index=True)
    key = fields.Char(required=True)
    name = fields.Char(required=True)
    task_count = fields.Integer(string='Activities')

    @api.depends('name', 'task_count')
    def _compute_display_name(self):
        for source in self:
            source.display_name = '%s (%s)' % (source.name, source.task_count)


class TkGanttExchangeCalendar(models.Model):
    """Their calendar -> our working time."""
    _name = 'tk.gantt.exchange.calendar'
    _description = 'Gantt Master Import: Calendar Mapping'
    _order = 'is_project desc, id'

    job_id = fields.Many2one('tk.gantt.exchange.job', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='job_id.company_id')
    key = fields.Char(required=True)
    name = fields.Char(string='In the File', required=True, readonly=True)
    summary = fields.Char(string='Working Time', readonly=True)
    is_project = fields.Boolean(string='Project Calendar', readonly=True)
    action = fields.Selection([
        ('create', 'Create It'),
        ('existing', 'Use Existing'),
    ], string='Action', default='create', required=True)
    calendar_id = fields.Many2one(
        'resource.calendar', string='Working Time in Odoo',
        domain="[('company_id', 'in', (company_id, False))]")

    @api.onchange('calendar_id')
    def _onchange_calendar_id(self):
        if self.calendar_id:
            self.action = 'existing'


class TkGanttExchangeResource(models.Model):
    """Their resource -> our user or resource."""
    _name = 'tk.gantt.exchange.resource'
    _description = 'Gantt Master Import: Resource Mapping'
    _order = 'id'

    job_id = fields.Many2one('tk.gantt.exchange.job', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='job_id.company_id')
    key = fields.Char(required=True)
    name = fields.Char(string='In the File', required=True, readonly=True)
    kind = fields.Selection(RESOURCE_KINDS, string='Type in the File', readonly=True)
    email = fields.Char(readonly=True)
    assignment_count = fields.Integer(string='Assignments', readonly=True)
    action = fields.Selection([
        ('user', 'Assign a User'),
        ('resource', 'Use a Resource'),
        ('create', 'Create a Resource'),
        ('skip', 'Leave Out'),
    ], string='Action', default='create', required=True)
    user_id = fields.Many2one('res.users', string='User', domain="[('share', '=', False)]")
    resource_id = fields.Many2one(
        'resource.resource', string='Resource', domain="[('company_id', 'in', (company_id, False))]")
    resource_type = fields.Selection([
        ('user', 'Human'),
        ('material', 'Material'),
    ], string='New Resource Type', default='user', required=True,
        help="Equipment (cranes, rigs, vehicles) is a Material resource in Odoo.")

    @api.onchange('user_id')
    def _onchange_user_id(self):
        if self.user_id:
            self.action = 'user'

    @api.onchange('resource_id')
    def _onchange_resource_id(self):
        if self.resource_id:
            self.action = 'resource'
