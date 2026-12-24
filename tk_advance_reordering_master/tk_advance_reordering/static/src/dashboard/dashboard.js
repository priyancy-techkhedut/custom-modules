/**
 * Advance Reordering > Dashboard (approved demo docs/design/p6_dashboard.html). Five sections on a left rail; every
 * tile, chart part and row opens the list behind it (the server sends that list with each figure, so the counts
 * match). Colours: Settings > Dashboard colours; light / dark saved per user.
 */
import { Component, markup, onMounted, onPatched, onWillStart, onWillUnmount, status, useRef, useState } from "@odoo/owl";
import { loadJS } from "@web/core/assets";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { cookie } from "@web/core/browser/cookie";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

// charts draw on a canvas: a sans-serif fallback while Inter loads
const FONT = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif";
const MODEL = "tk.reorder.profile";
const SVG = (body) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">${body}</svg>`;
const ICONS = {
    overview: SVG('<path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"/>'),
    buy: SVG('<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.5 12h12l2-8H6"/>'),
    shelf: SVG('<path d="M3 6h18M3 12h18M3 18h18M6 6v12M18 6v12"/>'),
    guess: SVG('<path d="M3 20h18"/><path d="M5 16l4-5 4 3 6-8"/>'),
    coming: SVG('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'),
};

export class ReorderDashboard extends Component {
    static template = "tk_advance_reordering.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.chartRef = useRef("root");
        this.orm = useService("orm");
        this.action = useService("action");
        this.words = { light: _t("Light"), dark: _t("Dark") };
        const start = (window.location.hash.match(/tkr=(\w+)/) || [])[1];
        this.state = useState({ data: null, view: this.sections[start] ? start : "overview", period: "month",
                             warehouse: "", mode: "", slim: false, pop: null });
        this.charts = [];
        onWillStart(() => this.load());
        onMounted(() => this.draw());
        onPatched(() => this.draw());
        this.onResize = () => this.charts.forEach((c) => c.resize());
        window.addEventListener("resize", this.onResize);
        onWillUnmount(() => {
            window.removeEventListener("resize", this.onResize);
            this.charts.forEach((c) => c.dispose());
        });
    }

    get sections() {
        return {
            overview: { label: _t("Overview"), sub: _t("What to do about stock today, in money."), group: _t("Today") },
            buy: { label: _t("What to buy"), sub: _t("This week's orders against the budget and the vendors' terms."), group: "" },
            shelf: { label: _t("Money on the shelves"), sub: _t("Stock that is fine, too much, or not selling."), group: _t("Money") },
            guess: { label: _t("How good the guesses are"), sub: _t("Trust the numbers, or check them."), group: _t("Trust") },
            coming: { label: _t("Coming demand"), sub: _t("What the history cannot know."), group: "" },
        };
    }
    get navItems() {
        const counts = this.state.data?.counts || {};
        return Object.entries(this.sections).map(([key, s]) => ({ key, ...s, icon: markup(ICONS[key]), count: counts[key] || 0 }));
    }
    get periods() {
        return [["week", _t("This week")], ["month", _t("Month")], ["quarter", _t("Quarter")], ["year", _t("Year")]];
    }
    get section() {
        return this.state.data?.sections[this.state.view];
    }

    async load() {
        await loadJS("/tk_advance_reordering/static/lib/echarts/echarts.min.js");
        await document.fonts?.load("400 12px Inter").catch(() => {});  // charts are drawn on a canvas: font first
        const data = await this.orm.call(MODEL, "get_dashboard", [this.state.period, this.state.warehouse || false]);
        if (status(this) === "destroyed") {
            return;
        }
        this.state.mode = this.state.mode || data.mode || (cookie.get("color_scheme") === "dark" ? "dark" : "light");
        this.state.data = data;
    }

    get rootStyle() {
        const t = this.state.data?.theme?.[this.state.mode === "dark" ? "dark" : "light"];
        if (!t) {
            return "";
        }
        return `--tkd-c1:${t.primary};--tkd-c2:${t.primary2};--tkd-acd:${t.primary_text};--tkd-bg:${t.bg};--tkd-surf:${t.surf};` +
            `--tkd-surf2:${t.surf2};--tkd-surf3:${t.surf3};--tkd-ink:${t.ink};--tkd-mut:${t.muted};--tkd-line:${t.line};`;
    }

    show(view) {
        this.state.view = view;
        this.state.pop = null;
        history.replaceState(null, "", window.location.href.replace(/[#&]?tkr=\w+/, "") + (window.location.hash ? "&" : "#") + "tkr=" + view);
    }
    async setPeriod(period) {
        this.state.period = period;
        await this.load();
    }
    async setWarehouse(ev) {
        this.state.warehouse = ev.target.value;
        await this.load();
    }
    async toggleMode() {
        this.state.mode = this.state.mode === "dark" ? "light" : "dark";
        await this.orm.call(MODEL, "set_dashboard_mode", [this.state.mode]);
    }
    togglePop(tile, ev) {
        ev.stopPropagation();
        if (this.state.pop?.key === tile.key) {
            this.state.pop = null;
            return;
        }
        const r = ev.currentTarget.getBoundingClientRect();
        this.state.pop = { key: tile.key, title: tile.label, text: this.info[tile.key] || "",
                           style: `left:${Math.max(8, Math.min(r.left - 260, window.innerWidth - 320))}px;top:${r.bottom + 8}px` };
    }
    open(action) {
        if (!action) {
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window", name: action.name, res_model: action.model, domain: action.domain,
            views: action.views.split(",").map((v) => [(v === "list" && action.list_view) || false, v]), target: "current",
        });
    }
    openProfile(id) {
        this.action.doAction({ type: "ir.actions.act_window", res_model: MODEL, res_id: id, views: [[false, "form"]] });
    }
    openModel(model, id) {
        this.action.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id, views: [[false, "form"]] });
    }

    get info() {
        return {
            order: _t("The value of every line the Purchase Planner fits inside this week's budget, most urgent first, at each vendor's price."),
            soon: _t("Products whose stock ends before a new order could arrive: days of stock left are fewer than the vendor's real delivery days."),
            missed: _t("Days with an empty shelf: the real demand they could not serve, at the sale price, counted by whole months (This week shows the month so far). Watch above 2 % of sales, act above 5 %."),
            over: _t("Stock the expected sales will not use up within the too-much-stock days set in Settings, at cost; all of the stock when a product has not sold for a long time. Watch above 10 % of stock value."),
            close: _t("How close each guess came on the last 3 months, which it did not see, averaged over class A products. Watch below 70 %."),
            ontime: _t("Receipts of the last 12 months that arrived on or before the promised date, out of all receipts. Watch below 85 %."),
            review: _t("Big changes of order levels (from the app or the AI) that wait for a manager."),
            waits: _t("Lines that do not fit this week's budget after the more urgent ones."),
            min: _t("Vendors whose lines this week add up to less than their minimum order."),
            move: _t("Spare stock in another warehouse that a warehouse running low could take, at the vendor's price."),
            dead: _t("Stock at cost of products with no sale for a long time: stop buying and sell off."),
            turns: _t("Real demand of the last 12 months at cost, divided by the stock value now."),
            ai: _t("Months where the AI's guess came closer to what really sold than the app's guess, out of the months both guessed."),
            changes: _t("Changes of order levels in the chosen period: applied on their own (small) or approved by a manager (big)."),
            planned: _t("Extra units and promotions entered for the next 90 days (Planned Demand)."),
            stopping: _t("Products ticked Being Stopped: no new orders, what is left is sold."),
            like: _t("New products too young to test, using the guess of a product they sell like."),
        };
    }

    // ---------------------------------------------------------------- charts

    css(name) {
        return getComputedStyle(this.chartRef.el).getPropertyValue(name).trim();
    }
    mix(a, b, w) {
        const ch = (h, i) => parseInt(h.slice(i, i + 2), 16);
        return "#" + [1, 3, 5].map((i) => Math.round(ch(a, i) * w + ch(b, i) * (1 - w)).toString(16).padStart(2, "0")).join("");
    }

    draw() {
        const root = this.chartRef.el;
        if (!root || !this.section || !window.echarts) {
            return;
        }
        this.charts.forEach((c) => c.dispose());
        this.charts = [];
        const c1 = this.css("--tkd-c1"), mut = this.css("--tkd-mut"), line = this.css("--tkd-line"), ink = this.css("--tkd-ink");
        const c2 = this.mix(this.css("--tkd-c2").toLowerCase(), ink.toLowerCase(), 0.5);
        const ok = "#16A34A", warn = "#D97706", bad = "#DC2626";
        const ax = { axisLine: { lineStyle: { color: line } }, axisLabel: { color: mut, fontFamily: FONT },
                     splitLine: { lineStyle: { color: line, type: "dashed" } } };
        const base = { grid: { left: 56, right: 14, top: 30, bottom: 28 }, textStyle: { fontFamily: FONT }, tooltip: { trigger: "axis" },
                       legend: { top: 0, left: 0, icon: "roundRect", itemWidth: 12, itemHeight: 8, textStyle: { color: mut } } };
        const bar = (v) => ({ value: v, itemStyle: { borderRadius: [6, 6, 0, 0] } });
        const mk = (name, option, items) => {
            const el = root.querySelector(`[data-chart="${name}"]`);
            if (!el) {
                return;
            }
            const chart = window.echarts.init(el);
            chart.setOption(option);
            chart.on("click", (p) => this.open(items?.[p.dataIndex]?.action));
            this.charts.push(chart);
        };
        const s = this.section, v = this.state.view;
        if (v === "overview") {
            mk("vendors", { ...base, xAxis: { type: "category", data: s.vendors.map((x) => x.label), ...ax, splitLine: { show: false } },
                yAxis: { type: "value", ...ax }, series: [
                    { name: _t("This week"), type: "bar", barWidth: "46%", data: s.vendors.map((x) => bar(x.value)), itemStyle: { color: c1 } },
                    { name: _t("Vendor minimum"), type: "scatter", symbol: "rect", symbolSize: [40, 3],
                      data: s.vendors.map((x) => x.minimum || null), itemStyle: { color: warn } }] }, s.vendors);
            const colors = { fine: ok, low: warn, over: c2, nosale: bad };
            mk("split", { textStyle: { fontFamily: FONT }, tooltip: { trigger: "item" }, legend: { bottom: 0, icon: "roundRect", textStyle: { color: mut } },
                // no stock yet: an empty ring with a word, not four equal parts
                title: s.split.some((x) => x.value) ? undefined : { text: _t("No stock yet"), left: "center", top: "39%",
                                                                    textStyle: { color: mut, fontFamily: FONT, fontSize: 13, fontWeight: 500 } },
                series: [{ type: "pie", radius: ["52%", "76%"], center: ["50%", "44%"], label: { show: false }, stillShowZeroSum: false,
                           itemStyle: { borderColor: this.css("--tkd-surf"), borderWidth: 2, borderRadius: 6 },
                           data: s.split.map((x) => ({ name: x.label, value: x.value, itemStyle: { color: colors[x.key] } })) }] }, s.split);
        } else if (v === "buy") {
            mk("days", { ...base, xAxis: { type: "category", data: s.days.map((x) => x.label), ...ax, splitLine: { show: false } },
                yAxis: { type: "value", ...ax }, series: [
                    { name: _t("Promised"), type: "bar", data: s.days.map((x) => bar(x.promised)), itemStyle: { color: c2 } },
                    { name: _t("Real"), type: "bar", data: s.days.map((x) => bar(x.real)), itemStyle: { color: c1 } }] }, s.days);
            mk("weeks", { ...base, xAxis: { type: "category", data: s.weeks.map((x) => x.label), ...ax, splitLine: { show: false } },
                yAxis: { type: "value", ...ax }, series: [
                    { name: _t("Ordered"), type: "bar", barWidth: "46%", data: s.weeks.map((x) => bar(x.value)), itemStyle: { color: c1 } },
                    { name: _t("Budget"), type: "line", symbol: "none", data: s.weeks.map(() => s.budget || null),
                      lineStyle: { type: "dashed", color: mut }, itemStyle: { color: mut } }] }, s.weeks);
        } else if (v === "shelf") {
            mk("cats", { ...base, xAxis: { type: "category", data: s.cats.map((x) => x.label), ...ax, splitLine: { show: false } },
                yAxis: { type: "value", ...ax }, series: [["fine", _t("Fine"), ok], ["over", _t("Too much"), c2], ["nosale", _t("No sale"), bad]]
                    .map(([k, n, c]) => ({ name: n, type: "bar", stack: "s", barWidth: "46%", data: s.cats.map((x) => x[k]), itemStyle: { color: c } })) }, s.cats);
            mk("classes", { ...base, grid: { left: 70, right: 20, top: 10, bottom: 28 }, legend: { show: false },
                xAxis: { type: "value", ...ax }, yAxis: { type: "category", data: s.classes.map((x) => x.label), ...ax, splitLine: { show: false } },
                series: [{ type: "bar", barWidth: "46%", data: s.classes.map((x) => ({ value: x.value,
                    itemStyle: { color: x.value > 120 ? warn : c1, borderRadius: [0, 6, 6, 0] } })) }] }, s.classes);
        } else if (v === "guess") {
            mk("ways", { ...base, grid: { left: 178, right: 20, top: 10, bottom: 28 }, legend: { show: false },
                xAxis: { type: "value", max: 100, ...ax }, yAxis: { type: "category", data: s.ways.map((x) => x.label), ...ax, splitLine: { show: false } },
                series: [{ type: "bar", barWidth: "50%", data: s.ways.map((x) => ({ value: x.value,
                    itemStyle: { color: x.value < 70 ? warn : c1, borderRadius: [0, 6, 6, 0] } })) }] }, s.ways);
            mk("ai", { ...base, xAxis: { type: "category", data: s.ai.map((x) => x.label), ...ax, splitLine: { show: false } },
                yAxis: { type: "value", max: 100, ...ax }, series: [
                    { name: _t("The app"), type: "line", smooth: 0.3, data: s.ai.map((x) => x.app), lineStyle: { color: c1, width: 2 }, itemStyle: { color: c1 } },
                    { name: _t("The AI"), type: "line", smooth: 0.3, data: s.ai.map((x) => x.ai), lineStyle: { color: c2, width: 2, type: "dashed" }, itemStyle: { color: c2 } }] });
            mk("empty", { ...base, legend: { show: false }, xAxis: { type: "category", data: s.empty.map((x) => x.label), ...ax, splitLine: { show: false } },
                yAxis: { type: "value", ...ax }, series: [{ type: "bar", barWidth: "46%", data: s.empty.map((x) => ({ value: x.value,
                    itemStyle: { color: x.value > 30 ? bad : c1, borderRadius: [6, 6, 0, 0] } })) }] }, s.empty);
        } else if (v === "coming") {
            mk("months", { ...base, xAxis: { type: "category", data: s.months.map((x) => x.label), ...ax, splitLine: { show: false } },
                yAxis: { type: "value", ...ax }, series: [
                    { name: _t("Usual demand"), type: "bar", stack: "d", barWidth: "46%", data: s.months.map((x) => x.usual), itemStyle: { color: c1 } },
                    { name: _t("Planned demand"), type: "bar", stack: "d", data: s.months.map((x) => bar(x.planned)), itemStyle: { color: c2 } }] });
        }
    }
}

registry.category("actions").add("tk_reorder_dashboard", ReorderDashboard);
