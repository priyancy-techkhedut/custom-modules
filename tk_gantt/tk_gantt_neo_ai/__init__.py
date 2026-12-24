# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import os

from . import models
from . import wizard


def post_init_hook(env):
    """A Claude provider ready for its key; a monthly budget for every company."""
    Provider = env['tk.ai.provider']
    if not Provider.with_context(active_test=False).search_count([]):
        Provider.create({'name': 'Claude', 'kind': 'anthropic', 'sequence': 10,
                         'key_source': 'env' if os.environ.get('ANTHROPIC_API_KEY') else 'own'})
    Budget = env['tk.ai.budget']
    for company in env['res.company'].search([]):
        if not Budget.with_context(active_test=False).search_count([('company_id', '=', company.id),
                                                                    ('user_id', '=', False)]):
            Budget.create({'company_id': company.id, 'monthly_limit': 25.0})
