"""Dark look: Qt's Fusion style with tooltips that wait, a dark palette, a neutral accent, and a colour for each part
of the sound.

Every neutral here is a step on one ladder: one hue and one chroma in OKLCH, a lightness per step. The grounds are
four levels of height, in equal steps: DISPLAY, BACKGROUND, PANEL (also CELL and CHOSEN) and RAISED. A role has the
step it needs on every ground it stands on: WCAG 2.2 as the floor (text 4.5:1, an outline that shows a control or
its state, and a line to read against, 3:1), APCA as the aim for text that is read (TEXT Lc 90, LABEL 75,
SECONDARY 60). Without a norm: GRID and DISPLAY_GRID, lines that only separate; RIM, the quiet outline of what is
off and of an action, which its name and face show; EDGE, the outline of a popup round its face. The parts of the
sound: LEFT, RIGHT, SHARED and BT at OKLCH L 0.78 and C 0.10, apart in hue; LOUDNESS ivory, L 0.86 and C 0.04.
tests/test_theme.py holds every colour here to its norm. The graphs step back by opacity (commander.ui.graph).

A control answers five questions, each in a channel of its own:
    kind        what is it?                 its form: an action a box with a face (RAISED); a switch a pill with
                                            a dot; an option a track with a knob; segments boxes side by side; a
                                            field a face (CELL) with arrows (SPIN); a tab; a popup a face (PANEL)
                                            with an outline (EDGE), without a shadow
    control     can I use it?               the cursor, a face under the mouse (RAISED), the arrows; fixed by
                                            another setting: neither; not now: unusable() over all of it, its
                                            value still showing
    value       what does it do?            its content and its outline: on in TEXT or the colour of its part,
                                            the outline lit (SECONDARY or that colour); off, or a value that does
                                            nothing, in OFF, the outline quiet (RIM); a part that is off in a
                                            control that is on (a channel in EQ L R) in PART_OFF, apart from the
                                            colours of the parts; on but without effect now faded(), the outline
                                            dashed; of the values shown together, the one that holds in bold.
                                            What a panel shows (its page, a filter) is a value: a Segmented, not
                                            a tab
    attention   is there something to know? WARN, BAD (also as a frame of 2 px), GOOD, over the value's colour
    place       where am I?                 ACCENT as a mark (the line under the tab, the bar of a side tab); what
                                            is selected on SELECTION; the cell where the keys work (focus())
RAISED is only kind and control. Further rules: frame(), the frame of what a handle changes; veil(), over what is
out of reach."""

import functools
import math

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QProxyStyle, QStyle, QWidget

HUE, CHROMA = 248, 0.006          # the ladder of neutrals, in OKLCH


def _linear(x):
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def _encoded(x):
    x = min(max(x, 0.0), 1.0)
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def _oklab(color):
    r, g, b = (_linear(c / 255) for c in color.getRgb()[:3])
    l, m, s = (v ** (1 / 3) for v in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
                                      0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
                                      0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _from_oklab(lightness, a, b):
    l, m, s = ((lightness + x * a + y * b) ** 3 for x, y in ((0.3963377774, 0.2158037573),
                                                            (-0.1055613458, -0.0638541728),
                                                            (-0.0894841775, -1.2914855480)))
    rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
           -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    return QColor(*(round(_encoded(c) * 255) for c in rgb))


def oklch(lightness, chroma=CHROMA, hue=HUE):
    """A colour from OKLCH; with the defaults a step on the ladder of neutrals."""
    return _from_oklab(lightness, chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue)))


def mix(color, ground, f):
    """color moved toward ground by the fraction f, in OKLab."""
    c, g = _oklab(color), _oklab(ground)
    return _from_oklab(*(x + (y - x) * f for x, y in zip(c, g)))


def contrast(a, b):
    """The WCAG 2 contrast ratio."""
    la, lb = (sum(w * _linear(c / 255) for w, c in zip((0.2126, 0.7152, 0.0722), x.getRgb()[:3])) for x in (a, b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def apca(text, ground):
    """APCA Lc (0.0.98G) of text on ground, without its sign."""
    def y(color):
        v = sum(w * (c / 255) ** 2.4 for w, c in zip((0.2126729, 0.7151522, 0.0721750), color.getRgb()[:3]))
        return v + (0.022 - v) ** 1.414 if v < 0.022 else v
    t, g = y(text), y(ground)
    if abs(g - t) < 0.0005:
        return 0.0
    s = (g ** 0.56 - t ** 0.57) * 1.14 if g > t else (g ** 0.65 - t ** 0.62) * 1.14
    return 0.0 if abs(s) < 0.1 else (abs(s) - 0.027) * 100


# the grounds: four levels of height
DISPLAY = oklch(0.18)             # the graphs, as the device's display
BACKGROUND = oklch(0.23)          # the window: panels, the top bar, the heads of the tables
PANEL = oklch(0.28)               # a surface: tabs, status bar, tooltip, popup; a cell, stepper, track
RAISED = oklch(0.33)              # the face of an action, a segment that is on; under the mouse
CELL = PANEL
CHOSEN = PANEL                    # the background of the preset selected on this output
# text, at rest on DISPLAY, BACKGROUND and PANEL
TEXT = oklch(0.934)               # values, what is on: APCA Lc 90
LABEL = oklch(0.861)              # titles, names, tabs, actions, the arrows of a stepper: Lc 75
SECONDARY = oklch(0.78)           # what supports: group titles, numbers, notes, axis values, units: Lc 60
BUTTON_TEXT = LABEL               # the name of an action
SPIN = LABEL                      # a spinner that can go further
OFF = oklch(0.696)                # a setting that is off, a part out of the path, a value that does nothing:
                                  # Lc 45 at rest, 4.5:1 on every ground
# lines
BORDER = oklch(0.549)             # the outline of a control: 3:1 on every ground at rest
REFERENCE = BORDER                # a line to read values against: the 0 dB line
PART_OFF = BORDER                 # a part that is off in a control that is on, beside a part in its colour: a channel
                                  # in EQ L R; 3:1 at rest, Lc 30 below every colour of a part
EDGE = oklch(0.45)                # the outline of a popup, round its face (PANEL): where it ends
GRID = oklch(0.35)                # what separates: lines between panels, round a tooltip
RIM = GRID                        # the quiet outline of what is off, and of an action
DISPLAY_GRID = oklch(0.31)        # the grid of a graph
ACCENT = LABEL                    # where one is: the line under the tab, the bar of the open side tab
SELECTION = oklch(0.38)           # the ground of what is selected: a menu item, text, a row; every colour of text 4.5:1
UNUSABLE_LC = 30                  # APCA Lc of TEXT made unusable, on PANEL
FADED_RATIO = 4.5                 # WCAG ratio of a colour faded, on RAISED
FRAME_RATIO = 3.0                 # WCAG ratio of the frame of what a handle changes, on CELL
LEFT = QColor("#79c0f1")          # blue: the left channel
RIGHT = QColor("#e7a875")         # apricot: the right channel, opposite left on the colour wheel
SHARED = QColor("#ef9ca9")        # rose: one EQ for both channels (Dual EQ off)
BT = QColor("#60ccc5")            # turquoise: Bass/Treble, shared by both channels, in the graph and its switch
LOUDNESS = QColor("#d9d1b4")      # ivory: Loudness, an effect apart with a graph of its own
WARN = QColor("#f0b21b")          # amber: busy, waiting, attention
BAD = QColor("#e0503c")           # read-back differs from what was sent
GOOD = QColor("#4cc46a")
SENT = QColor("#b9a2f2")          # violet: a MIDI message Commander sent
RECEIVED = QColor("#b5d67a")      # lime: a MIDI buffer Commander received
HEADER_PADDING = 8                # px left and right of a column header's text
TAB_LINE = 2                      # px: the line under the chosen tab


def _furthest(color, ground, keeps):
    """The fraction toward ground, found to a thousandth, as far as keeps(mixed) still holds."""
    lo, hi = 0.0, 1.0
    for _ in range(10):
        f = (lo + hi) / 2
        lo, hi = (f, hi) if keeps(mix(color, ground, f)) else (lo, f)
    return lo


@functools.lru_cache(maxsize=None)
def _faded(rgb):
    color = QColor(*rgb)
    return mix(color, RAISED, _furthest(color, RAISED, lambda c: contrast(c, RAISED) >= FADED_RATIO))


def faded(color):
    """On, but without effect now (bypassed, or not in use): its own colour toward the ground, as far as it stays
    readable on the lightest ground it stands on."""
    return QColor(_faded(color.getRgb()[:3]))


@functools.lru_cache(maxsize=None)
def _unusable_fraction():
    return _furthest(TEXT, PANEL, lambda c: apca(c, PANEL) >= UNUSABLE_LC)


def unusable(color, ground=None):
    """What cannot be used now: its colour toward its ground (PANEL unless given), by one fraction for every
    colour, so that on and off still show."""
    return mix(color, PANEL if ground is None else ground, _unusable_fraction())


@functools.lru_cache(maxsize=None)
def veil():
    """Black over what is out of reach while a preset is edited, as opaque as makes TEXT under it unusable on
    BACKGROUND."""
    def under(color, alpha):
        return QColor(*(round(c * (1 - alpha / 255)) for c in color.getRgb()[:3]))
    alpha = next(a for a in range(256) if apca(under(TEXT, a), under(BACKGROUND, a)) <= UNUSABLE_LC)
    return QColor(0, 0, 0, alpha)


def focus(color, chosen=False):
    """The ground of the cell where the keys work, in its channel's colour; chosen: the chosen cell of a table
    without the focus, half of it."""
    ground = color.darker(300)
    return mix(ground, CELL, 0.5) if chosen else ground


@functools.lru_cache(maxsize=None)
def _frame(rgb):
    color = QColor(*rgb)
    return mix(color, CELL, _furthest(color, CELL, lambda c: contrast(c, CELL) >= FRAME_RATIO))


def frame(color):
    """The frame of what a handle changes: its band's colour toward the cell, as far as it stays an outline."""
    return QColor(_frame(color.getRgb()[:3]))


def _outline(painter, rect, option, radius=2.0):
    """The outline of a control Qt draws, as the outline of a control here: BORDER, SECONDARY under the mouse;
    without an option, a popup's: EDGE."""
    color = EDGE
    if option is not None:
        color = SECONDARY if option.state & QStyle.State_MouseOver else BORDER
        color = color if option.state & QStyle.State_Enabled else unusable(color)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(color, 1))
    painter.setBrush(Qt.NoBrush)
    painter.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
    painter.restore()


def _check_box(painter, option):
    """A check box: the outline of a control on CELL, the check in the option's Text colour."""
    usable = (lambda c: c) if option.state & QStyle.State_Enabled else unusable
    r = QRectF(option.rect).adjusted(0.5, 0.5, -0.5, -0.5)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(CELL)
    painter.setPen(QPen(usable(SECONDARY if option.state & QStyle.State_MouseOver else BORDER), 1))
    painter.drawRoundedRect(r, 2, 2)
    mark = usable(option.palette.color(QPalette.Text))
    if option.state & QStyle.State_On:
        path = QPainterPath(QPointF(r.left() + r.width() * 0.22, r.top() + r.height() * 0.52))
        path.lineTo(QPointF(r.left() + r.width() * 0.42, r.top() + r.height() * 0.72))
        path.lineTo(QPointF(r.left() + r.width() * 0.78, r.top() + r.height() * 0.3))
        painter.strokePath(path, QPen(mark, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    elif option.state & QStyle.State_NoChange:
        y = r.center().y()
        painter.setPen(QPen(mark, 1.6, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(r.left() + r.width() * 0.25, y), QPointF(r.right() - r.width() * 0.25, y))
    painter.restore()


class _Style(QProxyStyle):
    """Fusion, with each tooltip waiting for the mouse to rest, also right after another: using the controls does not
    bring up one tooltip after the other. The check box, and the outline of a line edit, combo box, push button,
    scroll bar handle and popup, as the controls here."""

    def styleHint(self, hint, option=None, widget=None, data=None):
        if hint == QStyle.SH_ToolTip_FallAsleepDelay:
            return 0
        return super().styleHint(hint, option, widget, data)

    def pixelMetric(self, metric, option=None, widget=None):
        if metric == QStyle.PM_MenuPanelWidth:
            return 1                             # the items inside the outline, also the one under the mouse
        return super().pixelMetric(metric, option, widget)

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PE_IndicatorCheckBox:
            _check_box(painter, option)
            return
        super().drawPrimitive(element, option, painter, widget)
        if element in (QStyle.PE_FrameLineEdit, QStyle.PE_PanelButtonCommand):
            _outline(painter, option.rect, option)
        elif element in (QStyle.PE_FrameMenu, QStyle.PE_PanelMenu):
            if element == QStyle.PE_PanelMenu:
                painter.fillRect(option.rect, PANEL)
            _outline(painter, option.rect, None, 0)

    def drawComplexControl(self, control, option, painter, widget=None):
        super().drawComplexControl(control, option, painter, widget)
        if control == QStyle.CC_ComboBox and option.frame:
            _outline(painter, option.rect, option)
        elif control == QStyle.CC_ScrollBar:
            _outline(painter, self.subControlRect(control, option, QStyle.SC_ScrollBarSlider, widget), option, 0)


class _Popups(QObject):
    """A popup window (a menu, the list of a combo box) without the drop shadow of the platform: its outline
    shows where it ends."""

    def eventFilter(self, obj, e):
        if (e.type() == QEvent.Polish and isinstance(obj, QWidget) and obj.isWindow()
                and obj.windowType() == Qt.Popup and not obj.testAttribute(Qt.WA_WState_Created)):
            obj.setWindowFlags(obj.windowFlags() | Qt.NoDropShadowWindowHint)
        return False


_POPUPS = _Popups()


def apply(app):
    app.setStyle(_Style("Fusion"))
    app.installEventFilter(_POPUPS)                     # once: Qt keeps one entry per filter
    p = QPalette()
    p.setColor(QPalette.Window, BACKGROUND)
    p.setColor(QPalette.WindowText, TEXT)
    p.setColor(QPalette.Base, CELL)
    p.setColor(QPalette.AlternateBase, PANEL)
    p.setColor(QPalette.Text, TEXT)
    p.setColor(QPalette.Button, PANEL)
    p.setColor(QPalette.ButtonText, TEXT)
    p.setColor(QPalette.ToolTipBase, PANEL)
    p.setColor(QPalette.ToolTipText, TEXT)
    p.setColor(QPalette.Highlight, SELECTION)
    p.setColor(QPalette.HighlightedText, TEXT)
    p.setColor(QPalette.PlaceholderText, SECONDARY)
    for role, color in ((QPalette.Light, RAISED), (QPalette.Midlight, RAISED), (QPalette.Mid, BACKGROUND),
                        (QPalette.Dark, BACKGROUND), (QPalette.Shadow, DISPLAY)):   # as Fusion shades from them
        p.setColor(role, color)
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, unusable(TEXT))
    app.setPalette(p)
    app.setStyleSheet("""
        QToolTip { color: %(text)s; background: %(panel)s; border: 1px solid %(grid)s; }
        QTabBar::tab { background: %(panel)s; color: %(label)s; padding: 7px 16px; border: none;
                       border-bottom: %(tab_line)dpx solid transparent; }
        QTabBar::tab:selected { color: %(text)s; border-bottom: %(tab_line)dpx solid %(accent)s; }
        QTabBar::tab:disabled { color: %(unusable)s; }
        QTableView { gridline-color: %(grid)s; border: none; }
        QHeaderView::section { background: %(background)s; color: %(label)s; border: none; padding: 4px %(pad)dpx; }
        QTableCornerButton::section { background: %(background)s; border: none; }
        QStatusBar { background: %(panel)s; color: %(label)s; border-top: 1px solid %(grid)s; }
        QStatusBar::item { border: none; }
        QRadioButton { spacing: 3px; }
        QRadioButton::indicator { width: 12px; height: 12px; border-radius: 7px; border: 1px solid %(border)s;
                                  background: %(cell)s; }
        QRadioButton::indicator:hover { border-color: %(label)s; }
        QRadioButton::indicator:checked { background: qradialgradient(cx: 0.5, cy: 0.5, radius: 0.5, fx: 0.5, fy: 0.5,
            stop: 0 %(text)s, stop: 0.45 %(text)s, stop: 0.55 %(cell)s, stop: 1 %(cell)s); }
    """ % dict(text=TEXT.name(), panel=PANEL.name(), grid=GRID.name(), label=LABEL.name(), accent=ACCENT.name(),
               unusable=unusable(LABEL).name(), border=BORDER.name(), cell=CELL.name(),
               background=BACKGROUND.name(), pad=HEADER_PADDING, tab_line=TAB_LINE))


def ui_font(size):
    """The application's font at another size: for what labels, as the values along a graph's axes."""
    f = QFont(QGuiApplication.font())
    f.setPointSizeF(size)
    return f


def mono_font(size=11):
    """For values one sets: the cells of the tables."""
    f = QFont("Consolas")
    if not QFontDatabase.hasFamily("Consolas"):
        f = QFontDatabase.systemFont(QFontDatabase.FixedFont)
    f.setPointSizeF(size)
    return f
