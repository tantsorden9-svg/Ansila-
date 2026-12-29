#!/usr/bin/env python3
"""Перевірка стану симуляції.

  python3 tools/check.py 365              — віки всіх живих на 365 рік
  python3 tools/check.py 365 Мерила       — вік однієї людини
  python3 tools/check.py --lint chapters/218-*.md   — шукає заборонені слова й живих, яких уже поховано
  python3 tools/check.py --kanon          — таблиця віків state/kanon.md збігається з vik() (дубль не розійшовся)

Код виходу --lint: 0 — чисто, 1 — є зауваження, 2 — помилка виклику (нема файлів / файл не знайдено).
Маску файлів (218-*.md) скрипт розгортає сам — для PowerShell, де shell її не розгортає.

Рік розділу — з рядка дати: перший рядок виду «*Липень 365. …*» (маркери списку «* » пропускаються).
Діапазон «355–365», «359 — весна 361», «365/66» → останній рік.
Померлим у рік розділу (pom == рік) теж дається зауваження: розділ може бути вже після смерті.

Пошук людини в тексті (без урахування регістру, від початку слова):
  - поле "formy" у lyudy.json — список форм або основ («Вальд» ловить Вальда/Вальди/Вальдою);
  - без "formy" — ім'я без уточнення в дужках, якщо нема живого тезки з тим самим ім'ям.
Згадка померлого не рахується, якщо вона — частина довшої форми живої людини
(«Аудагісового меншого» — живий, хоч містить «Аудагіс»). Живим теж можна дати "formy" для цього.
"""
import glob, itertools, json, sys, pathlib, re

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows (cp1251) не друкує ≈ і →

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import kalendar  # noqa: E402
try:
    DATA = json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))
except (OSError, ValueError) as e:
    print(f"state/lyudy.json не читається: {e}")
    sys.exit(2)


def vik(p, rik):
    return kalendar.vik(p["nar"], p.get("mis", 1), rik)  # народжений після березня — у рік народження 0 (kanon.md: Сваніла, 359 → 0)


def viky(rik, imya=None):
    for p in DATA["lyudy"]:
        if imya and imya.lower() not in p["imya"].lower():
            continue
        znak = "≈" if p.get("pryblyzno") else ""
        if p.get("pom") and p["pom"] <= rik:
            if imya:
                print(f"{p['imya']}: помер(ла) у {p['pom']}")
            continue
        if p["nar"] > rik:
            continue
        print(f"{p['imya']:<28} {znak}{vik(p, rik):>3}   — {p['hto']}")


def osnova(imya):
    """«Гайна (старий обрядовець)» → «Гайна»."""
    return re.sub(r"\s*\(.*?\)\s*", " ", imya).strip()


DATA_RYADOK = re.compile(r"^(?:\*{1,2}|_)\s?(?![\s*_])")
CHYSLO = re.compile(r"(?<!\d)(\d{2,4})(?!\d)")
# Після року: необов'язково «р.»/«року»/«-го»/«-й», далі тире або «/», необов'язково одне слово (сезон, місяць),
# і друге число, за яким нема слова (інакше це «400 кроків», а не рік).
DRUHYI = re.compile(r"\s*(?:р\.?|року)?\s*(?:[–—-]|/)\s*(?:[^\W\d_]+\s+)?(\d{2,4})(?!\d)(?=\s*(?:р\.?|року)?\s*(?:[.,;:*_)]|$))")


def rik_rozdilu(t):
    """Рік з рядка дати: *Липень 365. Двір ...* → 365. Діапазон → останній рік
    («355–365», «359 — весна 361», «365/66», «365-66»). Рік — перше число ≥ 300 («Ансілі 37», «120-й» не роки).
    Шукається перший рядок курсивом/жирним із роком — лише до першого заголовка «## »."""
    for line in t.splitlines():
        s = line.strip().lstrip("\ufeff")
        if s.startswith("## "):
            break
        if not DATA_RYADOK.match(s):
            continue
        for m in CHYSLO.finditer(s):
            r = int(m.group(1))
            if r < 300:  # «Ансілі 37», «120-й день» — не роки
                continue
            d = DRUHYI.match(s, m.end())
            if d:
                y2 = int(d.group(1))
                if len(d.group(1)) == 2:
                    y2 = r - r % 100 + y2 if y2 > r % 100 else r - r % 100 + 100 + y2
                if 0 < y2 - r <= 100:
                    return y2
            return r
    return None


def formy(p, zhyvi_osnovy=()):
    f = p.get("formy")
    if f:
        return [f] if isinstance(f, str) else list(f)
    b = osnova(p["imya"])
    if b.lower() in zhyvi_osnovy:
        return []  # живий тезка — без явних форм не відрізнити
    return [b]


def poshuk(f, t):
    """Входження форми від початку слова, без урахування регістру; пробіл у формі = будь-який пробіл чи перенос."""
    vzirets = r"\s+".join(re.escape(ch) for ch in f.split())
    return re.finditer(r"(?<!\w)" + vzirets, t, re.IGNORECASE)


def failly(paths):
    out = []
    for a in paths:
        znaideni = sorted(glob.glob(a)) if any(c in a for c in "*?[") else [a]
        out.extend(znaideni or [a])
    return out


OBSIAH = {"tyzhden": (600, 800), "misiats": (1000, 1200), "rik": (1800, 2200)}  # state/format.md §1
BUDOVA = ["## 1. Стан", "## 2. Дія", "## 3. Наслідки", "## 4. Науковий коментар"]


PORY_RE = re.compile(r"^## (Осінь|Зима|Весна|Літо)\b.*$", re.M)
KINETS_RE = re.compile(r"^## (Наслідки року|Науковий коментар)\s*$", re.M)
PORIADOK = ["Осінь", "Зима", "Весна", "Літо"]


def tablytsia_pory(p, pislia, nazva, zle):
    """format.md §2: після «Підсумку пори» — таблиця «Господарство на кінець пори», числа якої
    збігаються зі знімком рушія (state/mayno.json → pidsumky_por, пише tools/yadro.py --zapysaty)."""
    mr = re.match(r"## (Осінь|Зима|Весна|Літо) (\d{3})(?:/\d?(\d{2}))?(?![\d/])", p.group(0))
    if not mr:
        zle(f"«{nazva}» — у заголовку пори нема року («## Осінь 383», «## Зима 383/84»)")
        return
    rik = mr.group(2) + (f"/{mr.group(3)}" if mr.group(3) else "")  # «383/384» і «383/84» — як yadro.znak_pory
    znak = f"«{mr.group(1).lower()}» {rik}"
    # перша таблиця, що починається з «Господарство на кінець пори», — лише її рядки (до першого не-табличного рядка)
    ryadky, v_tabl = [], False
    for l in pislia.splitlines():
        l = l.strip()
        if l.startswith("|"):
            if re.fullmatch(r"\|[\s|:-]+\|", l):
                continue
            klit = [c.strip() for c in l.strip("|").split("|")]
            if not v_tabl and klit[0].startswith("Господарство на кінець пори"):
                v_tabl = True
            if v_tabl:
                ryadky.append(klit)
        elif v_tabl:
            break
    if not ryadky or not ryadky[0][0].startswith("Господарство на кінець пори"):
        zle(f"«{nazva}» — після «Підсумку пори/місяця» нема таблиці «Господарство на кінець пори» (`python3 tools/yadro.py pidsumok {mr.group(1).lower()} --rik {rik}`)")
        return
    try:
        znimky = json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8")).get("pidsumky_por", {})
    except Exception as e:  # noqa: BLE001
        zle(f"не вдалося прочитати state/mayno.json — {e}")
        return
    if znak not in znimky:
        zle(f"«{nazva}» — нема знімка рушія {znak} (спершу `yadro.py pora … --zapysaty`)")
        return
    treba = [list(r) for r in znimky[znak]["tablytsia"]]
    ye = [r[:2] for r in ryadky[1:]]
    if ye != treba:
        rizne = [f"«{' | '.join(a)}» ≠ «{' | '.join(b)}»" for a, b in zip(ye, treba) if a != b] or [f"рядків {len(ye)}, треба {len(treba)}"]
        zle(f"«{nazva}» — таблиця не збігається зі знімком рушія {znak}: " + "; ".join(rizne[:3]))


def budova_roku(path, t):
    """state/format.md §2, §5: розділ з 255 — пори по порядку, у кожній «**Стан.**», ≥2 сцени, «**Підсумок пори.**»;
    рік дописано — усі 4 пори, потім «## Наслідки року» і «## Науковий коментар», без «Далі»;
    недописано — останнім рядком (перед підваллям «Де це сьогодні») «*Далі — …*». Розділ-вузол — ≥1 «### ✦».
    Кожне повідомлення починається з «будова:» — хук лінту блокує їх. Обсягу не міряє."""
    bad = 0

    def zle(msg):
        nonlocal bad
        print(f"{path}: будова: {msg}")
        bad += 1

    proza = t.split("\n---\n**Де це сьогодні**")[0]
    rya = next((l for l in proza.splitlines() if l.startswith("*") and not l.startswith("* ")), "")
    pory = list(PORY_RE.finditer(proza))
    if not pory:
        if "(вузол)" in rya:
            if not re.search(r"^### ✦", proza, re.M):
                zle("розділ-вузол без сцени «### ✦» (format.md §1)")
            return bad
        zle("нема жодної пори «## Осінь|Зима|Весна|Літо …» (format.md §2)")
        return bad
    # Темп за інтересом (format.md §1): пора по місяцях — кілька частин «## Зима 384/85 — грудень» підряд = одна пора.
    # Згортаються лише частини-місяці тієї самої пори й того самого року; дві цілі пори підряд — повтор.
    def klyuch(p):
        return re.sub(r"\s—\s.*$", "", p.group(0)[3:]).strip()
    nazvy_vsi = [klyuch(p) for p in pory]
    mis_chast = [bool(re.search(r"\s—\s\S", p.group(0)[3:])) for p in pory]
    nazvy = []
    for k, grp in itertools.groupby(range(len(pory)), key=lambda i: nazvy_vsi[i]):
        grp = list(grp)
        if len(grp) > 1 and not all(mis_chast[i] for i in grp):
            zle(f"«{k}» повторюється: ціла пора разом із частинами-місяцями чи двічі (format.md §1)")
        nazvy.extend([pory[grp[0]].group(1)] if all(mis_chast[i] for i in grp) else [pory[i].group(1) for i in grp])
    if nazvy != PORIADOK[PORIADOK.index(nazvy[0]):][:len(nazvy)]:
        zle(f"пори не по порядку або повторюються: {', '.join(nazvy)} (format.md §1)")
    kinets_m = KINETS_RE.search(proza, pory[0].end())
    for i, p in enumerate(pory):
        mezha = pory[i + 1].start() if i + 1 < len(pory) else len(proza)
        k = KINETS_RE.search(proza, p.end(), mezha)
        chast = proza[p.end():k.start() if k else mezha]
        if k and i + 1 < len(pory):
            zle(f"«{k.group(0)[3:]}» стоїть посеред року — перед «{pory[i + 1].group(0)[3:]}»")
        nazva = p.group(0)[3:].strip()
        if "**Стан.**" not in chast:
            zle(f"«{nazva}» — нема «**Стан.**»")
        if len(re.findall(r"^### ", chast, re.M)) < 2:
            zle(f"«{nazva}» — менше 2 сцен «###» (pravyla.md §0)")
        if re.search(r"\s—\s\S", nazva):  # частина пори по місяцях
            ostannia_chast = i + 1 == len(pory) or nazvy_vsi[i + 1] != nazvy_vsi[i]
            if "**Підсумок місяця.**" not in chast:
                zle(f"«{nazva}» — нема «**Підсумок місяця.**» (format.md §1, темп)")
            elif ostannia_chast:
                tablytsia_pory(p, chast.split("**Підсумок місяця.**", 1)[1], nazva, zle)
            elif "Господарство на кінець пори" in chast:
                zle(f"«{nazva}» — таблиця пори стоїть не в останньому місяці пори (format.md §1, темп)")
            continue
        if "**Підсумок пори.**" not in chast:
            zle(f"«{nazva}» — нема «**Підсумок пори.**»")
        else:
            tablytsia_pory(p, chast.split("**Підсумок пори.**", 1)[1], nazva, zle)
    ostannii = proza.rstrip().splitlines()[-1].strip()
    dali = re.match(r"^\*Далі — .+\*$", ostannii)
    dopysano = nazvy[-1] == "Літо" and len(nazvy) == len(PORIADOK[PORIADOK.index(nazvy[0]):])
    if dopysano:
        for h in ("## Наслідки року", "## Науковий коментар"):
            if not re.search(rf"^{h}\s*$", proza[pory[-1].end():], re.M):
                zle(f"рік дописано до літа, а після нього нема «{h}»")
        if dali:
            zle("рік дописано, а в кінці ще «*Далі — …*»")
    else:
        if not dali:
            zle("рік не дописано (нема всіх пір до «## Літо») — останнім рядком має стояти «*Далі — <пора>.*»")
        if kinets_m:
            zle(f"рік не дописано, а вже є «{kinets_m.group(0)[3:]}»")
    return bad


def obsiah_i_budova(path, t):
    """state/format.md §5: обсяг за кроком (з рядка дати) і будова — для розділів 252–254; з 255 — budova_roku."""
    m = re.match(r"(\d+)", pathlib.Path(path).name)
    if not m or int(m.group(1)) < 252:
        return 0
    if int(m.group(1)) >= 255:
        return budova_roku(path, t)
    budova = BUDOVA if int(m.group(1)) >= 253 else []  # 252 — перехідний (з «Що тисне» й «Пам'яттю стану»)
    rya = next((l for l in t.splitlines() if l.startswith("*") and not l.startswith("* ")), "")
    krok = "tyzhden" if "тиждень" in rya.lower() else "misiats" if re.search(r"місяць|\bкрок: місяць", rya.lower()) else "rik"
    proza = t.split("\n---\n**Де це сьогодні**")[0]
    slova = len(re.findall(r"[\w'’ʼ-]+", proza))
    a, b = OBSIAH[krok]
    bad = 0
    if not (a * 0.9 <= slova <= b * 1.1):
        print(f"{path}: обсяг {slova} слів — для кроку «{krok}» треба {a}–{b} (format.md §1)")
        bad += 1
    for h in budova:
        if h not in t:
            print(f"{path}: нема розділу «{h}» (format.md §2)")
            bad += 1
    return bad


def stado_lint(roky):
    """Тварини selo.stado, що пережили межу віку (yadro-dani.json → stadii, smert_vid) без запису смерті.
    Лише для розділів не старших за стан mayno.json (стадо — теперішнє)."""
    try:
        m = json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8"))
        sd = m["selo"].get("stado")
        stanu = max(int(x[0]) for x in m.get("rik_za_rokom", []) if str(x[0]).isdigit())
    except (OSError, KeyError, ValueError):
        return 0
    roky = [r for r in roky if r is not None and r >= stanu]
    if not sd or not roky:
        return 0
    sys.path.insert(0, str(ROOT / "tools"))
    import stado as STADO
    zle = STADO.perestarili(sd, max(roky))
    for x in zle:
        print(f"state/mayno.json → selo.stado: {x} (рік {max(roky)})")
    return len(zle)


DUMKY_VID = 265         # з якого розділу міряти думки (Ден, 15.12.2026: «більше думок персонажа»)
DUMKY_CHASTKA = 0.33    # частка слів у курсивних думках на весь розділ; 356–359 — 43–46 %, 383–387 — 6–13 %
DUMKY_NA_MISIATS = 3    # курсивних абзаців думок щонайменше в кожному місяці («## … — місяць» чи пора)


def dumky(path, t):
    """state/format.md §2 «Думки»: частка думок і абзаци думок по місяцях. Зауваження, не блок."""
    m = re.match(r"(\d+)", pathlib.Path(path).name)
    if not m or int(m.group(1)) < DUMKY_VID:
        return 0
    meta = 0.25 if int(m.group(1)) == 265 else DUMKY_CHASTKA  # третина — з 266 (Ден, 29.12.2026)
    bad, vsi, dum = 0, 0, 0
    for chast in re.split(r"(?m)^## ", t)[1:]:
        nazva = chast.splitlines()[0].strip()
        if nazva.startswith(("Наслідки", "Науковий")):
            continue
        abz = [a.strip() for a in re.split(r"\n\s*\n", chast) if a.strip()]
        n = 0
        for a in abz:
            if a.startswith(("#", "|", "**")):
                continue
            slova = len(re.findall(r"\w+", a))
            vsi += slova
            if re.fullmatch(r"\*(?!\*)[\s\S]+(?<!\*)\*", a):
                dum += slova
                n += 1
        if n < DUMKY_NA_MISIATS:
            print(f"{path}: думки: «{nazva}» — {n} курсивних абзаців думок (треба ≥{DUMKY_NA_MISIATS}: рахунок, зважування, кому бути винним, чужі мотиви, наперед)")
            bad += 1
    if vsi and dum / vsi < meta:
        print(f"{path}: думки: {dum / vsi:.0%} слів у думках (мета ≥{meta:.0%}; 356–359 — 43–46 %)")
        bad += 1
    return bad


def lint(paths):
    if not paths:
        print("Лінт: не вказано файлів.")
        return 2
    lyudy = DATA["lyudy"]
    bad, pomylka, roky = 0, False, []
    for path in failly(paths):
        try:
            t = pathlib.Path(path).read_text(encoding="utf-8")
        except OSError as e:
            print(f"{path}: не вдалося прочитати ({e.strerror})")
            pomylka = True
            continue
        for w in DATA["zaboroneni_slova"]:
            for m in poshuk(w, t):
                line = t[: m.start()].count("\n") + 1
                print(f"{path}:{line}: заборонене слово «{m.group(0)}»")
                bad += 1
        bad += obsiah_i_budova(path, t)
        bad += dumky(path, t)
        r = rik_rozdilu(t)
        roky.append(r)
        if r is None:
            print(f"{path}: не знайдено рядка дати з роком — перевірку померлих пропущено")
            bad += 1
            continue
        mertvi = [p for p in lyudy if p.get("pom") and p["pom"] <= r]
        zhyvi = [p for p in lyudy if p not in mertvi]
        zhyvi_osnovy = {osnova(p["imya"]).lower() for p in zhyvi}
        # Проміжки тексту, зайняті формами живих: [(початок, кінець, довжина форми)]
        zhyvi_prom = []
        for p in zhyvi:
            for f in {osnova(p["imya"]), *formy(p)}:
                zhyvi_prom += [(m.start(), m.end()) for m in poshuk(f, t)]
        for p in mertvi:
            for f in formy(p, zhyvi_osnovy):
                for m in poshuk(f, t):
                    s, e = m.start(), m.end()
                    # частина довшої форми живого → не згадка померлого
                    if any(a <= s and e <= b and (b - a) > (e - s) for a, b in zhyvi_prom):
                        continue
                    line = t[:s].count("\n") + 1
                    koly = "у тому ж році" if p["pom"] == r else str(p["pom"])
                    print(f"{path}:{line}: згадано {p['imya']} (помер {koly}) — перевір, що як мертвого")
                    bad += 1
                    break
                else:
                    continue
                break
    bad += stado_lint(roky)
    if pomylka:
        print("Лінт: помилка виклику." + (f" Ще {bad} зауважень." if bad else ""))
        return 2
    print("Лінт: чисто." if not bad else f"Лінт: {bad} зауважень.")
    return 1 if bad else 0


def kanon():
    """Таблиця віків у state/kanon.md — дубль правила vik(): кожна клітинка-число мусить збігатися з check.vik.
    → список розбіжностей (порожній — гаразд)."""
    rows = (ROOT / "state" / "kanon.md").read_text(encoding="utf-8").splitlines()
    shapka = next((i for i, r in enumerate(rows) if r.startswith("| Хто | Народження |")), None)
    if shapka is None:
        return ["kanon.md: нема таблиці віків («| Хто | Народження |»)"]
    roky = [int(x) for x in rows[shapka].strip("|").split("|")[2:]]
    lyudy = {}
    for p in DATA["lyudy"]:  # «Гайна» раніше за тезку «Гайна (старий обрядовець)»
        lyudy.setdefault(p["imya"], p)
    for p in DATA["lyudy"]:
        lyudy.setdefault(osnova(p["imya"]), p)
    zle = []
    for r in rows[shapka + 2:]:
        if not r.startswith("|"):
            break
        kl = [x.strip() for x in r.strip().strip("|").split("|")]
        p = lyudy.get(osnova(kl[0]))
        if not p:
            zle.append(f"kanon.md: «{kl[0]}» нема в lyudy.json")
            continue
        for rik, x in zip(roky, kl[2:]):
            m = re.match(r"\d+", x)
            if m and int(m.group()) != vik(p, rik):
                zle.append(f"kanon.md: {kl[0]}, {rik} — у таблиці {m.group()}, check.vik дає {vik(p, rik)}")
    return zle


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "--kanon":
        z = kanon()
        print("\n".join(z) if z else "kanon.md: таблиця віків збігається з check.vik")
        sys.exit(1 if z else 0)
    elif a[0] == "--lint":
        sys.exit(lint(a[1:]))
    else:
        viky(int(a[0]), a[1] if len(a) > 1 else None)
