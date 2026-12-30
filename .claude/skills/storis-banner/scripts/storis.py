#!/usr/bin/env python3
"""Kundyz сторис пен баннер: JSON жоспардан дайын PNG. Canva да, сурет құралы да керек емес.
  storis.py ulgi                      дайын үлгілердің тізімі
  storis.py zhasa JOSPAR.json         PNG жасайды (Дайын/ ішіне, нұсқа нөмірі өзі өседі)
  storis.py tekseru                   керек құралдар бар ма
"""
import colorsys, glob, html, json, os, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIL = HERE.parent
JOBA = SKIL.parents[2]
OLSHEM = {"storis": (1080, 1920), "post": (1080, 1350), "kvadrat": (1080, 1080), "keng": (1920, 1080)}
RUQSAT = re.compile(r"[\u0020-\u007E\u00A0-\u00FF\u0401\u0406\u0410-\u044F\u0451\u0456ӘәҒғҚқҢңӨөҰұҮүҺһ№₸₽€–—•…“”„‘’\n]")
# Дайын фотолардың әдепкі орналасуы: (карточкадағы ені %, x, y)
KADR = {"iis.jpg": ("73%", "104%", "100%"), "diagramma.jpg": ("74%", "50%", "24px"), "toi.jpg": ("100% 100%", "0", "0"),
        "jihaz.jpg": ("cover", "50%", "48%"), "at.jpg": ("cover", "50%", "45%"), "portret.jpg": ("cover", "50%", "18%")}

# Бренд түсіне боялатын дайын суреттер (адам мен интерьер боялмайды)
BOYALADY = ("diagramma.jpg", "iis.jpg", "iis_tik.jpg")


def die(m):
    sys.exit("ҚАТЕ: " + m)


def h(t):
    return html.escape(str(t or ""))


def ekpin(t):
    return re.sub(r"\*(.+?)\*", r"<b>\1</b>", h(t))


def hex2(c):
    c = str(c).lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        die("түс #RRGGBB түрінде болсын, мысалы #E8141E: " + c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, k):
    return tuple(round(x * (1 - k) + y * k) for x, y in zip(a, b))


def css(c):
    return "#%02x%02x%02x" % c


def jaryq(c):
    v = [x / 255 / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def tuster(j):
    t = j.get("tus") or {}
    n = hex2(t.get("negizgi", "#E8141E"))
    a = hex2(t["ashyq"]) if t.get("ashyq") else ((255, 48, 56) if n == (232, 20, 30) else mix(n, (255, 255, 255), .14))
    q = hex2(t["qoiu"]) if t.get("qoiu") else ((42, 5, 8) if n == (232, 20, 30) else mix(n, (0, 0, 0), .82))
    b = (0, 0, 0)
    qyr = ",".join("%dpx %dpx %s" % (round(i * .5), i, css(mix(n, b, .34 + i * .022))) for i in range(1, 15))
    v = {"n": n, "a": a, "q": q, "a2": mix(a, (255, 255, 255), .34), "n2": mix(n, b, .17), "n3": mix(n, b, .28),
         "n4": mix(n, b, .46), "n5": mix(n, b, .6)}
    ust = "#ffffff" if 1.05 / (jaryq(n) + .05) >= 2.6 else "#141012"
    s = ";".join("--%s:%s" % (k, css(c)) for k, c in v.items())
    s += ";--ar:%d,%d,%d;--nr:%d,%d,%d;--ust:%s;--qyr:%s,10px 26px 24px #000,0 0 70px rgba(%d,%d,%d,.55)" % (*a, *n, ust, qyr, *n)
    return n, s


def boya(src, n, tmp):
    """Дайын қызыл фонды бренд түсіне бояйды."""
    if n == (232, 20, 30):
        return src
    import numpy as np
    from PIL import Image
    hh, ss, vv = colorsys.rgb_to_hsv(*[x / 255 for x in n])
    im = np.array(Image.open(src).convert("HSV")).astype(int)
    im[..., 0] = (im[..., 0] + round((hh - .992) * 255)) % 256
    im[..., 1] = (im[..., 1] * min(1, ss / .9)).astype(int)
    out = Path(tmp) / ("boyau_" + Path(src).name.rsplit(".", 1)[0] + ".png")
    Image.fromarray(im.clip(0, 255).astype("uint8"), "HSV").convert("RGB").save(out)
    return out


class Bet:
    def __init__(self, j, dir_, tmp):
        self.j, self.dir, self.tmp = j, dir_, tmp
        self.n, self.vars = tuster(j)

    def fail(self, ath):
        for p in (Path(self.dir) / ath, Path.cwd() / ath, JOBA / ath, JOBA / "Бастапқы" / ath, SKIL / "suret" / ath):
            if p.is_file():
                return p.resolve()
        die("сурет табылмады: %s (жобаға жүктеңіз не атын тексеріңіз)" % ath)

    def foto(self, ath, fokus=None, cls="ph", karta=True):
        p, src = self.fail(ath), None
        if p.parent == SKIL / "suret" and p.name in BOYALADY:
            src = Path(boya(p, self.n, self.tmp))
        sz, x, y = KADR.get(p.name, ("cover", "50%", "50%")) if karta and p.parent == SKIL / "suret" else ("cover", "50%", "50%")
        if fokus:
            x, y = ("%g%%" % (float(v) * 100) for v in fokus)
        return '<div class="%s" style="background-image:url(%s);background-size:%s;background-position:%s %s"></div>' % (
            cls, h((src or p).as_uri()), sz, x, y)

    def logo(self, st=""):
        l = self.j.get("logo") or {}
        if not (l.get("qalyn") or l.get("jinishke")):
            return ""
        b = '<div class="b"><i></i><span>%s</span><i></i></div>' % h(l["asty"]) if l.get("asty") else ""
        return '<div class="logo" style="%s"><div class="a" data-fit="w"><b>%s</b> %s</div>%s</div>' % (st, h(l.get("qalyn")), h(l.get("jinishke")), b)

    def taqyryp(self, x, y, w, hh, j=""):
        t = "".join("<span>%s</span>" % h(s) for s in str(self.j.get("taqyryp") or die("taqyryp жазылмаған")).split("\n"))
        return '<div class="title" data-w="%d" data-h="%d" data-j="%s" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx"><div class="d">%s</div><div class="t">%s</div></div>' % (w, hh, j, x, y, w, hh, t, t)

    def lenta(self, W, H, tomen=True):
        t = str(self.j.get("lenta") or "").strip(" •")
        if not t:
            return ""
        s = '<div class="rz" style="left:%dpx;top:150px;transform:rotate(-24deg)"></div>' % (W - 520) if tomen else ""
        s += '<div class="rb" data-c="417" data-t="%s" style="left:%dpx;top:92px"><span></span></div>' % (h(t), W - 560)
        if tomen:
            s += '<div class="rz" style="left:-430px;top:%dpx;transform:rotate(-20deg)"></div>' % (H - 160)
            s += '<div class="rb" data-c="485" data-t="%s" style="left:-340px;top:%dpx"><span></span></div>' % (h(t), H - 148)
        return s

    def karta(self, c, x, y, rot):
        t, m, b = c.get("turi", "suret"), h(c.get("matin")), c.get("batyrma")
        def_ = {"video": "at.jpg", "sait": "jihaz.jpg", "banner": "iis.jpg", "shaqyrtu": "toi.jpg", "esep": "diagramma.jpg", "suret": "portret.jpg"}
        if t not in def_:
            die("карточканың turi өрісі: " + ", ".join(def_))
        f = self.foto(c.get("suret") or def_[t], c.get("fokus"))
        u = "<u data-fit='w'>%s</u>" % h(b) if b else ""
        ish = {"video": ("", '<div class="play"></div>'), "suret": ("", ""),
               "sait": ("site", '<b data-fit="h">%s</b>%s' % (m, u)), "banner": ("bn", '<b data-fit="h">%s</b>%s' % (m, u)),
               "esep": ("p", '<b data-fit="w">%s</b>' % m),
               "shaqyrtu": ("w", '<p class="a" data-fit="w">%s</p><p class="b" data-fit="w">%s</p><p class="e" data-fit="w">%s</p>' % (h(c.get("joghary")), m, h(c.get("tomen"))))}[t]
        bg = ' style="background:#040303"' if t == "esep" else ""
        return '<div class="c" style="left:%dpx;top:%dpx;transform:rotate(%gdeg)"><div class="l" data-fit="w">%s</div><div class="k %s"%s>%s%s</div></div>' % (
            x, y, rot, h(c.get("aty")), ish[0], bg, f, ish[1])

    def telefon(self):
        t = self.j.get("telefon") or {}
        if t.get("ekran"):
            p = self.fail(t["ekran"])
            fx, fy = t.get("fokus", [.5, 0])
            ish, st = "", "background-image:url(%s);background-position:%g%% %g%%" % (h(p.as_uri()), fx * 100, fy * 100)
        else:
            b, st = t.get("banner") or {}, ""
            f = b.get("suret") or "iis.jpg"
            ph = self.foto(f, b.get("fokus"), karta=False)
            if f == "iis.jpg":
                ph = ph.replace("background-size:cover;background-position:50% 50%", "background-size:330px;background-position:50% 100%")
            ish = ('<div class="hd" data-fit="w">%s</div><div class="q" data-fit="h">%s</div><div class="r" data-fit="h">%s</div><div class="ban">%s<b data-fit="h">%s</b></div>'
                   '<div class="inp" data-fit="w">%s<i><svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M9 16V2M3 8l6-6 6 6"/></svg></i></div><div class="home"></div>') % (
                h(t.get("bas", "Claude")), h(t.get("suraq")), h(t.get("jauap", "Дайын:")), ph, h(b.get("matin")), h(t.get("engizu", "Не жасаймыз?")))
        x = '<div class="bez"><div class="scr" style="%s"><div class="isl"></div>%s</div></div>' % (st, ish)
        return '<div class="rw"><div class="phone">%s</div></div><div class="cont"></div><div class="phone" id="ph">%s</div>' % (x, x)

    def storis(self):
        """Телефон + карточкалар композициясы, тек 1080x1920."""
        j = self.j
        fon = self.fail(j["fon"]) if j.get("fon") else boya(SKIL / "suret" / "fon.jpg", self.n, self.tmp)
        s = '<div class="bgi" style="background-image:url(%s);background-size:cover;background-position:50%%"></div><div class="shade"></div><div class="glow"></div>' % h(Path(fon).as_uri())
        t = str(j.get("taqyryp") or "")
        if len(t) <= 15:  # қысқа тақырып бір жолда ірі шығады
            j = self.j = {**j, "taqyryp": t.replace("\n", " ")}
        s += self.lenta(1080, 1920) + self.logo() + self.taqyryp(50, 287, 980, 205)
        s += self.joly(1080)
        s += self.telefon()
        for jaq, x, r in (("sol", (42, 32, 42), (-4, 3, -3)), ("ong", (748, 758, 748), (4, -3, 3))):
            k = j.get(jaq) or []
            if len(k) > 3:
                die("бір жағында 3 карточкадан артық болмайды")
            ys = {1: [900], 2: [750, 1050], 3: [640, 900, 1160]}.get(len(k), [])
            s += "".join(self.karta(c, x[i], ys[i], r[i]) for i, c in enumerate(k))
        t = j.get("tomen") or []
        if t:
            a, b = (t + [""])[:2] if len(t) > 1 else ("", t[0])
            s += '<div class="bot">%s%s</div>' % ('<div class="a" data-fit="w">%s</div>' % h(a) if a else "", '<div class="b" data-fit="w">%s</div>' % h(b))
        return s, ""

    def joly(self, W, y0=0):
        j, s = self.j, ""
        if j.get("qoljazba"):
            s += '<div class="script" data-fit="w" style="right:63px;top:%dpx;max-width:640px">%s</div>' % (y0 + 388, h(j["qoljazba"]))
        if j.get("asty"):
            s += '<div class="sub" data-fit="w" style="left:60px;width:%dpx;top:%dpx;text-align:center;white-space:nowrap">%s</div>' % (W - 120, y0 + 567, ekpin(j["asty"]))
        return s

    def banner(self, fmt):
        """Бір ірі фото + тақырып + батырма, төрт өлшемге де."""
        j, (W, H) = self.j, OLSHEM[fmt]
        ath = j.get("suret") or "iis_tik.jpg"
        p = self.fail(ath)
        if p.parent == SKIL / "suret" and p.name in BOYALADY:
            p = Path(boya(p, self.n, self.tmp))
        fk = (j.get("fokus_format") or {}).get(fmt) or j.get("fokus") or [.5, .4]
        img = "background-image:url(%s);background-position:%g%% %g%%" % (h(p.as_uri()), fk[0] * 100, fk[1] * 100)
        bat, bag, bai = j.get("batyrma"), j.get("bagha"), j.get("bailanys")
        s = ""
        if fmt in ("storis", "post"):
            y0 = 0 if fmt == "storis" else -120
            k = float((j.get("olshem_format") or {}).get(fmt) or 1)
            if k < 1:  # фотоны кішірейту: шеттері фонға сіңіп кетеді
                w = round(W * max(k, .5))
                s += '<div style="inset:0;background:radial-gradient(ellipse at 50% 62%,rgba(var(--nr),.45),var(--q) 50%,#050203 90%)"></div>'
                s += '<div class="foto" style="left:%dpx;top:0;width:%dpx;height:%dpx;%s;-webkit-mask:linear-gradient(90deg,transparent,#000 16%%,#000 84%%,transparent)"></div>' % ((W - w) // 2, w, H, img)
            else:
                s += '<div class="foto" style="inset:0;%s"></div>' % img
            s += '<div style="inset:0;background:linear-gradient(#000d,#000a %dpx,transparent %dpx,transparent %dpx,#000b)"></div>' % (560 + y0, 800 + y0, H - 480)
            s += self.lenta(W if fmt == "storis" else W + 60, H, fmt == "storis") + self.logo("top:%dpx" % (74 if fmt == "storis" else 44))
            s += self.taqyryp(50, 287 + y0, 980, 205) + self.joly(W, y0)
            y = H - (258 if fmt == "storis" else 56)
            if bai:
                y -= 34; s += '<div class="bail" data-fit="w" style="left:90px;width:900px;top:%dpx;text-align:center">%s</div>' % (y, h(bai)); y -= 22
            if bat:
                y -= 96; s += '<div class="btn" data-fit="w" style="left:200px;width:680px;top:%dpx">%s</div>' % (y, h(bat)); y -= 14
            if bag:
                y -= 102; s += '<div class="bagha" data-fit="w" style="left:90px;width:900px;top:%dpx;text-align:center">%s</div>' % (y, h(bag))
            return s, ""
        L, tw = (56, 540) if fmt == "kvadrat" else (96, 900)
        fw = 640 if fmt == "kvadrat" else 1000
        s += '<div style="inset:0;background:radial-gradient(ellipse at 75%% 60%%,rgba(var(--nr),.5),var(--q) 45%%,#050203 85%%)"></div>'
        s += '<div class="foto" style="right:0;top:0;width:%dpx;height:%dpx;%s;-webkit-mask:linear-gradient(90deg,transparent,#000 34%%)"></div>' % (fw, H, img)
        s += self.lenta(W, H, False) + self.logo("left:%dpx;top:62px;width:%dpx" % (L, tw))
        soz = str(j.get("taqyryp") or "")
        if "\n" not in soz and 2 <= len(soz.split()) <= 4:  # бүйірлік макетте екі жол жақсы толады
            w = soz.split()
            i = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
            soz = " ".join(w[:i]) + "\n" + " ".join(w[i:])
        j = self.j = {**j, "taqyryp": soz}
        n = soz.count("\n") + 1
        th = (330 if n > 1 else 190) if fmt == "kvadrat" else ((270 if j.get("qoljazba") else 330) if n > 1 and bag else 430 if n > 1 else 270)
        y = 215
        s += self.taqyryp(L, y, tw, th, "sol"); y += th
        if j.get("qoljazba"):
            s += '<div class="script" data-fit="w" style="left:%dpx;top:%dpx;max-width:%dpx;font-size:%dpx">%s</div>' % (L + tw * .2, y - 58, tw * .85, 120 if fmt == "kvadrat" else 146, h(j["qoljazba"])); y += 85 if fmt == "kvadrat" else 105
        else:
            y += 14 if fmt == "kvadrat" else 26
        if j.get("asty"):
            s += '<div class="sub" data-fit="h" style="left:%dpx;width:%dpx;top:%dpx;max-height:%dpx;font-size:%dpx">%s</div>' % (L, tw - 40, y + 20, 96 if fmt == "kvadrat" else 126, 37 if fmt == "kvadrat" else 50, ekpin(j["asty"]))
        y = H - 62
        if bai:
            y -= 34; s += '<div class="bail" data-fit="w" style="left:%dpx;width:%dpx;top:%dpx">%s</div>' % (L, tw, y, h(bai)); y -= 22
        if bat:
            y -= 96; s += '<div class="btn" data-fit="w" style="left:%dpx;width:%dpx;top:%dpx">%s</div>' % (L, min(tw - 60, 560), y, h(bat)); y -= 14
        if bag:
            y -= 102; s += '<div class="bagha" data-fit="w" style="left:%dpx;width:%dpx;top:%dpx">%s</div>' % (L, tw, y, h(bag))
        return s, "sol-j"


def matinder(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("suret", "fon", "ekran", "turi", "tus", "format", "aty_fail"):
                yield from matinder(v)
    elif isinstance(x, list):
        for v in x:
            yield from matinder(v)


def shot_ashu(pw):
    err = None
    for opt in ({}, {"channel": "chrome"}, {"channel": "chromium"}):
        try:
            return pw.chromium.launch(**opt)
        except Exception as e:
            err = e
    die("браузер ашылмады, bash setup.sh іске қосыңыз: %s" % str(err)[:300])


def zhasa(fail):
    try:
        from PIL import Image
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        die("құрал жоқ (%s): bash setup.sh" % e.name)
    try:
        j = json.loads(Path(fail).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        die("жоспар оқылмады: %s" % e)
    turi = j.get("turi", "storis")
    if turi not in ("storis", "banner"):
        die("turi: storis (телефонмен) не banner (бір фотомен)")
    fmt = j.get("format") or ["storis"]
    fmt = [fmt] if isinstance(fmt, str) else fmt
    for f in fmt:
        if f not in OLSHEM:
            die("format: " + ", ".join(OLSHEM))
    if turi == "storis" and fmt != ["storis"]:
        die("телефонды макет тек сторис өлшемінде. Басқа өлшемге turi: banner қолданыңыз")
    qate = sorted({c for t in matinder(j) for c in t if not RUQSAT.match(c)})
    if qate:
        print("ТҮЗЕТУ КЕРЕК: қаріпте жоқ таңбалар (эмодзи не басқа): " + " ".join(qate))
    daiyn = JOBA / "Дайын"
    daiyn.mkdir(exist_ok=True)
    aty = Path(fail).stem
    bar = [int(m.group(1)) for p in glob.glob(str(daiyn / "*.png")) if (m := re.fullmatch(re.escape(aty) + r"_\w+?_v(\d+)\.png", os.path.basename(p)))]
    v, bad = max(bar, default=0) + 1, len(qate)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        br = shot_ashu(pw)
        st = (HERE / "maket.css").read_text(encoding="utf-8").replace("FONTS", (SKIL / "fonts").as_uri())
        for f in fmt:
            W, H = OLSHEM[f]
            bet = Bet(j, Path(fail).resolve().parent, tmp)
            ish, cls = bet.storis() if turi == "storis" else bet.banner(f)
            p = Path(tmp) / (f + ".html")
            p.write_text('<!DOCTYPE html><html lang="kk"><meta charset="utf-8"><style>%s</style><body style="width:%dpx;height:%dpx"><div id="s" class="%s" style="width:%dpx;height:%dpx;%s">%s</div>' % (st, W, H, cls, W, H, bet.vars, ish), encoding="utf-8")
            g = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
            g.goto(p.as_uri())
            for e in g.evaluate("(%s)()" % (HERE / "maket.js").read_text(encoding="utf-8").split("\n", 1)[1].rstrip().rstrip(";")):
                bad += 1
                print("ТҮЗЕТУ КЕРЕК (%s): %s" % (f, e))
            x2 = Path(tmp) / "x2.png"
            g.screenshot(path=str(x2))
            g.close()
            out = daiyn / ("%s_%s_v%d.png" % (aty, f, v))
            Image.open(x2).convert("RGB").resize((W, H), Image.LANCZOS).save(out)
            print("✓ %s (%dx%d)" % (out.relative_to(JOBA), W, H))
        br.close()
    print("ДАЙЫН. Енді PNG-ні ашып, көзбен қарап шық." if not bad else "PNG шықты, бірақ %d жерін түзету керек." % bad)
    return 1 if bad else 0


def main():
    a = sys.argv[1:]
    if a[:1] == ["zhasa"] and len(a) == 2:
        sys.exit(zhasa(a[1]))
    if a == ["ulgi"]:
        for p in sorted((SKIL / "mysal").glob("*.json")):
            print(p.relative_to(JOBA), "—", json.loads(p.read_text(encoding="utf-8")).get("sipat", ""))
        return
    if a == ["tekseru"]:
        try:
            import PIL
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                shot_ashu(pw).close()
        except ImportError as e:
            die("құрал жоқ (%s): bash setup.sh" % e.name)
        print("ДАЙЫН")
        return
    sys.exit(__doc__)


main()
