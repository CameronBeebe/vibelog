"""Build the static data for /vibelog/theta-map/ from Weight Space Labs' Theta embeddings.

Run from this folder (Python 3.10+, CPU only, about 2 minutes), with a checkout of
CameronBeebe/sciphi-pro next to this repo (or point SCIPHI_PRO at it):
  pip install numpy pyarrow torch umap-learn huggingface_hub matplotlib pillow
  python build.py

Inputs: the public HF dataset weightspacelabs/theta-embeddings (MIT), downloaded to the HF cache,
and optional landmark vectors in work/landmarks-<backbone>.json (see landmarks.py).
Outputs, written into the sciphi-pro checkout: vibelog/theta-map/data/map.bin,
vibelog/theta-map/data/map.json, vibelog/theta-map/map-3b.png (no-JS fallback image)
and docs/screenshots/og-theta-map.jpg.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import torch
from huggingface_hub import hf_hub_download

sys.path.insert(0, str(Path(__file__).resolve().parent))
from distances import label_distances  # noqa: E402

HERE = Path(__file__).resolve().parent
# The page lives in a checkout of CameronBeebe/sciphi-pro (default: a sibling folder of this repo).
SITE = Path(os.environ.get('SCIPHI_PRO', HERE.parents[1] / 'sciphi-pro')).resolve()
WORK = HERE / 'work'
OUT = SITE / 'vibelog/theta-map'
SIZES = ['theta-200M', 'theta-1B', 'theta-3B']
LABELS = {'theta-200M': '200M', 'theta-1B': '1B', 'theta-3B': '3B'}
K = 10            # neighbours used for placement and for the overlap readout
N_SHOW = 20_000   # dots drawn in the browser (random subset); readouts use all 50,000
SEED = 0
MOVED = 0.05      # a dot "moved" if it is farther than this many map-RMS units from its 3B place
N_TYPES = 9       # model types with their own colour; the rest are "other"

DOMAIN_COLORS = {'text': '#6cb6ff', 'vision': '#f5c542', 'audio': '#ff6b9d', 'multimodal': '#c792ea',
                 'tabular': '#ffffff', 'unknown': '#6f826f'}
TASK_COLORS = {'generative': '#ff9e3d', 'discriminative': '#6cb6ff', 'other': '#c792ea', 'unknown': '#6f826f'}
TYPE_PALETTE = ['#6cb6ff', '#f5c542', '#ff6b9d', '#c792ea', '#ff9e3d', '#4dd0c8', '#e8e8e8', '#b5e655', '#ff5c5c']
OTHER_COLOR = '#6f826f'


def load():
    lat, meta = {}, None
    for b in SIZES:
        t = pq.read_table(hf_hub_download('weightspacelabs/theta-embeddings', f'{b}/population.parquet', repo_type='dataset'))
        col = t.column('latent').combine_chunks()
        lat[b] = col.values.to_numpy().reshape(len(t), -1).astype(np.float32)
        m = {c: np.array([x if x else 'unknown' for x in t.column(c).to_pylist()]) for c in ['domain', 'task_group', 'model_type']}
        m['model_idx'] = np.array(t.column('model_idx').to_pylist())
        if meta is None:
            meta = m
        else:  # same models, same order, in every table
            assert (m['model_idx'] == meta['model_idx']).all() and (m['domain'] == meta['domain']).all()
    return lat, meta


def unit(x):
    x = torch.as_tensor(x, dtype=torch.float32)
    return torch.nn.functional.normalize(x, dim=-1)


def knn(x, k=K, chunk=4096):
    """k nearest other rows by cosine similarity (the metric of the Theta embedding notebook)."""
    x = unit(x)
    out = []
    for s in range(0, len(x), chunk):
        sim = x[s:s + chunk] @ x.T
        r = torch.arange(sim.shape[0])
        sim[r, r + s] = -9
        out.append(sim.topk(k, dim=1).indices)
    return torch.cat(out).numpy()


def query_knn(x, q, k=K):
    return (unit(q) @ unit(x).T).topk(k, dim=-1).indices.numpy()


def main():
    import umap
    lat, meta = load()
    n = len(meta['domain'])
    nn = {b: knn(lat[b]) for b in SIZES}

    # Readouts on all models.
    readouts = {}
    for b in SIZES:
        same_kind = float((meta['domain'][nn[b][:, 0]] == meta['domain']).mean())
        overlap = float(np.mean([len(set(a) & set(c)) / K for a, c in zip(nn[b], nn['theta-3B'])]))
        readouts[LABELS[b]] = {'same_kind_1nn': round(same_kind, 4), 'overlap10_vs_3B': round(overlap, 4)}
        print(b, readouts[LABELS[b]])

    # One base map from the 3B encoder; every encoder places each network at the mean
    # base-map position of ITS OWN 10 nearest neighbours. Same neighbours -> same place.
    base = umap.UMAP(metric='cosine', n_neighbors=15, min_dist=0.1, random_state=SEED).fit_transform(lat['theta-3B'])
    pos = {b: base[nn[b]].mean(1) for b in SIZES}

    # Landmarks, placed the same way from their own neighbours in each encoder's table.
    landmarks = {}
    for b in SIZES:
        f = WORK / f'landmarks-{b}.json'
        if not f.exists():
            continue
        with open(f) as fh:
            lm_data = json.load(fh)
        for key, v in lm_data.items():
            idx = query_knn(lat[b], np.array(v['latent'], dtype=np.float32))
            lm = landmarks.setdefault(key, {'label': v['label'], 'repo': v['repo'], 'pos': {}, 'neighbours': {}})
            lm['pos'][LABELS[b]] = base[idx].mean(0)
            lm['neighbours'][LABELS[b]] = [str(t) for t in meta['model_type'][idx]]

    # Subset to draw, and a shared square quantisation for all sizes.
    rng = np.random.default_rng(SEED)
    show = np.sort(rng.choice(n, N_SHOW, replace=False))
    allp = np.vstack([pos[b][show] for b in SIZES] + [p for lm in landmarks.values() for p in lm['pos'].values()])
    center = (allp.max(0) + allp.min(0)) / 2
    half = (allp.max(0) - allp.min(0)).max() / 2 * 1.02
    q = lambda p: np.clip(np.round((np.asarray(p) - center) / half * 32767 + 32768), 0, 65535).astype(np.uint16)
    rms = float(np.sqrt(((base - base.mean(0)) ** 2).sum(1).mean()))
    moved_q = float(MOVED * rms / half * 32767)

    domains = list(DOMAIN_COLORS)
    tasks = list(TASK_COLORS)
    from collections import Counter
    top_types = [t for t, _ in Counter(t for t in meta['model_type'] if t != 'unknown').most_common(N_TYPES)]
    d_idx = np.array([domains.index(x) for x in meta['domain']], dtype=np.uint8)
    t_idx = np.array([tasks.index(x) for x in meta['task_group']], dtype=np.uint8)
    m_idx = np.array([top_types.index(x) if x in top_types else 255 for x in meta['model_type']], dtype=np.uint8)

    OUT.joinpath('data').mkdir(parents=True, exist_ok=True)
    with open(OUT / 'data/map.bin', 'wb') as fh:
        for b in SIZES:
            fh.write(q(pos[b][show]).tobytes())          # uint16 x,y interleaved, N_SHOW*2 per size
        fh.write(d_idx[show].tobytes())
        fh.write(t_idx[show].tobytes())
        fh.write(m_idx[show].tobytes())

    def legend(names, colors, values):
        c = Counter(values)
        return [{'name': x, 'color': colors[i] if isinstance(colors, list) else colors[x], 'count': int(c.get(x, 0))} for i, x in enumerate(names)]

    type_legend = [{'name': t, 'color': TYPE_PALETTE[i], 'count': int((meta['model_type'] == t).sum())} for i, t in enumerate(top_types)]
    type_legend.append({'name': 'other or unknown', 'color': OTHER_COLOR, 'count': int(n - sum(x['count'] for x in type_legend))})
    mj = {
        'source': 'https://huggingface.co/datasets/weightspacelabs/theta-embeddings',
        'n_total': n, 'n_shown': N_SHOW, 'k': K, 'sizes': [LABELS[b] for b in SIZES],
        'moved_threshold': round(moved_q, 1),
        'readouts': readouts,
        'moved_share': {LABELS[b]: round(float((np.sqrt(((pos[b] - pos['theta-3B']) ** 2).sum(1)) > MOVED * rms).mean()), 4) for b in SIZES},
        'legends': {
            'domain': legend(domains, DOMAIN_COLORS, meta['domain']),
            'task': legend(tasks, TASK_COLORS, meta['task_group']),
            'type': type_legend,
        },
        'landmarks': [
            {'key': k, 'label': v['label'], 'repo': v['repo'],
             'pos': {s: [int(a) for a in q(p)] for s, p in v['pos'].items()},
             'neighbours': v['neighbours']}
            for k, v in landmarks.items()
        ],
    }
    # Per-label mean pairwise cosine distance in the original 128-d space, all 50,000 networks, exact.
    type_codes = np.where(m_idx == 255, len(top_types), m_idx)
    mj['distances'] = label_distances(
        {LABELS[b]: lat[b] for b in SIZES},
        {'domain': {'names': domains, 'codes': d_idx},
         'task': {'names': tasks, 'codes': t_idx},
         'type': {'names': [x['name'] for x in type_legend], 'codes': type_codes}})
    for mode, per in mj['distances'].items():
        for size, M in per.items():
            if any(v != v for row in M for v in row):
                raise SystemExit(f'empty label in {mode}/{size}')
    (OUT / 'data/map.json').write_text(dump_json(mj))
    print('wrote', OUT / 'data/map.bin', (OUT / 'data/map.bin').stat().st_size, 'bytes;', len(landmarks), 'landmarks')
    render(pos, show, meta, landmarks, center, half)


def dump_json(mj):
    """Indented JSON, but each distance-matrix row on one line."""
    import re
    text = json.dumps(mj, indent=1)
    return re.sub(r'\[\s+((?:-?[\d.]+|null)(?:,\s+(?:-?[\d.]+|null))*)\s+\]',
                  lambda m: '[' + ', '.join(x.strip() for x in m.group(1).split(',')) + ']', text)


def render(pos, show, meta, landmarks, center, half):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from PIL import Image
    p = (pos['theta-3B'][show] - center) / half
    c = [DOMAIN_COLORS[x] for x in meta['domain'][show]]

    def draw(ax, fs):
        ax.set_facecolor('#051e05')
        ax.scatter(p[:, 0], -p[:, 1], s=2.2, c=c, linewidths=0, alpha=0.9)
        for lm in landmarks.values():
            if '3B' in lm['pos']:
                x, y = (lm['pos']['3B'] - center) / half
                ax.scatter([x], [-y], s=26, facecolors='none', edgecolors='#39ff14', linewidths=1.2)
                ax.annotate(lm['label'].split(' (')[0], (x, -y), xytext=(6, 4), textcoords='offset points', color='#e8f5d8', fontsize=fs, family='monospace')
        ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color('#54794a')

    fig = plt.figure(figsize=(9, 9), dpi=100, facecolor='#051e05')
    ax = fig.add_axes([0, 0, 1, 1]); draw(ax, 9)
    tmp = OUT / 'map-3b.tmp.png'
    fig.savefig(tmp, facecolor='#051e05'); plt.close(fig)
    Image.open(tmp).convert('P', palette=Image.ADAPTIVE, colors=64).save(OUT / 'map-3b.png', optimize=True)
    tmp.unlink()

    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor='#012201')
    ax = fig.add_axes([0.52, 0.03, 0.45, 0.94]); draw(ax, 7)
    fig.text(0.05, 0.70, 'A map of 50,000\nneural networks,\nby their weights', color='#c4b48a', fontsize=30, family='monospace', va='top')
    fig.text(0.05, 0.22, 'Placed by Theta (Weight Space Labs).\nSwitch the encoder size and watch what moves.', color='#a99872', fontsize=13, family='monospace')
    fig.text(0.05, 0.08, 'sciphi.pro/vibelog/theta-map', color='#39ff14', fontsize=13, family='monospace')
    og = SITE / 'docs/screenshots/og-theta-map.jpg'
    fig.savefig(og.with_suffix('.png'), facecolor='#012201'); plt.close(fig)
    Image.open(og.with_suffix('.png')).convert('RGB').save(og, quality=85, optimize=True)
    og.with_suffix('.png').unlink()


if __name__ == '__main__':
    main()
