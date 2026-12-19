"""Exact information-loss benchmark for episodic delay in replacing a rule.
All likelihoods and error rates are rational; no model, RNG, or network.
"""
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction as F
from itertools import groupby, product


def law(tape, p_old, p_new=None, cut=None):
    weight = F(1)
    for i, failed in enumerate(tape):
        p = p_new if cut is not None and i >= cut else p_old
        weight *= p if failed else 1 - p
    return weight


def grouped(cuts, encode, p_old=F(1,10), p_new=F(4,5), horizon=8):
    if not cuts or any(not 0 <= c < horizon for c in cuts):
        raise ValueError("cuts must be inside the observation window")
    if not 0 < p_old < 1 or not 0 < p_new < 1:
        raise ValueError("failure rates must be inside (0,1)")
    masses = defaultdict(lambda: [F(0), F(0)])
    for tape in product((0, 1), repeat=horizon):
        a = law(tape, p_old)
        b = sum(law(tape, p_old, p_new, c) for c in cuts) / len(cuts)
        bin_ = masses[encode(tape)]
        bin_[0] += a
        bin_[1] += b
    return masses


def calibrated_rule(masses, false_budget=F(1,20), calibration=None):
    """Neyman–Pearson envelope; fractional use of one boundary bin is allowed."""
    if not 0 <= false_budget <= 1:
        raise ValueError("false budget outside [0,1]")
    if calibration is not None and set(calibration) != set(masses):
        raise ValueError("calibration must use the same encoding")
    remain = false_budget
    decisions = {}
    ratio = lambda item: item[1][1] / item[1][0]
    for _, tied in groupby(sorted(masses.items(), key=ratio, reverse=True), key=ratio):
        if not remain:
            break
        group = list(tied)
        null_mass = sum(calibration[key][0] if calibration is not None else a for key, (a, _) in group)
        use = min(remain, null_mass)
        decisions.update({key: use / null_mass for key,_ in group})
        remain -= use
    return decisions


def rates(masses, decisions):
    return tuple(sum(w[i] * decisions.get(key, 0) for key,w in masses.items()) for i in (0,1))


def optimum(masses, false_budget=F(1,20)):
    return rates(masses, calibrated_rule(masses, false_budget))[1]


def encoders(cuts=(2,4,6)):
    return {
        "lifetime count": sum,
        "early/late counts": lambda x: (sum(x[:4]),sum(x[4:])),
        "post-cut counts": lambda x: tuple(sum(x[a:b]) for a,b in zip(cuts,cuts[1:]+(len(x),))),
        "ordered tape": tuple,
    }


def main():
    parser = ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--old", type=F, default=F(1,10))
    parser.add_argument("--new", type=F, default=F(4,5))
    parser.add_argument("--false-budget", type=F, default=F(1,20))
    parser.add_argument("--holdout-old", type=F, default=F(1,5))
    parser.add_argument("--holdout-new", type=F, default=F(3,5))
    args = parser.parse_args()
    for name, encode in encoders().items():
        m = grouped((2,4,6), encode, args.old, args.new)
        rule = calibrated_rule(m, args.false_budget)
        f, p = rates(m, rule)
        noisy = grouped((2,4,6), encode, args.holdout_old, args.holdout_new)
        fh, ph = rates(noisy, rule)
        conservative = calibrated_rule(m, args.false_budget, calibration=noisy)
        fc, pc = rates(m, conservative)
        fch, pch = rates(noisy, conservative)
        print(f"{name:20s} {len(m):3d} states  false {float(f):.2%}, detect {float(p):.6%}"
              f"  -> frozen, changed noise: false {float(fh):.2%}, detect {float(ph):.2%}")
        print(f"  conservative threshold: nominal false {float(fc):.2%}, detect {float(pc):.2%};"
              f" higher-noise false {float(fch):.2%}, detect {float(pch):.2%}")


if __name__ == "__main__":
    main()
