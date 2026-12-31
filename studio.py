"""«Студия» стилі: жылы сұр бөлмедегі шынайы 3D заттар (қызғылт телефон, бұлт, папка, тиын т.б.).
Сахналар алдын ала салынған (studio/*.mp4), сондықтан видео тез дайындалады. reels.py шақырады."""
import hashlib
import json
import math
import os
import subprocess
import wave

R = None  # reels.py
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "studio")
KORINIS = ("telefon", "telefon_tolyq", "ekran", "montazh", "kamera", "papka", "koshiru", "bult", "silteme", "kadrlar",
           "habar", "dybys", "juldyz", "osu", "aqsha", "belgi", "suraq", "jurek", "saat", "syilyq", "nysana", "qulyp",
           "megafon", "ideya", "zymyran", "klient", "sebet", "noutbuk")
STIL = {"ekpin": "#FFC46B", "qoyu": "#3A1620", "subtitr_oryn": 0.77}
KIRU, AINALYM = 45, 90  # клип: 45 кадр заттар шығады, 90 кадр шексіз айналады
SONY = 7                # соңғы кадрларда заттар еріп кетеді


def bar(plan):
    """Жоспарда студия сахнасы бар ма."""
    if plan.get("turi") == "matin":
        return any(sc.get("tema", plan.get("tema")) == "studio" for sc in plan.get("sahnalar", []))
    return bool(plan.get("studio"))


def stil(plan, st):
    if plan.get("turi") == "matin" and plan.get("tema") == "studio":
        st = {**st, **STIL, **plan.get("stil", {})}
    return st


def esik(sc, i):
    k = sc.get("korinis", "telefon")
    if k not in KORINIS:
        R.die("%d-сахна: белгісіз көрініс «%s». Бары: %s" % (i + 1, k, ", ".join(KORINIS)))
    src = os.path.join(DIR, k + ".mp4")
    if not os.path.exists(src):
        R.die("студия клипі жоқ: studio/%s.mp4. Шаблонды жаңартыңыз" % k)
    return k, src


def ekran_suret(path):
    """Телефон экранына түсетін сурет: дөңгелек бұрыш, үстіндегі қара аралша."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageOps
    w, h = 660, 1400
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im = ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.0))
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 92, fill=255)
    d.rounded_rectangle([w / 2 - 95, 57, w / 2 + 95, 111], 27, fill=0)
    return np.asarray(im).astype("float32"), (np.asarray(m) / 255.0).astype("float32")


def clip(plan, sc, i, n, preview, ong=False):
    """Бір сахнаның n кадрлық клипін (preview: бір суретін) дайындайды. ong: видео үстіне қойылады, еріп кетпейді."""
    k, src = esik(sc, i)
    pic = None
    if k == "ekran":
        pic = R.find(plan, sc["ekran"]) if sc.get("ekran") else os.path.join(DIR, "ui.png")
    h = hashlib.sha1()
    for p in (src, pic, os.path.abspath(__file__)):
        if p:
            with open(p, "rb") as f:
                h.update(f.read())
    h.update(json.dumps([k, n, preview, ong]).encode())
    cache = os.path.join(R.VOICE_DIR, "studio")
    os.makedirs(cache, exist_ok=True)
    out = os.path.join(cache, h.hexdigest()[:16] + (".jpg" if preview else ".mp4"))
    if os.path.exists(out):
        return out
    loop = "trim=end_frame=%d,loop=loop=-1:size=%d:start=%d,trim=end_frame=%d,setpts=N/%d/TB" % (
        KIRU + AINALYM, AINALYM, KIRU, n, R.FPS)
    part = out + (".part.jpg" if preview else ".part.mp4")
    rgb_in = "scale=in_color_matrix=bt709:in_range=tv,format=rgb24"
    up = "scale=%d:%d:flags=lanczos,unsharp=5:5:0.5,setsar=1" % (R.W, R.H)
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-r", str(R.FPS)]
    if preview:
        f = min(KIRU + AINALYM - 1, max(0, n - SONY - 2))
        img = R.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "select=eq(n\\,%d),%s" % (f, rgb_in), "-frames:v", "1",
                     "-f", "rawvideo", "-"]).stdout
        _jaz(part, _ekran(img, f, pic) if pic else img)
        os.replace(part, out)
        return out
    end = max(0, n - SONY) / R.FPS
    tail = "" if ong else (";[1:v]trim=end_frame=1,loop=loop=-1:size=1,trim=end_frame=%d,setpts=N/%d/TB,format=yuva420p,"
                           "fade=t=in:st=%.3f:d=%.3f:alpha=1[z];[a][z]overlay=format=yuv420[b]" % (n, R.FPS, end, SONY / R.FPS))
    last = "[a]" if ong else "[b]"
    if not pic:
        R.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", src, "-filter_complex",
               "[0:v]%s[a]%s;%s%s,format=yuv420p[v]" % (loop, tail, last, up), "-map", "[v]"] + enc + [part])
    else:
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", loop + "," + rgb_in, "-f", "rawvideo", "-"],
                               stdout=subprocess.PIPE)
        w, hh = _olshem(src)
        put = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, hh),
                                "-r", str(R.FPS), "-i", "-", "-i", src, "-filter_complex",
                                "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[a]%s;%s%s,format=yuv420p[v]"
                                % (tail, last, up), "-map", "[v]"] + enc + [part], stdin=subprocess.PIPE)
        for j in range(n):
            buf = dec.stdout.read(w * hh * 3)
            if len(buf) < w * hh * 3:
                break
            f = j if j < KIRU + AINALYM else KIRU + (j - KIRU) % AINALYM
            put.stdin.write(_ekran(buf, f, pic, j).tobytes())
        put.stdin.close()
        if dec.wait() or put.wait():
            R.die("экран сахнасын салу сәтсіз аяқталды")
    os.replace(part, out)
    return out


_kesh = {}


def _olshem(src):
    s = json.loads(R.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_streams", "-of", "json", src]).stdout)
    return s["streams"][0]["width"], s["streams"][0]["height"]


def _ekran(buf, f, pic, j=None):
    """Пайдаланушы суретін телефон экранына перспективамен түсіреді. Шағылысқан жарық сақталады."""
    import cv2
    import numpy as np
    if pic not in _kesh:
        with open(os.path.join(DIR, "ekran.json")) as t:
            _kesh[pic] = ekran_suret(pic) + (json.load(t), _olshem(os.path.join(DIR, "ekran.mp4")))
    im, mask, track, (w, h) = _kesh[pic]
    fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3).astype("float32")
    dst = np.float32([[x * w, (1 - y) * h] for x, y in track[str(f)]])
    ih, iw = mask.shape
    m = cv2.getPerspectiveTransform(np.float32([[0, 0], [iw, 0], [iw, ih], [0, ih]]), dst)
    x = min(1, max(0, ((f if j is None else j) / R.FPS - 0.45) / 0.35))
    on = x * x * (3 - 2 * x)
    warp = cv2.warpPerspective(im * mask[..., None] * (on * 0.96), m, (w, h), flags=cv2.INTER_AREA)
    return np.clip(255 - (255 - fr) * (255 - warp) / 255, 0, 255).astype(np.uint8)


def _jaz(path, img):
    import numpy as np
    from PIL import Image
    w, h = _olshem(os.path.join(DIR, "telefon.mp4"))
    Image.fromarray(np.frombuffer(img, np.uint8).reshape(h, w, 3) if isinstance(img, bytes) else img).resize(
        (R.W, R.H), Image.LANCZOS).save(path, quality=93)


# ------------------------------------------------------------ жазу мен уақыт

def taqyryp(sc, st):
    """Сахнаның үстіндегі тақырып, сөзбен шығады. Экран сахнасында телефонның астына түседі."""
    text = sc.get("matin", "").strip()
    if not text:
        return []
    s, e = sc["_s"], sc["_e"] - SONY / R.FPS
    size, lines = R.fit(text, 92, R.W - 150, 2)
    marks = {_norm(m) for m in sc.get("ekpin_soz", [])}
    orta = 0.695 if sc.get("korinis") == "ekran" else 0.148 if len(lines) == 1 else 0.132
    total = len(text.split())
    step, ev, k = min(0.22, (e - s) * 0.5 / max(1, total)), [], 0
    for i, ln in enumerate(lines):
        y = R.H * orta + (i - (len(lines) - 1) / 2) * size * 1.2
        x = R.W / 2 - R.text_width(ln, size) / 2
        for w in ln.split():
            ww = R.text_width(w, size)
            col = st["ekpin"] if _norm(w) in marks else "#FFF8EF"
            ev.append((4, s + 0.12 + k * step, e, "{\\an5\\fs%d\\1c%s\\bord5\\3c%s\\blur1\\shad4\\4a&H70&"
                       "\\move(%d,%d,%d,%d,0,180)\\fad(140,120)}%s" % (
                           R.ass_size(size), R.ass_color(col), R.ass_color(st["qoyu"]), x + ww / 2, y + 34, x + ww / 2, y, R.esc(w))))
            x += ww + R.text_width(" ", size)
            k += 1
    return ev


def _norm(x):
    return "".join(c for c in x.lower() if c.isalnum())


def sozder(plan, sc, st):
    """Дауыспен бірге жанатын субтитр."""
    words = sc.get("_words")
    if not words:
        toks = [w for w in (sc.get("oqu") or "").split() if _norm(w)]
        if not toks:
            return []
        span = sc["_e"] - sc["_s"]
        parts = R.speech_parts(R.find(plan, sc["dauys"])) if sc.get("dauys") else [(0.05, max(0.4, span - 0.35))]
        words = [{**w, "s": w["s"] + sc["_s"], "e": w["e"] + sc["_s"]} for w in R.spread_words(toks, parts)]
    return [(l, a, min(b, sc["_e"]), t) for l, a, b, t in R.subtitle_events({"sozder": words}, st) if a < sc["_e"]]


def uaqyt(plan):
    """Бір аудио файл (dauys_fail) мен sozder_fail берілсе, сахналар дауысқа дәлденеді."""
    if not (plan.get("dauys_fail") and plan.get("sozder_fail")):
        return
    with open(R.find(plan, plan["sozder_fail"]), encoding="utf-8") as f:
        words = json.load(f)["sozder"]
    sc, k = plan["sahnalar"], 0
    n = [len([w for w in (x.get("oqu") or "").split() if _norm(w)]) for x in sc]
    if 0 in n:
        R.die("%d-сахнада oqu жоқ. Бір аудиомен жұмыс істегенде әр сахнаға дауыс мәтінін жазыңыз" % (n.index(0) + 1))
    if sum(n) != len(words):
        R.die("сахналардағы oqu сөздері (%d) дауыс сөздеріне (%d) тең емес. matin.txt пен oqu мәтіні бірдей болсын" % (
            sum(n), len(words)))
    end, starts = R.probe(R.find(plan, plan["dauys_fail"]))["dur"] + 0.4, []
    for x, m in zip(sc, n):
        x["_words"] = words[k:k + m]
        starts.append(0.0 if k == 0 else max(0.0, words[k]["s"] - 0.12))
        k += m
    for x, a, b in zip(sc, starts, starts[1:] + [end]):
        x["uzaqtygy"] = max(0.4, b - a)


# ------------------------------------------------------------ дыбыс

def belgiler(plan):
    if plan.get("turi") == "matin":
        ss = [sc["_s"] for sc in plan["sahnalar"] if sc.get("tema", plan.get("tema")) == "studio"]
    else:
        ss = [float(x["s"]) for x in plan.get("studio", [])]
    return [m for s in ss for m in (("swish", max(0, s - 0.08)), ("pop", s + 0.16), ("pop", s + 0.5), ("pop", s + 0.72))]


def muzyka(path, dur):
    """Жеңіл бит. Түгел есептеп шығарылады, сондықтан жарнамада да еркін қолданылады."""
    import numpy as np
    sr, bpm = 44100, 104
    n, b, rng = int((dur + 1) * sr), 60 / bpm, np.random.default_rng(3)
    y = np.zeros(n)

    def put(t, x, g):
        i = int(t * sr)
        if i < n:
            y[i:i + len(x)] += x[:n - i] * g

    def shu(d, lo, hi):
        m = int(d * sr)
        f, z = np.fft.rfftfreq(m, 1 / sr), np.fft.rfft(rng.normal(size=m))
        z *= np.exp(-((np.log(f + 1) - math.log(math.sqrt(lo * hi))) / (0.6 * math.log(hi / lo))) ** 2)
        x = np.fft.irfft(z, m)
        return x / np.abs(x).max()
    t1, t2 = np.arange(int(0.25 * sr)) / sr, np.arange(int(0.5 * sr)) / sr
    kick = np.sin(2 * np.pi * (48 * t1 + 3.2 * (1 - np.exp(-30 * t1)))) * np.exp(-14 * t1)
    hat = shu(0.06, 5000, 14000) * np.exp(-70 * np.arange(int(0.06 * sr)) / sr)
    clap = shu(0.12, 900, 5000) * np.exp(-32 * np.arange(int(0.12 * sr)) / sr)
    prog = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    for k in range(int((dur + 1) / b)):
        put(k * b, kick, 0.55 if k % 2 == 0 else 0.25)
        put((k + 0.5) * b, hat, 0.10)
        if k % 2:
            put(k * b, clap, 0.16)
        ch = prog[(k // 4) % 4]
        for off, f in ((0, ch[0]), (0.5, ch[1 + k % 2])):
            put((k + off) * b, (np.sin(4 * np.pi * f * t2) + 0.3 * np.sin(8 * np.pi * f * t2)) * np.exp(-8 * t2)
                * np.minimum(t2 / 0.004, 1), 0.14)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((np.clip(y * 0.9, -1, 1) * 32767).astype("<i2").tobytes())
