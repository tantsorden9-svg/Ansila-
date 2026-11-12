#!/usr/bin/env python3
"""Перевірка стану симуляції.

  python3 tools/check.py 365              — віки всіх живих на 365 рік
  python3 tools/check.py 365 Мерила       — вік однієї людини
  python3 tools/check.py --lint chapters/218-*.md   — шукає заборонені слова й живих, яких уже поховано
"""
import json, sys, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))


def vik(p, rik):
    v = rik - p["nar"]
    if p.get("mis", 1) > 3:
        v -= 1
    return v


def viky(rik, imya=None):
    for p in DATA["lyudy"]:
        if imya and imya.lower() not in p["imya"].lower():
            continue
        znak = "≈" if p.get("pryblyzno") else ""
        if p.get("pom") and p["pom"] <= rik:
            if imya:
                print(f"{p['imya']}: помер(ла) у {p['pom']}")
            continue
        if p["nar"] > rik:
            continue
        print(f"{p['imya']:<28} {znak}{vik(p, rik):>3}   — {p['hto']}")


def lint(paths):
    pomerli = [p for p in DATA["lyudy"] if p.get("pom")]
    bad = 0
    for path in paths:
        t = pathlib.Path(path).read_text(encoding="utf-8")
        for w in DATA["zaboroneni_slova"]:
            for m in re.finditer(re.escape(w), t):
                line = t[: m.start()].count("\n") + 1
                print(f"{path}:{line}: заборонене слово «{w}»")
                bad += 1
        rik = re.search(r"\b(3\d\d|4\d\d)\b", t)
        if rik:
            r = int(rik.group(1))
            for p in pomerli:
                if p["pom"] < r and p["imya"] in t:
                    print(f"{path}: згадано {p['imya']} (помер {p['pom']}) — перевір, що як мертвого")
    print("Лінт: чисто." if not bad else f"Лінт: {bad} зауважень.")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "--lint":
        lint(a[1:])
    else:
        viky(int(a[0]), a[1] if len(a) > 1 else None)
