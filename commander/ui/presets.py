"""The presets of one output, as the device has them, in three groups:

    the output's name   Load B/T, then Manual and Temp: this output's own, kept by the device rather than the user
    USER                the twenty slots, shared by all outputs
    FACTORY             Clear; and Rumble, on a model that has it (Model.rumble)

Under the mouse a row offers what can be done with it (actions): Select over its dot and number, where the dot
comes; for a slot also Edit and Store at its end. A click on the row itself does nothing; a double click is Select,
where Select can be clicked and is not amber: what Select warns about takes a click on Select itself. The row's
tooltip says so where it applies. An action is amber where it does more than it seems: Select where it switches
Bass/Treble on, Store where it writes an unused slot, which stays used for good, or loads the preset again on
another output. A slot's row, Clear and Rumble are also seen before anything is done with them: meanwhile the window
shows their preview over the graph (commander.ui.preview). Manual and Temp have none: their content cannot be seen
without selecting them. The row that is selected on this output carries a dot.

After the name, in a column that begins after the longest name, the row's tags, each in a place of its own, the same
in every row and on every tab: first what a slot holds beyond the factory state, then the letters of the outputs it,
Clear or Rumble is selected on (on a model with an analog input, its In first). The place of this tab's letter stays
empty: the dot shows it. While a row
shows actions at its end, it shows only its tags that apply, a space apart: the name keeps the room of the others.
A thin line before the column holds it together, through the rows that can carry tags; it stops a little short of
where they end and of a row with a ground of its own or packed tags.

    LR       Dual EQ is on: an EQ for each channel, its letters in their colours as in the top bar
    BT       Bass or Treble is not 0 dB, in the colour of Bass/Treble

Edit opens the slot in the stage and the sound column, apart from the output's EQ (the window does that). Its row
stays in sight meanwhile, as the tab of that page, on the sound column's ground: the name as it is being typed
there, then OK and Cancel, the only ways out; a click on it selects nothing. The name is amber when OK changes more
than the preset (it is selected on an output, was changed on the device meanwhile, or is unused), and its tooltip
says what: as the name in the EQ head of an output that has an earlier copy of its preset. When OK cannot be
clicked, its tooltip says why.

A row that is being written to the device says so in the place of its tags, 'storing…' in amber; that something
is being written, the status bar's lamp says. The row shows its new name at once. A dot in a row only ever means:
selected on this output. When the device reads back otherwise, the row shows what the device has and, in the place
of its tags, 'not as sent', with the difference in its tooltip, until the next action on that row. When the last
answer for a slot was incomplete, its row says 'not read' there in amber, with what the answer lacked in its
tooltip; a slot read in full before shows that reading, and when it was. Said in the column, these stay whole
whatever the length of the name, and keep the column where it is.

    (free)   the slot is unused: selecting it loads the factory state, as Clear
    (lin)    all band gains are 0 dB and no band is a High Pass or High Cut, as the device marks it

Also ChosenRow: the selected row, as the panel draws it, in the EQ head; NameEditor: the name of a preset being
edited, which takes only what the front panel can enter and says so when a key is refused; and SideTab: the tab on
the window's left edge that opens and closes this panel.

The row's actions:

    Select      the row becomes this output's source, as the device's EQ Preset Select; also when it is already,
                which loads a preset again as it is now. Amber when it changes more than the preview shows: an unused
                slot, Clear and Rumble switch Bass/Treble on where Load Bass/Treble with preset is on. Its tooltip
                says what it does.
    Edit        opens the edit stand on the slot.
    Store       this output's EQ goes into the slot.

Manual, Temp, Clear and Rumble have Select only: they are no slots.
"""

import time

from PySide6.QtCore import QEvent, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QValidator
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QToolTip, QVBoxLayout, QWidget

from ..device import params as P
from . import theme
from .widgets import ATTACHED_GAP, GROUP_STYLE, INNER_GAP, TITLE_STYLE, Action, Dot, head

MANUAL, TEMP, CLEAR, RUMBLE = 0, 1, 22, P.RUMBLE  # EQ Preset Select; Preset n is n + 1
BUILT_IN = (CLEAR, RUMBLE)                       # presets that are no slot: Select only
TAGS = {o: (tag, name) for tag, (name, o, _, _) in zip("LPI", P.OUTPUTS)}   # output address -> its letter, name
INPUT_TAG = "In"                                 # the analog input's mark, on a model that has one
CLEAR_TIP = ("The factory state, all bands 0 dB\n"
             "To reset a preset: select Clear, then Store in the row of that preset.\n")
TIPS = {MANUAL: "This output's own EQ, apart from the presets\n"
                "After standby it holds what was selected then: a preset, Temp, or itself.",
        TEMP: "A selected preset, changed\nStandby moves it into Manual.",
        CLEAR: CLEAR_TIP + "Store takes this output's Bass/Treble into the preset too.",
        RUMBLE: "A rumble filter for a turntable: a high pass at 35 Hz, and -12 dB at 20 Hz"}
CLEAR_INPUT_TIP = CLEAR_TIP + "Store sets the Bass/Treble of the preset to 0 dB."   # the input has no Bass/Treble
NAME_RULE = "Up to %d signs: letters, digits, space and %s" % (P.NAME_LENGTH, " ".join(P.NAME_MARKS))
OK_TIP = "Write this preset to the device as it is now."
STALE_TIP = "This output has an earlier copy of this preset.\nSelect it again to load it as it is now."
BUSY = {"store": "storing…", "write": "storing…"}
NOT_AS_SENT = "not as sent"
NOT_READ_MARK = "not read"
DOUBLE_CLICK_TIP = "Double-click to select it."
EDIT_TIP = "Edit this preset and its name; nothing goes to the device until OK."
EDIT_FREE_TIP = "This preset is unused: it starts as the factory state."
FOR_GOOD = ("With Clear it can later be made (lin), no different in use, but not unused again: only a reset of the "
            "whole device does that.")         # an unused slot once written
NOT_READ = "Not read from the device yet"
FACTORY = "Select loads the factory state on %s: all bands 0 dB, Dual EQ off."
RUMBLE_LOAD = "Select loads Rumble on %s: a high pass at 35 Hz, -12 dB at 20 Hz, Dual EQ off."
OWN = "Select %s on %s."                         # Manual, Temp: the output's own
ROW_HEIGHT = 24
SPACING = 6                                      # px between what a row shows
TAGS_GAP = 11                                    # px from the longest name, or its mark, to the tags; a cut name
                                                 # ends where it begins. The tags stand a pixel further from the
                                                 # line (GUIDE_GAP) than the name does: the line is their edge
FADE = 10                                        # px over which a cut name fades out, up to the gap
FADE_CLEAR = 2                                   # px at the end of the fade where nothing of the name shows
HOLDS_GAP = 8                                    # px from what a slot holds to the letters of the outputs
INK_FRINGE = 1                                   # px: ClearType tints the pixel past the ink of a letter
GUIDE_GAP = 5                                    # px from the longest name, or its mark, to the line before the tags
GUIDE_INSET = 4                                  # px the line before the tags stops short of where its rows end
DUAL_TAG, BT_TAG = "LR", "BT"
HOLDS = (DUAL_TAG, BT_TAG)
DUAL_TAG_TIP = "Dual EQ on: an EQ for each channel"
BT_TAG_TIP = ("Bass/Treble: Bass %s dB, Treble %s dB\n"
              "Select also loads it where Load Bass/Treble with preset is on.")
INDENT = 8                                       # px from a row's left edge to its dot
ACTION_EDGE = 2                                  # px from a row's edges to its actions: as above and below them


def describe(result):
    """The differences after a Store or Write, one per line: {key: (sent, actual)}."""
    def name(k):
        return k if isinstance(k, str) else "%d/%d" % k
    return "\n".join("%s: sent %s, the device has %s." % (name(k), sent, actual)
                     for k, (sent, actual) in result.items())


def mark(slot):
    """'(free)', '(lin)' or '' for a slot as read; '' while it is not read yet."""
    if slot is None:
        return ""
    if not slot["used"]:
        return "(free)"
    v = slot["vals"]
    gains = all(v.get((a, P.BANDS[b][1])) == 0 for a in (13, 14) for b in P.BANDS)
    passes = any(v.get((a, P.BANDS[b][0])) in types for a in (13, 14) for b, types in P.NO_GAIN_TYPES.items())
    return "(lin)" if gains and not passes else ""


def holds(slot):
    """{tag: its tooltip} of what a slot as read holds beyond the factory state (HOLDS); {} while it is not read
    yet, or unused."""
    if not slot or not slot["used"]:
        return {}
    v, tags = slot["vals"], {}
    if slot["dual"]:
        tags[DUAL_TAG] = DUAL_TAG_TIP
    bass, treble = v.get((13, P.BASS[0])), v.get((13, P.TREBLE[0]))
    if bass or treble:
        tags[BT_TAG] = BT_TAG_TIP % (P.to_text(P.BASS[0], bass or 0), P.to_text(P.TREBLE[0], treble or 0))
    return tags


def restyle(widget, sheet):
    """Only when the style changes: setting a style sheet restyles the widget, even the same one."""
    if widget.styleSheet() != sheet:
        widget.setStyleSheet(sheet)


def store_tip(slot, stored, output, others, bt=True):
    """What Store does, a line each. slot: its number; stored: the slot as read, or None; others: the other outputs
    that have the preset selected; bt: this output has Bass/Treble (the input has none)."""
    lines = ["Store the current EQ of %s in Preset %d, %s." % (output, slot, "Bass/Treble included" if bt else
                                                               "with Bass/Treble at 0 dB"),
             "It replaces what the preset holds; the name stays." if stored is None else
             "It replaces what the graph shows; the name stays." if stored["used"] else
             "Preset %d is unused: it becomes used, with the name it shows.\n%s" % (slot, FOR_GOOD)]
    selected = "Afterwards Preset %d is selected on %s" % (slot, output)
    lines.append(selected + (" and loaded again on %s" % " and ".join(others) if others else "") + ".")
    return "\n".join(lines)


def select_tip(value, used, current, output, load_bt, bt=True, bt_on=False):
    """What Select does on this output, a line each. value: its EQ Preset Select value; bt: this output has
    Bass/Treble (the input has none); bt_on: its Bass/Treble is on."""
    clear = value in BUILT_IN
    if clear:
        first = (RUMBLE_LOAD if value == RUMBLE else FACTORY) % output
    elif not used:
        first = "This preset is unused.\n" + FACTORY % output
    elif current:
        first = "Select it again: %s loads it as it is now." % output
    else:
        first = "Select it on %s: its EQ is loaded there." % output
    if not bt:
        return first
    if not load_bt:
        second = "Bass/Treble stays as it is: Load Bass/Treble with preset is off."
    elif clear or not used:
        second = (("Bass/Treble goes to 0 dB" if bt_on else "It also switches Bass/Treble on, at 0 dB")
                  + ": Load Bass/Treble with preset is on.")
    else:
        second = "Its Bass/Treble comes along: Load Bass/Treble with preset is on."
    return first + "\n" + second


def actions(value, stored, output, load_bt, current, others=(), has_bt=True, bt_on=False):
    """What a row's actions are now: {'select' and 'store': (enabled, tooltip, warns), 'edit': (enabled, tooltip);
    'edit' and 'store' None where the row has none}. value: its EQ Preset Select value; stored: the slot as read,
    None while not read (else not used); output: the name of this output; load_bt: Load Bass/Treble with preset on
    this output; current: selected on this output; others: the other outputs a slot is selected on; has_bt: this
    output has Bass/Treble (the input has none); bt_on: its Bass/Treble is on. Select is amber where it switches
    Bass/Treble on; Store where it writes an unused slot, or loads the preset again on another output."""
    if value in (MANUAL, TEMP):
        return {"select": (True, OWN % (P.SOURCES[value], output), False), "edit": None, "store": None}
    clear = value in BUILT_IN
    known = clear or stored is not None
    used = not clear and known and stored["used"]
    select = (known, select_tip(value, used, current, output, load_bt, has_bt, bt_on) if known else NOT_READ,
              known and not used and load_bt and has_bt and not bt_on)   # the factory state: Bass/Treble on
    if clear:
        return {"select": select, "edit": None, "store": None}
    return {"select": select,
            "edit": (known, NOT_READ if not known else EDIT_TIP if used else EDIT_TIP + "\n" + EDIT_FREE_TIP),
            "store": (True, store_tip(value - 1, stored, output, others, has_bt),
                      bool(others) or (known and not used))}


class NameValidator(QValidator):
    """Only what the front panel can enter: its signs, up to 14."""

    def validate(self, text, pos):
        return (QValidator.Acceptable if P.valid_name(text) else QValidator.Invalid), text, pos


class NameEditor(QLineEdit):
    """A preset's name being edited; Escape emits cancelled. A field as a cell of the tables: their ground, their
    grid as its edge, the accent around it while it has the focus."""

    cancelled = Signal()

    def __init__(self):
        super().__init__()
        self.setValidator(NameValidator())
        self.setToolTip(NAME_RULE)
        self.inputRejected.connect(self.explain)
        self.setStyleSheet("QLineEdit { background: %s; color: %s; border: 1px solid %s; padding: 0 3px; }"
                           " QLineEdit:focus { border-color: %s; }"
                           % (theme.CELL.name(), theme.TEXT.name(), theme.BORDER.name(), theme.ACCENT.name()))

    def explain(self):
        """A key was refused: say why, at the field."""
        QToolTip.showText(self.mapToGlobal(self.rect().bottomLeft()), NAME_RULE, self)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.cancelled.emit()
            return
        super().keyPressEvent(e)


class _Fade(QWidget):
    """Over the end of a name that is cut off: the row's ground, from clear to whole at FADE_CLEAR before its right
    edge, where the gap before the tags begins. Painted over the name, so that the name is drawn as all other text:
    under a graphics effect, Windows draws text without ClearType."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.ground = theme.BACKGROUND

    def paintEvent(self, e):
        clear = QColor(self.ground)
        clear.setAlpha(0)
        gradient = QLinearGradient(0, 0, self.width() - FADE_CLEAR, 0)
        gradient.setColorAt(0, clear)
        gradient.setColorAt(1, self.ground)
        QPainter(self).fillRect(self.rect(), gradient)


class _Guide(QWidget):
    """The row's part of the line in GRID before the tags' column, GUIDE_GAP into TAGS_GAP: ends,
    (top, bottom) px it stops short of the row's edges; None: none in this row."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.ends = None

    def set_ends(self, ends):
        if ends != self.ends:
            self.ends = ends
            self.update()

    def paintEvent(self, e):
        if self.ends is None:
            return
        top, bottom = self.ends
        p = QPainter(self)
        p.setPen(theme.GRID)
        p.drawLine(GUIDE_GAP, top, GUIDE_GAP, self.height() - 1 - bottom)
        p.end()


class _Tags(QWidget):
    """A row's tags, each in its own place among columns that are the same in every row: HOLDS, then the letters of
    the outputs (on a model with an analog input, its In first), HOLDS_GAP apart, within a group a space apart.
    Packed, while the row's actions take room at its end, only the tags that show, a space apart. Each tag that shows
    has its tooltip. A status (storing…, not as sent, not read) is said in their place, in the font of the name."""

    COLORS = {BT_TAG: theme.BT}                  # else SPIN; DUAL_TAG: a letter per channel, in its colour

    def __init__(self):
        super().__init__()
        self.setFont(theme.ui_font(8))
        self.columns = []                        # the tags in their order: HOLDS, then the outputs' letters
        self.shown = {}                          # {tag: its tooltip} of the tags that show
        self.packed = False
        self.status = None                       # (text, colour, tooltip) said in the place of the tags, or None
        self.status_font = QFont()               # the application's: as the name

    def set_status(self, status):
        if status != self.status:
            self.status = status
            self.updateGeometry()
            self.update()

    def _status_width(self):
        """px: the status as far as its ink reaches, or 0."""
        if self.status is None:
            return 0
        fm = QFontMetrics(self.status_font)
        return max(fm.horizontalAdvance(self.status[0]), fm.tightBoundingRect(self.status[0]).right() + 1) + INK_FRINGE

    def set_packed(self, packed):
        if packed != self.packed:
            self.packed = packed
            self.updateGeometry()
            self.update()

    def set_columns(self, columns):
        if list(columns) != self.columns:
            self.columns = list(columns)
            self.updateGeometry()
            self.update()

    def show_tags(self, shown):
        if shown != self.shown:
            self.shown = dict(shown)
            self.updateGeometry()                # packed, its width follows
            self.update()

    def texts(self):
        """The tags that show, in their order."""
        return [t for t in self.columns if t in self.shown]

    def _advance(self, text):
        """px: text letter by letter, as it is drawn (a letter can have a colour of its own: no kerning)."""
        return sum(self.fontMetrics().horizontalAdvance(ch) for ch in text)

    def places(self):
        """{tag: (x, width)} of every column; packed, of the tags that show."""
        fm, places, x, group = self.fontMetrics(), {}, 0, None
        for t in self.texts() if self.packed else self.columns:
            if group is not None:
                x += fm.horizontalAdvance(" ") if (t in HOLDS) == group or self.packed else HOLDS_GAP
            group = t in HOLDS
            places[t] = (x, self._advance(t))
            x += places[t][1]
        return places

    def sizeHint(self):
        """As far as the ink of the last tag reaches: a letter can reach past its advance (T)."""
        fm = self.fontMetrics()
        ends = [x + max(w, self._advance(t[:-1]) + fm.tightBoundingRect(t[-1]).right() + 1)
                for t, (x, w) in self.places().items()]
        return QSize(max(max(ends) + INK_FRINGE if ends else 0, self._status_width()), fm.height())

    def paintEvent(self, e):
        p = QPainter(self)
        fm, h = self.fontMetrics(), self.height()
        if self.status is not None:
            p.setFont(self.status_font)
            p.setPen(self.status[1])
            p.drawText(QRect(0, 0, self.width(), h), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextDontClip, self.status[0])
            p.end()
            return
        for t, (x, w) in self.places().items():
            if t not in self.shown:
                continue
            colors = [theme.LEFT, theme.RIGHT] if t == DUAL_TAG else [self.COLORS.get(t, theme.SPIN)] * len(t)
            for ch, color in zip(t, colors):
                p.setPen(color)
                p.drawText(QRect(x, 0, fm.horizontalAdvance(ch), h),
                           Qt.AlignLeft | Qt.AlignVCenter | Qt.TextDontClip, ch)   # its ink can reach past it (T)
                x += fm.horizontalAdvance(ch)
        p.end()

    def event(self, e):
        """A tag's tooltip, while the mouse is on that tag; elsewhere the row's."""
        if e.type() == QEvent.ToolTip and self.status is not None:
            if self.status[2] and e.pos().x() < self._status_width():
                QToolTip.showText(e.globalPos(), self.status[2], self, QRect(0, 0, self._status_width(), self.height()))
                return True
        elif e.type() == QEvent.ToolTip:
            x = e.pos().x()
            for t, (left, w) in self.places().items():
                if t in self.shown and left <= x < left + w:
                    QToolTip.showText(e.globalPos(), self.shown[t], self, QRect(left, 0, w, self.height()))
                    return True
        return super().event(e)


class _NameLine(QWidget):
    """A row's name and mark, then its tags, TAGS_GAP after the longest name of the panel (column). Short of room the
    name and mark give way, the tags stay whole: a name cut off ends where a name that fits would, at the gap, and
    fades out over the FADE before it. The gap stays clear: the line before the tags stands in it. Packed, the tags
    have no line before them, and the gap is SPACING, as from the name to its mark; but for a name held to the
    column, which ends there."""

    def __init__(self, name, mark, tags):
        super().__init__()
        self.name, self.mark, self.tags = name, mark, tags
        self.column = 0                          # px: the longest name and mark of the panel's rows
        self.held = False                        # the name kept to the column, cut off there: one being typed
        self.label = QWidget(self)               # name and mark, cut off at its edge
        for w in (name, mark):
            w.setParent(self.label)
        tags.setParent(self)
        self.fade = _Fade(self)
        self.guide = _Guide(self)

    def set_ground(self, color):
        """The ground of the row, which the fade takes on."""
        self.fade.ground = color
        self.fade.update()

    def text_width(self):
        """px: its name and mark."""
        width = self.name.sizeHint().width()
        if self.mark.text():
            width += SPACING + self.mark.sizeHint().width()
        return width

    def _tags(self):
        return self.tags.sizeHint().width()

    def sizeHint(self):
        width = self.column if self.held else max(self.text_width(), self.column)
        return QSize(width + TAGS_GAP + self._tags(), self.name.sizeHint().height())

    def minimumSizeHint(self):
        return QSize(self._tags() + 1, self.name.sizeHint().height())

    def refit(self):
        """After a change of name, mark or tags."""
        self.updateGeometry()
        self._place()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place()

    def _place(self):
        height, tags = self.height(), self._tags()
        room = self.width() - tags                       # for name, mark and the gap
        gap = SPACING if self.tags.packed and not self.held else TAGS_GAP   # packed, no column: as to the mark
        end = max(room - gap, 0)                         # where name and mark end at the most
        self.label.setGeometry(0, 0, end, height)
        width = self.name.sizeHint().width()
        self.name.setGeometry(0, 0, width, height)
        self.mark.setVisible(bool(self.mark.text()))    # empty, it takes no room
        self.mark.setGeometry(width + SPACING, 0, self.mark.sizeHint().width(), height)
        self.tags.setVisible(bool(tags))
        self.tags.setGeometry(room, 0, tags, height)
        self.fade.setVisible(self.text_width() > end)
        self.fade.setGeometry(end - FADE, 0, FADE, height)
        self.fade.raise_()
        self.guide.setGeometry(end, 0, TAGS_GAP, height)


class _Row(QWidget):
    def __init__(self, panel, value, slot=None, number=None):
        super().__init__()
        self.panel, self.value, self.slot = panel, value, slot
        self.setFixedHeight(ROW_HEIGHT)
        self.setAttribute(Qt.WA_StyledBackground)
        self.previewable = slot is not None or value in BUILT_IN   # has a preview: what it holds can be seen
        self.dot = Dot()                         # selected on this output
        self.busy = False                        # being written to the device
        self.edited = False                      # open in the edit stand: in sight, but its actions are not
        self.current = False                     # selected on this output
        self.tip = ""                            # its tooltip, without the line on a double click
        self.number = QLabel(str(slot or number or ""))
        self.number.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.number.setFont(theme.ui_font(8))
        self.number.setFixedWidth(self.number.fontMetrics().horizontalAdvance("21"))   # the widest number
        self.number.setStyleSheet("color: %s;" % theme.SECONDARY.name())
        self.name = QLabel()
        self.mark = QLabel()
        self.mark.setStyleSheet("color: %s;" % theme.SECONDARY.name())
        self.tags = _Tags()
        # the row's actions, while the mouse is on it: Select where the dot comes, the others at the end
        self.select, self.edit, self.store = (Action(compact=True) for _ in range(3))
        self.ok, self.cancel = Action(compact=True), Action(compact=True)    # in the edit stand
        for w, text in ((self.select, "Select"), (self.edit, "Edit"), (self.store, "Store"), (self.ok, "OK"),
                        (self.cancel, "Cancel")):
            w.setText(text)
            w.setFocusPolicy(Qt.NoFocus)         # the actions vanish on a click: the focus stays where it was
            w.hide()
        self.select.setParent(self)
        self.select.installEventFilter(self)
        self.select.clicked.connect(lambda: panel.selected.emit(self.value))
        self.edit.clicked.connect(lambda: panel.edited.emit(self.slot))
        self.store.clicked.connect(lambda: panel.stored.emit(self.slot))
        self.ok.setToolTip(OK_TIP)
        self.cancel.setToolTip("Leave the preset on the device as it is.")
        self.ok.clicked.connect(lambda: panel.finished.emit(True))
        self.cancel.clicked.connect(lambda: panel.finished.emit(False))
        # the dot and the number, as wide as Select over them, which starts nearer the row's edge
        self.lead = QWidget()
        self.select.ensurePolished()
        self.lead.setFixedWidth(self.select.sizeHint().width() - (INDENT - ACTION_EDGE))
        lead_lay = QHBoxLayout(self.lead)
        lead_lay.setContentsMargins(0, 0, 0, 0)
        lead_lay.setSpacing(0)
        lead_lay.addWidget(self.dot)
        lead_lay.addStretch()
        lead_lay.addWidget(self.number)
        # name and mark give way to the tags, and to the actions at the end, whatever the font
        self.line = _NameLine(self.name, self.mark, self.tags)
        self.label = self.line.label
        lay = QHBoxLayout(self)
        lay.setContentsMargins(INDENT, 0, ACTION_EDGE, 0)
        lay.setSpacing(SPACING)
        for w in (self.lead, self.line):
            lay.addWidget(w)
        lay.addStretch(1)
        for w in (self.edit, self.store, self.ok, self.cancel):
            lay.addWidget(w)
        self.select.raise_()                     # over the dot and the number

    def resizeEvent(self, e):
        super().resizeEvent(e)
        size = self.select.sizeHint()
        self.select.setGeometry(ACTION_EDGE, (self.height() - size.height()) // 2, size.width(), size.height())

    def show_actions(self, actions):
        """The row's actions while the mouse is on it, as actions() gives them; None: none."""
        actions = actions or {}
        for key in ("select", "edit", "store"):
            w, state = getattr(self, key), actions.get(key)
            w.setVisible(state is not None)
            if state is None:
                continue
            w.setEnabled(state[0])
            w.setToolTip(state[1])
            if key != "edit":
                w.warn(state[2])
        self.pack()
        self.panel.place_guides()
        self.set_tip(self.tip)

    def pack(self):
        """The tags packed while actions show at the row's end: the name has the room the empty places took."""
        self.tags.set_packed(any(w.isVisibleTo(self) for w in (self.edit, self.store, self.ok, self.cancel)))
        self.line.refit()

    def set_tip(self, tip):
        """The row's tooltip; while its actions are shown, with the line on a double click where it applies."""
        self.tip = tip
        self.setToolTip(tip + ("\n" + DOUBLE_CLICK_TIP if self.double_clickable() else ""))

    def double_clickable(self):
        """A double click is Select: where Select is shown, can be clicked and is not amber."""
        return self.select.isVisibleTo(self) and self.select.isEnabled() and not self.select.warns

    def eventFilter(self, obj, e):
        if obj is self.select and e.type() in (QEvent.Enter, QEvent.Leave):
            self.panel.aimed.emit(self.value, e.type() == QEvent.Enter)
        return False

    def enterEvent(self, e):
        if self.isEnabled() and not self.edited:
            self.panel.entered.emit(self.value)

    def mouseDoubleClickEvent(self, e):
        """Select, where it applies (double_clickable). A double click on Select itself is one Select: the first
        click hides it."""
        if e.button() == Qt.LeftButton and self.double_clickable():
            self.panel.selected.emit(self.value)

    def set_state(self, name, named, mark, current, tags, enabled, busy="", issue="", edited=False, ok=False,
                  warning="", ok_tip="", unread="", held=None):
        """tags: [(letter, name)] of the other outputs it is selected on; busy: the verb while this row is written to
        the device; issue: how it read back otherwise; unread: why its last answer was not read; these three are said
        in the place of its tags. edited: open in the edit stand, with name as it is being typed; ok: whether OK can
        write it now, else ok_tip says why; warning: what OK changes beyond the preset; held: {tag: its tooltip} of
        what it holds (holds()), not shown while it is edited: the edit stand shows what it will hold."""
        self.name.setText(name)
        self.name.setProperty("named", named)
        plain = theme.TEXT if named and (mark != "(free)" or edited) else theme.SPIN
        restyle(self.name, "color: %s;" % (theme.WARN if edited and warning else plain).name())
        self.label.setToolTip(warning if edited else "")   # not on the amber name: its tooltip would be amber too
        self.plain_mark = mark                   # (free) or (lin)
        self.mark.setText("" if edited else mark)
        status = busy or ("" if edited else NOT_AS_SENT if issue else NOT_READ_MARK if unread else "")
        self.tags.set_status((status, theme.WARN if busy or not issue else theme.BAD, "" if busy else issue or unread)
                             if status else None)
        self.busy, self.edited = bool(busy), edited
        self.line.held = edited                  # the column moves at OK; the name field shows it whole
        self.dot.set(theme.TEXT) if current else self.dot.clear()
        self.current = current
        self.ground()
        for w in (self.ok, self.cancel):
            w.setVisible(edited and not busy)
        self.ok.setEnabled(ok)
        self.ok.setToolTip(ok_tip if not ok and ok_tip else OK_TIP)
        where = ("Also selected on " if current else "Selected on ") + " and ".join(name for _, name in tags)
        self.tags.show_tags({**({} if edited else held or {}), **{tag: where for tag, _ in tags}})
        self.pack()
        self.setEnabled(enabled or edited)

    def ground(self):
        """As the tab of the edit stand: the ground of that page; else selected or not. The fade of a cut name
        takes it on."""
        ground = theme.BACKGROUND if self.edited else theme.CHOSEN if self.current else None
        restyle(self, "_Row { background: %s; border-radius: 3px; }" % (ground.name() if ground else "transparent"))
        self.line.set_ground(ground or theme.BACKGROUND)                    # transparent: the panel's


class PresetPanel(QWidget):
    selected = Signal(int)                       # Select in a row: its EQ Preset Select value
    edited = Signal(int)                         # Edit in a slot's row: the slot number
    stored = Signal(int)                         # Store in a slot's row: the slot number
    aimed = Signal(int, bool)                    # the mouse came on (True) or left the Select of a row: its value
    finished = Signal(bool)                      # OK (True) or Cancel in the edit stand
    entered = Signal(int)                        # the mouse came on a row: its EQ Preset Select value

    def __init__(self, load_bt):
        super().__init__()
        title = QLabel("PRESETS")
        title.setStyleSheet(TITLE_STYLE)
        self.rows = {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(head(title))
        self.output_title = self._group(lay, "")              # the output's name, as its tab
        self.load_bt_row = head(load_bt)                       # per output, and about what Select does here
        lay.addWidget(self.load_bt_row)
        lay.addSpacing(ATTACHED_GAP)
        for value in (MANUAL, TEMP):
            self._add(lay, _Row(self, value))
        self._group(lay, "USER")
        for n in range(1, 21):
            self._add(lay, _Row(self, n + 1, n))
        self._group(lay, "FACTORY")
        self._add(lay, _Row(self, CLEAR, number=21))           # RME counts Clear as the 21st entry, Rumble the 22nd
        self._add(lay, _Row(self, RUMBLE, number=22))
        self.rows[RUMBLE].hide()
        lay.addStretch()
        # the groups of rows that can carry tags: USER, FACTORY
        self.guided = [[self.rows[n + 1] for n in range(1, 21)], [self.rows[CLEAR], self.rows[RUMBLE]]]

    def place_guides(self):
        """The line before the tags' column, per group of rows that can carry tags: through each row but one with a
        ground of its own (selected or edited) or with its tags packed, GUIDE_INSET short of where its rows end."""
        for group in self.guided:
            rows = [r for r in group if not r.isHidden()]
            on = [not (r.current or r.edited or r.tags.packed) for r in rows]
            for i, row in enumerate(rows):
                row.line.guide.set_ends(((0 if i and on[i - 1] else GUIDE_INSET),
                                         (0 if i + 1 < len(rows) and on[i + 1] else GUIDE_INSET)) if on[i] else None)

    def _add(self, lay, row):
        self.rows[row.value] = row
        row.set_tip(TIPS.get(row.value, "Shared by all outputs"))
        lay.addWidget(row)

    @staticmethod
    def _group(lay, name):
        """The title of a group, as in the output panel."""
        title = QLabel(name)
        title.setStyleSheet(GROUP_STYLE)
        lay.addSpacing(INNER_GAP)
        lay.addWidget(head(title))
        lay.addSpacing(ATTACHED_GAP)
        return title

    def refresh(self, state, output, slots, ready, operation=None, issues=None, editing=None, tags=None, unread=None,
                read_at=None):
        """state: the session's; output: (name, address, left, right) of this tab; slots: as read; unread: {slot: why
        its last answer was not read}; read_at: {slot: when it was last read in full, as time.time()}; operation: the
        Store or Write under way (Session.operation); issues: {slot: how it read back otherwise}; editing: the slot
        open in the edit stand, its name as typed, whether OK can write it now, what OK changes beyond the preset,
        and why OK cannot be clicked; or None; tags: {output address: (its mark, its name)} of the outputs a preset
        shows it is selected on (default TAGS). Nothing can be clicked while not ready, while an operation is under
        way, or while a slot is edited."""
        name, out, left, _ = output
        tags_of = TAGS if tags is None else tags
        self.output_title.setText(name.upper())
        self.load_bt_row.setVisible(P.has_bt(out))             # the input has no Bass/Treble
        self.rows[CLEAR].set_tip(TIPS[CLEAR] if P.has_bt(out) else CLEAR_INPUT_TIP)
        issues, unread, read_at = issues or {}, unread or {}, read_at or {}
        enabled = ready and operation is None and editing is None
        chosen = {o: state.get((l, P.EQ_PRESET_SELECT)) for _, o, l, _ in P.CHANNELS if o in tags_of}
        columns = HOLDS + tuple(tag for tag, _ in tags_of.values())
        for value, row in self.rows.items():
            row.tags.set_columns(columns)
            busy, edited = "", editing is not None and editing[0] == row.slot
            if row.slot is None:
                name, named, m = P.SOURCES[value], True, ""
            else:
                s = slots.get(row.slot)
                name = s["name"].strip() if s else ""
                if operation is not None and operation[1] == row.slot:
                    busy = BUSY[operation[0]]
                    if operation[2] is not None:
                        name = operation[2].strip()               # the new name, at once
                elif edited:
                    name = editing[1]
                named = bool(name)
                name = name or ("Preset %d" % row.slot if s is None and not edited else "no name")
                m = mark(s)
            shared = row.slot is not None or value in BUILT_IN
            tags = [tags_of[o] for o, v in chosen.items() if o != out and v == value] if shared else []
            why = unread.get(row.slot, "") if row.slot is not None else ""
            if why and row.slot in slots and row.slot in read_at:
                why += "\nShown as read at %s" % time.strftime("%H:%M:%S", time.localtime(read_at[row.slot]))
            row.set_state(name, named and (ready or edited), m, ready and chosen.get(out) == value, tags, enabled,
                          busy, describe(issues[row.slot]) if row.slot in issues else "", edited,
                          *(editing[2:] if edited else (False, "", "")), unread=why,
                          held=holds(slots.get(row.slot)) if row.slot is not None else None)
        if editing is None:                      # in the edit stand the column stays: a name being typed moves it at OK
            column = max(row.line.text_width() for row in self.rows.values() if not row.isHidden())
            for row in self.rows.values():
                if row.line.column != column:
                    row.line.column = column
                    row.line.refit()
        self.place_guides()


class ChosenRow(QWidget):
    """What this output's EQ is loaded from, drawn as its row in the presets panel: the dot, the number, the name
    and (free) or (lin), on the background of a selected row. Not its tags, nor 'storing…' or 'not as sent': those
    stay in the panel. Its own: the name in amber when this output has an earlier copy of the preset, which is about
    this output rather than the slot."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(ROW_HEIGHT)
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet("ChosenRow { background: %s; border-radius: 3px; }" % theme.CHOSEN.name())
        self.dot = Dot()
        self.dot.set(theme.TEXT)
        self.number = QLabel()
        self.number.setFont(theme.ui_font(8))
        self.number.setStyleSheet("color: %s;" % theme.SECONDARY.name())
        self.name = QLabel()
        self.mark = QLabel()
        self.mark.setStyleSheet("color: %s;" % theme.SECONDARY.name())
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 0, 8, 0)
        lay.setSpacing(SPACING)
        for w in (self.dot, self.number, self.name, self.mark):
            lay.addWidget(w)

    def copy(self, row, stale=False):
        """The look of this row of the panel, or nothing (None); stale: this output has an earlier copy of it."""
        self.setVisible(row is not None)
        if row is None:
            return
        self.number.setText(row.number.text())
        self.number.setVisible(bool(row.number.text()))
        self.name.setText(row.name.text())
        self.name.setStyleSheet("color: %s;" % theme.WARN.name() if stale else row.name.styleSheet())
        self.setToolTip(STALE_TIP if stale else "")
        self.mark.setText(row.plain_mark)
        self.mark.setVisible(bool(row.plain_mark))


class SideTab(QWidget):
    """A tab on the window's left edge, its text upright from bottom to top; open: its panel is shown."""

    toggled = Signal(bool)

    def __init__(self, text):
        super().__init__()
        self.text, self.open = text, False
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Show or hide the %s." % text.lower())

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(fm.height() + 14, fm.horizontalAdvance(self.text) + 28)

    def minimumSizeHint(self):
        return self.sizeHint()                   # in a narrow window the graph gives way, not the tab

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.set_open(not self.open)

    def set_open(self, on):
        self.open = on
        self.update()
        self.toggled.emit(on)

    def text_color(self):
        color = theme.TEXT if self.open else theme.LABEL
        return color if self.isEnabled() else theme.unusable(color)

    def paintEvent(self, e):
        p = QPainter(self)
        if self.open and self.isEnabled():
            p.fillRect(self.width() - 2, 0, 2, self.height(), theme.ACCENT)
        p.setPen(self.text_color())
        p.translate(0, self.height())
        p.rotate(-90)
        p.drawText(QRect(0, 0, self.height(), self.width()), Qt.AlignCenter, self.text)
