#!/usr/bin/env python3
"""Господарство: річний кидок і баланс двору в селі (state/mayno.json).

  python3 tools/hospodarstvo.py pokaz            — що є зараз (коротко)
  python3 tools/hospodarstvo.py rik <рік> [категорія] — кидок року: урожай, худоба, вовки/злодії, баланс зерна;
                                                категорія (поганий|середній|добрий) — якщо врожай року вже кинуто в попередньому циклі: тоді кидається лише кількість
  python3 tools/hospodarstvo.py doroha <днів> <режим> — кидок дороги/походу/бродяжництва по днях
                                                (режим: doroha | pohid | brodnyk; див. state/pobut.md §10)
  python3 tools/hospodarstvo.py perevir          — mayno.json читається, поля на місці

Скрипт НЕ пише в mayno.json: він дає кидок і пропозицію. Рішення (що продати, що різати,
чи брати срібло з-під стовпа) ухвалює персонаж; після циклу ти сам оновлюєш mayno.json.
"""
import json, pathlib, random, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stado as STADO  # noqa: E402  вік і стадії худоби (khudoba-vik.md §7)

ROOT = pathlib.Path(__file__).resolve().parent.parent
F = ROOT / "state" / "mayno.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

UROZHAI = [("поганий", 0.5, 25), ("середній", 1.0, 45), ("добрий", 1.4, 30)]
BAZA_ZERNA = 10      # мір чистими після насіння й данини в середній рік [МОДЕЛЬ: 366 — 6,5; 367 — 12; 372 — 7]
NORMA = 4            # мір на дорослого на рік (міра ≈ три місяці хліба; узгоджено 30.11.2026)


def chyslo(s):
    m = re.search(r"\d+(?:[.,]\d+)?", str(s))
    return float(m.group(0).replace(",", ".")) if m else None


def load():
    return json.loads(F.read_text(encoding="utf-8"))


def pokaz(d):
    s = d["selo"]
    print(f"Двір у селі (на {d['na_datu']['selo']}):")
    for k in ("zerno", "hudoba", "rechi"):
        for n, q, z in s[k]:
            print(f"  {n}: {q}")
    print(f"Ансіла (на {d['na_datu']['ansila']}): запаси — " + "; ".join(f"{n} {q}" for n, q, _ in d["ansila"]["zapasy"]))


def narodzh(r, sd, vesna):
    """Отел і окіт навесні року vesna за віком і стадією (khudoba-vik.md §7.1.3): отел — корови 3+ і покриті телиці,
    імовірність зі стадії; окіт — лише вівці-самиці 2+; стать і загибель — кидок. Нові голови — нар. vesna."""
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
        if r.random() < p:
            stat = "телиця" if r.random() < 0.5 else "бичок"
            pomer = r.random() < 0.15
            tel.append((h["id"], stat, pomer))
        else:
            opys.append(f"{h['id']} ({v} весен, імов. {p:g}) — яловіла")
    yag = []
    for k in sd.get("kohorty", []):
        if k.get("vyd") != "вівця" or k.get("stat") not in STADO.SAMYTSI_OVETS:
            continue
        for nar, n in k["nar"].items():
            v = STADO.vik(nar, vesna, 4)
            z = STADO.stadiia(st, "вівця", k["stat"], v)
            p = z.get("okit", 0) if z else 0
            for _ in range(n if p else 0):
                if r.random() < p:
                    for _j in range(1 + (r.random() < 0.2)):
                        yag.append(("ярка" if r.random() < 0.5 else "баранчик", r.random() < 0.2))
    print(f"Отел {vesna} (за віком, selo.stado): {len(tel)} телят, з них загинуло {sum(x[2] for x in tel)}"
          + (": " + "; ".join(f"{i} → {s}{' († при отелі)' if pm else ''}" for i, s, pm in tel) if tel else "")
          + (f"; яловіли: {', '.join(opys)}" if opys else ""))
    zhyvi = [s for s, pm in yag if not pm]
    print(f"Окіт {vesna} (лише вівці 2+): {len(yag)} ягнят, загинуло {len(yag) - len(zhyvi)}; живих ярок {zhyvi.count('ярка')}, баранчиків {zhyvi.count('баранчик')}")
    print(f"  → нові голови в selo.stado — з nar «{vesna}» (живі телята поштучно, ягнята когортою); рішення, кого лишити, — персонаж")


def rik(d, rik_, kat=None):
    r = random.Random()
    s = d["selo"]
    hud = {n: chyslo(q) or 0 for n, q, _ in s["hudoba"]}
    # урожай; правило pravyla §1: трьох добрих поспіль не буває
    ostanni = [x[1] for x in d.get("rik_za_rokom", [])[-2:]]
    if kat:
        ur = next(u for u in UROZHAI if u[0] == kat)
    else:
        ur = r.choices(UROZHAI, [w for *_, w in UROZHAI])[0]
        if ur[0] == "добрий" and all("добр" in o for o in ostanni):
            ur = UROZHAI[1]
    zerno = round(BAZA_ZERNA * ur[1] * r.uniform(0.85, 1.15), 1)
    lyudy = s.get("dushi") or len(s["lyudy"])  # dushi — скільки їсть із цього двору (рядки lyudy можуть описувати й сусідні двори)
    potreba = lyudy * NORMA
    print(f"=== Господарство {rik_}/{rik_ + 1} (двір у селі; кидок) ===")
    print(f"Урожай {rik_}: {ur[0]} → чистими ≈{zerno} мір (база {BAZA_ZERNA}); потреба {lyudy} душ × {NORMA} = {potreba} мір")
    print(f"  Дефіцит ≈{round(potreba - zerno, 1)} мір — закривати: молоко/сир, риба, город, забій, обмін, срібло (1 денарій ≈ 2 міри)")
    sd = s.get("stado")
    if sd:
        narodzh(r, sd, rik_ + 1)
    else:  # старий рахунок — двір без selo.stado
        kor = int(hud.get("корови", 0))
        tel = sum(r.random() < 0.7 for _ in range(kor))
        tel_pom = sum(r.random() < 0.15 for _ in range(tel))
        ovtsi = int(hud.get("вівці", 0))
        yag = sum(1 + (r.random() < 0.2) for _ in range(ovtsi) if r.random() < 0.85)
        yag_pom = sum(r.random() < 0.2 for _ in range(yag))
        print(f"Отел: {tel} телят, з них загинуло {tel_pom}; окіт: {yag} ягнят, загинуло {yag_pom}")
    lykho = []
    if r.random() < 0.25: lykho.append(f"вовки — {r.randint(1, 3)} вівці")
    if r.random() < 0.10: lykho.append("падіж — 1 голова ВРХ")
    if r.random() < 0.08: lykho.append("злодій/потрава — втрата зерна чи птиці")
    if r.random() < 0.05: lykho.append("пожежа — дах/повітка")
    if r.random() < 0.15: lykho.append("миші/волога в ямі — −0,5–1 міра")
    print("Лихо: " + ("; ".join(lykho) if lykho else "нема"))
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


def perevir(d):
    for k in ("ansila", "selo", "dvir_reiks", "demohrafiya_dvoru", "rik_za_rokom", "na_datu"):
        assert k in d, f"нема поля {k}"
    for sek in ("zerno", "hudoba", "rechi", "budivli"):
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
    elif cmd == "doroha" and len(sys.argv) > 3: doroha(int(sys.argv[2]), sys.argv[3])
    else: print(__doc__); sys.exit(2)


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import kydky_log
    _t = kydky_log.start()
    try:
        _main_body()
    finally:
        kydky_log.finish(_t)
