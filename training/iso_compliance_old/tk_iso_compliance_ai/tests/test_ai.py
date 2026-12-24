# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon

AGENTS = ("ncr_triage", "rca_coach", "checklist_builder", "document_reviewer", "complaint_responder", "mr_drafter",
          "transition_analyst", "evidence_finder")


@tagged("post_install", "-at_install")
class TestAiBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = cls.iso_users["user"]
        cls.agent = cls.env.ref("tk_iso_compliance_ai.ai_agent_tk_iso_ncr_triage")
        cls.process = cls.env["tk.iso.process"].create({"code": "WLD", "name": "Welding", "company_id": cls.company.id})
        cls.nc = cls.env["tk.iso.nonconformity"].with_user(cls.user).create({
            "title": "Cracked welds on frame B", "description": "Cracks in fillet welds, lot 2610",
            "company_id": cls.company.id, "severity": "minor"})

    def tool(self, name):
        return self.env.ref(f"tk_iso_compliance_ai.ai_tool_tk_iso_{name}")

    def run_tool(self, name, user, arguments, agent=None, record=None):
        context = {"agent_id": (agent or self.agent).id, "tool_request_confirmed": True}
        if record:
            context.update(res_model=record._name, res_id=record.id)
        return self.tool(name).with_user(user).sudo()._ai_tool_run(self.env["ai.tool"], arguments, context)

    def test_agents_skills_and_tools_are_shipped(self):
        agents = self.env["ai.agent"].search([("tk_iso_agent", "=", True)])
        self.assertEqual(len(agents), len(AGENTS))
        for key in AGENTS:
            agent = self.env.ref(f"tk_iso_compliance_ai.ai_agent_tk_iso_{key}")
            self.assertIn("never change ISO records", agent.system_prompt)
            self.assertIn(self.env.ref("tk_iso_compliance_ai.ai_skill_tk_iso_suggest"), agent.skill_ids)
        mcp = self.env["ir.actions.server"].search([("ai_tool_name", "=like", "tk_iso_%"), ("use_in_mcp", "=", True)])
        self.assertEqual(sorted(mcp.mapped("ai_tool_name")), ["tk_iso_documents_due", "tk_iso_next_audits",
                                                              "tk_iso_open_capas", "tk_iso_open_ncrs", "tk_iso_readiness"])
        self.assertTrue(all(mcp.mapped("is_readonly")))
        self.assertEqual(mcp.group_ids, self.env.ref("tk_iso_compliance.group_iso_reader"))

    def test_an_agent_suggests_and_a_person_decides(self):
        self.run_tool("suggest_value", self.user, {"field": "severity", "value": "major",
                                                   "explanation": "Cracks in welds are structural."}, record=self.nc)
        self.run_tool("suggest_value", self.user, {"field": "process_id", "value": str(self.process.id),
                                                   "explanation": "Welding defect."}, record=self.nc)
        self.assertEqual(self.nc.severity, "minor", "the agent changed nothing")
        suggestions = self.env["tk.iso.ai.suggestion"].search([("res_model", "=", self.nc._name),
                                                                ("res_id", "=", self.nc.id)])
        self.assertEqual(len(suggestions), 2)
        self.assertEqual(suggestions.agent_id, self.agent)
        self.assertEqual(self.nc.with_user(self.user).tk_iso_ai_suggestion_count, 2)
        severity = suggestions.filtered(lambda s: s.field_name == "severity")
        self.assertEqual(severity.value_display, "Major")
        severity.with_user(self.user).action_accept()
        self.assertEqual((self.nc.severity, severity.state, severity.decided_by_id), ("major", "accepted", self.user))
        process = suggestions - severity
        process.with_user(self.user).action_reject()
        self.assertFalse(self.nc.process_id)
        with self.assertRaises(UserError):
            process.with_user(self.user).action_accept()                 # decided once

    def test_suggestions_are_limited(self):
        with self.assertRaises(ValidationError):              # not a field agents may suggest
            self.run_tool("suggest_value", self.user, {"field": "title", "value": "x", "explanation": "x"},
                          record=self.nc)
        with self.assertRaises(ValidationError):              # not a choice
            self.run_tool("suggest_value", self.user, {"field": "severity", "value": "fatal", "explanation": "x"},
                          record=self.nc)
        employee = new_test_user(self.env, login="iso_ai_employee", groups="base.group_user",
                                 company_id=self.company.id)
        with self.assertRaises(AccessError):                  # ISO tools are for ISO users
            self.run_tool("note", employee, {"text": "<p>Hello</p>"}, record=self.nc)

    def test_notes_and_drafts(self):
        self.run_tool("note", self.user, {"text": "<p>Possible recurrence of NCR/2026/0001.</p>"}, record=self.nc)
        note = self.env["tk.iso.ai.suggestion"].search([("res_id", "=", self.nc.id), ("kind", "=", "note")])
        note.with_user(self.user).action_accept()
        self.assertIn("Possible recurrence", self.nc.message_ids[0].body)
        self.assertIn("NCR Triage", self.nc.message_ids[0].body)
        customer = self.env["res.partner"].create({"name": "Machine Builder AG"})
        complaint = self.env["tk.iso.complaint"].with_user(self.user).create({
            "subject": "Scratches", "description": "6 frames", "partner_id": customer.id, "company_id": self.company.id})
        self.run_tool("draft_text", self.user, {"field": "response", "text": "<p>Dear customer, we replaced them.</p>"},
                      agent=self.env.ref("tk_iso_compliance_ai.ai_agent_tk_iso_complaint_responder"), record=complaint)
        draft = self.env["tk.iso.ai.suggestion"].search([("res_model", "=", complaint._name)])
        draft.with_user(self.user).action_accept()
        self.assertIn("we replaced them", str(complaint.response))

    def test_ai_writes_name_the_agent_in_the_trail(self):
        """Any AI tool, also Odoo's own, runs as the user with the agent as actor of what it writes."""
        writer = self.env["ir.actions.server"].create({
            "name": "Test writer", "state": "code", "model_id": self.env.ref("ai.model_ai_tool").id,
            "use_in_ai": True, "ai_tool_name": "tk_iso_test_writer", "ai_tool_description": "Test",
            "ai_tool_schema": '{"type": "object", "properties": {}, "required": []}',
            "code": f"env['tk.iso.nonconformity'].browse({self.nc.id}).write("
                    "{'description': 'Written by ' + str(ai.get('agent_id') or 'an MCP client')})",
        })
        writer.with_user(self.user).sudo()._ai_tool_run(self.env["ai.tool"], {}, {"agent_id": self.agent.id})
        entry = self.trail(self.nc).filtered(lambda log: log.event == "write")[-1:]
        self.assertEqual((entry.user_id, entry.actor_kind, entry.actor_ref), (self.user, "agent", str(self.agent.id)))
        writer.with_user(self.user).sudo()._ai_tool_run(self.env["ai.tool"], {}, {"tool_request_confirmed": True})
        entry = self.trail(self.nc).filtered(lambda log: log.event == "write")[-1:]
        self.assertEqual((entry.actor_kind, entry.actor_ref), ("mcp", "tk_iso_test_writer"))

    def test_mcp_tools_read_as_the_user(self):
        result = self.run_tool("open_ncrs", self.user, {})
        self.assertIn(self.nc.name, [row["reference"] for row in result])
        other = self.env["res.company"].create({"name": "Other Co"})
        stranger = new_test_user(self.env, login="iso_ai_stranger", groups="tk_iso_compliance.group_iso_user",
                                 company_id=other.id)
        self.assertNotIn(self.nc.name, [row["reference"] for row in self.run_tool("open_ncrs", stranger, {})])

    def test_monthly_budget(self):
        self.agent.tk_iso_monthly_budget = 2
        Usage = self.env["tk.iso.ai.usage"]
        Usage._tk_iso_count(self.agent)
        self.assertFalse(self.agent._tk_iso_over_budget())
        Usage._tk_iso_count(self.agent)
        self.agent.invalidate_recordset(["tk_iso_requests_this_month"])
        self.assertEqual(self.agent.tk_iso_requests_this_month, 2)
        self.assertTrue(self.agent._tk_iso_over_budget())
        with self.assertRaises(UserError):
            self.nc.with_user(self.user).action_tk_iso_ai_triage()
        self.agent.tk_iso_monthly_budget = 0                       # no limit
        action = self.nc.with_user(self.user).action_tk_iso_ai_triage()
        session = self.env["ai.session"].search([("agent_id", "=", self.agent.id), ("res_id", "=", self.nc.id)])
        self.assertEqual((session.res_model, action["context"]["scoped_ai_agent_id"]), (self.nc._name, self.agent.id))
        Usage._tk_iso_count(self.env.ref("ai.ai_default_agent"))   # Odoo's own agents are not counted
        self.assertFalse(Usage.search([("agent_id", "=", self.env.ref("ai.ai_default_agent").id)]))
        self.assertEqual(Usage.search([("agent_id", "=", self.agent.id)]).month, fields.Date.today().replace(day=1))
