#!/usr/bin/env python3
"""ДОМИСЛИ МОДЕЛІ — що модель додає до кидків і стану, і чи за правилами (Ден, 15.12.2026: «треба вирішити, щоб модель
працювала за нашими правилами і якщо вигадувала, то по ним, а не лишнє»). Правило — state/format.md §4а.

  python3 tools/domysly.py perevir <N>   — перевірити розділ N і journal/N.md (з розділу 265 — блок; кличе pora.py perevir)
  python3 tools/domysly.py zvit <N> [M]  — те саме для розділів N…M, лише звіт (для старих розділів; код виходу 0)

Що перевіряє:
1. У журналі є «## Домисли»; кожен рядок: «- <що> — <тип> — <джерело>[ → <куди записано>]».
   Типи — DOZVOLENI; заборонені (число, причина, людина, подія, ознака, минуле без розділу) — падіння з підказкою,
   яким інструментом це роблять. Джерело — файл, що існує; «kydky.md:N» — рядок, що існує; «розд. N» — розділ, що існує.
2. У «## Події» журналу нема голої позначки [МОДЕЛЬ] — домисел іде в «## Домисли» з типом.
3. У прозі кожне «Батько казав / дід говорив / Ансіла вчив …» (слова мертвого, не «казав би») має рядок типу
   «минуле» з розділом раніше цього, і в тому розділі справді є ці слова (≥ половина значущих основ).
Перевірка механічна: «сцена» (репліка, жест, запах) не має нести нового факту — це читає самоперевірка (auditor, lohika).
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
VID = 265                      # з якого розділу правило діє як блок (Ден, 15.12.2026)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# тип → (що це; які джерела годяться — регулярний вираз по рядку; що треба ще)
DOZVOLENI = {
    "сцена":  ("репліка, жест, запах, як іде робота — без нового факту", None),
    "побут":  ("як роблять, що їдять, звичай, обряд, формула",
               r"vira\.md|pobut\.md|pryroda\.md|doslidzhennya/|ПРИПУЩЕННЯ"),
    "хто":    ("хто саме з двору чи села зробив те, що кидок чи рішення дали двору чи групі",
               r"lyudy\.json|rodovid\.json|mayno\.json|kydky\.md:\d+|rishennia/"),
    "місце":  ("де саме", r"heohrafiya\.json|mayno\.json|розд\.\s*\d+|chapters/\d{3}|аркуш"),
    "річ":    ("яка саме річ (з чого, який вигляд)", r"mayno\.json"),
    "минуле": ("спогад, давні слова мертвого, давня подія", r"розд\.\s*\d+|chapters/\d{3}|state/[\w-]+\.(md|json)"),
    "чутка":  ("що саме кажуть у вісті чи чутці", r"khronika\.json|kydky\.md:\d+|аркуш"),
}
ZABORONENI = {
    "число":  "число дає рушій, кидок (tools/dod.py) або рішення в journal/rishennia — не модель",
    "причина": "причину смерті чи хвороби — zdorovya.py smert / кидок; чому людина вчинила — рішення в rishennia з «chomu»",
    "людина": "нова людина — лише tools/imena.py і кидок (CLAUDE.md п. 8), запис у lyudy.json",
    "подія":  "подія, якої не дав кидок чи рішення (і варіант, що не випав), — у текст не йде",
    "ознака": "ознака хвороби — лише з кидка здоров'я, не більше, ніж він дав",
}


def rozibraty(l):
    """«- що — тип — джерело»: тип — перша частина після «що», яка є відомим типом (у «що» теж буває тире)."""
    ch = [x.strip() for x in re.sub(r"^\s*-\s+", "", l).split(" — ")]
    for i in range(1, len(ch)):
        typ = ch[i].lower().strip("`*")
        if typ in DOZVOLENI or typ in ZABORONENI:
            return {"shcho": " — ".join(ch[:i]), "typ": typ, "dzh": " — ".join(ch[i + 1:])}
    return None
SLOVA_MERTVYKH = re.compile(
    r"(?<!\w)(Батько|батько|Дід|дід|Ансіла|Ансіл[ау])\s+(казав|говорив|вчив|учив|повторював|приказував)(?!\s+би)\b[^.!?\n]*")
SKARHA = re.compile(r"\[МОДЕЛЬ")


def sektsia(t, nazva):
    m = re.search(rf"(?m)^## {nazva}[^\n]*\n(.*?)(?=^## |\Z)", t, re.S)
    return m.group(1) if m else None


def osnovy(t):
    return {w[:5].lower() for w in re.findall(r"[\w'’]+", t) if len(w) >= 5}


def rozdil(n):
    f = sorted((ROOT / "chapters").glob(f"{n:03d}-*.md"))
    return f[0] if f else None


def fail_dzherela(s):
    """Чи існує файл з посилання; шукає й у state/, journal/, doslidzhennya/, tools/."""
    s = s.strip("`")
    for k in (ROOT / s, ROOT / "state" / s, ROOT / "journal" / s, ROOT / "doslidzhennya" / s, ROOT / "tools" / s):
        if k.exists():
            return k
    return None


def perevir_dzherelo(dzh, n, zle, ryadok):
    """Кожне посилання в джерелі має існувати."""
    for f in re.findall(r"`?([\w./-]+\.(?:md|json|py))(?::(\d+))?`?", dzh):
        shliakh, ryad = f
        if shliakh.startswith(("http", "www")):
            continue
        k = fail_dzherela(shliakh)
        if not k:
            zle.append(f"{ryadok}: джерела «{shliakh}» нема в репозиторії")
        elif ryad and int(ryad) > len(k.read_text(encoding="utf-8").splitlines()):
            zle.append(f"{ryadok}: у {shliakh} нема рядка {ryad}")
    for x in re.findall(r"розд\.\s*(\d+)|chapters/(\d{3})", dzh):
        r = int(x[0] or x[1])
        if not rozdil(r):
            zle.append(f"{ryadok}: розділу {r} нема")


def perevir(n, tykho=False):
    """Повертає список зауважень для розділу n."""
    zle = []
    rf = rozdil(n)
    jf = ROOT / "journal" / f"{n:03d}.md"
    if not rf or not jf.exists():
        return [f"нема розділу {n} або journal/{n:03d}.md"]
    t, j = rf.read_text(encoding="utf-8"), jf.read_text(encoding="utf-8")
    jn = f"journal/{n:03d}.md"

    # 2. гола [МОДЕЛЬ] у «Подіях»
    pod = sektsia(j, "Події") or ""
    for i, l in enumerate(pod.splitlines(), 1):
        if SKARHA.search(l):
            zle.append(f"{jn} «Події»: [МОДЕЛЬ] — перенести в «## Домисли» з типом: {l.strip()[:120]}")

    # 1. «## Домисли»
    dom = sektsia(j, "Домисли")
    ryadky = []
    if dom is None:
        zle.append(f"{jn}: нема розділу «## Домисли» (state/format.md §4а; якщо домислів нема — рядок «- нема»)")
    else:
        for l in dom.splitlines():
            if not l.strip() or not l.lstrip().startswith("-"):
                continue
            if l.strip() in ("- нема", "- нема."):
                continue
            m = rozibraty(l)
            if not m:
                zle.append(f"{jn} «Домисли»: рядок не за формою «- що — тип — джерело» (тип: {', '.join(DOZVOLENI)}): {l.strip()[:120]}")
                continue
            typ, dzh = m["typ"], m["dzh"]
            kor = l.strip()[:90]
            if typ in ZABORONENI:
                zle.append(f"{jn} «Домисли»: «{typ}» моделі вигадувати не можна — {ZABORONENI[typ]}: {kor}")
                continue
            if typ not in DOZVOLENI:
                zle.append(f"{jn} «Домисли»: невідомий тип «{typ}» (є: {', '.join(DOZVOLENI)}): {kor}")
                continue
            vymoha = DOZVOLENI[typ][1]
            if vymoha and not re.search(vymoha, dzh):
                zle.append(f"{jn} «Домисли»: тип «{typ}» — джерело має бути з: {vymoha.replace(chr(92), '')}: {kor}")
                continue
            if typ == "минуле":
                ranishe = [int(a or b) for a, b in re.findall(r"розд\.\s*(\d+)|chapters/(\d{3})", dzh)]
                if any(r >= n for r in ranishe):
                    zle.append(f"{jn} «Домисли»: «минуле» з розділу {n} чи пізнішого — лише з раніших: {kor}")
                    continue
            perevir_dzherelo(dzh, n, zle, f"{jn} «Домисли»")
            ryadky.append((typ, m["shcho"], dzh))

    # 3. слова мертвих у прозі
    mynule = [(osnovy(sh), [int(a or b) for a, b in re.findall(r"розд\.\s*(\d+)|chapters/(\d{3})", d)])
              for typ, sh, d in ryadky if typ == "минуле"]
    for i, l in enumerate(t.splitlines(), 1):
        for m in SLOVA_MERTVYKH.finditer(l):
            fraza = m.group(0)
            os_ = osnovy(fraza) - osnovy(m.group(1) + " " + m.group(2))
            if not os_:
                continue
            znaideno = False
            for os_r, rr in mynule:
                if len(os_ & os_r) * 2 < len(os_):
                    continue
                for r in rr:
                    f = rozdil(r)
                    if f and len(os_ & osnovy(f.read_text(encoding="utf-8"))) * 2 >= len(os_):
                        znaideno = True
            if not znaideno:
                zle.append(f"{rf.relative_to(ROOT)}:{i}: слова мертвого без джерела — «{fraza.strip()[:90]}». "
                           f"Або рядок «минуле — розд. N» (N < {n}, у ньому ці слова є), або думка оповідача («я думаю…»)")
    return zle


def main(a):
    if len(a) >= 2 and a[0] == "perevir":
        n = int(a[1])
        if n < VID:
            print(f"Домисли: розділ {n} — до {VID}, правило ще не діяло (звіт: tools/domysly.py zvit {n})")
            return 0
        zle = perevir(n)
        for z in zle:
            print(z)
        print(f"Домисли: розділ {n} — " + ("гаразд" if not zle else f"{len(zle)} зауважень (state/format.md §4а)"))
        return 1 if zle else 0
    if len(a) >= 2 and a[0] == "zvit":
        n1 = int(a[1])
        n2 = int(a[2]) if len(a) > 2 else n1
        for n in range(n1, n2 + 1):
            zle = perevir(n)
            print(f"══ Розділ {n}: {len(zle)} зауважень")
            for z in zle:
                print("  " + z)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
