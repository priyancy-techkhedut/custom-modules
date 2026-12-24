# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""OpenAI's Chat Completions API over HTTPS (as Odoo Enterprise's own AI module calls it), and
any endpoint that speaks it (OpenRouter, Ollama, vLLM, LiteLLM...: set the base URL)."""
import json

import requests

from .base import Conversation, ProviderError, Reply, ToolCall, status_error

DEFAULT_URL = 'https://api.openai.com/v1'


class OpenAIConversation(Conversation):

    def __init__(self, **values):
        super().__init__(**values)
        self.native = []
        if self.system:
            self.native.append({'role': 'system', 'content': self.system})
        self.native += [{'role': message['role'], 'content': message['content']} for message in self.messages]

    def _body(self):
        body = {'model': self.model, 'messages': self.native, 'max_completion_tokens': self.max_tokens}
        if self.tools:
            body['tools'] = [{'type': 'function', 'function': {
                'name': tool['name'], 'description': tool['description'], 'parameters': tool['parameters'],
                'strict': True}} for tool in self.tools]
        if self.json_schema:
            body['response_format'] = {'type': 'json_schema', 'json_schema': {
                'name': 'answer', 'schema': self.json_schema, 'strict': True}}
        if self.effort and self.model.startswith(('gpt-5', 'o')):
            body['reasoning_effort'] = self.effort
        return body

    def send(self):
        url = '%s/chat/completions' % (self.base_url or DEFAULT_URL)
        headers = {'Authorization': 'Bearer %s' % self.api_key, 'Content-Type': 'application/json'}
        try:
            response = requests.post(url, json=self._body(), headers=headers, timeout=self.timeout)
        except requests.exceptions.RequestException as error:
            raise ProviderError('network', str(error)) from error
        request_id = response.headers.get('x-request-id', '')
        if response.status_code >= 400:
            try:
                message = response.json().get('error', {}).get('message') or response.text
            except ValueError:
                message = response.text
            raise status_error(response.status_code, message[:500], request_id)
        data = response.json()
        choice = (data.get('choices') or [{}])[0]
        message = choice.get('message') or {}
        usage = data.get('usage') or {}
        reply = Reply(
            text=message.get('content') or '',
            input_tokens=usage.get('prompt_tokens') or 0,
            output_tokens=usage.get('completion_tokens') or 0,
            cache_read_tokens=(usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0,
            model=data.get('model') or self.model,
            request_id=request_id,
        )
        if message.get('refusal'):
            reply.stop, reply.refusal = 'refusal', message['refusal']
            return reply
        for call in message.get('tool_calls') or []:
            function = call.get('function') or {}
            try:
                arguments = json.loads(function.get('arguments') or '{}')
            except ValueError:
                arguments = {}
            reply.tool_calls.append(ToolCall(call.get('id') or '', function.get('name') or '', arguments))
        finish = choice.get('finish_reason')
        reply.stop = 'tool' if reply.tool_calls else {'length': 'max_tokens', 'content_filter': 'refusal'}.get(
            finish, 'end')
        self.native.append({key: value for key, value in message.items() if key in ('role', 'content', 'tool_calls')})
        return reply

    def add_tool_results(self, results):
        for call, content, _is_error in results:
            self.native.append({'role': 'tool', 'tool_call_id': call.id, 'content': content})
