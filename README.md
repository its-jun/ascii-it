# ascii it

**Turn any graphic into whimsical ASCII art.** A Claude skill: share a photo, illustration or logo, say **"ascii it"**, and Claude redraws it in tiny text characters, in the dreamy "ascii aesthetic" look from Pinterest. It's ready to drop into posts, posters, wallpapers, profile pictures and designs.

![An orchid photo, its petal version and its ember version](docs/images/hero_orchid.jpg)
<sub>Original · `petal` · `ember`</sub>

## What it does

- **10 styles**, from dreamy glowing glyphs over the photo to clean ink-on-paper.
- **Transparent backgrounds**, to paste the art onto your own photos and designs.
- **Any glyph colour**: say "crimson" or "sage", give a hex code, get several colours at once, or pick from a colour wheel.
- **Glyphs over a different photo**, for the polished composite look.
- **Matching a reference**: show it a pin you love and it tunes the look to match.
- **Exports** PNG, JPG, WEBP, SVG (real, editable text) or plain text.

## Styles

| | |
|---|---|
| ![Butterfly in refined style over a forest](docs/images/butterfly_refined.jpg) | ![Rearing horse in echo style](docs/images/horse_echo.jpg) |
| **`refined`**: crisp rows of glyphs over a different photo | **`echo`**: glowing `#` contour drawing |

![Contact sheet of styles](docs/images/styles.jpg)

| Style | Looks like |
|---|---|
| `petal` | soft cream glyphs over the whole photo; patterns show through as gaps |
| `ember` | glyphs in the subject's own colours on a deep background |
| `ghost` | glowing cream glyphs over a soft, grainy photo |
| `refined` | small, bold glyphs in tight rows with a traced outline |
| `echo` | chunky `#` contour lines, enlarged and offset like an echo |
| `ink` | dark glyphs on paper, great for logos and print |
| `outline` | a delicate line drawing in `- \| / \` |
| `neon` | photo-coloured glyphs on black |
| `stitch` | coloured x's over a faded photo, like embroidery |
| `classic` | white terminal text on black |

## Any colour, any background

![The orchid in crimson, black, cream, sage and violet](docs/images/colors.jpg)

![Transparent versions pasted onto dark, forest, cream and blue backgrounds](docs/images/transparent.jpg)
<sub>One transparent render, pasted onto different backgrounds.</sub>

Try saying:
- "ascii it in crimson"
- "make it transparent so I can put it on my photo"
- "show me it in black, cream and sage"
- "let me pick the colour": Claude makes a page with a colour wheel that recolours the art live and downloads it

## Website

**Live at https://its-jun.github.io/ascii-it/** · the source is in [`docs/`](docs/): upload a photo, ascii it, edit it, then copy it or save it as PNG, JPG, SVG or text. It runs entirely in the browser, so photos never leave your device. To try it locally:

```bash
python3 -m http.server 5173 --directory docs
```

Then open http://localhost:5173.

## Install

**Claude (organization library):** add **ascii-it** from your organization's plugin library.

**Claude Code:**
```bash
/plugin install ascii-it@claudeai-organization-library
```
Or copy the `ascii-it/` folder into `~/.claude/skills/`.

**Upload to Claude:** download [`ascii-it.skill`](ascii-it.skill) and upload it where you manage your skills.

The skill needs Python 3 with Pillow and numpy (`pip install pillow numpy`). Claude installs them if they're missing.

## Use the script directly

```bash
python3 ascii-it/scripts/ascii_it.py photo.jpg --style petal --out photo_ascii.png --out photo_ascii.svg
python3 ascii-it/scripts/ascii_it.py photo.jpg --style petal --bg none --colors "crimson,black" --out art.png
python3 ascii-it/scripts/ascii_it.py photo.jpg --picker picker.html
```

`--list-styles`, `--list-colors` and `--help` show everything. See [`ascii-it/references/options.md`](ascii-it/references/options.md) for every option.

## What's in this repository

| Path | What it is |
|---|---|
| `ascii-it/` | the skill: instructions, converter script, references, colour-picker template |
| `ascii-it-plugin/` | the same skill wrapped as a Claude plugin |
| `ascii-it.skill` | the packaged skill, ready to upload |
| `ascii-it-workspace/examples/` | full-size sample renders and source images |
| `docs/` | the website (served by GitHub Pages); `docs/images/` holds the README images |

Preprocessing controls are inspired by the ASCII tool on [tooooools.app](https://www.tooooools.app/).
