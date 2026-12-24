# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class TkResortGroup(models.Model):
    """Weddings, tours, conferences: units held in blocks until a cut-off date, picked up by reservations."""
    _name = 'tk.resort.group'
    _description = 'Group Booking'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_from desc, id desc'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  ondelete='restrict', check_company=True, tracking=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    partner_id = fields.Many2one('res.partner', string='Organizer', required=True, tracking=True)
    state = fields.Selection([('draft', 'Tentative'), ('confirmed', 'Confirmed'), ('cancelled', 'Cancelled')],
                             required=True, default='draft', tracking=True, copy=False,
                             help="Confirmed: the blocks hold their units until the cut-off date.")
    cut_off_date = fields.Date(tracking=True,
                               help="After this date, units not picked up go back on sale.")
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Group Rate', check_company=True,
                                   domain="[('property_id', '=', property_id)]")
    block_ids = fields.One2many('tk.resort.group.block', 'group_id', string='Room Blocks', copy=True)
    reservation_ids = fields.One2many('tk.resort.reservation', 'group_id', string='Reservations')
    reservation_count = fields.Integer(compute='_compute_pickup')
    date_from = fields.Date(compute='_compute_dates', store=True)
    date_to = fields.Date(compute='_compute_dates', store=True)
    blocked_nights = fields.Integer(string='Unit-nights Blocked', compute='_compute_pickup')
    picked_nights = fields.Integer(string='Unit-nights Picked Up', compute='_compute_pickup')
    pickup_percent = fields.Float(string='Pickup', compute='_compute_pickup')
    note = fields.Text()

    @api.depends('block_ids.date_from', 'block_ids.date_to')
    def _compute_dates(self):
        for group in self:
            blocks = group.block_ids.filtered(lambda block: block.date_from and block.date_to)
            group.date_from = min(blocks.mapped('date_from')) if blocks else False
            group.date_to = max(blocks.mapped('date_to')) if blocks else False

    @api.depends('block_ids.quantity', 'block_ids.picked_nights', 'reservation_ids')
    def _compute_pickup(self):
        for group in self:
            group.reservation_count = len(group.reservation_ids)
            group.blocked_nights = sum(block.quantity * block.nights for block in group.block_ids)
            group.picked_nights = sum(group.block_ids.mapped('picked_nights'))
            group.pickup_percent = 100.0 * group.picked_nights / group.blocked_nights if group.blocked_nights else 0.0

    def write(self, vals):
        if 'state' not in vals:
            return super().write(vals)
        Availability = self.env['tk.resort.availability']
        keys = Availability._tk_block_footprint(self.block_ids)
        res = super().write(vals)
        Availability._tk_sync(keys=keys)
        return res

    def action_confirm(self):
        for group in self:
            if not group.block_ids:
                raise UserError(self.env._("%(group)s has no block yet.", group=group.name))
        self.write({'state': 'confirmed'})
        return True

    def action_cancel(self):
        self.write({'state': 'cancelled'})
        return True

    def action_draft(self):
        self.write({'state': 'draft'})
        return True

    def action_release(self):
        """Put the units not picked up back on sale now (the cut-off does it automatically)."""
        self.block_ids.filtered(lambda block: not block.released).write({'released': True})
        return True

    def action_open_reservations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Reservations"),
            'res_model': 'tk.resort.reservation',
            'view_mode': 'list,form',
            'domain': [('group_id', '=', self.id)],
            'context': {'default_group_id': self.id, 'default_property_id': self.property_id.id,
                        'default_partner_id': self.partner_id.id, 'default_rate_plan_id': self.rate_plan_id.id},
        }

    @api.model
    def _tk_cron_release_blocks(self):
        """Blocks of confirmed groups past their cut-off date stop holding units."""
        blocks = self.env['tk.resort.group.block']
        for group in self.search([('state', '=', 'confirmed'), ('cut_off_date', '!=', False)]):
            if group.cut_off_date < group.property_id.business_date:
                blocks |= group.block_ids.filtered(lambda block: not block.released)
        if blocks:
            blocks.write({'released': True})
            for group in blocks.group_id:
                group.message_post(body=self.env._("Cut-off passed: the units not picked up are back on sale."))
        return len(blocks)


class TkResortGroupBlock(models.Model):
    _name = 'tk.resort.group.block'
    _description = 'Group Block'
    _order = 'group_id, date_from, unit_type_id'
    _check_company_auto = True

    group_id = fields.Many2one('tk.resort.group', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='group_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='group_id.company_id', store=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', required=True, ondelete='restrict',
                                   check_company=True, domain="[('property_id', '=', property_id)]")
    date_from = fields.Date(string='Arrival', required=True)
    date_to = fields.Date(string='Departure', required=True)
    nights = fields.Integer(compute='_compute_nights')
    quantity = fields.Integer(string='Units', required=True, default=1)
    released = fields.Boolean(help="Units not picked up are back on sale.")
    tk_holding = fields.Boolean(compute='_compute_tk_holding', store=True, index=True,
                                help="Holds units: the group is confirmed and the block not released.")
    picked_nights = fields.Integer(string='Unit-nights Picked Up', compute='_compute_picked')
    line_ids = fields.One2many('tk.resort.reservation.line', 'block_id', string='Picked Up')

    _sql_constraints = [
        ('positive', 'CHECK(quantity > 0)', 'A block holds at least one unit.'),
        ('dates', 'CHECK(date_to > date_from)', 'The departure must be after the arrival.'),
    ]

    @api.depends('group_id.state', 'released')
    def _compute_tk_holding(self):
        for block in self:
            block.tk_holding = block.group_id.state == 'confirmed' and not block.released

    @api.depends('date_from', 'date_to')
    def _compute_nights(self):
        for block in self:
            block.nights = (block.date_to - block.date_from).days if block.date_from and block.date_to else 0

    @api.depends('line_ids.nights', 'line_ids.tk_blocking')
    def _compute_picked(self):
        for block in self:
            block.picked_nights = sum(block.line_ids.filtered('tk_blocking').mapped('nights'))

    @api.constrains('unit_type_id', 'group_id')
    def _check_property(self):
        for block in self:
            if block.unit_type_id.property_id != block.group_id.property_id:
                raise ValidationError(self.env._("%(type)s is not a unit type of %(property)s.",
                                                 type=block.unit_type_id.name, property=block.property_id.name))

    @api.model_create_multi
    def create(self, vals_list):
        blocks = super().create(vals_list)
        self.env['tk.resort.availability']._tk_sync(keys=self.env['tk.resort.availability']._tk_block_footprint(blocks))
        return blocks

    def write(self, vals):
        Availability = self.env['tk.resort.availability']
        keys = Availability._tk_block_footprint(self)
        res = super().write(vals)
        Availability._tk_sync(keys=keys | Availability._tk_block_footprint(self))
        return res

    def unlink(self):
        Availability = self.env['tk.resort.availability']
        keys = Availability._tk_block_footprint(self)
        res = super().unlink()
        Availability._tk_sync(keys=keys)
        return res

    @api.depends('unit_type_id', 'quantity', 'date_from', 'date_to')
    def _compute_display_name(self):
        for block in self:
            block.display_name = f"{block.quantity} × {block.unit_type_id.name} ({block.date_from} → {block.date_to})"
