"""The one rubric every stack sends: claim-support@1.

Same state layout, same two Noul questions (supports, undercuts), same criteria in every stack,
so differences between stacks come from the wrapping, not from the question.
"""
import json
from pathlib import Path

JEV_MODEL = "jev-latest"  # the alias, defined once; the resolved id is recorded per run
RUBRIC = "claim-support@1"
YES, NO = 0.7, 0.3  # TypeSafe's starting thresholds; the middle band goes to review

DATA = json.loads((Path(__file__).parent / "cases.json").read_text())
CLAIMS = DATA["claims"]
CASES = DATA["cases"]

SUPPORTS = {
    "instructions": "Does the `passage` support the `claim`?",
    "criteria": {
        "true": "The passage gives a reason, example or consequence that makes the claim more likely to be true.",
        "false": "The passage argues against the claim, only mentions its topic, or is unrelated.",
    },
}
UNDERCUTS = {
    "instructions": "Does the `passage` argue against the `claim`?",
    "criteria": {
        "true": "The passage gives a reason or example that makes the claim less likely to be true.",
        "false": "The passage supports the claim, only mentions its topic, or is unrelated.",
    },
}
GOAL = "Judge a passage against a claim."


def state_for(case: dict) -> dict:
    return {"claim": CLAIMS[case["claim"]], "passage": case["passage"]}


def questions() -> dict:
    return {"supports": {"type": "noul", **SUPPORTS}, "undercuts": {"type": "noul", **UNDERCUTS}}


def verdict(p: float, yes: float = YES, no: float = NO) -> str:
    """Three-way decision: supported / not supported / review."""
    if p >= yes:
        return "supported"
    if p <= no:
        return "not_supported"
    return "review"
