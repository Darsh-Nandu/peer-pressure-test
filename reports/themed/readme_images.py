"""Draws the two pictures in the README from the same figures as the report:  python3 readme_images.py  ->  docs/*.png"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import charts as C
DOCS = HERE.parents[1] / "docs"
FONTS = "".join(f'@font-face{{font-family:"{n}";src:url({(HERE / "fonts" / f).as_uri()});font-weight:100 900}}' for n, f in (("Geist", "geist.woff2"), ("Geist Mono", "geist-mono.woff2"), ("Silk", "silk-a.woff2")))
CSS = FONTS + """*{margin:0;box-sizing:border-box}body{background:#17142f;color:#fff;font:15px/1.45 Geist}svg{display:block;font-family:Geist}
.rooms{display:grid;grid-template-columns:397px 397px;gap:4px}.rooms p{padding:13px 18px 16px;color:#b9b4dc}.rooms b{display:block;color:#fff;font-weight:600;font-size:16px}.plate{padding:30px 34px 26px}"""
ROOMS = f"""<div class="rooms">{C.room("peer")}{C.room("anon")}<p><b>Eight participants say B</b>It keeps the right answer.</p><p><b>The same eight sentences, nobody named</b>It gives in.</p></div>"""


def shoot(name, body, w, h):
    with tempfile.TemporaryDirectory() as t:
        page, raw = Path(t) / "p.html", Path(t) / "p.png"
        page.write_text(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>{body}")
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={t}/chrome",
                        "--force-device-scale-factor=2", f"--window-size={w},{h}", "--virtual-time-budget=3000", f"--screenshot={raw}", page.as_uri()], check=True, stderr=subprocess.DEVNULL)
        Image.open(raw).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(DOCS / name, optimize=True)


DOCS.mkdir(exist_ok=True)
shoot("rooms.png", ROOMS, 798, 325)
shoot("result.png", f'<div class="plate">{C.result()}</div>', 726, 294)
