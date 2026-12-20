# Style presets

Defined in code at `scripts/new_scene.py` (`PRESETS`). Pass with `--style`.

| preset | bg | surface | ink | primary | accent | radius | shadow | reads as |
|---|---|---|---|---|---|---|---|---|
| `minimal` | `#FFFFFF` | `#F4F4F5` | `#18181B` | `#18181B` | `#6366F1` | 8 | no | Swiss, quiet, lots of air |
| `corporate` | `#F8FAFC` | `#FFFFFF` | `#0F172A` | `#2563EB` | `#0EA5E9` | 16 | yes | safe default for business decks |
| `dark-tech` | `#0B1220` | `#111C33` | `#E2E8F0` | `#38BDF8` | `#22D3EE` | 18 | no | product/AI/developer talks |
| `playful` | `#FFF7ED` | `#FFFFFF` | `#431407` | `#F97316` | `#8B5CF6` | 26 | yes | education, social, kids |
| `editorial` | `#0F0F0F` | `#1A1A1A` | `#F5F5F5` | `#F5F5F5` | `#FACC15` | 4 | no | bold type, poster-like |

## Choosing without guidance

1. Slide background mentioned or visible → keep it as `bg`, pick the closest preset.
2. Business / report / proposal → `corporate`.
3. Product, AI, engineering, dark deck → `dark-tech`.
4. Teaching, onboarding, marketing social → `playful`.
5. "Modern", "clean", "Apple-like" → `minimal`; "bold", "poster" → `editorial`.

## Overriding a single token

Never redesign the whole palette. Users almost always mean one thing:

* `--primary "#HEX"` — the brand color (badges, bars, key shapes)
* `--accent  "#HEX"` — highlights, secondary data
* `--bg      "#HEX"` — the slide background they have
* `--ink     "#HEX"` — text; flip to light automatically on dark backgrounds

Keep at most 3 chromatic colors. If the user supplies a brand hex, derive `accent` by
shifting hue ~15-20 degrees or lightening 25% instead of inventing an unrelated color.

## Typography (bundled Vazirmatn)

The skill ships Vazirmatn Regular / Medium / Bold (`assets/fonts/`, SIL OFL 1.1) and uses
it for both Persian and Latin. Never download or ask the user to install a font.

| Rule | Value |
|---|---|
| default weight | Medium (`c.font(size)`) — holds up best after GIF quantization |
| bold | `c.font(size, bold=True)` for headlines, labels, numbers |
| regular | `c.font(size, weight="regular")` for long subtitles only |
| title on 960x540 | 44-52 px |
| subtitle / body | 22-26 px |
| card label | 24-28 px |
| footnote / caption | 16-18 px (never below 16) |
| Persian line spacing | `spacing=8-10` design px — Persian needs ~20% more than Latin |
| mixed digits + Persian | keep them in one string; the shaper preserves logical order |

Brand font override: `c.font(size, path=r"C:\...\Brand.ttf")` — but verify it contains
Persian glyphs, or Persian text silently falls back to empty boxes.

Do not mix two families in one frame, and do not letter-space Persian text: connected
script breaks when you space individual characters (this is why `wrap` splits words, not
glyphs).
