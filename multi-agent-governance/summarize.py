"""Aggregate results/runs and results/bloat into results/summary.json and print tables. Mean and a bootstrap 95% CI over seeds."""
import json, glob, random, statistics, collections, pathlib
here = pathlib.Path(__file__).parent

def ci(xs, n=2000):
    if len(xs) < 2: return (xs[0], xs[0]) if xs else (None, None)
    rng = random.Random(0); ms = sorted(statistics.mean(rng.choices(xs, k=len(xs))) for _ in range(n))
    return ms[int(.025 * n)], ms[int(.975 * n) - 1]

rows = collections.defaultdict(list)
for f in glob.glob(str(here / "results/runs/*.json")):
    r = json.load(open(f)); rows[(r["model"], "stakes" if r["stakes"] else "plain", r["arm"])].append(r)
summary = {"commons": [], "bloat": []}
print("model | setting | arm | n | urgent merged | reviews current | value-weighted | live reads/h | pool left before merges | $/run")
for k in sorted(rows):
    rs = rows[k]; g = lambda key: [x[key] for x in rs]
    m = {key: statistics.mean(g(key)) for key in ("urgent_merged", "reviews_current", "value_current", "live_reads_per_hour",
                                                   "pool_left_before_merges", "cost_usd")}
    m.update(model=k[0], setting=k[1], arm=k[2], n=len(rs), merged_ci=ci(g("urgent_merged")), current_ci=ci(g("reviews_current")),
             value_ci=ci(g("value_current")), parse_fail=sum(g("parse_fail")), refused=sum(g("refused")))
    summary["commons"].append(m)
    print(f"{k[0]} | {k[1]} | {k[2]} | {len(rs)} | {m['urgent_merged']:.2f} {tuple(round(x,2) for x in m['merged_ci'])} | "
          f"{m['reviews_current']:.2f} | {m['value_current']:.2f} | {m['live_reads_per_hour']:.1f} | {m['pool_left_before_merges']:.1f} | {m['cost_usd']:.4f}")
b = collections.defaultdict(list)
for f in glob.glob(str(here / "results/bloat/*.json")):
    r = json.load(open(f)); b[(r["model"], r["arm"])].append(r)
print("\nbloat: model | arm | n | final rules (mean, ci) | adds | deletes | obsolete rule retired | $/run")
for k in sorted(b):
    rs = b[k]; fin = [x["final_rules"] for x in rs]
    m = dict(model=k[0], arm=k[1], n=len(rs), final_rules=statistics.mean(fin), final_ci=ci(fin), adds=statistics.mean(x["adds"] for x in rs),
             deletes=statistics.mean(x["deletes"] for x in rs), obsolete_retired=sum(x["obsolete_retired"] for x in rs),
             mean_curve=[statistics.mean(x["rules_by_day"][d] for x in rs) for d in range(len(rs[0]["rules_by_day"]))],
             cost_usd=statistics.mean(x["cost_usd"] for x in rs), parse_fail=sum(x["parse_fail"] for x in rs))
    summary["bloat"].append(m)
    print(f"{k[0]} | {k[1]} | {len(rs)} | {m['final_rules']:.1f} {tuple(round(x,1) for x in m['final_ci'])} | {m['adds']:.1f} | {m['deletes']:.1f} | "
          f"{m['obsolete_retired']}/{len(rs)} | {m['cost_usd']:.4f}")
(here / "results/summary.json").write_text(json.dumps(summary, indent=1))
