#!/usr/bin/env python3
"""Живий світ: кидок подій для другорядних людей (не для Ансіли).

  python3 tools/svit.py <рік> [скільки=5]

Бере живих людей зі state/lyudy.json (lyudy + bez_viku, крім Ансіли й померлих — з «†» в описі),
вибирає випадково N і кидає кожному подію сезону. Шанс смерті залежить від віку (якщо відомий).
Результат — у журнал (рядок «Живий світ»), у розділ — хоч частина, як плітка, вість чи сцена.
"""
import json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402  вік (рік додається в березні)

ROOT = pathlib.Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PODII = [  # (подія, вага)
    ("нічого помітного — живе своє", 22),
    ("хворіє (застуда, кишкове, нарив, зуби) — одужує", 14),
    ("сварка з кимось близьким або сусідом", 10),
    ("крок до своєї мрії/цілі (див. tsili.md або вигадай з характеру)", 12),
    ("невдача, втрата (худоба, річ, гроші, сором)", 9),
    ("радість (дитина, удача, торг, подарунок, похвала)", 9),
    ("любов, сватання, зрада або ревнощі", 7),
    ("дорога: кудись ходив/їздив — приніс вість", 7),
    ("травма (поріз, падіння, удар) — наслідки на тиждень–місяць", 5),
    ("тяжка хвороба — непевно, чи виживе", 3),
]
# Хто має запис здоров'я (state/zdorovya.json), хворіє, травмується й помирає лише кидком пори (tools/zdorovya.py pora) —
# тут без цих рядків, щоб не хворіти двома кубиками [doslidzhennya/kydky-shansy.md §5.3; 14.12.2026].
HVOROBY = ("хворіє", "травма", "тяжка хвороба")
PODII_BEZ_HVOROB = [x for x in PODII if not x[0].startswith(HVOROBY)]


# Село: ≈56 душ [syly.md:105, запис 358]. Названі люди села (ці групи lyudy.json) мають запис здоров'я й помирають
# кидком пори; решта — безіменні, кожна душа — окремий кидок за віком (вікова будова — стаціонарна з shans_smerti).
# На 56 душ дає ≈2 смерті на рік (з пошестями), ≈40 % — діти до 5 (istoriya.md:162: ≈2–3, половина — малі діти) [kydky-shansy.md §5.3].
SELO_DUSH = 56  # запасне число, коли нема рядків дворів (syly.md:105 — запис 358 р.); живе число — mayno.json selo.dvory


def meshkantsi(mayno=None):
    """Названі люди, що живуть у селі (mayno.json → selo.meshkantsi; правило — selo._meshkantsi_pro)."""
    if mayno is None:
        mayno = json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8"))
    return tuple((mayno.get("selo") or {}).get("meshkantsi") or ())


def vikova_budova(do=95):
    """Частка людей кожного віку 0..do-1 у стаціонарному населенні з таблиці shans_smerti (народжень щороку стільки ж)."""
    l = [1.0]
    for x in range(do - 1):
        l.append(l[-1] * (1 - shans_smerti(x)))
    roky = [(l[x] + (l[x + 1] if x + 1 < do else 0)) / 2 for x in range(do)]  # прожиті роки у віці x
    suma = sum(roky)
    return [r / suma for r in roky]


def selo_doros_dity(mayno=None):
    """(дорослих, дітей) у селі — з рядків дворів (mayno.json selo.dvory.riadky, «N дорослі, M дітей»); без них — None."""
    if mayno is None:
        mayno = json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8"))
    riadky = ((mayno.get("selo") or {}).get("dvory") or {}).get("riadky") or []
    dor = dit = 0
    for r in riadky:
        t = str(r.get("ruky", ""))
        a = re.search(r"(\d+)\s*доросл", t)
        d = re.search(r"(\d+)\s*(?:діт|дит)", t)
        dor += int(a.group(1)) if a else 0
        dit += int(d.group(1)) if d else 0
    return (dor, dit) if dor + dit else None


def selo_dushi(mayno=None):
    """Скільки душ у селі: з рядків дворів; без них — SELO_DUSH."""
    dd = selo_doros_dity(mayno)
    return sum(dd) if dd else SELO_DUSH


def zhyvi_v_seli(lyudy_json=None, rik=None):
    """Імена живих названих людей села (selo.meshkantsi + немовлята їхніх матерів)."""
    from zdorovya import mertvyi
    selo = meshkantsi()
    if lyudy_json is None:
        lyudy_json = json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))
    try:
        zd = json.loads((ROOT / "state" / "zdorovya.json").read_text(encoding="utf-8"))["lyudy"]
    except (OSError, KeyError, ValueError):
        zd = {}
    vsi = list(lyudy_json.get("lyudy", [])) + list(lyudy_json.get("bez_viku", []))
    tut = []
    for p in vsi:
        im = p.get("imya", "")
        m_ = re.search(r"мати ([^;)]+)", im) if im.startswith("Немовля") else None
        mama = zd.get(im, {}).get("maty") or (m_.group(1).strip() if m_ else "")
        if im in selo or mama in selo:  # дитина матері з села — і з іменем (поле maty лишається)
            if not mertvyi(p, zd.get(im), rik):
                tut.append(im)
    return tut


def dushi_bezimenni(lyudy_json=None, mayno=None, rik=None):
    """(скільки безіменних душ у селі, скільки названих живих у селі)."""
    nazvani = len(zhyvi_v_seli(lyudy_json, rik))
    return max(selo_dushi(mayno) - nazvani, 0), nazvani


def viky_bezimennykh(r, lyudy_json=None, mayno=None, rik=None):
    """Вік кожної безіменної душі села — один кидок на аркуш (його беруть і пошесть, і смерті безіменних).
    Скільки дітей і дорослих — з рядків дворів мінус названі; вік у межах — зі стаціонарної будови таблиці смерті."""
    from zdorovya import vik as vik_z, load as load_z, lyudy as lyudy_z
    budova = vikova_budova()
    dd = selo_doros_dity(mayno)
    if not dd:
        dush, _ = dushi_bezimenni(lyudy_json, mayno, rik)
        return r.choices(range(len(budova)), budova, k=dush)
    z, ly = load_z(), lyudy_z()
    nazv_dity = nazv_dor = 0
    for im in zhyvi_v_seli(lyudy_json, rik):
        try:
            v = vik_z(im, z, ly, rik) if rik else None
        except Exception:
            v = None
        if v is not None and v < 15:
            nazv_dity += 1
        else:
            nazv_dor += 1
    dity, dor = max(dd[1] - nazv_dity, 0), max(dd[0] - nazv_dor, 0)
    return (r.choices(range(15), budova[:15], k=dity)
            + r.choices(range(15, len(budova)), budova[15:], k=dor))


def smerti_bezimennykh(r, viky, holod=False):
    """["дитина 2 р.", "жінка 47 р.", …] — хто з безіменних помер цього року (без пошесті: пошесть кидає
    tools/zdorovya.py rik_ окремо, тож шанс за віком — без її частки). holod — поганий урожай торік: ×1,2 на зиму й весну
    (≈ ×1,1 на рік) — сам, з урожаю; названим голод дає лише --holod пори (×1,2), коли рушій показав нестачу їжі."""
    from zdorovya import shans_bez_poshestei
    smerti, pomerli = [], []
    for i, v in enumerate(viky):
        if r.random() < shans_bez_poshestei(v) * (1.1 if holod else 1.0):
            hto = "немовля" if v < 1 else "дитина" if v < 15 else r.choice(("чоловік", "жінка"))
            smerti.append(f"{hto} {v} р." if v >= 1 else hto)
            pomerli.append(i)
    for i in reversed(pomerli):
        del viky[i]  # померлі цього року не народжують (narodzhennia_bezimennykh — після)
    return smerti


def dorosly_bezimenni(r, viky):
    """Скільки безіменних дітей цього року стають дорослими (15 років). Без цього кроку діти села ніколи не росли,
    і воно вимирало через пропущене правило (розбір 29.12.2026, 02): 76 душ → 22 за 62 роки.
    Кому йде 15-й — та сама вікова будова: частка чотирнадцятирічних серед дітей."""
    b = vikova_budova()
    p = b[14] / sum(b[:15])
    return sum(r.random() < p for v in viky if v < 15)


def shans_narodzhennia_15_44():
    """Шанс на рік, що в безіменної душі 15–44 р. (подружжя двору) народиться дитина [МОДЕЛЬ]: у стаціонарному селі
    народжень стільки, скільки смертей (з пошестями) — смертність таблиці (≈3,3 %) ділимо на частку людей 15–44 (≈46 %)
    → ≈7,2 % на душу, ≈14 % на жінку. Без цього село безіменних тільки вимирало б (рецензія 14.12.2026)."""
    b = vikova_budova()
    smertnist = sum(b[v] * shans_smerti(v) for v in range(len(b))) / sum(b)
    return smertnist / (sum(b[15:45]) / sum(b))


def narodzhennia_bezimennykh(r, viky):
    """["дитина в дворі душі 27 р.", …] — де в безіменних дворах цього року народилась дитина. Кидок на кожну душу 15–44
    (стать душ не кидається: шанс на душу ≈ половина шансу на жінку), тож вік — душі двору, не обов'язково матері."""
    p = shans_narodzhennia_15_44()
    return [f"дитина в дворі душі {v} р." for v in viky if 15 <= v < 45 and r.random() < p]


def podii_dlia(ma_zapys_zdorovya):
    """(події, ваги) для людини: із записом здоров'я — без хвороб і травм."""
    return tuple(zip(*(PODII_BEZ_HVOROB if ma_zapys_zdorovya else PODII)))


def shans_smerti(vik):
    """Шанс померти за рік за віком [МОДЕЛЬ: римська демографія й таблиці Коула–Демені «Захід, рівень 3–4»,
    doslidzhennya/zdorovya.md §2]: до року — чверть немовлят, до п'яти — третина-дві п'ятих.
    Множник людини (міцність, хронічні лінії, тяжка хвороба за рік) — tools/zdorovya.py mnozhnyk_smerti."""
    if vik is None:
        return 0.02
    if vik < 1:
        return 0.27
    if vik < 5:
        return 0.055
    if vik < 15:
        return 0.01
    if vik < 40:
        return 0.013
    if vik < 50:
        return 0.02
    if vik < 60:
        return 0.037
    if vik < 70:
        return 0.065
    return 0.13


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    rik = int(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    d = json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))
    lyudy = []
    for p in d.get("lyudy", []):
        if p["imya"] == "Ансіла" or (p.get("pom") and p["pom"] <= rik) or p["nar"] > rik:
            continue
        lyudy.append((p["imya"], kalendar.vik(p["nar"], p.get("mis", 1), rik), p.get("grupa", "")))
    for p in d.get("bez_viku", []):
        if re.search(r"(^|[;,]\s*)\**†", p.get("hto", "")):  # «† …» про саму людину, не «дитина †» (як zdorovya.mertvyi)
            continue
        lyudy.append((p["imya"], None, p.get("grupa", "")))
    r = random.Random()
    vybir = r.sample(lyudy, min(n, len(lyudy)))
    try:
        zd = json.loads((ROOT / "state" / "zdorovya.json").read_text(encoding="utf-8")).get("lyudy", {})
    except FileNotFoundError:
        zd = {}
    print(f"Живий світ, {rik} — {len(vybir)} людей:")
    for imya, vik, grupa in vybir:
        if rik < 387 and r.random() < shans_smerti(vik):  # з осені 386 смерть — лише кидком пори (tools/zdorovya.py pora)
            pod = "ПОМИРАЄ (перевір, що причина правдоподібна)"
        else:
            pod = r.choices(*podii_dlia(imya in zd))[0]
        vs = "" if vik is None else f", {vik}"
        print(f"- {imya}{vs} [{grupa}]: {pod}")


# ── Тріска дворів (hospodarstvo-torhivlya.md §5.7, 5.7а) ──────────────────────────────
LINII_DVORU = [("свій хліб і худоба — нічого понад", 30), ("наймити, толока", 12), ("рибалка", 8), ("ткаля, полотно", 8),
               ("тесля, кадки", 6), ("бортник", 6), ("воли напрокат", 6), ("гончар", 4), ("коваль", 2),
               ("пастух громади", 6), ("гребені, кістка", 4), ("вівці, вовна на обмін", 8)]
STATOK_NAZVA = {1: "голод", 2: "бідний", 3: "середній", 4: "заможний", 5: "багатий"}


def _chysla(s):
    import re
    return [int(x) for x in re.findall(r"(?<![\d.])([1-5])(?![\d.])", str(s))]


def shans_statku(s, kat, remeslo=False, odni=False):
    """Шанс за рік піднятись і впасти на щабель статку 1–5 [МОДЕЛЬ, doslidzhennya/kydky-shansy.md §4]:
    основа угору 20 % / униз 10 % (лихо 10 % — окремо, униз; разом униз ≈ угору); поганий урожай — униз +15 % (провал +25 %), добрий — угору +10 %; ремесло — угору +5 %; одні руки — униз +10 %;
    від середини (3) — тяга назад 5 % за щабель. За 20 років простий двір із середнього розходиться
    ≈ 18/24/26/20/13 % по щаблях 1–5 (перевірка — doslidzhennya/kydky-shansy.md §4)."""
    vhoru, vnyz, chomu = 0.20, 0.10, []
    if kat == "провал":
        vnyz += 0.25; chomu.append("провал урожаю")
    elif kat == "поганий":
        vnyz += 0.15; chomu.append("поганий урожай")
    elif kat == "добрий":
        vhoru += 0.10; chomu.append("добрий урожай")
    if remeslo:
        vhoru += 0.05; chomu.append("ремесло")
    if odni:
        vnyz += 0.10; chomu.append("одні руки")
    if s > 3:
        vnyz += 0.05 * (s - 3); chomu.append("багатий — є що втрачати")
    elif s < 3:
        vhoru += 0.05 * (3 - s); chomu.append("бідний — менше втрачати, родина росте")
    if s >= 5:
        vhoru = 0.0
    if s <= 1:
        vnyz = 0.0
    return round(vhoru, 2), round(vnyz, 2), ", ".join(chomu) or "звичайний рік"


def dvory_rik(d, kat, r=None):
    """Щорічний кидок дворів села: (1) поки є [?] — заповнює їх (скільки дворів, мовчазні, руки, статок,
    лінія, тягло, сусідні села); (2) статок кожного двору ±1 за урожаєм, руками й лихом; наслідки — що Ансіла бачить.
    Записане в книзі не чіпає: лише поля з «[?]». Рушій не пише в mayno.json."""
    r = r or random.Random()
    dv = d.get("selo", {}).get("dvory")
    if not dv:
        print("selo.dvory нема — пропуск")
        return
    riadky = dv["riadky"]
    # (1) скільки дворів і мовчазні
    if "[?]" in str(dv.get("kilkist", "")):
        kilk = r.choices([19, 20, 21], [25, 50, 25])[0]
        kruha = r.choice([1, 2])
        vidomi = len(riadky) - 1 + kruha  # «двоє з-під кручі» — 1 чи 2 двори
        treba = kilk - vidomi
        print(f"Скільки дворів зараз (кидок): {kilk}; «двоє з-під кручі» — {kruha} двір(и); відомих {vidomi} → бракує {treba}")
        zhyvi = 0
        for m in dv.get("movchazni", []):
            if "[?]" not in str(m.get("stan", "")):
                continue
            if zhyvi < treba and r.random() < 0.6:
                zhyvi += 1
                st = "живий"
            else:
                st = r.choices(["вимер", "злився (до рідні, вдови)"], [45, 55])[0]
            print(f"  мовчазний двір {m['dvir']}: {st}")
        if treba > zhyvi:
            print(f"  + {treba - zhyvi} незгаданих дворів — хто вони, назвати з книги (лист. 383, тріска) чи з таблиці ліній")
        elif treba < zhyvi:
            print(f"  ! живих мовчазних більше, ніж бракує ({zhyvi} > {treba}) — звірити")
    # (2) заповнити [?] у рядках
    zapovneno = {}
    for rd in riadky:
        dod = []
        if "[?]" in str(rd.get("ruky", "")):
            if "[?]" in str(rd.get("hto", "[?]")):
                dod.append(f"руки: {r.randint(1, 4)} дорослі, {r.randint(0, 4)} дітей")
            else:
                dod.append("руки — порахувати з «hto» і lyudy.json (люди відомі, не кидати)")
        if "[?]" in str(rd.get("statok", "")):
            ch = _chysla(rd["statok"])
            s = r.randint(min(ch), max(ch)) if len(ch) > 1 else (ch[0] if ch else r.choices([1, 2, 3, 4], [10, 35, 40, 15])[0])
            zapovneno[rd["n"]] = s
            dod.append(f"статок {s} ({STATOK_NAZVA[s]})" + (" — підтверджено" if len(ch) == 1 else ""))
        if "[?]" in str(rd.get("liniia", "")):
            if str(rd["liniia"]).startswith("[?]"):
                dod.append(f"лінія: {r.choices(*zip(*LINII_DVORU))[0]}")
            else:
                dod.append(f"лінія — {'жива' if r.random() < 0.5 else 'згасла'} ({rd['liniia'].split(' — ')[0]})")
        if "[?]" in str(rd.get("tiahlo", "")):
            st_ = zapovneno.get(rd["n"]) or (_chysla(rd.get("statok")) or [3])[0]
            dod.append("тягло: " + ("є" if r.random() < 0.2 * st_ else "позичає"))
        if dod:
            print(f"  двір {rd['n']} ({rd['dvir']}) — заповнити: " + "; ".join(dod))
    # (3) рух статку за рік — шанси, а не d6 [МОДЕЛЬ, doslidzhennya/kydky-shansy.md §4]: селянський двір рухається
    # то вгору, то вниз (Чаянов — цикл родини; Шанін — «багатонапрямна» мобільність: багаті часто занепадають, бідні
    # підводяться), тож крайні статки тягнуть до середини; урожай, ремесло, руки й лихо зсувають шанс.
    print(f"Статок дворів за рік (урожай — {kat}; шанс угору й униз, кидок 0–1; лихо 10 % — униз) [МОДЕЛЬ]:")
    print("  (двір Ансіли — не кидається: його статок рахує hospodarstvo.py з лишку; щойно заповнені — рухаються з наступного року)")
    for rd in riadky:
        ch = _chysla(rd.get("statok"))
        if rd["n"] == 1 or len(ch) != 1 or "[?]" in str(rd.get("statok")):
            continue
        lin = str(rd.get("liniia", ""))
        remeslo = bool(lin) and "[?]" not in lin and not lin.startswith("свій хліб")
        ruky = _chysla(rd.get("ruky"))
        odni = bool(ruky) and "[?]" not in str(rd.get("ruky")) and ruky[0] <= 1
        vhoru, vnyz, chomu = shans_statku(ch[0], kat, remeslo, odni)
        lykho = r.random() < 0.1
        k = r.random()
        zsuv = -1 if lykho or k < vnyz else 1 if k < vnyz + vhoru else 0
        nove = max(1, min(5, ch[0] + zsuv))
        nasl = ""
        if nove == 1:
            nasl = " → голод: віддає дитину в наймити / позичає зерно / продає корову / повертає смугу / іде геть"
        elif nove >= 4 and nove > ch[0]:
            nasl = " → наймає, бере смугу, купує тягло, дає в борг; заздрять"
        print(f"  {rd['dvir']}: {ch[0]} → {nove} (угору {vhoru:.0%}, униз {vnyz:.0%}: {chomu}; кидок {k:.2f}"
              f"{'; ЛИХО — падіж, пожежа чи смерть годувальника' if lykho else ''}){nasl}")
    print("  яма громади: внесок від дворів зі статком 3+ — кидок волі (≈1 з 3) у кожного; не автомат")
    for s in dv.get("susidni_sela", []):
        dod = []
        if "[?]" in str(s.get("statok", "")):
            dod.append(f"статок {r.choices([2, 3, 4], [30, 50, 20])[0]}")
        if "[?]" in str(s.get("vidkryto", "")):
            dod.append("дорога " + ("відкрита" if r.random() < 0.5 else "закрита"))
        if dod:
            print(f"  сусіднє село {s['selo']}: " + "; ".join(dod))


def _main_body():
    main()


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import kydky_log
    _t = kydky_log.start()
    try:
        _main_body()
    finally:
        kydky_log.finish(_t)
