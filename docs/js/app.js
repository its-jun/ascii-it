/* ascii-it website: hero, studio (upload → ascii it → edit → copy) */
(function () {
  "use strict";
  const A = window.AsciiIt;
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
  const SAMPLES = {
    gallop: { src: "assets/gallop.jpg", style: "pony", name: "galloping-horse" },
    rearing: { src: "assets/rearing.jpg", style: "ink", name: "rearing-horse" },
    flower: { src: "assets/flower.jpg", style: "bloom", name: "lily" },
    butterfly: { src: "assets/butterfly.jpg", style: "ghost", name: "butterfly", behind: "forest", edits: { cols: 110, density: 0.95, glow: 0.7 } },
  };
  const BEHIND = { hills: "assets/hills.jpg", forest: "assets/forest.jpg", western: "assets/western.jpg" };
  const imgCache = {};

  function loadImage(src, maxSide) {
    if (imgCache[src]) return imgCache[src];
    const p = new Promise((ok, fail) => {
      const im = new Image();
      im.onload = () => {
        const s = Math.min(1, (maxSide || 1400) / Math.max(im.naturalWidth, im.naturalHeight));
        if (s >= 1) return ok(im);
        const c = document.createElement("canvas");
        c.width = Math.round(im.naturalWidth * s); c.height = Math.round(im.naturalHeight * s);
        c.getContext("2d").drawImage(im, 0, 0, c.width, c.height);
        ok(c);
      };
      im.onerror = () => fail(new Error("Couldn't read that image"));
      im.src = src;
    });
    if (!src.startsWith("blob:")) imgCache[src] = p;
    return p;
  }

  let toastTimer;
  function toast(msg) {
    const t = $("#toast"); t.textContent = msg; t.classList.add("show");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("show"), 2200);
  }

  /* ---------------- wordmark: "ascii-it" drawn in its own characters ---------------- */
  function buildWordmark() {
    // a tiny hand-drawn bitmap font, so the letters stay crisp at any size
    const F = {
      a: ["     ", "     ", "AAAA ", "    A", " AAAA", "A   A", " AAAA"],
      s: ["     ", "     ", " AAAA", "A    ", " AAA ", "    A", "AAAA "],
      c: ["     ", "     ", " AAAA", "A    ", "A    ", "A    ", " AAAA"],
      i: ["   ", " A ", "   ", "AA ", " A ", " A ", "AAA"],
      "-": ["    ", "    ", "    ", "    ", "AAAA", "    ", "    "],
      t: ["    ", " A  ", "AAAA", " A  ", " A  ", " A  ", "  AA"],
    };
    const word = "ascii-it";
    const rows = F.a.length;
    const lines = [];
    for (let r = 0; r < rows; r++) lines.push(Array.from(word).map((ch) => F[ch][r]).join("  "));
    // caps: a cell with nothing above it gets a ^
    const out = lines.map((line, r) => Array.from(line).map((ch, c) => (ch === "A" && (!lines[r - 1] || lines[r - 1][c] !== "A") && lines[r + 1] && lines[r + 1][c] === "A" ? "^" : ch)).join("").replace(/\s+$/, ""));
    const pre = $("#wordmark");
    pre.textContent = out.join("\n");
    pre.dataset.cols = Math.max(...lines.map((l) => l.length));
    fitWordmark();
  }
  function fitWordmark() {
    const pre = $("#wordmark"), cols = +pre.dataset.cols || 40;
    const w = pre.parentElement.clientWidth;
    const probe = document.createElement("canvas").getContext("2d");
    probe.font = "100px " + getComputedStyle(pre).fontFamily;
    const ratio = probe.measureText("MMMMMMMMMM").width / 1000 || 0.6;
    pre.style.fontSize = Math.min(30, (w * 0.98) / (cols * ratio)) + "px";
  }

  /* ---------------- hero: the galloping horse, on paper and on a field ---------------- */
  const HERO_STARS = [
    [17, 14, "★", 0.35], [47, 12, "★", 0.45], [76, 7, "★", 0.3], [83, 36, "★", 1], [21, 41, "★", 1],
    [63, 70, "✦", 0.7], [12, 78, "★", 0.6], [90, 84, "✦", 0.5],
  ];
  async function buildHero() {
    try {
      const [horse, hills] = await Promise.all([loadImage("assets/gallop_hero.jpg", 1000), loadImage(BEHIND.hills, 1400)]);
      const common = { style: "pony", cols: 72, stars: 0, density: 1, seed: 3, bold: 0, lineHeight: 1.12 };
      const gp = A.makeGrid(horse, Object.assign({}, common, { color: "#3b3a2e", bg: "#fbf8ec" }));
      A.render(gp, $("#heroPaper"), 1000);
      const gf = A.makeGrid(horse, Object.assign({}, common, { color: "#ffffff", bg: "photo", bgBlur: 0.6, bgFade: 0.04, fadeColor: "#ffffff", grain: 0.07, invert: "true", glow: 0.15 }));
      A.render(gf, $("#heroField"), 1000, { bgImage: hills });
    } catch (e) { console.warn(e); }
    const box = $("#heroStars");
    HERO_STARS.forEach(([x, y, ch, a], i) => {
      const s = document.createElement("span");
      s.textContent = ch; s.style.left = x + "%"; s.style.top = y + "%";
      s.style.fontSize = `clamp(12px, ${1.6 + (i % 3) * 0.5}vw, ${20 + (i % 3) * 6}px)`;
      s.style.animationDelay = (i * 0.45) + "s"; s.dataset.a = a;
      box.appendChild(s);
    });
    setHero("paper");
    let auto = setInterval(() => setHero(heroMode === "paper" ? "field" : "paper"), 4200);
    $$("[data-hero]").forEach((b) => b.addEventListener("click", () => { clearInterval(auto); setHero(b.dataset.hero); }));
  }
  let heroMode = "paper";
  function setHero(mode) {
    heroMode = mode;
    $("#heroField").classList.toggle("hidden-layer", mode !== "field");
    $$("[data-hero]").forEach((b) => b.classList.toggle("active", b.dataset.hero === mode));
    $$("#heroStars span").forEach((s) => { s.style.color = mode === "field" ? "#ffffff" : `rgba(59,58,46,${s.dataset.a})`; });
  }

  /* ---------------- studio ---------------- */
  const S = { src: null, name: "ascii", style: "petal", edits: {}, behind: null, behindKey: "", behindLum: null, g: null };
  const opts = () => Object.assign({ style: S.style }, S.edits, S.behindLum != null ? { bgImageLum: S.behindLum } : {});
  function imageLum(im) {
    const c = document.createElement("canvas"); c.width = c.height = 16;
    const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0, 16, 16);
    const d = x.getImageData(0, 0, 16, 16).data; let s = 0;
    for (let i = 0; i < d.length; i += 4) s += (0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]) / 255;
    return s / 256;
  }
  const out = $("#out");

  function setProgress(step) {
    $$("#progress li").forEach((li) => {
      const n = +li.dataset.step;
      li.classList.toggle("done", n < step); li.classList.toggle("on", n === step);
    });
  }

  // style chips
  const stylesBox = $("#styles");
  Object.entries(A.STYLES).forEach(([key, st]) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "pill"; b.textContent = st.label; b.dataset.style = key; b.title = st.note;
    b.addEventListener("click", () => { S.style = key; S.edits = {}; syncControls(); schedule(); setProgress(3); });
    stylesBox.appendChild(b);
  });

  // swatches
  const SW = ["cream", "white", "black", "olive", "crimson", "blush", "rose", "sage", "sky", "lilac", "gold"];
  const swBox = $("#swatches");
  SW.forEach((name) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "sw"; b.style.background = A.PALETTE[name]; b.title = name; b.setAttribute("aria-label", name); b.dataset.color = A.PALETTE[name];
    b.addEventListener("click", () => setEdit("color", A.PALETTE[name]));
    swBox.appendChild(b);
  });
  $("#colorWheel").addEventListener("input", (e) => setEdit("color", e.target.value));
  $("#colorText").addEventListener("input", (e) => { const c = A.parseColor(e.target.value); if (c) setEdit("color", A.hex(c), true); });
  $("#colorSource").addEventListener("click", () => setEdit("color", "source"));

  // background
  $$("#bgChips [data-bg]").forEach((b) => b.addEventListener("click", () => setEdit("bg", b.dataset.bg)));
  $$("#focusChips [data-focus]").forEach((b) => b.addEventListener("click", () => setEdit("focus", b.dataset.focus)));
  $("#bgColor").addEventListener("input", (e) => setEdit("bg", e.target.value));
  $("#bgColor").addEventListener("click", (e) => { e.stopPropagation(); setEdit("bg", e.target.value); });
  $$("[data-behind]").forEach((b) => b.addEventListener("click", async () => {
    const k = b.dataset.behind;
    S.behindKey = k; S.behind = k ? await loadImage(BEHIND[k], 1600) : null; S.behindLum = S.behind ? imageLum(S.behind) : null;
    if (k) S.edits.bg = "photo";
    syncControls(); schedule(); setProgress(4);
  }));
  $("#behindFile").addEventListener("change", async (e) => {
    const f = e.target.files[0]; if (!f) return;
    S.behind = await loadImage(URL.createObjectURL(f), 1600); S.behindKey = "own"; S.behindLum = imageLum(S.behind); S.edits.bg = "photo";
    syncControls(); schedule(); setProgress(4);
  });

  // sliders and selects
  const RANGES = { cols: 0, density: 2, contrast: 2, blackPoint: 0, glow: 2, bold: 0, stars: 0, edge: 2 };
  Object.keys(RANGES).forEach((k) => $("#" + k).addEventListener("input", (e) => setEdit(k, +e.target.value)));
  const csSel = $("#charset");
  Object.entries(A.CHARSETS).forEach(([k, v]) => { const o = document.createElement("option"); o.value = k; o.textContent = `${k}  ${v.trim()}`; csSel.appendChild(o); });
  const customOpt = document.createElement("option"); customOpt.value = "__custom"; customOpt.textContent = "custom"; csSel.appendChild(customOpt);
  csSel.addEventListener("change", (e) => { if (e.target.value !== "__custom") { $("#charsetText").value = ""; setEdit("charset", e.target.value); } });
  $("#charsetText").addEventListener("input", (e) => { const v = e.target.value; if (v.trim()) setEdit("charset", " " + v.replace(/^ +/, ""), true); });
  $("#invert").addEventListener("change", (e) => setEdit("invert", e.target.checked ? flipValue() : "auto"));
  $("#reshuffle").addEventListener("click", () => setEdit("seed", Math.floor(Math.random() * 1e6)));
  $("#reset").addEventListener("click", () => { S.edits = {}; S.behind = null; S.behindKey = ""; S.behindLum = null; syncControls(); schedule(); });

  function flipValue() {
    // flip relative to what the style does on its own
    const o = A.resolve(Object.assign({}, opts(), { invert: "auto" }));
    const ref = o.bg === "none" ? o.styleBg : o.bg;
    let bright = true;
    if (!(ref === "photo" || ref === "dark" || ref === "none")) { const c = A.parseColor(ref); bright = c ? (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255 < 0.5 : true; }
    return bright ? "true" : "false";
  }

  function setEdit(k, v, keepText) {
    S.edits[k] = v;
    syncControls(keepText); schedule(); setProgress(4);
  }

  function syncControls(keepText) {
    const o = A.resolve(opts());
    $$("#styles .pill").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.style === S.style)));
    $("#styleNote").textContent = A.STYLES[S.style].note;
    $$("#swatches .sw").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.color === String(o.color).toLowerCase())));
    $("#colorSource").setAttribute("aria-pressed", String(o.color === "source"));
    if (o.color !== "source") { const c = A.parseColor(o.color); if (c) $("#colorWheel").value = A.hex(c); }
    if (!keepText) $("#colorText").value = "";
    const bgKey = ["photo", "#fbf8ec", "dark", "none"].includes(o.bg) ? o.bg : "custom";
    $$("#bgChips [data-bg]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.bg === bgKey)));
    $("#bgChips .colorpill").classList.toggle("active", bgKey === "custom");
    if (bgKey === "custom") { const c = A.parseColor(o.bg); if (c) $("#bgColor").value = A.hex(c); }
    $$("[data-behind]").forEach((b) => b.setAttribute("aria-pressed", String(o.bg === "photo" && b.dataset.behind === (S.behindKey === "own" ? "_" : S.behindKey))));
    Object.entries(RANGES).forEach(([k, dp]) => { $("#" + k).value = o[k]; $("#" + k + "Out").textContent = (+o[k]).toFixed(dp); });
    if (A.CHARSETS[o.charset]) { csSel.value = o.charset; $("#charsetText").value = ""; } else if (!keepText) { csSel.value = "__custom"; $("#charsetText").value = o.charset.trim(); } else { csSel.value = "__custom"; }
    $("#invert").checked = o.invert !== "auto";
    $$("#focusChips [data-focus]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.focus === (o.focus === "all" ? "all" : "auto"))));
  }

  let pending = false;
  function schedule() {
    if (!S.src || pending) return; pending = true;
    requestAnimationFrame(() => {
      pending = false;
      const t0 = performance.now();
      S.g = A.makeGrid(S.src, opts());
      const wrap = $("#canvasWrap");
      const w = Math.min(1600, Math.round((wrap.clientWidth || 800) * (window.devicePixelRatio || 1)));
      A.render(S.g, out, w, { bgImage: S.behind });
      $("#stats").textContent = `${S.g.cols}×${S.g.rows} characters · ${S.g.glyphs.toLocaleString()} glyphs · ${Math.round(performance.now() - t0)} ms` + (S.g.focusNote ? ` · ${S.g.focusNote}` : "");
      if (S.g.glyphs < 0.02 * S.g.cols * S.g.rows) $("#stats").textContent += " · almost empty: try flip tones or another style";
    });
  }

  async function useImage(src, name, style, sample) {
    try {
      S.src = await loadImage(src, 1400);
    } catch (e) { toast(e.message); return; }
    S.name = (name || "ascii").replace(/\.[^.]+$/, "").replace(/[^\w-]+/g, "-").slice(0, 40) || "ascii";
    if (style) S.style = style;
    S.edits = Object.assign({}, (sample && sample.edits) || {}); S.behind = null; S.behindKey = ""; S.behindLum = null;
    if (sample && sample.behind) { S.behindKey = sample.behind; S.behind = await loadImage(BEHIND[sample.behind], 1600); S.behindLum = imageLum(S.behind); S.edits.bg = "photo"; }
    $("#drop").hidden = true; $("#samples").hidden = true;
    $("#canvasWrap").hidden = false; $("#stageBar").hidden = false;
    ["g2", "g3", "g4"].forEach((id) => ($("#" + id).disabled = false));
    syncControls(); schedule(); setProgress(2);
    $("#studio").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // upload: click, drop, paste
  $("#file").addEventListener("change", (e) => { const f = e.target.files[0]; if (f) useImage(URL.createObjectURL(f), f.name); e.target.value = ""; });
  const stage = $("#stage");
  ["dragenter", "dragover"].forEach((ev) => stage.addEventListener(ev, (e) => { e.preventDefault(); stage.classList.add("dragging"); }));
  ["dragleave", "drop"].forEach((ev) => stage.addEventListener(ev, (e) => { e.preventDefault(); stage.classList.remove("dragging"); }));
  stage.addEventListener("drop", (e) => { const f = [...e.dataTransfer.files].find((x) => x.type.startsWith("image/")); if (f) useImage(URL.createObjectURL(f), f.name); else toast("that doesn't look like an image"); });
  window.addEventListener("paste", (e) => {
    const it = [...(e.clipboardData || {}).items || []].find((x) => x.type.startsWith("image/"));
    if (it) { useImage(URL.createObjectURL(it.getAsFile()), "pasted"); }
  });
  $$("[data-sample]").forEach((b) => b.addEventListener("click", () => { const s = SAMPLES[b.dataset.sample]; useImage(s.src, s.name, s.style, s); }));
  $("#newPhoto").addEventListener("click", () => $("#file").click());

  // exports
  function download(blob, filename) {
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = filename;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 3000);
  }
  function renderAt(size, flatten) {
    const cv = document.createElement("canvas");
    A.render(S.g, cv, size, { bgImage: S.behind });
    if (!flatten) return cv;
    const f = document.createElement("canvas"); f.width = cv.width; f.height = cv.height;
    const fx = f.getContext("2d"); fx.fillStyle = "#ffffff"; fx.fillRect(0, 0, f.width, f.height); fx.drawImage(cv, 0, 0);
    return f;
  }
  const fileBase = () => `${S.name}_ascii_${S.style}`;
  $$("[data-export]").forEach((b) => b.addEventListener("click", async () => {
    if (!S.g) return;
    const kind = b.dataset.export, size = +$("#size").value;
    try {
      if (kind === "png") renderAt(size).toBlob((bl) => download(bl, fileBase() + ".png"), "image/png");
      else if (kind === "jpg") renderAt(size, A.resolve(opts()).bg === "none").toBlob((bl) => download(bl, fileBase() + ".jpg"), "image/jpeg", 0.92);
      else if (kind === "svg") download(new Blob([A.toSVG(S.g, size, { bgImage: S.behind })], { type: "image/svg+xml" }), fileBase() + ".svg");
      else if (kind === "txt") download(new Blob([A.toText(S.g) + "\n"], { type: "text/plain" }), fileBase() + ".txt");
      else if (kind === "copy-text") { await navigator.clipboard.writeText(A.toText(S.g)); toast("copied ✦ paste it inside a code block to keep the spacing"); setProgress(5); return; }
      else if (kind === "copy-image") {
        const blob = new Promise((ok) => renderAt(Math.min(size, 2400)).toBlob(ok, "image/png"));
        await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
        toast("image copied ✦ paste it anywhere"); setProgress(5); return;
      }
      toast("saved ✦ " + fileBase() + "." + kind); setProgress(5);
    } catch (e) {
      console.warn(e); toast("your browser blocked that. Try a download button instead");
    }
  }));

  window.addEventListener("resize", () => { fitWordmark(); schedule(); });
  buildWordmark();
  buildHero();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitWordmark);
})();
