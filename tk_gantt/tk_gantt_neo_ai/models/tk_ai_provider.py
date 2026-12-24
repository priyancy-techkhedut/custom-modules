# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import os

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .providers import KNOWN_MODELS

KINDS = [
    ('anthropic', 'Anthropic (Claude)'),
    ('openai', 'OpenAI'),
    ('google', 'Google (Gemini)'),
    ('openai_compatible', 'OpenAI-Compatible Endpoint'),
]
# where a provider's key comes from besides its own field: environment variables on the server
# (Odoo 20's AI app works through Odoo's own service: it has no OpenAI or Gemini key to reuse)
ENV_KEYS = {
    'anthropic': ('ANTHROPIC_API_KEY',),
    'openai': ('OPENAI_API_KEY',),
    'google': ('GEMINI_API_KEY', 'GOOGLE_API_KEY'),
    'openai_compatible': ('OPENAI_API_KEY',),
}


class TkAiProvider(models.Model):
    _name = 'tk.ai.provider'
    _description = 'AI Provider'
    _order = 'sequence, id'

    name = fields.Char(required=True)
    kind = fields.Selection(KINDS, string='Provider', required=True, default='anthropic')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', string='Company', index=True,
                                 help="Empty: every company may use this provider.")
    key_source = fields.Selection([
        ('own', 'Key Stored Here'),
        ('env', 'Server Environment'),
    ], string='API Key From', default='own', required=True,
        help="Server Environment: a variable such as ANTHROPIC_API_KEY on the Odoo server.")
    api_key = fields.Char(string='API Key', copy=False, groups='base.group_system')
    key_hint = fields.Char(string='Key', compute='_compute_key_hint')
    base_url = fields.Char(string='Base URL', help="Only for a proxy or an OpenAI-compatible endpoint "
                                                   "(OpenRouter, Ollama, vLLM...). Empty: the provider's own API.")
    timeout = fields.Integer(string='Timeout (s)', default=120)
    model_ids = fields.One2many('tk.ai.model', 'provider_id', string='Models')
    default_model_id = fields.Many2one('tk.ai.model', string='Default Model',
                                       domain="[('provider_id', '=', id)]")

    @api.depends('kind', 'key_source', 'api_key')
    @api.depends_context('uid')
    def _compute_key_hint(self):
        for provider in self:
            key = provider.sudo()._tk_api_key(raise_if_missing=False)
            provider.key_hint = ('…' + key[-4:]) if key and len(key) > 8 else (_("Key set") if key else _("No key"))

    @api.model_create_multi
    def create(self, vals_list):
        providers = super().create(vals_list)
        for provider in providers.filtered(lambda item: not item.model_ids):
            provider._tk_add_known_models()
        return providers

    def _tk_add_known_models(self):
        """The provider's current models with their list prices; the first becomes the default."""
        self.ensure_one()
        Model = self.env['tk.ai.model']
        for sequence, (code, name, price_in, price_out, context, max_output, tools) in enumerate(
                KNOWN_MODELS.get(self.kind, ()), start=1):
            model = Model.create({
                'provider_id': self.id, 'sequence': sequence, 'code': code, 'name': name,
                'price_input': price_in, 'price_output': price_out, 'context_window': context,
                'max_output': max_output, 'supports_tools': tools,
            })
            if sequence == 1 and not self.default_model_id:
                self.default_model_id = model

    def _tk_api_key(self, raise_if_missing=True):
        """The key, server-side only: never put it in a response. sudo() callers only."""
        self.ensure_one()
        key = ''
        if self.key_source == 'own':
            key = self.sudo().api_key or ''
        if not key and self.key_source == 'env':
            key = next((os.environ[name] for name in ENV_KEYS.get(self.kind, ()) if os.environ.get(name)), '')
        if not key and self.kind == 'openai_compatible' and self.base_url:
            key = 'none'  # local servers (Ollama, vLLM) take any key
        if not key and raise_if_missing:
            raise UserError(_("The AI provider \"%s\" has no API key. An administrator sets it in "
                              "Settings > TechKhedut AI > Providers.", self.name))
        return key

    def action_tk_test(self):
        """One tiny call: the key, the model and the network work."""
        self.ensure_one()
        result = self.env['tk.ai.client']._tk_complete(
            feature='tk_ai_core.test', model=self.default_model_id or self.model_ids[:1],
            messages=[{'role': 'user', 'content': "Reply with the single word OK."}], max_output=64,
        )
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'title': _("%s answered", result['model']),
                'message': _("“%(text)s” — %(tokens)s tokens, %(cost)s USD",
                             text=(result['text'] or '').strip()[:60], tokens=result['input_tokens'] +
                             result['output_tokens'], cost='%.5f' % result['cost']),
            },
        }


class TkAiModel(models.Model):
    _name = 'tk.ai.model'
    _description = 'AI Model'
    _order = 'provider_id, sequence, id'
    _rec_names_search = ('name', 'code')

    provider_id = fields.Many2one('tk.ai.provider', string='Provider', required=True, ondelete='cascade',
                                  index=True)
    kind = fields.Selection(related='provider_id.kind', store=True, string='Provider Type')
    name = fields.Char(required=True, copy=True)  # a copied provider keeps its model names
    code = fields.Char(string='Model ID', required=True, help="The model's identifier in the provider's API.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    # US dollars, as providers price them; plain decimals: a call often costs a fraction of a cent
    price_input = fields.Float(string='Input Price (USD)', digits=(12, 4), help="Per million input tokens.")
    price_output = fields.Float(string='Output Price (USD)', digits=(12, 4),
                                help="Per million output tokens (thinking included).")
    context_window = fields.Integer(string='Context Window')
    max_output = fields.Integer(string='Max Output Tokens', default=16000)
    supports_tools = fields.Boolean(string='Tools', default=True)

    @api.depends('name', 'provider_id.name')
    def _compute_display_name(self):
        for model in self:
            model.display_name = '%s (%s)' % (model.name, model.provider_id.name) if model.provider_id else model.name

    def _tk_cost(self, input_tokens, output_tokens, cache_read=0, cache_write=0):
        """Price of a call: cache reads at a tenth of the input price, cache writes at 1.25 times."""
        self.ensure_one()
        return ((input_tokens + 0.1 * cache_read + 1.25 * cache_write) * (self.price_input or 0.0)
                + output_tokens * (self.price_output or 0.0)) / 1e6
