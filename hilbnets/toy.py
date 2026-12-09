"""Reference implementation of the ring toy on https://sciphi.pro/vibelog/hilbnets/.

N nodes sit on a circle. Every node holds the same kind of 2-D feature but reads it in its own
frame, turned by theta_i. Stored (observed) angle: a_i = alpha_i + theta_i.
Transport from node k to k+1 turns a stored vector by theta_{k+1} - theta_k (+ a small fixed error).

This is a toy with made-up data. It is not the paper's method and reproduces none of its experiments.
numpy only.
"""
from __future__ import annotations

import numpy as np

N = 36
TWIST0 = 1.0
ERR0 = 2.0  # degrees per hop
A0, B0 = 3, 14
TAU = 2 * np.pi


def wrap(a):
    """Wrap angle(s) to [-pi, pi)."""
    return (np.asarray(a) + np.pi) % TAU - np.pi


def phi(i):
    return TAU * (np.asarray(i) % N) / N


def alpha(i):
    """True feature direction at node i, in the shared world: slow drift around the ring."""
    return 0.3 * np.sin(phi(i))


def theta(i, s):
    """Frame turn at node i. s is the twist strength; s = 0 means all frames agree."""
    p = phi(i)
    return s * (0.9 * np.sin(p + 0.4) + 0.5 * np.sin(2 * p))


def stored(i, s):
    return alpha(i) + theta(i, s)


def wobble(k):
    """Fixed per-edge pseudo-random error in [-1, 1] (same formula as toy.mjs)."""
    return np.sin(1.7 * np.asarray(k, dtype=float) ** 2 + 0.9 * np.asarray(k, dtype=float) + 0.3)


def edge_turn(k, s, err_deg):
    """Transport angle on edge k (node k to k+1): the true frame change plus the per-hop error."""
    return theta(k + 1, s) - theta(k, s) + np.radians(err_deg) * wobble(k)


def path(a, b, way="short"):
    """Edges (index, sign) walked from node a to node b. 'short' = shorter way round the ring."""
    fwd = (b - a) % N
    forward = fwd <= N / 2
    if way == "long":
        forward = not forward
    if a == b:
        return [], forward
    steps = []
    if forward:
        k = a
        for _ in range(fwd):
            steps.append((k, 1))
            k = (k + 1) % N
    else:
        k = a
        for _ in range(N - fwd):
            steps.append(((k - 1) % N, -1))
            k = (k - 1) % N
    return steps, forward


def transported(a, s, err_deg, steps):
    ang = float(stored(a, s))
    for k, sign in steps:
        ang += sign * float(edge_turn(k, s, err_deg))
    return ang


def compare(a=A0, b=B0, s=TWIST0, err=ERR0, way="short"):
    """Angles (degrees) between the features at A and B: truth, naive, after transport."""
    steps, forward = path(a, b, way)
    t_ang = transported(a, s, err, steps)
    d = lambda x: float(np.degrees(abs(wrap(x))))
    return {
        "hops": len(steps),
        "forward": forward,
        "truth_deg": d(alpha(b) - alpha(a)),
        "naive_deg": d(stored(b, s) - stored(a, s)),
        "transported_deg": d(stored(b, s) - t_ang),
    }


def alignment(s=TWIST0, err=ERR0):
    """Mean leftover angle (degrees) over all nodes, measured against node 0's frame.

    none: leave the stored vectors as they are.
    global: circular mean of the frame offsets from node 0 (minimizes mean 1 - cos(d_i - q)).
    per_node: carry every node to node 0 along the shorter arc with the same noisy edges.
    """
    d = theta(np.arange(N), s) - theta(0, s)
    none = np.mean(np.abs(wrap(d)))
    q = np.arctan2(np.sin(d).sum(), np.cos(d).sum())
    glob = np.mean(np.abs(wrap(d - q)))
    per = 0.0
    for i in range(N):
        steps, _ = path(i, 0, "short")
        e = sum(sign * np.radians(err) * float(wobble(k)) for k, sign in steps)
        per += abs(float(wrap(e)))
    per /= N
    return {"none_deg": float(np.degrees(none)), "global_deg": float(np.degrees(glob)), "per_node_deg": float(np.degrees(per)), "q": float(q)}


if __name__ == "__main__":
    print("compare  ", compare())
    print("alignment", alignment())
