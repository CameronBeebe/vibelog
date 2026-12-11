# Design notes: the ASSAY toy

## What the toy has to show

ASSAY's claim (Section 1) is that trajectory outcomes are bad evidence for keeping a harness edit, for two reasons: (1) execution is noisy, so a re-run can pass or fail by luck, and "selecting by score can select the candidate whose noise was most favorable"; (2) an edit acts in only some runs, and a pass reached along a path the edit never touches gets credited to it. Its fix is to test the edit at the state where it first fires, with paired on/off continuations, and to decide admission with a sequential test on held-out states.

So the toy needs: noisy outcomes; edits that fire mid-episode in only some runs; a state that can be replayed exactly; edits with known true effects (helpful, slightly helpful, null, slightly harmful), so the decisions can be scored.

## Why a two-item shopping list

A first version (one item, WebShop-like) was degenerate: the paging edit always fired right after the search, at step 1, so "replay to the state" was the same as a whole run, and pairing had nothing to remove. Adding item 1 (a noisy pick that ends the run if wrong) means the edit's state is reached only by runs that got item 1 right, and its effect on whole runs is diluted by the runs that never get there. A second version still showed little difference between the effect where the edit acts and on whole runs, because the agent's choice at that state was a coin flip; making item 2's query (short or full) set the agent's habit is the toy's stand-in for an LLM's context shaping what it does next, and it lets the prefix carry information, which is when replaying it matters.

## Faithful to the paper

- Edit = trigger on the executed prefix (and the pending action, for rewrites) + action (Section 3.1). Triggers cannot see the task's target or id (the proposer prompt's "hard rule", Appendix A.3).
- State-level effect Δ(s) and its average over the states where the edit first fires (Eq. 1–2). Both arms resample the agent's next action from s.
- Prefix tree keyed on action + first 200 characters of observation, Beta(1 + w, 1 + l) per node, priority g²/(h + λ) + κσ with λ = 0.25, κ = 0.5 (Eq. 3, Table 4); cases from the closest passing run, half priority without one.
- Local test: ≤ 20 states × 2 pairs, early stop at 10 states if the mean effect ≤ 0, P_loc by Monte Carlo over independent Beta posteriors, ā weighting tasks equally (Eq. 4, 7, Appendix A.4).
- Admission gate: one pair per held-out state, one state per task in a fixed random order, reserve tasks when the queue runs out, P_adm = Pr[Bin(n10 + n01 + 1, ½) ≤ n10], admit if P_adm ≥ 0.9, ā > 0, n ≥ 4; batches of 5, plan of 20, predictive stop at P1 ≥ 0.99 over 2,000 Dirichlet completions; boundary P_adm ∈ [0.5, 0.9) or < 4 states, continue while ā ≥ 0.10, cap 120 (Section 3.4, Table 4, Appendix A.2, A.4).
- Rollout accounting: a continuation from a replayed state counts as one rollout (Appendix B.1).

## Departures

- No LLM, no proposer, no offline screen, one edit at a time, one round. The four edits and their strengths are chosen by hand.
- The page compares only admission rules. The local test is implemented and its pass rates are reported in the README, but the page's ASSAY column is the held-out gate alone.
- The predictive stop is only evaluated before the plan of 20 is reached; on the boundary after the plan, we continue by the ā ≥ 0.10 rule up to 120 (Appendix A.2's loop condition read literally would stop at once, since nothing of the plan is left to simulate).
- "Score went up" breaks ties by rejecting (strict improvement, like SkillOpt's acceptance rule in Appendix B.2). The "whole runs, same gate" baseline draws its tasks from those where the edit fired in H0's log, which favours it slightly.
- H0's logs on held-out tasks are not counted in the per-decision rollouts; in the paper they are charged once per round to the shared budget.

## Not tested here

- Whether the paper's gains carry over to LLM agents in other harnesses (the paper is the evidence for that, not this toy).
- Proposal quality, which the paper says ASSAY does not improve.
- Using a cheap judge on the divergence state instead of continuations (the open question on the page).
