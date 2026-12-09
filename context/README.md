# context: who manages the context, harness or model?

Research code behind the VibeLog post [sciphi.pro/vibelog/context](https://sciphi.pro/vibelog/context/): a browser toy model of NVIDIA’s *Letting Models Manage Their Own Context: Where We Stand* ([arXiv:2611.34147](https://arxiv.org/abs/2611.34147)). The page runs this same simulation in the browser (`sim.mjs` is copied into the page folder). No model is called, and nothing is random.

## TL;DR of the paper

- **What they did.** In NVIDIA’s open-source harness NOOA, models got a context API to decide for themselves when and what to compact. This was compared with the usual setup, where the harness summarizes the history once the window fills, on OfficeQA Pro v2 (document research) and MLE-bench Lite, at context budgets from 8K to 512K tokens.
- **What they found.** On OfficeQA Pro v2 at a 32K budget, GPT-6.1 Sol’s score went from 21% (harness-driven) to 56% (model-driven). At a 32K budget, Kimi K3’s model-driven runs used 41% fewer cumulative input tokens while scoring 43% vs. 41%. A prototype that reuses the KV cache of unchanged text after an edit cut prefill compute by 4–15% per request compared with standard prefix caching, with no measurable change in task accuracy.
- **Where it stops working.** The gains differ by model: DeepSeek V4 Pro improves less, and Opus 5.5 edits its context in only 4% of tasks. They are strongest at tight budgets and shrink as the budget grows, and on MLE-bench Lite the effect is much smaller and limited to the tightest budgets. Without the instruction to wait until 85% usage, Kimi and DeepSeek compact early, and at budgets of 128K and above those variants score about 8 points below the harness baseline.
- **The paper’s caveats.** The benchmarks are small (90 questions, 22 competitions), and shrinking the budget only approximates longer tasks. The KV-reuse prototype was tested with one open model in one serving engine and measured prefill compute, not latency or cost.

Where each point comes from in the paper:

| TL;DR claim | Source in the paper |
|---|---|
| Context API in NOOA; harness summarizes when the window fills | Abstract; §1 Introduction; §2 |
| OfficeQA Pro v2 and MLE-bench Lite; budgets 8K–512K | §3 Experimental Setup |
| GPT-6.1 Sol, OfficeQA Pro v2, 32K: 21% → 56% | Abstract; §1 (takeaways); §4, Figure 3 |
| Kimi K3, 32K: 41% fewer cumulative input tokens, 43% vs. 41% | Abstract; §6 Context Anxiety, Figure 9 |
| Suffix KV reuse: 4–15% less prefill per request, no measurable accuracy change | §7, Figure 13 |
| DeepSeek improves less; Opus rarely uses the API; Opus 4% of tasks | §4; §5, Figure 5 |
| Strongest at tight budgets, shrink as budget grows; MLE-bench Lite smaller | §4, Figures 3 and 4 |
| Early compaction without the 85% instruction; ~8 points below harness at ≥128K | §6, Figure 8 |
| Small benchmarks; simulated context pressure; one open model for KV reuse; prefill not latency | §8 Limitations |

## The toy

An agent works through a fixed trace of 18 tool outputs from a made-up document-research task (16,300 tokens including a 500-token task prompt). Six of the events each carry one needed fact (F1–F6); the answer needs all six. The rest are routine progress or low relevance (repeated searches, appendices, logs). The visitor picks a token budget (4K–20K) and a step (0–18) and sees two policies side by side:

- **Harness-driven** (paper §3, Figure 1 top): at 80% of the budget, the harness summarizes everything before the 10 most recent events into one short summary placed right after the task prompt. If the context is still over the budget, the oldest events are removed (the paper’s fallback).
- **Model-driven** (paper §3, Figure 1 bottom): the model has the context API and a usage indicator, and is told to consider compacting from 85%. It summarizes its least relevant events first (low-relevance, then routine) into 120-token gists. Only if that is not enough does it collapse a fact-bearing event into a 40-token fact note that keeps the fact; the original goes to an archive, as with NOOA’s `collapse` and retrieval by tag.

Readouts: which of the six facts are still in context, whether the answer is reachable, and tokens prefilled over the run with standard prefix caching vs. with suffix KV reuse.

### Assumptions (all toy choices unless marked “paper”)

1. The trace, event sizes and relevance labels are made up. Relevance is given to the toy’s model exactly, turning compaction into oracle selection; real models have to estimate it, and the paper shows they differ a lot in how they compact. (Our reading: in NOOA this looks like a cybernetic regulation problem — estimating under uncertainty which past observations still carry requisite variety for future disturbances, with the paper’s "context anxiety" reading as premature variety destruction.)
2. The harness summary is 5% of what it replaces, at least 120 tokens, and keeps **no** facts (a deliberately blunt “blind summary”). Real summaries keep some.
3. Gist summaries of single events are 120 tokens and keep no facts. Fact notes are 40 tokens and keep the fact.
4. Thresholds 80% (harness) and 85% (model), “keep the 10 most recent events”, and the oldest-first fallback: paper §3.
5. Prefill accounting: every new tool output (and the first task prompt) is prefilled once under both caching schemes. After an edit, standard prefix caching recomputes from the first changed token to the end of the context, i.e. the replacement plus the unchanged suffix (paper Figure 12); suffix KV reuse recomputes only the replacement. Positions are treated simply: any edit is assumed to move later tokens.
6. Edits are counted one event at a time for the model-driven policy, so it makes more, smaller edits than a model that collapses a range in one call. For the harness, consecutive hard-limit drops within one turn are batched into 1 edit, while a turn that runs a summary and then also hits the hard-limit drop still counts as 2 edits.

### Known toy quirks

- Because the harness always keeps the 10 newest events, a larger budget can delay its one compaction until late in the task, when older facts are no longer among the newest 10. The harness’s kept facts therefore do not always rise with the budget (5 of 6 at 15K, 3 of 6 at 20K).
- At budgets of 9K and below (including the 8K default), 11 verbatim events (the minimum before the harness summarizes) always exceed the budget, so the harness never triggers summarization before the 10 newest events — every edit is a hard-limit oldest-first drop (`replacement = 0`, so suffix KV reuse adds 0 tokens on top of the 16,300 appended tokens).
- The toy’s prefill savings from suffix KV reuse (often 30–80%) are much larger than the paper’s 4–15%. The toy counts a small trace with many front-of-context edits, and treats the whole suffix as reusable. Do not compare the two.

## Files

| File | What |
|---|---|
| `sim.mjs` | The simulation: trace, both policies, fact status, prefill accounting. ES module, no dependencies. |
| `run.mjs` | Command-line runner: budget sweep table and step-by-step timelines. |
| `sim.test.mjs` | Tests (`node --test sim.test.mjs`). |

## Run

```sh
node run.mjs                          # sweep of budgets, both policies
node run.mjs --budget 8000 --timeline # one budget, step by step
node --test sim.test.mjs
```

Example (toy numbers):

```
budget  policy   facts F1..F6          in ctx  edits  prefill prefix-cache  prefill suffix-reuse  saved
8K      harness  LOST LOST LOST in  in  in  3/6     7      64500                 16300                 74.7%
8K      model    in  in  in  in  in  in  6/6     12     53780                 17580                 67.3%
```

## Sources

- Devoto, A., Vem, A., Safavi, T., Kariyappa, S., Tseng, Y.-H., Furgale, P., Silveira Cabral, R. *Letting Models Manage Their Own Context: Where We Stand.* NVIDIA Technical Report, arXiv:2611.34147, Nov 2026. https://arxiv.org/abs/2611.34147
- Dev notes: https://nvidia-nemo.github.io/Applied-Research/dev-notes/posts/2026-11-23-model-driven-context-management/
- NOOA harness: https://github.com/NVIDIA-NeMo/labs-OO-Agents

The toy uses no data or code from NVIDIA; it only follows the policies described in the paper.
