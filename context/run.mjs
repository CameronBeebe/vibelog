#!/usr/bin/env node
// Print the toy's results for a sweep of token budgets (both policies), plus a step-by-step
// timeline for one budget. Usage: node run.mjs [--budget 8000] [--timeline]
import { simulate, EVENTS, FACTS, TASK_TOKENS } from './sim.mjs';

const args = process.argv.slice(2);
const budgetArg = args.includes('--budget') ? Number(args[args.indexOf('--budget') + 1]) : null;
const showTimeline = args.includes('--timeline');

const k = (n) => (n >= 1000 ? `${(n / 1000).toFixed(n % 1000 === 0 ? 0 : 1)}K` : String(n));
const fmt = (items) =>
  items
    .map((i) => (i.kind === 'block' ? `SUM${i.tokens}` : `e${i.id}${i.state[0]}${i.fact ? '*' : ''}`))
    .join(' ');
const status = (r) => r.facts.map((f) => ({ 'in context': 'in ', archived: 'arc', lost: 'LOST' })[f.status]).join(' ');

const total = TASK_TOKENS + EVENTS.reduce((s, e) => s + e.tokens, 0);
console.log(`Toy trace: ${EVENTS.length} tool outputs, ${FACTS.length} needed facts (*), ${k(total)} tokens including a ${TASK_TOKENS}-token task prompt.`);
console.log('All numbers below are the toy\'s own, not the paper\'s.\n');

const budgets = budgetArg ? [budgetArg] : [4000, 6000, 8000, 10000, 12000, 14000, 16000, 18000, 20000];
console.log('budget  policy   facts F1..F6          in ctx  edits  prefill prefix-cache  prefill suffix-reuse  saved');
for (const b of budgets) {
  for (const p of ['harness', 'model']) {
    const r = simulate(b, p);
    const saved = r.prefill.prefixCache ? (100 * (1 - r.prefill.suffixReuse / r.prefill.prefixCache)).toFixed(1) + '%' : '–';
    console.log(
      `${k(b).padEnd(7)} ${p.padEnd(8)} ${status(r).padEnd(21)} ${String(r.inContext + '/' + FACTS.length).padEnd(7)} ${String(r.edits).padEnd(6)} ${String(r.prefill.prefixCache).padEnd(21)} ${String(r.prefill.suffixReuse).padEnd(21)} ${saved}`,
    );
  }
}

if (showTimeline && budgetArg) {
  for (const p of ['harness', 'model']) {
    console.log(`\nTimeline, ${p}, budget ${k(budgetArg)} (v = verbatim, g = gist summary, n = fact note, SUM = harness summary):`);
    simulate(budgetArg, p).timeline.forEach((t) => console.log(`  step ${String(t.step).padStart(2)}  used ${String(t.used).padStart(5)}  ${fmt(t.items)}`));
  }
}
