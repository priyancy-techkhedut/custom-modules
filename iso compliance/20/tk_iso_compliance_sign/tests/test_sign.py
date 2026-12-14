# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import io

from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.test_documents import DocumentCommon


def pdf_file(*lines):
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    for number, line in enumerate(lines):
        page.drawString(72, 750 - 20 * number, line)
    page.save()
    return {"filename": "QP-purchasing.pdf", "content": base64.b64encode(buffer.getvalue()).decode()}


def signature_image():
    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (60, 20), "white").save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


@tagged("post_install", "-at_install")
class TestSignBridge(DocumentCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.top = cls.iso_users["top_management"]
        cls.procedure = cls.types["QP"]
        cls.procedure.approve_with_sign = True
        route = cls.procedure.approval_route_id
        route.step_ids.write({"user_id": cls.manager.id, "group_id": False})
        route.step_ids = [Command.create({"name": "Top management", "sequence": 20, "user_id": cls.top.id})]

    def in_approval(self):
        document = self.make_document()
        version = self.make_version(document, body=False, file_name="QP-purchasing.pdf",
                                    file=pdf_file("Buy from approved suppliers only."))
        self.review(version)
        return version

    def sign_in_sign(self, item):
        values = {str(sign_item.id): signature_image()
                  for sign_item in item.sign_request_id.template_id.sign_item_ids
                  if sign_item.responsible_id == item.role_id}
        item.sudo().sign(values)

    def test_approvers_sign_in_odoo_sign(self):
        version = self.in_approval()
        version.with_user(self.controller).action_tk_iso_send_to_sign()
        request = version.sign_request_id
        self.assertTrue(request, "the version keeps its request")
        items = request.sudo().request_item_ids.sorted("id")     # Sign shows them to signers only
        self.assertEqual(items.partner_id, (self.manager | self.top).partner_id)
        self.assertEqual(items.role_id.mapped("name"), ["ISO Approver 1", "ISO Approver 2"])
        with self.assertRaises(UserError):
            version.with_user(self.controller).action_tk_iso_send_to_sign()        # once
        self.sign_in_sign(items[0])
        signature = self.env["tk.iso.signature"].search([("res_model", "=", version._name),
                                                         ("res_id", "=", version.id), ("user_id", "=", self.manager.id),
                                                         ("meaning_id.code", "=", "approved")])
        self.assertEqual((signature.method, signature.is_valid), ("odoo_sign", True))
        self.assertTrue(self.trail(version, "signature"), "logged in the sealed trail like any signature")
        self.assertEqual(version.state, "approval", "the second step is still open")
        self.sign_in_sign(items[1])
        self.assertIn(version.state, ("approved", "effective"), version.message_ids.mapped("body")[:3])
        self.assertEqual(request.state, "signed")
        self.assertTrue(version.signed_attachment_ids, "the signed PDF and the certificate stay on the version")

    def test_named_approvers_only(self):
        self.procedure.approval_route_id.step_ids[:1].write({"user_id": False,
                                                              "group_id": self.env.ref("tk_iso_compliance.group_iso_manager").id})
        version = self.in_approval()
        with self.assertRaises(UserError):
            version.with_user(self.controller).action_tk_iso_send_to_sign()

    def test_authenticator_codes_need_a_qualified_signature(self):
        version = self.in_approval()
        self.company.tk_iso_signer_totp = True
        with self.assertRaises(UserError):
            version.with_user(self.controller).action_tk_iso_send_to_sign()

    def test_a_refused_step_does_not_break_sign(self):
        version = self.in_approval()
        version.with_user(self.controller).action_tk_iso_send_to_sign()
        version.sudo().author_id = self.manager                   # the author may not approve their own version
        self.sign_in_sign(version.sign_request_id.sudo().request_item_ids.sorted("id")[0])
        self.assertEqual(version.state, "approval")
        self.assertIn("approval was not recorded", version.message_ids[0].body)
