# Claims and where they come from

## Freehand (arXiv:2612.02442), checked against v2

Checked against the full paper PDF, **v2 (9 Dec 2026, 34 PDF pages)**, not the abstract page or social posts; the original post was checked against v1 (1 Dec 2026, 31 pages). Page numbers are v2's PDF pages. Table numbers shifted by one from v1 in the appendices (a new Table 5 was inserted).

### v1 → v2 check (Dec 11, 2026)

v2 re-prices costs, and that changes the headline cost number. What we found by diffing the two PDFs:

| Item | v1 | v2 | Where in v2 |
| --- | --- | --- | --- |
| Mean cost reduction vs. first-party harnesses | 49% | **45%** | Abstract; Intro p. 3; §4.2 p. 6; §5.1 p. 7; App. G conclusion 1 p. 29 ("−45.4% mean cost") |
| Mean per-task cost, Freehand vs. first-party | $3.73 vs. $7.34 | **$3.89 vs. $7.14** | §4.2 p. 6 |
| Range across settings | −30% to −74% | **−30% to −71%** (and "47% across the ten Astra and Opus settings") | §4.2 p. 6 |
| Score gain vs. first-party | +5.1 points | +5.1 points (unchanged) | Abstract; §4.2 p. 6 |
| Other harnesses take longer (controlled rerun) | 17–62%, 44 tasks | 17–62%, 44 tasks (unchanged) | Abstract; App. H.2 p. 31 |
| Lower-tier models on TB4 | first-party +5.1 to +6.7 points | unchanged | §5.2 p. 10; Fig. 5 |
| 4 of 11 first-party score comparisons survive 11-test Holm; 7 of 11 at unadjusted p < 0.05 | same | unchanged | App. G p. 27 |
| GPT-6 family reversal p = 0.053 | same | unchanged | App. G p. 29 |

The page and README were updated to the v2 cost numbers. Everything else we quoted is unchanged between versions. (Per-setting Pi/OpenCode/DeepSeek cost numbers also moved; we do not quote them.)

### Freehand claims

| Claim | Where in the paper (v2) |
| --- | --- |
| One `bash(command, timeout_s?)` tool, the model sets each timeout | §3 "Single bash primitive (A2)", p. 5 |
| History is an editable file (`transcript.json`) the model can prune | §3 "Direct context self-management and cost feedback (A3)", pp. 5-6 |
| One-line status after each turn: turn index, context size, cumulative tokens and cost, elapsed time | §3, p. 6 |
| ~200-word prompt, no workflows, no runtime reminders | §3 "Descriptive ~200-word prompt (A1)", p. 5; Fig. 2, p. 2 |
| Five benchmarks (TB4 63 tasks, TB-Science 70, ALE 105, OSWorld 2.1 108, AutomationBench 600); GPT-6-astra, Claude Opus 5.5, Gemini 4 Carbon on TB4 only; 11 settings | §4.1, p. 6 |
| Compared with Codex, Claude Code, Gemini CLI (first-party) plus OpenCode, Pi, DeepSeek Harness | §4.1, p. 6 |
| Highest score and lowest cost in all 11 settings | Abstract; Fig. 1 caption; §4.2, p. 6; Table 2, p. 8 |
| +5.1 points on average vs. first-party; $3.89 vs. $7.14 per task; 45% lower | §4.2, p. 6 (also Intro, p. 3; §5.1, p. 7; App. G conclusion 1, p. 29: "+5.1 pp, −45.4% mean cost") |
| Other four harnesses take 17-62% longer (1.17x-1.62x) in a controlled rerun; 44 common tasks, 440 trials, GPT-6-astra and Opus only | Intro p. 3 (cites App. H.2); App. H.2 text, p. 31, and Tables 15-16, p. 32 |
| Lower-tier models on TB4: first-party leads by 5.1-6.7 points (GPT-6 Sol 34.9 vs 29.2; Sonnet 5.5 41.6 vs 34.9; DeepSeek V4.1 Flash 28.9 vs 23.8) | §5.2 "From crutch to cage", p. 10; Fig. 5; Table 8, p. 23 |
| "Lower-tier models still benefit from presets" | §7 Conclusion, p. 14 |
| Small benchmarks (N = 63, 70) underpowered for single-setting leads of 2-6 points | App. G, "Score significance scales predictably", p. 27; conclusion 3, p. 29 |
| 4 of 11 first-party score comparisons survive 11-test Holm correction (7 of 11 at unadjusted p < 0.05) | App. G, p. 27 |
| Pooled gain vs. first-party significant, p < 0.001 | App. G conclusion 1, p. 29 |
| GPT-6 family reversal borderline (+8.3 pp, p = 0.053) | App. G "Lower-tier models and direct Crutch-to-Cage interaction tests", p. 29 |
| Costs at unified list prices; runtimes normalized across hardware and API drift | §4.1, p. 6; App. H.1, p. 30 |
| Designed to run in isolated containers or VMs; "permissions, sandboxing, and total budgets limit what an agent may do, not how it should solve the task" | Intro p. 3; Impact Statement, p. 14 |
| Future work: letting models decide how to divide work among sub-agents and how to spend explicit budgets | §7, p. 14 |
| Freehand's prompt is MIT-licensed in the authors' repo and reused here, unchanged apart from its two placeholders | github.com/microsoft/FreeHand `src/freehand/prompt.md`, LICENSE |

## JAZ update (arXiv:2609.26891, v3)

Paper: Zhening Li, Joshua Liu, Mateja Vukelic, Nicole Shen, Supriya Lall, Amitayush Thakur, Alex Zhang, Omar Khattab, Jonathan Light, Armando Solar-Lezama (MIT CSAIL; one author independent), *Harness as a Language: A Minimalist Agent Framework With Maximal Expressivity*. First submitted 22 Sep 2026; checked against **v3 (26 Nov 2026, 42 PDF pages)**, the full text including the appendices. It is a workshop paper (NeurIPS 2026 workshop "Managing Agents that Manage Agents: Workshop on Responsible Use of Meta-Agents"), not a main-conference paper. Code: github.com/jaz-lang/jaz; evaluations: github.com/jaz-lang/jaz-evals (both exist; we did not run them). Page numbers are the PDF's.

| Claim | Where in the paper |
| --- | --- |
| JAZ has one LLM primitive, `invoke`; hooks "apply constraints and perform monitoring" | Abstract, p. 1 |
| `invoke` is a function whose body the model writes at call time, from named inputs; "treats all inputs the same and makes no distinction between prompts, tools, and regular inputs" | §2.1, p. 3; Fig. 1 and Fig. 2 |
| Two defining properties: (1) the model writes code that can call `invoke` recursively (sub-invokes, "recursive subagents are the default"); (2) every input and the REPL history (`__history__`) are variables in the REPL | Abstract; §2.2, pp. 3-4 |
| A closed agent loop is tail-recursive `invoke`; in practice the harness appends the tail call automatically with tail-call optimisation | §2.2, p. 3 |
| Compared with CodeAct+subagents (RLMs): the difference is that the prompt and history are variables, not only text shown to the model | §2.2, p. 4; §4, pp. 5-6 |
| Dynamic scoping: `with scope(web_search=web_search): invoke(...)` gives the tool to the top agent and all sub-invokes | §3, p. 4 |
| Hooks: observability (loggers, tracing), resumability, resource control (`BudgetPool`, `IterationLimit`, `RecursionLimit`, `BudgetForcing`, `ContextWindowWarning`), validation (`ReturnType`, `ValidateReturn`, `ValidateREPLCode`). A scoped `BudgetPool(max_cost=5)` is shared by all sub-invokes; `ReturnType(float)` passed to a call is local | §3, pp. 4-5 |
| Tail-recursive delegation: when the context nears full, `return invoke(..., prev_history=__history__, prev_progress_summary=..., next_steps=...)` passes the whole history by reference. The experiments trigger it with `ContextWindowWarning` at **70%** of the window | §4.1, p. 6; App. C.2.2, p. 18 |
| Plain compaction is the special case of passing only a summary | §4.1, p. 6 |
| StuLife: 1284 tasks, 939 graded, 207 "far recall" (more than 50 tasks earlier); GPT-5.4 nano (high); 6-run means | §4.1, p. 6; Table 1, p. 7 |
| StuLife far-recall pass rate: JAZ invoke **72.5 ± 1.3%** vs. CodeAct+subagents (JAZ implementation) 38.5 ± 4.7%, Letta/MemGPT 61.5 ± 1.1% (less search) and 66.6 ± 1.2% (more search); costs $15.6 vs. $13.8, $45.1 and $93.8 per run. The intro rounds these to 73%, 39%, 62-67% and "0.2-0.3x the latter's cost" | Table 1, p. 7; Intro, p. 2 |
| StuLife, all graded tasks: pass 74.1 ± 0.6% (JAZ) vs. 63.3 ± 2.0% (CodeAct+subagents), 71.0 ± 0.3% and 72.8 ± 0.2% (Letta) | Table 1, p. 7 |
| Worked example, task #1244: JAZ invoke solved it in 5 of 6 runs, CodeAct+subagents 0 of 12, Letta/MemGPT 4 of 12; in a representative JAZ run the agent was at recursion depth 66 after 65 tail-recursive delegations and found the lecture by searching `prev_history` | §4.1 "Analysis", pp. 6-7 |
| Why CodeAct+subagents fails there: without the prompt as a variable, each agent has to copy its instructions into the subagent, and "after multiple delegations, both instructions were lost or heavily degraded" | §4.1 "Analysis", p. 7 |
| Self-improvement on AppWorld (test-challenge, 417 tasks, seed-42 order): solver GPT-5.4 nano, meta-agent GPT-5.4; TGC **74.2 ± 2.1%** (JAZ invoke, $20.9) vs. CodeAct+subagents 71.1 ± 1.3% ($21.6), ACE 69.9 ± 1.4% ($30.6, train on 10%) and 74.9 ± 0.9% ($116.1, train on all), CodeAct per-task 67.5 ± 1.0% | Table 2, p. 8; §4.2, p. 8 |
| In the AppWorld runs, JAZ and CodeAct+subagents were capped at recursion depth 2 | §4.2, p. 8 |
| "Prompt-only": the only tools are the benchmark's own; no loop-external logic that modifies the loop (truncating history, injecting variables). Monitoring is allowed: budget control, step limits, recursion limits, completion guards, context-window warnings | App. C.1, p. 18 |
| The experiments use a return guard (`ValidateReturn`) to keep the agent working if it stops before all tasks are attempted | §4, p. 6 |
| Letta needed modifications (tasks delivered as user messages; most prompts looped forever; results reported for one working prompt plus an empty-prompt run with a forced move-on) | App. C.2.2, p. 19 |
| smolagents CodeAct+subagents underperformed the authors' own reimplementation, partly through defects the authors name; the comparisons use the JAZ reimplementation | §4, p. 6; App. C.2.2, p. 19 |
| Conclusion: instead of harness engineering, the "bitter-lesson pilled" approach may be to train a model within a minimal yet maximally expressive loop; hedged with "may" | §6, p. 10 |
| Responsible-use statement: do not use a meta-agent to optimise for misaligned behaviour. The paper does not describe how the REPL is isolated | p. 11 |
| One model family (GPT-5.4 nano; GPT-5.4 as the AppWorld meta-agent), two benchmarks, 6 runs per cell | Tables 1-2, pp. 7-8 |

What the paper does **not** show (our reading, not the authors'): any comparison with a bare bash loop like Freehand; any result where the recursion limit or budget bit; or whether the gains hold for other models.

## The toy (`jaz_toy.py`)

Everything it prints is its own expected-value arithmetic, not a measurement and not the paper's. Inputs taken from the papers: squeeze/delegate at 70% of the window (JAZ App. C.2.2); depth +1 per tail-recursive delegation (JAZ §4.1 "Analysis", depth 66 after 65 delegations); host keeps budgets/permissions/sandboxing (Freehand p. 3, p. 14). Made-up assumptions, all on sliders: 1k tokens per turn, a 100k window, a 70% chance a summary or prune keeps the fact, an 80% chance a JAZ agent thinks to search its history (the paper has one data point: 5 of 6 runs on task #1244).

## MiniMax Code update (arXiv:2612.13801, v1, Dec 8, 2026)

Checked against the arXiv v1 PDF (53 pages; printed page numbers match PDF pages). Page = printed page.

| Claim | Where |
| --- | --- |
| Title *MiniMax Code: Harness Engineering for Agent Efficiency*; harnesses "often dismissed as thin wrappers around a model" | Title; abstract, p. 1 |
| Same M4 checkpoint across eight harnesses on 230 tasks: Claude Code, oh-my-pi, MiniMax Code, OpenCode, Codex, DeepSeek Harness, pi, Hermes Agent; each on its native defaults | §6.5, p. 37; Table 15, p. 37 |
| Scores: 58.18, 57.64, 57.59, 56.96, 56.90, 56.87, 54.19, 53.89 (%). Raw tokens per task (M): 48.23, 23.82, 20.68, 25.70, 21.31, 24.01, 17.35, 23.62. Weighted τ per task (M): 11.16, 6.14, 5.01, 6.04, 5.03, 6.03, 4.21, 5.62 | Table 15, p. 37 |
| Top six within 1.31 pt (56.87%–58.18%); tokens up to 2.3× (20.68M vs. 48.23M), 2.8× across all eight | §1, p. 3 |
| MiniMax Code vs. Claude Code: ΔQ −0.59 pt [−3.65, +2.46]; 57.1% fewer raw tokens; τ −55.1% (5.01M vs. 11.16M). No harness scores higher on fewer tokens | §6.5, p. 37; abstract, p. 1 |
| pi uses 16.1% fewer raw tokens but trails by 3.40 pt [−0.45, +7.46] | §6.5, p. 37 |
| τ weights cached input at αc = 0.2 and output at αo = 4 | §2.2, Eq. 3; Table 15 caption, p. 37 |
| Repeated context bill: L_j = S + D_j + H_j + u_j; sum ≈ N(S + D̄ + ū) + g·N(N−1)/2 | §2.2, Eq. 5, p. 7 |
| 162 MCP tools (32 servers) occupy 46,168 estimated tokens per request | §1.1, p. 3; §3.1, p. 11 |
| Tool Search defers extension tools past 27.5k tokens or 64 tools; ~2.0k-token catalog; tool_search (BM25), mcp_invoke | §3.2, pp. 12–13; Fig. 9, p. 13 |
| Tool Search, 162 tools, M4: input 1,016k → 545k; cost −43.8% [−64.3, −25.8]; pass +4.5 pt [−0.5, +10.5]; requests 13.3 → 16.8; call errors 0.13 → 0.26 per session | Table 3, p. 14; §3.2, p. 13 |
| Prefix freeze: byte-identical prefixes after a tool change 0% → 100% across 54 paired sessions; uncached input −95.9%; skills catalog frozen per window | §3.2, p. 13; §3.4, p. 15; Table 5, p. 16 |
| PTC: tokens per run −23% (internal coding, 150 tasks; score 49.1 → 51.1) and −44% (GDPval, 63 tasks; score 81.9 → 80.2, −1.7 pt); GDPval reported as a cost-saving quality trade-off | §3.3, p. 15; Table 4, p. 15 |
| Compaction at 0.6 L_max with retrieval: main-request cost 0.74× default; score unchanged; retrieval off drops score 0.65 → 0.47 (adapted BEAM, M3.1-Flash) | §3.5; Table 6, p. 18 |
| Browser programs −40% tokens on WebArena Verified, computer use −51% on OSWorld 2.1, at higher scores | §9, p. 41 |
| Cross-model: Tool Search G_tok 2.02 (M3.1-Flash), 1.85 (DeepSeek-V4.1-Flash-1017), 1.87 (M4); window freeze model-independent; argument repair 3.15% → 0.46% on M3.1-Flash, absorbed on newer models | §6.4, Table 14, p. 36 |
| Coordinator "Bunny"; converted attention ratios 0.352×, 0.803×, 0.600× (K = 3) and 0.316×, 0.667×, 0.509× (K = 5) vs. matched single-session arms; no sign reversal across 45 settings | §4.1, p. 22; §4.3, pp. 26–27; Table 26, p. 52; §9, p. 41 |
| M4 coordinator + Flash workers: price-weighted cost −55% to −77% on 111 tasks, point estimates without formal equivalence | §9, p. 41; §4.4, p. 27 |
| Deferred MCP 285 → 12 tokens per tool; break-even reuse rate ~23× lower; leverage layer observational | §9, p. 41; §8.2, p. 40 |
| Limitations: only Tool Search suite and 79-task release gate pre-specified ε; eight-harness snapshot is a single run on native defaults including retries; development overlap on WebArena Verified/OSWorld; verifier-accepted tasks as value proxy; list-price scenario | §8.2, pp. 39–40 |
| Runtime open source under MIT; builds on MIT pi (pi-mono) | abstract; §1.1, p. 4; §1.3, p. 4 |

What the paper does **not** show (our reading, not the authors'): any citation of Freehand or JAZ; any independent rerun of the eight-harness comparison; human-timed attention.
