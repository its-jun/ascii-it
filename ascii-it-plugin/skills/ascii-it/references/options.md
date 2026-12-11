# ascii_it.py options

A style sets defaults, and any flag overrides it. Precedence: built-in defaults < `--style` preset < flags you pass. `--list-styles` prints each preset's settings.

## Contents
- Output
- Grid
- Glyphs and modes
- Colour
- Background
- Placement
- Focus (where glyphs go)
- Preprocessing
- Other

## Output
- `--out PATH` (repeatable): the extension picks the format: `.png .jpg .webp .svg .txt`.
- `--width N`: output width in px. Default: the input's width, minimum 1600.
- `--quality N`: JPG/WEBP quality (default 92).
- `--picker PATH.html`: also write the interactive colour-wheel page.

## Grid
- `--cols N`: characters per row. 60 is chunky, 100 balanced, 160 or more fine. It applies to every `--out` in a run, so render `.txt` at a different width in a separate run.
- `--rows N`: worked out from the aspect ratio when omitted.
- `--line-height F`: line height divided by font size. Around 1.25 or more gives visible striped rows; 1.0 packs them solid.
- `--font PATH`: any monospace .ttf/.ttc. Menlo, DejaVu Sans Mono, Consolas or Courier are found automatically.

## Glyphs and modes
- `--charset`: a preset name or any string ordered light to dense, e.g. `" .oO@"` or the user's name. Presets:
  - `classic`: ` .:-=+*#%@`
  - `soft`: ` .:-=+`
  - `ghost`: ` ..::-+=*`
  - `refined`: ` .:-=+e8@`
  - `hash`: ` .-+#`
  - `dots`: ` .·:•`
  - `stitch`: ` .:+xX`
  - `blocks`: ` ░▒▓█`
  - `binary`: ` 01`
  - `digits`: ` 1742356980`
  - `pixel`: ` ·▪■`
  - `bloom`: ` .:-=+*#%@`
  - `sketch`: a long punctuation ramp
  - `stars`: ` .·+*✦`
  - `dense`: a long 70-character ramp
- `--mode fill`: density follows brightness. This is the default.
- `--mode outline`: edges only, drawn as `- | / \`. `--edge-threshold` (higher means fewer edges).
- `--mode contour`: outlines plus inner contour lines, in your charset. Settings:
  - `--coverage`: the share of subject cells that get a glyph, from 0.3 (airy) to 0.7 (full).
  - `--bands N`: lines where brightness steps between N tone bands. 4–9 draws muscles, folds and petals.
  - `--contour-gain`: higher gives more `#`, lower gives more `. - +`.
- `--edges true`: in fill mode, replaces strong edges with `- | / \`.
- `--density 0..1`: the share of glyph cells kept; the dropout is random. Use 1 when the structure must stay crisp.
- `--min-level N`: the lowest charset index allowed inside the subject. 0 lets dark areas go empty.
- `--invert true/false`: forces dense glyphs onto dark pixels (true) or bright ones (false). Automatic by default: ink darker than what's behind it draws the dark parts, lighter ink the bright parts. With `--color source` the style's background decides.
- `--edge 0..1`: in fill mode, traces the subject's outline and strong inner lines (stems, veins) with heavier glyphs. `bloom` uses 0.55.
- `--trace-subject true`: a crisp glyph outline around the detected subject. Doesn't work with `--focus all`.
- `--seed N`: a different random dropout pattern.

## Colour
- `--color`: a named colour, `#hex`, `rgb(r,g,b)`, `hsl(h,s%,l%)` or `source`.
  - Every CSS name works.
  - Friendly names: cream, ivory, white, black, charcoal, ink, crimson, wine, cherry, blush, rose, peach, butter, gold, sage, moss, mint, sky, denim, lilac, lavender, matrix.
  - `source` samples the colour from the original pixels, which keeps brand colours exact.
- `--colors "a,b,c"`: one set of output files per colour, with suffixes like `_crimson` or `_7b5cff`.
- `--list-colors`: prints the friendly names.
- `--saturation`, `--brighten`: boost source colours so they read on small glyphs.
- `--opacity 0..1`, `--bold N` (stroke weight; 0 is thin), `--glow 0..1.5`.

## Background
- `--bg photo`: the original photo, softened.
- `--bg none`: transparent. Save as PNG, SVG or WEBP; JPG gets flattened onto white. The glyph pattern stays the same as the style's normal render. Glow is off unless `--glow` is passed.
- `--bg dark`: a deep shade of the photo's own border colour.
- `--bg <colour>`: a flat colour.
- `--bg-image PATH`: a different photo behind the glyphs, cover-cropped. Implies `--bg photo`.
- `--bg-blur` (per 1000 px of width), `--bg-fade 0..1` with `--bg-fade-color`, `--bg-grain 0..0.2`.

## Placement
- `--offset x,y`: shifts the glyph layer by a fraction of the canvas. Negatives need `=`, as in `--offset=-0.05,0.04`.
- `--scale F`: the glyph layer's size relative to the canvas. 1.05–1.15 gives an "echo" bigger than the photo subject.

## Focus (where glyphs go)
- `--focus all | auto | fine | mask | rembg`. See the main SKILL.md for when to use each.
- With `--focus auto` and dark ink, every cell inside the subject gets at least the lightest glyph, so pale petals keep their shape.
- `--ignore-edges left,bottom`: frame edges that `auto` and `fine` shouldn't treat as background. With `auto` this switches to the older colour-difference detection.
- `--key-color C` with `--key-tolerance 0..1`: removes one background colour.
- `--mask PATH`: white = subject (with `--focus mask`).
- `--invert-focus`: puts glyphs on the background instead of the subject.

## Preprocessing (like the ASCII tool on tooooools.app)
- `--pre-blur`, `--pre-grain`, `--gamma`, `--contrast`, `--black-point 0..255`, `--white-point 0..255`.
- `--grow-dark N` / `--grow-light N`: thicken thin dark or bright lines (px per 1000 px of width), so veins and linework survive the grid.
- Autolevel (a tone stretch) is on; `--no-autolevel` turns it off.

## Other
- The renders are deterministic: the same flags give the same image.
- SVG files use real `<text>` glyphs; gaps are non-breaking spaces so columns stay aligned in browsers and Figma. Group ids: `glyphs`, `bgphoto`, `bgrect`. With a photo background the photo is embedded (about 1–2 MB). `--color source` writes one element per glyph.
- `.txt` output is trimmed of blank lines and margins.
