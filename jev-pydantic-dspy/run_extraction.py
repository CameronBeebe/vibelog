"""Generate-then-judge run: cheap model extracts, Pydantic checks shape, Jev checks meaning."""
import asyncio, json, time
from pathlib import Path
import extraction as X

OUT = Path(__file__).parent / "results"

async def main():
    notes = {c["id"]: c["note"] for c in X.DATA["cases"]}
    t = time.perf_counter()
    gens = await asyncio.gather(*(X.extract(c["note"]) for c in X.DATA["cases"]))
    gen_wall = time.perf_counter() - t
    rows = []
    for c, g in zip(X.DATA["cases"], gens):
        rows.append({"id": c["id"], **g, "schema_valid": X.schema_ok(g["extraction"]),
                     "matches_gold": X.matches_gold(g["extraction"], c["gold"]), "gold": c["gold"]})
    judged = await asyncio.gather(*(X.judge(notes[r["id"]], r["extraction"]) for r in rows))
    for r, j in zip(rows, judged):
        r["jev"] = j
    flawed = []
    fj = await asyncio.gather(*(X.judge(notes[f["case"]], f["extraction"]) for f in X.DATA["flawed"]))
    for f, j in zip(X.DATA["flawed"], fj):
        flawed.append({**f, "schema_valid": X.schema_ok(f["extraction"]), "jev": j})
    gold_j = await asyncio.gather(*(X.judge(c["note"], c["gold"]) for c in X.DATA["cases"]))
    gold = [{"id": c["id"], "jev": j} for c, j in zip(X.DATA["cases"], gold_j)]
    OUT.mkdir(exist_ok=True)
    (OUT / "extraction_runs.json").write_text(json.dumps({"gen_model": X.GEN_MODEL, "gen_wall_seconds": gen_wall,
        "generated": rows, "flawed": flawed, "gold": gold}, indent=1))
    for r in rows:
        print(r["id"], "schema", r["schema_valid"], "gold-match", r["matches_gold"], json.dumps(r["extraction"]),
              {k: round(r["jev"][k], 2) for k in X.RULES}, "retries", r["requests"], "cost", r["cost"])
    print("-- flawed")
    for f in flawed:
        print(f["id"], "schema", f["schema_valid"], {k: round(f["jev"][k], 2) for k in X.RULES})
    print("-- gold")
    for g in gold:
        print(g["id"], {k: round(g["jev"][k], 2) for k in X.RULES})

asyncio.run(main())
