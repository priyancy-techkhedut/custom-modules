# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re

from lxml import etree

from odoo.tests import tagged

from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestWorkflowViews(IsoCommon):
    """F10: the statusbar in each form shows real statuses, and the transition table only uses real statuses."""

    def workflow_models(self):
        Mixin = self.env["tk.iso.workflow.mixin"]
        return [self.env[name] for name in sorted(Mixin._inherit_children) if not self.env[name]._abstract]

    def test_transitions_use_existing_statuses(self):
        for Model in self.workflow_models():
            states = dict(Model._fields["state"].selection)
            with self.subTest(model=Model._name):
                self.assertIn(Model._iso_initial_state, states)
                self.assertFalse(Model._fields["state"].copy, "state must be copy=False")
                for source, targets in Model._iso_transitions.items():
                    self.assertIn(source, states)
                    for target in targets:
                        self.assertIn(target, states)
                for state in Model._iso_sign_on:
                    self.assertIn(state, states)
                for state in getattr(Model, "_iso_locked_states", ()):
                    self.assertIn(state, states)

    def test_reopen_is_signed(self):
        """A model that can be reopened goes through the sign wizard, so it must be signable."""
        for Model in self.workflow_models():
            if getattr(Model, "_iso_reopen_state", None):
                with self.subTest(model=Model._name):
                    self.assertIn(Model._iso_reopen_state, dict(Model._fields["state"].selection))
                    self.assertTrue(hasattr(Model, "_iso_sign_wizard_action"),
                                    "reopening needs tk.iso.signable.mixin")

    def test_statusbar_matches_the_selection(self):
        for Model in self.workflow_models():
            if Model._name.startswith("tk.iso.test."):
                continue
            arch = etree.fromstring(Model.get_view(view_type="form")["arch"])
            statusbar = arch.xpath("//field[@name='state'][@widget='statusbar']")
            with self.subTest(model=Model._name):
                self.assertTrue(statusbar, "the form shows the status in a statusbar")
                visible = statusbar[0].get("statusbar_visible")
                if visible:
                    states = dict(Model._fields["state"].selection)
                    self.assertFalse(set(visible.split(",")) - set(states))
                    self.assertIn(Model._iso_initial_state, visible.split(","))

    def test_forms_follow_the_right_to_change(self):
        """Workflow buttons and fields need the right to change the record: the role, and "own records" rights."""
        arch = etree.fromstring(self.env["tk.iso.risk"].get_view(view_type="form")["arch"])
        self.assertIn("not iso_can_write", arch.xpath("//header/button[@name='action_assess']")[0].get("invisible"))
        self.assertIn("not iso_can_write", arch.xpath("//field[@name='title']")[0].get("readonly"))
        policy = etree.fromstring(self.env["tk.iso.policy"].get_view(view_type="form")["arch"])
        printing = [button for button in policy.xpath("//header/button") if button.get("name", "").startswith("action_print")]
        self.assertTrue(all("iso_can_write" not in (button.get("invisible") or "") for button in printing))
        user, manager = self.iso_users["user"], self.iso_users["manager"]
        Risk = self.env["tk.iso.risk"].with_company(self.company)   # the default risk matrix is the company's
        theirs = Risk.create({"title": "Supplier fails", "company_id": self.company.id, "owner_id": manager.id})
        mine = Risk.create({"title": "Late delivery", "company_id": self.company.id, "owner_id": user.id})
        as_user = self.env["tk.iso.risk"].with_user(user)
        self.assertEqual((as_user.browse(theirs.id).iso_can_write, as_user.browse(mine.id).iso_can_write), (False, True))
        self.assertFalse(self.env["tk.iso.policy"].with_user(user).new({}).iso_can_write)
        reader = self.iso_users["reader"]                          # reports an incident, cannot change it later
        self.assertTrue(self.env["tk.iso.ohs.incident"].with_user(reader).new({}).iso_can_write)

    def test_audit_runner_scores_offline(self):
        """Odoo 20 disables untagged buttons offline: the line's score uses the status bar tagged available offline."""
        arch = etree.fromstring(self.env["tk.iso.audit.line"].get_view(view_type="form")["arch"])
        score = arch.xpath("//header/field[@name='score']")
        self.assertEqual(score[0].get("widget"), "tk_iso_score_statusbar")
        self.assertTrue(arch.xpath("//field[@name='evidence_note']"))

    def test_locked_records_show_read_only(self):
        """Forms of lockable models turn every editable field read-only once the record is locked, except the
        fields that stay writable (evidence, clause links)."""
        arch = etree.fromstring(self.env["tk.iso.audit"].get_view(view_type="form")["arch"])

        def readonly(name):
            return arch.xpath(f"//field[@name='{name}'][not(ancestor::field)]")[0].get("readonly") or ""

        self.assertIn("is_locked", readonly("title"))
        self.assertIn("is_locked", readonly("line_ids"))
        self.assertNotIn("is_locked", readonly("attachment_ids"))
        self.assertNotIn("is_locked", readonly("clause_ids"))
        lock_models = self.env["tk.iso.lock.mixin"]._inherit_children
        for name in sorted(lock_models):
            Model = self.env[name]
            # a settings change is read-only from the start: nothing for the lock to add
            if Model._abstract or name.startswith("tk.iso.test.") or name == "tk.iso.settings.change":
                continue
            with self.subTest(model=name):
                form = etree.fromstring(Model.get_view(view_type="form")["arch"])
                self.assertTrue(form.xpath("//field[contains(@readonly, 'is_locked')]"))

    def test_fields_have_labels(self):
        """A field without a string shows "Tk Iso ..." on screen and in every translation."""
        unlabelled = [f"{name}.{field_name}" for name in sorted(self.env.registry.models)
                      for field_name, field in self.env[name]._fields.items()
                      if (field.string or "").startswith("Tk Iso")]
        self.assertFalse(unlabelled, "give these fields a string: " + ", ".join(unlabelled))

    def test_scores_are_not_added_up(self):
        """A pivot or a grouped list adds numbers up by default; scores, ratings and rates make no sense as a sum."""
        summed = [f"{name}.{field_name}" for name in sorted(self.env.registry.models) if name.startswith("tk.iso.")
                  for field_name, field in self.env[name]._fields.items()
                  if field.type in ("integer", "float") and field.store and field.aggregator == "sum"
                  and re.search(r"(score|likelihood|impact|severity|rate|percent|value)$", field_name)]
        self.assertFalse(summed, "average these fields: " + ", ".join(summed))
