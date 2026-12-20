"""scene_cards - the animation-maker starter scene (also a runnable example).

Edit CONFIG below, then re-run this file: it re-renders the GIF in a couple of seconds.

`scripts/new_scene.py` copies this file, rewrites CONFIG, and renders it. Everything is
plain Pillow drawing in DESIGN pixels: no hidden state, no randomness, so re-running
always reproduces the same frames.

This scene is the "designed default": accent eyebrow, staggered overshoot entrance,
soft card borders, badge rings, faint dot texture and an accent baseline.
"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL_SCRIPTS = str(Path(__file__).resolve().parents[1] / "scripts")
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

from motion import (Canvas, clamp, ease_out_back, mix_color, phase, render_frames,
                    save_gif)

HERE = Path(__file__).resolve().parent

CONFIG = {
    "size": (960, 540),          # design size, keep both even: 960x540, 800x600, 720x720
    "fps": 12,                   # 12-15 is the sweet spot for GIF
    "duration": 4.0,             # seconds; PowerPoint loops forever
    "scale": 2,                  # 2 = render 2x then downsample (crisp edges)
    "colors": 128,               # 64-128 for flat design
    "bg": "#F8FAFC",             # match the slide background
    "surface": "#FFFFFF",        # card / panel fill
    "ink": "#0F172A",            # main text color
    "primary": "#2563EB",        # brand color
    "accent": "#0EA5E9",         # secondary accent
    "radius": 16,                # corner roundness
    "shadow": True,              # soft drop shadow behind cards
    "texture": True,             # faint dot grid in the background
    "rtl": False,                # True for Persian/Arabic text
    "title": "Quarterly review",  # headline
    "subtitle": "three things that moved the needle",
    "labels": ["Speed", "Security", "Accuracy"],
    "out": str(HERE / "scene_cards.gif"),
}


def fade(color, k):
    """Blend a color toward the background so nothing needs real alpha."""
    return mix_color(CONFIG["bg"], color, clamp(k))


def scene(c: Canvas, p: float, t: float) -> None:
    """p = loop progress in [0,1), t = seconds. Draw one frame."""
    W, H = CONFIG["size"]
    bg, surface = CONFIG["bg"], CONFIG["surface"]
    ink, primary, accent = CONFIG["ink"], CONFIG["primary"], CONFIG["accent"]
    rtl = CONFIG["rtl"]

    u = min(W / 960.0, H / 540.0)          # type scale unit
    title_f = c.font(46 * u, bold=True)
    sub_f = c.font(22 * u, weight="regular")
    label_f = c.font(26 * u, bold=True)
    badge_f = c.font(24 * u, bold=True)

    # ---- background depth (one cached composite, not per-dot work)
    if CONFIG["texture"]:
        c.texture_dots(mix_color(bg, ink, 0.035), spacing=38 * u, radius=1.0 * u,
                       color2=mix_color(bg, primary, 0.03))

    labels = CONFIG["labels"] or ["1", "2", "3"]
    n = len(labels)
    margin, gap = 80 * u, 40 * u
    card_w = min(280 * u, (W - 2 * margin - gap * (n - 1)) / n)
    card_h = card_w * 0.72
    total = card_w * n + gap * (n - 1)
    x0 = (W - total) / 2
    y0 = (H + 94 * u - card_h) / 2        # vertically centre the whole block

    # ---- eyebrow rule, title, subtitle: in, hold, out before the loop point
    kt = phase(p, 0.02, 0.20, 0.74, 0.96)
    if kt > 0.001:
        eye_w = 30 * u * kt
        c.rounded([W / 2 - eye_w / 2, y0 - 150 * u, W / 2 + eye_w / 2,
                   y0 - 144 * u], radius=1.5 * u, fill=fade(accent, kt))
        c.text((W / 2, y0 - 114 * u), CONFIG["title"], title_f,
               fill=fade(ink, kt), rtl=rtl, spacing=10 * u)
        if CONFIG["subtitle"]:
            c.text((W / 2, y0 - 60 * u), CONFIG["subtitle"], sub_f,
                   fill=fade(ink, kt * 0.72), rtl=rtl, spacing=8 * u)

    # ---- cards: staggered overshoot entrance, then leave for a seamless loop
    border = mix_color(bg, ink, 0.14)
    ring = mix_color(bg, primary, 0.22)
    for i, label in enumerate(labels):
        k = phase(p, 0.08 + i * 0.06, 0.30 + i * 0.06, 0.78, 0.99,
                  ease_in=ease_out_back)
        if k <= 0.001:
            continue
        ka = clamp(k)
        grow = 0.94 + 0.06 * k
        cx = x0 + i * (card_w + gap) + card_w / 2
        cy = y0 + card_h / 2 + (1 - k) * 40 * u
        bw, bh = card_w * grow, card_h * grow
        box = [cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2]

        if CONFIG["shadow"]:
            c.shadow(box, radius=CONFIG["radius"] * u, offset=(0, 12 * u),
                     blur=20 * u, color=(15, 23, 42, int(58 * ka)))
        c.rounded(box, radius=CONFIG["radius"] * u, fill=fade(surface, ka),
                  outline=fade(border, ka), width=max(1, u))

        by = cy - bh * 0.21
        c.circle(cx, by, 27 * u * (0.9 + 0.1 * ka), outline=fade(ring, ka),
                 width=2 * u)
        c.circle(cx, by, 22 * u * (0.9 + 0.1 * ka), fill=fade(primary, ka))
        c.text((cx, by), str(i + 1), badge_f, fill=fade("#FFFFFF", ka))
        c.text((cx, cy + bh * 0.24), label, label_f, fill=fade(ink, ka),
               rtl=rtl, wrap=bw - 36 * u, spacing=8 * u)

    # ---- accent baseline under the cards
    kb = phase(p, 0.14, 0.50, 0.80, 1.0)
    if kb > 0.001:
        base_y = y0 + card_h + 34 * u
        c.rounded([x0, base_y, x0 + total * kb + 0.001, base_y + 5 * u],
                  radius=2.5 * u, fill=fade(accent, 0.9))


def main():
    frames = render_frames(scene, *CONFIG["size"], fps=CONFIG["fps"],
                           duration=CONFIG["duration"], bg=CONFIG["bg"],
                           scale=CONFIG["scale"])
    return save_gif(frames, CONFIG["out"], fps=CONFIG["fps"],
                    colors=CONFIG["colors"])


if __name__ == "__main__":
    main()
