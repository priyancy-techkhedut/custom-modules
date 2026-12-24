# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Claude, through Anthropic's official Python SDK (`pip install anthropic`).

* The system prompt is marked for prompt caching (repeated questions about the same
  facts reuse it).
* Effort (low / medium / high) goes in output_config; Haiku takes none.
* JSON answers use structured outputs (output_config.format), tools are strict.
* On the current Opus, Sonnet and Fable models a declined request is re-run on
  Anthropic's recommended fallback model (server-side "fallbacks": "default"), on the
  Claude API itself only (not through a custom base URL).
* The assistant's content goes back unchanged on the next round (thinking blocks included).
"""
from .base import Conversation, ProviderError, Reply, ToolCall

FALLBACK_MODELS = ('claude-opus-5-5', 'claude-opus-5', 'claude-sonnet-5-5', 'claude-fable-5-1')
FALLBACK_BETA = 'server-side-fallback-2026-07-01'


def _sdk():
    try:
        import anthropic  # noqa: PLC0415 (optional: only Claude providers need it)
    except ImportError as error:
        raise ProviderError('not_installed', "The Python package \"anthropic\" is not installed on the server "
                                             "(pip install anthropic).") from error
    return anthropic


class AnthropicConversation(Conversation):

    def __init__(self, **values):
        super().__init__(**values)
        anthropic = _sdk()
        options = {'api_key': self.api_key, 'timeout': float(self.timeout), 'max_retries': 2}
        if self.base_url:
            options['base_url'] = self.base_url
        self.client = anthropic.Anthropic(**options)
        self.native = [{'role': message['role'], 'content': message['content']} for message in self.messages]

    def _params(self):
        params = {'model': self.model, 'max_tokens': self.max_tokens, 'messages': self.native}
        if self.system:
            params['system'] = [{'type': 'text', 'text': self.system, 'cache_control': {'type': 'ephemeral'}}]
        if self.tools:
            params['tools'] = [{'name': tool['name'], 'description': tool['description'],
                                'input_schema': tool['parameters'], 'strict': True} for tool in self.tools]
        output_config = {}
        if self.effort and not self.model.startswith('claude-haiku'):
            output_config['effort'] = self.effort
        if self.json_schema:
            output_config['format'] = {'type': 'json_schema', 'schema': self.json_schema}
        if output_config:
            params['output_config'] = output_config
        return params

    def send(self):
        anthropic = _sdk()
        params = self._params()
        try:
            if not self.base_url and self.model in FALLBACK_MODELS:
                response = self.client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks='default', **params)
            else:
                response = self.client.messages.create(**params)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as error:
            raise ProviderError('auth', error.message, getattr(error, 'request_id', '') or '') from error
        except anthropic.RateLimitError as error:
            raise ProviderError('rate_limit', error.message, getattr(error, 'request_id', '') or '') from error
        except (anthropic.BadRequestError, anthropic.NotFoundError) as error:
            raise ProviderError('bad_request', error.message, getattr(error, 'request_id', '') or '') from error
        except anthropic.APIStatusError as error:
            kind = 'server' if error.status_code >= 500 else 'bad_request'
            raise ProviderError(kind, error.message, getattr(error, 'request_id', '') or '') from error
        except anthropic.APIConnectionError as error:
            raise ProviderError('network', str(error)) from error
        return self._reply(response)

    def _reply(self, response):
        usage = response.usage
        reply = Reply(
            input_tokens=usage.input_tokens or 0,
            output_tokens=usage.output_tokens or 0,
            cache_read_tokens=getattr(usage, 'cache_read_input_tokens', 0) or 0,
            cache_write_tokens=getattr(usage, 'cache_creation_input_tokens', 0) or 0,
            model=getattr(response, 'model', '') or self.model,
            request_id=getattr(response, '_request_id', '') or '',
        )
        if response.stop_reason == 'refusal':
            details = getattr(response, 'stop_details', None)
            reply.stop = 'refusal'
            reply.refusal = (getattr(details, 'explanation', '') or '') if details else ''
            return reply
        texts = []
        for block in response.content:
            if block.type == 'text':
                texts.append(block.text)
            elif block.type == 'tool_use':
                reply.tool_calls.append(ToolCall(block.id, block.name, dict(block.input or {})))
        reply.text = ''.join(texts)
        reply.stop = {'tool_use': 'tool', 'max_tokens': 'max_tokens'}.get(response.stop_reason, 'end')
        # the next round needs the assistant's turn exactly as it came (thinking blocks included)
        self.native.append({'role': 'assistant', 'content': response.content})
        return reply

    def add_tool_results(self, results):
        self.native.append({'role': 'user', 'content': [
            {'type': 'tool_result', 'tool_use_id': call.id, 'content': content, 'is_error': bool(is_error)}
            for call, content, is_error in results
        ]})
