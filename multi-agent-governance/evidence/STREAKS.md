# When audit failures come in streaks

**Try the pair first.** A rule has been audited eight times (1 means failure). Should you trust
`00001110` and `00001101` equally? Both contain three failures and the same three recent window
counts: (0, 2, 1). In the streak model below, the first is kept and the second is retired by the
optimal rule. A model that sees only window counts must give both the same answer.

## Hold the audit budget and marginal failure rate fixed

There are always eight observations and one retirement decision. Under no change, the first audit
is Bernoulli(0.20). For each later audit, copy the previous result with probability ρ or draw a fresh
outcome with failure probability 0.20. Thus under no change the marginal rate is 20% at every audit
for every ρ. Under change, the fresh-draw probability goes from 0.20 to 0.60 immediately after audit
2, 4, or 6 (equally likely). The first post-change marginal need not be 60%.

Apply the earlier three-window rule (rank under independent 10% → 80% errors; calibrate to a 5% cap
under independent 20% errors) to audits with ρ = 0.5. It retires **15.73%** of unchanged rules.

| Strategy, all at 5% false retirement under ρ = 0.5 | Detects change |
| --- | ---: |
| Keep the old ranking, change only its cutoff | 18.81% |
| Recompute likelihood ratios using the same window counts | 21.46% |
| Recompute using the full tape | 22.03% |

Changing the ranking gains 2.64 percentage points at fixed representation; full history adds
another 0.57. The policies can randomize at a tied cutoff. These are exact finite-model operating
points (percentages rounded), not live agent results. Three blocks of transition counts recover
the full-tape result: when an onset is fixed, matching prefix factors cancel, and the remaining
likelihood ratio multiplies one factor per directed transition type. The hidden-onset likelihood
averages those three suffix ratios.

## The endpoint rule is minimax on the whole interval in this model

Let the true, unknown copy probability lie in [0, 0.5], the same under both hypotheses, and require
at most 5% false retirement at every value. Fix the full-tape likelihood-ratio rule optimal at
ρ = 0.5. Under independent noise (ρ = 0) it gives 1.92% false retirement and 26.07% detection;
at ρ = 0.5 those rates are 5% and 22.03%. Endpoint checks alone do not prove safety between them.

To certify the interval, put t = 2ρ. For each of the seven transitions independently, select the
ρ = 0.5 transition kernel with probability t and the ρ = 0 kernel otherwise. This yields exactly the
kernel at ρ. Given the number k of selected burst kernels, their placement is uniform among the
`choose(7, k)` masks. For either hypothesis the fixed rule's expected retirement rate is therefore
a degree-seven Bernstein polynomial in t. Its coefficient b[k] is the rate averaged over those
masks, the tape, the onset (under change), and cutoff randomization:

```text
rate(t) = sum_{k=0}^7 b[k] choose(7,k) t^k (1-t)^(7-k)
```

All eight coefficients are computed by exact integer sums and cross-products in [streaks.mjs](streaks.mjs).
The null coefficients increase with k; the alternative coefficients decrease. By coupling the
binomial mask counts as t increases, the false-retirement rate increases to its cap and detection
decreases to its minimum, both at ρ = 0.5. No rule satisfying the interval-wide cap can beat the
5%-size Neyman–Pearson optimum at that endpoint. The fixed rule attains the upper bound on
worst-case detection, so it is minimax for this specified continuum.

Run `node streaks.mjs` to print the coefficient certificate and check the transition summary on
all 256 tapes. This is a fixed-horizon theorem for a known redraw model, fixed change sizes and
onset mixture, and randomized cutoff. It does not cover longer memory, nonstationary noise,
different base rates, or repeated decisions over a long run.
