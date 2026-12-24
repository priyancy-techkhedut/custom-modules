# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command

# What an agent may suggest, per model: field name -> kind. Everything else can only get a note.
SUGGESTIBLE = {
    "tk.iso.nonconformity": {"severity": "value", "process_id": "value", "clause_ids": "value"},
    "tk.iso.complaint": {"response": "text"},
    "tk.iso.management.review": {"conclusion": "text"},
    "tk.iso.transition.line": {"finding": "text"},
}


def _ids(value):
    """Record ids from what a tool receives: 12, "12", [12, 15] or "12, 15"."""
    if isinstance(value, (list, tuple)):
        parts = value
    else:
        parts = str(value or "").replace(";", ",").split(",")
    ids = []
    for part in parts:
        try:
            ids.append(int(str(part).strip()))
        except ValueError:
            raise ValidationError(_("%(value)s is not a record id.", value=part)) from None
    return ids


NOTE_MODELS = ("tk.iso.nonconformity", "tk.iso.rca", "tk.iso.audit", "tk.iso.document.version", "tk.iso.complaint",
               "tk.iso.management.review", "tk.iso.transition.assessment", "tk.iso.readiness")


class TkIsoAiSuggestion(models.Model):
    """What an agent proposes for an ISO record. Nothing changes until a person accepts it, as themselves."""
    _name = "tk.iso.ai.suggestion"
    _description = "AI Suggestion"
    _order = "id desc"

    company_id = fields.Many2one("res.company", string="Company", required=True, index=True, readonly=True)
    res_model = fields.Char(string="Model", required=True, readonly=True, index=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", required=True, readonly=True,
                                      index=True)
    res_name = fields.Char(string="Record", readonly=True)
    agent_id = fields.Many2one("ai.agent", string="Agent", readonly=True, ondelete="set null")
    kind = fields.Selection([("value", "Field value"), ("text", "Draft text"), ("note", "Note")], string="Kind",
                            required=True, readonly=True)
    field_name = fields.Char(string="Field", readonly=True)
    field_label = fields.Char(string="For", readonly=True)
    value_json = fields.Text(string="Value (JSON)", readonly=True)
    value_display = fields.Char(string="Suggested Value", readonly=True)
    text = fields.Html(string="Text", readonly=True, sanitize=True)
    explanation = fields.Text(string="Why", readonly=True)
    state = fields.Selection([("proposed", "To decide"), ("accepted", "Accepted"), ("rejected", "Rejected")],
                             string="Status", required=True, readonly=True, default="proposed", index=True)
    decided_by_id = fields.Many2one("res.users", string="Decided By", readonly=True)
    decided_on = fields.Datetime(string="Decided On", readonly=True)

    @api.model
    def _tk_iso_target(self, res_model, res_id):
        if res_model not in NOTE_MODELS and res_model not in SUGGESTIBLE:
            raise ValidationError(_("Agents make no suggestions for %(model)s.", model=res_model))
        record = self.env[res_model].browse(int(res_id or 0)).exists()
        if not record:
            raise ValidationError(_("That record does not exist."))
        record.check_access("read")
        return record

    @api.model
    def _tk_iso_value(self, record, field_name, value):
        """The value checked against the field, with what to show and what to write."""
        field = record._fields[field_name]
        if field.type == "selection":
            choices = dict(field._description_selection(self.env))
            if value not in choices:
                raise ValidationError(_("%(value)s is not a choice of %(field)s: %(choices)s.", value=value,
                                        field=field.string, choices=", ".join(choices)))
            return value, choices[value]
        if field.type == "many2one":
            target = self.env[field.comodel_name].browse(_ids(value)[:1]).exists()
            target.check_access("read")
            if not target:
                raise ValidationError(_("No such %(field)s.", field=field.string))
            return target.id, target.display_name
        if field.type == "many2many":
            targets = self.env[field.comodel_name].browse(_ids(value)).exists()
            targets.check_access("read")
            if not targets:
                raise ValidationError(_("No such %(field)s.", field=field.string))
            return targets.ids, ", ".join(targets.mapped("display_name"))
        raise ValidationError(_("Agents do not suggest %(field)s.", field=field.string))

    @api.model
    def _tk_iso_propose(self, res_model, res_id, kind, field_name=None, value=None, text=None, explanation=None,
                        agent_id=None):
        """Called by the agents' tools, as the user who asked the agent."""
        record = self._tk_iso_target(res_model, res_id)
        vals = {"company_id": (record.company_id if "company_id" in record._fields else self.env.company).id,
                "res_model": record._name, "res_id": record.id, "res_name": record.display_name, "kind": kind,
                "agent_id": agent_id or False, "explanation": (explanation or "").strip() or False}
        if kind in ("value", "text"):
            if SUGGESTIBLE.get(record._name, {}).get(field_name) != kind:
                raise ValidationError(_("Agents may not suggest %(field)s on this record.", field=field_name))
            vals.update(field_name=field_name, field_label=record._fields[field_name].string)
            if kind == "value":
                stored, shown = self._tk_iso_value(record, field_name, value)
                vals.update(value_json=json.dumps(stored), value_display=shown)
            else:
                vals["text"] = text or ""
        elif kind == "note":
            vals["text"] = text or ""
        else:
            raise ValidationError(_("Unknown kind of suggestion."))
        if kind != "value" and not (text or "").strip():
            raise ValidationError(_("The suggestion is empty."))
        suggestion = self.create(vals)
        return {"suggestion_id": suggestion.id, "status": "proposed",
                "response": _("Suggestion saved for %(record)s; a person will accept or reject it.",
                              record=record.display_name)}

    def _tk_iso_record(self):
        self.ensure_one()
        return self.env[self.res_model].browse(self.res_id).exists()

    def action_accept(self):
        """Applies the suggestion as the current user: their rights, the record's guards, locks and trail."""
        for suggestion in self:
            if suggestion.state != "proposed":
                raise UserError(_("This suggestion was already decided."))
            record = suggestion._tk_iso_record()
            if not record:
                raise UserError(_("The record is gone."))
            agent = suggestion.agent_id.name or _("an AI agent")
            if suggestion.kind == "value":
                value = json.loads(suggestion.value_json)
                field = record._fields[suggestion.field_name]
                if field.type == "many2many":
                    value = [Command.link(target) for target in value]
                record.write({suggestion.field_name: value})
            elif suggestion.kind == "text":
                field = record._fields[suggestion.field_name]
                text = suggestion.text if field.type == "html" else suggestion.text and Markup(suggestion.text).striptags()
                record.write({suggestion.field_name: text})
            else:
                record.message_post(body=Markup("<p><em>%s</em></p>%s") % (
                    _("Suggested by %(agent)s, accepted by %(user)s:", agent=agent, user=self.env.user.name),
                    suggestion.text or ""), subtype_xmlid="mail.mt_note")
            suggestion.write({"state": "accepted", "decided_by_id": self.env.uid, "decided_on": fields.Datetime.now()})
            if suggestion.kind != "note" and hasattr(record, "message_post"):
                record.message_post(body=escape(_("%(field)s: suggestion of %(agent)s accepted by %(user)s.",
                                                  field=suggestion.field_label, agent=agent, user=self.env.user.name)),
                                    subtype_xmlid="mail.mt_note")
        return True

    def action_reject(self):
        for suggestion in self:
            if suggestion.state != "proposed":
                raise UserError(_("This suggestion was already decided."))
        self.write({"state": "rejected", "decided_by_id": self.env.uid, "decided_on": fields.Datetime.now()})
        return True

    def action_open_record(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self.res_model, "res_id": self.res_id,
                "view_mode": "form", "views": [(False, "form")]}
