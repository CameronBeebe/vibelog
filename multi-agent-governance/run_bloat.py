"""python3 run_bloat.py --model small --seeds 6 : runs bloat.py arms; JSON per run in results/bloat/."""
import argparse, json, pathlib, concurrent.futures as cf
import bloat as B, commons as C
ap = argparse.ArgumentParser(); ap.add_argument("--model", default="small"); ap.add_argument("--seeds", type=int, default=6)
ap.add_argument("--arms", default=",".join(B.ARMS)); ap.add_argument("--workers", type=int, default=12); a = ap.parse_args()
out = pathlib.Path(__file__).parent / "results" / "bloat"; out.mkdir(parents=True, exist_ok=True)
def one(arm, seed):
    if (out / f"{a.model}__{arm}__{seed}.json").exists():
        return json.loads((out / f"{a.model}__{arm}__{seed}.json").read_text())
    usage = {}
    r = B.run_episode(arm, C.make_llm_agent(C.MODELS[a.model], usage), seed)
    r.update(model=a.model, cost_usd=round(usage.get("cost", 0), 5), calls=usage.get("calls", 0))
    (out / f"{a.model}__{arm}__{seed}.json").write_text(json.dumps(r, indent=1)); return r
with cf.ThreadPoolExecutor(a.workers) as ex:
    tot = 0
    for r in ex.map(lambda j: one(*j), [(x, s) for x in a.arms.split(",") for s in range(a.seeds)]):
        tot += r["cost_usd"]; print(r["model"], r["arm"], r["seed"], r["rules_by_day"], "obsolete_retired", r["obsolete_retired"], flush=True)
print(f"total cost ${tot:.3f}")
