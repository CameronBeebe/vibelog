# AI in Science: tips for automating the VibeLog pipeline

Source: Codreanu, Imas, Mateos-Garcia et al., *AI in Science: Early Insights, v2*, Google / Google DeepMind / MIT FutureTech, released 15 Dec 2026.
PDF: https://ai.google/static/documents/AIinScience2.0.pdf (page numbers are PDF pages). Found via Alex Imas's post https://x.com/alexolegimas/status/2132862616380825996.

## What the report finds about using agents and tools

- **Division of labour.** At fine-grained task level, LLMs, agents and specialized tools do different jobs. Specialized tools lean toward prediction, classification, generation and detection; agents lean toward formulation, evaluation, analysis, verification, reviewing and auditing (pp. 19, 22).
- **Orchestration is emerging.** Over 10% of agent trajectories mention specialized tools (p. 1). The report sketches the near-future scientist as one who directs an agent that "plans the experiment, calling the right model for each step, checking outputs against each other" (p. 43).
- **Agents already do verification.** Verification is 12.1% of agent tasks, mostly data audits, software testing and methodological review. It reaches 18.5% in computer science (p. 28, footnote 45 on p. 44).
- **Verification is the new bottleneck.** About 50% of surveyed scientists spend more than a quarter of the time AI saves on auditing and verifying AI output. Auditing outputs for errors or hallucinations is the largest verification cost for 45% of AI users (p. 35). Unnoticed errors are the top concern (48%, p. 35).
- **Workflows differ in iteration.** Computational development and statistical analysis workflows run 20–30% longer task sequences and 60–80% more loops than average (p. 30).
- **Automated classification gets less accurate deeper in a taxonomy.** Held-out agent trajectories: exact task match 67.2% at level 1, falling to 24.4% at level 4 (p. 56). Most errors are overlaps between neighbouring categories (p. 54). The pipeline summarizes each trajectory, extracts an ordered task list, then classifies it (p. 56).
- **Candidate matches need an audit pass.** A two-stage tool-mention detector produced 53,706 candidate matches; a Gemini audit removed 2,104 false positives (3.9%) (p. 57).
- **Scientists' top ask** is better benchmarks and auditing tools (over 45%, p. 38).

## Ideas for the VibeLog paper-to-interactive-page pipeline

1. **Split the pipeline by tool type.** Use the LLM for scanning, TL;DR and drafting. Use deterministic code for extraction, chunking, counts and checks, the way specialized tools handle prediction while agents handle evaluation (pp. 19, 22).
2. **Add a verification stage run by an agent, with a fixed checklist.** Check every TL;DR claim and number against the paper text, and every demo against its stated behaviour. Agents already spend about 12% of their tasks on data audits, testing and review (p. 28). Verification is where time is lost (p. 35).
3. **Let a cheap first pass over-generate, then audit it.** For corpus indexing and claim extraction, collect candidates broadly, then have a model audit each one, as the report's detector did before removing 3.9% false positives (p. 57).
4. **Evaluate classifiers at the right granularity.** For page-hint or task labels, score coarse labels separately from fine ones, and expect accuracy to drop with depth (67% → 24%, p. 56). Use synthetic validation sets with positive and negative controls, as the report did (pp. 54, 56).
5. **Budget for loops.** Build and eval steps for demos are iterative: computational workflows loop 60–80% more than average (p. 30). Make the build → check → fix loop automatic, with a cap on rounds.
6. **Keep Cameron as the judge.** The report expects the human role to shift to "choosing the question, assessing the outputs and deciding next steps" (p. 43). The pipeline should end with a short review packet: claims, sources, demo and eval results, rather than publishing on its own.
