# Whose definition of alignment counts?

Two judges read the same 1,571 papers. Both found that alignment papers more often studied changes to model parameters than external supervision at runtime. They disagreed about the size of the gap, even on the 525 papers both included.

[Interactive VibeLog](https://sciphi.pro/vibelog/alignment/) · [Research article](https://sciphi.pro/alignment/) · [Pinned study](https://github.com/CameronBeebe/alignment/blob/82ac8c28f7de288c33fedfbce35da8c27f9a55e1/studies/intervention-map/EXPANSION.md)

## What changes in the experiment

Choose who decides whether a paper studies AI behavior alignment and describes its own work that way. Each model's two focus ratings stay fixed. The default lets each judge choose its own eligible set. Switch to Jev, Qwen or their intersection to compare the two judges on identical papers. The two outcomes overlap. The bars use the same zero to 100 percent scale.

The sample deliberately includes extra papers with narrow phrases such as *AI alignment*. Within each wording group, population estimates give every paper the number of remaining submissions divided by the number sampled. The “Count each paper once” view describes only the sampled papers.

## Reproduce

Run `python3 build.py` from this folder. Python’s standard library is sufficient. The script downloads the [pinned table](https://github.com/CameronBeebe/alignment/blob/82ac8c28f7de288c33fedfbce35da8c27f9a55e1/studies/intervention-map/results/alignment-word-expansion/study.csv), checks its SHA-256 and unique IDs, computes all scenarios, verifies headline values, and writes `views.json`. Use `python3 build.py --csv /path/to/study.csv` offline. The website serves the generated file beside the interactive post.

These are alternative calculations on real judgments. Their spread measures sensitivity to scope and coding, and cannot establish the true labels. The preselected test used the broader wording stratum alone. See the linked study for uncertainty and exclusions.
