# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Hashing, value serialisation and the append-only guard shared by the integrity models."""
import datetime
import decimal
import hashlib
import json
import base64
import hashlib
from odoo import fields

GENESIS_HASH = "0" * 64
MAINTENANCE_SETTING = "tk_iso.trail_maintenance"


def _json_default(value):
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return str(value)
    raise TypeError(f"{type(value).__name__} is not JSON serializable")


def canonical_json(value):
    """Sorted keys, no whitespace, UTF-8: the same value gives the same text on any machine."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=_json_default)


def sha256_hex(data):
    """SHA-256 of text (as UTF-8) or of bytes, in hex."""
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def trail_value(field, value):
    """JSON-safe, stable form of a field value for the trail and for signature hashes."""
    if field.type == "many2one":
        return [value.id, value.display_name] if value else False
    if field.type in ("one2many", "many2many"):
        return sorted(value.ids)
    if field.type == "reference":
        return f"{value._name},{value.id}" if value else False
    if field.type in ("binary", "image"):
        return {"sha256": hashlib.sha256(base64.b64decode(value)).hexdigest()} if value else False
    if field.type == "date":
        return fields.Date.to_string(value) if value else False
    if field.type == "datetime":
        return fields.Datetime.to_string(value) if value else False
    if field.type == "html":
        return str(value) if value else False
    return value


def signature_value(field, value):
    """Like ``trail_value`` but without display names, which change when linked records are renamed."""
    if field.type == "many2one":
        return value.id or False
    return trail_value(field, value)


def install_append_only_guard(cr, table):
    """Make ``table`` append-only with row and TRUNCATE triggers (design fix F3).

    Called from the model's ``init()``, which runs on every install and every upgrade, unlike a
    ``post_init_hook``. Idempotent. The one UPDATE allowed is the sealer setting ``seal_id`` once
    on a trail entry with every other column unchanged. A migration that truly needs to touch
    these rows runs ``SET LOCAL tk_iso.trail_maintenance = 'on'`` after logging a maintenance event.
    """
    cr.execute(f"""
        CREATE OR REPLACE FUNCTION tk_iso_trail_guard() RETURNS trigger AS $$
        BEGIN
            IF current_setting('{MAINTENANCE_SETTING}', true) = 'on' THEN
                RETURN COALESCE(NEW, OLD);
            END IF;
            IF TG_OP = 'UPDATE' AND TG_TABLE_NAME = 'tk_iso_audit_log' THEN
                IF OLD.seal_id IS NULL AND NEW.seal_id IS NOT NULL
                   AND (to_jsonb(NEW) - 'seal_id') = (to_jsonb(OLD) - 'seal_id') THEN
                    RETURN NEW;
                END IF;
            END IF;
            RAISE EXCEPTION 'ISO trail table % is append-only (%)', TG_TABLE_NAME, TG_OP;
        END
        $$ LANGUAGE plpgsql
    """)
    cr.execute(f"""
        DROP TRIGGER IF EXISTS tk_iso_append_only_row ON {table};
        CREATE TRIGGER tk_iso_append_only_row BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION tk_iso_trail_guard();
        DROP TRIGGER IF EXISTS tk_iso_append_only_truncate ON {table};
        CREATE TRIGGER tk_iso_append_only_truncate BEFORE TRUNCATE ON {table}
            FOR EACH STATEMENT EXECUTE FUNCTION tk_iso_trail_guard();
    """)
