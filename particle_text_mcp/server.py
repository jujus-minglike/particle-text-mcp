"""MCP server exposing the particle text video renderer as a tool."""
from __future__ import annotations

import json
import os

from mcp.server.fastmcp import FastMCP

from .renderer import PALETTES, render_video

mcp = FastMCP("particle-text-mcp")

OUTPUT_DIR = os.environ.get("PARTICLE_OUT_DIR", os.path.join(os.getcwd(), "output"))


@mcp.tool()
def make_particle_text_video(texts: list[str], palette: str = "gold",
                             filename: str = "particle-text.mp4") -> str:
    """Create a vertical particle-effects video that forms the given texts.

    Particles fountain upward, converge to form each line of text in turn
    (with a burst transition between lines), then disperse into a rotating
    galaxy swirl. Silent MP4, 720x1280, 30 fps, ~8-18 s depending on the
    number of lines. Ideal for short-form video intros, birthday or blessing
    clips, name/logo reveals for Douyin/TikTok/Reels.

    Args:
        texts: 1 to 4 short lines of text, e.g. ["生日快乐", "心想事成"].
        palette: "gold" (warm gold), "nebula" (blue-purple) or "rose" (pink).
        filename: Output file name, saved under the server's output directory.
    Returns:
        JSON with the output path, duration and file size.
    """
    if palette not in PALETTES:
        return json.dumps({"error": f"palette must be one of {sorted(PALETTES)}"})
    safe_name = os.path.basename(filename) or "particle-text.mp4"
    if not safe_name.endswith(".mp4"):
        safe_name += ".mp4"
    out_path = os.path.join(OUTPUT_DIR, safe_name)
    result = render_video(list(texts), out_path, palette=palette)
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
def list_palettes() -> str:
    """List the available particle colour palettes."""
    return json.dumps({
        "gold": "warm gold with white-gold and a few cyan accents",
        "nebula": "purple / lavender with pink accents (star-cloud feel)",
        "rose": "pink / rose with gold accents (birthday & celebration)",
    }, ensure_ascii=False)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
