# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Spa treatments booked online with Odoo Appointment (plan 15.2, item 2).

A treatment is published as an appointment type: its rooms become Appointment resources, its hours the spa's
hours. The resort's own rules decide what is free (a therapist who gives the treatment and works then, a room big
enough, the bookings made at the desk or in the guest app), so Appointment only offers what the spa can take. A
booking made online becomes a spa booking like any other: charged to the guest's folio when they stay, given to a
therapist, on the staff shifts. Cancelled or marked a no-show on either side, it is on the other."""
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command

STEP = 0.5  # a treatment can start every half hour, as in the guest app


class AppointmentResource(models.Model):
    _inherit = 'appointment.resource'

    tk_spa_room_id = fields.Many2one('tk.resort.spa.room', string='Spa Room', readonly=True, index='btree_not_null',
                                     ondelete='cascade')


class TkResortSpaRoom(models.Model):
    _inherit = 'tk.resort.spa.room'

    tk_appointment_resource_id = fields.Many2one('appointment.resource', string='Online Booking Resource',
                                                 readonly=True, copy=False, ondelete='set null')

    def _tk_appointment_resources(self):
        """The rooms as Appointment resources: open around the clock (the spa's hours are the treatments')."""
        for room in self.filtered(lambda room: not room.tk_appointment_resource_id):
            room.sudo().tk_appointment_resource_id = self.env['appointment.resource'].sudo().create({
                'name': room.name, 'capacity': room.capacity, 'tk_spa_room_id': room.id,
                'tz': room.property_id.tz or 'UTC'})
        return self.tk_appointment_resource_id

    def write(self, vals):
        res = super().write(vals)
        synced = {key: vals[key] for key in ('name', 'capacity', 'active') if key in vals}
        if synced:
            self.tk_appointment_resource_id.sudo().write(synced)
        return res


class TkResortSpaTreatment(models.Model):
    _inherit = 'tk.resort.spa.treatment'

    tk_appointment_type_id = fields.Many2one('appointment.type', string='Online Booking Page', readonly=True,
                                             copy=False)
    tk_online = fields.Boolean(string='Booked Online', compute='_compute_tk_online')

    @api.depends('tk_appointment_type_id.is_published')
    def _compute_tk_online(self):
        for treatment in self:
            treatment.tk_online = treatment.tk_appointment_type_id.is_published

    def _tk_appointment_values(self):
        self.ensure_one()
        prop = self.property_id
        rooms = (self.room_ids or self.env['tk.resort.spa.room'].search([('property_id', '=', prop.id)]))
        rooms = rooms.filtered(lambda room: room.capacity >= self.persons)
        if not rooms:
            raise UserError(self.env._("%(treatment)s has no room to be given in.", treatment=self.name))
        if not self.therapist_ids:
            raise UserError(self.env._("%(treatment)s has no therapist.", treatment=self.name))
        return {
            'name': self.name, 'appointment_duration': self.duration / 60, 'appointment_tz': prop.tz or 'UTC',
            'schedule_based_on': 'resources', 'resource_ids': [Command.set(rooms._tk_appointment_resources().ids)],
            'slot_creation_interval': STEP, 'location_id': prop.partner_id.id, 'tk_spa_treatment_id': self.id,
            'slot_ids': [Command.clear()] + [Command.create({
                'weekday': str(day), 'start_hour': prop.tk_spa_open, 'end_hour': prop.tk_spa_close,
            }) for day in range(1, 8)],
            'is_published': True,
        }

    def _tk_free_therapist(self, start, room, partner=None, busy=None):
        """A therapist free to give this treatment in `room` at `start` (UTC, naive): of the gender the guest asks
        for when one is."""
        self.ensure_one()
        Booking = self.env['tk.resort.spa.booking'].sudo()
        therapists = self.therapist_ids
        wanted = partner.tk_spa_therapist_gender if partner else False
        if wanted:
            therapists = therapists.filtered(lambda therapist: therapist.tk_therapist_gender == wanted) or therapists
        return next((therapist for therapist in therapists
                     if not Booking._tk_conflict(self, start, therapist, room, busy=busy)), None)

    def action_tk_book_online(self):
        """Publish the treatment as an online booking page (again: with today's rooms and hours)."""
        self.check_access('write')
        for treatment in self:
            values = treatment._tk_appointment_values()
            if treatment.tk_appointment_type_id:
                treatment.tk_appointment_type_id.sudo().write(values)
            else:
                treatment.sudo().tk_appointment_type_id = self.env['appointment.type'].sudo().create(values)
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


class AppointmentType(models.Model):
    _inherit = 'appointment.type'

    tk_spa_treatment_id = fields.Many2one('tk.resort.spa.treatment', string='Spa Treatment', readonly=True,
                                          index='btree_not_null', ondelete='cascade')

    def _slot_availability_prepare_resources_values(self, resources, start_dt_utc, end_dt_utc):
        values = super()._slot_availability_prepare_resources_values(resources, start_dt_utc, end_dt_utc)
        treatment = self.sudo().tk_spa_treatment_id
        if treatment:
            margin = timedelta(hours=4)
            start, end = start_dt_utc.replace(tzinfo=None) - margin, end_dt_utc.replace(tzinfo=None) + margin
            values['tk_spa_busy'] = self.env['tk.resort.spa.booking'].sudo()._tk_busy(
                treatment.therapist_ids, resources.sudo().tk_spa_room_id, start, end)
        return values

    def _resources_available_between_times(self, resources, start, stop, availability_values):
        """The spa's rules too: a therapist free to give the treatment in this room then (20.0: the slots and the
        booking check both ask this, per resource before)."""
        available = super()._resources_available_between_times(resources, start, stop, availability_values)
        busy = availability_values.get('tk_spa_busy')
        if busy is None:
            return available
        treatment = self.sudo().tk_spa_treatment_id
        return available.filtered(lambda resource: not resource.sudo().tk_spa_room_id or treatment._tk_free_therapist(
            start, resource.sudo().tk_spa_room_id, busy=busy))


class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    tk_spa_booking_id = fields.Many2one('tk.resort.spa.booking', string='Spa Booking', readonly=True, copy=False,
                                        index='btree_not_null', ondelete='set null')

    def _tk_book_online(self):
        """A spa page: the room Appointment chose when the spa's rules agree (another of the treatment's rooms if
        not), a free therapist (of the gender the guest asks for when one is free), the guest's stay."""
        treatment = self.appointment_type_id.sudo().tk_spa_treatment_id
        if not treatment:
            return super()._tk_book_online()
        guest = self._tk_online_guest()
        chosen = self.appointment_resource_ids.sudo().tk_spa_room_id
        rooms = chosen | self.appointment_type_id.sudo().resource_ids.tk_spa_room_id
        therapist = room = None
        for candidate in rooms:
            therapist = treatment._tk_free_therapist(self.start, candidate, partner=guest)
            if therapist:
                room = candidate
                break
        if not room or not guest:
            raise UserError(self.env._("Sorry, this time was just taken. Please choose another one."))
        if room not in chosen:
            self.booking_line_ids.sudo().write({'appointment_resource_id': room.tk_appointment_resource_id.id})
            self.invalidate_recordset(['appointment_resource_ids', 'resource_ids'])
        booking = self.env['tk.resort.spa.booking'].sudo().with_context(tk_online_sync=True).create({
            'treatment_id': treatment.id, 'partner_id': guest.id, 'start': self.start, 'therapist_id': therapist.id,
            'room_id': room.id, 'reservation_id': self._tk_online_stay(treatment.property_id, guest).id,
            'note': self.env._("Booked online."),
        })
        self.sudo().with_context(tk_online_sync=True).tk_spa_booking_id = booking
        return booking

    def _tk_online_booking(self):
        return self.tk_spa_booking_id or super()._tk_online_booking()

    def _tk_online_moved(self, booking):
        if booking._name == 'tk.resort.spa.booking' and self.start != booking.start:
            booking.start = self.start
        return super()._tk_online_moved(booking)


class TkResortSpaBooking(models.Model):
    _name = 'tk.resort.spa.booking'
    _inherit = ['tk.resort.spa.booking', 'tk.resort.online.booking.mixin']

    tk_event_ids = fields.One2many('calendar.event', 'tk_spa_booking_id', string='Appointments')

    def _tk_events(self):
        return self.tk_event_ids

    def write(self, vals):
        res = super().write(vals)
        if {'state', 'start', 'treatment_id'} & vals.keys():
            self._tk_sync_events(dict(vals, start=True) if 'treatment_id' in vals else vals)
        return res
