# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Design fix F1 over real JSON-RPC: a client can send any context key, and none of them helps."""
from odoo.fields import Command
from odoo.tests import HttpCase, tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

from odoo.addons.tk_iso_compliance.tools.permits import iso_permit
from odoo.addons.tk_iso_compliance.tests.common import IsoSetupMixin

FORGED = {
    "iso_transition": True,
    "iso_reopen": True,
    "iso_sign": True,
    "iso_agent_id": 1,
    "tk_iso_permits": [["transition", "tk.iso.test.record", []], ["reopen", "tk.iso.test.record", []]],
}


@tagged("post_install", "-at_install")
class TestRpcBypass(IsoSetupMixin, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._iso_setup()
        cls.user = cls.iso_users["user"]

    def call(self, model, method, args):
        return self.make_jsonrpc_request(f"/web/dataset/call_kw/{model}/{method}", {
            "model": model, "method": method, "args": args, "kwargs": {"context": FORGED},
        })

    def test_forged_context_over_rpc(self):
        Record = self.env["tk.iso.test.record"].with_user(self.user)
        record = Record.create({"name": "RPC", "description": "Over the API"})
        record._iso_move("open")
        self.authenticate(self.user.login, self.user.login)

        # closing needs a signature, whatever the context says
        with self.assertRaises(JsonRpcException), mute_logger("odoo.http"):
            self.call(record._name, "write", [[record.id], {"state": "closed"}])
        self.env.invalidate_all()
        self.assertEqual(record.state, "open")

        # a record cannot be created past its first status
        result = self.call(record._name, "create", [{"name": "RPC 2", "state": "closed"}])
        new_id = result if isinstance(result, int) else result[0]
        self.assertEqual(Record.browse(new_id).state, "draft")

        # signatures cannot be created over RPC
        with self.assertRaises(JsonRpcException), mute_logger("odoo.http"):
            self.call("tk.iso.signature", "create", [{
                "company_id": self.company.id, "res_model": record._name, "res_id": record.id,
                "user_id": self.user.id, "reason": "forged", "method": "password",
                "meaning_id": self.env.ref("tk_iso_compliance.signature_meaning_closed").id,
                "signed_at": "2026-01-01 00:00:00", "payload_hash": "x",
            }])

        # a locked record stays locked
        with iso_permit("settings", self.company):
            self.company.tk_iso_signature_meaning_ids = [Command.clear()]
        record._iso_move("closed")
        with self.assertRaises(JsonRpcException), mute_logger("odoo.http"):
            self.call(record._name, "write", [[record.id], {"name": "changed"}])
        with self.assertRaises(JsonRpcException), mute_logger("odoo.http"):
            self.call(record._name, "write", [[record.id], {"state": "open"}])
        self.env.invalidate_all()
        self.assertEqual((record.name, record.state), ("RPC", "closed"))

        # and the trail never trusts the agent id from the context
        entries = self.env["tk.iso.audit.log"].sudo().search([("res_model", "=", record._name), ("res_id", "=", new_id)])
        self.assertEqual(set(entries.mapped("actor_kind")), {"user"})
