#!/usr/bin/env python3
"""new_scene.py - scaffold a renderable scene script from a preset.

Creates  <out-dir>/<slug>/<slug>.py  and renders  <out-dir>/<slug>/<slug>.gif.

Examples
--------
python new_scene.py --name "product intro" --title "معرفی محصول" \
    --labels "سرعت,امنیت,دقت" --style corporate --primary "#2563EB"

python new_scene.py --name pricing --title "Three plans" \
    --subtitle "pick one" --labels "Basic,Pro,Team" --style dark-tech

The generated file starts with a CONFIG block; edit it and re-run the file.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
TEMPLATE = SKILL_DIR / "templates" / "scene_cards.py"

# Kept in code (not JSON) so the skill has a single source of truth.
# Documented for humans in references/style-presets.md
PRESETS = {
    "minimal": {"bg": "#FFFFFF", "surface": "#F4F4F5", "ink": "#18181B",
                "primary": "#18181B", "accent": "#6366F1", "radius": 8,
                "shadow": False},
    "corporate": {"bg": "#F8FAFC", "surface": "#FFFFFF", "ink": "#0F172A",
                  "primary": "#2563EB", "accent": "#0EA5E9", "radius": 16,
                  "shadow": True},
    "dark-tech": {"bg": "#0B1220", "surface": "#111C33", "ink": "#E2E8F0",
                  "primary": "#38BDF8", "accent": "#22D3EE", "radius": 18,
                  "shadow": False},
    "playful": {"bg": "#FFF7ED", "surface": "#FFFFFF", "ink": "#431407",
                "primary": "#F97316", "accent": "#8B5CF6", "radius": 26,
                "shadow": True},
    "editorial": {"bg": "#0F0F0F", "surface": "#1A1A1A", "ink": "#F5F5F5",
                  "primary": "#F5F5F5", "accent": "#FACC15", "radius": 4,
                  "shadow": False},
}


def has_rtl(text):
    return any(
        0x0590 <= ord(ch) <= 0x08FF or 0xFB50 <= ord(ch) <= 0xFEFF
        for ch in str(text or "")
    )


def load_preset(name):
    if name not in PRESETS:
        print(f"[new_scene] unknown style {name!r}; using 'corporate'. "
              f"known: {', '.join(PRESETS)}", file=sys.stderr)
        name = "corporate"
    return dict(PRESETS[name])


def slugify(name):
    """ASCII-safe slug; non-Latin names fall back to a stable short hash."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    if slug:
        return slug[:40]
    import hashlib
    digest = hashlib.sha1(str(name).encode("utf-8")).hexdigest()[:6]
    return f"animation-{digest}"


def py_labels(labels):
    return "[" + ", ".join(repr(item) for item in labels) + "]"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Scaffold a scene script and render it.")
    ap.add_argument("--name", required=True, help="short name, used for the folder/file")
    ap.add_argument("--title", default="", help="headline text")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--labels", default="", help="comma separated card labels")
    ap.add_argument("--style", default="corporate",
                    help="built-in preset: minimal, corporate, dark-tech, playful, editorial")
    ap.add_argument("--bg")
    ap.add_argument("--surface")
    ap.add_argument("--ink")
    ap.add_argument("--primary")
    ap.add_argument("--accent")
    ap.add_argument("--size", default="960x540", help="WIDTHxHEIGHT, even pixels")
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--duration", type=float, default=4.0)
    ap.add_argument("--colors", type=int, default=128)
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--radius", type=int)
    ap.add_argument("--no-shadow", action="store_true")
    ap.add_argument("--no-texture", action="store_true",
                    help="drop the faint dot grid in the background")
    ap.add_argument("--ltr", action="store_true", help="force left-to-right text")
    ap.add_argument("--out-dir", default="animations")
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args(argv)

    if not TEMPLATE.exists():
        print(f"[new_scene] template missing: {TEMPLATE}", file=sys.stderr)
        return 2

    try:
        width, height = (int(v) for v in args.size.lower().split("x"))
    except ValueError:
        print("[new_scene] --size must look like 960x540", file=sys.stderr)
        return 2
    width -= width % 2
    height -= height % 2

    preset = load_preset(args.style)
    labels = [part.strip() for part in args.labels.split(",") if part.strip()]
    title = args.title or args.name.replace("-", " ").title()
    rtl = (not args.ltr) and (has_rtl(title) or any(has_rtl(l) for l in labels))

    slug = slugify(args.name)
    out_dir = Path(args.out_dir).resolve() / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    scene_path = out_dir / f"{slug}.py"
    gif_path = out_dir / f"{slug}.gif"

    replacements = {
        "size": f"({width}, {height})",
        "fps": str(int(args.fps)),
        "duration": str(float(args.duration)),
        "scale": str(int(args.scale)),
        "colors": str(int(args.colors)),
        "bg": repr(args.bg or preset["bg"]),
        "surface": repr(args.surface or preset["surface"]),
        "ink": repr(args.ink or preset["ink"]),
        "primary": repr(args.primary or preset["primary"]),
        "accent": repr(args.accent or preset["accent"]),
        "radius": str(args.radius if args.radius is not None else preset["radius"]),
        "shadow": "False" if (args.no_shadow or not preset["shadow"]) else "True",
        "texture": "False" if args.no_texture else "True",
        "rtl": "True" if rtl else "False",
        "title": repr(title),
        "subtitle": repr(args.subtitle),
        "labels": py_labels(labels),
        "out": f'str(HERE / "{slug}.gif")',
    }

    text = TEMPLATE.read_text(encoding="utf-8")
    for key, literal in replacements.items():
        # replace the value but keep the trailing "# comment" from the template
        pattern = re.compile(rf'^([ \t]*"{re.escape(key)}":\s*)[^\n]*?(?=(\s{{2,}}#)|$)',
                             re.MULTILINE)
        text, hits = re.subn(pattern, lambda m, lit=literal: m.group(1) + lit + ",",
                             text, count=1)
        if not hits:
            print(f"[new_scene] WARNING: no CONFIG key {key!r} in the template",
                  file=sys.stderr)

    scripts_line = f'SKILL_SCRIPTS = r"{HERE}"'
    text, hits = re.subn(r"^SKILL_SCRIPTS = .*$", lambda _m: scripts_line, text,
                         count=1, flags=re.MULTILINE)
    if not hits:
        print("[new_scene] WARNING: SKILL_SCRIPTS line not found in the template",
              file=sys.stderr)
    scene_path.write_text(text, encoding="utf-8")

    print(f"[new_scene] wrote {scene_path}")
    if args.no_render:
        print(f"[new_scene] next: python \"{scene_path}\"")
        return 0

    result = subprocess.run([sys.executable, str(scene_path)], cwd=str(out_dir))
    if result.returncode != 0:
        print("[new_scene] render failed", file=sys.stderr)
        return result.returncode

    print(f"[new_scene] gif   {gif_path}")
    print(f"[new_scene] tweak CONFIG in {scene_path} and re-run to iterate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
