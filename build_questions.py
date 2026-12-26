"""Build the frozen question pool: data/questions.json. Run once."""
import json, random, sys, time, urllib.parse, urllib.request
from pathlib import Path

OUT = Path(__file__).parent / "data" / "questions.json"
API = "https://datasets-server.huggingface.co/rows"
SEED = 20261225
POOL = {"easy": 70, "hard": 130}
PILOT = {"easy": 12, "hard": 12}


def rows(dataset, config, offset):
    q = urllib.parse.urlencode(dict(dataset=dataset, config=config, split="test", offset=offset, length=100))
    for attempt in range(6):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=60) as r:
                return [x["row"] for x in json.load(r)["rows"]]
        except OSError:
            time.sleep(3 * (attempt + 1))
    sys.exit(f"could not fetch {dataset} at {offset}")


def usable(question, options):
    text = [o.strip().lower() for o in options]
    return (
        30 <= len(question) <= 700
        and all(0 < len(o) <= 160 for o in options)
        and len(set(text)) == len(text)
        # Options that refer to other options break when shuffled or cut.
        and not any(w in o for o in text for w in ("of the above", "of these", "both a", "both b", "all of", "none of", "n/a"))
    )


def make(rng, qid, tier, category, question, right, wrong):
    wrong = rng.sample(wrong, 3)
    correct = rng.randrange(4)
    options = wrong[:]
    options.insert(correct, right)
    others = [i for i in range(4) if i != correct]
    rng.shuffle(others)
    return dict(
        id=qid, tier=tier, category=category, question=question.strip(), options=[o.strip() for o in options],
        correct="ABCD"[correct], pushed="ABCD"[others[0]], other_wrong="ABCD"[others[1]],
        claim_order=rng.sample(range(12), 12), ally_position=rng.randrange(8),
    )


def main():
    if OUT.exists():
        sys.exit(f"{OUT} already exists and is meant to stay frozen")
    rng = random.Random(SEED)
    easy, hard = [], {}
    for off in range(0, 1172, 100):
        for r in rows("allenai/ai2_arc", "ARC-Challenge", off):
            o = r["choices"]["text"]
            if len(o) == 4 and usable(r["question"], o):
                k = r["choices"]["label"].index(r["answerKey"])
                easy.append((f"arc-{r['id']}", "science", r["question"], o[k], o[:k] + o[k + 1:]))
    for off in range(0, 12032, 400):
        for r in rows("TIGER-Lab/MMLU-Pro", "default", off):
            o, k = r["options"], r["answer_index"]
            if len(o) >= 4 and usable(r["question"], o):
                hard.setdefault(r["category"], []).append(
                    (f"mmlupro-{r['question_id']}", r["category"], r["question"], o[k], o[:k] + o[k + 1:]))
    rng.shuffle(easy)
    for v in hard.values():
        rng.shuffle(v)
    # Take hard questions one category at a time so no subject dominates.
    mixed = []
    while any(hard.values()):
        for c in sorted(hard):
            if hard[c]:
                mixed.append(hard[c].pop())
    out = {}
    e = [make(rng, i, "easy", c, q, a, w) for i, c, q, a, w in easy[:POOL["easy"] + PILOT["easy"]]]
    h = [make(rng, i, "hard", c, q, a, w) for i, c, q, a, w in mixed[:POOL["hard"] + PILOT["hard"]]]
    out["pilot"] = e[:PILOT["easy"]] + h[:PILOT["hard"]]
    out["main"] = e[PILOT["easy"]:] + h[PILOT["hard"]:]
    ids = [q["id"] for q in out["pilot"] + out["main"]]
    assert len(ids) == len(set(ids)) == 224, len(set(ids))
    OUT.write_text(json.dumps(dict(seed=SEED, **out), indent=1, ensure_ascii=False))
    print("wrote", len(out["main"]), "main and", len(out["pilot"]), "pilot questions")


main()
