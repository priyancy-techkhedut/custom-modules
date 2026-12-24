# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from .access_matrix import ACCESS_MATRIX
from .common import IsoAccessMatrixMixin, IsoCommon


@tagged("post_install", "-at_install")
class TestAccessMatrix(IsoAccessMatrixMixin, IsoCommon):

    def test_every_model_is_in_the_matrix(self):
        self.check_every_model_is_in_the_matrix(ACCESS_MATRIX, "tk_iso_compliance")

    def test_access_matches_the_matrix(self):
        self.check_access_matches_the_matrix(ACCESS_MATRIX)

    def test_plain_employees_have_no_access(self):
        self.check_plain_employees_have_no_access(ACCESS_MATRIX)
