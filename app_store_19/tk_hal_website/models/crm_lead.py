import logging
from datetime import timedelta

from markupsafe import Markup, escape

from odoo import _, fields, models
from odoo.tools import email_normalize, formataddr

_logger = logging.getLogger(__name__)

# D2: the forms are public, so one address gets at most this many confirmation emails a day (spam protection on
# top of the limits per visitor of the forms)
ACK_DAILY_LIMIT = 3
ACK_NAME_MAX = 80

HAL_FORMS = [
    ('quotation', 'Request a Quotation'),
    ('financing', 'Financing Request'),
    ('after_sales', 'After-Sales Message'),
    ('contact', 'Contact Message'),
    ('whatsapp', 'WhatsApp Enquiry'),
    ('booking', 'Showroom Visit'),     # D5: /book-a-visit (hal.booking)
]


class CrmLead(models.Model):
    """Answers of the HAL website forms (the standard lead fields hold name, e-mail,
    phone, company, country, city and the message)."""
    _inherit = 'crm.lead'

    hal_form = fields.Selection(HAL_FORMS, string='Website Form', readonly=True, index=True)
    hal_vehicle_id = fields.Many2one('hal.vehicle', string='Vehicle', ondelete='set null')
    hal_product_ids = fields.Many2many('product.template', 'hal_crm_lead_product_rel', 'lead_id', 'product_id',
                                       string='Accessories')
    hal_vehicle_model = fields.Char(string='Vehicle Model')
    hal_quantity = fields.Integer(string='Quantity')
    hal_interest = fields.Char(string='Interested In')
    hal_seating = fields.Char(string='Seating')
    hal_extras = fields.Char(string='Extras')
    hal_budget = fields.Char(string='Budget')
    hal_deposit = fields.Char(string='Deposit')
    hal_term = fields.Char(string='Repayment Term')
    hal_timeline = fields.Char(string='Target Delivery')
    hal_heard_from = fields.Char(string='Heard About Us Via')
    hal_contact_method = fields.Char(string='Preferred Contact')
    hal_financing = fields.Boolean(string='Interested in Financing')
    hal_vehicle_reg = fields.Char(string='Vehicle Registration')
    hal_mileage = fields.Char(string='Mileage (km)')
    hal_office_id = fields.Many2one('hal.office', string='Preferred Office', ondelete='set null')
    hal_estimator = fields.Text(string='Estimator Figures')
    hal_consent_date = fields.Datetime(string='Consent Given On', readonly=True,
                                       help='The visitor accepted the privacy policy and terms of service.')
    hal_ack_date = fields.Datetime(string='Confirmation Email Sent', readonly=True, copy=False,
                                   help='The confirmation email of the website form was sent to the visitor (D2).')
    hal_booking_ids = fields.One2many('hal.booking', 'lead_id', string='Showroom Visits', readonly=True)

    def _hal_send_confirmation(self, page, form_title, rows=None):
        """D2: queue the confirmation email of a HAL website form to the visitor, in the HAL email layout, with the
        texts of the form's page (settings per website). The email is kept on the lead (chatter).

        :param page: the hal.page of the form (its Confirmation Email settings)
        :param form_title: name of the form shown to the visitor ({form})
        :param rows: (label, value) answers summarised under the text when the page says so
        :return: the mail.mail, empty when nothing is sent (switched off, no / blacklisted address, daily limit)
        """
        self.ensure_one()
        Mail = self.env['mail.mail'].sudo()
        email = email_normalize(self.email_from)
        if not page or not page.form_ack_send or not email:
            return Mail
        if self.env['mail.blacklist'].sudo().search_count([('email', '=', email)]):
            return Mail
        since = fields.Datetime.now() - timedelta(days=1)
        sent = self.sudo().with_context(active_test=False).search_count(
            [('email_normalized', '=', email), ('hal_ack_date', '>', since)])
        if sent >= ACK_DAILY_LIMIT:
            _logger.info("HAL form confirmation of lead %s not sent: daily limit of the address reached", self.id)
            return Mail
        website = page.website_id
        company = website.company_id
        sender = company.email_formatted or self.env['ir.mail_server'].sudo()._get_default_from_address()
        if not sender:
            _logger.warning("HAL form confirmation of lead %s not sent: the company %s has no email address",
                            self.id, company.name)
            return Mail
        name = ' '.join((self.contact_name or '').split())[:ACK_NAME_MAX]   # one line: also used in the headers
        words = {'{name}': name, '{form}': str(form_title), '{website}': website.name or '',
                 '{company}': company.name or ''}
        subject = ' '.join(str(page.hal_v('form_ack_subject') or form_title).split())
        body = str(page.hal_v('form_ack_body') or '')
        for key, value in words.items():
            subject = subject.replace(key, value)
            body = body.replace(key, escape(value))
        body = Markup(body)
        rows = list(rows or []) if page.form_ack_answers else []
        summary = Markup('')
        if rows:
            summary = Markup('<table>%s</table>') % Markup('').join(
                Markup('<tr><td><b>%s</b></td><td>%s</td></tr>') % (label, value) for label, value in rows)
        mail = Mail.create({
            'subject': subject,
            'body': body + summary,                                          # shown in the lead's chatter
            'body_html': website._hal_mail_html(subject, body, rows, _('Your request')),   # what the visitor gets
            'email_from': sender,
            'email_to': formataddr((name, email)),
            'reply_to': page.form_ack_reply_to or sender,
            'model': self._name,
            'res_id': self.id,
            'author_id': company.partner_id.id,
            'auto_delete': False,
        })
        self.sudo().hal_ack_date = fields.Datetime.now()
        return mail
