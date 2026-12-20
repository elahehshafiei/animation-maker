# Animation Maker

**A [Kilo](https://kilo.ai) skill that turns a one-line brief into deterministic, seamlessly looping animated GIFs for slides.**

![Thevenin & Norton equivalent circuits — example animation](animations/thevenin-norton/thevenin-norton.gif)

> **اسکیل ساخت انیمیشن** — یک درخواست یک‌خطی را به یک انیمیشن GIF قطعی، قابل بازتولید و بدون پرش تبدیل می‌کند که در پاورپوینت، Google Slides، Keynote و وب درست پخش می‌شود. خروجی همیشه همراه با سورس صحنه (فایل پایتون) است؛ فونت Vazirmatn همراه اسکیل عرضه می‌شود و متن فارسی/عربی راست‌به‌چپ پشتیبانی می‌شود.

## به فارسی

- **ورودی یک‌خطی کافی است:** موضوع، رنگ‌ها، تعداد کارت‌ها و زمان‌بندی از پیش‌فرض‌ها یا از متن درخواست استنتاج می‌شوند.
- **خروجی قابل بازتولید:** هر انیمیشن یک اسکریپت صحنه (بلوک `CONFIG` + تابع `scene`) است؛ تغییر رنگ، مدت یا متن با ویرایش یک مقدار و اجرای دوباره انجام می‌شود.
- **ظاهر پیش‌فرض طراحی‌شده:** خط تأکید بالای تیتر، ورود پله‌ای با overshoot، کارت‌های با حاشیه نرم، بافت نقطه‌ای کم‌رنگ پس‌زمینه و خط تأکید پایانی.
- **پالت‌ها و عناصر آماده:** پنج استایل (`minimal`، `corporate`، `dark-tech`، `playful`، `editorial`) و عناصری مثل کارت، نمودار میله‌ای، شمارنده، فلوچارت، حلقه پیشرفت و نمودار دونات.
- **فارسی/عربی راست‌به‌چپ:** فونت Vazirmatn (Regular/Medium/Bold، مجوز SIL OFL 1.1) همراه اسکیل است؛ اگر Pillow با `libraqm` ساخته نشده باشد، `arabic-reshaper` و `python-bidi` به‌طور خودکار استفاده می‌شوند.
- **دروازه اعتبارسنجی پاورپوینت:** `validate_gif.py` نرخ فریم، ابعاد زوج، حجم، تعداد فریم، لوپ بی‌نهایت و درزِ لوپ را بررسی می‌کند و تا وقتی `OK` چاپ نشود، خروجی تحویل داده نمی‌شود.

```powershell
python -m pip install -r requirements.txt
python ".kilo\skills\animation-maker\scripts\new_scene.py" --name "product-intro" --title "معرفی محصول" --labels "سرعت,امنیت,دقت"
python ".kilo\skills\animation-maker\scripts\validate_gif.py" "animations\product-intro\product-intro.gif"
```

نمونه کامل: [انیمیشن مدار معادل تونن و نورتن](animations/thevenin-norton/README.md)

## Features

- **Brief → scene script → GIF, reproducibly.** Every deliverable is a Python scene (`CONFIG` block + `scene(c, p, t)`) plus the rendered GIF. Re-running the script reproduces the same frames.
- **Zero-brief protocol.** A one-line request such as «یه انیمیشن برای اسلاید معرفی محصول بساز» is enough: the skill fills gaps from defaults, never answers with a questionnaire, and offers three concrete tweaks at the end.
- **Designed default look.** Accent eyebrow rule above the headline, staggered `ease_out_back` entrance with scale 0.94 → 1.0, soft card borders, ringed badges, faint dot texture and an accent baseline — unless you ask for something plain.
- **Element vocabulary.** Cards, bar charts, KPI counters, process flows with travelling pulses, progress rings / donuts, title reveals, logo reveals, gradient and dot-texture backgrounds, and pure-primitive icon helpers — mapped from the verb in your request.
- **Five style presets.** `minimal`, `corporate`, `dark-tech`, `playful`, `editorial`, with single-token overrides (`primary`, `accent`, `bg`, `ink`).
- **Persian / Arabic RTL.** Bundled Vazirmatn covers Latin, Persian and Arabic in one family. Pillow with `libraqm` shapes natively; otherwise `arabic-reshaper` + `python-bidi` are used automatically.
- **PowerPoint-safe validation gate.** `validate_gif.py` enforces PowerPoint-friendly limits (fps 5–25, even canvas ≤ 1600 px, delays ≥ 20 ms, ≤ 120 frames, ≤ 8 MB, infinite loop, seamless loop seam) and must print `OK` before delivery.
- **No network, no runtime downloads.** Everything is drawn with Pillow primitives; fonts, scene template and references ship with the skill.
- **Optional MP4 export** via `motion.to_mp4()` (needs `ffmpeg` on PATH) for full color or longer pieces.

## Repository layout

```
.
├── .kilo/
│   └── skills/
│       └── animation-maker/            # the skill
│           ├── SKILL.md                # workflow and hard rules (entry point)
│           ├── references/
│           │   ├── element-vocabulary.md   # request -> element -> primitive
│           │   ├── powerpoint-gif-rules.md # why each GIF limit exists
│           │   ├── recipes.md              # six copy-ready scenes + icon helpers
│           │   └── style-presets.md        # five palettes + typography rules
│           ├── scripts/
│           │   ├── motion.py           # deterministic Pillow motion-graphics runtime
│           │   ├── new_scene.py        # scene scaffolder from a preset (renders immediately)
│           │   └── validate_gif.py     # PowerPoint-friendly GIF validator
│           ├── templates/
│           │   └── scene_cards.py      # designed-default starter scene
│           └── assets/
│               └── fonts/              # Vazirmatn Regular/Medium/Bold + OFL.txt
├── animations/                         # example outputs
│   └── thevenin-norton/                # animated slide: Thévenin & Norton circuits
├── PROMPT.md                           # paste-ready prompt block for any capable model
├── requirements.txt
└── README.md
```

## Installation

This repository is laid out as a workspace that already has the skill installed under `.kilo/skills/`.

- **Use it in this workspace:** open the repository folder in Kilo (or any agent that reads `.kilo/skills/`).
- **Install into another project:** copy `.kilo/skills/animation-maker/` into your project's `.kilo/skills/` directory.
- **Use with other models or tools:** point the model at `.kilo/skills/animation-maker/SKILL.md` (and the relevant files in `references/`), or paste the block in [`PROMPT.md`](PROMPT.md). Replace `<SKILL_DIR>` with the skill folder path.

## Requirements

- Python 3.10+ (tested on Python 3.15)
- [Pillow](https://python-pillow.org/) ≥ 10
- `arabic-reshaper` + `python-bidi` — needed when `raqm` is unavailable for Persian/Arabic text
- Optional: `ffmpeg` on PATH for `motion.to_mp4()`

```powershell
python --version
python -c "import PIL; print(PIL.__version__)"
python -c "from PIL import features; print(features.check('raqm'))"
python -m pip install -r requirements.txt
```

## Quick start

```powershell
$SKILL_DIR = ".kilo\skills\animation-maker"

# 1. Smoke test: scaffold, render and validate the starter scene
python "$SKILL_DIR\scripts\new_scene.py" --name "smoke" --title "test" --labels "a,b,c" --out-dir "animations"
python "$SKILL_DIR\scripts\validate_gif.py" "animations\smoke\smoke.gif"

# 2. Start a real scene (Persian, RTL, corporate preset)
python "$SKILL_DIR\scripts\new_scene.py" --name "product-intro" `
  --title "معرفی محصول" --subtitle "سه دلیل برای انتخاب ما" `
  --labels "سرعت,امنیت,دقت" --style corporate --primary "#2563EB"

# 3. Iterate: edit the CONFIG block in animations\product-intro\product-intro.py, then re-run it
python "animations\product-intro\product-intro.py"
python "$SKILL_DIR\scripts\validate_gif.py" "animations\product-intro\product-intro.gif"
```

`new_scene.py` writes `animations\<slug>\<slug>.py` + `<slug>.gif`; the generated script has the skill's script path baked in so it re-renders on its own. For anything other than "cards rise in", copy the closest recipe from `references/recipes.md` into the scene body.

## How the skill works

1. **Infer the brief.** Subject, tone and language come from the request, conversation or project files. Gaps are filled from the defaults table; the resolved spec is stated in one line.
2. **Pick an element and start from a recipe or the template** — never from scratch (`references/element-vocabulary.md`, `references/recipes.md`, `templates/scene_cards.py`).
3. **Build** a deterministic scene with a `CONFIG` block and `scene(c, p, t)`; `p` is loop progress in `[0, 1)`, `t` is seconds.
4. **Validate** with `validate_gif.py`; every `WARN` must be fixed.
5. **Deliver** the GIF path, a one-line description, the spec and three concrete tweak offers, plus PowerPoint insertion notes.

### The scene contract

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

Plain Pillow drawing in **design pixels** (`Canvas` applies `scale` itself):

| Area | API |
|---|---|
| Canvas | `c.font(size, bold=False, weight=None, path=None)`, `c.text((x, y), s, f, anchor="mm", rtl=True, wrap=280, spacing=8)` |
| Shapes | `c.rounded`, `c.rect`, `c.circle`, `c.ellipse`, `c.line`, `c.polygon`, `c.arrow`, `c.arc` |
| Data | `c.bar([x0, y0, x1, y1], p)`, `c.progress_ring(cx, cy, r, p, ...)` |
| Composites | `c.shadow(...)`, `c.texture_dots(...)`, `c.gradient(top, bottom)`, `c.paste(img, xy, alpha, anchor)` |
| Time | `seg(p, start, end, ease)`, `phase(p, a_in, b_in, a_out, b_out)`, `pulse(p, cycles)`, `keyframes(p, [(t, v), ...])` |
| Colour | `mix_color(a, b, k)`, `clamp`, `lerp` |
| Easing | `ease_out_cubic`, `ease_in_out_cubic`, `ease_out_back`, `ease_in_out_sine`, `ease_out_elastic`, `ease_out_bounce`, … |
| Export | `render_frames(...)`, `save_gif(...)`, `motion.to_mp4(gif, mp4)` |

Three rules that break scenes when ignored:

1. **Fonts come from the canvas** — `f = c.font(44, bold=True)`; a module-level `load_font(size=44)` renders at half size when `scale=2`.
2. **All coordinates are design pixels** (960×540) — never multiply by `scale` in scene code.
3. **Everything needs an exit** (`phase(...)`) or an identical start/end state, otherwise the loop visibly jumps.

### Defaults

| Parameter | Default | Note |
|---|---|---|
| canvas | `960x540` | 16:9; `720x720` for social, `800x600` for 4:3 decks |
| fps | `12` | 12–15; never above 25 |
| duration | `4.0 s` | 2–6 s, seamless loop |
| colors | `128` | flat design |
| scale | `2` | render 2×, downsample with LANCZOS |
| style | `corporate` | `minimal`, `dark-tech`, `playful`, `editorial` |
| bg | `#F8FAFC` | match the slide background |
| primary / accent | from preset | override with a brand hex |
| elements | cards rise-in or chart growth | picked by the verb in the request |
| text | Persian for Persian requests, else English | `rtl=True` for Persian |
| loop | seamless | PowerPoint loops forever |

### Style presets

| preset | bg | surface | ink | primary | accent | radius | shadow | reads as |
|---|---|---|---|---|---|---|---|---|
| `minimal` | `#FFFFFF` | `#F4F4F5` | `#18181B` | `#18181B` | `#6366F1` | 8 | no | Swiss, quiet, lots of air |
| `corporate` | `#F8FAFC` | `#FFFFFF` | `#0F172A` | `#2563EB` | `#0EA5E9` | 16 | yes | safe default for business decks |
| `dark-tech` | `#0B1220` | `#111C33` | `#E2E8F0` | `#38BDF8` | `#22D3EE` | 18 | no | product / AI / developer talks |
| `playful` | `#FFF7ED` | `#FFFFFF` | `#431407` | `#F97316` | `#8B5CF6` | 26 | yes | education, social, kids |
| `editorial` | `#0F0F0F` | `#1A1A1A` | `#F5F5F5` | `#F5F5F5` | `#FACC15` | 4 | no | bold type, poster-like |

### Iterate cheaply

The GIF is a build artifact; the script is the source.

| Request | Change |
|---|---|
| «آبی را نفتی کن» | `CONFIG["primary"]`, re-run |
| «۶ ثانیه» | `CONFIG["duration"]` |
| «۴ کارت» | `CONFIG["labels"]` + count-based layout |
| «برای اینستاگرام» | `CONFIG["size"] = (720, 720)` |
| «آرام‌تر» | lower fps to 10–12, widen staggers, `ease_in_out_*` |
| «سه نسخه رنگی» | 3 scripts / 3 `out` paths, same scene |

### Validation limits

| Check | Limit |
|---|---|
| fps | 5–25 (target 12–15) |
| canvas | even pixels, ≤ 1600 px on the long edge |
| delay | ≥ 20 ms per frame |
| frames | ≤ 120 |
| file | ≤ 8 MB (aim ≤ 5 MB) |
| loop | `0` (infinite) |
| loop seam | `\|first − last\|` under ~10/255 (0 is perfect) |

Two facts that look like bugs but are correct: **stored frames can be fewer than rendered frames** (GIF delays sit on a 10 ms grid, so 12 fps plays at 80 ms, and identical frames are merged), and **≤ 46 colors on a 128-color export** is expected for flat design.

### Troubleshooting

- **Persian letters look disconnected and reversed** → Pillow has no `libraqm`; install `arabic-reshaper` + `python-bidi`.
- **Scene renders blank** → a font loaded outside the canvas (`load_font` instead of `c.font`) or an element without an exit.
- **GIF is over 8 MB** → lower `colors` to 64, then fps to 10, then shorten the loop.
- **pip noise** → the `pybidi.exe ... is not on PATH` warning is harmless.

### PowerPoint delivery checklist

1. `Insert > Pictures > This device`, pick the `.gif`, start the slideshow.
2. Set the slide background to `CONFIG["bg"]` so no rectangle shows.
3. Do **not** run `Compress Pictures` on that slide — it flattens the animation.
4. To change anything: edit `CONFIG` in the `.py` file and re-run it.

GIF animation is lost on PDF export and printing, so frame 1 must read as a finished slide on its own (the skill's designs are built that way). For full color, audio-free playback or longer pieces, render an MP4 with `motion.to_mp4()` and use `Insert > Video` with Playback: Automatically + Loop.

## Example

* [**Thévenin & Norton equivalent circuits**](animations/thevenin-norton/README.md) — Persian, RTL, `dark-tech`; 960×540, 12 fps, 8.96 s, 106 frames, ≤ 57 colors, 4.62 MB, `OK passes PowerPoint checks`, loop seam `0.0/255`. Three cards (original linear two-terminal network → Thévenin equivalent → Norton equivalent), animated wires, pulsing sources, transformation arrows and the relations `V_Th = I_N · R_N` and `R_Th = R_N = V_oc / I_sc`. Rebuild with `python animations\thevenin-norton\thevenin-norton.py` (same GIF bit-for-bit).

## Boundaries

- No photo-real, 3D, character illustration or thousands of particles — those need a video pipeline; the closest 2D equivalent is offered instead.
- No exact brand logo without an asset file (PNG works; SVG needs `cairosvg`).
- GIF has no audio and no pause control.
- Never invent numbers for charts; only the data the user gave is drawn.

## License

- Skill code, scripts and documentation: **MIT** — see [`LICENSE`](LICENSE).
- Bundled font **Vazirmatn** (Regular, Medium, Bold): **SIL Open Font License 1.1** — see [`.kilo/skills/animation-maker/assets/fonts/OFL.txt`](.kilo/skills/animation-maker/assets/fonts/OFL.txt). The licence file must stay next to the fonts whenever the skill is copied or published.
