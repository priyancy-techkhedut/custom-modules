# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import format_date

SOURCES = [
    ('room', 'Accommodation'),
    ('package', 'Package'),
    ('tourist_tax', 'Tourist Tax'),
    ('outlet', 'Outlet'),
    ('extra', 'Extra'),
    ('fee', 'Fee'),
    ('adjustment', 'Correction'),
]
# what each folio flag takes; the main folio takes whatever no other folio takes. Services sold with the night
# (board, package) go with the room; charges from outlets (bar, restaurant) with the extras.
ROUTED = {'room': 'pays_room', 'package': 'pays_room', 'tourist_tax': 'pays_tourist_tax', 'outlet': 'pays_extras',
          'extra': 'pays_extras', 'fee': 'pays_extras'}


class TkResortFolio(models.Model):
    """A running bill of a reservation for one payer. Postings come in by night audit, at the desk or from
    the outlets; at check-out the folio becomes an invoice for its payer."""
    _name = 'tk.resort.folio'
    _description = 'Folio'
    _inherit = ['mail.thread']
    _order = 'reservation_id, sequence, id'
    _check_company_auto = True

    name = fields.Char(required=True, readonly=True, copy=False, default='/', index='trigram')
    sequence = fields.Integer(default=10)
    reservation_id = fields.Many2one('tk.resort.reservation', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='reservation_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='reservation_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='reservation_id.currency_id')
    partner_id = fields.Many2one('res.partner', string='Payer', required=True, tracking=True, index=True,
                                 compute='_compute_partner_id', store=True, readonly=False, precompute=True,
                                 help="Who pays this folio: the guest, a company, a travel agent…")
    is_main = fields.Boolean(string='Main Folio', readonly=True, copy=False,
                             help="Takes every posting no other folio of the reservation takes.")
    pays_room = fields.Boolean(string='Pays Accommodation', tracking=True)
    pays_tourist_tax = fields.Boolean(string='Pays Tourist Tax', tracking=True)
    pays_extras = fields.Boolean(string='Pays Extras and Fees', tracking=True)
    state = fields.Selection([('open', 'Open'), ('closed', 'Closed')], required=True, default='open', tracking=True,
                             copy=False, help="Closed: invoiced at check-out; new postings go to another folio.")
    line_ids = fields.One2many('tk.resort.folio.line', 'folio_id', string='Postings')
    invoice_ids = fields.One2many('account.move', 'tk_folio_id', string='Invoices', readonly=True)
    invoice_count = fields.Integer(compute='_compute_invoice_count', compute_sudo=True)
    amount_untaxed = fields.Monetary(compute='_compute_amounts', store=True)
    amount_tax = fields.Monetary(compute='_compute_amounts', store=True)
    amount_total = fields.Monetary(string='Charges', compute='_compute_amounts', store=True)
    amount_uninvoiced = fields.Monetary(string='Not Invoiced', compute='_compute_amounts', store=True)
    amount_deposit_paid = fields.Monetary(string='Deposits Paid', compute='_compute_paid', store=True)
    amount_invoice_paid = fields.Monetary(string='Invoices Paid', compute='_compute_paid', store=True)
    balance = fields.Monetary(compute='_compute_paid', store=True,
                              help="Still to pay: charges, minus paid deposits and paid invoices (never below zero).")

    @api.depends('reservation_id')
    def _compute_partner_id(self):
        """A folio added by hand is paid by the stay's guest until another payer is chosen."""
        for folio in self:
            if not folio.partner_id:
                folio.partner_id = folio.reservation_id.partner_id

    @api.depends('line_ids.price_subtotal', 'line_ids.price_total', 'line_ids.invoiced')
    def _compute_amounts(self):
        for folio in self:
            folio.amount_untaxed = sum(folio.line_ids.mapped('price_subtotal'))
            folio.amount_total = sum(folio.line_ids.mapped('price_total'))
            folio.amount_tax = folio.amount_total - folio.amount_untaxed
            folio.amount_uninvoiced = sum(folio.line_ids.filtered(lambda line: not line.invoiced).mapped('price_total'))

    @api.depends('amount_total', 'invoice_ids.state', 'invoice_ids.amount_total', 'invoice_ids.amount_residual',
                 'invoice_ids.tk_is_deposit', 'invoice_ids.move_type')
    def _compute_paid(self):
        for folio in self:
            posted = folio.invoice_ids.filtered(lambda move: move.state == 'posted')
            deposits = posted.filtered('tk_is_deposit')
            finals = posted - deposits
            # a credit note gives back: it counts against what was paid
            paid = lambda move: (move.amount_total - move.amount_residual) * (-1 if move.move_type == 'out_refund' else 1)
            folio.amount_deposit_paid = sum(paid(move) for move in deposits)
            folio.amount_invoice_paid = sum(paid(move) for move in finals)
            # what is still to pay: never below zero. A deposit paid before the nights are posted is not owed back
            # (it shows in Deposits Paid and pays the nights as they come; owner, 2026-10-27)
            folio.balance = max(folio.amount_total - folio.amount_deposit_paid - folio.amount_invoice_paid, 0.0)

    @api.depends('invoice_ids')
    def _compute_invoice_count(self):
        for folio in self:
            folio.invoice_count = len(folio.invoice_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                reservation = self.env['tk.resort.reservation'].browse(vals.get('reservation_id'))
                vals['name'] = self.env['ir.sequence'].with_company(reservation.company_id).next_by_code(
                    'tk.resort.folio') or '/'
            if not vals.get('partner_id') and vals.get('reservation_id'):
                vals['partner_id'] = self.env['tk.resort.reservation'].browse(vals['reservation_id']).partner_id.id
        return super().create(vals_list)

    @api.ondelete(at_uninstall=False)
    def _unlink_empty_only(self):
        if self.line_ids or self.invoice_ids:
            raise UserError(self.env._("A folio with postings or invoices cannot be deleted."))

    # ------------------------------------------------------------------ invoicing

    def _tk_deposit_product(self):
        company = self.company_id or self.env.company
        if not company.tk_resort_deposit_product_id:
            company.sudo().tk_resort_deposit_product_id = self.env['product.product'].sudo().create({
                'name': self.env._("Deposit"), 'type': 'service', 'sale_ok': False, 'purchase_ok': False,
                'taxes_id': False, 'company_id': company.id,
            })
        return company.tk_resort_deposit_product_id

    def _tk_create_deposit_invoice(self, amount):
        """A deposit invoice on this folio, posted: paid at the desk or online through its portal link."""
        self.ensure_one()
        if amount <= 0:
            raise UserError(self.env._("A deposit is more than zero."))
        product = self._tk_deposit_product()
        fiscal_position = self.env['account.fiscal.position'].with_company(self.company_id)._get_fiscal_position(
            self.partner_id)
        taxes = fiscal_position.map_tax(product.taxes_id._filter_taxes_by_company(self.company_id))
        move = self.env['account.move'].with_company(self.company_id).create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id,
            'invoice_date': self.property_id.business_date,
            'invoice_origin': self.reservation_id.name,
            'currency_id': self.currency_id.id,
            'tk_folio_id': self.id,
            'tk_is_deposit': True,
            'invoice_line_ids': [Command.create({
                'product_id': product.id, 'quantity': 1, 'price_unit': amount, 'tax_ids': [Command.set(taxes.ids)],
                'name': self.env._("Deposit for %(reservation)s", reservation=self.reservation_id.name),
            })],
        })
        move.action_post()
        return move

    def _tk_invoice(self):
        """Invoice the postings not invoiced yet, minus the deposits; post the invoices and close the folios."""
        moves = self.env['account.move']
        for folio in self:
            lines = folio.line_ids.filtered(lambda line: not line.invoiced and line.quantity)
            deposits = folio.invoice_ids.filtered(
                lambda move: move.tk_is_deposit and move.state == 'posted' and not move.tk_deducted_by_id)
            if not lines and not deposits:
                folio.state = 'closed'
                continue
            commands = [Command.create(line._tk_invoice_line_vals()) for line in lines]
            for deposit in deposits:
                for deposit_line in deposit.invoice_line_ids.filtered(lambda line: line.display_type == 'product'):
                    commands.append(Command.create({
                        'product_id': deposit_line.product_id.id, 'quantity': -1, 'price_unit': deposit_line.price_unit,
                        'tax_ids': [Command.set(deposit_line.tax_ids.ids)],
                        'name': self.env._("Deposit %(invoice)s", invoice=deposit.name),
                    }))
            move = self.env['account.move'].with_company(folio.company_id).create({
                'move_type': 'out_invoice',
                'partner_id': folio.partner_id.id,
                'invoice_date': folio.property_id.business_date,
                'invoice_origin': folio.reservation_id.name,
                'currency_id': folio.currency_id.id,
                'tk_folio_id': folio.id,
                'invoice_line_ids': commands,
            })
            if move.currency_id.compare_amounts(move.amount_total, 0) < 0:
                raise UserError(self.env._(
                    "The deposits of %(folio)s are more than its charges: refund the difference first.",
                    folio=folio.name))
            product_lines = move.invoice_line_ids.filtered(lambda line: line.display_type == 'product')
            for line, move_line in zip(lines, product_lines[:len(lines)]):
                line.with_context(tk_resort_internal=True).invoice_line_id = move_line
            move.action_post()
            deposits.write({'tk_deducted_by_id': move.id})
            folio.state = 'closed'
            moves |= move
        return moves

    def _tk_register_payment(self, journal, amount=None):
        """Pay the open invoices of the folio (deposits first) with this journal; `amount`: at most."""
        self.ensure_one()
        open_moves = self.invoice_ids.filtered(
            lambda move: move.state == 'posted' and move.payment_state not in ('paid', 'in_payment', 'reversed')
            and not move.currency_id.is_zero(move.amount_residual)).sorted(lambda move: (not move.tk_is_deposit, move.id))
        remaining = amount
        for move in open_moves:
            pay = move.amount_residual if remaining is None else min(remaining, move.amount_residual)
            if move.currency_id.compare_amounts(pay, 0) <= 0:
                break
            self.env['account.payment.register'].with_context(
                active_model='account.move', active_ids=move.ids).create({
                    'journal_id': journal.id, 'amount': pay, 'payment_date': self.property_id.business_date,
                })._create_payments()
            if remaining is not None:
                remaining -= pay
        return True

    # ------------------------------------------------------------------ actions

    def action_open_invoices(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('account.action_move_out_invoice_type')
        action.update({'domain': [('tk_folio_id', '=', self.id)], 'context': {'create': False}})
        return action

    def action_deposit(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Deposit"), 'res_model': 'tk.resort.deposit.wizard',
            'view_mode': 'form', 'target': 'new', 'context': {'default_folio_id': self.id},
        }

    def _tk_open_invoices(self):
        """The folio's posted invoices still to pay (deposits waiting for the guest, a city-ledger invoice…)."""
        return self.invoice_ids.filtered(
            lambda move: move.move_type == 'out_invoice' and move.state == 'posted'
            and move.payment_state not in ('paid', 'in_payment', 'reversed')
            and not move.currency_id.is_zero(move.amount_residual))

    def action_take_payment(self):
        """The folio's one payment button. An open folio: the deposit dialog, prefilled with what is still to pay
        and not invoiced yet (before any posting: the usual deposit). Its open invoices are paid with it. A closed
        folio, or one whose balance is all on open invoices: Odoo's payment of those invoices."""
        self.ensure_one()
        open_moves = self._tk_open_invoices()
        due = self.currency_id.round(self.balance - sum(open_moves.mapped('amount_residual')))
        if open_moves and (self.state == 'closed' or self.currency_id.compare_amounts(due, 0) <= 0):
            return open_moves.action_register_payment()
        if self.state == 'closed':
            raise UserError(self.env._("%(folio)s is paid.", folio=self.name))
        context = {'default_folio_id': self.id}
        if self.line_ids:
            context['default_amount'] = max(due, 0.0)
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Take Payment"),
            'res_model': 'tk.resort.deposit.wizard', 'view_mode': 'form', 'target': 'new', 'context': context,
        }

    def action_tk_move_postings(self):
        """Move several postings at once (the company pays the room, the guest the rest)."""
        self.ensure_one()
        context = {'default_source_folio_id': self.id}
        targets = self.reservation_id.folio_ids.filtered(lambda folio: folio.state == 'open') - self
        if len(targets) == 1:
            context['default_folio_id'] = targets.id
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Move to Another Folio"),
            'res_model': 'tk.resort.folio.move.wizard', 'view_mode': 'form', 'target': 'new', 'context': context,
        }

    def action_tk_correct_postings(self):
        """Correct several postings at once."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Correct Postings"),
            'res_model': 'tk.resort.folio.correct.wizard', 'view_mode': 'form', 'target': 'new',
            'context': {'default_folio_id': self.id},
        }

    def action_tk_open_reservation(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'res_model': 'tk.resort.reservation', 'view_mode': 'form',
            'res_id': self.reservation_id.id,
        }

    def tk_folio_summary(self):
        """The panel at the top of the folio form (RPC): who pays, for which stay, and the money."""
        self.ensure_one()
        self.check_access('read')
        stay = self.reservation_id
        partner = self.partner_id
        lines = self.line_ids
        paid = self.amount_deposit_paid + self.amount_invoice_paid
        routed = [label for flag, label in (
            ('pays_room', self.env._("Accommodation")), ('pays_tourist_tax', self.env._("Tourist tax")),
            ('pays_extras', self.env._("Extras and fees"))) if self[flag]]
        return {
            'state': self.state,
            'payer': {
                'id': partner.id,
                'name': partner.name or '',
                'image': f'/web/image/res.partner/{partner.id}/avatar_128' if partner else False,
                'company': partner.is_company,
                'city_ledger': partner.tk_city_ledger,
                'is_guest': partner == stay.partner_id,
            },
            'is_main': self.is_main,
            'routed': routed,
            'stay': {
                'id': stay.id,
                'name': stay.name or '',
                'guest': stay.partner_id.name or '',
                'state': stay.state,
                'state_label': dict(stay._fields['state']._description_selection(self.env)).get(stay.state),
                'date_from': fields.Date.to_string(stay.date_from),
                'date_to': fields.Date.to_string(stay.date_to),
                'nights': stay.nights,
                'units': stay.line_ids.mapped(lambda line: line.unit_id.name or line.unit_type_id.name),
                'folios': stay.folio_count,
            },
            'money': {
                'charges': self.amount_total,
                'paid': paid,
                'balance': self.balance,
                'ahead': max(paid - self.amount_total, 0.0),
                'open_invoices': sum(self._tk_open_invoices().mapped('amount_residual')),
                'uninvoiced': self.amount_uninvoiced,
                'currency_id': self.currency_id.id,
            },
            'postings': {
                'count': len(lines),
                'corrections': len(lines.filtered(lambda line: line.source == 'adjustment')),
                'invoiced': len(lines.filtered('invoiced')),
            },
        }

    def action_post_charge(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Post a Charge"),
            'res_model': 'tk.resort.charge.wizard', 'view_mode': 'form', 'target': 'new',
            'context': {'default_folio_id': self.id},
        }


class TkResortFolioLine(models.Model):
    """One posting. Dated with the business date; locked once the night audit has closed that date."""
    _name = 'tk.resort.folio.line'
    _description = 'Folio Posting'
    _order = 'date, id'
    _check_company_auto = True

    folio_id = fields.Many2one('tk.resort.folio', required=True, ondelete='cascade', index=True)
    reservation_id = fields.Many2one(related='folio_id.reservation_id', store=True, index=True)
    property_id = fields.Many2one(related='folio_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='folio_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='folio_id.currency_id')
    partner_id = fields.Many2one(related='folio_id.partner_id')
    date = fields.Date(required=True, index=True, compute='_compute_date', store=True, readonly=False, precompute=True,
                       help="Business date of the posting.")
    night_date = fields.Date(string='Night', help="For accommodation and tourist tax: the night charged.")
    reservation_line_id = fields.Many2one('tk.resort.reservation.line', string='Unit', ondelete='set null', index=True)
    tourist_tax_id = fields.Many2one('tk.resort.tourist.tax', string='Tourist Tax Rule', ondelete='set null')
    source = fields.Selection(SOURCES, required=True, default='extra')
    product_id = fields.Many2one('product.product', required=True, ondelete='restrict', check_company=True,
                                 domain="[('sale_ok', '=', True)]")
    name = fields.Char(string='Description', required=True)
    quantity = fields.Float(default=1.0, required=True, digits='Product Unit')
    price_unit = fields.Monetary(string='Unit Price', required=True)
    tax_ids = fields.Many2many('account.tax', 'tk_resort_folio_line_tax_rel', 'line_id', 'tax_id', string='Taxes',
                               check_company=True, domain="[('type_tax_use', '=', 'sale')]")
    price_subtotal = fields.Monetary(string='Untaxed', compute='_compute_price', store=True)
    price_total = fields.Monetary(string='Total', compute='_compute_price', store=True)
    outlet_id = fields.Many2one('pos.config', string='Outlet', readonly=True, ondelete='set null', index='btree_not_null',
                                help="The point of sale it was charged at.")
    origin = fields.Char(readonly=True, help="The document it comes from (an outlet's order…).")
    account_id = fields.Many2one(
        'account.account', string='Booked To', readonly=True, check_company=True, ondelete='restrict',
        help="For charges already accounted elsewhere (an outlet's sales, with their taxes): the guest's invoice "
             "books them to this transfer account, without taxes again.")
    invoice_line_id = fields.Many2one('account.move.line', string='Invoice Line', readonly=True, copy=False,
                                      index='btree_not_null', ondelete='set null')
    invoiced = fields.Boolean(compute='_compute_invoiced', store=True)
    user_id = fields.Many2one('res.users', string='Posted By', default=lambda self: self.env.user, readonly=True)
    corrected_id = fields.Many2one('tk.resort.folio.line', string='Corrects', readonly=True, copy=False,
                                   index='btree_not_null', ondelete='set null',
                                   help="For a correction: the posting it cancels.")
    correction_ids = fields.One2many('tk.resort.folio.line', 'corrected_id', string='Corrections', readonly=True)
    is_corrected = fields.Boolean(string='Corrected', compute='_compute_is_corrected', store=True,
                                  help="A correction cancels this posting.")

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_one_night_posting_idx" ON "%s" ' % (self._table, self._table)
            + "(reservation_line_id, night_date, source, COALESCE(tourist_tax_id, 0)) WHERE source IN ('room', 'tourist_tax')")
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_one_night_service_idx" ON "%s" ' % (self._table, self._table)
            + "(reservation_line_id, night_date, product_id) WHERE source = 'package'")

    @api.depends('quantity', 'price_unit', 'tax_ids', 'product_id', 'folio_id.partner_id')
    def _compute_price(self):
        # a night audit posts hundreds of identical lines (the same price, taxes and payer): compute each once
        done = {}
        for line in self:
            key = (tuple(line.tax_ids.ids), line.price_unit, line.quantity, line.currency_id.id, line.product_id.id,
                   line.folio_id.partner_id.id)
            if key not in done:
                taxes = line.tax_ids.compute_all(line.price_unit, currency=line.currency_id, quantity=line.quantity,
                                                 product=line.product_id, partner=line.folio_id.partner_id)
                done[key] = (taxes['total_excluded'], taxes['total_included'])
            line.price_subtotal, line.price_total = done[key]

    @api.depends('correction_ids')
    def _compute_is_corrected(self):
        for line in self:
            line.is_corrected = bool(line.correction_ids)

    @api.depends('name', 'date')
    def _compute_display_name(self):
        """Postings repeat their names night after night: pickers show the day too."""
        for line in self:
            line.display_name = (self.env._("%(name)s · %(date)s", name=line.name, date=format_date(self.env, line.date))
                                 if line.date and line.name else line.name or '')

    @api.depends('folio_id')
    def _compute_date(self):
        """A charge added by hand on the folio is dated with the business date (the column is read-only)."""
        for line in self:
            if not line.date:
                line.date = line.folio_id.property_id.business_date

    @api.depends('invoice_line_id.move_id.state')
    def _compute_invoiced(self):
        for line in self:
            line.invoiced = bool(line.invoice_line_id) and line.invoice_line_id.move_id.state != 'cancel'

    @api.model
    def _tk_taxes(self, product, partner, company, fiscal_positions=None):
        """The product's taxes for this payer. `fiscal_positions`: a dict remembering each payer's fiscal position
        within one batch of postings (the night audit posts hundreds of lines for the same guests)."""
        key = (company.id, partner.id)
        if fiscal_positions is not None and key in fiscal_positions:
            fiscal_position = fiscal_positions[key]
        else:
            fiscal_position = self.env['account.fiscal.position'].with_company(company)._get_fiscal_position(partner)
            if fiscal_positions is not None:
                fiscal_positions[key] = fiscal_position
        return fiscal_position.map_tax(product.taxes_id._filter_taxes_by_company(company))

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.name = self.product_id.display_name
            self.price_unit = self.product_id.lst_price
            self.tax_ids = self._tk_taxes(self.product_id, self.folio_id.partner_id, self.folio_id.company_id)

    @api.model_create_multi
    def create(self, vals_list):
        # the folios, their payers and the products of a batch are read together (one query each, not one per line)
        folios = {folio.id: folio for folio in self.env['tk.resort.folio'].browse(
            {vals['folio_id'] for vals in vals_list if vals.get('folio_id')})}
        products = {product.id: product for product in self.env['product.product'].browse(
            {vals['product_id'] for vals in vals_list if vals.get('product_id')})}
        fiscal_positions = {}
        for vals in vals_list:
            folio = folios.get(vals.get('folio_id')) or self.env['tk.resort.folio']
            if folio.state == 'closed':
                raise UserError(self.env._("%(folio)s is closed: post to another folio.", folio=folio.name))
            vals.setdefault('date', folio.property_id.business_date)
            if 'tax_ids' not in vals and vals.get('product_id'):
                taxes = self._tk_taxes(products[vals['product_id']], folio.partner_id, folio.company_id, fiscal_positions)
                vals['tax_ids'] = [Command.set(taxes.ids)]
        return super().create(vals_list)

    def action_tk_move(self):
        context = {'default_line_ids': self.ids}
        targets = self.reservation_id.folio_ids.filtered(lambda folio: folio.state == 'open') - self.folio_id
        if len(self.reservation_id) == 1 and len(targets) == 1:
            context['default_folio_id'] = targets.id    # the only other open folio of the stay
        return {'type': 'ir.actions.act_window', 'name': self.env._("Move to Another Folio"),
                'res_model': 'tk.resort.folio.move.wizard', 'view_mode': 'form', 'target': 'new',
                'context': context}

    def _tk_check_editable(self, vals=None):
        if self.env.context.get('tk_resort_internal'):
            return
        moving_only = vals is not None and set(vals) <= {'folio_id'}
        for line in self:
            if line.invoiced:
                raise UserError(self.env._("%(name)s is invoiced: it cannot change any more.", name=line.name))
            if not moving_only and line.date < line.property_id.business_date:
                raise UserError(self.env._(
                    "%(name)s was posted on %(date)s, a closed business date: post a correction instead.",
                    name=line.name, date=line.date))

    def write(self, vals):
        self._tk_check_editable(vals)
        if 'folio_id' in vals:
            target = self.env['tk.resort.folio'].browse(vals['folio_id'])
            if target.state == 'closed' or self.folio_id.reservation_id != target.reservation_id:
                raise UserError(self.env._("Postings move to an open folio of the same reservation only."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_open_only(self):
        self._tk_check_editable()

    def _tk_invoice_line_vals(self):
        self.ensure_one()
        name = self.name
        if self.night_date:
            name = f"{self.name} ({self.night_date})"
        vals = {
            'product_id': self.product_id.id, 'name': name, 'quantity': self.quantity, 'price_unit': self.price_unit,
            'tax_ids': [Command.set(self.tax_ids.ids)],
        }
        if self.account_id:
            vals.update(account_id=self.account_id.id, tax_ids=[Command.clear()])
        return vals

    def action_correct(self):
        """A correction posting cancelling this one (the original stays, as the audit trail)."""
        for line in self:
            if line.source == 'adjustment':
                raise UserError(self.env._("A correction is not corrected again: post the right amount instead."))
            if line.correction_ids:
                raise UserError(self.env._("%(name)s is corrected already.", name=line.display_name))
            line.folio_id.reservation_id._tk_assert_open_folio(line.folio_id)
            line.copy({'source': 'adjustment', 'quantity': -line.quantity, 'date': line.property_id.business_date,
                       'night_date': False, 'tourist_tax_id': False, 'reservation_line_id': line.reservation_line_id.id,
                       'corrected_id': line.id, 'name': self.env._("Correction: %(name)s", name=line.name)})
        return True

    @api.constrains('folio_id', 'reservation_line_id')
    def _check_reservation(self):
        for line in self:
            if line.reservation_line_id and line.reservation_line_id.reservation_id != line.folio_id.reservation_id:
                raise ValidationError(self.env._("A posting belongs to a unit of the folio's own reservation."))
