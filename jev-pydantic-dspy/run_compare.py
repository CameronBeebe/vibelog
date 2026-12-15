"""Run claim-support@1 through each stack on the 24 labeled cases, in parallel, and save results/.

Stacks
  raw            stdlib HTTP, dict access, no validation
  jev_pydantic   same HTTP call, request and response validated by Pydantic (jev_models.py)
  pydantic_ai    Pydantic AI Agent(TypeSafeModel), output_type = Pydantic model with float 0..1 fields
  pai_desc       same, with the criteria folded into each field description
  dspy           DSPy Predict with Noul outputs and set_criteria
  evals          Pydantic Evals Dataset + a Jev-backed evaluator (judge_questions)
All send the same state and the same two Noul questions, except pydantic_ai, which cannot attach
Noul criteria to float fields (see README).
"""
import asyncio
import json
import statistics
import time
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

import rubric
import stacks

HERE = Path(__file__).parent
OUT = HERE / "results"
CONCURRENCY = 12


async def run_stack(name, fn, cases, is_async):
    sem = asyncio.Semaphore(CONCURRENCY)

    async def one(case):
        async with sem:
            for attempt in range(4):
                try:
                    r = await fn(case) if is_async else await asyncio.to_thread(fn, case)
                    return case["id"], r
                except Exception as e:  # retry transient errors
                    if attempt == 3:
                        return case["id"], {"error": f"{type(e).__name__}: {e}"[:300]}
                    await asyncio.sleep(1.5 * (attempt + 1))
    t = time.perf_counter()
    rows = dict(await asyncio.gather(*(one(c) for c in cases)))
    return rows, time.perf_counter() - t


# ------------------------------------------------------------------ Pydantic AI, criteria in description
_desc_agent = None


def _desc(q):
    c = q["criteria"]
    return f'{q["instructions"]} Yes: {c["true"]} No: {c["false"]}'


async def pai_desc(case):
    global _desc_agent
    from pydantic import Field
    from pydantic_ai import Agent
    from pydantic_ai.models.typesafe import TypeSafeModel
    if _desc_agent is None:
        class DescCheck(BaseModel):
            """Judge a passage against a claim."""
            supports: float = Field(ge=0, le=1, description=_desc(rubric.SUPPORTS))
            undercuts: float = Field(ge=0, le=1, description=_desc(rubric.UNDERCUTS))
        _desc_agent = Agent(TypeSafeModel(stacks.JEV_MODEL), output_type=DescCheck)
    t = time.perf_counter()
    res = await _desc_agent.run(json.dumps(rubric.state_for(case)))
    return {"supports": res.output.supports, "undercuts": res.output.undercuts, "model": res.response.model_name,
            "input_tokens": int(res.usage.input_tokens or 0), "seconds": time.perf_counter() - t, "requests": 1}


# ------------------------------------------------------------------ Pydantic Evals with Jev as the evaluator
async def run_evals(cases):
    from pydantic_evals import Case, Dataset
    from pydantic_evals.evaluators import Evaluator, EvaluatorContext
    from pydantic_evals.evaluators.llm_as_a_judge import judge_questions

    got = {}

    @dataclass
    class JevSupport(Evaluator):
        async def evaluate(self, ctx: EvaluatorContext):
            t = time.perf_counter()
            ans = await judge_questions(json.dumps(ctx.inputs), stacks.PassageCheck, model="typesafe:jev-latest")
            got[ctx.name] = {"supports": float(ans["supports"].value), "undercuts": float(ans["undercuts"].value),
                             "seconds": time.perf_counter() - t, "model": None, "input_tokens": None, "requests": 1}
            return {"jev_supports": got[ctx.name]["supports"]}

    ds = Dataset(name="claim_support", cases=[
        Case(name=c["id"], inputs=rubric.state_for(c), metadata={"label": c["label"], "split": c["split"]}) for c in cases],
        evaluators=[JevSupport()])
    t = time.perf_counter()
    report = await ds.evaluate(lambda x: x["passage"], max_concurrency=CONCURRENCY, progress=False)
    wall = time.perf_counter() - t
    for c in report.cases:
        pass
    return got, wall, len(report.failures)


async def main():
    OUT.mkdir(exist_ok=True)
    cases = rubric.CASES
    results = {"rubric": rubric.RUBRIC, "stacks": {}}
    for name, fn, is_async in [("raw", stacks.raw_jev, False), ("jev_pydantic", stacks.jev_pydantic, False),
                               ("pydantic_ai", stacks.pydantic_ai_jev, True), ("pai_desc", pai_desc, True),
                               ("dspy", stacks.dspy_jev, False)]:
        rows, wall = await run_stack(name, fn, cases, is_async)
        results["stacks"][name] = {"rows": rows, "wall_seconds": wall}
        errs = sum("error" in r for r in rows.values())
        print(f"{name:13} wall {wall:5.2f}s  errors {errs}")
    rows, wall, failures = await run_evals(cases)
    results["stacks"]["evals"] = {"rows": rows, "wall_seconds": wall, "failures": failures}
    print(f"{'evals':13} wall {wall:5.2f}s  failures {failures}")
    (OUT / "stack_runs.json").write_text(json.dumps(results, indent=1))

if __name__ == "__main__":
    asyncio.run(main())
