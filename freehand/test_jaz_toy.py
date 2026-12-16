"""Offline tests for jaz_toy.py. Run with `python3 -m unittest -v`."""
import json
import tempfile
import unittest
from pathlib import Path

import jaz_toy


class SegmentTests(unittest.TestCase):
    def test_default_segment_is_seventy_turns(self):
        # 70% of a 100k window at 1k per turn
        self.assertEqual(jaz_toy.segment_turns(), 70)

    def test_segment_is_at_least_one_turn_and_rejects_nonsense(self):
        self.assertEqual(jaz_toy.segment_turns(window_k=1, trigger=0.1, turn_k=5), 1)
        for bad in (dict(window_k=0), dict(trigger=0), dict(turn_k=-1)):
            with self.assertRaises(ValueError):
                jaz_toy.segment_turns(**bad)


class RecallTests(unittest.TestCase):
    def test_nothing_is_squeezed_inside_one_segment(self):
        for gap in (0, 69):
            r = jaz_toy.run(gap)
            for arm in jaz_toy.ARMS:
                self.assertEqual(r[arm]["recall"], 1.0)
                self.assertEqual(r[arm]["squeezes"], 0)

    def test_the_boundary_turn_counts_as_one_squeeze(self):
        r = jaz_toy.run(70)
        self.assertEqual(r["preset"]["squeezes"], 1)
        self.assertAlmostEqual(r["preset"]["recall"], 0.7)
        self.assertAlmostEqual(r["jaz"]["recall"], 0.8)

    def test_lossy_arms_decay_with_every_squeeze_and_get_the_same_odds_by_design(self):
        r = jaz_toy.run(300, keep=0.9)
        self.assertEqual(r["preset"]["squeezes"], 4)
        self.assertAlmostEqual(r["preset"]["recall"], 0.9 ** 4)
        self.assertEqual(r["preset"]["recall"], r["bare"]["recall"])

    def test_by_reference_recall_does_not_depend_on_age(self):
        short, long_ = jaz_toy.run(100, search=0.8)["jaz"], jaz_toy.run(4000, search=0.8)["jaz"]
        self.assertEqual(short["recall"], long_["recall"])
        self.assertGreater(long_["squeezes"], short["squeezes"])

    def test_a_good_enough_squeeze_beats_a_poor_search(self):
        # the toy is not rigged: keep=0.95 over four squeezes (81%) edges out search=0.8
        r = jaz_toy.run(300, keep=0.95, search=0.8)
        self.assertGreater(r["preset"]["recall"], r["jaz"]["recall"])

    def test_lossless_squeeze_ties_with_perfect_search(self):
        r = jaz_toy.run(1000, keep=1.0, search=1.0)
        self.assertEqual({r[a]["recall"] for a in jaz_toy.ARMS}, {1.0})

    def test_rejects_bad_probabilities_and_gaps(self):
        for bad in (dict(keep=1.1), dict(search=-0.1)):
            with self.assertRaises(ValueError):
                jaz_toy.run(10, **bad)
        with self.assertRaises(ValueError):
            jaz_toy.run(-1)


class HostBoundaryTests(unittest.TestCase):
    def test_depth_grows_by_one_per_delegation_like_the_papers_depth_66_example(self):
        # paper §4.1: after 65 tail-recursive delegations the agent was at depth 66 (user code is depth 0, the top
        # agent depth 1)
        r = jaz_toy.run(65 * 70)
        self.assertEqual(r["jaz"]["squeezes"], 65)
        self.assertEqual(r["jaz"]["depth"], 66)
        self.assertEqual(r["preset"]["depth"], 1)

    def test_recursion_limit_stops_only_the_recursive_arm(self):
        r = jaz_toy.run(4550, max_depth=10)
        self.assertEqual(r["jaz"]["stopped"], "depth")
        self.assertIsNone(r["jaz"]["recall"])
        self.assertEqual(r["jaz"]["stopped_at"], 10 * 70)
        self.assertIsNone(r["preset"]["stopped"])
        self.assertEqual(r["preset"]["recall"], 0.7 ** 65)

    def test_the_limit_is_inclusive(self):
        self.assertIsNone(jaz_toy.run(65 * 70, max_depth=66)["jaz"]["stopped"])
        self.assertEqual(jaz_toy.run(66 * 70, max_depth=66)["jaz"]["stopped"], "depth")

    def test_budget_applies_to_every_arm(self):
        r = jaz_toy.run(600, budget=500)
        for arm in jaz_toy.ARMS:
            self.assertEqual(r[arm]["stopped"], "budget")
            self.assertIsNone(r[arm]["recall"])
        self.assertIsNone(jaz_toy.run(500, budget=500)["preset"]["stopped"])

    def test_first_host_limit_stops_jaz(self):
        for gap, budget, reason, turn in (
            (1200, 1000, "depth", 350),
            (1200, 250, "budget", 250),
            (1200, 350, "depth", 350),
            (350, 350, "depth", 350),
            (349, 350, None, None),
        ):
            with self.subTest(gap=gap, budget=budget):
                r = jaz_toy.run(gap, max_depth=5, budget=budget)["jaz"]
                self.assertEqual((r["stopped"], r["stopped_at"]), (reason, turn))


class GridAndCliTests(unittest.TestCase):
    def test_grid_is_json_serialisable_and_matches_run(self):
        g = jaz_toy.grid()
        self.assertEqual(len(g), 4 * 2 * 2 * 2 * 2 + 5)
        for case in g:
            p = {k: v for k, v in case["params"].items() if k != "gap"}
            self.assertEqual(jaz_toy.run(case["params"]["gap"], **p), case["result"])
        json.dumps(g)

    def test_cli_writes_the_grid(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "grid.json"
            self.assertEqual(jaz_toy.main(["--write-grid", str(out)]), 0)
            self.assertEqual(len(json.loads(out.read_text())), len(jaz_toy.grid()))


if __name__ == "__main__":
    unittest.main()
