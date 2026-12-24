# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Events and banquets: a venue set in a layout for a number of guests, the banquet event order (BEO) that runs
it — what each department does and when — and the quote the organiser accepts. A confirmed event holds its
venue: two events never share it at the same time."""
from odoo import Command, api, fields, models
from odoo.exceptions import UserError

DEPARTMENTS = [
    ('venue', 'Venue'),
    ('setup', 'Setup'),
    ('food', 'Food'),
    ('beverage', 'Beverage'),
    ('av', 'Audio-Visual'),
    ('other', 'Other'),
]


class TkResortEventLayout(models.Model):
    _name = 'tk.resort.event.layout'
    _description = 'Room Layout'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)


class TkResortVenue(models.Model):
    _name = 'tk.resort.venue'
    _description = 'Venue'
    _inherit = ['image.mixin']
    _order = 'sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    area = fields.Float(help="Floor area, in the property's unit.")
    area_uom = fields.Selection(related='property_id.area_uom')
    product_id = fields.Many2one('product.product', string='Rental Charged As', ondelete='restrict', check_company=True,
                                 domain="[('sale_ok', '=', True)]", help="Its price is the rental per day.")
    layout_ids = fields.One2many('tk.resort.venue.layout', 'venue_id', string='Capacities', copy=True)
    description = fields.Html(translate=True)

    def _tk_capacity(self, layout):
        self.ensure_one()
        return self.layout_ids.filtered(lambda line: line.layout_id == layout)[:1].capacity


class TkResortVenueLayout(models.Model):
    _name = 'tk.resort.venue.layout'
    _description = 'Venue Capacity per Layout'

    venue_id = fields.Many2one('tk.resort.venue', required=True, ondelete='cascade', index=True)
    layout_id = fields.Many2one('tk.resort.event.layout', string='Layout', required=True, ondelete='restrict')
    capacity = fields.Integer(required=True)

    _sql_constraints = [
        ('one_per_layout', 'UNIQUE(venue_id, layout_id)', 'The venue already has this layout.'),
    ]


class TkResortEvent(models.Model):
    _name = 'tk.resort.event'
    _description = 'Event'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start desc, id desc'
    _check_company_auto = True

    name = fields.Char(string='Event', required=True, tracking=True)
    reference = fields.Char(readonly=True, copy=False, default='/')
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    partner_id = fields.Many2one('res.partner', string='Organiser', required=True, tracking=True)
    user_id = fields.Many2one('res.users', string='Coordinator', default=lambda self: self.env.user, tracking=True)
    venue_id = fields.Many2one('tk.resort.venue', string='Venue', required=True, tracking=True, check_company=True)
    layout_id = fields.Many2one('tk.resort.event.layout', string='Layout', tracking=True)
    start = fields.Datetime(required=True, tracking=True)
    end = fields.Datetime(required=True, tracking=True)
    attendees = fields.Integer(string='Guests', default=10, tracking=True, help="The guaranteed number.")
    state = fields.Selection([('quote', 'Quotation'), ('confirmed', 'Confirmed'), ('done', 'Done'),
                              ('cancelled', 'Cancelled')], default='quote', required=True, tracking=True, index=True)
    group_id = fields.Many2one('tk.resort.group', string='Room Block', check_company=True,
                               help="The rooms of the event's guests.")
    reservation_id = fields.Many2one('tk.resort.reservation', string='Charged to Stay', check_company=True,
                                     help="Bill the event on this stay's folio instead of an invoice to the organiser.")
    line_ids = fields.One2many('tk.resort.event.line', 'event_id', string='Banquet Event Order', copy=True)
    amount_untaxed = fields.Monetary(compute='_compute_amounts', store=True)
    amount_tax = fields.Monetary(compute='_compute_amounts', store=True)
    amount_total = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)
    invoice_id = fields.Many2one('account.move', string='Invoice', readonly=True, copy=False)
    setup_notes = fields.Text(string='Setup', help="Room set, stage, decoration, signage.")
    kitchen_notes = fields.Text(string='Kitchen', help="Allergies, dietary counts, service style.")
    av_notes = fields.Text(string='Audio-Visual')

    _sql_constraints = [
        ('end_after_start', 'CHECK("end" > start)', 'An event ends after it starts.'),
    ]

    @api.depends('line_ids.price_subtotal', 'line_ids.price_total')
    def _compute_amounts(self):
        for event in self:
            event.amount_untaxed = sum(event.line_ids.mapped('price_subtotal'))
            event.amount_total = sum(event.line_ids.mapped('price_total'))
            event.amount_tax = event.amount_total - event.amount_untaxed

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', '/') == '/':
                vals['reference'] = self.env['ir.sequence'].next_by_code('tk.resort.event') or '/'
        return super().create(vals_list)

    def write(self, vals):
        res = super().write(vals)
        if {'venue_id', 'start', 'end', 'layout_id', 'attendees', 'state'} & vals.keys():
            self.filtered(lambda event: event.state == 'confirmed')._tk_check_venue()
        return res

    @api.depends('reference', 'name')
    def _compute_display_name(self):
        for event in self:
            event.display_name = f"{event.reference} {event.name}" if event.reference and event.reference != '/' \
                else event.name

    # ------------------------------------------------------------------ rules

    def _tk_check_venue(self):
        """The venue is free (row lock on it: two coordinators at once) and holds the guests in the layout."""
        for event in self:
            self.env.cr.execute("SELECT id FROM tk_resort_venue WHERE id = %s FOR UPDATE", [event.venue_id.id])
            self.env.flush_all()
            clash = self.search([('id', '!=', event.id), ('venue_id', '=', event.venue_id.id),
                                 ('state', '=', 'confirmed'), ('start', '<', event.end), ('end', '>', event.start)],
                                limit=1)
            if clash:
                raise UserError(self.env._("%(venue)s is taken by %(other)s at that time.", venue=event.venue_id.name,
                                           other=clash.display_name))
            if event.layout_id:
                capacity = event.venue_id._tk_capacity(event.layout_id)
                if capacity and event.attendees > capacity:
                    raise UserError(self.env._("%(venue)s seats %(capacity)s in %(layout)s, not %(guests)s.",
                                               venue=event.venue_id.name, capacity=capacity,
                                               layout=event.layout_id.name, guests=event.attendees))

    # ------------------------------------------------------------------ BEO

    def action_add_venue_rental(self):
        """A line for the venue rental, one per day used."""
        for event in self.filtered(lambda event: event.venue_id.product_id):
            days = max((event.end.date() - event.start.date()).days + 1, 1)
            event.line_ids = [Command.create({
                'department': 'venue', 'product_id': event.venue_id.product_id.id,
                'name': self.env._("%(venue)s rental", venue=event.venue_id.name), 'quantity': days,
                'price_unit': event.venue_id.product_id.lst_price})]
        return True

    # ------------------------------------------------------------------ life

    def action_send_quote(self):
        self.ensure_one()
        template = self.env.ref('tk_resort.mail_template_tk_resort_event_quote')
        return {
            'type': 'ir.actions.act_window', 'res_model': 'mail.compose.message', 'view_mode': 'form',
            'target': 'new', 'context': {'default_model': self._name, 'default_res_ids': self.ids,
                                         'default_template_id': template.id, 'default_composition_mode': 'comment'},
        }

    def action_confirm(self):
        for event in self.filtered(lambda event: event.state == 'quote'):
            event.state = 'confirmed'
        return True

    def action_done(self):
        """It took place: billed (folio of the stay, or an invoice to the organiser)."""
        for event in self.filtered(lambda event: event.state == 'confirmed'):
            event.state = 'done'
            event._tk_bill()
        return True

    def action_cancel(self):
        self.filtered(lambda event: event.state in ('quote', 'confirmed')).write({'state': 'cancelled'})
        return True

    def action_reset_to_quote(self):
        self.filtered(lambda event: event.state == 'cancelled').write({'state': 'quote'})
        return True

    def _tk_bill(self):
        for event in self.filtered(lambda event: event.line_ids and not event.invoice_id):
            lines = event.line_ids.filtered(lambda line: line.product_id and line.quantity)
            if event.reservation_id:
                stay = event.reservation_id.sudo()
                for line in lines:
                    stay._tk_post('extra', line.product_id, f"{event.name}: {line.name}", line.price_unit,
                                  quantity=line.quantity, origin=event.reference)
                continue
            move = self.env['account.move'].with_company(event.company_id).create({
                'move_type': 'out_invoice', 'partner_id': event.partner_id.id, 'invoice_origin': event.reference,
                'invoice_date': event.property_id.business_date or fields.Date.context_today(self),
                'invoice_line_ids': [Command.create({
                    'product_id': line.product_id.id, 'name': line.name, 'quantity': line.quantity,
                    'price_unit': line.price_unit, 'tax_ids': [Command.set(line.tax_ids.ids)],
                }) for line in lines],
            })
            move.action_post()
            event.invoice_id = move

    def action_open_invoice(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'res_model': 'account.move', 'res_id': self.invoice_id.id,
                'view_mode': 'form'}

    def _tk_beo_by_time(self):
        """The BEO lines in running order: by time, then department."""
        order = {code: index for index, (code, _label) in enumerate(DEPARTMENTS)}
        return self.line_ids.sorted(lambda line: (line.time or 0.0, order.get(line.department, 99), line.sequence))


class TkResortEventLine(models.Model):
    _name = 'tk.resort.event.line'
    _description = 'Banquet Event Order Line'
    _order = 'event_id, sequence, id'

    event_id = fields.Many2one('tk.resort.event', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='event_id.company_id', store=True)
    currency_id = fields.Many2one(related='event_id.currency_id')
    sequence = fields.Integer(default=10)
    department = fields.Selection(DEPARTMENTS, required=True, default='food')
    time = fields.Float(help="When it is served or must be ready (local time).")
    product_id = fields.Many2one('product.product', ondelete='restrict', domain="[('sale_ok', '=', True)]")
    name = fields.Char(string='Description', required=True)
    per_guest = fields.Boolean(string='Per Guest', help="The quantity follows the number of guests.")
    quantity = fields.Float(compute='_compute_quantity', store=True, readonly=False, precompute=True,
                            digits='Product Unit')
    price_unit = fields.Monetary(string='Unit Price')
    tax_ids = fields.Many2many('account.tax', string='Taxes', domain="[('type_tax_use', '=', 'sale')]",
                               compute='_compute_tax_ids', store=True, readonly=False, precompute=True)
    price_subtotal = fields.Monetary(compute='_compute_price', store=True)
    price_total = fields.Monetary(compute='_compute_price', store=True)
    note = fields.Text(string='Instructions')

    @api.depends('per_guest', 'event_id.attendees')
    def _compute_quantity(self):
        for line in self:
            if line.per_guest:
                line.quantity = line.event_id.attendees
            elif not line.quantity:
                line.quantity = 1.0

    @api.depends('product_id')
    def _compute_tax_ids(self):
        for line in self:
            company = line.event_id.company_id or self.env.company
            line.tax_ids = line.product_id.taxes_id._filter_taxes_by_company(company)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.name = self.product_id.display_name
            self.price_unit = self.product_id.lst_price

    @api.depends('quantity', 'price_unit', 'tax_ids')
    def _compute_price(self):
        for line in self:
            taxes = line.tax_ids.compute_all(line.price_unit, currency=line.currency_id, quantity=line.quantity,
                                             product=line.product_id, partner=line.event_id.partner_id)
            line.price_subtotal = taxes['total_excluded']
            line.price_total = taxes['total_included']
