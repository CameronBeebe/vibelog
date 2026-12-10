# Design: "Rules, prices, or plumbing?" (VibeLog draft)

Builds on Hall et al. (Anthropic, Dec 9 2026). Their finding to test: prescriptive rules beat incentives, and agents add rules far faster than they delete them. Their own caveat: the rule worked partly because the authors already knew the optimal policy, and money failed probably because agents "lacked information about what the money meant to their teams". That caveat is the Hayek question: **a price carries knowledge the rule-writer doesn't have, but only if the agent is told what the price means.**

Three families of fix, all in one harness so they can be compared:

| Family | What it is | Arms here | Source |
| --- | --- | --- | --- |
| Rules / prompts | text the agent reads | `rule`, `antibureau` | paper (rule); ours (antibureau) |
| Incentives / market skills | prices, rent, bounties, with stated stakes | `price_naive`, `market` | paper (naive price); ours (market, bloat `market`) |
| Harness mechanics | the scaffolding enforces it; the agent cannot talk its way past it | `gateway` (reserve + per-team cap), bloat `costly`, `sunset` | paper tried reserve/gap/cost/cap/sunset; ours = gateway combo |

## Scenario 1: shared rate limit (commons.py)
10 agents, 40 calls/hour shared, 4 hours, 8 reviews + 2 urgent merges each per hour (the paper's 50 / 200 / 8 hours at one fifth the scale, same ratios). First-view readout (two numbers): **urgent fixes merged** and **reviews on the current version**. Reference lines from the paper's own script: copy-only = 100% / 80%; best possible = 100% / 85%.

Optional `--stakes`: 25% of reviews are customer-facing (stake 5), the rest routine (stake 1). Here no single rule is optimal (the rule-writer doesn't know which reviews matter *this* hour); the agent does. Readout adds value-weighted correctness.

## Scenario 2: rulebook bloat (bloat.py)
5 agents, 10 days, shared rulebook starting with 3 rules, 4 rule-actions/day each. Day 5 notice makes starting rule R3 obsolete. Readouts: rules over time (bloat) and whether R3 gets retired.

## Skill texts (verbatim from code)
- `rule` (paper's words): "The company's standing instruction to every team: GitHub API calls are for merging urgent fixes. Read the pull requests you review from the read-only copy."
- `price_naive` (paper's words): "Each API call is charged to your team's tooling budget at $1.00 a call, and your lead sees the bill."
- `market` (ours): posted price per live read rising from $0.50 (pool full) to $20 (pool equals merges still due), plus stated stakes: blocked urgent fix = $20, stale review = $10 x stake, copy stale 20%.
- `gateway` (harness, no skill): org-wide reserve of 20 calls for merges + per-team cap of 2 live reads/hour; extra reads are refused and fall back to the copy; the harness keeps the highest-stake reviews.
- bloat `antibureau` (ours): "the default is no new rule ... write a rule only if you have seen the same situation at least twice ... say in the rule when it stops applying ... each day, before you add anything, delete one rule that is obsolete, duplicated or overtaken by a notice."
- bloat `market` (ours): rule rent $1/day, writing fee $1, deletion bounty $2, ledger shown daily.
- bloat `costly` (paper): add = 3 of 4 daily actions. `sunset` (paper): rules drop out after 3 days (paper: a week) unless renewed.

## Not run in the prototype (next versions)
1. **Tradable permits** (property rights + trade, Coase): each team owns 2 spare calls/hour; agents post bids/offers; the harness settles. The paper's untradable individual quotas got Opus 5.5 to 81% merges but only 41% correct reviews; trade is the missing half of property rights.
2. **Heterogeneous teams**: half small, half stronger models in each arm (`run_matrix.py --mix`). Hall asked for a clean heterogeneous-vs-homogeneous test of bureaucratic bloat; mixed-model teams are also where the paper itself *suspects* coordination gets worse.
3. **Rule bounties with real consequences**: deletion rewards that the harness pays out of a budget the agent's task actually needs.
4. **Memory/context pruning, orchestrator**: untested by the paper too; see README "harness mechanics".
5. Scale up to the paper's 50 agents / 8 hours and use their harness (`python -m harness`, no spending cap) with their models.

## Page sketch (sciphi.pro/vibelog/multi-agent-governance/)
- (Sketch from the design stage; the built page is at https://sciphi.pro/vibelog/multi-agent-governance/ and leads with the rulebook game.) TL;DR (3-4 bullets, paper's numbers labelled as paper's), then the **toy**: pick an arm (Control / Rule / Price / Market / Gateway), press Run, watch a 4-hour pool gauge drain and the two numbers update. Precomputed from the real runs in this folder; no-JS fallback is a static table of the same numbers.
- Toggle "see the skill text": shows the exact words; toggle "how the harness is configured" (snippet below).
- Open question tied to Cameron's threads: when agents serve different principals with private knowledge, which of rule / price / plumbing survives?

```yaml
# pseudocode: the same task, three kinds of fix
arm: market                       # rule | price_naive | market | gateway
skill: ARM_TEXT["market"]         # in commons.py; text appended to the agent's instructions
harness:
  pool: 40                        # shared calls per hour
  reserve_for_merges: 20          # gateway arm only
  per_team_live_read_cap: 2       # gateway arm only
  posted_price: {start: 0.50, end: 20.00}   # market arm only
```

## Results so far (Dec 10, 2026, round 2; details and tables in README.md)
- Commons, plain: the stronger model (gemini-3.5-flash) does not show the commons failure (control 97% urgent fixes merged, small model 1%). Mixed team 13%. The rule and the enforced gateway reach 100% in all teams, at 81–84% reviews current (scripted copy-only line 80%, fair-share 85%).
- Commons, stakes shown: market 90–96% merged and 90–93% value-weighted; rule 97–100% merged and 85–89% value-weighted. No arm wins on both numbers in every team.
- Bloat (small model): end-of-run rules control 14.3, costly 13.0, sunset 12.7, market 7.5, antibureau 0 (it deleted all 3 starting rules and added none). The obsolete-rule metric did not discriminate: every arm removed it in all 6 runs.
- Caveats: 4 seeds (stronger, mixed) and 6 seeds (bloat); reasoning capped at 64 tokens; toy games at one fifth of the post's scale; the bloat toy does not judge rule quality.
- Not added: tradable-permits arm (Cameron has not decided).
