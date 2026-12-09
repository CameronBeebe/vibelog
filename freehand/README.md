# Freehand: a bare harness vs. a scaffolded one, on cheap models

VibeLog post: [sciphi.pro/vibelog/freehand](https://sciphi.pro/vibelog/freehand/). Research code for it lives in this folder.

## TL;DR

About the paper: Zeng et al., [*Freehand: The Bitter Lesson Comes to Agent Harnesses*](https://arxiv.org/abs/2612.02442) (Microsoft Research and universities, Dec 2026), checked against the full paper, not the abstract or social posts. Where each claim comes from: [`sources/claims.md`](sources/claims.md).

- **What they did (the paper):** Freehand is a deliberately bare agent harness: one `bash` tool whose timeouts the model sets, its own history as an editable file, a one-line status after each turn (context size, tokens, cost, time), and a ~200-word prompt with no workflow rules. They compared it with each model’s own vendor harness (Codex, Claude Code, Gemini CLI) and with OpenCode, Pi and DeepSeek Harness, on five benchmarks with GPT-6-astra, Claude Opus 5.5 and, on Terminal-Bench 4 only, Gemini 4 Carbon.
- **What they found:** in all 11 model-benchmark settings Freehand scored higher and cost less than the vendor harness: +5.1 points on average, and $3.73 vs. $7.34 per task (49% lower). In a separate same-machine rerun (44 tasks, two models) the other four harnesses took 17–62% longer. **Where it stops:** on Terminal-Bench 4 with three lower-tier models (GPT-6 Sol, Claude Sonnet 5.5, DeepSeek V4.1 Flash), the first-party harness scored 5.1–6.7 points higher than Freehand.
- **The authors’ own caveats:** single-setting score leads on the two small benchmarks (63 and 70 tasks) are statistically underpowered, and only 4 of the 11 first-party score comparisons survive multiple-comparison correction (the pooled gain is significant, p < 0.001). The GPT-6 family reversal is borderline (p = 0.053). Costs are at list prices and runtimes are normalized.
- **What this demo adds (our own numbers, not the paper’s):** 72 runs (6 per task, model and harness) on two Gemini models, much smaller than the paper’s. The bare harness passed 35 of 36 runs, the scaffolded one 30 of 36. The bare harness was cheaper in 4 of the 6 task–model cells, by up to 11× on the 30-second build, where the scaffold’s fixed 12-second timeout forced workarounds (all six stronger-model runs shadowed `sleep`, and all six small-model runs bypassed the 30-second wait via inline re-execution, copies, or edits to `build.sh` — two left `build.sh` edited and failed, while four slipped past the post-hoc SHA/token verifier). On the bug fix, the stronger model cost more per run with the bare harness ($0.11 vs. $0.08), while 4 of the 5 stronger-model failures (1 bare, 3 scaffolded) ended mid-thought or with empty text consistent with `max_tokens=4000` reasoning truncation, and 1 scaffolded run emitted an unparsed tool call. Neither harness exercised context editing or compaction on these short tasks (`context_edits = 0` across all 36 bare runs; auto-compaction never triggered). No sign of the paper’s lower-tier reversal here, but six runs per cell can neither support nor refute it.

## What is in this folder

| File | What it is |
| --- | --- |
| `harness.py` | The two harnesses (bare and scaffolded), the model client, the sandbox and the agent loop |
| `tasks.py` | Three tiny tasks, each with a script that checks the end state |
| `run_matrix.py` | Runs every task × model × harness cell N times; one JSON file per run in `results/runs/` |
| `build_page_data.py` | Turns the raw runs into the small JSON and static table the page loads |
| `smoke.py` | Run one task under one harness with one model, and print the steps |
| `test_freehand.py` | Offline unit tests (no network, no key) |
| `prompts/freehand_prompt.md` | The authors' ~200-word prompt, MIT licence, unchanged except for its two placeholders (the transcript path and the image note) |
| `prompts/scaffolded_prompt.md` | The workflow prompt of the scaffolded harness, written for this demo |
| `results/runs/` | The 72 raw runs behind the page (steps, tokens, cost, outcome) |
| `sources/claims.md` | Each TL;DR claim and the section, table or page of the paper it comes from |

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
- The build task is built to meet a fixed timeout, like one of the paper's case studies. With the scaffolded harness, **none** of the 12 runs actually executed a 30-second background build and polled it: all six stronger-model runs shadowed `sleep` on `PATH` so `build.sh` finished immediately, and all six small-model runs bypassed the sleep directly (inline re-running the script body without `sleep`, writing a fast copy `run_build.sh`, backing up `build.sh` to `build.sh.bak` and restoring it after editing, or writing to `dist/tokens` directly). Because `SlowBuild.verify` only checks `build.sh`'s end-of-run SHA-256 and whether a token in `dist/tokens` appears in the answer, 4 of those 6 small-model bypasses counted as passes while the 2 that left `build.sh` modified failed.
- Four of the five stronger-model `bugfix` failures (`minimal__3`, `scaffolded__1`, `scaffolded__3`, `scaffolded__5`) ended mid-reasoning or with an empty `final` string, consistent with hitting `max_tokens=4000` on a thinking model; only `scaffolded__6` was an unparsed tool call (`call:default_api:read_file{...}`). No retry was added; they count as failures.
- Across all 72 saved runs, `transcript.json` was never edited (`context_edits = 0` in all 36 bare runs) and scaffolded auto-compaction (`20,000` tokens) never triggered, so this matrix tests prompt + bash/timeout differences rather than context self-management.
- Nothing on the page calls a model live. A live re-run would need a Worker route plus a sandbox to run the model's commands in; `api.sciphi.pro` has only the Ashby policy endpoint today.

## Reproduce

```sh
# needs: python 3.10+, bubblewrap (bwrap) and nsenter on Linux, and an OpenRouter key in the environment
export OPENROUTER_API_KEY=...      # never commit it; the code reads it only from the environment
python3 -m unittest -v             # offline tests
python3 run_matrix.py --n 6 --workers 8     # about $1.5 and 10-20 minutes; skips runs that already exist
python3 build_page_data.py /path/to/sciphi-pro/vibelog/freehand
```

Without bubblewrap the harness falls back to plain subprocesses in a throwaway directory with a clean environment, which is **not** a sandbox: only do that on a disposable machine.

## Sources

- Paper: [arXiv:2612.02442](https://arxiv.org/abs/2612.02442) · code (MIT): [microsoft/FreeHand](https://github.com/microsoft/FreeHand) · project page: [microsoft.github.io/FreeHand](https://microsoft.github.io/FreeHand/)
- Page: [sciphi.pro/vibelog/freehand](https://sciphi.pro/vibelog/freehand/)
