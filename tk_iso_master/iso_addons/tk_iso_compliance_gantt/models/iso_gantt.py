# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, time, timedelta

from odoo import api, fields, models


class TkIsoAudit(models.Model):
    _inherit = "tk.iso.audit"

    # writable so the Gantt chart can create and move pills; create() and write() turn that into the audit's days.
    # Never copied: a copy's dates come from its own days.
    gantt_start = fields.Datetime(string="Starts", compute="_compute_gantt_dates", store=True, readonly=False,
                                  copy=False)
    gantt_stop = fields.Datetime(string="Ends", compute="_compute_gantt_dates", store=True, readonly=False,
                                 copy=False)

    @api.depends("date_start", "date_end")
    def _compute_gantt_dates(self):
        for audit in self:
            start = audit.date_start
            audit.gantt_start = datetime.combine(start, time(0)) if start else False
            audit.gantt_stop = datetime.combine(audit.date_end or start, time(23, 59, 59)) if start else False

    @api.model
    def _tk_iso_days_from_gantt(self, vals):
        vals = dict(vals)
        if vals.get("gantt_start"):
            vals["date_start"] = fields.Datetime.to_datetime(vals.pop("gantt_start")).date()
        if vals.get("gantt_stop"):
            vals["date_end"] = fields.Datetime.to_datetime(vals.pop("gantt_stop")).date()
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        """An audit drawn in the Gantt chart gets the days drawn."""
        return super().create([self._tk_iso_days_from_gantt(vals) for vals in vals_list])

    def write(self, vals):
        """Moving a pill in the Gantt chart moves the audit's days."""
        return super().write(self._tk_iso_days_from_gantt(vals))


class TkIsoEquipment(models.Model):
    _inherit = "tk.iso.equipment"

    gantt_start = fields.Datetime(string="Due From", compute="_compute_gantt_dates", store=True)
    gantt_stop = fields.Datetime(string="Due Until", compute="_compute_gantt_dates", store=True)

    @api.depends("next_due_on")
    def _compute_gantt_dates(self):
        for equipment in self:
            due = equipment.next_due_on
            equipment.gantt_start = datetime.combine(due, time(0)) if due else False
            equipment.gantt_stop = datetime.combine(due, time(0)) + timedelta(days=1) if due else False
