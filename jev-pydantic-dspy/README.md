# Jev, Pydantic and DSPy: one small judgment through each stack

Research code behind the first post of a VibeLog thread comparing Jev, Pydantic and DSPy and their combinations: sciphi.pro/vibelog/jev-pydantic-dspy/ (preview while in review). It is a living comparison: later posts will add tasks, stacks and runs.

## TL;DR

- **The setup (our demo):** one fixed judgment, "does this passage support this claim?", on 24 hand-labeled passage/claim pairs (10 yes; labels are the demo author's reading, not a human panel), sent as the same two yes/no questions to every stack: raw Jev, Jev with Pydantic validation, Pydantic AI with Jev (plus a variant that folds the yes/no criteria into the field description), DSPy with Jev, and Pydantic Evals with Jev as the judge. A second small task extracts action items and decisions from 6 meeting notes with a cheap generative model, checks the shape with Pydantic, and has Jev check the meaning. Model: `jev-latest`, resolved to `jev-1.14.0`.
- **Quality is about the same through every stack (our numbers):** Brier scores ran from 0.023 (raw Jev) to 0.029 (Pydantic AI); at the 0.7 / 0.3 rule, every stack was right on 22–23 of 24 pairs and wrong on none, the rest falling in the review band. Rerunning raw Jev three times moved answers by 0.013 on average (up to 0.08), so the gaps between stacks are within run-to-run noise, apart from the Pydantic AI and Evals shift below. On the 12 held-out pairs every stack scored 12/12.
- **Pydantic AI and Pydantic Evals cannot attach yes/no criteria to a probability field:** in Pydantic AI 2.81.0, each output field becomes one Jev question; a `float` field with `ge=0, le=1` returns the probability, and criteria can only be attached to `bool` fields, which return true/false instead. Without criteria, Pydantic AI's answers differed from raw Jev by 0.052 on average; writing the criteria into the field description cut that to 0.031. Pydantic Evals' judge also sends no criteria and differed by 0.055. A probe that only changed how the state was serialized barely moved answers, so the missing criteria are the likely cause.
- **What each layer catches (our numbers):** of six planted faults (a probability of 1.7, a probability sent as text, a missing answer, a wrong answer type, a missing model name, a typo in a request key), reading the JSON as a plain dict noticed none and failed loudly on two; Pydantic validation caught all six. Pydantic checks shape, not meaning: all six hand-written flawed extractions were schema-valid. Jev then flagged the wrong owner (0.01 on "owners correct") and the missed item (0.03 on "nothing missed"), but only weakly flagged the invented decision (0.37), the invented item (0.46) and the supplier promise listed as a decision (0.50).
- **Cost, speed and code (our numbers):** each Jev call cost about $0.000017–0.00002 (from input tokens at $0.042 per million; output is free). Median call time was 0.12 s for raw Jev and Jev + Pydantic, 0.12–0.13 s for Pydantic AI, and 0.23 s for DSPy and Pydantic Evals, measured under concurrency 12, so treat it as indicative. Lines of code for the same call: 8 raw, 9 with Pydantic, 10 Pydantic AI, 13 Pydantic Evals, 14 DSPy.
- **What the docs say (their claims, not tested here):** Pydantic validates data against type hints and reports errors with the field path. Pydantic AI can call TypeSafe models as decision models and turn an output type into questions. DSPy's experimental decision types expose Jev's yes/no, choice and score answers, and ReAnchor fits decision thresholds on labeled examples. TypeSafe's question-tuning cookbook rewrites the wording of questions with an LLM and reports needing thousands of Jev requests. Sources: [sources.md](sources.md).

## Results (24 pairs, all splits)

| Stack | Brier | Correct at 0.7/0.3 | Review | Wrong | Median call | Lines of code | Mean abs diff vs raw |
|---|---|---|---|---|---|---|---|
| Raw Jev (stdlib HTTP) | 0.023 | 23/24 | 1 | 0 | 0.12 s | 8 | 0 |
| Jev + Pydantic validation | 0.025 | 23/24 | 1 | 0 | 0.12 s | 9 | 0.007 |
| Pydantic AI with Jev | 0.029 | 22/24 | 2 | 0 | 0.13 s | 10 | 0.052 |
| Pydantic AI, criteria in the description | 0.027 | 22/24 | 2 | 0 | 0.12 s | 10 | 0.031 |
| DSPy with Jev | 0.025 | 23/24 | 1 | 0 | 0.23 s | 14 | 0.019 |
| Pydantic Evals, Jev as judge | 0.027 | 23/24 | 1 | 0 | 0.23 s | 13 | 0.055 |

DSPy ReAnchor, fitted on the 12 tuning pairs, kept the default 0.5 threshold ("fitted behavior did not beat the original"). Question tuning was not run (it needs an LLM rewriter and about 5,000 Jev requests per the cookbook).

## Files

| File | What it is |
| --- | --- |
| `cases.json` | 24 passage/claim pairs, labels, kinds, tune/test split |
| `extraction_cases.json` | 6 meeting notes with gold extractions and 6 hand-written flawed extractions |
| `rubric.py` | The two yes/no questions, criteria, state builder, 0.7 / 0.3 verdict rule |
| `jev_models.py` | Pydantic models for the System One request and response (strict floats for probabilities) |
| `stacks.py`, `stacks_tuning.py` | Runners for raw Jev, Jev + Pydantic, Pydantic AI, DSPy; ReAnchor threshold fitting |
| `run_compare.py` | Runs every stack over all pairs, up to 12 calls in parallel |
| `run_extraction.py`, `extraction.py` | Generate with a cheap OpenRouter model, validate with Pydantic, judge with Jev |
| `faults.py` | Replays planted faults through raw dict access and Pydantic |
| `loc.py`, `snippets/` | Line counts of one trimmed snippet per stack |
| `analyze.py` | Builds `results/summary.json` |
| `run_reanchor.py` | DSPy ReAnchor on the tuning split, scored on the test split |
| `results/` | Saved outputs of the runs behind the page (including three raw-Jev repeats in `repeat_raw.json`) |
| `test_compare.py` | Offline tests (no network, no keys) |
| `sources.md` | Primary docs and cookbooks behind the library claims |

## Method

**Data.** 24 passage/claim pairs on two claims (open weights; feedback), each labeled supports / does not support, 12 for tuning and 12 for testing, with borderline cases marked. Labels are the demo author's reading (an agent). The extraction set is 6 invented meeting notes.

**Questions.** Two yes/no questions, "supports" and "undercuts", with criteria, rubric `claim-support@1`. Raw Jev, Jev + Pydantic and DSPy send them unchanged. Pydantic AI builds one question per output field from the field description and the docstring, and sends the state as a JSON string. Pydantic Evals wraps the input in `<Output>` tags.

**Metrics.** Brier score of P(supports) against the label. Verdict: >= 0.7 supports, <= 0.3 does not, between = review; review counts as not correct. Latency is per call under concurrency 12. Cost is input tokens x $0.042 per million; DSPy and Pydantic Evals do not report tokens.

## Reproduce

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.lock.txt
python -m pytest -q                 # offline tests
# Live runs need TYPESAFE_API_KEY (and OPENROUTER_API_KEY for the extraction task) in the environment:
python run_compare.py               # all stacks -> results/stack_runs.json
python run_extraction.py            # generate-then-judge -> results/extraction_runs.json
python run_reanchor.py              # -> results/reanchor.json
python faults.py && python loc.py   # offline
python analyze.py                   # -> results/summary.json
```

Rerunning the live steps costs well under one cent. Keys are read from the environment and never written to disk.

## Tests

`python -m pytest -q` checks the data, the metrics, the Pydantic request/response validation, and that every planted extraction flaw is schema-valid.

## Caveats

One task, 24 pairs, one Jev version, one run per stack (plus three repeats for raw Jev). Labels are one reader's judgment. Latency depends on load and location.
