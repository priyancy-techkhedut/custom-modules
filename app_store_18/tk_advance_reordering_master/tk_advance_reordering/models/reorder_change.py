# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Every change of order levels, with who decided and an undo; the guesses kept to check them later; the rule's mode."""
from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .reorder_levels import METHOD_LABELS, changed_level


class TkReorderChange(models.Model):
    _name = 'tk.reorder.change'
    _description = "Change of order levels"
    _order = 'create_date desc, id desc'

    profile_id = fields.Many2one('tk.reorder.profile', required=True, index=True, ondelete='cascade')
    product_id = fields.Many2one(related='profile_id.product_id', store=True)
    warehouse_id = fields.Many2one(related='profile_id.warehouse_id', store=True)
    company_id = fields.Many2one(related='profile_id.company_id', store=True, index=True)
    abc_class = fields.Selection(related='profile_id.abc_class')
    orderpoint_id = fields.Many2one('stock.warehouse.orderpoint', "Reordering Rule", readonly=True,
                                    ondelete='set null')
    old_min = fields.Float("Ordered At", digits='Product Unit', readonly=True)
    old_max = fields.Float("Filled Up To", digits='Product Unit', readonly=True)
    new_min = fields.Float("Order At", digits='Product Unit', readonly=True)
    new_max = fields.Float("Fill Up To", digits='Product Unit', readonly=True)
    change_pct = fields.Integer("Change (%)", compute='_compute_change_pct', store=True)
    state = fields.Selection([('waiting', "Waiting"), ('applied', "Applied"), ('rejected', "Rejected"),
                              ('undone', "Undone")], default='waiting', required=True, readonly=True, index=True)
    auto = fields.Boolean("Made by the Nightly Run", readonly=True)
    note = fields.Char("Why", readonly=True)
    decided_by = fields.Many2one('res.users', "Decided By", readonly=True)
    decided_on = fields.Datetime("Decided On", readonly=True)

    @api.depends('old_min', 'old_max', 'new_min', 'new_max')
    def _compute_change_pct(self):
        for change in self:
            base = max(change.old_max, change.old_min, 1.0)
            change.change_pct = round(max(abs(change.new_min - change.old_min),
                                          abs(change.new_max - change.old_max)) / base * 100)

    def _tk_apply(self):
        """Write the new levels on the rule (a new rule if the product has none)."""
        for change in self:
            # sudo: rules are Inventory-admin only; callers checked the role, the levels are the server's own
            # suggestion for a profile the user can read, and the company comes from that profile
            profile, rule = change.profile_id, change.profile_id.orderpoint_id.sudo()
            vals = {'product_min_qty': change.new_min, 'product_max_qty': change.new_max}
            if rule:
                rule.write(vals)
            else:
                rule = self.env['stock.warehouse.orderpoint'].sudo().create({
                    **vals, 'product_id': profile.product_id.id, 'warehouse_id': profile.warehouse_id.id,
                    'location_id': profile.warehouse_id.lot_stock_id.id, 'company_id': profile.company_id.id,
                    'tk_mode': 'forecast'})
            change.sudo().write({'state': 'applied', 'orderpoint_id': rule.id, 'decided_by': self.env.uid,
                                 'decided_on': fields.Datetime.now()})

    def _check_manager(self):
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_manager'):
            raise UserError(_("Only a Reordering Manager can decide on changes waiting for review."))

    def action_approve(self):
        self._check_manager()
        self.filtered(lambda c: c.state == 'waiting')._tk_apply()
        return True

    def action_reject(self):
        self._check_manager()
        self.filtered(lambda c: c.state == 'waiting').write(
            {'state': 'rejected', 'decided_by': self.env.uid, 'decided_on': fields.Datetime.now()})
        return True

    def action_undo(self):
        """Put the levels from before this change back, if nobody changed the rule since."""
        self._check_manager()
        for change in self.filtered(lambda c: c.state == 'applied'):
            rule = change.orderpoint_id
            if not rule or changed_level(rule.product_min_qty, change.new_min) \
                    or changed_level(rule.product_max_qty, change.new_max):
                raise UserError(_("%(rule)s was changed again after this change. Undo the later change first.",
                                  rule=change.profile_id.display_name))
            rule.sudo().write({'product_min_qty': change.old_min, 'product_max_qty': change.old_max})  # role checked
            change.write({'state': 'undone', 'decided_by': self.env.uid, 'decided_on': fields.Datetime.now()})
        return True


class TkReorderSnapshot(models.Model):
    """The guess for a month, kept from before the month started, to compare with what really sold."""
    _name = 'tk.reorder.snapshot'
    _description = "Guess kept for a month"
    _order = 'month desc'

    profile_id = fields.Many2one('tk.reorder.profile', required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='profile_id.company_id', store=True, index=True)
    product_id = fields.Many2one(related='profile_id.product_id', store=True)
    warehouse_id = fields.Many2one(related='profile_id.warehouse_id', store=True)
    month = fields.Date("Month", required=True)
    month_label = fields.Char("Month Name", compute='_compute_month_label', store=True)
    method = fields.Selection(METHOD_LABELS, "Way of Guessing")
    guess_qty = fields.Float("Guessed", digits='Product Unit')
    real_qty = fields.Float("Real Demand", digits='Product Unit')
    done = fields.Boolean("Month Over")
    accuracy = fields.Float("Closeness (%)", aggregator='avg', digits=(16, 0))

    _sql_constraints = [('profile_month_unique', 'UNIQUE (profile_id, month)', "One guess per month.")]

    @api.depends('month')
    def _compute_month_label(self):
        from odoo.tools import format_date
        for snap in self:
            snap.month_label = format_date(self.env, snap.month, date_format='MMM y') if snap.month else False

    @api.model
    def _tk_keep(self, profiles, results):
        """Keep next month's guess once (never overwritten), and score the months that are over."""
        today = fields.Date.context_today(self)
        this_month = today.replace(day=1)
        existing, open_by_profile = {}, defaultdict(list)
        for snap in self.search([('profile_id', 'in', profiles.ids)]):
            existing[snap.profile_id.id, snap.month] = snap
            if not snap.done:
                open_by_profile[snap.profile_id.id].append(snap)
        new = []
        for profile in profiles:
            future = [(fields.Date.to_date(m), q) for m, q in (profile.forecast or [])]
            ahead = [(m, q) for m, q in future if m > this_month][:1]
            for month, qty in ahead:
                if (profile.id, month) not in existing:
                    new.append({'profile_id': profile.id, 'month': month, 'method': profile.method,
                                'guess_qty': qty})
            real = {r['month']: r['clean'] for r in results[profile.id]['months']}
            for snap in open_by_profile[profile.id]:
                month = snap.month
                if month < this_month and month in real:
                    actual = real[month]
                    miss = abs(actual - snap.guess_qty) / actual if actual else (0.0 if not snap.guess_qty else 1.0)
                    snap.write({'real_qty': actual, 'done': True, 'accuracy': max(0.0, 1 - miss) * 100})
        self.create(new)


class StockWarehouseOrderpoint(models.Model):
    _inherit = 'stock.warehouse.orderpoint'

    tk_mode = fields.Selection([('odoo', "Odoo's own levels"), ('try', "Compare only"), ('forecast', "The forecast")],
                               string="Follows", default='odoo', required=True,
                               help="Odoo's own levels: nothing changes. Compare only: the app shows its levels next "
                                    "to Odoo's. The forecast: the app sets the levels every night (big changes wait "
                                    "for a manager).")
    tk_profile_id = fields.Many2one('tk.reorder.profile', compute='_compute_tk_profile', string="Demand")
    tk_suggested_min = fields.Float("Suggested Order At", compute='_compute_tk_profile', digits='Product Unit')
    tk_suggested_max = fields.Float("Suggested Fill Up To", compute='_compute_tk_profile', digits='Product Unit')
    tk_method = fields.Selection(METHOD_LABELS, "Way of Guessing", compute='_compute_tk_profile')
    tk_abc_class = fields.Selection([('A', "A"), ('B', "B"), ('C', "C")], "Class", compute='_compute_tk_profile')

    def _compute_tk_profile(self):
        profiles = self.env['tk.reorder.profile'].search([('product_id', 'in', self.product_id.ids),
                                                          ('warehouse_id', 'in', self.warehouse_id.ids)])
        by_key = {(p.product_id.id, p.warehouse_id.id): p for p in profiles}
        for rule in self:
            profile = by_key.get((rule.product_id.id, rule.warehouse_id.id), profiles.browse())
            rule.tk_profile_id = profile
            rule.tk_suggested_min, rule.tk_suggested_max = profile.suggested_min, profile.suggested_max
            rule.tk_method, rule.tk_abc_class = profile.method, profile.abc_class

    def _tk_set_mode(self, mode):
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can choose what a rule follows."))
        self.sudo().write({'tk_mode': mode})  # sudo: rules are Inventory-admin only; only this field is written

    def action_tk_follow_forecast(self):
        self._tk_set_mode('forecast')
        self.tk_profile_id._tk_propose(auto=False)
        return True

    def action_tk_compare(self):
        self._tk_set_mode('try')
        return True

    def action_tk_keep_odoo(self):
        self._tk_set_mode('odoo')
        return True

    def _tk_reorder_user_only(self):
        """A Reordering user without Odoo's Inventory administrator right: Odoo keeps ordering from a rule and its
        Replenishment Information to Inventory administrators, the app lets every Reordering user use them."""
        user = self.env.user
        return not self.env.su and user.has_group('tk_advance_reordering.group_tk_reorder_user') \
            and not user.has_group('stock.group_stock_manager')

    def action_replenish(self):
        # sudo keeps the user as the one who ordered; the rule's levels stay read-only for them
        rules = self.sudo() if self._tk_reorder_user_only() else self
        result = super(StockWarehouseOrderpoint, rules).action_replenish()
        rules.exists()._tk_after_order()
        return result

    def _tk_after_order(self):
        """The ordered products leave the Purchase Planner and Today at once, not after the nightly run."""
        Profile = self.env['tk.reorder.profile'].sudo()
        for company, rules in self.grouped('company_id').items():
            Profile.with_company(company)._recompute(company, products=rules.product_id)
