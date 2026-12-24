# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import secrets

from odoo import Command, api, fields, models
from odoo.exceptions import UserError

# the expected arrival of a stay: every half hour, empty for "at the check-in time"
ARRIVAL_TIMES = [(f'{hour:02d}:{minute:02d}', f'{hour:02d}:{minute:02d}') for hour in range(24) for minute in (0, 30)]


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_require_registration = fields.Boolean(
        string='Registration Card Required', help="Check-in needs a signed, complete registration card.")
    tk_registration_definition = fields.PropertiesDefinition(
        'Registration Card Fields', help="Fields your country or your team asks on the registration card.")
    tk_checkin_ready_only = fields.Boolean(
        string='Check In to Ready Units Only', help="Refuse a check-in while its unit is not cleaned (and inspected).")
    tk_rating_request = fields.Boolean(
        string='Ask Guests to Rate Their Stay', default=True,
        help="After check-out, the guest gets an e-mail to rate the stay in one click.")


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    checked_in_at = fields.Datetime(readonly=True, copy=False)
    checked_out_at = fields.Datetime(readonly=True, copy=False)
    registration_ids = fields.One2many('tk.resort.registration', 'reservation_id', string='Registration Cards')
    registration_complete = fields.Boolean(compute='_compute_registration_complete')
    tk_unassigned = fields.Boolean(compute='_compute_tk_unassigned', string='Units to Assign')
    tk_pass_token = fields.Char(
        string='Guest Pass', copy=False, readonly=True, index='btree_not_null',
        help="Code on the guests' wristbands or cards, given at check-in: outlets find the stay with it.")
    tk_expected_arrival = fields.Selection(
        ARRIVAL_TIMES, string='Expected Arrival', copy=False,
        help="When the guest expects to arrive, in the property's time. Empty: the property's check-in time. "
             "The Control Room plans the rooms to be ready by then.")

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_unique_pass_idx" ON "%s" ' % (self._table, self._table)
            + '(tk_pass_token) WHERE tk_pass_token IS NOT NULL')

    @api.depends('line_ids.unit_id')
    def _compute_tk_unassigned(self):
        for reservation in self:
            reservation.tk_unassigned = any(not line.unit_id for line in reservation.line_ids)

    @api.depends('registration_ids.is_complete')
    def _compute_registration_complete(self):
        for reservation in self:
            reservation.registration_complete = any(reservation.registration_ids.mapped('is_complete'))

    # ------------------------------------------------------------------ check-in

    def _tk_assign_units(self):
        """Give a free unit to every unassigned unit of the reservation."""
        Availability = self.env['tk.resort.availability']
        for line in self.line_ids.filtered(lambda line: not line.unit_id):
            free = Availability._tk_free_units(line.unit_type_id, line.date_from, line.date_to, exclude_lines=line)
            if not free:
                raise UserError(self.env._("No %(type)s is free for the whole stay: move a booking on the tape chart.",
                                           type=line.unit_type_id.name))
            line.unit_id = free[0]

    def action_assign_units(self):
        self._tk_assign_units()
        return True

    def action_check_in(self):
        for reservation in self:
            day = reservation.property_id.business_date
            if reservation.state != 'confirmed':
                raise UserError(self.env._("Only confirmed reservations are checked in."))
            if not (reservation.date_from <= day < reservation.date_to):
                raise UserError(self.env._(
                    "%(reservation)s arrives on %(arrival)s; the business date is %(date)s.",
                    reservation=reservation.name, arrival=reservation.date_from, date=day))
            if reservation.property_id.tk_require_registration and not reservation.registration_complete:
                raise UserError(self.env._("%(reservation)s needs a complete, signed registration card first.",
                                           reservation=reservation.name))
            reservation._tk_assign_units()
            not_ready = reservation.line_ids.unit_id.filtered(lambda unit: not unit.hk_ready)
            if reservation.property_id.tk_checkin_ready_only and not_ready:
                raise UserError(self.env._("%(units)s is not ready yet: housekeeping is on it.",
                                           units=', '.join(not_ready.mapped('name'))))
            reservation.write({'state': 'checked_in', 'checked_in_at': fields.Datetime.now()})
            reservation._tk_ensure_pass()
            reservation._tk_main_folio()
            # nights of a late arrival (already closed) and day-use units are charged now
            reservation._tk_post_unposted_nights(until=day)
            for line in reservation.line_ids.filtered(lambda line: line.unit_type_id.booking_mode == 'day'):
                reservation._tk_post_night(line, line.date_from)
            reservation.message_post(body=self.env._("Checked in: %(units)s.", units=reservation.unit_names))
        return True

    # ------------------------------------------------------------------ guest pass

    def _tk_ensure_pass(self):
        for reservation in self.filtered(lambda reservation: not reservation.tk_pass_token):
            reservation.tk_pass_token = f"TKR{secrets.token_hex(5).upper()}"

    def action_new_pass(self):
        """A wristband lost: a new code, the old one stops working everywhere."""
        self.write({'tk_pass_token': False})
        self._tk_ensure_pass()
        for reservation in self:
            reservation.message_post(body=self.env._("New guest pass: the previous wristbands no longer work."))
        return True

    @api.model
    def _tk_find_stays(self, query, properties=None, limit=8):
        """Stays in house matching a guest pass (exactly), a unit, a reservation number or a guest name."""
        query = (query or '').strip()
        if not query:
            return self.browse()
        domain = [('state', '=', 'checked_in')]
        if properties:
            domain.append(('property_id', 'in', properties.ids))
        by_pass = self.search(domain + [('tk_pass_token', '=', query.upper())], limit=1)
        if by_pass:
            return by_pass
        return self.search(domain + ['|', '|', ('line_ids.unit_id.name', '=ilike', query),
                                     ('name', '=ilike', query), ('partner_id.name', 'ilike', query)], limit=limit)

    def action_registration(self):
        self.ensure_one()
        card = self.registration_ids[:1] or self.env['tk.resort.registration'].create({'reservation_id': self.id})
        return {'type': 'ir.actions.act_window', 'res_model': 'tk.resort.registration', 'res_id': card.id,
                'view_mode': 'form', 'target': 'new'}

    # ------------------------------------------------------------------ check-out

    def action_check_out(self):
        self.ensure_one()
        if self.state != 'checked_in':
            raise UserError(self.env._("Only checked-in reservations are checked out."))
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Check Out %(reservation)s", reservation=self.name),
            'res_model': 'tk.resort.checkout.wizard', 'view_mode': 'form', 'target': 'new',
            'context': {'default_reservation_id': self.id},
        }

    def _tk_shorten_to(self, day):
        """Early departure: the stay ends on `day`; nights after it are no longer sold."""
        for line in self.line_ids.filtered(lambda line: line.date_to > day):
            end = max(day, fields.Date.add(line.date_from, days=1))
            line.night_ids.filtered(lambda night: night.date >= end).with_context(tk_resort_internal=True).unlink()
            line.with_context(tk_resort_keep_prices=True, tk_resort_skip_checks=True).date_to = end
            line._tk_recompute_tourist_tax()

    def _tk_check_out(self, settlements=None):
        """settlements: {folio id: ('pay', journal) | ('ledger', None) | ('open', None)}; default: leave open."""
        self.ensure_one()
        if self.state != 'checked_in':
            raise UserError(self.env._("Only checked-in reservations are checked out."))
        day = self.property_id.business_date
        if day < self.date_to:
            self._tk_shorten_to(day)
            self.message_post(body=self.env._("Early departure on %(date)s.", date=day))
        self._tk_post_unposted_nights()
        settlements = settlements or {}
        for folio in self.folio_ids.filtered(lambda folio: folio.state == 'open'):
            how, journal = settlements.get(folio.id, ('open', None))
            if how == 'ledger' and not folio.partner_id.commercial_partner_id.tk_city_ledger:
                raise UserError(self.env._("%(payer)s is not allowed direct billing: settle %(folio)s at the desk.",
                                           payer=folio.partner_id.name, folio=folio.name))
            folio._tk_invoice()
            if how == 'pay' and journal:
                folio._tk_register_payment(journal)
        self.write({'state': 'checked_out', 'checked_out_at': fields.Datetime.now()})
        # the room is empty: it can be sold again from tonight (the night of an arrival-day departure stays charged)
        self.line_ids.filtered(lambda line: line.date_to > day).write({'tk_released_on': day})
        self.message_post(body=self.env._("Checked out."))
        self.request_ids.filtered(lambda r: r.state in ('new', 'in_progress')).action_cancel()
        self._tk_send_guest_message('folio')
        self._tk_ask_rating()
        return True

    def _tk_ask_rating(self):
        """How was your stay? One e-mail after check-out (and another way when an add-on has one), when the property
        asks guests to rate."""
        template = self.env.ref('tk_resort.mail_template_stay_rating', raise_if_not_found=False)
        asked = self.filtered(lambda r: r.property_id.tk_rating_request)
        for reservation in asked:
            if template and reservation.partner_id.email:
                # as rating_send_request, in the resort's e-mail layout (it would force Odoo's light one)
                reservation.with_context(mail_notify_force_send=False).message_post_with_source(
                    template.with_context(lang=reservation.partner_id.lang), force_send=False,
                    subtype_xmlid='mail.mt_note')
        asked._tk_send_guest_message('feedback')

    def _rating_get_operator(self):
        """The resort is rated, not a person."""
        return self.env['res.partner']


class TkResortReservationLine(models.Model):
    _inherit = 'tk.resort.reservation.line'

    def _tk_move(self, unit, move_date=None, keep_price=True):
        """Move to another unit from `move_date` (default: the arrival). Mid-stay, the line is split: the
        nights already spent stay with the first unit, the others go with their frozen prices."""
        self.ensure_one()
        move_date = move_date or self.date_from
        if self.state in ('checked_out', 'cancelled', 'no_show'):
            raise UserError(self.env._("This stay is over: it cannot move."))
        if not (self.date_from <= move_date < self.date_to):
            raise UserError(self.env._("The move date must be a night of the stay."))
        reasons = self.env['tk.resort.pricing']._tk_capacity_reasons(unit.unit_type_id, self.adults, self.children)
        if reasons:
            raise UserError('\n'.join(reasons))
        ctx = {'tk_resort_skip_checks': True}
        if keep_price:
            ctx['tk_resort_keep_prices'] = True
        if move_date == self.date_from:
            self.with_context(**ctx).write({'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id})
            return self
        later_nights = self.night_ids.filtered(lambda night: night.date >= move_date)
        end = self.date_to
        self.with_context(tk_resort_keep_prices=True, tk_resort_skip_checks=True).date_to = move_date
        second = self.with_context(**ctx).create({
            'reservation_id': self.reservation_id.id, 'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id,
            'rate_plan_id': self.rate_plan_id.id, 'date_from': move_date, 'date_to': end, 'adults': self.adults,
            'children': self.children, 'sequence': self.sequence + 1,
        })
        if keep_price:
            later_nights.with_context(tk_resort_internal=True).write({'line_id': second.id})
        else:
            later_nights.with_context(tk_resort_internal=True).unlink()
        (self | second)._tk_recompute_tourist_tax()
        self.reservation_id.message_post(body=self.env._(
            "Moved from %(old)s to %(new)s on %(date)s.", old=self.unit_id.name, new=unit.name, date=move_date))
        return second

    def action_move(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Move to Another Unit"),
            'res_model': 'tk.resort.room.move.wizard', 'view_mode': 'form', 'target': 'new',
            'context': {'default_line_id': self.id},
        }
