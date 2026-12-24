// Part of the MRZ reader (Phase 0 spike 4, spikes/mrz_ocr); runs in the browser only.
// Steps: scale so the MRZ spans ~1400 px -> grayscale -> [flat-field] -> 1..99 % contrast stretch -> [deskew].
// mode: 'pre' | 'pre_deskew' | 'full' (flat-field + deskew, the recommended one)
import { estimateSkew } from "@tk_resort/frontdesk/checkin/mrz/deskew";

export const TARGET_W = 1400;

function maxFilter1D(src, dst, w, h, r, horizontal) {
  const outer = horizontal ? h : w, len = horizontal ? w : h;
  for (let a = 0; a < outer; a++) {
    for (let b = 0; b < len; b++) {
      let m = 0;
      const k1 = Math.min(len - 1, b + r);
      for (let k = Math.max(0, b - r); k <= k1; k++) {
        const v = horizontal ? src[a * w + k] : src[k * w + a];
        if (v > m) m = v;
      }
      if (horizontal) dst[a * w + b] = m; else dst[b * w + a] = m;
    }
  }
}

function boxBlur(src, w, h, r) {
  const I = new Float64Array((w + 1) * (h + 1));
  for (let y = 0; y < h; y++) {
    let row = 0;
    for (let x = 0; x < w; x++) { row += src[y * w + x]; I[(y + 1) * (w + 1) + x + 1] = I[y * (w + 1) + x + 1] + row; }
  }
  const out = new Float32Array(w * h);
  for (let y = 0; y < h; y++) {
    const y0 = Math.max(0, y - r), y1 = Math.min(h, y + r + 1);
    for (let x = 0; x < w; x++) {
      const x0 = Math.max(0, x - r), x1 = Math.min(w, x + r + 1);
      const s = I[y1 * (w + 1) + x1] - I[y0 * (w + 1) + x1] - I[y1 * (w + 1) + x0] + I[y0 * (w + 1) + x0];
      out[y * w + x] = s / ((y1 - y0) * (x1 - x0));
    }
  }
  return out;
}

function stretch(g) {
  const hist = new Uint32Array(256);
  for (const v of g) hist[v]++;
  const n = g.length; let acc = 0, lo = 0, hi = 255;
  for (let v = 0; v < 256; v++) { acc += hist[v]; if (acc >= n * 0.01) { lo = v; break; } }
  acc = 0;
  for (let v = 255; v >= 0; v--) { acc += hist[v]; if (acc >= n * 0.01) { hi = v; break; } }
  const span = Math.max(1, hi - lo);
  for (let j = 0; j < g.length; j++) g[j] = ((g[j] - lo) * 255) / span;
}

/**
 * @param source   anything drawImage() accepts (img, video frame, ImageBitmap, canvas)
 * @param srcRect  {x,y,w,h} crop in source pixels (the on-screen guide frame), or null for whole source
 * @param makeCanvas (w,h) => canvas   (browser: (w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h}))
 * @returns {canvas, skew}
 */
export function preprocessMrz(source, srcRect, makeCanvas, mode = 'full') {
  const sw = srcRect ? srcRect.w : source.width, sh = srcRect ? srcRect.h : source.height;
  const scale = Math.min(4, Math.max(1, TARGET_W / sw));
  const w = Math.round(sw * scale), h = Math.round(sh * scale);
  const cv = makeCanvas(w, h);
  const ctx = cv.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  if (srcRect) ctx.drawImage(source, srcRect.x, srcRect.y, srcRect.w, srcRect.h, 0, 0, w, h);
  else ctx.drawImage(source, 0, 0, w, h);
  const id = ctx.getImageData(0, 0, w, h);
  const px = id.data;
  const g = new Uint8ClampedArray(w * h);
  for (let i = 0, j = 0; i < px.length; i += 4, j++) g[j] = (px[i] * 299 + px[i + 1] * 587 + px[i + 2] * 114) / 1000;
  if (mode === 'full') {
    // flat-field: paper brightness = max filter (~stroke width) + wide box blur; divide it out
    const r = Math.max(4, Math.round(w / 140));
    const t1 = new Uint8ClampedArray(w * h), t2 = new Uint8ClampedArray(w * h);
    maxFilter1D(g, t1, w, h, r, true);
    maxFilter1D(t1, t2, w, h, r, false);
    const bg = boxBlur(t2, w, h, r * 3);
    for (let j = 0; j < g.length; j++) g[j] = Math.min(255, (255 * g[j]) / Math.max(1, bg[j]));
  }
  stretch(g);
  for (let i = 0, j = 0; i < px.length; i += 4, j++) { px[i] = px[i + 1] = px[i + 2] = g[j]; px[i + 3] = 255; }
  ctx.putImageData(id, 0, 0);
  let skew = 0;
  if (mode === 'pre_deskew' || mode === 'full') {
    skew = estimateSkew(g, w, h, 5);
    if (Math.abs(skew) >= 0.2) {
      const cv2 = makeCanvas(w, h);
      const c2 = cv2.getContext('2d');
      c2.fillStyle = '#fff';
      c2.fillRect(0, 0, w, h);
      c2.translate(w / 2, h / 2);
      c2.rotate((skew * Math.PI) / 180);
      c2.translate(-w / 2, -h / 2);
      c2.drawImage(cv, 0, 0);
      return { canvas: cv2, skew };
    }
  }
  return { canvas: cv, skew };
}
