# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""E-signature with Odoo Sign (plan 15.2, item 3): the registration card, the event quotation, the group contract and
the owner contract are sent to sign.

The record's PDF becomes a Sign template with a signature field in the document's signature box (marked in the PDF,
see `signature_place`); the request goes to the guest, the organiser or the owner, linked to the record. Sign itself
files the signed PDF on the record. Then each document does what signing it means: the registration card takes the
signature (it is complete, the guest profile learns what was declared), the event and the group are confirmed, the
owner contract runs."""
import io
import logging

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tools.pdf import ArrayObject, NameObject, PdfFileReader, PdfFileWriter

_logger = logging.getLogger(__name__)

# the documents mark their signature box with this link when printed with `tk_sign_here` (tk_resort.report_sign_here)
SIGN_HERE = 'https://sign-here.invalid/'
# when a document has no mark: last page, bottom right (fractions of the page)
SIGNATURE_BOX = {'posX': 0.55, 'posY': 0.80, 'width': 0.35, 'height': 0.06}


def signature_place(pdf):
    """(the PDF without the mark, the signature box {page, posX, posY, width, height} as Sign places items: from the
    top left, in fractions of the page). No mark: the PDF as it is, and the bottom right of the last page."""
    try:
        reader = PdfFileReader(io.BytesIO(pdf), strict=False)
        writer = PdfFileWriter()
        place = None
        for number, page in enumerate(reader.pages, start=1):
            annotations = page.get('/Annots')
            if annotations:
                kept = ArrayObject()
                for reference in annotations:
                    annotation = reference.get_object()
                    action = annotation.get('/A')
                    if action and str(action.get('/URI', '')).startswith(SIGN_HERE):
                        box = page.mediabox
                        page_left, page_top = float(box.left), float(box.top)
                        width, height = float(box.width), float(box.height)
                        x1, y1, x2, y2 = (float(value) for value in annotation['/Rect'])
                        left, right, bottom, top = min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2)
                        place = {'page': number, 'posX': (left - page_left) / width, 'posY': (page_top - top) / height,
                                 'width': (right - left) / width, 'height': (top - bottom) / height}
                    else:
                        kept.append(reference)
                page[NameObject('/Annots')] = kept
            writer.add_page(page)
        if not place:
            return pdf, dict(SIGNATURE_BOX, page=len(reader.pages) or 1)
        stream = io.BytesIO()
        writer.write(stream)
        return stream.getvalue(), place
    except Exception:  # noqa: BLE001 - an unreadable PDF still goes out, the field at the bottom right of page 1
        _logger.warning("PDF not readable to find the signature box: bottom right of page 1.", exc_info=True)
        return pdf, dict(SIGNATURE_BOX, page=1)


class TkResortSignMixin(models.AbstractModel):
    _name = 'tk.resort.sign.mixin'
    _description = 'Signed with Odoo Sign'

    tk_sign_request_id = fields.Many2one('sign.request', string='Signature Request', readonly=True, copy=False,
                                         index='btree_not_null')
    tk_sign_state = fields.Selection(related='tk_sign_request_id.state', string='Signature Status')

    def _tk_sign_report(self):
        """The report that prints the document to sign (xml id)."""
        raise NotImplementedError

    def _tk_sign_signer(self):
        raise NotImplementedError

    def _tk_sign_name(self):
        return self.display_name

    def action_tk_send_for_signature(self):
        self.check_access('write')  # what follows runs as superuser: only those who may change the record send it
        role = self.env.ref('sign.sign_item_role_default')
        signature = self.env.ref('sign.sign_item_type_signature')
        Report = self.env['ir.actions.report'].sudo().with_context(force_report_rendering=True, tk_sign_here=True)
        for record in self:
            signer = record._tk_sign_signer()
            if not signer.email:
                raise UserError(self.env._("%(name)s has no e-mail address to receive the document.",
                                           name=signer.display_name))
            if record.tk_sign_request_id.state == 'sent':
                raise UserError(self.env._("%(name)s is already out for signature.", name=record._tk_sign_name()))
            name = record._tk_sign_name()
            pdf, _kind = Report._render_qweb_pdf(record._tk_sign_report(), record.ids)
            pdf, place = signature_place(pdf)
            attachment = self.env['ir.attachment'].sudo().create({
                'name': f"{name}.pdf", 'raw': pdf, 'mimetype': 'application/pdf'})
            template = self.env['sign.template'].sudo().create({
                'name': name, 'document_ids': [Command.create({'attachment_id': attachment.id})]})
            self.env['sign.item'].sudo().create(dict(
                place, document_id=template.document_ids[:1].id, type_id=signature.id, responsible_id=role.id,
                required=True))
            request = self.env['sign.request'].sudo().create({
                'template_id': template.id, 'reference': name, 'reference_doc': f'{record._name},{record.id}',
                'subject': self.env._("%(name)s: your signature, please", name=name),
                'request_item_ids': [Command.create({'partner_id': signer.id, 'role_id': role.id})],
            })
            record.sudo().tk_sign_request_id = request
            record.message_post(body=self.env._("Sent to %(signer)s for signature.", signer=signer.display_name))
        return True

    def action_tk_open_signature(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'res_model': 'sign.request', 'res_id': self.tk_sign_request_id.id,
                'view_mode': 'form'}

    def _tk_signed_with_sign(self, request):
        """The request is fully signed. Hook: what signing the document means."""
        return True


class TkResortRegistration(models.Model):
    _name = 'tk.resort.registration'
    _inherit = ['tk.resort.registration', 'tk.resort.sign.mixin']

    def _tk_sign_report(self):
        return 'tk_resort.action_report_registration_card'

    def _tk_sign_signer(self):
        return self.partner_id

    def _tk_sign_name(self):
        return self.env._("Registration card %(stay)s", stay=self.reservation_id.name)

    def _tk_signed_with_sign(self, request):
        """The card takes the guest's signature, as if signed at the desk: complete, stamped, profile updated."""
        signed = request.request_item_ids.filtered('signature')[:1]
        if signed and not self.signature:
            self.sudo().signature = signed.signature
        return super()._tk_signed_with_sign(request)


class TkResortEvent(models.Model):
    _name = 'tk.resort.event'
    _inherit = ['tk.resort.event', 'tk.resort.sign.mixin']

    def _tk_sign_report(self):
        return 'tk_resort.action_report_tk_resort_event_quote'

    def _tk_sign_signer(self):
        return self.partner_id

    def _tk_sign_name(self):
        return self.env._("Quotation %(event)s", event=self.display_name)

    def _tk_signed_with_sign(self, request):
        """The organiser signed the quotation: the event is confirmed."""
        if self.state == 'quote':
            self.sudo().action_confirm()
            self.message_post(body=self.env._("Confirmed: the organiser signed the quotation."))
        return super()._tk_signed_with_sign(request)


class TkResortGroup(models.Model):
    _name = 'tk.resort.group'
    _inherit = ['tk.resort.group', 'tk.resort.sign.mixin']

    def _tk_sign_report(self):
        return 'tk_resort.action_report_group_contract'

    def _tk_sign_signer(self):
        return self.partner_id

    def _tk_sign_name(self):
        return self.env._("Group contract %(group)s", group=self.name)

    def _tk_signed_with_sign(self, request):
        """The organiser signed: a tentative group is confirmed (its blocks hold their units)."""
        if self.state == 'draft':
            self.sudo().action_confirm()
            self.message_post(body=self.env._("Confirmed: the organiser signed the group contract."))
        return super()._tk_signed_with_sign(request)


class TkResortOwnerContract(models.Model):
    _name = 'tk.resort.owner.contract'
    _inherit = ['tk.resort.owner.contract', 'tk.resort.sign.mixin']

    def _tk_sign_report(self):
        return 'tk_resort.action_report_owner_contract'

    def _tk_sign_signer(self):
        return self.owner_id

    def _tk_sign_name(self):
        return self.env._("Owner contract %(contract)s", contract=self.name)

    def _tk_signed_with_sign(self, request):
        """The owner signed: a draft contract runs."""
        if self.state == 'draft':
            self.sudo().action_activate()
            self.message_post(body=self.env._("Running: the owner signed the contract."))
        return super()._tk_signed_with_sign(request)


class SignRequest(models.Model):
    _inherit = 'sign.request'

    def _sign(self):
        res = super()._sign()
        for model in ('tk.resort.registration', 'tk.resort.event', 'tk.resort.group', 'tk.resort.owner.contract'):
            for record in self.env[model].sudo().search([('tk_sign_request_id', 'in', self.ids)]):
                record._tk_signed_with_sign(record.tk_sign_request_id)
        return res
