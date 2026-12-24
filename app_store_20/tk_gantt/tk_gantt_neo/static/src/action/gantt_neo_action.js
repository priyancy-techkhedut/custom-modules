import { _t } from "@web/core/l10n/translation";
import { localization } from "@web/core/l10n/localization";
import { cookie } from "@web/core/browser/cookie";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { debounce } from "@web/core/utils/timing";
import { useLayoutEffect } from "@web/owl2/utils";
import { useSetupAction } from "@web/search/action_hook";
import { Layout } from "@web/search/layout";
import { getDefaultConfig } from "@web/views/view";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
import { Component, EventBus, markRaw, onWillStart, onWillUnmount, proxy, useSubEnv, signal } from "@odoo/owl";

import { CommandBus } from "@tk_gantt_neo/core/command_bus";
import { AddLink, MoveTask, RemoveLink, ResizeTask, ScheduleTask } from "@tk_gantt_neo/core/commands";
import { FLAGS, GanttStore } from "@tk_gantt_neo/core/gantt_store";
import { Viewport } from "@tk_gantt_neo/core/viewport";
import { Workload } from "@tk_gantt_neo/core/workload";
import { calendarFromPayload, ELAPSED } from "@tk_gantt_neo/engine/calendar_index";
import { SchedulePreview } from "@tk_gantt_neo/engine/cpm_preview";
import { CycleError, Network } from "@tk_gantt_neo/engine/network";
import { CanvasTarget } from "@tk_gantt_neo/render/canvas_target";
import { buildPrint, PRINT_ROW } from "@tk_gantt_neo/render/print_builder";
import { RULER_HEIGHT } from "@tk_gantt_neo/render/scene_builder";
import { toSvg } from "@tk_gantt_neo/render/svg_target";
import { themeFrom } from "@tk_gantt_neo/render/theme";
import { DAY, nearestLevel, zoomPreset } from "@tk_gantt_neo/utils/time_scale";
import { GanttNeoToolbar } from "@tk_gantt_neo/components/toolbar/toolbar";
import { GanttNeoGrid } from "@tk_gantt_neo/components/grid/grid";
import { GanttNeoTimeline } from "@tk_gantt_neo/components/timeline/timeline";
import { GanttNeoInspector } from "@tk_gantt_neo/components/inspector/inspector";
import { GanttNeoInbox } from "@tk_gantt_neo/components/unscheduled/unscheduled";
import { GanttNeoWorkload } from "@tk_gantt_neo/components/workload/workload";
import { GanttNeoSummary } from "@tk_gantt_neo/components/summary/summary";
import { timeWords, userLocale } from "@tk_gantt_neo/utils/locale";

export const ROW_HEIGHT = 32;
const LAST_PROJECT_KEY = "tk_gantt_neo.last_project";
const DIRECTION_KEY = "tk_gantt_neo.direction";  // developer option: force "rtl" to check layouts
const PANELS_KEY = "tk_gantt_neo.panels";
const FLASH_MS = 1600;
// Odoo draws dropdown menus in a layer outside the Gantt, where the theme's colours (CSS variables on the
// Gantt's root) do not reach: while the Gantt is open, the same variables are given to its menus
const MENU_THEME_ID = "o_gantt_neo_menu_theme";
const MENU_SELECTOR = ".o_gantt_neo_export_menu";
// PDF pages (report/tk_gantt_report.xml): the drawing's width in px, and the box (mm) the chart
// has on a landscape page, under the header, the title and the KPIs (measured on the PDF, less
// 8 mm in case the KPIs take two lines)
const PAPER = {
    a3: { width: 2400, box: [397, 246] },
    a4: { width: 1680, box: [276, 161] },
};

function stored(key) {
    try {
        return browser.localStorage.getItem(key);
    } catch {
        return null;
    }
}

function store(key, value) {
    try {
        browser.localStorage.setItem(key, value);
    } catch {
        // private window: nothing to remember
    }
}

/** Save a file the browser made or received. */
export function downloadFile(filename, blob) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    browser.setTimeout(() => URL.revokeObjectURL(url), 30000);
}

export function base64Blob(data, type) {
    const bytes = Uint8Array.from(atob(data), (char) => char.charCodeAt(0));
    return new Blob([bytes], { type });
}

const isField = (element) => !!element?.closest?.("input, textarea, select, [contenteditable=true], .o-dropdown--menu");

/**
 * Client action "tk_gantt_neo.gantt": the Gantt Master screen (plan 6.1).
 * Owns the store (plain data), the viewport, the scheduler preview, the command
 * bus (every edit) and an event bus the timeline listens to.
 */
export class GanttNeoAction extends Component {
    static template = "tk_gantt_neo.GanttNeoAction";
    static components = { Layout, GanttNeoToolbar, GanttNeoGrid, GanttNeoTimeline, GanttNeoInspector, GanttNeoInbox,
                          GanttNeoWorkload, GanttNeoSummary };
    static props = { ...standardActionServiceProps };

    setup() {
        // Odoo's control panel: breadcrumbs back to the project
        useSubEnv({ config: { ...getDefaultConfig(), ...this.env.config } });
        useSetupAction({ beforeLeave: () => this.flushView() });
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.notification = useService("notification");
        this.rootRef = signal.ref();
        const { action } = this.props;
        const params = action.params || {};
        const direction = params.direction || stored(DIRECTION_KEY) || localization.direction || "ltr";
        const panels = (stored(PANELS_KEY) || "").split(",");
        this.store = markRaw(new GanttStore());
        this.viewport = markRaw(new Viewport({ direction, rowHeight: ROW_HEIGHT }));
        this.bus = markRaw(new EventBus());
        this.calendarCache = markRaw(new Map());
        this.preview = markRaw(new SchedulePreview(this.store, (key) => this.calendar(key)));
        this.commandBus = markRaw(new CommandBus({
            store: this.store,
            preview: this.preview,
            send: (commands, options) => this.sendCommands(commands, options),
            context: {
                calendar: (task) => this.taskCalendar(task),
                perUnit: (task, uom) => this.perUnit(task, uom),
            },
            hooks: {
                changed: () => this.onBusChanged(),
                saved: (result) => this.onSaved(result),
                conflict: (result) => this.onConflict(result),
                failed: (error) => this.onFailed(error),
                announce: (text) => this.announce(text),
            },
        }));
        this.workload = markRaw(new Workload(this.store, {
            calendar: (key) => (key ? this.calendar(key) : null),
            taskCalendar: (task) => this.taskCalendar(task),
        }));
        this.flashIds = markRaw(new Set());
        this.themes = [];
        this.defaultThemeId = false;
        this.versions = null;
        this.viewLoaded = false;
        this.state = proxy({
            status: "loading",
            message: "",
            projects: [],
            projectId: params.project_id || action.context?.active_id || Number(stored(LAST_PROJECT_KEY)) || false,
            revision: 0,
            zoom: "week",
            pxPerDay: zoomPreset("week").pxPerDay,
            showCritical: true,
            showLinks: true,
            showBaseline: false,
            showFloat: false,
            showWorkload: false,
            showDriving: false,
            workloadHeight: 180,
            resourceId: null,
            themeId: false,
            gridWidth: 440,
            columnWidths: {},
            selectedId: null,
            selection: [],
            selectedLinkId: null,
            hoverId: null,
            scrollY: 0,
            viewHeight: 0,
            direction,
            canManage: false,
            canPlan: false,
            // edits (Phase 4)
            pending: 0,
            reloading: 0,
            canUndo: false,
            canRedo: false,
            conflict: null,
            announcement: "",
            flash: 0,
            linkFrom: null,
            linkTarget: null,
            showInspector: panels.includes("inspector"),
            showInbox: panels.includes("inbox"),
            showSummary: panels.includes("summary"),
            exporting: false,
            exported: "",
            writes: 0,
            exact: 0,
            corrected: "",  // ids the last answer corrected (the browser's guess was off): for tests
        });
        this.saveView = debounce(() => this._saveView(), 800);
        onWillStart(() => this.start());
        useLayoutEffect((style) => {
            let element = document.getElementById(MENU_THEME_ID);
            if (!element) {
                element = document.createElement("style");
                element.id = MENU_THEME_ID;
                document.head.appendChild(element);
            }
            element.textContent = `${MENU_SELECTOR} { ${style} }`;
        }, () => [this.theme.styleString()]);
        onWillUnmount(() => {
            document.getElementById(MENU_THEME_ID)?.remove();
            this.saveView.cancel();
            if (this.viewDirty) {
                this._saveView();
            }
            browser.clearTimeout(this.flashTimer);
        });
    }

    // ------------------------------------------------------------------
    // loading
    // ------------------------------------------------------------------

    async start() {
        this.state.projects = await this.orm.call("tk.gantt.payload", "gantt_neo_projects", []);
        const ids = this.state.projects.map((project) => project.id);
        const asked = this.props.action.params?.project_id || this.props.action.context?.active_id;
        if (!asked && !ids.includes(this.state.projectId)) {
            this.state.projectId = ids[0] || false;  // the last project is gone: take the first one
        }
        if (!this.state.projectId) {
            this.state.status = "empty";
            return;
        }
        await this.load();
    }

    async load({ force = false } = {}) {
        await this.commandBus.idle();
        const projectId = this.state.projectId;
        let payload;
        this.state.reloading++;
        try {
            payload = await this.orm.call("tk.gantt.payload", "gantt_neo_payload", [[projectId]], {
                options: { versions: force ? null : this.versions },
            });
        } catch (error) {
            if (projectId === this.state.projectId) {
                this.state.status = "error";
                this.state.message = error.data?.message || error.message || String(error);
            }
            return;
        } finally {
            this.state.reloading--;
        }
        // another project was chosen while this one was on its way: its own load follows
        if (payload.unchanged || projectId !== this.state.projectId) {
            return;
        }
        this.versions = payload.versions;
        this.store.load(payload);
        for (const [id, name] of payload.meta.projects || []) {
            if (!this.state.projects.some((project) => project.id === id)) {
                this.state.projects.push({ id, name, tasks: payload.tasks.length });  // opened from an empty project
            }
        }
        this.calendarCache.clear();
        this.themes = payload.themes || [];
        this.defaultThemeId = payload.default_theme_id;
        this.state.canManage = !!payload.meta.can_manage;
        this.state.canPlan = !!payload.meta.can_plan;
        if (!this.viewLoaded) {
            this.applyView(payload.view || {});
            this.store.rebuildRows();  // with the saved collapsed rows
            this.viewLoaded = true;
        }
        const meta = this.store.meta;
        const [start, end] = this.store.span();
        const origin = Math.min(start ?? meta.project_start, meta.project_start ?? start, meta.now) - 45 * DAY;
        const last = Math.max(end ?? 0, meta.project_finish ?? 0, meta.now) + 120 * DAY;
        const viewport = this.viewport;
        if (this.loadedProject === this.state.projectId && viewport.origin) {
            // same project reloaded: never jump, only grow the content (earlier start: shift the scroll)
            if (origin < viewport.origin) {
                viewport.scrollX += (viewport.origin - origin) * viewport.pxPerSecond;
                viewport.origin = origin;
            }
            viewport.end = Math.max(viewport.end, last);
        } else {
            viewport.origin = origin;
            viewport.end = last;
        }
        this.loadedProject = this.state.projectId;
        store(LAST_PROJECT_KEY, String(this.state.projectId));
        this.keepSelection();
        this.state.status = "ready";
        this.state.revision++;
    }

    applyView(view) {
        const ui = view.ui_state || {};
        if (view.zoom) {
            this.state.zoom = view.zoom;
            this.state.pxPerDay = ui.px_per_day || zoomPreset(view.zoom).pxPerDay;
        }
        for (const [key, name] of [["show_critical", "showCritical"], ["show_links", "showLinks"],
                                   ["show_baseline", "showBaseline"], ["show_float", "showFloat"],
                                   ["show_workload", "showWorkload"]]) {
            if (key in view) {
                this.state[name] = !!view[key];
            }
        }
        this.state.themeId = view.theme_id || false;
        this.state.gridWidth = ui.grid_width || this.state.gridWidth;
        this.state.columnWidths = ui.column_widths || {};
        this.state.workloadHeight = ui.workload_height || this.state.workloadHeight;
        this.store.collapsed = new Set(ui.collapsed || []);
        this.initialScroll = ui.scroll_ts || null;
    }

    /** After a reload, forget selected tasks and links that are gone. */
    keepSelection() {
        const selection = this.state.selection.filter((id) => this.store.byId.has(id));
        if (selection.length !== this.state.selection.length) {
            this.state.selection = selection;
        }
        if (this.state.selectedId && !this.store.byId.has(this.state.selectedId)) {
            this.state.selectedId = selection[selection.length - 1] ?? null;
        }
        if (this.state.selectedLinkId && !this.store.linkById.has(this.state.selectedLinkId)) {
            this.state.selectedLinkId = null;
        }
        if (this.state.resourceId && !this.store.resources.has(this.state.resourceId)) {
            this.state.resourceId = null;
        }
    }

    // ------------------------------------------------------------------
    // what the toolbar, grid and timeline call
    // ------------------------------------------------------------------

    get theme() {
        const byId = (id) => this.themes.find((theme) => theme.id === id);
        let record = byId(this.state.themeId);
        if (!record && cookie.get("color_scheme") === "dark") {
            record = this.themes.find((theme) => theme.dark);  // Odoo dark mode: a dark theme by default
        }
        record = record || byId(this.defaultThemeId) || this.themes[0];
        if (!this._theme || this._theme.id !== record?.id) {
            this._theme = markRaw(themeFrom(record));
            this._theme.code = record?.code || "light";
        }
        return this._theme;
    }

    get themeStyle() {
        return this.theme.styleString() + `; --gantt-neo-grid-width: ${this.state.gridWidth}px`;
    }

    get visibleColumns() {
        return this.store.columns.filter((column) => column.visible).map((column) => ({
            ...column,
            width: this.state.columnWidths[column.code] || column.width,
        }));
    }

    /** Working time of a payload calendar (by id; empty = the project's), null if unknown. */
    calendar(key) {
        const calendarKey = key || this.store.meta.calendar;
        if (!this.calendarCache.has(calendarKey)) {
            this.calendarCache.set(calendarKey, calendarFromPayload(this.store.calendars[calendarKey], calendarKey));
        }
        return this.calendarCache.get(calendarKey);
    }

    /** The calendar a task is scheduled on (as the server: task, else project, else 24 h). */
    taskCalendar(task) {
        return this.calendar(task?.calendar) || ELAPSED;
    }

    /** Working hours in one hour / day / week of the task's calendar (project_task._tk_hours_per_unit_for). */
    perUnit(task, uom) {
        const entry = this.store.calendars[task?.calendar || this.store.meta.calendar];
        const perDay = entry?.hours_per_day || this.store.meta.hours_per_day || 8;
        if (uom === "hour") {
            return 1;
        }
        if (uom === "week") {
            return entry?.hours_per_week || perDay * 5;
        }
        return perDay;
    }

    async setProject(projectId) {
        if (projectId === this.state.projectId) {
            return;
        }
        this.flushView();
        await this.commandBus.idle();
        this.commandBus.reset();
        this.state.projectId = projectId;
        this.state.selectedId = null;
        this.state.selection = [];
        this.state.selectedLinkId = null;
        this.state.linkFrom = null;
        this.versions = null;
        this.viewLoaded = false;
        this.store.collapsed = new Set();
        this.state.status = "loading";
        await this.load();
        this.onBusChanged();
    }

    reload() {
        return this.load();
    }

    setZoom(key) {
        this.state.zoom = key;
        this.bus.trigger("zoom", { pxPerDay: zoomPreset(key).pxPerDay });
    }

    zoomStep(factor) {
        this.bus.trigger("zoom-step", { factor });
    }

    /** The timeline reports every zoom change (wheel, buttons, fit). */
    onZoomed(pxPerDay) {
        this.state.pxPerDay = pxPerDay;
        this.state.zoom = nearestLevel(pxPerDay);
        this.touchView();
    }

    goToday() {
        this.bus.trigger("scroll-to", { ts: this.store.meta.now });
    }

    fit() {
        this.bus.trigger("fit");
    }

    toggle(name) {
        this.state[name] = !this.state[name];
        this.touchView();
    }

    togglePanel(name) {
        const key = { inspector: "showInspector", inbox: "showInbox", summary: "showSummary" }[name];
        this.state[key] = !this.state[key];
        store(PANELS_KEY, [this.state.showInspector && "inspector", this.state.showInbox && "inbox",
                           this.state.showSummary && "summary"].filter(Boolean).join(","));
    }

    get sidePanel() {
        return this.state.showInspector || this.state.showInbox || this.state.showSummary;
    }

    // ------------------------------------------------------------------
    // analysis (Phase 6)
    // ------------------------------------------------------------------

    /** What sets the selected task's start: its driving predecessors, theirs, and so on. {tasks, links} */
    get drivingPath() {
        const tasks = new Set();
        const links = new Set();
        if (!this.state.showDriving || !this.state.selectedId) {
            return { tasks, links };
        }
        const stack = [this.state.selectedId];
        while (stack.length) {
            const taskId = stack.pop();
            for (const link of this.store.incoming.get(taskId) || []) {
                if (link.driving && !links.has(link.id)) {
                    links.add(link.id);
                    tasks.add(link.pred);
                    stack.push(link.pred);
                }
            }
        }
        return { tasks, links };
    }

    // ------------------------------------------------------------------
    // exports (Phase 6): PDF and Excel from the server, PNG and SVG in the browser
    // ------------------------------------------------------------------

    printScene(options = {}) {
        const measure = new CanvasTarget(document.createElement("canvas"));
        return buildPrint(this.store, this.theme, {
            ...options,
            direction: this.state.direction,
            locale: userLocale(),
            words: timeWords(),
            measureText: (text, size, weight) => measure.measureText(text, size, weight),
            showCritical: this.state.showCritical,
            showBaseline: this.state.showBaseline,
            showFloat: this.state.showFloat,
            showLinks: this.state.showLinks,
            labels: { wbs: _t("WBS"), name: _t("Task"), start: _t("Start"), finish: _t("Finish") },
        });
    }

    async export(kind, options = {}) {
        if (this.state.exporting) {
            return;
        }
        this.state.exporting = true;
        this.state.exported = "";
        const project = this.state.projects.find((item) => item.id === this.state.projectId);
        const stem = (project?.name || "gantt").replace(/[^\w\- ]+/g, "").trim().replace(/ /g, "_") || "gantt";
        try {
            if (kind === "xlsx") {
                const file = await this.orm.call("tk.gantt.export", "gantt_neo_export_xlsx", [this.state.projectId]);
                downloadFile(file.filename, base64Blob(file.data,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"));
            } else {
                await this.commandBus.idle();
                // PDF: pages of the rows that fit under the header, at the same type size on A3 and A4
                const paper = kind === "pdf" ? PAPER[options.paper] || PAPER.a3 : null;
                const scene = this.printScene(paper ? {
                    width: paper.width,
                    rowsPerPage: Math.floor((paper.width * paper.box[1] / paper.box[0] - RULER_HEIGHT) / PRINT_ROW),
                } : {});
                const [page] = scene.pages;
                if (scene.truncated) {
                    this.notification.add(_t("The first %s rows are exported: collapse the outline to export the rest.",
                                             scene.rows), { type: "warning" });
                }
                if (kind === "png") {
                    const canvas = document.createElement("canvas");
                    const target = new CanvasTarget(canvas, { opaque: true });
                    target.resize(page.width, page.height, 2);
                    for (const [index, layer] of page.layers.entries()) {
                        target.paint(layer.list, { clear: index === 0, dx: layer.dx, dy: layer.dy });
                    }
                    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
                    downloadFile(`${stem}.png`, blob);
                } else {
                    const title = project?.name || "";
                    if (kind === "svg") {
                        const svg = toSvg(page.layers, page.width, page.height, { title });
                        downloadFile(`${stem}.svg`, new Blob([svg], { type: "image/svg+xml" }));
                    } else {
                        const pages = scene.pages.map((item) => toSvg(item.layers, item.width, item.height, { title }));
                        const file = await this.orm.call("tk.gantt.export", "gantt_neo_export_pdf",
                                                         [this.state.projectId, pages, { paper: options.paper || "a3" }]);
                        downloadFile(file.filename, base64Blob(file.data, "application/pdf"));
                    }
                }
            }
            this.state.exported = kind;
            this.announce(_t("Exported: %s", kind.toUpperCase()));
        } catch (error) {
            this.notification.add(error.data?.message || error.message || String(error),
                                  { title: _t("The export failed"), type: "danger" });
        } finally {
            this.state.exporting = false;
        }
    }

    async openCaptureBaseline() {
        await this.commandBus.idle();
        const action = await this.orm.call("project.project", "action_tk_capture_baseline", [[this.state.projectId]]);
        this.actionService.doAction(action, { onClose: () => this.reload() });
    }

    async openVariance() {
        await this.commandBus.idle();
        const action = await this.orm.call("project.project", "action_tk_baseline_variance", [[this.state.projectId]]);
        this.actionService.doAction(action);
    }

    setTheme(themeId) {
        this.state.themeId = themeId;
        this.touchView();
    }

    toggleRow(taskId) {
        this.store.toggle(taskId);
        this.state.revision++;
        this.touchView();
    }

    expandAll() {
        this.store.expandAll();
        this.state.revision++;
        this.touchView();
    }

    collapseAll() {
        this.store.collapseTo(0);
        this.state.revision++;
        this.touchView();
    }

    /**
     * Select a task. toggle (Ctrl/Cmd): add or remove it; range (Shift): the rows from the
     * last selected one; reveal: scroll its bar into view.
     */
    select(taskId, { reveal = false, toggle = false, range = false } = {}) {
        if (this.state.linkFrom && taskId) {
            this.finishLink(taskId);
            return;
        }
        let selection;
        if (taskId && toggle) {
            selection = this.state.selection.includes(taskId)
                ? this.state.selection.filter((id) => id !== taskId) : [...this.state.selection, taskId];
        } else if (taskId && range && this.state.selectedId) {
            const from = this.store.rowOf.get(this.state.selectedId);
            const to = this.store.rowOf.get(taskId);
            if (from !== undefined && to !== undefined) {
                const [a, b] = from < to ? [from, to] : [to, from];
                selection = this.store.rows.slice(a, b + 1).map((task) => task.id);
            } else {
                selection = [taskId];
            }
        } else {
            selection = taskId ? [taskId] : [];
        }
        this.state.selection = selection;
        this.state.selectedId = selection.includes(taskId) ? taskId : selection[selection.length - 1] ?? null;
        this.state.selectedLinkId = null;
        if (reveal && taskId) {
            this.bus.trigger("reveal", { taskId });
        }
    }

    selectMany(ids) {
        this.state.selection = ids;
        this.state.selectedId = ids[ids.length - 1] ?? null;
        this.state.selectedLinkId = null;
    }

    selectLink(linkId) {
        this.state.selectedLinkId = linkId;
        if (linkId) {
            this.state.selection = [];
            this.state.selectedId = null;
        }
    }

    setHover(taskId) {
        if (this.state.hoverId !== taskId) {
            this.state.hoverId = taskId;
        }
    }

    onTimelineScroll(scrollY, height) {
        if (this.state.scrollY !== scrollY) {
            this.state.scrollY = scrollY;
        }
        if (this.state.viewHeight !== height) {
            this.state.viewHeight = height;
        }
    }

    onSplitterDown(ev) {
        ev.preventDefault();
        const startX = ev.clientX;
        const startWidth = this.state.gridWidth;
        const sign = this.state.direction === "rtl" ? -1 : 1;
        const move = (event) => this.setGridWidth(startWidth + sign * (event.clientX - startX));
        const up = () => {
            browser.removeEventListener("pointermove", move);
            browser.removeEventListener("pointerup", up);
        };
        browser.addEventListener("pointermove", move);
        browser.addEventListener("pointerup", up);
    }

    setGridWidth(width) {
        this.state.gridWidth = Math.round(Math.min(Math.max(width, 160), 1200));
        this.touchView();
    }

    setColumnWidth(code, width) {
        this.state.columnWidths = { ...this.state.columnWidths, [code]: Math.round(Math.max(width, 40)) };
        this.touchView();
    }

    async openTask(taskId) {
        await this.commandBus.idle();
        this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "project.task",
            res_id: taskId,
            views: [[false, "form"]],
            target: "new",
        }, { onClose: () => this.reload() });
    }

    /** Show a resource's tasks on the chart (workload pane). */
    selectResource(resourceId) {
        this.state.resourceId = resourceId;
        if (resourceId) {
            const resource = this.store.resources.get(resourceId);
            const count = this.resourceTasks.size;
            this.announce(_t("%(name)s: %(count)s task(s) outlined on the chart.", { name: resource?.name, count }));
        }
    }

    /** Ids of the tasks of the selected resource. */
    get resourceTasks() {
        const assignments = this.state.resourceId ? this.store.assignmentsByResource.get(this.state.resourceId) : null;
        return new Set((assignments || []).map((assignment) => assignment.task));
    }

    /** People and equipment that can be assigned (loaded once, when the details panel needs them). */
    async loadResourceChoices() {
        if (!this.resourceChoices) {
            this.resourceChoices = this.orm.searchRead("resource.resource", [], ["name", "resource_type"],
                                                       { order: "resource_type desc, name", limit: 500 });
        }
        return this.resourceChoices;
    }

    setWorkloadHeight(height) {
        this.state.workloadHeight = Math.round(Math.min(Math.max(height, 90), 640));
        this.touchView();
    }

    async openLevel() {
        await this.commandBus.idle();
        const action = await this.orm.call("project.project", "action_tk_level", [[this.state.projectId]]);
        this.actionService.doAction(action, { onClose: () => this.reload() });
    }

    async openReschedule() {
        await this.commandBus.idle();
        const action = await this.orm.call("project.project", "action_tk_reschedule", [[this.state.projectId]]);
        this.actionService.doAction(action, { onClose: () => this.reload() });
    }

    focusChart() {
        this.bus.trigger("focus");
    }

    // ------------------------------------------------------------------
    // edits (plan 6.4)
    // ------------------------------------------------------------------

    /** What the user may do to a task on the chart. */
    can(task, what) {
        if (!this.state.canPlan || !task || this.state.conflict) {
            return false;
        }
        const flags = task.flags;
        if (flags & (FLAGS.SUMMARY | FLAGS.DONE | FLAGS.LOCKED)) {
            return what === "link" && !(flags & FLAGS.LOCKED);
        }
        if (flags & FLAGS.UNSCHEDULED) {
            return what === "schedule" || what === "link";
        }
        switch (what) {
            case "move":
            case "start":
                return !(flags & FLAGS.STARTED);
            case "end":
                return !(flags & FLAGS.MILESTONE);
            case "progress":
                return !(flags & FLAGS.MILESTONE);
            default:
                return true;
        }
    }

    execute(commands, label = null) {
        const entry = this.commandBus.execute(commands, { label });
        if (entry) {
            this.afterEdit(entry);
        }
        return entry;
    }

    undo() {
        const entry = this.commandBus.undo();
        if (entry) {
            this.afterEdit(entry);
        }
    }

    redo() {
        const entry = this.commandBus.redo();
        if (entry) {
            this.afterEdit(entry);
        }
    }

    afterEdit(entry) {
        this.keepSelection();
        this.state.revision++;
        const task = this.store.byId.get(entry.commands[0].taskId);
        this.announce(task ? `${entry.label}: ${task.name}` : entry.label);
    }

    async sendCommands(commands, options) {
        return this.orm.silent.call("tk.gantt.payload", "gantt_neo_write", [[this.state.projectId], commands], {
            options: { ...options, payload_versions: this.versions },
        });
    }

    onBusChanged() {
        const bus = this.commandBus;
        Object.assign(this.state, {
            pending: bus.pending,
            canUndo: bus.canUndo,
            canRedo: bus.canRedo,
            writes: bus.stats.writes,
            exact: bus.stats.exact,
        });
    }

    onSaved(result) {
        if (!result.reload) {
            this.versions = result.versions;
        }
        if (result.corrected?.length) {
            this.flash(result.corrected);
        }
        this.state.corrected = (result.corrected || []).join(",");
        this.keepSelection();
        this.state.revision++;
        if (result.reload || result.unknown?.length) {
            // someone else changed the project meanwhile (or the outline moved): catch up
            this.load();
        }
    }

    onConflict(result) {
        const conflict = result.conflict;
        const users = conflict.users || [];
        this.state.conflict = {
            count: conflict.tasks.length + conflict.gone.length + conflict.gone_links.length,
            users: users.join(", "),
            gone: conflict.gone.length + conflict.gone_links.length,
        };
        this.onBusChanged();
        this.announce(this.conflictMessage);
    }

    get conflictMessage() {
        const conflict = this.state.conflict;
        if (!conflict) {
            return "";
        }
        if (conflict.gone) {
            return _t("Some of what you changed was deleted meanwhile. Your change was not saved.");
        }
        return _t("%(who)s changed %(count)s of these tasks since you opened the plan. Your change was not saved yet.",
                  { who: conflict.users || _t("Someone"), count: conflict.count });
    }

    /** Conflict bar: "reload" drops my change and shows theirs; "keep" saves mine over theirs. */
    async resolveConflict(choice) {
        const gone = this.state.conflict?.gone;
        this.state.conflict = null;
        this.focusChart();  // the bar and its buttons go away: the keys work on the chart again
        if (choice === "keep" && !gone) {
            this.commandBus.keepMine();
        } else {
            this.commandBus.discard();
            await this.load({ force: true });
        }
        this.onBusChanged();
    }

    onFailed(error) {
        const message = error.data?.message || error.message || String(error);
        this.notification.add(message, { title: _t("The change was not saved"), type: "danger" });
        this.announce(_t("The change was not saved: %s", message));
        this.load({ force: true });
    }

    flash(taskIds) {
        this.flashIds.clear();
        for (const id of taskIds) {
            this.flashIds.add(id);
        }
        this.state.flash++;
        browser.clearTimeout(this.flashTimer);
        this.flashTimer = browser.setTimeout(() => {
            this.flashIds.clear();
            this.state.flash++;
        }, FLASH_MS);
    }

    announce(text) {
        // a new node each time, so screen readers repeat identical messages
        this.state.announcement = "";
        this.state.announcement = text;
    }

    /** One step later (+1) or earlier (-1) for the selected tasks; resize: move the finish only. */
    nudge(sign, { resize = false } = {}) {
        const zoomStep = this.viewport.pxPerDay >= 200 ? 3600 : null;
        const commands = [];
        for (const id of this.state.selection) {
            const task = this.store.byId.get(id);
            if (!this.can(task, resize ? "end" : "move") || !task.start) {
                continue;
            }
            const calendar = this.taskCalendar(task);
            const step = zoomStep || calendar.hoursPerDay * 3600;
            if (resize) {
                let end = sign > 0 ? calendar.addWorking(task.end, step)
                    : calendar.snapBackward(calendar.subWorking(task.end, step));
                if (end <= task.start) {
                    continue;
                }
                end = calendar.snapBackward(end);
                commands.push(new ResizeTask(id, end));
            } else {
                const moved = sign > 0 ? calendar.addWorking(task.start, step) : calendar.subWorking(task.start, step);
                const start = task.flags & FLAGS.MILESTONE ? calendar.snapInstant(moved) : calendar.snapForward(moved);
                commands.push(new MoveTask(id, start));
            }
        }
        this.execute(commands);
    }

    // --- links -----------------------------------------------------------

    /** Can pred -> succ be linked? {ok, reason}: same checks as the server, answered at once. */
    checkLink(predId, succId) {
        // asked on every pointer move of a link drag: remember the answer until the plan changes
        const key = `${predId}>${succId}@${this.store.revision}/${this.store.structure}/${!!this.state.conflict}`;
        if (this.lastLinkCheck?.key !== key) {
            this.lastLinkCheck = { key, result: this._checkLink(predId, succId) };
        }
        return this.lastLinkCheck.result;
    }

    _checkLink(predId, succId) {
        const store = this.store;
        const pred = store.byId.get(predId);
        const succ = store.byId.get(succId);
        if (!pred || !succ || predId === succId) {
            return { ok: false, reason: _t("A task cannot depend on itself.") };
        }
        if (!this.can(pred, "link") || !this.can(succ, "link")) {
            return { ok: false, reason: _t("This task cannot be linked here.") };
        }
        const isAncestor = (up, task) => {
            for (let node = task.parent; node; node = store.byId.get(node)?.parent) {
                if (node === up) {
                    return true;
                }
            }
            return false;
        };
        if (isAncestor(predId, succ) || isAncestor(succId, pred)) {
            return { ok: false, reason: _t("A task cannot be linked to its own parent task.") };
        }
        if (store.links.some((link) => (link.pred === predId && link.succ === succId)
                || (link.pred === succId && link.succ === predId))) {
            return { ok: false, reason: _t("These two tasks are already linked.") };
        }
        // a loop: can the successor already reach the predecessor?
        const seen = new Set([succId]);
        const stack = [succId];
        while (stack.length) {
            for (const link of store.outgoing.get(stack.pop()) || []) {
                if (link.succ === predId) {
                    return { ok: false, reason: _t("This link would create a loop.") };
                }
                if (!seen.has(link.succ)) {
                    seen.add(link.succ);
                    stack.push(link.succ);
                }
            }
        }
        // and through summary tasks, as the scheduler sees it
        try {
            const input = this.preview.input();
            if (input.tasks.has(predId) && input.tasks.has(succId)) {
                new Network(input.tasks, [...input.links, { id: 0, predecessor: predId, successor: succId, type: "fs" }]);
            }
        } catch (error) {
            if (error instanceof CycleError) {
                return { ok: false, reason: _t("This link would create a loop through a summary task.") };
            }
            throw error;
        }
        return { ok: true, reason: "" };
    }

    addLink(predId, succId, type = "fs") {
        const check = this.checkLink(predId, succId);
        if (!check.ok) {
            this.notification.add(check.reason, { type: "warning" });
            this.announce(check.reason);
            return false;
        }
        this.execute([new AddLink({ pred: predId, succ: succId, type })]);
        return true;
    }

    /** Link mode (toolbar or L): the selected task is the predecessor; pick the successor. */
    startLinkMode() {
        const from = this.state.selectedId;
        if (!from || !this.can(this.store.byId.get(from), "link")) {
            this.announce(_t("Select the predecessor first."));
            return;
        }
        this.state.linkFrom = from;
        const row = this.store.rowOf.get(from);
        this.state.linkTarget = this.store.rows[row + 1]?.id ?? null;
        this.announce(_t("Link from %s: choose the successor with the arrow keys and press Enter, or click it. Escape cancels.",
                         this.store.byId.get(from).name));
    }

    cancelLinkMode() {
        this.state.linkFrom = null;
        this.state.linkTarget = null;
    }

    finishLink(succId) {
        const from = this.state.linkFrom;
        this.cancelLinkMode();
        if (from && succId && this.addLink(from, succId)) {
            this.select(succId);
        }
    }

    removeSelectedLink() {
        const linkId = this.state.selectedLinkId;
        if (linkId && this.state.canPlan) {
            this.state.selectedLinkId = null;
            this.execute([new RemoveLink(linkId)]);
        }
    }

    // --- unscheduled inbox -----------------------------------------------

    /** Schedule a task from the inbox at a moment (default: today, or the project start if later). */
    scheduleTask(taskId, at = null) {
        const task = this.store.byId.get(taskId);
        if (!this.can(task, "schedule")) {
            return;
        }
        const meta = this.store.meta;
        const calendar = this.taskCalendar(task);
        const moment = at ?? Math.max(meta.now, meta.schedule_start || 0, meta.status_date || 0);
        const start = task.flags & FLAGS.MILESTONE ? calendar.snapInstant(moment) : calendar.snapForward(moment);
        const duration = task.duration || task.flags & FLAGS.MILESTONE ? null : 1;
        this.execute([new ScheduleTask(taskId, start, duration)]);
        this.select(taskId, { reveal: true });
    }

    // --- keyboard (plan 12, Phase 4 item 7) --------------------------------

    onKeydown(ev) {
        if (isField(ev.target) || this.state.status !== "ready") {
            return;
        }
        const key = ev.key;
        const mod = ev.ctrlKey || ev.metaKey;
        const rtl = this.viewport.rtl;
        const handled = () => {
            ev.preventDefault();
            ev.stopPropagation();
        };
        if (mod && key.toLowerCase() === "z") {
            handled();
            return ev.shiftKey ? this.redo() : this.undo();
        }
        if (mod && key.toLowerCase() === "y") {
            handled();
            return this.redo();
        }
        if (mod && key.toLowerCase() === "f") {
            handled();
            return this.bus.trigger("find");
        }
        if (mod || ev.altKey) {
            return;
        }
        if (this.state.linkFrom) {
            if (key === "ArrowDown" || key === "ArrowUp") {
                handled();
                const row = this.store.rowOf.get(this.state.linkTarget ?? this.state.linkFrom) ?? 0;
                const next = this.store.rows[Math.min(Math.max(row + (key === "ArrowDown" ? 1 : -1), 0),
                                                      this.store.rows.length - 1)];
                this.state.linkTarget = next.id;
                this.bus.trigger("reveal", { taskId: next.id });
                this.announce(next.name);
            } else if (key === "Enter") {
                handled();
                this.finishLink(this.state.linkTarget);
            } else if (key === "Escape") {
                handled();
                this.cancelLinkMode();
                this.announce(_t("Link cancelled."));
            }
            return;
        }
        switch (key) {
            case "ArrowDown":
            case "ArrowUp": {
                handled();
                const row = this.state.selectedId ? this.store.rowOf.get(this.state.selectedId) : -1;
                const next = this.store.rows[Math.min(Math.max((row ?? -1) + (key === "ArrowDown" ? 1 : -1), 0),
                                                      this.store.rows.length - 1)];
                if (next) {
                    this.select(next.id, { reveal: true, range: ev.shiftKey });
                    this.announce(next.name);
                }
                return;
            }
            case "ArrowRight":
            case "ArrowLeft": {
                handled();
                const later = (key === "ArrowRight") !== rtl;
                if (this.state.selection.length && this.state.canPlan) {
                    this.nudge(later ? 1 : -1, { resize: ev.shiftKey });
                } else {
                    this.bus.trigger("scroll-by", { dx: later ? 120 : -120 });
                }
                return;
            }
            case "Delete":
            case "Backspace":
                if (this.state.selectedLinkId) {
                    handled();
                    this.removeSelectedLink();
                }
                return;
            case "Escape":
                if (this.state.selection.length || this.state.selectedLinkId) {
                    handled();
                    this.select(null);
                }
                return;
            case "Enter":
                if (this.state.selectedId) {
                    handled();
                    this.state.showInspector = true;
                    this.bus.trigger("inspect");
                }
                return;
            case "+":
            case "=":
                handled();
                return this.zoomStep(1.5);
            case "-":
                handled();
                return this.zoomStep(1 / 1.5);
            case "l":
            case "L":
                handled();
                return this.startLinkMode();
            case "t":
            case "T":
                handled();
                return this.goToday();
        }
    }

    /** Find a task by name: the next match after the selected one. */
    find(text) {
        const needle = (text || "").trim().toLowerCase();
        if (!needle) {
            return;
        }
        const tasks = this.store.tasks;
        const current = tasks.findIndex((task) => task.id === this.state.selectedId);
        for (let i = 1; i <= tasks.length; i++) {
            const task = tasks[(current + i) % tasks.length];
            if (task.name.toLowerCase().includes(needle) || task.wbs === needle) {
                // expand the summaries above it
                for (let parent = task.parent; parent; parent = this.store.byId.get(parent)?.parent) {
                    this.store.collapsed.delete(parent);
                }
                this.store.rebuildRows();
                this.state.revision++;
                this.select(task.id, { reveal: true });
                this.announce(task.name);
                return;
            }
        }
        this.announce(_t("No task matches “%s”.", text));
    }

    // ------------------------------------------------------------------
    // saved view (tk.gantt.view.config)
    // ------------------------------------------------------------------

    touchView() {
        this.viewDirty = true;
        this.saveView();
    }

    flushView() {
        if (this.viewDirty) {
            this.saveView.cancel?.();
            return this._saveView();
        }
    }

    _saveView() {
        if (!this.state.projectId || this.state.status !== "ready") {
            return;
        }
        this.viewDirty = false;
        const values = {
            zoom: this.state.zoom,
            show_critical: this.state.showCritical,
            show_links: this.state.showLinks,
            show_baseline: this.state.showBaseline,
            show_float: this.state.showFloat,
            show_workload: this.state.showWorkload,
            theme_id: this.state.themeId || false,
            ui_state: {
                px_per_day: this.state.pxPerDay,
                grid_width: this.state.gridWidth,
                column_widths: this.state.columnWidths,
                workload_height: this.state.workloadHeight,
                collapsed: [...this.store.collapsed],
                scroll_ts: Math.round(this.viewport.xToTime(this.viewport.rtl ? this.viewport.width : 0)),
            },
        };
        return this.orm.silent.call("tk.gantt.payload", "gantt_neo_save_view", [this.state.projectId, values])
            .catch(() => {});  // a saved view is a convenience: never bother the user
    }

    get emptyMessage() {
        return _t("No project with tasks yet. Create a project and some tasks, then come back.");
    }

    get unscheduledCount() {
        return this.store.tasks.reduce((count, task) => count + (task.flags & FLAGS.UNSCHEDULED ? 1 : 0), 0);
    }
}

registry.category("actions").add("tk_gantt_neo.gantt", GanttNeoAction);
