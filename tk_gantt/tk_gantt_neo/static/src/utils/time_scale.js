/**
 * Time-scale ticks for the ruler and the grid lines, in the browser's local time
 * (the Odoo web client shows dates in local time). Plain JS: no Odoo import, so the
 * render core runs in the benchmark page and in unit tests alike.
 *
 * Moments are epoch seconds (UTC), as in the payload.
 */

export const HOUR = 3600;
export const DAY = 86400;

/** Zoom presets (pixels per day). Continuous zoom moves between them. */
export const ZOOM_LEVELS = [
    { key: "hour", pxPerDay: 1152 },
    { key: "day", pxPerDay: 64 },
    { key: "week", pxPerDay: 22 },
    { key: "month", pxPerDay: 6 },
    { key: "quarter", pxPerDay: 2.4 },
    { key: "year", pxPerDay: 0.9 },
];
export const MIN_PX_PER_DAY = 0.2;
export const MAX_PX_PER_DAY = 4800;

export function zoomPreset(key) {
    return ZOOM_LEVELS.find((level) => level.key === key) || ZOOM_LEVELS[2];
}

/** The preset closest to a free zoom (log scale), for the toolbar label. */
export function nearestLevel(pxPerDay) {
    let best = ZOOM_LEVELS[0];
    for (const level of ZOOM_LEVELS) {
        if (Math.abs(Math.log(level.pxPerDay / pxPerDay)) < Math.abs(Math.log(best.pxPerDay / pxPerDay))) {
            best = level;
        }
    }
    return best.key;
}

// --- calendar units in local time -------------------------------------------

const UNITS = {
    hour: { seconds: HOUR },
    day: { seconds: DAY },
    week: { seconds: 7 * DAY },
    month: { seconds: 30.44 * DAY },
    quarter: { seconds: 91.3 * DAY },
    year: { seconds: 365.25 * DAY },
};

/** Candidate minor ticks, finest first: [unit, step, minimum px so its label fits]. */
const MINOR_STEPS = [
    ["hour", 1, 40], ["hour", 3, 40], ["hour", 6, 40], ["hour", 12, 40],
    ["day", 1, 22], ["week", 1, 30], ["month", 1, 26], ["quarter", 1, 30],
    ["year", 1, 36], ["year", 5, 40], ["year", 10, 40], ["year", 50, 40],
];

/** Major tier for a minor tier. */
const MAJOR_OF = { hour: ["day", 1], day: ["week", 1], week: ["month", 1], month: ["year", 1], quarter: ["year", 1] };

export function floorTo(unit, step, date) {
    const d = new Date(date.getTime());
    switch (unit) {
        case "hour":
            d.setMinutes(0, 0, 0);
            d.setHours(d.getHours() - (d.getHours() % step));
            return d;
        case "day":
            d.setHours(0, 0, 0, 0);
            return d;
        case "week": {
            d.setHours(0, 0, 0, 0);
            const offset = (d.getDay() + 6) % 7; // ISO: weeks start on Monday
            d.setDate(d.getDate() - offset);
            return d;
        }
        case "month":
            return new Date(d.getFullYear(), d.getMonth(), 1);
        case "quarter":
            return new Date(d.getFullYear(), d.getMonth() - (d.getMonth() % 3), 1);
        case "year":
            return new Date(d.getFullYear() - (d.getFullYear() % step), 0, 1);
    }
    return d;
}

export function addUnit(unit, step, date) {
    const d = new Date(date.getTime());
    switch (unit) {
        case "hour":
            d.setHours(d.getHours() + step);
            return d;
        case "day":
            d.setDate(d.getDate() + step);
            return d;
        case "week":
            d.setDate(d.getDate() + 7 * step);
            return d;
        case "month":
            return new Date(d.getFullYear(), d.getMonth() + step, 1);
        case "quarter":
            return new Date(d.getFullYear(), d.getMonth() + 3 * step, 1);
        case "year":
            return new Date(d.getFullYear() + step, 0, 1);
    }
    return d;
}

/** ISO 8601 week number. */
export function isoWeek(date) {
    const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
    const day = d.getUTCDay() || 7;
    d.setUTCDate(d.getUTCDate() + 4 - day);
    const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
    return Math.ceil(((d - yearStart) / 86400000 + 1) / 7);
}

// the letters before a week and a quarter number; the screen passes them translated
export const TIME_WORDS = { week: "W", quarter: "Q" };

const numbers = new Map();
/** A number in the locale's digits (Arabic-Indic in Arabic), without grouping. */
function num(locale, value) {
    const key = locale || "";
    if (!numbers.has(key)) {
        numbers.set(key, new Intl.NumberFormat(locale, { useGrouping: false }));
    }
    return numbers.get(key).format(value);
}

const formatters = new Map();
function fmt(locale, options) {
    const key = locale + JSON.stringify(options);
    if (!formatters.has(key)) {
        formatters.set(key, new Intl.DateTimeFormat(locale, options));
    }
    return formatters.get(key);
}

function label(unit, step, date, locale, major, spacePx, words) {
    const week = () => words.week + num(locale, isoWeek(date));
    switch (unit) {
        case "hour":
            return fmt(locale, { hour: "numeric" }).format(date);
        case "day":
            if (major) {
                return fmt(locale, { weekday: "short", day: "numeric", month: "short" }).format(date);
            }
            return spacePx > 56
                ? fmt(locale, { weekday: "short", day: "numeric" }).format(date)
                : fmt(locale, { day: "numeric" }).format(date);
        case "week":
            return major
                ? `${week()} · ${fmt(locale, { day: "numeric", month: "short", year: "numeric" }).format(date)}`
                : spacePx > 90 ? `${week()} · ${fmt(locale, { day: "numeric", month: "short" }).format(date)}`
                    : week();
        case "month":
            return major || spacePx > 120
                ? fmt(locale, { month: "long", year: "numeric" }).format(date)
                : fmt(locale, { month: spacePx > 34 ? "short" : "narrow" }).format(date);
        case "quarter":
            return words.quarter + num(locale, Math.floor(date.getMonth() / 3) + 1)
                + (major || spacePx > 60 ? " " + num(locale, date.getFullYear()) : "");
        case "year":
            return step > 1 ? `${num(locale, date.getFullYear())}–${num(locale, date.getFullYear() + step - 1)}`
                : num(locale, date.getFullYear());
    }
    return "";
}

function pickMinor(pxPerDay) {
    for (const [unit, step, minPx] of MINOR_STEPS) {
        if ((UNITS[unit].seconds * step / DAY) * pxPerDay >= minPx) {
            return [unit, step];
        }
    }
    return MINOR_STEPS[MINOR_STEPS.length - 1].slice(0, 2);
}

function pickMajor(minorUnit, minorStep, pxPerDay) {
    if (minorUnit === "year") {
        return ["year", minorStep * 10];
    }
    let [unit, step] = MAJOR_OF[minorUnit];
    if (minorUnit === "day" && (7 * pxPerDay) < 140) {
        unit = "month";  // weeks too narrow to name
    }
    if (minorUnit === "month" && 91.3 * pxPerDay >= 110) {
        unit = "quarter";
    }
    return [unit, step];
}

function ticksOf(unit, step, start, end, locale, major, pxPerDay, words) {
    const ticks = [];
    const spacePx = (UNITS[unit].seconds * step / DAY) * pxPerDay;
    let date = floorTo(unit, step, new Date(start * 1000));
    let guard = 0;
    while (date.getTime() / 1000 <= end && guard++ < 5000) {
        const next = addUnit(unit, step, date);
        ticks.push({
            ts: Math.round(date.getTime() / 1000),
            end: Math.round(next.getTime() / 1000),
            label: label(unit, step, date, locale, major, spacePx, words),
        });
        date = next;
    }
    return ticks;
}

/**
 * Two tiers of ticks covering [start, end] at this zoom.
 * @returns {{minorUnit: string, majorUnit: string, minor: object[], major: object[]}}
 */
export function computeTicks(start, end, pxPerDay, locale = "en-US", words = TIME_WORDS) {
    const [minorUnit, minorStep] = pickMinor(pxPerDay);
    const [majorUnit, majorStep] = pickMajor(minorUnit, minorStep, pxPerDay);
    return {
        minorUnit,
        majorUnit,
        minor: ticksOf(minorUnit, minorStep, start, end, locale, false, pxPerDay, words),
        major: ticksOf(majorUnit, majorStep, start, end, locale, true, pxPerDay, words),
    };
}

/** Local days [start, end) as {ts, end} (for whole-day shading). */
export function localDays(start, end) {
    const days = [];
    let date = floorTo("day", 1, new Date(start * 1000));
    let guard = 0;
    while (date.getTime() / 1000 < end && guard++ < 20000) {
        const next = addUnit("day", 1, date);
        days.push({ ts: Math.round(date.getTime() / 1000), end: Math.round(next.getTime() / 1000) });
        date = next;
    }
    return days;
}
