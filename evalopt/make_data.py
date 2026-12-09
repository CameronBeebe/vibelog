"""Step 1: build the synthetic preference data.

36 short questions x 6 answers each. Every answer is written by a cheap LLM to a known style spec
(4 binary attributes: length, example, hedging, tone). Answers are paired (3 disjoint pairs per
question, differing in >= 2 attributes). Four simulated "tastes" are weighted sums over those
attributes plus seeded noise; each taste labels every pair. Pairs are split BY QUESTION into
feedback (12 pairs, what the optimizer sees), val (24, used to keep or reject a revision) and
test (72, held out; shown on the page, never used for decisions).
"""
import itertools, json, os, random
from common import llm, pmap, STATS, HERE

ATTRS = ["short", "example", "hedged", "casual"]
STYLE = {
    "short": ("Length: 1-2 sentences, at most 35 words.", "Length: 4-5 sentences, about 80-100 words."),
    "example": ("Include one specific, concrete example or analogy.", "Include no examples, analogies or anecdotes; stay abstract."),
    "hedged": ("Certainty: hedge. Acknowledge uncertainty, say 'it depends' or 'generally', and mention a caveat.",
               "Certainty: confident and direct. No hedging words, no caveats."),
    "casual": ("Tone: casual and conversational, with contractions and a friendly voice.",
               "Tone: formal and professional, no contractions, no slang."),
}
TASTES = {
    "brief":     {"label": "Plain and brief",       "likes": "short, casual answers",                   "w": {"short": 2.0, "example": 0.0, "hedged": -0.5, "casual": 1.0}},
    "concrete":  {"label": "Show me an example",    "likes": "answers with a concrete example",         "w": {"short": -0.5, "example": 2.0, "hedged": -0.5, "casual": 0.5}},
    "careful":   {"label": "Careful and thorough",  "likes": "longer, hedged, formal answers",          "w": {"short": -1.0, "example": 0.0, "hedged": 2.0, "casual": -1.0}},
    "decisive":  {"label": "Formal and decisive",   "likes": "short, confident, formal answers",        "w": {"short": 1.0, "example": -0.5, "hedged": -1.5, "casual": -2.0}},
}
NOISE_SD = 0.6
N_FEEDBACK_Q, N_VAL_Q = 4, 8   # questions per split; the other 24 are test


def spec_text(spec):
    return "\n".join(STYLE[a][0 if spec[a] else 1] for a in ATTRS)


def gen_answer(job):
    q, spec = job
    p = (f"Question: {q}\n\nWrite an answer that follows ALL of these style rules:\n{spec_text(spec)}\n\n"
         "Output only the answer text, with no preface and no markdown.")
    return llm(p, temperature=0.8, max_tokens=300, tag="answer")


def utility(taste, spec):
    return sum(TASTES[taste]["w"][a] * (1 if spec[a] else -1) for a in ATTRS)


def main():
    rng = random.Random(7)
    qs = json.load(open(os.path.join(HERE, "prompts.json")))
    combos = [dict(zip(ATTRS, bits)) for bits in itertools.product([True, False], repeat=4)]
    pairs, jobs = [], []
    for qi, q in enumerate(qs):
        for _ in range(100):  # rejection-sample 3 disjoint pairs, each differing in >= 2 attributes
            specs = rng.sample(combos, 6)
            ps = [(specs[0], specs[1]), (specs[2], specs[3]), (specs[4], specs[5])]
            if all(sum(a[k] != b[k] for k in ATTRS) >= 2 for a, b in ps):
                break
        else:
            raise RuntimeError(f"failed to sample 3 disjoint pairs differing in >= 2 attributes for q{qi}")
        for j, (a, b) in enumerate(ps):
            pairs.append({"id": f"q{qi}p{j}", "q": qi, "question": q, "a": {"spec": a}, "b": {"spec": b}})
            jobs += [(q, a), (q, b)]
    texts = pmap(gen_answer, jobs, workers=12)
    for i, p in enumerate(pairs):
        p["a"]["text"], p["b"]["text"] = texts[2 * i], texts[2 * i + 1]
    # split by question
    order = list(range(len(qs))); rng.shuffle(order)
    split_of = {}
    for r, qi in enumerate(order):
        split_of[qi] = "feedback" if r < N_FEEDBACK_Q else "val" if r < N_FEEDBACK_Q + N_VAL_Q else "test"
    for p in pairs:
        p["split"] = split_of[p["q"]]
        p["labels"] = {}
        for t in TASTES:  # +1 = A preferred
            nrng = random.Random(f"{t}-{p['id']}")
            d = utility(t, p["a"]["spec"]) - utility(t, p["b"]["spec"]) + nrng.gauss(0, NOISE_SD)
            p["labels"][t] = 1 if d > 0 else -1
    # pick the 6 feedback pairs that best tell the four tastes apart (max-min Hamming distance)
    fb = [p for p in pairs if p["split"] == "feedback"]
    best = None
    for combo in itertools.combinations(range(len(fb)), 6):
        vec = {t: [fb[i]["labels"][t] for i in combo] for t in TASTES}
        m = min(sum(x != y for x, y in zip(vec[s], vec[t])) for s, t in itertools.combinations(TASTES, 2))
        key = (m, len({fb[i]["q"] for i in combo}))   # most distinct first, then most distinct questions
        if best is None or key > best[2]:
            best = (m, combo, key)
    shown = {fb[i]["id"] for i in best[1]}
    for p in pairs:
        p["shown"] = p["id"] in shown
    out = {"tastes": TASTES, "attrs": ATTRS, "noise_sd": NOISE_SD, "min_hamming_shown": best[0], "pairs": pairs}
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    with open(os.path.join(HERE, "data", "pairs.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print("pairs", len(pairs), {s: sum(p["split"] == s for p in pairs) for s in ("feedback", "val", "test")},
          "min hamming among tastes on the 6 shown:", best[0], "llm calls", STATS["llm_calls"], "cost", round(STATS["llm_cost_usd"], 4))


if __name__ == "__main__":
    main()
