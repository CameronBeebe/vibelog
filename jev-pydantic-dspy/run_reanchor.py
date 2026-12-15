"""DSPy ReAnchor on the tune split (12 cases), scored on the held-out test split (12 cases)."""
import json
from pathlib import Path
import rubric, stacks_tuning

runs = json.loads(Path("results/stack_runs.json").read_text())["stacks"]["dspy"]["rows"]
tune = [c for c in rubric.CASES if c["split"] == "tune"]
test = [c for c in rubric.CASES if c["split"] == "test"]
r = stacks_tuning.fit_threshold(tune, test)
thr = r["threshold"]

def acc_at(cases, t):
    return sum((runs[c["id"]]["supports"] >= t) == c["label"] for c in cases) / len(cases)

out = {"fitted_threshold": thr, "report": json.loads(json.dumps(r["report"], default=str)),
       "accuracy_at_0.5": {"tune": acc_at(tune, 0.5), "test": acc_at(test, 0.5)},
       "accuracy_at_fitted": {"tune": acc_at(tune, thr), "test": acc_at(test, thr)}}
Path("results/reanchor.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != "report"}, indent=1))
print([f.get("skipped", f.get("threshold")) for f in out["report"]["fitted"]])
