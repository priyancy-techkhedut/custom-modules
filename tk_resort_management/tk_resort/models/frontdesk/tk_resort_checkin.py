# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Self check-in: what a guest fills alone, on the lobby kiosk or on the phone before arrival (online
check-in): the registration card (ID scanned or typed, a photo of it, the property's own fields, a signature),
a payment when the property asks for one, then the check-in itself with the same rules as at the desk."""
import base64
import hashlib
import hmac
import secrets
from datetime import date, timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

CARD_FIELDS = ('document_type', 'document_number', 'document_expiry', 'birthdate', 'arriving_from', 'going_to',
               'purpose', 'marketing_consent')
MAX_IMAGE = 6 * 1024 * 1024
FIND_LIMIT = 15        # wrong searches on a kiosk within LOCK_MINUTES before it pauses
LOCK_MINUTES = 10


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_registration_text = fields.Html(
        string='Text Above the Signature', translate=True, sanitize=True,
        help="House rules, privacy notice: what the guest accepts by signing the registration card.")


class TkResortKiosk(models.Model):
    """A tablet in the lobby where guests check themselves in. Its secret address is opened once on the
    tablet, which then shows only the check-in."""
    _name = 'tk.resort.kiosk'
    _description = 'Check-in Kiosk'
    _check_company_auto = True

    name = fields.Char(required=True, default=lambda self: self.env._("Lobby Kiosk"))
    property_id = fields.Many2one('tk.resort.property', required=True, ondelete='cascade', check_company=True,
                                  default=lambda self: self.env['tk.resort.property'].search([], limit=1))
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    active = fields.Boolean(default=True)
    token = fields.Char(copy=False, readonly=True, default=lambda self: secrets.token_urlsafe(24),
                        groups='tk_resort.group_tk_resort_manager')
    url = fields.Char(string='Address', compute='_compute_url', groups='tk_resort.group_tk_resort_manager',
                      help="Open it once on the tablet (full screen, or add it to the home screen).")
    payment = fields.Selection([('none', 'Paid at the Desk'), ('optional', 'Offered'), ('required', 'Required')],
                               string='Payment at Check-in', default='none', required=True,
                               help="Offered or required: the guest pays what is left of the stay on their phone "
                                    "(a QR code to the resort's online payment).")
    idle_seconds = fields.Integer(string='Back to Start After', default=90,
                                  help="Seconds without a touch: the kiosk forgets the guest and starts again.")
    failed_count = fields.Integer(readonly=True, copy=False)
    failed_since = fields.Datetime(readonly=True, copy=False)
    business_date = fields.Date(related='property_id.business_date', string='Checks In Arrivals Of')
    arrival_count = fields.Integer(compute='_compute_arrival_count', string='Confirmed Arrivals')

    _token = models.UniqueIndex('(token)')

    @api.depends('property_id.business_date')
    def _compute_arrival_count(self):
        """The bookings _tk_find can find today: confirmed, arriving on the business date."""
        Reservation = self.env['tk.resort.reservation']
        for kiosk in self:
            kiosk.arrival_count = Reservation.search_count([
                ('property_id', '=', kiosk.property_id.id), ('state', '=', 'confirmed'),
                ('date_from', '=', kiosk.business_date)]) if kiosk.property_id else 0

    def _compute_url(self):
        base = self.env['ir.config_parameter'].sudo().get_str('web.base.url', '')
        for kiosk in self:
            kiosk.url = f"{base}/tk_resort/kiosk/{kiosk.sudo().token}"

    def action_new_token(self):
        """The tablet was lost or replaced: a new address, the old one stops working."""
        for kiosk in self:
            kiosk.sudo().token = secrets.token_urlsafe(24)
        return True

    def action_open(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': f"/tk_resort/kiosk/{self.sudo().token}", 'target': 'new'}

    # ------------------------------------------------------------------ guests at the kiosk

    def _tk_stay_key(self, reservation):
        """Proof, for the next steps, that this guest found this stay here today (expires with the day)."""
        message = f"{reservation.id}:{reservation.property_id.business_date}".encode()
        return hmac.new(self.sudo().token.encode(), message, hashlib.sha256).hexdigest()[:32]

    def _tk_stay(self, stay_id, key):
        reservation = self.env['tk.resort.reservation'].sudo().browse(int(stay_id or 0)).exists()
        if not reservation or reservation.property_id != self.property_id or not key \
                or not hmac.compare_digest(self._tk_stay_key(reservation), str(key)):
            raise UserError(self.env._("This check-in has expired: please start again."))
        return reservation

    def _tk_find(self, name, reference):
        """The arrival of today with this booking number (or the channel's) and this name in the guest's name."""
        self.ensure_one()
        kiosk = self.sudo()
        now = fields.Datetime.now()
        if kiosk.failed_since and kiosk.failed_since < now - timedelta(minutes=LOCK_MINUTES):
            kiosk.write({'failed_count': 0, 'failed_since': False})
        if kiosk.failed_count >= FIND_LIMIT:
            raise UserError(self.env._("Please see the front desk."))
        name, reference = (name or '').strip(), (reference or '').strip()
        if len(name) < 2 or len(reference) < 3:
            raise UserError(self.env._("Type your last name and your booking number."))
        day = self.property_id.business_date
        candidates = self.env['tk.resort.reservation'].sudo().search([
            ('property_id', '=', self.property_id.id), ('state', '=', 'confirmed'), ('date_from', '=', day),
            '|', '|', ('name', '=ilike', reference), ('name', '=ilike', f'%/{reference}'),
            ('external_ref', '=ilike', reference)])
        found = candidates.filtered(lambda r: name.casefold() in (r.partner_id.name or '').casefold())[:1]
        if not found:
            kiosk.write({'failed_count': kiosk.failed_count + 1, 'failed_since': kiosk.failed_since or now})
            raise UserError(self.env._("We could not find a booking arriving today with these details. Check them, "
                                       "or see the front desk."))
        return found


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    # ------------------------------------------------------------------ what the check-in screens show

    def _tk_checkin_payload(self):
        """The stay, the card as filled so far and the questions of the property, for the check-in app."""
        self.ensure_one()
        stay = self.sudo()
        prop = stay.property_id
        card = stay._tk_checkin_card(create=False)
        Card = self.env['tk.resort.registration']
        selection = lambda field: [[key, label] for key, label in Card._fields[field]._description_selection(self.env)]
        definition = prop.tk_registration_definition or []
        return {
            'stay': {
                'id': stay.id, 'name': stay.name, 'guest': stay.partner_id.name, 'email': stay.partner_id.email or '',
                'phone': stay.partner_id.phone or '', 'date_from': fields.Date.to_string(stay.date_from),
                'date_to': fields.Date.to_string(stay.date_to), 'nights': stay.nights, 'adults': stay.adults,
                'children': stay.children, 'units': stay.unit_names or '',
                'types': ', '.join(stay.line_ids.unit_type_id.mapped('name')), 'state': stay.state,
                'arrival_today': stay.date_from == prop.business_date,
            },
            'property': {'name': prop.name, 'check_in': prop.check_in_label, 'check_out': prop.check_out_label,
                         'text': prop.tk_registration_text or ''},
            'card': {
                **{name: self._tk_checkin_value(card[name]) for name in CARD_FIELDS},
                'nationality': (card.nationality_id or stay.partner_id.tk_nationality_id).code or '',
                'document_country': card.document_country_id.code or '',
                'details': dict(card.details or {}) if card else {},
                'signed': bool(card.signature),
                'has_photo': bool(card.document_image),
            },
            'questions': [{'name': item['name'], 'string': item.get('string') or item['name'], 'type': item.get('type'),
                           'selection': item.get('selection') or []}
                          for item in definition if item.get('type') in ('char', 'text', 'integer', 'float',
                                                                          'boolean', 'selection', 'date')],
            'document_types': selection('document_type'),
            'purposes': selection('purpose'),
            'countries': [[country.code, country.name] for country in self.env['res.country'].sudo().search([])],
        }

    @api.model
    def _tk_checkin_value(self, value):
        return fields.Date.to_string(value) if isinstance(value, date) else value

    def _tk_checkin_card(self, create=True):
        """The main guest's registration card of this stay."""
        self.ensure_one()
        card = self.registration_ids.filtered(lambda c: c.partner_id == self.partner_id)[:1]
        if not card and create:
            card = self.env['tk.resort.registration'].sudo().create({'reservation_id': self.id,
                                                                     'partner_id': self.partner_id.id})
        return card

    # ------------------------------------------------------------------ filling the card

    def _tk_checkin_register(self, values, source):
        """Write the card from the check-in app. Required: a document and a signature (photo optional)."""
        self.ensure_one()
        stay = self.sudo()
        if stay.state not in ('confirmed', 'checked_in'):
            raise UserError(self.env._("This booking cannot be checked in any more: please see the front desk."))
        values = values if isinstance(values, dict) else {}
        Country = self.env['res.country'].sudo()
        country = lambda code: Country.search([('code', '=', str(code or '').upper())], limit=1).id if code else False
        card_values = {}
        for name in CARD_FIELDS:
            if name in values:
                value = values[name]
                if name in ('document_expiry', 'birthdate'):
                    value = self._tk_checkin_date(value)
                elif name == 'marketing_consent':
                    value = bool(value)
                else:
                    value = str(value).strip()[:120] if value else False
                card_values[name] = value
        if 'nationality' in values:
            card_values['nationality_id'] = country(values['nationality'])
        if 'document_country' in values:
            card_values['document_country_id'] = country(values['document_country'])
        if not card_values.get('document_type') or not card_values.get('document_number'):
            raise ValidationError(self.env._("Give the type and number of your passport or ID card."))
        if values.get('document_image'):
            card_values['document_image'] = self._tk_checkin_image(values['document_image'])
            card_values['document_filename'] = f"{stay.name.replace('/', '-')}-id.jpg"
        if not values.get('signature'):
            raise ValidationError(self.env._("Sign the registration card."))
        card_values['signature'] = self._tk_checkin_image(values['signature'])
        card_values['signed_via'] = source if source in ('kiosk', 'online') else False
        if isinstance(values.get('details'), dict):
            allowed = {item['name'] for item in stay.property_id.tk_registration_definition or []}
            card_values['details'] = {key: value for key, value in values['details'].items() if key in allowed}
        card = stay._tk_checkin_card()
        card.write(card_values)
        partner = stay.partner_id
        contact = {key: str(values[key]).strip()[:120] for key in ('email', 'phone') if values.get(key)}
        if contact:
            partner.sudo().write({key: value for key, value in contact.items() if not partner[key]})
        how = dict(self._tk_checkin_sources()).get(source, source)
        card.message_post(body=self.env._("Filled and signed by the guest (%(how)s)%(scan)s.", how=how,
                                          scan=self.env._(", passport read by the camera") if values.get('scanned')
                                          else ''))
        return card

    @api.model
    def _tk_checkin_sources(self):
        return [('kiosk', self.env._("kiosk")), ('online', self.env._("online check-in"))]

    @api.model
    def _tk_checkin_date(self, value):
        try:
            return fields.Date.to_date(value) if value else False
        except (TypeError, ValueError):
            raise ValidationError(self.env._("A date is not valid: %(value)s", value=value))

    @api.model
    def _tk_checkin_image(self, data):
        """A base64 image from the browser (a data: URL or plain base64), checked and size-limited."""
        data = str(data or '')
        if data.startswith('data:'):
            data = data.split(',', 1)[-1]
        try:
            raw = base64.b64decode(data, validate=True)
        except (ValueError, TypeError):
            raise ValidationError(self.env._("The image could not be read."))
        if len(raw) > MAX_IMAGE or not (raw.startswith(b'\x89PNG') or raw.startswith(b'\xff\xd8')):
            raise ValidationError(self.env._("The image could not be read."))
        return base64.b64encode(raw).decode()

    # ------------------------------------------------------------------ paying

    def _tk_checkin_due(self):
        """What is left to pay of the stay before arriving: the stay minus the deposits paid."""
        self.ensure_one()
        stay = self.sudo()
        paid = sum(stay.folio_ids.mapped('amount_deposit_paid'))
        return stay.currency_id.round(max(stay.amount_total - paid, 0.0))

    def _tk_checkin_payment(self):
        """{'due', 'currency', 'url', 'paid'}: the online payment of what is left (an unpaid deposit invoice of
        that amount, made once), or no url when the company takes no online payment."""
        self.ensure_one()
        stay = self.sudo()
        due = stay._tk_checkin_due()
        result = {'due': due, 'currency': stay.currency_id.name, 'url': False, 'paid': not due}
        if not due:
            return result
        providers = self.env['payment.provider'].sudo().search_count([
            # 20.0: no state; active, installed, and published (what a guest can pay with)
            ('is_published', '=', True), '|', ('module_state', '=', 'installed'), ('module_id', '=', False), ('company_id', '=', stay.company_id.id)])
        if not providers:
            return result
        open_deposit = stay.folio_ids.invoice_ids.filtered(
            lambda move: move.tk_is_deposit and move.state == 'posted'
            and move.payment_state not in ('paid', 'in_payment', 'reversed'))[:1]
        invoice = open_deposit or stay._tk_main_folio()._tk_create_deposit_invoice(due)
        result['url'] = invoice._get_portal_payment_link()
        return result

    # ------------------------------------------------------------------ the check-in

    def _tk_self_check_in(self, source):
        """Check in like the desk would. When something only staff can solve is missing (the room is not ready
        yet), the guest is registered and the desk is told: {'done', 'units', 'pass', 'message'}."""
        self.ensure_one()
        stay = self.sudo()
        if stay.state == 'checked_in':
            return stay._tk_checkin_done()
        try:
            with self.env.cr.savepoint():
                stay.action_check_in()
        except UserError as error:
            note = self.env._("Registered at the %(how)s; not checked in: %(reason)s",
                              how=dict(self._tk_checkin_sources()).get(source, source), reason=str(error))
            stay.message_post(body=note)
            stay.activity_schedule('mail.mail_activity_data_todo', summary=self.env._("Finish a self check-in"),
                                   note=note, user_id=(stay.property_id.manager_id or self.env.ref('base.user_admin')).id)
            return {'done': False, 'units': stay.unit_names or '', 'pass': False,
                    'message': self.env._("You are registered. Your room is being prepared: please see the front "
                                          "desk, they have everything.")}
        stay.message_post(body=self.env._("Checked in by the guest (%(how)s).",
                                          how=dict(self._tk_checkin_sources()).get(source, source)))
        return stay._tk_checkin_done()

    def _tk_checkin_done(self):
        return {'done': True, 'units': self.unit_names or '', 'pass': self.tk_pass_token or False, 'message': ''}
