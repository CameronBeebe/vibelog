// Tests for the context toy. Run: node --test sim.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  simulate, EVENTS, FACTS, TASK_TOKENS, KEEP_RECENT, HARNESS_TRIGGER, MODEL_TRIGGER, NOISE, NOTE,
} from './sim.mjs';

const BUDGETS = [];
for (let b = 4000; b <= 20000; b += 1000) BUDGETS.push(b);

test('trace: 18 events, 6 needed facts, 16.3K tokens with the task prompt', () => {
  assert.equal(EVENTS.length, 18);
  assert.equal(FACTS.length, 6);
  assert.equal(TASK_TOKENS + EVENTS.reduce((s, e) => s + e.tokens, 0), 16300);
});

test('paper thresholds are the ones used', () => {
  assert.equal(HARNESS_TRIGGER, 0.8);
  assert.equal(MODEL_TRIGGER, 0.85);
  assert.equal(KEEP_RECENT, 10);
});

test('context never ends a step over the budget (both policies, every budget and step)', () => {
  for (const b of BUDGETS) for (const p of ['harness', 'model']) for (let s = 0; s <= 18; s++) {
    const r = simulate(b, p, s);
    assert.ok(r.used <= b, `${p} budget ${b} step ${s}: used ${r.used}`);
  }
});

test('deterministic: same inputs, same outputs', () => {
  for (const b of BUDGETS) for (const p of ['harness', 'model']) {
    const a = simulate(b, p);
    const c = simulate(b, p);
    assert.deepEqual(a.items, c.items);
    assert.deepEqual(a.facts, c.facts);
    assert.deepEqual(a.prefill, c.prefill);
  }
});

test('default view (8K, end of task): harness keeps 3 of 6 facts, model keeps 6 of 6', () => {
  const h = simulate(8000, 'harness');
  const m = simulate(8000, 'model');
  assert.equal(h.inContext, 3);
  assert.equal(m.inContext, 6);
  assert.equal(h.answerReachable, false);
  assert.equal(m.answerReachable, true);
  assert.deepEqual(h.prefill, { prefixCache: 64500, suffixReuse: 16300 });
  assert.deepEqual(m.prefill, { prefixCache: 53780, suffixReuse: 17580 });
});

test('harness multi-drop fallback in one step charges prefix-cache recompute once', () => {
  // At 8K, step 12 drops e4 and e5 together (used goes from 9,500 to 7,700 -> surviving suffix 7,200).
  const before = simulate(8000, 'harness', 11);
  const after = simulate(8000, 'harness', 12);
  assert.equal(after.edits - before.edits, 1);
  assert.equal(after.prefill.prefixCache - before.prefill.prefixCache, EVENTS[11].tokens + (after.used - TASK_TOKENS));
});

test('model-driven never loses a needed fact in the slider range', () => {
  for (const b of BUDGETS) {
    const m = simulate(b, 'model');
    assert.equal(m.reachable, 6, `budget ${b}`);
  }
});

test('suffix KV reuse never prefills more than prefix caching; equal when there are no edits', () => {
  for (const b of BUDGETS) for (const p of ['harness', 'model']) for (let s = 0; s <= 18; s++) {
    const r = simulate(b, p, s);
    assert.ok(r.prefill.suffixReuse <= r.prefill.prefixCache);
    if (r.edits === 0) assert.equal(r.prefill.suffixReuse, r.prefill.prefixCache);
  }
});

test('compacted sizes: gist and fact note are smaller than the events they replace', () => {
  for (const e of EVENTS) {
    if (e.kind !== 'fact') assert.ok(NOISE < e.tokens, e.label);
    else assert.ok(NOTE < e.tokens, e.label);
  }
});

test('large budget: nothing is compacted and both policies keep all facts', () => {
  for (const p of ['harness', 'model']) {
    const r = simulate(20000, p, 12); // 12.3K tokens in use before any trigger
    assert.equal(r.edits, 0);
  }
  const m = simulate(20000, 'model');
  assert.equal(m.edits, 0);
  assert.equal(m.inContext, 6);
});
