"""Spam protection of the website forms (P11), on top of the hidden spam trap field.

- Every form carries the signed time its page was opened (hal_t). A form sent without a valid one
  (a robot posting straight to the route) is dropped; one sent within a few seconds of opening the
  page gets "please wait"; a page left open for days is reloaded.
- Per visitor (hashed IP address, never stored as is): at most 5 forms in 10 minutes and 20 a day.
  Local / private addresses are not counted: behind a reverse proxy without Odoo's proxy_mode every
  visitor would have the proxy's address (the per-session limit of the form route still applies).
"""
import hashlib
import hmac
import ipaddress
import time
from datetime import timedelta

from odoo import api, fields, models

MAX_AGE = 2 * 86400                 # a page open longer than this is reloaded before sending
LIMITS = ((600, 5), (86400, 20))    # (seconds, forms) per visitor


class HalFormThrottle(models.Model):
    _name = 'hal.form.throttle'
    _description = 'HAL Website Form Sent (spam limit)'
    _order = 'stamp desc'

    visitor = fields.Char(required=True, index=True, help='Hash of the visitor\'s IP address.')
    stamp = fields.Datetime(required=True, index=True, default=fields.Datetime.now)

    def _hal_secret(self):
        return (self.env['ir.config_parameter'].sudo().get_param('database.secret') or '').encode()

    def _hal_sign(self, value):
        return hmac.new(self._hal_secret(), ('hal-form:%s' % value).encode(), hashlib.sha256).hexdigest()[:24]

    @api.model
    def _hal_token(self, age=0):
        """The signed time a form is shown (age: seconds ago, for tests)."""
        stamp = str(int(time.time()) - int(age))
        return '%s.%s' % (stamp, self._hal_sign(stamp))

    @api.model
    def _hal_min_seconds(self):
        try:
            return max(0, int(self.env['ir.config_parameter'].sudo().get_param('tk_hal_website.form_min_seconds', 3)))
        except ValueError:
            return 3

    @api.model
    def _hal_check_token(self, token):
        """'ok', 'fast' (sent too soon after opening the page), 'old' (page open for days) or 'bad'."""
        stamp, _sep, signature = (token or '').partition('.')
        if not stamp.isdigit() or not hmac.compare_digest(signature, self._hal_sign(stamp)):
            return 'bad'
        age = time.time() - int(stamp)
        if age < self._hal_min_seconds():
            return 'fast'
        return 'old' if age > MAX_AGE else 'ok'

    @api.model
    def _hal_visitor(self, address):
        """Hash of a public IP address, or False (local / private / unknown: not counted)."""
        try:
            ip = ipaddress.ip_address((address or '').strip())
        except ValueError:
            return False
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified:
            return False
        return hmac.new(self._hal_secret(), b'hal-visitor:' + ip.packed, hashlib.sha256).hexdigest()[:32]

    @api.model
    def _hal_allowed(self, visitor):
        if not visitor:
            return True
        now = fields.Datetime.now()
        return all(self.search_count([('visitor', '=', visitor), ('stamp', '>', now - timedelta(seconds=window))]) < limit
                   for window, limit in LIMITS)

    @api.model
    def _hal_count(self, visitor):
        if visitor:
            self.create({'visitor': visitor})

    @api.autovacuum
    def _gc_hal_form_throttle(self):
        self.search([('stamp', '<', fields.Datetime.now() - timedelta(days=2))]).unlink()
