"""A toy for the JAZ update to the Freehand post: what survives a very long session, and what the host still enforces.

Nothing here calls a model. It is a small expected-value model of three ways to keep an agent going past its context
window, so a reader can move the assumptions and see which result follows from which.

  preset  a fixed-workflow harness with threshold auto-compaction: at 70% of the window the old context is replaced
          by a summary, and the summary keeps the one fact you will need later with probability `keep`.
  bare    a Freehand-style loop: one shell, the history as an editable file, a meter. The model decides when and what
          to prune. The toy gives it the SAME `keep` as the preset arm on purpose: nothing in the Freehand paper says a
          model-chosen prune keeps more or fewer facts than a threshold summary, so that stays an open question.
  jaz     a JAZ-style `invoke` loop (Li et al., arXiv:2609.26891): at 70% of the window the agent delegates the rest of
          the work to a sub-invoke ("tail-recursive delegation") and hands over the whole history BY REFERENCE (a
          variable, `prev_history`). Nothing is thrown away; the fact is recovered only if the agent thinks to search
          the history, which the toy gives probability `search`.

Host boundaries (what stays outside the model's choices in each arm):
  all arms   a total budget (here: model calls) and, in the paper's words, permissions and sandboxing.
  jaz        a recursion limit. Tail-recursive delegation nests one level deeper every time, so the depth limit caps
             how long a session can get. In the paper's StuLife example the agent reached depth 66 after 65 delegations.

Every number the toy prints is its own; the paper's measured results are in sources/claims.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ARMS = ("preset", "bare", "jaz")
DEFAULTS = dict(window_k=100, trigger=0.7, turn_k=1, keep=0.7, search=0.8, max_depth=None, budget=None)


def segment_turns(window_k: float = 100, trigger: float = 0.7, turn_k: float = 1) -> int:
    """Turns that fit before the context reaches `trigger` of the window and gets squeezed or delegated."""
    if window_k <= 0 or trigger <= 0 or turn_k <= 0:
        raise ValueError("window_k, trigger and turn_k must be positive")
    return max(1, int(window_k * trigger / turn_k))


def run(gap: int, *, window_k: float = 100, trigger: float = 0.7, turn_k: float = 1, keep: float = 0.7,
        search: float = 0.8, max_depth: int | None = None, budget: int | None = None) -> dict:
    """Expected result when the fact is stated at turn 0 of a fresh context and asked about `gap` turns later.

    Returns {arm: {"squeezes", "depth", "recall", "stopped", "stopped_at"}}. `recall` is the chance the fact is still
    reachable when the question comes (None if the host stopped the run first); `stopped` is None, "budget" or "depth".
    """
    if gap < 0:
        raise ValueError("gap must be >= 0")
    for name, p in (("keep", keep), ("search", search)):
        if not 0 <= p <= 1:
            raise ValueError(f"{name} must be between 0 and 1")
    seg = segment_turns(window_k, trigger, turn_k)
    n = gap // seg  # squeezes or delegations crossed between the fact and the question
    out = {}
    for arm in ARMS:
        depth = 1 + n if arm == "jaz" else 1
        r = {"squeezes": n, "depth": depth, "recall": None, "stopped": None, "stopped_at": None}
        budget_at = budget if budget is not None and gap > budget else None
        depth_at = max_depth * seg if arm == "jaz" and max_depth is not None and depth > max_depth else None
        # Depth blocks at the boundary; budget still permits a question at that call count.
        if depth_at is not None and (budget_at is None or depth_at <= budget_at):
            r["stopped"], r["stopped_at"] = "depth", depth_at
        elif budget_at is not None:
            r["stopped"], r["stopped_at"] = "budget", budget_at
        elif n == 0:
            r["recall"] = 1.0
        elif arm == "jaz":
            r["recall"] = search
        else:
            r["recall"] = keep ** n
        out[arm] = r
    return out


def grid() -> list[dict]:
    """A small fixed grid of cases; the page's JavaScript is tested against it so the two implementations agree."""
    cases = []
    for gap in (0, 70, 300, 4550):
        for keep in (0.5, 0.95):
            for search in (0.6, 1.0):
                for max_depth in (None, 66):
                    for budget in (None, 500):
                        p = dict(DEFAULTS, gap=gap, keep=keep, search=search, max_depth=max_depth, budget=budget)
                        cases.append({"params": p, "result": run(**p)})
    for gap, budget in ((1200, 1000), (1200, 250), (1200, 350), (350, 350), (349, 350)):
        p = dict(DEFAULTS, gap=gap, max_depth=5, budget=budget)
        cases.append({"params": p, "result": run(**p)})
    return cases


def fmt(r: dict) -> str:
    if r["stopped"]:
        return f"stopped by host ({r['stopped']}) at turn {r['stopped_at']}"
    return f"{r['recall'] * 100:.0f}% (squeezes {r['squeezes']}, depth {r['depth']})"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gap", type=int, default=300, help="turns between the fact and the question")
    ap.add_argument("--keep", type=float, default=DEFAULTS["keep"])
    ap.add_argument("--search", type=float, default=DEFAULTS["search"])
    ap.add_argument("--max-depth", type=int, default=None, help="host recursion limit (applies to jaz only)")
    ap.add_argument("--budget", type=int, default=None, help="host cap on total model calls (all arms)")
    ap.add_argument("--write-grid", type=Path, help="write the cross-check grid used by the page tests, then exit")
    a = ap.parse_args(argv)
    if a.write_grid:
        a.write_grid.write_text(json.dumps(grid(), separators=(",", ":")))
        print(f"{len(grid())} cases -> {a.write_grid}")
        return 0
    res = run(a.gap, keep=a.keep, search=a.search, max_depth=a.max_depth, budget=a.budget)
    for arm in ARMS:
        print(f"{arm:7s} {fmt(res[arm])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
