# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Static rules for every add-on of this app (Definition of done)."""
import json
import re
from pathlib import Path

from odoo.modules.module import get_module_path
from odoo.tests import BaseCase, tagged

APP_DIR = Path(__file__).resolve().parents[2]          # dev-apps/iso_compliance
ADDONS = [path for path in APP_DIR.iterdir() if (path / "__manifest__.py").exists()]

RULES = [
    # (pattern, file suffixes, message)
    (re.compile(r"\bfa-[a-z]|class=\"fa\b|'fa\s"), (".xml", ".js", ".html"), "Font Awesome is gone in Odoo 20"),
    (re.compile(r"\bt-esc\b"), (".xml",), "t-esc renders nothing in Odoo 20: use t-out"),
    (re.compile(r"\b(get|set)_param\("), (".py", ".xml"), "use the typed get_str/set_str accessors"),
    (re.compile(r"context(\.get\(|\[)\s*['\"](iso_|tk_iso)"), (".py",),
     "never trust the context for ISO decisions: use permits (F1)"),
    (re.compile(r"\b_sql_constraints\b"), (".py",), "use models.Constraint / models.UniqueIndex"),
    (re.compile(r"ir\.model\.access|ir\.rule\b"), (".xml", ".csv"), "use ir.access"),
    (re.compile(r"<t[dh]\b[^>]*\st-out="), (".xml",),
     "an empty t-out drops its tag in Odoo 20 and shifts the row: use <td><t t-out=.../></td>"),
    (re.compile(r"class=\"[^\"]*\boi-(?!fw\b|filled\b|[2-5]x\b|lg\b|large\b)[a-z_]+"), (".xml", ".js", ".html"),
     "an Odoo 20 icon is named by data-icon=\"name\" on class=\"oi\", not by an oi-name class (it shows nothing)"),
    (re.compile(r"\st-[\w-]+=\"[^\"]*\b(parseInt|parseFloat|isNaN|JSON\.|Number\(|encodeURIComponent)"), (".xml",),
     "an Owl 3 template cannot call JavaScript globals (Math is allowed): move the call into a component method"),
]


def _files(suffixes):
    for addon in ADDONS:
        for path in addon.rglob("*"):
            if path.suffix in suffixes and "tests" not in path.parts and "__pycache__" not in path.parts:
                yield path


@tagged("post_install", "-at_install")
class TestStatic(BaseCase):

    def test_rules(self):
        offenders = []
        for pattern, suffixes, message in RULES:
            for path in _files(suffixes):
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if pattern.search(line):
                        offenders.append(f"{path.relative_to(APP_DIR)}:{number}: {message}")
        self.assertFalse(offenders, "\n".join(offenders))

    def test_owl_t_call_passes_attributes(self):
        # Owl 3 renders a t-call body only as its "0" slot: t-set inside it never reaches the called template
        body_t_set = re.compile(r'<t t-call="[^"]*"[^>/]*>\s*<t t-set=')
        # and Odoo exports the .translate attributes of components only (capitalised tags), never of a t-call
        lowercase_translate = re.compile(r"<[a-z][\w-]*\b[^>]*\s[\w-]+\.translate=")
        offenders = [str(path.relative_to(APP_DIR)) for path in _files((".xml",))
                     if "static" in path.parts and (body_t_set.search(path.read_text(encoding="utf-8"))
                                                    or lowercase_translate.search(path.read_text(encoding="utf-8")))]
        self.assertFalse(offenders, "Owl templates: pass values as attributes, and put .translate labels on a "
                                    "component, not a t-call:\n" + "\n".join(offenders))

    def test_icon_names_are_shipped(self):
        tooling = Path(get_module_path("web")) / "tooling" / "icons"
        if not tooling.exists():
            self.skipTest("Odoo icon lists not in this installation")
        shipped = set((tooling / "icons_wishlist.txt").read_text().split())
        config = json.loads((tooling / "odoo_ui_icons_config.json").read_text())
        shipped |= {name for name in json.dumps(config).replace('"', " ").split() if name.startswith("oi_")}
        patterns = [re.compile(r"(?:data-icon|\bicon)=\"([a-z0-9_-]+)\""),
                    re.compile(r'<field name="icon">([a-z0-9_-]+)</field>')]
        unknown = [f"{path.relative_to(APP_DIR)}: {name}"
                   for path in _files((".xml", ".html", ".js"))
                   for pattern in patterns
                   for name in pattern.findall(path.read_text(encoding="utf-8")) if name not in shipped]
        self.assertFalse(unknown, "icon names not shipped with Odoo 20:\n" + "\n".join(unknown))

    def test_python_and_manifest_headers(self):
        missing = [str(path.relative_to(APP_DIR)) for path in _files((".py",))
                   if "Part of TechKhedut" not in path.read_text(encoding="utf-8")[:300]]
        self.assertFalse(missing, "TechKhedut copyright header missing:\n" + "\n".join(missing))
