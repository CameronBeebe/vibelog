# ASSAY: test a harness edit where it acts

Research code behind the VibeLog post [sciphi.pro/vibelog/assay](https://sciphi.pro/vibelog/assay/). A toy model of the core move in *ASSAY: Testing Harness Edits Where the Agent Fails* (arXiv:2612.17171): judge a harness edit by paired runs from the state where it acts, not by whether the score went up.

## TL;DR

About the source: Yang Meng, Jiachun Li, Qizheng Zhang, Zhenya Liu, Zhuokai Zhao and Yuxin Chen (University of Chicago, MIT, Stanford), [*ASSAY: Testing Harness Edits Where the Agent Fails*](https://arxiv.org/abs/2612.17171), arXiv preprint, Dec 10, 2026; not peer reviewed. Every claim was checked against the paper's PDF and arXiv HTML, not the abstract or X posts; where each one comes from: [`sources/claims.md`](sources/claims.md).

- **What they did:** treated each automatic harness edit (a trigger on what the agent has done so far, plus a note, block or rewrite of its next step) as a hypothesis about one execution state. ASSAY runs each task several times, merges the runs into a prefix tree to find the state where passing and failing runs part, and tests an edit by replaying the logged prefix to the state where the edit first fires and continuing once with it and once without. Edits that win on those in-sample states must then pass a sequential Bayesian gate on held-out states (one on/off pair per state, checked every 5 states against a plan of 20, early stop, up to 120). The proposer is the frozen executor itself (Qwen3.8-27B or DeepSeek V4.1-Flash). (Sections 3.1–3.4, Table 4.)
- **What they found (their numbers):** re-running the unchanged harness turned 23.5–28.8% of failing tasks into passes and 17.8–21.5% of passing tasks into failures (Appendix B.1). Under the same rollout budget, ASSAY returned the best harness of the evolution methods in all 8 benchmark–model settings (WebShop, ScienceWorld, AppWorld, GAIA2), 3.1–10.4 points above the strongest baseline, "5.6 on average"; on WebShop with Qwen3.8-27B, 15.5% → 60.0% vs 51.5% for the best baseline (Table 1). Of 31 WebShop edits with a significant positive test effect, the paired held-out test kept 27; comparing whole-run success before and after kept 12 (Figure 6).
- **Where it stops (their caveats and ours):** it "tests candidates but does not make them better", and it is "less suited to environments that cannot be restored from a logged prefix" (Section 5). The gate "does not control a frequentist error rate" and also kept 6 of 11 edits with no effect (Section 3.4, Figure 6). The ablations use one model on two benchmarks (Table 2); the code repo says "coming soon"; recomputing Table 1 we get 5.7 and 10.9 for their averages of 5.6 and 10.7.
- **What our toy adds (our numbers: a scripted agent, no model calls, 500 trials per cell):** in a two-item toy shop, keeping an edit because "the score went up" kept a do-nothing edit 42–52% of the time and a subtle regression 34–37%, whether it spent 40 or 320 rollouts. ASSAY's paired gate kept the regression 2% of the time and a real fix 73%, at 28–42 rollouts per decision; the same gate on whole runs kept that real fix only 39%. As in the paper, the paired gate is not strict: it kept the do-nothing edit 16% of the time.

## What is in this folder

| File | What it is |
| --- | --- |
| `toyshop.py` | The toy environment and scripted agent (H0), the four edits, rollouts with exact prefix replay, and the offline trigger replay that finds where an edit first fires |
| `assay.py` | ASSAY's stages at toy scale: prefix tree and priority (Eq. 3), cases, paired on/off continuations, the local test (Eq. 4, 7), the admission gate (Eq. 5) with predictive stop and boundary extension, and the outcome-only baselines |
| `run_trials.py` | 500 keep-or-drop decisions per edit and method, ground-truth effects from 20,000 tasks, local-test pass rates and the locate demo, into `results/page_data.json` |
| `results/page_data.json` | Everything the page shows (the page reads a copy) |
| `results/run_log.txt` | The printed summary of the last run |
| `test_toyshop.py`, `test_assay.py` | Unit tests |
| `DESIGN.md` | Why the toy looks like this and where it departs from the paper |
| `sources/claims.md` | Claim-by-claim sources in the paper |

## Method

**The toy shop.** Each task is a two-item shopping list. Item 1 is a quick pick from one results page; buying the wrong one ends the run as a failure (the agent is right 35–85% of the time, per task). Item 2 is WebShop-like: up to 4 results pages of 3 products, a 10-step budget, and a target that sits on page 1 half the time. The agent's query for item 2 (short or full, 50/50) sets its habit: after a short query it mostly pages on without opening anything; after a full one it is careful. The run passes only if both items are right. The unchanged harness H0 passes 21% of tasks. The environment has no randomness of its own, so a logged prefix replays exactly and then continues with fresh agent randomness.

**Four edits** (hand-written; the toy has no proposer):

| Edit | Trigger (reads only the prefix and the pending action) | Action | True effect where it acts | On whole runs |
|---|---|---|---|---|
| real fix | about to click next on a results page with no product opened since the search | open a listed product instead (the paper's first admitted WebShop edit, Section 4.3) | +20.0 points | +10.0 |
| small fix | same | same advice as a note, followed 35% of the time | +11.1 | +4.6 |
| no-op | same | a note the agent ignores | −0.1 (truly 0) | −0.3 (truly 0) |
| subtle regression | about to go back from a product page | note "buy now", followed 30% of the time | −4.5 | −1.4 |

"True" effects are estimated from 20,000 simulated tasks; each edit fires in 35–41% of H0's runs.

**Three ways to decide whether to keep an edit**, each on fresh held-out tasks:

1. **Score went up** (outcome A/B, the paper's "score before vs. after" ablation): run H0 and H0 + edit once on each of N tasks, keep if the edit's pass count is strictly higher. N = 20, 40, 80 or 160 (40–320 rollouts).
2. **Whole runs, same gate** (the paper's "whole trajectories, no replay" ablation): the admission gate below, but each pair is two whole runs from step 0 on a task where the edit fired in H0's log.
3. **ASSAY gate**: run H0 once on the held-out tasks (the round's shared logs), replay the trigger over those logs to find the state where it first fires (one per task, random order, more tasks as reserve), and at each state run one continuation with the edit and one without. Rescue = on passes, off fails; regression = the reverse. Admit when P_adm = Pr[Bin(n10 + n01 + 1, ½) ≤ n10] ≥ 0.9, ā > 0 and n ≥ 4, checked after every 5 states against a plan of 20; stop early when 2,000 simulated completions of the plan agree with the current decision ≥ 99% of the time; on the boundary (P_adm in [0.5, 0.9) or < 4 states at the plan) continue while ā ≥ 0.10, up to 120 states. Constants are the paper's (Table 4).

Rollouts count every executed continuation or whole run, as in the paper (a continuation from a replayed state is one rollout). The H0 logs that the gate replays over are shared by every candidate in a round and are not counted per decision, for methods 2 and 3 alike.

**Also in the code, not on the page:** the in-sample local test (Eq. 4) passes the real fix in 59% of 200 trials, the small fix 25%, the no-op 6% and the regression 0%; in ASSAY an edit has to pass both tests. The locate stage (prefix tree, Eq. 3) over 120 discovery tasks × 3 seeds puts item 1's pick (15 of the top 20 cases) and item 2's query (5 of 20) at the top, not the paging step the four edits target: in this toy the decisive fork is the query, which sets the agent's habit. 12 runs of one task: 6 pass, and the runs part at steps 1, 4, 5 and 6 (step limit 13).

## Results

500 trials per cell, `results/page_data.json` (our numbers, not the paper's):

| Edit | Score went up, 40 / 80 / 160 / 320 rollouts | Whole runs, same gate | ASSAY gate | ASSAY rollouts per decision |
|---|---|---|---|---|
| real fix | 72% / 84% / 93% / 98% | 39% | 73% | 41.6 |
| small fix | 56% / 66% / 75% / 85% | 26% | 38% | 39.5 |
| no-op | 42% / 44% / 48% / 52% | 14% | 16% | 32.9 |
| subtle regression | 36% / 37% / 35% / 34% | 10% | 2% | 28.4 |

How to read it: "score went up" keeps edits that do nothing or hurt a little about as often as a coin would, and more rollouts do not help, because the rule asks whether the score moved, not whether the move is real. A gate fixes that, but on whole runs the edit's effect is diluted by runs it never touches (it fires in about a third of them), so a real fix gets through only 39% of the time. Testing from the state where the edit acts keeps the signal and drops the noise: 73% for the fix and 2% for the regression at about the same number of rollouts. The no-op row is the cost the paper also reports: the Bayesian gate is not a frequentist test, and here it keeps a do-nothing edit 16% of the time (before the local test, which would filter most of those).

## Assumptions and departures from the paper

- The agent is a scripted random policy, not an LLM; the edits are hand-written, not proposed; there is no offline screen. The numbers say how the decision rules behave on this toy's noise, nothing about LLM agents.
- The page models only the admission decision on held-out states (Section 3.4) with one edit at a time; the paper also runs the in-sample local test, keeps several edits per round and evolves over rounds.
- Between batches, after the plan is reached the remaining-plan simulation has nothing left to simulate, so on the boundary we continue by the ā ≥ 0.10 rule alone (our reading of Appendix A.2 lines 12–15).
- Both arms of a pair use independent randomness from the shared state, as in the paper; no common random numbers.

More in [`DESIGN.md`](DESIGN.md).

## How to reproduce

```sh
cd assay
python3 run_trials.py          # about 100 s; writes results/page_data.json (deterministic seeds)
python3 -m unittest -v         # 14 tests
```

Needs Python 3.10+ and NumPy. No API keys, no model calls, no network.

## Tests

`test_toyshop.py` checks exact prefix replay, the step limit, the edits' directions, that the no-op never changes an action, and that triggers read only the prefix and fire mid-episode. `test_assay.py` checks P_adm against a Monte Carlo Dirichlet estimate, the admission rule, the priority formula, the prefix-tree fork, the gate's batching, early stop and cap, the local test's early stop, and the headline directions in `results/page_data.json`.

## Credit

Method and paper: Meng, Li, Zhang, Liu, Zhao and Chen, arXiv:2612.17171. The paper's code ([ymeng3/assay](https://github.com/ymeng3/assay)) was not yet released on Dec 11, 2026; everything here is our re-implementation from the paper's text. From [The SciPhi Initiative](https://sciphi.pro).
