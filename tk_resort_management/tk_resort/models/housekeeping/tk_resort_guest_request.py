# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class TkResortHkTask(models.Model):
    _inherit = 'tk.resort.hk.task'

    request_ids = fields.One2many('tk.resort.guest.request', 'hk_task_id', string='Guest Requests')


class TkResortGuestRequest(models.Model):
    _inherit = 'tk.resort.guest.request'

    hk_task_id = fields.Many2one('tk.resort.hk.task', string='Housekeeping Task', readonly=True, copy=False,
                                 index='btree_not_null', ondelete='set null')

    def _tk_dispatch(self):
        """Housekeeping requests become the unit's "Guest Request" task of the day: one visit for all of
        them, done when the task is done (a task already done goes back to the list)."""
        res = super()._tk_dispatch()
        Task = self.env['tk.resort.hk.task'].sudo()
        for request in self.filtered(lambda r: r.team == 'housekeeping' and r.unit_id):
            day = request.property_id.business_date
            note = f"{request.type_id.name}: {request.description}" if request.description else request.type_id.name
            task = Task.search([('unit_id', '=', request.unit_id.id), ('date', '=', day), ('kind', '=', 'request')],
                               limit=1)
            if task:
                values = {'note': '\n'.join(filter(None, [task.note, note])), 'priority': '2'}
                if task.state in ('done', 'inspected', 'skipped'):
                    values.update(state='todo', started_at=False, finished_at=False)
                task.write(values)
            else:
                task = Task.create({'unit_id': request.unit_id.id, 'date': day, 'kind': 'request', 'priority': '2',
                                    'reservation_id': request.reservation_id.id, 'note': note})
            request.write({'hk_task_id': task.id, 'res_model': task._name, 'res_id': task.id})
        return res
