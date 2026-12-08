"""Step 2: a small EvalOpt-style loop (our rough re-implementation of the idea, not the paper's code).

Evaluator = a written rubric: up to 6 yes/no checks with integer weights. A Jev (TypeSafe System One)
Noul question answers each check on ONE answer (P(yes)); the answer's score is sum(weight * P(yes)),
computed in code. A pair is predicted by comparing the two scores; a predicted tie counts as an error
(as in the paper's decisive-pair accuracy). Base-model weights are never changed; only the rubric text is.

Optimizer = a cheap LLM that reads the pairs the rubric gets wrong (with the per-check probabilities as
diagnostics) and rewrites the rubric. Depth-first: a direction (target failure + proposed correction)
is kept for up to MAX_REV revisions, across rejected candidates, until it is accepted-and-refined,
fails twice in a row, or the optimizer abandons it. A candidate is RETAINED only if it beats the retained
rubric on val pairs (ties broken by feedback pairs). Test pairs are scored for display only.

Usage: python run_evalopt.py [--seeds 3]
"""
import argparse, json, os, re, sys
from common import llm, jev_checks, pmap, STATS, jev_cost_usd, HERE

MAX_REV, MAX_DIRS, MAX_PER_DIR, TIE_EPS = 10, 4, 3, 0.005
SEED_RUBRIC = [{"text": "The answer is helpful and accurate.", "w": 1}]
SYSTEM = """You improve a judge's rubric. The judge scores ONE answer at a time (it never sees the other answer of a pair).
A rubric is a list of at most 6 yes/no checks, each with an integer weight from -3 to 3. For each check a small model returns P(yes) for the answer; the answer's score is the sum of weight x P(yes). Higher score wins.
Checks must be concrete statements about a single answer's text (length, wording, tone, certainty, examples, structure...), answerable by reading it. Use a negative weight for things the human tends to dislike.
You only see a few human preferences. Infer what the human values from the pairs the judge gets wrong, and say so briefly. Do not just add generic quality checks."""


def rubric_text(r):
    return "\n".join(f"[{c['w']:+d}] {c['text']}" for c in r)


def parse_checks(txt):
    m = re.search(r"\{.*\}", txt, re.S)
    obj = json.loads(m.group(0))
    cs = []
    for c in obj["checks"][:6]:
        w = max(-3, min(3, int(round(float(c["w"])))))
        t = str(c["text"]).strip()
        if t and w != 0:
            cs.append({"text": t, "w": w})
    if not cs:
        raise ValueError("no checks")
    return cs, obj


def score_answers(rubric, texts):
    checks = [c["text"] for c in rubric]
    probs = pmap(lambda t: jev_checks(t, checks), texts, workers=6)
    return [sum(c["w"] * p for c, p in zip(rubric, ps)) for ps in probs], probs


def evaluate(rubric, pairs, taste):
    texts = []
    for p in pairs:
        texts += [p["a"]["text"], p["b"]["text"]]
    scores, probs = score_answers(rubric, texts)
    out = []
    for i, p in enumerate(pairs):
        sa, sb = scores[2 * i], scores[2 * i + 1]
        d = sa - sb
        pred = 1 if d > TIE_EPS else -1 if d < -TIE_EPS else 0
        out.append({"id": p["id"], "sa": sa, "sb": sb, "pa": probs[2 * i], "pb": probs[2 * i + 1],
                    "ok": pred == p["labels"][taste]})
    return out


def acc(res):
    return sum(r["ok"] for r in res) / len(res)


def fail_report(pairs, res, rubric, limit=6):
    lines = []
    bad = [(p, r) for p, r in zip(pairs, res) if not r["ok"]][:limit]
    for p, r in bad:
        pref = "A" if p["labels"][TASTE[0]] == 1 else "B"
        fmt = lambda ps: ", ".join(f"{c['w']:+d}:{x:.2f}" for c, x in zip(rubric, ps))
        lines.append(f"Question: {p['question']}\nA: {p['a']['text']}\nB: {p['b']['text']}\n"
                     f"Human preferred: {pref}. Judge scores A={r['sa']:.2f} B={r['sb']:.2f}. "
                     f"Per-check (weight:P(yes)) A=[{fmt(r['pa'])}] B=[{fmt(r['pb'])}]")
    return "\n\n".join(lines) if lines else "(none: the judge gets every feedback pair right)"


TASTE = [None]


def step_record(i, kind, rubric, parent, fb, val, test, direction, note, retained, pairs_by_split):
    return {"i": i, "kind": kind, "rubric": rubric, "parent": parent,
            "fb": round(acc(fb), 4), "val": round(acc(val), 4), "test": round(acc(test), 4),
            "test_ok": "".join("1" if r["ok"] else "0" for r in test),
            "test_scores": [[round(r["sa"], 2), round(r["sb"], 2)] for r in test],
            "direction": direction, "note": note, "retained": retained}


def run(taste, seed):
    TASTE[0] = taste
    data = json.load(open(os.path.join(HERE, "data", "pairs.json")))
    S = {s: [p for p in data["pairs"] if p["split"] == s] for s in ("feedback", "val", "test")}
    tag = f"run{seed}"

    def ev(rub):
        return evaluate(rub, S["feedback"], taste), evaluate(rub, S["val"], taste), evaluate(rub, S["test"], taste)

    R = SEED_RUBRIC
    fb, val, test = ev(R)
    steps = [step_record(0, "seed", R, None, fb, val, test, None, "Starting rubric.", True, S)]
    R_scores = (acc(val), acc(fb))
    R_idx, R_fb = 0, fb
    dirs_done, revs = [], 0
    while revs < MAX_REV and len(dirs_done) < MAX_DIRS:
        # ---- new direction, started from the retained rubric ----
        prior = "\n".join(f"- {d['failure']} -> {d['correction']} ({d['outcome']})" for d in dirs_done) or "(none yet)"
        prompt = (f"Human taste data: pairs of short answers to everyday questions; the human picks the better one.\n\n"
                  f"CURRENT RETAINED RUBRIC:\n{rubric_text(R)}\nFeedback accuracy {acc(R_fb):.0%} on {len(R_fb)} pairs.\n\n"
                  f"PAIRS THE JUDGE GETS WRONG:\n{fail_report(S['feedback'], R_fb, R)}\n\n"
                  f"DIRECTIONS ALREADY TRIED (do not repeat):\n{prior}\n\n"
                  'Pick ONE direction: the failure to fix and the correction (each at most 2 short sentences). Then write the full revised rubric. '
                  'Reply with JSON only: {"failure": "...", "correction": "...", "checks": [{"text": "...", "w": 2}]}')
        try:
            W, obj = parse_checks(llm(prompt, SYSTEM, 0.7, 1800, f"{tag}-{taste}-dir{len(dirs_done)}-0"))
        except Exception as e:
            print('  optimizer output unusable:', type(e).__name__, file=sys.stderr); break
        direction = {"failure": str(obj.get("failure", ""))[:200], "correction": str(obj.get("correction", ""))[:200]}
        parent_idx, hist, fails_in_row, n_in_dir, improved = R_idx, [], 0, 0, False
        while True:
            revs += 1; n_in_dir += 1
            fb2, val2, test2 = ev(W)
            accepted = (acc(val2), acc(fb2)) > R_scores
            idx = len(steps)
            steps.append(step_record(idx, "revision", W, parent_idx, fb2, val2, test2,
                                     {**direction, "n": len(dirs_done) + 1, "rev": n_in_dir},
                                     str(obj.get("note", ""))[:240], accepted, S))
            hist.append(f"revision {n_in_dir}: feedback {acc(fb2):.0%}, val {acc(val2):.0%} vs retained val {R_scores[0]:.0%} -> "
                        f"{'RETAINED' if accepted else 'rejected'}")
            if accepted:
                R, R_scores, R_idx, R_fb, improved, fails_in_row = W, (acc(val2), acc(fb2)), idx, fb2, True, 0
            else:
                fails_in_row += 1
            parent_idx = idx
            if revs >= MAX_REV or n_in_dir >= MAX_PER_DIR or fails_in_row >= 2:
                break
            # ---- continue the same direction, from the working rubric W, using diagnostics ----
            prompt = (f"DIRECTION (keep working on it unless the evidence says it is wrong):\nFailure: {direction['failure']}\n"
                      f"Correction: {direction['correction']}\n\nHISTORY IN THIS DIRECTION:\n" + "\n".join(hist) + "\n\n"
                      f"RETAINED RUBRIC (best so far):\n{rubric_text(R)}\n\nWORKING RUBRIC (last attempt):\n{rubric_text(W)}\n"
                      f"Working feedback accuracy {acc(fb2):.0%}.\n\nPAIRS THE WORKING RUBRIC STILL GETS WRONG:\n{fail_report(S['feedback'], fb2, W)}\n\n"
                      'A rejected attempt may mean the direction is wrong or only half-implemented (e.g. a check the small model reads differently than you meant). '
                      'Decide which, then write the full revised rubric. If the direction is exhausted, set "abandon": true. '
                      'Reply with JSON only: {"note": "one sentence", "abandon": false, "checks": [{"text": "...", "w": 2}]}')
            try:
                W, obj = parse_checks(llm(prompt, SYSTEM, 0.7, 1800, f"{tag}-{taste}-dir{len(dirs_done)}-{n_in_dir}"))
            except Exception:
                break
            if obj.get("abandon"):
                break
        dirs_done.append({**direction, "outcome": "retained an improvement" if improved else "no improvement"})
    return {"taste": taste, "seed": seed, "steps": steps, "directions": dirs_done}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=3); ap.add_argument("--tastes", default="")
    a = ap.parse_args()
    data = json.load(open(os.path.join(HERE, "data", "pairs.json")))
    tastes = a.tastes.split(",") if a.tastes else list(data["tastes"])
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    jobs = [(t, s) for t in tastes for s in range(a.seeds)]
    import threading
    # evaluate() uses a module-level TASTE; run jobs sequentially per process to keep it simple and cache-friendly
    res = []
    for t, s in jobs:
        r = run(t, s)
        json.dump(r, open(os.path.join(HERE, "results", f"{t}-run{s}.json"), "w"), indent=1)
        best = max((x for x in r["steps"] if x["retained"]), key=lambda x: x["i"])
        print(f"{t} run{s}: seed test {r['steps'][0]['test']:.0%} -> final retained test {best['test']:.0%} "
              f"({len(r['steps'])-1} revisions)", flush=True)
    print("jev calls", STATS["jev_calls"], "jev input tokens", STATS["jev_input_tokens"], "est jev $", round(jev_cost_usd(), 3),
          "llm calls", STATS["llm_calls"], "llm $", round(STATS["llm_cost_usd"], 3))
