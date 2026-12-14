"""План двору Ансіли (тепер Гайниного) і список того, що можна збудувати — для сторінки «Двір і господарство».

Що стоїть — з state/mayno.json → rozbudova.budivli (єдине місце будівель) і state/mistsevist.md §1 [запис]. План у масштабі
(1 м = 6 px): розміри — з doslidzhennya/rozbudova.md [МОДЕЛЬ]; де що стоїть — з книги («за повіткою», «з боку старої землянки»,
«за тином», брат за сто кроків) і в узгодженні з планом села tools/selo_plan.py; решта — [МОДЕЛЬ]. Що треба й можна збудувати —
те, що рушій будови (tools/budova.py, doslidzhennya/budova.md) рахує на наступну пору після останнього знімка pidsumky_por;
номер на плані — budova-dani.json → proekty[].mapa.n.
Стиль — той самий пергамент, що й у tools/karty_hud.py.
"""
import html
import json
import math
import random
import re
from pathlib import Path
from types import SimpleNamespace

from karty_hud import DEFS, PAP, PAP2, INK, INK2, VODA, LIS, LIS2, POLE, CHERV, ZOL, napys, ramka, troiandа, gladko

KOR = Path(__file__).resolve().parent.parent
e = html.escape


def _budova():
    import sys
    sys.path.insert(0, str(KOR / "tools"))
    import budova
    return budova


def _bud(budivli, slovo):
    for r in budivli or []:
        if r and slovo in r[0]:
            return r
    return None


def _klik(nazva, q, z, inner, i=""):
    return (f'<g class="dp" role="button" tabindex="0" data-n="{e(nazva)}" data-q="{e(q)}" data-z="{e(z)}" data-i="{e(i)}">'
            + inner + "</g>")


K = 6.0            # px на метр
Y0 = 24            # під картуш


def M(xm, ym):
    """Метри від лівого верхнього кута плану (схід — праворуч, південь — униз) → px."""
    return (xm * K, Y0 + ym * K)


def _strikha(x, y, w, h, kol):
    """Дах під соломою: прямокутник із гребенем і рядами снопиків."""
    s = [f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="1.5" fill="{kol}" stroke="{INK}" stroke-width="1.2"/>']
    s.append(f'<path d="M{x - w / 2 + 1:.1f} {y:.1f} h{w - 2:.1f}" stroke="{ZOL}" stroke-width="2.2"/>')
    for k in range(1, int(w // 3.2)):
        xx = x - w / 2 + k * 3.2
        s.append(f'<path d="M{xx:.1f} {y - h / 2 + 1.5:.1f} l-1.2 {h / 2 - 2:.1f} M{xx:.1f} {y + 1.5:.1f} l1.2 {h / 2 - 3:.1f}" stroke="{INK2}" stroke-width=".45" opacity=".55"/>')
    return "".join(s)


def _vil(x, y, s=1.0, kol=None):
    kol = kol or INK
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s})"><ellipse rx="5.2" ry="2.4" fill="{kol}" opacity=".85"/>'
            f'<ellipse cx="5.6" cy="-1.2" rx="1.9" ry="1.4" fill="{kol}"/><path d="M5 -2.4 l1.2 -1.8 M6.6 -2.4 l.4 -1.9" stroke="{kol}" stroke-width=".6"/>'
            f'<path d="M-3.6 1.6 v3 M-1.6 1.6 v3 M2 1.6 v3 M3.8 1.6 v3" stroke="{kol}" stroke-width=".8"/></g>')


def plan_dvoru(d, proekty):
    """План двору в масштабі 1 м = 6 px. Що стоїть — з книги; розміри — з дослідження (doslidzhennya/rozbudova.md):
    наземна хата черняхівців у середньому ≈38 м², повітки 3–11 м², зернові ями ≈1,3 м у діаметрі. Взаємне
    розташування — як на плані села (tools/selo_plan.py): Буг і круча на пд. сх., брат на пн. зх., Гайна на сх., Мерила на пд."""
    s = d.get("selo", {})
    bud = _budova().budivli_riadky(d)
    rnd = random.Random(356)
    W, H = int(80 * K), int(Y0 + 56 * K)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="План двору Ансіли й Гайни в масштабі" xmlns="http://www.w3.org/2000/svg">', DEFS,
         f'<rect width="{W}" height="{H}" fill="{PAP}"/><rect width="{W}" height="{H}" fill="{PAP}" filter="url(#KHpap)"/>']
    # сітка 10 м — ледь видно
    for k in range(10, 80, 10):
        o.append(f'<path d="M{k * K:.0f} {Y0} V{H}" stroke="{INK2}" stroke-width=".25" opacity=".22"/>')
    for k in range(10, 56, 10):
        o.append(f'<path d="M0 {Y0 + k * K:.0f} H{W}" stroke="{INK2}" stroke-width=".25" opacity=".22"/>')
    # трава
    for _ in range(170):
        x, y = rnd.uniform(12, W - 12), rnd.uniform(Y0 + 8, H - 12)
        o.append(f'<use href="#KHtr" x="{x:.1f}" y="{y:.1f}"/>')
    # тин двору ≈ 64 × 46 м
    cx, cy = M(37, 27)
    rx, ry = 32 * K, 22.5 * K
    T = [(cx + rx * math.cos(a) * (1 + rnd.uniform(-.025, .025)), cy + ry * math.sin(a) * (1 + rnd.uniform(-.025, .025)))
         for a in [i * 6.2832 / 36 for i in range(36)]]
    T.append(T[0])
    o.append(f'<path d="{gladko(T)}" fill="{PAP2}" opacity=".45"/>')
    o.append(f'<path d="{gladko(T)}" fill="none" stroke="{INK2}" stroke-width="2.6" stroke-dasharray="1 2.4" stroke-linecap="round"/>')
    # ворота на захід і стежки (утоптані)
    vx, vy = M(5.4, 24)
    hx, hy = M(30, 27)
    for a_, b_ in ((M(5.4, 24), M(27, 30.5)), (M(33, 30.5), M(52, 31)), (M(33, 30.5), M(30, 42)), (M(30, 23.5), M(44, 16))):
        o.append(f'<path d="M{a_[0]:.1f} {a_[1]:.1f} Q{(a_[0] + b_[0]) / 2:.1f} {(a_[1] + b_[1]) / 2 + 6:.1f} {b_[0]:.1f} {b_[1]:.1f}" fill="none" stroke="{POLE}" stroke-width="5" stroke-linecap="round" opacity=".75"/>')
    o.append(f'<path d="M{vx:.1f} {vy - 9:.1f} v18" stroke="{INK}" stroke-width="2"/><path d="M{vx - 3:.1f} {vy - 9:.1f} l6 18 M{vx + 3:.1f} {vy - 9:.1f} l-6 18" stroke="{INK2}" stroke-width=".6"/>')
    napys(o, vx + 6, vy - 12, "ворота", 7, kolir=INK2, ital=True, anchor="start")

    # город ≈11 × 11 м — на пн. зх.
    gx, gy = M(22, 16.5)
    gw = 11 * K
    o.append(f'<rect x="{gx - gw / 2:.1f}" y="{gy - gw / 2:.1f}" width="{gw:.1f}" height="{gw:.1f}" fill="{LIS2}" opacity=".28"/>')
    for i in range(12):
        o.append(f'<path d="M{gx - gw / 2 + 3:.1f} {gy - gw / 2 + 4 + i * 5.8:.1f} h{gw - 6:.1f}" stroke="{LIS}" stroke-width=".9" stroke-dasharray="2.5 1.6"/>')
    o.append(_klik("Город", "≈11 × 11 м, оцінка", "Ріпа, цибуля, часник, горох і боби — те, що в коморі [запис]. Де саме й скільки — не записано; розмір — оцінка [МОДЕЛЬ].",
                   f'<rect x="{gx - gw / 2:.1f}" y="{gy - gw / 2:.1f}" width="{gw:.1f}" height="{gw:.1f}" fill="transparent"/>'))
    napys(o, gx, gy + gw / 2 + 10, "город", 8.6, kolir=INK)

    # хата ≈7,4 × 5,2 м (≈38 м²)
    hw, hh = 7.4 * K, 5.2 * K
    rb = _bud(bud, "хата")
    hut = (_strikha(hx, hy, hw, hh, PAP)
           + f'<circle cx="{hx + hw / 2 - 7:.1f}" cy="{hy + hh / 2 - 7:.1f}" r="5" fill="{PAP2}" stroke="{CHERV}" stroke-width="1"/>'
           + f'<path d="M{hx + hw / 2 - 7:.1f} {hy + hh / 2 - 12:.1f} v-3" stroke="{INK2}" stroke-width="1.4"/>'
           + f'<rect x="{hx - 3:.1f}" y="{hy + hh / 2 - 1:.1f}" width="6" height="3" fill="{INK}"/>')
    o.append(_klik("Хата", rb[1] if rb else "1", (rb[2] if rb else "") + " Розмір ≈7,4 × 5,2 м — середня наземна хата черняхівців, ≈38 м² [МОДЕЛЬ].", hut, "khata"))
    napys(o, hx + 4, hy - hh / 2 - 15, "хата 356 · ≈7 × 5 м", 8.6, kolir=INK, bold=True)
    napys(o, hx + hw / 2 - 7, hy + hh / 2 + 9, "піч", 6.6, kolir=CHERV, ital=True)
    napys(o, hx - hw / 2 + 5, hy - 4, "ларь", 6.6, kolir=INK2, ital=True, anchor="start")
    # дрова під східною стіною
    for k in range(5):
        o.append(f'<path d="M{hx + hw / 2 + 2:.1f} {hy - 10 + k * 4.2:.1f} h7" stroke="{INK2}" stroke-width="2.6" stroke-linecap="round"/>'
                 f'<circle cx="{hx + hw / 2 + 9:.1f}" cy="{hy - 10 + k * 4.2:.1f}" r="1.3" fill="{POLE}" stroke="{INK2}" stroke-width=".4"/>')
    napys(o, hx + hw / 2 + 13, hy + 1, "дрова", 6.6, kolir=INK2, ital=True, anchor="start")

    # повітка ≈6 × 4 м — на пн. сх. від хати
    px_, py_ = M(46, 14)
    pw, ph = 6 * K, 4 * K
    rb = _bud(bud, "повітка")
    o.append(_klik("Повітка", rb[1] if rb else "1", (rb[2] if rb else "") + " Розмір ≈6 × 4 м — оцінка [МОДЕЛЬ].", _strikha(px_, py_, pw, ph, PAP2)))
    napys(o, px_, py_ + ph / 2 + 9, "повітка", 8.6, kolir=INK, bold=True)

    # яма громади — за повіткою
    yx, yy = M(46, 7.5)
    ya = s.get("yama_hromady")
    yq = ya[1] if isinstance(ya, list) and len(ya) > 1 and not isinstance(ya[0], list) else ""
    yz = ya[2] if isinstance(ya, list) and len(ya) > 2 and not isinstance(ya[0], list) else ""
    r_ = .75 * K
    o.append(_klik("Яма громади", yq, yz, f'<circle cx="{yx:.1f}" cy="{yy:.1f}" r="{r_ + 2:.1f}" fill="{POLE}" stroke="{INK}" stroke-width="1"/>'
                   f'<path d="M{yx - r_:.1f} {yy:.1f} h{2 * r_:.1f} M{yx:.1f} {yy - r_:.1f} v{2 * r_:.1f}" stroke="{CHERV}" stroke-width="1.1"/>'))
    napys(o, yx - 12, yy - 1, "яма громади", 8, kolir=CHERV, bold=True, anchor="end")
    napys(o, yx - 12, yy + 8, "за повіткою", 6.8, kolir=INK2, ital=True, anchor="end")

    # стіжок ≈5 м у діаметрі
    sx, sy = M(60, 12)
    rb = _bud(bud, "стіжок")
    r_ = 2.5 * K
    st = (f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r_:.1f}" fill="{POLE}" stroke="{INK}" stroke-width="1"/>'
          + "".join(f'<path d="M{sx:.1f} {sy:.1f} L{sx + r_ * math.cos(a):.1f} {sy + r_ * math.sin(a):.1f}" stroke="{INK2}" stroke-width=".45" opacity=".6"/>'
                    for a in [i * 6.2832 / 14 for i in range(14)])
          + f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="2" fill="{INK}"/>')
    o.append(_klik("Стіжок", rb[1] if rb else "1", (rb[2] if rb else "") + " Ширина ≈5 м — оцінка [МОДЕЛЬ].", st))
    napys(o, sx, sy + r_ + 10, "стіжок", 8.6, kolir=INK, bold=True)

    # загорода ≈12 × 9 м з худобою
    zx, zy = M(60, 31)
    rb = _bud(bud, "загорода")
    zg = (f'<ellipse cx="{zx:.1f}" cy="{zy:.1f}" rx="{6 * K:.1f}" ry="{4.5 * K:.1f}" fill="{LIS2}" opacity=".22"/>'
          f'<ellipse cx="{zx:.1f}" cy="{zy:.1f}" rx="{6 * K:.1f}" ry="{4.5 * K:.1f}" fill="none" stroke="{INK}" stroke-width="1.8" stroke-dasharray="1 3" stroke-linecap="round"/>')
    for k, (dx, dy, sc, kl) in enumerate(((-18, -8, 1.15, INK), (-2, -10, 1.15, INK), (14, -2, 1, INK2), (-14, 8, 1, INK2), (6, 10, .8, INK2), (20, 12, .8, INK2))):
        zg += _vil(zx + dx, zy + dy, sc, kl)
    o.append(_klik("Загорода", rb[1] if rb else "1", (rb[2] if rb else "") + " Розмір ≈12 × 9 м — оцінка [МОДЕЛЬ]. Худоба — за статтю й віком вище на сторінці.", zg))
    napys(o, zx, zy + 4.5 * K + 11, "загорода", 8.6, kolir=INK, bold=True)

    # зернові ями (три), ≈1,3 м у діаметрі
    rb = _bud(bud, "ями")
    jamy = [M(40 + k * 2.6, 37.5 + (k % 2) * 1.4) for k in range(3)]
    r_ = .65 * K
    pits = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r_ + 1.2:.1f}" fill="{POLE}" stroke="{INK}" stroke-width=".9"/>'
                   f'<path d="M{x - r_:.1f} {y:.1f} h{2 * r_:.1f}" stroke="{INK2}" stroke-width="1.4"/>' for x, y in jamy)
    o.append(_klik("Зернові ями", rb[1] if rb else "3", (rb[2] if rb else "") + " Кожна ≈1,3 м завширшки [МОДЕЛЬ].", pits))
    napys(o, jamy[1][0], jamy[1][1] + 15, "зернові ями ×3", 8.2, kolir=INK, bold=True)

    # курник — стара землянка ≈4,5 × 3,5 м, на пд., з боку Мерилиного двору
    kx, ky = M(27, 45)
    rb = _bud(bud, "курник")
    kw, kh = 4.5 * K, 3.5 * K
    kur = (f'<rect x="{kx - kw / 2:.1f}" y="{ky - kh / 2:.1f}" width="{kw:.1f}" height="{kh:.1f}" rx="4" fill="{PAP2}" stroke="{INK}" stroke-width="1"/>'
           f'<path d="M{kx - kw / 2 + 2:.1f} {ky:.1f} h{kw - 4:.1f}" stroke="{ZOL}" stroke-width="1.6"/>'
           f'<path d="M{kx - 3:.1f} {ky + kh / 2:.1f} v4 h6 v-4" fill="{INK2}" stroke="{INK}" stroke-width=".5"/>')
    for k in range(6):
        x_, y_ = kx - 18 + k * 7 + rnd.uniform(-2, 2), ky + kh / 2 + 9 + rnd.uniform(-2, 3)
        kur += (f'<g transform="translate({x_:.1f} {y_:.1f})"><ellipse rx="2" ry="1.4" fill="{PAP}" stroke="{INK}" stroke-width=".5"/>'
                f'<circle cx="1.9" cy="-1.3" r=".9" fill="{PAP}" stroke="{INK}" stroke-width=".4"/><path d="M2.6 -1.6 l.9 .2" stroke="{CHERV}" stroke-width=".5"/></g>')
    o.append(_klik("Курник — стара землянка", rb[1] if rb else "1", (rb[2] if rb else "") + " Перша Ансілина хата (355–356). Розмір ≈4,5 × 3,5 м [МОДЕЛЬ].", kur))
    napys(o, kx - kw / 2 - 5, ky - 1, "курник", 8.4, kolir=INK, bold=True, anchor="end")
    napys(o, kx - kw / 2 - 5, ky + 8, "стара землянка", 6.8, kolir=INK2, ital=True, anchor="end")

    # сусіди й напрямки (відстані — як на плані села)
    # 14.12.2026 (рецензія): напрямки й метри — з плану села (selo_plan.vid_dvoru_ansily), не вписані окремо
    from selo_plan import vid_dvoru_ansily
    v = vid_dvoru_ansily()
    napys(o, 14, Y0 + 24, f"{v['dahamund'][0]} до Дагамунда ≈{v['dahamund'][1]} м (сто кроків)", 7.6, kolir=INK2, ital=True, anchor="start")
    napys(o, W - 14, Y0 + 150, f"Гайнин двір, за тином, ≈{v['hayna'][1]} м {v['hayna'][0]}", 7.6, kolir=CHERV, ital=True, bold=True, anchor="end")
    napys(o, W - 74, H - 14, f"{v['meryla'][0]} Мерилин двір ≈{v['meryla'][1]} м", 7.6, kolir=INK2, ital=True, anchor="middle")
    napys(o, 14, H - 14, f"{v['kruch'][0]} до кручі ≈{v['kruch'][1]} м · до Бугу ≈{v['bug'][1]} м", 7.6, kolir=VODA, ital=True, anchor="start")
    napys(o, 14, Y0 + 36, f"{v['kryn'][0]} до криниці коло Дагамундового двору ≈{v['kryn'][1]} м", 7.6, kolir=INK2, ital=True, anchor="start")

    # проєкти — пунктиром і номером, прив'язані до будівель
    kotvy = {1: (hx - hw / 2 + 4, hy - hh / 2 - 2, None), 2: (sx + 16, sy - 15, (sx, sy, 2.5 * K + 5)),
             3: (yx + 14, yy - 8, (yx + 18, yy, 6)), 4: (hx - 12, hy + 9, (hx - 12, hy + 3, 7)),
             5: (kx + kw / 2 + 4, ky - kh / 2 - 2, None), 6: (gx + gw / 2 + 2, gy - gw / 2 - 2, None),
             7: (M(12, 40)[0] + 10, M(12, 40)[1] - 10, (M(12, 40)[0], M(12, 40)[1], 9)), 8: (hx + hw / 2 + 4, hy - hh / 2 - 4, None)}
    # роботи рушія над самою хатою (дах, стовпи, стіни, піч), повіткою й Гайниною хатою
    for n_ in (12, 13, 14, 17):
        kotvy[n_] = kotvy[1]
    kotvy[16] = (hx + 6, hy + 2, None)
    kotvy[18] = (px_ + pw / 2 + 4, py_ - ph / 2 - 2, None)
    kotvy[19] = (W - 24, Y0 + 136, None)
    zaniato = {}
    for p in proekty:
        if p["n"] not in kotvy:
            continue
        x, y, kolo = kotvy[p["n"]]
        k_ = zaniato.get((x, y), 0)  # кілька робіт на одній будівлі — номери рядком
        zaniato[(x, y)] = k_ + 1
        x += 14 * k_
        kol = CHERV if p["status"] == "треба" else ZOL
        z = f'{p["status"]}. Праця: {p["pratsia"]}; коли: {p["koly"]}. Матеріал: {p["material"]}. Дасть: {p["dast"]}. Ризик: {p["ryzyk"]}. {p["chomu"]}'
        ring = ""
        if p["n"] == 6:
            ring = f'<rect x="{gx - gw / 2 - 5:.1f}" y="{gy - gw / 2 - 5:.1f}" width="{gw + 10:.1f}" height="{gw + 10:.1f}" fill="none" stroke="{kol}" stroke-width="1.1" stroke-dasharray="4 3"/>'
        elif p["n"] == 8:
            ring = f'<rect x="{hx - hw / 2 - 7:.1f}" y="{hy - hh / 2 - 7:.1f}" width="{hw + 14:.1f}" height="{hh + 14:.1f}" rx="8" fill="none" stroke="{kol}" stroke-width="1" stroke-dasharray="2 3"/>'
        elif p["n"] == 5:
            ring = f'<rect x="{kx + kw / 2 + 4:.1f}" y="{ky - 6:.1f}" width="12" height="12" fill="none" stroke="{kol}" stroke-width="1.1" stroke-dasharray="3 2.5"/>'
        elif kolo:
            ring = f'<circle cx="{kolo[0]:.1f}" cy="{kolo[1]:.1f}" r="{kolo[2]:.1f}" fill="none" stroke="{kol}" stroke-width="1.1" stroke-dasharray="3 2.5"/>'
        badge = (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.4" fill="{kol}" stroke="{PAP}" stroke-width="1"/>'
                 f'<text x="{x:.1f}" y="{y + 3:.1f}" text-anchor="middle" font-family="Georgia,serif" font-size="8" font-weight="bold" fill="{PAP}">{p["n"]}</text>')
        o.append(_klik(f'{p["n"]}. {p["nazva"]}', p["status"], z, ring + badge))

    # рамка, картуш, троянда, масштаб, легенда
    ramka(o, SimpleNamespace(W=W, H=H), "ДВІР АНСІЛИ", "тепер Гайнин · план у масштабі")
    troiandа(o, W - 30, 66, 12)
    mx0, my0 = W - 150, H - 44
    for i in range(2):
        o.append(f'<rect x="{mx0 + i * 10 * K:.1f}" y="{my0}" width="{10 * K:.1f}" height="3.5" fill="{INK if i == 0 else PAP}" stroke="{INK}" stroke-width=".5"/>')
    for v in (0, 10, 20):
        o.append(f'<text x="{mx0 + v * K:.1f}" y="{my0 - 3}" text-anchor="middle" font-family="Georgia,serif" font-size="7.4" fill="{INK}">{v}</text>')
    o.append(f'<text x="{mx0 + 20 * K + 5:.1f}" y="{my0 + 4}" font-family="Georgia,serif" font-size="7.6" fill="{INK}">м</text>'
             f'<text x="{mx0}" y="{my0 + 13}" font-family="Georgia,serif" font-size="6.6" font-style="italic" fill="{INK2}">клітинка — 10 м</text>')
    o.append(f'<g transform="translate({W - 150} {H - 74})"><circle r="5" fill="{CHERV}"/><text x="9" y="3" font-family="Georgia,serif" font-size="7.6" fill="{INK}">треба</text>'
             f'<circle cx="44" r="5" fill="{ZOL}"/><text x="53" y="3" font-family="Georgia,serif" font-size="7.6" fill="{INK}">можна</text>'
             f'<text x="0" y="15" font-family="Georgia,serif" font-size="7" font-style="italic" fill="{INK2}">номер — зі списку нижче</text></g>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#KHvin)" pointer-events="none"/></svg>')
    return "".join(o)


def proekty_html(proekty, shchoroku=""):
    o = ['<div class="rbs">']
    for p in proekty:
        st = {"треба": "t", "можна": "m"}.get(p["status"], "n")
        z = f'Праця: {p["pratsia"]}. Коли: {p["koly"]}. Матеріал: {p["material"]}. Дасть: {p["dast"]}. Ризик: {p["ryzyk"]}. {p["chomu"]}'
        o.append(f'<button class="rb {st}" data-n="{e(str(p["n"]) + ". " + p["nazva"])}" data-q="{e(p["status"])}" data-z="{e(z)}" data-i="">'
                 f'<span class="rn">{p["n"]}</span><span class="rt">{e(p["nazva"])}</span><span class="rs">{e(p["status"])}</span>'
                 f'<span class="rp">{e(p["pratsia"])} · {e(p["koly"])}</span><span class="rd">{e(p["dast"])}</span></button>')
    o.append("</div>")
    if shchoroku:
        o.append(f'<p class="de">{e(shchoroku)}</p>')
    return "".join(o)


ZNOS = {"dakh_stiny": "дах і стіни", "pich": "піч і долівка", "instrument": "інструмент", "odyah": "одяг", "posud": "посуд", "snasti": "снасті"}
NASTUPNA = {"осінь": "зима", "зима": "весна", "весна": "літо", "літо": "осінь"}


def _chysto(t):
    """Без назв файлів і службових слів — сторінка для читача."""
    t = re.sub(r"\s*\([^()]*\.(?:md|json|py)\b[^()]*\)", "", str(t))
    t = re.sub(r"знос (\w+) ([\d,]+) ≤ ([\d,]+)", lambda m: f"«{ZNOS.get(m.group(1), m.group(1))}» зносились до {m.group(2)} з 10 "
               f"(лагодять, коли нижче {m.group(3)})", t)
    t = re.sub(r";?\s*кого кликати — рішення, скільки прийде — [^)]*", "", t)
    t = re.sub(r"([\d,]+)\s*л-д", lambda m: f"{m.group(1)} {_ld(m.group(1))}", t).replace("л-д", "людино-днів")
    t = re.sub(r"(≈?)([\d,]+(?:–[\d,]+)?)\s+(мір[аиь]?)\b(?!\s*\(≈|,\s*≈)", _kg, t)  # дані для читача — і в кг
    return t.replace("рішення персонажа", "рішення Гайни")


def _ld(n):
    """1 людино-день, 2–4 людино-дні, 5+ і дробові — людино-днів."""
    if "," in n:
        return "людино-дня"
    k = int(n)
    if k % 10 == 1 and k % 100 != 11:
        return "людино-день"
    if k % 10 in (2, 3, 4) and k % 100 not in (12, 13, 14):
        return "людино-дні"
    return "людино-днів"


def _kg(m):
    kg = _budova().kg_miry()
    ch = [float(x.replace(",", ".")) for x in m.group(2).split("–")]
    k = "–".join(str(round(x * kg)) for x in ch)
    if m.string[m.end():m.end() + 1] == ")":  # «(≈15–20 мір)» → «(≈15–20 мір, ≈675–900 кг)»
        return f"{m.group(1)}{m.group(2)} {m.group(3)}, ≈{k} кг"
    return f"{m.group(1)}{m.group(2)} {m.group(3)} (≈{k} кг)"


def proekty_z_rushiia(d):
    """(пора, [робота для сторінки]) — що рушій будови каже на пору після останнього знімка pidsumky_por."""
    import sys
    sys.path.insert(0, str(KOR / "tools"))
    import yadro
    B = _budova()
    por = list(d.get("pidsumky_por", {}))
    if not por or "rozbudova" not in d:
        return "", []
    mm = re.match(r"«(\S+)» (\d+)", por[-1])
    pora0, rik0 = mm.group(1), int(mm.group(2))
    pora = NASTUPNA[pora0]
    rik = rik0 + 1 if pora0 in ("зима", "літо") else rik0  # зима 385/86 → весна 386; літо 386 → осінь 386
    args = ["--rik", str(rik)]
    misy = B.PORY[pora]
    roky = yadro.roky_misiaciv(pora, args, misy)
    y, _ = yadro.load()
    zn = {r_[0]: yadro.chyslo(r_[1]) for r_ in d.get("znos", {}).get("hrupy", [])}
    zbir = []
    B.plan(d, y, pora, misy, roky, "", zn, d["pidsumky_por"][por[-1]].get("tysk_zapysu", []), yadro.komora(d),
           yadro.znak_pory(pora, args), False, zbir, tykho=True)
    out, vilne_n = [], 20
    for p in zbir:
        mp = p.get("mapa") or {}
        n = mp.get("n")
        if n is None:
            n, vilne_n = vilne_n, vilne_n + 1
        a, b = p["ld"]
        pratsia = f"≈{a}" + (f"–{b}" if b != a else "") + " " + _ld(str(b))
        if p.get("toloka"):
            l0, l1 = p["toloka"]["liudei"]
            pratsia += f" (толока {l0}–{l1} людей × {p['toloka']['dniv']} дні, харч ≈{p['kharch_kg']} кг зерна)"
        if p.get("pochato"):
            pratsia += f"; почато {p['pochato']}"
        out.append({"n": n, "nazva": _chysto(p["nazva"]), "status": p["status"], "pratsia": pratsia,
                    "koly": _chysto(p["koly"] + "; " + p["vm"]), "material": _chysto("; ".join(p["material"]) or "свої руки й глина"),
                    "dast": _chysto(p["dae"]), "ryzyk": _chysto(mp.get("ryzyk") or (p["yakshcho_ni"] if p["yakshcho_ni"] != "—" else "—")),
                    "chomu": _chysto("Чому зараз: " + p["chomu"] + "." + (" Спільне — потрібна згода громади." if p["hromada"] else "")
                                     + (f" Це одне з: {p['abo']} — вирішує Гайна." if p.get("abo") else "")),
                    "xy": mp.get("xy")})
    out.sort(key=lambda x: (x["status"] != "треба", x["n"]))
    return f"{pora} {rik}", out


def dvir_plan_html(d):
    pora, pr = proekty_z_rushiia(d)
    return ('<h4>План двору</h4><p class="de">У масштабі: клітинка — 10 м. Що стоїть — з книги; що де — як книга каже («за повіткою», '
            '«з боку старої землянки», «за тином», брат за сто кроків) і як на плані села; розміри будівель — оцінка за розкопками черняхівців [МОДЕЛЬ]. '
            'Хата ≈7 × 5 м, город ≈11 × 11 м, увесь двір у тину ≈64 × 45 м. Торкни будівлю чи номер — побачиш, звідки.</p>'
            f'<figure class="khk">{plan_dvoru(d, pr)}</figure>'
            f'<h4>Що треба й можна збудувати — {e(pora)}</h4><p class="de">Це рахує рушій симуляції на наступну пору: скільки вільних рук '
            'лишається у двору за місяцями після поля, сіна, худоби, дров і хати, скільки років будівлям, який є матеріал. «Треба» — '
            'бо зносилось, постаріло чи недокрито; «можна» — розвиток, коли для нього є причина. Як робили черняхівці: дуб рубали '
            'взимку, лозу різали навесні, очерет — по льоду, солому брали після жнив; велике робили толокою. Будувати чи ні, '
            'вирішує Гайна.</p>' + proekty_html(pr, SHCHOROKU))


SHCHOROKU = ("Щороку без цього все розпадається: обмазка стін — щоосені 1–2 людино-дні; піч перемазати — щоосені; "
             "ями перепалити — 1 день; латати дах смугою — 2–3 дні двох людей.")


CSS = """
.khk .dp{cursor:pointer}
.khk .dp:focus-visible{outline:2px solid var(--notch)}
.rbs{display:grid;grid-template-columns:repeat(auto-fill,minmax(14.5rem,1fr));gap:.45rem;margin:.5rem 0 .8rem}
.rb{display:grid;grid-template-columns:1.6rem 1fr auto;column-gap:.45rem;row-gap:.1rem;text-align:left;font:inherit;
  background:var(--daub-2);color:var(--soot);border:1px solid var(--rule);border-radius:8px;padding:.45rem .55rem;cursor:pointer}
.rb .rn{grid-row:1/4;align-self:start;width:1.45rem;height:1.45rem;border-radius:50%;display:grid;place-items:center;
  font-size:.8rem;font-weight:600;color:#EEE2C4;background:#B08A3E}
.rb.t .rn{background:#9C3B2E}.rb.n{opacity:.62}.rb.n .rn{background:var(--soot-2)}
.rb .rt{font-size:.92rem;font-weight:600;line-height:1.3}
.rb .rs{font-size:.7rem;color:var(--soot-2);text-transform:uppercase;letter-spacing:.05em;align-self:start;padding-top:.15rem}
.rb.t .rs{color:#C0614F}
.rb .rp,.rb .rd{grid-column:2/4;font-size:.78rem;color:var(--soot-2);line-height:1.35}
"""

if __name__ == "__main__":
    import sys
    d = json.loads((KOR / "state/mayno.json").read_text(encoding="utf-8"))
    Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/ans/dvirplan.svg").write_text(plan_dvoru(d, proekty_z_rushiia(d)[1]), encoding="utf-8")
