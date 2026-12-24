# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The availability ledger (plan ADR-003, proven by spike 1).

`tk.resort.inventory`: one row per unit type and date, `total` units and `sold` units.
`tk.resort.unit.night`: one row per unit and date that is taken, either by the stay of a reservation line
or, for multi-key villas, by a *linked* block (a key booked blocks its villa; a villa booked blocks its keys).

After any change that can move availability, the service locks the inventory rows it touches, in a fixed
order (no deadlocks), rebuilds the night rows and recounts `sold` from the reservation lines and group
blocks. More sold than units is refused with a clear message; the CHECK constraint is the safety net.
Odoo's REPEATABLE READ transactions turn a race on the same rows into a serialization failure, which Odoo
retries: the database, not Python, refuses a double booking.
"""
from collections import defaultdict
from datetime import timedelta

from psycopg2 import errors

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL


def _nights(date_from, date_to):
    return [date_from + timedelta(days=i) for i in range((date_to - date_from).days)]


class TkResortInventory(models.Model):
    _name = 'tk.resort.inventory'
    _description = 'Availability per Unit Type and Date'
    _order = 'date, unit_type_id'
    _log_access = False

    unit_type_id = fields.Many2one('tk.resort.unit.type', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one('tk.resort.property', required=True, ondelete='cascade', index=True)
    date = fields.Date(required=True)
    total = fields.Integer(required=True, help="Active units of the type.")
    sold = fields.Integer(required=True, default=0,
                          help="Units taken: assigned stays and villa links, unassigned bookings, unpicked blocks.")
    free = fields.Integer(compute='_compute_free')

    _sql_constraints = [
        ('unique_day', 'UNIQUE(unit_type_id, date)', 'One availability row per unit type and date.'),
        ('sold_within_total', 'CHECK(sold >= 0 AND sold <= total)', 'More units sold than the unit type has.'),
    ]

    @api.depends('total', 'sold')
    def _compute_free(self):
        for row in self:
            row.free = row.total - row.sold


class TkResortUnitNight(models.Model):
    _name = 'tk.resort.unit.night'
    _description = 'Unit Taken on a Date'
    _order = 'date, unit_id'
    _log_access = False

    unit_id = fields.Many2one('tk.resort.unit', required=True, ondelete='cascade', index=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', required=True, ondelete='cascade')
    date = fields.Date(required=True)
    line_id = fields.Many2one('tk.resort.reservation.line', ondelete='cascade', index=True)
    block_id = fields.Many2one('tk.resort.unit.block', ondelete='cascade', index='btree_not_null')
    kind = fields.Selection([('stay', 'Stay'), ('block', 'Out of Order'), ('linked', 'Villa Link')], required=True)

    _sql_constraints = [
        ('unique_unit_day', 'UNIQUE(unit_id, date)', 'This unit is already taken on this date.'),
    ]

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE INDEX IF NOT EXISTS "%s_type_date_idx_idx" ON "%s" ' % (self._table, self._table)
            + '(unit_type_id, date)')


class TkResortAvailability(models.AbstractModel):
    _name = 'tk.resort.availability'
    _description = 'Availability Service'

    # ------------------------------------------------------------------ keys

    @api.model
    def _tk_footprint(self, lines):
        """(keys, units) a set of lines touches: {(unit type id, date)} and unit ids, villa family included."""
        keys, units = set(), set()
        for line in lines:
            if not (line.unit_type_id and line.date_from and line.date_to):
                continue
            days = _nights(line.date_from, line.date_to)
            keys.update((line.unit_type_id.id, day) for day in days)
            unit = line.unit_id
            if unit:
                family = unit.parent_id | unit.child_ids | unit.parent_id.child_ids
                units.update((unit | family).ids)
                for member in family:
                    keys.update((member.unit_type_id.id, day) for day in days)
        return keys, units

    @api.model
    def _tk_blocks_footprint(self, unit_blocks):
        """(keys, units) of unit blocks (out of order), villa family included."""
        keys, units = set(), set()
        for block in unit_blocks:
            if not (block.unit_id and block.date_from and block.date_to):
                continue
            days = _nights(block.date_from, block.date_to)
            unit = block.unit_id
            family = unit | unit.parent_id | unit.child_ids | unit.parent_id.child_ids
            units.update(family.ids)
            for member in family:
                keys.update((member.unit_type_id.id, day) for day in days)
        return keys, units

    @api.model
    def _tk_block_footprint(self, blocks):
        keys = set()
        for block in blocks:
            if block.unit_type_id and block.date_from and block.date_to:
                keys.update((block.unit_type_id.id, day) for day in _nights(block.date_from, block.date_to))
        return keys

    # ------------------------------------------------------------------ write side

    @api.model
    def _tk_sync(self, lines=None, keys=(), units=(), blocks=None):
        """Rebuild the night rows of `lines` and of the unit `blocks`, the villa links of `units`, recount
        `keys`; refuse overbooking."""
        lines = (lines or self.env['tk.resort.reservation.line']).exists()
        blocks = (blocks or self.env['tk.resort.unit.block']).exists()
        line_keys, line_units = self._tk_footprint(lines)
        block_keys, block_units = self._tk_blocks_footprint(blocks)
        keys = set(keys) | line_keys | block_keys
        units = set(units) | line_units | block_units
        if not keys:
            return
        self.env.flush_all()
        cr = self.env.cr
        type_ids, days = self._tk_key_arrays(keys)
        self._tk_ensure_rows(type_ids, days)
        cr.execute(SQL(
            """SELECT id FROM tk_resort_inventory
                WHERE (unit_type_id, date) IN (SELECT * FROM unnest(%s::int[], %s::date[]))
                ORDER BY unit_type_id, date FOR NO KEY UPDATE""", type_ids, days),
            log_exceptions=False)  # idem: a race on the same rows is retried, not an error
        link_days = sorted({day for _type, day in keys})
        parents = self._tk_clear_links(units, link_days) if units else None
        if lines:
            self._tk_rebuild_stays(lines)
        if blocks:
            self._tk_rebuild_blocks(blocks)
        if parents:
            self._tk_build_links(parents, link_days)
        self._tk_recount(type_ids, days)
        self.env['tk.resort.inventory'].invalidate_model()
        self.env['tk.resort.unit.night'].invalidate_model()

    @api.model
    def _tk_key_arrays(self, keys):
        ordered = sorted(keys)
        return [type_id for type_id, _day in ordered], [day for _type_id, day in ordered]

    @api.model
    def _tk_ensure_rows(self, type_ids, days):
        self.env.cr.execute(SQL(
            """INSERT INTO tk_resort_inventory (unit_type_id, property_id, date, total, sold)
               SELECT k.type_id, t.property_id, k.day,
                      (SELECT count(*) FROM tk_resort_unit u WHERE u.unit_type_id = k.type_id AND u.active), 0
                 FROM unnest(%s::int[], %s::date[]) AS k(type_id, day)
                 JOIN tk_resort_unit_type t ON t.id = k.type_id
               ON CONFLICT (unit_type_id, date) DO NOTHING""", type_ids, days),
            log_exceptions=False)  # a concurrent insert is a serialization failure that Odoo retries

    @api.model
    def _tk_rebuild_stays(self, lines):
        """Night rows of these lines. A unit taken by another stay is refused with a clear message: checked
        first with a plain query; the unique index stays as the safety net for a race between transactions."""
        cr = self.env.cr
        cr.execute(SQL("DELETE FROM tk_resort_unit_night WHERE line_id = ANY(%s)", lines.ids))
        cr.execute(SQL(
            """SELECT l.id FROM tk_resort_reservation_line l
                 JOIN tk_resort_unit_night n ON n.unit_id = l.unit_id AND n.kind IN ('stay', 'block')
                                            AND n.date >= l.date_from AND n.date < LEAST(l.date_to, COALESCE(l.tk_released_on, l.date_to))
                WHERE l.id = ANY(%s) AND l.tk_blocking LIMIT 1""", lines.ids))
        if cr.fetchone():
            raise UserError(self._tk_taken_message(lines))
        try:
            with cr.savepoint():
                cr.execute(SQL(
                    """INSERT INTO tk_resort_unit_night (unit_id, unit_type_id, date, line_id, kind)
                       SELECT l.unit_id, l.unit_type_id, d::date, l.id, 'stay'
                         FROM tk_resort_reservation_line l,
                              -- released at check-out: the unit is free from that night on
                              generate_series(l.date_from, LEAST(l.date_to, COALESCE(l.tk_released_on, l.date_to)) - 1, interval '1 day') AS d
                        WHERE l.id = ANY(%s) AND l.unit_id IS NOT NULL AND l.tk_blocking""", lines.ids),
                    log_exceptions=False)
        except errors.UniqueViolation:
            raise UserError(self._tk_taken_message(lines)) from None

    @api.model
    def _tk_taken_message(self, lines):
        """Explain which unit is taken, by what, for a refused stay."""
        for line in lines.filtered(lambda line: line.unit_id and line.tk_blocking):
            self.env.cr.execute(SQL(
                """SELECT n.date, n.line_id, n.kind FROM tk_resort_unit_night n
                    WHERE n.unit_id = %s AND n.date >= %s AND n.date < %s AND n.kind IN ('stay', 'block')
                      AND n.line_id IS DISTINCT FROM %s
                    ORDER BY n.date LIMIT 1""", line.unit_id.id, line.date_from, line.date_to, line.id))
            row = self.env.cr.fetchone()
            if row and row[2] == 'block':
                return self.env._("%(unit)s is out of order on %(date)s.", unit=line.unit_id.name, date=row[0])
            if row:
                day, other_line_id, _kind = row
                other = self.env['tk.resort.reservation.line'].sudo().browse(other_line_id).reservation_id
                return self.env._("%(unit)s is already booked on %(date)s (%(reservation)s).",
                                  unit=line.unit_id.name, date=day, reservation=other.name)
        return self.env._("A unit of this booking was just taken by another booking. Search again.")

    @api.model
    def _tk_rebuild_blocks(self, blocks):
        """Night rows of out-of-order blocks; refused when a guest is booked on one of those nights."""
        cr = self.env.cr
        cr.execute(SQL("DELETE FROM tk_resort_unit_night WHERE block_id = ANY(%s)", blocks.ids))
        cr.execute(SQL(
            """SELECT b.id, n.date, n.line_id, n.kind FROM tk_resort_unit_block b
                 JOIN tk_resort_unit_night n ON n.unit_id = b.unit_id AND n.kind IN ('stay', 'block')
                                            AND n.date >= b.date_from AND n.date < b.date_to
                WHERE b.id = ANY(%s) AND b.tk_holding
                ORDER BY n.date LIMIT 1""", blocks.ids))
        clash = cr.fetchone()
        if clash:
            block = self.env['tk.resort.unit.block'].browse(clash[0])
            if clash[3] == 'block':
                raise UserError(self.env._("%(unit)s is already out of order on %(date)s.", unit=block.unit_id.name,
                                           date=clash[1]))
            other = self.env['tk.resort.reservation.line'].sudo().browse(clash[2]).reservation_id
            raise UserError(self.env._(
                "%(unit)s is booked on %(date)s (%(reservation)s): move the guest before blocking the unit.",
                unit=block.unit_id.name, date=clash[1], reservation=other.name))
        try:
            with cr.savepoint():
                cr.execute(SQL(
                    """INSERT INTO tk_resort_unit_night (unit_id, unit_type_id, date, block_id, kind)
                       SELECT b.unit_id, u.unit_type_id, d::date, b.id, 'block'
                         FROM tk_resort_unit_block b
                         JOIN tk_resort_unit u ON u.id = b.unit_id,
                              generate_series(b.date_from, b.date_to - 1, interval '1 day') AS d
                        WHERE b.id = ANY(%s) AND b.tk_holding""", blocks.ids), log_exceptions=False)
        except errors.UniqueViolation:
            raise UserError(self.env._("A unit of this block was just booked or blocked. Look again.")) from None

    @api.model
    def _tk_clear_links(self, unit_ids, days):
        """Remove the villa links of the villas touched; they are rebuilt from the stays after the change."""
        units = self.env['tk.resort.unit'].with_context(active_test=False).browse(unit_ids)
        parents = units.parent_id | units.filtered('child_ids')
        if parents:
            self.env.cr.execute(SQL(
                "DELETE FROM tk_resort_unit_night WHERE kind = 'linked' AND unit_id = ANY(%s) AND date = ANY(%s)",
                (parents | parents.child_ids).ids, days))
        return parents

    @api.model
    def _tk_build_links(self, parents, days):
        """Villa links over `days`: a villa is blocked when one of its keys stays, a key when its villa stays."""
        cr = self.env.cr
        cr.execute(SQL(
            """SELECT p.name, c.name, n1.date
                 FROM tk_resort_unit_night n1
                 JOIN tk_resort_unit p ON p.id = n1.unit_id
                 JOIN tk_resort_unit c ON c.parent_id = p.id
                 JOIN tk_resort_unit_night n2 ON n2.unit_id = c.id AND n2.date = n1.date AND n2.kind IN ('stay', 'block')
                WHERE n1.kind IN ('stay', 'block') AND p.id = ANY(%s) AND n1.date = ANY(%s)
                ORDER BY n1.date LIMIT 1""", parents.ids, days))
        clash = cr.fetchone()
        if clash:
            raise UserError(self.env._("%(unit)s is not free on %(date)s: villa %(villa)s and its key %(key)s cannot "
                                       "both be booked.", unit=clash[0], villa=clash[0], key=clash[1], date=clash[2]))
        cr.execute(SQL(
            """INSERT INTO tk_resort_unit_night (unit_id, unit_type_id, date, kind)
               SELECT DISTINCT p.id, p.unit_type_id, n.date, 'linked'
                 FROM tk_resort_unit_night n
                 JOIN tk_resort_unit c ON c.id = n.unit_id
                 JOIN tk_resort_unit p ON p.id = c.parent_id
                WHERE n.kind IN ('stay', 'block') AND p.id = ANY(%s) AND n.date = ANY(%s)""", parents.ids, days))
        cr.execute(SQL(
            """INSERT INTO tk_resort_unit_night (unit_id, unit_type_id, date, kind)
               SELECT c.id, c.unit_type_id, n.date, 'linked'
                 FROM tk_resort_unit_night n
                 JOIN tk_resort_unit c ON c.parent_id = n.unit_id
                WHERE n.kind IN ('stay', 'block') AND n.unit_id = ANY(%s) AND n.date = ANY(%s)""", parents.ids, days))

    @api.model
    def _tk_sold_query(self, type_ids, days):
        return SQL(
            """SELECT k.type_id, k.day, i.total,
                      (SELECT count(DISTINCT n.unit_id) FROM tk_resort_unit_night n
                        WHERE n.unit_type_id = k.type_id AND n.date = k.day)
                    + (SELECT count(*) FROM tk_resort_reservation_line l
                        WHERE l.unit_type_id = k.type_id AND l.unit_id IS NULL AND l.tk_blocking
                          AND l.date_from <= k.day AND LEAST(l.date_to, COALESCE(l.tk_released_on, l.date_to)) > k.day)
                    + (SELECT COALESCE(sum(GREATEST(b.quantity - (
                                SELECT count(*) FROM tk_resort_reservation_line l2
                                 WHERE l2.block_id = b.id AND l2.tk_blocking
                                   AND l2.date_from <= k.day AND l2.date_to > k.day), 0)), 0)
                         FROM tk_resort_group_block b
                        WHERE b.unit_type_id = k.type_id AND b.tk_holding
                          AND b.date_from <= k.day AND b.date_to > k.day) AS sold
                 FROM unnest(%s::int[], %s::date[]) AS k(type_id, day)
                 JOIN tk_resort_inventory i ON i.unit_type_id = k.type_id AND i.date = k.day
                ORDER BY k.type_id, k.day""", type_ids, days)

    @api.model
    def _tk_recount(self, type_ids, days):
        cr = self.env.cr
        cr.execute(self._tk_sold_query(type_ids, days))
        rows = cr.fetchall()
        over = [(type_id, day, total, sold) for type_id, day, total, sold in rows if sold > total]
        if over:
            type_id, day, total, sold = over[0]
            unit_type = self.env['tk.resort.unit.type'].sudo().browse(type_id)
            raise UserError(self.env._(
                "No %(type)s left on %(date)s: %(sold)s would be taken for %(total)s units.",
                type=unit_type.name, date=day, sold=sold, total=total))
        cr.execute(SQL(
            """UPDATE tk_resort_inventory i SET sold = v.sold
                 FROM unnest(%s::int[], %s::date[], %s::int[]) AS v(type_id, day, sold)
                WHERE i.unit_type_id = v.type_id AND i.date = v.day""",
            [row[0] for row in rows], [row[1] for row in rows], [row[3] for row in rows]))

    @api.model
    def _tk_refresh_totals(self, unit_types, from_date=None):
        """Units added, archived or moved: new totals for the future dates of these types."""
        unit_types = unit_types.exists()
        if not unit_types:
            return
        self.env.flush_all()
        cr = self.env.cr
        from_date = from_date or min(unit_types.mapped('property_id.business_date'))
        # every change recounts `sold`, so the stored value is current; check the new totals before writing them
        cr.execute(SQL(
            """SELECT i.unit_type_id, i.date, i.sold, c.units
                 FROM tk_resort_inventory i
                 JOIN (SELECT t.id AS type_id, (SELECT count(*) FROM tk_resort_unit u
                                                 WHERE u.unit_type_id = t.id AND u.active) AS units
                         FROM tk_resort_unit_type t WHERE t.id = ANY(%s)) c ON c.type_id = i.unit_type_id
                WHERE i.date >= %s
                ORDER BY i.unit_type_id, i.date FOR NO KEY UPDATE OF i""", unit_types.ids, from_date))
        rows = cr.fetchall()
        over = [row for row in rows if row[2] > row[3]]
        if over:
            type_id, day, sold, units = over[0]
            raise UserError(self.env._(
                "%(type)s would have %(total)s units on %(date)s but %(sold)s are booked: move those bookings first.",
                type=self.env['tk.resort.unit.type'].sudo().browse(type_id).name, total=units, date=day, sold=sold))
        if rows:
            cr.execute(SQL(
                """UPDATE tk_resort_inventory i SET total = v.units
                     FROM unnest(%s::int[], %s::date[], %s::int[]) AS v(type_id, day, units)
                    WHERE i.unit_type_id = v.type_id AND i.date = v.day""",
                [row[0] for row in rows], [row[1] for row in rows], [row[3] for row in rows]))
        self.env['tk.resort.inventory'].invalidate_model()

    # ------------------------------------------------------------------ read side

    @api.model
    def _tk_free(self, unit_types, date_from, date_to):
        """{unit type id: [free units per night]} for the nights from `date_from` to `date_to` (excluded)."""
        days = _nights(date_from, date_to)
        result = {}
        if not unit_types or not days:
            return {unit_type.id: [] for unit_type in unit_types}
        self.env.flush_all()
        self.env.cr.execute(SQL(
            """SELECT unit_type_id, date, total - sold FROM tk_resort_inventory
                WHERE unit_type_id = ANY(%s) AND date >= %s AND date < %s""", unit_types.ids, date_from, date_to))
        found = defaultdict(dict)
        for type_id, day, free in self.env.cr.fetchall():
            found[type_id][day] = free
        counts = dict(self.env['tk.resort.unit'].sudo()._read_group(
            [('unit_type_id', 'in', unit_types.ids)], ['unit_type_id'], ['__count']))
        for unit_type in unit_types:
            default = counts.get(unit_type.sudo(), 0)
            result[unit_type.id] = [found[unit_type.id].get(day, default) for day in days]
        return result

    @api.model
    def _tk_free_units(self, unit_type, date_from, date_to, exclude_lines=None):
        """Active units of the type with nothing on any of these nights (ignoring `exclude_lines`), not out of
        service; ready units first."""
        self.env.flush_all()
        self.env.cr.execute(SQL(
            """SELECT u.id FROM tk_resort_unit u
                WHERE u.unit_type_id = %s AND u.active
                  AND NOT EXISTS (
                      SELECT 1 FROM tk_resort_unit_night n
                       WHERE n.unit_id = u.id AND n.date >= %s AND n.date < %s
                         AND (n.line_id IS NULL OR NOT (n.line_id = ANY(%s))))
                  AND NOT EXISTS (
                      SELECT 1 FROM tk_resort_unit_block b
                       WHERE b.unit_id = u.id AND b.state = 'active' AND b.kind = 'out_of_service'
                         AND b.date_from < %s AND b.date_to > %s)
                ORDER BY CASE u.hk_state WHEN 'inspected' THEN 0 WHEN 'clean' THEN 1 ELSE 2 END,
                         u.sequence, u.name, u.id""",
            unit_type.id, date_from, date_to, (exclude_lines.ids if exclude_lines else []), date_to, date_from))
        return self.env['tk.resort.unit'].browse([row[0] for row in self.env.cr.fetchall()])

    @api.model
    def _tk_unit_has_future_nights(self, units):
        self.env.flush_all()
        self.env.cr.execute(SQL(
            """SELECT u.name FROM tk_resort_unit_night n JOIN tk_resort_unit u ON u.id = n.unit_id
                 JOIN tk_resort_property p ON p.id = u.property_id
                WHERE n.unit_id = ANY(%s) AND n.date >= p.business_date LIMIT 1""", units.ids))
        row = self.env.cr.fetchone()
        return row and row[0]
