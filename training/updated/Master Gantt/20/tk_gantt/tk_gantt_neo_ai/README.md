# Gantt Master – AI Planner | TechKhedut

AI reports on Gantt Master projects (Odoo 20, Community and Enterprise) that never invent a
number: every figure comes from Gantt Master's scheduler, the model only writes.

Requires **Gantt Master** (`tk_gantt_neo`) only: the AI provider, the prices, the budgets and the
usage log come with this module. When the project has a cost baseline, the reports include SPI,
CPI and the estimate at completion.

## Set up the AI provider

*Settings → TechKhedut AI*:

1. **Providers.** A *Claude* provider is created at install: paste your Anthropic API key and
   press **Test Connection** (a tiny call, a fraction of a cent). Other providers: OpenAI,
   Google (Gemini), or any OpenAI-compatible endpoint (OpenRouter, Ollama, vLLM, LiteLLM: set
   the *Base URL*).
   * *Server Environment*: the key comes from a variable on the Odoo server
     (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`).
   * Claude needs the Python package `anthropic` on the server (`pip install anthropic`);
     OpenAI and Gemini need nothing more.
2. **Models and prices.** Each provider lists its current models with their list prices per
   million tokens (input and output). They drive the cost estimates and the budgets: keep them
   in line with your contract. The provider's *Default Model* is the one apps use unless a
   prompt names another. Claude's default is Claude Opus 5.5.
3. **Budgets.** A monthly cap per company (25 USD at install), and per person if needed. A
   request that could take a budget over its cap is **refused before it is sent**, with the
   figures in the message; the estimate counts the request at its maximum (every output token
   used). The warning threshold (80 % by default) shows in the apps before a request.
4. **Prompts.** Apps ship their prompt templates as records: edit the wording, the model, the
   effort (how hard the model thinks) and the maximum output. An upgrade keeps your edits.
5. **Usage.** Every call: who, which feature, about which record, which model answered, input
   and output tokens, cost, duration, outcome (answered, declined, error, over budget). Users
   see their own calls, administrators all of them; list, pivot and graph.

API keys are safe and costs stay counted:

* API keys are readable by administrators only and never sent to the browser (the form shows
  the last four characters).
* Usage is logged in a transaction of its own: a call's cost stays logged and counted even
  when the work that asked for it fails and is rolled back.

## Ask

In the Gantt, button **AI** (planners), or **Ask the AI** on the project form:

* **Status Report**: where the project stands against its plan and deadline, what drives the
  finish, what needs attention.
* **Risk Analysis**: the chance of meeting the deadline (else the baseline finish), the P50 /
  P80 / P95 finish dates, the tasks that drive the risk.
* **Delay Narrative**: from the baseline to today, the recorded changes that moved dates, by
  how many working days and by whom: a draft for a claim.
* **Question**: your own, e.g. *"Can we still make the deadline if the façade starts a week
  late?"*

Before anything is sent, the dialog shows the model, the estimated cost (typical and at most)
and where this month's budget stands.

## The report

Figures (planned finish, slip against the baseline, work done and planned, the chance of the
deadline, the finish with 80 % confidence), then *Answer*, *Alerts*, *Analytics*, *Forecast*,
*Recommendations*, and *What drives the finish*. Tasks and people are links. Below: questions
about the report, answered with the same facts. Export: **PDF**, **Excel**, **Markdown**.

## Why the numbers hold

* **Computed, not generated.** The KPIs, float, critical path, baseline variance, over-allocated
  people, earned value and the risk are computed by Gantt Master and frozen in the report. The
  model gets them as facts and is told to use nothing else.
* **Grounded references.** Every task and person in the facts has a reference (`[T12]`,
  `[R4]`). The model must cite them; a reference that is not in the facts is removed before
  anything is shown.
* **Schedule risk on the real plan.** Hundreds of runs of the project's own network (links,
  calendars, constraints, progress) with the remaining work of every open task varying (a
  triangular spread from 5 % faster to 25 % slower, wider when the project runs behind its plan
  or SPI). The share of runs that make the target is the chance of the deadline; how often each
  task ends up critical shows what drives it — float-aware, which a velocity trend is not.
* **What-if by the scheduler.** For "what if" questions the model calls the
  `gantt_neo_simulate` tool: Gantt Master recomputes the schedule with the change (a task's
  duration, more people on a task or a summary task, a later start, a link removed), nothing
  saved, and returns the finish before and after and the new critical path.
* **No provider? No problem.** Without an AI provider ready, the same report is written from
  the figures by templates, at no cost (the demo database has two such reports).

## Access

| Group | Can |
|---|---|
| Gantt Master Viewer | Read the reports of the projects they can see |
| Gantt Master Planner | Ask (a report has a cost), ask follow-up questions, write a report again |
| Gantt Master Administrator | Delete reports |

## Extending

* `tk.gantt.ai.analytics._tk_facts(project)`: the facts as JSON; `_tk_simulate(project,
  changes)`: a what-if; `_tk_delay_facts(project)`: the dated changes since the baseline.
* `models/analytics/risk.py`: the Monte Carlo, plain Python on the engine.
* Prompts: *Settings → TechKhedut AI → Prompts* (`tk_gantt_neo_ai.report`,
  `tk_gantt_neo_ai.chat`).
* The AI client, for a feature of your own:

```python
result = self.env['tk.ai.client']._tk_complete(
    feature='my_app.summary',              # shown in the usage log
    prompt_code='my_app.summary',          # a tk.ai.prompt record; {placeholders} filled from values
    values={'facts': json.dumps(facts)},
    messages=[{'role': 'user', 'content': question}],
    tools=[{'name': 'lookup', 'description': '...', 'parameters': {...}}],   # strict JSON schemas
    tool_handler=lambda name, arguments: {...},                              # raise UserError to report a problem
    json_schema={...},                     # structured answer -> result['json']
    record=record,                         # what the call was about
)
# result: text, json, model, provider, input_tokens, output_tokens, cost, rounds, tools, estimate
```

* `_tk_preview(...)`: the estimate (typical and maximum) and the budget status, before a call.
* `tk.ai.thread.mixin`: a conversation kept on a record (`_tk_ai_history()`, `_tk_ai_append()`,
  `tk_ai_conversation` for display).
* Provider adapters are plain Python (`models/providers/`): Claude through Anthropic's official
  SDK (prompt caching on the system prompt, structured outputs, strict tools, server-side
  refusal fallbacks on the current models), OpenAI's Chat Completions and Gemini's
  generateContent over HTTPS.

## Tests

```bash
./odoo-bin -d DB --addons-path=addons,PATH -i tk_gantt_neo_ai --test-tags /tk_gantt_neo_ai --stop-after-init
```

The facts, the Monte Carlo and every what-if are checked against a plan worked out by hand;
the model's part runs against a scripted conversation (no API key needed). No test calls a real
provider: the adapters run against faked transports (Claude down to the SDK's HTTP layer).

TechKhedut Inc. — <https://www.techkhedut.com>. License: OPL-1.
