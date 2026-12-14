# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from .common import ISO_GROUPS, IsoCommon

# F9: the core may not reach these apps, directly or through a dependency.
BRIDGE_ONLY_MODULES = {"hr", "product", "stock", "mrp", "sale", "purchase", "maintenance", "survey", "website"}
BRIDGE_ONLY_MODEL_PREFIXES = ("hr.", "product.", "stock.", "mrp.", "sale.", "purchase.", "maintenance.")


@tagged("post_install", "-at_install")
class TestFoundation(IsoCommon):

    def test_group_hierarchy(self):
        def implied(key):
            return self.env.ref(ISO_GROUPS[key]).all_implied_ids

        reader = self.env.ref(ISO_GROUPS["reader"])
        user = self.env.ref(ISO_GROUPS["user"])
        self.assertIn(self.env.ref("base.group_user"), implied("reader"))
        for role in ("process_owner", "doc_controller", "auditor"):
            self.assertIn(user, implied(role), role)
        self.assertIn(reader, implied("top_management"))
        self.assertNotIn(user, implied("top_management"), "top management reads, it does not edit")
        for role in ("auditor", "process_owner", "doc_controller"):
            self.assertIn(self.env.ref(ISO_GROUPS[role]), implied("manager"), role)
        self.assertIn(self.env.ref(ISO_GROUPS["manager"]), implied("admin"))

    def test_each_test_user_has_its_group(self):
        for key, xmlid in ISO_GROUPS.items():
            self.assertTrue(self.iso_users[key].has_group(xmlid), key)

    def test_combinable_roles_have_their_own_privilege(self):
        # one dropdown per privilege on the user form: a role sharing the level
        # privilege could not be combined with another role
        level = self.env.ref("tk_iso_compliance.res_groups_privilege_iso_compliance")
        category = self.env.ref("tk_iso_compliance.module_category_tk_iso_compliance")
        for role in ("process_owner", "doc_controller", "auditor", "top_management"):
            group = self.env.ref(ISO_GROUPS[role])
            self.assertNotEqual(group.privilege_id, level, role)
            self.assertEqual(len(group.privilege_id.group_ids), 1, role)
            self.assertEqual(group.privilege_id.category_id, category, role)

    def test_core_dependency_closure_has_no_bridge_apps(self):
        core = self.env["ir.module.module"].search([("name", "=", "tk_iso_compliance")])
        closure = set(core.upstream_dependencies(exclude_states=()).mapped("name"))
        self.assertFalse(closure & BRIDGE_ONLY_MODULES, "move these into a bridge add-on (F9)")

    def test_core_fields_never_point_to_bridge_models(self):
        offenders = [
            f"{model_name}.{field.name} -> {field.comodel_name}"
            for model_name in self.env.registry
            if model_name.startswith("tk.iso.")
            for field in self.env[model_name]._fields.values()
            if field._module == "tk_iso_compliance"
            and (getattr(field, "comodel_name", None) or "").startswith(BRIDGE_ONLY_MODEL_PREFIXES)
        ]
        self.assertFalse(offenders, "core fields must not reference bridge-app models (F9)")
