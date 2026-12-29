#!/usr/bin/env python3
"""Господарство: річний кидок і баланс двору в селі (state/mayno.json).

  python3 tools/hospodarstvo.py pokaz            — що є зараз (коротко)
  python3 tools/hospodarstvo.py rik <рік> [категорія] — кидок року: урожай по смугах, ринок року,
                                                лінії доходу, слава виробів, меню вкладень (hospodarstvo-torhivlya.md §5);
                                                категорія (провал|поганий|середній|добрий) — якщо врожай року вже кинуто в попередньому циклі: тоді кидається лише кількість
  python3 tools/hospodarstvo.py pryplid <рік> — навесні, раз: отел, окіт, виводок птиці на тих, хто перезимував (кличе pora.py kydky весна)
  python3 tools/hospodarstvo.py doroha <днів> <режим> — кидок дороги/походу/бродяжництва по днях
                                                (режим: doroha | pohid | brodnyk; див. state/pobut.md §10)
  python3 tools/hospodarstvo.py perevir          — mayno.json читається, поля на місці

Скрипт не пише чисел двору в mayno.json (лише позначку, що приплід року кинуто — selo.pryplid): він дає кидок і пропозицію. Рішення (що продати, що різати,
чи брати срібло з-під стовпа) ухвалює персонаж; після циклу ти сам оновлюєш mayno.json.
"""
import json, pathlib, random, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stado as STADO  # noqa: E402  вік і стадії худоби (khudoba-vik.md §7)
import naslidky as NASL  # noqa: E402  наслідки нестачі, руки й воли в полі

ROOT = pathlib.Path(__file__).resolve().parent.parent
F = ROOT / "state" / "mayno.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Урожай [МОДЕЛЬ, doslidzhennya/kydky-shansy.md §5.1; вбудовано 14.12.2026 на «Усі п'ять» Дена]: чотири щаблі.
# Провал ≈5 % (≈раз на 20 років — сильні посухи Лісостепу 1900–2010, Semenova & Ovcharuk 2017), CV ≈0,25
# (Англія 1268–1480 — 0,24–0,27, Campbell & Ó Gráda 2011). Вага — лише запасна: в аркуші урожай іде з погоди (rik.py urozhai_z_pohody).
UROZHAI = [("провал", 0.35, 5), ("поганий", 0.65, 20), ("середній", 1.0, 50), ("добрий", 1.25, 25)]
KATEHORII = tuple(u[0] for u in UROZHAI)


def pohanyi(kat):
    """Недорід: поганий або провал (голод, ціни, пошесть, статок дворів)."""
    return kat in ("поганий", "провал")
BAZA_ZERNA = 10      # мір чистими після насіння й данини в середній рік [МОДЕЛЬ: 366 — 6,5; 367 — 12; 372 — 7]
NORMA = 4            # мір на дорослого на рік (міра ≈ три місяці хліба; узгоджено 30.11.2026)


from chysla import chyslo  # noqa: E402  єдиний читач чисел стану


def load():
    return json.loads(F.read_text(encoding="utf-8"))


def pokaz(d):
    s = d["selo"]
    print(f"Двір у селі (на {d['na_datu']['selo']}):")
    for n, q, *_ in [r for r in s["komora"] if r[0] == "зерно"] + s["hudoba"] + s["rechi"]:
        print(f"  {n}: {q}")
    print(f"Ансіла (на {d['na_datu']['ansila']}): запаси — " + "; ".join(f"{n} {q}" for n, q, _ in d["ansila"]["zapasy"]))


def narodzh(r, sd, vesna, bez_sina=0.0):
    """Отел і окіт навесні року vesna за віком і стадією (khudoba-vik.md §7.1.3): отел — корови 3+ і покриті телиці,
    імовірність зі стадії; окіт — лише вівці-самиці 2+; стать і загибель — кидок. Нові голови — нар. vesna.
    bez_sina — частка сіна, якої забракло взимку (naslidky.py): приплід рідший, молодняк гине частіше."""
    k_o, k_ya, k_m = 1 - NASL.OTEL * bez_sina, 1 - NASL.OKIT * bez_sina, 1 + NASL.MOLODNIAK * bez_sina
    st = STADO.stadii()
    tel, opys = [], []
    for h in sd.get("holovy", []):
        if h.get("vyd") != "ВРХ" or h.get("pomer") or h.get("vybuv"):
            continue
        v = STADO.vik(h.get("nar"), vesna, 4)
        if v is None:
            continue
        if h["stat"] == "корова":
            z = STADO.stadiia(st, "ВРХ", "корова", v)
            p = z.get("otel", 0) if z else 0
        elif h["stat"] == "телиця" and h.get("pokryta") and v >= 3:
            p = next(z["otel"] for z in st["ВРХ"] if z.get("stat") == "корова" and "otel" in z)  # первістка — як корова в силі
        else:
            continue
        if r.random() < p * k_o:
            stat = "телиця" if r.random() < 0.5 else "бичок"
            pomer = r.random() < 0.15 * k_m
            tel.append((h["id"], stat, pomer))
        else:
            opys.append(f"{h['id']} ({v} весен, імов. {p:g}) — яловіла")
    yag = []
    baran = (any(k.get("vyd") == "вівця" and k.get("stat") in ("баран", "баранчики") and sum(k["nar"].values()) > 0 for k in sd.get("kohorty", []))
             or sd.get("baran_zboku") == vesna)  # чужий баран восени — рішення персонажа: selo.stado.baran_zboku = рік весни окоту
    if not baran:
        print(f"Барана нема (ні свого, ні взятого: selo.stado.baran_zboku) — окоту {vesna} не буде")
    for k in sd.get("kohorty", []) if baran else []:
        if k.get("vyd") != "вівця" or k.get("stat") not in STADO.SAMYTSI_OVETS:
            continue
        for nar, n in k["nar"].items():
            v = STADO.vik(nar, vesna, 4)
            z = STADO.stadiia(st, "вівця", k["stat"], v)
            p = z.get("okit", 0) if z else 0
            for _ in range(n if p else 0):
                if r.random() < p * k_ya:
                    for _j in range(1 + (r.random() < 0.2)):
                        yag.append(("ярка" if r.random() < 0.5 else "баранчик", r.random() < 0.2 * k_m))
    print(f"Отел {vesna} (за віком, selo.stado): {len(tel)} телят, з них загинуло {sum(x[2] for x in tel)}"
          + (": " + "; ".join(f"{i} → {s}{' († при отелі)' if pm else ''}" for i, s, pm in tel) if tel else "")
          + (f"; яловіли: {', '.join(opys)}" if opys else ""))
    zhyvi = [s for s, pm in yag if not pm]
    print(f"Окіт {vesna} (лише вівці 2+): {len(yag)} ягнят, загинуло {len(yag) - len(zhyvi)}; живих ярок {zhyvi.count('ярка')}, баранчиків {zhyvi.count('баранчик')}")
    print(f"  → нові голови в selo.stado — з nar «{vesna}» (живі телята поштучно, ягнята когортою); рішення, кого лишити, — персонаж")


MIRA_SMUHY = 4.0     # міри чистими на цілу смугу в середній рік [МОДЕЛЬ, hospodarstvo-torhivlya.md §1.2, §5.3]
PISLIA_PARU = 1.3


def urozhai_po_smuhakh(s, ur, r, rik=None):
    """Урожай = сума по смугах selo.dilianky.smuhy (§5.3); без ділянок — стара база BAZA_ZERNA. → (міри, рядки)."""
    smuhy = s.get("dilianky", {}).get("smuhy")
    if not smuhy:
        return round(BAZA_ZERNA * ur[1] * r.uniform(0.85, 1.15), 1), [f"база {BAZA_ZERNA}"]
    vse, ryad = 0.0, []
    for sm in smuhy:
        st = str(sm.get("stan", "")).strip()
        if st.startswith("пар") or st.startswith("переліг"):
            ryad.append(f"{sm['id']} — {st}, 0")
            continue
        k = PISLIA_PARU if st.startswith("після пару") else 1.0
        ms = chyslo(sm.get("mira_seredni"))
        ch = chyslo(sm.get("chastka"))
        x = (ms if ms is not None else MIRA_SMUHY * (ch if ch is not None else 1)) * ur[1] * k * r.uniform(0.85, 1.15)
        kp = NASL.urozhai_koef(s, sm, rik) if rik else 1.0  # скільки цієї смуги засіяли й зжали (selo.pole)
        x *= kp
        vse += x
        ryad.append(f"{sm['id']} {x:.1f}" + (" (після пару ×1,3)" if k > 1 else "")
                    + (f" (рук чи волів не стало ×{kp:g})".replace(".", ",") if kp < 1 else ""))
    return round(vse, 1), ryad


SIL_RYNOK = [("мир на шляху — сіль 1,5 : 1", 1.0, 55), ("перебої (гуни, мито) — сіль 2 : 1", 1.33, 30), ("шлях закрито — сіль 3 : 1", 2.0, 15)]


def rynok_roku(d, kat, r):
    """Кидок ринку року (§5.6): коефіцієнти до tsiny_roku.bazovi з урожаю краю, солі й купців. Рушій не пише в mayno."""
    baz = {k: v for k, v in d.get("tsiny_roku", {}).get("bazovi", {}).items() if not k.startswith("_")}
    if not baz:
        return None
    if kat == "провал":
        kz, kh = r.uniform(2.0, 2.5), r.uniform(0.4, 0.6)
    elif kat == "поганий":
        kz, kh = r.uniform(1.5, 2.0), r.uniform(0.5, 0.7)
    elif kat == "добрий":
        kz, kh = r.uniform(0.7, 0.85), r.uniform(1.1, 1.3)
    else:
        kz, kh = r.uniform(0.9, 1.1), r.uniform(0.9, 1.1)
    sil = r.choices(SIL_RYNOK, [w for *_, w in SIL_RYNOK])[0]
    kuptsi = r.choices([0, 1, 2], [25, 50, 25])[0]
    syr_kod = r.random() < (0.3 if pohanyi(kat) else 0.6)
    # ціни в мірах зерна: коли зерно дороге, усе інше в мірах дешевшає
    tsiny = {}
    for k, v in baz.items():
        if k.startswith("сіль"):
            tsiny[k] = v * sil[1]  # 1,5 : 1 · 2 : 1 · 3 : 1 — як у ярлику
        elif any(x in k for x in ("бичок", "вівця", "телиця", "корова", "гуска")):
            tsiny[k] = v * kh  # §5.6: худоба в мірах ×0,5 у поганий рік (уже відносно зерна)
        elif k.startswith("наймит"):
            tsiny[k] = v  # харч — у мірах, не ходить
        else:
            tsiny[k] = v / kz
    print(f"Ринок року (кидок, §5.6): урожай краю — {kat or '?'} → зерно ×{kz:.2f}, худоба ×{kh:.2f}; {sil[0]}; "
          f"купці вниз Бугом — {kuptsi} раз(и); сир за Кодимою — {'беруть' if syr_kod else 'ні (дорога/урожай)'}")
    print("  ціни року в мірах зерна → tsiny_roku: " + "; ".join(f"{k} {v:.2f}" for k, v in tsiny.items()))
    print("  торг у розділі — ця ціна ±20 % (малий кидок «торгувались»); залізо після 376 — дороге (звірити з khronika)")
    return {"kz": kz, "kh": kh, "kuptsi": kuptsi, "syr_kodyma": syr_kod, "tsiny": tsiny}


def ptytsia_rik(s, r):
    """Обіг птиці (§5.4): весняний виводок лише з півнем/гусаком; літні втрати — тхір, лис, яструб. [МОДЕЛЬ; АНАЛОГІЯ Варрон]"""
    koh = s.get("stado", {}).get("kohorty", [])
    kury = next((k for k in koh if k.get("vyd") == "кури"), None)
    husy = next((k for k in koh if k.get("vyd") == "гуси"), None)
    ryad = []
    if kury:
        if STADO.ye_samets(koh, "кури", "півень", "piven"):
            yaits = r.randint(10, 13)
            kurch = sum(r.random() < 0.45 for _ in range(yaits))
            ryad.append(f"квочка: {yaits} яєць → до осені {kurch} курчат (стать — навпіл кидком; зайві півники — під ніж восени)")
        else:
            ryad.append("курчат нема — півня нема")
    if husy:
        if STADO.ye_samets(koh, "гуси", "гусак", "husak"):
            yaits = r.randint(8, 10)
            ryad.append(f"гуска: {yaits} яєць → {sum(r.random() < 0.55 for _ in range(yaits))} гусенят")
        else:
            ryad.append("гусенят нема — гусака нема (рішення 384)")
    if r.random() < 0.15:
        ryad.append(f"втрата птиці: {r.choice(['тхір', 'лис', 'яструб'])} — {r.randint(1, 3)} {r.choice(['кури', 'гуски'])}")
    if ryad:
        print("Птиця (обіг року): " + "; ".join(ryad))


MEZHA_KANALU = {"сам": 1, "посередник": 3, "своя мережа": 4, "нема": 0}


def slava_rik(s, r):
    """Слава виробів (§5.9): продав без скарг → 4–6 +1 (до межі каналу); рік без продажу → 1–3 −1; слава 2+ → на 6 наслідувачі."""
    for v in s.get("vyroby", {}).get("riadky", []):
        sl = v.get("slava", 0)
        if not isinstance(sl, (int, float)):
            continue
        kanal = next((m for k, m in MEZHA_KANALU.items() if str(v.get("kanal", "")).startswith(k)), 0)
        k6 = r.randint(1, 6)
        if v.get("prodano_torik"):
            nove = min(sl + 1, max(kanal, sl)) if k6 >= 4 else sl
            pro = f"продано — кидок {k6}" + (" → +1" if nove > sl else (" (межа каналу)" if k6 >= 4 else ""))
        else:
            nove = max(sl - 1, 0) if k6 <= 3 else sl
            pro = f"не продано — кидок {k6}" + (" → −1" if nove < sl else "")
        nasl = ""
        if nove >= 2:
            k = r.randint(1, 6)
            nasl = f"; наслідувачі — {k}" + (" → сусід розгадав секрет: ціна ×0,7 (клеймо тримає своїх)" if k == 6 else "")
        print(f"  {v['vyrib']}: слава {sl} → {nove} ({pro}{nasl})")


def liniyi_rik(d, s, rn, r):
    """Лінії доходу замість випадкового «прибутку» (§5.1): що дала кожна жива лінія і куди йде лишок."""
    ts = (rn or {}).get("tsiny", {})
    print("Лінії доходу (selo.linii; стан — з mayno, числа — [МОДЕЛЬ]):")
    for l in s["linii"]["riadky"]:
        st = l.get("stan", "")
        if st.startswith("мертва"):
            print(f"  {l['liniia']}: мертва — {l.get('potrebuie', '')}")
            continue
        if st.startswith("спить"):
            print(f"  {l['liniia']}: спить — розбудити рішенням з ціною ({l.get('potrebuie', '')})")
            continue
        dod = ""
        if l["liniia"].startswith("молоко"):
            c = ts.get("сир, головка")
            dod = f" — головки рахує yadro по місяцях (трав.–вер.); ціна року {c:.2f} міри" if c else ""
            if rn and not rn["syr_kodyma"]:
                dod += "; за Кодимою не беруть — лише Кінецьпіль"
        elif l["liniia"].startswith("худоба"):
            c = ts.get("бичок")
            dod = f" — бичок ≈{c:.2f} міри цього року" if c else ""
        print(f"  {l['liniia']}: {st}{dod}")
    if r.random() < 0.1:
        print("  поза лініями: дар/плата за службу — річ або срібло (кидок)")


MENU = [
    ("третя корова", "≈2–3 денарії або 4–6 мір", "+8–12 головок сиру на рік, теля", "сіно +6 копиць; падіж"),
    ("гусак / півень", "1 гуска чи пів міри", "+5 гусенят / курчат на рік", "тхір, лис"),
    ("друга смуга від громади", "слово на зборах + толока; тягло", "+4 міри на рік", "заздрість; руки в жнива"),
    ("нова лука", "2–3 дні косаря на рік", "+4–8 копиць", "далеко, погана трава"),
    ("наймит", "≈4 міри + вівця на рік", "руки: сир до межі, жнива, верші", "голодний рік — зайвий рот"),
    ("верші знову на продаж", "зима плетіння, поїздка за Кодиму", "1 верша ≈ ⅓ міри", "ринок закритий, гуни на дорозі"),
    ("солона риба", "сіль ≈0,1 міри на 100 риб", "обмін на зерно", "без солі неможливо"),
    ("ремесло (гребінь, полотно, кадки, ложки)", "рік науки, сировина", "товар, повага", "криві вироби перші роки"),
    ("срібло з-під стовпа", "—", "запас на голодний рік, посаг, викуп", "злодії; гуни"),
    ("позичити сусідові", "зерно", "півтора за одне й вдячність", "не віддасть"),
]


def menu_vkladen(zalyshok):
    """Меню вкладень (§5.8) — друкує, не вибирає. Вибір — персонаж, за своєю великою метою (tsili.md)."""
    print(f"Меню вкладень (§5.8; лишок після потреби ≈{zalyshok:+.1f} міри; вибирає персонаж за метою):")
    for shcho, tsina, vid, ryz in MENU:
        print(f"  - {shcho}: ціна {tsina}; дає {vid}; ризик — {ryz}")


def rik(d, rik_, kat=None):
    r = random.Random()
    s = d["selo"]
    hud = {n: chyslo(q) or 0 for n, q, _ in s["hudoba"]}
    # урожай: категорію дає аркуш року (з погоди); без неї — запасна вага UROZHAI
    if kat:
        ur = next(u for u in UROZHAI if u[0] == kat)
    else:
        ur = r.choices(UROZHAI, [w for *_, w in UROZHAI])[0]
    zerno, po_smuhakh = urozhai_po_smuhakh(s, ur, r, rik_)
    lyudy = s.get("dushi") or len(s["lyudy"])  # dushi — скільки їсть із цього двору (рядки lyudy можуть описувати й сусідні двори)
    potreba = lyudy * NORMA
    print(f"=== Господарство {rik_}/{rik_ + 1} (двір у селі; кидок) ===")
    print(f"Урожай {rik_}: {ur[0]} → чистими ≈{zerno} мір ({'; '.join(po_smuhakh)}); потреба {lyudy} душ × {NORMA} = {potreba} мір")
    print(f"  Дефіцит ≈{round(potreba - zerno, 1)} мір — закривати: молоко/сир, риба, город, забій, обмін, срібло (1 денарій ≈ 2 міри)")
    sd = s.get("stado")
    if sd:
        print(f"Отел, окіт і виводок {rik_ + 1} — кидок НАВЕСНІ, на тих, хто перезимував: tools/pora.py kydky весна")
    else:  # старий рахунок — двір без selo.stado
        kor = int(hud.get("корови", 0))
        tel = sum(r.random() < 0.7 for _ in range(kor))
        tel_pom = sum(r.random() < 0.15 for _ in range(tel))
        ovtsi = int(hud.get("вівці", 0))
        yag = sum(1 + (r.random() < 0.2) for _ in range(ovtsi) if r.random() < 0.85)
        yag_pom = sum(r.random() < 0.2 for _ in range(yag))
        print(f"Отел: {tel} телят, з них загинуло {tel_pom}; окіт: {yag} ягнят, загинуло {yag_pom}")
    print("Лихо двору (вовки, яма, злодій, падіж, пожежа) — кожну пору окремо: tools/lykho.py через tools/pora.py kydky")
    rn = rynok_roku(d, ur[0], r) if d.get("tsiny_roku") else None
    if s.get("linii"):
        liniyi_rik(d, s, rn, r)
        if s.get("vyroby"):
            print("Слава виробів (§5.9, раз на рік після торгу):")
            slava_rik(s, r)
        menu_vkladen(zerno - potreba)
        print("→ Рішення ухвалює персонаж; після циклу оновити state/mayno.json (selo, tsiny_roku, vyroby, rik_za_rokom).")
        return
    prybutok = []
    if r.random() < 0.5: prybutok.append("сир — обмін на сіль/зерно (Кінецьпіль)")
    if r.random() < 0.3: prybutok.append("продали вівцю/бичка — сіль, залізо або денарій")
    if r.random() < 0.2: prybutok.append("промисел (риба, лоза, шкури) — +1–2 міри обміном")
    if r.random() < 0.1: prybutok.append("дар/плата за службу — річ або срібло")
    print("Прибуток: " + ("; ".join(prybutok) if prybutok else "нічого понад звичайне"))
    print("→ Рішення ухвалює персонаж; після циклу оновити state/mayno.json (selo, rik_za_rokom).")


PODII_DOROHY = {
    "doroha": [("нічого — іде", 60), ("дощ/сніг — промок, ночівля погана", 12), ("мозоль/натер ногу", 8),
               ("переправа — чекати або платити", 6), ("зустрів людей — вісті", 8), ("вовки/собаки вночі", 3),
               ("лихі люди — відібрали щось або побили", 2), ("застудився", 4)],
    "pohid": [("марш — нічого", 50), ("дощ/болото — вози грузнуть", 10), ("кишкове в таборі", 8),
              ("кінь кульгає/впав", 6), ("варта — сутичка з чужими", 4), ("розвідка — вісті", 8),
              ("грабіж села — здобич (зерно, худоба, люди)", 6), ("рана/смерть у сутичці", 3), ("утеча когось із табору", 5)],
    "brodnyk": [("нічого не знайшов — голодний день", 30), ("наймитував за миску", 20), ("випросив хліба", 12),
                ("спіймав/знайшов їжу (риба, корінці, жолуді)", 12), ("прогнали собаками/палицями", 10),
                ("ночівля в стогу/клуні — тепло", 8), ("мороз/дощ — ніч без сну", 5), ("спіймали — побили/хочуть продати", 3)],
}


def doroha(dniv, rezhym):
    r = random.Random()
    tabl = PODII_DOROHY.get(rezhym)
    if not tabl:
        print("режим: doroha | pohid | brodnyk"); sys.exit(2)
    print(f"=== {rezhym}, {dniv} днів (кидок по днях; що при собі — mayno.json, як живуть — pobut.md §10) ===")
    podii, vagy = zip(*tabl)
    for den in range(1, dniv + 1):
        print(f"  день {den}: {r.choices(podii, vagy)[0]}")


def pryplid(d, vesna):
    """Отел, окіт і виводок птиці весни vesna — раз, коли зима вже минула: зарізана в листопаді корова теля не дасть."""
    s = d["selo"]
    if not s.get("stado"):
        return
    z = s.setdefault("pryplid", {"_pro": "Кидок приплоду навесні (hospodarstvo.py pryplid через pora.py kydky весна): рік → зерно кидка. Раз на рік; числа — journal/kydky.md «Приплід — …»."})
    if str(vesna) in z:
        sys.exit(f"!!! Приплід {vesna} уже кинуто (journal/kydky.md, «Приплід — «весна» {vesna}») — не перекидати.")
    seed = random.Random().getrandbits(32)
    r = random.Random(seed)
    print(f"Приплід — «весна» {vesna}; seed {seed} (tools/hospodarstvo.py)")
    bs = NASL.bez_sina(d, vesna)
    skilky, opys, _, sd = NASL.padizh(r, s["stado"], vesna, bs)
    if bs:
        print(f"Зимою забракло ≈{bs:.0%} сіна: до трави не дотягли — " + ("; ".join(opys) if opys else "ніхто не впав, але стадо худе"))
        s.setdefault("padizh_sina", {"_pro": "Худоба, що впала навесні після зими без сіна (naslidky.py; кидок — разом із приплодом). Зняти руками зі stado й hudoba, запис у «inshe» з \"brak_sina\": true, vyd і zmina."})[str(vesna)] = {"chastka": bs, "pravka": skilky, "khto": opys}
    narodzh(r, sd, vesna, bs)
    ptytsia_rik(s, r)
    z[str(vesna)] = seed
    F.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def perevir(d):
    for k in ("ansila", "selo", "dvir_reiks", "demohrafiya_dvoru", "rik_za_rokom", "na_datu"):
        assert k in d, f"нема поля {k}"
    for sek in ("zerno_382_383", "hudoba", "rechi"):  # будівлі — rozbudova.budivli (tools/budova.py perevir)
        for row in d["selo"][sek]:
            assert len(row) == 3, f"selo.{sek}: рядок має бути [що, скільки, звідки] — {row}"
    print("mayno.json: гаразд")


def _main_body():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    d = load()
    cmd = sys.argv[1]
    if cmd == "pokaz": pokaz(d)
    elif cmd == "perevir": perevir(d)
    elif cmd == "rik" and len(sys.argv) > 2: rik(d, int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd == "pryplid" and len(sys.argv) > 2: pryplid(d, int(sys.argv[2]))
    elif cmd == "doroha" and len(sys.argv) > 3: doroha(int(sys.argv[2]), sys.argv[3])
    else: print(__doc__); sys.exit(2)


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import kydky_log
    if len(sys.argv) < 2 or sys.argv[1] in ("pokaz", "perevir"):  # перегляд і перевірка — не кидки, у журнал не пишуть
        _main_body()
    else:
        _t = kydky_log.start()
        try:
            _main_body()
        finally:
            kydky_log.finish(_t)
