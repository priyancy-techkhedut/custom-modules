/**
 * The task graph, mirror of models/engine/network.py: summary links pushed
 * down to leaves, topological order, loop detection.
 *
 * Summary tasks never get dates of their own: their dates are rolled up from
 * their leaves. A link on a summary is pushed down:
 *  - into a summary: FS/SS reach every leaf; FF/SF reach its last leaves;
 *  - out of a summary: FS/FF leave from every leaf; SS/SF leave from its first leaves.
 */

export const FINISH_BASED = new Set(["fs", "ff"]);

export class CycleError extends Error {
    /** @param {number[]} path task ids, first === last */
    constructor(path) {
        super(`Dependency loop: ${path.join(" -> ")}`);
        this.path = path;
    }
}

export class Network {
    /**
     * @param {Map<number, object>} tasks id -> task node ({id, parent, ...})
     * @param {object[]} links [{id, predecessor, successor, type, ...}]
     */
    constructor(tasks, links) {
        this.tasks = tasks;
        this.children = new Map();
        for (const task of tasks.values()) {
            if (task.parent !== null && task.parent !== undefined && tasks.has(task.parent)) {
                push(this.children, task.parent, task.id);
            }
        }
        this.summaries = new Set(this.children.keys());
        this.leaves = [...tasks.keys()].filter((id) => !this.summaries.has(id));
        this.leavesOfSummary = new Map();
        for (const summary of this.summaries) {
            this.leavesOfSummary.set(summary, this.collectLeaves(summary));
        }
        this.inner = new Map();  // summary -> [[pred, succ]] links inside it
        if (this.summaries.size) {
            const ancestors = new Map();
            for (const id of tasks.keys()) {
                ancestors.set(id, this.ancestors(id));
            }
            for (const link of links) {
                if (tasks.has(link.predecessor) && tasks.has(link.successor)) {
                    const upOfSuccessor = ancestors.get(link.successor);
                    for (const summary of ancestors.get(link.predecessor)) {
                        if (upOfSuccessor.has(summary)) {
                            push(this.inner, summary, [link.predecessor, link.successor]);
                        }
                    }
                }
            }
        }
        this.incoming = new Map();
        this.outgoing = new Map();
        this.edges = [];
        for (const link of links) {
            if (!tasks.has(link.predecessor) || !tasks.has(link.successor)) {
                continue;
            }
            for (const predecessor of this.expandFrom(link.predecessor, link.type)) {
                for (const successor of this.expandInto(link.successor, link.type)) {
                    if (predecessor === successor) {
                        continue;
                    }
                    const edge = { link, predecessor, successor, type: link.type, seconds: 0, calendar: null };
                    this.edges.push(edge);
                    push(this.incoming, successor, edge);
                    push(this.outgoing, predecessor, edge);
                }
            }
        }
        this.order = this.topologicalOrder();
    }

    collectLeaves(summary) {
        const leaves = [];
        const stack = [summary];
        while (stack.length) {
            const node = stack.pop();
            for (const child of this.children.get(node) || []) {
                if (this.summaries.has(child)) {
                    stack.push(child);
                } else {
                    leaves.push(child);
                }
            }
        }
        return leaves.sort((a, b) => a - b);
    }

    ancestors(taskId) {
        const found = new Set();
        let node = this.tasks.get(taskId).parent;
        while (node !== null && node !== undefined && this.tasks.has(node) && !found.has(node)) {
            found.add(node);
            node = this.tasks.get(node).parent;
        }
        return found;
    }

    /** Leaves of the summary with no predecessor inside it. */
    firstLeaves(summary) {
        const innerSuccessors = new Set((this.inner.get(summary) || []).map((pair) => pair[1]));
        const leaves = this.leavesOfSummary.get(summary).filter((leaf) => !innerSuccessors.has(leaf));
        return leaves.length ? leaves : this.leavesOfSummary.get(summary);
    }

    /** Leaves of the summary with no successor inside it. */
    lastLeaves(summary) {
        const innerPredecessors = new Set((this.inner.get(summary) || []).map((pair) => pair[0]));
        const leaves = this.leavesOfSummary.get(summary).filter((leaf) => !innerPredecessors.has(leaf));
        return leaves.length ? leaves : this.leavesOfSummary.get(summary);
    }

    expandFrom(taskId, type) {
        if (!this.summaries.has(taskId)) {
            return [taskId];
        }
        return FINISH_BASED.has(type) ? this.leavesOfSummary.get(taskId) : this.firstLeaves(taskId);
    }

    expandInto(taskId, type) {
        if (!this.summaries.has(taskId)) {
            return [taskId];
        }
        return type === "fs" || type === "ss" ? this.leavesOfSummary.get(taskId) : this.lastLeaves(taskId);
    }

    leavesOf(summary) {
        return this.leavesOfSummary.get(summary);
    }

    /** Summaries, deepest first, so a parent is rolled up after its children. */
    summariesBottomUp() {
        const depth = new Map();
        for (const summary of this.summaries) {
            let level = 0;
            let node = summary;
            while (this.tasks.has(this.tasks.get(node).parent)) {
                node = this.tasks.get(node).parent;
                level++;
            }
            depth.set(summary, level);
        }
        // a stable sort, like Python's sorted()
        return [...this.summaries].sort((a, b) => depth.get(b) - depth.get(a));
    }

    /** Kahn's algorithm over leaves; a loop throws CycleError with its path. */
    topologicalOrder() {
        const indegree = new Map(this.leaves.map((leaf) => [leaf, 0]));
        for (const edge of this.edges) {
            indegree.set(edge.successor, indegree.get(edge.successor) + 1);
        }
        const queue = this.leaves.filter((leaf) => !indegree.get(leaf));
        const order = [];
        for (let head = 0; head < queue.length; head++) {
            const node = queue[head];
            order.push(node);
            for (const edge of this.outgoing.get(node) || []) {
                const degree = indegree.get(edge.successor) - 1;
                indegree.set(edge.successor, degree);
                if (!degree) {
                    queue.push(edge.successor);
                }
            }
        }
        if (order.length < this.leaves.length) {
            const remaining = new Set([...indegree].filter(([, degree]) => degree).map(([node]) => node));
            throw new CycleError(this.findCycle(remaining));
        }
        return order;
    }

    /** Walk predecessors inside the unresolved nodes until one repeats. */
    findCycle(remaining) {
        let node = Math.min(...remaining);
        const seen = new Map();
        const path = [];
        while (!seen.has(node)) {
            seen.set(node, path.length);
            path.push(node);
            node = this.incoming.get(node).find((edge) => remaining.has(edge.predecessor)).predecessor;
        }
        const loop = path.slice(seen.get(node)).reverse();  // predecessor -> successor order
        return [...loop, loop[0]];
    }
}

function push(map, key, value) {
    const list = map.get(key);
    if (list) {
        list.push(value);
    } else {
        map.set(key, [value]);
    }
}
