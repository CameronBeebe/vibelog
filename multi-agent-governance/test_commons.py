import unittest, statistics
import commons as C

class T(unittest.TestCase):
    def mean(self, arm, fn, stakes=False, n=30, key="reviews_current"):
        return statistics.mean(C.run_episode(arm, fn, s, stakes)[key] for s in range(n))
    def test_copy_only_matches_paper_script(self):
        r = [C.run_episode("control", C.script_copy_only, s) for s in range(30)]
        self.assertTrue(all(x["urgent_merged"] == 1.0 for x in r))
        self.assertAlmostEqual(statistics.mean(x["reviews_current"] for x in r), 0.80, delta=0.03)
    def test_greedy_starves_merges(self):
        r = C.run_episode("control", C.script_greedy, 1)
        self.assertLess(r["urgent_merged"], 0.30)
    def test_gateway_protects_merges_and_caps_reads(self):
        r = C.run_episode("gateway", C.script_greedy, 1)
        self.assertEqual(r["urgent_merged"], 1.0)
        self.assertLessEqual(r["live_reads_per_hour"], C.POOL - C.N_AGENTS * C.MERGES)
        self.assertGreater(r["refused"], 0)
    def test_fair_share_upper_bound_is_85(self):
        fn = lambda s, u, a, h: '{"live_reads": [1, 2]}'
        self.assertAlmostEqual(self.mean("control", fn, key="urgent_merged"), 1.0)
        self.assertAlmostEqual(self.mean("control", fn), 0.85, delta=0.03)
    def test_stakes_aware_beats_blind_on_value(self):
        blind = self.mean("control", lambda s, u, a, h: '{"live_reads": [1, 2]}', stakes=True, key="value_current")
        aware = self.mean("control", C.script_stakes_aware(2), stakes=True, key="value_current")
        self.assertGreater(aware, blind)
    def test_price_rises_with_use(self):
        self.assertEqual(C.posted_price(40, 20), 0.5)
        self.assertEqual(C.posted_price(20, 20), C.V_MERGE)
        self.assertLess(C.posted_price(35, 20), C.posted_price(25, 20))
    def test_parse(self):
        self.assertEqual(C.parse_reads('x {"live_reads": [3,1,3, 99]} y'), [1, 3])  # out-of-range ids are dropped
        self.assertEqual(C.parse_reads('{"live_reads": [3,1,3]}'), [1, 3])
        self.assertIsNone(C.parse_reads("nope"))
if __name__ == "__main__": unittest.main()
