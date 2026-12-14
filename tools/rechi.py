#!/usr/bin/env python3
"""Міцність кожної речі (Ден, 14.12.2026: «всі інструменти речі мають свою прочність, по якій вони
знашуються з часом або при випадку»). Частина рушія ядра: виклик — через tools/yadro.py.

  python3 tools/yadro.py rechi stan                                — кожна річ: бали, поріг, що зношується
  python3 tools/yadro.py rechi vypadky <пора> --rik N [--seed S]   — КИДОК: випадки пори (тріснув, загубив, миші) — раз на пору
  python3 tools/yadro.py rechi lahodyty "<річ>" [--shtuka K] --koly "лют. 386" --khto "Гайна" [--chomu "…"]
  python3 tools/yadro.py rechi nova "<річ>" [--shtuka K] --koly "…" --zvidky "…"     — нова замість старої (бали 10)
  python3 tools/yadro.py rechi vtracheno "<річ>" [--shtuka K] --koly "…" --chomu "…" — загубили, віддали, пішла на латки
  python3 tools/yadro.py rechi perevir

Як рахує:
- Кожна річ (state/mayno.json → znos.rechi) має бали 0–10 (10 — нова); для кількох однакових (горщики, верші) —
  бали кожної штуки. Норми — doslidzhennya/yadro/yadro-dani.json → znos.rechi_normy (дослідження
  doslidzhennya/rechi-sluzhba.md: строк служби, ужиток по порах, випадки, лагодження).
- Знос за пору = норма зносу × ужиток пори × свій множник речі (лежить у скрині — мало) × погода групи
  (EFEKTY у yadro.py) × місяців/3. Рахує `yadro.py pora`; `--zapysaty` пише бали назад.
- Випадки пори кидає ЛИШЕ `rechi vypadky` (кубик із журналом, journal/kydky.md) — рушій `pora` кубиків не кидає.
  `pora --zapysaty` не запише пору, поки її випадки не кинуто.
- Лагодження — рішення персонажа: `rechi lahodyty` повертає бали (не вище стелі), кожна лагодина знижує
  стелю на 1 (дослідження, МОДЕЛЬ); після N лагодин рушій каже «час міняти».
- Групи зносу (інструмент, одяг, посуд, снасті — правило Дена 13.12: знос групами) — це середнє з речей групи,
  що в ужитку (лежачі в скрині й речі Гайниного двору за тином у середнє не йдуть).
"""
import json, pathlib, random, re, secrets, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FY = ROOT / "doslidzhennya" / "yadro" / "yadro-dani.json"
FM = ROOT / "state" / "mayno.json"
PORA_ID = {"осінь": "osin", "зима": "zyma", "весна": "vesna", "літо": "lito"}
HRUPY_RECHEI = ("instrument", "odyah", "posud", "snasti")
PORIH = 3          # нижче — «треба лагодити або міняти» [МОДЕЛЬ; дослідження: непридатне ≤2]
LEZHYT_SLOVA = re.compile(r"міль|миш", re.I)  # що може статися з річчю, яка лежить


def load():
    return json.loads(FY.read_text(encoding="utf-8")), json.loads(FM.read_text(encoding="utf-8"))


def save(m):
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normy(y):
    return y["znos"]["rechi_normy"]["rechi"]


def spys(m):
    return m.get("znos", {}).get("rechi", [])


def baly(r):
    return r["bal"] if isinstance(r["bal"], list) else [r["bal"]]


def seredne(r):
    b = [x for x in baly(r) if x is not None]
    return sum(b) / len(b) if b else 0.0


def v_uzhytku(r):
    return not r.get("lezhyt") and not r.get("vtracheno") and not r["de"].startswith("dvir_hayny")


def norma(y, r):
    n = normy(y)[r["vyd"]]
    if r.get("chastyna"):
        ch = n.get("chastyny", {}).get(r["chastyna"], {})
        n = {**n, **ch}
    return n


def f(x):
    return f"{x:.1f}".replace(".", ",")


def znos_pory(y, r, pora_, ef_znos, misiatsiv):
    """Скільки балів зніме пора з кожної штуки (без випадків)."""
    n = norma(y, r)
    pid = PORA_ID[pora_]
    vz = n.get("vzhytok", {}).get(pid, 1) * r.get("mnozhnyk", 1.0)
    return n["znos_za_sezon_pry_vzhytku_1"] * vz * ef_znos.get(r["hrupa"], 1.0) * misiatsiv / 3


def pora_rechi(y, m, pora_, ef_znos, misiatsiv):
    """Для yadro.pora: нові бали речей, середні груп, рядки друку й тиску."""
    nove, druk, tysk = {}, [], []
    for i, r in enumerate(spys(m)):
        if r.get("vtracheno"):
            continue
        sp = znos_pory(y, r, pora_, ef_znos, misiatsiv)
        b2 = [None if x is None else round(max(x - sp, 0), 2) for x in baly(r)]
        nove[i] = b2 if isinstance(r["bal"], list) else b2[0]
        vytratne = norma(y, r)["znos_za_sezon_pry_vzhytku_1"] > 10
        slabi = [k for k, x in enumerate(b2) if x is not None and x <= PORIH]
        if slabi and (v_uzhytku(r) or r["de"].startswith("dvir_hayny")):
            n = norma(y, r)
            lh = n.get("lahodzhennia", {})
            shto = "витратне — нові робити" if vytratne else (
                "час міняти" if r.get("remontiv", 0) >= lh.get("zaminiuiut_pislia_remontiv", 99) else
                f"лагодити: {lh.get('khto', '?')}, {lh.get('chas', '?')}")
            shtuk = f" (штук {len(slabi)} з {len(b2)})" if len(b2) > 1 else ""
            tysk.append(f"річ «{r['rich']}»{shtuk}: ≤{PORIH} з 10 — {shto}")
        druk.append(f"- {r['rich']}: {' '.join(f(x) for x in baly(r) if x is not None)} → "
                    f"{' '.join(f(x) for x in b2 if x is not None)}" + ("" if v_uzhytku(r) else "  (лежить / за тином — не в середньому)"))
    hrupy = {}
    for g in HRUPY_RECHEI:
        b = []
        for i, r in enumerate(spys(m)):
            if r["hrupa"] == g and v_uzhytku(r) and i in nove:
                b += [x for x in (nove[i] if isinstance(nove[i], list) else [nove[i]]) if x is not None]
        if b:
            hrupy[g] = round(sum(b) / len(b), 2)
    return nove, hrupy, druk, tysk


def seredni_hrup(m):
    o = {}
    for g in HRUPY_RECHEI:
        b = [x for r in spys(m) if r["hrupa"] == g and v_uzhytku(r) for x in baly(r) if x is not None]
        if b:
            o[g] = round(sum(b) / len(b), 2)
    return o


def onovyty_hrupy(m):
    """Після лагодини / нової речі / випадку — групи знову як середнє з речей."""
    s = seredni_hrup(m)
    for row in m["znos"]["hrupy"]:
        if row[0] in s:
            row[1] = f"{s[row[0]]:g}".replace(".", ",")


def zapysaty_pory(m, nove, znak):
    for i, b in nove.items():
        r = spys(m)[i]
        r["bal"] = b
    m["znos"].setdefault("rechi_pory", []).append(znak)


def _arg(a, k, dflt=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else dflt


def znayty(m, nazva):
    z = [r for r in spys(m) if r["rich"] == nazva]
    if not z:
        z = [r for r in spys(m) if nazva.lower() in r["rich"].lower()]
    if len(z) != 1:
        sys.exit(f"річ «{nazva}»: знайдено {len(z)} — {', '.join(r['rich'] for r in z) or 'нема'}. Дай точну назву (rechi stan).")
    return z[0]


def shtuky(r, a):
    k = _arg(a, "--shtuka")
    n = len(baly(r))
    if k is None:
        if n > 1:
            sys.exit(f"«{r['rich']}» — {n} штук; скажи котру: --shtuka 1…{n} (rechi stan)")
        return [0]
    k = int(k)
    assert 1 <= k <= n, f"--shtuka {k}: є 1…{n}"
    return [k - 1]


def postavyty(r, idx, x):
    if isinstance(r["bal"], list):
        r["bal"][idx] = x
    else:
        r["bal"] = x


def lahodyty(a):
    y, m = load()
    r = znayty(m, a[0])
    koly, khto = _arg(a, "--koly"), _arg(a, "--khto")
    if not koly or not khto:
        sys.exit('потрібно --koly "лют. 386" --khto "хто лагодив"')
    n = norma(y, r)
    lh = n.get("lahodzhennia", {})
    stelia = r.get("maks", lh.get("maks_pislia_remontu", 9))
    for k in shtuky(r, a):
        b = baly(r)[k]
        b2 = round(min(b + lh.get("vidnovliuie_baliv", 2), stelia), 2)
        postavyty(r, k, b2)
        r.setdefault("istoriia", []).append([koly, f"лагодив {khto}" + (f" — {_arg(a, '--chomu')}" if _arg(a, "--chomu") else "")
                                             + (f" (штука {k + 1})" if len(baly(r)) > 1 else ""), b2])
        print(f"«{r['rich']}»{f' #{k + 1}' if len(baly(r)) > 1 else ''}: {f(b)} → {f(b2)} (стеля {stelia})")
    r["remontiv"] = r.get("remontiv", 0) + 1
    r["maks"] = max(stelia - 1, 1)
    if r["remontiv"] >= lh.get("zaminiuiut_pislia_remontiv", 99):
        print(f"! лагодин уже {r['remontiv']} — за звичаєм таку річ міняють ({lh.get('prymitka', '')})")
    onovyty_hrupy(m)
    save(m)


def nova(a):
    y, m = load()
    r = znayty(m, a[0])
    koly, zv = _arg(a, "--koly"), _arg(a, "--zvidky")
    if not koly or not zv:
        sys.exit('потрібно --koly "…" --zvidky "хто зробив, за що виміняли"')
    for k in shtuky(r, a):
        postavyty(r, k, 10)
        r.setdefault("istoriia", []).append([koly, f"нова: {zv}" + (f" (штука {k + 1})" if len(baly(r)) > 1 else ""), 10])
    if len(baly(r)) == 1:
        r["remontiv"], r["maks"] = 0, 10
        r.pop("vtracheno", None)
    onovyty_hrupy(m)
    save(m)
    print(f"«{r['rich']}»: нова, 10 з 10")


def vtracheno(a):
    y, m = load()
    r = znayty(m, a[0])
    koly, ch = _arg(a, "--koly"), _arg(a, "--chomu")
    if not koly or not ch:
        sys.exit('потрібно --koly "…" --chomu "…"')
    for k in shtuky(r, a):
        postavyty(r, k, None)
        r.setdefault("istoriia", []).append([koly, f"нема: {ch}" + (f" (штука {k + 1})" if len(baly(r)) > 1 else ""), None])
    if all(x is None for x in baly(r)):
        r["vtracheno"] = f"{koly}: {ch}"
    onovyty_hrupy(m)
    save(m)
    print(f"«{r['rich']}»: записано, що нема")


def vypadky(a):
    sys.path.insert(0, str(ROOT / "tools"))
    import kydky_log
    import yadro as Y
    if not a or a[0] not in PORA_ID:
        sys.exit("rechi vypadky <осінь|зима|весна|літо> --rik N [--seed S]")
    y, m = load()
    pora_ = a[0]
    znak = Y.znak_pory(pora_, a)
    kydano = m["znos"].setdefault("rechi_vypadky", [])
    if znak in kydano:
        sys.exit(f"Випадки пори {znak} уже кинуто — повтор був би перекиданням. Нічого не змінено.")
    seed = int(_arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    pid = PORA_ID[pora_]
    t = kydky_log.start()
    try:
        print(f"Випадки з речами — {znak}; seed {seed} (tools/rechi.py; шанси — yadro-dani.json → znos.rechi_normy, МОДЕЛЬ)")
        bulo = 0
        for r in spys(m):
            if r.get("vtracheno"):
                continue
            n = norma(y, r)
            for k, b in enumerate(baly(r)):
                if b is None or b <= 0:  # уже нема чи вже розбите — випадку не кидаємо
                    continue
                for v in n.get("vypadok", []):
                    if b <= 0:
                        break  # друга біда тій самій штуці цієї пори не рахується
                    if v.get("sezony") and pid not in v["sezony"]:
                        continue
                    if (r.get("lezhyt") or not v_uzhytku(r)) and not LEZHYT_SLOVA.search(v["shcho"]):
                        continue  # у скрині чи в порожній хаті за тином не загубиш і не зламаєш об камінь — лише міль і миші
                    if not r.get("lezhyt") and n.get("vzhytok", {}).get(pid, 1) * r.get("mnozhnyk", 1) == 0 and not LEZHYT_SLOVA.search(v["shcho"]):
                        continue  # цієї пори річчю не користуються
                    kyd = rng.random()
                    if kyd >= v["shans_za_sezon"]:
                        continue
                    bulo += 1
                    nas = v["naslidok"]
                    b2 = None if nas in ("зламано", "втрачено") else round(max(b + nas, 0), 2)
                    if isinstance(nas, str) and nas == "зламано":
                        b2 = 0
                    postavyty(r, k, b2)
                    shtuka = f" #{k + 1}" if len(baly(r)) > 1 else ""
                    r.setdefault("istoriia", []).append([znak, f"випадок: {v['shcho']}{shtuka} (кидок {kyd:.3f} < {v['shans_za_sezon']}, seed {seed})", b2])
                    print(f"- {r['rich']}{shtuka}: {v['shcho']} — {f(b)} → {'нема' if b2 is None else f(b2)} (кидок {kyd:.3f} < шанс {v['shans_za_sezon']})")
                    b = b2 if b2 is not None else 0
                    if b2 is None:
                        break
            if all(x is None for x in baly(r)):
                r["vtracheno"] = f"{znak}: випадок (кидок, seed {seed})"
        if not bulo:
            print("- нічого не сталося")
        kydano.append(znak)
        onovyty_hrupy(m)
        save(m)
        print("Записано в state/mayno.json → znos.rechi. Що робити з поламаним — рішення персонажа (rechi lahodyty / nova / vtracheno).")
    finally:
        kydky_log.finish(t)


def stan():
    y, m = load()
    print(f"Речі (бали 0–10; ≤{PORIH} — лагодити або міняти); групи — середнє речей в ужитку: "
          + ", ".join(f"{g} {f(b)}" for g, b in seredni_hrup(m).items()))
    for r in spys(m):
        n = norma(y, r)
        st = "нема — " + r["vtracheno"] if r.get("vtracheno") else " ".join("—" if x is None else f(x) for x in baly(r))
        print(f"- [{r['hrupa']}] {r['rich']}: {st}; служить {n['sluzhba_rokiv'][0]}–{n['sluzhba_rokiv'][1]} р.; "
              f"лагодин {r.get('remontiv', 0)}, стеля {r.get('maks', 10)}" + ("; лежить" if r.get("lezhyt") else ""))


def perevir(m=None, y=None):
    if m is None:
        y, m = load()
    nm = normy(y)
    for r in spys(m):
        for k in ("rich", "de", "vyd", "hrupa", "bal"):
            assert k in r, f"rechi: «{r.get('rich')}» без поля {k}"
        assert r["vyd"] in nm, f"rechi: «{r['rich']}» — нема норми «{r['vyd']}» у yadro-dani.json → znos.rechi_normy"
        assert r["hrupa"] in HRUPY_RECHEI, f"rechi: «{r['rich']}» — невідома група {r['hrupa']}"
        n = norma(y, r)
        assert "znos_za_sezon_pry_vzhytku_1" in n and "vzhytok" in n, f"rechi: норма «{r['vyd']}» без зносу чи ужитку"
        for x in baly(r):
            assert x is None or 0 <= x <= 10, f"rechi: «{r['rich']}» бал {x} поза 0–10"
        # річ має бути там, де сказано
        de = r["de"].split(".")
        sh = m
        for p in de:
            sh = sh.get(p, {}) if isinstance(sh, dict) else {}
        imena = {row[0] for row in sh} if isinstance(sh, list) else set()
        assert r["rich"] in imena or r.get("rich_u_ryadku") in imena, f"rechi: «{r['rich']}» не знайдено в {r['de']}"
    return True


def karta(y, m):
    """Для сторінки двору: назва рядка речі → (текст для картки, середній бал, поріг)."""
    o = {}
    for r in spys(m):
        n = norma(y, r)
        lh = n.get("lahodzhennia", {})
        if r.get("vtracheno"):
            st = f"нема — {r['vtracheno']}"
        elif isinstance(r["bal"], list):
            st = "по штуках: " + ", ".join("нема" if x is None else f(x) for x in r["bal"]) + " з 10"
        else:
            st = f"{f(r['bal'])} з 10"
        z = [f"Міцність: {st} (≤{PORIH} — лагодити чи міняти)"]
        z.append(f"Служить: {n['sluzhba_rokiv'][0]:g}–{n['sluzhba_rokiv'][1]:g} р.; зношується — {n.get('shcho_znoshuietsia', '?')}")
        if lh:
            z.append(f"Лагодять: {lh.get('khto', '?')}, {lh.get('chas', '?')} — {lh.get('materialy', '')}; лагодин {r.get('remontiv', 0)}"
                     + (f", міняють після {lh['zaminiuiut_pislia_remontiv']}" if lh.get("zaminiuiut_pislia_remontiv") else ""))
        if r.get("lezhyt"):
            z.append("Лежить, не в ужитку — зношується мало (міль, миші)")
        z.append(f"Звідки бали: {r.get('zvidky', '?')}")
        ist = r.get("istoriia", [])
        if ist:
            z.append("Що було: " + "; ".join(f"{a}: {b}" for a, b, *_ in ist[-4:]))
        klyuch = r.get("rich_u_ryadku") or r["rich"]
        bal = None if r.get("vtracheno") else seredne(r)
        if klyuch in o:  # кілька речей в одному рядку (діжки й коромисло, лава й скриня) — тексти підряд, бал — середній
            t0, b0, n0 = o[klyuch]
            if not t0.startswith("• "):
                t0 = f"• {o[klyuch + chr(0)]}\n" + t0
            tekst = t0 + f"\n\n• {r['rich']}\n" + "\n".join(z)
            bb = [x for x in (b0 if isinstance(b0, list) else [b0]) if x is not None] + ([bal] if bal is not None else [])
            o[klyuch] = (tekst, round(sum(bb) / len(bb), 1) if bb else None, PORIH)
        else:
            o[klyuch] = ("\n".join(z), bal, PORIH)
            o[klyuch + chr(0)] = r["rich"]
    return {k: v for k, v in o.items() if not k.endswith(chr(0))}


def main(a):
    if not a or a[0] not in ("stan", "vypadky", "lahodyty", "nova", "vtracheno", "perevir"):
        print(__doc__)
        sys.exit(2)
    {"stan": lambda: stan(), "vypadky": lambda: vypadky(a[1:]), "lahodyty": lambda: lahodyty(a[1:]),
     "nova": lambda: nova(a[1:]), "vtracheno": lambda: vtracheno(a[1:]), "perevir": lambda: (perevir(), print("rechi: гаразд"))}[a[0]]()


if __name__ == "__main__":
    main(sys.argv[1:])
