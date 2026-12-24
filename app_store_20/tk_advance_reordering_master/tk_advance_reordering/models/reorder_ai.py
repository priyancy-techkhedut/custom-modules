# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The optional AI layer (off by default). The app's own engine always forecasts; the AI only gives a second opinion
that waits in Review Changes, answers questions from the app's numbers, and turns pasted text into planned demand.

Gemini, Claude or ChatGPT with the company's own key, called over plain HTTP with `requests` (shipped with Odoo, no new
library). The key is readable by administrators only (their Settings page shows it as dots), sent only to the chosen
provider and never written to a log. Every call
is logged with its tokens; a monthly token limit pauses the AI. When the provider fails, the engine's numbers stand.
"""
import json
import logging
import re
from datetime import date

import requests
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models, modules
from odoo.exceptions import UserError

from . import forecast_engine as fe
from .reorder_levels import METHOD_LABELS, changed_level

_logger = logging.getLogger(__name__)

PROVIDERS = [('claude', "Claude (Anthropic)"), ('openai', "ChatGPT (OpenAI)"), ('gemini', "Gemini (Google)")]
TIMEOUT = 120
CLAUDE_VERSION = '2026-10-21'
# models that accept Anthropic's server-side fallback when a request is declined (refusal)
CLAUDE_FALLBACK_MODELS = ('claude-fable-5-2', 'claude-fable-5-1', 'claude-opus-5-5', 'claude-opus-5', 'claude-sonnet-5-5')
SYSTEM_RULES = (
    "You help a stock buyer. Use only the numbers given to you; never invent figures. "
    "Write in plain business words for a buyer: no field names, no code, no formulas. "
)


class AiProviderError(Exception):
    """A provider answered with an error, or could not be reached."""


class ResCompanyAi(models.Model):
    _inherit = 'res.company'

    tk_ai_enabled = fields.Boolean("Use AI", help="Off by default. The app works the same without it.")
    tk_ai_provider = fields.Selection(PROVIDERS, "AI Provider", default='claude')
    tk_ai_key = fields.Char("AI Key", groups='base.group_system', copy=False,
                            help="Your own key from the provider. Only administrators can see or change it.")
    tk_ai_model = fields.Char("AI Model", help="Pick it from the provider's own list (Choose the model).")
    tk_ai_month_tokens = fields.Integer(
        "Monthly AI Limit (Tokens)", default=2000000,
        help="When this month's calls reach it, the AI pauses until next month. The engine keeps working.")
    tk_ai_nightly_products = fields.Integer(
        "Second Opinion, Products a Night", default=50,
        help="Only products that need it are sent: class A, new products, products with planned demand, and "
             "guesses that were far off.")

    # ------------------------------------------------------------------ calling a provider

    def _tk_ai_ready(self):
        self.ensure_one()
        key = self.sudo().tk_ai_key
        if not self.tk_ai_enabled:
            raise UserError(_("The AI is switched off (Settings → Advance Reordering → AI)."))
        if not key or not self.tk_ai_model:
            raise UserError(_("Add the AI key and choose the model first (Settings → Advance Reordering → AI)."))
        used = self.env['tk.reorder.ai.log'].sudo()._tk_month_tokens(self)
        if self.tk_ai_month_tokens and used >= self.tk_ai_month_tokens:
            raise UserError(_("This month's AI limit is reached (%(used)s of %(limit)s tokens). The AI is paused "
                              "until next month; the app's own numbers keep working.",
                              used=used, limit=self.tk_ai_month_tokens))
        return key

    def _tk_ai_clean(self, text, key):
        """Never let the key reach a message or a log."""
        text = str(text or '')
        return text.replace(key, '***') if key else text

    def _tk_ai_call(self, kind, system, prompt, max_tokens=8000):
        """Send one request; returns the answer text. Logs the tokens (or the error, without the key)."""
        self.ensure_one()
        key = self._tk_ai_ready()
        provider, model = self.tk_ai_provider, self.tk_ai_model
        log = self.env['tk.reorder.ai.log'].sudo()
        try:
            if provider == 'claude':
                body = {'model': model, 'max_tokens': max_tokens, 'system': SYSTEM_RULES + system,
                        'messages': [{'role': 'user', 'content': prompt}]}
                headers = {'x-api-key': key, 'anthropic-version': CLAUDE_VERSION, 'content-type': 'application/json'}
                if model in CLAUDE_FALLBACK_MODELS:
                    # a declined request is re-run on another model inside the same call (Anthropic's default routing)
                    headers['anthropic-beta'] = 'server-side-fallback-2026-07-01'
                    body['fallbacks'] = 'default'
                data = self._tk_ai_post('https://api.anthropic.com/v1/messages', headers, body)
                if data.get('stop_reason') == 'refusal':
                    raise AiProviderError(_("The AI declined this request."))
                text = "".join(b.get('text', '') for b in data.get('content', []) if b.get('type') == 'text')
                usage = data.get('usage') or {}
                tokens_in, tokens_out = usage.get('input_tokens', 0), usage.get('output_tokens', 0)
            elif provider == 'openai':
                data = self._tk_ai_post('https://api.openai.com/v1/chat/completions',
                                        {'Authorization': f'Bearer {key}', 'content-type': 'application/json'},
                                        {'model': model, 'max_completion_tokens': max_tokens,
                                         'messages': [{'role': 'system', 'content': SYSTEM_RULES + system},
                                                      {'role': 'user', 'content': prompt}]})
                text = ((data.get('choices') or [{}])[0].get('message') or {}).get('content') or ''
                usage = data.get('usage') or {}
                tokens_in, tokens_out = usage.get('prompt_tokens', 0), usage.get('completion_tokens', 0)
            else:
                data = self._tk_ai_post(
                    f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                    {'x-goog-api-key': key, 'content-type': 'application/json'},
                    {'systemInstruction': {'parts': [{'text': SYSTEM_RULES + system}]},
                     'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
                     'generationConfig': {'maxOutputTokens': max_tokens}})
                parts = (((data.get('candidates') or [{}])[0].get('content') or {}).get('parts')) or []
                text = "".join(p.get('text', '') for p in parts)
                usage = data.get('usageMetadata') or {}
                tokens_in, tokens_out = usage.get('promptTokenCount', 0), usage.get('candidatesTokenCount', 0)
        except (AiProviderError, requests.RequestException, ValueError) as error:
            message = self._tk_ai_clean(error, key)
            self._tk_ai_log_failure({'company_id': self.id, 'kind': kind, 'provider': provider, 'model': model,
                                     'ok': False, 'error': message[:500]})
            _logger.warning("Advance Reordering AI call failed (%s, %s): %s", provider, kind, message[:200])
            raise UserError(_("The AI could not answer: %s. The app's own numbers stand.", message[:300])) from None
        log.create({'company_id': self.id, 'kind': kind, 'provider': provider, 'model': model, 'ok': True,
                    'tokens_in': tokens_in or 0, 'tokens_out': tokens_out or 0})
        return text

    def _tk_ai_log_failure(self, vals):
        """The failure line must outlive the error that undoes this request, so it gets its own connection."""
        if modules.module.current_test:     # a second connection would escape the test's rollback
            self.env['tk.reorder.ai.log'].sudo().create(vals)
            return
        with self.env.registry.cursor() as cr:
            self.env(cr=cr)['tk.reorder.ai.log'].sudo().create(vals)

    def _tk_ai_post(self, url, headers, body):
        response = requests.post(url, headers=headers, json=body, timeout=TIMEOUT)
        try:
            data = response.json()
        except ValueError:
            data = {}
        if response.status_code != 200:
            error = data.get('error') if isinstance(data, dict) else None
            raise AiProviderError((error or {}).get('message') if isinstance(error, dict) else
                                  error or self.env._("answer %s from the provider", response.status_code))
        return data

    def _tk_ai_models(self, provider=None, key=None):
        """The models the key can use, from the provider's own list (newest names first)."""
        self.ensure_one()
        provider, key = provider or self.tk_ai_provider, key or self.sudo().tk_ai_key
        if not key:
            raise UserError(_("Add the AI key first."))
        try:
            if provider == 'claude':
                response = requests.get('https://api.anthropic.com/v1/models', params={'limit': 100}, timeout=30,
                                        headers={'x-api-key': key, 'anthropic-version': CLAUDE_VERSION})
                names = [m['id'] for m in response.json().get('data', [])]
            elif provider == 'openai':
                response = requests.get('https://api.openai.com/v1/models', timeout=30,
                                        headers={'Authorization': f'Bearer {key}'})
                names = sorted((m['id'] for m in response.json().get('data', [])
                                if m['id'].startswith(('gpt', 'o', 'chatgpt'))), reverse=True)
            else:
                response = requests.get('https://generativelanguage.googleapis.com/v1beta/models', timeout=30,
                                        headers={'x-goog-api-key': key})
                names = [m['name'].split('/', 1)[-1] for m in response.json().get('models', [])
                         if 'generateContent' in m.get('supportedGenerationMethods', [])]
            if response.status_code != 200:
                raise AiProviderError(_("answer %s from the provider", response.status_code))
        except (AiProviderError, requests.RequestException, ValueError, KeyError) as error:
            raise UserError(_("Could not read the model list: %s", self._tk_ai_clean(error, key)[:300])) from None
        return names


def parse_json(text):
    """The first JSON object or list in an answer (models sometimes wrap it in a code fence or words)."""
    text = re.sub(r"```(?:json)?", "", text or "").strip()
    starts = [i for i in (text.find('['), text.find('{')) if i >= 0]
    if not starts:
        raise UserError(_("The AI answer had no data in it."))
    start = min(starts)
    closing = ']' if text[start] == '[' else '}'
    end = text.rfind(closing)
    try:
        return json.loads(text[start:end + 1])
    except ValueError:
        raise UserError(_("The AI answer could not be read.")) from None


class TkReorderAiLog(models.Model):
    _name = 'tk.reorder.ai.log'
    _description = "AI call"
    _order = 'create_date desc, id desc'

    company_id = fields.Many2one('res.company', required=True, index=True)
    kind = fields.Selection([('opinion', "Second opinion"), ('ask', "Question"), ('events', "Planned demand from text"),
                             ('test', "Connection test")], "For", required=True)
    provider = fields.Selection(PROVIDERS, "Provider")
    model = fields.Char("Model")
    ok = fields.Boolean("Answered")
    tokens_in = fields.Integer("Tokens Sent")
    tokens_out = fields.Integer("Tokens Received")
    error = fields.Char("Problem")
    user_id = fields.Many2one('res.users', "By", default=lambda self: self.env.uid)

    @api.model
    def _tk_month_tokens(self, company):
        start = fields.Date.context_today(self).replace(day=1)
        logs = self.search([('company_id', '=', company.id), ('create_date', '>=', fields.Datetime.to_datetime(start))])
        return sum(logs.mapped('tokens_in')) + sum(logs.mapped('tokens_out'))


class TkReorderChangeAi(models.Model):
    _inherit = 'tk.reorder.change'

    source = fields.Selection([('engine', "The app"), ('ai', "AI second opinion")], "From", default='engine',
                              required=True, readonly=True, index=True)


class TkReorderSnapshotAi(models.Model):
    _inherit = 'tk.reorder.snapshot'

    ai_guess_qty = fields.Float("AI Guessed", digits='Product Unit')
    ai_accuracy = fields.Float("AI Closeness (%)", aggregator='avg', digits=(16, 0))
    has_ai = fields.Boolean("AI Guessed Too", compute='_compute_has_ai', store=True)

    @api.depends('ai_guess_qty')
    def _compute_has_ai(self):
        for snap in self:
            snap.has_ai = bool(snap.ai_guess_qty)

    def write(self, vals):
        result = super().write(vals)
        if vals.get('done'):     # score the AI's guess the same way, when the month is over
            for snap in self.filtered('ai_guess_qty'):
                actual = snap.real_qty
                miss = abs(actual - snap.ai_guess_qty) / actual if actual else 1.0
                super(TkReorderSnapshotAi, snap).write({'ai_accuracy': max(0.0, 1 - miss) * 100})
        return result


class TkReorderProfileAi(models.Model):
    _inherit = 'tk.reorder.profile'

    ai_enabled = fields.Boolean(related='company_id.tk_ai_enabled')

    # ------------------------------------------------------------------ second opinion

    def _tk_ai_candidates(self, company):
        """Who needs a second opinion: class A, new or borrowing a guess, planned demand coming, or far-off guesses."""
        today = fields.Date.context_today(self)
        profiles = self.search([('company_id', '=', company.id), ('method', '!=', False), ('last_buy', '=', False)])
        planned = set(self.env['tk.reorder.event'].search([('company_id', '=', company.id),
                                                           ('date_to', '>=', today)]).product_id.ids)
        chosen = profiles.filtered(lambda p: p.abc_class == 'A' or p.method in ('new', 'like') or p.accuracy < 70
                                   or p.product_id.id in planned)
        return chosen.sorted(lambda p: (p.abc_class or 'C', -p.year_value))[:company.tk_ai_nightly_products]

    def _tk_ai_payload(self):
        """What is sent for one product: its own numbers only (no customer, no price, no cost)."""
        self.ensure_one()
        today = fields.Date.context_today(self)
        months = self.month_ids.sorted('month').filtered(lambda m: m.month < today.replace(day=1))[-24:]
        events = [{'what': e.name, 'from': str(e.date_from), 'to': str(e.date_to),
                   'sells_more_pct': e.uplift_pct, 'extra_units': e.extra_qty} for e in self.event_ids]
        return {
            'id': self.id, 'product': self.product_id.display_name, 'warehouse': self.warehouse_id.name,
            'unit': self.uom_id.name,
            'past_months': [{'month': m.month.strftime('%Y-%m'), 'real_demand': round(m.clean_qty, 1),
                             'empty_shelf_days': m.stockout_days} for m in months],
            'our_next_6_months': [{'month': m[:7], 'guess': round(q, 1)} for m, q in (self.forecast or [])],
            'our_way': dict(METHOD_LABELS).get(self.method, ''), 'our_closeness_pct': round(self.accuracy),
            'planned_demand': events, 'delivery_days': self.lead_days,
        }

    def _tk_ai_second_opinion(self, company=None, auto=True):
        """Ask the AI to check the guesses of these products. Its own levels wait in Review Changes."""
        company = company or self.env.company
        profiles = self or self._tk_ai_candidates(company)
        if not profiles:
            return 0
        prompt = (
            "Here are products with 24 months of real demand and our guess for the next 6 months. "
            "For each product where you would guess the next 6 months clearly differently (more than 15 % apart over "
            "the 6 months), answer with your own 6 monthly numbers and one short plain sentence why. "
            "Skip the others. Answer only with JSON: a list of objects with keys id, next_6_months (6 numbers) "
            "and why.\n\n" + json.dumps([p._tk_ai_payload() for p in profiles], ensure_ascii=False))
        answer = parse_json(company._tk_ai_call('opinion', "You check monthly demand guesses.", prompt))
        made, today = 0, fields.Date.context_today(self)
        for item in answer if isinstance(answer, list) else []:
            profile = profiles.filtered(lambda p: p.id == item.get('id'))
            numbers = item.get('next_6_months') or []
            if not profile or len(numbers) < 1 or not all(isinstance(n, (int, float)) and n >= 0 for n in numbers):
                continue
            made += profile._tk_ai_record(numbers[:6], str(item.get('why') or '')[:300], today, auto)
        if isinstance(answer, list):
            # it was asked to skip what it would guess within 15 %: there its guess is the app's (fair scorecard)
            answered = {item.get('id') for item in answer if isinstance(item, dict)}
            ahead = today.replace(day=1) + relativedelta(months=1)
            for snap in profiles.filtered(lambda p: p.id not in answered).snapshot_ids.filtered(
                    lambda s: s.month == ahead and not s.done and not s.ai_guess_qty):
                snap.sudo().ai_guess_qty = snap.guess_qty
        return made

    def _tk_ai_record(self, numbers, why, today, auto=True):
        """Turn the AI's months into order levels the same way the app does; keep its next-month guess."""
        self.ensure_one()
        start = fields.Date.to_date(self.forecast[0][0]) if self.forecast else today.replace(day=1)
        months = [(start + relativedelta(months=i), float(q)) for i, q in enumerate(numbers)]
        rate = self._tk_event_rate(fe.per_day(months, today), today)
        company = self.company_id
        low, high, _buffer = fe.levels(rate, self.lead_days, company.tk_reorder_cover_days, self.daily_noise,
                                       self.service_level, self.lead_std)
        ahead = [(m, q) for m, q in months if m > today.replace(day=1)][:1]
        for month, qty in ahead:
            snap = self.snapshot_ids.filtered(lambda s: s.month == month)
            if snap and not snap.done and not snap.ai_guess_qty:    # kept once, like the app's own guess
                snap.sudo().ai_guess_qty = qty
        if not changed_level(low, self.suggested_min) and not changed_level(high, self.suggested_max):
            return 0
        rule = self.orderpoint_id
        self._tk_ai_waiting({'auto': auto, 'note': _("AI: %s", why) if why else _("AI"),
                             'old_min': rule.product_min_qty if rule else 0.0,
                             'old_max': rule.product_max_qty if rule else 0.0, 'new_min': low, 'new_max': high})
        return 1

    def _tk_ai_waiting(self, vals):
        """One waiting AI change per product: a newer AI suggestion replaces the one still waiting."""
        self.ensure_one()
        # sudo: AI suggestions only wait; a manager decides
        waiting = self.change_ids.sudo().filtered(lambda c: c.state == 'waiting' and c.source == 'ai')[:1]
        if waiting:
            waiting.write(vals)
            return waiting
        return self.env['tk.reorder.change'].sudo().create({'profile_id': self.id, 'source': 'ai', **vals})

    def action_ai_second_opinion(self):
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can ask the AI."))
        made = self._tk_ai_second_opinion(self.company_id[:1] or self.env.company, auto=False)
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'type': 'success' if made else 'info', 'sticky': False,
            'message': _("The AI suggested other levels: they wait in Review Changes.") if made
            else _("The AI agrees with the app's guess.")}}

    @api.model
    def _cron_ai_second_opinion(self):
        for company in self.env['res.company'].search([('tk_ai_enabled', '=', True)]):
            try:
                self.with_company(company)._tk_ai_second_opinion(company)
            except UserError as error:      # the engine's numbers stand; the log says why
                _logger.info("Advance Reordering AI second opinion skipped for %s: %s", company.name, error)

    # ------------------------------------------------------------------ answers from the app's numbers

    @api.model
    def _tk_ai_context(self):
        """The app's own numbers the AI answers from (what Today and the Purchase Planner show)."""
        company = self.env.company
        planner = self.get_planner()
        lines = self.search([('company_id', '=', company.id), '|', '|', ('need_order', '=', True),
                             ('runs_out_first', '=', True), ('too_much', '=', True)], limit=120)
        return {
            'today': str(fields.Date.context_today(self)), 'currency': company.currency_id.name,
            'weekly_budget': planner['budget'], 'budget_used_by_plan': planner['used'],
            'vendors': [{k: v for k, v in vendor.items() if k in ('name', 'total_text', 'minimum_text', 'reached',
                                                                   'promised', 'real', 'on_time', 'order_days')}
                        for vendor in planner['vendors']],
            'lines': [{'product': p.product_id.display_name, 'warehouse': p.warehouse_id.name,
                       'order_now': p.suggested_qty if p.need_order else 0, 'value': round(p.suggested_value, 2),
                       'vendor': p.vendor_id.name or '', 'stock_lasts_days': p.days_left,
                       'delivery_days': p.lead_days, 'runs_out_before_delivery': p.runs_out_first,
                       'too_much_stock': p.too_much, 'class': p.abc_class, 'why': p.why or ''} for p in lines],
        }


class TkReorderAiAsk(models.TransientModel):
    _name = 'tk.reorder.ai.ask'
    _description = "Ask the AI"

    question = fields.Text("Your Question", required=True)
    answer = fields.Text("Answer", readonly=True)

    def action_ask(self):
        self.ensure_one()
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can ask the AI."))
        context = self.env['tk.reorder.profile']._tk_ai_context()
        self.answer = self.env.company._tk_ai_call(
            'ask', "Answer the buyer's question from this data only. If the data does not say, say so. Short "
                   "answer, then a short list if useful. Money in the given currency.",
            "Data:\n" + json.dumps(context, ensure_ascii=False) + "\n\nQuestion: " + self.question, max_tokens=4000)
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': self.id, 'view_mode': 'form',
                'target': 'new'}


class TkReorderAiEvents(models.TransientModel):
    _name = 'tk.reorder.ai.events'
    _description = "Planned demand from text"

    text = fields.Text("Paste the Text", required=True,
                       help="An e-mail from a customer, a sales plan, notes from a meeting…")
    line_ids = fields.One2many('tk.reorder.ai.events.line', 'wizard_id', "Planned Demand Found")

    def action_read(self):
        self.ensure_one()
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can plan demand."))
        company = self.env.company
        products = self.env['tk.reorder.profile'].search([('company_id', '=', company.id)]).product_id
        warehouses = self.env['stock.warehouse'].search([('company_id', '=', company.id)])
        prompt = (
            f"Today is {fields.Date.context_today(self)}. Read the text and list every future demand it announces "
            "for these products: promotions (sells more by a percent) or orders and contracts (extra units). "
            "Use only product and warehouse names from the lists. Answer only with JSON: a list of objects with keys "
            "what, kind (promotion, order, season or other), product, warehouse (or empty), date_from, date_to "
            "(YYYY-MM-DD), sells_more_pct, extra_units.\n\nProducts: " +
            json.dumps(products.mapped('display_name'), ensure_ascii=False) +
            "\nWarehouses: " + json.dumps(warehouses.mapped('name'), ensure_ascii=False) + "\n\nText:\n" + self.text)
        found = parse_json(company._tk_ai_call('events', "You read business texts and find planned demand.", prompt))
        by_name = {p.display_name.lower(): p for p in products} | {p.name.lower(): p for p in products}
        by_wh = {w.name.lower(): w for w in warehouses}
        lines = [(5, 0, 0)]
        for item in found if isinstance(found, list) else []:
            product = by_name.get(str(item.get('product') or '').lower())
            try:
                start, end = date.fromisoformat(item['date_from']), date.fromisoformat(item['date_to'])
            except (KeyError, TypeError, ValueError):
                continue
            if not product:
                continue
            kind = item.get('kind') if item.get('kind') in ('promotion', 'order', 'season', 'other') else 'other'
            lines.append((0, 0, {'name': str(item.get('what') or _("Planned demand"))[:120], 'kind': kind,
                                 'product_id': product.id, 'date_from': start, 'date_to': max(start, end),
                                 'warehouse_id': by_wh.get(str(item.get('warehouse') or '').lower(), warehouses.browse()).id,
                                 'uplift_pct': float(item.get('sells_more_pct') or 0),
                                 'extra_qty': float(item.get('extra_units') or 0)}))
        self.line_ids = lines
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': self.id, 'view_mode': 'form',
                'target': 'new'}

    def action_create(self):
        self.ensure_one()
        keep = self.line_ids.filtered(lambda l: l.keep and (l.uplift_pct or l.extra_qty))
        if not keep:
            raise UserError(_("Nothing to add: tick at least one line with a percent or extra units."))
        events = self.env['tk.reorder.event'].create([{
            'name': l.name, 'kind': l.kind, 'product_id': l.product_id.id, 'warehouse_id': l.warehouse_id.id,
            'date_from': l.date_from, 'date_to': l.date_to, 'uplift_pct': l.uplift_pct, 'extra_qty': l.extra_qty,
            'note': _("Read by the AI from pasted text.")} for l in keep])
        self.env['tk.reorder.profile']._recompute(self.env.company, products=events.product_id)
        return {'type': 'ir.actions.act_window', 'res_model': 'tk.reorder.event', 'view_mode': 'list,form',
                'domain': [('id', 'in', events.ids)], 'name': _("Planned Demand")}


class TkReorderAiEventsLine(models.TransientModel):
    _name = 'tk.reorder.ai.events.line'
    _description = "Planned demand found by the AI"

    wizard_id = fields.Many2one('tk.reorder.ai.events', required=True, ondelete='cascade')
    keep = fields.Boolean("Add", default=True)
    name = fields.Char("What", required=True)
    kind = fields.Selection([('promotion', "Promotion"), ('order', "Big order or contract"),
                             ('season', "Season start"), ('other', "Other")], "Kind", default='other')
    product_id = fields.Many2one('product.product', "Product", required=True)
    warehouse_id = fields.Many2one('stock.warehouse', "Warehouse")
    date_from = fields.Date("From", required=True)
    date_to = fields.Date("To", required=True)
    uplift_pct = fields.Float("Sells More By (%)", digits=(16, 0))
    extra_qty = fields.Float("Extra Units", digits='Product Unit')


class TkReorderAiSetup(models.TransientModel):
    """Settings → AI → Choose the model: the provider's own list, and a preview of what is sent."""
    _name = 'tk.reorder.ai.setup'
    _description = "Choose the AI model"

    model_name = fields.Selection(selection='_selection_model_name', string="Model")
    preview = fields.Text("What Is Sent (One Product)", compute='_compute_preview')

    @api.model
    def _selection_model_name(self):
        company = self.env.company
        if not self.env.is_admin() or not company.sudo().tk_ai_key:
            return []
        try:
            return [(name, name) for name in company._tk_ai_models()]
        except UserError:
            return []

    def _compute_preview(self):
        profile = self.env['tk.reorder.profile'].search([('company_id', '=', self.env.company.id),
                                                         ('method', '!=', False)], order='year_value desc', limit=1)
        for setup in self:
            setup.preview = json.dumps(profile._tk_ai_payload(), indent=2, ensure_ascii=False) if profile else ""

    def action_save(self):
        self.ensure_one()
        if not self.env.is_admin():
            raise UserError(_("Only an administrator can choose the AI model."))
        if not self.model_name:
            raise UserError(_("Pick a model from the list."))
        self.env.company.tk_ai_model = self.model_name
        return {'type': 'ir.actions.act_window_close'}


class ResConfigSettingsAi(models.TransientModel):
    _inherit = 'res.config.settings'

    tk_ai_enabled = fields.Boolean(related='company_id.tk_ai_enabled', readonly=False)
    tk_ai_provider = fields.Selection(related='company_id.tk_ai_provider', readonly=False)
    tk_ai_key = fields.Char(related='company_id.tk_ai_key', readonly=False, groups='base.group_system')
    tk_ai_model = fields.Char(related='company_id.tk_ai_model', readonly=False)
    tk_ai_month_tokens = fields.Integer(related='company_id.tk_ai_month_tokens', readonly=False)
    tk_ai_nightly_products = fields.Integer(related='company_id.tk_ai_nightly_products', readonly=False)
    tk_ai_used_tokens = fields.Integer("Used This Month", compute='_compute_tk_ai_used_tokens')
    tk_ai_mcp_available = fields.Boolean(compute='_compute_tk_ai_used_tokens')

    def _compute_tk_ai_used_tokens(self):
        mcp = 'use_in_mcp' in self.env['ir.actions.server']._fields
        for settings in self:
            settings.tk_ai_used_tokens = self.env['tk.reorder.ai.log'].sudo()._tk_month_tokens(settings.company_id)
            settings.tk_ai_mcp_available = mcp

    def action_tk_ai_choose_model(self):
        self.execute()      # keep the key and provider just typed
        if not self.env.company.sudo().tk_ai_key:
            raise UserError(_("Type the API key first, then choose the model."))
        self.env.company._tk_ai_models()    # a wrong key or no credit: the provider's reason is shown here
        return {'type': 'ir.actions.act_window', 'res_model': 'tk.reorder.ai.setup', 'view_mode': 'form',
                'target': 'new', 'name': _("Choose the AI model")}

    def action_tk_ai_mcp_tools(self):
        self.execute()
        count = self.env['tk.reorder.profile']._tk_mcp_sync()
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'type': 'success', 'message': _("%s tools are offered to AI assistants (MCP).", count)}}
