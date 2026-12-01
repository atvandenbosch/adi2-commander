"""The presets panel against the simulator: closed until its tab opens it, its groups, the slots as the device has them,
(free) and (lin), what a slot holds beyond the factory state (LR, BT), Select, Store and Edit in a row under the mouse,
Load B/T, and where else a slot is selected. The actions and the preview themselves: test_preview; the edit stand:
test_edit."""

import unittest

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QHelpEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QToolTip

from commander.device import params as P
from commander.ui import theme
from commander.ui.presets import (BT_TAG, BT_TAG_TIP, CLEAR, DUAL_TAG, DUAL_TAG_TIP, EDIT_FREE_TIP, EDIT_TIP,
                                  GUIDE_GAP, GUIDE_INSET, MANUAL, STALE_TIP, TAGS_GAP, mark)
from commander.ui.widgets import Dot
from tests.gui import WindowTest, hover, tab


class PresetPanel(WindowTest):
    def setUp(self):
        super().setUp()
        self.wait(lambda: len(self.session.slots) == 20)
        self.win.presets_tab.set_open(True)
        self.spin(50)

    def wait(self, done, limit=12000):
        for _ in range(limit // 100):
            if done():
                return
            self.spin(100)
        self.fail("still waiting after %d ms" % limit)

    def row(self, value):
        return self.win.presets.rows[value]

    def name(self, slot):
        return bytes(self.sim.slots[slot]["name"]).split(b"\0")[0].decode()

    def status_tip(self, row):
        """The tooltip over the status of a row, as Qt shows it: its text and the colour of its text."""
        tags = row.tags
        p = QPoint(1, tags.height() // 2)
        QApplication.sendEvent(tags, QHelpEvent(QEvent.ToolTip, p, tags.mapToGlobal(p)))
        QApplication.processEvents()
        tip = [t for t in QApplication.allWidgets() if t.metaObject().className() == "QTipLabel"][-1]
        tip.ensurePolished()
        shown = (QToolTip.text() if QToolTip.isVisible() else "", tip.palette().color(tip.foregroundRole()).name())
        QToolTip.hideText()
        return shown

    def hovered(self, value):
        """This row under the mouse: its actions shown."""
        hover(self.win, self.row(value))
        self.spin(20)
        self.assertIs(self.win.hovered_row, self.row(value))
        return self.row(value)

    def test_closed_until_its_tab_opens_it(self):
        self.win.presets_tab.set_open(False)
        self.spin(50)
        self.assertFalse(self.win.presets_area.isVisible())
        QTest.mouseClick(self.win.presets_tab, Qt.LeftButton)
        self.assertTrue(self.win.presets_area.isVisible())

    def test_the_output_its_own_then_user_and_factory(self):
        y = lambda w: w.mapTo(self.win.presets, w.rect().topLeft()).y()          # noqa: E731
        panel = self.win.presets
        titles = {t.text(): t for t in panel.findChildren(type(panel.output_title)) if t.text().isupper()}
        self.assertEqual(panel.output_title.text(), "LINE OUT")                 # the name of the tab
        order = [titles["LINE OUT"], self.win.load_bt, self.row(MANUAL), titles["USER"], self.row(2),
                 titles["FACTORY"], self.row(CLEAR)]
        self.assertEqual(sorted(order, key=y), order)
        self.win.tabs.setCurrentIndex(tab(9))
        self.assertEqual(panel.output_title.text(), "PHONES 3/4 · IEM")

    def test_the_slots_as_the_device_has_them(self):
        self.assertEqual(self.row(2).name.text(), "EQ Preset 1")              # without the device's leading spaces
        self.assertEqual([self.row(n + 1).mark.text() for n in range(1, 21)],
                         ["(lin)", "", "(lin)", "(lin)"] + ["(free)"] * 14 + ["(lin)", "(lin)"])
        self.assertTrue(self.row(MANUAL).dot.on)                              # Line Out: Manual
        self.assertEqual(self.row(MANUAL).dot.color, theme.TEXT)              # a value of the device
        self.assertFalse(self.row(2).dot.on)

    def test_numbers_and_tags_in_the_app_font(self):
        family = QApplication.font().family()                                 # labels, not values one sets
        row = self.row(3)
        self.assertEqual([w.font().family() for w in (row.number, row.tags, self.win.source.number)], [family] * 3)

    def test_lin_is_all_gains_zero_and_no_pass_filter(self):
        flat = self.session.slots[1]

        def changed(key, value):
            return mark(dict(flat, vals=flat["vals"] | {key: value}))
        self.assertEqual(mark(flat), "(lin)")
        self.assertEqual(changed((13, 8), 1000), "(lin)")                     # another frequency, gain 0
        self.assertEqual(changed((13, 9), 20), "(lin)")                       # another Q
        self.assertEqual(changed((13, 21), 6), "(lin)")                       # Bass +3 dB
        self.assertEqual(changed((14, 7), -2), "")                            # a gain, right
        self.assertEqual(changed((14, 3), 2), "")                             # band 1 High Pass, right
        self.assertEqual(changed((13, 16), 2), "")                            # band 5 High Cut
        self.assertEqual(mark(None), "")                                      # not read yet

    def test_what_a_slot_holds_beyond_the_factory_state(self):
        slots = self.session.slots
        slots[2] = dict(slots[2], dual=1, vals=slots[2]["vals"] | {(13, P.BASS[0]): 13})      # Preset 2
        slots[1] = dict(slots[1], vals=slots[1]["vals"] | {(13, P.TREBLE[0]): -4})            # Preset 1, (lin)
        self.win.refresh_presets()
        dual, flat = self.row(3).tags, self.row(2).tags
        self.assertEqual(dual.shown, {DUAL_TAG: DUAL_TAG_TIP, BT_TAG: BT_TAG_TIP % ("6.5", "0.0")})
        self.assertEqual((self.row(2).mark.text(), flat.texts()), ("(lin)", [BT_TAG]))   # flat bands, not B/T
        self.assertEqual(flat.shown[BT_TAG], BT_TAG_TIP % ("0.0", "-2.0"))
        self.assertEqual([self.row(n).tags.texts() for n in (4, 6, MANUAL, CLEAR)], [[]] * 4)   # (lin), (free)
        image = dual.grab().toImage()
        colors = {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())}
        self.assertTrue({theme.LEFT.name(), theme.RIGHT.name(), theme.BT.name()} <= colors)   # L, R, as in EQ L R
        places = dual.places()

        def tip(tag):
            p = QPoint(places[tag][0] + 1, dual.height() // 2)
            QApplication.sendEvent(dual, QHelpEvent(QEvent.ToolTip, p, dual.mapToGlobal(p)))
            text = QToolTip.text() if QToolTip.isVisible() else ""
            QToolTip.hideText()
            return text
        self.assertEqual((tip(DUAL_TAG), tip(BT_TAG)), (DUAL_TAG_TIP, dual.shown[BT_TAG]))
        self.assertEqual(tip("P"), self.row(3).toolTip())                    # an empty place: the row's

        metrics = dual.fontMetrics()

        class Kerned:
            """The metrics of a font whose letters reach 2 px past their advance, and whose pairs sit 1 px closer."""
            def __getattr__(self, name):
                return getattr(metrics, name)

            def horizontalAdvance(self, text):
                return metrics.horizontalAdvance(text) - max(len(text) - 1, 0)

            def tightBoundingRect(self, text):
                return metrics.tightBoundingRect(text).adjusted(0, 0, 2, 0)
        kerned = Kerned()
        dual.fontMetrics = lambda: kerned
        dual.show_tags({BT_TAG: ""})
        dual.set_packed(True)                                                 # BT alone: at the edge
        x, w = dual.places()[BT_TAG]
        b, t = (metrics.horizontalAdvance(ch) for ch in BT_TAG)
        self.assertEqual(w, b + t)                                            # letter by letter, as drawn
        self.assertGreater(dual.sizeHint().width(), x + b + metrics.tightBoundingRect("T").right() + 2)   # all its ink
        dual.show_tags({})
        self.assertEqual(dual.sizeHint().width(), 0)                          # nothing packed: no room

    def test_a_line_before_the_tags_column(self):
        users = [self.row(n + 1) for n in range(1, 21)]

        def ends(rows):
            return [r.line.guide.ends for r in rows]
        self.assertEqual(ends(users), [(GUIDE_INSET, 0)] + [(0, 0)] * 18 + [(0, GUIDE_INSET)])   # short of the ends
        self.assertEqual(ends([self.row(CLEAR), self.row(MANUAL)]), [(GUIDE_INSET, GUIDE_INSET), None])   # no Rumble
        image = self.row(3).line.guide.grab().toImage()
        line = {image.pixelColor(GUIDE_GAP, y).name() for y in range(image.height())}         # GUIDE_GAP after the name
        self.assertIn(theme.GRID.name(), line)
        self.session.set((4, 28), 11)                                         # Line Out: Preset 10
        self.settle()
        self.assertEqual(ends(users[8:11]), [(0, GUIDE_INSET), None, (GUIDE_INSET, 0)])   # apart from the selection
        self.hovered(5)                                                       # Preset 4: its tags packed
        self.assertEqual(ends(users[2:5]), [(0, GUIDE_INSET), None, (GUIDE_INSET, 0)])
        line = self.row(3).line
        self.assertEqual((line.guide.x(), line.guide.width()), (line.label.width(), TAGS_GAP))   # in the gap

    def test_select_in_the_row(self):
        QTest.mouseClick(self.hovered(3).select, Qt.LeftButton)               # Preset 2
        self.settle()
        self.assertEqual(self.sim.state[(4, 28)], 3)
        self.assertEqual((self.row(3).dot.on, self.row(MANUAL).dot.on), (True, False))
        self.assertEqual((self.win.source.number.text(), self.win.source.name.text()), ("2", "EQ Preset 2"))

    def test_load_bt_is_an_option(self):
        option = self.win.load_bt
        self.assertEqual((option.name, option.on), ("Load Bass/Treble with preset", False))
        self.assertIn("Not loaded with a preset", self.win.bt_switch.toolTip())
        QTest.mouseClick(option, Qt.LeftButton)
        self.settle()
        self.assertEqual((self.sim.state[(4, 27)], option.on), (1, True))
        self.assertIn("Loaded with a preset", self.win.bt_switch.toolTip())   # where Bass/Treble is set
        option.setFocus()
        QTest.keyClick(option, Qt.Key_Space)                                  # the keyboard as well
        self.settle()
        self.assertEqual((self.sim.state[(4, 27)], option.on), (0, False))

    def test_store_from_the_row(self):
        row = self.row(8)                                                     # Preset 7, unused
        QTest.mouseClick(self.hovered(8).store, Qt.LeftButton)
        self.assertFalse(self.row(3).isEnabled())                             # nothing to select meanwhile
        self.wait(lambda: not self.session.operating())
        self.assertEqual(self.win.file_note.text(), "Stored in Preset 7")
        self.assertEqual((self.sim.slots[7]["used"], self.name(7)), (True, "  EQ Preset 7"))
        self.assertEqual(self.sim.state[(4, 28)], 8)                          # selected on Line Out now
        self.assertEqual((row.mark.text(), row.dot.on, self.row(3).isEnabled()), ("", True, True))

    def test_edit_from_the_row(self):
        row = self.row(3)                                                     # Preset 2
        QTest.mouseClick(self.hovered(3).edit, Qt.LeftButton)
        self.assertEqual(self.win.draft.slot, 2)
        self.assertEqual((row.name.text(), row.isEnabled(), row.ok.isVisible()), ("EQ Preset 2", True, True))
        self.assertFalse(self.row(4).isEnabled())                             # nothing else to select meanwhile
        hover(self.win, self.row(4))                                          # no actions meanwhile
        self.spin(20)
        self.assertIsNone(self.win.hovered_row)
        self.assertEqual(self.sim.state[(4, 28)], 0)

    def test_edit_says_what_it_does_to_an_unused_slot(self):
        self.assertIn(EDIT_FREE_TIP, self.hovered(6).edit.toolTip())         # Preset 5, (free)
        self.assertEqual(self.hovered(3).edit.toolTip(), EDIT_TIP)

    def test_a_written_row_shows_its_new_name_at_once(self):
        row = self.row(3)
        self.win.edit_preset(2)
        self.win.preset_name.setText("Room")
        self.win.rename_draft("Room")
        QTest.mouseClick(row.ok, Qt.LeftButton)
        self.assertEqual((row.name.text(), row.tags.status[:2]), ("Room", ("storing…", theme.WARN)))   # at once
        self.spin(60)
        self.assertTrue(self.win.lamp.busy)                                   # the lamp pulses meanwhile
        self.assertEqual([d for d in row.findChildren(Dot) if d.isVisible() and d.on], [])   # the row has no dot
        self.wait(lambda: not self.session.operating())
        self.assertEqual((row.name.text(), row.tags.status), ("Room", None))
        self.assertFalse(self.win.lamp.busy)

    def test_a_stored_row_says_storing(self):
        row = self.row(8)                                                     # Preset 7, (free)
        column = [r.line.column for r in self.win.presets.rows.values()]
        QTest.mouseClick(self.hovered(8).store, Qt.LeftButton)
        self.assertEqual((row.name.text(), row.mark.text(), row.tags.status[0]),
                         ("EQ Preset 7", "(free)", "storing…"))
        self.assertEqual([r.line.column for r in self.win.presets.rows.values()], column)   # in the column: it stays
        self.assertEqual((row.dot.on, self.row(MANUAL).dot.on), (False, True))       # one selected row, still
        self.wait(lambda: not self.session.operating())
        self.assertEqual((row.mark.text(), row.tags.status), ("", None))      # Line Out's EQ is not flat

    def test_a_row_that_reads_back_otherwise_is_marked_until_the_next_action(self):
        commit = self.sim._commit

        def commit_wrong(flag):
            self.sim.pending[(13, 4)] += 2
            commit(flag)

        self.sim._commit = commit_wrong
        row = self.row(8)
        QTest.mouseClick(self.hovered(8).store, Qt.LeftButton)
        self.wait(lambda: not self.session.operating(), 15000)
        gain = self.sim.state[(4, 4)]
        sent = "13/4: sent %d, the device has %d." % (gain, gain + 2)
        self.assertEqual(row.tags.status, ("not as sent", theme.BAD, sent))
        self.assertEqual(self.status_tip(row), (row.tags.status[2], theme.TEXT.name()))   # red only the status
        self.assertIn("reads back otherwise", self.win.file_note.text())
        self.sim._commit = commit
        QTest.mouseClick(self.hovered(8).select, Qt.LeftButton)               # the next action on it: Select
        self.settle()
        self.assertIsNone(row.tags.status)

    def test_an_earlier_copy_shows_in_the_eq_head(self):
        self.win.tabs.setCurrentIndex(tab(9))                                      # IEM, not active
        self.session.set((10, 28), 3)                                         # Preset 2
        self.settle()
        self.sim.slots[2] = dict(self.sim.slots[2], vals=self.sim.slots[2]["vals"] | {(13, 7): 0})   # elsewhere
        self.wait(lambda: self.session.stale(9))
        source, row = self.win.source, self.row(3)
        self.assertIn(theme.WARN.name(), source.name.styleSheet())
        self.assertEqual(source.toolTip(), STALE_TIP)
        self.assertNotIn(theme.WARN.name(), row.name.styleSheet())            # the slot itself is as it should be
        QTest.mouseClick(self.hovered(3).select, Qt.LeftButton)               # selected again
        self.settle()
        self.assertNotIn(theme.WARN.name(), source.name.styleSheet())
        self.assertEqual(source.toolTip(), "")

    def test_where_else_a_slot_is_chosen(self):
        self.session.set((7, 28), 3)                                          # Phones: Preset 2
        self.settle()
        self.assertEqual(self.row(3).tags.shown, {"P": "Selected on Phones 1/2"})
        self.session.set((10, 28), 3)                                         # Phones 3/4: Preset 2 too
        self.settle()
        self.assertEqual(self.row(3).tags.texts(), ["P", "I"])
        self.assertEqual(self.row(3).tags.shown["I"], "Selected on Phones 1/2 and Phones 3/4 · IEM")
        self.session.set((4, 28), 3)                                          # Line Out: Preset 2 as well
        self.settle()
        self.assertEqual(self.row(3).tags.shown["P"], "Also selected on Phones 1/2 and Phones 3/4 · IEM")
        self.session.set((7, 28), 0)                                          # Phones: Manual
        self.settle()
        self.assertEqual(self.row(MANUAL).tags.texts(), [])                   # Manual is each output's own

    def losing(self, slot, which):
        """The answers for slot lose the messages which(message) picks, until which is None."""
        answer = self.sim._answer_preset
        self.lose = {slot: which}

        def lossy(n):
            before = len(self.sim.outbox)
            answer(n)
            if self.lose.get(n):
                self.sim.outbox[before:] = [(t, m) for t, m in self.sim.outbox[before:] if not self.lose[n](m)]
        self.sim._answer_preset = lossy

    def test_a_slot_not_read_says_so_and_keeps_its_last_reading(self):
        row = self.row(3)                                                     # Preset 2
        self.losing(2, lambda m: m[5] == 0x05)                                # its name
        self.wait(lambda: 2 in self.session.unread)
        self.spin(20)
        self.assertEqual((row.name.text(), row.tags.status[:2]), ("EQ Preset 2", ("not read", theme.WARN)))
        tip = self.status_tip(row)[0].splitlines()
        self.assertEqual(tip[0], "The device's reply was incomplete: no name")
        self.assertRegex(tip[1], r"^Shown as read at \d\d:\d\d:\d\d$")
        self.assertEqual(self.session.status, "ready")
        self.lose = {}
        self.wait(lambda: 2 not in self.session.unread, 70000)                # asked again after a minute
        self.spin(20)
        self.assertIsNone(row.tags.status)

    def test_store_into_a_slot_that_cannot_be_read_is_not_done(self):
        row = self.row(8)                                                     # Preset 7
        self.losing(7, lambda m: True)
        QTest.mouseClick(self.hovered(8).store, Qt.LeftButton)
        self.wait(lambda: not self.session.operating(), 15000)
        self.assertEqual(self.win.file_note.text(), "Not done: Preset 7 could not be read (see the preset)")
        self.assertEqual(row.tags.status[0], "not read")
        tip = self.status_tip(row)[0].splitlines()
        self.assertEqual(tip[0], "No reply from the device")
        self.assertRegex(tip[1], r"^Shown as read at \d\d:\d\d:\d\d$")


if __name__ == "__main__":
    unittest.main()
