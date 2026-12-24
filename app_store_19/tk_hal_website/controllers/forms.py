"""Website forms -> CRM leads.

Every HAL form (request a quotation, financing request, after-sales and contact
messages) posts its answers here as JSON-RPC. The answers are checked on the server
(required fields, e-mail, consent, lengths, spam trap, signed opening time, limits per
session and per visitor: models/hal_form_guard.py) before a lead is created with
sudo(): visitors themselves have no access to the CRM.
"""
import logging
import re
import time
from urllib.parse import parse_qs

from markupsafe import Markup

from odoo import SUPERUSER_ID, fields, http
from odoo.fields import Domain
from odoo.http import request
from odoo.tools.translate import LazyTranslate
from werkzeug.datastructures import MultiDict

_lt = LazyTranslate(__name__)
_logger = logging.getLogger(__name__)

EMAIL = re.compile(r'^[^@\s<>"]+@[^@\s<>"]+\.[^@\s<>"]+$')
HONEYPOT = 'hal_website_url'          # hidden field: people leave it empty, spam bots fill it
RATE_WINDOW, RATE_MAX = 600, 5        # at most 5 forms per visitor session in 10 minutes
MAX_TEXT, MAX_MESSAGE, MAX_VALUES = 300, 5000, 30

FORMS = {
    'quotation': {'page': 'quotation', 'title': _lt('Quotation request'), 'tag': 'tk_hal_website.crm_tag_quotation',
                  'required': ('full-name', 'email', 'phone', 'country', 'interest', 'details', 'agree')},
    'financing': {'page': 'financing', 'title': _lt('Financing request'), 'tag': 'tk_hal_website.crm_tag_financing',
                  'required': ('full-name', 'email', 'phone', 'country', 'contact-method', 'interest', 'details',
                               'agree')},
    'after_sales': {'page': 'after_sales', 'title': _lt('After-sales message'), 'tag': 'tk_hal_website.crm_tag_after_sales',
                    'required': ('full-name', 'email', 'company', 'phone', 'vehicle-reg', 'mileage', 'subject',
                                 'message', 'agree')},
    'contact': {'page': 'contact', 'title': _lt('Contact message'), 'tag': 'tk_hal_website.crm_tag_contact',
                'required': ('full-name', 'email', 'phone', 'subject', 'message', 'agree')},
    # CR9: name + phone, then WhatsApp opens; team and extra tags of the Request Quotation page
    'whatsapp': {'page': 'quotation', 'title': _lt('WhatsApp enquiry'), 'tag': 'tk_hal_website.crm_tag_whatsapp',
                 'required': ('full-name', 'phone')},
}
# input name -> (lead field, label of the summary in the lead description)
TEXT_INPUTS = {
    'full-name': ('contact_name', _lt('Full name')),
    'email': ('email_from', _lt('Email')),
    'phone': ('phone', _lt('Phone')),
    'company': ('partner_name', _lt('Company')),
    'city': ('city', _lt('City')),
    'contact-method': ('hal_contact_method', _lt('Preferred contact')),
    'vehicle-model': ('hal_vehicle_model', _lt('Vehicle model')),
    'seating': ('hal_seating', _lt('Seating')),
    'budget': ('hal_budget', _lt('Budget')),
    'deposit': ('hal_deposit', _lt('Deposit')),
    'term': ('hal_term', _lt('Repayment term')),
    'timeline': ('hal_timeline', _lt('Target delivery')),
    'source': ('hal_heard_from', _lt('Heard about us via')),
    'vehicle-reg': ('hal_vehicle_reg', _lt('Vehicle registration')),
    'mileage': ('hal_mileage', _lt('Mileage (km)')),
    'estimator': ('hal_estimator', _lt('Estimator figures')),
}
MULTI_INPUTS = {'interest': ('hal_interest', _lt('Interested in')), 'extras': ('hal_extras', _lt('Extras'))}


def _clean(values):
    """{name: [str, ...]} with bounded sizes, whatever the visitor sent."""
    if not isinstance(values, dict):
        return {}
    clean = {}
    for name, raw in list(values.items())[:60]:
        if not isinstance(name, str) or len(name) > 40:
            continue
        items = raw if isinstance(raw, list) else [raw]
        limit = MAX_MESSAGE if name in ('details', 'message') else MAX_TEXT
        clean[name] = [str(v).strip()[:limit] for v in items[:MAX_VALUES] if isinstance(v, (str, int, float))]
    return clean


class HalForms(http.Controller):

    @http.route('/hal/form/submit', type='jsonrpc', auth='public', website=True, methods=['POST'])
    def hal_form_submit(self, form=None, values=None, **kw):
        env = request.env
        spec = FORMS.get(form)
        if not spec:
            return {'ok': False, 'message': env._('This form is not available.')}
        values = _clean(values)
        first = {name: vals[0] if vals else '' for name, vals in values.items()}
        if first.get(HONEYPOT):
            return {'ok': True}                       # silently dropped
        guard = env['hal.form.throttle'].sudo()
        opened = guard._hal_check_token(first.get('hal_t'))
        if opened == 'bad':
            return {'ok': True}                       # not sent from a page of the site: silently dropped
        if opened == 'fast':
            return {'ok': False, 'message': env._('Please take a moment to check your answers, then send the form '
                                                  'again.')}
        if opened == 'old':
            return {'ok': False, 'message': env._('This page has been open for a long time. Please reload it, then '
                                                  'send the form again.')}
        visitor = guard._hal_visitor(request.httprequest.remote_addr)
        now = time.time()
        stamps = [t for t in request.session.get('hal_form_posts', []) if now - t < RATE_WINDOW]
        if len(stamps) >= RATE_MAX or not guard._hal_allowed(visitor):
            return {'ok': False, 'message': env._('You have sent several forms in a short time. Please try again in a '
                                                  'few minutes, or call us.')}
        errors = self._hal_validate(spec, values, first)
        if errors:
            return {'ok': False, 'errors': errors, 'message': env._('Please check the highlighted fields.')}
        result = {'ok': True}
        if form == 'whatsapp':
            whatsapp_url = self._hal_whatsapp(first)['url']
            if not whatsapp_url:
                return {'ok': False, 'message': env._('WhatsApp is not available, please use the online form.')}
            result['whatsapp_url'] = whatsapp_url
        # created like Odoo's own website forms: by the system (visitors have no CRM access), without
        # subscribing it, assigned by the page's team or the website's CRM settings (never the visitor)
        lead_vals, rows = self._hal_lead_vals(form, spec, values, first)
        lead = env['crm.lead'].with_user(SUPERUSER_ID).with_context(mail_create_nosubscribe=True).create(lead_vals)
        if form != 'whatsapp':                        # the WhatsApp enquiry asks no email address
            self._hal_send_confirmation(lead, spec, rows)
        stamps.append(now)
        request.session['hal_form_posts'] = stamps
        guard._hal_count(visitor)
        return result

    @staticmethod
    def _hal_send_confirmation(lead, spec, rows):
        """D2: the confirmation email to the visitor. Never blocks the form: the lead is saved and the visitor
        gets the thank-you even when the email cannot be prepared (the error is logged)."""
        page = request.website.hal_page(spec['page']).sudo()
        try:
            with request.env.cr.savepoint():
                lead.sudo()._hal_send_confirmation(page, spec['title'], rows)
        except Exception:
            _logger.exception("HAL form confirmation of lead %s could not be prepared", lead.id)

    @staticmethod
    def _hal_whatsapp(first):
        """What the WhatsApp enquiry is about (the query of the quote link that was clicked) and the
        wa.me link of the current website (CR9)."""
        from odoo.addons.tk_hal_website.controllers.main import HALWebsite  # noqa: PLC0415
        query = MultiDict(parse_qs((first.get('quote') or '').lstrip('?')[:500]))
        prefill = HALWebsite._hal_quotation_prefill(query)
        website = request.website
        target = prefill.get('vehicle') or prefill['products'][:1]
        path = first.get('page') or '/'
        path = target.website_url if target else (path if path.startswith('/') and not path.startswith('//') else '/')
        url = website.get_base_url() + path
        return {'prefill': prefill, 'item': prefill['item'], 'page_url': url,
                'url': website.hal_page('global').hal_whatsapp_url(first.get('full-name'), prefill['item'], url)}

    def _hal_validate(self, spec, values, first):
        env = request.env
        errors = {}
        for name in spec['required']:
            if not any(values.get(name, [])):
                errors[name] = env._('This field is required')
        email = first.get('email')
        if email and not EMAIL.match(email):
            errors['email'] = env._('Enter a valid email address')
        quantity = first.get('quantity')
        if quantity and (not quantity.isdigit() or not 1 <= int(quantity) <= 999):
            errors['quantity'] = env._('Enter a number between 1 and 999')
        return errors

    def _hal_lead_vals(self, form, spec, values, first):
        """Values of the lead, and the (label, value) answers summarised in its description (also the answers
        of the confirmation email, D2)."""
        env = request.env
        website = request.website
        page = website.hal_page(spec['page']).sudo()
        rows = []
        team = (page.form_team_id if page else env['crm.team']) or website.crm_default_team_id.sudo()
        vals = {'hal_form': form, 'type': self._hal_lead_type(team), 'company_id': website.company_id.id,
                'team_id': team.id, 'user_id': website.crm_default_user_id.id,
                'hal_consent_date': fields.Datetime.now()}
        for name, (fname, label) in TEXT_INPUTS.items():
            if first.get(name):
                vals[fname] = first[name]
                rows.append((str(label), first[name]))
        for name, (fname, label) in MULTI_INPUTS.items():
            joined = ', '.join(v for v in values.get(name, []) if v)
            if joined:
                vals[fname] = joined
                rows.append((str(label), joined))
        if first.get('country'):
            rows.append((env._('Country'), first['country']))
            country = env['res.country'].sudo().search([('name', '=ilike', first['country'])], limit=1)
            vals['country_id'] = country.id or False
        if first.get('quantity'):
            vals['hal_quantity'] = int(first['quantity'])
            rows.append((env._('Quantity'), first['quantity']))
        if form in ('quotation', 'financing'):
            vals['hal_financing'] = bool(first.get('financing'))
            rows.append((env._('Interested in financing'), env._('Yes') if vals['hal_financing'] else env._('No')))
        if first.get('subject'):
            rows.append((env._('Subject'), first['subject']))
        office = self._hal_office(website, first.get('office'))
        if office:
            vals['hal_office_id'] = office.id
            rows.append((env._('Preferred office'), office.hal_title()))
        elif first.get('office'):
            rows.append((env._('Preferred office'), first['office']))
        vehicle = self._hal_vehicle(first.get('hal_vehicle'), first.get('vehicle-model'))
        if vehicle:
            vals['hal_vehicle_id'] = vehicle.id
        products = self._hal_products(website, values.get('hal_product', []))
        if products:
            vals['hal_product_ids'] = [(6, 0, products.ids)]
            rows.append((env._('Accessories'), ', '.join(products.mapped('name'))))

        if form == 'whatsapp':
            whatsapp = self._hal_whatsapp(first)
            prefill = whatsapp['prefill']
            if prefill.get('vehicle'):
                vals['hal_vehicle_id'] = prefill['vehicle'].id
            if prefill['products']:
                vals['hal_product_ids'] = [(6, 0, prefill['products'].ids)]
            if whatsapp['item']:
                vals['hal_interest'] = whatsapp['item']
                rows.append((env._('Asked about'), whatsapp['item']))
            rows.append((env._('Page'), whatsapp['page_url']))
            rows.append((env._('Next step'), env._('The visitor continues in WhatsApp')))
            first = dict(first, subject=whatsapp['item'] or first.get('full-name'))
        about = first.get('subject') or ', '.join(values.get('interest', [])) or first.get('full-name')
        vals['name'] = '%s: %s' % (spec['title'], about) if about else str(spec['title'])
        message = first.get('details') or first.get('message') or ''
        body = Markup('').join(Markup('<p>%s</p>') % line for line in message.split('\n') if line.strip())
        table = Markup('').join(Markup('<tr><td><b>%s</b></td><td>%s</td></tr>') % (label, value)
                                for label, value in rows)
        vals['description'] = body + (Markup('<table>%s</table>') % table if table else Markup(''))

        tags = env.ref(spec['tag'], raise_if_not_found=False)
        tag_ids = (tags.ids if tags else []) + (page.form_tag_ids.ids if page else [])
        if tag_ids:
            vals['tag_ids'] = [(6, 0, tag_ids)]
        medium = env.ref('utm.utm_medium_website', raise_if_not_found=False)
        source = env.ref('tk_hal_website.utm_source_hal_website', raise_if_not_found=False)
        vals.update({'medium_id': medium.id if medium else False, 'source_id': source.id if source else False})
        return vals, rows

    @staticmethod
    def _hal_lead_type(team):
        """A lead when the CRM (or the team) uses leads, else an opportunity (like Odoo's own forms)."""
        if team:
            return 'lead' if team.use_leads else 'opportunity'
        use_leads = request.env.ref('crm.group_use_lead', raise_if_not_found=False)
        user_group = request.env.ref('base.group_user')
        return 'lead' if use_leads and use_leads in user_group.sudo().all_implied_ids else 'opportunity'

    @staticmethod
    def _hal_office(website, value):
        if not value or not value.isdigit():
            return None
        offices = website.hal_offices().filtered('id')
        return offices.filtered(lambda o: o.id == int(value))[:1] or None

    @staticmethod
    def _hal_vehicle(vehicle_id, model_name):
        Vehicle = request.env['hal.vehicle']
        visible = Vehicle._hal_visible_domain(request.website)
        if vehicle_id and vehicle_id.isdigit():
            vehicle = Vehicle.search(Domain.AND([visible, [('id', '=', int(vehicle_id))]]), limit=1)
            if vehicle:
                return vehicle
        if model_name:
            return Vehicle.search(Domain.AND([visible, [('name', '=', model_name)]]), limit=1) or None
        return None

    @staticmethod
    def _hal_products(website, ids):
        ids = [int(i) for i in ids if i.isdigit()][:20]
        if not ids:
            return None
        return request.env['product.template'].search(Domain.AND([website._hal_product_domain(), [('id', 'in', ids)]]))
