"""
Sistema visual compartido (v4): negro puro, formas orgánicas con borde
iridiscente (naranja → rosa → violeta → azul), tipografía geométrica
en minúsculas (DM Sans), cifras con líneas guía y píldoras.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG = (0, 0, 0)
WHITE = (240, 240, 238)
GREY = (138, 138, 138)
DIM = (82, 82, 82)
PILL = (22, 22, 22)
PILL_LINE = (44, 44, 44)
ORANGE = (255, 110, 58)
PEACH = (255, 160, 120)
BLUE = (92, 104, 255)

FONT_DIR = os.environ.get("BRAND_FONTS", "/usr/share/fonts/truetype/google-fonts/ofl/dmsans")
_cache = {}


def font(size, weight=400):
    key = (size, weight)
    if key not in _cache:
        f = ImageFont.truetype(os.path.join(FONT_DIR, "DMSans[opsz,wght].ttf"), size)
        f.set_variation_by_axes([min(40, max(9, size)), weight])
        _cache[key] = f
    return _cache[key]


def text(d, x, y, s, f, fill, tracking=0.0, align="left"):
    w = sum(f.getlength(c) for c in s) + tracking * (len(s) - 1) if tracking else f.getlength(s)
    if align == "right":
        x -= w
    elif align == "center":
        x -= w / 2
    if not tracking:
        d.text((x, y), s, font=f, fill=fill, anchor="ls")
    else:
        cx = x
        for c in s:
            d.text((cx, y), c, font=f, fill=fill, anchor="ls")
            cx += f.getlength(c) + tracking
    return w


def pill(d, box, fill=PILL, outline=None, width=1):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=(y1 - y0) / 2, fill=fill, outline=outline, width=width)


# ───────── gradiente iridiscente (por ángulo) ─────────
_STOPS = np.array([
    (255, 84, 24),    # naranja
    (255, 140, 70),   # durazno
    (245, 80, 90),    # rosa coral
    (150, 70, 230),   # violeta
    (90, 100, 255),   # azul
    (70, 90, 240),    # azul profundo
], dtype=np.float32) / 255.0


def iridescent(u):
    """u ∈ [0,1] → RGB float, de naranja (0) a azul (1)."""
    u = np.clip(u, 0, 1) * (len(_STOPS) - 1)
    i = np.floor(u).astype(np.int32)
    f = (u - i)[..., None]
    return _STOPS[i] * (1 - f) + _STOPS[np.minimum(i + 1, len(_STOPS) - 1)] * f


class Blob:
    """Forma orgánica que respira en loop perfecto (todas las frecuencias son enteras sobre el loop)."""

    def __init__(self, cx, cy, radius, seed=0, wobble=0.10, hue=0.0, light=-2.3,
                 drift=(0, 0), spin=0.0, strength=1.0, sway=0.0):
        rng = np.random.default_rng(seed)
        self.cx, self.cy, self.R = cx, cy, radius
        self.k = np.array([2, 3, 4, 5])
        self.amp = wobble * np.array([1.0, 0.55, 0.30, 0.16]) * rng.uniform(0.7, 1.2, 4)
        self.ph = rng.uniform(0, 2 * np.pi, 4)
        self.cyc = rng.choice([1, -1], 4) * np.array([1, 1, 2, 1])
        self.hue, self.light, self.drift, self.spin, self.strength, self.sway = hue, light, drift, spin, strength, sway

    def radius(self, th, p):
        r = np.ones_like(th)
        for k, a, ph, c in zip(self.k, self.amp, self.ph, self.cyc):
            r += a * np.sin(k * th + ph + 2 * np.pi * c * p)
        return self.R * r

    def render(self, acc, p, scale=1.0):
        """Suma la luz del blob en acc (H,W,3 float). p ∈ [0,1) es la fase del loop."""
        h, w, _ = acc.shape
        cx = (self.cx + self.drift[0] * math.sin(2 * math.pi * p)) * scale
        cy = (self.cy + self.drift[1] * math.cos(2 * math.pi * p)) * scale
        R = self.R * scale
        # región de interés para no calcular todo el lienzo
        pad = R * 1.25 + 380 * scale
        x0, x1 = int(max(0, cx - pad)), int(min(w, cx + pad))
        y0, y1 = int(max(0, cy - pad)), int(min(h, cy + pad))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = xx - cx, yy - cy
        rho = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        d = (rho - self.radius(th, p) * scale) / scale        # distancia firmada aprox. (px lógicos)

        # eje de color: el lado "warm" es naranja, el opuesto azul; el eje gira despacio
        ang = self.hue * 2 * np.pi + 2 * np.pi * self.spin * p + 0.35 * self.sway * math.sin(2 * math.pi * p)
        u = (1 - np.cos(th - ang)) / 2
        col = iridescent(u)
        lt = self.light + 0.5 * self.sway * math.sin(2 * math.pi * p)
        facing = 0.30 + 0.70 * np.clip(np.cos(th - lt), 0, 1) ** 1.2
        back = 0.25 + 0.75 * np.clip(np.cos(th - lt - math.pi), 0, 1) ** 1.5

        rim = np.exp(-(d / 3.2) ** 2) * 1.1
        inner = np.where(d < 0, np.exp(d / 34.0) * 0.85 + np.exp(d / 110.0) * 0.12, 0)
        band = np.exp(-((d + 30) / 22.0) ** 2) * 0.55                       # caústica interna
        refr = np.exp(-((d + 14) / 6.0) ** 2) * 0.35 * back                 # segunda línea de vidrio
        outer = np.where(d > 0, np.exp(-d / 10.0) * 0.40 + np.exp(-d / 70.0) * 0.07, 0)
        light = ((rim + outer) * facing + (inner + band) * facing ** 1.6)[..., None] * col
        light += refr[..., None] * iridescent(1 - u)
        hot = (np.exp(-(d / 2.0) ** 2) + np.exp(-((d + 18) / 14.0) ** 2) * 0.35) * np.clip(np.cos(th - lt), 0, 1) ** 10 * 0.9      # brillo blanco
        light += hot[..., None]
        # el interior tapa lo que hay detrás (vidrio oscuro)
        cover = np.clip(-d / 3.0, 0, 1)[..., None] * 0.92
        region = acc[y0:y1, x0:x1]
        acc[y0:y1, x0:x1] = region * (1 - cover) + light * self.strength


def to_image(acc):
    return Image.fromarray((np.clip(acc, 0, 1) ** (1 / 1.05) * 255).astype(np.uint8), "RGB")


def overlay(base, layer):
    """Compone una capa RGBA (texto/UI) sobre una imagen RGB."""
    b = base.convert("RGBA")
    b.alpha_composite(layer)
    return b.convert("RGB")


def encode_gif(frames_dir, n, fps, out, colors=220, dither="bayer:bayer_scale=5", width=None, transparent=False):
    import subprocess
    pal = os.path.join(frames_dir, "palette.png")
    pat = os.path.join(frames_dir, "f%04d.png")
    sc = f"scale={width}:-1:flags=lanczos," if width else ""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pat, "-vf",
                    f"{sc}palettegen=max_colors={colors}:stats_mode=full:reserve_transparent=0", pal], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pat, "-i", pal,
                    "-lavfi", f"[0:v]{sc.rstrip(',') or 'null'}[v];[v][1:v]paletteuse=dither={dither}:diff_mode=rectangle",
                    "-loop", "0", out], check=True)
    if transparent:
        key_to_transparent(out)
    return os.path.getsize(out)


KEY = (255, 0, 255)


def key_to_transparent(path):
    """Marca el color clave (magenta) como transparente en cada frame del GIF.

    ffmpeg escribe una tabla de color local por frame y usa la transparencia para los
    píxeles sin cambios. Por frame: si el color clave aparece en su tabla y el frame no
    usa transparencia, la transparencia pasa a ser el color clave; si ya la usa, las
    esquinas (que nunca cambian) quedan transparentes por herencia del frame anterior."""
    data = bytearray(open(path, "rb").read())

    def key_index(off, size):
        best = None
        for k in range(size):
            c = data[off + 3 * k:off + 3 * k + 3]
            if abs(c[0] - 255) < 12 and c[1] < 12 and abs(c[2] - 255) < 12:
                best = k
        return best

    packed = data[10]
    gsize = 2 ** ((packed & 7) + 1) if packed & 0x80 else 0
    gkey = key_index(13, gsize) if gsize else None
    i = 13 + 3 * gsize
    gce = None
    while i < len(data):
        if data[i] == 0x21:
            if data[i + 1] == 0xF9:
                gce = i
            j = i + 2
            while data[j]:
                j += data[j] + 1
            i = j + 1
        elif data[i] == 0x2C:
            p2 = data[i + 9]
            lsize = 2 ** ((p2 & 7) + 1) if p2 & 0x80 else 0
            key = key_index(i + 10, lsize) if lsize else gkey
            if key is not None and gce is not None:
                if not data[gce + 3] & 1:
                    data[gce + 3] |= 1
                    data[gce + 6] = key
                # Si ya usa transparencia (píxeles sin cambios), las esquinas —que nunca
                # cambian— van codificadas como transparentes y heredan del frame anterior.
            gce = None
            j = i + 10 + 3 * lsize + 1
            while data[j]:
                j += data[j] + 1
            i = j + 1
        elif data[i] == 0x3B:
            break
        else:
            raise ValueError(f"bloque GIF inesperado en {i}")
    open(path, "wb").write(bytes(data))
