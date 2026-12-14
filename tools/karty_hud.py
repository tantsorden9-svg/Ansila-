"""Художні карти для сторінки «Двір і господарство» (13.12.2026, прохання Дена, п. 11).

Три карти для читача, а не для знань героя:
  1) місцевість навколо села (≈40 км);
  2) від села до двору reiks над Дністром + умовний план самого двору й табору зігнаних;
  3) шлях Ансіли 360–362 до Дунаю й Олту — у масштабі, з рамками перших двох карт і «світом Гайни».
Під кожною — що з цього Гайна знає сам, а що лише з батькових слів.

Координати — state/heohrafiya.json (як і сторінка «Карта»). Рельєф, ліси, кургани, поля, дороги — умовні знаки
[МОДЕЛЬ]: де саме ліс чи курган, книга не каже; ставимо там, де такий краєвид типовий (байраки, заплави, плато).
Розкид умовних знаків — детермінований (random.Random з фіксованим зерном), тож карта не міняється між збираннями.
Кольори — свої, «пергамент», однакові в світлій і темній темі: карта читається як малюнок.
"""
import html
import json
import math
import random
from pathlib import Path

KOR = Path(__file__).resolve().parent.parent
e = html.escape

PAP = "#EEE2C4"      # пергамент
PAP2 = "#E4D3AC"
INK = "#4A3B2A"      # сепія
INK2 = "#7A6448"
VODA = "#5F8790"
VODA2 = "#A9C3C2"
LIS = "#6E7F4F"
LIS2 = "#8E9A62"
POLE = "#C9AE6C"
CHERV = "#9C3B2E"    # шлях, мітки
ZOL = "#B08A3E"

DEFS = f"""<defs>
<filter id="KHpap" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7" result="n"/>
<feColorMatrix in="n" type="matrix" values="0 0 0 0 .45  0 0 0 0 .35  0 0 0 0 .2  0 0 0 .09 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<radialGradient id="KHvin" cx="50%" cy="50%" r="72%"><stop offset="60%" stop-color="{PAP}" stop-opacity="0"/><stop offset="100%" stop-color="#9C7B4A" stop-opacity=".38"/></radialGradient>
<pattern id="KHhv" width="10" height="6" patternUnits="userSpaceOnUse"><path d="M0 4 q2.5 -3 5 0 t5 0" fill="none" stroke="{VODA}" stroke-width=".6" opacity=".55"/></pattern>
<pattern id="KHbol" width="9" height="7" patternUnits="userSpaceOnUse"><path d="M1 5 h3 M5.5 2 h3" stroke="{VODA}" stroke-width=".7" opacity=".6"/><path d="M2.5 5 v-2 M7 2 v-1.6" stroke="{LIS}" stroke-width=".6"/></pattern>
<g id="KHder"><path d="M0 0 v-3" stroke="{INK2}" stroke-width=".8"/><circle cy="-5.2" r="2.9" fill="{LIS}" stroke="{INK}" stroke-width=".45"/></g>
<g id="KHder2"><path d="M0 0 v-2.4" stroke="{INK2}" stroke-width=".7"/><circle cy="-4.2" r="2.3" fill="{LIS2}" stroke="{INK}" stroke-width=".4"/></g>
<g id="KHtr"><path d="M-2.2 0 l.9 -3 M0 0 v-3.6 M2.2 0 l-.9 -3" stroke="{INK2}" stroke-width=".55" fill="none" opacity=".7"/></g>
<g id="KHkur"><path d="M-5 0 q5 -6 10 0 z" fill="{PAP2}" stroke="{INK}" stroke-width=".6"/><path d="M-2 -2.5 q2 -1.5 4 0" stroke="{INK2}" stroke-width=".4" fill="none"/></g>
<g id="KHhor"><path d="M-9 0 l9 -11 l9 11" fill="{PAP2}" stroke="{INK}" stroke-width=".8"/><path d="M0 -11 l-3 11 M-4 -5 l2 0" stroke="{INK2}" stroke-width=".5" fill="none"/></g>
<g id="KHhor2"><path d="M-6 0 l6 -7 l6 7" fill="{PAP2}" stroke="{INK}" stroke-width=".7"/><path d="M0 -7 l-2 7" stroke="{INK2}" stroke-width=".45" fill="none"/></g>
<g id="KHhata"><path d="M-3.6 0 v-3.4 l3.6 -3.2 l3.6 3.2 v3.4 z" fill="{PAP}" stroke="{INK}" stroke-width=".6"/><path d="M-4.3 -3 l4.3 -4 l4.3 4" fill="none" stroke="{ZOL}" stroke-width="1.1"/></g>
<g id="KHmohyl"><path d="M0 0 v-6 M-2.2 -4 h4.4" stroke="{INK}" stroke-width=".8"/></g>
<g id="KHkin"><path d="M-6 0 q1 -6 6 -6 q4 0 5 -3 l2 1 q-1 4 -3 5 v3 M-4 0 v-3 M3 0 v-3" fill="none" stroke="{INK}" stroke-width=".8"/></g>
</defs>"""

CSS = """
.khk{margin:.8rem 0 1.4rem}
.khk svg{width:100%;height:auto;display:block;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.25)}
.khk figcaption{font-size:.82rem;color:var(--soot-2);line-height:1.45;margin:.45rem .1rem 0}
.khk figcaption b{color:var(--soot)}
.khk .hz{display:block;margin-top:.3rem;padding-left:.55rem;border-left:2px solid var(--notch)}
"""


class Proj:
    def __init__(s, lon0, lon1, lat0, lat1, W):
        s.lon0, s.lon1, s.lat0, s.lat1, s.W = lon0, lon1, lat0, lat1, W
        s.cx = math.cos(math.radians((lat0 + lat1) / 2))
        s.k = W / ((lon1 - lon0) * s.cx)
        s.H = (lat1 - lat0) * s.k

    def __call__(s, lon, lat):
        return ((lon - s.lon0) * s.cx * s.k, (s.lat1 - lat) * s.k)

    def km(s, km):
        return km / 111.32 * s.k

    def vseredyni(s, x, y, m=4):
        return m < x < s.W - m and m < y < s.H - m


def zhvyvyty(P, rnd, amp, krok=14):
    """Згладжену лінію ламаємо на дрібні відрізки й трохи хитаємо вбік — «від руки». Кінці лишаються на місці."""
    out = [P[0]]
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        d = math.dist((x1, y1), (x2, y2))
        n = max(1, int(d / krok))
        nx, ny = (-(y2 - y1) / (d or 1), (x2 - x1) / (d or 1))
        faza = rnd.uniform(0, 6.28)
        for i in range(1, n + 1):
            t = i / n
            a = amp * math.sin(t * math.pi) * math.sin(t * 6.28 * max(1, n / 3) + faza) if i < n else 0
            out.append((x1 + (x2 - x1) * t + nx * a, y1 + (y2 - y1) * t + ny * a))
    return out


def gladko(P):
    if len(P) < 3:
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in P)
    d = f"M{P[0][0]:.1f},{P[0][1]:.1f}"
    for i in range(len(P) - 1):
        p0 = P[i - 1] if i > 0 else P[i]
        p1, p2 = P[i], P[i + 1]
        p3 = P[i + 2] if i + 2 < len(P) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def vidst_do(P, x, y):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, math.dist((x, y), (x1 + t * dx, y1 + t * dy)))
    return best


def gidrografiia(o, pr, geo, rnd, uid, amp=2.5, tovshch=1.0, nazvy=True, zsuv=None):
    """Ріки (двома штрихами: світла заплава й темне русло), море з хвилями. Повертає ламані рік для розкиду знаків."""
    ryky = []
    sea = geo["uzberezhzhya"]
    SP = [pr(*p) for p in sea]
    if any(pr.vseredyni(x, y, -400) for x, y in SP):
        kr = gladko(zhvyvyty(SP, rnd, amp * 1.6, 18))
        far = pr(pr.lon1 + 20, pr.lat0 - 20)
        o.append(f'<path d="{kr} L{far[0]:.0f},{far[1]:.0f} L{pr(pr.lon1 + 20, sea[0][1])[0]:.0f},{SP[0][1]:.0f} Z" fill="{VODA2}" opacity=".55"/>')
        o.append(f'<path d="{kr} L{far[0]:.0f},{far[1]:.0f} L{pr(pr.lon1 + 20, sea[0][1])[0]:.0f},{SP[0][1]:.0f} Z" fill="url(#KHhv)"/>')
        o.append(f'<path d="{kr}" fill="none" stroke="{VODA}" stroke-width="1.3"/>')
        o.append(f'<path d="{kr}" fill="none" stroke="{VODA}" stroke-width=".5" opacity=".5" transform="translate(-3 3)"/>')
    for ri, r in enumerate(geo["riky"]):
        P = [pr(*p) for p in r["tochky"]]
        if not any(pr.vseredyni(x, y, -60) for x, y in P):
            continue
        Z = zhvyvyty(P, rnd, amp, 10)
        ryky.append((r["nazva"], Z))
        d = gladko(Z)
        w = r.get("shyryna", 2) * tovshch
        o.append(f'<path d="{d}" fill="none" stroke="{VODA2}" stroke-width="{w * 3.2:.1f}" stroke-linecap="round" opacity=".5"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{VODA}" stroke-width="{w:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
        zs = (zsuv or {}).get(r["nazva"], "50%")
        if nazvy and zs:
            # підпис на найдовшому відрізку всередині
            run, best, cur = [], [], []
            for q in Z:
                if pr.vseredyni(*q, 20):
                    cur.append(q)
                else:
                    if len(cur) > len(best): best = cur
                    cur = []
            if len(cur) > len(best): best = cur
            if len(best) >= 4:
                dl = sum(math.dist(best[i], best[i + 1]) for i in range(len(best) - 1))
                if dl > len(r["nazva"]) * 8:
                    if best[0][0] > best[-1][0]:
                        best = best[::-1]
                    lid = f"{uid}rn{ri}"
                    o.append(f'<path id="{lid}" d="{gladko(best)}" fill="none"/>')
                    o.append(f'<text font-style="italic" font-size="11.5" fill="{VODA}" letter-spacing=".08em" dy="-5" font-family="Georgia,serif">'
                             f'<textPath href="#{lid}" startOffset="{zs}" text-anchor="middle">{e(r["nazva"])}</textPath></text>')
    return ryky


def rozkyd(o, pr, rnd, ryky, sushi, n, symbol, umova, sk=1.0):
    """Розкидаємо умовні знаки там, де umova(x, y, відстань_до_ріки) — правда."""
    pts = []
    for _ in range(n * 6):
        if len(pts) >= n:
            break
        x, y = rnd.uniform(8, pr.W - 8), rnd.uniform(10, pr.H - 6)
        if not sushi(x, y):
            continue
        dv = min((vidst_do(Z, x, y) for _, Z in ryky), default=999)
        if umova(x, y, dv) and all(math.dist((x, y), q) > 6 * sk for q in pts):
            pts.append((x, y))
    for x, y in sorted(pts, key=lambda q: q[1]):
        o.append(f'<use href="#{symbol}" x="{x:.1f}" y="{y:.1f}"' + (f' transform="scale({sk})" transform-origin="{x:.1f} {y:.1f}"' if sk != 1 else "") + "/>")


def ramka(o, pr, nazva, pidnazva):
    W, H = pr.W, pr.H
    o.append(f'<rect x="3" y="3" width="{W - 6}" height="{H - 6:.0f}" fill="none" stroke="{INK}" stroke-width="1.6"/>')
    o.append(f'<rect x="7" y="7" width="{W - 14}" height="{H - 14:.0f}" fill="none" stroke="{INK}" stroke-width=".5"/>')
    # картуш
    tw = max(len(nazva) * 8.6, len(pidnazva) * 5.6) + 26
    o.append(f'<g transform="translate({W / 2:.0f} 20)"><path d="M{-tw / 2} -9 h{tw} l-6 13 l6 13 h{-tw} l6 -13 z" fill="{PAP}" stroke="{INK}" stroke-width=".9"/>'
             f'<text y="3" text-anchor="middle" font-family="Georgia,serif" font-size="13.5" font-weight="bold" fill="{INK}" letter-spacing=".06em">{e(nazva)}</text>'
             f'<text y="14.5" text-anchor="middle" font-family="Georgia,serif" font-size="8.6" font-style="italic" fill="{INK2}">{e(pidnazva)}</text></g>')


def troiandа(o, x, y, r=17):
    o.append(f'<g transform="translate({x:.0f} {y:.0f})"><circle r="{r}" fill="none" stroke="{INK}" stroke-width=".5"/>'
             f'<circle r="{r * .62:.1f}" fill="none" stroke="{INK}" stroke-width=".35" stroke-dasharray="1 1.5"/>'
             f'<path d="M0 {-r - 3} L{r * .22:.1f} 0 L0 {r + 3} L{-r * .22:.1f} 0 Z" fill="{PAP}" stroke="{INK}" stroke-width=".6"/>'
             f'<path d="M0 {-r - 3} L{r * .22:.1f} 0 L0 0 Z" fill="{CHERV}"/>'
             f'<path d="M{-r - 3} 0 L0 {r * .22:.1f} L{r + 3} 0 L0 {-r * .22:.1f} Z" fill="{PAP}" stroke="{INK}" stroke-width=".5"/>'
             f'<text y="{-r - 6}" text-anchor="middle" font-family="Georgia,serif" font-size="9" fill="{INK}" font-weight="bold">Пн</text></g>')


def masshtab(o, pr, x, y, km, versty=True):
    dx = pr.km(km)
    seg = []
    for i in range(4):
        seg.append(f'<rect x="{x + dx * i / 4:.1f}" y="{y}" width="{dx / 4:.1f}" height="3.2" fill="{INK if i % 2 == 0 else PAP}" stroke="{INK}" stroke-width=".5"/>')
    vt = f" ≈ {round(km / 1.07)} верст" if versty else ""
    o.append("".join(seg) + f'<text x="{x}" y="{y - 4}" font-family="Georgia,serif" font-size="9" fill="{INK}">{km} км{vt}</text>')


def napys(o, x, y, t, size=10.5, klas="misto", anchor="middle", kolir=INK, bold=False, ital=False, ls=".02em", halo=True):
    st = f'font-family="Georgia,serif" font-size="{size}" fill="{kolir}" text-anchor="{anchor}" letter-spacing="{ls}"' \
         + (' font-weight="bold"' if bold else "") + (' font-style="italic"' if ital else "")
    if halo:
        o.append(f'<text x="{x:.1f}" y="{y:.1f}" {st} stroke="{PAP}" stroke-width="3" stroke-linejoin="round" opacity=".85">{e(t)}</text>')
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" {st}>{e(t)}</text>')


def selo_znak(o, x, y, n=3, holovne=False):
    rnd = random.Random(int(x * 7 + y * 13))
    poz = [(0, 0)] + [(rnd.uniform(-7, 7), rnd.uniform(-5, 4)) for _ in range(n - 1)]
    if holovne:
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{CHERV}" opacity=".12"/><circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="none" stroke="{CHERV}" stroke-width=".8" stroke-dasharray="2 1.5"/>')
    for dx, dy in sorted(poz, key=lambda q: q[1]):
        o.append(f'<use href="#KHhata" x="{x + dx:.1f}" y="{y + dy + 3:.1f}"/>')


def shliakh(o, pts, kolir=CHERV, w=1.4, dash="5 3", rnd=None, amp=1.2):
    P = zhvyvyty(pts, rnd or random.Random(3), amp, 12)
    o.append(f'<path d="{gladko(P)}" fill="none" stroke="{PAP}" stroke-width="{w + 2.2}" stroke-linecap="round" opacity=".8"/>')
    o.append(f'<path d="{gladko(P)}" fill="none" stroke="{kolir}" stroke-width="{w}" stroke-dasharray="{dash}" stroke-linecap="round"/>')
    return P


def pochatok(pr, title):
    o = [f'<svg viewBox="0 0 {pr.W} {pr.H:.0f}" role="img" aria-label="{e(title)}" xmlns="http://www.w3.org/2000/svg">', DEFS,
         f'<rect width="{pr.W}" height="{pr.H:.0f}" fill="{PAP}"/>',
         f'<rect width="{pr.W}" height="{pr.H:.0f}" fill="{PAP}" filter="url(#KHpap)"/>']
    return o


def kinets(o, pr):
    o.append(f'<rect width="{pr.W}" height="{pr.H:.0f}" fill="url(#KHvin)" pointer-events="none"/>')
    o.append("</svg>")
    return "".join(o)


def mista(geo):
    return {m["id"]: m for m in geo["mistsya"]}


# ---------------------------------------------------------------- 1. місцевість

def _dvoriv():
    """Скільки дворів — із state/mayno.json → selo.dvory.kilkist (не з heohrafiya.json, там стара цифра 358 р.)."""
    try:
        d = json.loads((Path(__file__).resolve().parent.parent / "state/mayno.json").read_text(encoding="utf-8"))
        return d["selo"]["dvory"]["kilkist"]
    except Exception:
        return "≈20"


def karta_mistsevist(geo):
    pr = Proj(30.56, 31.08, 47.9, 48.235, 480)
    rnd = random.Random(386)
    o = pochatok(pr, "Місцевість навколо села")
    M = mista(geo)
    ryky = gidrografiia(o, pr, geo, rnd, "k1", amp=3.2, tovshch=2.2, zsuv={"Південний Буг": "80%", "Синюха": "40%", "Кодима": "22%"})
    bug = next(Z for n, Z in ryky if n == "Південний Буг")
    sushi = lambda x, y: True
    # заплавні ліси й лозняк — уздовж рік; байраки — смугами до ріки; трава й кургани — на плато
    rozkyd(o, pr, rnd, ryky, sushi, 95, "KHder", lambda x, y, d: 9 < d < 30)
    rozkyd(o, pr, rnd, ryky, sushi, 55, "KHder2", lambda x, y, d: 30 < d < 60 and rnd.random() < .5)
    rozkyd(o, pr, rnd, ryky, sushi, 140, "KHtr", lambda x, y, d: d > 55)
    rozkyd(o, pr, rnd, ryky, sushi, 14, "KHkur", lambda x, y, d: d > 70 and y > 40)
    sx, sy = pr(M["selo"]["lon"], M["selo"]["lat"])
    # три балки — угору по Синюсі, на нашому (правому, західному) березі — село в куті між Бугом і Синюхою: «вище по Синюсі, за третьою балкою» (розд. 7),
    # лука вище третьої балки — ≈11 верст; самі відстані 3, 6 і 9 км від гирла — [МОДЕЛЬ]
    syn = next((Z for n, Z in ryky if n == "Синюха"), None)
    if syn:
        if syn[0][1] < syn[-1][1]:
            syn = syn[::-1]                      # від гирла вгору
        for i, kmr in enumerate((3, 6, 9)):
            s_, j = 0.0, 0
            while j < len(syn) - 1 and s_ < pr.km(kmr):
                s_ += math.dist(syn[j], syn[j + 1]); j += 1
            bx, by = syn[j]
            x0, y0 = bx - pr.km(3.2), by + pr.km(.6)
            P = zhvyvyty([(x0, y0), ((x0 + bx) / 2, (y0 + by) / 2 - 4), (bx + 3, by)], rnd, 2, 8)
            o.append(f'<path d="{gladko(P)}" fill="none" stroke="{INK2}" stroke-width="1" stroke-dasharray="1.5 1.8" opacity=".85"/>')
            for t in (.3, .6):
                q = P[int(len(P) * t)]
                o.append(f'<use href="#KHder" x="{q[0]:.1f}" y="{q[1] + 4:.1f}"/>')
            napys(o, x0 - 4, y0 - 2, ("перша", "друга", "третя")[i] + " балка", 8, ital=True, kolir=INK2, anchor="end")
    # поля навколо сіл — смужками
    for pid in ("selo", "kinetspil", "synbrid", "kammist", "boleslav"):
        if pid not in M: continue
        x, y = pr(M[pid]["lon"], M[pid]["lat"])
        for j in range(4 if pid == "selo" else 3):
            ang = rnd.uniform(-25, 25)
            if pid == "selo":                     # нивки громади — на плато між Бугом і Синюхою, на зх. і пн. зх. від села
                fx, fy = x - (24, 46, 66, 34)[j] + rnd.uniform(-3, 3), y + (-26, -38, -24, -52)[j] + rnd.uniform(-3, 3)
            else:
                fx, fy = x + rnd.uniform(-32, 32), y + rnd.uniform(-34, -12) if pid != "kammist" else y + rnd.uniform(10, 30)
            if not pr.vseredyni(fx, fy, 12) or min(vidst_do(Z, fx, fy) for _, Z in ryky) < 10: continue
            o.append(f'<g transform="rotate({ang:.0f} {fx:.0f} {fy:.0f})"><rect x="{fx - 11:.0f}" y="{fy - 4:.0f}" width="22" height="8" fill="{POLE}" opacity=".55" stroke="{INK2}" stroke-width=".4"/>'
                     + "".join(f'<path d="M{fx - 10:.0f} {fy - 3 + k * 2:.0f} h20" stroke="{INK2}" stroke-width=".3" opacity=".6"/>' for k in range(4)) + "</g>")
    # дороги між селами (по суходолу, понад ріками) [МОДЕЛЬ]
    def P_(i): return pr(M[i]["lon"], M[i]["lat"])
    for a, b, kr in (("selo", "kinetspil", (0, 0)), ("selo", "synbrid", (14, 0)), ("selo", "kammist", (16, -8)), ("synbrid", "boleslav", (0, 0))):
        if a in M and b in M:
            pa, pb = P_(a), P_(b)
            mid = ((pa[0] + pb[0]) / 2 + kr[0], (pa[1] + pb[1]) / 2 + kr[1])
            shliakh(o, [pa, mid, pb], kolir=INK2, w=.9, dash="2 2.5", rnd=rnd)
    # біля села: поле поховань, гай, яма громади — малі знаки [МОДЕЛЬ: розташування]
    # поле поховань — «над Бугом», ≈пів версти від двору Ансіли, на схилі (розд. 248, mistsevist.md); на плані села — вгору по Бугу, на пд. зх.
    pk = pr.km(.5)
    gx_, gy_ = sx - pk - 8, sy + pk + 4
    o.append(f'<g opacity=".95"><use href="#KHmohyl" x="{gx_:.1f}" y="{gy_ - 3:.1f}"/><use href="#KHmohyl" x="{gx_ - 5:.1f}" y="{gy_:.1f}"/><use href="#KHmohyl" x="{gx_ - 9:.1f}" y="{gy_ - 4:.1f}"/></g>')
    napys(o, gx_ - 14, gy_ + 2, "поле поховань", 7.8, ital=True, kolir=INK2, anchor="end")
    # села
    for pid in ("kinetspil", "kammist", "synbrid", "boleslav"):
        if pid not in M: continue
        x, y = P_(pid)
        selo_znak(o, x, y, 4)
        nm = {"kinetspil": "Кінецьпіль", "kammist": "Кам'яний Міст", "synbrid": "Синюхин Брід", "boleslav": "Болеславчик"}[pid]
        dx, anc = {"kinetspil": (-10, "end"), "kammist": (10, "start"), "synbrid": (10, "start"), "boleslav": (-10, "end")}[pid]
        napys(o, x + dx, y + 4, nm, 10.5, anchor=anc, bold=True)
    selo_znak(o, sx, sy, 6, holovne=True)
    napys(o, sx + 16, sy + 4, "СЕЛО ГАЙНИ", 11.5, anchor="start", bold=True, kolir=CHERV, ls=".14em")
    napys(o, sx + 16, sy + 14, f"{_dvoriv()} дворів, лівий берег Бугу", 8, anchor="start", ital=True, kolir=INK2)
    # написи-краєвиди
    napys(o, pr.W * .25, pr.H * .78, "С Т Е П", 12, kolir=INK2, ls=".5em", ital=True)
    napys(o, pr.W * .8, pr.H * .28, "плато з курганами", 9, kolir=INK2, ital=True)
    napys(o, pr.W - 16, pr.H * .47, "до Ольвії ≈200 верст", 8.2, kolir=INK2, ital=True, anchor="end")
    napys(o, pr.W - 16, pr.H * .47 + 11, "униз по Бугу ↘", 8.2, kolir=INK2, ital=True, anchor="end")
    napys(o, 18, pr.H * .17, "← до двору reiks на Дністрі — 5 днів", 8.2, kolir=INK2, ital=True, anchor="start")
    ramka(o, pr, "Місцевість", "гирло Синюхи й сусідні села · IV ст.")
    troiandа(o, pr.W - 34, pr.H - 40)
    masshtab(o, pr, 18, pr.H - 18, 10)
    return kinets(o, pr)


# ---------------------------------------------------------------- 2. двір reiks і табір

def karta_reiks(geo):
    pr = Proj(28.7, 31.05, 47.38, 48.32, 480)
    rnd = random.Random(362)
    o = pochatok(pr, "Від села до двору reiks")
    M = mista(geo)
    ryky = gidrografiia(o, pr, geo, rnd, "k2", amp=2, tovshch=1.2, zsuv={"Південний Буг": "", "Кодима": "30%", "Дністер": "88%"})
    dnistr = next(Z for n, Z in ryky if n == "Дністер")
    zakhid = lambda x, y: x < min(dnistr, key=lambda q: abs(q[1] - y))[0]
    rozkyd(o, pr, rnd, ryky, lambda x, y: True, 90, "KHder2", lambda x, y, d: 5 < d < 16)
    rozkyd(o, pr, rnd, ryky, lambda x, y: True, 160, "KHtr", lambda x, y, d: d > 18)
    rozkyd(o, pr, rnd, ryky, lambda x, y: True, 10, "KHkur", lambda x, y, d: d > 30)
    def P_(i): return pr(M[i]["lon"], M[i]["lat"])
    # шлях батька: село → переправа на Кодимі → кам'яна балка → двір reiks (5 днів)
    S = [P_("selo"), P_("kodyma_per"), pr(29.95, 47.93), P_("kambalka"), P_("dvir")]
    P = shliakh(o, S, rnd=rnd, w=1.6)
    q = P[int(len(P) * .3)]
    napys(o, q[0], q[1] - 9, "5 днів пішки · ≈136 км", 8.6, kolir=CHERV, ital=True, bold=True)
    # землі
    napys(o, pr.W * .55, pr.H * .18, "Г Р Е В Т У Н Г И", 12, kolir=INK2, ls=".35em")
    napys(o, pr.W * .1, pr.H * .82, "ТЕРВІНГИ", 10, kolir=INK2, ls=".3em", anchor="start")
    napys(o, pr.W * .1, pr.H * .82 + 11, "(за Дністром)", 8, kolir=INK2, ital=True, anchor="start")
    # місця
    for pid, nm, dx, anc in (("kodyma_per", "переправа: мито reiks", 0, "middle"), ("kambalka", "два села за балкою", 0, "above"),
                             ("brid", "село над бродом · 17 дворів", 9, "start"), ("vitimer", "Вітімерові 34 двори", 9, "start")):
        if pid not in M: continue
        x, y = P_(pid)
        selo_znak(o, x, y, 3)
        napys(o, x + dx, y + (14 if anc == "middle" else -12 if anc == "above" else 4), "≈ " + nm, 8.6, anchor="middle" if anc == "above" else anc, ital=True)
    x, y = P_("dvir")
    o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="15" fill="{CHERV}" opacity=".12"/>'
             f'<path d="M{x - 9:.1f} {y + 4:.1f} q9 -15 18 0 z" fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="2 1"/>')
    selo_znak(o, x, y, 5)
    napys(o, x - 4, y + 26, "ДВІР REIKS", 11, anchor="start", bold=True, kolir=CHERV, ls=".1em")
    napys(o, x - 4, y + 37, "≈300 душ · табір зігнаних", 8, anchor="start", ital=True)
    x, y = P_("selo")
    selo_znak(o, x, y, 5, holovne=True)
    napys(o, x - 14, y - 12, "село Гайни", 10.5, anchor="end", bold=True, kolir=CHERV)
    masshtab(o, pr, pr.W - 210, pr.H - 16, 50)
    ramka(o, pr, "Двір reiks над Дністром", "де Ансіла служив 362–377 · 5 днів пішки від села")
    troiandа(o, pr.W - 34, pr.H - 62)
    return kinets(o, pr)


def plan_dvoru_reiks():
    """Умовний план двору reiks з опису (mistsevist.md §1 «Двір reiks», §5а). Двір — на лівому (східному) березі Дністра,
    тож ріка на заході, лозняк «на тому березі» — за нею. Розміри й розстановка — [МОДЕЛЬ]."""
    W, H = 480, 310
    rnd = random.Random(377)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Умовний план двору reiks" xmlns="http://www.w3.org/2000/svg">', DEFS,
         f'<rect width="{W}" height="{H}" fill="{PAP}"/><rect width="{W}" height="{H}" fill="{PAP}" filter="url(#KHpap)"/>']
    riv = zhvyvyty([(W * .27, -5), (W * .22, H * .35), (W * .2, H * .7), (W * .13, H + 5)], rnd, 4, 10)
    o.append(f'<path d="{gladko(riv)}" fill="none" stroke="{VODA2}" stroke-width="46" opacity=".55"/>'
             f'<path d="{gladko(riv)}" fill="none" stroke="{VODA}" stroke-width="24" opacity=".55"/>')
    for _ in range(24):
        q = riv[int(rnd.uniform(.03, .7) * (len(riv) - 1))]
        o.append(f'<use href="#KHder2" x="{q[0] - rnd.uniform(28, 52):.1f}" y="{q[1] + rnd.uniform(-6, 6):.1f}"/>')
    napys(o, 10, H * .3, "лозняк —", 8, kolir=INK2, ital=True, anchor="start")
    napys(o, 10, H * .3 + 10, "«ничиє»", 8, kolir=INK2, ital=True, anchor="start")
    q = riv[int(len(riv) * .42)]
    o.append(f'<text transform="translate({q[0] + 4:.0f} {q[1] + 30:.0f}) rotate(-80)" font-family="Georgia,serif" font-size="11" fill="{VODA}" font-style="italic" letter-spacing=".25em">Дністер</text>')
    # огорожа
    cx, cy, rx, ry = W * .6, H * .44, 116, 82
    P = [(cx + rx * math.cos(t) * (1 + rnd.uniform(-.04, .04)), cy + ry * math.sin(t) * (1 + rnd.uniform(-.04, .04))) for t in [i * 6.283 / 28 for i in range(28)]]
    P.append(P[0])
    o.append(f'<path d="{gladko(P)}" fill="{PAP2}" opacity=".6" stroke="{INK}" stroke-width="2.2" stroke-dasharray="1 2.2" stroke-linecap="round"/>')
    o.append(f'<path d="{gladko(P)}" fill="none" stroke="{INK2}" stroke-width=".7"/>')
    napys(o, cx + rx - 18, cy + ry - 8, "огорожа", 8, kolir=INK2, ital=True, anchor="end")

    def dovha(x, y, w, h, ang, t):
        o.append(f'<g transform="rotate({ang} {x:.0f} {y:.0f})"><rect x="{x - w / 2:.0f}" y="{y - h / 2:.0f}" width="{w}" height="{h}" rx="3" fill="{PAP}" stroke="{INK}" stroke-width="1"/>'
                 f'<path d="M{x - w / 2 + 3:.0f} {y:.0f} h{w - 6}" stroke="{ZOL}" stroke-width="1.6"/></g>')
        napys(o, x, y + h / 2 + 10, t, 8, kolir=INK)
    dovha(cx + 8, cy - 42, 80, 20, -5, "довга хата reiksа")
    dovha(cx + 62, cy + 2, 54, 15, 8, "челядь")
    dovha(cx - 48, cy - 8, 52, 15, -4, "дружина")
    for i in range(4):
        x, y = cx - 22 + i * 17, cy + 34 + (i % 2) * 4
        o.append(f'<rect x="{x - 6:.0f}" y="{y - 7:.0f}" width="12" height="14" fill="{POLE}" stroke="{INK}" stroke-width=".8"/>'
                 f'<path d="M{x - 7:.0f} {y - 7:.0f} l7 -5 l7 5" fill="none" stroke="{INK}" stroke-width=".8"/>')
    napys(o, cx + 4, cy + 58, "комори", 8.6, kolir=INK, bold=True)
    napys(o, cx + 4, cy + 68, "тут Ансіла рахував 15 років", 7.4, kolir=INK2, ital=True)
    # стайні — на західному краї, ближче до ріки; калабаня нижче стаєнь
    sx, sy = cx - rx + 30, cy + 34
    o.append(f'<rect x="{sx - 18:.0f}" y="{sy - 8:.0f}" width="36" height="16" fill="{PAP}" stroke="{INK}" stroke-width=".9"/><use href="#KHkin" x="{sx - 2:.0f}" y="{sy + 5:.0f}"/>')
    napys(o, sx, sy - 12, "стайні", 8, kolir=INK)
    kx_, ky_ = sx - 34, sy + 44
    o.append(f'<ellipse cx="{kx_:.0f}" cy="{ky_:.0f}" rx="17" ry="8" fill="{VODA2}" stroke="{VODA}" stroke-width=".8"/>')
    napys(o, kx_ + 22, ky_ + 4, "калабаня", 7.8, kolir=VODA, ital=True, anchor="start")
    # криниця за двором (на сході)
    kx, ky = cx + rx + 16, cy - 14
    o.append(f'<circle cx="{kx:.0f}" cy="{ky:.0f}" r="5" fill="{VODA2}" stroke="{INK}" stroke-width="1"/><path d="M{kx:.0f} {ky - 5:.0f} v-9 l-9 4" stroke="{INK}" stroke-width=".9" fill="none"/>')
    napys(o, kx, ky + 15, "криниця", 7.8, kolir=INK)
    # табір зігнаних у полі за огорожею
    tx, ty = cx + 6, H * .88
    for i in range(12):
        x, y = tx + (i % 6) * 15 + rnd.uniform(-2, 2), ty + (i // 6) * 12 + rnd.uniform(-2, 2) - 8
        o.append(f'<path d="M{x - 5:.1f} {y + 4:.1f} l5 -9 l5 9 z" fill="{PAP2}" stroke="{INK}" stroke-width=".7"/>')
    o.append(f'<path d="M{tx - 12:.0f} {ty - 20:.0f} h104 v32 h-104 z" fill="none" stroke="{CHERV}" stroke-width=".8" stroke-dasharray="3 2"/>')
    napys(o, tx + 100, ty + 2, "табір зігнаних", 8.6, kolir=CHERV, bold=True, anchor="start")
    napys(o, tx + 100, ty + 12, "≈40 душ, у полі", 7.6, kolir=CHERV, ital=True, anchor="start")
    # переправа через Дністер від західних воріт
    q = riv[int(len(riv) * .36)]
    o.append(f'<path d="M{q[0] - 24:.0f} {q[1] + 3:.0f} L{q[0] + 24:.0f} {q[1] - 3:.0f}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="3 2"/>')
    shliakh(o, [(q[0] + 26, q[1] - 3), (cx - rx - 2, cy - 22)], kolir=INK2, w=.9, dash="2 2", rnd=rnd)
    napys(o, q[0] + 26, q[1] - 10, "переправа", 8, kolir=INK, anchor="start", ital=True)
    # гай нижче броду і луг Вітімерового табору
    q2 = riv[int(len(riv) * .8)]
    for j in range(7):
        o.append(f'<use href="#KHder" x="{q2[0] + 30 + j * 6:.0f}" y="{q2[1] - 8 + (j % 2) * 4:.0f}"/>')
    napys(o, q2[0] + 30, q2[1] + 10, "гай; за ним луг, де стояв", 7.4, kolir=INK2, ital=True, anchor="start")
    napys(o, q2[0] + 30, q2[1] + 19, "Вітімерів табір (квіт. 367)", 7.4, kolir=INK2, ital=True, anchor="start")
    # ворота на схід і шлях до села
    gx, gy = cx + rx * .55, cy - ry * .82
    shliakh(o, [(gx, gy), (gx + 30, gy - 24), (W - 8, 16)], rnd=rnd)
    napys(o, W - 14, 34, "на схід, до села: 5 днів →", 8.2, kolir=CHERV, anchor="end", ital=True)
    o.append(f'<rect x="3" y="3" width="{W - 6}" height="{H - 6}" fill="none" stroke="{INK}" stroke-width="1.6"/>')
    napys(o, W - 12, H - 9, "план умовний — за описами книги, не за розкопками", 7.2, kolir=INK2, ital=True, anchor="end")
    troiandа(o, 30, H - 34, 12)
    o.append(f'<rect width="{W}" height="{H}" fill="url(#KHvin)"/></svg>')
    return "".join(o)


# ---------------------------------------------------------------- 3. шлях Ансіли до Дунаю в масштабі

def karta_shliakh(geo):
    pr = Proj(23.5, 32.2, 42.95, 49.0, 480)
    rnd = random.Random(360)
    o = pochatok(pr, "Шлях Ансіли до Дунаю й Олту")
    M = mista(geo)
    ryky = gidrografiia(o, pr, geo, rnd, "k3", amp=1.6, tovshch=.9)
    sea = [pr(*p) for p in geo["uzberezhzhya"]]
    def sushi(x, y):
        # море — праворуч від берега
        q = min(sea, key=lambda p: abs(p[1] - y))
        return not (y > sea[0][1] and x > q[0] - 4)
    # Карпати — дугою; Балкани — за Дунаєм на півдні; дельта — болото
    karp = [pr(*q) for q in ((24.4, 48.9), (25.1, 48.0), (25.7, 47.2), (26.1, 46.4), (26.3, 45.85), (25.8, 45.55), (25.0, 45.45), (24.2, 45.4), (23.5, 45.35))]
    kk = zhvyvyty(karp, rnd, 0, 9)
    for i, (x, y) in enumerate(kk):
        for _ in range(2):
            gx, gy = x + rnd.uniform(-14, 6), y + rnd.uniform(-8, 10)
            if 10 < gx < pr.W - 10 and 30 < gy < pr.H - 10:
                o.append(f'<use href="#KHhor" x="{gx:.0f}" y="{gy:.0f}"/>')
    for _ in range(22):
        x = rnd.uniform(pr(23.7, 0)[0], pr(27.6, 0)[0]); y = rnd.uniform(pr(0, 43.05)[1], pr(0, 43.35)[1])
        o.append(f'<use href="#KHhor2" x="{x:.0f}" y="{y:.0f}"/>')
    dx0, dy0 = pr(28.75, 45.42)
    o.append(f'<ellipse cx="{dx0 + 22:.0f}" cy="{dy0 + 6:.0f}" rx="30" ry="11" fill="url(#KHbol)"/>')
    rozkyd(o, pr, rnd, ryky, sushi, 110, "KHtr", lambda x, y, d: d > 10 and min(math.dist((x, y), q) for q in kk) > 22)
    rozkyd(o, pr, rnd, ryky, sushi, 70, "KHder2", lambda x, y, d: 3 < d < 9)
    napys(o, pr(24.2, 46.6)[0], pr(24.2, 46.6)[1], "Карпати", 9.5, kolir=INK2, ital=True, ls=".15em")
    # землі й море
    for t, lon, lat, sz in (("ГРЕВТУНГИ", 30.25, 46.95, 11), ("ТЕРВІНГИ", 26.9, 46.6, 11), ("РИМСЬКА ІМПЕРІЯ", 25.9, 43.38, 10)):
        x, y = pr(lon, lat)
        napys(o, x, y, t, sz, kolir=INK2, ls=".35em")
    x, y = pr(30.9, 44.6)
    napys(o, x, y, "Понт Евксинський", 10.5, kolir=VODA, ital=True, ls=".1em")
    # «світ Гайни»: де бував сам — коло навколо села (≈20 км) і рамки карт 1–2
    sx, sy = pr(M["selo"]["lon"], M["selo"]["lat"])
    for (lon0, lon1, lat0, lat1), t in (((30.56, 31.08, 47.9, 48.235), "карта 1"), ((28.7, 31.05, 47.38, 48.32), "карта 2")):
        a, b = pr(lon0, lat1), pr(lon1, lat0)
        o.append(f'<rect x="{a[0]:.1f}" y="{a[1]:.1f}" width="{b[0] - a[0]:.1f}" height="{b[1] - a[1]:.1f}" fill="none" stroke="{INK}" stroke-width=".6" stroke-dasharray="2 2"/>')
        napys(o, a[0] + 2, a[1] - 3, t if t == "карта 2" else "", 7.4, kolir=INK, anchor="start", ital=True)
    o.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{pr.km(22):.1f}" fill="{ZOL}" opacity=".35" stroke="{ZOL}" stroke-width="1"/>')
    napys(o, sx - 2, sy + pr.km(22) + 13, "світ Гайни", 8.6, kolir=INK, anchor="middle", bold=True)
    # шлях: село → двір reiks (5 днів) → 22 дні на захід, дві переправи (Прут, Серет) → нижній Дунай → 32 дні вгору → Олт
    def P_(i): return pr(M[i]["lon"], M[i]["lat"])
    dun = pr(27.95, 45.38)   # ≈ готський берег нижнього Дунаю [ПРИПУЩЕННЯ: місце не назване]
    put = [P_("selo"), P_("kodyma_per"), P_("dvir"), pr(28.3, 47.2), pr(27.6, 46.6), pr(27.1, 46.05), dun,
           pr(27.95, 44.7), pr(27.6, 44.25), pr(26.64, 44.14), pr(25.4, 43.75), pr(24.7, 43.83), P_("olt")]
    P = shliakh(o, put, rnd=rnd, w=1.8, dash="6 3")
    for lab, lon, lat, anc in (("двір reiks", 29.05, 47.62, "middle"),
                               ("22 дні на захід, дві переправи", 27.95, 46.85, "start"), ("нижній Дунай: лічба, порон (360–361)", 28.15, 45.62, "start"),
                               ("32 дні вгору по Дунаю", 26.2, 43.92, "middle"), ("стан на Олті — зима 361/62, письмо від Ауділи", 24.65, 44.33, "start"),
                               ("міст Сукідава — покинутий", 24.55, 43.55, "start")):
        x, y = pr(lon, lat)
        napys(o, x, y, lab, 7.8, kolir=CHERV, ital=True, anchor=anc)
    for pid in ("olt", "dvir"):
        x, y = P_(pid)
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{CHERV}" stroke="{PAP}" stroke-width="1"/>')
    x, y = P_("sukidava")
    o.append(f'<path d="M{x - 6:.0f} {y:.0f} h12 M{x - 4:.0f} {y - 3:.0f} v6 M{x + 4:.0f} {y - 3:.0f} v6" stroke="{INK}" stroke-width="1"/>')
    for pid, nm, anc in (("tira", "Тіра", "start"), ("olviya", "Ольвія", "end"), ("noviodun", "Новіодун", "start")):
        x, y = P_(pid)
        o.append(f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" transform="rotate(45 {x:.1f} {y:.1f})" fill="{PAP}" stroke="{INK}" stroke-width=".8"/>')
        napys(o, x + (6 if anc == "start" else -6), y + 3, nm, 8.4, anchor=anc)
    x, y = P_("selo")
    o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{CHERV}" stroke="{PAP}" stroke-width="1"/>')
    napys(o, x - 8, y - 9, "село · лип. 360", 8.6, anchor="end", bold=True, kolir=CHERV)
    masshtab(o, pr, pr.W - 175, pr.H - 18, 200)
    ramka(o, pr, "Шлях Ансіли 360–362", "≈27 днів до Дунаю, ще 32 — угору по ріці; назад ≈50 днів")
    troiandа(o, pr.W - 34, pr.H - 66)
    return kinets(o, pr)


def karty_html(geo=None):
    if geo is None:
        geo = json.loads((KOR / "state/heohrafiya.json").read_text(encoding="utf-8"))
    hz = '<span class="hz">'
    return ("<h3>Карти — для читача</h3>"
            '<p class="de">Три карти від ближньої до дальньої. Мітки «≈» і умовні знаки (ліс, кургани, поля, дороги) — наша модель: '
            "книга каже, що є, але не каже точно де. Точні карти з сучасними назвами й «Де це сьогодні» — нижче, після трьох.</p>"
            f'<figure class="khk">{karta_mistsevist(geo)}<figcaption><b>1. Місцевість.</b> Село на лівому березі Бугу, в куті між Бугом і Синюхою при самому гирлі, '
            "довкола — степ, кургани на плато, байраки й заплавний ліс. Русла рік і сучасні села — з OpenStreetMap. Сусідні села — за 6–10 км по прямій: Кінецьпіль і Кам'яний Міст за Бугом, Болеславчик на нашому боці, між Бугом і Синюхою, Синюхин Брід угору по Синюсі."
            f"{hz}Це світ Гайни: у Синюхин Брід він ходив до Оди з п'ятнадцяти (розд. 242), у Кінецьпіль — гнати худобу й по сіль. Чи бував далі сам — книга не каже; вважаємо, що ні [МОДЕЛЬ].</span>"
            "</figcaption></figure>"
            f'<figure class="khk">{karta_reiks(geo)}<figcaption><b>2. Двір reiks.</b> П\'ять днів пішки на захід, через переправу на Кодимі, де люди reiks беруть мито. '
            "Двір стоїть при переправі через Дністер, на краю гревтунзької землі; за рікою — тервінги."
            f"{hz}Гайна тут, наскільки відомо, не був [?]. Для нього це «де батько робив у вождя» (розд. 182) — п'ятнадцять років батькової відсутності, звідки той вертав восени.</span>"
            f'</figcaption></figure><figure class="khk">{plan_dvoru_reiks()}<figcaption><b>2а. Сам двір reiks і табір зігнаних</b> — умовний план з описів книги: '
            "довгі хати, комори, стайні й калабаня нижче стаєнь, криниця за двором, ≈40 зігнаних у таборі за огорожею, лозняк на тому березі."
            "</figcaption></figure>"
            f'<figure class="khk">{karta_shliakh(geo)}<figcaption><b>3. Шлях Ансіли до Дунаю — у масштабі.</b> Жовте коло — усе, що Гайна, наскільки відомо, бачив сам [МОДЕЛЬ]; '
            "пунктирні рамки — перші дві карти. Місце на нижньому Дунаї, де вони стояли, у книзі не назване — поставлено приблизно [ПРИПУЩЕННЯ]."
            f"{hz}Для Гайни це «десь там, за Дністром». Батько ходив, бачив римський міст і навчився письма; синові він передав письмо й лічбу, але не дорогу. "
            "Тому світ Гайни вужчий за батьків — і це може змінитися, якщо доля поведе його далі.</span>"
            "</figcaption></figure>")


if __name__ == "__main__":
    import sys
    geo = json.loads((KOR / "state/heohrafiya.json").read_text(encoding="utf-8"))
    Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/ans").mkdir(exist_ok=True, parents=True)
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/ans")
    for n, f in (("k1", karta_mistsevist), ("k2", karta_reiks), ("k3", karta_shliakh)):
        (out / f"{n}.svg").write_text(f(geo), encoding="utf-8")
    (out / "k2a.svg").write_text(plan_dvoru_reiks(), encoding="utf-8")
