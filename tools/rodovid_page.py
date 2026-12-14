#!/usr/bin/env python3
"""Родове дерево двору для сторінки «Двір і господарство».

Дані: state/rodovid.json (хто чий, риси, шлях) + state/lyudy.json (роки, події).
Малює SVG-дерево з портретними плитками; торк по плитці — картка людини
(та сама шторка #lyst, що й речі: data-n / data-q / data-z / data-i).
Портрети умовні: кольору волосся й облич у книзі нема (крім позначених).
"""
import html
import json
import re
from pathlib import Path

KOR = Path(__file__).resolve().parent.parent
e = html.escape

W, H = 96, 178          # крок колонки й ряду
TW, TH = 86, 142        # плитка
PAD = 10
MIS = {"січ": 1, "лют": 2, "бер": 3, "квіт": 4, "трав": 5, "черв": 6, "лип": 7, "серп": 8, "вер": 9, "жовт": 10, "лист": 11, "груд": 12}
SKIN = "#E3B58E"
HAIR = {"ч": "#5B4434", "ж": "#6B4B36"}


def lyudy_mapa(ly):
    m = {}
    for p in ly.get("lyudy", []):
        m[p["imya"]] = p
    for p in ly.get("bez_viku", []):
        m.setdefault(p["imya"], p)
    return m


def vik(nar, mis_nar, rik, mis):
    """Вік за правилом канону: рік додається в березні; хто народився після березня — мінус 1."""
    if not isinstance(nar, int):
        return None
    v = rik - nar
    if (mis_nar or 1) > 3:
        v -= 1
    if mis < 3:          # до березня ще не додали
        v -= 1
    return max(v, 0)


def roky(o, L, rik, mis):
    """(народження, смерть, вік зараз або на смерть, живий?)"""
    nar = o.get("nar", L.get("nar"))
    pom = o.get("pom", L.get("pom"))
    pryb = L.get("pryblyzno") or o.get("pryblyzno")
    zhyvyi = pom is None
    if zhyvyi:
        v = vik(nar, L.get("mis", o.get("mis")), rik, mis)
    elif isinstance(pom, int) and isinstance(nar, int):
        m_n = L.get("mis", o.get("mis"))
        m_p = L.get("pom_mis", o.get("pom_mis"))
        if m_n and m_p:      # обидва місяці відомі — точно
            v = max(pom - nar - (1 if m_p < m_n else 0), 0)
        else:
            v = max(pom - nar - (1 if (m_n or 1) > 3 else 0), 0)
    else:
        v = None
    n = ("≈" if pryb else "") + str(nar) if nar is not None else "?"
    return n, pom, v, zhyvyi


def portret(pid, stat, v, zhyvyi, kolir, volossia=None):
    """Умовний портрет 64×72: плечі в кольорі роду, обличчя, волосся/хустка, борода."""
    v = 30 if v is None else v
    dyt = v < 12
    syvyi = v >= 50
    hair = "#B8B2A6" if syvyi else (volossia or HAIR[stat])
    p = [f'<circle cx="32" cy="34" r="31" fill="{kolir}" opacity=".18"/>']
    # плечі
    sh = 46 if not dyt else 50
    p.append(f'<path d="M{10 if not dyt else 16} 72 Q{12 if not dyt else 18} {sh} 32 {sh-2} Q{52 if not dyt else 46} {sh} {54 if not dyt else 48} 72Z" fill="{kolir}" opacity=".85"/>')
    p.append(f'<path d="M27 {sh-2} L32 {sh+6} L37 {sh-2}" fill="none" stroke="#2A2622" stroke-width="1.2" opacity=".5"/>')
    fy, fr = (32, 12) if not dyt else (36, 10)
    if stat == "ж" and not dyt:
        # хустка заміжньої (умовно)
        p.append(f'<path d="M{32-fr-4} {fy+2} Q{32-fr-5} {fy-fr-8} 32 {fy-fr-7} Q{32+fr+5} {fy-fr-8} {32+fr+4} {fy+2} L{32+fr+6} {fy+fr+8} L{32-fr-6} {fy+fr+8}Z" fill="#D8CDB8"/>')
    elif stat == "ж":
        p.append(f'<path d="M{32-fr-1} {fy+3} Q{32-fr-2} {fy-fr-4} 32 {fy-fr-3} Q{32+fr+2} {fy-fr-4} {32+fr+1} {fy+3}Z" fill="{hair}"/>')
        p.append(f'<path d="M{32+fr} {fy} q4 8 1 18" stroke="{hair}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    p.append(f'<ellipse cx="32" cy="{fy}" rx="{fr-1}" ry="{fr}" fill="{SKIN}"/>')
    if stat == "ч":
        p.append(f'<path d="M{32-fr} {fy-2} Q{32-fr} {fy-fr-4} 32 {fy-fr-3} Q{32+fr} {fy-fr-4} {32+fr} {fy-2} Q{32+fr-3} {fy-fr+2} 32 {fy-fr+1} Q{32-fr+3} {fy-fr+2} {32-fr} {fy-2}Z" fill="{hair}"/>')
        if v >= 17:
            p.append(f'<path d="M{32-fr+2} {fy+2} Q{32-fr+2} {fy+fr+5} 32 {fy+fr+6} Q{32+fr-2} {fy+fr+5} {32+fr-2} {fy+2} Q{32+4} {fy+6} 32 {fy+6} Q{28} {fy+6} {32-fr+2} {fy+2}Z" fill="{hair}"/>')
    # очі й рот
    p.append(f'<circle cx="28" cy="{fy-1}" r="1.1" fill="#2A2622"/><circle cx="36" cy="{fy-1}" r="1.1" fill="#2A2622"/>')
    if not (stat == "ч" and v >= 17):
        p.append(f'<path d="M29.5 {fy+5} q2.5 1.5 5 0" stroke="#8A5A44" stroke-width="1" fill="none"/>')
    if syvyi:
        p.append(f'<path d="M25 {fy-5} q3 -1 5 0 M34 {fy-5} q3 -1 5 0" stroke="#8A6E58" stroke-width=".7" fill="none"/>')
    g = "".join(p)
    if not zhyvyi:
        g = f'<g filter="url(#sire)" opacity=".75">{g}</g>'
    return f'<symbol id="i-p-{pid}" viewBox="0 0 64 72">{g}</symbol>'


def roky_slovo(v):
    """1 рік, 2 роки, 5 років."""
    if v % 10 == 1 and v % 100 != 11:
        return f"{v} рік"
    if 2 <= v % 10 <= 4 and not 12 <= v % 100 <= 14:
        return f"{v} роки"
    return f"{v} років"


def podii(hto):
    """Події з рядка lyudy.json: частини між «;» — по рядку."""
    if not hto:
        return []
    hto = re.sub(r"\*\*", "", hto)
    return [s.strip() for s in re.split(r";\s+", hto) if s.strip()]


def karta(o, L, rody, rik, mis, koly=""):
    n, pom, v, zhyvyi = roky(o, L, rik, mis)
    rid = rody.get(o["rid"], ["", ""])[0]
    rol = (o["rol"] + " · ") if o.get("rol") else ""
    if o.get("rq"):
        rq = rol + o["rq"]
    elif o.get("dolia_nevidoma"):
        rq = rol + "доля після останнього запису невідома"
    elif zhyvyi:
        rq = rol + f"нар. {n}" + (f" · {v} на {koly or rik}" if v is not None else "")
    else:
        rq = rol + f"{n} — † {pom}" + (f" · прожив{'ла' if o['stat'] == 'ж' else ''} {roky_slovo(v) if v else 'менше року'}" if v is not None else "")
    z = [f"Рід: {rid}"]
    if o.get("zviazok"):
        z.append(f"Зв'язок із двором: {o['zviazok']}")
    if o.get("imia_nema"):
        z.append(o["imia_prychyna"] if o.get("imia_prychyna") else ("Ім'я дадуть навесні — так звичай." if o.get("imya", "").startswith("Ще") else "Імені не мала — не дожила до того, як дають ім'я." if o.get("stat") == "ж" and not o.get("stat_nema") else "Імені не мав — не дожив до того, як дають ім'я." if not o.get("stat_nema") else "Імені не мало — не дожило до того, як дають ім'я.") + (" Стать теж не записана — малюнок умовний." if o.get("stat_nema") else ""))
    if o.get("prych_chomu") or o.get("prych"):
        z.append(f"Від чого помер{'ла' if o.get('stat') == 'ж' else '' if not o.get('stat_nema') else 'ло'}: " + (o.get("prych_chomu") or o["prych"]))
    if o.get("dolia_nevidoma"):
        z.append("Чи живі на 386 — книга не каже [?].")
    if o.get("rysy"):
        z.append("\nРиси:\n" + "\n".join(f"• {r}" for r in o["rysy"]))
    if o.get("shliakh"):
        z.append(f"\nШлях:\n{o['shliakh']}")
    if o.get("lyshyv"):
        z.append(f"\nЩо лишив і кому:\n{o['lyshyv']}")
    if o.get("mohyla"):
        z.append(f"\nУ могилі:\n{o['mohyla']}")
    pd = podii(L.get("hto") or o.get("hto", ""))
    if pd:
        z.append("\nПодії (з книги):\n" + "\n".join(f"• {s}" for s in pd))
    z.append("\nДжерело: " + (o.get("dzherelo") or "state/lyudy.json; state/rodovid.json"))
    return rq, "\n".join(z), (n, pom, v, zhyvyi)


def rodovid_html(rik=386, mis=2, koly="кінець лют. 386"):
    rd = json.loads((KOR / "state/rodovid.json").read_text(encoding="utf-8"))
    ly = json.loads((KOR / "state/lyudy.json").read_text(encoding="utf-8"))
    LM = lyudy_mapa(ly)
    rody = rd["rody"]
    os_ = rd["osoby"]
    byid = {o["id"]: o for o in os_}
    # ---- розклад (14.12.2026, читач: «немає між родами пустого простору; лінії не квадратні; під Ансілою син брата»):
    # x у rodovid.json для рядів 0–3 — лише порядок; місце рахується тут: кожна сім'я — свій прямокутник,
    # діти під своїми батьками, між сім'ями — проміжок, кожна родина — у своїй смузі з підписом.
    # Ряд 4 (люди двору) — як записано.
    GAP_SIB, GAP_FAM, GAP_ROD = 0.12, 0.7, 1.3
    derevo = [o for o in os_ if o["ryad"] < 4]
    dset = {o["id"] for o in derevo}

    def maye_bat(o):
        return any(b in byid for b in o.get("bat", []))

    pary = {o["id"]: list(o.get("para", [])) for o in derevo}
    for o in derevo:   # батьки без «para», але зі спільними дітьми — теж пара
        b = [x for x in o.get("bat", []) if x in dset]
        if len(b) == 2:
            for a, c in (b, b[::-1]):
                if c not in pary[a]:
                    pary[a].append(c)
    pryv = {}   # хто стоїть при парі, а не під своїми батьками → id пари
    for o in derevo:
        for pid in pary[o["id"]]:
            q = byid.get(pid)
            if not q or pid not in dset:
                continue
            if o.get("do_pary") or (not maye_bat(o) and maye_bat(q) and not q.get("do_pary")) or (
                    not maye_bat(o) and not maye_bat(q) and (o.get("bik") or (o["x"] > q["x"] and not q.get("bik")))):
                pryv[o["id"]] = pid

    def dity(pid):
        return sorted((o for o in derevo if pid in o.get("bat", []) and o["id"] not in pryv),
                      key=lambda o: (o.get("pom") == "малими", o["x"]))

    def chleny(pid):
        liv = [byid[s] for s, p in pryv.items() if p == pid and byid[s].get("bik") == "l"]
        prav = [byid[s] for s, p in pryv.items() if p == pid and byid[s].get("bik") != "l"]
        return liv + [byid[pid]] + prav

    korinnia = [o for o in derevo if o["id"] not in pryv and not maye_bat(o)]
    plavuchi = [o for o in korinnia if not dity(o["id"]) and any(o["id"] in byid[s].get("bat", []) for s in pryv)]
    korinnia = sorted((o for o in korinnia if o not in plavuchi), key=lambda o: o["x"])
    SHYR = {}

    def shyr(pid):
        kk = dity(pid)
        cw = sum(shyr(k["id"]) for k in kk) + sum(
            GAP_FAM if (dity(a["id"]) or dity(b["id"])) else GAP_SIB for a, b in zip(kk, kk[1:]))
        SHYR[pid] = max(len(chleny(pid)), cw)
        return SHYR[pid]

    MISCE, SMUHY = {}, []

    def rozmist(pid, x0, hlyb):
        kk = dity(pid)
        w = SHYR[pid]
        cw = sum(SHYR[k["id"]] for k in kk) + sum(
            GAP_FAM if (dity(a["id"]) or dity(b["id"])) else GAP_SIB for a, b in zip(kk, kk[1:]))
        kx, ctr = x0 + (w - cw) / 2, []
        for i, k in enumerate(kk):
            if i:
                a = kk[i - 1]
                kx += GAP_FAM if (dity(a["id"]) or dity(k["id"])) else GAP_SIB
            ctr.append(rozmist(k["id"], kx, hlyb + 1))
            kx += SHYR[k["id"]]
        ch = chleny(pid)
        c = (ctr[0] + ctr[-1]) / 2 if ctr else x0 + w / 2
        st = min(max(c - len(ch) / 2, x0), x0 + w - len(ch))
        for i, o in enumerate(ch):
            MISCE[o["id"]] = st + i
        if kk and hlyb == 1:
            hl = max(glyb(pid))
            SMUHY.append((x0, x0 + w, byid[pid]["ryad"] + 1, hl, byid[pid], 1))
        return MISCE[pid] + 0.5

    def glyb(pid):
        kk = dity(pid)
        return [byid[pid]["ryad"]] + [r for k in kk for r in glyb(k["id"])]

    x = 0.0
    for k in korinnia:
        shyr(k["id"])
        rozmist(k["id"], x, 0)
        SMUHY.append((x, x + SHYR[k["id"]], k["ryad"], max(glyb(k["id"])), k, 0))
        x += SHYR[k["id"]] + GAP_ROD
    zaniato = {}
    for pid, xx in MISCE.items():
        zaniato.setdefault(byid[pid]["ryad"], []).append(xx)
    for o in plavuchi:   # мати Оди — над дочкою, у вільному місці
        dyt = next(byid[s] for s in pryv if o["id"] in byid[s].get("bat", []))
        xx = MISCE[dyt["id"]]
        while any(abs(xx - z) < 1 for z in zaniato.get(o["ryad"], [])):
            xx += 0.1
        MISCE[o["id"]] = xx
        zaniato.setdefault(o["ryad"], []).append(xx)
    xs = {o["id"]: (MISCE[o["id"]] if o["id"] in MISCE else o["x"]) for o in os_}
    maxx = max(xs.values())
    maxr = max(o["ryad"] for o in os_)
    TOP = 26
    SW = int(PAD * 2 + (maxx + 1) * W + 90)  # +90 — підписи поколінь праворуч не лізуть на плитки
    SH = int(PAD * 2 + TOP + (maxr + 1) * H + 30)

    def pos(o):
        x = PAD + xs[o["id"]] * W + (W - TW) / 2
        y = PAD + TOP + o["ryad"] * H + (30 if o["ryad"] == 4 else 0)
        return x, y

    symb, lines, tiles, smuhy = [], [], [], []
    # смуги родин: підпис угорі; внутрішні — родини дітей батьків Ансіли й Свануільди
    for x0, x1, r0, r1, o, riv in SMUHY:
        kol = rody.get(o.get("rid"), ["", "#888"])[1]
        X0, X1 = PAD + x0 * W - 3 + riv * 3, PAD + x1 * W + 3 - riv * 3
        Y0 = PAD + TOP + r0 * H - (22 if riv == 0 else 17)
        Y1 = PAD + TOP + r1 * H + TH + (8 if riv == 0 else 4)
        if riv == 0:
            nap = o.get("rod_napys") or rody.get(o.get("rid"), [""])[0]
        else:
            nap = o.get("rodyna_napys") or f"Родина: {o['imya']}"
        smuhy.append(f'<rect x="{X0:.1f}" y="{Y0:.1f}" width="{X1 - X0:.1f}" height="{Y1 - Y0:.1f}" rx="14" '
                     f'style="fill:{kol};opacity:{.07 if riv == 0 else .11}"/>')
        smuhy.append(f'<text x="{X0 + 10:.1f}" y="{Y0 + 12:.1f}" class="rs rsh">{e(nap)}</text>')
    # лінії пар
    bachene = set()
    for o in os_:
        for pid in o.get("para", []):
            k = tuple(sorted((o["id"], pid)))
            if k in bachene or pid not in byid:
                continue
            bachene.add(k)
            a, b = sorted((o, byid[pid]), key=lambda q: xs[q["id"]])
            ax, ay = pos(a)
            bx, _ = pos(b)
            yy = ay + 40
            lines.append(f'<line x1="{ax + TW}" y1="{yy}" x2="{bx}" y2="{yy}" class="rp"/>')
            lines.append(f'<circle cx="{(ax + TW + bx) / 2}" cy="{yy}" r="3" class="rpk"/>')
    # лінії до дітей: групуємо дітей за батьками
    grupy = {}
    for o in os_:
        if o.get("bat"):
            grupy.setdefault(tuple(sorted(o["bat"])), []).append(o)

    # гілки кольором (14.12.2026, читач: «під Ансілою діти Дагамунда» — не видно, куди йде гілка):
    # нащадки Дагамунда — помаранчева лінія, нащадки Ансіли — золота, решта — колір роду батьків
    GILKY = {"dahamund": "#D9874A", "ansila": "#E8C35A"}

    def gilka(pid):
        o, krok = byid.get(pid), 0
        while o and krok < 8:
            if o["id"] in GILKY:
                return GILKY[o["id"]]
            o = next((byid[b] for b in o.get("bat", []) if b in byid and byid[b].get("rid") == "ansila"), None)
            krok += 1
        return None

    for bat, dd in grupy.items():
        bb = [byid[b] for b in bat if b in byid]
        if not bb:
            continue
        bx = [pos(b)[0] + TW / 2 for b in bb]
        by = pos(bb[0])[1]
        dash = ' stroke-dasharray="3 3"' if dd[0]["ryad"] == 4 else ""
        kol = next((gilka(b["id"]) for b in bb if gilka(b["id"])), None)
        if not kol and bb[0].get("rid") not in ("ansila", "dvir"):  # батьки Ансіли — сіра лінія; інші роди — свій колір
            kol = rody.get(bb[0].get("rid"), ["", ""])[1]
        if kol and dd[0]["ryad"] != 4:
            dash += f' style="stroke:{kol};stroke-width:2.4;opacity:.9"'
        if len(bb) == 2 and abs(xs[bb[0]["id"]] - xs[bb[1]["id"]]) <= 1.01:
            sx = sum(bx) / 2   # від крапки між парою — вниз у щілину між плитками
            lines.append(f'<path d="M{sx:.1f} {by + 40} V{by + TH}" class="rd"{dash}/>')
        else:
            sx = bx[0]
        sy = by + TH
        # плавні лінії (14.12.2026, читач: «хай будуть лінії не квадратні»)
        for d in dd:
            cx, cy = pos(d)[0] + TW / 2, pos(d)[1]
            m = (sy + cy) / 2
            lines.append(f'<path d="M{sx:.1f} {sy} C{sx:.1f} {m:.1f} {cx:.1f} {m:.1f} {cx:.1f} {cy}" class="rd"{dash}/>')
    # плитки
    for o in os_:
        L = LM.get(o.get("lyudy", ""), {})
        rq, z, (n, pom, v, zhyvyi) = karta(o, L, rody, rik, mis, koly)
        kol = rody.get(o["rid"], ["", "#888"])[1]
        zh_p = zhyvyi and not o.get("rq")
        symb.append(portret(o["id"], o["stat"], o.get("v_portret", v), zh_p, kol, o.get("volossia")))
        x, y = pos(o)
        im = o["imya"]
        if o.get("hurt"):
            im = f'{im}'
        slova = im.split(" ")
        r1, r2 = im, ""
        if len(im) > 12 and len(slova) > 1:
            r1 = " ".join(slova[: (len(slova) + 1) // 2])
            r2 = " ".join(slova[(len(slova) + 1) // 2:])
        # роль — під ім'ям, дрібніше; довга — у два рядки
        rol = o.get("rol", "")
        rs = [rol] if len(rol) <= 15 else [rol[: rol.rfind(" ", 0, 16)], rol[rol.rfind(" ", 0, 16) + 1:]] if " " in rol[:16] else [rol]
        rs = [t for t in rs if t] if rol else []
        rk = (f"{n}–{pom}" + (f" · {v} р." if v else " · до року" if v == 0 else "")) if not zhyvyi else f"{n} · {v}" if v is not None else n
        if not zhyvyi and o.get("pom") == "малими":
            rk = "† малими"
        if o.get("dolia_nevidoma"):
            rk = "доля невідома"
        if o.get("rk"):
            rk, zhyvyi = o["rk"], False
        klas = "rt" + ("" if zhyvyi else " rm") + (" rg" if o.get("heroi") else "") + (" ru" if o.get("dolia_nevidoma") else "")
        yy = y + 86
        txt = f'<text x="{x + TW / 2}" y="{yy}" class="rn">{e(r1)}</text>'
        if r2:
            yy += 12
            txt += f'<text x="{x + TW / 2}" y="{yy}" class="rn">{e(r2)}</text>'
        for t in rs:
            yy += 10.5
            txt += f'<text x="{x + TW / 2}" y="{yy}" class="rr">{e(t)}</text>'
        pr = o.get("prych") if not zhyvyi else None
        yy = min(yy + 12.5, y + TH - (18 if pr else 6))
        txt += f'<text x="{x + TW / 2}" y="{yy}" class="ry">{e(rk)}</text>'
        if pr:
            txt += f'<text x="{x + TW / 2}" y="{yy + 11.5}" class="rr">† {e(pr)}</text>'
        tiles.append(
            f'<g class="{klas}" data-n="{e(o["imya"])}" data-q="{e(rq)}" data-z="{e(z)}" data-i="p-{o["id"]}" tabindex="0" role="button"'
            f' aria-label="{e(o["imya"] + (", " + rol if rol else ""))}">'
            f'<rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="9" class="rb" style="stroke:{kol}"/>'
            f'<use href="#i-p-{o["id"]}" x="{x + 13}" y="{y + 4}" width="60" height="66"/>'
            + (f'<text x="{x + TW - 8}" y="{y + 16}" class="rx">†</text>' if not zhyvyi else "")
            + (f'<text x="{x + 8}" y="{y + 16}" class="rx">×2</text>' if o.get("hurt") else "")
            + txt + "</g>")
    # підпис смуги людей двору
    y4 = PAD + TOP + 4 * H + 2
    lines.append(f'<text x="{PAD}" y="{y4}" class="rs">Люди двору — не за кров\'ю (наймити, учень)</text>')
    lines.append(f'<line x1="{PAD}" y1="{y4 + 6}" x2="{SW - PAD}" y2="{y4 + 6}" class="rp" opacity=".4"/>')
    # підписи рядів
    for r, t in ((0, "батьки"), (1, "покоління Ансіли"), (2, "діти"), (3, "онуки")):
        lines.append(f'<text x="{SW - PAD}" y="{PAD + TOP + r * H + TH + 14}" class="rs" text-anchor="end">{t}</text>')

    leg = "".join(f'<span><i style="background:{c}"></i>{e(t)}</span>' for k, (t, c) in rody.items() if k != "brid")
    svg = (f'<svg class="rodsvg" viewBox="0 0 {SW} {SH}" width="{SW}" height="{SH}" role="img" aria-label="Родове дерево двору">'
           '<defs><filter id="sire"><feColorMatrix type="saturate" values=".15"/></filter></defs>'
           + "".join(smuhy) + "".join(lines) + "".join(tiles) + "</svg>")
    return ("<h3>Родове дерево</h3>"
            '<p class="de">Від батьків Ансіли до онуків; знизу — люди двору не за кров\'ю. Гортай убік, торкни людину — '
            "картка: роки, риси, шлях і всі події з книги. Під ім'ям — хто кому. Сіре з † — померлі. Імена, яких книга не дала, кинуто за звичаєм (журнал кидків); під роками померлих — від чого (з книги або кидком; пояснення в картці); «Без імені» — не дожили до того, як дають ім'я; «Ім'я втрачене» — було, та ніхто не пам'ятає. Портрети умовні: облич і волосся книга не описує.</p>"
            f'<div class="rodleg">{leg}</div>'
            '<div class="rodleg"><span><i style="background:#E8C35A;height:.25rem"></i>лінія гілки Ансіли</span><span><i style="background:#D9874A;height:.25rem"></i>лінія гілки Дагамунда</span></div>'
            f'<svg width="0" height="0" style="position:absolute">{"".join(symb)}</svg>'
            f'<div class="rodwrap">{svg}</div>')


CSS = """
.rodwrap{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:.4rem -.8rem 1.4rem;padding:0 .8rem;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);background:color-mix(in srgb,var(--daub-2) 60%,transparent)}
.rodsvg{display:block;font-family:inherit}
.rodsvg .rb{fill:var(--daub-2);stroke-width:1.3}
.rodsvg .rt{cursor:pointer}
.rodsvg .rt:hover .rb,.rodsvg .rt:focus .rb{fill:color-mix(in srgb,var(--notch) 14%,var(--daub-2))}
.rodsvg .rg .rb{stroke-width:2.6}
.rodsvg .ru .rb{stroke-dasharray:1.5 3}
.rodsvg .rm .rb{fill:color-mix(in srgb,var(--daub) 70%,var(--daub-2));stroke-dasharray:4 3}
.rodsvg .rn{fill:var(--soot);font-size:11.5px;font-weight:600;text-anchor:middle}
.rodsvg .rm .rn{fill:var(--soot-2)}
.rodsvg .rr{fill:var(--soot-2);font-size:9px;font-style:italic;text-anchor:middle}
.rodsvg .ry{fill:var(--soot-2);font-size:10px;text-anchor:middle}
.rodsvg .rx{fill:var(--soot-2);font-size:11px;text-anchor:middle}
.rodsvg .rs{fill:var(--soot-2);font-size:10.5px;font-style:italic}
.rodsvg .rsh{fill:var(--soot);font-size:12px;font-weight:600;font-style:normal;opacity:.75}
.rodsvg .rp,.rodsvg .rd{stroke:var(--soot-2);stroke-width:1.3;fill:none}
.rodsvg .rpk{fill:var(--notch)}
.rodleg{display:flex;flex-wrap:wrap;gap:.3rem .8rem;font-size:.75rem;color:var(--soot-2);margin:.2rem 0}
.rodleg i{display:inline-block;width:.7rem;height:.7rem;border-radius:3px;margin-right:.3rem;vertical-align:-1px}
.lyst-in .big .pp{display:none}
.rodfull{width:100vw;margin-left:calc(50% - 50vw);margin-right:0;padding:0;height:78vh;height:78dvh;overflow:auto;touch-action:pan-x pan-y;overscroll-behavior:contain}
.rodfull .rodsvg{max-width:none}
.rodzum{position:sticky;top:.4rem;z-index:3;display:flex;gap:.35rem;justify-content:center;margin:.6rem 0 .3rem}
.rodzum button{font:inherit;font-size:.8rem;color:var(--soot);background:var(--daub-2);border:1px solid var(--rule);border-radius:8px;padding:.35rem .7rem;cursor:pointer;min-width:2.4rem}
.rodzum button[data-z="+"],.rodzum button[data-z="-"]{font-size:1.1rem;padding:.15rem .7rem}
"""

if __name__ == "__main__":
    print(rodovid_html()[:500])
