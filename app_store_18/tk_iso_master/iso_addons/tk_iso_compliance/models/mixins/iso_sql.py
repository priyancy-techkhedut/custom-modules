# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.


def create_indexes(cr, table, indexes):
    """Create the (name, definition, unique) indexes of a table unless they exist.

    Odoo 18 declares only plain table constraints; partial and plain indexes are created here, by name,
    ``<table>_<name>``, with the definition after the table name, e.g. ``(company_id) WHERE active``.
    """
    for name, definition, unique in indexes:
        index_name = f"{table}_{name}"
        cr.execute("SELECT 1 FROM pg_indexes WHERE schemaname = current_schema() AND indexname = %s", [index_name])
        if not cr.fetchone():
            cr.execute(f'CREATE {"UNIQUE " if unique else ""}INDEX "{index_name}" ON "{table}" {definition}')
