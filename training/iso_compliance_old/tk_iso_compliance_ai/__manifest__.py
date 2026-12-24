# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - AI Agents",
    'summary': """AI agents that draft and suggest for the ISO team, read-only MCP tools, a monthly budget per agent""",
    'description': """
     - Eight agents: NCR triage, RCA coach, checklist builder, document reviewer, complaint responder, management
       review drafter, transition analyst and evidence finder; each opens from its record.
     - Agents never change ISO records: they leave suggestions (a value, a draft text or a note) that a person accepts
       or rejects. Accepting writes as that person, through the usual checks, locks and signatures.
     - Every AI tool runs as the user who asked; the sealed trail records the agent (or the MCP tool) beside them.
     - Read-only MCP tools for ISO readers: readiness, open nonconformities and actions, documents due, next audits.
     - Requests are counted per agent and month, with a monthly budget per agent.
     - Opt-in: AI uses Odoo credits. Install it yourself (it needs the AI apps of Odoo Enterprise).
    """,
    'category': 'Supply Chain/Quality',
    'version': '20.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'ai_agentic', 'ai_mcp'],
    'data': [
        'security/ir.access.csv',
        'data/ai_tool_data.xml',
        'data/ai_skill_data.xml',
        'data/ai_agent_data.xml',
        'views/iso_ai_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
    'currency': 'USD',
}
