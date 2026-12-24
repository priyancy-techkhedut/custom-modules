# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""A conversation with a model kept on a record (the chat mixin): the questions, the answers,
and what each answer cost. Messages are read through their record (sudo), never directly:
whoever may read the record may read its conversation."""
from markupsafe import Markup, escape

from odoo import _, fields, models


class TkAiMessage(models.Model):
    _name = 'tk.ai.message'
    _description = 'AI Conversation Message'
    _order = 'id'

    res_model = fields.Char(string='Document Model', required=True, index=True)
    res_id = fields.Many2oneReference(string='Document', model_field='res_model', required=True, index=True)
    role = fields.Selection([('user', 'Question'), ('assistant', 'Answer')], required=True)
    content = fields.Text(required=True)
    cost = fields.Float(digits=(12, 6), help="In US dollars (answers only).")
    model_code = fields.Char(string='Model')
    author_id = fields.Many2one('res.users', string='By', default=lambda self: self.env.user)


class TkAiThreadMixin(models.AbstractModel):
    """Inherit to keep a conversation on a record: _tk_ai_history() for the next call,
    _tk_ai_append() to record a turn. Removing the record removes its messages."""
    _name = 'tk.ai.thread.mixin'
    _description = 'AI Conversation Mixin'

    tk_ai_message_ids = fields.One2many(
        'tk.ai.message', 'res_id', string='Messages', groups='base.group_system',
        domain=lambda self: [('res_model', '=', self._name)])
    tk_ai_conversation = fields.Html(string='Conversation', compute='_compute_tk_ai_conversation', sanitize=False)

    def _tk_ai_messages(self):
        self.ensure_one()
        return self.env['tk.ai.message'].sudo().search([('res_model', '=', self._name), ('res_id', '=', self.id)])

    def _compute_tk_ai_conversation(self):
        labels = {'user': _("Question"), 'assistant': _("Answer")}
        for record in self:
            parts = []
            for message in record._tk_ai_messages() if record.id else []:
                parts.append(Markup('<div class="o_tk_ai_message o_tk_ai_%s"><div class="o_tk_ai_who">%s · %s</div>'
                                    '<div class="o_tk_ai_text">%s</div></div>') % (
                    message.role, labels[message.role], message.author_id.name or '',
                    Markup('<br/>').join(escape(line) for line in (message.content or '').split('\n'))))
            record.tk_ai_conversation = Markup('').join(parts) if parts else False

    def _tk_ai_history(self, limit=20):
        """The last turns as [{'role', 'content'}], oldest first."""
        self.ensure_one()
        messages = self._tk_ai_messages().sorted('id')[-limit:]
        return [{'role': message.role, 'content': message.content} for message in messages]

    def _tk_ai_append(self, role, content, cost=0.0, model_code=False):
        self.ensure_one()
        return self.env['tk.ai.message'].sudo().create({
            'res_model': self._name, 'res_id': self.id, 'role': role, 'content': content,
            'cost': cost, 'model_code': model_code,
        })

    def unlink(self):
        messages = self.env['tk.ai.message'].sudo().search([('res_model', '=', self._name), ('res_id', 'in', self.ids)])
        res = super().unlink()
        messages.unlink()
        return res
