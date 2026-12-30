"""Мәтін-видеоның безендірілуі: иконкалы карточка, терминал, қиынды әріп, батырма мен көрсеткі.
Бәрі кодпен сызылады, бөтен сурет қолданылмайды. R: reels.py модулі."""
import math
import random

W, H = 1080, 1920
ORTA = 0.27        # безендіру тұратын биіктік
MATIN = 0.53       # безендіру болса, негізгі жазудың ортасы
BATYRMA = 0.70


def _arc(cx, cy, r, a0=0, a1=360, ry=None):
    n = max(6, int(abs(a1 - a0) / 12))
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + (ry or r) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _box(x0, y0, x1, y1, r=8):
    p = _arc(x1 - r, y0 + r, r, -90, 0) + _arc(x1 - r, y1 - r, r, 0, 90)
    p += _arc(x0 + r, y1 - r, r, 90, 180) + _arc(x0 + r, y0 + r, r, 180, 270)
    return p + p[:1]


def _star(cx, cy, r, k=0.42, n=5):
    p = [(cx + (r if i % 2 == 0 else r * k) * math.sin(math.pi * i / n),
          cy - (r if i % 2 == 0 else r * k) * math.cos(math.pi * i / n)) for i in range(2 * n)]
    return p + p[:1]


def _heart():
    p = [(50 + 2.5 * 16 * math.sin(t) ** 3,
          47 - 2.5 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
         for t in [2 * math.pi * i / 40 for i in range(41)]]
    return p


# Әр иконка 100×100 торда, сызықтар тізімі.
IKONKA = {
    "telefon": [_box(28, 8, 72, 92, 9), [(44, 82), (56, 82)], [(44, 18), (56, 18)]],
    "habar": [_box(10, 16, 90, 70, 12), [(30, 70), (26, 90), (50, 70)], [(28, 36), (72, 36)], [(28, 51), (56, 51)]],
    "jurek": [_heart()],
    "aqsha": [_arc(50, 50, 40), [(34, 28), (66, 28)], [(34, 40), (66, 40)], [(50, 40), (50, 74)]],
    "osu": [[(10, 10), (10, 90), (90, 90)], [(24, 70), (44, 50), (58, 62), (86, 26)], [(68, 26), (86, 26), (86, 44)]],
    "nysana": [_arc(46, 54, 36), _arc(46, 54, 18), [(46, 54), (90, 10)], [(76, 10), (90, 10), (90, 24)]],
    "saat": [_arc(50, 50, 40), [(50, 24), (50, 50), (68, 60)]],
    "qulyp": [_box(18, 44, 82, 90, 8), [(32, 44), (32, 30)] + _arc(50, 30, 18, 180, 360) + [(68, 44)],
              [(50, 60), (50, 74)]],
    "kitap": [[(50, 24), (50, 86)], [(50, 24), (34, 14), (8, 14), (8, 76), (34, 76), (50, 86)],
              [(50, 24), (66, 14), (92, 14), (92, 76), (66, 76), (50, 86)]],
    "kamera": [_box(8, 28, 92, 84, 10), _arc(50, 56, 17), [(32, 28), (39, 14), (61, 14), (68, 28)]],
    "video": [_box(8, 20, 92, 80, 12), [(42, 36), (42, 64), (66, 50), (42, 36)]],
    "zymyran": [[(50, 6), (68, 30), (68, 66), (32, 66), (32, 30), (50, 6)], _arc(50, 38, 8),
                [(32, 48), (16, 68), (16, 80), (32, 66)], [(68, 48), (84, 68), (84, 80), (68, 66)],
                [(42, 76), (50, 94), (58, 76)]],
    "juldyz": [_star(50, 53, 44)],
    "adam": [_arc(50, 28, 19), [(14, 90), (14, 82)] + _arc(50, 88, 36, 190, 350, 30) + [(86, 90), (14, 90)]],
    "sebet": [[(6, 14), (22, 14), (34, 64), (80, 64), (92, 28), (26, 28)], _arc(40, 82, 7), _arc(74, 82, 7)],
    "lampa": [_arc(50, 38, 29, 130, 410), [(31, 60), (38, 74), (62, 74), (69, 60)], [(40, 86), (60, 86)]],
    "almaz": [[(26, 16), (74, 16), (94, 40), (50, 90), (6, 40), (26, 16)], [(6, 40), (94, 40)],
              [(34, 40), (50, 90), (66, 40), (50, 16), (34, 40)]],
    "belgi": [_arc(50, 50, 41), [(30, 52), (45, 67), (72, 36)]],
    "qate": [_arc(50, 50, 41), [(34, 34), (66, 66)], [(66, 34), (34, 66)]],
    "suraq": [_arc(50, 50, 42), _arc(50, 39, 14, 180, 410) + [(50, 57), (50, 62)], [(50, 74), (50, 75)]],
    "kod": [[(30, 26), (8, 50), (30, 74)], [(70, 26), (92, 50), (70, 74)], [(58, 18), (42, 82)]],
    "robot": [_box(16, 30, 84, 84, 12), [(50, 30), (50, 14)], _arc(50, 10, 4), _arc(36, 52, 5), _arc(64, 52, 5),
              [(36, 70), (64, 70)]],
}


def _poly(pts):
    s = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    pts = pts if s > 0 else pts[::-1]
    return "m %d %d l " % pts[0] + " ".join("%d %d" % p for p in pts[1:])


def _ints(pts):
    return [(int(round(x)), int(round(y))) for x, y in pts]


def _stroke(lines, x, y, k, w, tilt=0.0):
    """Сызықтарды қалыңдығы бар пішінге айналдырады (×4 дәлдікпен)."""
    c, s, out = math.cos(tilt), math.sin(tilt), []
    for ln in lines:
        p = [((x + ((a - 50) * c - (b - 50) * s) * k) * 4, (y + ((a - 50) * s + (b - 50) * c) * k) * 4) for a, b in ln]
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            d = math.hypot(bx - ax, by - ay) or 1
            nx, ny = -(by - ay) / d * w * 2, (bx - ax) / d * w * 2
            out.append(_poly(_ints([(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)])))
        for a, b in p:
            out.append(_poly(_ints(_arc(a, b, w * 2)[:-1])))
    return " ".join(out)


def _shape(R, layer, s, e, path, color, alpha=0, extra="", dy=40, scale=3):
    return (layer, s, e, "{\\an7\\p%d\\bord0\\shad0\\1c%s\\1a&H%02X&\\move(0,%d,0,0,0,220)\\fad(140,0)%s}%s" % (
        scale, R.ass_color(color), alpha, dy, extra, path))


def _text(R, layer, s, e, x, y, text, size, color, extra="", dy=40, an=5):
    return (layer, s, e, "{\\an%d\\fs%d\\1c%s\\bord0\\shad0\\move(%d,%d,%d,%d,0,220)\\fad(140,0)%s}%s" % (
        an, R.ass_size(size), R.ass_color(color), x, y + dy, x, y, extra, R.esc(text)))


def bar(sc):
    return bool(sc.get("kartochka") or sc.get("terminal") or sc.get("qiyndy"))


def _cards(R, sc, s, e, st, theme):
    items = sc["kartochka"]
    items = [items] if isinstance(items, dict) else items
    if len(items) > 3:
        R.die("бір сахнада 3 карточкадан артық болмайды")
    n, rnd, ev = len(items), random.Random(sc["matin"]), []
    cw = {1: 400, 2: 370, 3: 290}[n]
    ch, gap = {1: 440, 2: 410, 3: 350}[n], 30
    if theme == "altyn":        # алтын жиектің ішіне сыйсын
        cw, ch, gap = {1: 380, 2: 350, 3: 262}[n], {1: 360, 2: 350, 3: 320}[n], 24
    step = min(0.35, (e - s) * 0.4 / n)
    acc = R.theme_look(theme, st)[2]
    for i, it in enumerate(items):
        name = it.get("ikonka", "belgi")
        if name not in IKONKA:
            R.die("белгісіз иконка: %s. Бары: %s" % (name, ", ".join(sorted(IKONKA))))
        x = W / 2 + (i - (n - 1) / 2) * (cw + gap)
        y, t = H * (ORTA + 0.005), s + 0.15 + i * step
        label = it.get("matin", "")
        size, lines = R.fit(label, 46 if n < 3 else 38, cw - 50, 2) if label else (0, [])
        iy, k = y - (48 if label else 0), ch * (0.0048 if label else 0.0064)
        if theme == "kollazh":
            deg = rnd.choice([-4, -2.5, 2.5, 4])
            a = math.radians(deg)
            y += rnd.randrange(-14, 15)
            iy = y - (48 if label else 0)

            def turn(pts, dx=0, dy=0):
                return _poly(_ints([((x + px * math.cos(a) - py * math.sin(a) + dx) * 4,
                                     (y + px * math.sin(a) + py * math.cos(a) + dy) * 4) for px, py in pts]))
            m, hw, hh = 16, cw / 2, ch / 2
            edge = [(-hw + cw * j / m, -hh + rnd.randrange(-7, 8)) for j in range(m + 1)]
            edge += [(hw + rnd.randrange(-6, 7), -hh + ch * j / m) for j in range(1, m)]
            edge += [(hw - cw * j / m, hh + rnd.randrange(-7, 8)) for j in range(m + 1)]
            edge += [(-hw + rnd.randrange(-6, 7), hh - ch * j / m) for j in range(1, m)]
            paper = ["#FBF6EA", "#F2DFA6", "#DCE7E4"][(i + len(items)) % 3]
            ev += [_shape(R, 1, t, e, turn(edge, 10, 16), "#000000", 0x90, "\\blur10"),
                   _shape(R, 2, t, e, turn(edge), paper),
                   _shape(R, 4, t, e, turn([(-60, -hh - 22), (60, -hh - 22), (60, -hh + 24), (-60, -hh + 24)]),
                          "#E5B23C", 0x38)]
            ink, dark, tilt, extra = "#1D1A16", acc, a, "\\frz%.1f" % -deg
            ev.append(_shape(R, 3, t, e, _stroke(IKONKA[name], x, iy, k, 11, tilt), dark))
        else:
            box = _box(x - cw / 2, y - ch / 2, x + cw / 2, y + ch / 2, 14 if theme == "tech" else 40)
            unit = [[(px, py) for px, py in box]]
            frame = _stroke([[(50 + px, 50 + py) for px, py in unit[0]]], 0, 0, 1, 4)
            fill = _poly(_ints([(px * 4, py * 4) for px, py in box]))
            icon = _stroke(IKONKA[name], x, iy, k, 9)
            panel = {"altyn": "#1E1810", "tech": "#0B141F"}.get(theme) or ("#FFFFFF" if theme in ("taza", "mult")
                                                                          else st["qoyu"])
            ink = {"altyn": "#FBF3E0", "tech": "#EAF2F5"}.get(theme) or R.readable_on(panel)
            col = st["ekpin"] if theme == "ekpin" else acc
            ev.append(_shape(R, 1, t, e, fill, panel, 0x18))
            if theme in ("altyn", "tech", "qoyu", "3d"):
                ev += [_shape(R, 1, t, e, frame, col, 0x40, "\\blur14"),
                       _shape(R, 3, t, e, icon, col, 0x20, "\\blur18")]
            ev += [_shape(R, 2, t, e, frame, col), _shape(R, 4, t, e, icon, col)]
            extra = ""
        for j, ln in enumerate(lines):
            ly = y + ch / 2 - 40 - (len(lines) - 1 - j) * size * 1.15 - size * 0.4
            ev.append(_text(R, 5, t, e, x, ly, ln, size, ink, extra))
    return ev


def _terminal(R, sc, s, e, st, theme):
    rows = sc["terminal"]
    rows = [rows] if isinstance(rows, str) else rows
    if len(rows) > 4:
        R.die("терминалға 4 жолдан артық сыймайды")
    acc, y0, x0, x1 = R.theme_look(theme, st)[2], H * ORTA - 160, 92, W - 92
    size = min([42] + [R.fit("› " + r, 42, x1 - x0 - 110, 1)[0] for r in rows])
    y1 = y0 + 120 + len(rows) * size * 1.5 + 14
    box = _box(x0, y0, x1, y1, 26)
    fill = _poly(_ints([(a * 4, b * 4) for a, b in box]))
    frame = _stroke([[(50 + a, 50 + b) for a, b in box]], 0, 0, 1, 4)
    ev = [_shape(R, 1, s, e, frame, acc, 0x40, "\\blur16"), _shape(R, 2, s, e, fill, "#05080D"),
          _shape(R, 3, s, e, frame, acc)]
    for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        ev.append(_shape(R, 4, s, e, _poly(_ints([(a * 4, b * 4) for a, b in _arc(x0 + 46 + i * 40, y0 + 44, 12)[:-1]])), c))
    step = min(0.7, (e - s) * 0.65 / len(rows))
    for i, r in enumerate(rows):
        t, y = s + 0.3 + i * step, y0 + 116 + i * size * 1.5
        w, ms = R.text_width("› " + r, size) + 20, int(step * 800)
        last = i == len(rows) - 1
        clip = "\\clip(0,0,%d,%d)\\t(0,%d,\\clip(0,0,%d,%d))" % (x0 + 50, H, ms, x0 + 50 + w, H)
        ev.append((5, t, e, "{\\an4\\fs%d\\1c%s\\bord0\\shad0\\pos(%d,%d)%s}{\\1c%s}› {\\1c%s}%s" % (
            R.ass_size(size), R.ass_color("#EAF2F5"), x0 + 50, y + size * 0.3, clip, R.ass_color(acc),
            R.ass_color(acc if last else "#EAF2F5"), R.esc(r))))
    return ev


def _qiyndy(R, sc, s, e, st):
    """Газеттен қиылған әріптерден құралған сөз."""
    word = sc["qiyndy"].upper()
    size = 190
    pad = 34
    while size > 60 and sum(R.text_width(c, size) + pad for c in word) > W - 130:
        size -= 6
    rnd, ev = random.Random(word), []
    looks = [("#C2371F", "#FFFFFF"), ("#FBF6EA", "#1D1A16"), ("#27556B", "#FFFFFF"), ("#E5B23C", "#1D1A16"),
             ("#1D1A16", "#FBF6EA")]
    x = W / 2 - sum(R.text_width(c, size) + pad for c in word) / 2
    step, prev = min(0.09, (e - s) * 0.4 / len(word)), None
    for i, c in enumerate(word):
        cw = R.text_width(c, size) + pad
        if c != " ":
            look = rnd.choice([q for q in looks if q is not prev])
            prev = look
            deg, y, t = rnd.uniform(-7, 7), H * ORTA + rnd.randrange(-24, 25), s + 0.15 + i * step
            a, cx, hh = math.radians(deg), x + cw / 2, size * 0.62
            pts = [(-cw / 2 - rnd.randrange(8), -hh - rnd.randrange(14)), (cw / 2 + rnd.randrange(8), -hh - rnd.randrange(14)),
                   (cw / 2 + rnd.randrange(8), hh + rnd.randrange(14)), (-cw / 2 - rnd.randrange(8), hh + rnd.randrange(14))]
            for lay, col, al, off, fx in ((1, "#000000", 0x90, 10, "\\blur8"), (2, look[0], 0, 0, "")):
                ev.append(_shape(R, lay, t, e, _poly(_ints([((cx + p * math.cos(a) - q * math.sin(a) + off) * 4,
                                                            (y + p * math.sin(a) + q * math.cos(a) + off) * 4)
                                                           for p, q in pts])), col, al, fx))
            ev.append(_text(R, 3, t, e, cx, y, c, size, look[1], "\\frz%.1f" % -deg))
        x += cw
    return ev


def sahna(R, sc, s, e, st, theme):
    ev = []
    if sc.get("kartochka"):
        ev += _cards(R, sc, s, e, st, theme)
    elif sc.get("terminal"):
        ev += _terminal(R, sc, s, e, st, theme)
    elif sc.get("qiyndy"):
        ev += _qiyndy(R, sc, s, e, st)
    return ev


def batyrma(R, text, s, e, st, theme=None, y=BATYRMA):
    """Соғып тұратын батырма мен төмен нұсқаған көрсеткілер."""
    col = R.theme_look(theme, st)[2] if theme else st["ekpin"]
    size, lines = R.fit(text, 62, W - 330, 1)
    bw, bh, cx, cy = R.text_width(lines[0], size) + 130, 132, W / 2, H * y
    t0 = s + 0.35
    if e - t0 < 0.3:
        return []
    beat = "\\fscx70\\fscy70\\t(0,180,\\fscx100\\fscy100)"
    ring = "\\fscx100\\fscy100"
    for i in range(int((e - t0) / 0.8)):
        a = 300 + i * 800
        beat += "\\t(%d,%d,\\fscx107\\fscy107)\\t(%d,%d,\\fscx100\\fscy100)" % (a, a + 200, a + 200, a + 450)
        ring += "\\t(%d,%d,\\fscx100\\fscy100\\1a&H70&)\\t(%d,%d,\\fscx118\\fscy140\\1a&HFF&)" % (a, a + 1, a + 1, a + 650)
    form = R.round_rect(bw, bh, bh / 2)
    draw = "{\\an5\\p1\\bord0\\shad0\\pos(%d,%d)\\1c%s%s\\fad(120,0)}%s"
    # Батырма субтитрдің де, плашканың да үстінде тұрады
    ev = [(10, t0, e, draw % (cx, cy, R.ass_color(col), "\\1a&HFF&" + ring, form)),
          (11, t0, e, draw % (cx, cy + 8, "&H000000&", "\\1a&H90&\\blur10" + beat, form)),
          (12, t0, e, draw % (cx, cy, R.ass_color(col), beat, form)),
          (13, t0, e, "{\\an5\\fs%d\\bord0\\shad0\\pos(%d,%d)\\1c%s%s\\fad(120,0)}%s" % (
              R.ass_size(size), cx, cy, R.ass_color(R.readable_on(col)), beat, R.esc(lines[0])))]
    arrow = _stroke([[(20, 38), (50, 62), (80, 38)]], cx, cy + 118, 0.9, 13)
    t = t0 + 0.2
    while t < e - 0.15:
        for j in range(2):
            a, b = t + j * 0.18, min(e, t + 0.8)
            if b - a > 0.1:
                ev.append((12, a, b, "{\\an7\\p3\\shad0\\bord3\\3c&H000000&\\3a&H90&\\1c%s\\move(0,%d,0,%d)\\fad(150,200)}%s" % (
                    R.ass_color(col), j * 34 - 12, j * 34 + 14, arrow)))
        t += 0.8
    return ev


def teg(R, img, text, st, x=None, y=300):
    """Обложкадағы кішкентай мөлдір тег. x жоқ болса, ортада тұрады."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    size, lines = R.fit(text, 44, 560, 1)
    w, h = int(R.text_width(lines[0], size) + 104), 84
    x = int((W - w) / 2 if x is None else x)
    y = int(y)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=255)
    part = img.crop((x, y, x + w, y + h)).filter(ImageFilter.GaussianBlur(14))
    img.paste(Image.blend(part, Image.new("RGB", (w, h), R.rgb(st["qoyu"])), 0.55), (x, y), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x, y, x + w - 1, y + h - 1], h // 2, outline=(255, 255, 255), width=3)
    d.ellipse([x + 30, y + h / 2 - 9, x + 48, y + h / 2 + 9], fill=R.rgb(st["ekpin"]))
    d.text((x + 64, y + h / 2), lines[0], font=ImageFont.truetype(R.FONT, size), fill="#FFFFFF", anchor="lm")


# ------------------------------------------------------------ жазу бетке тимей ме
def better(R, path, times):
    """Рендердің жазусыз нұсқасынан бетті табады: {уақыт: (x0,y0,x1,y1)} 1080×1920 өлшемде."""
    import cv2
    import numpy as np
    find, close = None, None
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
        import os
        if os.path.exists(R.SEG_MODEL):
            seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
                base_options=BaseOptions(model_asset_path=R.SEG_MODEL), running_mode=vision.RunningMode.IMAGE,
                output_confidence_masks=True, output_category_mask=False))
            close = seg.close

            def find(fr):
                im = cv2.cvtColor(cv2.resize(fr, (288, 512), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
                res = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im)))
                m = (res.confidence_masks[3].numpy_view().reshape(512, 288) > 0.5).astype("uint8")
                n, _, q, _ = cv2.connectedComponentsWithStats(m)
                q = [r for r in q[1:n] if r[4] > 250]
                if not q:
                    return None
                x, y, w, h = max(q, key=lambda r: r[4])[:4]
                return x / 288, y / 512, (x + w) / 288, (y + h) / 512
    except ImportError:
        pass
    if find is None:
        import os
        xml = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        if not hasattr(cv2, "CascadeClassifier") or not os.path.exists(xml):
            return None
        det = cv2.CascadeClassifier(xml)

        def find(fr):
            f = det.detectMultiScale(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), 1.15, 6, minSize=(50, 50))
            if not len(f):
                return None
            x, y, w, h = max(f, key=lambda r: r[2] * r[3])
            return x / fr.shape[1], y / fr.shape[0], (x + w) / fr.shape[1], (y + h) / fr.shape[0]
    cap, got = cv2.VideoCapture(path), {}
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        q = find(fr) if ok else None
        if q:
            got[t] = (q[0] * W, q[1] * H, q[2] * W, q[3] * H)
    cap.release()
    if close:
        close()
    return got


def tekser(R, path, plan, st, dur):
    """Бетке тиген жазулар: [(уақыт, хабарлама)]. Бет табылмаса None."""
    jobs, places = [], {"joghary": 0.20, "ortasy": 0.45, "tomen": 0.83}

    def lines_box(text, size, cy, max_w, pad_w, pad_h, rows):
        size, lines = R.fit(text, size, max_w, rows)
        w, h = max(R.text_width(x, size) for x in lines) + pad_w, len(lines) * size * 1.22 + pad_h
        return W / 2 - w / 2, cy - h / 2, W / 2 + w / 2, cy + h / 2

    def at(s, e):
        n = max(1, min(4, int((e - s) / 0.8)))
        return [round(s + (e - s) * (i + 0.5) / n, 2) for i in range(n)]
    for j in plan.get("jazu", []):
        e = min(j["e"], dur)
        jobs.append((at(j["s"], e), lambda b, m=j["matin"]: lines_box(m, 62, b * H, W - 260, 90, 56, 3),
                     places.get(j.get("oryn", "joghary"), 0.20), "«%s» жазуы" % j["matin"].replace("\n", " "), places))
    c = plan.get("shaqyru") or {}
    if c.get("matin"):
        s = max(0, dur - c.get("uzaqtygy", 3))
        jobs.append((at(s, dur), lambda b, m=c["matin"]: lines_box(m, 74, b * H, W - 260, 90, 56, 3), 0.56, "Шақыру", {}))
    if c.get("batyrma"):
        s = max(0, dur - c.get("uzaqtygy", 3))
        jobs.append((at(s, dur), lambda b: (W / 2 - 330, b * H - 70, W / 2 + 330, b * H + 190), BATYRMA, "Батырма", {}))
    words = [w for w in plan.get("sozder", []) if w["t"].strip()]
    if words:
        size, y = st["subtitr_olshem"], st["subtitr_oryn"]
        for g in R.chunks(words, st["soz_sany"], size):
            t = " ".join(w["t"] for w in g)
            jobs.append((at(g[0]["s"], g[-1]["e"])[:1],
                         lambda b, t=t: lines_box(t, size, b * H, W - 120, 20, 10, 1), y, "Субтитр", {}))
    for z in plan.get("zat3d", []):
        if z.get("artynda"):
            continue
        w = W * float(z.get("olshem", 0.5))
        x = {"sol": w / 2, "ortasy": W / 2, "on": W - w / 2}.get(z.get("oryn", "on"), W - w / 2)
        jobs.append((at(z["s"], min(dur, float(z.get("e", z["s"] + 2.5)))),
                     lambda b, x=x, w=w: (x - w * 0.36, b * H - w * 0.4, x + w * 0.36, b * H + w * 0.4),
                     float(z.get("biiktik", 0.62)), "3D зат (%s)" % z.get("zat", ""), {}))
    faces = better(R, path, sorted({t for q in jobs for t in q[0]})) if jobs else {}
    if faces is None or (jobs and not faces):
        return None

    def hit(box, f):
        gx, gy = (f[2] - f[0]) * 0.06, (f[3] - f[1]) * 0.03
        ix = min(box[2], f[2] - gx) - max(box[0], f[0] + gx)
        iy = min(box[3], f[3] - gy) - max(box[1], f[1] + gy)
        return ix > 0 and iy > 0
    out, seen = [], 0
    for times, box, b, name, alt in jobs:
        fs = [(t, faces[t]) for t in times if t in faces]
        bad = [t for t, f in fs if hit(box(b), f)]
        if not bad:
            continue
        if name == "Субтитр":
            seen += 1
            if seen > 1:
                continue
            low = max(f[3] for f in faces.values()) / H + 0.05
            tip = "subtitr_oryn: %.2f қойыңыз" % min(0.80, low) if low <= 0.80 else "адамды кадрда жоғарырақ орналастыру керек"
        else:
            free = [k for k, v in alt.items() if not any(hit(box(v), f) for _, f in fs)]
            tip = "oryn: %s бос" % " / ".join(free) if free else "уақытын не орнын ауыстырыңыз"
        out.append((bad[0], "%s бетті жауып тұр, %s" % (name, tip)))
    return out
