# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Static checks of the plan's two architecture rules: the feature layers (section 3.2) and the
Community-only app (ADR-008). They read the source; no database work."""
import os
import re

from odoo.modules.module import get_manifest, get_module_path
from odoo.tests import BaseCase, tagged

MODULE = 'tk_resort'
# plan section 3.2: a folder may use only lower layers; folders of the same layer don't know each other
LAYERS = {
    'base': 0,
    'reservation': 1,
    'folio': 2,
    'frontdesk': 3, 'housekeeping': 3, 'maintenance': 3,
    'package': 4, 'pos': 4, 'activity': 4, 'spa': 4, 'event': 4,
    'distribution': 5, 'loyalty': 5, 'owner': 5,
    'insight': 6, 'guest_app': 6,
}
FEATURE_ROOTS = ('models', 'wizard', 'report', 'views', 'data', 'demo', 'controllers')
NAME_RE = re.compile(r"^\s*_name\s*=\s*['\"]([\w.]+)['\"]", re.MULTILINE)
# `_name = X` with `_inherit = [X, a mixin]` adds the mixin to X: it extends X, it does not define it
INHERIT_LIST_RE = re.compile(r"^\s*_inherit\s*=\s*\[([^\]]*)\]", re.MULTILINE)
QUOTED_RE = re.compile(r"['\"]([a-z_][a-z0-9_]*(?:\.[a-z0-9_]+)+)['\"]")
IMPORT_RE = re.compile(r"^\s*from\s+(?:odoo\.addons\.tk_resort\.models\.|\.\.)(\w+)", re.MULTILINE)
ENTERPRISE_VIEW_RE = re.compile(r"<(gantt|map|cohort|grid)[\s>]|view_mode[^\n]*\b(gantt|map|cohort|grid)\b")


def _module_dir():
    return get_module_path(MODULE)


def _files(root, extensions):
    for dirpath, _dirnames, filenames in os.walk(root):
        for filename in filenames:
            if filename.endswith(extensions):
                yield os.path.join(dirpath, filename)


def _read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


@tagged('post_install', '-at_install', 'tk_resort')
class TestLayering(BaseCase):

    def _features(self):
        """{folder: [files]} for every feature folder under the feature roots."""
        features = {}
        base = _module_dir()
        for root in FEATURE_ROOTS:
            path = os.path.join(base, root)
            if not os.path.isdir(path):
                continue
            for entry in os.listdir(path):
                folder = os.path.join(path, entry)
                if os.path.isdir(folder) and entry != '__pycache__':
                    features.setdefault(entry, []).extend(_files(folder, ('.py', '.xml', '.csv')))
        return features

    def test_every_feature_folder_has_a_layer(self):
        unknown = set(self._features()) - set(LAYERS)
        self.assertFalse(unknown, f"feature folders without a layer (add them to LAYERS and plan 3.2): {unknown}")

    def test_features_use_only_lower_layers(self):
        features = self._features()
        owner = {}  # model name -> feature folder that defines it
        for feature, files in features.items():
            for path in files:
                if path.endswith('.py') and f'{os.sep}models{os.sep}' in path:
                    text = _read(path)
                    extended = {name for names in INHERIT_LIST_RE.findall(text) for name in QUOTED_RE.findall(names)}
                    for name in set(NAME_RE.findall(text)) - extended:
                        owner[name] = feature
        problems = []
        for feature, files in features.items():
            layer = LAYERS.get(feature)
            if layer is None:
                continue
            for path in files:
                text = _read(path)
                used = set(IMPORT_RE.findall(text)) if path.endswith('.py') else set()
                used |= {owner[name] for name in QUOTED_RE.findall(text) if name in owner}
                for other in used - {feature}:
                    if other in LAYERS and LAYERS[other] >= layer:
                        problems.append(f"{os.path.relpath(path, _module_dir())}: {feature} (layer {layer}) uses "
                                        f"{other} (layer {LAYERS[other]})")
        self.assertFalse(problems, "layer violations, use a hook method of the lower layer instead:\n"
                         + "\n".join(sorted(problems)))


@tagged('post_install', '-at_install', 'tk_resort')
class TestCommunityClean(BaseCase):
    """ADR-008: tk_resort installs on Community; Enterprise features belong to tk_resort_enterprise."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        sections, current = {'modules': set(), 'models': set()}, None
        for line in _read(os.path.join(_module_dir(), 'tests', 'data', 'enterprise_names.txt')).splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if line.startswith('['):
                current = line.strip('[]')
            else:
                sections[current].add(line)
        cls.enterprise_modules, cls.enterprise_models = sections['modules'], sections['models']

    def test_list_is_loaded(self):
        self.assertGreater(len(self.enterprise_modules), 100)
        self.assertIn('planning.slot', self.enterprise_models)

    def test_no_enterprise_dependency(self):
        seen, todo, bad = set(), [MODULE], []
        while todo:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            manifest = get_manifest(name)
            if not manifest:
                continue
            if manifest.get('license') == 'OEEL-1' or name in self.enterprise_modules:
                bad.append(name)
            todo.extend(manifest.get('depends', []))
        self.assertFalse(bad, f"tk_resort depends (directly or not) on Enterprise modules: {sorted(bad)}")

    def test_no_enterprise_model_or_view_in_the_code(self):
        base = _module_dir()
        skip = {os.path.join(base, 'tests', 'data'), os.path.join(base, 'tests', 'test_architecture.py')}
        problems = []
        for path in _files(base, ('.py', '.xml', '.js', '.csv', '.scss')):
            if any(path.startswith(s) for s in skip):
                continue
            text = _read(path)
            rel = os.path.relpath(path, base)
            for name in set(QUOTED_RE.findall(text)) & self.enterprise_models:
                problems.append(f"{rel}: Enterprise model {name!r}")
            if path.endswith('.xml'):
                for match in ENTERPRISE_VIEW_RE.finditer(text):
                    problems.append(f"{rel}: Enterprise view type {match.group(1) or match.group(2)!r}")
        self.assertFalse(problems, "Enterprise code in the Community app (move it to tk_resort_enterprise):\n"
                         + "\n".join(sorted(problems)))
