"""Turn results/runs/*.json into the small files the sciphi.pro page loads.

    python3 build_page_data.py /path/to/sciphi-pro/vibelog/freehand

Writes <page dir>/data/results.json and replaces the static results table and the two default cards between the
`results-table` and `cards` markers of <page dir>/index.html, so the page shows the same numbers with JS off.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
RUNS = HERE / "results" / "runs"
TASK_TITLES = {"bugfix": "Fix a failing test", "logs": "Answer from a big log", "build": "Run a 30-second build"}
SIZE_LABELS = {"small": "gemini-3.1-flash-lite", "stronger": "gemini-3.8-flash"}
STEP_TEXT, STEP_OUT, MAX_STEPS = 150, 170, 16


def trim(s: str, n: int) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def load_runs() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(RUNS.glob("*.json"))]


def summarise(runs: list[dict]) -> dict:
    cells: dict[str, dict] = {}
    for r in runs:
        key = f"{r['task']}|{r['size']}|{r['harness']}"
        cells.setdefault(key, []).append(r)
    out = {}
    for key, rs in sorted(cells.items()):
        rs.sort(key=lambda r: r["rep"])
        n = len(rs)
        out[key] = {
            "n": n,
            "passed": sum(r["success"] for r in rs),
            "mean_cost": sum(r["cost_usd"] for r in rs) / n,
            "mean_turns": sum(r["turns"] for r in rs) / n,
            "mean_seconds": sum(r["seconds"] for r in rs) / n,
            "total_cost": sum(r["cost_usd"] for r in rs),
            "runs": [{
                "rep": r["rep"], "ok": r["success"], "why": trim(r["why"], 90), "status": r["status"],
                "cost": r["cost_usd"], "turns": r["turns"], "calls": r["tool_calls"], "seconds": r["seconds"],
                "steps": [{"k": s["k"], "t": trim(s.get("t", ""), STEP_TEXT), "o": trim(s.get("out", ""), STEP_OUT),
                           "c": s.get("cost", 0)} for s in r["steps"][:MAX_STEPS]],
                "cut": max(0, len(r["steps"]) - MAX_STEPS),
            } for r in rs],
        }
    return out


def cents(x: float) -> str:
    return f"{x * 100:.2f}¢" if x < 0.1 else f"${x:.2f}"


def table_html(cells: dict) -> str:
    rows = []
    for task, title in TASK_TITLES.items():
        for size, model in SIZE_LABELS.items():
            tds = []
            for h in ("minimal", "scaffolded"):
                c = cells.get(f"{task}|{size}|{h}")
                tds.append(f'<td data-cell="{task}|{size}|{h}">{c["passed"]}/{c["n"]} · {cents(c["mean_cost"])}</td>' if c
                           else "<td>–</td>")
            rows.append(f'          <tr><th scope="row">{html.escape(title)}</th><td>{html.escape(model)}</td>{tds[0]}{tds[1]}</tr>')
    return "\n".join(rows)


DEFAULT = ("build", "stronger")
CARD_TITLES = {"minimal": "Bare (Freehand-style)", "scaffolded": "Scaffolded"}


def cards_html(cells: dict) -> str:
    """The two cards for the default selection, so the numbers are in the static HTML."""
    out = []
    for h, title in CARD_TITLES.items():
        c = cells[f"{DEFAULT[0]}|{DEFAULT[1]}|{h}"]
        out.append(f'        <div class="fh-card" data-h="{h}"><h3>{title}</h3><p class="big">{c["passed"]}/{c["n"]}</p>'
                   f'<p class="sub">passed</p><p class="mid">{cents(c["mean_cost"])}</p>'
                   f'<p class="sub">average cost per run</p></div>')
    return "\n".join(out)


def main(page_dir: Path) -> None:
    runs = load_runs()
    cells = summarise(runs)
    data = {"models": SIZE_LABELS, "tasks": TASK_TITLES, "cells": cells,
            "total_cost_usd": round(sum(r["cost_usd"] for r in runs), 4), "runs": len(runs)}
    (page_dir / "data").mkdir(parents=True, exist_ok=True)
    (page_dir / "data" / "results.json").write_text(json.dumps(data, separators=(",", ":")))
    idx = page_dir / "index.html"
    if idx.exists():
        src = idx.read_text()
        new = re.sub(r"(<!-- results-table:start -->).*?(<!-- results-table:end -->)",
                     lambda m: m.group(1) + "\n" + table_html(cells) + "\n          " + m.group(2), src, flags=re.S)
        new = re.sub(r"(<!-- cards:start -->).*?(<!-- cards:end -->)",
                     lambda m: m.group(1) + "\n" + cards_html(cells) + "\n        " + m.group(2), new, flags=re.S)
        idx.write_text(new)
    print(f"{len(runs)} runs, ${data['total_cost_usd']:.3f} total -> {page_dir / 'data' / 'results.json'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
