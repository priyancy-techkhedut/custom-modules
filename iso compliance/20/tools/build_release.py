#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Build the App Store package: release/20/tk_iso_compliance_master/iso_addons/ gets a clean copy of the ISO modules
that are sold (no tests, no caches), each with the LICENSE. Only the package carries the price, so the copies lose
theirs. Run it again after every fix; it replaces iso_addons/ as a whole (the package's own files are never touched).

    python3 tools/build_release.py
"""
import ast
import glob
import os
import re
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE = os.path.join(REPO, 'release', '20', 'tk_iso_compliance_master')
TARGET = os.path.join(PACKAGE, 'iso_addons')
# sold in the bundle (tk_iso_compliance_ai is not sold; test_tk_iso_compliance is test-only)
MODULES = [
    'tk_iso_compliance',
    # Community connections
    'tk_iso_compliance_product',
    'tk_iso_compliance_sale_purchase',
    'tk_iso_compliance_stock',
    'tk_iso_compliance_mrp',
    'tk_iso_compliance_hr',
    'tk_iso_compliance_maintenance',
    'tk_iso_compliance_survey',
    'tk_iso_compliance_website',
    'tk_iso_compliance_spreadsheet',
    # Enterprise connections
    'tk_iso_compliance_quality',
    'tk_iso_compliance_helpdesk',
    'tk_iso_compliance_documents',
    'tk_iso_compliance_knowledge',
    'tk_iso_compliance_sign',
    'tk_iso_compliance_planning',
    'tk_iso_compliance_gantt',
    'tk_iso_compliance_esg',
]
SKIP_NAMES = {'__pycache__', '.DS_Store', '.pytest_cache', '.ruff_cache', 'tests', 'migrations'}
SKIP_SUFFIXES = ('.pyc', '.pyo', '.orig', '.rej', '.bak', '~', '.swp')
PRICE = re.compile(r"\n[ \t]*['\"](price|currency)['\"]: [^\n]*,")


def _ignore(folder, names):
    return {n for n in names if n in SKIP_NAMES or n.endswith(SKIP_SUFFIXES)}


def check(module):
    path = os.path.join(TARGET, module)
    manifest = ast.literal_eval(open(os.path.join(path, '__manifest__.py')).read())
    problems = []
    for key in ('data', 'demo'):
        for name in manifest.get(key, []):
            if not os.path.isfile(os.path.join(path, name)):
                problems.append(f"{module}: {key} file missing: {name}")
    for bundle, items in manifest.get('assets', {}).items():
        if 'tests' in bundle:
            problems.append(f"{module}: test assets left in {bundle}")
        for item in items:
            pattern = item[-1] if isinstance(item, (list, tuple)) else item
            if pattern.startswith(module + '/') and not glob.glob(os.path.join(TARGET, pattern), recursive=True):
                problems.append(f"{module}: {bundle}: nothing matches {pattern}")
    for name in manifest.get('images', []):
        if not os.path.isfile(os.path.join(path, name)):
            problems.append(f"{module}: image missing: {name}")
    if manifest.get('license') != 'OPL-1':
        problems.append(f"{module}: licence is not OPL-1")
    if 'price' in manifest:
        problems.append(f"{module}: has a price (only the package is sold)")
    for dep in manifest.get('depends', []):
        if dep.startswith('tk_iso') and dep not in MODULES:
            problems.append(f"{module}: depends on {dep}, which is not in the bundle")
    for folder, dirs, files in os.walk(path):
        if {'tests', 'migrations', '__pycache__'} & set(dirs) or any(f.endswith(SKIP_SUFFIXES) for f in files):
            problems.append(f"{module}: {os.path.relpath(folder, TARGET)} holds tests, migrations or caches")
    return problems


def main():
    licence = os.path.join(PACKAGE, 'LICENSE')
    if os.path.isdir(TARGET):
        shutil.rmtree(TARGET)
    os.makedirs(TARGET)
    problems = []
    for module in MODULES:
        shutil.copytree(os.path.join(REPO, module), os.path.join(TARGET, module), ignore=_ignore)
        shutil.copy2(licence, os.path.join(TARGET, module, 'LICENSE'))
        manifest = os.path.join(TARGET, module, '__manifest__.py')
        text = PRICE.sub('', open(manifest).read())
        open(manifest, 'w').write(text)
        problems += check(module)
    for line in problems:
        print('PROBLEM', line)
    size = sum(os.path.getsize(os.path.join(f, n)) for f, _d, ns in os.walk(PACKAGE) for n in ns)
    print(f"{len(MODULES)} modules in {os.path.relpath(TARGET, REPO)}, {size / 1e6:.1f} MB in the package")
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
