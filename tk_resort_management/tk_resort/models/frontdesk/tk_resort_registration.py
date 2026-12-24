# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class TkResortRegistration(models.Model):
    """The registration card a guest fills and signs at check-in. Each property adds the fields its country
    asks for (Properties), without code."""
    _name = 'tk.resort.registration'
    _description = 'Registration Card'
    _inherit = ['mail.thread']
    _order = 'reservation_id, id'
    _check_company_auto = True

    reservation_id = fields.Many2one('tk.resort.reservation', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='reservation_id.property_id', store=True, index=True, precompute=True)
    company_id = fields.Many2one(related='reservation_id.company_id', store=True, index=True)
    partner_id = fields.Many2one('res.partner', string='Guest', required=True, ondelete='restrict')
    nationality_id = fields.Many2one('res.country', string='Nationality')
    birthdate = fields.Date(string='Date of Birth')
    document_type = fields.Selection([
        ('passport', 'Passport'), ('id_card', 'Identity Card'), ('driving_licence', 'Driving Licence'),
        ('other', 'Other'),
    ], string='Document')
    document_number = fields.Char()
    document_country_id = fields.Many2one('res.country', string='Issued By')
    document_expiry = fields.Date(string='Valid Until')
    document_image = fields.Binary(string='Document Photo', attachment=True,
                                   help="Kept as long as the property's retention period allows (privacy).")
    document_filename = fields.Char()
    arriving_from = fields.Char()
    going_to = fields.Char(string='Next Destination')
    purpose = fields.Selection([('leisure', 'Leisure'), ('business', 'Business'), ('event', 'Event'),
                                ('other', 'Other')], string='Purpose of Stay')
    marketing_consent = fields.Boolean(help="The guest agrees to receive offers and news.")
    signature = fields.Image(max_width=1024, max_height=1024, copy=False)
    signed_on = fields.Datetime(readonly=True, copy=False)
    signed_via = fields.Selection([('kiosk', 'Kiosk'), ('online', 'Online Check-in')], string='Signed Via',
                                  readonly=True, copy=False,
                                  help="Where the guest signed: empty for the front desk. The Control Room counts "
                                       "the guests who checked in online before coming.")
    details = fields.Properties('Property Details', definition='property_id.tk_registration_definition', copy=True)
    is_complete = fields.Boolean(compute='_compute_is_complete', store=True,
                                 help="Document, nationality and signature are filled in.")

    @api.depends('partner_id', 'reservation_id')
    def _compute_display_name(self):
        """The guest and the booking (Odoo shows "tk.resort.registration,5" otherwise)."""
        for card in self:
            card.display_name = ' · '.join(filter(None, [card.partner_id.name, card.reservation_id.name])) or \
                self.env._("Registration Card")

    @api.depends('document_type', 'document_number', 'nationality_id', 'signature')
    def _compute_is_complete(self):
        for card in self:
            card.is_complete = bool(card.document_type and card.document_number and card.nationality_id
                                    and card.signature)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('partner_id') and vals.get('reservation_id'):
                vals['partner_id'] = self.env['tk.resort.reservation'].browse(vals['reservation_id']).partner_id.id
            partner = self.env['res.partner'].browse(vals.get('partner_id'))
            vals.setdefault('nationality_id', partner.tk_nationality_id.id)
            vals.setdefault('birthdate', partner.tk_birthdate)
        cards = super().create(vals_list)
        cards.filtered('signature')._tk_signed()
        return cards

    def write(self, vals):
        if vals.get('signature') and 'signed_via' not in vals:
            vals = dict(vals, signed_via=False)     # signed again, at the desk
        res = super().write(vals)
        if vals.get('signature'):
            self._tk_signed()
        return res

    def _tk_signed(self):
        """Stamp the signature and carry what the guest declared to the guest profile."""
        for card in self:
            values = {}
            if card.nationality_id and not card.partner_id.tk_nationality_id:
                values['tk_nationality_id'] = card.nationality_id.id
            if card.birthdate and not card.partner_id.tk_birthdate:
                values['tk_birthdate'] = card.birthdate
            if card.marketing_consent and not card.partner_id.tk_marketing_consent:
                values.update(tk_marketing_consent=True,
                              tk_marketing_consent_source=self.env._("Registration card %(reservation)s",
                                                                     reservation=card.reservation_id.name))
            if values:
                card.partner_id.write(values)
            super(TkResortRegistration, card).write({'signed_on': fields.Datetime.now()})
