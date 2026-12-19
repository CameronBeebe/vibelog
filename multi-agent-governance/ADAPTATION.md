# When yesterday’s winning rule becomes wrong

**Prediction.** A stable run earns a rule more credit. Does that make a failed rule slower to replace, even if a recent-failure trigger performs fewer unnecessary checks before the change? Separately, when does the smallest rulebook stop being the cheapest one?

## What the saved runs can establish

The [frozen bloat runs](https://github.com/CameronBeebe/vibelog/tree/fce1d799b564274aa1a8a0cb7fabf821d9d23b68/multi-agent-governance/results/bloat) have six 10-day episodes per arm. Sum each day's closing rule count to get **rule-days**, and count explicit additions and deletions as **edits**. An expiry doesn't count as a manual edit. A positive weight *w* prices an edit in rule-days. It is a preference, not a measured cost.

| Arm | Rule-days, six runs | Edits, six runs | Score before dividing by six |
|---|---:|---:|---:|
| Control | 854 | 150 | 854 + 150w |
| Rent + deletion bounty | 486 | 205 | 486 + 205w |
| Costly writing | 717 | 90 | 717 + 90w |
| Sunset | 738 | 82 | 738 + 82w |
| Anti-bureaucracy skill | 35 | 18 | 35 + 18w |

The anti-bureaucracy skill emptied the book, including the two starting rules that were not made obsolete. That arm wins the proxy outright. **If you exclude that arm as a known degenerate case**, the lower envelope switches from rent+bounty to costly writing at **231/115 ≈ 2.01**, then to sunset at **21/8 = 2.625** (ties at the cutoffs). Even if the market beats control at a price of three rule-days per edit, it no longer beats sunset. No assumption that the other arms preserve useful rules is justified. The price and the exclusion are explicit value choices, not statistical findings.

The rent-and-bounty arm lost the original truck rule before the cancellation in four of six runs; control lost it on the notice day in all six. That records rule identity, not whether an equivalent replacement existed, whether the original was harmful after the notice, or whether anyone acted correctly. The market arm shows an incentive prompt and ledger, not an enforced auction. These logs cannot test behavioral adaptation.

## A separate, runnable change-point experiment

The default synthetic warehouse has 50 stable rounds and 20 post-change rounds. The incumbent's action fails independently with probability 0.10 before a hidden change and 0.80 after it. After switching, the challenger fails with probability 0.10. A probe costs one unit of checking and the **same perfect out-of-band verifier** rejects it before the change or accepts it after. A check happens after the ordinary action in that round; a successful check changes next round's action. A rejected check resets the trigger. Probe cost is reported separately from action failures.

- **Bankroll:** start at 10 credits, add one for success, subtract two for failure, and probe when the balance falls below zero.
- **Recent failures:** probe after a chosen number of consecutive failures.
- **No probe:** never switch, as a baseline.

| Trigger | Unnecessary probes in 50 stable rounds (expected) | Still on incumbent after 20 changed rounds | Excess failed actions in those 20 rounds (expected) |
|---|---:|---:|---:|
| None | 0 | 100% | 14.00 |
| Bankroll | 0.0000259 | 97.46% | 13.98 |
| 7 consecutive failures | 0.00000397 | 32.10% | 9.85 |
| 3 consecutive failures | 0.04334 | 0.11% | 3.24 |

The seven-failure case probes **less** before this change and checks more often after it. Thus the improvement isn't explained by a higher pre-change inspection rate. It does use more successful post-change probes; it isn't a claim about equal total verification expense. The three-failure result is not universal: with a subtler 0.30→0.40 shift it probes 0.94 times before the change and still misses 41.67% by round 20. Those thresholds are examples, not fitted policies.

### How to check it

```sh
cd multi-agent-governance
python3 -m unittest -v test_adaptation
python3 adaptation.py --saved results/bloat
python3 adaptation.py --before 10
python3 adaptation.py --stable .30 --changed .40
```

The evaluator propagates probability mass across credit or streak states and absorbs mass when a post-change check succeeds. Sum surviving mass **at the start of each changed round** to get expected incumbent rounds. Multiply by the failure-rate gap (0.70 by default) for excess failed actions relative to using the challenger immediately. Unnecessary probes are counted, not treated as false switches; the perfect verifier makes false switches impossible in this toy. Independent enumeration of short success/failure sequences checks the recurrence.

A useful hard check: when every pre-change action succeeds and every changed action fails, bankroll probes only after floor((10 + prior rounds)/2) + 1 changed actions. Fifty successful rounds therefore buy 31 wrong actions before the first check. The recent-failure trigger uses no accumulated credit. The benchmark isolates historical credit as a gate on *when to check*; it does not show that learning recent evidence is free, that verifier judgments are perfect in practice, or that one trigger is optimal.

## Next empirical comparison

Freeze the same task tape, candidate actions, and verification budget across arms. Put previously required actions that become wrong after a change alongside unrelated standing actions that remain useful. Score (1) pre-change verification cost and harmful early removals, (2) post-change time to the first verified correct action and cumulative wrong actions, and (3) preservation of unchanged requirements. Include undisclosed and announced changes separately and a no-change control. Reviewers should grade operational behavior, including equivalent replacements, blind to the policy. Log actual checks and failures rather than using rule count, wealth, or deletion as the outcome.

This is motivated by [Anthropic's multi-agent governance experiments](https://www.anthropic.com/research/multi-agent-governance) and the historical credit and bankruptcy mechanisms in [Qi et al., *Economy of Minds*](https://arxiv.org/html/2606.02859v2). It is **not** a reproduction of either: no auction, births, model calls, or observed real-agent adaptation are in the new benchmark.
