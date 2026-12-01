"""Command-line entry point: render a particle text video without MCP."""
from __future__ import annotations

import argparse
import json

from .renderer import PALETTES, render_video


def main():
    ap = argparse.ArgumentParser(
        description="Render a particle text-morph video (MP4, vertical).")
    ap.add_argument("texts", nargs="+",
                    help="1-4 lines of text to form, in order")
    ap.add_argument("-o", "--output", default="particle-text.mp4")
    ap.add_argument("-p", "--palette", default="gold", choices=sorted(PALETTES))
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--height", type=int, default=1280)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--particles", type=int, default=4200)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    result = render_video(args.texts, args.output, palette=args.palette,
                          width=args.width, height=args.height, fps=args.fps,
                          particles=args.particles, seed=args.seed)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
