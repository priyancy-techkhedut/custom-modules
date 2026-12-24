# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Print the Reordering Report: pick the warehouses and the sections, get one PDF for the owner."""
from collections import Counter, defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date, formatLang

from ..models.reorder_levels import METHOD_LABELS, REASONS

SECTIONS = [
    ('show_order', "What to order now"), ('show_soon', "Will run out before delivery"),
    ('show_plan', "Purchase plan by vendor"), ('show_move', "Move before buying"),
    ('show_over', "Too much stock"), ('show_review', "Order levels waiting for approval"),
    ('show_quality', "How good the guesses were"), ('show_how', "How these numbers were made"),
]


class TkReorderReportWizard(models.TransientModel):
    _name = 'tk.reorder.report.wizard'
    _description = "Print the Reordering Report"

    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True)
    warehouse_ids = fields.Many2many('stock.warehouse', string="Warehouses",
                                     domain="[('company_id', '=', company_id)]",
                                     help="Leave empty for every warehouse of the company.")
    show_order = fields.Boolean("What to order now", default=True)
    show_soon = fields.Boolean("Will run out before delivery", default=True)
    show_plan = fields.Boolean("Purchase plan by vendor", default=True)
    show_move = fields.Boolean("Move before buying", default=True)
    show_over = fields.Boolean("Too much stock", default=True)
    show_review = fields.Boolean("Order levels waiting for approval", default=True)
    show_quality = fields.Boolean("How good the guesses were", default=True)
    show_how = fields.Boolean("How these numbers were made", default=True)

    def action_print(self):
        self.ensure_one()
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can print the Reordering Report."))
        if not any(self[name] for name, _label in SECTIONS):
            raise UserError(_("Tick at least one section."))
        return self.env.ref('tk_advance_reordering.action_report_reordering').report_action(self)

    def _report_data(self):
        """Every figure of the report, already formatted (money in the company currency)."""
        self.ensure_one()
        _ = self.env._  # the user's language, also inside the small helpers below
        company = self.company_id
        currency = company.currency_id
        money = lambda value: formatLang(self.env, value, currency_obj=currency)
        qty = lambda value: formatLang(self.env, value, digits=0)
        Profile = self.env['tk.reorder.profile'].with_company(company)
        domain = [('company_id', '=', company.id)]
        if self.warehouse_ids:
            domain.append(('warehouse_id', 'in', self.warehouse_ids.ids))
        profiles = Profile.search(domain)
        reasons, methods = dict(REASONS), dict(METHOD_LABELS)

        def line(p):
            return {'product': p.product_id.display_name, 'warehouse': p.warehouse_id.name,
                    'why': reasons.get(p.reason, ''), 'words': p.why or '', 'class': p.abc_class or 'C',
                    'lasts': _("Months") if p.days_left >= 365 else _("%s days", p.days_left),
                    'lead': _("%s days", p.lead_days), 'qty': qty(p.suggested_qty), 'unit': p.uom_id.name,
                    'value': money(p.suggested_value), 'vendor': p.vendor_id.name or _("No vendor"),
                    'runs_out': p.runs_out_first}

        order = profiles.filtered('need_order').sorted('urgency')
        soon = profiles.filtered('runs_out_first').sorted('urgency')
        moves = profiles.filtered(lambda p: p.move_qty > 0)
        over = profiles.filtered('too_much').sorted(lambda p: -p.excess_value)
        waiting = self.env['tk.reorder.change'].search([('state', '=', 'waiting'), ('profile_id', 'in', profiles.ids)])
        planned = profiles.filtered(lambda p: p.method)

        plan = []
        for vendor, group in order.grouped('vendor_id').items():
            total = sum(group.mapped('suggested_value'))
            minimum = vendor.tk_min_order_value if vendor else 0.0
            plan.append({
                'vendor': vendor.name or _("No vendor"), 'lines': len(group), 'total': money(total),
                'minimum': money(minimum) if minimum else '—',
                'reached': (total >= minimum) if minimum else None,
                'days': (_("%(promised)s promised · %(real)s real", promised=round(vendor.tk_promised_days),
                           real=round(vendor.tk_real_days)) if vendor.tk_receipts else
                         _("%s promised", max(group.mapped('promised_days'))) if vendor else '—'),
                'on_time': f"{round(vendor.tk_on_time_pct)} %" if vendor.tk_receipts else '—',
                'order_days': vendor.tk_order_days_text if vendor else '',
                'tip': next((p.price_tip for p in group if p.price_tip), ''),
                'sort': total})
        plan.sort(key=lambda v: -v['sort'])

        by_method = defaultdict(list)
        for p in planned.filtered(lambda p: p.method != 'new'):
            by_method[p.method].append(p.accuracy)
        quality = [{'method': methods[m], 'products': len(v), 'close': f"{round(sum(v) / len(v))} %"}
                   for m, v in sorted(by_method.items(), key=lambda item: -len(item[1]))]
        grid = Counter((p.abc_class or 'C', p.xyz_class or 'Z') for p in planned)
        class_a = planned.filtered(lambda p: p.abc_class == 'A' and p.method != 'new')
        snapshots = self.env['tk.reorder.snapshot'].search([('profile_id', 'in', profiles.ids), ('done', '=', True)])

        settings = [
            (_("Sales history read"), _("%s months", company.tk_reorder_history_months)),
            (_("One-off order"), _("a day selling more than %s usual days", formatLang(self.env, company.tk_reorder_spike_factor, digits=0))),
            (_("Days covered (class A / B / C)"), f"{round(company.tk_reorder_service_a)} / {round(company.tk_reorder_service_b)} / {round(company.tk_reorder_service_c)} %"),
            (_("Each order covers"), _("%s days of sales after delivery", company.tk_reorder_cover_days)),
            (_("Too much stock"), _("lasts more than %s days", company.tk_reorder_too_much_days)),
            (_("Stop buying"), _("no sale for %s days", company.tk_reorder_dead_days)),
            (_("Weekly buying budget"), money(company.tk_reorder_budget) if company.tk_reorder_budget else _("no limit")),
            (_("Changes without approval"), _("up to %s %%", round(company.tk_reorder_auto_limit))),
        ]
        glossary = [
            (_("Real demand"), _("What customers wanted: sales, plus days with an empty shelf filled with the usual "
                                 "rate, minus one-off orders and returns.")),
            (_("Order when stock falls to"), _("Sales expected while the vendor delivers, plus a buffer for days that "
                                               "sell more and deliveries that come late.")),
            (_("Fill up to"), _("The order level plus the sales of the days each order covers.")),
            (_("Delivery days"), _("Measured on the vendor's last receipts when there are enough; otherwise the "
                                   "vendor's promise.")),
            (_("Way of guessing"), _("Five ways are tried on the last 3 months; the closest one is used.")),
            (_("Class A, B, C"), _("A: the few products that make most of the money sold. C: the many small ones.")),
        ]
        today = fields.Date.context_today(self)
        return {
            'today': format_date(self.env, today, date_format='d MMM y'),
            'scope': ", ".join(self.warehouse_ids.mapped('name')) or _("All warehouses"),
            'kpis': [
                {'label': _("To order now"), 'value': money(sum(order.mapped('suggested_value'))),
                 'sub': _("%s lines", len(order)), 'tone': ''},
                {'label': _("Runs out before delivery"), 'value': str(len(soon)),
                 'sub': _("class A: %s", len(soon.filtered(lambda p: p.abc_class == 'A'))),
                 'tone': 'bad' if soon else 'good'},
                {'label': _("Money in too much stock"), 'value': money(sum(over.mapped('excess_value'))),
                 'sub': _("%s lines", len(over)), 'tone': 'warn' if over else 'good'},
                {'label': _("Guesses, class A"), 'value': (f"{round(sum(class_a.mapped('accuracy')) / len(class_a))} %"
                                                          if class_a else '—'),
                 'sub': _("closeness on the last 3 months"), 'tone': ''},
            ],
            'order': [line(p) for p in order], 'soon': [line(p) for p in soon], 'plan': plan,
            'moves': [{'product': p.product_id.display_name, 'to': p.warehouse_id.name, 'from': p.move_from_id.name,
                       'qty': qty(p.move_qty), 'unit': p.uom_id.name, 'saved': money(p.move_value)} for p in moves],
            'over': [{'product': p.product_id.display_name, 'warehouse': p.warehouse_id.name,
                      'on_hand': qty(p.on_hand), 'unit': p.uom_id.name,
                      'lasts': _("No sales") if p.reason == 'no_sale' else
                      _("Months") if p.days_left >= 365 else _("%s days", p.days_left),
                      'money': money(p.excess_value), 'why': p.why or reasons.get(p.reason, '')} for p in over],
            'waiting': [{'product': c.product_id.display_name, 'warehouse': c.warehouse_id.name,
                         'old': f"{qty(c.old_min)} / {qty(c.old_max)}", 'new': f"{qty(c.new_min)} / {qty(c.new_max)}",
                         'change': f"{c.change_pct} %", 'why': c.note or ''} for c in waiting],
            'quality': quality,
            'grid': [{'abc': abc, 'cells': [grid.get((abc, xyz), 0) for xyz in ('X', 'Y', 'Z')]} for abc in 'ABC'],
            'kept': len(snapshots),
            'kept_close': f"{round(sum(snapshots.mapped('accuracy')) / len(snapshots))} %" if snapshots else '',
            'settings': settings, 'glossary': glossary,
        }


class TkReorderReportWizardMail(models.TransientModel):
    _inherit = 'tk.reorder.report.wizard'

    mail_to = fields.Char(compute='_compute_mail_to')

    @api.depends('company_id')
    def _compute_mail_to(self):
        planners = self.env.ref('tk_advance_reordering.group_tk_reorder_planner')
        for wizard in self:
            company = wizard.company_id
            users = company.tk_reorder_mail_user_ids or planners.all_user_ids.filtered(
                lambda u: company in u.company_ids and u.email and not u.share)
            wizard.mail_to = ",".join(users.filtered('email').mapped('email_formatted'))

    @api.model
    def _cron_weekly_plan(self):
        """Monday morning: the purchase plan to the buyers, with the Reordering Report attached."""
        template = self.env.ref('tk_advance_reordering.mail_template_weekly_plan')
        for company in self.env['res.company'].search([('tk_reorder_weekly_mail', '=', True)]):
            wizard = self.with_company(company).create({'company_id': company.id})
            if wizard.mail_to:
                template.send_mail(wizard.id)
