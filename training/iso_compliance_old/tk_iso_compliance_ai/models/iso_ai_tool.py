# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, fields, models
from odoo.exceptions import AccessError

from odoo.addons.tk_iso_compliance.tools.permits import iso_actor

ISO_READER = "tk_iso_compliance.group_iso_reader"
OPEN_NC = ("draft", "contained", "investigating", "action", "verifying")
OPEN_CAPA = ("draft", "planned", "in_progress", "implemented", "checking")


class IrActionsServer(models.Model):
    _inherit = "ir.actions.server"

    def _ai_tool_run(self, record, arguments, tools_context):
        """Every AI tool runs as the user who asked (Odoo de-sudoes it); the trail also names the agent, or the MCP
        tool when an outside client called it."""
        agent_id = (tools_context or {}).get("agent_id")
        kind, ref = ("agent", agent_id) if agent_id else ("mcp", self.ai_tool_name or self.id)
        with iso_actor(kind, ref):
            return super()._ai_tool_run(record, arguments, tools_context)


class AiTool(models.AbstractModel):
    _inherit = "ai.tool"

    def _tk_iso_check(self):
        """Odoo does not check a tool's groups in the agent loop: ISO tools check the user themselves."""
        if not self.env.user.has_group(ISO_READER):
            raise AccessError(_("ISO Compliance tools are for ISO users."))

    # ------------------------------------------------------------------
    # Look-ups for the agents (read as the user)
    # ------------------------------------------------------------------
    def _ai_tool_tk_iso_similar_ncrs(self, text, limit=10):
        self._tk_iso_check()
        words = [word for word in (text or "").split() if len(word) > 3][:6]
        domain = []
        for word in words:
            domain = ["|", ("title", "ilike", word), ("description", "ilike", word)] + (["|"] + domain if domain else [])
        ncs = self.env["tk.iso.nonconformity"].search(domain or [("id", "=", 0)], limit=min(int(limit or 10), 30),
                                                      order="detected_on desc")
        return [{"id": nc.id, "reference": nc.name, "title": nc.title, "state": nc.state, "severity": nc.severity,
                 "process": nc.process_id.display_name or "", "detected_on": str(nc.detected_on or ""),
                 "clauses": nc.clause_ids.mapped("display_name")} for nc in ncs]

    def _ai_tool_tk_iso_find_clauses(self, text, limit=15):
        self._tk_iso_check()
        standards = self.env["tk.iso.company.standard"].search([("company_id", "in", self.env.companies.ids)])
        editions = standards.edition_id | standards.target_edition_id
        Clause = self.env["tk.iso.clause"]
        clauses = Clause.search(["&", ("edition_id", "in", editions.ids), ("is_heading", "=", False),
                                 "|", ("number", "=like", f"{text}%"), ("title", "ilike", text)],
                                limit=min(int(limit or 15), 40))
        return [{"id": clause.id, "clause": clause.display_name} for clause in clauses]

    # ------------------------------------------------------------------
    # Suggestions: the only thing agents write
    # ------------------------------------------------------------------
    def _ai_tool_tk_iso_suggest_value(self, res_model, res_id, field, value, explanation=None, agent_id=None):
        self._tk_iso_check()
        return self.env["tk.iso.ai.suggestion"]._tk_iso_propose(res_model, res_id, "value", field_name=field,
                                                                value=value, explanation=explanation, agent_id=agent_id)

    def _ai_tool_tk_iso_draft_text(self, res_model, res_id, field, text, explanation=None, agent_id=None):
        self._tk_iso_check()
        return self.env["tk.iso.ai.suggestion"]._tk_iso_propose(res_model, res_id, "text", field_name=field,
                                                                text=text, explanation=explanation, agent_id=agent_id)

    def _ai_tool_tk_iso_note(self, res_model, res_id, text, agent_id=None):
        self._tk_iso_check()
        return self.env["tk.iso.ai.suggestion"]._tk_iso_propose(res_model, res_id, "note", text=text,
                                                                agent_id=agent_id)

    # ------------------------------------------------------------------
    # Read-only reports, also offered over MCP
    # ------------------------------------------------------------------
    def _ai_tool_tk_iso_readiness(self, standard=None):
        self._tk_iso_check()
        domain = [("company_id", "in", self.env.companies.ids)]
        if standard:
            domain.append(("standard_id.code", "ilike", standard))
        result = []
        for row in self.env["tk.iso.company.standard"].search(domain):
            counts = dict(self.env["tk.iso.readiness"]._read_group(
                [("company_standard_id", "=", row.id), ("edition_id_is_current", "=", True)], ["readiness"],
                ["__count"]))
            result.append({"standard": row.display_name, "edition": row.edition_id.display_name,
                           "moving_to": row.target_edition_id.display_name or "", "ready": counts.get("ready", 0),
                           "partial": counts.get("partial", 0), "gap": counts.get("gap", 0)})
        return result

    def _ai_tool_tk_iso_open_ncrs(self, process=None, limit=50):
        self._tk_iso_check()
        domain = [("state", "in", OPEN_NC)]
        if process:
            domain.append(("process_id.name", "ilike", process))
        ncs = self.env["tk.iso.nonconformity"].search(domain, limit=min(int(limit or 50), 200), order="detected_on desc")
        return [{"reference": nc.name, "title": nc.title, "severity": nc.severity, "state": nc.state,
                 "process": nc.process_id.display_name or "", "detected_on": str(nc.detected_on or "")} for nc in ncs]

    def _ai_tool_tk_iso_open_capas(self, process=None, limit=50):
        self._tk_iso_check()
        domain = [("state", "in", OPEN_CAPA)]
        if process:
            domain.append(("process_id.name", "ilike", process))
        capas = self.env["tk.iso.capa"].search(domain, limit=min(int(limit or 50), 200), order="due_date")
        return [{"reference": capa.name, "title": capa.title, "state": capa.state, "due": str(capa.due_date or ""),
                 "process": capa.process_id.display_name or "", "owner": capa.owner_id.name or ""} for capa in capas]

    def _ai_tool_tk_iso_documents_due(self, days=30):
        self._tk_iso_check()
        limit = fields.Date.context_today(self) + timedelta(days=int(days or 30))
        documents = self.env["tk.iso.document"].search([("review_on", "!=", False), ("review_on", "<=", limit)],
                                                       order="review_on", limit=200)
        return [{"document": doc.display_name, "review_on": str(doc.review_on), "owner": doc.owner_id.name or ""}
                for doc in documents]

    def _ai_tool_tk_iso_next_audits(self, days=90):
        self._tk_iso_check()
        today = fields.Date.context_today(self)
        audits = self.env["tk.iso.audit"].search([("date_start", ">=", today),
                                                  ("date_start", "<=", today + timedelta(days=int(days or 90))),
                                                  ("state", "in", ("draft", "planned"))], order="date_start", limit=100)
        return [{"audit": audit.display_name, "from": str(audit.date_start), "to": str(audit.date_end or ""),
                 "lead_auditor": audit.lead_auditor_id.name or "", "state": audit.state} for audit in audits]
