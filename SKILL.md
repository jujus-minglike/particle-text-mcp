---
name: particle-text-video
description: Generate vertical particle text-morph videos (particles fountain up, form the requested text line by line, then swirl into a galaxy) for Douyin/TikTok/Reels intros, birthday and blessing clips, name or shop-name reveals. Use when the user wants a particle effects video, a text reveal video, or a code-generated celebration clip with custom words.
---

# Particle Text Video

Renders a silent MP4 (720x1280, 30 fps) where glowing particles form 1-4
lines of text in sequence, with a burst transition between lines and a
galaxy swirl outro. Rendering takes ~40-60 s per video on a modest CPU.

## Requirements

- Python 3.10+, `ffmpeg` on PATH
- A CJK-capable font (Noto Sans CJK Bold is auto-detected)
- Packages: `mcp>=1.2,<2`, `numpy`, `Pillow` (see pyproject.toml)

## Quick start (CLI)

```bash
pip install .
particle-text "生日快乐" "心想事成" --palette rose -o birthday.mp4
particle-text "慌啥子嘛" "慢慢来" --palette gold -o chill.mp4
particle-text "Grand Opening" --palette nebula -o opening.mp4
```

## MCP server

```bash
particle-text-mcp            # stdio server
# or: python -m particle_text_mcp.server
```

Tools:

- `make_particle_text_video(texts, palette="gold", filename="particle-text.mp4")`
  — texts is a list of 1-4 short lines; output is written under
  `$PARTICLE_OUT_DIR` (default `./output`).
- `list_palettes()` — gold (warm gold), nebula (blue-purple), rose (pink).

## Usage notes

- Keep each line short (2-8 characters work best); the font auto-shrinks to fit.
- The video is silent by design: add music in the publishing app.
- For a custom look, pass `--particles`, `--width/--height`, `--fps`, `--seed`
  on the CLI.
