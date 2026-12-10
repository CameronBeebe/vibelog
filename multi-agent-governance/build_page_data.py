"""Build the small JSON the sciphi.pro page loads (data/results.json) from results/summary.json, results/runs and results/bloat.
python3 build_page_data.py [out_path]   (default: results/page_data.json)"""
import json, sys, glob, pathlib, statistics
import bloat as B, commons as C
here = pathlib.Path(__file__).parent
s = json.load(open(here / "results/summary.json"))
TEAM = {"small": "small", "stronger": "stronger", "mix:small+stronger": "mixed"}
r1 = lambda x: round(x, 4)
commons = {}
for m in s["commons"]:
    key = f"{TEAM[m['model']]}|{m['setting']}|{m['arm']}"
    commons[key] = dict(n=m["n"], merged=r1(m["urgent_merged"]), merged_ci=[r1(x) for x in m["merged_ci"]],
                        current=r1(m["reviews_current"]), current_ci=[r1(x) for x in m["current_ci"]],
                        value=r1(m["value_current"]), value_ci=[r1(x) for x in m["value_ci"]],
                        live_per_hour=round(m["live_reads_per_hour"], 2), cost_per_run=round(m["cost_usd"], 4))
bloat = {}
for arm in B.ARMS:
    runs = [json.load(open(f)) for f in sorted(glob.glob(str(here / f"results/bloat/small__{arm}__*.json")))]
    curves = [[len(B.START)] + r["rules_by_day"] for r in runs]
    bloat[arm] = dict(n=len(runs), mean=[round(statistics.mean(c[d] for c in curves), 2) for d in range(len(curves[0]))],
                      runs=curves, adds=round(statistics.mean(r["adds"] for r in runs), 2),
                      deletes=round(statistics.mean(r["deletes"] for r in runs), 2),
                      obsolete_gone=sum(r["obsolete_retired"] for r in runs),
                      final_ci=[round(x, 2) for x in next(b["final_ci"] for b in s["bloat"] if b["arm"] == arm)])
out = dict(models={"small": C.MODELS["small"], "stronger": C.MODELS["stronger"]},
           commons_scale=dict(agents=C.N_AGENTS, pool=C.POOL, hours=C.HOURS, reviews=C.REVIEWS, merges=C.MERGES, stale=C.STALE_P),
           bloat_scale=dict(agents=B.AGENTS, days=B.DAYS, start_rules=len(B.START), budget=B.BUDGET, notice_day=B.NOTICE_DAY,
                            sunset_days=B.SUNSET_DAYS),
           commons_text={k: C.ARM_TEXT[k] for k in C.ARMS}, bloat_text={k: B.ARM_TEXT[k] for k in B.ARMS},
           bloat_start=B.START, market=dict(v_merge=C.V_MERGE, stale_cost=C.STALE_COST, price_start=C.posted_price(C.POOL, C.N_AGENTS * C.MERGES),
                                             price_end=C.posted_price(C.POOL - C.N_AGENTS * C.MERGES, C.N_AGENTS * C.MERGES), p_high=C.P_HIGH, high=C.HIGH),
           gateway=dict(reserve_for_merges=C.N_AGENTS * C.MERGES, live_read_cap_per_team=(C.POOL - C.N_AGENTS * C.MERGES) // C.N_AGENTS),
           commons=commons, bloat=bloat)
path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here / "results/page_data.json"
path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print("wrote", path.name, len(commons), "commons cells,", len(bloat), "bloat arms")
