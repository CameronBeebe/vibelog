"""Each stack judges one case: same state, same two Noul questions (rubric.py).

Every runner returns a dict: {supports, undercuts, model, input_tokens, seconds, requests}.
"""

import asyncio
import json
import os
import time
import urllib.request

from pydantic import BaseModel, Field

import rubric
from jev_models import JEV_MODEL, SystemOneRequest, SystemOneResponse

ENDPOINT = "https://api.typesafe.ai/v1/systemone"
PRICE_PER_INPUT_TOKEN = 0.042 / 1e6  # Jev: $0.042 per million input tokens, output free


def _key() -> str:
    k = os.environ.get("TYPESAFE_API_KEY")
    if not k:
        raise RuntimeError("TYPESAFE_API_KEY is not set")
    return k


# ------------------------------------------------------------------ 1. raw Jev (stdlib HTTP, dict access)
def raw_jev(case: dict) -> dict:
    body = json.dumps({"model": JEV_MODEL, "state": rubric.state_for(case), "questions": rubric.questions()}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": "Bearer " + _key(), "Content-Type": "application/json"})
    t = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as f:
        data = json.load(f)
    dt = time.perf_counter() - t
    a = data["answers"]
    return {"supports": float(a["supports"]["noul"]), "undercuts": float(a["undercuts"]["noul"]),
            "model": data.get("model"), "input_tokens": int(data["usage"]["input_tokens"]), "seconds": dt, "requests": 1}


# ------------------------------------------------------------------ 2. raw Jev + Pydantic validation
def jev_pydantic(case: dict) -> dict:
    request = SystemOneRequest(model=JEV_MODEL, state=rubric.state_for(case), questions=rubric.questions())
    t = time.perf_counter()
    body = json.dumps(request.to_wire()).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": "Bearer " + _key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as f:
        raw = json.load(f)
    dt = time.perf_counter() - t
    resp = SystemOneResponse.model_validate(raw).check_against(request)  # typed, range-checked, cross-checked
    return {"supports": resp.answers["supports"].noul, "undercuts": resp.answers["undercuts"].noul,
            "model": resp.model, "input_tokens": resp.usage.input_tokens, "seconds": dt, "requests": 1}


# ------------------------------------------------------------------ 3. Pydantic AI with Jev
class PassageCheck(BaseModel):
    """Judge a passage against a claim."""
    supports: float = Field(ge=0, le=1, description=rubric.SUPPORTS["instructions"])
    undercuts: float = Field(ge=0, le=1, description=rubric.UNDERCUTS["instructions"])


_pai_agent = None


def _agent():
    global _pai_agent
    if _pai_agent is None:
        from pydantic_ai import Agent
        from pydantic_ai.models.typesafe import TypeSafeModel
        _pai_agent = Agent(TypeSafeModel(JEV_MODEL), output_type=PassageCheck)
    return _pai_agent


async def pydantic_ai_jev(case: dict) -> dict:
    t = time.perf_counter()
    res = await _agent().run(json.dumps(rubric.state_for(case)))
    dt = time.perf_counter() - t
    u = res.usage
    return {"supports": res.output.supports, "undercuts": res.output.undercuts,
            "model": res.response.model_name, "input_tokens": int(getattr(u, "input_tokens", 0) or 0),
            "seconds": dt, "requests": int(getattr(u, "requests", 1) or 1)}


# ------------------------------------------------------------------ 4. DSPy with Jev (typed decision outputs)
_dspy_ready = False


def _dspy_predict():
    global _dspy_ready
    import dspy
    from dspy.experimental import Noul
    if not _dspy_ready:
        dspy.configure(lm=dspy.LM(f"typesafe:{JEV_MODEL}", cache=False))
        _dspy_ready = True

    class ClaimCheck(dspy.Signature):
        """Judge a passage against a claim."""
        claim: str = dspy.InputField()
        passage: str = dspy.InputField()
        supports: Noul = dspy.OutputField(desc=rubric.SUPPORTS["instructions"])
        undercuts: Noul = dspy.OutputField(desc=rubric.UNDERCUTS["instructions"])

    p = dspy.Predict(ClaimCheck)
    # DSPy keeps a Noul's criteria in the predictor's fields (set_criteria); same criteria as the other stacks.
    p.set_criteria("supports", rubric.SUPPORTS["criteria"])
    p.set_criteria("undercuts", rubric.UNDERCUTS["criteria"])
    return p


def dspy_jev(case: dict) -> dict:
    p = _dspy_predict()
    s = rubric.state_for(case)
    t = time.perf_counter()
    out = p(claim=s["claim"], passage=s["passage"])
    dt = time.perf_counter() - t
    return {"supports": float(out.supports.probability), "undercuts": float(out.undercuts.probability),
            "model": None, "input_tokens": None, "seconds": dt, "requests": 1}
