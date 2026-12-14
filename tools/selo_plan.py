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

from karty_hud import DEFS, PAP, PAP2, INK, INK2, VODA, VODA2, LIS, POLE, CHERV, ZOL, zhvyvyty, gladko, napys, troiandа

e = html.escape

STATOK = {1: ("голод", "#9C3B2E"), 2: ("бідний", "#C27A4A"), 3: ("середній", "#C9AE6C"), 4: ("заможний", "#8E9A62"), 5: ("багатий", "#5E7F4F")}

# --- Точна основа плану (14.12.2026, Ден: «карта художня, а треба точна, з художніми елементами, особливо двору й села»).
# Русла — середні лінії Південного Бугу й Синюхи з OpenStreetMap (© учасники OpenStreetMap, ODbL), вибрані 14.12.2026
# у вікні 48,04–48,06° пн. ш., 30,83–30,87° сх. д. Сучасні русла; у IV ст. берег міг стояти трохи інакше [?].
# (пн. ш., сх. д.); Буг — від заходу до гирла Синюхи, далі на пд. сх.; Синюха — від заходу до гирла.
BUG_VERKH = [(48.0390, 30.8368), (48.0408, 30.8375), (48.0419, 30.8387), (48.0432, 30.8407), (48.0446, 30.8422),
             (48.0468, 30.8442), (48.0482, 30.8462), (48.0490, 30.8480), (48.0494, 30.8493)]
BUG_NYZ = [(48.0494, 30.8493), (48.0491, 30.8500), (48.0485, 30.8515), (48.0476, 30.8536), (48.0466, 30.8565),
           (48.0450, 30.8609), (48.0441, 30.8625), (48.0430, 30.8637), (48.0414, 30.8645), (48.0400, 30.8653),
           (48.0383, 30.8661), (48.0365, 30.8673), (48.0355, 30.8682)]
SYN = [(48.0549, 30.8270), (48.0547, 30.8278), (48.0545, 30.8299), (48.0543, 30.8315), (48.0539, 30.8334),
       (48.0528, 30.8371), (48.0520, 30.8398), (48.0515, 30.8416), (48.0512, 30.8430), (48.0509, 30.8449),
       (48.0505, 30.8467), (48.0502, 30.8477), (48.0497, 30.8488), (48.0494, 30.8493)]
LON0, LAT0 = 30.8435, 48.0548          # лівий верхній кут плану
MX, MY = 74430.0, 111200.0             # метрів в одному градусі довготи (на 48° пн. ш.) і широти
KPX = 0.40                             # пікселів на метр: 1 px = 2,5 м
W_S, H_S = 720, 560                    # полотно = 1800 × 1400 м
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


# Де стоїть двір: (s, d) — s метрів униз по Бугу від гирла Синюхи, d метрів від середини русла вглиб лівого берега.
# З книги [запис]: двір Ансіли — на краю села, за сто кроків (≈75 м) від братового; Мерилин — при ньому, з боку старої
# землянки; Гайнин — за тином; «з-під кручі» — під кручею над водою; «над річкою» — двір з бугаєм; дальній кут — далеко
# від Ансіли; три балки — вгору по Синюсі (розд. 7). Решта — [МОДЕЛЬ]: черняхівські села тяглися ланцюжком уздовж краю тераси,
# двори за 40–100 м один від одного (поселення завдовжки 1–2 км).
MISTSE_M = {3: (1065, 215), 1: (1015, 190), 4: (1035, 150), 2: (980, 195), 9: (880, 165), 12: (895, 275), 13: (810, 230),
            15: (735, 185), 16: (760, 305), 17: (690, 125), 18: (640, 245), 19: (590, 345), 20: (560, 195),
            10: (625, 78), 11: (500, 125),
            5: (300, 230), 6: (215, 160), 7: (390, 300), 8: (170, 270), 14: (270, 335)}


def mistse(n):
    s, d = MISTSE_M[n]
    return px(*_bereh(BUG_NYZ, s, d))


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
    o.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r}" fill="{PAP}" stroke="{CHERV if holovna else INK}" stroke-width=".8"/>'
             f'<text x="{bx:.1f}" y="{by + r * .42:.1f}" text-anchor="middle" font-family="Georgia,serif" font-size="{r * 1.15:.1f}" font-weight="bold" fill="{INK}">{n}</text>')
    return (x - 15 * s - 6, y - 12 * s - 6, bx + r, y + 9 * s + 4)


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
        w = len(t) * sz * .54
        lx = x - (w / 2 if anc == "middle" else (w if anc == "end" else 0))
        return (lx - 1, y - sz * .82, lx + w + 1, y + sz * .25)

    def vilno(self, b):
        if b[0] < 9 or b[2] > self.W - 9 or b[1] < 9 or b[3] > self.H - 9:
            return False
        return not any(b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] for q in self.boxes)

    def napys(self, x, y, t, sz, sprob=((0, 0),), anc="middle", **kw):
        for dx, dy, *an in sprob:
            a_ = an[0] if an else anc
            b = self._box(x + dx, y + dy, t, sz, a_)
            if self.vilno(b):
                break
        else:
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
        kol = (POLE, PAP2, "#D9C48E", POLE)[j % 4]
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
    rnd = random.Random(21)
    rr = {r["n"]: r for r in dv.get("riadky", [])}
    M = {n: mistse(n) for n in MISTSE_M}
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="План села в масштабі" xmlns="http://www.w3.org/2000/svg" class="selosvg">', DEFS,
         f'<rect width="{W}" height="{H}" fill="{PAP}"/><rect width="{W}" height="{H}" fill="{PAP}" filter="url(#KHpap)"/>']
    L = _Mists(o, W, H)
    L.zainiaty((640, 70, 690, 122))   # троянда вітрів
    # сітка 100 м — ледь видно, щоб міряти на око
    for k in range(100, 1800, 100):
        o.append(f'<path d="M{k * KPX:.0f} 0 V{H}" stroke="{INK2}" stroke-width=".25" opacity=".2"/>')
    for k in range(100, 1400, 100):
        o.append(f'<path d="M0 {k * KPX:.0f} H{W}" stroke="{INK2}" stroke-width=".25" opacity=".2"/>')
    ryky = _rusla([], random.Random(5))
    B, S_ = ryky["Буг"], ryky["Синюха"]

    def bik(x, y):
        i = min(range(len(B) - 1), key=lambda j: _vid(B[j:j + 2], x, y))
        (x1, y1), (x2, y2) = B[i], B[i + 1]
        return (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1) > 0   # True — правий (пд. зх.) берег
    # заплавний ліс на правому березі; на лівому — степова трава
    for _ in range(900):
        x, y = rnd.uniform(6, W - 6), rnd.uniform(6, H - 6)
        db, ds = _vid(B, x, y), _vid(S_, x, y)
        if bik(x, y):
            if 26 < db and ds > 14 and rnd.random() < (.75 if db < 120 else .3):
                o.append(f'<use href="#{"KHder" if rnd.random() < .6 else "KHder2"}" x="{x:.1f}" y="{y:.1f}"/>')
        elif db > 110 and ds > 22 and rnd.random() < .16:
            o.append(f'<use href="#KHtr" x="{x:.1f}" y="{y:.1f}"/>')
    # нивки громади — смуги на плато над селом
    _smuhy(o, random.Random(8), 300, 58, 9, -6)
    _smuhy(o, random.Random(9), 372, 52, 10, 3)
    _smuhy(o, random.Random(10), 450, 66, 8, -2)
    L.zainiaty((292, 44, 520, 165))
    # перша з трьох балок — вгору по Синюсі, за дальнім кутом (розд. 7: «вище по Синюсі, за третьою балкою»;
    # розд. 255: волів ховають у балці). Де саме — [МОДЕЛЬ]
    _balka(o, [(232, 64), (246, 112), (238, 160), (222, 196)], rnd)
    # круча — штрихи вздовж лівого берега Бугу
    for s in range(60, 1500, 18):
        x1, y1 = px(*_bereh(BUG_NYZ, s, 124))
        x2, y2 = px(*_bereh(BUG_NYZ, s, 98))
        o.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{INK}" stroke-width="{.8 if s % 36 else 1.2}" opacity=".7"/>')
    o.append(f'<path d="{gladko([px(*_bereh(BUG_NYZ, s, 125)) for s in range(60, 1500, 40)])}" fill="none" stroke="{INK}" stroke-width="1"/>')
    # ріки
    _rusla(o, random.Random(5))
    # очерет у плавнях при гирлі Синюхи (розд. 51: «плавні під боком»; де саме — [МОДЕЛЬ])
    gx, gy = px(*m_xy(48.0494, 30.8493))
    for _ in range(140):
        x, y = gx + rnd.uniform(-120, 30), gy + rnd.uniform(-40, 30)
        if 6 < _vid(S_, x, y) < 20 and _vid(B, x, y) > 22:
            _ocheret(o, x, y, rnd)
    # поле поховань — ≈пів версти від двору Ансіли, на схилі [запис]; напрямок — [МОДЕЛЬ]
    ax, ay = M[1]
    kx, ky = ax + 40, ay - 200
    for _ in range(28):
        o.append(f'<use href="#KHmohyl" x="{kx + rnd.uniform(-24, 24):.1f}" y="{ky + rnd.uniform(-9, 9):.1f}"/>')
    L.zainiaty((kx - 28, ky - 14, kx + 28, ky + 6))
    # стежки: вулиця вздовж тераси, спуски до води
    vul = [px(*_bereh(BUG_NYZ, s, 205 + 30 * math.sin(s / 150))) for s in range(150, 1110, 60)]
    o.append(f'<path d="{gladko(zhvyvyty(vul, rnd, 1.5, 10))}" fill="none" stroke="{POLE}" stroke-width="6" stroke-linecap="round" opacity=".6"/>'
             f'<path d="{gladko(vul)}" fill="none" stroke="{INK2}" stroke-width=".6" stroke-dasharray="2 3"/>')
    for s in (330, 690, 990):
        a_, b_ = px(*_bereh(BUG_NYZ, s, 200)), px(*_bereh(BUG_NYZ, s + 20, 58))
        o.append(f'<path d="M{a_[0]:.1f} {a_[1]:.1f} Q{(a_[0] + b_[0]) / 2 + 7:.1f} {(a_[1] + b_[1]) / 2:.1f} {b_[0]:.1f} {b_[1]:.1f}" fill="none" stroke="{INK2}" stroke-width=".7" stroke-dasharray="1.5 2.5"/>')
    # дальній кут — пунктиром
    kut = [M[n] for n in (5, 6, 7, 8, 14)]
    cx, cy = sum(x for x, _ in kut) / 5, sum(y for _, y in kut) / 5
    o.append(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="62" ry="40" fill="{INK2}" opacity=".05" stroke="{INK2}" stroke-width=".7" stroke-dasharray="3 3"/>')
    # хати
    for n, (x, y) in sorted(M.items(), key=lambda q: q[1][1]):
        r = rr.get(n)
        if not r:
            continue
        holovna = n in (1, 3)
        o.append(f'<g class="sh" data-n="Двір {n}: {e(r["dvir"])}" data-q="статок {r.get("statok")} з 5 · {e(STATOK.get(r.get("statok"), ("?",))[0])}" '
                 f'data-z="{e(z_ryadka(r))}" data-i="khata" tabindex="0" role="button">'
                 f'<rect x="{x - 14:.1f}" y="{y - 14:.1f}" width="28" height="24" fill="transparent"/>')
        L.zainiaty(hata(o, round(x, 1), round(y, 1), n, r.get("statok"), holovna, rnd))
        o.append("</g>")
    # яма громади — за повіткою двору Ансіли [запис]
    yx, yy = ax + 2, ay - 15
    o.append(f'<circle cx="{yx:.1f}" cy="{yy:.1f}" r="3" fill="{POLE}" stroke="{CHERV}" stroke-width="1"/>'
             f'<path d="M{yx - 2:.1f} {yy:.1f} h4 M{yx:.1f} {yy - 2:.1f} v4" stroke="{CHERV}" stroke-width=".8"/>')
    L.zainiaty((yx - 4, yy - 4, yx + 4, yy + 4))
    # криниця — коло батьківського двору (розд. 231: «Гундісові скажи, щоб криницю почистив»); місце — [МОДЕЛЬ]
    kr = px(*_bereh(BUG_NYZ, 948, 168))
    o.append(f'<g transform="translate({kr[0]:.1f} {kr[1]:.1f})"><circle r="3.2" fill="{VODA2}" stroke="{INK}" stroke-width=".9"/>'
             f'<path d="M-6 -9 L3 2 M-6 -9 l-2 3" stroke="{INK}" stroke-width=".9" fill="none"/></g>')
    L.zainiaty((kr[0] - 8, kr[1] - 10, kr[0] + 4, kr[1] + 4))
    # бугай громади біля двору 11, череда на толоці
    bx, by = M[11]
    _korova(o, bx - 22, by + 4, 1.15, INK)
    L.zainiaty((bx - 27, by, bx - 15, by + 8))
    for k in range(8):
        _korova(o, 440 + k * 8 + rnd.uniform(-3, 3), 206 + rnd.uniform(-6, 6), .85)
    L.zainiaty((432, 197, 510, 215))
    # тин між двором Ансіли й Гайниним
    (x1, y1), (x3, y3) = M[1], M[3]
    o.append(f'<path d="M{(x1 + x3) / 2:.1f} {(y1 + y3) / 2 - 12:.1f} q3 7 0 14 t0 14" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="1 1.5"/>')
    # ───── підписи: спершу дворів, тоді решти
    SPR = ((0, 17), (0, -18), (21, 4, "start"), (-21, 3, "end"), (0, 25), (0, -26), (20, 13, "start"), (-20, 13, "end"), (22, -10, "start"), (-20, -10, "end"), (0, 33), (-26, 18, "end"), (26, 18, "start"), (0, -34))
    for n, (x, y) in sorted(M.items(), key=lambda q: (q[0] not in (1, 3, 2, 4), q[1][1])):
        r = rr.get(n)
        if not r:
            continue
        holovna = n in (1, 3)
        L.napys(x, y, korotko(r.get("dvir", "")), 9 if holovna else 7.8, SPR, kolir=CHERV if holovna else INK, bold=holovna)
    tekst = [
        (yx, yy, "яма громади", 7.2, ((6, -4, "start"), (0, -8), (-6, -4, "end"), (-6, -12, "end"), (0, -22), (-8, -20, "end")), dict(kolir=CHERV, ital=True, bold=True)),
        (kr[0], kr[1], "криниця", 7.2, ((-8, 10, "end"), (6, 10, "start"), (0, -12)), dict(kolir=INK2, ital=True)),
        (bx - 21, by + 8, "бугай", 6.8, ((0, 8), (-8, 3, "end"), (0, -8)), dict(kolir=INK2, ital=True)),
        (470, 196, "череда громади", 7.6, ((0, -2), (0, 30)), dict(kolir=INK2, ital=True)),
        (kx, ky, "поле поховань", 9, ((0, -20), (0, 20)), dict(kolir=INK, bold=True)),
        (kx, ky, "≈500 м від двору Ансіли, на схилі", 7.2, ((0, 18), (-20, 18), (0, -34)), dict(kolir=INK2, ital=True)),
        (cx, cy, "дальній кут", 8.6, ((0, -46), (-66, 0, "end"), (0, 50)), dict(kolir=INK2, ital=True)),
        (406, 150, "нивки громади", 9.5, ((0, 18), (0, -100)), dict(kolir=INK, ital=True)),
        (222, 60, "перша балка", 8, ((-6, 6, "end"), (8, 0, "start")), dict(kolir=INK2, ital=True)),
        (gx - 60, gy - 30, "плавні, очерет", 8, ((0, 0), (-10, 50), (20, -20)), dict(kolir=LIS, ital=True)),
    ]
    for x, y, t_, sz, sp, kw in tekst:
        L.napys(x, y, t_, sz, sp, **kw)
    kx2, ky2 = px(*_bereh(BUG_NYZ, 560, 84))
    L.napys(kx2, ky2, "круча", 8.6, ((0, 0), (40, 30), (-40, -30)), kolir=INK, ital=True)
    # назви рік — уздовж русла
    for t_, s_, d_, kut, sz, ls in (("Південний Буг", 680, 0, 37, 15, ".35em"),):
        x_, y_ = px(*_bereh(BUG_NYZ, s_, d_))
        for st in (f'fill="none" stroke="{VODA2}" stroke-width="3.5" stroke-linejoin="round"', f'fill="{INK}" opacity=".62"'):
            o.append(f'<text font-family="Georgia,serif" font-size="{sz}" {st} font-style="italic" letter-spacing="{ls}" text-anchor="middle" '
                     f'transform="translate({x_:.0f} {y_ + 4:.0f}) rotate({kut})">{t_}</text>')
    sx, sy = 70, 172
    o.append(f'<text font-family="Georgia,serif" font-size="11" fill="{INK}" opacity=".62" font-style="italic" letter-spacing=".3em" text-anchor="middle" '
             f'transform="translate({sx} {sy}) rotate(22)">Синюха</text>')
    L.zainiaty((sx - 40, sy - 22, sx + 40, sy + 14))
    # стрілки за межі плану (відстані — з книги)
    L.napys(16, 88, "← брід через Синюху — ≈8 верст угору (≈8,5 км)", 8, ((0, 0, "start"),), kolir=INK2, ital=True)
    L.napys(16, 100, "Синюхин Брід — ≈18 км на пн. сх., угору по Синюсі", 8, ((0, 0, "start"),), kolir=INK2, ital=True)
    L.napys(16, 112, "← друга й третя балка, луки — далі вгору по Синюсі", 8, ((0, 0, "start"),), kolir=INK2, ital=True)
    L.napys(16, H - 182, "↙ Кінецьпіль, при гирлі Кодими — 7 верст угору по Бугу (≈7,5 км)", 8, ((0, 0, "start"),), kolir=INK2, ital=True)
    L.napys(W - 16, H - 24, "Кам'яний Міст — ≈14 км на пд. сх. ↘", 8, ((0, 0, "end"),), kolir=INK2, ital=True)
    L.napys(170, 350, "правий берег · заплавний ліс і лозняк", 8.4, ((0, 0), (30, 40), (-20, 60)), kolir=LIS, ital=True)
    L.napys(560, 260, "лівий берег · степова тераса", 8.4, ((0, 0), (40, -20), (60, 20)), kolir=INK2, ital=True)
    # рамка з поділками по 100 м
    o.append(f'<rect x="3" y="3" width="{W - 6}" height="{H - 6}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
             f'<rect x="7" y="7" width="{W - 14}" height="{H - 14}" fill="none" stroke="{INK}" stroke-width=".5"/>')
    for k in range(100, 1800, 100):
        h_ = 9 if k % 500 == 0 else 5
        o.append(f'<path d="M{k * KPX:.0f} 3 v{h_} M{k * KPX:.0f} {H - 3} v-{h_}" stroke="{INK}" stroke-width=".6"/>')
    for k in range(100, 1400, 100):
        h_ = 9 if k % 500 == 0 else 5
        o.append(f'<path d="M3 {k * KPX:.0f} h{h_} M{W - 3} {k * KPX:.0f} h-{h_}" stroke="{INK}" stroke-width=".6"/>')
    # картуш
    o.append(f'<g transform="translate({W / 2 + 60:.0f} 26)"><path d="M-160 -14 h320 l-8 18 l8 18 h-320 l8 -18 z" fill="{PAP}" stroke="{INK}" stroke-width=".9"/>'
             f'<text y="3" text-anchor="middle" font-family="Georgia,serif" font-size="14" font-weight="bold" fill="{INK}" letter-spacing=".08em">СЕЛО НАД ГИРЛОМ СИНЮХИ</text>'
             f'<text y="16" text-anchor="middle" font-family="Georgia,serif" font-size="8.4" font-style="italic" fill="{INK2}">лівий берег Бугу · зима 385/86 · план у масштабі</text></g>')
    # масштаб: метри й кроки — на папірці внизу посередині
    mx0, my0 = 250, H - 34
    o.append(f'<rect x="{mx0 - 10}" y="{my0 - 20}" width="232" height="38" fill="{PAP}" stroke="{INK}" stroke-width=".6" opacity=".94"/>')
    for i, v in enumerate((0, 100, 200, 300, 400, 500)):
        if i < 5:
            o.append(f'<rect x="{mx0 + v * KPX:.1f}" y="{my0}" width="{100 * KPX:.1f}" height="4" fill="{INK if i % 2 == 0 else PAP}" stroke="{INK}" stroke-width=".5"/>')
        o.append(f'<text x="{mx0 + v * KPX:.1f}" y="{my0 - 4}" text-anchor="middle" font-family="Georgia,serif" font-size="7.6" fill="{INK}">{v}</text>')
    o.append(f'<text x="{mx0 + 500 * KPX + 5:.1f}" y="{my0 + 4}" font-family="Georgia,serif" font-size="8" fill="{INK}">м</text>')
    o.append(f'<text x="{mx0}" y="{my0 + 13}" font-family="Georgia,serif" font-size="7" font-style="italic" fill="{INK2}">500 м ≈ 670 кроків ≈ пів версти · хати в 2–3 рази більші за масштаб</text>')
    # легенда статку
    lx, ly = 22, H - 118
    o.append(f'<rect x="{lx - 8}" y="{ly - 14}" width="108" height="90" fill="{PAP}" stroke="{INK}" stroke-width=".7" opacity=".94"/>')
    napys(o, lx, ly, "статок двору", 8.2, kolir=INK, bold=True, anchor="start", halo=False)
    for i, (k, (nz, kol)) in enumerate(sorted(STATOK.items(), reverse=True)):
        o.append(f'<rect x="{lx}" y="{ly + 7 + i * 13}" width="12" height="9" fill="{kol}" stroke="{INK}" stroke-width=".5"/>')
        napys(o, lx + 18, ly + 15 + i * 13, f"{k} — {nz}", 7.8, kolir=INK, anchor="start", halo=False)
    troiandа(o, 664, 96, 16)
    o.append(f'<text x="{W - 12}" y="{H - 10}" text-anchor="end" font-family="Georgia,serif" font-size="6.2" fill="{INK2}">русла рік — © учасники OpenStreetMap</text>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#KHvin)" pointer-events="none"/></svg>')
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


def selo_html(dv):
    if not dv or not dv.get("riadky"):
        return ""
    rr = dv["riadky"]
    from collections import Counter
    c = Counter(r.get("statok") for r in rr)
    zved = " · ".join(f"{STATOK[k][0]} {c[k]}" for k in sorted(c) if k in STATOK)
    return (f"<h3>Село — {len(rr)} дворів</h3>"
            f'<p class="de">Кожна хата й хто в ній. Колір хати — статок двору ({e(zved)}). Торкни хату чи картку — усе, що відомо. '
            "План у масштабі: русла Бугу й Синюхи — справжні, з OpenStreetMap; село — на лівому березі Бугу при гирлі Синюхи. "
            "Що де — як каже книга: двір Ансіли на краю, за сто кроків від братового, Мерилин — при ньому, Гайнин — за тином, "
            "є «дальній кут», двір «з-під кручі» й бугай «над річкою», поле поховань — за пів версти (≈500 м), три балки — вгору по Синюсі. "
            "Решту хат, криницю, нивки й напрямки поставлено так, щоб читалось [МОДЕЛЬ]; самі хати намальовано в 2–3 рази більшими, ніж у масштабі.</p>"
            f'<figure class="khk">{plan_sela(dv)}</figure>'
            + blok_sela(dv)
            + '<p class="de">● — дорослі, • — діти (за тріскою). Імена господарів, яких книга не назвала, кинуто за звичаєм і записано в журнал кидків.</p>')


CSS = """
.selosvg .sh{cursor:pointer}.selosvg .sh:focus-visible{outline:2px solid var(--notch)}.selosvg .sh:hover path:first-of-type{filter:brightness(1.08)}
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
