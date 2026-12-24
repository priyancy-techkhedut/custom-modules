# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = 'res.company'

    tk_reorder_history_months = fields.Integer(
        "Months of History", default=24,
        help="How far back sales are read. Two years let the app see a season come back.")
    tk_reorder_spike_factor = fields.Float(
        "One-off Order Limit", default=5.0,
        help="A day that sold more than this many times a usual day counts as a one-off order and is cut to a "
             "usual day.")
    tk_reorder_spike_min_days = fields.Integer(
        "Selling Days Before Judging", default=10,
        help="A product needs this many days with sales before a day can be called one-off. Rare sellers are "
             "never cut.")

    tk_reorder_service_a = fields.Float(
        "Days Covered, Class A (%)", default=98.0,
        help="Out of 100 days, how many your most important products must never run out. More days = more buffer stock.")
    tk_reorder_service_b = fields.Float("Days Covered, Class B (%)", default=95.0)
    tk_reorder_service_c = fields.Float("Days Covered, Class C (%)", default=90.0)
    tk_reorder_class_a = fields.Float(
        "Class A Share (%)", default=80.0,
        help="The products that make this share of the money sold are class A; up to the class B share, class B.")
    tk_reorder_class_b = fields.Float("Class B Share (%)", default=95.0)
    tk_reorder_cover_days = fields.Integer(
        "Days Each Order Covers", default=30,
        help="Each order brings enough for this many days of sales after it arrives.")
    tk_reorder_default_lead_days = fields.Integer(
        "Delivery Days Without a Vendor", default=7,
        help="Used when a product has no vendor and no reordering rule that says how long a delivery takes.")
    tk_reorder_too_much_days = fields.Integer(
        "Too Much Stock After", default=180,
        help="Stock that lasts longer than this many days is shown as too much.")
    tk_reorder_spread_days = fields.Integer(
        "Spread First Sales Over", default=30,
        help="A product on sale for fewer days than this has its sales spread over this many days, so the first "
             "days' sales are not taken as every day's sales.")
    tk_reorder_dead_days = fields.Integer(
        "No Sale For", default=180,
        help="A product with stock and no sale for this many days: stop buying it.")
    tk_reorder_auto_limit = fields.Float(
        "Change Without Approval Up To (%)", default=20.0,
        help="New order levels that change the current ones by at most this are applied on their own on rules that "
             "follow the forecast. Bigger changes wait in Review Changes for a manager.")

    tk_reorder_budget = fields.Monetary(
        "Weekly Buying Budget", currency_field='currency_id',
        help="The purchase planner fills it with the most urgent lines first. Empty = no limit.")
    tk_reorder_lead_receipts = fields.Integer(
        "Receipts Used for Delivery Days", default=10,
        help="Delivery days are measured on this many last receipts of each vendor and product.")
    tk_reorder_min_receipts = fields.Integer(
        "Receipts Needed", default=3,
        help="Below this many receipts, the vendor's promised delivery days are used.")

    tk_reorder_weekly_mail = fields.Boolean(
        "Weekly Plan by E-mail", default=True,
        help="Every Monday morning the buyers get the purchase plan, with the Reordering Report attached.")
    tk_reorder_mail_user_ids = fields.Many2many(
        'res.users', 'tk_reorder_company_mail_user_rel', 'company_id', 'user_id', string="Send the Plan To",
        help="Leave empty to send it to every Reordering Planner of the company.")

    tk_reorder_todos = fields.Boolean(
        "To-dos When It Runs Out", default=True,
        help="Every night, a class A or B product that will run out before a delivery could arrive gets a to-do.")
    tk_reorder_todo_user_id = fields.Many2one(
        'res.users', "To-dos Go To", help="Leave empty to give each to-do to the product's responsible person.")

    @api.constrains('tk_reorder_service_a', 'tk_reorder_service_b', 'tk_reorder_service_c',
                    'tk_reorder_class_a', 'tk_reorder_class_b', 'tk_reorder_cover_days', 'tk_reorder_auto_limit',
                    'tk_reorder_budget', 'tk_reorder_min_receipts', 'tk_reorder_lead_receipts')
    def _check_tk_reorder_levels(self):
        for company in self:
            if any(not 50 <= level < 100 for level in (company.tk_reorder_service_a, company.tk_reorder_service_b,
                                                         company.tk_reorder_service_c)):
                raise ValidationError(_("Days covered must be at least 50 % and below 100 %."))
            if not 0 < company.tk_reorder_class_a < company.tk_reorder_class_b <= 100:
                raise ValidationError(_("The class A share must be above 0 and below the class B share (at most 100 %)."))
            if company.tk_reorder_budget < 0 or company.tk_reorder_min_receipts < 1 \
                    or company.tk_reorder_lead_receipts < company.tk_reorder_min_receipts:
                raise ValidationError(_("The budget cannot be negative, and the receipts used must be at least the "
                                        "receipts needed (at least 1)."))
            if company.tk_reorder_cover_days < 1 or company.tk_reorder_auto_limit < 0:
                raise ValidationError(_("Days each order covers must be at least 1, and the approval limit cannot be "
                                        "negative."))

    @api.constrains('tk_reorder_history_months', 'tk_reorder_spike_factor', 'tk_reorder_spike_min_days',
                    'tk_reorder_spread_days')
    def _check_tk_reorder_settings(self):
        for company in self:
            if not 3 <= company.tk_reorder_history_months <= 60:
                raise ValidationError(_("Months of history must be between 3 and 60."))
            if company.tk_reorder_spike_factor < 2:
                raise ValidationError(_("The one-off order limit must be at least 2 usual days."))
            if company.tk_reorder_spike_min_days < 3:
                raise ValidationError(_("At least 3 selling days are needed before a day can be called one-off."))
            if not 1 <= company.tk_reorder_spread_days <= 365:
                raise ValidationError(_("First sales are spread over 1 to 365 days."))
