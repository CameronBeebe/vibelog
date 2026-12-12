import json
import math
import random
import unittest
from pathlib import Path

import numpy as np

import assay as A
import toyshop as T


class StatsTest(unittest.TestCase):
    def test_p_adm_equals_dirichlet_probability(self):
        g = np.random.default_rng(0)
        for counts in [(5, 1, 4, 3), (2, 3, 3, 2), (10, 0, 2, 8), (0, 0, 0, 0)]:
            pis = g.dirichlet(np.array(counts) + 1.0, 200_000)
            mc = float((pis[:, 2] > pis[:, 1]).mean())
            self.assertAlmostEqual(A.p_adm(counts[2], counts[1]), mc, delta=0.005)

    def test_p_adm_depends_only_on_rescues_and_regressions(self):
        self.assertEqual(A.p_adm(3, 0), 1 - 1 / 16)
        self.assertEqual(A.p_adm(0, 0), 0.5)
        self.assertFalse(A.decide((0, 0, 1, 2)))          # fewer than 4 states
        self.assertTrue(A.decide((10, 0, 4, 6)))          # 4 rescues, no regressions: P_adm = 31/32
        self.assertFalse(A.decide((10, 2, 4, 4)))         # P_adm = Pr[Bin(7,.5) <= 4] = 0.773

    def test_priority_formula(self):
        n = A.Node(("x",), wins=0, losses=3)
        mu, sd = n.posterior()
        self.assertAlmostEqual(mu, 1 / 5)
        self.assertAlmostEqual(n.priority(), (mu - 1) ** 2 / (mu * (1 - mu) + 0.25) + 0.5 * sd)
        # consistent failure outranks a mixed node
        self.assertGreater(A.Node(("a",), 0, 6).priority(), A.Node(("b",), 3, 3).priority())

    def test_prefix_tree_counts_and_case_fork(self):
        rng = random.Random(1)
        for t in T.make_tasks(50, 5):
            runs = [T.run(t, rng) for _ in range(12)]
            if 0 < sum(r.success for r in runs) < 12:
                break
        root = A.prefix_tree(runs)
        self.assertEqual(root.wins + root.losses, 12)
        passing = [r for r in runs if r.success]
        self.assertTrue(passing and len(passing) < 12)
        for pr, k, f in A.cases(runs):
            self.assertFalse(f.success)
            def shared(p):
                n = 0
                while n < min(len(f.actions), len(p.actions)) and (f.actions[n], f.obs[n]) == (p.actions[n], p.obs[n]):
                    n += 1
                return n
            self.assertEqual(k, max(shared(p) for p in passing))   # the node where it parts from its closest pass
            self.assertGreater(pr, 0)

    def test_gate_rejects_a_clear_regression_fast_and_admits_a_clear_fix(self):
        rng = random.Random(0)
        always = iter(lambda: None, 1)
        r = A.gate(always, lambda s: (0, 1), rng)
        self.assertFalse(r.admitted)
        self.assertEqual(r.states, 5)                     # predictive stop after the first batch
        r = A.gate(iter(lambda: None, 1), lambda s: (1, 0), rng)
        self.assertTrue(r.admitted)
        self.assertLessEqual(r.states, 10)   # P1 can sit just under 0.99 after one batch
        r = A.gate(iter(lambda: None, 1), lambda s: (1, 1), rng)   # no rescues, no regressions
        self.assertFalse(r.admitted)
        self.assertLessEqual(r.states, A.CAP)

    def test_gate_respects_the_cap_and_batches(self):
        rng = random.Random(2)
        coin = random.Random(3)
        for _ in range(30):
            r = A.gate(iter(lambda: None, 1), lambda s: (int(coin.random() < 0.6), int(coin.random() < 0.45)), rng)
            self.assertEqual(r.states % A.BATCH, 0)
            self.assertLessEqual(r.states, A.CAP)
            self.assertEqual(r.rollouts, 2 * r.states)
            self.assertEqual(sum(r.counts), r.states)

    def test_local_test_stops_early_on_a_non_positive_mean(self):
        rng = random.Random(4)
        t = T.make_tasks(1, 9)[0]
        lg = T.run(t, rng)
        r = A.local_test([(t, lg.actions[:1])] * 20, T.EDITS["noop"], rng)
        self.assertIn(r["states"], (10, 20))
        self.assertEqual(r["rollouts"], 4 * r["states"])


class PageDataTest(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((Path(__file__).parent / "results" / "page_data.json").read_text())

    def test_shape_and_no_private_strings(self):
        raw = json.dumps(self.d)
        self.assertNotRegex(raw, r"/workspace|/home/|sk-or-|Bearer ")
        self.assertEqual(set(self.d["edits"]), {"fix", "small", "noop", "regress"})
        for e in self.d["edits"].values():
            for m in ("assay", "whole_gate"):
                self.assertEqual(e[m]["n"], self.d["trials"])
                self.assertEqual(len(e[m]["detail"]), 40)
            self.assertEqual(set(e["score_up"]), {"20", "40", "80", "160"})

    def test_headline_directions(self):
        e = self.d["edits"]
        self.assertGreater(e["fix"]["assay"]["kept"], e["fix"]["whole_gate"]["kept"] + 0.2)
        self.assertLess(e["regress"]["assay"]["kept"], 0.05)
        for n in ("20", "40", "80", "160"):
            self.assertGreater(e["noop"]["score_up"][n]["kept"], 0.35)
            self.assertGreater(e["regress"]["score_up"][n]["kept"], 0.25)
        self.assertLess(e["noop"]["assay"]["kept"], e["noop"]["score_up"]["40"]["kept"])


if __name__ == "__main__":
    unittest.main()
