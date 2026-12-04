#!/usr/bin/env python3
"""
Piezas del README en la identidad v4 (todas GIF, loop perfecto):

  title-stack.gif · title-signals.gif · title-connect.gif   títulos de sección
  stack.gif                                                 stack en tarjetas tipográficas
  skills.gif · languages.gif                                señales (autoevaluación)
  instagram.gif · email.gif                                 botones de contacto

Uso:  python3 scripts/build_sections.py [carpeta_salida]
"""
import math
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as b  # noqa: E402

FPS, LOOP = 10, 6.0
N = int(FPS * LOOP)

# Autoevaluación (0–100). Edita aquí si quieres ajustar algún valor.
SKILLS = [("Frontend", 85, False), ("System Design", 80, False), ("UI/UX", 70, False),
          ("Databases", 60, False), ("Backend", 55, True), ("Cloud / AWS", 40, True)]
LANGS = [("TypeScript", 85, False), ("C#", 80, False), ("JavaScript", 75, False),
         ("SQL", 60, False), ("Java", 55, False)]
STACK = ["JavaScript", "TypeScript", "React", "Next.js", "Node.js", "Java", "Docker", "DevOps"]


def cutout(img, alpha):
    """Esquinas → color clave (luego transparente); borde des-premultiplicado."""
    a = np.asarray(alpha, np.float32).reshape(img.size[1], img.size[0])
    rgb = np.asarray(img.convert("RGB"), np.float32)
    rgb = np.clip(rgb / np.maximum(a, 0.5)[..., None], 0, 255)
    rgb[a < 0.5] = b.KEY
    return Image.fromarray(rgb.astype(np.uint8), "RGB")


def run(name, size, frame_fn, out_dir, width=None, colors=200, alpha=None):
    tmp = tempfile.mkdtemp(prefix=name + "_")
    for i in range(N):
        fr = frame_fn(i / N)
        if alpha is not None:
            fr = cutout(fr, alpha)
        fr.save(os.path.join(tmp, f"f{i:04d}.png"))
    out = os.path.join(out_dir, name + ".gif")
    kb = b.encode_gif(tmp, N, FPS, out, colors=colors, width=width, transparent=alpha is not None) // 1024
    w = width or size[0]
    print(f"{name}.gif  {w}x{round(size[1] * w / size[0])}  {N} frames @ {FPS} fps  {LOOP:.0f}s  {kb} KB")


def compose(acc, layer):
    return b.overlay(b.to_image(acc), layer)


def glow(acc, cx, cy, rx, ry, color, k=1.0):
    """Resplandor elíptico suave sumado al acumulador."""
    h, w, _ = acc.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)) * k
    acc += g[..., None] * (np.array(color, np.float32) / 255.0)


def rounded_mask(size, box, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=r, fill=255)
    return np.asarray(m, np.float32)[..., None] / 255.0


def arrow(d, x, y, s, fill, w=2):
    """Flecha ↗ dibujada (no depende del glifo)."""
    d.line((x, y + s, x + s, y), fill=fill, width=w)
    d.line((x + s * 0.35, y, x + s, y), fill=fill, width=w)
    d.line((x + s, y, x + s, y + s * 0.65), fill=fill, width=w)


# ───────────────────────── títulos de sección ─────────────────────────
def title(out_dir, name, word, num, cap1, cap2, blob_kw):
    W, H = 1280, 220
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    b.text(d, 62, 60, num, b.font(15, 500), b.GREY, 1.0)
    b.text(d, 56, 178, word, b.font(124, 400), b.WHITE, -2.5)
    b.text(d, 900, 104, cap1, b.font(40, 400), b.WHITE, align="center")
    b.text(d, 900, 128, cap2, b.font(14, 400), b.GREY, align="center")
    d.line((820, 96, 740, 128), fill=(120, 120, 120))
    blob = b.Blob(**blob_kw)

    def frame(p):
        acc = np.zeros((H, W, 3), np.float32)
        blob.render(acc, p)
        return compose(acc, lay)
    run(name, (W, H), frame, out_dir, width=960)


# ───────────────────────── stack ─────────────────────────
def stack(out_dir):
    W, H = 1280, 330
    tw, th, gap = 284, 124, 21
    x0, y0 = (W - (4 * tw + 3 * gap)) / 2, 30
    tiles = [(x0 + (i % 4) * (tw + gap), y0 + (i // 4) * (th + 24)) for i in range(8)]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, (tx, ty) in enumerate(tiles):
        b.text(d, tx + 20, ty + 30, f"{i + 1:02d}", b.font(13, 500), b.GREY, 1.0)
        nm = STACK[i]
        if nm == "DevOps":
            b.text(d, tx + tw / 2, ty + 78, nm, b.font(36, 500), b.WHITE, -0.5, align="center")
            b.text(d, tx + tw / 2, ty + 102, "Foundations", b.font(14, 400), b.GREY, align="center")
        else:
            b.text(d, tx + tw / 2, ty + 84, nm, b.font(36, 500), b.WHITE, -0.5, align="center")
    masks = [rounded_mask((W, H), (tx, ty, tx + tw, ty + th), 20) for tx, ty in tiles]
    base_tile = np.array((17, 17, 17), np.float32) / 255
    step = 1.0 / 8

    def frame(p):
        acc = np.zeros((H, W, 3), np.float32)
        for i, (tx, ty) in enumerate(tiles):
            # cercanía cíclica a la tarjeta activa → intensidad del resplandor
            dist = min(abs(p - i * step), 1 - abs(p - i * step)) / step
            a = math.exp(-(dist / 0.55) ** 2)
            tile = np.zeros_like(acc)
            tile += base_tile
            if a > 0.01:
                glow(tile, tx + tw * 0.25, ty + th + 10, tw * 0.45, th * 0.55, (255, 96, 40), 0.55 * a)
                glow(tile, tx + tw * 0.80, ty + th + 6, tw * 0.40, th * 0.50, (90, 100, 255), 0.55 * a)
                glow(tile, tx + tw * 0.5, ty - 20, tw * 0.6, th * 0.35, (255, 255, 255), 0.05 * a)
            acc = acc * (1 - masks[i]) + tile * masks[i]
        return compose(acc, lay)
    run("stack", (W, H), frame, out_dir, width=960, colors=160, alpha=np.clip(sum(masks), 0, 1))


# ───────────────────────── señales ─────────────────────────
def signals(out_dir, name, title_txt, rows, blob_kw):
    W, H = 640, 620
    R = 30
    mask = rounded_mask((W, H), (0, 0, W - 1, H - 1), R)
    base = np.zeros((H, W, 3), np.float32) + np.array((15, 15, 15), np.float32) / 255
    glow(base, 0, 0, 360, 300, (58, 58, 120), 0.35)                # luz fría en la esquina, como las tarjetas
    glow(base, W, H, 300, 220, (120, 50, 20), 0.18)
    blob = b.Blob(**blob_kw)

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    b.text(d, 44, 108, title_txt, b.font(58, 400), b.WHITE, -1.0)
    b.text(d, 46, 140, "Self Assessment  •  Scale 0 To 100", b.font(15, 400), b.GREY)
    x0, x1 = 46, W - 46
    top, bot = 214, 540
    step = (bot - top) / (len(rows) - 1)
    bars = []
    for i, (nm, v, learning) in enumerate(rows):
        y = top + i * step
        w = b.text(d, x0, y, nm, b.font(22, 400), b.WHITE)
        if learning:
            px = x0 + w + 14
            lw = b.font(12, 500).getlength("Learning")
            b.pill(d, (px, y - 18, px + lw + 22, y + 3), fill=None, outline=b.ORANGE)
            b.text(d, px + 11, y - 3, "Learning", b.font(12, 500), b.PEACH)
        b.text(d, x1, y, str(v), b.font(22, 500), b.WHITE, align="right")
        by = y + 18
        d.rounded_rectangle((x0, by, x1, by + 3), radius=2, fill=(40, 40, 40))
        bars.append((by, v, learning))
    if any(r[2] for r in rows):
        b.text(d, x0, 588, "Learning", b.font(13, 500), b.PEACH)
        b.text(d, x0 + 70, 588, "Currently Developing", b.font(13, 400), b.GREY)

    def frame(p):
        acc = base.copy()
        blob.render(acc, p)
        img = b.to_image(acc * mask)
        img = b.overlay(img, lay)
        arr = np.asarray(img, np.float32) / 255
        for i, (by, v, learning) in enumerate(bars):
            fx = x0 + (x1 - x0) * v / 100
            n = int(fx - x0)
            xs = np.linspace(0, 1, n)[None, :]
            u = xs * (0.55 if not learning else 0.25) + (0.0 if not learning else 0.62)
            col = b.iridescent(u)
            # reflejo que recorre la barra, desfasado por fila
            ph = (p - i * 0.12) % 1.0
            sx = -0.3 + 1.6 * ph
            shine = np.exp(-((xs - sx) / 0.08) ** 2)[..., None] * 0.55
            seg = np.clip(col + shine, 0, 1)
            arr[int(by) - 1:int(by) + 4, int(x0):int(x0) + n] = seg
            # punta luminosa que respira
            pulse = 0.5 + 0.5 * math.cos(2 * math.pi * (p - i * 0.12))
            tip = b.iridescent(np.array([u[0, -1]]))[0]
            yy, xx = np.mgrid[int(by) - 14:int(by) + 18, int(fx) - 16:int(fx) + 16].astype(np.float32)
            g = np.exp(-(((xx - fx) / (5 + 3 * pulse)) ** 2 + ((yy - by - 1.5) / (5 + 3 * pulse)) ** 2))
            region = arr[int(by) - 14:int(by) + 18, int(fx) - 16:int(fx) + 16]
            region += g[..., None] * tip * (0.55 + 0.35 * pulse)
            core = np.exp(-(((xx - fx) / 2.4) ** 2 + ((yy - by - 1.5) / 2.4) ** 2))
            region += core[..., None] * 0.9
        arr = np.clip(arr, 0, 1) * mask
        return Image.fromarray((arr * 255).astype(np.uint8), "RGB")
    run(name, (W, H), frame, out_dir, colors=200, alpha=mask)


# ───────────────────────── botones de contacto ─────────────────────────
def button(out_dir, name, label, filled):
    W, H = 360, 88
    m = rounded_mask((W, H), (4, 4, W - 5, H - 5), (H - 8) / 2)
    inner = rounded_mask((W, H), (6, 6, W - 7, H - 7), (H - 12) / 2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ang = np.arctan2((yy - H / 2) * 3.2, xx - W / 2)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    tc = (20, 10, 6) if filled else b.WHITE
    w = b.font(26, 500).getlength(label)
    b.text(d, W / 2 - 14, H / 2 + 9, label, b.font(26, 500), tc, align="center")
    arrow(d, W / 2 - 14 + w / 2 + 12, H / 2 - 9, 14, tc, 3)

    def frame(p):
        if filled:
            xs = xx / W
            col = (np.array(b.PEACH, np.float32) * (1 - xs[..., None]) + np.array(b.ORANGE, np.float32) * xs[..., None]) / 255
            sx = -0.3 + 1.6 * p
            col = col + np.exp(-((xs - sx) / 0.10) ** 2)[..., None] * 0.25
            arr = col * m
        else:
            u = (1 - np.cos(ang - 2 * np.pi * p)) / 2          # el borde iridiscente gira
            border = b.iridescent(u) * (m - inner)
            arr = border + np.array((12, 12, 12), np.float32) / 255 * inner
        img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
        return b.overlay(img, lay)
    run(name, (W, H), frame, out_dir, colors=128, alpha=m)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")
    title(out, "title-stack", "Stack", "01", "08", "Technologies", dict(cx=1250, cy=110, radius=95, seed=21, wobble=0.07, hue=0.1, light=-2.4))
    title(out, "title-signals", "Signals", "02", "0 • 100", "Self Assessment", dict(cx=1250, cy=110, radius=95, seed=22, wobble=0.07, hue=0.6, light=-2.4))
    title(out, "title-connect", "Connect", "03", "UTC−5", "Colombia", dict(cx=1250, cy=110, radius=95, seed=23, wobble=0.07, hue=0.3, light=-2.4))
    stack(out)
    signals(out, "skills", "Skills", SKILLS, dict(cx=600, cy=40, radius=90, seed=31, wobble=0.08, hue=0.15, light=-2.6))
    signals(out, "languages", "Languages", LANGS, dict(cx=600, cy=40, radius=90, seed=32, wobble=0.08, hue=0.65, light=-2.6))
    button(out, "instagram", "Instagram", False)
    button(out, "email", "Email", True)


if __name__ == "__main__":
    main()
