# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import logging
from collections import defaultdict

from odoo import Command, _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import SQL

_logger = logging.getLogger(__name__)

LINK_TYPES = [
    ('fs', 'Finish to Start'),
    ('ss', 'Start to Start'),
    ('ff', 'Finish to Finish'),
    ('sf', 'Start to Finish'),
]
LAG_UOM_SHORT = {'hour': 'h', 'day': 'd', 'week': 'w', 'percent': '%'}


def _find_loop(graph, roots):
    """A loop in {task: [successors]} as [a, b, ..., a], or None. Iterative depth-first search."""
    grey, black = 1, 2
    color = {}
    for root in list(roots) + list(graph):
        if color.get(root):
            continue
        color[root] = grey
        path, stack = [root], [iter(graph.get(root, ()))]
        while stack:
            for child in stack[-1]:
                state = color.get(child)
                if state == grey:
                    return path[path.index(child):] + [child]
                if not state:
                    color[child] = grey
                    path.append(child)
                    stack.append(iter(graph.get(child, ())))
                    break
            else:
                color[path.pop()] = black
                stack.pop()
    return None


class TkGanttLink(models.Model):
    _name = 'tk.gantt.link'
    _description = 'Gantt Dependency Link'
    _order = 'successor_task_id, predecessor_task_id, id'

    predecessor_task_id = fields.Many2one(
        'project.task', string='Predecessor', required=True, ondelete='cascade', index=True)
    successor_task_id = fields.Many2one(
        'project.task', string='Successor', required=True, ondelete='cascade', index=True)
    link_type = fields.Selection(LINK_TYPES, string='Type', default='fs', required=True)
    lag_value = fields.Float(string='Lag', help="Positive delays the successor, negative overlaps it (lead).")
    lag_uom = fields.Selection([
        ('hour', 'Hours'),
        ('day', 'Days'),
        ('week', 'Weeks'),
        ('percent', '% of Predecessor Duration'),
    ], string='Lag Unit', default='day', required=True)
    lag_calendar_mode = fields.Selection([
        ('working', 'Working Time'),
        ('elapsed', 'Elapsed Time'),
    ], string='Lag Counts', default='working', required=True)
    project_id = fields.Many2one(related='successor_task_id.project_id', store=True, index=True, string='Project')
    predecessor_project_id = fields.Many2one(
        related='predecessor_task_id.project_id', store=True, string='Predecessor Project')
    company_id = fields.Many2one(related='successor_task_id.company_id', store=True, index=True)
    is_cross_project = fields.Boolean(string='Cross-Project', compute='_compute_is_cross_project', store=True)
    is_driving = fields.Boolean(
        string='Driving', readonly=True, copy=False,
        help="This link decides the successor's early start (set by the scheduler).")

    _unique_pair = models.Constraint(
        'UNIQUE(predecessor_task_id, successor_task_id)',
        'These two tasks are already linked.',
    )
    _no_self_link = models.Constraint(
        'CHECK(predecessor_task_id != successor_task_id)',
        'A task cannot depend on itself.',
    )

    @api.depends('project_id', 'predecessor_project_id')
    def _compute_is_cross_project(self):
        for link in self:
            link.is_cross_project = bool(
                link.project_id and link.predecessor_project_id and link.project_id != link.predecessor_project_id)

    @api.depends('predecessor_task_id.name', 'successor_task_id.name', 'link_type', 'lag_value', 'lag_uom')
    def _compute_display_name(self):
        for link in self:
            label = (link.link_type or 'fs').upper()
            if link.lag_value:
                label += '%+g%s' % (link.lag_value, LAG_UOM_SHORT.get(link.lag_uom, ''))
            link.display_name = '%s → %s (%s)' % (
                link.predecessor_task_id.name or '?', link.successor_task_id.name or '?', label)

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------

    @api.constrains('predecessor_task_id', 'successor_task_id')
    def _check_tk_same_company(self):
        for link in self:
            pred_company = link.predecessor_task_id.company_id
            succ_company = link.successor_task_id.company_id
            if pred_company and succ_company and pred_company != succ_company:
                raise ValidationError(_("Tasks of different companies cannot be linked: %s", link.display_name))

    @api.constrains('predecessor_task_id', 'successor_task_id')
    def _check_not_parent_and_child(self):
        """A summary finishes with its sub-tasks: linking it to one of them is a loop."""
        for link in self:
            for first, second in ((link.predecessor_task_id, link.successor_task_id),
                                  (link.successor_task_id, link.predecessor_task_id)):
                parent = first.parent_id
                while parent:
                    if parent == second:
                        raise ValidationError(_("A task cannot be linked to its own parent task: %s",
                                                link.display_name))
                    parent = parent.parent_id

    @api.constrains('predecessor_task_id', 'successor_task_id')
    def _check_no_cycle(self):
        """Refuse links that close a loop, and show the loop.

        One walk for the whole batch: a loop through a new link only visits tasks
        reachable from its successor, so that part of the graph is loaded level by
        level (one query per level) and searched in memory, never recursively.
        """
        self.flush_model(['predecessor_task_id', 'successor_task_id'])
        graph = {}
        frontier = set(self.successor_task_id.ids)
        while frontier:
            self.env.cr.execute(SQL(
                "SELECT predecessor_task_id, successor_task_id FROM tk_gantt_link WHERE predecessor_task_id = ANY(%s)",
                list(frontier),
            ))
            for task_id in frontier:
                graph[task_id] = []
            for predecessor_id, successor_id in self.env.cr.fetchall():
                graph[predecessor_id].append(successor_id)
            frontier = {task_id for successors in graph.values() for task_id in successors} - graph.keys()
        loop = _find_loop(graph, roots=self.successor_task_id.ids)
        if loop:
            names = dict(self.env['project.task'].browse(loop).sudo().mapped(lambda t: (t.id, t.name)))
            raise ValidationError(_("This link would create a loop: %s",
                                    ' → '.join(names.get(task_id, str(task_id)) for task_id in loop)))

    # ------------------------------------------------------------------
    # CRUD: two-way sync with core "Blocked By" (ADR-002)
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        links = super().create(vals_list)
        if not self.env.context.get('tk_gantt_syncing'):
            self._tk_push_pairs_to_core(add=links._tk_pairs())
        links._tk_after_change('link_add', {link: (False, link.display_name) for link in links})
        return links

    def write(self, vals):
        moves_tasks = {'predecessor_task_id', 'successor_task_id'} & vals.keys()
        old_pairs = self._tk_pairs() if moves_tasks else set()
        old_names = {link: link.display_name for link in self}
        projects_before = self.project_id | self.predecessor_project_id
        res = super().write(vals)
        if moves_tasks and not self.env.context.get('tk_gantt_syncing'):
            new_pairs = self._tk_pairs()
            self._tk_push_pairs_to_core(add=new_pairs - old_pairs, remove=old_pairs - new_pairs)
        self.env['project.project']._tk_bump_payload_version(projects_before.ids)
        self._tk_after_change('link_update', {link: (old_names[link], link.display_name) for link in self})
        return res

    def unlink(self):
        pairs = self._tk_pairs()
        entries = {link: (link.display_name, False) for link in self}
        self._tk_after_change('link_remove', entries)
        res = super().unlink()
        if not self.env.context.get('tk_gantt_syncing'):
            self._tk_push_pairs_to_core(remove=pairs)
        return res

    @api.model
    def _tk_touching(self, task_ids):
        """Links with a predecessor or a successor among these tasks.

        Two searches, never one with "|": with thousands of ids on both sides of an
        OR, PostgreSQL can choose a plan that takes 30 s where each indexed column
        alone takes milliseconds (measured on 10,000 tasks / 25,000 links).
        """
        task_ids = list(task_ids)
        return self.search([('successor_task_id', 'in', task_ids)]) | self.search([('predecessor_task_id', 'in', task_ids)])

    def _tk_pairs(self):
        return {(link.predecessor_task_id.id, link.successor_task_id.id) for link in self}

    @api.model
    def _tk_push_pairs_to_core(self, add=(), remove=()):
        """Mirror pairs into core depend_on_ids as the current user.

        Not sudo on purpose: you may only link a task you are allowed to edit.
        """
        commands = defaultdict(list)
        for predecessor_id, successor_id in remove:
            commands[successor_id].append(Command.unlink(predecessor_id))
        for predecessor_id, successor_id in add:
            commands[successor_id].append(Command.link(predecessor_id))
        Task = self.env['project.task'].with_context(tk_gantt_syncing=True)
        for successor_id, task_commands in commands.items():
            successor = Task.browse(successor_id).exists()
            if successor:
                successor.write({'depend_on_ids': task_commands})

    @api.model
    def _tk_filter_syncable_pairs(self, pairs):
        """Values for pairs coming from core; cross-company pairs are skipped (logged)."""
        tasks = self.env['project.task'].sudo().browse({task_id for pair in pairs for task_id in pair})
        company = {task.id: task.company_id.id for task in tasks}
        vals_list = []
        for predecessor_id, successor_id in pairs:
            pred_company, succ_company = company.get(predecessor_id), company.get(successor_id)
            if pred_company and succ_company and pred_company != succ_company:
                _logger.warning("Gantt Master: core dependency %s -> %s crosses companies, no link created.",
                                predecessor_id, successor_id)
                continue
            vals_list.append({'predecessor_task_id': predecessor_id, 'successor_task_id': successor_id})
        return vals_list

    def _tk_copy_values(self):
        self.ensure_one()
        return {
            'link_type': self.link_type,
            'lag_value': self.lag_value,
            'lag_uom': self.lag_uom,
            'lag_calendar_mode': self.lag_calendar_mode,
        }

    def _tk_after_change(self, command, names):
        """Log link changes and tell open Gantt screens (ADR-004)."""
        if not self:
            return
        projects = self.project_id | self.predecessor_project_id
        self.env['project.project']._tk_bump_payload_version(projects.ids)
        self.env['tk.gantt.scheduler']._tk_queue(projects.ids)
        if self.env.context.get('tk_gantt_skip_log'):
            return
        ctx = self.env.context
        source = ctx.get('tk_gantt_source') or ('sync' if ctx.get('tk_gantt_syncing') else 'form')
        entries = []
        for link, (old, new) in names.items():
            if old == new:
                continue
            entries.append(dict(
                link.successor_task_id._tk_log_base_values(),
                batch_uid=ctx.get('tk_gantt_batch'),
                source=source,
                command=command,
                field_name='link',
                field_label=_("Dependency"),
                old_value=old or False,
                new_value=new or False,
            ))
        if entries:
            self.env['tk.gantt.change.log']._tk_log(entries)
