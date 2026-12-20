"""motion.py - deterministic motion-graphics toolkit for slide-safe animated GIFs.

Import it from a scene script (never run it directly):

    import sys
    sys.path.insert(0, r"<skill-dir>/scripts")
    from motion import Canvas, render_frames, save_gif, seg, phase, load_font

Design goals: no randomness, no network, no downloaded fonts, identical output on every
run, and a GIF that PowerPoint plays without artifacts.

Scene code always works in DESIGN pixels (the size you see in CONFIG). Canvas applies
`scale` internally, so `scale=2` renders sharper without changing any coordinate.

Public API
----------
Canvas, load_font, render_frames, save_gif, report, to_mp4
clamp, lerp, seg, phase, pulse, keyframes, mix_color
ease_linear, ease_in_quad, ease_out_quad, ease_in_out_quad, ease_out_cubic,
ease_in_out_cubic, ease_in_out_sine, ease_in_back, ease_out_back,
ease_out_elastic, ease_out_bounce
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

__all__ = [
    "Canvas", "load_font", "render_frames", "save_gif", "report", "to_mp4",
    "clamp", "lerp", "seg", "phase", "pulse", "keyframes", "mix_color",
    "ease_linear", "ease_in_quad", "ease_out_quad", "ease_in_out_quad",
    "ease_out_cubic", "ease_in_out_cubic", "ease_in_out_sine", "ease_in_back",
    "ease_out_back", "ease_out_elastic", "ease_out_bounce",
    "HAS_RAQM", "shape_line",
]

try:
    from PIL import features

    HAS_RAQM = bool(features.check("raqm"))
except Exception:  # pragma: no cover - very old Pillow
    HAS_RAQM = False

_WARNED = set()
_texture_cache = {}


# --------------------------------------------------------------------------- math
def clamp(x, lo=0.0, hi=1.0):
    """Clamp to [lo, hi]."""
    return lo if x < lo else hi if x > hi else x


def lerp(a, b, t):
    """Linear interpolation."""
    return a + (b - a) * t


def seg(p, start, end, ease=None):
    """Normalized progress of `p` inside [start, end], optionally eased to [0,1].

    The workhorse of every scene:  k = seg(p, 0.2, 0.6, ease_out_cubic)
    """
    if end <= start:
        return 1.0 if p >= end else 0.0
    k = clamp((p - start) / (end - start))
    return ease(k) if ease else k


def phase(p, a_in=0.0, b_in=0.35, a_out=0.7, b_out=1.0, ease_in=None, ease_out=None):
    """Visibility envelope for seamless loops: 0 -> 1 (in) -> hold -> 1 -> 0 (out).

    Returns 0 at p == 0 and as p -> 1, so the loop point never jumps.
    """
    ease_in = ease_in or ease_out_cubic
    ease_out = ease_out or ease_in_out_cubic
    if p < a_in or p > b_out:
        return 0.0
    if p < b_in:
        return ease_in(clamp((p - a_in) / max(1e-9, b_in - a_in)))
    if p <= a_out:
        return 1.0
    return 1.0 - ease_out(clamp((p - a_out) / max(1e-9, b_out - a_out)))


def pulse(p, cycles=1.0):
    """Smooth 0 -> 1 -> 0 oscillation; `cycles` full cycles across the loop."""
    return (math.sin(p * cycles * 2 * math.pi - math.pi / 2) + 1) / 2


def ease_linear(t):
    return t


def ease_in_quad(t):
    return t * t


def ease_out_quad(t):
    return 1 - (1 - t) ** 2


def ease_in_out_quad(t):
    return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_in_out_cubic(t):
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_in_out_sine(t):
    return -(math.cos(math.pi * t) - 1) / 2


def ease_in_back(t, s=1.70158):
    c3 = s + 1
    return c3 * t ** 3 - s * t ** 2


def ease_out_back(t, s=1.70158):
    c3 = s + 1
    return 1 + c3 * (t - 1) ** 3 + s * (t - 1) ** 2


def ease_out_elastic(t, period=0.35):
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return 2 ** (-10 * t) * math.sin((t - period / 4) * (2 * math.pi) / period) + 1


def ease_out_bounce(t):
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1:
        return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def keyframes(p, keys, ease=None):
    """Interpolate across [(progress, value), ...] (progress ascending).

    `value` may be a scalar, an (r, g, b) color, or a tuple/list of numbers.
    """
    if not keys:
        raise ValueError("keyframes() needs at least one key")
    ease = ease or ease_in_out_cubic
    if p <= keys[0][0]:
        return keys[0][1]
    if p >= keys[-1][0]:
        return keys[-1][1]
    for (p0, v0), (p1, v1) in zip(keys, keys[1:]):
        if p0 <= p <= p1:
            if p1 == p0:
                return v1
            return _mix(v0, v1, ease((p - p0) / (p1 - p0)))
    return keys[-1][1]


def _mix(a, b, k):
    if isinstance(a, (int, float)):
        return a + (b - a) * k
    if isinstance(a, (list, tuple)):
        return type(a)(_mix(x, y, k) for x, y in zip(a, b))
    raise TypeError(f"cannot interpolate {type(a)!r}")


def mix_color(c1, c2, k):
    """Blend two colors, returning an RGBA tuple."""
    a, b = _rgba(c1), _rgba(c2)
    return tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(4))


# --------------------------------------------------------------------------- color
def _rgba(color):
    """Accept None, (r,g,b), (r,g,b,a), '#rgb', '#rrggbb', '#rrggbbaa'."""
    if color is None:
        return None
    if isinstance(color, (tuple, list)):
        if len(color) == 4:
            return tuple(int(v) for v in color)
        if len(color) == 3:
            return (*[int(v) for v in color], 255)
        if len(color) == 2 and isinstance(color[0], (tuple, list)):
            return (*_rgba(color[0])[:3], int(color[1]))
        raise ValueError(f"bad color {color!r}")
    s = str(color).strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) not in (6, 8):
        raise ValueError(f"bad color {color!r}")
    r, g, b = (int(s[i:i + 2], 16) for i in (0, 2, 4))
    a = int(s[6:8], 16) if len(s) == 8 else 255
    return (r, g, b, a)


def _i(v):
    return int(round(float(v)))


def gif_delay(fps):
    """Per-frame delay in ms, snapped to GIF's 10 ms grid (minimum 20 ms).

    GIF cannot express 83.3 ms, so 12 fps really becomes 80 ms (12.5 fps). Rendering
    with this snapped value keeps the *total* duration honest.
    """
    return max(20, int(round(1000.0 / max(1e-6, float(fps)) / 10.0)) * 10)


# --------------------------------------------------------------------------- fonts
# The skill ships Vazirmatn (SIL OFL 1.1) next to the scripts so Persian and Latin
# render identically on every machine, with no font installation step.
# Licence: assets/fonts/OFL.txt - it must stay with the fonts when redistributing.
_FONT_ROOT = Path(__file__).resolve().parent.parent / "assets" / "fonts"

_BUNDLED = {
    "regular": "Vazirmatn-Regular.ttf",
    "medium": "Vazirmatn-Medium.ttf",
    "bold": "Vazirmatn-Bold.ttf",
}

_FONT_DIRS = ["C:/Windows/Fonts", "/System/Library/Fonts", "/usr/share/fonts/truetype"]

_REGULAR = ["segoeui.ttf", "tahoma.ttf", "arial.ttf", "DejaVuSans.ttf",
            "LiberationSans-Regular.ttf"]
_BOLD = ["segoeuib.ttf", "tahomabd.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf",
         "LiberationSans-Bold.ttf"]


@lru_cache(maxsize=256)
def _truetype(path, size):
    """Font objects are stateless for drawing, so sharing them is safe and fast."""
    return ImageFont.truetype(str(path), int(size))


@lru_cache(maxsize=8)
def _bundled_font(weight):
    for name in (_BUNDLED.get(weight, ""), _BUNDLED["regular"]):
        candidate = _FONT_ROOT / name if name else None
        if candidate and candidate.is_file():
            return str(candidate)
    return ""


def load_font(path=None, size=32, bold=False, weight=None):
    """Resolve a font: explicit path, then bundled Vazirmatn, then a system face.

    weight: "regular" | "medium" | "bold". Defaults to medium (better legibility for
    slide graphics at 20-30 px) or bold when bold=True.
    Vazirmatn covers Latin, Persian and Arabic, so one family serves both scripts.
    """
    size = max(1, int(round(size)))
    if weight not in _BUNDLED:
        weight = "bold" if bold else "medium"

    candidates = []
    if path:
        candidates.append(str(path))
    bundled = _bundled_font(weight)
    if bundled:
        candidates.append(bundled)
    for name in (_BOLD if bold else _REGULAR):
        for directory in _FONT_DIRS:
            candidates.append(f"{directory}/{name}")

    for candidate in candidates:
        try:
            if candidate and Path(candidate).is_file():
                return _truetype(candidate, size)
        except OSError:
            continue

    if not bundled and "font" not in _WARNED:
        _WARNED.add("font")
        print(f"[motion] WARNING: bundled Vazirmatn not found in {_FONT_ROOT}; "
              "falling back to a system font.", file=sys.stderr)

    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def _has_rtl(text):
    for ch in str(text):
        o = ord(ch)
        if 0x0590 <= o <= 0x08FF or 0xFB50 <= o <= 0xFEFF:
            return True
    return False


def shape_line(text, rtl=None):
    """Reshape + reorder Persian/Arabic when Pillow has no libraqm.

    With libraqm, text passes through untouched and Canvas.text() uses direction='rtl'.
    Without it, arabic-reshaper + python-bidi produce visual-order text that draws
    correctly left-to-right.
    """
    text = "" if text is None else str(text)
    if not text or HAS_RAQM:
        return text
    if rtl is False or (rtl is None and not _has_rtl(text)):
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
    except ImportError:
        if "rtl" not in _WARNED:
            _WARNED.add("rtl")
            print("[motion] WARNING: Persian/Arabic text needs libraqm or "
                  "`pip install arabic-reshaper python-bidi`.", file=sys.stderr)
        return text
    return get_display(arabic_reshaper.reshape(text))


# --------------------------------------------------------------------------- canvas
class Canvas:
    """Declarative drawing surface in DESIGN pixels with an internal render scale.

    scene(c, p, t) draws with design coordinates (e.g. 960x540) and never worries
    about supersampling: `Canvas(width, height, bg, scale=2)` doubles the pixel grid
    and `render_frames` downsamples with LANCZOS.
    """

    def __init__(self, width, height, bg="#FFFFFF", scale=1):
        self.width = int(width)
        self.height = int(height)
        self.scale = max(1, int(scale))
        self.image = Image.new("RGBA",
                               (self.width * self.scale, self.height * self.scale),
                               _rgba(bg) or (255, 255, 255, 255))
        self.draw = ImageDraw.Draw(self.image, "RGBA")

    # -- scale helpers ------------------------------------------------------
    def s(self, v):
        """Scale a design-space length to pixels."""
        return float(v) * self.scale

    def sx(self, box):
        """Scale a design-space box [x0, y0, x1, y1] to pixels."""
        return [_i(v * self.scale) for v in box]

    def _w(self, v):
        return max(1, int(round(float(v) * self.scale)))

    def font(self, size, bold=False, path=None, weight=None):
        """A font sized in DESIGN pixels (scaled automatically).

        weight: "regular" | "medium" | "bold" (defaults to medium / bold).
        """
        return load_font(path, int(round(float(size) * self.scale)), bold,
                         weight=weight)

    # -- background ---------------------------------------------------------
    def fill(self, color):
        self.draw.rectangle([0, 0, self.image.width, self.image.height], fill=_rgba(color))

    def gradient(self, top, bottom, vertical=True):
        """1-px strip gradient; keep the two colors close to avoid GIF banding."""
        a, b = _rgba(top), _rgba(bottom)
        steps = self.image.height if vertical else self.image.width
        for i in range(steps):
            k = i / max(1, steps - 1)
            color = tuple(round(a[j] + (b[j] - a[j]) * k) for j in range(4))
            if vertical:
                self.draw.line([(0, i), (self.image.width, i)], fill=color)
            else:
                self.draw.line([(i, 0), (i, self.image.height)], fill=color)

    # -- primitives ---------------------------------------------------------
    def rect(self, box, fill=None, outline=None, width=1):
        self.draw.rectangle(self.sx(box), fill=_rgba(fill), outline=_rgba(outline),
                            width=self._w(width))

    def rounded(self, box, radius=12, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = [_i(v * self.scale) for v in box]
        if x1 <= x0 or y1 <= y0:
            return
        r = max(0, min(_i(radius * self.scale), (x1 - x0) // 2, (y1 - y0) // 2))
        self.draw.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=_rgba(fill),
                                    outline=_rgba(outline), width=self._w(width))

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        r = float(r)
        if r <= 0:
            return
        x, y, rr = self.s(cx), self.s(cy), self.s(r)
        self.draw.ellipse([x - rr, y - rr, x + rr, y + rr], fill=_rgba(fill),
                          outline=_rgba(outline), width=self._w(width))

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.draw.ellipse(self.sx(box), fill=_rgba(fill), outline=_rgba(outline),
                          width=self._w(width))

    def line(self, points, fill="#000", width=2):
        pts = [(self.s(x), self.s(y)) for x, y in points]
        if len(pts) < 2:
            return
        self.draw.line(pts, fill=_rgba(fill), width=self._w(width), joint="curve")

    def polygon(self, points, fill=None, outline=None, width=1):
        self.draw.polygon([(self.s(x), self.s(y)) for x, y in points], fill=_rgba(fill),
                          outline=_rgba(outline), width=self._w(width))

    def arrow(self, p0, p1, fill="#000", width=3, head=14):
        """Straight arrow: shaft plus a filled triangular head."""
        x0, y0 = self.s(p0[0]), self.s(p0[1])
        x1, y1 = self.s(p1[0]), self.s(p1[1])
        head = self.s(head)
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length < 1:
            return
        ux, uy = dx / length, dy / length
        bx, by = x1 - ux * head, y1 - uy * head
        self.draw.line([(x0, y0), (bx, by)], fill=_rgba(fill), width=self._w(width),
                       joint="curve")
        px, py = -uy, ux
        self.draw.polygon([(x1, y1),
                           (bx + px * head * 0.55, by + py * head * 0.55),
                           (bx - px * head * 0.55, by - py * head * 0.55)],
                          fill=_rgba(fill))

    def arc(self, cx, cy, r, start, end, fill="#000", width=3):
        if r <= 0:
            return
        x, y, rr = self.s(cx), self.s(cy), self.s(r)
        self.draw.arc([x - rr, y - rr, x + rr, y + rr], start=start, end=end,
                      fill=_rgba(fill), width=self._w(width))

    # -- composites ---------------------------------------------------------
    def shadow(self, box, radius=14, offset=(0, 8), blur=12, color=(15, 23, 42, 60)):
        """Soft drop shadow behind a rounded rectangle.

        The blur runs on a layer only as large as the shape plus its falloff (not the
        whole canvas), which is what makes shadowed scenes render in seconds.
        """
        x0, y0, x1, y1 = [float(v) * self.scale for v in box]
        if x1 <= x0 or y1 <= y0:
            return
        dx, dy = float(offset[0]) * self.scale, float(offset[1]) * self.scale
        sigma = max(0.0, float(blur) * self.scale / 2.0)
        pad = sigma * 3.0 + 2.0

        left = math.floor(min(x0 + dx, x0) - pad)
        top = math.floor(min(y0 + dy, y0) - pad)
        right = math.ceil(max(x1 + dx, x1) + pad)
        bottom = math.ceil(max(y1 + dy, y1) + pad)
        width, height = right - left, bottom - top
        if width <= 0 or height <= 0:
            return

        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        radius = min(float(radius) * self.scale,
                     (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        draw.rounded_rectangle([x0 + dx - left, y0 + dy - top,
                                x1 + dx - left, y1 + dy - top],
                               radius=max(0, int(radius)), fill=_rgba(color))
        if sigma >= 0.5:
            layer = layer.filter(ImageFilter.GaussianBlur(sigma))

        dest_x, dest_y = int(left), int(top)
        crop_x = -dest_x if dest_x < 0 else 0
        crop_y = -dest_y if dest_y < 0 else 0
        dest_x, dest_y = max(0, dest_x), max(0, dest_y)
        src_w = min(layer.width - crop_x, self.image.width - dest_x)
        src_h = min(layer.height - crop_y, self.image.height - dest_y)
        if src_w <= 0 or src_h <= 0:
            return
        if (crop_x, crop_y) != (0, 0) or (src_w, src_h) != layer.size:
            layer = layer.crop((crop_x, crop_y, crop_x + src_w, crop_y + src_h))
        self.image.alpha_composite(layer, (dest_x, dest_y))

    def texture_dots(self, color, spacing=28, radius=1.2, color2=None):
        """Faint dot grid for background depth (cached, one composite per frame).

        `color2` alternates the dot color, which reads as a subtle offset pattern.
        """
        spacing_px = max(4, _i(spacing * self.scale))
        radius_px = max(1, _i(radius * self.scale))
        key = (self.image.size, spacing_px, radius_px, _rgba(color), _rgba(color2))
        layer = _texture_cache.get(key)
        if layer is None:
            layer = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(layer)
            fill_a, fill_b = _rgba(color), _rgba(color2) or _rgba(color)
            row = 0
            for y in range(spacing_px // 2, self.image.height, spacing_px):
                offset = spacing_px // 2 if row % 2 else 0
                for x in range(spacing_px // 2 + offset, self.image.width, spacing_px):
                    draw.ellipse([x - radius_px, y - radius_px,
                                  x + radius_px, y + radius_px],
                                 fill=fill_b if row % 2 else fill_a)
                row += 1
            layer = layer.filter(ImageFilter.GaussianBlur(radius_px / 2))
            if len(_texture_cache) >= 4:
                _texture_cache.clear()
            _texture_cache[key] = layer
        self.image.alpha_composite(layer)

    def bar(self, box, p, radius=10, fill="#38BDF8", vertical=True, ease=None):
        """Grow a bar from its baseline by progress `p` in [0, 1]."""
        k = clamp(ease(clamp(p)) if ease else clamp(p))
        if k <= 0:
            return
        x0, y0, x1, y1 = [float(v) for v in box]
        if vertical:
            y0 = lerp(y1, y0, k)
        else:
            x1 = lerp(x0, x1, k)
        self.rounded([x0, y0, x1, y1], radius=radius, fill=fill)

    def progress_ring(self, cx, cy, r, p, width=8, color="#38BDF8", track=None,
                      start=-90):
        """Arc from `start` degrees clockwise; p in [0,1]. Also works as a spinner."""
        if track:
            self.circle(cx, cy, r, outline=track, width=width)
        k = clamp(p)
        if k <= 0:
            return
        self.arc(cx, cy, r, start, start + 360 * k, fill=color, width=width)

    def paste(self, img, xy, alpha=1.0, anchor="lt"):
        """Composite an RGBA image (logo, icon, screenshot); `xy` is in design pixels.

        The pasted image keeps its own pixel size, so pre-resize assets yourself.
        """
        img = img.convert("RGBA")
        if alpha < 1.0:
            img.putalpha(img.getchannel("A").point(lambda v: int(v * clamp(alpha))))
        x, y = _i(xy[0] * self.scale), _i(xy[1] * self.scale)
        if anchor == "center":
            x -= img.width // 2
            y -= img.height // 2
        elif anchor == "rt":
            x -= img.width
        elif anchor == "lb":
            y -= img.height
        elif anchor == "rb":
            x -= img.width
            y -= img.height
        layer = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        layer.paste(img, (x, y), img)
        self.image.alpha_composite(layer)

    # -- text ---------------------------------------------------------------
    def text(self, xy, text, font, fill="#111827", anchor="mm", rtl=None,
             wrap=None, spacing=6, align="center", stroke=0, stroke_fill=None):
        """Draw text (design-space font sizes, correct Persian/Arabic shaping)."""
        raw = "" if text is None else str(text)
        if wrap:
            lines = _wrap(self.draw, raw, font, self.s(wrap))
        else:
            lines = raw.split("\n")
        lines = [shape_line(line, rtl) for line in lines]
        direction = "rtl" if (HAS_RAQM and (rtl or _has_rtl(raw))) else None
        self.draw.multiline_text((self.s(xy[0]), self.s(xy[1])), "\n".join(lines),
                                 font=font, fill=_rgba(fill), anchor=anchor,
                                 spacing=_i(spacing * self.scale), align=align,
                                 direction=direction,
                                 stroke_width=_i(stroke * self.scale),
                                 stroke_fill=_rgba(stroke_fill))


def _wrap(draw, text, font, max_width):
    lines = []
    for raw_line in str(text).split("\n"):
        words = raw_line.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            probe = f"{current} {word}"
            if draw.textlength(probe, font=font) <= max_width:
                current = probe
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


# --------------------------------------------------------------------------- render
def render_frames(scene, width, height, fps=12, duration=4.0, bg="#FFFFFF",
                  scale=2, seamless=True, progress=None):
    """Call scene(canvas, p, t) once per frame and return the frames.

    p wraps in [0, 1) when seamless=True (no duplicated first/last frame).
    scale>1 supersamples: crisp edges, same design coordinates.
    `progress`, if given, receives (i, n) so long renders can report progress.
    """
    n = max(1, int(round(duration * 1000.0 / gif_delay(fps))))
    frames = []
    for i in range(n):
        p = (i / n) if seamless else (i / (n - 1) if n > 1 else 0.0)
        canvas = Canvas(int(width), int(height), bg, scale=scale)
        scene(canvas, p, i / fps)
        img = canvas.image
        if scale != 1:
            img = img.resize((int(width), int(height)), Image.LANCZOS)
        frames.append(img)
        if progress and (i % 10 == 0 or i == n - 1):
            progress(i, n)
    return frames


# --------------------------------------------------------------------------- export
def save_gif(frames, path, fps=12, loop=0, colors=128, dither="floyd",
             optimize=True):
    """Quantize with one global palette (no per-frame color popping) and write the GIF.

    Alpha is flattened onto the frame's own background, because GIF transparency is
    1-bit and produces hard, ugly edges. Bake the slide background color instead.
    """
    if not frames:
        raise ValueError("save_gif() got no frames")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    rgb = [f.convert("RGB") for f in frames]
    delay = gif_delay(fps)

    step = max(1, len(rgb) // 24)
    sample = rgb[::step][:24]
    strip = Image.new("RGB", (rgb[0].width, rgb[0].height * len(sample)))
    for i, frame in enumerate(sample):
        strip.paste(frame, (0, i * frame.height))
    palette = strip.quantize(colors=max(8, min(255, int(colors))),
                             method=Image.Quantize.MEDIANCUT,
                             dither=Image.Dither.NONE)

    use_dither = Image.Dither.FLOYDSTEINBERG if dither == "floyd" else Image.Dither.NONE
    quant = [frame.quantize(palette=palette, dither=use_dither) for frame in rgb]

    quant[0].save(path, format="GIF", save_all=True, append_images=quant[1:],
                  duration=delay, loop=int(loop), optimize=bool(optimize))
    return report(path)


def report(path, **extra):
    """Print and return health metrics for a GIF, with PowerPoint-oriented warnings."""
    path = Path(path)
    with Image.open(path) as im:
        frames = getattr(im, "n_frames", 1)
        delays = []
        richest = 0
        for i in range(frames):
            im.seek(i)
            delays.append(int(im.info.get("duration", 0) or 0))
            if i % max(1, frames // 12) == 0:
                richest = max(richest, len(im.convert("P").getcolors(256) or []))
        width, height = im.size
        loops = im.info.get("loop")

    total = sum(delays)
    nominal = 1000.0 / min(delays) if delays and min(delays) else 0.0
    size_mb = path.stat().st_size / (1024 * 1024)

    warn = []
    if width % 2 or height % 2:
        warn.append("odd canvas size; use even pixels")
    if nominal > 25:
        warn.append(f"{nominal:.1f} fps > 25; GIF timing will drift")
    if nominal < 5:
        warn.append(f"{nominal:.1f} fps < 5; motion will look like a slideshow")
    if size_mb > 8:
        warn.append(f"{size_mb:.1f} MB is heavy for a slide deck")
    if frames > 120:
        warn.append(f"{frames} frames; shorten the loop or lower fps")
    if loops not in (0, None):
        warn.append("loop != 0; PowerPoint loops forever anyway - keep loop=0")

    info = dict(path=str(path), width=width, height=height, frames=frames,
                fps=round(nominal, 1), duration_ms=total, colors=richest,
                size_mb=round(size_mb, 3), warnings=warn, **extra)
    print(f"[gif] {path.name}: {width}x{height}  {frames}f  {nominal:.0f}fps  "
          f"{total / 1000:.2f}s  <={richest} colors  {size_mb:.2f}MB")
    for w in warn:
        print(f"[gif] WARN: {w}")
    return info


def to_mp4(gif_path, mp4_path, fps=25, crf=18, scale_width=None):
    """Optional higher-quality deliverable for PowerPoint's Insert > Video."""
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg not found on PATH; keep the GIF or install ffmpeg")
    vf = f"fps={int(fps)},scale=trunc(iw/2)*2:trunc(ih/2)*2"
    if scale_width:
        vf += f",scale={int(scale_width)}:-2"
    subprocess.run([exe, "-y", "-i", str(gif_path), "-vf", vf,
                    "-pix_fmt", "yuv420p", "-crf", str(crf), str(mp4_path)], check=True)
    return mp4_path


if __name__ == "__main__":
    print(__doc__)
    print(f"libraqm available: {HAS_RAQM}")
