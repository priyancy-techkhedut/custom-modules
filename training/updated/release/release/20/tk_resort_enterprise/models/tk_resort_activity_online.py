# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Activities booked online with Odoo Appointment (plan 15.2, item 2).

An activity is published as an appointment type with flexible slots: one slot per scheduled session to come, kept
in step with the sessions (added, moved, removed when cancelled or past). The visitor says how many people come;
the seats left are the session's own (`seats_left`: bookings at the desk, in the guest app and online), so
Appointment never counts a booking twice. A booking made online becomes an activity booking: the waiver, when the
activity asks for one, is signed before it starts, as for any booking."""
from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command


class AppointmentResource(models.Model):
    _inherit = 'appointment.resource'

    tk_activity_id = fields.Many2one('tk.resort.activity', string='Activity', readonly=True, index='btree_not_null',
                                     ondelete='cascade')


class AppointmentSlot(models.Model):
    _inherit = 'appointment.slot'

    tk_session_id = fields.Many2one('tk.resort.activity.session', string='Activity Session', readonly=True,
                                    index='btree_not_null', ondelete='cascade')


class TkResortActivity(models.Model):
    _inherit = 'tk.resort.activity'

    tk_appointment_type_id = fields.Many2one('appointment.type', string='Online Booking Page', readonly=True,
                                             copy=False)
    tk_online = fields.Boolean(string='Booked Online', compute='_compute_tk_online')

    @api.depends('tk_appointment_type_id.is_published')
    def _compute_tk_online(self):
        for activity in self:
            activity.tk_online = activity.tk_appointment_type_id.is_published

    def _tk_appointment_values(self):
        self.ensure_one()
        prop = self.property_id
        return {
            'name': self.name, 'category': 'custom', 'appointment_duration': self.duration or 1.0,
            'appointment_tz': prop.tz or 'UTC', 'schedule_based_on': 'resources', 'manage_capacity': True,
            'location_id': prop.partner_id.id, 'tk_activity_id': self.id, 'is_published': True,
        }

    def action_tk_book_online(self):
        """Publish the activity as an online booking page: its sessions to come are the times offered."""
        self.check_access('write')
        for activity in self:
            values = activity._tk_appointment_values()
            appointment = activity.tk_appointment_type_id.sudo()
            if appointment:
                appointment.write(values)
            else:
                resource = self.env['appointment.resource'].sudo().create({
                    'name': activity.name, 'capacity': max(activity.capacity, 1), 'shareable': True,
                    'tk_activity_id': activity.id, 'tz': activity.property_id.tz or 'UTC'})
                activity.sudo().tk_appointment_type_id = self.env['appointment.type'].sudo().create(
                    dict(values, resource_ids=[Command.set(resource.ids)]))
        self._tk_sync_online_slots()
        if len(self) == 1:
            return self.action_tk_open_appointment()
        return True

    def action_tk_stop_online(self):
        self.check_access('write')
        self.tk_appointment_type_id.sudo().is_published = False
        return True

    def action_tk_open_appointment(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'res_model': 'appointment.type', 'view_mode': 'form',
                'res_id': self.tk_appointment_type_id.id}

    def _tk_sync_online_slots(self):
        """One flexible slot per scheduled session to come; the resource holds the largest session."""
        now = fields.Datetime.now()
        for activity in self.sudo().filtered('tk_appointment_type_id'):
            appointment = activity.tk_appointment_type_id
            sessions = activity.session_ids.filtered(lambda s: s.state == 'scheduled' and s.start > now)
            slots = {slot.tk_session_id: slot for slot in appointment.slot_ids}
            commands = [Command.unlink(slot.id) for session, slot in slots.items() if session not in sessions]
            for session in sessions:
                values = {'start_datetime': session.start, 'end_datetime': session.end, 'tk_session_id': session.id}
                slot = slots.get(session)
                if not slot:
                    commands.append(Command.create(values))
                elif (slot.start_datetime, slot.end_datetime) != (session.start, session.end):
                    commands.append(Command.update(slot.id, values))
            if commands:
                appointment.slot_ids = commands
            appointment.resource_ids.filtered('tk_activity_id').capacity = \
                max([activity.capacity, 1] + sessions.mapped('capacity'))


class AppointmentType(models.Model):
    _inherit = 'appointment.type'

    tk_activity_id = fields.Many2one('tk.resort.activity', string='Activity', readonly=True,
                                     index='btree_not_null', ondelete='cascade')

    def _get_resources_remaining_capacity(self, resources, slot_start_utc, slot_stop_utc, resource_to_bookings=None,
                                          with_linked_resources=True, filter_resources=None):
        """An activity page: the seats left in the session that starts then (every booking counted once)."""
        activity = self.sudo().tk_activity_id
        if not activity:
            return super()._get_resources_remaining_capacity(
                resources, slot_start_utc, slot_stop_utc, resource_to_bookings=resource_to_bookings,
                with_linked_resources=with_linked_resources, filter_resources=filter_resources)
        session = self.env['tk.resort.activity.session'].sudo().search([
            ('activity_id', '=', activity.id), ('state', '=', 'scheduled'), ('start', '=', slot_start_utc)], limit=1)
        seats = max(session.seats_left, 0) if session else 0
        remaining = {resource: seats for resource in resources & self.sudo().resource_ids}
        remaining['total_remaining_capacity'] = seats if len(remaining) else 0
        return remaining


class TkResortActivitySession(models.Model):
    _inherit = 'tk.resort.activity.session'

    @api.model_create_multi
    def create(self, vals_list):
        sessions = super().create(vals_list)
        sessions.activity_id._tk_sync_online_slots()
        return sessions

    def write(self, vals):
        res = super().write(vals)
        if {'start', 'end', 'state', 'activity_id'} & vals.keys():
            self.activity_id._tk_sync_online_slots()
        if {'start', 'end'} & vals.keys():
            for session in self:
                session.booking_ids.tk_event_ids.sudo().with_context(tk_online_sync=True).write(
                    {'start': session.start, 'stop': session.end})
        return res


class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    tk_activity_booking_id = fields.Many2one('tk.resort.activity.booking', string='Activity Booking', readonly=True,
                                             copy=False, index='btree_not_null', ondelete='set null')

    def _tk_book_online(self):
        """An activity page: a booking in the session that starts then, for the people the visitor asked for."""
        activity = self.appointment_type_id.sudo().tk_activity_id
        if not activity:
            return super()._tk_book_online()
        guest = self._tk_online_guest()
        Session = self.env['tk.resort.activity.session'].sudo()
        # the session the appointment falls in: on the website, its start; in the back office, any time inside it
        session = Session.search([('activity_id', '=', activity.id), ('state', '=', 'scheduled'),
                                  ('start', '<=', self.start), ('end', '>', self.start)], order='start desc', limit=1)
        if not self.appointment_booker_id:
            # made by staff from the appointments' calendar: say what is missing
            if not guest:
                raise UserError(self.env._(
                    "Add the guest to the attendees (or book in Services > Activities > Activity Bookings)."))
            if not session:
                coming = Session.search([('activity_id', '=', activity.id), ('state', '=', 'scheduled'),
                                         ('start', '>=', fields.Datetime.now())], limit=5)
                raise UserError(self.env._(
                    "No session of %(activity)s at that time. Sessions to come: %(sessions)s.", activity=activity.name,
                    sessions=', '.join(coming.mapped('display_name')) or self.env._("none")))
        if not session or not guest:
            raise UserError(self.env._("Sorry, this session is no longer open. Please choose another one."))
        if (self.start, self.stop) != (session.start, session.end):
            self.sudo().with_context(tk_online_sync=True).write({'start': session.start, 'stop': session.end})
        booking = self.env['tk.resort.activity.booking'].sudo().with_context(tk_online_sync=True).create({
            'session_id': session.id, 'partner_id': guest.id,
            'adults': sum(self.booking_line_ids.mapped('capacity_reserved')) or 1,
            'reservation_id': self._tk_online_stay(activity.property_id, guest).id,
            'note': self.env._("Booked online."),
        })
        self.sudo().with_context(tk_online_sync=True).tk_activity_booking_id = booking
        return booking

    def _tk_online_booking(self):
        return self.tk_activity_booking_id or super()._tk_online_booking()


class TkResortActivityBooking(models.Model):
    _name = 'tk.resort.activity.booking'
    _inherit = ['tk.resort.activity.booking', 'tk.resort.online.booking.mixin']

    tk_event_ids = fields.One2many('calendar.event', 'tk_activity_booking_id', string='Appointments')

    def _tk_events(self):
        return self.tk_event_ids

    def write(self, vals):
        res = super().write(vals)
        if 'state' in vals:
            self._tk_sync_events(vals)
        return res
