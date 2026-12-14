# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The task graph: summary expansion, topological order, loop detection."""
from collections import defaultdict, deque

from .types import FINISH_BASED, CycleError


class Edge:
    """One link between two leaf tasks, after summary links are pushed down."""

    __slots__ = ('link', 'predecessor', 'successor', 'type', 'seconds', 'calendar')

    def __init__(self, link, predecessor, successor):
        self.link = link
        self.predecessor = predecessor
        self.successor = successor
        self.type = link.type
        self.seconds = 0          # lag in seconds, resolved once by the scheduler
        self.calendar = None      # calendar that counts the lag


class Network:
    """Leaf tasks and the edges between them.

    Summary tasks never get dates of their own (plan 5.2): their dates are
    rolled up from their leaves. A link on a summary is pushed down:
    * into a summary: FS/SS reach every leaf; FF/SF reach its last leaves;
    * out of a summary: FS/FF leave from every leaf (the summary finishes with
      its last leaf); SS/SF leave from its first leaves.
    """

    def __init__(self, tasks, links):
        self.tasks = tasks
        self.children = defaultdict(list)
        for task in tasks.values():
            if task.parent is not None and task.parent in tasks:
                self.children[task.parent].append(task.id)
        self.summaries = set(self.children)
        self.leaves = [task_id for task_id in tasks if task_id not in self.summaries]
        self._leaves_of = {summary: self._collect_leaves(summary) for summary in self.summaries}
        inner = defaultdict(set)  # summary -> {(pred, succ)} links inside it
        if self.summaries:
            ancestors = {task_id: self._ancestors(task_id) for task_id in tasks}
            for link in links:
                if link.predecessor in tasks and link.successor in tasks:
                    for summary in ancestors[link.predecessor] & ancestors[link.successor]:
                        inner[summary].add((link.predecessor, link.successor))
        self._inner = inner

        self.incoming = defaultdict(list)
        self.outgoing = defaultdict(list)
        self.edges = []
        for link in links:
            if link.predecessor not in tasks or link.successor not in tasks:
                continue
            for predecessor in self._expand_from(link.predecessor, link.type):
                for successor in self._expand_into(link.successor, link.type):
                    if predecessor == successor:
                        continue
                    edge = Edge(link, predecessor, successor)
                    self.edges.append(edge)
                    self.incoming[successor].append(edge)
                    self.outgoing[predecessor].append(edge)
        self.order = self._topological_order()

    # ------------------------------------------------------------------

    def _collect_leaves(self, summary):
        leaves, stack = [], [summary]
        while stack:
            node = stack.pop()
            for child in self.children.get(node, ()):
                if child in self.summaries:
                    stack.append(child)
                else:
                    leaves.append(child)
        return sorted(leaves)

    def _ancestors(self, task_id):
        found, node = set(), self.tasks[task_id].parent
        while node is not None and node in self.tasks and node not in found:
            found.add(node)
            node = self.tasks[node].parent
        return found

    def _first_leaves(self, summary):
        """Leaves of the summary with no predecessor inside it."""
        inner_successors = {succ for _pred, succ in self._inner.get(summary, ())}
        leaves = [leaf for leaf in self._leaves_of[summary] if leaf not in inner_successors]
        return leaves or self._leaves_of[summary]

    def _last_leaves(self, summary):
        """Leaves of the summary with no successor inside it."""
        inner_predecessors = {pred for pred, _succ in self._inner.get(summary, ())}
        leaves = [leaf for leaf in self._leaves_of[summary] if leaf not in inner_predecessors]
        return leaves or self._leaves_of[summary]

    def _expand_from(self, task_id, link_type):
        if task_id not in self.summaries:
            return [task_id]
        return self._leaves_of[task_id] if link_type in FINISH_BASED else self._first_leaves(task_id)

    def _expand_into(self, task_id, link_type):
        if task_id not in self.summaries:
            return [task_id]
        return self._leaves_of[task_id] if link_type in ('fs', 'ss') else self._last_leaves(task_id)

    def leaves_of(self, summary):
        return self._leaves_of[summary]

    def summaries_bottom_up(self):
        """Summaries, deepest first, so a parent is rolled up after its children."""
        depth = {}
        for summary in self.summaries:
            level, node = 0, summary
            while self.tasks[node].parent in self.tasks:
                node = self.tasks[node].parent
                level += 1
            depth[summary] = level
        return sorted(self.summaries, key=lambda summary: -depth[summary])

    def _topological_order(self):
        """Kahn's algorithm over leaves; a loop raises CycleError with its path."""
        indegree = {leaf: 0 for leaf in self.leaves}
        for edge in self.edges:
            indegree[edge.successor] += 1
        queue = deque(leaf for leaf in self.leaves if not indegree[leaf])
        order = []
        while queue:
            node = queue.popleft()
            order.append(node)
            for edge in self.outgoing.get(node, ()):
                indegree[edge.successor] -= 1
                if not indegree[edge.successor]:
                    queue.append(edge.successor)
        if len(order) < len(self.leaves):
            raise CycleError(self._find_cycle({node for node, degree in indegree.items() if degree}))
        return order

    def _find_cycle(self, remaining):
        """Walk predecessors inside the unresolved nodes until one repeats (iterative)."""
        node = min(remaining)
        seen = {}
        path = []
        while node not in seen:
            seen[node] = len(path)
            path.append(node)
            node = next(edge.predecessor for edge in self.incoming[node] if edge.predecessor in remaining)
        loop = path[seen[node]:]
        loop.reverse()  # predecessor -> successor order
        return loop + [loop[0]]
