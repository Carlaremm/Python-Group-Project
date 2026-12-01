"""Tests for web/build.py: the website folder has everything it needs."""

import importlib.util
import tempfile
from pathlib import Path

# web/ is not a package, so build.py is loaded from its path
BUILD_FILE = Path(__file__).parent / "web" / "build.py"
SPEC = importlib.util.spec_from_file_location("build", BUILD_FILE)
assert SPEC is not None and SPEC.loader is not None
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


def test_site_has_landing_page_game_screenshot_and_fonts():
    with tempfile.TemporaryDirectory() as folder:
        site = Path(folder) / "site"
        build.build_site("<html>game</html>", site)
        # 5 things: landing page, game, screenshot, fonts folder, licence
        assert (site / "index.html").exists()
        assert (site / "play.html").read_text(encoding="utf-8") == "<html>game</html>"
        assert (site / "screenshot.png").exists()
        # 4 font files in assets/fonts: Regular, SemiBold, Bold, Display ExtraBold
        assert len(list((site / "fonts").glob("*.ttf"))) == 4
        assert (site / "fonts" / "OFL.txt").exists()


def test_landing_page_links_to_game_and_files():
    with tempfile.TemporaryDirectory() as folder:
        site = Path(folder) / "site"
        build.build_site("<html>game</html>", site)
        landing = (site / "index.html").read_text(encoding="utf-8")
        # every file the landing page links to is in the site folder
        for link in ["play.html", "screenshot.png", "fonts/Inter-Bold.ttf"]:
            assert f'"{link}"' in landing
            assert (site / link).exists()


def test_game_page_contains_all_python_files():
    page = build.game_page()
    # 8 game files in FILES, each built in once
    assert page.count('<script type="text/x-python"') == 8
    assert "<!-- PYTHON FILES -->" not in page
