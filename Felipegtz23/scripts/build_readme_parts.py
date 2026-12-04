#!/usr/bin/env python3
"""
Piezas del README en identidad v4, con las proporciones que el README ya usa:

  title-stack.gif · title-signals.gif · title-connect.gif   900x60 (width="100%")
  badges-tools.gif                                          height="34"
  badge-instagram.gif · badge-gmail.gif                     height="34"

Se renderizan al doble de tamaño (pantallas retina) y todas hacen loop perfecto de 6 s.
Uso:  python3 scripts/build_readme_parts.py [carpeta_salida]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as b  # noqa: E402
from build_sections import arrow, compose, glow, rounded_mask, run  # noqa: E402


# ───────── títulos finos (900x60 → render 1800x120) ─────────
def title(out, name, word, figure, caption, blob_kw):
    W, H = 1800, 120
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    b.text(d, 44, 88, word, b.font(76, 400), b.WHITE, -1.5)
    fx = 1300
    b.text(d, fx, 64, figure, b.font(40, 400), b.WHITE, align="center")
    b.text(d, fx, 90, caption, b.font(17, 400), b.GREY, align="center")
    d.line((fx - 110, 58, fx - 210, 78), fill=(120, 120, 120), width=2)
    blob = b.Blob(**blob_kw)

    def frame(p):
        acc = np.zeros((H, W, 3), np.float32)
        blob.render(acc, p, scale=1.0)
        return compose(acc, lay)
    run(name, (W, H), frame, out, width=1200, colors=160)


# ───────── herramientas en píldoras (alto 34 → render 68) ─────────
def tools(out):
    items = ["Git", "GitHub", "Adobe", "Notion"]
    H, ph, gap, pad = 68, 60, 12, 30
    f = b.font(24, 500)
    widths = [f.getlength(s) + 2 * pad for s in items]
    W = int(sum(widths) + gap * (len(items) - 1) + 8)
    xs, x = [], 4
    for w in widths:
        xs.append(x)
        x += w + gap
    y0 = (H - ph) / 2
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for s, x0, w in zip(items, xs, widths):
        b.text(d, x0 + w / 2, y0 + ph / 2 + 9, s, f, b.WHITE, align="center")
    masks = [rounded_mask((W, H), (x0, y0, x0 + w, y0 + ph), ph / 2) for x0, w in zip(xs, widths)]
    base = np.array((22, 22, 22), np.float32) / 255
    n = len(items)

    def frame(p):
        acc = np.zeros((H, W, 3), np.float32)
        for i, (x0, w) in enumerate(zip(xs, widths)):
            dist = min(abs(p - i / n), 1 - abs(p - i / n)) * n
            a = math.exp(-(dist / 0.55) ** 2)
            tile = np.zeros_like(acc) + base
            if a > 0.01:
                glow(tile, x0 + w * 0.25, y0 + ph + 6, w * 0.45, ph * 0.5, (255, 96, 40), 0.6 * a)
                glow(tile, x0 + w * 0.80, y0 + ph + 4, w * 0.40, ph * 0.45, (90, 100, 255), 0.6 * a)
            acc = acc * (1 - masks[i]) + tile * masks[i]
        return compose(acc, lay)
    run("badges-tools", (W, H), frame, out, colors=128, alpha=np.clip(sum(masks), 0, 1))


# ───────── botones de contacto (alto 34 → render 68) ─────────
def button(out, name, label, filled):
    H = 68
    f = b.font(24, 500)
    tw = f.getlength(label)
    W = int(tw + 30 + 64)
    m = rounded_mask((W, H), (2, 2, W - 3, H - 3), (H - 4) / 2)
    inner = rounded_mask((W, H), (4, 4, W - 5, H - 5), (H - 8) / 2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ang = np.arctan2((yy - H / 2) * (W / H), xx - W / 2)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    tc = (20, 10, 6) if filled else b.WHITE
    tx = (W - (tw + 26)) / 2
    b.text(d, tx, H / 2 + 8, label, f, tc)
    arrow(d, tx + tw + 12, H / 2 - 7, 12, tc, 3)

    def frame(p):
        if filled:
            xs = xx / W
            col = (np.array(b.PEACH, np.float32) * (1 - xs[..., None])
                   + np.array(b.ORANGE, np.float32) * xs[..., None]) / 255
            col = col + np.exp(-((xs - (-0.3 + 1.6 * p)) / 0.10) ** 2)[..., None] * 0.25
            arr = col * m
        else:
            u = (1 - np.cos(ang - 2 * np.pi * p)) / 2
            arr = b.iridescent(u) * (m - inner) + np.array((12, 12, 12), np.float32) / 255 * inner
        img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
        return b.overlay(img, lay)
    run(name, (W, H), frame, out, colors=128, alpha=m)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")
    kw = dict(cx=1730, cy=62, radius=58, wobble=0.07, light=-2.4)
    title(out, "title-stack", "Stack", "+8", "Technologies", dict(kw, seed=21, hue=0.1))
    title(out, "title-signals", "Signals", "0 • 100", "Self Assessment", dict(kw, seed=22, hue=0.6))
    title(out, "title-connect", "Connect", "UTC−5", "Colombia", dict(kw, seed=23, hue=0.3))
    tools(out)
    button(out, "badge-instagram", "Instagram", False)
    button(out, "badge-gmail", "Gmail", True)


if __name__ == "__main__":
    main()
