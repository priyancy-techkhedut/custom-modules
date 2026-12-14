# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The controlled document's header: revision, next review, how many have read the effective version, copies to
retrieve, the approval steps of the version in progress and who still has to read."""
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.tools.misc import format_date

IN_PROGRESS = ("draft", "review", "approval", "approved")
SHOWN_READERS = 6


class TkIsoDocument(models.Model):
    _inherit = "tk.iso.document"

    tk_iso_header_html = fields.Html(string="Where It Stands", compute="_compute_tk_iso_header_html", sanitize=False)

    @api.depends_context("uid", "lang")
    @api.depends("revision_label", "effective_on", "review_on", "state", "effective_version_id.ack_ids.state",
                 "distribution_ids.outdated", "distribution_ids.retrieved_on", "version_ids.state",
                 "version_ids.approval_ids.state")
    def _compute_tk_iso_header_html(self):
        today = fields.Date.context_today(self)
        for document in self:
            document.tk_iso_header_html = document._tk_iso_render_header(today) if document.id else False

    def _tk_iso_date(self, value):
        return format_date(self.env, value, date_format="MMM d, y") if value else ""

    def _tk_iso_render_header(self, today):
        def figure(label, value, note="", ring=None):
            ring_html = Markup("")
            if ring is not None:
                done, total = ring
                ring_html = Markup('<span class="o_tki_ring o_tki_ring_one" style="--s: 3.6rem; --a: %s%%">'
                                   '<span style="font-size: 0.8rem">%s/%s</span></span>') % (
                    round(100 * done / total) if total else 0, done, total)
            return Markup('<div class="o_tki_card o_tki_kpi%s">%s<span class="d-grid"><span class="o_tki_lbl">%s</span>'
                          '<span class="o_tki_v">%s</span><span class="o_tki_s">%s</span></span></div>') % (
                " o_tk_iso_kpi_ring" if ring is not None else "", ring_html, label, value, note)

        states = dict(self._fields["state"]._description_selection(self.env))
        figures = [figure(_("Revision"), self.revision_label or "-",
                          _("%(state)s since %(date)s", state=states.get(self.state, ""),
                            date=self._tk_iso_date(self.effective_on)) if self.effective_on else
                          states.get(self.state, ""))]
        if self.review_on:
            days = (self.review_on - today).days
            if days < 0:
                value, note = Markup('<span class="text-danger">%s</span>') % _("Due"), self._tk_iso_date(self.review_on)
            elif days > 60:
                value = _("%(months)s months", months=round(days / 30.4)) if days < 730 else \
                    _("%(years)s years", years=round(days / 365.25))
                note = self._tk_iso_date(self.review_on)
            else:
                value, note = _("%(days)s days", days=days), self._tk_iso_date(self.review_on)
            figures.append(figure(_("Next review"), value, note))
        acks = self.effective_version_id.ack_ids
        pending = acks.filtered(lambda ack: ack.state == "pending")
        if acks:
            figures.append(figure(_("Read"), "", _("%(count)s still to read", count=len(pending)) if pending
                                  else _("Everyone has read it"), ring=(len(acks) - len(pending), len(acks))))
        to_retrieve = self.distribution_ids.filtered(lambda copy: copy.outdated and not copy.retrieved_on)
        if to_retrieve:
            figures.append(figure(_("Copies to retrieve"), Markup('<span class="text-warning">%s</span>') % len(
                to_retrieve), ", ".join(filter(None, to_retrieve.mapped("location"))) or
                ", ".join(to_retrieve.mapped("holder"))))

        side = []
        version = self.version_ids.filtered(lambda v: v.state in IN_PROGRESS).sorted("revision", reverse=True)[:1]
        if version:
            vstates = dict(version._fields["state"]._description_selection(self.env))
            steps = [Markup('<div class="o_tki_yes"><span class="o_tki_st">✓</span><span>%s <span class="o_tki_mut small">'
                            '%s</span></span></div>') % (_("Written"), version.author_id.name or "")]
            if version.reviewer_id:
                done = version.state in ("approval", "approved")
                steps.append(Markup('<div class="%s"><span class="o_tki_st">%s</span><span>%s <span class="o_tki_mut small">'
                                    '%s</span></span></div>') % (
                    "o_tki_yes" if done else "o_tki_now" if version.state == "review" else "",
                    "✓" if done else "2", _("Reviewed"), version.reviewer_id.name))
            for index, approval in enumerate(version.approval_ids.filtered(lambda a: a.state != "cancelled"), start=3):
                who = approval.user_id.name or approval.group_id.name or ""
                done = approval.state == "approved"
                steps.append(Markup('<div class="%s"><span class="o_tki_st">%s</span><span>%s <span class="o_tki_mut small">'
                                    '%s</span></span></div>') % (
                    "o_tki_yes" if done else "o_tki_now" if version.state == "approval" else "",
                    "✓" if done else index, approval.name, who))
            steps.append(Markup('<div><span class="o_tki_st">·</span><span class="o_tki_mut">%s</span></div>') % _(
                "Effective, readers asked to read"))
            side.append(Markup('<div class="o_tki_next"><span class="o_tki_lbl">%s</span><strong>%s</strong>'
                               '<div class="o_tki_steps">%s</div></div>') % (
                _("Rev. %(revision)s: %(state)s", revision=version.revision, state=vstates[version.state]),
                version.change_summary or "", Markup("").join(steps)))
        if pending:
            names = Markup("").join(Markup("<div><span class=\"o_tki_grow\">%s</span></div>") % ack.user_id.name
                                    for ack in pending[:SHOWN_READERS])
            more = Markup('<div class="o_tki_mut small">%s</div>') % _(
                "and %(count)s more: see Readers", count=len(pending) - SHOWN_READERS) \
                if len(pending) > SHOWN_READERS else Markup("")
            side.append(Markup('<div class="o_tki_card o_tki_pad"><div class="o_tki_h">%s</div>'
                               '<div class="o_tki_list small">%s</div>%s</div>') % (
                _("Still to read %(revision)s", revision=self.revision_label or ""), names, more))
        return Markup('<div class="o_tk_iso_ui o_tk_iso_doc_header"><div class="o_tk_iso_doc_header_row">'
                      '<div class="o_tki_kpis">%s</div><div class="d-grid gap-3">%s</div></div></div>') % (
            Markup("").join(figures), Markup("").join(side))
