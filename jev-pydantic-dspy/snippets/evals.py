import json
from dataclasses import dataclass
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext
from pydantic_evals.evaluators.llm_as_a_judge import judge_questions

@dataclass
class JevSupport(Evaluator):
    async def evaluate(self, ctx: EvaluatorContext):
        ans = await judge_questions(json.dumps(ctx.inputs), PassageCheck, model="typesafe:jev-latest")
        return {"jev_supports": ans["supports"].value}

dataset = Dataset(name="claim_support", cases=[Case(name=c["id"], inputs=state_for(c), metadata={"label": c["label"]}) for c in cases],
                  evaluators=[JevSupport()], report_evaluators=[Calibration()])
report = dataset.evaluate_sync(lambda x: x["passage"], max_concurrency=12)
