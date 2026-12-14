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
    (re.compile(r"\b(get|set)_str\("), (".py", ".xml"), "Odoo 18 has no typed get_str/set_str accessors: use get_param/set_param"),
    (re.compile(r"context(\.get\(|\[)\s*['\"](iso_|tk_iso)"), (".py",),
     "never trust the context for ISO decisions: use permits (F1)"),
    (re.compile(r"models\.(Constraint|UniqueIndex|Index)\("), (".py",), "Odoo 18 has no models.Constraint/Index: use _sql_constraints and create_indexes"),
    (re.compile(r"\bdata-icon=|class=\"[^\"]*\boi-(?!fw\b|filled\b|[2-5]x\b|lg\b|large\b)[a-z_]+"), (".xml", ".js", ".html"),
     "Odoo 18 draws icons with Font Awesome (class=\"fa fa-name\"), not data-icon"),
    (re.compile(r"\b(proxy|signal|useProps)\b.*@odoo/owl|@odoo/owl.*\b(proxy|signal|useProps)\b"), (".js",),
     "Odoo 18 runs Owl 2: use useState / static props / useRef"),
    (re.compile(r"(?<![\w.])this\.(?=[A-Za-z_])"), (".xml",),
     "an Owl 2 template reads the component without a this. prefix"),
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

    def test_python_and_manifest_headers(self):
        missing = [str(path.relative_to(APP_DIR)) for path in _files((".py",))
                   if "Part of TechKhedut" not in path.read_text(encoding="utf-8")[:300]]
        self.assertFalse(missing, "TechKhedut copyright header missing:\n" + "\n".join(missing))
