# Element vocabulary

What this skill renders well. **Map the request to the closest row, then adapt
`references/recipes.md`.** Do not invent a new rendering technique per request.

| User says | Element | Primitive / recipe |
|---|---|---|
| title appears, headline reveal | text reveal | `Canvas.text` + `phase()` / fade + slide |
| underline, highlight sweep | accent bar | `Canvas.rounded` grown with `seg()` |
| numbers counting up, KPI | counter | `seg()` → `int(v * k)`, format with separators |
| bar chart, growth, comparison | bars | `Canvas.bar(box, p)` per bar, stagger 0.06-0.1 |
| pie/donut share | ring | `Canvas.progress_ring` or `arc()` |
| trend line | polyline | `Canvas.line` with points clipped by `k` |
| steps, process, pipeline, flow | nodes + arrows | `Canvas.circle` + `Canvas.arrow`, travelling dot |
| timeline | horizontal nodes | same as flow, no arrowheads |
| card, panel, tile, feature box | rounded rect | `Canvas.rounded` + `shadow` |
| badge, chip, pill, tag | small rounded rect | `rounded(..., radius=h/2)` |
| icon: check, arrow, star, plus | vector icon | `polygon` / `line` / `arc` (see recipes) |
| loading, spinner, progress | ring | `progress_ring(cx, cy, r, p)` |
| pulse, glow, attention | breathing | radius/alpha driven by `pulse(p)` |
| logo reveal | mask / draw-in | `Canvas.paste` with `alpha=k`, scale with `ease_out_back` |
| floating dots, particles | decor | deterministic ring of `circle`s on `sin/cos(t)` |
| gradient background | wash | `Canvas.gradient` — keep both colors close |
| photo/video screenshot | image | `Canvas.paste` an existing file |

## Not supported (say so, offer the alternative)

* 3D, lighting, depth of field → render MP4 elsewhere
* hand-drawn illustration, characters, faces → illustration tool or stock
* accurate brand logo without an asset file → ask for PNG/SVG (SVG needs `cairosvg`)
* per-pixel effects, motion blur, particles in the thousands → MP4/after-effects
* real video editing, audio → out of scope (GIF has no sound)

## Quality rules for elements

1. **One focal motion per frame.** Everything else supports it with a stagger.
2. Max 5 elements animating at once; more reads as noise at 12 fps.
3. Entrances: `ease_out_*`. Loops/holds: `ease_in_out_*`. Never `linear` for entrances.
4. Stagger 0.05-0.10 of the loop; larger feels sluggish.
5. Leave 0.3-0.5 s of stillness before the loop point so the eye can rest.
6. Keep 72 px safe margins on 960x540; nothing touches the edge except full-bleed bg.
