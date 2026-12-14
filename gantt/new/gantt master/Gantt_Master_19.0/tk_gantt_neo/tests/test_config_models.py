# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestConfigModels(GanttNeoCase):

    def test_shipped_themes(self):
        themes = self.env['tk.gantt.theme'].search([])
        self.assertGreaterEqual(len(themes), 9)
        self.assertEqual(len(themes.filtered('is_default')), 1)
        sky = self.env.ref('tk_gantt_neo.theme_sky')
        self.assertEqual(self.env['tk.gantt.theme']._tk_default_theme(), sky, "light blue and yellow by default")
        colours = sky._tk_css_variables()
        self.assertEqual((colours['--gantt-neo-bar'], colours['--gantt-neo-selection'],
                          colours['--gantt-neo-selection-text']), ('#4da3e3', '#f2b200', '#14324a'))
        light = self.env.ref('tk_gantt_neo.theme_light')
        variables = light._tk_css_variables()
        self.assertEqual(len(variables), 20)
        self.assertTrue(all(name.startswith('--gantt-neo-') for name in variables))
        self.assertEqual(variables['--gantt-neo-bar-critical'], '#e5484d')

    def test_default_theme_switch(self):
        dark = self.env.ref('tk_gantt_neo.theme_dark')
        dark.action_set_default()
        self.assertEqual(self.env['tk.gantt.theme']._tk_default_theme(), dark)
        self.assertFalse(self.env.ref('tk_gantt_neo.theme_sky').is_default)

    def test_token_blocks_css_injection(self):
        theme = self.env.ref('tk_gantt_neo.theme_light')
        Token = self.env['tk.gantt.theme.token']
        for bad_value in ('red; background: blue', '#fff}body{display:none', 'url(https://evil.test/x.png)',
                          'expression(alert(1))', '<script>', '@import "x"', 'a\\62 c', '/* x */'):
            with self.subTest(value=bad_value), self.assertRaises(ValidationError):
                Token.create({'theme_id': theme.id, 'name': 'custom-token', 'value': bad_value})
        for bad_name in ('Bar', 'bar_color', '--bar', 'bar color', ''):
            with self.subTest(name=bad_name), self.assertRaises(ValidationError):
                Token.create({'theme_id': theme.id, 'name': bad_name or 'x y', 'value': '#fff'})
        ok = Token.create({'theme_id': theme.id, 'name': 'row-height', 'value': 'rgb(1, 2, 3)'})
        self.assertEqual(ok.value, 'rgb(1, 2, 3)')

    def test_theme_copy(self):
        light = self.env.ref('tk_gantt_neo.theme_light')
        copy = light.copy()
        self.assertNotEqual(copy.code, light.code)
        self.assertFalse(copy.is_default)
        self.assertEqual(len(copy.token_ids), len(light.token_ids))

    def test_columns(self):
        Column = self.env['tk.gantt.column']
        self.assertGreaterEqual(Column.search_count([]), 20)
        with self.assertRaises(ValidationError):
            Column.create({'name': 'Bad', 'code': 'bad', 'source': 'field', 'field_name': 'no_such_field'})
        payload_column = Column.create({'name': 'Cost Code', 'code': 'cost_code', 'source': 'payload',
                                        'field_name': 'cost_code'})
        self.assertTrue(payload_column)
        for column in Column.search([('source', '=', 'field')]):
            self.assertIn(column.field_name, self.env['project.task']._fields)

    @mute_logger('odoo.sql_db')
    def test_column_width(self):
        with self.assertRaises(IntegrityError):
            self.env['tk.gantt.column'].create({'name': 'Narrow', 'code': 'narrow', 'source': 'payload',
                                                'field_name': 'x', 'width': 10, 'min_width': 40})
            self.env.flush_all()

    def test_saved_view_lookup(self):
        Config = self.env['tk.gantt.view.config'].with_user(self.user_planner)
        default = Config.create({'zoom': 'month'})
        self.assertEqual(Config._tk_get_for(self.project), default)
        specific = Config.create({'project_id': self.project.id, 'zoom': 'day'})
        self.assertEqual(Config._tk_get_for(self.project), specific)
        self.assertEqual(default.user_id, self.user_planner)

    @mute_logger('odoo.sql_db')
    def test_one_saved_view_per_user_and_project(self):
        Config = self.env['tk.gantt.view.config'].with_user(self.user_planner)
        Config.create({})
        with self.assertRaises(IntegrityError):
            Config.create({})
            self.env.flush_all()

    def test_settings(self):
        dark = self.env.ref('tk_gantt_neo.theme_dark')
        settings = self.env['res.config.settings'].create({
            'tk_gantt_critical_float_days': 2,
            'tk_gantt_max_baselines': 5,
            'tk_gantt_default_theme_id': dark.id,
        })
        settings.execute()
        icp = self.env['ir.config_parameter']
        self.assertEqual(float(icp.get_param('tk_gantt_neo.critical_float_days')), 2)
        self.assertEqual(int(icp.get_param('tk_gantt_neo.max_baselines')), 5)
        self.assertTrue(dark.is_default)
