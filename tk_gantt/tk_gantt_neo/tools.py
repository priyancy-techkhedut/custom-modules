# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Odoo 18 has no models.UniqueIndex: partial unique indexes are created in init()."""
from odoo.tools import SQL
from odoo.tools.sql import index_exists


def create_unique_index_where(cr, indexname, tablename, expressions, where=''):
    """CREATE UNIQUE INDEX ... (expressions) [WHERE where], unless the index exists."""
    if index_exists(cr, indexname):
        return
    cr.execute(SQL(
        "CREATE UNIQUE INDEX %s ON %s (%s)%s",
        SQL.identifier(indexname),
        SQL.identifier(tablename),
        SQL(expressions),
        SQL(" WHERE %s", SQL(where)) if where else SQL(),
    ))
