/**
 * The Control Room's building blocks, shared by the Overview and every branch: pastel and sparkline tiles, a card
 * head with its "i" (how the figure is made), the insight line, chips, rings, the gauge, rank rows, dumbbells,
 * stacked bars, mini figures, legends, rows that open something, and the empty state. Colours are theme tokens
 * (TOKENS in theme.js), never fixed hex, so each block follows Light / Dark and the five colour themes.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { TOKENS } from "../theme";
import { Icon } from "./icons";

/** `**bold**` parts of a sentence: [{text, bold}]. */
export function richParts(text) {
    return String(text || "").split("**").map((part, index) => ({ text: part, bold: index % 2 === 1 }))
        .filter((part) => part.text);
}

/** A CSS colour for a token name (violet, lilac, mint…), or the value as given. */
export function colorVar(name) {
    return TOKENS[name] ? `var(${TOKENS[name]})` : name || `var(${TOKENS.violet})`;
}

/** The line colour of a state: on track in the theme's accent, watch amber, act now red. */
export function stateVar(state) {
    return { good: "var(--cr-violet)", warn: "var(--cr-warn-line)", bad: "var(--cr-bad)" }[state] || "var(--cr-faint)";
}

export function stateWord(state) {
    return { good: _t("on track"), warn: _t("watch"), bad: _t("act now"), none: _t("no data yet") }[state] || "";
}

const STATE = { type: String, optional: true };
const CHIP = { type: [Object, Boolean], optional: true }; // {state, text}, or false for none
// what a click opens: the records behind the figure ({model, ids | domain}), a record or an action; false: nothing
const OPEN = { type: [Object, Boolean], optional: true };

/** The name of the invisible button over a clickable figure. */
export function openLabel(figure) {
    return _t("Show the records behind %(figure)s", { figure: figure || "" });
}

/** Opening the records behind a figure, for the blocks below (a tile, a row of a list, a part of a bar). */
class Clickable extends Component {
    openLabel(figure) {
        return openLabel(figure);
    }
    openSpec(spec) {
        if (spec) {
            this.env.tkCr.open(spec);
        }
    }
}

export class Chip extends Component {
    static template = "tk_resort.CrChip";
    static props = { state: STATE, text: String };
}

export class Rich extends Component {
    static template = "tk_resort.CrRich";
    static props = { text: { type: String, optional: true } };
    get parts() {
        return richParts(this.props.text);
    }
}

/** The round "i": opens how the figure is made (the book entry `book`). */
export class InfoButton extends Component {
    static template = "tk_resort.CrInfoButton";
    static props = { book: String, title: { type: String, optional: true } };
    get label() {
        return this.props.title ? _t("How %(figure)s is made", { figure: this.props.title }) : _t("How this is made");
    }
    onClick(ev) {
        this.env.tkCr.openBook(this.props.book, ev.currentTarget);
    }
}

export class CardHead extends Component {
    static template = "tk_resort.CrCardHead";
    static components = { InfoButton };
    static props = {
        title: String, question: { type: String, optional: true }, book: { type: String, optional: true },
        headingId: { type: String, optional: true }, slots: { type: Object, optional: true },
    };
}

export class Insight extends Component {
    static template = "tk_resort.CrInsight";
    static components = { Rich };
    static props = { state: STATE, text: String };
}

export class EmptyState extends Component {
    static template = "tk_resort.CrEmpty";
    static components = { Icon };
    static props = { text: String, title: { type: String, optional: true }, icon: { type: String, optional: true } };
    static defaultProps = { icon: "info" };
}

/** A pastel tile of the Overview: lavender, periwinkle, mint or peach. */
export class PastelTile extends Clickable {
    static template = "tk_resort.CrPastelTile";
    static components = { Icon, InfoButton, Chip };
    static props = {
        tone: { type: String, optional: true }, icon: { type: String, optional: true }, label: String,
        value: String, sub: { type: String, optional: true }, chip: CHIP, book: { type: String, optional: true },
        open: OPEN,
    };
    static defaultProps = { tone: "lav", icon: "chart" };
}

/** A small line of the last values, the last point marked; its colour follows the state. */
export class Sparkline extends Component {
    static template = "tk_resort.CrSparkline";
    static props = {
        values: Array, state: STATE, width: { type: Number, optional: true }, height: { type: Number, optional: true },
    };
    static defaultProps = { width: 110, height: 42, state: "good" };

    get shape() {
        const values = this.props.values.filter((v) => v !== null && v !== undefined);
        const { width: w, height: h } = this.props;
        if (values.length < 2) {
            return false;
        }
        const min = Math.min(...values), max = Math.max(...values), span = max - min || 1;
        const points = values.map((v, i) => [(i / (values.length - 1)) * (w - 6) + 3, h - 5 - ((v - min) / span) * (h - 12)]);
        const line = points.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
        const last = points.at(-1);
        return {
            line, last, area: `${line} L${last[0].toFixed(1)} ${h} L${points[0][0].toFixed(1)} ${h} Z`,
            color: stateVar(this.props.state),
        };
    }
}

/** A white tile of a branch: label, chip, big figure, sparkline, a line under it. */
export class SparkTile extends Clickable {
    static template = "tk_resort.CrSparkTile";
    static components = { Chip, InfoButton, Sparkline };
    static props = {
        label: String, value: String, chip: CHIP, book: { type: String, optional: true },
        series: { type: Array, optional: true }, state: STATE, sub: { type: String, optional: true }, open: OPEN,
    };
}

/** A ring: `value` out of 100, coloured by its state. */
export class Ring extends Clickable {
    static template = "tk_resort.CrRing";
    static props = { value: Number, state: STATE, size: { type: Number, optional: true },
                     stroke: { type: Number, optional: true }, open: OPEN, label: { type: String, optional: true } };
    static defaultProps = { size: 92, stroke: 11, state: "good" };
    get geometry() {
        const { size, stroke, value } = this.props;
        const r = (size - stroke) / 2, length = 2 * Math.PI * r;
        const shown = (length * Math.max(0, Math.min(100, value))) / 100;
        return { c: size / 2, r, dash: `${shown.toFixed(1)} ${length.toFixed(1)}`, shown: shown.toFixed(1),
                 color: stateVar(this.props.state) };
    }
}

/**
 * The gauge of tonight: an arc of 240° filled to `value` (out of 100), with marks (a forecast, last year) as
 * dots on the arc, the figure in the middle.
 */
export class Gauge extends Clickable {
    static template = "tk_resort.CrGauge";
    static props = {
        value: { optional: true }, state: STATE, text: String, // value: a number out of 100, or null
        caption: { type: String, optional: true }, ariaLabel: String,
        marks: { type: Array, optional: true }, // [{value, color, label}]
        open: OPEN,
    };
    static defaultProps = { marks: [] };
    get geometry() {
        const R = 100, cx = 130, cy = 120, start = 150, sweep = 240;
        const point = (a) => [cx + R * Math.cos((a * Math.PI) / 180), cy + R * Math.sin((a * Math.PI) / 180)];
        const at = (v) => start + (sweep * Math.max(0, Math.min(100, v))) / 100;
        const arc = (a0, a1) => {
            const [x0, y0] = point(a0), [x1, y1] = point(a1);
            return `M${x0.toFixed(1)} ${y0.toFixed(1)} A${R} ${R} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`;
        };
        const value = this.props.value;
        const color = this.props.state === "good" || !this.props.state ? "var(--cr-orange)" : stateVar(this.props.state);
        return {
            track: arc(start, start + sweep),
            fill: value ? arc(start, at(value)) : false,
            knob: value !== null && value !== undefined ? point(at(value)) : false,
            color,
            marks: this.props.marks.filter((m) => m.value !== null && m.value !== undefined)
                .map((m) => ({ ...m, point: point(at(m.value)), fill: colorVar(m.color) })),
        };
    }
}

/** Rows with a bar each (0 to 100), an optional tick (a limit, an average) and a chip. */
export class RankRows extends Clickable {
    static template = "tk_resort.CrRankRows";
    static components = { Chip };
    static props = { rows: Array }; // [{name, meta, chip, bar, state | color, tick, ariaLabel, open}]
    color(row) {
        return row.color ? colorVar(row.color) : stateVar(row.state || "good");
    }
    width(row) {
        return `${Math.max(2, Math.min(100, row.bar || 0))}%`;
    }
}

/** Two values on one line (paid and kept, before and after): a hollow dot, a full dot, the span between. */
export class Dumbbell extends Clickable {
    static template = "tk_resort.CrDumbbell";
    static props = { rows: Array }; // [{name, meta, from, to, ariaLabel, open}] from/to in 0..100
    span(row) {
        return `left: ${Math.min(row.from, row.to)}%; width: ${Math.abs(row.to - row.from)}%`;
    }
}

/** One bar split in parts, with the key under it. */
export class StackedBar extends Clickable {
    static template = "tk_resort.CrStackedBar";
    static props = { parts: Array, ariaLabel: String }; // [{label, value, color, text, open}]
    get total() {
        return this.props.parts.reduce((sum, part) => sum + (part.value || 0), 0) || 1;
    }
    colorVar(name) {
        return colorVar(name);
    }
}

export class MiniStats extends Clickable {
    static template = "tk_resort.CrMiniStats";
    static props = { items: Array }; // [{value, label, open}]
}

export class Legend extends Component {
    static template = "tk_resort.CrLegend";
    static props = { items: Array, center: { type: Boolean, optional: true } }; // [{label, color, dash}]
    colorVar(name) {
        return colorVar(name);
    }
}

/** A row that opens something: a square icon, a label (and a line under it), a value or a chevron. */
export class TileRow extends Component {
    static template = "tk_resort.CrTileRow";
    static components = { Icon };
    static props = {
        icon: { type: String, optional: true }, label: String, sub: { type: String, optional: true },
        value: { type: String, optional: true }, open: { type: [Object, Boolean], optional: true },
        onClick: { type: Function, optional: true },
    };
    activate() {
        if (this.props.onClick) {
            this.props.onClick();
        } else if (this.props.open) {
            this.env.tkCr.open(this.props.open);
        }
    }
}

export const CR_COMPONENTS = {
    Icon, Chip, Rich, InfoButton, CardHead, Insight, EmptyState, PastelTile, Sparkline, SparkTile, Ring, Gauge,
    RankRows, Dumbbell, StackedBar, MiniStats, Legend, TileRow,
};
