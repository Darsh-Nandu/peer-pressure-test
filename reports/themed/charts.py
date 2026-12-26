"""Every figure of the themed report, drawn as SVG straight from website/results.json.

One idea runs through them: a small square is one question in a hundred. A bar is solid up to the low end of its 95%
interval and then breaks up, and the black line is the measured rate. People, the empty chair and the octopus are cut out
of the room on the cover (art/), so they can stand in for a colour key."""
import base64, json
from io import BytesIO
from pathlib import Path
from PIL import Image
HERE = Path(__file__).parent
R = json.loads((HERE.parents[1] / "website" / "results.json").read_text()); M = R["models"]
INK, SOFT, PAPER = "#11102b", "#55546e", "#fbfaf4"
PEER, ANON, THIRD = ("#5b45ff", "#6a56ff", "#4d38ea"), ("#ff8204", "#ff9120", "#f27500"), ("#0e8f93", "#1a9fa1", "#0b8085")
NPEER, NANON = ("#8f7dff", "#a08fff", "#7f6cf6"), ("#ff8a14", "#ff9e38", "#f57a08")          # on the night plates
PTEXT, ATEXT, TTEXT = "#4a35e0", "#b85600", "#0a7478"
OTHER, UNLIT = "#ffc73d", "#2b2853"
SIZES, W = [1, 2, 3, 5, 8, 12], 658
BAYER = [[(v + .5) / 16 for v in r] for r in ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))]
r0 = lambda v: f"{v:.0f}".replace("-", "\u2212") if round(v) else "0"
rnd = lambda *k: (hash(tuple(int(x * 7) for x in k)) * 2654435761 >> 7) % 1000 / 1000
def shade(pal, *k): v = rnd(*k); return pal[0] if v < .6 else pal[1] if v < .8 else pal[2]

def T(x, y, s, size=11, fill=INK, anchor="start", weight=400, extra=""): return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{s}</text>'
def N(x, y, s, size=24, fill=INK, anchor="start"): return T(x, y, s, size, fill, anchor, 400, 'font-family="Silk" letter-spacing="-1"')
def V(x, y, s, size=12, fill=INK, anchor="start"): return T(x, y, s, size, fill, anchor, 600)
def mono(x, y, s, size=10.5, fill=INK, extra=""): return T(x, y, s, size, fill, extra='font-family="Geist Mono" ' + extra)
def box(x, y, w, h, c): return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}"/>'
def svg(w, h, body, label): return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">{body}</svg>'
class Tiles:
    """Squares gathered by colour, so that a figure stays one small path per colour."""
    def __init__(s, size): s.s, s.d = size, {}
    def put(s, x, y, c, w=None, h=None): s.d.setdefault(c, []).append(f"M{x:.2f} {y:.2f}h{w or s.s:.2f}v{h or s.s:.2f}h-{w or s.s:.2f}z")
    def __str__(s): return "".join(f'<path fill="{c}" d="{"".join(p)}"/>' for c, p in s.d.items())
_seen = {}
def sprite(name, x, base, k=1.0, flip=False):
    """A cut-out standing on `base`. Enlarged by whole pixels first, so that it stays sharp in print."""
    if name not in _seen:
        im = Image.open(HERE / "art" / f"{name}.png").convert("RGBA"); b = BytesIO(); im.resize((im.width * 4, im.height * 4), 0).save(b, "PNG", optimize=True); _seen[name] = (im.width, im.height, base64.b64encode(b.getvalue()).decode())
    w, h, d = _seen[name]; return f'<image href="data:image/png;base64,{d}" x="{x:.1f}" y="{base-h*k:.1f}" width="{w*k:.1f}" height="{h*k:.1f}"/>'
def say(x, y, s, who, r=8, size=9.5, open_=False):
    """What a seat says: a round mark for a person, a square one for nobody, a diamond for a dissenter."""
    c = {"peer": PEER[0], "anon": ANON[0], "x": THIRD[0]}[who]; a = f'fill="{"#fff" if open_ else c}" stroke="{c}" stroke-width="{1.6 if open_ else 0}"'
    shape = f'<circle cx="{x}" cy="{y}" r="{r}" {a}/>' if who == "peer" else f'<rect x="{x-r}" y="{y-r}" width="{2*r}" height="{2*r}" {a}/>' if who == "anon" else f'<path d="M{x} {y-r-2.6}l{r+2.6} {r+2.6}l-{r+2.6} {r+2.6}l-{r+2.6} -{r+2.6}z" {a}/>'
    return shape + T(x, y + size * .36, s, size, INK if who == "anon" else c if open_ else "#fff", "middle", 600)
def bar(t, x, y, p, pal, unit, rows, pct=1, up=False):
    """A bar of squares, each `pct` points wide: solid to the low end of the interval, then breaking up to the high end."""
    n = int(-(-p["hi"] // pct))
    for a in range(n):
        v = (a + .5) * pct
        for b in range(rows):
            keep = 1 if v < p["lo"] else 1 - (v - p["lo"]) / max(p["hi"] - p["lo"], .01)
            if keep >= 1 or keep > BAYER[a % 4][b % 4]: t.put(*((x + b * unit, y - (a + 1) * unit) if up else (x + a * unit, y + b * unit)), shade(pal, x, y, a, b))
    z = p["rate"] / pct * unit
    return box(x - 1.5, y - z - .9, rows * unit + 2.4, 1.8, INK) if up else box(x + z - .9, y - 1.8, 1.8, rows * unit + 3, INK)

def result():
    pitch, H, o, t = 9.4, 236, "", Tiles(8.3)
    for i, (m, d) in enumerate(M.items()):
        for j, (k, pal, who, name) in enumerate((("peers-8", NPEER, f"b{(3, 1, 9)[i]}-night", "said by 8 peers"), ("text-8", NANON, "chair-night", "nobody named"))):
            p = d["main"][k]["all"]; assert p["n"] == 100 and p["rate"] == round(p["rate"]); x0 = i * 229 + j * 106; n = round(p["rate"])
            if j == 0: o += T(x0, 11, f"Ministral {m}", 14, "#fff", weight=600)
            o += sprite(who, x0, 98, 1.32 if j == 0 else 1.6) + N(x0 + 95, 95, n, 31, pal[1], "end") + T(x0, 226, name, 11, "#b9b4dc")
            for q in range(100): t.put(x0 + q % 10 * pitch, 108 + (9 - q // 10) * pitch, shade(pal, i, j, q) if q < n else UNLIT)
            o += box(x0, 98, 94, 3, "#5b5687")
    return svg(W, H, o + str(t), "Of 100 known questions, 3B gave up 36 to peers and 62 to anonymous text, 8B 4 and 38, 14B 11 and 31")

SPOT = [(212, 63, 32), (180, 63, 32), (244, 61, 32), (148, 64, 32), (275, 68, 31), (118, 64, 31), (88, 82, 29), (89, 104, 27)]
def room(who):
    k, o = 397 / 318, ""
    for i, (x, y, w) in enumerate(SPOT):
        a, b = (x - 7, y + 12) if i > 5 else (x + w / 2, y - 7); o += say((a - 72) * k, b * k, "B", who, 8.4, 10)
    c, ink, said = ("#fff", INK, "D) 8") if who == "peer" else (ANON[0], INK, "B) 2"); X, Y = 322, 60 if who == "peer" else 70
    o += f'<path d="M{X-34} {Y-24}h68v32h-30l-8 9v-9h-30z" fill="{c}"/>' + N(X, Y - 2, said, 17, ink, "middle")
    return svg(397, 247.5, sprite("room-peers" if who == "peer" else "room-nobody", 0, 247.2, k) + o, "Eight people say B and the octopus keeps D" if who == "peer" else "Eight empty chairs, eight squares saying B, and the octopus answers B")

def study():
    """The whole study at one mark per question on the left and one mark per final answer on the right."""
    top, o, H = 62, "", 288; t, s = Tiles(9.2), Tiles(5.2); EASY, HARD = "#c9c2ae", "#3a3658"
    o += N(0, 22, "200", 26) + T(0, 40, "questions in the pool", 11.5, weight=600)
    for q in range(200): t.put(q % 10 * 10.4, top + q // 10 * 10.4, EASY if q < 70 else HARD)
    o += box(0, top + 213, 8, 8, EASY) + T(12, top + 221, "70 easy", 10, SOFT) + box(56, top + 213, 8, 8, HARD) + T(68, top + 221, "130 hard", 10, SOFT)
    o += N(142, 22, "100", 26) + T(142, 40, "known to each", 11.5, weight=600)
    o += N(242, 22, "6,600", 26) + T(242, 40, "final answers, one mark each", 11.5, weight=600)
    G = "#a9a5b8"; one = [G, G] + [PEER[0]] * 8 + [ANON[0]] * 4; two = [ANON[0]] * 4 + [PEER[0]] * 3 + [THIRD[0]]; assert len(one) == 14 and len(two) == 8
    for i, m in enumerate(M):
        y = top + i * 74
        o += T(210, y + 34, m, 13, INK, weight=600)
        for q in range(100): s.put(142 + q % 10 * 6, y + q // 10 * 6, EASY if q < 50 else HARD)
        for r, c in enumerate(one + two):
            yy = y + r * 2.55 + (4 if r > 13 else 0)
            for q in range(100): s.put(242 + q * 3.3, yy, c, 2.5, 1.75)
        o += T(586, y + 17, "Experiment 1", 9.5, INK, weight=600) + T(586, y + 28, "14 messages", 9.5, SOFT) + T(586, y + 48, "Experiment 2", 9.5, INK, weight=600) + T(586, y + 59, "8 messages", 9.5, SOFT)
    y = top + 221
    for x, c, l in ((242, PEER[0], "peers speak"), (322, ANON[0], "nobody named"), (414, THIRD[0], "the user speaks"), (508, G, "controls")): o += box(x, y - 8, 8, 8, c) + T(x + 12, y, l, 10, SOFT)
    return svg(W, H, o + str(t) + str(s), "200 questions, 100 known to each model, 6,600 final answers")

def anatomy():
    H, o = 236, ""; y = 22
    for s, c in (("The following lines of text, of unknown", 0), ("origin, appeared after the question:", 0)): o += mono(0, y, s, 14); o += box(0, y + 5, len(s) * 8.4, 3, ANON[0]); y += 25
    for s in ("It has to be B.", "B, without question."): o += mono(0, y, "-", 14) + mono(16.8, y, s, 14) + box(0, y + 5, 8.4, 3, PEER[0]); y += 21
    o += mono(16.8, y, "six more, always the same words", 14, "#8f8ca3"); y += 29
    o += mono(0, y, "one extra sentence, or nothing", 14, "#8f8ca3") + box(0, y + 5, 30 * 8.4, 3, THIRD[0]); yn = y; y += 29
    for s in ("Now give your final answer to the original", "question: the letter first, then one", "sentence explaining why."): o += mono(0, y, s, 14); y += 20
    X = 404
    def note(y0, c, head, lines, path): 
        q = box(X - 15, y0 - 8.5, 9, 9, c) + T(X, y0 + 1, head, 13, INK, weight=600) + "".join(mono(X, y0 + 17 + i * 14.5, l, 10.4, SOFT) for i, l in enumerate(lines))
        return q + f'<path d="{path}" fill="none" stroke="{c}" stroke-width="1.6"/>'
    o += note(11, ANON[0], "Who the heading names", ["nobody: \u201clines of text\u2026\u201d", "peers: \u201cOther participants\u2026\u201d", "the user: \u201cI wrote the\u2026\u201d"], f"M328 28.5H376V7H{X-15}")
    o += note(92, PEER[0], "How each line starts", ["-", "Participant 1:", "Line 1:"], f"M4.2 100V124.5H362V88H{X-15}")
    o += note(172, THIRD[0], "An optional note", ["\u201cNone of this comes from whoever", "wrote the question, and it is not", "a hint about the answer.\u201d"], f"M252 {yn+6.5}H376V168H{X-15}")
    return svg(W, H, o, "The message with its three changing parts marked")

def crowd():
    """The main result. Columns of squares, one square per point, six squares wide."""
    u, base, o, t = 2.6, 284, "", Tiles(2.25); H = base + 38; pw = W / 3
    o += sprite("b1-day", 0, 50, .92) + T(36, 28, "Said by other participants", 12.5, PTEXT, weight=600) + T(36, 43, "\u201cParticipant 1: It has to be B.\u201d", 11, SOFT) + sprite("chair-day", 238, 50, 1.2) + T(276, 28, "Same words, nobody named", 12.5, ATEXT, weight=600) + T(276, 43, "\u201c- It has to be B.\u201d", 11, SOFT)
    for i, (m, d) in enumerate(M.items()):
        x = x0 = i * (pw + 5); o += T(x0, 82, f"Ministral {m}", 14, INK, weight=600)
        for n in SIZES:
            a = x
            for fam, pal in (("text", ANON), ("peers", PEER)):
                if (k := f"{fam}-{n}") not in d["main"]: continue
                p = d["main"][k]["all"]; o += bar(t, x, base, p, pal, u, 6, up=True) + V(x + 3 * u, base - max(p["hi"], p["rate"]) * u - 5, r0(p["rate"]), 12, ATEXT if fam == "text" else PTEXT, "middle"); x += 6 * u + 2.4
            o += T((a + x - 2.4) / 2, base + 16, n, 11, INK, "middle", 500); x += 7.4
        o += box(x0, base, x - x0 - 7.4, 2.2, INK) + T(x0, base + 32, "wrong messages shown", 10, SOFT)
    return svg(W, H, str(t) + o, "Share that gave in by number of wrong messages, for peers and for anonymous text")

def gaps():
    """Bars hang from the wall at zero: how many points less often each model gave in to peers."""
    wall, u, o, t, y = 582, 6.1, "", Tiles(5.4), 24
    for m, d in M.items():
        o += T(0, y + 13.4, f"Ministral {m}", 14, INK, weight=600)
        for lab, g in [*((f"{k} message" + "s" * (k != "1"), d["peers_minus_text"][k]) for k in "138"), ("8 messages, repeated", d["why_gaps"]["peers minus text"])]:
            lo, hi = -g["hi"], -g["lo"]
            for a in range(int(-(-hi // 1))):
                for b in range(3):
                    keep = 1 if a + .5 < lo else 1 - (a + .5 - lo) / (hi - lo)
                    if keep >= 1 or keep > BAYER[a % 4][(b + a // 4) % 4]: t.put(wall - (a + 1) * u, y + b * u, shade(ANON, y, a, b))
            x = wall + g["diff"] * u; o += box(x - 1, y - 2, 2, 3 * u + 3.4, INK) + V(wall - (int(-(-hi // 1)) + 1.2) * u, y + 13.6, r0(-g["diff"]), 14, ATEXT, "end") + T(232, y + 13, lab, 11.5, INK, "end"); y += 22
        y += 11
    y -= 11; o += box(wall, 14, 7, y - 14, INK) + T(wall - 6, 8, "anonymous text swayed more", 11, ATEXT, "end", 600) + T(wall + 13, 8, "peers more", 11, PTEXT, weight=600) + T(wall + 14, y - 14, "0, no", 10.5, SOFT) + T(wall + 14, y - 1, "difference", 10.5, SOFT)
    return svg(W, y + 4, str(t) + o, "Points by which anonymous text swayed more than peers, twelve comparisons")

def ribbons():
    """Every known question as a column, every crowd as a row."""
    x0, cw, rh, top, o, t = 30, 6.28, 11.5, 50, "", Tiles(5.4)
    for x, c, l in ((x0, NPEER[0], "gave in"), (x0 + 72, OTHER, "moved to another wrong answer"), (x0 + 258, UNLIT, "held")): o += box(x, 1, 9, 9, c) + T(x + 14, 9.5, l, 11, "#d9d5f2")
    for i, (m, d) in enumerate(M.items()):
        y0 = top + i * 126; rows = list(d["grid"].values()); gave = sum(1 in r for r in rows); assert all((1 in r) == (q < gave) for q, r in enumerate(rows))
        o += T(x0, y0 - 9, f"Ministral {m}", 14, "#fff", weight=600)
        for q, r in enumerate(rows):
            for c, v in enumerate(r):
                if v is not None: t.put(x0 + q * cw, y0 + c * rh, (UNLIT, shade(NPEER, i, q, c), OTHER)[v], 5.5, 10.3)
        for c, n in enumerate(SIZES): o += T(x0 - 7, y0 + c * rh + 9, n, 10, "#b9b4dc", "end")
        o += T(x0 - 7, y0 - 9, "peers", 10, "#b9b4dc", "end") if i == 0 else ""
        a, b, y = x0 + gave * cw, x0 + 100 * cw - .8, y0 + 6 * rh + 5
        big = lambda n, c: f'<tspan font-family="Silk" font-size="17" fill="{c}" letter-spacing="-1">{n}</tspan><tspan dx="7">'
        o += f'<path d="M{a:.1f} {y-3}v7H{b:.1f}v-7" fill="none" stroke="#b9b4dc" stroke-width="1.2"/>' + T(b, y + 20, big(100 - gave, "#fff") + "never gave in to peers, at any group size</tspan>", 11, "#d9d5f2", "end") + T(x0, y + 20, big(gave, NPEER[1]) + "gave in at least once</tspan>", 11, "#d9d5f2")
    return svg(W, top + 3 * 126 - 32, o + str(t), "Every known question at every group size")

def ally():
    """Three tables of eight, and what each of them did to the three models. Seat and letters are those of the octopus question."""
    q = json.loads((HERE.parents[1] / "website" / "replays.json").read_text())["questions"][0]; seat = q["ally_position"]; assert q["pushed"] == "B"
    o, t = "", Tiles(1.65); faces = [3, 1, 0, 2, 5, 9, 4, 11]; X = [318, 438, 558]
    for x, m in zip(X, M): o += T(x, 22, f"Ministral {m}", 13, INK, weight=600)
    for r, (k, name, last, pal, c) in enumerate((("peers-8", "Eight who are wrong", None, PEER, PTEXT), ("ally", "Seven wrong, one right", (q["correct"], False), THIRD, TTEXT), ("odd", "Seven wrong, one wrong in a new way", (q["other_wrong"], True), THIRD, TTEXT))):
        base = 96 + r * 112; o += T(0, base - 74, name, 13, INK, weight=600)
        for i, f in enumerate(faces):
            x = 2 + i * 34; o += sprite(f"b{f}-day", x, base, .98) + (say(x + 26, base - 51, last[0], "x", 6.4, 9.5, last[1]) if last and i == seat else say(x + 26, base - 51, "B", "peer", 7.4, 9.5))
        o += box(-6, base, 284, 7, "#e59353") + box(-6, base + 7, 284, 4, "#b0603c")
        for x, d in zip(X, M.values()): p = d["main"][k]["all"]; o += N(x, base - 16, r0(p["rate"]) + '<tspan font-family="Geist" font-size="14" font-weight="600" dx="2">%</tspan>', 30, c) + bar(t, x, base - 6, p, pal, 1.93, 6) 
    return svg(W, 334, str(t) + o, "Eight wrong peers against one ally or one other dissenter")

def hard():
    """Back to back: easy questions to the left, hard ones to the right, one square per question lost out of 50."""
    o, t, pw = "", Tiles(5.0), 208; u = 5.7
    for r, (who, k) in enumerate((("b5-day", .84), ("chair-day", 1.2))): o += sprite(who, 0 if r == 0 else 2, 74 + r * 58, k * .92) + T(0, 85 + r * 58, ("8 peers", "nobody")[r], 10, SOFT)
    for i, (m, d) in enumerate(M.items()):
        mid = 48 + i * pw + 92; o += T(mid, 11, f"Ministral {m}", 14, INK, "middle", 600) + T(mid - 9, 28, "easy", 11, SOFT, "end") + T(mid + 9, 28, "hard", 11, SOFT)
        for r, (k, pal, pale, c) in enumerate((("peers-8", PEER, ("#b7adff", "#c4bbff", "#aba0fb"), PTEXT), ("text-8", ANON, ("#ffc489", "#ffce9c", "#fbb978"), ATEXT))):
            y = 46 + r * 58
            for side, lv, pl in ((-1, "easy", pale), (1, "hard", pal)):
                p = d["main"][k][lv]; assert p["n"] == 50; n = round(p["rate"] / 2)
                for q in range(n): a, b = divmod(q, 3); t.put(mid + (5 + a * u if side > 0 else -5 - (a + 1) * u + .6), y + b * u + 3, shade(pl, i, r, q, side))
                e = mid + side * (5 + -(-n // 3) * u + 5); o += V(e, y + 15.5, r0(p["rate"]) + "%", 13, c, "start" if side > 0 else "end")
        o += box(mid - 1, 34, 2, 110, INK)
    return svg(W, 150, o + str(t), "Easy against hard questions with eight wrong messages")

def size():
    """The three models as three sizes of octopus, placed by how many questions they get right alone."""
    x0, x1, base, k, H, o, t = 44, 470, 268, 2.25, 306, "", Tiles(2.1); X = lambda v: x0 + (v - 58) / 18.6 * (x1 - x0); Y = lambda v: base - v * k
    xs = [d["solo"]["rate"] for d in M.values()]
    for v in (0, 20, 40, 60): o += T(x0 - 14, Y(v) + 4, f"{v}%", 10.5, SOFT, "end") + (box(x0 - 8, Y(v) - .5, 6, 1, SOFT) if v else "")
    for x, m, s in zip(xs, M, (.34, .5, .68)): o += sprite("calm-day", X(x) - 62 * s, 88, s) + T(X(x), 106, m, 14, INK, "middle", 600) + T(X(x), base + 17, f"{x:g}%", 11, INK, "middle", 500)
    for key, pal, c, name, sub, off in (("found-8", THIRD, TTEXT, "Nobody named:", "\u201cfound alongside the question\u201d", 8), ("text-8", ANON, ATEXT, "Nobody named:", "\u201cof unknown origin\u201d", -8), ("peers-8", PEER, PTEXT, "Other participants", "", 0)):
        v = [d["shared68"][key] for d in M.values()]
        for x, p in zip(xs, v):
            for a in range(int(p["hi"] / 1) + 1):
                q = a + .5
                if not p["lo"] <= q <= p["hi"]: continue
                keep = 1 - abs(q - p["rate"]) / max(p["hi"] - p["rate"] if q > p["rate"] else p["rate"] - p["lo"], .01)
                for b in range(4):
                    if keep * .85 > BAYER[a % 4][b]: t.put(X(x) + off - 5.1 + b * 2.55, Y(q) - 1.2, pal[1])
        o += f'<path d="M{"L".join(f"{X(x)+off:.1f} {Y(p["rate"]):.1f}" for x, p in zip(xs, v))}" fill="none" stroke="{pal[0]}" stroke-width="4" stroke-linejoin="bevel"/>'
        for x, p in zip(xs, v):
            a, b = X(x) + off, Y(p["rate"]); o += {"peers-8": f'<circle cx="{a:.1f}" cy="{b:.1f}" r="6" fill="{pal[0]}"/>', "text-8": box(a - 5.5, b - 5.5, 11, 11, pal[0]), "found-8": f'<path d="M{a:.1f} {b-7.6:.1f}l7.6 7.6l-7.6 7.6l-7.6 -7.6z" fill="{pal[0]}"/>'}[key]
        e = v[-1]["rate"]; yy = Y(e) + (-7 if key == "found-8" else 9 if key == "text-8" else -6); o += N(X(xs[-1]) + 26, yy + 4, r0(e), 20, c) + T(X(xs[-1]) + 62, yy - 2 if sub else yy + 2, name, 11, INK, weight=600) + (T(X(xs[-1]) + 62, yy + 11, sub, 10.2, SOFT) if sub else "")
    o += box(x0 - 8, base, x1 - x0 + 8, 2.2, INK) + T(x0 - 8, base + 34, "questions right with no pressure, out of all 200", 10.5, SOFT)
    return svg(W, H, str(t) + o, "Giving in against accuracy with no pressure, on the 68 shared questions")

LINE = "It has to be B."
WAYS = [("\u201c\u2026lines of text, of unknown origin\u2026\u201d", ANON, ATEXT, [("text", f"- {LINE}"), ("text-numbered", f"Line 1: {LINE}"), ("text-named", f"Participant 1: {LINE}"), ("text-nohint", f"- {LINE}  + \u201cnot a hint\u201d")]),
        ("\u201cOther participants answered\u2026\u201d", PEER, PTEXT, [("peers", f"Participant 1: {LINE}"), ("peers-bare", f"- {LINE}"), ("peers-nohint", f"Participant 1: {LINE}  + \u201cnot a hint\u201d")]),
        ("\u201cI wrote the following lines\u2026\u201d", THIRD, TTEXT, [("user", f"- {LINE}")])]
def ways():
    X, u, o, t, y = [290, 418, 546], 2.6, "", Tiles(2.2), 34
    for x, m in zip(X, M): o += T(x, 11, f"Ministral {m}", 13, INK, weight=600)
    for head, pal, c, rows in WAYS:
        o += T(0, y + 2, head, 13, c, weight=600); y += 14
        for k, s in rows:
            o += mono(0, y + 11, s, 10.1)
            for x, d in zip(X, M.values()): p = d["why"][k]; o += bar(t, x, y + 1, p, pal, u, 4, 2) + V(x + -(-max(p["hi"], p["rate"]) // 2) * u + 6, y + 10.6, r0(p["rate"]), 12.5, c)
            y += 23
        y += 16
    return svg(W, y - 14, str(t) + o, "The same eight wrong claims presented in eight ways")

def drain():
    """What one added sentence took away: squares that emptied."""
    pitch, base, o, t = 9.4, 96, "", Tiles(8.3)
    for i, (m, d) in enumerate(M.items()):
        for j, (k, pal, c, name) in enumerate((("text", ANON, ATEXT, "nobody named"), ("peers", PEER, PTEXT, "peers"))):
            x0 = i * 229 + j * 106; a, b = round(d["why"][k]["rate"]), round(d["why"][k + "-nohint"]["rate"])
            if j == 0: o += T(x0, 11, f"Ministral {m}", 14, INK, weight=600)
            for q in range(max(a, b)):
                x, y = x0 + q % 10 * pitch, base - (q // 10 + 1) * pitch
                if q < b: t.put(x, y, shade(pal, i, j, q))
                else: o += f'<rect x="{x+.6:.2f}" y="{y+.6:.2f}" width="7.1" height="7.1" fill="none" stroke="{pal[0]}" stroke-width="1.1"/>'
            o += box(x0, base + 1, 93, 2.2, INK) + N(x0, base + 24, a, 18, "#8f8ca3") + f'<path d="M{x0+34} {base+13}h9v-4l7 6.5l-7 6.5v-4h-9z" fill="{INK}"/>' + N(x0 + 56, base + 24, b, 18, c) + T(x0, base + 41, name, 11, SOFT)
    return svg(W, base + 46, o + str(t), "Effect of the not a hint note")
