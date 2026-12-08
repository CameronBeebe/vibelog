# VibeLog

Research code behind the posts at [sciphi.pro/vibelog](https://sciphi.pro/vibelog/): quick experiments, like interactive Jupyter notebooks, but better in certain ways. Rough on purpose; the good ones get promoted up.

VibeLog aims to be a useful source of attention prioritization for [The SciPhi Initiative](https://sciphi.pro): each post gives an accurate, plain-language TL;DR of a paper's actual results (what was done, what was found, where it stops working), plus something interactive, so you can decide whether the paper deserves your time.

It is not a neutral digest. The selection and framing are deliberately steered by The SciPhi Initiative's research context and interests (evals and LLM judges, calibration, harnesses, representations, cybernetics, open adaptive systems): recent research seen through those categories. The TL;DRs report what the papers actually found; the interactive parts and the follow-up questions are where the SciPhi perspective comes in.

AI research is moving faster than anyone can read, and VibeLog is an open way of using AI to try to stay on top of it. VibeLog is agent-driven: AI agents scan new research, draft the TL;DRs, and build the demos, steered and curated by Cameron Beebe. Each TL;DR is checked against the paper itself, but treat posts as rough, and go to the paper for anything that matters.

Each folder is one post: the scripts that fetch data, run models, and precompute results, plus a README that opens with the same TL;DR, then the method, sources, and how to reproduce. The interactive pages themselves are served from sciphi.pro.

Posts follow a few patterns:

- **Toy models** that replicate a paper's core idea at small scale.
- **Live demos** with cheap models or LLM judges.
- **Maps and explorers** over public data, embeddings, or weights.

From [The SciPhi Initiative](https://sciphi.pro).
