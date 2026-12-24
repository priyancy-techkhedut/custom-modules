# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Finance branch: balances in house and after departure, the arrivals secured by deposits,
the city ledger by age and the days to collect, commissions and fees, the rows needing attention, the roles (the
city ledger only with the Invoicing rights), the empty states; then the screen in a browser (accessibility audits
in light and dark)."""
from odoo import Command
from odoo.tests import new_test_user, tagged

from .common import TkResortFolioCase
from .control_room_common import ControlRoomUiCase, console, open_spec


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomFinance(TkResortFolioCase):

    def branch(self, data):
        return next(b for b in data['branches'] if b['key'] == 'finance')

    def signals(self, data):
        return {signal['key']: signal for signal in self.branch(data)['signals']}

    def make_money(self):
        """On 1 March: A in house one night (owes 660), B three nights (owes 110), C one night, invoiced and left
        unpaid (an agent's guest), D billed to Coral Tours (direct billing). Then the business date moves to 2
        March: A leaves today. Ahead: E (deposit 60 paid), F non-refundable with no deposit, G free to cancel; L
        cancelled with its fee."""
        self.agent_bh = self.env['res.partner'].create({'name': 'Blue Horizon', 'is_company': True, 'tk_is_agent': True,
                                                        'tk_commission': 10})
        self.stay_a = self.in_house(unit=self.room_1, nights=1)
        self.stay_a._tk_post('extra', self.minibar, 'Minibar', 600)
        self.stay_b = self.in_house(unit=self.room_2, nights=3)
        self.stay_b._tk_post('extra', self.minibar, 'Minibar', 100)
        self.stay_c = self.in_house(unit=self.villa, nights=1, agent_id=self.agent_bh.id)
        self.stay_c._tk_post('extra', self.minibar, 'Champagne', 1000)
        self.stay_c._tk_check_out()
        self.stay_d = self.in_house(unit=self.room_3, nights=1)
        self.stay_d._tk_main_folio().partner_id = self.agent
        self.stay_d._tk_post('extra', self.minibar, 'Meeting room', 200)
        self.stay_d._tk_check_out({self.stay_d._tk_main_folio().id: ('ledger', None)})
        self.property.business_date = self.day(1)
        self.today = self.day(1)
        self.stay_e = self.book(start=2, nights=2)
        folio = self.stay_e._tk_main_folio()
        folio._tk_create_deposit_invoice(60)
        folio._tk_register_payment(self.bank)
        self.stay_f = self.book(start=3, nights=2, plan=self.nr)
        self.stay_g = self.book(start=6, nights=1)
        self.stay_l = self.book(start=20, nights=2, plan=self.nr)
        self.stay_l._tk_cancel()
        self.invoice_c = self.stay_c.folio_ids.invoice_ids
        self.invoice_d = self.stay_d.folio_ids.invoice_ids
        # both invoiced on 1 March (the business date, whatever day the test runs); C's is 75 days past due
        self.env.flush_all()
        for invoice, due in ((self.invoice_c, self.day(-75)), (self.invoice_d, self.day(-1))):
            self.env.cr.execute("UPDATE account_move SET invoice_date = %s, invoice_date_due = %s WHERE id = %s",
                                [self.day(-1), due, invoice.id])
        self.env['account.move'].invalidate_model(['invoice_date', 'invoice_date_due'])

    def test_signals_rows_and_figures(self):
        self.make_money()
        data = console(self.env, 'finance', self.property)
        self.assertEqual(data['branch'], 'finance')
        owed_c, owed_d = self.invoice_c.amount_residual, self.invoice_d.amount_residual
        self.assertTrue(owed_c > 1000 and owed_d > 200, "both invoices left open")
        # signals: the city ledger over 60 days, arrivals secured, days to collect
        signals = self.signals(data)
        self.assertEqual(list(signals), ['ledger60', 'deposit', 'dso'])
        share = 100.0 * owed_c / (owed_c + owed_d)
        self.assertAlmostEqual(signals['ledger60']['value'], share)
        self.assertEqual(signals['ledger60']['state'], 'bad', "over 35% of the ledger is older than 60 days")
        value = sum((self.stay_e | self.stay_f | self.stay_g).mapped('amount_total'))
        self.assertAlmostEqual(signals['deposit']['value'], 100.0 * 60 / value)
        self.assertEqual(signals['deposit']['state'], 'bad')
        self.assertEqual(signals['dso']['value'], 90.0, "everything billed in the last 90 days is still open")
        self.assertEqual(signals['dso']['text'], '90 days', "a no-break space before the unit")
        self.assertEqual(self.branch(data)['badge'], 3)
        # rows (by what they open)
        rows = {(row['open']['res_model'], row['open']['res_id']): row for row in data['queue']}
        leaving = rows['tk.resort.reservation', self.stay_a.id]
        self.assertEqual(leaving['title'], 'Ines Duarte leaves today')
        self.assertEqual((leaving['sev'], leaving['kind'], leaving['open']),
                         ('warn', 'money', {'res_model': 'tk.resort.reservation', 'res_id': self.stay_a.id}))
        self.assertIn(f'{round(self.stay_a.balance):,}', leaving['impact'])
        folio_c = self.stay_c.folio_ids
        self.assertNotIn(('tk.resort.folio', folio_c.id), rows, "one row per debt: its invoice is past 60 days")
        self.assertNotIn(('tk.resort.folio', self.stay_d.folio_ids.id), rows, "direct billing waits on the ledger")
        cancelled = rows['tk.resort.folio', self.stay_l.folio_ids.id]
        self.assertEqual((cancelled['sev'], cancelled['title']), ('note', 'Ines Duarte'),
                         "a cancellation fee under 500 still owed")
        self.assertIn('cancelled', cancelled['sub'])
        no_deposit = [row for row in data['queue'] if row['why'] == 'No deposit inside the non-refundable window']
        self.assertEqual([row['open']['res_id'] for row in no_deposit], [self.stay_f.id],
                         "E paid a deposit, G can still cancel for free")
        self.assertEqual((no_deposit[0]['title'], no_deposit[0]['clock']), ('Ines Duarte', 'non-refundable rate'))
        ledger = rows['account.move', self.invoice_c.id]
        self.assertEqual((ledger['sev'], ledger['why'], ledger['clock'], ledger['sub']),
                         ('bad', 'City ledger 61–90 days', '75\u00a0days overdue',
                          f'{self.invoice_c.name}, folio invoice'))
        self.assertEqual(data['queue'][0]['sev'], 'bad', "act now first")
        # the figures
        payload = data['payload']
        tiles = {tile['key']: tile for tile in payload['tiles']}
        self.assertEqual(list(tiles), ['inhouse', 'ledger60', 'deposit', 'dso'])
        owed_a, owed_b = self.stay_a.balance, self.stay_b.balance
        self.assertIn(f'{round(owed_a + owed_b):,}', tiles['inhouse']['value'])
        self.assertEqual(tiles['inhouse']['chip']['text'], '2 stays')
        self.assertIn("owed by today's departures", tiles['inhouse']['sub'])
        self.assertEqual(tiles['deposit']['sub'], '1 stay with no deposit after free cancellation')
        card = payload['ledger']
        self.assertEqual([part['value'] for part in card['parts']], [round(owed_d, 2), 0.0, round(owed_c, 2), 0.0])
        self.assertEqual([debtor['name'] for debtor in card['debtors']], ['Ines Duarte', 'Coral Tours'])
        self.assertEqual(card['debtors'][0]['color'], 'coralSoft', "oldest over 60 days")
        self.assertIn('**Ines Duarte**', card['insight']['text'])
        action = open_spec(self.env, card['open'])
        self.assertEqual(set(self.env['account.move'].search(action['domain']).ids),
                         {self.invoice_c.id, self.invoice_d.id}, "the city ledger of this property, deposits left out")
        deposit = payload['deposit']
        self.assertEqual(deposit['state'], 'bad')
        rows_kv = {row['label']: row['value'] for row in deposit['rows']}
        self.assertTrue(rows_kv['No deposit, past free cancellation'].startswith('1 · '))
        days = {day['date']: day for day in deposit['days']}
        self.assertEqual(len(days), 7)
        self.assertEqual(days[str(self.day(2))]['value'], round(100.0 * 60 / self.stay_e.amount_total, 1))
        self.assertIsNone(days[str(self.day(5))]['value'], "no arrival that day")
        fees = payload['fees']
        minis = {mini['label']: mini['value'] for mini in fees['minis']}
        self.assertEqual(self.stay_c.commission_state, 'due')
        self.assertIn(f'{round(self.stay_c.commission_amount):,}', minis['agent commission to bill (1 agent)'],
                      "10% of C's room")
        self.assertEqual(minis['of lost room revenue recovered by fees'], '100%', "non-refundable: the whole stay")
        self.assertEqual(minis['no-shows (90 days)'], '0.0%')
        self.assertEqual(fees['insight']['state'], 'note', "nothing to compare in the 90 days before")
        self.assertEqual([link['label'] for link in fees['links']],
                         ['Commissions to bill', 'Cancellations and no-shows'])
        # the head's buttons
        self.assertEqual([a['label'] for a in data['actions']][:2], ['Folios', 'City ledger'])
        # C's invoice due 5 days ago: no ledger row; the guest left and the folio is not paid
        self.env.flush_all()
        self.env.cr.execute("UPDATE account_move SET invoice_date_due = %s WHERE id = %s",
                            [self.day(-5), self.invoice_c.id])
        self.env['account.move'].invalidate_model(['invoice_date_due'])
        rows = {(row['open']['res_model'], row['open']['res_id']): row
                for row in console(self.env, 'finance', self.property)['queue']}
        gone = rows['tk.resort.folio', folio_c.id]
        self.assertEqual(gone['sev'], 'bad', "the guest left, the folio is not paid: over 1,000 is act now")
        self.assertEqual(gone['why'], 'Guest gone, folio not paid, no direct billing')
        self.assertNotIn(('account.move', self.invoice_c.id), rows)

    def opened(self, spec):
        """(model, records) a click on a figure opens, through the console's own route."""
        action = open_spec(self.env, spec)
        return action['res_model'], self.env[action['res_model']].search(action['domain'])

    def test_a_click_opens_the_records_behind_each_figure(self):
        """Every tile, part, row, ring, day and mini figure opens exactly the records it is made of."""
        self.make_money()
        payload = console(self.env, 'finance', self.property)['payload']
        Move, Stay = self.env['account.move'], self.env['tk.resort.reservation']
        tiles = {tile['key']: tile for tile in payload['tiles']}
        for tile in payload['tiles']:
            self.assertTrue(tile['open'], f"{tile['label']} has a value: it opens its records")
        # owed in house: the folios still to pay of the stays in house (A and B), as many as the chip's stays
        model, folios = self.opened(tiles['inhouse']['open'])
        self.assertEqual((model, folios), ('tk.resort.folio', (self.stay_a | self.stay_b).folio_ids))
        self.assertEqual(len(tiles['inhouse']['open']['ids']), 2, "the chip: 2 stays")
        self.assertEqual(sum(folios.mapped('balance')), self.stay_a.balance + self.stay_b.balance)
        # the city ledger: over 60 days, C's invoice; days to collect: everything open
        self.assertEqual(self.opened(tiles['ledger60']['open']), ('account.move', self.invoice_c))
        self.assertEqual(self.opened(tiles['dso']['open']), ('account.move', self.invoice_c | self.invoice_d))
        self.assertEqual(tiles['dso']['open']['xmlid'], 'tk_resort.tk_resort_city_ledger_action')
        # arrivals secured: the arrivals of the next 7 days (E, F, G; L is cancelled)
        week = self.stay_e | self.stay_f | self.stay_g
        self.assertEqual(self.opened(tiles['deposit']['open']), ('tk.resort.reservation', week))
        # the city ledger's ages and debtors
        card = payload['ledger']
        self.assertEqual([part['open'] and Move.browse(part['open']['ids']) for part in card['parts']],
                         [self.invoice_d, False, self.invoice_c, False], "an empty age opens nothing")
        self.assertEqual({debtor['name']: Move.browse(debtor['open']['ids']) for debtor in card['debtors']},
                         {'Ines Duarte': self.invoice_c, 'Coral Tours': self.invoice_d})
        # the deposit ring, its lines and its days
        deposit = payload['deposit']
        self.assertEqual(Stay.browse(deposit['ring']['ids']), week)
        lines = {row['label']: row['open'] for row in deposit['rows']}
        self.assertEqual(Stay.browse(lines['Stay value']['ids']), week)
        self.assertEqual(Stay.browse(lines['Deposits paid']['ids']), self.stay_e)
        self.assertEqual(Stay.browse(lines['No deposit, past free cancellation']['ids']), self.stay_f)
        days = {day['date']: day['open'] for day in deposit['days']}
        self.assertEqual(self.opened(days[str(self.day(2))]), ('tk.resort.reservation', self.stay_e))
        self.assertEqual(Stay.browse(days[str(self.day(6))]['ids']), self.stay_g)
        self.assertFalse(days[str(self.day(5))], "no arrival that day: nothing to open")
        # commissions and fees
        fees = payload['fees']
        minis = {mini['label']: mini['open'] for mini in fees['minis']}
        commission = minis['agent commission to bill (1 agent)']
        self.assertEqual((commission['xmlid'], Stay.browse(commission['ids'])),
                         ('tk_resort.tk_resort_commission_action', self.stay_c))
        self.assertEqual(Stay.browse(minis['of lost room revenue recovered by fees']['ids']), self.stay_l)
        self.assertFalse(minis['no-shows (90 days)'], "0% no-shows: nothing behind it")
        links = {link['label']: link['open'] for link in fees['links']}
        self.assertEqual(self.opened(links['Commissions to bill']), ('tk.resort.reservation', self.stay_c))
        self.assertEqual(Stay.browse(links['Cancellations and no-shows']['ids']), self.stay_l)
        # one form when one record: the open of C's invoice alone
        self.assertEqual(open_spec(self.env, tiles['ledger60']['open'])['res_id'], self.invoice_c.id)

    def test_spend_beyond_the_room(self):
        """8 weeks of closed nights: spend beyond the room per night sold, against the mean of the 7 weeks before."""
        stays = [self.book(start=7 * week, nights=1, unit=self.room_1) for week in range(8)]
        Line = self.env['tk.resort.folio.line']
        for week, stay in enumerate(stays):
            stay._tk_post('extra', self.minibar, 'Minibar', 100 if week < 7 else 160).date = self.day(7 * week)
            stay._tk_post('outlet', self.minibar, 'Bar', 20).date = self.day(7 * week)
        self.assertEqual(len(Line.search([('property_id', '=', self.property.id)])), 16)
        self.property.business_date = self.day(56)
        spend = console(self.env, 'finance', self.property)['payload']['spend']
        self.assertFalse(spend['empty'])
        self.assertEqual(spend['totals'], [120.0] * 7 + [180.0], "one night sold each week")
        self.assertEqual(spend['mean'], 120.0)
        self.assertEqual(spend['series']['outlet'], [20.0] * 8)
        self.assertEqual(spend['insight']['state'], 'good', "+50% on the mean")
        self.assertIn('+50%', spend['insight']['text'])
        self.assertIn('Extras and fees', spend['insight']['text'], "the biggest move")
        # a week of the chart opens the folios of that week's postings beyond the room
        self.assertEqual(len(spend['opens']), len(spend['labels']))
        for week, stay in enumerate(stays):
            action = open_spec(self.env, spend['opens'][week])
            self.assertEqual(self.env[action['res_model']].search(action['domain']), stay.folio_ids)

    def test_empty_states(self):
        data = console(self.env, 'finance', self.property)
        signals = self.signals(data)
        self.assertEqual({key: signal['state'] for key, signal in signals.items()},
                         {'ledger60': 'none', 'deposit': 'none', 'dso': 'none'}, "no data yet: out of the health")
        self.assertEqual(self.branch(data)['badge'], 0)
        payload = data['payload']
        self.assertTrue(payload['ledger']['empty'])
        self.assertTrue(payload['deposit']['empty'])
        self.assertTrue(payload['spend']['empty'])
        self.assertEqual(payload['tiles'][0]['value'], '—')
        self.assertFalse([tile for tile in payload['tiles'] if tile['open']], "no figure: nothing to open")
        self.assertEqual(data['queue'], [])

    def test_roles(self):
        def keys(user):
            return [b['key'] for b in console(self.env(user=user), prop=self.property)['branches']]
        self.assertIn('finance', keys(self.user_front_desk))
        self.assertIn('finance', keys(self.user_manager))
        self.assertNotIn('finance', keys(self.user_housekeeping))
        self.assertNotIn('finance', keys(self.user_resort))
        # the city ledger needs the Invoicing rights: a front desk without them sees the rest of the branch
        self.make_money()
        self.env.ref('tk_resort.group_tk_resort_front_desk').implied_ids = [
            Command.unlink(self.env.ref('account.group_account_invoice').id)]
        desk = new_test_user(self.env, login='tkr_fd_no_invoicing', groups='tk_resort.group_tk_resort_front_desk')
        self.assertFalse(desk.has_group('account.group_account_invoice'))
        data = console(self.env(user=desk), 'finance', self.property)
        self.assertEqual(list(self.signals(data)), ['deposit'])
        self.assertFalse(data['payload']['ledger'])
        self.assertEqual([tile['key'] for tile in data['payload']['tiles']],
                         ['inhouse', 'deposit', 'gone', 'commission'])
        tiles = {tile['key']: tile for tile in data['payload']['tiles']}
        gone = self.env['tk.resort.folio'].search(self.env['tk.resort.control.room']._tk_cr_fin_balances(
            self.property, self.env['tk.resort.control.room']._tk_cr_ctx(self.property))['gone_domain'])
        self.assertEqual(tiles['gone']['chip']['text'], f'{len(gone)} folios' if len(gone) > 1 else '1 folio')
        self.assertEqual(len(tiles['gone']['open']['ids']), len(gone), "as many folios as the chip says")
        self.assertEqual(set(tiles['gone']['open']['ids']), set(gone.ids))
        self.assertEqual(tiles['commission']['open']['ids'], self.stay_c.ids)
        self.assertNotIn('account.move', {tile['open']['model'] for tile in tiles.values() if tile['open']},
                         "no invoice opens without the Invoicing rights")
        self.assertFalse([row for row in data['queue'] if row['open'].get('res_model') == 'account.move'])
        self.assertTrue([row for row in data['queue'] if row['open'].get('res_model') == 'tk.resort.folio'],
                        "what guests who left still owe shows from the folios")
        self.assertNotIn('Deposits asked, not paid yet', {row['label'] for row in data['payload']['deposit']['rows']})

    def test_the_book_speaks_plain_words(self):
        """How the numbers are made names no model, field or module: plain words only."""
        book = [entry for entry in console(self.env, 'finance', self.property, book=True)['book']
                if entry['branch'] == 'finance']
        self.assertEqual({entry['key'] for entry in book}, {'inhouse_bal', 'ledger', 'deposit', 'dso', 'por', 'fees'})
        for entry in book:
            for text in (entry['formula'], entry['source'], entry['opens']):
                self.assertTrue(text)
                self.assertNotRegex(text, r'`|\b[a-z]+\.[a-z]+\.[a-z.]+\b|\b[a-z]+_[a-z_]+\b|tk_resort',
                                    f"{entry['key']}: {text}")


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomFinanceUi(ControlRoomUiCase):

    def test_finance_accessibility(self):
        self.audit_console('finance', 'light', ready="!!document.querySelector('.o_tk_cr .cr-finance-deposit')")

    def test_finance_dark_accessibility(self):
        self.audit_console('finance', 'dark', ready="!!document.querySelector('.o_tk_cr .cr-finance-deposit')")
