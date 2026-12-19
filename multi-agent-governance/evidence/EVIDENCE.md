# What can a governance agent afford to forget?

**Reader challenge:** Two systems each failed twice in eight audits. One failed its first two audits, the other failed its last two. Should they be equally likely to have become obsolete? In the benchmark below, the same count gives opposite evidence: the first tape has likelihood ratio 0.0173 for change, the second 22.44.

This is a fixed-observation benchmark for governance after a regime change, motivated by the SciPhi rulebook experiment and [Economy of Minds](https://arxiv.org/html/2606.02859v2). It is not a reproduction or a claim that either system behaves this way.

## Exact benchmark

Each controller gets the same eight verification outcomes. A zero is success; a one is failure. If nothing changes, the failures are iid Bernoulli with parameter p0. If it changes, the failure rate becomes p1 after round 2, 4 or 6 (each equally likely). A decision is taken only after the eighth audit. The objective is to detect changes with no more than 5% false retirements, allowing randomized decisions at the likelihood-ratio cutoff. This is an information limit at fixed verification budget, not a practical recommendation to randomize production changes.

| Representation | Reachable summaries | Best detection at 5% false retirement, p0=0.10/p1=0.80 | False retirements with the same rule if p0 becomes 0.20 |
|---|---:|---:|---:|
| Lifetime failure count | 9 | 74.76% | 22.66% |
| Counts from rounds 1–4 and 5–8 | 25 | 87.06% | 17.63% |
| Three two-round counts after round 2 | 27 | 88.28% | 18.42% |
| Full ordered audit history | 256 | 88.28% | 18.42% |

Why three counts suffice: at a fixed onset c, the likelihood ratio is (p1/p0)^k × ((1−p1)/(1−p0))^(8−c−k), where k is the number of failures after c. The first c factors cancel. Averaging over the three possible onsets only requires the three suffix counts, which are recovered from the three two-round counts. For each encoding the code enumerates every tape, sums probability mass by the observable encoding, and sweeps the likelihood-ratio ordering. Thus the loss of the lifetime count cannot be recovered by a smarter decision rule operating on that count alone, under these assumptions.

**A compact sufficient summary is not a calibrated control policy.** Keeping the nominal ranking but calibrating the cutoff against 20% baseline noise gives a 5% cap throughout the independent Bernoulli stable-noise range up to 20% for the post-cut policy: its test is monotone in audit failures. Under nominal rates detection falls to 73.44%; under 20%→60% it falls to 49.09%. Neither the guarantee nor sufficiency extends automatically to correlated failures, unknown onsets, or context-dependent noise. This suggests an empirical falsifier: does a compact controller maintain its false-retirement budget in bursts or new task families?

## Reproduce, then check actual agents

```sh
python3 -m unittest -v test_evidence
python3 evidence.py
python3 agent_eval.py
# explicit opt-in after confirming free model availability:
python3 agent_eval.py --run-free
```

The dry run freezes the same 16 synthetic cases for each layout (seed 9143; balanced change/no-change and two noise levels), emits a fixture fingerprint, scores Bayes posterior outputs as an oracle fixture, and verifies that labels never go to the model. The live path accepts only the pinned free model with explicit zero cost in usage, has no paid fallback and stops on HTTP errors. The model path reports per-noise Brier and errors at a descriptive 0.5 threshold. That threshold isn't the 5% optimal operating point above. The pilot groups cases into one request per layout, so don't treat case scores as independent model replicates. The pilot is an implementation check, not an estimate of agent performance.

For behavioral evidence, increase the number of independent tapes and balance layout order across requests, use a frozen validation set for each policy cutoff and a separate holdout containing no-change bursts, novel onset times, equivalent replacement rules and unchanged requirements. Measure what got done and wrong actions per opportunity, not only retirement decisions. Until that is run, the exact analysis is a bound on evidence representations and a candidate architecture, not proof about actual agents.
