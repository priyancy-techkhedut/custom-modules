/**
 * The S-curve's geometry (plan 12, Phase 8): planned value of the baseline, earned value and
 * actual cost up to the status date, the forecast from there to the estimate at completion.
 * A plain function of the data the server sends (tk.gantt.evm.gantt_neo_evm): the component
 * only draws what it returns.
 */

/** The axis top: the first of 1, 1.2, 2, 2.4, 4, 6, 8, 10 times a power of ten that is at least
 * `value` (each splits into four round ticks). */
export function niceMax(value) {
    if (!(value > 0)) {
        return 1;
    }
    const power = 10 ** Math.floor(Math.log10(value));
    return [1, 1.2, 2, 2.4, 4, 6, 8, 10].map((step) => Number((step * power).toPrecision(12)))
        .find((candidate) => candidate >= value - 1e-9);
}

const compactFormats = new Map();
/** "1.2M €": short amounts for the axis. */
export function compactMoney(value, currency = {}, locale = undefined) {
    const key = `${locale}|${currency.code}`;
    if (!compactFormats.has(key)) {
        let format;
        try {
            format = new Intl.NumberFormat(locale, {
                notation: "compact", maximumFractionDigits: 1, style: "currency", currency: currency.code || "USD",
            });
        } catch {
            format = new Intl.NumberFormat(locale, { notation: "compact", maximumFractionDigits: 1 });
        }
        compactFormats.set(key, format);
    }
    return compactFormats.get(key).format(value);
}

export function scurveModel(data, { width = 800, height = 320, locale = undefined } = {}) {
    const series = {
        pv: data.pv || [], ev: data.ev || [], ac: data.ac || [], forecast: data.forecast || [],
    };
    const points = Object.values(series).flat();
    if (!points.length) {
        return null;
    }
    const plot = { left: 76, right: width - 16, top: 16, bottom: height - 28 };
    const t0 = Math.min(...points.map((point) => point[0]));
    const t1 = Math.max(...points.map((point) => point[0]), data.status_date || t0);
    const top = niceMax(Math.max(data.bac || 0, data.eac || 0, ...points.map((point) => point[1])) * 1.05);
    const x = (ts) => plot.left + ((ts - t0) / (t1 - t0 || 1)) * (plot.right - plot.left);
    const y = (value) => plot.top + (1 - value / top) * (plot.bottom - plot.top);
    const path = (list) => list.map(([ts, value], index) => `${index ? "L" : "M"}${x(ts).toFixed(1)},${y(value).toFixed(1)}`)
        .join(" ");
    const yTicks = [0, 0.25, 0.5, 0.75, 1].map((share) => ({
        y: y(top * share), label: compactMoney(top * share, data.currency, locale),
    }));
    // the first day of each month (local time), labelled with the month; Mondays on short charts
    const xTicks = [];
    const day = new Date(t0 * 1000);
    if ((t1 - t0) / 86400 <= 62) {
        const date = new Intl.DateTimeFormat(locale, { day: "numeric", month: "short" });
        let cursor = new Date(day.getFullYear(), day.getMonth(), day.getDate() + ((8 - day.getDay()) % 7));
        while (cursor.getTime() / 1000 <= t1) {
            xTicks.push({ x: x(cursor.getTime() / 1000), label: date.format(cursor) });
            cursor = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate() + 7);
        }
    } else {
        const month = new Intl.DateTimeFormat(locale, { month: "short" });
        const monthYear = new Intl.DateTimeFormat(locale, { month: "short", year: "numeric" });
        let cursor = new Date(day.getFullYear(), day.getMonth() + 1, 1);
        const spanMonths = (t1 - t0) / (86400 * 30.4);
        const every = spanMonths > 18 ? 3 : spanMonths > 9 ? 2 : 1;
        while (cursor.getTime() / 1000 <= t1) {
            xTicks.push({ x: x(cursor.getTime() / 1000),
                          label: cursor.getMonth() === 0 || !xTicks.length ? monthYear.format(cursor) : month.format(cursor) });
            cursor = new Date(cursor.getFullYear(), cursor.getMonth() + every, 1);
        }
    }
    return {
        width, height, plot, xTicks, yTicks,
        paths: Object.fromEntries(Object.entries(series).map(([name, list]) => [name, path(list)])),
        dots: {
            ev: series.ev.map(([ts, value]) => ({ x: x(ts), y: y(value) })),
            ac: series.ac.map(([ts, value]) => ({ x: x(ts), y: y(value) })),
        },
        status: data.status_date ? x(data.status_date) : null,
        bac: data.bac ? y(data.bac) : null,
        eac: series.forecast.length ? { x: x(series.forecast.at(-1)[0]), y: y(data.eac) } : null,
    };
}
