#!/usr/bin/env python3
"""ЛИХО ДВОРУ ПО ПОРАХ — вовки, псування в ямі, злодій чи потрава, падіж, пожежа (Ден, 16.12.2026: «світ іде, і персонаж
повинен стикатись, вирішувати, викручуватись, або не виходило щось»; «як що він буде щось робити для вирішення проблем,
вони будуть рідше нагадувати про себе». Розбір — doslidzhennya/lykho-dvoru.md; дані — doslidzhennya/yadro/lykho-dani.json).

  python3 tools/lykho.py kydok <пора> --rik N --pohoda "<погода пори>" [--sino-brak] [--seed S]
                                        — кидок лиха пори, ОДИН раз (його кличе tools/pora.py kydky)
  python3 tools/lykho.py rishennia <пора> --rik N <id лиха> <id вибору> --mis M --chomu "…" [--seed S]
                                        — що персонаж зробив із лихом; вибір із шансом кидається тут, раз
  python3 tools/lykho.py shansy <пора> --rik N [--pohoda "…"] [--sino-brak]   — шанси й захисти зараз (кубиків нема)
  python3 tools/lykho.py stan                   — усе лихо й рішення
  python3 tools/lykho.py perevir                — помилки в selo.lykho

Шанс пори = 1 − (1 − річний)^вага пори, далі × захисти двору (пес, загорода, доглянуті ями, сіно) × погода, не вище стелі.
Захисти читаються зі стану: пес — selo.stado (жива голова vyd «собака», вік ≥ 1); загорода — rozbudova.budivli.zahoroda.stan
(«справна» — до 3 років після лагодження, «погана» — після підкопу); ями — бал зносу «піч» проти порогу yadro-dani.json;
тимчасові захисти з рішень (облава, сторож) — selo.lykho.zakhysty. Захист знижує шанс, але не прибирає лихо.
Ознаки наперед (zhyvi-mekhaniky.md §2): природа пори з аркуша року («вовчі сліди», «вовки ближче») чи вовки в сусідньому
дворі (аркуш §10; пору кидає раз на цикл) — вовки ×1,3 цієї й наступної пори; на ознаку персонаж відповідає (id «oznaka_vovky»).
Кубик чесний: не підкручується, не перекидається. Що робити з лихом — вирішує персонаж (ключ «lykho» у файлі рішень).
Втрату (вівці, зерно, курка, сіно) правлять у mayno.json руками між фазами А і Б і пишуть в «inshe» файлу рішень.
"""
import json, pathlib, random, re, secrets, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FD = ROOT / "doslidzhennya" / "yadro" / "lykho-dani.json"
FY = ROOT / "doslidzhennya" / "yadro" / "yadro-dani.json"
FM = ROOT / "state" / "mayno.json"
FK = ROOT / "journal" / "kydky.md"
PORY = kalendar.PORY
MIS = kalendar.MIS
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def dani():
    return json.loads(FD.read_text(encoding="utf-8"))


def lykha():
    return {x["id"]: x for x in dani()["lykha"]}


def oznaky_dani():
    return {k: v for k, v in dani().get("oznaky", {}).items() if not k.startswith("_")}


def vsi():
    """Лиха й ознаки — усе, на що персонаж відповідає рішенням (ключ «lykho» у файлі рішень)."""
    o = lykha()
    for oz in oznaky_dani().values():
        o[oz["id"]] = oz
    return o


def load():
    return json.loads(FM.read_text(encoding="utf-8"))


def save(m):
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def arg(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def rik_pochatku(a):
    z = re.match(r"\s*(\d{3,4})", str(arg(a, "--rik") or ""))
    if not z:
        sys.exit("потрібно --rik N — рік, у якому пора починається (осінь 387, зима 387 або 387/88, весна 388)")
    return int(z.group(1))


def znak(pora_, n):
    return f"«{pora_}» {n}/{(n + 1) % 100:02d}" if pora_ == "зима" else f"«{pora_}» {n}"


def poriadok(pora_, n):
    """Порядковий номер пори (осінь N = 4N; зима N/N+1 = 4N+1; весна N+1 = 4N+2; літо N+1 = 4N+3)."""
    i = list(PORY).index(pora_)
    return (n - 1 if pora_ in ("весна", "літо") else n) * 4 + i


def rik_kalendarnyi(pora_, n):
    """Рік, у якому пора кінчається (для віку пса й року лагодження)."""
    return n + 1 if pora_ == "зима" else n


def rik_misiatsia(pora_, n, mis):
    """Календарний рік місяця пори (січ.–лют. зими — наступний рік)."""
    return n + 1 if pora_ == "зима" and mis in (1, 2) else n


def rik_tsyklu(pora_, n):
    """Рік аркуша (вересень N — серпень N+1 → N+1), до якого належить пора."""
    return n + 1 if pora_ in ("осінь", "зима") else n


def rozdil_arkusha(rik_ark, slovo):
    """Рядки розділу аркуша року rik_ark (journal/kydky.md), у назві якого є slovo; чинний — ПЕРШИЙ аркуш року."""
    if not FK.exists():
        return []
    t = FK.read_text(encoding="utf-8")
    blok = t.split(f"серпень {rik_ark} ════")
    if len(blok) < 2:
        return []
    o, tut = [], False
    for l in blok[1].splitlines():
        if l.startswith("════ АРКУШ РОКУ"):
            break
        if l.startswith("── "):
            if tut:
                break
            tut = slovo in l
        elif tut and l.strip():
            o.append(l.strip())
    return o


def susidy_vovky(m, pora_, n, seed=None):
    """Вовки в сусідньому дворі цього циклу (аркуш §10 «ТАК»): у яку пору — кидок раз на цикл, у selo.lykho.susidy."""
    oz = oznaky_dani().get("vovky")
    if not oz:
        return None
    tsykl = rik_tsyklu(pora_, n)
    selo = rozdil_arkusha(tsykl, "Село")
    if not any(any(w in l for w in oz["selo_slova"]) and l.endswith("ТАК") for l in selo):
        return None
    zap = zapys(m).setdefault("susidy", [])
    e = next((x for x in zap if x["tsykl"] == tsykl and x["lykho"] == "vovky"), None)
    if e:
        return e
    seed = seed if seed is not None else secrets.randbits(32)
    rng = random.Random(seed)
    vahy = lykha()["vovky"]["vahy"]
    pp, k, pid_ = list(PORY), rng.random() * sum(vahy.values()), 0.0
    pora_s = pp[-1]
    for q in pp:
        pid_ += vahy[q]
        if k < pid_:
            pora_s = q
            break
    n_s = tsykl - 1 if pora_s in ("осінь", "зима") else tsykl
    mis = PORY[pora_s][int(rng.random() * 3)]
    e = {"tsykl": tsykl, "lykho": "vovky", "pora": znak(pora_s, n_s), "por": poriadok(pora_s, n_s), "mis": mis, "seed": seed,
         "zvidky": f"аркуш {tsykl} §10 «вовки взяли худобу в сусідньому дворі: ТАК»"}
    zap.append(e)
    print(f"Вовки в сусідньому дворі (аркуш {tsykl} §10) — коли: {e['pora']}, {MIS[mis]} (кидок пори за вагами вовків; seed {seed})")
    return e


def oznaky_pory(m, pora_, n, rng, seed=None):
    """[(текст, місяць)] — ознаки вовків цієї пори з аркуша (природа) і з двору сусіда."""
    oz = oznaky_dani().get("vovky")
    if not oz:
        return []
    o = []
    for l in rozdil_arkusha(rik_tsyklu(pora_, n), "Природа"):
        if l.startswith(f"{pora_}: ") and any(w in l for w in oz["pryroda_slova"]):
            o.append((f"природа пори: «{l[len(pora_) + 2:]}» (аркуш §4)", PORY[pora_][int(rng.random() * 3)]))
    s = susidy_vovky(m, pora_, n, seed)
    if s and s["por"] == poriadok(pora_, n):
        o.append((f"вовки взяли худобу в сусідньому дворі ({MIS[s['mis']]}; {s['zvidky']})", s["mis"]))
    return o


def zapys(m):
    return m["selo"].setdefault("lykho", {
        "_pro": "Лихо двору по порах (tools/lykho.py; дані — doslidzhennya/yadro/lykho-dani.json): кидок раз на пору, "
                "що випало, і що вирішив персонаж; zakhysty — тимчасові множники: захисти з рішень (облава, сторож) "
                "і ознаки (×1,3 цієї й наступної пори); susidy — коли вовки взяли худобу в сусіда (кидок пори раз на цикл).",
        "pory": [], "zakhysty": []})


def lykho_pory(m, zn):
    return next((x for x in m["selo"].get("lykho", {}).get("pory", []) if x["pora"] == zn), None)


def _chyslo(s):
    z = re.search(r"\d+(?:[.,]\d+)?", str(s))
    return float(z.group().replace(",", ".")) if z else 0.0


# ── захисти двору (зі стану, без кубиків) ──
def psy(m, rik):
    """[(id, вік)] — живі пси від року."""
    o = []
    for h in m["selo"].get("stado", {}).get("holovy", []):
        if h.get("vyd") != "собака" or h.get("vybuv"):
            continue
        nar = int(_chyslo(h.get("nar"))) if h.get("nar") else None
        v = kalendar.vik(nar, None, rik) if nar else None
        if v is not None and v >= 1:
            o.append((h.get("imia"), v))
    return o


def stan_zahorody(m, rik):
    z = m.get("rozbudova", {}).get("budivli", {}).get("zahoroda", {})
    st, sr = z.get("stan"), z.get("stan_rik")
    if st == "погана":
        return "погана", f"погана (з {sr})" if sr else "погана"
    if st == "справна" and isinstance(sr, int) and rik - sr < dani()["zakhysty"]["zahoroda"]["spravna_rokiv"]:
        return "справна", f"справна (лагодили {sr})"
    return "звичайна", "звичайна (лагодження не записане або давнє)"


def stan_yam(m):
    y = json.loads(FY.read_text(encoding="utf-8"))
    porih = next(g["porih"] for g in y["znos"]["hrupy"] if g["id"] == "pich")
    r = next((g for g in m.get("znos", {}).get("hrupy", []) if g[0] == "pich"), None)
    bal = _chyslo(r[1]) if r else None
    if bal is None:
        return None, "бал «піч» невідомий"
    return bal > porih, f"бал «піч і ями» {bal:g}, поріг {porih}"


def aktyvni_zakhysty(m, lid, por):
    return [z for z in m["selo"].get("lykho", {}).get("zakhysty", [])
            if z["lykho"] == lid and z["vid"] <= por < z["vid"] + z["por"]]


def mnozhnyky(m, lid, pora_, n, pohoda, sino_brak):
    """[(множник, чому)] для лиха lid цієї пори."""
    d = dani()
    zk = d["zakhysty"]
    x = lykha()[lid]
    rik = rik_kalendarnyi(pora_, n)
    o = []
    for z in x.get("zakhysty", []):
        if z == "pes":
            klyuch = "mnozhnyk_vovky" if lid == "vovky" else "mnozhnyk_zlodii"
            pp = psy(m, rik)
            for imia, v in pp:
                mn = zk["pes"]["mnozhnyk_staryi"] if v >= zk["pes"]["staryi_vik"] else zk["pes"][klyuch]
                o.append((mn, "пес" + (f" {imia}" if imia else "") + f", {v} р." + (" — старий" if v >= zk["pes"]["staryi_vik"] else "")))
            if not pp:
                o.append((1.0, "пса нема"))
        elif z == "zahoroda":
            st, opys_ = stan_zahorody(m, rik)
            mn = {"справна": zk["zahoroda"]["spravna"], "погана": zk["zahoroda"]["pohana"]}.get(st, 1.0)
            o.append((mn, f"загорода {opys_}"))
        elif z == "yamy_dohlianuti":
            dohl, opys_ = stan_yam(m)
            if dohl is not None:
                o.append((zk["yamy_dohlianuti"]["dohlianuta" if dohl else "zanedbana"],
                          ("ями доглянуті" if dohl else "ями занедбані") + f": {opys_}"))
        elif z == "sino" and sino_brak:
            o.append((zk["sino"]["brak"], "сіна менше за потребу (тиск рушія)"))
    for vz, mn in x.get("pohoda", {}).get(pora_, {}).items():
        if pohoda and vz in pohoda:
            o.append((mn, f"погода «{pohoda}»"))
    for z in aktyvni_zakhysty(m, lid, poriadok(pora_, n)):
        o.append((z["mnozhnyk"], f"{z['chomu']} (з {z['vid_znak']})"))
    return o


def shans(m, lid, pora_, n, pohoda, sino_brak):
    x = lykha()[lid]
    w = x["vahy"].get(pora_, 0)
    baza = 1 - (1 - x["richnyi"]) ** w if w else 0.0
    mn = mnozhnyky(m, lid, pora_, n, pohoda, sino_brak)
    s = baza
    for k, _ in mn:
        s *= k
    return baza, min(s, dani()["stelia"]), mn


# ── втрата ──
def holovy_dvoru(m):
    return {r[0]: int(_chyslo(r[1])) for r in m["selo"].get("hudoba", []) if isinstance(r, list) and len(r) >= 2}


def vtrata(m, x, pora_, rng):
    """(текст, dict-правка) — що забрало лихо. Правку в mayno.json робить сесія руками."""
    v = x["vtrata"]
    hol = holovy_dvoru(m)
    if v["typ"] == "holovy":
        if v.get("vyd_vahy"):
            vy = [(k, c) for k, c in hol.items() if k in ("корови", "воли", "молодняк ВРХ", "вівці") and c > 0]
            if not vy:
                return "худоби нема — обійшлося", {}
            suma = sum(c for _, c in vy)
            k, pid_ = rng.random(), 0.0
            vyd = vy[-1][0]
            for nz, c in vy:
                pid_ += c / suma
                if k < pid_:
                    vyd = nz
                    break
        else:
            vyd = next((nz for nz in v["vyd_poriadok"] if hol.get(nz, 0) > 0), None)
            if not vyd:
                return "нема кого взяти — обійшлося страхом", {}
        n_ = min(rng.randint(v["vid"], v["do"]), hol.get(vyd, 0))
        return f"{vyd}: −{n_}", {"holovy": vyd, "skilky": n_}
    if v["typ"] == "zerno":
        q = round(v["vid"] + rng.random() * (v["do"] - v["vid"]), 1)
        return f"зерно: −{q:g} міри".replace(".", ","), {"zerno": q}
    if v["typ"] == "vybir":
        vv = [q for q in v["varianty"] if pora_ in q.get("pory", list(PORY))]
        suma = sum(q["vaha"] for q in vv)
        k, pid_ = rng.random(), 0.0
        q = vv[-1]
        for c in vv:
            pid_ += c["vaha"] / suma
            if k < pid_:
                q = c
                break
        pr = {k_: q[k_] for k_ in ("zerno", "holovy", "sino_chastka", "nedokryto", "znos_do_porohu") if k_ in q}
        if "holovy" in pr:
            if hol.get(pr["holovy"], 0) <= 0:
                return f"{q['shcho']} — але {pr['holovy']} нема, обійшлося", {}
            pr["skilky"] = 1
        return q["shcho"], pr
    return "?", {}


# ── команди ──
def kydok(a):
    import kydky_log
    if not a or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_pochatku(a)
    pohoda = (arg(a, "--pohoda") or "").strip()
    if not pohoda:
        sys.exit("--pohoda порожня: погода пори з аркуша року (tools/pora.py дає її сама)")
    sino_brak = "--sino-brak" in a
    zn = znak(pora_, n)
    m = load()
    bulo = lykho_pory(m, zn)
    if bulo:
        print(f"Лихо пори {zn} уже кинуто — повтор був би перекиданням. Нічого не змінено.")
        print(opys(bulo))
        return 1
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    zap = {"pora": zn, "por": poriadok(pora_, n), "seed": seed, "pohoda": pohoda, "sino_brak": sino_brak, "vypalo": []}
    t = kydky_log.start()
    try:
        print(f"Лихо пори — {zn}; seed {seed} (tools/lykho.py; шанси — lykho-dani.json, позначки ДЖЕРЕЛО/МОДЕЛЬ там)")
        rng_oz = random.Random(seed ^ 0x5A17)  # ознаки — окремий потік, щоб не зсувати кидки лиха
        oznaky = oznaky_pory(m, pora_, n, rng_oz, seed ^ 0xB0)
        oz = oznaky_dani().get("vovky")
        if oznaky:
            por = poriadok(pora_, n)
            mis_oz = min((q for _, q in oznaky), key=PORY[pora_].index)
            tx = "; ".join(t for t, _ in oznaky)
            zapys(m)["zakhysty"].append({"lykho": oz["lykho"], "mnozhnyk": oz["mnozhnyk"], "vid": por, "por": oz["por"],
                                         "vid_znak": zn, "chomu": "ознака: " + tx})
            print(f"Ознака вовків ({MIS[mis_oz]}): {tx} → вовки ×{oz['mnozhnyk']:g} цієї й наступної пори")
            print("    Що робити наперед — вирішує персонаж (ключ «lykho», id «oznaka_vovky»):")
            for v in oz["vybory"]:
                print(f"      · {v['id']}: {v['nazva']} — {v['naslidok']}")
            zap["vypalo"].append({"id": oz["id"], "nazva": oz["nazva"], "oznaka": True, "mis": mis_oz,
                                  "vtrata": "ознака: " + tx, "pravka": {}})
        for lid, x in lykha().items():
            baza, sh, mn = shans(m, lid, pora_, n, pohoda, sino_brak)
            k = rng.random()
            mn_t = "; ".join(f"×{q:g} {c}" for q, c in mn if q != 1) or "без множників"
            if not baza:
                print(f"- {x['nazva']}: цієї пори не буває")
                continue
            ye = k < sh
            print(f"- {x['nazva']}: база {baza:.1%} → {sh:.1%} ({mn_t}); кидок {k:.3f} → " + ("ТАК" if ye else "ні"))
            if not ye:
                continue
            mis = PORY[pora_][int(rng.random() * 3)]
            tx, pr = vtrata(m, x, pora_, rng)
            print(f"    {MIS[mis]}: {tx}")
            if lid == "vovky" and oz and not oznaky:
                k2 = rng_oz.random()
                if k2 < oz["pered_napadom"]:
                    print(f"    Перед нападом (для глави, рішення не треба; кидок {k2:.3f} < {oz['pered_napadom']}): "
                          + oz["pered_napadom_teksty"][int(rng_oz.random() * len(oz["pered_napadom_teksty"]))])
            print("    Що робити — вирішує персонаж (ключ «lykho» у файлі рішень):")
            for v in x["vybory"]:
                dod = f" [шанс {v['shans']:.0%}: так — {v['uspikh']}; ні — {v['nevdacha']}]" if v.get("shans") else f" — {v['naslidok']}"
                print(f"      · {v['id']}: {v['nazva']}{dod}")
            e = {"id": lid, "nazva": x["nazva"], "mis": mis, "vtrata": tx, "pravka": pr, "shans": round(sh, 4), "kydok": round(k, 3)}
            bud = m.get("rozbudova", {}).get("budivli", {})
            if pr.get("nedokryto") in bud:
                b = pr.pop("nedokryto")
                bud[b]["nedokryto"] = f"дах згорів ({MIS[mis]} {rik_misiatsia(pora_, n, mis)}) [кидок, tools/lykho.py]"
                print(f"    {bud[b]['nazva']}: недокрито — будова povitka_dokryty.")
            if pr.get("znos_do_porohu"):
                g = pr.pop("znos_do_porohu")
                y = json.loads(FY.read_text(encoding="utf-8"))
                porih = next(q["porih"] for q in y["znos"]["hrupy"] if q["id"] == g)
                r_ = next(q for q in m["znos"]["hrupy"] if q[0] == g)
                if _chyslo(r_[1]) > porih:
                    print(f"    Знос «{next(q['nazva'] for q in y['znos']['hrupy'] if q['id'] == g)}»: {r_[1]} → {porih} (поріг) — потрібна латка (будова dakh_latka).")
                    r_[1] = str(porih)
                    r_[2] = f"пожежа {MIS[mis]} {rik_misiatsia(pora_, n, mis)}: смуга даху згоріла → до порогу [кидок, tools/lykho.py]; " + r_[2]
            if lid == "vovky" and bud.get("zahoroda") is not None:
                z = bud["zahoroda"]
                z["stan"], z["stan_rik"] = "погана", rik_misiatsia(pora_, n, mis)
                z["stan_pro"] = f"вовки підкопали чи проломили ({MIS[mis]} {z['stan_rik']}) [кидок, tools/lykho.py]"
                print("    Загорода після нападу — «погана» (вовки ×1,3), поки не полагодять (будова zahoroda_lad).")
            zap["vypalo"].append(e)
        if not zap["vypalo"]:
            print("Лиха цієї пори нема.")
        elif any(q["pravka"] for q in zap["vypalo"]):
            print("Втрату правити в state/mayno.json руками (вівці, зерно, птиця, сіно) і записати в «inshe» файлу рішень з \"lykho\": id.")
        zapys(m)["pory"].append(zap)
        save(m)
        print("Записано в state/mayno.json → selo.lykho.")
    finally:
        kydky_log.finish(t)
    return 0


def rishennia(a):
    import kydky_log
    if len(a) < 3 or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_pochatku(a)
    poz = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and not a[i - 1].startswith("--")]
    if len(poz) < 2:
        sys.exit("потрібно <id лиха> <id вибору>")
    lid, vid = poz[0], poz[1]
    mis, chomu = arg(a, "--mis"), (arg(a, "--chomu") or "").strip()
    zn = znak(pora_, n)
    m = load()
    e = lykho_pory(m, zn)
    if not e:
        sys.exit(f"лиха пори {zn} ще не кидали — спершу tools/pora.py kydky")
    ly = next((q for q in e["vypalo"] if q["id"] == lid), None)
    if not ly:
        sys.exit(f"лиха «{lid}» цієї пори не випало (випало: {', '.join(q['id'] for q in e['vypalo']) or 'нічого'})")
    if ly.get("rishennia"):
        print(f"✓ рішення про «{ly['nazva']}» {zn} уже записано — не повторюю: {ly['rishennia']['vybir']}")
        return 0
    x = vsi()[lid]
    v = next((q for q in x["vybory"] if q["id"] == vid), None)
    if not v:
        sys.exit(f"вибору «{vid}» нема (є: {', '.join(q['id'] for q in x['vybory'])})")
    if v.get("treba_psa") and not psy(m, rik_kalendarnyi(pora_, n)):
        sys.exit(f"«{vid}»: пса від року в дворі нема (selo.stado) — вибери інше")
    if not (mis and mis.isdigit() and int(mis) in PORY[pora_]):
        sys.exit(f"--mis — місяць пори числом ({PORY[pora_]})")
    if PORY[pora_].index(int(mis)) < PORY[pora_].index(ly["mis"]):
        sys.exit(f"--mis {mis}: лихо сталося в {MIS[ly['mis']]} — рішення не раніше")
    if not chomu:
        sys.exit("--chomu порожнє: чому так — з характеру й становища")
    r = {"vybir": vid, "nazva": v["nazva"], "mis": int(mis), "chomu": chomu}
    zakhyst = v.get("zakhyst")
    if v.get("shans"):
        seed = int(arg(a, "--seed") or secrets.randbits(32))
        k = random.Random(seed).random()
        vyjshlo = k < v["shans"]
        t = kydky_log.start()
        try:
            print(f"Відповідь на лихо — {zn}; {lid}: {vid}; seed {seed} (tools/lykho.py; шанс — lykho-dani.json, МОДЕЛЬ)")
            print(f"{v['nazva']}: шанс {v['shans']:.0%}")
            print(f"Кидок {k:.3f} → " + (f"ВИЙШЛО — {v['uspikh']}" if vyjshlo else f"не вийшло — {v['nevdacha']}"))
        finally:
            kydky_log.finish(t)
        r.update(shans=v["shans"], kydok=round(k, 3), seed=seed, vyjshlo=vyjshlo, naslidok=v["uspikh"] if vyjshlo else v["nevdacha"])
        if not vyjshlo:
            zakhyst = None
    else:
        r["naslidok"] = v["naslidok"]
    if zakhyst:
        por = e["por"] + 1  # діє з наступної пори
        zapys(m)["zakhysty"].append({"lykho": zakhyst["lykho"], "mnozhnyk": zakhyst["mnozhnyk"], "vid": por, "por": zakhyst["por"],
                                     "vid_znak": zn + " → наступна пора", "chomu": v["nazva"]})
        r["zakhyst"] = f"{zakhyst['lykho']} ×{zakhyst['mnozhnyk']:g} на {zakhyst['por']} пор."
    if v.get("budova"):
        print(f"!!! «{vid}» робиться будовою: ключ «budova» у файлі рішень, id {v['budova']} (тут лише запис вибору)")
        r["budova"] = v["budova"]
    ly["rishennia"] = r
    save(m)
    print(f"Записано: {zn} — {ly['nazva']} → {v['nazva']} ({MIS[int(mis)]}) — {chomu}. Наслідок: {r['naslidok']}"
          + (f"; захист {r['zakhyst']}" if r.get("zakhyst") else ""))
    return 0


def opys(e):
    if not e.get("vypalo"):
        return f"- {e['pora']}: лиха нема"
    o = []
    for q in e["vypalo"]:
        s = (f"- {e['pora']}: {q['nazva']} ({MIS[q['mis']]}) — {q['vtrata']}" if q.get("oznaka") else
             f"- {e['pora']}: {q['nazva']} ({MIS[q['mis']]}; кидок {q['kydok']} < {q['shans']}) — {q['vtrata']}")
        r = q.get("rishennia")
        s += (f"\n    рішення: {r['nazva']} ({MIS[r['mis']]}) — {r['chomu']}; " + r["naslidok"]) if r else "\n    рішення: ще нема"
        o.append(s)
    return "\n".join(o)


def pokaz_shansy(a):
    if not a or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_pochatku(a)
    m = load()
    pohoda = arg(a, "--pohoda") or ""
    print(f"Шанси лиха: {znak(pora_, n)}" + (f", погода «{pohoda}»" if pohoda else ""))
    for lid, x in lykha().items():
        baza, sh, mn = shans(m, lid, pora_, n, pohoda, "--sino-brak" in a)
        print(f"- {x['nazva']}: база {baza:.1%} → {sh:.1%}; " + ("; ".join(f"×{q:g} {c}" for q, c in mn) or "без множників"))
    return 0


def stan():
    m = load()
    pp = m["selo"].get("lykho", {}).get("pory", [])
    print("Лихо двору:" if pp else "Лиха ще не кидали.")
    for e in pp:
        print(opys(e))
    for x in m["selo"].get("lykho", {}).get("susidy", []):
        print(f"- вовки в сусідньому дворі, цикл {x['tsykl']}: {x['pora']}, {MIS[x['mis']]} ({x['zvidky']})")
    zz = m["selo"].get("lykho", {}).get("zakhysty", [])
    if zz:
        print("Тимчасові захисти й ознаки:")
        for z in zz:
            print(f"- {z['lykho']} ×{z['mnozhnyk']:g}, пор {z['vid']}…{z['vid'] + z['por'] - 1}: {z['chomu']} ({z['vid_znak']})")
    return 0


def ryadok_kydka(zn):
    if not FK.exists():
        return None
    for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1):
        if l.startswith(f"Лихо пори — {zn};"):
            return i
    return None


def ryadky_vidpovidei(zn):
    if not FK.exists():
        return []
    return [(l.split(";")[1].strip(), i) for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1)
            if l.startswith(f"Відповідь на лихо — {zn};")]


def perevir(m=None):
    """Помилки в selo.lykho (для tools/pora.py)."""
    m = m or load()
    pom = []
    ids = vsi()
    zapysani = m.get("znos", {}).get("zapysani_pory", [])
    for e in m["selo"].get("lykho", {}).get("pory", []):
        for q in e.get("vypalo", []):
            if q["id"] not in ids:
                pom.append(f"{e['pora']}: лиха «{q['id']}» нема в lykho-dani.json")
                continue
            r = q.get("rishennia")
            if not r and e["pora"] in zapysani:
                pom.append(f"{e['pora']}: пору записано, а що зробили з {'ознакою' if q.get('oznaka') else 'лихом'} «{q['nazva']}» — ні (ключ «lykho» у файлі рішень)")
            if r and (r.get("vybir") not in {v["id"] for v in ids[q["id"]]["vybory"]} or not str(r.get("chomu", "")).strip()):
                pom.append(f"{e['pora']}: рішення про «{q['nazva']}» без відомого вибору чи причини")
    z = m.get("rozbudova", {}).get("budivli", {}).get("zahoroda", {})
    if z.get("stan") not in (None, "справна", "погана"):
        pom.append(f"rozbudova.budivli.zahoroda.stan «{z.get('stan')}» — лише «справна», «погана» або нема")
    return pom


def main(a):
    if not a:
        print(__doc__)
        return 2
    k = {"kydok": kydok, "rishennia": rishennia, "shansy": pokaz_shansy}.get(a[0])
    if k:
        return k(a[1:])
    if a[0] == "stan":
        return stan()
    if a[0] == "perevir":
        p = perevir()
        print("\n".join(p) if p else "Лихо двору — гаразд")
        return 1 if p else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
