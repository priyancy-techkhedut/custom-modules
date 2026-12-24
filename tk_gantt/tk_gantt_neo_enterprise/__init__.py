# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import logging

from odoo.tools import SQL

from . import models

_logger = logging.getLogger(__name__)


def pre_init_hook(env):
    """Move Gantt Master dates into the Enterprise planned dates (ADR-001).

    Runs before tk_start / tk_end become related fields, while their columns
    still hold our values. The old deadlines are kept in tk_deadline first.
    Rows that would break Enterprise's "start before end" check are left as
    they are and reported.
    """
    cr = env.cr
    # plans made in the Enterprise Gantt before Gantt Master are kept as they are:
    # manually scheduled, so the scheduler never moves them on its own
    cr.execute("""
        UPDATE project_task SET tk_schedule_mode = 'manual'
         WHERE planned_date_begin IS NOT NULL AND tk_start IS NULL
    """)
    cr.execute("ALTER TABLE project_task ADD COLUMN IF NOT EXISTS tk_deadline timestamp without time zone")
    cr.execute("UPDATE project_task SET tk_deadline = date_deadline WHERE date_deadline IS NOT NULL AND tk_deadline IS NULL")
    cr.execute(SQL("""
        UPDATE project_task task
           SET planned_date_begin = moved.new_begin, date_deadline = moved.new_end
          FROM (SELECT id,
                       COALESCE(tk_start, planned_date_begin) AS new_begin,
                       COALESCE(tk_end, date_deadline) AS new_end
                  FROM project_task
                 WHERE tk_start IS NOT NULL OR tk_end IS NOT NULL) moved
         WHERE task.id = moved.id
           AND (moved.new_begin IS NULL OR moved.new_end IS NULL OR moved.new_begin <= moved.new_end)
    """))
    moved = cr.rowcount
    cr.execute("""
        SELECT COUNT(*) FROM project_task
         WHERE (tk_start IS NOT NULL OR tk_end IS NOT NULL)
           AND COALESCE(tk_start, planned_date_begin) > COALESCE(tk_end, date_deadline)
    """)
    skipped = cr.fetchone()[0]
    _logger.info("Gantt Master Enterprise bridge: %s task dates moved, %s left (start after end).", moved, skipped)


def post_init_hook(env):
    """tk_start / tk_end now mirror the Enterprise fields: load them once."""
    env.cr.execute("UPDATE project_task SET tk_start = planned_date_begin, tk_end = date_deadline")
    env['project.task'].invalidate_model(['tk_start', 'tk_end'])
