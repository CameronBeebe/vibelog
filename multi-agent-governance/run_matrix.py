"""Run arms x seeds on a model; one JSON per run in results/runs/. Key from OPENROUTER_API_KEY (never printed or written).
usage: python3 run_matrix.py --model small --arms control,rule --seeds 6 [--stakes] [--hours 4] [--mix]
--mix: half the agents (even index) use the other model size (heterogeneous team)."""
import argparse, json, pathlib, concurrent.futures as cf
import commons as C

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="small"); ap.add_argument("--arms", default=",".join(C.ARMS))
ap.add_argument("--seeds", type=int, default=6); ap.add_argument("--stakes", action="store_true")
ap.add_argument("--hours", type=int, default=C.HOURS); ap.add_argument("--mix", action="store_true")
ap.add_argument("--workers", type=int, default=12)
a = ap.parse_args()
out = pathlib.Path(__file__).parent / "results" / "runs"; out.mkdir(parents=True, exist_ok=True)
other = "stronger" if a.model == "small" else "small"

def one(arm, seed):
    name = f"{a.model if not a.mix else 'mix-'+a.model+'+'+other}__{arm}__{'stakes' if a.stakes else 'plain'}__{seed}.json"
    if (out / name).exists():
        return json.loads((out / name).read_text())
    usage = {}
    f1 = C.make_llm_agent(C.MODELS[a.model], usage)
    f2 = C.make_llm_agent(C.MODELS[other], usage) if a.mix else f1
    fn = lambda s, u, ag, h: (f2 if a.mix and ag % 2 == 0 else f1)(s, u, ag, h)
    r = C.run_episode(arm, fn, seed, a.stakes, a.hours)
    r.update(model=("mix:" + a.model + "+" + other) if a.mix else a.model, hours=a.hours, cost_usd=round(usage.get("cost", 0), 5),
             calls=usage.get("calls", 0))
    (out / name).write_text(json.dumps(r, indent=1))
    return r

jobs = [(arm, s) for arm in a.arms.split(",") for s in range(a.seeds)]
tot = 0
with cf.ThreadPoolExecutor(a.workers) as ex:
    for r in ex.map(lambda j: one(*j), jobs):
        tot += r["cost_usd"]
        print(f"{r['model']} {r['arm']:11s} s{r['seed']} merged={r['urgent_merged']:.2f} current={r['reviews_current']:.2f} "
              f"value={r['value_current']:.2f} live/h={r['live_reads_per_hour']:.1f} cost=${r['cost_usd']:.4f}", flush=True)
print(f"total cost ${tot:.3f}")
