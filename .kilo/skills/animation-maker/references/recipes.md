# Recipes

Copy a body into `scene(c, p, t)` and adjust numbers. Coordinates are **design pixels**
(the size in `CONFIG`), never device pixels — `Canvas` handles `scale` internally.

These snippets are the *content*; wrap them in the designed default (eyebrow rule,
accent baseline, `c.texture_dots` background, soft borders) described in `SKILL.md`
unless the user asked for something plain.

Two rules that keep these snippets correct:

* fonts: `c.font(44, bold=True)` (design px, scaled automatically; bundled Vazirmatn).
  Do **not** call `load_font(size=44)` at module level, or the text renders at half size
  when `scale=2`.
* every element needs an exit (`phase(...)`) or an identical start/end state, otherwise
  the loop jumps.

Imports used below:

```python
from motion import (Canvas, clamp, lerp, seg, phase, pulse, mix_color,
                    ease_out_cubic, ease_in_out_cubic, ease_out_back, ease_in_out_sine,
                    keyframes, render_frames, save_gif)
```

---

## 1. RTL title reveal + underline sweep

```python
def scene(c, p, t):
    f = c.font(56, bold=True)
    k = phase(p, 0.05, 0.30, 0.80, 0.98)
    if k > 0.001:
        c.text((480, 250 + (1 - k) * 26), "گزارش سه‌ماهه", f,
               fill=mix_color("#0B1220", "#F8FAFC", k), rtl=True)
    ku = phase(p, 0.30, 0.55, 0.80, 0.98)
    if ku > 0.001:
        w = 170 * ku
        c.rounded([480 - w, 306, 480 + w, 313], radius=4, fill="#38BDF8")
```

## 2. Bar chart growth with counting labels

```python
def scene(c, p, t):
    f = c.font(26, bold=True)
    base, top, x0, gap = 460, 140, 190, 170
    c.line([(120, base), (860, base)], fill="#334155", width=3)
    for i, v in enumerate([0.45, 0.62, 0.55, 0.86]):
        k = phase(p, 0.10 + i * 0.08, 0.34 + i * 0.08, 0.82, 0.99)
        if k <= 0.001:
            continue
        x = x0 + i * gap
        h = (base - top) * v * k
        c.rounded([x, base - h, x + 110, base], radius=10,
                  fill=mix_color("#0B1220", "#38BDF8", k))
        c.text((x + 55, base - h - 26), f"{round(v * 100 * k)}%", f,
               fill=mix_color("#0B1220", "#E2E8F0", k), anchor="ms")
```

## 3. Process flow with a travelling pulse

```python
NODES = [(200, 300), (480, 300), (760, 300)]

def scene(c, p, t):
    f = c.font(34, bold=True)
    app = seg(p, 0.05, 0.40, ease_out_cubic)
    for (x0, y0), (x1, y1) in zip(NODES, NODES[1:]):
        tip = x0 + 66 + (x1 - x0 - 132) * app
        if app > 0.02:
            c.arrow((x0 + 66, y0), (tip, y1), fill="#334155", width=4, head=16)
    for i, (x, y) in enumerate(NODES):
        k = seg(p, 0.10 + i * 0.10, 0.36 + i * 0.10, ease_out_back)
        if k <= 0:
            continue
        c.circle(x, y, 54 * k, fill="#0F172A", outline="#38BDF8", width=3)
        c.text((x, y), str(i + 1), f, fill="#F8FAFC")
    k = (t / 1.1) % 1.0
    a, b = NODES[0], NODES[1]
    c.circle(lerp(a[0], b[0], ease_in_out_sine(k)), a[1], 9, fill="#38BDF8")
```

## 4. Spinner / loader (perfect loop)

```python
def scene(c, p, t):
    c.progress_ring(480, 270, 64, p, width=12, color="#38BDF8", track="#1E293B")
    c.text((480, 380), "در حال بارگذاری", c.font(28), fill="#94A3B8", rtl=True)
```

## 5. Donut / share of total

```python
def scene(c, p, t):
    f = c.font(42, bold=True)
    cx, cy, r = 480, 290, 108
    c.circle(cx, cy, r, outline="#1E293B", width=28)
    k = seg(p, 0.10, 0.70, ease_in_out_cubic)
    share = 0.72 * k
    if share > 0:
        c.arc(cx, cy, r, -90, -90 + 360 * share, fill="#38BDF8", width=28)
    c.text((cx, cy), f"{round(72 * k)}%", f, fill="#F8FAFC")
```

## 6. KPI counter

```python
def scene(c, p, t):
    k = seg(p, 0.08, 0.62, ease_out_cubic)
    c.text((480, 260), f"{round(1284 * k):,}", c.font(96, bold=True),
           fill=mix_color("#0B1220", "#F8FAFC", k))
    c.text((480, 350), "کاربر فعال", c.font(30),
           fill=mix_color("#0B1220", "#94A3B8", k), rtl=True)
```

---

## Driving a recipe

```python
frames = render_frames(scene, 960, 540, fps=12, duration=4.0, bg="#0B1220", scale=2)
save_gif(frames, "out/demo.gif", fps=12, colors=128)
```

Change one thing at a time when iterating: color, then duration, then layout.

## Icon helpers (pure primitives, no assets)

```python
def check(c, x, y, s=1.0, color="#22C55E", width=7):
    c.line([(x - 18 * s, y + 2 * s), (x - 4 * s, y + 16 * s), (x + 20 * s, y - 16 * s)],
           fill=color, width=width * s)

def arrow_down(c, x, y, s=1.0, color="#38BDF8"):
    c.arrow((x, y - 30 * s), (x, y + 30 * s), fill=color, width=7 * s, head=22 * s)


def star(c, x, y, r, color="#FACC15"):
    import math
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(-90 + i * 36)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    c.polygon(pts, fill=color)
```
