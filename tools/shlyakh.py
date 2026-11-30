#!/usr/bin/env python3
"""Шлях життя: епоха, щабель, повороти долі (нелінійно, але історично).

  python3 tools/shlyakh.py epokha <рік>     — які шляхи життя можливі цього року й який тиск епохи
  python3 tools/shlyakh.py rik <рік>        — кидок року для героя (state/mayno.json → shlyakh):
                                              нагода / удар / поворот / тиша, з поправкою на тиск епохи

Скрипт пропонує; рішення ухвалює персонаж — як така людина в такий час. Наслідок записати
в mayno.json → shlyakh (щабель, набуте, втрачене) і в журнал («Шлях»).
"""
import json, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def epokha(rik):
    d = json.loads((ROOT / "state" / "shlyakhy.json").read_text(encoding="utf-8"))
    for e in d["epokhy"]:
        if e["vid"] <= rik < e["do"]:
            return e
    return d["epokhy"][-1]


def tysk(e, rik):
    k = {"viina": 1.0, "holod": 1.0, "vtecha": 1.0}
    opys = []
    for t in e.get("tysk", []):
        if t["vid"] <= rik <= t["do"]:
            opys.append(t["shcho"])
            for x in k:
                k[x] *= t.get(x, 1.0)
    return k, opys


def pokaz_epokhu(rik):
    e = epokha(rik)
    k, opys = tysk(e, rik)
    print(f"{rik}: {e['nazva']}")
    print("Тиск епохи: " + ("; ".join(opys) if opys else "звичайний") + f"  (війна ×{k['viina']:.1f}, голод ×{k['holod']:.1f}, втеча ×{k['vtecha']:.1f})")
    for s in e["shlyakhy"]:
        print(f"- {s['nazva']}" + (f": {' → '.join(s['shchabli'])}" if s.get("shchabli") else ""))
    if e.get("_detalizuvaty"):
        print("  (епоха — каркас; деталізувати агентом doslidnyk перед входом лінії — ZADACHI L)")


def rik_(rik):
    m = json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8"))
    sh = m.get("shlyakh", {})
    e = epokha(rik)
    k, opys = tysk(e, rik)
    r = random.Random()
    print(f"=== Шлях {rik}: {sh.get('khto', 'герой')} — {sh.get('shlyakh', '?')}, щабель «{sh.get('shchabel', '?')}» ===")
    print("Тиск епохи: " + ("; ".join(opys) if opys else "звичайний"))
    vagy = {
        "тиша — рік без зміни щабля (майно росте чи тане за господарством)": 45,
        "нагода — можна піднятися на щабель або взяти нове (покровитель, земля, торг, учень, шлюб)": 20,
        "удар — втрата щабля чи майна (опала, хвороба, борг, злодій, пожежа)": 15 * k["holod"],
        "війна/набір торкається героя чи близьких": 6 * k["viina"],
        "змушений рушити: втеча, переселення, вигнання (режим «дорога»/«бродник»)": 3 * k["vtecha"],
        "поворот — зміна самого шляху (з одного способу жити на інший)": 8,
        "сором чи слава — громада/верхівка змінює погляд на героя": 8,
    }
    p, w = zip(*vagy.items())
    kydok = r.choices(p, w)[0]
    print("Кидок: " + kydok)
    if kydok.startswith("поворот"):
        inshi = [s["nazva"] for s in e["shlyakhy"] if s["id"] != sh.get("id")]
        print("  можливі шляхи цієї епохи: " + "; ".join(r.sample(inshi, min(3, len(inshi)))))
    if sh.get("shchabli"):
        print("  щаблі шляху: " + " → ".join(sh["shchabli"]))
    print("→ Рішення — за персонажем; наслідок записати в mayno.json → shlyakh і в журнал («Шлях»).")


def _main_body():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    cmd, rik = sys.argv[1], int(sys.argv[2])
    if cmd == "epokha": pokaz_epokhu(rik)
    elif cmd == "rik": rik_(rik)
    else: print(__doc__); sys.exit(2)


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import kydky_log
    _t = kydky_log.start()
    try:
        _main_body()
    finally:
        kydky_log.finish(_t)
