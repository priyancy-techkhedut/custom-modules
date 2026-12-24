# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Activities: a snorkelling trip, a cooking class, the kids' club. Each runs in sessions with a capacity, guides
(employees) who cannot be in two places at once, and equipment shared by the sessions that overlap. Guests book
seats; a waiver is signed where the activity asks for one; attended seats are charged to the folio."""
from datetime import timedelta

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class TkResortActivityCategory(models.Model):
    _name = 'tk.resort.activity.category'
    _description = 'Activity Category'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    color = fields.Integer()


class TkResortEquipment(models.Model):
    """Gear lent to participants: masks, kayaks, bikes. A quantity per property; sessions at the same time share it."""
    _name = 'tk.resort.equipment'
    _description = 'Activity Equipment'
    _order = 'name'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    quantity = fields.Integer(string='Pieces', default=1, required=True)
    active = fields.Boolean(default=True)


class TkResortActivity(models.Model):
    _name = 'tk.resort.activity'
    _description = 'Activity'
    _inherit = ['mail.thread', 'image.mixin']
    _order = 'sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True, tracking=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    categ_id = fields.Many2one('tk.resort.activity.category', string='Category')
    product_id = fields.Many2one(
        'product.product', string='Charged As', required=True, ondelete='restrict', check_company=True,
        domain="[('sale_ok', '=', True)]", help="Its price is the price per participant; its taxes and income "
                                                "account are used on the folio.")
    child_price = fields.Monetary(string='Child Price', help="Per child, when different from the adult price. "
                                                            "0: the adult price.")
    duration = fields.Float(string='Duration', default=1.0, help="Hours.")
    capacity = fields.Integer(default=10, help="Participants per session (sessions may change it).")
    min_age = fields.Integer(string='Minimum Age')
    outdoor = fields.Boolean(help="Watched by the weather alerts.")
    meeting_point = fields.Char(translate=True)
    guide_count = fields.Integer(string='Guides Needed', default=1)
    equipment_ids = fields.One2many('tk.resort.activity.equipment', 'activity_id', string='Equipment per Participant')
    waiver_required = fields.Boolean(string='Waiver Required', help="Each booking needs the guest's signature first.")
    waiver_text = fields.Html(translate=True, sanitize=True, help="What the guest signs: risks, health, rules.")
    description = fields.Html(translate=True)
    session_ids = fields.One2many('tk.resort.activity.session', 'activity_id', string='Sessions')


class TkResortActivityEquipment(models.Model):
    _name = 'tk.resort.activity.equipment'
    _description = 'Equipment per Participant'

    activity_id = fields.Many2one('tk.resort.activity', required=True, ondelete='cascade', index=True)
    equipment_id = fields.Many2one('tk.resort.equipment', required=True, ondelete='restrict')
    quantity = fields.Integer(string='Per Participant', default=1, required=True)


class TkResortActivitySession(models.Model):
    _name = 'tk.resort.activity.session'
    _description = 'Activity Session'
    _inherit = ['mail.thread', 'tk.resort.day.board']
    _order = 'start, id'
    _check_company_auto = True

    name = fields.Char(compute='_compute_name', store=True, precompute=True)
    activity_id = fields.Many2one('tk.resort.activity', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='activity_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='activity_id.company_id', store=True, index=True)
    start = fields.Datetime(required=True, index=True, tracking=True)
    end = fields.Datetime(compute='_compute_end', store=True, readonly=False, required=True, precompute=True)
    capacity = fields.Integer(compute='_compute_capacity', store=True, readonly=False, precompute=True)
    guide_ids = fields.Many2many('hr.employee', 'tk_resort_activity_session_guide_rel', 'session_id', 'employee_id',
                                 string='Guides', check_company=True)
    booking_ids = fields.One2many('tk.resort.activity.booking', 'session_id', string='Bookings')
    seats_taken = fields.Integer(compute='_compute_seats', store=True)
    seats_left = fields.Integer(compute='_compute_seats', store=True)
    state = fields.Selection([('scheduled', 'Scheduled'), ('done', 'Done'), ('cancelled', 'Cancelled')],
                             default='scheduled', required=True, tracking=True, index=True)
    outdoor = fields.Boolean(related='activity_id.outdoor', store=True)
    weather_summary = fields.Char(string='Forecast', readonly=True)
    weather_alert = fields.Boolean(readonly=True, index=True, help="The forecast at the start passes a limit.")

    _sql_constraints = [
        ('end_after_start', 'CHECK("end" > start)', 'A session ends after it starts.'),
    ]

    @api.depends('activity_id.name', 'start', 'activity_id.property_id.tz')
    def _compute_name(self):
        for session in self:
            start = session._tk_local_start().strftime('%Y-%m-%d %H:%M') if session.start else ''
            session.name = f"{session.activity_id.name} {start}".strip()

    def _tk_local_start(self):
        """The start in the property's time zone (where the activity happens)."""
        self.ensure_one()
        tz = pytz.timezone(self.activity_id.property_id.tz or 'UTC')
        return pytz.utc.localize(self.start).astimezone(tz)

    @api.depends('start', 'activity_id.duration')
    def _compute_end(self):
        for session in self:
            if session.start:
                session.end = session.start + timedelta(hours=session.activity_id.duration or 1.0)

    @api.depends('activity_id.capacity')
    def _compute_capacity(self):
        for session in self:
            if not session.capacity:
                session.capacity = session.activity_id.capacity

    @api.depends('booking_ids.participants', 'booking_ids.state', 'capacity')
    def _compute_seats(self):
        for session in self:
            taken = sum(session.booking_ids.filtered(lambda b: b.state in ('confirmed', 'attended'))
                        .mapped('participants'))
            session.seats_taken = taken
            session.seats_left = session.capacity - taken

    def _tk_overlapping(self):
        """Scheduled sessions of the property that share some time with this one."""
        self.ensure_one()
        return self.search([('id', '!=', self.id), ('property_id', '=', self.property_id.id),
                            ('state', '=', 'scheduled'), ('start', '<', self.end), ('end', '>', self.start)])

    @api.constrains('guide_ids', 'start', 'end', 'state')
    def _check_guides(self):
        for session in self.filtered(lambda s: s.state == 'scheduled' and s.guide_ids):
            for other in session._tk_overlapping():
                both = session.guide_ids & other.guide_ids
                if both:
                    raise ValidationError(self.env._(
                        "%(guide)s already leads %(other)s at that time.", guide=both[0].name, other=other.name))

    def _tk_equipment_in_use(self, exclude=None):
        """{equipment: pieces} used by the confirmed bookings of the sessions overlapping this one (and itself)."""
        self.ensure_one()
        used = {}
        sessions = self | self._tk_overlapping()
        for booking in sessions.booking_ids.filtered(lambda b: b.state == 'confirmed' and b != exclude):
            for need in booking.activity_id.equipment_ids:
                used[need.equipment_id] = used.get(need.equipment_id, 0) + need.quantity * booking.participants
        return used

    def action_done(self):
        """The session took place: the confirmed bookings came and are charged; without the waiver it asks for,
        a guest could not take part (no-show, not charged)."""
        for session in self.filtered(lambda s: s.state == 'scheduled'):
            confirmed = session.booking_ids.filtered(lambda b: b.state == 'confirmed')
            unsigned = confirmed.filtered(lambda b: b.activity_id.waiver_required and not b.waiver_signature)
            unsigned.action_no_show()
            (confirmed - unsigned).action_attended()
            session.state = 'done'
        return True

    def action_cancel(self):
        self.booking_ids.filtered(lambda b: b.state == 'confirmed').write({'state': 'cancelled'})
        self.write({'state': 'cancelled'})
        return True

    def action_tk_book(self):
        """Seats on this session: a new booking, in a dialog."""
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': self.env._("Book %(session)s", session=self.name),
                'res_model': 'tk.resort.activity.booking', 'views': [(False, 'form')], 'target': 'new',
                'context': {'default_session_id': self.id}}

    # ------------------------------------------------------------------ the day board

    @api.model
    def tk_board_summary(self, domain=None, day=False):
        """The activities' day: seats booked out of the seats offered, each state, the seats still free, the guests
        to welcome, the waivers they must sign first, the weather alerts, and each guide's sessions."""
        sessions = self.search(domain or [])
        running = sessions.filtered(lambda s: s.state != 'cancelled')
        scheduled = running.filtered(lambda s: s.state == 'scheduled')
        expected = scheduled.booking_ids.filtered(lambda b: b.state == 'confirmed')
        facts = []
        free = sum(max(session.seats_left, 0) for session in scheduled)
        if scheduled:
            facts.append({'icon': 'fa-ticket', 'tone': 'free', 'text': self.env._("1 seat free") if free == 1
                          else self.env._("%(count)s seats free", count=free)})
        guests = sum(expected.mapped('participants'))
        if guests:
            facts.append({'icon': 'fa-user', 'tone': '', 'text': self.env._("1 guest to welcome") if guests == 1
                          else self.env._("%(count)s guests to welcome", count=guests)})
        unsigned = len(expected.filtered(lambda b: b.waiver_required and not b.waiver_signature))
        if unsigned:
            facts.append({'icon': 'fa-pencil-square-o', 'tone': 'warn', 'text': self.env._("1 waiver to sign")
                          if unsigned == 1 else self.env._("%(count)s waivers to sign", count=unsigned)})
        alerts = len(scheduled.filtered('weather_alert'))
        if alerts:
            facts.append({'icon': 'fa-exclamation-triangle', 'tone': 'late', 'text': self.env._("1 weather alert")
                          if alerts == 1 else self.env._("%(count)s weather alerts", count=alerts)})
        guides = []
        for guide in running.guide_ids.sudo().sorted('name'):
            theirs = running.filtered(lambda s: guide in s.guide_ids)
            times = ", ".join(self._tk_board_time(s.start, s.property_id) for s in theirs.sorted('start'))
            guides.append({
                'key': f'guide-{guide.id}', 'name': guide.name, 'icon': False, 'tone': '',
                'avatar': f'/web/image/hr.employee.public/{guide.id}/avatar_128',
                'sub': self.env._("1 session · %(times)s", times=times) if len(theirs) == 1
                else self.env._("%(count)s sessions · %(times)s", count=len(theirs), times=times)})
        return {
            'ring': {'value': sum(running.mapped('seats_taken')), 'total': sum(running.mapped('capacity')),
                     'label': self.env._("seats booked")},
            'states': self._tk_board_states(sessions, {
                'scheduled': self.env._("Scheduled"), 'done': self.env._("Done"),
                'cancelled': self.env._("Cancelled")}),
            'facts': facts,
            'groups': [{'key': 'guides', 'label': self.env._("Guides"), 'items': guides}] if guides else [],
            'book': False,
        }


class TkResortActivityBooking(models.Model):
    _name = 'tk.resort.activity.booking'
    _description = 'Activity Booking'
    _inherit = ['mail.thread', 'tk.resort.day.board']
    _order = 'id desc'
    _check_company_auto = True

    session_id = fields.Many2one('tk.resort.activity.session', required=True, ondelete='restrict', index=True,
                                 domain="[('state', '=', 'scheduled')]")
    activity_id = fields.Many2one(related='session_id.activity_id', store=True, index=True)
    property_id = fields.Many2one(related='session_id.property_id', store=True, index=True)
    # the current company until the session is chosen: the stay (and the therapist, the room) can be
    # chosen first
    company_id = fields.Many2one('res.company', compute='_compute_company_id', store=True, index=True,
                                 precompute=True)
    currency_id = fields.Many2one(related='activity_id.currency_id')
    start = fields.Datetime(related='session_id.start', store=True)
    reservation_id = fields.Many2one('tk.resort.reservation', string='Stay', index=True, check_company=True,
                                     help="Charged to this stay's folio when attended.")
    partner_id = fields.Many2one('res.partner', string='Guest', required=True, tracking=True)
    adults = fields.Integer(default=1)
    children = fields.Integer()
    participants = fields.Integer(compute='_compute_participants', store=True)
    amount = fields.Monetary(compute='_compute_amount', store=True, readonly=False,
                             help="Charged when attended. Taxes as the product's.")
    state = fields.Selection([('confirmed', 'Confirmed'), ('attended', 'Attended'), ('no_show', 'No-show'),
                              ('cancelled', 'Cancelled')], default='confirmed', required=True, tracking=True,
                             index=True)
    waiver_text_display = fields.Html(related='activity_id.waiver_text', string='Waiver Text')
    waiver_required = fields.Boolean(related='activity_id.waiver_required')
    waiver_signature = fields.Binary(string='Waiver Signature', copy=False, attachment=True)
    waiver_signed_by = fields.Char(copy=False)
    waiver_signed_on = fields.Datetime(readonly=True, copy=False)
    folio_line_id = fields.Many2one('tk.resort.folio.line', string='Posting', readonly=True, copy=False)
    unit_names = fields.Char(related='reservation_id.unit_names', string='Unit')
    note = fields.Text()

    @api.depends('session_id.company_id')
    def _compute_company_id(self):
        for booking in self:
            booking.company_id = booking.session_id.company_id or booking.env.company

    @api.depends('activity_id.name', 'partner_id.name')
    def _compute_display_name(self):
        """"Snorkelling · Ines Duarte", as a spa booking is named (the breadcrumb, the chatter)."""
        super()._compute_display_name()
        for booking in self.filtered(lambda b: b.activity_id or b.partner_id):
            booking.display_name = ' · '.join(filter(None, [booking.activity_id.name, booking.partner_id.name]))

    @api.depends('adults', 'children')
    def _compute_participants(self):
        for booking in self:
            booking.participants = booking.adults + booking.children

    @api.depends('adults', 'children', 'activity_id.product_id.lst_price', 'activity_id.child_price')
    def _compute_amount(self):
        for booking in self:
            activity = booking.activity_id
            adult_price = activity.product_id.lst_price
            child_price = activity.child_price or adult_price
            booking.amount = booking.adults * adult_price + booking.children * child_price

    @api.onchange('reservation_id')
    def _onchange_reservation_id(self):
        if self.reservation_id:
            self.partner_id = self.reservation_id.partner_id

    @api.model_create_multi
    def create(self, vals_list):
        bookings = super().create(vals_list)
        bookings._tk_check_seats()
        return bookings

    def write(self, vals):
        res = super().write(vals)
        if {'adults', 'children', 'session_id', 'state'} & vals.keys():
            self._tk_check_seats()
        if 'waiver_signature' in vals:
            self.filtered('waiver_signature').write({'waiver_signed_on': fields.Datetime.now()})
        return res

    def _tk_check_seats(self):
        """Seats left and equipment enough, for confirmed bookings (row lock on the session: two desks at once)."""
        for booking in self.filtered(lambda b: b.state == 'confirmed'):
            session = booking.session_id
            if session.state != 'scheduled':
                raise UserError(self.env._("%(session)s is not open for bookings.", session=session.name))
            if booking.participants < 1:
                raise UserError(self.env._("A booking needs at least one participant."))
            self.env.cr.execute("SELECT id FROM tk_resort_activity_session WHERE id = %s FOR UPDATE", [session.id])
            session.invalidate_recordset(['seats_taken', 'seats_left'])
            self.env.flush_all()
            if session.seats_left < 0:
                raise UserError(self.env._("%(session)s has %(left)s seats left.", session=session.name,
                                           left=max(session.seats_left + booking.participants, 0)))
            for equipment, pieces in session._tk_equipment_in_use().items():
                if pieces > equipment.quantity:
                    raise UserError(self.env._(
                        "Not enough %(equipment)s at that time: %(pieces)s needed, %(quantity)s owned.",
                        equipment=equipment.name, pieces=pieces, quantity=equipment.quantity))

    def action_sign_waiver(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': self.id, 'view_mode': 'form',
                'views': [(self.env.ref('tk_resort.tk_resort_activity_booking_view_form_waiver').id, 'form')],
                'target': 'new'}

    def action_attended(self):
        """Came: charged to the stay's folio (once)."""
        for booking in self:
            if booking.state != 'confirmed':
                continue
            if booking.activity_id.waiver_required and not booking.waiver_signature:
                raise UserError(self.env._("%(guest)s has not signed the waiver of %(activity)s yet.",
                                           guest=booking.partner_id.name, activity=booking.activity_id.name))
            booking.state = 'attended'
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
            stay = booking.reservation_id.sudo()
            posting = stay._tk_post('extra', booking.activity_id.product_id, self.env._(
                "%(activity)s, %(start)s (%(count)s)", activity=booking.activity_id.name,
                start=booking.session_id.name.replace(booking.activity_id.name, '').strip(),
                count=booking.participants), booking.amount)
            booking.folio_line_id = posting

    # ------------------------------------------------------------------ the day board

    @api.model
    def tk_board_summary(self, domain=None, day=False):
        """Who comes today: the bookings attended out of those made, each state, the participants, the waivers to
        sign first, the bookings charged to a stay; *Book an activity* for those who book."""
        bookings = self.search(domain or [])
        live = bookings.filtered(lambda b: b.state != 'cancelled')
        facts = []
        participants = sum(live.mapped('participants'))
        if participants:
            facts.append({'icon': 'fa-user', 'tone': '', 'text': self.env._("1 participant") if participants == 1
                          else self.env._("%(count)s participants", count=participants)})
        unsigned = len(live.filtered(lambda b: b.state == 'confirmed' and b.waiver_required and not b.waiver_signature))
        if unsigned:
            facts.append({'icon': 'fa-pencil-square-o', 'tone': 'warn', 'text': self.env._("1 waiver to sign")
                          if unsigned == 1 else self.env._("%(count)s waivers to sign", count=unsigned)})
        on_stay = len(live.filtered('reservation_id'))
        if on_stay:
            facts.append({'icon': 'fa-bed', 'tone': '', 'text': self.env._("1 on a room bill") if on_stay == 1
                          else self.env._("%(count)s on room bills", count=on_stay)})
        book = self.has_access('create') and {'label': self.env._("Book an activity"), 'context': {}}
        return {
            'ring': {'value': len(live.filtered(lambda b: b.state == 'attended')), 'total': len(live),
                     'label': self.env._("bookings attended")},
            'states': self._tk_board_states(bookings, {
                'confirmed': self.env._("Booked"), 'attended': self.env._("Attended"),
                'no_show': self.env._("No-show"), 'cancelled': self.env._("Cancelled")}),
            'facts': facts, 'groups': [], 'book': book,
        }


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_activity_booking_ids = fields.One2many('tk.resort.activity.booking', 'reservation_id',
                                              string='Activity Bookings')
    tk_activity_booking_count = fields.Integer(compute='_compute_tk_activity_booking_count', string='Activities Booked')
    # the stay's Activities and Spa buttons: for the roles that book them (a button cannot need both a role and the
    # feature's group, and an inherited view cannot have groups)
    tk_books_services = fields.Boolean(compute='_compute_tk_books_services', string='Books Activities and Spa')

    @api.depends_context('uid')
    def _compute_tk_books_services(self):
        self.tk_books_services = self.env.user.has_groups(
            'tk_resort.group_tk_resort_activities,tk_resort.group_tk_resort_front_desk,tk_resort.group_tk_resort_revenue')

    @api.depends('tk_activity_booking_ids')
    def _compute_tk_activity_booking_count(self):
        for reservation in self:
            reservation.tk_activity_booking_count = len(reservation.tk_activity_booking_ids)

    def action_tk_activity_bookings(self):
        """The stay's activity bookings; a new one is for this stay and its guest."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Activities of %(stay)s", stay=self.name),
            'res_model': 'tk.resort.activity.booking', 'view_mode': 'list,form',
            'domain': [('reservation_id', '=', self.id)],
            'context': {'default_reservation_id': self.id, 'default_partner_id': self.partner_id.id},
        }
