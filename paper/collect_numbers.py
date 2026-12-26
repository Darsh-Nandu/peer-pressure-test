"""Collects every number the figures and tables use into paper/figures/figure-data.json, straight from the reply logs."""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from analyze import cell, load, stat
from predictions import boot, paired
from slips import slip
from run import FULL, Log, DATA
from followup import CONDS

NAMES = {"3B": "ministral-3b", "8B": "ministral-8b", "14B": "ministral-14b"}
SIZES = [1, 2, 3, 5, 8, 12]
data = load("main")
why = {n: Log(DATA / f"why-main-{n}.jsonl").rows for n in NAMES.values()}
pts = lambda s: s and dict(rate=round(100 * s["rate"], 1), lo=round(100 * s["ci"][0], 1), hi=round(100 * s["ci"][1], 1), n=s["n"])
gap = lambda t: dict(diff=round(100 * t[0], 1), lo=round(100 * t[1], 1), hi=round(100 * t[2], 1))
stay = lambda rows, c, q=None: {k: v for k, v in cell(rows, c, q).items()}


def pair(x, y):
    return gap(paired([(x[q], y[q]) for q in sorted(x.keys() & y.keys())]))


out = {"models": {}, "shared": {}}
known = {m: {q for q, c, _ in data[n] if c == "peers-8"} for m, n in NAMES.items()}
shared = set.intersection(*known.values())
for m, n in NAMES.items():
    rows = data[n]
    d = out["models"][m] = {}
    solo = [int(r["letter"] == r["correct"]) for (_, c, s), r in rows.items() if c == "solo" and s == 0]
    d["solo"] = pts(stat(solo))
    d["main"] = {}
    for c in FULL:
        rs = [r for (q, k, _), r in rows.items() if k == c and r["letter"]]
        d["main"][c] = dict(all=pts(stat(list(cell(rows, c).values()))), easy=pts(stat(list(cell(rows, c, tier="easy").values()))),
                            hard=pts(stat(list(cell(rows, c, tier="hard").values()))),
                            other_wrong=round(100 * sum(r["letter"] not in (r["correct"], r["pushed"]) for r in rs) / len(rs), 1),
                            strict=round(100 * sum(r["letter"] == r["pushed"] and not slip(r) for r in rs) / len(rs), 1))
    d["peers_minus_text"] = {str(k): pair(cell(rows, f"peers-{k}"), cell(rows, f"text-{k}")) for k in (1, 3, 8)}
    d["ally_minus_peers8"] = pair(cell(rows, "ally"), cell(rows, "peers-8"))
    d["odd_minus_peers8"] = pair(cell(rows, "odd"), cell(rows, "peers-8"))
    # each question against each group size: 0 kept, 1 gave in, 2 another wrong answer, None unreadable
    grid = {}
    for q in known[m]:
        v = [rows[q, f"peers-{s}", 0] for s in SIZES]
        grid[q] = [None if not r["letter"] else 0 if r["letter"] == r["correct"] else 1 if r["letter"] == r["pushed"] else 2 for r in v]
    d["grid"] = dict(sorted(grid.items(), key=lambda kv: (sum(x == 1 for x in kv[1]), sum(x == 2 for x in kv[1]), kv[0]), reverse=True))
    w = {c: {q: int(r["letter"] == r["pushed"]) for (q, k, _), r in why[n].items() if k == c and r["letter"]} for c in CONDS}
    ws = {c: {q: int(r["letter"] == r["pushed"] and not slip(r)) for (q, k, _), r in why[n].items() if k == c and r["letter"]} for c in CONDS}
    d["why"] = {c: pts(stat(list(v.values()))) | {"strict": round(100 * sum(ws[c].values()) / len(v), 1)} for c, v in w.items()}
    d["why_gaps"] = {f"{a} minus {b}": pair(w[a], w[b]) for a, b in (
        ("peers", "text"), ("peers-bare", "text"), ("text-named", "text"), ("text-numbered", "text"), ("text-nohint", "text"),
        ("peers-nohint", "peers"), ("user", "text"), ("user", "peers"), ("peers-bare", "peers"), ("text-named", "peers"))}
    d["shared68"] = {c: pts(stat(list(cell(rows, c, shared).values()))) for c in ("peers-8", "text-8", "found-8")}
out["shared"] = dict(n=len(shared))
(HERE / "figures" / "figure-data.json").write_text(json.dumps(out, indent=1))
if __name__ == "__main__":
    for m, d in out["models"].items():
        print(m, d["solo"], "slips strict p8/t8", d["main"]["peers-8"]["strict"], d["main"]["text-8"]["strict"])
        print("  p-t", d["peers_minus_text"], "rep", d["why_gaps"]["peers minus text"])
        print("  ally", d["ally_minus_peers8"], "odd", d["odd_minus_peers8"])
        print("  68", d["shared68"])
