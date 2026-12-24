# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL

MAX_DAYS = 92
STATES = ['hold', 'confirmed', 'checked_in', 'checked_out']


class TkResortTapeChart(models.AbstractModel):
    """Data and edits of the tape chart: units × dates, the stays as bars (plan section 6, spike 2)."""
    _name = 'tk.resort.tape.chart'
    _description = 'Tape Chart'

    @api.model
    def tk_load(self, property_id=None, date_from=None, days=30):
        Property = self.env['tk.resort.property']
        prop = Property.browse(property_id).exists() if property_id else Property._tk_default_property()
        if not prop:
            return {'property': False, 'properties': []}
        prop.check_access('read')
        days = max(7, min(int(days or 30), MAX_DAYS))
        start = fields.Date.to_date(date_from) if date_from else prop.business_date - timedelta(days=2)
        end = start + timedelta(days=days)
        types = self.env['tk.resort.unit.type'].search([('property_id', '=', prop.id)])
        units = self.env['tk.resort.unit'].search([('property_id', '=', prop.id)])
        # the bars in one query (Phase 9 budget: 1,000 units x 90 days in under a second); the property is readable
        # (checked above) and its stays with it
        self.env['tk.resort.reservation'].check_access('read')
        self.env.flush_all()
        self.env.cr.execute(SQL(
            """SELECT l.id, l.reservation_id, l.unit_id, l.unit_type_id, l.date_from, l.date_to, l.state,
                      r.partner_id, r.group_id IS NOT NULL, r.name, p.name, p.tk_vip_level_id IS NOT NULL
                 FROM tk_resort_reservation_line l
                 JOIN tk_resort_reservation r ON r.id = l.reservation_id
                 JOIN res_partner p ON p.id = r.partner_id
                WHERE l.property_id = %s AND l.state = ANY(%s) AND l.date_from < %s AND l.date_to > %s
                ORDER BY l.date_from, l.id""", prop.id, STATES, end, start))
        lines = self.env.cr.fetchall()
        settled = [row[1] for row in lines if row[6] in ('checked_in', 'checked_out')]
        balances = {}
        if settled:
            self.env.cr.execute(SQL(
                """SELECT reservation_id, sum(balance) FROM tk_resort_folio
                    WHERE reservation_id = ANY(%s) GROUP BY reservation_id""", list(set(settled))))
            balances = dict(self.env.cr.fetchall())
        units_by_type = {}
        for unit in units:
            units_by_type.setdefault(unit.unit_type_id.id, []).append(unit)
        unassigned_by_type = {}
        for row in lines:
            if not row[2]:
                unassigned_by_type.setdefault(row[3], []).append(row)
        rows, unit_row, lane_row = [], {}, {}
        for type_index, unit_type in enumerate(types):
            rows.append({'kind': 'type', 'type': type_index})
            for unit in units_by_type.get(unit_type.id, []):
                unit_row[unit.id] = len(rows)
                rows.append({'kind': 'unit', 'type': type_index, 'id': unit.id, 'name': unit.name,
                             'parent': unit.parent_id.name or False, 'keys': len(unit.child_ids),
                             'hk': unit.hk_state, 'ready': unit.hk_ready})
            lanes = []   # end dates of the unassigned lanes of this type
            for row in unassigned_by_type.get(unit_type.id, []):
                line_id, date_from, date_to = row[0], row[4], row[5]
                lane = next((i for i, last in enumerate(lanes) if last <= date_from), None)
                if lane is None:
                    lane = len(lanes)
                    lanes.append(date_to)
                    lane_row[(unit_type.id, lane)] = len(rows)
                    rows.append({'kind': 'unassigned', 'type': type_index, 'lane': lane})
                lanes[lane] = date_to
                lane_row[line_id] = lane_row[(unit_type.id, lane)]
        guests, partner_names, reservation_names = {}, [], {}
        bookings = []
        for (line_id, reservation_id, unit_id, _type_id, date_from, date_to, state, partner_id, grouped,
             reservation_name, partner_name, vip) in lines:
            row = unit_row.get(unit_id) if unit_id else lane_row.get(line_id)
            if row is None:
                continue
            if partner_id not in guests:
                guests[partner_id] = len(guests)
                partner_names.append(partner_name)
            reservation_names[reservation_id] = reservation_name
            bookings.append([
                line_id, reservation_id, row, (date_from - start).days, (date_to - date_from).days, STATES.index(state),
                guests[partner_id], 1 if grouped else 0,
                1 if (balances.get(reservation_id) or 0.0) > 0.01 and state in ('checked_in', 'checked_out') else 0,
                1 if vip else 0,
            ])
        unit_blocks = self.env['tk.resort.unit.block'].search([
            ('property_id', '=', prop.id), ('state', '=', 'active'), ('date_from', '<', end), ('date_to', '>', start)])
        blocks = [[unit_row[block.unit_id.id], (block.date_from - start).days, (block.date_to - block.date_from).days,
                   0 if block.kind == 'out_of_order' else 1, block.reason or '']
                  for block in unit_blocks if block.unit_id.id in unit_row]
        free = self.env['tk.resort.availability']._tk_free(types, start, end)
        night_types = types.filtered(lambda t: t.booking_mode == 'night')
        total_units = sum(len(units_by_type.get(t.id, [])) for t in night_types)
        sold_per_day = [0] * days
        for unit_type in night_types:
            type_units = len(units_by_type.get(unit_type.id, []))
            for i, value in enumerate(free.get(unit_type.id, [])):
                sold_per_day[i] += type_units - value
        day = prop.business_date
        return {
            'property': {'id': prop.id, 'name': prop.name},
            'properties': [{'id': p.id, 'name': p.name} for p in Property.search([])],
            'dates': [fields.Date.to_string(start + timedelta(days=i)) for i in range(days)],
            'start': fields.Date.to_string(start),
            'today': fields.Date.to_string(day),
            'days': days,
            'types': [{'id': t.id, 'name': t.name, 'code': t.code, 'color': t.color, 'mode': t.booking_mode}
                      for t in types],
            'rows': rows,
            'bookings': bookings,
            'blocks': blocks,
            'guests': partner_names,
            'reservations': reservation_names,
            'occupancy': [round(100 * sold / total_units) if total_units else 0 for sold in sold_per_day],
            'stats': {
                'arrivals': self.env['tk.resort.reservation'].search_count([
                    ('property_id', '=', prop.id), ('state', '=', 'confirmed'), ('date_from', '=', day)]),
                'departures': self.env['tk.resort.reservation'].search_count([
                    ('property_id', '=', prop.id), ('state', '=', 'checked_in'), ('date_to', '=', day)]),
                'in_house': self.env['tk.resort.reservation'].search_count([
                    ('property_id', '=', prop.id), ('state', '=', 'checked_in')]),
                'dirty': len(units.filtered(lambda unit: unit.hk_state == 'dirty')),
                'ready': len(units.filtered('hk_ready')),
            },
            'can_edit': self.env.user.has_group('tk_resort.group_tk_resort_front_desk'),
        }

    @api.model
    def tk_move(self, line_id, unit_id=False, date_from=False, date_to=False, reprice=False):
        """A drag on the tape chart: another unit, other dates, or a longer / shorter stay."""
        if not self.env.user.has_group('tk_resort.group_tk_resort_front_desk'):
            raise UserError(self.env._("Only the front desk moves bookings."))
        line = self.env['tk.resort.reservation.line'].browse(line_id).exists()
        if not line:
            raise UserError(self.env._("This booking does not exist any more: the chart is refreshed."))
        unit = self.env['tk.resort.unit'].browse(unit_id) if unit_id else line.unit_id
        start = fields.Date.to_date(date_from) if date_from else line.date_from
        end = fields.Date.to_date(date_to) if date_to else line.date_to
        day = line.property_id.business_date
        state = line.state
        if state == 'checked_out':
            raise UserError(self.env._("A stay that is over does not move."))
        if state == 'checked_in':
            if start != line.date_from:
                raise UserError(self.env._("The guest is in house: the arrival does not change. Drag the end to "
                                           "extend or shorten, or drop on another unit to move them."))
            if end <= day:
                raise UserError(self.env._("An in-house stay ends after today: check the guest out instead."))
            if end != line.date_to:
                # the guest is here: booking-time restrictions (lead time, minimum stay) no longer apply
                line.with_context(tk_resort_keep_prices=not reprice, tk_resort_skip_checks=True).date_to = end
                if not reprice:
                    line._tk_fill_missing_nights()
            if unit != line.unit_id:
                line._tk_move(unit, max(day, line.date_from), keep_price=not reprice)
            return True
        values = {}
        if unit != line.unit_id:
            values['unit_id'] = unit.id
            if unit.unit_type_id != line.unit_type_id:
                if not reprice:
                    raise UserError(self.env._("%(unit)s is a %(type)s: confirm the price change to move there.",
                                               unit=unit.name, type=unit.unit_type_id.name))
                values['unit_type_id'] = unit.unit_type_id.id
        if (start, end) != (line.date_from, line.date_to):
            values.update(date_from=start, date_to=end)
        if values:
            line.write(values)
        return True


class TkResortReservationLine(models.Model):
    _inherit = 'tk.resort.reservation.line'

    def _tk_fill_missing_nights(self):
        """After an extension without repricing, price only the nights that have no price yet."""
        Pricing = self.env['tk.resort.pricing']
        for line in self:
            known = set(line.night_ids.mapped('date'))
            missing = [line.date_from + timedelta(days=i) for i in range(line.nights)
                       if line.date_from + timedelta(days=i) not in known]
            for day in missing:
                quote = Pricing._tk_quote(line.rate_plan_id, line.unit_type_id, day, day + timedelta(days=1),
                                          line.adults, line.children)
                for night in quote['nights']:
                    self.env['tk.resort.reservation.night'].with_context(tk_resort_internal=True).create(
                        dict(line._tk_night_vals(night), line_id=line.id))
            line._tk_recompute_tourist_tax()
