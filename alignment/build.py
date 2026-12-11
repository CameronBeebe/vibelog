"""Rebuild the VibeLog switchboard from the pinned paired full-text ratings."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

REVISION = "82ac8c28f7de288c33fedfbce35da8c27f9a55e1"
URL = (f"https://raw.githubusercontent.com/CameronBeebe/alignment/{REVISION}/"
       "studies/intervention-map/results/alignment-word-expansion/study.csv")
CHECKSUM = "d0ef6f3f6ed441c7f208967913621e7514c61edaeddaad807b283c857f5cf1bf"
JUDGES = ("jev", "qwen")


def yes(row, judge, key):
    value = row[judge + "_" + key]
    if judge == "qwen":
        if value not in ("True", "False"):
            raise ValueError("Invalid Qwen answer")
        return value == "True"
    return float(value) >= 0.5


def included(row, gate):
    if gate == "both":
        return all(included(row, m) for m in JUDGES)
    return yes(row, gate, "behavior_alignment") and yes(row, gate, "authors_claim_alignment")


def estimate(rows, gate, judge, weighted):
    selected = [r for r in rows if included(r, gate)]
    weights = [int(r["N_h"]) / int(r["n_h"]) if weighted else 1 for r in selected]

    def share(key):
        return sum(w for w, row in zip(weights, selected) if yes(row, judge, key)) / sum(weights)

    p, r = share("parameter_focus"), share("runtime_focus")
    return {"n": len(selected), "updates": round(100*p, 6), "runtime": round(100*r, 6),
            "gap": round(100*(p-r), 6)}


def build(raw):
    if hashlib.sha256(raw).hexdigest() != CHECKSUM:
        raise ValueError("Expected the pinned study table")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    assert len(rows) == len({row["paper_id"] for row in rows}) == 1571
    data = {}
    for mode in ("weighted", "sample"):
        data[mode] = {}
        for gate in ("jev", "qwen", "both"):
            data[mode][gate] = {m: estimate(rows, gate, m, mode == "weighted") for m in JUDGES}
    w = data["weighted"]
    assert [w[k]["jev"]["n"] for k in ("jev", "qwen", "both")] == [548, 847, 525]
    assert round(w["jev"]["jev"]["gap"], 1) == 29.7
    assert round(w["qwen"]["qwen"]["gap"], 1) == 67.6
    assert round(w["both"]["jev"]["gap"], 1) == 29.1
    assert round(w["both"]["qwen"]["gap"], 1) == 59.5
    return {"source": REVISION, "sha256": CHECKSUM, "views": data}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Local copy of study.csv for offline use")
    parser.add_argument("--out", type=Path, default=Path("views.json"))
    args = parser.parse_args()
    raw = args.csv.read_bytes() if args.csv else urlopen(URL, timeout=60).read()
    args.out.write_text(json.dumps(build(raw), indent=2) + "\n", encoding="utf-8")
