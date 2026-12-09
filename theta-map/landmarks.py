"""Embed a few known models with Theta and pool them like the population table.

Usage (from a checkout of github.com/weightspacelabs/theta with `uv sync --locked`, CPU is fine):
  uv run python /path/to/landmarks.py theta-200M resnet18,whisper_tiny OUT_DIR

The pooled vector is the mean, over all real (unpadded) weight tokens, of the encoder's posterior mean,
the same pooling as the theta-embeddings dataset (see the Theta repo's notebooks/embed.ipynb).
Writes OUT_DIR/landmarks-<backbone>.json and skips keys already in it.
"""
import os, sys, time, json, gc, torch, numpy as np
from torch import nn
from safetensors.torch import load_file
from huggingface_hub import hf_hub_download
from theta import WeightSpacePipeline

CANDIDATES = {
  # key: (label, repo, filename, repo_type)
  'resnet18_cifar10_zoo': ('ResNet-18 on CIFAR-10 (WSL eval zoo; not in Theta’s training set)', 'weightspacelabs/eval-zoo-resnet18-cifar10', None, 'dataset'),
  'resnet18': ('ResNet-18 (Microsoft)', 'microsoft/resnet-18', 'model.safetensors', 'model'),
  'whisper_tiny': ('Whisper tiny (OpenAI)', 'openai/whisper-tiny', 'model.safetensors', 'model'),
  'minilm': ('all-MiniLM-L6-v2 (sentence embeddings)', 'sentence-transformers/all-MiniLM-L6-v2', 'model.safetensors', 'model'),
  'distilgpt2': ('DistilGPT-2', 'distilbert/distilgpt2', 'model.safetensors', 'model'),
  'gpt2': ('GPT-2 small (OpenAI)', 'openai-community/gpt2', 'model.safetensors', 'model'),
  'smollm2_135m': ('SmolLM2-135M', 'HuggingFaceTB/SmolLM2-135M', 'model.safetensors', 'model'),
  'distilbert': ('DistilBERT base', 'distilbert/distilbert-base-uncased', 'model.safetensors', 'model'),
  'vit_base': ('ViT-Base/16 (Google)', 'google/vit-base-patch16-224', 'model.safetensors', 'model'),
}

class SD(nn.Module):
    def __init__(self, sd): super().__init__(); self._sd = sd
    def state_dict(self, *a, **k): return self._sd

def load_sd(key):
    label, repo, fn, rt = CANDIDATES[key]
    if key == 'resnet18_cifar10_zoo':
        from datasets import load_dataset
        rows = load_dataset(repo, split='test')
        model0 = [r for r in rows if r['model'] == 'model_00']
        row = max(model0, key=lambda r: r['epoch'])
        fn = row['checkpoint']
    p = hf_hub_download(repo, fn, repo_type=rt)
    sd = load_file(p)
    return {k: v.float() if v.is_floating_point() else v for k, v in sd.items()}

def pooled(pipe, sd, batch_size=8):
    m = SD(sd)
    enc = pipe.encode(m, batch_size=batch_size)
    windows = pipe.prepare_state(enc.state_dict)
    valid = [w.mask.any(dim=-1) for w in windows]
    z = torch.cat([l[k].float() for l, k in zip(enc.latents, valid)])
    return z.mean(0).numpy(), int(z.shape[0])

if __name__ == '__main__':
    backbone, keys = sys.argv[1], sys.argv[2].split(',')
    out_dir = sys.argv[3] if len(sys.argv) > 3 else 'work'
    os.makedirs(out_dir, exist_ok=True)
    out = f'{out_dir}/landmarks-{backbone}.json'
    try:
        with open(out) as fh:
            res = json.load(fh)
    except FileNotFoundError:
        res = {}
    pipe = WeightSpacePipeline.from_pretrained(f'weightspacelabs/{backbone}').to('cpu')
    stub = nn.Module(); stub.output_layer = pipe.model.autoencoder.encoder.output_layer
    pipe.model.autoencoder.decoder = stub; gc.collect()  # encoder only, frees memory
    torch.set_num_threads(8)
    for key in keys:
        if key in res: continue
        try:
            sd = load_sd(key)
            pipe.lape_resolver.resolve(sd)  # fail fast on missing LAPE
            t = time.time(); vec, n = pooled(pipe, sd)
            res[key] = {'label': CANDIDATES[key][0], 'repo': CANDIDATES[key][1], 'tokens': n, 'seconds': round(time.time() - t, 1), 'latent': vec.tolist()}
            print(backbone, key, n, 'tokens', res[key]['seconds'], 's', flush=True)
        except Exception as e:
            print(backbone, key, 'FAILED', type(e).__name__, str(e)[:200], flush=True)
        with open(out, 'w') as fh:
            json.dump(res, fh)
