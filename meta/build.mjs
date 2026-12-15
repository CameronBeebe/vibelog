#!/usr/bin/env node
/**
 * Meta VibeLog (draft): how the bot-plus-Cameron system iterates on VibeLog posts.
 *
 * Every number and every timeline item in meta/ of the vibelog repo is computed here from:
 *   - git history of this repo and of the public CameronBeebe/vibelog repo, using the same
 *     substantive / sweep / chrome rules as scripts/vibelog-rank.mjs (imported, not copied);
 *   - vibelog/activity.json (publish dates, substantive edit days, heat), readers.json (views);
 *   - meta/sources/: a snapshot of the VibeLog pipeline file (pipeline.md), a snapshot of
 *     the VibeLog PR descriptions and review comments (prs.json), and the AI in Science notes.
 *
 * Commit kinds (a counted commit can have several):
 *   TL;DR     changed lines inside the post's TL;DR section (<section class="*-tldr">) or the
 *             README's "## TL;DR" section.
 *   demo/toy  changed a demo file (script, data, image or stylesheet of the post, tests excluded)
 *             or lines inside the interactive <section class="*-tool">.
 *   fixes     the commit subject has the word fix, fixes, fixed, tidy or fact-check.
 *   sweeps    commits that touch the post but do not count for heat: site-wide sweeps (3+ posts)
 *             and changes to shared page chrome only.
 *   other     counted commits that match none of TL;DR, demo/toy, fixes (article prose, titles,
 *             test-only changes).
 *
 *   node meta/build.mjs [--check] [--site PATH_TO_SCIPHI_PRO]
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
// This script lives in the public vibelog repo (meta/). It reads the site repo sciphi-pro
// (branch vibelog-ranking, PR #60) and this repo's own git history.
const here = dirname(fileURLToPath(import.meta.url));
const vibelogRepo = join(here, '..');
const META = 'meta';
const argv0 = process.argv.slice(2);
const siteFlag = argv0.indexOf('--site');
const root = resolve([siteFlag >= 0 ? argv0[siteFlag + 1] : null, process.env.SCIPHI_PRO, join(vibelogRepo, '..', 'sciphi-pro')].filter(Boolean).map((x) => resolve(x)).find((x) => existsSync(join(x, 'scripts', 'vibelog-rank.mjs'))) ?? join(vibelogRepo, '..', 'sciphi-pro'));

import { pathToFileURL } from 'node:url';
const { collectEdits, listSlugs, stripChrome, berlinDate, formatDate, SWEEP_POSTS } = await import(pathToFileURL(join(root, 'scripts', 'vibelog-rank.mjs')).href);

export const KINDS = ['tldr', 'demo', 'fix', 'other'];
const FIX_RE = /\b(fix|fixes|fixed|tidy|fact-check)\b/i;
const DAY = 86400;

function git(repo, args) {
  try { return execFileSync('git', ['-C', repo, ...args], { encoding: 'utf8', maxBuffer: 1 << 30, stdio: ['ignore', 'pipe', 'ignore'] }); }
  catch { return ''; }
}
const read = (p) => readFileSync(p.startsWith(META + '/') ? join(here, p.slice(META.length + 1)) : join(root, p), 'utf8');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const dayNum = (iso) => Math.round(Date.parse(iso + 'T00:00:00Z') / 1000 / DAY);
const isoOf = (n) => new Date(n * DAY * 1000).toISOString().slice(0, 10);
const shortDate = (iso) => formatDate(iso).replace(/, \d{4}$/, '');
function berlinOfIso(ts) { return berlinDate(Math.floor(Date.parse(ts) / 1000)); }



// ---------- commit kinds ----------
function regions(text, file) {
  const out = { tldr: [], demo: [] };
  if (/\.html$/.test(file)) {
    for (const m of text.matchAll(/<section[^>]*class="[^"]*tldr[^"]*"[\s\S]*?<\/section>/g)) out.tldr.push([m.index, m.index + m[0].length]);
    for (const m of text.matchAll(/<section[^>]*class="[^"]*-tool[^"]*"[^>]*>/g)) {
      const rest = text.slice(m.index + m[0].length);
      const end = rest.search(/\n\s{0,4}<section|\n\s*<\/main>/);
      out.demo.push([m.index, end < 0 ? text.length : m.index + m[0].length + end]);
    }
  } else if (/\.md$/.test(file)) {
    const m = text.match(/^## TL;DR[\s\S]*?(?=^## |(?![\s\S]))/m);
    if (m) out.tldr.push([m.index, m.index + m[0].length]);
  }
  return out;
}

function belongs(path, slug) {
  return path.includes('/' + slug + '/') || path.startsWith(slug + '/') || path.startsWith('scripts/' + slug + '/');
}

export function commitKinds(repo, e, slug) {
  const kinds = new Set();
  const changes = git(repo, ['diff-tree', '-r', '-M', '--root', '--no-commit-id', '--name-status', e.hash]).trim().split('\n').filter(Boolean)
    .map((l) => { const p = l.split('\t'); return { st: p[0], old: p.length > 2 ? p[1] : p[p.length - 1], path: p[p.length - 1] }; });
  const parent = git(repo, ['rev-parse', '--verify', '-q', e.hash + '^']).trim() || '4b825dc642cb6eb9a060e54bf8d69288fbee4904';
  const show = (rev, p) => git(repo, ['show', rev + ':' + p]);
  for (const c of changes) {
    if (!belongs(c.path, slug) && !belongs(c.old, slug)) continue;
    const before = c.st.startsWith('A') ? '' : show(parent, c.old);
    const after = c.st.startsWith('D') ? '' : show(e.hash, c.path);
    const binary = /\.(png|jpe?g|webp|gif|bin)$/i.test(c.path);
    if (!binary && stripChrome(before, c.old) === stripChrome(after, c.path)) continue;
    const f = c.path;
    if (/\.test\.mjs$|(^|\/)test_[^/]*\.py$/.test(f)) continue;
    if (binary || (/\.(js|mjs|py|json|css|csv)$/.test(f))) { kinds.add('demo'); continue; }
    if (/\.(html|md)$/.test(f)) {
      const diff = git(repo, ['diff', '-U0', parent, e.hash, '--', c.old, c.path]);
      const offs = (t) => { const o = [0]; for (const l of t.split('\n')) o.push(o[o.length - 1] + l.length + 1); return o; };
      const bo = offs(before), ao = offs(after);
      const rb = regions(before, c.old), ra = regions(after, c.path);
      const hit = (rs, o, ln) => ln >= 1 && ln - 1 < o.length && rs.some(([x, y]) => o[ln - 1] >= x && o[ln - 1] < y);
      let ol = 0, nl = 0;
      for (const l of diff.split('\n')) {
        const h = l.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
        if (h) { ol = +h[1]; nl = +h[2]; continue; }
        if (l.startsWith('+++') || l.startsWith('---')) continue;
        if (l.startsWith('-')) { if (hit(rb.tldr, bo, ol)) kinds.add('tldr'); if (hit(rb.demo, bo, ol)) kinds.add('demo'); ol++; }
        else if (l.startsWith('+')) { if (hit(ra.tldr, ao, nl)) kinds.add('tldr'); if (hit(ra.demo, ao, nl)) kinds.add('demo'); nl++; }
      }
    }
  }
  if (FIX_RE.test(e.subject)) kinds.add('fix');
  if (!KINDS.slice(0, 3).some((k) => kinds.has(k))) kinds.add('other');
  return [...kinds];
}

// ---------- steering lane ----------
const ARXIV = (id) => 'https://arxiv.org/abs/' + id;
function linkify(text) {
  let s = esc(text);
  s = s.replace(/https?:\/\/[^\s|)<>"]+/g, (u) => '<a href="' + u + '" rel="noopener">' + u.replace(/^https?:\/\//, '') + '</a>');
  s = s.replace(/(^|[\s(])(\d{4}\.\d{4,5})\b/g, (m, a, id) => a + '<a href="' + ARXIV(id) + '" rel="noopener">' + id + '</a>');
  return s;
}
function cleanItem(line) {
  return line.replace(/^\s*[-*]\s+/, '').replace(/\s*\(t\d+u(?:\/t\d+u)?\)/g, '').replace(/\*\*/g, '').trim();
}

export function parsePipeline(md) {
  const lines = md.split('\n');
  const items = [];
  let head = null, headDate = null, inCameron = false;
  lines.forEach((line, i) => {
    const h = line.match(/^(##|###) (.*)$/);
    if (h) {
      head = h[2];
      headDate = head.match(/(\d{4}-\d{2}-\d{2})/)?.[1] ?? null;
      inCameron = /Cameron/.test(head) && h[1] === '##';
      return;
    }
    if (i > 0 && /^### Cameron's comment/.test(lines[i - 1]) && line.trim()) {
      const d = lines[i - 1].match(/(\d{4}-\d{2}-\d{2})/)[1];
      items.push({ date: d, kind: 'comment', text: cleanItem(line), source: 'pipeline.md', line: i + 1, section: lines[i - 1].slice(4) });
      return;
    }
    if (!line.trim()) return;
    if (/^\s*Taste signal/.test(line) || /^\s*\d+\.\s/.test(line) || /^\s*-\s*Runners-up/.test(line)) return;
    const own = line.match(/^\s*-\s+(\d{4}-\d{2}-\d{2})/);
    const decision = /\b(picked|passed|flagged|asked about|wording, verbatim|Added scope from Cameron)\b/i.test(line) || inCameron;
    if (!decision) return;
    const date = own ? own[1] : headDate;
    if (!date) return;
    let kind = 'decision';
    if (/\bpassed\b/i.test(line) && !/no pick\/pass|not yet/i.test(line)) kind = 'pass';
    else if (/\bpicked\b/i.test(line) && !/not yet picked/i.test(line)) kind = 'pick';
    else if (/flagged|asked about|candidate/i.test(line + ' ' + (head ?? ''))) kind = 'flag';
    else if (/preference|wording/i.test(line + ' ' + (head ?? ''))) kind = 'preference';
    else if (/scope/i.test(line)) kind = 'scope';
    items.push({ date, kind, text: cleanItem(line), source: 'pipeline.md', line: i + 1, section: head });
  });
  return items;
}

export function commitDecisions(siteRoot, slugs) {
  const out = [];
  const log = git(siteRoot, ['log', '--no-merges', '--format=%H|%ct|%s', 'HEAD']).trim().split('\n').filter(Boolean);
  for (const l of log) {
    const [hash, ct, ...rest] = l.split('|');
    const subject = rest.join('|');
    if (!/Cameron/.test(subject) || /placeholder/i.test(subject)) continue;
    const files = git(siteRoot, ['diff-tree', '-r', '--root', '--no-commit-id', '--name-only', hash]).trim().split('\n');
    const posts = [...new Set(files.map((f) => f.match(/^(?:vibelog|vibe-lab)\/([^/]+)\//)?.[1]).filter((s) => s && slugs.includes(s)))];
    if (!posts.length) continue;
    out.push({ date: berlinDate(Number(ct)), kind: 'commit', text: subject, posts, url: 'https://github.com/CameronBeebe/sciphi-pro/commit/' + hash, hash: hash.slice(0, 7), source: 'commit ' + hash.slice(0, 7) });
  }
  return out;
}

export function prDecisions(prs) {
  const out = [];
  for (const p of prs) {
    const first = (p.body ?? '').split('\n').find((l) => l.trim()) ?? '';
    if (/as you asked/i.test(first)) {
      out.push({ date: berlinOfIso(p.createdAt), kind: 'pr', text: p.title + ': ' + first.replace(/[*]/g, '').trim(), url: p.url, source: p.repo + ' PR #' + p.number });
    }
    for (const c of p.comments ?? []) {
      const fl = (c.body ?? '').split('\n').find((l) => l.trim()) ?? '';
      if (/^## Review/.test(fl)) out.push({ date: berlinOfIso(c.createdAt), kind: 'review', text: fl.replace(/^## /, ''), url: c.url, source: p.repo + ' PR #' + p.number + ' review comment' });
    }
  }
  const seen = new Set();
  return out.filter((x) => { const k = x.kind + '|' + x.text; if (seen.has(k)) return false; seen.add(k); return true; });
}

export function postKeys(slugs) {
  const keys = {};
  for (const s of slugs) {
    const html = read('vibelog/' + s + '/index.html');
    const ids = new Set([...html.matchAll(/arxiv\.org\/(?:abs|pdf)\/(\d{4}\.\d{4,5})/g)].map((m) => m[1]));
    keys[s] = { ids: [...ids] };
  }
  return keys;
}
const NAME_HINTS = {
  freehand: [/freehand/i, /\bJAZ\b/, /minimax/i],
  assay: [/assay/i],
  'multi-agent-governance': [/multi-agent governance/i, /anthropic/i],
  'jev-pydantic-dspy': [/pydantic/i],
  'theta-map': [/theta/i],
  hilbnets: [/hilbnets/i],
  evalopt: [/evalopt/i],
  context: [/manage their own context/i],
  alignment: [/alignment/i],
};
export function postsFor(item, keys) {
  const t = item.text;
  const found = new Set(item.posts ?? []);
  for (const [slug, k] of Object.entries(keys)) {
    if (k.ids.some((id) => t.includes(id))) found.add(slug);
    if ((NAME_HINTS[slug] ?? []).some((re) => re.test(t))) found.add(slug);
  }
  return [...found].sort();
}

// ---------- pipeline stages ----------
export const STAGES = [
  { id: 'scan', name: 'Paper scan', who: 'agent: daily scan proposes papers', evidence: [['pipeline', /daily VibeLog scan/], ['repoReadme', /AI agents scan new research/]] },
  { id: 'pick', name: 'Pick', who: 'Cameron picks', evidence: [['pipeline', /status \(proposed, picked, passed, developed\)/]] },
  { id: 'tldr', name: 'TL;DR', who: 'agent drafts; checked against the paper', evidence: [['repoReadme', /draft the TL;DRs/], ['docs', /Check every claim against the primary source/]] },
  { id: 'demo', name: 'Demo', who: 'agent builds', evidence: [['repoReadme', /build the demos/]] },
  { id: 'checks', name: 'Checks', who: 'scripts and tests', evidence: [['docs', /--check. fails if anything disagrees with git; the test suite runs it/]] },
  { id: 'review', name: 'Review', who: 'Cameron reviews', evidence: [['docs', /Nothing is merged without Cameron's yes/]] },
  { id: 'publish', name: 'Publish', who: 'merge to main; Cloudflare Workers Builds deploys', evidence: [['docs', /Workers Builds, which runs .npx wrangler deploy. on pushes to .main./]] },
];

// ---------- AI in Science notes ----------
export function parseTips(md) {
  const src = md.match(/^PDF: (\S+)/m)?.[1] ?? null;
  const title = md.match(/\*([^*]+)\*/)?.[1] ?? null;
  const ideas = [];
  let on = false;
  for (const line of md.split('\n')) {
    if (/^## /.test(line)) on = /Ideas for the VibeLog/.test(line);
    const m = on && line.match(/^\d+\. (.*)$/);
    if (m) ideas.push({ text: m[1].replace(/\*\*/g, '') });
  }
  return { src, title, ideas };
}

// ---------- build data ----------
export function buildMeta({ vibelogRepo }) {
  const slugs = listSlugs(root).filter((s) => s !== 'meta');
  const activity = JSON.parse(read('vibelog/activity.json'));
  const readers = JSON.parse(read('vibelog/readers.json'));
  const { edits } = collectEdits({ root, vibelogRepo, slugs });
  const posts = {};
  const events = [];
  for (const slug of slugs) {
    const a = activity.posts[slug];
    const kinds = { tldr: 0, demo: 0, fix: 0, other: 0, sweeps: 0 };
    let counted = 0;
    for (const e of edits[slug].slice().sort((x, y) => x.sec - y.sec || x.hash.localeCompare(y.hash))) {
      const repo = e.where === 'site' ? root : vibelogRepo;
      if (!e.counted) {
        kinds.sweeps++;
        events.push({ slug, date: e.date, sec: e.sec, where: e.where, hash: e.hash, subject: e.subject, kinds: ['sweep'], counted: false, sweep: e.sweep });
        continue;
      }
      const k = commitKinds(repo, e, slug);
      for (const x of k) kinds[x]++;
      counted++;
      events.push({ slug, date: e.date, sec: e.sec, where: e.where, hash: e.hash, subject: e.subject, kinds: k, counted: true });
    }
    const html = read('vibelog/' + slug + '/index.html');
    posts[slug] = {
      title: html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/)?.[1].replace(/<[^>]+>/g, '').trim() ?? slug,
      published: a.published, updated: a.updated, days: a.days, editDays: a.editDays,
      heat: a.score, label: a.label, updates: a.updates,
      kinds, countedCommits: counted,
      views7: a.views7, views30: a.views30,
    };
  }
  const keys = postKeys(slugs);
  const pipeline = read(META + '/sources/pipeline.md');
  const prs = JSON.parse(read(META + '/sources/prs.json'));
  const steering = [...parsePipeline(pipeline), ...commitDecisions(root, slugs), ...prDecisions(prs)]
    .map((it) => ({ ...it, posts: postsFor(it, keys) }))
    .sort((a, b) => a.date.localeCompare(b.date) || a.source.localeCompare(b.source) || (a.line ?? 0) - (b.line ?? 0) || a.text.localeCompare(b.text));
  const tips = parseTips(read(META + '/sources/ai-in-science-pipeline-tips.md'));
  const srcText = { pipeline, repoReadme: readFileSync(join(vibelogRepo, 'README.md'), 'utf8'), docs: read('docs/vibelog.md') };
  const stages = STAGES.map((st) => ({
    id: st.id, name: st.name, who: st.who,
    evidence: st.evidence.map(([src, re]) => ({ src, found: re.test(srcText[src]) })),
  }));
  const allDays = [...events.map((e) => e.date), ...steering.map((s) => s.date), activity.asOf].sort();
  return {
    asOf: activity.asOf, readersAsOf: readers.asOf, readersSince: readers.since, sweepPosts: SWEEP_POSTS,
    range: [allDays[0], allDays.at(-1)],
    posts, events, steering, tips, stages,
  };
}

// ---------- render ----------
const KIND_LABEL = { tldr: 'TL;DR', demo: 'demo', fix: 'fix', other: 'other', sweep: 'sweep' };
const KIND_MARK = { tldr: 'T', demo: 'D', fix: 'F', other: '·', sweep: 's' };

function commitUrl(e) {
  return e.where === 'site' ? 'https://github.com/CameronBeebe/sciphi-pro/commit/' + e.hash : 'https://github.com/CameronBeebe/vibelog/commit/' + e.hash;
}

export function renderTimeline(meta) {
  const days = [];
  for (let d = dayNum(meta.range[0]); d <= dayNum(meta.range[1]); d++) days.push(isoOf(d));
  const cols = 'grid-template-columns: 9.5rem repeat(' + days.length + ', minmax(3.2rem, 1fr));';
  const head = '<div class="vm-row vm-head" style="' + cols + '"><div class="vm-lane">Day</div>' + days.map((d) => '<div class="vm-day"><time datetime="' + d + '">' + shortDate(d) + '</time></div>').join('') + '</div>';
  const stCells = days.map((d) => {
    const its = meta.steering.map((s, i) => [s, i]).filter(([s]) => s.date === d);
    return '<div class="vm-cell">' + its.map(([s, i]) => '<a class="vm-st vm-st-' + s.kind + '" href="#st-' + i + '" title="' + esc(s.text) + '">' + esc(s.kind) + '</a>').join('') + '</div>';
  }).join('');
  const steer = '<div class="vm-row vm-steer" style="' + cols + '"><div class="vm-lane">Steering <span class="vm-draft">draft</span></div>' + stCells + '</div>';
  const order = Object.keys(meta.posts).sort((a, b) => meta.posts[a].published.localeCompare(meta.posts[b].published) || a.localeCompare(b));
  const rows = order.map((slug) => {
    const p = meta.posts[slug];
    const cells = days.map((d) => {
      const ev = meta.events.filter((e) => e.slug === slug && e.date === d);
      const pub = p.published === d ? '<span class="vm-pub" title="published ' + d + '">P</span>' : '';
      const mark = (e) => {
        const cls = e.counted ? 'vm-ev' + (e.kinds.includes('fix') ? ' vm-k-fix' : '') : 'vm-ev vm-sweep';
        const label = e.kinds.map((k) => KIND_MARK[k]).join('');
        return '<a class="' + cls + '" data-kinds="' + e.kinds.join(' ') + '" href="' + commitUrl(e) + '" title="' + esc(e.date + ' ' + e.hash + ' ' + e.kinds.map((k) => KIND_LABEL[k]).join(', ') + ': ' + e.subject) + '">' + label + '</a>';
      };
      const counted = ev.filter((e) => e.counted).map(mark).join('');
      const sweeps = ev.filter((e) => !e.counted);
      const sweepMark = sweeps.length ? '<details class="vm-sweeps"><summary data-kinds="sweep" title="' + sweeps.length + ' commits touched this post without counting (sweep or shared page parts only)">' + sweeps.length + 's</summary><span class="vm-sweeplist">' + sweeps.map(mark).join('') + '</span></details>' : '';
      const marks = counted + sweepMark;
      return '<div class="vm-cell' + (d < p.published ? ' vm-before' : '') + '">' + pub + marks + '</div>';
    }).join('');
    return '<div class="vm-row" style="' + cols + '" data-post="' + slug + '"><div class="vm-lane"><a href="/vibelog/' + slug + '/">' + esc(slug) + '</a></div>' + cells + '</div>';
  }).join('\n');
  return head + '\n' + steer + '\n' + rows;
}

export function renderPostsTable(meta) {
  const order = Object.keys(meta.posts).sort((a, b) => meta.posts[a].published.localeCompare(meta.posts[b].published) || a.localeCompare(b));
  return order.map((slug) => {
    const p = meta.posts[slug];
    return '<tr data-post="' + slug + '"><th scope="row"><a href="/vibelog/' + slug + '/">' + esc(slug) + '</a></th>'
      + '<td><time datetime="' + p.published + '">' + shortDate(p.published) + '</time></td>'
      + '<td>' + p.editDays + ' <span class="vm-days">(' + p.days.map(shortDate).join(', ') + ')</span></td>'
      + '<td>' + p.heat.toFixed(3) + ' <span class="vl-heat vl-heat-' + p.label + '">' + p.label + '</span></td>'
      + '<td>' + p.kinds.tldr + '</td><td>' + p.kinds.demo + '</td><td>' + p.kinds.fix + '</td><td>' + p.kinds.other + '</td><td>' + p.kinds.sweeps + '</td>'
      + '<td>' + p.views30 + '</td></tr>';
  }).join('\n');
}

export function renderEvents(meta) {
  const order = Object.keys(meta.posts).sort((a, b) => meta.posts[a].published.localeCompare(meta.posts[b].published) || a.localeCompare(b));
  return order.map((slug) => {
    const ev = meta.events.filter((e) => e.slug === slug && e.counted);
    return '<details class="vm-post-events"><summary>' + esc(slug) + ': ' + ev.length + ' counted commits</summary><ol>'
      + ev.map((e) => '<li><time datetime="' + e.date + '">' + shortDate(e.date) + '</time> <a href="' + commitUrl(e) + '"><code>' + e.hash + '</code></a> <span class="vm-kind">' + e.kinds.map((k) => KIND_LABEL[k]).join(', ') + '</span> ' + esc(e.subject) + ' <span class="vm-where">(' + (e.where === 'site' ? 'sciphi-pro' : 'vibelog repo') + ')</span></li>').join('')
      + '</ol></details>';
  }).join('\n');
}

export function renderSteering(meta) {
  return meta.steering.map((s, i) => {
    const src = s.url ? '<a href="' + esc(s.url) + '" rel="noopener">' + esc(s.source) + '</a>'
      : '<code>meta/sources/pipeline.md</code>, line ' + s.line;
    const posts = s.posts.length ? ' <span class="vm-for">&#8594; ' + s.posts.map((p) => '<a href="/vibelog/' + p + '/">' + esc(p) + '</a>').join(', ') + '</span>' : '';
    return '<li id="st-' + i + '"><time datetime="' + s.date + '">' + shortDate(s.date) + '</time> <span class="vm-st vm-st-' + s.kind + '">' + esc(s.kind) + '</span> ' + linkify(s.text) + posts + ' <span class="vm-src">(' + src + ')</span></li>';
  }).join('\n');
}

const SRC_NAME = { pipeline: '<code>meta/sources/pipeline.md</code>', repoReadme: '<a href="https://github.com/CameronBeebe/vibelog/blob/main/README.md" rel="noopener">vibelog README</a>', docs: '<a href="https://github.com/CameronBeebe/sciphi-pro/blob/vibelog-ranking/docs/vibelog.md">docs/vibelog.md</a>' };
export function renderStages(meta) {
  return '<ol class="vm-stages">' + meta.stages.map((st) => '<li class="vm-stage ' + (st.who.startsWith('Cameron') ? 'vm-who-cameron' : 'vm-who-auto') + '"><strong>' + esc(st.name) + '</strong><span class="vm-who">' + esc(st.who) + '</span><span class="vm-src">'
    + st.evidence.map((e) => (e.found ? '' : 'NOT FOUND: ') + SRC_NAME[e.src]).join(', ') + '</span></li>').join('') + '</ol>';
}

export function renderTips(meta) {
  return meta.tips.ideas.map((t) => '<li>' + esc(t.text) + '</li>').join('\n');
}

export function summaryNumbers(meta) {
  const posts = Object.values(meta.posts);
  return {
    posts: posts.length,
    counted: meta.events.filter((e) => e.counted).length,
    sweeps: meta.events.filter((e) => !e.counted).length,
    editDays: posts.reduce((a, p) => a + p.editDays, 0),
    steering: meta.steering.length,
    picks: meta.steering.filter((s) => s.kind === 'pick').length,
    passes: meta.steering.filter((s) => s.kind === 'pass').length,
    views: posts.reduce((a, p) => a + (p.views30 ?? 0), 0),
  };
}

function replaceBetween(html, a, b, body) {
  const i = html.indexOf(a), j = html.indexOf(b);
  if (i < 0 || j < 0 || j < i) throw new Error('markers missing: ' + a);
  return html.slice(0, i + a.length) + '\n' + body + '\n' + html.slice(j);
}

export function renderPage(html, meta) {
  const n = summaryNumbers(meta);
  let out = html;
  out = replaceBetween(out, '<!-- vm-timeline:start -->', '<!-- vm-timeline:end -->', renderTimeline(meta));
  out = replaceBetween(out, '<!-- vm-posts:start -->', '<!-- vm-posts:end -->', renderPostsTable(meta));
  out = replaceBetween(out, '<!-- vm-events:start -->', '<!-- vm-events:end -->', renderEvents(meta));
  out = replaceBetween(out, '<!-- vm-steering:start -->', '<!-- vm-steering:end -->', renderSteering(meta));
  out = replaceBetween(out, '<!-- vm-stages:start -->', '<!-- vm-stages:end -->', renderStages(meta));
  out = replaceBetween(out, '<!-- vm-tips:start -->', '<!-- vm-tips:end -->', renderTips(meta));
  out = replaceBetween(out, '<!-- vm-keys:start -->', '<!-- vm-keys:end -->',
    '<p class="vm-keynums"><strong>' + n.posts + '</strong> posts · <strong>' + n.counted + '</strong> counted commits · <strong>' + n.steering + '</strong> recorded steering items <span class="vm-asof">as of <time datetime="' + meta.asOf + '">' + formatDate(meta.asOf) + '</time></span></p>');
  out = replaceBetween(out, '<!-- vm-tldr-counts:start -->', '<!-- vm-tldr-counts:end -->',
    'Across ' + n.posts + ' posts there are ' + n.counted + ' counted commits on ' + n.editDays + ' post-edit days, and ' + n.sweeps + ' commits that touched a post without counting (site-wide sweeps or shared page parts only). The steering lane lists ' + n.steering + ' recorded items, ' + n.picks + ' of them picks and ' + n.passes + ' passes.');
  return out;
}

function main() {
  const argv = process.argv.slice(2);
  if (git(root, ['rev-parse', '--is-shallow-repository']).trim() === 'true') { console.error('shallow clone'); process.exit(2); }
  const meta = buildMeta({ vibelogRepo });
  const json = JSON.stringify(meta, null, 2) + '\n';
  const page = renderPage(read(META + '/index.html'), meta);
  const check = argv.includes('--check');
  let stale = 0;
  for (const [p, c] of [[META + '/meta.json', json], [META + '/index.html', page]]) {
    const cur = read(p);
    if (cur === c) continue;
    stale++;
    if (check) console.error('stale: ' + p);
    else writeFileSync(join(here, p.slice(META.length + 1)), c);
  }
  console.log(JSON.stringify(summaryNumbers(meta)));
  for (const st of meta.stages) for (const e of st.evidence) if (!e.found) console.error('stage evidence missing: ' + st.id + ' in ' + e.src);
  if (check && stale) process.exit(1);
}
if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) main();
