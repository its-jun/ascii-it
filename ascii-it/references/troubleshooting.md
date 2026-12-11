# Fixing a render, and matching a reference image

## What you see → what to change

| What you see | Fix |
|---|---|
| Subject partly missing where it touches the frame | `--ignore-edges <sides it touches>` or `--key-color <background colour>` |
| Soft edges clipped on a bright subject against a plain dark background | `--focus all --min-level 0 --black-point 50–70` (or use the `petal` style) |
| Glyphs cover the background | `--focus auto` with `--key-color`, then a mask or `rembg`. `--invert-focus` only if the user wants that look. |
| "warning: almost no glyphs" | The focus found nothing: try `--focus all`, check the mask, or `--density 1 --min-level 1` |
| The important dark parts are sparse (tones inverted) | `--invert true`, or switch to `echo` |
| Too busy, the subject is lost | fewer `--cols` (60–80), `--density 0.5–0.7`, `--charset soft` |
| Too sparse or faint | more `--cols` (120–160), `--density 1`, `--min-level 1`, `--bold 1` |
| Flat, little tonal variation | `--contrast 1.3`, `--black-point` / `--white-point`, `--gamma` (above 1 brightens) |
| Glyphs hard to see on the photo | `--glow 1.3`, `--bg-fade 0.3`, another `--color` |
| Fine pattern (spots, veins) not visible | more `--cols`, so a cell is smaller than the pattern; `--density 1` |
| Structure mushes into a solid block | `--density 1`, `--grow-dark 6–12`, raise `--black-point` (110–150) |
| Solid slabs in `refined` on a photo | use `ghost`, or `--charset " .:-="` with a higher `--black-point` |
| Contour/`echo`: only an outline, empty inside | `--bands 6–9`, `--coverage 0.7` |
| Contour/`echo`: too busy or heavy | `--coverage 0.35–0.5`, a lower `--contour-gain` |
| Echo layer runs off the canvas | reduce `--offset` / `--scale` |
| Transparent PNG has blurry halos or haze | you passed `--glow`; use `--glow 0` (the default for `--bg none`) |
| Transparent PNG looks wrong | flatten it onto light and dark backgrounds to judge it; cream glyphs vanish on white, so offer a dark `--color` |
| Wrong mood | `--color` (or `source`), `--charset`, another style |

## Matching a reference image

When the user shows a reference ("make it look like this"):

1. **Analyse the reference.** Zoom into a crop of it. Note:
   - which characters it uses, and how heavy they are
   - the row spacing
   - whether glyphs fill the subject or trace its outline and contours
   - glow and glyph colour
   - how blurred and tinted the background is
   - whether the glyph layer is offset from or bigger than the photo subject
   - whether the background is a different photo from the subject's

   Many polished pins are composites: a clean subject rendered in glyphs over an unrelated, blurred scene. If so, use `--bg-image`. If the user has no source images and an image-generation tool is available, generate a clean subject on a plain background, and the scene separately.
2. **Start from the closest style:**
   - `ghost`: dreamy, sparse
   - `refined`: crisp rows over a clean subject
   - `echo`: `#` contour drawing
   - `petal`: a bright subject on dark
3. **Compare side by side.** Put your render and the reference in one image at the same size. Change one property per round:
   - **Weight:** `--bold`, `--charset` (heavier `e8@#` versus lighter `.:-`)
   - **Row spacing:** `--line-height`
   - **Detail:** `--cols`
   - **Structure:** `--density 1`, `--grow-dark`, `--black-point`, or `--mode contour` with `--bands`
   - **Outline:** `--trace-subject true`
   - **Placement:** `--offset`, `--scale`
   - **Background:** `--bg-blur`, `--bg-fade` with a fade colour sampled from the reference, `--bg-grain`
   - **Glyph colour:** sample it from the reference
4. **Keep it if it's reusable.** When the look is close, tell the user the exact flags. If it's a look they'll want again, suggest saving it as a new preset in `STYLES` in `scripts/ascii_it.py`.

Several rounds are normal here, because matching the reference is the task.
