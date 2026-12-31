#!/usr/bin/env python3
"""Kundyz Reels: телефоннан Reels монтаждайтын құрал.

Командалар:
  tekseru                         орта дайын ба
  pauza  VIDEO                    ұзын үнсіздікті қиып тастау
  sozder VIDEO [--matin F.txt]    сөзді уақытымен шығарып, жоспар (JSON) жасау
  dauystar                        ИИ дауыстардың үлгілерін жазу
  dauys  JOSPAR                   мәтін-видеоға ИИ дауыс жазу (Piper)
  kadr   JOSPAR                   раскадровка суреті
  render JOSPAR                   дайын видео
  oblozhka JOSPAR                 обложка суреті
  bet    VIDEO                    обложкаға лайық кадрларды көрсету
  ulgi   VIDEO                    үлгі рилстің стилін талдау
"""
import argparse
import base64
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import wave
import zipfile

import effekt
import studio

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "Бастапқы")
OUT = os.path.join(BASE, "Дайын")
ESKIZ = os.path.join(BASE, "Раскадровка")
W, H, FPS = 1080, 1920, 30
VOICE = "kk_KZ-issai-high"
VOICE_DIR = os.path.expanduser("~/.cache/kundyz-reels")
FONT = os.path.join(VOICE_DIR, "Montserrat-ExtraBold.ttf")
FONT_NAME = "Montserrat ExtraBold"
FONT_URL = "https://raw.githubusercontent.com/JulietaUla/Montserrat/v9.000/fonts/ttf/Montserrat-ExtraBold.ttf"
SEG_MODEL = os.path.join(VOICE_DIR, "selfie_multiclass.tflite")
SEG_URL = ("https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/"
           "float32/latest/selfie_multiclass_256x256.tflite")
SKILDER = ("agent-browser", "find-skills", "remotion-best-practices", "elevenlabs-ozvuchka")
REMOTION = "https://github.com/remotion-dev/skills"
THEMES = ("qoyu", "taza", "ekpin", "kollazh", "tech", "altyn", "mult", "3d", "studio")
D3 = os.path.join(BASE, "ush_d")
D3_ZAT = ("noutbuk", "telefon", "eki_telefon", "habar", "video", "pikir", "batyrma", "baspaldaq", "qaishy",
          "kofe", "papka", "silteme", "nysana", "osu", "aqsha", "dayin", "suraq",
          "kundyz", "robot", "zymyran", "magnit", "voronka", "portal", "syilyq", "megafon", "laik", "galamshar", "domino",
          "almaz", "kubok", "lampa", "nlo", "saat", "mikrofon", "shar", "qulyp", "teledidar", "kamera")
D3_FON = ("jasyl", "qara", "sary", "qyzyl", "kok", "aq", "kulgin")
SUB_STYLES = ("qarapaiym", "plashka", "neon", "sozben", "zhumsaq", "laim", "aynek")
GOLD = "#E9BE62"
LAIM = "#C8FF2E"

STYLE = {
    "ekpin": "#19D3B0", "qoyu": "#101820", "ashyq": "#FFFFFF",
    "subtitr_olshem": 78, "subtitr_oryn": 0.70, "soz_sany": 3,
    "bas_arip": False, "instagram": "", "dybys_effekt": True,
    "subtitr_stil": "qarapaiym", "progress": False,
}


def die(msg):
    sys.exit("ҚАТЕ: " + msg)


def fetch(url, path, what):
    """Файл жоқ болса, бір рет жүктейді."""
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        urllib.request.urlretrieve(url, path + ".part")
        os.replace(path + ".part", path)
    except OSError as e:
        die("%s жүктелмеді, желіге рұқсатты (толық) тексеріңіз: %s" % (what, e))


def unpack_3d():
    """Телефоннан бір файл болып жүктелген 3D бумасын (ush_d.zip) ашады."""
    z = os.path.join(BASE, "ush_d.zip")
    if os.path.exists(z) and not os.path.exists(os.path.join(D3, "sahna.html")):
        with zipfile.ZipFile(z) as f:
            f.extractall(BASE)


def skilder():
    """Claude скилдерін .claude/skills ішіне қояды: skilder.zip және Remotion (ресми қоймасынан)."""
    dst = os.path.join(BASE, ".claude", "skills")
    z = os.path.join(BASE, "skilder.zip")
    if os.path.exists(z):
        with zipfile.ZipFile(z) as f:
            sig = "".join("%08x" % i.CRC for i in f.infolist() if not i.is_dir())
            mark = os.path.join(dst, ".skilder")
            old = open(mark).read() if os.path.exists(mark) else ""
            names = {n.split("/")[2] for n in f.namelist() if n.startswith(".claude/") and n.count("/") > 2}
            if old != sig or any(not os.path.exists(os.path.join(dst, n, "SKILL.md")) for n in names):
                f.extractall(BASE)
                with open(mark, "w") as m:
                    m.write(sig)
    rem = os.path.join(dst, "remotion-best-practices")
    if not os.path.exists(os.path.join(rem, "SKILL.md")) and shutil.which("git"):
        with tempfile.TemporaryDirectory() as t:
            try:
                subprocess.run(["git", "clone", "-q", "--depth", "1", REMOTION, t], check=True, timeout=180,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for d, _, fs in os.walk(t):
                    if "SKILL.md" in fs and os.path.basename(d) == "remotion-best-practices":
                        shutil.rmtree(rem, ignore_errors=True)
                        shutil.copytree(d, rem)
                        break
            except (subprocess.SubprocessError, OSError):
                pass
    return [n for n in SKILDER if os.path.exists(os.path.join(dst, n, "SKILL.md"))]


def bezeu():
    """Иконка, терминал, батырма, тег және бетті тексеру: ush_d/bezeu.py."""
    if D3 not in sys.path:
        sys.path.insert(0, D3)
    import bezeu as m
    return m


def run(cmd, **kw):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
    if p.returncode:
        die("%s\n%s" % (cmd[0], p.stderr.decode("utf-8", "replace")[-1800:]))
    return p


def load_style(plan=None):
    st = dict(STYLE)
    path = os.path.join(BASE, "stil.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            st.update(json.load(f))
    st.update((plan or {}).get("stil", {}))
    if st["subtitr_stil"] not in SUB_STYLES:
        die("белгісіз субтитр стилі: %s. Бары: %s" % (st["subtitr_stil"], ", ".join(SUB_STYLES)))
    return st


def load_plan(path):
    if not os.path.exists(path):
        die("жоспар табылмады: " + path)
    with open(path, encoding="utf-8") as f:
        try:
            plan = json.load(f)
        except json.JSONDecodeError as e:
            die("жоспар JSON қатесі: %s" % e)
    plan["_dir"] = os.path.dirname(os.path.abspath(path))
    plan["_name"] = os.path.splitext(os.path.basename(path))[0]
    return plan


def find(plan, name):
    for root in (plan["_dir"], SRC, BASE, os.getcwd()):
        p = os.path.join(root, name)
        if os.path.exists(p):
            return p
    die("файл табылмады: " + name)


def probe(path):
    p = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    d = json.loads(p.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = any(s["codec_type"] == "audio" for s in d["streams"])
    return {"dur": float(d["format"].get("duration", 0)), "audio": a,
            "hdr": bool(v) and v.get("color_transfer") in ("arib-std-b67", "smpte2084")}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ass_color(h, alpha=0):
    r, g, b = rgb(h)
    return "&H%02X%02X%02X%02X" % (alpha, b, g, r)


def readable_on(h):
    r, g, b = rgb(h)
    return "#101820" if 0.299 * r + 0.587 * g + 0.114 * b > 140 else "#FFFFFF"


def text_width(text, size):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, int(size)).getlength(text)


def wrap(text, size, max_w):
    lines, cur = [], ""
    for part in text.split("\n"):
        for w in part.split():
            t = (cur + " " + w).strip()
            if cur and text_width(t, size) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            lines.append(cur)
        cur = ""
    return lines


def fit(text, size, max_w, max_lines):
    """Мәтін сыйғанша өлшемін кішірейтеді."""
    while size > 30:
        lines = wrap(text, size, max_w)
        if len(lines) <= max_lines and all(text_width(x, size) <= max_w for x in lines):
            break
        size -= 4
    return size, wrap(text, size, max_w)


# ------------------------------------------------------------ сөздер

def silences(path, min_len=0.45, noise=-34):
    p = run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af",
             "silencedetect=noise=%ddB:d=%.2f" % (noise, min_len), "-f", "null", "-"])
    log = p.stderr.decode("utf-8", "replace")
    starts = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", log)]
    if len(ends) < len(starts):
        ends.append(probe(path)["dur"])
    return list(zip(starts, ends))


def speech_parts(path):
    dur, pos, parts = probe(path)["dur"], 0.0, []
    for a, b in silences(path, 0.3):
        if a - pos > 0.12:
            parts.append((pos, a))
        pos = b
    if dur - pos > 0.12:
        parts.append((pos, dur))
    return parts or [(0.0, dur)]


def spread_words(words, parts):
    """Сөздерді ұзындығына қарай сөйлеген бөліктерге үлестіреді."""
    total = sum(b - a for a, b in parts)
    weights = [len(w) + 2 for w in words]
    k = total / sum(weights)

    def at(x):
        for a, b in parts:
            if x <= b - a + 1e-6:
                return a + x
            x -= b - a
        return parts[-1][1]

    out, pos = [], 0.0
    for w, wt in zip(words, weights):
        s, e = at(pos + 0.001), at(pos + wt * k)
        out.append({"s": round(s, 2), "e": round(max(e, s + 0.08), 2), "t": w})
        pos += wt * k
    return out


def cmd_pauza(a):
    info = probe(a.video)
    if not info["audio"]:
        die("видеода дыбыс жоқ")
    keep, pos = [], 0.0
    for s, e in silences(a.video, a.min):
        s2, e2 = s + 0.12, e - 0.12
        if e2 <= s2:
            continue
        if s2 > pos:
            keep.append((pos, s2))
        pos = e2
    if info["dur"] - pos > 0.05:
        keep.append((pos, info["dur"]))
    expr = "+".join("between(t,%.3f,%.3f)" % x for x in keep)
    out = a.out or os.path.splitext(a.video)[0] + "_qysqa.mp4"
    # Түс белгісі (HDR) render кезінде дұрыс өңделуі үшін осында түзетіледі.
    vf = "fps=%d,%sselect='%s',setpts=N/%d/TB" % (FPS, hdr_fix(info), expr, FPS)
    run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-vf", vf,
         "-af", "aselect='%s',asetpts=N/SR/TB" % expr, "-c:v", "libx264", "-crf", "16",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out])
    print("%s: %.1f с → %.1f с" % (out, info["dur"], probe(out)["dur"]))


def load_audio(path):
    """Дыбысты ffmpeg арқылы оқиды (16 кГц, моно)."""
    import numpy as np
    raw = run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]).stdout
    return np.frombuffer(raw, np.float32).copy()


def hear(a):
    """Дыбыстан сөздерді уақытымен таниды. Whisper орнатылмаса None қайтарады."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(load_audio(a.video), language=a.til, word_timestamps=True, vad_filter=True,
                               condition_on_previous_text=False)
    return [{"s": round(w.start, 2), "e": round(w.end, 2), "t": w.word.strip()}
            for s in segs for w in (s.words or []) if w.word.strip()]


def align_words(toks, heard):
    """Дұрыс мәтіннің сөздерін танылған сөздердің уақытына байлайды."""
    from difflib import SequenceMatcher

    def norm(x):
        return "".join(c for c in x.lower() if c.isalnum())

    a, b = [norm(t) for t in toks], [norm(h["t"]) for h in heard]
    n, m = len(a), len(b)
    best = [[0.0] * (m + 1) for _ in range(n + 1)]
    gain = [[0.0] * m for _ in range(n)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            r = SequenceMatcher(None, a[i], b[j], autojunk=False).ratio()
            gain[i][j] = r if r >= 0.5 else 0.0
            best[i][j] = max(best[i + 1][j], best[i][j + 1], gain[i][j] + best[i + 1][j + 1])
    hit, i, j = {}, 0, 0
    while i < n and j < m:
        if gain[i][j] and best[i][j] == gain[i][j] + best[i + 1][j + 1]:
            hit[i] = j
            i, j = i + 1, j + 1
        elif best[i][j] == best[i + 1][j]:
            i += 1
        else:
            j += 1
    if len(hit) < 0.4 * n:
        return None
    # Whisper бір сөзді екіге бөлсе, екеуінің де уақыты алынады.
    busy, span = set(hit.values()), {}
    for i, j in hit.items():
        lo, hi, text = j, j, b[j]
        for step in (-1, 1):
            q = j + step
            if 0 <= q < m and q not in busy:
                t = b[q] + text if step < 0 else text + b[q]
                was = SequenceMatcher(None, a[i], text, autojunk=False).ratio()
                if SequenceMatcher(None, a[i], t, autojunk=False).ratio() > was:
                    lo, hi, text = min(lo, q), max(hi, q), t
                    busy.add(q)
        span[i] = (lo, hi)
    out, i = [], 0
    while i < n:
        if i in span:
            lo, hi = span[i]
            out.append({"s": heard[lo]["s"], "e": heard[hi]["e"], "t": toks[i]})
            i += 1
            continue
        k = i
        while k < n and k not in span:
            k += 1
        # Сәйкес келмеген сөздер осы аралықта естілген сөздердің орнына бөлінеді.
        lo = span[i - 1][1] + 1 if i else 0
        hi = span[k][0] if k < n else m
        s = heard[lo - 1]["e"] if lo else heard[0]["s"]
        e = heard[hi]["s"] if hi < m else heard[-1]["e"]
        if hi > lo:
            s, e = heard[lo]["s"], heard[hi - 1]["e"]
        need = 0.12 * (k - i)
        if e - s < need and out:  # орын жоқ болса, алдыңғы сөзден бөліп алады
            s = max(out[-1]["s"] + 0.08, e - need)
            out[-1]["e"] = round(min(out[-1]["e"], s), 2)
        elif e - s < need:
            s = max(0.0, e - need)
        out += spread_words(toks[i:k], [(s, max(e, s + 0.05))])
        i = k
    for x, y in zip(out, out[1:]):
        y["s"] = max(y["s"], x["s"])
        x["e"] = round(max(x["s"], min(x["e"], y["s"])), 2)
        y["e"] = max(y["e"], y["s"])
    return out


def cmd_sozder(a):
    info = probe(a.video)
    if not info["audio"]:
        die("видеода дыбыс жоқ. «matin» түріндегі жоспарды қолданыңыз")
    heard = hear(a)
    if a.matin:
        with open(a.matin, encoding="utf-8") as f:
            toks = [t for t in f.read().split() if any(c.isalnum() for c in t)]
        if not toks:
            die("мәтін бос")
        words = align_words(toks, heard) if heard else None
        if words is None:
            print("ескерту: мәтін дауысқа сәйкес келмеді немесе сөз танылмады, уақыты шамамен бөлінді")
            words = spread_words(toks, speech_parts(a.video))
    else:
        if heard is None:
            die("faster-whisper жоқ: bash setup.sh іске қосыңыз немесе --matin беріңіз")
        words = heard
        if not words:
            die("сөз танылмады")
    plan = {"turi": "video", "video": os.path.basename(a.video), "sozder": words,
            "zum": [], "jazu": [], "art": [], "shaqyru": {"matin": "", "uzaqtygy": 3},
            "oblozhka": {"matin": "", "uaqyt": round(min(1.0, info["dur"] / 2), 2)}, "muzyka": ""}
    out = a.out or os.path.splitext(a.video)[0] + ".json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print("жоспар: %s, %d сөз\n%s" % (out, len(words), " ".join(w["t"] for w in words)))


# ------------------------------------------------------------ ASS мәтін

def ts(t):
    c = int(round(max(0, t) * 100))
    return "%d:%02d:%02d.%02d" % (c // 360000, c // 6000 % 60, c // 100 % 60, c % 100)


def esc(t):
    return t.replace("\\", "/").replace("{", "(").replace("}", ")")


def ass_doc(events):
    head = ("[Script Info]\nScriptType: v4.00+\nYCbCr Matrix: TV.709\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\n"
            "ScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, "
            "SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, "
            "Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: D,%s,70,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
            % (W, H, FONT_NAME))
    return head + "\n".join("Dialogue: %d,%s,%s,D,,0,0,0,,%s" % (l, ts(s), ts(e), t)
                            for l, s, e, t in events) + "\n"


def round_rect(w, h, r):
    r = min(r, w / 2, h / 2)
    c = r * 0.45
    pts = ("m {r} 0 l {a} 0 b {b} 0 {w} {c} {w} {r} l {w} {d} b {w} {e} {b} {h} {a} {h} "
           "l {r} {h} b {c} {h} 0 {e} 0 {d} l 0 {r} b 0 {c} {c} 0 {r} 0")
    v = dict(r=r, a=w - r, b=w - c, w=w, c=c, d=h - r, e=h - c, h=h)
    return pts.format(**{k: int(round(x)) for k, x in v.items()})


def plaque(text, s, e, cy, st, size=60, accent=False, glass=False):
    """Дөңгеленген фондағы жазу, астынан көтеріліп шығады."""
    size, lines = fit(text, size, W - 260, 3)
    bw = max(text_width(x, size) for x in lines) * 1.0 + 90
    bh = len(lines) * size * 1.22 + 56
    bg = st["ekpin"] if accent else st["qoyu"]
    fg = readable_on(bg)
    if glass:  # мөлдір фон, жіңішке ақ жиек
        bg, fg = st["qoyu"], "#FFFFFF"
    x = W / 2
    fx = "\\fad(140,140)"
    box = "{\\an7\\p1\\bord%d\\3c&HFFFFFF&\\3a&H70&\\shad0\\1c%s\\1a&H%s&\\move(%d,%d,%d,%d,0,220)%s}%s" % (
        3 if glass else 0, ass_color(bg), "80" if glass else "00" if accent else "18", x - bw / 2, cy - bh / 2 + 50, x - bw / 2, cy - bh / 2,
        fx, round_rect(bw, bh, 34))
    ev = [(5, s, e, box)]
    for i, ln in enumerate(lines):
        y = cy + (i - (len(lines) - 1) / 2) * size * 1.22
        ev.append((6, s, e, "{\\an5\\fs%d\\1c%s\\move(%d,%d,%d,%d,0,220)%s}%s" % (
            ass_size(size), ass_color(fg), x, y + 50, x, y, fx, esc(ln))))
    return ev


# libass қаріп өлшемін usWinAscent+usWinDescent бойынша есептейді, PIL em бойынша.
ASS_K = 1.5620


def ass_size(px):
    return int(round(px * ASS_K))


def chunks(words, n, size):
    out, cur = [], []
    for w in words:
        line = " ".join(x["t"] for x in cur + [w])
        gap = cur and w["s"] - cur[-1]["e"] > 0.6
        stop = cur and cur[-1]["t"][-1:] in ".!?…"
        if cur and (len(cur) >= n or gap or stop or text_width(line, size) > W - 200):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


def styled_words(g, i, s, e, size, y, st):
    """Субтитрдің қосымша стильдері. g: фразаның сөздері, i: қазір айтылып тұрған сөз."""
    kind, ev = st["subtitr_stil"], []
    x = W / 2 - text_width(" ".join(w["t"] for w in g), size) / 2
    for j, w in enumerate(g):
        ww = text_width(w["t"], size)
        cx, on = x + ww / 2, j == i or w.get("a")
        x += ww + text_width(" ", size)
        if kind in ("sozben", "aynek") and j > i:          # сөз айтылғанда ғана шығады
            continue
        col, tags = st["ashyq"], "\\bord7\\3c%s\\shad3" % ass_color(st["qoyu"])
        if kind == "plashka" and on:
            bw, bh = ww + 34, size * 1.28
            ev.append((3, s, e, "{\\an7\\p1\\bord0\\shad0\\1c%s\\pos(%d,%d)}%s" % (
                ass_color(st["ekpin"]), cx - bw / 2, y - bh / 2, round_rect(bw, bh, 20))))
            col, tags = readable_on(st["ekpin"]), "\\bord0\\shad0"
        elif kind == "laim" and on:             # қисық жапсырма, астында ақ қабаты
            bw, bh = ww + 40, size * 1.24
            for lay, col, off in ((2, "#FFFFFF", 9), (3, LAIM, 0)):
                ev.append((lay, s, e, "{\\an5\\p1\\bord0\\shad0\\1c%s\\frz2.5\\pos(%d,%d)}%s" % (
                    ass_color(col), cx + off, y + off, round_rect(bw, bh, 12))))
            col, tags = "#101820", "\\bord0\\shad0\\frz2.5"
        elif kind == "aynek" and on:            # мөлдір плашка, жіңішке ақ жиек
            bw, bh = ww + 40, size * 1.3
            ev.append((3, s, e, "{\\an5\\p1\\bord3\\3c&HFFFFFF&\\3a&H50&\\shad0\\1c%s\\1a&H60&\\pos(%d,%d)%s}%s" % (
                ass_color(st["ekpin"]), cx, y, "\\fad(90,0)" if j == i else "", round_rect(bw, bh, 26))))
            col, tags = "#FFFFFF", "\\bord3\\3c&H000000&\\3a&H80&\\blur3\\shad0"
        elif kind == "neon" and on:
            ev.append((3, s, e, "{\\an5\\pos(%d,%d)\\fs%d\\1c%s\\bord14\\3c%s\\blur16\\shad0}%s" % (
                cx, y, ass_size(size), ass_color(st["ekpin"]), ass_color(st["ekpin"]), esc(w["t"]))))
            col, tags = "#FFFFFF", "\\bord2\\3c%s\\shad0" % ass_color(st["ekpin"])
        elif kind == "zhumsaq":
            tags = "\\bord3\\3c&H000000&\\3a&H90&\\blur6\\shad0"
            col = st["ekpin"] if w.get("a") else col
        elif on:
            col = st["ekpin"]
        place = "\\pos(%d,%d)" % (cx, y)
        if kind in ("sozben", "aynek") and j == i:
            place = "\\move(%d,%d,%d,%d,0,130)\\fad(90,0)" % (cx, y + 30, cx, y)
        ev.append((4, s, e, "{\\an5%s\\fs%d\\1c%s%s}%s" % (place, ass_size(size), ass_color(col), tags, esc(w["t"]))))
    return ev


def subtitle_events(plan, st):
    size, y = st["subtitr_olshem"], int(H * st["subtitr_oryn"])
    words = [dict(w) for w in plan.get("sozder", []) if w["t"].strip()]
    if st["bas_arip"]:
        for w in words:
            w["t"] = w["t"].upper()
    ev, groups = [], chunks(words, st["soz_sany"], size)
    for gi, g in enumerate(groups):
        nxt = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.4
        end = min(g[-1]["e"] + 0.4, nxt)
        gs = size
        full = " ".join(w["t"] for w in g)
        while text_width(full, gs) > W - 120 and gs > 36:
            gs -= 3
        for i, w in enumerate(g):
            s = w["s"]
            e = g[i + 1]["s"] if i + 1 < len(g) else end
            if e - s < 0.02:
                continue
            if st["subtitr_stil"] != "qarapaiym":
                ev += styled_words(g, i, s, e, gs, y, st)
                continue
            txt = " ".join("{\\1c%s}%s" % (
                ass_color(st["ekpin"] if j == i or x.get("a") else st["ashyq"]), esc(x["t"]))
                for j, x in enumerate(g))
            pop = "\\fscx86\\fscy86\\t(0,110,\\fscx100\\fscy100)" if i == 0 else ""
            ev.append((3, s, e, "{\\an5\\pos(%d,%d)\\fs%d\\bord7\\3c%s\\shad3%s}%s" % (
                W / 2, y, ass_size(gs), ass_color(st["qoyu"]), pop, txt)))
    return ev


def overlay_events(plan, st, dur):
    ev = []
    places = {"joghary": 0.20, "ortasy": 0.45, "tomen": 0.83}
    for j in plan.get("jazu", []):
        cy = H * places.get(j.get("oryn", "joghary"), 0.20)
        ev += plaque(j["matin"], j["s"], min(j["e"], dur), cy, st, 62, j.get("ekpin", False),
                     j.get("aynek", False))
    if st["progress"]:
        bar = "{\\an7\\p1\\bord0\\shad0\\pos(0,0)\\1c%s\\1a&H%s&%s}m 0 0 l %d 0 %d 14 0 14"
        ev.append((8, 0, dur, bar % (ass_color("#FFFFFF"), "B0", "", W, W)))
        ev.append((9, 0, dur, bar % (ass_color(st["ekpin"]), "00", "\\fscx0\\t(0,%d,\\fscx100)" % (dur * 1000), W, W)))
    c = plan.get("shaqyru") or {}
    if c.get("matin"):
        ev += plaque(c["matin"], max(0, dur - c.get("uzaqtygy", 3)), dur, H * 0.56, st, 74, True)
    if c.get("batyrma"):
        ev += bezeu().batyrma(sys.modules[__name__], c["batyrma"], max(0, dur - c.get("uzaqtygy", 3)), dur, st)
    if st["instagram"]:
        ev.append((2, 0, dur, "{\\an5\\pos(%d,%d)\\fs%d\\1a&H50&\\bord2\\3a&H90&\\3c&H000000&}%s" % (
            W / 2, H * 0.115, ass_size(32), esc("@" + st["instagram"].lstrip("@")))))
    return ev


# ------------------------------------------------------------ дыбыс

def tone(path, kind):
    """Дыбыс эффектісін есептеп шығарады, бөтен дыбыс файлы қолданылмайды."""
    import numpy as np
    sr = 48000
    y = effekt.dybys(kind, sr)
    if y is not None:
        n = len(y)
    elif kind == "swish":
        n = int(sr * 0.30)
        x = np.random.default_rng(7).normal(size=n)
        t = np.linspace(0, 1, n)
        y, lp = np.zeros(n), 0.0
        for i in range(n):
            lp += (0.03 + 0.35 * t[i]) * (x[i] - lp)
            y[i] = lp
        y *= np.sin(math.pi * t) ** 2 * 0.35
    else:
        n = int(sr * 0.5)
        t = np.arange(n) / sr
        y = (np.sin(2 * math.pi * 880 * t) + 0.5 * np.sin(2 * math.pi * 1320 * t)) * np.exp(-9 * t) * 0.16
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


def audio_graph(plan, st, dur, base_label, inputs, tmp):
    """Дауыс + эффект + музыка. inputs тізіміне файл қосып, сүзгі мәтінін қайтарады."""
    parts, mix = [], []
    if base_label:
        parts.append("[%s]aresample=48000,aformat=channel_layouts=stereo,"
                     "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad,atrim=0:%.3f[voice]" % (base_label, dur))
    else:
        parts.append("anullsrc=r=48000:cl=stereo,atrim=0:%.3f[voice]" % dur)
    voice = "voice"
    if plan.get("muzyka"):
        own = plan["muzyka"] == "studio"
        if own:
            studio.muzyka(os.path.join(tmp, "muz.wav"), dur)
        inputs += ["-stream_loop", "-1", "-i", os.path.join(tmp, "muz.wav") if own else find(plan, plan["muzyka"])]
        i = inputs.count("-i") - 1
        vol = float(plan.get("muzyka_dauysy", 0.45 if own else 0.16))
        parts.append("[voice]asplit[voice2][key]")
        parts.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:%.3f,volume=%.2f,"
                     "afade=t=out:st=%.2f:d=1[mus]" % (i, dur, vol, max(0, dur - 1)))
        parts.append("[mus][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck]")
        voice = "voice2"
        mix.append("[duck]")
    mix.insert(0, "[%s]" % voice)
    if st["dybys_effekt"]:
        marks = [("swish", j["s"]) for j in plan.get("jazu", [])]
        if plan.get("turi") == "matin":
            marks += [("swish", sc["_s"]) for sc in plan["sahnalar"][1:] if sc.get("tema", plan.get("tema")) == "3d"]
            marks += [("swish", sc["_s"] + 0.15) for sc in plan["sahnalar"] if bezeu().bar(sc)]
            marks += [("ding", sc["_s"] + 0.35) for sc in plan["sahnalar"] if sc.get("batyrma")]
        marks += effekt.belgiler(plan) + studio.belgiler(plan)
        c = plan.get("shaqyru") or {}
        if c.get("matin") or c.get("batyrma"):
            marks.append(("ding", max(0, dur - c.get("uzaqtygy", 3))))
        for n, (kind, t) in enumerate(marks):
            p = os.path.join(tmp, kind + ".wav")
            if not os.path.exists(p):
                tone(p, kind)
            inputs += ["-i", p]
            i, ms = inputs.count("-i") - 1, int(t * 1000)
            parts.append("[%d:a]aformat=channel_layouts=stereo,adelay=%d|%d[fx%d]" % (i, ms, ms, n))
            mix.append("[fx%d]" % n)
    parts.append("%samix=inputs=%d:duration=first:normalize=0,alimiter=limit=0.95,atrim=0:%.3f[aout]"
                 % ("".join(mix), len(mix), dur))
    return parts


# ------------------------------------------------------------ рендер

def hdr_fix(info):
    if not info["hdr"]:
        return ""
    filters = run(["ffmpeg", "-hide_banner", "-filters"]).stdout.decode()
    if " zscale " not in filters:
        print("ескерту: zscale жоқ, HDR видеоның түсі солғын шығуы мүмкін")
        return ""
    return ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def face_center(path, dur):
    """Беттің орташа орны (0..1). Табылмаса кадр ортасы."""
    try:
        import cv2
        xml = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        if not os.path.exists(xml):
            return 0.5, 0.42
        det = cv2.CascadeClassifier(xml)
        cap, pts = cv2.VideoCapture(path), []
        for k in range(8):
            cap.set(cv2.CAP_PROP_POS_MSEC, dur * (k + 0.5) / 8 * 1000)
            ok, fr = cap.read()
            if not ok:
                continue
            h, w = fr.shape[:2]
            k2 = 640.0 / max(h, w)
            g = cv2.cvtColor(cv2.resize(fr, None, fx=k2, fy=k2), cv2.COLOR_BGR2GRAY)
            f = det.detectMultiScale(g, 1.15, 6, minSize=(50, 50))
            if len(f):
                x, y, fw, fh = max(f, key=lambda r: r[2] * r[3])
                pts.append(((x + fw / 2) / g.shape[1], (y + fh / 2) / g.shape[0]))
        cap.release()
        if len(pts) >= 2:
            pts.sort()
            return pts[len(pts) // 2]
    except Exception:
        pass
    return 0.5, 0.42


def zoom_expr(zooms):
    z = "1"
    for q in zooms:
        s, e, k = float(q["s"]), float(q["e"]), min(0.4, float(q.get("k", 0.1)))
        r = min(0.35, max(0.05, (e - s) / 2))
        z += "+%.3f*clip((it-%.3f)/%.3f,0,1)*clip((%.3f-it)/%.3f,0,1)" % (k, s, r, e, r)
    return z


def theme_look(theme, st):
    """Стильдің негізгі фоны, жазу түсі, екпін түсі."""
    if theme not in THEMES:
        die("белгісіз стиль: %s. Бары: %s" % (theme, ", ".join(THEMES)))
    acc = st["ekpin"]
    dark_acc = "#%02X%02X%02X" % tuple(int(c * 0.6) for c in rgb(acc))
    fg = readable_on(acc)
    return {
        "qoyu": (st["qoyu"], "#FFFFFF", acc),
        "taza": ("#F4F6F5", "#101820", dark_acc),
        "ekpin": (acc, fg, "#FFFFFF" if fg != "#FFFFFF" else st["qoyu"]),
        "kollazh": ("#D9CDB8", "#1D1A16", "#C2371F"),
        "tech": ("#070B12", "#EAF2F5", acc),
        "altyn": ("#14100B", "#FBF3E0", GOLD),
        "mult": ("#FFE3B8", "#3A2418", "#D2501F"),
        "3d": (st["qoyu"], "#FFFFFF", acc),
        "studio": ("#B9AFA6", "#FFF8EF", acc),
    }[theme]


def background(theme, idx, st, path, orta=0.45):
    import random
    from PIL import Image, ImageDraw, ImageFilter
    base, fg, acc = theme_look(theme, st)
    rnd = random.Random(11 + idx)
    img = Image.new("RGB", (W, H), rgb(base))
    if theme in ("qoyu", "taza", "ekpin", "tech", "altyn"):
        glow = Image.new("RGB", (W, H), rgb(base))
        x, y = [(0.95, 0.12), (0.05, 0.88), (0.9, 0.8), (0.1, 0.15)][idx % 4]
        col = {"ekpin": "#FFFFFF", "altyn": "#9A6A1E"}.get(theme, st["ekpin"])
        ImageDraw.Draw(glow).ellipse([W * x - 420, H * y - 420, W * x + 420, H * y + 420], fill=rgb(col))
        img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(170)), 0.42)
    d = ImageDraw.Draw(img, "RGBA")
    if theme == "tech":
        for x in range(0, W + 1, 90):
            d.line([x, 0, x, H], fill=rgb(acc) + (26,), width=2)
        for y in range(0, H + 1, 90):
            d.line([0, y, W, y], fill=rgb(acc) + (26,), width=2)
        for _ in range(5):
            x, y = rnd.randrange(0, 12) * 90, rnd.choice([1, 2, 3, 16, 17, 18, 19]) * 90
            d.rectangle([x, y, x + 90, y + 90], fill=rgb(acc) + (46,))
        m = 64
        for cx, sx in ((m, 1), (W - m, -1)):
            for cy, sy in ((330, 1), (H - 420, -1)):
                d.line([cx, cy, cx + 90 * sx, cy], fill=rgb(acc), width=6)
                d.line([cx, cy, cx, cy + 90 * sy], fill=rgb(acc), width=6)
    elif theme == "altyn":
        for k, (w, al) in enumerate(((5, 255), (2, 150))):
            m = 56 + k * 22
            d.rounded_rectangle([m, 290 + k * 22, W - m, H - 380 - k * 22], 30, outline=rgb(GOLD) + (al,), width=w)
        for _ in range(60):
            x, y, q = rnd.randrange(W), rnd.randrange(H), rnd.choice([2, 3, 5])
            d.ellipse([x - q, y - q, x + q, y + q], fill=rgb(GOLD) + (rnd.randrange(40, 170),))
    elif theme == "kollazh":
        cols = ["#C2371F", "#27556B", "#E5B23C", "#F7F1E4"]
        for k in range(6):
            pw, ph = rnd.randrange(380, 680), rnd.randrange(260, 480)
            piece = Image.new("RGBA", (pw + 40, ph + 40), (0, 0, 0, 0))
            top = [(20 + pw * i / 14, 20 + rnd.randrange(0, 22)) for i in range(15)]
            bot = [(20 + pw * i / 14, ph + rnd.randrange(-22, 0)) for i in range(14, -1, -1)]
            ImageDraw.Draw(piece).polygon(top + bot, fill=rgb(cols[(k + idx) % 4]) + (255,))
            piece = piece.rotate(rnd.uniform(-16, 16), expand=True, resample=Image.BICUBIC)
            x = rnd.choice([-190, W - pw + 130]) + rnd.randrange(-50, 50)
            y = [20, 180, 330, H - 760, H - 580, H - 390][k]
            sh = Image.new("RGBA", piece.size, (0, 0, 0, 0))
            sh.putalpha(piece.getchannel("A").point(lambda v: v * 0.4).filter(ImageFilter.GaussianBlur(10)))
            img.paste(sh, (x + 8, y + 14), sh)
            img.paste(piece, (x, y), piece)
        # Жазу тұратын қағаз
        paper = Image.new("RGBA", (W - 60, 960 if orta == 0.45 else 700), (0, 0, 0, 0))
        pw, ph = paper.size
        edge = [(20 + (pw - 40) * i / 30, rnd.randrange(34, 56)) for i in range(31)]
        edge += [(20 + (pw - 40) * i / 30, ph - rnd.randrange(34, 56)) for i in range(30, -1, -1)]
        ImageDraw.Draw(paper).polygon(edge, fill=rgb("#FBF6EA") + (255,))
        paper = paper.rotate([-1.6, 1.4][idx % 2], resample=Image.BICUBIC)
        sh = Image.new("RGBA", paper.size, (0, 0, 0, 0))
        sh.putalpha(paper.getchannel("A").point(lambda v: v * 0.45).filter(ImageFilter.GaussianBlur(14)))
        y = int(H * orta - ph / 2)
        img.paste(sh, (38, y + 20), sh)
        img.paste(paper, (30, y), paper)
    elif theme == "mult":
        d.ellipse([W * 0.62, 250, W * 0.62 + 300, 550], fill=rgb("#FFC24B"))
        d.ellipse([-300, H - 640, W * 0.75, H + 500], fill=rgb("#9CCB86"))
        d.ellipse([W * 0.35, H - 560, W + 420, H + 500], fill=rgb("#7DB86C"))
        up = 370 if orta == 0.45 else 290
        low = up - 40
        d.rounded_rectangle([60, H * orta - up, W - 60, H * orta + low], 70, fill=rgb("#FFFFFF"))
        d.polygon([(W / 2 - 60, H * orta + low - 8), (W / 2 + 60, H * orta + low - 8), (W / 2, H * orta + low + 90)],
                  fill=rgb("#FFFFFF"))
    img.save(path)
    return fg


def outline_word(path, text, st):
    """Жазудың үстіне ірі контур сөз немесе қадам нөмірін қосады."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.open(path).convert("RGB")
    size, _ = fit(text.upper(), 420 if len(text) < 3 else 260, W - 100, 1)
    ImageDraw.Draw(img).text((W / 2, H * 0.21), text.upper(), font=ImageFont.truetype(FONT, size), anchor="mm",
                             fill=img.getpixel((W // 2, int(H * 0.21))), stroke_width=5, stroke_fill=rgb(st["ekpin"]))
    img.save(path)


def mascot(path, talking, blink=False):
    """Құндыз кейіпкері: осы жобаға арнап салынған, кодпен сызылады."""
    from PIL import Image, ImageDraw
    k = 2
    im = Image.new("RGBA", (560 * k, 640 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def el(x0, y0, x1, y1, c):
        d.ellipse([x0 * k, y0 * k, x1 * k, y1 * k], fill=rgb(c) + (255,))

    def rr(x0, y0, x1, y1, q, c):
        d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], q * k, fill=rgb(c) + (255,))

    rr(395, 380, 535, 610, 66, "#5B3A29")                       # құйрық
    for y in (430, 480, 530):
        d.line([410 * k, y * k, 520 * k, (y + 26) * k], fill=rgb("#7A5240") + (255,), width=5 * k)
    el(110, 290, 450, 640, "#9A6240")                           # дене
    el(180, 370, 380, 640, "#E3BC90")
    el(110, 50, 190, 130, "#7C4C31")                            # құлақ
    el(370, 50, 450, 130, "#7C4C31")
    el(85, 65, 475, 400, "#9A6240")                             # бас
    el(170, 225, 390, 385, "#E3BC90")
    for x in (205, 355):                                        # көз
        if blink:
            d.arc([(x - 24) * k, 175 * k, (x + 24) * k, 215 * k], 10, 170, fill=rgb("#2A1810") + (255,), width=7 * k)
        else:
            el(x - 24, 165, x + 24, 217, "#2A1810")
            el(x - 4, 172, x + 14, 190, "#FFFFFF")
    rr(240, 228, 320, 278, 24, "#2A1810")                       # мұрын
    if talking:
        rr(238, 296, 322, 362, 26, "#7A2A20")
        rr(258, 294, 302, 328, 5, "#FFFDF6")
    else:
        d.arc([225 * k, 262 * k, 335 * k, 318 * k], 25, 155, fill=rgb("#2A1810") + (255,), width=6 * k)
        rr(260, 312, 300, 338, 5, "#FFFDF6")
    el(80, 420, 180, 520, "#7C4C31")                            # қол
    el(365, 400, 460, 500, "#7C4C31")
    rr(150, 385, 410, 420, 16, "#19A890")                       # шарф
    rr(320, 400, 368, 490, 14, "#148C78")
    im.resize((560, 640), Image.LANCZOS).save(path)


def scene_events(sc, s, e, fg, st, theme, orta=0.45):
    box = {"kollazh": (104, 5), "mult": (92, 5), "altyn": (108, 6)}.get(theme, (118, 7))
    if orta != 0.45:
        box = (min(100, box[0]), 4)
    size, lines = fit(sc["matin"], box[0], W - (240 if theme in ("kollazh", "mult", "altyn") else 170), box[1])
    marks = {re.sub(r"\W", "", m).lower() for m in sc.get("ekpin_soz", [])}
    words = [w for ln in lines for w in ln.split()]
    step = min(0.32, (e - s) * 0.6 / max(1, len(words)))
    ev, k = [], 0
    accent = theme_look(theme, st)[2]
    for i, ln in enumerate(lines):
        y = H * orta + (i - (len(lines) - 1) / 2) * size * 1.24
        x = W / 2 - text_width(ln, size) / 2
        for w in ln.split():
            ww = text_width(w, size)
            on = re.sub(r"\W", "", w).lower() in marks
            t0 = s + 0.08 + k * step
            ev.append((3, t0, e, "{\\an5\\fs%d\\1c%s\\move(%d,%d,%d,%d,0,200)\\fad(160,0)}%s" % (
                ass_size(size), ass_color(accent if on else fg), x + ww / 2, y + 36, x + ww / 2, y, esc(w))))
            x += ww + text_width(" ", size)
            k += 1
    return ev


def oqu_events(sc, st):
    """Дауыс оқитын мәтінді сахна бойына бөліп, төменге субтитр етіп қояды."""
    words = (sc.get("oqu") or "").split()
    k = max(1, math.ceil(len(words) / 4))
    groups = [words[len(words) * i // k:len(words) * (i + 1) // k] for i in range(k)] if words else []
    total = sum(len(w) + 1 for w in words) or 1
    ev, t, span = [], sc["_s"], max(0.5, sc["_e"] - sc["_s"] - 0.3)
    for i, g in enumerate(groups):
        text = " ".join(g)
        e = sc["_e"] if i == len(groups) - 1 else t + span * (len(text) + 1) / total
        ev += plaque(text, t, e, H * 0.81, st, 46)
        t = e
    return ev


# ------------------------------------------------------------ 3D сахналар

def sahna_html():
    """3D бетінің коды. ush_d/qosymsha.js болса, ерекше сахналар соның ішінен қосылады."""
    with open(os.path.join(D3, "sahna.html"), encoding="utf-8") as f:
        html = f.read()
    extra = os.path.join(D3, "qosymsha.js")
    if os.path.exists(extra):
        with open(extra, encoding="utf-8") as f:
            html = html.replace("window.zattar=", f.read() + "\nwindow.zattar=")
        for a, b in (("ZAT[c.zat](", "CFG=c;ZAT[c.zat]("), ("S.add(HD)};", "S.add(HD);KOP(S)};"),
                     ("preserveDrawingBuffer:true}", "preserveDrawingBuffer:true,alpha:true}"),
                     ("window.setup=(c,w,h)=>{", "window.setup=(c,w,h)=>{if(c.stiker)return STIKER(c,w);"),
                     ("toDataURL('image/jpeg',.95)", "toDataURL(CFG.stiker?'image/png':'image/jpeg',.95)"),
                     ("R.render(S,cam);return", "KAM(t);KOZ(t);R.render(S,cam);return")):
            html = html.replace(a, b)
    return html


class Browser3D:
    """ush_d/sahna.html бетін жасырын браузерде ашып, кадрларды бір-бірлеп салады."""

    def __enter__(self):
        import http.server
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            die("3D құралы жоқ: bash setup.sh")

        class Files(http.server.SimpleHTTPRequestHandler):
            def translate_path(self, path):
                path = path.split("?")[0]
                return FONT if path == "/m.ttf" else super().translate_path(path)

            def log_message(self, *a):
                pass

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a: Files(*a, directory=D3))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        flags, err, self.br = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"], None, None
        for opt in ({}, {"channel": "chrome"}, {"channel": "chromium"}):
            try:
                self.br = self.pw.chromium.launch(args=flags, **opt)
                break
            except Exception as e:
                err = e
        if not self.br:
            die("3D браузері ашылмады, bash setup.sh іске қосыңыз: %s" % str(err)[:300])
        self.page = self.br.new_page()
        self.page.route("**/sahna.html", lambda q: q.fulfill(body=sahna_html(), content_type="text/html; charset=utf-8"))
        self.page.goto("http://127.0.0.1:%d/sahna.html" % self.srv.server_address[1])
        self.page.wait_for_function("window.ok", timeout=90000)
        return self

    def __exit__(self, *a):
        self.br.close()
        self.pw.stop()
        self.srv.shutdown()

    def setup(self, cfg, w, h):
        self.page.evaluate("a => setup(...a)", [cfg, w, h])

    def frame(self, t):
        return base64.b64decode(self.page.evaluate("t => frame(t)", t).split(",", 1)[1])


def config_3d(sc, idx, st):
    zat = sc.get("zat", "telefon")
    fon = sc.get("fon") or D3_FON[idx % len(D3_FON)]
    if zat not in D3_ZAT:
        die("белгісіз 3D зат: %s. Бары: %s" % (zat, ", ".join(D3_ZAT)))
    if fon not in D3_FON:
        die("белгісіз 3D фон: %s. Бары: %s" % (fon, ", ".join(D3_FON)))
    return {"matin": sc["matin"], "zat": zat, "fon": fon, "zat_matin": sc.get("zat_matin", []),
            "ekran": sc.get("ekran", {}), "ekpin_soz": sc.get("ekpin_soz", []),
            "ekpin": st["ekpin"], "qoyu": st["qoyu"], "kamera": sc.get("kamera", ""), "bolshek": sc.get("bolshek", "")}


def render_3d(jobs, preview):
    """jobs: [(cfg, кадр саны)]. Сахна файлдарын қайтарады. Біткен сахна кэште қалады, қайта салынбайды."""
    code = sahna_html().encode("utf-8")
    cache = os.path.join(VOICE_DIR, "3d")
    os.makedirs(cache, exist_ok=True)
    paths = []
    for cfg, n in jobs:
        key = json.dumps([cfg, n], ensure_ascii=False, sort_keys=True).encode("utf-8") + code
        paths.append(os.path.join(cache, hashlib.sha1(key).hexdigest()[:16] + ((".png" if cfg.get("stiker") else ".jpg") if preview else ".mov" if cfg.get("stiker") else ".mp4")))
    todo = [(p, j) for p, j in zip(paths, jobs) if not os.path.exists(p)]
    if not todo:
        return paths
    total, done, t0 = sum(j[1] for _, j in todo), 0, time.time()
    with Browser3D() as b:
        for path, (cfg, n) in todo:
            part = path + ".part"
            if preview:
                b.setup(cfg, cfg.get("stiker", 540), 960)
                with open(part, "wb") as f:
                    f.write(b.frame(max(0, n / FPS - 0.15)))
            else:
                b.setup(cfg, cfg.get("stiker", W), H)
                enc = subprocess.Popen(
                    ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS),
                     "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                     "-preset", "veryfast", "-crf", "12", "-f", "mp4", part] if not cfg.get("stiker") else
                    ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "png", "-framerate", str(FPS),
                     "-i", "-", "-c", "copy", "-f", "mov", part], stdin=subprocess.PIPE)
                for k in range(n):
                    enc.stdin.write(b.frame(k / FPS))
                    done += 1
                    if done % 60 == 0:
                        left = (time.time() - t0) / done * (total - done)
                        print("3D: %d/%d кадр, шамамен %.0f мин қалды" % (done, total, math.ceil(left / 60)), flush=True)
                enc.stdin.close()
                if enc.wait():
                    die("3D сахнаны жазу сәтсіз аяқталды")
            os.replace(part, path)
    return paths


def build(plan, out, preview=False, max_mb=None):
    st = studio.stil(plan, load_style(plan))
    tmp = tempfile.mkdtemp(prefix="reels_")
    try:
        inputs, vparts = [], []
        if plan.get("turi") == "matin":
            scenes = plan.get("sahnalar") or die("sahnalar бос")
            events, t = [], 0.0
            theme = plan.get("tema", "qoyu")
            studio.uaqyt(plan)
            for sc in scenes:
                sc["_s"], sc["_e"] = t, t + float(sc.get("uzaqtygy", 3))
                t = sc["_e"]
            ids = [i for i, sc in enumerate(scenes) if sc.get("tema", theme) == "3d"]
            clips = dict(zip(ids, render_3d([(config_3d(scenes[i], i, st), max(1, int(round(
                scenes[i]["_e"] * FPS)) - int(round(scenes[i]["_s"] * FPS)))) for i in ids], preview))) if ids else {}
            for i, sc in enumerate(scenes):
                th = sc.get("tema", theme)
                n = max(1, int(round(sc["_e"] * FPS)) - int(round(sc["_s"] * FPS)))
                if sc.get("batyrma"):
                    events += bezeu().batyrma(sys.modules[__name__], sc["batyrma"], sc["_s"], sc["_e"], st, th,
                                              **({"y": 0.635} if th == "studio" else {}))
                if th == "studio":
                    clips[i] = studio.clip(plan, sc, i, n, preview)
                    events += studio.taqyryp(sc, st)
                if plan.get("subtitr", th in ("3d", "studio") or theme == "studio"):
                    events += studio.sozder(plan, sc, st) if theme == "studio" else oqu_events(sc, st)
                if i in clips and not preview:
                    inputs += ["-i", clips[i]]
                    vparts.append("[%d:v]fps=%d,setsar=1,format=yuv420p,setpts=PTS-STARTPTS[s%d]" % (i, FPS, i))
                    continue
                bg = os.path.join(tmp, "bg%d.png" % i)
                if i in clips:
                    from PIL import Image
                    Image.open(clips[i]).resize((W, H)).save(bg)
                else:
                    orta = bezeu().MATIN if bezeu().bar(sc) else 0.45
                    fg = background(th, i, st, bg, orta)
                    if sc.get("ulken") and orta == 0.45:
                        outline_word(bg, str(sc["ulken"]), st)
                    events += scene_events(sc, sc["_s"], sc["_e"], fg, st, th, orta)
                    events += bezeu().sahna(sys.modules[__name__], sc, sc["_s"], sc["_e"], st, th)
                inputs += ["-loop", "1", "-framerate", str(FPS), "-t", "%.4f" % (n / FPS), "-i", bg]
                vparts.append("[%d:v]fps=%d,setsar=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setpts=PTS-STARTPTS[s%d]" % (i, FPS, i))
            dur = t
            vparts.append("%sconcat=n=%d:v=1:a=0[bg]" % (
                "".join("[s%d]" % i for i in range(len(scenes))), len(scenes)))
            vparts += mascot_graph(scenes, theme, inputs, tmp)
            if effekt.kerek(plan):
                raw, mid = os.path.join(tmp, "raw.mp4"), os.path.join(tmp, "eff.mp4")
                run(["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", ";".join(vparts), "-map", "[base]",
                    "-t", "%.3f" % dur, "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", raw])
                effekt.sal(raw, "scale=in_color_matrix=bt709:in_range=tv", plan, st, mid, dur, preview)
                inputs, vparts = ["-i", mid], ["[0:v]setpts=PTS-STARTPTS[base]"]
            alabel = None
            voices = [(sc["_s"], sc["dauys"]) for sc in scenes if sc.get("dauys")]
            if plan.get("dauys_fail"):
                voices = [(0.0, plan["dauys_fail"])]
            labs = []
            for n, (s, f) in enumerate(voices):
                inputs += ["-i", find(plan, f)]
                i, ms = inputs.count("-i") - 1, int(s * 1000)
                vparts.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,adelay=%d|%d[v%d]" % (i, ms, ms, n))
                labs.append("[v%d]" % n)
            if labs:
                vparts.append("%samix=inputs=%d:duration=longest:normalize=0[vall]" % ("".join(labs), len(labs)))
                alabel = "vall"
        else:
            src = find(plan, plan["video"])
            info = probe(src)
            dur = info["dur"]
            fx, fy = plan["fokus"] if plan.get("fokus") else face_center(src, dur)
            inputs += ["-i", src]
            k = 1 if preview else 1.5
            w2, h2 = int(W * k), int(H * k)
            chain = "[0:v]fps=%d,%sscale=%d:%d:force_original_aspect_ratio=increase:flags=bicubic:out_color_matrix=bt709:out_range=tv," % (
                FPS, hdr_fix(info), w2, h2)
            chain += "crop=%d:%d:'clip(iw*%.3f-ow/2,0,iw-ow)':'(ih-oh)/2',setsar=1" % (w2, h2, fx)
            zooms = plan.get("zum", [])
            if zooms:
                chain += (",zoompan=z='%s':x='clip(iw*0.5-iw/zoom/2,0,iw-iw/zoom)':"
                          "y='clip(ih*%.3f-ih/zoom*%.3f,0,ih-ih/zoom)':d=1:s=%dx%d:fps=%d"
                          % (zoom_expr(zooms), fy, fy, W, H, FPS))
            else:
                chain += ",scale=%d:%d" % (W, H)
            if effekt.kerek(plan):
                mid = os.path.join(tmp, "art.mp4")
                effekt.sal(src, chain[len("[0:v]"):], plan, st, mid, dur, preview)
                inputs += ["-i", mid]
                vparts.append("[1:v]setpts=PTS-STARTPTS[base]")
            else:
                vparts.append(chain + ",format=yuv420p[base]")
            for x in plan.get("studio", []):
                s, e = float(x["s"]), min(float(x["e"]), dur)
                c = studio.clip(plan, x, 0, max(2, int(round((e - s) * FPS))), preview, True)
                inputs += (["-loop", "1", "-framerate", str(FPS), "-t", "%.3f" % (e - s)] if preview else []) + ["-i", c]
                j, last = inputs.count("-i") - 1, vparts.pop()
                vparts += [last[:-len("[base]")] + "[ast%d]" % j,
                           "[%d:v]fps=%d,setsar=1,scale=%d:%d:out_color_matrix=bt709:out_range=tv,format=yuva420p,fade=t=in:st=0:d=0.15:alpha=1,"
                           "fade=t=out:st=%.3f:d=0.15:alpha=1,setpts=PTS-STARTPTS+%.3f/TB[ust%d]" % (j, FPS, W, H, max(0, e - s - 0.15), s, j),
                           "[ast%d][ust%d]overlay=eof_action=pass:format=yuv420,format=yuv420p[base]" % (j, j)]
            alabel = "0:a" if info["audio"] else None
            events = subtitle_events({**plan, "sozder": effekt.klod().jasyr(plan, plan.get("sozder", []))}, st)
            for x in plan.get("studio", []):
                events += studio.taqyryp({**x, "_s": float(x["s"]), "_e": min(float(x["e"]), dur)}, st)
        events += overlay_events(plan, st, dur)
        ass = os.path.join(tmp, "t.ass")
        with open(ass, "w", encoding="utf-8") as f:
            f.write(ass_doc(events))
        shutil.copy(FONT, tmp)
        tail = ",scale=360:640" if preview else ""
        vparts.append("[base]scale=in_color_matrix=bt709:in_range=tv,format=gbrp,ass=%s:fontsdir=%s%s,"
                      "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[vout]" % (ass, tmp, tail))
        vparts += audio_graph(plan, st, dur, alabel, inputs, tmp)
        rate = min(9000, int(max_mb * 8000 / dur * 0.88) - 192) if max_mb else 9000
        if rate < 300:
            die("бұл ұзақтыққа %g МБ тым аз" % max_mb)
        enc = ["-preset", "ultrafast", "-crf", "24"] if preview else \
              ["-preset", "medium", "-crf", "19", "-maxrate", "%dk" % rate, "-bufsize", "%dk" % (rate if max_mb else rate * 2)]
        run(["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", ";".join(vparts),
            "-map", "[vout]", "-map", "[aout]", "-t", "%.3f" % dur, "-r", str(FPS), "-c:v", "libx264"] + enc +
            ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out])
        return dur
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mascot_graph(scenes, theme, inputs, tmp):
    spans = [(sc["_s"], sc["_e"]) for sc in scenes if sc.get("tema", theme) == "mult"]
    if not spans:
        return ["[bg]null[base]"]
    on = "(" + "+".join("between(t,%.3f,%.3f)" % (a, b - 0.02) for a, b in spans) + ")"
    # Сахнаның соңғы 0.5 секундында кейіпкер үндемейді.
    talk = "(" + "+".join("between(t,%.3f,%.3f)" % (a, max(a, b - 0.5)) for a, b in spans) + ")"
    opened = "lt(mod(t,0.26),0.13)*" + talk
    blink = "lt(mod(t,2.7),0.12)"
    out, last = [], "bg"
    for n, (tk, bl, cond) in enumerate(((False, False, "1-min(1,%s)" % opened), (True, False, opened),
                                        (False, True, "%s*(1-min(1,%s))" % (blink, opened)))):
        p = os.path.join(tmp, "m%d.png" % n)
        mascot(p, tk, bl)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", p]
        i = inputs.count("-i") - 1
        nxt = "base" if n == 2 else "m%dv" % n
        out.append("[%s][%d:v]overlay=x=260:y='1190+10*sin(2*PI*t*1.6)':shortest=0:eof_action=repeat:"
                   "enable='gt(%s*(%s),0)'[%s]" % (last, i, on, cond, nxt))
        last = nxt
    return out


def segmenter():
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
    except ImportError:
        die("mediapipe жоқ: bash setup.sh")
    fetch(SEG_URL, SEG_MODEL, "адамды бөлетін модель")
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=SEG_MODEL), running_mode=vision.RunningMode.IMAGE,
        output_confidence_masks=True, output_category_mask=False))

    def mask(rgb_frame):
        import cv2
        small = cv2.resize(rgb_frame, (288, 512), interpolation=cv2.INTER_AREA)
        res = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=small))
        return 1.0 - res.confidence_masks[0].numpy_view().reshape(512, 288)
    mask.close = seg.close
    return mask


def next_version(name):
    os.makedirs(OUT, exist_ok=True)
    n = 1
    while os.path.exists(os.path.join(OUT, "%s_%d.mp4" % (name, n))):
        n += 1
    return os.path.join(OUT, "%s_%d.mp4" % (name, n))


def cmd_render(a):
    plan = load_plan(a.jospar)
    out = a.out or next_version(plan["_name"])
    dur = build(plan, out, max_mb=a.max_mb)
    print("дайын: %s (%.1f с, %.1f МБ)" % (out, dur, os.path.getsize(out) / 1e6))


# Бетті іздегенде бұл қабаттар салынбайды
KADR_JOQ = ("sozder", "jazu", "art", "zat3d", "shaqyru", "effekt", "muzyka",
            "fon", "dogha", "karusel", "tereze", "iri", "studio")


def cmd_kadr(a):
    from PIL import Image, ImageDraw, ImageFont
    plan = load_plan(a.jospar)
    os.makedirs(ESKIZ, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="kadr_")
    try:
        draft = os.path.join(tmp, "d.mp4")
        dur = build(plan, draft, preview=True)
        if plan.get("turi") == "matin":
            # келесі сахна эффектпен ауысса, кадр ауысу басталғанға дейін алынады, әйтпесе жазу оқылмайды
            sc = plan["sahnalar"]
            times = [max((x["_s"] + x["_e"]) / 2, x["_e"] - (0.6 if y.get("otu") else 0.45 if x.get("tema", plan.get("tema")) == "studio" else 0.15))
                     for x, y in zip(sc, sc[1:] + [{}])]
        else:
            times = [(i + 0.5) * dur / 8 for i in range(6)]
            times += [min(dur - 0.1, (j["s"] + j["e"]) / 2) for j in plan.get("jazu", []) + plan.get("art", [])]
            times.append(dur - 0.5)
        warn = []
        if plan.get("turi") != "matin":
            clean, st = os.path.join(tmp, "c.mp4"), load_style(plan)
            build({**{k: v for k, v in plan.items() if k not in KADR_JOQ}, "stil": {
                **plan.get("stil", {}), "progress": False, "instagram": "", "dybys_effekt": False}}, clean, preview=True)
            warn = bezeu().tekser(sys.modules[__name__], clean, plan, st, dur)
            if warn:  # монтаж терезесі тұрғанда кадрда бет жоқ
                warn = [w for w in warn if not any(x["s"] <= w[0] < x["e"] for x in plan.get("tereze", []) + plan.get("studio", []))]
            times += [t for t, _ in warn or []] + effekt.klod().orta(plan)
        times += [(x["s"] + x["e"]) / 2 for x in effekt.tizim(plan) + plan.get("studio", [])]
        times += [min(float(z.get("e", z["s"] + 2.5)), dur) - 0.4 for z in plan.get("zat3d", [])]
        times = sorted({round(min(max(0, t), dur - 0.1), 2) for t in times})[:24]
        times = [t for i, t in enumerate(times) if i == 0 or t - times[i - 1] > 0.25]
        cols = 4
        rows = math.ceil(len(times) / cols)
        cw, ch, pad = 270, 480, 16
        sheet = Image.new("RGB", (cols * (cw + pad) + pad, rows * (ch + 44 + pad) + pad), "#FFFFFF")
        d, f = ImageDraw.Draw(sheet), ImageFont.truetype(FONT, 22)
        for i, t in enumerate(times):
            p = os.path.join(tmp, "k%d.png" % i)
            run(["ffmpeg", "-y", "-v", "error", "-ss", "%.2f" % t, "-i", draft, "-frames:v", "1", p])
            x, y = pad + i % cols * (cw + pad), pad + i // cols * (ch + 44 + pad)
            sheet.paste(Image.open(p).resize((cw, ch)), (x, y))
            bad = any(abs(t - q) < 0.26 for q, _ in warn or [])
            if bad:
                d.rectangle([x - 6, y - 6, x + cw + 5, y + ch + 5], outline="#E5252A", width=6)
            d.text((x, y + ch + 8), "%.1f с%s" % (t, "  БЕТТЕ ЖАЗУ" if bad else ""), font=f,
                   fill="#E5252A" if bad else "#101820")
        out = os.path.join(ESKIZ, plan["_name"] + "_kadr.jpg")
        sheet.save(out, quality=90)
        print("раскадровка: " + out)
        if warn is None:
            print("ескерту: бет табылмады, жазудың бетке тимейтінін көзбен тексеріңіз")
        for t, m in warn or []:
            print("ТҮЗЕТУ КЕРЕК, %.1f с: %s" % (t, m))
        if warn == [] and plan.get("turi") != "matin":
            print("✓ жазу бетті жаппайды")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def word_behind(img, text, top, st):
    """Обложкада ірі сөзді адамның артына қояды."""
    import numpy as np
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    seg = segmenter()
    m = seg(np.asarray(img))
    seg.close()
    m = cv2.GaussianBlur(cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 2)
    person = Image.fromarray((np.clip((m - 0.35) / 0.4, 0, 1) * 255).astype("uint8"))
    back = Image.blend(img, Image.new("RGB", (W, H), rgb(st["qoyu"])), 0.35)
    size, _ = fit(text, 460, W - 40, 1)
    ImageDraw.Draw(back).text((W / 2, H * top), text, font=ImageFont.truetype(FONT, size), fill=rgb(st["ekpin"]),
                              anchor="mm")
    back.paste(img, (0, 0), person)
    return back


def cmd_bet(a):
    """Анық кадрларды тауып, уақытымен бір суретке жинайды."""
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    if not os.path.exists(a.video):
        die("файл табылмады: " + a.video)
    dur, cap, got = probe(a.video)["dur"], cv2.VideoCapture(a.video), []
    for k in range(40):
        t = dur * (k + 0.5) / 40
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if ok:
            k2 = 480.0 / fr.shape[1]
            fr = cv2.resize(fr, None, fx=k2, fy=k2, interpolation=cv2.INTER_AREA)
            got.append((cv2.Laplacian(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var(), t, fr))
    cap.release()
    best = []
    for q in sorted(got, key=lambda x: -x[0]):
        if all(abs(q[1] - b[1]) > dur / 16 for b in best):
            best.append(q)
        if len(best) == 8:
            break
    if not best:
        die("видеодан кадр алынбады")
    best.sort(key=lambda x: x[1])
    cw, ch = 270, int(270 * best[0][2].shape[0] / best[0][2].shape[1])
    sheet = Image.new("RGB", (4 * (cw + 16) + 16, math.ceil(len(best) / 4) * (ch + 60) + 16), "#FFFFFF")
    d, f = ImageDraw.Draw(sheet), ImageFont.truetype(FONT, 24)
    for i, (_, t, fr) in enumerate(best):
        x, y = 16 + i % 4 * (cw + 16), 16 + i // 4 * (ch + 60)
        sheet.paste(Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).resize((cw, ch)), (x, y))
        d.text((x, y + ch + 8), "%.1f с" % t, font=f, fill="#101820")
    os.makedirs(ESKIZ, exist_ok=True)
    out = os.path.join(ESKIZ, os.path.splitext(os.path.basename(a.video))[0] + "_bet.jpg")
    sheet.save(out, quality=90)
    print("кадрлар: " + out)


def cmd_ulgi(a):
    """Үлгі рилстің стилін талдайды: кадрлары уақытымен, кесілген жерлері, негізгі түстері, екпіні."""
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    if not os.path.exists(a.video):
        die("файл табылмады: " + a.video)
    info, cap = probe(a.video), cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step, prev, cuts, pal, n = max(1, int(round(fps / 12))), None, [], [], 0
    while True:
        if not cap.grab():
            break
        if n % step == 0:
            ok, fr = cap.retrieve()
            if not ok:
                break
            sm = cv2.resize(fr, (48, 84), interpolation=cv2.INTER_AREA)
            hs = cv2.calcHist([cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [8, 4, 6], [0, 180, 0, 256, 0, 256])
            hs = cv2.normalize(hs, None, norm_type=cv2.NORM_L1)
            if prev is not None and cv2.compareHist(prev, hs, cv2.HISTCMP_BHATTACHARYYA) > 0.42:
                t = n / fps
                if not cuts or t - cuts[-1] > 0.3:
                    cuts.append(round(t, 2))
            prev = hs
            pal.append(sm.reshape(-1, 3)[::7])
        n += 1
    dur = n / fps
    if not pal:
        die("видеодан кадр алынбады")
    px = np.concatenate(pal).astype(np.float32)[:, ::-1]
    _, lab, cen = cv2.kmeans(px.copy(), 6, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lab.ravel(), minlength=6)
    cols = ["#%02X%02X%02X %d%%" % (*[int(v) for v in cen[i]], round(100 * cnt[i] / cnt.sum())) for i in np.argsort(-cnt)]
    edge = [0.0] + cuts + [dur]
    times = [(x + y) / 2 for x, y in zip(edge, edge[1:])]
    if len(times) < 20:
        times += [dur * (k + 0.5) / 24 for k in range(24)]
    times = sorted(times)
    times = [t for i, t in enumerate(times) if i == 0 or t - times[i - 1] > 0.2]
    if len(times) > 40:
        times = [times[int(i * len(times) / 40)] for i in range(40)]
    os.makedirs(ESKIZ, exist_ok=True)
    base = os.path.join(ESKIZ, os.path.splitext(os.path.basename(a.video))[0])
    f = ImageFont.truetype(FONT, 24)
    for part in range(0, len(times), 10):
        got = []
        for t in times[part:part + 10]:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, fr = cap.read()
            if ok:
                got.append((t, Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))))
        if not got:
            continue
        cw = 360
        ch = int(cw * got[0][1].height / got[0][1].width)
        sheet = Image.new("RGB", (5 * (cw + 12) + 12, math.ceil(len(got) / 5) * (ch + 48) + 12), "#FFFFFF")
        d = ImageDraw.Draw(sheet)
        for i, (t, im) in enumerate(got):
            x, y = 12 + i % 5 * (cw + 12), 12 + i // 5 * (ch + 48)
            sheet.paste(im.resize((cw, ch)), (x, y))
            d.text((x, y + ch + 8), "%.1f с" % t, font=f, fill="#101820")
        out = "%s_ulgi%d.jpg" % (base, part // 10 + 1)
        sheet.save(out, quality=90)
        print("кадрлар: " + out)
    cap.release()
    print("ұзақтығы: %.1f с, дыбысы: %s" % (dur, "бар" if info["audio"] else "жоқ"))
    print("кесілген жерлері (%d, орташа %.1f с сайын): %s" % (len(cuts), dur / (len(cuts) + 1), ", ".join("%.1f" % c for c in cuts) or "жоқ"))
    print("негізгі түстері: " + ", ".join(cols))


def cmd_oblozhka(a):
    from PIL import Image, ImageDraw, ImageFont
    plan = load_plan(a.jospar)
    st = studio.stil(plan, load_style(plan))
    ob = plan.get("oblozhka") or {}
    text = ob.get("matin") or die("жоспарда oblozhka.matin бос")
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, plan["_name"] + "_oblozhka.jpg")
    if plan.get("turi") == "matin" and plan.get("tema") == "3d":
        first = plan["sahnalar"][0]
        cfg = config_3d({**first, "ekpin_soz": [], **ob}, 0, st)
        with Browser3D() as b:
            b.setup(cfg, cfg.get("stiker", W), H)
            with open(out, "wb") as f:
                f.write(b.frame(2.6))
        if ob.get("teg"):
            img = Image.open(out).convert("RGB")
            bezeu().teg(sys.modules[__name__], img, ob["teg"], st)
            img.save(out, quality=93)
        print("обложка: " + out)
        return
    top = plan.get("turi") == "matin" and plan.get("tema") == "studio"
    if top:
        img = Image.open(studio.clip(plan, {**plan["sahnalar"][0], **ob}, 0, 120, True)).convert("RGB")
        shade = Image.new("L", (1, H))
        for y in range(H):
            shade.putpixel((0, y), int(215 * min(1, max(0, (y / H - 0.42) / 0.3))))
        img.paste(Image.new("RGB", (W, H), rgb(st["qoyu"])), (0, 0), shade.resize((W, H)))
    elif plan.get("turi") == "matin":
        background(plan.get("tema", "qoyu"), 0, st, out)
        img = Image.open(out).convert("RGB")
    else:
        src = find(plan, plan["video"])
        info = probe(src)
        fx = plan["fokus"][0] if plan.get("fokus") else face_center(src, info["dur"])[0]
        tmp = out + ".png"
        run(["ffmpeg", "-y", "-v", "error", "-ss", "%.2f" % ob.get("uaqyt", 1), "-i", src, "-frames:v", "1",
             "-vf", "%sscale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d:'clip(iw*%.3f-ow/2,0,iw-ow)'"
             % (hdr_fix(info), W, H, W, H, fx), tmp])
        img = Image.open(tmp).convert("RGB")
        os.remove(tmp)
        if ob.get("artqy"):
            img = word_behind(img, ob["artqy"].upper(), float(ob.get("artqy_biiktik", 0.24)), st)
        shade = Image.new("L", (1, H))
        for y in range(H):
            shade.putpixel((0, y), int(225 * min(1, max(0, (y / H - 0.40) / 0.35))))
        img.paste(Image.new("RGB", (W, H), rgb(st["qoyu"])), (0, 0), shade.resize((W, H)))
    d = ImageDraw.Draw(img)
    # Instagram торында обложка 3:4 болып қиылады, сондықтан жазу ортаға жақын тұрады.
    framed = plan.get("turi") == "matin" and plan.get("tema") in ("kollazh", "mult", "altyn")
    size, lines = fit(text, 100 if framed else 120, W - (270 if framed else 150), 4)
    f = ImageFont.truetype(FONT, size)
    y = int(H * 0.80 - len(lines) * size * 1.18) if plan.get("turi") != "matin" or top else \
        int(H * 0.45 - len(lines) * size * 0.59)
    fg, acc = "#FFFFFF", st["ekpin"]
    if plan.get("turi") == "matin":
        _, fg, acc = theme_look(plan.get("tema", "qoyu"), st)
        if plan.get("tema") == "mult":
            m = out + ".png"
            mascot(m, True)
            pic = Image.open(m)
            img.paste(pic, (260, 1190), pic)
            os.remove(m)
    x0 = 130 if framed else 75
    d.rounded_rectangle([x0, y - 46, x0 + 160, y - 30], 8, fill=acc)
    if ob.get("teg"):
        bezeu().teg(sys.modules[__name__], img, ob["teg"], st, x0, y - 160)
    for ln in lines:
        d.text((x0, y), ln, font=f, fill=fg)
        y += int(size * 1.18)
    img.save(out, quality=93)
    print("обложка: " + out)


# ------------------------------------------------------------ дауыс және тексеру

def voice_model():
    model = os.path.join(VOICE_DIR, VOICE + ".onnx")
    os.makedirs(VOICE_DIR, exist_ok=True)
    if not os.path.exists(model):
        run([sys.executable, "-m", "piper.download_voices", VOICE], cwd=VOICE_DIR)
    return model


def eleven(path, body=None):
    """ElevenLabs сұранысы. Кілт тек ELEVENLABS_API_KEY айнымалысынан алынады, файлға жазылмайды."""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip() or die(
        "ElevenLabs кілті жоқ. Оны сессия ортасының баптауына ELEVENLABS_API_KEY деген атпен қосыңыз")
    rq = urllib.request.Request("https://api.elevenlabs.io/v1/" + path, headers={
        "xi-api-key": key, "Content-Type": "application/json"},
        data=json.dumps(body).encode("utf-8") if body is not None else None)
    try:
        with urllib.request.urlopen(rq, timeout=180) as f:
            return f.read()
    except urllib.error.HTTPError as e:
        why = {401: "кілт қате не рұқсаты жетпейді", 402: "жазылым не қаражат жетпейді", 404: "мұндай дауыс жоқ",
               429: "лимит таусылды не сұраныс тым көп"}.get(e.code, "")
        die("ElevenLabs %d: %s %s" % (e.code, why, e.read().decode("utf-8", "replace")[:300]))
    except OSError as e:
        die("ElevenLabs-қа қосыла алмады, желіге рұқсатты (толық) тексеріңіз: %s" % e)


def cmd_dauystar(a):
    """Әр дауыспен қысқа үлгі жазады."""
    if a.elevenlabs:
        for v in json.loads(eleven("voices"))["voices"]:
            print("%s: %s (%s) %s" % (v["voice_id"], v["name"], v.get("category", ""), v.get("preview_url") or ""))
        return
    model = voice_model()
    with open(model + ".json", encoding="utf-8") as f:
        names = json.load(f).get("speaker_id_map") or {"0": 0}
    os.makedirs(ESKIZ, exist_ok=True)
    for name, sid in sorted(names.items(), key=lambda x: x[1]):
        path = os.path.join(ESKIZ, "dauys_%d.wav" % sid)
        run([sys.executable, "-m", "piper", "-m", model, "-s", str(sid), "-f", path],
            input=a.matin.encode("utf-8"))
        print("%d: %s → %s" % (sid, name, path))


def cmd_dauys(a):
    plan = load_plan(a.jospar)
    if plan.get("turi") != "matin":
        die("dauys командасы тек «matin» түріне арналған")
    el = plan.get("elevenlabs")
    model = None if el else voice_model()
    for i, sc in enumerate(plan["sahnalar"]):
        name = "%s_dauys%d.%s" % (plan["_name"], i + 1, "mp3" if el else "wav")
        path = os.path.join(plan["_dir"], name)
        text = sc.get("oqu") or sc.get("matin", "").replace("\n", " ")
        cmd = [sys.executable, "-m", "piper", "-m", model, "-f", path]
        if plan.get("dauys_nomiri") is not None:
            cmd += ["-s", str(plan["dauys_nomiri"])]
        if plan.get("dauys_jyldam"):
            cmd += ["--length-scale", "%.3f" % (1 / float(plan["dauys_jyldam"]))]
        if el:
            data = eleven("text-to-speech/%s?output_format=mp3_44100_128" % el, {
                "text": text, "model_id": plan.get("elevenlabs_model", "eleven_v3")})
            with open(path, "wb") as f:
                f.write(data)
            if plan.get("dauys_jyldam"):
                run(["ffmpeg", "-y", "-v", "error", "-i", path, "-af", "atempo=%.3f" % float(plan["dauys_jyldam"]),
                     path + ".tmp.mp3"])
                os.replace(path + ".tmp.mp3", path)
        else:
            run(cmd, input=text.encode("utf-8"))
        sc["dauys"] = name
        sc["uzaqtygy"] = round(probe(path)["dur"] + 0.45, 2)
        print("%d: %.1f с, %s" % (i + 1, sc["uzaqtygy"], text))
    clean = {k: v for k, v in plan.items() if not k.startswith("_")}
    with open(a.jospar, "w", encoding="utf-8") as f:
        json.dump(clean, f, ensure_ascii=False, indent=1)


def cmd_tekseru(a):
    bad = 0

    def show(ok, name, hint, must=True):
        nonlocal bad
        bad += (not ok) and must
        print("%s %s%s" % ("✓" if ok else ("✗" if must else "–"), name, "" if ok else ": " + hint))

    show(bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "ffmpeg", "bash setup.sh")
    show(os.path.exists(FONT), "шрифт", "желіге рұқсатты тексеріңіз")
    for mod, name, must in (("PIL", "Pillow", True), ("numpy", "numpy", True), ("cv2", "OpenCV (бетті табу)", False),
                            ("mediapipe", "mediapipe (бастың артындағы жазу)", False),
                            ("faster_whisper", "faster-whisper (сөзді тану)", False),
                            ("piper", "piper (ИИ дауыс)", False), ("playwright.sync_api", "playwright (3D)", False)):
        try:
            __import__(mod)
            show(True, name, "", must)
        except Exception:
            show(False, name, "bash setup.sh", must)
    bar = skilder()
    for n in SKILDER:
        show(n in bar, "скил: " + n, "желіге рұқсатты тексеріңіз" if n.startswith("remotion") else "skilder.zip жүктеңіз", False)
    print("ДАЙЫН" if not bad else "ДАЙЫН ЕМЕС: bash setup.sh іске қосыңыз")
    sys.exit(1 if bad else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("tekseru").set_defaults(fn=cmd_tekseru)
    q = sub.add_parser("dauystar")
    q.add_argument("--matin", default="Сәлеметсіз бе! Бұл менің дауысымның үлгісі.")
    q.add_argument("--elevenlabs", action="store_true", help="ElevenLabs аккаунтындағы дауыстар тізімі")
    q.set_defaults(fn=cmd_dauystar)
    q = sub.add_parser("pauza")
    q.add_argument("video")
    q.add_argument("--min", type=float, default=0.6, help="осыдан ұзын үнсіздік қиылады, секунд")
    q.add_argument("--out")
    q.set_defaults(fn=cmd_pauza)
    q = sub.add_parser("sozder")
    q.add_argument("video")
    q.add_argument("--matin", help="дайын мәтін файлы")
    q.add_argument("--til", default="kk")
    q.add_argument("--model", default="large-v3-turbo")
    q.add_argument("--out")
    q.set_defaults(fn=cmd_sozder)
    for name, fn in (("dauys", cmd_dauys), ("kadr", cmd_kadr), ("render", cmd_render), ("oblozhka", cmd_oblozhka)):
        q = sub.add_parser(name)
        q.add_argument("jospar")
        if name == "render":
            q.add_argument("--out")
            q.add_argument("--max-mb", type=float, dest="max_mb", help="файл осыдан үлкен болмасын, МБ")
        q.set_defaults(fn=fn)
    q = sub.add_parser("bet")
    q.add_argument("video")
    q.set_defaults(fn=cmd_bet)
    q = sub.add_parser("ulgi")
    q.add_argument("video")
    q.set_defaults(fn=cmd_ulgi)
    a = p.parse_args()
    unpack_3d()
    fetch(FONT_URL, FONT, "шрифт")
    a.fn(a)


effekt.R = studio.R = sys.modules[__name__]

if __name__ == "__main__":
    main()
