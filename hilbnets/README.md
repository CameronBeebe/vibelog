# HilbNets: align, then compare

Reference implementation of the toy on [sciphi.pro/vibelog/hilbnets](https://sciphi.pro/vibelog/hilbnets/), a VibeLog post after *Consistent Geometric Deep Learning via Hilbert Bundles and Cellular Sheaves* (Tandon, Gould, Bhatia, Dominici, Ribeiro, Battiloro; [arXiv:2605.06395](https://arxiv.org/abs/2605.06395), v3, NeurIPS 2026; Sakana AI's project page calls it [HilbNets: A Missing Framework for Geometric Deep Learning](https://pub.sakana.ai/hilbnets/)). Everything below the TL;DR is about the toy, which is ours and not the paper's.

## TL;DR

Checked against the paper's full text (v3), not the abstract or posts. Numbers in this section are the paper's.

- **What they built.** Tandon, Gould et al. (NeurIPS 2026) build HilbNets: networks for data spread over a space, where each location has its own set of features. Along each link between sampled locations, a *transport* map turns one location's features into the other's frame before they are combined.
- **What they found.** They prove that, as the sampling gets denser, these discrete networks approach the continuous ones they stand for, and transfer across different samplings of the same space. In traffic forecasting, letting the transports be learned freely beat fixing them to "no alignment": horizon-12 MAE 3.938 vs. 4.608 on METR-LA and 2.181 vs. 2.446 on PEMS-BAY.
- **Where it stops.** These are small models built to test the idea, and a larger published model (STAEformer) forecasts better (3.34 and 1.88). The proofs assume closed manifolds, smooth signals and i.i.d. uniform samples, which the authors note real sensor networks do not satisfy, and the cost grows quadratically with the number of locations times the feature-space size.

### TL;DR sources and more detail

- **Built:** convolution for signals on a manifold where each point has its own feature space (a Hilbert bundle); each edge carries a transport map that aligns features before they are averaged; the sampled structure is a "Hilbert cellular sheaf" and the network on it a HilbNet (§3–4).
- **Proved:** the discrete operator converges in probability to the continuous one (Theorem 1), finite-rank discretisations approximate the continuous operator (Theorem 2), and the discretised networks converge to the continuous ones (Corollary 2.1) and transfer across samplings of the same bundle (Corollary 2.2), for closed manifolds, smooth signals and i.i.d. uniform samples (§5, §7).
- **Synthetic, known transports:** free orthogonal transports are recovered to about 2×10⁻⁷ edge MSE, against floors of 7.8×10⁻³ (circulant) and 9.7×10⁻³ (identity, a plain graph net) at n = 256 (Table 1).
- **Traffic, five seeds, horizon-12 MAE:** METR-LA 4.608 (identity), 4.059 (circulant), 3.938 (free); PEMS-BAY 2.446, 2.211, 2.181 (Table 2).
- **Where it stops:** small models built to test the structure, not to compete (App. F.2.4): the published STAEformer is better (horizon-12 MAE 3.34 and 1.88), and on PEMS-BAY at horizon 3 the spatiotemporal graph baseline has the lowest MAE, 1.400 against 1.413 to 1.439 (Table 2). Cost grows quadratically in nodes × fibre size, and other signal types are left to future work (§7). The paper reports no run that trains on one sampling and tests on another; the nearest check is the Laplacian spectrum settling (App. F.1.5). That gauge-equivariant nets are special cases is argued in App. C.1, not tested.

### Where each claim comes from (arXiv:2605.06395v3)

| Claim | Source in the paper |
|---|---|
| Hilbert bundle, connection Laplacian, parallel transport as the alignment between fibres | §2, §3 |
| Sampling gives a Hilbert cellular sheaf; sheaf Laplacian with per-edge transports; HilbNets as sheaf neural networks | §4, Def. 3, Def. 6, Fig. 1 |
| Sheaf Laplacian converges in probability to the connection Laplacian | §5, Theorem 1 (closed manifold, section in C³ or C⁴, i.i.d. uniform sample, bandwidth shrinking with n) |
| Discretised nets converge to continuous ones | §5, Theorem 2, Corollary 2.1 |
| Transfer across samplings of the same bundle | §5, Corollary 2.2 |
| Assumptions not met by real sensor networks; cost quadratic in nodes × fibre; other signal types untested | §7, Limitations |
| Free O(m) recovers transports to about 2×10⁻⁷; circulant 7.80×10⁻³ and identity 9.67×10⁻³ at n = 256 | §6 Synthetic Experiments, Table 1 (n = 256 row), App. F.1 |
| Learned transports beat identity transport, with horizon-12 MAE numbers above; five seeds | §6 Traffic Forecasting, Table 2, App. F.2.4 |
| STAEformer horizon-12 MAE 3.34 (METR-LA) and 1.88 (PEMS-BAY); "reported as in the cited papers" | Table 2 (top block of each table and caption) |
| Spatiotemporal graph baseline 1.400 vs HilbNets 1.413 / 1.417 / 1.439, PEMS-BAY horizon 3 MAE | Table 2, PEMS block |
| "Designed to test the value of Hilbert-sheaf structure, not to compete" | App. F.2.4, Comparison with external baselines |
| No train-on-one-sampling test; spectrum stabilises with sampling density | Searched the full text for transfer experiments; App. F.1.5, Fig. 3 for the spectral check |
| Gauge-equivariant CNNs/GNNs and tangent-bundle sheaf nets are special cases | App. C.1.1, C.1.2 |

## The toy

Idea: two features can only be compared once they are in the same frame. A single global rotation (the move the [Plato's Key toy](https://sciphi.pro/representations/) makes between two models) cannot fix frames that twist differently from place to place; carrying one feature to the other along a path (transport) can.

### Maths

- N = 36 nodes at angles φᵢ = 2πi/N on a circle.
- Every node holds the same kind of 2-D feature, direction αᵢ = 0.3 sin φᵢ in a shared world.
- Node i reads it in its own frame, turned by θᵢ = s·(0.9 sin(φᵢ + 0.4) + 0.5 sin 2φᵢ), where s is the *twist*. Stored angle: aᵢ = αᵢ + θᵢ. s = 0 means all frames agree.
- Transport from node k to k+1 turns a stored vector by θ_{k+1} − θ_k, plus a fixed pseudo-random per-hop error ε·sin(1.7k² + 0.9k + 0.3) (ε is the page's "transport error" slider, in degrees). Carrying A to B along a path adds up the turns along its edges.
- **Direct comparison** of A and B uses the stored angles aₐ and a_b. **Transported comparison** uses a_b and the transported A. **Truth** is the angle between αₐ and α_b.
- **Global rotation:** with node 0's frame as reference, offsets dᵢ = θᵢ − θ₀. We use the circular mean q = atan2(Σ sin dᵢ, Σ cos dᵢ) (which minimizes mean squared chord distance 1 − cos(dᵢ − q)); the reported leftover is mean |wrap(dᵢ − q)| (note: the exact L1 minimizer of mean |wrap(dᵢ − q)| is the circular median, which gives 33.0° vs. 35.2° at s = 1.0). **Per-node transport** carries every node to node 0 along its shorter arc using the same noisy edges, with accumulated errors wrapped to [−π, π).

### Assumptions and limits

- Made-up data, no model calls, nothing learned. The twist is a pure change of frame, so the truth is known by construction; real models have no such ground truth and the transport has to be learned (as in the paper).
- 2-D rotations on a circle, with evenly spaced nodes. The paper's fibres are Hilbert spaces (possibly infinite-dimensional), its transports are learned (free orthogonal, circulant or identity) and its theory covers closed manifolds with i.i.d. uniform samples.
- The toy's connection is pure gauge (defined from a global twist function $\theta_i$, so it has zero holonomy around the ring: $\sum t_k = 0$), which is why exact transport does not depend on the path and only the estimation error does. Note that flatness alone does not force path-independence on a circle ($\pi_1(S^1) = \mathbb{Z}$): adding a constant per-hop flux $\Phi/N$ ($\sum t_k = \Phi \not\equiv 0 \pmod{2\pi}$, an Aharonov–Bohm-style flat bundle with non-trivial holonomy) would already make short-arc and long-arc transport disagree at $\varepsilon = 0$ without needing a 2-D curved base — a natural follow-up for the toy.
- Nothing here reproduces any of the paper's experiments, and the toy's numbers say nothing about the paper's results.

## Reproduce

```
python3 test_toy.py     # numpy only; also runs under pytest
python3 toy.py          # prints the default-state numbers the page shows
```

`toy.py` is the same maths as `vibelog/hilbnets/toy.mjs` in the site repo; the test checks the default state against the numbers on the page (angles 2.5°, 76.6°, 4.7° and leftovers 42.0°, 35.2°, 2.1°).

## Sources

- Paper: [arXiv:2605.06395](https://arxiv.org/abs/2605.06395) (v3, Nov 4, 2026). Authors' code: [clabat9/hilbnet](https://github.com/clabat9/hilbnet).
- Project page: [pub.sakana.ai/hilbnets](https://pub.sakana.ai/hilbnets/). Announcement: [Sakana AI on X](https://x.com/SakanaAILabs/status/2128119493897412664).
- Site context: [sciphi.pro/representations](https://sciphi.pro/representations/).
