"""Particle text-morph video renderer.

Renders a vertical short video (default 720x1280, 30 fps) in which glowing
particles fountain upward, converge to form each requested line of text in
turn, then disperse into a rotating galaxy swirl.

Pure numpy + Pillow rendering, frames encoded with ffmpeg (must be on PATH).
Requires a CJK-capable font; Noto Sans CJK Bold is used when available.
"""
from __future__ import annotations

import glob
import math
import os
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PALETTES = {
    # name -> (main, soft, accent) RGB triplets, weights 55% / 35% / 10%
    "gold":   ((1.00, 0.72, 0.25), (1.00, 0.90, 0.65), (0.45, 0.85, 1.00)),
    "nebula": ((0.65, 0.40, 1.00), (0.85, 0.70, 1.00), (1.00, 0.50, 0.85)),
    "rose":   ((1.00, 0.45, 0.70), (1.00, 0.80, 0.85), (1.00, 0.75, 0.30)),
}

_FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
]


def _find_font() -> str:
    for path in _FONT_CANDIDATES:
        if os.path.exists(path):
            return path
    hits = glob.glob("/usr/share/fonts/**/NotoSansCJK*Bold*", recursive=True)
    if hits:
        return hits[0]
    raise RuntimeError("No CJK font found; install fonts-noto-cjk or set a font path.")


def _text_targets(rng, text, font_path, width, height, n, cy_ratio=0.406):
    img = Image.new("L", (width, height), 0)
    d = ImageDraw.Draw(img)
    size = 210
    while size > 24:
        f = ImageFont.truetype(font_path, size)
        bbox = d.textbbox((0, 0), text, font=f)
        if bbox[2] - bbox[0] <= width * 0.92:
            break
        size = int(size * 0.9)
    d.text(((width - (bbox[2] - bbox[0])) / 2 - bbox[0],
            height * cy_ratio - (bbox[3] - bbox[1]) / 2 - bbox[1]),
           text, font=f, fill=255)
    ys, xs = np.nonzero(np.array(img) > 0)
    if len(xs) == 0:
        raise ValueError(f"Text rendered empty: {text!r}")
    idx = rng.integers(0, len(xs), n)
    return np.stack([xs[idx], ys[idx]], axis=1).astype(np.float64)


def _splat(buf_shape, pos, cols, gain=0.85):
    h, w = buf_shape
    buf = np.zeros((h, w, 3), dtype=np.float32)
    xi = np.clip(pos[:, 0].astype(int), 0, w - 2)
    yi = np.clip(pos[:, 1].astype(int), 0, h - 2)
    for dx in (0, 1):
        for dy in (0, 1):
            wgt = 0.55 if (dx or dy) else 1.0
            for c in range(3):
                np.add.at(buf[:, :, c], (yi + dy, xi + dx), cols[:, c] * wgt * gain)
    return buf


def render_video(texts, output_path, palette="gold", width=720, height=1280,
                 fps=30, particles=4200, seed=42):
    """Render a particle text video and return a dict describing the result.

    texts: 1-4 short lines (e.g. ["Happy Birthday", "Best Wishes"]).
    palette: one of PALETTES keys ("gold", "nebula", "rose").
    """
    if not texts or not (1 <= len(texts) <= 4):
        raise ValueError("texts must contain 1 to 4 lines")
    if palette not in PALETTES:
        raise ValueError(f"palette must be one of {sorted(PALETTES)}")
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH")

    font_path = _find_font()
    rng = np.random.default_rng(seed)
    n = particles
    targets = [_text_targets(rng, t, font_path, width, height, n) for t in texts]

    main, soft, accent = (np.array(c) for c in PALETTES[palette])
    base_col = np.zeros((n, 3))
    pick = rng.uniform(0, 1, n)
    base_col[pick < 0.55] = main
    base_col[(pick >= 0.55) & (pick < 0.90)] = soft
    base_col[pick >= 0.90] = accent
    hue = rng.uniform(0, 1, n)

    pos = np.stack([rng.uniform(0, width, n),
                    rng.uniform(height * 0.75, height, n)], axis=1).astype(np.float64)
    vel = np.stack([rng.normal(0, 1.2, n), rng.uniform(-16, -7, n)], axis=1)

    # Timeline: intro fountain, then per text (form+hold), burst between texts,
    # galaxy swirl outro.
    intro = int(1.3 * fps)
    form = int(3.3 * fps)
    burst = int(0.6 * fps)
    outro = int(2.6 * fps)
    total = intro + form * len(texts) + burst * (len(texts) - 1) + outro

    frames_dir = tempfile.mkdtemp(prefix="particle_frames_")
    cy = height * 0.406
    try:
        for fr in range(total):
            if fr < intro:
                vel[:, 1] += 0.28
                vel *= 0.985
                pos += vel
            elif fr >= total - outro:
                center = np.array([width / 2, height * 0.4375])
                rel = pos - center
                r = np.linalg.norm(rel, axis=1, keepdims=True) + 1e-6
                tang = np.stack([-rel[:, 1], rel[:, 0]], axis=1) / r
                target_r = 90 + hue * (width * 0.46)
                radial = rel / r * ((target_r - r[:, 0]) * 0.012)[:, None]
                vel = vel * 0.90 + tang * 1.15 + radial + rng.normal(0, 0.1, (n, 2))
                pos += vel
            else:
                t_in = fr - intro
                cycle = form + burst
                seg = min(t_in // cycle, len(texts) - 1)
                within = t_in - seg * cycle
                if within < form:
                    k = 0.085 if within > int(0.7 * fps) else 0.05
                    acc = (targets[seg] - pos) * k
                    vel = vel * 0.82 + acc + rng.normal(0, 0.22, (n, 2))
                    pos += vel
                else:  # burst apart before next text
                    center = np.array([width / 2, cy])
                    dirv = pos - center
                    dirv /= (np.linalg.norm(dirv, axis=1, keepdims=True) + 1e-6)
                    vel = vel * 0.9 + dirv * 1.4
                    pos += vel

            twinkle = 0.75 + 0.25 * np.sin(fr * 0.35 + hue * 40.0)
            cols = base_col * twinkle[:, None]
            buf = _splat((height, width), pos, cols)
            arr = (np.clip(buf, 0, 1) * 255).astype(np.uint8)
            img = Image.fromarray(arr, "RGB")
            glow = (img.resize((width // 2, height // 2))
                      .filter(ImageFilter.GaussianBlur(6))
                      .resize((width, height)))
            out = np.clip(np.array(img, dtype=np.int16)
                          + (np.array(glow, dtype=np.int16) * 0.55).astype(np.int16),
                          0, 255).astype(np.uint8)
            Image.fromarray(out, "RGB").save(f"{frames_dir}/f{fr:04d}.png")

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps),
             "-i", f"{frames_dir}/f%04d.png", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-crf", "17", "-movflags", "+faststart",
             output_path],
            check=True)
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)

    return {
        "output": os.path.abspath(output_path),
        "texts": list(texts),
        "palette": palette,
        "width": width,
        "height": height,
        "fps": fps,
        "duration_seconds": round(total / fps, 2),
        "size_bytes": os.path.getsize(output_path),
    }
