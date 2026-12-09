"""Checks the toy's maths. Run: python test_toy.py   (also works under pytest)"""
import numpy as np

import toy


def close(x, y, tol=1e-6):
    assert abs(x - y) < tol, (x, y)


def test_twist_zero_means_direct_comparison_works():
    c = toy.compare(s=0.0, err=0.0)
    close(c["naive_deg"], c["truth_deg"])
    close(c["transported_deg"], c["truth_deg"])
    a = toy.alignment(s=0.0, err=0.0)
    close(a["none_deg"], 0.0)
    close(a["global_deg"], 0.0)


def test_exact_transport_recovers_the_truth_at_any_twist_and_either_way():
    for s in (0.3, 1.0, 2.0):
        for way in ("short", "long"):
            c = toy.compare(s=s, err=0.0, way=way)
            close(c["transported_deg"], c["truth_deg"])


def test_flat_ring_exact_transport_is_path_independent():
    s, a, b = 1.7, 5, 22
    for way in ("short", "long"):
        steps, _ = toy.path(a, b, way)
        close(float(toy.wrap(toy.transported(a, s, 0.0, steps) - (toy.stored(a, s) + toy.theta(b, s) - toy.theta(a, s)))), 0.0)


def test_naive_comparison_fails_under_twist():
    c = toy.compare(s=1.0, err=0.0)
    assert c["naive_deg"] > 30 and c["transported_deg"] < 5


def test_a_global_rotation_does_not_fix_varying_twist():
    a = toy.alignment(s=1.0, err=0.0)
    assert a["global_deg"] > 0.5 * a["none_deg"]   # barely helps
    close(a["per_node_deg"], 0.0)                  # exact per-node transport removes it


def test_global_rotation_leaves_the_pair_angle_unchanged():
    s = 1.3
    q = toy.alignment(s=s, err=0.0)["q"]
    a, b = 3, 14
    close(float(toy.wrap((toy.stored(b, s) - q) - (toy.stored(a, s) - q))), float(toy.wrap(toy.stored(b, s) - toy.stored(a, s))))


def test_transport_error_grows_with_hops_not_with_twist():
    short = toy.compare(err=6.0, way="short")
    long = toy.compare(err=6.0, way="long")
    assert long["hops"] > short["hops"] and long["transported_deg"] > short["transported_deg"]


def test_default_state_matches_the_page():
    # These are the numbers rendered into the page's first view (vibelog/hilbnets/index.html).
    c = toy.compare()
    assert round(c["truth_deg"], 1) == 2.5 and round(c["naive_deg"], 1) == 76.6 and round(c["transported_deg"], 1) == 4.7
    assert c["hops"] == 11
    a = toy.alignment()
    assert (round(a["none_deg"], 1), round(a["global_deg"], 1), round(a["per_node_deg"], 1)) == (42.0, 35.2, 2.1)


def test_per_node_alignment_wraps_large_transport_errors():
    # Geodesic angle error on S^1 must stay within [0, 180] degrees even for large per-hop errors.
    # At err=180, unwrapped gives ~184.5 deg (over 180); wrapped gives ~82.3 deg.
    a = toy.alignment(s=1.0, err=180.0)
    assert 0.0 <= a["per_node_deg"] <= 180.0
    assert abs(a["per_node_deg"] - 82.319641) < 1e-3


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
