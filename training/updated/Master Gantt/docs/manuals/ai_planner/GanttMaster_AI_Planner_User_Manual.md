---
title: User Manual
product: Gantt Master – AI Planner
product_full: Gantt Master – AI Planner | TechKhedut (tk_gantt_neo_ai)
subtitle: Status reports, schedule risk and what-if answers grounded in your Gantt Master plan
version: 19.0.1.1.1
platform: Odoo 19 Community and Enterprise, with Gantt Master 19.0.1.2.1
publisher: TechKhedut Inc.
website: www.techkhedut.com
support: www.techkhedut.com
date: 28 October 2026
doc_id: TK-GMAI-UM-19
copyright: © 2020–2026 TechKhedut Inc. All rights reserved.
legal: Odoo is a trademark of Odoo S.A. Claude is a trademark of Anthropic; OpenAI and Gemini are trademarks of their owners. TechKhedut is not affiliated with them.
icon: ../_build/icons/ai_planner.png
header: Gantt Master – AI Planner — User Manual
---

# Document Control

## Revision history

<!-- widths: 12,22,66 -->
| Version | Date | Description |
|---|---|---|
| 1.0 | 2 October 2026 | AI Planner content published as sections 14–15 of the combined Gantt Master User Guide (`docs/USER_GUIDE.md`). |
| 2.0 | 28 October 2026 | First separate AI Planner manual. Matches the code of `tk_gantt_neo_ai` 19.0.1.1.1 after the 2026-10-27 merge of TechKhedut AI Core into the AI Planner. Adds privacy, limits, the Viewer export limitation and a complete message reference. On 28 October 2026 the product was renamed from Gantt Neo to Gantt Master (technical names unchanged). |

## Audience

The manual is written for four kinds of reader. Read the chapters for your role; the reference part serves everyone.

<!-- widths: 28,42,30 -->
| Role | What you do with the AI Planner | Chapters to read |
|---|---|---|
| Settings administrator (IT, system owner) | Installs the add-on, connects the AI provider, sets prices, prompts and budgets, watches the usage log | 1, 2, 4–8, 16, 18, Appendices A–D |
| Gantt Master Planner or Administrator (project manager, scheduler) | Asks for reports, asks what-if and follow-up questions, rewrites and exports reports | 1–3, 8, 9–17, 18 |
| Gantt Master Viewer (stakeholder, client, executive) | Reads reports of the projects they can see and prints them as PDF | 1, 2, 13, 17 |
| Commercial and claims staff | Drafts delay narratives, exports evidence, tracks AI spend | 8, 12, 15–17 |

> **Note:** About the screenshots. The screenshots were taken on 28 October 2026 from an Odoo 19 Enterprise demo database with the Gantt Master demo data installed. The demo plan is built relative to the day it is installed, so the dates, percentages and names in your database differ from the ones shown.

## Notation

<!-- widths: 30,35,35 -->
| Thing | Written as | Example |
|---|---|---|
| Menu path | App ▸ Menu ▸ Submenu | Settings ▸ TechKhedut AI ▸ Providers |
| Button, field, tab, status, menu item | **bold**, the exact on-screen label | Click **Write the Report**. |
| Value you type or choose | *italic* | Type *What if Formwork L2 starts a week late?* |
| Technical name, file name, variable | `code` | `ANTHROPIC_API_KEY` |
| Keyboard key | **bold** | Press **Alt+Q**. |
| Placeholder inside a message | ‹angle quotes› | ‹provider› is busy (rate limit): try again in a minute. |

<!-- toc -->

<!-- part: I | Getting Started -->

# 1 Introduction

> **Note:** Gantt Master was called Gantt Neo up to October 2026. Only the name changed: the technical module names still start with `tk_gantt_neo`, and the Gantt is still at the address `/odoo/gantt-neo`.

## 1.1 What the AI Planner does

Gantt Master – AI Planner adds written reports to your Gantt Master projects. A planner opens a project, clicks **AI**, picks the kind of report and gets a page that says where the project stands, what drives its finish date, how likely the deadline is and what needs attention this week. The same dialog answers questions in plain language, such as *Can we still make the deadline if the façade starts a week late?*

The add-on is built on one principle: **every figure in a report is computed by Gantt Master, the AI model only writes**. Before any text is written, Gantt Master's scheduler computes the facts of the project: dates, progress, float, the critical path, baseline variance, over-allocated people, earned value when the project has a cost baseline, and a Monte Carlo schedule risk run on the real network of tasks. The model receives these facts and is told to use only them. It may round a number; it may not invent one. When it needs a figure that is not in the facts, such as the effect of adding two people to a task, it must ask Gantt Master's scheduler through a simulation tool rather than estimate.

## 1.2 What it never does

- It never changes your plan. What-if questions are computed on a copy of the plan and nothing is saved.
- It never invents a reference. Tasks and people are cited by reference; any reference the model makes up is removed before the report is stored.
- It never calls an AI provider on its own. There is no scheduled job: a report is written only when someone asks.
- It never spends more than the budget allows. A request that could go over a monthly cap is refused before it is sent.
- It never sends your API key to the browser. The key travels only from the Odoo server to the provider.

## 1.3 The four report kinds

<!-- widths: 22,78 -->
| Kind | The question it answers |
|---|---|
| **Status Report** | Where does the project stand against its plan and deadline, what drives the finish date, and what needs attention this week? |
| **Risk Analysis** | What is the chance of meeting the target date, which tasks drive that chance, and how can the risk be reduced? |
| **Delay Narrative** | From the baseline to today, which recorded events moved dates, by how many working days, who made them, and what is the resulting slip? A neutral draft for a claim. |
| **Question** | Your own question, answered first and fully; the other sections stay short and about what bears on it. |

Chapter 10 describes each kind in detail.

## 1.4 AI providers and the template fallback

The add-on works with four kinds of provider: **Anthropic (Claude)**, **OpenAI**, **Google (Gemini)** and any **OpenAI-Compatible Endpoint** such as OpenRouter, Ollama or vLLM. On Odoo Enterprise, the OpenAI and Gemini keys already entered in Odoo's own AI settings can be reused, so there is no second key to enter.

A provider is optional. When no provider is ready, the AI Planner still writes the report, from the same figures, using fixed sentence templates. Such a report costs nothing, sends nothing outside your server and is marked as not written by AI. The two demo reports that come with the demo data are written this way.

## 1.5 How it fits with Gantt Master

The AI Planner is an add-on to Gantt Master and depends on nothing else. It adds:

- the **AI** button to the Gantt Master toolbar and the **Ask the AI** button to the project form;
- the **AI Reports** menu in the Gantt Master app and an **AI Reports** smart button on each project;
- the **TechKhedut AI** menu in Settings, where administrators manage providers, prompts, budgets and the usage log.

It reads the Gantt Master schedule, baselines, Change Log, resources and earned value, but it does not document them. For the Gantt screen, baselines, the status date and roles, see the Gantt Master User Manual.

# 2 Roles and Access

## 2.1 The roles

The AI Planner defines no role of its own. It uses the three Gantt Master roles and Odoo's Settings administrator right.

<!-- widths: 28,72 -->
| Role | Meaning for the AI Planner |
|---|---|
| Gantt Master **Viewer** | Reads the AI reports of the projects they can see and prints them as PDF. Cannot ask for a report, because asking has a cost. |
| Gantt Master **Planner** | Everything a Viewer can do, plus asking for reports, asking follow-up questions, **Write Again**, and Excel and Markdown exports. |
| Gantt Master **Administrator** | Everything a Planner can do, plus deleting reports. |
| Settings administrator | Odoo's *Administration: Settings* right. Manages providers and API keys, models and prices, prompts, budgets and the full usage log. Needs a Gantt Master role as well to see reports. |

You assign the Gantt Master roles on the user form; see the Gantt Master User Manual.

## 2.2 Who sees which menu or button

<!-- widths: 40,12,12,12,12,12 -->
| Menu or button | Internal user without a Gantt role | Viewer | Planner | Gantt Administrator | Settings administrator |
|---|---|---|---|---|---|
| Gantt Master ▸ AI Reports | – | Yes | Yes | Yes | With a Gantt role |
| **AI Reports** smart button on the project form | – | Yes | Yes | Yes | With a Gantt role |
| **Ask the AI** button on the project form | – | – | Yes | Yes | With a Gantt role |
| **AI** button on the Gantt toolbar | – | – | Yes | Yes | With a Gantt role |
| Settings ▸ TechKhedut AI ▸ Providers, Prompts, Budgets, Usage | – | – | – | – | Yes |

## 2.3 Who can do what

<!-- widths: 40,12,12,12,12,12 -->
| Action | Internal user without a Gantt role | Viewer | Planner | Gantt Administrator | Settings administrator |
|---|---|---|---|---|---|
| Configure providers, API keys, models and prices | – | – | – | – | Yes |
| Edit prompts | – | – | – | – | Yes |
| Set budgets | – | – | – | – | Yes |
| See usage log entries | Own calls, no menu | Own calls, no menu | Own calls, no menu | Own calls, no menu | All calls, with the menu |
| Read reports of visible projects | – | Yes | Yes | Yes | With a Gantt role |
| Export a report as PDF | – | Yes | Yes | Yes | With a Gantt role |
| Export a report as Excel or Markdown | – | No (see warning) | Yes | Yes | With a Gantt role |
| Ask for a report (AI button, Ask the AI) | – | – | Yes | Yes | With a Gantt role |
| Ask a follow-up question, **Write Again** | – | – | Yes | Yes | With a Gantt role |
| Delete reports | – | – | – | Yes | With the Administrator role |

> **Warning:** A Viewer who clicks **Excel** or **Markdown** on a report gets Odoo's message "Sorry, you are not allowed to access this document." Both exports store a copy of the file on the report, and Odoo requires write access to the report for that, which Viewers do not have. The buttons are still shown to Viewers. Use **PDF** instead, or ask a Planner to export the file.

## 2.4 Private projects

A report is visible to a user only when its project is visible to that user. Concretely, a user sees the AI reports of a project when the project's **Visibility** is *All internal users* or *All internal users and invited portal users*, or when the user follows the project. For a project set to *Invited internal users* or *Invited internal and portal users*, only its followers see its reports.

> **Important:** There is no exception for Gantt Master Administrators. An Administrator who does not follow a private project cannot see its AI reports. Add yourself as a follower of the project when you need them.

In a multi-company database, reports also follow the company of their project, and providers, budgets and the usage log follow the companies you have selected.

# 3 Quick Start

This chapter writes your first report in five steps. It works on a fresh installation with no AI provider: the report is then written from the figures by templates, at no cost. With a provider, the steps are the same and the report is written by the model.

### Write your first report

**Purpose.** See what the AI Planner produces for one of your projects.

**Navigation.** Gantt Master ▸ Gantt

**Before you begin.** You are a Gantt Master Planner or Administrator. The project has at least one scheduled task.

1. Open the project in the Gantt. Choose it in the project list at the left of the toolbar if another project is shown.
2. Click **AI** on the right of the toolbar, just before **Export**.
3. Under **Report**, select **Status Report**.
4. Read the box under the choices. A blue box means no provider is ready and the report will be written by templates, at no cost. A grey box shows the model and the cost estimate.
5. Click **Write the Report**.

**Result.** The new report opens. It starts with figure tiles, then the sections **Answer**, **Alerts**, **Analytics**, **Forecast** and **Recommendations**, and the table **What drives the finish**. It is also listed in Gantt Master ▸ AI Reports.

![Figure 3-1: The Ask the AI dialog when no AI provider is ready](figures/FIG-03-01.png)
<!-- fig: shot=ai/ai_ask_templates | nav=Gantt Master ▸ Gantt ▸ AI | capture=The dialog only, Status Report selected, blue information box | data=Riverside Office Tower, no provider with a key -->

### Have the report written by an AI model

**Purpose.** Move from template reports to reports written by a model.

**Navigation.** Settings ▸ TechKhedut AI ▸ Providers

**Before you begin.** You are a Settings administrator and you have an API key from Anthropic, OpenAI or Google, or an OpenAI-compatible endpoint.

1. Open the provider **Claude** that the installation created, or create the provider you need.
2. Enter the key as described in section 5.3.
3. Click **Test Connection**.
4. Ask a Planner to write a report again from the Gantt.

**Result.** The **Ask the AI** dialog now shows the model and the cost estimate, and new reports show **Model** and **Cost (USD)** on the form.

> **Tip:** Existing template reports can be rewritten by the model: open the report and click **Write Again** (section 14.3).

<!-- part: II | Setup -->

# 4 Installation and Upgrade

## 4.1 Requirements

<!-- widths: 30,70 -->
| Requirement | Detail |
|---|---|
| Odoo | Odoo 19, Community or Enterprise |
| Gantt Master | `tk_gantt_neo` 19.0.1.2.1. The AI Planner depends on Gantt Master only. |
| Python package `anthropic` | Needed only for providers of kind **Anthropic (Claude)**. Install it in the Python environment that runs Odoo: `pip install anthropic`, then restart the Odoo server. OpenAI, Gemini and OpenAI-compatible providers use plain HTTPS and need nothing extra. |
| Internet access | The Odoo server must reach the provider's API, or your own endpoint. Without a provider, nothing leaves the server. |

### Install the AI Planner

**Purpose.** Add the AI Planner to a database that already runs Gantt Master.

**Navigation.** Apps

**Before you begin.** You are a Settings administrator. The module folder `tk_gantt_neo_ai` is in the Odoo add-ons path and the app list has been updated.

1. Open **Apps**.
2. Remove the **Apps** filter from the search box. The AI Planner is an add-on, not an application, so the default filter hides it.
3. Search for *Gantt Master – AI Planner*.
4. Click **Activate**.

**Result.** The installation creates the following, once:

- a provider **Claude** (kind **Anthropic (Claude)**) with its four models, the default being **Claude Opus 5.5**. Its **API Key From** is **Server Environment** when the variable `ANTHROPIC_API_KEY` is set on the server, otherwise **Key Stored Here** with no key, so the list shows **No key**;
- on Odoo Enterprise, when an OpenAI key or a Gemini key is set in Odoo's AI settings (or `ODOO_AI_CHATGPT_TOKEN` or `ODOO_AI_GEMINI_TOKEN` is set on the server), a provider **OpenAI (Odoo AI)** or **Gemini (Odoo AI)** that reuses that key;
- for every company, a company-wide budget of 25.00 USD per month, with **Warn At (%)** 80;
- the two prompts **Gantt Master: Project Report** and **Gantt Master: Follow-up Questions**.

The providers are created only when the database has no AI provider yet. The usage log starts empty and shows "No AI call yet".

> **Note:** On Enterprise with an OpenAI key, the provider **Claude** has no key, so the first provider that has one, **OpenAI (Odoo AI)** with **GPT-5**, is the one used. Change the order of the providers in the list to choose another.

## 4.2 Upgrade from TechKhedut AI Core

Before 27 October 2026, the AI setup lived in a separate module, TechKhedut AI Core (`tk_ai_core`). It is now part of the AI Planner. If your database has TechKhedut AI Core installed, upgrading the AI Planner to 19.0.1.1.0 or later merges it automatically:

- your providers and API keys, models and prices, prompts and your edits to them, budgets, the usage log and the follow-up conversations of your reports are all kept;
- the menu Settings ▸ TechKhedut AI stays where it was;
- TechKhedut AI Core is marked as uninstalled and disappears from Apps.

There is nothing to re-enter. Prompts are not overwritten by upgrades, so customised wording survives.

> **Note:** One trace of the old name remains: calls made by **Test Connection** are logged with the feature `tk_ai_core.test` in the usage log.

## 4.3 Languages

The screens of the add-on are translated into Arabic, French, German, Portuguese and Spanish. Reports are written in the language of the user who asks for them.

# 5 AI Providers and Models

## 5.1 How the AI Planner chooses a model

A provider is a connection to one AI service: its kind, where its key comes from, an optional Base URL, and a list of models with their prices. When a report is written, the AI Planner chooses the model in this order:

1. the model set on the prompt (field **Model**), if any;
2. otherwise, among the active providers of the current company and the providers shared by every company, in the order of the list, the first provider that has a key: its **Default Model**, or its first model.

A provider without a key, or without any model line, is skipped. When no provider qualifies, no provider is "ready" and reports are written by templates.

![Figure 5-1: The AI Providers list after installation, with the Claude provider and no key](figures/FIG-05-01.png)
<!-- fig: shot=ai/ai_providers | nav=Settings ▸ TechKhedut AI ▸ Providers | capture=Full list view | data=Fresh installation, provider Claude without a key -->

The list also shows archived providers; their form carries an **Archived** ribbon. Drag the handle at the left of a row to change the order.

## 5.2 The provider form

![Figure 5-2: The Claude provider form, Models and Prices tab](figures/FIG-05-02.png)
<!-- fig: shot=ai/ai_provider_form | nav=Settings ▸ TechKhedut AI ▸ Providers ▸ Claude | capture=Full form with the Models and Prices tab; API Key From highlighted | data=Provider Claude, Key Stored Here, no key -->

<!-- widths: 25,75 -->
| Field | Meaning |
|---|---|
| Name | The provider's name in lists and in the cost estimate, for example *Claude*. |
| **Provider** | **Anthropic (Claude)**, **OpenAI**, **Google (Gemini)** or **OpenAI-Compatible Endpoint**. |
| **API Key From** | Where the key comes from: **Key Stored Here**, **Odoo AI Settings** or **Server Environment** (section 5.3). |
| **API Key** | The key itself, shown as a password. Visible only with **Key Stored Here**. |
| **Key** | A read-only hint: the last four characters of the key, *Key set*, or *No key*. |
| **Default Model** | The model used when the prompt names none. |
| **Base URL** | Only for a proxy or an OpenAI-compatible endpoint. Empty: the provider's own API. |
| **Timeout (s)** | How long to wait for an answer, 120 seconds by default. |
| Company | Shown in multi-company databases. Empty: every company may use this provider. |

### Add a provider

**Purpose.** Connect an AI service, or a second one.

**Navigation.** Settings ▸ TechKhedut AI ▸ Providers

**Before you begin.** You are a Settings administrator and have a key or an endpoint.

1. Click **New**.
2. Type a name, for example *OpenAI*.
3. In **Provider**, choose the kind of service.
4. In **API Key From**, choose where the key comes from, and enter the key if you chose **Key Stored Here**.
5. For an OpenAI-compatible endpoint, type the endpoint in **Base URL** and add at least one model line on the **Models and Prices** tab (section 5.4).
6. Check **Default Model**.
7. Save.

**Result.** The provider is created with the known models of its kind and their prices. It is used when it is the first provider in the list that has a key.

## 5.3 Where the key comes from

<!-- widths: 22,78 -->
| API Key From | Where the AI Planner looks |
|---|---|
| **Key Stored Here** | The **API Key** field only. There is no fallback to the server environment. |
| **Odoo AI Settings** | For OpenAI and Gemini: the key entered in Odoo Enterprise's AI settings (Settings ▸ AI), then the server variables below. For Claude and OpenAI-compatible endpoints, Odoo has no key, so only the server variables are read. |
| **Server Environment** | A variable set on the Odoo server, read in this order: Anthropic `ANTHROPIC_API_KEY`; OpenAI `OPENAI_API_KEY`, then `ODOO_AI_CHATGPT_TOKEN`; Google `GEMINI_API_KEY`, then `GOOGLE_API_KEY`, then `ODOO_AI_GEMINI_TOKEN`; OpenAI-compatible `OPENAI_API_KEY`. |

An OpenAI-compatible provider that has a **Base URL** but no key works without one: the AI Planner sends the placeholder key `none`, which local servers such as Ollama or vLLM accept.

> **Tip:** **Server Environment** keeps the key out of the database, which suits hosting where keys are managed as secrets. The variable must be set for the Odoo server process; restart the server after you change it.

> **Note:** The key is never sent to the browser. Only Settings administrators can read the **API Key** field, and the form shows only its last four characters in **Key**.

### Test the connection

**Purpose.** Check that the key, the model and the network work before planners rely on them.

**Navigation.** Settings ▸ TechKhedut AI ▸ Providers ▸ ‹provider›

**Before you begin.** The provider has a key and a default model.

1. Open the provider.
2. Click **Test Connection**.

**Result.** The provider's default model receives the message "Reply with the single word OK." with at most 64 output tokens. On success, a green notification titled "‹model id› answered" shows "“OK” — ‹N› tokens, ‹cost› USD". A failure shows the provider's error (chapter 18).

![Figure 5-3: The notification after a successful Test Connection](figures/FIG-05-03.png)
<!-- fig: nav=Settings ▸ TechKhedut AI ▸ Providers ▸ Claude ▸ Test Connection | capture=The provider form with the green notification at the top right | data=Provider Claude with a valid API key -->

> **Note:** The test is a real call. It costs a few hundredths of a cent, counts against the budget and is logged in the usage log with the feature `tk_ai_core.test`.

## 5.4 Models and prices

Each provider lists its models on the **Models and Prices** tab. The prices are per million tokens and are used for the cost estimate, the cost of each call and the budgets. Keep them up to date with your provider's price list.

<!-- widths: 25,75 -->
| Column | Meaning |
|---|---|
| Name | The model's name, for example *Claude Opus 5.5*. |
| **Model ID** | The model's identifier in the provider's API. It must be exact. |
| **Input Price (USD)** | Per million input tokens. |
| **Output Price (USD)** | Per million output tokens, thinking included. |
| Context Window | The model's context size, for information. Hidden by default. |
| **Max Output Tokens** | The most the model may write in one answer. |
| **Tools** | On: the what-if tool is offered to the model. Off: the model cannot run simulations. |

The models created with a provider are:

<!-- widths: 18,22,18,10,10,11,11 -->
| Provider | Model ID | Name | Input $/M | Output $/M | Context | Max output |
|---|---|---|---|---|---|---|
| Anthropic | `claude-opus-5-5` (default) | Claude Opus 5.5 | 4.00 | 20.00 | 1,000,000 | 128,000 |
| Anthropic | `claude-sonnet-5-5` | Claude Sonnet 5.5 | 2.00 | 10.00 | 1,000,000 | 128,000 |
| Anthropic | `claude-haiku-4-5` | Claude Haiku 4.5 | 1.00 | 5.00 | 200,000 | 64,000 |
| Anthropic | `claude-fable-5-1` | Claude Fable 5.1 | 10.00 | 50.00 | 1,000,000 | 128,000 |
| OpenAI | `gpt-5` (default) | GPT-5 | 1.25 | 10.00 | 400,000 | 128,000 |
| OpenAI | `gpt-5-mini` | GPT-5 mini | 0.25 | 2.00 | 400,000 | 128,000 |
| OpenAI | `gpt-4.1` | GPT-4.1 | 2.00 | 8.00 | 1,047,576 | 32,768 |
| OpenAI | `gpt-4.1-mini` | GPT-4.1 mini | 0.40 | 1.60 | 1,047,576 | 32,768 |
| Google | `gemini-2.5-pro` (default) | Gemini 2.5 Pro | 1.25 | 10.00 | 1,048,576 | 65,536 |
| Google | `gemini-2.5-flash` | Gemini 2.5 Flash | 0.30 | 2.50 | 1,048,576 | 65,536 |

All have **Tools** on. An **OpenAI-Compatible Endpoint** gets no model lines: you add them yourself.

### Add a model line for an OpenAI-compatible endpoint

**Purpose.** Make a self-hosted or third-party endpoint usable.

**Navigation.** Settings ▸ TechKhedut AI ▸ Providers ▸ ‹provider› ▸ Models and Prices

**Before you begin.** The provider's kind is **OpenAI-Compatible Endpoint** and its **Base URL** is set.

1. Click **Add a line**.
2. In Name, type a readable name, for example *Llama 3*.
3. In **Model ID**, type the identifier the endpoint expects, for example *llama3*.
4. Enter the **Input Price (USD)** and **Output Price (USD)**. Use *0* for a free local model.
5. Set **Max Output Tokens** to what the model supports.
6. Leave **Tools** on if the model supports tool calls; turn it off otherwise.
7. Save, then set **Default Model**.

**Result.** The provider is ready. With prices of 0, its calls cost nothing and never reach a budget.

> **Important:** An OpenAI-compatible provider without any model line is skipped as "not ready", even with a key.

## 5.5 Provider-specific behaviour

- **Claude**: the system prompt is cached on Anthropic's side, which lowers the cost of repeated calls; the prompt's **Effort** is sent, except to Claude Haiku. On `claude-opus-5-5`, `claude-sonnet-5-5` and `claude-fable-5-1` without a **Base URL**, a request the model declines is re-run by Anthropic on its recommended fallback model, so the **Model ID** in the usage log can differ from the one you chose.
- **OpenAI and OpenAI-compatible**: the **Effort** is sent only to models whose ID starts with `gpt-5` or `o`.
- **Gemini**: the **Effort** is not used. Thinking tokens are billed as output tokens.

> **Note:** There is no temperature setting. The limits that exist are **Max Output Tokens** (on the prompt and on the model; the lower one wins), **Timeout (s)**, at most 6 tool rounds per answer, 20,000 characters of each simulation result sent back to the model, and the last 20 messages of a report's conversation.

# 6 Prompts

## 6.1 What a prompt is

A prompt holds the instructions sent to the model. The AI Planner ships two prompts. You may edit their wording; the shape of the answer (answer, analytics, alerts, forecast, recommendations) is fixed by the add-on.

![Figure 6-1: The AI Prompts list](figures/FIG-06-01.png)
<!-- fig: shot=ai/ai_prompts | nav=Settings ▸ TechKhedut AI ▸ Prompts | capture=Full list view | data=The two shipped prompts -->

<!-- widths: 32,30,13,25 -->
| Name | Code | Effort | Max Output Tokens |
|---|---|---|---|
| Gantt Master: Project Report | `tk_gantt_neo_ai.report` | Medium | 16,000 |
| Gantt Master: Follow-up Questions | `tk_gantt_neo_ai.chat` | Medium | 8,000 |

The report prompt tells the model, among other rules, to use only the facts, to say "not known" when something is missing, to cite tasks and people with their reference exactly as in the facts, to call the `gantt_neo_simulate` tool for a what-if question and never estimate an effect itself, to write plain short sentences without markdown, and to use working days as the unit of float and slip.

![Figure 6-2: The Gantt Master: Project Report prompt](figures/FIG-06-02.png)
<!-- fig: shot=ai/ai_prompt_form | nav=Settings ▸ TechKhedut AI ▸ Prompts ▸ Gantt Master: Project Report | capture=Full form | data=Shipped prompt, unchanged -->

## 6.2 Prompt fields

<!-- widths: 25,75 -->
| Field | Meaning |
|---|---|
| Name | The prompt's name. |
| Code | The key the add-on asks for, for example `tk_gantt_neo_ai.report`. Must be unique. Do not change it on the shipped prompts. |
| App | The module that uses the prompt. |
| Model | The model to use for this prompt. Empty: the default model of the first ready provider. |
| **Effort** | **Low**, **Medium** or **High**: how hard the model thinks, for models that support it. |
| **Max Output Tokens** | The most the model may write. Thinking counts as output, so a value too low cuts the answer short. |
| **System Prompt** | Instructions and context. Placeholders are filled in. |
| **User Message** | The question sent, with placeholders. |
| Description | What the prompt is for, and its placeholders. |

## 6.3 Placeholders

<!-- widths: 25,75 -->
| Placeholder | Filled with |
|---|---|
| `{facts}` | The facts computed by Gantt Master, as JSON (section 8.2). |
| `{kind_instructions}` | The instruction for the report kind (section 10.1). Report prompt only. |
| `{question}` | The user's question, or "Write the report." when there is none. Report prompt only. |
| `{language}` | The name of the asking user's language, for example *English*. |
| `{today}` | Today's date, `YYYY-MM-DD`. |

Placeholders are replaced in one pass. An unknown placeholder, and any other text in braces, stays as written.

### Edit a prompt

**Purpose.** Adapt the tone or the rules of the reports, or pin a model.

**Navigation.** Settings ▸ TechKhedut AI ▸ Prompts ▸ ‹prompt›

**Before you begin.** You are a Settings administrator. Note the current text so you can restore it.

1. Open the prompt.
2. Change the **System Prompt** or the **User Message**. Keep the placeholders you need, in particular `{facts}`.
3. Optionally choose a **Model**, an **Effort** or a new **Max Output Tokens**.
4. Save.

**Result.** The next report or follow-up uses the new prompt. Reports already written are not changed.

> **Important:** Do not archive or delete a shipped prompt, and do not change its **Code**. Without it, every report fails with "The AI prompt “tk_gantt_neo_ai.report” is missing (Settings > TechKhedut AI > Prompts)." Upgrading the module does not re-create a deleted prompt.

> **Tip:** The lower of the prompt's and the model's **Max Output Tokens** wins. Lowering the report prompt's value lowers the "at most" cost of every report (section 9.3).

# 7 Budgets

## 7.1 How budgets work

A budget caps what AI calls may cost in a calendar month. A company-wide budget has no **User**; a personal budget names one user. Both apply to that user: for each call, the AI Planner looks at every company-wide budget of the current company and at the user's own budget, and the one with the least money left decides.

A call is refused **before it is sent** when the money already spent this month plus the call's estimate **at its maximum** would go over the limit. For an answer that needs several tool rounds, the check is repeated before every further round, adding the cost of the earlier rounds. A refused call is logged with the status **Over Budget** and costs nothing.

**Warn At (%)** never blocks. When the money spent reaches that share of the limit, the estimate box in the **Ask the AI** dialog turns yellow.

Spending is the sum of the **Cost (USD)** of the usage log since the first day of the month, for the budget's company, and for the user when the budget names one. Amounts are in US dollars, the currency of the provider price lists.

![Figure 7-1: The AI Budgets list with the company budget created at installation](figures/FIG-07-01.png)
<!-- fig: shot=ai/ai_budgets | nav=Settings ▸ TechKhedut AI ▸ Budgets | capture=Full list view | data=Fresh installation, 25.00 USD, warn at 80 -->

<!-- widths: 25,75 -->
| Column | Meaning |
|---|---|
| Company | Shown in multi-company databases. |
| User | Empty: the whole company. Set: this person only; both caps then apply to them. |
| **Monthly Limit** | The cap for the calendar month. Cannot be negative. |
| **Warn At (%)** | The share of the limit at which the dialog warns. 80 by default. |
| **Spent This Month** | What the usage log records since the 1st of the month. |
| **Remaining** | Monthly Limit minus Spent This Month, never below zero. |

### Set a monthly budget

**Purpose.** Cap AI spending for the company or for one person.

**Navigation.** Settings ▸ TechKhedut AI ▸ Budgets

**Before you begin.** You are a Settings administrator.

1. To change the company cap, click the **Monthly Limit** of the row without a user and type the new amount, for example *50.00*.
2. To cap one person, click **New**, choose the **User** and type the **Monthly Limit**.
3. Adjust **Warn At (%)** if 80 does not suit you.
4. Save.

**Result.** The new caps apply to the next call. **Spent This Month** and **Remaining** are recalculated each time the list opens.

> **Note:** A **Monthly Limit** of *0* refuses every priced call. Calls to a model with prices of 0 are still allowed.

## 7.2 Worked example

The company budget is 25.00 USD with **Warn At (%)** 80. A planner asks for a Risk Analysis with Claude Opus 5.5, whose estimate is "about 0.0452 USD, at most 0.3352 USD".

<!-- widths: 22,48,30 -->
| Spent this month | Check | Dialog |
|---|---|---|
| 12.00 USD | 12.00 + 0.3352 = 12.34 ≤ 25.00: allowed | Grey box |
| 20.50 USD | 20.50 ≥ 80 % of 25.00 = 20.00: warn | Yellow box, request allowed |
| 24.80 USD | 24.80 + 0.3352 = 25.14 > 25.00: refused, although the typical cost of 0.0452 would fit | Yellow box with "Over the budget: the request will be refused." |

Lowering the report prompt's **Max Output Tokens** from 16,000 to 8,000 halves the output part of the maximum: at most 0.0152 + 0.1600 = 0.1752 USD. At 24.80 USD spent, 24.80 + 0.1752 = 24.98 ≤ 25.00, so the request is allowed.

With a personal budget: Diya Patel has a cap of 5.00 USD and has spent 4.90 USD; the company has spent 12.00 USD of 25.00 USD. Diya has 0.10 USD left, the company 13.00 USD, so Diya's cap decides and her request is refused. Her colleagues are not affected.

# 8 Privacy: What Is Sent to the Provider

## 8.1 When data leaves the server

Data is sent to the AI provider only when a provider is ready **and** one of these happens: a Planner writes a report, a Planner asks a follow-up question, or a Settings administrator clicks **Test Connection**. With no provider ready, reports are written by templates and nothing leaves the server. Every call is recorded in the usage log: who asked, the feature, the report, the tokens, the cost and the outcome.

> **Important:** Review this chapter with your data protection officer before you enter an API key. The facts include names of people and, in Delay Narratives, the names of the users who changed dates.

## 8.2 What is sent

<!-- widths: 25,75 -->
| Part of the call | Content |
|---|---|
| System prompt | The prompt text and the full facts of the project: project name, status date, start, finish and deadline, the active baseline's name and finish and the slip in working days; progress (number of tasks, done, in progress, unscheduled, % done, % planned, schedule index); float figures; the names, dates, float and progress of up to 15 tasks per list (critical path, negative float, late against their deadline, overdue, largest baseline variance); milestone names; **the names of over-allocated people** and their extra hours; earned-value amounts and currency when the project has a cost baseline; the Monte Carlo results; the language name and today's date. |
| Delay Narrative extra | The baseline's name and capture date, and the date changes from the Change Log, each with the task, the change, before and after, the shift in working days and **the name of the user who made it**. |
| User message | The question typed, or "Write the report." For follow-ups, the last 20 questions and answers of the report. |
| Tool results | The results of what-if simulations: task names and dates. |

## 8.3 What is not sent

Task descriptions, comments and chatter messages, attachments, customer or partner data, e-mails, timesheet lines and the API key itself are never part of a call. Tasks and people are identified by internal references such as `T123` and `R7` together with their names; no other record data is included.

> **Note:** With Claude, the system prompt, which holds the facts, is cached by Anthropic for a short time to lower the cost of repeated calls.

<!-- part: III | Planning -->

# 9 Asking for a Report

## 9.1 Where to ask

You can open the **Ask the AI** dialog from two places. Both preset the project.

![Figure 9-1: The AI button on the Gantt Master toolbar](figures/FIG-09-01.png)
<!-- fig: shot=ai/ai_toolbar | nav=Gantt Master ▸ Gantt | capture=The toolbar strip only, AI button highlighted | data=Riverside Office Tower, viewport 1600 px wide -->

- On the Gantt toolbar, the **AI** button sits on the right, just before **Export**. Its tooltip reads "Ask the AI about this project: status, risk, delays, what-if". Below a screen width of 1600 pixels, only its magic-wand icon is shown.
- On the project form, the **Ask the AI** button sits in the header, after the Gantt Master buttons. The **AI Reports** smart button next to it shows how many reports the project has and opens them.

![Figure 9-2: The project form with the Ask the AI button and the AI Reports smart button](figures/FIG-09-02.png)
<!-- fig: shot=ai/ai_project_buttons | nav=Project ▸ Projects ▸ Riverside Office Tower | capture=Project form header and smart buttons; Ask the AI and AI Reports highlighted | data=Riverside Office Tower with two demo reports -->

## 9.2 The Ask the AI dialog

<!-- widths: 25,75 -->
| Field | Meaning |
|---|---|
| Project | The project the report is about. Preset; you may choose another. |
| **Report** | **Status Report**, **Risk Analysis**, **Delay Narrative** or **Question**. |
| Question | Shown and required only for **Question**. |
| Estimate box | Recomputed each time you change the project, the kind or the question (section 9.3). |

The footer has **Write the Report** (shortcut **Alt+Q**, **Ctrl+Q** on macOS) and **Cancel** (**Alt+X**, **Ctrl+X** on macOS).

### Ask for a report

**Purpose.** Get a written report on a project.

**Navigation.** Gantt Master ▸ Gantt ▸ AI, or Project ▸ Projects ▸ ‹project› ▸ Ask the AI

**Before you begin.** You are a Gantt Master Planner or Administrator and can see the project. The project has at least one scheduled task.

1. Click **AI** on the Gantt toolbar, or **Ask the AI** on the project form.
2. Check the **Project**.
3. Under **Report**, select the kind you need.
4. If you selected **Question**, type your question in the **Question** box.
5. Read the estimate box.
6. Click **Write the Report**.

**Result.** The facts are computed, the report is written and it opens in the main window. With a model, each call waits at most the provider's **Timeout (s)**. When something goes wrong (budget, provider error), a message explains it and no report is saved.

![Figure 9-3: The Ask the AI dialog with Risk Analysis selected and the cost estimate](figures/FIG-09-03.png)
<!-- fig: shot=ai/ai_ask_estimate | nav=Gantt Master ▸ Gantt ▸ AI | capture=The dialog only, Risk Analysis selected; estimate box highlighted | data=Riverside Office Tower, provider Claude with a key, Claude Opus 5.5 -->

## 9.3 The estimate box

<!-- widths: 22,78 -->
| Colour | Text and meaning |
|---|---|
| Blue | "No AI provider is ready: the report is written from the figures by templates, at no cost. An administrator adds an API key in Settings > TechKhedut AI > Providers." |
| Grey | "‹Model› (‹Provider›): about ‹typical›, at most ‹maximum›." and, when a budget applies, "This month: ‹spent› spent of ‹limit›." |
| Yellow | As grey, when the money spent has reached **Warn At (%)**. When the request would not fit the budget, the line "Over the budget: the request will be refused." is added. |

Amounts under 1 USD show four decimals. The estimate is computed as follows:

```
input tokens  = characters ÷ 3.5 + 50
typical cost  = (input tokens × input price + min(max output, 1,500) × output price) ÷ 1,000,000 × rounds
maximum cost  = (input tokens × input price + max output × output price) ÷ 1,000,000 × rounds
```

- *characters* counts the prompt, the facts without the Monte Carlo part plus 1,500 characters of room for it, the question and the definition of the simulation tool;
- *max output* is the lower of the prompt's and the model's **Max Output Tokens**;
- *rounds* is 2 for a **Question**, because the model may call the what-if tool, and 1 for the other kinds.

**Example.** The dialog above shows "Claude Opus 5.5 (Claude): about 0.0452 USD, at most 0.3352 USD." Claude Opus 5.5 costs 4.00 USD per million input tokens and 20.00 USD per million output tokens; the report prompt allows 16,000 output tokens, lower than the model's 128,000.

<!-- widths: 40,60 -->
| Part | Calculation |
|---|---|
| Input | about 13,125 characters ÷ 3.5 + 50 = 3,800 tokens; 3,800 × 4.00 ÷ 1,000,000 = 0.0152 USD |
| Typical output | 1,500 × 20.00 ÷ 1,000,000 = 0.0300 USD |
| Maximum output | 16,000 × 20.00 ÷ 1,000,000 = 0.3200 USD |
| About | 0.0152 + 0.0300 = 0.0452 USD |
| At most | 0.0152 + 0.3200 = 0.3352 USD |

The same request as a **Question** counts two rounds and shows roughly double: about 0.09 USD, at most 0.67 USD.

> **Note:** The budget check uses the maximum, not the typical cost. The real cost of a call, recorded afterwards, is usually close to the typical one.

### Ask your own question

**Purpose.** Get an answer to a specific question about the plan.

**Navigation.** Gantt Master ▸ Gantt ▸ AI

**Before you begin.** An AI provider is ready. Without one, a **Question** report is written by templates and does not answer the question.

1. Click **AI**.
2. Under **Report**, select **Question**.
3. Click in the **Question** box and type your question, for example *Can we still make the deadline if the façade starts a week late?*
4. Click **Write the Report**.

**Result.** The report's **Answer** section answers the question first and fully; the other sections stay short and about what bears on it. The question is shown on the report form.

![Figure 9-4: The Ask the AI dialog with Question selected](figures/FIG-09-04.png)
<!-- fig: shot=ai/ai_ask_question | nav=Gantt Master ▸ Gantt ▸ AI ▸ Question | capture=The dialog only, Question selected, empty question box with its hint | data=Riverside Office Tower, no provider with a key -->

> **Warning:** With no provider ready, the dialog still accepts a **Question** and shows the blue box, but the report then contains the generic template text: the question itself is not answered.

# 10 Report Kinds

## 10.1 What each kind asks the model

Every kind is built on the same facts, including the Monte Carlo risk. The kind adds one instruction to the prompt.

<!-- widths: 20,80 -->
| Kind | Instruction given to the model |
|---|---|
| **Status Report** | "Write a status report: where the project stands against its plan and deadline, what drives the finish date, and what needs attention this week." |
| **Risk Analysis** | "Analyse the schedule risk: the chance of meeting the target (risk.on_time_percent), what drives it (risk.drivers, near-critical and negative-float tasks), and how to reduce it." |
| **Delay Narrative** | "Draft a delay narrative for a claim, in 'answer': from the baseline to today, in date order, which recorded events moved dates and by how many working days (delay.events), who made them, and the resulting slip. Neutral and factual: it is a draft for review." |
| **Question** | "Answer the user's question first and fully, in 'answer'; keep the other sections short and about what bears on the question." |

## 10.2 Choosing a kind

- Use a **Status Report** for the weekly progress meeting or a client update.
- Use a **Risk Analysis** before you commit to a date, or when the deadline looks tight.
- Use a **Delay Narrative** to prepare an extension-of-time request or a claim (chapter 15).
- Use a **Question** for a single decision, in particular a what-if (chapter 11).

## 10.3 The facts every report is built on

<!-- widths: 25,75 -->
| Block | Contents |
|---|---|
| Project | Name, status date, start, finish, deadline (the project's end date), active baseline name and finish, slip in working days, hours per day. |
| Progress | Number of tasks, done, in progress, unscheduled; % done and % planned by the status date; schedule index (% done ÷ % planned). |
| Float | Open tasks; minimum, median and 90th-percentile float in days; number of critical, near-critical (more than 0 and up to 5 days of float) and negative-float tasks. |
| Lists | Up to 15 tasks each: open critical tasks, negative float, late against their deadline, overdue (planned finish before the status date), largest variance against the baseline; all milestones. |
| People | Over-allocated resources and their hours over capacity. |
| Earned value | BAC, PV, EV, AC, SV, CV, SPI, CPI, EAC, ETC, VAC and TCPI with the currency, only when the project has a cost baseline. |
| Risk | The Monte Carlo results (chapter 12). |
| References | The list of every task (`T‹id›`) and person (`R‹id›`) the facts mention. |

Dates are in the time zone of the project's working calendar (otherwise the user's) and look like `2026-12-31 17:00`.

## 10.4 Reports written by templates

When no provider is ready, the sections are written from the facts by fixed sentences:

<!-- widths: 22,78 -->
| Section | Template |
|---|---|
| **Answer** | "Planned finish ‹finish›. ‹x› % of the work is done, ‹y› % was planned by the status date (‹status date›)." With a baseline: "Against the baseline “‹name›”: ‹n› working days." For a Delay Narrative, up to 20 date changes follow (chapter 15). |
| **Alerts** | Up to five negative-float tasks ("… has ‹n› days of float: it already delays the finish."), up to five tasks late against their deadline ("… finishes ‹date›, after its deadline."), up to three over-allocated people ("… is over-allocated by ‹n› hours.") and the number of near-critical tasks. |
| **Analytics** | "Critical tasks: ‹n› · near-critical: ‹n› · negative float: ‹n› · median float: ‹n› days." |
| **Forecast** | The Monte Carlo sentence (section 12.4). |
| **Recommendations** | The three main drivers: "Watch ‹task›: critical in ‹x› % of the simulations." |

> **Note:** Without a provider, a **Status Report** and a **Risk Analysis** contain the same text. Only the **Delay Narrative** differs.

# 11 What-If Questions

## 11.1 How a what-if is answered

When you ask a what-if question, in the **Ask the AI** dialog or as a follow-up, the model does not estimate the effect. It calls Gantt Master's scheduler through a tool named `gantt_neo_simulate`, which applies the changes to a **copy** of the current plan, reschedules the whole network with its links, lags, calendars, constraints and progress, and returns the result. Nothing is saved: your plan stays exactly as it was.

The tool knows four kinds of change. The model may combine several in one simulation.

<!-- widths: 18,42,40 -->
| Change | Meaning | Rule |
|---|---|---|
| `duration` | The task lasts N working days. | Not on a summary task. |
| `add_people` | N more people on a task, or on every open sub-task of a summary task. | New duration = duration × units ÷ (units + N × 100 %), where units is the sum of the task's assignment units, 100 % when it has none. Done, finished and milestone tasks are skipped. N must be more than 0. |
| `delay` | The task starts N working days later than its earliest start. | Adds a *Start No Earlier Than* constraint on the copy. |
| `remove_link` | The link from a predecessor to the task is ignored. | The link must exist. |

Tasks are named by their reference, such as `T12`, or by their exact name, which is not case-sensitive and must be unique in the project.

The result gives the changes as sentences (for example "2 more people on Structural works (the work is shared: durations shrink)"), the finish before and after, the shift in working days, the project deadline and whether it is met before and after, and up to 15 critical tasks after the change.

> **Note:** The model uses the tool only when the model line's **Tools** box is on. A model may ask for at most six tool rounds per answer; after that it stops with a message (chapter 18).

## 11.2 Worked example

Take a small plan, worked Monday to Friday 08:00–12:00 and 13:00–17:00, with a status date of Monday 5 October 2026 08:00 and a project end date of Friday 16 October:

```
A (2 days) ──► B (3 days) ──► C (1 day)        finish Mon 12 Oct 17:00
D (1 day), no links                           5 days of float
```

<!-- widths: 46,30,24 -->
| What-if | Finish after | Shift |
|---|---|---|
| B lasts 5 working days | Wed 14 Oct 17:00 | +2.0 days |
| D lasts 2 working days | Mon 12 Oct 17:00 | 0.0 (D has float) |
| One more person on B | Fri 9 Oct 12:00 | −1.5 days (3 days × 100 % ÷ 200 % = 1.5 days) |
| C starts 2 working days later | Wed 14 Oct 17:00 | +2.0 days |
| No link from B to C | Fri 9 Oct 17:00 | −1.0 day (C can run alongside B) |
| *task b* lasts 4 working days (named by name) | Tue 13 Oct 17:00 | +1.0 day |

In a report, a question such as *What if we add two people to the structural works?* is answered in the same way: the model calls the tool with `add_people` on the summary task, the scheduler shortens every open sub-task, and the answer quotes the new finish and the shift computed by the scheduler.

# 12 Monte Carlo Schedule Risk

## 12.1 What it does

A single schedule gives one finish date, as if every task took exactly its planned time. The Monte Carlo risk run asks a better question: if the remaining tasks take a little more or less time than planned, as they will, when does the project really finish, and how likely is the target?

For every report, Gantt Master runs the remaining work many times. In each run it stretches or shrinks every open task by a random amount, then reschedules the whole network with the real Gantt Master engine, respecting links, lags, calendars, constraints, progress and the status date. It then counts.

## 12.2 Inputs

<!-- widths: 22,78 -->
| Input | Rule |
|---|---|
| Tasks that vary | Open leaf tasks: not a summary, not external, not done, without an actual finish, not a milestone, scheduled automatically, not locked, and with a duration. All other tasks keep their planned dates and durations. |
| Distribution | Triangular, on a multiplier of the task's duration: at least 0.95 (5 % faster), most likely 1.0 (as planned), at most 1 + spread. Drawn durations are rounded to the quarter hour. For a started task the spread applies to the remaining work. |
| Spread (worst case) | spread = 0.25 + (1 − performance) when the project is behind, kept between 0.25 and 1.0. Performance is the SPI when the project has earned value, otherwise the schedule index. Unknown performance gives 0.25. |
| Runs | 20,000 ÷ the number of tasks, between 30 and 200. The run stops early after 20 seconds. |
| Repeatability | The random draws are seeded with the project, so the same plan always gives the same result. |
| Target | The first that exists, in this order: (1) the latest deadline of an open task, measured on that task's finish; (2) the project's end date, at 23:59:59; (3) the baseline finish. With none, there is no chance figure. |

Some spreads: performance unknown or 1.10 → 0.25 (worst case 25 % longer); 0.60 → 0.65 (65 % longer); 0.10 → 1.0 (twice as long). Some run counts: 10 tasks → 200 runs; 500 tasks → 40 runs; 10,000 tasks → 30 runs.

## 12.3 Outputs

<!-- widths: 30,70 -->
| Output | Meaning |
|---|---|
| P50 finish | The project finish reached by half of the runs. |
| P80 finish | The project finish reached by 80 % of the runs. Shown as the tile **Finish with 80 % confidence**. |
| P95 finish | The project finish reached by 95 % of the runs. |
| Chance | The share of runs in which the target task (or the project) finishes no later than the target, rounded to a whole percent. |
| Drivers | Up to eight varying tasks with the share of runs in which each was critical, highest first. Shown in the table **What drives the finish**. |
| Worst case | The spread as a percentage, quoted above the drivers table. |

To compute P50, P80 and P95, Gantt Master sorts the finish dates of all runs and takes the one at 50 %, 80 % and 95 % of the list. With 200 runs, P50 is the 101st date, P80 the 161st and P95 the 191st.

> **Important:** The risk output has P50, P80 and P95 only. There is no P90. The "P90" in the facts is the 90th percentile of float, not a finish date. When the target is a task deadline, P50, P80 and P95 are still project finishes, while the chance is measured on the target task.

When the plan contains a dependency loop, the risk run cannot be done and the report has no risk figures.

## 12.4 Reading the result in plain words

The **Forecast** section of a template report reads, for example: "In 200 simulations of the remaining work: half finish by 2027-01-06 11:30, 80 % by 2027-01-08 09:45, 95 % by 2027-01-09 16:00. Chance that Practical completion meets its deadline (2026-12-29 17:00): 0 %."

This means: the demo tower's work was run 200 times. Half of the runs finish by 6 January, 80 % by 8 January and almost all by 9 January. The target is the deadline of the milestone *Practical completion*, 29 December, and no run makes it, so the chance is 0 %. The note above the drivers table reads "worst case 31 % longer than planned": the performance index was about 0.94, a little behind plan, so the spread widened from 25 % to 31 %.

![Figure 12-1: The What drives the finish table of the demo Risk Analysis](figures/FIG-12-01.png)
<!-- fig: shot=ai/ai_report_drivers | nav=Gantt Master ▸ AI Reports ▸ Risk Analysis – Riverside Office Tower | capture=Report scrolled to What drives the finish; drivers table highlighted | data=Demo Risk Analysis written from templates -->

A driver at 100 % is critical in every run: any delay on it moves the finish. A task that never shows up is not a driver; it has enough float to absorb its variation.

**Example.** On the four-task plan of section 11.2 (four varying tasks, so 200 runs, spread 0.25), the longest chain is 6 working days. Even if every task took the full 25 % longer, the chain would take 7.5 working days and finish by Wednesday 14 October at noon. With the project end date of Friday 16 October as the target, the chance is 100 %. Task B is critical in every run; task D, with 5 days of float, practically never. If task C instead had a deadline of Monday 12 October 12:00, the chance would be 0 %: the chain A–B–C can be at most 5 % faster, which saves 0.3 working day (about 2.4 hours), never the four working hours needed to finish C by noon.

<!-- part: IV | Execution -->

# 13 Reading a Report

## 13.1 Finding reports

All reports you can see are listed in Gantt Master ▸ AI Reports. The **AI Reports** smart button on a project opens the reports of that project only, in a window titled "AI Reports of ‹project›".

![Figure 13-1: The AI Reports list with the two demo reports](figures/FIG-13-01.png)
<!-- fig: shot=ai/ai_reports | nav=Gantt Master ▸ AI Reports | capture=Full list view | data=Demo reports of Riverside Office Tower, asked by Aarav Shah -->

The list shows **Date**, Name, Project, **Kind**, **Asked By**, **Written by AI** and **Cost (USD)** with a total; the **Model** column can be added from the optional columns. Reports are created only from the dialog, so the list has no **New** button.

<!-- widths: 30,70 -->
| Search option | Use |
|---|---|
| Name, Project, Asked By | Type in the search box and choose the field. |
| **Mine** | Reports you asked for. |
| **Status Reports**, **Risk Analyses**, **Delay Narratives** | One kind. There is no filter for **Question**; group by **Kind** instead. |
| Group by **Project**, **Kind** | Group the list. |

The demo data adds two reports to the project *Riverside Office Tower*, "Status Report – Riverside Office Tower – ‹install date›" and "Risk Analysis – Riverside Office Tower – ‹install date›", asked by Aarav Shah and written from templates at a cost of 0.0000.

## 13.2 The parts of a report

![Figure 13-2: The top of the demo Risk Analysis with its figure tiles, Answer and Alerts](figures/FIG-13-02.png)
<!-- fig: shot=ai/ai_report_risk | nav=Gantt Master ▸ AI Reports ▸ Risk Analysis – Riverside Office Tower | capture=Top of the report form; figure tiles highlighted | data=Demo Risk Analysis written from templates -->

The header of the form holds **Open in Gantt**, **PDF**, **Excel**, **Markdown** and, for Planners, **Write Again**. Under the title, the form shows Project, **Kind** and the Question when there is one, and on the right **Asked By**, **Written On** and, for reports written by a model, **Model** and **Cost (USD)**.

### Figure tiles

<!-- widths: 35,65 -->
| Tile | Meaning |
|---|---|
| **Planned finish** | The project's planned finish from the schedule. |
| **Working days against the baseline** | The slip against the active baseline, signed: +2.0 is two working days late. Shown only when the project has a baseline. |
| **Work done** | % of the work done. |
| **Planned by the status date** | % of the work that should be done by the status date. |
| Chance tile | "Chance that ‹task› meets its deadline, ‹date›" or "Chance of finishing by ‹date›". Red below 50 %, green from 80 %. Shown when there is a target. |
| **Finish with 80 % confidence** | The P80 finish of the Monte Carlo run. |

### Sections

<!-- widths: 28,72 -->
| Section | Content |
|---|---|
| **Answer** | The main text. For a Question, the answer to it; for a Delay Narrative, the narrative. Always shown. |
| **Alerts** | Bullet points; high-severity alerts in red. |
| **Analytics** | Float, critical path and progress in a few sentences. |
| **Forecast** | P50, P80, P95 and the chance, in words. |
| **Recommendations** | A numbered list of actions. |
| **What drives the finish** | The Monte Carlo drivers and how often each was critical. |
| Footer | "Written by ‹model id› from the figures computed by Gantt Master. Status date ‹date›." or "Written from the figures by Gantt Master (no AI provider was ready). Status date ‹date›." |

### Reference chips

Tasks and people appear as small rounded chips with their name. Click a chip to open the task or the resource. The model cites them by reference, and any reference that is not in the facts is removed before the report is stored, so every chip points to a real record of the project. The raw references never appear on the page; in PDF they are printed as bold names, and in Excel and Markdown as plain names.

> **Tip:** A report is a snapshot. The facts are frozen when the report is written, so the report keeps telling what was true at its status date, even after the plan changes. Use **Write Again** for today's figures.

# 14 Working with a Report

## 14.1 Follow-up questions

Under the report, the block **Questions about this report** holds a conversation. Any Planner can continue it; everyone who can read the report can read it.

![Figure 14-1: The Questions about this report block with the Ask box](figures/FIG-14-01.png)
<!-- fig: shot=ai/ai_report_followup | nav=Gantt Master ▸ AI Reports ▸ Risk Analysis – Riverside Office Tower | capture=Bottom of the report: footer, Questions about this report, the question box and Ask | data=Demo Risk Analysis -->

### Ask a follow-up question

**Purpose.** Dig into a report without writing a new one.

**Navigation.** Gantt Master ▸ AI Reports ▸ ‹report›

**Before you begin.** You are a Planner or Administrator and an AI provider is ready. Follow-ups have no template fallback.

1. Scroll to **Questions about this report**.
2. Click in the box and type your question, for example *What if we add two people to the structural works?*
3. Click **Ask**.

**Result.** The question and the answer are added to the conversation, each marked "Question · ‹name›" or "Answer · ‹name›". The cost and tokens of the answer are added to the report's **Cost (USD)**. The call is logged with the feature `tk_gantt_neo_ai.chat`.

![Figure 14-2: A follow-up question and its answer in the conversation](figures/FIG-14-02.png)
<!-- fig: nav=Gantt Master ▸ AI Reports ▸ ‹report› ▸ Questions about this report ▸ Ask | capture=The conversation block with one question and one answer containing task chips | data=Riverside Office Tower report written by a model, follow-up what-if on the structural works -->

The model receives the report's frozen facts, the last 20 messages of the conversation and your question. A what-if in a follow-up runs on the **current** plan, which may have changed since the report was written. Invented references are removed from the answer as they are from the report.

## 14.2 Open the project in the Gantt

Click **Open in Gantt** in the report header. The project's Gantt opens, ready to act on the alerts and recommendations. Return to the report with the breadcrumb.

## 14.3 Write Again

### Write a report again

**Purpose.** Refresh a report with today's figures, or have a template report written by a model now that a provider is ready.

**Navigation.** Gantt Master ▸ AI Reports ▸ ‹report›

**Before you begin.** You are a Planner or Administrator.

1. Open the report.
2. Click **Write Again**.
3. Confirm "Compute the figures again and write a new version of this report?"

**Result.** The facts are computed again and the sections are rewritten in place. The kind, the question, the conversation and the name, with its original date, are kept. **Written On** keeps the first date; the footer shows the new status date.

> **Important:** **Write Again** replaces the report's **Cost (USD)** and tokens with those of the new run. Costs of earlier follow-ups are no longer included, and without a provider the cost goes back to 0. The usage log still holds every call, so use it for the real spend (chapter 16).

> **Tip:** To keep the old version for comparison, export it first as PDF, or ask for a new report instead.

## 14.4 Deleting reports

### Delete a report

**Purpose.** Remove reports you no longer need.

**Navigation.** Gantt Master ▸ AI Reports

**Before you begin.** You are a Gantt Master Administrator.

1. Select the reports in the list.
2. Click **Actions** (gear icon), then **Delete**.
3. Confirm.

**Result.** The reports and their conversations are deleted. The usage log keeps its entries. Deleting a project also deletes its reports.

# 15 Delay Narratives for Claims

## 15.1 What a Delay Narrative contains

A **Delay Narrative** is a neutral, factual draft that explains, in date order, how the project's dates moved since the baseline, who moved them, and by how much. It is meant for review by your commercial team before it goes into a claim or an extension-of-time request.

It adds the following to the usual facts:

- the active baseline's name and capture date;
- the date changes recorded in the Gantt Master Change Log since the active baseline was captured, or all recorded changes when the project has no baseline. The changes considered are those to the start, the finish, the constraint date, the actual start and finish, the levelling start, the planned start and the deadline of tasks;
- for each change: when it was made, the task, the field changed, the value before and after, the shift in working days, and who made it (or the source of the change);
- the total number of changes found.

At most 5,000 Change Log entries are read, oldest first. Shifts smaller than 0.01 working day are ignored. Of the changes found, the 60 largest are kept and presented in date order.

> **Important:** The narrative can only be as good as the Change Log. A change made outside Gantt Master's tracking is not in it. Capture a baseline at contract award so that the narrative has a clear starting point.

## 15.2 Write a Delay Narrative

### Draft a delay narrative

**Purpose.** Prepare the factual basis of a claim or an extension-of-time request.

**Navigation.** Gantt Master ▸ Gantt ▸ AI

**Before you begin.** You are a Planner or Administrator. The project has an active baseline captured at the right moment, usually at contract award.

1. Click **AI**.
2. Under **Report**, select **Delay Narrative**.
3. Click **Write the Report**.
4. Read the **Answer** and check each event against the Change Log.
5. Export the report as PDF or Markdown for review (chapter 17).

**Result.** With a provider, the **Answer** holds the narrative written by the model from the recorded events. Without one, it lists up to 20 events, each as "‹date›: ‹task›, ‹change› moved ‹n› working days (‹by›).", or "No date change recorded since the baseline."

![Figure 15-1: A Delay Narrative written from templates, listing the recorded date changes](figures/FIG-15-01.png)
<!-- fig: shot=ai/ai_report_delay | nav=Gantt Master ▸ AI Reports ▸ Delay Narrative – Riverside Office Tower | capture=Top of the report: figure tiles and Answer with the list of events | data=Riverside Office Tower after rescheduling, written from templates -->

> **Warning:** A Delay Narrative is a draft, not evidence. The events and shifts are computed by Gantt Master, but their interpretation and any cause attributed to them must be checked by a person before the text is used in a claim.

> **Note:** The narrative names the users who changed dates. With a provider, these names are sent to it (chapter 8).

<!-- part: V | Commercial and Analysis -->

# 16 Costs, Usage and Budgets in Practice

## 16.1 What a call costs

The cost of a call is computed from the tokens the provider reports and the prices on the model line:

```
cost = ((input + 0.1 × cache reads + 1.25 × cache writes) × input price
        + output × output price) ÷ 1,000,000
```

Cache reads and writes occur with Claude, which caches the system prompt; reading from the cache costs a tenth of the input price. Thinking tokens count as output. The cost of a report is shown in **Cost (USD)** on the report and in the list; the usage log keeps the cost of each single call.

Reports written by templates, the demo reports and calls to a model with prices of 0 cost nothing.

## 16.2 The usage log

Every call of a TechKhedut AI feature is logged: who made it, for which feature and report, with which model, the tokens, the cost, the duration and the outcome. An entry is written in its own transaction, so a cost stays logged even when the action that caused it fails. Entries cannot be created or edited by hand.

![Figure 16-1: The AI Usage list, empty after installation, with the This Month filter](figures/FIG-16-01.png)
<!-- fig: shot=ai/ai_usage | nav=Settings ▸ TechKhedut AI ▸ Usage | capture=Full list view with the empty state | data=Fresh installation, no call yet -->

<!-- widths: 25,75 -->
| Column | Meaning |
|---|---|
| Date | When the call was made. |
| User | Who made it. |
| Feature | `tk_gantt_neo_ai.report` (a report or Write Again), `tk_gantt_neo_ai.chat` (a follow-up), `tk_ai_core.test` (Test Connection). |
| About | The report the call was for. |
| Model ID | The model that answered. |
| Input Tokens, Output Tokens | With a total. Cache Reads, Duration (ms) and Company are optional columns. |
| Cost (USD) | With a total. Six decimals. |
| Status | **Answered**, **Declined**, **Error** or **Over Budget** (Appendix C). |

Open an entry to see the provider, the request ID given by the provider and, for a failed call, the error.

### Review AI spending

**Purpose.** See what AI costs, by month, feature, user or model.

**Navigation.** Settings ▸ TechKhedut AI ▸ Usage

**Before you begin.** You are a Settings administrator.

1. Open the usage log. The **This Month** filter is on.
2. Remove **This Month** to see every month, or keep it for the current one.
3. Group by **User**, **Feature**, **Model** or **Day** from the search options.
4. Switch to the pivot view for cost by month and feature, or to the graph view for cost per day.

**Result.** The totals show where the money goes. Use **Errors and Refusals** to list every call that did not end with **Answered**.

> **Note:** Users other than Settings administrators have no menu for the log. Their own calls remain visible to them through Odoo's access rules only.

## 16.3 Budgets in practice

- Start with the company budget created at installation (25.00 USD per month) and watch the usage log for a month before changing it. For the demo tower, a Risk Analysis with Claude Opus 5.5 is estimated at about 0.05 USD, at most 0.34 USD.
- Give heavy users a personal cap so that one person cannot spend the whole company budget.
- If requests are refused while the money left looks sufficient, remember that the check uses the **maximum** estimate. Lowering the report prompt's **Max Output Tokens** lowers that maximum (section 7.2), at the risk of cut-off answers.
- A cheaper model lowers both the typical and the maximum cost. On the price list in section 5.4, Claude Haiku 4.5 costs a quarter of Claude Opus 5.5.
- Budgets reset on the first day of each calendar month.

# 17 Exporting and Sharing

## 17.1 The three exports

<!-- widths: 15,85 -->
| Button | Output |
|---|---|
| **PDF** | The printed report: title, figure tiles, every section, the drivers table, the footer and the **Conversation** of follow-ups. Also available as **Print** ▸ **AI Report**: on the form from the gear icon, in the list after selecting reports. |
| **Excel** | A workbook with three sheets. **Report**: one row each for Answer, Analytics and Forecast, one row per alert ("Alert (high)", "Alert (medium)", "Alert (low)") and one per "Recommendation". **Figures**: every individual value of the project, progress, float, risk and earned-value facts as `group.key`, for example `risk.p50_finish` or `risk.on_time_percent`. **Records**: Reference, Name and Kind (the technical model, for example `project.task`) of every task and person cited. |
| **Markdown** | A text file with `# ‹name›`, then `## Answer`, `## Analytics`, `## Alerts` (each as `- **high** …`), `## Forecast`, `## Recommendations` and `## Figures` (Status date, Finish, Deadline, Against baseline (working days), % done / planned), followed by each follow-up as **Question** / **Answer**. |

In Excel and Markdown, references are replaced by plain names. A copy of each Excel and Markdown file is stored as an attachment of the report.

![Figure 17-1: Page 1 of the AI Report PDF of the demo Risk Analysis](figures/FIG-17-01.png)
<!-- fig: shot=ai/ai_report_pdf | nav=Gantt Master ▸ AI Reports ▸ Risk Analysis – Riverside Office Tower ▸ PDF | capture=Page 1 of the PDF | data=Demo Risk Analysis written from templates -->

> **Warning:** Viewers cannot export Excel or Markdown: they get "Sorry, you are not allowed to access this document." Viewers can use **PDF**, or ask a Planner for the file.

## 17.2 File names

The PDF is downloaded as `AI Report.pdf`. Excel and Markdown files are named after the report: every character other than letters, digits, hyphens, underscores and spaces is removed, then spaces become underscores. The en dashes in a report name therefore disappear and leave double underscores:

```
Risk Analysis – Riverside Office Tower – 2026-10-01
→ Risk_Analysis__Riverside_Office_Tower__2026-10-01.xlsx
→ Risk_Analysis__Riverside_Office_Tower__2026-10-01.md
```

### Export a report

**Purpose.** Share a report outside Odoo, or reuse its figures.

**Navigation.** Gantt Master ▸ AI Reports ▸ ‹report›

**Before you begin.** Any Gantt Master role for PDF; Planner or Administrator for Excel and Markdown.

1. Open the report.
2. Click **PDF**, **Excel** or **Markdown**.

**Result.** The browser downloads the file.

## 17.3 Sharing with stakeholders

- **Inside Odoo**, give stakeholders the Gantt Master Viewer role and make sure they can see the project (section 2.4). They read every report and its conversation in Gantt Master ▸ AI Reports, and print PDFs.
- **Outside Odoo**, send the PDF. It carries the company header and the footer that says whether a model or the templates wrote the text, and on which status date.
- **For analysis**, use the Excel **Figures** sheet: it holds the exact values the text was written from, such as `risk.p80_finish`.
- **For editing**, use Markdown: it opens in any text editor and pastes cleanly into a document or a wiki.

> **Tip:** The footer of every report states its source. A reader can always tell whether a text was written by a model or by templates, and from which status date.

<!-- part: VI | Reference -->

# 18 Troubleshooting

## 18.1 Messages

Messages appear as an error dialog unless stated otherwise. Placeholders are shown as ‹…›.

<!-- widths: 40,28,32 -->
| Message | Cause | What to do |
|---|---|---|
| No AI provider is ready: an administrator adds an API key in Settings > TechKhedut AI > Providers. | A follow-up **Ask** with no active provider of the company that has a key and a model. Follow-ups have no template fallback. | A Settings administrator enters a key, activates a provider or adds a model line (chapter 5). |
| No AI provider is ready: the report is written from the figures by templates, at no cost. An administrator adds an API key in Settings > TechKhedut AI > Providers. | Blue box in the **Ask the AI** dialog: no provider is ready. | Information only. The report is written by templates. Set up a provider to have it written by a model. |
| The AI provider "‹name›" has no API key. An administrator sets it in Settings > TechKhedut AI > Providers. | **Test Connection** without a key; a prompt pinned to a model whose provider has no key; **Server Environment** or **Odoo AI Settings** with nothing set. | Enter the key, set the server variable or the Enterprise AI key, or clear the prompt's **Model**. |
| The Python package "anthropic" is not installed on the server (pip install anthropic). | A Claude provider is used and the SDK is missing. | Install `anthropic` in Odoo's Python environment and restart the server. |
| This would go over the AI budget “‹budget›” for this month: ‹spent› spent of ‹limit›, and this request may cost up to ‹estimate›. An administrator can raise the limit in Settings > TechKhedut AI > Budgets. | Spent plus the maximum estimate is above the limit, before the first call or before a later tool round. Logged as **Over Budget**. | Raise **Monthly Limit**, lower the prompt's **Max Output Tokens**, choose a cheaper model, or wait for next month (chapter 7). |
| Over the budget: the request will be refused. | Line in the dialog's yellow estimate box: the request would not fit the budget. | As above, before you click **Write the Report**. |
| ‹provider› refused the API key: check it in Settings > TechKhedut AI > Providers. | The provider answered 401 or 403. Logged as **Error**. | Correct or renew the key. |
| ‹provider› is busy (rate limit): try again in a minute. | The provider answered 429. | Wait and retry; raise your limits with the provider. |
| ‹provider› cannot be reached: check the server's internet access. | Network error or time-out. | Check the server's internet access and proxy, the **Base URL**, and raise **Timeout (s)** for slow endpoints. |
| ‹provider› had an error on its side: try again later. | The provider answered with a server error (500 or more). | Retry later. |
| ‹provider›: ‹provider's own message› | Any other failure, typically a bad request: a wrong **Model ID** or a parameter the endpoint does not support. | Check the **Model ID** and the **Base URL**; read the message for details. |
| The model declined to answer this request. (or: The model declined to answer this request: ‹reason›) | The provider refused the request. Logged as **Declined**. | Rephrase the question, or use another model. |
| The model kept asking for tools after 6 rounds: try a narrower question. | Six rounds of what-if simulations did not lead to an answer. | Ask a narrower question, one change at a time. |
| The answer was cut off at ‹N› tokens: raise “Max Output Tokens” on the prompt (Settings > TechKhedut AI > Prompts). | The model reached its output limit; thinking counts as output. | Raise **Max Output Tokens** on the prompt, and on the model line if it is lower. |
| The model's answer could not be read. Try again. | The answer did not have the expected shape. | Retry; if it persists, use another model. |
| The AI prompt “‹code›” is missing (Settings > TechKhedut AI > Prompts). | The prompt was archived, deleted or its **Code** changed. | Unarchive it, restore its code, or re-create it with that exact code (chapter 6). |
| Nothing to ask the model. | Internal: an empty call. Not reachable from the screens. | Report it to your partner if it appears. |
| You need Gantt Master Planner rights to ask the AI (it has a cost). | A Viewer tried to write a report, write one again or ask a follow-up, for example through a link. | Give the user the Planner role if they should ask. |
| You cannot open this project in Gantt Master. | The project is not visible to the user. | Change the project's **Visibility** or add the user as a follower (section 2.4). |
| You need Gantt Master access (Viewer or more) to open the Gantt. | The user has no Gantt Master role. | Give the user a Gantt Master role. |
| Type your question. | **Question** selected with an empty question. | Type the question. |
| Type a question first. | Follow-up **Ask** with an empty box. | Type the question. |
| ‹project› has no scheduled task yet. | The project has no scheduled task. With a provider ready, it can appear as soon as the dialog computes its estimate. | Schedule tasks in the Gantt first. |
| Compute the figures again and write a new version of this report? | Confirmation after **Write Again**. | Confirm, or cancel to keep the report as it is (section 14.3). |
| ‹model id› answered / “‹text›” — ‹N› tokens, ‹cost› USD | Green notification after a successful **Test Connection**. | None: the provider works. |
| A prompt with this code exists already. | Two prompts with the same **Code**. | Change the code of the new prompt. |
| A budget cannot be negative. | **Monthly Limit** below zero. | Enter 0 or more. |
| Sorry, you are not allowed to access this document. | A Viewer clicked **Excel** or **Markdown** on a report. Both exports store the file on the report, which needs write access. | Use **PDF**, or ask a Planner to export the file. |

## 18.2 Messages only the model sees

When the model calls the what-if tool wrongly, the error goes back to the model, which corrects its call. You do not see these messages; they explain why an answer may say a change could not be simulated.

<!-- widths: 55,45 -->
| Message | Cause |
|---|---|
| No task “‹ref›” in this project: use a reference such as T12. | Unknown task. |
| “‹task›” is a summary task: change the duration of its sub-tasks. | A duration change on a summary task. |
| Add at least one person. | `add_people` with 0 or fewer people. |
| There is no link from ‹pred› to ‹task›. | `remove_link` on a link that does not exist. |
| Unknown change “‹kind›”. | A change kind other than the four. |
| The plan has a dependency loop: it cannot be simulated. | The current plan has a loop. |
| These changes make a dependency loop. | The requested change would create a loop. |
| Unknown tool ‹name›. | The model called a tool that does not exist. |

## 18.3 Other situations

<!-- widths: 35,65 -->
| Situation | Explanation |
|---|---|
| The **AI** button is missing from the Gantt toolbar. | You are a Viewer; the button is for Planners and Administrators. Below 1600 pixels of screen width it shows only its icon. |
| Reports are still written by templates after a key was entered. | The provider is archived, belongs to another company, has no model line, or its key source finds no key. Click **Test Connection** on it. |
| The wrong provider is used. | The first provider in the list that has a key is used. Drag the providers into the order you want, or set a **Model** on the prompt. |
| A report has no chance tile or no drivers. | The project has no target (no open task deadline, no end date, no baseline), or the plan has a dependency loop. |
| The report's cost dropped after **Write Again**. | **Write Again** replaces the cost with that of the new run (section 14.3). The usage log holds the full history. |
| A Gantt Master Administrator cannot see a report. | The project is private and the Administrator does not follow it (section 2.4). |

# 19 Glossary

<!-- widths: 25,75 -->
| Term | Meaning |
|---|---|
| AI provider | A connection to an AI service (Anthropic, OpenAI, Google or an OpenAI-compatible endpoint), with its key and models. |
| API key | The secret that authorises calls to a provider. |
| Budget | A monthly cap on AI cost, for a company or one user. |
| Cache reads | Input tokens read from Claude's prompt cache, billed at a tenth of the input price. |
| Chance | The share of Monte Carlo runs that meet the target. |
| Criticality index | The share of runs in which a task was critical. Shown as the percentage in **What drives the finish**. |
| Driver | A task that is often critical in the Monte Carlo runs. |
| Effort | How hard the model thinks, for models that support it. |
| Estimate | The typical and maximum cost of a request, computed before it is sent. |
| Facts | The figures Gantt Master computes for a report and sends to the model; the only source of numbers in a report. |
| Feature | The TechKhedut AI function that made a call, as recorded in the usage log. |
| Follow-up question | A question asked under an existing report, answered in its conversation. |
| Grounding | Removing every reference the model invents, so that each chip points to a real record. |
| Monte Carlo | Running the remaining work many times with random durations to measure schedule risk. |
| Near-critical | A task with more than 0 and up to 5 days of float. |
| P50, P80, P95 | The project finish reached by 50 %, 80 % and 95 % of the Monte Carlo runs. |
| Prompt | The instructions sent to the model, with placeholders. |
| Reference chip | A rounded label with a task's or a person's name, linking to the record. |
| Schedule index | % done ÷ % planned by the status date. |
| Spread | How much slower than planned a task may be in the risk run; quoted as the worst case. |
| Status date | The date the progress is measured at; see the Gantt Master User Manual. |
| Target | The date the chance is measured against: the latest open-task deadline, the project end date or the baseline finish. |
| Template report | A report written from the facts by fixed sentences, when no provider is ready. |
| Token | The unit providers count text in; roughly 3.5 characters. |
| Tool round | One exchange in which the model asks for a what-if simulation and gets the result. |
| What-if | A question about the effect of a change, answered by Gantt Master's scheduler on a copy of the plan. |

# Appendix A Menu Map

```
Settings
└── TechKhedut AI                                   Settings administrators
    ├── Providers     Settings ▸ TechKhedut AI ▸ Providers
    │                 list, form ▸ Test Connection, tab Models and Prices
    ├── Prompts       Settings ▸ TechKhedut AI ▸ Prompts
    ├── Budgets       Settings ▸ TechKhedut AI ▸ Budgets      editable list
    └── Usage         Settings ▸ TechKhedut AI ▸ Usage
                      list, pivot, graph; filters This Month, Errors and Refusals

Gantt Master
├── Gantt             Gantt Master ▸ Gantt                       (core)
│                     toolbar ▸ AI ▸ Ask the AI dialog         Planner
├── Schedule          Gantt Master ▸ Schedule                    (core)
├── AI Reports        Gantt Master ▸ AI Reports                  Viewer and above
│                     report form ▸ Open in Gantt, PDF, Excel, Markdown,
│                                   Write Again (Planner)
│                     report form ▸ gear ▸ Print ▸ AI Report
│                     report form ▸ Questions about this report ▸ Ask (Planner)
├── Change Log        Gantt Master ▸ Change Log                  (core)
└── Configuration     Gantt Master ▸ Configuration               (core)

Project
└── Projects ▸ ‹project›
    ├── header        Ask the AI                              Planner
    └── smart button  AI Reports (count)                      Viewer
```

# Appendix B Field Reference

## B.1 AI Provider

<!-- widths: 25,20,55 -->
| Label | Technical name | Notes |
|---|---|---|
| Name | `name` | Required. |
| **Provider** | `kind` | Anthropic (Claude), OpenAI, Google (Gemini), OpenAI-Compatible Endpoint. Default Anthropic (Claude). |
| Sequence | `sequence` | Order of the list; the first provider with a key is used. |
| Active | `active` | Archived providers are still listed. |
| Company | `company_id` | Empty: every company. |
| **API Key From** | `key_source` | Key Stored Here (default), Odoo AI Settings, Server Environment. |
| **API Key** | `api_key` | Settings administrators only; never sent to the browser; not copied when duplicating. |
| **Key** | `key_hint` | "…" and the last four characters, "Key set" or "No key". |
| **Base URL** | `base_url` | Proxy or OpenAI-compatible endpoint. |
| **Timeout (s)** | `timeout` | Default 120. |
| **Models** | `model_ids` | Tab **Models and Prices**. |
| **Default Model** | `default_model_id` | One of this provider's models. |

## B.2 Model line

<!-- widths: 25,20,55 -->
| Label | Technical name | Notes |
|---|---|---|
| Provider | `provider_id` | Required. |
| Name | `name` | Shown as "‹Name› (‹Provider›)". |
| **Model ID** | `code` | The model's identifier in the provider's API. |
| Sequence | `sequence` | Drag handle. |
| Active | `active` | Optional column. |
| **Input Price (USD)** | `price_input` | Per million input tokens. |
| **Output Price (USD)** | `price_output` | Per million output tokens, thinking included. |
| Context Window | `context_window` | For information; hidden by default. |
| **Max Output Tokens** | `max_output` | Default 16,000. The lower of model and prompt wins. |
| **Tools** | `supports_tools` | On: the what-if tool is offered. |

## B.3 Prompt

<!-- widths: 25,20,55 -->
| Label | Technical name | Notes |
|---|---|---|
| Name | `name` | Required. |
| Code | `code` | Required, unique. |
| App | `app` | The module that uses it. |
| Active | `active` | An archived prompt is "missing". |
| **System Prompt** | `system` | With placeholders. |
| **User Message** | `template` | With placeholders. |
| Model | `model_id` | Empty: the first ready provider's default. |
| **Max Output Tokens** | `max_output` | Default 16,000; follow-up prompt 8,000. |
| **Effort** | `effort` | Low, Medium (default), High. |
| Description | `description` | Free text. |

## B.4 Budget

<!-- widths: 25,20,55 -->
| Label | Technical name | Notes |
|---|---|---|
| Name | `name` | Computed: "‹Company›" or "‹Company› – ‹User›". Used in the over-budget message. |
| Company | `company_id` | Required; default the current company. |
| User | `user_id` | Empty: the whole company. |
| Currency | `currency_id` | USD; hidden. |
| **Monthly Limit** | `monthly_limit` | Required, 0 or more. |
| **Warn At (%)** | `warn_percent` | Default 80. |
| Active | `active` | Optional column. |
| **Spent This Month** | `spent` | Computed from the usage log. |
| **Remaining** | `remaining` | Computed, never below zero. |

## B.5 Usage entry (AI Call)

<!-- widths: 25,20,55 -->
| Label | Technical name | Notes |
|---|---|---|
| Date | `create_date` | When the call was made. |
| User | `user_id` | |
| Company | `company_id` | |
| Provider | `provider_id` | |
| Model | `model_id` | |
| Model ID | `model_code` | The model that answered. |
| Feature | `feature` | See Appendix D. |
| Document Model, Document | `res_model`, `res_id` | The report. |
| About | `res_name` | The report's name. |
| Input Tokens, Output Tokens | `input_tokens`, `output_tokens` | |
| Cache Reads | `cache_read_tokens` | |
| Cost (USD) | `cost` | Six decimals. |
| Duration (ms) | `duration_ms` | |
| Status | `status` | Answered, Declined, Error, Over Budget. |
| Error | `error` | Shown only when set. |
| Request ID | `request_id` | The provider's identifier of the request. |

## B.6 AI Report

<!-- widths: 25,20,55 -->
| Label | Technical name | Notes |
|---|---|---|
| Name | `name` | Appendix D. |
| Project | `project_id` | Deleting the project deletes its reports. |
| Company | `company_id` | The project's company. |
| **Asked By** | `user_id` | The user who wrote the report first. |
| **Kind** | `kind` | Status Report, Risk Analysis, Delay Narrative, Question. |
| Question | `question` | Shown when set. |
| State | `state` | Draft, Done; not shown (Appendix C). |
| Facts | `facts` | The frozen facts. |
| Content | `content` | The sections. |
| **Report** | `html` | The rendered page. |
| **Written by AI** | `ai_used` | Off: written from the figures by templates. |
| **Model** | `model_code` | Shown when written by AI. |
| Tokens | `tokens` | |
| **Cost (USD)** | `cost` | Four decimals; includes follow-ups until the next Write Again. |
| **Written On** | `create_date` | |
| **Ask** | `next_question` | The follow-up question box. |
| Conversation | `tk_ai_conversation` | The follow-ups. |

## B.7 Ask the AI dialog

<!-- widths: 25,20,55 -->
| Label | Technical name | Notes |
|---|---|---|
| Project | `project_id` | Required. |
| **Report** | `kind` | Radio buttons; default Status Report. |
| Question | `question` | Shown and required for Question. |
| (estimate box) | `preview` | Recomputed on each change. |
| AI Ready | `ai_ready` | Hidden. |
| **Write the Report** | `action_run` | Shortcut Alt+Q (Ctrl+Q on macOS). |
| **Cancel** | | Shortcut Alt+X (Ctrl+X on macOS). |

# Appendix C Status Reference

## C.1 Report state

<!-- widths: 20,80 -->
| State | Meaning |
|---|---|
| Draft | Only for the instant a report is being written. If writing fails, everything is rolled back, so no Draft report is left behind. |
| Done | Facts and sections are stored. Every report you see is Done; the state is not shown on screen. |

## C.2 Usage status

<!-- widths: 20,15,65 -->
| Status | Colour | Meaning |
|---|---|---|
| **Answered** | Green | The provider answered. |
| **Declined** | Orange | The model declined to answer the request. |
| **Error** | Red | The call failed: key, network, provider error, cut-off or unreadable answer. The entry's Error field explains. |
| **Over Budget** | Orange | Refused before it was sent, because it could go over a budget. |

## C.3 Indicators on a report

<!-- widths: 30,70 -->
| Indicator | Meaning |
|---|---|
| Chance tile in red | Chance below 50 %. |
| Chance tile in green | Chance of 80 % or more. |
| Alert in red | High-severity alert. |
| **Written by AI** off | Written from the figures by templates; cost 0. |

# Appendix D Document Names and Sequences

The AI Planner uses no numbering sequence. Names follow these patterns.

<!-- widths: 28,72 -->
| Item | Pattern and example |
|---|---|
| Report name | "‹Kind› – ‹Project› – ‹YYYY-MM-DD›", with en dashes, the kind in the asking user's language and the date of the day it was first written. Example: *Risk Analysis – Riverside Office Tower – 2026-10-01*. **Write Again** keeps the name. |
| PDF file | `AI Report.pdf` |
| Excel file | The report name without characters other than letters, digits, hyphens, underscores and spaces, spaces turned to underscores, and `.xlsx`. Example: `Risk_Analysis__Riverside_Office_Tower__2026-10-01.xlsx`. |
| Markdown file | As Excel, with `.md`. |
| Budget name | "‹Company›" or "‹Company› – ‹User›". |
| Model display name | "‹Name› (‹Provider›)", for example *Claude Opus 5.5 (Claude)*. |
| Task and person references | `T‹task id›` and `R‹resource id›`, shown on screen as name chips. |
| Usage Feature values | `tk_gantt_neo_ai.report` (reports and Write Again), `tk_gantt_neo_ai.chat` (follow-ups), `tk_ai_core.test` (Test Connection). |
| Prompt codes | `tk_gantt_neo_ai.report`, `tk_gantt_neo_ai.chat`. |

# Appendix E Changes from the Previous Documentation

Version 1.0 of this content was part of the combined Gantt Master User Guide (`docs/USER_GUIDE.md`, sections 14–15), with a short summary in the module's `README.md`. The following points were wrong, incomplete or missing there and are corrected in this manual.

<!-- widths: 32,68 -->
| Topic | Correction |
|---|---|
| Menu location | The guide's overview said the add-ons add "Schedule → Import & Export and AI Reports". **AI Reports** is a top-level item of the Gantt Master app, between **Schedule** and **Change Log** (section 13.1). |
| Merge of TechKhedut AI Core | Neither document explained what happens to a database that had `tk_ai_core` installed. The upgrade keeps all providers, keys, prices, prompts, budgets, usage and conversations (section 4.2). |
| Environment variables | The guide omitted `ODOO_AI_CHATGPT_TOKEN` and `ODOO_AI_GEMINI_TOKEN`; the README also omitted `GOOGLE_API_KEY`. Neither said that **Key Stored Here** never falls back to the environment, or that **Odoo AI Settings** for Claude reads the environment only (section 5.3). |
| Installation | Missing: Claude is set to **Server Environment** automatically when `ANTHROPIC_API_KEY` is set; with Enterprise AI keys, OpenAI (Odoo AI) or Gemini (Odoo AI) providers are created and used first because Claude has no key; providers are created only when none exist (section 4.1). |
| Test Connection | Missing: the test is a real call that counts against the budget and is logged as `tk_ai_core.test` (section 5.3). |
| Models and prices | The price table lacked the Model IDs, context windows and maximum outputs. Missing: an OpenAI-compatible provider has no preset model and is "not ready" until a model line is added (section 5.4). |
| Prompts | The two prompts and their **Max Output Tokens** (16,000 and 8,000) were not named, nor that the lower of prompt and model wins (chapter 6). |
| Limits | Not documented: there is no temperature; the limits are Max Output Tokens, Timeout (s), six tool rounds, 20,000 characters per tool result and 20 conversation messages (section 5.5). |
| Monte Carlo | Missing: the 20-second time cap; with a task-deadline target, P50/P80/P95 are still project finishes; a dependency loop gives no risk figures; there is no P90 (chapter 12). The README described the target as "the deadline (else the baseline finish)"; the order is the latest open-task deadline, then the project end date, then the baseline finish. |
| Delay Narrative | Missing: at most 5,000 Change Log entries are read, shifts below 0.01 working day are ignored and the 60 largest are kept (chapter 15). |
| Write Again | The guide said only that the conversation is kept. **Write Again** also replaces the report's cost and tokens with those of the new run, and the name keeps its original date (section 14.3). |
| Exports | The guide did not say that Viewers cannot export Excel or Markdown: they get "Sorry, you are not allowed to access this document." for Excel and Markdown (section 17.1). The PDF is also in the **Print** menu. |
| Template fallback | Missing: Status Report and Risk Analysis templates are identical; a Question report without a provider does not answer the question (sections 9.3 and 10.4). |
| Roles | Missing: a Settings administrator column for providers, prompts and budgets; Gantt Master Administrators do not see reports of private projects they do not follow (chapter 2). |
| Messages | The error table lacked the generic "‹provider›: ‹message›", the "declined … : ‹reason›" variant, **Timeout (s)** as a fix for time-outs, the access messages and the two constraint messages. Chapter 18 lists every message. |
| Privacy | Neither document said what is sent to the provider, in particular the names of over-allocated people and, in Delay Narratives, the names of users who changed dates (chapter 8). |
| README entry points | The README did not mention the Gantt Master ▸ AI Reports menu or the **AI Reports** smart button on the project (sections 9.1 and 13.1). |

> **Note:** The design document `tk_gantt_neo_architecture.md` still describes TechKhedut AI Core as a separate module. It is a historical design record, not user documentation; follow this manual.
