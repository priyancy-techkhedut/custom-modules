# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Gantt Master – AI Planner | TechKhedut",
    'summary': """AI reports on your Gantt Master projects that never invent a number: status, schedule risk from
    Monte Carlo runs on the real plan, delay narratives, what-if questions answered by the scheduler.""",
    'description': """
        Gantt Master – AI Planner
        =========================
        
        * Status reports, risk analyses, delay narratives for claims, and your own questions
        * Every figure is computed by Gantt Master (KPIs, float, critical path, baseline variance, earned value);
          the model only writes. Tasks and people are cited as links; a reference it invents is removed
        * Schedule risk: hundreds of runs of the real network with the remaining work varying, P50 / P80
          finishes, the chance of the deadline, the tasks that drive it
        * What-if: the AI calls the scheduler ("two more people on the structural works?") and reports the
          recomputed finish, nothing saved
        * Follow-up questions on every report; exports to PDF, Excel and Markdown
        * Your AI provider: Anthropic (Claude), OpenAI, Google (Gemini) or any OpenAI-compatible endpoint
          (OpenRouter, Ollama, vLLM); the key stored here or read from the server environment
        * Cost under control: model prices, the estimate before each report, monthly budgets per company and
          per user, a usage log of every call; prompts are records you can edit
        * No AI provider yet? Reports are written from the figures by templates, at no cost
        """,
    'category': 'Services/Project',
    'version': '18.0.1.1.1',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'depends': ['tk_gantt_neo'],
    'data': [
        'security/ir.model.access.csv',
        'security/tk_ai_security.xml',
        'security/tk_gantt_ai_security.xml',
        'views/tk_ai_provider_views.xml',
        'views/tk_ai_prompt_views.xml',
        'views/tk_ai_budget_views.xml',
        'views/tk_ai_usage_views.xml',
        'views/menu_views.xml',
        'data/tk_ai_prompt_data.xml',
        'views/tk_gantt_ai_templates.xml',
        'views/tk_gantt_ai_report_views.xml',
        'report/tk_gantt_ai_report_templates.xml',
    ],
    'demo': [
        'demo/tk_gantt_ai_demo.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_gantt_neo_ai/static/src/**/*.js',
            'tk_gantt_neo_ai/static/src/**/*.xml',
            'tk_gantt_neo_ai/static/src/**/*.scss',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'images': ['static/description/banner.png'],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
    'price': 79,
    'currency': 'USD',
}
