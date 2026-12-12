"""ASSAY's three stages, at toy scale, after arXiv:2612.17171 (Sections 3.2-3.4, Appendix A.1, A.4).

Locate: prefix tree over repeated runs, Beta posterior per node, priority = g^2/(h+lambda) + kappa*sigma (Eq. 3).
Test:   paired on/off continuations from the replayed state where the edit first acts; P_loc (Eq. 4), a-bar (Eq. 7).
Admit:  one pair per held-out state, batches of 5 against a plan of 20, P_adm = Pr[Bin(n10+n01+1, 1/2) <= n10]
        (Eq. 5), predictive stop at P1 >= 0.99 over 2,000 Dirichlet completions, boundary extension to 120 states.
Plus the outcome-only baselines the paper ablates (Table 2, "Whether to keep").
"""
from __future__ import annotations

import math
from functools import lru_cache
import random
from dataclasses import dataclass, field

import numpy as np

import toyshop as T

# Constants from the paper (Table 4)
LAMBDA, KAPPA = 0.25, 0.5
LOC_STATES, LOC_PAIRS, LOC_EARLY = 20, 2, 10
P_THRESH, MIN_STATES = 0.9, 4
BATCH, PLAN, CAP = 5, 20, 120
P1_STOP, N_COMPLETIONS = 0.99, 2000
BOUNDARY_LO, A_EXTEND = 0.5, 0.10


# ------------------------------------------------------------------ Locate (Section 3.2)

@dataclass
class Node:
    key: tuple
    wins: int = 0
    losses: int = 0
    children: dict = field(default_factory=dict)

    def posterior(self):
        a, b = 1 + self.wins, 1 + self.losses
        mu = a / (a + b)
        sd = math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1)))
        return mu, sd

    def priority(self):
        mu, sd = self.posterior()
        g, h = mu - 1, mu * (1 - mu)
        return g * g / (h + LAMBDA) + KAPPA * sd


def prefix_tree(trajs: list) -> Node:
    """Merge one task's runs: each node is an executed prefix keyed by (action, first 200 chars of obs)."""
    root = Node(("root",))
    for tr in trajs:
        node = root
        node.wins += tr.success; node.losses += not tr.success
        for a, o in zip(tr.actions, tr.obs):
            key = (a, o[:200])
            node = node.children.setdefault(key, Node(key))
            node.wins += tr.success; node.losses += not tr.success
    return root


def cases(trajs: list) -> list:
    """For each failing run, its closest passing run (longest shared prefix) and the node where they part.
    Returns (priority, fork_step, fail_traj); half priority when no passing run exists (Table 4)."""
    root = prefix_tree(trajs)
    passing = [t for t in trajs if t.success]
    out = []
    for f in (t for t in trajs if not t.success):
        if passing:
            def shared(p):
                n = 0
                for a, b, c, d in zip(f.actions, p.actions, f.obs, p.obs):
                    if (a, c[:200]) != (b, d[:200]):
                        break
                    n += 1
                return n
            k = max(shared(p) for p in passing)
            node = root
            for a, o in list(zip(f.actions, f.obs))[:k]:
                node = node.children[(a, o[:200])]
            out.append((node.priority(), k, f))
        else:
            out.append((root.priority() / 2, 0, f))
    return out


# ------------------------------------------------------------------ paired continuations

def pair(task, prefix, edit, rng):
    """One on/off pair from the replayed state: (Y_on, Y_off). Both arms share the prefix and differ only in the edit."""
    on = T.run(task, rng, edit, prefix=prefix).success
    off = T.run(task, rng, None, prefix=prefix).success
    return int(on), int(off)


# ------------------------------------------------------------------ Test: local, in-sample (Section 3.3, Eq. 4, 7)

def p_loc(per_state, rng, draws=4000):
    """Pr[mean_s (p_on_s - p_off_s) > 0], independent Beta(1+w, 1+r-w) per arm and state, by Monte Carlo."""
    if not per_state:
        return 0.0
    g = np.random.default_rng(rng.randrange(2**32))
    diff = np.zeros(draws)
    for w_on, w_off, r in per_state:
        diff += g.beta(1 + w_on, 1 + r - w_on, draws) - g.beta(1 + w_off, 1 + r - w_off, draws)
    return float((diff > 0).mean())


def local_test(states, edit, rng):
    """states: list of (task, prefix) where the edit first acts in in-sample logs. Returns dict."""
    per, rollouts = [], 0
    for i, (task, prefix) in enumerate(states[:LOC_STATES]):
        ys = [pair(task, prefix, edit, rng) for _ in range(LOC_PAIRS)]
        rollouts += 2 * LOC_PAIRS
        per.append((sum(y[0] for y in ys), sum(y[1] for y in ys), LOC_PAIRS, task.tid))
        if i + 1 == LOC_EARLY and np.mean([(a - b) / r for a, b, r, _ in per]) <= 0:
            break
    by_task = {}
    for a, b, r, tid in per:
        by_task.setdefault(tid, []).append((a - b) / r)
    a_bar = float(np.mean([np.mean(v) for v in by_task.values()])) if by_task else 0.0
    p = p_loc([(a, b, r) for a, b, r, _ in per], rng)
    return {"passed": p >= P_THRESH and a_bar > 0 and len(per) >= MIN_STATES, "p_loc": p, "a_bar": a_bar,
            "states": len(per), "rollouts": rollouts}


# ------------------------------------------------------------------ Admit: sequential gate (Section 3.4, A.4)

@lru_cache(maxsize=None)
def p_adm(n10: int, n01: int) -> float:
    """Pr[pi10 > pi01] under Dirichlet(1 + counts) = Pr[Bin(n10 + n01 + 1, 1/2) <= n10]."""
    n = n10 + n01 + 1
    return sum(math.comb(n, k) for k in range(n10 + 1)) / 2 ** n


def decide(counts) -> bool:
    """Admission rule on paired-outcome counts (n00, n01, n10, n11)."""
    n00, n01, n10, n11 = counts
    n = sum(counts)
    return n >= MIN_STATES and (n10 - n01) / n > 0 and p_adm(n10, n01) >= P_THRESH


def predictive_p1(counts, remaining: int, g: np.random.Generator) -> float:
    """Share of 2,000 simulated completions of the plan whose decision equals the current one."""
    if remaining <= 0:
        return 1.0
    now = decide(counts)
    pis = g.dirichlet(np.array(counts) + 1.0, N_COMPLETIONS)
    extra = g.multinomial(remaining, pis)
    tot = extra + np.array(counts)
    n01, n10 = tot[:, 1], tot[:, 2]
    n = tot.sum(1)
    # vectorised decide(): P_adm >= 0.9 and a-bar > 0 (n >= 4 holds at plan end)
    padm = np.array([p_adm(int(a), int(b)) for a, b in zip(n10, n01)])  # p_adm is cached
    future = (n10 > n01) & (padm >= P_THRESH) & (n >= MIN_STATES)
    return float((future == now).mean())


@dataclass
class GateResult:
    admitted: bool
    states: int
    rollouts: int
    counts: tuple
    trace: list            # paired difference D per state, in order
    reason: str


def gate(state_stream, pair_fn, rng) -> GateResult:
    """Sequential admission. state_stream yields held-out states (one per task, fixed random order, then reserve
    tasks); pair_fn(state) -> (Y_on, Y_off). Batches of 5 against a plan of 20; stop when P1 >= 0.99; at the plan,
    decide off the boundary; on the boundary (P_adm in [0.5, 0.9) or < 4 states) continue while a-bar >= 0.10, <= 120."""
    g = np.random.default_rng(rng.randrange(2**32))
    counts = [0, 0, 0, 0]
    trace = []
    while True:
        for _ in range(BATCH):
            y_on, y_off = pair_fn(next(state_stream))
            counts[2 * y_on + y_off] += 1   # index: 00, 01, 10, 11
            trace.append(y_on - y_off)
        n = len(trace)
        n10, n01 = counts[2], counts[1]
        a_bar = (n10 - n01) / n
        if n < PLAN:
            if predictive_p1(counts, PLAN - n, g) >= P1_STOP:
                return GateResult(decide(counts), n, 2 * n, tuple(counts), trace, "predictive stop")
            continue
        pa = p_adm(n10, n01)
        on_boundary = BOUNDARY_LO <= pa < P_THRESH or n < MIN_STATES
        if not on_boundary:
            return GateResult(decide(counts), n, 2 * n, tuple(counts), trace, "plan reached")
        if a_bar < A_EXTEND or n >= CAP:
            return GateResult(decide(counts), n, 2 * n, tuple(counts), trace, "boundary: stopped")


# ------------------------------------------------------------------ outcome-only baselines (Table 2, "Whether to keep")

def score_went_up(tasks, edit, rng):
    """Run H and H+edit once each on the same tasks (whole runs, independent randomness); keep if the edit's
    success count is strictly higher. Rollouts = 2 * len(tasks)."""
    base = sum(T.run(t, rng).success for t in tasks)
    new = sum(T.run(t, rng, edit).success for t in tasks)
    return {"admitted": new > base, "base": base, "new": new, "rollouts": 2 * len(tasks)}


def whole_run_pair(task, edit, rng):
    """A whole-trajectory pair from step 0 on the same task (the 'whole trajectories, no replay' ablation)."""
    return int(T.run(task, rng, edit).success), int(T.run(task, rng).success)
