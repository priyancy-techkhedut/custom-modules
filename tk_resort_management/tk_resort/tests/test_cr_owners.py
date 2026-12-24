# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Owners branch: hidden without the Owners feature or a running contract, shown with them; the
owner units against the resort this month, the owner nights against the contracts, the split of the rental revenue,
the last statements, its signal and rows, who sees what, what each figure opens (the records behind it); then the
screen in a browser (accessibility in light and dark, a unit that sold nothing opens its contract)."""
from datetime import date, timedelta

from odoo import Command
from odoo.tests import tagged

from .common import TkResortFolioCase
from .control_room_common import ControlRoomUiCase, console, open_spec


def owners_feature(env, on):
    env['res.config.settings'].create({'group_tk_resort_feature_owners': on}).execute()


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomOwners(TkResortFolioCase):
    """Owner Cove on 11 March 2027, four villas at 300 a night: OC-1 Henrik's (revenue share 60%), OC-2 Xena's and
    OC-3 Yuri's in a pool of 50%, OC-4 the resort's own. March so far: OC-1 sold 5 nights (an agent's, 10%), OC-2 2
    nights and 2 owner nights, OC-3 none (out of order the last 2 nights), OC-4 every night. February's statement of
    Henrik is still in draft."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        owners_feature(env, True)
        cls.prop = env['tk.resort.property'].create({'name': 'Owner Cove', 'code': 'OWC'})
        cls.prop.business_date = date(2027, 2, 20)
        villa = env['tk.resort.unit.type'].create({'name': 'Cove Villa', 'code': 'OWV', 'property_id': cls.prop.id,
                                                   'max_adults': 4, 'max_occupancy': 4})
        cls.oc1, cls.oc2, cls.oc3, cls.oc4 = env['tk.resort.unit'].create(
            [{'name': f'OC-{n}', 'unit_type_id': villa.id} for n in (1, 2, 3, 4)])
        cls.plan = env['tk.resort.rate.plan'].create({
            'name': 'Cove Villa Rate', 'code': 'OWV', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': villa.id, 'price': 300})]})
        cls.cove_guest = env['res.partner'].create({'name': 'Cove Guest', 'email': 'cove@example.com'})
        cls.cove_agent = env['res.partner'].create({'name': 'Cove Tours', 'is_company': True, 'tk_is_agent': True,
                                                    'tk_commission': 10.0})
        Partner = env['res.partner']
        cls.henrik, cls.xena, cls.yuri = (Partner.create({'name': name, 'email': f'{name.lower()}@example.com'})
                                          for name in ('Henrik Cove', 'Xena Cove', 'Yuri Cove'))
        Contract = env['tk.resort.owner.contract']
        cls.share = Contract.create({'owner_id': cls.henrik.id, 'property_id': cls.prop.id, 'unit_ids': [cls.oc1.id],
                                     'scheme': 'share', 'owner_percent': 60, 'date_start': date(2027, 1, 1)})
        cls.pool = env['tk.resort.rental.pool'].create({'name': 'Cove Pool', 'property_id': cls.prop.id,
                                                        'owner_percent': 50})
        cls.xena_contract = Contract.create({
            'owner_id': cls.xena.id, 'property_id': cls.prop.id, 'unit_ids': [cls.oc2.id], 'scheme': 'pool',
            'pool_id': cls.pool.id, 'owner_nights': 7, 'date_start': date(2027, 1, 1)})
        cls.yuri_contract = Contract.create({
            'owner_id': cls.yuri.id, 'property_id': cls.prop.id, 'unit_ids': [cls.oc3.id], 'scheme': 'pool',
            'pool_id': cls.pool.id, 'date_start': date(2027, 1, 1)})
        (cls.share | cls.xena_contract | cls.yuri_contract).action_activate()
        february = cls.stay(cls.oc1, date(2027, 2, 20), 2)
        cls.prop.business_date = date(2027, 3, 1)
        cls.oc1_stay = cls.stay(cls.oc1, date(2027, 3, 1), 5, agent=cls.cove_agent)
        cls.oc2_stay = cls.stay(cls.oc2, date(2027, 3, 2), 2)
        cls.oc4_stay = cls.stay(cls.oc4, date(2027, 3, 1), 10)
        cls.owner_stay = cls.xena_contract._tk_book_owner_stay(cls.oc2, date(2027, 3, 6), date(2027, 3, 8))
        stays = february | cls.oc1_stay | cls.oc2_stay | cls.oc4_stay | cls.owner_stay
        env['tk.resort.unit.block'].create({'unit_id': cls.oc3.id, 'kind': 'out_of_order', 'reason': 'Roof',
                                            'date_from': date(2027, 3, 9), 'date_to': date(2027, 3, 11)})
        env.flush_all()
        env.cr.execute("UPDATE tk_resort_reservation SET state = 'checked_out' WHERE id = ANY(%s)", [stays.ids])
        env.cr.execute("UPDATE tk_resort_reservation_line SET state = 'checked_out' WHERE reservation_id = ANY(%s)",
                       [stays.ids])
        env.invalidate_all()
        cls.statement = env['tk.resort.owner.statement']._tk_make(cls.share, date(2027, 2, 1), date(2027, 2, 28))
        cls.prop.business_date = date(2027, 3, 11)

    @classmethod
    def stay(cls, unit, start, nights, agent=None):
        stay = cls.env['tk.resort.reservation'].create({
            'property_id': cls.prop.id, 'partner_id': cls.cove_guest.id, 'rate_plan_id': cls.plan.id,
            'agent_id': agent.id if agent else False,
            'line_ids': [(0, 0, {'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id, 'rate_plan_id': cls.plan.id,
                                 'date_from': start, 'date_to': start + timedelta(days=nights), 'adults': 2})]})
        stay.action_confirm()
        return stay

    def branch(self, data):
        return next((b for b in data['branches'] if b['key'] == 'owners'), None)

    def tile(self, payload, key):
        return next(tile for tile in payload['tiles'] if tile['key'] == key)

    # ------------------------------------------------------------------ shown or not

    def test_shown_only_with_the_feature_and_a_running_contract(self):
        def manager():
            return self.env(user=self.user_manager)
        self.assertTrue(self.branch(console(manager(), prop=self.prop)))
        owners_feature(self.env, False)
        self.assertIsNone(self.branch(console(manager(), prop=self.prop)), "the Owners feature is off")
        self.assertEqual(console(manager(), 'owners', self.prop)['branch'], 'overview')
        owners_feature(self.env, True)
        self.assertIsNone(self.branch(console(manager(), prop=self.property)), "Test Lagoon has no owner contract")
        draft = self.env['tk.resort.owner.contract'].create({
            'owner_id': self.henrik.id, 'property_id': self.property.id, 'unit_ids': [self.villa.id],
            'date_start': date(2027, 1, 1)})
        self.assertIsNone(self.branch(console(manager(), prop=self.property)), "a draft does not run")
        draft.action_activate()
        self.assertTrue(self.branch(console(manager(), prop=self.property)))

    # ------------------------------------------------------------------ the figures

    def test_owner_units_against_the_resort(self):
        data = console(self.env, 'owners', self.prop)
        self.assertEqual(data['branch'], 'owners')
        # the resort: 19 nights sold (owner nights too) of 38 for sale (4 units × 10 nights, OC-3 out 2)
        signal = self.branch(data)['signals'][0]
        self.assertEqual((signal['key'], signal['value'], signal['text'], signal['state']),
                         ('owner_gap', -50, '−50 pts', 'bad'), "OC-3 sold nothing: 0% against 50%")
        units = data['payload']['units']
        self.assertEqual([(row['name'], row['meta'], row['chip'] and row['chip']['text']) for row in units['rows']],
                         [('OC-1 · Henrik Cove', '50%', '+0 pts'), ('OC-2 · Xena Cove', '25%', '−25 pts'),
                          ('OC-3 · Yuri Cove', '0%', '−50 pts')],
                         "OC-2: 2 of 8 nights for sale (2 owner nights); OC-3: 0 of 8 (out of order 2)")
        self.assertEqual({row['tick'] for row in units['rows']}, {50.0})
        self.assertEqual(units['rows'][0]['open']['ids'], self.oc1_stay.ids, "OC-1's guest stay this month")
        self.assertEqual(units['insight']['state'], 'bad')
        self.assertIn('OC-3', units['insight']['text'])
        self.assertIn('**50 points below**', units['insight']['text'])
        # the tiles
        payload = data['payload']
        rental = self.tile(payload, 'rental')
        self.assertIn('2,100', rental['value'], "OC-1 1,500 + OC-2 600; OC-4 is the resort's own")
        self.assertEqual(rental['chip']['text'], '3 units')
        self.assertEqual(sum(rental['series']), 2100.0)
        nights = self.tile(payload, 'nights')
        self.assertEqual((nights['value'], nights['chip']['text']), ('2/67', '3%'),
                         "Xena's 2 owner nights of 30 + 7 + 30 allowed")
        self.assertEqual(nights['series'][2], 2, "in March")
        weakest = self.tile(payload, 'weakest')
        self.assertEqual((weakest['value'], weakest['state'], weakest['chip']['state']), ('−50 pts', 'bad', 'bad'))
        statements = self.tile(payload, 'statements')
        self.assertIn('360', statements['value'], "February: 600 of revenue, 40% to the resort")
        self.assertEqual(statements['chip']['text'], '1 statement')
        self.assertIn('February 2027', statements['sub'])

    def test_a_click_opens_the_records_behind_each_figure(self):
        """The tiles open the stays or the statements they count; a unit its guest stays this month (its contract
        when it sold none); the resort's line the stays of the month."""
        payload = console(self.env, 'owners', self.prop)['payload']
        tiles = {tile['key']: tile for tile in payload['tiles']}
        self.assertTrue(all(tile['open'] for tile in tiles.values() if tile['value'] != '—'),
                        "every tile with a figure opens its records")
        Reservation = self.env['tk.resort.reservation']
        # rental revenue: the guests' stays in owner units (OC-4 is the resort's own; Xena's own stay is not rented)
        self.assertEqual(sorted(tiles['rental']['open']['ids']), sorted((self.oc1_stay | self.oc2_stay).ids))
        action = open_spec(self.env, tiles['rental']['open'])
        self.assertEqual(Reservation.search(action['domain']), self.oc1_stay | self.oc2_stay)
        # the statements counted: as many as the chip says
        self.assertEqual(tiles['statements']['open']['ids'], self.statement.ids)
        self.assertEqual(len(tiles['statements']['open']['ids']), 1, tiles['statements']['chip']['text'])
        action = open_spec(self.env, tiles['statements']['open'])
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.owner.statement', self.statement.id))
        # owner nights: the owner stays holding them
        self.assertEqual(tiles['nights']['open']['ids'], self.owner_stay.ids)
        # the weakest unit, OC-3, sold nothing: its contract
        self.assertEqual(tiles['weakest']['open'], {'res_model': 'tk.resort.owner.contract',
                                                    'res_id': self.yuri_contract.id})
        rows = {row['name'].split(' · ')[0]: row for row in payload['units']['rows']}
        self.assertEqual(rows['OC-1']['open']['ids'], self.oc1_stay.ids)
        self.assertEqual(rows['OC-1']['open']['name'], 'OC-1, guest stays this month')
        self.assertEqual(rows['OC-2']['open']['ids'], self.oc2_stay.ids, "Xena's own stay is not a guest's")
        self.assertEqual(rows['OC-3']['open'], tiles['weakest']['open'])
        action = open_spec(self.env, rows['OC-1']['open'])
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.reservation', self.oc1_stay.id))
        # the resort's 50%: the stays sold over the month's nights, the owner's own stay too
        self.assertEqual(sorted(payload['units']['resort_open']['ids']),
                         sorted((self.oc1_stay | self.oc2_stay | self.oc4_stay | self.owner_stay).ids))
        # a figure with nothing behind it opens nothing: no statement left
        self.statement.state = 'cancel'
        statements = self.tile(console(self.env, 'owners', self.prop)['payload'], 'statements')
        self.assertEqual((statements['value'], statements['open']), ('—', False))

    def test_the_rental_revenue_shared(self):
        pool = console(self.env, 'owners', self.prop)['payload']['pool']
        parts = {part['key']: part['value'] for part in pool['parts']}
        # OC-1: (1,500 − 150 commission) × 60% = 810 to Henrik, 540 to the resort; OC-2: 600 × 50% = 300 and 300
        self.assertEqual(parts, {'owners': 1110.0, 'resort': 840.0, 'commission': 150.0})
        self.assertIn('2,100', pool['total_text'])
        self.assertIn('1,110**', pool['insight']['text'])
        self.assertEqual(pool['open']['xmlid'], 'tk_resort.tk_resort_rental_pool_action')
        # a share opens the folios of the room postings it is made of: the owners' and the resort's, both guests'
        # stays; the commissions, the agent's stay only (OC-4's stay is the resort's own unit: never in the pool)
        product = self.oc1.unit_type_id._tk_product()
        oc1, oc2, _oc4 = (stay._tk_post('room', product, 'Night', 300, night_date=stay.line_ids.date_from,
                                        line=stay.line_ids)
                          for stay in (self.oc1_stay, self.oc2_stay, self.oc4_stay))
        Folio = self.env['tk.resort.folio']
        opens = {part['key']: part['open'] for part in pool['parts']}
        self.assertEqual(Folio.search(open_spec(self.env, opens['owners'])['domain']), (oc1 | oc2).folio_id)
        self.assertEqual(Folio.search(open_spec(self.env, opens['resort'])['domain']), (oc1 | oc2).folio_id)
        action = open_spec(self.env, opens['commission'])
        self.assertEqual((action['res_model'], action['name']),
                         ('tk.resort.folio', 'Rental pool this month: Commissions'))
        self.assertEqual(Folio.search(action['domain']), oc1.folio_id)
        # a fixed rent keeps no share: no split to show
        (self.share | self.xena_contract | self.yuri_contract).write({'scheme': 'fixed', 'pool_id': False,
                                                                      'fixed_amount': 1000})
        self.assertTrue(console(self.env, 'owners', self.prop)['payload']['pool']['empty'])

    def test_rows_and_roles(self):
        data = console(self.env, 'owners', self.prop)
        rows = data['queue']
        self.assertEqual([(row['sev'], row['title']) for row in rows],
                         [('bad', 'OC-3 · Yuri Cove'), ('bad', 'OC-2 · Xena Cove'),
                          ('warn', '1 owner statement still in draft')])
        self.assertEqual(rows[0]['open'], {'res_model': 'tk.resort.owner.contract', 'res_id': self.yuri_contract.id})
        self.assertEqual(rows[0]['impact'], '−50 pts')
        self.assertIn('360', rows[2]['impact'])
        action = open_spec(self.env, rows[2]['open'])
        self.assertEqual(self.env['tk.resort.owner.statement'].search(action['domain']), self.statement)
        # the rows reach the Overview's "Needs attention"
        overview = console(self.env, prop=self.prop)
        self.assertIn('OC-3 · Yuri Cove', [row['title'] for row in overview['queue']])
        # a sent statement is not late
        self.statement.state = 'sent'
        self.assertEqual(len(console(self.env, 'owners', self.prop)['queue']), 2)
        # the front desk sees the owners, not their statements; housekeeping and revenue do not see the branch
        desk = console(self.env(user=self.user_front_desk), 'owners', self.prop)
        self.assertEqual(desk['branch'], 'owners')
        self.assertEqual([tile['key'] for tile in desk['payload']['tiles']], ['rental', 'nights', 'weakest'])
        self.assertIsNone(self.branch(console(self.env(user=self.user_housekeeping), prop=self.prop)))
        self.assertEqual([a['xmlid'] for a in console(self.env, 'owners', self.prop)['actions']][0],
                         'tk_resort.tk_resort_owner_contract_action')
        # how the figures are made, in plain words: no model or field names
        book = [entry for entry in console(self.env, 'numbers', self.prop)['book'] if entry['branch'] == 'owners']
        self.assertEqual({entry['key'] for entry in book},
                         {'owners', 'owner_nights', 'rental_pool', 'owner_statements'})
        for entry in book:
            for text in (entry['name'], entry['formula'], entry['source'], entry['opens']):
                self.assertTrue(text, entry['key'])
                self.assertNotRegex(text, r'`|tk\.resort|res\.partner|_id\b|_ids\b|_percent|owner_nights|payout',
                                    entry['key'])

    def test_the_first_of_the_month(self):
        self.prop.business_date = date(2027, 3, 1)
        data = console(self.env, 'owners', self.prop)
        self.assertIn("tonight's audit", data['payload']['empty'])
        self.assertEqual(self.branch(data)['signals'][0]['state'], 'none')
        self.assertEqual([row['title'] for row in data['queue']], [], "no unit row, no statement late yet")


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomOwnersUi(ControlRoomUiCase):
    """The Owners branch in a browser: Console Cove's CV-3 belongs to an owner (revenue share)."""

    READY = "!!document.querySelector('.o_tk_cr .cr-owners-units, .o_tk_cr .cr-owners-empty')"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        owners_feature(env, True)
        feature = env.ref('tk_resort.group_tk_resort_feature_owners')
        env.ref('base.user_admin').write({'group_ids': [Command.link(feature.id)]})
        owner = env['res.partner'].create({'name': 'Olga Owner', 'email': 'olga@example.com'})
        cls.contract = env['tk.resort.owner.contract'].create({
            'owner_id': owner.id, 'property_id': cls.prop.id, 'unit_ids': [cls.units[2].id], 'scheme': 'share',
            'owner_percent': 60, 'date_start': cls.prop.business_date.replace(day=1) - timedelta(days=40)})
        cls.contract.action_activate()

    def test_owners_accessibility(self):
        self.audit_console('owners', 'light', ready=self.READY)

    def test_owners_dark_accessibility(self):
        self.audit_console('owners', 'dark', ready=self.READY)

    def test_owner_unit_opens_its_contract(self):
        """CV-3 sold no night this month (its stays start today): its row opens its contract, not an empty list."""
        code = """
(async () => {
    if (document.querySelector('.o_tk_cr .cr-owners-empty')) {  // the 1st of a month: nothing closed yet
        console.log('test successful');
        return;
    }
    document.querySelector('.o_tk_cr .cr-owners-unit').click();
    for (let i = 0; i < 100; i++) {
        if (document.querySelector('.o_form_view .o_field_widget[name="owner_id"]')) {
            console.log('test successful');
            return;
        }
        await new Promise((resolve) => setTimeout(resolve, 100));
    }
    throw new Error('the contract did not open');
})();
"""
        self.browser_js('/odoo/action-tk_resort.tk_resort_control_room_action?branch=owners', code, ready=self.READY,
                        login='admin', timeout=90)
