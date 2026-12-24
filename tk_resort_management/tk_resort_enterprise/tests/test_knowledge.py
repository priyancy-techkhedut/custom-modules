# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Procedures where the work is done: the housekeeping task (and the staff app), the activity session."""
from datetime import datetime

from odoo.tests import tagged

from odoo.addons.tk_resort.tests.common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestKnowledge(TkResortFolioCase):

    def test_the_app_starts_the_procedures(self):
        self.env['tk.resort.hk.checklist']._tk_link_sops()
        departure = self.env.ref('tk_resort_enterprise.knowledge_sop_departure')
        self.assertEqual(self.env.ref('tk_resort.hk_checklist_departure').tk_sop_article_id, departure)
        self.assertEqual(departure.with_user(self.user_housekeeping).name, 'Departure Clean',
                         "every employee reads them")
        self.assertEqual(departure.category, 'workspace')

    def test_a_task_shows_its_procedure(self):
        self.env['tk.resort.hk.checklist']._tk_link_sops()
        task = self.env['tk.resort.hk.task'].create({'unit_id': self.room_1.id, 'date': self.today,
                                                      'kind': 'departure'})
        article = self.env.ref('tk_resort_enterprise.knowledge_sop_departure')
        self.assertEqual(task.tk_sop_article_id, article)
        self.assertEqual(task._tk_guide_url(), f'/knowledge/article/{article.id}', "the staff app's link")
        self.assertEqual(task.action_tk_open_sop()['res_id'], article.id)
        mine = self.env['tk.resort.hk.checklist'].create({
            'name': 'Tent departure', 'kind': 'departure', 'unit_type_ids': [(6, 0, self.type_b.ids)],
            'line_ids': [(0, 0, {'name': 'Air the tent'})]})
        tent_task = self.env['tk.resort.hk.task'].create({'unit_id': self.tent.id, 'date': self.today,
                                                           'kind': 'departure'})
        self.assertFalse(tent_task.tk_sop_article_id, "the tents' own checklist has no procedure yet")
        self.assertFalse(tent_task._tk_guide_url())
        mine.tk_sop_article_id = article
        tent_task.invalidate_recordset(['tk_sop_article_id'])
        self.assertEqual(tent_task.tk_sop_article_id, article)

    def test_the_guide_opens_the_safety_briefing(self):
        product = self.env['product.product'].create({'name': 'Snorkelling', 'type': 'service', 'list_price': 40})
        briefing = self.env.ref('tk_resort_enterprise.knowledge_sop_briefing')
        snorkel = self.env['tk.resort.activity'].create({
            'name': 'Snorkelling', 'property_id': self.property.id, 'product_id': product.id,
            'tk_briefing_article_id': briefing.id})
        session = self.env['tk.resort.activity.session'].create({'activity_id': snorkel.id,
                                                                  'start': datetime(2027, 3, 1, 9, 0)})
        self.assertEqual(session.action_tk_open_briefing()['res_id'], briefing.id)
