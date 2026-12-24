"""D3: alerts and escalation of the website orders.

Settings per website on its global HAL page (HAL Website › Online Orders › Alerts & Escalation). A website order is
watched from the moment the customer places it (paid, or waiting for its payment) until someone clicks
**Acknowledge** on it, its delivery is done (setting) or it is cancelled. A scheduled action sends the new order
alert, then the level 1 and level 2 escalations when nobody acknowledged the order in time. Staff are alerted with
Odoo's own notifications (Discuss inbox or email, as each user chose) on the order's chatter.
"""
import logging

import pytz
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.tools.misc import format_datetime, formatLang

_logger = logging.getLogger(__name__)

PLACED_STATES = ('sent', 'sale')
WAITING_DOMAIN = [('hal_placed_date', '!=', False), ('hal_ack_date', '=', False), ('state', 'in', PLACED_STATES)]


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    hal_placed_date = fields.Datetime(
        string='Placed on the Website', readonly=True, copy=False, index=True,
        help='When the customer placed the order on the website (paid, or waiting for its payment): the alert and '
             'escalation clock starts here.')
    hal_alert_date = fields.Datetime(string='New Order Alert Sent', readonly=True, copy=False)
    hal_ack_date = fields.Datetime(string='Acknowledged On', readonly=True, copy=False)
    hal_ack_user_id = fields.Many2one('res.users', string='Acknowledged By', readonly=True, copy=False,
                                      help='Empty with a date: handled by the delivery.')
    hal_esc_level = fields.Integer(string='Escalation Level', readonly=True, copy=False,
                                   help='0: none yet, 1: level 1 sent, 2: level 2 sent.')
    hal_esc_date = fields.Datetime(string='Last Escalation', readonly=True, copy=False)
    hal_esc_activity_id = fields.Many2one('mail.activity', string='Escalation To-Do', readonly=True, copy=False,
                                          ondelete='set null')
    hal_waiting = fields.Boolean(string='Waiting for Acknowledgement', compute='_compute_hal_waiting')

    @api.depends('hal_placed_date', 'hal_ack_date', 'state')
    def _compute_hal_waiting(self):
        for order in self:
            order.hal_waiting = bool(order.hal_placed_date and not order.hal_ack_date
                                     and order.state in PLACED_STATES)

    def write(self, vals):
        placed = self.browse()
        if vals.get('state') in PLACED_STATES:
            placed = self.filtered(lambda o: o.website_id and o.state == 'draft' and not o.hal_placed_date)
        result = super().write(vals)
        if placed:
            placed.sudo().write({'hal_placed_date': fields.Datetime.now()})
            cron = self.env.ref('tk_hal_website.ir_cron_hal_order_watch', raise_if_not_found=False)
            if cron:
                cron.sudo()._trigger()                # the new order alert goes out within a minute
        return result

    # ------------------------------------------------------------------ acknowledgement
    def action_hal_acknowledge(self):
        """Someone takes care of the website order: no more escalation, the escalation to-do is done."""
        for order in self.filtered('hal_waiting'):
            order._hal_mark_handled(self.env.user, _('Acknowledged by %s.', self.env.user.name))
        return True

    def _hal_mark_handled(self, user, note):
        self.ensure_one()
        self.sudo().write({'hal_ack_date': fields.Datetime.now(), 'hal_ack_user_id': user.id or False})
        activity = self.sudo().hal_esc_activity_id
        if activity:
            activity.action_feedback(feedback=note)
        self.sudo().message_post(body=note, subtype_xmlid='mail.mt_note')

    def _hal_is_delivered(self):
        self.ensure_one()
        return self.delivery_status == 'full'

    # ------------------------------------------------------------------ scheduled check
    @api.model
    def _cron_hal_order_watch(self):
        """New order alerts and escalations of the website orders still waiting, website by website."""
        now = fields.Datetime.now()
        for website in self.env['website'].sudo().search([]):
            page = website.hal_page('global')
            if not page:
                continue
            orders = self.sudo().search([('website_id', '=', website.id)] + WAITING_DOMAIN, order='hal_placed_date')
            for order in orders:
                try:
                    with self.env.cr.savepoint():
                        order.with_company(order.company_id)._hal_watch(page, now)
                except Exception:
                    _logger.exception("HAL order alerts: order %s could not be checked", order.name)

    def _hal_watch(self, page, now):
        self.ensure_one()
        if page.ord_esc_delivery_done and self._hal_is_delivered():
            self._hal_mark_handled(self.env['res.users'], _('Delivered: the order needs no acknowledgement any more.'))
            return
        if page.ord_alert_on and not self.hal_alert_date:
            self._hal_send_alert(page, page.ord_alert_user_ids, 'ord_alert_subject', 'ord_alert_body')
            self.hal_alert_date = now
        if not page.ord_esc_on:
            return
        hours = self._hal_waiting_hours(page, now)
        if self.hal_esc_level < 1 and hours >= page.ord_esc1_hours:
            users = self._hal_send_alert(page, page.ord_esc1_user_ids, 'ord_esc_subject', 'ord_esc_body',
                                         page.ord_esc1_hours, level=1)
            if page.ord_esc1_activity:
                self._hal_escalation_todo(users, page.ord_esc1_hours)
            self.write({'hal_esc_level': 1, 'hal_esc_date': now})
        if self.hal_esc_level < 2 and page.ord_esc2_user_ids and hours >= page.ord_esc2_hours:
            self._hal_send_alert(page, page.ord_esc2_user_ids, 'ord_esc_subject', 'ord_esc_body',
                                 page.ord_esc2_hours, level=2)
            self.write({'hal_esc_level': 2, 'hal_esc_date': now})

    def _hal_waiting_hours(self, page, now):
        """Hours since the order was placed: working hours of the company's schedule, or every hour."""
        self.ensure_one()
        calendar = self.company_id.resource_calendar_id
        if page.ord_esc_working_hours and calendar:
            return calendar.get_work_hours_count(pytz.utc.localize(self.hal_placed_date), pytz.utc.localize(now),
                                                 compute_leaves=True)
        return (now - self.hal_placed_date).total_seconds() / 3600

    # ------------------------------------------------------------------ messages
    def _hal_alert_users(self, users):
        """The people chosen in the settings, else the salesperson and the leader of the sales team."""
        self.ensure_one()
        users = users or (self.user_id | self.team_id.user_id)
        return users.filtered(lambda u: u.active and not u.share)

    def _hal_alert_words(self, hours=0):
        self.ensure_one()
        return {
            '{order}': self.name,
            '{customer}': self.partner_id.display_name or '',
            '{amount}': formatLang(self.env, self.amount_total, currency_obj=self.currency_id),
            '{website}': self.website_id.name or '',
            '{hours}': ('%g' % hours) if hours else '',
        }

    def _hal_send_alert(self, page, users, subject_field, body_field, hours=0, level=0):
        """Post the alert on the order's chatter, notifying the people to alert. Returns them."""
        self.ensure_one()
        users = self._hal_alert_users(users)
        subject = ' '.join(str(page.hal_v(subject_field) or '').split())
        body = str(page.hal_v(body_field) or '')
        for key, value in self._hal_alert_words(hours).items():
            subject = subject.replace(key, value)
            body = body.replace(key, escape(value))
        if level:
            subject = _('Level %(level)s: %(subject)s', level=level, subject=subject)
        if not users:
            body += str(Markup('<p><i>%s</i></p>') % _('Nobody to alert: choose people in HAL Website › Online '
                                                       'Orders, or give the order a salesperson.'))
            _logger.warning("HAL order alerts: nobody to alert for order %s", self.name)
        # the subject again in bold: the chatter and Discuss do not always show a note's subject
        self.message_post(body=Markup('<p><b>%s</b></p>') % subject + Markup(body) + self._hal_alert_details(),
                          subject=subject, partner_ids=users.partner_id.ids, subtype_xmlid='mail.mt_note')
        return users

    def _hal_alert_details(self):
        """The order at a glance, under the text of the alert."""
        self.ensure_one()
        tx = self.transaction_ids.filtered(lambda t: t.state in ('done', 'authorized', 'pending')).sorted('id')[-1:]
        if tx:
            state = dict(tx._fields['state']._description_selection(self.env)).get(tx.state)
            payment = '%s (%s)' % (state, tx.provider_id.name)
        else:
            payment = _('No online payment')
        tz = self.company_id.partner_id.tz or self.env.user.tz or 'UTC'
        lines = self.order_line.filtered(lambda line: not line.display_type and line.product_id)
        rows = [
            (_('Order'), self.name),
            (_('Customer'), self.partner_id.display_name or ''),
            (_('Email'), self.partner_id.email or ''),
            (_('Phone'), self.partner_id.phone or ''),
            (_('Total'), formatLang(self.env, self.amount_total, currency_obj=self.currency_id)),
            (_('Payment'), payment),
            (_('Placed on'), format_datetime(self.env, self.hal_placed_date, tz=tz)),
            (_('Products'), ', '.join('%s × %g' % (line.product_id.display_name, line.product_uom_qty)
                                      for line in lines)),
        ]
        return Markup('<table>%s</table>') % Markup('').join(
            Markup('<tr><td><b>%s</b>&#160;</td><td>%s</td></tr>') % (label, value) for label, value in rows if value)

    def _hal_escalation_todo(self, users, hours):
        """Level 1 to-do on the order, for its salesperson (else the first person alerted)."""
        self.ensure_one()
        user = self.user_id if self.user_id and not self.user_id.share else users[:1]
        if not user:
            return
        activity = self.sudo().activity_schedule(
            'mail.mail_activity_data_todo', user_id=user.id,
            summary=_('Acknowledge website order %s', self.name),
            note=_('Nobody has acknowledged this website order for %s hours. Take care of it, then click '
                   'Acknowledge.', '%g' % hours))
        self.hal_esc_activity_id = activity
