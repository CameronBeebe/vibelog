"""Pydantic models for TypeSafe's System One API (Jev), plus a tiny stdlib client.

Mirrors https://api.typesafe.ai/openapi.json (spec version 0.2.0, checked 2026-12-15):
request  {model, state, questions{id: noul|choice|score|box}}
response {model, answers{id: noul|choice|score|box}, usage{input_tokens, output_tokens}}

The official typesafe_sdk (>= 0.7.0) already validates responses with Pydantic and
accepts response_model=. These models are the dependency-light equivalent for code
that talks raw HTTP (job-pipeline style), and they add checks the wire schema leaves
out: probabilities in [0, 1], every answer id matching a question, answer type
matching the question type, and the choice/level keys matching the question.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, StrictFloat, TypeAdapter, model_validator

ENDPOINT = "https://api.typesafe.ai/v1/systemone"
JEV_MODEL = "jev-latest"  # defined once, as in corpus-core.mjs / jobpipe/jev.py

Prob = Annotated[StrictFloat, Field(ge=0.0, le=1.0)]  # no "0.9" strings, no True/False
Content = Union[str, dict[str, Any], list[Any]]  # text, structured JSON, or a list


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoulCriteria(_Strict):
    true: Content | None = None
    false: Content | None = None


class NoulQuestion(_Strict):
    type: Literal["noul"] = "noul"
    instructions: Content | None = None
    criteria: NoulCriteria | None = None

    @model_validator(mode="after")
    def _needs_text(self):
        if self.instructions is None and self.criteria is None:
            raise ValueError("a noul needs instructions or criteria")
        return self


class ChoiceQuestion(_Strict):
    type: Literal["choice"] = "choice"
    instructions: Content | None = None
    criteria: dict[str, Content | None] = Field(min_length=2)


class ScoreQuestion(_Strict):
    type: Literal["score"] = "score"
    instructions: Content | None = None
    criteria: list[Content] = Field(min_length=2)  # ordered levels, scored from 0


class BoxQuestion(_Strict):
    type: Literal["box"] = "box"
    instructions: Content | None = None


Question = Annotated[
    Union[NoulQuestion, ChoiceQuestion, ScoreQuestion, BoxQuestion],
    Field(discriminator="type"),
]


class SystemOneRequest(_Strict):
    model: str = JEV_MODEL
    state: Union[str, dict[str, Any], list[Any]]
    questions: dict[str, Question] = Field(min_length=1)

    def to_wire(self) -> dict:
        return self.model_dump(mode="json", exclude_none=True)


class _Lenient(BaseModel):
    # Ignore fields a later API version adds (the SDK does the same). strict=True, as in the
    # official SDK: a probability sent as the text "0.9" is rejected instead of silently converted.
    # (Whole-model strict=True would also reject Score level keys, which arrive as JSON strings.)
    model_config = ConfigDict(extra="ignore", frozen=True)


class NoulAnswer(_Lenient):
    type: Literal["noul"]
    noul: Prob


class ChoiceAnswer(_Lenient):
    type: Literal["choice"]
    choice: str
    confidence: Prob
    probabilities: dict[str, Prob]

    @model_validator(mode="after")
    def _choice_is_an_option(self):
        if self.choice not in self.probabilities:
            raise ValueError(f"choice {self.choice!r} is not among the options")
        return self


class ScoreAnswer(_Lenient):
    type: Literal["score"]
    score: float = Field(ge=0.0)
    confidence: Prob
    legend: dict[int, Any]  # JSON keys are strings; Pydantic turns them into ints
    probabilities: dict[int, Prob]


class BoxCoordinates(_Lenient):
    top: Prob
    bottom: Prob
    left: Prob
    right: Prob


class BoxAnswer(_Lenient):
    type: Literal["box"]
    box: BoxCoordinates
    confidence: Prob | None = None


Answer = Annotated[
    Union[NoulAnswer, ChoiceAnswer, ScoreAnswer, BoxAnswer],
    Field(discriminator="type"),
]
AnswerAdapter = TypeAdapter(Answer)


class Usage(_Lenient):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)


class SystemOneResponse(_Lenient):
    model: str  # resolved id, e.g. jev-1.14.0; store this, not the alias (skill section 7)
    answers: dict[str, Answer]
    usage: Usage

    def check_against(self, request: SystemOneRequest) -> "SystemOneResponse":
        """Cross-check the answers against the questions that were sent."""
        missing = set(request.questions) - set(self.answers)
        extra = set(self.answers) - set(request.questions)
        if missing or extra:
            raise ValueError(f"answer ids differ from questions: missing={sorted(missing)} extra={sorted(extra)}")
        for qid, q in request.questions.items():
            a = self.answers[qid]
            if a.type != q.type:
                raise ValueError(f"{qid}: asked {q.type}, got {a.type}")
            if isinstance(q, ChoiceQuestion) and set(a.probabilities) != set(q.criteria):
                raise ValueError(f"{qid}: choice options differ between question and answer")
            if isinstance(q, ScoreQuestion) and set(a.probabilities) != set(range(len(q.criteria))):
                raise ValueError(f"{qid}: score levels differ between question and answer")
        return self


def call_jev(request: SystemOneRequest, timeout: float = 60, max_retries: int = 4) -> tuple[SystemOneResponse, dict]:
    """POST a validated request; return the validated response and the raw JSON."""
    key = os.environ.get("TYPESAFE_API_KEY")
    if not key:
        raise RuntimeError("TYPESAFE_API_KEY is not set")
    body = json.dumps(request.to_wire()).encode()
    delay = 1.0
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as f:
                raw = json.load(f)
            resp = SystemOneResponse.model_validate(raw).check_against(request)
            return resp, raw
        except urllib.error.HTTPError as e:
            if e.code in (429, 529) or e.code >= 500:
                if attempt < max_retries:
                    time.sleep(delay); delay *= 2; continue
            raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}") from None
    raise RuntimeError("exhausted retries")
