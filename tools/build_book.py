#!/usr/bin/env python3
"""Збирає всі розділи з chapters/ в одну сторінку docs/index.html для читання з телефона.

  python3 tools/build_book.py
"""
import html, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402  вік (рік додається в березні)
from inventar import rechi_page, derevo_html, data_pory, MISN, LYST, CSS as INV_CSS, JS as INV_JS  # картинки для сторінки «Двір і господарство» (tools/inventar.py)
from poznachky import ochystyty, dlia_chytacha, CSS as MK_CSS, JS as MK_JS, LEGENDA as MK_LEG  # позначки без [дужок] на сайті

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows (cp1251) не друкує →

ROOT = pathlib.Path(__file__).resolve().parent.parent
CH = ROOT / "chapters"
OUT = ROOT / "docs" / "index.html"


# Лічильник відвідин GoatCounter (без cookies; згода користувача 29.12.2026). Код — перша частина адреси
# <код>.goatcounter.com; порожньо — лічильника на сторінці нема. Чужого коду не вписувати.
LICHYLNYK = ""

# Рядок «коротко» під назвою розділу бачить читач: службового (хто що сказав, файли, скрипти) там бути не може.
SLUZHBOVE = re.compile(r"^<!--|^[-*] |\bДен(?:а|ові|ом)?\b|в каналі|через канал|\.(?:py|md|json)\b|\.claude|(?:journal|state|tools|chapters)/|"
                       r"\b[Аа]ркуш|\b[Кк]идо?к|[Рр]озділ \d|Темп\b|[Цц]икл|format|Службове")


def lichylnyk(kod):
    """Розмітка лічильника; кожен розділ — окрема сторінка (на сайті вони перемикаються за #номером)."""
    if not kod:
        return ""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", kod):
        sys.exit(f"LICHYLNYK: «{kod}» — не код GoatCounter")
    return ('<script>window.goatcounter={no_onload:true};'
            'function lich(){const g=window.goatcounter;if(g&&g.count)g.count({path:"/"+(location.hash.slice(1)||"zmist"),title:document.title,event:false})}'
            'addEventListener("hashchange",lich)</script>\n'
            f'<script data-goatcounter="https://{kod}.goatcounter.com/count" async src="https://gc.zgo.at/count.js" onload="lich()"></script>\n')


def roman(n):
    if n == 0:
        return "·"
    out = ""
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                 (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += s
            n -= v
    return out


def inline(t):
    t = html.escape(t, quote=False)
    t = t.replace("^*", '<sup class="nt">&#42;</sup>')  # позначка «див. Де це сьогодні»; &#42; — щоб курсив не склеював зірочки
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t


def md_to_html(md):
    """Мінімальний markdown: #, ##, ### (сцена; ✦ — вузол), *курсив*, **жирний**, абзаци, списки, таблиці |…|, --- як розрив."""
    title, sub, parts, para, items, rows = "", "", [], [], [], []

    def flush():
        if para:
            parts.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if items:
            parts.append('<ul class="notes">' + "".join("<li>" + inline(i) + "</li>" for i in items) + "</ul>")
            items.clear()
        if rows:
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows if not re.fullmatch(r"\|[\s|:-]+\|", r)]
            if not cells:
                rows.clear()
                return
            h = "".join(f"<th>{inline(c)}</th>" for c in cells[0])
            b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in cells[1:])
            parts.append(f'<table class="geo"><tr>{h}</tr>{b}</table>')
            rows.clear()

    for line in md.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|") and len(s) > 1:
            if not rows:
                flush()  # абзац чи список перед таблицею
            rows.append(s)
            continue
        elif rows:
            flush()
        if s.startswith("# ") and not title:
            title = s[2:].strip()
        elif s.startswith("### "):
            flush()
            hd = s[4:].strip()
            parts.append(('<h4 class="key">' if hd.startswith("✦") else "<h4>") + inline(hd) + "</h4>")
        elif s.startswith("## "):
            flush()
            hd = s[3:].strip()
            if hd.startswith("✦"):
                parts.append('<h3 class="key">' + inline(hd) + "</h3>")
            else:
                parts.append("<h3>" + inline(hd) + "</h3>")
        elif s == "---":
            flush()
            parts.append('<hr>')
        elif s.startswith("- "):
            if para:
                parts.append("<p>" + inline(" ".join(para)) + "</p>")
                para.clear()
            items.append(s[2:])
        elif not s:
            flush()
        elif not sub and not parts and not para and s.startswith("*") and s.endswith("*"):
            sub = s.strip("*")
        elif s == "**Де це сьогодні**":
            flush()
            if parts and parts[-1] == "<hr>":
                parts[-1] = '<hr class="notes-hr">'
            parts.append('<h4 class="notes-h">Де це сьогодні <a href="#karty">→ карта</a></h4>')
        else:
            if items:
                flush()
            para.append(s)
    flush()
    return title, sub, "\n".join(parts)


GEO = ROOT / "state" / "heohrafiya.json"


def svg_map(geo, lon0, lon1, lat0, lat1, W, ids=None, modern=True, title="", uid="m"):
    """Карта в дусі епохи: згладжені ріки (Catmull-Rom → Безьє), назви вздовж русла,
    підписи земель, стрілка півночі. ids — які місця підписувати (None = всі)."""
    import math
    cx = math.cos(math.radians((lat0 + lat1) / 2))
    k = W / ((lon1 - lon0) * cx)
    H = (lat1 - lat0) * k

    def xy(lon, lat):
        return ((lon - lon0) * cx * k, (lat1 - lat) * k)

    def smooth(pts, close=False):
        P = [xy(*p) for p in pts]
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

    o = [f'<svg viewBox="0 0 {W} {H:.0f}" class="map" role="img" aria-label="{html.escape(title)}">',
         f'<defs><pattern id="{uid}hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(30)">'
         '<path d="M0,0 v6" class="hatch"/></pattern></defs>',
         f'<rect x="0" y="0" width="{W}" height="{H:.0f}" class="land"/>']
    sea = geo["uzberezhzhya"]
    o.append(f'<path d="{smooth(sea)} L{xy(lon1 + 5, lat0 - 5)[0]:.0f},{xy(lon1 + 5, lat0 - 5)[1]:.0f} '
             f'L{xy(lon1 + 5, sea[0][1])[0]:.0f},{xy(lon1 + 5, sea[0][1])[1]:.0f} Z" class="sea" fill="url(#{uid}hatch)"/>')
    o.append(f'<path d="{smooth(sea)}" class="coast"/>')
    for n in geo.get("napysy", []):
        if uid not in n.get("karty", [uid]):
            continue
        x, y = xy(n["lon"], n["lat"])
        if 0 < x < W and 0 < y < H:
            half = len(n["tekst"]) * (5.5 if n["klas"] == "zemlya" else 4.2)
            x = min(max(x, half + 6), W - half - 6)
            o.append(f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="middle" class="{n["klas"]}">{html.escape(n["tekst"])}</text>')
    for ri, r in enumerate(geo["riky"]):
        d = smooth(r["tochky"])
        rid = f"{uid}r{ri}"
        o.append(f'<path id="{rid}" d="{d}" class="river" style="stroke-width:{r.get("shyryna", 2):.1f}"/>')
        # підпис уздовж русла — лише на найдовшій видимій ділянці, зліва направо
        m = 0.03 * (lon1 - lon0)
        runs, cur = [], []
        for pt in r["tochky"]:
            if lon0 + m < pt[0] < lon1 - m and lat0 + m < pt[1] < lat1 - m:
                cur.append(pt)
            else:
                if cur: runs.append(cur)
                cur = []
        if cur: runs.append(cur)
        def plen(pts):
            P = [xy(*q) for q in pts]
            return sum(math.dist(P[i], P[i + 1]) for i in range(len(P) - 1))
        if runs:
            run = max(runs, key=plen)
            if len(run) >= 2 and plen(run) > len(r["nazva"]) * 7.5:
                if xy(*run[0])[0] > xy(*run[-1])[0]:
                    run = run[::-1]
                lid = f"{rid}l"
                o.append(f'<path id="{lid}" d="{smooth(run)}" fill="none" stroke="none"/>')
                o.append(f'<text class="rname" dy="-4"><textPath href="#{lid}" startOffset="50%" '
                         f'text-anchor="middle">{html.escape(r["nazva"])}</textPath></text>')
    if modern:
        for m in geo["suchasni"]:
            x, y = xy(m["lon"], m["lat"])
            if 0 < x < W and 0 < y < H:
                wl = len(m["nazva"]) * 5.6
                tx, anc = (x - 4, "end") if x + 4 + wl > W - 4 else (x + 4, "start")
                ty = y + 10 if y + 12 < H else y - 4
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.8" class="mod"/>'
                         f'<text x="{tx:.0f}" y="{ty:.0f}" text-anchor="{anc}" class="mname">{html.escape(m["nazva"])}</text>')
    for p in geo["mistsya"]:
        if (ids is not None and p["id"] not in ids) or p.get("tilky_tablytsya"):
            continue
        x, y = xy(p["lon"], p["lat"])
        if not (0 < x < W and 0 < y < H):
            continue
        cls = "sim" if p["typ"] == "sim" else "ist"
        mark = "≈ " if p["dovir"] == "ПРИПУЩЕННЯ" else ""
        if cls == "sim":
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" class="psim"/><circle cx="{x:.1f}" cy="{y:.1f}" r="1.6" class="psim-c"/>')
        else:
            o.append(f'<rect x="{x-4:.1f}" y="{y-4:.1f}" width="8" height="8" transform="rotate(45 {x:.1f} {y:.1f})" class="pist"/>')
        pos = p.get("pos", "r")
        lab = p.get("kor", p["nazva"])
        wl = (len(lab) + len(mark)) * 7.0
        if pos == "r" and x + 8 + wl > W - 4: pos = "l"
        if pos == "l" and x - 8 - wl < 4: pos = "r"
        tx, ty, anc = {"l": (x - 8, y - 6, "end"), "b": (x, y + 18, "middle"), "t": (x, y - 10, "middle")}.get(pos, (x + 8, y - 6, "start"))
        o.append(f'<text x="{tx:.0f}" y="{ty:.0f}" text-anchor="{anc}" class="{cls}n">{mark}{html.escape(p.get("kor", p["nazva"]))}</text>')
    km = 10 if (lon1 - lon0) < 2 else (50 if (lon1 - lon0) < 6 else 200)
    dx = km / (111.32 * cx) * cx * k
    o.append(f'<g class="scale"><path d="M14,24 h{dx:.1f} M14,20 v8 M{14+dx:.1f},20 v8"/><text x="14" y="15">{km} км</text></g>')
    o.append(f'<g class="north" transform="translate({W-22},{30})"><path d="M0,-14 L6,6 L0,2 L-6,6 Z"/><text y="18" text-anchor="middle">Пн</text></g>')
    o.append(f'<rect x="2" y="2" width="{W-4}" height="{H-4:.0f}" class="frame"/>')
    o.append("</svg>")
    return "".join(o)


def map_page():
    """Точні карти (колись окрема сторінка «Карта» #mapa) — з 14.12.2026 у «Картах» сторінки двору."""
    if not GEO.exists():
        return ""
    geo = json.loads(GEO.read_text(encoding="utf-8"))
    near = {"kinetspil", "kammist", "synbrid", "boleslav"}
    court = {"dvir", "rashkiv", "kambalka", "brid", "vitimer", "yevtodiya"}
    big = svg_map(geo, 27.6, 31.95, 46.45, 48.75, 420, ids={"selo", "kodyma_per", "dvir", "brid", "tira", "olviya"},
                  title="Побужжя й Подністров'я", uid="a")
    dvir = svg_map(geo, 28.55, 29.85, 47.38, 48.08, 420, ids=court, title="Околиці двору reiks", uid="d")
    home = svg_map(geo, 30.55, 31.2, 47.85, 48.30, 420, ids=near | {"selo"}, title="Околиці села", uid="b")
    over = svg_map(geo, 23.6, 32.0, 43.5, 48.9, 420, modern=False,
                   ids={"selo", "dvir", "tira", "olviya", "noviodun", "dafne", "sukidava", "olt"},
                   title="Шлях до Дунаю", uid="c")
    rows = "".join(
        f'<tr><td>{html.escape(p["nazva"])}</td><td>{html.escape(p["suchasne"])}</td><td>{html.escape(p["dovir"])}</td></tr>'
        for p in geo["mistsya"])
    return (f'<h4>Побужжя й Подністров\'я</h4>{big}'
            '<p class="legend"><span class="ls">●</span> місця симуляції · <span class="li">◆</span> історичні місця · '
            '<span class="lm">•</span> сучасні міста для орієнтиру · «≈» — розміщено нами, точного місця наука не знає</p>'
            f'<h4>Околиці двору reiks (середній Дністер)</h4>{dvir}'
            f'<h4>Околиці села (гирло Синюхи)</h4>{home}'
            f'<h4>Шлях до Дунаю (360–362)</h4>{over}'
            f'<h4 id="dnes">Де це сьогодні</h4><table class="geo"><tr><th>У книзі</th><th>Сьогодні</th><th>Певність</th></tr>{rows}</table>')


def dvir_reiks_html():
    """Двір reiks (де Ансіла служив 362–377): комори, люди, коні, народжені й померлі — з state/mayno.json.
    Стоїть на «Хто є хто» під людьми двору reiks; до 14.12.2026 був унизу сторінки двору."""
    f = ROOT / "state" / "mayno.json"
    if not f.exists():
        return ""
    d = json.loads(f.read_text(encoding="utf-8"))
    r, nd, e = d.get("dvir_reiks", {}), d.get("na_datu", {}), html.escape

    def tab(rows, head=("Що", "Скільки", "Звідки / стан")):
        h = "".join(f"<th>{e(x)}</th>" for x in head)
        b = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in row) + "</tr>" for row in rows)
        return f'<div class="tw"><table class="geo">{"<tr>" + h + "</tr>"}{b}</table></div>'

    vn = [f"<h4>{nazva}</h4>" + tab(r[k]) for k, nazva in (("kory", "Комори"), ("lyudy", "Люди"), ("koni", "Коні")) if r.get(k)]
    if d.get("demohrafiya_dvoru"):
        vn.append("<h4>Народилося й померло при дворі (тріска Ансіли)</h4>" + tab(d["demohrafiya_dvoru"], ("Рік", "Народилося", "Померло", "")))
    if not vn:
        return ""
    dt = nd.get("dvir_reiks", "")
    return (f'<h4 id="reiks">Сам двір reiks{f" <span class=\"age\">{e(dt)}</span>" if dt else ""}</h4>'
            '<details class="tabl"><summary>Розгорнути: комори, люди, коні, народжені й померлі</summary>' + "".join(vn) + "</details>")


def people_page(chapters):
    """«Хто є хто» з state/lyudy.json: групи, вік на рік останнього розділу, хто помер."""
    f = ROOT / "state" / "lyudy.json"
    if not f.exists():
        return ""
    d = json.loads(f.read_text(encoding="utf-8"))
    yrs = [int(c["year"]) for c in chapters if c.get("year")]
    rik = max(yrs) if yrs else 365
    # вік — на ту саму дату, що й двір і дерево (кінець останньої записаної пори), за правилом канону:
    # рік додається в березні (14.12.2026: раніше тут рахувало «на 386 після березня» — на рік більше, ніж на дворі)
    mf = ROOT / "state" / "mayno.json"
    dp = data_pory(json.loads(mf.read_text(encoding="utf-8"))) if mf.exists() else None
    rik, mis = dp if dp else (rik, 9)
    order = ["Родина Ансіли", "Родина брата", "Село над гирлом Синюхи", "Коло Ансіли при дворі",
             "Двір reiks", "Сусіди й історичні особи", "Інші"]
    # родина вже в родовому дереві — тут її не повторюємо (14.12.2026, на слово читача); хто не в дереві (кінь брата) — лишається
    RODYNA = ("Родина Ансіли", "Родина брата", "Далека рідня")
    rf = ROOT / "state" / "rodovid.json"
    u_derevi = {x.get("lyudy") for x in json.loads(rf.read_text(encoding="utf-8")).get("osoby", [])} if rf.exists() else set()
    groups = {g: [] for g in order}
    for p in d.get("lyudy", []) + d.get("bez_viku", []):
        if p.get("grupa") in RODYNA and p["imya"] in u_derevi:
            continue
        hto = p["hto"].replace("**", "")  # зірочки з записів — не для читача
        if p.get("nar") is None:
            # без року народження: якщо сама людина померла («† лют. 372» на початку чи після «;»), показати † і сірим
            m = re.search(r"(?:^|[;,]\s*)†\s*([^;,(]*)", hto)
            rr = re.findall(r"\d{3}(?:–\d{3})?", m.group(1)) if m else []
            vik = ("† " + rr[0]) if rr else ("†" if m else "")
            groups.setdefault(p.get("grupa", "Інші"), []).append((p["imya"], vik, hto, bool(m)))
            continue
        if p["nar"] > rik:
            continue
        if p.get("pom") and p["pom"] <= rik:
            vik = f"† {p['pom']}"
        else:
            vik = ("≈" if p.get("pryblyzno") else "") + str(kalendar.vik(p["nar"], p.get("mis", 1), rik, mis))
        groups.setdefault(p.get("grupa", "Інші"), []).append((p["imya"], vik, hto, bool(p.get("pom") and p["pom"] <= rik)))
    out = [f'<p class="legend">Вік — на кінець {MISN[mis]} {rik} (рік додається в березні), як на сторінці двору й у дереві. † — помер. «≈» — вік приблизний.</p>']
    if u_derevi:
        out.append('<p class="maplink"><a href="#rodovid">Родина Ансіли, родина брата й далека рідня — у родовому дереві: імена, роки, від чого померли →</a></p>')
    for g in order + [k for k in groups if k not in order]:
        rows = groups.get(g) or []
        if not rows:
            continue
        dod = " — поза деревом" if g in RODYNA and u_derevi else ""
        out.append(f"<h3>{html.escape(g + dod)}</h3><ul class=\"who\">")
        for imya, vik, hto, dead in rows:
            out.append(f'<li class="{"dead" if dead else ""}"><b>{html.escape(imya)}</b>'
                       f'{f" <span class=\"age\">{html.escape(vik)}</span>" if vik else ""} — {html.escape(hto)}</li>')
        out.append("</ul>")
        if g == "Двір reiks":
            out.append(dvir_reiks_html())
    return "".join(out)


def opovidach():
    """Поточний оповідач — живий із «оповідач» у state/lyudy.json (без pom)."""
    f = ROOT / "state" / "lyudy.json"
    if not f.exists():
        return ""
    d = json.loads(f.read_text(encoding="utf-8"))
    for p in d.get("lyudy", []):
        if "оповідач" in p.get("hto", "") and not p.get("pom"):
            return p.get("imya", "")
    return ""


# підписи стовпців для рядків-словників (selo.linii, vyroby, dvory, dilianky)
KOL = {"liniia": "Лінія", "stan": "Стан", "potrebuie": "Що треба", "daie": "Що дає", "komu": "Кому", "istoriia": "Історія",
       "vyrib": "Виріб", "sekret": "Секрет", "slava": "Слава 0–4", "kanal": "Канал", "kleimo": "Клеймо", "nasliduvachi": "Наслідувачі",
       "prodano_torik": "Продано торік", "n": "№", "dvir": "Двір", "hto": "Хто", "maiut": "Що мають", "statok": "Статок 1–5",
       "ruky": "Руки", "tiahlo": "Тягло", "khid": "Хід", "rozd": "Розділи", "nazva": "Що", "chastka": "Частка", "zvidky": "Звідки",
       "chyia": "Чия", "mira_seredni": "Мір у середній рік", "torik": "Торік", "mitka": "Примітка", "selo": "Село", "shcho": "Що там",
       "vidkryto": "Дорога", "kopytsi": "Копиць", "syrovarky": "Сироварок", "pomichnytsi": "Помічниць", "piven": "Півень", "husak": "Гусак"}
PRYKHOVANI = {"id", "dzherelo_kydka"}


def hosp_page():
    """«Двір і господарство» (злиття #hosp і #rechi, 13.12.2026): Зараз — картинки (inventar.rechi_page) і таблиці лише
    там, де картинки нема; Як живе двір — лінії, вироби, ціни року, двори села, ділянки; Історія — шлях, рік за роком,
    знос поштучно, двір Гайни, двір reiks, демографія, ціни, міри. Усе з state/mayno.json."""
    f = ROOT / "state" / "mayno.json"
    if not f.exists():
        return ""
    d = json.loads(f.read_text(encoding="utf-8"))
    e = html.escape

    def tab(rows, head=("Що", "Скільки", "Звідки / стан")):
        h = "".join(f"<th>{e(x)}</th>" for x in head)
        b = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in rows)
        return f'<div class="tw"><table class="geo">{"<tr>" + h + "</tr>"}{b}</table></div>'

    def tabd(rows):
        """Таблиця з рядків-словників: стовпці — ключі в порядку появи, без службових."""
        rows = [r for r in rows if isinstance(r, dict)]
        if not rows:
            return ""
        kl = []
        for r in rows:
            for k in r:
                if k not in kl and not k.startswith("_") and k not in PRYKHOVANI:
                    kl.append(k)
        tak = lambda v: "так" if v is True else "ні" if v is False else v
        return tab([[tak(r.get(k, "")) for k in kl] for r in rows], [KOL.get(k, k) for k in kl])

    def pro(x):
        return f'<p class="legend">{e(x["_pro"])}</p>' if isinstance(x, dict) and x.get("_pro") else ""

    nd = d.get("na_datu", {})
    a, s, r = d.get("ansila", {}), d.get("selo", {}), d.get("dvir_reiks", {})
    o = ['<p class="legend">' + MK_LEG + ' Числа змінюються після кожного розділу.</p>']
    # --- 1. Зараз
    o.append(f'<h2 class="rozdil">Зараз <span class="age">{e(nd.get("selo", ""))}</span></h2>')
    o.append(rechi_html())
    # борги: відкриті — наперед, закриті — сірим (розбір «від зерна до кінця», 13.12.2026)
    bh = s.get("borhy") or []
    if bh:
        zakr = lambda r: re.search(r"віддано|сплачено|нічого", str(r[1]))
        o.append("<h3>Борги й обіцянки</h3><ul class=\"borhy\">" + "".join(
            f'<li class="{"zkr" if zakr(r) else "vidkr"}"><b>{e(r[0])}</b> — {e(r[1])}. <span>{e(r[2])}</span></li>'
            for r in sorted(bh, key=lambda r: bool(zakr(r)))) + "</ul>")
    # --- 2. Як живе двір
    o.append('<h2 class="rozdil">Як живе двір</h2>')
    for k, nazva in (("linii", "Лінії доходу"), ("vyroby", "Вироби й слава")):
        x = s.get(k)
        if x: o.append(f"<h3>{nazva}</h3>" + pro(x) + tabd(x.get("riadky", [])))
    tr = d.get("tsiny_roku")
    if tr:
        vsi = [k for k in tr if not k.startswith("_") and k != "bazovi" and isinstance(tr[k], dict)]
        tovary = [k for k in tr.get("bazovi", {}) if not k.startswith("_")]
        roky = [k for k in vsi if any(t_ in tr[k] for t_ in tovary)]
        rows = [[t_, tr["bazovi"].get(t_, "")] + [tr[rk].get(t_, "") for rk in roky] for t_ in tovary]
        o.append("<h3>Ціни року (у мірах зерна)</h3>" + pro(tr) + pro(tr.get("bazovi")) + tab(rows, ["Що", "Добрий рік"] + roky))
        for rk in vsi:
            for kk, nz in (("_pro", "звідки"), ("koef", "ринок"), ("torh", "торг")):
                if tr[rk].get(kk): o.append(f"<p><b>{e(rk)}, {nz}:</b> {e(tr[rk][kk])}</p>")
    dv = s.get("dvory")
    if dv:
        try:
            import selo_plan
            o.append(selo_plan.selo_html(dv))
        except ImportError:
            pass
        # таблиця «Двори села таблицею, для звірки» прибрана 14.12.2026: усе є в картках хат на плані
        if dv.get("kilkist_dzherelo"): o.append(f'<p class="legend">Скільки дворів — звідки: {e(dv["kilkist_dzherelo"])}</p>')
        if dv.get("trisky_zarubky"): o.append(f"<p><b>Тріска:</b> {e(dv['trisky_zarubky'])}</p>")
        for k, nazva in (("movchazni", "Мовчазні двори"), ("znykly", "Зникли")):
            v = dv.get(k)
            if v: o.append(f"<h4>{nazva}</h4>" + (tabd(v) if isinstance(v[0], dict) else "<p>" + e("; ".join(map(str, v))) + "</p>"))
        if dv.get("susidni_sela"): o.append("<h4>Сусідні села</h4>" + tabd(dv["susidni_sela"]))
    dl = s.get("dilianky")
    if dl:
        o.append("<h3>Смуги, луки, город</h3>" + pro(dl))
        for k, nazva in (("smuhy", "Смуги"), ("luky", "Луки"), ("horody", "Городи")):
            if dl.get(k): o.append(f"<h4>{nazva}</h4>" + tabd(dl[k]))
        if dl.get("nevidome"): o.append("<p><b>Невідоме:</b> " + e("; ".join(map(str, dl["nevidome"]))) + "</p>")
    # --- карти (13.12.2026, п. 11): місцевість, двір reiks, шлях Ансіли в масштабі
    try:
        import karty_hud
        # точні карти з колишньої сторінки «Карта» — тут, поки карти не переробили на точні з художніми елементами (14.12.2026)
        o.append('<h2 class="rozdil" id="karty">Карти</h2>' + karty_hud.karty_html()
                 + '<h3 id="tochni">Точні карти — із сучасними назвами</h3><div class="mapwrap">' + map_page() + '</div>')
    except (ImportError, FileNotFoundError):
        pass
    # --- 3. Історія
    o.append('<h2 class="rozdil">Історія</h2>')
    # 14.12.2026, на слово читача («внизу дуже багато тексту»): шлях поточного оповідача — відкрито; решту довгих таблиць
    # історії згорнуто — нічого не прибрано, розгортається одним дотиком.
    def zhorn(pidpys, vnutri):
        return f'<details class="tabl"><summary>{e(pidpys)}</summary>{vnutri}</details>' if vnutri else ""
    for i_sh, sh in enumerate([d.get("shlyakh")] + list(d.get("shlyakh_poperedni") or [])):  # поточний оповідач, тоді попередні
        if not sh:
            continue
        vn = []
        if sh.get("shchabli"): vn.append("<p>" + " → ".join(e(x) for x in sh["shchabli"]) + "</p>")
        if sh.get("shlyakhy"): vn.append("<h4>Шляхи, якими він ішов</h4>" + tab(sh["shlyakhy"], ("Шлях", "Коли", "Що це було", "Певність")))
        if sh.get("istoriia"): vn.append("<h4>Рік за роком</h4>" + tab(sh["istoriia"], ("Рік", "Що сталося", "Певність")))
        for k, nazva in (("nabuto", "Набуто"), ("vtracheno", "Втрачено"), ("paralelno", "Паралельно")):
            if sh.get(k): vn.append(f"<p><b>{nazva}:</b> {e('; '.join(sh[k]))}</p>")
        if i_sh == 0:  # 14.12.2026, на слово читача («не приховано те, що в самому низу»): і в Гайни відкриті лише суть
            # і щаблі, а таблиці шляхів і років — під згорткою
            shch = vn.pop(0) if sh.get("shchabli") else ""
            o.append(f"<h3>Шлях життя — {e(sh.get('khto',''))}</h3><p><b>{e(sh.get('shlyakh',''))}</b>. Зараз: {e(sh.get('shchabel',''))}.</p>"
                     + shch + zhorn("Розгорнути: шляхи, рік за роком, що набуто й втрачено", "".join(vn)))
        else:  # попередній оповідач: «зараз» у нього вже минуле — під згорткою як останній щабель
            o.append(f"<h3>Шлях життя — {e(sh.get('khto',''))}</h3><p><b>{e(sh.get('shlyakh',''))}</b>.</p>"
                     + zhorn("Розгорнути: служба, походи, рік за роком",
                             f"<p>Останній щабель: {e(sh.get('shchabel',''))}.</p>" + "".join(vn)))
    if d.get("rik_za_rokom"):
        rr = d["rik_za_rokom"]
        o.append("<h3>Рік за роком — двір у селі</h3>"
                 + zhorn(f"Розгорнути таблицю: урожай, зерно, худоба й срібло, {rr[0][0]}–{rr[-1][0]}",
                         tab(rr, ("Рік", "Урожай", "Зерно", "Худоба / срібло", "Що сталося"))))
    # прибрано 14.12.2026 (дублі нового, на слово читача): «Зерно — давні записи» (є в «Рік за роком»), «Люди двору — давні
    # примітки» (є в родовому дереві), «Ансіла: посада й плата» (дописано в його шлях), «Знос поштучно» (картки речей і
    # смуги зносу; віз — картка), «Двір Гайни» (картками в «Зараз»), «Худоба — як змінювалось стадо» (згорнуто під стадом).
    # Дані лишились у state/mayno.json — з них рахують рушії.
    # «Двір reiks» перенесено на «Хто є хто», до людей двору reiks (14.12.2026, на слово читача «Перенести»)
    if dvir_reiks_html():
        o.append('<p class="maplink"><a href="#reiks">Двір reiks, де Ансіла служив 362–377: комори, люди, коні — на сторінці «Хто є хто» →</a></p>')
    if d.get("tsiny"):
        o.append("<h3>Ціни</h3>" + zhorn(f"Розгорнути: {len(d['tsiny'])} записаних торгів", tab(d["tsiny"], ("Що", "Скільки", "Коли / звідки"))))
    if d.get("odynytsi"):
        o.append("<h3>Міри</h3>" + zhorn("Розгорнути таблицю: для чого кожна міра й скільки це в кг, літрах, км",
                                          tab(d["odynytsi"], ("Міра", "Для чого", "Як міряли", "Звичною мірою"))
                                          .replace('<table class="geo">', '<table class="geo" data-bezmir="1">', 1)))
    return "".join(o)


def dvir_sub():
    """Підзаголовок сторінки «Двір і господарство»: чий двір і хто розповідає."""
    hto = html.escape(opovidach())
    return "Двір над гирлом Синюхи" + (f" — тепер розповідає {hto}" if hto else "") + ": що є, як живе, що було"


def rechi_html():
    """«Ансіла: речі й двір» — фігура зі слотами й інвентар у картинках, з state/mayno.json."""
    f = ROOT / "state" / "mayno.json"
    if not f.exists():
        return ""
    y = ROOT / "doslidzhennya" / "yadro" / "yadro-dani.json"
    return rechi_page(json.loads(f.read_text(encoding="utf-8")),
                      json.loads(y.read_text(encoding="utf-8")) if y.exists() else None, derevo_okremo=True)


def rodovid_storinka():
    """«Родове дерево» — окрема сторінка #rodovid (14.12.2026, на прохання читача): дерево з tools/rodovid_page.py
    і та сама шторка-картка #lyst, що й на сторінці двору."""
    f = ROOT / "state" / "mayno.json"
    if not f.exists() or not (ROOT / "state" / "rodovid.json").exists():
        return ""
    t = derevo_html(json.loads(f.read_text(encoding="utf-8")))
    t = re.sub(r"^<h3>Родове дерево</h3>", "", t)
    # на всю ширину екрана, збільшення двома пальцями / кнопками — векторне, без втрати якості (14.12.2026)
    kn = ('<div class="rodzum"><button data-z="-">−</button><button data-z="fit">Усе дерево</button>'
          '<button data-z="1">Звичайний розмір</button><button data-z="+">+</button></div>')
    t = t.replace('<div class="rodwrap">', kn + '<div class="rodwrap rodfull">', 1)
    return t + '<p class="maplink"><a href="#dvir">← Двір і господарство</a></p>' + LYST


def build():
    chapters = []
    def num(f):
        m = re.match(r"(\d+)", f.name)
        return (int(m.group(1)) if m else -1, f.name)

    for f in sorted(CH.glob("*.md"), key=num):
        m = re.match(r"(\d+)", f.name)
        if not m:
            continue
        n = int(m.group(1))
        title, sub, body = md_to_html(f.read_text(encoding="utf-8"))
        title = re.sub(r"^Розділ\s+\d+\.\s*", "", title)
        _r = re.findall(r"\b(3\d\d|4\d\d|[5-9]\d\d|1\d\d\d|20\d\d)\b", sub)
        yr = re.match(r".*", _r[-1]) if _r else None  # рік розділу — останній у підписі («жовтень 381 — вересень 382» → 382)
        kor = ""
        jf = ROOT / "journal" / f"{n}.md"
        if jf.exists():
            m2 = re.search(r"## Коротко\s*\n(.+)", jf.read_text(encoding="utf-8"))
            kor = m2.group(1).strip() if m2 else ""
            sl = SLUZHBOVE.search(kor)
            if sl:
                sys.exit(f"journal/{n}.md «Коротко»: перший рядок іде читачеві на сайт, а в ньому службове «{sl.group(0)}» — "
                         "напиши суть розділу одним-двома реченнями, службове — нижче")
        # Хід = частина: пора («## Осінь 383», «## Зима 384/85 — грудень»); розділ без пір (старі, вузли) — 1 хід
        _md = f.read_text(encoding="utf-8")
        hody = len(re.findall(r"^## (?:Осінь|Зима|Весна|Літо)\b", _md, re.M)) or 1
        chapters.append({"n": n, "num": roman(n), "title": title, "sub": sub, "kor": kor, "hody": hody,
                         "year": (yr.group(0) if yr and n > 0 else ""), "body": body,
                         "words": len(re.sub(r"<[^>]+>", " ", body).split())})
        c = chapters[-1]
        for k in ("title", "sub", "kor", "body"):
            c[k] = ochystyty(c[k])
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:  # LF і на Windows, щоб git не бачив змін
        f.write(TEMPLATE.replace("__DATA__", json.dumps(chapters, ensure_ascii=False))
                .replace("__MAP__", '""')  # окремої сторінки «Карта» нема з 14.12.2026 — карти на сторінці двору
                .replace("__PEOPLE__", json.dumps(ochystyty(people_page(chapters)), ensure_ascii=False))
                .replace("__HOSP__", json.dumps(ochystyty(dlia_chytacha(hosp_page())), ensure_ascii=False))
                .replace("__ROD__", json.dumps(ochystyty(rodovid_storinka()), ensure_ascii=False))
                .replace("__DVIR_SUB__", json.dumps(ochystyty(dlia_chytacha(dvir_sub())), ensure_ascii=False))
                .replace("/*__INV_CSS__*/", INV_CSS + MK_CSS).replace("/*__INV_JS__*/", INV_JS + MK_JS)
                .replace("<!--__LICH__-->\n", lichylnyk(LICHYLNYK)))
    print(f"Книга зібрана: {len(chapters)} розділів → {OUT.relative_to(ROOT)}")


TEMPLATE = r"""<!doctype html>
<html lang="uk" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Ансіла</title>
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Ансіла">
<meta name="theme-color" content="#1E2022">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&family=Noto+Sans+Gothic&display=swap" rel="stylesheet">
<style>
:root{
  --daub:#D9D6CC;      /* глиняна обмазка, побілена */
  --daub-2:#CFCBBF;
  --soot:#26241F;      /* сажа з печі */
  --soot-2:#5B574D;
  --river:#3D5C56;     /* вода Бугу під кручею */
  --notch:#8E6F28;     /* свіжа насічка на дереві */
  --rule:#B8B3A5;
  color-scheme:light;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --daub:#1E2022;      /* сірий лощений посуд */
  --daub-2:#26292B;
  --soot:#D6D1C4;
  --soot-2:#9A958A;
  --river:#8FB0A6;
  --notch:#C7A65A;
  --rule:#3A3D3F;
  color-scheme:dark;
}}
:root[data-theme="dark"]{--daub:#1E2022;--daub-2:#26292B;--soot:#D6D1C4;--soot-2:#9A958A;--river:#8FB0A6;--notch:#C7A65A;--rule:#3A3D3F;color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--daub);color:var(--soot);
  font-family:"Literata",Georgia,serif;font-optical-sizing:auto;
  font-size:1.125rem;line-height:1.68}
.wrap{max-width:36rem;margin:0 auto;padding:2.5rem 1rem 5rem}
a{color:var(--river)}
a:focus-visible,button:focus-visible{outline:2px solid var(--notch);outline-offset:3px}

/* Обкладинка */
.mast{margin:1.5rem 0 3rem}
.goth{font-family:"Noto Sans Gothic",serif;font-size:clamp(2.6rem,13vw,4.2rem);
  line-height:1;color:var(--river);letter-spacing:.04em;margin:0}
.mast h1{font-size:1.05rem;font-weight:600;margin:.9rem 0 .2rem;letter-spacing:.01em}
.mast p{margin:0;color:var(--soot-2);font-size:.95rem;line-height:1.5}

/* Зміст */
.year{margin:2.2rem 0 .4rem;font-size:.9rem;color:var(--notch);font-weight:600;
  border-bottom:1px solid var(--rule);padding-bottom:.3rem}
.toc{list-style:none;margin:0;padding:0}
.go{display:flex;flex-direction:column;gap:.5rem;margin:1.4rem 0 .4rem}
.go .btn{display:block;padding:.8rem 1rem;border:1px solid var(--notch);border-radius:8px;color:var(--notch);text-decoration:none;font-weight:600}
.go .btn.ghost{border-color:var(--rule);color:var(--soot-2);font-weight:400}
.roky{display:flex;flex-wrap:wrap;gap:.4rem}
details.rik{flex:0 0 auto}
details.rik[open]{flex:1 1 100%;order:0}
details.rik summary{list-style:none;cursor:pointer;padding:.35rem .6rem;border:1px solid var(--rule);border-radius:6px;font-size:.9rem;color:var(--soot)}
details.rik summary::-webkit-details-marker{display:none}
details.rik summary span{color:var(--soot-2);font-size:.75rem;margin-left:.35rem}
details.rik[open] summary{border-color:var(--notch);color:var(--notch)}
.toc a{display:grid;grid-template-columns:4.6rem 1fr;gap:.6rem;padding:.55rem 0;
  text-decoration:none;color:var(--soot);border-bottom:1px solid transparent}
.toc .n{color:var(--river);font-size:.88rem;letter-spacing:.06em;padding-top:.12rem}
.toc .t{line-height:1.35}
.toc .s{display:block;color:var(--soot-2);font-size:.85rem;margin-top:.1rem}
.toc a.last .t::after{content:" — тут зупинився";color:var(--notch);font-size:.8rem}

/* Розділ */
.head{margin:1rem 0 2.2rem}
.big{font-size:clamp(3rem,16vw,5rem);line-height:.9;color:var(--river);
  letter-spacing:.06em;font-weight:400;margin:0}
.head h2{font-size:1.55rem;line-height:1.25;font-weight:600;margin:.8rem 0 .4rem}
.head .sub{color:var(--soot-2);font-style:italic;font-size:1rem;margin:0}
article h3{font-size:1rem;font-weight:600;color:var(--notch);margin:2.4rem 0 .6rem}
article p{margin:0 0 1em;hyphens:auto;-webkit-hyphens:auto}
article p + p{text-indent:1.4em;margin-top:-.4em}
article h3 + p, article hr + p{text-indent:0}
hr{border:0;text-align:center;margin:2rem 0}
hr::before{content:"⁞  ⁞  ⁞";color:var(--notch)}

.nav{display:flex;justify-content:space-between;gap:1rem;margin-top:3.5rem;
  padding-top:1.2rem;border-top:1px solid var(--rule);font-size:.95rem}
.nav a{text-decoration:none;max-width:48%}
.nav .r{text-align:right;margin-left:auto}
.top{display:inline-block;margin-bottom:1rem;font-size:.9rem;text-decoration:none}
.empty{color:var(--soot-2)}
@media (prefers-reduced-motion:no-preference){
  .big{animation:carve .6s ease-out both}
  @keyframes carve{from{opacity:0;letter-spacing:.3em}to{opacity:1;letter-spacing:.06em}}
}
.toc .k{display:block;color:var(--soot-2);font-size:.82rem;margin-top:.15rem;line-height:1.4}
p.kor{color:var(--soot-2);font-size:.92rem;margin:.6rem 0 0;line-height:1.5;border-left:2px solid var(--notch);padding-left:.6rem}
ul.who{list-style:none;padding:0;margin:.4rem 0 1.4rem}
ul.who li{padding:.35rem 0;border-bottom:1px solid var(--rule);font-size:.92rem;line-height:1.45}
ul.who li b{color:var(--soot)} ul.who .age,h3 .age{color:var(--notch);font-size:.85rem;font-weight:400}
ul.who li.dead{opacity:.6}
article h4{font-size:1rem;margin:1.8rem 0 .5rem;color:var(--soot)}
article h4.key{font-size:1.05rem;border-top:1px solid var(--notch);padding-top:.8rem;margin-top:2.4rem}
article h3.key{color:var(--soot);font-size:1.12rem;border-top:1px solid var(--notch);padding-top:.9rem;margin-top:2.8rem}
sup.nt{color:var(--notch);font-size:.75em;margin-left:1px}
hr.notes-hr{border:0;border-top:1px solid var(--rule);margin:2.4rem 0 1rem}
hr.notes-hr::before{content:none}
h4.notes-h{font-size:.95rem;color:var(--notch);margin:0 0 .4rem;font-weight:600}
h4.notes-h a{color:var(--river);font-weight:400;font-size:.85rem;text-decoration:none;margin-left:.4rem}
ul.notes{font-size:.9rem;color:var(--soot-2);padding-left:1.1rem;line-height:1.5}
ul.notes li{margin:.3rem 0}
.maplink{margin:1.4rem 0 0}
.maplink a{color:var(--notch);text-decoration:none;border-bottom:1px solid var(--rule)}
svg.map{width:100%;height:auto;display:block;margin:.6rem 0;border-radius:6px;background:var(--daub-2)}
svg.map .land{fill:var(--daub-2)}
svg.map .frame{fill:none;stroke:var(--notch);stroke-width:1;opacity:.55}
svg.map .hatch{stroke:var(--river);stroke-width:1;opacity:.35}
svg.map .coast{fill:none;stroke:var(--river);stroke-width:1.4;opacity:.8}
svg.map .river{fill:none;stroke:var(--river);stroke-linecap:round;stroke-linejoin:round;opacity:.9}
svg.map text{font-family:inherit}
svg.map .rname{fill:var(--river);font-size:11.5px;font-style:italic;letter-spacing:.04em}
svg.map .zemlya{fill:var(--soot-2);font-size:13px;letter-spacing:.42em;opacity:.55}
svg.map .more{fill:var(--river);font-size:13px;font-style:italic;letter-spacing:.12em;opacity:.85}
svg.map .mod{fill:var(--soot-2)}
svg.map .mname{fill:var(--soot-2);font-size:10.5px}
svg.map .psim{fill:none;stroke:var(--notch);stroke-width:2}
svg.map .psim-c{fill:var(--notch)}
svg.map .pist{fill:var(--river);stroke:var(--daub);stroke-width:1}
svg.map .simn{fill:var(--soot);font-size:13px;font-weight:600;paint-order:stroke;stroke:var(--daub-2);stroke-width:3.5px}
svg.map .istn{fill:var(--river);font-size:12px;font-weight:600;paint-order:stroke;stroke:var(--daub-2);stroke-width:3.5px}
svg.map .scale path{stroke:var(--soot);stroke-width:1.5;fill:none}
svg.map .scale text,svg.map .north text{fill:var(--soot-2);font-size:10px}
svg.map .north path{fill:var(--notch)}
.legend{font-size:.85rem;color:var(--soot-2)}
.legend .ls{color:var(--notch)} .legend .li{color:var(--river)}
table.geo{width:100%;border-collapse:collapse;font-size:.85rem;margin:.6rem 0 2rem}
table.geo th,table.geo td{text-align:left;padding:.35rem .4rem;border-bottom:1px solid var(--rule);vertical-align:top}
table.geo th{color:var(--notch);font-weight:600}
.mapwrap{overflow-x:hidden}
.tw{overflow-x:auto;max-width:100%}
h2.rozdil{font-size:1.25rem;font-weight:600;margin:2.6rem 0 .4rem;padding-top:.6rem;border-top:2px solid var(--notch)}
/*__INV_CSS__*/
</style>
</head>
<body>
<div class="wrap" id="app"></div>
<script>
const CH = __DATA__;
const MAP = __MAP__;
const PEOPLE = __PEOPLE__;
const HOSP = __HOSP__;
const ROD = __ROD__;
const DVIR_SUB = __DVIR_SUB__;
const app = document.getElementById("app");
const store = {
  get(){try{return localStorage.getItem("ansila-last")}catch(e){return null}},
  set(v){try{localStorage.setItem("ansila-last", v)}catch(e){}}
};

function toc(){
  const last = store.get();
  let h = `<header class="mast"><p class="goth" aria-label="Ансіла, готським письмом">𐌰𐌽𐍃𐌹𐌻𐌰</p>
    <h1>Ансіла і ті, хто після нього</h1>
    <p>Життя одного роду від гирла Синюхи, з 355 року. Так він уперше написав своє ім'я — знаками, яких його навчили в зимовому стані над Дунаєм.</p></header>`;
  if(!CH.length){ return app.innerHTML = h + `<p class="empty">Розділів ще нема. У Claude Code напиши /dali.</p>`; }
  const li = c => `<li><a href="#${c.n}" class="${String(c.n)===last?'last':''}"><span class="n">${c.n ? c.num : ""}</span>
      <span class="t">${c.title}<span class="s">${c.sub.split('.')[0]}</span>${c.kor?`<span class="k">${c.kor}</span>`:""}</span></a></li>`;
  const newest = CH[CH.length-1];
  const lastC = CH.find(c=>String(c.n)===last);
  // 1. Читати далі — без гортання
  h += `<div class="go">`;
  if(lastC && lastC !== newest){ const nx = CH[CH.indexOf(lastC)+1]; h += `<a class="btn" href="#${nx.n}">▶ Читати далі: ${nx.title}</a>`; }
  h += `<a class="btn${lastC && lastC!==newest ? ' ghost' : ''}" href="#${newest.n}">Найновіший: ${newest.title}</a></div>`;
  // 2. Останні розділи
  h += `<div class="year">Останні розділи</div><ol class="toc">` + CH.slice(-5).reverse().map(li).join("") + `</ol>`;
  // 3. Усі роки — згорнуті; розкривається лише потрібний
  const roky = [];
  CH.forEach(c=>{ const y = c.year || "Передмова"; let g = roky.find(x=>x.y===y); if(!g){ g={y,ch:[]}; roky.push(g); } g.ch.push(c); });
  h += `<div class="year">Усі роки — натисни рік</div><div class="roky">`;
  roky.forEach(g=>{
    h += `<details class="rik"><summary>${g.y}<span title="ходів · тис. слів">${g.ch.reduce((a,c)=>a+(c.hody||1),0)}${/^\d/.test(g.y)?` · ${(g.ch.reduce((a,c)=>a+(c.words||0),0)/1000).toFixed(1)}т`:''}</span></summary><ol class="toc">${g.ch.map(li).join("")}</ol></details>`;
  });
  h += `</div>`;
  h += `<div class="year">Довідка</div>`;
  if(PEOPLE) h += `<p class="maplink"><a href="#lyudy">Хто є хто: родина, село, двір →</a></p>`;
  if(HOSP) h += `<p class="maplink"><a href="#dvir">Двір і господарство: що є, як живе, що було →</a></p>`;
  if(ROD) h += `<p class="maplink"><a href="#rodovid">Родове дерево: рід Ансіли й люди двору →</a></p>`;
  app.innerHTML = h;
}

function chapter(n){
  const i = CH.findIndex(c=>c.n===n);
  if(i<0) return toc();
  const c = CH[i], p = CH[i-1], nx = CH[i+1];
  store.set(String(n));
  app.innerHTML = `<a class="top" href="#">Зміст</a>
    <header class="head">${c.n ? `<p class="big" aria-hidden="true">${c.num}</p>` : ""}
    <h2>${c.title}</h2><p class="sub">${c.sub}</p>${c.kor?`<p class="kor">${c.kor}</p>`:""}</header>
    <article>${c.body}</article>
    <nav class="nav">${p?`<a href="#${p.n}">‹ ${p.title}</a>`:"<span></span>"}
    ${nx?`<a class="r" href="#${nx.n}">${nx.title} ›</a>`:`<a class="r" href="#">Зміст</a>`}</nav>`;
  window.scrollTo(0,0);
}

function mapa(){
  app.innerHTML = `<a class="top" href="#">Зміст</a><header class="head"><h2>Карта</h2><p class="sub">Землі Ансіли, IV століття — із сучасними назвами</p></header><article class="mapwrap">${MAP}</article>`;
  window.scrollTo(0,0);
}

function lyudy(){
  app.innerHTML = `<a class="top" href="#">Зміст</a><header class="head"><h2>Хто є хто</h2><p class="sub">Люди книги — родина, село, двір reiks</p></header><article>${PEOPLE}</article>`;
  window.scrollTo(0,0);
}

function dvir(){
  app.innerHTML = `<a class="top" href="#">Зміст</a><header class="head"><h2>Двір і господарство</h2><p class="sub">${DVIR_SUB}</p></header><article>${HOSP}</article>`;
  window.scrollTo(0,0);
}

function rodovid(){
  app.innerHTML = `<a class="top" href="#">Зміст</a><header class="head"><h2>Родове дерево</h2><p class="sub">Рід Ансіли від його батьків до онуків і люди двору: імена, роки, від чого померли</p></header><article>${ROD}</article>`;
  window.scrollTo(0,0);
  rodZum();
}

// Дерево як картинка: два пальці (або Ctrl+коліщатко) — ближче/далі, один палець — гортати.
// Міняємо розмір самого SVG, а не розтягуємо знімок, тож при збільшенні все чітке.
function rodZum(){
  const w = document.querySelector('.rodfull'); if(!w) return;
  const s = w.querySelector('svg.rodsvg'); if(!s) return;
  const W0 = +s.getAttribute('width'), H0 = +s.getAttribute('height');
  const kfit = () => Math.min(w.clientWidth / W0, w.clientHeight / H0);
  let k = 1;
  const set = (nk, cx, cy) => {
    nk = Math.max(Math.min(kfit(), 1) * .9, Math.min(4, nk));
    if(cx === undefined){ cx = w.clientWidth / 2; cy = w.clientHeight / 2; }
    const px = (w.scrollLeft + cx) / k, py = (w.scrollTop + cy) / k;
    k = nk;
    s.style.width = (W0 * k) + 'px'; s.style.height = (H0 * k) + 'px';
    w.scrollLeft = px * k - cx; w.scrollTop = py * k - cy;
  };
  set(Math.min(1, Math.max(kfit(), w.clientWidth / W0)));  // спершу — на всю ширину екрана
  let d0 = 0, k0 = 1;
  const dist = t => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
  const mid = t => { const r = w.getBoundingClientRect(); return [(t[0].clientX + t[1].clientX) / 2 - r.left, (t[0].clientY + t[1].clientY) / 2 - r.top]; };
  w.addEventListener('touchstart', ev => { if(ev.touches.length === 2){ d0 = dist(ev.touches); k0 = k; } }, {passive:true});
  w.addEventListener('touchmove', ev => {
    if(ev.touches.length === 2 && d0){ ev.preventDefault(); const m = mid(ev.touches); set(k0 * dist(ev.touches) / d0, m[0], m[1]); }
  }, {passive:false});
  w.addEventListener('touchend', ev => { if(ev.touches.length < 2) d0 = 0; });
  w.addEventListener('wheel', ev => {
    if(!ev.ctrlKey) return; ev.preventDefault();
    const r = w.getBoundingClientRect(); set(k * Math.exp(-ev.deltaY / 200), ev.clientX - r.left, ev.clientY - r.top);
  }, {passive:false});
  ['gesturestart','gesturechange'].forEach(t => w.addEventListener(t, ev => ev.preventDefault()));  // iOS: не збільшувати всю сторінку
  document.querySelectorAll('.rodzum button').forEach(b => b.onclick = () => {
    const z = b.dataset.z; set(z === '+' ? k * 1.4 : z === '-' ? k / 1.4 : z === 'fit' ? kfit() : 1);
  });
}

function route(){
  if(location.hash === "#rodovid") return ROD ? rodovid() : dvir();
  if(["#dvir","#hosp","#rechi"].includes(location.hash)) return dvir();  // старі посилання #hosp і #rechi ведуть сюди
  if(location.hash === "#lyudy") return lyudy();
  if(location.hash === "#reiks"){ lyudy(); const k = document.getElementById("reiks"); if(k) k.scrollIntoView(); return; }  // двір reiks — на «Хто є хто»
  if(["#mapa","#karty"].includes(location.hash)){ dvir(); const k = document.getElementById("karty"); if(k) k.scrollIntoView(); return; }  // окремої «Карти» нема — карти на сторінці двору
  const n = parseInt(location.hash.slice(1),10);
  isNaN(n) ? toc() : chapter(n);
}
/*__INV_JS__*/
addEventListener("hashchange", route);
route();
</script>
<!--__LICH__-->
</body>
</html>
"""

if __name__ == "__main__":
    build()
