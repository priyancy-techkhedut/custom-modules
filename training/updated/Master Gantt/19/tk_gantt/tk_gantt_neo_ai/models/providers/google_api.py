# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Google's Gemini API (generateContent) over HTTPS, as Odoo Enterprise's own AI module calls it.

Gemini takes an OpenAPI subset for schemas (no additionalProperties, upper-case types), and
no JSON response mode together with function calling: with tools, the answer's JSON is
asked for in the prompt and read leniently.
"""
import requests

from .base import Conversation, ProviderError, Reply, ToolCall, status_error

DEFAULT_URL = 'https://generativelanguage.googleapis.com/v1beta'
DROPPED_KEYS = ('additionalProperties', '$schema', 'strict', 'title', 'default')


def gemini_schema(schema):
    """A JSON schema as Gemini's OpenAPI subset."""
    if isinstance(schema, list):
        return [gemini_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    out = {}
    for key, value in schema.items():
        if key in DROPPED_KEYS:
            continue
        if key == 'type':
            if isinstance(value, list):  # ["string", "null"]
                kinds = [kind for kind in value if kind != 'null']
                out['type'] = (kinds[0] if kinds else 'string').upper()
                out['nullable'] = 'null' in value
            else:
                out['type'] = str(value).upper()
        elif key == 'properties':
            out[key] = {name: gemini_schema(sub) for name, sub in value.items()}
        else:
            out[key] = gemini_schema(value)
    return out


class GoogleConversation(Conversation):

    def __init__(self, **values):
        super().__init__(**values)
        self.native = [{'role': 'model' if message['role'] == 'assistant' else 'user',
                        'parts': [{'text': message['content']}]} for message in self.messages]
        self.calls = 0

    def _body(self):
        config = {'maxOutputTokens': self.max_tokens}
        body = {'contents': self.native, 'generationConfig': config}
        if self.system:
            body['systemInstruction'] = {'parts': [{'text': self.system}]}
        if self.tools:
            body['tools'] = [{'functionDeclarations': [
                {'name': tool['name'], 'description': tool['description'],
                 'parameters': gemini_schema(tool['parameters'])} for tool in self.tools]}]
        elif self.json_schema:
            config['responseMimeType'] = 'application/json'
            config['responseSchema'] = gemini_schema(self.json_schema)
        return body

    def send(self):
        url = '%s/models/%s:generateContent' % (self.base_url or DEFAULT_URL, self.model)
        headers = {'x-goog-api-key': self.api_key, 'Content-Type': 'application/json'}
        try:
            response = requests.post(url, json=self._body(), headers=headers, timeout=self.timeout)
        except requests.exceptions.RequestException as error:
            raise ProviderError('network', str(error)) from error
        if response.status_code >= 400:
            try:
                message = response.json().get('error', {}).get('message') or response.text
            except ValueError:
                message = response.text
            raise status_error(response.status_code, message[:500])
        data = response.json()
        usage = data.get('usageMetadata') or {}
        reply = Reply(
            input_tokens=usage.get('promptTokenCount') or 0,
            output_tokens=(usage.get('candidatesTokenCount') or 0) + (usage.get('thoughtsTokenCount') or 0),
            cache_read_tokens=usage.get('cachedContentTokenCount') or 0,
            model=data.get('modelVersion') or self.model,
        )
        candidates = data.get('candidates') or []
        if not candidates:
            reason = (data.get('promptFeedback') or {}).get('blockReason') or ''
            reply.stop, reply.refusal = 'refusal', reason
            return reply
        candidate = candidates[0]
        parts = (candidate.get('content') or {}).get('parts') or []
        texts = []
        for part in parts:
            if 'functionCall' in part:
                call = part['functionCall']
                self.calls += 1
                reply.tool_calls.append(ToolCall(call.get('id') or 'call_%d' % self.calls, call.get('name') or '',
                                                 dict(call.get('args') or {})))
            elif part.get('text') and not part.get('thought'):
                texts.append(part['text'])
        reply.text = ''.join(texts)
        finish = candidate.get('finishReason') or 'STOP'
        if reply.tool_calls:
            reply.stop = 'tool'
        elif finish in ('SAFETY', 'PROHIBITED_CONTENT', 'BLOCKLIST', 'SPII', 'RECITATION'):
            reply.stop, reply.refusal = 'refusal', finish
        else:
            reply.stop = 'max_tokens' if finish == 'MAX_TOKENS' else 'end'
        self.native.append({'role': 'model', 'parts': parts})
        return reply

    def add_tool_results(self, results):
        self.native.append({'role': 'user', 'parts': [
            {'functionResponse': {'name': call.name, 'response': {'content': content, 'error': bool(is_error)}}}
            for call, content, is_error in results
        ]})
