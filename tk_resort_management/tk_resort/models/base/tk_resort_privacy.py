# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Privacy (plan section 9): a guest may ask what the resort keeps about them, or to be forgotten.

Export: every feature adds its part to `_tk_guest_data()`; the manager downloads it as one JSON file.
Erase: every feature clears its part in `_tk_forget()`. What the accounting must keep (the name and address on
posted invoices, the amounts) stays; the rest goes: contact details, birth date, nationality, preferences,
registration cards and ID photos, messages to the guest app, reviews' words."""
import json

from odoo import fields, models
from odoo.exceptions import UserError

ERASED = '(erased)'


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_erased_on = fields.Datetime(string='Personal Data Erased On', readonly=True, copy=False)

    def _tk_check_privacy_rights(self):
        if not self.env.user.has_group('tk_resort.group_tk_resort_manager'):
            raise UserError(self.env._("Only resort managers export or erase a guest's data."))

    # ------------------------------------------------------------------ export

    def _tk_guest_data(self):
        """{'section': data} about the guest. Hook: each feature adds its section."""
        self.ensure_one()
        return {'profile': {
            'name': self.name, 'email': self.email or '', 'phone': self.phone or '',
            'address': ', '.join(part for part in (self.street, self.street2, self.zip, self.city,
                                                   self.state_id.name, self.country_id.name) if part),
            'language': self.lang or '', 'date_of_birth': str(self.tk_birthdate or ''),
            'nationality': self.tk_nationality_id.name or '', 'vip_level': self.tk_vip_level_id.name or '',
            'preferences': self.tk_guest_tag_ids.mapped('name'), 'preference_notes': self.tk_preferences or '',
            'allergies_and_diet': self.tk_allergies or '',
            'marketing_consent': self.tk_marketing_consent,
            'marketing_consent_changed_on': str(self.tk_marketing_consent_date or ''),
            'marketing_consent_source': self.tk_marketing_consent_source or '',
        }}

    def action_tk_export_guest_data(self):
        """The guest's data as one JSON file, to send them."""
        self.ensure_one()
        self._tk_check_privacy_rights()
        data = dict(self.sudo()._tk_guest_data(), exported_on=str(fields.Datetime.now()),
                    exported_by=self.env.user.name)
        attachment = self.env['ir.attachment'].create({
            'name': self.env._("Guest data %(name)s.json", name=self.name),
            'raw': json.dumps(data, indent=2, ensure_ascii=False, default=str).encode(),
            'mimetype': 'application/json', 'res_model': self._name, 'res_id': self.id,
        })
        self.message_post(body=self.env._("Personal data exported for the guest."))
        return {'type': 'ir.actions.act_url', 'url': f'/web/content/{attachment.id}?download=true', 'target': 'self'}

    # ------------------------------------------------------------------ erase

    def _tk_keeps_accounting(self):
        """True when posted invoices or bills name this partner: their name and address must stay."""
        self.ensure_one()
        return bool(self.env['account.move'].sudo().search_count(
            [('partner_id', '=', self.id), ('state', '=', 'posted')], limit=1))

    def _tk_forget(self):
        """Clear the guest's personal data. Hook: each feature clears its part, then calls super()."""
        for partner in self:
            values = {
                'email': False, 'phone': False, 'website': False, 'comment': False, 'function': False,
                'image_1920': False, 'tk_birthdate': False, 'tk_nationality_id': False, 'tk_vip_level_id': False,
                'tk_guest_tag_ids': [(5, 0, 0)], 'tk_preferences': False, 'tk_allergies': False,
                'tk_marketing_consent': False, 'tk_erased_on': fields.Datetime.now(),
            }
            if not partner._tk_keeps_accounting():
                values.update(name=self.env._("Erased guest %(id)s", id=partner.id), street=False, street2=False,
                              zip=False, city=False, state_id=False, country_id=False, vat=False)
            partner.sudo().write(values)
        return True

    def action_tk_forget_guest(self):
        self._tk_check_privacy_rights()
        for partner in self:
            if partner.user_ids.filtered(lambda user: not user.share):
                raise UserError(self.env._("%(name)s is a user of this database: not a guest to erase.",
                                           name=partner.name))
            partner.sudo()._tk_forget()
            partner.message_post(body=self.env._("Personal data erased at the guest's request by %(user)s.",
                                                 user=self.env.user.name))
        return True
