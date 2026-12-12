# Claims and where they come from

Source: Yang Meng\*, Jiachun Li\*, Qizheng Zhang, Zhenya Liu, Zhuokai Zhao†, Yuxin Chen† (\*equal contribution, †equal advising; University of Chicago, MIT, Stanford), *ASSAY: Testing Harness Edits Where the Agent Fails*, arXiv:2612.17171v1 [cs.LG], submitted Dec 10, 2026 ("Preprint. December 11, 2026." in the PDF footer). Read from the arXiv PDF and the arXiv HTML (v1) on Dec 11, 2026, not from the abstract or X posts. Not peer reviewed. Code link in the paper: https://github.com/ymeng3/assay; on Dec 11, 2026 that repo held only a README ("Code for ASSAY: Testing Harness Edits Where the Agent Fails (coming soon)") and no license.

Everything below is **the paper's**. Our toy's numbers are in `../README.md` and `../results/page_data.json` and are never mixed into this table.

## Problem and method

| Claim (as used on the page / README) | Where in the paper |
|---|---|
| Harness evolution edits "the prompts, tools, memory, and control logic around a frozen model"; each round decides where to change and whether to keep a change, and existing methods make both decisions from trajectory outcomes | Abstract; Section 1, para 1–2 |
| One WebShop task: the unchanged harness passes 9 of 12 runs; failing runs part from passing ones at step 3 but are labelled failed only at step 15 (the step limit, "12 steps later") | Figure 1(1) caption; Section 1, para 3 |
| Re-running the unchanged H0: a failing task passes the second time in 23.5% of pairs (ScienceWorld, 224 tasks × 5 runs) and 28.8% (AppWorld, 168 × 3); a passing task fails in 17.8% and 21.5% (Section 1 rounds these to "24–29%" and "18–21%") | Appendix B.1 "Repeated runs of the start harness"; Section 1, para 3; Figure 1(2) |
| 47.1% (ScienceWorld) and 44.2% (AppWorld) of failed trajectories are on tasks that H0 passes in another run | Appendix B.1; Section 1 ("44–47%") |
| Passing and failing runs part at a single state in 21 of 50 usable unstable WebShop tasks (42%), vs 2.9% with outcomes shuffled (1,000 permutations) | Appendix B.1 |
| An edit is δ = (c, a): a trigger c that reads the executed prefix and an action a (add a note, block an action, rewrite an observation/pending action) | Section 3.1 |
| The effect of δ at state s is Δδ(s) = Pr[Y=1 \| s, H^δ] − Pr[Y=1 \| s, H]; a candidate is the hypothesis that its average over the states where δ first activates is > 0; the mechanism m the proposer gives is not itself tested | Section 3.1, Eq. 1–2 |
| The proposer is the executor model itself, "so no gain comes from a stronger model's knowledge" | Section 3.1 |
| Locate: runs of each discovery task under 2–4 seeds merged into a prefix tree; node = action + first 200 characters of observation; posterior Beta(1+w, 1+l); priority = g²/(h+λ) + κσ with g = μ−1, h = μ(1−μ), λ = 0.25, κ = 0.5 ("the Newton gain of gradient boosting") | Section 3.2, Eq. 3; Table 4 |
| A case = a failing run + the passing run of the same task with the longest shared prefix; the proposer gets the top 20 cases (≤ 2 per task) plus mixed cases; writes a diagnosis and ≤ 2 edits; each must fire on the failing run and not on its closest passing run (≤ 2 revisions) | Section 3.2; Table 4; Appendix A.2 line 3–4; A.3 |
| Offline screen: replay triggers over logged trajectories (no model calls); removes 85–88% of valid proposals; about eight candidates advance per round | Section 3.3 "Offline Screen"; Section 4.4 (1); Appendix A.4 |
| Paired on/off test: replay the logged prefix to the step k where the trigger first activates, run one continuation with δ and one without; D = Y_on − Y_off ∈ {−1, 0, +1} (regression, no change, rescue) | Section 3.3 "Paired ON/OFF Test" |
| Local test: ≤ 20 activation states × 2 pairs; stop after 10 states if the mean effect ≤ 0; P_loc = Pr[mean_s(p_on − p_off) > 0] with independent Beta posteriors; to admission if P_loc ≥ 0.9, ā > 0, ≥ 4 states; ≤ 3 candidates per round | Section 3.3, Eq. 4, 7; Table 4; Appendix A.4 "Local test" |
| Admission: held-out states found offline by replaying the trigger over logged held-out runs of H_t, one per task; one on/off pair per state; P_adm = Pr[π10 > π01] under Dirichlet(1 + counts) = Pr[Bin(n10 + n01 + 1, ½) ≤ n10] ("as in McNemar's test"); admit if P_adm ≥ 0.9, ā = (n10 − n01)/n > 0, n ≥ 4 | Section 3.4, Eq. 5; Appendix A.4 "Admission test" |
| Sequential rule: checked after every batch of 5 against a plan of 20; stop when the predictive probability that the rest of the plan would change the decision is below 1% (P1 ≥ 0.99 over 2,000 simulated completions from a Dirichlet posterior; Lee & Liu, 2008); boundary (P_adm in [0.5, 0.9) or < 4 states) continues while ā ≥ 0.10, up to 120 states | Section 3.4; Table 4; Appendix A.2 lines 12–15; A.4 |
| "This is a Bayesian decision rule and does not control a frequentist error rate" | Section 3.4, end of para 3 |
| Edits admitted in the same round are tested separately against H_t | Section 3.4, last para |

## Setup

| Claim | Where |
|---|---|
| Benchmarks: WebShop, ScienceWorld, AppWorld, GAIA2; executors Qwen3.8-27B and DeepSeek V4.1-Flash, both frozen; temperature 0.4, thinking off; proposer calls at 0.7 | Section 4.1; Appendix B.1 "Models" |
| Test sets 400 / 224 / 168 / 160 tasks; discovery/validation 120/120, 120/89, 90/57, 75/65 | Section 4.1; Table 5 |
| Budget 2,000 executor rollouts (1,400 on GAIA2); a continuation from a replayed state counts as one rollout; returned harness evaluated twice on the test set | Section 4.1 "Protocol"; Appendix B.1 "Budget and evaluation"; Table 5 |
| Baselines: GEPA (prompt), SkillOpt (skill document), Meta-Harness (whole harness source), Best-of-N (ASSAY's proposer, untested single edits); plus H0 and a hand-written reference (the published agent) | Section 4.1 "Baselines"; Appendix B.2 |
| GAIA2 success is decided by the benchmark's judge (Llama-3.3-70B-Instruct) | Section 4.1; Appendix B.1 |

## Results

| Claim | Where |
|---|---|
| Best harness among the evolution methods in all eight benchmark–executor settings, 3.1–10.4 points above the strongest baseline, "5.6 on average" | Abstract; Section 4.2; Table 1 |
| Table 1, WebShop success, Qwen3.8-27B: H0 15.5, GEPA 41.0, SkillOpt 45.1, Meta-Harness 51.5, Best-of-N 45.3, ASSAY 60.0 | Table 1 |
| Best-of-N trails ASSAY by 6.1–22.3 points ("10.7 on average"): "the proposer alone does not account for the gain" | Section 4.2; Table 1 |
| Gains over H0: +19.6 to +64.6 on WebShop and AppWorld; +11.2 and +15.1 on ScienceWorld; +8.6 and +9.5 on GAIA2, where no baseline gains more than 4.7 | Section 4.2; Table 1 |
| Fewer rollouts than every baseline in seven of eight settings (e.g. WebShop 27B: 1,250 vs 1,592–2,000) | Section 4.4; Table 3 |
| Prefix replay saves 35–52% of executor tokens per on/off pair; pairing cuts the variance of the effect estimate to 0.07–0.54 of a whole-trajectory comparison | Section 1 last para; Section 4.4 (2)–(3); Figure 7 |
| Ablation (Qwen3.8-27B, WebShop / ScienceWorld): random failures instead of the tree 47.0 / 80.2; single run, no tree 15.3 / 75.4 (one of 53 candidates survived the screen, none reached the held-out test); whole trajectories, no replay 50.1 / 82.3; score before vs after 53.4 / 84.2; fixed-size held-out test 57.0 / 85.1; ASSAY 60.0 / 89.2 | Table 2; Section 4.3 "Where to change", "Whether to keep" |
| 42 WebShop candidates that passed the local test, against their paired effect on the 400 test goals: the held-out test admits 27 of the 31 with a significant positive effect; comparing whole-trajectory success before and after admits only 12, all with effects above 20 points; the held-out test also admits 6 of the 11 without effect; none of the 42 has a significant negative effect | Section 4.3 "Effect of controlled comparison"; Figure 6 |
| Case study: the first admitted WebShop edit (when about to leave a results page without opening a product, open a listed product instead) raised test success from 15.5% to 44.5%; a later note raised it from 46.0% to 53.8% | Section 4.3 "Case study"; Figure 4, 5; Appendix C.1 (`rewrite_paging_to_open_product`) |

## Limitations (theirs)

| Claim | Where |
|---|---|
| "Assay tests candidates but does not make them better: when no proposal captures what an expert would write, a reliable test can only reject" | Section 5 "Limitations" |
| "less suited to environments that cannot be restored from a logged prefix" | Section 5 "Limitations" |
| The hand-written references, run under the frozen runner, score below H0 in some cells; "they stand for the published agents, not for tuned upper bounds" | Appendix B.2 "References" |

## Our checks and surprises (ours, from their tables)

- Recomputing from Table 1, the mean gap to the strongest baseline per cell is 5.7 (8.5, 5.1, 4.0, 3.1, 10.4, 5.1, 4.8, 4.8), not 5.6; the mean Best-of-N gap is 10.9, not 10.7. The ranges (3.1–10.4, 6.1–22.3) match. Probably rounding of the two test evaluations; small either way.
- Table 2's caption says each variant "runs one round", but its ASSAY row (60.0 / 89.2) equals the full-run result in Table 1.
- The ablation covers one executor (Qwen3.8-27B) and two benchmarks.
- The admission gate is Bayesian and admitted 6 of 11 no-effect edits in the paper's own audit (Figure 6): it trades precision for recall.
- Many baselines are adaptations under a shared frozen runner and edit space (Appendix B.2), so their numbers are not their papers' numbers.
