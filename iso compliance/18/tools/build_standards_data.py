# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Generate the standards data of tk_iso_compliance (data/standards/iso_9001, iso_14001, iso_45001; D88).

Edit tools/standards_content.py, then run from dev-apps/iso_compliance:

    python3 tools/build_standards_data.py

Writes each add-on's manifest and data/*.xml. Demo files are hand-written and left untouched.
"""
from pathlib import Path
from xml.sax.saxutils import escape

from standards_content import HS_CLAUSES, STANDARDS

APP_DIR = Path(__file__).resolve().parents[1]
DOC = {"-": "none", "M": "maintain", "R": "retain"}
HEADER = """# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""


def sort_key(number):
    return tuple(int(part) for part in number.split("."))


def parent_number(number):
    return number.rsplit(".", 1)[0] if "." in number else None


def hs_ref(number, code):
    if code == "9001" and number.startswith("8.") and number.split(".")[1] != "1":
        return None
    parts = number.split(".")
    if len(parts) >= 2 and ".".join(parts[:2]) in HS_CLAUSES:
        return ".".join(parts[:2])
    return None


def xid(*parts):
    return "_".join(str(part).replace(".", "_") for part in parts)


def edition_clauses(edition):
    if "base" not in edition:
        return list(edition["clauses"])
    clauses = {number: (title, doc, guidance) for number, title, doc, guidance in edition["base"]}
    for number, values in edition["changes"].items():
        clauses[number] = values
    return [(number, *clauses[number]) for number in sorted(clauses, key=sort_key)]


def clause_records(code, year, clauses):
    edition = xid("edition_iso", code, year)
    lines = []
    for sequence, (number, title, doc, guidance) in enumerate(clauses, 1):
        record = xid("clause", code, year, number)
        parent = parent_number(number)
        lines.append(f'        <record id="{record}" model="tk.iso.clause">')
        lines.append(f'            <field name="edition_id" ref="{edition}"/>')
        lines.append(f'            <field name="number">{number}</field>')
        lines.append(f'            <field name="title">{escape(title)}</field>')
        if parent:
            lines.append(f'            <field name="parent_id" ref="{xid("clause", code, year, parent)}"/>')
        ref = hs_ref(number, code)
        if ref:
            lines.append(f'            <field name="hs_ref">{ref}</field>')
        lines.append(f'            <field name="documented_info">{DOC[doc]}</field>')
        lines.append(f'            <field name="sequence">{sequence}</field>')
        if guidance:
            lines.append(f'            <field name="guidance" type="html"><p>{escape(guidance)}</p></field>')
        lines.append("        </record>")
    return lines


def crosswalk_records(code, edition, clauses_by_year):
    old_year, new_year = edition["crosswalk_from"], edition["year"]
    old_numbers = {number for number, *_rest in clauses_by_year[old_year]}
    new_clauses = clauses_by_year[new_year]
    explicit = edition["crosswalk"]
    explicit_to = {to for _from, to, _rel, _note in explicit if to}
    explicit_from = {frm for frm, _to, _rel, _note in explicit if frm}
    rows = []
    for number, _title, _doc, _guidance in new_clauses:
        if number in explicit_to:
            continue
        if number in old_numbers and number not in explicit_from:
            rows.append((number, number, "same", ""))
    rows.extend(explicit)
    lines = []
    for frm, to, relation, note in sorted(rows, key=lambda row: (sort_key(row[1] or row[0]), sort_key(row[0] or "0"))):
        record = xid("map", code, new_year, to or "none", "from", frm or "none")
        lines.append(f'        <record id="{record}" model="tk.iso.clause.map">')
        if frm:
            lines.append(f'            <field name="from_clause_id" ref="{xid("clause", code, old_year, frm)}"/>')
        if to:
            lines.append(f'            <field name="to_clause_id" ref="{xid("clause", code, new_year, to)}"/>')
        lines.append(f'            <field name="relation">{relation}</field>')
        if note:
            lines.append(f'            <field name="note">{escape(note)}</field>')
        lines.append("        </record>")
    return lines


def checklist_records(code, year, clauses, title):
    """One audit checklist per edition: a question for each clause with guidance (what an auditor looks for)."""
    checklist = xid("checklist_iso", code, year)
    lines = [
        f'        <record id="{checklist}" model="tk.iso.audit.checklist">',
        f'            <field name="name">{escape(f"ISO {code}:{year} system audit")}</field>',
        f'            <field name="edition_id" ref="{xid("edition_iso", code, year)}"/>',
        "        </record>",
    ]
    for sequence, (number, _title, _doc, guidance) in enumerate(clauses, 1):
        if not guidance:
            continue
        lines.append(f'        <record id="{xid("question", code, year, number)}" model="tk.iso.audit.checklist.question">')
        lines.append(f'            <field name="checklist_id" ref="{checklist}"/>')
        lines.append(f'            <field name="clause_id" ref="{xid("clause", code, year, number)}"/>')
        lines.append(f'            <field name="sequence">{sequence}</field>')
        lines.append(f'            <field name="question">{escape(guidance)}</field>')
        lines.append("        </record>")
    return lines


def xml_file(lines, comment):
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        "<odoo>",
        f"    <!-- {comment} Generated by tools/build_standards_data.py: edit tools/standards_content.py instead. -->",
        "    <data>",
        *lines,
        "    </data>",
        "</odoo>",
        "",
    ])


def build(code, spec):
    module = f"iso_{code}"
    root = APP_DIR / "tk_iso_compliance" / "data" / "standards" / module
    root.mkdir(parents=True, exist_ok=True)
    data_files = ["standard_data.xml"]

    standard = [
        f'        <record id="standard_iso_{code}" model="tk.iso.standard">',
        f'            <field name="code">{code}</field>',
        f'            <field name="name">{escape(spec["title"])}</field>',
        f'            <field name="family">{spec["family"]}</field>',
        f'            <field name="sequence">{spec["sequence"]}</field>',
        "        </record>",
    ]
    for edition in spec["editions"]:
        standard.append(f'        <record id="{xid("edition_iso", code, edition["year"])}" model="tk.iso.standard.edition">')
        standard.append(f'            <field name="standard_id" ref="standard_iso_{code}"/>')
        standard.append(f'            <field name="year">{edition["year"]}</field>')
        standard.append(f'            <field name="status">{edition["status"]}</field>')
        if edition.get("published"):
            standard.append(f'            <field name="published_on">{edition["published"]}</field>')
        if edition.get("transition_ends"):
            standard.append(f'            <field name="transition_ends_on">{edition["transition_ends"]}</field>')
        if edition.get("amendment"):
            standard.append(f'            <field name="amendment_note">{escape(edition["amendment"])}</field>')
        if edition.get("crosswalk_from"):
            standard.append(f'            <field name="supersedes_id" ref="{xid("edition_iso", code, edition["crosswalk_from"])}"/>')
        if edition.get("note"):
            standard.append(f'            <field name="note">{escape(edition["note"])}</field>')
        standard.append("        </record>")
    (root / "standard_data.xml").write_text(xml_file(standard, f"ISO {code}: standard and editions."))

    clauses_by_year = {}
    for edition in spec["editions"]:
        clauses = edition_clauses(edition)
        clauses_by_year[edition["year"]] = clauses
        if not clauses:
            continue
        name = f"clauses_{edition['year']}.xml"
        (root / name).write_text(xml_file(clause_records(code, edition["year"], clauses),
                                          f"ISO {code}:{edition['year']}: clause numbers, short titles, own-words guidance."))
        data_files.append(name)
    for edition in spec["editions"]:
        clauses = clauses_by_year[edition["year"]]
        if clauses:
            name = f"checklist_{edition['year']}.xml"
            (root / name).write_text(xml_file(checklist_records(code, edition["year"], clauses, spec["title"]),
                                              f"ISO {code}:{edition['year']}: audit checklist."))
            data_files.append(name)
    for edition in spec["editions"]:
        if edition.get("crosswalk_from") and clauses_by_year[edition["year"]]:
            name = f"crosswalk_{edition['crosswalk_from']}_{edition['year']}.xml"
            (root / name).write_text(xml_file(crosswalk_records(code, edition, clauses_by_year),
                                              f"ISO {code}: crosswalk {edition['crosswalk_from']} to {edition['year']}."))
            data_files.append(name)

    # a new file must also be listed in the core manifest's data, after the standards comment
    return module, sum(len(clauses) for clauses in clauses_by_year.values())


if __name__ == "__main__":
    for code, spec in STANDARDS.items():
        module, count = build(code, spec)
        print(f"{module}: {count} clauses")
