"""Generate, then judge.

A cheap generative model (OpenRouter, Safety Retention providers, no first-party OpenAI) writes a
Pydantic `Extraction`. Pydantic checks the SHAPE (and retries on invalid output). Jev then checks the
MEANING with one Noul per rule, through Pydantic AI's TypeSafeModel, all rules in one request.

Also: the same Jev checks on hand-written flawed extractions, to see which flaws Jev catches.
"""
import asyncio
import json
import os
import time
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

HERE = Path(__file__).parent
DATA = json.loads((HERE / "extraction_cases.json").read_text())
GEN_MODEL = "openrouter:deepseek/deepseek-v4.1-flash"


class ActionItem(BaseModel):
    owner: str = Field(description="Who is responsible")
    task: str = Field(description="What they will do")


class Extraction(BaseModel):
    """Action items and decisions extracted from a meeting note."""
    items: list[ActionItem]
    decisions: list[str] = Field(description="Decisions the note says were made")


class ExtractionCheck(BaseModel):
    """Check an extraction against the meeting note it came from."""
    items_in_note: float = Field(ge=0, le=1, description="Is every action item in `extraction` stated in `note`?")
    owners_correct: float = Field(ge=0, le=1, description="Is the owner of every action item in `extraction` the person the `note` assigns it to?")
    nothing_missed: float = Field(ge=0, le=1, description="Does `extraction` include every action item that `note` assigns to someone?")
    decisions_real: float = Field(ge=0, le=1, description="Does `extraction` list as decisions only things the `note` says were decided?")


RULES = list(ExtractionCheck.model_fields)


def schema_ok(obj) -> bool:
    try:
        Extraction.model_validate(obj)
        return True
    except ValidationError:
        return False


async def judge(note: str, extraction: dict) -> dict:
    from pydantic_ai import Agent
    from pydantic_ai.models.typesafe import TypeSafeModel
    agent = Agent(TypeSafeModel("jev-latest"), output_type=ExtractionCheck)
    t = time.perf_counter()
    res = await agent.run(json.dumps({"note": note, "extraction": extraction}))
    return {**res.output.model_dump(), "seconds": time.perf_counter() - t,
            "input_tokens": int(res.usage.input_tokens or 0), "model": res.response.model_name}


async def extract(note: str) -> dict:
    from pydantic_ai import Agent
    agent = Agent(GEN_MODEL, output_type=Extraction,
                  instructions="Extract action items (owner and task) and decisions. Include only what the note states; do not invent any.",
                  retries=2)
    t = time.perf_counter()
    res = await agent.run(note)
    u = res.usage
    return {"extraction": res.output.model_dump(), "seconds": time.perf_counter() - t,
            "requests": int(u.requests or 1), "input_tokens": int(u.input_tokens or 0),
            "output_tokens": int(u.output_tokens or 0), "cost": float(u.cost) if getattr(u, "cost", None) else None}


def norm(s: str) -> str:
    return " ".join(s.lower().replace(".", "").split())


def matches_gold(extraction: dict, gold: dict) -> bool:
    """Loose match: same owners (multiset) and same number of decisions; task wording is not compared exactly."""
    a = sorted(norm(i["owner"]) for i in extraction["items"])
    b = sorted(norm(i["owner"]) for i in gold["items"])
    return a == b and len(extraction["decisions"]) == len(gold["decisions"])
