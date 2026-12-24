# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL

LOG_COLUMNS = ('user_id', 'project_id', 'company_id', 'task_id', 'task_name', 'batch_uid', 'source', 'command',
               'field_name', 'field_label', 'old_value', 'new_value', 'old_datetime', 'new_datetime')
LOG_TYPES = ('int4', 'int4', 'int4', 'int4', 'varchar', 'varchar', 'varchar', 'varchar',
             'varchar', 'varchar', 'varchar', 'varchar', 'timestamp', 'timestamp')


class TkGanttChangeLog(models.Model):
    _name = 'tk.gantt.change.log'
    _description = 'Gantt Change Log'
    _order = 'id desc'

    user_id = fields.Many2one('res.users', string='User', readonly=True, index=True, ondelete='set null')
    project_id = fields.Many2one('project.project', string='Project', readonly=True, index=True,
                                 ondelete='set null')
    company_id = fields.Many2one('res.company', string='Company', readonly=True, index=True)
    task_id = fields.Many2one('project.task', string='Task', readonly=True, index=True, ondelete='set null')
    task_name = fields.Char(string='Task Name', readonly=True, help="Kept when the task is deleted.")
    batch_uid = fields.Char(string='Batch', readonly=True, index=True,
                            help="Changes made by one action share the same batch.")
    source = fields.Selection([
        ('gantt', 'Gantt'),
        ('form', 'Form / List'),
        ('engine', 'Scheduler'),
        ('import', 'Import'),
        ('sync', 'Core Sync'),
        ('system', 'System'),
    ], readonly=True, default='form')
    command = fields.Char(readonly=True)
    field_name = fields.Char(string='Field', readonly=True)
    field_label = fields.Char(string='Changed', readonly=True)
    old_value = fields.Char(string='Before', readonly=True)
    new_value = fields.Char(string='After', readonly=True)
    old_datetime = fields.Datetime(string='Date Before', readonly=True)
    new_datetime = fields.Datetime(string='Date After', readonly=True)

    @api.model
    def _tk_log(self, entries):
        """Append entries to the audit trail, in one INSERT: a reschedule can log 20,000 rows
        (the ORM took 8 s for them). Nobody has write access to the log, by design: only
        Gantt Master appends to it."""
        if not entries:
            return
        uid, now = self.env.uid, self.env.cr.now()
        arrays = [[entry.get(column) or None for entry in entries] for column in LOG_COLUMNS]
        arrays[0] = [entry.get('user_id') or uid for entry in entries]
        self.env.cr.execute(SQL(
            "INSERT INTO tk_gantt_change_log (create_uid, create_date, write_uid, write_date, %s) "
            "SELECT %s, %s, %s, %s, * FROM unnest(%s)",
            SQL(', ').join(SQL.identifier(column) for column in LOG_COLUMNS), uid, now, uid, now,
            SQL(', ').join(SQL("%s::%s[]", values, SQL(kind)) for values, kind in zip(arrays, LOG_TYPES)),
        ))

    @api.model
    def _tk_value_fields(self, field, old, new):
        """Log columns for one field change, human readable."""
        values = {
            'field_name': field.name,
            'field_label': field._description_string(self.env),
            'old_value': self._tk_format(field, old),
            'new_value': self._tk_format(field, new),
        }
        if field.type == 'datetime':
            values.update(old_datetime=old or False, new_datetime=new or False)
        return values

    @api.model
    def _tk_format(self, field, value):
        if value is False or value is None:
            return False
        if field.type == 'datetime':
            return fields.Datetime.to_string(value)
        if field.type == 'selection':
            return dict(field._description_selection(self.env)).get(value, value)
        if field.type == 'boolean':
            return _("Yes") if value else _("No")
        if field.type in ('many2one', 'many2many', 'one2many'):
            return ', '.join(value.mapped('display_name')) or False
        return str(value)

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get('tk_gantt_log_append'):
            raise UserError(_("The Gantt change log is written by Gantt Master only."))
        return super().create(vals_list)

    def write(self, vals):
        raise UserError(_("The Gantt change log is an audit trail: entries cannot be changed."))

    def unlink(self):
        if not self.env.context.get('tk_gantt_log_purge'):
            raise UserError(_("The Gantt change log is an audit trail: entries cannot be deleted."))
        return super().unlink()

    @api.model
    def _cron_tk_purge(self):
        """Delete entries older than the retention setting (0 = keep forever)."""
        days = int(self.env['ir.config_parameter'].sudo().get_param('tk_gantt_neo.change_log_retention_days', 0))
        if days <= 0:
            return
        limit_date = datetime.now() - timedelta(days=days)
        # sudo: retention is a system task, not a user action
        old = self.sudo().search([('create_date', '<', limit_date)])
        old.with_context(tk_gantt_log_purge=True).unlink()
