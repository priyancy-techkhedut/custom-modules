# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The AI core (providers, prompts, budgets, usage) is part of the AI Planner now."""
from odoo.addons.tk_gantt_neo.upgrade import merge_modules


def migrate(cr, version):
    merge_modules(cr, ['tk_ai_core'], 'tk_gantt_neo_ai')
