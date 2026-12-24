/**
 * The cells and the story charts of Advance Reordering: the reason chip with its plain words, the "stock lasts"
 * bar against the vendor's delivery days, and the two charts of the product story (ECharts shipped in the module,
 * loaded only when a story opens).
 */
import { Component, onMounted, onPatched, onWillUnmount, useRef } from "@odoo/owl";
import { loadJS } from "@web/core/assets";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

// charts draw on a canvas: a sans-serif fallback while Inter loads
const FONT = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif";
const fields = registry.category("fields");

export class WhyField extends Component {
    static template = "tk_advance_reordering.WhyField";
    static props = { ...standardFieldProps };

    get data() {
        return this.props.record.data;
    }
    get label() {
        const value = this.data[this.props.name];
        const option = (this.props.record.fields[this.props.name].selection || []).find((o) => o[0] === value);
        return value && value !== "ok" ? option?.[1] : "";
    }
    get tone() {
        return this.data.reason_tone || "ok";
    }
    get words() {
        return this.data.why || "";
    }
}
fields.add("tk_reorder_why", { component: WhyField, supportedTypes: ["selection"] });

export class DaysField extends Component {
    static template = "tk_advance_reordering.DaysField";
    static props = { ...standardFieldProps };

    get days() {
        return this.props.record.data[this.props.name] || 0;
    }
    get lead() {
        return this.props.record.data.lead_days || 0;
    }
    get lasts() {
        return this.days >= 365 ? _t("Months") : this.days === 1 ? _t("1 day") : _t("%s days", this.days);
    }
    get vendorWords() {
        return this.lead === 1 ? _t("delivery 1 day") : _t("delivery %s days", this.lead);
    }
    get tone() {
        return this.days < this.lead ? "bad" : this.days < this.lead + 7 ? "warn" : "ok";
    }
    get word() {
        return { bad: _t("runs out first"), warn: _t("just in time"), ok: _t("fine") }[this.tone];
    }
    get title() {
        return `${this.lasts} · ${this.vendorWords}`;
    }
    get pct() {
        return Math.min(100, (this.days / 60) * 100);
    }
    get mark() {
        return Math.min(100, (this.lead / 60) * 100);
    }
}
fields.add("tk_reorder_days", { component: DaysField, supportedTypes: ["integer"] });

export class StoryChart extends Component {
    static template = "tk_advance_reordering.StoryChart";
    static props = { ...standardFieldProps };

    setup() {
        this.demandRef = useRef("demand");
        this.stockRef = useRef("stock");
        this.charts = [];
        this.titles = { demand: _t("Real demand, month by month"), stock: _t("Stock in the next 60 days") };
        onMounted(() => this.draw());
        onPatched(() => this.draw());
        this.onResize = () => this.charts.forEach((chart) => chart.resize());
        window.addEventListener("resize", this.onResize);
        onWillUnmount(() => {
            window.removeEventListener("resize", this.onResize);
            this.charts.forEach((chart) => chart.dispose());
        });
    }

    css(name) {
        return getComputedStyle(this.demandRef.el).getPropertyValue(name).trim();
    }

    async draw() {
        const data = this.props.record.data[this.props.name];
        if (!data || !this.demandRef.el) {
            return;
        }
        await loadJS("/tk_advance_reordering/static/lib/echarts/echarts.min.js");
        await document.fonts?.load("400 12px Inter").catch(() => {});
        if (!this.demandRef.el) {
            return;
        }
        this.charts.forEach((chart) => chart.dispose());
        const echarts = window.echarts;
        const [ac, ac2, mut, line] = ["--tkr-ac", "--tkr-ac2", "--tkr-mut", "--tkr-line"].map((n) => this.css(n));
        const bad = "#DC2626";
        const w = data.words;
        const n = data.real.length;
        const pad = (values, before) => Array(before).fill(null).concat(values);
        const axis = {
            axisLine: { lineStyle: { color: line } }, axisLabel: { color: mut, fontFamily: FONT },
            splitLine: { lineStyle: { color: line, type: "dashed" } },
        };
        const demand = echarts.init(this.demandRef.el);
        demand.setOption({
            grid: { left: 48, right: 12, top: 30, bottom: 26 },
            legend: { top: 0, left: 0, itemGap: 18, icon: "roundRect", textStyle: { color: mut, fontFamily: FONT },
                      itemWidth: 12, itemHeight: 8 },
            tooltip: {
                trigger: "axis",
                formatter: (points) => {
                    const i = points[0].dataIndex;
                    let html = `<b>${data.labels[i]}</b>`;
                    for (const p of points) {
                        if (p.value !== null && p.value !== undefined) {
                            html += `<br>${p.marker}${p.seriesName}: ${p.value}`;
                        }
                    }
                    if (data.empty[i]) {
                        html += `<br><span style="color:${bad}">${w.empty.replace("%s", data.empty[i])}</span>`;
                    }
                    return html;
                },
            },
            xAxis: { type: "category", data: data.labels, ...axis, splitLine: { show: false } },
            yAxis: { type: "value", ...axis },
            series: [
                {
                    name: w.real, type: "bar", barWidth: "55%", itemStyle: { color: ac },   // the legend swatch
                    data: data.real.map((v, i) => ({
                        value: v,
                        itemStyle: {
                            borderRadius: [5, 5, 0, 0],
                            color: data.empty[i] ? { type: "linear", x: 0, y: 0, x2: 0, y2: 1,
                                colorStops: [{ offset: 0, color: ac }, { offset: 1, color: bad }] } : ac,
                        },
                    })),
                },
                { name: w.sold, type: "line", data: data.sold, symbol: "none",
                  lineStyle: { color: mut, width: 1.5, type: "dashed" }, itemStyle: { color: mut } },
                { name: w.next, type: "line", data: pad(data.forecast, n), symbol: "circle", symbolSize: 5,
                  lineStyle: { color: ac2, width: 2, type: "dashed" }, itemStyle: { color: ac2 } },
            ],
        });
        const stock = echarts.init(this.stockRef.el);
        const days = data.stock.map((_v, i) => w.day.replace("%s", i));
        const marks = [{ name: w.order_at, yAxis: data.order_at, lineStyle: { color: "#D97706", type: "dashed" } }];
        if (data.delivery !== null) {
            marks.push({ name: w.delivery, xAxis: data.delivery, lineStyle: { color: mut, type: "dotted" } });
        }
        stock.setOption({
            grid: { left: 48, right: 16, top: 22, bottom: 26 },
            tooltip: { trigger: "axis" },
            xAxis: { type: "category", data: days, ...axis, splitLine: { show: false }, axisLabel: { color: mut, interval: 9 } },
            yAxis: { type: "value", ...axis },
            series: [{
                name: w.stock, type: "line", data: data.stock, symbol: "none", smooth: 0.2,
                lineStyle: { color: ac, width: 2 }, areaStyle: { color: ac, opacity: 0.12 },
                markLine: { symbol: "none", label: { color: mut, fontFamily: FONT, formatter: "{b}", position: "insideEndTop" },
                            data: marks },
            }],
        });
        this.charts = [demand, stock];
    }
}
fields.add("tk_reorder_story_chart", { component: StoryChart, supportedTypes: ["json"] });
