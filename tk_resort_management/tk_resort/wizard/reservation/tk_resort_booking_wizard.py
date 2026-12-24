# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class TkResortBookingWizard(models.TransientModel):
    """Search what can be sold for some dates and guests, then book it in one click."""
    _name = 'tk.resort.booking.wizard'
    _description = 'New Booking'

    reservation_id = fields.Many2one('tk.resort.reservation', string='Add To', readonly=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    all_properties = fields.Boolean(string='All Properties',
                                    help="Central reservations: what every property can sell for these dates.")
    currency_id = fields.Many2one(related='property_id.currency_id')
    partner_id = fields.Many2one('res.partner', string='Guest')
    date_from = fields.Date(string='Arrival', required=True,
                            default=lambda self: self.env['tk.resort.property']._tk_default_property().business_date
                            or fields.Date.context_today(self))
    date_to = fields.Date(string='Departure', required=True,
                          default=lambda self: (self.env['tk.resort.property']._tk_default_property().business_date
                                                or fields.Date.context_today(self)) + timedelta(days=1))
    nights = fields.Integer(compute='_compute_nights')
    nights_label = fields.Char(compute='_compute_nights')
    adults = fields.Integer(default=2, required=True)
    children = fields.Integer(default=0, required=True)
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Rate Plan',
                                   domain="[('property_id', '=', property_id)]", help="Empty: every plan.")
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type',
                                   domain="[('property_id', '=', property_id)]", help="Empty: every unit type.")
    free_unit_ids = fields.Many2many('tk.resort.unit', compute='_compute_free_unit_ids', string='Free Units')
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', domain="[('id', 'in', free_unit_ids)]",
                              help="A unit free for these dates: the options are its type's, and it is the one booked.")
    source_id = fields.Many2one('tk.resort.booking.source', string='Source',
                                default=lambda self: self.env.ref('tk_resort.booking_source_direct',
                                                                  raise_if_not_found=False))
    group_id = fields.Many2one('tk.resort.group', string='Group',
                               domain="[('property_id', '=', property_id), ('state', '!=', 'cancelled')]")
    override_restrictions = fields.Boolean(groups='tk_resort.group_tk_resort_revenue',
                                           help="Also offer what minimum stays, closures and stop-sells forbid.")
    option_ids = fields.One2many('tk.resort.booking.wizard.option', 'wizard_id', string='Options',
                                 compute='_compute_option_ids', store=True, readonly=False)
    bookable_count = fields.Integer(compute='_compute_bookable_count')

    @api.depends('date_from', 'date_to')
    def _compute_nights(self):
        for wizard in self:
            wizard.nights = (wizard.date_to - wizard.date_from).days if wizard.date_from and wizard.date_to else 0
            wizard.nights_label = self.env._("1 night") if wizard.nights == 1 else \
                self.env._("%(nights)s nights", nights=wizard.nights)

    @api.depends('option_ids.bookable')
    def _compute_bookable_count(self):
        for wizard in self:
            wizard.bookable_count = len(wizard.option_ids.filtered('bookable'))

    @api.depends('property_id', 'unit_type_id', 'date_from', 'date_to')
    def _compute_free_unit_ids(self):
        Availability = self.env['tk.resort.availability']
        for wizard in self:
            units = self.env['tk.resort.unit']
            if wizard.property_id and wizard.date_from and wizard.date_to and wizard.date_to > wizard.date_from:
                types = wizard.unit_type_id or self.env['tk.resort.unit.type'].search(
                    [('property_id', '=', wizard.property_id.id)])
                for unit_type in types:
                    units |= Availability._tk_free_units(unit_type, wizard.date_from, wizard.date_to)
            wizard.free_unit_ids = units

    @api.onchange('unit_id')
    def _onchange_unit_id(self):
        if self.unit_id:
            self.unit_type_id = self.unit_id.unit_type_id

    @api.onchange('date_from')
    def _onchange_date_from(self):
        if self.date_from and (not self.date_to or self.date_to <= self.date_from):
            self.date_to = self.date_from + timedelta(days=1)

    @api.depends('property_id', 'all_properties', 'date_from', 'date_to', 'adults', 'children', 'rate_plan_id',
                 'unit_type_id')
    def _compute_option_ids(self):
        Pricing = self.env['tk.resort.pricing']
        Availability = self.env['tk.resort.availability']
        override = self.env.user.has_group('tk_resort.group_tk_resort_revenue')
        for wizard in self:
            commands = [Command.clear()]
            central = wizard.all_properties and not wizard.reservation_id
            if (wizard.property_id or central) and wizard.date_from and wizard.date_to and wizard.date_to > wizard.date_from:
                where = [] if central else [('property_id', '=', wizard.property_id.id)]
                types = wizard.unit_type_id if wizard.unit_type_id and not central else \
                    self.env['tk.resort.unit.type'].search(where, order='property_id, sequence, id')
                plans = wizard.rate_plan_id if wizard.rate_plan_id and not central else \
                    self.env['tk.resort.rate.plan'].search(where + [('tk_internal', '=', False)])
                free = Availability._tk_free(types, wizard.date_from, wizard.date_to)
                for unit_type in types:
                    free_units = min(free.get(unit_type.id) or [0])
                    for plan in plans.filtered(lambda plan: plan._tk_sells(unit_type)):
                        date_to = wizard.date_to
                        if unit_type.booking_mode == 'day':
                            date_to = wizard.date_from + timedelta(days=1)
                        quote = Pricing._tk_quote(plan, unit_type, wizard.date_from, date_to,
                                                  wizard.adults, wizard.children)
                        blocking = quote['hard_reasons'] if override and wizard.sudo().override_restrictions \
                            else quote['reasons']
                        reasons = list(blocking)
                        if free_units <= 0:
                            reasons.insert(0, self.env._("Sold out."))
                        nights = len(quote['nights']) or 1
                        commands.append(Command.create({
                            'sort_key': (0 if not reasons else 100000) + len(commands),
                            'property_id': unit_type.property_id.id,
                            'unit_type_id': unit_type.id,
                            'rate_plan_id': plan.id,
                            'date_to': date_to,
                            'free': max(free_units, 0),
                            'room_total': quote['room_total'],
                            'tourist_tax': quote['tourist_tax'],
                            'total': quote['total'],
                            'avg_night': quote['room_total'] / nights,
                            'bookable': not reasons,
                            'reason': '\n'.join(reasons),
                        }))
            wizard.option_ids = commands

    def _tk_book(self, state):
        self.ensure_one()
        if self.unit_id:
            # the unit chosen at the top: on the option of its type booked (or the only bookable one)
            options = self.option_ids.filtered(lambda option: option.unit_type_id == self.unit_id.unit_type_id)
            target = options.filtered(lambda option: option.quantity > 0 or option.unit_ids)[:1]
            if not target and len(options.filtered('bookable')) == 1:
                target = options.filtered('bookable')
            if not target:
                raise UserError(self.env._("Choose the rate plan of %(unit)s: type 1 in Book on its line.",
                                           unit=self.unit_id.name))
            if self.unit_id not in target.unit_ids:
                target.unit_ids = self.unit_id | target.unit_ids
        for option in self.option_ids.filtered(lambda option: len(option.unit_ids) > option.quantity):
            option.quantity = len(option.unit_ids)
        chosen = self.option_ids.filtered(lambda option: option.quantity > 0)
        if not chosen:
            raise UserError(self.env._("Choose how many units to book on at least one line."))
        for option in chosen:
            if not option.bookable:
                raise UserError(self.env._("%(type)s on %(plan)s cannot be booked:\n%(reason)s",
                                           type=option.unit_type_id.name, plan=option.rate_plan_id.name,
                                           reason=option.reason))
            if option.quantity > option.free:
                raise UserError(self.env._("Only %(free)s %(type)s left for these dates.", free=option.free,
                                           type=option.unit_type_id.name))
            taken = option.unit_ids - option.free_unit_ids
            if taken:
                raise UserError(self.env._("%(units)s is not free for these dates.",
                                           units=', '.join(taken.mapped('name'))))
        properties = chosen.unit_type_id.property_id
        if len(properties) > 1:
            raise UserError(self.env._("A reservation is for one property: book %(names)s separately.",
                                       names=', '.join(properties.mapped('name'))))
        reservation = self.reservation_id
        if reservation and reservation.property_id != properties:
            raise UserError(self.env._("%(reservation)s is at %(property)s.", reservation=reservation.name,
                                       property=reservation.property_id.name))
        if not reservation:
            if not self.partner_id:
                raise UserError(self.env._("Choose the guest."))
            vals = {
                'property_id': properties.id,
                'partner_id': self.partner_id.id,
                'source_id': self.source_id.id,
                'group_id': self.group_id.id,
                'rate_plan_id': chosen[0].rate_plan_id.id,
            }
            if self.env.user.has_group('tk_resort.group_tk_resort_revenue') and self.sudo().override_restrictions:
                vals['override_restrictions'] = True
            reservation = self.env['tk.resort.reservation'].create(vals)
        self.env['tk.resort.reservation.line'].create([
            {
                'reservation_id': reservation.id,
                'unit_type_id': option.unit_type_id.id,
                'unit_id': option.unit_ids[i].id if i < len(option.unit_ids) else False,
                'rate_plan_id': option.rate_plan_id.id,
                'date_from': self.date_from,
                'date_to': option.date_to,
                'adults': self.adults,
                'children': self.children,
            }
            for option in chosen for i in range(option.quantity)
        ])
        if state == 'hold' and reservation.state == 'draft':
            reservation.action_hold()
        elif state == 'confirmed' and reservation.state in ('draft', 'hold'):
            reservation.action_confirm()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'tk.resort.reservation',
            'res_id': reservation.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_book_quote(self):
        return self._tk_book('draft')

    def action_book_hold(self):
        return self._tk_book('hold')

    def action_book_confirm(self):
        return self._tk_book('confirmed')


class TkResortBookingWizardOption(models.TransientModel):
    _name = 'tk.resort.booking.wizard.option'
    _description = 'Booking Option'
    _order = 'sort_key, id'

    wizard_id = fields.Many2one('tk.resort.booking.wizard', required=True, ondelete='cascade')
    property_id = fields.Many2one('tk.resort.property', string='Property', readonly=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', readonly=True)
    sort_key = fields.Integer(readonly=True, help="Bookable options first, then by unit type and plan.")
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Rate Plan', readonly=True)
    date_to = fields.Date(readonly=True)
    free = fields.Integer(readonly=True)
    avg_night = fields.Monetary(string='Per Night', readonly=True)
    room_total = fields.Monetary(string='Accommodation', readonly=True)
    tourist_tax = fields.Monetary(readonly=True)
    total = fields.Monetary(readonly=True)
    bookable = fields.Boolean(readonly=True)
    reason = fields.Text(string='Why Not', readonly=True)
    quantity = fields.Integer(string='Book', default=0)
    # what the room cards show (static/src/reservation/booking)
    bed_setup = fields.Char(related='unit_type_id.bed_setup')
    max_occupancy = fields.Integer(related='unit_type_id.max_occupancy')
    type_description = fields.Text(related='unit_type_id.short_description')
    has_photo = fields.Boolean(compute='_compute_has_photo')
    plan_description = fields.Text(related='rate_plan_id.description')
    cancel_policy = fields.Char(related='rate_plan_id.cancel_policy_id.name', string='Cancellation')
    free_unit_ids = fields.Many2many('tk.resort.unit', compute='_compute_free_unit_ids', string='Free Units')
    unit_ids = fields.Many2many('tk.resort.unit', string='Units',
                                help="The units to give now (free ones of the type for these dates). Leave empty to "
                                     "assign them later; choosing units books that many.")

    @api.depends('unit_type_id', 'date_to', 'wizard_id.date_from')
    def _compute_free_unit_ids(self):
        Availability = self.env['tk.resort.availability']
        for option in self:
            wizard = option.wizard_id
            option.free_unit_ids = Availability._tk_free_units(option.unit_type_id, wizard.date_from, option.date_to) \
                if option.unit_type_id and wizard.date_from and option.date_to else False

    @api.depends('unit_type_id')
    def _compute_has_photo(self):
        for option in self:
            option.has_photo = bool(option.unit_type_id.image_128)

    @api.onchange('unit_ids')
    def _onchange_unit_ids(self):
        if len(self.unit_ids) > self.quantity:
            self.quantity = len(self.unit_ids)
