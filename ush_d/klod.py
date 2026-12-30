"""«Клод стилі»: фон ауыстыру, бастың айналасындағы доға жазу, айналатын карточкалар,
3D монтаж терезесі, түсетін ірі әріптер. effekt.py шақырады. R: reels.py модулі."""
import math
import os
import random

R = None
GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
QARIP = {"Oswald": GF + "oswald/Oswald%5Bwght%5D.ttf", "Caveat": GF + "caveat/Caveat%5Bwght%5D.ttf"}
ORIS = ("fon", "dogha", "karusel", "tereze", "iri")
TUS = {"qyzyl": "#A51C1C", "aq": "#F3F2F1", "qara": "#2B2F36", "kok": "#1D4FA8", "jasyl": "#14735A", "kulgin": "#6A2BB8"}
JYLDAM = {"dogha": "swish", "karusel": "swish", "tereze": "swish", "iri": "soqqy"}


def bar(plan):
    return plan.get("turi") != "matin" and any(plan.get(k) for k in ORIS)


def belgiler(plan):
    return [(JYLDAM[k], float(x["s"])) for k in JYLDAM for x in plan.get(k, [])] if bar(plan) else []


def orta(plan):
    """Раскадровкада көрсетілетін уақыттар."""
    return [float(x["s"]) + (float(x["e"]) - float(x["s"])) * 0.75 for k in ORIS for x in plan.get(k, [])]


def jasyr(plan, words):
    """Доға не ірі жазу шығып тұрғанда төменгі субтитр көрінбейді."""
    q = [(float(x["s"]) - 0.05, float(x["e"])) for k in ("dogha", "iri") for x in plan.get(k, [])]
    return [w for w in words if not any(a <= w["s"] < b for a, b in q)]


def tus(name, st):
    c = st["ekpin"] if name == "ekpin" else TUS.get(name, name)
    if not (c.startswith("#") and len(c) == 7):
        R.die("белгісіз түс: %s. Бары: ekpin, %s не #A51C1C" % (name, ", ".join(TUS)))
    return c


def qarip(name, size, w=700):
    from PIL import ImageFont
    p = os.path.join(R.VOICE_DIR, name + ".ttf")
    R.fetch(QARIP[name], p, "қаріп")
    f = ImageFont.truetype(p, int(size))
    f.set_variation_by_axes([w])
    return f


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def back(x):
    x = min(1.0, max(0.0, x)) - 1
    return 1 + 2.3 * x ** 3 + 1.3 * x ** 2


def premul(im):
    import numpy as np
    a = np.asarray(im.convert("RGBA")).copy()
    a[..., :3] = (a[..., :3].astype(np.uint16) * a[..., 3:] // 255).astype(np.uint8)
    return a


def put(fr, im, m, k=1.0, dark=1.0):
    """Мөлдір суретті m (3×3) бойынша бұрып, кадрға салады."""
    import cv2
    import numpy as np
    h, w = im.shape[:2]
    q = m @ np.float64([[0, w, w, 0], [0, 0, h, h], [1, 1, 1, 1]])
    x, y = q[0] / q[2], q[1] / q[2]
    x0, y0 = max(0, int(x.min()) - 1), max(0, int(y.min()) - 1)
    x1, y1 = min(R.W, int(x.max()) + 2), min(R.H, int(y.max()) + 2)
    if x1 - x0 < 2 or y1 - y0 < 2 or k <= 0:
        return
    t = np.float64([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]]) @ m
    p = cv2.warpPerspective(im, t, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA).astype(np.float32) * k
    roi = fr[y0:y1, x0:x1]
    roi[:] = np.clip(roi * (1 - p[..., 3:] / 255) + p[..., :3] * dark, 0, 255).astype(np.uint8)


def affine(cx, cy, w, h, ang=0, k=1.0):
    """w×h суреттің ортасын (cx, cy) нүктесіне қойып, ang радианға бұрады."""
    import numpy as np
    c, s = math.cos(ang) * k, math.sin(ang) * k
    return np.float64([[c, -s, cx - c * w / 2 + s * h / 2], [s, c, cy - s * w / 2 - c * h / 2], [0, 0, 1]])


def quad(w, h, pts):
    import cv2
    import numpy as np
    return cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(pts))


def shyraq(color):
    """Студия жарығы түскен біркелкі фон."""
    import cv2
    import numpy as np
    h, w = R.H // 8, R.W // 8
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x / w, y / h
    c = np.float32(R.rgb(color))
    if c.mean() > 170:
        k = 1.0 - 0.10 * np.clip(np.hypot(x - 0.5, (y - 0.4) * 0.8) - 0.35, 0, 1)
    else:
        k = 0.16 + 0.95 * np.exp(-(((x - 0.72) / 0.42) ** 2 + ((y - 0.24) / 0.40) ** 2))
        k += 0.30 * np.exp(-(((x - 0.1) / 0.3) ** 2 + ((y - 0.5) / 0.3) ** 2))
        k *= 1 - 0.35 * np.exp(-(((x - 0.80) / 0.035) ** 2)) * (y < 0.42) - 0.3 * np.exp(-(((y - 0.13 - x * 0.1) / 0.018) ** 2)) * (x < 0.5)
        k = cv2.GaussianBlur(k, (0, 0), 3)
    im = cv2.resize(c[None, None] * k[..., None], (R.W, R.H), interpolation=cv2.INTER_CUBIC)
    im += np.random.default_rng(1).normal(0, 1.2, (R.H, R.W, 1))
    return np.clip(im, 0, 255).astype(np.uint8)


class Klod:
    def __init__(self, plan, st, dur):
        self.st, self.on, self.bas, self.seg, self.prev, self.memo, self.dy = st, bar(plan), None, None, None, {}, 0
        self.sozder, self.it = plan.get("sozder", []), []
        for k in ORIS if self.on else ():
            for x in plan.get(k, []):
                self.it.append(dict(x, k=k, s=float(x["s"]), e=min(dur, float(x["e"])), id=len(self.it)))
        for x in self.it:
            if x["k"] == "karusel":
                x["im"] = [self.karta(R.find(plan, p)) for p in x.get("suretter", [])]
                if not x["im"]:
                    R.die("karusel: кемінде бір сурет керек (suretter)")
            if x["k"] in ("fon", "tereze"):
                x["bg"] = shyraq(tus(x.get("tus", "qyzyl"), st))

    def qazir(self, t):
        return [x for x in self.it if x["s"] <= t < x["e"]]

    # -------------------------------------------------------- адамды бөлу
    def bol(self, fr):
        """Адамның шеті таза маскасы мен бастың орны."""
        import cv2
        import numpy as np
        if self.seg is None:
            import mediapipe as mp
            from mediapipe.tasks.python import BaseOptions, vision
            R.fetch(R.SEG_URL, R.SEG_MODEL, "адамды бөлетін модель")
            self.mp = mp
            self.seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
                base_options=BaseOptions(model_asset_path=R.SEG_MODEL), running_mode=vision.RunningMode.IMAGE,
                output_confidence_masks=True, output_category_mask=False))
        small = cv2.resize(fr, (288, 512), interpolation=cv2.INTER_AREA)
        cm = self.seg.segment(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=small)).confidence_masks
        cm = [c.numpy_view().reshape(512, 288) for c in cm[:4]]
        m = np.clip((1.0 - cm[0] - 0.12) / 0.76, 0, 1)
        # Киімнің ортасында қалған тесіктерді бітейді.
        n, lab, q, c = cv2.connectedComponentsWithStats((m < 0.5).astype(np.uint8))
        for i in range(1, n):
            x, y, w, h, a = q[i]
            if x > 0 and y > 0 and x + w < 288 and y + h < 512 and a < 6000 and self.bas is not None and c[i][1] * R.H / 512 > self.bas[3]:
                m = np.maximum(m, cv2.GaussianBlur(cv2.dilate((lab == i).astype(np.float32), np.ones((9, 9))), (0, 0), 1))
        cut = self.prev is None or float(np.abs(m - self.prev).mean()) > 0.08
        self.prev = m if cut else 0.7 * m + 0.3 * self.prev
        n, _, q, _ = cv2.connectedComponentsWithStats(((cm[1] + cm[3]) > 0.5).astype(np.uint8))
        q = [r for r in q[1:n] if r[4] > 500]
        if q:
            x, y, w, h = max(q, key=lambda r: r[4])[:4]
            f = np.argwhere(cm[3] > 0.5)
            low = np.percentile(f[:, 0], 99) if len(f) > 200 else y + h
            b = np.float64([(x + w / 2) / 288 * R.W, y / 512 * R.H, w / 288 * R.W, low / 512 * R.H])
            if len(f) > 200:
                l, r = np.percentile(f[:, 1], [2, 98])
                b[0], b[2] = (l + r) / 576 * R.W, max((r - l) * 1.35 / 288 * R.W, 120)
            self.bas = b if cut or self.bas is None else 0.94 * self.bas + 0.06 * b
        elif self.bas is None:
            self.bas = np.float64([R.W / 2, R.H * 0.2, R.W * 0.3, R.H * 0.42])
        # Маска шетін кадрдың өз сызығына жапсырады (guided filter), шаш таза қиылады.
        w2, h2 = R.W // 2, R.H // 2
        g = cv2.cvtColor(cv2.resize(fr, (w2, h2), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
        p = cv2.resize(self.prev.astype(np.float32), (w2, h2), interpolation=cv2.INTER_CUBIC)
        f = lambda a: cv2.boxFilter(a, -1, (17, 17))
        mg, mp = f(g), f(p)
        a = (f(g * p) - mg * mp) / (f(g * g) - mg * mg + 4e-4)
        o = f(a) * g + f(mp - a * mg)
        o = np.where(p > 0.97, 1, np.where(p < 0.03, 0, o)).astype(np.float32)
        return np.clip((cv2.resize(o, (R.W, R.H), interpolation=cv2.INTER_LINEAR) - 0.14) / 0.74, 0, 1)

    def orny(self):
        """Бастың осы кадрдағы орны: ортасы, төбесі, ені, иегі."""
        return self.bas[0], self.bas[1] + self.dy, self.bas[2], self.bas[3] + self.dy

    def radius(self):
        cx, top, w, chin = self.orny()
        return max(w * 0.5 + 125, (chin - top) * 0.5 + 110), (top + chin) / 2 + (chin - top) * 0.06

    def sol(self, x):
        """Доға бастың сол жағында тұра ма."""
        if "oryn" in x:
            return x["oryn"] == "sol"
        r, cy = self.radius()
        return bool(self.bas[2] > R.W * 0.62 or self.bas[0] > R.W * 0.64 or cy - r < 40)

    def tazala(self, fr, person):
        """Адамның шетіне жабысқан ескі фонның түсін кетіреді."""
        import cv2
        import numpy as np
        s = (R.W // 4, R.H // 4)
        k = cv2.resize((person > 0.96).astype(np.float32), s, interpolation=cv2.INTER_AREA)
        c = cv2.resize(fr, s, interpolation=cv2.INTER_AREA).astype(np.float32) * k[..., None]
        k2 = cv2.GaussianBlur(k, (0, 0), 5)[..., None] + 1e-3
        c = cv2.resize(cv2.GaussianBlur(c, (0, 0), 5) / k2, (R.W, R.H))
        u = np.clip((0.97 - person) * 1.6, 0, 0.85)[..., None]
        return np.clip(fr * (1 - u) + c * u, 0, 255).astype(np.uint8)

    # -------------------------------------------------------- қабаттар
    def arty(self, fr, person, t):
        """Адамның артындағы қабаттар. Қайтарады: кадр, маска."""
        import effekt
        import numpy as np
        self.dy = 0
        now = self.qazir(t)
        kar = [x for x in now if x["k"] == "karusel"]
        for x in now:
            if x["k"] == "fon":
                fr = self.tazala(fr, person)
                if "dy" not in x:  # доға сыюы үшін адамды сәл төмен түсіреді
                    r, cy = self.radius()
                    need = any(q["k"] == "dogha" and q.get("oryn") != "sol" and q["s"] < x["e"] and q["e"] > x["s"] for q in self.it)
                    big = self.bas[2] > R.W * 0.62 or self.bas[0] > R.W * 0.64
                    x["dy"] = int(min(R.H * 0.2, max(0, r + 130 - cy))) if need and not big else 0
                self.dy = d = x["dy"]
                if d:
                    fr, person = np.roll(fr, d, 0), np.roll(person, d, 0)
                    person[:d] = 0
                fr = effekt.mix(x["bg"], fr, person)
        if kar:
            o = fr.copy()
            for x in kar:
                self.kartalar(o, x, t, False)
            fr = effekt.mix(o, fr, person)
        return fr, person

    def aldy(self, fr, t):
        """Адамның алдындағы қабаттар."""
        now = self.qazir(t)
        if any(x["k"] in ("karusel", "tereze", "iri", "dogha") for x in now):
            fr = fr.copy()
        for x in now:
            if x["k"] == "karusel":
                self.kartalar(fr, x, t, True)
            elif x["k"] == "tereze":
                fr = self.tereze(fr, x, t)
        for x in now:
            if x["k"] == "dogha":
                self.dogha(fr, x, t)
            elif x["k"] == "iri":
                self.iri(fr, x, t)
        return fr

    def uaqyt(self, x, words):
        """Әр сөздің шығатын уақыты: айтылған сөздерден, болмаса біркелкі."""
        q = [w["s"] for w in self.sozder if x["s"] - 0.15 <= w["s"] < x["e"]]
        if len(q) == len(words):
            return [max(x["s"], v - 0.05) for v in q]
        return [x["s"] + (x["e"] - x["s"]) * 0.55 * i / len(words) for i in range(len(words))]

    def soz(self, text, f, color, pad=26, stretch=1.0, shadow=150):
        """Көлеңкесі бар жазу суреті."""
        from PIL import Image, ImageDraw, ImageFilter
        up, dn = f.getmetrics()
        w, h = int(f.getlength(text)) + pad * 2, up + dn + pad * 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if shadow:
            ImageDraw.Draw(im).text((pad, pad + 6), text, font=f, fill=(0, 0, 0, shadow))
            im = im.filter(ImageFilter.GaussianBlur(7))
        ImageDraw.Draw(im).text((pad, pad), text, font=f, fill=R.rgb(color) + (255,))
        return premul(im.resize((w, int(h * stretch)))) if stretch != 1.0 else premul(im)

    def dogha(self, fr, x, t):
        from PIL import ImageFont
        if x["id"] not in self.memo:
            cx, top, w, chin = self.orny()
            words, sol, (r, cy) = x["matin"].split(), self.sol(x), self.radius()
            r = min(r, cx - 75) if sol else min(r, cx - 65, R.W - cx - 65, cy - 75)
            r = max(r, 250)
            hi = math.asin(min(1.0, (cy - 70) / r)) - math.pi if sol else 0  # жазу кадрдың төбесіне тимейтін шек
            size, line, most = 104, " ".join(words), min(2.0, hi + math.pi * 1.2) if sol else 3.9
            while size > 44 and ImageFont.truetype(R.FONT, size).getlength(line) / r > most:
                size -= 4
            f = ImageFont.truetype(R.FONT, size)
            total = f.getlength(line) / r
            base = tus(x.get("tus", "aq" if self.fon_qara(fr) else "qara"), self.st)
            base = "#FFFFFF" if base == TUS["aq"] else "#15171A" if base == TUS["qara"] else base
            red = tus(x.get("ekpin_tus", "#F0383E"), self.st)
            hot, ch = {q.lower().strip(".,!?") for q in x.get("ekpin_soz", [])}, []
            pos, times = 0.0, self.uaqyt(x, words)
            for word, tw in zip(words, times):
                col = red if word.lower().strip(".,!?") in hot else base
                for i, c in enumerate(word):
                    a = f.getlength(word[:i + 1]) - f.getlength(c) / 2
                    ch.append((self.soz(c, f, col, shadow=150 if base == "#FFFFFF" else 0), (pos + a) / r, tw + i * 0.025))
                pos += f.getlength(word + " ")
            start = (-math.pi / 2 if not sol else -math.pi * 0.9) - total / 2
            start = min(start, hi - total) if sol else start
            self.memo[x["id"]] = (r, start, ch, cy - chin)
        r, start, ch, dy = self.memo[x["id"]]
        cx, cy = self.bas[0], self.orny()[3] + dy
        for im, a, tw in ch:
            u = ease((t - tw) / 0.22)
            if u > 0:
                a, rr = start + a, r * (0.9 + 0.1 * u)
                h, w = im.shape[:2]
                put(fr, im, affine(cx + rr * math.cos(a), cy + rr * math.sin(a), w, h, a + math.pi / 2, 0.6 + 0.4 * u),
                    u * min(1, (x["e"] - t) / 0.15))

    def fon_qara(self, fr):
        return float(fr[60:R.H // 4, 40:R.W // 4].mean()) < 150

    def karta(self, path):
        from PIL import Image, ImageDraw, ImageOps
        im = ImageOps.fit(ImageOps.exif_transpose(Image.open(path)).convert("RGB"), (320, 540))
        m = Image.new("L", (320, 540), 0)
        ImageDraw.Draw(m).rounded_rectangle([1, 1, 318, 538], 30, fill=255)
        ImageDraw.Draw(im).rounded_rectangle([1, 1, 318, 538], 30, outline="#FFFFFF", width=4)
        im.putalpha(m)
        return premul(im)

    def kartalar(self, fr, x, t, front):
        u, out = ease((t - x["s"]) / 0.7), min(1, (x["e"] - t) / 0.2)
        r, dist, n = R.W * 0.40 * (0.55 + 0.45 * u), R.W * 2.3, 8
        w, h = 292, 492
        cy = min(max(self.orny()[3] + 50 + h * 0.62 - 120, R.H * 0.60), R.H * 0.76)
        for i in range(n):
            a = 2 * math.pi * i / n + (t - x["s"]) * 0.75 - (1 - u) * 2.2
            if (math.cos(a) > 0) != front:
                continue
            pts = []
            for px, py in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
                X, Z = r * math.sin(a) + px * math.cos(a), -r * math.cos(a) + px * math.sin(a)
                s = dist / (dist + Z)
                pts.append((self.bas[0] * 0.4 + R.W * 0.3 + X * s, cy + py * s - Z * 0.26))
            put(fr, x["im"][i % len(x["im"])], quad(320, 540, pts), u * out, 1.0 if front else 0.42)

    def iri(self, fr, x, t):
        from PIL import Image, ImageDraw, ImageFilter
        if x["id"] not in self.memo:
            text = x["matin"].upper()
            size = 330
            while size > 90 and qarip("Oswald", size).getlength(text) > R.W - 190:
                size -= 10
            f, col, pad, dep = qarip("Oswald", size), R.rgb(tus(x.get("tus", "#C9242B"), self.st)), 34, 16
            up, dn = f.getmetrics()
            L, pos = [], (R.W - f.getlength(text)) / 2
            for c in text:
                w, h = int(f.getlength(c)) + pad * 2, up + dn + pad * 2
                im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((pad + 14, pad + 18), c, font=f, fill=(0, 0, 0, 190))
                im = im.filter(ImageFilter.GaussianBlur(9))
                d = ImageDraw.Draw(im)
                for j in range(dep, 0, -1):
                    d.text((pad + j * 0.55, pad + j * 0.8), c, font=f, fill=tuple(int(v * (0.30 + 0.12 * (1 - j / dep))) for v in col) + (255,))
                d.text((pad - 2, pad - 3), c, font=f, fill=tuple(int(v * 0.35 + 165) for v in col) + (255,))
                d.text((pad, pad), c, font=f, fill=col + (255,))
                im = im.resize((w, int(h * 1.28)), Image.LANCZOS)
                L.append((premul(im), pos + f.getlength(c) / 2))
                pos += f.getlength(c)
            q, words = [], x.get("qol", "").split()
            g = qarip("Caveat", 128)
            pos = (R.W - g.getlength(" ".join(words))) / 2
            for i, word in enumerate(words):
                q.append((self.soz(word, g, "#FFFFFF"), pos + g.getlength(word) / 2, i))
                pos += g.getlength(word + " ")
            self.memo[x["id"]] = (L, q, size * 1.28)
        L, q, size = self.memo[x["id"]]
        y, out = R.H * float(x.get("biiktik", 0.72)), min(1, (x["e"] - t) / 0.15)
        below = x.get("qol_oryn", "tomen") == "tomen"
        t0 = x["s"] + (0 if below else 0.18 * len(q))
        for i, (im, cx) in enumerate(L):
            v = (t - t0 - i * 0.07) / 0.42
            if v > 0:
                u = back(v)
                h, w = im.shape[:2]
                put(fr, im, affine(cx, y - 300 * (1 - u), w, h, -0.5 * (1 - u), 1 + 0.25 * (1 - min(1, v))), min(1, v * 3) * out)
        for im, cx, i in q:
            v = ease((t - x["s"] - (0.12 * i + 0.07 * len(L) + 0.2 if below else 0.16 * i)) / 0.25)
            h, w = im.shape[:2]
            put(fr, im, affine(cx, y + (size * 0.60 if below else -size * 0.58) + 30 * (1 - v), w, h, -0.05), v * out)

    def tereze(self, fr, x, t):
        import cv2
        import numpy as np
        from PIL import Image, ImageDraw, ImageFont
        w, h, p = 1000, 850, (t - x["s"]) / (x["e"] - x["s"])
        items = x.get("bet", ["Паузаны қию", "Субтитр", "Анимация", "Дыбыс"])[:5]
        now = min(len(items) - 1, int(x["qosyly"]) if "qosyly" in x else int(p * len(items)))
        box = lambda a, b: Image.fromarray(cv2.resize(fr[:, (R.W - R.H * a // b) // 2:][:, :R.H * a // b] if R.H * a // b < R.W else fr[:R.W * b // a], (a, b), interpolation=cv2.INTER_AREA))
        if x["id"] not in self.memo:
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle([2, 2, w - 3, h - 3], 34, fill=(20, 22, 26, 255), outline=(92, 96, 104, 255), width=3)
            for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
                d.ellipse([36 + i * 32, 30, 54 + i * 32, 48], fill=c)
            rnd = random.Random(4)
            for i in range(5):
                d.rounded_rectangle([700, 112 + i * 62, 950, 118 + i * 62], 3, fill="#4A4E57")
                d.rounded_rectangle([700, 112 + i * 62, 700 + rnd.randrange(80, 230), 118 + i * 62], 3, fill="#B9BDC6")
            for i in range(92):
                a = 8 + 46 * abs(math.sin(i * 0.37) * math.sin(i * 0.11 + 1)) * rnd.uniform(0.4, 1)
                d.line([50 + i * 9.8, 755 - a, 50 + i * 9.8, 755 + a], fill="#4FA383", width=4)
            self.memo[x["id"]] = (im, [box(88, 88)] * 10)
        im, thumbs = self.memo[x["id"]][0].copy(), self.memo[x["id"]][1]
        thumbs[min(9, int(p * 10))] = box(88, 88)
        d, f = ImageDraw.Draw(im), ImageFont.truetype(R.FONT, 25)
        for i, name in enumerate(items):
            y = 74 + i * 70
            d.rounded_rectangle([36, y, 330, y + 56], 10, fill="#C9242B" if i == now else "#2A2D34")
            d.text((56, y + 28), name, font=f, fill="#FFFFFF", anchor="lm")
        im.paste(box(264, 440), (384, 44))
        for i, q in enumerate(thumbs):
            im.paste(q, (50 + i * 91, 530))
        head = 50 + 900 * ((p * 1.6) % 1.0)
        if now >= 1:
            words = [q for q in self.sozder if q["s"] < x["e"]][-6:] or [{"t": "субтитр"}] * 5
            cx = 50
            for q in words:
                a = f.getlength(q["t"][:12]) + 24
                if cx + a > 950 or (now == 1 and cx > head):
                    break
                d.rounded_rectangle([cx, 632, cx + a, 676], 7, fill="#C9242B")
                d.text((cx + 12, 654), q["t"][:12], font=f, fill="#FFFFFF", anchor="lm")
                cx += a + 10
        d.line([head, 512, head, 822], fill="#FFFFFF", width=5)
        d.rounded_rectangle([head - 12, 500, head + 12, 524], 6, fill="#FFFFFF")
        u, pts = back((t - x["s"]) / 0.55), []
        ay, ax = 0.34 * math.sin((t - x["s"]) * 1.1 - 0.7), 0.16 + 0.05 * math.sin((t - x["s"]) * 0.8)
        for px, py in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
            X, Z = px * math.cos(ay), px * math.sin(ay)
            Y, Z = py * math.cos(ax) - Z * math.sin(ax), py * math.sin(ax) * -1 + Z * math.cos(ax)
            s = 2300 / (2300 + Z)
            pts.append((R.W / 2 + X * s, R.H * 0.40 + Y * s + 900 * (1 - u)))
        o, im = x["bg"].copy(), premul(im)
        sh = np.zeros((R.H // 8, R.W // 8), np.float32)
        cv2.fillConvexPoly(sh, np.int32([(a / 8, b / 8 + 6) for a, b in pts]), 0.55)
        sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 6), (R.W, R.H))[..., None]
        o = (o * (1 - sh)).astype(np.uint8)
        put(o, im, quad(w, h, pts))
        return o

    def close(self):
        if self.seg:
            self.seg.close()
