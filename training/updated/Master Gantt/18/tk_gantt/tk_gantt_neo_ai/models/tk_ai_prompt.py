# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re

from odoo import fields, models

PLACEHOLDER = re.compile(r'\{([A-Za-z_][A-Za-z0-9_]*)\}')


class TkAiPrompt(models.Model):
    """A prompt template, kept as a record so customers can tune it (apps ship theirs as data)."""
    _name = 'tk.ai.prompt'
    _description = 'AI Prompt Template'
    _order = 'app, code'

    code = fields.Char(required=True, help="The key the app asks for, e.g. tk_gantt_neo_ai.report.")
    name = fields.Char(required=True)
    app = fields.Char(string='App', help="The module that uses it.")
    active = fields.Boolean(default=True)
    system = fields.Text(string='System Prompt', help="Instructions and context. {placeholders} are filled in.")
    template = fields.Text(string='User Message', help="The question sent, with {placeholders}.")
    model_id = fields.Many2one('tk.ai.model', string='Model', help="Empty: the default model of the first provider.")
    max_output = fields.Integer(string='Max Output Tokens', default=16000,
                                help="Thinking counts as output: too low cuts the answer short.")
    effort = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ], string='Effort', default='medium', help="How hard the model thinks (models that support it).")
    description = fields.Text()

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)',
         'A prompt with this code exists already.'),
    ]

    def _tk_render(self, values):
        """(system, user message) with the {placeholders} filled in, in one pass: other braces (a JSON
        example in the prompt) and unknown placeholders stay as written."""
        self.ensure_one()
        fill = lambda match: str(values[match.group(1)]) if match.group(1) in values else match.group(0)
        render = lambda text: PLACEHOLDER.sub(fill, text or '')
        return render(self.system), render(self.template)
