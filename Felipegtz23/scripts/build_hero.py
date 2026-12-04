#!/usr/bin/env python3
"""hero → profile.gif (1280x720, loop de 6 s)."""
import math
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as b  # noqa: E402

W, H, FPS, LOOP = 1280, 720, 10, 6.0
OUT_W = 960                          # se muestra a ~830 px en GitHub
N = int(FPS * LOOP)

BLOBS = [
    b.Blob(650, 300, 235, seed=3, wobble=0.075, hue=0.12, light=-1.0),
    b.Blob(330, 800, 250, seed=11, wobble=0.07, hue=0.70, light=-1.9),
    b.Blob(1300, 330, 125, seed=7, wobble=0.065, hue=0.55, light=-2.6),
]


def ui_layer():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # navegación
    b.pill(d, (36, 26, 214, 68), fill=b.PILL + (235,))
    d.ellipse((52, 39, 68, 55), fill=b.ORANGE)
    d.ellipse((58, 39, 74, 55), outline=b.BLUE, width=2)
    b.text(d, 86, 53, "Felipegtz23", b.font(16, 500), b.WHITE)
    b.pill(d, (404, 26, 876, 68), fill=b.PILL + (235,))
    for x, s in zip((463, 581, 699, 817), ("Profile", "Stack", "Signals", "Connect")):
        b.text(d, x, 53, s, b.font(15, 400), b.WHITE, align="center")
    b.pill(d, (1046, 26, 1244, 68), fill=b.WHITE)
    b.text(d, 1145, 53, "Software Engineer", b.font(15, 500), (10, 10, 10), align="center")

    # titular
    hf = b.font(186, 400)
    b.text(d, 60, 290, "Andres", hf, b.WHITE, -4)
    b.text(d, 1236, 482, "Gutierrez", hf, b.WHITE, -4, align="right")

    # párrafo
    pf = b.font(18, 400)
    for i, s in enumerate(("Building at Nodoland. Strongest in", "Frontend, System Design and UI/UX,",
                           "going deeper into Backend", "and Cloud.")):
        b.text(d, 66, 352 + i * 25, s, pf, (205, 205, 203))

    # cifras con líneas guía
    nf, cf = b.font(46, 400), b.font(14, 400)
    b.text(d, 1080, 160, "+8", nf, b.WHITE, align="center")
    b.text(d, 1080, 182, "Technologies In Stack", cf, b.GREY, align="center")
    d.line((1000, 166, 930, 206), fill=(120, 120, 120))

    b.text(d, 130, 556, "B1", nf, b.WHITE, align="center")
    b.text(d, 130, 578, "English, Improving", cf, b.GREY, align="center")
    d.line((196, 545, 288, 528), fill=(120, 120, 120))

    b.text(d, 1100, 600, "UTC−5", nf, b.WHITE, align="center")
    b.text(d, 1100, 622, "Colombia", cf, b.GREY, align="center")
    d.line((1100, 548, 1072, 500), fill=(120, 120, 120))

    # píldora de estado (la píldora naranja se dibuja por frame)
    b.pill(d, (470, 618, 810, 668), fill=(20, 20, 20, 235))
    b.text(d, 494, 649, "Building Systems", b.font(16, 400), b.WHITE)
    return lay


def status_pill(p):
    """Píldora naranja con un reflejo que la recorre una vez por loop."""
    x0, y0, x1, y1 = 676, 624, 804, 662
    w, h = x1 - x0, y1 - y0
    xs = np.linspace(0, 1, w)[None, :, None]
    base = np.array(b.PEACH, np.float32) * (1 - xs) + np.array(b.ORANGE, np.float32) * xs
    sx = -0.4 + 1.8 * ((p * 1.0) % 1.0)
    shine = np.exp(-((xs - sx) / 0.12) ** 2) * 60
    arr = np.clip(base + shine, 0, 255).repeat(h, axis=0).astype(np.uint8)
    img = Image.fromarray(arr, "RGB").convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=h / 2, fill=255)
    img.putalpha(mask)
    ImageDraw.Draw(img).text((w / 2, h / 2 + 6), "Learning", font=b.font(16, 500), fill=(20, 10, 6), anchor="ms")
    return img, (x0, y0)


def main(out):
    ui = ui_layer()
    tmp = tempfile.mkdtemp(prefix="hero_")
    for i in range(N):
        p = i / N
        acc = np.zeros((H, W, 3), np.float32)
        for bl in BLOBS:
            bl.render(acc, p)
        frame = b.overlay(b.to_image(acc), ui)
        pimg, pos = status_pill(p)
        frame = frame.convert("RGBA")
        frame.alpha_composite(pimg, pos)
        frame.convert("RGB").save(os.path.join(tmp, f"f{i:04d}.png"))
    size = b.encode_gif(tmp, N, FPS, out, width=OUT_W)
    print(f"{out}: {OUT_W}x{OUT_W * H // W}, {N} frames @ {FPS} fps, {LOOP}s, {size // 1024} KB  (frames: {tmp})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "profile.gif"))
