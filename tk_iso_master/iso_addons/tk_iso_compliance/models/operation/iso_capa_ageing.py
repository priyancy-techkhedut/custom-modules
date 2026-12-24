# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models
from odoo.tools import drop_view_if_exists

AGE_BUCKETS = [
    ("0_30", "0–30 days"),
    ("31_60", "31–60 days"),
    ("61_90", "61–90 days"),
    ("91_180", "91–180 days"),
    ("over_180", "Over 180 days"),
]


class TkIsoCapaAgeing(models.Model):
    """Read-only view: every open action with how long it has been open and how many days it is past its due date
    (Reporting › CAPA Ageing). Computed on read, so the ages are always today's."""
    _name = "tk.iso.capa.ageing"
    _description = "CAPA Ageing"
    _auto = False
    _order = "days_open desc"

    capa_id = fields.Many2one("tk.iso.capa", string="Action", readonly=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True)
    owner_id = fields.Many2one("res.users", string="Owner", readonly=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", readonly=True)
    action_type = fields.Selection(selection=lambda self: self.env["tk.iso.capa"]._fields["action_type"].selection,
                                   string="Type", readonly=True)
    state = fields.Selection(selection=lambda self: self.env["tk.iso.capa"]._fields["state"].selection,
                             string="Status", readonly=True)
    stage = fields.Selection([("doing", "Being carried out"), ("checking", "Effectiveness check"),
                              ("again", "Not effective, planned again")], string="Stage", readonly=True)
    opened_on = fields.Date(string="Opened On", readonly=True)
    due_date = fields.Date(string="Due Date", readonly=True)
    days_open = fields.Integer(string="Days Open", readonly=True, aggregator="avg")
    overdue_days = fields.Integer(string="Days Overdue", readonly=True, aggregator="max")
    overdue = fields.Boolean(string="Overdue", readonly=True)
    age_bucket = fields.Selection(AGE_BUCKETS, string="Age", readonly=True)

    def init(self):
        drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(f"""
            CREATE VIEW {self._table} AS
            SELECT c.id, c.id AS capa_id, c.company_id, c.owner_id, c.process_id, c.action_type, c.state,
                   CASE WHEN c.state IN ('implemented', 'checking') THEN 'checking'
                        WHEN c.state = 'not_effective' THEN 'again' ELSE 'doing' END AS stage,
                   c.create_date::date AS opened_on, c.due_date,
                   (CURRENT_DATE - c.create_date::date) AS days_open,
                   CASE WHEN c.due_date < CURRENT_DATE AND c.state IN ('draft', 'planned', 'in_progress', 'not_effective')
                        THEN CURRENT_DATE - c.due_date ELSE 0 END AS overdue_days,
                   (c.due_date < CURRENT_DATE AND c.state IN ('draft', 'planned', 'in_progress', 'not_effective'))
                       IS TRUE AS overdue,
                   CASE WHEN CURRENT_DATE - c.create_date::date <= 30 THEN '0_30'
                        WHEN CURRENT_DATE - c.create_date::date <= 60 THEN '31_60'
                        WHEN CURRENT_DATE - c.create_date::date <= 90 THEN '61_90'
                        WHEN CURRENT_DATE - c.create_date::date <= 180 THEN '91_180'
                        ELSE 'over_180' END AS age_bucket
              FROM tk_iso_capa c
             WHERE c.active AND c.state NOT IN ('effective', 'cancelled')
        """)

    def action_open_capa(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.capa", "res_id": self.capa_id.id,
                "view_mode": "form", "views": [(False, "form")]}
