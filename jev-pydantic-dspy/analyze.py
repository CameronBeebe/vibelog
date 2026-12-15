"""Turn results/stack_runs.json into the comparison table (results/summary.json).

Decision rule (skill section 4/5): supports >= 0.7 -> supported; <= 0.3 -> not supported; between -> review.
Accuracy counts a review as not correct. Also reported: Brier score of `supports` against the label,
and accuracy among decided cases only.
"""
import json
import statistics
from pathlib import Path

import rubric

HERE = Path(__file__).parent
R = HERE / "results"
PRICE = 0.042 / 1e6

LABELS = {
    "raw": "Raw Jev (stdlib HTTP)",
    "jev_pydantic": "Jev + Pydantic validation",
    "pydantic_ai": "Pydantic AI with Jev",
    "pai_desc": "Pydantic AI, criteria in the description",
    "dspy": "DSPy with Jev",
    "evals": "Pydantic Evals, Jev as judge",
}


def metrics(rows, cases, yes=rubric.YES, no=rubric.NO):
    n = len(cases)
    brier = sum((rows[c["id"]]["supports"] - int(c["label"])) ** 2 for c in cases) / n
    verdicts = {c["id"]: rubric.verdict(rows[c["id"]]["supports"], yes, no) for c in cases}
    correct = sum((verdicts[c["id"]] == "supported") == c["label"] and verdicts[c["id"]] != "review" for c in cases)
    review = sum(v == "review" for v in verdicts.values())
    wrong = n - correct - review
    decided = n - review
    return {"n": n, "brier": round(brier, 4), "correct": correct, "review": review, "wrong": wrong,
            "accuracy": round(correct / n, 3), "accuracy_decided": round(correct / decided, 3) if decided else None,
            "verdicts": verdicts}


def main():
    runs = json.loads((R / "stack_runs.json").read_text())["stacks"]
    loc = json.loads((R / "loc.json").read_text())
    cases = rubric.CASES
    by_id = {c["id"]: c for c in cases}
    summary = {"rubric": rubric.RUBRIC, "thresholds": {"yes": rubric.YES, "no": rubric.NO}, "stacks": {}}
    for name, st in runs.items():
        rows = st["rows"]
        m_all = metrics(rows, cases)
        m_test = metrics(rows, [c for c in cases if c["split"] == "test"])
        secs = sorted(r["seconds"] for r in rows.values())
        toks = [r["input_tokens"] for r in rows.values() if r.get("input_tokens")]
        summary["stacks"][name] = {
            "label": LABELS[name],
            "all": {k: v for k, v in m_all.items() if k != "verdicts"},
            "test": {k: v for k, v in m_test.items() if k != "verdicts"},
            "median_seconds": round(statistics.median(secs), 3),
            "wall_seconds": round(st["wall_seconds"], 2),
            "mean_input_tokens": round(sum(toks) / len(toks)) if toks else None,
            "cost_usd_per_case": round(sum(toks) / len(toks) * PRICE, 8) if toks else None,
            "loc": loc.get(name if name != "pai_desc" else "pydantic_ai"),
        }
    # agreement between stacks: mean absolute difference of `supports` vs raw
    raw = runs["raw"]["rows"]
    for name, st in runs.items():
        d = [abs(st["rows"][c["id"]]["supports"] - raw[c["id"]]["supports"]) for c in cases]
        summary["stacks"][name]["mean_abs_diff_vs_raw"] = round(sum(d) / len(d), 4)
        summary["stacks"][name]["max_abs_diff_vs_raw"] = round(max(d), 3)
    rep = json.loads((R / "repeat_raw.json").read_text())
    spreads = [max(rep[k][c["id"]]["supports"] for k in rep) - min(rep[k][c["id"]]["supports"] for k in rep) for c in cases]
    summary["repeat_noise"] = {"runs": len(rep), "mean_spread": round(sum(spreads) / len(spreads), 4), "max_spread": round(max(spreads), 3)}
    summary["cases"] = [{"id": c["id"], "claim": rubric.CLAIMS[c["claim"]], "passage": c["passage"], "label": c["label"],
                         "kind": c["kind"], "split": c["split"], "borderline": c.get("borderline", False),
                         "supports": {n: runs[n]["rows"][c["id"]]["supports"] for n in runs},
                         "undercuts": {n: runs[n]["rows"][c["id"]]["undercuts"] for n in runs}} for c in cases]
    (R / "summary.json").write_text(json.dumps(summary, indent=1))
    for n, s in summary["stacks"].items():
        a = s["all"]
        print(f"{s['label']:42} Brier {a['brier']:.4f}  ok {a['correct']:2}/{a['n']}  review {a['review']}  wrong {a['wrong']}  "
              f"median {s['median_seconds']}s  tok {s['mean_input_tokens']}  loc {s['loc']}  |diff vs raw| {s['mean_abs_diff_vs_raw']}")
    print("repeat noise", summary["repeat_noise"])


if __name__ == "__main__":
    main()
