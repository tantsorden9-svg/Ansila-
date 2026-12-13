"""План села й блок дворів для сторінки «Двір і господарство» (13.12.2026, прохання Дена, п. 12:
«і карту і гарний блок села — кожну хату, хто в ній; зручно для візуального читання і контролю»).

Дані — state/mayno.json → selo.dvory.riadky (тріска дворів). Розстановка хат на плані — [МОДЕЛЬ]:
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
KOROTKO = {1: "Ансіли", 2: "брата", 3: "Гайни", 4: "Мерили", 5: "старости", 6: "ткалі", 7: "з волами", 8: "третій з кутка",
           9: "повитухи", 10: "з-під кручі", 11: "з бугаєм", 12: "коновала", 13: "Аудагіса", 14: "Гунтилиної невістки",
           15: "Аудагісового свата", 16: "«троє чоловіків»", 17: "Ратілиної рідні", 18: "незгаданий 1", 19: "пастуха", 20: "незгаданий 3"}
# (x, y) на полотні 480×400 [МОДЕЛЬ]
MISTSE = {1: (372, 205), 3: (420, 168), 4: (395, 252), 2: (262, 196), 9: (215, 245), 12: (300, 250), 13: (176, 196),
          15: (140, 240), 16: (250, 142), 17: (345, 132), 18: (170, 142), 20: (372, 80), 19: (268, 84),
          5: (70, 92), 6: (110, 60), 7: (40, 140), 8: (128, 112), 14: (64, 190),
          10: (128, 330), 11: (236, 316)}


def hata(o, x, y, n, st, holovna=False):
    nz, kol = STATOK.get(st, ("?", "#999"))
    s = 1.35 if holovna else 1.0
    o.append(f'<g transform="translate({x} {y}) scale({s})">'
             f'<ellipse cx="0" cy="7" rx="17" ry="5" fill="{INK}" opacity=".12"/>'
             f'<path d="M-11 6 v-9 l11 -9 l11 9 v9 z" fill="{kol}" stroke="{INK}" stroke-width=".9"/>'
             f'<path d="M-13 -2 l13 -11 l13 11" fill="none" stroke="{ZOL}" stroke-width="2.4" stroke-linecap="round"/>'
             f'<rect x="-2.5" y="0" width="5" height="6" fill="{INK}" opacity=".55"/>'
             f'<circle cx="11" cy="-10" r="6.5" fill="{PAP}" stroke="{INK}" stroke-width=".8"/>'
             f'<text x="11" y="-7.3" text-anchor="middle" font-family="Georgia,serif" font-size="7.5" font-weight="bold" fill="{INK}">{n}</text></g>')


def z_ryadka(r):
    st = r.get("statok")
    nz = STATOK.get(st, ("?", ""))[0]
    rows = [("Хто", r.get("hto")), ("Що мають", r.get("maiut")), ("Статок", f"{st} з 5 — {nz}"), ("Руки", r.get("ruky")),
            ("Лінія / ремесло", r.get("liniia")), ("Тягло", r.get("tiahlo")), ("Хід року", r.get("khid")), ("Розділи", r.get("rozd")),
            ("Звідки кидок", r.get("dzherelo_kydka"))]
    return "\n".join(f"{k}: {v}" for k, v in rows if v not in (None, ""))


def plan_sela(dv):
    W, H = 480, 400
    rnd = random.Random(21)
    rr = {r["n"]: r for r in dv.get("riadky", [])}
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="План села" xmlns="http://www.w3.org/2000/svg" class="selosvg">', DEFS,
         f'<rect width="{W}" height="{H}" fill="{PAP}"/><rect width="{W}" height="{H}" fill="{PAP}" filter="url(#KHpap)"/>']
    # Буг унизу, Синюха справа впадає в Буг
    bug = zhvyvyty([(-5, 372), (120, 360), (260, 352), (380, 362), (485, 350)], rnd, 3, 10)
    syn = zhvyvyty([(470, -5), (455, 120), (448, 250), (440, 355)], rnd, 3, 10)
    for P, w in ((bug, 34), (syn, 16)):
        o.append(f'<path d="{gladko(P)}" fill="none" stroke="{VODA2}" stroke-width="{w * 1.8}" opacity=".55"/>'
                 f'<path d="{gladko(P)}" fill="none" stroke="{VODA}" stroke-width="{w * .6}" stroke-linecap="round" opacity=".8"/>')
    napys(o, 70, 388, "Б у г", 11, kolir=VODA, ital=True, ls=".3em")
    o.append(f'<text transform="translate(466 70) rotate(86)" font-family="Georgia,serif" font-size="10" fill="{VODA}" font-style="italic" letter-spacing=".2em">Синюха</text>')
    # круча — штрихи над рікою зліва
    for i in range(24):
        x = 40 + i * 7
        o.append(f'<path d="M{x} 300 l2 {10 + (i % 3) * 3}" stroke="{INK2}" stroke-width=".9"/>')
    o.append(f'<path d="M36 300 Q120 292 210 300" fill="none" stroke="{INK}" stroke-width="1.2"/>')
    napys(o, 40, 292, "круча", 8, kolir=INK2, ital=True, anchor="start")
    # лозняк і заплава
    for _ in range(16):
        x = rnd.uniform(240, 440); y = rnd.uniform(326, 340)
        o.append(f'<use href="#KHder2" x="{x:.0f}" y="{y:.0f}"/>')
    # вулиця й стежки [МОДЕЛЬ]
    vul = zhvyvyty([(20, 150), (110, 160), (190, 175), (262, 214), (340, 212), (372, 222)], rnd, 2, 10)
    o.append(f'<path d="{gladko(vul)}" fill="none" stroke="{POLE}" stroke-width="9" stroke-linecap="round" opacity=".7"/>'
             f'<path d="{gladko(vul)}" fill="none" stroke="{INK2}" stroke-width=".6" stroke-dasharray="2 3"/>')
    for a, b in ((2, 16), (2, 9), (2, 12), (16, 19), (17, 20), (13, 15), (8, 5), (8, 6), (13, 18), (9, 10), (12, 11), (1, 4), (1, 3)):
        (x1, y1), (x2, y2) = MISTSE[a], MISTSE[b]
        o.append(f'<path d="M{x1} {y1 + 6} Q{(x1 + x2) / 2 + 8} {(y1 + y2) / 2} {x2} {y2 + 6}" fill="none" stroke="{INK2}" stroke-width=".6" stroke-dasharray="1.5 2.5"/>')
    # дальній кут
    o.append(f'<path d="M18 40 Q90 28 160 50 Q170 110 140 150 Q90 230 20 215 Z" fill="{INK2}" opacity=".07" stroke="{INK2}" stroke-width=".7" stroke-dasharray="3 3"/>')
    napys(o, 24, 34, "дальній кут", 8.4, kolir=INK2, ital=True, anchor="start")
    # яма громади, рада, тин Гайни, стара землянка
    yx, yy = 318, 178
    o.append(f'<ellipse cx="{yx}" cy="{yy}" rx="11" ry="6" fill="{INK}" opacity=".7"/><ellipse cx="{yx}" cy="{yy - 1}" rx="8" ry="3.6" fill="{POLE}"/>')
    napys(o, yx, yy - 10, "яма громади", 7.8, kolir=CHERV, ital=True, bold=True)
    tx, ty = MISTSE[3]
    o.append(f'<path d="M{tx - 24} {ty + 18} q8 -4 16 0 t16 0 t16 0" fill="none" stroke="{INK}" stroke-width="1.1" stroke-dasharray="1 1.6"/>')
    napys(o, tx + 4, ty + 30, "тин", 7.4, kolir=INK2, ital=True)
    # стрілки за межі
    napys(o, W - 12, 26, "поле поховань ≈ півверсти, на схилі ↗", 8, kolir=INK2, ital=True, anchor="end")
    napys(o, 14, 278, "← до Кінецьполя, 7 верст", 8, kolir=INK2, ital=True, anchor="start")
    # хати
    for n, (x, y) in sorted(MISTSE.items(), key=lambda q: q[1][1]):
        r = rr.get(n)
        if not r:
            continue
        holovna = n in (1, 3)
        o.append(f'<g class="sh" data-n="Двір {n}: {e(r["dvir"])}" data-q="статок {r.get("statok")} з 5 · {e(STATOK.get(r.get("statok"), ("?",))[0])}" '
                 f'data-z="{e(z_ryadka(r))}" data-i="khata" tabindex="0" role="button">')
        o.append(f'<rect x="{x - 26}" y="{y - 26}" width="52" height="52" fill="transparent"/>')
        if holovna:
            o.append(f'<circle cx="{x}" cy="{y}" r="22" fill="{CHERV}" opacity=".1" stroke="{CHERV}" stroke-width=".8" stroke-dasharray="2 2"/>')
        hata(o, x, y, n, r.get("statok"), holovna)
        napys(o, x, y + (24 if holovna else 19), KOROTKO.get(n, ""), 8 if not holovna else 9, kolir=CHERV if holovna else INK, bold=holovna)
        o.append("</g>")
    # кіл бугая біля 11
    bx, by = MISTSE[11]
    o.append(f'<path d="M{bx + 42} {by + 2} q6 -7 12 -2 l4 -3 M{bx + 44} {by + 4} v5 M{bx + 52} {by + 3} v5" stroke="{INK}" stroke-width="1" fill="none"/>')
    o.append(f'<rect x="3" y="3" width="{W - 6}" height="{H - 6}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
             f'<rect x="7" y="7" width="{W - 14}" height="{H - 14}" fill="none" stroke="{INK}" stroke-width=".5"/>')
    # легенда статку
    lx = W - 132
    o.append(f'<rect x="{lx - 8}" y="{H - 104}" width="132" height="94" fill="{PAP}" stroke="{INK}" stroke-width=".7" opacity=".93"/>')
    napys(o, lx, H - 90, "статок двору", 8.4, kolir=INK, bold=True, anchor="start", halo=False)
    for i, (k, (nz, kol)) in enumerate(sorted(STATOK.items(), reverse=True)):
        o.append(f'<rect x="{lx}" y="{H - 82 + i * 14}" width="12" height="9" fill="{kol}" stroke="{INK}" stroke-width=".5"/>')
        napys(o, lx + 18, H - 74 + i * 14, f"{k} — {nz}", 8, kolir=INK, anchor="start", halo=False)
    troiandа(o, 420, 84, 11)
    o.append('<rect width="480" height="400" fill="url(#KHvin)" pointer-events="none"/></svg>')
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
        hto_k = hto if hto and hto != "[?]" else "люди не названі [?]"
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
            "Розстановка на плані умовна [МОДЕЛЬ]: книга каже лише, що двір Ансіли на краю, за сто кроків від братового, "
            "Мерилин — при ньому, Гайнин — за тином, а ще є «дальній кут» і хати «з-під кручі» та «над річкою».</p>"
            f'<figure class="khk">{plan_sela(dv)}</figure>'
            + blok_sela(dv)
            + '<p class="de">● — дорослі, • — діти (за тріскою). «[?]» — двір є, а людей книга ще не назвала: їх назве кидок, коли двір увійде в розділ.</p>')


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
