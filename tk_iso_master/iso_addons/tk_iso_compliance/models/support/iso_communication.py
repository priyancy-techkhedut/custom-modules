# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models

FREQUENCIES = {
    "weekly": relativedelta(weeks=1),
    "monthly": relativedelta(months=1),
    "quarterly": relativedelta(months=3),
    "yearly": relativedelta(years=1),
}


class TkIsoCommunication(models.Model):
    """The communication plan (clause 7.4): what, to whom, how, how often and who does it.
    The next due date is the review date, so the owner gets the usual reminder."""
    _name = "tk.iso.communication"
    _description = "Communication Plan Line"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin", "tk.iso.clause.mixin",
                "tk.iso.review.mixin"]
    _order = "direction, subject"
    _check_company_auto = True

    _iso_audited_fields = ("subject", "audience", "direction", "channel", "frequency", "owner_id", "last_done_on")

    subject = fields.Char(string="What", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    direction = fields.Selection([("internal", "Internal"), ("external", "External")], string="Direction",
                                 required=True, default="internal")
    audience = fields.Char(string="To Whom", required=True)
    channel = fields.Selection([
        ("meeting", "Meeting"),
        ("email", "Email"),
        ("notice_board", "Notice board"),
        ("intranet", "Intranet or portal"),
        ("report", "Report"),
        ("other", "Other"),
    ], string="How", required=True, default="meeting")
    frequency = fields.Selection([
        ("weekly", "Weekly"),
        ("monthly", "Monthly"),
        ("quarterly", "Quarterly"),
        ("yearly", "Yearly"),
        ("as_needed", "When needed"),
    ], string="How Often", required=True, default="monthly")
    owner_id = fields.Many2one("res.users", string="Who", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    last_done_on = fields.Date(string="Last Done", tracking=True)
    active = fields.Boolean(default=True)

    @api.depends("subject", "audience")
    def _compute_display_name(self):
        for line in self:
            line.display_name = f"{line.subject} → {line.audience}"

    def action_done_today(self):
        """Record that the communication happened today; the next due date follows the frequency."""
        today = fields.Date.context_today(self)
        for line in self:
            step = FREQUENCIES.get(line.frequency)
            line.write({"last_done_on": today, "review_on": today + step if step else False})
            line.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_review"],
                                   feedback=_("Done on %(day)s", day=today))
        return True
