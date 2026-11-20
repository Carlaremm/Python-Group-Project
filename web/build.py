"""Build the browser version of Pizza Rush as one HTML file.

Run from the project folder:  uv run web/build.py
It copies every game file and the fonts into web/index.html and writes
web/pizza-rush.html, a single page you can open in a browser, and the same
page as web/site/index.html, ready to upload to a web host (GitHub Pages).
Python (Pyodide) is loaded from the jsDelivr CDN.

  uv run web/build.py --local
writes the same page but loads Pyodide from files next to the page
(pyodide.js, pyodide.asm.js, pyodide.asm.wasm, python_stdlib.zip,
pyodide-lock.json and the pygame-ce wheel from the Pyodide 0.27.7 release).
This is for hosts that do not allow loading from a CDN.
"""

import base64
import html
import sys
from pathlib import Path

PROJECT = Path(__file__).parent.parent
FILES = [
    "main.py",
    "ui.py",
    "screen.py",
    "logic.py",
    "events.py",
    "roads.py",
    "strategy.py",
    "highscores.py",
]
FONTS = PROJECT / "assets" / "fonts"
MARKER = "<!-- PYTHON FILES -->"


def build(local: bool = False) -> Path:
    template = (PROJECT / "web" / "index.html").read_text(encoding="utf-8")
    blocks = []
    for name in FILES:
        code = (PROJECT / name).read_text(encoding="utf-8")
        if "</script" in code.lower():
            raise ValueError(f"{name} contains </script> and would break the page")
        blocks.append(
            f'<script type="text/x-python" data-name="{html.escape(name)}">\n'
            f"{code}</script>"
        )
    for font in sorted(FONTS.glob("*.ttf")):  # fonts as text (base64)
        data = base64.b64encode(font.read_bytes()).decode("ascii")
        tag = f'<script type="font/ttf" data-name="{font.name}">'
        blocks.append(f"{tag}{data}</script>")
    if local:  # Pyodide files lie next to the page
        blocks.append('<script>window.PYODIDE_BASE = "./";</script>')
    page = template.replace(MARKER, "\n".join(blocks))
    target = PROJECT / "web" / "pizza-rush.html"
    target.write_text(page, encoding="utf-8")
    site = PROJECT / "web" / "site"  # ready to upload, e.g. to GitHub Pages
    site.mkdir(exist_ok=True)
    (site / "index.html").write_text(page, encoding="utf-8")
    return target


if __name__ == "__main__":
    print(f"Written {build(local='--local' in sys.argv)}")
