"""From a curve to a device setting: the bands and those a further filter can take, a setting found back from its own
curve, the level, the same setting at any level, a fixed level, the best on the grid, a start like an earlier one
searched once, random starts, perturbations of the best, Bass and Treble, a start that is not lost, the grid,
progress, what is tried and cancelling."""

import random
import types
import unittest
from unittest import mock

import numpy as np

from commander.conversion import eqfit as X
from commander.device import filters as F
from commander.device import params as P

S = X.Setting
FIVE = [S("1", "LS", 80, 4.0, 0.7), S("2", "PK", 250, -3.0, 1.4), S("3", "PK", 1200, 2.5, 2.0),
        S("4", "PK", 3500, -4.0, 3.0), S("5", "HS", 9000, -2.0, 0.8)]
TONE = FIVE + [S("B", "LS", 100, 3.0, 0.9), S("T", "HS", 5000, -2.0, 0.7)]
# a resonant High Cut, with a shelf and peaks near and above it
STEEP = [S("1", "LP", 2860, 0.0, 9.2), S("2", "PK", 16680, -7.5, 2.0), S("3", "PK", 87, 6.0, 7.0),
         S("4", "PK", 10100, 8.5, 4.1), S("5", "HS", 4170, 11.0, 4.3)]


def on_device(test, settings, tone):
    """Every band once, in order, with a kind it takes and values on its grid."""
    sl = X.slots(tone)
    test.assertEqual([x.name for x in settings], [s.name for s in sl])
    for x, s in zip(settings, sl):
        test.assertIn(x.kind, s.kinds)
        test.assertEqual(x.freq, P.snap_freq(x.freq, s.fi))
        test.assertTrue(s.flo <= x.freq <= s.fhi)
        test.assertEqual(x.gain * 2, round(x.gain * 2))
        test.assertTrue(-12 <= x.gain <= 12)
        if x.kind in X.NO_GAIN:
            test.assertEqual(x.gain, 0)
        test.assertAlmostEqual(x.q * 10, round(x.q * 10))
        test.assertTrue(s.qlo <= x.q <= s.qhi)


class Bands(unittest.TestCase):
    def test_as_the_device(self):
        sl = {s.name: s for s in X.slots(True)}
        self.assertEqual(sl["1"].kinds, ("PK", "LS", "HP", "LP"))
        self.assertEqual(sl["5"].kinds, ("PK", "HS", "LP"))
        self.assertEqual((sl["4"].flo, sl["4"].qhi), (200, 5.0))
        self.assertEqual((sl["B"].kinds, sl["B"].fhi, sl["T"].flo), (("LS",), 150, 3000))
        self.assertEqual([s.name for s in X.slots(False)], ["1", "2", "3", "4", "5"])

    def test_the_bands_a_further_filter_can_take(self):
        sl = X.slots(False)
        # a Low Shelf only band 1 takes, Peaks below 200 Hz only bands 1 to 3
        kinds, vals = ["LS", "PK", "PK"], [(100, 3.0, 1.0), (50, 3.0, 1.0), (60, -3.0, 2.0)]
        self.assertEqual(X.available(sl, kinds, vals), [3, 4])
        self.assertEqual(X.available(sl, kinds[:2], vals[:2]), [1, 2, 3, 4])
        self.assertEqual(X.available(sl, [], []), [0, 1, 2, 3, 4])


class FoundBack(unittest.TestCase):
    """The curve of five bands, 3 dB up: the same filters back, 3 dB quieter than the curve."""

    @classmethod
    def setUpClass(cls):
        cls.calls, cls.tried = [], []
        cls.target = X.response(FIVE) + 3.0
        cls.r = X.fit(cls.target, progress=lambda done, r: cls.calls.append((done, r)), candidate=cls.tried.append)

    def test_a_best_so_far_onto_the_grid(self):
        first = self.calls[0][1]
        on_device(self, X.to_grid(first.settings, self.target).settings, False)

    def test_found_back(self):
        self.assertLess(self.r.rms, 0.01)
        self.assertEqual(sorted(tuple(x)[1:] for x in self.r.settings), sorted(tuple(x)[1:] for x in FIVE))

    def test_level(self):
        self.assertAlmostEqual(self.r.level, -3.0, places=3)

    def test_on_device(self):
        on_device(self, self.r.settings, False)

    def test_progress(self):
        done = [d for d, _ in self.calls]
        self.assertEqual(done, sorted(done))
        self.assertEqual(done[-1], 1.0)
        self.assertTrue(all(isinstance(r, X.Result) for _, r in self.calls))

    def test_what_is_tried(self):
        self.assertTrue(self.tried)
        self.assertTrue(all(isinstance(r, X.Result) for r in self.tried))
        self.assertGreater(max(r.rms for r in self.tried), self.r.rms)     # better or not


class Level(unittest.TestCase):
    def test_the_same_setting_at_any_level(self):
        # six filters: a curve the five bands cannot make, so the search decides where it ends
        target = X.response(FIVE) + X.response([S("2", "PK", 600, 5.0, 4.0)])
        r, up = X.fit(target), X.fit(target + 8.0)
        self.assertEqual(up.settings, r.settings)
        self.assertAlmostEqual(up.level, r.level - 8.0, places=6)
        self.assertGreater(r.rms, 0.01)

    def test_fixed_found_back_at_its_own_level(self):
        r = X.fit(X.response(FIVE), free_level=False)
        self.assertLess(r.rms, 0.01)
        self.assertEqual(r.level, 0.0)
        on_device(self, r.settings, False)

    def test_fixed_a_constant_counts(self):
        # five bands 3 dB up: a free level takes the five back and leaves 3 dB, a fixed one makes the 3 dB too
        target = X.response(FIVE) + 3.0

        def absolute(r):
            return float(np.sqrt(((X.response(r.settings) - target) ** 2).mean()))

        r, free = X.fit(target, free_level=False), X.fit(target)
        self.assertEqual(r.level, 0.0)
        self.assertAlmostEqual(r.rms, absolute(r))
        self.assertAlmostEqual(absolute(free), 3.0, places=2)
        self.assertLess(r.rms, 1.0)
        grid = X.to_grid(r.settings, target, free_level=False)
        self.assertEqual(grid.level, 0.0)
        self.assertLessEqual(grid.rms, r.rms + 1e-9)


class Grid(unittest.TestCase):
    def test_the_best_on_the_grid(self):
        # seven filters from a file: the best before the grid is not the best on it
        fs = 384000.0
        file = [("LS", 105, -5.54, 0.7), ("HS", 10000, 0.7, 0.7), ("PK", 56.08, -2.98, 4.97), ("PK", 21.1, 1.75, 2.47),
                ("PK", 5490.5, -0.55, 5.25), ("PK", 31.22, -0.55, 2.46), ("PK", 149.73, 4.33, 2.56)]
        target = sum(F.response_db(F.Filter("", None, k, f, g, q, True, None, None), F.FREQS, fs, cookbook=True)
                     for k, f, g, q in file)
        calls = []
        r = X.fit(target, fs, progress=lambda done, best: calls.append(best))
        self.assertLess(r.rms, X.to_grid(calls[-1].settings, target, fs).rms - 0.005)
        on_device(self, r.settings, False)


class FixedStarts(unittest.TestCase):
    def test_a_start_like_an_earlier_one_is_searched_once(self):
        fill, fills = X.fill, []

        def recorded(*a, **k):
            fills.append(fill(*a, **k))
            return fills[-1]

        with mock.patch.object(X, "fill", recorded), mock.patch.object(X, "backfit", wraps=X.backfit) as backfit:
            r = X.fit(X.response(FIVE))                         # found back at once: no random starts
        distinct = [x for i, x in enumerate(fills) if x not in fills[:i]]
        self.assertLess(len(distinct), len(fills))
        self.assertEqual(backfit.call_count, len(distinct))
        self.assertLess(r.rms, 0.01)


class RandomStarts(unittest.TestCase):
    def test_found_where_the_fixed_starts_end_beside_it(self):
        # a Low Shelf and peaks under a resonant High Cut
        given = [S("1", "LS", 24, 2.0, 2.8), S("2", "PK", 3310, -1.0, 1.5), S("3", "PK", 128, -10.5, 4.5),
                 S("4", "PK", 14630, 9.5, 3.2), S("5", "LP", 11700, 0.0, 4.1)]
        r = X.fit(X.response(given))
        self.assertLess(r.rms, 0.01)
        on_device(self, r.settings, False)

    def test_a_greedy_start_picks_among_different_candidates(self):
        class Rng:
            def __init__(self):
                self.options = []

            def choice(self, seq):
                self.options.append(seq)
                return seq[0]

        rng, model, sl = Rng(), X.Model(X.FS), X.slots(False)
        X.random_fill(rng, model, X.Candidates(model, sl), sl, X.response(FIVE))
        self.assertEqual(len(rng.options), 5)
        for options in rng.options:
            self.assertEqual(len({o[1:] for o in options}), X.TOP)


class Perturbations(unittest.TestCase):
    def test_found_where_the_random_starts_end_beside_it(self):
        # a steep Low Shelf between two narrow peaks
        given = [S("1", "LS", 846, 11.0, 8.6), S("2", "PK", 1745, 12.0, 8.1), S("3", "PK", 626, 4.5, 5.2),
                 S("4", "PK", 12000, 1.0, 0.6), S("5", "HS", 6670, 4.5, 4.5)]
        r = X.fit(X.response(given))
        self.assertLess(r.rms, 0.01)
        on_device(self, r.settings, False)

    def test_filters_drawn_anew_on_bands_free_for_them(self):
        sl = X.slots(False)
        st = types.SimpleNamespace(kinds=[x.kind for x in FIVE], vals=[(x.freq, x.gain, x.q) for x in FIVE])
        rng = random.Random(1)
        for k in (1, 2) * 20:
            kinds, vals = X.kick(rng, st, sl, k)
            kept = [x for x in zip(kinds, vals) if x in list(zip(st.kinds, st.vals))]
            self.assertEqual(len(kept), len(FIVE) - k)
            self.assertIsNotNone(X.assign(sl, kinds, vals))
            for kind, (f, g, q) in zip(kinds[-k:], vals[-k:]):
                if kind in X.NO_GAIN:
                    self.assertEqual(g, 0.0)
                self.assertTrue(-X.GAIN <= g <= X.GAIN)


class Tone(unittest.TestCase):
    def test_bass_and_treble_take_part(self):
        r = X.fit(X.response(TONE), tone=True)
        on_device(self, r.settings, True)
        self.assertLess(r.rms, 0.05)


class Starts(unittest.TestCase):
    def test_a_start_is_not_lost(self):
        r = X.fit(X.response(STEEP, 44100.0), 44100.0, starts=[STEEP])
        self.assertLess(r.rms, 1e-6)
        on_device(self, r.settings, False)

    def test_a_start_fills_the_bands_it_leaves(self):
        kinds, vals = X._start(X.slots(True), [S("2", "PK", 1000.4, 3.26, 1.04)])
        self.assertEqual(kinds, ["PK"] * 5 + ["LS", "HS"])
        self.assertEqual(vals[1], (1000, 3.5, 1.0))
        self.assertEqual([g for _, g, _ in vals[:1] + vals[2:]], [0.0] * 6)

    def test_a_start_must_fit_the_bands(self):
        with self.assertRaises(ValueError):
            X.fit(X.response(FIVE), starts=[[S("B", "LS", 100, 3.0, 0.9)]])
        with self.assertRaises(ValueError):
            X.fit(X.response(FIVE), starts=[[S("2", "LS", 100, 3.0, 0.9)]])


class Cancel(unittest.TestCase):
    def test_at_once(self):
        with self.assertRaises(X.Cancelled):
            X.fit(X.response(FIVE), cancel=lambda: True)

    def test_while_searching(self):
        calls = []
        with self.assertRaises(X.Cancelled):
            X.fit(X.response(FIVE), progress=lambda done, r: calls.append(done), cancel=lambda: bool(calls))
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
