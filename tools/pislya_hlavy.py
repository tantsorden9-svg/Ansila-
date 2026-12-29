#!/usr/bin/env python3
"""Крок після глави: чи все, що глава встановила, записано в стан, з якого будується сайт.

Вказівка Дена (14.12.2026): «після створення глави все, що в ній фіксувалося, — і в дереві,
і в сторінці персонажа, інвентарі, карті, двору». Сайт будується тільки зі state/*.json
(дерево — rodovid.json + lyudy.json + zdorovya.json; персонаж, інвентар, двір — mayno.json і
state/<оповідач>.md; карти — heohrafiya.json + mayno.json → selo.dvory). Тож перевіряємо одне:
чи стан наздогнав главу й журнал.

Запуск:
  python3 tools/pislya_hlavy.py            — останній розділ
  python3 tools/pislya_hlavy.py 259        — розділ 259
  python3 tools/pislya_hlavy.py 258 259    — кілька
Код виходу: 0 — усе записано; 1 — є що дописати (список нижче); 2 — не вдалося прочитати
або скрипт упав (це не «пропуск у стані»). Слова-винятки — state/pislya_hlavy_vyniatky.json.

Що перевіряє (кожен пункт — куди дописати):
  1. Імена з розділу (усередині речення; на початку речення, після «— » і в «» — якщо
     повторюються й не звичайне слово) і з журналу (Події, Люди) — є в lyudy.json (людина)
     або heohrafiya.json / mistsevist.md (місце). Нове ім'я того ж роду («Гундобад» при
     «Гундіс») — нове: збіг лише в корені з відмінковим закінченням.
  2. Смерті з журналу («† Ім'я», «Ім'я помер», «загинув Ім'я») — у людини є «pom» (lyudy.json), причина (zdorovya.json → smert або
     rodovid.json → prych), а безіменна смерть — у рядку двору (mayno.json → selo.dvory).
  3. Народження з журналу («народила», «родила», «у Гундіса народився», «Гундісів син») —
     дитина в lyudy.json і, якщо батьки в дереві, — у rodovid.json.
  4. Речі: що журнал каже про речі (хто що взяв, кому дав) — є в mayno.json; речі померлого
     мають долю (4-те поле), а річ, що пішла живій людині, — у її переліку; річ, віддана
     в главі («віддав Гундісові», «— Телі»), — у долі рядка речі або в переліку отримувача.
  5. Двір і запаси: «Пам'ять стану» журналу збігається з mayno.json (худоба, зерно, сіно,
     дрова, сіль, срібло).
  6. Пори: на кожну пору розділу є таблиця в mayno.json → pidsumky_por (сторінка «Двір»).
  7. Персонаж: навички з журналу — рядок і рівень у таблиці §4 картки оповідача;
     mayno.json → na_datu і stosunky.json → _hromada_na кажуть «цикл N».
  8. Узгодженість між файлами (одна людина — одна правда): рік смерті в lyudy.json і
     zdorovya.json, причина на плитці дерева в усіх померлих із дерева; будівлі — рушій
     (rozbudova.budivli — єдине місце будівель: рік даху й стовпів сходиться з описом);
     руки двору (rozbudova.ruky) — люди з lyudy.json; рішення будови записано за кожну пору з «будова: ТРЕБА». Порада: місце з heohrafiya.json, якого не
     малює жодна карта.
"""
import json, pathlib, re, sys

for _p in (sys.stdout, sys.stderr):
    if hasattr(_p, "reconfigure"):
        _p.reconfigure(encoding="utf-8")

KOR = pathlib.Path(__file__).resolve().parent.parent
ST = KOR / "state"
sys.path.insert(0, str(KOR / "tools"))


def zdorovya_komanda(pora, rik):
    """Команда кидка пори здоров'я з погодою з аркуша (tools/zdorovya.py komanda_pory)."""
    import zdorovya
    return zdorovya.komanda_pory(pora, rik)

ZAKINCH = "аяоеиіїуюьйє"
# сучасні країни й міста — бувають у коментарях і порівняннях, не факти симуляції
SUCHASNI = {"Києв", "Київ", "Одес", "Микол", "Молдо", "Украї", "Туреч", "Будап", "Румун", "Польщ", "Варша", "Хмель"}
# ключі mayno.json → ім'я (ключ — латиницею, людина — кирилицею)
LATYN = {"ansila": "Ансіла", "hayna": "Гайна"}  # доповнюється з rodovid.json → osoby (id → lyudy) у main()


# слова, які не є ні людиною, ні місцем симуляції (давні землі, регіони в порівняннях) —
# state/pislya_hlavy_vyniatky.json → «slova»; кожне — з причиною, щоб не ховати справжні пропуски
vyniatky = set()
PERSHYI_ROZDIL_ZDOROVYA = 260  # рушій здоров'я (de5a924) з'явився після розд. 259: раніших пір кидком не кидали

# спогад про давнє, не подія глави: «тоді, коли захворів», «три роки тому», «колись»
MYNULE = (r"\b(?:тоді,?\s+(?:коли|як)|колись|давно|змалку|замолоду|торік|позаторік|"
          r"(?:рік|роки|років|зими|зим|весни|літа)\s+тому|пам'ята|згадува|згада)")

# здоров'я в тексті глави: корінь → лінія zdorovya.json (tools/zdorovya.py LINII)
ZDOROVYA = [
    (r"кашл|кашел|задиха|задуш|горло болить|груди болять", "груди"),
    (r"гарячк|лихоман|трясц|(?:дитина|малий|мала|малеча|весь|вся) горить|горить і кашля", "гарячка"),
    (r"рубець|рубця|рубцем|рубцю|шрам|порізав(?:ся|сь)|порізав (?:руку|палець|ногу|долоню)|поріз\b|порізи|поранив|поранен|рана\b|рану\b|рани\b|злама(?:в|ла|ли) (?:руку|ногу|ребр|палець|ключицю)|зламан(?:а|у) (?:рука|нога|руку|ногу)|вивих|обморо[зж]|"
     r"обпік|опік|забив(?:ся|сь)|кульга|ногу підвернув|розбив(?:ся|сь)? (?:голову|лоба|коліно|руку)", "рана"),
    (r"пронос|живіт болить|блював|нудило", "живіт"),
    (r"зуб (?:болить|хитає|вибив|випав)|зуби (?:болять|хитаються)|ясна кровл|нарив на ясн", "зуби"),
    (r"поперек|спину (?:надірвав|ломить|прихопило)|суглоби ломить|коліна ломить", "суглоби"),
    (r"очі (?:червоні|сльозяться|болять)|осліп", "очі"),
    (r"схуд|знесил|виснаж", "виснаження"),
]
# назавжди: досить старого запису (кульгає з 368-го — не нова подія); нова подія — тріснув, загноївся тощо
STALI = r"кульга|рубець|рубця|рубцем|рубцю|шрам"
NOVE = r"тріс|загно|розійш|кровив|болить|болів|ниє|набряк|почервон"


def chytaj_json(n):
    return json.loads((ST / n).read_text(encoding="utf-8"))


def osnova(slovo, prysvii=False):
    """Основа слова для порівняння відмінків: «Гайні» і «Гайна» → «Гайн»; присвійні
    «Одиного», «Аудагісовому», «Гундісів» → «Од», «Аудагіс», «Гундіс»."""
    s = slovo.strip("'ʼ’")
    m = re.match(r"^(.{2,}?)(?:ин|ін|їн|ов|ів|їв|ев)(?:ого|ому|ої|ою|их|ими|им|ій|ий|а|е|і|у)?$", s)
    if prysvii and m and s[:1].isupper() and len(s) > 4:
        s = m.group(1)
    while len(s) > 2 and s[-1].lower() in ZAKINCH:
        s = s[:-1]
    return s


def slova(t):
    return re.findall(r"[А-ЯІЇЄҐа-яіїєґ'ʼ’]+", t)


# ---------------------------------------------------------------- довідники
def vidomi_imena(L, R, M):
    """Основи всіх імен людей: lyudy.json (imya, formy), rodovid.json, двори села."""
    imena = set()
    for x in L["lyudy"] + L.get("bez_viku", []):
        for s in slova(x["imya"]) + [f for fm in x.get("formy", []) for f in slova(fm)]:
            if s[:1].isupper():
                imena.add(osnova(s))
    for o in R.get("osoby", []):
        for s in slova(o.get("imya", "")):
            if s[:1].isupper():
                imena.add(osnova(s))
    for r in M["selo"].get("dvory", {}).get("riadky", []):
        for s in slova(json.dumps(r, ensure_ascii=False)):
            if s[:1].isupper():
                imena.add(osnova(s))
    for k in chytaj_json("shliub.json").get("kandydaty", []):     # до весілля людина живе в state/shliub.json, не в lyudy.json
        for s in [k.get("imya") or ""] + [x.get("imya", "") for x in k.get("dity", [])]:
            if s[:1].isupper():
                imena.add(osnova(s))
    return imena


def vidomi_mistsia():
    """Основи назв місць: heohrafiya.json (місця, ріки, сучасні) + жирні назви в mistsevist.md."""
    g = chytaj_json("heohrafiya.json")
    m = set()
    for k in ("mistsya", "riky", "suchasni"):
        for x in g.get(k, []):
            n = x.get("nazva") or x.get("imya") or "" if isinstance(x, dict) else ""
            for s in slova(n):
                if s[:1].isupper():
                    m.add(osnova(s))
    mt = (ST / "mistsevist.md").read_text(encoding="utf-8")
    for b in re.findall(r"\*\*([^*]+)\*\*", mt):
        for s in slova(b):
            if s[:1].isupper():
                m.add(osnova(s))
    return m


def vidomyi_svit():
    """Велика історія (вожді, імператори, землі) — у state/istoriya.md і khronika.json, не в lyudy.json."""
    m = set()
    for f in ("istoriya.md", "khronika.json"):
        p = ST / f
        if p.exists():
            for s in re.findall(r"(?<=[а-яіїєґ'ʼ’,;:)\d«(] )([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)", p.read_text(encoding="utf-8")):
                m.add(osnova(s))
    return m


def na_karti():
    g = chytaj_json("heohrafiya.json")
    m = set()
    for k in ("mistsya", "riky", "suchasni"):
        for x in g.get(k, []):
            if isinstance(x, dict):
                for s in slova(x.get("nazva") or x.get("imya") or ""):
                    if s[:1].isupper():
                        m.add(osnova(s))
    return m


def mali_slova():
    """Слова, що в книзі хоч раз пишуться з малої — отже, не імена («Мати», «Сіно» на початку речення)."""
    v = set()
    for f in (KOR / "chapters").glob("*.md"):
        for s in slova(f.read_text(encoding="utf-8")):
            if s[:1].islower():
                v.add(s.lower())
    return v


def spilne(a, b):
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return i


def znaiomyi(slovo, osnovy):
    """Відмінки й чергування: «Ода»/«Оду», «Кінецьпіль»/«Кінецьполі», «Дністер»/«Дністрі»."""
    for o in {osnova(slovo), osnova(slovo, prysvii=True)}:
        if _znaiomyi(o, osnovy):
            return True
    return False


def _norm(o):
    """Чергування і/о в останньому складі: Міст/Мості, Кінецьпіль/Кінецьполі."""
    return re.sub(r"і(?=[^аеєиіїоуюя]*$)", "о", o)


def _znaiomyi(o, osnovy):
    on = _norm(o)
    for k0 in osnovy:
        for o_, k in ((o, k0), (on, _norm(k0))):
            if len(k) < 2:
                continue
            # той самий корінь + відмінкове закінчення (≤2 букви): «Гундіс»/«Гундісом», «Од»/«Одою»;
            # довше — уже інше ім'я того ж роду («Гайн» ≠ «Гайнульф», «Гундіс» ≠ «Гундобад»)
            if (o_.startswith(k) or k.startswith(o_)) and min(len(o_), len(k)) >= min(3, len(k)) \
                    and abs(len(o_) - len(k)) <= 2:
                return True
            # випадний голосний: «Дністер»/«Дністр», «Кінецьпіль»/«Кінецьполі» (довжина ±1)
            if min(len(o_), len(k)) >= 5 and abs(len(o_) - len(k)) <= 1 and spilne(o_, k) >= max(len(o_), len(k)) - 2:
                return True
    return False


# ---------------------------------------------------------------- розбір журналу
def sektsii(t):
    """Журнал → {назва розділу «## …»: текст}."""
    out, nazva = {}, "_"
    for l in t.splitlines():
        m = re.match(r"^##\s+(.+?)\s*(\(.*)?$", l)
        if m:
            nazva = m.group(1).strip()
            out.setdefault(nazva, "")
        else:
            out[nazva] = out.get(nazva, "") + l + "\n"
    return out


def rik_z(t):
    m = re.findall(r"\b(3\d\d)(?:/(\d\d))?\b", t)
    return m


def shukach(vsi_lyudy):
    """Слово з тексту (будь-який відмінок, присвійне) → запис людини з lyudy.json."""
    def znaity(slovo):
        o = osnova(slovo, prysvii=True)
        for x in vsi_lyudy:
            for s in slova(x["imya"].split(" (")[0]) + x.get("formy", []):
                if osnova(s) == o:
                    return x
        return None
    return znaity


def vsi_ryadky(o):
    """Усі рядки-переліки з mayno.json: [що, скільки, звідки, доля]."""
    if isinstance(o, dict):
        for v in o.values():
            yield from vsi_ryadky(v)
    elif isinstance(o, list):
        if o and all(isinstance(x, str) for x in o) and len(o) >= 2:
            yield o
        else:
            for v in o:
                yield from vsi_ryadky(v)


# ---------------------------------------------------------------- перевірки
class Zvit:
    def __init__(s):
        s.ryadky = []

    def dodaj(s, hrupa, tekst, kudy, porada=False):
        s.ryadky.append((hrupa, tekst, kudy, porada))


def perevir(n, Z, L, R, M, ZD, S, osnovy_imen, osnovy_mists, karta, mali, svit):
    mali_pref = {osnova(w)[:5] for w in mali if len(osnova(w)) >= 3} | {w[:5] for w in mali if len(w) >= 3}
    rozd = next((f for f in (KOR / "chapters").glob(f"{n:03d}-*.md")), None)
    jf = KOR / "journal" / f"{n:03d}.md"
    if not rozd:
        print(f"нема розділу {n:03d}", file=sys.stderr)
        return 2
    tr = rozd.read_text(encoding="utf-8")
    tj = jf.read_text(encoding="utf-8") if jf.exists() else ""
    if not tj:
        Z.dodaj("Журнал", f"нема journal/{n:03d}.md — нема з чого звіряти стан", "journal/")
    sj = sektsii(tj)

    # 1. Імена з розділу
    sluzhbovi = {"Розділ", "Стан", "Тіло", "Думки", "Сім'я", "Господарство", "Підсумок", "Наслідки",
                 "Науковий", "Коментар", "Їжа", "Зима", "Весна", "Літо", "Осінь", "Знос", "Отож", "Тьху"}
    # науковий коментар — про сучасні музеї й джерела, не факти симуляції
    # «Де це сьогодні» — підвал про сучасні місця, теж не факти симуляції
    tekst_rozd = re.split(r"^(?:#{2,3} Науковий коментар|\**Де це сьогодні)", tr, flags=re.M)[0]
    tekst_rozd = re.sub(r"^#.*$", "", tekst_rozd, flags=re.M)
    tekst_rozd = re.sub(r"^- (\[|`\[).*$", "", tekst_rozd, flags=re.M)  # рядки коментаря з позначкою «[…]»
    nevidomi = {}
    # ім'я — кожне слово з великої, і на початку речення, після «— » і в «»; звичайні слова
    # на початку речення відсіює корпус малих (`mali`: слово хоч раз трапилось з малої)
    vseredyni = re.findall(r"(?<=[а-яіїєґ'ʼ’,;)\d]) ([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)", tekst_rozd)
    pochatok = []
    # на початку речення, після «— », у «»: відсіяти звичайні слова за коренем (5 букв) у малому корпусі
    for w in re.findall(r"(?<![А-ЯІЇЄҐа-яіїєґ'ʼ’,;)\d] )(?<![А-ЯІЇЄҐа-яіїєґ'ʼ’])([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]{2,})", tekst_rozd):
        if osnova(w).lower()[:5] not in mali_pref:
            pochatok.append(w)
    # ім'я людини в розділі повторюється; випадкове слово на початку речення — ні
    kilk = {}
    for w in pochatok:
        kilk[osnova(w)] = kilk.get(osnova(w), 0) + 1
    vseredyni += [w for w in pochatok if kilk[osnova(w)] >= 2]
    # імена з журналу (Події, Люди, Коротко) — людина, названа лише там, теж має бути в стані
    vseredyni += re.findall(r"(?<=[а-яіїєґ'ʼ’,;)\d]) ([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)",
                            "\n".join(v for k, v in sj.items() if k in ("Події", "Люди", "Коротко")))
    for s in vseredyni:
        if s in sluzhbovi or s.lower() in mali or osnova(s)[:5] in SUCHASNI or osnova(s) in vyniatky \
                or len(s) < 3:
            continue
        if znaiomyi(s, osnovy_imen) or znaiomyi(s, osnovy_mists) or znaiomyi(s, svit):
            continue
        nevidomi[s] = nevidomi.get(s, 0) + 1
    for s, k in sorted(nevidomi.items()):
        Z.dodaj("Імена", f"«{s}» ({k}×) — ні людини, ні місця з такою назвою в стані",
                "людина → lyudy.json (+ rodovid.json, якщо родина); місце → heohrafiya.json (карта) і mistsevist.md; "
                "велика історія → istoriya.md / khronika.json")
    # місця з розділу, яких нема на карті
    for s in sorted({s for s in slova(tekst_rozd) if s[:1].isupper() and s.lower() not in mali}):
        o = osnova(s)
        tochno = o in osnovy_mists or (len(o) >= 5 and any(x.startswith(o) or o.startswith(x) for x in osnovy_mists if len(x) >= 5))
        if tochno and not znaiomyi(s, karta) and not znaiomyi(s, osnovy_imen) \
                and not znaiomyi(s, svit):
            Z.dodaj("Карти", f"«{s}» — місце є в mistsevist.md, але нема в heohrafiya.json (на карту не потрапить)",
                    "heohrafiya.json → mistsya (координати — за сучасним місцем), якщо місце важливе для карти", porada=True)

    lyudy = {x["imya"]: x for x in L["lyudy"]}
    vsi_lyudy = L["lyudy"] + L.get("bez_viku", [])

    znaity = shukach(vsi_lyudy)

    podii = "\n".join(v for k, v in sj.items() if k in ("Події", "Люди", "Коротко"))
    # проза глави — речення про теперішнє (спогади про давнє — уже в стані або не про цю главу)
    roky_hl = sorted({int(a) for a, _ in rik_z(tj[:300])} | {int(a) + 1 for a, b in rik_z(tj[:300]) if b})
    proza = [r.strip() for r in re.split(r"(?<=[.!?…])\s+|\n+", tekst_rozd) if r.strip()]
    proza = [r for r in proza if not re.search(MYNULE, r, re.I)
             and not any(roky_hl and int(y) < roky_hl[0] for y, _ in rik_z(r))]

    def smert_zapysana(x):
        if "pom" not in x:
            Z.dodaj("Смерті", f"{x['imya']} — у главі смерть, а в lyudy.json нема «pom»", "lyudy.json → pom, pom_mis")
        zd = ZD["lyudy"].get(x["imya"])
        o = next((o for o in R["osoby"] if o.get("lyudy") == x["imya"]), None)
        if not (zd and zd.get("smert")) and not (o and o.get("prych")):
            Z.dodaj("Смерті", f"{x['imya']} — нема причини смерті (ні zdorovya.json → smert, ні rodovid.json → prych)",
                    "python3 tools/zdorovya.py smert …; на плитку дерева — rodovid.json → prych")

    # 2. Смерті: «† Ім'я», «Ім'я помер», «померла Ім'я», «загинув Ім'я»
    POMER = r"(?:помер|померла|померло|загинув|загинула|втопився|втопилась)"
    bachyly = set()
    for rl in podii.splitlines() + proza:
        for l in re.split(r"[;.]\s", rl):
            if re.search(r"\b(?:не|ледь не|мало не|міг|могла|якби)\s+" + POMER, l, re.I):
                continue
            for m in list(re.finditer(rf"([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)\s+(?:[а-яіїєґ'ʼ’]+\s+)?{POMER}\b", l)) \
                    + list(re.finditer(rf"\b{POMER}\s+([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)", l, re.I)):
                w = m.group(1)
                # присвійне («Ґайсина дочка», «мати Аудагісового») — помер хтось інший; «Сваніла-сусід» — тезко
                if re.search(r"(ого|ому|ової|ових|ова|ів|ин|ина|ину|ині)$", w) or l[m.end(1):m.end(1) + 1] == "-" \
                        or l[max(0, m.start(1) - 1):m.start(1)] == "-":
                    continue
                x = znaity(w) if znaiomyi(w, osnovy_imen) else None
                if x and x["imya"] not in bachyly:
                    bachyly.add(x["imya"])
                    smert_zapysana(x)
    for l in podii.splitlines():
        if "†" not in l:
            continue
        for m in re.finditer(r"†\s*([^,;:(\n]+)", l):
            frag = m.group(1).strip(" *")
            pershe = (slova(frag) or [""])[0]
            imya = pershe if pershe[:1].isupper() and znaiomyi(pershe, osnovy_imen) else None
            x = znaity(imya) if imya else None
            if x:
                if x["imya"] not in bachyly:
                    bachyly.add(x["imya"])
                    smert_zapysana(x)
            elif re.search(r"дитин|немовл|син|дочк", frag):
                dvir = re.search(r"в\s+(\S+?)(?:ому|ім|ових|ового)?\s+двор", frag)
                if dvir:
                    kl = osnova(dvir.group(1))[:5]
                    ryad = [r for r in M["selo"]["dvory"]["riadky"]
                            if kl in json.dumps(r, ensure_ascii=False) and "†" in json.dumps(r, ensure_ascii=False)]
                    if not ryad:
                        Z.dodaj("Смерті", f"«{frag}» — у рядку цього двору (mayno.json → selo.dvory) смерті нема",
                                "mayno.json → selo.dvory.riadky: hto, ruky")
                    if not any(kl in x["imya"] and "pom" in x for x in vsi_lyudy):
                        Z.dodaj("Смерті", f"«{frag}» — безіменна смерть: в lyudy.json нема запису (сторінка «Хто є хто» її не покаже)",
                                "lyudy.json: «Дитина <двору>», nar, pom, pom_mis — якщо людина надовго в пам'яті села", porada=True)

    # 3. Народження: «Народився Гундісів син», «у Гундісової жінки хлопчик», «Народився один (Гундісів, жовт.)»
    for rl in podii.splitlines() + proza:
        if re.search(r"\b(?:я|мене)\s+(?:народи|родила)|\bколи\s+(?:\S+\s+)?(?:народи|родила)", rl, re.I):
            continue  # «я народився» — про оповідача, давнє
        for l in re.split(r"[;.,]\s", rl):  # окремі твердження: «Ауділа народила дочку», «Народився один (Гундісів, жовт.)»
            if not re.search(r"[Нн]ародил|[Нн]ародився|[Нн]ародилась|\bнар\.|хлопчик|дівчинк|\b[Рр]одила\b", l) \
                    or re.search(r"народжених", l):
                continue
            roky = sorted({int(a) for a, _ in rik_z(rl)} | {int(a) for a, _ in rik_z(tj[:300])}
                          | {int(a) + 1 for a, b in rik_z(tj[:300]) if b})
            # мати — підмет («Ауділа народила», «Аудофледа родила»); батьки — «у Гундіса народився»
            pidmet = {m.group(1) for m in re.finditer(r"([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)\s+(?:народил|родила)", l)}
            pidmet |= {m.group(1) for m in re.finditer(r"\b[Уу]\s+([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)\s+(?:[а-яіїєґ'ʼ’]+\s+)?народи", l)}
            for w in slova(l):
                prysv = re.search(r"(ів|ин|ова|ової|ового|ових)$", w)
                if not w[:1].isupper() or not (prysv or w in pidmet):
                    continue  # батьків названо присвійно («Гундісів», «Гундісової») або мати — підмет («Ауділа народила»)
                bat = znaity(w)
                if not bat:
                    continue
                ob = osnova(bat["imya"].split(" (")[0])
                dity = [x for x in vsi_lyudy if x is not bat and ob in (x["imya"] + " " + x.get("hto", "")[:160])
                        and (x.get("nar") in roky or any(re.search(rf"нар\.[^;]*{r}", x.get("hto", "")) for r in roky))]
                if not dity:
                    Z.dodaj("Народження", f"«{l.strip(' -*')[:100]}» — дитини ({bat['imya']}, {roky}) нема в lyudy.json",
                            "lyudy.json (+ zdorovya.json; з осені 386 рушій сам заводить «Немовля (…)» — тоді `zdorovya.py imya`; ім'я — навесні, до того «<батьків> син (рік)»)")
                    continue
                o_bat = next((o for o in R["osoby"] if o.get("lyudy") == bat["imya"]), None)
                if o_bat and not any(o.get("lyudy") == d["imya"] for d in dity for o in R["osoby"]):
                    Z.dodaj("Народження", f"{dity[0]['imya']} — батьки в дереві, а дитини в rodovid.json нема", "rodovid.json → osoby (bat)")

    # 4. Речі
    from inventar import MATCH
    reg_rechi = [(rx, i) for rx, i in MATCH if i not in ("zerno", "sino", "drova", "sil", "miaso", "ryba", "kizyak",
                                                         "yama", "luh", "smuhy", "horod", "khata", "korova", "vil",
                                                         "telia", "vivtsia", "kurka", "huska", "dynarii", "syr",
                                                         "pes", "kit", "baran", "bychok", "piven", "starti", "plata",
                                                         "ripa", "kadka", "solonyna", "lii", "med", "plody",
                                                         "horikh", "zholud", "stizhok", "nasinnia", "pyvo", "horokh",
                                                         "tsybulia", "hryb", "shkira", "triska", "doshchechka")]
    reg_rechi += [(r"ложк", "lozhka"), (r"миск", "myska"), (r"намист", "namysto"), (r"кільц|перстен", "kiltse"),
                  (r"гребін|гребен", "hrebin"), (r"казан", "kazan"), (r"відр", "vidro")]
    mayno_txt = json.dumps(M, ensure_ascii=False).lower()
    tekst_rechei = "\n".join(v for k, v in sj.items() if k in ("Події", "Господарство", "Побут і режим", "Люди", "Майно", "Речі"))
    vzhe = set()
    DIYE = r"(?:дав|віддав|взяв|забрав|поклав|продав|виміняв|купив|подарував|отримав|зробив|сплів|пошив|змайстрував|знайшов|загубив|зламав)"
    for l in tekst_rechei.splitlines():
        for rech in re.split(r"[;:.]\s|,\s(?=[+−])", l):  # окремі твердження рядка («+ ложка для Тели, − 1 горщик»)
            ll = rech.lower()
            # «річ — Комусь», «річ → Комусь», «річ — собі / у могилу / в двір», або дієслово передачі
            perekhid = (re.search(r"(—|→)\s*(?:[А-ЯІЇЄҐ]|собі|у могил|в двір|у двір)", rech) or re.search(rf"\b{DIYE}", ll)
                        or re.match(r"\s*(?:-\s*)?(?:Речі:\s*)?[+−]\s", rech))  # «Речі: + ложка для Тели»
            if not perekhid:
                continue
            pered = ll[:perekhid.start()] if perekhid.re.pattern.startswith("(—") else ll
            # хто отримав: людина з великої після «—/→» або після дієслова передачі («віддав Гундісові»)
            kh = None
            for mk in re.finditer(r"(?:—|→|\bдав|\bвіддав|\bподарував|\bпродав|\bпередав)\s+(?:[а-яіїєґ'ʼ’]+\s+)?([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)", rech):
                w = mk.group(1)
                dali = rech[mk.end(1):].split()
                if dali and re.fullmatch(r"[а-яіїєґ'ʼ’]+(?:в|ла|ли|ло)", dali[0]):
                    continue  # «спис — Гайна виміняв»: ім'я тут підмет, а не хто отримав
                if znaiomyi(w, osnovy_imen) and not re.search(r"(ого|ому|ової|ових|ова|ин|ина|ину)$", w):
                    kh = znaity(w)
                    if kh:
                        break
            for rx, i in reg_rechi:
                mo = re.search(rx, pered)
                if not (mo and kh) or ("kh", i) in vzhe:
                    continue
                vzhe.add(("kh", i))
                ok_ = osnova(kh["imya"].split(" (")[0])[:4].lower()
                ryadky_ = [r for r in vsi_ryadky(M) if re.search(rx, r[0].lower())]
                kl_kh = next((k for k, v in LATYN.items() if v == kh["imya"] and k in M), None)
                if not (any(ok_ in json.dumps(r, ensure_ascii=False).lower() for r in ryadky_)
                        or (kl_kh and re.search(rx, json.dumps(M[kl_kh], ensure_ascii=False).lower()))
                        or re.search(rx, kh.get("hto", "").lower())):
                    Z.dodaj("Речі", f"«{rech.strip(' -*')[:110]}» — що «{mo.group(0)}…» тепер у {kh['imya']}, ніде не записано",
                            f"mayno.json: у рядку речі 4-те поле (доля) — «{kh['imya']} …», або річ у переліку {kh['imya']}; чи lyudy.json → hto")
            for rx, i in reg_rechi:
                mm = re.search(rx, pered)
                if mm and i not in vzhe and not re.search(rx, mayno_txt):
                    vzhe.add(i)
                    Z.dodaj("Речі", f"«{rech.strip(' -*')[:110]}» — речі «{mm.group(0)}…» нема ніде в mayno.json (інвентар і двір її не покажуть)",
                            "mayno.json → ansila / <оповідач> / selo.rechi / dvir_*: рядок [що, скільки, звідки, доля]")

    # 5. Пам'ять стану ↔ mayno.json
    pam = sj.get("Пам'ять стану", "")
    s = M["selo"]
    hud = {r[0]: r[1] for r in s.get("hudoba", [])}
    kom = {r[0]: r[1] for r in s.get("komora", [])}
    rec = {r[0]: r[1] for r in s.get("rechi", [])}

    def chyslo(t):
        m = re.search(r"−?\d+(?:[,.]\d+)?", str(t).replace("≈", ""))
        return float(m.group(0).replace(",", ".").replace("−", "-")) if m else None

    para = [("корів", hud.get("корови")), ("волів", hud.get("воли")), ("молодняку", hud.get("молодняк ВРХ")),
            ("овець", hud.get("вівці")), ("кур", hud.get("кури")), ("гусей", hud.get("гуси")),
            ("зерна", kom.get("зерно")), ("сіна", kom.get("сіно")), ("дров", kom.get("дрова")),
            ("солі", rec.get("сіль")), ("срібла", rec.get("срібло — денарії"))]
    ostannii = max((int(m.group(1)) for f in (KOR / "chapters").glob("*.md")
                    if (m := re.match(r"(\d+)-", f.name))), default=n)
    if pam and n == ostannii:  # mayno.json — стан після останнього розділу; старіші розділи звіряти нема з чим
        pam_ = pam.split("свій двір")[0]  # далі — худоба Гайниного двору, окремий облік
        for slovo, v in para:
            m = re.search(rf"{slovo}\s*≈?\s*(\d+(?:[,.]\d+)?)", pam_)
            if not m or v is None:
                continue
            a, b = float(m.group(1).replace(",", ".")), chyslo(v)
            if b is None or abs(a - b) > max(0.15, abs(b) * 0.05):
                Z.dodaj("Двір", f"«Пам'ять стану»: {slovo} {m.group(1)}, а mayno.json — {v}",
                        "mayno.json → selo (hudoba / komora / rechi) або виправити журнал")

    # 5а. Свій двір оповідача («свій двір — корова Оди, телиця, 4 вівці, 2 кури») ↔ mayno.json → dvir_<оповідач>
    if pam and n == ostannii and "свій двір" in pam:
        hr = M.get("geroi") or ""
        kl_dv = next((k for k in M if k.startswith("dvir_") and k[5:9] == hr[:4]), f"dvir_{hr}")  # hayna → dvir_hayny
        dv = M.get(kl_dv, {})
        maino = [r for r in dv.get("maino", []) if isinstance(r, list) and len(r) > 1]
        seg = pam.split("свій двір", 1)[1].split("|")[0]
        for m in re.finditer(r"(\d+)\s+([а-яіїєґ'ʼ’]{3,})", seg):
            k = osnova(m.group(2))[:4]
            r = next((r for r in maino if r[0].lower().startswith(k)), None)
            if r and chyslo(r[1]) is not None and chyslo(r[1]) != float(m.group(1)):
                Z.dodaj("Двір", f"«Пам'ять стану», свій двір: {m.group(2)} {m.group(1)}, а mayno.json → {kl_dv} — {r[1]}",
                        f"mayno.json → {kl_dv}.maino і selo.dvory (рядок цього двору)")
            # той самий двір у рядку села (план села, «Хто є хто») — mayno.json → selo.dvory
            imya_hr = osnova(LATYN.get(hr, hr))[:4]
            rs = next((x for x in M["selo"].get("dvory", {}).get("riadky", [])
                       if imya_hr and str(x.get("dvir", "")).startswith(imya_hr)), None)
            if rs:
                mm2 = re.search(rf"(\d+)\s+{re.escape(osnova(m.group(2))[:4])}", str(rs.get("maiut", "")))
                if mm2 and mm2.group(1) != m.group(1):
                    Z.dodaj("Двір", f"«Пам'ять стану», свій двір: {m.group(2)} {m.group(1)}, а рядок двору в селі (selo.dvory, двір {rs.get('n')}) — {mm2.group(1)}",
                            "mayno.json → selo.dvory.riadky → maiut")
            if not r and maino:
                Z.dodaj("Двір", f"«Пам'ять стану», свій двір: {m.group(1)} {m.group(2)} — рядка нема в mayno.json → {kl_dv}",
                        f"mayno.json → {kl_dv}.maino")

    # 6. Пори → таблиця «Підсумок пори»
    # «Зима 385/86» і «Зима 385/386» — той самий ключ «зима» 385/86 (як у check.py)
    pory = dict.fromkeys(f"«{m.group(1).lower()}» {m.group(2)}" + (f"/{m.group(3)}" if m.group(3) else "")
                         for m in re.finditer(r"^## (Осінь|Зима|Весна|Літо) (\d{3})(?:/\d?(\d{2}))?", tr, re.M))
    for kl in pory:
        m = re.match(r"«(\S+)» (\S+)", kl)
        if kl not in M.get("pidsumky_por", {}):
            Z.dodaj("Двір", f"пора {m.group(1)} {m.group(2)} у розділі, а таблиці {kl} в mayno.json → pidsumky_por нема",
                    "python3 tools/yadro.py pidsumok <пора> --rik N")

    # 7. Персонаж і дати стану
    geroi = M.get("geroi")
    navychky = sj.get("Навички", "")
    if navychky and geroi:
        kartka = ST / f"{geroi}.md"
        kt = kartka.read_text(encoding="utf-8") if kartka.exists() else ""
        # рядки таблиці навичок картки: «| Назва | **рівень** | …»
        tabl = [(r[0].strip(), r[1]) for r in (x.strip("|").split("|") for x in kt.splitlines()
                                                if x.startswith("|") and not x.startswith("|---")) if len(r) > 1]
        for l in navychky.splitlines():
            mm = re.match(r"^-\s*\**([^—→:0-9\[*]+?)\s*(?:\d|\[|—|→|:|\*)", l)
            if not mm:
                continue
            nazva = mm.group(1).strip()
            kl = [osnova(w).lower()[:5] for w in slova(nazva) if len(w) > 3][:2]
            ryad = next((r for r in tabl if kl and all(k in r[0].lower() for k in kl)), None)
            if not ryad:
                Z.dodaj("Персонаж", f"навичка «{nazva}» з журналу — нема рядка в таблиці навичок state/{geroi}.md", f"state/{geroi}.md §4 — таблиця навичок")
                continue
            rz = re.search(r"(?:→|—)\s*(\d(?:–\d)?)\b(?!.*(?:→|—)\s*\d)", l)
            if rz and rz.group(1) not in ryad[1]:
                Z.dodaj("Персонаж", f"навичка «{nazva}»: журнал — рівень {rz.group(1)}, картка — {ryad[1].strip()}", f"state/{geroi}.md §4 — рівень у таблиці")
    if n == ostannii:
        if f"{n}" not in json.dumps(M.get("na_datu", {}), ensure_ascii=False):
            Z.dodaj("Двір", f"mayno.json → na_datu не каже «цикл {n}» — сторінка двору показує стару дату", "mayno.json → na_datu.selo")
        if "_hromada_na" in S and f"{n}" not in S["_hromada_na"]:
            Z.dodaj("Двір", f"stosunky.json → _hromada_na не каже «цикл {n}»", "stosunky.json → hromada, _hromada_na")

    # 8. Здоров'я з тексту глави → zdorovya.json (вказівка Дена: кожна хвороба й рана — з ознаками наперед;
    #    рубець, кашель, кульгавість у главі — запис ознаки, інакше рушій здоров'я їх не знає)
    # оповідач глави: з шапки журналу («оповідач — Гайна»); без шапки — теперішній, а до його року — попередній (Ансіла)
    geroi_id = M.get("geroi", "")
    o_geroi = next((o for o in R["osoby"] if o.get("id") == geroi_id), None)
    mo = re.search(r"оповідач\w*\s*[—:-]\s*([А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+)", tj[:600])
    if mo and znaity(mo.group(1)):
        x_op = znaity(mo.group(1))
        o_op = next((o for o in R["osoby"] if o.get("lyudy") == x_op["imya"]), None)
        if o_op and o_op is not o_geroi:
            o_geroi = o_op
    elif o_geroi:
        rr = re.search(r"оповідач з[^\d]*(\d{3})", o_geroi.get("rol", ""))
        if rr and (not roky_hl or max(roky_hl) < int(rr.group(1))):
            # до його року — той, хто став оповідачем найпізніше перед главою (у ролі «оповідач з … NNN»), а без такого — Ансіла
            buly = sorted((int(q.group(1)), o["id"]) for o in R["osoby"] if (q := re.search(r"оповідач з[^\d]*(\d{3})", o.get("rol", ""))) and roky_hl and int(q.group(1)) <= max(roky_hl))
            kol = buly[-1][1] if buly else "ansila"
            o_geroi = next((o for o in R["osoby"] if o.get("id") == kol), o_geroi)
    geroi_imya = (o_geroi or {}).get("lyudy") or LATYN.get(geroi_id, "")
    rodychi = {}
    if o_geroi:
        for b in o_geroi.get("bat", []):
            ob = next((o for o in R["osoby"] if o.get("id") == b), None)
            if ob and ob.get("lyudy"):
                rodychi["мати" if ob.get("stat") == "ж" else "батько"] = ob["lyudy"]
    ROLI = [(r"\bмат(?:и|ір|ері|ір'ю|ір’ю)\b", "мати"), (r"\bбатьк(?:о|а|ові|ом)\b", "батько")]
    PERSHA = r"\b(?:я|мене|мені|мною|мій|моя|моє|мою|моїй|мого|моєї)\b"

    def khto_tut(l, poz):
        """Хто з людей у реченні найближчий перед словом про здоров'я (або перший після)."""
        kand = []
        if re.match(r"\W*(?:він|вона|воно|вони)\b", l, re.I):
            return None  # «Він лежав у матері на руках… і кашляв» — підмет без імені
        for m in re.finditer(r"[А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+", l):
            w = m.group(0)
            if re.search(r"(ого|ому|ової|ових|ова|ів|ин|ина|ину|ині)$", w) or w in sluzhbovi:
                continue  # «в Аудагісовому дворі» — хтось інший, без імені
            x = znaity(w) if znaiomyi(w, osnovy_imen) and w.lower() not in mali else None
            if x:
                kand.append((m.start(), x["imya"], True))
        for m in re.finditer(r"\b(?:він|вона|його|її|йому|їй|ним|нею|нього|неї)\b", l, re.I):
            kand.append((m.start(), None, False))  # «я бачив його: кашель…» — кашляє не оповідач
        for rx, rol in ROLI:
            for m in re.finditer(rx, l, re.I):
                if rol in rodychi:
                    kand.append((m.start(), rodychi[rol], True))
        for m in re.finditer(PERSHA, l, re.I):
            if geroi_imya:
                kand.append((m.start(), geroi_imya, False))
        pered = sorted(k for k in kand if k[0] <= poz)
        if pered:
            if pered[-1][1] is None:  # займенник — то назване ім'я перед ним, якщо воно є
                imenni = [k for k in pered if k[2]]
                return imenni[-1][1] if imenni else None
            return pered[-1][1]
        # після слова — лише в тій самій частині речення («Гарячка взяла мене», «Кашель прийшов до мене»)
        pislia = sorted(k for k in kand if k[0] > poz and k[1]
                        and (not k[2] or not re.search(r"[,;:—]", l[poz:k[0]])))  # ім'я — у тій самій частині, «я» — будь-де
        return pislia[0][1] if pislia else None

    # пори глави → порядкові номери (як zdorovya.py indeks): ознака має бути саме з цих пір, не «того ж року»
    PORY_Z = ["осінь", "зима", "весна", "літо"]
    k_hl = set()
    for kl in pory:
        mk = re.match(r"«(\S+)» (\d{3})", kl)
        if mk and mk.group(1) in PORY_Z:
            pz, rk = mk.group(1), int(mk.group(2))
            k_hl.add(4 * (rk if pz in ("осінь", "зима") else rk - 1) + PORY_Z.index(pz))

    def v_rokakh(o):
        if k_hl and isinstance(o.get("k"), int):
            return o["k"] in k_hl or o["k"] == min(k_hl) - 1  # хвороба з попередньої пори ще тягнеться («слабка до осені»)
        koly = o.get("koly", "")
        return any(str(y) in koly or (y != roky_hl[0] and f"/{str(y)[-2:]}" in koly) for y in roky_hl)

    bacheno_zd = set()
    for rl in proza + podii.splitlines():
        for l in re.split(r"[;]\s|(?<=[.!?])\s", rl):
            for rx, liniia in ZDOROVYA:
                m = re.search(rx, l, re.I)
                if not m:
                    continue
                if re.search(r"\b(?:не|ні|без|більше не)\s+(?:\w+\s+)?\w*$", l[:m.start()], re.I) \
                        or re.search(r"^[^,;—]*?\b(?:не було|нема|немає|минув|минула|минуло)\b", l[m.start():], re.I):
                    continue  # «кашлю не було», «не закашлявся», «більше не кульгає»
                imya = khto_tut(l, m.start())
                if not imya or (imya, liniia) in bacheno_zd:
                    continue
                bacheno_zd.add((imya, liniia))
                x = lyudy.get(imya)
                if x and x.get("pom") and roky_hl and x["pom"] < roky_hl[0]:
                    continue
                if imya in ZD.get("ne_vidstezhuiutsia", {}):
                    continue
                h = ZD["lyudy"].get(imya)
                rech = l.strip(" -*")[:100]
                if not h:
                    Z.dodaj("Здоров'я", f"{imya}: «{rech}» — у zdorovya.json нема запису цієї людини",
                            f"python3 tools/zdorovya.py zavesty «{imya}» --vahy … --chomu …")
                    continue
                oz = h.get("oznaky", [])
                if any(v_rokakh(o) and (o.get("liniia") == liniia or re.search(rx, o.get("shcho", ""), re.I))
                       for o in oz):
                    continue
                if re.search(STALI, m.group(0), re.I) and not re.search(NOVE, l, re.I):
                    stare = " ".join([o.get("shcho", "") for o in oz] + h.get("nazavzhdy", []) + [(x or {}).get("hto", "")])
                    if re.search(STALI, stare, re.I):
                        continue  # давнє й назавжди (кульгає з 368-го) — уже записано
                Z.dodaj("Здоров'я", f"{imya}: «{rech}» — у zdorovya.json нема ознаки «{liniia}» за {', '.join(k.replace('«', '').replace('»', '') for k in pory) or '/'.join(map(str, roky_hl))}",
                        f"python3 tools/zdorovya.py knyha «{imya}» --pora <пора> --rik N --koly «міс. рік» --shcho «…» "
                        f"--liniia {liniia} --vazhkist легко|тяжко --rozdil {n}")

    # 8б. Кидок пори здоров'я (tools/zdorovya.py pora) — кожна пора глави; рушій здоров'я є з розд. 260
    if n >= PERSHYI_ROZDIL_ZDOROVYA:
        for kl in pory:
            kod_z = kl.replace("«", "").replace("»", "")
            if kod_z not in ZD.get("pory", {}):
                m = re.match(r"(\S+) (\d{3})", kod_z)
                Z.dodaj("Здоров'я", f"пора {kod_z}: кидка здоров'я не було (zdorovya.json → pory)",
                        f"{zdorovya_komanda(m.group(1), int(m.group(2)))} — до тексту пори")

    # 9. Шлюби з глави → rodovid.json → para (обидва боки), lyudy.json
    SHLIUB = (r"одружи(?:вся|лась|лися|лись)|вийш(?:ла|ов) (?:заміж )?за\b|взя(?:в|ла) (?:собі )?(?:за жінку|заміж|жінкою)|"
              r"привів (?:у двір |до хати )?жінку|весілля|побрал(?:ися|ись)|віддали за\b")
    for rl in proza + podii.splitlines():
        for l in re.split(r"[;]\s|(?<=[.!?])\s", rl):
            m = re.search(SHLIUB, l, re.I)
            if not m or re.search(r"\b(?:не|якби|хоче|хотів|хотіла|подума|треба|може|шука|сват)", l[:m.start()][-40:], re.I):
                continue
            imena = []
            poch = max([0] + [x.end() for x in re.finditer(r"[,;:—]", l[:m.start()])])
            kin = min([len(l)] + [m.end() + x.start() for x in re.finditer(r"[,;:—(]", l[m.end():])])
            chastyna = l[poch:kin]
            for mm in re.finditer(r"[А-ЯІЇЄҐ][а-яіїєґ'ʼ’]+", chastyna):
                w = mm.group(0)
                if re.search(r"(ого|ому|ової|ових|ова|ів|ин|ина|ину|ині)$", w) or w in sluzhbovi:
                    continue
                x = znaity(w) if znaiomyi(w, osnovy_imen) and w.lower() not in mali else None
                if x and x["imya"] not in imena:
                    imena.append(x["imya"])
            if re.search(PERSHA, chastyna, re.I) and geroi_imya and geroi_imya not in imena:
                imena.insert(0, geroi_imya)
            rech = l.strip(" -*")[:100]
            if len(imena) < 2:
                if imena:
                    Z.dodaj("Шлюби", f"«{rech}» — шлюб, але другої людини нема в lyudy.json (без імені чи нова)",
                            "lyudy.json + rodovid.json (para в обох) — або «вдова з …» як нова людина", porada=True)
                continue
            a, b = imena[0], imena[1]
            oa = next((o for o in R["osoby"] if o.get("lyudy") == a), None)
            ob = next((o for o in R["osoby"] if o.get("lyudy") == b), None)
            if not oa and not ob:
                continue  # чужа родина, не в дереві
            if not (oa and ob):
                Z.dodaj("Шлюби", f"«{rech}» — {b if oa else a} нема в родовому дереві", "rodovid.json → osoby (+ para в обох)")
                continue
            if ob["id"] not in oa.get("para", []) or oa["id"] not in ob.get("para", []):
                Z.dodaj("Шлюби", f"«{rech}» — у дереві {a} і {b} не пара", f"rodovid.json → {oa['id']}.para і {ob['id']}.para")
    return 0


def zagalne(Z, L, R, ZD, M):
    """8. Одна людина — одна правда: роки смерті й причини між файлами; речі померлих."""
    vsi = {x["imya"]: x for x in L["lyudy"] + L.get("bez_viku", [])}
    lyudy = {x["imya"]: x for x in L["lyudy"]}
    znaity = shukach(L["lyudy"] + L.get("bez_viku", []))
    # речі померлих: кожна з долею; доля «Гайні …» — річ є в переліку живого
    for kl, v in M.items():
        if not isinstance(v, dict) or "odyah" not in v and "znaryaddya" not in v:
            continue
        vlasnyk = lyudy.get(LATYN.get(kl, kl))
        if not vlasnyk or "pom" not in vlasnyk:
            continue
        for sp in ("odyah", "znaryaddya", "zapysy"):
            for r in v.get(sp, []):
                if r[0].startswith("_") or r[1] in ("нема", "—", "0"):
                    continue
                if len(r) < 4 or not r[3].strip():
                    Z.dodaj("Речі", f"{vlasnyk['imya']} помер, а в його речі «{r[0]}» нема долі (куди пішла — 4-те поле)", f"mayno.json → {kl}.{sp}")
                    continue
                doli = r[3]
                m = re.match(r"\s*([А-ЯІЇЄҐ][а-яіїєґ']+)", doli)
                if not m:
                    continue
                kh = znaity(m.group(1))
                if not kh or "pom" in kh:
                    continue
                hr = M.get("geroi")  # ключ оповідача в mayno.json («hayna» ↔ «Гайна»)
                kl_kh = hr if hr in M and osnova(kh["imya"].split(" (")[0]) == osnova(LATYN.get(hr, hr)) else None
                sl = slova(r[0].split(",")[0].split("(")[0]) or slova(r[0])
                stem_rechi = (osnova(sl[-1]) if sl else r[0])[:5].lower()
                if kl_kh:
                    sp_kh = json.dumps(M[kl_kh], ensure_ascii=False).lower()
                    if stem_rechi not in sp_kh:
                        Z.dodaj("Речі", f"«{r[0]}» (річ: {vlasnyk['imya']}) пішла до: {kh['imya']} — так каже доля в mayno.json, а в переліку mayno.json → {kl_kh} її нема",
                                f"mayno.json → {kl_kh}: рядок «{r[0]}»")
                elif stem_rechi not in (kh.get("hto", "") + json.dumps(M["selo"].get("lyudy", []), ensure_ascii=False)).lower():
                    Z.dodaj("Речі", f"«{r[0]}» (річ: {vlasnyk['imya']}) → {kh['imya']}: ні в lyudy.json → hto, ні в mayno.json цього не видно",
                            "lyudy.json → hto (коротко) або mayno.json")

    # дублі, прибрані 16.12.2026: не повертати другу копію (вона розходиться з першою)
    for kl, kudy in (("zerno", "зерно — selo.komora (історія 382–383 — selo.zerno_382_383)"),
                     ("zemlya", "смуги, луки, город — selo.dilianky")):
        if kl in M.get("selo", {}):
            Z.dodaj("Дублі", f"mayno.json → selo.{kl} знову є", kudy)
    for kl, v in M.items():
        if isinstance(v, dict) and "vik" in v and ("odyah" in v or "znaryaddya" in v):
            Z.dodaj("Дублі", f"mayno.json → {kl}.vik: вік записано текстом — він застаріє",
                    "прибрати: вік на сторінці рахує check.vik (inventar.vik_na_datu)")
    # давні разові скрипти кидків у journal/ — записи, звідки кидок (на них посилається стан); нових не писати:
    # додатковий кидок — лише tools/dod.py (CLAUDE.md, цикл, п. 9)
    davni = {"dod_ditia6", "dod_dvir14_prychyna", "dod_dvory_imena", "dod_dvory_imena2", "dod_dvory_imena3",
             "dod_dvory_imena4", "dod_imena", "dod_imena2", "dod_imena_roli", "dod_kartky", "dod_piven", "dod_ridnia",
             "dod_skrynia", "rechi_start", "zdorovya_inshi", "zdorovya_mynule", "zdorovya_pochatok"}
    for f in sorted((KOR / "journal").glob("*.py")):
        if f.stem not in davni:
            Z.dodaj("Дублі", f"journal/{f.name}: новий разовий скрипт кидка — він дублює tools/dod.py",
                    "кинути через `python3 tools/dod.py \"<питання>\" \"варіант=вага\" … --chomu \"…\"` і прибрати скрипт")
    if "poshtuchno" in M.get("znos", {}):
        Z.dodaj("Дублі", "mayno.json → znos.poshtuchno знову є: кожна річ окремо живе лише в znos.rechi (друга копія застаріє)",
                "перенести в znos.rechi (`yadro.py rechi nova …`) і прибрати znos.poshtuchno")
    s_ = M.get("selo", {})
    if "yidtsi" in s_ and s_.get("dushi") != len(s_["yidtsi"]):
        Z.dodaj("Дублі", f"selo.dushi = {s_.get('dushi')}, а в selo.yidtsi {len(s_['yidtsi'])} людей — рушій їсть за dushi, голод кидає за yidtsi",
                "mayno.json → selo: звести dushi з yidtsi (хто їсть із комори)")
    try:
        import check
        for r in check.kanon():
            Z.dodaj("Віки", r, "state/kanon.md: таблиця віків — числа лише з `python3 tools/check.py <рік>`")
    except Exception as e:  # noqa: BLE001
        Z.dodaj("Віки", f"не звірив kanon.md з check.vik: {e}", "—", porada=True)
    # будівлі: одне місце — rozbudova.budivli (рушій і сторінка двору читають звідти, budova.budivli_riadky)
    rb = M.get("rozbudova", {})
    if "budivli" in M.get("selo", {}):
        Z.dodaj("Будівлі", "mayno.json → selo.budivli знову є: будівлі живуть лише в rozbudova.budivli (друга копія розійдеться)",
                "перенести рядки в rozbudova.budivli (riadok, kilkist, pro) і прибрати selo.budivli")
    for bid, b in rb.get("budivli", {}).items():
        if not b.get("pro") and b.get("riadok"):  # без riadok будівля на сторінці двору не показується
            Z.dodaj("Будівлі", f"«{b.get('nazva', bid)}»: нема «pro» — сторінка двору покаже порожню картку",
                    f"mayno.json → rozbudova.budivli.{bid}.pro")
        for pole in ("dakh_rik", "stovpy_rik"):
            if isinstance(b.get(pole), int) and str(b[pole]) not in b.get("pro", ""):
                Z.dodaj("Будівлі", f"«{b.get('nazva', bid)}»: {pole} = {b[pole]}, а в описі («pro») цього року нема",
                        f"mayno.json → rozbudova.budivli.{bid}: звести рік і опис (після `budova zrobyty` — дописати опис)")
    # руки двору для будови — люди з lyudy.json; частку дня рушій рахує сам (вік, смерть, здоров'я)
    for x in rb.get("ruky", []):
        if not znaity(x.get("hto", "")):
            Z.dodaj("Будівлі", f"rozbudova.ruky: «{x.get('hto')}» — нема в lyudy.json", "lyudy.json або виправити ім'я")
        if "chastka" in x:
            Z.dodaj("Будівлі", f"rozbudova.ruky: {x.get('hto')} — вписано «chastka», а її рушій рахує з віку й здоров'я",
                    "mayno.json → rozbudova.ruky: прибрати chastka")
    # рішення будови записано для кожної пори, де рушій казав «будова: ТРЕБА»
    for znak, zn in M.get("pidsumky_por", {}).items():
        if any(str(t).startswith("будова: ТРЕБА") for t in zn.get("tysk_zapysu", [])):
            e = rb.get("pory", {}).get(znak) or {}
            if not (e.get("ld") or e.get("ne")):
                Z.dodaj("Будівлі", f"{znak}: рушій казав «будова: ТРЕБА», а рішення будови не записано (ні зробленого, ні «не будуємо»)",
                        "`yadro.py budova zrobyty …` або `yadro.py budova ne …` за розділом")
    # карти: місце з heohrafiya.json, якого не малює жодна карта
    try:
        geo = chytaj_json("heohrafiya.json")
        kod_kart = (KOR / "tools" / "build_book.py").read_text(encoding="utf-8") + (KOR / "tools" / "karty_hud.py").read_text(encoding="utf-8")
        for mi in geo.get("mistsya", []):
            if mi.get("id") and not re.search(r"[\"']" + re.escape(mi["id"]) + r"[\"']", kod_kart):
                Z.dodaj("Карти", f"«{mi.get('nazva', mi['id'])}» є в heohrafiya.json, але жодна карта його не малює",
                        "tools/karty_hud.py → потрібна карта", porada=True)
    except Exception as e:  # noqa: BLE001
        Z.dodaj("Карти", f"не прочитав карти: {e}", "—", porada=True)

    for imya, z in ZD.get("lyudy", {}).items():
        x = vsi.get(imya)
        if not x:
            Z.dodaj("Узгодженість", f"zdorovya.json має «{imya}», а lyudy.json — ні", "lyudy.json або перейменувати")
            continue
        sm = z.get("smert")
        if sm and "pom" not in x:
            Z.dodaj("Узгодженість", f"{imya}: у zdorovya.json є смерть, у lyudy.json нема «pom»", "lyudy.json → pom")
        if sm and "pom" in x:
            roky = [int(a) for a, _ in rik_z(sm.get("koly", ""))]
            if roky and x["pom"] not in roky:
                Z.dodaj("Узгодженість", f"{imya}: смерть {sm.get('koly')} (zdorovya.json), а pom {x['pom']} (lyudy.json)", "звести до одного")
    for o in R.get("osoby", []):
        x = vsi.get(o.get("lyudy", ""))
        if o.get("lyudy") and not x:
            Z.dodaj("Узгодженість", f"дерево: «{o.get('imya')}» посилається на «{o['lyudy']}», якої нема в lyudy.json", "rodovid.json → lyudy")
        if x:
            for k in ("nar", "mis", "pom", "pom_mis"):
                if k in o and k in x:
                    Z.dodaj("Дублі", f"дерево: {o.get('imya')} — «{k}» і в rodovid.json ({o[k]}), і в lyudy.json ({x[k]})",
                            f"rodovid.json → {o.get('id')}: прибрати «{k}» (роки — з lyudy.json)")
        if x and "pom" in x and not o.get("prych"):
            Z.dodaj("Узгодженість", f"дерево: {o.get('imya')} († {x['pom']}) без причини смерті на плитці", "rodovid.json → prych, prych_chomu")
    # пари в дереві — в обидва боки
    ids = {o.get("id"): o for o in R["osoby"]}
    for o in R["osoby"]:
        for p_ in o.get("para", []):
            if p_ not in ids:
                Z.dodaj("Шлюби", f"дерево: {o.get('imya')} — пара «{p_}», якої нема в rodovid.json", "rodovid.json → osoby")
            elif o.get("id") not in ids[p_].get("para", []):
                Z.dodaj("Шлюби", f"дерево: {o.get('imya')} → пара {ids[p_].get('imya')}, а навпаки — ні",
                        f"rodovid.json → {p_}.para")


def main(argv):
    try:
        L, R, M, ZD, S = (chytaj_json(f) for f in ("lyudy.json", "rodovid.json", "mayno.json", "zdorovya.json", "stosunky.json"))
    except Exception as e:  # noqa: BLE001
        print(f"pislya_hlavy: не прочитав стан — {e}", file=sys.stderr)
        return 2
    vf = ST / "pislya_hlavy_vyniatky.json"
    if vf.exists():
        vyniatky.update(osnova(w) for r in chytaj_json(vf.name).get("slova", []) for w in slova(r[0] if isinstance(r, list) else r))
    for o in R.get("osoby", []):
        if o.get("id") and o.get("lyudy"):
            LATYN.setdefault(o["id"], o["lyudy"])
    nomery = [int(a) for a in argv if a.isdigit()]
    if not nomery:
        nomery = [max(int(m.group(1)) for f in (KOR / "chapters").glob("*.md") if (m := re.match(r"(\d+)-", f.name)))]
    osnovy_imen, osnovy_mists, karta, mali, svit = vidomi_imena(L, R, M), vidomi_mistsia(), na_karti(), mali_slova(), vidomyi_svit()
    kod = 0
    for n in nomery:
        Z = Zvit()
        if perevir(n, Z, L, R, M, ZD, S, osnovy_imen, osnovy_mists, karta, mali, svit) == 2:
            kod = 2
            continue
        if n == nomery[-1]:
            zagalne(Z, L, R, ZD, M)
        print(f"== Розділ {n:03d}: що з глави ще не в стані ==")
        tverdi = [r for r in Z.ryadky if not r[3]]
        if not tverdi:
            print("усе записано: дерево, персонаж, інвентар, двір і карти будуються з актуального стану")
        else:
            kod = max(kod, 1)
        for zag, rr in (("", tverdi), ("Поради (не блокують):", [r for r in Z.ryadky if r[3]])):
            if not rr:
                continue
            if zag:
                print("\n" + zag)
            hrupy = {}
            for h, t, k, _ in rr:
                hrupy.setdefault(h, []).append((t, k))
            for h, rrr in hrupy.items():
                print(f"\n{h}:")
                for t, k in rrr:
                    print(f"  - {t}\n      → {k}")
        print()
    return kod


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001 — падіння скрипта не можна сплутати з «є пропуски» (код 1)
        import traceback
        traceback.print_exc()
        print("pislya_hlavy: скрипт упав — це помилка скрипта, не пропуск у стані", file=sys.stderr)
        sys.exit(2)
