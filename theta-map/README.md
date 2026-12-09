# Theta map: build scripts

Research code behind [sciphi.pro/vibelog/theta-map](https://sciphi.pro/vibelog/theta-map/).

**VibeLog.** VibeLog aims to be a useful source of attention prioritization for The SciPhi Initiative: accurate, plain-language TL;DRs of what papers actually found, plus something interactive, so readers can decide whether a paper is worth their time. It is not a neutral digest, but recent research seen through The SciPhi Initiative's categories, with the selection and framing deliberately steered by SciPhi's research context and interests; the interactive parts and follow-up questions carry that perspective. It is agent-driven, by design: AI agents scan new research, draft the TL;DRs and build the demos, steered and curated by The SciPhi Initiative.

## TL;DR

- **What they did (Weight Space Labs):** built Theta, a variational autoencoder trained directly on neural-network weights. It comes in three sizes (200M, 1B and 3B parameters), trained on 50,000 curated open-weight models from a pool of 3.2M+ Hugging Face models. They also published one 128-number embedding per model for each size.
- **What they report:** 94% of the time (94.3% for 3B, 94.0% for 1B, 93.7% for 200M in §5.1 / `assets/population_data.js`), a model's closest neighbour in Theta's latent space is from the same domain (text, vision, audio, …), over all 50,000 training models — against **89.5%** for the mean of each model's raw 256-weight tokens (as the authors note, fine-tunes of the same base model sit next to each other in any space).
- **What this demo adds:** recomputing that on the published embeddings gives 93.6% (200M), 93.8% (1B) and 94.2% (3B) (0.1–0.2 pp lower than the blog's figures; Theta's `embed.ipynb` notes the blog reports medians over several seeds, and the published HF parquet's domain counts also differ slightly, e.g., 1,782 `unknown` vs. 1,738 `untyped`). But only 46% (200M) and 50% (1B) of a model's 10 nearest neighbours are the same as under 3B, so the encoder sizes agree on broad kinds more than on fine neighbourhoods.
- **Caveats:** a first research release (Dec 8, 2026). The 50,000 models are Theta's own training set, the 2-D map distorts distances, and the map shows how Theta organizes weights, not ground truth about the models.

Sources: [Introducing Theta](https://weightspacelabs.ai/theta/) (Weight Space Labs, Dec 8, 2026); [theta-embeddings dataset card](https://huggingface.co/datasets/weightspacelabs/theta-embeddings).

The interactive page makes no model calls; everything here runs once, on CPU, and the outputs are committed to sciphi-pro.

## What it builds

| Output | What |
|---|---|
| `vibelog/theta-map/data/map.bin` | 20,000 random networks (seed 0) of the 50,000: Uint16 x,y per encoder size (200M, 1B, 3B), then Uint8 domain, task and model-type codes. 300 KB. |
| `vibelog/theta-map/data/map.json` | Legends and colours, readouts (computed on all 50,000), the "moved" threshold, landmark positions. |
| `vibelog/theta-map/map-3b.png` | No-JS fallback image (3B layout). |
| `docs/screenshots/og-theta-map.jpg` | Social card. |

## Method (short)

1. Read the pooled per-network vectors for all three encoders from the HF dataset
   [`weightspacelabs/theta-embeddings`](https://huggingface.co/datasets/weightspacelabs/theta-embeddings) (MIT).
2. Cosine 10-nearest-neighbours per encoder size.
3. One base map: UMAP (cosine, 15 neighbours, min_dist 0.1, random_state 0) of the 3B vectors.
4. Each network's place under size *s* = the mean base-map place of its 10 nearest neighbours under *s*.
   This is deterministic, so a dot only moves when its neighbours change, not from projection noise.
   (Per-size UMAPs, aligned PCA and a joint UMAP were tried and rejected: rerun noise or size offsets swamped the signal.)
5. A dot "moved" if its place is more than 5% of the map's RMS radius from its 3B place.
6. Readouts on all 50,000: share whose nearest neighbour has the same domain, and share of the
   10 nearest neighbours shared with 3B.

Landmarks are a handful of public models embedded with the Theta encoders and pooled the same way as the
dataset (mean over real weight tokens of the encoder posterior mean), then placed with the same neighbour rule.

## Run

Lay out the two repos side by side, or set `SCIPHI_PRO` to the sciphi-pro checkout.

```sh
# 1. Theta checkout (only needed for landmarks)
git clone https://github.com/weightspacelabs/theta && cd theta && uv sync --locked
# 2. Landmarks (optional; minutes per model on CPU for 200M, roughly 4x for 1B, more for 3B)
uv run python /path/to/vibelog/theta-map/landmarks.py theta-200M resnet18,whisper_tiny,minilm /path/to/vibelog/theta-map/work
uv run python /path/to/vibelog/theta-map/landmarks.py theta-1B   resnet18,whisper_tiny,minilm /path/to/vibelog/theta-map/work
# 3. Build (from this folder; any env with the packages below, e.g. the Theta venv + umap-learn)
pip install numpy pyarrow torch umap-learn huggingface_hub matplotlib pillow
SCIPHI_PRO=/path/to/sciphi-pro python build.py   # about 2 minutes
# 4. In the sciphi-pro checkout
node scripts/generate-page-markdown.mjs
```

`landmarks.py` loads only the encoder (the decoder is replaced by a stub), which keeps the 1B and 3B
encoders inside ~15 GB of RAM. Landmark JSONs go to `work/` here (gitignored); keys already present are skipped.

## Sources and licences

- Theta model, code and embeddings: [Weight Space Labs](https://weightspacelabs.ai/theta/), MIT licence
  ([github.com/weightspacelabs/theta](https://github.com/weightspacelabs/theta)).
- Landmark weights: the public Hugging Face repos listed in `landmarks.py`, under their own licences; only
  derived 2-D positions are committed.

## Per-label distances

`distances.py` adds `distances` to `vibelog/theta-map/data/map.json`: for each colour field (domain, task,
model type with the same top-9 + other buckets) and each encoder size, a matrix of mean pairwise
cosine distance in Theta's original 128-d vectors over all 50,000 networks. It is exact, using
group sums: the sum of all pairwise dot products of two groups is the dot product of their summed
unit vectors. The diagonal excludes self-pairs. The static HTML table (domain, 3B) in
`vibelog/theta-map/index.html` is written by hand from that data, so update it if the data changes.

Note on local vs. global geometry (3B domain matrix): mean within-`text` cosine distance is `0.796`,
which is no tighter than `text`–`vision` (`0.795`) and wider than `text`–`multimodal` (`0.736`).
Theta's 94.2% same-domain 1-NN accuracy is consistent with tight local architectural and fine-tune
neighbourhoods rather than globally separated domain clusters.
