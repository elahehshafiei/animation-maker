# PowerPoint GIF cheat sheet

## What PowerPoint does with an animated GIF

* `Insert > Pictures > This device` keeps the animation. Plays in Slide Show, Reading
  view, and (Microsoft 365) in Normal view. It animates even while editing on 365.
* It loops **forever**, with **no pause or replay control** on the slide.
* Animation is **lost** on PDF export and printing. Frame 1 must be meaningful alone.
* `Compress Pictures` and media-compression flows can replace the GIF with one frame.
  Tell the user never to run it on slides that contain animated GIFs.
* GIFs are embedded in the file. Ten 4 MB GIFs make a 40 MB deck.

## Numeric guidance

| Property | Safe range | Why |
|---|---|---|
| canvas | `960x540`, `800x600`, `640x360`, `720x720`, even px | matches slide area, no resampling blur |
| fps | 12-15, never > 25 | GIF delay unit is 10 ms; renderers clamp < 20 ms |
| duration | 2-6 s | must loop seamlessly |
| frames | 24-90 | size scales linearly with frames |
| colors | 64-128 (max 256) | flat design; gradients band |
| file size | <= 5 MB soft, 20 MB hard | embedded per slide |
| transparency | avoid (1-bit only) | jagged edges, white fringes |
| text | >= 28 px on 960x540 | projectors and quantization eat thin strokes |

## Seamless loops

1. Render `p` in `[0, 1)` — never emit a frame at `p == 1.0` (`render_frames` does this).
2. Ending state must equal starting state **by construction**.
3. For reveal/build animations use `phase(p, in..., out...)` so elements leave again.
4. For one-shot reveals pass `seamless=False` and end on a 0.5 s hold.

## Fonts and Persian/Arabic

* `python -c "from PIL import features; print(features.check('raqm'))"` → `True` means
  Pillow shapes RTL itself. `False` means `pip install arabic-reshaper python-bidi`.
* `Canvas.text(..., rtl=True)` handles both cases; never draw Persian without it or the
  letters come out disconnected and reversed.
* Vazirmatn ships with the skill (`assets/fonts/`, SIL OFL 1.1) and is the default for
  Latin, Persian and Arabic. Nothing to install; do not download fonts at build time.
* If a machine ever lacks the bundled files, `load_font` falls back to Segoe UI / Tahoma,
  which also cover Persian - the render still works, it just looks less consistent.
* Mixed Persian text + Latin numbers: keep numbers inside the same string; the shaper
  keeps them in logical order.

## Alternatives to GIF

| Want | Use |
|---|---|
| full color, long, smooth, audio-free | MP4 via `Insert > Video`, Playback: Automatically + Loop |
| vector-crisp and editable by the user | native PowerPoint shapes + Animations pane |
| web page only | WebP/APNG (both smaller than GIF) |

## Delivery checklist for the user message

1. `Insert > Pictures > This device > <file>.gif`, then start the slideshow.
2. Match the slide background color to `CONFIG["bg"]` (no visible rectangle).
3. Do not run `Compress Pictures`.
4. To change color/size/speed: edit `CONFIG` in the `.py` file and re-run it.
