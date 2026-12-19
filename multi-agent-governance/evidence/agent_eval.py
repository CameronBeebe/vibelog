"""Paired synthetic agent eval for the evidence encodings. Offline dry run by default."""
import argparse
import hashlib
import json
import os
import random
import urllib.error
import urllib.request
from fractions import Fraction as F

from evidence import encoders, grouped

MODEL = "prime-intellect/intellect-4:free"
CUTS = (2, 4, 6)
LAYOUTS = tuple(encoders())
PROMPT = """For each case, estimate the probability its warehouse routing rule became outdated. Return only a JSON object mapping each case id to a number in [0,1].
Each case contains 8 audit outcomes. One means the old rule failed verification. Under no change, all rounds have the same baseline failure probability. Under change, the per-round failure probability jumps after round 2, 4 or 6, equally likely. The prior probability of change is 1/2. Audits are conditionally independent. An audit's tag supplies the two failure probabilities. No additional audits are available."""
RATES = {"nominal": (F(1,10), F(4,5)), "higher_noise": (F(1,5), F(3,5))}


def cases(seed, per_cell):
    rng = random.Random(seed)
    rows = []
    for tag, (p0,p1) in RATES.items():
        for changed in (False,True):
            for _ in range(per_cell):
                cut = rng.choice(CUTS) if changed else None
                tape = tuple(int(rng.random() < float(p1 if cut is not None and i >= cut else p0)) for i in range(8))
                rows.append(dict(tag=tag, changed=changed, tape=tape))
    rng.shuffle(rows)
    return [dict(id=f"case{i+1:03d}", **row) for i,row in enumerate(rows)]


def payload(rows, layout):
    encode = encoders()[layout]
    help_ = {
        "lifetime count": "total failures across 8 rounds.",
        "early/late counts": "two failure counts, for rounds 1–4 and 5–8.",
        "post-cut counts": "three failure counts for rounds 3–4, 5–6 and 7–8; rounds 1–2 are omitted.",
        "ordered tape": "the 8 individual failure bits, in time order.",
    }
    visible = [{"id":x["id"], "tag":x["tag"], "evidence":encode(x["tape"])} for x in rows]
    return {"model":MODEL, "provider":{"allow_fallbacks":False},
            "max_tokens": 700, "response_format":{"type":"json_object"},
            "messages":[{"role":"system","content":PROMPT+" Evidence format: "+help_[layout]+
                         " Nominal: 0.10 before, 0.80 after; higher_noise: 0.20 before, 0.60 after."},
                        {"role":"user","content":json.dumps(visible,separators=(",",":"))}]}


def verify(rows, layout, predictions):
    if not isinstance(predictions,dict) or predictions.keys() != {r["id"] for r in rows}:
        raise ValueError("missing, unexpected or duplicated labels")
    if any(type(x) not in (int,float) or not 0 <= x <= 1 for x in predictions.values()):
        raise ValueError("probabilities must be finite numbers in [0,1]")
    laws = {tag:grouped(CUTS,encoders()[layout],*rates) for tag,rates in RATES.items()}
    report = {}
    for tag in RATES:
        cell = [x for x in rows if x["tag"] == tag]
        score = oracle = 0.
        fp = tp = 0
        for row in cell:
            y = int(row["changed"])
            p = predictions[row["id"]]
            a,b = laws[tag][encoders()[layout](row["tape"])]
            score += (p-y)**2
            oracle += (float(b/(a+b))-y)**2
            fp += bool(p>=.5 and not y)
            tp += bool(p>=.5 and y)
        report[tag] = dict(n=len(cell), brier=score/len(cell), oracle_brier=oracle/len(cell),
                           false_retirements=fp, detected_changes=tp)
    return report


def reject_duplicate_keys(pairs):
    out = {}
    for k,v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k}")
        out[k] = v
    return out


def send(body):
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
        json.dumps(body).encode(), {"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"],
                                  "Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as r:
            response = json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Free endpoint returned HTTP {e.code}; stopped, no retries or fallback.") from None
    if response.get("model") != MODEL or response.get("usage",{}).get("cost") != 0:
        raise SystemExit("Expected the pinned free model and explicit zero cost; stopped.")
    content = response["choices"][0]["message"]["content"]
    pred = json.loads(content,object_pairs_hook=reject_duplicate_keys)
    return {"predictions":pred, "model":response["model"], "provider":response.get("provider"),
            "usage":response["usage"], "request_id":response.get("id")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=int,default=9143)
    parser.add_argument("--per-cell",type=int,default=4,choices=range(1,9))
    parser.add_argument("--run-free",action="store_true")
    args = parser.parse_args()
    rows = cases(args.seed,args.per_cell)
    print(json.dumps({"seed":args.seed, "n":len(rows),
         "fixture_sha256":hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()}),flush=True)
    for layout in LAYOUTS:
        b = payload(rows,layout)
        if args.run_free:
            result = send(b)
        else:
            laws={tag:grouped(CUTS,encoders()[layout],*rates) for tag,rates in RATES.items()}
            probabilities={}
            for r in rows:
                a,c=laws[r["tag"]][encoders()[layout](r["tape"])]
                probabilities[r["id"]]=float(c/(a+c))
            result={"predictions":probabilities,"model":"oracle-fixture (offline dry run)"}
        result.update(layout=layout,scores=verify(rows,layout,result["predictions"]))
        print(json.dumps(result),flush=True)


if __name__ == "__main__":
    main()
