# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Odoo 20: access rights and record rules are one model, ir.access (security/ir.access.csv).

Odoo's upgrade service converts the ir_model_access / ir_rule rows of a database coming from 19; the
module's XML ids still point at the deleted models, so they go before the module loads its new file."""


def migrate(cr, version):
    # Odoo 20's AI app has no OpenAI / Gemini key to reuse: such providers read the server's variables
    cr.execute("UPDATE tk_ai_provider SET key_source = 'env' WHERE key_source = 'odoo'")
    cr.execute("DELETE FROM ir_model_data WHERE module = %s AND model IN ('ir.model.access', 'ir.rule')",
               ['tk_gantt_neo_ai'])
