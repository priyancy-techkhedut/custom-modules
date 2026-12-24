# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The client: which model, the budget stop, the usage log, the tool loop, refusals, keys."""
from contextlib import contextmanager
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged

from ..models import tk_ai_client
from ..models.providers import Conversation, ProviderError, Reply, ToolCall

CONVERSATIONS = 'odoo.addons.tk_gantt_neo_ai.models.tk_ai_client.CONVERSATIONS'


class Scripted(Conversation):
    """A conversation that answers from a script: [Reply or ProviderError]."""
    script = []
    seen = []

    def send(self):
        type(self).seen.append({'system': self.system, 'messages': list(self.messages), 'tools': self.tools,
                                'model': self.model, 'max_tokens': self.max_tokens, 'effort': self.effort,
                                'api_key': self.api_key})
        step = type(self).script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step

    def add_tool_results(self, results):
        self.messages.append({'role': 'user', 'content': '; '.join('%s=%s' % (call.name, text)
                                                                  for call, text, _error in results)})


class AiCase(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['tk.ai.provider'].with_context(active_test=False).search([]).write({'active': False})
        cls.provider = cls.env['tk.ai.provider'].create({'name': 'Test Claude', 'kind': 'anthropic',
                                                         'api_key': 'sk-ant-test-123456789', 'sequence': 1})
        cls.model = cls.provider.default_model_id
        cls.user = new_test_user(cls.env, login='tkai_user', groups='base.group_user')
        cls.env['tk.ai.budget'].search([]).write({'active': False})
        cls.budget = cls.env['tk.ai.budget'].create({'company_id': cls.env.company.id, 'monthly_limit': 10.0})

    def setUp(self):
        super().setUp()
        self.enterContext(self.registry_test_mode())  # the usage log's own cursor works inside the test's transaction
        Scripted.script, Scripted.seen = [], []
        patcher = patch.dict(CONVERSATIONS, {'anthropic': Scripted})
        patcher.start()
        self.addCleanup(patcher.stop)

    @contextmanager
    def logged_error(self, regex):
        """assertRaisesRegex without its savepoint. The usage row is written through the AI log's own cursor
        (a test cursor in the test's transaction on Odoo 20), and assertRaises rolls its savepoint back
        when the error is raised: the row must survive the failed call, as it does in production."""
        try:
            yield
        except UserError as error:
            self.assertRegex(str(error), regex)
        else:
            self.fail("UserError not raised")

    def usage(self):
        return self.env['tk.ai.usage'].sudo().search([], order='id')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestClient(AiCase):

    def test_known_models_and_default(self):
        self.assertEqual(self.model.code, 'claude-opus-5-5', "the current Opus is the default")
        self.assertEqual(self.provider.model_ids.mapped('code'),
                         ['claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-4-5', 'claude-fable-5-1'])
        self.assertEqual((self.model.price_input, self.model.price_output), (4.0, 20.0))
        self.assertAlmostEqual(self.model._tk_cost(1_000_000, 100_000), 6.0)
        self.assertAlmostEqual(self.model._tk_cost(0, 0, cache_read=1_000_000), 0.4, msg="cache reads at a tenth")

    def test_simple_call_is_logged(self):
        Scripted.script = [Reply(text='All on track.', input_tokens=1200, output_tokens=300, model='claude-opus-5-5')]
        partner = self.env.user.partner_id
        result = self.env['tk.ai.client'].with_user(self.user)._tk_complete(
            feature='test.status', messages=[{'role': 'user', 'content': 'Status?'}], system='Be brief.',
            record=partner, effort='low')
        self.assertEqual(result['text'], 'All on track.')
        self.assertAlmostEqual(result['cost'], (1200 * 4 + 300 * 20) / 1e6)
        self.assertEqual(Scripted.seen[0]['api_key'], 'sk-ant-test-123456789')
        self.assertEqual(Scripted.seen[0]['effort'], 'low')
        log = self.usage()
        self.assertEqual(len(log), 1)
        self.assertEqual((log.user_id, log.feature, log.res_model, log.res_id, log.status, log.input_tokens),
                         (self.user, 'test.status', 'res.partner', partner.id, 'ok', 1200))
        self.assertAlmostEqual(log.cost, result['cost'])

    def test_budget_stops_before_the_call(self):
        self.env['tk.ai.usage'].sudo().create({'company_id': self.env.company.id, 'user_id': self.user.id,
                                               'feature': 'earlier', 'cost': 9.9})
        with self.logged_error('AI budget'):
            self.env['tk.ai.client'].with_user(self.user)._tk_complete(
                feature='test.big', messages=[{'role': 'user', 'content': 'x' * 7000}], max_output=16000)
        self.assertEqual(Scripted.seen, [], "nothing was sent")
        self.assertEqual(self.usage()[-1].status, 'blocked')
        preview = self.env['tk.ai.client'].with_user(self.user)._tk_preview(
            messages=[{'role': 'user', 'content': 'x' * 7000}], max_output=16000)
        self.assertFalse(preview['allowed'])
        self.assertAlmostEqual(preview['budget']['spent'], 9.9)
        self.assertGreater(preview['max'], preview['typical'])

    def test_user_cap(self):
        self.env['tk.ai.budget'].create({'company_id': self.env.company.id, 'user_id': self.user.id,
                                         'monthly_limit': 0.01})
        status = self.env['tk.ai.budget']._tk_status(self.user, self.env.company)
        self.assertEqual((status['limit'], status['user_cap']), (0.01, True), "the tightest cap counts")
        with self.assertRaises(UserError):
            self.env['tk.ai.client'].with_user(self.user)._tk_complete(
                feature='test', messages=[{'role': 'user', 'content': 'hello'}])

    def test_tool_loop(self):
        Scripted.script = [
            Reply(text='', stop='tool', tool_calls=[ToolCall('t1', 'simulate', {'days': 2})], input_tokens=500,
                  output_tokens=40),
            Reply(text='{"answer": "two days later"}', input_tokens=700, output_tokens=60),
        ]
        handled = []

        def handler(name, values):
            handled.append((name, values))
            return {'finish': '2026-12-02'}

        result = self.env['tk.ai.client']._tk_complete(
            feature='test.tools', messages=[{'role': 'user', 'content': 'What if?'}],
            tools=[{'name': 'simulate', 'description': 'What-if', 'parameters': {'type': 'object'}}],
            tool_handler=handler, json_schema={'type': 'object'})
        self.assertEqual(handled, [('simulate', {'days': 2})])
        self.assertEqual(result['json'], {'answer': 'two days later'})
        self.assertEqual((result['rounds'], result['input_tokens']), (2, 1200))
        self.assertIn('simulate={"finish": "2026-12-02"}', Scripted.seen[1]['messages'][-1]['content'])
        self.assertEqual(len(self.usage()), 2, "every round is logged")
        self.assertEqual(result['tools'][0]['name'], 'simulate')

    def test_tool_errors_go_back_to_the_model(self):
        Scripted.script = [Reply(stop='tool', tool_calls=[ToolCall('t1', 'simulate', {})]), Reply(text='Sorry.')]

        def handler(name, values):
            raise UserError("No task named Foo")

        result = self.env['tk.ai.client']._tk_complete(
            feature='test', messages=[{'role': 'user', 'content': 'x'}], tool_handler=handler,
            tools=[{'name': 'simulate', 'description': 'd', 'parameters': {'type': 'object'}}])
        self.assertEqual(result['text'], 'Sorry.')
        self.assertTrue(result['tools'][0]['error'])

    def test_refusal_and_cut_off(self):
        Scripted.script = [Reply(stop='refusal', refusal='policy', input_tokens=10)]
        with self.logged_error('declined'):
            self.env['tk.ai.client']._tk_complete(feature='test', messages=[{'role': 'user', 'content': 'x'}])
        self.assertEqual(self.usage()[-1].status, 'refused')
        Scripted.script = [Reply(text='{"answer": "trunc', stop='max_tokens', output_tokens=100)]
        with self.logged_error('cut off'):
            self.env['tk.ai.client']._tk_complete(feature='test', messages=[{'role': 'user', 'content': 'x'}],
                                                  json_schema={'type': 'object'}, max_output=100)

    def test_provider_errors(self):
        Scripted.script = [ProviderError('auth', 'invalid x-api-key')]
        with self.logged_error('refused the API key'):
            self.env['tk.ai.client']._tk_complete(feature='test', messages=[{'role': 'user', 'content': 'x'}])
        log = self.usage()[-1]
        self.assertEqual((log.status, log.error), ('error', 'invalid x-api-key'))

    def test_prompt_template(self):
        prompt = self.env['tk.ai.prompt'].create({
            'code': 'test.prompt', 'name': 'Test', 'system': 'You report on {project}.',
            'template': 'How is {project} doing? {unknown}', 'effort': 'high', 'max_output': 4000,
            'model_id': self.provider.model_ids.filtered(lambda m: m.code == 'claude-sonnet-5-5').id})
        Scripted.script = [Reply(text='Fine.')]
        self.env['tk.ai.client']._tk_complete(feature='test', prompt_code=prompt.code, values={'project': 'Tower'})
        seen = Scripted.seen[0]
        self.assertEqual(seen['system'], 'You report on Tower.')
        self.assertEqual(seen['messages'][-1]['content'], 'How is Tower doing? {unknown}')
        self.assertEqual((seen['model'], seen['effort'], seen['max_tokens']), ('claude-sonnet-5-5', 'high', 4000))

    def test_no_provider(self):
        self.provider.api_key = False
        self.assertFalse(self.env['tk.ai.client']._tk_available())
        with self.assertRaisesRegex(UserError, 'No AI provider is ready'):
            self.env['tk.ai.client']._tk_complete(feature='test', messages=[{'role': 'user', 'content': 'x'}])

    def test_server_environment_key(self):
        """Odoo 20's AI app has no OpenAI or Gemini key to reuse: a key comes from the provider or the server."""
        self.assertNotIn('odoo', dict(self.env['tk.ai.provider']._fields['key_source'].selection))
        provider = self.env['tk.ai.provider'].create({'name': 'OpenAI (server)', 'kind': 'openai',
                                                      'key_source': 'env'})
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'sk-env-openai-key-0001'}):
            self.assertEqual(provider.sudo()._tk_api_key(), 'sk-env-openai-key-0001')
            provider.invalidate_recordset(['key_hint'])
            self.assertEqual(provider.key_hint, '…0001', "only the last four characters are shown")
        self.assertEqual(provider.default_model_id.code, 'gpt-5')

    def test_keys_stay_with_administrators(self):
        provider = self.provider.with_user(self.user)
        with self.assertRaises(AccessError):
            provider.read(['name'])
        admin_view = self.provider.read(['api_key', 'key_hint'])[0]
        self.assertEqual(admin_view['key_hint'], '…6789')
        usage = self.env['tk.ai.usage'].sudo()
        own = usage.create({'user_id': self.user.id, 'company_id': self.env.company.id, 'feature': 'a', 'cost': 1})
        usage.create({'user_id': self.env.uid, 'company_id': self.env.company.id, 'feature': 'b', 'cost': 2})
        self.assertEqual(self.env['tk.ai.usage'].with_user(self.user).search([]), own, "each user sees their own")

    def test_install_hook(self):
        self.assertTrue(self.env['tk.ai.provider'].with_context(active_test=False).search_count(
            [('kind', '=', 'anthropic'), ('id', '!=', self.provider.id)]), "a Claude provider waits for its key")
        self.assertTrue(tk_ai_client.CHARS_PER_TOKEN)
