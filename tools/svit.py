#!/usr/bin/env python3
"""Живий світ: кидок подій для другорядних людей (не для Ансіли).

  python3 tools/svit.py <рік> [скільки=5]

Бере живих людей зі state/lyudy.json (lyudy + bez_viku, крім Ансіли й померлих — з «†» в описі),
вибирає випадково N і кидає кожному подію сезону. Шанс смерті залежить від віку (якщо відомий).
Результат — у журнал (рядок «Живий світ»), у розділ — хоч частина, як плітка, вість чи сцена.
"""
import json, pathlib, random, re, sys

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
        vik = rik - p["nar"] - (1 if p.get("mis", 1) > 3 else 0)
        lyudy.append((p["imya"], max(vik, 0), p.get("grupa", "")))
    for p in d.get("bez_viku", []):
        if re.search(r"(^|[;,]\s*)\**†", p.get("hto", "")):  # «† …» про саму людину, не «дитина †» (як zdorovya.mertvyi)
            continue
        lyudy.append((p["imya"], None, p.get("grupa", "")))
    r = random.Random()
    vybir = r.sample(lyudy, min(n, len(lyudy)))
    podii, vagy = zip(*PODII)
    print(f"Живий світ, {rik} — {len(vybir)} людей:")
    for imya, vik, grupa in vybir:
        if rik < 387 and r.random() < shans_smerti(vik):  # з осені 386 смерть — лише кидком пори (tools/zdorovya.py pora)
            pod = "ПОМИРАЄ (перевір, що причина правдоподібна)"
        else:
            pod = r.choices(podii, vagy)[0]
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
    основа угору 20 % / униз 10 % (лихо 10 % — окремо, униз; разом униз ≈ угору); поганий урожай — униз +15 %, добрий — угору +10 %; ремесло — угору +5 %; одні руки — униз +10 %;
    від середини (3) — тяга назад 5 % за щабель. За 20 років простий двір із середнього розходиться
    ≈ 18/24/26/20/13 % по щаблях 1–5 (перевірка — doslidzhennya/kydky-shansy.md §4)."""
    vhoru, vnyz, chomu = 0.20, 0.10, []
    if kat == "поганий":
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
