# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, api, fields, models
from odoo.exceptions import UserError

from .tk_resort_folio import ROUTED


class TkResortReservation(models.Model):
    """Reservations and their folios: routing of postings, nights, fees and no-shows."""
    _inherit = 'tk.resort.reservation'

    folio_ids = fields.One2many('tk.resort.folio', 'reservation_id', string='Folios')
    folio_count = fields.Integer(compute='_compute_folio_totals')
    amount_posted = fields.Monetary(string='Posted', compute='_compute_folio_totals',
                                    help="Everything posted on the folios so far, taxes included.")
    balance = fields.Monetary(compute='_compute_folio_totals', help="Still to pay, on all folios.")

    @api.depends('folio_ids.amount_total', 'folio_ids.balance')
    def _compute_folio_totals(self):
        for reservation in self:
            reservation.folio_count = len(reservation.folio_ids)
            reservation.amount_posted = sum(reservation.folio_ids.mapped('amount_total'))
            reservation.balance = sum(reservation.folio_ids.mapped('balance'))

    @api.ondelete(at_uninstall=False)
    def _unlink_without_postings(self):
        if self.folio_ids.line_ids or self.folio_ids.invoice_ids:
            raise UserError(self.env._("A reservation with postings or invoices cannot be deleted."))

    # ------------------------------------------------------------------ routing

    def _tk_main_folio(self):
        self.ensure_one()
        folio = self.folio_ids.filtered(lambda folio: folio.is_main and folio.state == 'open')[:1]
        if not folio:
            folio = self.env['tk.resort.folio'].create({
                'reservation_id': self.id, 'partner_id': self.partner_id.id, 'is_main': True, 'sequence': 1,
            })
        return folio

    def _tk_folio_for(self, source):
        """The folio a posting goes to: the open folio that pays this kind of posting, else the main folio."""
        self.ensure_one()
        flag = ROUTED.get(source)
        folio = self.folio_ids.filtered(
            lambda folio: flag and folio[flag] and folio.state == 'open' and not folio.is_main)[:1] if flag else False
        return folio or self._tk_main_folio()

    def _tk_assert_open_folio(self, folio):
        if folio.state == 'closed':
            raise UserError(self.env._("%(folio)s is closed (invoiced): issue a credit note on its invoice instead.",
                                       folio=folio.name))

    def _tk_post(self, source, product, name, price_unit, quantity=1.0, night_date=False, line=False,
                 tourist_tax=False, account=False, outlet=False, origin=False):
        """One posting on the folio that pays this source. With `account`, a charge already accounted elsewhere
        (with its taxes): no taxes again, invoiced to that transfer account."""
        return self.env['tk.resort.folio.line'].create(self._tk_post_vals(
            source, product, name, price_unit, quantity=quantity, night_date=night_date, line=line,
            tourist_tax=tourist_tax, account=account, outlet=outlet, origin=origin))

    @api.model
    def _tk_post_many(self, postings):
        """Many postings at once, [(reservation, _tk_post arguments)]: one create (the night audit's budget)."""
        if not postings:
            return self.env['tk.resort.folio.line']
        return self.env['tk.resort.folio.line'].create([stay._tk_post_vals(**kwargs) for stay, kwargs in postings])

    def _tk_post_vals(self, source, product, name, price_unit, quantity=1.0, night_date=False, line=False,
                      tourist_tax=False, account=False, outlet=False, origin=False):
        self.ensure_one()
        vals = {
            'folio_id': self._tk_folio_for(source).id,
            'source': source, 'product_id': product.id, 'name': name, 'price_unit': price_unit,
            'quantity': quantity, 'night_date': night_date, 'reservation_line_id': line.id if line else False,
            'tourist_tax_id': tourist_tax.id if tourist_tax else False,
            'outlet_id': outlet.id if outlet else False, 'origin': origin,
        }
        if account:
            vals.update(account_id=account.id, tax_ids=[Command.clear()])
        return vals

    # ------------------------------------------------------------------ what a stay covers

    def _tk_cover(self, items, outlet=False):
        """Hook: how much of each item the stay covers today (all-inclusive, board…), without recording it.
        `items`: [{'product': product.product, 'quantity': float, 'price_unit': float}]; returns the covered
        quantity of each item, in order. Here: nothing."""
        return [0.0 for _item in items]

    def _tk_consume(self, items, origin, outlet=False):
        """Hook: record what the stay covered (`items` as for `_tk_cover`, with the covered quantities), at the
        outlet named `outlet`, for the document `origin`. Here: nothing to record."""
        return True

    # ------------------------------------------------------------------ nights

    def _tk_post_night(self, line, night):
        """Post one night of a unit, accommodation and tourist tax, once (a second call posts nothing)."""
        self.ensure_one()
        return self._tk_post_many([(self, kwargs) for kwargs in self._tk_night_postings(line, night)])

    def _tk_night_postings(self, line, night, posted=None):
        """What posting this night still needs: [_tk_post arguments]. `posted`: the room and tourist tax lines of
        the night already on the folios (searched when not given)."""
        self.ensure_one()
        if posted is None:
            posted = self.env['tk.resort.folio.line'].search([
                ('reservation_line_id', '=', line.id), ('night_date', '=', night),
                ('source', 'in', ('room', 'tourist_tax'))])
        created = []
        frozen = line.night_ids.filtered(lambda n: n.date == night)[:1]
        nights = [(n.date, n._tk_room_share()) for n in line.night_ids.sorted('date')]
        if frozen:
            amount, services_amount = frozen.amount, frozen.services_amount
        else:
            quote = self.env['tk.resort.pricing']._tk_quote(line.rate_plan_id, line.unit_type_id, night,
                                                            fields.Date.add(night, days=1), line.adults, line.children)
            amount, services_amount = quote['room_total'], quote['services_total']
            nights.append((night, amount - services_amount))
        if not posted.filtered(lambda p: p.source == 'room'):
            services = self._tk_night_services(line, night, services_amount) if services_amount else []
            unit = line.unit_id.name or line.unit_type_id.name
            created.append(dict(source='room', product=line.unit_type_id._tk_product(),
                                name=self.env._("%(type)s %(unit)s", type=line.unit_type_id.name, unit=unit),
                                price_unit=amount - sum(service['amount'] for service in services), night_date=night,
                                line=line))
            for service in services:
                created.append(dict(source='package', product=service['product'], name=service['name'],
                                    price_unit=service['amount'], night_date=night, line=line))
        breakdown = self.env['tk.resort.tourist.tax']._tk_breakdown(line.unit_type_id, sorted(nights), line.adults,
                                                                     line.children)
        for tax, per_night in breakdown.items():
            value = per_night.get(night)
            if value and not posted.filtered(lambda p: p.source == 'tourist_tax' and p.tourist_tax_id == tax):
                created.append(dict(source='tourist_tax', product=tax._tk_product(), name=tax.name, price_unit=value,
                                    night_date=night, line=line, tourist_tax=tax))
        return created

    def _tk_night_services(self, line, night, services_amount):
        """Hook: the services sold with this night, [{'product', 'name', 'amount'}] summing to `services_amount`,
        each posted to its own product (income account, taxes). Here: none, the whole night is accommodation."""
        return []

    def _tk_post_unposted_nights(self, until=None):
        """Nights of in-house units not posted yet (an audit skipped, an early departure), up to `until`."""
        for reservation in self:
            for line in reservation.line_ids:
                last = min(line.date_to, until) if until else line.date_to
                night = line.date_from
                while night < last:
                    reservation._tk_post_night(line, night)
                    night = fields.Date.add(night, days=1)

    # ------------------------------------------------------------------ fees

    def _tk_fee_product(self):
        company = self.company_id or self.env.company
        if not company.tk_resort_fee_product_id:
            company.sudo().tk_resort_fee_product_id = self.env['product.product'].sudo().create({
                'name': self.env._("Cancellation and No-show Fee"), 'type': 'service', 'sale_ok': True,
                'purchase_ok': False, 'company_id': company.id,
            })
        return company.tk_resort_fee_product_id

    def _tk_cancel(self, reason=False, fee=None):
        res = super()._tk_cancel(reason=reason, fee=fee)
        # the policy's fee, posted for whoever cancels (a revenue manager has no folio rights)
        for reservation in self.filtered(lambda r: not r.currency_id.is_zero(r.cancel_fee)):
            reservation.sudo()._tk_post('fee', reservation._tk_fee_product(),
                                 self.env._("Cancellation fee (%(policy)s)", policy=reservation.cancel_policy_id.name),
                                 reservation.cancel_fee)
        return res

    def _tk_no_show(self):
        """The guest did not come: no-show, the policy's no-show fee posted, the units free again."""
        for reservation in self:
            fee = reservation._tk_cancel_fee(no_show=True)
            reservation.write({'state': 'no_show', 'cancel_fee': fee, 'hold_until': False,
                               'cancel_reason': self.env._("No-show"), 'cancelled_on': fields.Datetime.now()})
            if not reservation.currency_id.is_zero(fee):
                reservation._tk_post('fee', reservation._tk_fee_product(),
                                     self.env._("No-show fee (%(policy)s)", policy=reservation.cancel_policy_id.name),
                                     fee)
            reservation.message_post(body=self.env._("No-show: the guest did not arrive on %(date)s.",
                                                     date=reservation.date_from))

    # ------------------------------------------------------------------ actions

    def action_open_folios(self):
        """The stay's folios; with one folio, that folio's form (one click less at the desk)."""
        self.ensure_one()
        if len(self.folio_ids) == 1:
            return {
                'type': 'ir.actions.act_window', 'res_model': 'tk.resort.folio', 'view_mode': 'form',
                'res_id': self.folio_ids.id,
            }
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Folios"), 'res_model': 'tk.resort.folio',
            'view_mode': 'list,form', 'domain': [('reservation_id', '=', self.id)],
            'context': {'default_reservation_id': self.id, 'default_partner_id': self.partner_id.id},
        }

    def action_open_main_folio(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'res_model': 'tk.resort.folio', 'view_mode': 'form',
            'res_id': self._tk_main_folio().id,
        }

    @api.model
    def _tk_demo_folios(self):
        """Demo data: stays that are over are posted, invoiced and paid; stays in house have their nights so far
        and a few extras; some arrivals have a deposit; a travel agent pays one room."""
        prop = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not prop:
            return
        company = prop.company_id
        Journal = self.env['account.journal']
        bank = Journal.search([('type', '=', 'bank'), ('company_id', '=', company.id)], limit=1)
        cash = Journal.search([('type', '=', 'cash'), ('company_id', '=', company.id)], limit=1) or bank
        if not bank:
            return   # no chart of accounts: nothing to post
        reservations = self.search([('property_id', 'in', [prop.id, self.env.ref('tk_resort.property_crl').id])],
                                   order='date_from, id')
        extras = [self.env.ref('tk_resort.product_minibar'), self.env.ref('tk_resort.product_laundry')]
        for index, reservation in enumerate(reservations.filtered(lambda r: r.state == 'checked_out')):
            reservation._tk_post_unposted_nights()
            if index % 2 == 0:
                product = extras[index % 2]
                reservation._tk_post('extra', product, product.name, product.lst_price, quantity=2)
            reservation.folio_ids._tk_invoice()
            for folio in reservation.folio_ids:
                folio._tk_register_payment(cash if index % 3 else bank)
        for index, reservation in enumerate(reservations.filtered(lambda r: r.state == 'checked_in')):
            reservation._tk_post_unposted_nights(until=reservation.property_id.business_date)
            product = extras[index % 2]
            reservation._tk_post('extra', product, product.name, product.lst_price)
        upcoming = reservations.filtered(lambda r: r.state == 'confirmed' and r.date_from > r.property_id.business_date)
        for index, reservation in enumerate(upcoming[:4]):
            folio = reservation._tk_main_folio()
            folio._tk_create_deposit_invoice(reservation.currency_id.round(reservation.amount_total * 0.3))
            if index < 3:
                folio._tk_register_payment(bank)    # the fourth waits for the guest to pay online
        agent_stay = upcoming[4:5]
        if agent_stay:
            self.env['tk.resort.folio'].create({
                'reservation_id': agent_stay.id, 'partner_id': self.env.ref('tk_resort.partner_agent_blue_horizon').id,
                'pays_room': True, 'sequence': 2,
            })
            agent_stay.message_post(body=self.env._("Blue Horizon Travel pays the room; the guest pays the rest."))
