#!/usr/bin/env python3
"""Crop the individual Extra pool figures out of the NCVEC diagram page images.

Input:  data/raw/figure_pages/page{1,2,3}.jpg  (downloaded by fetch_pool.py, 1662x2200)
Output: data/figures/E5-1.png ... (one PNG per figure)

The crop boxes match the 2024-2028 layout. If NCVEC changes the page layout, the figure
count check below fails; re-measure the boxes then. Uses Pillow if installed, else macOS `sips`.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "data" / "raw" / "figure_pages"
OUT = ROOT / "data" / "figures"

L, R = (74, 840), (844, 1594)  # left and right panel x-ranges
# figure -> (page, x0, x1, y0, y1)
BOXES = {
    "E5-1": (1, *L, 202, 961), "E6-1": (1, *R, 202, 961),
    "E6-2": (1, *L, 965, 1511), "E6-3": (1, *R, 965, 1511),
    "E7-1": (2, *L, 202, 857), "E7-2": (2, *R, 202, 857),
    "E7-3": (2, *L, 861, 1491), "E9-1": (2, *R, 861, 1491),
    "E9-2": (3, *L, 202, 831), "E9-3": (3, *R, 202, 831),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    for fig, (page, x0, x1, y0, y1) in BOXES.items():
        src, dst = PAGES / f"page{page}.jpg", OUT / f"{fig}.png"
        if not src.exists():
            sys.exit(f"missing {src}; run scripts/fetch_pool.py first")
        if Image:
            Image.open(src).convert("RGB").crop((x0, y0, x1, y1)).save(dst)
        else:
            subprocess.run(["sips", "-c", str(y1 - y0), str(x1 - x0), "--cropOffset", str(y0), str(x0),
                            "-s", "format", "png", str(src), "--out", str(dst)], check=True, capture_output=True)
    print(f"Wrote {len(BOXES)} figures to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
