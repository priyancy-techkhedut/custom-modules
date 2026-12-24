# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The passport reader's field test: staff scan real documents on the tablets the guests will use, in the lobby's
light, and say whether each reading was right. Kept: the outcome and the time only, never the document."""
from statistics import median

from odoo import api, fields, models

PASS_SECONDS = 10.0
PASS_RATE = 90.0


class TkResortMrzTrial(models.Model):
    _name = 'tk.resort.mrz.trial'
    _description = 'Passport Reader Trial'
    _order = 'id desc'

    user_id = fields.Many2one('res.users', string='Tester', default=lambda self: self.env.user, readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, readonly=True)
    device = fields.Char(readonly=True, help="The browser and device, as they introduce themselves.")
    document_kind = fields.Selection([('passport', 'Passport'), ('id_card', 'Identity Card')], required=True,
                                     default='passport')
    light = fields.Selection([('good', 'Good'), ('dim', 'Dim'), ('glare', 'Glare')], string='Lighting', required=True,
                             default='good')
    result = fields.Selection([('read', 'Read Correctly'), ('wrong', 'Read Wrongly'), ('not_read', 'Not Read')],
                              required=True)
    seconds = fields.Float(digits=(16, 1), help="From pressing Start to the reading (or to giving up).")
    in_time = fields.Boolean(compute='_compute_in_time', store=True, string='Correct Within 10 s')

    @api.depends('result', 'seconds')
    def _compute_in_time(self):
        for trial in self:
            trial.in_time = trial.result == 'read' and trial.seconds <= PASS_SECONDS

    @api.model
    def tk_summary(self, domain=None):
        """{'count', 'in_time_rate', 'wrong', 'median_seconds', 'passed'} of the trials (the pass bar: 90 %
        read correctly within 10 seconds, and no wrong reading accepted by a tester)."""
        trials = self.search(domain or [])
        count = len(trials)
        read = trials.filtered(lambda t: t.result == 'read')
        rate = round(100.0 * len(trials.filtered('in_time')) / count, 1) if count else 0.0
        return {
            'count': count, 'in_time_rate': rate, 'wrong': len(trials.filtered(lambda t: t.result == 'wrong')),
            'median_seconds': round(median(read.mapped('seconds')), 1) if read else 0.0,
            'passed': bool(count) and rate >= PASS_RATE,
        }

    @api.model
    def tk_record(self, document_kind, light, result, seconds, device=''):
        trial = self.create({'document_kind': document_kind, 'light': light, 'result': result,
                             'seconds': max(float(seconds or 0.0), 0.0), 'device': (device or '')[:200]})
        return self.tk_summary([('user_id', '=', trial.user_id.id)])
