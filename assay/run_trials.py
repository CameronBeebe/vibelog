"""Precompute everything the page shows: python3 run_trials.py  ->  results/page_data.json (deterministic)."""
from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np

import assay as A
import toyshop as T

TRIALS = 500           # keep-or-drop decisions per (edit, method)
DETAIL = 40            # trials stored in full for the page's "run another" button
POOL = 400             # held-out tasks per trial (the paper's WebShop test set is 400; validation is 120)
AB_SIZES = (20, 40, 80, 160)
OUT = Path(__file__).parent / "results" / "page_data.json"


def heldout_stream(edit, trial_seed):
    """Fresh held-out tasks for one trial; run H once on each (the round's shared logs), then yield
    (task, prefix) at the state where the edit first acts, one per task, in a random order; reserve tasks after."""
    rng = random.Random(trial_seed)
    batch = 0
    while True:
        tasks = T.make_tasks(POOL, trial_seed * 1000 + batch)
        logs = [T.run(t, rng) for t in tasks]
        states = [(lg.task, lg.actions[:k]) for lg in logs if (k := T.first_activation(lg, edit)) >= 0]
        rng.shuffle(states)
        yield from states
        batch += 1


def truth(edit, n=20000, seed=7):
    rng = random.Random(seed)
    tasks = T.make_tasks(n, 900 + seed)
    whole = np.mean([T.run(t, rng, edit).success for t in tasks]) - np.mean([T.run(t, rng).success for t in tasks])
    logs = [T.run(t, rng) for t in tasks]
    st = [(lg.task, lg.actions[:k]) for lg in logs if (k := T.first_activation(lg, edit)) >= 0]
    ds = [a - b for a, b in (A.pair(t, p, edit, rng) for t, p in st)]
    return {"whole_run_effect": float(whole), "effect_where_it_acts": float(np.mean(ds)),
            "activation_rate": len(st) / n}


def run_gate(edit, trial, whole):
    rng = random.Random(10_000 + trial)
    stream = heldout_stream(edit, 50_000 + trial)
    if whole:
        fn = lambda st: A.whole_run_pair(st[0], edit, rng)
    else:
        fn = lambda st: A.pair(st[0], st[1], edit, rng)
    r = A.gate(stream, fn, rng)
    return {"admitted": r.admitted, "states": r.states, "rollouts": r.rollouts, "counts": list(r.counts),
            "trace": r.trace, "reason": r.reason}


def run_ab(edit, trial, n):
    rng = random.Random(20_000 + trial)
    tasks = T.make_tasks(n, 70_000 + trial)
    return A.score_went_up(tasks, edit, rng)


def locate_demo():
    """Discovery round of H0: 120 tasks x 3 seeds -> cases; what share of the top 20 (<= 2 per task) part at
    a results page where the failing run paged on without opening a product (the mechanism the fix targets)?"""
    rng = random.Random(3)
    tasks = T.make_tasks(120, 31)
    allc = []
    for t in tasks:
        runs = [T.run(t, rng) for _ in range(3)]
        for pr, k, f in A.cases(runs):
            allc.append((pr, k, f))
    allc.sort(key=lambda c: -c[0])
    top, per = [], {}
    for pr, k, f in allc:
        if per.get(f.task.tid, 0) < 2:
            top.append((pr, k, f)); per[f.task.tid] = per.get(f.task.tid, 0) + 1
        if len(top) == 20:
            break
    def kind(k, f):
        a = f.actions[k] if k < len(f.actions) else ""
        if a.startswith("open") and k == 1:
            return "item 1 pick"
        if a.startswith("search["):
            return "item 2 query"
        if a == "next":
            return "item 2 paging"
        return "other"
    kinds = {}
    for _, k, f in top:
        kinds[kind(k, f)] = kinds.get(kind(k, f), 0) + 1
    # an example like the paper's Figure 1(1): 12 runs of one task
    ex_rng = random.Random(12)
    for t in T.make_tasks(200, 77):
        runs = [T.run(t, ex_rng) for _ in range(12)]
        w = sum(r.success for r in runs)
        if 6 <= w <= 9:
            cs = A.cases(runs)
            forks = sorted({k for _, k, _ in cs})
            break
    return {"top_cases": len(top), "top_case_fork_kinds": kinds, "discovery": "120 tasks x 3 seeds",
            "example": {"runs": 12, "passed": w, "fork_steps": forks, "step_limit": T.STEP_LIMIT}}


def local_rates(edit, trials=200):
    out = []
    for tr in range(trials):
        rng = random.Random(30_000 + tr)
        stream = heldout_stream(edit, 80_000 + tr)
        states = [next(stream) for _ in range(A.LOC_STATES)]
        out.append(A.local_test(states, edit, rng))
    return {"pass_rate": float(np.mean([o["passed"] for o in out])),
            "mean_rollouts": float(np.mean([o["rollouts"] for o in out]))}


def summarize(rows):
    return {"kept": float(np.mean([r["admitted"] for r in rows])),
            "mean_rollouts": float(np.mean([r["rollouts"] for r in rows])),
            "n": len(rows)}


def main():
    data = {"source": "toy simulation (no model calls); see README", "trials": TRIALS, "pool": POOL,
            "step_limit": T.STEP_LIMIT, "edits": {}, "locate": locate_demo(),
            "constants": {"batch": A.BATCH, "plan": A.PLAN, "cap": A.CAP, "p_threshold": A.P_THRESH,
                          "p1_stop": A.P1_STOP, "completions": A.N_COMPLETIONS, "a_extend": A.A_EXTEND}}
    base_rng = random.Random(1)
    data["h0_success"] = float(np.mean([T.run(t, base_rng).success for t in T.make_tasks(20000, 5)]))
    for key, edit in T.EDITS.items():
        assay_rows = [run_gate(edit, i, False) for i in range(TRIALS)]
        whole_rows = [run_gate(edit, i, True) for i in range(TRIALS)]
        ab = {n: [run_ab(edit, i, n) for i in range(TRIALS)] for n in AB_SIZES}
        data["edits"][key] = {
            "label": edit.label, "kind": edit.kind, "note": edit.note, "truth": truth(edit),
            "local_test": local_rates(edit),
            "assay": {**summarize(assay_rows), "detail": assay_rows[:DETAIL],
                      "reasons": {r: sum(x["reason"] == r for x in assay_rows) for r in sorted({x["reason"] for x in assay_rows})}},
            "whole_gate": {**summarize(whole_rows), "detail": whole_rows[:DETAIL]},
            "score_up": {str(n): {**summarize(rows), "detail": [{"base": r["base"], "new": r["new"]} for r in rows[:DETAIL]]}
                         for n, rows in ab.items()},
        }
        print(key, json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != 'detail'})
                               for k, v in data["edits"][key].items() if k in ("truth", "local_test", "assay", "whole_gate")}))
        print("   score_up", {n: round(data["edits"][key]["score_up"][str(n)]["kept"], 3) for n in AB_SIZES})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":")))
    print("wrote", OUT.name, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
