# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The website booking engine: search a stay, choose a unit type and a rate plan, add activities and spa
treatments (the trip builder), leave a hold and pay the deposit online with the resort's own payment provider.

A booking is a short hold committed in its own request (ADR-003): two guests racing for the last unit, one
wins, the other is told at once. The deposit paid online confirms it (`_invoice_paid_hook`); an unpaid hold
expires and frees the unit and the add-ons."""
import math
from datetime import timedelta

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_web_published = fields.Boolean(string='Sold on the Website', copy=False)
    tk_web_deposit_percent = fields.Float(
        string='Deposit Online', default=30.0,
        help="Share of the stay paid online to confirm a website booking (the resort's payment provider). 0: "
             "confirmed at once, paid at the resort.")
    tk_web_hold_minutes = fields.Integer(string='Minutes to Pay', default=60,
                                         help="How long the units are held while the guest pays the deposit.")
    tk_web_max_nights = fields.Integer(string='Longest Online Stay', default=30)
    tk_web_terms = fields.Html(string='Booking Conditions', translate=True, sanitize=True)


class TkResortUnitType(models.Model):
    _inherit = 'tk.resort.unit.type'

    tk_web_published = fields.Boolean(string='Sold on the Website', default=True)


class TkResortRatePlan(models.Model):
    _inherit = 'tk.resort.rate.plan'

    tk_web_published = fields.Boolean(string='Sold on the Website', copy=False,
                                      help="Offered on the booking site (its restrictions apply).")


class TkResortReservation(models.Model):
    _name = 'tk.resort.reservation'
    _inherit = ['tk.resort.reservation', 'portal.mixin']

    def _compute_access_url(self):
        super()._compute_access_url()
        for reservation in self:
            reservation.access_url = f'/resort/booking/{reservation.id}'

    def write(self, vals):
        expiring = self.browse()
        if vals.get('state') in ('draft', 'cancelled'):
            expiring = self.filtered(lambda r: r.state == 'hold' and r.source_id == self.env.ref(
                'tk_resort.booking_source_website', raise_if_not_found=False))
        res = super().write(vals)
        # a website hold that runs out (or is cancelled) gives back the add-ons it took
        for reservation in expiring:
            reservation.tk_activity_booking_ids.filtered(lambda b: b.state == 'confirmed').action_cancel()
            reservation.tk_spa_booking_ids.filtered(lambda b: b.state == 'confirmed').action_cancel()
        return res


class TkResortBookingEngine(models.AbstractModel):
    _name = 'tk.resort.booking.engine'
    _description = 'Website Booking Engine'

    @api.model
    def _tk_properties(self, company=None):
        domain = [('tk_web_published', '=', True)]
        if company:
            domain.append(('company_id', '=', company.id))
        return self.env['tk.resort.property'].sudo().search(domain)

    @api.model
    def _tk_check_request(self, prop, date_from, date_to, adults, children):
        if not prop or not prop.tk_web_published:
            raise UserError(self.env._("This resort is not taking bookings online."))
        today = prop.business_date or fields.Date.context_today(self)
        if not date_from or not date_to or date_to <= date_from:
            raise ValidationError(self.env._("Choose a departure after the arrival."))
        if date_from < today:
            raise ValidationError(self.env._("Choose an arrival from %(today)s on.", today=today))
        if (date_to - date_from).days > (prop.tk_web_max_nights or 30):
            raise ValidationError(self.env._("Book %(nights)s nights at most online; write to us for longer stays.",
                                             nights=prop.tk_web_max_nights or 30))
        if adults < 1 or children < 0 or adults + children > 20:
            raise ValidationError(self.env._("A stay is for one adult at least."))

    @api.model
    def _tk_search(self, prop, date_from, date_to, adults=2, children=0):
        """[{'unit_type', 'free', 'offers': [{'plan', 'quote', 'cancel', 'free_until'}]}]: the unit types free on
        every night with the published plans that can sell them, cheapest first. `cancel`: 'free' (no policy),
        'until' (free until `free_until`, still ahead) or 'fee'."""
        prop = prop.sudo()
        self._tk_check_request(prop, date_from, date_to, adults, children)
        types = self.env['tk.resort.unit.type'].sudo().search([
            ('property_id', '=', prop.id), ('tk_web_published', '=', True), ('booking_mode', '=', 'night'),
            ('max_adults', '>=', adults), ('max_occupancy', '>=', adults + children)])
        if not types:
            return []
        free = self.env['tk.resort.availability'].sudo()._tk_free(types, date_from, date_to)
        plans = self.env['tk.resort.rate.plan'].sudo().search([('property_id', '=', prop.id),
                                                               ('tk_web_published', '=', True)])
        Pricing = self.env['tk.resort.pricing'].sudo()
        results = []
        for unit_type in types:
            left = min(free.get(unit_type.id) or [0])
            if left < 1:
                continue
            offers = []
            for plan in plans.filtered(lambda p: not p.unit_type_ids or unit_type in p.unit_type_ids):
                quote = Pricing._tk_quote(plan, unit_type, date_from, date_to, adults, children)
                if quote['bookable']:
                    policy = plan.cancel_policy_id
                    free_until = policy._tk_free_until(date_from) if policy else False
                    if free_until and free_until < prop.business_date:
                        free_until = False  # the free window is already over
                    offers.append({'plan': plan, 'quote': quote, 'free_until': free_until,
                                   'cancel': 'free' if not policy else 'until' if free_until else 'fee'})
            if offers:
                offers.sort(key=lambda offer: offer['quote']['total'])
                results.append({'unit_type': unit_type, 'free': left, 'offers': offers})
        results.sort(key=lambda result: result['offers'][0]['quote']['total'])
        return results

    @api.model
    def _tk_night_price(self, result, nights):
        """What the cheapest offer of a result costs a night, on average."""
        return result['offers'][0]['quote']['room_total'] / max(nights, 1)

    @api.model
    def _tk_filter_options(self, results, nights):
        """What the filters of the site offer for these results. A choice every result has would filter nothing, so
        it is left out; a filter with no choice left does not show."""
        def chips(groups, total, order=None, limit=None):
            counts = {}
            for records in groups:
                for record in records:
                    counts[record] = counts.get(record, 0) + 1
            kept = sorted((record for record, count in counts.items() if count < total), key=order)
            return [{'id': record.id, 'name': record.name, 'count': counts[record]} for record in kept[:limit]]

        total = len(results)
        offers = [offer for result in results for offer in result['offers']]
        options = {
            'categories': chips([result['unit_type'].category_id for result in results], total, lambda r: r.sequence),
            'zones': chips([result['unit_type'].unit_ids.zone_id for result in results], total, lambda r: r.name),
            'amenities': chips([result['unit_type'].amenity_ids for result in results], total,
                               lambda amenity: (not amenity.is_highlight, amenity.sequence), limit=10),
            'meals': chips([offer['plan'].meal_plan_id for offer in offers], len(offers), lambda r: r.sequence),
            'free_cancel': len({offer['cancel'] == 'fee' for offer in offers}) > 1,
            'price_min': 0, 'price_max': 0, 'price_step': 0, 'areas': [],
        }
        prices = [self._tk_night_price(result, nights) for result in results if result['offers']]
        if len(prices) > 1 and min(prices) < max(prices):
            step = next(step for step in (1, 5, 10, 25, 50, 100, 250, 500, 1000, 5000, 10000, 50000)
                        if (max(prices) - min(prices)) / step <= 20)
            options.update(price_min=math.floor(min(prices) / step) * step,
                           price_max=math.ceil(max(prices) / step) * step, price_step=step)
        areas = [result['unit_type'].area for result in results if result['unit_type'].area]
        if len(areas) > 1 and min(areas) < max(areas):
            step = next(step for step in (10, 25, 50, 100, 200, 250, 500, 1000, 5000)
                        if (max(areas) - min(areas)) / step <= 4)
            options['areas'] = list(range((math.floor(min(areas) / step) + 1) * step, math.ceil(max(areas)), step))
        return options

    @api.model
    def _tk_filter(self, results, filters, nights):
        """The results the guest's filters keep, with the offers they keep, in the order asked for. `filters`: ids
        under category, zone, amenity and meal; min_area, max_price (0: any), free_cancel, sort. Several choices of a
        type or place: any of them; several amenities: all of them."""
        priced = filters['free_cancel'] or filters['meal'] or filters['max_price']
        kept = []
        for result in results:
            unit_type, offers = result['unit_type'], result['offers']
            if filters['category'] and unit_type.category_id.id not in filters['category']:
                continue
            if filters['zone'] and not set(filters['zone']) & set(unit_type.unit_ids.zone_id.ids):
                continue
            if set(filters['amenity']) - set(unit_type.amenity_ids.ids):
                continue
            if filters['min_area'] and unit_type.area < filters['min_area']:
                continue
            if filters['free_cancel']:
                offers = [offer for offer in offers if offer['cancel'] != 'fee']
            if filters['meal']:
                offers = [offer for offer in offers if offer['plan'].meal_plan_id.id in filters['meal']]
            result = {**result, 'offers': offers}
            if priced and not offers:
                continue
            if filters['max_price'] and self._tk_night_price(result, nights) > filters['max_price']:
                continue
            kept.append(result)
        if filters['sort'] == 'area':
            kept.sort(key=lambda result: -result['unit_type'].area)
        elif filters['sort'] == 'price_desc':
            kept.sort(key=lambda result: -(self._tk_night_price(result, nights) if result['offers'] else 0))
        return kept

    @api.model
    def _tk_extras(self, prop, date_from, date_to, full=False, limit=40):
        """What the trip builder offers for the stay: activity sessions with seats (`full`: those without too),
        spa treatments."""
        start = fields.Datetime.to_datetime(date_from)
        end = fields.Datetime.to_datetime(date_to) + timedelta(days=1)
        domain = [('property_id', '=', prop.id), ('state', '=', 'scheduled'),
                  ('start', '>=', max(start, prop._tk_now())), ('start', '<', end)]
        if not full:
            domain.append(('seats_left', '>', 0))
        sessions = self.env['tk.resort.activity.session'].sudo().search(domain, limit=limit)
        treatments = self.env['tk.resort.spa.treatment'].sudo().search([('property_id', '=', prop.id)])
        return {'sessions': sessions, 'treatments': treatments.filtered('therapist_ids')}

    @api.model
    def _tk_spa_slots(self, prop, treatments, date_from, date_to, per_day=3):
        """A few free times per treatment and day of the stay: [(treatment, start (UTC), local label)]."""
        Spa = self.env['tk.resort.spa.booking'].sudo()
        tz = pytz.timezone(prop.tz or 'UTC')
        now = prop._tk_now()
        slots = []
        for treatment in treatments:
            for offset in range((date_to - date_from).days):
                day = date_from + timedelta(days=offset)
                for start, _therapist, _room in Spa._tk_free_slots(treatment, day)[::4][:per_day]:
                    if start > now:
                        local = pytz.utc.localize(start).astimezone(tz)
                        slots.append((treatment, start, local.strftime('%a %d %b, %H:%M')))
        return slots

    @api.model
    def _tk_partner(self, guest):
        email = (guest.get('email') or '').strip().lower()
        name = (guest.get('name') or '').strip()
        if not name or not email or '@' not in email:
            raise ValidationError(self.env._("Give your name and e-mail address."))
        Partner = self.env['res.partner'].sudo()
        partner = Partner.search([('email', '=ilike', email), ('tk_is_guest', '=', True)], limit=1)
        values = {'phone': guest.get('phone') or False, 'country_id': guest.get('country_id') or False}
        if partner:
            partner.write({key: value for key, value in values.items() if value and not partner[key]})
            return partner
        return Partner.create({'name': name, 'email': email, 'tk_is_guest': True, **values})

    @api.model
    def _tk_book(self, prop, unit_type, plan, date_from, date_to, adults, children, guest, request_note=None,
                 sessions=None, spa=None, expected_arrival=None):
        """The hold of a website booking, its add-ons, and how it is paid: (reservation, payment url or False).
        `sessions`: [(session, participants)]; `spa`: [(treatment, start)]; `expected_arrival`: when the guest
        expects to arrive ("15:30"), empty for the check-in time."""
        prop = prop.sudo()
        self._tk_check_request(prop, date_from, date_to, adults, children)
        if unit_type.property_id != prop or not unit_type.tk_web_published:
            raise UserError(self.env._("This unit type is not sold online."))
        if plan.property_id != prop or not plan.tk_web_published:
            raise UserError(self.env._("This rate is not sold online."))
        partner = self._tk_partner(guest)
        Reservation = self.env['tk.resort.reservation'].sudo()
        reservation = Reservation.create({
            'property_id': prop.id, 'partner_id': partner.id, 'rate_plan_id': plan.id,
            'source_id': self.env.ref('tk_resort.booking_source_website').id, 'guest_note': request_note or False,
            'tk_expected_arrival': self._tk_arrival_time(expected_arrival),
            'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'rate_plan_id': plan.id, 'date_from': date_from,
                                 'date_to': date_to, 'adults': adults, 'children': children})],
        })
        reservation.action_hold()
        reservation.hold_until = fields.Datetime.now() + timedelta(minutes=prop.tk_web_hold_minutes or 60)
        for session, participants in sessions or []:
            self.env['tk.resort.activity.booking'].sudo().create({
                'session_id': session.id, 'reservation_id': reservation.id, 'partner_id': partner.id,
                'adults': max(1, min(int(participants), adults + children))})
        Spa = self.env['tk.resort.spa.booking'].sudo()
        for treatment, start in spa or []:
            slot = next((s for s in Spa._tk_free_slots(treatment, start.date(), partner=partner) if s[0] == start), None)
            if not slot:
                raise UserError(self.env._("%(treatment)s is no longer free at that time.", treatment=treatment.name))
            Spa.create({'treatment_id': treatment.id, 'reservation_id': reservation.id, 'partner_id': partner.id,
                        'start': start, 'therapist_id': slot[1].id, 'room_id': slot[2].id})
        payment_url = self._tk_take_deposit(reservation)
        reservation.message_post(body=self.env._("Booked on the website."))
        return reservation, payment_url

    @api.model
    def _tk_arrival_times(self):
        """The times a guest may say they arrive ([(value, label)]: every half hour), as the reservation keeps
        them; none chosen means the property's check-in time."""
        return self.env['tk.resort.reservation']._fields['tk_expected_arrival']._description_selection(self.env)

    @api.model
    def _tk_arrival_time(self, value):
        """A posted arrival time as the reservation keeps it: one of the half hours, else False (the check-in
        time)."""
        value = (value or '').strip() if isinstance(value, str) else ''
        return value if value in dict(self._tk_arrival_times()) else False

    @api.model
    def _tk_deposit_percent(self, prop):
        """The deposit a website booking pays online: the property's, if its company has a payment provider."""
        providers = self.env['payment.provider'].sudo().search_count([
            # 20.0: no state; active, installed, and published (what a guest can pay with)
            ('is_published', '=', True), '|', ('module_state', '=', 'installed'), ('module_id', '=', False), ('company_id', '=', prop.company_id.id)])
        return prop.tk_web_deposit_percent if providers else 0.0

    @api.model
    def _tk_take_deposit(self, reservation):
        """With a deposit and an online payment provider: the deposit invoice and its payment link. Otherwise the
        booking is confirmed and paid at the resort."""
        percent = self._tk_deposit_percent(reservation.property_id)
        if not percent:
            reservation.action_confirm()
            return False
        amount = reservation.currency_id.round(reservation.amount_total * percent / 100)
        invoice = reservation._tk_main_folio()._tk_create_deposit_invoice(amount)
        return invoice._get_portal_payment_link()
