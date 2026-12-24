# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Where housekeeping hooks in: a check-out makes the unit dirty and creates its departure clean; the night
audit makes occupied units dirty and creates their stay-over service; arrivals today go first."""
from datetime import timedelta

from odoo import api, fields, models

OCCUPANCY = [('vacant', 'Vacant'), ('arriving', 'Arriving'), ('occupied', 'Occupied'), ('departing', 'Departing'),
             ('turnover', 'Departing and Arriving')]


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_hk_stayover_every = fields.Integer(
        string='Stay-over Service Every', default=1,
        help="Nights between two services of an occupied unit. 0: no stay-over service.")
    tk_hk_keep_days = fields.Integer(string='Keep Lost Items', default=90,
                                     help="Days lost items are kept before they may be donated or disposed of.")

    tk_hk_open_count = fields.Integer(compute='_compute_tk_hk_open_count', string="Today's Cleaning")

    def _compute_tk_hk_open_count(self):
        Task = self.env['tk.resort.hk.task']
        for prop in self:
            prop.tk_hk_open_count = Task.search_count([('property_id', '=', prop.id),
                                                       ('date', '=', prop.business_date),
                                                       ('state', 'in', ('todo', 'in_progress'))]) if prop.id else 0

    def action_generate_hk_tasks(self):
        """Plan the day's cleaning (departures, stay-overs, arrival checks), then show it on the board."""
        self.ensure_one()
        self.env['tk.resort.hk.task']._tk_generate(self, self.business_date)
        action = self.env['ir.actions.act_window']._for_xml_id('tk_resort.tk_resort_hk_task_action')
        action['name'] = action['display_name'] = self.env._("Today's Cleaning")
        day = fields.Date.to_string(self.business_date)
        action['domain'] = [('property_id', '=', self.id), ('date', '=', day)]
        action['context'] = {'default_date': day}
        return action


class TkResortUnit(models.Model):
    _inherit = 'tk.resort.unit'

    hk_task_ids = fields.One2many('tk.resort.hk.task', 'unit_id', string='Housekeeping Tasks')
    occupancy = fields.Selection(OCCUPANCY, compute='_compute_occupancy', string='Today')
    arrival_today = fields.Boolean(compute='_compute_occupancy')

    @api.depends('property_id.business_date')
    def _compute_occupancy(self):
        Line = self.env['tk.resort.reservation.line']
        for unit in self:
            day = unit.property_id.business_date
            lines = Line.search([('unit_id', '=', unit.id), ('tk_blocking', '=', True), ('date_from', '<=', day),
                                 ('date_to', '>=', day), ('state', 'in', ('hold', 'confirmed', 'checked_in'))])
            arriving = lines.filtered(lambda line: line.date_from == day and line.state in ('hold', 'confirmed'))
            departing = lines.filtered(lambda line: line.date_to == day and line.state == 'checked_in')
            staying = lines.filtered(lambda line: line.date_from <= day < line.date_to and line.state == 'checked_in')
            unit.arrival_today = bool(arriving)
            if arriving and departing:
                unit.occupancy = 'turnover'
            elif departing:
                unit.occupancy = 'departing'
            elif arriving:
                unit.occupancy = 'arriving'
            elif staying:
                unit.occupancy = 'occupied'
            else:
                unit.occupancy = 'vacant'

    def action_mark_dirty(self):
        self._tk_check_hk_rights()
        self._tk_set_hk_state('dirty')
        return True

    def action_mark_clean(self):
        self._tk_check_hk_rights()
        self._tk_set_hk_state('clean')
        return True

    def action_mark_inspected(self):
        self._tk_check_hk_rights()
        self._tk_set_hk_state('inspected')
        return True


class TkResortHkTask(models.Model):
    _inherit = 'tk.resort.hk.task'

    def _tk_quiet(self):
        """Tasks made by the system: no "created" message and no follower per task."""
        return self.with_context(mail_create_nolog=True, mail_create_nosubscribe=True)

    @api.model
    def _tk_ensure(self, unit, day, kind, reservation=False):
        """One task per unit, day and kind; a guest arriving today puts it first."""
        unit.invalidate_recordset(['occupancy', 'arrival_today'])
        task = self.search([('unit_id', '=', unit.id), ('date', '=', day), ('kind', '=', kind)], limit=1)
        if not task:
            task = self._tk_quiet().create({'unit_id': unit.id, 'date': day, 'kind': kind,
                                            'reservation_id': reservation.id if reservation else False})
        if unit.arrival_today and task.priority == '0' and task.state in ('todo', 'in_progress'):
            task.priority = '1'
        return task

    @api.model
    def _tk_generate(self, prop, day):
        """Today's work: departures not cleaned yet, stay-overs due, arrival checks of units not ready; the
        units of today's arrivals first. Set-based, a handful of queries for any number of units
        (budget: 1,000 units in less than 5 s)."""
        Line = self.env['tk.resort.reservation.line']
        Unit = self.env['tk.resort.unit']
        # today's occupancy comes from the bookings, which may have changed since it was last read
        Unit.invalidate_model(['occupancy', 'arrival_today'])
        in_property = [('property_id', '=', prop.id), ('unit_id', '!=', False)]
        existing = {(task.unit_id.id, task.kind): task
                    for task in self.search([('property_id', '=', prop.id), ('date', '=', day)])}
        wanted = {}                     # (unit id, kind): reservation id
        for line in Line.search(in_property + [('date_to', '=', day), ('state', '=', 'checked_out')]):
            wanted.setdefault((line.unit_id.id, 'departure'), line.reservation_id.id)
        serviced = Unit
        every = prop.tk_hk_stayover_every
        if every:
            staying = Line.search(in_property + [('state', '=', 'checked_in'), ('date_from', '<', day),
                                                 ('date_to', '>', day)])
            for line in staying.filtered(lambda line: (day - line.date_from).days % every == 0):
                wanted.setdefault((line.unit_id.id, 'stayover'), line.reservation_id.id)
                if (line.unit_id.id, 'stayover') not in existing:
                    serviced |= line.unit_id
        # a stay-over makes the unit dirty, once (generating twice a day does not undo the cleaning)
        serviced._tk_set_hk_state('dirty')
        arrivals = Line.search(in_property + [('date_from', '=', day), ('state', 'in', ('hold', 'confirmed'))])
        open_work = {unit_id for (unit_id, _kind), task in existing.items() if task.state in ('todo', 'in_progress')}
        open_work |= {unit_id for (unit_id, kind) in wanted if (unit_id, kind) not in existing}
        for line in arrivals.filtered(lambda line: not line.unit_id.hk_ready):
            key = (line.unit_id.id, 'arrival')
            if key in existing or line.unit_id.id not in open_work:
                wanted.setdefault(key, line.reservation_id.id)
        arriving = set(arrivals.unit_id.ids)
        new_vals = [{'unit_id': unit_id, 'date': day, 'kind': kind, 'reservation_id': reservation_id,
                     'priority': '1' if unit_id in arriving else '0'}
                    for (unit_id, kind), reservation_id in wanted.items() if (unit_id, kind) not in existing]
        tasks = self._tk_quiet().create(new_vals) if new_vals else self.browse()
        tasks |= self.browse([existing[key].id for key in wanted if key in existing])
        self.search([('property_id', '=', prop.id), ('date', '=', day), ('state', 'in', ('todo', 'in_progress')),
                     ('priority', '=', '0'), ('unit_id', 'in', list(arriving))]).write({'priority': '1'})
        return tasks


class TkResortUnitBlock(models.Model):
    _inherit = 'tk.resort.unit.block'

    def _tk_unit_back(self):
        super()._tk_unit_back()
        # maintenance finishes the works; housekeeping owns the tasks
        Task = self.env['tk.resort.hk.task'].sudo()
        for block in self.filtered(lambda block: block.kind == 'out_of_order'):
            Task._tk_ensure(block.unit_id, block.property_id.business_date, 'deep')


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    def write(self, vals):
        leaving = self.filtered(lambda r: r.state == 'checked_in') if vals.get('state') == 'checked_out' else self.browse()
        res = super().write(vals)
        # the front desk checks out; housekeeping owns the tasks
        Task = self.env['tk.resort.hk.task'].sudo()
        for reservation in leaving:
            day = reservation.property_id.business_date
            for line in reservation.line_ids.filtered('unit_id'):
                line.unit_id._tk_set_hk_state('dirty')
                Task._tk_ensure(line.unit_id, day, 'departure', reservation)
        return res


class TkResortNightAudit(models.Model):
    _inherit = 'tk.resort.night.audit'

    @api.model
    def _tk_run(self, prop, automatic=False):
        audit = super()._tk_run(prop, automatic=automatic)
        # the new day's work: stay-overs of the units still occupied, units to prepare for arrivals
        self.env['tk.resort.hk.task'].sudo()._tk_generate(prop, prop.business_date)
        return audit


class TkResortHkTaskDemo(models.Model):
    _inherit = 'tk.resort.hk.task'

    @api.model
    def _tk_demo_housekeeping(self):
        """Demo data: today's work for both resorts, part of it for the demo housekeeper; a unit out of order
        through a maintenance request (a unit free those nights), one out of service, two items found."""
        housekeeper = self.env.ref('tk_resort.user_housekeeper', raise_if_not_found=False)
        Availability = self.env['tk.resort.availability']
        for xmlid in ('tk_resort.property_azl', 'tk_resort.property_crl'):
            prop = self.env.ref(xmlid, raise_if_not_found=False)
            if not prop:
                continue
            day = prop.business_date
            units = self.env['tk.resort.unit'].search([('property_id', '=', prop.id), ('booking_mode', '=', 'night')])
            # a few units left dirty by last night's departures
            for unit in units.filtered(lambda unit: unit.occupancy == 'vacant')[:3]:
                unit._tk_set_hk_state('dirty')
                self._tk_ensure(unit, day, 'departure')
            tasks = self._tk_generate(prop, day) | self.search([('property_id', '=', prop.id), ('date', '=', day)])
            if housekeeper:
                tasks[: max(1, len(tasks) // 2)].write({'user_id': housekeeper.id})
            free_units = units.filtered(
                lambda unit: unit in Availability._tk_free_units(unit.unit_type_id, day, day + timedelta(days=3)))
            if free_units and 'maintenance.request' in self.env:
                self.env['maintenance.request'].create({
                    'name': self.env._("Deck boards replaced") if xmlid.endswith('azl') else self.env._("Roof leak"),
                    'tk_unit_id': free_units[0].id, 'tk_block_kind': 'out_of_order', 'tk_block_from': day,
                    'tk_block_to': day + timedelta(days=3), 'maintenance_type': 'corrective', 'priority': '3',
                })
            if len(free_units) > 1:
                self.env['tk.resort.unit.block'].create({
                    'unit_id': free_units[1].id, 'kind': 'out_of_service', 'date_from': day,
                    'date_to': day + timedelta(days=2), 'reason': self.env._("TV not working"),
                })
            Item = self.env['tk.resort.lost.found']
            Item.create({'description': self.env._("Black sunglasses in a brown case"), 'category': 'other',
                         'property_id': prop.id, 'unit_id': units[:1].id, 'storage': 'Shelf A2',
                         'found_by_id': housekeeper.id if housekeeper else self.env.uid})
            Item.create({'description': self.env._("Phone charger"), 'category': 'electronics',
                         'property_id': prop.id, 'place': self.env._("Pool bar"), 'storage': 'Box 3'})
