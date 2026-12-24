# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The one way TechKhedut apps call a model (plan 7): pick the model, estimate the cost, check
the budgets, call, run the tools the model asks for, log every round's tokens and cost.

    result = env['tk.ai.client']._tk_complete(
        feature='my_app.summary', prompt_code='my_app.summary', values={...},
        messages=[...], tools=[...], tool_handler=handler, json_schema={...}, record=record)

Usage is logged in a transaction of its own: what a call cost stays logged (and counts against
the budget) even when the caller's work is rolled back.
"""
import json
import logging
import time

from odoo import _, api, models
from odoo.exceptions import UserError

from .providers import CONVERSATIONS, ProviderError

_logger = logging.getLogger(__name__)

CHARS_PER_TOKEN = 3.5          # a cautious average: estimates err on the high side
TYPICAL_OUTPUT = 1500
MAX_TOOL_RESULT = 20000        # characters of a tool's answer sent back to the model


class TkAiClient(models.AbstractModel):
    _name = 'tk.ai.client'
    _description = 'AI Client'

    # ------------------------------------------------------------------
    # choosing and pricing
    # ------------------------------------------------------------------

    @api.model
    def _tk_model(self, model=None, prompt=None):
        """The model to call: the one given, the prompt's, else the default model of the first
        provider of this company that has a key."""
        if model:
            return model.sudo()
        if prompt and prompt.model_id:
            return prompt.model_id.sudo()
        providers = self.env['tk.ai.provider'].sudo().search([('company_id', 'in', [self.env.company.id, False])])
        for provider in providers:
            if provider._tk_api_key(raise_if_missing=False):
                found = provider.default_model_id or provider.model_ids[:1]
                if found:
                    return found
        raise UserError(_("No AI provider is ready: an administrator adds an API key in "
                          "Settings > TechKhedut AI > Providers."))

    @api.model
    def _tk_available(self):
        try:
            self._tk_model()
        except UserError:
            return False
        return True

    @api.model
    def _tk_estimate(self, model, chars, max_output, rounds=1):
        """{'input_tokens', 'typical', 'max'}: a call's cost, typical and at most (every output token used)."""
        tokens = int(chars / CHARS_PER_TOKEN) + 50
        return {
            'input_tokens': tokens,
            'typical': round(model._tk_cost(tokens * rounds, min(max_output, TYPICAL_OUTPUT) * rounds), 6),
            'max': round(model._tk_cost(tokens * rounds, max_output * rounds), 6),
        }

    @api.model
    def _tk_preview(self, *, messages=(), system='', prompt_code=None, values=None, model=None, tools=None,
                    max_output=None, rounds=1):
        """What a call would use and cost, and where the budget stands, before making it (for the UI)."""
        prompt, system, messages = self._tk_prepare(prompt_code, values, system, messages)
        model = self._tk_model(model, prompt)
        max_output = self._tk_max_output(model, prompt, max_output)
        chars = len(system) + sum(len(str(message['content'])) for message in messages) + len(json.dumps(tools or []))
        estimate = self._tk_estimate(model, chars, max_output, rounds)
        status = self.env['tk.ai.budget']._tk_status(self.env.user, self.env.company)
        return dict(estimate, model=model.name, provider=model.provider_id.name, budget=status,
                    allowed=not status or status['spent'] + estimate['max'] <= status['limit'])

    # ------------------------------------------------------------------
    # calling
    # ------------------------------------------------------------------

    @api.model
    def _tk_prepare(self, prompt_code, values, system, messages):
        prompt = self.env['tk.ai.prompt']
        messages = list(messages or [])
        if prompt_code:
            prompt = prompt.sudo().search([('code', '=', prompt_code)], limit=1)
            if not prompt:
                raise UserError(_("The AI prompt “%s” is missing (Settings > TechKhedut AI > Prompts).",
                                  prompt_code))
            prompt_system, template = prompt._tk_render(values or {})
            system = '\n\n'.join(part for part in (prompt_system, system) if part)
            if template:
                messages.append({'role': 'user', 'content': template})
        if not messages:
            raise UserError(_("Nothing to ask the model."))
        return prompt, system or '', messages

    @api.model
    def _tk_max_output(self, model, prompt, max_output):
        wanted = max_output or (prompt.max_output if prompt else 0) or 16000
        return min(wanted, model.max_output or wanted)

    @api.model
    def _tk_complete(self, *, feature, messages=(), system='', prompt_code=None, values=None, model=None,
                     tools=None, tool_handler=None, json_schema=None, max_output=None, effort=None, record=None,
                     max_rounds=6):
        """Call the model, run the tools it asks for, return the answer.

        tools: [{'name', 'description', 'parameters'}]; tool_handler(name, input) -> str or JSON-able
        (raise UserError to report a problem to the model). Returns {'text', 'json', 'model',
        'provider', 'input_tokens', 'output_tokens', 'cost', 'rounds', 'tools', 'estimate'}.
        """
        prompt, system, messages = self._tk_prepare(prompt_code, values, system, messages)
        model = self._tk_model(model, prompt)
        provider = model.provider_id
        max_output = self._tk_max_output(model, prompt, max_output)
        effort = effort or (prompt.effort if prompt else None)
        tools = [{'name': tool['name'], 'description': tool['description'], 'parameters': tool['parameters']}
                 for tool in tools or ()] if model.supports_tools else []
        chars = len(system) + sum(len(str(message['content'])) for message in messages) + len(json.dumps(tools))
        estimate = self._tk_estimate(model, chars, max_output)
        about = {'feature': feature, 'provider_id': provider.id, 'model_id': model.id, 'model_code': model.code}
        if record:
            about.update(res_model=record._name, res_id=record.id, res_name=record.display_name)
        Budget = self.env['tk.ai.budget']
        user, company = self.env.user, self.env.company
        try:
            Budget._tk_check(user, company, estimate['max'])
        except UserError as error:
            self._tk_log(dict(about, status='blocked', error=error.args[0]))
            raise
        try:
            conversation = CONVERSATIONS[provider.kind](
                api_key=provider.sudo()._tk_api_key(), model=model.code, base_url=provider.base_url,
                timeout=provider.timeout or 120, system=system, messages=messages, tools=tools,
                json_schema=json_schema, max_tokens=max_output, effort=effort)
        except ProviderError as error:
            raise UserError(self._tk_error_text(provider, error)) from error

        totals = {'input_tokens': 0, 'output_tokens': 0, 'cost': 0.0, 'rounds': 0}
        calls = []
        reply = None
        for round_index in range(max_rounds):
            if round_index:
                Budget._tk_check(user, company, estimate['max'], pending=totals['cost'])
            started = time.monotonic()
            try:
                reply = conversation.send()
            except ProviderError as error:
                self._tk_log(dict(about, status='error', error=error.message[:2000], request_id=error.request_id,
                                  duration_ms=int((time.monotonic() - started) * 1000)))
                raise UserError(self._tk_error_text(provider, error)) from error
            cost = model._tk_cost(reply.input_tokens, reply.output_tokens, reply.cache_read_tokens,
                                  reply.cache_write_tokens)
            self._tk_log(dict(
                about, status='refused' if reply.stop == 'refusal' else 'ok', model_code=reply.model or model.code,
                input_tokens=reply.input_tokens, output_tokens=reply.output_tokens,
                cache_read_tokens=reply.cache_read_tokens, cost=cost, request_id=reply.request_id,
                duration_ms=int((time.monotonic() - started) * 1000), error=reply.refusal or False))
            totals['input_tokens'] += reply.input_tokens
            totals['output_tokens'] += reply.output_tokens
            totals['cost'] += cost
            totals['rounds'] += 1
            if reply.stop == 'refusal':
                if reply.refusal:
                    raise UserError(_("The model declined to answer this request: %s", reply.refusal))
                raise UserError(_("The model declined to answer this request."))
            if reply.stop == 'tool' and reply.tool_calls and tool_handler:
                results = []
                for call in reply.tool_calls:
                    try:
                        output, is_error = tool_handler(call.name, call.input), False
                    except UserError as error:
                        output, is_error = error.args[0], True
                    text = output if isinstance(output, str) else json.dumps(output, default=str)
                    calls.append({'name': call.name, 'input': call.input, 'output': text[:2000], 'error': is_error})
                    results.append((call, text[:MAX_TOOL_RESULT], is_error))
                conversation.add_tool_results(results)
                continue
            break
        else:
            raise UserError(_("The model kept asking for tools after %s rounds: try a narrower question.", max_rounds))

        if reply.stop == 'max_tokens':
            raise UserError(_("The answer was cut off at %s tokens: raise “Max Output Tokens” on the prompt "
                              "(Settings > TechKhedut AI > Prompts).", max_output))
        data = None
        if json_schema:
            try:
                data = reply.json()
            except ValueError as error:
                raise UserError(_("The model's answer could not be read. Try again.")) from error
        return dict(totals, text=reply.text, json=data, model=reply.model or model.code,
                    provider=provider.name, tools=calls, estimate=estimate)

    @api.model
    def _tk_log(self, values):
        values = dict(values, user_id=self.env.uid, company_id=self.env.company.id)
        try:
            # its own transaction: the cost stays logged even when the caller's work is rolled back
            with self.env.registry.cursor() as cr:
                self.env(cr=cr, su=True)['tk.ai.usage'].create(values)
        except Exception:  # noqa: BLE001 - logging must never break the answer
            _logger.exception("TechKhedut AI: the usage of %s could not be logged", values.get('feature'))

    @api.model
    def _tk_error_text(self, provider, error):
        texts = {
            'auth': _("%s refused the API key: check it in Settings > TechKhedut AI > Providers.", provider.name),
            'rate_limit': _("%s is busy (rate limit): try again in a minute.", provider.name),
            'network': _("%s cannot be reached: check the server's internet access.", provider.name),
            'server': _("%s had an error on its side: try again later.", provider.name),
            'not_installed': error.message,
            'config': error.message,
        }
        return texts.get(error.kind) or _("%(provider)s: %(message)s", provider=provider.name, message=error.message)
