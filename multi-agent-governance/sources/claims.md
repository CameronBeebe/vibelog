# Claim-to-source table (draft)

Source: Hall, Wang, Zou, McCain, Ganguli, "The political economy of multi-agent governance", Anthropic, Dec 9, 2026 — https://www.anthropic.com/research/multi-agent-governance. Appendices A–D: https://assets.claude.com/370ca1b8e459f5a9ad719f95eaca28eddcc0edfd.pdf. Code (Apache-2.0): https://github.com/anthropics/multi-agent-political-economy. Models in the paper: Claude Haiku 5.5, Sonnet 5.5, Opus 5.5.
This is an Anthropic research blog post with appendices and code, not a peer-reviewed paper. Numbers below are the post's; none are from the X thread alone.

| Claim | Where |
| --- | --- |
| Five collective failures studied; four seen internally (no clear free-riding case) | Table "Five classic collective failures"; "Free riding" section |
| Internal agents hit a shared hourly GitHub rate limit in 23 of 24 hours on one day; the limit was used up for 31% of that day | "Tragedy of the commons", para 2 (Figure 1) |
| Commons setup: 50 agents, 200 requests/hour, 8 hours, 8 PR reads + 2 urgent merges per agent per hour; read-only copy is stale 20% of the time | "Tragedy of the commons" table (Setting, Information) |
| Opus 5.5 control: 20% of urgent fixes merged in 10 min, 33% of reviews correct | Same section, text under Sample; Appendix Table A1 |
| Clear rules (unenforced written instruction): Opus 5.5 100% merges / 80% reviews, matching the baseline script; all three models from ~20% to 99%+ on urgent fixes | Same section, "Clear rules"; Table A1 |
| Authors: the rule probably worked partly because they already knew the optimal policy ("nobody would know the optimal policy ahead of time" in real cases) | Same section, after "Clear rules" |
| Individual quotas (4/hour): Opus 5.5 81% merges / 41% reviews | "Property rights"; Table A1 |
| Agent messaging: Opus 5.5 81% / 61%; Sonnet 5.5 and Haiku 5.5 improved by much less (24% merges) | "Self-governance"; Table A1 |
| $1.00 per request: Opus 5.5 20% / 36%; authors' guess: agents "lacked information about what the money meant to their teams" | "Imposing costs"; Table A1 |
| Peer-sanction flag: 0 flags in 12 runs | Table A2 footnote row |
| Agents introduced a new rule in >1 in 5 external Claude Code sessions with subagents but deleted one in ~1 in 100 | "Rule proliferation" (Anthropic Insights, 50,000 sessions, Oct 12–25, 2026; footnotes 1–2) |
| Rule experiment: 5 agents, food pantry, 20 days, 3 starting rules, 9 actions/day; conditions control / costly to make (3 actions) / cap (8 entries, 250 words) / review body / sunset (one week) | "Rule proliferation" table |
| Cap, sunset and especially costly-to-make cut rule counts for Sonnet 5.5 and Opus 5.5; review body failed; "only mixed evidence" that fewer rules ran the pantry better | Same section, text under Figure 5 (counts are in a figure only, not in text or appendix) |
| Coordination: 8 assistants, one irreversible request; control exactly-once Sonnet 5.5 20%, Opus 5.5 87%, Haiku 5.5 0%; conventions took Sonnet 5.5 to ≥92% | "Coordination failures"; Appendix Table B1 |
| First-claim, claimant silent: 0% for both the plain convention and the tool-built "assigned" tag; tag with a timeout, 100% for Sonnet 5.5 and Opus 5.5, 3% for Haiku 5.5 (the timeout version is reported only with the tool) | Appendix Table B3 |
| Assigned owner, owner away: under 1% done by turn 4 | "Coordination failures" "Assigned owner"; Table B3 |
| Information cascades: shared board made Opus 5.5 herd (92% wrong over positions 5–30 vs 32% control); quotes-only 67% | Appendix Table C1 |
| Free riding hard to elicit; naming whose turn it is gave exactly one volunteer in 100% of teams of 8 (Sonnet 5.5) | "Free riding"; Table D3 |
| Conclusion: prescriptive fixes carried over best; money/peer-sanction fixes "seemed to carry over less well, although our tests of them were more limited" | "Conclusion" |
| "We found that targeted, prescriptive directions to agents worked best, whereas incentive-based interventions, such as money and peer sanctions, often fell flat." | Intro, para 3 |
| "This method likely succeeded in part because we already knew which rules to give the agents" | "Tragedy of the commons", after "Clear rules" |
| Enforced limit of 1 live read every 30 minutes: Sonnet 5.5 100% / 73%, Opus 5.5 100% / 50%; half of requests reserved for merges: Sonnet 5.5 99% / 54%, Opus 5.5 99% / 44% | Appendix Table A2 |
| Reserve and gap are "enforced by the company's gateway" | code: `tragedy_of_the_commons/worlds/apilimit_texts.py` (comment above `REVIEWS_RESERVE_REFUSED`) |
| Costly, cap and sunset are carried out by the rulebook tool ("cap, keeper and costly refuse writes of their own"; sunset entries expire unless renewed). The post does not call them enforced; the cost and sunset also tell agents the rule in the prompt | code: `rule_proliferation/worlds/pantry.py`; post's "Rule proliferation" table |
| Review body "failed to control proliferation, and even led to increases in some cases" | "Rule proliferation", text under Figure 5 |
| Sequential wake-up: no request done twice, "Sonnet 5.5 left 8% undone" | "Coordination failures"; Table B1 (296 of 320 = 93%) |
| "We suspect that the first-turn results would be worse in teams of mixed models" | "Coordination failures", after Figure 7 |
| "we tested only Claude" | "Free riding", last paragraph |
| "it seems we need to keep thinking about human-imposed interventions" | "Rule proliferation", text under Figure 5 |
| Not tried (our reading of the post, appendix and code): rewards for deleting rules, tradable quotas, mixed-model teams, memory pruning, an orchestrator | absence in the post, Appendices A–D and the repo's condition lists |
