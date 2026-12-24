# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime
from pathlib import Path

import pytz

from odoo.tests import TransactionCase, new_test_user
from odoo.tools import BinaryBytes

FIXTURES = Path(__file__).parent / 'fixtures'
TZ = 'Europe/Paris'


def fixture(name):
    return (FIXTURES / name).read_bytes()


class ExchangeCase(TransactionCase):
    """An importer (Gantt Master and Project administrator), a planner, and Ana Ruiz, a user of the
    company whose e-mail is in the MS Project file."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.importer = new_test_user(cls.env, login='tkx_importer', tz=TZ,
                                     groups='tk_gantt_neo.group_gantt_manager,project.group_project_manager')
        cls.planner = new_test_user(cls.env, login='tkx_planner', groups='tk_gantt_neo.group_gantt_planner')
        cls.ana = new_test_user(cls.env, login='tkx_ana', name='Ana Ruiz', email='ana.ruiz@example.com',
                                groups='project.group_project_user')

    def job(self, name, user=None, **values):
        """A new import of a fixture file, read and mapped (as the importer)."""
        Job = self.env['tk.gantt.exchange.job'].with_user(user or self.importer)
        job = Job.create(dict({'file': BinaryBytes(fixture(name)), 'filename': name, 'tz': TZ}, **values))
        job.action_analyse()
        return job

    @staticmethod
    def utc(text):
        """'2026-11-02 08:00' in Paris -> naive UTC datetime."""
        local = pytz.timezone(TZ).localize(datetime.strptime(text, '%Y-%m-%d %H:%M'))
        return local.astimezone(pytz.utc).replace(tzinfo=None)

    @staticmethod
    def local(value):
        """Naive UTC datetime -> '2026-11-02 08:00' in Paris."""
        return pytz.utc.localize(value).astimezone(pytz.timezone(TZ)).strftime('%Y-%m-%d %H:%M')
