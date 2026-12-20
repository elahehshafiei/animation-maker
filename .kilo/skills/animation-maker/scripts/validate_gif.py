#!/usr/bin/env python3
"""validate_gif.py - lint a GIF against PowerPoint-friendly constraints.

usage: python validate_gif.py file.gif [more.gif ...]
exit code 1 when any WARN is raised, 2 on bad usage.

Note: Pillow merges identical consecutive frames when saving, so the stored frame
count can be lower than the rendered one, and `duration` may be one long hold frame.
Both are correct; this tool therefore measures fps from the smallest frame delay.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

LIMITS = dict(max_mb=8.0, max_frames=120, max_fps=25.0, max_edge=1600, min_edge=120)
SEAM_WARN = 25.0  # mean |first-last| per channel, 0-255


def analyse(path):
    path = Path(path)
    problems = []
    if not path.exists():
        print(f"[FAIL] {path} not found")
        return ["missing file"]

    with Image.open(path) as im:
        if im.format != "GIF":
            problems.append(f"format is {im.format}, not GIF")
        frames = getattr(im, "n_frames", 1)
        width, height = im.size
        delays = []
        colors = 0
        step = max(1, frames // 12)
        for i in range(frames):
            im.seek(i)
            delays.append(int(im.info.get("duration", 0) or 0))
            if i % step == 0:
                colors = max(colors, len(im.convert("P").getcolors(256) or []))
        loops = im.info.get("loop")
        im.seek(0)
        first = im.convert("RGB").copy()
        im.seek(frames - 1)
        last = im.convert("RGB").copy()

    seam = ImageStat.Stat(ImageChops.difference(first, last).convert("L")).mean[0]

    total = sum(delays)
    smallest = min(delays) if delays else 0
    fps = 1000.0 / smallest if smallest else 0.0
    size_mb = path.stat().st_size / (1024 * 1024)

    print(f"\n{path}")
    print(f"  canvas    {width}x{height}")
    print(f"  frames    {frames}  (identical frames merged by the encoder)")
    print(f"  duration  {total / 1000:.2f}s   (nominal fps ~{fps:.1f})")
    print(f"  colors    <= {colors}")
    print(f"  loop      {loops}")
    print(f"  file      {size_mb:.2f} MB")
    print(f"  delays    min={smallest}ms max={max(delays)}ms")
    print(f"  loop seam |first - last| = {seam:.1f}/255")

    if width % 2 or height % 2:
        problems.append("canvas is not even-pixel")
    if max(width, height) > LIMITS["max_edge"]:
        problems.append("canvas larger than 1600px; PowerPoint downscales it anyway")
    if min(width, height) < LIMITS["min_edge"]:
        problems.append("canvas very small; text will be unreadable on a projector")
    if fps > LIMITS["max_fps"]:
        problems.append(f"{fps:.1f} fps > 25; renderers clamp sub-20ms delays")
    if fps < 5:
        problems.append(f"{fps:.1f} fps reads as a slideshow, not motion")
    if frames > LIMITS["max_frames"]:
        problems.append(f"{frames} frames > {LIMITS['max_frames']}")
    if smallest < 20:
        problems.append(f"min delay {smallest}ms < 20ms; PowerPoint will slow it down")
    if size_mb > LIMITS["max_mb"]:
        problems.append(f"{size_mb:.1f} MB exceeds the {LIMITS['max_mb']} MB budget")
    if loops not in (0, None):
        problems.append("loop count is finite; PowerPoint loops forever regardless")
    if colors < 8:
        problems.append("extremely low color count; the scene may be nearly empty")
    if colors > 200:
        problems.append(f"{colors} colors; drop --colors to 128 for a smaller file")
    if seam > SEAM_WARN and loops in (0, None):
        problems.append(f"loop seam is visible (|first-last|={seam:.1f}); "
                        "make the last frame return to the first state")

    for p in problems:
        print(f"  WARN  {p}")
    if not problems:
        print("  OK    passes PowerPoint checks")
    return problems


def main(argv):
    paths = [Path(a) for a in argv[1:]]
    if not paths:
        print(__doc__)
        return 2
    bad = sum(len(analyse(p)) for p in paths)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
