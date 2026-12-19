"""Offline change-point toy: does past credit delay checking a changed rule?

See ADAPTATION.md for the model. No stochastic sampling or model calls.
"""
from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import dataclass, asdict
import json
from pathlib import Path
from fractions import Fraction


@dataclass(frozen=True)
class Policy:
    kind: str
    parameter: int = 0

    @property
    def initial(self):
        return self.parameter if self.kind == "bankroll" else 0

    def step(self, state, failure):
        if self.kind == "bankroll":
            state += -2 if failure else 1
            return state, state < 0
        if self.kind == "streak":
            state = state + 1 if failure else 0
            return state, state == self.parameter
        if self.kind == "never":
            return state, False
        raise ValueError(f"unknown policy {self.kind}")


@dataclass(frozen=True)
class Result:
    prechange_probes: float
    incumbent_rounds: float
    excess_failures: float
    not_switched: float


def evaluate(policy, before=50, after=20, p_stable=.10, p_changed=.80):
    """Propagate the exact discrete state law, using floating-point probabilities.

    End-of-round probes do not count as ordinary decisions. Before the shift,
    a perfect probe rejects the switch and resets the trigger. After the shift,
    it accepts immediately; the challenger is used starting next round.
    """
    if before < 0 or after < 0 or not (0 <= p_stable <= p_changed <= 1):
        raise ValueError("use nonnegative horizons and 0 <= stable <= changed <= 1")
    if policy.kind == "streak" and policy.parameter < 1:
        raise ValueError("a failure streak must be positive")
    if policy.kind == "bankroll" and policy.parameter < 0:
        raise ValueError("initial bankroll must be nonnegative")
    state = {policy.initial: 1.0}
    probes = incumbent = 0.0
    for p, rounds, changed in [(p_stable, before, False), (p_changed, after, True)]:
        for _ in range(rounds):
            if changed:
                incumbent += sum(state.values())
            next_state = defaultdict(float)
            for x, mass in state.items():
                for failed, prob in [(False, 1-p), (True, p)]:
                    if not prob:
                        continue
                    y, trigger = policy.step(x, failed)
                    weight = mass * prob
                    if trigger:
                        if changed:
                            continue  # absorb: now use the challenger
                        probes += weight
                        y = policy.initial
                    next_state[y] += weight
            state = next_state
    return Result(probes, incumbent, (p_changed-p_stable)*incumbent, sum(state.values()))


def saved_costs(directory):
    """Sum observed rule-days and explicit add/delete operations per arm."""
    costs = defaultdict(lambda: [0, 0, 0])
    for path in sorted(directory.glob("*.json")):
        row = json.loads(path.read_text())
        out = costs[row["arm"]]
        out[0] += sum(row["rules_by_day"])
        out[1] += row["adds"] + row["deletes"]
        out[2] += 1
    if not costs:
        raise ValueError(f"no saved runs in {directory}")
    return dict(costs)


def lowest_cost(costs, edit_weight, eligible):
    scores = {a: (Fraction(costs[a][0]) + edit_weight * costs[a][1]) / costs[a][2] for a in eligible}
    floor = min(scores.values())
    return sorted(a for a, score in scores.items() if score == floor)


def main():
    parser = ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--before", type=int, default=50)
    parser.add_argument("--after", type=int, default=20)
    parser.add_argument("--stable", type=float, default=.10)
    parser.add_argument("--changed", type=float, default=.80)
    parser.add_argument("--saved", type=Path, help="directory with the saved bloat runs")
    args = parser.parse_args()
    policies = [Policy("never"), Policy("bankroll", 10)] + [Policy("streak", k) for k in (1, 2, 3, 4, 5, 6, 7)]
    rows = {f"{p.kind}-{p.parameter}": asdict(evaluate(p, args.before, args.after, args.stable, args.changed))
            for p in policies}
    saved = args.saved
    report = {"settings": {k: v for k, v in vars(args).items() if k != "saved"}, "policies": rows}
    if saved is not None:
        costs = saved_costs(saved)
        eligible = {"market", "costly", "sunset", "control"}
        report["saved_rule_days_edits_runs"] = costs
        report["score_winners_excluding_antibureau"] = {
            str(w): lowest_cost(costs, w, eligible)
            for w in [0, 2, Fraction(231, 115), Fraction(5, 2), Fraction(21, 8), 3]
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
