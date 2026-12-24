# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
# The Control Room's views, one file each (overview.py, front_desk.py, revenue.py…): every module of this folder is
# loaded, so a new branch is a new file here and nothing else to edit.
import importlib
import pkgutil

for _module in sorted(pkgutil.iter_modules(__path__), key=lambda module: module.name):
    importlib.import_module(f'{__name__}.{_module.name}')
