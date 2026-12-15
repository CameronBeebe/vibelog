# VibeLog pipeline

Every proposal from the daily VibeLog scan, with status (proposed, picked, passed, developed) and Cameron's reasons or comments.
Recreated 2026-12-09: the earlier file was missing from the box (likely a box replacement). History below is rebuilt from chat.

## Developed (in sciphi-pro PR #42, Dec 8, 2026)
- Freehand: https://arxiv.org/abs/2612.02442 | harness engineering | live cheap-model demo | developed
- EvalOpt: https://arxiv.org/abs/2612.02431 | evals / LLM-as-judge | toy + replay | developed
- Letting Models Manage Their Own Context: https://arxiv.org/abs/2611.34147 | context management | live demo | developed
- HilbNets: https://arxiv.org/abs/2605.06395 | representations / effective structure | toy model | developed
- Theta model map | weight space | map/explorer | developed

## Review-list items not yet proposed as demos (from Dec 8 chat; review-list file also missing from box)
- P1: Can LLMs Improve Their Own Harness? https://arxiv.org/abs/2610.30499
- P1: Harness Engineering (Wavestone) https://arxiv.org/abs/2609.00006
- P2: HuB-J judge formatting bias, discretized reward models, harness config risks, ControlJEPA; EnvOpt (Nov)

## 2026-12-09
Taste signal: 4 of 6 P1s are harness/context and all 5 developed posts are judges, harness or representations; his Dec 8 note that convergence is a fact about the data distribution (regressions on two halves within a rotation) drove pick 1.
1. Stress-Testing Plato's Key Across Training Corpora: https://arxiv.org/abs/2612.12233 | representations as effective structure (vs Platonic) | toy model (extend /effective Plato's Key toy with corpus-overlap slider) | proposed
2. Best-of-N Selection with Discrete Judges: https://arxiv.org/abs/2612.10757 (code: github.com/sabdaljalil2000/best-of-n-judges) | evals, Jev/judgekit, rubric design | toy model + optional live Jev | proposed
3. HarnessNet: https://arxiv.org/abs/2612.12582 | harness engineering, cybernetics (regulator) | toy model | proposed
Runners-up, not proposed: JudgeFolio 2612.10937; All Strong Chess AIs Are Alike 2612.09309; Where the Tokens Go 2612.11850; FactorRoute 2612.12473.

### Cameron's comment on 2026-12-09 picks
Posts don't have to be one per paper: direct follow-ups or closely related papers (e.g. the Plato's Key theme) can iterate on one VibeLog thread. No pick/pass given yet for the three picks.
- 2026-12-09: Cameron asked about the MIT JAZ paper (recursive agents via Python `invoke`), https://arxiv.org/abs/2609.26891 | harness engineering | not yet developed; candidate for harness thread with Freehand.
- 2026-12-09: Cameron flagged Philipp Schmid's talk (1 bash tool, 574-token system prompt) https://x.com/_philschmid/status/2130539342699667668 | harness thread candidate with Freehand + JAZ

## 2026-12-10
Taste signal: no pick/pass yet on Dec 9 picks; his P1 "Can LLMs Improve Their Own Harness?" plus the harness-thread items he flagged on Dec 9 (JAZ, Philipp Schmid talk) made a recursive-harness cluster pick 1. Hayek's knowledge problem and multi-agent threads drove pick 2. His Dec 8 "fit on two halves of the data" idea drove pick 3.
1. Improving the Improver (Recursive Harness Improvement): https://arxiv.org/abs/2612.14010, with HarnessWorld https://arxiv.org/abs/2612.15249 and SearchEvo https://arxiv.org/abs/2612.15230 | harness engineering, evals-as-gate (extends P1 2610.30499, on review list) | toy model (one harness-RSI thread) | proposed
2. Learning to Share, Not to Reason (Recursive Collective Intelligence): https://arxiv.org/abs/2612.15369 | multi-agent coordination, Hayek's knowledge problem | live cheap-model demo | proposed
3. Finite-Sample Limits of Clone-Invariant Game-Theoretic AI Evaluation: https://arxiv.org/abs/2612.14727 | evals and leaderboards, calibration | map/explorer over Chatbot Arena 55k logs | proposed
Runners-up, not proposed: Coding Agents Can Hide and Restore Facts in Model Weights 2612.15395; Governing AI Agent Swarms via Peer Prediction 2612.14735; Who Said That? coding-agent handoffs 2612.13980; CATCH 2612.15367; CoSTA routing 2612.15189; Weight Space Reasoning 2612.13259; RubricShift 2612.14003.

## 2026-12-10 — Cameron-initiated pick (not from the daily scan)
- Anthropic, "The political economy of multi-agent governance" (Hall, Wang, Zou, McCain, Ganguli; Dec 9, 2026): https://www.anthropic.com/research/multi-agent-governance | code: https://github.com/anthropics/multi-agent-political-economy (Apache-2.0) | thread: https://x.com/ahall_research/status/2130724703157273020 | multi-agent coordination, Hayek's knowledge problem, open adaptive systems, harness mechanics vs rules vs incentives | toy + live cheap-model demo | picked by Cameron (design + prototype drafted in vibelog-repo branch `multi-agent-governance`, not pushed)
- Cameron's wording, verbatim: "we could try a vibelog building on this with e.g. anti-bureaucratic pro-coordination pro-market incentive skills..."
- His reason (his framing): pro-market, anti-bureaucratic, pro-coordination incentive skills as a direct test of the paper's "rules beat incentives" takeaway.
- Added scope from Cameron (relayed Dec 10): check whether Anthropic tried harness-level mechanics (scaffolding around the agents, not prompts); if they skipped them, add a harness-mechanics arm next to the rules and incentives arms.

## 2026-12-11
Taste signal: still no pick/pass on Dec 9–10 scan picks; his one active pick is the Anthropic multi-agent governance VibeLog (pro-market incentives, harness-mechanics arm), and his P1s stay harness/evals-as-gate. A paper that builds directly on TypeSafe Jev drove pick 1; the harness-RSI thread (P1 2610.30499, Dec 10 pick 1) drove pick 2; his governance pick drove pick 3.
1. Typed Plans, Lightweight Judges (Jev as cheap gate for tool-calling agents): https://arxiv.org/abs/2612.17231 | evals/LLM-as-judge, Jev, model routing, harness | live cheap-model/Jev demo | proposed
2. ASSAY: Testing Harness Edits Where the Agent Fails: https://arxiv.org/abs/2612.17171 | harness engineering, evals-as-gate (extends P1 2610.30499; joins harness-RSI thread) | toy model | proposed
3. Collusion Is a Game: LLM Agent Cartels on Day One, Without Being Asked: https://arxiv.org/abs/2612.16607 | multi-agent coordination, markets/Hayek; extends the picked multi-agent governance VibeLog | live cheap-model demo (pricing-game arm) | proposed
Runners-up, not proposed: Personal Agent Market with Verification 2612.15861; HarnessWeaver 2612.16328; Harness/Model Co-Design via Programmable Latent Context 2612.15697; When the Gain Is in the Ruler 2612.16742; Auditing Evidence Use in LLM Judges 2612.15729; Weight Space Misfolding 2612.17230.

## 2026-12-11 — Cameron's preference
- Cameron's wording, verbatim: "lets keep on harness stuff, i've seen many people referencing the freehand paper, so i think i need to prioritize time there. i just haven't seen a coherent explicit argument why harnesses will be obsolete, i think this is partly due to usage of the word... because i just don't see how the harness can be obsoleted so i feel like i'm missing their argument or we are talking past"
- Effect: keep VibeLog on harness topics; prioritize the Freehand paper (2612.02442, already developed) and the "harnesses will be obsolete" discourse. Dec 11 pick 2 (ASSAY 2612.17171) and the earlier harness picks (HarnessNet 2612.12582, HarnessTax 2612.05657) fit this priority; no explicit pick/pass on the Dec 9–11 scan picks. Pick 1 (Jev typed plans) and pick 3 (collusion) are not harness-first.
- Related: his X posts the same morning (10:31 and 10:37 CET) quoting @jack's "the harness only exists to make up for current model gaps": https://x.com/BeebsMemes/status/2131321052236063108 and https://x.com/BeebsMemes/status/2131322466068820421. Saved verbatim in /workspace/notes/harness-obsolescence.md.
- 2026-12-11: **Picked** ASSAY (arXiv:2612.17171) — top harness-research pick from Dec 11 scan; built in sciphi-pro #47 and vibelog #3. Also **picked** JAZ (arXiv:2609.26891) to fold into the Freehand harness thread.

## 2026-12-12
Taste signal: his Dec 11 wording "lets keep on harness stuff" plus the "harnesses will be obsolete" discourse he wants to understand drove picks 1–2 (picks of ASSAY and JAZ confirm the harness priority). His Dec 8 "fit on two halves, within a rotation" idea and the Plato's Key thread drove pick 3. Still no explicit pass on any scan pick.
1. Perdura: The Model Decides, the Runtime Keeps State: https://arxiv.org/abs/2612.05288 (code: github.com/R0k1e/perdura-agent; on HF daily papers) | harness engineering, harness-obsolescence argument | toy model / replay | proposed
2. Sampling or Coordination? Cost-Accuracy Frontiers for Small-Model Agent Workflows: https://arxiv.org/abs/2612.15580 (code+logs: github.com/Abelo9996/sampling-or-coordination) | harness engineering, model routing/cost, multi-agent | map/explorer over released logs (+ optional live cheap-model arm) | proposed
3. TransLatent: A Unified Coordinate Frame for Residual Streams: https://arxiv.org/abs/2612.09098 | representations as effective structure (vs Platonic), weight space; iterates the Plato's Key thread | toy model | proposed
Runners-up, not proposed: ErrorBook-RSI 2612.16674 (harness-RSI thread, extends ASSAY); When the Gate Fails 2612.16477; StackEvolve 2612.16914; Anytime-Valid LLM Evaluation 2612.17256; Learning Curves (cybernetics monograph) 2612.15778.
X context: harness-obsolescence posts https://x.com/i/status/2131431915831881941 and https://x.com/i/status/2131637873845920172

## 2026-12-12 — Cameron-flagged candidate
- The Interplay of Harness Design and Post-Training in LLM Agents (Kim, Choi, Lee, Jun, Kim, Park; Jun/Sep 2026): https://arxiv.org/abs/2606.25447 | harness engineering, post-training under tool-environment shifts (ALFWorld) | candidate (flagged by Cameron, "yes add that to the pipe")

## 2026-12-13
Taste signal: his Dec 11 "lets keep on harness stuff" plus wanting a coherent "harnesses will be obsolete" argument (confirmed by the ASSAY and JAZ picks) drove picks 1–2. Pick 1 is his own P1 review-list item (Wavestone), proposed once as a demo because it is trending on X again (Dec 12). Calibration and the Jev/judgekit lane drove pick 3. Weekend: arXiv has no new listings after the Dec 10 submissions, and HF daily papers was empty.
1. Harness Engineering: Anatomy, Architecture, and Evolution of Coding Agents (Wavestone, source-code study of 11 systems): https://arxiv.org/abs/2609.00006 | harness engineering, harness-obsolescence argument (already P1 on review list) | map/explorer (11 harnesses x 7 parts, plus the 90-line minimum harness) | proposed
2. Intervened partial replay for multi-turn agent trajectory repair: https://arxiv.org/abs/2612.17271 | harness engineering, cybernetics (a regulator acting at the failure point); joins the ASSAY/ErrorBook harness-repair thread | toy model / replay | proposed
3. Under Insufficient Evidence, Decision Models Become Confidently Wrong, and a Decision Sink Fixes It: https://arxiv.org/abs/2612.16699 | calibration, Jev/judgekit judges, model routing | live cheap-model/Jev demo | proposed
Runners-up, not proposed: Thinking is Talking (looped-transformer latent communication) 2612.16395 (code: github.com/llisnotavailable/Thinking-is-Talking); What Makes a Good Rubric Reward? 2612.16829; Reliability Must Be A Protocol-Level Requirement of the Agentic Web 2612.16953; RoMem 2612.17124; an X thread on an "Anthropic Code Mode & Dreaming paper" https://x.com/fomoebka/status/2131905249489334528 (I couldn't find the source paper, so it was left out).

## 2026-12-14
Taste signal: his Dec 11 "lets keep on harness stuff" (confirmed by ASSAY and JAZ picks) drove picks 1–2; pick 1 also challenges the evals-as-gate step in the harness-RSI thread (P1 2610.30499, ASSAY). Model routing and representations-as-effective-structure drove pick 3. Still no explicit pass on any scan pick. Monday arXiv listing (Thu/Fri submissions); HF daily papers had no matches.
1. Illusion of Progress: How a Single Bit of Feedback Can Overfit a Fixed Benchmark: https://arxiv.org/abs/2612.18423 | evals-as-gate, harness-RSI (challenges ASSAY / Recursive Harness Improvement gates), calibration | toy model (in-browser one-bit hill-climb on random labels) | proposed
2. HarnessKG: Evolving Hypergraph Memory for LLM Context Engineering: https://arxiv.org/abs/2612.19018 | harness engineering, context management, harness-obsolescence argument (memory transfers to a second frozen model) | toy model + live cheap-model transfer arm | proposed
3. Routers Route Routers: Your MoE's Internal Router Is Secretly an External LLM Router: https://arxiv.org/abs/2612.18311 | model routing, representations as effective structure | map/explorer over MoE expert-activation patterns | proposed
Runners-up, not proposed: How Much Delegation State Must LM Agents Carry Across CLI and MCP Calls? 2612.18401; ColorGUI model-harness co-evolution 2612.18323; Label-Free Corrections for Embedding Routers and Decision Models 2612.17661; Logits Don't Lie (calibration) 2612.18000; When Should Agents Build Reusable Tools? 2612.17463; When Local Progress Misleads 2612.17897.

## 2026-12-14 — Cameron-flagged pick (via X)
- **Picked** MiniMax Code: Harness Engineering for Agent Efficiency (MiniMax, arXiv:2612.13801, v1 Dec 8): https://arxiv.org/abs/2612.13801 | surfaced by Cameron from alphaXiv on X (https://x.com/askalphaxiv/status/2132479643408322990) | harness engineering; fits his harness-is-the-product view | Cameron said "yes" to adding it to the Freehand harness thread, like JAZ. Added as the thread's second update (sciphi-pro 58def77, vibelog ab6c1e6).

- 2026-12-14 21:09 CET, Cameron flagged (interest, not yet picked): Scaler 1, a rank-32 LoRA on Inkling-2-Mini for "Weight-Space Programming", where a model inspects a neural net and writes Python directly against its weights (252 held-out tasks, solves 112 -> 151). https://x.com/HassamAbdulGani/status/2132316546626408677. Cameron: "we should be thinking about this stuff too and how to leverage/experiment". Ties: harness-vs-weights view, effective representations (regressions within a rotation).

- 2026-12-14 21:09 CET, Cameron PICKED for VibeLog candidate list: NVIDIA cuOpt agent skill (coding agent turns an optimization problem into a reusable algorithm; production-planning optimality gap 86.2% -> 0.67%). https://x.com/NVIDIAAI/status/2132536467008504119. Angle: agent + skill + solver (harness) producing the result, not the model alone; toy planning problem with shrinking optimality gap. Note: cuOpt needs NVIDIA GPU or NVIDIA hosted service, not Cloudflare Workers.

- 2026-12-14 21:12 CET, Cameron PICKED Scaler 1 weight-space programming (https://x.com/HassamAbdulGani/status/2132316546626408677) as HIGH priority, "start cooking on". Angle: harness vs weights; tie to his two-regressions-within-a-rotation illustration.

## 2026-12-15
Taste signal: his Dec 14 HIGH-priority pick of Scaler 1 weight-space programming ("start cooking on") drove pick 1, which is the open toolkit for exactly that task. The Jev / System One and calibrated-judge lane (P2s Discretizing Reward Models and HuB-J; JAZ pick) drove picks 2–3. Still no explicit pass on any scan pick. Tuesday arXiv RSS was empty; used the arXiv API for Dec 13–14 submissions (partial: the first 212 results only). HF/X were not scanned in depth.
1. Weight-Space Programming Needs a Standard Library (wsp_toolkit; code github.com/Exorust/wsp-toolkit): https://arxiv.org/abs/2612.22773 | harness vs weights, weight space, effective representations; extends the Scaler 1 pick | toy model (tiny in-browser MLP: raw edit vs static primitives such as dead-neuron pruning and steering, with a preflight check) | proposed
2. AS1Bench: Evaluating System-One Decisions Across the Agent Lifecycle (Tencent; dataset huggingface.co/datasets/tencent/AS1Bench): https://arxiv.org/abs/2612.22634 | Jev / System One decisions, evals, model routing | live cheap-model/Jev demo | proposed
3. Rubric-as-a-Variable: Rubric Design Properties and LLM-Judge Reliability (code and data github.com/Chao1208/rubric-as-a-variable): https://arxiv.org/abs/2612.22475 | LLM-as-judge, calibration, Jev/judgekit rubrics | live Jev demo (rewrite operators vs paraphrase flip rate) | proposed
Runners-up, not proposed: PS-Harness prompt-scientist harness 2612.22663; Evaluating RSI for Agent Token Efficiency 2612.22689; Context-compression evidence-retention benchmark 2612.22551; Calibration battery dissolves judge-label DPO dynamics 2612.22409; Consensus Without Verification (multi-agent debate) 2612.20577.
