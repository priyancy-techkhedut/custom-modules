# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Rooms & upkeep: the units by housekeeping state right now, the cleaning time against the
standard, the housekeepers' week (inspections failed), the units out of order and the repairs by age; and what
needs attention: rooms of today's arrivals not ready, cleaning running over its planned time, units out of order,
repairs open too long.

Seen by housekeeping supervisors, maintenance and the front desk. Repairs (maintenance requests) are shown to
those who see every repair (Odoo's equipment managers: the resort's maintenance team and its managers); the others
see the units out of order only."""
from collections import defaultdict
from datetime import timedelta

from odoo import api, models

from odoo.addons.tk_resort.models.housekeeping.tk_resort_hk_rounds import DEFAULT_MINUTES

WEEK = 7
SPARK = 14
TIMED = (3, 300)          # minutes: a task timed on the app (started, then finished), as the rounds learn them
CLEAN_KINDS = ('departure', 'stayover', 'arrival', 'deep')
FINISHED = ('done', 'inspected')
DUE_SOON = 180            # minutes before the guest is due: a dirty room not started yet is act now
REPAIR_LATE = 7           # days: a repair open longer is late
AHEAD = 30                # nights ahead counted in what a unit out of order costs
BUSY = 90                 # forecast %: a unit out of order on nights this full turns guests away
REPAIR_BUCKETS = ((0, 1), (2, 3), (4, 7), (8, None))
# the views a click opens: units, housekeeping tasks, units out of order, repairs
UNITS = 'tk_resort.tk_resort_unit_status_action'
TASKS = 'tk_resort.tk_resort_hk_task_action'
BLOCKS = 'tk_resort.tk_resort_unit_block_action'
REPAIRS = 'tk_resort.tk_resort_maintenance_action'


class TkResortControlRoomRooms(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    # ------------------------------------------------------------------ the branch

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'rooms', 'sequence': 30, 'icon': 'bed', 'label': self.env._("Rooms & upkeep"),
            'sub': self.env._("Housekeeping, inspections, out of order, repairs"),
            'groups': 'tk_resort.group_tk_resort_hk_supervisor,tk_resort.group_tk_resort_maintenance,'
                      'tk_resort.group_tk_resort_front_desk',
        }]

    @api.model
    def _tk_cr_actions_rooms(self):
        _ = self.env._
        return [
            {'label': _("Housekeeping board"), 'icon': 'broom', 'primary': True,
             'xmlid': 'tk_resort.tk_resort_hk_board_server_action'},
            {'label': _("Unit status"), 'icon': 'bed', 'xmlid': 'tk_resort.tk_resort_unit_status_action'},
            {'label': _("Plan the rounds"), 'icon': 'broom', 'xmlid': 'tk_resort.tk_resort_hk_rounds_wizard_action'},
            {'label': _("Repairs"), 'icon': 'wrench', 'xmlid': 'tk_resort.tk_resort_maintenance_action'},
        ]

    @api.model
    def _tk_cr_book_rooms(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('unit_status', _("Units by status"),
                  _("units by housekeeping state now: out of order first, then being cleaned, then inspected, clean, "
                    "dirty; ready to sell: inspected, or clean where the property does not inspect"),
                  _("The property's units and their housekeeping status, a villa's keys left out · today's "
                    "housekeeping tasks under way · the units out of order tonight"),
                  'ooo', _("Ready to sell: the units counted; a part of the ring: the units in that state")),
            entry('clean_time', _("Cleaning time against the standard"),
                  _("mean minutes per task finished today, by kind, against the standard: the task's planned "
                    "minutes (learnt from the tasks done, set when the rounds are planned), else the kind's usual "
                    "time; departure clean: minutes / standard − 1"),
                  _("Today's housekeeping tasks: their kind, the minutes from start to finish on the staff app (3 "
                    "to 300), their planned minutes"),
                  'clean_over', _("Today's tasks of the kind clicked, those timed; the tile: the departure cleans")),
            entry('insp_fail', _("Inspections failed"),
                  _("inspections failed / inspections over the last 7 days, all housekeepers and each one; an "
                    "inspection fails when a supervisor sends the unit back to be cleaned again"),
                  _("Housekeeping tasks of the last 7 days: their inspections failed and passed, who did them · "
                    "whether the property inspects cleaned units"),
                  'insp_fail', _("The tasks with a failed inspection; a housekeeper: their tasks of the week")),
            entry('ooo', _("Out of order and repairs"),
                  _("units out of order tonight; what they cost: the nights ahead they are blocked (30 at most) × "
                    "the forecast ADR of their type; open repairs by age, and the mean days a repair took (90 "
                    "days)"),
                  _("The units out of order and their dates · the forecast's rate and occupancy by unit type · the "
                    "repairs of the units: when they were asked for and closed, done or not"),
                  'ooo', _("The units out of order; a part of the repairs bar: its repairs")),
            entry('queue', _("Rooms: needs attention"),
                  _("a row when a rule fires: a room of today's arrivals not ready (act now when dirty and not "
                    "started within 3 h of the guest, or the guest is due); cleaning over its planned time by 25% "
                    "or more; a unit out of order (act now on nights forecast 90% full or more); a repair open over "
                    "a week"),
                  _("Today's arrivals and their expected time (else the property's check-in time) · the unit's "
                    "housekeeping status · when the cleaning started and its planned minutes · the units out of "
                    "order · the repairs"),
                  None, _("The task, the unit or the repair")),
        ]

    # ------------------------------------------------------------------ words

    @api.model
    def _tk_cr_rooms_span(self, minutes):
        """"45 min", "3 h 40", "2 days": a duration with its number and unit held together."""
        _ = self.env._
        minutes = int(round(abs(minutes)))
        if minutes < 60:
            return _("%(minutes)s\u00a0min", minutes=minutes)
        if minutes < 48 * 60:
            hours, rest = divmod(minutes, 60)
            return _("%(hours)s\u00a0h\u00a0%(minutes)s", hours=hours, minutes=f"{rest:02d}") if rest else \
                _("%(hours)s\u00a0h", hours=hours)
        return _("%(days)s\u00a0days", days=minutes // 1440)

    @api.model
    def _tk_cr_rooms_count(self, count, one, many):
        """"1 unit" / "3 units" (`one` and `many` translated, `many` with %(count)s)."""
        return one if count == 1 else many % {'count': count}

    @api.model
    def _tk_cr_rooms_standard(self, kind, planned):
        return planned or DEFAULT_MINUTES.get(kind, 30)

    # ------------------------------------------------------------------ shared reads (one call: ctx.cache)

    @api.model
    def _tk_cr_rooms_blocks(self, prop, ctx):
        """The units out of order tonight (their blocks), a villa's keys left out, as the units for sale count."""
        if 'rooms.blocks' not in ctx.cache:
            ctx.cache['rooms.blocks'] = self.env['tk.resort.unit.block'].search([
                ('property_id', '=', prop.id), ('kind', '=', 'out_of_order'), ('state', '!=', 'cancelled'),
                ('unit_id.parent_id', '=', False), ('date_from', '<=', ctx.day), ('date_to', '>', ctx.day)],
                order='date_to desc, id')
        return ctx.cache['rooms.blocks']

    @api.model
    def _tk_cr_rooms_repairs_seen(self, ctx):
        """Repairs are shown to those who see every repair (Odoo shows the others only their own)."""
        return ctx.can_read('maintenance.request') and ctx.has_groups('maintenance.group_equipment_manager')

    @api.model
    def _tk_cr_rooms_cleaning(self, prop, ctx):
        """{kind: [tasks timed, minutes, standard minutes, their ids]} of the tasks finished today."""
        if 'rooms.cleaning' not in ctx.cache:
            by_kind = defaultdict(lambda: [0, 0, 0, []])
            for kind, planned, count, minutes, ids in self.env['tk.resort.hk.task']._read_group(
                    [('property_id', '=', prop.id), ('date', '=', ctx.day), ('state', 'in', FINISHED),
                     ('kind', 'in', CLEAN_KINDS), ('duration', '>=', TIMED[0]), ('duration', '<=', TIMED[1])],
                    ['kind', 'planned_minutes'], ['__count', 'duration:sum', 'id:array_agg']):
                by_kind[kind][0] += count
                by_kind[kind][1] += minutes
                by_kind[kind][2] += self._tk_cr_rooms_standard(kind, planned) * count
                by_kind[kind][3] += ids
            ctx.cache['rooms.cleaning'] = dict(by_kind)
        return ctx.cache['rooms.cleaning']

    @api.model
    def _tk_cr_rooms_open(self, ctx, records, name, xmlid):
        """What a click on a figure opens: exactly `records`; nothing (False) when there are none."""
        return ctx.records(records, name, xmlid=xmlid) if records else False

    @api.model
    def _tk_cr_rooms_departure_over(self, prop, ctx):
        """(% over the standard of today's departure cleans, mean minutes, mean standard), or None."""
        count, minutes, standard = self._tk_cr_rooms_cleaning(prop, ctx).get('departure', (0, 0, 0))[:3]
        if not count or not standard:
            return None
        return 100.0 * (minutes / standard - 1), minutes / count, standard / count

    @api.model
    def _tk_cr_rooms_inspections(self, prop, ctx):
        """The last 14 days of inspections, or None when the property does not inspect: {'days': {date: [failed,
        inspections]}, 'people': {user: {'today', 'fails', 'inspections'}}, 'fails', 'inspections'} (people and
        the totals over the last 7 days)."""
        if 'rooms.inspections' not in ctx.cache:
            result = None
            if prop.tk_hk_inspection:
                days = defaultdict(lambda: [0, 0])
                people = defaultdict(lambda: {'today': 0, 'fails': 0, 'inspections': 0, 'week': 0})
                week_start = ctx.day - timedelta(days=WEEK - 1)
                fails = inspections = 0
                for day, user, state, count, failed in self.env['tk.resort.hk.task']._read_group(
                        [('property_id', '=', prop.id), ('date', '>', ctx.day - timedelta(days=SPARK)),
                         ('date', '<=', ctx.day), ('kind', 'in', CLEAN_KINDS), ('state', '!=', 'skipped')],
                        ['date:day', 'user_id', 'state'], ['__count', 'inspection_fails:sum']):
                    passed = count if state == 'inspected' else 0
                    days[day][0] += failed
                    days[day][1] += failed + passed
                    if day < week_start:
                        continue
                    fails += failed
                    inspections += failed + passed
                    if user:
                        person = people[user]
                        person['fails'] += failed
                        person['inspections'] += failed + passed
                        person['week'] += count
                        if day == ctx.day:
                            person['today'] += count
                result = {'days': dict(days), 'people': dict(people), 'fails': fails, 'inspections': inspections}
            ctx.cache['rooms.inspections'] = result
        return ctx.cache['rooms.inspections']

    @api.model
    def _tk_cr_rooms_fail_share(self, prop, ctx):
        inspections = self._tk_cr_rooms_inspections(prop, ctx)
        if not inspections or not inspections['inspections']:
            return None
        return 100.0 * inspections['fails'] / inspections['inspections']

    @api.model
    def _tk_cr_rooms_ooo_costs(self, prop, ctx):
        """{block id: (nights ahead, value at the forecast ADR or None, mean forecast occupancy or None, mean
        forecast ADR or None)}."""
        if 'rooms.ooo_costs' not in ctx.cache:
            blocks = self._tk_cr_rooms_blocks(prop, ctx)
            costs = {}
            if blocks:
                end = ctx.day + timedelta(days=AHEAD)
                forecast = {(row.unit_type_id.id, row.date): row for row in self.env['tk.resort.forecast'].search_fetch(
                    [('property_id', '=', prop.id), ('unit_type_id', 'in', blocks.unit_type_id.ids),
                     ('date', '>=', ctx.day), ('date', '<', min(max(blocks.mapped('date_to')), end))],
                    ['unit_type_id', 'date', 'adr', 'occupancy'])}
                for block in blocks:
                    nights = ctx.dates(ctx.day, (min(block.date_to, end) - ctx.day).days)
                    known = [forecast[(block.unit_type_id.id, night)] for night in nights
                             if (block.unit_type_id.id, night) in forecast]
                    value = sum(row.adr for row in known) if known else None
                    occupancy = sum(row.occupancy for row in known) / len(known) if known else None
                    costs[block.id] = ((block.date_to - ctx.day).days, value, occupancy,
                                       value / len(known) if known else None)
            ctx.cache['rooms.ooo_costs'] = costs
        return ctx.cache['rooms.ooo_costs']

    @api.model
    def _tk_cr_rooms_block_repairs(self, prop, ctx):
        """{block id: its repair}, for those who see every repair."""
        if 'rooms.block_repairs' not in ctx.cache:
            blocks = self._tk_cr_rooms_blocks(prop, ctx)
            repairs = {}
            if blocks and self._tk_cr_rooms_repairs_seen(ctx):
                repairs = {repair.tk_block_id.id: repair for repair in self.env['maintenance.request'].search(
                    [('tk_block_id', 'in', blocks.ids)])}
            ctx.cache['rooms.block_repairs'] = repairs
        return ctx.cache['rooms.block_repairs']

    @api.model
    def _tk_cr_rooms_arrivals(self, prop, ctx):
        """Today's arrivals not in yet whose unit is not ready: [{'line', 'stay', 'unit', 'task', 'hour', 'left'
        (minutes until the guest is due, None when the business date is not the calendar's), 'sev', 'state'}],
        and how many arrivals have a unit."""
        if 'rooms.arrivals' not in ctx.cache:
            _ = self.env._
            lines = self.env['tk.resort.reservation.line'].search(
                [('property_id', '=', prop.id), ('date_from', '=', ctx.day), ('state', '=', 'confirmed'),
                 ('unit_id', '!=', False)])
            waiting = lines.filtered(lambda line: not line.unit_id.hk_ready)
            tasks = {}
            if waiting:
                for task in self.env['tk.resort.hk.task'].search(
                        [('unit_id', 'in', waiting.unit_id.ids), ('date', '=', ctx.day),
                         ('state', 'in', ('todo', 'in_progress')), ('kind', '!=', 'request')],
                        order='state, priority desc, id'):
                    tasks.setdefault(task.unit_id.id, task)
            same_day = ctx.local_now.date() == ctx.day
            rows = []
            for line in waiting:
                unit, stay = line.unit_id, line.reservation_id
                task = tasks.get(unit.id, self.env['tk.resort.hk.task'])
                hour = ctx.arrival_hour(stay)
                left = (ctx.utc(ctx.day, hour) - ctx.now).total_seconds() / 60 if same_day else None
                if unit.hk_state == 'clean':
                    state, started = _("Clean, not inspected yet"), True
                elif task.state == 'in_progress':
                    state, started = _("Being cleaned"), True
                else:
                    state, started = _("Dirty, cleaning not started"), False
                due = left is not None and left <= 0
                sev = 'bad' if due or (not started and (left is None or left <= DUE_SOON)) else 'warn'
                rows.append({'line': line, 'stay': stay, 'unit': unit, 'task': task, 'hour': hour, 'left': left,
                             'sev': sev, 'state': state})
            ctx.cache['rooms.arrivals'] = (rows, len(lines))
        return ctx.cache['rooms.arrivals']

    # ------------------------------------------------------------------ signals and rows

    @api.model
    def _tk_cr_signals_rooms(self, prop, ctx):
        _ = self.env._
        signals = []
        if prop.tk_hk_inspection:
            share = self._tk_cr_rooms_fail_share(prop, ctx)
            signals.append(ctx.signal('insp_fail', _("Inspections failed, 7 days"), share,
                                      ctx.pct(share) if share is not None else '—'))
        out = ctx.out_of_order
        signals.append(ctx.signal('ooo', _("Units out of order"), float(out) if ctx.units_total else None,
                                  self._tk_cr_rooms_count(out, _("1\u00a0unit"), _("%(count)s\u00a0units"))
                                  if ctx.units_total else '\u2014'))
        over = self._tk_cr_rooms_departure_over(prop, ctx)
        signals.append(ctx.signal('clean_over', _("Departure clean vs standard"),
                                  round(over[0], 1) if over else None,
                                  f"{ctx.signed(round(over[0]))}%" if over else '—'))
        return signals

    @api.model
    def _tk_cr_queue_rooms(self, prop, ctx):
        _ = self.env._
        rows = []
        # rooms of today's arrivals not ready
        for arrival in self._tk_cr_rooms_arrivals(prop, ctx)[0]:
            unit, stay, left = arrival['unit'], arrival['stay'], arrival['left']
            time = ctx.time_label(arrival['hour'])
            if left is None:
                clock = _("guest due %(time)s", time=time)
            elif left >= 0:
                clock = _("guest due %(time)s · in %(span)s", time=time, span=self._tk_cr_rooms_span(left))
            else:
                clock = _("guest due %(time)s · %(span)s ago", time=time, span=self._tk_cr_rooms_span(left))
            vip = stay.partner_id.tk_vip_level_id
            nights = _("1\u00a0night") if stay.nights == 1 else _("%(count)s\u00a0nights", count=stay.nights)
            keeper = arrival['task'].user_id.name
            rows.append(ctx.row(
                arrival['sev'], 'rooms', f"{unit.name} · {unit.unit_type_id.name}",
                sub=_("%(state)s · %(keeper)s", state=arrival['state'], keeper=keeper) if keeper else arrival['state'],
                clock=clock,
                impact=' · '.join(filter(None, [stay.partner_id.name, vip.name if vip else '', nights])),
                why=_("Arriving today, room not ready"),
                open=ctx.record(arrival['task'] or unit),
                sort=left if left is not None else arrival['hour'] * 60, ref=stay.name, topic='arrival_ready'))
        # cleaning running over its planned time
        over_limit = 1 + ctx.thresholds['clean_over']['bad'] / 100.0
        for task in self.env['tk.resort.hk.task'].search(
                [('property_id', '=', prop.id), ('date', '=', ctx.day), ('state', '=', 'in_progress'),
                 ('kind', 'in', CLEAN_KINDS), ('started_at', '!=', False)], limit=60):
            standard = self._tk_cr_rooms_standard(task.kind, task.planned_minutes)
            spent = (ctx.now - task.started_at).total_seconds() / 60
            if spent < standard * over_limit or spent > 24 * 60:
                continue
            kinds = dict(task._fields['kind']._description_selection(self.env))
            started = ctx.time_label(ctx.local(task.started_at).hour + ctx.local(task.started_at).minute / 60)
            rows.append(ctx.row(
                'bad' if task.priority != '0' else 'warn', 'rooms', f"{task.unit_id.name} · {kinds.get(task.kind)}",
                sub=_("%(keeper)s, started %(time)s", keeper=task.user_id.name, time=started) if task.user_id
                else _("Started %(time)s", time=started),
                clock=_("%(spent)s, planned %(standard)s", spent=self._tk_cr_rooms_span(spent),
                        standard=self._tk_cr_rooms_span(standard)),
                impact=_("%(over)s%% over", over=ctx.signed(round(100 * (spent / standard - 1)))),
                why=_("Guest arriving today, cleaning over its planned time") if task.priority != '0'
                else _("Cleaning over its planned time"),
                open=ctx.record(task), sort=-spent / standard, ref=task.name))
        # units out of order
        costs = self._tk_cr_rooms_ooo_costs(prop, ctx)
        repairs = self._tk_cr_rooms_block_repairs(prop, ctx)
        for block in self._tk_cr_rooms_blocks(prop, ctx):
            nights, value, occupancy, adr = costs.get(block.id, (0, None, None, None))
            busy = occupancy is not None and occupancy >= BUSY
            if value is not None:
                why = _("Forecast %(occupancy)s on those nights × ADR %(adr)s", occupancy=ctx.pct(occupancy),
                        adr=ctx.money(adr))
            else:
                why = _("Out of order; no forecast for those nights yet")
            rows.append(ctx.row(
                'bad' if busy else 'warn', 'rooms', _("%(unit)s out of order", unit=block.unit_id.name),
                sub=_("%(reason)s, back %(date)s", reason=block.reason, date=ctx.date_label(block.date_to)),
                clock=_("1\u00a0night") if nights == 1 else _("%(count)s\u00a0nights", count=nights),
                impact=_("%(value)s at risk", value=ctx.money(value)) if value else '',
                why=why, open=ctx.record(repairs.get(block.id) or block), sort=-(value or 0.0),
                ref=block.unit_id.name))
        # repairs open too long
        if self._tk_cr_rooms_repairs_seen(ctx):
            today = ctx.local_now.date()
            shown = {repair.id for repair in repairs.values()}
            for repair in self.env['maintenance.request'].search(
                    [('tk_property_id', '=', prop.id), ('stage_id.done', '=', False), ('archive', '=', False),
                     ('request_date', '<', today - timedelta(days=REPAIR_LATE))], order='request_date', limit=20):
                if repair.id in shown:
                    continue
                age = (today - repair.request_date).days
                rows.append(ctx.row(
                    'warn', 'rooms', _("Repair · %(unit)s", unit=repair.tk_unit_id.name), sub=repair.name,
                    clock=_("open %(span)s", span=self._tk_cr_rooms_span(age * 1440)),
                    impact=repair.user_id.name or _("unassigned"),
                    why=_("Repair open over a week"), open=ctx.record(repair), sort=-age, ref=repair.name))
        return rows[:30]

    # ------------------------------------------------------------------ the figures

    @api.model
    def _tk_cr_rooms(self, prop, ctx):
        units = self._tk_cr_rooms_units(prop, ctx)
        return {
            'tiles': self._tk_cr_rooms_tiles(prop, ctx, units),
            'units': units,
            'clean': self._tk_cr_rooms_clean_card(prop, ctx),
            'keepers': self._tk_cr_rooms_keepers(prop, ctx),
            'ooo': self._tk_cr_rooms_ooo_card(prop, ctx),
        }

    @api.model
    def _tk_cr_rooms_units(self, prop, ctx):
        """The units now: out of order, being cleaned, then by housekeeping state; ready to sell. Each part of the
        ring opens its units; ready to sell opens the units counted."""
        _ = self.env._
        Unit = self.env['tk.resort.unit']
        out = self._tk_cr_rooms_blocks(prop, ctx).unit_id
        cleaning = self.env['tk.resort.hk.task'].search(
            [('property_id', '=', prop.id), ('date', '=', ctx.day), ('state', '=', 'in_progress'),
             ('unit_id.parent_id', '=', False)]).unit_id - out
        by_state = {state: Unit.browse(ids) for state, ids in Unit._read_group(
            [('property_id', '=', prop.id), ('parent_id', '=', False), ('id', 'not in', (out | cleaning).ids)],
            ['hk_state'], ['id:array_agg'])}
        inspected, clean, dirty = (by_state.get(state, Unit) for state in ('inspected', 'clean', 'dirty'))
        total = len(inspected) + len(clean) + len(dirty) + len(cleaning) + len(out)
        ready_units = inspected if prop.tk_hk_inspection else inspected | clean
        ready = len(ready_units)
        segments = [
            {'key': 'inspected', 'label': _("Inspected"), 'units': inspected, 'color': 'violet',
             'name': _("Units inspected")},
            {'key': 'clean', 'label': _("Clean"), 'units': clean, 'color': 'peri', 'name': _("Units clean")},
            {'key': 'progress', 'label': _("Being cleaned"), 'units': cleaning, 'color': 'amber',
             'name': _("Units being cleaned")},
            {'key': 'dirty', 'label': _("Dirty"), 'units': dirty, 'color': 'coralSoft', 'name': _("Units dirty")},
            {'key': 'ooo', 'label': _("Out of order"), 'units': out, 'color': 'coral',
             'name': _("Units out of order")},
        ]
        if not total:
            return {'empty': _("No unit yet: the units of the property show here by their housekeeping state."),
                    'segments': [], 'total': 0, 'ready': 0, 'ready_open': False}
        dirty, ready_open = len(dirty), self._tk_cr_rooms_open(ctx, ready_units, _("Units ready to sell"), UNITS)
        segments = [{'key': segment['key'], 'label': segment['label'], 'value': len(segment['units']),
                     'color': segment['color'], 'text': f"{segment['label']} {len(segment['units'])}",
                     'open': self._tk_cr_rooms_open(ctx, segment['units'], segment['name'], UNITS)}
                    for segment in segments]
        waiting, arrivals = self._tk_cr_rooms_arrivals(prop, ctx)
        if waiting:
            state = 'bad' if any(row['sev'] == 'bad' for row in waiting) else 'warn'
            if len(waiting) == arrivals:
                text = _("**%(ready)s of %(total)s** units are ready to sell; none of the %(waiting)s rooms of "
                         "today's arrivals is ready yet.", ready=ready, total=total, waiting=len(waiting)) \
                    if arrivals > 1 else _("**%(ready)s of %(total)s** units are ready to sell; the room of "
                                           "today's arrival is not ready yet.", ready=ready, total=total)
            else:
                text = _("**%(ready)s of %(total)s** units are ready to sell; %(waiting)s of the %(arrivals)s rooms "
                         "of today's arrivals are not ready yet.", ready=ready, total=total, waiting=len(waiting),
                         arrivals=arrivals)
        elif arrivals:
            state = 'good'
            text = _("**%(ready)s of %(total)s** units are ready to sell, and every room of today's arrivals is "
                     "ready.", ready=ready, total=total)
        else:
            state = 'note'
            text = _("**%(ready)s of %(total)s** units are ready to sell; no arrival is still due today.",
                     ready=ready, total=total)
        return {
            'empty': False, 'total': total, 'ready': ready,
            'ready_text': f"{ready}/{total}", 'ready_open': ready_open, 'segments': segments,
            'dirty': dirty, 'progress': len(cleaning), 'waiting': len(waiting), 'arrivals': arrivals,
            'insight': ctx.insight(state, text),
        }

    @api.model
    def _tk_cr_rooms_tiles(self, prop, ctx, units):
        _ = self.env._
        tiles = []
        # ready to sell now
        waiting = units.get('waiting', 0)
        if not units['total']:
            chip = False
        elif waiting:
            arrivals = self._tk_cr_rooms_arrivals(prop, ctx)[0]
            chip = ctx.chip('bad' if any(row['sev'] == 'bad' for row in arrivals) else 'warn',
                            _("%(count)s waiting", count=waiting))
        else:
            chip = ctx.chip('good', _("on track"))
        tiles.append({
            'key': 'ready', 'label': _("Ready to sell"), 'book': 'unit_status',
            'value': units.get('ready_text', '—'), 'chip': chip, 'state': chip['state'] if chip else 'good',
            'series': [], 'open': units.get('ready_open', False), 'number': units.get('ready', 0),
            'sub': _("%(dirty)s dirty · %(progress)s being cleaned", dirty=units.get('dirty', 0),
                     progress=units.get('progress', 0)) if units['total'] else units['empty'],
        })
        # departure clean against the standard: the departure cleans timed today
        over = self._tk_cr_rooms_departure_over(prop, ctx)
        days = self._tk_cr_rooms_departure_days(prop, ctx)
        tile = {'key': 'departure', 'label': _("Departure clean"), 'book': 'clean_time', 'open': False,
                'series': [round(days[day][1] / days[day][0], 1) if day in days else None
                           for day in ctx.dates(ctx.day - timedelta(days=SPARK - 1), SPARK)]}
        if over:
            state = ctx.state('clean_over', over[0])
            timed = self.env['tk.resort.hk.task'].browse(self._tk_cr_rooms_cleaning(prop, ctx)['departure'][3])
            tile.update(value=self._tk_cr_rooms_span(over[1]), state=state,
                        sub=_("mean per departure room today · standard %(standard)s",
                              standard=self._tk_cr_rooms_span(over[2])),
                        chip=ctx.chip(state, f"{ctx.signed(round(over[0]))}%"),
                        open=self._tk_cr_rooms_open(ctx, timed, _("Departure cleans timed today"), TASKS))
        else:
            tile.update(value='—', state='good', chip=False,
                        sub=_("No departure timed today yet: started and finished on the staff app."))
        tiles.append(tile)
        # inspections failed: the tasks with a failed inspection
        inspections = self._tk_cr_rooms_inspections(prop, ctx)
        tile = {'key': 'insp_fail', 'label': _("Inspections failed"), 'book': 'insp_fail', 'series': [],
                'open': False}
        if inspections is None:
            tile.update(value='—', state='good', chip=False,
                        sub=_("This property does not inspect cleaned units (property settings)."))
        elif not inspections['inspections']:
            tile.update(value='—', state='good', chip=False, sub=_("No inspection in the last 7 days yet."))
        else:
            share = 100.0 * inspections['fails'] / inspections['inspections']
            state = ctx.state('insp_fail', share)
            failed_tasks = self._tk_cr_rooms_week_tasks(prop, ctx)['failed']
            tile.update(value=ctx.pct(share), state=state,
                        chip=ctx.chip(state, _("%(failed)s of %(count)s", failed=inspections['fails'],
                                               count=inspections['inspections'])),
                        sub=_("last 7 days, all housekeepers"),
                        series=[round(100.0 * failed / count, 1) if count else None for failed, count in (
                            inspections['days'].get(day, (0, 0))
                            for day in ctx.dates(ctx.day - timedelta(days=SPARK - 1), SPARK))],
                        open=self._tk_cr_rooms_open(ctx, failed_tasks, _("Tasks with a failed inspection, 7 days"),
                                                    TASKS))
        tiles.append(tile)
        # out of order: the units' blocks
        if not ctx.units_total:
            tiles.append({'key': 'ooo', 'label': _("Out of order"), 'book': 'ooo', 'state': 'good', 'value': '—',
                          'chip': False, 'series': [], 'sub': _("No unit yet."), 'open': False})
            return tiles
        blocks = self._tk_cr_rooms_blocks(prop, ctx)
        out = len(blocks)
        state = ctx.state('ooo', out)
        costs = self._tk_cr_rooms_ooo_costs(prop, ctx)
        at_risk = sum(cost[1] for cost in costs.values() if cost[1])
        capacity = ctx.capacity(ctx.dates(ctx.day - timedelta(days=SPARK - 1), SPARK))
        tiles.append({
            'key': 'ooo', 'label': _("Out of order"), 'book': 'ooo', 'state': state, 'number': out,
            'open': self._tk_cr_rooms_open(ctx, blocks, _("Units out of order tonight"), BLOCKS),
            'value': self._tk_cr_rooms_count(out, _("1\u00a0unit"), _("%(count)s\u00a0units")),
            'chip': ctx.chip(state, _("%(value)s at risk", value=ctx.money(at_risk))) if at_risk
            else ctx.chip(state, _("all for sale")) if not out else False,
            'series': [ctx.units_total - capacity[day] for day in sorted(capacity)],
            'sub': _("%(unit)s, %(reason)s", unit=blocks[0].unit_id.name, reason=blocks[0].reason) if blocks
            else _("Every unit is for sale tonight."),
        })
        return tiles

    @api.model
    def _tk_cr_rooms_week_tasks(self, prop, ctx):
        """The cleaning tasks of the last 7 days (skipped left out), in one grouped read: {'failed': those with a
        failed inspection, 'by_user': {user: their tasks}}. What the inspections tile and a housekeeper's row
        open."""
        if 'rooms.week_tasks' not in ctx.cache:
            Task = self.env['tk.resort.hk.task']
            failed, by_user = Task, defaultdict(lambda: Task)
            for user, fails, ids in Task._read_group(
                    [('property_id', '=', prop.id), ('date', '>', ctx.day - timedelta(days=WEEK)),
                     ('date', '<=', ctx.day), ('kind', 'in', CLEAN_KINDS), ('state', '!=', 'skipped')],
                    ['user_id', 'inspection_fails'], ['id:array_agg']):
                tasks = Task.browse(ids)
                if fails:
                    failed |= tasks
                if user:
                    by_user[user] |= tasks
            ctx.cache['rooms.week_tasks'] = {'failed': failed, 'by_user': dict(by_user)}
        return ctx.cache['rooms.week_tasks']

    @api.model
    def _tk_cr_rooms_departure_days(self, prop, ctx):
        """{date: (departures timed, minutes, standard)} over the last 14 days."""
        days = {}
        for day, planned, count, minutes in self.env['tk.resort.hk.task']._read_group(
                [('property_id', '=', prop.id), ('date', '>', ctx.day - timedelta(days=SPARK)), ('date', '<=', ctx.day),
                 ('kind', '=', 'departure'), ('state', 'in', FINISHED), ('duration', '>=', TIMED[0]),
                 ('duration', '<=', TIMED[1])], ['date:day', 'planned_minutes'], ['__count', 'duration:sum']):
            before = days.get(day, (0, 0, 0))
            days[day] = (before[0] + count, before[1] + minutes,
                         before[2] + self._tk_cr_rooms_standard('departure', planned) * count)
        return days

    @api.model
    def _tk_cr_rooms_clean_card(self, prop, ctx):
        _ = self.env._
        cleaning = self._tk_cr_rooms_cleaning(prop, ctx)
        kinds = dict(self.env['tk.resort.hk.task']._fields['kind']._description_selection(self.env))
        rows = [(kind, *cleaning[kind]) for kind in CLEAN_KINDS if kind in cleaning]
        if not rows:
            return {'empty': _("No cleaning timed today yet: the minutes show as housekeepers start and finish "
                               "their rooms on the staff app.")}
        bars = []
        Task = self.env['tk.resort.hk.task']
        for kind, count, minutes, standard, ids in rows:
            over = 100.0 * (minutes / standard - 1)
            bars.append({'kind': kind, 'label': kinds.get(kind), 'today': round(minutes / count, 1),
                         'standard': round(standard / count, 1), 'over': over,
                         'state': ctx.state('clean_over', over), 'count': count,
                         'open': self._tk_cr_rooms_open(ctx, Task.browse(ids), _(
                             "%(kind)s timed today", kind=kinds.get(kind)), TASKS)})
        worst = max(bars, key=lambda bar: bar['over'])
        return {
            'empty': False, 'bars': bars,
            'insight': ctx.insight(worst['state'], _(
                "**%(kind)s** takes %(minutes)s against a standard of %(standard)s: %(over)s%%.",
                kind=worst['label'], minutes=self._tk_cr_rooms_span(worst['today']),
                standard=self._tk_cr_rooms_span(worst['standard']), over=ctx.signed(round(worst['over'])))),
        }

    @api.model
    def _tk_cr_rooms_keepers(self, prop, ctx):
        """Each housekeeper of the week: rooms today, minutes a room, inspections failed (where the property
        inspects), else the rooms of the week."""
        _ = self.env._
        Task = self.env['tk.resort.hk.task']
        week = [('property_id', '=', prop.id), ('date', '>', ctx.day - timedelta(days=WEEK)), ('date', '<=', ctx.day),
                ('kind', 'in', CLEAN_KINDS), ('user_id', '!=', False)]
        timed = {user: (count, minutes) for user, count, minutes in Task._read_group(
            week + [('state', 'in', FINISHED), ('duration', '>=', TIMED[0]), ('duration', '<=', TIMED[1])],
            ['user_id'], ['__count', 'duration:sum'])}
        inspections = self._tk_cr_rooms_inspections(prop, ctx)
        if inspections is not None:
            people = inspections['people']
        else:
            people = {}
            for user, day, count in Task._read_group(week + [('state', '!=', 'skipped')], ['user_id', 'date:day'],
                                                     ['__count']):
                person = people.setdefault(user, {'today': 0, 'fails': 0, 'inspections': 0, 'week': 0})
                person['week'] += count
                if day == ctx.day:
                    person['today'] += count
        if not people:
            return {'empty': _("No room was given to a housekeeper this week: their work shows here once the "
                               "rounds are planned.")}
        by_user = self._tk_cr_rooms_week_tasks(prop, ctx)['by_user']

        def tasks_of(user):
            """A housekeeper's row opens their tasks of the week."""
            name = _("%(name)s: tasks of the last 7 days", name=user.name)
            return self._tk_cr_rooms_open(ctx, by_user.get(user), name, TASKS)

        def minutes_of(user):
            count, minutes = timed.get(user, (0, 0))
            return minutes / count if count else None

        def meta(user, person):
            rooms = _("1\u00a0room today") if person['today'] == 1 else \
                _("%(count)s\u00a0rooms today", count=person['today'])
            mean = minutes_of(user)
            return f"{rooms} · {self._tk_cr_rooms_span(mean)}" if mean is not None else rooms
        rows = []
        inspected = [(user, person) for user, person in people.items() if person['inspections']]
        if inspected:
            limit = ctx.thresholds['insp_fail']['warn']
            # the scale: 25% (the preview's), or the worst share when higher, so the worst bar ends the row
            scale = max(25.0, limit * 2,
                        *(100.0 * person['fails'] / person['inspections'] for _user, person in inspected))
            for user, person in sorted(people.items(), key=lambda item: (
                    -(item[1]['fails'] / item[1]['inspections'] if item[1]['inspections'] else -1), item[0].name)):
                share = 100.0 * person['fails'] / person['inspections'] if person['inspections'] else None
                state = ctx.state('insp_fail', share) if share is not None else 'good'
                rows.append({
                    'name': user.name, 'meta': meta(user, person), 'state': state,
                    'chip': ctx.chip(state, _("%(share)s failed", share=ctx.pct(share))) if share is not None
                    else ctx.chip('note', _("not inspected")),
                    'bar': 100.0 * (share or 0) / scale, 'tick': 100.0 * limit / scale,
                    'ariaLabel': _("%(name)s: %(share)s of inspections failed", name=user.name,
                                   share=ctx.pct(share)) if share is not None else user.name,
                    'open': tasks_of(user),
                })
            share = 100.0 * inspections['fails'] / inspections['inspections']
            worst = max(inspected, key=lambda item: (item[1]['fails'] / item[1]['inspections'], item[1]['fails']))
            worst_share = 100.0 * worst[1]['fails'] / worst[1]['inspections']
            state = ctx.state('insp_fail', worst_share)
            if state == 'good':
                text = _("**%(share)s** of this week's inspections failed; every housekeeper is under the %(limit)s%% "
                         "limit.", share=ctx.pct(share), limit=limit)
            else:
                text = _("**%(name)s** failed %(share)s of inspections this week: a refresher on the checklist "
                         "would help.", name=worst[0].name, share=ctx.pct(worst_share))
            return {'empty': False, 'mode': 'fails', 'rows': rows[:8], 'insight': ctx.insight(state, text),
                    'question': _("Rooms today, minutes a room, inspections failed (7 days)")}
        # no inspection: the rooms of the week, against the team's mean
        mean = sum(person['week'] for person in people.values()) / len(people)
        most = max(person['week'] for person in people.values()) or 1
        for user, person in sorted(people.items(), key=lambda item: (-item[1]['week'], item[0].name)):
            rows.append({
                'name': user.name, 'meta': meta(user, person), 'color': 'violet', 'chip': False,
                'bar': 100.0 * person['week'] / most, 'tick': 100.0 * mean / most,
                'ariaLabel': _("%(name)s: %(count)s rooms this week, the team's mean %(mean)s", name=user.name,
                               count=person['week'], mean=ctx.number(mean, 1)),
                'open': tasks_of(user),
            })
        top_user, top = min(people.items(), key=lambda item: (-item[1]['week'], item[0].name))
        top_minutes = minutes_of(top_user)
        if top_minutes is not None:
            text = _("**%(name)s** had the most rooms this week: %(count)s, at %(minutes)s a room; the team's mean "
                     "is %(mean)s rooms.", name=top_user.name, count=top['week'],
                     minutes=self._tk_cr_rooms_span(top_minutes), mean=ctx.number(mean, 1))
        else:
            text = _("**%(name)s** had the most rooms this week: %(count)s; the team's mean is %(mean)s rooms.",
                     name=top_user.name, count=top['week'], mean=ctx.number(mean, 1))
        if inspections is None:
            note = _("This property does not inspect cleaned units: inspections failed show here once it does.")
        elif not inspections['inspections']:
            note = _("No inspection this week yet: the share failed shows here after the first ones.")
        else:
            note = _("This week's inspections were of rooms given to nobody: the share failed per housekeeper "
                     "shows once rooms are given out.")
        return {'empty': False, 'mode': 'rooms', 'rows': rows[:8], 'insight': ctx.insight('note', text),
                'note': note, 'question': _("Rooms this week against the team's mean (the mark); rooms today, "
                                            "minutes a room")}

    @api.model
    def _tk_cr_rooms_ooo_card(self, prop, ctx):
        _ = self.env._
        blocks = self._tk_cr_rooms_blocks(prop, ctx)
        costs = self._tk_cr_rooms_ooo_costs(prop, ctx)
        repairs = self._tk_cr_rooms_block_repairs(prop, ctx)
        units = []
        for block in blocks:
            nights, value = costs.get(block.id, (0, None))[:2]
            units.append({
                'id': block.id, 'label': _("%(unit)s · %(reason)s", unit=block.unit_id.name, reason=block.reason),
                'sub': _("back %(date)s · %(nights)s", date=ctx.date_label(block.date_to),
                         nights=_("1\u00a0night") if nights == 1 else _("%(count)s\u00a0nights", count=nights)),
                'value': ctx.money(value) if value else '',
                'open': ctx.record(repairs.get(block.id) or block),
            })
        state = ctx.state('ooo', ctx.out_of_order)
        sentences = []
        priced = [(block, costs[block.id]) for block in blocks if costs.get(block.id, (0, None))[1]]
        if priced:
            block, (nights, value) = max(((block, cost[:2]) for block, cost in priced), key=lambda item: item[1][1])
            sentences.append(_("**%(unit)s** (%(reason)s) is out for %(nights)s, worth **%(value)s** at the forecast "
                               "rate.", unit=block.unit_id.name, reason=block.reason,
                               nights=_("1\u00a0night") if nights == 1 else _("%(count)s\u00a0nights", count=nights),
                               value=ctx.money(value)))
        elif blocks:
            sentences.append(_("**%(count)s** out of order tonight; their cost shows once the forecast covers those "
                               "nights.",
                               count=self._tk_cr_rooms_count(len(blocks), _("1 unit"), _("%(count)s units"))))
        else:
            sentences.append(_("Every unit is for sale tonight."))
        result = {'units': units, 'repairs': False, 'note': False}
        if self._tk_cr_rooms_repairs_seen(ctx):
            Repair = self.env['maintenance.request']
            today = ctx.local_now.date()
            ages = [0, 0, 0, 0]
            found = [Repair, Repair, Repair, Repair]
            for day, count, ids in Repair._read_group(
                    [('tk_property_id', '=', prop.id), ('stage_id.done', '=', False), ('archive', '=', False)],
                    ['request_date:day'], ['__count', 'id:array_agg']):
                age = (today - day).days if day else 0
                index = next(i for i, (low, high) in enumerate(REPAIR_BUCKETS) if high is None or age <= high)
                ages[index] += count
                found[index] |= Repair.browse(ids)
            names = [_("opened today or yesterday"), _("open 2–3 days"), _("open 4–7 days"), _("open over a week")]
            colors = ['lilac', 'amber', 'coralSoft', 'coral']
            done = Repair.search_fetch(
                [('tk_property_id', '=', prop.id), ('stage_id.done', '=', True), ('close_date', '!=', False),
                 ('close_date', '>=', today - timedelta(days=90))], ['request_date', 'close_date'], limit=500)
            took = [(repair.close_date - repair.request_date).days for repair in done if repair.request_date]
            if took:
                sentences.append(_("Repairs take %(days)s days on average.", days=ctx.number(sum(took) / len(took), 1)))
            if sum(ages):
                result['repairs'] = {
                    'parts': [{'label': _("Repairs %(age)s", age=names[i]), 'value': ages[i], 'color': colors[i],
                               'text': str(ages[i]),
                               'open': self._tk_cr_rooms_open(ctx, found[i], _("Repairs %(age)s", age=names[i]),
                                                              REPAIRS)} for i in range(4)],
                    'aria': ', '.join(f"{ages[i]} {names[i]}" for i in range(4)),
                }
            else:
                result['note'] = _("No repair is open on the units of this property.")
        else:
            result['note'] = _("Repairs by age show for the maintenance team.")
        result['insight'] = ctx.insight(state if blocks else 'good', ' '.join(sentences))
        return result
