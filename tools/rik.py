#!/usr/bin/env python3
"""Аркуш року — ОДИН кидок на весь цикл (вересень N — серпень N+1; з 12.12.2026, pravyla.md §0;
перехідний цикл 255 — жовтень 383 — серпень 384; до того — жовтень N — вересень N+1).

  python3 tools/rik.py <рік N+1> <урожай року N: провал|поганий|середній|добрий>
  python3 tools/rik.py <рік N+1> <урожай> --proba   — лише перевірити, що працює (не кидок, не пишеться)

Друкує й сам дописує в journal/kydky.md усе, що треба для розділу:
звіз і господарство, урожай нового року, погода, природа, віра (знак, обряд), історія (що у світі й що дійшло),
шлях героя, живий світ, двір (кожен домашній), село, стосунки.
Погода — по одному кидку на кожну пору (осінь, зима, весна, літо); запаси й знос по порах рахує
tools/yadro.py — він кубиків не кидає, тож його можна запускати після кожного рішення (розділ 3б аркуша).
Кидати ОДИН раз на цикл. Не перекидати. Що в аркуші — кидок; усе інше в розділі — рішення персонажа (так і писати в журналі).
"""
import json, pathlib, random, re, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import hospodarstvo, shlyakh, svit, kydky_log, zdorovya, kalendar  # noqa: E402

PROBA = False

R = random.Random()

POHODA = {
    "зима": [("м'яка, мокра", 30), ("звичайна", 45), ("люта: сніг по пояс, лід до дна біля берега", 25)],
    "весна": [("рання", 30), ("звичайна", 35), ("пізня, заморозок у квітні", 20), ("велика вода — розлив до городів", 15)],
    "літо": [("звичайне", 50), ("суховій зі сходу", 25), ("грози з градом", 25)],
    "осінь": [("суха, довга", 45), ("дощова — дороги стоять, зерно мокне", 35), ("ранній мороз у жовтні", 20)],
}
# Урожай з погоди пір [МОДЕЛЬ, doslidzhennya/kydky-shansy.md §5.1; 14.12.2026]: основу дає літо, весна й осінь зсувають.
# Разом ≈ провал 5 % / поганий 20 % / середній 50 % / добрий 25 % (перевірено симуляцією 200 000 років).
# Посушливе літо (суховій) ≈25 % — як Лісостеп–Степ 1900–2010 (19–33 % років, Semenova & Ovcharuk 2017).
UROZHAI_LITO = {"звичайне": {"провал": 0, "поганий": 3, "середній": 55, "добрий": 42},
                "суховій": {"провал": 17, "поганий": 40, "середній": 38, "добрий": 5},
                "град": {"провал": 2, "поганий": 26, "середній": 57, "добрий": 15}}
UROZHAI_ZSUV = {("осінь", "дощова"): {"поганий": 4, "добрий": -4}, ("осінь", "ранній мороз"): {"поганий": 4, "добрий": -4},
                ("осінь", "суха"): {"добрий": 3, "поганий": -2},
                ("весна", "пізня"): {"поганий": 8, "провал": 2, "добрий": -8}, ("весна", "велика вода"): {"поганий": 4, "добрий": -4},
                ("весна", "рання"): {"добрий": 6, "поганий": -3}}
# Погані роки йдуть парами трохи частіше, ніж навмання (Campbell & Ó Gráda 2011): після суховію торік — суховій +8 % [МОДЕЛЬ].
SUKHOVII_PISLIA = 8


def urozhai_z_pohody(pohoda):
    """Ваги урожаю з погоди пір цього циклу: літо — основа, осінь (засів озимих) і весна (сходи) зсувають."""
    lito = next(k for k in UROZHAI_LITO if k in pohoda["літо"])
    w = dict(UROZHAI_LITO[lito])
    chomu = [f"літо {lito}"]
    for (pora, slovo), zs in UROZHAI_ZSUV.items():
        if slovo in pohoda[pora]:
            for kat, dw in zs.items():
                w[kat] = max(w[kat] + dw, 0)
            chomu.append(f"{pora} {slovo}")
    return w, chomu


def lito_torik(rik):
    """Погода літа попереднього аркуша (journal/kydky.md), щоб посушливі роки могли йти парою."""
    return zdorovya.pohoda_arkusha(rik - 1).get("літо")


# Причина недороду — з тієї погоди, що зсунула шанси до поганого (UROZHAI_LITO, UROZHAI_ZSUV), щоб не суперечила аркушу.
PRYCHYNA_Z_POHODY = [("літо", "суховій", "суховій у червні–липні — колос порожній"),
                     ("літо", "град", "град перед жнивами"),
                     ("весна", "пізня", "заморозок у квітні по сходах"),
                     ("весна", "велика вода", "розлив вимочив низькі поля"),
                     ("осінь", "дощова", "мокра осінь — озимі посіяли пізно й рідко"),
                     ("осінь", "ранній мороз", "ранній мороз побив сходи озимих")]
# Коли погода пір недороду не пояснює (поганий рік при звичайній погоді — ≈3 % з літа «звичайне»): лихо не від погоди [МОДЕЛЬ].
PRYCHYNA_MISTSEVA = ["ховрахи й кобилка в хлібах", "іржа на колосі", "сажка — колос чорний", "мало рук на жнивах — осипалось"]
PRYRODA = {
    "осінь": ["олень реве в діброві", "гуси на південь — три дні небо в крику", "кабани на жолудях рвуть город", "вовки ближче до загород", "жолудів і глоду — рясно", "жолудів нема — неврожай і в діброві", "гриби після дощів", "заєць уже сірий — рано"],
    "зима": ["сайгаки зайшли зі степу — сніг на півдні", "вовчі сліди біля хліва", "сова на стрісі", "минь іде на нерест — ловиться в ополонці", "дрохви зграями на озимині", "лисиця мишкує під самим тином", "лід тріщить уночі, як дерево", "ворони над полем поховань"],
    "весна": ["крига пішла рано; щука на мілині", "ластівки під стріхою", "зозуля — рано/пізно", "терен і дика груша в цвіту — мороз може побити", "гадюки на теплому камінні", "бджоли рояться — рій у дуплі над балкою", "дрохви токують на плато", "бабаки свистять на курганах", "черемша й щавель — перша зелень"],
    "літо": ["липа цвіте — бджола гуде", "перепел б'є в хлібах", "ховрахи в житі", "оводи женуть худобу у воду", "сом узяв качку біля берега", "орел над стернею", "степ горить на півдні — дим три дні", "суниці й ожина", "комарів — хмара в заплаві"],
}
ZNAKY = [("знаку нема — рік як рік", 40), ("птах залетів у хату", 6), ("собака вив три ночі", 6), ("грім без дощу", 6), ("сова на стрісі", 6), ("затемнення сонця чи місяця — б'ють у казани", 3), ("дуб біля поля поховань уразило громом", 3), ("вода в джерелі під кручею стала каламутна", 5), ("теля чи ягня з вадою", 5), ("сон про мертвого — просить їсти", 10), ("комета або падуча зоря", 4), ("вогонь у печі згас сам", 6)]
OBRIADY = [("обряди року — як звичай, без пригод", 40), ("весняна жертва: хтось не дав свою частку — сварка громади", 10), ("весняна жертва: тварина впала не на той бік / кров не пішла — поганий знак", 8), ("найдовша ніч: слово сказали не так — шепочуться", 6), ("хтось не їв жертовного — підозра (християнин? образився?)", 6), ("поминання: на могилах хтось копав — вкрали посуд", 5), ("ворожіння на прутах (материн звичай) — випало ясне «так» чи «ні»", 8), ("чужі (гуни, втікачі) побачили обряд — сміялися або приєдналися", 5), ("оберіг: дитині чи худобі чіпляють ікло, раковину, червону нитку — після хвороби", 12)]
# Події села — лише ЧУЖІ двори; лихо свого двору кидається щопори в tools/lykho.py (через tools/pora.py kydky).
SELO = [("сватання або весілля в селі", 0.6), ("сварка на раді (межа, толока, данина)", 0.4), ("злодійство в чужому дворі", 0.2), ("пожежа в чужому дворі", 0.07), ("вовки взяли худобу в сусідньому дворі", 0.35), ("хтось пішов із села (на захід, у найми, з гунами)", 0.2), ("хтось чужий оселився", 0.2)]


def vybir(tabl):
    p, w = zip(*tabl)
    return R.choices(p, w)[0]


def vik(p, rik):
    return kalendar.vik(p["nar"], p.get("mis", 1), rik)


def zhurnal():
    f = ROOT / "journal" / "kydky.md"
    return f.read_text(encoding="utf-8") if f.exists() else ""


def vzhe_diyshla(e):
    """Чи вість про подію вже дійшла за аркушем котрогось минулого року — вдруге новиною не буває."""
    return bool(re.search(rf"^Подія {e['rik']}: {re.escape(e['shcho'][:40])}.*\n\s+вість через .*: ДІЙШЛА цього року", zhurnal(), re.M))


def main():
    if len(sys.argv) < 3 or sys.argv[2] not in hospodarstvo.KATEHORII:
        print(__doc__); sys.exit(2)
    rik, kat = int(sys.argv[1]), sys.argv[2]
    n = rik - 1
    pochatok = "жовтень" if rik <= 384 else "вересень"  # 384 — перехідний цикл 255 (жовт. 383 — серп. 384)
    kinets = "вересень" if rik <= 383 else "серпень"   # до 383 включно — старий рік жовтень–вересень
    print(f"════ АРКУШ РОКУ: {pochatok} {n} — {kinets} {rik} ════")

    print(f"\n── 1. Звіз {n} і господарство ──")
    d = hospodarstvo.load()
    hospodarstvo.rik(d, n, kat)

    print("\n── 2. Погода (по одному кидку на пору) ──")
    torik = lito_torik(rik)
    pohoda = {}
    for pora in ("осінь", "зима", "весна", "літо"):
        tabl = POHODA[pora]
        if pora == "літо" and torik and "суховій" in torik:
            tabl = [(x, w + (SUKHOVII_PISLIA if "суховій" in x else -SUKHOVII_PISLIA / 2)) for x, w in tabl]
        pohoda[pora] = vybir(tabl)
        print(f"{pora}: {pohoda[pora]}")
    if torik:
        print(f"(літо торік: {torik}" + ("; суховій двічі поспіль — шанс +8 %)" if "суховій" in torik else ")"))

    print(f"\n── 3. Урожай {rik} — з погоди пір (жнива цього літа; звіз — у наступному циклі) ──")
    w, chomu = urozhai_z_pohody(pohoda)
    ur = vybir([(k, w[k]) for k in hospodarstvo.KATEHORII])
    suma = sum(w.values())
    print(f"Урожай {rik}: {ur}  (шанси з погоди — {', '.join(chomu)}: "
          + " / ".join(f"{k} {w[k] / suma:.0%}" for k in hospodarstvo.KATEHORII) + ")")
    if hospodarstvo.pohanyi(ur):
        prych = [t for pora, slovo, t in PRYCHYNA_Z_POHODY if slovo in pohoda[pora]]
        print("Причина недороду: " + ("; ".join(prych) + " (з погоди пір)" if prych
                                      else R.choice(PRYCHYNA_MISTSEVA) + " (погода пір недороду не пояснює — лихо не від погоди)"))

    print("\n── 3б. Сезонний ланцюг (tools/yadro.py — рахує запаси й знос, кубиків не кидає; підсумок пори — вхід наступної) ──")
    print("Кожна пора — обгортка tools/pora.py (з 15.12.2026; --rik — рік, у якому пора починається): "
          "pora.py kydky (випадки з речами → огляд рушія → здоров'я, кожен кидок раз) → рішення персонажа в journal/rishennia/<рік>-<пора>.json → "
          "pora.py zapys (рішення → --zapysaty → підсумок і каркас журналу) → пора розділу й журнал → pora.py perevir.")
    for pora in ("осінь", "зима", "весна", "літо"):
        print(f"  python3 tools/pora.py kydky {pora} --rik {n if pora in ('осінь', 'зима') else rik}")
    print("Що обгортка кличе сама (вручну — лише коли треба):")
    print("Порядок: кидок випадків з речами (yadro.py rechi vypadky <пора> --rik N) → рушій → тиск → рішення персонажа (вписати в mayno.json і журнал) ; речі — yadro.py rechi lahodyty / nova / vtracheno → будова пори: yadro.py budova zrobyty <id> … "
          "або yadro.py budova ne <пора> --rik N --chomu \"…\" → той самий запуск з --zapysaty → наступна пора.")
    for pora in ("осінь", "зима", "весна", "літо"):
        r_ = n if pora == "осінь" else (f"{n}/{str(rik)[-2:]}" if pora == "зима" else rik)
        vid = " --vid 10" if pora == "осінь" and rik == 384 else ""  # цикл 255: вересень 383 уже прожито
        print(f'  python3 tools/yadro.py pora {pora} "{pohoda[pora]}" --rik {r_}{vid}')
    print("Запаси без числа ([?]) рушій не вигадує — назвати їх у циклі (ZADACHI 0: сіно 383, сухі дрова, віз).")

    print("\n── 4. Природа (по одній живій речі на пору — state/pryroda.md) ──")
    for pora in ("осінь", "зима", "весна", "літо"):
        print(f"{pora}: {R.choice(PRYRODA[pora])}")

    print("\n── 5. Віра (state/vira.md) ──")
    print("Знак: " + vybir(ZNAKY))
    print("Обряд: " + vybir(OBRIADY))

    print("\n── 6. Історія (state/khronika.json) ──")
    kh = json.loads((ROOT / "state" / "khronika.json").read_text(encoding="utf-8"))
    for f in kh["fon"]:
        if f["vid"] <= rik < f["do"]:
            print("Тло: " + f["shcho"])
            for shcho, p in f["tysk"].items():
                print(f"  {shcho}: {'ТАК' if R.random() < p else 'ні'}")
    for e in kh["roky"]:
        if n - 2 <= e["rik"] <= rik and not (e["rik"] == rik and e.get("mis", 0) >= 9) and not vzhe_diyshla(e):
            kanal, p, koly = e["dokhodyt"]
            print(f"Подія {e['rik']}: {e['shcho']} [{e['pevnist']}]")
            print(f"  вість через «{kanal}» ({koly}): {'ДІЙШЛА цього року' if R.random() < p else 'цього року не дійшла'}; для села: {e['selo']}")

    print("\n── 6б. Двір reiks під гунами (state/khronika.json → dvir_reiks; що сталося — у syly.md §0; до села — лише вістями) ──")
    for t in kh.get("dvir_reiks", {}).get("tysk", []):
        if t["vid"] <= rik < t["do"]:
            for shcho, p in t["podii"].items():
                print(f"  {shcho}: {'ТАК' if R.random() < p else 'ні'}")
            print(f"  вість про двір дійде до села цього року (збирач восени, торг, перехожі): {'так' if R.random() < 0.6 else 'ні'} [МОДЕЛЬ]")

    print("\n── 7. Шлях героя ──")
    shlyakh.rik_(rik)

    print("\n── 8. Живий світ ──")
    ly = json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))
    zd_ = zdorovya.load()
    zd, ne = zd_["lyudy"], zd_.get("ne_vidstezhuiutsia", {})  # двір і рідня — у §9; решта зі здоров'ям — тут, смерть щороку кожному
    blyzki, daleki = [], []
    for p in ly["lyudy"] + ly.get("bez_viku", []):
        h = zd.get(p["imya"], {})
        nar = p.get("nar", h.get("nar"))
        if zdorovya.mertvyi(p, h, rik) or (nar is not None and nar > rik) \
                or p.get("grupa") in zdorovya.DVIR_GRUPY or p["imya"] in ne:
            continue
        v = None if nar is None else vik(dict(p, nar=nar, mis=p.get("mis", h.get("mis", 1))), rik)
        (blyzki if p.get("grupa") == "Село над гирлом Синюхи" else daleki).append((p["imya"], v, p.get("grupa", "")))
    po_porakh = rik >= zdorovya.SMERT_PO_PORAKH_Z
    pomerly = set()
    if po_porakh:
        print("Смерть — не тут: кидком кожної пори (`zdorovya.py pora`), після хвороб і пологів тієї пори.")
    else:
        print("Смерть — кидок кожному (здоров'я: tools/zdorovya.py; причину й місяць дає `zdorovya.py smert`):")
        for imya, v, g in blyzki + daleki:
            m, chomu = zdorovya.mnozhnyk_smerti(imya, rik, hospodarstvo.pohanyi(kat))
            if R.random() < svit.shans_smerti(v) * m:
                pomerly.add(imya)
                print(f"- {imya}{'' if v is None else ', ' + str(v)} [{g}]: ПОМИРАЄ" + (f"  (здоров'я: {chomu})" if chomu else ""))
        if not pomerly:
            print("- ніхто")
    blyzki = [x for x in blyzki if x[0] not in pomerly]
    daleki = [x for x in daleki if x[0] not in pomerly]
    print("Поруч (село) — події, 3:")
    for imya, v, g in R.sample(blyzki, min(3, len(blyzki))):
        print(f"- {imya}{'' if v is None else ', ' + str(v)} [{g}]: {R.choices(*svit.podii_dlia(imya in zd))[0]}")
    print("Далеко (коло при дворі, двір reiks, сусіди) — події, 2; у розділ лише якщо дійде вість (збирач, солевози):")
    for imya, v, g in R.sample(daleki, min(2, len(daleki))):
        print(f"- {imya}{'' if v is None else ', ' + str(v)} [{g}]: {R.choices(*svit.podii_dlia(imya in zd))[0]}")

    print("\n── 9. Двір і близька рідня (Родина Ансіли й Родина брата; кожен щороку; решта учасників — у §8) ──")
    dvir = [p for p in ly["lyudy"] if p.get("grupa") in zdorovya.DVIR_GRUPY]
    dvir += [dict(p, nar=zd[p["imya"]]["nar"], mis=zd[p["imya"]].get("mis", 1)) for p in ly.get("bez_viku", [])
             if p.get("grupa") in zdorovya.DVIR_GRUPY and p["imya"] in zd and "nar" in zd[p["imya"]] and "†" not in p.get("hto", "")]
    for p in dvir:
        if (p.get("pom") and p["pom"] <= rik) or p["nar"] > rik or zd.get(p["imya"], {}).get("smert"):
            continue
        v = vik(p, rik)
        if po_porakh:
            pod, chomu = "живе на вересень; хвороби й смерть — кидком кожної пори: `tools/zdorovya.py pora`", ""
        else:
            m, chomu = zdorovya.mnozhnyk_smerti(p["imya"], rik, hospodarstvo.pohanyi(kat))
            if R.random() < svit.shans_smerti(v) * m:
                pod = "ПОМИРАЄ — причину й місяць дає `tools/zdorovya.py smert` (з ознак людини; ознака — в тексті раніше)"
            else:
                pod = "живий; хвороби — кидком кожної пори: `tools/zdorovya.py pora`"
        print(f"- {p['imya']}, {v}: {pod}" + (f"  (здоров'я: {chomu})" if chomu else ""))
        for t in zd.get(p["imya"], {}).get("nazavzhdy", []):
            print(f"      назавжди: {t}")  # заборони й наслідки — не губити (вказівка Дена 14.12.2026)

    print("\n── 9б. Здоров'я року (tools/zdorovya.py: міцність, хронічне, пошесть у селі; doslidzhennya/zdorovya.md) ──")
    viky_selo = svit.viky_bezimennykh(R, ly, d, rik)  # один кидок віку безіменних на аркуш — для пошесті й для §10
    dush_bez = len(viky_selo)  # rik_ прибирає з viky_selo померлих від пошесті
    zdorovya.rik_(R, rik, kat, PROBA, viky_selo)
    print("Кидок здоров'я кожної пори (ознаки, вагітність, пологи наперед" + (", смерть" if po_porakh else "")
          + "; кличе pora.py kydky ПІСЛЯ огляду рушія, з --holod, коли рушій показав, що зерно скінчиться цієї пори):")
    print("  (вручну не кидати — це для довідки; кидок — pora.py kydky <пора>)")
    for pora_, r_ in (("осінь", n), ("зима", n), ("весна", rik), ("літо", rik)):
        print(f"  python3 tools/zdorovya.py pora {pora_} --rik {r_} --pohoda \"{pohoda[pora_]}\"")
    if po_porakh:
        print("Смерть з пори: python3 tools/zdorovya.py smert <ім'я> --pora <пора> --rik <як у pora>")
    else:
        print(f"Смерть з аркуша: python3 tools/zdorovya.py smert <ім'я> --rik {rik} [--vid-misiatsia M]")

    print("\n── 10. Село ──")
    for shcho, p in SELO:
        print(f"{shcho}: {'ТАК' if R.random() < p else 'ні'}")
    smerti = svit.smerti_bezimennykh(R, viky_selo, hospodarstvo.pohanyi(kat))
    print(f"Смерті безіменних у селі ({dush_bez} душ без названих: {svit.selo_dushi(d)} за рядками дворів мінус "
          f"{len(svit.zhyvi_v_seli(ly, rik))} названих живих; кожна душа — свій кидок за віком, svit.shans_smerti без частки пошестей"
          + (f", поганий урожай {n} ×1,1" if hospodarstvo.pohanyi(kat) else "")
          + (f"; померлі від пошесті ({dush_bez - len(viky_selo)}) — вже не тут" if dush_bez > len(viky_selo) else "")
          + "; названі — кидком пори в tools/zdorovya.py): " + ("; ".join(smerti) if smerti else "ніхто")
          + " → рядки дворів (mayno.json selo.dvory) зменшити на померлих"
          + (" і на померлих від пошесті" if dush_bez > len(viky_selo) else ""))
    dorosly = svit.dorosly_bezimenni(R, viky_selo)
    print(f"Діти безіменних дворів, що цього року стали дорослими (15): {dorosly}"
          + (" → у рядках дворів (mayno.json selo.dvory) стільки ж перевести з «дітей» у «дорослі»; у якому дворі — де дітей найбільше чи де видно з розділу" if dorosly else ""))
    narodzh = svit.narodzhennia_bezimennykh(R, viky_selo)
    print(f"Народження в безіменних дворах (кожна душа 15–44 — кидок {svit.shans_narodzhennia_15_44():.1%}; "
          "названі — кидком вагітності в tools/zdorovya.py): " + ("; ".join(narodzh) if narodzh else "нікого")
          + (" → рядки дворів збільшити на дітей (дитина до року ще може померти — кидок наступного року)" if narodzh else ""))

    print("\n── 10б. Двори села (тріска; selo.dvory — hospodarstvo-torhivlya.md §5.7) ──")
    svit.dvory_rik(d, kat, R)

    print("\n── 11. Стосунки (state/stosunky.json — 2 пари зсуваються; причину взяти з подій року) ──")
    st = json.loads((ROOT / "state" / "stosunky.json").read_text(encoding="utf-8"))
    # лише пари живих (перевірка 15.12.2026: зсувалась пара Ансіла ↔ Мерила, обоє вже мертві)
    vsi = {p["imya"]: p for p in ly["lyudy"] + ly.get("bez_viku", [])}

    def zhyvyi(imya):
        p = vsi.get(imya)
        return p is None or not zdorovya.mertvyi(p, zd.get(imya, {}), rik)
    pary = [x for x in st["pary"] if zhyvyi(x[0]) and zhyvyi(x[1])]
    for a, b, s, chomu, koly in R.sample(pary, min(2, len(pary))):
        zsuv = R.choice([-1, -1, 1, 1, 1]) if -3 < s < 3 else (-1 if s == 3 else 1)
        print(f"- {a} ↔ {b}: {s:+d} → {s + zsuv:+d}  (було: {chomu})")

    print("\n→ Кидок зроблено. Не перекидати. Рішення — за персонажами; у журналі циклу: розділ «Кидки» — що з аркуша, що вирішили люди.")


if __name__ == "__main__":
    if "--proba" in sys.argv:  # пробний запуск: перевірити, що скрипт працює; у журнал кидків не пишеться й кидком не вважається
        sys.argv.remove("--proba")
        PROBA = True
        print("!!! ПРОБА — не кидок, у розділ не брати !!!")
        main()
    else:
        if len(sys.argv) < 3 or sys.argv[2] not in hospodarstvo.KATEHORII or not sys.argv[1].isdigit():
            print(__doc__); sys.exit(2)  # хибні аргументи — до журналу кидків, щоб відмова не писалась як кидок
        if re.search(rf"^════ АРКУШ РОКУ: \S+ {int(sys.argv[1]) - 1} — \S+ {sys.argv[1]} ════", zhurnal(), re.M):
            sys.exit(f"!!! Аркуш року {sys.argv[1]} уже кинуто (journal/kydky.md) — не перекидати. Перевірити, що скрипт працює: --proba")
        _t = kydky_log.start()
        try:
            main()
        finally:
            kydky_log.finish(_t)
