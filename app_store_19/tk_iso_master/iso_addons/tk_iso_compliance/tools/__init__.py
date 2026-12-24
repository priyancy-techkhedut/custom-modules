# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.


def notify(message, kind="success"):
    """A button's answer: a toast, then the view reloads so it shows what the button did."""
    return {"type": "ir.actions.client", "tag": "display_notification",
            "params": {"message": message, "type": kind, "next": {"type": "ir.actions.client", "tag": "soft_reload"}}}
