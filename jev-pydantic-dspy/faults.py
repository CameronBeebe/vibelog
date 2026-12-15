"""What each layer catches: replay saved real responses with planted faults, offline.

For each fault, record whether the raw dict access notices it and whether Pydantic validation does.
"""
import copy, json
from pathlib import Path

from pydantic import ValidationError

from jev_models import SystemOneRequest, SystemOneResponse
import rubric

HERE = Path(__file__).parent
runs = json.loads((HERE / "results" / "stack_runs.json").read_text())["stacks"]


def good_response():
    # rebuild a real response shape from the saved raw run of case ow01
    r = runs["jev_pydantic"]["rows"]["ow01"]
    return {"model": r["model"], "answers": {"supports": {"type": "noul", "noul": r["supports"]},
                                           "undercuts": {"type": "noul", "noul": r["undercuts"]}},
            "usage": {"input_tokens": r["input_tokens"], "output_tokens": 0}}


def raw_read(resp):
    """What job-pipeline-style code does: index the dict and cast to float."""
    a = resp["answers"]
    return float(a["supports"]["noul"]), float(a["undercuts"]["noul"])


def validated(req, resp):
    return SystemOneResponse.model_validate(resp).check_against(req)


FAULTS = {
    "probability above 1 (1.7)": lambda q, r: r["answers"]["supports"].__setitem__("noul", 1.7),
    "probability sent as text ('0.9')": lambda q, r: r["answers"]["supports"].__setitem__("noul", "0.9"),
    "answer missing": lambda q, r: r["answers"].pop("undercuts"),
    "answer of the wrong type (choice for noul)": lambda q, r: r["answers"].__setitem__("supports", {"type": "choice", "choice": "yes", "confidence": 1, "probabilities": {"yes": 1}}),
    "resolved model missing": lambda q, r: r.pop("model"),
    "typo in a request key ('instrctions')": lambda q, r: q["questions"]["supports"].__setitem__("instrctions", q["questions"]["supports"].pop("instructions")),
}


def main():
    case = rubric.CASES[0]
    base_req = {"model": "jev-latest", "state": rubric.state_for(case), "questions": rubric.questions()}
    out = []
    for name, mutate in FAULTS.items():
        q, r = copy.deepcopy(base_req), good_response()
        mutate(q, r)
        try:
            raw_read(r); raw = "not noticed"
        except Exception as e:
            raw = f"fails: {type(e).__name__}"
        try:
            req = SystemOneRequest.model_validate(q)
            validated(req, r); pyd = "not noticed"
        except ValidationError as e:
            err = e.errors()[0]
            pyd = "caught: " + ".".join(str(x) for x in err["loc"]) + " " + err["msg"]
        except ValueError as e:
            pyd = "caught: " + str(e)
        out.append({"fault": name, "raw": raw, "pydantic": pyd})
        print(f"{name:45} raw: {raw:22} pydantic: {pyd}")
    # A well-formed response passes both.
    req = SystemOneRequest.model_validate(base_req); validated(req, good_response()); raw_read(good_response())
    (HERE / "results" / "faults.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
