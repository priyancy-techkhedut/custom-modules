# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Earned value over time (plan 4.7): the figures of a project at its status date, kept
week after week. They draw the EV and AC curves of the S-curve, which cannot be computed
again later: progress and costs only exist as they are today."""
import logging
from datetime import datetime

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .engine.calendar import to_datetime

_logger = logging.getLogger(__name__)


class TkGanttEvmSnapshot(models.Model):
    _name = 'tk.gantt.evm.snapshot'
    _description = 'Gantt Master Earned Value Snapshot'
    _order = 'date desc, id desc'

    project_id = fields.Many2one('project.project', string='Project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    currency_id = fields.Many2one('res.currency', string='Currency', required=True)
    date = fields.Date(string='Status Date', required=True, index=True)
    baseline_id = fields.Many2one('tk.gantt.baseline', string='Baseline', ondelete='set null')
    bac = fields.Monetary(string='Budget at Completion', currency_field='currency_id')
    pv = fields.Monetary(string='Planned Value', currency_field='currency_id')
    ev = fields.Monetary(string='Earned Value', currency_field='currency_id')
    ac = fields.Monetary(string='Actual Cost', currency_field='currency_id')
    sv = fields.Monetary(string='Schedule Variance', currency_field='currency_id')
    cv = fields.Monetary(string='Cost Variance', currency_field='currency_id')
    eac = fields.Monetary(string='Estimate at Completion', currency_field='currency_id')
    etc = fields.Monetary(string='Estimate to Complete', currency_field='currency_id')
    vac = fields.Monetary(string='Variance at Completion', currency_field='currency_id')
    spi = fields.Float(string='SPI', digits=(12, 3), aggregator='avg',
                       help="Schedule performance index, EV / PV: below 1 is behind schedule.")
    cpi = fields.Float(string='CPI', digits=(12, 3), aggregator='avg',
                       help="Cost performance index, EV / AC: below 1 is over budget.")
    tcpi = fields.Float(string='TCPI', digits=(12, 3), aggregator='avg',
                        help="To-complete performance index: the cost efficiency the rest of the work needs to "
                             "finish on budget.")

    _sql_constraints = [
        ('one_per_day', 'UNIQUE(project_id, date)',
         'A project has one earned value snapshot per status date.'),
    ]

    @api.model
    def _tk_take(self, projects):
        """Record each project's figures at its status date (again the same day: updated).
        Returns the snapshots; projects without a cost baseline are skipped."""
        Evm = self.env['tk.gantt.evm']
        snapshots = self.browse()
        for project in projects:
            figures = Evm._tk_measure(project)
            if not figures['available']:
                continue
            zone = Evm._tk_zone(project)
            day = to_datetime(figures['status_date']).replace(tzinfo=pytz.utc).astimezone(zone).date()
            values = {
                'currency_id': (project.currency_id or self.env.company.currency_id).id,
                'baseline_id': figures['baseline_id'],
                **{name: figures[name] or 0.0 for name in ('bac', 'pv', 'ev', 'ac', 'sv', 'cv', 'eac', 'etc', 'vac')},
                **{name: figures[name] or 0.0 for name in ('spi', 'cpi', 'tcpi')},
            }
            snapshot = self.search([('project_id', '=', project.id), ('date', '=', day)], limit=1)
            if snapshot:
                snapshot.write(values)
            else:
                snapshot = self.create(dict(values, project_id=project.id, date=day))
            snapshots |= snapshot
        return snapshots

    @api.model
    def _cron_tk_snapshot(self):
        """Weekly: every project with an active cost baseline."""
        baselines = self.env['tk.gantt.baseline'].sudo().search(
            [('is_current', '=', True), ('baseline_type', '=', 'full')])
        for project in baselines.project_id:
            try:
                with self.env.cr.savepoint():
                    self.sudo()._tk_take(project)
            except UserError as error:
                _logger.warning("Gantt Master: no earned value snapshot for %s: %s", project.display_name, error)

    def write(self, vals):
        if set(vals) & {'project_id', 'date'}:
            raise UserError(_("A snapshot belongs to its project and its status date."))
        return super().write(vals)
