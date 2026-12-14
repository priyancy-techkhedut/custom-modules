// Part of the MRZ reader (Phase 0 spike 4, spikes/mrz_ocr); runs in the browser only.
// gray: Uint8ClampedArray (w*h) of luminance 0..255. Returns the skew angle in degrees
// (positive = text rises to the right in image coordinates, i.e. rotate by +angle to fix).

function otsu(gray) {
  const hist = new Float64Array(256);
  for (const v of gray) hist[v]++;
  const total = gray.length;
  let sum = 0;
  for (let i = 0; i < 256; i++) sum += i * hist[i];
  let sumB = 0, wB = 0, best = 0, thr = 127;
  for (let t = 0; t < 256; t++) {
    wB += hist[t];
    if (!wB) continue;
    const wF = total - wB;
    if (!wF) break;
    sumB += t * hist[t];
    const mB = sumB / wB, mF = (sum - sumB) / wF;
    const between = wB * wF * (mB - mF) ** 2;
    if (between > best) { best = between; thr = t; }
  }
  return thr;
}

export function estimateSkew(gray, w, h, maxDeg = 5) {
  // subsample to ~600 px wide for speed
  const step = Math.max(1, Math.floor(w / 600));
  const thr = otsu(gray);
  const xs = [], ys = [];
  for (let y = 0; y < h; y += step)
    for (let x = 0; x < w; x += step) if (gray[y * w + x] < thr) { xs.push(x); ys.push(y); }
  if (xs.length < 50) return 0;
  const score = (deg) => {
    const t = Math.tan((deg * Math.PI) / 180);
    const bins = new Map();
    for (let i = 0; i < xs.length; i++) {
      const b = Math.round((ys[i] + xs[i] * t) / step);
      bins.set(b, (bins.get(b) || 0) + 1);
    }
    let s = 0;
    for (const c of bins.values()) s += c * c;
    return s;
  };
  let bestDeg = 0, bestScore = -1;
  for (let d = -maxDeg; d <= maxDeg + 1e-9; d += 0.25) {
    const s = score(d);
    if (s > bestScore) { bestScore = s; bestDeg = d; }
  }
  const coarse = bestDeg;
  for (let d = coarse - 0.25; d <= coarse + 0.25 + 1e-9; d += 0.05) {
    const s = score(d);
    if (s > bestScore) { bestScore = s; bestDeg = d; }
  }
  return +bestDeg.toFixed(2);
}
