#!/usr/bin/env python3
"""«Телефон» стилі: мәтіннен 3D телефон, рамкалы тақырып және сөзбен жанатын субтитрі бар ролик.
reels.py жоспардағы "tema":"telefon" бойынша шақырады."""
import base64
import http.server
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile
import threading

R = None  # reels.py
BASE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
KORINIS = ("artqy", "qyry", "karusel", "ekran", "jaqyn", "enkish", "suraq", "qadamdar", "tizim")
STIKER = ("robot", "kofe", "noutbuk", "telefon", "papka", "bult", "kamera")
EKRAN = ("chat", "pikir", "basty", "bet", "suret")
FONT = {500: "Medium", 600: "SemiBold", 700: "Bold"}


def font_path(w):
    return os.path.join(os.path.expanduser("~/.cache/kundyz-reels"), "Montserrat-%s.ttf" % FONT[w])


def bar(plan):
    return plan.get("turi") == "matin" and plan.get("tema") == "telefon"


class Bet:
    """telefon_stil.html бетін жасырын браузерде ашады."""

    def __enter__(self):
        from playwright.sync_api import sync_playwright

        class Files(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                p = self.path.split("?")[0]
                f = font_path(int(p[2:5])) if p[:2] == "/f" and p[2:5].isdigit() else os.path.join(BASE, "telefon_stil.html")
                with open(f, "rb") as h:
                    data = h.read()
                self.send_response(200)
                self.send_header("Content-Type", "font/ttf" if f.endswith("ttf") else "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Files)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.pw, err, self.br = sync_playwright().start(), None, None
        for opt in ({}, {"channel": "chrome"}, {"channel": "chromium"}):
            try:
                self.br = self.pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"], **opt)
                break
            except Exception as e:
                err = e
        if not self.br:
            sys.exit("ҚАТЕ: 3D браузері ашылмады, bash setup.sh іске қосыңыз: %s" % str(err)[:300])
        return self

    def page(self, w, h, scale=1):
        p = self.br.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
        p.goto("http://127.0.0.1:%d/" % self.srv.server_address[1])
        p.wait_for_function("window.ok", timeout=60000)
        return p

    def __exit__(self, *a):
        self.br.close()
        self.pw.stop()
        self.srv.shutdown()


# ---------------------------------------------------------------- жоспар

def bolikter(words):
    """Субтитр бөліктері: 30 таңбаға дейін, тыныс белгісінен кейін бөлінеді."""
    out, cur = [], []
    for i, w in enumerate(words):
        if cur and len(" ".join(x[0] for x in cur + [w])) > 30:
            out.append(cur)
            cur = []
        cur.append(w)
        if w[0][-1] in ".?!" and len(cur) > 1:
            out.append(cur)
            cur = []
    if cur:
        if out and len(cur) == 1 and len(" ".join(x[0] for x in out[-1] + cur)) <= 34:
            out[-1] += cur
        else:
            out.append(cur)
    return out


def daiynda(plan):
    """Жоспарды тексеріп, уақытын есептейді. (бетке берілетін дерек, ұзақтығы)"""
    sc = plan.get("sahnalar") or R.die("жоспарда сахна жоқ")
    ekr = plan.get("ekrandar") or {}
    ids = list(ekr)
    for k, e in ekr.items():
        if e.get("turi") not in EKRAN:
            R.die("%s экранының turi мәні мыналардың бірі болсын: %s" % (k, ", ".join(EKRAN)))

    def ek(name, i):
        return ids.index(name) if name in ids else R.die("%d-сахна: «%s» экраны ekrandar ішінде жоқ" % (i + 1, name))

    timing = None
    if plan.get("sozder_fail"):
        with open(R.find(plan, plan["sozder_fail"]), encoding="utf-8") as f:
            timing = json.load(f)
        timing = timing["sozder"] if isinstance(timing, dict) else timing
        need = [len((s.get("oqu") or "").split()) for s in sc]
        if 0 in need:
            R.die("%d-сахнада oqu жоқ, дауыс файлымен әр сахнаға керек" % (need.index(0) + 1))
        if sum(need) != len(timing):
            R.die("oqu сөздерінің саны (%d) дауыстағы сөздерге (%d) тең емес" % (sum(need), len(timing)))
    end = R.probe(R.find(plan, plan["dauys_fail"]))["dur"] if plan.get("dauys_fail") else 0
    if end and not timing:
        R.die("dauys_fail бар, бірақ sozder_fail жоқ. Алдымен: python3 reels.py sozder ДАУЫС.mp3 --matin matin.txt")
    out, sub, t, k = [], [], 0.0, 0
    starts = []
    if timing:
        for s in sc:
            starts.append(max(0.0, float(timing[k]["s"]) - 0.03))
            k += len(s["oqu"].split())
        starts[0], k = 0.0, 0
    for i, s in enumerate(sc):
        kor = s.get("korinis") or ("ekran" if s.get("ekran") else "artqy")
        if kor not in KORINIS:
            R.die("%d-сахна: korinis мына тізімнен болсын: %s" % (i + 1, ", ".join(KORINIS)))
        if s.get("stiker") and s["stiker"] not in STIKER:
            R.die("%d-сахна: stiker мына тізімнен болсын: %s" % (i + 1, ", ".join(STIKER)))
        if kor in ("ekran", "jaqyn", "enkish") and not s.get("ekran"):
            R.die("%d-сахна: %s көрінісіне ekran керек" % (i + 1, kor))
        if kor == "karusel" and len(s.get("ekrandar") or []) < 2:
            R.die("%d-сахна: karusel көрінісіне кемі 2 экран керек (ekrandar)" % (i + 1))
        a = starts[i] if timing else t
        b = (starts[i + 1] if i + 1 < len(sc) else max(end, float(timing[-1]["e"])) + 1.0) if timing else \
            t + max(1.0, float(s.get("uzaqtygy", 3)))
        words = (s.get("sub") or s.get("oqu") or "").split()
        n = len((s.get("oqu") or "").split())
        if timing and len(words) == n:
            at = [float(x["s"]) for x in timing[k:k + n]]
        else:
            lo, hi = (float(timing[k]["s"]), float(timing[k + n - 1]["e"])) if timing else (a + 0.12, b - 0.45)
            tot, c, at = sum(len(w) + 1 for w in words) or 1, 0, []
            for w in words:
                at.append(lo + (hi - lo) * c / tot)
                c += len(w) + 1
        k += n
        parts = bolikter(list(zip(words, at)))
        for j, p in enumerate(parts):
            sub.append([round(max(a, p[0][1] - 0.05), 3), round(parts[j + 1][0][1] - 0.05 if j + 1 < len(parts) else b, 3),
                        " ".join(x[0] for x in p), [round(x[1], 3) for x in p]])
        out.append({**{q: s[q] for q in ("usti", "stiker", "syzu", "oryn", "belgi", "qadamdar", "tizim") if s.get(q)},
                    "s": round(a, 3), "e": round(b, 3), "korinis": kor, "zharq": s.get("zharq", kor in ("enkish", "tizim")),
                    "jol": [] if kor == "jaqyn" else [x for x in (s.get("matin") or "").split("\n") if x.strip()],
                    "ek": ek(s["ekran"], i) if s.get("ekran") else 0,
                    "eks": [ek(x, i) for x in s.get("ekrandar") or []]})
        s["_s"], s["_e"] = a, b
        t = b
    if plan.get("subtitr") is False:
        sub = []
    return {"tus": plan.get("tus", "#FF4D8D"), "sahnalar": out, "sub": sub}, t


def ekrandar(b, plan, data):
    """Телефон экрандарын суретке түсіреді, жақындайтын батырманың орнын табады."""
    pics, rect = [], []
    p = b.page(402, 862, 4)
    p.evaluate("c => tus(c)", data["tus"])
    p.evaluate("Promise.all([500,600,700].map(w=>document.fonts.load(w+' 20px M','аңқ')))")
    for name, e in (plan.get("ekrandar") or {}).items():
        e = dict(e)
        if e["turi"] == "suret":
            f = R.find(plan, e.get("fail") or R.die("%s экранында fail жоқ" % name))
            with open(f, "rb") as h:
                e["data"] = "data:%s;base64,%s" % (mimetypes.guess_type(f)[0] or "image/jpeg",
                                                   base64.b64encode(h.read()).decode())
        rect.append(p.evaluate("e => ekran(e)", e))
        p.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
        pics.append("data:image/png;base64," + base64.b64encode(p.screenshot()).decode())
    p.close()
    for s in data["sahnalar"]:
        if s["korinis"] == "jaqyn":
            s["nysana"] = rect[s["ek"]] or R.die("жақындайтын экранда батырма (batyrma) не jazu болуы керек")
    return pics


def ashu(b, data, pics):
    p = b.page(W, H)
    p.evaluate("c => tus(c)", data["tus"])
    p.evaluate("a => bastau(...a)", [data, pics])
    return p


def qarip():
    for w, n in FONT.items():
        R.fetch(R.FONT_URL.replace("ExtraBold", n), font_path(w), "шрифт")


# ---------------------------------------------------------------- командалар

def suretter(plan, times, data=None):
    """Берілген сәттердің кадрлары (JPEG)."""
    qarip()
    data = data or daiynda(plan)[0]
    with Bet() as b:
        p = ashu(b, data, ekrandar(b, plan, data))
        out = []
        for t in times:
            p.evaluate("t => kadr(t)", t)
            out.append(p.screenshot(type="jpeg", quality=93))
    return out


def kadr(plan, out):
    import io
    from PIL import Image, ImageDraw, ImageFont
    data, dur = daiynda(plan)
    times = [max(s["s"], s["e"] - min(0.35, (s["e"] - s["s"]) * 0.2)) for s in data["sahnalar"]]
    cols, cw, ch, pad = 4, 270, 480, 16
    rows = -(-len(times) // cols)
    sheet = Image.new("RGB", (cols * (cw + pad) + pad, rows * (ch + 44 + pad) + pad), "#FFFFFF")
    d, f = ImageDraw.Draw(sheet), ImageFont.truetype(R.FONT, 22)
    for i, (t, j) in enumerate(zip(times, suretter(plan, times, data))):
        x, y = pad + i % cols * (cw + pad), pad + i // cols * (ch + 44 + pad)
        sheet.paste(Image.open(io.BytesIO(j)).resize((cw, ch), Image.LANCZOS), (x, y))
        d.text((x, y + ch + 8), "%d: %.1f с" % (i + 1, t), font=f, fill="#101820")
    sheet.save(out, quality=90)
    print("раскадровка: %s (%.1f с)" % (out, dur))


def oblozhka(plan, out):
    ob = plan.get("oblozhka") or {}
    text = ob.get("matin") or R.die("жоспарда oblozhka.matin бос")
    data, _ = daiynda(plan)
    s = data["sahnalar"][min(len(data["sahnalar"]), max(1, int(ob.get("sahna", 1)))) - 1]
    if s["korinis"] == "jaqyn":
        R.die("обложкаға jaqyn көрінісі жарамайды, oblozhka.sahna мәнін ауыстыр")
    s["jol"], s["usti"], data["sub"] = text.split("\n"), ob.get("teg", ""), []
    with open(out, "wb") as f:
        f.write(suretter(plan, [s["e"] - 0.65], data)[0])
    print("обложка: " + out)


def bolik(cfg, a, b, out):
    """a..b кадрларын бір файлға салады (бөлек процесте жүреді)."""
    with open(cfg, encoding="utf-8") as f:
        data, pics = json.load(f)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS),
                            "-i", "-", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-g", "60", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
    with Bet() as bt:
        p = ashu(bt, data, pics)
        for i in range(a, b):
            p.evaluate("t => kadr(t)", i / FPS)
            enc.stdin.write(p.screenshot(type="jpeg", quality=93))
            if (i - a + 1) % 150 == 0:
                print("телефон: %d/%d кадр" % (i - a + 1, b - a), flush=True)
    enc.stdin.close()
    sys.exit(enc.wait())


def render(plan, out, max_mb=None):
    qarip()
    st = R.load_style(plan)
    st["dybys_effekt"] = bool((plan.get("stil") or {}).get("dybys_effekt"))
    data, dur = daiynda(plan)
    n = round(dur * FPS)
    tmp = tempfile.mkdtemp(prefix="telefon_")
    try:
        with Bet() as b:
            pics = ekrandar(b, plan, data)
        cfg = os.path.join(tmp, "c.json")
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump([data, pics], f)
        q = max(1, min(4, os.cpu_count() or 1, n // 60))
        cut = [n * i // q for i in range(q + 1)]
        files = [os.path.join(tmp, "b%d.mp4" % i) for i in range(q)]
        jobs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), cfg, str(cut[i]), str(cut[i + 1]), files[i]])
                for i in range(q)]
        if any([j.wait() for j in jobs]):
            R.die("кадрларды салу сәтсіз аяқталды")
        lst, vid = os.path.join(tmp, "l.txt"), os.path.join(tmp, "v.mp4")
        with open(lst, "w") as f:
            f.write("".join("file '%s'\n" % x for x in files))
        R.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid])
        voices = [(0.0, plan["dauys_fail"])] if plan.get("dauys_fail") else \
            [(s["_s"], s["dauys"]) for s in plan["sahnalar"] if s.get("dauys")]
        inputs, graph, base = ["-i", vid], [], None
        for i, (s, v) in enumerate(voices):
            inputs += ["-i", R.find(plan, v)]
            graph.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,adelay=%d|%d[d%d]" % (i + 1, s * 1000, s * 1000, i))
        if voices:
            graph.append("%samix=inputs=%d:normalize=0[barlyq]" % ("".join("[d%d]" % i for i in range(len(voices))), len(voices)))
            base = "barlyq"
        aud = voices or plan.get("muzyka") or st["dybys_effekt"]
        cmd = ["ffmpeg", "-y", "-v", "error"]
        if aud:
            graph += R.audio_graph(plan, st, dur, base, inputs, tmp)
            cmd += inputs + ["-filter_complex", ";".join(graph), "-map", "0:v", "-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
        else:
            cmd += inputs + ["-map", "0:v"]
        if max_mb:
            br = int(max_mb * 8000 / dur * 0.94 - 200)
            cmd += ["-c:v", "libx264", "-preset", "fast", "-crf", "18", "-maxrate", "%dk" % br, "-bufsize", "%dk" % br]
        else:
            cmd += ["-c:v", "copy"]
        R.run(cmd + ["-movflags", "+faststart", out])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dur


if __name__ == "__main__":
    bolik(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
