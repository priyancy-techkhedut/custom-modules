# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import date, datetime, timedelta

from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install', 'tk_resort')
class TestHkRounds(TransactionCase):
    """Three housekeepers, two wings of six rooms, a pool villa: who cleans what this morning."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Rounds Reef', 'code': 'RRF'})
        cls.day = date(2026, 10, 12)
        cls.prop.business_date = cls.day
        Zone = cls.env['tk.resort.zone']
        cls.north = Zone.create({'name': 'North Wing', 'property_id': cls.prop.id, 'sequence': 1})
        cls.south = Zone.create({'name': 'South Wing', 'property_id': cls.prop.id, 'sequence': 2})
        cls.pool = Zone.create({'name': 'Pool', 'property_id': cls.prop.id, 'sequence': 3})
        Type = cls.env['tk.resort.unit.type']
        cls.room = Type.create({'name': 'Reef Room', 'code': 'RRM', 'property_id': cls.prop.id})
        cls.villa = Type.create({'name': 'Reef Villa', 'code': 'RVL', 'property_id': cls.prop.id})
        Unit = cls.env['tk.resort.unit']
        cls.north_units = Unit.create([{'name': f'N-{i}', 'unit_type_id': cls.room.id, 'zone_id': cls.north.id,
                                        'sequence': i} for i in range(6)])
        cls.south_units = Unit.create([{'name': f'S-{i}', 'unit_type_id': cls.room.id, 'zone_id': cls.south.id,
                                        'sequence': i} for i in range(6)])
        cls.villa_unit = Unit.create({'name': 'PV-1', 'unit_type_id': cls.villa.id, 'zone_id': cls.pool.id})
        cls.maids = [new_test_user(cls.env, login=f'rounds_{name}', name=name.title(),
                                   groups='tk_resort.group_tk_resort_housekeeping') for name in ('ana', 'ben', 'chloe')]
        cls.supervisor = new_test_user(cls.env, login='rounds_sup', groups='tk_resort.group_tk_resort_hk_supervisor')
        cls.Task = cls.env['tk.resort.hk.task']
        cls.team = cls.env['res.users'].browse([user.id for user in cls.maids])

    def task(self, unit, kind='departure', priority='0', day=None):
        return self.Task.create({'unit_id': unit.id, 'date': day or self.day, 'kind': kind, 'priority': priority})

    def done_before(self, unit, minutes, kind='departure', days_ago=3):
        task = self.task(unit, kind=kind, day=self.day - timedelta(days=days_ago))
        start = datetime.now() - timedelta(days=days_ago)
        task.write({'state': 'done', 'started_at': start, 'finished_at': start + timedelta(minutes=minutes)})
        return task

    def test_learnt_minutes(self):
        for days_ago, minutes in ((2, 50), (3, 62), (4, 60), (5, 75)):
            self.done_before(self.villa_unit, minutes, days_ago=days_ago)
        minutes = self.Task._tk_learnt_minutes(self.prop)
        villa = self.task(self.villa_unit)
        self.assertEqual(minutes(villa), 61, "the median of the villa's departures")
        self.assertEqual(minutes(self.task(self.north_units[0])), 61, "too few rooms done: the median of departures")
        self.assertEqual(minutes(self.task(self.north_units[1], kind='stayover')), 20, "nothing learnt: the default")
        self.done_before(self.villa_unit, 900, days_ago=1)
        self.assertEqual(self.Task._tk_learnt_minutes(self.prop)(villa), 61, "a forgotten timer")

    def test_balanced_rounds_zones_together_arrivals_first(self):
        tasks = self.Task.browse()
        for unit in self.north_units | self.south_units:
            arriving = unit in (self.north_units[0] | self.north_units[1] | self.south_units[0])
            tasks |= self.task(unit, priority='1' if arriving else '0')
        plan = self.Task._tk_plan_rounds(self.prop, self.day, self.team)
        self.assertTrue(all(tasks.mapped('user_id')))
        loads = [row['minutes'] for row in plan]
        self.assertEqual(sum(loads), 12 * 35)
        self.assertLessEqual(max(loads) - min(loads), 35, "within one room of each other")
        self.assertEqual([row['arrivals'] for row in plan], [1, 1, 1], "each starts with an arrival")
        for row in plan:
            self.assertLessEqual(len(row['zones'].split(', ')), 2, "a round stays in one or two wings")
        self.assertEqual(set(tasks.mapped('planned_minutes')), {35})
        first = self.Task.search([('user_id', '=', self.maids[0].id), ('date', '=', self.day)], limit=1)
        self.assertEqual(first.priority, '1', "the arrival comes first in the round")

    def test_what_is_given_stays_given(self):
        given = self.task(self.villa_unit, kind='deep')
        given.user_id = self.maids[2]
        for unit in self.north_units:
            self.task(unit)
        plan = self.Task._tk_plan_rounds(self.prop, self.day, self.team)
        self.assertEqual(given.user_id, self.maids[2])
        loads = {row['user']: row['minutes'] for row in plan}
        self.assertEqual(loads[self.maids[2]], 120, "the deep clean fills the morning: nothing more")
        self.assertEqual(loads[self.maids[0]] + loads[self.maids[1]], 6 * 35)
        again = self.Task._tk_plan_rounds(self.prop, self.day, self.team, replan=True)
        self.assertEqual(sum(row['tasks'] for row in again), 7, "not started: shared again with the rest")
        self.assertLessEqual(max(r['minutes'] for r in again) - min(r['minutes'] for r in again), 35)
        preview = self.Task._tk_plan_rounds(self.prop, self.day, self.team, shift=60, apply=False)
        self.assertEqual([row['over'] for row in preview], [True, True, True])

    def test_the_wizard(self):
        for unit in self.south_units:
            self.task(unit)
        wizard = self.env['tk.resort.hk.rounds.wizard'].with_user(self.supervisor).create({'property_id': self.prop.id})
        self.assertTrue(self.team <= wizard.user_ids, "the housekeepers of the property")
        self.assertNotIn(self.supervisor, wizard.user_ids, "supervisors are added by hand")
        wizard.user_ids = self.team
        self.assertIn('Ana', wizard.preview)
        self.assertIn('South Wing', wizard.preview)
        self.assertFalse(self.Task.search([('property_id', '=', self.prop.id), ('user_id', '!=', False)]),
                         "the preview gives nothing")
        action = wizard.action_plan()
        self.assertEqual(action['params']['next']['context']['group_by'], ['user_id'])
        self.assertEqual(len(self.Task.search([('property_id', '=', self.prop.id), ('user_id', 'in', self.team.ids)])), 6)

    def test_the_boards_strip(self):
        """Above the board: how the day goes and who does what, for the tasks the board shows."""
        arrival = self.task(self.north_units[0], priority='1')
        arrival.write({'user_id': self.maids[0].id, 'planned_minutes': 50})
        self.task(self.north_units[1]).user_id = self.maids[0]  # not planned yet: the kind's default, 35
        self.task(self.north_units[2], kind='stayover')  # nobody's yet: 20
        self.task(self.north_units[3]).write({'user_id': self.maids[1].id, 'state': 'done'})
        self.task(self.north_units[4]).state = 'skipped'
        self.task(self.south_units[0], day=self.day - timedelta(days=1))  # another day, not on the board
        summary = self.Task.tk_board_summary([('property_id', '=', self.prop.id), ('date', '=', self.day)])
        self.assertEqual(summary['counts'], {'todo': 3, 'in_progress': 0, 'done': 1, 'inspected': 0, 'skipped': 1})
        self.assertEqual((summary['total'], summary['finished']), (4, 1), "a skipped task is no work")
        self.assertEqual(summary['minutes_left'], 50 + 35 + 20)
        self.assertEqual(summary['first'], 1, "the arrival")
        people = {row['name']: row for row in summary['people']}
        self.assertEqual((people['Ana']['open'], people['Ana']['minutes'], people['Ana']['over']), (2, 85, False))
        self.assertEqual((people['Ben']['open'], people['Ben']['finished']), (0, 1))
        self.assertEqual((summary['people'][-1]['id'], summary['people'][-1]['minutes']), (False, 20),
                         "the tasks nobody has yet come last")
        self.assertTrue(self.Task.tk_board_summary([('id', '=', arrival.id)], shift=30)['people'][0]['over'])
        mine = [('user_id', '=', self.maids[0].id)]
        self.assertFalse(self.Task.with_user(self.maids[0]).tk_board_summary(mine)['can_plan'])
        self.assertTrue(self.Task.with_user(self.supervisor).tk_board_summary(mine)['can_plan'])
