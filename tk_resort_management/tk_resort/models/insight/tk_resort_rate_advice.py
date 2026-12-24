# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Rate advisor, built in: no service, no key.

For every night of the coming months and every unit type, the forecast occupancy is set against the property's
target. Above the target the price goes up, more when the nights are already sold; well below it, and only close to
the night and when the forecast stands on enough history, it comes down. The price is always measured from the plan's default price (so the same demand gives the
same advice, night after night), moves at most one step from today's price, never against demand, and stays
between the unit type's floor and ceiling. Derived plans follow their base plan by themselves."""
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date

FLOOR = 0.7         # without a floor on the unit type: 70% of the default price
CEILING = 1.6       # without a ceiling: 160%
RISE = 1.5          # % of price per point of forecast occupancy above the target
PROVEN = 5.0        # % more when what is already booked reaches the target
SLACK = 20.0        # points below the target before a price comes down
DROP = 1.0          # % of price per point below that
LAST_MINUTE = 45    # prices come down only this close to the night
MIN_CHANGE = 2.0    # % below which no advice is given


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_advice_plan_id = fields.Many2one(
        'tk.resort.rate.plan', string='Plan the Advisor Prices',
        domain="[('property_id', '=', id), ('plan_type', '=', 'base'), ('tk_internal', '=', False)]",
        help="The base plan whose prices the rate advisor suggests; plans derived from it follow. Empty: the first "
             "base plan of the property.")
    tk_advice_target = fields.Float(string='Target Occupancy (%)', default=85.0,
                                    help="Above this forecast occupancy, the advisor raises prices.")
    tk_advice_step = fields.Float(string='Largest Change (%)', default=15.0,
                                  help="The most a price moves in one advice, up or down.")
    tk_advice_days = fields.Integer(string='Advise Nights Ahead', default=120)
    tk_advice_auto = fields.Boolean(
        string='Apply Advice Every Night',
        help="Autopilot: every night the advice is applied by itself, between the floors and ceilings of the unit "
             "types. You can still change any price by hand.")

    def _tk_advice_plan(self):
        self.ensure_one()
        return self.tk_advice_plan_id or self.env['tk.resort.rate.plan'].sudo().search(
            [('property_id', '=', self.id), ('plan_type', '=', 'base'), ('tk_internal', '=', False)],
            order='sequence, id', limit=1)


class TkResortUnitType(models.Model):
    _inherit = 'tk.resort.unit.type'

    tk_currency_id = fields.Many2one(related='property_id.currency_id', string='Currency')
    tk_rate_floor = fields.Monetary(
        string='Lowest Price', currency_field='tk_currency_id',
        help="The rate advisor never suggests less. Empty: 70% of the default price.")
    tk_rate_ceiling = fields.Monetary(
        string='Highest Price', currency_field='tk_currency_id',
        help="The rate advisor never suggests more. Empty: 160% of the default price.")


class TkResortForecast(models.Model):
    _inherit = 'tk.resort.forecast'

    @api.model
    def _tk_nightly(self, prop):
        super()._tk_nightly(prop)
        self.env['tk.resort.rate.advice']._tk_advise_and_apply(prop)


class TkResortRateAdvice(models.Model):
    """A suggested price for one night of one unit type."""
    _name = 'tk.resort.rate.advice'
    _description = 'Rate Advice'
    _order = 'date, unit_type_id'

    property_id = fields.Many2one('tk.resort.property', required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='property_id.company_id', store=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Rate Plan', required=True, ondelete='cascade')
    unit_type_id = fields.Many2one('tk.resort.unit.type', required=True, index=True, ondelete='cascade')
    date = fields.Date(string='Night', required=True, index=True)
    weekday = fields.Char(compute='_compute_weekday')
    lead = fields.Integer(string='Days Ahead')
    occupancy = fields.Float(string='Forecast (%)', digits=(16, 1))
    otb_occupancy = fields.Float(string='Booked (%)', digits=(16, 1))
    price = fields.Monetary(string='Price Now')
    suggested = fields.Monetary(string='Suggested Price')
    change = fields.Float(string='Change (%)', digits=(16, 1))
    reason = fields.Char()
    holiday = fields.Char()
    state = fields.Selection([('new', 'To Review'), ('applied', 'Applied'), ('dismissed', 'Dismissed')],
                             default='new', required=True, index=True)
    decided_by = fields.Many2one('res.users', string='Decided By')
    decided_on = fields.Datetime()

    @api.depends('date')
    def _compute_weekday(self):
        for advice in self:
            advice.weekday = format_date(self.env, advice.date, date_format='EEE') if advice.date else False

    # ------------------------------------------------------------------ the advice

    @api.model
    def _tk_suggest(self, prop, row, price, reference, floor, ceiling, round_price):
        """(suggested price, change %, reason) for one forecast row, or None when the price is right."""
        target, step = prop.tk_advice_target, prop.tk_advice_step / 100.0
        gap = row.occupancy - target
        if gap > 0:
            demand = gap * RISE + (PROVEN if row.otb_occupancy >= target else 0.0)
        elif gap < -SLACK and row.lead <= LAST_MINUTE and row.confidence != 'low':
            # never cut a price on a guess: a forecast with little history only raises prices
            demand = (gap + SLACK) * DROP
        else:
            return None
        if row.confidence == 'low':
            demand /= 2
        wanted = min(max(reference * (1 + demand / 100.0), floor), ceiling)
        if demand > 0:
            # never against demand, one step at a time
            wanted = min(wanted, price * (1 + step))
            if wanted <= price:
                return None
        else:
            wanted = max(wanted, price * (1 - step))
            if wanted >= price:
                return None
        wanted = round_price(wanted)
        change = 100.0 * (wanted - price) / price if price else 0.0
        if abs(change) < MIN_CHANGE:
            return None
        parts = [self.env._("Forecast %(forecast)s%% against a target of %(target)s%%",
                            forecast=round(row.occupancy), target=round(target))]
        if row.otb_occupancy >= target:
            parts.append(self.env._("%(booked)s%% already booked", booked=round(row.otb_occupancy)))
        elif demand < 0:
            parts.append(self.env._("tonight") if row.lead <= 0 else self.env._("tomorrow") if row.lead == 1
                         else self.env._("%(days)s days to go", days=row.lead))
        if row.holiday:
            parts.append(row.holiday)
        if wanted in (round_price(floor), round_price(ceiling)):
            parts.append(self.env._("at the floor") if demand < 0 else self.env._("at the ceiling"))
        return wanted, round(change, 1), ' · '.join(parts)

    @api.model
    def _tk_advise(self, prop):
        """Suggest the prices of the property's coming nights from its stored forecast; returns the new advice."""
        plan = prop._tk_advice_plan()
        self.sudo().search([('property_id', '=', prop.id), ('state', '=', 'new')]).unlink()
        if not plan or not prop.business_date:
            return self.browse()
        today = prop.business_date
        rows = self.env['tk.resort.forecast'].sudo().search([
            ('property_id', '=', prop.id), ('unit_type_id', '!=', False),
            ('date', '>=', today), ('date', '<', today + timedelta(days=prop.tk_advice_days or 120))])
        dismissed = {(a.unit_type_id.id, a.date, a.suggested) for a in self.sudo().search([
            ('property_id', '=', prop.id), ('state', '=', 'dismissed'), ('date', '>=', today)])}
        values = []
        for unit_type in rows.unit_type_id:
            if not plan._tk_sells(unit_type):
                continue
            nights = rows.filtered(lambda r: r.unit_type_id == unit_type)
            prices = plan._tk_prices(unit_type, nights.mapped('date'))
            default = plan.price_ids.filtered(lambda line: line.unit_type_id == unit_type)[:1].price
            for row in nights:
                price = prices.get(row.date, (0.0,))[0]
                reference = default or price
                if not price or not reference:
                    continue
                floor = unit_type.tk_rate_floor or reference * FLOOR
                ceiling = max(unit_type.tk_rate_ceiling or reference * CEILING, floor)
                advice = self._tk_suggest(prop, row, price, reference, floor, ceiling, plan._tk_round)
                if not advice or (unit_type.id, row.date, advice[0]) in dismissed:
                    continue
                suggested, change, reason = advice
                values.append({
                    'property_id': prop.id, 'rate_plan_id': plan.id, 'unit_type_id': unit_type.id, 'date': row.date,
                    'lead': row.lead, 'occupancy': row.occupancy, 'otb_occupancy': row.otb_occupancy, 'price': price,
                    'suggested': suggested, 'change': change, 'reason': reason, 'holiday': row.holiday,
                })
        return self.sudo().create(values)

    @api.model
    def _tk_advise_and_apply(self, prop):
        """After the forecast: advise, and apply where the property runs on autopilot."""
        advice = self._tk_advise(prop)
        if prop.tk_advice_auto and advice:
            advice.sudo()._tk_apply()
        return advice

    # ------------------------------------------------------------------ decisions

    def _tk_apply(self):
        Rate = self.env['tk.resort.rate'].sudo()
        for advice in self.filtered(lambda a: a.state == 'new'):
            plan = advice.rate_plan_id
            rate = Rate.search([('rate_plan_id', '=', plan.id), ('unit_type_id', '=', advice.unit_type_id.id),
                                ('date', '=', advice.date)])
            if rate:
                rate.price = advice.suggested
            else:
                default = plan.price_ids.filtered(lambda line: line.unit_type_id == advice.unit_type_id)[:1]
                Rate.create({'rate_plan_id': plan.id, 'unit_type_id': advice.unit_type_id.id, 'date': advice.date,
                             'price': advice.suggested, 'extra_adult_price': default.extra_adult_price,
                             'extra_child_price': default.extra_child_price})
        self.write({'state': 'applied', 'decided_by': self.env.uid, 'decided_on': fields.Datetime.now()})

    def _tk_check_revenue(self):
        if not self.env.user.has_group('tk_resort.group_tk_resort_revenue'):
            raise UserError(self.env._("Only revenue managers change rates."))

    def action_apply(self):
        self._tk_check_revenue()
        self.filtered(lambda a: a.state == 'new')._tk_apply()
        return True

    def action_dismiss(self):
        self._tk_check_revenue()
        self.filtered(lambda a: a.state == 'new').sudo().write(
            {'state': 'dismissed', 'decided_by': self.env.uid, 'decided_on': fields.Datetime.now()})
        return True

    def action_advise(self):
        self._tk_check_revenue()
        for prop in self.env['tk.resort.property'].search([]):
            self._tk_advise_and_apply(prop)
        return {'type': 'ir.actions.client', 'tag': 'soft_reload'}
