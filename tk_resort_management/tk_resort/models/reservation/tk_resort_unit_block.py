# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class TkResortUnitBlock(models.Model):
    """A unit taken off sale (out of order) or kept off automatic assignment (out of service) for some nights.

    Out of order takes the unit from the availability ledger like a stay does, and is refused when a guest is
    booked on those nights. Out of service leaves the unit for sale: a minor issue, the unit is not assigned
    automatically."""
    _name = 'tk.resort.unit.block'
    _description = 'Unit Block'
    _inherit = ['mail.thread']
    _order = 'date_from desc, id desc'
    _check_company_auto = True

    unit_id = fields.Many2one('tk.resort.unit', string='Unit', required=True, index=True, ondelete='cascade',
                              tracking=True)
    unit_type_id = fields.Many2one(related='unit_id.unit_type_id', store=True)
    property_id = fields.Many2one(related='unit_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='unit_id.company_id', store=True, index=True)
    kind = fields.Selection([('out_of_order', 'Out of Order'), ('out_of_service', 'Out of Service')], required=True,
                            default='out_of_order', tracking=True,
                            help="Out of Order: not for sale on these nights. Out of Service: still for sale, never "
                                 "assigned automatically.")
    date_from = fields.Date(string='From', required=True, tracking=True)
    date_to = fields.Date(string='Back On', required=True, tracking=True, help="First night the unit is back.")
    reason = fields.Char(required=True, tracking=True)
    state = fields.Selection([('active', 'Active'), ('done', 'Finished'), ('cancelled', 'Cancelled')], required=True,
                             default='active', tracking=True, copy=False)
    tk_holding = fields.Boolean(compute='_compute_tk_holding', store=True, index=True,
                                help="Takes the unit from the availability: an active out-of-order block.")

    _sql_constraints = [
        ('dates', 'CHECK(date_to > date_from)', 'A block lasts at least one night.'),
    ]

    @api.depends('kind', 'state')
    def _compute_tk_holding(self):
        for block in self:
            block.tk_holding = block.kind == 'out_of_order' and block.state == 'active'

    @api.depends('unit_id', 'kind', 'date_from', 'date_to')
    def _compute_display_name(self):
        kinds = dict(self._fields['kind'].selection)
        for block in self:
            block.display_name = f"{block.unit_id.name} · {kinds.get(block.kind)} {block.date_from} → {block.date_to}"

    @api.constrains('date_from', 'date_to')
    def _check_length(self):
        for block in self:
            if (block.date_to - block.date_from).days > 366:
                raise ValidationError(self.env._("Block a unit for a year at most; archive it if it is gone."))

    # ------------------------------------------------------------------ ledger

    @api.model_create_multi
    def create(self, vals_list):
        blocks = super().create(vals_list)
        self.env['tk.resort.availability']._tk_sync(blocks=blocks)
        return blocks

    def write(self, vals):
        if not {'unit_id', 'kind', 'date_from', 'date_to', 'state'} & vals.keys():
            return super().write(vals)
        Availability = self.env['tk.resort.availability']
        keys, units = Availability._tk_blocks_footprint(self)
        res = super().write(vals)
        Availability._tk_sync(keys=keys, units=units, blocks=self)
        return res

    def unlink(self):
        Availability = self.env['tk.resort.availability']
        keys, units = Availability._tk_blocks_footprint(self)
        res = super().unlink()
        Availability._tk_sync(keys=keys, units=units)
        return res

    # ------------------------------------------------------------------ actions

    def action_finish(self):
        """The unit is back: the block ends today (or is cancelled when it had not started)."""
        finished = self.browse()
        for block in self.filtered(lambda block: block.state == 'active'):
            today = block.property_id.business_date
            if today <= block.date_from:
                block.state = 'cancelled'
            else:
                block.write({'date_to': min(block.date_to, max(today, block.date_from + timedelta(days=1))),
                             'state': 'done'})
                finished |= block
        finished._tk_unit_back()
        return True

    def _tk_unit_back(self):
        """Works are over (out of order): the unit is cleaned before it is sold again. Hook: housekeeping
        adds the deep clean."""
        self.filtered(lambda block: block.kind == 'out_of_order').unit_id._tk_set_hk_state('dirty')

    def action_cancel(self):
        self.write({'state': 'cancelled'})
        return True

    def action_reactivate(self):
        self.write({'state': 'active'})
        return True

    @api.model
    def _tk_cron_finish_past_blocks(self):
        """Blocks whose last night is over are finished."""
        finished = self.search([('state', '=', 'active')]).filtered(
            lambda block: block.date_to <= block.property_id.business_date)
        finished.write({'state': 'done'})
        finished._tk_unit_back()
        return True


class TkResortUnit(models.Model):
    _inherit = 'tk.resort.unit'

    block_ids = fields.One2many('tk.resort.unit.block', 'unit_id', string='Blocks')
    block_state = fields.Selection([('out_of_order', 'Out of Order'), ('out_of_service', 'Out of Service')],
                                   compute='_compute_block_state', string='Blocked Today')

    @api.depends('block_ids.state', 'block_ids.date_from', 'block_ids.date_to', 'property_id.business_date')
    def _compute_block_state(self):
        for unit in self:
            today = unit.property_id.business_date
            active = unit.block_ids.filtered(
                lambda block: block.state == 'active' and block.date_from <= today < block.date_to)
            unit.block_state = 'out_of_order' if 'out_of_order' in active.mapped('kind') else (
                'out_of_service' if active else False)

    def action_open_blocks(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Blocks of %(unit)s", unit=self.name),
            'res_model': 'tk.resort.unit.block', 'view_mode': 'list,form', 'domain': [('unit_id', '=', self.id)],
            'context': {'default_unit_id': self.id, 'default_date_from': self.property_id.business_date,
                        'default_date_to': self.property_id.business_date + timedelta(days=1)},
        }
