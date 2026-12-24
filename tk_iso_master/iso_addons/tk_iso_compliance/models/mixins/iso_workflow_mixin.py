# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ...tools.permits import has_permit, iso_permit


class TkIsoWorkflowMixin(models.AbstractModel):
    """One entry point for every status change: ``_iso_move``.

    The concrete model defines ``state`` (a Selection, ``readonly=True, copy=False``) and the class
    attributes below. Buttons, imports, kanban drags, offline replays, automation rules, AI agents
    and the external API all reach the same guards (F1, F2).
    """
    _name = "tk.iso.workflow.mixin"
    _description = "ISO Workflow"

    # {state: (states it may move to, ...)}
    _iso_transitions = {}
    _iso_initial_state = "draft"
    # {state: signature meaning code} for states that need a signature to enter
    _iso_sign_on = {}

    state_date = fields.Datetime(string="Status Since", readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["state"] = self._iso_initial_state      # F2: never created past the first status
            vals["state_date"] = fields.Datetime.now()
        return super().create(vals_list)

    def write(self, vals):
        if "state" in vals and not has_permit("transition", self):
            if len(vals) > 1:
                raise UserError(_("Change the status on its own, then edit the other fields."))
            for record in self:
                record._iso_move(vals["state"])
            return True
        return super().write(vals)

    def unlink(self):
        if any(record.state != record._iso_initial_state for record in self) and not has_permit("dispose", self):
            raise UserError(_("Only records still in their first status can be deleted. Archive the others instead."))
        return super().unlink()

    def _iso_sign_meaning(self, to_state):
        """Signature meaning needed to enter ``to_state`` (override when it depends on the record)."""
        self.ensure_one()
        return self._iso_sign_on.get(to_state)

    def _iso_state_label(self, state):
        return dict(self._fields["state"]._description_selection(self.env)).get(state, state)

    def _iso_can_move(self, to_state):
        self.ensure_one()
        if to_state in self._iso_transitions.get(self.state, ()):
            return True
        # reopening leaves a locked status for the model's reopen status, inside the reopen permit only
        return (to_state == getattr(self, "_iso_reopen_state", None)
                and self.state in getattr(self, "_iso_locked_states", ())
                and has_permit("reopen", self))

    def _iso_check_move(self, to_state):
        """The transition is allowed and its guard passes (raises otherwise)."""
        self.ensure_one()
        if not self._iso_can_move(to_state):
            raise UserError(_("%(record)s cannot go from %(from)s to %(to)s.",
                              record=self.display_name, **{"from": self._iso_state_label(self.state)},
                              to=self._iso_state_label(to_state)))
        guard = getattr(self, f"_iso_guard_{to_state}", None)
        if guard:
            guard()

    def _iso_move(self, to_state, reason=None):
        for record in self:
            if record.state == to_state:
                continue
            record._iso_check_move(to_state)
            meaning = record._iso_sign_meaning(to_state)
            if (meaning and hasattr(record, "_iso_signature_required") and record._iso_signature_required(meaning)
                    and not has_permit(("signed", meaning), record)):
                raise UserError(_("Moving %(record)s to %(to)s needs a signature.",
                                  record=record.display_name, to=record._iso_state_label(to_state)))
            old_state = record.state
            with iso_permit("transition", record):
                record.write({"state": to_state, "state_date": fields.Datetime.now()})
            record.env["tk.iso.audit.log"]._append(record, "transition", {
                "from": old_state, "to": to_state, "reason": reason or "",
            })
            hook = getattr(record, f"_iso_on_enter_{to_state}", None)
            if hook:
                hook()          # side effects of entering the status, in the same transaction
        return True

    def _iso_action_move(self, to_state):
        """Entry point for buttons: opens the sign wizard when the step needs a signature."""
        self.ensure_one()
        meaning = self._iso_sign_meaning(to_state)
        if meaning and hasattr(self, "_iso_signature_required") and self._iso_signature_required(meaning):
            # nobody types a password for a step that would be refused: the signature re-checks it anyway
            self._iso_check_move(to_state)
            return self._iso_sign_wizard_action(meaning, to_state)
        self._iso_move(to_state)
        return True
