# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

STATES = [
    ('draft', 'Quotation'),
    ('hold', 'On Hold'),
    ('confirmed', 'Confirmed'),
    ('checked_in', 'Checked In'),
    ('checked_out', 'Checked Out'),
    ('cancelled', 'Cancelled'),
    ('no_show', 'No-show'),
]
# states that take units from the availability ledger
BLOCKING_STATES = ('hold', 'confirmed', 'checked_in', 'checked_out')


class TkResortReservation(models.Model):
    _name = 'tk.resort.reservation'
    _description = 'Reservation'
    _inherit = ['rating.mixin', 'mail.activity.mixin']  # rating.mixin is mail.thread with the guests' ratings
    _order = 'date_from desc, id desc'
    _check_company_auto = True
    _rec_names_search = ['name', 'partner_id.name', 'external_ref']

    name = fields.Char(string='Reference', required=True, readonly=True, copy=False, default='/', index='trigram')
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  ondelete='restrict', check_company=True, tracking=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    partner_id = fields.Many2one('res.partner', string='Guest', required=True, index=True, tracking=True,
                                 ondelete='restrict')
    state = fields.Selection(STATES, required=True, default='draft', copy=False, index=True, tracking=True)
    source_id = fields.Many2one('tk.resort.booking.source', string='Source', ondelete='restrict',
                                default=lambda self: self.env.ref('tk_resort.booking_source_direct',
                                                                  raise_if_not_found=False))
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Rate Plan', check_company=True,
                                   domain="[('property_id', '=', property_id)]",
                                   help="Plan of the units added to this reservation.")
    group_id = fields.Many2one('tk.resort.group', string='Group', index=True, check_company=True,
                               domain="[('property_id', '=', property_id), ('state', '!=', 'cancelled')]",
                               tracking=True)
    line_ids = fields.One2many('tk.resort.reservation.line', 'reservation_id', string='Units', copy=True)
    date_from = fields.Date(string='Arrival', compute='_compute_stay', store=True, index=True)
    date_to = fields.Date(string='Departure', compute='_compute_stay', store=True, index=True)
    nights = fields.Integer(compute='_compute_stay', store=True)
    adults = fields.Integer(compute='_compute_stay', store=True)
    children = fields.Integer(compute='_compute_stay', store=True)
    unit_names = fields.Char(string='Assigned Units', compute='_compute_stay', store=True)
    amount_room = fields.Monetary(string='Accommodation', compute='_compute_amounts', store=True)
    amount_tourist_tax = fields.Monetary(string='Tourist Tax', compute='_compute_amounts', store=True)
    amount_total = fields.Monetary(string='Total', compute='_compute_amounts', store=True, tracking=True)

    hold_until = fields.Datetime(string='Held Until', copy=False, tracking=True,
                                 help="The hold ends at this time and the units are free again.")
    cancel_policy_id = fields.Many2one('tk.resort.cancel.policy', string='Cancellation Policy', ondelete='restrict',
                                       tracking=True)
    free_cancel_until = fields.Date(compute='_compute_free_cancel_until', string='Free Cancellation Until')
    cancel_fee = fields.Monetary(string='Cancellation Fee', readonly=True, copy=False, tracking=True)
    cancel_reason = fields.Text(readonly=True, copy=False)
    cancelled_on = fields.Datetime(readonly=True, copy=False)
    override_restrictions = fields.Boolean(
        groups='tk_resort.group_tk_resort_revenue', copy=False, tracking=True,
        help="Book despite minimum stays, closures and stop-sells. Capacity and prices still apply.")
    external_ref = fields.Char(string='External Reference', copy=False, index=True,
                               help="Reference of the booking at the travel agent or online channel.")
    guest_note = fields.Text(string='Special Requests')
    note = fields.Text(string='Internal Note')
    confirmation_sent_on = fields.Datetime(readonly=True, copy=False)

    _sql_constraints = [
        ('check_amounts', 'CHECK(cancel_fee >= 0)', 'A cancellation fee cannot be negative.'),
    ]

    @api.depends('name', 'partner_id.name')
    @api.depends_context('tk_show_guest')
    def _compute_display_name(self):
        """With `tk_show_guest` in the context (pickers of a stay), the guest follows the reference."""
        super()._compute_display_name()
        if self.env.context.get('tk_show_guest'):
            for reservation in self.filtered('partner_id'):
                reservation.display_name = f"{reservation.name} · {reservation.partner_id.name}"

    @api.depends('line_ids.date_from', 'line_ids.date_to', 'line_ids.adults', 'line_ids.children',
                 'line_ids.unit_id')
    def _compute_stay(self):
        for reservation in self:
            lines = reservation.line_ids.filtered(lambda line: line.date_from and line.date_to)
            reservation.date_from = min(lines.mapped('date_from')) if lines else False
            reservation.date_to = max(lines.mapped('date_to')) if lines else False
            reservation.nights = (reservation.date_to - reservation.date_from).days if lines else 0
            reservation.adults = sum(reservation.line_ids.mapped('adults'))
            reservation.children = sum(reservation.line_ids.mapped('children'))
            reservation.unit_names = ', '.join(reservation.line_ids.unit_id.mapped('name'))

    @api.depends('line_ids.amount_room', 'line_ids.tourist_tax_amount')
    def _compute_amounts(self):
        for reservation in self:
            reservation.amount_room = sum(reservation.line_ids.mapped('amount_room'))
            reservation.amount_tourist_tax = sum(reservation.line_ids.mapped('tourist_tax_amount'))
            reservation.amount_total = reservation.amount_room + reservation.amount_tourist_tax

    @api.depends('cancel_policy_id', 'date_from')
    def _compute_free_cancel_until(self):
        for reservation in self:
            policy = reservation.cancel_policy_id
            reservation.free_cancel_until = policy._tk_free_until(reservation.date_from) if policy else False

    @api.onchange('rate_plan_id')
    def _onchange_rate_plan_id(self):
        if self.rate_plan_id.cancel_policy_id:
            self.cancel_policy_id = self.rate_plan_id.cancel_policy_id

    # ------------------------------------------------------------------ ORM

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                prop = self.env['tk.resort.property'].browse(vals.get('property_id'))
                company = prop.company_id or self.env.company
                vals['name'] = self.env['ir.sequence'].with_company(company).next_by_code('tk.resort.reservation') or '/'
            if not vals.get('cancel_policy_id') and vals.get('rate_plan_id'):
                plan = self.env['tk.resort.rate.plan'].browse(vals['rate_plan_id'])
                vals['cancel_policy_id'] = plan.cancel_policy_id.id
        return super().create(vals_list)

    def write(self, vals):
        if not {'state', 'group_id'} & vals.keys():
            return super().write(vals)
        Availability = self.env['tk.resort.availability']
        lines = self.line_ids
        keys, units = Availability._tk_footprint(lines)
        res = super().write(vals)
        if 'group_id' in vals:
            lines._tk_assign_blocks()
        Availability._tk_sync(lines, keys, units)
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_only_quotes(self):
        if any(reservation.state not in ('draft', 'cancelled') for reservation in self):
            raise UserError(self.env._("Only quotations and cancelled reservations can be deleted. Cancel it first."))

    # ------------------------------------------------------------------ actions

    def _tk_check_lines(self):
        for reservation in self:
            if not reservation.line_ids:
                raise UserError(self.env._("%(reservation)s has no unit yet.", reservation=reservation.name))

    def action_hold(self):
        self._tk_check_lines()
        hours = float(self.env['ir.config_parameter'].sudo().get_param('tk_resort.hold_hours', 24))
        for reservation in self:
            if reservation.state != 'draft':
                raise UserError(self.env._("Only quotations can be put on hold."))
        self.write({'state': 'hold', 'hold_until': fields.Datetime.now() + timedelta(hours=hours)})
        return True

    def action_confirm(self):
        self._tk_check_lines()
        if any(reservation.state not in ('draft', 'hold') for reservation in self):
            raise UserError(self.env._("Only quotations and holds can be confirmed."))
        for reservation in self.filtered(lambda r: not r.cancel_policy_id):
            policy = (reservation.rate_plan_id | reservation.line_ids.rate_plan_id).cancel_policy_id[:1]
            if policy:
                reservation.cancel_policy_id = policy
        self.write({'state': 'confirmed', 'hold_until': False})
        # on at install (data); switched off in Settings, the parameter is removed. Bookings that come from a
        # channel are confirmed by the channel itself.
        if self.env['ir.config_parameter'].sudo().get_param('tk_resort.send_confirmation') \
                and not self.env.context.get('tk_resort_no_confirmation'):
            self._tk_send_confirmation()
        return True

    def action_draft(self):
        if any(reservation.state not in ('hold', 'cancelled', 'no_show') for reservation in self):
            raise UserError(self.env._("Only holds, cancelled and no-show reservations go back to quotation."))
        self.write({'state': 'draft', 'hold_until': False, 'cancel_fee': 0.0, 'cancel_reason': False,
                    'cancelled_on': False})
        return True

    def action_cancel(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Cancel %(reservation)s", reservation=self.name),
            'res_model': 'tk.resort.cancel.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_reservation_id': self.id},
        }

    def _tk_commission_amount(self):
        """What the stay pays its seller (agent, channel). Hook: here nothing; distribution answers."""
        self.ensure_one()
        return 0.0

    def _tk_guest_offers(self):
        """Offers for the guest app: [{'id', 'title', 'text', 'price', 'nights', 'image'}]. Hook: here none; the
        upgrade ranking adds its best ones."""
        return []

    def _tk_guest_take_offer(self, offer_id):
        """The guest takes one of the offers. Hook: here nothing to take."""
        return False

    def _tk_summary(self):
        """One line for staff screens (tills, lists): units · guest. Hook: features add what matters (the meal
        plan…)."""
        self.ensure_one()
        return ' · '.join(part for part in (self.unit_names or self.name, self.partner_id.name) if part)

    def _tk_cancel_fee(self, no_show=False):
        """Fee the cancellation policy charges now (quotations and holds cancel for free)."""
        self.ensure_one()
        policy = self.cancel_policy_id
        if not policy or self.state in ('draft', 'hold') or not self.date_from:
            return 0.0
        days_before = (self.date_from - self.property_id.business_date).days
        fee = 0.0
        for line in self.line_ids:
            amounts = line.night_ids.sorted('date').mapped('amount')
            fee += policy._tk_no_show_fee(amounts) if no_show else policy._tk_cancel_fee(amounts, days_before)
        return self.currency_id.round(fee)

    def _tk_cancel(self, reason=False, fee=None):
        for reservation in self:
            if reservation.state not in ('draft', 'hold', 'confirmed'):
                raise UserError(self.env._("%(reservation)s cannot be cancelled once the guest is checked in.",
                                           reservation=reservation.name))
            reservation.write({
                'state': 'cancelled',
                'cancel_fee': reservation._tk_cancel_fee() if fee is None else fee,
                'cancel_reason': reason,
                'cancelled_on': fields.Datetime.now(),
                'hold_until': False,
            })

    def _tk_send_guest_message(self, kind):
        """Another channel to the guest of each stay, for `kind`: 'confirmation', 'online_checkin', 'folio' (at
        check-out) or 'feedback'. Hook: here none (each message is e-mailed where it is made); an add-on sends it its
        way. Returns the stays it reached."""
        return self.browse()

    def _tk_send_confirmation(self):
        template = self.env.ref('tk_resort.mail_template_reservation_confirmation', raise_if_not_found=False)
        reached = self._tk_send_guest_message('confirmation')
        for reservation in self:
            if template and reservation.partner_id.email:
                reservation.message_post_with_source(template, subtype_xmlid='mail.mt_comment')
            elif reservation not in reached:
                if template:
                    reservation.message_post(body=self.env._("No confirmation sent: the guest has no e-mail address."))
                continue
            reservation.confirmation_sent_on = fields.Datetime.now()

    def action_send_confirmation(self):
        self.ensure_one()
        template = self.env.ref('tk_resort.mail_template_reservation_confirmation', raise_if_not_found=False)
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Send Confirmation"),
            'res_model': 'mail.compose.message',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
            'context': {
                'default_model': self._name,
                'default_res_ids': self.ids,
                'default_composition_mode': 'comment',
                'default_template_id': template.id if template else False,
                'force_email': True,
            },
        }

    def action_open_booking_wizard(self):
        """Add units to this reservation through the availability search."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Add Units"),
            'res_model': 'tk.resort.booking.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'dialog_size': 'extra-large',
                'default_reservation_id': self.id,
                'default_property_id': self.property_id.id,
                'default_partner_id': self.partner_id.id,
                'default_date_from': self.date_from or self.property_id.business_date,
                'default_date_to': self.date_to or self.property_id.business_date + timedelta(days=1),
                'default_rate_plan_id': self.rate_plan_id.id,
            },
        }

    @api.model
    def _tk_cron_expire_holds(self):
        expired = self.search([('state', '=', 'hold'), ('hold_until', '<', fields.Datetime.now())])
        for reservation in expired:
            reservation.write({'state': 'draft', 'hold_until': False})
            reservation.message_post(body=self.env._("The hold expired: the units are free again."))
        return len(expired)
