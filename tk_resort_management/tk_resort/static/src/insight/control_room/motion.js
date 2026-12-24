/**
 * The Control Room's motion (the rest is in motion.scss): the figures of a screen count up as it enters. Nothing
 * moves when the computer asks for reduced motion.
 */
import { browser } from "@web/core/browser/browser";

export function reducedMotion() {
    return !!browser.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

export function delay(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

// the big figures of tiles, minis, the gauge, the health score, the photo's stats, a donut's centre
const FIGURES = ".cr-big, .cr-mini > b, .cr-gauge .cr-mid > b, .cr-score b, .cr-stat > b, .cr-center-label b";
// a number as the server formatted it: digits with group or decimal marks (comma, dot, no-break spaces)
const NUMBER = /\d[\d.,  ]*\d|\d/;
const SPACES = "  ";

/** {value, decimals, group, point} of a formatted number ("12,996", "4.41", "12 996", "4,41"), or null. */
function parse(token) {
    const marks = token.match(/[.,  ]/g) || [];
    let group = "", point = "";
    if (marks.length) {
        const last = marks.at(-1);
        const tail = token.slice(token.lastIndexOf(last) + 1);
        if (new Set(marks).size > 1) {
            point = last;
            group = marks.find((mark) => mark !== last);
        } else if (SPACES.includes(last) || (tail.length === 3 && (marks.length > 1 || token.length > 4))) {
            group = last;
        } else {
            point = last;
        }
    }
    const [whole, fraction = ""] = point ? token.split(point) : [token];
    const value = parseFloat(`${whole.split(group || "\u0000").join("")}.${fraction || "0"}`);
    return Number.isFinite(value) ? { value, decimals: fraction.length, group, point } : null;
}

function format(number, { decimals, group, point }) {
    const [whole, fraction] = number.toFixed(decimals).split(".");
    const grouped = group ? whole.replace(/\B(?=(\d{3})+(?!\d))/g, group) : whole;
    return fraction ? `${grouped}${point || "."}${fraction}` : grouped;
}

/**
 * The figures under `root` count up from zero to what they show, one after the other. The text node is the one
 * Owl rendered: if Owl changes it meanwhile (a refresh), the count stops and Owl's text stays.
 */
export function countUp(root, { duration = 950, stagger = 45 } = {}) {
    if (!root || reducedMotion()) {
        return;
    }
    const start = performance.now();
    [...root.querySelectorAll(FIGURES)].slice(0, 40).forEach((element, index) => {
        const text = element.firstChild;
        if (!text || text.nodeType !== Node.TEXT_NODE) {
            return;
        }
        const final = text.nodeValue;
        const match = final.match(NUMBER);
        const number = match && parse(match[0]);
        if (!number || !number.value) {
            return;
        }
        const before = final.slice(0, match.index), after = final.slice(match.index + match[0].length);
        const begin = start + 120 + index * stagger;
        let written = `${before}${format(0, number)}${after}`;
        text.nodeValue = written;
        const frame = (now) => {
            if (text.nodeValue !== written) {
                return; // Owl wrote a new figure: it wins
            }
            const t = Math.min(1, Math.max(0, (now - begin) / duration));
            const eased = 1 - Math.pow(1 - t, 4);
            written = t >= 1 ? final : `${before}${format(number.value * eased, number)}${after}`;
            text.nodeValue = written;
            if (t < 1) {
                requestAnimationFrame(frame);
            }
        };
        requestAnimationFrame(frame);
    });
}
