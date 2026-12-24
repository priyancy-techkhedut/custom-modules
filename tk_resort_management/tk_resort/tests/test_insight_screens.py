# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import io
from datetime import timedelta

from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged

from .common import TkResortFolioCase
from .control_room_common import add_tour_branch, console, only_made_up_branches


def plan_image():
    buffer = io.BytesIO()
    Image.new('RGB', (400, 300), '#cde7d8').save(buffer, 'PNG')
    return base64.b64encode(buffer.getvalue())


def square(x, y, size=0.1):
    return [[x, y], [x + size, y], [x + size, y + size], [x, y + size]]


@tagged('post_install', '-at_install', 'tk_resort')
class TestResortMap(TkResortFolioCase):
    """Test Lagoon's plan: R-1 in house, R-2 arriving, R-3 to clean, the villa out of order."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.site_map = cls.env['tk.resort.map'].create({'name': 'Lagoon', 'property_id': cls.property.id,
                                                        'image': plan_image()})

    def status(self):
        data = self.env['tk.resort.map'].with_user(self.user_resort).tk_map_data(self.site_map.id)
        return {unit['name']: unit for unit in data['units']}, data

    def test_live_status(self):
        stay = self.in_house(unit=self.room_1, nights=2)
        arrival = self.book(start=0, nights=1, unit=self.room_2)
        self.room_3._tk_set_hk_state('dirty')
        self.env['tk.resort.unit.block'].create({'unit_id': self.villa.id, 'kind': 'out_of_order', 'reason': 'Roof',
                                                 'date_from': self.today, 'date_to': self.today + timedelta(days=3)})
        self.site_map.tk_save_shapes([{'unit_id': unit.id, 'points': square(0.1 * i, 0.1)}
                                      for i, unit in enumerate((self.room_1, self.room_2, self.room_3, self.villa))])
        units, data = self.status()
        self.assertEqual(len(data['shapes']), 4)
        self.assertFalse(data['can_edit'], "a resort user only looks")
        self.assertEqual((units['R-1']['occupancy'], units['R-1']['stay']['id']), ('occupied', stay.id))
        self.assertEqual((units['R-2']['occupancy'], units['R-2']['arrival']['id']), ('arriving', arrival.id))
        self.assertEqual((units['R-3']['hk_state'], units['R-3']['ready']), ('dirty', False))
        self.assertEqual((units['V-1']['block'], units['V-1']['block_reason']), ('out_of_order', 'Roof'))
        self.assertEqual(self.env['tk.resort.map'].tk_map_data(False)['map']['id'],
                         self.env['tk.resort.map'].search([], limit=1).id, "no map given: the first one")

    def test_the_switcher_lists_every_plan(self):
        """Each map is a choice; a property without one is listed too, so the switcher shows why."""
        ridge = self.env['tk.resort.map'].create({'name': 'Ridge', 'property_id': self.property_b.id,
                                                  'image': plan_image()})
        data = self.env['tk.resort.map'].tk_map_data(self.site_map.id)
        self.assertIn(ridge.id, [m['id'] for m in data['maps']])
        self.assertNotIn(self.property_b.name, data['unmapped'])
        ridge.unlink()
        self.assertIn(self.property_b.name, self.env['tk.resort.map'].tk_map_data(self.site_map.id)['unmapped'])

    def test_drawing_rules(self):
        with self.assertRaises(ValidationError):
            self.site_map.tk_save_shapes([{'unit_id': self.room_1.id, 'points': [[0.1, 0.1], [0.2, 0.2]]}])
        with self.assertRaises(ValidationError):
            self.site_map.tk_save_shapes([{'unit_id': self.room_1.id, 'points': square(0.95, 0.95, 0.2)}])
        with self.assertRaises(ValidationError):
            self.site_map.tk_save_shapes([{'unit_id': self.tent.id, 'points': square(0.1, 0.1)}])
        self.site_map.tk_save_shapes([{'unit_id': self.room_1.id, 'points': square(0.1, 0.1)}])
        self.site_map.tk_save_shapes([{'unit_id': self.room_2.id, 'points': square(0.3, 0.1)}])
        self.assertEqual(self.site_map.shape_ids.unit_id, self.room_2, "saving replaces the drawing")

    def test_an_issue_from_the_map(self):
        self.env['tk.resort.map'].with_user(self.user_front_desk).tk_report_issue(self.room_1.id, 'Broken lamp')
        self.assertIn('Broken lamp', self.room_1.maintenance_request_ids.name)
        with self.assertRaises(ValidationError):
            self.env['tk.resort.map'].tk_report_issue(self.room_1.id, '  ')
        # the maintenance view of the map: the open repairs of each unit, until they are done
        request = self.room_1.maintenance_request_ids
        units, data = self.status()
        self.assertEqual([repair['id'] for repair in units['R-1']['repairs']], request.ids)
        self.assertEqual(units['R-2']['repairs'], [])
        request.stage_id = self.env['maintenance.stage'].search([('done', '=', True)], limit=1)
        self.assertEqual(self.status()[0]['R-1']['repairs'], [], "done: off the map")


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoom(TkResortFolioCase):
    """The day of the property as the Control Room's Overview shows it (its full tests: test_cr_overview.py)."""

    def test_the_day(self):
        self.guest.tk_vip_level_id = self.env.ref('tk_resort.vip_level_vip')
        self.in_house(unit=self.room_1, nights=2)
        coming = self.book(start=0, nights=2, unit=self.room_2)
        data = console(self.env(user=self.user_resort), 'overview', self.property)
        stats = [stat['value'] for stat in data['payload']['photo']['stats']]
        self.assertEqual(stats, ['2', '0', '2'], "two arrivals (one in), no departure, two guests in house")
        self.assertEqual(data['payload']['spotlight']['open']['res_id'], coming.id, "the VIP still to come")
        self.assertEqual(data['payload']['tonight']['sold'], 2, "two units taken tonight")


@tagged('post_install', '-at_install', 'tk_resort')
class TestInsightScreensTour(HttpCase):

    def test_map_and_control_room(self):
        prop = self.env['tk.resort.property'].create({'name': 'Map Isle', 'code': 'MAPI', 'sequence': -5})
        unit_type = self.env['tk.resort.unit.type'].create({'name': 'Isle Villa', 'code': 'ISV', 'property_id': prop.id})
        unit = self.env['tk.resort.unit'].create({'name': 'IV-9', 'unit_type_id': unit_type.id})
        plan = self.env['tk.resort.rate.plan'].create({'name': 'Isle Rate', 'code': 'ISL', 'property_id': prop.id,
                                                       'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 300})]})
        guest = self.env['res.partner'].create({'name': 'Omar Islander', 'tk_is_guest': True})
        stay = self.env['tk.resort.reservation'].create({
            'property_id': prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': prop.business_date, 'date_to': prop.business_date + timedelta(days=2)})]})
        stay.action_confirm()
        stay.action_check_in()
        site_map = self.env['tk.resort.map'].create({'name': 'Isle', 'property_id': prop.id, 'image': plan_image(),
                                                     'sequence': -5})
        site_map.tk_save_shapes([{'unit_id': unit.id, 'points': square(0.2, 0.2, 0.5)}])
        # a second plan for the switcher
        north = self.env['tk.resort.unit'].create({'name': 'IV-10', 'unit_type_id': unit_type.id})
        north_map = self.env['tk.resort.map'].create({'name': 'Isle North', 'property_id': prop.id,
                                                      'image': plan_image(), 'sequence': -4})
        north_map.tk_save_shapes([{'unit_id': north.id, 'points': square(0.3, 0.3, 0.4)}])
        self.start_tour('/odoo/action-tk_resort.tk_resort_resort_map_action', 'tk_resort_resort_map_tour',
                        login='admin', timeout=120)
        # the Control Room: a branch in the health card, a row needing attention (Omar's stay)
        only_made_up_branches(self)
        add_tour_branch(self, stay)
        self.start_tour('/odoo/action-tk_resort.tk_resort_control_room_action', 'tk_resort_control_room_tour',
                        login='admin', timeout=120)
