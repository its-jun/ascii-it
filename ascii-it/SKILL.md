---
name: ascii-it
description: Turn any photo, graphic, logo or illustration into whimsical ASCII art, the dreamy "ascii aesthetic" look from Pinterest where a subject is redrawn in little text characters like dots, dashes, plus signs and hashes, often glowing over a softened copy of the photo. It exports PNG, JPG, WEBP, SVG or plain text, with a transparent background or any glyph colour (named colours, hex, or a colour wheel). Use this whenever the user says "ascii it", "ascii-fy", "make this ascii", "ascii version", "text-art version", "turn this into characters/symbols", or shares an image and wants an ascii, typographic, glyph, terminal, cross-stitch or dot-matrix treatment for a post, poster, wallpaper, pfp, website or design, even if they never say "ascii" but describe a subject made of tiny characters.
---

# ascii it

Redraw an image in text characters, so people can drop the result into posts, posters, wallpapers, profile pictures, websites and designs. The look comes from the "ascii aesthetic" boards on Pinterest. Typical examples:
- a horse retraced in glowing cream hashes, floating like an echo over a hazy western scene
- a butterfly in crisp rows of `e8` over a soft forest
- an orchid whose leopard spots show through gaps in pale glyphs

**Trigger phrase:** "ascii it". When the user says it with an image, or right after sharing one, start straight away. Don't interview them first. Make a good default, show it, then offer tweaks.

**Engine:** `scripts/ascii_it.py`, which needs only Pillow and numpy. Every look is a named style (preset), and any flag overrides it.

## The flow

### 1. Get the image ready

- **Where the image is:** use the path the user gives. An image pasted into chat is saved to disk somewhere, and its path appears with the image (Claude Code puts it in a temp folder; claude.ai uses `/mnt/user-data/uploads/`). If you can see the image but find no path, ask the user to save it and share the path.
- **HEIC:** Pillow can't read it. On macOS, convert it first: `sips -s format jpeg in.heic --out in.jpg`.
- **Dependencies:** check with `python3 -c "import PIL, numpy"`, and if that fails run `pip install pillow numpy`.
- **Generating images:** if the user asks you to draft or generate the subject or a background, and an image-generation tool or skill is available, use it. The best source is a high-contrast subject on a plain solid background, seen straight on.

### 2. Look at it and pick a style

Look at the image yourself first. A style or focus that doesn't fit is the most common reason for a weak result.

| Style | Looks like | Use for |
|---|---|---|
| `ghost` (default) | cream glowing glyphs over a soft, grainy photo, shifted slightly like an echo | photos with a clear subject; the signature dreamy look |
| `petal` | soft cream glyphs over the photo; patterns show through as gaps | a **bright subject on a plain dark background** (flowers on black or deep red, studio shots); preferred for these |
| `ember` | glyphs only, in the subject's own colours, on a deep shade of its background | the moodier alternative to `petal`; offer it after `petal` |
| `refined` | small, bold, tightly packed glyphs in crisp rows with a traced outline | clean, structured subjects (illustrations, insects, botanicals), often over a different photo |
| `echo` | chunky `#` contour drawing (outline plus muscle or fold lines), glowing, enlarged and offset | dramatic shapes and dark subjects (animals in motion, figures) |
| `ink` | dark grey glyphs on paper, subject only | logos, graphics, prints, minimal posters |
| `outline` | delicate line drawing in `- \| / \` | line art, stickers, overlays |
| `neon` | photo-coloured glyphs on black | moody wallpapers, nightlife |
| `stitch` | coloured x's over a faded photo | cute, crafty, embroidery |
| `bloom` | coral glyphs on deep wine, outline and stem traced heavier | flowers and botanicals; a romantic, poster look |
| `sketch` | a pencil-like drawing in a long punctuation ramp, grey on white | flowers, portraits, anything that should feel hand-drawn |
| `digits` | the subject made of numbers, black on white | graphic, editorial, "data" vibe |
| `pixel` | dot-matrix squares, black on white | retro print, receipts, flowers with clear shapes |
| `classic` | the whole image as white terminal text on black | retro and hacker vibe |

**Matching the image to a style:**
- **Dark subject on a photo** (a black horse or cat): `ghost` marks the bright parts, so the subject comes out sparse. Use `echo`, or add `--invert true`.
- **Flower or object on a plain light background** (product-style shot): `bloom`, `sketch`, `digits` or `pixel`. The subject is cut out cleanly even when it's white on white.
- **Busy background** (foliage, a crowd): `ghost` or `bloom`. The background is dropped, but check that nothing of the subject went with it.
- **Logo or brand graphic:** use `ink --bg none --color source`. The glyphs keep the exact brand colours.

**The user's own words win:**
- "dreamy", "aesthetic" or "glowy": `ghost` (or `petal`)
- "minimal", "clean" or "for print": `ink`
- "dramatic" or "bold": `echo`
- "show me options": run `scripts/style_sheet.py INPUT --out sheet.jpg`, which renders every style side by side with labels

### 3. Set the focus (where glyphs go)

Each style has a sensible default. Change it when the subject is cut off or the background fills with glyphs:

- `--focus auto`: traces the background in from the frame's edges and stops at the subject's outline, so a white flower on a white background is still found. Detection doesn't depend on `--cols`. The default for most styles.
  - If the subject runs off an edge: `--ignore-edges left,bottom`.
  - If the background is one colour: `--key-color green`.
- `--focus fine`: the same idea at full detail, so thin parts like antennae and stems survive. Used by `refined` and `echo`.
- `--focus all`: the whole frame. Use it for frame-filling close-ups and landscapes, or when `auto` cuts away part of the subject.
- **Transparent PNG input:** its alpha channel is used automatically, which gives the best result.
- `--focus mask --mask m.png`: your own mask, white = subject. You can draw a quick one with PIL.
- `--focus rembg`: the cleanest cut-out, but it needs a download of about 170 MB the first time, so ask before installing it.

### 4. Render

```bash
python3 <skill-dir>/scripts/ascii_it.py INPUT --style ghost --out NAME_ascii_ghost.png --out NAME_ascii_ghost.svg
```

- **Formats:** if the user named none, give **PNG + SVG**. When the background is a photo, also give a `.jpg` by default, because the film grain makes the PNG large (often 5–9 MB) and the JPG is better for posting. Repeat `--out` for more formats; the extension picks the format (`.png .jpg .webp .svg .txt`).
- **Where to save:** next to the input or in the user's working folder, named `<name>_ascii_<style>.<ext>`.
- **Size and shape:** the output keeps the input's aspect ratio and is at least 1600 px wide. For a big print use `--width 3000`. To get a specific shape (4:5 post, 16:9 wallpaper, square pfp), crop the input first.

### 5. Check it before showing it

Open the PNG and look at it as the user would: does it still read as the subject, and does it have the whimsical texture? Flatten a transparent PNG onto both a light and a dark background before judging it. Fix obvious problems; `references/troubleshooting.md` maps what you see to the flag that fixes it. Don't loop more than two or three times on your own; show the result and let the user steer. The exception is matching a reference image: several rounds are expected there, and the troubleshooting file explains how.

### 6. Deliver and offer the next step

Show the image inline if you can, and list the saved files with their paths. Name the style and key settings in one line, so the user can say "same but denser". Then offer two or three tweaks that fit this image. These usually cover:

- **Transparent background** for pasting onto another photo or design.
- **Another glyph colour**, any colour they like, or a colour wheel to pick from.
- **A different style**, such as `ember` after `petal`.

## Common requests

- **Transparent background** ("so I can paste it into another photo"): add `--bg none` and save PNG or SVG; JPG can't be transparent. The pattern stays exactly as the style draws it, with only the background removed. Glow is switched off automatically, because a glow meant for a photo turns into blurry halos once the photo is gone; add `--glow 0.5` only if the user wants a soft halo. Cream glyphs disappear on pale photos, so for a light destination also offer a dark colour, such as `--color "#3a1a1a"`. If the user already has the destination photo, `--bg-image dest.jpg` composites it in one step.
- **Glyph colour:** `--color crimson`, `black`, `"#c41e3a"`, `"rgb(...)"` or `"hsl(...)"`. Any CSS name works, plus friendly ones such as cream, blush, sage, wine, lilac and butter (`--list-colors` prints them). `source` uses the photo's own colours. For vague requests ("a deep red"), pick a value, say which one, and offer neighbours with `--colors`.
- **Several colours at once:** `--colors "crimson,black,cream"` saves one set of files per colour.
- **Pick from a colour wheel:** `--picker NAME_picker.html` writes an interactive page with the result. It has a colour wheel, swatches, a box for typing any colour, background buttons (as rendered, transparent, or a colour), and PNG and SVG downloads. Open it in a browser, publish it as a page, or send the file. Its "Copy colour for Claude" button gives the user a line to paste back for a full-quality render.
- **Glyphs over a different photo:** `--bg-image scene.jpg`. This is how the most polished pins are made: a clean subject rendered in glyphs over a soft, unrelated scene.
- **Text for a caption, bio or README:** `.txt` output with `--cols` 40–60, or 80 or more if the image contains lettering. Tell the user to paste it inside a code block.
- **"Make it look like this"** (a reference image): follow the reference-matching steps in `references/troubleshooting.md`.

## Files

- `scripts/ascii_it.py`: the converter. `--list-styles` lists the styles, `--list-colors` the colours, `--help` every flag.
- `scripts/style_sheet.py`: renders every style side by side with labels.
- `assets/color_picker.html`: the template for `--picker`.
- `references/options.md`: every option, grouped by what it controls (grid, glyphs, colour, background, placement, preprocessing). Read it when you need a flag that isn't in this file.
- `references/troubleshooting.md`: symptom-to-fix table and how to match a reference image.
