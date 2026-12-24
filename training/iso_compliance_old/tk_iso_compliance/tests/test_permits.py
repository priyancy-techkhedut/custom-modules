# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from ..tools.permits import current_actor, has_permit, iso_actor, iso_permit
from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestPermits(IsoCommon):

    def setUp(self):
        super().setUp()
        self.partners = self.env["res.partner"].create([{"name": "P1"}, {"name": "P2"}])

    def test_permit_covers_exact_records_only(self):
        p1, p2 = self.partners
        with iso_permit("transition", p1):
            self.assertTrue(has_permit("transition", p1))
            self.assertFalse(has_permit("transition", p2))
            self.assertFalse(has_permit("transition", self.partners))
            self.assertFalse(has_permit("reopen", p1), "another kind is not covered")
            self.assertFalse(has_permit("transition", self.env["res.users"].browse(p1.id)), "another model")
        self.assertFalse(has_permit("transition", p1), "the permit ends with the block")

    def test_permit_ends_on_exception(self):
        with self.assertRaises(ZeroDivisionError):
            with iso_permit("transition", self.partners):
                1 / 0  # noqa: B018
        self.assertFalse(has_permit("transition", self.partners))

    def test_nested_permits(self):
        p1, p2 = self.partners
        with iso_permit("transition", p1), iso_permit("transition", p2):
            self.assertTrue(has_permit("transition", p1))
            self.assertTrue(has_permit("transition", p2))
        self.assertFalse(has_permit("transition", p1))

    def test_context_keys_are_not_permits(self):
        p1 = self.partners[0]
        forged = p1.with_context(iso_transition=True, tk_iso_permits=[("transition", "res.partner", [p1.id])])
        self.assertFalse(has_permit("transition", forged))

    def test_actor(self):
        self.assertEqual(current_actor(self.env), ("user", str(self.env.uid)))
        with iso_actor("agent", 42):
            self.assertEqual(current_actor(self.env), ("agent", "42"))
        self.assertEqual(current_actor(self.env)[0], "user")
