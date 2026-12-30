"""Түсірілген видео мен мәтін-видеоға арналған ерекше эффектілер. reels.py шақырады."""
import math
import subprocess

R = None  # reels.py модулі, сол жақтан беріледі

# аты: (әдепкі ұзақтығы, адамды бөліп алу керек пе, дыбысы)
TURI = {
    "zharq": (0.35, 0, "soqqy"), "glitch": (0.5, 0, "glitch"), "silkinu": (0.45, 0, "soqqy"),
    "soqqy": (0.6, 0, "soqqy"), "aynal": (0.5, 0, "swish"), "zhylzhu": (0.4, 0, "swish"),
    "aina": (1.5, 0, "swish"), "vhs": (2.0, 0, "glitch"), "kino": (3.0, 0, ""),
    "katyru": (1.5, 1, "zatvor"), "kontur": (2.0, 1, "pop"), "aqqara": (2.0, 1, ""),
    "buldyr": (2.0, 1, ""), "tus": (2.0, 1, "swish"), "klon": (1.8, 1, "swish"),
}
ORYN = {"sol": 0.26, "ortasy": 0.5, "on": 0.74}


def tizim(plan):
    """Жоспардағы барлық эффекті: [{s, e, turi}]. Сахнаның «otu» өрісі ауысуға айналады."""
    out = []
    for x in plan.get("effekt", []):
        if x.get("turi") not in TURI:
            R.die("белгісіз эффект: %s. Бары: %s" % (x.get("turi"), ", ".join(TURI)))
        out.append({"s": float(x["s"]), "e": float(x.get("e", x["s"] + TURI[x["turi"]][0])), "turi": x["turi"]})
    if plan.get("turi") == "matin":
        for sc in plan["sahnalar"][1:]:
            if sc.get("otu"):
                if sc["otu"] not in TURI or TURI[sc["otu"]][0] > 0.6:
                    R.die("бұл ауысу жоқ: %s. Бары: zharq, glitch, silkinu, soqqy, aynal, zhylzhu" % sc["otu"])
                d = TURI[sc["otu"]][0]
                k = 0 if sc["otu"] in ("zharq", "silkinu", "soqqy") else 0.5
                out.append({"s": sc["_s"] - d * k, "e": sc["_s"] + d * (1 - k), "turi": sc["otu"]})
        if any(TURI[x["turi"]][1] for x in out) or any(z.get("artynda") for z in plan.get("zat3d", [])):
            R.die("адамды бөлетін эффект тек түсірілген видеода жұмыс істейді")
    return out


def klod():
    """«Клод стилі» қабаттары: ush_d/klod.py."""
    R.bezeu()  # ush_d бумасын іздеу жолына қосады
    import klod as m
    m.R = R
    return m


def kerek(plan):
    return bool(klod().bar(plan) or plan.get("art") or plan.get("zat3d") or tizim(plan))


def belgiler(plan):
    """Эффект дыбыстарының уақыты."""
    m = [(TURI[x["turi"]][2], max(0, x["s"])) for x in tizim(plan) if TURI[x["turi"]][2]]
    return m + klod().belgiler(plan) + [("pop", float(z["s"]) + 0.1) for z in plan.get("zat3d", [])]


def dybys(kind, sr):
    """Эффект дыбысын есептеп шығарады. Белгісіз түрге None."""
    import numpy as np
    n = int(sr * {"pop": 0.16, "soqqy": 0.5, "glitch": 0.35, "zatvor": 0.22}.get(kind, 0))
    if not n:
        return None
    t, x = np.arange(n) / sr, np.random.default_rng(3).normal(size=n)
    if kind == "pop":
        return np.sin(2 * math.pi * (380 * t + 2600 * t * t)) * np.exp(-22 * t) * 0.35
    if kind == "soqqy":
        return np.sin(2 * math.pi * (52 * t + 9 * (1 - np.exp(-18 * t)))) * np.exp(-8 * t) * 0.6
    if kind == "glitch":
        on = np.random.default_rng(5).integers(0, 2, n // 1200 + 1).repeat(1200)[:n]
        return np.sign(np.sin(2 * math.pi * 190 * t * (1 + on))) * on * 0.07 + x * on * 0.03
    return x * (np.exp(-90 * t) + (t > 0.09) * np.exp(-70 * np.abs(t - 0.09))) * 0.16


def zattar(plan, st, dur, preview):
    """zat3d тізімін мөлдір 3D клиптерге айналдырады."""
    items = plan.get("zat3d", [])
    jobs, meta = [], []
    for i, z in enumerate(items):
        s, e = float(z["s"]), min(float(z.get("e", float(z["s"]) + 2.5)), dur)
        px = int(R.W * min(1.0, max(0.15, float(z.get("olshem", 0.55))))) // 2 * 2
        cfg = R.config_3d(dict(z, matin=""), i, st)
        cfg["stiker"] = px
        jobs.append((cfg, max(1, int(round((e - s) * R.FPS)))))
        oryn = z.get("oryn", "on")
        x = ORYN.get(oryn, 0.74) if isinstance(oryn, str) else float(oryn)
        meta.append({"s": s, "e": e, "px": px, "x": x, "y": float(z.get("biiktik", 0.42)),
                     "artynda": bool(z.get("artynda"))})
    for m, p in zip(meta, R.render_3d(jobs, preview) if jobs else []):
        m["path"] = p
    return meta


class Zat:
    """Бір мөлдір клипті кадрлап оқып, видеоның үстіне салады."""
    def __init__(self, m):
        self.m, self.p, self.last = m, None, None

    def read(self):
        import numpy as np
        px = self.m["px"]
        if self.p is None:
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", self.m["path"], "-f", "rawvideo", "-pix_fmt",
                                       "rgba", "-"], stdout=subprocess.PIPE)
        b = self.p.stdout.read(px * px * 4)
        if len(b) == px * px * 4:
            self.last = np.frombuffer(b, np.uint8).reshape(px, px, 4)
        return self.last

    def put(self, fr, t):
        import cv2
        import numpy as np
        im, m = self.read(), self.m
        if im is None:
            return fr
        px = m["px"]
        x0, y0 = int(R.W * m["x"] - px / 2), int(R.H * m["y"] - px / 2)
        a0, b0 = max(0, x0), max(0, y0)
        a1, b1 = min(R.W, x0 + px), min(R.H, y0 + px)
        if a1 <= a0 or b1 <= b0:
            return fr
        vis = min(1.0, max(0.0, (m["e"] - t) / 0.18))
        al = im[..., 3].astype(np.float32) / 255 * vis
        small = cv2.resize(al, (px // 6, px // 6), interpolation=cv2.INTER_AREA)
        sh = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (px, px))
        sh = cv2.warpAffine(sh, np.float32([[1, 0, px * 0.02], [0, 1, px * 0.04]]), (px, px)) * 0.38
        cut = (slice(b0 - y0, b1 - y0), slice(a0 - x0, a1 - x0))
        al, sh, col = al[cut], sh[cut], im[..., :3][cut]
        out = fr.copy()
        roi = out[b0:b1, a0:a1]
        roi = mix(roi, np.zeros_like(roi), sh)
        out[b0:b1, a0:a1] = mix(roi, col.copy(), al)
        return out

    def close(self):
        if self.p:
            self.p.stdout.close()
            self.p.kill()
            self.p.wait()


def mix(a, b, m):
    """a-ның үстіне b, m: 0..1 маска."""
    import cv2
    import numpy as np
    m = np.ascontiguousarray(m, dtype=np.float32)
    return cv2.blendLinear(np.ascontiguousarray(b), np.ascontiguousarray(a), m, 1 - m)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def warp(fr, ang=0, k=1, dx=0, dy=0):
    import cv2
    m = cv2.getRotationMatrix2D((R.W / 2, R.H / 2), ang, k)
    m[0, 2] += dx
    m[1, 2] += dy
    return cv2.warpAffine(fr, m, (R.W, R.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def smear(fr, args):
    """Бірнеше жылжыған кадрдың орташасы: қозғалыс ізі."""
    import numpy as np
    acc = np.zeros(fr.shape, np.uint16)
    for a in args:
        acc += warp(fr, *a)
    return (acc // len(args)).astype(np.uint8)


def edge(person, r):
    """Адамның сыртындағы r пиксельдік жиек."""
    import cv2
    s = cv2.resize(person, (R.W // 3, R.H // 3), interpolation=cv2.INTER_AREA)
    q = max(1, int(r / 3))
    s = cv2.dilate(s, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * q + 1, 2 * q + 1)))
    return cv2.resize(cv2.GaussianBlur(s, (0, 0), 1.0), (R.W, R.H))


def gray(fr, k=1.0):
    import cv2
    g = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
    return cv2.cvtColor(cv2.convertScaleAbs(g, alpha=k), cv2.COLOR_GRAY2RGB)


def rays(st, t):
    """Бренд түсті, айналып тұрған сәулелі фон."""
    import cv2
    import numpy as np
    h, w = R.H // 4, R.W // 4
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.arctan2(y - h * 0.45, x - w / 2) + t * 0.5
    m = np.clip(np.sin(a * 12) * 6 + 0.5, 0, 1)[..., None]
    c = np.float32(R.rgb(st["ekpin"]))
    return cv2.resize((c * (1 - m) + (c * 0.78) * m).astype(np.uint8), (R.W, R.H), interpolation=cv2.INTER_LINEAR)


def fon(kind, fr, person, u, t, st):
    """Адамды сақтап, фонын өзгертеді. u: 0..1 эффект күші."""
    import cv2
    import numpy as np
    if kind == "aqqara":
        bg = gray(fr, 0.8)
    elif kind == "buldyr":
        bg = cv2.resize(cv2.GaussianBlur(cv2.resize(fr, (R.W // 6, R.H // 6), interpolation=cv2.INTER_AREA), (0, 0), 6),
                        (R.W, R.H))
    elif kind == "tus":
        bg = mix(rays(st, t), np.zeros_like(fr), edge(person, 24) * 0.3)
    elif kind == "klon":
        o = fr
        for q in (2, 1):
            for s in (-1, 1):
                d = s * q * 230 * u
                o = mix(o, warp(fr, 0, 1 - 0.06 * q, d, 0), warp(person, 0, 1 - 0.06 * q, d, 0) * (0.8 - 0.25 * q) * min(1, u * 3))
        return mix(o, fr, person)
    else:  # kontur
        o = mix(fr, np.full_like(fr, R.rgb(st["ekpin"])), edge(person, 34 * u + 1))
        o = mix(o, np.full_like(fr, (255, 255, 255)), edge(person, 16 * u + 1))
        return mix(o, fr, person)
    return mix(mix(fr, bg, np.full((R.H, R.W), u, np.float32)), fr, person)


def kadr(kind, fr, u, n, st):
    """Бүкіл кадрға түсетін эффект. u: 0..1 эффект уақыты, n: кадр нөмірі."""
    import cv2
    import numpy as np
    if kind == "zharq":
        k = (1 - u) ** 2
        return cv2.addWeighted(fr, 1 - k, np.full_like(fr, 255), k, 0)
    if kind == "silkinu":
        a = (1 - u) ** 1.5 * 46
        return warp(fr, a * 0.05 * math.sin(n * 2.3), 1 + a / 900, a * math.sin(n * 2.9), a * math.cos(n * 3.7))
    if kind == "soqqy":
        k = 1 + 0.32 * math.exp(-5 * u) * min(1, u * 9)
        g = 0.05 * math.exp(-5 * u)
        return smear(fr, [(0, k + g * i) for i in range(4)])
    if kind in ("aynal", "zhylzhu"):
        # Бірінші жартысы кетеді, екінші жартысы қарсы жақтан келеді: кесілген жерді жасырады.
        f = lambda v: (2 * v * v) if v < 0.5 else -2 * (1 - v) * (1 - v)
        d = min(u, 1 - u) * 0.16 + 0.004
        vs = [f(min(1, max(0, u))) + d * (i / 3 - 1) * 1.2 for i in range(7)]
        if kind == "aynal":
            return smear(fr, [(v * 190, 1.0 + 0.5 * min(u, 1 - u)) for v in vs])
        return smear(fr, [(0, 1, v * R.W * 1.5, 0) for v in vs])
    if kind == "glitch":
        r = np.random.default_rng(n // 2)
        d = int(r.integers(8, 34))
        o = fr.copy()
        o[..., 0] = np.roll(fr[..., 0], d, 1)
        o[..., 2] = np.roll(fr[..., 2], -d, 1)
        for _ in range(int(r.integers(4, 9))):
            y, h = int(r.integers(0, R.H - 220)), int(r.integers(14, 200))
            o[y:y + h] = np.roll(o[y:y + h], int(r.integers(-150, 150)), 1)
        return o
    if kind == "aina":
        q = cv2.resize(fr, (R.W // 2, R.H // 2), interpolation=cv2.INTER_AREA)
        top = np.hstack([q, q[:, ::-1]])
        return np.vstack([top, top])
    if kind == "vhs":
        r = np.random.default_rng(n)
        o = fr.copy()
        o[..., 0] = np.roll(cv2.blur(fr[..., 0], (13, 1)), 7, 1)
        o[..., 2] = np.roll(cv2.blur(fr[..., 2], (13, 1)), -7, 1)
        o[::4] = o[::4] // 4 * 3
        y = (n * 23) % (R.H + 200) - 100
        a, b = max(0, y), min(R.H, y + 90)
        if b > a:
            o[a:b] = np.roll(o[a:b], int(r.integers(20, 60)), 1)
        z = cv2.resize(r.integers(0, 42, (R.H // 3, R.W // 3), dtype=np.uint8), (R.W, R.H))
        return cv2.add(o, cv2.cvtColor(z, cv2.COLOR_GRAY2RGB))
    # kino: жоғары-төменгі қара жолақ және жұмсақ түс
    k = int(R.H * 0.11 * ease(min(u, 1 - u) * 6))
    o = cv2.convertScaleAbs(cv2.addWeighted(fr, 0.8, gray(fr), 0.2, 0), alpha=1.08, beta=-10)
    o[:k] = 0
    o[R.H - k:] = 0
    return o


def art_layers(plan, st, dur):
    """Бастың артындағы ірі жазулар."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    out = []
    for it in plan.get("art", []):
        size, lines = R.fit(it["matin"].upper(), 230, R.W - 60, 3)
        im = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
        d, f = ImageDraw.Draw(im), ImageFont.truetype(R.FONT, size)
        y = R.H * float(it.get("biiktik", 0.24)) - len(lines) * size * 0.55
        for ln in lines:
            d.text((R.W / 2, y), ln, font=f, anchor="ma", fill=R.rgb(st["ekpin"] if it.get("ekpin") else "#FFFFFF") + (255,))
            y += size * 1.1
        a = np.asarray(im)
        out.append((float(it["s"]), min(float(it["e"]), dur), a[..., :3].copy(), a[..., 3].astype(np.float32) / 255))
    return out


def sal(src, chain, plan, st, out, dur, preview=False):
    """Видеоны кадрлап өңдеп, эффектілер мен 3D заттарды салады. Дыбыссыз файл шығарады."""
    import cv2
    import numpy as np
    W, H, FPS = R.W, R.H, R.FPS
    arts, eff = art_layers(plan, st, dur), tizim(plan)
    objs = [Zat(m) for m in zattar(plan, st, dur, preview)]
    kl = klod().Klod(plan, st, dur)
    need = arts or any(TURI[x["turi"]][1] for x in eff) or any(o.m["artynda"] for o in objs)
    seg, prev, frozen, n = R.segmenter() if need and not kl.on else None, None, {}, 0
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-an", "-vf", chain + ",format=rgb24",
                            "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                            "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-vf",
                            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "12", out], stdin=subprocess.PIPE)
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = n / FPS
        n += 1
        A = [x for x in arts if x[0] <= t < x[1]]
        E = [x for x in eff if x["s"] <= t < x["e"]]
        Z = [o for o in objs if o.m["s"] <= t < o.m["e"]]
        K = kl.qazir(t)
        if not (A or E or Z or K):
            prev = None
            enc.stdin.write(buf)
            continue
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        stop = next((x for x in E if x["turi"] == "katyru"), None)
        if stop:
            fr = frozen.setdefault(id(stop), fr.copy())
        person = None
        if kl.on and need or K:
            person = kl.bol(fr)
        elif A or any(TURI[x["turi"]][1] for x in E) or any(o.m["artynda"] for o in Z):
            m = seg(fr)
            prev = m if prev is None else 0.65 * m + 0.35 * prev
            big = cv2.GaussianBlur(cv2.resize(prev.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 2)
            person = np.clip((big - 0.35) / 0.4, 0, 1)
        else:
            prev = None
        if stop:  # стоп-кадр: фон қарайып, адам ақ жиекті стикерге айналады
            u = ease((t - stop["s"]) / 0.22) * ease((stop["e"] - t) / 0.15)
            k = 1 + 0.07 * u
            pr, big = warp(person, 0, k), warp(fr, 0, k)
            o = mix(fr, gray(fr, 0.55), np.full((H, W), u, np.float32))
            o = mix(o, np.full_like(fr, 255), edge(pr, 20 * u + 1) * u)
            fr, person = mix(o, big, pr), pr
        for x in E:
            if TURI[x["turi"]][1] and x is not stop:
                fr = fon(x["turi"], fr, person, ease((t - x["s"]) / 0.3) * ease((x["e"] - t) / 0.25), t, st)
        if K:
            fr, person = kl.arty(fr, person, t)
        back = [o for o in Z if o.m["artynda"]]
        if A or back:
            o = fr
            for s, e, col, al in A:
                o = mix(o, col, al * min(1, (t - s) / 0.2 + 0.05, max(0, (e - t) / 0.2)))
            for z in back:
                o = z.put(o, t)
            fr = mix(o, fr, person)
        for z in Z:
            if not z.m["artynda"]:
                fr = z.put(fr, t)
        if K:
            fr = kl.aldy(fr, t)
        for x in E:
            if not TURI[x["turi"]][1]:
                fr = kadr(x["turi"], fr, (t - x["s"]) / (x["e"] - x["s"]), n, st)
        enc.stdin.write(np.ascontiguousarray(fr).tobytes())
    enc.stdin.close()
    kl.close()
    if seg:
        seg.close()
    for o in objs:
        o.close()
    if dec.wait() or enc.wait() or not n:
        R.die("эффектілерді салу сәтсіз аяқталды")
