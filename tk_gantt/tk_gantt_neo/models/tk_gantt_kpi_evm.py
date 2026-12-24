# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, models
from odoo.tools.misc import format_amount


class TkGanttKpi(models.AbstractModel):
    _inherit = 'tk.gantt.kpi'

    @api.model
    def _tk_kpis(self, project, now=None):
        """The core KPIs plus 'evm': the earned value figures (None without a cost baseline)."""
        kpis = super()._tk_kpis(project, now=now)
        figures = self.env['tk.gantt.evm']._tk_measure(project)
        kpis['evm'] = figures if figures['available'] else None
        return kpis

    @api.model
    def _tk_kpi_lines(self, kpis):
        lines = super()._tk_kpi_lines(kpis)
        evm = kpis.get('evm')
        if evm:
            index = lambda value: '%.2f' % value if value is not None else '—'
            currency = self.env['res.currency'].with_context(active_test=False).search(
                [('name', '=', evm['currency']['code'])], limit=1) or self.env.company.currency_id
            money = lambda amount: format_amount(self.env, amount or 0.0, currency)
            lines += [
                (_("SPI / CPI"), '%s / %s' % (index(evm['spi']), index(evm['cpi']))),
                (_("Estimate at completion"), _("%(eac)s (budget %(bac)s)", eac=money(evm['eac']), bac=money(evm['bac']))),
            ]
        return lines
