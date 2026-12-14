# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Generate tk_iso_compliance_spreadsheet/data/files/iso_quality_dashboard.json.

The spreadsheet format (version, styles) is taken from one of Odoo's own dashboards so the file always matches the
installed Odoo; the charts read the ISO models directly (Odoo data source), filtered by one Period filter (this year by default: it
includes the current month, which Odoo's "last 12 months" leaves out).
Run from dev-apps/iso_compliance: python3 tools/build_spreadsheet_dashboards.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ODOO_TEMPLATE = os.path.join(HERE, "..", "..", "..", "addons", "spreadsheet_dashboard_hr_expense", "data", "files",
                             "expense_dashboard.json")
OUTPUT = os.path.join(HERE, "..", "tk_iso_compliance_spreadsheet", "data", "files", "iso_quality_dashboard.json")
PERIOD_FILTER = "5e3c2a1b-0d4f-4a6e-9b7c-2f1e8d9a0b11"
TITLE = {"fontSize": 21, "bold": True, "color": "#01666B"}

# (title, chart type, model, group by, measure, domain, date field)
CHARTS = [
    ("Nonconformities raised", "bar", "tk.iso.nonconformity", "detected_on:month", "__count", [], "detected_on"),
    ("Open NCRs by severity", "pie", "tk.iso.nonconformity", "severity", "__count",
     [["state", "not in", ["closed", "cancelled"]]], "detected_on"),
    ("CAPAs by status", "bar", "tk.iso.capa", "state", "__count", [["state", "!=", "cancelled"]],
     "create_date"),
    ("Customer complaints", "line", "tk.iso.complaint", "received_at:month", "__count", [], "received_at"),
    ("Audit findings by grade", "pie", "tk.iso.audit.finding", "grade", "__count", [], "create_date"),
    ("Cost of quality", "bar", "tk.iso.cost.entry", "category", "amount", [], "date"),
]


def chart(index, title, kind, model, group_by, measure, domain, date_field):
    chart_id = f"tk-iso-chart-{index}"
    figure_id = f"tk-iso-figure-{index}"
    definition = {
        "title": {"text": ""}, "legendPosition": "top" if kind == "pie" else "none", "type": kind, "humanize": True,
        "dataSource": {
            "type": "odoo",
            "metaData": {"groupBy": [group_by], "measure": measure, "order": None, "resModel": model, "mode": kind,
                         "cumulatedStart": False},
            "searchParams": {"comparison": None, "context": {}, "domain": domain, "groupBy": [group_by],
                             "orderBy": []},
        },
        "dataSetStyles": {},
    }
    if kind in ("bar", "line"):
        definition.update(stacked=False)
    if kind == "bar":
        definition.update(horizontal=False)
    if kind == "line":
        definition.update(fillArea=True)
    column, row = index % 2, index // 2
    return {
        "id": figure_id, "col": 0, "row": 0, "offset": {"x": column * 505, "y": row * 440},
        "width": 495, "height": 427, "tag": "carousel",
        "data": {
            "chartDefinitions": {chart_id: definition},
            "title": {"text": title, **TITLE},
            "items": [{"type": "chart", "chartId": chart_id}],
            "fieldMatching": {chart_id: {PERIOD_FILTER: {"chain": date_field, "type": "date"}}},
        },
    }


def main():
    template = json.load(open(ODOO_TEMPLATE))
    sheet = dict(template["sheets"][0])
    sheet.update({
        "id": "tk-iso-sheet-dashboard", "name": "Dashboard", "cells": {}, "merges": [], "styles": {}, "formats": {},
        "borders": {}, "conditionalFormats": [], "dataValidationRules": [], "tables": [], "headerGroups": {},
        "comments": {}, "figures": [chart(index, *spec) for index, spec in enumerate(CHARTS)],
    })
    document = {
        **{key: template[key] for key in ("version", "styles", "formats", "borders", "settings",
                                          "customTableStyles") if key in template},
        "sheets": [sheet], "revisionId": "START_REVISION", "uniqueFigureIds": True, "pivots": {}, "pivotNextId": 1,
        "namedRanges": [], "lists": {}, "listNextId": 1, "odooLinkReferences": {},
        "globalFilters": [{"id": PERIOD_FILTER, "type": "date", "label": "Period", "defaultValue": "this_year"}],
    }
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w") as output:
        json.dump(document, output, indent=1, ensure_ascii=False)
    print(f"{OUTPUT}: {len(CHARTS)} charts")


if __name__ == "__main__":
    main()
