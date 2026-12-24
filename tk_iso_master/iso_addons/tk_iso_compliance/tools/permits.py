# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Server-only permits for elevated steps (design fix F1).

The client controls ``env.context`` completely: any JSON-RPC call can send any key. So no guard,
lock, signature or trail decision reads the context. Elevated steps run inside ``iso_permit``
instead: a ``ContextVar`` that only server code can set, scoped to exact records and to one
``with`` block. RPC can only deliver JSON, and each block resets the variable on exit, even on
an exception, so a permit never outlives the code that opened it or leaks to another request.
"""
from contextlib import contextmanager
from contextvars import ContextVar

_PERMITS = ContextVar("tk_iso_permits", default=())
_ACTOR = ContextVar("tk_iso_actor", default=None)

ACTOR_KINDS = [
    ("user", "User"),
    ("cron", "Scheduled action"),
    ("agent", "AI agent"),
    ("mcp", "MCP tool"),
    ("portal", "Portal"),
    ("public", "Public form"),
    ("system", "System"),
    ("share", "Evidence share"),
]


@contextmanager
def iso_permit(kind, records):
    """Allow ``kind`` on exactly ``records`` until the block ends.

    kind: "transition", "reopen", ("signed", meaning_code), "sign", "trail", "seal", "anchor",
    "settings", "dispose", "snapshot", "kpi_approve".
    An empty recordset permits the kind on its model as a whole (used to create rows).
    """
    token = _PERMITS.set(_PERMITS.get() + ((kind, records._name, frozenset(records.ids)),))
    try:
        yield
    finally:
        _PERMITS.reset(token)


def has_permit(kind, records):
    ids = set(records.ids)
    return any(
        permit_kind == kind and model == records._name and ids <= allowed
        for permit_kind, model, allowed in _PERMITS.get()
    )


@contextmanager
def iso_actor(kind, ref):
    """Record who really performs the writes in this block (agent, MCP tool, cron, portal...)."""
    token = _ACTOR.set((kind, str(ref)))
    try:
        yield
    finally:
        _ACTOR.reset(token)


def current_actor(env):
    return _ACTOR.get() or ("user", str(env.uid))
