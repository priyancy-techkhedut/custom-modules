# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Provider adapters in plain Python: no Odoo import here (tested on their own)."""
from .anthropic_api import AnthropicConversation
from .base import Conversation, ProviderError, Reply, ToolCall
from .google_api import GoogleConversation
from .openai_api import OpenAIConversation

CONVERSATIONS = {
    'anthropic': AnthropicConversation,
    'openai': OpenAIConversation,
    'openai_compatible': OpenAIConversation,
    'google': GoogleConversation,
}

# Known models and list prices (USD per million tokens) when a provider is created; administrators
# keep them up to date on the model records. Anthropic: platform.claude.com pricing (2026-09).
# OpenAI and Google: their public price lists (check yours: contracts and regions differ).
KNOWN_MODELS = {
    'anthropic': [
        # code, name, input $/M, output $/M, context window, max output, tools
        ('claude-opus-5-5', 'Claude Opus 5.5', 4.0, 20.0, 1000000, 128000, True),
        ('claude-sonnet-5-5', 'Claude Sonnet 5.5', 2.0, 10.0, 1000000, 128000, True),
        ('claude-haiku-4-5', 'Claude Haiku 4.5', 1.0, 5.0, 200000, 64000, True),
        ('claude-fable-5-1', 'Claude Fable 5.1', 10.0, 50.0, 1000000, 128000, True),
    ],
    'openai': [
        ('gpt-5', 'GPT-5', 1.25, 10.0, 400000, 128000, True),
        ('gpt-5-mini', 'GPT-5 mini', 0.25, 2.0, 400000, 128000, True),
        ('gpt-4.1', 'GPT-4.1', 2.0, 8.0, 1047576, 32768, True),
        ('gpt-4.1-mini', 'GPT-4.1 mini', 0.4, 1.6, 1047576, 32768, True),
    ],
    'google': [
        ('gemini-2.5-pro', 'Gemini 2.5 Pro', 1.25, 10.0, 1048576, 65536, True),
        ('gemini-2.5-flash', 'Gemini 2.5 Flash', 0.3, 2.5, 1048576, 65536, True),
    ],
    'openai_compatible': [],
}
