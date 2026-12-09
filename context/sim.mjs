// Toy model of harness-driven vs model-driven context management.
// Reference implementation: the sciphi.pro page vibelog/context/ loads this same file.
// No model calls, no randomness: the task trace and every rule are fixed, so runs are reproducible.

export const TASK_TOKENS = 500; // instructions + question, always kept (paper: "initial instructions ... kept verbatim")
export const KEEP_RECENT = 10;   // harness keeps the 10 most recent events verbatim (paper, §3)
export const HARNESS_TRIGGER = 0.8;  // harness compacts at 80% of the budget (paper, §3)
export const MODEL_TRIGGER = 0.85;   // model is told to consider compacting at 85% (paper, §3)
export const NOISE = 120;            // toy: tokens of an event kept in a "summary of the gist" (no facts)
export const NOTE = 40;              // toy: tokens of a fact note written by the model-driven policy

// kind: 'noise' = nothing useful; 'gist' = routine progress; 'fact' = carries one needed fact.
// relevance: how relevant the event looks to the model (toy: given, not estimated by a real model).
export const EVENTS = [
  { id: 1,  label: 'Searches the document index',          tokens: 600, kind: 'noise' },
  { id: 2,  label: 'Reads FY2019 receipts table',          tokens: 1200, kind: 'fact', fact: 'F1' },
  { id: 3,  label: 'Reads methodology notes',              tokens: 1000, kind: 'noise' },
  { id: 4,  label: 'Search returns the wrong agency',      tokens: 800, kind: 'noise' },
  { id: 5,  label: 'Reads the FY2020–21 commentary',       tokens: 1000, kind: 'gist'  },
  { id: 6,  label: 'Reads FY2023 receipts table',          tokens: 1200, kind: 'fact', fact: 'F2' },
  { id: 7,  label: 'Tool error log',                       tokens: 400, kind: 'noise' },
  { id: 8,  label: 'Reads the agency breakdown',           tokens: 1400, kind: 'fact', fact: 'F3' },
  { id: 9,  label: 'Repeats an earlier search',            tokens: 800, kind: 'noise' },
  { id: 10, label: 'Reads notes on definitions',           tokens: 600, kind: 'gist'  },
  { id: 11, label: 'Reads the revised agency breakdown',   tokens: 1200, kind: 'fact', fact: 'F4' },
  { id: 12, label: 'Opens a long appendix',                tokens: 1600, kind: 'noise' },
  { id: 13, label: 'Runs a cross-check calculation',       tokens: 600, kind: 'fact', fact: 'F5' },
  { id: 14, label: 'Lists citations',                      tokens: 600, kind: 'noise' },
  { id: 15, label: 'Rereads the appendix',                 tokens: 1000, kind: 'noise' },
  { id: 16, label: 'Reads the reconciliation note',        tokens: 800, kind: 'fact', fact: 'F6' },
  { id: 17, label: 'Repeats the citation search',          tokens: 600, kind: 'noise' },
  { id: 18, label: 'Checks the answer format',             tokens: 400, kind: 'gist'  },
].map((e) => ({ ...e, relevance: e.kind === 'fact' ? 0.9 : e.kind === 'gist' ? 0.3 : 0.05 }));

export const FACTS = EVENTS.filter((e) => e.fact).map((e) => e.fact);
const byId = new Map(EVENTS.map((e) => [e.id, e]));

// A context item is either an event (state: verbatim | gist | note) or the harness summary block.
function size(item) {
  if (item.kind === 'block') return item.tokens;
  if (item.state === 'verbatim') return item.tokens;
  if (item.state === 'note') return NOTE;
  return NOISE;
}

export function used(ctx) {
  return TASK_TOKENS + ctx.reduce((s, it) => s + size(it), 0);
}

// Tokens before a given index (after the task prompt).
function before(ctx, index) {
  return TASK_TOKENS + ctx.slice(0, index).reduce((s, it) => s + size(it), 0);
}

// Facts reachable from a context item.
function itemFacts(item, policy) {
  if (item.kind === 'block') return [];           // harness summary: gist only, facts lost
  if (item.state === 'verbatim') return item.fact ? [item.fact] : [];
  if (item.state === 'note') return item.fact ? [item.fact] : [];
  if (item.state === 'gist') return [];            // gist summary drops the fact
  return [];
}

// KV accounting for one edit that replaces the context span [from, to) with `replacement` tokens.
// prefix caching: everything from the first changed token to the end is recomputed
// (the replacement plus the unchanged suffix after it; Figure 12 in the paper).
// suffix KV reuse: only the replacement is recomputed; the unchanged suffix is reused.
function editCost(ctxBefore, from, removedTokens, replacement) {
  const suffix = used(ctxBefore) - before(ctxBefore, from) - removedTokens;
  return { prefixCache: replacement + suffix, suffixReuse: replacement };
}

// One turn = the model reads the new event and answers or calls a tool, which produces the next event.
// Prefill per turn, with prefix caching and no edits: the tokens that were added since the last turn.
// With an edit, prefix caching must also recompute from the edit to the end; suffix KV reuse only
// recomputes the replacement text. `turnAdded` is the pre-turn growth (the appended event).
function harnessStep(ctx, budget, stats) {
  let guard = 0;
  while (used(ctx) >= HARNESS_TRIGGER * budget && guard++ < 20) {
    const eventIdx = ctx.map((it, i) => (it.kind === 'event' ? i : -1)).filter((i) => i >= 0);
    const firstKept = eventIdx.length > KEEP_RECENT ? eventIdx[eventIdx.length - KEEP_RECENT] : eventIdx.length ? eventIdx[0] : ctx.length;
    const removableEvents = ctx.slice(0, firstKept).some((it) => it.kind === 'event');
    if (firstKept > 0 && removableEvents) {
      // Summarize everything before the 10 most recent events (paper, §3 and Figure 1, top).
      // The edit sits right after the task prompt, so nearly all of the kept context is "suffix".
      const removed = ctx.slice(0, firstKept);
      const removedTokens = removed.reduce((s, it) => s + size(it), 0);
      // Toy: the harness summary is 5% of what it replaces, at least a short gist (NOISE tokens).
      // An earlier harness summary inside the range is folded in, not counted twice.
      const summaryTokens = Math.min(removedTokens, Math.max(NOISE, Math.round(removedTokens * 0.05)));
      if (summaryTokens < removedTokens) {
        const cost = editCost(ctx, 0, removedTokens, summaryTokens);
        stats.editPrefix += cost.prefixCache;
        stats.editSuffix += cost.suffixReuse;
        stats.edits += 1;
        for (const it of removed) if (it.fact) stats.lost.add(it.fact);
        ctx.splice(0, firstKept, { kind: 'block', tokens: summaryTokens });
        continue;
      }
    }
    if (used(ctx) <= budget) break;
    // Hard limit (paper, §3): over the budget, the fallback removes the oldest items until back
    // within budget. All drops in this step happen before the next model forward pass, so prefix
    // caching recomputes the surviving suffix once for the batch (rather than once per dropped item).
    let droppedTokens = 0;
    let droppedCount = 0;
    const totalBefore = used(ctx);
    while (droppedCount < ctx.length && totalBefore - droppedTokens > budget) {
      const it = ctx[droppedCount];
      droppedTokens += size(it);
      droppedCount += 1;
    }
    const cost = editCost(ctx, 0, droppedTokens, 0);
    stats.editPrefix += cost.prefixCache;
    stats.editSuffix += cost.suffixReuse;
    stats.edits += 1;
    for (const it of ctx.splice(0, droppedCount)) if (it.fact) stats.lost.add(it.fact);
  }
}

function modelStep(ctx, budget, stats) {
  let guard = 0;
  while (used(ctx) >= MODEL_TRIGGER * budget && guard++ < 60) {
    // The model sees how full the context is (paper: a live context-usage indicator) and picks
    // what to compact by relevance (toy: relevance is given per event, not estimated by a model).
    // 1) Summarize the least relevant event that carries no needed fact: noise first, then gist.
    const low = ctx
      .map((it, i) => ({ it, i }))
      .filter(({ it }) => it.kind === 'event' && it.state === 'verbatim' && it.eventKind !== 'fact' && it.tokens > NOISE)
      .sort((a, b) => a.it.relevance - b.it.relevance || a.i - b.i);
    if (low.length) {
      const { it, i } = low[0];
      const cost = editCost(ctx, i, it.tokens, NOISE);
      stats.editPrefix += cost.prefixCache;
      stats.editSuffix += cost.suffixReuse;
      stats.edits += 1;
      ctx[i] = { ...it, state: 'gist' };
      continue;
    }
    // 2) Only fact-bearing events are left verbatim. Collapse the earliest one into a short fact
    //    note that keeps the fact; the original goes to the archive (paper: collapse + retrieve by tag).
    const factIdx = ctx.findIndex((it) => it.kind === 'event' && it.state === 'verbatim' && it.tokens > NOTE);
    if (factIdx >= 0) {
      const it = ctx[factIdx];
      const cost = editCost(ctx, factIdx, it.tokens, NOTE);
      stats.editPrefix += cost.prefixCache;
      stats.editSuffix += cost.suffixReuse;
      stats.edits += 1;
      if (it.fact) stats.archived.add(it.fact);
      ctx[factIdx] = { ...it, state: 'note' };
      continue;
    }
    break;
  }
  // Hard limit (paper, §3): every item this policy can shrink is compacted in the loop above, so
  // used(ctx) > budget only happens when the budget is smaller than the compacted minimum (2,180 tokens).
  if (used(ctx) > budget) stats.failed = true; // paper: after three failures the run counts as wrong
}

// Run one policy on the trace for a given token budget, stopping after `steps` events.
// Returns the final context, fact statuses, and prefill accounting:
//   prefill.prefixCache  tokens prefilled with standard prefix caching (new tokens + recompute after edits)
//   prefill.suffixReuse  tokens prefilled with suffix KV reuse (new tokens + the replacement text only)
export function simulate(budget, policy, steps = EVENTS.length) {
  const ctx = [];
  const stats = { editPrefix: 0, editSuffix: 0, edits: 0, lost: new Set(), archived: new Set(), failed: false };
  const timeline = [];
  let appended = TASK_TOKENS; // the first request carries the task prompt
  for (let s = 0; s < steps; s++) {
    const e = EVENTS[s];
    ctx.push({ kind: 'event', id: e.id, tokens: e.tokens, eventKind: e.kind, fact: e.fact, relevance: e.relevance, state: 'verbatim', label: e.label });
    appended += e.tokens;
    if (policy === 'harness') harnessStep(ctx, budget, stats);
    else modelStep(ctx, budget, stats);
    timeline.push({ step: s + 1, used: used(ctx), items: snapshot(ctx) });
  }
  const live = new Set();
  for (const it of ctx) for (const f of itemFacts(it, policy)) live.add(f);
  const archived = new Set([...stats.archived].filter((f) => !live.has(f)));
  const facts = FACTS.map((f) => ({
    fact: f,
    status: live.has(f) ? 'in context' : archived.has(f) ? 'archived' : 'lost',
  }));
  const inContext = facts.filter((f) => f.status === 'in context').length;
  const reachable = facts.filter((f) => f.status !== 'lost').length;
  const prefixCache = appended + stats.editPrefix;
  const suffixReuse = appended + stats.editSuffix;
  return {
    policy,
    budget,
    steps,
    used: used(ctx),
    items: snapshot(ctx),
    facts,
    inContext,
    reachable,
    answerInContext: inContext === FACTS.length && !stats.failed,
    answerReachable: reachable === FACTS.length && !stats.failed,
    failed: stats.failed,
    edits: stats.edits,
    appended,
    prefill: { prefixCache, suffixReuse },
    timeline,
  };
}

function snapshot(ctx) {
  return ctx.map((it) =>
    it.kind === 'block'
      ? { kind: 'block', tokens: it.tokens, label: 'Harness summary' }
      : { kind: 'event', id: it.id, tokens: size(it), fullTokens: it.tokens, state: it.state, eventKind: it.eventKind, fact: it.fact, label: it.label },
  );
}
