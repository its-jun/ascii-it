/* ascii-it engine: the browser port of ascii-it/scripts/ascii_it.py.
   image -> character grid -> rendered canvas / SVG / text. No dependencies. */
(function (global) {
  "use strict";

  const CHARSETS = {
    ghost: " ..::-+=*",
    classic: " .:-=+*#%@",
    soft: " .:-=+",
    refined: " .:-=+e8@",
    hash: " .-+#",
    pony: " ^A",
    dots: " .·:•",
    stitch: " .:+xX",
    blocks: " ░▒▓█",
    binary: " 01",
    stars: " .·+*✦",
    digits: " 1742356980",
    pixel: " ·▪■",
    sketch: " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@",
    bloom: " .:-=+*#%@",
  };

  const PALETTE = {
    cream: "#fff2d6", ivory: "#fffbef", white: "#ffffff", black: "#111111", charcoal: "#2b2b2b",
    ink: "#1c1c28", crimson: "#c41e3a", wine: "#6e1423", cherry: "#d2042d", blush: "#f4c2c2",
    rose: "#e8a0a8", peach: "#ffcba4", butter: "#fff1a8", gold: "#e6c068", sage: "#9caf88",
    moss: "#5b6b3a", mint: "#bfe8d0", sky: "#bcd9f5", denim: "#3b5b8c", lilac: "#cdb4e6",
    lavender: "#e3d4f7", olive: "#3b3a2e", matrix: "#33ff66",
  };

  const DEFAULTS = {
    mode: "fill", focus: "auto", charset: "ghost", color: "#fff2d6", bg: "photo",
    bgBlur: 1.5, bgFade: 0.18, fadeColor: "#1d1b19", grain: 0.05, glow: 0, bold: 0,
    density: 1, cols: 100, lineHeight: 1.15, minLevel: 0, invert: "auto",
    blackPoint: 0, whitePoint: 255, contrast: 1, gamma: 1, saturation: 1, brighten: 1,
    edgeThreshold: 0.35, edge: 0.25, sensitivity: 0.5, stars: 0, starColor: "", seed: 7, opacity: 1,
  };

  // the same presets as the skill (the contour styles stay in the skill)
  const STYLES = {
    petal: { label: "petal", note: "soft glyphs over the photo", focus: "auto", charset: "ghost", color: "#fff1ec", bg: "photo", bgBlur: 1.5, bgFade: 0.10, fadeColor: "#1d1b19", grain: 0.05, glow: 1, bold: 1, density: 0.9, cols: 115, minLevel: 0, blackPoint: 60 },
    ghost: { label: "ghost", note: "dreamy, glowing, sparse", focus: "auto", charset: "ghost", color: "#fff2d6", bg: "photo", bgBlur: 1.5, bgFade: 0.18, fadeColor: "#1d1b19", grain: 0.05, glow: 1, bold: 1, density: 0.72, cols: 80, minLevel: 1 },
    pony: { label: "pony", note: "little ^A marks on paper, with stars", focus: "auto", charset: "pony", color: "#3b3a2e", bg: "#fbf8ec", grain: 0, glow: 0, bold: 0, density: 1, cols: 72, minLevel: 1, stars: 6, lineHeight: 1.05 },
    ember: { label: "ember", note: "the photo's own colours on dark", focus: "auto", charset: " .:-=+*#", color: "source", bg: "dark", glow: 0.8, bold: 1, density: 1, cols: 115, minLevel: 0, blackPoint: 60, saturation: 1.4, brighten: 1.5 },
    ink: { label: "ink", note: "grey glyphs on paper", focus: "auto", charset: "classic", color: "#3a3a3a", bg: "#fbfaf7", cols: 120, grain: 0 },
    stitch: { label: "stitch", note: "coloured x's, like embroidery", focus: "auto", charset: "stitch", color: "source", bg: "photo", bgBlur: 1.5, bgFade: 0.45, fadeColor: "#ffffff", grain: 0.03, bold: 1, cols: 80 },
    neon: { label: "neon", note: "photo colours on black", focus: "all", charset: "classic", color: "source", bg: "#07070a", glow: 0.9, cols: 110, saturation: 1.5, brighten: 1.6 },
    bloom: { label: "bloom", note: "coral glyphs on deep wine, with traced edges", focus: "auto", charset: "bloom", color: "#ef6b60", bg: "#2a0407", grain: 0, glow: 0.25, bold: 0, density: 1, cols: 110, edge: 0.55, lineHeight: 1.1 },
    sketch: { label: "sketch", note: "a pencil-like drawing in punctuation", focus: "auto", charset: "sketch", color: "#3d3d3d", bg: "#ffffff", grain: 0, cols: 130, edge: 0.45, lineHeight: 1.0 },
    digits: { label: "digits", note: "the subject made of numbers", focus: "auto", charset: "digits", color: "#1a1a1a", bg: "#ffffff", grain: 0, cols: 80, edge: 0.4, lineHeight: 1.0, minLevel: 1 },
    pixel: { label: "pixel", note: "a dot-matrix print", focus: "auto", charset: "pixel", color: "#111111", bg: "#ffffff", grain: 0, cols: 90, edge: 0.3, lineHeight: 0.62 },
    outline: { label: "outline", note: "a line drawing in - | / \\", mode: "outline", focus: "auto", charset: "classic", color: "#2b2b2b", bg: "#fbf8ec", cols: 110, grain: 0 },
    classic: { label: "classic", note: "white terminal text on black", focus: "all", charset: "classic", color: "#f2f2f2", bg: "#0b0b0b", cols: 110, grain: 0 },
  };

  // ---------- helpers ----------
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const probe = document.createElement("canvas").getContext("2d");
  function parseColor(c) {
    if (!c) return null;
    c = String(c).trim();
    if (PALETTE[c.toLowerCase()]) c = PALETTE[c.toLowerCase()];
    probe.fillStyle = "#010203"; probe.fillStyle = c;
    const out = probe.fillStyle;
    if (out === "#010203" && c.toLowerCase() !== "#010203") return null;
    if (out[0] === "#") return [parseInt(out.slice(1, 3), 16), parseInt(out.slice(3, 5), 16), parseInt(out.slice(5, 7), 16)];
    const m = out.match(/[\d.]+/g); return m ? [+m[0], +m[1], +m[2]] : null;
  }
  const hex = (rgb) => "#" + rgb.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
  const lum = (r, g, b) => (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);

  function otsu(values) {
    const bins = 64, hist = new Array(bins).fill(0);
    let n = 0;
    for (const v of values) { hist[Math.min(bins - 1, Math.floor(v * bins))]++; n++; }
    let sum = 0; for (let i = 0; i < bins; i++) sum += i * hist[i];
    let sumB = 0, wB = 0, best = 0, th = 0;
    for (let i = 0; i < bins; i++) {
      wB += hist[i]; if (!wB) continue;
      const wF = n - wB; if (!wF) break;
      sumB += i * hist[i];
      const mB = sumB / wB, mF = (sum - sumB) / wF, between = wB * wF * (mB - mF) ** 2;
      if (between > best) { best = between; th = i; }
    }
    return (th + 0.5) / bins;
  }

  let charRatio = null; // width / font-size of the monospace font
  const FONT = 'Menlo, "DejaVu Sans Mono", Consolas, "Liberation Mono", ui-monospace, monospace';
  function getCharRatio() {
    if (charRatio) return charRatio;
    probe.font = "100px " + FONT;
    charRatio = probe.measureText("MMMMMMMMMM").width / 1000 || 0.6;
    return charRatio;
  }

  function resolve(opts) {
    const style = STYLES[opts.style] || STYLES.petal;
    const o = Object.assign({}, DEFAULTS, style, opts);
    o.styleBg = style.bg;
    return o;
  }

  // Subject finder: background = cells joined to the frame edge whose colour is close
  // to the edge colour. Anything it can't reach (the subject, its insides) stays.
  function findSubject(R, G, B, rows, cols, bc, sensitivity) {
    const N = rows * cols, dist = new Float32Array(N);
    let mx = 1e-3;
    for (let k = 0; k < N; k++) {
      const dr = R[k] - bc[0], dg = G[k] - bc[1], db = B[k] - bc[2];
      dist[k] = Math.sqrt(0.3 * dr * dr + 0.59 * dg * dg + 0.11 * db * db + 0.5 * ((dr - dg) ** 2 + (dg - db) ** 2) / 2);
      if (dist[k] > mx) mx = dist[k];
    }
    for (let k = 0; k < N; k++) dist[k] /= mx;
    let t = otsu(dist) * (1.15 - 0.6 * (sensitivity == null ? 0.5 : sensitivity));
    t = Math.max(0.04, Math.min(0.6, t));
    // outlines act as walls, so a white petal on a white background isn't flooded
    const Lr = new Float32Array(N);
    for (let k = 0; k < N; k++) Lr[k] = lum(R[k], G[k], B[k]);
    const ed = new Float32Array(N), eds = [];
    for (let r = 1; r < rows - 1; r++) for (let c = 1; c < cols - 1; c++) {
      const p = (dr, dc) => Lr[(r + dr) * cols + c + dc];
      const gx = p(-1, 1) + 2 * p(0, 1) + p(1, 1) - p(-1, -1) - 2 * p(0, -1) - p(1, -1);
      const gy = p(1, -1) + 2 * p(1, 0) + p(1, 1) - p(-1, -1) - 2 * p(-1, 0) - p(-1, 1);
      const k = r * cols + c; ed[k] = Math.hypot(gx, gy); eds.push(ed[k]);
    }
    eds.sort((a, b) => a - b);
    const e95 = Math.max(1e-3, eds[Math.floor(eds.length * 0.95)] || 1e-3);
    let wall = Math.max(0.05, 0.22 * (1.2 - (sensitivity == null ? 0.5 : sensitivity)));
    // walls only help on a calm, plain background; on a busy one (foliage) they'd stop the fill everywhere
    let busy = 0, ne = 0;
    for (let c = 1; c < cols - 1; c++) for (const r of [1, rows - 2]) { ne++; if (ed[r * cols + c] / e95 >= wall) busy++; }
    for (let r = 1; r < rows - 1; r++) for (const c of [1, cols - 2]) { ne++; if (ed[r * cols + c] / e95 >= wall) busy++; }
    if (busy > ne * 0.12) wall = Infinity;
    // flood fill the background from every edge cell
    const bg = new Uint8Array(N), stack = [];
    const push = (k) => { if (!bg[k] && dist[k] <= t && ed[k] / e95 < wall) { bg[k] = 1; stack.push(k); } };
    for (let c = 0; c < cols; c++) { push(c); push((rows - 1) * cols + c); }
    for (let r = 0; r < rows; r++) { push(r * cols); push(r * cols + cols - 1); }
    while (stack.length) {
      const k = stack.pop(), r = (k / cols) | 0, c = k % cols;
      if (c > 0) push(k - 1); if (c < cols - 1) push(k + 1);
      if (r > 0) push(k - cols); if (r < rows - 1) push(k + cols);
    }
    let mask = new Uint8Array(N);
    for (let k = 0; k < N; k++) mask[k] = bg[k] ? 0 : 1;
    // connected parts: keep the main subject and sizeable pieces, drop specks and edge clutter
    const lab = new Int32Array(N).fill(-1), comps = [];
    for (let k0 = 0; k0 < N; k0++) {
      if (!mask[k0] || lab[k0] >= 0) continue;
      const id = comps.length, st = [k0]; lab[k0] = id;
      let size = 0, edge = 0, sx = 0, sy = 0;
      while (st.length) {
        const k = st.pop(), r = (k / cols) | 0, c = k % cols; size++; sx += c; sy += r;
        if (r === 0 || c === 0 || r === rows - 1 || c === cols - 1) edge++;
        const nb = [c > 0 ? k - 1 : -1, c < cols - 1 ? k + 1 : -1, r > 0 ? k - cols : -1, r < rows - 1 ? k + cols : -1];
        for (const q of nb) if (q >= 0 && mask[q] && lab[q] < 0) { lab[q] = id; st.push(q); }
      }
      const cx = sx / size / cols - 0.5, cy = sy / size / rows - 0.5;
      comps.push({ size, edge, score: size * (1.2 - Math.hypot(cx, cy)) });
    }
    if (!comps.length) return mask;
    const main = comps.reduce((a, b) => (b.score > a.score ? b : a));
    const keep = comps.map((cp) => cp === main || (cp.size >= Math.max(6, main.size * 0.04) && cp.edge < cp.size * 0.25));
    for (let k = 0; k < N; k++) if (mask[k] && !keep[lab[k]]) mask[k] = 0;
    // grow by one cell so soft edges aren't clipped
    const grown = mask.slice();
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const k = r * cols + c; if (mask[k]) continue;
      if ((c > 0 && mask[k - 1]) || (c < cols - 1 && mask[k + 1]) || (r > 0 && mask[k - cols]) || (r < rows - 1 && mask[k + cols])) grown[k] = dist[k] > t * 0.6 ? 1 : 0;
    }
    return grown;
  }

  // Detect the subject on a fixed fine grid (so faint outlines don't break up at low detail),
  // then map it onto the glyph grid.
  function detectAtFixedRes(img, W, H, rows, cols, sensitivity) {
    const dw = 160, dh = Math.max(24, Math.round((dw * H) / W));
    const cv = document.createElement("canvas"); cv.width = dw; cv.height = dh;
    const cx = cv.getContext("2d", { willReadFrequently: true });
    cx.imageSmoothingEnabled = true; cx.imageSmoothingQuality = "high";
    cx.drawImage(img, 0, 0, dw, dh);
    const d = cx.getImageData(0, 0, dw, dh).data, n = dw * dh;
    const R = new Float32Array(n), G = new Float32Array(n), B = new Float32Array(n);
    for (let k = 0; k < n; k++) { R[k] = d[k * 4]; G[k] = d[k * 4 + 1]; B[k] = d[k * 4 + 2]; }
    const edge = [];
    for (let c = 0; c < dw; c++) edge.push(c, (dh - 1) * dw + c);
    for (let r = 1; r < dh - 1; r++) edge.push(r * dw, r * dw + dw - 1);
    const med = (arr) => { const a = arr.slice().sort((x, y) => x - y); return a[a.length >> 1]; };
    const bc = [med(edge.map((k) => R[k])), med(edge.map((k) => G[k])), med(edge.map((k) => B[k]))];
    const fine = findSubject(R, G, B, dh, dw, bc, sensitivity);
    const mask = new Uint8Array(rows * cols);
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const y0 = Math.floor((r * dh) / rows), y1 = Math.max(y0 + 1, Math.floor(((r + 1) * dh) / rows));
      const x0 = Math.floor((c * dw) / cols), x1 = Math.max(x0 + 1, Math.floor(((c + 1) * dw) / cols));
      let on = 0, tot = 0;
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { on += fine[y * dw + x]; tot++; }
      mask[r * cols + c] = on / tot >= 0.35 ? 1 : 0;
    }
    return mask;
  }

  // ---------- image -> grid ----------
  function makeGrid(img, opts) {
    const o = resolve(opts);
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
    const cr = getCharRatio();
    const cols = Math.max(8, Math.round(o.cols));
    const cellW = W / cols, cellH = (cellW / cr) * o.lineHeight;
    const rows = Math.max(4, Math.round(H / cellH));
    const S = 3, sw = cols * S, sh = rows * S;
    const cv = document.createElement("canvas"); cv.width = sw; cv.height = sh;
    const cx = cv.getContext("2d", { willReadFrequently: true });
    cx.imageSmoothingEnabled = true; cx.imageSmoothingQuality = "high";
    cx.drawImage(img, 0, 0, sw, sh);
    const d = cx.getImageData(0, 0, sw, sh).data;

    const N = cols * rows;
    const R = new Float32Array(N), G = new Float32Array(N), B = new Float32Array(N), A = new Float32Array(N), L = new Float32Array(N);
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      let rr = 0, gg = 0, bb = 0, aa = 0;
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        const i = ((r * S + y) * sw + c * S + x) * 4;
        const a = d[i + 3] / 255; rr += d[i] * a; gg += d[i + 1] * a; bb += d[i + 2] * a; aa += a;
      }
      const k = r * cols + c, inv = aa > 0 ? 1 / aa : 0;
      R[k] = rr * inv; G[k] = gg * inv; B[k] = bb * inv; A[k] = aa / (S * S);
      L[k] = lum(R[k], G[k], B[k]);
    }

    // ---- background model: the median colour around the frame edge ----
    const edgeIdx = [];
    for (let c = 0; c < cols; c++) edgeIdx.push(c, (rows - 1) * cols + c);
    for (let r = 1; r < rows - 1; r++) edgeIdx.push(r * cols, r * cols + cols - 1);
    const med = (arr) => { const a = arr.slice().sort((x, y) => x - y); return a[a.length >> 1]; };
    const bc = [med(edgeIdx.map((k) => R[k])), med(edgeIdx.map((k) => G[k])), med(edgeIdx.map((k) => B[k]))];
    const bgLum = lum(bc[0], bc[1], bc[2]);

    // ---- focus mask: which cells belong to the subject ----
    const hasAlpha = A.some((a) => a < 0.98);
    let mask = new Uint8Array(N).fill(1);
    let focusNote = "";
    if (hasAlpha) {
      for (let k = 0; k < N; k++) mask[k] = A[k] > 0.5 ? 1 : 0;
    } else if (o.focus === "auto") {
      mask = detectAtFixedRes(img, W, H, rows, cols, o.sensitivity);
      let on = 0; for (let k = 0; k < N; k++) on += mask[k];
      if (on < 0.03 * N || on > 0.94 * N) { mask.fill(1); focusNote = "no clear subject found, so the whole frame is used"; }
    }

    // tone: stretch across the subject only (1st..99th percentile), then points, contrast, gamma
    const inSub = []; for (let k = 0; k < N; k++) if (mask[k]) inSub.push(L[k]);
    const sorted = (inSub.length > 20 ? inSub : Array.from(L)).sort((a, b) => a - b);
    const lo = sorted[Math.floor(sorted.length * 0.01)], hi = sorted[Math.floor(sorted.length * 0.99)];
    const span = Math.max(1e-3, hi - lo);
    const bp = o.blackPoint / 255, wp = Math.max(bp + 0.01, o.whitePoint / 255);
    for (let k = 0; k < N; k++) {
      let v = (L[k] - lo) / span;
      v = (v - bp) / (wp - bp);
      v = (clamp01(v) - 0.5) * o.contrast + 0.5;
      v = Math.pow(clamp01(v), 1 / Math.max(0.05, o.gamma));
      L[k] = clamp01(v);
    }

    const subjectFound = !mask.every((v) => v);
    // ---- which tones get the dense glyphs ----
    // ink darker than what's behind it draws the dark parts; lighter ink draws the bright parts
    let denseOnBright;
    if (o.invert === true || o.invert === "true") denseOnBright = false;
    else if (o.invert === false || o.invert === "false") denseOnBright = true;
    else {
      let refLum = bgLum;
      if (o.bg === "dark") refLum = bgLum * 0.3;
      else if (o.bg === "photo" && typeof o.bgImageLum === "number") refLum = o.bgImageLum;
      else if (o.bg !== "photo" && o.bg !== "none") { const c = parseColor(o.bg); if (c) refLum = lum(c[0], c[1], c[2]); }
      if (o.bg === "photo" && o.bgFade > 0) { const f = parseColor(o.fadeColor) || [0, 0, 0]; refLum = refLum * (1 - o.bgFade) + lum(f[0], f[1], f[2]) * o.bgFade; }
      let inkLum;
      if (o.color === "source") inkLum = refLum < 0.5 ? 1 : 0;
      else { const c = parseColor(o.color) || [255, 242, 214]; inkLum = lum(c[0], c[1], c[2]); }
      denseOnBright = Math.abs(inkLum - refLum) < 0.04 ? refLum < 0.5 : inkLum > refLum;
    }

    // ---- edges: the subject's outline and strong inner lines get heavier glyphs ----
    const edgeW = new Float32Array(N);
    if (o.edge > 0 || o.mode === "outline") {
      let mx = 1e-3;
      for (let r = 1; r < rows - 1; r++) for (let c = 1; c < cols - 1; c++) {
        const p = (dr, dc) => L[(r + dr) * cols + c + dc];
        const gx = p(-1, 1) + 2 * p(0, 1) + p(1, 1) - p(-1, -1) - 2 * p(0, -1) - p(1, -1);
        const gy = p(1, -1) + 2 * p(1, 0) + p(1, 1) - p(-1, -1) - 2 * p(-1, 0) - p(-1, 1);
        const k = r * cols + c; edgeW[k] = Math.hypot(gx, gy); if (edgeW[k] > mx) mx = edgeW[k];
      }
      for (let k = 0; k < N; k++) edgeW[k] = Math.min(1, (edgeW[k] / mx) * 1.6);
      if (o.focus === "auto" && !mask.every((v) => v)) {
        for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
          const k = r * cols + c; if (!mask[k]) continue;
          const rim = (c > 0 && !mask[k - 1]) || (c < cols - 1 && !mask[k + 1]) || (r > 0 && !mask[k - cols]) || (r < rows - 1 && !mask[k + cols]);
          if (rim) edgeW[k] = 1;
        }
      }
    }

    const chars = Array.from(CHARSETS[o.charset] || o.charset || CHARSETS.ghost);
    if (chars[0] !== " ") chars.unshift(" ");
    const n = chars.length;
    const rnd = mulberry32(o.seed);
    const grid = [];

    // outline mode: direction of the tone gradient
    let mag = null, ang = null;
    if (o.mode === "outline") {
      mag = new Float32Array(N); ang = new Float32Array(N); let mx = 1e-3;
      for (let r = 1; r < rows - 1; r++) for (let c = 1; c < cols - 1; c++) {
        const p = (dr, dc) => L[(r + dr) * cols + c + dc];
        const gx = p(-1, 1) + 2 * p(0, 1) + p(1, 1) - p(-1, -1) - 2 * p(0, -1) - p(1, -1);
        const gy = p(1, -1) + 2 * p(1, 0) + p(1, 1) - p(-1, -1) - 2 * p(-1, 0) - p(-1, 1);
        const k = r * cols + c; mag[k] = Math.hypot(gx, gy); ang[k] = Math.atan2(gy, gx); if (mag[k] > mx) mx = mag[k];
      }
      for (let k = 0; k < N; k++) mag[k] /= mx;
    }

    for (let r = 0; r < rows; r++) {
      const row = [];
      for (let c = 0; c < cols; c++) {
        const k = r * cols + c;
        let ch = " ";
        if (mask[k]) {
          if (o.mode === "outline") {
            if (mag[k] > o.edgeThreshold * 0.6) {
              let a = ((ang[k] * 180) / Math.PI + 180) % 180; // gradient angle; the edge runs across it
              ch = a < 22.5 || a >= 157.5 ? "|" : a < 67.5 ? "\\" : a < 112.5 ? "-" : "/";
            }
          } else {
            const t = denseOnBright ? L[k] : 1 - L[k];
            let idx = Math.min(n - 1, Math.floor(t * n));
            if (o.edge > 0) idx = Math.max(idx, Math.min(n - 1, Math.round(edgeW[k] * o.edge * (n - 1))));
            // inside a found subject every cell gets at least the lightest glyph, so the whole shape reads
            const floor = Math.max(o.minLevel, subjectFound ? 1 : 0);
            if (idx < floor) idx = Math.min(n - 1, floor);
            ch = chars[idx];
          }
          if (ch !== " " && o.density < 1 && edgeW[k] * o.edge < 0.5 && rnd() > o.density) ch = " ";
        }
        row.push(ch);
      }
      grid.push(row);
    }
    const bmed = bc;
    let glyphs = 0; for (const row of grid) for (const ch of row) if (ch !== " ") glyphs++;
    return { grid, rows, cols, R, G, B, opts: o, img, bmed, glyphs, cr, mask, focusNote, denseOnBright };
  }

  // ---------- colours ----------
  function glyphColor(g, k, fixed) {
    if (fixed) return fixed;
    const o = g.opts;
    let r = g.R[k], gg = g.G[k], b = g.B[k];
    const m = (r + gg + b) / 3;
    r = m + (r - m) * o.saturation; gg = m + (gg - m) * o.saturation; b = m + (b - m) * o.saturation;
    return hex([r * o.brighten, gg * o.brighten, b * o.brighten]);
  }

  let grainTile = null;
  function getGrain() {
    if (grainTile) return grainTile;
    grainTile = document.createElement("canvas"); grainTile.width = grainTile.height = 256;
    const x = grainTile.getContext("2d"), id = x.createImageData(256, 256), rnd = mulberry32(99);
    for (let i = 0; i < id.data.length; i += 4) { const v = rnd() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; }
    x.putImageData(id, 0, 0); return grainTile;
  }

  function drawCover(ctx, img, W, H) {
    const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height;
    const s = Math.max(W / iw, H / ih), w = iw * s, h = ih * s;
    ctx.drawImage(img, (W - w) / 2, (H - h) / 2, w, h);
  }

  // background only (used by the renderer and the SVG export)
  function renderBackground(g, W, H, bgImage) {
    const o = g.opts, cv = document.createElement("canvas"); cv.width = W; cv.height = H;
    const ctx = cv.getContext("2d");
    if (o.bg === "none") return null;
    if (o.bg === "photo") {
      const blur = (o.bgBlur * W) / 1000;
      ctx.filter = blur > 0.2 ? `blur(${blur}px)` : "none";
      const pad = blur * 3; // avoid soft edges from the blur
      ctx.save(); ctx.translate(-pad, -pad);
      drawCover(ctx, bgImage || g.img, W + pad * 2, H + pad * 2);
      ctx.restore(); ctx.filter = "none";
      if (o.bgFade > 0) { ctx.globalAlpha = o.bgFade; ctx.fillStyle = o.fadeColor; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; }
    } else if (o.bg === "dark") {
      ctx.fillStyle = hex(g.bmed.map((v) => v * 0.3)); ctx.fillRect(0, 0, W, H);
    } else {
      ctx.fillStyle = hex(parseColor(o.bg) || [251, 248, 236]); ctx.fillRect(0, 0, W, H);
    }
    if (o.grain > 0) {
      ctx.globalAlpha = o.grain * 1.6; ctx.globalCompositeOperation = "overlay";
      ctx.fillStyle = ctx.createPattern(getGrain(), "repeat"); ctx.fillRect(0, 0, W, H);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
    return cv;
  }

  function starList(g, W, H) {
    const o = g.opts; if (!o.stars) return [];
    const rnd = mulberry32(o.seed * 31 + 5), out = [], fs = (W / g.cols / g.cr);
    for (let i = 0; i < o.stars; i++) {
      out.push({ x: 0.06 + rnd() * 0.88, y: 0.06 + rnd() * 0.88, s: fs * (1.6 + rnd() * 1.4), a: 0.35 + rnd() * 0.65, ch: rnd() < 0.8 ? "★" : "✦" });
    }
    return out;
  }

  // ---------- render to a canvas ----------
  function render(g, canvas, W, extra) {
    extra = extra || {};
    const o = g.opts;
    const H = Math.round((W * (g.img.naturalHeight || g.img.height)) / (g.img.naturalWidth || g.img.width));
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, W, H);
    const bg = renderBackground(g, W, H, extra.bgImage);
    if (bg) ctx.drawImage(bg, 0, 0);

    const cellW = W / g.cols, cellH = H / g.rows, fs = cellW / g.cr;
    const layer = document.createElement("canvas"); layer.width = W; layer.height = H;
    const lx = layer.getContext("2d");
    lx.font = `${o.bold ? 600 : 400} ${fs}px ${FONT}`;
    lx.textBaseline = "middle"; lx.textAlign = "left";
    const fixedRgb = o.color === "source" ? null : parseColor(o.color) || [255, 242, 214];
    const fixed = fixedRgb ? hex(fixedRgb) : null;
    if (o.bold) { lx.lineWidth = fs * 0.035 * o.bold; lx.lineJoin = "round"; }
    for (let r = 0; r < g.rows; r++) {
      const y = (r + 0.5) * cellH;
      for (let c = 0; c < g.cols; c++) {
        const ch = g.grid[r][c]; if (ch === " ") continue;
        const col = glyphColor(g, r * g.cols + c, fixed);
        lx.fillStyle = col; lx.fillText(ch, c * cellW, y);
        if (o.bold) { lx.strokeStyle = col; lx.strokeText(ch, c * cellW, y); }
      }
    }
    // stars sprinkle
    const stars = starList(g, W, H);
    const starCol = hex(parseColor(o.starColor) || fixedRgb || [255, 242, 214]);
    lx.textAlign = "center";
    for (const s of stars) {
      lx.globalAlpha = s.a * (extra.twinkle ? extra.twinkle(s) : 1);
      lx.font = `${s.s}px ${FONT}`; lx.fillStyle = starCol; lx.fillText(s.ch, s.x * W, s.y * H);
    }
    lx.globalAlpha = 1;

    ctx.globalAlpha = o.opacity;
    if (o.glow > 0 && o.bg !== "none") {
      ctx.save(); ctx.filter = `blur(${Math.max(1, fs * 0.5)}px)`;
      ctx.globalAlpha = Math.min(1, o.glow * 0.9) * o.opacity; ctx.drawImage(layer, 0, 0);
      ctx.restore();
    }
    ctx.globalAlpha = o.opacity;
    ctx.drawImage(layer, 0, 0);
    ctx.globalAlpha = 1;
    return canvas;
  }

  // ---------- exports ----------
  function toText(g) {
    let lines = g.grid.map((r) => r.join("").replace(/\s+$/, ""));
    while (lines.length && !lines[0].trim()) lines.shift();
    while (lines.length && !lines[lines.length - 1].trim()) lines.pop();
    const ind = Math.min(...lines.filter((l) => l.trim()).map((l) => l.match(/^ */)[0].length));
    return lines.map((l) => l.slice(ind)).join("\n");
  }

  function toSVG(g, W, extra) {
    extra = extra || {};
    const o = g.opts;
    const H = Math.round((W * (g.img.naturalHeight || g.img.height)) / (g.img.naturalWidth || g.img.width));
    const cellW = W / g.cols, cellH = H / g.rows, fs = cellW / g.cr;
    const esc = { "&": "&amp;", "<": "&lt;", ">": "&gt;" };
    const parts = [`<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">`];
    const bg = renderBackground(g, W, H, extra.bgImage);
    if (bg) {
      if (o.bg === "photo" || o.grain > 0) parts.push(`<image id="bgphoto" width="${W}" height="${H}" href="${bg.toDataURL("image/jpeg", 0.88)}"/>`);
      else parts.push(`<rect id="bgrect" width="100%" height="100%" fill="${hex(o.bg === "dark" ? g.bmed.map((v) => v * 0.3) : parseColor(o.bg))}"/>`);
    }
    if (o.glow > 0 && o.bg !== "none") parts.push(`<defs><filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="${(fs * 0.45).toFixed(2)}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`);
    const fixedRgb = o.color === "source" ? null : parseColor(o.color) || [255, 242, 214];
    const fixed = fixedRgb ? hex(fixedRgb) : null;
    const stroke = o.bold ? ` stroke-width="${(fs * 0.035 * o.bold).toFixed(2)}" stroke-linejoin="round"` : "";
    parts.push(`<g id="glyphs" font-family='${FONT}' font-size="${fs.toFixed(2)}" font-weight="${o.bold ? 600 : 400}" opacity="${o.opacity}"${o.glow > 0 && o.bg !== "none" ? ' filter="url(#glow)"' : ""} xml:space="preserve" style="white-space:pre" dominant-baseline="central">`);
    for (let r = 0; r < g.rows; r++) {
      const y = ((r + 0.5) * cellH).toFixed(2);
      if (fixed) {
        const line = g.grid[r].map((ch) => (ch === " " ? "&#160;" : esc[ch] || ch)).join("");
        if (!g.grid[r].some((ch) => ch !== " ")) continue;
        parts.push(`<text x="0" y="${y}" textLength="${W}" lengthAdjust="spacing" fill="${fixed}"${o.bold ? ` stroke="${fixed}"` + stroke : ""}>${line}</text>`);
      } else {
        for (let c = 0; c < g.cols; c++) {
          const ch = g.grid[r][c]; if (ch === " ") continue;
          const col = glyphColor(g, r * g.cols + c, null);
          parts.push(`<text x="${(c * cellW).toFixed(2)}" y="${y}" fill="${col}"${o.bold ? ` stroke="${col}"` + stroke : ""}>${esc[ch] || ch}</text>`);
        }
      }
    }
    const starCol = hex(parseColor(o.starColor) || fixedRgb || [255, 242, 214]);
    for (const s of starList(g, W, H)) parts.push(`<text x="${(s.x * W).toFixed(1)}" y="${(s.y * H).toFixed(1)}" font-size="${s.s.toFixed(1)}" text-anchor="middle" fill="${starCol}" fill-opacity="${s.a.toFixed(2)}">${s.ch}</text>`);
    parts.push("</g></svg>");
    return parts.join("\n");
  }

  global.AsciiIt = { CHARSETS, PALETTE, STYLES, DEFAULTS, makeGrid, render, toSVG, toText, parseColor, hex, resolve };
})(window);
