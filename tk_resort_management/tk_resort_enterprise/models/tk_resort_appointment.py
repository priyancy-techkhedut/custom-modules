# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Booking pages with Odoo Appointment (plan 15.2, item 2): what an appointment booked online becomes.

The website creates a calendar event; each kind of page (spa treatment, activity) turns it into the resort's own
booking (`_tk_book_online`), charged to the guest's folio when they stay at the property that day. From then on
both sides follow each other: cancelled or a no-show on one side is on the other (`tk_online_sync` in the context
stops the echo)."""
from odoo import api, fields, models


class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    @api.model_create_multi
    def create(self, vals_list):
        events = super().create(vals_list)
        if not self.env.context.get('tk_online_sync'):
            for event in events.filtered(lambda event: event.active and event.appointment_type_id):
                event._tk_book_online()
        return events

    def _tk_book_online(self):
        """Turn the appointment into the resort's booking. Hook: each kind of booking page answers for its own."""
        return None

    def _tk_online_booking(self):
        """The resort's booking this appointment made. Hook."""
        return None

    def _tk_online_guest(self):
        self.ensure_one()
        return self.appointment_booker_id or (self.partner_ids - self.user_id.partner_id)[:1] or self.partner_ids[:1]

    def _tk_online_stay(self, prop, guest):
        """The guest's stay at `prop` on the day of the appointment, if any: the booking is charged to it."""
        self.ensure_one()
        day = fields.Datetime.context_timestamp(self.with_context(tz=prop.tz or 'UTC'), self.start).date()
        return self.env['tk.resort.reservation'].sudo().search([
            ('partner_id', '=', guest.id), ('property_id', '=', prop.id), ('state', 'in', ('confirmed', 'checked_in')),
            ('date_from', '<=', day), ('date_to', '>=', day)], limit=1)

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get('tk_online_sync') and {'active', 'appointment_status', 'start'} & vals.keys():
            for event in self:
                booking = event._tk_online_booking()
                if not booking or booking.state != 'confirmed':
                    continue
                booking = booking.sudo().with_context(tk_online_sync=True)
                if not event.active or event.appointment_status == 'cancelled':
                    booking.action_cancel()
                elif event.appointment_status == 'no_show':
                    booking.action_no_show()
                elif 'start' in vals:
                    event._tk_online_moved(booking)
        return res

    def _tk_online_moved(self, booking):
        """The appointment was moved in the calendar. Hook: a spa booking follows; an activity session does not."""
        return None

    def unlink(self):
        if not self.env.context.get('tk_online_sync'):
            for event in self:
                booking = event._tk_online_booking()
                if booking:
                    booking.sudo().with_context(tk_online_sync=True).action_cancel()
        return super().unlink()


class TkResortOnlineBookingMixin(models.AbstractModel):
    """A resort booking that may come from a booking page: its appointment follows it."""
    _name = 'tk.resort.online.booking.mixin'
    _description = 'Booked Online'

    def _tk_events(self):
        raise NotImplementedError

    def _tk_sync_events(self, vals):
        if self.env.context.get('tk_online_sync'):
            return
        for booking in self:
            events = booking._tk_events().sudo().with_context(tk_online_sync=True)
            if not events:
                continue
            if booking.state == 'cancelled':
                events.action_archive()
            elif booking.state == 'no_show':
                events.appointment_status = 'no_show'
            elif booking.state in ('done', 'attended'):
                events.appointment_status = 'attended'
            elif booking.state == 'confirmed' and 'start' in vals:
                events.filtered(lambda event: event.start != booking.start).write(
                    {'start': booking.start, 'stop': booking.end})
