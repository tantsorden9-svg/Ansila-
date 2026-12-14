"""План двору Ансіли (тепер Гайниного) і список того, що можна збудувати — для сторінки «Двір і господарство».

Що стоїть — з state/mayno.json → selo.budivli і state/mistsevist.md §1 [запис]; де саме стоїть — [МОДЕЛЬ]: книга
каже «за повіткою», «з боку старої землянки», «за тином», але не дає плану. Що можна збудувати —
doslidzhennya/yadro/rozbudova.json (дослідження doslidzhennya/rozbudova.md); у рушій не підключено.
Стиль — той самий пергамент, що й у tools/karty_hud.py.
"""
import html
import json
import math
import random
from pathlib import Path
from types import SimpleNamespace

from karty_hud import DEFS, PAP, PAP2, INK, INK2, VODA, VODA2, LIS, LIS2, POLE, CHERV, ZOL, napys, ramka, troiandа, zhvyvyty, gladko

KOR = Path(__file__).resolve().parent.parent
e = html.escape
W, H = 480, 330


def _bud(budivli, slovo):
    for r in budivli or []:
        if r and slovo in r[0]:
            return r
    return None


def _klik(nazva, q, z, inner, i=""):
    return (f'<g class="dp" role="button" tabindex="0" data-n="{e(nazva)}" data-q="{e(q)}" data-z="{e(z)}" data-i="{e(i)}">'
            + inner + "</g>")


def plan_dvoru(d, proekty):
    s = d.get("selo", {})
    bud = s.get("budivli", [])
    rnd = random.Random(356)
    # орієнтація — як на плані села: Буг і круча на півдні, брат на заході, Гайнин двір на сході
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="План двору Ансіли й Гайни" xmlns="http://www.w3.org/2000/svg">', DEFS,
         f'<rect width="{W}" height="{H}" fill="{PAP}"/><rect width="{W}" height="{H}" fill="{PAP}" filter="url(#KHpap)"/>']
    # трава довкола
    for _ in range(110):
        x, y = rnd.uniform(14, W - 14), rnd.uniform(40, H - 14)
        o.append(f'<use href="#KHtr" x="{x:.1f}" y="{y:.1f}"/>')
    # круча й Буг — на півдні, як на плані села (tools/selo_plan.py)
    kr = zhvyvyty([(8, 306), (120, 302), (240, 307), (360, 301), (472, 305)], rnd, 2.5, 12)
    o.append(f'<path d="M0 312 H{W} V{H} H0 Z" fill="{VODA2}" opacity=".7"/><path d="M0 312 H{W} V{H} H0 Z" fill="url(#KHhv)"/>')
    o.append(f'<path d="{gladko(kr)}" fill="none" stroke="{INK}" stroke-width="1.3"/>')
    for i in range(0, 64):
        x = 10 + i * 7.3
        o.append(f'<path d="M{x:.1f} 305 l1.5 6" stroke="{INK2}" stroke-width=".7"/>')
    napys(o, W / 2, 324, "к р у ч а   ·   д о   Б у г у", 8, kolir=VODA, ital=True)

    # тин двору
    cx, cy, rx, ry = 248, 170, 178, 120
    P = [(cx + rx * math.cos(t) * (1 + rnd.uniform(-.03, .03)), cy + ry * math.sin(t) * (1 + rnd.uniform(-.03, .03)))
         for t in [i * 6.283 / 30 for i in range(30)]]
    P.append(P[0])
    o.append(f'<path d="{gladko(P)}" fill="{PAP2}" opacity=".45"/>')
    o.append(f'<path d="{gladko(P)}" fill="none" stroke="{INK2}" stroke-width="2.4" stroke-dasharray="1 2.4" stroke-linecap="round"/>')
    # ворота на півночі — стежка до Дагамундового двору й до села
    # брат — на захід (на плані села двір 2 лівіше двору 1)
    o.append(f'<path d="M74 150 Q 50 146 26 138" fill="none" stroke="{INK2}" stroke-width="1" stroke-dasharray="3 2"/>')
    napys(o, 24, 124, "до Дагамунда", 7.6, kolir=INK2, ital=True, anchor="start")
    napys(o, 24, 133, "≈100 кроків", 7.6, kolir=INK2, ital=True, anchor="start")
    o.append(f'<path d="M190 288 Q 150 296 112 298" fill="none" stroke="{INK2}" stroke-width="1" stroke-dasharray="3 2"/>')
    napys(o, 108, 300, "до криниці громади", 7.6, kolir=INK2, ital=True, anchor="end")
    o.append(f'<path d="M420 140 Q 430 146 434 152" fill="none" stroke="{INK2}" stroke-width="1" stroke-dasharray="3 2"/>')
    o.append(f'<path d="M408 236 Q 424 246 434 254" fill="none" stroke="{INK2}" stroke-width="1" stroke-dasharray="3 2"/>')

    # город (північний захід)
    gx, gy = 128, 84
    o.append(f'<path d="M{gx - 42} {gy - 24} h84 v48 h-84 z" fill="{LIS2}" opacity=".25"/>')
    for i in range(7):
        o.append(f'<path d="M{gx - 38} {gy - 18 + i * 6.5:.1f} h76" stroke="{LIS}" stroke-width=".9" stroke-dasharray="2 1.5"/>')
    o.append(_klik("Город", "≈ біля хати", "Ріпа, цибуля, часник, горох і боби — те, що в коморі [запис]. Де саме й скільки — не записано; на плані умовно [МОДЕЛЬ].",
                   f'<rect x="{gx - 42}" y="{gy - 24}" width="84" height="48" fill="transparent"/>'))
    napys(o, gx, gy + 36, "город", 8.6, kolir=INK)

    # хата
    hx, hy, hw, hh = 196, 150, 74, 40
    rb = _bud(bud, "хата")
    hut = (f'<rect x="{hx - hw / 2}" y="{hy - hh / 2}" width="{hw}" height="{hh}" rx="2" fill="{PAP}" stroke="{INK}" stroke-width="1.3"/>'
           f'<path d="M{hx - hw / 2 + 2} {hy} h{hw - 4}" stroke="{ZOL}" stroke-width="2.2"/>'
           + "".join(f'<path d="M{hx - hw / 2 + 6 + k * 8} {hy - hh / 2 + 2} l-4 {hh - 4}" stroke="{POLE}" stroke-width=".7"/>' for k in range(9))
           + f'<circle cx="{hx + 22}" cy="{hy + 9}" r="6" fill="{PAP2}" stroke="{CHERV}" stroke-width=".9"/>')
    o.append(_klik("Хата", rb[1] if rb else "1", rb[2] if rb else "", hut, "khata"))
    napys(o, hx, hy - hh / 2 - 12, "хата 356", 9.5, kolir=INK, bold=True)
    napys(o, hx + 22, hy + hh / 2 + 9, "піч", 6.8, kolir=CHERV, ital=True)
    napys(o, hx - 18, hy - 4, "ларь", 6.8, kolir=INK2, ital=True)

    # повітка
    px, py = 300, 112
    rb = _bud(bud, "повітка")
    o.append(_klik("Повітка", rb[1] if rb else "1", (rb[2] if rb else ""),
                   f'<rect x="{px - 30}" y="{py - 14}" width="60" height="28" fill="{PAP}" stroke="{INK}" stroke-width="1.1"/>'
                   f'<path d="M{px - 30} {py - 14} l60 28 M{px + 30} {py - 14} l-60 28" stroke="{POLE}" stroke-width=".6"/>'))
    napys(o, px, py + 25, "повітка", 9, kolir=INK, bold=True)

    # яма громади — за повіткою
    yx, yy = 312, 68
    ya = s.get("yama_hromady")
    yq = ya[1] if isinstance(ya, list) and len(ya) > 1 and not isinstance(ya[0], list) else ""
    yz = ya[2] if isinstance(ya, list) and len(ya) > 2 and not isinstance(ya[0], list) else ""
    o.append(_klik("Яма громади", yq, yz, f'<circle cx="{yx}" cy="{yy}" r="9" fill="{POLE}" stroke="{INK}" stroke-width="1"/>'
                   f'<circle cx="{yx}" cy="{yy}" r="5" fill="none" stroke="{CHERV}" stroke-width="1"/><path d="M{yx - 5} {yy} h10 M{yx} {yy - 5} v10" stroke="{CHERV}" stroke-width="1"/>'))
    napys(o, yx - 14, yy - 4, "яма громади", 8.2, kolir=CHERV, bold=True, anchor="end")
    napys(o, yx - 14, yy + 6, "за повіткою", 7, kolir=INK2, ital=True, anchor="end")

    # стіжок
    sx, sy = 392, 104
    rb = _bud(bud, "стіжок")
    o.append(_klik("Стіжок", rb[1] if rb else "1", rb[2] if rb else "",
                   f'<ellipse cx="{sx}" cy="{sy + 6}" rx="16" ry="5" fill="{POLE}" opacity=".6"/>'
                   f'<path d="M{sx - 15} {sy + 6} Q {sx - 12} {sy - 18} {sx} {sy - 20} Q {sx + 12} {sy - 18} {sx + 15} {sy + 6} Z" fill="{POLE}" stroke="{INK}" stroke-width=".9"/>'
                   f'<path d="M{sx} {sy - 20} v-5" stroke="{INK}" stroke-width="1"/>'))
    napys(o, sx, sy + 22, "стіжок", 8.6, kolir=INK, bold=True)

    # загорода
    zx, zy = 372, 200
    rb = _bud(bud, "загорода")
    zg = (f'<ellipse cx="{zx}" cy="{zy}" rx="40" ry="26" fill="{LIS2}" opacity=".2"/>'
          f'<ellipse cx="{zx}" cy="{zy}" rx="40" ry="26" fill="none" stroke="{INK}" stroke-width="1.6" stroke-dasharray="1 3" stroke-linecap="round"/>')
    for k in range(4):
        a = rnd.uniform(-1, 1)
        x0, y0 = zx - 20 + k * 13, zy - 6 + (k % 2) * 10
        zg += f'<path d="M{x0 - 5} {y0} q1 -4 5 -4 h3 l2 -2 M{x0 - 4} {y0} v3 M{x0 + 2} {y0} v3" fill="none" stroke="{INK}" stroke-width=".8" transform="rotate({a * 8:.1f} {x0} {y0})"/>'
    o.append(_klik("Загорода", rb[1] if rb else "1", (rb[2] if rb else "") + " Худоба — за статтю й віком вище на сторінці.", zg))
    napys(o, zx, zy + 38, "загорода", 8.6, kolir=INK, bold=True)

    # зернові ями (три)
    rb = _bud(bud, "ями")
    pits = "".join(f'<circle cx="{238 + k * 18}" cy="{224 + (k % 2) * 6}" r="6.5" fill="{POLE}" stroke="{INK}" stroke-width=".9"/>'
                   f'<path d="M{238 + k * 18 - 4} {224 + (k % 2) * 6} h8" stroke="{INK2}" stroke-width="1.2"/>' for k in range(3))
    o.append(_klik("Зернові ями", rb[1] if rb else "3", rb[2] if rb else "", pits))
    napys(o, 256, 248, "зернові ями ×3", 8.4, kolir=INK, bold=True)

    # курник — стара землянка
    kx, ky = 120, 222
    rb = _bud(bud, "курник")
    o.append(_klik("Курник — стара землянка", rb[1] if rb else "1", (rb[2] if rb else "") + " Перша Ансілина хата (355–356).",
                   f'<path d="M{kx - 20} {ky + 8} Q {kx} {ky - 18} {kx + 20} {ky + 8} Z" fill="{PAP2}" stroke="{INK}" stroke-width="1"/>'
                   f'<path d="M{kx - 4} {ky + 8} v-6 h8 v6" fill="{INK2}"/>'))
    napys(o, kx, ky + 20, "курник", 8.6, kolir=INK, bold=True)
    napys(o, kx, ky + 29, "стара землянка", 7, kolir=INK2, ital=True)

    # сусіди
    # сусіди — як на плані села: Гайнин (двір 3) на північний схід, Мерилин (двір 4) на південний схід
    o.append(f'<g transform="translate(446 160) scale(2.8)"><use href="#KHhata"/></g>')
    napys(o, 440, 176, "Гайнин двір", 8.2, kolir=INK, bold=True)
    napys(o, 440, 185, "за тином", 6.8, kolir=INK2, ital=True)
    o.append(f'<g transform="translate(446 266) scale(2.6)"><use href="#KHhata"/></g>')
    napys(o, 440, 282, "Мерилин двір", 8, kolir=INK)
    napys(o, 440, 291, "свій з 365", 6.8, kolir=INK2, ital=True)

    # проєкти — пунктиром і номером
    for p in proekty:
        if not p.get("xy"):
            continue
        x, y = p["xy"]
        kol = CHERV if p["status"] == "треба" else ZOL
        z = f'{p["status"]}. Праця: {p["pratsia"]}; коли: {p["koly"]}. Матеріал: {p["material"]}. Дасть: {p["dast"]}. Ризик: {p["ryzyk"]}. {p["chomu"]}'
        ring = ""
        if p["n"] == 6:
            ring = f'<path d="M{gx - 48} {gy - 30} h96 v60 h-96 z" fill="none" stroke="{kol}" stroke-width="1.1" stroke-dasharray="4 3"/>'
        elif p["n"] == 2:
            ring = f'<path d="M{sx - 22} {sy - 30} h44 v44 h-44 z" fill="none" stroke="{kol}" stroke-width="1.1" stroke-dasharray="4 3"/>'
        elif p["n"] == 8:
            ring = f'<rect x="{hx - hw / 2 - 8}" y="{hy - hh / 2 - 8}" width="{hw + 16}" height="{hh + 16}" rx="8" fill="none" stroke="{kol}" stroke-width="1" stroke-dasharray="2 3"/>'
        elif p["n"] in (3, 5, 7):
            ring = f'<circle cx="{x}" cy="{y}" r="{8 if p["n"] == 3 else 13}" fill="none" stroke="{kol}" stroke-width="1.1" stroke-dasharray="3 2.5"/>'
        badge = (f'<circle cx="{x + (11 if p["n"] in (3, 5, 7) else 0)}" cy="{y - (11 if p["n"] in (3, 5, 7) else 0)}" r="6.4" fill="{kol}" stroke="{PAP}" stroke-width="1"/>'
                 f'<text x="{x + (11 if p["n"] in (3, 5, 7) else 0)}" y="{y - (11 if p["n"] in (3, 5, 7) else 0) + 3}" text-anchor="middle" font-family="Georgia,serif" font-size="8" font-weight="bold" fill="{PAP}">{p["n"]}</text>')
        o.append(_klik(f'{p["n"]}. {p["nazva"]}', p["status"], z, ring + badge))

    # рамка, картуш, троянда, легенда
    ramka(o, SimpleNamespace(W=W, H=H), "ДВІР АНСІЛИ", "тепер Гайнин · план умовний")
    troiandа(o, W - 34, 62, 13)
    o.append(f'<g transform="translate(26 30)"><circle r="5" fill="{CHERV}"/><text x="9" y="3" font-family="Georgia,serif" font-size="7.6" fill="{INK}">треба</text>'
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


def dvir_plan_html(d):
    f = KOR / "doslidzhennya" / "yadro" / "rozbudova.json"
    r = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"proekty": []}
    pr = r.get("proekty", [])
    return ('<h4>План двору</h4><p class="de">Що стоїть — з книги; де саме — умовно: книга каже «за повіткою», «з боку старої землянки», '
            '«за тином», але плану не дає [МОДЕЛЬ]. Торкни будівлю чи номер — побачиш, звідки.</p>'
            f'<figure class="khk">{plan_dvoru(d, pr)}</figure>'
            '<h4>Що можна збудувати чи переробити</h4><p class="de">Як робили черняхівці: дуб рубали взимку, лозу різали навесні, глину брали під кручею, '
            'солому — після жнив; велике робили толокою. Праця — у людино-днях, оцінка [МОДЕЛЬ]; повністю — doslidzhennya/rozbudova.md. '
            'Тепер це частина рушія: щопори він рахує вільні руки двору за місяцями, вік будівель і матеріал, а потрібну лагодину кладе в тиск з ціною в людино-днях — doslidzhennya/budova.md. Будувати чи ні, вирішує Гайна.</p>' + proekty_html(pr, r.get("shchoroku", "")))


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
    r = json.loads((KOR / "doslidzhennya/yadro/rozbudova.json").read_text(encoding="utf-8"))
    Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/ans/dvirplan.svg").write_text(plan_dvoru(d, r["proekty"]), encoding="utf-8")
