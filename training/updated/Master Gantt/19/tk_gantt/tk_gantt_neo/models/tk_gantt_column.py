# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TkGanttColumn(models.Model):
    _name = 'tk.gantt.column'
    _description = 'Gantt Grid Column'
    _order = 'sequence, id'

    name = fields.Char(string='Label', required=True, translate=True)
    code = fields.Char(required=True, help="Technical key, unique. Saved views refer to it.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    source = fields.Selection([
        ('field', 'Task Field'),
        ('payload', 'Computed by Gantt Master'),
    ], default='field', required=True,
        help="Task Field: read from a field of the task. Computed: built by the Gantt payload (e.g. WBS).")
    field_name = fields.Char(string='Field', help="Technical name of the task field, or the payload key.")
    formatter = fields.Selection([
        ('text', 'Text'),
        ('wbs', 'Outline Number'),
        ('date', 'Date'),
        ('datetime', 'Date and Time'),
        ('duration', 'Duration'),
        ('hours', 'Hours'),
        ('days', 'Days'),
        ('percent', 'Percentage'),
        ('boolean', 'Check Box'),
        ('selection', 'Selection Label'),
        ('avatars', 'User Avatars'),
        ('money', 'Amount'),
    ], default='text', required=True)
    group = fields.Selection([
        ('general', 'General'),
        ('schedule', 'Schedule'),
        ('analysis', 'Analysis'),
        ('resources', 'Resources'),
        ('baseline', 'Baseline'),
        ('cost', 'Cost'),
    ], default='general', required=True)
    width = fields.Integer(default=100, help="Default width in pixels.")
    min_width = fields.Integer(default=40)
    align = fields.Selection([('start', 'Text Start'), ('center', 'Center'), ('end', 'Text End')], default='start',
                             required=True, string='Alignment',
                             help="Text start and text end follow the reading direction: in right-to-left languages "
                                  "the text starts on the right.")
    visible_default = fields.Boolean(string='Visible by Default', default=True)

    _unique_code = models.Constraint(
        'UNIQUE(code)',
        'Another column already uses this code.',
    )
    _width_valid = models.Constraint(
        'CHECK(min_width > 0 AND width >= min_width)',
        'The width must be at least the minimum width, and the minimum width above 0.',
    )

    @api.constrains('source', 'field_name')
    def _check_field_name(self):
        task_fields = self.env['project.task']._fields
        for column in self:
            if not column.field_name:
                raise ValidationError(_("Column \"%s\" needs a field or payload key.", column.name))
            if column.source == 'field' and column.field_name not in task_fields:
                raise ValidationError(_("Column \"%(column)s\": the task has no field \"%(field)s\".",
                                        column=column.name, field=column.field_name))
