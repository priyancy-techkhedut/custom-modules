# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.


def uninstall_hook(env):
    """Remove the Quality section: Odoo keeps a section another module created (its delete guard lifts only while
    Dashboards itself is uninstalled). A section people put their own dashboards in stays, as theirs."""
    group = env.ref("tk_iso_compliance_spreadsheet.spreadsheet_dashboard_group_tk_iso", raise_if_not_found=False)
    if not group:
        return
    Data = env["ir.model.data"]
    ours = env["spreadsheet.dashboard"].browse(Data.search([
        ("module", "=", "tk_iso_compliance_spreadsheet"), ("model", "=", "spreadsheet.dashboard")]).mapped("res_id"))
    Data.search([("model", "=", group._name), ("res_id", "=", group.id)]).unlink()
    if not group.dashboard_ids - ours:
        ours.unlink()
        group.unlink()
