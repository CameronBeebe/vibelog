# EvalOpt: watch a judge's rubric learn a taste

Research code behind the VibeLog post [sciphi.pro/vibelog/evalopt](https://sciphi.pro/vibelog/evalopt/). A rough toy re-implementation of the idea in the paper below, not the authors' code.

## The paper in brief

[EvalOpt: Evolving Evaluators for Open-Ended Tasks with Human Feedback](https://arxiv.org/abs/2612.02431) (Tian, Cheng, Zeng et al., Microsoft and universities, arXiv 2612.02431, Dec 1, 2026). Official [code](https://github.com/microsoft/EvalOpt) and [project page](https://microsoft.github.io/EvalOpt/).

- **What they did.** EvalOpt rewrites an LLM evaluator's written procedure (prompts, tool use, scoring rules) from pairwise human preferences, with the base model's weights frozen. It picks which pairs to get labelled by where automated metrics and judges disagree (plus a random anchor), and keeps working on one proposed fix across several revisions instead of switching after the first failed attempt.
- **What they found.** Across 19 domains, the evolved evaluators agreed with held-out reference judgments on **69.6%** of decisive pairs, against 61.5% for the starting evaluator and 64.1% for the best baseline (GEPA), and were the highest in every one of the 19 per-domain results. On four domains, blinded human raters preferred outputs guided by the evolved evaluator over the starting one's 60.8% of the time (critique-guided revision) and 59.1% (reward-guided training).
- **Where it stops.** "Agreement" means matching each domain's own labels, some derived from ratings or rankings, with predicted ties counted as errors; every evaluator ran on one model (GPT-5.6 Sol). The authors did not test whether an evolved evaluator carries over to other domains, note that higher agreement need not give better downstream outputs, and tested downstream use in only four domains. They make no significance claim for the feedback-selection and continuation comparisons, whose gains are small (+1.8 and +3.9 points on four domains).

### Where each claim comes from (checked against the paper's text and tables, v1)

| Claim | Source in the paper |
|---|---|
| Rewrites the evaluator's prompts, tool use, scoring rules from pairwise preferences, weights frozen | Abstract; §1 ("revise an explicit evaluation procedure—its prompts, tool use, component connections, and scoring rules—without updating the base model") |
| Chooses pairs to label by disagreement among metrics and judges, with a random anchor | §3.2, Eq. 2; §4.3 and Table A3/A10 (80 ranked + 20 random-anchor pairs per 100) |
| Keeps one direction across revisions instead of switching after the first failed attempt | §1, §3.3; §4.2 ("Immediate branching switches direction after the first execution-valid nonconfirming candidate") |
| 69.6% vs 61.5% (Seed) vs 64.1% (GEPA), 19 domains, decisive-pair accuracy | Table 1 (Overall column); Table A7 (means ± SD over five scoring blocks: 69.6 ± 0.9, 61.5 ± 1.8, 64.1 ± 1.5) |
| Highest in every one of the 19 per-domain results | Table A6 (EvalOpt exceeds all five other columns in all 19 rows; our check of the table) |
| Reference judgments are each domain's own labels, some from ratings/rankings; predicted tie = error | §4 "Tasks and assessment" ("pairwise orderings derived from source ratings or rankings … agreement with each domain's stated label protocol rather than a single uniform annotation construct"; "a predicted tie counts as an error") |
| Every evaluator ran on one model | §4 "Comparisons and resources" ("GPT-5.6 Sol executes Seed and evolved evaluators and powers all optimizers") |
| 60.8% (critique-guided refinement) and 59.1% (reward-guided training), blinded human preference, four domains | Abstract; §4.4; Figure 4b (tie-aware rates; domains SV3, IG1, TG1, AR1) |
| Not tested: cross-domain transfer; higher agreement need not improve downstream outputs; downstream covers four domains only | §5 "Scope and limitations" |
| +3.9 points over fixed patience (72.1 vs 68.2) and +1.8 from mined over random feedback (72.1 vs 70.3), four domains | §1; Table A8; Table A10; Figure 4a |
| No significance claim for those comparisons | §4.3 ("without a significance claim"); Table A10 text ("descriptive contrasts, not evidence of a significant interaction") |

## What this toy does

Visitors pick preferences (or a preset taste) and watch a judge's rubric be rewritten step by step while its agreement on pairs it never saw is tracked.

- **Data** (`make_data.py`): 36 short questions x 6 answers, written by a cheap LLM to a style spec (short/long, example/no example, hedged/confident, casual/formal). 108 pairs, each differing in at least 2 attributes. Four simulated "tastes" are weighted sums over those attributes plus Gaussian noise (SD 0.6); each labels every pair. Split by question: 12 feedback pairs (what the optimizer sees), 24 validation pairs (keep or reject a revision), 72 test pairs (never used for decisions; shown on the page).
- **Judge** (`run_evalopt.py`): a rubric is up to 6 yes/no checks with integer weights in [-3, 3]. Each check is one TypeSafe Jev (System One) `noul` question about one answer; the score is `sum(weight x P(yes))`, computed in code. A pair is predicted by the higher score; a tie counts as wrong (as in the paper).
- **Optimizer** (`run_evalopt.py`): `openai/gpt-5.4-nano` via OpenRouter, with `provider.data_collection = "deny"` (providers that train on prompts excluded). Calls omit `temperature`, which this model does not accept. It reads the feedback pairs the rubric gets wrong plus per-check probabilities, picks a direction (failure and fix) and revises up to 3 times; a direction ends after 2 rejections in a row. Revisions continue from the last candidate even after a rejection. A candidate is retained only if it beats the retained rubric on validation pairs (ties broken by feedback pairs). At most 10 revisions and 4 directions per run.
- **Page data** (`build_page_data.py`): writes the static JSON and the static HTML blocks for the page. All trajectories are precomputed; the page makes no model calls.

Differences from the paper: no tool use or program editing (checks only), a single cheap judge model instead of GPT-5.6 Sol, simulated tastes instead of human labels, 12 feedback pairs, no disagreement-based mining, and a simple accept rule instead of the paper's Train/Val staging.

## Results (test pairs, 72 per taste; 50% is guessing)

| Taste | Starting rubric | Final rubric, runs 0, 1, 2 | Mean |
|---|---|---|---|
| Plain and brief | 21% | 86%, 85%, 78% | 83% |
| Show me an example | 36% | 89%, 90%, 85% | 88% |
| Careful and thorough | 49% | 81%, 93%, 78% | 84% |
| Formal and decisive | 46% | 74%, 58%, 71% | 68% |

Run 0 is the trajectory shown on the page; it was fixed before the runs. "Final" is the last retained rubric. Each pair is about 1.4 points of accuracy.

## Limits

- A toy: the tastes are simple rules on style, so they are much easier to learn than real human preferences. The gains are larger than the paper's, which says nothing about the method.
- The starting rubric ("helpful and accurate") scores below 50% for some tastes because Jev rates longer answers higher; that is a property of this setup, not a general finding.
- Labels follow the style requested from the writing model, not a measurement of the finished text, so many answers do not match their label (e.g., 53 of 98 `short`-spec answers exceed the 35-word target, with a median of 38 and a maximum of 145 words).
- Single run shown; the validation set (24 pairs) is small, so accept/reject decisions are noisy and can saturate early (in `careful-run0`, step 1 hits 24/24 on validation, preventing steps 2–8 from improving on val unless they also improve on feedback).
- The 12 feedback pairs come from only 4 questions, so evolved rubrics sometimes cite topic-specific terms from those 4 questions (e.g., `concrete-run0` mentions "Rayleigh scattering, creditor claim, equity, principal").
- Direction text stored in `results/` was cut at 200 characters when saved; `build_page_data.py` trims it to a whole sentence for display.

## Reproduce

```sh
export TYPESAFE_API_KEY=...      # TypeSafe Jev
export OPENROUTER_API_KEY=...    # OpenRouter (Safety Retention providers only)
python3 make_data.py             # writes data/pairs.json (about 117 LLM calls)
python3 run_evalopt.py --seeds 3 # writes results/<taste>-run<k>.json
python3 build_page_data.py --site /path/to/sciphi-pro   # writes vibelog/evalopt/ data and static HTML in that checkout
```

Python 3.10+ standard library only. Every API call is cached in `.cache/` (git-ignored), so re-runs are free and deterministic given the cache. Keys are read from the environment only and never logged.

Cost of the published run: about 21,500 Jev requests (about 17M input tokens, roughly $0.7 at $0.042 per million, output is free) and about 335 OpenRouter calls (roughly $0.12). Jev resolved `jev-latest` to `jev-1.14.0`.

## Files

- `make_data.py`, `prompts.json`: questions, answer generation, pairs, tastes, splits.
- `run_evalopt.py`: the rubric-evolution loop.
- `build_page_data.py`: results to page JSON and static HTML.
- `common.py`: cached Jev and OpenRouter clients.
- `data/pairs.json`: all pairs, answer texts and per-taste labels.
- `results/*.json`: every step of every run (rubric, feedback/val/test accuracy, per-pair test outcomes, direction, kept or rejected).
