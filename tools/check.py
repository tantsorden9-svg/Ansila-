#!/usr/bin/env python3
"""Перевірка стану симуляції.

  python3 tools/check.py 365              — віки всіх живих на 365 рік
  python3 tools/check.py 365 Мерила       — вік однієї людини
  python3 tools/check.py --lint chapters/218-*.md   — шукає заборонені слова й живих, яких уже поховано

Код виходу --lint: 0 — чисто, 1 — є зауваження, 2 — помилка виклику (нема файлів / файл не знайдено).
Маску файлів (218-*.md) скрипт розгортає сам — для PowerShell, де shell її не розгортає.

Рік розділу — з рядка дати: перший рядок виду «*Липень 365. …*» (маркери списку «* » пропускаються).
Діапазон «355–365», «359 — весна 361», «365/66» → останній рік.
Померлим у рік розділу (pom == рік) теж дається зауваження: розділ може бути вже після смерті.

Пошук людини в тексті (без урахування регістру, від початку слова):
  - поле "formy" у lyudy.json — список форм або основ («Вальд» ловить Вальда/Вальди/Вальдою);
  - без "formy" — ім'я без уточнення в дужках, якщо нема живого тезки з тим самим ім'ям.
Згадка померлого не рахується, якщо вона — частина довшої форми живої людини
(«Аудагісового меншого» — живий, хоч містить «Аудагіс»). Живим теж можна дати "formy" для цього.
"""
import glob, json, sys, pathlib, re

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows (cp1251) не друкує ≈ і →

ROOT = pathlib.Path(__file__).resolve().parent.parent
try:
    DATA = json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))
except (OSError, ValueError) as e:
    print(f"state/lyudy.json не читається: {e}")
    sys.exit(2)


def vik(p, rik):
    v = rik - p["nar"]
    if p.get("mis", 1) > 3:
        v -= 1
    return max(v, 0)  # народжений після березня — у рік народження 0, не −1 (kanon.md: Сваніла, 359 → 0)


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


def osnova(imya):
    """«Гайна (старий обрядовець)» → «Гайна»."""
    return re.sub(r"\s*\(.*?\)\s*", " ", imya).strip()


DATA_RYADOK = re.compile(r"^(?:\*{1,2}|_)\s?(?![\s*_])")
CHYSLO = re.compile(r"(?<!\d)(\d{2,4})(?!\d)")
# Після року: необов'язково «р.»/«року»/«-го»/«-й», далі тире або «/», необов'язково одне слово (сезон, місяць),
# і друге число, за яким нема слова (інакше це «400 кроків», а не рік).
DRUHYI = re.compile(r"\s*(?:р\.?|року)?\s*(?:[–—-]|/)\s*(?:[^\W\d_]+\s+)?(\d{2,4})(?!\d)(?=\s*(?:р\.?|року)?\s*(?:[.,;:*_)]|$))")


def rik_rozdilu(t):
    """Рік з рядка дати: *Липень 365. Двір ...* → 365. Діапазон → останній рік
    («355–365», «359 — весна 361», «365/66», «365-66»). Рік — перше число ≥ 300 («Ансілі 37», «120-й» не роки).
    Шукається перший рядок курсивом/жирним із роком — лише до першого заголовка «## »."""
    for line in t.splitlines():
        s = line.strip().lstrip("\ufeff")
        if s.startswith("## "):
            break
        if not DATA_RYADOK.match(s):
            continue
        for m in CHYSLO.finditer(s):
            r = int(m.group(1))
            if r < 300:  # «Ансілі 37», «120-й день» — не роки
                continue
            d = DRUHYI.match(s, m.end())
            if d:
                y2 = int(d.group(1))
                if len(d.group(1)) == 2:
                    y2 = r - r % 100 + y2 if y2 > r % 100 else r - r % 100 + 100 + y2
                if 0 < y2 - r <= 100:
                    return y2
            return r
    return None


def formy(p, zhyvi_osnovy=()):
    f = p.get("formy")
    if f:
        return [f] if isinstance(f, str) else list(f)
    b = osnova(p["imya"])
    if b.lower() in zhyvi_osnovy:
        return []  # живий тезка — без явних форм не відрізнити
    return [b]


def poshuk(f, t):
    """Входження форми від початку слова, без урахування регістру; пробіл у формі = будь-який пробіл чи перенос."""
    vzirets = r"\s+".join(re.escape(ch) for ch in f.split())
    return re.finditer(r"(?<!\w)" + vzirets, t, re.IGNORECASE)


def failly(paths):
    out = []
    for a in paths:
        znaideni = sorted(glob.glob(a)) if any(c in a for c in "*?[") else [a]
        out.extend(znaideni or [a])
    return out


OBSIAH = {"tyzhden": (600, 800), "misiats": (1000, 1200), "rik": (1800, 2200)}  # state/format.md §1
BUDOVA = ["## 1. Стан", "## 2. Дія", "## 3. Наслідки", "## 4. Науковий коментар"]


def obsiah_i_budova(path, t):
    """state/format.md §5: обсяг за кроком (з рядка дати) і будова — для розділів від 252."""
    m = re.match(r"(\d+)", pathlib.Path(path).name)
    if not m or int(m.group(1)) < 252:
        return 0
    budova = BUDOVA if int(m.group(1)) >= 253 else []  # 252 — перехідний (з «Що тисне» й «Пам'яттю стану»)
    rya = next((l for l in t.splitlines() if l.startswith("*") and not l.startswith("* ")), "")
    krok = "tyzhden" if "тиждень" in rya.lower() else "misiats" if re.search(r"місяць|\bкрок: місяць", rya.lower()) else "rik"
    proza = t.split("\n---\n**Де це сьогодні**")[0]
    slova = len(re.findall(r"[\w'’ʼ-]+", proza))
    a, b = OBSIAH[krok]
    bad = 0
    if not (a * 0.9 <= slova <= b * 1.1):
        print(f"{path}: обсяг {slova} слів — для кроку «{krok}» треба {a}–{b} (format.md §1)")
        bad += 1
    for h in budova:
        if h not in t:
            print(f"{path}: нема розділу «{h}» (format.md §2)")
            bad += 1
    return bad


def lint(paths):
    if not paths:
        print("Лінт: не вказано файлів.")
        return 2
    lyudy = DATA["lyudy"]
    bad, pomylka = 0, False
    for path in failly(paths):
        try:
            t = pathlib.Path(path).read_text(encoding="utf-8")
        except OSError as e:
            print(f"{path}: не вдалося прочитати ({e.strerror})")
            pomylka = True
            continue
        for w in DATA["zaboroneni_slova"]:
            for m in poshuk(w, t):
                line = t[: m.start()].count("\n") + 1
                print(f"{path}:{line}: заборонене слово «{m.group(0)}»")
                bad += 1
        bad += obsiah_i_budova(path, t)
        r = rik_rozdilu(t)
        if r is None:
            print(f"{path}: не знайдено рядка дати з роком — перевірку померлих пропущено")
            bad += 1
            continue
        mertvi = [p for p in lyudy if p.get("pom") and p["pom"] <= r]
        zhyvi = [p for p in lyudy if p not in mertvi]
        zhyvi_osnovy = {osnova(p["imya"]).lower() for p in zhyvi}
        # Проміжки тексту, зайняті формами живих: [(початок, кінець, довжина форми)]
        zhyvi_prom = []
        for p in zhyvi:
            for f in {osnova(p["imya"]), *formy(p)}:
                zhyvi_prom += [(m.start(), m.end()) for m in poshuk(f, t)]
        for p in mertvi:
            for f in formy(p, zhyvi_osnovy):
                for m in poshuk(f, t):
                    s, e = m.start(), m.end()
                    # частина довшої форми живого → не згадка померлого
                    if any(a <= s and e <= b and (b - a) > (e - s) for a, b in zhyvi_prom):
                        continue
                    line = t[:s].count("\n") + 1
                    koly = "у тому ж році" if p["pom"] == r else str(p["pom"])
                    print(f"{path}:{line}: згадано {p['imya']} (помер {koly}) — перевір, що як мертвого")
                    bad += 1
                    break
                else:
                    continue
                break
    if pomylka:
        print("Лінт: помилка виклику." + (f" Ще {bad} зауважень." if bad else ""))
        return 2
    print("Лінт: чисто." if not bad else f"Лінт: {bad} зауважень.")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "--lint":
        sys.exit(lint(a[1:]))
    else:
        viky(int(a[0]), a[1] if len(a) > 1 else None)
