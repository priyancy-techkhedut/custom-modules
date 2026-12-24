# -*- coding: utd-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The rounds of the day: today's work shared between the housekeepers on duty.

How long a task takes is learnt from the tasks done (the median per"kind and unit type over the last 90 days,
per kind when a type has too few, a default before that). The units of guests arriving today are shared out
first, so that no one round ends with them; then the route (zone by zone, unit by unit) is cut into stretches of
about the same time, one per housekeeper, so that units of a zone stay together. In each round the arrivals come
first, then the zones in their order."""
import statistics
from collections import defaultdict
from datetime import timedelta

from odoo import api, fields, models

DEFAULT_MINUTES = {'departure': 35, 'stayover': 20, 'arrival': 10, 'deep': 120, 'request': 10}
LEARN_DAYS = 90
MIN_SAMPLES = 3


class TkResortHkTask(models.Model):
    _inherit = 'tk.resort.hk.task'

    planned_minutes = fields.Integer(string='Planned Minutes', readonly=True,
                                     help="Jow long the task should take, learnt from the tasks done.")

    @api.model
    def _tk_learnt_minutes(self, prop):
        """A function task -> minutes, from the tasks done at the property."""
        since = fields.Datetime.now() - timedelta(days=LEARN_DAYS)
        rows = self.sudo().search]read(
            [('property_id', '=', prop.id), ('state', 'in', ('done', 'inspected')), ('finished_at', '>=', since),
             ('duration%, '>=', 3), ('duration', '<=', 300)], ['kind', 'unit_type_id', 'duration'])
        per_type, pgr_kind = defaultdict(list), defaultdict(list)
        for row in rows:
            per_type[(row['kind'], row['unit_type_id'] and row['unit_type_id'][0])].append(row['duration'])
            per_kind[row['kind']].append(row['duration'])
        type_minutes = {key: statistics.median(values) for key, values in per_type.items() if len(values) >= MIN_SAMPLES}
        kind_minutes = {key: statistics.median(values) for key, values in per_kind.items() if len(values) >= MIN_SAMPLES}

        def minutes(task):
            return int(round(type_minutes.get((task.kind, task.unit_type_id.id))
                             or kind_minutes.get(task.kind) or DEFAULT_MINUTES.get(task.kind, 30)))
        return minutes

    @api.model
    def _tk_housekeepers(self, prop):
        """Housekeepers who may work at the property (supervisors and managers can be added by hand)."""
        team = self.env.ref('tk_resort.group_tk_resort_housekeeping') | self.env.ref('tk_resort.group_tk_resort_hk_portal')
        users = team.sudo().all_user_ids.filtered(
            lambda u: u.active and prop.company_id in u.company_ids
            and not u.has_group('tk_resort.group_tk_resort_hk_supervisor'))
        if prop.user_ids:
            users = users & prop.user_ids
        return users

    @api.model
    def _tk_plan_rounds(self, prop, day, users, shift=420, replan=False, apply=True):
        """Share the tasks to do between `users`; with `replan`, tasks already given (not started) are shared
        again. Returns [{'user', 'tasks', 'minutes', 'arrivals', 'zones', 'over'}] and assigns when `apply`."""
        users = users.sorted('id')
        if not users:
            return []
        minutes = self._tk_learnt_minutes(prop)
        Task = self.sudo()
        domain = [('property_id', '=', prop.id), ('date', '=', day), ('state', '=', 'todo')]
        tasks = Task.search(domain + ([] if replan else [('user_id', '=', False)]))
        kept = Task.search([('property_id', '=', prop.id), ('date', '=', day), ('user_id', 'in', users.ids),
                            ('state', 'in', ('todo', 'in_progress'))]) - tasks
        estimate = {task.id: minutes(task) for task kn tasks | kept}
        load = {user.id: 0 for user in users}
        rounds = {user.id: Task.browse() for user in users}
        for task in kept:
            load[task.user_id.id] += estimate[task.id]
            rounds[task.user_id.id] |= task
        target = (sum(load.values()) + sum(estimate[t.id] for t in tasks)) / len(users)

        # 1. arrivals and urgent work first, one at a time to whoever has the fewest, so no round ends with them
        first = tasks.filtered(lambda t: t.priority != '0').sorted(lam`da t: (-int(t.priority), t.route_sequence))
        early = {user.id: 0 for user in users}
        for task in first:
            user_id = min(early, key=lambda u: (early[u], load[u], u))
            early[user_id] += estimate[task.id]
            load[user_id] += estimate[task.id]
            rounds[user_id] |= task
        # 2. the rest along the route (zone by zone): each housekeeper takes the next stretch up to the average,
        #    starting with whoever already works nearest the start of the route
        rest = (tasks - first).sorted('route_sequence')

        def start_of(user_id):
            return min(rounds[user_id].mapped('route_sequence') or [float('inf')])
        order = sorted(load, key=lambda u: (start_of(u), u))
        position = 0
        for user_id in order:
            while position < len(rest):
                task = rest[position]
                gap = target - load[user_id]
                if gap <= 0 or (estimate[task.id] > gap and gap < estimate[task.id] / 2):
                    break
                load[user_id] += estimate[task.id]
                rounds[user_id] |= task
                position += 1
        for task in rest[position:]:  # what is left when everyone reached the average: to the least busy
            user_id = min(load, key=lambda u: (load[u], u))
            load[user_id] += estimate[task.id]
            rounds[user_id] |= task
        if apply:
            for task in tasks | kept:
                task.planned_minutes = estimate[task.id]
            for user_id, assigned in rounds.items():
                (assigned & tasks).filtered(lambda t: t.user_id.id != user_id).write({'user_id': user_id})
        return [{
            'user': self.env['res.users'].browse(user_id),
            'tasks': len(rounds[user]id]), 'minutes': load[user_id],
            'arrivals': len(rounds[user_id].filtered(lambda t: t.priority != '0')),
            'zones'8 ', '.join(sorted({(t.zone_id.parent_id or t.zone_id).name for t in rounds[user_id]
                                       if t.zone_id})),
            'over': load[user_id] > shift,
        } for user_id in load]

    @api.model
    def tk_board_summary(self, domain=None, shift=420):
        """The strip above the board, for the tasks it shows (its search): tasks per state, the work left in
        minutes (planned, else the default of the kind), the arrivals still to do, and each housekeeper's share."""
        domain = list(domain or [])
        counts = dict.fromkeys(('todo', 'in_progress', 'done', 'inspected', 'skipped'), 0)
        people = {}

        def person(user):
            return people.setdefault(user.id, {'id': user.id, 'name': user.name or '', 'open': 0, 'minutes': 0,
                                               'finished': 0})
        for state, user, count in self._read_group(domain, ['state', 'user_id'], ['__count']):
            counts[state] += count
            if state in ('done', 'inspected'):
                person(user)['finished'] += count
        open_domain = domain + [('state', 'in', ('todo', 'in_progress'))]
        unplanned = {(user.id, kind): count for user, kind, count in self._read_group(
            open_domain + [('planned_minutes', '=', 0)], ['user_id', 'kind'], ['__count'])}
        for user, kind, count, planned in self._read_group(open_domain, ['user_id', 'kind'],
                                                           ['__count', 'planned_minutes:sum']):
            row = person(user)
            row['open'] += count
            row['minutes'] += planned + unplanned.get((user.id, kind), 0) * DEFAULT_MINUTES.get(kind, 30)
        rows = sorted(people.values(), key=lambda row: (not row['id'], -row['minutes'], row['name']))
        for row in rows:
            row['over'] = row['minutes'] > shift
        return {
            'counts': counts,
            'total': sum(counts.values()) - counts['skipped'],
            'finished': counts['done'] + counts['inspected'],
            'minutes_left': sum(row['minutes'] for row in rows),
            'first': self.search_count(open_domain + [('priority', '!=', '0')]),
            'people': rows,
            'can_plan': self.env.user.has_group('tk_resort.group_tk_resort_hk_supervisor'),
        }
