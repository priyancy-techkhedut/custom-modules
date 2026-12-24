# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The day boards of the spa and the activities desk: the day they show (each property's own midnight), the strip
above them, the spa rooms as columns, a therapist and a room picked for a new booking, a session booked from its
card."""
from datetime import datetime, timedelta

from odoo.tests import Form, new_test_user, tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestDayBoard(TkResortFolioCase):
    """The test property is in Dubai (UTC+4), its business date 2027-03-01, the spa open 9:00 to 20:00."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Employee = cls.env['hr.employee']
        cls.ana, cls.ben = Employee.create([
            {'name': 'Ana Board', 'tk_therapist_gender': 'female', 'resource_calendar_id': False},
            {'name': 'Ben Board', 'tk_therapist_gender': 'male', 'resource_calendar_id': False}])
        Room = cls.env['tk.resort.spa.room']
        cls.lotus = Room.create({'name': 'Lotus Board', 'property_id': cls.property.id, 'capacity': 1, 'sequence': 1})
        cls.orchid = Room.create({'name': 'Orchid Board', 'property_id': cls.property.id, 'capacity': 2, 'sequence': 2})
        product = cls.env['product.product'].create({'name': 'Board massage', 'type': 'service', 'list_price': 90})
        cls.massage = cls.env['tk.resort.spa.treatment'].create({
            'name': 'Board Massage', 'property_id': cls.property.id, 'product_id': product.id, 'duration': 60,
            'buffer': 15, 'therapist_ids': [(6, 0, (cls.ana | cls.ben).ids)]})
        cls.Spa = cls.env['tk.resort.spa.booking']
        cls.Session = cls.env['tk.resort.activity.session']
        cls.ActivityBooking = cls.env['tk.resort.activity.booking']
        cls.guide = Employee.create({'name': 'Kai Board'})
        snorkel = cls.env['product.product'].create({'name': 'Board snorkel', 'type': 'service', 'list_price': 40})
        cls.snorkel = cls.env['tk.resort.activity'].create({
            'name': 'Board Snorkel', 'property_id': cls.property.id, 'product_id': snorkel.id, 'duration': 2,
            'capacity': 6, 'waiver_required': True, 'waiver_text': '<p>I can swim.</p>'})
        cls.user_activities = new_test_user(cls.env, login='tkr_board_act',
                                            groups='tk_resort.group_tk_resort_activities')
        cls.board_date = cls.property.business_date                                    # 2027-03-01
        # the clock as a resort's: 14:00, in Dubai (times show on the user's clock, as on the cards)
        cls.env['res.lang']._activate_lang(cls.env.lang or 'en_US').time_format = '%H:%M:%S'
        cls.env = cls.env(context=dict(cls.env.context, tz='Asia/Dubai'))
        cls.Spa = cls.Spa.with_env(cls.env)
        cls.Session = cls.Session.with_env(cls.env)
        cls.ActivityBooking = cls.ActivityBooking.with_env(cls.env)

    def at(self, hour, minute=0, days=0):
        """Dubai's clock on the business date, in UTC."""
        return datetime(2027, 3, 1, hour, minute) + timedelta(days=days, hours=-4)

    def spa(self, hour, room=None, therapist=None, **values):
        return self.Spa.create({'treatment_id': self.massage.id, 'partner_id': self.guest.id, 'start': self.at(hour),
                                'therapist_id': (therapist or self.ana).id, 'room_id': (room or self.lotus).id,
                                **values})

    def day_records(self, Model, day=None):
        return Model.search(Model.tk_board_day(str(day or self.board_date))['domain'])

    # ------------------------------------------------------------------ the day

    def test_today_is_the_business_date(self):
        board = self.Spa.tk_board_day()
        self.assertEqual(board['today'], str(self.env['tk.resort.property']._tk_default_property().business_date))
        self.assertEqual(board['day'], board['today'])
        self.assertEqual(self.Spa.tk_board_day('2027-03-04')['day'], '2027-03-04')

    def test_a_day_runs_midnight_to_midnight_where_the_spa_is(self):
        """00:30 in Dubai is still 2027-02-28 in UTC; 23:30 in Dubai is 19:30 UTC; 00:30 the next day is not."""
        early = self.spa(0, start=self.at(0, 30))
        late = self.spa(0, start=self.at(23, 30), room=self.orchid, therapist=self.ben)
        next_day = self.spa(0, start=self.at(0, 30, days=1))
        records = self.day_records(self.Spa)
        self.assertIn(early, records)
        self.assertIn(late, records)
        self.assertNotIn(next_day, records)
        self.assertIn(next_day, self.day_records(self.Spa, self.board_date + timedelta(days=1)))

    # ------------------------------------------------------------------ the spa

    def test_spa_strip(self):
        stay = self.in_house()
        done = self.spa(10, reservation_id=stay.id)
        done.action_done()
        self.spa(12)
        self.spa(15).action_no_show()
        self.spa(17).action_cancel()
        summary = self.Spa.tk_board_summary(self.Spa.tk_board_day(str(self.board_date))['domain'], str(self.board_date))
        self.assertEqual({state['key']: state['count'] for state in summary['states']},
                         {'confirmed': 1, 'done': 1, 'no_show': 1, 'cancelled': 1})
        self.assertEqual((summary['ring']['value'], summary['ring']['total']), (1, 3))
        facts = [fact['text'] for fact in summary['facts']]
        self.assertIn('3 guests', facts)
        self.assertTrue(any('charged to stays' in fact for fact in facts), facts)
        rooms = {item['name']: item for group in summary['groups'] if group['key'] == 'rooms' for item in group['items']}
        # Lotus: 10:00-11:15 done, 12:00-13:15 booked (45 minutes between: too short for a massage), the no-show
        # and the cancelled leave it free
        self.assertEqual(rooms['Lotus Board']['sub'], 'Free 09:00–10:00, 13:15–20:00')
        self.assertEqual(rooms['Orchid Board']['sub'], 'Free 09:00–20:00')
        self.assertEqual(rooms['Orchid Board']['tone'], 'free')
        therapists = [group for group in summary['groups'] if group['key'] == 'therapists'][0]['items']
        self.assertEqual([(t['name'], t['sub']) for t in therapists], [('Ana Board', '3 treatments · 3 h')])
        self.assertTrue(summary['book'], "the admin books")

    def test_a_full_room_and_a_short_gap(self):
        """A gap shorter than the shortest treatment is not free time."""
        self.massage.buffer = 0
        for hour in range(9, 20):
            self.spa(hour)
        self.assertEqual(self.Spa._tk_room_gaps(self.lotus, self.board_date, self.day_records(self.Spa)), [])
        self.Spa.search([('room_id', '=', self.lotus.id), ('start', '=', self.at(14))]).action_cancel()
        self.assertEqual(self.Spa._tk_room_gaps(self.lotus, self.board_date, self.day_records(self.Spa).filtered(
            lambda b: b.state == 'confirmed')), ['14:00–15:00'])

    def test_who_may_book_from_the_strip(self):
        domain = self.Spa.tk_board_day(str(self.board_date))['domain']
        self.assertTrue(self.Spa.with_user(self.user_activities).tk_board_summary(domain, str(self.board_date))['book'])
        self.assertTrue(self.Spa.with_user(self.user_front_desk).tk_board_summary(domain, str(self.board_date))['book'])
        summary = self.Spa.with_user(self.user_resort).tk_board_summary(domain, str(self.board_date))
        self.assertFalse(summary['book'], "a resort user only reads the spa")

    def test_book_a_treatment_starts_at_the_opening(self):
        """Another day than today: the spa's opening (9:00 in Dubai)."""
        self.property.sequence = -100     # the user's property
        self.assertEqual(self.Spa._tk_next_start(self.board_date), self.at(9))

    def test_every_room_is_a_column(self):
        self.spa(10)
        groups = self.Spa.with_context(read_group_expand=True).web_read_group(
            self.Spa.tk_board_day(str(self.board_date))['domain'], ['room_id'], ['__count'])['groups']
        counts = {group['room_id'][1]: group['__count'] for group in groups}
        self.assertEqual(counts['Lotus Board'], 1)
        self.assertEqual(counts['Orchid Board'], 0, "a free room is a column to book into")

    def test_a_therapist_and_a_room_fill_in(self):
        self.guest.tk_spa_therapist_gender = 'male'
        self.spa(10, therapist=self.ben)
        form = Form(self.Spa)
        form.partner_id = self.guest
        form.treatment_id = self.massage
        form.start = self.at(14)
        self.assertEqual((form.therapist_id, form.room_id), (self.ben, self.lotus), "the guest asked for a man")
        form.start = self.at(10)
        self.assertEqual(form.therapist_id, self.ben, "already chosen, kept")
        form.therapist_id = self.env['hr.employee']
        form.room_id = self.env['tk.resort.spa.room']
        form.start = self.at(10, 15)
        self.assertFalse(form.therapist_id, "Ben is busy then and the guest asked for a man")
        form.therapist_gender = False
        form.start = self.at(10, 30)
        self.assertEqual((form.therapist_id, form.room_id), (self.ana, self.orchid), "Lotus is taken then")
        booking = form.save()
        self.assertEqual(booking.state, 'confirmed')

    def test_the_unit_shows_on_the_card(self):
        stay = self.in_house()
        booking = self.spa(10, reservation_id=stay.id)
        self.assertEqual(booking.unit_names, stay.unit_names)
        self.assertTrue(booking.unit_names)

    # ------------------------------------------------------------------ activities

    def test_sessions_strip(self):
        stay = self.in_house()
        session = self.Session.create({'activity_id': self.snorkel.id, 'start': self.at(9),
                                       'guide_ids': [(6, 0, self.guide.ids)]})
        later = self.Session.create({'activity_id': self.snorkel.id, 'start': self.at(15)})
        self.Session.create({'activity_id': self.snorkel.id, 'start': self.at(9, days=1)})
        self.ActivityBooking.create({'session_id': session.id, 'partner_id': self.guest.id, 'adults': 2,
                                     'children': 1, 'reservation_id': stay.id})
        later.write({'weather_alert': True, 'weather_summary': 'Wind 14 m/s'})
        summary = self.Session.tk_board_summary(self.Session.tk_board_day(str(self.board_date))['domain'], str(self.board_date))
        self.assertEqual((summary['ring']['value'], summary['ring']['total']), (3, 12))
        self.assertEqual({state['key']: state['count'] for state in summary['states']},
                         {'scheduled': 2, 'done': 0, 'cancelled': 0})
        facts = [fact['text'] for fact in summary['facts']]
        self.assertEqual(facts, ['9 seats free', '3 guests to welcome', '1 waiver to sign', '1 weather alert'])
        guides = summary['groups'][0]['items']
        self.assertEqual([(g['name'], g['sub']) for g in guides], [('Kai Board', '1 session · 09:00')])
        self.assertFalse(summary['book'], "sessions are booked from their cards")

    def test_book_from_a_session_card(self):
        session = self.Session.create({'activity_id': self.snorkel.id, 'start': self.at(9)})
        action = session.with_user(self.user_activities).action_tk_book()
        self.assertEqual((action['res_model'], action['target']), ('tk.resort.activity.booking', 'new'))
        form = Form(self.ActivityBooking.with_user(self.user_activities).with_context(action['context']))
        form.partner_id = self.guest
        form.adults = 2
        booking = form.save()
        self.assertEqual((booking.session_id, session.seats_left), (session, 4))

    def test_bookings_strip(self):
        stay = self.in_house()
        session = self.Session.create({'activity_id': self.snorkel.id, 'start': self.at(9)})
        signed = self.ActivityBooking.create({'session_id': session.id, 'partner_id': self.guest.id, 'adults': 2,
                                              'reservation_id': stay.id, 'waiver_signature': 'iVBORw0KGgo=',
                                              'waiver_signed_by': 'Ines Duarte'})
        signed.action_attended()
        self.ActivityBooking.create({'session_id': session.id, 'partner_id': self.guest.id, 'adults': 0,
                                     'children': 1})
        domain = self.ActivityBooking.tk_board_day(str(self.board_date))['domain']
        summary = self.ActivityBooking.tk_board_summary(domain, str(self.board_date))
        self.assertEqual((summary['ring']['value'], summary['ring']['total']), (1, 2))
        self.assertEqual({state['key']: state['count'] for state in summary['states']},
                         {'confirmed': 1, 'attended': 1, 'no_show': 0, 'cancelled': 0})
        self.assertEqual([fact['text'] for fact in summary['facts']],
                         ['3 participants', '1 waiver to sign', '1 on a room bill'])
        self.assertTrue(summary['book'])
        self.assertFalse(self.ActivityBooking.with_user(self.user_resort).tk_board_summary(domain)['book'])

    def test_an_activity_booking_is_named(self):
        session = self.Session.create({'activity_id': self.snorkel.id, 'start': self.at(9)})
        booking = self.ActivityBooking.create({'session_id': session.id, 'partner_id': self.guest.id})
        self.assertEqual(booking.display_name, 'Board Snorkel · Ines Duarte')

    def test_every_role_reads_the_boards(self):
        self.spa(10, therapist=self.ben)
        self.Session.create({'activity_id': self.snorkel.id, 'start': self.at(9), 'guide_ids': [(6, 0, self.guide.ids)]})
        for user in (self.user_resort, self.user_front_desk, self.user_activities, self.user_manager):
            for Model in (self.Spa, self.Session, self.ActivityBooking):
                with self.subTest(user=user.login, model=Model._name):
                    Model = Model.with_user(user)
                    board = Model.tk_board_day(str(self.board_date))
                    self.assertTrue(Model.tk_board_summary(board['domain'], board['day'])['states'])
