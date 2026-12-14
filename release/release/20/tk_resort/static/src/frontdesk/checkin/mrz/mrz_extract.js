// Part of the MRZ reader (Phase 0 spike 4, spikes/mrz_ocr); runs in the browser only.

const CHECK_W = [7, 3, 1];
const cval = (c) => (c >= '0' && c <= '9' ? c.charCodeAt(0) - 48 : c === '<' ? 0 : c.charCodeAt(0) - 55);
export const checkDigit = (s) => String([...s].reduce((a, c, i) => a + cval(c) * CHECK_W[i % 3], 0) % 10);

/** Normalise raw OCR output into clean candidate lines. */
export function cleanLines(text) {
  return text
    .toUpperCase()
    .split(/\r?\n/)
    .map((l) =>
      l
        .replace(/[«‹(\[{]/g, '<') // common '<' confusions in generic models
        .replace(/\s+/g, '')
        .replace(/[^A-Z0-9<]/g, ''),
    )
    .filter((l) => l.length >= 20);
}

function fit(line, len, padEnd) {
  if (line.length === len) return [line];
  if (line.length < len) return padEnd ? [line + '<'.repeat(len - line.length)] : [];
  // too long: try every window of the right length (junk at either end)
  const out = [];
  for (let i = 0; i + len <= line.length; i++) out.push(line.slice(i, i + len));
  return out;
}

/**
 * Find the best MRZ in OCR text. Returns { lines, result } (result = mrz.parse output) or null.
 * Tries TD3 (2x44) and TD1 (3x30); prefers candidates where all check digits validate.
 */
export function extractMrz(text, parse) {
  const lines = cleanLines(text);
  const candidates = [];
  for (let i = 0; i + 1 < lines.length; i++) {
    const [a, b] = [lines[i], lines[i + 1]];
    if (a.length >= 38 && a.length <= 50 && b.length >= 42 && b.length <= 50) {
      for (const l1 of fit(a, 44, true)) for (const l2 of fit(b, 44, false)) candidates.push([l1, l2]);
    }
  }
  for (let i = 0; i + 2 < lines.length; i++) {
    const [a, b, c] = [lines[i], lines[i + 1], lines[i + 2]];
    if ([a, b, c].every((l) => l.length >= 26 && l.length <= 36)) {
      for (const l1 of fit(a, 30, true))
        for (const l2 of fit(b, 30, false)) for (const l3 of fit(c, 30, true)) candidates.push([l1, l2, l3]);
    }
  }
  let best = null;
  for (const cand of candidates) {
    let result;
    try {
      result = parse(cand, { autocorrect: true });
    } catch {
      continue;
    }
    const checks = result.details.filter((d) => /check digit/i.test(d.label));
    const okChecks = checks.filter((d) => d.valid).length;
    const score = okChecks * 10 + (result.valid ? 5 : 0);
    if (!best || score > best.score) best = { lines: cand, result, checks, score, allChecksOk: checks.length > 0 && okChecks === checks.length };
  }
  return best;
}
