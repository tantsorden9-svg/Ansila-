#!/usr/bin/env python3
"""Збирає гру-симулятор docs/gra.html з файлів стану й джерел у tools/gra/.

  python3 tools/build_gra.py

Усі числа й таблиці беруться з state/ і з таблиць нинішніх скриптів (rik.py, hospodarstvo.py, svit.py),
щоб гра й книга жили на тих самих даних. Сторінка — один файл без зовнішніх бібліотек (працює офлайн).
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
SRC = TOOLS / "gra"
OUT = ROOT / "docs" / "gra.html"
sys.path.insert(0, str(TOOLS))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import hospodarstvo, rik, svit  # noqa: E402  таблиці кидків
import budova  # noqa: E402  будівлі двору
import build_book  # noqa: E402  карта


# Таблиця подій двору — лише для гри (docs/gra.html); з аркуша року прибрано 14.12.2026: двір хворіє кидком пори (tools/zdorovya.py).
DVIR = [("здоровий рік", 55), ("хворіє легко (кашель, живіт, зуб, нарив) — тиждень-два", 25), ("травма (поріз, падіння, опік, удар худоби) — місяць", 9), ("тяжка хвороба — місяць, непевно", 6), ("старіє помітно (зір, коліна, спина, зуби)", 5)]

def j(p):
    return json.loads((ROOT / "state" / p).read_text(encoding="utf-8"))


def chyslo(s):
    m = re.search(r"\d+(?:[.,]\d+)?", str(s))
    return float(m.group(0).replace(",", ".")) if m else 0


# ── Стать і родинні зв'язки (з канону; у lyudy.json цього нема) ──
STAT = {"Ансіла": "ч", "Свануільда": "ж", "Гайна": "ч", "Райла": "ж", "Сваніла": "ж", "Ода": "ж", "Тела": "ч",
        "Мерила": "ч", "Ґайса": "ж", "Дагамунд": "ч", "Гундіс": "ч", "Ауділа (небога)": "ж", "Райдіс": "ч",
        "Гунтарік": "ч", "Сунья": "ч", "Удова reiksа": "ж", "Аудуїн": "ч", "Ґайнарік": "ч", "Старша кухарка": "ж",
        "Баба-лікувальниця": "ж", "Конюх": "ч", "Вітімер": "ч", "Ратіла": "ч", "Райла-повитуха": "ж", "Гайдила": "ж", "Алла (мати Свануільди)": "ж",
        "Амага (мати Ансіли)": "ж", "Маміка (сестра Ансіли)": "ж", "Раґнільда (сестра Гайдили)": "ж", "Таргіла (брат Ансіли)": "ч", "Гаата (сестра Свануільди)": "ж"}
BATKY = {"Гайна": ["Ансіла", "Свануільда"], "Райла": ["Ансіла", "Свануільда"], "Сваніла": ["Ансіла", "Свануільда"],
         "Тела": ["Райла"], "Гундіс": ["Дагамунд"], "Ауділа (небога)": ["Дагамунд"], "Райдіс": ["Дагамунд"]}
PODRUZHZHIA = {"Ансіла": "Свануільда", "Свануільда": "Ансіла"}
DE = {"Сваніла": "Синюхин Брід", "Тела": "Кінецьпіль", "Ауділа (небога)": "Синюхин Брід", "Ґайса": "Кам'яний Міст",
      "Райдіс": "двір reiks"}
GRUPA_DE = {"Родина Ансіли": "село", "Родина брата": "село", "Село над гирлом Синюхи": "село",
            "Двір reiks": "двір reiks", "Коло Ансіли при дворі": "двір reiks", "Сусіди й історичні особи": "далеко"}


def lyudy_start(rik_):
    d = j("lyudy.json")
    out = []
    for p in d["lyudy"]:
        imya = p["imya"]
        out.append({"id": imya, "imya": imya, "nar": p["nar"], "mis": p.get("mis", 1), "pryblyzno": bool(p.get("pryblyzno")),
                    "pom": p.get("pom"), "grupa": p.get("grupa", "Інші"), "hto": p.get("hto", ""),
                    "stat": STAT.get(imya) or ("ж" if re.match(r"(Дочка|Жінка|Мати|Удова|Вдова)", imya) or re.search(r"\((?:[^)]*\b)?(жінка|мати|дочка|сестра)\b", imya) else "ч"), "batky": BATKY.get(imya, []), "podruzhzhia": PODRUZHZHIA.get(imya),
                    "de": DE.get(imya, GRUPA_DE.get(p.get("grupa"), "далеко")), "zdorovia": 7})
    bez = []
    for p in d.get("bez_viku", []):
        im = p["imya"]
        zh = im == "Гайдила" or re.match(r"(Жінка|Мати|Невістка|Дочка|Вдова|Удова|Невільна жінка|Мерилина дочка)", im) or re.search(r"\((?:[^)]*\b)?(жінка|мати|дочка|сестра)\b", im)
        ne_osoba = im == "Білолобий" or im.startswith(("Двоє", "Гревтунги"))  # кінь і гурти людей — не «живий світ» однієї людини
        bez.append({"imya": im, "hto": p.get("hto", ""), "grupa": p.get("grupa", "Інші"), "mertvyi": "†" in p.get("hto", ""),
                    "stat": "ж" if zh else "ч", "ne_osoba": ne_osoba})
    return out, bez


def dvir_start(m):
    s = m["selo"]
    hud = {r[0]: chyslo(r[1]) for r in s["hudoba"]}
    rechi = {r[0]: r[1] for r in s["rechi"]}
    sriblo = int(chyslo(next(r[1] for r in s["rechi"] if r[0].startswith("срібло"))))
    return {
        "zerno": 0.0,  # [МОДЕЛЬ] запас зерна до звозу 382 — у стані не записано; беремо 0 (з'їдено до нового)
        "zerno_pryp": "запас до звозу 382 у стані не записано — прийнято 0 [МОДЕЛЬ]",
        "korovy": int(hud.get("корови", 0)), "voly": int(hud.get("воли", 0)), "molodniak": int(hud.get("молодняк ВРХ", 0)),
        "vivci": int(hud.get("вівці", 0)), "kury": int(hud.get("кури", 0)), "husy": int(hud.get("гуси", 0)),
        "sobaka": int(hud.get("собака", 0)), "kit": int(hud.get("кіт", 0)),
        "syr": 5, "syr_pryp": "сир — 5 головок за записом осені 380; новіших записів нема [МОДЕЛЬ]",
        "sriblo": sriblo, "sil": 1, "borhy": [], "verші": 5,
        "rechi": [[r[0], r[1], r[2] if len(r) > 2 else ""] for r in s["rechi"]],
        "budivli": budova.budivli_riadky(m),  # єдине місце будівель — rozbudova.budivli
        "zemlia": [[r[0], r[1], r[2] if len(r) > 2 else ""] for r in s["zemlya"]],
    }


def hayna_start(m):
    dh = m.get("dvir_hayny", {})
    mp = {r[0]: chyslo(r[1]) for r in dh.get("maino", [])}
    return {"korovy": int(mp.get("корова", 0)) + int(mp.get("корова ряба", 0)), "molodniak": int(mp.get("телиця ряба", 0)), "vivci": int(mp.get("вівці", 0)),
            "kury": int(mp.get("кури", 0)), "opys": dh.get("de", "")}


def litopys_start():
    """Прожиті роки 355–382: етапи двору з канону (355–364) + «Коротко» з журналів (365–382)."""
    out = []
    t = (ROOT / "state" / "kanon.md").read_text(encoding="utf-8")
    sec = t.split("## ЕТАПИ ДВОРУ", 1)[1].split("\n## ", 1)[0]
    for line in sec.splitlines():
        m_ = re.match(r"\|\s*\**([^|]*?)\**\s*\|\s*(.+?)\s*\|", line)
        if not m_ or m_.group(1) in ("Коли", "---"):
            continue
        y = re.search(r"3\d\d", m_.group(1))
        if y and int(y.group(0)) <= 364:
            out.append({"rik": int(y.group(0)), "koly": m_.group(1).strip("* "), "shcho": re.sub(r"\*\*", "", m_.group(2)), "dzherelo": "kanon.md"})
    for f in sorted((ROOT / "journal").glob("[0-9][0-9][0-9].md")):
        tx = f.read_text(encoding="utf-8")
        title = tx.splitlines()[0]
        ys = [int(x) for x in re.findall(r"\b(3[6-9]\d)\b", title)]
        kor = re.search(r"## Коротко\s*\n(.+)", tx)
        if not ys:
            continue
        out.append({"rik": max(ys), "koly": re.sub(r"^# Цикл \d+ — ", "", title).split(" (")[0],
                    "shcho": kor.group(1).strip() if kor else "", "dzherelo": f"journal/{f.name}", "rozdil": int(f.stem)})
    out.sort(key=lambda x: (x["rik"], x.get("rozdil", 0)))
    return out


ARCH = {  # картки «Що з цього знайдуть у землі» — лише засвідчене у файлах стану (певність — звідти)
    "pokladennia": ["Покладення головою на північ, з посудом і гребенем, без зброї — так ховали в черняхівських могильниках; один із найкраще вивчених — Войтенки 1 на Харківщині (поселення й могильник сер. III – поч. V ст., експедиція ХНУ ім. Каразіна з 2004 р.).", "висока", "state/istoriya.md (Звірка з Вікіпедією; Доповнення 01.12.2026)"],
    "spalennia": ["Спалення поруч із покладеннями — черняхівські могильники біритуальні: попіл у горщику або в ямці, той самий посуд і гребені.", "висока", "state/istoriya.md (2.1)"],
    "pology": ["Жінка, покладена з дитиною на руці, з парою фібул на плечах, гребенем і пряслицем — відомий тип черняхівського поховання.", "висока щодо типу", "state/istoriya.md (Звірка з Вікіпедією, п. 7)"],
    "yama": ["Зернові ями, обмазані глиною й обпалені, — звичайна знахідка на черняхівських поселеннях; у ямах знаходять обвуглене зерно пшениці, ячменю, жита, проса (Комарів, Велика Бугаївка).", "висока; відсотки зерна — середня", "state/istoriya.md (Звірка з Вікіпедією, п. 1)"],
    "huny": ["Тримлисті залізні наконечники стріл і кістяні накладки складних луків — найвиразніші гунські знахідки в степах між Доном і Дунаєм.", "висока щодо типів", "chapters/246, state/istoriya.md"],
    "sriblo": ["Римські денарії, стерті від обігу, сховані в горщику під стовпом, — скарби, які досі знаходять у Побужжі й Подністров'ї.", "висока", "state/pobut.md §11"],
    "zhertva": ["Ями з кістками жертовних тварин на поселеннях і кістки тварин у могилах як напутня їжа — сліди обряду, якого не видно в жодному тексті.", "висока щодо ям; тлумачення — середня", "state/vira.md §3"],
    "oberih": ["Рогові пірамідальні підвіски, підвіски-«булли» з двох половинок (Гопкало 2021), кільцеподібні «з качками» (Магомедов) — обереги черняхівців.", "середня", "state/vira.md §3"],
    "tkannia": ["Глиняні й кістяні пряслиця та тягарці вертикального ткацького верстата — масова знахідка черняхівських поселень.", "висока", "state/pobut.md §6"],
    "posud": ["Сірий лощений посуд, зроблений на гончарному крузі, — найхарактерніша знахідка черняхівських поселень і могильників.", "висока", "state/pobut.md §1"],
    "khata": ["Шматки глиняної обмазки з відбитками лози, глинобитні печі, напівземлянки й наземні каркасні хати — так виглядають черняхівські житла в розкопі.", "висока", "state/istoriya.md (Звірка з Вікіпедією)"],
    "hrebin": ["Тришаровий кістяний гребінь на мідних заклепках — найчастіша річ у черняхівських похованнях.", "висока", "state/istoriya.md, state/vira.md §3"],
}


def mapcss():
    """Стилі карти — ті самі, що в книзі (tools/build_book.py)."""
    t = (TOOLS / "build_book.py").read_text(encoding="utf-8")
    return "\n".join(l for l in t.splitlines() if l.startswith(("svg.map", ".legend", "table.geo", ".mapwrap")))


def build():
    m = j("mayno.json")
    stan = (ROOT / "state" / "stan.md").read_text(encoding="utf-8")
    kat = next((k for k in ("провал", "поганий", "добрий") if f"урожай **{k}**" in stan), "середній")
    ly, bez = lyudy_start(382)
    for p in ly:
        if p["imya"] == "Гайна":
            p["vdivets"] = 382  # Ода † серп. 382 (state/stan.md)
        if p["imya"] == "Сваніла":
            p["zamizh"] = 381  # заміжня в Синюхиному Броді з лист. 381 (state/stan.md)
    for p in ly:  # хто їсть із двору героя (state/mayno.json → selo.dushi; stan.md)
        p["u_dvori"] = p["imya"] in ("Ансіла", "Свануільда", "Гайна")
    st = j("stosunky.json")
    data = {
        "pochatok": {
            "rik": 382, "kat": kat, "geroi": "Ансіла", "lyudy": ly, "bez_viku": bez,
            "dvir": dvir_start(m), "dvir_hayny": hayna_start(m),
            "stosunky": [{"a": a, "b": b, "s": s, "chomu": c, "koly": k} for a, b, s, c, k in st["pary"]],
            "shlyakh": m.get("shlyakh", {}),
        },
        "tabl": {
            "urozhai": [[n, k, w] for n, k, w in hospodarstvo.UROZHAI], "baza": hospodarstvo.BAZA_ZERNA, "norma": hospodarstvo.NORMA,
            "pohoda": rik.POHODA, "prychyna": rik.PRYCHYNA_POHANOHO, "pryroda": rik.PRYRODA, "znaky": rik.ZNAKY,
            "obriady": rik.OBRIADY, "dvir": DVIR, "selo": rik.SELO + [("народилась дитина в сусідів", 0.7), ("померла дитина в селі", 0.5), ("помер дорослий у селі", 0.45)], "svit": svit.PODII,
        },
        "tsiny": m.get("tsiny", []), "odynytsi": m.get("odynytsi", []),
        "khronika": j("khronika.json"), "shlyakhy": j("shlyakhy.json")["epokhy"],
        "litopys": litopys_start(), "arch": ARCH,
    }
    tpl = (SRC / "shablon.html").read_text(encoding="utf-8")
    js = "\n".join((SRC / n).read_text(encoding="utf-8") for n in ("rushii.js", "tekst.js", "ui.js"))
    html = (tpl.replace("/*__DATA__*/", "const DATA = " + json.dumps(data, ensure_ascii=False) + ";")
               .replace("/*__JS__*/", js)
               .replace("<!--__MAPA__-->", build_book.map_page())
               .replace("/*__MAPCSS__*/", mapcss()))
    OUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"Гра зібрана: {OUT.relative_to(ROOT)} ({len(html)//1024} КБ); літопис {len(data['litopys'])} записів; людей {len(ly)}")


if __name__ == "__main__":
    build()
