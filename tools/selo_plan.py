"""План села й блок дворів для сторінки «Двір і господарство» (13.12.2026, прохання Дена, п. 12:
«і карту і гарний блок села — кожну хату, хто в ній; зручно для візуального читання і контролю»).

Дані — state/mayno.json → selo.dvory.riadky (тріска дворів). План у масштабі (1 px = 2,5 м): русла Бугу й
Синюхи — з OpenStreetMap (через Firecrawl, провайдер overpass-api-de, 14.12.2026), ODbL. Розстановка хат — [МОДЕЛЬ]:
книга каже лише дещо (двір Ансіли — на краю, за сто кроків від братового; Мерилин — при ньому з боку старої
землянки; Гайнин — «за тином»; «з-під кручі»; «над річкою»; «дальній кут»), решту ставимо, щоб читалось.
Торкни хату чи картку — вікно з усім рядком тріски.
"""
import html
import math
import random
import re

from karty_hud import DEFS, PAP, PAP2, INK, INK2, VODA, VODA2, LIS, LIS2, POLE, CHERV, ZOL, zhvyvyty, gladko, napys, troiandа, masshtab, obhortka, OSM

e = html.escape

STATOK = {1: ("голод", "#9C3B2E"), 2: ("бідний", "#C27A4A"), 3: ("середній", "#C9AE6C"), 4: ("заможний", "#8E9A62"), 5: ("багатий", "#5E7F4F")}

# --- Точна основа плану (14.12.2026, Ден: «карта художня, а треба точна, з художніми елементами, особливо двору й села»).
# Русла — середні лінії Південного Бугу й Синюхи з OpenStreetMap (© учасники OpenStreetMap, ODbL), вибрані 14.12.2026
# у вікні 48,025–48,06° пн. ш., 30,80–30,87° сх. д. Сучасні русла; у IV ст. берег міг стояти трохи інакше [?].
# (пн. ш., сх. д.); Буг — з пд. зх. угору до гирла Синюхи, далі на пд. сх.; Синюха — із заходу до гирла.
BUG_VERKH = [(48.0252, 30.8253), (48.0278, 30.8265), (48.0301, 30.8274), (48.0326, 30.8307), (48.0341, 30.8340),
             (48.0357, 30.8362), (48.0390, 30.8368), (48.0408, 30.8375), (48.0419, 30.8387), (48.0432, 30.8407), (48.0446, 30.8422),
             (48.0468, 30.8442), (48.0482, 30.8462), (48.0490, 30.8480), (48.0494, 30.8493)]
BUG_NYZ = [(48.0494, 30.8493), (48.0491, 30.8500), (48.0485, 30.8515), (48.0476, 30.8536), (48.0466, 30.8565),
           (48.0450, 30.8609), (48.0441, 30.8625), (48.0430, 30.8637), (48.0414, 30.8645), (48.0400, 30.8653),
           (48.0383, 30.8661), (48.0365, 30.8673), (48.0355, 30.8682)]
SYN = [(48.0593, 30.8247), (48.0578, 30.8251), (48.0560, 30.8258), (48.0554, 30.8262), (48.0549, 30.8270), (48.0547, 30.8278), (48.0545, 30.8299), (48.0543, 30.8315), (48.0539, 30.8334),
       (48.0528, 30.8371), (48.0520, 30.8398), (48.0515, 30.8416), (48.0512, 30.8430), (48.0509, 30.8449),
       (48.0505, 30.8467), (48.0502, 30.8477), (48.0497, 30.8488), (48.0494, 30.8493)]
BUG_VGORU = BUG_VERKH[::-1]            # від гирла Синюхи вгору по Бугу (пд. зх.) — уздовж цього берега стоїть село
LON0, LAT0 = 30.8300, 48.0560          # лівий верхній кут плану
MX, MY = 74430.0, 111200.0             # метрів в одному градусі довготи (на 48° пн. ш.) і широти
KPX = 0.40                             # пікселів на метр: 1 px = 2,5 м
W_S, H_S = 680, 800                    # полотно = 1700 × 2000 м
SHYR_BUG, SHYR_SYN = 110, 45           # ширина русла, м [≈ сучасна]


def m_xy(lat, lon):
    """(пн. ш., сх. д.) → метри від лівого верхнього кута (x — на схід, y — на південь)."""
    return ((lon - LON0) * MX, (LAT0 - lat) * MY)


def px(xm, ym):
    return (xm * KPX, ym * KPX)


def _bereh(lin, s, d):
    """Точка за s м униз по руслу від початку лінії й за d м убік від середини русла (d > 0 — лівий берег, тобто на пн. сх.)."""
    pts = [m_xy(*q) for q in lin]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        l = math.dist((x1, y1), (x2, y2))
        if s <= l:
            ux, uy = (x2 - x1) / l, (y2 - y1) / l
            return (x1 + ux * s + uy * d, y1 + uy * s - ux * d)
        s -= l
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    l = math.dist((x1, y1), (x2, y2))
    ux, uy = (x2 - x1) / l, (y2 - y1) / l
    return (x2 + ux * s + uy * d, y2 + uy * s - ux * d)


def bp(s, d):
    """Точка в px: s м угору по Бугу від гирла Синюхи, d м від середини русла вглиб нашого (лівого, пн. зх.) берега."""
    return px(*_bereh(BUG_VGORU, s, -d))


# Де стоїть двір: (a, b) — a метрів угору по Бугу від точки за 400 м від гирла Синюхи, b метрів від середини русла вглиб лівого берега,
# тобто в кут між Бугом і Синюхою (вихідні дані 355: «лівий берег Бугу, західний берег Синюхи, біля самого гирла»;
# виправлено 14.12.2026 — раніше план ставив село на схід від Синюхи, на місце Ольвіополя).
# З книги [запис]: двір Ансіли — на краю села, за сто кроків (≈75 м) від братового; Мерилин — при ньому, з боку старої
# землянки; Гайнин — за тином; «з-під кручі» — під кручею над водою; «над річкою» — двір з бугаєм; дальній кут — далеко
# від Ансіли; три балки, діброва й луки — «над Синюхою» (розд. 7), поле поховань — «над Бугом», до Бугу ходять митися «біля броду»
# (розд. 250). Біля самого гирла кут між ріками — лише 150–250 м, тому двори починаються за 400 м від гирла. Решта — [МОДЕЛЬ]: черняхівські села тяглися ланцюжком уздовж краю тераси,
# двори за 40–100 м один від одного (поселення завдовжки 1–2 км).
MISTSE_M = {8: (20, 330), 14: (90, 425), 6: (60, 190), 5: (130, 255), 7: (175, 360),
            11: (220, 150), 10: (280, 78), 20: (320, 160), 17: (405, 150), 15: (495, 160), 9: (585, 145),
            19: (265, 285), 18: (365, 280), 16: (465, 285), 13: (560, 280), 12: (650, 300),
            1: (795, 200), 3: (761, 157), 4: (830, 172), 2: (786, 274)}
# 1–4 узгоджено з планом двору (рецензія 14.12.2026): Дагамундів — ≈75 м на пн. зх. («сто кроків», розд. 2),
# Гайнин (Сванилин) — за тином ≈55 м на схід, Мерилин — ≈45 м на південь; Буг і круча — на пд. сх.


# Де книга сама каже, де двір (край, «за сто кроків», «при ньому», «за тином», дальній кут, «з-під кручі», «над річкою»);
# решта — поставлено нами, на плані їхній кружок з пунктирним краєм.
VIDOMO = {1, 2, 3, 4, 5, 6, 7, 8, 14, 10, 11}


def kryn():
    """Криниця — коло Дагамундового (батьківського) двору, на пн. зх. від нього [МОДЕЛЬ]."""
    x, y = mistse(2)
    return (x - 10, y - 10)


def vid_dvoru_ansily():
    """Відстані й напрямки від двору Ансіли (план села) — для плану двору, щоб обидва плани казали те саме."""
    a = mistse(1)

    def m(q):
        return math.hypot(q[0] - a[0], q[1] - a[1]) / KPX

    def strilka(q):
        k = math.degrees(math.atan2(-(q[1] - a[1]), q[0] - a[0])) % 360
        return "→↗↑↖←↙↓↘"[int(((k + 22.5) % 360) // 45)]
    bug = min((bp(s, 0) for s in range(300, 1500, 5)), key=m)
    kruch = min((bp(s, 111) for s in range(380, 1480, 5)), key=m)
    out = {"dahamund": mistse(2), "hayna": mistse(3), "meryla": mistse(4), "kryn": kryn(), "bug": bug, "kruch": kruch}
    return {k: (strilka(v), int(round(m(v) / 5) * 5)) for k, v in out.items()}


def mistse(n):
    """Двір у прямій рамці вздовж берега: a м угору по Бугу від точки за 400 м від гирла, b м углиб берега
    (на цій ділянці Буг майже прямий; так хати не стискаються на вигині)."""
    a, b = MISTSE_M[n]
    (x0, y0), (x1, y1) = bp(400, 0), bp(1200, 0)
    l = math.dist((x0, y0), (x1, y1))
    ux, uy = (x1 - x0) / l, (y1 - y0) / l
    vx, vy = -uy, ux                    # углиб лівого берега (на пн. зх.)
    return (x0 + (ux * a + vx * b) * KPX, y0 + (uy * a + vy * b) * KPX)


def korotko(dvir):
    """Підпис хати на плані — ім'я двору з тріски («Ґудилубів», «Мерили»), без пояснень у дужках."""
    return re.split(r" — | \(", dvir or "")[0].strip()


def hata(o, x, y, n, st, holovna=False, rnd=None):
    """Двір: тин, город, хата під стріхою, номер. Хата ≈2–3× більша за масштаб, щоб її було видно."""
    kol = STATOK.get(st, ("?", "#999"))[1]
    s = .66 if holovna else .58
    rnd = rnd or random.Random(n)
    o.append(f'<ellipse cx="{x - 3:.1f}" cy="{y + 2:.1f}" rx="{15 * s + 6:.1f}" ry="{9 * s + 4:.1f}" fill="{POLE}" opacity=".35" '
             f'stroke="{INK2}" stroke-width=".55" stroke-dasharray="1 1.4"/>')
    gx, gy = x - 13 * s - 4, y - 2
    o.append(f'<g opacity=".7">' + "".join(f'<path d="M{gx - 4:.1f} {gy + k * 2.2:.1f} h7" stroke="{LIS}" stroke-width=".7"/>' for k in range(4)) + "</g>")
    o.append(f'<g transform="translate({x:.1f} {y:.1f}) scale({s})">'
             f'<ellipse cx="0" cy="7" rx="15" ry="4.5" fill="{INK}" opacity=".14"/>'
             f'<path d="M-11 6 v-9 l11 -9 l11 9 v9 z" fill="{kol}" stroke="{INK}" stroke-width="1.1"/>'
             f'<path d="M-13 -2 l13 -11 l13 11" fill="none" stroke="{ZOL}" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M-9 -3.5 l9 -7.5 M-4 -3 l4 -3.6 M4 -3 l-4 -3.6 M9 -3.5 l-9 -7.5" stroke="{INK2}" stroke-width=".5" opacity=".6"/>'
             f'<rect x="-2.5" y="0" width="5" height="6" fill="{INK}" opacity=".55"/>'
             f'<path d="M5 -9 v-5 h2.4 v3" fill="{INK2}" stroke="{INK}" stroke-width=".5"/></g>')
    bx, by = x + 9 * s + 5, y - 9 * s - 4
    r = 6.4 if holovna else 5.4
    o.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r}" fill="{PAP}" stroke="{CHERV if holovna else INK}" stroke-width="{.8 if n in VIDOMO else 1.1}"{"" if n in VIDOMO else ' stroke-dasharray="1.8 1.4"'}/>'
             f'<text x="{bx:.1f}" y="{by + r * .4:.1f}" text-anchor="middle" class="b" style="--s:{r * 1.25:.1f}">{n}</text>')
    return (x - 15 * s - 6, min(y - 12 * s - 6, by - r - 1), bx + r + 1, y + 9 * s + 4)


def z_ryadka(r):
    st = r.get("statok")
    nz = STATOK.get(st, ("?", ""))[0]
    rows = [("Хто", r.get("hto")), ("Що мають", r.get("maiut")), ("Статок", f"{st} з 5 — {nz}"), ("Руки", r.get("ruky")),
            ("Лінія / ремесло", r.get("liniia")), ("Тягло", r.get("tiahlo")), ("Хід року", r.get("khid")), ("Розділи", r.get("rozd")),
            ("Звідки кидок", r.get("dzherelo_kydka"))]
    return "\n".join(f"{k}: {v}" for k, v in rows if v not in (None, ""))


def _rusla(o, rnd):
    """Буг і Синюха в масштабі: заплава, вода з брижами, берегова лінія. Повертає лінії рік у px."""
    out = {}
    for nazva, lin, shyr in (("Синюха", SYN, SHYR_SYN), ("Буг", BUG_VERKH + BUG_NYZ[1:], SHYR_BUG)):
        P = zhvyvyty([px(*m_xy(*q)) for q in lin], rnd, 1.6, 9)
        d = gladko(P)
        w = shyr * KPX
        o.append(f'<path d="{d}" fill="none" stroke="{VODA2}" stroke-width="{w + 22:.1f}" stroke-linecap="round" opacity=".35"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w + 2.4:.1f}" stroke-linecap="round" opacity=".55"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{VODA2}" stroke-width="{w:.1f}" stroke-linecap="round"/>')
        o.append(f'<path d="{d}" fill="none" stroke="url(#KHhv)" stroke-width="{w:.1f}" stroke-linecap="round" opacity=".9"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{VODA}" stroke-width=".8" opacity=".45" stroke-dasharray="10 14"/>')
        out[nazva] = P
    return out


def _vid(P, x, y):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        dx, dy = x2 - x1, y2 - y1
        tt = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, math.dist((x, y), (x1 + tt * dx, y1 + tt * dy)))
    return best


def _ocheret(o, x, y, rnd):
    o.append(f'<g stroke="{LIS}" stroke-width=".7" fill="none" opacity=".85">'
             + "".join(f'<path d="M{x + k * 1.8:.1f} {y:.1f} q{rnd.uniform(-1.5, 1.5):.1f} -4 {rnd.uniform(-1, 1.5):.1f} -{rnd.uniform(5, 8):.1f}"/>' for k in range(-2, 3))
             + f'<ellipse cx="{x + .6:.1f}" cy="{y - 7.5:.1f}" rx=".9" ry="2" fill="{INK2}" stroke="none"/></g>')


def _korova(o, x, y, s=1.0, kol=None):
    kol = kol or INK2
    o.append(f'<g transform="translate({x:.1f} {y:.1f}) scale({s})" fill="{kol}"><ellipse rx="3.4" ry="1.7"/>'
             f'<ellipse cx="3.6" cy="-.9" rx="1.3" ry="1"/><path d="M-2.4 1 v2.2 M-1 1 v2.2 M1.4 1 v2.2 M2.6 1 v2.2" stroke="{kol}" stroke-width=".6"/></g>')


def _balka(o, P, rnd):
    Z = zhvyvyty(P, rnd, 2.2, 7)
    d = gladko(Z)
    o.append(f'<path d="{d}" fill="none" stroke="{LIS}" stroke-width="13" stroke-linecap="round" opacity=".16"/>')
    for sgn in (-1, 1):
        for i, (x, y) in enumerate(Z[1:-1]):
            if i % 2: continue
            (x0, y0), (x2, y2) = Z[i], Z[i + 2]
            l = math.dist((x0, y0), (x2, y2)) or 1
            nx, ny = -(y2 - y0) / l * sgn, (x2 - x0) / l * sgn
            o.append(f'<path d="M{x + nx * 6:.1f} {y + ny * 6:.1f} l{-nx * 3.6:.1f} {-ny * 3.6:.1f}" stroke="{INK2}" stroke-width=".7"/>')
    o.append(f'<path d="{d}" fill="none" stroke="{VODA}" stroke-width=".7" stroke-dasharray="2 2.5" opacity=".7"/>')
    for k in range(2, len(Z) - 1, 3):
        x, y = Z[k]
        o.append(f'<use href="#KHder" x="{x + rnd.uniform(-5, 5):.1f}" y="{y + rnd.uniform(-3, 3):.1f}"/>')
    return Z


class _Mists:
    """Підписи без накладання: кожен напис займає прямокутник; наступний шукає вільне місце."""
    def __init__(self, o, W, H):
        self.o, self.W, self.H, self.boxes = o, W, H, []

    def zainiaty(self, box):
        self.boxes.append(box)

    def _box(self, x, y, t, sz, anc):
        w = len(t) * sz * .58
        lx = x - (w / 2 if anc == "middle" else (w if anc == "end" else 0))
        return (lx - 1, y - sz * .82, lx + w + 1, y + sz * .25)

    def vilno(self, b):
        if b[0] < 9 or b[2] > self.W - 9 or b[1] < 9 or b[3] > self.H - 9:
            return False
        return not any(b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] for q in self.boxes)

    def napys(self, x, y, t, sz, sprob=((0, 0),), anc="middle", dobre=None, vynoska=False, dobre_vyn=None, **kw):
        for dx, dy, *an in sprob:
            a_ = an[0] if an else anc
            b = self._box(x + dx, y + dy, t, sz, a_)
            if self.vilno(b) and (dobre is None or dobre(b)):
                break
        else:
            if vynoska:                         # тісно — підпис трохи далі, з тонкою виноскою до знака
                for rr_ in (30, 40, 52, 64):
                    for k in range(16):
                        f = math.pi * 2 * k / 16
                        dx, dy = rr_ * math.cos(f), rr_ * math.sin(f) * .8
                        a_ = "start" if dx > 4 else ("end" if dx < -4 else "middle")
                        b = self._box(x + dx, y + dy, t, sz, a_)
                        if self.vilno(b) and (dobre_vyn is None or dobre_vyn(b)):
                            self.boxes.append(b)
                            ex, ey = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                            l = math.dist((x, y), (ex, ey))
                            self.o.append(f'<path class="n2" d="M{x + (ex - x) * 5 / l:.1f} {y + (ey - y) * 5 / l:.1f} L{x + dx - (ex - x) * 3 / l:.1f} {y + dy - 3 - (ey - y) * 3 / l:.1f}" '
                                          f'stroke="{INK2}" stroke-width=".5" opacity=".8"/>')
                            napys(self.o, x + dx, y + dy, t, sz, anchor=a_, **kw)
                            return x + dx, y + dy, b
            if dobre is not None:
                return None                     # нема місця біля своєї хати — краще без підпису, ніж біля чужої (номер і картка лишаються)
            dx, dy, *an = sprob[0]
            a_ = an[0] if an else anc
            b = self._box(x + dx, y + dy, t, sz, a_)
        self.boxes.append(b)
        napys(self.o, x + dx, y + dy, t, sz, anchor=a_, **kw)
        return x + dx, y + dy, b


def _smuhy(o, rnd, x0, y0, n, kut):
    """Нивки громади: вузькі смуги різної ширини й довжини, з межами — як орали тоді [МОДЕЛЬ]."""
    o.append(f'<g transform="rotate({kut} {x0} {y0})">')
    x = x0
    for j in range(n):
        w = rnd.uniform(4.5, 9)
        h = rnd.uniform(70, 110)
        y = y0 + rnd.uniform(-6, 6)
        kol = (POLE, PAP2, POLE, PAP2)[j % 4]
        o.append(f'<path d="M{x:.1f} {y:.1f} l{w:.1f} {rnd.uniform(-2, 2):.1f} l{rnd.uniform(-1, 1):.1f} {h:.1f} l{-w:.1f} {rnd.uniform(-2, 2):.1f} z" '
                 f'fill="{kol}" opacity="{rnd.uniform(.45, .75):.2f}" stroke="{INK2}" stroke-width=".35"/>')
        if j % 4 != 1:
            for k in range(int(w // 2.2)):
                o.append(f'<path d="M{x + 1.2 + k * 2.2:.1f} {y + 3:.1f} v{h - 6:.1f}" stroke="{INK2}" stroke-width=".25" opacity=".45"/>')
        else:
            for k in range(6):
                o.append(f'<use href="#KHtr" x="{x + w / 2:.1f}" y="{y + 12 + k * h / 7:.1f}"/>')
        x += w + rnd.uniform(.6, 1.6)
    o.append("</g>")


def plan_sela(dv):
    W, H = W_S, H_S
    VX, VY, VW, VH = 28, 96, 590, 700          # що видно: без порожніх країв полотна
    rnd = random.Random(21)
    rr = {r["n"]: r for r in dv.get("riadky", [])}
    M = {n: mistse(n) for n in MISTSE_M}
    o = [f'<svg viewBox="{VX} {VY} {VW} {VH}" role="group" aria-label="План села в масштабі" xmlns="http://www.w3.org/2000/svg" class="selosvg">', DEFS,
         f'<rect x="-900" y="-900" width="{W + 1800}" height="{H + 1800}" fill="{PAP}"/>']
    L = _Mists(o, W, H)
    # сітка 100 м — ледь видно, щоб міряти на око
    for k in range(100, 1800, 100):
        o.append(f'<path d="M{k * KPX:.0f} 0 V{H}" stroke="{INK2}" stroke-width=".25" opacity=".35"/>')
    for k in range(100, 2000, 100):
        o.append(f'<path d="M0 {k * KPX:.0f} H{W}" stroke="{INK2}" stroke-width=".25" opacity=".2"/>')
    ryky = _rusla([], random.Random(5))
    B, S_ = ryky["Буг"], ryky["Синюха"]

    def bik(x, y):
        i = min(range(len(B) - 1), key=lambda j: _vid(B[j:j + 2], x, y))
        (x1, y1), (x2, y2) = B[i], B[i + 1]
        return (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1) > 0   # True — правий (пд. зх.) берег
    # заплавний ліс на правому березі; на лівому — степова трава
    for _ in range(620):
        x, y = rnd.uniform(6, W - 6), rnd.uniform(6, H - 6)
        db, ds = _vid(B, x, y), _vid(S_, x, y)
        if bik(x, y):
            if 26 < db and ds > 14 and rnd.random() < (.75 if db < 120 else .3):
                o.append(f'<use href="#{"KHder" if rnd.random() < .6 else "KHder2"}" x="{x:.1f}" y="{y:.1f}"/>')
        elif db > 110 and ds > 22 and rnd.random() < .16:
            o.append(f'<use href="#KHtr" x="{x:.1f}" y="{y:.1f}"/>')
    # нивки громади — смуги на плато за селом, між ним і Синюхою [МОДЕЛЬ]
    nv = [px(*m_xy(*q)) for q in ((48.0506, 30.8318), (48.0489, 30.8327), (48.0471, 30.8322))]   # «толока за балкою» (розд. 2) і поле громади
    for (x_, y_), sd, kut in zip(nv, (8, 9, 10), (-40, -44, -38)):
        _smuhy(o, random.Random(sd), x_, y_, 8, kut)
    nx0, ny0 = min(x for x, _ in nv) - 30, min(y for _, y in nv) - 30
    # нижня (заплавна) лука — уздовж Синюхи за нивками [МОДЕЛЬ]
    LUKA = [px(*m_xy(*q)) for q in ((48.0537, 30.8317), (48.0531, 30.8335), (48.0524, 30.8354))]
    o.append(f'<path d="{gladko(LUKA)}" fill="none" stroke="{LIS2}" stroke-width="26" stroke-linecap="round" opacity=".3"/>')
    for lx_, ly_ in LUKA:
        for _ in range(9):
            o.append(f'<use href="#KHtr" x="{lx_ + rnd.uniform(-16, 16):.1f}" y="{ly_ + rnd.uniform(-9, 9):.1f}"/>')
    L.zainiaty((nx0, ny0, max(x for x, _ in nv) + 70, max(y for _, y in nv) + 50))
    # перша з трьох балок — «над Синюхою», вгору по ній за дальнім кутом (розд. 7: «вище по Синюсі, за третьою балкою»;
    # розд. 255: волів і отару ховають «у балці над Синюхою»). Збігає до Синюхи з нашого боку. Де саме — [МОДЕЛЬ]
    BALKA = [px(*m_xy(*q)) for q in ((48.0471, 30.8352), (48.0486, 30.8366), (48.0503, 30.8372), (48.0522, 30.8381))]
    _balka(o, BALKA, rnd)
    # круча — штрихи вздовж лівого берега Бугу, від дальнього кута до двору Ансіли й далі
    for s in range(380, 1480, 18):
        x1, y1 = bp(s, 124)
        x2, y2 = bp(s, 98)
        o.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{INK}" stroke-width="{.8 if s % 36 else 1.2}" opacity=".7"/>')
    o.append(f'<path d="{gladko([bp(s, 125) for s in range(380, 1480, 40)])}" fill="none" stroke="{INK}" stroke-width="1"/>')
    # ріки
    _rusla(o, random.Random(5))
    # очерет у плавнях при гирлі Синюхи (розд. 51: «плавні під боком»; де саме — [МОДЕЛЬ])
    gx, gy = px(*m_xy(48.0494, 30.8493))
    for _ in range(220):
        x, y = gx + rnd.uniform(-150, 20), gy + rnd.uniform(-50, 40)
        if 6 < _vid(S_, x, y) < 22 and _vid(B, x, y) > 22:
            _ocheret(o, x, y, rnd)
    # поле поховань — «над Бугом» (розд. 248), ≈пів версти від двору Ансіли, на схилі [запис]; далі вгору по Бугу — [МОДЕЛЬ]
    ax, ay = M[1]
    kx, ky = next(bp(s_, 300) for s_ in range(1100, 2400, 10) if math.dist(bp(s_, 300), (ax, ay)) >= 500 * KPX)
    for _ in range(28):
        o.append(f'<use href="#KHmohyl" x="{kx + rnd.uniform(-24, 24):.1f}" y="{ky + rnd.uniform(-9, 9):.1f}"/>')
    L.zainiaty((kx - 28, ky - 14, kx + 28, ky + 6))
    # низові городи — під кручею, між обривом і водою; їх заливає велика вода (розд. 254, 255, 265) [МОДЕЛЬ]
    for s_ in range(860, 1400, 28):
        q_ = [bp(s_, 66), bp(s_, 90), bp(s_ + 20, 90), bp(s_ + 20, 66)]
        o.append('<path d="M' + " L".join(f"{x:.1f} {y:.1f}" for x, y in q_) + f' z" fill="{LIS2}" opacity=".55" stroke="{LIS}" stroke-width=".5"/>')
    hox, hoy = bp(1330, 78)
    # стежки: вулиця вздовж тераси, спуски до води
    vul = [bp(s, 215 + 30 * math.sin(s / 150)) for s in range(400, 1180, 60)]
    o.append(f'<path d="{gladko(zhvyvyty(vul, rnd, 1.5, 10))}" fill="none" stroke="{POLE}" stroke-width="6" stroke-linecap="round" opacity=".6"/>'
             f'<path d="{gladko(vul)}" fill="none" stroke="{INK2}" stroke-width=".6" stroke-dasharray="2 3"/>')
    for s in (560, 830, 1100):
        a_, b_ = bp(s, 210), bp(s - 20, 58)
        o.append(f'<path d="M{a_[0]:.1f} {a_[1]:.1f} Q{(a_[0] + b_[0]) / 2 + 7:.1f} {(a_[1] + b_[1]) / 2:.1f} {b_[0]:.1f} {b_[1]:.1f}" fill="none" stroke="{INK2}" stroke-width=".7" stroke-dasharray="1.5 2.5"/>')
    # дальній кут — пунктиром
    kut = [M[n] for n in (5, 6, 7, 8, 14)]
    cx, cy = sum(x for x, _ in kut) / 5, sum(y for _, y in kut) / 5
    o.append(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="62" ry="40" fill="{INK2}" opacity=".05" stroke="{INK2}" stroke-width=".7" stroke-dasharray="3 3"/>')
    # тин між двором Ансіли й Гайниним
    (x1, y1), (x3, y3) = M[1], M[3]
    o.append(f'<path d="M{(x1 + x3) / 2:.1f} {(y1 + y3) / 2 - 12:.1f} q3 7 0 14 t0 14" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="1 1.5"/>')
    # хати
    for n, (x, y) in sorted(M.items(), key=lambda q: q[1][1]):
        r = rr.get(n)
        if not r:
            continue
        holovna = n in (1, 3)
        o.append(f'<g class="sh n2" data-n="Двір {n}: {e(r["dvir"])}" data-q="статок {r.get("statok")} з 5 · {e(STATOK.get(r.get("statok"), ("?",))[0])}" '
                 f'data-z="{e(z_ryadka(r))}" data-i="khata" tabindex="0" role="button">'
                 f'<rect x="{x - 14:.1f}" y="{y - 14:.1f}" width="28" height="24" fill="transparent"/>')
        L.zainiaty(hata(o, round(x, 1), round(y, 1), n, r.get("statok"), holovna, rnd))
        o.append("</g>")
    # яма громади — за повіткою двору Ансіли [запис]
    yx, yy = ax - 12, ay + 14
    o.append(f'<circle cx="{yx:.1f}" cy="{yy:.1f}" r="3" fill="{POLE}" stroke="{CHERV}" stroke-width="1"/>'
             f'<path d="M{yx - 2:.1f} {yy:.1f} h4 M{yx:.1f} {yy - 2:.1f} v4" stroke="{CHERV}" stroke-width=".8"/>')
    L.zainiaty((yx - 4, yy - 4, yx + 4, yy + 4))
    # криниця — коло батьківського двору (розд. 231: «Гундісові скажи, щоб криницю почистив»); місце — [МОДЕЛЬ]
    kr = kryn()   # за Дагамундовим двором, з боку села
    o.append(f'<g transform="translate({kr[0]:.1f} {kr[1]:.1f})"><circle r="3.2" fill="{VODA2}" stroke="{INK}" stroke-width=".9"/>'
             f'<path d="M-6 -9 L3 2 M-6 -9 l-2 3" stroke="{INK}" stroke-width=".9" fill="none"/></g>')
    L.zainiaty((kr[0] - 8, kr[1] - 10, kr[0] + 4, kr[1] + 4))
    # бугай громади біля двору 11, череда на толоці
    bx, by = M[11]
    _korova(o, bx + 13, by - 17, 1.15, INK)
    L.zainiaty((bx + 8, by - 21, bx + 20, by - 13))
    chx, chy = bp(830, 470)                     # череда на толоці за селом [МОДЕЛЬ]
    for k in range(8):
        _korova(o, chx - 30 + k * 8 + rnd.uniform(-3, 3), chy + rnd.uniform(-6, 6), .85)
    L.zainiaty((chx - 38, chy - 9, chx + 40, chy + 9))
    # брід на Бугу, де купаються після молотьби (розд. 250: «чоловіки біля броду, жінки за вербами»); місце — [МОДЕЛЬ]
    b1, b2 = bp(1270, -75), bp(1270, 75)
    o.append(f'<path d="M{b1[0]:.1f} {b1[1]:.1f} L{b2[0]:.1f} {b2[1]:.1f}" stroke="{PAP2}" stroke-width="5" opacity=".75" stroke-linecap="round"/>'
             + "".join(f'<circle cx="{b1[0] + (b2[0] - b1[0]) * t:.1f}" cy="{b1[1] + (b2[1] - b1[1]) * t:.1f}" r="1.5" fill="{INK2}" opacity=".7"/>' for t in (.12, .3, .48, .66, .84)))
    L.zainiaty((min(b1[0], b2[0]) - 3, min(b1[1], b2[1]) - 3, max(b1[0], b2[0]) + 3, max(b1[1], b2[1]) + 3))
    # ───── підписи: спершу криниці (маленька, її легко затулити), тоді дворів, тоді решти
    L.napys(kr[0], kr[1], "криниця", 7.2, ((7, 4, "start"), (5, 13, "start"), (0, 13), (-8, 10, "end")), klas="n2", kolir=INK2, ital=True, vynoska=True)
    SPR = ((0, 17), (0, -18), (21, 4, "start"), (-21, 3, "end"), (0, 25), (0, -26), (20, 13, "start"), (-20, 13, "end"), (22, -10, "start"), (-20, -10, "end"),
           (24, -4, "start"), (-24, -4, "end"), (16, 20, "start"), (-16, 20, "end"), (16, -20, "start"), (-16, -20, "end"))
    for n, (x, y) in sorted(M.items(), key=lambda q: (q[0] not in (1, 3, 2, 4), q[1][1])):
        r = rr.get(n)
        if not r:
            continue
        holovna = n in (1, 3)
        # підпис має стояти ближче до своєї хати, ніж до будь-якої іншої, — щоб не читався як чужий
        def svii(b, n=n, x=x, y=y):
            cx_, cy_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            vlas = math.dist((cx_, cy_), (x, y))
            return vlas < 34 and all(vlas * 1.35 < math.dist((cx_, cy_), q) for m, q in M.items() if m != n and m in rr)
        def blyzhche(b, n=n, x=x, y=y):
            cx_, cy_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            vlas = math.dist((cx_, cy_), (x, y))
            return all(vlas * 1.15 < math.dist((cx_, cy_), q) for m, q in M.items() if m != n and m in rr) and not any(
                b[0] - 4 < q[0] < b[2] + 4 and b[1] - 6 < q[1] < b[3] + 6 for m, q in M.items() if m != n)
        if holovna:                             # двори Ансіли й Гайни підписані завжди — червоним, їх не сплутати
            L.napys(x, y, korotko(r.get("dvir", "")), 9, SPR + ((-26, 10, "end"), (-30, -2, "end"), (0, 40), (-30, 30, "end")), dobre=svii, klas="n2", kolir=CHERV, bold=True) \
                or L.napys(x, y, korotko(r.get("dvir", "")), 9, ((-26, 10, "end"), (-30, -2, "end"), (0, 40)), klas="n2", kolir=CHERV, bold=True, vynoska=True)
        else:                                   # тісно — дрібніше, але біля своєї хати
            L.napys(x, y, korotko(r.get("dvir", "")), 7.8, SPR, dobre=svii, klas="n2", kolir=INK) \
                or L.napys(x, y, korotko(r.get("dvir", "")), 6.6, SPR + ((0, -30), (30, -16, "start"), (-30, -16, "end"), (0, 34)), dobre=svii, klas="n2", kolir=INK) \
                or L.napys(x, y, korotko(r.get("dvir", "")), 6.0, tuple((dx, dy, an) for dy in (-22, -14, -6, 6, 14, 22) for dx, an in ((12, "start"), (-12, "end")))
                           + ((0, 15), (0, -16), (0, 22), (0, -23)), dobre=svii, klas="n2", kolir=INK) \
                or L.napys(x, y, korotko(r.get("dvir", "")), 6.6, (), dobre=lambda b: False, dobre_vyn=blyzhche, klas="n2", kolir=INK, vynoska=True)
            # тісно — з виноскою, але лише туди, де підпис ближче до своєї хати, ніж до чужих; ні — лишається номер
    tekst = [
        (yx, yy, "яма громади", 7.2, ((-6, 3, "end"), (0, 12), (-6, 10, "end"), (6, 10, "start"), (-6, -4, "end"), (0, 20), (-4, 20, "end"), (0, 26), (12, 20, "start"), (-8, 28, "end")), dict(klas="n2", kolir=CHERV, ital=True, bold=True, vynoska=True)),
        (bx + 14, by - 13, "бугай", 6.8, ((8, 3, "start"), (0, -9), (0, 9)), dict(klas="n2", kolir=INK2, ital=True)),
        (chx, chy, "череда громади", 7.6, ((0, -12), (0, 20)), dict(klas="n2", kolir=INK2, ital=True)),
        ((b1[0] + b2[0]) / 2, (b1[1] + b2[1]) / 2, "брід", 8, ((-14, 0, "end"), (14, 4, "start"), (0, -12)), dict(klas="n2", kolir=INK, ital=True, bold=True)),
        (kx, ky, "поле поховань", 9, ((0, -20), (0, 20)), dict(klas="n2", kolir=INK, bold=True)),
        (kx, ky, "≈500 м від двору Ансіли, на схилі", 7.2, ((0, 18), (-20, 18), (0, -34)), dict(klas="n2", kolir=INK2, ital=True)),
        (cx, cy, "дальній кут", 8.6, ((0, -46), (-66, 0, "end"), (0, 50)), dict(klas="n2", kolir=INK2, ital=True)),
        (hox, hoy, "низові городи", 8, ((12, 14, "start"), (-24, 0, "end"), (0, 30)), dict(klas="n2", kolir=LIS, ital=True, bold=True, vynoska=True)),
        (LUKA[1][0], LUKA[1][1], "нижня лука", 8.6, ((0, 3), (0, -16), (0, 20)), dict(klas="n2", kolir=LIS, ital=True, bold=True)),
        (nv[2][0] + 20, nv[2][1] + 40, "толока за балкою (був пирій)", 7.6, ((0, 0), (0, 14), (0, 30), (0, 60)), dict(klas="n2", kolir=INK, ital=True)),
        (nv[1][0] + 20, nv[1][1] - 6, "нивки громади", 9.5, ((0, 0), (0, -40), (30, 60)), dict(klas="n2", kolir=INK, ital=True)),
        (BALKA[2][0], BALKA[2][1], "перша балка", 8, ((10, 4, "start"), (12, -10, "start"), (12, 14, "start")), dict(klas="n2", kolir=INK2, ital=True)),
        (gx - 40, gy - 2, "плавні, очерет", 8, ((0, 0), (-20, -30), (-30, 24)), dict(klas="n2", kolir=LIS, ital=True)),
    ]
    for x, y, t_, sz, sp, kw in tekst:
        L.napys(x, y, t_, sz, sp, **kw)
    # «круча» — на самому обриві (98–124 м від води), на суші, не на воді: перше вільне місце вздовж
    for s_ in list(range(1180, 1420, 40)) + list(range(420, 1180, 40)):
        kx2, ky2 = bp(s_, 112)
        if L.napys(kx2, ky2, "круча", 8.6, ((0, 0),), dobre=lambda b_: True, klas="n2", kolir=INK, ital=True):
            break
    # ───── вигляд здалеку (n1): кружок з номером на кожен двір, великі підписи. Кружки, що злиплися б, розсунуто на кілька метрів
    pol = {n: [x, y] for n, (x, y) in M.items() if n in rr}
    R1 = 11.5
    for _ in range(60):
        for a1 in pol:
            for b1_ in pol:
                if a1 < b1_:
                    p_, q_ = pol[a1], pol[b1_]
                    d_ = math.dist(p_, q_) or .1
                    if d_ < 2 * R1 + 1:
                        zs = (2 * R1 + 1 - d_) / 2 / d_
                        dx, dy = (q_[0] - p_[0]) * zs, (q_[1] - p_[1]) * zs
                        p_[0] -= dx; p_[1] -= dy; q_[0] += dx; q_[1] += dy
    for n, (x, y) in pol.items():
        r = rr[n]
        kol = STATOK.get(r.get("statok"), ("?", "#999"))[1]
        o.append(f'<g class="sh n1" data-n="Двір {n}: {e(r["dvir"])}" data-q="статок {r.get("statok")} з 5 · {e(STATOK.get(r.get("statok"), ("?",))[0])}" '
                 f'data-z="{e(z_ryadka(r))}" data-i="khata" tabindex="0" role="button">'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="16" fill="transparent"/>'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R1}" fill="{kol}" stroke="{CHERV if n in (1, 3) else INK}" stroke-width="{2.6 if n in (1, 3) else 1.5}"'
                 + ("" if n in VIDOMO else ' stroke-dasharray="3 2.4"') + '/>'
                 f'<text x="{x:.1f}" y="{y + 5.6:.1f}" text-anchor="middle" class="b" style="--s:16;--f:1;fill:{"#fff" if r.get("statok") in (1, 5) else "#1E1A15"}">{n}</text></g>')
    (a_x, a_y) = pol.get(1, M[1])
    for x, y, t_, sz, an, kw in (
            (a_x - 24, a_y + 12, "двори Ансіли", 18, "end", dict(kolir=CHERV, bold=True)), (a_x - 24, a_y + 31, "й Гайни", 18, "end", dict(kolir=CHERV, bold=True)),
            (kx + 6, ky - 18, "поле поховань", 17, "middle", {}), (cx - 4, cy - 56, "дальній кут", 17, "middle", dict(ital=True, kolir=INK2)),
            (nv[1][0] + 26, nv[0][1] - 40, "≈ нивки громади", 17, "middle", dict(ital=True, kolir=INK2)),
            (BALKA[3][0] + 14, BALKA[3][1] + 50, "≈ балка", 17, "start", dict(ital=True, kolir=INK2)),
            ((b1[0] + b2[0]) / 2 + 26, (b1[1] + b2[1]) / 2 + 22, "≈ брід", 17, "start", dict(ital=True))):
        napys(o, x, y, t_, sz, "n1", anchor=an, **kw)
    # назви рік — на воді
    x_, y_ = bp(720, 0)
    napys(o, x_ + 6, y_ + 6, "Південний Буг", 22, kolir=INK, ital=True, kut=-53, ls=".08em", halo=False)
    napys(o, 330, 189, "Синюха", 17, kolir=INK, ital=True, kut=15, ls=".06em", halo=False)
    napys(o, 508, 520, "правий берег", 17, "n1", kolir=INK2, ital=True)
    napys(o, 508, 540, "≈ ліс і лозняк", 17, "n1", kolir=INK2, ital=True)
    masshtab(o, VX + VW - 150, VY + VH - 16, "200 м", 200 * KPX, 17)
    troiandа(o, VX + VW - 26, VY + 28, 17, 17)
    o.append("</svg>")
    return "".join(o)


def ruky_ikony(s):
    m = re.search(r"(\d+)\s*дорosл|(\d+)\s*дорос", s or "")
    d = re.search(r"(\d+)\s*дор", s or "")
    c = re.search(r"(\d+)\s*(?:дит|дітей)", s or "")
    if not d and not c:
        return ""
    return "●" * int(d.group(1) if d else 0) + "•" * int(c.group(1) if c else 0)


def blok_sela(dv):
    o = ['<div class="selob">']
    for r in dv.get("riadky", []):
        st = r.get("statok")
        nz, kol = STATOK.get(st, ("?", "#999"))
        tochky = "".join(f'<i class="{"on" if j < (st or 0) else ""}" style="{f"background:{kol}" if j < (st or 0) else ""}"></i>' for j in range(5))
        hto = r.get("hto", "")
        hto_k = hto.split(" (ім'я — кидок")[0] if hto and hto != "[?]" else "?"
        if len(hto_k) > 90:
            hto_k = hto_k[:88].rsplit(" ", 1)[0] + "…"
        ri = ruky_ikony(r.get("ruky"))
        o.append(f'<button class="sb{" sbh" if r["n"] in (1, 3) else ""}" data-n="Двір {r["n"]}: {e(r["dvir"])}" '
                 f'data-q="статок {st} з 5 · {e(nz)}" data-z="{e(z_ryadka(r))}" data-i="khata">'
                 f'<span class="sbn" style="background:{kol}">{r["n"]}</span>'
                 f'<span class="sbt"><b>{e(r["dvir"])}</b><span class="sbs">{tochky} {e(nz)}</span>'
                 f'<span class="sbh2">{e(hto_k)}</span>'
                 f'<span class="sbl">{e(r.get("liniia", ""))}{" · тягло: " + e(r["tiahlo"].split(" (")[0]) if r.get("tiahlo") else ""}</span>'
                 + (f'<span class="sbr" title="дорослі ● діти •">{ri}</span>' if ri else f'<span class="sbr">{e(r.get("ruky", ""))}</span>')
                 + "</span></button>")
    o.append("</div>")
    return "".join(o)


def lehenda_sela():
    """Статок — кольором, певність місця — краєм кружка."""
    k = lambda kol, dash="": (f'<svg viewBox="-9 -9 18 18" aria-hidden="true"><circle r="7" fill="{kol}" stroke="{INK}" stroke-width="1.6"{dash}/></svg>')
    return ('<div class="kzl">' + "".join(f"<span>{k(kol)}{n} — {e(nz)}</span>" for n, (nz, kol) in sorted(STATOK.items(), reverse=True))
            + f"<span>{k(PAP)}місце каже книга</span><span>{k(PAP, chr(32) + 'stroke-dasharray=\"3 2.4\"')}місце поставили ми</span></div>")


def selo_html(dv):
    if not dv or not dv.get("riadky"):
        return ""
    rr = dv["riadky"]
    from collections import Counter
    c = Counter(r.get("statok") for r in rr)
    zved = " · ".join(f"{STATOK[k][0]} {c[k]}" for k in sorted(c) if k in STATOK)
    return (f"<h3>Село — {len(rr)} дворів</h3>"
            f'<p class="de">Кожна хата й хто в ній. Колір хати — статок двору ({e(zved)}). Торкни хату чи картку — усе, що відомо. '
            "</p>"
            '<figure class="khk">' + obhortka(plan_sela(dv), "План села", "у масштабі: клітинка — 100 м · збільш, щоб побачити хати й імена")
            + "<figcaption>" + lehenda_sela()
            + "Русла Бугу й Синюхи — нинішні; у IV столітті берег міг іти трохи інакше. "
            "Книга каже: двір Ансіли на краю, за сто кроків від братового; Мерилин при ньому, Гайнин за тином; є дальній кут, двір з-під кручі, "
            "бугай над річкою, поле поховань над Бугом, за пів версти. Брід, балка, нивки, толока, нижня лука, низові городи й криниця в книзі теж є, але де саме — поставили ми, як і решту дворів. "
            "Хати стоять нагорі, над кручею, тож велика вода до них не дістає; вона заливає низові городи під кручею й луку. Ланцюжок дворів уздовж берега — звичайний для черняхівських поселень, але саме це село ніхто цілком не копав. "
            "<b>За краєм плану:</b> угору по Синюсі — ще дві балки, за третьою, ≈10 км звідси, Ансілина дальня лука (вона на карті «Околиці села»), діброва й Синюхин Брід; за Бугом — Кінецьпіль і Кам'яний Міст." + OSM +
            "</figcaption></figure>"
            + blok_sela(dv)
            + '<p class="de">● — дорослі, • — діти (за тріскою). Імена господарів, яких книга не назвала, кинуто за звичаєм і записано в журнал кидків.</p>')


CSS = """
.kzw svg .sh.n1{cursor:pointer}.selosvg .sh{cursor:pointer}.selosvg .sh:focus-visible{outline:2px solid var(--notch)}.selosvg .sh:hover path:first-of-type{filter:brightness(1.08)}
.selob{display:grid;grid-template-columns:repeat(auto-fill,minmax(14.5rem,1fr));gap:.45rem;margin:.6rem 0}
.selob .sb{display:flex;gap:.55rem;align-items:flex-start;text-align:left;background:var(--daub-2);border:1px solid var(--rule);
  border-radius:8px;padding:.45rem .55rem;color:var(--soot);font:inherit;font-size:.8rem;line-height:1.35;cursor:pointer}
.selob .sbh{border-color:var(--notch);box-shadow:inset 0 0 0 1px var(--notch)}
.selob .sbn{flex:none;width:1.7rem;height:1.7rem;border-radius:50%;display:grid;place-items:center;font-weight:600;color:#2A2622;font-size:.85rem}
.selob .sbt{display:flex;flex-direction:column;gap:.1rem;min-width:0}
.selob .sbt b{font-size:.86rem}
.selob .sbs{color:var(--soot-2);font-size:.74rem}
.selob .sbs i{display:inline-block;width:.5rem;height:.5rem;border-radius:50%;border:1px solid var(--soot-2);margin-right:.12rem;vertical-align:0}
.selob .sbh2{color:var(--soot)}
.selob .sbl{color:var(--soot-2);font-style:italic}
.selob .sbr{color:var(--notch);letter-spacing:.08em}
"""
CSS += """
details.tabl{margin:.4rem 0 1rem}details.tabl summary{cursor:pointer;color:var(--soot-2);font-size:.85rem}
"""
