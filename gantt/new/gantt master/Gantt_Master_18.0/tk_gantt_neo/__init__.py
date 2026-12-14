# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from . import models
from . import wizard


def post_init_hook(env):
    """Adopt what core Project already knows (ADR-002, ADR-003).

    Every existing "Blocked By" pair becomes a Finish-to-Start link, and every
    existing assignee becomes a 100 % assignment on their resource.
    """
    tasks = env['project.task'].with_context(active_test=False, tk_gantt_skip_log=True).search(
        [('project_id', '!=', False)])
    tasks._tk_sync_links_from_core()
    tasks._tk_sync_assignments_from_users()
