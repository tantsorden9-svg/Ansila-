#!/usr/bin/env python3
"""ЛИСТОК ЦИКЛУ — усе, на що спирається розділ, зібране з усіх файлів стану в один вивід.

  python3 tools/arkush.py <рік кінця циклу> [крок: rik|misiats|tyzhden] [місяці, напр. 10-12 або 1]

Навіщо (вказівка користувача, 01.12.2026: «зв'язок побудуй, щоб опиратися завжди на все й нічого не упускати»):
розділ пишеться ТІЛЬКИ з цього листка. Листок нічого не кидає — він читає:
  крок і обсяг (state/format.md) · де ми (state/stan.md) · віки (check.py) · кидок року (journal/kydky.md) ·
  хто в дворі й що є (state/mayno.json, коротко) · їжа по порах (state/pobut.md §1) · природа по місяцях (state/pryroda.md) ·
  коло року віри (state/vira.md §5) · світ цього року (state/khronika.json) · цілі людей (state/tsili.md) ·
  стосунки (state/stosunky.json) · відкриті лінії (state/stan.md) · заборони (state/utochnennia.md, lyudy.json).
Якщо якогось джерела нема — листок так і пише «НЕМА», а не мовчить.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = ROOT / "state"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MIS = ["", "Січень", "Лютий", "Березень", "Квітень", "Травень", "Червень", "Липень", "Серпень", "Вересень", "Жовтень", "Листопад", "Грудень"]
PORA = {12: "Зима", 1: "Зима", 2: "Зима", 3: "Весна", 4: "Весна", 5: "Весна", 6: "Літо", 7: "Літо", 8: "Літо", 9: "Осінь", 10: "Осінь", 11: "Осінь"}
KROK = {  # обсяг — до розділу 254 (старий каскад, калібрований на циклах 1–217); з 255 (рік 384) — без норми, див. main()
    "tyzhden": ("тиждень", "600–800 слів"),
    "misiats": ("місяць", "1000–1200 слів"),
    "rik": ("рік (вересень–серпень; цикл 255 — жовт. 383 — серп. 384)", "1800–2200 слів"),
}


def tekst(p):
    f = S / p
    return f.read_text(encoding="utf-8") if f.exists() else None


def hdr(t):
    print(f"\n══ {t} ══")


def misiatsi(rik, krok, arg):
    if arg:
        a, _, b = arg.partition("-")
        a, b = int(a), int(b or a)
        return list(range(a, b + 1)) if a <= b else list(range(a, 13)) + list(range(1, b + 1))
    if krok != "rik":
        return []
    if rik <= 383:  # старі цикли — жовтень–вересень
        return [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    if rik == 384:  # перехідний цикл 255 — жовт. 383 — серп. 384
        return [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8]
    return [9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8]  # з 256 — вересень–серпень (pravyla.md §0)


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    rik = int(sys.argv[1])
    krok = sys.argv[2] if len(sys.argv) > 2 else "rik"
    mis = misiatsi(rik, krok, sys.argv[3] if len(sys.argv) > 3 else None)
    k, obsiah = KROK.get(krok, KROK["rik"])
    if rik >= 384:  # з розділу 255 — рік з порами, довжина без норми (state/format.md §1)
        obsiah = "без норми; у кожній порі ≥2 сцени; вузол — спуск до тижнів і днів (format.md §1)"
    print(f"ЛИСТОК ЦИКЛУ — {k}, {', '.join(MIS[m] for m in mis) or 'місяці не вказано'}; рік кінця {rik}. Обсяг розділу: {obsiah}.")
    print("Формат — state/format.md; скарги користувача й механізми — state/skargy.md. Писати лише з цього листка; чого тут нема — нема в тексті.")

    hdr("1. Де ми (state/stan.md, шапка)")
    st = tekst("stan.md")
    print("\n".join(st.splitlines()[:12]) if st else "НЕМА state/stan.md")

    hdr(f"2. Віки на {rik} (tools/check.py; рік додається в березні)")
    ly = json.loads(tekst("lyudy.json"))
    sys.path.insert(0, str(ROOT / "tools"))
    import kalendar
    def vik(p, r): return kalendar.vik(p["nar"], p.get("mis", 1), r)
    for p in ly["lyudy"]:
        if (p.get("pom") and p["pom"] < rik - 1) or p["nar"] > rik:
            continue
        do, pislia = vik(p, rik - 1), vik(p, rik)
        mertv = f" († {p['pom']})" if p.get("pom") else ""
        print(f"  {p['imya']}: {('≈' if p.get('pryblyzno') else '')}{do}{'' if do == pislia else f' → {pislia} з березня'}{mertv} [{p.get('grupa', '')}]")

    hdr(f"3. Кидок року {rik} (journal/kydky.md — дослівно; не перекидати)")
    kd = (ROOT / "journal" / "kydky.md").read_text(encoding="utf-8") if (ROOT / "journal" / "kydky.md").exists() else ""
    m = list(re.finditer(rf"════ АРКУШ РОКУ: (?:жовтень|вересень) {rik - 1} — (?:вересень|серпень) {rik} ════", kd))
    if not m:
        print(f"НЕМА — спершу: python3 tools/rik.py {rik} <урожай {rik - 1}>")
    else:
        kus = kd[m[-1].start():]
        kinets = re.search(r"\n(?=## |════ АРКУШ)", kus[10:])
        print(kus[: kinets.start() + 10 if kinets else len(kus)].strip())
        if len(m) > 1:
            print(f"!!! УВАГА: аркуш року {rik} кинуто {len(m)} рази — чинний ПЕРШИЙ; повтор — порушення правила")

    hdr(f"3в. Здоров'я пір року {rik} (state/zdorovya.json — кидки `zdorovya.py pora`; з осені 386 тут і смерть)")
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import zdorovya as zd_
        z = zd_.load()
        k0 = zd_.indeks("осінь", rik - 1)
        for k in range(k0, k0 + 4):
            p_, r_ = zd_.pora_z_indeksu(k)
            kod = zd_.kod_pory(p_, r_)
            if kod not in z.get("pory", {}) and k < zd_.indeks("весна", 386):
                print(f"  {kod}: до рушія здоров'я (розд. ≤259) — не кидається")
                continue
            if kod not in z.get("pory", {}):
                print(f"  {kod}: кидка ще нема — python3 tools/pora.py kydky {p_} --rik {r_} (кличе {zd_.komanda_pory(p_, r_)} після огляду рушія)")
                continue
            print(f"  {kod}:")
            for imya, h in z["lyudy"].items():
                ozn = [f"{o['shcho']} [{o['liniia']}, {o.get('vazhkist')}]" for o in h.get("oznaky", []) if o.get("k") == k]
                pol = [f"пологи: мати — {x.get('maty')}; дитина — {x.get('dytyna')}, {x.get('stat')}" for x in h.get("pology", []) if x.get("k") == k]
                vh = h.get("vahitnist", {})
                vah = [f"завагітніла, пологи ≈{vh['pology']}"] if vh and vh.get("k_pology", -9) - 3 == k else []
                nem = [f"народилось — {h.get('mitsnist')}" + (f"; † {h['smert']['koly']} — {h['smert']['prychyna']}" if h.get("smert") and h["smert"].get("liniia") == "немовля" else "")] if h.get("k_nar") == k else []
                sm = [f"† {h['smert']['koly']} — {h['smert']['prychyna']}" + (f" (ознаки: {'; '.join(h['smert'].get('oznaky_napered') or [])})" if h['smert'].get('oznaky_napered') else "")] \
                    if h.get("smert") and (h.get("pomre_pory", {}).get("k") == k or (h["smert"].get("dzherelo", "").startswith("zdorovya.py pora (кидок пологів") and any(x.get("k") == k for x in h.get("pology", [])))) else []
                if h.get("pomre_pory", {}).get("k") == k and not h.get("smert"):
                    sm = [f"ПОМИРАЄ цієї пори — причини й місяця ще нема: zdorovya.py smert \"{imya}\" --pora {p_} --rik {r_}"]
                rr = ozn + pol + vah + nem + sm
                if rr:
                    print(f"    {imya}: " + "; ".join(rr))
    except Exception as e:  # noqa: BLE001
        print(f"  НЕ ПРОЧИТАВ state/zdorovya.json: {e}")

    hdr("4. Двір і майно — коротко (state/mayno.json; повні числа — сторінка «Господарство», у прозу — лише що змінилось і чому)")
    md = json.loads(tekst("mayno.json"))
    s = md.get("selo", {})
    print(f"  душ при хаті: {s.get('dushi', '?')}")
    for r in s.get("hudoba", []):  # зерно — у коморі нижче (selo.zerno_382_383 — лише історія)
        print(f"  {r[0]}: {r[1]}")
    for r in s.get("rechi", []):
        if re.match(r"срібло|сир|сіно|сіль", r[0]):
            print(f"  {r[0]}: {r[1]}")
    hor = s.get("dilianky", {}).get("horody", [])
    print(f"  город: {'; '.join(h['nazva'] + ' — ' + h.get('shcho', '') for h in hor) or 'НЕМА'}")
    print("  комора (selo.komora; [?] — назвати в циклі; рахує tools/yadro.py):")
    for r in s.get("komora", []):
        if not r[0].startswith("_"):
            print(f"    {r[0]}: {r[1]}")
    zn = md.get("znos", {})
    if zn:
        print("  знос (бали 0–10; поріг — лагодити): " + "; ".join(f"{r[0]} {r[1]}" for r in zn.get("hrupy", [])))
    a = md.get(md.get("geroi", "ansila")) or md.get("ansila", {})  # герой-оповідач (з груд. 385 — Гайна, mayno.json → hayna)
    print(f"  тіло героя ({md.get('geroi', 'ansila')}): {a.get('tilo', 'НЕМА')}")

    hdr("5. Їжа по порах (state/pobut.md §1) — що саме їдять, город, що бракує")
    pb = tekst("pobut.md") or ""
    pory = {PORA[x] for x in mis} or {"Осінь", "Зима", "Весна", "Літо"}
    for l in pb.splitlines():
        if l.startswith("| ") and any(l.startswith(f"| {p}") for p in pory):
            print("  " + l)
    for l in pb.splitlines():
        if re.match(r"^- (Посуд|Пиття)", l):
            print("  " + l)

    hdr("6. Природа по місяцях (state/pryroda.md) — у кожній порі хоч одна жива істота чи рослина в дії")
    pr = tekst("pryroda.md") or ""
    for l in pr.splitlines():
        if l.startswith("| **") and any(MIS[x] in l or (x in (12, 1, 2) and "Грудень–лютий" in l) for x in mis or range(1, 13)):
            print("  " + l)

    hdr("7. Віра: коло року (state/vira.md §5) — вчинком, щонайменше двічі")
    vr = tekst("vira.md") or ""
    sek = vr.split("**Коло року**", 1)
    if len(sek) > 1:
        KOLY = {"Найдовша ніч": {12}, "Перша борозна": {3, 4}, "Весняна жертва": {3, 4, 5}, "Вигін худоби": {4, 5},
                "Найкоротша ніч": {6}, "Перший сніп": {7, 8}, "Поминання": {9, 10, 11}}  # vira.md §5 — коли яке свято
        for l in sek[1].splitlines()[3:12]:
            if l.startswith("| **"):
                nazva = re.match(r"\| \*\*(.+?)\*\*", l).group(1)
                if not mis or KOLY.get(nazva, set(range(1, 13))) & set(mis):
                    print("  " + l)
        print("  (решта кола року — поза цими місяцями; знаки й страхи — vira.md §5 «Знаки й страхи», обряди життя — «Життя людини»)")
    for l in vr.splitlines():
        if l.startswith("- **Ансіла:** скептик"):
            print("  " + l)

    hdr(f"8. Світ у {rik - 1}–{rik} (state/khronika.json) — доходить вістями, із запізненням")
    kh = json.loads(tekst("khronika.json"))
    for f in kh["fon"]:
        if f["vid"] <= rik < f["do"]:
            print(f"  тло [{f['pevnist']}]: {f['shcho']}")
    for e in kh["roky"]:
        if rik - 3 <= e["rik"] <= rik:
            print(f"  {e['rik']} [{e['pevnist']}]: {e['shcho']} | шлях вісті: {e['dokhodyt'][0]}, {e['dokhodyt'][2]} | селу: {e['selo']}")

    dr = kh.get("dvir_reiks", {})
    for t in dr.get("tysk", []):
        if t["vid"] <= rik < t["do"]:
            print("  двір reiks під гунами — у кидку року (rik.py §6б); що відомо: state/syly.md §0:")
    sy = tekst("syly.md") or ""
    if "## 0. ДВІР ЗАРАЗ" in sy:
        for l in sy.split("## 0. ДВІР ЗАРАЗ", 1)[1].split("\n## ", 1)[0].splitlines():
            if l.startswith("| 3") or l.startswith("| 4"):
                print("   " + l[:260])
    print("  данина reiksу — один збір восени, по звозу (з 383; state/utochnennia.md)")

    hdr("9. Цілі людей (state/tsili.md) — 2–3 мають зрушити")
    ts = tekst("tsili.md") or ""
    for blok in re.split(r"\n(?=## )", ts):
        if re.match(r"## (" + "|".join(["Ансіла", "Свануільда", "Гайна", "Дагамунд", "Мерила"]
                                       + [re.escape(re.split(r" \(", i)[0]) for i in md.get("selo", {}).get("yidtsi", []) if i[0] != "Н" or not i.startswith("Немовля")]) + r")", blok):
            ryadky = blok.strip().splitlines()
            print("  " + ryadky[0])
            for l in ryadky[1:4]:
                print("    " + l[:300])

    hdr("10. Стосунки (state/stosunky.json) — зсув видно вчинком")
    stt = json.loads(tekst("stosunky.json"))
    for a_, b_, v, chomu, koly in stt["pary"]:
        print(f"  {a_} ↔ {b_}: {v:+d} — {chomu} ({koly})")

    hdr("11. Відкриті лінії (state/stan.md) — важливі хоч реченням")
    if st and "## Активні відкриті лінії" in st:
        print(st.split("## Активні відкриті лінії", 1)[1].strip())

    hdr("12. Заборони й те, що легко зламати")
    cl = (ROOT / "state" / "utochnennia.md").read_text(encoding="utf-8")
    if "## Відомі уточнення" in cl:
        for l in cl.split("## Відомі уточнення", 1)[1].splitlines():
            if l.startswith("- "):
                print("  " + l[:220])
    print(f"  заборонені слова (lyudy.json): {', '.join(ly.get('zaboroneni_slova', [])) or 'нема'}")

    print("\n→ Далі: план мовчки за state/format.md → розділ → python3 tools/check.py --lint <розділ> → журнал → стан.")


if __name__ == "__main__":
    main()
