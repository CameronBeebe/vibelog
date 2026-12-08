"""Run every (task, model, harness) cell N times and save one JSON file per run in results/runs/.

    OPENROUTER_API_KEY=... python3 run_matrix.py --n 6 --workers 8

Existing run files are skipped, so an interrupted matrix can be resumed.
"""
from __future__ import annotations

import argparse
import itertools
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import harness
import tasks

MODELS = {"small": "google/gemini-3.1-flash-lite", "stronger": "google/gemini-3.8-flash"}
HARNESSES = ("minimal", "scaffolded")
RUNS = Path(__file__).parent / "results" / "runs"


def run_name(task: str, size: str, h: str, i: int) -> Path:
    return RUNS / f"{task}__{size}__{h}__{i}.json"


def one(job):
    task_id, size, h, i = job
    path = run_name(task_id, size, h, i)
    if path.exists():
        return path, None
    r = harness.run_agent(h, MODELS[size], tasks.TASKS[task_id])
    r.update({"size": size, "rep": i})
    path.write_text(json.dumps(r, indent=1))
    return path, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only-task")
    a = ap.parse_args()
    RUNS.mkdir(parents=True, exist_ok=True)
    jobs = [(t, s, h, i) for i in range(1, a.n + 1) for t in tasks.TASKS for s in MODELS for h in HARNESSES
            if not a.only_task or t == a.only_task]
    done = 0
    with ThreadPoolExecutor(a.workers) as ex:
        for path, r in ex.map(one, jobs):
            done += 1
            if r:
                print(f"[{done}/{len(jobs)}] {path.name}: {'PASS' if r['success'] else 'fail'} "
                      f"${r['cost_usd']:.4f} {r['turns']} turns ({r['status']}; {r['why'][:60]})", flush=True)


if __name__ == "__main__":
    main()
