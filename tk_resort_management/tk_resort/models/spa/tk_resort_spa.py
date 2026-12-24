# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The spa: a treatment takes a qualified therapist (an employee, within their working hours and not on leave) and
a place in a spa room, plus a cleaning buffer after. Bookings never overlap for a therapist, never overfill a room;
the guest's preferences (pressure, therapist, health notes) travel with the booking; done, it is charged to the
folio."""
from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import formatLang

PRESSURES = [('light', 'Light pressure'), ('medium', 'Medium pressure'), ('firm', 'Firm pressure')]
GENDERS = [('female', 'Female'), ('male', 'Male')]


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    tk_spa_treatment_ids = fields.Many2many('tk.resort.spa.treatment', 'tk_resort_spa_treatment_therapist_rel',
                                            'employee_id', 'treatment_id', string='Spa Treatments')
    tk_therapist_gender = fields.Selection(
        GENDERS, string='Gender for Guest Requests',
        help="Used only to honour a guest's request for a female or a male therapist.")


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_spa_pressure = fields.Selection(PRESSURES, string='Massage Pressure')
    tk_spa_therapist_gender = fields.Selection(GENDERS, string='Therapist', help="Empty: no preference.")
    tk_spa_notes = fields.Text(string='Spa Notes', groups='tk_resort.group_tk_resort_activities',
                               help="Allergies, injuries, pregnancy: seen by the spa team only.")


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_spa_open = fields.Float(string='Spa Opens', default=9.0)
    tk_spa_close = fields.Float(string='Spa Closes', default=20.0)


class HrEmployeePublic(models.Model):
    """What the spa and the desk read of a therapist (they are not HR users: Odoo gives them the public profile)."""
    _inherit = 'hr.employee.public'

    tk_spa_treatment_ids = fields.Many2many('tk.resort.spa.treatment', 'tk_resort_spa_treatment_therapist_rel',
                                            'employee_id', 'treatment_id', string='Spa Treatments', readonly=True)
    tk_therapist_gender = fields.Selection(GENDERS, string='Gender for Guest Requests', readonly=True)


class TkResortSpaRoom(models.Model):
    _name = 'tk.resort.spa.room'
    _description = 'Spa Room'
    _order = 'sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    capacity = fields.Integer(string='Guests at Once', default=1, required=True, help="2 for a couples' room.")
    active = fields.Boolean(default=True)


class TkResortSpaTreatment(models.Model):
    _name = 'tk.resort.spa.treatment'
    _description = 'Spa Treatment'
    _order = 'sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    product_id = fields.Many2one('product.product', string='Charged As', required=True, ondelete='restrict',
                                 check_company=True, domain="[('sale_ok', '=', True)]",
                                 help="Its price is the price per guest.")
    duration = fields.Integer(string='Minutes', default=60, required=True)
    buffer = fields.Integer(string='Cleaning Minutes', default=15, help="The room and the therapist rest after.")
    persons = fields.Integer(string='Guests', default=1, required=True, help="2 for a couples' treatment.")
    therapist_ids = fields.Many2many('hr.employee', 'tk_resort_spa_treatment_therapist_rel', 'treatment_id',
                                     'employee_id', string='Therapists', check_company=True)
    room_ids = fields.Many2many('tk.resort.spa.room', 'tk_resort_spa_treatment_room_rel', 'treatment_id', 'room_id',
                                string='Spa Rooms', help="Empty: any room of the property.")
    description = fields.Html(translate=True)


class TkResortSpaBooking(models.Model):
    _name = 'tk.resort.spa.booking'
    _description = 'Spa Booking'
    _inherit = ['mail.thread', 'tk.resort.day.board']
    _order = 'start desc, id desc'
    _check_company_auto = True

    name = fields.Char(compute='_compute_name', store=True, precompute=True)
    treatment_id = fields.Many2one('tk.resort.spa.treatment', required=True, ondelete='restrict', index=True)
    property_id = fields.Many2one(related='treatment_id.property_id', store=True, index=True)
    # the current company until the treatment is chosen: the stay (and the therapist, the room) can be
    # chosen first
    company_id = fields.Many2one('res.company', compute='_compute_company_id', store=True, index=True,
                                 precompute=True)
    currency_id = fields.Many2one(related='treatment_id.currency_id')
    partner_id = fields.Many2one('res.partner', string='Guest', required=True, tracking=True)
    reservation_id = fields.Many2one('tk.resort.reservation', string='Stay', index=True, check_company=True,
                                     help="Charged to this stay's folio when done.")
    start = fields.Datetime(required=True, index=True, tracking=True)
    end = fields.Datetime(compute='_compute_end', store=True, precompute=True, required=True)
    busy_until = fields.Datetime(compute='_compute_end', store=True, precompute=True,
                                 help="End plus the cleaning buffer.")
    therapist_id = fields.Many2one(
        'hr.employee', string='Therapist', required=True, tracking=True, check_company=True, index=True,
        domain="treatment_id and [('tk_spa_treatment_ids', 'in', [treatment_id])] "
               "or [('tk_spa_treatment_ids', '!=', False)]")
    room_id = fields.Many2one('tk.resort.spa.room', string='Spa Room', required=True, check_company=True, index=True,
                              domain="property_id and [('property_id', '=', property_id)] or []",
                              group_expand='_read_group_room_ids')
    persons = fields.Integer(related='treatment_id.persons', store=True)
    amount = fields.Monetary(compute='_compute_amount', store=True, readonly=False, precompute=True)
    state = fields.Selection([('confirmed', 'Confirmed'), ('done', 'Done'), ('no_show', 'No-show'),
                              ('cancelled', 'Cancelled')], default='confirmed', required=True, tracking=True, index=True)
    pressure = fields.Selection(related='partner_id.tk_spa_pressure', readonly=False)
    therapist_gender = fields.Selection(related='partner_id.tk_spa_therapist_gender', readonly=False,
                                        string='Therapist Requested')
    note = fields.Text()
    folio_line_id = fields.Many2one('tk.resort.folio.line', string='Posting', readonly=True, copy=False)
    unit_names = fields.Char(related='reservation_id.unit_names', string='Unit')

    _end_after_start = models.Constraint('CHECK("end" > start)', 'A treatment ends after it starts.')

    @api.model
    def _read_group_room_ids(self, rooms, domain):
        """The day board shows every spa room, the free ones too: a column to book into."""
        return rooms.search([])

    @api.depends('treatment_id.company_id')
    def _compute_company_id(self):
        for booking in self:
            booking.company_id = booking.treatment_id.company_id or booking.env.company

    @api.depends('treatment_id.name', 'partner_id.name')
    def _compute_name(self):
        for booking in self:
            booking.name = ' · '.join(filter(None, [booking.treatment_id.name, booking.partner_id.name]))

    @api.depends('start', 'treatment_id.duration', 'treatment_id.buffer')
    def _compute_end(self):
        for booking in self:
            if booking.start:
                booking.end = booking.start + timedelta(minutes=booking.treatment_id.duration or 60)
                booking.busy_until = booking.end + timedelta(minutes=booking.treatment_id.buffer or 0)
            else:
                booking.end = booking.busy_until = False

    @api.depends('treatment_id.product_id.lst_price', 'treatment_id.persons')
    def _compute_amount(self):
        for booking in self:
            booking.amount = booking.treatment_id.product_id.lst_price * (booking.treatment_id.persons or 1)

    @api.onchange('reservation_id')
    def _onchange_reservation_id(self):
        if self.reservation_id:
            self.partner_id = self.reservation_id.partner_id

    @api.onchange('treatment_id', 'start')
    def _onchange_tk_pick(self):
        """A new booking: the treatment and the time chosen, a therapist and a room free then (the guest's wish for a
        female or male therapist first) fill in themselves."""
        if self._origin or not (self.treatment_id and self.start) or (self.therapist_id and self.room_id):
            return
        therapists = self.therapist_id
        if not therapists and self.therapist_gender:   # the wish as the form shows it
            therapists = self.treatment_id.therapist_ids.filtered(
                lambda t: t.tk_therapist_gender == self.therapist_gender)
            if not therapists:
                return
        pick = self._tk_pick(self.treatment_id, self.start, therapist=therapists or None, room=self.room_id or None)
        if pick:
            self.therapist_id, self.room_id = pick

    @api.model_create_multi
    def create(self, vals_list):
        bookings = super().create(vals_list)
        bookings._tk_check()
        return bookings

    def write(self, vals):
        res = super().write(vals)
        if {'start', 'treatment_id', 'therapist_id', 'room_id', 'state'} & vals.keys():
            self._tk_check()
        return res

    # ------------------------------------------------------------------ rules

    def _tk_check(self):
        for booking in self.filtered(lambda b: b.state == 'confirmed'):
            reason = booking._tk_conflict(booking.treatment_id, booking.start, booking.therapist_id, booking.room_id,
                                          exclude=booking, lock=True)
            if reason:
                raise UserError(reason)

    @api.model
    def _tk_busy(self, therapists, rooms, start, end):
        """The bookings of these therapists and rooms and the therapists' working hours from `start` to `end` (UTC,
        naive), read once to check many slots (`_tk_conflict(busy=...)`)."""
        bookings = self.search([('state', '=', 'confirmed'), ('start', '<', end), ('busy_until', '>', start),
                                '|', ('therapist_id', 'in', therapists.ids), ('room_id', 'in', rooms.ids)])
        work = {}
        utc_start, utc_end = pytz.utc.localize(start), pytz.utc.localize(end)
        for calendar, group in therapists.grouped('resource_calendar_id').items():
            if calendar and not calendar._is_flexible():
                intervals = calendar._work_intervals_batch(
                    utc_start, utc_end, resources_per_tz=group.resource_id._get_resources_per_tz())
                for therapist in group:
                    work[therapist.id] = [(begin, stop) for begin, stop, _meta in intervals[therapist.resource_id.id]]
        return {'bookings': bookings, 'work': work}

    @api.model
    def _tk_conflict(self, treatment, start, therapist, room, exclude=None, lock=False, busy=None):
        """Why this therapist and room cannot take this treatment at `start` (UTC, naive), or False. `busy`: what
        `_tk_busy` read for a period around `start`, instead of reading it again."""
        end = start + timedelta(minutes=treatment.duration)
        busy_until = end + timedelta(minutes=treatment.buffer or 0)
        if therapist not in treatment.therapist_ids:
            return self.env._("%(therapist)s does not give %(treatment)s.", therapist=therapist.name,
                              treatment=treatment.name)
        if treatment.room_ids and room not in treatment.room_ids:
            return self.env._("%(treatment)s is not given in %(room)s.", treatment=treatment.name, room=room.name)
        if room.capacity < treatment.persons:
            return self.env._("%(room)s is too small for %(treatment)s.", room=room.name, treatment=treatment.name)
        if lock:
            # two desks booking the same therapist or room at the same moment wait for each other
            self.env.cr.execute("SELECT id FROM hr_employee WHERE id = %s FOR UPDATE", [therapist.id])
            self.env.cr.execute("SELECT id FROM tk_resort_spa_room WHERE id = %s FOR UPDATE", [room.id])
            self.env.flush_all()
        if busy is None:
            overlapping = self.search([('id', 'not in', (exclude or self).ids), ('state', '=', 'confirmed'),
                                       ('start', '<', busy_until), ('busy_until', '>', start),
                                       '|', ('therapist_id', '=', therapist.id), ('room_id', '=', room.id)])
        else:
            excluded = set((exclude or self).ids)
            overlapping = busy['bookings'].filtered(
                lambda b: b.id not in excluded and b.start < busy_until and b.busy_until > start
                and (b.therapist_id == therapist or b.room_id == room))
        if overlapping.filtered(lambda b: b.therapist_id == therapist):
            return self.env._("%(therapist)s is busy then.", therapist=therapist.name)
        if sum(overlapping.filtered(lambda b: b.room_id == room).mapped('persons')) + treatment.persons > room.capacity:
            return self.env._("%(room)s is taken then.", room=room.name)
        calendar = therapist.resource_calendar_id
        if calendar and not calendar._is_flexible():
            utc_start, utc_end = pytz.utc.localize(start), pytz.utc.localize(end)
            if busy is None:
                intervals = calendar._work_intervals_batch(
                    utc_start, utc_end, resources_per_tz=therapist.resource_id._get_resources_per_tz())
                intervals = [(begin, stop) for begin, stop, _meta in intervals[therapist.resource_id.id]]
            else:
                intervals = busy['work'].get(therapist.id, [])
            if not any(begin <= utc_start and stop >= utc_end for begin, stop in intervals):
                return self.env._("%(therapist)s does not work then.", therapist=therapist.name)
        return False

    @api.model
    def _tk_free_slots(self, treatment, day, partner=None, step=30):
        """[(start, therapist, room)] for `day` (the property's date), within the spa's hours, a therapist of the
        gender the guest asks for if any. Start times are UTC, naive."""
        prop = treatment.property_id
        tz = pytz.timezone(prop.tz or 'UTC')
        rooms = treatment.room_ids or self.env['tk.resort.spa.room'].search([('property_id', '=', prop.id)])
        rooms = rooms.filtered(lambda room: room.capacity >= treatment.persons)
        therapists = treatment.therapist_ids
        wanted = partner.tk_spa_therapist_gender if partner else False
        if wanted:
            therapists = therapists.filtered(lambda t: t.tk_therapist_gender == wanted)
        opening = tz.localize(datetime.combine(day, time())) + timedelta(hours=prop.tk_spa_open)
        closing = tz.localize(datetime.combine(day, time())) + timedelta(hours=prop.tk_spa_close)
        naive = lambda moment: moment.astimezone(pytz.utc).replace(tzinfo=None)
        margin = timedelta(hours=4)
        busy = self._tk_busy(therapists, rooms, naive(opening) - margin, naive(closing) + margin)
        slots = []
        moment = opening
        while moment + timedelta(minutes=treatment.duration) <= closing:
            start = naive(moment)
            for therapist in therapists:
                room = next((r for r in rooms if not self._tk_conflict(treatment, start, therapist, r, busy=busy)),
                            None)
                if room:
                    slots.append((start, therapist, room))
                    break
            moment += timedelta(minutes=step)
        return slots

    @api.model
    def _tk_pick(self, treatment, start, therapist=None, room=None, partner=None):
        """(therapist, room) free for `treatment` at `start` (UTC, naive), as the guest chose them (empty: any), or
        None. A therapist chosen by name goes before the gender the guest asked for."""
        rooms = treatment.room_ids or self.env['tk.resort.spa.room'].search([('property_id', '=', treatment.property_id.id)])
        rooms = rooms.filtered(lambda r: r.capacity >= treatment.persons)
        therapists = treatment.therapist_ids
        if therapist:
            therapists &= therapist
        elif partner and partner.tk_spa_therapist_gender:
            therapists = therapists.filtered(lambda t: t.tk_therapist_gender == partner.tk_spa_therapist_gender)
        if room:
            rooms &= room
        for candidate in therapists:
            free = next((r for r in rooms if not self._tk_conflict(treatment, start, candidate, r)), None)
            if free:
                return candidate, free
        return None

    # ------------------------------------------------------------------ actions

    def action_done(self):
        for booking in self.filtered(lambda b: b.state == 'confirmed'):
            booking.state = 'done'
            booking._tk_charge()
        return True

    def action_no_show(self):
        self.filtered(lambda b: b.state == 'confirmed').write({'state': 'no_show'})
        return True

    def action_cancel(self):
        self.filtered(lambda b: b.state == 'confirmed').write({'state': 'cancelled'})
        return True

    def _tk_charge(self):
        for booking in self.filtered(lambda b: b.reservation_id and not b.folio_line_id):
            if booking.currency_id.is_zero(booking.amount):
                continue
            posting = booking.reservation_id.sudo()._tk_post(
                'extra', booking.treatment_id.product_id,
                self.env._("%(treatment)s with %(therapist)s", treatment=booking.treatment_id.name,
                           therapist=booking.therapist_id.name), booking.amount)
            booking.folio_line_id = posting

    # ------------------------------------------------------------------ the day board

    @api.model
    def tk_board_summary(self, domain=None, day=False):
        """The spa's day: treatments done out of those booked, each state, the guests, what was charged to the
        stays, each spa room's free time (within the spa's hours) and each therapist's treatments; *Book a
        treatment* (the spa's opening, or the next half hour today) for those who book."""
        day = fields.Date.to_date(day) if day else self._tk_board_today()
        bookings = self.search(domain or [])
        live = bookings.filtered(lambda b: b.state != 'cancelled')
        done = live.filtered(lambda b: b.state == 'done')
        facts = []
        guests = sum(live.mapped('persons'))
        if guests:
            facts.append({'icon': 'person', 'tone': '', 'text': self.env._("%(count)s guests", count=guests)
                          if guests > 1 else self.env._("1 guest")})
        charged = done.filtered('folio_line_id')
        if charged and len(charged.currency_id) == 1:
            facts.append({'icon': 'bed', 'tone': 'done', 'text': self.env._(
                "%(amount)s charged to stays", amount=formatLang(self.env, sum(charged.mapped('amount')),
                                                                currency_obj=charged.currency_id))})
        # each room's free time, from all the bookings of the day (whatever the board's search)
        day_bookings = self.search(self._tk_day_domain(day) + [('state', 'in', ('confirmed', 'done'))])
        rooms = []
        for room in self.env['tk.resort.spa.room'].search([]):
            in_room = day_bookings.filtered(lambda b: b.room_id == room)
            gaps = self._tk_room_gaps(room, day, in_room)
            rooms.append({
                'key': f'room-{room.id}', 'name': room.name, 'avatar': False, 'icon': 'eco',
                'tone': 'free' if gaps else 'full',
                'sub': self.env._("Free %(times)s", times=", ".join(gaps[:3])) if gaps else self.env._("No free time")})
        therapists = []
        for therapist, mine in live.grouped('therapist_id').items():
            time_taken = self._tk_minutes(sum(booking.treatment_id.duration for booking in mine))
            therapists.append({
                'key': f'therapist-{therapist.id}', 'name': therapist.sudo().name, 'icon': False, 'tone': '',
                'avatar': f'/web/image/hr.employee.public/{therapist.id}/avatar_128',
                'sub': self.env._("%(count)s treatments · %(time)s", count=len(mine), time=time_taken)
                if len(mine) > 1 else self.env._("1 treatment · %(time)s", time=time_taken)})
        groups = [group for group in (
            {'key': 'rooms', 'label': self.env._("Spa rooms"), 'items': rooms},
            {'key': 'therapists', 'label': self.env._("Therapists"), 'items': therapists}) if group['items']]
        book = False
        if self.has_access('create'):
            book ={'label': self.env._("Book a treatment"),
                    'context': {'default_start': fields.Datetime.to_string(self._tk_next_start(day))}}
        return {
            'ring': {'value': len(done), 'total': len(live), 'label': self.env._("treatments done")},
            'states': self._tk_board_states(bookings, {
                'confirmed': self.env._("Booked"), 'done': self.env._("Done"), 'no_show': self.env._("No-show"),
                'cancelled': self.env._("Cancelled")}),
            'facts': facts, 'groups': groups, 'book': book,
        }

    @api.model
    def _tk_minutes(self, minutes):
        """"1 h 30", "45 min"."""
        hours, rest = divmod(int(minutes), 60)
        if not hours:
            return self.env._("%(minutes)s min", minutes=rest)
        if not rest:
            return self.env._("%(hours)s h", hours=hours)
        return self.env._("%(hours)s h %(minutes)s", hours=hours, minutes=f"{rest:02d}")

    @api.model
    def _tk_spa_hours(self, prop, day):
        """(opening, closing) of the spa on `day`, UTC naive."""
        tz = pytz.timezone(prop.tz or 'UTC')
        midnight = tz.localize(datetime.combine(day, time()))
        return tuple((midnight + timedelta(hours=hours)).astimezone(pytz.utc).replace(tzinfo=None)
                     for hours in (prop.tk_spa_open, prop.tk_spa_close))

    @api.model
    def _tk_room_gaps(self, room, day, bookings):
        """The free times of `room` on `day` ("10:15–12:00"), long enough for the shortest treatment: within the
        spa's hours, around `bookings` (the room's, with their cleaning time)."""
        prop = room.property_id
        cursor, closing = self._tk_spa_hours(prop, day)
        treatments = self.env['tk.resort.spa.treatment'].search([('property_id', '=', prop.id)])
        shortest = timedelta(minutes=min(treatments.mapped('duration'), default=30))
        gaps = []
        for booking in bookings.sorted('start'):
            if booking.start - cursor >= shortest:
                gaps.append((cursor, booking.start))
            cursor = max(cursor, booking.busy_until)
        if closing - cursor >= shortest:
            gaps.append((cursor, closing))
        return [self.env._("%(start)s–%(end)s", start=self._tk_board_time(begin, prop),
                           end=self._tk_board_time(end, prop)) for begin, end in gaps]

    @api.model
    def _tk_next_start(self, day):
        """When a new booking of `day` starts by default: the spa's opening, or the next half hour today."""
        opening, closing = self._tk_spa_hours(self.env['tk.resort.property']._tk_default_property(), day)
        now = fields.Datetime.now().replace(second=0, microsecond=0)
        if opening < now < closing:
            return min(now + timedelta(minutes=30 - now.minute % 30), closing)
        return opening


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_spa_booking_ids = fields.One2many('tk.resort.spa.booking', 'reservation_id', string='Spa Bookings')
    tk_spa_booking_count = fields.Integer(compute='_compute_tk_spa_booking_count', string='Spa')

    @api.depends('tk_spa_booking_ids')
    def _compute_tk_spa_booking_count(self):
        for reservation in self:
            reservation.tk_spa_booking_count = len(reservation.tk_spa_booking_ids)

    def action_tk_spa_bookings(self):
        """The stay's spa treatments; a new one is for this stay and its guest."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Spa of %(stay)s", stay=self.name),
            'res_model': 'tk.resort.spa.booking', 'view_mode': 'list,form',
            'domain': [('reservation_id', '=', self.id)],
            'context': {'default_reservation_id': self.id, 'default_partner_id': self.partner_id.id},
        }
