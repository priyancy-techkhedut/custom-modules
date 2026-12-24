# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, models


class TkIsoParentAccessMixin(models.AbstractModel):
    """A line may be created, changed or deleted only by a user who may write its parent record.

    Odoo 19 record rules cannot ask whether the parent is writable (only whether it is readable), so the
    model-level rights say who may edit lines and this mixin adds the parent check on every write.
    ``_iso_parent_access`` names the many2one fields whose record must be writable.
    """
    _name = "tk.iso.parent.access.mixin"
    _description = "ISO Parent Write Access"

    _iso_parent_access = ()

    def _iso_check_parent_access(self, extra=None):
        if self.env.su:
            return
        for name in self._iso_parent_access:
            parents = self.mapped(name)
            if extra and extra.get(name):
                parents |= parents.browse(extra[name])
            parents.exists().check_access("write")

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            for name in self._iso_parent_access:
                ids = {vals[name] for vals in vals_list if isinstance(vals.get(name), int)}
                if ids:
                    self.env[self._fields[name].comodel_name].browse(ids).exists().check_access("write")
        return super().create(vals_list)

    def write(self, vals):
        self._iso_check_parent_access({name: vals[name] for name in self._iso_parent_access if name in vals})
        return super().write(vals)

    def unlink(self):
        self._iso_check_parent_access()
        return super().unlink()
