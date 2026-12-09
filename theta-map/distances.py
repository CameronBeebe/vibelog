"""Per-label mean pairwise cosine distance in Theta's original 128-d latent space (exact)."""
import numpy as np


def label_distances(lat, labels):
    """lat: {size: (N, d) vectors}; labels: {mode: {'names': [...], 'codes': (N,) int array}}.

    Returns, per label set, per size, a symmetric matrix M where
      M[i, j] = mean over pairs (a in i, b in j) of (1 - cosine(a, b))   for i != j
      M[i, i] = the same within label i, excluding the zero self-pairs (a == a).
    Exact: the sum of all pairwise dot products of two groups is <sum of group i, sum of group j>.
    """
    out = {}
    for mode, lab in labels.items():
        names = lab['names']
        per_size = {}
        for size, x in lat.items():
            x = np.asarray(x, dtype=np.float64)
            norms = np.linalg.norm(x, axis=1, keepdims=True)
            x = x / np.maximum(norms, 1e-12)
            S = np.stack([x[lab['codes'] == k].sum(0) for k in range(len(names))])
            c = np.array([(lab['codes'] == k).sum() for k in range(len(names))], dtype=np.float64)
            G = S @ S.T
            M = 1 - G / np.outer(c, c)
            for k in range(len(names)):
                M[k, k] = 1 - (G[k, k] - c[k]) / (c[k] * (c[k] - 1)) if c[k] > 1 else np.nan
            per_size[size] = np.round(M, 3).tolist()
        out[mode] = per_size
    return out
