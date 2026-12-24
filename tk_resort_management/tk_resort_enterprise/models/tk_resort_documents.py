# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Documents (plan 15.2, item 7): the resort's papers filed per property, in Odoo Documents.

Resort > <property> > Registration Cards (ID data: closed to staff, open to Documents administrators), Contracts
(group and owner contracts), Events (quotations, banquet event orders). Whatever is attached to a registration card,
a group, an owner contract or an event is filed there with its tag and contact: a PDF added in the chatter, the PDF
signed with Sign, the BEO filed when the event is confirmed. The ID photo (a picture on the card, not an
attachment) is filed too, and goes when the card loses it: after the property's retention period, or when the guest
asks to be forgotten (then everything filed from their cards goes)."""
import base64
import mimetypes

from odoo import SUPERUSER_ID, api, fields, models

# kind: (staff access, tag); ID data stays closed to staff
FOLDERS = {
    'cards': ('none', 'tk_resort_enterprise.documents_tag_card'),
    'contracts': ('view', 'tk_resort_enterprise.documents_tag_contract'),
    'events': ('view', 'tk_resort_enterprise.documents_tag_event'),
}


def documents_as_root(env):
    """Documents as the superuser: Documents deletes as the real user even under sudo, and the desk and the privacy
    erase must remove the files they filed (a user without Documents rights included)."""
    return env['documents.document'].with_user(SUPERUSER_ID).with_context(active_test=False)


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_documents_folder_id = fields.Many2one('documents.document', string='Documents Folder', copy=False,
                                             domain="[('type', '=', 'folder')]")
    tk_documents_cards_folder_id = fields.Many2one('documents.document', copy=False)
    tk_documents_contracts_folder_id = fields.Many2one('documents.document', copy=False)
    tk_documents_events_folder_id = fields.Many2one('documents.document', copy=False)

    def _tk_documents_folder(self, kind):
        """The property's folder for `kind` ('cards', 'contracts', 'events'), made the first time."""
        self.ensure_one()
        field = f'tk_documents_{kind}_folder_id'
        if self[field]:
            return self[field]
        Document = self.env['documents.document'].sudo()
        root = self.env.ref('tk_resort_enterprise.documents_folder_resort', raise_if_not_found=False)
        prop = self.sudo()
        if not prop.tk_documents_folder_id:
            prop.tk_documents_folder_id = Document.create({
                'name': self.name, 'type': 'folder', 'folder_id': root.id if root else False, 'owner_id': False,
                'company_id': self.company_id.id, 'access_internal': 'view', 'access_via_link': 'none'})
        names = {'cards': self.env._("Registration Cards"), 'contracts': self.env._("Contracts"),
                 'events': self.env._("Events")}
        prop[field] = Document.create({
            'name': names[kind], 'type': 'folder', 'folder_id': prop.tk_documents_folder_id.id,
            'owner_id': False, 'company_id': self.company_id.id, 'access_internal': FOLDERS[kind][0],
            'access_via_link': 'none'})
        return prop[field]


class TkResortDocumentsMixin(models.AbstractModel):
    """A resort record filed in its property's folder (`_tk_documents_kind`)."""
    _name = 'tk.resort.documents.mixin'
    _inherit = ['documents.mixin']
    _description = 'Filed in the Resort Folders'

    _tk_documents_kind = 'contracts'

    tk_document_count = fields.Integer(compute='_compute_tk_document_count', string='Documents')

    def _compute_tk_document_count(self):
        counts = dict(self.env['documents.document']._read_group(
            [('res_model', '=', self._name), ('res_id', 'in', self.ids)], ['res_id'], ['__count']))
        for record in self:
            record.tk_document_count = counts.get(record.id, 0)

    def _tk_documents_property(self):
        return self.property_id

    def _get_document_folder(self):
        prop = self._tk_documents_property()
        return prop._tk_documents_folder(self._tk_documents_kind) if prop else self.env['documents.document']

    def _get_document_tags(self):
        return self.env.ref(FOLDERS[self._tk_documents_kind][1], raise_if_not_found=False) or \
            self.env['documents.tag']

    def _get_document_partner(self):
        return self.partner_id

    def _get_document_vals_access_rights(self):
        return {'access_internal': FOLDERS[self._tk_documents_kind][0], 'access_via_link': 'none',
                'is_access_via_link_hidden': True}

    def action_tk_open_documents(self):
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id('documents.document_action_preference')
        action['domain'] = ['|', ('type', '=', 'folder'), '&', ('res_model', '=', self._name),
                            ('res_id', '=', self.id)]
        folder = self._get_document_folder()
        action['context'] = {'default_res_model': self._name, 'default_res_id': self.id,
                             'searchpanel_default_user_folder_id': str(folder.id) if folder else False}
        return action


class TkResortRegistration(models.Model):
    _name = 'tk.resort.registration'
    _inherit = ['tk.resort.registration', 'tk.resort.documents.mixin']
    _tk_documents_kind = 'cards'

    @api.model_create_multi
    def create(self, vals_list):
        cards = super().create(vals_list)
        cards.filtered('document_image')._tk_file_id_photo()
        return cards

    def write(self, vals):
        res = super().write(vals)
        if 'document_image' in vals:
            self._tk_file_id_photo()
        return res

    def _tk_id_photo_documents(self):
        tag = self.env.ref('tk_resort_enterprise.documents_tag_id_photo', raise_if_not_found=False)
        if not tag or not self:
            return self.env['documents.document']
        return documents_as_root(self.env).search([
            ('res_model', '=', self._name), ('res_id', 'in', self.ids), ('tag_ids', 'in', tag.ids)])

    def _tk_file_id_photo(self):
        """File the ID photo (a picture on the card) in Documents; removed with it."""
        tag = self.env.ref('tk_resort_enterprise.documents_tag_id_photo', raise_if_not_found=False)
        for card in self:
            filed = card._tk_id_photo_documents()
            filed.unlink()
            folder = card._get_document_folder()
            if not card.document_image or not folder or not tag:
                continue
            raw = base64.b64decode(card.document_image)
            mimetype = self.env['ir.attachment']._compute_mimetype({'raw': raw}) or 'application/octet-stream'
            name = card.document_filename or self.env._("ID %(guest)s %(stay)s%(ext)s", guest=card.partner_id.name,
                                                         stay=card.reservation_id.name,
                                                         ext=mimetypes.guess_extension(mimetype) or '')
            documents_as_root(self.env).with_context(no_document=True).create(dict(
                card._get_document_vals_access_rights(), name=name, raw=raw, mimetype=mimetype,
                folder_id=folder.id, owner_id=False, partner_id=card.partner_id.id, tag_ids=[(6, 0, tag.ids)],
                res_model=card._name, res_id=card.id))


class TkResortGroup(models.Model):
    _name = 'tk.resort.group'
    _inherit = ['tk.resort.group', 'tk.resort.documents.mixin']
    _tk_documents_kind = 'contracts'


class TkResortOwnerContract(models.Model):
    _name = 'tk.resort.owner.contract'
    _inherit = ['tk.resort.owner.contract', 'tk.resort.documents.mixin']
    _tk_documents_kind = 'contracts'

    def _get_document_partner(self):
        return self.owner_id


class TkResortEvent(models.Model):
    _name = 'tk.resort.event'
    _inherit = ['tk.resort.event', 'tk.resort.documents.mixin']
    _tk_documents_kind = 'events'

    def action_confirm(self):
        quotes = self.filtered(lambda event: event.state == 'quote')
        res = super().action_confirm()
        quotes.filtered(lambda event: event.state == 'confirmed')._tk_file_beo()
        return res

    def _tk_file_beo(self):
        """The banquet event order as confirmed, filed with the event (Documents files it in Events)."""
        Report = self.env['ir.actions.report'].sudo()
        for event in self:
            content, _kind = Report._render_qweb_pdf('tk_resort.action_report_tk_resort_event_beo', event.ids)
            event.message_post(body=self.env._("Banquet event order filed (confirmed)."),
                               attachments=[(self.env._("BEO %(event)s.pdf", event=event.reference), content)])


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _tk_forget(self):
        """Forgotten: the documents filed from the guest's registration cards go too (ID, signed cards)."""
        cards = self.env['tk.resort.registration'].sudo().search([('partner_id', 'in', self.ids)])
        if cards:
            documents_as_root(self.env).search(
                [('res_model', '=', cards._name), ('res_id', 'in', cards.ids)]).unlink()
        return super()._tk_forget()
