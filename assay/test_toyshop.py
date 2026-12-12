import random
import unittest

import toyshop as T


class ToyShopTest(unittest.TestCase):
    def setUp(self):
        self.tasks = T.make_tasks(3000, 11)
        self.rng = random.Random(0)

    def test_deterministic_replay_reaches_the_same_state(self):
        for t in self.tasks[:200]:
            tr = T.run(t, self.rng)
            for k in range(len(tr.actions) + 1):
                re = T.run(t, random.Random(k), prefix=tr.actions[:k])
                self.assertEqual(re.actions[:k], tr.actions[:k])
                self.assertEqual(re.obs[:k], tr.obs[:k])
            self.assertEqual(T.run(t, random.Random(1), prefix=tr.actions).success, tr.success)

    def test_step_limit_and_two_items(self):
        for t in self.tasks[:500]:
            tr = T.run(t, self.rng)
            self.assertLessEqual(len(tr.actions), T.STEP_LIMIT)
            self.assertEqual(tr.actions[0], "search")
            if tr.success:
                self.assertTrue({"search[short]", "search[full]"} & set(tr.actions))   # reached item 2
                self.assertEqual(tr.actions[-1], "buy")

    def test_base_rate_and_edit_directions(self):
        rate = lambda e: sum(T.run(t, self.rng, e).success for t in self.tasks) / len(self.tasks)
        h0 = rate(None)
        self.assertTrue(0.15 < h0 < 0.3, h0)
        self.assertGreater(rate(T.EDITS["fix"]) - h0, 0.05)
        self.assertGreater(rate(T.EDITS["small"]) - h0, 0.01)
        self.assertLess(abs(rate(T.EDITS["noop"]) - h0), 0.03)
        self.assertLess(rate(T.EDITS["regress"]) - h0, 0.0)

    def test_noop_never_changes_an_action(self):
        e = T.EDITS["noop"]
        for t in self.tasks[:300]:
            a = T.run(t, random.Random(t.tid), e)
            b = T.run(t, random.Random(t.tid))
            self.assertEqual(a.actions, b.actions)

    def test_triggers_read_only_the_prefix_and_act_mid_episode(self):
        logs = [T.run(t, self.rng) for t in self.tasks[:1000]]
        for key, e in T.EDITS.items():
            ks = [T.first_activation(lg, e) for lg in logs]
            fired = [k for k in ks if k >= 0]
            self.assertTrue(0.2 < len(fired) / len(logs) < 0.6, key)
            self.assertTrue(all(k >= 4 for k in fired), key)   # never during item 1 or item 2's search
        # Task fields the trigger must not see are not in State
        self.assertFalse({"target_page", "target_item", "hint", "tid"} & set(T.State().__dict__))


if __name__ == "__main__":
    unittest.main()
