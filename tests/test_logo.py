"""
tests/test_logo.py — Céleste's logo (scripts/make_logo.py, v4.21) and the Astræos logo

The SVG files of assets/ are the script's; they use only the design system's
ink and gold, which the interface replaces with the active theme's; the
symbol and the icon are drawn at every size, the dot in the theme's gold.
The Astræos logo draws itself step by step, once.
"""
import importlib.util
import math
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _script():
    spec = importlib.util.spec_from_file_location("make_logo", os.path.join(ROOT, "scripts", "make_logo.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _asset(name):
    with open(os.path.join(ROOT, "assets", name), encoding="utf-8") as f:
        return f.read()


def test_the_files_are_the_script_s():
    logo = _script()
    assert _asset("celeste-icone.svg") == logo.tile_svg()
    assert _asset("celeste-symbole.svg") == logo.symbol_svg()


def test_only_the_ink_and_the_gold():
    """The interface recolours the symbol by replacing these two colours (icons.py)."""
    import icons
    colours = set(re.findall(r"#[0-9a-f]{6}", _asset("celeste-symbole.svg")))
    assert colours == {icons._FILE_ENCRE, icons._FILE_OR}
    assert set(re.findall(r"#[0-9a-f]{6}", _asset("celeste-icone.svg"))) == colours | {"#0b0f17"}
    assert 'aria-label="Céleste"' in _asset("celeste-icone.svg")


@pytest.fixture(scope="module")
def qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("qt", reason="PySide6 (or PyQt6) or the Qt libraries are missing")
    from qt.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize("theme", ["nuit", "jour", "observation"])
def test_the_symbol_in_every_theme(qt, theme):
    import icons
    from config import Config
    from qt.QtGui import QColor
    Config.apply_theme(theme)
    try:
        image = icons.symbol_pixmap(64, Config.ENCRE, Config.OR).toImage()
        gold = QColor(Config.OR)
        found = {(c.red(), c.green(), c.blue()) for c in
                 (image.pixelColor(x, y) for x in range(0, image.width(), 2) for y in range(0, image.height(), 2))
                 if c.alpha() == 255}
        assert (gold.red(), gold.green(), gold.blue()) in found               # the dot, in the theme's gold
        ink = QColor(Config.ENCRE)
        assert (ink.red(), ink.green(), ink.blue()) in found                  # the letter, in its ink
        box = _script().SYMBOL_BOX                                            # drawn without distortion
        assert image.height() >= 64 and image.width() / image.height() == pytest.approx(box[2] / box[3], rel=0.03)
    finally:
        Config.apply_theme("nuit")


def test_the_icon_at_every_size(qt):
    import icons
    icon = icons.app_icon()
    for size in icons.APP_ICON_SIZES:
        assert not icon.pixmap(size, size).isNull(), size


def _astraeos_frame(seconds, encre="#e8ecf2", dot="#f2b84b"):
    """The Astræos logo *seconds* after it starts to draw itself: its pixels of ink and of gold."""
    import icons
    from qt.QtCore import QRectF, Qt
    from qt.QtGui import QColor, QImage, QPainter
    image = QImage(round(icons.ASTRAEOS_BOX.width()), round(icons.ASTRAEOS_BOX.height()),
                   QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    icons.draw_astraeos(painter, QRectF(image.rect()), encre, dot, seconds)
    painter.end()
    pixels = [image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())]
    return pixels.count(QColor(encre)), pixels.count(QColor(dot))


def test_the_astraeos_logo_draws_itself(qt):
    import icons
    assert _astraeos_frame(0) == (0, 0)                                       # nothing yet
    ink = [_astraeos_frame(s)[0] for s in (0.6, 1.0, 1.5, 2.2, icons.ASTRAEOS_SECONDS)]
    assert ink == sorted(set(ink))                                            # the stroke, then the letters
    assert _astraeos_frame(1.4)[1] == 0 and _astraeos_frame(1.85)[1] > 50     # the dot, once the æ is drawn
    assert _astraeos_frame(60) == _astraeos_frame(icons.ASTRAEOS_SECONDS)     # then it stays complete
    assert all(_astraeos_frame(60, "#141a24", "#8f5c00"))                     # in the ink and the gold it is given


def test_the_stroke_of_the_astraeos_logo_has_its_length():
    """Two arcs, each open by 50°, and the bar between them, as in the file."""
    import icons
    d = re.search(r'pathLength="1".* d="([^"]+)"', _asset("astraeos-logo.svg"))[1]
    r1, r2, start, end = (float(re.search(p, d)[1]) for p in (
        r"^M[\d. ]+A([\d.]+) ", r"L[\d. ]+A([\d.]+) ", r"([\d.]+) [\d.]+ L", r"L([\d.]+) "))
    assert icons._ASTRAEOS_STROKE == pytest.approx(math.radians(310) * (r1 + r2) + end - start, abs=0.01)


def test_the_astraeos_logo_plays_once(qt):
    from ui.common import AstraeosLogo
    AstraeosLogo.seen = False
    first, second = AstraeosLogo(), AstraeosLogo()
    first.grab()
    second.grab()
    assert first._start is not None and second._start is None
    assert first.accessibleName() == "Astræos"
    first._start -= 60                                                        # a minute later
    first.grab()
    assert not first._timer.isActive()
