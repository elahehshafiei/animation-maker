---
name: animation-maker
description: Creates short, seamless-looping animations as animated GIFs (plus optional MP4) that play correctly inside PowerPoint, Google Slides, Keynote and the web - motion graphics, icon and logo reveals, explainer diagrams, growing charts, arrows, process flows, loaders, text reveals, KPI counters. Use whenever the user asks for an animation, animated GIF, moving or animating graphic, spinner, reveal effect, or asks to animate a diagram, icon, chart, logo or slide. Supports one-line briefs with no details, and Persian/Arabic right-to-left text. ساخت انیمیشن، گیف متحرک، اسلاید، اسپینر، نمودار متحرک، لوگو، پاورپوینت.
---

# Animation Maker

Turn a written brief into a **deterministic, regenerable** animation: a Python scene
script plus rendered frames, exported as a GIF that plays correctly on a slide.

Never hand-assemble frames, never scrape a GIF from the web, never ship a GIF whose
generator script was thrown away.

## 0. Environment (once per machine)

```powershell
python --version
python -c "import PIL; print(PIL.__version__)"
python -c "from PIL import features; print(features.check('raqm'))"
```

Healthy output looks like:

```
Python 3.15.3
13.0.0
False
```

* Missing Python → `winget install -e --id Python.Python.3.12` (then reopen the shell),
  or point the user at https://www.python.org/downloads/windows/.
* Missing Pillow → `python -m pip install --upgrade pillow arabic-reshaper python-bidi`
* `raqm` prints `False` and the text is Persian/Arabic → install
  `arabic-reshaper python-bidi` (`motion.py` falls back to them automatically; without
  either one, Persian letters come out disconnected and reversed).
* Harmless noise from pip: `pybidi.exe ... is not on PATH`. Ignore it.

**Fonts are bundled — never download or install a font at runtime.**
`<SKILL_DIR>/assets/fonts/` ships Vazirmatn (Regular, Medium, Bold) under SIL OFL 1.1,
which covers Latin, Persian and Arabic in one family. `motion.py` resolves
explicit path → bundled Vazirmatn → system Segoe UI/Tahoma, so renders look the same on
every machine. `assets/fonts/OFL.txt` must stay next to the fonts whenever the skill is
copied or published.

If a command is blocked by tool permissions, ask the user to allow it once instead of
abandoning the task.

**Smoke test** (proves the whole chain works; do this before a large scene):

```powershell
python "<SKILL_DIR>\scripts\new_scene.py" --name "smoke" --title "test" --labels "a,b,c" --out-dir "animations"
python "<SKILL_DIR>\scripts\validate_gif.py" "animations\smoke\smoke.gif"
```

Expect `[gif] smoke.gif: 960x540 ... 4.00s` and `OK passes PowerPoint checks`.

Paths used below: `SKILL_DIR` is the directory containing this `SKILL.md`.
Scripts live in `SKILL_DIR/scripts`, the scene template in `SKILL_DIR/templates`.

## 1. Zero-brief protocol (the most common case — read twice)

The user may send only: **"یه انیمیشن برای اسلاید معرفی محصول بساز"** / "make an animation
about our growth". That is enough. **Do not answer with a questionnaire.**

1. Infer the subject from the message, the conversation, the slide text, or project files.
2. Fill every gap from the defaults table below. State the resolved spec in **one line**.
3. Pick elements from `references/element-vocabulary.md`; start from
   `templates/scene_cards.py` or a recipe — never from scratch.
4. Build → validate → deliver → offer 3 concrete tweaks ("رنگ را نفتی کنم؟ ۶ ثانیه؟ ۴ کارت؟").
5. Only when no subject exists at all ("بساز") choose a neutral, workspace-relevant scene,
   build it, and say in one line what you assumed.

Never block the user with more than **one** bundled question, and only when the text that
must appear on screen is unknowable (product name, numbers, slide copy).

## 2. Defaults when the user says nothing

| Parameter | Default | Note |
|---|---|---|
| canvas | `960x540` | 16:9; use `720x720` for social, `800x600` for 4:3 decks |
| fps | `12` | 12-15; never above 25 |
| duration | `4.0 s` | 2-6 s, seamless loop |
| colors | `128` | flat design |
| scale | `2` | render 2x, downsample for crisp edges |
| style | `corporate` | `minimal`, `dark-tech`, `playful`, `editorial` |
| bg | `#F8FAFC` | ask/derive from the slide only if it is cheap to know |
| primary / accent | from preset | override with the brand hex if given |
| elements | cards rise-in OR chart growth | pick by the verb in the request |
| text | Persian if the user writes Persian, else English | `rtl=True` for Persian |
| loop | seamless | PowerPoint loops forever |

### The designed default (do not ship a bare skeleton)

Unless the user asks for something plain, build the upgraded look — it costs nothing at
render time and reads as professional:

* an **accent eyebrow** (24-40 px rule) above the headline, plus an **accent baseline**
  under the content block — they frame the composition;
* **staggered overshoot entrance** (`ease_out_back`) with scale 0.94 → 1.0, not a plain fade;
* **soft card borders** and **ringed badges** instead of flat blocks
  (`outline=mix_color(bg, ink, 0.14)`);
* a **faint dot texture** background via `c.texture_dots(...)` (one cached composite, so
  it is nearly free) at 3-5% of the ink color;
* consistent radius, one accent, generous margins.

Art direction that makes it look designed rather than generated:

* one focal motion, everything else staggered behind it (0.05-0.10 offsets);
* at most 3 chromatic colors, one accent;
* `ease_out_*` for entrances, `ease_in_out_*` for loops, never `linear`;
* 72 px safe margins on 960x540; nothing clipped at the edge;
* text >= 28 px; one idea per frame;
* leave 0.3-0.5 s of stillness before the loop point.

Reason about the *message* first: what should the viewer remember at second 2? Animate that.

## 3. Build

Fastest reliable path (scaffolds `CONFIG` correctly and renders):

```powershell
python "<SKILL_DIR>\scripts\new_scene.py" --name "product-intro" ^
  --title "معرفی محصول" --subtitle "سه دلیل برای انتخاب ما" ^
  --labels "سرعت,امنیت,دقت" --style corporate --primary "#2563EB"
```

Output:

```
animations/product-intro/
├── product-intro.py    # edit CONFIG here and re-run to iterate
└── product-intro.gif   # deliverable
```

For anything that is not "cards rise in", copy the closest recipe from
`references/recipes.md` into the generated file's `scene()` body.

Every scene script must start with a `CONFIG` block — this is the contract that makes
"change the color / make it 6 seconds" a one-value edit:

```python
CONFIG = {
    "size": (960, 540), "fps": 12, "duration": 4.0, "scale": 2, "colors": 128,
    "bg": "#F8FAFC", "surface": "#FFFFFF", "ink": "#0F172A",
    "primary": "#2563EB", "accent": "#0EA5E9",
    "radius": 16, "shadow": True, "texture": True, "rtl": True,
    "title": "معرفی محصول", "subtitle": "...", "labels": ["سرعت", "امنیت", "دقت"],
    "out": str(HERE / "product-intro.gif"),
}
```

`scene(c, p, t)`: `c` is `motion.Canvas`, `p` is loop progress in `[0,1)`, `t` is seconds.
Draw with `rounded`, `circle`, `line`, `arrow`, `bar`, `arc`, `progress_ring`, `text`,
`shadow`, `texture_dots`, `paste`, `gradient`. Drive time with `seg()`, `phase()`,
`pulse()`, `keyframes()`.

Three rules that break scenes when ignored:

1. **Fonts come from the canvas**: `f = c.font(44, bold=True)`. A module-level
   `load_font(size=44)` renders at half size when `scale=2`. Weights:
   `c.font(size, weight="regular"|"medium"|"bold")`; default is medium (bold when
   `bold=True`) because Vazirmatn Medium holds up best on projectors.
2. **All coordinates are design pixels** (960x540). `Canvas` handles `scale` itself —
   never multiply by `scale` in scene code.
3. **Everything needs an exit** (`phase(...)`) or an identical start/end state, otherwise
   the loop visibly jumps.

Imports look like this (new_scene.py bakes the absolute path in):

```python
import sys; sys.path.insert(0, r"<SKILL_DIR>\scripts")
from motion import Canvas, load_font, mix_color, seg, phase, pulse, render_frames, save_gif
```

If you write a scene by hand, keep `sys.path.insert` pointing at `SKILL_DIR/scripts`.

### Performance budget

A 50-frame 960x540 / scale-2 scene renders in about 2-3 s on a normal laptop. Keep it
there:

| Do | Don't |
|---|---|
| `c.shadow(...)` — blurs only the shape's own falloff area | build a full-canvas layer and blur it (was 7 s of an 8 s render) |
| `c.texture_dots(...)` — cached, one composite per frame | loop 600 `circle()` calls per frame |
| `c.font(...)` — font objects are cached by path+size | `ImageFont.truetype` inside the scene loop |
| load logos/PNGs once at module level, `c.paste(img, ...)` per frame | `Image.open` per frame |
| one `scale=2` supersample, then LANCZOS down | render at 4x "for quality" |

If a render exceeds ~10 s: cut frames or fps first, then `scale` to 1, then canvas size.
Long renders: pass `progress=print` to `render_frames` for per-10-frame output.

## 4. Validate (mandatory before delivering)

```powershell
python "<SKILL_DIR>\scripts\validate_gif.py" "animations\product-intro\product-intro.gif"
```

Fix every `WARN`. `save_gif()` already prints frames/fps/size/color warnings; the
validator is the gate. Hard limits:

| Check | Limit |
|---|---|
| fps | 5-25 (target 12-15) |
| canvas | even pixels, <= 1600 px on the long edge |
| delay | >= 20 ms per frame |
| frames | <= 120 |
| file | <= 8 MB (aim <= 5 MB) |
| loop | `0` (infinite) |

Two facts that look like bugs but are correct:

* **Stored frames < rendered frames.** GIF delays live on a 10 ms grid, so 12 fps really
  plays at 80 ms (12.5 fps); `render_frames` compensates so the total duration is exact
  (4 s -> 50 frames of 80 ms), and the encoder merges identical frames (a static hold
  becomes one long frame). Playback is unchanged — do not "fix" it.
* **`<= 46 colors` on a 128-color export** is expected for flat design.

The validator also prints `loop seam |first - last|`. Keep it under ~10/255 (0 is a
perfect loop); it WARNs above 25, which means the last frame does not return to the
first state.

Good delivery is **verified**, not assumed: never say "it's done" before the validator
prints `OK`.

## 5. Iterate cheaply

The GIF is a build artifact; the script is the source. Never re-render by hand.

| User says | Change |
|---|---|
| "آبی را نفتی کن" | `CONFIG["primary"]`, re-run |
| "۶ ثانیه" | `CONFIG["duration"]` |
| "۴ کارت" | `CONFIG["labels"]` + count-based layout (already dynamic) |
| "برای اینستاگرام" | `CONFIG["size"] = (720, 720)` |
| "آرام‌تر" | lower fps to 10-12, widen staggers, `ease_in_out_*` |
| "سه نسخه رنگی" | 3 scripts / 3 `out` paths, same scene |

## 6. Deliver

Reply with: the GIF path, one line of what it shows, the resolved spec, and exactly three
tweak offers. Then tell the user:

1. PowerPoint → `Insert > Pictures > This device` → pick the `.gif` → start the slideshow.
2. Set the slide background to `CONFIG["bg"]` so no rectangle shows.
3. Do **not** run `Compress Pictures` on that slide — it flattens the animation.
4. To change anything: edit `CONFIG` in the `.py` file, re-run it.

If the user needs full color or more than ~90 frames, also produce an MP4 with
`motion.to_mp4(gif, mp4)` (needs ffmpeg) and explain `Insert > Video` + loop.

## 7. Boundaries

* No photo-real, 3D, character illustration, or thousands of particles — those need a
  video pipeline; say so and offer the closest 2D equivalent.
* No exact brand logo without an asset file (PNG works; SVG needs `cairosvg`).
* GIF has no audio and no pause control. If that matters, propose MP4.
* Never invent fake charts from real user data — reproduce only the numbers given.

## References

* `references/powerpoint-gif-rules.md` — why each limit exists, insertion pitfalls.
* `references/element-vocabulary.md` — request → element → primitive mapping, and what is
  out of scope.
* `references/style-presets.md` — the five presets and how to override one color.
* `references/recipes.md` — six copy-ready scenes and icon helpers.
