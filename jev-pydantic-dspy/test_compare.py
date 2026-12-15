"""Offline tests: no network, no keys. They check the data, the metrics and the validation layer."""
import copy, json
from pathlib import Path

import pytest
from pydantic import ValidationError

import rubric
from analyze import metrics
from jev_models import SystemOneRequest, SystemOneResponse

HERE = Path(__file__).parent
RUNS = json.loads((HERE / "results" / "stack_runs.json").read_text())["stacks"]


def test_cases_are_balanced_and_split():
    c = rubric.CASES
    assert len(c) == 24 and len({x["id"] for x in c}) == 24
    assert sum(x["split"] == "tune" for x in c) == 12
    assert all(x["claim"] in rubric.CLAIMS for x in c)


def test_every_stack_answered_every_case():
    for name, st in RUNS.items():
        assert set(st["rows"]) == {c["id"] for c in rubric.CASES}, name
        for r in st["rows"].values():
            assert 0 <= r["supports"] <= 1 and 0 <= r["undercuts"] <= 1, name


def test_verdict_bands():
    assert rubric.verdict(0.7) == "supported"
    assert rubric.verdict(0.3) == "not_supported"
    assert rubric.verdict(0.5) == "review"


def test_metrics_count_review_as_not_correct():
    cases = [{"id": "a", "label": True}, {"id": "b", "label": False}, {"id": "c", "label": True}]
    rows = {"a": {"supports": 0.9}, "b": {"supports": 0.1}, "c": {"supports": 0.5}}
    m = metrics(rows, cases)
    assert (m["correct"], m["review"], m["wrong"]) == (2, 1, 0)
    assert m["brier"] == round(((0.1) ** 2 + (0.1) ** 2 + (0.5) ** 2) / 3, 4)


def _resp():
    return {"model": "jev-1.14.0", "answers": {"supports": {"type": "noul", "noul": 0.9},
                                             "undercuts": {"type": "noul", "noul": 0.1}},
            "usage": {"input_tokens": 10, "output_tokens": 0}}


def _req():
    return SystemOneRequest(state=rubric.state_for(rubric.CASES[0]), questions=rubric.questions())


def test_valid_response_passes():
    SystemOneResponse.model_validate(_resp()).check_against(_req())


@pytest.mark.parametrize("mutate", [
    lambda r: r["answers"]["supports"].__setitem__("noul", 1.7),
    lambda r: r["answers"]["supports"].__setitem__("noul", "0.9"),
    lambda r: r.pop("model"),
])
def test_bad_responses_rejected(mutate):
    r = _resp(); mutate(r)
    with pytest.raises(ValidationError):
        SystemOneResponse.model_validate(r)


def test_missing_answer_caught_against_request():
    r = _resp(); del r["answers"]["undercuts"]
    with pytest.raises(ValueError, match="missing"):
        SystemOneResponse.model_validate(r).check_against(_req())


def test_request_typo_rejected_before_sending():
    q = copy.deepcopy(rubric.questions()); q["supports"]["instrctions"] = q["supports"].pop("instructions")
    with pytest.raises(ValidationError):
        SystemOneRequest(state="x", questions=q)


def test_extraction_schema_accepts_gold_and_flawed():
    import extraction as X
    for c in X.DATA["cases"]:
        assert X.schema_ok(c["gold"])
    for f in X.DATA["flawed"]:
        assert X.schema_ok(f["extraction"])  # every planted flaw is schema-valid: shape is not meaning
    assert not X.schema_ok({"items": [{"owner": "Dana"}], "decisions": []})
