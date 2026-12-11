#!/usr/bin/env python3
"""
ascii_it.py - turn a photo or graphic into whimsical ASCII art.

Outputs PNG / JPG / WEBP (rendered), SVG (vector, real <text> glyphs) and TXT.
Only needs Pillow + numpy.

Quick start:
    python ascii_it.py photo.jpg --style ghost --out out.png --out out.svg
    python ascii_it.py logo.png --style ink --cols 140 --out logo_ascii.svg
    python ascii_it.py cat.jpg --style outline --bg none --out cat.png

Run with --help for every knob. Run with --list-styles to see the presets.
"""
import argparse
import base64
import io
import json
import re
import math
import os
import random
import sys

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
except ImportError:  # pragma: no cover
    sys.exit("ascii_it needs Pillow and numpy:  pip install pillow numpy")

# --------------------------------------------------------------------------
# Character sets. Ordered from "empty" to "full".
# --------------------------------------------------------------------------
CHARSETS = {
    "classic": " .:-=+*#%@",
    "soft": " .:-=+",              # airy, the dreamy pinterest look
    "ghost": " ..::-+=*",
    "refined": " .:-=+e8@",
    "hash": " .-+#",               # chunky hashes (the rearing-horse look)        # small, bold, tightly packed (structured subjects)          # dotted + dashes, breaks up into a sparkly texture
    "dots": " .·:•",
    "stitch": " .:+xX",            # cross-stitch / embroidery feel
    "blocks": " ░▒▓█",
    "binary": " 01",
    "digits": " 1742356980",       # numbers, roughly light to heavy ink
    "pixel": " ·▪■",               # dot-matrix squares
    "bloom": " .:-=+*#%@",
    "sketch": " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@",
    "stars": " .·+*✦",
    "dense": " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
}

# --------------------------------------------------------------------------
# Style presets. Every key is just a default for a CLI flag.
# --------------------------------------------------------------------------
STYLES = {
    # Glowing cream glyphs floating over a softened copy of the photo,
    # shifted slightly like an echo (horse / deer / cheetah references).
    "ghost": dict(
        mode="fill", focus="auto", charset="ghost", color="#fff2d6",
        bg="photo", bg_blur=1.5, bg_fade=0.18, bg_fade_color="#1d1b19",
        bg_grain=0.05, glow=1.0, bold=1, density=0.72, edges=False,
        offset="0.02,-0.015", cols=80, min_level=1,
    ),
    # Small, bold, tightly packed cream glyphs in crisp rows with a traced
    # silhouette, floating over a hazy photo (the butterfly-in-forest reference).
    # Best on a clean subject (illustration, cut-out, subject on plain bg);
    # pair with --bg-image to float it over a different photo.
    "refined": dict(
        mode="fill", focus="fine", charset=" .:=e8", color="#fff3d6",
        bg="photo", bg_blur=5, bg_fade=0.2, bg_fade_color="#c4c7a4",
        bg_grain=0.05, glow=0.7, bold=2, density=1.0, edges=False,
        offset="0,0", cols=120, line_height=1.25, min_level=0,
        trace_subject=True, grow_dark=3, black_point=110, contrast=1.25,
    ),
    # Chunky hash glyphs tracing outlines + tone-band muscle lines, glowing,
    # enlarged and offset like an echo over a hazy photo (rearing-horse reference).
    "echo": dict(
        mode="contour", focus="fine", charset="hash", color="#fff1d0",
        bg="photo", bg_blur=9, bg_fade=0.15, bg_fade_color="#b8a58c",
        bg_grain=0.07, glow=0.9, bold=1, density=1.0, edges=False,
        offset="-0.04,0.0", scale=1.04, cols=100, line_height=1.3, min_level=0,
        bands=6, contour_gain=4.0, coverage=0.65,
    ),
    # Soft cream glyphs over the whole photo; the dark background drops out by
    # itself and patterns (spots, veins) show through as gaps. Made for bright
    # subjects on plain dark backgrounds (the orchid test). Preferred over "ember".
    "petal": dict(
        mode="fill", focus="auto", charset="ghost", color="#fff1ec",
        bg="photo", bg_blur=1.5, bg_fade=0.10, bg_fade_color="#1d1b19",
        bg_grain=0.05, glow=1.0, bold=1, density=0.9, edges=False,
        offset="0,0", cols=115, min_level=0, black_point=60,
    ),
    # Glyphs only, in the subject's own colours, on a deep version of the
    # photo's background colour. Moody, wallpaper-like alternative to "petal".
    "ember": dict(
        mode="fill", focus="auto", charset=" .:-=+*#", color="source",
        bg="dark", glow=0.8, bold=1, density=1.0, edges=False,
        offset="0,0", cols=115, min_level=0, black_point=60,
        saturation=1.4, brighten=1.5,
    ),
    # Dark grey glyphs on paper; subject only (the "ascii whirls" look).
    "ink": dict(
        mode="fill", focus="auto", charset="classic", color="#3a3a3a",
        bg="#fbfaf7", glow=0.0, density=1.0, edges=False, cols=120,
    ),
    # Edges only, delicate line drawing made of - | / \ characters.
    "outline": dict(
        mode="outline", focus="all", charset="soft", color="#2b2b2b",
        bg="#ffffff", glow=0.0, density=1.0, edges=True, cols=110,
        edge_threshold=0.5, pre_blur=1.0,
    ),
    # Colourful glyphs picking up the photo's own colours on black.
    "neon": dict(
        mode="fill", focus="all", charset="classic", color="source",
        bg="#07070a", glow=1.0, density=1.0, edges=False, cols=110,
        saturation=1.5, brighten=1.6,
    ),
    # The whole image as text, terminal style.
    "classic": dict(
        mode="fill", focus="all", charset="classic", color="#e8e8e8",
        bg="#0b0b0b", glow=0.0, density=1.0, edges=False, cols=100,
    ),
    # Coral glyphs on deep wine, outlines and stems traced heavier (red lily reference).
    "bloom": dict(
        mode="fill", focus="auto", charset="bloom", color="#ef6b60",
        bg="#2a0407", glow=0.25, bold=0, density=1.0, edges=False,
        cols=110, line_height=1.1, edge=0.55, min_level=1,
    ),
    # A pencil-like drawing in a long punctuation ramp, grey on white (rose sketch reference).
    "sketch": dict(
        mode="fill", focus="auto", charset="sketch", color="#3d3d3d",
        bg="#ffffff", glow=0.0, density=1.0, edges=False,
        cols=130, line_height=1.0, edge=0.45, min_level=1,
    ),
    # The subject made of numbers, black on white (number-flower reference).
    "digits": dict(
        mode="fill", focus="auto", charset="digits", color="#1a1a1a",
        bg="#ffffff", glow=0.0, density=1.0, edges=False,
        cols=80, line_height=1.0, edge=0.4, min_level=1,
    ),
    # Dot-matrix print: square cells of dots and squares (dot-flower reference).
    "pixel": dict(
        mode="fill", focus="auto", charset="pixel", color="#111111",
        bg="#ffffff", glow=0.0, density=1.0, edges=False,
        cols=90, line_height=0.62, edge=0.3, min_level=1,
    ),
    # Cross-stitch x's in the photo's colours, over a faded photo.
    "stitch": dict(
        mode="fill", focus="auto", charset="stitch", color="source",
        bg="photo", bg_blur=2.0, bg_fade=0.45, bg_fade_color="#ffffff",
        bg_grain=0.04, glow=0.25, bold=1,
        density=0.9, edges=False, cols=80, brighten=1.35, min_level=1,
    ),
}

DEFAULTS = dict(
    mode="fill", focus="all", charset="classic", color="#222222", bg="#ffffff",
    bg_blur=0.0, bg_fade=0.0, bg_grain=0.0, glow=0.0, density=1.0,
    edges=False, offset="0,0", cols=100, rows=None, min_level=0,
    saturation=1.0, brighten=1.0, bg_fade_color="#ffffff", bold=0,
    edge_threshold=0.35, pre_blur=0.0, line_height=1.15, trace_subject=False,
    grow_dark=0.0, black_point=0.0, contrast=1.0,
    scale=1.0, bands=0, contour_gain=1.5, coverage=0.5, edge=0.0,
)

FONT_CANDIDATES = [
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/Library/Fonts/Courier New.ttf",
    "/System/Library/Fonts/Courier.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/cour.ttf",
]
SVG_FONT_STACK = "Menlo, Consolas, 'DejaVu Sans Mono', 'Courier New', monospace"


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
# Friendly colour names on top of every CSS name (crimson, navy, hotpink...),
# hex (#c41e3a), rgb(196,30,58) and hsl(350,75%,44%).
PALETTE = {
    "cream": "#fff2d6", "ivory": "#fffbef", "white": "#ffffff", "black": "#111111",
    "charcoal": "#2b2b2b", "ink": "#1c1c28", "crimson": "#c41e3a", "wine": "#6e1423",
    "cherry": "#d2042d", "blush": "#f4c2c2", "rose": "#e8a0a8", "peach": "#ffcba4",
    "butter": "#fff1a8", "gold": "#e6c068", "sage": "#9caf88", "moss": "#5b6b3a",
    "mint": "#bfe8d0", "sky": "#bcd9f5", "denim": "#3b5b8c", "lilac": "#cdb4e6",
    "lavender": "#e3d4f7", "neon green": "#39ff14", "matrix": "#33ff66",
}


def parse_color(c):
    c = c.strip()
    if c.lower() in PALETTE:
        c = PALETTE[c.lower()]
    if c.startswith("#"):
        c = c[1:]
        if len(c) == 3:
            c = "".join(ch * 2 for ch in c)
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    from PIL import ImageColor
    try:
        return ImageColor.getrgb(c)[:3]
    except ValueError:
        sys.exit("Unknown colour %r. Use a name (crimson, cream, sage... see --list-colors, or any CSS "
                 "name), a #hex like #c41e3a, rgb(196,30,58) or hsl(350,75%%,44%%)." % c)


def hexcol(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in rgb)


def load_font(size, path=None):
    for p in ([path] if path else []) + FONT_CANDIDATES:
        if p and os.path.exists(p):
            try:
                return ImageFont.truetype(p, size), p
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size), None
    except TypeError:
        return ImageFont.load_default(), None


def load_image(path):
    try:
        img = Image.open(path)
    except Exception as e:
        ext = os.path.splitext(path)[1].lower()
        hint = ""
        if ext in (".heic", ".heif"):
            hint = ("\nHEIC isn't readable by Pillow. Convert first, e.g. on macOS:\n"
                    "  sips -s format jpeg in.heic --out in.jpg")
        sys.exit("Could not open %s: %s%s" % (path, e, hint))
    img = ImageOps.exif_transpose(img)
    alpha = None
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        alpha = np.asarray(img.split()[-1], dtype=np.float32) / 255.0
        # composite transparent graphics on white so luminance is meaningful
        white = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(white, img)
    return img.convert("RGB"), alpha


def otsu(values):
    v = values.ravel()
    hist, edges = np.histogram(v, bins=128, range=(0.0, 1.0))
    hist = hist.astype(np.float64)
    total = hist.sum()
    if total == 0:
        return 0.5
    mids = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist)
    w1 = total - w0
    m0 = np.cumsum(hist * mids) / np.maximum(w0, 1e-9)
    mT = (hist * mids).sum()
    m1 = (mT - np.cumsum(hist * mids)) / np.maximum(w1, 1e-9)
    between = w0 * w1 * (m0 - m1) ** 2
    return float(mids[int(np.argmax(between))])


def norm01(a):
    lo, hi = np.percentile(a, 1), np.percentile(a, 99)
    if hi - lo < 1e-6:
        return np.zeros_like(a)
    return np.clip((a - lo) / (hi - lo), 0, 1)


def sobel(g):
    p = np.pad(g, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
    return gx, gy


def block_mean(a, rows, cols):
    """Average a 2-D array down to rows x cols (area average)."""
    h, w = a.shape
    ys = np.linspace(0, h, rows + 1).astype(int)
    xs = np.linspace(0, w, cols + 1).astype(int)
    c = np.cumsum(np.cumsum(np.pad(a, ((1, 0), (1, 0))), 0), 1)
    y0, y1 = ys[:-1], np.maximum(ys[1:], ys[:-1] + 1)
    x0, x1 = xs[:-1], np.maximum(xs[1:], xs[:-1] + 1)
    s = (c[y1][:, x1] - c[y0][:, x1] - c[y1][:, x0] + c[y0][:, x0])
    area = (y1 - y0)[:, None] * (x1 - x0)[None, :]
    return s / area


def preprocess(img, args):
    """Tooooools-style preprocessing: blur, gamma, black/white point, grain."""
    k = lambda v: max(3, int(round(v * img.size[0] / 1000.0)) | 1)  # odd kernel, per 1000px
    if args.grow_dark > 0:
        img = img.filter(ImageFilter.MinFilter(k(args.grow_dark)))   # thicken dark lines / veins
    if args.grow_light > 0:
        img = img.filter(ImageFilter.MaxFilter(k(args.grow_light)))  # thicken bright lines
    if args.pre_blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(args.pre_blur))
    a = np.asarray(img, dtype=np.float32) / 255.0
    if args.autolevel:
        lo, hi = np.percentile(a, 1), np.percentile(a, 99)
        if hi - lo > 0.05:
            a = np.clip((a - lo) / (hi - lo), 0, 1)
    bp, wp = args.black_point / 255.0, args.white_point / 255.0
    if wp - bp > 1e-3:
        a = np.clip((a - bp) / (wp - bp), 0, 1)
    if args.gamma != 1.0:
        a = a ** (1.0 / args.gamma)
    if args.contrast != 1.0:
        a = np.clip((a - 0.5) * args.contrast + 0.5, 0, 1)
    if args.pre_grain > 0:
        rng = np.random.default_rng(args.seed)
        a = np.clip(a + rng.normal(0, args.pre_grain, a.shape[:2])[..., None], 0, 1)
    return a


def subject_mask(rgb, alpha, focus, mask_path, size, ignore_edges=(), key_color=None, key_tol=0.25):
    """Return a float mask (h, w) in 0..1 marking the subject."""
    h, w = rgb.shape[:2]
    if focus == "all":
        return np.ones((h, w), np.float32)
    if focus == "mask":
        m = Image.open(mask_path).convert("L").resize((w, h), Image.BILINEAR)
        return np.asarray(m, np.float32) / 255.0
    if alpha is not None and alpha.min() < 0.9:
        return alpha  # transparent PNG: the alpha is the subject
    if focus == "fine":
        return _fine_mask(rgb, ignore_edges)
    if focus == "rembg":
        try:
            from rembg import remove  # optional, heavy
            im = Image.fromarray((rgb * 255).astype(np.uint8))
            cut = remove(im)
            return np.asarray(cut.split()[-1], np.float32) / 255.0
        except Exception as e:
            print("rembg unavailable (%s); falling back to auto focus" % e, file=sys.stderr)
    if not ignore_edges and key_color is None:
        return _smart_mask(rgb, 0.5)
    # --- legacy auto (with --ignore-edges / --key-color): border difference plus edges ---
    small_w = 192
    small_h = max(16, int(round(small_w * h / w)))
    sm = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize(
        (small_w, small_h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255.0
    if key_color is not None:
        # colour key: everything close to the named background colour is background
        kc = np.array(parse_color(key_color), np.float32) / 255.0
        d = np.sqrt(((sm - kc) ** 2).sum(-1)) / np.sqrt(3)
        # also compare chroma so light/dark shades of the key colour still count
        chroma = sm - sm.mean(-1, keepdims=True)
        kchroma = kc - kc.mean()
        dc = np.sqrt(((chroma - kchroma) ** 2).sum(-1))
        m = _clean_mask((np.minimum(d, dc * 1.2) > key_tol * 0.6))
        mi = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(1.5))
        return np.asarray(mi.resize((w, h), Image.BILINEAR), np.float32) / 255.0
    b = 4
    sides = {"top": sm[:b], "bottom": sm[-b:], "left": sm[:, :b], "right": sm[:, -b:]}
    use = [v.reshape(-1, 3) for k, v in sides.items() if k not in ignore_edges] or \
          [v.reshape(-1, 3) for v in sides.values()]
    border = np.concatenate(use)
    # a handful of representative border colours (backgrounds are rarely one colour)
    rng = np.random.default_rng(0)
    samples = border[rng.choice(len(border), size=min(96, len(border)), replace=False)]
    flat = sm.reshape(-1, 3)
    dist = np.sqrt(((flat[:, None, :] - samples[None, :, :]) ** 2).sum(-1))
    dist = np.sort(dist, axis=1)[:, :3].mean(1).reshape(small_h, small_w)
    gx, gy = sobel(sm.mean(-1))
    edge = Image.fromarray((norm01(np.hypot(gx, gy)) * 255).astype(np.uint8)).filter(
        ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2))
    edge = np.asarray(edge, np.float32) / 255.0
    yy, xx = np.mgrid[0:small_h, 0:small_w]
    cy, cx = (small_h - 1) / 2, (small_w - 1) / 2
    centre = 1 - 0.35 * np.clip(np.hypot((yy - cy) / cy, (xx - cx) / cx) / 1.42, 0, 1)
    sal = (0.8 * norm01(dist) + 0.2 * edge) * centre
    t = otsu(sal) * 0.8
    m = sal > t
    m = _clean_mask(m)
    mi = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(1.5))
    mi = mi.resize((w, h), Image.BILINEAR)
    return np.asarray(mi, np.float32) / 255.0


def _smart_mask(rgb, sensitivity=0.5):
    """Find the subject the way a person would on a product-style photo: the background is
    whatever joins the frame edge and looks like the edge colour. The subject's outline acts as
    a wall (so a white petal on a white background isn't swallowed), except on busy backgrounds
    like foliage, where walls would stop the fill everywhere. Runs on a fixed 160-wide grid, so
    the result doesn't depend on --cols."""
    h, w = rgb.shape[:2]
    dw = 160
    dh = max(24, int(round(dw * h / w)))
    sm = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((dw, dh), Image.BOX),
                    np.float32)
    R, G, B = sm[..., 0], sm[..., 1], sm[..., 2]
    ring = np.zeros((dh, dw), bool)
    ring[0, :] = ring[-1, :] = ring[:, 0] = ring[:, -1] = True
    # backgrounds are rarely one colour (green on one side, teal on the other), so compare each
    # pixel with its nearest few frame-edge colours rather than a single median
    border = sm[ring]
    rng = np.random.default_rng(0)
    samples = border[rng.choice(len(border), size=min(64, len(border)), replace=False)]
    flat = sm.reshape(-1, 1, 3) - samples[None, :, :]
    dr, dg, db = flat[..., 0], flat[..., 1], flat[..., 2]
    d = np.sqrt(0.3 * dr * dr + 0.59 * dg * dg + 0.11 * db * db + 0.25 * ((dr - dg) ** 2 + (dg - db) ** 2))
    dist = np.sort(d, axis=1)[:, :4].mean(1).reshape(dh, dw)
    dist = dist / max(float(dist.max()), 1e-3)
    t = float(np.clip(otsu(dist) * (1.15 - 0.6 * sensitivity), 0.04, 0.6))
    lr = (0.299 * R + 0.587 * G + 0.114 * B) / 255.0
    gx, gy = sobel(lr)
    ed = np.hypot(gx, gy)
    ed[ring] = 0
    e95 = max(float(np.percentile(ed[1:-1, 1:-1], 95)), 1e-3)
    ed = ed / e95
    wall = max(0.05, 0.22 * (1.2 - sensitivity))
    inner = np.zeros((dh, dw), bool)
    inner[1, 1:-1] = inner[-2, 1:-1] = inner[1:-1, 1] = inner[1:-1, -2] = True
    if (ed[inner] >= wall).mean() > 0.12:
        wall = np.inf  # busy background
    passable = (dist <= t) & (ed < wall)
    # flood fill the background in from the frame edge
    bg = np.zeros((dh, dw), bool)
    stack = [(y, x) for y, x in zip(*np.nonzero(ring & passable))]
    for y, x in stack:
        bg[y, x] = True
    while stack:
        y, x = stack.pop()
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= yy < dh and 0 <= xx < dw and not bg[yy, xx] and passable[yy, xx]:
                bg[yy, xx] = True
                stack.append((yy, xx))
    m = ~bg
    # keep the main subject plus sizeable pieces that aren't edge clutter
    labels, sizes = _components(m)
    if len(sizes) > 1:
        ys, xs = np.mgrid[0:dh, 0:dw]
        best, best_score, info = 0, -1.0, {}
        for lab in range(1, len(sizes)):
            sel = labels == lab
            cy, cx = ys[sel].mean() / dh - 0.5, xs[sel].mean() / dw - 0.5
            edge_n = int((sel & ring).sum())
            score = sizes[lab] * (1.2 - np.hypot(cx, cy))
            info[lab] = edge_n
            if score > best_score:
                best, best_score = lab, score
        keep = np.zeros(len(sizes), bool)
        for lab in range(1, len(sizes)):
            keep[lab] = lab == best or (sizes[lab] >= max(6, 0.04 * sizes[best]) and info[lab] < 0.25 * sizes[lab])
        m = keep[labels]
    # grow one cell so soft edges aren't clipped
    pad = np.pad(m, 1)
    near = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    m = m | (near & (dist > t * 0.6))
    mi = Image.fromarray(m.astype(np.uint8) * 255).resize((w, h), Image.BILINEAR)
    return np.asarray(mi, np.float32) / 255.0


def _fine_mask(rgb, ignore_edges=()):
    """Full-resolution border-difference mask that keeps thin details (antennae, stems,
    linework). Best when the subject sits on a fairly plain background."""
    h, w = rgb.shape[:2]
    scale = min(1.0, 900.0 / max(h, w))
    sw, sh = max(8, int(w * scale)), max(8, int(h * scale))
    sm = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((sw, sh), Image.BILINEAR),
                    np.float32) / 255.0
    b = max(2, int(0.01 * min(sw, sh)))
    sides = {"top": sm[:b], "bottom": sm[-b:], "left": sm[:, :b], "right": sm[:, -b:]}
    use = [v.reshape(-1, 3) for k, v in sides.items() if k not in ignore_edges] or \
          [v.reshape(-1, 3) for v in sides.values()]
    border = np.concatenate(use)
    rng = np.random.default_rng(0)
    samples = border[rng.choice(len(border), size=min(48, len(border)), replace=False)]
    d = np.full((sh, sw), np.inf, np.float32)
    for smp in samples:  # loop keeps memory small at full res
        d = np.minimum(d, np.sqrt(((sm - smp) ** 2).sum(-1)))
    t = max(otsu(norm01(d)) * 0.7, 0.08)
    m = norm01(d) > t
    mi = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(3))
    mi = mi.filter(ImageFilter.MaxFilter(max(3, int(sw / 250) | 1)))
    return np.asarray(mi.resize((w, h), Image.BILINEAR), np.float32) / 255.0


def _components(m):
    """4-connected components of a boolean array -> (labels, sizes)."""
    h, w = m.shape
    labels = np.zeros((h, w), np.int32)
    sizes = [0]
    cur = 0
    for y0 in range(h):
        for x0 in range(w):
            if m[y0, x0] and not labels[y0, x0]:
                cur += 1
                stack = [(y0, x0)]
                labels[y0, x0] = cur
                n = 0
                while stack:
                    y, x = stack.pop()
                    n += 1
                    for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                        if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not labels[yy, xx]:
                            labels[yy, xx] = cur
                            stack.append((yy, xx))
                sizes.append(n)
    return labels, np.array(sizes)


def _clean_mask(m):
    """close gaps, drop specks, fill holes."""
    im = Image.fromarray(m.astype(np.uint8) * 255)
    im = im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))  # close
    m = np.asarray(im) > 127
    labels, sizes = _components(m)
    if len(sizes) > 1:
        biggest = sizes[1:].max()
        keep = np.zeros(len(sizes), bool)
        keep[1:] = sizes[1:] >= max(20, 0.04 * biggest)
        m = keep[labels]
    # holes = background regions not connected to the border
    labels, sizes = _components(~m)
    border_labels = set(np.unique(np.concatenate(
        [labels[0], labels[-1], labels[:, 0], labels[:, -1]])).tolist())
    holes = ~np.isin(labels, list(border_labels)) & (labels > 0)
    return m | holes


def edge_char(angle):
    """angle = edge line direction in degrees (image coords, y down)."""
    a = angle % 180
    if a < 22.5 or a >= 157.5:
        return "-"
    if a < 67.5:
        return "\\"
    if a < 112.5:
        return "|"
    return "/"


# --------------------------------------------------------------------------
# core
# --------------------------------------------------------------------------
def build_grid(img, alpha, args):
    W, H = img.size
    a = preprocess(img, args)
    gray = a @ np.array([0.299, 0.587, 0.114], np.float32)

    # font metrics -> grid
    probe, _ = load_font(100, args.font)
    char_ratio = probe.getlength("M") / 100.0  # advance / font size
    line_h = args.line_height                  # line height / font size
    cols = args.cols
    if args.rows:
        rows = args.rows
    else:
        rows = max(1, int(round(cols * (H / W) * (char_ratio / line_h))))

    lum = block_mean(gray, rows, cols)
    raw = np.asarray(img, dtype=np.float32) / 255.0  # true colours (brand colours stay exact)
    colr = np.stack([block_mean(raw[..., i], rows, cols) for i in range(3)], -1)

    # edges + orientation via structure tensor
    gx, gy = sobel(np.asarray(Image.fromarray((gray * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(0.5, W / cols / 6))), np.float32) / 255.0)
    mag = block_mean(np.hypot(gx, gy), rows, cols)
    jxx = block_mean(gx * gx, rows, cols)
    jyy = block_mean(gy * gy, rows, cols)
    jxy = block_mean(gx * gy, rows, cols)
    grad_angle = 0.5 * np.degrees(np.arctan2(2 * jxy, jxx - jyy))
    edge_angle = grad_angle + 90.0
    coherence = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / np.maximum(jxx + jyy, 1e-9)
    magn = norm01(mag)

    mask = block_mean(subject_mask(raw, alpha, args.focus, args.mask, (W, H), args.ignore_edges,
                                   args.key_color, args.key_tolerance), rows, cols)
    cover = float((mask >= 0.5).mean())
    if args.focus in ("auto", "rembg") and cover < 0.06:
        print("auto focus found almost no subject (%.0f%% of frame); using the whole image. "
              "Try --focus all or a --mask." % (cover * 100), file=sys.stderr)
        mask = np.ones_like(mask)
    if args.invert_focus:
        mask = 1 - mask

    # density: ink darker than what's behind it draws the dark parts, lighter ink the bright parts
    inside0 = mask >= 0.5
    edge_cells = np.concatenate([colr[0], colr[-1], colr[:, 0], colr[:, -1]])
    photo_bg_lum = float(np.median(edge_cells @ np.array([0.299, 0.587, 0.114], np.float32)))
    if args.invert is not None:
        dense_dark = args.invert
    else:
        if args.bg == "dark":
            ref = photo_bg_lum * 0.3
        elif args.bg in ("photo", "none"):
            ref = photo_bg_lum
            if args.bg == "photo" and args.bg_image:
                bgi = Image.open(args.bg_image).convert("L").resize((16, 16))
                ref = float(np.asarray(bgi, np.float32).mean() / 255.0)
            if args.bg == "photo" and args.bg_fade > 0:
                f = parse_color(args.bg_fade_color)
                ref = ref * (1 - args.bg_fade) + (sum(f) / 765.0) * args.bg_fade
        else:
            ref = sum(parse_color(args.bg)) / 765.0
        if args.color == "source":
            # photo colours: the old rule (light marks on photos and dark grounds)
            bg_rgb = None if args.bg in ("photo", "none", "dark") else parse_color(args.bg)
            dense_dark = bg_rgb is not None and sum(bg_rgb) / 3 > 127
        else:
            c = parse_color(args.color)
            ink = (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255.0
            dense_dark = ref >= 0.5 if abs(ink - ref) < 0.04 else ink < ref
    subject_found = bool(inside0.any() and not inside0.all())
    if dense_dark and subject_found and inside0.sum() > 20:
        # a light subject under dark ink: spread its tones across the subject itself
        lo, hi = np.percentile(lum[inside0], 2), np.percentile(lum[inside0], 98)
        if hi - lo > 1e-3:
            lum = np.clip((lum - lo) / (hi - lo), 0, 1)
    level = (1 - lum) if dense_dark else lum

    # local detail (high-pass) for contour mode: muscle lines, sheen, folds
    padl = np.pad(lum, 2, mode="edge")
    local = sum(padl[dy:dy + rows, dx:dx + cols] for dy in range(5) for dx in range(5)) / 25.0
    detail = norm01(np.abs(lum - local))
    # tone-band lines (isophotes): where brightness crosses a step -> muscle / fold contours
    iso = np.zeros_like(lum)
    if args.bands > 1:
        sel = lum[mask >= 0.5] if (mask >= 0.5).sum() > 20 else lum.ravel()
        lo, hi = np.percentile(sel, 3), np.percentile(sel, 97)
        lum_n = np.clip((lum - lo) / max(hi - lo, 1e-6), 0, 1)  # tone range of the subject itself
        q = np.floor(lum_n * args.bands)
        pq = np.pad(q, 1, mode="edge")
        iso = ((pq[1:-1, 1:-1] != pq[:-2, 1:-1]) | (pq[1:-1, 1:-1] != pq[1:-1, :-2])).astype(np.float32)

    charset = CHARSETS.get(args.charset, args.charset)
    if len(charset) < 2:
        charset = " " + charset
    n = len(charset)

    # silhouette border cells (for --trace-subject): inside the mask, touching outside
    inside = mask >= 0.5
    pad = np.pad(inside, 1, constant_values=False)
    border_cells = inside & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    # edge weight (--edge): strong inner lines, plus the rim of a found subject
    edge_w = np.clip(magn * 1.6, 0, 1)
    if subject_found:
        edge_w = np.where(border_cells, 1.0, edge_w)
    trace_ch = charset[max(1, (n * 2) // 3)]

    # contour strength, adaptive: keep the strongest `coverage` share of subject cells
    if args.mode == "contour":
        lvg = np.maximum(np.maximum(magn, detail), iso * 0.75) + 0.08 * detail + 0.04 * magn  # tie-break
        sel = lvg[inside] if inside.sum() > 10 else lvg.ravel()
        t = float(np.quantile(sel, 1 - np.clip(args.coverage, 0.02, 1.0)))
        contour_on = lvg >= t if t > 0 else lvg > 0
        # rank-based weight: gain > 1 skews toward the densest glyph (# heavy), < 1 toward light ones
        on_vals = np.sort(lvg[contour_on & inside]) if (contour_on & inside).any() else np.array([t, t + 1])
        rank = np.searchsorted(on_vals, lvg) / max(len(on_vals), 1)
        contour_lv = np.clip(rank, 0, 1) ** (1.0 / max(args.contour_gain, 0.1))

    rng = random.Random(args.seed)
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            m = mask[r, c]
            ch = " "
            if m >= 0.5:
                if args.mode == "contour":
                    # outlines + highlights: strong edges and bright sheen get glyphs, flat areas stay open
                    if contour_on[r, c]:
                        idx = 1 + int(round(contour_lv[r, c] * (n - 2)))
                        ch = charset[min(idx, n - 1)]
                elif args.mode == "outline":
                    if magn[r, c] > args.edge_threshold:
                        ch = edge_char(edge_angle[r, c]) if coherence[r, c] > 0.35 else charset[-1 if n < 3 else n // 2]
                else:
                    idx = int(round(level[r, c] * (n - 1)))
                    if args.edge > 0:
                        idx = max(idx, int(round(edge_w[r, c] * args.edge * (n - 1))))
                    # light parts of the subject under dark ink still get the lightest glyph
                    idx = max(idx, args.min_level, 1 if (dense_dark and subject_found) else 0)
                    ch = charset[min(idx, n - 1)]
                    if args.edges and magn[r, c] > args.edge_threshold and coherence[r, c] > 0.5:
                        ch = edge_char(edge_angle[r, c])
                if ch != " " and args.density < 1.0 and edge_w[r, c] * args.edge < 0.5:
                    # keep strong-detail cells preferentially
                    keep_p = args.density + (1 - args.density) * magn[r, c] * 0.6
                    if rng.random() > keep_p:
                        ch = " "
            if args.trace_subject and border_cells[r, c]:
                ch = trace_ch  # crisp outline around the subject, never dropped
            row.append(ch)
        grid.append(row)
    return grid, colr, rows, cols, char_ratio


def glyph_color(rgb01, args, fixed):
    if fixed is not None:
        return fixed
    rgb = np.clip(rgb01, 0, 1)
    # saturation + brightness boost so colours read on small glyphs
    g = rgb.mean()
    rgb = g + (rgb - g) * args.saturation
    rgb = np.clip(rgb * args.brighten, 0, 1)
    return tuple(int(v * 255) for v in rgb)


def make_background(img, size, args):
    W, H = size
    if args.bg == "none":
        return Image.new("RGBA", size, (0, 0, 0, 0))
    if args.bg != "photo":
        return Image.new("RGBA", size, parse_color(args.bg) + (255,))
    if getattr(args, "bg_image", None):
        # a different photo behind the glyphs: cover-crop it to the canvas
        src, _ = load_image(args.bg_image)
        bg = ImageOps.fit(src, size, Image.LANCZOS)
    else:
        bg = img.resize(size, Image.LANCZOS)
    if args.bg_blur > 0:
        bg = bg.filter(ImageFilter.GaussianBlur(args.bg_blur * W / 1000.0))
    if args.bg_fade > 0:
        fade_to = Image.new("RGB", size, parse_color(args.bg_fade_color))
        bg = Image.blend(bg, fade_to, args.bg_fade)
    if args.bg_grain > 0:
        rng = np.random.default_rng(args.seed + 1)
        arr = np.asarray(bg, np.float32) / 255.0
        noise = rng.normal(0, args.bg_grain, (H, W))[..., None]
        bg = Image.fromarray((np.clip(arr + noise, 0, 1) * 255).astype(np.uint8))
    return bg.convert("RGBA")


def render_raster(img, grid, colr, rows, cols, char_ratio, args):
    W0, H0 = img.size
    W = args.width or max(W0, 1600)
    H = int(round(W * H0 / W0))
    fs = W / (cols * char_ratio) * args.scale
    font, _ = load_font(max(4, int(round(fs))), args.font)
    cw = font.getlength("M")
    lh = fs * args.line_height
    # centre the grid on the canvas
    gx0 = (W - cols * cw) / 2
    gy0 = (H - rows * lh) / 2
    ox, oy = [float(v) for v in args.offset.split(",")]
    gx0 += ox * W
    gy0 += oy * H

    fixed = None if args.color == "source" else parse_color(args.color)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for r in range(rows):
        y = gy0 + r * lh
        for c in range(cols):
            ch = grid[r][c]
            if ch == " ":
                continue
            col = glyph_color(colr[r, c], args, fixed)
            fill = col + (int(255 * args.opacity),)
            if args.bold:
                sw = max(1, int(round(args.bold * fs / 28)))
                d.text((gx0 + c * cw, y), ch, font=font, fill=fill, stroke_width=sw, stroke_fill=fill)
            else:
                d.text((gx0 + c * cw, y), ch, font=font, fill=fill)

    out = make_background(img, (W, H), args)
    if args.glow > 0:
        rad = max(1.0, fs * 0.5)
        if args.bg != "none":
            # opaque backgrounds: classic blur (a soft, slightly shadowed halo; the approved look)
            ga = np.asarray(layer.filter(ImageFilter.GaussianBlur(rad)), np.float32).copy()
            ga[..., 3] = np.clip(ga[..., 3] * (3.0 * args.glow), 0, 255)
        else:
            # transparent: premultiplied blur, so the halo keeps the glyph colour instead of
            # turning into grey smudges from the empty pixels
            la = np.asarray(layer, np.float32)
            alpha = la[..., 3:4] / 255.0
            blur = lambda arr: np.asarray(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(rad)), np.float32)
            prem = blur(la[..., :3] * alpha)
            ba = blur(la[..., 3])[..., None]
            rgb = prem / np.maximum(ba / 255.0, 1e-3)
            ga = np.concatenate([np.clip(rgb, 0, 255), np.clip(ba * (3.0 * args.glow), 0, 255)], -1)
        out = Image.alpha_composite(out, Image.fromarray(ga.astype(np.uint8)))
    out = Image.alpha_composite(out, layer)
    return out


def write_svg(path, img, grid, colr, rows, cols, char_ratio, args):
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg_markup(img, grid, colr, rows, cols, char_ratio, args))


def write_picker(path, img, grid, colr, rows, cols, char_ratio, args):
    """HTML page: the SVG result + colour wheel, swatches, background toggle, downloads."""
    tpl_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "color_picker.html")
    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()
    svg = svg_markup(img, grid, colr, rows, cols, char_ratio, args)
    start = "#" + "%02x%02x%02x" % parse_color(args.color) if args.color != "source" else "#fff2d6"
    name = os.path.splitext(os.path.basename(args.input))[0] + "_ascii"
    html = (tpl.replace("__SVG__", svg).replace("__START_COLOR__", start)
            .replace("__FILE_NAME__", name).replace("__HAS_PHOTO__", "true" if args.bg == "photo" else "false")
            .replace("__PALETTE_JSON__", json.dumps(PALETTE)))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def svg_markup(img, grid, colr, rows, cols, char_ratio, args):
    W0, H0 = img.size
    W = args.width or max(W0, 1600)
    H = int(round(W * H0 / W0))
    fs = W / (cols * char_ratio) * args.scale
    cw = fs * char_ratio
    lh = fs * args.line_height
    gx0 = (W - cols * cw) / 2
    gy0 = (H - rows * lh) / 2
    ox, oy = [float(v) for v in args.offset.split(",")]
    gx0 += ox * W
    gy0 += oy * H
    fixed = None if args.color == "source" else parse_color(args.color)

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
             'width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H)]
    defs = []
    if args.glow > 0:
        defs.append('<filter id="glow" x="-10%%" y="-10%%" width="120%%" height="120%%">'
                    '<feGaussianBlur stdDeviation="%.2f" result="b"/>'
                    '<feComponentTransfer in="b" result="b2"><feFuncA type="linear" slope="%.2f"/></feComponentTransfer>'
                    '<feMerge><feMergeNode in="b2"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
                    % (fs * 0.5, 3.0 * args.glow))
    if args.bg == "photo" and args.bg_blur > 0:
        defs.append('<filter id="bgblur"><feGaussianBlur stdDeviation="%.2f"/></filter>'
                    % (args.bg_blur * W / 1000.0))
    if defs:
        parts.append("<defs>%s</defs>" % "".join(defs))

    if args.bg == "photo":
        buf = io.BytesIO()
        bgimg = make_background(img, (W, H), argparse.Namespace(**{**vars(args), "bg_blur": 0}))
        bgimg.convert("RGB").save(buf, "JPEG", quality=88)
        b64 = base64.b64encode(buf.getvalue()).decode()
        flt = ' filter="url(#bgblur)"' if args.bg_blur > 0 else ""
        parts.append('<image id="bgphoto" width="%d" height="%d" preserveAspectRatio="none"%s '
                     'xlink:href="data:image/jpeg;base64,%s"/>' % (W, H, flt, b64))
    elif args.bg != "none":
        parts.append('<rect id="bgrect" width="100%%" height="100%%" fill="%s"/>' % hexcol(parse_color(args.bg)))

    flt = ' filter="url(#glow)"' if args.glow > 0 else ""
    weight = ' font-weight="bold"' if args.bold else ""
    parts.append('<g id="glyphs" font-family="%s" font-size="%.2f" opacity="%.3f"%s%s xml:space="preserve" style="white-space:pre">'
                 % (SVG_FONT_STACK, fs, args.opacity, weight, flt))
    esc = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}
    for r in range(rows):
        y = gy0 + r * lh + fs * 0.8  # baseline
        if fixed is not None:
            # non-breaking spaces: same width in a monospace font, but never collapsed by
            # browsers, Figma or HTML embedding, so every glyph keeps its column
            line = "".join("&#160;" if ch == " " else esc.get(ch, ch) for ch in grid[r])
            if line.strip():
                # textLength pins every row to the exact grid width in any font
                parts.append('<text x="%.2f" y="%.2f" fill="%s" textLength="%.2f" lengthAdjust="spacing">%s</text>'
                             % (gx0, y, hexcol(fixed), cols * cw, line))
        else:
            for c in range(cols):
                ch = grid[r][c]
                if ch == " ":
                    continue
                col = glyph_color(colr[r, c], args, None)
                parts.append('<text x="%.2f" y="%.2f" fill="%s">%s</text>'
                             % (gx0 + c * cw, y, hexcol(col), esc.get(ch, ch)))
    parts.append("</g></svg>")
    return "\n".join(parts)


def main(argv=None):
    p = argparse.ArgumentParser(description="ascii it: photo -> whimsical ASCII art",
                                formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("input", nargs="?", help="input image (jpg, png, webp, gif...)")
    p.add_argument("--out", action="append", default=[],
                   help="output path; extension picks the format (.png .jpg .webp .svg .txt). Repeatable.")
    p.add_argument("--style", default="ghost", choices=sorted(STYLES), help="preset look")
    p.add_argument("--list-styles", action="store_true")
    S = argparse.SUPPRESS
    # look
    p.add_argument("--mode", choices=["fill", "outline", "contour"], default=S,
                   help="fill = density by brightness; outline = edges only as - | / \\; contour = outlines + highlights in your charset")
    p.add_argument("--focus", choices=["all", "auto", "fine", "rembg", "mask"], default=S,
                   help="where glyphs go: whole image, auto subject, fine (auto at full detail, keeps thin parts like antennae), rembg cut-out, or --mask file")
    p.add_argument("--mask", help="white = subject; used with --focus mask")
    p.add_argument("--ignore-edges", default="", type=lambda v: tuple(x.strip() for x in v.split(",") if x.strip()),
                   help="auto focus: frame edges the subject touches, e.g. 'left,bottom' (not sampled as background)")
    p.add_argument("--key-color", default=None,
                   help="auto focus: the background colour to remove, e.g. 'green' or '#4a7a3a'")
    p.add_argument("--key-tolerance", type=float, default=0.25, help="0..1, bigger removes more around --key-color")
    p.add_argument("--trace-subject", type=lambda s: s.lower() in ("1", "true", "yes", "on"), default=S,
                   help="true/false: crisp glyph outline around the detected subject (with focus auto/fine/mask/rembg)")
    p.add_argument("--invert-focus", action="store_true", help="put glyphs on the background instead")
    p.add_argument("--edge", type=float, default=S,
                   help="0..1: trace the subject's outline and strong inner lines with heavier glyphs")
    p.add_argument("--charset", default=S, help="preset name (%s) or your own string, light->dense"
                   % ", ".join(CHARSETS))
    p.add_argument("--color", default=S,
                   help="glyph colour: a name (crimson, cream, black, sage... or any CSS name), #hex, rgb(...), hsl(...), or 'source' for photo colours")
    p.add_argument("--colors", default=None,
                   help="several glyph colours in one run, e.g. 'crimson,black,cream'; each gets its own files (name_crimson.png...)")
    p.add_argument("--picker", default=None,
                   help="also write an HTML page with a colour wheel that recolours the result live and downloads it")
    p.add_argument("--list-colors", action="store_true", help="print the named colours")
    p.add_argument("--bg", default=S, help="'photo', 'none' (transparent), 'dark' (deep shade of the photo's background) or a colour")
    p.add_argument("--bg-image", default=None,
                   help="put the glyphs over a different photo (implies --bg photo); cover-cropped to fit")
    p.add_argument("--bg-blur", type=float, default=S, help="photo background blur (per 1000px width)")
    p.add_argument("--bg-fade", type=float, default=S, help="0..1 fade photo background toward --bg-fade-color")
    p.add_argument("--bg-fade-color", default=S)
    p.add_argument("--bg-grain", type=float, default=S, help="film grain on photo background (0..0.2)")
    p.add_argument("--glow", type=float, default=S, help="0..1.5 soft glow around glyphs")
    p.add_argument("--opacity", type=float, default=1.0, help="glyph opacity")
    p.add_argument("--bold", type=int, default=S, help="glyph stroke thickness in px-ish (0 = thin)")
    p.add_argument("--no-autolevel", dest="autolevel", action="store_false",
                   help="don't stretch the image's tones before sampling")
    p.add_argument("--density", type=float, default=S, help="0..1 fraction of glyph cells kept (sparser = dreamier)")
    p.add_argument("--edges", type=lambda s: s.lower() in ("1", "true", "yes", "on"), default=S,
                   help="replace strong edges with - | / \\ (true/false)")
    p.add_argument("--edge-threshold", type=float, default=S, help="0..1, higher = fewer edge glyphs")
    p.add_argument("--min-level", type=int, default=S, help="lowest charset index used inside the subject")
    p.add_argument("--invert", type=lambda s: s.lower() in ("1", "true", "yes", "on"), default=None,
                   help="force dense glyphs on dark pixels (true) or bright pixels (false); auto by default")
    p.add_argument("--offset", default=S, help="shift glyph layer x,y as fraction of size; write negatives with =, e.g. --offset=-0.05,0.04")
    p.add_argument("--contour-gain", type=float, default=S,
                   help="contour mode: higher = heavier glyphs (more #), lower = lighter (. - +)")
    p.add_argument("--bands", type=int, default=S,
                   help="contour mode: add lines where brightness steps between N tone bands (4-8 draws muscle/fold contours)")
    p.add_argument("--coverage", type=float, default=S,
                   help="contour mode: share of subject cells that get a glyph (0.3 airy .. 0.7 full)")
    p.add_argument("--scale", type=float, default=S,
                   help="size of the glyph layer relative to the canvas (e.g. 1.15 = a bigger echo of the subject)")
    p.add_argument("--saturation", type=float, default=S, help="for color=source")
    p.add_argument("--brighten", type=float, default=S, help="for color=source")
    # grid
    p.add_argument("--cols", type=int, default=S, help="characters per row (detail level)")
    p.add_argument("--rows", type=int, default=S, help="rows (auto from aspect if omitted)")
    p.add_argument("--line-height", type=float, default=S, help="line height / font size")
    p.add_argument("--font", help="path to a monospace .ttf/.ttc")
    p.add_argument("--width", type=int, default=None, help="output width in px (default: max(input, 1600))")
    # preprocessing (tooooools-style)
    p.add_argument("--pre-blur", type=float, default=S, help="blur input before sampling")
    p.add_argument("--grow-dark", type=float, default=S,
                   help="thicken dark lines before sampling (px per 1000px width) so fine veins/linework survive")
    p.add_argument("--grow-light", type=float, default=0.0, help="thicken bright lines before sampling")
    p.add_argument("--pre-grain", type=float, default=0.0, help="noise added before sampling (0..0.3)")
    p.add_argument("--gamma", type=float, default=1.0)
    p.add_argument("--contrast", type=float, default=S)
    p.add_argument("--black-point", type=float, default=S, help="0..255")
    p.add_argument("--white-point", type=float, default=255.0, help="0..255")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--quality", type=int, default=92, help="jpg/webp quality")
    args = p.parse_args(argv)

    if args.list_colors:
        for k, v in PALETTE.items():
            print("%-11s %s" % (k, v))
        print("...plus every CSS colour name, #hex, rgb(r,g,b) and hsl(h,s%,l%)")
        return
    if args.list_styles:
        for k, v in STYLES.items():
            print("%-8s %s" % (k, ", ".join("%s=%s" % kv for kv in v.items())))
        return
    if not args.input:
        p.error("input image required")
    if not args.out:
        base = os.path.splitext(args.input)[0]
        args.out = [base + "_ascii.png"]

    # resolve defaults: built-in < style preset < explicit flags
    merged = dict(DEFAULTS)
    merged.update(STYLES[args.style])
    glow_given = hasattr(args, "glow")
    for k, v in merged.items():
        if not hasattr(args, k):
            setattr(args, k, v)
    args.style_bg = merged["bg"]  # the style's own background, before any --bg override
    if args.bg_image:
        args.bg = "photo"
    if args.bg == "none" and not glow_given and args.glow > 0:
        # a glow tuned to sit on a photo turns into blurry halos on a transparent
        # canvas (pink haze on light photos), so it's off unless --glow is given
        args.glow = 0.0
    if args.focus == "mask" and not args.mask:
        p.error("--focus mask needs --mask PATH")

    img, alpha = load_image(args.input)
    if args.bg == "dark":
        a = np.asarray(img.resize((64, 64)), np.float32)
        border = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3),
                                 a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])
        args.bg = hexcol(np.median(border, 0) * 0.3)
    grid, colr, rows, cols, char_ratio = build_grid(img, alpha, args)

    # split on commas outside brackets, so "crimson,hsl(200,80%,50%)" is two colours
    colors = [c.strip() for c in re.split(r",(?![^()]*\))", args.colors) if c.strip()] if args.colors else [None]
    if args.picker:
        write_picker(args.picker, img, grid, colr, rows, cols, char_ratio, args)
        print("wrote %s" % args.picker)
    for col in colors:
        if col:
            parse_color(col) if col != "source" else None  # fail early on a typo
            args.color = col
        suffix = "" if col is None or len(colors) == 1 else "_" + re.sub(r"[^a-z0-9]+", "-", col.lower()).strip("-")
        _write_outputs(args, img, grid, colr, rows, cols, char_ratio, suffix)
    filled = sum(ch != " " for r in grid for ch in r)
    print("grid %dx%d, %d glyphs, style=%s" % (cols, rows, filled, args.style))
    if filled < 0.02 * rows * cols:
        print("warning: almost no glyphs were drawn. Check --focus/--mask, or try --density 1 --min-level 1",
              file=sys.stderr)


def _write_outputs(args, img, grid, colr, rows, cols, char_ratio, suffix=""):
    raster = None
    for out in args.out:
        if suffix:
            base, ext0 = os.path.splitext(out)
            out = base + suffix + ext0
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        ext = os.path.splitext(out)[1].lower()
        if ext == ".txt":
            lines = ["".join(r).rstrip() for r in grid]
            while lines and not lines[0]:
                lines.pop(0)
            while lines and not lines[-1]:
                lines.pop()
            ind = min((len(l) - len(l.lstrip(" ")) for l in lines if l), default=0)
            with open(out, "w", encoding="utf-8") as f:
                f.write("\n".join(l[ind:] for l in lines) + "\n")
        elif ext == ".svg":
            write_svg(out, img, grid, colr, rows, cols, char_ratio, args)
        elif ext in (".png", ".jpg", ".jpeg", ".webp"):
            if raster is None:
                raster = render_raster(img, grid, colr, rows, cols, char_ratio, args)
            if ext == ".png":
                (raster if args.bg == "none" else raster.convert("RGB")).save(out, optimize=True)
            elif ext == ".webp":
                raster.save(out, quality=args.quality)
            else:
                flat_bg = "#ffffff" if args.bg in ("none", "photo") else args.bg
                flat = Image.new("RGBA", raster.size, parse_color(flat_bg) + (255,))
                Image.alpha_composite(flat, raster).convert("RGB").save(out, quality=args.quality)
        else:
            print("skipping %s: unknown extension (use png/jpg/webp/svg/txt)" % out, file=sys.stderr)
            continue
        print("wrote %s" % out)


if __name__ == "__main__":
    main()
