#!/usr/bin/env python3
"""Додатковий кидок — один інструмент замість окремих скриптів dod*.py (doslidzhennya/kydky-shansy.md §5.2;
вбудовано 14.12.2026 на «Усі п'ять» Дена).

  python3 tools/dod.py "<питання>" "варіант=вага" "варіант=вага" … --chomu "<звідки ваги>" [--proba]

Пише в journal/kydky.md питання, УСІ варіанти з вагами й відсотками, підставу ваг і сам кидок —
щоб кожен додатковий кидок можна було перевірити. Без --chomu і без двох варіантів не кидає.
Вага — число (ціле чи дробове, кома або крапка). Варіант не може містити «=» — лише між назвою й вагою.
Що вже має рушій, тут не кидати: хвороби, пологи, смерть і її місяць — tools/zdorovya.py; урожай і погода — tools/rik.py;
речі — tools/yadro.py rechi; толока — tools/budova.py; імена — tools/imena.py.
Не перекидати. Новий кидок того самого питання — лише виправлення кидка, що пропустив можливий варіант чи взяв
хибні ваги: --chomu починається з «виправлення кидка від <дата/рядок журналу>:» і каже, що саме було хибне.
Невдалий для сюжету результат — не причина.
"""
import math, pathlib, random, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import kydky_log  # noqa: E402


def rozibraty(args):
    if "--chomu" not in args:
        return None, None, None, "нема --chomu: звідки ваги (джерело, файл:рядок, МОДЕЛЬ чи характер персонажа)"
    i = args.index("--chomu")
    if i + 1 >= len(args) or not args[i + 1].strip():
        return None, None, None, "--chomu порожнє"
    chomu = args[i + 1].strip()
    rest = args[:i] + args[i + 2:]
    if not rest:
        return None, None, None, "нема питання"
    pytannia, var = rest[0].strip(), []
    if not pytannia or "=" in pytannia:
        return None, None, None, "перше — питання (непорожнє, без «=»), далі «варіант=вага»"
    for a in rest[1:]:
        if a.count("=") != 1:
            return None, None, None, f"«{a}»: треба рівно одне «=» — «варіант=вага»"
        nazva, w = (x.strip() for x in a.split("="))
        try:
            w = float(w.replace(",", "."))
        except ValueError:
            return None, None, None, f"«{a}»: вага не число"
        if not nazva or not math.isfinite(w) or w < 0:
            return None, None, None, f"«{a}»: порожня назва, від'ємна чи нескінченна вага"
        var.append((nazva, w))
    if len(var) < 2 or sum(w for _, w in var) <= 0:
        return None, None, None, "треба щонайменше два варіанти з додатною сумою ваг"
    if len({n for n, _ in var}) < len(var):
        return None, None, None, "два варіанти з однаковою назвою"
    return pytannia, var, chomu, None


def povtor(pytannia, chomu):
    """Те саме питання вже кидали, а це не виправлення хибного кидка — відмова (до журналу кидків)."""
    zhurnal = pathlib.Path(__file__).resolve().parent.parent / "journal" / "kydky.md"
    bulo = zhurnal.exists() and f"Питання: {pytannia}\n" in zhurnal.read_text(encoding="utf-8")
    return bulo and not chomu.startswith("виправлення кидка від")


def main(args):
    proba = "--proba" in args
    args = [a for a in args if a != "--proba"]
    pytannia, var, chomu, pomylka = rozibraty(args)
    if pomylka:
        print(__doc__)
        print(f"Не кидаю: {pomylka}.")
        return 2
    suma = sum(w for _, w in var)
    r = random.Random()
    k = r.random()
    # варіант за накопиченою вагою; варіант з вагою 0 не випаде ніколи (і на краю округлення)
    pid, vybir = 0.0, next(n for n, w in reversed(var) if w > 0)
    for nazva, w in var:
        pid += w / suma
        if w > 0 and k < pid:
            vybir = nazva
            break
    if proba:
        print("!!! ПРОБА — не кидок, у розділ не брати !!!")
    print(f"Питання: {pytannia}")
    print("Варіанти: " + "; ".join(f"{n} — {w:g} ({w / suma:.0%})" for n, w in var))
    print(f"Звідки ваги: {chomu}")
    print(f"Кидок {k:.3f} → {vybir}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--proba" in a or rozibraty([x for x in a if x != "--proba"])[3]:
        sys.exit(main(a))  # проба чи помилка — у журнал кидків не пишеться
    _p, _v, _ch, _ = rozibraty(a)
    if povtor(_p, _ch):
        print(f"Питання «{_p}» уже кидали (journal/kydky.md). Не перекидати; виправлення хибного кидка — "
              "--chomu \"виправлення кидка від <дата>: що було хибне\".")
        sys.exit(1)
    _t = kydky_log.start()
    try:
        kod = main(a)
    finally:
        kydky_log.finish(_t)
    sys.exit(kod)
