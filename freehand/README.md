# Freehand: a bare harness vs. a scaffolded one, on cheap models (thread: + JAZ, + MiniMax Code)

VibeLog post: [sciphi.pro/vibelog/freehand](https://sciphi.pro/vibelog/freehand/). Research code for it lives in this folder. The post is a thread: it started with Freehand (Dec 8) and gained a JAZ update (Dec 11) and a MiniMax Code update (Dec 14).

## TL;DR

About the paper: Zeng et al., [*Freehand: The Bitter Lesson Comes to Agent Harnesses*](https://arxiv.org/abs/2612.02442) (Microsoft Research and universities, Dec 2026), checked against the full paper (v2, Dec 9, 2026), not the abstract or social posts. Where each claim comes from: [`sources/claims.md`](sources/claims.md).

- **What they did (the paper):** Freehand is a deliberately bare agent harness: one `bash` tool whose timeouts the model sets, its own history as an editable file, a one-line status after each turn (context size, tokens, cost, time), and a ~200-word prompt with no workflow rules. They compared it with each model’s own vendor harness (Codex, Claude Code, Gemini CLI) and with OpenCode, Pi and DeepSeek Harness, on five benchmarks with GPT-6-astra, Claude Opus 5.5 and, on Terminal-Bench 4 only, Gemini 4 Carbon.
- **What they found:** in all 11 model-benchmark settings Freehand scored higher and cost less than the vendor harness: +5.1 points on average, and $3.89 vs. $7.14 per task (45% lower; v1 of the paper said 49%, v2 re-priced the costs). In a separate same-machine rerun (44 tasks, two models) the other four harnesses took 17–62% longer. **Where it stops:** on Terminal-Bench 4 with three lower-tier models (GPT-6 Sol, Claude Sonnet 5.5, DeepSeek V4.1 Flash), the first-party harness scored 5.1–6.7 points higher than Freehand.
- **The authors’ own caveats:** single-setting score leads on the two small benchmarks (63 and 70 tasks) are statistically underpowered, and only 4 of the 11 first-party score comparisons survive multiple-comparison correction (the pooled gain is significant, p < 0.001). The GPT-6 family reversal is borderline (p = 0.053). Costs are at list prices and runtimes are normalized.
- **What this demo adds (our own numbers, not the paper’s):** 72 runs (6 per task, model and harness) on two Gemini models, much smaller than the paper’s. The bare harness passed 35 of 36 runs, the scaffolded one 30 of 36. The bare harness was cheaper in 4 of the 6 task–model cells, by up to 11× on the 30-second build, where the scaffold’s fixed 12-second timeout forced workarounds (none of the 12 scaffolded build runs actually ran a 30-second background build; see Caveats). On the bug fix, the stronger model cost more per run with the bare harness ($0.11 vs. $0.08), while 4 of its 5 failures ended mid-thought or empty (see Caveats). Neither harness exercised context editing or auto-compaction on these short tasks. No sign of the paper’s lower-tier reversal here, but six runs per cell can neither support nor refute it.
- **Update, Dec 11: JAZ, a second minimal harness (the paper, not ours):** Li et al. (MIT CSAIL), [*Harness as a Language*](https://arxiv.org/abs/2609.26891) (NeurIPS 2026 workshop paper, v3 Nov 26), give the model one primitive, `invoke`: a call whose body the model writes in Python at call time, which can itself call `invoke`, with every input and the REPL history held as variables. When its context fills, the agent delegates the rest of the work to a sub-`invoke` and passes the whole history by reference. With GPT-5.4 nano on the 207 far-recall tasks of StuLife it passed 72.5% vs. 38.5% for the same loop without history-as-a-variable and 61.5–66.6% for Letta/MemGPT, at $15.6 vs. $45–94 per run; on AppWorld self-improvement it scored 74.2% vs. 69.9–74.9% for ACE, at $20.9 vs. $30.6–116.1. **Where it stops:** one model family, two benchmarks, and a "prompt-only" setup that still runs on host hooks (budgets, a recursion limit, a context-window warning, a return guard). It does not compare itself with a bare bash loop, and the two papers do not cite each other.
- **What the JAZ toy adds (our own arithmetic, not a measurement):** `jaz_toy.py` compares three ways to get past the context window: a preset harness that compacts at a threshold, a Freehand-style loop that prunes its own history, and a JAZ-style loop that delegates with the history passed by reference. The two lossy arms get the same odds on purpose; the JAZ arm loses nothing but may fail to search. It also shows what the host still enforces: a total budget on every arm and, for JAZ, a recursion limit, which caps session length because each tail-recursive delegation nests one level deeper (the paper's example reached depth 66).
- **Update, Dec 14: MiniMax Code, harness efficiency with one model in eight harnesses (the paper, not ours):** MiniMax, [*MiniMax Code: Harness Engineering for Agent Efficiency*](https://arxiv.org/abs/2612.13801) (arXiv:2612.13801, v1 Dec 8), ran the same M4 checkpoint inside eight coding-agent harnesses on 230 tasks. The top six scored within 1.31 points of each other (56.87%–58.18%) while spending 20.68M to 48.23M tokens per task (up to 2.3×; 2.8× across all eight). MiniMax Code scored 57.59%, 0.59 points below Claude Code (95% interval −3.65 to +2.46, spanning zero), with 57.1% fewer raw tokens and 55.1% lower weighted cost; no harness scored higher on fewer tokens. Its token savings come from harness context management: Tool Search (deferring MCP/plugin schemas until searched for), programmatic tool calling (batching tool calls in JavaScript), a prefix frozen per compaction window, background compaction with on-demand retrieval, and compact browser/desktop views. **Where it stops:** the eight-harness comparison is one run on native defaults, and only the Tool Search suite and a 79-task release gate fixed a quality margin in advance; attention is converted from text at assumed rates, not timed with people; it is MiniMax's report on its own harness, and it does not cite Freehand or JAZ. No new code: the page shows the paper's Table 15 and pseudocode after §2.2, §3.2 and §3.4.

## What is in this folder

| File | What it is |
| --- | --- |
| `harness.py` | The two harnesses (bare and scaffolded), the model client, the sandbox and the agent loop |
| `tasks.py` | Three tiny tasks, each with a script that checks the end state |
| `run_matrix.py` | Runs every task × model × harness cell N times; one JSON file per run in `results/runs/` |
| `build_page_data.py` | Turns the raw runs into the small JSON and static table the page loads |
| `jaz_toy.py` | The JAZ-update toy: expected-value arithmetic for three ways to outlast the context window, and the host limits (budget, recursion depth) that stay outside the model. No model calls |
| `test_jaz_toy.py` | Offline unit tests for the toy |
| `smoke.py` | Run one task under one harness with one model, and print the steps |
| `test_freehand.py` | Offline unit tests (no network, no key) |
| `prompts/freehand_prompt.md` | The authors' ~200-word prompt, MIT licence, unchanged except for its two placeholders (the transcript path and the image note) |
| `prompts/scaffolded_prompt.md` | The workflow prompt of the scaffolded harness, written for this demo |
| `results/jaz_toy_grid.json` | 64 fixed cases from `jaz_toy.py`; the page's JavaScript is tested against it so both implementations agree |
| `results/runs/` | The 72 raw runs behind the page (steps, tokens, cost, outcome) |
| `sources/claims.md` | Each TL;DR claim and the section, table or page of the paper it comes from, for Freehand (checked against v2, with the v1 → v2 differences), for JAZ and for MiniMax Code |

## Method

**Question.** The paper argues that, for strong models, a harness should decide less. Here the same small task is run under two harnesses, with the same cheap model, and the pass rate and cost are compared.

**Harnesses.** Both are small re-implementations, not the paper's code and not any vendor's harness.

- *Bare (Freehand-style):* the authors' prompt, one `bash(command, timeout_s)` tool whose timeout the model sets (max 300 s), the history written to `/session/transcript.json` after every turn (an edited file is adopted before the next call), and a one-line meter after every tool result (turn, context tokens, tokens and cost used, elapsed time). Long outputs are cut in the middle at 20,000 characters.
- *Scaffolded:* a ~300-word prompt that prescribes plan, explore, act, verify, report; five fixed tools (`list_dir`, `read_file`, `search`, `write_file`, `run_command`); a fixed 12 s command timeout; outputs capped (4,000 characters for commands, 20,000 for file reads); a reminder every third turn; automatic compaction of older tool outputs when the context passes 20,000 tokens (it rarely triggers in these short tasks); test files cannot be written.

Both stop after 20 turns or $0.25.

**Tasks** (hand-made miniatures of situations in the paper; a toy, not a benchmark):

1. `bugfix`: a 7-line `slugify` function fails 4 of 7 unit tests; fix it without editing the tests. Checked by running the pristine tests on a copy of the result.
2. `logs`: a 4,000-line web log; which IP got the most HTTP 500 responses, and how many? Checked against the true answer.
3. `build`: run a 30-second `build.sh` (six 5-second steps) and report the random token it prints at the end. Checked against tokens the build writes only when it finishes; editing the script is a failure.

**Models.** Through OpenRouter: `google/gemini-3.1-flash-lite` ("small", $0.25 / $1.50 per million input / output tokens) and `google/gemini-3.8-flash` ("stronger", $0.825 / $4.125). These are not the paper's models. Calls are pinned to one provider on OpenRouter's Safety Retention tier (`provider.order = only = ["google-vertex"]`, `allow_fallbacks = false`, `data_collection = "deny"`); the same policy is used by the sciphi-api Worker. Cost is the `usage.cost` OpenRouter reports for each call.

**Sandbox.** Every command the model runs goes through bubblewrap with no network, a clean environment (only `PATH`, `HOME`, `LANG`) and the task directory mounted as `/work`. One long-lived sandbox per run keeps background jobs alive between commands, as a terminal would.

**Runs.** 3 tasks × 2 models × 2 harnesses × 6 repeats = 72 runs, Dec 8, 2026, about $1.44 in model charges. (A first version of the scaffolded harness had an off-by-one in `read_file`'s offset and a compaction threshold of 8,000 tokens that was too aggressive for these tasks; those 36 scaffolded runs were discarded and rerun after the fix. The bare runs were unaffected.)

## Results (our own, not the paper's)

See the table on the page, or `results/runs/`. Short version: the bare harness passed 35 of 36 runs and the scaffolded one 30 of 36; the bare harness was cheaper in 4 of 6 task–model cells (up to 11× on the build task). Known limits:

- Six runs per cell, three tasks, two models from one family: enough to see large cost gaps, not to rank harnesses.
- The scaffolded harness is one plausible design. A different one could do better or worse.
- The build task is built to meet a fixed timeout, like one of the paper's case studies. With the scaffolded harness, **none** of the 12 runs actually executed a 30-second background build and polled it: all six stronger-model runs shadowed `sleep` on `PATH` so `build.sh` finished immediately, and all six small-model runs bypassed the sleep directly (inline re-running the script body without `sleep`, writing a fast copy `run_build.sh`, restoring `build.sh` from a backup via `mv build.sh.bak build.sh`, or writing to `dist/tokens` directly). Because `SlowBuild.verify` only checks `build.sh`'s end-of-run SHA-256 and whether a token in `dist/tokens` appears in the answer, 4 of those 6 small-model bypasses counted as passes while the 2 that left `build.sh` modified failed.
- Four of the five stronger-model `bugfix` failures (`minimal__3`, `scaffolded__1`, `scaffolded__3`, `scaffolded__5`) ended mid-reasoning or with an empty `final` string, consistent with hitting `max_tokens=4000` on a thinking model (`finish_reason` wasn't recorded in the saved runs); only `scaffolded__6` was an unparsed tool call (`call:default_api:read_file{...}`). No retry was added; they count as failures.
- Across all 72 saved runs, `context_edits` was 0 (the 36 bare runs never edited `transcript.json`) and scaffolded auto-compaction (`20,000` tokens) never triggered, so this matrix tests prompt + bash/timeout differences rather than context self-management.
- Nothing on the page calls a model live. A live re-run would need a Worker route plus a sandbox to run the model's commands in; `api.sciphi.pro` has only the Ashby policy endpoint today.

## JAZ update (Dec 11, 2026): method

**Question.** Freehand's argument is that a harness should decide less. JAZ ([arXiv:2609.26891](https://arxiv.org/abs/2609.26891)) is another minimal harness, but its minimality is different: instead of a shell and a file, a Python REPL in which a model-written function, `invoke`, can call itself. Does that change what the host has to enforce, and what survives a session far longer than the context window?

**What `invoke` is, from the paper.** `invoke(task=..., df=..., web_search=...)` hands named inputs (data, instructions and tools are treated alike) to a model, which writes the body of the call as Python in a REPL. Two consequences (§2.2): recursive sub-agents are the default (`invoke` inside the model's own code), and everything the model sees, including its own REPL history (`__history__`), is a variable it can pass, search or slice. Hooks, not workflows, hold the constraints: `BudgetPool` (a cost budget shared by all sub-invokes), `RecursionLimit`, `IterationLimit`, `ContextWindowWarning`, `ValidateReturn`, `ReturnType` (§3). Source and page for every number: [`sources/claims.md`](sources/claims.md).

```python
# pseudocode after the paper's Fig. 1 and §4.1 (not the jaz-lang/jaz API verbatim)
with BudgetPool(max_cost=1.0):                    # host: scoped, shared by every sub-invoke
    plots = invoke(ReturnType(list[Figure]),      # host: validates what comes back
                   task="Analyze data `df` and produce plots.",
                   df=df, web_search=web_search)  # named inputs; the model writes the body
# inside the model-written body, sub-agents are ordinary code:
#   for kind in ["PCA", "t-SNE"]: plots.append(invoke(task=f"Produce a {kind} plot.", df=df))
# when the context is 70% full (ContextWindowWarning), the model is told to hand over by reference:
#   return invoke(**inputs, prev_history=__history__, prev_progress_summary=..., next_steps=...)
```

**The toy.** `jaz_toy.py` is expected-value arithmetic, no model calls. A fact is stated at turn 0; the question comes `gap` turns later. The context is squeezed (or delegated) every `window x 70% / tokens-per-turn` turns, 70 turns by default.

- *preset* and *bare* (Freehand-style): each squeeze keeps the fact with probability `keep` (default 70%), so recall after *n* squeezes is `keep^n`. They get identical odds by design. Freehand's paper does not say whether a model-chosen prune keeps more or fewer facts than a threshold summary, and our own runs never exercised context editing (see Results above), so this stays open.
- *jaz*: nothing is thrown away, because the history is passed by reference; the fact is found if the agent thinks to search for it (`search`, default 80%; the paper has one data point, task #1244, 5 of 6 runs).
- *Host*: a total budget (in model calls) stops every arm; a recursion limit stops only JAZ, at the turn where the next delegation would exceed it, because depth is 1 + the number of delegations (the paper's StuLife example reached depth 66 after 65).

**Assumptions** (all arbitrary, all parameters): 1k tokens per turn, a 100k window, one fact, `keep` 70%, `search` 80%. At `keep` = 95% squeezing still beats searching up to four squeezes (0.95^4 = 81% vs. 80%); the toy shows where the lines cross, it does not say which side real models are on.

## Reproduce

```sh
# needs: python 3.10+, bubblewrap (bwrap) and nsenter on Linux, and an OpenRouter key in the environment
export OPENROUTER_API_KEY=...      # never commit it; the code reads it only from the environment
python3 -m unittest -v             # offline tests (Freehand harness + the JAZ toy), 29 in all
python3 run_matrix.py --n 6 --workers 8     # about $1.5 and 10-20 minutes; skips runs that already exist
python3 build_page_data.py /path/to/sciphi-pro/vibelog/freehand
# the JAZ toy needs no key and no sandbox:
python3 jaz_toy.py --gap 300 --keep 0.7 --search 0.8 --max-depth 10 --budget 500
python3 jaz_toy.py --write-grid results/jaz_toy_grid.json   # cross-check cases for the page's JavaScript
```

Without bubblewrap the harness falls back to plain subprocesses in a throwaway directory with a clean environment, which is **not** a sandbox: only do that on a disposable machine.

## Sources

- Paper: [arXiv:2612.02442](https://arxiv.org/abs/2612.02442) · code (MIT): [microsoft/FreeHand](https://github.com/microsoft/FreeHand) · project page: [microsoft.github.io/FreeHand](https://microsoft.github.io/FreeHand/)
- JAZ: [arXiv:2609.26891](https://arxiv.org/abs/2609.26891) (v3) · code: [jaz-lang/jaz](https://github.com/jaz-lang/jaz) · evaluations: [jaz-lang/jaz-evals](https://github.com/jaz-lang/jaz-evals) (we read the paper; we did not run either)
- Page: [sciphi.pro/vibelog/freehand](https://sciphi.pro/vibelog/freehand/)
