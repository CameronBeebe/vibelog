#!/usr/bin/env python3
"""One-command rerun of the Jev / DSPy / Pydantic comparison after editing labels or cases.

    .venv/bin/python rerun.py [--site /path/to/sciphi-pro] [--cases cases.json] [--concurrency 24] [--offline]

Steps
  1. validate cases.json (ids unique, labels boolean, claim known, split tune/test)
  2. run every stack: raw Jev, Jev + Pydantic, Pydantic AI, Pydantic AI with criteria in the
     description, DSPy, Pydantic Evals. All stacks run at the same time, with one shared limit on
     simultaneous Jev calls (--concurrency, default 24).
  3. analyze -> results/summary.json
  4. copy results/summary.json and cases.json into <site>/vibelog/jev-pydantic-dspy/data/ and run
     build_page.py there, which refills the tables, the two key numbers and the TL;DR numbers.

--offline skips step 2 and rebuilds from the saved results/stack_runs.json. That is enough when only
labels changed, because labels affect Brier and accuracy, not Jev's answers.

Needs TYPESAFE_API_KEY in the environment for step 2. One full rerun is about 6 x 24 = 144 Jev calls,
roughly $0.003.
"""
import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SITE = Path(os.environ.get("SCIPHI_PRO", HERE.parents[1] / "site"))
STACKS = ["raw", "jev_pydantic", "pydantic_ai", "pai_desc", "dspy", "evals"]


def validate(path):
    data = json.loads(Path(path).read_text())
    cases = data["cases"]
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids)), "duplicate case ids"
    for c in cases:
        assert isinstance(c["label"], bool), f"{c['id']}: label must be true or false"
        assert c["claim"] in data["claims"], f"{c['id']}: unknown claim {c['claim']}"
        assert c["split"] in ("tune", "test"), f"{c['id']}: split must be tune or test"
        assert isinstance(c.get("passage"), str) and c["passage"].strip(), f"{c['id']}: empty passage"
    return cases


async def run_all(cases, concurrency):
    import rubric
    import run_compare as rc
    import stacks

    sem = asyncio.Semaphore(concurrency)

    async def call(fn, is_async, case):
        async with sem:
            if is_async:
                return await fn(case)
            return await asyncio.to_thread(fn, case)

    runners = {
        "raw": (stacks.raw_jev, False),
        "jev_pydantic": (stacks.jev_pydantic, False),
        "pydantic_ai": (stacks.pydantic_ai_jev, True),
        "pai_desc": (rc.pai_desc, True),
        "dspy": (stacks.dspy_jev, False),
    }

    async def one_stack(name):
        fn, is_async = runners[name]

        async def one(case):
            for attempt in range(4):
                try:
                    return case["id"], await call(fn, is_async, case)
                except Exception as e:
                    if attempt == 3:
                        return case["id"], {"error": f"{type(e).__name__}: {e}"[:300]}
                    await asyncio.sleep(1.5 * (attempt + 1))
        t = time.perf_counter()
        rows = dict(await asyncio.gather(*(one(c) for c in cases)))
        return name, {"rows": rows, "wall_seconds": time.perf_counter() - t}

    async def evals_stack():
        old = rc.CONCURRENCY
        rc.CONCURRENCY = max(1, concurrency // len(STACKS))  # Pydantic Evals schedules its own cases
        try:
            rows, wall, failures = await rc.run_evals(cases)
        finally:
            rc.CONCURRENCY = old
        return "evals", {"rows": rows, "wall_seconds": wall, "failures": failures}

    t = time.perf_counter()
    done = await asyncio.gather(*(one_stack(n) for n in runners), evals_stack())
    results = {"rubric": rubric.RUBRIC, "stacks": dict(done)}
    for name in STACKS:
        st = results["stacks"][name]
        errs = sum("error" in r or "supports" not in r for r in st["rows"].values())
        print(f"{name:13} wall {st['wall_seconds']:5.2f}s  errors {errs}")
        if errs:
            sys.exit(f"{name}: {errs} cases failed; results not written")
    print(f"all stacks wall {time.perf_counter() - t:.2f}s")
    (HERE / "results" / "stack_runs.json").write_text(json.dumps(results, indent=1))
    toks = [r.get("input_tokens") or 0 for st in results["stacks"].values() for r in st["rows"].values()]
    print(f"approx Jev cost from reported input tokens: USD {sum(toks) * 0.042 / 1e6:.4f} (DSPy and Evals report none)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", default=str(DEFAULT_SITE), help="sciphi-pro checkout (default: $SCIPHI_PRO or ../../site)")
    ap.add_argument("--cases", default=str(HERE / "cases.json"))
    ap.add_argument("--concurrency", type=int, default=24)
    ap.add_argument("--offline", action="store_true", help="reuse results/stack_runs.json, no API calls")
    a = ap.parse_args()

    if Path(a.cases).resolve() != (HERE / "cases.json").resolve():
        shutil.copy(a.cases, HERE / "cases.json")
    cases = validate(HERE / "cases.json")
    print(f"{len(cases)} cases, {sum(c['label'] for c in cases)} labeled supports")

    if not a.offline:
        if not os.environ.get("TYPESAFE_API_KEY"):
            sys.exit("TYPESAFE_API_KEY is not set (or use --offline)")
        asyncio.run(run_all(cases, a.concurrency))

    subprocess.run([sys.executable, "analyze.py"], cwd=HERE, check=True, stdout=subprocess.DEVNULL)

    site = Path(a.site) / "vibelog" / "jev-pydantic-dspy"
    if not (site / "build_page.py").exists():
        sys.exit(f"{site} not found; pass --site /path/to/sciphi-pro")
    shutil.copy(HERE / "results" / "summary.json", site / "data" / "summary.json")
    shutil.copy(HERE / "cases.json", site / "data" / "cases.json")
    subprocess.run([sys.executable, "build_page.py"], cwd=site, check=True)
    gen = Path(a.site) / "scripts" / "generate-page-markdown.mjs"
    if gen.exists():  # refresh the pre-generated Markdown snapshot of the page
        subprocess.run(["node", str(gen)], cwd=a.site, check=True, stdout=subprocess.DEVNULL)
    print(f"page rebuilt: {site / 'index.html'}")


if __name__ == "__main__":
    main()
