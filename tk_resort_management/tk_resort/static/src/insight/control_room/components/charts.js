/**
 * Charts of the Control Room (Chart.js, the version Odoo ships, loaded with `loadBundle("web.chartjs_lib")`).
 *
 * A chart is given as a small spec, not a Chart.js config, so every chart of every branch looks alike and follows
 * the theme (it redraws when the theme changes):
 *
 *   {type: "line" | "bar" | "doughnut", labels: [...], dates: true (labels are ISO dates: "16 Oct"),
 *    datasets: [{label, data, color: "violet" | "lilac" | "mint" | …, type ("bar" in a line chart), dash: true,
 *                fill: true, stepped: true, stack: "s", axis: "y1", colors: [names] (one per bar or slice),
 *                width, points: true, tension}],
 *    y: {min, max, step, suffix: "%", prefix, stacked, beginAtZero}, y1: {…, right axis}, x: {stacked},
 *    mark: {index, label} (a dashed line, e.g. "today"), format: "pct" | "money" | "int" (tooltips),
 *    indexAxis: "y", cutout: "64%", configure: (config, tokens) => {} (anything else),
 *    opens: [open per label] (a click on a night, a bar, a slice opens the records behind it)}
 *   and per dataset `opens: [open per point]` when each series has its own records (it wins over `opens`).
 *   An open is what the server's `ctx.records` / `ctx.where` / `ctx.record` / `ctx.action` returns.
 */
import { Component, onWillStart, useEffect, useRef, useState } from "@odoo/owl";
import { loadBundle } from "@web/core/assets";
import { reducedMotion } from "../motion";
import { alpha } from "../theme";
import { CardHead, EmptyState, Insight, Legend } from "./components";

const { DateTime } = luxon;
const FONT = "Plus Jakarta Sans, Segoe UI, system-ui, sans-serif";

function dayLabel(iso) {
    const day = DateTime.fromISO(iso);
    return day.isValid ? day.toFormat("d LLL") : iso;
}

function markLine(mark, tokens) {
    return {
        id: "crMark",
        afterDatasetsDraw(chart) {
            const x = chart.scales.x?.getPixelForValue(mark.index), y = chart.scales.y;
            if (x === undefined || !y) {
                return;
            }
            const g = chart.ctx;
            g.save();
            g.strokeStyle = tokens.ink;
            g.globalAlpha = 0.4;
            g.setLineDash([3, 3]);
            g.beginPath();
            g.moveTo(x, y.top);
            g.lineTo(x, y.bottom);
            g.stroke();
            g.globalAlpha = 1;
            g.setLineDash([]);
            g.fillStyle = tokens.ink;
            g.font = `700 11px ${FONT}`;
            g.fillText(mark.label || "", x + 6, y.top + 10);
            g.restore();
        },
    };
}

/** The Chart.js config of a spec, in the colours of `tokens`. */
/** `animate`: the chart grows in (its first drawing on a screen); else it is drawn at once (a refresh, a theme). */
export function buildChartConfig(spec, tokens, format, onOpen, animate = false) {
    const color = (name) => tokens[name] || name || tokens.violet;
    const isRound = spec.type === "doughnut" || spec.type === "pie";
    const font = { family: FONT, size: 11 };
    // only the options given: an option set to undefined replaces Chart.js's default (the labels of a category
    // axis would read 0, 1, 2…)
    const defined = (object) => Object.fromEntries(Object.entries(object).filter(([, value]) => value !== undefined));
    const axis = (o = {}, grid = true) => defined({
        stacked: !!o.stacked,
        min: o.min, max: o.max, beginAtZero: o.beginAtZero !== false,
        position: o.position,
        grid: grid ? { color: tokens.grid, drawTicks: false } : { display: false },
        border: { display: false },
        ticks: defined({
            color: tokens.muted, font, padding: 6,
            stepSize: o.step, precision: o.precision,
            maxRotation: 0, autoSkipPadding: o.autoSkipPadding || 12,
            callback: o.suffix || o.prefix ? (v) => `${o.prefix || ""}${v}${o.suffix || ""}` : undefined,
        }),
    });
    const datasets = (spec.datasets || []).map((ds) => {
        const main = color(ds.color);
        const base = { label: ds.label, data: ds.data, order: ds.order };
        if (isRound) {
            const slices = (ds.data || []).filter((value) => value).length;
            return { ...base, backgroundColor: (ds.colors || []).map(color), borderWidth: 0,
                     spacing: slices > 1 ? 2 : 0, borderRadius: slices > 1 ? 6 : 0 };
        }
        const type = ds.type || spec.type;
        const out = { ...base, type, yAxisID: ds.axis || "y", stack: ds.stack };
        if (type === "bar") {
            Object.assign(out, {
                backgroundColor: ds.colors ? ds.colors.map(color) : main, borderRadius: ds.radius ?? 6,
                maxBarThickness: ds.thickness || 22,
            });
        } else {
            Object.assign(out, {
                borderColor: main, borderWidth: ds.width || 2.2, pointRadius: ds.points ? 3 : 0,
                pointBackgroundColor: main, tension: ds.tension ?? 0.4, stepped: ds.stepped || false,
                borderDash: ds.dash ? [6, 4] : undefined, spanGaps: false,
                fill: ds.fill ? "origin" : false, backgroundColor: ds.fill ? alpha(main, 0.14) : main,
            });
        }
        return out;
    });
    const fmt = (v) => (v === null || v === undefined ? "" : format ? format(v, spec.format) : String(v));
    const tooltip = {
        backgroundColor: "#16181d", titleColor: "#ffffff", bodyColor: "#ffffff", padding: 10, cornerRadius: 10,
        titleFont: { family: FONT, weight: "700" }, bodyFont: { family: FONT },
        callbacks: {
            label: (c) => {
                const value = isRound ? c.parsed : spec.indexAxis === "y" ? c.parsed.x : c.parsed.y;
                if (value === null || value === undefined) {
                    return null;
                }
                return ` ${isRound ? c.label : c.dataset.label}: ${fmt(value)}`;
            },
        },
    };
    const config = {
        type: isRound ? spec.type : spec.type || "line",
        data: { labels: spec.dates ? (spec.labels || []).map(dayLabel) : spec.labels || [], datasets },
        options: {
            responsive: true, maintainAspectRatio: false,
            // growing in: bars and points one after the other, slices turning and swelling; at once afterwards
            animation: animate ? {
                duration: 1100, easing: "easeOutQuart", animateRotate: true, animateScale: isRound,
                delay: (c) => (c.type === "data" && c.mode === "default"
                    ? 280 + c.dataIndex * (isRound ? 70 : Math.max(8, 360 / Math.max(1, (spec.labels || []).length)))
                      + c.datasetIndex * 110 : 0),
            } : false,
            interaction: { mode: isRound ? "nearest" : "index", intersect: isRound },
            plugins: { legend: { display: false }, tooltip },
            indexAxis: spec.indexAxis,
        },
        plugins: spec.mark ? [markLine(spec.mark, tokens)] : [],
    };
    // a click on a point, a bar or a slice opens the records behind it
    const openAt = (element) => spec.datasets?.[element.datasetIndex]?.opens?.[element.index] || spec.opens?.[element.index];
    if (onOpen && (spec.opens || (spec.datasets || []).some((ds) => ds.opens))) {
        // the part under the pointer first (a series of a stacked bar, a slice), then anything at that index
        const under = (event, elements, chart) =>
            [...chart.getElementsAtEventForMode(event, "nearest", { intersect: true }, false), ...elements];
        config.options.onClick = (event, elements, chart) => {
            const open = under(event, elements, chart).map(openAt).find(Boolean);
            if (open) {
                onOpen(open);
            }
        };
        config.options.onHover = (event, elements, chart) => {
            const canvas = event.native?.target;
            if (canvas) {
                canvas.style.cursor = under(event, elements, chart).some(openAt) ? "pointer" : "default";
            }
        };
    }
    if (isRound) {
        config.options.cutout = spec.cutout || "64%";
    } else {
        const xAxis = spec.indexAxis === "y" ? axis(spec.x || {}) : axis({ ...(spec.x || {}), beginAtZero: false }, false);
        const yAxis = spec.indexAxis === "y" ? axis({ ...(spec.y || {}), beginAtZero: false }, false) : axis(spec.y || {});
        config.options.scales = { x: xAxis, y: yAxis };
        if (spec.y1) {
            config.options.scales.y1 = axis({ ...spec.y1, position: "right" }, false);
        }
    }
    spec.configure?.(config, tokens);
    return config;
}

/** A canvas drawing one chart spec; redraws when the spec or the theme changes. */
export class ChartCanvas extends Component {
    static template = "tk_resort.CrChartCanvas";
    static props = { spec: Object, height: { type: Number, optional: true }, ariaLabel: String };
    static defaultProps = { height: 230 };

    setup() {
        this.canvasRef = useRef("canvas");
        this.theme = useState(this.env.tkCr.theme);
        this.failed = false;
        onWillStart(async () => {
            try {
                await loadBundle("web.chartjs_lib");
            } catch {
                this.failed = true;
            }
        });
        useEffect(
            () => {
                this.draw();
                return () => {
                    this.chart?.destroy();
                    this.chart = null;
                };
            },
            () => [JSON.stringify(this.props.spec), this.theme.version, this.theme.mode, this.theme.palette]
        );
    }

    get unavailable() {
        return this.failed || !window.Chart;
    }

    draw() {
        if (this.unavailable || !this.canvasRef.el) {
            return;
        }
        const tokens = this.env.tkCr.tokens();
        const animate = !this.drawn && !reducedMotion();
        this.drawn = true;
        this.chart = new window.Chart(this.canvasRef.el, buildChartConfig(this.props.spec, tokens, this.env.tkCr.format,
                                                                          (open) => this.env.tkCr.open(open), animate));
    }
}

/** A card with one chart: its head (and "i"), its insight line, the chart, its legend; an empty state instead. */
export class ChartCard extends Component {
    static template = "tk_resort.CrChartCard";
    static components = { CardHead, ChartCanvas, EmptyState, Insight, Legend };
    static props = {
        title: String, question: { type: String, optional: true }, book: { type: String, optional: true },
        insight: { type: [Object, Boolean], optional: true }, spec: { type: [Object, Boolean], optional: true },
        height: { type: Number, optional: true }, ariaLabel: { type: String, optional: true },
        legend: { type: Array, optional: true }, empty: { type: [String, Boolean], optional: true },
        className: { type: String, optional: true }, slots: { type: Object, optional: true },
    };
    static defaultProps = { className: "cr-s6", height: 230, legend: [] };
    get label() {
        return this.props.ariaLabel || this.props.title;
    }
}
