// Meta VibeLog draft: the generated numbers and lists must match git, activity.json, readers.json and the sources.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildMeta, renderPage, summaryNumbers, parsePipeline } from './build.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const vibelogRepo = join(here, '..');
const site = [process.env.SCIPHI_PRO, join(vibelogRepo, '..', 'sciphi-pro')].filter(Boolean).map((p) => resolve(p)).find((p) => existsSync(join(p, 'vibelog', 'activity.json')));
const read = (p) => readFileSync(join(site, p), 'utf8');

test('every TL;DR bullet on the meta draft is a closed <details> with its bold lead as the summary', () => {
  const html = readFileSync(join(here, 'index.html'), 'utf8');
  const bullets = [...html.matchAll(/<li><details class="tldr-point"( open)?>\s*<summary class="tldr-point"><strong>/g)];
  assert.equal(bullets.length, 3);
  assert.ok(bullets.every((m) => !m[1]));
});

test('pipeline parser finds recorded picks and no passes, and skips scan proposals and taste signals', () => {
  const items = parsePipeline(readFileSync(join(here, 'sources/pipeline.md'), 'utf8'));
  assert.ok(items.some((i) => i.kind === 'pick' && /ASSAY/.test(i.text)));
  assert.ok(items.every((i) => !/^Taste signal/.test(i.text) && !/^\d+\./.test(i.text)));
  assert.equal(items.filter((i) => i.kind === 'pass').length, 0);
});

test('per-post dates, edit days, heat and views equal the generated index data', { skip: !site && 'sciphi-pro checkout not found' }, () => {
  const meta = buildMeta({ vibelogRepo });
  const activity = JSON.parse(read('vibelog/activity.json'));
  for (const [slug, a] of Object.entries(activity.posts)) {
    const p = meta.posts[slug];
    assert.ok(p, slug);
    assert.equal(p.published, a.published, slug + ' published');
    assert.deepEqual(p.days, a.days, slug + ' edit days');
    assert.equal(p.heat, a.score, slug + ' heat');
    assert.equal(p.label, a.label, slug + ' label');
    assert.equal(p.views30, a.views30, slug + ' views');
  }
  assert.deepEqual(Object.keys(meta.posts).sort(), Object.keys(activity.posts).sort());
});

test('commit kinds add up: every counted commit has at least one kind', { skip: !site && 'sciphi-pro checkout not found' }, () => {
  const meta = buildMeta({ vibelogRepo });
  for (const e of meta.events) {
    assert.ok(e.kinds.length >= 1, e.hash);
    if (!e.counted) assert.deepEqual(e.kinds, ['sweep']);
    else assert.ok(!e.kinds.includes('sweep'));
  }
  for (const [slug, p] of Object.entries(meta.posts)) {
    const counted = meta.events.filter((e) => e.slug === slug && e.counted).length;
    assert.equal(counted, p.countedCommits, slug);
    assert.ok(p.kinds.tldr + p.kinds.demo + p.kinds.fix + p.kinds.other >= counted, slug + ' kinds cover counted commits');
  }
});

test('every pipeline stage has its evidence in the repos and docs', { skip: !site && 'sciphi-pro checkout not found' }, () => {
  const meta = buildMeta({ vibelogRepo });
  for (const st of meta.stages) for (const e of st.evidence) assert.ok(e.found, st.id + ' evidence in ' + e.src);
  assert.equal(meta.stages.length, 7);
});

test('the committed page and meta.json match what the script computes', { skip: !site && 'sciphi-pro checkout not found' }, () => {
  const meta = buildMeta({ vibelogRepo });
  assert.equal(readFileSync(join(here, 'meta.json'), 'utf8'), JSON.stringify(meta, null, 2) + '\n');
  const html = readFileSync(join(here, 'index.html'), 'utf8');
  assert.equal(renderPage(html, meta), html);
  const n = summaryNumbers(meta);
  assert.ok(html.includes('<strong>' + n.counted + '</strong> counted commits'));
});

test('a hand-edited number on the page is detected as drift', { skip: !site && 'sciphi-pro checkout not found' }, () => {
  const meta = buildMeta({ vibelogRepo });
  const html = readFileSync(join(here, 'index.html'), 'utf8');
  const n = summaryNumbers(meta);
  const edited = html.replace('<strong>' + n.counted + '</strong> counted commits', '<strong>' + (n.counted + 1) + '</strong> counted commits');
  assert.notEqual(edited, html);
  assert.notEqual(renderPage(edited, meta), edited);
});
