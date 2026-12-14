/**
 * ISO Dashboard (client action "tk_iso_dashboard"): the HTML design of docs/ui_demo/iso_dashboard_demo.html in the
 * web client. Every number comes from one call, /tk_iso_compliance/dashboard/data, computed on the server as the
 * viewing user; each figure, bar and row opens exactly the records behind it. The colours are chosen in
 * Settings > ISO Compliance > Look > Dashboard Colours (no picker here); Odoo's own navbar holds the company switcher.
 */
import { Component, onMounted, onPatched, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { loadCSS, loadJS } from "@web/core/assets";
import { DateTimeInput } from "@web/core/datetime/datetime_input";
import { _t } from "@web/core/l10n/translation";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { bindMethods } from "@tk_iso_compliance/fields/bind_methods";

const { DateTime } = luxon;

const ECHARTS_URLS = [
    "https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js",
    "https://unpkg.com/echarts@5.5.1/dist/echarts.min.js",
];
const FONT_URL = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap";
const STORE = "tk_iso_dashboard_rail";

/* The single source of the statuses, the coloured lines on charts and the status icons. dir "high": higher is worse.
   The complaint promises, the supplier answer time and the minimum supplier score come from Settings (meta). */
const THRESHOLDS = {
    readiness: { warn: 85, bad: 70, dir: "low" },
    gapsPerWeek: { warn: 3, bad: 6, dir: "high" },
    copq: { warn: 2, bad: 4, dir: "high" },
    capaOverdue: { warn: 10, bad: 20, dir: "high" },
    containDays: { warn: 2, bad: 5, dir: "high" },
    repeatRate: { warn: 10, bad: 20, dir: "high" },
    effectiveness: { warn: 80, bad: 60, dir: "low" },
    ageing90: { warn: 10, bad: 25, dir: "high" },
    costPerNc: { warn: 2000, bad: 3000, dir: "high" },
    ackOnTime: { warn: 95, bad: 85, dir: "low" },
    answerOnTime: { warn: 90, bad: 75, dir: "low" },
    complaintsPer100: { warn: 2.0, bad: 2.5, dir: "high" },
    satisfaction: { warn: 80, bad: 65, dir: "low" },
    justified: { warn: 60, bad: 75, dir: "high" },
    ppm: { warn: 500, bad: 2000, dir: "high" },
    otd: { warn: 95, bad: 90, dir: "low" },
    valueAtRisk: { warn: 1, bad: 5, dir: "high" },
    scarOverdue: { warn: 10, bad: 25, dir: "high" },
    top3Share: { warn: 50, bad: 70, dir: "high" },
    supplierScore: { warn: 70, bad: 60, dir: "low" },
    defectsPer1k: { warn: 3.5, bad: 5, dir: "high" },
    moDefect: { warn: 5, bad: 10, dir: "high" },
    quarantine: { warn: 10000, bad: 50000, dir: "high" },
    scrapPer1k: { warn: 400, bad: 600, dir: "high" },
    riskAbove: { warn: 10, bad: 20, dir: "high" },
    riskReduction: { warn: 30, bad: 15, dir: "low" },
    nearMiss: { warn: 10, bad: 3, dir: "low" },
    ltifr: { warn: 2, bad: 4, dir: "high" },
    oblOverdue: { warn: 5, bad: 15, dir: "high" },
    competence: { warn: 90, bad: 80, dir: "low" },
    qualExpiring: { warn: 5, bad: 12, dir: "high" },
    readRate: { warn: 90, bad: 75, dir: "low" },
    calibCompliance: { warn: 98, bad: 95, dir: "low" },
    calibNoRequest: { warn: 10, bad: 30, dir: "high" },
};

export function statusOf(th, value) {
    const t = THRESHOLDS[th];
    if (value === null || value === undefined) {
        return "none";
    }
    if (!t) {
        return "plain"; // a figure without a warning line has a value but no status chip
    }
    if (t.dir === "high") {
        return value >= t.bad ? "bad" : value >= t.warn ? "warn" : "good";
    }
    return value <= t.bad ? "bad" : value < t.warn ? "warn" : "good";
}

export class IsoDashboard extends Component {
    static template = "tk_iso_compliance.Dashboard";
    static components = { DateTimeInput };
    static props = { ...standardActionServiceProps };

    setup() {
        bindMethods(this);
        this.root = useRef("root");
        this.action = useService("action");
        this.currentSections = [
            { id: "overview", group: _t("Overview"), icon: "home", label: _t("Overview"), title: _t("Overview"),
              sub: _t("Where your management system stands today") },
            { id: "problems", group: _t("Operations"), icon: "alert", label: _t("Problem Control"),
              title: _t("Problem Control"), sub: _t("Are problems contained fast and fixed for good?") },
            { id: "customers", group: _t("Operations"), icon: "chat", label: _t("Customer Response"),
              title: _t("Customer Response"), sub: _t("Do customers hear back on time, and are they satisfied?") },
            { id: "suppliers", group: _t("Operations"), icon: "truck", label: _t("Supplier Quality"),
              title: _t("Supplier Quality & Risk"), sub: _t("Which suppliers to keep ordering from, and which to review first") },
            { id: "production", group: _t("Operations"), icon: "factory", label: _t("Production & Delivery"),
              title: _t("Production & Delivery"), sub: _t("How many defects leave the plant, and where they come from") },
            { id: "risk", group: _t("Assurance"), icon: "helmet", label: _t("Risk, Safety & Obligations"),
              title: _t("Risk, Safety & Obligations"), sub: _t("Are risks, people's safety and legal duties under control?") },
            { id: "people", group: _t("Assurance"), icon: "gauge", label: _t("People, Documents & Instruments"),
              title: _t("People, Documents & Instruments"), sub: _t("Are people qualified, documents read and instruments trusted?") },
        ];
        this.periods = [
            ["today", _t("Today")], ["week", _t("Week")], ["month", _t("Month")], ["quarter", _t("Quarter")],
            ["year", _t("Year")], ["all", _t("All time")], ["custom", _t("Custom")],
        ];
        this.statusWord = { good: _t("On track"), warn: _t("Watch"), bad: _t("Act now"), none: _t("No data") };
        this.recordNames = { "tk.iso.nonconformity": _t("Nonconformity"), "tk.iso.audit": _t("Audit"),
                             "tk.iso.calibration": _t("Calibration"), "tk.iso.complaint": _t("Complaint") };
        const c1 = "var(--c1)";
        const c2 = "var(--c2)";
        const soft = (share) => `color-mix(in srgb, var(--c1) ${share}%, transparent)`;
        /* the words of every chart card: title, what it shows, legend [label, colour] */
        this.text = {
            severity: { title: _t("Nonconformities by severity"), sub: _t("Raised per period, with the 6-period average"),
                        legend: [[_t("Minor"), soft(35)], [_t("Major"), "var(--warn)"], [_t("Critical"), "var(--bad)"], [_t("6-period average"), c2]] },
            contain: { title: _t("Days to contain, by process"), sub: _t("Median days from detection to verified containment") },
            ageing: { title: _t("Open actions by age"), sub: _t("How long corrective actions have been open") },
            groups: { title: _t("Complaints per 100 orders, by product"), sub: _t("Which product families trigger complaints") },
            groupsProcess: { title: _t("Complaints by process"), sub: _t("Where complaints come from") },
            times: { title: _t("Time to acknowledge and answer"), sub: _t("Average per period against the promises in Settings"),
                     legend: [[_t("Hours to acknowledge"), c1], [_t("Days to answer"), c2]] },
            scatter: { title: _t("Does answering fast keep customers happy?"), sub: _t("Each dot is an answered complaint: days to answer and the customer's score") },
            defects: { title: _t("Defects by supplier"), sub: _t("Parts per million received, worst first") },
            defectsCount: { title: _t("Defects by supplier"), sub: _t("Nonconformities per supplier") },
            quadrant: { title: _t("Score against on-time delivery"), sub: _t("Bubble size is what you buy from them") },
            reasons: { title: _t("Why purchase value is at risk"), sub: _t("Open orders with suppliers that need review") },
            reasonsCount: { title: _t("Why suppliers need review"), sub: _t("Suppliers by reason") },
            per1k: { title: _t("Defects per 1,000 units shipped"), sub: _t("Against the 6-period average and the warning line"),
                     legend: [[_t("Defects per 1,000"), c1], [_t("6-period average"), c2]] },
            pareto: { title: _t("Where defects come from"), sub: _t("Nonconformities by product, with the running share") },
            dispositions: { title: _t("What happened to the bad parts"), sub: _t("Decisions carried out on nonconforming product"),
                            legend: [[_t("Rework"), c1], [_t("Scrap"), "var(--bad)"], [_t("Use as is"), soft(40)], [_t("Return to supplier"), c2]] },
            risks: { title: _t("How much treatment takes out of each risk"), sub: _t("Score before treatment (right end) and after (left end)"),
                     legend: [[_t("Before treatment"), "var(--bad)"], [_t("After treatment"), "var(--good)"]] },
            incidents: { title: _t("Incidents by type"), sub: _t("Near misses should outnumber injuries by far"),
                         legend: [[_t("Near miss"), soft(50)], [_t("First aid"), "var(--warn)"], [_t("Lost time"), "var(--bad)"]] },
            obligations: { title: _t("Legal and other obligations"), sub: _t("Result of the latest compliance evaluation") },
            coverage: { title: _t("Competence coverage by role"), sub: _t("Required skills held, with the 90% line") },
            reading: { title: _t("Read and understood, by document type"), sub: _t("Confirmations on effective versions") },
            calibration: { title: _t("Calibrations due in the next 8 weeks"), sub: _t("Whether a maintenance request is already open"),
                           legend: [[_t("Request open"), c1], [_t("No request yet"), c2]] },
            calibrationDue: { title: _t("Calibrations due in the next 8 weeks"), sub: _t("Instruments coming due, week by week") },
        };
        let collapsed = false;
        try {
            collapsed = window.localStorage.getItem(STORE) === "1";
        } catch {
            collapsed = false;
        }
        this.state = useState({
            data: null, loading: true, error: false, period: "month", section: "overview", drawer: false,
            collapsed, flowSev: "all", rdStd: "all", rdView: "chart",
            customFrom: DateTime.now().minus({ days: 89 }).startOf("day"), customTo: DateTime.now().startOf("day"),
        });
        this.charts = {};
        this.needDraw = false;
        this.onResize = () => {
            clearTimeout(this.resizeTimer);
            this.resizeTimer = setTimeout(() => this.resizeCharts(), 150);
        };
        onWillStart(async () => {
            loadCSS(FONT_URL).catch(() => {});
            await Promise.all([this.loadCharts(), this.load()]);
        });
        onMounted(() => {
            window.addEventListener("resize", this.onResize);
            this.draw();
        });
        onPatched(() => {
            if (this.needDraw) {
                this.draw();
            }
        });
        onWillUnmount(() => {
            window.removeEventListener("resize", this.onResize);
            clearTimeout(this.resizeTimer);
            this.disposeCharts();
        });
    }

    // ------------------------------------------------------------------
    // Data
    // ------------------------------------------------------------------
    async loadCharts() {
        if (window.echarts) {
            return;
        }
        for (const url of ECHARTS_URLS) {
            try {
                await loadJS(url);
                if (window.echarts) {
                    return;
                }
            } catch {
                // try the next mirror
            }
        }
    }

    async load() {
        this.state.loading = true;
        // the companies ticked in the company switcher
        const params = { period: this.state.period, context: user.context };
        if (this.state.period === "custom") {
            params.date_from = this.state.customFrom.toISODate();
            params.date_to = this.state.customTo.toISODate();
        }
        try {
            this.state.data = await rpc("/tk_iso_compliance/dashboard/data", params);
            this.state.error = false;
        } catch (error) {
            this.state.error = true;
            console.error(error);
        }
        this.state.loading = false;
        this.needDraw = true;
    }

    get data() {
        return this.state.data || { sections: {}, labels: [], meta: { currency: {}, settings: {} }, period: {} };
    }

    get currentSec() {
        return this.data.sections[this.state.section] || null;
    }

    get theme() {
        return this.data.meta.theme || "pine_l";
    }

    get themeMode() {
        return this.theme.endsWith("_d") ? "dark" : "light";
    }

    get visibleSections() {
        return this.currentSections.filter((section) => this.data.sections[section.id]);
    }

    get current() {
        return this.currentSections.find((section) => section.id === this.state.section) || this.currentSections[0];
    }

    get greeting() {
        const hour = new Date().getHours();
        const name = (this.data.meta.user || "").split(" ")[0];
        const hello = hour < 12 ? _t("Good morning") : hour < 18 ? _t("Good afternoon") : _t("Good evening");
        return name ? `${hello}, ${name}` : hello;
    }

    badgeOf(id) {
        const sections = this.data.sections;
        const queue = { problems: sections.problems?.queue, suppliers: sections.suppliers?.queue,
                        people: sections.people?.queue }[id];
        if (queue && queue.length) {
            return { count: queue.length, tone: id === "people" ? "warn" : "bad" };
        }
        return null;
    }

    // ------------------------------------------------------------------
    // Navigation and filters
    // ------------------------------------------------------------------
    goTo(id) {
        this.state.section = id;
        this.state.drawer = false;
        this.needDraw = true;
        const canvas = this.root.el?.querySelector(".tkd-canvas");
        if (canvas) {
            canvas.scrollTop = 0;
        }
    }

    toggleRail() {
        this.state.collapsed = !this.state.collapsed;
        try {
            window.localStorage.setItem(STORE, this.state.collapsed ? "1" : "0");
        } catch {
            // the collapsed rail is only a convenience
        }
        setTimeout(() => this.resizeCharts(), 360);
    }

    async setPeriod(key) {
        this.state.period = key;
        if (key !== "custom") {
            await this.load();
        }
    }

    setCustomFrom(value) {
        if (value) {
            this.state.customFrom = value;
        }
    }

    setCustomTo(value) {
        if (value) {
            this.state.customTo = value;
        }
    }

    async applyCustom() {
        await this.load();
    }

    setFlow(key) {
        this.state.flowSev = key;
        this.needDraw = true;
    }

    setReadinessStandard(ev) {
        this.state.rdStd = ev.target.value;
        this.needDraw = true;
    }

    setReadinessView(view) {
        this.state.rdView = view;
        this.needDraw = view === "chart";
    }

    // ------------------------------------------------------------------
    // Opening records
    // ------------------------------------------------------------------
    open(target) {
        if (!target || !target.ids || !target.ids.length) {
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            name: target.name,
            res_model: target.model,
            domain: [["id", "in", target.ids]],
            views: [[false, "list"], [false, "form"]],
            target: "current",
            context: { create: false },
        });
    }

    openDrawer() {
        this.state.drawer = true;
    }

    closeDrawer() {
        this.state.drawer = false;
    }

    onKey(ev, target) {
        if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this.open(target);
        }
    }

    newRecord(model) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: this.recordNames[model],
            res_model: model,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openStep(step) {
        this.action.doAction(step.action);
    }

    async onboarding(step) {
        await rpc("/tk_iso_compliance/dashboard/onboarding", { step, context: user.context });
        await this.load();
    }

    exportCsv() {
        const rows = [[_t("Section"), _t("Measure"), _t("Value"), _t("Before"), _t("Status")]];
        for (const section of this.visibleSections) {
            const sec = this.data.sections[section.id];
            const list = section.id === "overview" ? sec?.strip || [] : sec?.kpis || [];
            for (const kpi of list) {
                rows.push([section.title, kpi.title, this.plain(kpi.unit, kpi.value), this.plain(kpi.unit, kpi.prev),
                           this.statusWord[this.kpiStatus(kpi)]]);
            }
        }
        const csv = rows.map((row) => row.map((cell) => `"${String(cell ?? "").replace(/"/g, '""')}"`).join(",")).join("\n");
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
        link.download = `iso-dashboard-${this.data.period.date_from}-${this.data.period.date_to}.csv`;
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }

    // ------------------------------------------------------------------
    // Formatting
    // ------------------------------------------------------------------
    money(value, compact = true) {
        const currency = this.data.meta.currency || {};
        if (value === null || value === undefined) {
            return "—";
        }
        const n = Math.abs(value);
        let text;
        if (compact && n >= 1e6) {
            text = (n / 1e6).toFixed(2) + "M";
        } else if (compact && n >= 1e4) {
            text = (n / 1e3).toFixed(1) + "K";
        } else {
            text = Math.round(n).toLocaleString();
        }
        text = (value < 0 ? "-" : "") + text;
        return currency.position === "after" ? `${text} ${currency.symbol || ""}` : `${currency.symbol || ""}${text}`;
    }

    /** [main text, small unit] of a figure */
    fmt(unit, value) {
        if (value === null || value === undefined) {
            return ["—", ""];
        }
        switch (unit) {
            case "pct": return [value.toFixed(1) + "%", ""];
            case "money": return [this.money(value), ""];
            case "int": return [Math.round(value).toLocaleString(), ""];
            case "days": return [value.toFixed(1), _t("days")];
            case "ratio": return [value.toFixed(1), ": 1"];
            case "ppm": return [Math.round(value).toLocaleString(), _t("PPM")];
            case "score": return [String(Math.round(value)), "/ 100"];
            case "perwk": return [value.toFixed(1), _t("/ week")];
            default: return [(Math.round(value * 100) / 100).toLocaleString(), ""];
        }
    }

    plain(unit, value) {
        const [main, small] = this.fmt(unit, value);
        return small ? `${main} ${small}` : main;
    }

    kpiStatus(kpi) {
        return statusOf(kpi.th, kpi.thv !== null && kpi.thv !== undefined ? kpi.thv : kpi.value);
    }

    /** {cls, text} of the change against the period before; percentage figures move in points */
    delta(kpi) {
        if (this.data.period.compare === false) {
            return null;            // all time: there is nothing before it
        }
        if (kpi.prev === null || kpi.prev === undefined || kpi.value === null || kpi.value === undefined) {
            return null;
        }
        const d = kpi.value - kpi.prev;
        const t = THRESHOLDS[kpi.th];
        const better = t ? (t.dir === "high" ? d < 0 : d > 0) : d >= 0;
        const flat = kpi.unit === "pct" ? Math.abs(d) < 0.05 : Math.abs(d) < 1e-9 || (kpi.prev && Math.abs(d / kpi.prev) < 0.002);
        const size = kpi.unit === "pct" ? Math.abs(d).toFixed(1) + " " + _t("pts")
            : kpi.prev ? Math.abs((d / kpi.prev) * 100).toFixed(1) + "%" : "";
        if (!size) {
            return null;
        }
        return { cls: flat ? "flat" : better ? "up" : "down", text: (flat ? "■ " : d >= 0 ? "▲ " : "▼ ") + size };
    }

    vsText() {
        if (this.data.period.key === "today") {
            return _t("vs yesterday");
        }
        return _t("vs last %(word)s", { word: this.data.period.word || "" });
    }

    spark(values, width = 84, height = 34) {
        const points = (values || []).map((value, index) => [index, value]).filter((p) => p[1] !== null && p[1] !== undefined);
        if (points.length < 2) {
            return null;
        }
        const ys = points.map((p) => p[1]);
        const low = Math.min(...ys);
        const range = Math.max(...ys) - low || 1;
        const last = (values.length - 1) || 1;
        const xy = points.map(([index, value]) => [2 + (index / last) * (width - 4), height - 4 - ((value - low) / range) * (height - 10)]);
        const line = xy.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
        const end = xy[xy.length - 1];
        return { line, area: `${line} L${end[0].toFixed(1)} ${height} L${xy[0][0].toFixed(1)} ${height}Z`, x: end[0], y: end[1],
                 w: width, h: height };
    }

    /** a series chart has something to draw (otherwise its card says so) */
    hasValues(...lists) {
        return lists.some((list) => (list || []).some((value) => value !== null && value !== undefined));
    }

    pct(part, total) {
        return total ? Math.round((part / total) * 1000) / 10 : 0;
    }

    ringOffset(score, radius) {
        const circumference = 2 * Math.PI * radius;
        return { dash: circumference.toFixed(1), offset: (circumference * (1 - Math.min(100, Math.max(0, score || 0)) / 100)).toFixed(1) };
    }

    costColor(key) {
        return { prevention: "var(--c1)", appraisal: "color-mix(in srgb, var(--c1) 55%, transparent)",
                 internal_failure: "color-mix(in srgb, var(--c2) 70%, transparent)", external_failure: "var(--c2)" }[key];
    }

    costChange() {
        const cost = this.currentSec?.cost;
        if (!cost || !cost.prev) {
            return "—";
        }
        return (cost.total <= cost.prev ? "▼ " : "▲ ") + Math.abs((cost.total / cost.prev - 1) * 100).toFixed(1) + "%";
    }

    costTotal() {
        return this.currentSec?.cost ? this.currentSec.cost.total : 0;
    }

    readinessChapters() {
        const overview = this.data.sections.overview;
        if (!overview) {
            return [];
        }
        return this.state.rdStd === "all" ? overview.chapters : overview.chapters_by_std[this.state.rdStd] || [];
    }

    readinessScore() {
        const overview = this.data.sections.overview;
        if (!overview) {
            return null;
        }
        if (this.state.rdStd === "all") {
            return overview.strip.find((kpi) => kpi.key === "readiness")?.value ?? null;
        }
        return overview.standards.find((std) => String(std.id) === this.state.rdStd)?.score ?? null;
    }

    flow() {
        const overview = this.data.sections.overview;
        return overview ? overview.flow[this.state.flowSev === "major" ? "serious" : "all"] : null;
    }

    attentionCounts() {
        const items = this.data.sections.overview?.attention || [];
        return _t("%(bad)s to act on now · %(warn)s to watch", {
            bad: items.filter((item) => item.tone === "bad").length,
            warn: items.filter((item) => item.tone === "warn").length,
        });
    }

    reasonValue(reason) {
        return this.currentSec.money ? this.money(reason.value) : String(reason.value);
    }

    // ------------------------------------------------------------------
    // Charts (ECharts, themed from the CSS values of the root, every part clickable)
    // ------------------------------------------------------------------
    css(name) {
        const root = this.root.el;
        return root ? getComputedStyle(root).getPropertyValue(name).trim() : "";
    }

    alpha(color, a) {
        if (!color || !color.startsWith("#")) {
            return color;
        }
        const h = color.replace("#", "");
        const n = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
        return `rgba(${parseInt(n.slice(0, 2), 16)},${parseInt(n.slice(2, 4), 16)},${parseInt(n.slice(4, 6), 16)},${a})`;
    }

    axis() {
        return {
            axisLine: { lineStyle: { color: this.css("--tx3") } },
            axisTick: { show: false },
            axisLabel: { color: this.css("--tx2"), fontSize: 11, fontFamily: "Inter, system-ui, sans-serif", hideOverlap: true },
            splitLine: { lineStyle: { color: this.css("--surf3"), type: "dashed" } },
        };
    }

    tip(extra) {
        return Object.assign({
            backgroundColor: this.css("--surf"), borderColor: this.css("--tx3"), borderWidth: 1,
            textStyle: { color: this.css("--tx"), fontFamily: "Inter, system-ui, sans-serif", fontSize: 12.5 },
            padding: [10, 12], extraCssText: "border-radius:12px;box-shadow:0 16px 38px -14px rgba(0,0,0,.35);",
        }, extra || {});
    }

    grid(extra) {
        return Object.assign({ left: 6, right: 14, top: 22, bottom: 6, containLabel: true }, extra || {});
    }

    threshold(th, axis = "y", fmt = null) {
        const t = THRESHOLDS[th];
        const line = (value, tone, word) => ({
            [axis + "Axis"]: value, lineStyle: { color: this.css(tone), type: [5, 4], width: 1.2 },
            label: { formatter: fmt ? fmt(value) : word, color: this.css(tone), fontSize: 10.5,
                     position: axis === "x" ? "end" : "insideEndTop" },
        });
        return { symbol: "none", silent: true, data: [line(t.warn, "--warn", _t("Watch")), line(t.bad, "--bad", _t("Act now"))] };
    }

    tone(status, fallback) {
        return status === "good" || status === "none" ? fallback : this.css(status === "warn" ? "--warn" : "--bad");
    }

    rolling(values, size) {
        return values.map((_value, index) => {
            const part = values.slice(Math.max(0, index - size + 1), index + 1).filter((v) => v !== null && v !== undefined);
            return part.length ? Math.round((part.reduce((a, b) => a + b, 0) / part.length) * 100) / 100 : null;
        });
    }

    mount(id, option, targets) {
        const element = this.root.el?.querySelector(`[data-chart="${id}"]`);
        if (!element || !window.echarts) {
            return;
        }
        try {
            this.charts[id]?.dispose();
            const chart = window.echarts.init(element, null, { renderer: "svg" });
            chart.setOption(Object.assign({ textStyle: { fontFamily: "Inter, system-ui, sans-serif" }, animationDuration: 700 }, option));
            chart.on("click", (params) => this.open(targets ? targets(params) : null));
            this.charts[id] = chart;
        } catch (error) {
            console.error("ISO dashboard chart", id, error);
        }
    }

    disposeCharts() {
        for (const chart of Object.values(this.charts)) {
            try {
                chart.dispose();
            } catch {
                // already gone
            }
        }
        this.charts = {};
    }

    resizeCharts() {
        for (const chart of Object.values(this.charts)) {
            try {
                chart.resize();
            } catch {
                // a chart of another section
            }
        }
    }

    draw() {
        this.needDraw = false;
        this.disposeCharts();
        if (!this.state.data || !window.echarts || !this.currentSec) {
            return;
        }
        const builder = this[`draw_${this.state.section}`];
        // a short delay lets the section's entrance settle before ECharts measures it
        setTimeout(() => {
            try {
                builder?.call(this, this.currentSec);
            } catch (error) {
                console.error("ISO dashboard charts", error);
            }
        }, 50);
        setTimeout(() => this.resizeCharts(), 360);
    }

    draw_overview(sec) {
        const c1 = this.css("--c1");
        const c2 = this.css("--c2");
        const chapters = this.readinessChapters();
        if (this.state.rdView === "chart" && chapters.length) {
            const names = chapters.map((ch) => (ch.no ? ch.no + " " : "") + (ch.title || ""));
            this.mount("readiness", {
                grid: this.grid({ right: 20 }), tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow" } }),
                legend: { show: false },
                xAxis: { type: "value", ...this.axis() },
                yAxis: { type: "category", inverse: true, data: names, ...this.axis(),
                         axisLabel: { ...this.axis().axisLabel, width: 180, overflow: "truncate" } },
                series: [
                    { name: _t("Ready"), type: "bar", stack: "r", barMaxWidth: 18, data: chapters.map((ch) => ch.ready),
                      itemStyle: { color: c1 } },
                    { name: _t("Partly"), type: "bar", stack: "r", data: chapters.map((ch) => ch.partial),
                      itemStyle: { color: this.alpha(c2, 0.55) } },
                    { name: _t("Gap"), type: "bar", stack: "r", data: chapters.map((ch) => ch.gap),
                      itemStyle: { color: c2, borderRadius: [0, 5, 5, 0] } },
                ],
            }, (p) => chapters[p.dataIndex]?.open);
        }
        const flow = this.flow();
        if (flow) {
            const last = flow.raised.length - 1;
            const bar = (color, i) => (i === last
                ? new window.echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color }, { offset: 1, color: this.alpha(color, 0.5) }])
                : this.alpha(color, 0.75));
            this.mount("flow", {
                grid: this.grid({ top: 16 }),
                tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow", shadowStyle: { color: this.alpha(c2, 0.08) } } }),
                xAxis: { type: "category", data: this.data.labels, ...this.axis(), splitLine: { show: false } },
                yAxis: [{ type: "value", minInterval: 1, ...this.axis() },
                        { type: "value", minInterval: 1, ...this.axis(), splitLine: { show: false }, axisLabel: { show: false } }],
                series: [
                    { name: _t("Raised"), type: "bar", barMaxWidth: 16, barGap: "25%",
                      data: flow.raised.map((item, i) => ({ value: item.count, itemStyle: { borderRadius: [5, 5, 0, 0], color: bar(c1, i) } })) },
                    { name: _t("Closed"), type: "bar", barMaxWidth: 16,
                      data: flow.closed.map((item, i) => ({ value: item.count, itemStyle: { borderRadius: [5, 5, 0, 0], color: bar(c2, i) } })) },
                    { name: _t("Open backlog"), type: "line", yAxisIndex: 1, smooth: 0.4, symbol: "circle", symbolSize: 5,
                      data: flow.backlog, lineStyle: { width: 1.6, color: this.css("--tx2"), type: [3, 3] },
                      itemStyle: { color: this.css("--tx2") } },
                ],
            }, (p) => (p.seriesIndex === 0 ? flow.raised : p.seriesIndex === 1 ? flow.closed : [])[p.dataIndex]);
        }
    }

    draw_problems(sec) {
        const c1 = this.css("--c1");
        const s = sec.severity;
        const totals = s.minor.map((item, i) => item.count + s.major[i].count + s.critical[i].count);
        this.mount("severity", {
            grid: this.grid(), tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow" } }),
            xAxis: { type: "category", data: this.data.labels, ...this.axis(), splitLine: { show: false } },
            yAxis: { type: "value", minInterval: 1, ...this.axis() },
            series: [
                { name: _t("Minor"), type: "bar", stack: "s", barMaxWidth: 26, data: s.minor.map((i) => i.count), itemStyle: { color: this.alpha(c1, 0.35) } },
                { name: _t("Major"), type: "bar", stack: "s", data: s.major.map((i) => i.count), itemStyle: { color: this.css("--warn") } },
                { name: _t("Critical"), type: "bar", stack: "s", data: s.critical.map((i) => i.count), itemStyle: { color: this.css("--bad"), borderRadius: [5, 5, 0, 0] } },
                { name: _t("6-period average"), type: "line", smooth: 0.4, showSymbol: false, data: this.rolling(totals, 6),
                  lineStyle: { color: this.css("--c2"), width: 2 }, itemStyle: { color: this.css("--c2") } },
            ],
        }, (p) => [s.minor, s.major, s.critical][p.seriesIndex]?.[p.dataIndex]);
        if (sec.contain.length) {
            this.mount("contain", {
                grid: this.grid({ right: 40 }),
                tooltip: this.tip({ trigger: "item", formatter: (p) => `${p.name}<br><b>${p.value} ${_t("days")}</b>` }),
                xAxis: { type: "value", ...this.axis() },
                yAxis: { type: "category", data: sec.contain.map((item) => item.name), ...this.axis() },
                series: [{ type: "bar", barMaxWidth: 18,
                    data: sec.contain.map((item) => ({ value: item.value,
                        itemStyle: { borderRadius: [0, 6, 6, 0], color: this.tone(statusOf("containDays", item.value), this.css("--good")) } })),
                    label: { show: true, position: "right", color: this.css("--tx2"), fontSize: 11, formatter: (p) => `${p.value} ${_t("d")}` },
                    markLine: this.threshold("containDays", "x", (v) => `${v} ${_t("d")}`) }],
            }, (p) => sec.contain[p.dataIndex]?.open);
        }
        const colours = [this.alpha(c1, 0.45), this.alpha(c1, 0.7), this.css("--warn"), this.css("--bad")];
        this.mount("ageing", {
            grid: this.grid(), tooltip: this.tip({ trigger: "item" }),
            xAxis: { type: "category", data: sec.ageing.map((a) => a.name), ...this.axis(), splitLine: { show: false },
                     axisLabel: { ...this.axis().axisLabel, interval: 0, hideOverlap: false } },
            yAxis: { type: "value", minInterval: 1, ...this.axis() },
            series: [{ type: "bar", barMaxWidth: 46, data: sec.ageing.map((a, i) => ({ value: a.open.count, itemStyle: { borderRadius: [7, 7, 0, 0], color: colours[i] } })),
                       label: { show: true, position: "top", color: this.css("--tx2"), fontSize: 11 } }],
        }, (p) => sec.ageing[p.dataIndex]?.open);
    }

    draw_customers(sec) {
        const c1 = this.css("--c1");
        const c2 = this.css("--c2");
        const settings = this.data.meta.settings;
        if (sec.groups.length) {
            const average = sec.groups.reduce((a, g) => a + g.value, 0) / sec.groups.length;
            this.mount("groups", {
                grid: this.grid(), tooltip: this.tip({ trigger: "item" }),
                xAxis: { type: "category", data: sec.groups.map((g) => g.name), ...this.axis(), splitLine: { show: false },
                         axisLabel: { ...this.axis().axisLabel, interval: 0, hideOverlap: false, width: 90, overflow: "break" } },
                yAxis: { type: "value", ...this.axis() },
                series: [{ type: "bar", barMaxWidth: 40,
                    data: sec.groups.map((g, i) => ({ value: g.value, itemStyle: { borderRadius: [7, 7, 0, 0],
                        color: i === 0 ? new window.echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: c2 }, { offset: 1, color: this.alpha(c2, 0.5) }])
                            : this.alpha(c1, Math.max(0.35, 0.75 - i * 0.08)) } })),
                    label: { show: true, position: "top", color: this.css("--tx2"), fontSize: 11 },
                    markLine: { symbol: "none", silent: true, data: [{ yAxis: Math.round(average * 100) / 100,
                        lineStyle: { color: this.css("--tx2"), type: [5, 4] },
                        label: { formatter: _t("Average"), color: this.css("--tx2"), fontSize: 10.5, position: "insideEndTop" } }] } }],
            }, (p) => sec.groups[p.dataIndex]?.open);
        }
        this.mount("times", {
            grid: this.grid({ right: 18 }), tooltip: this.tip({ trigger: "axis" }),
            xAxis: { type: "category", boundaryGap: false, data: this.data.labels, ...this.axis(), splitLine: { show: false } },
            // each axis reaches its promise, so the promise line is always drawn
            yAxis: [{ type: "value", name: _t("hours"), nameTextStyle: { color: this.css("--tx2"), fontSize: 10.5 }, ...this.axis(),
                      max: (v) => Math.max(v.max, settings.ack_hours) },
                    { type: "value", name: _t("days"), nameTextStyle: { color: this.css("--tx2"), fontSize: 10.5 }, ...this.axis(), splitLine: { show: false },
                      max: (v) => Math.max(v.max, settings.answer_days) }],
            // dots on every value: a period with complaints next to empty ones has no line to draw
            series: [
                { name: _t("Hours to acknowledge"), type: "line", smooth: 0.4, connectNulls: true, symbol: "circle", symbolSize: 6, data: sec.times.ack_hours,
                  lineStyle: { width: 2.4, color: c1 }, itemStyle: { color: c1 },
                  markLine: { symbol: "none", silent: true, data: [{ yAxis: settings.ack_hours, lineStyle: { color: c1, type: [5, 4] },
                      label: { formatter: _t("%(hours)s h promise", { hours: settings.ack_hours }), color: this.css("--tx2"), fontSize: 10.5, position: "insideStartTop" } }] } },
                { name: _t("Days to answer"), type: "line", yAxisIndex: 1, smooth: 0.4, connectNulls: true, symbol: "circle", symbolSize: 6, data: sec.times.answer_days,
                  lineStyle: { width: 2.4, color: c2 }, itemStyle: { color: c2 },
                  markLine: { symbol: "none", silent: true, data: [{ yAxis: settings.answer_days, lineStyle: { color: c2, type: [5, 4] },
                      label: { formatter: _t("%(days)s-day promise", { days: settings.answer_days }), color: c2, fontSize: 10.5, position: "insideEndTop" } }] } },
            ],
        });
        if (sec.scatter && sec.scatter.length) {
            this.mount("scatter", {
                grid: this.grid({ bottom: 22 }), tooltip: this.tip({ trigger: "item", formatter: (p) => `${p.value[0]} ${_t("days")} · ${p.value[1]}` }),
                xAxis: { type: "value", name: _t("days to answer"), nameLocation: "middle", nameGap: 24,
                         nameTextStyle: { color: this.css("--tx2"), fontSize: 11 }, ...this.axis() },
                yAxis: { type: "value", min: 0, max: 100, ...this.axis() },
                series: [{ type: "scatter", symbolSize: 11, data: sec.scatter.map((p) => ({ value: [p.x, p.y],
                    itemStyle: { color: this.alpha(this.tone(statusOf("satisfaction", p.y), c1), 0.8), borderColor: this.css("--surf"), borderWidth: 1 } })),
                    markLine: { symbol: "none", silent: true, data: [{ xAxis: settings.answer_days, lineStyle: { color: this.css("--tx2"), type: [5, 4] },
                        label: { formatter: _t("%(days)s-day promise", { days: settings.answer_days }), color: this.css("--tx2"), fontSize: 10.5 } }] } }],
            }, (p) => ({ model: "tk.iso.complaint", name: _t("Complaint"), ids: [sec.scatter[p.dataIndex].id] }));
        }
    }

    draw_suppliers(sec) {
        const c1 = this.css("--c1");
        const c2 = this.css("--c2");
        const minScore = this.data.meta.settings.min_score;
        if (sec.defects.length) {
            this.mount("defects", {
                grid: this.grid({ right: 54 }), tooltip: this.tip({ trigger: "item" }),
                xAxis: { type: "value", ...this.axis() },
                yAxis: { type: "category", data: sec.defects.map((d) => d.name), ...this.axis() },
                series: [{ type: "bar", barMaxWidth: 18,
                    data: sec.defects.map((d) => ({ value: d.value, itemStyle: { borderRadius: [0, 6, 6, 0],
                        color: sec.ppm ? this.tone(statusOf("ppm", d.value), this.css("--good")) : c1 } })),
                    label: { show: true, position: "right", color: this.css("--tx2"), fontSize: 11, formatter: (p) => Number(p.value).toLocaleString() },
                    markLine: sec.ppm ? this.threshold("ppm", "x", (v) => Number(v).toLocaleString()) : undefined }],
            }, (p) => sec.defects[p.dataIndex]?.open);
        }
        if (sec.quadrant && sec.quadrant.length) {
            const biggest = Math.max(...sec.quadrant.map((q) => q.spend), 1);
            this.mount("quadrant", {
                grid: this.grid({ bottom: 12, left: 8 }),
                tooltip: this.tip({ trigger: "item", formatter: (p) => `<b>${p.data.name}</b><br>${p.value[0]}% · ${p.value[1]}${sec.money ? "<br>" + this.money(p.value[2]) : ""}` }),
                xAxis: { type: "value", name: _t("on-time %"), nameLocation: "middle", nameGap: 24, nameTextStyle: { color: this.css("--tx2"), fontSize: 11 },
                         scale: true, ...this.axis() },
                yAxis: { type: "value", name: _t("score"), nameTextStyle: { color: this.css("--tx2"), fontSize: 11 }, min: 0, max: 100, ...this.axis() },
                series: [{ type: "scatter",
                    data: sec.quadrant.map((q) => ({ name: q.name, value: [q.otd, q.score, q.spend],
                        itemStyle: { color: q.score < minScore ? this.alpha(this.css("--bad"), 0.8) : q.otd < THRESHOLDS.otd.warn ? this.alpha(c2, 0.8) : this.alpha(c1, 0.75),
                                     borderColor: this.css("--surf"), borderWidth: 2 } })),
                    symbolSize: (v) => 12 + 26 * Math.sqrt(v[2] / biggest),
                    label: { show: true, position: "right", color: this.css("--tx2"), fontSize: 10.5, formatter: (p) => p.data.name.split(" ")[0] },
                    markLine: { symbol: "none", silent: true, data: [
                        { xAxis: THRESHOLDS.otd.warn, lineStyle: { color: this.css("--tx2"), type: [5, 4] }, label: { formatter: `${THRESHOLDS.otd.warn}%`, color: this.css("--tx2"), fontSize: 10.5 } },
                        { yAxis: minScore, lineStyle: { color: this.css("--bad"), type: [5, 4] }, label: { formatter: _t("Minimum score %(score)s", { score: minScore }), color: this.css("--bad"), fontSize: 10.5, position: "insideEndTop" } }] } }],
            }, (p) => sec.quadrant[p.dataIndex]?.open);
        }
        if (sec.reasons.length) {
            this.mount("reasons", {
                grid: this.grid({ right: 64 }), tooltip: this.tip({ trigger: "item", formatter: (p) => `${p.name}<br><b>${sec.money ? this.money(p.value, false) : p.value}</b>` }),
                xAxis: { type: "value", ...this.axis(), axisLabel: { ...this.axis().axisLabel, formatter: (v) => (sec.money ? this.money(v) : v) } },
                yAxis: { type: "category", data: sec.reasons.map((r) => r.name), ...this.axis() },
                series: [{ type: "bar", barMaxWidth: 18,
                    data: sec.reasons.map((r, i) => ({ value: r.value, itemStyle: { borderRadius: [0, 6, 6, 0], color: i === sec.reasons.length - 1 ? c2 : this.alpha(c2, 0.35 + i * 0.12) } })),
                    label: { show: true, position: "right", color: this.css("--tx2"), fontSize: 11, formatter: (p) => (sec.money ? this.money(p.value) : p.value) } }],
            }, (p) => sec.reasons[p.dataIndex]?.open);
        }
    }

    draw_production(sec) {
        const c1 = this.css("--c1");
        const c2 = this.css("--c2");
        this.mount("per1k", {
            grid: this.grid(), tooltip: this.tip({ trigger: "axis" }),
            xAxis: { type: "category", boundaryGap: false, data: this.data.labels, ...this.axis(), splitLine: { show: false } },
            yAxis: { type: "value", scale: true, ...this.axis() },
            series: [
                { name: _t("Defects per 1,000"), type: "line", smooth: 0.35, symbol: "circle", symbolSize: 6, connectNulls: true, data: sec.per1k,
                  lineStyle: { width: 2.6, color: c1 }, itemStyle: { color: c1, borderColor: this.css("--surf"), borderWidth: 2 },
                  areaStyle: { color: new window.echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: this.alpha(c1, 0.16) }, { offset: 1, color: this.alpha(c1, 0) }]) },
                  markLine: this.threshold("defectsPer1k") },
                { name: _t("6-period average"), type: "line", smooth: 0.4, showSymbol: false, connectNulls: true, data: this.rolling(sec.per1k, 6),
                  lineStyle: { width: 2, color: c2, type: [6, 4] }, itemStyle: { color: c2 } },
            ],
        }, (p) => sec.per1k_open[p.dataIndex]);
        if (sec.pareto.length) {
            const total = sec.pareto.reduce((a, p) => a + p.value, 0);
            let run = 0;
            const cumulative = sec.pareto.map((p) => {
                run += p.value;
                return Math.round((run / total) * 1000) / 10;
            });
            const vital = cumulative.findIndex((value) => value >= 80) + 1;
            this.mount("pareto", {
                grid: this.grid({ right: 8 }), tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow" } }),
                xAxis: { type: "category", data: sec.pareto.map((p) => p.name), ...this.axis(), splitLine: { show: false },
                         axisLabel: { ...this.axis().axisLabel, interval: 0, hideOverlap: false, width: 70, overflow: "truncate" } },
                yAxis: [{ type: "value", minInterval: 1, ...this.axis() },
                        { type: "value", max: 100, ...this.axis(), splitLine: { show: false }, axisLabel: { ...this.axis().axisLabel, formatter: (v) => v + "%" } }],
                series: [
                    { name: _t("Defects"), type: "bar", barMaxWidth: 34, data: sec.pareto.map((p, i) => ({ value: p.value, itemStyle: { borderRadius: [6, 6, 0, 0], color: i < vital ? c1 : this.alpha(c1, 0.35) } })) },
                    { name: _t("Running share"), type: "line", yAxisIndex: 1, smooth: 0.3, symbol: "circle", symbolSize: 6, data: cumulative,
                      lineStyle: { color: c2, width: 2 }, itemStyle: { color: c2 },
                      markLine: { symbol: "none", silent: true, data: [{ yAxis: 80, lineStyle: { color: c2, type: [5, 4] }, label: { formatter: "80%", color: c2, fontSize: 10.5, position: "insideEndTop" } }] } },
                ],
            }, (p) => sec.pareto[p.dataIndex]?.open);
        }
        const d = sec.dispositions;
        this.mount("dispositions", {
            grid: this.grid(), tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow" } }),
            xAxis: { type: "category", data: this.data.labels, ...this.axis(), splitLine: { show: false } },
            yAxis: { type: "value", minInterval: 1, ...this.axis() },
            series: [
                { name: _t("Rework"), type: "bar", stack: "d", barMaxWidth: 22, data: d.rework.map((i) => i.count), itemStyle: { color: c1 } },
                { name: _t("Scrap"), type: "bar", stack: "d", data: d.scrap.map((i) => i.count), itemStyle: { color: this.css("--bad") } },
                { name: _t("Use as is"), type: "bar", stack: "d", data: d.use.map((i) => i.count), itemStyle: { color: this.alpha(c1, 0.4) } },
                { name: _t("Return to supplier"), type: "bar", stack: "d", data: d.returned.map((i) => i.count), itemStyle: { color: c2, borderRadius: [5, 5, 0, 0] } },
            ],
        }, (p) => [d.rework, d.scrap, d.use, d.returned][p.seriesIndex]?.[p.dataIndex]);
    }

    draw_risk(sec) {
        const c1 = this.css("--c1");
        if (sec.risks.length) {
            const risks = [...sec.risks].sort((a, b) => a.residual - b.residual);
            this.mount("risks", {
                grid: this.grid({ right: 20 }),
                tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow" },
                    formatter: (ps) => `<b>${risks[ps[0].dataIndex].name}</b><br>${_t("Before")} ${risks[ps[0].dataIndex].inherent} · ${_t("after")} ${risks[ps[0].dataIndex].residual}` }),
                xAxis: { type: "value", ...this.axis() },
                yAxis: { type: "category", data: risks.map((r) => r.name), ...this.axis(), axisLabel: { ...this.axis().axisLabel, width: 170, overflow: "truncate" } },
                series: [
                    { name: "base", type: "bar", stack: "r", silent: true, data: risks.map((r) => r.residual), itemStyle: { color: "transparent" }, barMaxWidth: 8 },
                    { name: _t("Taken out by treatment"), type: "bar", stack: "r", data: risks.map((r) => r.inherent - r.residual), itemStyle: { color: this.alpha(c1, 0.18), borderRadius: 6 }, barMaxWidth: 8 },
                    { name: _t("After treatment"), type: "scatter", symbolSize: 13, data: risks.map((r) => r.residual), itemStyle: { color: this.css("--good"), borderColor: this.css("--surf"), borderWidth: 2 } },
                    { name: _t("Before treatment"), type: "scatter", symbolSize: 13, data: risks.map((r) => r.inherent), itemStyle: { color: this.css("--bad"), borderColor: this.css("--surf"), borderWidth: 2 } },
                ],
            }, (p) => risks[p.dataIndex]?.open);
        }
        if (sec.incidents) {
            const i = sec.incidents;
            this.mount("incidents", {
                grid: this.grid(), tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow" } }),
                xAxis: { type: "category", data: this.data.labels, ...this.axis(), splitLine: { show: false } },
                yAxis: { type: "value", minInterval: 1, ...this.axis() },
                series: [
                    { name: _t("Near miss"), type: "bar", stack: "i", barMaxWidth: 24, data: i.near.map((x) => x.count), itemStyle: { color: this.alpha(c1, 0.5) } },
                    { name: _t("First aid"), type: "bar", stack: "i", data: i.first_aid.map((x) => x.count), itemStyle: { color: this.css("--warn") } },
                    { name: _t("Lost time"), type: "bar", stack: "i", data: i.lost.map((x) => x.count), itemStyle: { color: this.css("--bad"), borderRadius: [5, 5, 0, 0] } },
                ],
            }, (p) => [i.near, i.first_aid, i.lost][p.seriesIndex]?.[p.dataIndex]);
        }
        if (sec.obligations) {
            const colours = [this.css("--good"), this.css("--warn"), this.css("--bad"), this.css("--tx2"), this.css("--c2")];
            this.mount("obligations", {
                grid: this.grid(), tooltip: this.tip({ trigger: "item" }),
                xAxis: { type: "category", data: sec.obligations.map((o) => o.name), ...this.axis(), splitLine: { show: false },
                         axisLabel: { ...this.axis().axisLabel, interval: 0, hideOverlap: false, width: 80, overflow: "break" } },
                yAxis: { type: "value", minInterval: 1, ...this.axis() },
                series: [{ type: "bar", barMaxWidth: 46, data: sec.obligations.map((o, j) => ({ value: o.open.count, itemStyle: { borderRadius: [7, 7, 0, 0], color: colours[j] } })),
                           label: { show: true, position: "top", color: this.css("--tx2"), fontSize: 11 } }],
            }, (p) => sec.obligations[p.dataIndex]?.open);
        }
    }

    draw_people(sec) {
        const c1 = this.css("--c1");
        const c2 = this.css("--c2");
        if (sec.coverage.length) {
            this.mount("coverage", {
                grid: this.grid({ right: 44 }), tooltip: this.tip({ trigger: "item", formatter: (p) => `${p.name}<br><b>${p.value}%</b>` }),
                xAxis: { type: "value", max: 100, ...this.axis(), axisLabel: { ...this.axis().axisLabel, formatter: (v) => v + "%" } },
                yAxis: { type: "category", data: sec.coverage.map((r) => r.name), ...this.axis() },
                series: [{ type: "bar", barMaxWidth: 18,
                    data: sec.coverage.map((r) => ({ value: r.value, itemStyle: { borderRadius: [0, 6, 6, 0], color: this.tone(statusOf("competence", r.value), c1) } })),
                    label: { show: true, position: "right", color: this.css("--tx2"), fontSize: 11, formatter: (p) => Math.round(p.value) + "%" },
                    markLine: this.threshold("competence", "x", (v) => v + "%") }],
            }, (p) => sec.coverage[p.dataIndex]?.open);
        }
        if (sec.reading.length) {
            this.mount("reading", {
                grid: this.grid(), tooltip: this.tip({ trigger: "item", formatter: (p) => `${p.name}<br><b>${p.value}%</b>` }),
                xAxis: { type: "category", data: sec.reading.map((r) => r.name), ...this.axis(), splitLine: { show: false },
                         axisLabel: { ...this.axis().axisLabel, interval: 0, hideOverlap: false, width: 76, overflow: "break" } },
                yAxis: { type: "value", min: 0, max: 100, ...this.axis(), axisLabel: { ...this.axis().axisLabel, formatter: (v) => v + "%" } },
                series: [{ type: "bar", barMaxWidth: 44,
                    data: sec.reading.map((r) => ({ value: r.value, itemStyle: { borderRadius: [7, 7, 0, 0], color: this.tone(statusOf("readRate", r.value), c1) } })),
                    label: { show: true, position: "top", color: this.css("--tx2"), fontSize: 11, formatter: (p) => Math.round(p.value) + "%" },
                    markLine: this.threshold("readRate", "y", (v) => v + "%") }],
            }, (p) => sec.reading[p.dataIndex]?.open);
        }
        const weeks = sec.calibration;
        this.mount("calibration", {
            grid: this.grid(), tooltip: this.tip({ trigger: "axis", axisPointer: { type: "shadow" } }),
            xAxis: { type: "category", data: weeks.map((w) => w.label), ...this.axis(), splitLine: { show: false } },
            yAxis: { type: "value", minInterval: 1, ...this.axis() },
            series: [
                { name: sec.requests ? _t("Request open") : _t("Due"), type: "bar", stack: "c", barMaxWidth: 26, data: weeks.map((w) => w.with.count), itemStyle: { color: c1 } },
                { name: sec.requests ? _t("No request yet") : _t("Due"), type: "bar", stack: "c", data: weeks.map((w) => w.without.count), itemStyle: { color: c2, borderRadius: [5, 5, 0, 0] } },
            ],
        }, (p) => (p.seriesIndex === 0 ? weeks[p.dataIndex]?.with : weeks[p.dataIndex]?.without));
    }
}

registry.category("actions").add("tk_iso_dashboard", IsoDashboard);
