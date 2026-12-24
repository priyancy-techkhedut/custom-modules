# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The provider adapters against faked transports: what they send, how they read the answer."""
import copy
from types import SimpleNamespace
from unittest.mock import patch

from odoo.tests import BaseCase, tagged

from ..models.providers import ProviderError
from ..models.providers.anthropic_api import FALLBACK_BETA, AnthropicConversation
from ..models.providers.google_api import GoogleConversation, gemini_schema
from ..models.providers.openai_api import OpenAIConversation

TOOL = {'name': 'simulate', 'description': 'Run a what-if.', 'parameters': {
    'type': 'object', 'properties': {'days': {'type': 'number'}}, 'required': ['days'], 'additionalProperties': False}}
SCHEMA = {'type': 'object', 'properties': {'answer': {'type': 'string'}}, 'required': ['answer'],
          'additionalProperties': False}


def block(**values):
    return SimpleNamespace(**values)


def message(content, stop='end_turn', **usage):
    return SimpleNamespace(content=content, stop_reason=stop, stop_details=None, model='claude-opus-5-5',
                           _request_id='req_1', usage=SimpleNamespace(
                               input_tokens=usage.get('input', 100), output_tokens=usage.get('output', 20),
                               cache_read_input_tokens=usage.get('cache_read', 0), cache_creation_input_tokens=0))


class FakeMessages:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def create(self, **params):
        self.calls.append(params)
        return self.replies.pop(0)


def fake_client(conversation, replies):
    messages = FakeMessages(replies)
    conversation.client = SimpleNamespace(messages=messages, beta=SimpleNamespace(messages=messages))
    return messages


class FakeResponse:
    def __init__(self, status, data, headers=None):
        self.status_code = status
        self._data = data
        self.headers = headers or {}
        self.text = str(data)

    def json(self):
        return self._data


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestAnthropic(BaseCase):

    def setUp(self):
        super().setUp()
        try:
            import anthropic  # noqa: F401, PLC0415
        except ImportError:
            self.skipTest("the anthropic package is not installed")

    def conversation(self, **values):
        return AnthropicConversation(**dict({
            'api_key': 'sk-test', 'model': 'claude-opus-5-5', 'system': 'You report on projects.',
            'messages': [{'role': 'user', 'content': 'How is it going?'}], 'max_tokens': 16000}, **values))

    def test_request(self):
        conversation = self.conversation(tools=[TOOL], json_schema=SCHEMA, effort='medium')
        sent = fake_client(conversation, [message([block(type='text', text='{"answer": "fine"}')])])
        reply = conversation.send()
        params = sent.calls[0]
        self.assertEqual(params['model'], 'claude-opus-5-5')
        self.assertEqual(params['system'][0]['cache_control'], {'type': 'ephemeral'}, "the facts are cached")
        self.assertTrue(params['tools'][0]['strict'])
        self.assertEqual(params['tools'][0]['input_schema'], TOOL['parameters'])
        self.assertEqual(params['output_config'], {'effort': 'medium',
                                                   'format': {'type': 'json_schema', 'schema': SCHEMA}})
        self.assertEqual((params['betas'], params['fallbacks']), ([FALLBACK_BETA], 'default'),
                         "a declined request goes to Anthropic's recommended fallback")
        self.assertNotIn('thinking', params, "Opus 5.5 thinks adaptively; it cannot be turned off")
        self.assertEqual(reply.json(), {'answer': 'fine'})
        self.assertEqual((reply.input_tokens, reply.output_tokens, reply.request_id), (100, 20, 'req_1'))

    def test_haiku_and_proxy(self):
        conversation = self.conversation(model='claude-haiku-4-5', effort='medium', base_url='https://proxy.example')
        sent = fake_client(conversation, [message([block(type='text', text='ok')])])
        conversation.send()
        params = sent.calls[0]
        self.assertNotIn('output_config', params, "Haiku takes no effort")
        self.assertNotIn('fallbacks', params, "no server-side fallbacks on Haiku, nor through a proxy")

    def test_tool_round(self):
        conversation = self.conversation(tools=[TOOL])
        first = [block(type='thinking', thinking=''), block(type='text', text='Let me check. '),
                 block(type='tool_use', id='toolu_1', name='simulate', input={'days': 2})]
        sent = fake_client(conversation, [message(first, stop='tool_use'), message([block(type='text', text='Done')])])
        reply = conversation.send()
        self.assertEqual(reply.stop, 'tool')
        self.assertEqual([(call.id, call.name, call.input) for call in reply.tool_calls],
                         [('toolu_1', 'simulate', {'days': 2})])
        conversation.add_tool_results([(reply.tool_calls[0], '{"finish": "2026-11-30"}', False)])
        final = conversation.send()
        history = sent.calls[1]['messages']
        self.assertIs(history[1]['content'], first, "the assistant's turn goes back unchanged, thinking included")
        self.assertEqual(history[2]['content'][0]['tool_use_id'], 'toolu_1')
        self.assertEqual((final.text, final.stop), ('Done', 'end'))

    def test_refusal(self):
        conversation = self.conversation()
        refused = message([], stop='refusal')
        refused.stop_details = SimpleNamespace(category='cyber', explanation='Not this one.')
        fake_client(conversation, [refused])
        reply = conversation.send()
        self.assertEqual((reply.stop, reply.refusal, reply.text), ('refusal', 'Not this one.', ''))

    def test_wire(self):
        """Through the real SDK down to HTTP (a mock transport): the request it sends, the reply it reads."""
        import json  # noqa: PLC0415
        import anthropic  # noqa: PLC0415
        import httpx2  # noqa: PLC0415
        seen = []

        def handler(request):
            seen.append((request.url.path, dict(request.headers), json.loads(request.content)))
            return httpx2.Response(200, json={
                'id': 'msg_1', 'type': 'message', 'role': 'assistant', 'model': 'claude-opus-5-5',
                'content': [{'type': 'text', 'text': '{"answer": "on track"}'}], 'stop_reason': 'end_turn',
                'stop_sequence': None, 'usage': {'input_tokens': 321, 'output_tokens': 45,
                                                 'cache_read_input_tokens': 300}}, headers={'request-id': 'req_9'})

        conversation = self.conversation(tools=[TOOL], json_schema=SCHEMA, effort='medium')
        transport = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handler))
        conversation.client = anthropic.Anthropic(api_key='sk-test', max_retries=0, http_client=transport)
        reply = conversation.send()
        path, headers, body = seen[0]
        self.assertEqual(path, '/v1/messages')
        self.assertIn(FALLBACK_BETA, headers.get('anthropic-beta', ''))
        self.assertEqual((body['model'], body['fallbacks']), ('claude-opus-5-5', 'default'))
        self.assertEqual(body['output_config'],
                         {'effort': 'medium', 'format': {'type': 'json_schema', 'schema': SCHEMA}})
        self.assertTrue(body['tools'][0]['strict'])
        self.assertEqual((reply.json(), reply.input_tokens, reply.cache_read_tokens, reply.request_id),
                         ({'answer': 'on track'}, 321, 300, 'req_9'))

    def test_errors(self):
        import anthropic
        import httpx2
        conversation = self.conversation()
        response = httpx2.Response(401, request=httpx2.Request('POST', 'https://api.anthropic.com/v1/messages'))
        conversation.client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(
            create=lambda **params: (_ for _ in ()).throw(anthropic.AuthenticationError(
                'invalid x-api-key', response=response, body=None)))))
        with self.assertRaises(ProviderError) as caught:
            conversation.send()
        self.assertEqual(caught.exception.kind, 'auth')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestOpenAI(BaseCase):

    def test_request_and_tools(self):
        conversation = OpenAIConversation(api_key='sk-o', model='gpt-5', system='Be brief.', messages=[
            {'role': 'user', 'content': 'Hi'}], tools=[TOOL], json_schema=SCHEMA, max_tokens=500, effort='low')
        answers = [
            FakeResponse(200, {'model': 'gpt-5', 'usage': {'prompt_tokens': 50, 'completion_tokens': 9},
                               'choices': [{'finish_reason': 'tool_calls', 'message': {
                                   'role': 'assistant', 'content': None, 'tool_calls': [{
                                       'id': 'call_1', 'type': 'function',
                                       'function': {'name': 'simulate', 'arguments': '{"days": 3}'}}]}}]}),
            FakeResponse(200, {'model': 'gpt-5', 'usage': {'prompt_tokens': 70, 'completion_tokens': 5,
                                                           'prompt_tokens_details': {'cached_tokens': 40}},
                               'choices': [{'finish_reason': 'stop', 'message': {
                                   'role': 'assistant', 'content': '{"answer": "ok"}'}}]}),
        ]
        bodies = []
        with patch('odoo.addons.tk_gantt_neo_ai.models.providers.openai_api.requests.post',
                   side_effect=lambda url, json, headers, timeout: bodies.append((url, copy.deepcopy(json), headers))
                   or answers.pop(0)):
            reply = conversation.send()
            self.assertEqual(reply.tool_calls[0].input, {'days': 3})
            conversation.add_tool_results([(reply.tool_calls[0], 'result', False)])
            final = conversation.send()
        url, body, headers = bodies[0]
        self.assertEqual(url, 'https://api.openai.com/v1/chat/completions')
        self.assertEqual(headers['Authorization'], 'Bearer sk-o')
        self.assertEqual(body['messages'][0], {'role': 'system', 'content': 'Be brief.'})
        self.assertTrue(body['tools'][0]['function']['strict'])
        self.assertEqual(body['response_format']['json_schema']['schema'], SCHEMA)
        self.assertEqual((body['reasoning_effort'], body['max_completion_tokens']), ('low', 500))
        self.assertEqual(bodies[1][1]['messages'][-1], {'role': 'tool', 'tool_call_id': 'call_1', 'content': 'result'})
        self.assertEqual((final.json(), final.cache_read_tokens), ({'answer': 'ok'}, 40))

    def test_errors(self):
        conversation = OpenAIConversation(api_key='k', model='gpt-4.1', messages=[{'role': 'user', 'content': 'x'}])
        for status, kind in ((401, 'auth'), (429, 'rate_limit'), (400, 'bad_request'), (503, 'server')):
            with patch('odoo.addons.tk_gantt_neo_ai.models.providers.openai_api.requests.post',
                       return_value=FakeResponse(status, {'error': {'message': 'nope'}})):
                with self.assertRaises(ProviderError) as caught:
                    conversation.send()
                self.assertEqual((caught.exception.kind, caught.exception.message), (kind, 'nope'))

    def test_compatible_endpoint(self):
        conversation = OpenAIConversation(api_key='none', model='llama3', base_url='http://localhost:11434/v1/',
                                          messages=[{'role': 'user', 'content': 'x'}], effort='low')
        seen = []
        with patch('odoo.addons.tk_gantt_neo_ai.models.providers.openai_api.requests.post',
                   side_effect=lambda url, json, headers, timeout: seen.append((url, json)) or FakeResponse(
                       200, {'choices': [{'finish_reason': 'stop', 'message': {'content': 'hi'}}]})):
            self.assertEqual(conversation.send().text, 'hi')
        self.assertEqual(seen[0][0], 'http://localhost:11434/v1/chat/completions')
        self.assertNotIn('reasoning_effort', seen[0][1], "only reasoning models take an effort")


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestGoogle(BaseCase):

    def test_request(self):
        conversation = GoogleConversation(api_key='g', model='gemini-2.5-flash', system='Be brief.', messages=[
            {'role': 'user', 'content': 'Hi'}, {'role': 'assistant', 'content': 'Hello'},
            {'role': 'user', 'content': 'Status?'}], json_schema=SCHEMA, max_tokens=300)
        seen = []
        data = {'modelVersion': 'gemini-2.5-flash', 'usageMetadata': {
            'promptTokenCount': 30, 'candidatesTokenCount': 8, 'thoughtsTokenCount': 4},
            'candidates': [{'finishReason': 'STOP', 'content': {'parts': [
                {'text': 'thinking...', 'thought': True}, {'text': '{"answer": "on track"}'}]}}]}
        with patch('odoo.addons.tk_gantt_neo_ai.models.providers.google_api.requests.post',
                   side_effect=lambda url, json, headers, timeout: seen.append((url, copy.deepcopy(json), headers))
                   or FakeResponse(200, data)):
            reply = conversation.send()
        url, body, headers = seen[0]
        self.assertTrue(url.endswith('/models/gemini-2.5-flash:generateContent'))
        self.assertEqual(headers['x-goog-api-key'], 'g')
        self.assertEqual([content['role'] for content in body['contents']], ['user', 'model', 'user'])
        self.assertEqual(body['generationConfig']['responseSchema'],
                         {'type': 'OBJECT', 'properties': {'answer': {'type': 'STRING'}}, 'required': ['answer']})
        self.assertEqual((reply.json(), reply.output_tokens), ({'answer': 'on track'}, 12),
                         "thoughts are billed as output, not shown")

    def test_function_call(self):
        conversation = GoogleConversation(api_key='g', model='gemini-2.5-pro', messages=[
            {'role': 'user', 'content': 'What if?'}], tools=[TOOL], json_schema=SCHEMA)
        data = {'candidates': [{'finishReason': 'STOP', 'content': {'role': 'model', 'parts': [
            {'functionCall': {'name': 'simulate', 'args': {'days': 5}}}]}}]}
        seen = []
        with patch('odoo.addons.tk_gantt_neo_ai.models.providers.google_api.requests.post',
                   side_effect=lambda url, json, headers, timeout: seen.append(json) or FakeResponse(200, data)):
            reply = conversation.send()
        self.assertNotIn('responseMimeType', seen[0]['generationConfig'], "no JSON mode together with tools")
        self.assertEqual((reply.stop, reply.tool_calls[0].name, reply.tool_calls[0].input), ('tool', 'simulate',
                                                                                              {'days': 5}))
        conversation.add_tool_results([(reply.tool_calls[0], 'ok', False)])
        self.assertEqual(conversation.native[-1]['parts'][0]['functionResponse']['name'], 'simulate')

    def test_schema(self):
        self.assertEqual(gemini_schema({'type': ['string', 'null'], 'additionalProperties': False}),
                         {'type': 'STRING', 'nullable': True})
        blocked = GoogleConversation(api_key='g', model='m', messages=[{'role': 'user', 'content': 'x'}])
        with patch('odoo.addons.tk_gantt_neo_ai.models.providers.google_api.requests.post',
                   return_value=FakeResponse(200, {'promptFeedback': {'blockReason': 'SAFETY'}})):
            reply = blocked.send()
        self.assertEqual((reply.stop, reply.refusal), ('refusal', 'SAFETY'))
