# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
def _tk_resort_post_init(env):
    """A first property for the main company, so units can be created right away.

    Skipped when properties exist already (demo data, or a reinstall that kept them).
    """
    Property = env['tk.resort.property'].with_context(active_test=False)
    if Property.search_count([('company_id', '=', env.company.id)]):
        return
    # no partner_id: create() makes the property's own address contact from the company's address
    Property.create({
        'name': env.company.name,
        'code': 'MAIN',
        'company_id': env.company.id,
    })

