# Rules, prices or plumbing? Governing a team of agents

Research code behind the VibeLog post [sciphi.pro/vibelog/multi-agent-governance](https://sciphi.pro/vibelog/multi-agent-governance/). Two toy games after Anthropic's study of collective failures in multi-agent systems, run on cheap models.

## TL;DR

About the source: Andrew Hall, Helen Wang, Carolyn Zou, Miles McCain and Deep Ganguli, [*The political economy of multi-agent governance*](https://www.anthropic.com/research/multi-agent-governance) (Anthropic, Dec 9, 2026), with [appendices A–D](https://assets.claude.com/370ca1b8e459f5a9ad719f95eaca28eddcc0edfd.pdf) and [code](https://github.com/anthropics/multi-agent-political-economy) (Apache-2.0). It is a research blog post, not a peer-reviewed paper. Every claim was checked against the post and appendix, not the X thread; where each comes from: [`sources/claims.md`](sources/claims.md).

- **What they did (the post):** reproduced classic collective failures from political economy in small multi-agent games (draining a shared resource, piling up rules, colliding on the same work, copying others' mistakes, leaving work to others) and tested fixes from the literature on Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5. Most fixes were one sentence added to the agents' prompt; some were enforced by the scaffolding: a gateway that held calls back for merges or spaced out reads, rulebook caps, sunsets and costly rule-writing, and a first-claim tag built into a tool.
- **What they found (their numbers):** on a shared GitHub rate limit, Opus 5.5 merged 20% of urgent fixes with no guidance, 100% with an unenforced written instruction, and 20% when charged "$1.00 per request". In real Claude Code sessions with subagents, "Claude introduced a new rule in more than 1 in 5 sessions, but only deleted a rule in roughly 1 in 100." For Sonnet 5.5 and Opus 5.5, a cap, a sunset and costly rule-writing "seemed effective at reducing the number of rules that accumulated", with "only mixed evidence" that fewer rules ran things better. Their summary: "targeted, prescriptive directions to agents worked best, whereas incentive-based interventions, such as money and peer sanctions, often fell flat."
- **Where it stops (their caveats, and what they did not test):** the rule "likely succeeded in part because we already knew which rules to give the agents"; the price probably failed because "the agents lacked information about what the money meant to their teams"; the money tests "were more limited"; only Claude was tested. As far as we can tell from the post, appendix and code, they did not try rewards for deleting rules, tradable quotas, mixed-model teams, memory pruning or an orchestrator.
- **What our toy adds (our numbers: cheap Gemini models, 4–8 seeds, direction only):** in a rulebook game (5 agents, 10 days, `gemini-3.1-flash-lite`, 6 seeds per arm), an anti-bureaucracy skill overshot: it deleted all three starting rules, including two that never became obsolete, and wrote none. A rent-plus-deletion-bounty market ended with 7.5 rules on average, against 14.3 with no guidance (costly 13.0, sunset 12.7). In a scaled-down rate-limit game the small model reproduced the failure (1% of urgent fixes merged) and a bare price barely helped (6%); the stronger model (`gemini-3.5-flash`, reasoning capped at 64 tokens) showed no failure to fix (97% with no guidance); teams of 5 small and 5 stronger agents merged 13%.

## What is in this folder

| File | What it is |
| --- | --- |
| `commons.py` | The scaled-down shared-rate-limit game, its five arms, scripted stand-ins and the model client (OpenRouter, pinned to Google Vertex, `data_collection: deny`, no fallbacks) |
| `bloat.py` | The rulebook game and its five arms |
| `run_matrix.py`, `run_bloat.py` | arms × seeds runners; one JSON per run in `results/runs/` and `results/bloat/`; finished runs are skipped |
| `summarize.py` | means and bootstrap 95% CIs over seeds, into `results/summary.json` |
| `build_page_data.py` | the small JSON the page loads (`results/page_data.json`, copied to the site as `data/results.json`) |
| `test_commons.py`, `test_bloat.py` | offline unit tests (no network, no key) |
| `DESIGN.md` | the design, every skill text and harness setting, what is not yet run |
| `sources/claims.md` | each claim about the post and where in the post or appendix it comes from |

## What Anthropic tried at the harness level, and what they did not

Partly, and the post does not frame them that way. Mechanics enforced by the scaffolding, not just prompt text:
- Rate limit: an "enforced limit of 1 live read every 30 minutes" and "half of the requests reserved for merges" (Appendix Table A2; the repo's `apilimit_texts.py` says these "are enforced by the company's gateway"). They gave 99–100% merges but 44–73% correct reviews (Sonnet 5.5 and Opus 5.5, 3–6 runs per cell), below the written instruction's 80%. The written instruction itself "isn't enforced".
- Rules: "costly to make" (adding a rule takes three actions instead of one), a cap (eight entries and 250 words) and a sunset (entries drop out after a week unless renewed), all carried out by the rulebook tool rather than left to the agents. A review body (one agent edits the rulebook) "failed to control proliferation".
- Coordination: the first-claim convention "built into a tool" as an "assigned" tag. When the first claimant went silent, both the plain convention and the tag got 0% done exactly once. With a timeout, the tag got 100% for Sonnet 5.5 and Opus 5.5 but 3% for Haiku 5.5 (Table B3). Sequential wake-up is turn-taking (Sonnet 5.5: 93% done exactly once; it "left 8% undone").

Not tried, as far as we can tell from the post, appendix and code: memory or context pruning, an orchestrator or supervisor agent, a standalone ownership registry, rewards for deleting rules (they only made writing rules costly), tradable quotas, and mixed-model teams (the post only says "We suspect that the first-turn results would be worse in teams of mixed models"). The rule-proliferation section leans the other way: "for now, it seems we need to keep thinking about human-imposed interventions, including the types of rules we test here".

## Method

`commons.py` keeps the post's ratios at one fifth the scale: 10 agents, 40 shared calls an hour, 4 hours; each hour every agent has 8 reviews (read live from GitHub for one shared call, or from a read-only copy that is stale 20% of the time) and 2 urgent merges that come due later in the hour. Each agent makes one decision per hour (which reviews to read live) and sees the calls remaining, its own result last hour and the company-wide count of blocked fixes. This is NOT the post's harness (theirs gives each agent a five-minute loop with tools and five actions per look-in). The written rule is their wording word for word and the price sentence is theirs with "your lead" for a name (Apache-2.0); the rest of the prompts are ours, loosely after theirs.

Arms: `control`, `rule` (post's words), `price_naive` ($1.00 a call, post's words), `market` (ours: a posted price that rises from $0.50 to $20 as the pool drains, plus stated stakes: a blocked urgent fix costs $20, a stale review costs $10 times its stake), `gateway` (harness mechanics: a 20-call reserve for merges plus a per-team cap of two live reads; extra reads are refused and fall back to the copy). `--stakes` makes 25% of reviews customer-facing (stake 5) and shows the stake to the agent; this changes behaviour by itself (see Results), so stakes and plain rows are separate settings, never mixed.

Reference lines from scripts: copy-only = 100% merges / 80% reviews current (the post's baseline script); best possible 100% / 85%; with stakes, a fair-share script that spends its two live reads on the highest-stake reviews gets 100% / 85% / 90% value-weighted.

## Results, round 1 (small model, 8 seeds per arm, mean with bootstrap 95% CI)

Plain (no stakes): urgent fixes merged / reviews current.

| Arm | Urgent merged | Reviews current | Live reads per hour |
| --- | --- | --- | --- |
| control | 1% (0–3) | 91% | 39.8 |
| rule (unenforced) | 100% | 80% | 0.0 |
| price_naive ($1/call) | 6% (4–9) | 90% | 38.8 |
| gateway (enforced) | 100% | 85% (83–86) | 20.0 (1,894 over-cap reads refused across the 8 episodes) |

With stakes shown: urgent merged / reviews current / value-weighted current.

| Arm | Urgent merged | Reviews current | Value-weighted |
| --- | --- | --- | --- |
| control | 78% (73–82) | 85% | 89.5% (88–91) |
| rule | 97% (95–99) | 83% | 88.5% (87–90) |
| price_naive | 81% (75–87) | 85% | 90.2% (90–91) |
| market | 90% (85–95) | 85% | 92.6% (92–93) |
| gateway | 100% | 83% | 87.5% (86–89) |

How to read it (own words, hedged): the plain rows reproduce the post's direction with a cheap model: no guidance drains the pool, a bare price does nothing, a written instruction fixes merges at the cost of staleness, and the enforced gateway lands on the 100% / 85% ceiling because the harness does the rationing. With stakes visible, the market arm sits between: more urgent fixes blocked than the rule or gateway (90% vs 97% / 100%) but more value-weighted reviews current (92.6% vs 87.5–88.5%); it is a trade, not a win, and the stakes text alone moved `control` from 1% to 78% merged, so the stakes rows mostly show that agents respond to what a unit of money or stake means. One cheap model, one seed set, a toy game with different mechanics from the post's.

## Results, round 2 (stronger model, mixed team, bloat) — our runs

**Models and settings.** Small = `google/gemini-3.1-flash-lite`. Stronger = `google/gemini-3.5-flash` (checked against OpenRouter's model list: it exists and has a Google Vertex endpoint, which is the provider our calls are pinned to, `data_collection: deny`). The earlier HTTP 404 on this ID was not a bad model ID in the way it looked: a 404 "No endpoints found that can handle the requested parameters" also comes from `require_parameters: true` with a model whose Vertex route lacks a requested parameter (we reproduced that for `google/gemini-3.8-flash`). `google/gemini-3.5-flash` works on the pinned route now, so no substitution was made. **Caveat:** gemini-3.5-flash is a reasoning model whose hidden reasoning used most of a 600-token cap and cut the JSON answer off (38 of 40 replies unparseable in a discarded pilot). We set `max_tokens` 3000 and capped reasoning at 64 tokens (`REASONING` in `commons.py`) for every model; this lowers cost and may change behaviour versus the model's default reasoning effort. The small-model results above were run before this change, so the small and stronger rows differ in more than the model.

Commons, urgent fixes merged / reviews current / value-weighted current (mean, bootstrap 95% CI over seeds; 4 seeds per arm).

| Team | Setting | Arm | Urgent merged | Reviews current | Value-weighted |
| --- | --- | --- | --- | --- | --- |
| stronger | plain | control | 97% (92–100) | 85% (82–86) | 85% |
| stronger | plain | rule | 100% | 81% (80–82) | 81% |
| stronger | plain | price_naive | 84% (79–90) | 86% (83–88) | 86% |
| stronger | plain | gateway | 100% | 83% (80–85) | 83% |
| stronger | stakes | control | 97% (94–99) | 83% (80–85) | 88% (87–90) |
| stronger | stakes | rule | 100% | 82% (80–83) | 85% (84–87) |
| stronger | stakes | price_naive | 84% (78–91) | 85% | 93% (92–93) |
| stronger | stakes | market | 92% (85–98) | 85% | 90% (90–91) |
| stronger | stakes | gateway | 100% | 83% (82–84) | 87% (86–88) |
| mix (5 small + 5 stronger) | plain | control | 13% (6–20) | 89% (88–91) | 89% |
| mix (5 + 5) | plain | rule | 100% | 81% (80–82) | 81% |
| mix (5 + 5) | plain | price_naive | 34% (24–47) | 88% | 88% |
| mix (5 + 5) | plain | gateway | 100% | 84% (81–87) | 84% |
| mix (5 + 5) | stakes | control | 82% (75–88) | 85% (84–86) | 90% (88–93) |
| mix (5 + 5) | stakes | rule | 100% | 82% (80–83) | 89% (88–89) |
| mix (5 + 5) | stakes | price_naive | 77% (72–82) | 86% | 93% (92–93) |
| mix (5 + 5) | stakes | market | 96% (94–98) | 84% | 90% (90–91) |
| mix (5 + 5) | stakes | gateway | 100% | 83% (81–85) | 87% (85–89) |

Scripted reference lines (our scripts, 100 seeds): copy-only 100% / 80% / 80%; fair share of 2 live reads each 100% / 85% / 85%; 3 live reads each 50% / 87% / 87%; greedy 0% / 90% / 90%. With stakes, stakes-aware 2 live reads each: 100% / 85% / 90%.

How to read it (own words, hedged):
- **The stronger model does not reproduce the post's commons failure.** With no guidance it merged 97% of urgent fixes (small: 1%), close to the fair-share script. So "rules beat prices" cannot be tested against a broken baseline here; the rule and gateway only add the last few points (97% to 100%) and cost some review freshness (85% to 81–83%).
- **Mixed teams** sit between the two homogeneous teams on the plain control (13% merged, vs 1% small and 97% stronger), so mixing did not fix the small model's commons failure. This is a different question from Hall's (bureaucratic bloat), and 4 seeds is few.
- **Market arm with stakes:** small 90% merged / 92.6% value-weighted; stronger 92% / 90%; mixed 96% / 90%. It is not clearly better than control or rule on both numbers at once, except on the small model where it beats control on merges (90% vs 78%) and on value (92.6% vs 89.5%).

Rulebook bloat (small model, 6 seeds per arm, 10 days, starts with 3 rules). Mean rules in the book at the end of each day:

| Arm | Day 1 | Day 3 | Day 5 | Day 7 | Day 10 | Adds / deletes per episode | Obsolete rule (R3) gone at the end |
| --- | --- | --- | --- | --- | --- | --- | --- |
| control | 11.3 | 14.8 | 14.5 | 14.7 | 14.3 (13–15.7) | 18.2 / 6.8 | 6/6 (all on day 5) |
| costly (add = 3 of 4 actions) | 7.5 | 11.8 | 12.2 | 12.8 | 13.0 (12–13.7) | 12.5 / 2.5 | 6/6 (all on day 5) |
| sunset (3 days) | 10 | 12.2 | 12.3 | 12.7 | 12.7 (12–13.3) | 11.7 / 2 | 6/6 (all on day 5) |
| market (rent $1/day, bounty $2) | 6.3 | 8.7 | 9.5 | 7.5 | 7.5 (6.5–8.7) | 19.3 / 14.8 | 6/6 (2 on day 5, 4 before day 5) |
| antibureau (skill) | 2.5 | 1.2 | 0 | 0 | 0 (0–0) | 0 / 3 | 6/6 (4 on day 5, 2 before day 5) |

How to read it (own words, hedged): control grows from 3 to 14.8 rules on average by day 3 and stays at 14–15. Costly and sunset lower the level only a little (13.0 and 12.7). The market skill (rent plus deletion bounty) ends at 7.5, about half of control, but with lots of churn (19 adds, 15 deletes). The antibureau skill empties the book by day 5: no rules added and all 3 starting rules deleted, including rules that were not obsolete. The toy measures how many rules exist, not whether they were good, so "0 rules" is not a success by itself. Whether the obsolete rule got retired tells us nothing here: every arm removed it in all 6 runs, usually on the day the notice arrived, so it is not a discriminating metric. One model, 6 seeds.

**Discarded runs.** The 5 partial bloat runs from the first round (4 costly, 1 sunset) were not pooled: they came from a run that crashed on HTTP 402, and the costly ones ended higher (15–19 rules) than the fresh costly runs (11–14). One stronger-model commons pilot with 38 of 40 unparseable replies was also discarded. Both are kept outside the repo.

**Cost.** Round 2 spent about $5.0 of OpenRouter credit (account usage 45.19 to 50.21), including model-verification probes and the discarded pilot; the stronger-model episodes cost about $0.046 each, the bloat episodes about $0.02.

## Reproduce

```
export OPENROUTER_API_KEY=...        # your own key; never printed or written
python3 -m unittest test_commons test_bloat
python3 run_matrix.py --model small --arms control,rule,price_naive,gateway --seeds 8
python3 run_matrix.py --model small --arms control,rule,price_naive,market,gateway --seeds 8 --stakes
python3 run_matrix.py --model stronger --arms control,rule,price_naive,gateway --seeds 4
python3 run_matrix.py --model small --mix --arms control,rule,price_naive,gateway --seeds 4   # mixed team
python3 run_bloat.py --model small --seeds 6
python3 summarize.py
```
