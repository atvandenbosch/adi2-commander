"""The colours against the norms of commander.ui.theme: per role, on every ground it stands on; every colour there has
a norm here, or is exempt."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt                         # noqa: E402
from PySide6.QtGui import QColor, QPalette                    # noqa: E402
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QMenu, QPushButton, QScrollBar,   # noqa: E402
                               QStyle, QStyleOptionButton, QStyleOptionSlider)

from commander.ui import theme as T                           # noqa: E402

app = QApplication.instance() or QApplication([])
T.apply(app)

AT_REST = {"DISPLAY": T.DISPLAY, "BACKGROUND": T.BACKGROUND, "PANEL": T.PANEL}   # CELL and CHOSEN are PANEL
FACES = dict(AT_REST, RAISED=T.RAISED)
GROUNDS = {"DISPLAY", "BACKGROUND", "PANEL", "RAISED", "CELL", "CHOSEN"}
TEXT_LC = {"TEXT": 90, "LABEL": 75, "BUTTON_TEXT": 75, "SPIN": 75, "SECONDARY": 60, "OFF": 45}   # APCA, at rest
LINES = {"BORDER": AT_REST, "ACCENT": AT_REST, "REFERENCE": {"DISPLAY": T.DISPLAY}}           # 3:1
PARTS = {"LEFT": T.LEFT, "RIGHT": T.RIGHT, "SHARED": T.SHARED, "BT": T.BT, "LOUDNESS": T.LOUDNESS}
SIGNS = {"WARN": T.WARN, "GOOD": T.GOOD, "SENT": T.SENT, "RECEIVED": T.RECEIVED}
FRAMES = {"BAD"}                                 # read-back differs: a frame of 2 px, 3:1
SELECTED = {"TEXT": T.TEXT, "SECONDARY": T.SECONDARY, "SENT": T.SENT, "RECEIVED": T.RECEIVED, "WARN": T.WARN}
CONTOURS = {"RIM"}                               # the form, not lit: 1.6:1 on every face, below 3:1 at rest
EXEMPT = {"GRID", "DISPLAY_GRID", "EDGE"}        # lines that only separate; the outline of a popup
BESIDE = {"PART_OFF"}                            # off beside a part in its colour: 3:1, Lc 30 below every part


class Measures(unittest.TestCase):
    def test_wcag_ratio(self):
        self.assertAlmostEqual(T.contrast(QColor("#000000"), QColor("#ffffff")), 21.0, places=6)
        self.assertAlmostEqual(T.contrast(QColor("#767676"), QColor("#ffffff")), 4.54, places=2)

    def test_apca_lc(self):
        self.assertAlmostEqual(T.apca(QColor("#888888"), QColor("#ffffff")), 63.06, places=1)
        self.assertAlmostEqual(T.apca(QColor("#ffffff"), QColor("#888888")), 68.54, places=1)
        self.assertEqual(T.apca(QColor("#777777"), QColor("#777777")), 0.0)


class Norms(unittest.TestCase):
    def check(self, colors, grounds, ratio=None, lc=None):
        for name, color in colors.items():
            for ground_name, ground in grounds.items():
                with self.subTest(name, on=ground_name):
                    if ratio is not None:
                        self.assertGreaterEqual(T.contrast(color, ground), ratio)
                    if lc is not None:
                        self.assertGreaterEqual(T.apca(color, ground), lc)

    def test_every_colour_has_a_norm_or_is_exempt(self):
        colours = {name for name, value in vars(T).items() if isinstance(value, QColor)}
        covered = (GROUNDS | {"SELECTION"} | set(TEXT_LC) | set(LINES) | set(PARTS) | set(SIGNS) | FRAMES | EXEMPT
                   | BESIDE | CONTOURS)
        self.assertEqual(colours, covered)

    def test_the_neutrals_are_steps_on_the_ladder(self):
        for name in GROUNDS | {"SELECTION"} | set(TEXT_LC) | set(LINES) | EXEMPT | BESIDE | CONTOURS:
            with self.subTest(name):
                lightness, a, b = T._oklab(getattr(T, name))
                _, step_a, step_b = T._oklab(T.oklch(lightness))
                self.assertAlmostEqual(a, step_a, delta=0.003)
                self.assertAlmostEqual(b, step_b, delta=0.003)

    def test_the_grounds_step_alike(self):
        self.assertEqual((T.CELL, T.CHOSEN), (T.PANEL, T.PANEL))
        levels = [T._oklab(g)[0] for g in (T.DISPLAY, T.BACKGROUND, T.PANEL, T.RAISED)]
        for a, b in zip(levels, levels[1:]):
            self.assertAlmostEqual(b - a, 0.05, delta=0.005)

    def test_text_at_rest(self):
        for name, lc in TEXT_LC.items():
            self.check({name: getattr(T, name)}, AT_REST, 4.5, lc)

    def test_text_on_a_face(self):
        self.check({name: getattr(T, name) for name in TEXT_LC}, {"RAISED": T.RAISED}, 4.5)

    def test_off_apart_from_what_is_on(self):
        for ground in AT_REST.values():
            self.assertGreaterEqual(T.apca(T.TEXT, ground) - T.apca(T.OFF, ground), 40)

    def test_a_part_off_apart_from_the_parts_on(self):
        self.check({name: getattr(T, name) for name in BESIDE}, AT_REST, 3.0)
        for name in BESIDE:
            for part, color in PARTS.items():
                for ground_name, ground in AT_REST.items():
                    with self.subTest(name, part=part, on=ground_name):
                        self.assertGreaterEqual(T.apca(color, ground) - T.apca(getattr(T, name), ground), 30)

    def test_lines(self):
        for name, grounds in LINES.items():
            self.check({name: getattr(T, name)}, grounds, 3.0)
        self.check({name: getattr(T, name) for name in FRAMES}, FACES, 3.0)
        self.check({name: T.frame(c) for name, c in PARTS.items()}, {"CELL": T.CELL}, 3.0)

    def test_the_contour_shows_the_form_below_a_state(self):
        self.check({name: getattr(T, name) for name in CONTOURS}, FACES, 1.6)
        for name in CONTOURS:
            for ground_name, ground in AT_REST.items():
                with self.subTest(name, on=ground_name):
                    self.assertLess(T.contrast(getattr(T, name), ground), 3.0)

    def test_the_arrows_of_a_field(self):
        self.check({"SPIN": T.SPIN}, {"CELL": T.CELL}, 3.0)
        self.check({"TEXT": T.TEXT}, {"GRID": T.GRID}, 3.0)          # under the mouse, on its face

    def test_the_colours_of_meaning_as_text(self):
        self.check(dict(PARTS, **SIGNS), FACES, 4.5)

    def test_the_parts_alike_apart_in_hue(self):
        for name in ("LEFT", "RIGHT", "SHARED", "BT"):
            with self.subTest(name):
                lightness, a, b = T._oklab(PARTS[name])
                self.assertAlmostEqual(lightness, 0.78, delta=0.005)
                self.assertAlmostEqual((a * a + b * b) ** 0.5, 0.10, delta=0.005)
        lightness, a, b = T._oklab(T.LOUDNESS)
        self.assertAlmostEqual(lightness, 0.86, delta=0.005)
        self.assertAlmostEqual((a * a + b * b) ** 0.5, 0.04, delta=0.005)

    def test_faded_stays_readable_and_is_fainter(self):
        colors = dict(PARTS, TEXT=T.TEXT)
        self.check({name: T.faded(c) for name, c in colors.items()}, FACES, 4.5)
        for color in colors.values():
            self.assertLess(T.contrast(T.faded(color), T.PANEL), T.contrast(color, T.PANEL))

    def test_text_on_the_focus(self):
        grounds = {name + suffix: T.focus(c, chosen) for name, c in PARTS.items()
                   for suffix, chosen in (("", False), (" chosen", True))}
        self.check({"TEXT": T.TEXT}, grounds, 4.5)

    def test_text_on_the_selection(self):
        self.check(SELECTED, {"SELECTION": T.SELECTION}, 4.5)
        self.check({"TEXT": T.TEXT}, {"SELECTION": T.SELECTION}, lc=75)

    def test_the_palette_is_of_the_theme(self):
        colours = {value.name() for value in vars(T).values() if isinstance(value, QColor)}
        palette = app.palette()
        for role in ("Window", "WindowText", "Base", "AlternateBase", "Text", "Button", "ButtonText", "ToolTipBase",
                     "ToolTipText", "Highlight", "HighlightedText", "PlaceholderText", "Light", "Midlight", "Mid",
                     "Dark", "Shadow"):
            with self.subTest(role):
                self.assertIn(palette.color(QPalette.Active, getattr(QPalette, role)).name(), colours)
        self.assertEqual(palette.color(QPalette.Highlight), T.SELECTION)
        for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
            self.assertEqual(palette.color(QPalette.Disabled, role), T.unusable(T.TEXT))

    def test_a_check_box_has_the_outline_of_a_control(self):
        box = QCheckBox("Include Bass/Treble")
        box.resize(box.sizeHint())
        option = QStyleOptionButton()
        box.initStyleOption(option)
        r = box.style().subElementRect(QStyle.SE_CheckBoxIndicator, option, box)
        image = box.grab().toImage()
        ratio = box.devicePixelRatioF()
        self.assertEqual(image.pixelColor(int(r.left() * ratio), int(r.center().y() * ratio)).name(), T.BORDER.name())

    def test_a_button_a_list_and_a_scroll_bar_keep_the_outline_of_fusion_a_contour(self):
        bar = QScrollBar(Qt.Vertical)
        bar.setRange(0, 100)
        bar.resize(bar.sizeHint().width(), 300)
        option = QStyleOptionSlider()
        bar.initStyleOption(option)
        handle = bar.style().subControlRect(QStyle.CC_ScrollBar, option, QStyle.SC_ScrollBarSlider, bar)
        box = QComboBox()
        box.addItem("48")
        for widget, at in ((QPushButton("Continue"), None), (box, None), (bar, handle)):
            with self.subTest(type(widget).__name__):
                if at is None:
                    widget.resize(widget.sizeHint())
                    at = widget.rect()
                image = widget.grab().toImage()
                y = at.center().y()
                self.assertNotEqual(image.pixelColor(at.left(), y), T.BORDER)          # one outline: none over it
                outline = image.pixelColor(at.left() + 1, y)
                self.assertGreaterEqual(T.contrast(outline, T.BACKGROUND), 1.6)
                self.assertLess(T.contrast(outline, T.BACKGROUND), 3.0)

    def test_a_popup_has_an_outline_and_no_shadow(self):
        menu = QMenu()
        menu.addAction("About")
        menu.setAttribute(Qt.WA_DontShowOnScreen)
        menu.popup(QPoint(0, 0))
        app.processEvents()
        self.assertTrue(menu.windowFlags() & Qt.NoDropShadowWindowHint)
        image = menu.grab().toImage()
        self.assertEqual(image.pixelColor(0, image.height() // 2).name(), T.EDGE.name())
        menu.hide()

    def test_unusable_is_seen_not_read(self):
        lc = T.apca(T.unusable(T.TEXT), T.PANEL)
        self.assertGreaterEqual(lc, T.UNUSABLE_LC)
        self.assertLess(lc, T.UNUSABLE_LC + 2)

    def test_unusable_keeps_on_and_off_apart(self):
        self.assertGreater(T.apca(T.unusable(T.TEXT), T.PANEL) - T.apca(T.unusable(T.OFF), T.PANEL), 10)

    def test_the_veil_makes_text_unusable(self):
        alpha = T.veil().alpha() / 255

        def under(c):
            return QColor(*(round(x * (1 - alpha)) for x in c.getRgb()[:3]))
        lc = T.apca(under(T.TEXT), under(T.BACKGROUND))
        self.assertLessEqual(lc, T.UNUSABLE_LC)
        self.assertGreater(lc, T.UNUSABLE_LC - 3)


if __name__ == "__main__":
    unittest.main()
