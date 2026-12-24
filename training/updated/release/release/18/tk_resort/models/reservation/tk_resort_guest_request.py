# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""What a guest asks during the stay (towels, a repair, a late check-out, a taxi), from the desk, the phone or
the guest app. Each kind of request goes to a team; the teams' layers take it from there (`_tk_dispatch`):
housekeeping makes it a task, maintenance a repair request. Done, the guest is told (`_tk_notify_guest`)."""
from datetime import timedelta

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.osv import expression
from odoo.tools.misc import format_datetime, format_time

TEAMS = [('front_desk', 'Front Desk'), ('housekeeping', 'Housekeeping'), ('maintenance', 'Maintenance'),
         ('concierge', 'Concierge')]


class TkResortRequestType(models.Model):
    _name = 'tk.resort.request.type'
    _description = 'Guest Request Type'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    team = fields.Selection(TEAMS, required=True, default='front_desk')
    icon = fields.Char(default='fa-bell', help="Font Awesome icon shown in the guest app, e.g. fa-bath.")
    placeholder = fields.Char(translate=True, help="Example shown to the guest, e.g. \"Two extra towels\".")
    response_minutes = fields.Integer(string='Answer Within', default=30, help="Minutes. Late after that.")
    guest_visible = fields.Boolean(string='In the Guest App', default=True)


class TkResortGuestRequest(models.Model):
    _name = 'tk.resort.guest.request'
    _description = 'Guest Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'state_order, deadline, id'
    _check_company_auto = True

    name = fields.Char(string='Reference', readonly=True, copy=False, default='/')
    reservation_id = fields.Many2one('tk.resort.reservation', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='reservation_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='reservation_id.company_id', store=True, index=True)
    partner_id = fields.Many2one(related='reservation_id.partner_id', string='Guest', store=True, index=True)
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', check_company=True,
                              compute='_compute_unit_id', store=True, readonly=False, precompute=True,
                              domain="[('id', 'in', reservation_unit_ids)]")
    reservation_unit_ids = fields.Many2many('tk.resort.unit', compute='_compute_reservation_unit_ids')
    type_id = fields.Many2one('tk.resort.request.type', string='Request', required=True, ondelete='restrict')
    team = fields.Selection(related='type_id.team', store=True, index=True)
    description = fields.Text(help="What the guest asks, in their words.")
    source = fields.Selection([('desk', 'Front Desk'), ('phone', 'Phone'), ('guest_app', 'Guest App'),
                               ('kiosk', 'Kiosk')], default='desk', required=True)
    state = fields.Selection([('new', 'New'), ('in_progress', 'In Progress'), ('done', 'Done'),
                              ('cancelled', 'Cancelled')], default='new', required=True, tracking=True, index=True,
                             group_expand=True)
    state_order = fields.Integer(compute='_compute_state_order', store=True)
    user_id = fields.Many2one('res.users', string='Taken By', tracking=True, domain="[('share', '=', False)]")
    deadline = fields.Datetime(compute='_compute_deadline', store=True, readonly=False, precompute=True)
    done_at = fields.Datetime(readonly=True, copy=False)
    is_late = fields.Boolean(compute='_compute_is_late', search='_search_is_late', string='Late')
    res_model = fields.Char(string='Handled In', readonly=True, copy=False)
    res_id = fields.Many2oneReference(model_field='res_model', readonly=True, copy=False)
    # the desk's board: the card's icon, the guest's VIP level, how long the guest waits and the time promised
    type_icon = fields.Char(related='type_id.icon', string='Request Icon')
    vip_level_id = fields.Many2one(related='partner_id.tk_vip_level_id', string='VIP Level')
    tk_wait_label = fields.Char(compute='_compute_tk_board_labels', string='Waiting')
    tk_due_label = fields.Char(compute='_compute_tk_board_labels', string='Promised')
    tk_due_state = fields.Selection([('late', 'Late'), ('soon', 'Due Within the Hour'), ('later', 'On Time'),
                                     ('closed', 'Closed')], compute='_compute_tk_board_labels', string='Answer')

    @api.depends('reservation_id.line_ids.unit_id')
    def _compute_reservation_unit_ids(self):
        for request in self:
            request.reservation_unit_ids = request.reservation_id.line_ids.unit_id

    @api.depends('reservation_id')
    def _compute_unit_id(self):
        for request in self:
            units = request.reservation_id.line_ids.unit_id
            if request.unit_id not in units:
                request.unit_id = units[:1]

    @api.depends('state')
    def _compute_state_order(self):
        order = {'new': 0, 'in_progress': 1, 'done': 2, 'cancelled': 3}
        for request in self:
            request.state_order = order.get(request.state, 9)

    @api.depends('type_id')
    def _compute_deadline(self):
        for request in self:
            start = request.create_date or fields.Datetime.now()
            request.deadline = start + timedelta(minutes=request.type_id.response_minutes or 30)

    @api.depends('deadline', 'state')
    def _compute_is_late(self):
        now = fields.Datetime.now()
        for request in self:
            request.is_late = request.state in ('new', 'in_progress') and bool(request.deadline) \
                and request.deadline < now

    def _search_is_late(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            return NotImplemented  # Odoo asks again with = / != (it tries its 'in' form first)
        late = [('state', 'in', ('new', 'in_progress')), ('deadline', '<', fields.Datetime.now())]
        return late if (operator == '=') == value else ['!', '&'] + late

    def _tk_duration(self, minutes):
        """"35 min", "2 h 05", "3 d 4 h": how long, in the board's words."""
        days, rest = divmod(max(int(minutes), 0), 1440)
        hours, minutes = divmod(rest, 60)
        if days:
            return self.env._("%(days)s d %(hours)s h", days=days, hours=hours) if hours \
                else self.env._("%(days)s d", days=days)
        if hours:
            return self.env._("%(hours)s h %(minutes)s", hours=hours, minutes=str(minutes).zfill(2)) if minutes \
                else self.env._("%(hours)s h", hours=hours)
        return self.env._("%(minutes)s min", minutes=minutes)

    @api.depends('state', 'create_date', 'deadline', 'done_at')
    def _compute_tk_board_labels(self):
        """How long the guest has waited (or how long it took), and the time promised: late by, due in, by."""
        now = fields.Datetime.now()
        today = fields.Datetime.context_timestamp(self, now).date()
        for request in self:
            wait = due = ''
            due_state = 'closed'
            if request.state == 'done' and request.create_date and request.done_at:
                wait = self.env._("Done in %(time)s", time=request._tk_duration(
                    (request.done_at - request.create_date).total_seconds() // 60))
            elif request.state in ('new', 'in_progress'):
                if request.create_date:
                    waited = (now - request.create_date).total_seconds() // 60
                    wait = self.env._("Waiting %(time)s", time=request._tk_duration(waited)) if waited >= 1 \
                        else self.env._("Just asked")
                if request.deadline:
                    left = (request.deadline - now).total_seconds() / 60
                    if left < 0:
                        due_state, due = 'late', self.env._("Late by %(time)s", time=request._tk_duration(-left))
                    elif left <= 60:
                        due_state, due = 'soon', self.env._("Due in %(time)s", time=request._tk_duration(left))
                    else:
                        local = fields.Datetime.context_timestamp(self, request.deadline)
                        when = format_time(self.env, request.deadline, time_format='short') \
                            if local.date() == today else format_datetime(self.env, request.deadline, dt_format='short')
                        due_state, due = 'later', self.env._("By %(time)s", time=when)
            request.tk_wait_label, request.tk_due_label, request.tk_due_state = wait, due, due_state

    @api.depends('name', 'type_id')
    def _compute_display_name(self):
        for request in self:
            request.display_name = f"{request.name} · {request.type_id.name}" if request.type_id else request.name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('tk.resort.guest.request') or '/'
        requests = super().create(vals_list)
        for request in requests:
            if request.reservation_id.state not in ('confirmed', 'checked_in'):
                raise UserError(self.env._("Requests are for confirmed and in-house stays."))
            # noted on the reservation for whoever takes the request (housekeeping and others only read it)
            request.reservation_id.sudo().message_post(body=self.env._(
                "Request %(request)s: %(type)s. %(description)s", request=request.name, type=request.type_id.name,
                description=request.description or ''))
        requests._tk_dispatch()
        return requests

    def _tk_dispatch(self):
        """Hand the requests to their team. Here: nothing; housekeeping and maintenance add their part."""
        return True

    def _tk_notify_guest(self, message):
        """Tell the guest how their request goes. Here: nothing; the guest app sends it to the phone."""
        return True

    def action_start(self):
        for request in self.filtered(lambda r: r.state == 'new'):
            request.write({'state': 'in_progress', 'user_id': request.user_id.id or self.env.user.id})
        return True

    def action_done(self):
        for request in self.filtered(lambda r: r.state in ('new', 'in_progress')):
            request.write({'state': 'done', 'done_at': fields.Datetime.now(),
                           'user_id': request.user_id.id or self.env.user.id})
            request._tk_notify_guest(self.env._("Done: %(type)s.", type=request.type_id.name))
        return True

    def action_cancel(self):
        self.filtered(lambda r: r.state in ('new', 'in_progress')).write({'state': 'cancelled'})
        return True

    def tk_board_move(self, state):
        """A card dropped in another column of the desk's board: the step that leads there (Start, Done,
        Cancel), never a bare change of state. A closed request stays closed and nothing goes back to New."""
        steps = {'in_progress': 'action_start', 'done': 'action_done', 'cancelled': 'action_cancel'}
        for request in self.filtered(lambda r: r.state != state):
            if request.state in ('done', 'cancelled'):
                raise UserError(self.env._(
                    "%(request)s is closed. If the guest asks again, add a new request.", request=request.name))
            if state not in steps:
                raise UserError(self.env._(
                    "%(request)s is already being handled: it does not go back to New.", request=request.name))
            getattr(request, steps[state])()
        return True

    @api.model
    def tk_board_summary(self, domain=None):
        """The strip above the desk's board, for the requests it shows (its search): requests per state, how many
        are late, due within the hour and done today, the longest wait, and the open ones by team and by kind."""
        domain = domain or []
        now = fields.Datetime.now()
        midnight = fields.Datetime.context_timestamp(self, now).replace(hour=0, minute=0, second=0, microsecond=0)
        midnight = midnight.astimezone(pytz.utc).replace(tzinfo=None)
        counts = dict.fromkeys(('new', 'in_progress', 'done', 'cancelled'), 0)
        for state, count in self._read_group(domain, ['state'], ['__count']):
            counts[state] = count
        open_domain = expression.AND([domain, [('state', 'in', ('new', 'in_progress'))]])
        late_domain = expression.AND([open_domain, [('deadline', '<', now)]])
        oldest = self.search(open_domain, order='create_date asc, id asc', limit=1)
        team_order = [key for key, _label in TEAMS]
        team_labels = dict(self._fields['team']._description_selection(self.env))
        late_by_team = dict(self._read_group(late_domain, ['team'], ['__count']))
        teams = sorted(({'key': team, 'label': team_labels.get(team, ''), 'open': count,
                         'late': late_by_team.get(team, 0)}
                        for team, count in self._read_group(open_domain, ['team'], ['__count'])),
                       key=lambda row: team_order.index(row['key']) if row['key'] in team_order else len(team_order))
        late_by_type = dict(self._read_group(late_domain, ['type_id'], ['__count']))
        kinds = sorted(self._read_group(open_domain, ['type_id'], ['__count']),
                       key=lambda row: (-row[1], row[0].sequence, row[0].id))
        return {
            'counts': counts,
            'open': counts['new'] + counts['in_progress'],
            'late': self.search_count(late_domain),
            'soon': self.search_count(expression.AND([open_domain, [('deadline', '>=', now),
                                                                ('deadline', '<=', now + timedelta(hours=1))]])),
            'done_today': self.search_count(expression.AND([domain, [('state', '=', 'done'),
                                                                     ('done_at', '>=', midnight)]])),
            'longest': int((now - oldest.create_date).total_seconds() // 60) if oldest.create_date else 0,
            'teams': teams,
            'types': [{'id': kind.id, 'name': kind.name, 'icon': kind.icon or 'fa-bell', 'open': count,
                       'late': late_by_type.get(kind, 0)} for kind, count in kinds[:6]],
        }

    @api.model
    def web_read_group(self, *args, **kwargs):
        """On the board, done and cancelled requests wait in folded columns (counted, not loaded)."""
        result = super().web_read_group(*args, **kwargs)
        groups = result.get('groups') if isinstance(result, dict) else None
        if groups and all('state' in group for group in groups):
            for group in groups:
                group['__fold'] = group.get('state') in ('done', 'cancelled')
        return result

    def action_open_handler(self):
        """The task or repair request the request became."""
        self.ensure_one()
        if not self.res_model or not self.res_id:
            return False
        return {'type': 'ir.actions.act_window', 'res_model': self.res_model, 'res_id': self.res_id,
                'view_mode': 'form'}


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    request_ids = fields.One2many('tk.resort.guest.request', 'reservation_id', string='Guest Requests')
    request_open_count = fields.Integer(compute='_compute_request_open_count', string='Open Requests')

    @api.depends('request_ids.state')
    def _compute_request_open_count(self):
        for reservation in self:
            reservation.request_open_count = len(reservation.request_ids.filtered(
                lambda r: r.state in ('new', 'in_progress')))

    def action_open_requests(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_resort.tk_resort_guest_request_action')
        action.update(domain=[('reservation_id', '=', self.id)],
                      context={'default_reservation_id': self.id})
        return action
