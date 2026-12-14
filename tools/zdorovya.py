#!/usr/bin/env python3
"""Здоров'я людей — сезонний кидок, пологи, пошесті, причина смерті з ознак
(doslidzhennya/zdorovya.md §9; вказівка Дена 13.12.2026: «кожна хвороба й смерть — з видимою причиною
й ознаками наперед»; «кволий може одужати, а хто захворів і не лікувався — став хронічно хворий, може здати»).

  python3 tools/zdorovya.py stan [ім'я]                       — стан здоров'я (state/zdorovya.json)
  python3 tools/zdorovya.py pora <осінь|зима|весна|літо> --rik N [--holod] [--proba]
        кидок пори для двору й близької рідні: ознаки по лініях, вагітність, пологи (кидок пологів —
        за пору ДО пологів, щоб ознаки встигли з'явитися в тексті), ризик удару/серця 45+ з ознакою наперед.
        --holod — рушій показав нестачу їжі цієї пори (yadro.py «тиск»). Один раз на пору (повтор відмовить).
  python3 tools/zdorovya.py likuvannia <ім'я> <так|ні> [--liniia L] — чи лікували/відлежали тяжку ознаку
        (останню, або останню на лінії L, коли тяжких кілька)
        (рішення персонажів у циклі). «ні» → великий шанс хронічної лінії на наступній порі.
  python3 tools/zdorovya.py smert <ім'я> --rik N [--vid-misiatsia M]
        аркуш року (tools/rik.py N — вересень N−1 … серпень N) дав «ПОМИРАЄ»: причина — з ліній ознак людини;
        місяць — так, щоб ознака була в тексті раніше. M — перший місяць, який ще не написаний (за замовчуванням вересень).
  Пора: --rik — рік, коли пора почалась: осінь 386 → 386, зима 386/87 → 386, весна 387 → 387, літо 387 → 387.
  python3 tools/zdorovya.py zavesty <ім'я> --vahy K/Z/D --chomu "чому такі ваги" [--nar ВІД-ДО] [--oznaka "пора|рік|коли|що|лінія|легко/тяжко"]… [--nazavzhdy "…"]… [--proba]
        нова названа людина (у lyudy.json) — запис здоров'я: міцність кидком з вагами, рік народження кидком у межах книги
        (коли в lyudy.json його нема), ознаки з книги, що назавжди. Кидок — у journal/kydky.md.
  python3 tools/zdorovya.py knyha <ім'я> --pora P --rik N --koly "міс. рік" --shcho "що" --liniia L --vazhkist легко|тяжко [--rozdil N] [--sezonna]
        ознака, яку вже написала глава (рубець тріснув, мати кашляла від диму) — без кидка, щоб рушій здоров'я її знав
        (tools/pislya_hlavy.py ловить такі місця в тексті). --sezonna — минає з порою (дим, весняні ясна), хронічною не робить.
  python3 tools/zdorovya.py perevir [--dopysaty]                — дані читаються, імена є в lyudy.json, усе «назавжди» є в hto (--dopysaty повертає згублене)

Рік кидка в rik.py (tools/rik.py §9б) робить річну частину: зміна міцності (кволий може зміцніти,
хронічна лінія — загоїтись), пошесть у селі на рік. Без --proba кожен запуск — кидок: пишеться в
journal/kydky.md і в state/zdorovya.json. Числа — [МОДЕЛЬ], джерела — doslidzhennya/zdorovya.md.
"""
import json, pathlib, random, re, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
FZ = ROOT / "state" / "zdorovya.json"
FL = ROOT / "state" / "lyudy.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

R = random.Random()
PORY = ["осінь", "зима", "весна", "літо"]
MIS_PORY = {"осінь": [9, 10, 11], "зима": [12, 1, 2], "весна": [3, 4, 5], "літо": [6, 7, 8]}
MIS = {1: "січ.", 2: "лют.", 3: "бер.", 4: "квіт.", 5: "трав.", 6: "черв.", 7: "лип.", 8: "серп.", 9: "вер.", 10: "жовт.", 11: "лист.", 12: "груд."}
MITSNIST = ["кволий", "звичайна", "дужий"]
LINII = ["груди", "живіт", "гарячка", "зуби", "суглоби", "серце й голова", "рана", "очі", "виснаження", "вагітність"]

# Таблиця пори: (що, лінія, базовий шанс за пору, кому: всі | діти (<5) | дорослі (15+) | 30+ | 40+ | 50+, множник голоду) [МОДЕЛЬ, zdorovya.md §5]
TABL = {
    "осінь": [("кашель після мокрих жнив і звозу", "груди", 0.10, "всі", 1.2),
              ("гарячка з трясцею від заплави (до заморозків)", "гарячка", 0.04, "всі", 1.0),
              ("поріз чи удар на роботі", "рана", 0.06, "дорослі", 1.0),
              ("надірвана спина на звозі", "суглоби", 0.05, "30+", 1.0)],
    "зима": [("кашель, груди", "груди", 0.16, "всі", 1.5),
             ("очі червоні й сльозяться від диму", "очі", 0.05, "всі", 1.0),
             ("обморожені пальці чи падіння на льоду", "рана", 0.03, "дорослі", 1.0),
             ("суглоби ломить на холод", "суглоби", 0.08, "40+", 1.0),
             ("горло, задуха в дитини", "груди", 0.06, "діти", 1.3)],
    "весна": [("ясна кровлять, зуби хитаються, рани не гояться — до першої зелені", "зуби", 0.12, "всі", 2.0),
              ("нарив на яснах, зуб болить", "зуби", 0.04, "30+", 1.5),
              ("слабкість до вечора, схуд(ла)", "виснаження", 0.05, "всі", 3.0),
              ("простуда у велику воду", "груди", 0.07, "всі", 1.2),
              ("гарячка з висипом (від чужих)", "гарячка", 0.03, "всі", 1.0)],
    "літо": [("пронос, живіт (спека, вода, мухи)", "живіт", 0.10, "всі", 1.3),
             ("пронос і гарячка в дитини", "живіт", 0.15, "діти", 1.3),
             ("поріз серпом чи удар на жнивах", "рана", 0.05, "дорослі", 1.0),
             ("голова пече й паморочиться на жнивах", "серце й голова", 0.03, "50+", 1.0)],
}
SEZONNI = {"ясна кровлять, зуби хитаються, рани не гояться — до першої зелені", "очі червоні й сльозяться від диму"}
OZNAKY_UDARU = ["на хвилину заніміла рука, тоді відпустило", "заплітався язик за вечерею — посміялись і забули",
                "потемніло в одному оці на мить", "задишка на підйомі, тисне в грудях", "червоніє обличчя й болить голова на морозі"]
OZNAKY_POLOGIV = ["набрякли ноги й обличчя", "болить голова, мушки в очах", "бліда, слабка, задихається", "повитуха каже: дитина лежить не так"]
PRYCHYNY_LINII = {"груди": "груди (кашель, гарячка, задуха)", "живіт": "живіт (пронос, гарячка)", "гарячка": "гарячка",
                  "зуби": "нарив від зуба — гарячка, щока спухла", "суглоби": "виснаження, не встає (суглоби, спина)",
                  "серце й голова": "удар чи серце", "рана": "рана загнилась (гарячка, почорніла)",
                  "очі": "виснаження (сліпне, не працює)", "виснаження": "виснаження й голод",
                  "вагітність": "наслідки пологів (кровотеча, гарячка)"}
SEZON_LINII = {"груди": ["зима", "весна"], "живіт": ["літо", "осінь"], "гарячка": ["весна", "осінь"], "зуби": ["весна", "зима"],
               "суглоби": ["зима"], "серце й голова": ["зима", "літо"], "рана": PORY, "очі": ["зима"], "виснаження": ["весна", "зима"],
               "вагітність": PORY}
NESHCHASNI = ["нещасний випадок: вода (лід, розлив)", "нещасний випадок: кінь чи віл", "нещасний випадок: упав, придавило"]
POSHESTI = [("кишкова", "літо", 40, "живіт", "діти 1–4 і старі"), ("гарячка з висипом", "весна", 20, "гарячка", "діти"),
            ("горло й задуха в дітей", "осінь", 20, "груди", "діти"), ("груди взимку", "зима", 20, "груди", "старі")]


def rik_arg(args):
    """--rik N або N/YY (як у командах yadro.py для зими) → N."""
    return int(args[args.index("--rik") + 1].split("/")[0])


def load():
    return json.loads(FZ.read_text(encoding="utf-8"))


def save(z):
    FZ.write_text(json.dumps(z, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def lyudy():
    d = json.loads(FL.read_text(encoding="utf-8"))
    return {p["imya"]: p for p in d["lyudy"]}


DVIR_GRUPY = ("Родина Ансіли", "Родина брата")  # кожен щороку в §9 аркуша; решта — §8 (смерть щороку кожному, події вибірково)


def mertvyi(p, h=None, rik=None):
    """Чи людина мертва: pom (до року rik), smert у zdorovya.json, mertvyi у записі або «†» на початку запису hto
    (на початку тексту чи після «; » / «, »). «Дочка † серп. 368» — це про дочку, не про саму людину."""
    if p.get("pom") and (rik is None or p["pom"] <= rik):
        return True
    if (h or {}).get("smert") or p.get("mertvyi"):
        return True
    return bool(re.search(r"(^|[;,]\s*)\**†", p.get("hto", "")))


def zavesty(args):
    if not args or "--vahy" not in args or "--chomu" not in args:
        print(__doc__); sys.exit(2)
    imya = args[0]
    proba = "--proba" in args
    z = load()
    d = json.loads(FL.read_text(encoding="utf-8"))
    vsi = {p["imya"]: p for p in d["lyudy"] + d.get("bez_viku", [])}
    if imya not in vsi:
        print(f"«{imya}» нема в lyudy.json — спершу вписати людину туди."); sys.exit(1)
    if imya in z["lyudy"]:
        print(f"«{imya}» уже має запис здоров'я — не перекидати."); sys.exit(1)
    vahy = [int(x) for x in args[args.index("--vahy") + 1].split("/")]
    chomu = args[args.index("--chomu") + 1]
    k = R.random() * 100
    m = "кволий" if k < vahy[0] else "звичайна" if k < vahy[0] + vahy[1] else "дужий"
    h = {"mitsnist": m, "mitsnist_chomu": f"кидок {k:.0f} з 100 (ваги {'/'.join(map(str, vahy))}: {chomu})", "linii": {}, "oznaky": []}
    print(f"- {imya}: {m} (кидок {k:.0f}; ваги {'/'.join(map(str, vahy))}: {chomu})")
    if m != "звичайна":
        zakripyty(h, "кволого здоров'я змалку" if m == "кволий" else "міцного здоров'я")
    if "--nar" in args and vsi[imya].get("nar") is None:
        vid, do = (int(x) for x in args[args.index("--nar") + 1].split("-"))
        h["nar"] = R.randint(vid, do)
        h["nar_chomu"] = f"кидок {vid}–{do}"
        print(f"  рік народження: {h['nar']} (кидок {vid}–{do})")
    for i, x in enumerate(args):
        if x == "--oznaka":
            p_, rik, koly, shcho, liniia, vazh = args[i + 1].split("|")
            h["oznaky"].append({"k": indeks(p_, int(rik)), "koly": koly, "shcho": shcho, "liniia": liniia, "vazhkist": vazh,
                                "dzherelo": "книга (lyudy.json)", "rozihrano": True})
            h["linii"].setdefault(liniia, {"khronichna": False})
            print(f"  ознака з книги: {koly} — {shcho} [{liniia}, {vazh}]")
        elif x == "--nazavzhdy":
            zakripyty(h, args[i + 1])
    if proba:
        print("ПРОБА — нічого не записано."); return
    z["lyudy"][imya] = h
    zberehty(z)
    print("→ записано в state/zdorovya.json")


def zakripyty(h, tekst):
    """Назавжди: заборона, хронічне, зміна міцності, тяжкі пологи, безплідність, смерть — те, що не можна загубити.
    Іде в h["nazavzhdy"] і (через zapysaty_v_lyudy) у hto людини в lyudy.json — з чого збираються розділи, родовід, сторінки
    (вказівка Дена 14.12.2026: «таку заборону можна пропустити — і симуляції кінець»)."""
    if tekst not in h.setdefault("nazavzhdy", []):
        h["nazavzhdy"].append(tekst)


def zapysaty_v_lyudy(z):
    """Дописує в state/lyudy.json → hto кожен запис nazavzhdy, якого там ще нема. Повертає список дописаного."""
    d = json.loads(FL.read_text(encoding="utf-8"))
    vsi = {p["imya"]: p for p in d["lyudy"] + d.get("bez_viku", [])}
    dopysano = []
    for imya, h in z["lyudy"].items():
        p = vsi.get(imya)
        if not p:
            continue
        for t in h.get("nazavzhdy", []):
            if t not in p.get("hto", ""):
                p["hto"] = (p.get("hto", "").rstrip("; ") + "; " + t).lstrip("; ")
                dopysano.append(f"{imya}: {t}")
    if dopysano:
        FL.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dopysano


def zberehty(z):
    save(z)
    for r in zapysaty_v_lyudy(z):
        print(f"→ у lyudy.json (hto): {r}")


def nar_mis(imya, z, ly):
    p = ly.get(imya) or {}
    h = z["lyudy"].get(imya, {})
    return p.get("nar", h.get("nar")), p.get("mis", h.get("mis", 1)), p.get("pom")


def vik(imya, z, ly, rik):
    nar, mis, _ = nar_mis(imya, z, ly)
    if nar is None:
        return None
    return max(rik - nar - (1 if mis > 3 else 0), 0)


def rik_pory(pora, rik):
    """--rik N — рік, у якому починається пора: осінь 385, зима 385 (=385/86), весна 386, літо 386 → рік календаря для віку."""
    return rik + 1 if pora == "зима" else rik


def kod_pory(pora, rik):
    return f"{pora} {rik}" if pora != "зима" else f"зима {rik}/{str(rik + 1)[-2:]}"


def indeks(pora, rik):
    """Порядковий номер пори: рік з 1 вересня; осінь N = 4N, зима N/N+1 = 4N+1, весна N+1 = 4N+2, літо N+1 = 4N+3."""
    i = PORY.index(pora)
    return 4 * (rik if pora in ("осінь", "зима") else rik - 1) + i


def pora_z_indeksu(k):
    n, i = divmod(k, 4)
    pora = PORY[i]
    return pora, (n if pora in ("осінь", "зима") else n + 1)


def khronichni(h):
    return [l for l, v in h.get("linii", {}).items() if v.get("khronichna")]


def tyazhka_nedavno(h, k_teper, por=4):
    return any(o.get("vazhkist") == "тяжко" and 0 < k_teper - o.get("k", -99) <= por for o in h.get("oznaky", []))


def mnozhnyk_smerti(imya, rik, holod=False):
    """Множник до шансу смерті за віком (rik.py §8–9): міцність, хронічні лінії, тяжка хвороба за останній рік, голод [МОДЕЛЬ, §9В]."""
    try:
        z = load()
    except FileNotFoundError:
        z = {"lyudy": {}}
    h = z["lyudy"].get(imya)
    if not h:
        return (1.2, "поганий урожай ×1,2") if holod else (1.0, "")
    m, chomu = 1.0, []
    if h.get("mitsnist") == "кволий":
        m *= 1.5; chomu.append("кволий ×1,5")
    elif h.get("mitsnist") == "дужий":
        m *= 0.7; chomu.append("дужий ×0,7")
    for l in khronichni(h)[:2]:
        m *= 1.3; chomu.append(f"хронічна «{l}» ×1,3")
    k0 = indeks("осінь", rik - 1)
    if any(o["liniia"] == "серце й голова" and 0 < k0 - o.get("k", -99) <= 4 for o in h.get("oznaky", [])):
        m *= 1.3; chomu.append("ознака серця чи удару за рік ×1,3")
    if tyazhka_nedavno(h, k0):
        m *= 1.3; chomu.append("тяжко хворів за рік ×1,3")
    if holod:
        m *= 1.2; chomu.append("поганий урожай ×1,2")
    return m, ", ".join(chomu)


def komu(dlia, v):
    if v is None:
        return dlia == "всі"
    return {"всі": True, "діти": v < 5, "дорослі": v >= 15, "30+": v >= 30, "40+": v >= 40, "50+": v >= 50}[dlia]


def dodaty_oznaku(h, k, koly, shcho, liniia, vazhkist, zvidky):
    o = {"k": k, "koly": koly, "shcho": shcho, "liniia": liniia, "vazhkist": vazhkist, "dzherelo": zvidky}
    if vazhkist == "тяжко":
        o["likuvannia"] = None
    h.setdefault("oznaky", []).append(o)
    if shcho in SEZONNI:
        o["sezonna"] = True  # весняні ясна від нестачі зелені, дим у хаті — минають з порою, хронічною лінію не роблять
    l = h.setdefault("linii", {}).setdefault(liniia, {"khronichna": False})
    # хронічна: дві ознаки лінії за рік (4 пори) або три за три роки (12 пір) [МОДЕЛЬ, zdorovya.md §9Б];
    # рани, вагітність і сезонні ознаки не рахуються
    tsi = [x for x in h["oznaky"] if x["liniia"] == liniia and not x.get("sezonna")]
    za_rik = [x for x in tsi if k - x.get("k", -99) <= 4]
    za_try = [x for x in tsi if k - x.get("k", -99) <= 12]
    if (len(za_rik) >= 2 or len(za_try) >= 3) and not l.get("khronichna") and liniia not in ("рана", "вагітність"):
        chomu = "дві ознаки за рік" if len(za_rik) >= 2 else "три ознаки за три роки"
        l["khronichna"] = True; l["vid"] = koly; l["chomu"] = chomu
        zakripyty(h, f"{liniia} — хронічне ({koly})")
        return f" → лінія стала ХРОНІЧНОЮ ({chomu})"
    return ""


def pora(args):
    if len(args) < 1 or args[0] not in PORY or "--rik" not in args:
        print(__doc__); sys.exit(2)
    p_ = args[0]
    rik = rik_arg(args)
    holod, proba = "--holod" in args, "--proba" in args
    z, ly = load(), lyudy()
    kod, k = kod_pory(p_, rik), indeks(p_, rik)
    if kod in z["pory"] and not proba:
        print(f"Пора «{kod}» уже кинута ({z['pory'][kod]}). Не перекидати."); sys.exit(1)
    rv = rik_pory(p_, rik)
    mis_kod = f"{MIS[MIS_PORY[p_][1]]} {rv if p_ != 'осінь' else rik}"
    print(f"=== Здоров'я, {kod}{' — ПРОБА, не кидок' if proba else ''}{' — ГОЛОД' if holod else ''} ===")
    posh = [x for x in z.get("poshesti", []) if x.get("k") == k]
    posh_napered = [x for x in z.get("poshesti", []) if x.get("k") == k + 1]
    for x in posh_napered:
        print(f"ВІСТЬ НАПЕРЕД (обов'язково в тексті цієї пори): {x['vist']} — наступної пори пошесть «{x['shcho']}»")
    for x in posh:
        print(f"ПОШЕСТЬ у селі цієї пори: «{x['shcho']}» — помре в селі {x['pomre_selo']} ({x['koho']}); у дворі й рідні шанс ×3")
    zhyvi = []
    for imya, h in z["lyudy"].items():
        nar, mis, pom = nar_mis(imya, z, ly)
        if (pom and pom <= rv) or h.get("smert") or (nar is not None and nar > rv):
            continue
        zhyvi.append(imya)
    grupy = {p["imya"]: p.get("grupa") for p in json.loads(FL.read_text(encoding="utf-8"))["lyudy"]
             + json.loads(FL.read_text(encoding="utf-8")).get("bez_viku", [])}
    zhyvi.sort(key=lambda i: grupy.get(i) not in DVIR_GRUPY)
    dali = False
    for imya in zhyvi:
        h = z["lyudy"][imya]
        if not dali and grupy.get(imya) not in DVIR_GRUPY:
            dali = True
            print("\nСело, коло при дворі, двір reiks — у розділ, коли оповідач бачить сам або дійде вість; ознака лишається в стані й рахується далі:")
        v = vik(imya, z, ly, rv)
        ryadky = []
        # 0. тяжкі ознаки з минулих пір: лікували чи ні → хронічна (вказівка Дена 13.12.2026)
        for o in h.get("oznaky", []):
            if o.get("vazhkist") == "тяжко" and o.get("k", k) < k and not o.get("rozihrano") \
                    and o["liniia"] not in ("рана", "вагітність") and not o.get("sezonna"):
                lik = o.get("likuvannia")
                p = {"так": 0.10, "ні": 0.45}.get(lik, 0.25)
                o["rozihrano"] = True
                if o["liniia"] in khronichni(h):  # лінія вже хронічна — другий запис не потрібен
                    ryadky.append(f"після «{o['shcho']}» ({o['koly']}; лікували: {lik or 'не записано'}): лінія вже хронічна")
                    continue
                hr = R.random() < p
                if hr:
                    l = h.setdefault("linii", {}).setdefault(o["liniia"], {})
                    l.update({"khronichna": True, "vid": o["koly"], "chomu": f"тяжко ({o['koly']}), лікували: {lik or 'не записано'}"})
                    zakripyty(h, f"{o['liniia']} — хронічне ({o['koly']}, після тяжкої хвороби, {'не лікували' if lik == 'ні' else 'лікували' if lik == 'так' else 'лікування не записано'})")
                ryadky.append(f"після «{o['shcho']}» ({o['koly']}; лікували: {lik or 'НЕ ЗАПИСАНО — рахую як невідомо'}): "
                              + ("лінія стала ХРОНІЧНОЮ" if hr else "минулося без сліду"))
        # 1. ознаки пори
        f_m = {"кволий": 1.5, "дужий": 0.7}.get(h.get("mitsnist"), 1.0)
        f_v = 1.5 if (v is not None and v < 5) else 1.3 if (v is not None and v >= 60) else 1.0
        for shcho, liniia, base, dlia, f_h in TABL[p_]:
            if not komu(dlia, v):
                continue
            p = base * f_m * f_v * (f_h if holod else 1.0)
            if liniia in khronichni(h):
                p *= 2
            if any(x["liniia"] == liniia for x in posh):
                p *= 3
            if R.random() < min(p, 0.8):
                p_t = {"кволий": 0.25, "дужий": 0.08}.get(h.get("mitsnist"), 0.15) + (0.1 if f_v > 1 else 0)
                vazh = "тяжко" if R.random() < p_t else "легко"
                dod = dodaty_oznaku(h, k, mis_kod, shcho, liniia, vazh, f"кидок пори {kod}")
                # хронічна лінія + нова ознака → може «здати» (вказівка Дена)
                if liniia in khronichni(h) and not dod and R.random() < 0.25 and h.get("mitsnist") != "кволий":
                    stara = h["mitsnist"]; h["mitsnist"] = MITSNIST[MITSNIST.index(stara) - 1]
                    h.setdefault("mitsnist_istoriia", []).append(f"{mis_kod}: {stara} → {h['mitsnist']} (хронічна «{liniia}»)")
                    dod += f" → ЗДАВ: міцність {stara} → {h['mitsnist']}"
                    zakripyty(h, f"здоров'я здало ({mis_kod}, хронічне: {liniia})")
                ryadky.append(f"{shcho} [{liniia}] — {vazh}" + (" — ЛІКУВАТИ ЧИ НІ: рішення в циклі, `zdorovya.py likuvannia`" if vazh == "тяжко" else "") + dod)
        # 2. удар і серце 45+: спершу ознака наперед [Rothwell 2005, zdorovya.md §7]
        if v is not None and v >= 45:
            p = 0.01 if v < 55 else 0.02 if v < 65 else 0.03
            p *= 1.5 if p_ == "зима" else 1.0
            p *= 1.5 if h.get("linii", {}).get("серце й голова") else 1.0
            if R.random() < p:
                shcho = R.choice(OZNAKY_UDARU)
                dod = dodaty_oznaku(h, k, mis_kod, shcho, "серце й голова", "легко", f"кидок пори {kod} (ризик удару)")
                ryadky.append(f"ОЗНАКА НАПЕРЕД (удар/серце): {shcho}" + dod)
        # 3. вагітність і пологи
        ryadky += vahitnist(h, imya, v, k, p_, rik, mis_kod, holod, z)
        if ryadky:
            print(f"- {imya}{'' if v is None else ', ' + str(v)} [{h.get('mitsnist', '?')}]:")
            for r_ in ryadky:
                print(f"    {r_}")
        else:
            print(f"- {imya}{'' if v is None else ', ' + str(v)}: здоровий цієї пори")
    print("\nДалека рідня (Маміка, Свануільдина рідня, Брід) і Райдіс (у поході) — у розділ лише вістю; ознака лишається в стані й рахується далі.")
    print("У розділ: кожна ознака — у «Стан → Тіло» цієї пори (у дії, без балів); тяжка — сцена й рішення: лікувати/відлежати чи ні.")
    print("Лікування — активне (pravyla.md §1): відвари, пара, жир, припарки; «відлежав» теж лікування.")
    if not proba:
        z["pory"][kod] = f"кинуто {__import__('datetime').date.today()}"
        zberehty(z)
        print(f"→ записано в state/zdorovya.json (пора «{kod}»).")


def kydok_pologiv(h, v):
    """Наслідок пологів [МОДЕЛЬ, zdorovya.md §4]: смерть матері 1,5 % (перші, п'яті й далі — 2,5 %; 35+ ×1,6; після тяжких ×2; кволий ×1,3)."""
    n = len(h.get("pology", []))
    p_sm = 0.025 if n == 0 or n >= 4 else 0.015
    if v is not None and v >= 35:
        p_sm *= 1.6
    if any(x.get("tyazhki") for x in h.get("pology", [])):
        p_sm *= 2
    if h.get("mitsnist") == "кволий":
        p_sm *= 1.3
    r = R.random()
    mat = "помирає" if r < p_sm else "тяжкі пологи, жива" if r < p_sm + 0.10 else "жива"
    dyt = "мертвонароджене" if R.random() < 0.045 else ("двійня" if R.random() < 0.012 else "жива дитина")
    stat = "хлопчик" if R.random() < 0.51 else "дівчинка"
    return {"maty": mat, "dytyna": dyt, "stat": stat, "shans_smerti_materi": round(p_sm, 3)}


def vahitnist(h, imya, v, k, p_, rik, mis_kod, holod, z):
    out = []
    vh = h.get("vahitnist")
    if vh:
        if "naslidok" not in vh and vh["k_pology"] - 1 <= k < vh["k_pology"]:
            # кидок пологів — за пору ДО пологів: ознаки встигають з'явитися [zdorovya.md §4, §9Г]
            vh["naslidok"] = kydok_pologiv(h, v)
            mat, dyt, stat, p_sm = (vh["naslidok"][x] for x in ("maty", "dytyna", "stat", "shans_smerti_materi"))
            ozn = R.random() < (0.7 if mat != "жива" else 0.2)
            out.append(f"ПОЛОГИ НАСТУПНОЇ ПОРИ (кидок зараз, наперед): мати — {mat}; дитина — {dyt}, {stat} (шанс смерті матері {p_sm:.1%})")
            if ozn:
                shcho = R.choice(OZNAKY_POLOGIV)
                dodaty_oznaku(h, k, mis_kod, shcho, "вагітність", "легко", f"кидок пори (перед пологами)")
                out.append(f"ОЗНАКА НАПЕРЕД (обов'язково в тексті цієї пори): {shcho}")
        elif vh["k_pology"] <= k:
            if "naslidok" not in vh:  # пору перед пологами пропущено — кидок пологів зараз, ознак наперед уже не буде
                vh["naslidok"] = kydok_pologiv(h, v)
                out.append("УВАГА: пору перед пологами не кидали — кидок пологів зараз, без ознак наперед")
            nas = vh["naslidok"]
            zap = {"k": k, "koly": mis_kod, "dytyna": nas.get("dytyna"), "stat": nas.get("stat"), "maty": nas.get("maty"),
                   "tyazhki": nas.get("maty") in ("помирає", "тяжкі пологи, жива")}
            h.setdefault("pology", []).append(zap)
            if zap["tyazhki"] and nas.get("maty") != "помирає":
                zakripyty(h, f"тяжкі пологи ({mis_kod})")
            if nas.get("dytyna") == "мертвонароджене":
                zakripyty(h, f"дитина народилась мертвою ({mis_kod})")
            out.append(f"ПОЛОГИ ЦІЄЇ ПОРИ: мати — {nas.get('maty')}; дитина — {nas.get('dytyna')}, {nas.get('stat')}. "
                       "Живу дитину вписати в lyudy.json (ім'я — навесні, за звичаєм); мертву — у kanon.md.")
            if nas.get("maty") == "помирає":
                h["smert"] = {"koly": mis_kod, "vik": v, "prychyna": "пологи (кровотеча чи пологова гарячка)",
                              "oznaky_napered": [o["shcho"] for o in h.get("oznaky", []) if o["liniia"] == "вагітність" and k - o["k"] <= 1],
                              "dzherelo": "zdorovya.py pora (кидок пологів наперед)"}
                zakripyty(h, f"† {mis_kod} — пологи (кровотеча чи пологова гарячка)")
                out.append("МАТИ ПОМИРАЄ — запис у state/zdorovya.json → smert і в hto (lyudy.json); дописати pom у lyudy.json, kanon.md, родовід.")
            elif nas.get("maty") == "тяжкі пологи, жива":
                dodaty_oznaku(h, k, mis_kod, "тяжкі пологи — кровотеча, довго не встає", "вагітність", "тяжко", "кидок пологів")
                if R.random() < 0.15:
                    t = f"після тяжких пологів більше не понесе ({mis_kod})"
                    h["bezplidna"] = {"vid": mis_kod, "chomu": "після тяжких пологів (гарячка чи ушкодження) [МОДЕЛЬ]", "zapys": t}
                    zakripyty(h, t)
                    out.append("після тяжких пологів більше не понесе (кидок 15 %) — записано bezplidna")
            del h["vahitnist"]
        return out
    # зачаття: заміжня 16–45, не безплідна [МОДЕЛЬ: дитина приблизно раз на 2,5–3 роки, поки годує — рідше]
    if not h.get("zaminya") or h.get("bezplidna") or v is None or not (16 <= v <= 45):
        return out
    ost = max([x.get("k", -99) for x in h.get("pology", [])] + [h.get("ostanni_pology_k", -99)])
    p = 0.04 if k - ost <= 8 else 0.18
    p *= 0.6 if v >= 35 else 1.0
    p *= 0.5 if v >= 40 else 1.0
    p *= 0.8 if h.get("mitsnist") == "кволий" else 1.0
    p *= 0.7 if holod else 1.0
    p *= h.get("plidnist", 1.0)  # малоплідна (кидок минулого, journal/zdorovya_mynule.py)
    if R.random() < p:
        k_p = k + 3
        pp, rr = pora_z_indeksu(k_p)
        h["vahitnist"] = {"vid": mis_kod, "k_pology": k_p, "pology": kod_pory(pp, rr)}
        out.append(f"ЗАВАГІТНІЛА — пологи ≈{kod_pory(pp, rr)} (у тексті: помітить сама за пору-дві; кидок пологів — за пору до них)")
    return out


def rik_(R_, rik, urozhai, proba=False):
    """Річна частина (з tools/rik.py §9б): міцність змінюється, хронічне гоїться, пошесть у селі [МОДЕЛЬ, zdorovya.md §6, §9]."""
    z, ly = load(), lyudy()
    k0 = indeks("осінь", rik - 1)
    kod = f"рік {rik - 1}/{str(rik)[-2:]}"
    if kod in z["roky"] and not proba:
        print(f"Річний кидок здоров'я «{kod}» уже є — не перекидаю."); return
    for imya, h in z["lyudy"].items():
        nar, mis, pom = nar_mis(imya, z, ly)
        if (pom and pom < rik) or h.get("smert"):
            continue
        v = vik(imya, z, ly, rik)
        tyazh = tyazhka_nedavno(h, k0)
        if h.get("mitsnist") == "кволий" and not tyazh:
            p = 0.3 if (v is not None and v < 15) else 0.2
            if R_.random() < p:
                h["mitsnist"] = "звичайна"
                h.setdefault("mitsnist_istoriia", []).append(f"осінь {rik - 1}: кволий → звичайна (рік без тяжкої хвороби)")
                zakripyty(h, f"здоров'я зміцніло (осінь {rik - 1})")
                print(f"- {imya}: ЗМІЦНІВ — кволий → звичайна (рік без тяжкої хвороби)")
        elif h.get("mitsnist") == "звичайна" and v is not None and v < 25 and not tyazh and R_.random() < 0.05:
            h["mitsnist"] = "дужий"
            h.setdefault("mitsnist_istoriia", []).append(f"осінь {rik - 1}: звичайна → дужий (виріс, робота)")
            zakripyty(h, f"здоров'я міцне — виріс(ла) на роботі (осінь {rik - 1})")
            print(f"- {imya}: ЗМІЦНІВ — звичайна → дужий")
        elif h.get("mitsnist") == "кволий" and tyazh:
            print(f"- {imya}: кволий — цього року тяжко хворів, зміцніти не встиг")
        for l in khronichni(h):
            ost = max([o.get("k", -99) for o in h.get("oznaky", []) if o["liniia"] == l] + [-99])
            if k0 - ost >= 8 and R_.random() < 0.3:
                h["linii"][l].update({"khronichna": False, "vylikuvana": f"осінь {rik - 1}"})
                zakripyty(h, f"{l} — хронічне минуло (осінь {rik - 1})")
                print(f"- {imya}: хронічна «{l}» минула — два роки без ознак")
    p = 0.2 * (2 if urozhai == "поганий" else 1)
    if R_.random() < p:
        shcho, pora_, _, liniia, koho = R_.choices(POSHESTI, [x[2] for x in POSHESTI])[0]
        k = indeks(pora_, rik - 1 if pora_ in ("осінь", "зима") else rik)
        if k == k0:  # осінь цього ж року — вісті вже не встигнуть: на зиму
            pora_, k, shcho, liniia, koho = "зима", k0 + 1, "груди взимку", "груди", "старі"
        vist = R_.choice(["у Кінецьполі мруть", "чужі в селі (утікачі, перехожі)", "з Броду кажуть — там уже хворіють", "вода в криниці зацвіла"])
        n = R_.randint(1, 6)
        z["poshesti"].append({"k": k, "rik": rik, "pora": kod_pory(*pora_z_indeksu(k)), "shcho": shcho, "liniia": liniia,
                              "koho": koho, "pomre_selo": n, "vist": vist})
        print(f"ПОШЕСТЬ цього року: «{shcho}» — {kod_pory(*pora_z_indeksu(k))}, у селі помре {n} ({koho}); "
              f"пору раніше — вість: «{vist}» (шанс {p:.0%})")
    else:
        print(f"Пошесті в селі цього року нема (шанс {p:.0%}).")
    if not proba:
        z["roky"][kod] = "кинуто"
        zberehty(z)


def smert(args):
    if not args or "--rik" not in args:
        print(__doc__); sys.exit(2)
    imya = args[0]
    rik = rik_arg(args)
    vid = int(args[args.index("--vid-misiatsia") + 1]) if "--vid-misiatsia" in args else 9
    z, ly = load(), lyudy()
    if imya not in z["lyudy"] and imya not in ly:
        print(f"Нема людини «{imya}» ні в zdorovya.json, ні в lyudy.json — перевір ім'я."); sys.exit(1)
    h = z["lyudy"].setdefault(imya, {"mitsnist": "звичайна", "mitsnist_chomu": "не кидалось — заведено при смерті", "oznaky": [], "linii": {}})
    if h.get("smert") and "--proba" not in args:
        print(f"Смерть «{imya}» уже кинута ({h['smert']['koly']}: {h['smert']['prychyna']}). Не перекидати."); sys.exit(1)
    v = vik(imya, z, ly, rik)
    k_teper = indeks("осінь", rik - 1)
    print(f"=== Смерть: {imya}{'' if v is None else ', ' + str(v)} — причина з ознак (рік {rik - 1}/{str(rik)[-2:]}, від {MIS[vid]}) ===")
    vagy, chomu = {}, {}
    for l, info in h.get("linii", {}).items():
        n = sum(1 for o in h.get("oznaky", []) if o["liniia"] == l and k_teper - o.get("k", -99) <= 12)
        if n or info.get("khronichna"):
            vagy[l] = 2 * n + (3 if info.get("khronichna") else 0)
            chomu[l] = f"{n} ознак за 3 роки" + (", хронічна" if info.get("khronichna") else "")
    if v is not None and v >= 60:
        vagy["виснаження"] = vagy.get("виснаження", 0) + 2; chomu.setdefault("виснаження", "старість")
    if v is not None and v >= 45 and "серце й голова" not in vagy:
        vagy["серце й голова"] = 0.5; chomu["серце й голова"] = "без ознак — лише тло (вік)"
    if v is not None and v < 5:
        for l, w in (("живіт", 3), ("груди", 3), ("гарячка", 2)):
            vagy[l] = vagy.get(l, 0) + w; chomu.setdefault(l, "мала дитина")
    vagy["нещасний випадок"] = 1.5 if (v is not None and 15 <= v < 60) else 0.7
    chomu["нещасний випадок"] = "без ознак наперед"
    for l, w in sorted(vagy.items(), key=lambda x: -x[1]):
        print(f"  вага {w:>4}: {l} ({chomu[l]})")
    l = R.choices(list(vagy), list(vagy.values()))[0]
    prychyna = R.choice(NESHCHASNI) if l == "нещасний випадок" else PRYCHYNY_LINII.get(l, l)
    if l == "виснаження" and v is not None and v >= 60 and not any(o["liniia"] == l for o in h.get("oznaky", [])):
        prychyna = "старість: знесилів(ла), не встає, перестає їсти"
    ozn = [f"{o['koly']}: {o['shcho']}" for o in h.get("oznaky", []) if o["liniia"] == l and k_teper - o.get("k", -99) <= 12]
    poriadok = [9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8]
    k_vid = k_teper + poriadok.index(vid) // 3
    svizhi = [o for o in h.get("oznaky", []) if o["liniia"] == l and 0 <= k_vid - o.get("k", -99) <= 2]
    # місяць: пора лінії; без свіжої ознаки (за пів року) — не раніше за наступну пору, щоб нова ознака встигла в текст
    mozhna = [m for p_ in SEZON_LINII.get(l, PORY) for m in MIS_PORY[p_]] if l != "нещасний випадок" else list(MIS)
    start = poriadok.index(vid) + (0 if svizhi or l == "нещасний випадок" else 3)
    vybir = [m for m in poriadok[start:] if m in mozhna] or poriadok[start:]
    if not vybir:  # кінець року, а ознаки нема — смерть у серпні, ознака мусить бути в тексті літа
        vybir = [8]
        print("Кінець року: свіжої ознаки нема, а пори вже не лишилось — ознаку дописати в літо, перед смертю.")
    mis = R.choice(vybir)
    k_smerti = k_teper + poriadok.index(mis) // 3
    ozn = [f"{o['koly']}: {o['shcho']}" for o in h.get("oznaky", []) if o["liniia"] == l and 0 <= k_smerti - o.get("k", -99) <= 12]
    print(f"Причина: {prychyna} (лінія «{l}»)")
    print(f"Місяць: {MIS[mis]} {rik - 1 if mis >= 9 else rik}")
    if l == "нещасний випадок":
        print("Ознак наперед не треба — випадок; у тексті — обставини (робота, погода, звідки).")
    elif svizhi:
        print("Ознаки наперед (на них посилатись у розділі й «Науковому коментарі»): " + "; ".join(ozn))
    elif ozn:
        print("Давні ознаки (посилатись): " + "; ".join(ozn) + ". Свіжої нема → у порі перед смертю ОБОВ'ЯЗКОВО нова ознака: лінія знову озвалась.")
    else:
        napad = R.random() < 0.23
        print("Ознак у даних нема → ОБОВ'ЯЗКОВО показати ознаку в порі перед смертю: "
              + ("короткий напад за тиждень-два (кидок 23 %, Rothwell 2005): " + R.choice(OZNAKY_UDARU) if (l == "серце й голова" and napad)
                 else "тло й першу ознаку хвороби (що болить, з чого почалось)"))
    h["smert"] = {"koly": f"{MIS[mis]} {rik - 1 if mis >= 9 else rik}", "vik": v, "prychyna": prychyna, "liniia": l,
                  "oznaky_napered": ozn, "dzherelo": "zdorovya.py smert → journal/kydky.md"}
    if "--proba" not in args:
        zakripyty(h, f"† {h['smert']['koly']} — {prychyna}")
        zberehty(z)
        print("→ записано в state/zdorovya.json → smert і в hto (lyudy.json); дописати pom у lyudy.json, kanon.md, родовід.")


def likuvannia(args):
    if len(args) < 2 or args[1] not in ("так", "ні"):
        print(__doc__); sys.exit(2)
    z = load()
    h = z["lyudy"].get(args[0])
    tyazh = [o for o in (h or {}).get("oznaky", []) if o.get("vazhkist") == "тяжко" and not o.get("rozihrano")]
    if "--liniia" in args:
        tyazh = [o for o in tyazh if o["liniia"] == args[args.index("--liniia") + 1]]
    if not tyazh:
        print(f"У «{args[0]}» нема тяжкої ознаки, що чекає рішення."); sys.exit(1)
    tyazh[-1]["likuvannia"] = args[1]
    save(z)
    print(f"{args[0]}: «{tyazh[-1]['shcho']}» ({tyazh[-1]['koly']}) — лікували: {args[1]}")


def stan(args):
    z, ly = load(), lyudy()
    for imya, h in z["lyudy"].items():
        if args and args[0] not in imya:
            continue
        print(f"■ {imya} — {h.get('mitsnist')}" + (f" ({h['mitsnist_chomu']})" if h.get("mitsnist_chomu") else ""))
        if h.get("smert"):
            s = h["smert"]; print(f"   † {s['koly']}, {s.get('vik')}: {s['prychyna']}; ознаки наперед: {s.get('oznaky_napered') or 'нема в книзі'}")
        for l, i in h.get("linii", {}).items():
            print(f"   лінія {l}: {'ХРОНІЧНА' + ' з ' + i.get('vid', '?') if i.get('khronichna') else 'не хронічна'}")
        for o in h.get("oznaky", [])[-6:]:
            print(f"   · {o['koly']}: {o['shcho']} [{o['liniia']}, {o.get('vazhkist')}]")
        if h.get("vahitnist"):
            print(f"   вагітна з {h['vahitnist']['vid']}, пологи ≈{h['vahitnist']['pology']}")
        for t in h.get("nazavzhdy", []):
            print(f"   назавжди: {t}")
        if imya in z.get("mynule", {}):
            print(f"   роки без дітей {z['mynule'][imya]['roky']}: {z['mynule'][imya]['chomu']}")
        if h.get("pology"):
            print(f"   пологи: " + "; ".join(f"{x['koly']} — {x.get('dytyna')}" for x in h["pology"]))


def perevir():
    z, ly = load(), lyudy()
    bad = [i for i in z["lyudy"] if i not in ly and "nar" not in z["lyudy"][i]]
    for imya, h in z["lyudy"].items():
        assert h.get("mitsnist") in MITSNIST, f"{imya}: mitsnist"
        for o in h.get("oznaky", []):
            assert o["liniia"] in LINII, f"{imya}: лінія {o['liniia']}"
    d = json.loads(FL.read_text(encoding="utf-8"))
    vsi = {p["imya"]: p for p in d["lyudy"] + d.get("bez_viku", [])}
    zgub = [f"{i}: {t}" for i, h in z["lyudy"].items() if i in vsi for t in h.get("nazavzhdy", []) if t not in vsi[i].get("hto", "")]
    bezp = [i for i, h in z["lyudy"].items() if h.get("bezplidna") and h["bezplidna"].get("zapys") not in h.get("nazavzhdy", [])]
    bez_ly = [i for i, h in z["lyudy"].items() if h.get("nazavzhdy") and i not in vsi]
    ne = z.get("ne_vidstezhuiutsia", {})
    bez_zd = [i for i, p in vsi.items() if i not in z["lyudy"] and i not in ne and not mertvyi(p)]
    print("zdorovya.json: людей", len(z["lyudy"]), "; без запису в lyudy.json і без nar:", bad or "нема")
    print("назавжди (заборони, хронічне, пологи, смерть) — у hto lyudy.json:", "усе на місці" if not zgub else "ЗГУБЛЕНО:")
    for r in zgub:
        print(f"   {r}   ← повернути в hto (`zdorovya.py perevir --dopysaty`)")
    for i in bezp:
        print(f"   {i}: bezplidna без запису в nazavzhdy (поле zapys) — дописати")
    for i in bez_ly:
        print(f"   {i}: має «назавжди», але нема в lyudy.json — завести людину, інакше записи нікуди не потраплять")
    if "--dopysaty" in sys.argv:
        for r in zapysaty_v_lyudy(z):
            print(f"→ дописано: {r}")
        zgub = []
    print("живі учасники без запису здоров'я:", "нема" if not bez_zd else ", ".join(bez_zd)
          + " — `zdorovya.py zavesty` (міцність кидком, ознаки з книги) або в ne_vidstezhuiutsia з причиною")
    if bad or zgub or bezp or bez_ly or bez_zd:
        sys.exit(1)


def peredperevirka(c, rest):
    if "--rik" not in rest or not rest or (c == "pora" and rest[0] not in PORY):
        print(__doc__); sys.exit(2)
    if "--proba" in rest:
        return
    z = load()
    if c == "pora":
        kod = kod_pory(rest[0], rik_arg(rest))
        if kod in z["pory"]:
            print(f"Пора «{kod}» уже кинута ({z['pory'][kod]}). Не перекидати."); sys.exit(1)
    else:
        h = z["lyudy"].get(rest[0])
        if h and h.get("smert"):
            print(f"Смерть «{rest[0]}» уже кинута ({h['smert']['koly']}: {h['smert']['prychyna']}). Не перекидати."); sys.exit(1)
        if not h and rest[0] not in lyudy():
            print(f"Нема людини «{rest[0]}» ні в zdorovya.json, ні в lyudy.json — перевір ім'я."); sys.exit(1)


def knyha(args):
    if not args or any(k not in args for k in ("--pora", "--rik", "--koly", "--shcho", "--liniia", "--vazhkist")):
        print(__doc__); sys.exit(2)
    imya = args[0]
    v = lambda k: args[args.index(k) + 1]
    p_, liniia, vazh = v("--pora"), v("--liniia"), v("--vazhkist")
    if p_ not in PORY or liniia not in LINII or vazh not in ("легко", "тяжко"):
        print(f"пора — {PORY}; лінія — {LINII}; важкість — легко|тяжко"); sys.exit(2)
    z = load()
    h = z["lyudy"].get(imya)
    if not h:
        print(f"«{imya}» нема в zdorovya.json — спершу zavesty."); sys.exit(1)
    koly, shcho = v("--koly"), v("--shcho")
    if any(o.get("koly") == koly and o.get("shcho") == shcho for o in h.get("oznaky", [])):
        print(f"{imya}: {koly} — {shcho} уже записано."); return
    zvidky = "книга" + (f", розд. {v('--rozdil')}" if "--rozdil" in args else "")
    dod = dodaty_oznaku(h, indeks(p_, rik_arg(args)), koly, shcho, liniia, vazh, zvidky)
    o = h["oznaky"][-1]
    o["rozihrano"] = True  # написане в главі — не кидок і не «попереду»
    if "--sezonna" in args:
        o["sezonna"] = True
    zberehty(z)
    print(f"→ {imya}: {koly} — {shcho} [{liniia}, {vazh}{', сезонна' if o.get('sezonna') else ''}]{dod}")


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(2)
    c, rest = a[0], a[1:]
    if c == "stan":
        stan(rest)
    elif c == "perevir":
        perevir()
    elif c == "likuvannia":
        likuvannia(rest)
    elif c == "knyha":
        knyha(rest)
    elif c == "zavesty":
        if rest and rest[0] in load()["lyudy"]:
            print(f"«{rest[0]}» уже має запис здоров'я — не перекидати."); sys.exit(1)
        if "--proba" in rest:
            zavesty(rest); return
        import kydky_log
        t = kydky_log.start()
        try:
            zavesty(rest)
        finally:
            kydky_log.finish(t)
    elif c in ("pora", "smert"):
        peredperevirka(c, rest)  # помилки й повтори — до журналу кидків, щоб відмова не писалась як кидок
        if "--proba" in rest:
            (pora if c == "pora" else smert)(rest)
            return
        import kydky_log
        t = kydky_log.start()
        try:
            (pora if c == "pora" else smert)(rest)
        finally:
            kydky_log.finish(t)
    else:
        print(__doc__); sys.exit(2)


if __name__ == "__main__":
    main()
