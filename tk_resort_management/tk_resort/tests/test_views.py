# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re

from lxml import etree

from odoo.tests import new_test_user, tagged

from .common import TkResortCase

ACTIONS = {
    'tk_resort.tk_resort_guest_request_action': 'user',
    'tk_resort.tk_resort_request_type_action': 'manager',
    'tk_resort.tk_resort_kiosk_action': 'manager',
    'tk_resort.tk_resort_map_action': 'manager',
    'tk_resort.tk_resort_channel_conflict_action': 'user',
    'tk_resort.tk_resort_ical_feed_action': 'user',
    'tk_resort.tk_resort_agent_action': 'user',
    'tk_resort.tk_resort_commission_action': 'revenue',
    'tk_resort.tk_resort_channel_action': 'manager',
    'tk_resort.tk_resort_channel_event_action': 'manager',
    'loyalty.loyalty_program_discount_loyalty_action': 'manager',
    'loyalty.loyalty_program_gift_ewallet_action': 'manager',
    'tk_resort.tk_resort_package_action': 'user',
    'tk_resort.tk_resort_meal_plan_action': 'user',
    'tk_resort.tk_resort_meal_action': 'user',
    'tk_resort.tk_resort_redemption_action': 'user',
    'tk_resort.tk_resort_leakage_report_action': 'user',
    'tk_resort.tk_resort_pos_config_action': 'manager',
    'tk_resort.tk_resort_activity_action': 'user',
    'tk_resort.tk_resort_activity_session_action': 'user',
    'tk_resort.tk_resort_activity_booking_action': 'user',
    'tk_resort.tk_resort_equipment_action': 'user',
    'tk_resort.tk_resort_activity_category_action': 'user',
    'tk_resort.tk_resort_spa_booking_action': 'user',
    'tk_resort.tk_resort_spa_treatment_action': 'user',
    'tk_resort.tk_resort_spa_room_action': 'user',
    'tk_resort.tk_resort_event_action': 'user',
    'tk_resort.tk_resort_venue_action': 'user',
    'tk_resort.tk_resort_event_layout_action': 'user',
    'tk_resort.tk_resort_hk_task_action': 'user',
    'tk_resort.tk_resort_unit_status_action': 'user',
    'tk_resort.tk_resort_lost_found_action': 'user',
    'tk_resort.tk_resort_hk_checklist_action': 'user',
    'tk_resort.tk_resort_maintenance_action': 'user',
    'tk_resort.tk_resort_unit_block_action': 'user',
    'tk_resort.tk_resort_folio_action': 'user',
    'tk_resort.tk_resort_night_audit_action': 'user',
    'tk_resort.tk_resort_arrivals_action': 'user',
    'tk_resort.tk_resort_departures_action': 'user',
    'tk_resort.tk_resort_in_house_action': 'user',
    'tk_resort.tk_resort_city_ledger_action': 'front_desk',
    'tk_resort.tk_resort_night_audit_wizard_action': 'front_desk',
    'tk_resort.tk_resort_reservation_action': 'user',
    'tk_resort.tk_resort_group_action': 'user',
    'tk_resort.tk_resort_booking_wizard_action': 'booking',
    'tk_resort.tk_resort_rate_plan_action': 'revenue',
    'tk_resort.tk_resort_rate_action': 'revenue',
    'tk_resort.tk_resort_restriction_action': 'revenue',
    'tk_resort.tk_resort_tourist_tax_action': 'revenue',
    'tk_resort.tk_resort_cancel_policy_action': 'revenue',
    'tk_resort.tk_resort_rate_update_wizard_action': 'revenue',
    'tk_resort.tk_resort_booking_source_action': 'manager',
    'tk_resort.tk_resort_guest_action': 'user',
    'tk_resort.tk_resort_unit_action': 'user',
    'tk_resort.tk_resort_unit_type_action': 'user',
    'tk_resort.tk_resort_property_action': 'manager',
    'tk_resort.tk_resort_zone_action': 'manager',
    'tk_resort.tk_resort_unit_category_action': 'manager',
    'tk_resort.tk_resort_amenity_action': 'manager',
    'tk_resort.tk_resort_amenity_category_action': 'manager',
    'tk_resort.tk_resort_vip_level_action': 'manager',
    'tk_resort.tk_resort_guest_tag_action': 'manager',
}
# who may open what: the roles of each level (the revenue manager books but is not the front desk, owner 2026-10-27)
ROLES = {
    'user': ['user', 'housekeeping', 'front_desk', 'revenue', 'manager'],
    'booking': ['front_desk', 'revenue', 'manager'],
    'front_desk': ['front_desk', 'manager'],
    'revenue': ['revenue', 'manager'],
    'manager': ['manager'],
}


@tagged('post_install', '-at_install', 'tk_resort')
class TestViews(TkResortCase):
    """Every screen opens for the roles it is meant for (what a login per role would show)."""

    def _users(self):
        if not hasattr(self, '_user_revenue'):
            self._user_revenue = new_test_user(self.env, login='tkr_revenue_v',
                                               groups='tk_resort.group_tk_resort_revenue')
        return {'user': self.user_resort, 'housekeeping': self.user_housekeeping,
                'front_desk': self.user_front_desk, 'revenue': self._user_revenue, 'manager': self.user_manager}

    def test_actions_open_for_their_roles(self):
        users = self._users()
        for xmlid, lowest in ACTIONS.items():
            action = self.env.ref(xmlid)
            view_types = [(False, view_type) for view_type in action.view_mode.split(',')] + [(False, 'search')]
            for role in ROLES[lowest]:
                with self.subTest(action=xmlid, role=role):
                    Model = self.env[action.res_model].with_user(users[role])
                    views = Model.get_views(view_types)
                    self.assertTrue(views['views'])
                    Model.search_read([], ['display_name'], limit=5)
                    # a grouped kanban reads its columns the way the web client does (empty columns included)
                    if 'kanban' in views['views']:
                        group_by = etree.fromstring(views['views']['kanban']['arch']).get('default_group_by')
                        if group_by:
                            Model.with_context(read_group_expand=True).web_read_group([], [group_by], ['__count'])

    def test_kanban_cards_read_only_loaded_fields(self):
        """A card's `record.x.raw_value` needs `<field name="x"/>` in the view: Odoo 19 loads only the fields
        the view names, and the card crashes on open otherwise (the Activities kanban did)."""
        views = self.env['ir.ui.view'].search([('type', '=', 'kanban'), ('inherit_id', '=', False),
                                               ('model', '=like', 'tk.resort.%')])
        for view in views:
            with self.subTest(view=view.xml_id or view.name):
                arch = self.env[view.model].get_views([(view.id, 'kanban')])['views']['kanban']['arch']
                kanban = etree.fromstring(arch)
                declared = {field.get('name') for field in kanban.iter('field')}
                used = set(re.findall(r'record\.(\w+)\.(?:raw_value|value)\b', arch))
                self.assertFalse(used - declared, "read on the card but not loaded")

    def test_star_widgets_are_on_selections(self):
        """Odoo 19's priority (stars) widget reads the selection: on a number it crashes the screen (the guest
        reviews did, on rating.rating's float score)."""
        views = self.env['ir.ui.view'].search([('model', '=like', 'tk.resort.%')]) \
            | self.env.ref('tk_resort.tk_resort_review_view_list') | self.env.ref('tk_resort.tk_resort_review_view_form')
        for view in views.filtered(lambda v: not v.inherit_id and v.type in ('list', 'form', 'kanban')):
            arch = self.env[view.model].get_views([(view.id, view.type)])['views'][view.type]['arch']
            fields = self.env[view.model]._fields
            for node in etree.fromstring(arch).iter('field'):
                if node.get('widget') == 'priority' and node.get('name') in fields:
                    with self.subTest(view=view.xml_id or view.name, field=node.get('name')):
                        self.assertEqual(fields[node.get('name')].type, 'selection')

    def test_a_review_entered_by_staff(self):
        stay = self.env['tk.resort.reservation'].create({
            'property_id': self.property.id, 'partner_id': self.env['res.partner'].create({'name': 'Card Guest'}).id})
        review = self.env['rating.rating'].with_user(self.user_front_desk).create({
            'tk_reservation_id': stay.id, 'tk_stars': '4', 'feedback': 'Lovely staff', 'tk_review_source': 'card'})
        self.assertEqual((review.res_model, review.res_id, review.partner_id), (stay._name, stay.id, stay.partner_id))
        self.assertEqual((review.rating, review.consumed), (4.0, True))

    def test_review_stars_follow_the_score(self):
        Rating = self.env['rating.rating']
        self.assertEqual([Rating.new({'rating': score}).tk_stars for score in (0, 1, 2.6, 5, 7)],
                         ['0', '1', '3', '5', '5'])

    def test_the_field_that_sets_the_company_can_be_chosen(self):
        """check_company on the field a record takes its company from leaves its list empty on a new record (the
        record has no company yet, so only records without one match): a new unit could not choose its type."""
        for name, Model in self.env.registry.items():
            if not name.startswith('tk.resort.') or Model._abstract or 'company_id' not in Model._fields:
                continue
            related = Model._fields['company_id'].related
            if not related:
                continue
            root = related.split('.')[0]
            while Model._fields[root].related:
                root = Model._fields[root].related.split('.')[0]
            field = Model._fields[root]
            with self.subTest(model=name, field=root):
                self.assertFalse(field.check_company and field.default is None,
                                 "the field the company comes from is checked against that company")

    def test_bookings_have_a_company_before_their_service(self):
        """The stay, therapist and spa room can be chosen before the treatment (their lists need a company)."""
        for model, root in (('tk.resort.spa.booking', 'treatment_id'), ('tk.resort.activity.booking', 'session_id')):
            with self.subTest(model=model):
                booking = self.env[model].new({})
                self.assertFalse(booking[root])
                self.assertEqual(booking.company_id, self.env.company)

    def test_forms_load_for_records(self):
        for record in (self.property, self.zone_beach, self.type_villa, self.room_1):
            for role in ('user', 'manager'):
                with self.subTest(model=record._name, role=role):
                    record = record.with_user(self._users()[role])
                    arch = record.get_views([(False, 'form')])['views']['form']
                    self.assertTrue(arch['arch'])
                    record.read(list(record.fields_get(attributes=['type'])))

    def test_partner_form_has_resort_page(self):
        arch = self.env['res.partner'].with_user(self.user_front_desk).get_views([(False, 'form')])['views']['form']
        self.assertIn('tk_resort_guest', arch['arch'])
        arch = self.env['res.partner'].with_user(self.user_internal).get_views([(False, 'form')])['views']['form']
        self.assertNotIn('tk_resort_guest', arch['arch'], "the resort page is for resort users only")

    def test_menus_by_role(self):
        root = self.env.ref('tk_resort.tk_resort_menu_root').id
        config = self.env.ref('tk_resort.tk_resort_menu_config').id

        def visible(user):
            return self.env['ir.ui.menu'].with_user(user)._visible_menu_ids()

        self.assertIn(root, visible(self.user_resort))
        self.assertNotIn(root, visible(self.user_internal))
        self.assertNotIn(config, visible(self.user_front_desk))
        self.assertIn(config, visible(self.user_manager))

    def test_features_out_of_sight_until_switched_on(self):
        """Plan P9: the Spa, Activities, Events, Channels and Owners menus show once the resort switches them on."""
        menus = {feature: self.env.ref(f'tk_resort.tk_resort_menu_{feature}').id
                 for feature in ('spa', 'activities', 'events', 'channels', 'owners')}

        def visible():
            self.env.invalidate_all()
            self.env.registry.clear_cache()
            # the manager: every role, so only the switches decide (the items themselves follow the roles)
            return self.env['ir.ui.menu'].with_user(self.user_manager)._visible_menu_ids()

        Settings = self.env['res.config.settings']
        Settings.create({'group_tk_resort_feature_spa': False, 'group_tk_resort_feature_activities': False,
                         'group_tk_resort_feature_events': False, 'group_tk_resort_feature_channels': False,
                         'group_tk_resort_feature_owners': False}).execute()
        self.assertFalse(set(menus.values()) & visible())
        Settings.create({'group_tk_resort_feature_spa': True, 'group_tk_resort_feature_activities': False,
                         'group_tk_resort_feature_events': True, 'group_tk_resort_feature_channels': True,
                         'group_tk_resort_feature_owners': True}).execute()
        shown = visible()
        self.assertIn(menus['owners'], shown)
        self.assertIn(menus['spa'], shown)
        self.assertIn(menus['events'], shown)
        self.assertIn(menus['channels'], shown)
        self.assertNotIn(menus['activities'], shown)


@tagged('post_install', '-at_install', 'tk_resort')
class TestRoles(TkResortCase):
    """What each role sees and does: a housekeeper keeps to housekeeping (owner's test, 2026-10-16)."""

    def menus(self, user):
        """The resort menus the user reaches (an item counts only when every heading above it shows too)."""
        Menu = self.env['ir.ui.menu'].with_user(user)
        visible = Menu._visible_menu_ids()
        root = self.env.ref('tk_resort.tk_resort_menu_root')

        def reachable(menu):
            while menu and menu != root:
                if menu.id not in visible:
                    return False
                menu = menu.parent_id
            return True
        return {menu.complete_name.split('/')[1] for menu in self.env['ir.ui.menu'].browse(visible)
                if menu.parent_path.startswith(root.parent_path) and menu != root and reachable(menu)}

    def test_menus_follow_the_role(self):
        self.assertEqual(self.menus(self.user_housekeeping), {'Front Desk', 'Housekeeping'})
        self.assertEqual(self.menus(self.user_resort), {'Front Desk'})
        front_desk = self.menus(self.user_front_desk)
        self.assertTrue({'Reservations', 'Guests', 'Housekeeping'} <= front_desk)
        self.assertNotIn('Revenue', front_desk)
        self.assertNotIn('Configuration', front_desk)

    def test_the_board_of_a_housekeeper(self):
        Task = self.env['tk.resort.hk.task']
        mine = Task.create({'unit_id': self.room_1.id, 'kind': 'departure', 'user_id': self.user_housekeeping.id})
        free = Task.create({'unit_id': self.room_2.id, 'kind': 'departure'})
        theirs = Task.create({'unit_id': self.room_3.id, 'kind': 'departure', 'user_id': self.user_manager.id})
        action = Task.with_user(self.user_housekeeping)._tk_board_action()
        shown = Task.with_user(self.user_housekeeping).search(action['domain'])
        self.assertIn(mine, shown)
        self.assertIn(free, shown)
        self.assertNotIn(theirs, shown)
        self.assertFalse(Task.with_user(self.user_front_desk)._tk_board_action().get('domain'), "the desk sees all")

    def test_a_housekeeper_reports_a_repair(self):
        equipment = self.env['maintenance.equipment'].create({'name': 'Air conditioner R-1'})
        Request = self.env['maintenance.request'].with_user(self.user_housekeeping)
        self.assertIn(equipment, self.env['maintenance.equipment'].with_user(self.user_housekeeping).search([]),
                      "picked on the repair")
        repair = Request.with_context(default_tk_unit_id=self.room_1.id).create(
            {'name': 'Leaking tap', 'equipment_id': equipment.id})
        self.assertEqual(repair.owner_user_id, self.user_housekeeping)
        self.assertFalse(repair.tk_block_id, "reporting does not take the unit off sale")

    def test_read_only_roles_open_the_screens(self):
        """Buttons a role may not use are not shown, and forms open without reading what the role cannot."""
        block_form = self.env['tk.resort.unit.block'].with_user(self.user_housekeeping).get_views(
            [(False, 'form')])['views']['form']['arch']
        self.assertNotIn('action_finish', block_form)
        stay = self.env['tk.resort.reservation'].search([], limit=1) or self.env['tk.resort.reservation'].create({
            'property_id': self.property.id, 'partner_id': self.env['res.partner'].create({'name': 'Roles'}).id})
        Stay = stay.with_user(self.user_housekeeping)
        arch = etree.fromstring(Stay.get_views([(False, 'form')])['views']['form']['arch'])
        names = {node.get('name') for node in arch.iter('field') if node.getparent().tag != 'list'}
        Stay.web_read({name: {} for name in names if name in Stay._fields})
        employee = self.env['hr.employee'].create({'name': 'Therapist Ana', 'tk_therapist_gender': 'female'})
        public = self.env['hr.employee.public'].with_user(self.user_resort).browse(employee.id)
        self.assertEqual(public.tk_therapist_gender, 'female', "the spa reads it without HR rights")
