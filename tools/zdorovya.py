#!/usr/bin/env python3
"""Здоров'я людей — сезонний кидок, пологи, пошесті, причина смерті з ознак
(doslidzhennya/zdorovya.md §9; вказівка Дена 13.12.2026: «кожна хвороба й смерть — з видимою причиною
й ознаками наперед»; «кволий може одужати, а хто захворів і не лікувався — став хронічно хворий, може здати»).

  python3 tools/zdorovya.py stan [ім'я]                       — стан здоров'я (state/zdorovya.json)
  python3 tools/zdorovya.py pora <осінь|зима|весна|літо> --rik N --pohoda "<погода пори з аркуша>" [--holod] [--proba]
        кидок пори для двору й близької рідні: ознаки по лініях, вагітність, пологи (кидок пологів —
        за пору ДО пологів, щоб ознаки встигли з'явитися в тексті), ризик удару/серця 45+ з ознакою наперед.
        --holod — рушій показав нестачу їжі цієї пори (yadro.py «тиск»). Один раз на пору (повтор відмовить).
        --pohoda — погода пори з аркуша року (rik.py §2): люта чи м'яка зима, дощова осінь, велика вода — груди частіше;
        суховій — живіт [POHODA_ZDOROVYA]; у середньому за роки частота та сама. Аркуш друкує команди з погодою.
        Без --pohoda рушій бере погоду пори з аркуша року в journal/kydky.md; іншої, ніж в аркуші, не приймає.
  python3 tools/zdorovya.py likuvannia <ім'я> <так|ні> [--liniia L] — чи лікували/відлежали тяжку ознаку
        (останню, або останню на лінії L, коли тяжких кілька)
        (рішення персонажів у циклі). «ні» → великий шанс хронічної лінії на наступній порі.
  python3 tools/zdorovya.py smert <ім'я> --pora P --rik N
        кидок пори (`pora`, з осені 386) дав «ПОМИРАЄ ЦІЄЇ ПОРИ»: причина — з ліній ознак людини; місяць — у цій порі,
        не раніше за ознаку цієї пори; без свіжої ознаки — останній місяць пори, а ознака — на її початку. --rik — як у `pora`.
  python3 tools/zdorovya.py smert <ім'я> --rik N [--vid-misiatsia M]
        (до осені 386) аркуш року (tools/rik.py N — вересень N−1 … серпень N) дав «ПОМИРАЄ»: причина — з ліній ознак людини;
        місяць — так, щоб ознака була в тексті раніше. M — перший місяць, який ще не написаний (за замовчуванням вересень).
  python3 tools/zdorovya.py imya "<Немовля (…)>" <Ім'я>
        немовля дістало ім'я (спершу imena.py): перейменувати запис у zdorovya.json і lyudy.json.
  Смерть з осені 386 (цикл 387) кидається в `pora` кожному з записом здоров'я — ПІСЛЯ ознак і пологів цієї пори:
        річний шанс за віком (svit.shans_smerti) × множник людини, розкладений на 4 пори з вагою пори (zdorovya.md §11).
        Жива дитина з пологів одразу дістає запис («Немовля (…)») і кидок першого місяця.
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
import kalendar  # noqa: E402
import naslidky as NASL  # noqa: E402  голод і холод минулої пори (29.12.2026)
FZ = ROOT / "state" / "zdorovya.json"
FL = ROOT / "state" / "lyudy.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

R = random.Random()
PORY = list(kalendar.PORY)
MIS_PORY = kalendar.PORY
MIS = kalendar.MIS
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
# Пошесть: (що, пора, вага, лінія, кого б'є, вікові межі [від, до), шанс померти кожному з групи = частка хворих × смертність хворих).
# [МОДЕЛЬ, doslidzhennya/kydky-shansy.md §5.4 п. 3]: кір на Фарерах 1846 — захворіли ≈6100 з 7782, померло 102 (Panum);
# у голодних громадах смертність кору серед дітей бувала 10 % і вище; дифтерія до сироватки — помирала третина–половина хворих
# (потребує перевірки); кишкова й грудна — з тієї ж логіки. Число померлих виходить із того, скільки в селі таких людей.
POSHESTI = [("кишкова", "літо", 40, "живіт", "діти 1–4 і старі", ((1, 5), (60, 200)), 0.15),
            ("гарячка з висипом", "весна", 20, "гарячка", "діти", ((0, 15),), 0.09),
            ("горло й задуха в дітей", "осінь", 20, "груди", "діти", ((1, 15),), 0.06),
            ("груди взимку", "зима", 20, "груди", "старі", ((60, 200),), 0.12)]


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


def yidtsi():
    """Хто їсть із комори двору оповідача (mayno.json selo.yidtsi). Голод пори (--holod) — лише їм:
    зерно скінчилось у Гайниній коморі, а не в селі, дворі reiks чи далекої рідні (перевірка 15.12.2026)."""
    m = json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8"))
    return set(m["selo"].get("yidtsi") or [])


def mertvyi(p, h=None, rik=None):
    """Чи людина мертва: pom (до року rik), smert у zdorovya.json, mertvyi у записі або «†» на початку запису hto
    (на початку тексту чи після «; » / «, »). «Дочка † серп. 368» — це про дочку, не про саму людину."""
    if p.get("pom") and (rik is None or p["pom"] <= rik):
        return True
    if (h or {}).get("smert") or (h or {}).get("pomre_pory") or p.get("mertvyi"):  # «ПОМИРАЄ» з кидка пори — уже мертвий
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
    return kalendar.vik(nar, mis, rik)


def rik_pory(pora, rik):
    """--rik N — рік, у якому починається пора: осінь 385, зима 385 (=385/86), весна 386, літо 386 → рік календаря для віку."""
    return rik + 1 if pora == "зима" else rik


def pohoda_arkusha(rik_ark):
    """Погода чотирьох пір з аркуша року rik_ark (journal/kydky.md, розділ «── N. Погода …»): {пора: текст}; нема — {}."""
    f = ROOT / "journal" / "kydky.md"
    if not f.exists():
        return {}
    tekst = f.read_text(encoding="utf-8")
    blok = tekst.split(f"серпень {rik_ark} ════")  # з 384 аркуш — вересень–серпень
    if len(blok) < 2:
        blok = tekst.split(f"вересень {rik_ark} ════")  # до 383 — жовтень–вересень
    if len(blok) < 2:
        return {}
    pohoda, tut = {}, False
    for ryadok in blok[1].splitlines():  # чинний — ПЕРШИЙ аркуш року (повтор — порушення, tools/arkush.py)
        if ryadok.startswith("── "):
            if tut:
                break
            tut = "Погода" in ryadok
        elif tut:
            for p_ in PORY:
                if ryadok.startswith(f"{p_}: "):
                    pohoda[p_] = ryadok[len(p_) + 2:]
    return pohoda


def komanda_pory(p_, rik):
    """Команда кидка пори — з погодою пори з аркуша року, якщо аркуш уже є."""
    ph = pohoda_arkusha(rik_tsyklu(p_, rik)).get(p_)
    return f"python3 tools/zdorovya.py pora {p_} --rik {rik}" + (f' --pohoda "{ph}"' if ph else "")


def rik_tsyklu(pora, rik):
    """Рік аркуша (tools/rik.py N: вересень N−1 … серпень N), до якого належить пора: осінь і зима 386 → 387, весна й літо 387 → 387."""
    return rik + 1 if pora in ("осінь", "зима") else rik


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
    """Множник до шансу смерті за віком на рік rik (вересень rik−1 … серпень rik): міцність, хронічні лінії,
    тяжка хвороба за останній рік, голод [МОДЕЛЬ, §9В]. Пора рахує те саме через mnozhnyk_h (з ознаками цієї пори)."""
    try:
        z = load()
    except FileNotFoundError:
        z = {"lyudy": {}}
    h = z["lyudy"].get(imya)
    if not h:
        return (1.2, "поганий урожай ×1,2") if holod else (1.0, "")
    return mnozhnyk_h(h, indeks("осінь", rik - 1), holod)


def mnozhnyk_h(h, k0, holod=False):
    """k0 — індекс пори, ДО якої дивимось назад: ознаки пір k0−4 … k0−1 (для пори k — передати k+1, тоді ознаки цієї пори рахуються)."""
    m, chomu = 1.0, []
    if h.get("mitsnist") == "кволий":
        m *= 1.5; chomu.append("кволий ×1,5")
    elif h.get("mitsnist") == "дужий":
        m *= 0.7; chomu.append("дужий ×0,7")
    for l in khronichni(h)[:2]:
        m *= 1.3; chomu.append(f"хронічна «{l}» ×1,3")
    if any(o["liniia"] == "серце й голова" and 0 < k0 - o.get("k", -99) <= 4 for o in h.get("oznaky", [])):
        m *= 1.3; chomu.append("ознака серця чи удару за рік ×1,3")
    if tyazhka_nedavno(h, k0):
        m *= 1.3; chomu.append("тяжко хворів за рік ×1,3")
    if holod:
        m *= 1.2; chomu.append("голод чи поганий урожай ×1,2")
    return m, ", ".join(chomu)


# Смерть — кидком пори, ПІСЛЯ ознак цієї пори (з циклу 387, тобто з осені 386; до того — аркуш року rik.py §8–9).
# Річний шанс за віком (svit.shans_smerti) × множник людини → шанс пори q_п = 1 − (1 − q)^¼ × вага пори [МОДЕЛЬ, zdorovya.md §2, §5, §11].
SMERT_PO_PORAKH_Z = 387
PERSHA_PORA = 4 * 385 + 2  # весна 386 — перша пора з кидком `pora`; далі жодну не пропускати (indeks("весна", 386))
VAHA_PORY = {  # середнє 1,0: річна смертність та сама, лише розкладена по порах
    "діти": {"осінь": 0.94, "зима": 1.0, "весна": 0.94, "літо": 1.12},   # до 15: літо — кишкові (губернії України: ≈28 % смертей немовлят улітку, ≈25 % узимку — Natkhov & Vasilenok 2022)
    "дорослі": {"осінь": 0.95, "зима": 1.05, "весна": 1.1, "літо": 0.9},  # 15–49: м'якше, ніж у старших [МОДЕЛЬ]
    "50+": {"осінь": 0.95, "зима": 1.1, "весна": 1.15, "літо": 0.8},      # сільська Англія: пік у березні, найменше в липні (Wrigley & Schofield 1981)
}
# Немовля [МОДЕЛЬ, zdorovya.md §11]: доіндустріальна Австрія 1630–1908 — 28,6 % до року, з них 9,9 % у перший місяць
# (≈35 % смертей немовлят). Отже: перший місяць — кидок при народженні 0,35 × 0,27 ≈ 0,095; решта першого року —
# 1 − (1 − 0,27)/(1 − 0,095) ≈ 0,19 на рік, розкладено на 4 пори після народження; основа 0,145, бо зверху множник хвороб і пошесті.
NEONAT = 0.095
NEMOVLYA_RIK = 0.145  # з хворобами пори й пошестями дає ≈19 % — разом до року ≈27 % (симуляція 14.12.2026: tools/symuliatsiia_zdorovya.py, 6×4000)
# Мати 16–45 заміжня: таблиця віку вже містить смерть від пологів, а рушій кидає її окремо (kydok_pologiv).
# Щоб не рахувати двічі — з річного шансу віднімається власна частка пологів рушія [МОДЕЛЬ, з частоти пологів і шансу смерті при них]:
MATERYNSKA_CHASTKA = ((35, 0.006), (40, 0.011), (46, 0.007))  # симуляція пологів рушія (рев'ю 14.12.2026, 4000 жінок): 16–34 — 0,6 %, 35–39 — 1,1 %, 40–45 — 0,7 % на рік; нижче 0,7 % на рік не опускається


def mis_vid_narodzhennia(nar, mis, p_, rik):
    """Скільки повних місяців від народження до середнього місяця пори (для малих, заведених до рушія немовлят)."""
    if nar is None:
        return None
    m = MIS_PORY[p_][1]
    r_m = rik + 1 if (p_ == "зима" and m < 9) else rik
    return (r_m * 12 + m) - (nar * 12 + (mis or 1))


# Вирівнювання множників смерті [kydky-shansy.md §5.4 п. 2]: множник людини (кволий, хронічне, тяжко хворів, голод) у середньому
# більший за 1, тож без поділу смертність ішла б вище таблиці. Ділимо на середній множник віку — з симуляції рушія
# (tools/symuliatsiia_zdorovya.py, 6 прогонів по 4000 людей від народження до 90, усі ознаки, погода, голод і пошесті;
# 14.12.2026): дорослі 15–89 — у межах ±4 % від таблиці; діти 1–14 — ±12 %, бо пошесть рідка й б'є гуртом.
# Тоді в середньому — таблиця, а слабкий і хворий помирає частіше за міцного. Змінив шанси ознак чи хронічного — прогнати знову.
NORMA_SMERTI = ((5, 1.3), (15, 1.2), (40, 1.09), (50, 1.05), (60, 1.23), (70, 1.47), (200, 1.64))


def norma_smerti(v):
    if v is None:
        return 1.0
    return next(n for do, n in NORMA_SMERTI if v < do)


def vik_pory(h, v, k, mis_vik=None):
    """Вік, яким рахує кидок пори: з пір від народження (рушій), для малої дитини — з місяців, інакше березневий v.
    Той самий вік і для шансу смерті, і для ознак, і для того, чи пошесть б'є цю групу."""
    if h.get("k_nar") is not None:
        return 0 if k - h["k_nar"] <= 4 else (k - h["k_nar"]) // 4  # перші 4 пори — немовля, як у shans_smerti_pory
    if mis_vik is not None and 0 <= mis_vik < 60:
        return mis_vik // 12
    return v


def shans_smerti_pory(h, v, p_, k, holod=False, mis_vik=None, maty_pomerla=False, posh=(), v_seli=True, toi_holod=0.0, toi_kholod=0.0):
    """Шанс померти цієї пори й чому. v — вік у роках (за березневим правилом); немовля, заведене рушієм, — за порами
    від народження; мала дитина без k_nar — за місяцями від народження (mis_vik), бо березневе правило тримає «вік 0» до 20 місяців."""
    from svit import shans_smerti
    chomu = []
    k_nar = h.get("k_nar")
    if k_nar is None and mis_vik is not None and 0 <= mis_vik < 60:
        v = mis_vik // 12
        if v == 0:
            k_nar = k - max(mis_vik // 3, 1)  # немовля до рушія: перший місяць уже прожило — решта року як у немовляти
    if k_nar is not None and k - k_nar <= 4:
        if k <= k_nar:
            return 0.0, "пора народження — перший місяць кинуто при пологах"
        q = NEMOVLYA_RIK; chomu.append(f"немовля, {k - k_nar}-а пора від народження: {NEMOVLYA_RIK:.0%} на рік без першого місяця")
        if maty_pomerla:
            q = min(q * 2, 0.9); chomu.append("мати померла — треба мамка ×2")
    else:
        if h.get("k_nar") is not None:
            v = (k - h["k_nar"]) // 4
        if v_seli:  # у селі пошесть кидається окремо — шанс за віком без її частки
            q = shans_bez_poshestei(v) if v is not None else shans_smerti(v)
            chomu.append(f"вік {v if v is not None else '?'}: {q:.1%} на рік (без пошестей — вони окремо)")
        else:  # поза селом пошесть села не б'є — таблиця ціла (у ній і пошесті тих місць)
            q = shans_smerti(v)
            chomu.append(f"вік {v if v is not None else '?'}: {q:.1%} на рік (не в селі — повна таблиця)")
    if h.get("zaminya") and not h.get("bezplidna") and v is not None and 16 <= v <= 45:
        for do, dp in MATERYNSKA_CHASTKA:
            if v < do:
                q2 = max(q - dp, 0.007)
                chomu.append(f"мінус частка пологів {q - q2:.1%} (пологи кидаються окремо)"); q = q2
                break
    m, ch = mnozhnyk_h(h, k + 1, holod)
    nema_nemovlia = not (k_nar is not None and k - k_nar <= 4)
    if nema_nemovlia and norma_smerti(v) != 1.0:
        m /= norma_smerti(v)
        ch = (ch + ", " if ch else "") + f"вирівняно на середнє віку ÷{norma_smerti(v):g}"
    if ch:
        chomu.append(ch)
    # нестача, що лишилась із минулої пори (naslidky.py): до ×1,5 голод, до ×1,2 холод; ×1,2 --holod тут не подвоювати
    n_h = max(1 + NASL.SMERT_HOLOD * toi_holod, 1.2 if holod else 1.0) / (1.2 if holod else 1.0)
    for n_, sl in ((n_h, "голодна минула пора"), (1 + NASL.SMERT_KHOLOD * toi_kholod, "холодна хата минулої пори")):
        if n_ > 1:
            m *= n_
            chomu.append(f"{sl} ×{n_:.2f}".replace(".", ","))
    q_rik = min(q * m, 0.95)
    hrupa = "діти" if (v is not None and v < 15) or (k_nar is not None and k - k_nar <= 4) else "50+" if (v is not None and v >= 50) else "дорослі"
    w = VAHA_PORY[hrupa][p_]
    chomu.append(f"пора «{p_}» ×{w:g}")
    q_p = (1 - (1 - q_rik) ** 0.25) * w
    for x in posh:
        if v_hrupi(v, x.get("hrupa", [])):
            q_p = 1 - (1 - q_p) * (1 - x["p_smerti"])
            chomu.append(f"пошесть «{x['shcho']}» — {x['p_smerti']:.0%} кожному з групи")
    return q_p, "; ".join(chomu)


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
    # хронічна: дві ТЯЖКІ ознаки лінії за рік (4 пори) або три за три роки (12 пір) [МОДЕЛЬ, zdorovya.md §9Б];
    # рани, вагітність і сезонні ознаки не рахуються. Легкі не рахуються (з 14.12.2026): симуляція рушія
    # (tools/symuliatsiia_zdorovya.py) показала, що від звичайного зимового кашлю хронічними ставали ⅔ дітей і 9 з 10 старих.
    tsi = [x for x in h["oznaky"] if x["liniia"] == liniia and not x.get("sezonna") and x.get("vazhkist") == "тяжко"]
    za_rik = [x for x in tsi if k - x.get("k", -99) <= 4]
    za_try = [x for x in tsi if k - x.get("k", -99) <= 12]
    if (len(za_rik) >= 2 or len(za_try) >= 3) and not l.get("khronichna") and liniia not in ("рана", "вагітність"):
        chomu = "дві тяжкі ознаки за рік" if len(za_rik) >= 2 else "три тяжкі ознаки за три роки"
        l["khronichna"] = True; l["vid"] = koly; l["chomu"] = chomu
        zakripyty(h, f"{liniia} — хронічне ({koly})")
        return f" → лінія стала ХРОНІЧНОЮ ({chomu})"
    return ""



# Вік у ознаках пори [МОДЕЛЬ, doslidzhennya/kydky-shansy.md §5.4; Hinde et al. 2022: старі хворіють у 5–9 разів довше]:
# частота — до 5 ×1,5, 50–59 ×1,3, 60+ ×1,6; тяжкість — +0,1 дітям і 50–59, +0,2 з 60.
def vik_oznak(v):
    """(множник частоти ознак, додаток до шансу «тяжко») за віком."""
    if v is None:
        return 1.0, 0.0
    if v < 5:
        return 1.5, 0.1
    if v >= 60:
        return 1.6, 0.2
    if v >= 50:
        return 1.3, 0.1
    return 1.0, 0.0


# Погода пори → лінії здоров'я [МОДЕЛЬ, kydky-shansy.md §5.4 п. 4]: (слово з погоди аркуша, лінія, множник).
# Ділиться на середнє за ймовірностями погоди (rik.POHODA), тож у середньому частота ознак та сама — погода лише перерозподіляє.
POHODA_ZDOROVYA = {
    "зима": [("люта", "груди", 1.3), ("м'яка", "груди", 1.3)],
    "осінь": [("дощова", "груди", 1.2)],
    "весна": [("велика вода", "груди", 1.2), ("велика вода", "гарячка", 1.2)],
    "літо": [("суховій", "живіт", 1.25)],
}


def pohoda_mnozhnyk(p_, pohoda, liniia):
    """Множник ознак лінії від погоди пори; без погоди (не передали) — 1,0, як у середньому."""
    if not pohoda:
        return 1.0
    def syryi(tekst):
        m = 1.0
        for slovo, l, f in POHODA_ZDOROVYA.get(p_, []):
            if l == liniia and slovo in tekst:
                m *= f
        return m
    from rik import POHODA  # тут, не вгорі: rik.py сам імпортує цей модуль
    vsi = sum(w for _, w in POHODA[p_])
    serednie = sum(syryi(t) * w for t, w in POHODA[p_]) / vsi
    return syryi(pohoda) / serednie


def oznaky_pory(h, v, p_, k, mis_kod, kod, holod, posh, pohoda=None, toi_holod=0.0, toi_kholod=0.0):
    """Кроки 0–1 кидка пори для однієї людини: тяжкі ознаки минулих пір → хронічне чи ні; нові ознаки пори
    (міцність, вік, голод, хронічна лінія, пошесть, погода). Повертає рядки для друку; h змінює."""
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
    f_v, t_v = vik_oznak(v)
    for shcho, liniia, base, dlia, f_h in TABL[p_]:
        if not komu(dlia, v):
            continue
        p = base * f_m * f_v * (f_h if holod else 1 + (f_h - 1) * toi_holod) * pohoda_mnozhnyk(p_, pohoda, liniia)
        p *= 1 + toi_kholod * NASL.KHOLOD_LINII.get(liniia, 0)  # холодна хата минулої пори
        if liniia in khronichni(h):
            p *= 2
        if any(x["liniia"] == liniia for x in posh):
            p *= 3
        if R.random() < min(p, 0.8):
            p_t = {"кволий": 0.25, "дужий": 0.08}.get(h.get("mitsnist"), 0.15) + t_v
            vazh = "тяжко" if R.random() < p_t else "легко"
            dod = dodaty_oznaku(h, k, mis_kod, shcho, liniia, vazh, f"кидок пори {kod}")
            # хронічна лінія + нова ознака → може «здати» (вказівка Дена)
            if liniia in khronichni(h) and not dod and R.random() < 0.25 and h.get("mitsnist") != "кволий":
                stara = h["mitsnist"]; h["mitsnist"] = MITSNIST[MITSNIST.index(stara) - 1]
                h.setdefault("mitsnist_istoriia", []).append(f"{mis_kod}: {stara} → {h['mitsnist']} (хронічна «{liniia}»)")
                dod += f" → ЗДАВ: міцність {stara} → {h['mitsnist']}"
                zakripyty(h, f"здоров'я здало ({mis_kod}, хронічне: {liniia})")
            ryadky.append(f"{shcho} [{liniia}] — {vazh}" + (" — ЛІКУВАТИ ЧИ НІ: рішення в циклі, `zdorovya.py likuvannia`" if vazh == "тяжко" else "") + dod)
    return ryadky


def oznaka_udaru(h, v, p_, k, mis_kod, kod):
    ryadky = []
    # 2. удар і серце 45+: спершу ознака наперед [Rothwell 2005, zdorovya.md §7]
    if v is not None and v >= 45:
        p = 0.01 if v < 55 else 0.02 if v < 65 else 0.03
        p *= 1.5 if p_ == "зима" else 1.0
        p *= 1.5 if h.get("linii", {}).get("серце й голова") else 1.0
        if R.random() < p:
            shcho = R.choice(OZNAKY_UDARU)
            dod = dodaty_oznaku(h, k, mis_kod, shcho, "серце й голова", "легко", f"кидок пори {kod} (ризик удару)")
            ryadky.append(f"ОЗНАКА НАПЕРЕД (удар/серце): {shcho}" + dod)
    return ryadky

def pora(args):
    if len(args) < 1 or args[0] not in PORY or "--rik" not in args:
        print(__doc__); sys.exit(2)
    p_ = args[0]
    rik = rik_arg(args)
    holod, proba = "--holod" in args, "--proba" in args
    if "--pohoda" in args and (args.index("--pohoda") + 1 >= len(args) or args[args.index("--pohoda") + 1].startswith("--")):
        print("--pohoda без тексту: --pohoda \"<погода пори з аркуша року>\""); sys.exit(2)
    pohoda = args[args.index("--pohoda") + 1] if "--pohoda" in args else None
    z_arkusha = pohoda_arkusha(rik_tsyklu(p_, rik)).get(p_)
    if pohoda is None:
        pohoda = z_arkusha  # не передали — беремо з аркуша року
    elif z_arkusha and pohoda.strip() != z_arkusha.strip():
        print(f"Погода «{pohoda}» не та, що в аркуші року ({p_}: «{z_arkusha}»). Погоду не перекидати — взяти з аркуша."); sys.exit(1)
    z, ly = load(), lyudy()
    kod, k = kod_pory(p_, rik), indeks(p_, rik)
    if kod in z["pory"] and not proba:
        print(f"Пора «{kod}» уже кинута ({z['pory'][kod]}). Не перекидати."); sys.exit(1)
    rv = rik_pory(p_, rik)
    mis_kod = f"{MIS[MIS_PORY[p_][1]]} {rv if p_ != 'осінь' else rik}"
    print(f"=== Здоров'я, {kod}{' — ПРОБА, не кидок' if proba else ''}{' — ГОЛОД' if holod else ''} ===")
    if pohoda:
        zsuv = [f"{l} ×{pohoda_mnozhnyk(p_, pohoda, l):.2f}" for l in sorted({l for _, l, _ in POHODA_ZDOROVYA.get(p_, [])})]
        print(f"Погода пори: {pohoda} → " + ", ".join(zsuv))
    else:
        print("Погоди пори нема ні в команді, ні в аркуші року (journal/kydky.md) — ознаки як у середньому.")
    posh = [x for x in z.get("poshesti", []) if x.get("k") == k]
    posh_napered = [x for x in z.get("poshesti", []) if x.get("k") == k + 1]
    for x in posh_napered:
        print(f"ВІСТЬ НАПЕРЕД (обов'язково в тексті цієї пори): {x['vist']} — наступної пори пошесть «{x['shcho']}»")
    for x in posh:
        if x.get("vist_tiiei_pory"):
            print(f"ВІСТЬ НА ПОЧАТКУ ЦІЄЇ ПОРИ (обов'язково в тексті перед хворобами): {x['vist']}")
        print(f"ПОШЕСТЬ у селі цієї пори: «{x['shcho']}» — з безіменних помре {x['pomre_selo']} ({x['koho']}); у мешканців села ознаки ×3"
              + (f", смерть — {x['p_smerti']:.0%} кожному з групи" if "p_smerti" in x else "")
              + "; далекої рідні й двору reiks пошесть не торкається")
    holod_khto = yidtsi() if holod else set()
    if holod:
        if not holod_khto:
            print("У mayno.json нема selo.yidtsi (хто їсть із комори) — голод не кидаю нікому. Впиши й кинь знову."); sys.exit(1)
        print("Голод — лише тим, хто їсть із комори двору: " + ", ".join(sorted(holod_khto))
              + "; решта (село, двір reiks, далека рідня) — без голоду: їхня комора не рахується")
    # що лишилось незакритим минулої пори, те вертається тепер (рішення Дена 29.12.2026, «Помірно»)
    mm, yid = json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8")), yidtsi()
    pop = NASL.poperednia(f"«{p_}» {rik}")
    toi = (NASL.holod(mm, f"«{p_}» {rik}"), NASL.kholod(mm, f"«{p_}» {rik}"))
    for x_, sl_ in zip(toi, ("голод", "холод у хаті")):
        if x_:
            print(f"Минула пора {pop}: {sl_} — незакрито ≈{x_:.0%} потреби; хворіють і слабнуть ті, хто живе з комори двору")
    import svit
    v_seli = set(svit.zhyvi_v_seli(rik=rik_pory(p_, rik)))
    zhyvi = []
    for imya, h in z["lyudy"].items():
        nar, mis, pom = nar_mis(imya, z, ly)
        if (pom and pom <= rv) or h.get("smert") or h.get("pomre_pory") or (nar is not None and nar > rv):
            continue
        zhyvi.append(imya)
    smert_tut = rik_tsyklu(p_, rik) >= SMERT_PO_PORAKH_Z
    print("Смерть — кидок цієї пори кожному, ПІСЛЯ ознак і пологів (шанс за віком і здоров'ям, розкладений на пори)."
          if smert_tut else f"Смерть цього року — з аркуша року (tools/rik.py {rik_tsyklu(p_, rik)} §8–9); по порах — з осені {SMERT_PO_PORAKH_Z - 1}.")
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
        nar_, mis_, _ = nar_mis(imya, z, ly)
        mis_vik = mis_vid_narodzhennia(nar_, mis_, p_, rik)
        vk = vik_pory(h, v, k, mis_vik)  # березневе правило тримає «0» до 20 місяців — кидок рахує справжнім віком
        posh_l = posh if imya in v_seli else []  # пошесть — у селі; хто далеко, того не б'є
        holod_i = imya in holod_khto  # голод — лише тим, хто їсть із комори двору
        ryadky = oznaky_pory(h, vk, p_, k, mis_kod, kod, holod_i, posh_l, pohoda, *(toi if imya in yid else (0.0, 0.0)))
        ryadky += oznaka_udaru(h, vk, p_, k, mis_kod, kod)
        # 3. вагітність і пологи
        ryadky += vahitnist(h, imya, v, k, p_, rik, mis_kod, holod_i, z)
        # 4. смерть пори — після ознак і пологів, щоб хвороба цієї пори вже рахувалась (вказівка Дена 14.12.2026)
        smert_kyd = ""
        if smert_tut and not h.get("smert"):
            hm = z["lyudy"].get(h.get("maty") or "", {})
            q, chomu = shans_smerti_pory(h, v, p_, k, holod_i, mis_vik,
                                         bool(hm.get("smert") or hm.get("pomre_pory")), posh_l, imya in v_seli, *(toi if imya in yid else (0.0, 0.0)))
            kyd = R.random()  # число кидка — у журнал, щоб смерть (і не-смерть) можна було перевірити
            smert_kyd = f" (смерть: шанс {q:.2%}, кидок {kyd:.4f})"
            if kyd < q:
                h["pomre_pory"] = {"k": k, "pora": kod, "shans": round(q, 4), "kydok": round(kyd, 6)}
                ryadky.append(f"ПОМИРАЄ ЦІЄЇ ПОРИ (шанс {q:.2%}, кидок {kyd:.4f}: {chomu}) — причину й місяць дає "
                              f"`zdorovya.py smert \"{imya}\" --pora {p_} --rik {rik}`")
                pz = [x for x in posh_l if v_hrupi(vk, x.get("hrupa", []))]
                if pz:  # чи вбила пошесть: кидок за її часткою в шансі пори
                    q_bez = shans_smerti_pory(h, v, p_, k, holod_i, mis_vik,
                                              bool(hm.get("smert") or hm.get("pomre_pory")), [], True, *(toi if imya in yid else (0.0, 0.0)))[0]
                    if R.random() < (q - q_bez) / q:
                        h["pomre_pory"]["poshest"] = {"shcho": pz[0]["shcho"], "liniia": pz[0]["liniia"]}
                        ryadky.append(f"    причина — пошесть «{pz[0]['shcho']}» (лінія «{pz[0]['liniia']}»; smert візьме її)")
                if h.get("vahitnist"):
                    ryadky.append(f"вагітна (пологи ≈{h['vahitnist']['pology']}) — дитина гине з нею; у kanon.md")
                    zakripyty(h, f"померла вагітною ({kod}), дитина не народилась")
                    del h["vahitnist"]
        if imya in v_seli:  # названі села входять у рядки дворів — без правки безіменних стало б більше чи менше
            if h.get("pomre_pory", {}).get("k") == k or any(r_.startswith("МАТИ ПОМИРАЄ") for r_ in ryadky):
                ryadky.append("→ рядок її/його двору в mayno.json selo.dvory — мінус одна душа")
            zhyvi_dity = sum(r_.startswith("НЕМОВЛЯ живе") for r_ in ryadky)
            if zhyvi_dity:
                ryadky.append(f"→ рядок двору матері в mayno.json selo.dvory — плюс {zhyvi_dity} дит.")
        if ryadky:
            print(f"- {imya}{'' if v is None else ', ' + str(v)} [{h.get('mitsnist', '?')}]{smert_kyd}:")
            for r_ in ryadky:
                print(f"    {r_}")
        else:
            print(f"- {imya}{'' if v is None else ', ' + str(v)}: здоровий цієї пори{smert_kyd}")
    print("\nДалека рідня (Маміка, Свануільдина рідня, Брід) і Райдіс (у поході) — у розділ лише вістю; ознака лишається в стані й рахується далі.")
    print("У розділ: кожна ознака — у «Стан → Тіло» цієї пори (у дії, без балів); тяжка — сцена й рішення: лікувати/відлежати чи ні.")
    print("Лікування — активне (pravyla.md §1): відвари, пара, жир, припарки; «відлежав» теж лікування.")
    if not proba:
        z["pory"][kod] = f"кинуто {__import__('datetime').date.today()}"
        if NOVI_LY:
            d = json.loads(FL.read_text(encoding="utf-8"))
            d["lyudy"] += NOVI_LY
            FL.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("→ у lyudy.json — немовлята: " + ", ".join(x["imya"] for x in NOVI_LY))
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


NOVI_LY = []  # немовлята цієї пори — у lyudy.json пишуться разом зі збереженням пори (не в --proba)


def nemovlya(z, maty, h_m, k, p_, rik, mis_kod, nas, i, n):
    """Жива дитина з пологів: запис здоров'я й рядок у lyudy.json одразу (тимчасове ім'я, доки не назвуть),
    кидок першого місяця — тут же [МОДЕЛЬ, zdorovya.md §11]. Далі — сезонний кидок пори, як усім."""
    stat = nas.get("stat") if i == 0 else ("хлопчик" if R.random() < 0.51 else "дівчинка")
    imya = f"Немовля ({stat}; мати {maty}; {mis_kod}" + (f"; {i + 1}-е з двійні" if n > 1 else "") + ")"
    vagy = (35, 55, 10) if n > 1 else (20, 60, 20)
    kk = R.randint(1, 100)
    mits = "кволий" if kk <= vagy[0] else "звичайна" if kk <= vagy[0] + vagy[1] else "дужий"
    d = {"mitsnist": mits, "mitsnist_chomu": f"кидок {kk} з 100 при народженні (ваги {vagy[0]}/{vagy[1]}/{vagy[2]}"
         + (", двійня — частіше слабкі" if n > 1 else "") + ")",
         "nar": rik_pory(p_, rik), "mis": MIS_PORY[p_][1], "k_nar": k, "nemovlya": True, "maty": maty, "linii": {}, "oznaky": []}
    z["lyudy"][imya] = d
    p = NEONAT * (2 if n > 1 else 1) * (2 if nas.get("maty") == "помирає" else 1)
    chomu = "перший місяць" + (" ×2 двійня" if n > 1 else "") + (" ×2 мати померла — треба мамка" if nas.get("maty") == "помирає" else "")
    hto = f"немовля, {stat}; мати {maty}; нар. {mis_kod}; ім'я — коли дадуть (`tools/zdorovya.py imya`)"
    pom = None
    if R.random() < p:
        prych = R.choice(["у перші дні не взяло груди, згасло", "гарячка на першому тижні", "пупок загнився — гарячка",
                          "народилось слабким, не пережило першого місяця"])
        d["smert"] = {"koly": mis_kod, "vik": 0, "prychyna": prych, "liniia": "немовля", "oznaky_napered": [],
                      "dzherelo": "zdorovya.py pora (кидок першого місяця при пологах)"}
        zakripyty(h_m, f"дитина ({stat}, {mis_kod}) померла в перші тижні: {prych}")
        hto += f"; † {mis_kod} — {prych}"
        pom = d["nar"]
        r = f"НЕМОВЛЯ ПОМИРАЄ в перший місяць (шанс {p:.1%}: {chomu}): {prych} — у тексті цієї пори; kanon.md, родовід"
    else:
        r = (f"НЕМОВЛЯ живе перший місяць (шанс смерті {p:.1%}: {chomu}); міцність — {mits}. "
             f"Запис: «{imya}»; ім'я — коли дадуть: `zdorovya.py imya \"{imya}\" <Ім'я>` (після imena.py)")
    try:
        grupa = next((x.get("grupa") for x in json.loads(FL.read_text(encoding="utf-8"))["lyudy"] if x["imya"] == maty), None)
    except FileNotFoundError:
        grupa = None
    NOVI_LY.append({k_: v_ for k_, v_ in (("imya", imya), ("nar", d["nar"]), ("mis", d["mis"]), ("pom", pom),
                                           ("grupa", grupa), ("hto", hto)) if v_ is not None})
    return r


def imya_nemovlyati(args):
    """Немовля дістало ім'я: перейменувати запис у zdorovya.json і lyudy.json (решта — як було)."""
    if len(args) < 2:
        print(__doc__); sys.exit(2)
    stare, nove = args[0], args[1]
    z = load()
    h = z["lyudy"].get(stare)
    if not h or not h.get("nemovlya"):
        print(f"«{stare}» — нема такого немовляти в zdorovya.json"); sys.exit(1)
    if nove in z["lyudy"]:
        print(f"«{nove}» уже є в zdorovya.json"); sys.exit(1)
    d = json.loads(FL.read_text(encoding="utf-8"))
    for x in d["lyudy"]:
        if x["imya"] == nove:
            print(f"«{nove}» уже є в lyudy.json"); sys.exit(1)
    for x in d["lyudy"]:
        if x["imya"] == stare:
            x["imya"] = nove
            x["hto"] = x.get("hto", "").replace("ім'я — коли дадуть (`tools/zdorovya.py imya`)", f"до імені — «{stare}»")
    h.pop("nemovlya", None); h["tymchasove_imya"] = stare
    z["lyudy"] = {(nove if i == stare else i): v for i, v in z["lyudy"].items()}
    FL.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    zberehty(z)
    print(f"→ «{stare}» тепер «{nove}» (zdorovya.json і lyudy.json); у rodovid.json — додати, якщо ще нема")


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
            out.append(f"ПОЛОГИ ЦІЄЇ ПОРИ: мати — {nas.get('maty')}; дитина — {nas.get('dytyna')}, {nas.get('stat')}."
                       + (" Мертву — у kanon.md." if nas.get("dytyna") == "мертвонароджене" else ""))
            n_dit = 0 if nas.get("dytyna") == "мертвонароджене" else 2 if nas.get("dytyna") == "двійня" else 1
            for i in range(n_dit):
                out.append(nemovlya(z, imya, h, k, p_, rik, mis_kod, nas, i, n_dit))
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


def rik_liudyna(R_, h, v, k0, rik):
    """Річна частина однієї людини: кволий зміцніє, молодий стане дужим, хронічне минає (zdorovya.md §6, §9). Рядки для друку."""
    ryadky = []
    tyazh = tyazhka_nedavno(h, k0)
    if h.get("mitsnist") == "кволий" and not tyazh:
        p = 0.3 if (v is not None and v < 15) else 0.2
        if R_.random() < p:
            h["mitsnist"] = "звичайна"
            h.setdefault("mitsnist_istoriia", []).append(f"осінь {rik - 1}: кволий → звичайна (рік без тяжкої хвороби)")
            zakripyty(h, f"здоров'я зміцніло (осінь {rik - 1})")
            ryadky.append(f"ЗМІЦНІВ — кволий → звичайна (рік без тяжкої хвороби)")
    elif h.get("mitsnist") == "звичайна" and v is not None and v < 25 and not tyazh and R_.random() < 0.05:
        h["mitsnist"] = "дужий"
        h.setdefault("mitsnist_istoriia", []).append(f"осінь {rik - 1}: звичайна → дужий (виріс, робота)")
        zakripyty(h, f"здоров'я міцне — виріс(ла) на роботі (осінь {rik - 1})")
        ryadky.append(f"ЗМІЦНІВ — звичайна → дужий")
    elif h.get("mitsnist") == "кволий" and tyazh:
        ryadky.append(f"кволий — цього року тяжко хворів, зміцніти не встиг")
    for l in khronichni(h):
        ost = max([o.get("k", -99) for o in h.get("oznaky", []) if o["liniia"] == l] + [-99])
        if k0 - ost >= 8 and R_.random() < 0.3:
            h["linii"][l].update({"khronichna": False, "vylikuvana": f"осінь {rik - 1}"})
            zakripyty(h, f"{l} — хронічне минуло (осінь {rik - 1})")
            ryadky.append(f"хронічна «{l}» минула — два роки без ознак")
    return ryadky


POSHEST_RIK = 0.2      # пошесть у селі раз на ≈5 років (zdorovya.md §6); після поганого урожаю чи провалу ×2
NEDORID_CHASTKA = 0.26  # частка поганих і провальних років з погоди (rik.py, симуляція 200 000 років — kydky-shansy.md §5.1)


def shans_poshesti_serednii(v):
    """Середній річний шанс померти від пошесті для віку v. Таблиця смерті за віком (svit.shans_smerti) уже містить
    пошесті, тож щоб не рахувати двічі, звичайний кидок бере таблицю мінус цю частку (shans_bez_poshestei)."""
    p_rik = POSHEST_RIK * (1 + NEDORID_CHASTKA)
    vsi = sum(x[2] for x in POSHESTI)
    return p_rik * sum(x[2] / vsi * x[6] for x in POSHESTI if v_hrupi(v, x[5]))


def shans_bez_poshestei(v):
    """Річний шанс смерті за віком без пошестей (пошесть кидається окремо); не менше чверті таблиці."""
    from svit import shans_smerti
    q = shans_smerti(v)
    return max(q - shans_poshesti_serednii(v), q * 0.25)


def v_hrupi(v, hrupa):
    return v is not None and any(a <= v < b for a, b in hrupa)


def rik_(R_, rik, urozhai, proba=False, viky_selo=None):
    """Річна частина (з tools/rik.py §9б): міцність змінюється, хронічне гоїться, пошесть у селі [МОДЕЛЬ, zdorovya.md §6, §9]."""
    z, ly = load(), lyudy()
    k0 = indeks("осінь", rik - 1)
    kod = f"рік {rik - 1}/{str(rik)[-2:]}"
    if kod in z["roky"] and not proba:
        print(f"Річний кидок здоров'я «{kod}» уже є — не перекидаю."); return
    for imya, h in z["lyudy"].items():
        nar, mis, pom = nar_mis(imya, z, ly)
        if (pom and pom < rik) or h.get("smert") or h.get("pomre_pory"):
            continue
        v = vik(imya, z, ly, rik)
        for r_ in rik_liudyna(R_, h, v, k0, rik):
            print(f"- {imya}: {r_}")
    p = POSHEST_RIK * (2 if urozhai in ("поганий", "провал") else 1)
    if R_.random() < p:
        shcho, pora_, _, liniia, koho, hrupa, p_sm = R_.choices(POSHESTI, [x[2] for x in POSHESTI])[0]
        k = indeks(pora_, rik - 1 if pora_ in ("осінь", "зима") else rik)
        # осінь цього ж року: вість — на початку тієї ж осені (пору раніше вже написано); не переносити на зиму,
        # бо середній шанс пошесті (shans_poshesti_serednii) і симуляція рахують осінню «горло й задуху» як є
        vist_tiiei_pory = k == k0
        vist = R_.choice(["у Кінецьполі мруть", "чужі в селі (утікачі, перехожі)", "з Броду кажуть — там уже хворіють", "вода в криниці зацвіла"])
        # безіменні душі села — кожна свій кидок; названі мешканці села — у кидку пори (той самий шанс зверху до шансу за віком)
        if viky_selo is None:
            import svit
            viky_selo = svit.viky_bezimennykh(R_, rik=rik)
        viky = viky_selo
        u_hrupi = [i for i, v in enumerate(viky) if v_hrupi(v, hrupa)]
        pomerli_i = [i for i in u_hrupi if R_.random() < p_sm]
        pomerly = [viky[i] for i in pomerli_i]
        for i in sorted(pomerli_i, reverse=True):
            del viky[i]  # померлі від пошесті вдруге за рік у §10 не помирають
        n = len(pomerly)
        z["poshesti"].append({"k": k, "rik": rik, "pora": kod_pory(*pora_z_indeksu(k)), "shcho": shcho, "liniia": liniia,
                              "koho": koho, "hrupa": [list(x) for x in hrupa], "p_smerti": p_sm,
                              "pomre_selo": n, "pomre_viky": pomerly, "vist": vist, "vist_tiiei_pory": vist_tiiei_pory})
        print(f"ПОШЕСТЬ цього року: «{shcho}» — {kod_pory(*pora_z_indeksu(k))}, б'є {koho}: серед безіменних села таких {len(u_hrupi)}, "
              f"кожен помирає з шансом {p_sm:.0%} → помре {n}" + (f" (вік: {', '.join(map(str, pomerly))})" if pomerly else "")
              + f"; названі мешканці села з групи — той самий шанс у кидку пори; "
              + (f"вість — на початку цієї ж осені: «{vist}»" if vist_tiiei_pory else f"пору раніше — вість: «{vist}»")
              + f" (шанс пошесті {p:.0%})")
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
    if "--pora" in args:
        return smert_pory(args, imya, z, ly, h)
    if rik >= SMERT_PO_PORAKH_Z:
        print(f"З осені {SMERT_PO_PORAKH_Z - 1} смерть дає лише кидок пори: `zdorovya.py smert \"{imya}\" --pora P --rik N` "
              "після «ПОМИРАЄ ЦІЄЇ ПОРИ». Без кидка — не пишу."); sys.exit(1)
    v = vik(imya, z, ly, rik)
    k_teper = indeks("осінь", rik - 1)
    print(f"=== Смерть: {imya}{'' if v is None else ', ' + str(v)} — причина з ознак (рік {rik - 1}/{str(rik)[-2:]}, від {MIS[vid]}) ===")
    l = vybraty_prychynu(h, v, k_teper)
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


def smert_pory(args, imya, z, ly, h):
    """Смерть, яку дав кидок пори (`pora` → «ПОМИРАЄ ЦІЄЇ ПОРИ»): причина з ознак, місяць — у цій порі,
    не раніше за ознаку цієї пори; без свіжої ознаки — останній місяць пори, а ознака — на її початку."""
    p_ = args[args.index("--pora") + 1]
    if p_ not in PORY:
        print(f"пора — {PORY}"); sys.exit(2)
    rik = rik_arg(args)
    k = indeks(p_, rik)
    rv = rik_pory(p_, rik)
    v = vik(imya, z, ly, rv)
    pp = h.get("pomre_pory")
    if not pp or pp.get("k") != k:
        print(f"УВАГА: кидок пори {kod_pory(p_, rik)} не давав «{imya}: ПОМИРАЄ» (pomre_pory: {pp}). Смерть — лише з кидка.")
        if "--proba" not in args:
            sys.exit(1)
    print(f"=== Смерть: {imya}{'' if v is None else ', ' + str(v)} — причина з ознак (пора {kod_pory(p_, rik)}) ===")
    if h.get("k_nar") is not None and k - h["k_nar"] <= 20:
        v = (k - h["k_nar"]) // 4  # немовля й мала дитина — вік з пір від народження
    posh_ = (pp or {}).get("poshest")
    if posh_:  # кидок пори вирішив, що вбила пошесть — причина з неї, а не з давніх ознак
        l = posh_["liniia"]
        prychyna = f"пошесть «{posh_['shcho']}» — " + PRYCHYNY_LINII.get(l, l)
    else:
        l = vybraty_prychynu(h, v, k + 1)
        prychyna = R.choice(NESHCHASNI) if l == "нещасний випадок" else PRYCHYNY_LINII.get(l, l)
    if not posh_ and l == "виснаження" and v is not None and v >= 60 and not any(o["liniia"] == l for o in h.get("oznaky", [])):
        prychyna = "старість: знесилів(ла), не встає, перестає їсти"
    misiatsi = MIS_PORY[p_]
    tsia = [o for o in h.get("oznaky", []) if o["liniia"] == l and o.get("k") == k]
    davni = [o for o in h.get("oznaky", []) if o["liniia"] == l and 0 < k - o.get("k", -99) <= 2]
    if any(x.get("k") == k for x in h.get("pology", [])):
        vybir = misiatsi[1:]  # народила цієї пори (пологи записані середнім місяцем) — смерть не раніше пологів
    elif l == "нещасний випадок" or davni:
        vybir = misiatsi
    elif tsia:
        vybir = misiatsi[1:]  # ознака цієї пори записана середнім місяцем — смерть не раніше
    else:
        vybir = misiatsi[-1:]
    mis = R.choice(vybir)
    rik_m = rv if not (p_ == "зима" and mis == 12) else rik
    ozn = [f"{o['koly']}: {o['shcho']}" for o in h.get("oznaky", []) if o["liniia"] == l and 0 <= k - o.get("k", -99) <= 12]
    print(f"Причина: {prychyna} (лінія «{l}»)")
    print(f"Місяць: {MIS[mis]} {rik_m}")
    if l == "нещасний випадок":
        print("Ознак наперед не треба — випадок; у тексті — обставини (робота, погода, звідки).")
    elif tsia or davni:
        print("Ознаки наперед (на них посилатись у розділі й «Науковому коментарі»): " + "; ".join(ozn))
    else:
        napad = l == "серце й голова" and R.random() < 0.23
        print("Свіжої ознаки нема → ОБОВ'ЯЗКОВО ознака на початку цієї пори (перший місяць): "
              + ("короткий напад за тиждень-два (кидок 23 %, Rothwell 2005): " + R.choice(OZNAKY_UDARU) if napad
                 else "тло й перша ознака хвороби (що болить, з чого почалось)") + (" Давні: " + "; ".join(ozn) if ozn else ""))
    h["smert"] = {"koly": f"{MIS[mis]} {rik_m}", "vik": v, "prychyna": prychyna, "liniia": l,
                  "oznaky_napered": ozn, "dzherelo": f"zdorovya.py pora {kod_pory(p_, rik)} → smert → journal/kydky.md"}
    if "--proba" not in args:
        zakripyty(h, f"† {h['smert']['koly']} — {prychyna}")
        zberehty(z)
        print("→ записано в state/zdorovya.json → smert і в hto (lyudy.json); дописати pom у lyudy.json, kanon.md, родовід.")


def vybraty_prychynu(h, v, k_teper):
    """Лінія причини смерті з ознак людини (ваги: 2 за ознаку за 3 роки, +3 хронічна, вік) — кидок."""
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
    return R.choices(list(vagy), list(vagy.values()))[0]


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
    bez_smerti = [f"{i} ({h['pomre_pory']['pora']})" for i, h in z["lyudy"].items() if h.get("pomre_pory") and not h.get("smert")]
    bez_pom = [i for i, h in z["lyudy"].items() if h.get("smert") and i in vsi and not vsi[i].get("pom")]
    import svit
    selo_nema = [i for i in svit.meshkantsi() if i not in vsi]  # перейменували — людина тихо випала б із села
    print("zdorovya.json: людей", len(z["lyudy"]), "; без запису в lyudy.json і без nar:", bad or "нема")
    print("кидок пори дав «ПОМИРАЄ», а причини й місяця нема:", ", ".join(bez_smerti) + " — `zdorovya.py smert … --pora`" if bez_smerti else "нема")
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
    print("мешканці села (mayno.json → selo.meshkantsi) — у lyudy.json:", "усі" if not selo_nema else "НЕМА: " + ", ".join(selo_nema)
          + " — виправити ім'я в mayno.json → selo.meshkantsi (пошесті й смерті села їх не бачать)")
    print("смерть з кидка — pom у lyudy.json:", "усюди" if not bez_pom else "НЕМА: " + ", ".join(bez_pom)
          + " — дописати pom (рік), інакше check.py вважає людину живою")
    if bad or zgub or bezp or bez_ly or bez_zd or bez_smerti or selo_nema or bez_pom:
        sys.exit(1)


def peredperevirka(c, rest):
    if "--rik" not in rest or not rest or (c == "pora" and rest[0] not in PORY):
        print(__doc__); sys.exit(2)
    if "--proba" in rest:
        return
    z = load()
    rik = rik_arg(rest)
    if c == "pora":
        p_ = rest[0]
        kod, k = kod_pory(p_, rik), indeks(p_, rik)
        if kod in z["pory"]:
            print(f"Пора «{kod}» уже кинута ({z['pory'][kod]}). Не перекидати."); sys.exit(1)
        if "--pohoda" in rest and (rest.index("--pohoda") + 1 >= len(rest) or rest[rest.index("--pohoda") + 1].startswith("--")):
            print("--pohoda без тексту: --pohoda \"<погода пори з аркуша року>\""); sys.exit(2)
        z_ark = pohoda_arkusha(rik_tsyklu(p_, rik)).get(p_)
        if "--pohoda" in rest and z_ark and rest[rest.index("--pohoda") + 1].strip() != z_ark.strip():
            print(f"Погода «{rest[rest.index('--pohoda') + 1]}» не та, що в аркуші року ({p_}: «{z_ark}»). Погоду не перекидати — взяти з аркуша."); sys.exit(1)
        if k >= PERSHA_PORA and not z_ark:  # без аркуша року нема ні погоди, ні пошесті цього циклу
            print(f"Аркуша року {rik_tsyklu(p_, rik)} ще нема — спершу `python3 tools/rik.py {rik_tsyklu(p_, rik)} <урожай>`."); sys.exit(1)
        if k > PERSHA_PORA and kod_pory(*pora_z_indeksu(k - 1)) not in z["pory"]:  # пропущена пора = пропущений кидок смерті
            print(f"Попередню пору «{kod_pory(*pora_z_indeksu(k - 1))}» ще не кинуто — пори йдуть по черзі."); sys.exit(1)
    else:
        if "--pora" in rest:
            i = rest.index("--pora")
            p_ = rest[i + 1] if i + 1 < len(rest) else None
            if p_ not in PORY:
                print(f"пора — {PORY}"); sys.exit(2)
            pp = (z["lyudy"].get(rest[0]) or {}).get("pomre_pory")
            if not pp or pp.get("k") != indeks(p_, rik):
                print(f"Кидок пори {kod_pory(p_, rik)} не давав «{rest[0]}: ПОМИРАЄ» (pomre_pory: {pp}). Смерть — лише з кидка."); sys.exit(1)
        elif rik >= SMERT_PO_PORAKH_Z:
            print(f"З осені {SMERT_PO_PORAKH_Z - 1} смерть дає лише кидок пори: `zdorovya.py smert \"{rest[0]}\" --pora P --rik N` "
                  "після «ПОМИРАЄ ЦІЄЇ ПОРИ». Без кидка — не пишу."); sys.exit(1)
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
    elif c == "imya":
        imya_nemovlyati(rest)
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
