# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""What every provider adapter speaks: plain Python, no Odoo.

A Conversation holds one exchange with a model in the provider's own message format:
send() returns a Reply (text, tool calls, token usage); add_tool_results() answers the
tool calls of the last reply before the next send().

Neutral inputs:
* messages: [{'role': 'user' | 'assistant', 'content': str}]
* tools: [{'name': str, 'description': str, 'parameters': JSON schema}]
  (strict-ready schemas: every property required, additionalProperties false)
* json_schema: the shape the final answer must have, or None for free text
"""
import json
from dataclasses import dataclass, field


class ProviderError(Exception):
    """A call failed. `kind`: auth | rate_limit | network | bad_request | server | not_installed | config."""

    def __init__(self, kind, message, request_id=''):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.request_id = request_id


@dataclass(slots=True)
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass(slots=True)
class Reply:
    text: str = ''
    tool_calls: list = field(default_factory=list)   # [ToolCall]
    stop: str = 'end'                                 # end | tool | max_tokens | refusal
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    model: str = ''                                   # the model that answered (fallbacks can change it)
    request_id: str = ''
    refusal: str = ''                                 # why a model declined, when it says

    def json(self):
        """The text as JSON: the first object in it (models sometimes wrap it in a code fence)."""
        text = (self.text or '').strip()
        if text.startswith('```'):
            text = text.strip('`')
            text = text[text.find('\n') + 1:] if '\n' in text else text
        start, end = text.find('{'), text.rfind('}')
        if start < 0 or end < start:
            raise ValueError('no JSON object in the answer')
        return json.loads(text[start:end + 1])


class Conversation:
    """One exchange with a model. Subclasses implement send() and add_tool_results()."""

    def __init__(self, *, api_key, model, base_url='', timeout=120, system='', messages=(), tools=(),
                 json_schema=None, max_tokens=16000, effort=None):
        self.api_key = api_key
        self.model = model
        self.base_url = (base_url or '').rstrip('/')
        self.timeout = timeout
        self.system = system or ''
        self.messages = [dict(message) for message in messages]
        self.tools = list(tools or ())
        self.json_schema = json_schema
        self.max_tokens = max_tokens
        self.effort = effort

    def send(self):
        raise NotImplementedError

    def add_tool_results(self, results):
        """results: [(ToolCall, content str, is_error bool)] for every call of the last reply."""
        raise NotImplementedError


def status_error(status, message, request_id=''):
    """ProviderError of an HTTP status."""
    if status in (401, 403):
        return ProviderError('auth', message, request_id)
    if status == 429:
        return ProviderError('rate_limit', message, request_id)
    if status >= 500:
        return ProviderError('server', message, request_id)
    return ProviderError('bad_request', message, request_id)
