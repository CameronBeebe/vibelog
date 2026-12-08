# TL;DR claims and where they come from

Checked against the full paper PDF (arXiv:2612.02442v1, 31 pages), not the abstract page or social posts. Page numbers are the PDF's.

| Claim | Where in the paper |
| --- | --- |
| One `bash(command, timeout_s?)` tool, the model sets each timeout | §3 "Single bash primitive (A2)", p. 5 |
| History is an editable file (`transcript.json`) the model can prune | §3 "Direct context self-management and cost feedback (A3)", pp. 5-6 |
| One-line status after each turn: turn index, context size, cumulative tokens and cost, elapsed time | §3, p. 6 |
| ~200-word prompt, no workflows, no runtime reminders | §3 "Descriptive ~200-word prompt (A1)", p. 5; Fig. 2 |
| Five benchmarks (TB4 63 tasks, TB-Science 70, ALE 105, OSWorld 2.1 108, AutomationBench 600); GPT-6-astra, Claude Opus 5.5, Gemini 4 Carbon on TB4 only; 11 settings | §4.1, p. 6 |
| Compared with Codex, Claude Code, Gemini CLI (first-party) plus OpenCode, Pi, DeepSeek Harness | §4.1, p. 6 |
| Highest score and lowest cost in all 11 settings | Abstract; Fig. 1 caption; §4.2, p. 6; Table 2, p. 8 |
| +5.1 points on average vs. first-party; $3.73 vs. $7.34 per task; 49% lower | §4.2, p. 6 (also Intro, p. 3; App. G conclusion 1, p. 28: "+5.1 pp, -49.2% mean cost") |
| Other four harnesses take 17-62% longer (1.17x-1.62x) in a controlled rerun; 44 common tasks, 440 trials, GPT-6-astra and Opus only | Intro p. 3 (cites App. H.2); App. H.2 text and Table 14, p. 30 |
| Lower-tier models on TB4: first-party leads by 5.1-6.7 points (GPT-6 Sol 34.9 vs 29.2; Sonnet 5.5 41.6 vs 34.9; DeepSeek V4.1 Flash 28.9 vs 23.8) | §5.2 "From crutch to cage", p. 10; Fig. 5; Table 7, p. 22 |
| "Lower-tier models still benefit from presets" | §7 Conclusion, p. 14 |
| Small benchmarks (N = 63, 70) underpowered for single-setting leads of 2-6 points | App. G, "Score significance scales predictably", p. 26; conclusion 3 on p. 28 |
| 4 of 11 first-party score comparisons survive 11-test Holm correction (7 of 11 at unadjusted p < 0.05) | App. G, p. 26 |
| Pooled gain vs. first-party significant, p < 0.001 | App. G conclusion 1, p. 28 |
| GPT-6 family reversal borderline (+8.3 pp, p = 0.053) | App. G "Lower-tier models and direct Crutch-to-Cage interaction tests", p. 28 |
| Costs at unified list prices; runtimes normalized across hardware and API drift | §4.1, p. 6; App. H.1, p. 29 |
| Designed to run in isolated containers or VMs | Impact Statement, p. 14 |
| Freehand's prompt is MIT-licensed in the authors' repo and reused here, unchanged apart from its two placeholders | github.com/microsoft/FreeHand `src/freehand/prompt.md`, LICENSE |
