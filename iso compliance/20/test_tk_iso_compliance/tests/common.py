# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.addons.tk_iso_compliance.tests.common import IsoCommon


class IsoRecordCommon(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = cls.iso_users["user"]
        cls.Record = cls.env["tk.iso.test.record"].with_user(cls.user)

    def new_record(self, **vals):
        return self.Record.create({"name": "NCR hold tag", "description": "Wrong label", "amount": 10.0, **vals})

    def sign(self, record, target_state, user=None, login=None, password=None, reason="Checked and correct",
             meaning=None):
        """Open the sign wizard the way the button does and press Sign; returns (wizard, action)."""
        user = user or self.user
        record = record.with_user(user)
        if meaning == "reopened":
            action = record.action_iso_reopen()
        else:
            action = record._iso_action_move(target_state)
            if action is True:
                return None, True
        wizard = self.env["tk.iso.sign.wizard"].with_user(user).with_context(action["context"]).create(
            {"reason": reason})
        result = wizard.with_context(login=login or user.login, password=password or user.login).action_sign()
        return wizard, result
