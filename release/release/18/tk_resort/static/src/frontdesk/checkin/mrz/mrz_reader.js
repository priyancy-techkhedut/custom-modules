/**
 * Read the machine-readable zone (MRZ) of a passport or ID card in the browser: tesseract.js with the MRZ
 * model and the `mrz` parser (static/lib/mrz, loaded on first use only), after our preprocessing. Nothing
 * leaves the device. A reading counts only when its check digits validate (the scanner also waits for two
 * frames to agree), and the guest always confirms the fields.
 */
import { loadJS } from "@web/core/assets";
import { extractMrz } from "@tk_resort/frontdesk/checkin/mrz/mrz_extract";
import { ISO3_TO_ISO2 } from "@tk_resort/frontdesk/checkin/mrz/iso3";
import { preprocessMrz } from "@tk_resort/frontdesk/checkin/mrz/preprocess";

const makeCanvas = (w, h) => Object.assign(document.createElement("canvas"), { width: w, height: h });

export async function loadMrzLibs(libBase) {
    await loadJS(`${libBase}/tesseract/tesseract.min.js`);
    await loadJS(`${libBase}/mrz/mrz.iife.min.js`);
}

export async function createMrzWorker(libBase) {
    const worker = await window.Tesseract.createWorker("mrz", 1 /* LSTM only */, {
        workerPath: `${libBase}/tesseract/worker.min.js`,
        corePath: `${libBase}/tesseract/core`,
        langPath: `${libBase}/tesseract/lang`,
        workerBlobURL: false,
        gzip: true,
        cacheMethod: "none",
    }, { load_system_dawg: "0", load_freq_dawg: "0" });
    await worker.setParameters({
        tessedit_pageseg_mode: "6",
        tessedit_char_whitelist: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<",
    });
    return worker;
}

/** source: <img>, <video>, canvas…; rect: the guide frame in source pixels (or null for all of it). */
export async function readMrz(worker, source, rect = null) {
    const { canvas } = preprocessMrz(source, rect, makeCanvas, "full");
    const { data } = await worker.recognize(canvas);
    const best = extractMrz(data.text, window.MRZ.parse);
    if (!best) {
        return { ok: false };
    }
    const structOk = best.result.details.every((d) => d.valid || /invalid state code: UTO$/.test(d.error || ""));
    return { ok: best.allChecksOk && structOk, lines: best.lines, result: best.result };
}

function mrzDate(value, future) {
    if (!/^\d{6}$/.test(value || "")) {
        return "";
    }
    const yy = Number(value.slice(0, 2));
    const thisYear = new Date().getFullYear() % 100;
    // birth dates are in the past, expiry dates (mostly) in the future
    const century = future ? (yy < 70 ? 2000 : 1900) : (yy > thisYear ? 1900 : 2000);
    return `${century + yy}-${value.slice(2, 4)}-${value.slice(4, 6)}`;
}

function country(code) {
    const key = (code || "").replace(/</g, "");
    return ISO3_TO_ISO2[key] || "";
}

/** The registration card fields of a parsed MRZ (the guest checks them before signing). */
export function mrzToCard(result) {
    const f = result.fields || {};
    const code = (f.documentCode || "").replace(/</g, "");
    return {
        document_type: code.startsWith("P") ? "passport" : "id_card",
        document_number: (f.documentNumber || "").replace(/</g, ""),
        document_country: country(f.issuingState),
        nationality: country(f.nationality),
        birthdate: mrzDate(f.birthDate, false),
        document_expiry: mrzDate(f.expirationDate, true),
        name: [f.firstName, f.lastName].filter(Boolean).join(" "),
    };
}
