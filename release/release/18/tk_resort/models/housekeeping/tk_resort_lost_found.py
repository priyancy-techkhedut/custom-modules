# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class TkResortLostFound(models.Model):
    """Something left behind: kept, claimed, returned or disposed of after the property's keeping period."""
    _name = 'tk.resort.lost.found'
    _description = 'Lost and Found Item'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'found_on desc, id desc'
    _check_company_auto = True

    name = fields.Char(string='Reference', required=True, readonly=True, copy=False, default='/')
    description = fields.Char(required=True, tracking=True)
    category = fields.Selection([
        ('electronics', 'Electronics'), ('documents', 'Documents'), ('jewellery', 'Jewellery and Watches'),
        ('clothing', 'Clothing'), ('money', 'Money and Cards'), ('other', 'Other'),
    ], default='other', required=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  check_company=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    unit_id = fields.Many2one('tk.resort.unit', string='Found In', check_company=True,
                              domain="[('property_id', '=', property_id)]")
    place = fields.Char(string='Found At', help="Where, when not in a unit: the pool, the restaurant…")
    found_on = fields.Datetime(required=True, default=fields.Datetime.now)
    found_by_id = fields.Many2one('res.users', string='Found By', default=lambda self: self.env.user)
    photo = fields.Image(max_width=1280, max_height=1280)
    storage = fields.Char(string='Kept In', help="Shelf, safe, box number…")
    reservation_id = fields.Many2one('tk.resort.reservation', string='Last Stay', compute='_compute_reservation_id',
                                     store=True, readonly=False,
                                     help="The last stay in that unit before the item was found: probably the owner.")
    partner_id = fields.Many2one('res.partner', string='Owner', tracking=True)
    state = fields.Selection([('kept', 'Kept'), ('claimed', 'Claimed'), ('returned', 'Returned'),
                              ('disposed', 'Disposed Of')], default='kept', required=True, tracking=True)
    returned_on = fields.Datetime(readonly=True)
    return_method = fields.Selection([('collected', 'Collected'), ('shipped', 'Shipped')], tracking=True)
    shipping_reference = fields.Char()
    keep_until = fields.Date(compute='_compute_keep_until', store=True,
                             help="After this date the item may be donated or disposed of.")

    @api.depends('unit_id', 'found_on')
    def _compute_reservation_id(self):
        Line = self.env['tk.resort.reservation.line']
        for item in self:
            if not item.unit_id or not item.found_on:
                item.reservation_id = False
                continue
            line = Line.search([('unit_id', '=', item.unit_id.id), ('date_from', '<=', item.found_on.date()),
                                ('state', 'in', ('checked_in', 'checked_out'))], order='date_to desc', limit=1)
            item.reservation_id = line.reservation_id
            if line and not item.partner_id:
                item.partner_id = line.reservation_id.partner_id

    @api.depends('found_on', 'property_id.tk_hk_keep_days')
    def _compute_keep_until(self):
        for item in self:
            days = item.property_id.tk_hk_keep_days or 90
            item.keep_until = item.found_on.date() + timedelta(days=days) if item.found_on else False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('tk.resort.lost.found') or '/'
        return super().create(vals_list)

    def action_claim(self):
        for item in self:
            if not item.partner_id:
                raise UserError(self.env._("Who claims %(item)s? Set the owner first.", item=item.name))
        self.write({'state': 'claimed'})
        return True

    def action_return(self):
        for item in self:
            if not item.return_method:
                raise UserError(self.env._("How does %(item)s go back to its owner?", item=item.name))
        self.write({'state': 'returned', 'returned_on': fields.Datetime.now()})
        return True

    def action_dispose(self):
        self.write({'state': 'disposed'})
        return True

    @api.model
    def _tk_cron_keeping_period(self):
        """Items kept past their keeping period: a to-do for the housekeeping supervisor."""
        today = fields.Date.context_today(self)
        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        items = self.search([('state', '=', 'kept'), ('keep_until', '<', today)])
        for item in items.filtered(lambda item: not item.activity_ids):
            item.activity_schedule(
                activity_type_id=activity_type.id if activity_type else False,
                summary=self.env._("Keeping period over: donate or dispose of it"),
                user_id=item.property_id.manager_id.id or self.env.user.id)
        return len(items)
