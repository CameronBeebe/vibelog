"""Independent short-history enumeration plus boundary and invariance checks."""
from itertools import product
from unittest import TestCase

from adaptation import Policy, evaluate


def brute(policy, before, after, p_stable, p_changed):
    out = [0.] * 3
    for tape in product((False, True), repeat=before+after):
        state = policy.initial
        weight = 1.
        old_probes = rounds = 0
        switched = False
        for i, failed in enumerate(tape):
            changed = i >= before
            p = p_changed if changed else p_stable
            weight *= p if failed else 1-p
            if switched:
                continue
            rounds += changed
            if policy.kind == "bankroll":
                state += -2 if failed else 1
                check = state < 0
            else:
                state = state + 1 if failed else 0
                check = state == policy.parameter
            if check and changed:
                switched = True
            elif check:
                old_probes += 1
                state = policy.initial
        for j, v in enumerate([old_probes, rounds, not switched]):
            out[j] += weight * v
    return out


class Adaptation(TestCase):
    def test_short_tapes(self):
        for policy in [Policy("streak", 2), Policy("bankroll", 2)]:
            for a, b in [(0, 4), (3, 0), (3, 4)]:
                expected = brute(policy, a, b, .2, .7)
                actual = evaluate(policy, a, b, .2, .7)
                for x, y in zip(expected, [actual.prechange_probes, actual.incumbent_rounds, actual.not_switched]):
                    self.assertAlmostEqual(x, y)

    def test_bankroll_deterministic(self):
        r = evaluate(Policy("bankroll", 10), 50, 40, 0, 1)
        self.assertEqual(r.incumbent_rounds, 31)
        self.assertEqual(r.excess_failures, 31)
        self.assertEqual(r.not_switched, 0)

    def test_streak_deterministic_and_cutoff(self):
        r = evaluate(Policy("streak", 3), 50, 3, 0, 1)
        self.assertEqual((r.prechange_probes, r.incumbent_rounds, r.not_switched), (0, 3, 0))
        self.assertEqual(evaluate(Policy("streak", 3), 50, 2, 0, 1).not_switched, 1)

    def test_no_switch_baseline(self):
        r = evaluate(Policy("never"))
        self.assertAlmostEqual(r.incumbent_rounds, 20)
        self.assertAlmostEqual(r.excess_failures, 14)
        self.assertAlmostEqual(r.not_switched, 1)

    def test_no_operational_gap_if_rates_equal(self):
        self.assertEqual(evaluate(Policy("streak", 2), p_stable=.2, p_changed=.2).excess_failures, 0)

    def test_stricter_monitor_can_use_fewer_prechange_probes_and_switch_more(self):
        bankroll = evaluate(Policy("bankroll", 10))
        streak = evaluate(Policy("streak", 7))
        self.assertLess(streak.prechange_probes, bankroll.prechange_probes)
        self.assertLess(streak.not_switched, bankroll.not_switched)
        self.assertLess(streak.excess_failures, bankroll.excess_failures)

    def test_edit_cost_frontier_and_ties(self):
        from fractions import Fraction
        from adaptation import lowest_cost
        costs = {"control": [854, 150, 6], "market": [486, 205, 6],
                 "costly": [717, 90, 6], "sunset": [738, 82, 6]}
        for w, expected in [(0, ["market"]), (Fraction(231, 115), ["costly", "market"]),
                            (Fraction(5, 2), ["costly"]), (Fraction(21, 8), ["costly", "sunset"]),
                            (3, ["sunset"])]:
            self.assertEqual(lowest_cost(costs, w, costs), expected)
