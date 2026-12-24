# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command


def _month(day):
    return day.replace(day=1)


class AiAgent(models.Model):
    _inherit = "ai.agent"

    tk_iso_agent = fields.Boolean(string="ISO Agent", readonly=True,
                                  help="Shipped by ISO Compliance: its requests are counted against its budget.")
    tk_iso_monthly_budget = fields.Integer(string="Requests per Month", default=200,
                                           help="Requests this agent may send to the AI each month (0: no limit). "
                                                "Odoo does not report credits per agent, so requests are counted.")
    tk_iso_requests_this_month = fields.Integer(string="Requests This Month",
                                                compute="_compute_tk_iso_requests_this_month")

    def _compute_tk_iso_requests_this_month(self):
        month = _month(fields.Date.context_today(self))
        usage = dict(self.env["tk.iso.ai.usage"].sudo()._read_group(
            [("agent_id", "in", self.ids), ("month", "=", month)], ["agent_id"], ["requests:sum"]))
        for agent in self:
            agent.tk_iso_requests_this_month = usage.get(agent, 0)

    def _tk_iso_over_budget(self):
        self.ensure_one()
        return bool(self.tk_iso_agent and self.tk_iso_monthly_budget
                    and self.tk_iso_requests_this_month >= self.tk_iso_monthly_budget)

    def _tk_iso_open_on(self, record):
        """A chat with this agent about ``record``: the agent's tools act on it, as the current user."""
        self.ensure_one()
        record.check_access("read")
        if self._tk_iso_over_budget():
            raise UserError(_("%(agent)s has used its %(budget)s requests this month. An ISO manager can raise the "
                              "budget in ISO Compliance › Configuration › AI Agents.", agent=self.name,
                              budget=self.tk_iso_monthly_budget))
        channel = self._create_ai_chat_channel(record.display_name)
        self.env["ai.session"].sudo().create({
            "agent_id": self.id, "channel_id": channel.id, "res_model": record._name, "res_id": record.id,
            "event_ids": [Command.create({"metadata": {"role": "user", "content": _(
                "You are working on %(model)s record %(id)s (%(name)s). Read it first, then do your task for it.",
                model=record._name, id=record.id, name=record.display_name)}})],
        })
        action = self.env["ir.actions.actions"]._for_xml_id("mail.action_discuss")
        action["context"] = {"active_id": f"discuss.channel_{channel.id}", "scoped_ai_agent_id": self.id}
        return action


class TkIsoAiUsage(models.Model):
    """Requests sent to the AI per ISO agent and month (Odoo records no credits per agent)."""
    _name = "tk.iso.ai.usage"
    _description = "AI Usage"
    _order = "month desc, agent_id"

    agent_id = fields.Many2one("ai.agent", string="Agent", required=True, ondelete="cascade", index=True)
    month = fields.Date(string="Month", required=True, index=True)
    requests = fields.Integer(string="Requests", default=0)

    _agent_month_uniq = models.Constraint("unique(agent_id, month)", "One counter per agent and month.")

    @api.model
    def _tk_iso_count(self, agent):
        if not agent or not agent.tk_iso_agent:
            return
        month = _month(fields.Date.context_today(self))
        usage = self.sudo().search([("agent_id", "=", agent.id), ("month", "=", month)], limit=1)
        if usage:
            self.env.cr.execute("UPDATE tk_iso_ai_usage SET requests = requests + 1 WHERE id = %s", [usage.id])
            usage.invalidate_recordset(["requests"])
        else:
            self.sudo().create({"agent_id": agent.id, "month": month, "requests": 1})


class AiSession(models.Model):
    _inherit = "ai.session"

    def _get_session_advance_unavailable_message(self):
        message = super()._get_session_advance_unavailable_message()
        if not message and self.agent_id and self.agent_id._tk_iso_over_budget():
            return _("%(agent)s has used its requests for this month.", agent=self.agent_id.name)
        return message

    def _submit_agent_request(self, message=None):
        if self.agent_id and self.agent_id._tk_iso_over_budget():
            raise UserError(_("%(agent)s has used its requests for this month.", agent=self.agent_id.name))
        return super()._submit_agent_request(message)

    def _save_and_submit_request(self, payload, **kwargs):
        self.env["tk.iso.ai.usage"]._tk_iso_count(self.agent_id)
        return super()._save_and_submit_request(payload, **kwargs)
