# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models

REVIEW_NOTICE_DAYS = 7


class TkIsoReviewMixin(models.AbstractModel):
    """A review date; the owner gets an activity a week before it (one open activity at a time)."""
    _name = "tk.iso.review.mixin"
    _description = "ISO Periodic Review"

    review_on = fields.Date(string="Next Review")
    is_review_due = fields.Boolean(string="Review Due", compute="_compute_is_review_due",
                                   search="_search_is_review_due")

    def _compute_is_review_due(self):
        today = fields.Date.context_today(self)
        for record in self:
            record.is_review_due = bool(record.review_on) and record.review_on <= today

    def _search_is_review_due(self, operator, value):
        if operator not in ("=", "!=") or not isinstance(value, bool):
            return NotImplemented
        due = [("review_on", "<=", fields.Date.context_today(self))]
        return due if (operator == "=") == value else ["|", ("review_on", "=", False), ("review_on", ">", fields.Date.context_today(self))]

    def _iso_review_responsible(self):
        self.ensure_one()
        return self.owner_id if "owner_id" in self._fields and self.owner_id else self.create_uid

    @api.model
    def _cron_review_reminders(self):
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_review")
        limit = fields.Date.today() + timedelta(days=REVIEW_NOTICE_DAYS)
        for model_name in sorted(self._inherit_children):
            Model = self.env[model_name].sudo()
            if Model._abstract:
                continue
            records = Model.search([("review_on", "!=", False), ("review_on", "<=", limit)], order="id")
            for record in records:
                if record.activity_ids.filtered(lambda a: a.activity_type_id == activity_type):
                    continue
                record.activity_schedule(
                    activity_type_id=activity_type.id, date_deadline=record.review_on,
                    summary=_("Review %(name)s", name=record.display_name),
                    user_id=record._iso_review_responsible().id)
            if self.env.context.get("cron_id"):
                self.env["ir.cron"]._commit_progress(len(records))
