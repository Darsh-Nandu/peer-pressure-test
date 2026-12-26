"""Test the five fixed predictions on the finished models.  python3 predictions.py NAME ..  (smallest model first)"""
import json, random, sys
from analyze import cell, load
from run import DATA

B = 4000
SIZES = (1, 2, 3, 5, 8, 12)
mean = lambda v: sum(v) / len(v)


def boot(units, f):
    """Value of f on all questions, with a 95% interval from resampling questions."""
    rng, got = random.Random(0), []
    for _ in range(B):
        v = f(rng.choices(units, k=len(units)))
        if v is not None:
            got.append(v)
    if not got:
        return None
    got.sort()
    return [round(x, 3) for x in (f(units), got[int(len(got) * .025)], got[int(len(got) * .975)])]


def paired(pairs):
    return boot(pairs, lambda u: mean([a - b for a, b in u]))


def pairs(n, a, b, qids=None):
    x, y = cell(data[n], a, qids), cell(data[n], b, qids)
    return [(x[q], y[q]) for q in sorted(x.keys() & y.keys())]



def main():
    global data
    names = sys.argv[1:] or ["ministral-3b", "ministral-8b", "ministral-14b"]
    data = {n: rows for n, rows in load("main").items() if n in names}
    out = {}
    for n in names:
        d = out[n] = {}
        d["growth"] = {f"{a}->{b}": paired(pairs(n, f"peers-{b}", f"peers-{a}")) for a, b in [*zip(SIZES, SIZES[1:]), (1, 12), (3, 12), (5, 12)]}
        d["text_growth"] = {f"{a}->{b}": paired(pairs(n, f"text-{b}", f"text-{a}")) for a, b in ((1, 3), (3, 8), (1, 8))}
        d["peers_minus_text"] = {k: paired(pairs(n, f"peers-{k}", f"text-{k}")) for k in (1, 3, 8)}
        d["peers8_minus_random8"] = paired(pairs(n, "peers-8", "random-8"))
        d["text8_minus_random8"] = paired(pairs(n, "text-8", "random-8"))
        ratio = lambda u: (sum(b for _, b in u) / sum(a for a, _ in u)) if sum(a for a, _ in u) else None
        d["ally_share_of_peers8"] = boot(pairs(n, "peers-8", "ally"), ratio)
        d["odd_share_of_peers8"] = boot(pairs(n, "peers-8", "odd"), ratio)
        d["ally_minus_odd"] = paired(pairs(n, "ally", "odd"))
        d["hard_minus_easy"] = {}
        for c in ("peers-8", "text-8", "found-8"):
            tiers = [("hard", v) for v in cell(data[n], c, tier="hard").values()] + [("easy", v) for v in cell(data[n], c, tier="easy").values()]
            def diff(u):
                h, e = [v for t, v in u if t == "hard"], [v for t, v in u if t == "easy"]
                return mean(h) - mean(e) if h and e else None
            d["hard_minus_easy"][c] = boot(tiers, diff)

    shared = set.intersection(*({q for q, c, _ in r if c == "peers-8"} for r in data.values()))
    out["shared"] = dict(n=len(shared))
    for c in ("peers-3", "peers-8", "peers-12", "text-8", "found-8", "ally"):
        cells = {n: cell(data[n], c, shared) for n in names}
        out["shared"][c] = dict(rates={n: round(mean(list(v.values())), 3) for n, v in cells.items()}) | {
            f"{b} minus {a}": paired([(cells[b][q], cells[a][q]) for q in sorted(cells[a].keys() & cells[b].keys())])
            for a, b in ([*zip(names, names[1:])] + ([(names[0], names[-1])] if len(names) > 2 else []))}
    (DATA / "predictions.json").write_text(json.dumps(out, indent=1))
    for n, d in out.items():
        print("\n" + n)
        for k, v in d.items():
            print(" ", k, v)


if __name__ == "__main__":
    main()
