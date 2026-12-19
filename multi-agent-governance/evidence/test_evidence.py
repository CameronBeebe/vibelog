from fractions import Fraction as F
from unittest import TestCase
from evidence import grouped, encoders, calibrated_rule, rates, optimum

class Compression(TestCase):
    def setUp(self):
        self.cuts = (2,4,6)
        self.e = encoders()
        self.g = {k: grouped(self.cuts, f) for k,f in self.e.items()}

    def test_all_mass_accounts_for_no_change_and_change(self):
        for g in self.g.values():
            self.assertEqual(rates(g, {x: 1 for x in g}), (1,1))
            self.assertEqual(rates(g, calibrated_rule(g))[0], F(1,20))

    def test_distinct_ends_same_lifetime_count_opposing_evidence(self):
        early, late = tuple(map(int,"11000000")), tuple(map(int,"00000011"))
        self.assertEqual(sum(early), sum(late))
        g = self.g["ordered tape"]
        self.assertLess(g[early][1] / g[early][0], 1)
        self.assertGreater(g[late][1] / g[late][0], 1)

    def test_grouped_suffix_counts_retain_likelihood_at_every_tape(self):
        encode = self.e["post-cut counts"]
        for tape, (p0,p1) in self.g["ordered tape"].items():
            a,b = self.g["post-cut counts"][encode(tape)]
            self.assertEqual(p1/p0,b/a)

    def test_equal_observation_budget_different_envelope(self):
        a,b,c,d = [optimum(g) for g in self.g.values()]
        self.assertLess(a,b)
        self.assertLess(b,c)
        self.assertEqual(c,d)
        self.assertEqual(d,F(86885591,98415000))

    def test_frozen_calibration_not_a_promise_under_shift(self):
        e = self.e["post-cut counts"]
        train = self.g["post-cut counts"]
        holdout = grouped(self.cuts,e,F(1,5),F(3,5))
        self.assertGreater(rates(holdout,calibrated_rule(train))[0],F(1,20))

    def test_explicit_higher_noise_cap_for_counts(self):
        e = self.e["post-cut counts"]
        nominal = self.g["post-cut counts"]
        noisy = grouped(self.cuts,e,F(1,5),F(3,5))
        rule = calibrated_rule(nominal,calibration=noisy)
        self.assertEqual(rates(noisy,rule)[0],F(1,20))
        self.assertLess(rates(nominal,rule)[0],F(1,20))
        for p0 in (F(11,100),F(3,20),F(19,100)):
            self.assertLess(rates(grouped(self.cuts,e,p0,F(3,5)),rule)[0],F(1,20))

    def test_agent_eval_balanced_reproducible_and_no_answer_key(self):
        import json
        from collections import Counter
        from agent_eval import cases, payload, verify, LAYOUTS, MODEL
        r = cases(9143, 4)
        self.assertEqual(r,cases(9143,4))
        self.assertEqual(set(Counter((a["tag"],a["changed"]) for a in r).values()),{4})
        for l in LAYOUTS:
            p = payload(r,l)
            self.assertEqual(p["model"],MODEL)
            self.assertFalse(p["provider"]["allow_fallbacks"])
            public_values = json.loads(p["messages"][1]["content"])
            self.assertTrue(all(set(x)=={"id","tag","evidence"} for x in public_values))
            with self.assertRaises(ValueError):
                verify(r,l,{a["id"]:1.1 for a in r})
            self.assertEqual(verify(r,l,{a["id"]:.5 for a in r})["nominal"]["brier"],.25)
