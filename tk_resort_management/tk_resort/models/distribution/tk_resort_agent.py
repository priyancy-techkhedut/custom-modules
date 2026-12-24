# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Travel agents and commission. A stay sold by an agent earns the agent's commission on its accommodation;
a stay from a channel shows the channel's (for net revenue). Agents' commissions are billed once the guest has
left: one vendor bill per agent, a line per stay."""
from collections import defaultdict

from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_is_agent = fields.Boolean(string='Travel Agent', help="Sells stays and earns a commission on them.")
    tk_commission = fields.Float(string='Agent Commission %', help="On the accommodation of the stays it sells.")


class ResCompany(models.Model):
    _inherit = 'res.company'

    tk_resort_commission_product_id = fields.Many2one(
        'product.product', string='Agent Commission Product',
        help="Product of the commission bills of travel agents: give it your commission expense account and taxes.")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tk_resort_commission_product_id = fields.Many2one(related='company_id.tk_resort_commission_product_id',
                                                      readonly=False)


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    agent_id = fields.Many2one('res.partner', string='Travel Agent', domain=[('tk_is_agent', '=', True)],
                               index='btree_not_null', tracking=True, ondelete='restrict')
    commission_percent = fields.Float(
        string='Commission %', compute='_compute_commission_percent', store=True, readonly=False, tracking=True,
        help="Of the accommodation: the agent's, or else the channel's.")
    commission_amount = fields.Monetary(string='Commission', compute='_compute_commission_amount', store=True)
    commission_line_id = fields.Many2one('account.move.line', string='Commission Bill Line', readonly=True,
                                         copy=False, index='btree_not_null')
    commission_bill_id = fields.Many2one(related='commission_line_id.move_id', string='Commission Bill')
    commission_state = fields.Selection(
        [('none', 'None'), ('pending', 'Before Departure'), ('due', 'To Bill'), ('billed', 'Billed')],
        compute='_compute_commission_state', store=True, index=True,
        help="Agents' commissions are billed once the guest has left.")

    @api.depends('agent_id', 'channel_id')
    def _compute_commission_percent(self):
        for reservation in self:
            reservation.commission_percent = reservation.agent_id.tk_commission if reservation.agent_id \
                else reservation.channel_id.commission

    @api.depends('commission_percent', 'amount_room', 'state')
    def _compute_commission_amount(self):
        for reservation in self:
            earned = reservation.state not in ('cancelled', 'no_show')
            reservation.commission_amount = reservation.currency_id.round(
                reservation.amount_room * reservation.commission_percent / 100.0) if earned else 0.0

    @api.depends('agent_id', 'commission_amount', 'state', 'commission_line_id.parent_state')
    def _compute_commission_state(self):
        for reservation in self:
            line = reservation.commission_line_id
            if line and line.parent_state != 'cancel':
                reservation.commission_state = 'billed'
            elif not reservation.agent_id or reservation.currency_id.is_zero(reservation.commission_amount):
                reservation.commission_state = 'none'
            else:
                reservation.commission_state = 'due' if reservation.state == 'checked_out' else 'pending'

    def _tk_commission_amount(self):
        self.ensure_one()
        return self.commission_amount

    def _tk_commission_product(self, company):
        if not company.tk_resort_commission_product_id:
            company.sudo().tk_resort_commission_product_id = self.env['product.product'].sudo().create({
                'name': self.env._("Agent Commission"), 'type': 'service', 'sale_ok': False, 'purchase_ok': True,
                'company_id': company.id, 'supplier_taxes_id': False,
            })
        return company.tk_resort_commission_product_id

    def action_bill_commissions(self):
        """Draft vendor bills for the commissions due: one per agent, a line per stay."""
        due = self.filtered(lambda r: r.commission_state == 'due')
        if not due:
            raise UserError(self.env._("No commission to bill: agents are billed once their guests have left."))
        groups = defaultdict(lambda: self.browse())
        for reservation in due:
            groups[(reservation.company_id, reservation.agent_id.commercial_partner_id)] |= reservation
        bills = self.env['account.move']
        for (company, agent), stays in groups.items():
            stays = stays.sorted(lambda r: (r.date_to, r.id))
            product = self._tk_commission_product(company)
            bill = self.env['account.move'].with_company(company).create({
                'move_type': 'in_invoice', 'partner_id': agent.id, 'invoice_date': fields.Date.context_today(self),
                'invoice_origin': ', '.join(stays.mapped('name'))[:200],
                'invoice_line_ids': [Command.create({
                    'product_id': product.id, 'quantity': 1, 'price_unit': stay.commission_amount,
                    'name': self.env._("%(stay)s · %(guest)s · %(start)s → %(end)s · %(percent)s%% of %(base)s",
                                       stay=stay.name, guest=stay.partner_id.name, start=stay.date_from,
                                       end=stay.date_to, percent=stay.commission_percent, base=stay.amount_room),
                }) for stay in stays],
            })
            for stay, line in zip(stays, bill.invoice_line_ids.sorted('id')):
                stay.commission_line_id = line
            bills |= bill
        action = self.env['ir.actions.act_window']._for_xml_id('account.action_move_in_invoice_type')
        action.update(domain=[('id', 'in', bills.ids)], context={'default_move_type': 'in_invoice'})
        if len(bills) == 1:
            action.update(res_id=bills.id, views=[(False, 'form')], view_mode='form')
        return action
