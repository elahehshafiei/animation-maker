"""thevenin-norton - Thevenin & Norton equivalent circuits (Persian, RTL).

Deterministic scene script for the animation-maker skill.
Edit CONFIG and re-run to re-render:

    python thevenin-norton.py
    python thevenin-norton.py --preview 1.2 2.9 5.5   # PNG stills into ./preview
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Prefer the runtime bundled with this project; fall back to the Animation Maker skill.
for _cand in (HERE / "scripts",
              HERE.parents[1] / ".kilo" / "skills" / "animation-maker" / "scripts"):
    if (_cand / "motion.py").is_file():
        SKILL_SCRIPTS = str(_cand)
        break
else:
    SKILL_SCRIPTS = str(HERE / "scripts")
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

from PIL import Image

from motion import (Canvas, HAS_RAQM, clamp, lerp, seg, mix_color, shape_line,
                    ease_in_out_sine, ease_in_out_cubic, ease_out_back,
                    ease_out_cubic, render_frames, save_gif)

CONFIG = {
    "size": (960, 540),          # design size, even pixels
    "fps": 12,                   # 12-15 is the sweet spot for GIF
    "duration": 9.0,             # seconds; PowerPoint loops forever
    "scale": 2,                  # 2 = render 2x then downsample (crisp edges)
    "colors": 96,                # 64-128 for flat design
    "bg": "#0B1220",             # match the slide background
    "surface": "#111C33",        # card fill
    "ink": "#E2E8F0",            # main text color
    "primary": "#38BDF8",        # voltage / terminals / pills
    "accent": "#2DD4BF",         # current / transformation arrows
    "radius": 16,                # corner roundness
    "shadow": False,             # dark tech preset: crisp, no soft shadow
    "texture": True,             # faint dot grid in the background
    "rtl": True,                 # Persian text
    "title": "مدار معادل تونن و نورتن",
    "subtitle": "هر شبکه خطی دوپایهای را میتوان با یک منبع و یک مقاومت جایگزین کرد",
    "labels": ["مدار اصلی", "معادل تونن", "معادل نورتن"],
    "out": str(HERE / "thevenin-norton.gif"),
}

W, H = CONFIG["size"]
D = CONFIG["duration"]

# ---- palette ---------------------------------------------------------------
BG = CONFIG["bg"]
SURFACE = CONFIG["surface"]
INK = CONFIG["ink"]
PRIMARY = CONFIG["primary"]
ACCENT = CONFIG["accent"]
MUTED = "#94A3B8"
SOFT = "#AFC0D6"
WIRE = "#93A8C4"
BOX_FILL = "#17263F"
CHIP_FILL = "#14273F"
BORDER = mix_color(SURFACE, INK, 0.14)

V_C = PRIMARY      # voltages
I_C = ACCENT       # currents
R_C = INK          # resistances
OP_C = "#9FB0C6"   # operators
MATH = {"V": V_C, "I": I_C, "R": R_C, "op": OP_C}

# ---- card geometry (design px) ---------------------------------------------
CARD_W, CARD_H = 232, 306
CARD_Y0 = 126
Y_T = CARD_Y0 + 102      # 228  top rail
Y_B = CARD_Y0 + 198      # 324  bottom rail
MID_Y = (Y_T + Y_B) / 2  # 276
DIV_Y = CARD_Y0 + 247    # 373
FOOT_Y = CARD_Y0 + 277   # 403

CARDS = [
    {"kind": "orig", "cx": 776, "label": "مدار اصلی", "slide": 26,
     "t0": 0.55, "tw": (0.83, 1.25), "tc": (1.06, 1.46), "tf": (1.20, 1.56),
     "out": (7.80, 8.40), "focus": (3.90, 4.75)},
    {"kind": "thev", "cx": 480, "label": "معادل تونن", "slide": 0,
     "t0": 1.35, "tw": (1.63, 2.05), "tc": (1.86, 2.26), "tf": (2.00, 2.37),
     "out": (7.75, 8.35), "focus": (4.85, 5.70)},
    {"kind": "nort", "cx": 184, "label": "معادل نورتن", "slide": -26,
     "t0": 2.15, "tw": (2.43, 2.85), "tc": (2.66, 3.06), "tf": (2.80, 3.17),
     "out": (7.70, 8.30), "focus": (5.80, 6.65)},
]

# ---- formulas --------------------------------------------------------------
EQ_VTH = [("V", "base", "V"), ("Th", "sub", "V"), (" = ", "base", "op"),
          ("V", "base", "V"), ("oc", "sub", "V")]
EQ_IN = [("I", "base", "I"), ("N", "sub", "I"), (" = ", "base", "op"),
         ("I", "base", "I"), ("sc", "sub", "I")]
EQ_REL1 = [("V", "base", "V"), ("Th", "sub", "V"), (" = ", "base", "op"),
           ("I", "base", "I"), ("N", "sub", "I"), (" · ", "base", "op"),
           ("R", "base", "R"), ("N", "sub", "R")]
EQ_REL2 = [("R", "base", "R"), ("Th", "sub", "R"), (" = ", "base", "op"),
           ("R", "base", "R"), ("N", "sub", "R"), (" = ", "base", "op"),
           ("V", "base", "V"), ("oc", "sub", "V"), (" / ", "base", "op"),
           ("I", "base", "I"), ("sc", "sub", "I")]
LBL_RTH = [("R", "base", "R"), ("Th", "sub", "R")]
LBL_VTH = [("V", "base", "V"), ("Th", "sub", "V")]
LBL_RN = [("R", "base", "R"), ("N", "sub", "R")]
LBL_IN = [("I", "base", "I"), ("N", "sub", "I")]


# ---- timing helpers (all in seconds of the loop) ---------------------------
def enter(p, s0, s1, ease=ease_out_cubic):
    return seg(p, s0 / D, s1 / D, ease)


def leave(p, s0, s1, ease=ease_in_out_cubic):
    return 1.0 - seg(p, s0 / D, s1 / D, ease)


def bump(p, s0, s1):
    """0 -> 1 -> 0 soft envelope between s0 and s1 seconds."""
    if p <= s0 / D or p >= s1 / D:
        return 0.0
    mid = (s0 + s1) / 2
    up = seg(p, s0 / D, mid / D, ease_in_out_sine)
    dn = 1.0 - seg(p, mid / D, s1 / D, ease_in_out_sine)
    return min(up, dn)


# ---- colour helpers --------------------------------------------------------
def veil(color, alpha):
    """Blend a finished colour toward the background (card/group opacity)."""
    return mix_color(BG, color, clamp(alpha))


def on_surface(color, k, alpha):
    """Fade `color` in over the card surface, then veil the card onto the bg."""
    return veil(mix_color(SURFACE, color, clamp(k)), alpha)


def math_colors(k, alpha):
    return {key: on_surface(col, k, alpha) for key, col in MATH.items()}


# ---- text helpers ----------------------------------------------------------
def text_width(c, text, font, rtl=False):
    if HAS_RAQM:
        if rtl:
            return c.draw.textlength(text, font=font, direction="rtl") / c.scale
        return c.draw.textlength(text, font=font) / c.scale
    return c.draw.textlength(shape_line(text, rtl), font=font) / c.scale


def measure_math(c, segs, size):
    fb = c.font(size, bold=True)
    fs = c.font(size * 0.64, bold=True)
    total = 0.0
    for text, kind, _key in segs:
        total += c.draw.textlength(text, font=fs if kind == "sub" else fb) / c.scale
    return total


def draw_math(c, x, cy, segs, size, colors, align="center"):
    """Typeset a Latin formula with real subscripts, vertically centred at cy."""
    fb = c.font(size, bold=True)
    fs = c.font(size * 0.64, bold=True)
    total = measure_math(c, segs, size)
    if align == "center":
        x -= total / 2
    elif align == "right":
        x -= total
    baseline = cy + 0.34 * size
    cur = x
    for text, kind, key in segs:
        f = fs if kind == "sub" else fb
        col = colors[key] if isinstance(key, str) else key
        by = baseline + (0.22 * size if kind == "sub" else 0.0)
        c.draw.text((c.s(cur), c.s(by)), text, font=f, fill=col, anchor="ls")
        cur += c.draw.textlength(text, font=f) / c.scale
    return total


# ---- geometry helpers ------------------------------------------------------
def partial(pts, k):
    """Sub-polyline up to fraction k of its total length."""
    if k <= 0:
        return []
    if k >= 1:
        return list(pts)
    lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(lens)
    target = total * k
    out = [pts[0]]
    acc = 0.0
    for (a, b), length in zip(zip(pts, pts[1:]), lens):
        if acc + length <= target:
            out.append(b)
            acc += length
        else:
            r = (target - acc) / length if length else 0.0
            out.append((lerp(a[0], b[0], r), lerp(a[1], b[1], r)))
            break
    return out


def stag(k, i, n, ws=0.62):
    if n <= 1:
        return clamp(k)
    start = i * (1.0 - ws) / (n - 1)
    return clamp((k - start) / ws)


def zigzag_h_points(cx, cy, half, amp, peaks):
    lead = half * 0.16
    x0, x1 = cx - half + lead, cx + half - lead
    n = peaks * 2
    step = (x1 - x0) / n
    pts = [(cx - half, cy)]
    for i in range(n):
        pts.append((x0 + step * (i + 0.5), cy - amp if i % 2 == 0 else cy + amp))
    pts.append((cx + half, cy))
    return pts


def zigzag_v_points(cx, cy, half, amp, peaks):
    lead = half * 0.16
    y0, y1 = cy - half + lead, cy + half - lead
    n = peaks * 2
    step = (y1 - y0) / n
    pts = [(cx, cy - half)]
    for i in range(n):
        pts.append((cx + amp if i % 2 == 0 else cx - amp, y0 + step * (i + 0.5)))
    pts.append((cx, cy + half))
    return pts


# ---- circuit primitives ----------------------------------------------------
def draw_wires(c, wires, k, alpha, ws=0.62, width=2.6):
    n = len(wires)
    for i, pts in enumerate(wires):
        ki = stag(k, i, n, ws)
        if ki <= 0.001:
            continue
        sub = partial(pts, ki)
        if len(sub) >= 2:
            c.line(sub, fill=on_surface(WIRE, ki, alpha), width=width)


def draw_terminals(c, cx, k, alpha):
    if k <= 0.001 or alpha <= 0.001:
        return
    xL = cx - 84
    f = c.font(14, bold=True)
    col = on_surface(PRIMARY, k, alpha)
    lab = on_surface(MUTED, k, alpha)
    fill = veil(SURFACE, alpha)
    rr = 5.5 * (0.7 + 0.3 * clamp(k))
    for y, ch, dy in ((Y_T, "a", -15), (Y_B, "b", 16)):
        c.circle(xL, y, rr, fill=fill, outline=col, width=2.2)
        c.text((xL, y + dy), ch, f, fill=lab, anchor="mm", rtl=False)


def voltage_source(c, x, y, r, k, alpha, color=V_C):
    if k <= 0.001 or alpha <= 0.001:
        return
    s = 0.55 + 0.45 * k
    rr = r * s
    col = on_surface(color, k, alpha)
    fill = veil(SURFACE, alpha)
    c.circle(x, y, rr, fill=fill, outline=col, width=2.4)
    a = rr * 0.42
    g = rr * 0.46
    c.line([(x - a, y - g), (x + a, y - g)], fill=col, width=2.0)
    c.line([(x, y - g - a), (x, y - g + a)], fill=col, width=2.0)
    c.line([(x - a, y + g), (x + a, y + g)], fill=col, width=2.0)


def current_source(c, x, y, r, k, alpha, color=I_C):
    if k <= 0.001 or alpha <= 0.001:
        return
    s = 0.55 + 0.45 * k
    rr = r * s
    col = on_surface(color, k, alpha)
    fill = veil(SURFACE, alpha)
    c.circle(x, y, rr, fill=fill, outline=col, width=2.4)
    top = y - rr * 0.46
    bot = y + rr * 0.46
    c.arrow((x, bot), (x, top), fill=col, width=2.2, head=rr * 0.44)


def resistor_h(c, x, y, half, k, alpha, amp=6.5, peaks=6, color=R_C, width=2.6):
    if k <= 0.001 or alpha <= 0.001:
        return
    s = 0.55 + 0.45 * k
    col = on_surface(color, k, alpha)
    pts = zigzag_h_points(x, y, half * s, amp * (0.65 + 0.35 * s), peaks)
    c.line(pts, fill=col, width=width)


def resistor_v(c, x, y, half, k, alpha, amp=6.5, peaks=6, color=R_C, width=2.6):
    if k <= 0.001 or alpha <= 0.001:
        return
    s = 0.55 + 0.45 * k
    col = on_surface(color, k, alpha)
    pts = zigzag_v_points(x, y, half * s, amp * (0.65 + 0.35 * s), peaks)
    c.line(pts, fill=col, width=width)


def pulse_rings(c, x, y, r0, k_vis, alpha, color, t, period=1.35,
                max_grow=9.0, offset=0.0):
    if k_vis <= 0.001 or alpha <= 0.001:
        return
    for j in (0, 1):
        ph = ((t / period) + offset + j * 0.5) % 1.0
        rr = r0 + 2.5 + max_grow * ph
        strength = (1.0 - ph) ** 1.7 * 0.5 * clamp(k_vis)
        if strength > 0.015:
            c.circle(x, y, rr, outline=on_surface(color, strength, alpha), width=2.0)


def dashed_round_box(c, box, radius, color, width=1.6, dash=6.0, gap=4.5):
    x0, y0, x1, y1 = box
    r = radius

    def dline(p0, p1):
        (ax, ay), (bx, by) = p0, p1
        length = math.hypot(bx - ax, by - ay)
        if length <= 0.01:
            return
        ux, uy = (bx - ax) / length, (by - ay) / length
        d = 0.0
        while d < length - 0.01:
            e = min(length, d + dash)
            c.line([(ax + ux * d, ay + uy * d), (ax + ux * e, ay + uy * e)],
                   fill=color, width=width)
            d = e + gap

    dline((x0 + r, y0), (x1 - r, y0))
    dline((x0 + r, y1), (x1 - r, y1))
    dline((x0, y0 + r), (x0, y1 - r))
    dline((x1, y0 + r), (x1, y1 - r))
    c.arc(x0 + r, y0 + r, r, 180, 270, fill=color, width=width)
    c.arc(x1 - r, y0 + r, r, 270, 360, fill=color, width=width)
    c.arc(x1 - r, y1 - r, r, 0, 90, fill=color, width=width)
    c.arc(x0 + r, y1 - r, r, 90, 180, fill=color, width=width)


# ---- the three circuits ----------------------------------------------------
def circuit_original(c, cx, kw, kc, t, alpha):
    xL = cx - 84
    box = [cx - 42, Y_T - 30, cx + 96, Y_B + 30]
    bx0, bx1 = cx - 22, cx + 78
    rx = (bx0 + bx1) / 2

    kbox = clamp(kw / 0.55)
    if kbox > 0.001:
        c.rounded(box, radius=13, fill=veil(mix_color(SURFACE, BOX_FILL, kbox), alpha))
        edge = mix_color(BOX_FILL, PRIMARY, 0.40)
        dashed_round_box(c, box, 13, on_surface(edge, kbox, alpha), 1.6)

    wires = [
        [(xL + 6, Y_T), (cx - 42, Y_T), (bx0, Y_T), (rx - 17, Y_T)],
        [(rx + 17, Y_T), (bx1, Y_T), (bx1, Y_B), (rx + 17, Y_B)],
        [(rx - 17, Y_B), (bx0, Y_B), (xL + 6, Y_B)],
        [(bx0, Y_T), (bx0, MID_Y - 12)],
        [(bx0, MID_Y + 12), (bx0, Y_B)],
    ]
    draw_wires(c, wires, kw, alpha)
    draw_terminals(c, cx, kc, alpha)
    if kc > 0.001:
        pulse_rings(c, bx0, MID_Y, 12, kc, alpha, V_C, t, period=1.6,
                    max_grow=4.5, offset=0.55)
        voltage_source(c, bx0, MID_Y, 12, kc, alpha, V_C)
        resistor_h(c, rx, Y_T, 17, kc, alpha, amp=5.5, peaks=5, color=R_C, width=2.3)
        resistor_h(c, rx, Y_B, 17, kc, alpha, amp=5.5, peaks=5, color=R_C, width=2.3)


def circuit_thevenin(c, cx, kw, kc, t, alpha):
    xL, xR = cx - 84, cx + 84
    wires = [
        [(xL + 6, Y_T), (cx - 20, Y_T)],
        [(cx + 20, Y_T), (xR, Y_T), (xR, MID_Y - 14)],
        [(xR, MID_Y + 14), (xR, Y_B), (xL + 6, Y_B)],
    ]
    draw_wires(c, wires, kw, alpha)
    draw_terminals(c, cx, kc, alpha)
    if kc > 0.001:
        pulse_rings(c, xR, MID_Y, 14, kc, alpha, V_C, t, max_grow=8.0, offset=0.10)
        voltage_source(c, xR, MID_Y, 14, kc, alpha, V_C)
        resistor_h(c, cx, Y_T, 20, kc, alpha, amp=6.5, peaks=6, color=R_C)
        cols = math_colors(kc, alpha)
        draw_math(c, cx, Y_T - 24, LBL_RTH, 19, cols, "center")
        draw_math(c, xR - 24, MID_Y, LBL_VTH, 19, cols, "right")


def circuit_norton(c, cx, kw, kc, t, alpha):
    xL = cx - 84
    bxI, bxR = cx - 2, cx + 58
    wires = [
        [(xL + 6, Y_T), (bxR, Y_T)],
        [(xL + 6, Y_B), (bxR, Y_B)],
        [(bxI, Y_T), (bxI, MID_Y - 14)],
        [(bxI, MID_Y + 14), (bxI, Y_B)],
        [(bxR, Y_T), (bxR, MID_Y - 20)],
        [(bxR, MID_Y + 20), (bxR, Y_B)],
    ]
    draw_wires(c, wires, kw, alpha)
    draw_terminals(c, cx, kc, alpha)
    if kc > 0.001:
        pulse_rings(c, bxI, MID_Y, 14, kc, alpha, I_C, t, max_grow=12.0, offset=0.38)
        current_source(c, bxI, MID_Y, 14, kc, alpha, I_C)
        resistor_v(c, bxR, MID_Y, 20, kc, alpha, amp=6.5, peaks=6, color=R_C)
        cols = math_colors(kc, alpha)
        draw_math(c, bxI - 16, MID_Y, LBL_IN, 19, cols, "right")
        draw_math(c, bxR + 15, MID_Y, LBL_RN, 19, cols, "left")


def draw_card(c, card, p, t):
    cx = card["cx"]
    kin = enter(p, card["t0"], card["t0"] + 0.55, ease_out_back)
    kout = leave(p, *card["out"])
    k = kin * kout
    if k <= 0.001:
        return
    a = clamp(k)
    grow = 0.94 + 0.06 * kin
    sx = (1.0 - clamp(kin)) * card["slide"]
    h = bump(p, *card["focus"]) * kout

    cw, ch = CARD_W * grow, CARD_H * grow
    cy = CARD_Y0 + CARD_H / 2
    bx = cx + sx
    box = [bx - cw / 2, cy - ch / 2, bx + cw / 2, cy + ch / 2]

    if h > 0.01:
        halo = [box[0] - 4, box[1] - 4, box[2] + 4, box[3] + 4]
        c.rounded(halo, radius=CONFIG["radius"] + 4, width=2.0,
                  outline=veil(mix_color(SURFACE, PRIMARY, 0.16 * h), a))
    edge = veil(mix_color(BORDER, PRIMARY, 0.62 * h), a)
    c.rounded(box, radius=CONFIG["radius"], fill=veil(SURFACE, a),
              outline=edge, width=1.4 + 0.9 * h)

    # pill label
    pill_f = c.font(16.5, bold=True)
    pw = max(98.0, text_width(c, card["label"], pill_f, rtl=True) + 36.0)
    pcy = CARD_Y0 + 31
    pfill = veil(mix_color(SURFACE, PRIMARY, 0.16 + 0.08 * h), a)
    pout = veil(mix_color(SURFACE, PRIMARY, 0.40 + 0.30 * h), a)
    c.rounded([cx - pw / 2, pcy - 15, cx + pw / 2, pcy + 15], radius=15,
              fill=pfill, outline=pout, width=1.2)
    c.text((cx, pcy - 1), card["label"], pill_f, fill=veil(INK, a), rtl=True)

    # divider (the card-level alpha `a` handles the exit fade)
    kd = enter(p, card["t0"] + 0.55, card["t0"] + 0.95)
    if kd > 0.001:
        c.line([(cx - 84, DIV_Y), (cx - 84 + 168 * kd, DIV_Y)],
               fill=veil(mix_color(SURFACE, INK, 0.12), a), width=1.2)

    kw = enter(p, *card["tw"])
    kc = enter(p, *card["tc"], ease=ease_out_back)
    kf = enter(p, *card["tf"])
    kind = card["kind"]
    if kind == "orig":
        circuit_original(c, cx, kw, kc, t, a)
        if kf > 0.001:
            c.text((cx, FOOT_Y), "شبکه خطی دوپایهای", c.font(16.5, weight="medium"),
                   fill=veil(mix_color(SURFACE, SOFT, kf), a), rtl=True)
    elif kind == "thev":
        circuit_thevenin(c, cx, kw, kc, t, a)
        if kf > 0.001:
            draw_math(c, cx, FOOT_Y, EQ_VTH, 19, math_colors(kf, a), "center")
    else:
        circuit_norton(c, cx, kw, kc, t, a)
        if kf > 0.001:
            draw_math(c, cx, FOOT_Y, EQ_IN, 19, math_colors(kf, a), "center")


# ---- arrows, chip, caption -------------------------------------------------
def draw_arrow(c, x_tail, x_tip, k, vis=1.0):
    if k <= 0.001 or vis <= 0.001:
        return
    tip = lerp(x_tail, x_tip, k)
    c.arrow((x_tail, MID_Y), (tip, MID_Y), fill=veil(ACCENT, clamp(k) * vis),
            width=3.0, head=12.0)


def flow_dot(c, x_from, x_to, t, vis, period=1.9, offset=0.0):
    if vis <= 0.001:
        return
    ph = ((t / period) + offset) % 1.0
    e = ease_in_out_sine(ph)
    x = lerp(x_from, x_to, e)
    env = clamp(min(ph / 0.18, (1.0 - ph) / 0.18, 1.0))
    m = 1.0 if x_to > x_from else -1.0
    for trail, rr, aa in ((0.0, 4.0, 1.0), (5.5, 3.1, 0.55), (10.0, 2.3, 0.30)):
        c.circle(x - m * trail, MID_Y, rr, fill=veil(ACCENT, aa * env * vis))


def draw_chip(c, p, t):
    kin = enter(p, 2.72, 3.32, ease_out_back) * leave(p, 7.55, 8.10)
    if kin <= 0.001:
        return
    a = clamp(kin)
    h = bump(p, 6.75, 7.50) * leave(p, 7.55, 8.10)
    size = 21
    w1 = measure_math(c, EQ_REL1, size)
    w2 = measure_math(c, EQ_REL2, size)
    gap = 26.0
    content = w1 + gap * 2 + w2
    cw = content + 68.0
    cy = 472 + (1.0 - clamp(kin)) * 14
    box = [480 - cw / 2, cy - 23, 480 + cw / 2, cy + 23]
    fill = veil(CHIP_FILL, a)
    if h > 0.01:
        c.rounded([box[0] - 4, box[1] - 4, box[2] + 4, box[3] + 4], radius=27,
                  width=2.0,
                  outline=veil(mix_color(CHIP_FILL, PRIMARY, 0.16 * h), a))
    edge = mix_color(mix_color(CHIP_FILL, PRIMARY, 0.44), PRIMARY, 0.35 * h)
    c.rounded(box, radius=23, fill=fill, outline=veil(edge, a), width=1.6)

    x0 = 480 - content / 2
    cols = {key: mix_color(fill, MATH[key], a) for key in MATH}
    draw_math(c, x0, cy, EQ_REL1, size, cols, "left")
    c.circle(x0 + w1 + gap, cy, 2.6, fill=veil(PRIMARY, a))
    draw_math(c, x0 + w1 + gap * 2, cy, EQ_REL2, size, cols, "left")


# ---- the scene -------------------------------------------------------------
def scene(c: Canvas, p: float, t: float) -> None:
    if CONFIG["texture"]:
        c.texture_dots(mix_color(BG, INK, 0.05), spacing=34, radius=1.0,
                       color2=mix_color(BG, PRIMARY, 0.035))

    # header ------------------------------------------------------------
    out_head = leave(p, 7.95, 8.45)
    k_eye = enter(p, 0.05, 0.45) * out_head
    k_t = enter(p, 0.12, 0.60) * out_head
    k_s = enter(p, 0.32, 0.78) * out_head
    if k_eye > 0.001:
        w = 38 * k_eye
        c.rounded([W / 2 - w / 2, 37, W / 2 + w / 2, 40], radius=1.5,
                  fill=veil(PRIMARY, k_eye))
    if k_t > 0.001:
        c.text((W / 2, 67 + (1 - k_t) * 12), CONFIG["title"], c.font(36, bold=True),
               fill=veil(INK, k_t), rtl=True, spacing=10)
    if k_s > 0.001:
        c.text((W / 2, 100 + (1 - k_s) * 8), CONFIG["subtitle"],
               c.font(17, weight="regular"), fill=veil(SOFT, 0.95 * k_s),
               rtl=True, spacing=8)

    # cards -------------------------------------------------------------
    for card in CARDS:
        draw_card(c, card, p, t)

    # transformation arrows ----------------------------------------------
    out_arrows = leave(p, 7.74, 8.32)
    draw_arrow(c, 650, 604, enter(p, 1.16, 1.56) * out_arrows, out_arrows)
    draw_arrow(c, 354, 308, enter(p, 1.96, 2.36) * out_arrows, out_arrows)
    flow_dot(c, 648, 606, t, enter(p, 1.55, 1.95) * out_arrows, 1.9, 0.15)
    flow_dot(c, 352, 310, t, enter(p, 2.35, 2.75) * out_arrows, 1.9, 0.65)

    # bottom equation chip + caption -------------------------------------
    draw_chip(c, p, t)
    k_cap = enter(p, 3.18, 3.74) * leave(p, 7.60, 8.12)
    if k_cap > 0.001:
        c.text((W / 2, 518),
               "هر دو معادل از نظر رفتار در پایانههای a و b کاملاً یکساناند",
               c.font(16, weight="regular"), fill=veil(SOFT, 0.9 * k_cap),
               rtl=True)


# ---- entry points ----------------------------------------------------------
def _times(argv):
    out = []
    for arg in argv:
        try:
            out.append(float(arg))
        except ValueError:
            pass
    return out


def main():
    args = sys.argv[1:]
    if "--preview" in args:
        times = _times(args) or [0.6, 1.3, 2.0, 2.9, 3.8, 5.2, 8.0, 8.6]
        outdir = HERE / "preview"
        outdir.mkdir(exist_ok=True)
        for tm in times:
            c = Canvas(W, H, BG, scale=CONFIG["scale"])
            scene(c, (tm / D) % 1.0, tm)
            img = c.image.resize((W, H), Image.LANCZOS).convert("RGB")
            img.save(outdir / f"t{tm:04.1f}.png")
        print(f"[preview] {len(times)} frames -> {outdir}")
        return
    frames = render_frames(scene, *CONFIG["size"], fps=CONFIG["fps"],
                           duration=CONFIG["duration"], bg=CONFIG["bg"],
                           scale=CONFIG["scale"])
    save_gif(frames, CONFIG["out"], fps=CONFIG["fps"], colors=CONFIG["colors"])


if __name__ == "__main__":
    main()
