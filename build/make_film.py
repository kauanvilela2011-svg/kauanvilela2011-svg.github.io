#!/usr/bin/env python3
"""Render the seamless 1080p hero film and its poster from the key art.

The source key art is cropped to remove the generator mark, then filmed with a
slow breathing camera, drifting light, soft bubbles and fine grain. Every
motion term is a whole-period sine or cosine of loop position, so frame N-1
runs straight back into frame 0.
"""
from __future__ import annotations

import math
import random
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "assets" / "media"
SRC = MEDIA / "hero-key-art.jpg"
OUT = MEDIA / "hero.mp4"
OUT_720 = MEDIA / "hero-720.mp4"
POSTER = MEDIA / "hero-poster.jpg"
ABOUT = MEDIA / "about-dog.jpg"

W, H = 1920, 1080
FPS = 24
DURATION = 12
FRAMES = FPS * DURATION


def load_key_art() -> Image.Image:
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    # The generator's mark sits in the bottom-right corner. Crop it away and
    # keep the exact 16:9 ratio: 960x540 from the 1024x576 original.
    im = im.crop((32, 0, w - 32, h - 36))
    im = im.resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Sharpness(im).enhance(1.18)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    im = ImageEnhance.Color(im).enhance(1.05)
    return im


def make_about_art() -> None:
    im = Image.open(SRC).convert("RGB")
    # A tight portrait crop of the dog, clear of the corner mark.
    im = im.crop((272, 0, 752, 540)).resize((900, 1012), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.03)
    im = ImageEnhance.Sharpness(im).enhance(1.12)
    im.save(ABOUT, "JPEG", quality=85, optimize=True, progressive=True)


def build_fields() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2)
    ny = (yy - H / 2) / (H / 2)
    vignette = np.clip(1.0 - 0.30 * (nx * nx + ny * ny), 0.58, 1.0)[..., None]

    def blob(cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
        return np.exp(-(((xx - cx * W) ** 2) / (2 * (rx * W) ** 2) + ((yy - cy * H) ** 2) / (2 * (ry * H) ** 2)))

    glow_left = blob(0.12, 0.10, 0.34, 0.48)
    glow_right = blob(0.92, 0.12, 0.28, 0.42)
    halo = blob(0.50, 0.43, 0.25, 0.42)
    return vignette, glow_left, glow_right, halo, xx


def make_bubbles() -> list[dict]:
    rng = random.Random(11)
    bubbles = []
    for _ in range(18):
        bubbles.append(
            {
                "x": rng.uniform(0.08, 0.92),
                "y": rng.uniform(0.12, 0.88),
                "r": rng.uniform(0.006, 0.026),
                "ax": rng.uniform(0.012, 0.042),
                "ay": rng.uniform(0.008, 0.030),
                "phase": rng.uniform(0, math.tau),
                "a": rng.uniform(0.22, 0.55),
            }
        )
    return bubbles


def affine_frame(base: Image.Image, t: float) -> Image.Image:
    # Zoom, pan and tilt are all periodic in t, so the loop has no seam.
    zoom = 1.045 + 0.055 * (0.5 - 0.5 * math.cos(math.tau * t))
    pan_x = 0.012 * math.sin(math.tau * t)
    pan_y = 0.007 * math.sin(math.tau * t + 0.6)
    angle = math.radians(0.26 * math.sin(math.tau * t + 0.4))
    ca, sa = math.cos(angle), math.sin(angle)
    a, b = ca / zoom, -sa / zoom
    d, e = sa / zoom, ca / zoom
    cx, cy = W / 2, H / 2
    c = cx + pan_x * W - a * cx - b * cy
    f = cy + pan_y * H - d * cx - e * cy
    return base.transform((W, H), Image.AFFINE, (a, b, c, d, e, f), resample=Image.BICUBIC)


def render(base: Image.Image, bubbles: list[dict], fields) -> None:
    vignette, glow_left, glow_right, halo, _ = fields
    rng = np.random.default_rng(2026)
    grains = [rng.normal(0.0, 0.0105, (H, W, 1)).astype(np.float32) for _ in range(12)]

    cmd_1080 = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT),
    ]
    cmd_720 = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-vf", "scale=1280:720:flags=lanczos", "-c:v", "libx264", "-preset", "slow",
        "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT_720),
    ]
    p1080 = subprocess.Popen(cmd_1080, stdin=subprocess.PIPE)
    p720 = subprocess.Popen(cmd_720, stdin=subprocess.PIPE)
    assert p1080.stdin and p720.stdin

    for i in range(FRAMES):
        t = i / FRAMES
        im = affine_frame(base, t)
        arr = np.asarray(im, dtype=np.float32) / 255.0

        # Warm grade: lift the reds, keep the greens gentle, cool the shadows.
        arr[..., 0] = np.clip(arr[..., 0] * 1.035 + 0.012, 0, 1)
        arr[..., 1] = np.clip(arr[..., 1] * 1.012 + 0.004, 0, 1)
        arr[..., 2] = np.clip(arr[..., 2] * 0.965, 0, 1)

        l = 0.085 + 0.045 * math.sin(math.tau * t + 0.2)
        r = 0.070 + 0.040 * math.sin(math.tau * t + 1.7)
        h = 0.026 + 0.016 * math.sin(math.tau * t + 0.9)
        arr += glow_left[..., None] * (l * np.array([1.0, 0.72, 0.45], dtype=np.float32))
        arr += glow_right[..., None] * (r * np.array([0.56, 0.86, 0.78], dtype=np.float32))
        arr += halo[..., None] * (h * np.array([1.0, 0.86, 0.66], dtype=np.float32))

        arr *= vignette
        arr = np.clip(arr + grains[i % len(grains)], 0, 1)

        out = Image.fromarray((arr * 255).astype(np.uint8), "RGB")

        # Bubbles live on their own layer so they can drift independently.
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        for b in bubbles:
            ang = math.tau * t + b["phase"]
            x = b["x"] * W + b["ax"] * W * math.sin(ang)
            y = b["y"] * H + b["ay"] * H * math.cos(ang * 0.9 + b["phase"])
            rad = b["r"] * W
            alpha = int(255 * b["a"] * (0.55 + 0.45 * math.sin(ang * 1.3 + b["phase"])))
            if alpha <= 4:
                continue
            draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=(255, 245, 228, alpha // 5))
            draw.ellipse((x - rad, y - rad, x + rad, y + rad), outline=(255, 250, 240, alpha), width=max(1, int(W * 0.0011)))
            draw.ellipse((x - rad * 0.46, y - rad * 0.52, x - rad * 0.06, y - rad * 0.12), fill=(255, 255, 255, alpha // 2))
        overlay = overlay.filter(ImageFilter.GaussianBlur(W * 0.0018))
        out = Image.alpha_composite(out.convert("RGBA"), overlay).convert("RGB")

        if i == 0:
            out.save(POSTER, "JPEG", quality=84, optimize=True, progressive=True)

        raw = out.tobytes()
        p1080.stdin.write(raw)
        p720.stdin.write(raw)
        if i % 24 == 0:
            print(f"frame {i + 1}/{FRAMES}", flush=True)

    for p in (p1080, p720):
        p.stdin.close()
        code = p.wait()
        if code != 0:
            raise SystemExit(f"ffmpeg exited with {code}")

    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB), {OUT_720} ({OUT_720.stat().st_size / 1024:.0f} KB), {POSTER}")


def main() -> None:
    MEDIA.mkdir(parents=True, exist_ok=True)
    make_about_art()
    base = load_key_art()
    bubbles = make_bubbles()
    fields = build_fields()
    render(base, bubbles, fields)


if __name__ == "__main__":
    main()
