#!/usr/bin/env python3
"""Міцність кожної речі (Ден, 14.12.2026: «всі інструменти речі мають свою прочність, по якій вони
знашуються з часом або при випадку»). Частина рушія ядра: виклик — через tools/yadro.py.

  python3 tools/yadro.py rechi stan                                — кожна річ: бали, поріг, що зношується
  python3 tools/yadro.py rechi vypadky <пора> --rik N [--seed S]   — КИДОК: випадки пори (тріснув, загубив, миші) — раз на пору
  python3 tools/yadro.py rechi lahodyty "<річ>" [--shtuka K] --koly "лют. 386" [--mis 2] --khto "Гайна" [--chomu "…"]
  python3 tools/yadro.py rechi nova "<річ>" [--shtuka K] --koly "…" [--mis M] --zvidky "…"     — нова замість старої (бали 10)
  python3 tools/yadro.py rechi vtracheno "<річ>" [--shtuka K] [--inshu] --koly "…" --chomu "…" — загубили, віддали, пішла на латки
  python3 tools/yadro.py rechi perevir

Як рахує:
- Кожна річ (state/mayno.json → znos.rechi) має бали 0–10 (10 — нова); для кількох однакових (горщики, верші) —
  бали кожної штуки. Норми — doslidzhennya/yadro/yadro-dani.json → znos.rechi_normy (дослідження
  doslidzhennya/rechi-sluzhba.md: строк служби, ужиток по порах, випадки, лагодження).
- Знос за пору = норма зносу × ужиток пори × свій множник речі (лежить у скрині — мало) × погода групи
  (EFEKTY у yadro.py) × місяців/3. Рахує `yadro.py pora`; `--zapysaty` пише бали назад.
- Випадки пори кидає ЛИШЕ `rechi vypadky` (кубик із журналом, journal/kydky.md) — рушій `pora` кубиків не кидає.
  `pora --zapysaty` не запише пору, поки її випадки не кинуто.
- Місяць (15.12.2026): lahodyty і nova посеред пори пишуть місяць числом (--mis або з --koly: «лист. 386» → 11) у
  r["pory_podii"]; `pora` рахує знос такої штуки помісячно — до місяця старий бал, з місяця (включно) — новий.
  Нові постоли з листопада зношуються за один місяць, не за всю осінь (уроки циклів 260, 262).
- Втрата (15.12.2026): `vtracheno` без --shtuka бере штуку з випадку цієї пори (кидок `vypadky`); іншу штуку —
  лише з --inshu (урок циклу 262: тріснув горщик №5, а знято №3).
- Лагодження — рішення персонажа: `rechi lahodyty` повертає бали (не вище стелі), кожна лагодина знижує
  стелю на 1 (дослідження, МОДЕЛЬ); після N лагодин рушій каже «час міняти».
- Групи зносу (інструмент, одяг, посуд, снасті — правило Дена 13.12: знос групами) — це середнє з речей групи,
  що в ужитку (лежачі в скрині й речі Гайниного двору за тином у середнє не йдуть).
"""
import json, pathlib, random, re, secrets, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402  спільний календар (пори, місяці, вік)

ROOT = pathlib.Path(__file__).resolve().parent.parent
FY = ROOT / "doslidzhennya" / "yadro" / "yadro-dani.json"
FM = ROOT / "state" / "mayno.json"
PORA_ID = {"осінь": "osin", "зима": "zyma", "весна": "vesna", "літо": "lito"}
HRUPY_RECHEI = ("instrument", "odyah", "posud", "snasti")
PORIH = 3          # нижче — «треба лагодити або міняти» [МОДЕЛЬ; дослідження: непридатне ≤2]
LEZHYT_SLOVA = re.compile(r"міль|миш", re.I)  # що може статися з річчю, яка лежить
PORY = kalendar.PORY
MIS_SLOVA = re.compile(r"(?<!\w)(січ|лют|бер|квіт|трав|черв|лип|серп|вер|жовт|лист|груд)[а-яіїєґ']*\.?\s*\d{3}", re.I)
MIS_N = kalendar.MIS_N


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


def po_shtukah(r, pole, zapasne):
    """Поле (maks, remontiv) для кожної штуки: у записах до 29.12.2026 воно одне на всі."""
    v = r.get(pole, zapasne)
    return list(v) if isinstance(v, list) else [v] * len(baly(r))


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


def pora_rechi(y, m, pora_, ef_znos, misy, znak=None):
    """Для yadro.pora: нові бали речей, середні груп, рядки друку й тиску.
    misy — місяці пори (список; з --vid — коротший). Штука з подією цієї пори (rechi nova / lahodyty з місяцем,
    r["pory_podii"]) зношується помісячно: до місяця події — старий бал, з місяця події (включно) — після події."""
    if isinstance(misy, int):  # старий виклик — кількість місяців
        misy = list(range(misy))
    nove, druk, tysk = {}, [], []
    for i, r in enumerate(spys(m)):
        if r.get("vtracheno"):
            continue
        sp = znos_pory(y, r, pora_, ef_znos, len(misy))
        podii = [p for p in r.get("pory_podii", []) if znak and p.get("pora") == znak]
        b2 = []
        for k, x in enumerate(baly(r)):
            pk = [p for p in podii if p.get("shtuka", 0) == k]
            if not pk:
                b2.append(None if x is None else round(max(x - sp, 0), 2))
                continue
            b = pk[0].get("bal_do")  # бал до першої події пори (після випадків)
            sp_m = sp / len(misy)
            for j, mi in enumerate(misy):
                for p in pk:
                    if (misy.index(p["mis"]) if p["mis"] in misy else 0) == j:
                        if p["typ"] == "nova":
                            b = 10.0
                        elif p["typ"] == "lahodyty" and b is not None:
                            b = max(b, min(b + p["plius"], p["stelia"]))  # лагодження не псує
                        elif p["typ"] == "vtracheno":
                            b = None
                if b is not None:
                    b = max(b - sp_m, 0)
            if x is None:  # загубили після події — лишається «нема»
                b = None
            b2.append(None if b is None else round(b, 2))
        nove[i] = b2 if isinstance(r["bal"], list) else b2[0]
        vytratne = norma(y, r)["znos_za_sezon_pry_vzhytku_1"] > 10
        slabi = [k for k, x in enumerate(b2) if x is not None and x <= PORIH]
        if slabi and (v_uzhytku(r) or r["de"].startswith("dvir_hayny")):
            n = norma(y, r)
            lh = n.get("lahodzhennia", {})
            shto = "витратне — нові робити" if vytratne else (
                "час міняти" if max(po_shtukah(r, "remontiv", 0)) >= lh.get("zaminiuiut_pislia_remontiv", 99) else
                f"лагодити: {lh.get('khto', '?')}, {lh.get('chas', '?')}")
            shtuk = f" (штук {len(slabi)} з {len(b2)})" if len(b2) > 1 else ""
            tysk.append(f"річ «{r['rich']}»{shtuk}: ≤{PORIH} з 10 — {shto}")
        mitka = "  (з місяця події: " + ", ".join(f"{p['typ']} {p['mis']}" + (f" #{p['shtuka'] + 1}" if len(b2) > 1 else "") for p in podii) + ")" if podii else ""
        druk.append(f"- {r['rich']}: {' '.join(f(x) for x in baly(r) if x is not None)} → "
                    f"{' '.join(f(x) for x in b2 if x is not None)}" + ("" if v_uzhytku(r) else "  (лежить / за тином — не в середньому)") + mitka)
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


def vidkryta_pora(m):
    """Пора, випадки якої вже кинуто, а саму пору ще не записано (`pora --zapysaty`) — у ній зараз рішення; нема — None."""
    zn = m.get("znos", {})
    kyd = zn.get("rechi_vypadky", [])
    if kyd and kyd[-1] not in zn.get("rechi_pory", []):
        return kyd[-1]
    return None


def misiats_podii(a, znak):
    """Місяць події числом: --mis M або з --koly («лист. 386» → 11). Має бути в місяцях відкритої пори."""
    mis = _arg(a, "--mis")
    if mis is not None:
        mis = int(mis)
    else:
        z = MIS_SLOVA.search(_arg(a, "--koly", "") or "")
        mis = MIS_N[z.group(1).lower()] if z else None
    if znak is None:
        return mis  # пору ще не відкрито (випадки не кинуто) — річ рахуватиметься з початку наступної пори
    pora_ = znak.split("»")[0].strip("«")
    if mis is None:
        sys.exit(f"Місяць події не видно з --koly — дай --mis <1–12> (пора {znak}: місяці {PORY[pora_]}). "
                 "Знос пори рахується від цього місяця.")
    if mis not in PORY[pora_]:
        sys.exit(f"--mis {mis}: місяця нема в порі {znak} ({PORY[pora_]}). Подія іншої пори — записати в ту пору.")
    return mis


def podiia(r, znak, k, mis, typ, bal_do, **dod):
    """Подія пори для штуки k (знос рахує `pora` від місяця mis)."""
    if znak is None or mis is None:
        return
    r.setdefault("pory_podii", []).append({"pora": znak, "shtuka": k, "mis": mis, "typ": typ, "bal_do": bal_do, **dod})


def vypadky_pory(r, znak):
    """[(штука k, що сталося)] — випадки кидка `vypadky` цієї пори для речі r (з її istoriia)."""
    o = []
    for e in r.get("istoriia", []):
        if e and e[0] == znak and str(e[1]).startswith("випадок:"):
            z = re.search(r" #(\d+) \(кидок", str(e[1]))
            o.append((int(z.group(1)) - 1 if z else 0, str(e[1])))
    return o


def ryadok_kydkiv(znak):
    """Рядок journal/kydky.md, де записано кидок випадків пори znak; нема — None."""
    f = ROOT / "journal" / "kydky.md"
    if not f.exists():
        return None
    for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if l.startswith(f"Випадки з речами — {znak};"):
            return i
    return None


def pokazaty_vypadky(m, znak):
    """Що випало в кидку випадків пори (для повтору й для tools/pora.py): рядки друку."""
    o = []
    for r in spys(m):
        for k, t in vypadky_pory(r, znak):
            o.append(f"- {r['rich']}: {t}")
    if not o:
        o.append("- нічого не сталося")
    rk = ryadok_kydkiv(znak)
    o.append(f"Кидок — journal/kydky.md:{rk}" if rk else "Рядка кидка в journal/kydky.md не знайдено")
    return o


def lahodyty(a):
    y, m = load()
    r = znayty(m, a[0])
    koly, khto = _arg(a, "--koly"), _arg(a, "--khto")
    if not koly or not khto:
        sys.exit('потрібно --koly "лют. 386" --khto "хто лагодив"')
    n = norma(y, r)
    lh = n.get("lahodzhennia", {})
    steli = po_shtukah(r, "maks", lh.get("maks_pislia_remontu", 9))  # стеля й лічильник — у кожної штуки свої
    remontiv = po_shtukah(r, "remontiv", 0)
    znak = vidkryta_pora(m)
    mis = misiats_podii(a, znak)
    for k in shtuky(r, a):
        b = baly(r)[k]
        if b is None:
            sys.exit(f"«{r['rich']}» #{k + 1}: штуки нема (втрачено) — лагодити нічого; нова — rechi nova")
        stelia = steli[k]
        b2 = round(max(b, min(b + lh.get("vidnovliuie_baliv", 2), stelia)), 2)
        podiia(r, znak, k, mis, "lahodyty", b, plius=lh.get("vidnovliuie_baliv", 2), stelia=stelia)
        postavyty(r, k, b2)
        r.setdefault("istoriia", []).append([koly, f"лагодив {khto}" + (f" — {_arg(a, '--chomu')}" if _arg(a, "--chomu") else "")
                                             + (f" (штука {k + 1})" if len(baly(r)) > 1 else ""), b2])
        print(f"«{r['rich']}»{f' #{k + 1}' if len(baly(r)) > 1 else ''}: {f(b)} → {f(b2)} (стеля {stelia})")
        remontiv[k] += 1
        steli[k] = max(stelia - 1, 1)
    r["remontiv"], r["maks"] = (remontiv, steli) if isinstance(r["bal"], list) else (remontiv[0], steli[0])
    if max(remontiv) >= lh.get("zaminiuiut_pislia_remontiv", 99):
        print(f"! лагодин уже {max(remontiv)} — за звичаєм таку річ міняють ({lh.get('prymitka', '')})")
    onovyty_hrupy(m)
    save(m)


def nova(a):
    y, m = load()
    r = znayty(m, a[0])
    koly, zv = _arg(a, "--koly"), _arg(a, "--zvidky")
    if not koly or not zv:
        sys.exit('потрібно --koly "…" --zvidky "хто зробив, за що виміняли"')
    znak = vidkryta_pora(m)
    mis = misiats_podii(a, znak)
    for k in shtuky(r, a):
        podiia(r, znak, k, mis, "nova", baly(r)[k])
        postavyty(r, k, 10)
        r.setdefault("istoriia", []).append([koly, f"нова: {zv}" + (f" (штука {k + 1})" if len(baly(r)) > 1 else ""), 10])
    if isinstance(r["bal"], list):
        lh = norma(y, r).get("lahodzhennia", {})
        remontiv, steli = po_shtukah(r, "remontiv", 0), po_shtukah(r, "maks", lh.get("maks_pislia_remontu", 9))
        for k in shtuky(r, a):
            remontiv[k], steli[k] = 0, 10
        r["remontiv"], r["maks"] = remontiv, steli
    else:
        r["remontiv"], r["maks"] = 0, 10
    r.pop("vtracheno", None)  # хоч одна штука є — річ знову в ужитку
    onovyty_hrupy(m)
    save(m)
    print(f"«{r['rich']}»: нова, 10 з 10")


def nazva_shtuky(r, k):
    im = r.get("shtuky_imena") or []
    return f"#{k + 1}" + (f" «{im[k]}»" if k < len(im) else "")


def shtuky_vtraty(r, a, m):
    """Котру штуку знято: --shtuka K; без нього — штука з випадку пори (кидок vypadky); інша — лише з --inshu."""
    n = len(baly(r))
    znak = vidkryta_pora(m) or (m.get("znos", {}).get("rechi_vypadky") or [None])[-1]
    vyp = sorted({k for k, _ in vypadky_pory(r, znak)}) if znak else []
    vyp = [k for k in vyp if k < n and baly(r)[k] is not None]
    rk = ryadok_kydkiv(znak) if znak else None
    de = f" (journal/kydky.md:{rk})" if rk else ""
    k_arg = _arg(a, "--shtuka")
    if k_arg is None:
        if n == 1:
            return [0]
        if len(vyp) == 1:
            print(f"«{r['rich']}» {nazva_shtuky(r, vyp[0])} — штука з випадку пори {znak}{de}")
            return vyp
        if vyp:
            sys.exit(f"«{r['rich']}»: випадки пори {znak} — у штук {', '.join(nazva_shtuky(r, k) for k in vyp)}{de}; скажи котру: --shtuka K")
        sys.exit(f"«{r['rich']}» — {n} штук, випадку пори {znak or '—'} з нею нема; скажи котру: --shtuka 1…{n} (rechi stan)")
    k = int(k_arg)
    assert 1 <= k <= n, f"--shtuka {k}: є 1…{n}"
    if vyp and k - 1 not in vyp and "--inshu" not in a:
        sys.exit(f"!!! --shtuka {k}, а випадок пори {znak} — у {', '.join(nazva_shtuky(r, x) for x in vyp)}{de}. Нічого не змінено.\n"
                 f"  Втрата з випадку — без --shtuka (рушій візьме штуку з кидка). Загубили іншу, не з випадку — додай --inshu.")
    if baly(r)[k - 1] is None:
        sys.exit(f"«{r['rich']}» {nazva_shtuky(r, k - 1)}: штуки вже нема. Нічого не змінено.")
    return [k - 1]


def vtracheno(a):
    y, m = load()
    r = znayty(m, a[0])
    koly, ch = _arg(a, "--koly"), _arg(a, "--chomu")
    if not koly or not ch:
        sys.exit('потрібно --koly "…" --chomu "…"')
    for k in shtuky_vtraty(r, a, m):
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
        print(f"Випадки пори {znak} уже кинуто — повтор був би перекиданням. Нічого не змінено. Що випало:")
        print("\n".join(pokazaty_vypadky(m, znak)))
        sys.exit(1)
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
        for pd in r.get("pory_podii", []):  # події пори з місяцем (nova / lahodyty, 15.12.2026)
            pora_ = str(pd.get("pora", "")).split("»")[0].strip("«")
            assert pora_ in PORY and pd.get("mis") in PORY[pora_], f"rechi: «{r['rich']}» подія {pd} — місяць не з пори"
            assert pd.get("typ") in ("nova", "lahodyty") and 0 <= pd.get("shtuka", 0) < len(baly(r)), f"rechi: «{r['rich']}» подія {pd} — тип чи штука"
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
