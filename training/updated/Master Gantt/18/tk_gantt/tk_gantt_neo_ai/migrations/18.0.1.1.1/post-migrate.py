# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""18.0.1.1.1: the app is called Gantt Master. The shipped prompts are noupdate data (customers tune
them): rename the product in them, the rest of a customer's wording stays."""
from odoo.addons.tk_gantt_neo.upgrade import rename_product


def migrate(cr, version):
    rename_product(cr, 'tk_gantt_neo_ai', 'tk.ai.prompt', ['name', 'system', 'template', 'description'])
