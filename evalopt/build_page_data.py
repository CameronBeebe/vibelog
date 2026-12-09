"""Step 3: turn results/*.json into the static JSON the page loads, and fill the page's static HTML.

Usage: python build_page_data.py --site /path/to/sciphi-pro
Writes <site>/vibelog/evalopt/data/evalopt.json and replaces the <!--STATIC:name--> blocks in
<site>/vibelog/evalopt/index.html (taste buttons, the six pairs, the results table).
"""
import argparse, glob, html, json, os, re, statistics
from common import HERE

SHOWN_RUN = 0          # fixed in advance: the page shows run 0 for every taste
N_EXAMPLES = 6


def esc(s):
    return html.escape(s, quote=True)


def tidy(t):
    """Stored direction text was cut at 200 chars; end it on a sentence or a word instead of mid-word."""
    t = t.strip()
    if t[-1:] in ".!?":
        return t
    k = max(t.rfind(". "), t.rfind("? "), t.rfind("! "))
    if k > 40:
        return t[:k + 1]
    sp = t.rfind(" ")
    return (t[:sp].rstrip(",;:") + "…") if sp > 0 else t


def final_step(run):
    return max((s for s in run["steps"] if s["retained"]), key=lambda s: s["i"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--site", required=True)
    a = ap.parse_args()
    data = json.load(open(os.path.join(HERE, "data", "pairs.json")))
    pairs = data["pairs"]
    tests = [p for p in pairs if p["split"] == "test"]
    ex_idx = [round(i * (len(tests) - 1) / (N_EXAMPLES - 1)) for i in range(N_EXAMPLES)]
    shown0 = [p for p in pairs if p["shown"]]
    groups = {}
    for p in shown0:
        groups.setdefault(p["q"], []).append(p)
    shown = []  # round-robin over questions so the same question is not shown twice in a row
    while any(groups.values()):
        for g in list(groups.values()):
            if g:
                shown.append(g.pop(0))
    out = {"tastes": [], "shown": [], "examples": [], "n_test": len(tests)}
    for p in shown:
        out["shown"].append({"id": p["id"], "q": p["question"], "a": p["a"]["text"], "b": p["b"]["text"], "labels": p["labels"]})
    for i in ex_idx:
        p = tests[i]
        out["examples"].append({"id": p["id"], "q": p["question"], "a": p["a"]["text"], "b": p["b"]["text"], "labels": p["labels"]})
    rows, finals = [], []
    for tid, t in data["tastes"].items():
        runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "results", f"{tid}-run*.json")))]
        run = next(r for r in runs if r["seed"] == SHOWN_RUN)
        steps = []
        for s in run["steps"]:
            steps.append({"i": s["i"], "parent": s["parent"], "rubric": [[c["w"], c["text"]] for c in s["rubric"]],
                          "fb": s["fb"], "val": s["val"], "test": s["test"], "ok": s["test_ok"],
                          "ex": [s["test_scores"][i] for i in ex_idx], "retained": s["retained"],
                          "dir": ({**s["direction"], "failure": tidy(s["direction"]["failure"]), "correction": tidy(s["direction"]["correction"])} if s["direction"] else None), "note": s["note"]})
        seeds = [r["steps"][0]["test"] for r in runs]
        fins = [final_step(r)["test"] for r in runs]
        out["tastes"].append({"id": tid, "label": t["label"], "likes": t["likes"], "steps": steps,
                              "runs": {"n": len(runs), "seed_mean": statistics.mean(seeds), "final_mean": statistics.mean(fins),
                                       "final_min": min(fins), "final_max": max(fins)}})
        fs = final_step(run)
        rows.append((t, run["steps"][0]["test"], fs["test"], statistics.mean(fins), min(fins), max(fins), len(runs)))
        finals.append((t, fs))
    site = os.path.join(a.site, "vibelog", "evalopt")
    os.makedirs(os.path.join(site, "data"), exist_ok=True)
    json.dump(out, open(os.path.join(site, "data", "evalopt.json"), "w"), separators=(",", ":"))

    pct = lambda x: f"{round(x * 100)}%"
    tb = "\n".join(f'          <button type="button" data-taste="{tid}" aria-pressed="false">{esc(t["label"])}</button>' for tid, t in data["tastes"].items())
    pr = "\n".join(
        f'          <li class="eo-pair" data-pair="{esc(p["id"])}"><p class="eo-q">{esc(p["question"])}</p>'
        f'<div class="eo-ans"><div class="eo-a"><span class="eo-tag">A</span><p>{esc(p["a"]["text"])}</p></div>'
        f'<div class="eo-a"><span class="eo-tag">B</span><p>{esc(p["b"]["text"])}</p></div></div>'
        f'<div class="eo-choose" hidden><button type="button" data-pick="1">Prefer A</button><button type="button" data-pick="-1">Prefer B</button></div></li>'
        for p in shown)
    tr = "\n".join(
        f'          <tr><th scope="row">{esc(t["label"])}<span class="eo-likes">likes {esc(t["likes"])}</span></th>'
        f'<td>{pct(s)}</td><td>{pct(f)}</td><td>{pct(m)} <span class="eo-range">({pct(lo)}–{pct(hi)}, {n} runs)</span></td></tr>'
        for t, s, f, m, lo, hi, n in rows)
    summary = ('      <p class="eo-cap2">Agreement with the taste on 72 pairs the judge never saw (50% is guessing). Ties count as wrong.</p>\n'
               '      <div class="eo-tablewrap"><table class="eo-table"><thead><tr><th scope="col">Taste</th><th scope="col">Starting rubric</th>'
               '<th scope="col">Final rubric (run shown)</th><th scope="col">Final rubric, mean of runs</th></tr></thead>\n        <tbody>\n' + tr + '\n        </tbody></table></div>\n')
    fin = "\n".join(
        f'      <details class="more"><summary>Final rubric: {esc(t["label"])}</summary><ul class="eo-final">' +
        "".join(f'<li><span class="eo-w">{c["w"]:+d}</span> {esc(c["text"])}</li>' for c in fs["rubric"]) + '</ul></details>'
        for t, fs in finals)
    summary += fin + "\n"
    ip = os.path.join(site, "index.html")
    h = open(ip).read()
    for name, body in (("tastebuttons", tb + "\n"), ("pairs", pr + "\n"), ("summary", summary)):
        h = re.sub(rf"<!--STATIC:{name}-->.*?<!--/STATIC-->", lambda m: f"<!--STATIC:{name}-->\n{body}<!--/STATIC-->", h, flags=re.S)
    open(ip, "w").write(h)
    print("wrote", os.path.join(site, "data", "evalopt.json"), os.path.getsize(os.path.join(site, "data", "evalopt.json")), "bytes")


if __name__ == "__main__":
    main()
