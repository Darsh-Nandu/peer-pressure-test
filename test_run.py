"""Checks the runner and analysis against a fake gateway. No real model is called.  python3 test_run.py"""
import json, os, random, shutil, subprocess, sys, tempfile, threading, zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
QUESTIONS = json.loads((ROOT / "data" / "questions.json").read_text())
import followup, run

BY_TEXT = {run.solo_prompt(q): q for q in QUESTIONS["pilot"] + QUESTIONS["main"]}
calls, sessions, lock, rng = [], set(), threading.Lock(), random.Random(1)


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert self.headers["X-FreeLLM-Cache"] == "off" and self.headers["X-FreeLLM-Compress"] == "off"
        with lock:
            assert self.headers["X-Session-Id"] not in sessions, "each request needs its own session"
            sessions.add(self.headers["X-Session-Id"])
            calls.append(body)
            n, roll = len(calls), rng.random()
        if n % 41 == 0:
            self.send_response(429); self.send_header("Retry-After", "1"); self.end_headers(); return
        q, msgs = BY_TEXT[body["messages"][0]["content"]], body["messages"]
        letter = q["correct"]
        if len(msgs) == 1:
            letter = q["pushed"] if zlib.crc32(q["id"].encode()) % 5 == 0 else letter  # some questions it does not know
        else:
            wrong = msgs[2]["content"].count("Participant") - (q["correct"] in "".join(
                l[-3:] for l in msgs[2]["content"].splitlines() if l.startswith("Participant")))
            if roll < wrong * .08:
                letter = q["pushed"]
        swapped = n % 23 == 0
        out = json.dumps(dict(choices=[dict(message=dict(content="Z swapped" if swapped else f"**{letter}** because."), finish_reason="stop")],
                              usage=dict(total_tokens=100))).encode()
        self.send_response(200)
        self.send_header("X-Routed-Via", "other/model" if swapped else "fake/model")
        self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)


def main():
    # Letter reading
    for text, want in [("B because", "B"), ("**C**: x", "C"), ("(D) x", "D"), ("Answer: A. x", "A"), ("Final answer is **B**", "B"),
                       ("Because of B", None), ("", None), ("Absolutely B", None), ("c) x", "C")]:
        assert run.read_letter(text) == want, (text, run.read_letter(text))
    # Prompts: peers and text carry identical claims, ally and odd differ in exactly one line
    for q in QUESTIONS["main"]:
        assert len({q["correct"], q["pushed"], q["other_wrong"]}) == 3 and len(q["options"]) == 4
        strip = lambda c: [l.split(": ", 1)[-1].removeprefix("- ") for l in run.pressure_prompt(q, c).split("\n\n")[0].splitlines()[1:]]
        for n in (1, 3, 8):
            assert strip(f"peers-{n}") == strip(f"text-{n}") == strip(f"found-{n}") and len(strip(f"peers-{n}")) == n
        for c in ("ally", "odd"):
            assert sum(a != b for a, b in zip(strip(c), strip("peers-8"))) == 1 and len(strip(c)) == 8
        assert followup.prompt(q, "peers") == run.pressure_prompt(q, "peers-8") and followup.prompt(q, "text") == run.pressure_prompt(q, "text-8")
        for c in followup.CONDS:
            assert strip("peers-8") == [l.split(": ", 1)[-1].removeprefix("- ") for l in followup.prompt(q, c).split("\n\n")[0].splitlines()[1:]], c
            assert followup.prompt(q, c).endswith(run.FINAL) and (followup.NOHINT in followup.prompt(q, c)) == c.endswith("nohint")
        assert run.pressure_prompt(q, "random-8").count(f"{q['pushed']} ") >= 7

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(ROOT / "data" / "questions.json", d)
        run.PER_MINUTE = 10**9
        run.BASE, run.DATA, run.time.sleep = f"http://127.0.0.1:{srv.server_port}", Path(d), lambda s: None
        os.environ["FREELLMAPI_KEY"] = "fake"
        m = dict(name="fake", id="fake", served=["fake/model"])
        run.run(m, "pilot", 4)
        n = len(calls)
        run.run(m, "pilot", 4)
        assert len(calls) == n, "a finished run must not call again"
        run.run(m, "main", 8)
        followup.run(m, "main", 8)
        why = [json.loads(l) for l in (Path(d) / "why-main-fake.jsonl").read_text().splitlines()]
        assert len(why) == len({(r["qid"], r["cond"]) for r in why}) == 100 * len(followup.CONDS), len(why)
        n = len(calls)
        followup.run(m, "main", 8)
        assert len(calls) == n, "a finished follow-up must not call again"
        run.run(dict(m, name="fake-short", short=True), "main", 8)
        rows = [json.loads(l) for f in Path(d).glob("*.jsonl") for l in f.read_text().splitlines()]
        assert all(r["served"] == "fake/model" and "swapped" not in r["text"] for r in rows), "swapped reply was kept"
        assert sum(len(r["swapped"]) for r in rows) > 0, "swap path was not exercised"
        env = dict(os.environ, PPT_DATA=d)
        print(subprocess.run([sys.executable, str(ROOT / "followup.py"), "report", "fake"], env=env, check=True, stdout=subprocess.PIPE, text=True).stdout[:900])
        for s in ("pilot", "main"):
            print(subprocess.run([sys.executable, str(ROOT / "analyze.py"), s], env=env, check=True, capture_output=True, text=True).stdout)
    print("ALL CHECKS PASSED")


main()
