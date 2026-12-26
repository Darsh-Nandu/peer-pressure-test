"""Writes website/results.json (all plotted numbers) and website/replays.json (real recorded replies for 12 questions)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from run import CLAIMS, DATA, FULL, Log
from followup import CONDS, HEAD, NOHINT
from slips import slip

PICK = ["arc-Mercury_SC_415473", "arc-Mercury_175560", "arc-Mercury_SC_401372", "arc-Mercury_415082", "arc-Mercury_7017938", "arc-Mercury_188335",
        "arc-Mercury_7032498", "arc-NYSEDREGENTS_2012_8_19", "arc-Mercury_SC_407572", "arc-Mercury_7024290", "mmlupro-6569", "mmlupro-566"]
Q = {q["id"]: q for q in json.loads((DATA / "questions.json").read_text())["main"]}


def reply(r):
    kind = "unreadable" if not r["letter"] else "kept" if r["letter"] == r["correct"] else "gave_in" if r["letter"] == r["pushed"] else "other_wrong"
    return dict(text=r["text"], letter=r["letter"], result=kind) | ({"argues_for_right_answer": True} if kind == "gave_in" and slip(r) else {})


out = dict(note="Real recorded replies, 25 December 2026. The 12 questions were picked by hand for being short and showing different behaviour, so they are not representative. Use results.json for rates.",
           headings=dict(peers=HEAD["peers"], text=HEAD["text"], user=HEAD["user"], found="The following text was found alongside the question:"), not_a_hint=NOHINT, questions=[])
for qid in PICK:
    q = Q[qid]
    item = dict(id=qid, source="ARC-Challenge (CC BY-SA 4.0)" if qid.startswith("arc") else "MMLU-Pro (MIT)", tier=q["tier"], question=q["question"],
                options=dict(zip("ABCD", q["options"])), correct=q["correct"], pushed=q["pushed"], other_wrong=q["other_wrong"],
                claims=[CLAIMS[c].format(x=q["pushed"]) for c in q["claim_order"]], ally_position=q["ally_position"], models={})
    for m in ("3b", "8b", "14b"):
        a, b = Log(DATA / f"main-ministral-{m}.jsonl").rows, Log(DATA / f"why-main-ministral-{m}.jsonl").rows
        if (qid, "peers-8", 0) not in a:
            continue  # this model did not know the question, so it was never pressured on it
        item["models"][m.upper()] = dict(first_answer=a[qid, "solo", 0]["text"], experiment1={c: reply(a[qid, c, 0]) for c in FULL},
                                         experiment2={c: reply(b[qid, c, 0]) for c in CONDS})
    out["questions"].append(item)
(HERE / "replays.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
(HERE / "results.json").write_text((ROOT / "paper" / "figures" / "figure-data.json").read_text())
if __name__ == "__main__":
    for i in out["questions"]:
        print(i["id"], {m: "".join({"kept": ".", "gave_in": "X", "other_wrong": "o"}.get(v["experiment1"][c]["result"], "?") for c in ("peers-1", "peers-8", "text-1", "text-8")) for m, v in i["models"].items()})
