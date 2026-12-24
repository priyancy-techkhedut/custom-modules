# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL


class TkResortNightAudit(models.Model):
    """The daily close of a property: no-shows, the night's postings, the next business date."""
    _name = 'tk.resort.night.audit'
    _description = 'Night Audit'
    _order = 'business_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(compute='_compute_name')
    property_id = fields.Many2one('tk.resort.property', required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    business_date = fields.Date(string='Closed Date', required=True, readonly=True)
    user_id = fields.Many2one('res.users', string='Run By', readonly=True, default=lambda self: self.env.user)
    automatic = fields.Boolean(readonly=True)
    run_mode = fields.Selection([('automatic', 'Automatic'), ('manual', 'By Hand')], string='Run',
                                compute='_compute_run_mode')
    started_at = fields.Datetime(readonly=True)
    finished_at = fields.Datetime(readonly=True)
    nights_posted = fields.Integer(readonly=True)
    room_amount = fields.Monetary(string='Accommodation Posted', readonly=True)
    tourist_tax_amount = fields.Monetary(string='Tourist Tax Posted', readonly=True)
    no_show_count = fields.Integer(string='No-shows', readonly=True)
    released_holds = fields.Integer(string='Holds Released', readonly=True)
    no_show_fees = fields.Monetary(readonly=True)
    in_house = fields.Integer(string='In House', readonly=True, aggregator='avg',
                              help="Units occupied on the closed night.")
    occupancy = fields.Float(string='Occupancy (%)', readonly=True, digits=(5, 1), aggregator='avg')
    note = fields.Text(readonly=True)

    _sql_constraints = [
        ('one_per_day', 'UNIQUE(property_id, business_date)', 'This day is already closed.'),
    ]

    @api.depends('property_id', 'business_date')
    def _compute_name(self):
        for audit in self:
            audit.name = f"{audit.property_id.code} {audit.business_date}"

    @api.depends('automatic')
    def _compute_run_mode(self):
        for audit in self:
            audit.run_mode = 'automatic' if audit.automatic else 'manual'

    @api.model
    def _tk_preview(self, prop):
        """What the audit of the current business date will do, or why it cannot run yet."""
        day = prop.business_date
        Reservation = self.env['tk.resort.reservation']
        return {
            'departures': Reservation.search([('property_id', '=', prop.id), ('state', '=', 'checked_in'),
                                              ('date_to', '<=', day)]),
            'arrivals': Reservation.search([('property_id', '=', prop.id), ('state', '=', 'confirmed'),
                                            ('date_from', '<=', day)]),
            'holds': Reservation.search([('property_id', '=', prop.id), ('state', '=', 'hold'),
                                         ('date_from', '<=', day)]),
            'in_house': Reservation.search([('property_id', '=', prop.id), ('state', '=', 'checked_in'),
                                            ('date_from', '<=', day), ('date_to', '>', day)]),
        }

    @api.model
    def _tk_tonight(self, day, in_house):
        """What the night of `day` still needs posted for the stays in house: ([(reservation, _tk_post arguments)],
        the number of units occupied). What is posted already (an audit run again) is read in one search."""
        FolioLine = self.env['tk.resort.folio.line']
        tonight = [(reservation, line) for reservation in in_house
                   for line in reservation.line_ids.filtered(lambda l: l.date_from <= day < l.date_to)]
        done = FolioLine.search([('reservation_line_id', 'in', [line.id for _r, line in tonight]),
                                 ('night_date', '=', day), ('source', 'in', ('room', 'tourist_tax'))])
        done_by_line = {}
        for posting in done:
            done_by_line.setdefault(posting.reservation_line_id.id, FolioLine)
            done_by_line[posting.reservation_line_id.id] |= posting
        postings = [(reservation, kwargs) for reservation, line in tonight
                    for kwargs in reservation._tk_night_postings(line, day, done_by_line.get(line.id, FolioLine))]
        return postings, len(tonight)

    @api.model
    def tk_checklist(self, property_id):
        """The checklist of the night audit wizard (RPC): what blocks closing the business date of the property
        (departures not checked out), what the close will do (no-shows, holds released, tonight's accommodation
        and tourist tax posted) and the day after. Amounts are estimates with the products' taxes."""
        Property = self.env['tk.resort.property']
        prop = Property.browse(property_id).exists() if property_id else Property._tk_default_property()
        if not prop:
            return False
        prop.check_access('read')
        day = prop.business_date
        preview = self._tk_preview(prop)
        postings, units = self._tk_tonight(day, preview['in_house'])
        company = prop.company_id or self.env.company
        currency = prop.currency_id or company.currency_id
        totals, taxed = {'room': 0.0, 'tourist_tax': 0.0}, {}
        posted_lines = {'room': 0, 'tourist_tax': 0}
        for _reservation, kwargs in postings:
            source = kwargs['source']
            if source not in totals:
                continue
            product, price, quantity = kwargs['product'], kwargs['price_unit'], kwargs.get('quantity', 1.0)
            key = (product.id, price, quantity)
            if key not in taxed:
                taxes = product.taxes_id._filter_taxes_by_company(company)
                taxed[key] = taxes.compute_all(price, currency=currency, quantity=quantity,
                                               product=product)['total_included'] if taxes else price * quantity
            totals[source] += taxed[key]
            posted_lines[source] += 1
        total_units = self.env['tk.resort.unit'].search_count([('property_id', '=', prop.id),
                                                               ('booking_mode', '=', 'night')])

        def stays(reservations, limit=30):
            return {
                'count': len(reservations),
                'stays': [{
                    'id': stay.id, 'name': stay.name, 'guest': stay.partner_id.name or '',
                    'units': stay.unit_names or '', 'date_from': fields.Date.to_string(stay.date_from),
                    'date_to': fields.Date.to_string(stay.date_to),
                } for stay in reservations[:limit]],
            }

        return {
            'property': {'id': prop.id, 'name': prop.name},
            'date': fields.Date.to_string(day),
            'next_date': fields.Date.to_string(fields.Date.add(day, days=1)),
            'currency_id': currency.id,
            'auto_no_show': prop.tk_auto_no_show,
            'blocked': bool(preview['departures']),
            'departures': stays(preview['departures']),
            'arrivals': stays(preview['arrivals']),
            'holds': stays(preview['holds']),
            'in_house': {
                'units': units, 'stays': len(preview['in_house']), 'total_units': total_units,
                'occupancy': round(100.0 * units / total_units, 1) if total_units else 0.0,
                'nights': posted_lines['room'], 'amount': currency.round(totals['room']),
            },
            'tourist_tax': {'count': posted_lines['tourist_tax'], 'amount': currency.round(totals['tourist_tax'])},
        }

    @api.model
    def _tk_run(self, prop, automatic=False):
        prop.ensure_one()
        started = fields.Datetime.now()
        # one audit at a time per property: a second one fails on this lock and is retried, then sees the new date
        self.env.cr.execute(SQL("SELECT id FROM tk_resort_property WHERE id = %s FOR NO KEY UPDATE", prop.id))
        prop.invalidate_recordset(['business_date'])
        day = prop.business_date
        preview = self._tk_preview(prop)
        if preview['departures']:
            raise UserError(self.env._(
                "Check out or extend these stays before closing %(date)s: %(names)s.", date=day,
                names=', '.join(preview['departures'].mapped(lambda r: f"{r.name} ({r.partner_id.name})"))))
        notes = []
        no_shows = self.env['tk.resort.reservation']
        if prop.tk_auto_no_show:
            no_shows = preview['arrivals']
            no_shows._tk_no_show()
        elif preview['arrivals']:
            notes.append(self.env._("Not arrived, kept as confirmed: %(names)s",
                                    names=', '.join(preview['arrivals'].mapped('name'))))
        for hold in preview['holds']:
            hold.write({'state': 'draft', 'hold_until': False})
            hold.message_post(body=self.env._("The night audit of %(date)s released this hold.", date=day))
        postings, units = self._tk_tonight(day, preview['in_house'])
        posted = self.env['tk.resort.reservation']._tk_post_many(postings)
        total_units = self.env['tk.resort.unit'].search_count([('property_id', '=', prop.id),
                                                               ('booking_mode', '=', 'night')])
        prop.with_context(tk_resort_internal=True).business_date = fields.Date.add(day, days=1)
        return self.create({
            'property_id': prop.id, 'business_date': day, 'automatic': automatic, 'started_at': started,
            'finished_at': fields.Datetime.now(),
            'nights_posted': len(posted.filtered(lambda line: line.source == 'room')),
            'room_amount': sum(posted.filtered(lambda line: line.source == 'room').mapped('price_total')),
            'tourist_tax_amount': sum(posted.filtered(lambda line: line.source == 'tourist_tax').mapped('price_total')),
            'no_show_count': len(no_shows), 'no_show_fees': sum(no_shows.mapped('cancel_fee')),
            'released_holds': len(preview['holds']), 'in_house': units,
            'occupancy': 100.0 * units / total_units if total_units else 0.0,
            'note': '\n'.join(notes) or False,
        })


class TkResortNightAuditWizard(models.TransientModel):
    _name = 'tk.resort.night.audit.wizard'
    _description = 'Run the Night Audit'

    property_id = fields.Many2one('tk.resort.property', required=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    business_date = fields.Date(related='property_id.business_date')
    departures_count = fields.Integer(compute='_compute_preview')
    arrivals_count = fields.Integer(compute='_compute_preview')
    holds_count = fields.Integer(compute='_compute_preview')
    in_house_count = fields.Integer(compute='_compute_preview')
    departures_text = fields.Text(compute='_compute_preview')
    auto_no_show = fields.Boolean(related='property_id.tk_auto_no_show')

    @api.depends('property_id', 'property_id.business_date')
    def _compute_preview(self):
        for wizard in self:
            preview = self.env['tk.resort.night.audit']._tk_preview(wizard.property_id)
            wizard.departures_count = len(preview['departures'])
            wizard.arrivals_count = len(preview['arrivals'])
            wizard.holds_count = len(preview['holds'])
            wizard.in_house_count = len(preview['in_house'])
            wizard.departures_text = '\n'.join(preview['departures'].mapped(
                lambda r: f"{r.name} · {r.partner_id.name} · {r.unit_names or ''}")) or False

    def action_run(self):
        self.ensure_one()
        audit = self.env['tk.resort.night.audit']._tk_run(self.property_id)
        return {'type': 'ir.actions.act_window', 'res_model': 'tk.resort.night.audit', 'res_id': audit.id,
                'view_mode': 'form', 'target': 'current'}