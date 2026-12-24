# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The owners' portal: /my/owner. An owner (a portal user whose partner owns units) sees their units' calendar
(booked, their own stays, closed; never a guest's name), their statements, asks for an owner stay and reports
an issue. Everything is read with sudo after checking the contract is theirs."""
from datetime import timedelta
from urllib.parse import quote

from odoo import fields, http
from odoo.exceptions import UserError
from odoo.http import request
from odoo.tools.image import image_data_uri
from odoo.tools.misc import format_date, formatLang

from odoo.addons.portal.controllers.portal import CustomerPortal

DAYS = 60


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class TkResortOwnerPortal(CustomerPortal):

    def _tk_contracts(self):
        partner = request.env.user.partner_id.commercial_partner_id
        return request.env['tk.resort.owner.contract'].sudo().search([
            ('owner_id.commercial_partner_id', '=', partner.id), ('state', 'in', ('active', 'ended'))])

    def _prepare_portal_counter_values(self, counter):
        if counter == 'tk_owner_count':
            return 'tk.resort.unit', [('id', 'in', self._tk_contracts().unit_ids.ids)], 'sudo'
        return super()._prepare_portal_counter_values(counter)

    @http.route()
    def counters(self, counters, **kw):
        # 20.0 counts cards with limit=1; the owner card shows how many units the owner has
        res = super().counters(counters, **kw)
        if 'tk_owner_count' in counters:
            res['tk_owner_count'] = len(self._tk_contracts().unit_ids)
        return res

    def _tk_calendar(self, unit, start):
        """[(date, state)] for DAYS days: 'guest', 'owner', 'closed' or 'free'."""
        end = start + timedelta(days=DAYS)
        days = {start + timedelta(days=i): 'free' for i in range(DAYS)}
        nights = request.env['tk.resort.unit.night'].sudo().search([
            ('unit_id', 'in', (unit | unit.child_ids).ids), ('date', '>=', start), ('date', '<', end),
            ('kind', '=', 'stay')])
        for night in nights:
            days[night.date] = 'owner' if night.line_id.reservation_id.tk_owner_contract_id else 'guest'
        blocks = request.env['tk.resort.unit.block'].sudo().search([
            ('unit_id', '=', unit.id), ('tk_holding', '=', True), ('date_from', '<', end), ('date_to', '>', start)])
        for block in blocks:
            for day in days:
                if block.date_from <= day < block.date_to:
                    days[day] = 'closed'
        return sorted(days.items())

    def _tk_months(self, calendar):
        """The days of `calendar` by month: [{'name', 'blanks', 'days'}], `blanks` placing the first on its weekday."""
        week_start = int(request.env['res.lang']._get_data(code=request.env.lang).week_start or 1) - 1
        months = []
        for day, state in calendar:
            if not months or months[-1]['key'] != (day.year, day.month):
                months.append({'key': (day.year, day.month), 'name': format_date(request.env, day, date_format='MMMM y'),
                               'blanks': range((day.weekday() - week_start) % 7), 'days': []})
            months[-1]['days'].append((day, state))
        return months

    def _tk_weekdays(self, day):
        """The first letters of the week, in the language of the page, for the calendars."""
        week_start = int(request.env['res.lang']._get_data(code=request.env.lang).week_start or 1) - 1
        monday = day - timedelta(days=day.weekday())
        return [format_date(request.env, monday + timedelta(days=(week_start + offset) % 7), date_format='EEEEE')
                for offset in range(7)]

    def _tk_picture(self, unit_type):
        unit_type = unit_type.sudo()
        if unit_type.image_1024 and unit_type._tk_web_visible():
            return f'/resort/media/type/{unit_type.id}'
        if unit_type.image_512:
            return image_data_uri(unit_type.image_512)
        return '/tk_resort/static/src/img/unit_type_default.svg'

    def _tk_hero(self, units):
        """The largest picture of the first unit, for the top of the page."""
        picture = units[0]['picture'] if units else ''
        return f'{picture}?size=1920' if picture.startswith('/resort/media/') else picture

    def _tk_earnings(self, statements):
        """The payouts of the last six months with one, for the chart: [{'label', 'value', 'height'}]."""
        months = {}
        for statement in statements:
            month = statement.date_from.replace(day=1)
            months[month] = months.get(month, 0.0) + statement.payout
        recent = sorted(months.items())[-6:]
        top = max([amount for _month, amount in recent], default=0.0) or 1.0
        return [{'label': format_date(request.env, month, date_format='MMM'),
                 'value': formatLang(request.env, amount, digits=0),
                 'height': max(round(100 * amount / top), 2)} for month, amount in recent]

    @http.route('/my/owner', type='http', auth='user', website=True, sitemap=False)
    def owner_home(self, **kwargs):
        contracts = self._tk_contracts()
        if not contracts:
            raise request.not_found()
        today = fields.Date.context_today(request.env.user)
        active = contracts.filtered(lambda c: c.state == 'active')
        units = []
        for contract in active:
            start = contract.property_id.business_date or today
            for unit in contract.unit_ids:
                calendar = self._tk_calendar(unit, start)
                units.append({'contract': contract, 'unit': unit, 'calendar': calendar,
                              'months': self._tk_months(calendar), 'picture': self._tk_picture(unit.unit_type_id)})
        statements = request.env['tk.resort.owner.statement'].sudo().search([
            ('contract_id', 'in', contracts.ids), ('state', 'in', ('sent', 'posted'))], order='date_from desc', limit=24)
        this_year = statements.filtered(lambda statement: statement.date_from.year == today.year)
        days = [state for item in units for _day, state in item['calendar']]
        return request.render('tk_resort.owner_portal_home', {
            'contracts': contracts, 'units': units, 'statements': statements, 'hero': self._tk_hero(units),
            'year': today.year, 'message': kwargs.get('message'), 'error': kwargs.get('error'),
            'weekdays': self._tk_weekdays(today), 'earnings': self._tk_earnings(statements),
            'currency': contracts[:1].currency_id, 'earned': sum(this_year.mapped('payout')),
            'nights_sold': sum(this_year.mapped('nights_sold')),
            'occupancy': round(100 * days.count('guest') / len(days)) if days else 0,
            'owner_nights': sum(active.mapped('owner_nights')),
            'owner_nights_used': sum(contract._tk_owner_nights_used(today.year) for contract in active),
        })

    @http.route('/my/owner/statement/<int:statement_id>', type='http', auth='user', website=True, sitemap=False)
    def owner_statement(self, statement_id, download=None, **kwargs):
        statement = request.env['tk.resort.owner.statement'].sudo().browse(statement_id).exists()
        if not statement or statement.contract_id not in self._tk_contracts() or statement.state not in ('sent', 'posted'):
            raise request.not_found()
        return self._show_report(model=statement, report_type='pdf', report_ref='tk_resort.action_report_owner_statement',
                                 download=bool(download))

    @http.route('/my/owner/stay', type='http', auth='user', website=True, methods=['POST'], sitemap=False)
    def owner_stay(self, unit_id=None, date_from=None, date_to=None, adults=None, children=None, note=None, **kwargs):
        unit_id = _int(unit_id)
        contract = self._tk_contracts().filtered(lambda c: c.state == 'active' and unit_id in c.unit_ids.ids)[:1]
        if not contract:
            raise request.not_found()
        try:
            contract._tk_book_owner_stay(
                contract.unit_ids.filtered(lambda u: u.id == unit_id), fields.Date.to_date(date_from),
                fields.Date.to_date(date_to), max(_int(adults, 1), 1), max(_int(children), 0), (note or '')[:500])
        except (UserError, ValueError, TypeError) as error:
            message = error.args[0] if isinstance(error, UserError) else request.env._("Check the dates.")
            return request.redirect('/my/owner?error=' + quote(message) + '#stay')
        return request.redirect('/my/owner?message=stay')

    @http.route('/my/owner/issue', type='http', auth='user', website=True, methods=['POST'], sitemap=False)
    def owner_issue(self, unit_id=None, description=None, **kwargs):
        unit_id = _int(unit_id)
        contract = self._tk_contracts().filtered(lambda c: c.state == 'active' and unit_id in c.unit_ids.ids)[:1]
        description = (description or '').strip()
        if not contract or not description:
            raise request.not_found()
        unit = contract.unit_ids.filtered(lambda u: u.id == unit_id)
        repair = request.env['maintenance.request'].sudo().create({
            'name': request.env._("%(unit)s: reported by the owner", unit=unit.name),
            'description': description[:2000], 'tk_unit_id': unit.id,
        })
        repair.message_post(body=request.env._("Reported by %(owner)s on the owner portal.",
                                               owner=request.env.user.partner_id.name))
        return request.redirect('/my/owner?message=issue')
