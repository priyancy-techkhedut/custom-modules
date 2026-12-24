# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, models


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    @api.model
    def _tk_demo_loyalty(self):
        """Demo data: the Azure Club (a point per currency unit spent, at the resort and in its outlets; 10 % off
        from 500 points), the points of the stays already over; an eWallet with a guest's top-up."""
        azl = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not azl:
            return
        Program = self.env['loyalty.program']
        club = Program.create({
            'name': self.env._("Azure Club"), 'program_type': 'loyalty', 'applies_on': 'both', 'trigger': 'auto',
            'portal_point_name': self.env._("Club points"),
            'rule_ids': [(5, 0, 0), (0, 0, {'reward_point_mode': 'money', 'reward_point_amount': 1})],
            'reward_ids': [(5, 0, 0), (0, 0, {'reward_type': 'discount', 'discount': 10, 'discount_mode': 'percent',
                                              'required_points': 500})],
        })
        azl.tk_loyalty_program_id = club
        Reservation = self.env['tk.resort.reservation']
        Reservation.search([('property_id', '=', azl.id), ('state', '=', 'checked_out')])._tk_award_points()
        wallet = Program.with_context(default_program_type='ewallet').create({'name': self.env._("Azure Wallet")})
        guest = Reservation.search([('property_id', '=', azl.id), ('state', '=', 'checked_in')], order='id', limit=1)
        if guest:
            card = self.env['loyalty.card'].create({'program_id': wallet.id, 'partner_id': guest.partner_id.id,
                                                    'points': 0})
            self.env['loyalty.history'].create({'card_id': card.id, 'issued': 250, 'used': 0,
                                                'description': self.env._("Top-up at the front desk")})
            card.points = 250
