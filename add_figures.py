"""Takes figures of the paper into the site, as SVG and as PDF.

    uv run add_figures.py path/to/figures/pdf/*.pdf

Needs pdftocairo (from poppler-utils) and Node.js. A figure that is there
already is replaced, in source/static/figures/ or, if it is one of the
additional figures, in additional/figures/. A new one goes into
source/static/figures/ and shows on the page when source/figures.yaml names it.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

FIGURES = Path("source/static/figures")
ADDITIONAL = Path("additional/figures")
# Pixels. A figure opened by itself is this wide, so that its text can be read.
WIDTH = 1384


def add(pdf: Path) -> None:
    folder = ADDITIONAL if (ADDITIONAL / pdf.name).exists() else FIGURES
    folder.mkdir(parents=True, exist_ok=True)
    svg = folder / f"{pdf.stem}.svg"
    subprocess.run(["pdftocairo", "-svg", pdf, svg], check=True)
    subprocess.run(["npx", "--yes", "svgo@4.1.0", "--quiet", "--multipass", svg], check=True)
    drawing = svg.read_text(encoding="utf-8")
    width, height = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', drawing).groups())
    size = f'width="{WIDTH}" height="{round(WIDTH * height / width)}"'
    svg.write_text(re.sub(r'width="[\d.]+" height="[\d.]+"', size, drawing, count=1), encoding="utf-8")
    shutil.copyfile(pdf, folder / pdf.name)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for name in sys.argv[1:]:
        add(Path(name))
        print(f"added {Path(name).stem}")
