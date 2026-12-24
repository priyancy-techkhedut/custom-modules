"""D5: showroom booking (/book-a-visit).

The page offers the offices of the website that take visits (HAL Website > Global > Offices > Showroom Booking),
then the days with a free time, the free times and the visitor's details. Times are read from the server
(/book-a-visit/slots) and the visit is sent to /book-a-visit/submit, with the spam protection of the forms (signed
opening time, hidden trap field, limits per session and per visitor). The server checks everything again and books
as the system (models/hal_booking.py): visitors have no access to the visits. The confirmation email carries a
private link to cancel the visit (/book-a-visit/cancel/<token>).
"""
import re
import time
from datetime import date, datetime

from babel.dates import format_date
from werkzeug.exceptions import NotFound

from odoo import SUPERUSER_ID, http
from odoo.fields import Domain
from odoo.http import request

from odoo.addons.tk_hal_website.controllers.forms import EMAIL, HONEYPOT, RATE_MAX, RATE_WINDOW, _clean
from odoo.addons.tk_hal_website.models.hal_booking import HalBookingError, _babel_locale

DAY_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
SLOT_RE = re.compile(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$')
REQUIRED = ('full-name', 'email', 'phone', 'agree')


def _sitemap_booking(env, rule, qs):
    """The booking page is in the sitemap only while an office of the website takes visits."""
    if env['website'].get_current_website().hal_booking_offices() and (not qs or qs.lower() in '/book-a-visit'):
        yield {'loc': '/book-a-visit'}


class HalBookingController(http.Controller):

    @staticmethod
    def _hal_office(office_id):
        """An office of the current website that takes visits, or None."""
        try:
            office_id = int(office_id)
        except (TypeError, ValueError):
            return None
        return request.website.hal_booking_offices().filtered(lambda office: office.id == office_id)[:1] or None

    @staticmethod
    def _hal_vehicle(vehicle_id):
        """A vehicle the visitor may see on this website, or None."""
        value = str(vehicle_id or '')
        if not value.isdigit():
            return None
        Vehicle = request.env['hal.vehicle']
        return Vehicle.search(Domain.AND([Vehicle._hal_visible_domain(request.website),
                                          [('id', '=', int(value))]]), limit=1) or None

    @http.route(['/book-a-visit'], type='http', auth='public', website=True, sitemap=_sitemap_booking,
                methods=['GET'])
    def hal_booking(self, office=None, vehicle=None, **kw):
        website = request.website
        offices = website.hal_booking_offices()
        if not offices:
            raise NotFound()
        Vehicle = request.env['hal.vehicle']
        return request.render('tk_hal_website.page_booking', {
            'main_object': website.hal_page('booking'),
            'hal_bk_offices': offices,
            'hal_bk_office': self._hal_office(office) or (offices if len(offices) == 1 else None),
            'hal_bk_vehicles': Vehicle.search(Vehicle._hal_visible_domain(website)),
            'hal_bk_vehicle': self._hal_vehicle(vehicle),
        })

    @http.route('/book-a-visit/slots', type='jsonrpc', auth='public', website=True, methods=['POST'])
    def hal_booking_slots(self, office_id=None, day=None, **kw):
        """Without `day`: the days with a free time; with `day` (YYYY-MM-DD): its free times (office's local time)."""
        env = request.env
        office = self._hal_office(office_id)
        if not office:
            return {'ok': False, 'message': env._('This office does not take visits any more. Please reload the page.')}
        locale = _babel_locale(env.lang)
        if day:
            try:
                when = date.fromisoformat(day) if isinstance(day, str) and DAY_RE.match(day) else None
            except ValueError:
                when = None
            if not when:
                return {'ok': False, 'message': env._('Please choose a day.')}
            times = office._hal_free_slots(day=when).get(when, [])
            return {'ok': True, 'day': day, 'label': format_date(when, 'EEEE d MMMM', locale=locale),
                    'slots': [{'value': t.strftime('%Y-%m-%d %H:%M'), 'label': t.strftime('%H:%M')} for t in times]}
        free = office._hal_free_slots()
        return {'ok': True, 'days': [{
            'value': current.isoformat(),
            'weekday': format_date(current, 'EEE', locale=locale),
            'day': format_date(current, 'd', locale=locale),
            'month': format_date(current, 'MMM', locale=locale),
            'label': format_date(current, 'EEEE d MMMM', locale=locale),
            'count': len(times),
        } for current, times in sorted(free.items())]}

    @http.route('/book-a-visit/submit', type='jsonrpc', auth='public', website=True, methods=['POST'])
    def hal_booking_submit(self, office_id=None, slot=None, values=None, **kw):
        env = request.env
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
                                                  'book again.')}
        visitor = guard._hal_visitor(request.httprequest.remote_addr)
        now = time.time()
        stamps = [t for t in request.session.get('hal_form_posts', []) if now - t < RATE_WINDOW]
        if len(stamps) >= RATE_MAX or not guard._hal_allowed(visitor):
            return {'ok': False, 'message': env._('You have sent several forms in a short time. Please try again in a '
                                                  'few minutes, or call us.')}
        office = self._hal_office(office_id)
        if not office:
            return {'ok': False, 'message': env._('This office does not take visits any more. Please reload the page.')}
        try:
            local = datetime.strptime(slot, '%Y-%m-%d %H:%M') if isinstance(slot, str) and SLOT_RE.match(slot) \
                else None
        except ValueError:
            local = None
        if not local:
            return {'ok': False, 'slot_taken': True, 'message': env._('Please choose a time.')}
        errors = {name: env._('This field is required') for name in REQUIRED if not first.get(name)}
        if first.get('email') and not EMAIL.match(first['email']):
            errors['email'] = env._('Enter a valid email address')
        vehicle = self._hal_vehicle(first.get('vehicle'))
        if first.get('vehicle') and not vehicle:
            errors['vehicle'] = env._('Choose a vehicle of the list')
        if errors:
            return {'ok': False, 'errors': errors, 'message': env._('Please check the highlighted fields.')}
        try:
            booking = env['hal.booking'].with_user(SUPERUSER_ID)._hal_book(request.website, office, local, {
                'name': first['full-name'], 'email': first['email'], 'phone': first['phone'],
                'vehicle_id': vehicle.id if vehicle else False, 'message': first.get('message'), 'lang': env.lang,
            })
        except HalBookingError as error:
            if error.code == 'limit':
                return {'ok': False, 'message': env._('You already have several visits booked. Please cancel one with '
                                                      'the link of its confirmation email, or call us.')}
            return {'ok': False, 'slot_taken': True,
                    'message': env._('Sorry, this time is no longer free. Please choose another time.')}
        stamps.append(now)
        request.session['hal_form_posts'] = stamps
        guard._hal_count(visitor)
        when = booking._hal_when(env.lang)
        return {'ok': True, 'summary': {'office': office.hal_title(), 'date': when['date'], 'time': when['time_zone']}}

    @http.route('/book-a-visit/cancel/<string:token>', type='http', auth='public', website=True, sitemap=False,
                methods=['GET', 'POST'])
    def hal_booking_cancel(self, token, **kw):
        """The private link of the confirmation email: shows the visit, a click on the button (form post with CSRF)
        cancels it. Unknown link or another website's visit: page not found."""
        booking = request.env['hal.booking']._hal_from_token(token)
        if not booking or booking.website_id != request.website:
            raise NotFound()
        cancelled = False
        if request.httprequest.method == 'POST' and booking.hal_can_cancel():
            booking._hal_cancel(by_visitor=True)
            cancelled = True
        response = request.render('tk_hal_website.page_booking_cancel', {
            'main_object': request.website.hal_page('booking'),
            'hal_bk_booking': booking,
            'hal_bk_when': booking._hal_when(request.env.lang),
            'hal_bk_rows': booking._hal_rows(request.env.lang),
            'hal_bk_cancelled': cancelled,
        })
        # the address is a key: never sent to other sites (Referer), never indexed
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['X-Robots-Tag'] = 'noindex, nofollow'
        return response
