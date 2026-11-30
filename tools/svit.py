#!/usr/bin/env python3
"""Живий світ: кидок подій для другорядних людей (не для Ансіли).

  python3 tools/svit.py <рік> [скільки=5]

Бере живих людей зі state/lyudy.json (lyudy + bez_viku, крім Ансіли й померлих — з «†» в описі),
вибирає випадково N і кидає кожному подію сезону. Шанс смерті залежить від віку (якщо відомий).
Результат — у журнал (рядок «Живий світ»), у розділ — хоч частина, як плітка, вість чи сцена.
"""
import json, pathlib, random, sys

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
    if vik is None:
        return 0.02
    if vik < 5:
        return 0.06
    if vik < 50:
        return 0.015
    if vik < 60:
        return 0.04
    return 0.08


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
        if "†" in p.get("hto", ""):
            continue
        lyudy.append((p["imya"], None, p.get("grupa", "")))
    r = random.Random()
    vybir = r.sample(lyudy, min(n, len(lyudy)))
    podii, vagy = zip(*PODII)
    print(f"Живий світ, {rik} — {len(vybir)} людей:")
    for imya, vik, grupa in vybir:
        if r.random() < shans_smerti(vik):
            pod = "ПОМИРАЄ (перевір, що причина правдоподібна)"
        else:
            pod = r.choices(podii, vagy)[0]
        vs = "" if vik is None else f", {vik}"
        print(f"- {imya}{vs} [{grupa}]: {pod}")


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
