#!/usr/bin/env python3
"""СЕЛО ПЕРЕД ЗОВНІШНЬОЮ СИЛОЮ (Ден, 16.12.2026: «симуляція повинна жити»; розбір — doslidzhennya/zhyvi-mekhaniky.md §5;
дані — doslidzhennya/yadro/hromada-dani.json; напрям — «Страсті св. Сави» 372 р.: громада боронить своїх, але не того,
хто ставить усе село під удар).

Тиск тла з аркуша року (§6 «Історія»: «данина гунам … ТАК», «беруть юнаків у похід: ТАК», «грабіж перехожим загоном: ТАК»,
«утікачі просяться в село: ТАК») стає подією села: кидок раз на цикл — у яку пору й місяць, чи зачепить Гайнин двір,
скільки візьмуть. У ту пору персонаж вирішує поставу (ключ «hromada» у файлі рішень); постава з кидком перевіряє,
чи громада прикриє (довіра з stosunky.json, борги громаді, відкритий виклик). Наслідки — втрата в коморі чи худобі
(руками в mayno.json і в «inshe» з "hromada": id), довіра ±1 у stosunky.json (кидком), борг громаді, вигнання за село
на 1–2 пори (лише після відкритого виклику), хто пішов у похід і чи вернеться.

  python3 tools/hromada.py kydok <пора> --rik N [--seed S]      — крок 8 tools/pora.py kydky
  python3 tools/hromada.py rishennia <пора> --rik N <подія> <постава> --mis M --chomu "…" [--seed S]  — фаза Б (pora.py)
  python3 tools/hromada.py stan | perevir
Стан — state/mayno.json → selo.hromada. Кидки — journal/kydky.md, не перекидаються.
"""
import json, pathlib, random, re, secrets, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import kalendar  # noqa: E402

FD = ROOT / "doslidzhennya" / "yadro" / "hromada-dani.json"
FM = ROOT / "state" / "mayno.json"
FS = ROOT / "state" / "stosunky.json"
FK = ROOT / "journal" / "kydky.md"
PORY = kalendar.PORY
MIS = kalendar.MIS
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def dani():
    return json.loads(FD.read_text(encoding="utf-8"))


def podii_dani():
    return {x["id"]: x for x in dani()["podii"]}


def load():
    return json.loads(FM.read_text(encoding="utf-8"))


def save(m):
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def zapys(m):
    return m["selo"].setdefault("hromada", {
        "_pro": "Село перед зовнішньою силою (tools/hromada.py): podii — події циклу з аркуша (пора, місяць, чи зачепило "
                "двір, частка, рішення й вихід); borhy — що двір винен громаді за прикриття (viddano — коли віддали); "
                "vyhnannia — коли двір жив за селом; pokhid — хто пішов у похід і чи вернеться.",
        "tsykly": [], "kydky": [], "podii": [], "borhy": [], "vyhnannia": [], "pokhid": []})


def znak(pora_, n):
    return f"«{pora_}» {n}/{(n + 1) % 100:02d}" if pora_ == "зима" else f"«{pora_}» {n}"


def poriadok(pora_, n):
    return (n - 1 if pora_ in ("весна", "літо") else n) * 4 + list(PORY).index(pora_)


def z_poriadku(por):
    pora_ = list(PORY)[por % 4]
    n = por // 4 + (1 if pora_ in ("весна", "літо") else 0)
    return pora_, n


def rik_tsyklu(pora_, n):
    return n + 1 if pora_ in ("осінь", "зима") else n


def rik_misiatsia(pora_, n, mis):
    return n + 1 if pora_ == "зима" and mis in (1, 2) else n


def arg(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def rik_arg(a):
    z = re.match(r"\s*(\d{3,4})", str(arg(a, "--rik") or ""))
    if not z:
        sys.exit("потрібно --rik N — рік, у якому пора починається")
    return int(z.group(1))


def hromada_st():
    return json.loads(FS.read_text(encoding="utf-8")) if FS.exists() else {"hromada": []}


def zhyva_hromada(s):
    return [h for h in s.get("hromada", []) if not re.search(r"пішл|помер|†", h["hto"])]


def tsyfry(h):
    return [int(x) for x in re.findall(r"\d", str(h.get("dovira", "")))]


def dovira_serednia():
    vs = [sum(t) / len(t) for t in (tsyfry(h) for h in zhyva_hromada(hromada_st())) if t]
    return round(sum(vs) / len(vs), 2) if vs else 1.0


def borhy_vidkryti(m):
    return [b for b in m["selo"].get("hromada", {}).get("borhy", []) if not b.get("viddano")]


def shans_prykryie(m, vidkryto):
    p = dani()["prykryie"]
    dv = dovira_serednia()
    nb = len(borhy_vidkryti(m))
    s = p["bazova"] + p["na_dovira"] * dv - min(p["minus_za_borh_maks"], p["minus_za_borh"] * nb) + (p["vidkryto"] if vidkryto else 0)
    s = max(0.05, min(0.95, s))
    return s, f"{p['bazova']:g} + {p['na_dovira']:g}×довіра {dv:g} − борги {nb}" + (f" − відкрито {-p['vidkryto']:g}" if vidkryto else "") + f" = {s:.0%}"


def podii_pory(m, zn):
    return [e for e in m["selo"].get("hromada", {}).get("podii", []) if e["pora"] == zn]


def ryadok_kydka(zn):
    if not FK.exists():
        return None
    for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1):
        if l.startswith(f"Громада — {zn};"):
            return i
    return None


def ryadky_rishen(zn):
    if not FK.exists():
        return []
    return [(l.split(";")[1].split(":")[0].strip(), i) for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1)
            if l.startswith(f"Громада, рішення — {zn};")]


def kydok_pory(m, zn):
    return zn in m["selo"].get("hromada", {}).get("kydky", [])


def kandydaty_pokhodu(m, pd, tsykl_tlo, rik):
    """Хто з Гайниного двору (selo.yidtsi) підпадає під похід: вік і «hto» з lyudy.json; стать за іменем не вгадуємо."""
    import maistry
    k = pd["khto"]
    vik = k["vik"] if any(w in tsykl_tlo for w in k["slova"]) else k["inakshe_vik"]
    o = []
    for imya in m["selo"].get("yidtsi", []):
        p = maistry.lyudyna(imya)
        if not p or p.get("pom"):
            continue
        v = kalendar.vik(p.get("nar"), p.get("mis", 1), rik)
        if v is not None and vik[0] <= v <= vik[1] and any(str(p.get("hto", "")).startswith(w) for w in k["hto_pochynaietsia"]):
            o.append(imya)
    return o, vik


def chastka_kydok(rng, varianty):
    v = rng.choice(varianty)
    if "zerno" in v:
        a, b = v["zerno"]
        return {"zerno": round(rng.uniform(a, b), 1)}
    return dict(v)


def opys_chastky(c):
    if not c:
        return "нічого"
    if "zerno" in c:
        return f"{c['zerno']:g} " + ("міра" if c["zerno"] == 1 else "міри") + " зерна"
    return f"{c.get('skilky', 1)} {c['holovy']}"


def rozkydaty_tsykl(m, z, rng, pora_, n):
    """Раз на цикл: які події тла аркуша «ТАК» — у яку пору (не раніше цієї), місяць, чи зачепить двір, частка."""
    import lykho
    tsykl = rik_tsyklu(pora_, n)
    if tsykl in z["tsykly"]:
        return
    z["tsykly"].append(tsykl)
    tlo = lykho.rozdil_arkusha(tsykl, "Історія")
    if not tlo:
        print(f"Аркуша {tsykl} (розділ «Історія») нема — подій села цього циклу не кидаю")
        return
    por0 = poriadok(pora_, n)
    pochatok = poriadok("осінь", tsykl - 1)
    print(f"Тиск тла аркуша {tsykl} (§6) → події села цього циклу (кидок раз):")
    for pd in dani()["podii"]:
        ryadky = [l for l in tlo if any(w in l for w in pd["slova"])]
        if not any(l.endswith("ТАК") for l in ryadky):
            continue
        pory = {p_: w for p_, w in pd["pory"].items() if pochatok + list(PORY).index(p_) >= por0}
        if not pory:
            print(f"- {pd['nazva']}: ТАК, але його пори цього циклу вже минули — не кидаю")
            continue
        p_ = rng.choices(list(pory), weights=list(pory.values()))[0]
        por = pochatok + list(PORY).index(p_)
        pp, nn = z_poriadku(por)
        mis = rng.choice(pd["misiatsi"] or PORY[pp])
        e = {"id": f"h{por}-{pd['id']}", "podiia": pd["id"], "tsykl": tsykl, "pora": znak(pp, nn), "por": por, "mis": mis}
        if pd["id"] == "pokhid":
            kd_, vik = kandydaty_pokhodu(m, pd, " ".join(ryadky), rik_misiatsia(pp, nn, mis))
            e["kandydaty"] = kd_
            kn = rng.random()
            e["nas"] = bool(kd_) and kn < pd["nas"]
            e["khto"] = rng.choice(kd_) if e["nas"] else None
            nas_t = (f"з Гайниного двору вибрали: {e['khto']} (кидок {kn:.3f} < {pd['nas']})" if e["nas"]
                     else f"у дворі нікого {vik[0]}–{vik[1]} років — беруть із сусідів" if not kd_
                     else f"на Гайнин двір не впало (кидок {kn:.3f}) — беруть із сусідів")
        else:
            kn = rng.random()
            e["nas"] = kn < pd["nas"]
            nas_t = ("зачепить і Гайнин двір" if e["nas"] else "Гайнин двір не зачепить — лише сусідів") + (f" (кидок {kn:.3f}, шанс {pd['nas']:.0%})" if 0 < pd["nas"] < 1 else "")
        e["chastka"] = chastka_kydok(rng, pd["chastka"]) if e["nas"] and pd.get("chastka") else None
        z["podii"].append(e)
        print(f"- {pd['nazva']}: {e['pora']}, {MIS[mis]} — {nas_t}" + (f"; частка двору — {opys_chastky(e['chastka'])}" if e["chastka"] else ""))


def postavy(pd, e):
    return [v for v in pd["postavy"] if not v.get("lyshe") or (v["lyshe"] == "nas") == bool(e["nas"])]


def kydok(a):
    if not a or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_arg(a)
    zn, por = znak(pora_, n), poriadok(pora_, n)
    m = load()
    z = zapys(m)
    if zn in z["kydky"]:
        print(f"Громаду {zn} уже кинуто (journal/kydky.md:{ryadok_kydka(zn)}) — не перекидаю.")
        return 0
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    import kydky_log
    t = kydky_log.start()
    try:
        print(f"Громада — {zn}; seed {seed} (tools/hromada.py)")
        rozkydaty_tsykl(m, z, rng, pora_, n)
        # вигнання й похід, що тягнуться з минулих пір
        for v in z["vyhnannia"]:
            if v["vid_por"] <= por < v["do_por"]:
                print(f"ДВІР ЗА СЕЛОМ: вигнали {v['pora']} — живе за селом до {znak(*z_poriadku(v['do_por']))} (пускають назад тоді)")
            elif v["do_por"] == por:
                print(f"ВЕРТАЮТЬ У СЕЛО цієї пори (вигнали {v['pora']}): громада пускає назад — у главі як")
        for x in z["pokhid"]:
            if x["do_por"] == por:
                print(f"ПОХІД: {x['khto']} — " + ("ВЕРТАЄТЬСЯ цієї пори (місяць — у главі, рішення не треба)" if x["povernetsia"]
                      else "НЕ ВЕРТАЄТЬСЯ: загинув чи зник у поході — записати смерть (tools/zdorovya.py smert, причина «похід») цієї пори"))
            elif x["vid_por"] < por < x["do_por"]:
                print(f"ПОХІД: {x['khto']} ще в поході (з {x['pora']}) — двір без нього")
        ee = podii_pory(m, zn)
        pdd = podii_dani()
        if not ee:
            print("Подій села від зовнішньої сили цієї пори нема.")
        for e in ee:
            pd = pdd[e["podiia"]]
            print(f"ПОДІЯ СЕЛА ({MIS[e['mis']]}): {pd['nazva']} — {pd['shcho']}; "
                  + ("зачіпає Гайнин двір" + (f" ({e['khto']})" if e.get("khto") else "") if e["nas"] else "Гайнин двір не зачіпає — постава щодо сусідів")
                  + (f"; частка двору — {opys_chastky(e['chastka'])}" if e.get("chastka") else ""))
            s, sf = shans_prykryie(m, False)
            print(f"  Постава — рішення персонажа (ключ «hromada»: {{podiia: \"{e['podiia']}\", postava, mis ≥ {e['mis']}, chomu}}); "
                  f"громада прикриє зараз ≈{sf}:")
            for v in postavy(pd, e):
                print(f"  · {v['id']}: {v['nazva']}" + (" [кидок: чи прикриє громада" + ("; ВІДКРИТИЙ ВИКЛИК — шанс нижчий, можуть вигнати" if v.get("vidkryto") else "") + "]" if v.get("kydok") else ""))
        z["kydky"].append(zn)
        save(m)
    finally:
        kydky_log.finish(t)
    return 0


def zsuv_stosunkiv(rng, znak_, chomu):
    """±1 довіри в одного з громади (кидок, хто) — прямо в stosunky.json. Повертає опис."""
    s = hromada_st()
    hh = [h for h in zhyva_hromada(s) if tsyfry(h)]
    if not hh:
        return None
    h = rng.choice(hh)
    chastyny = re.split(r"\s*·\s*", str(h["dovira"]))
    i = rng.randrange(len(chastyny))
    mm = re.search(r"\d", chastyny[i])
    stare = int(mm.group())
    nove = max(0, min(3, stare + znak_))
    if nove == stare:
        return f"{h['hto']}: довіра й так {stare} — не зсунулась"
    chastyny[i] = chastyny[i][:mm.start()] + str(nove) + chastyny[i][mm.end():]
    h["dovira"] = nove if isinstance(h["dovira"], int) else " · ".join(chastyny)
    FS.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return f"{h['hto']}: довіра {stare} → {nove} ({chomu}; рядок «ostannie» — дописати в главі)"


def rishennia(a):
    if len(a) < 3 or a[0] not in PORY:
        sys.exit(__doc__)
    pz = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    if len(pz) < 3:
        sys.exit(__doc__)
    pora_, n = pz[0], rik_arg(a)
    podiia, postava = pz[1], pz[2]
    zn, por = znak(pora_, n), poriadok(pora_, n)
    mis = int(arg(a, "--mis") or 0)
    chomu = str(arg(a, "--chomu") or "").strip()
    m = load()
    z = zapys(m)
    if zn not in z["kydky"]:
        sys.exit(f"пору {zn} ще не кидали — спершу tools/pora.py kydky")
    if zn in m.get("znos", {}).get("zapysani_pory", []):
        sys.exit(f"пору {zn} уже записано")
    e = next((x for x in podii_pory(m, zn) if x["podiia"] == podiia), None)
    if not e:
        sys.exit(f"події «{podiia}» цієї пори нема (tools/hromada.py stan)")
    if e.get("rishennia"):
        print(f"На «{podiia}» {zn} уже вирішено: {e['rishennia']['postava']} → {e['rishennia']['vyhid']} — не перекидаю.")
        return 0
    pd = podii_dani()[podiia]
    v = next((x for x in postavy(pd, e) if x["id"] == postava), None)
    if not v:
        sys.exit(f"постави «{postava}» тут нема; є: {', '.join(x['id'] for x in postavy(pd, e))}")
    if mis not in PORY[pora_] or PORY[pora_].index(mis) < PORY[pora_].index(e["mis"]):
        sys.exit(f"--mis — місяць пори не раніше події ({MIS[e['mis']]})")
    if not chomu:
        sys.exit("--chomu порожнє")
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    import kydky_log
    t = kydky_log.start()
    try:
        print(f"Громада, рішення — {zn}; {e['id']}: {pd['nazva']} → {postava} ({MIS[mis]}); seed {seed} (tools/hromada.py)")
        print(f"Чому: {chomu}")
        vyhid, tx = "без кидка", v["nazva"]
        r = {"postava": postava, "mis": mis, "chomu": chomu}
        mn = v.get("mnozhnyk", 0.0)
        if v.get("kydok"):
            s, sf = shans_prykryie(m, v.get("vidkryto"))
            kd = rng.random()
            vyhid = "uspikh" if kd < s else "nevdacha"
            tx = v[vyhid]
            mn = mn[vyhid] if isinstance(mn, dict) else mn
            print(f"Чи прикриє громада: {sf}; кидок {kd:.3f} → {'ТАК' if vyhid == 'uspikh' else 'НІ'}")
            r["kydok"] = round(kd, 3)
        print(f"→ {tx}")
        # втрата двору
        baza = v.get("chastka_zamist") or (v.get("chastka_pry_nevdachi") if vyhid == "nevdacha" else None) or e.get("chastka")
        if baza and "zerno" in baza and isinstance(baza["zerno"], list):
            baza = {"zerno": round(rng.uniform(*baza["zerno"]), 1)}
        pravka = None
        if baza and mn:
            pravka = {"zerno": round(baza["zerno"] * mn, 1)} if "zerno" in baza else {"holovy": baza["holovy"], "skilky": max(1, round(baza.get("skilky", 1) * mn))}
            print(f"ВТРАТА ДВОРУ: {opys_chastky(pravka)} — руками в mayno.json і в «inshe» з \"hromada\": \"{e['id']}\"")
        r["pravka"] = pravka
        # борг громаді
        if v.get("borh") and vyhid == "uspikh":
            z["borhy"].append({"za": f"{pd['nazva']} ({zn})", "komu": "громада загалом", "viddano": None})
            print("БОРГ: двір винен громаді (selo.hromada.borhy) — поки не віддав, громада прикриває неохочіше")
        # вигнання
        if v.get("vidkryto") and vyhid == "nevdacha":
            vy = dani()["vyhnannia"]
            sv = vy["bazova"] + vy["na_nedoviru"] * (1 - dovira_serednia() / 3)
            kv = rng.random()
            if kv < sv:
                kilk = rng.randint(*vy["por_do_povernennia"])
                z["vyhnannia"].append({"pora": zn, "mis": mis, "vid_por": por, "do_por": por + kilk})
                print(f"ВИГНАННЯ (шанс {sv:.0%}, кидок {kv:.3f}): двір живе за селом до {znak(*z_poriadku(por + kilk))} — потім пускають назад")
                r["vyhnannia"] = por + kilk
            else:
                print(f"Не вигнали (шанс {sv:.0%}, кидок {kv:.3f})")
        # похід
        if v.get("vziaty") or (v.get("vziaty_pry_nevdachi") and vyhid == "nevdacha"):
            pv = pd["povernennia"]
            kp = rng.random()
            kilk = rng.randint(*pv["por"])
            x = {"khto": e["khto"], "pora": zn, "vid_por": por, "do_por": por + kilk, "povernetsia": kp < pv["shans"]}
            z["pokhid"].append(x)
            print(f"ПОХІД: {e['khto']} іде з {MIS[mis]} {zn}; " + (f"вернеться {znak(*z_poriadku(por + kilk))}" if x["povernetsia"]
                  else f"не вернеться — у {znak(*z_poriadku(por + kilk))} записати смерть чи зникнення") + f" (кидок {kp:.3f}, шанс {pv['shans']:.0%}) — у главі не відкривати наперед")
        # стосунки
        st = dani()["stosunky"]
        zs = None
        if v.get("dovira_plius") or (vyhid == "uspikh" and v.get("kydok")):
            if rng.random() < st["plius_pry_prykrytti"]:
                zs = zsuv_stosunkiv(rng, +1, f"{pd['nazva']}: {postava}")
        elif vyhid == "nevdacha":
            if rng.random() < st["minus_pry_nevdachi"]:
                zs = zsuv_stosunkiv(rng, -1, f"{pd['nazva']}: {postava}")
        print("Стосунки: " + (zs or "без зсуву (кидок)"))
        r.update(vyhid=vyhid, tekst=tx, stosunky=zs)
        e["rishennia"] = r
        save(m)
    finally:
        kydky_log.finish(t)
    return 0


def opys(e):
    pd = podii_dani()[e["podiia"]]
    r = e.get("rishennia")
    return (f"- {e['pora']} {MIS[e['mis']]}: {pd['nazva']} — " + ("двір зачіпає" + (f" ({e['khto']})" if e.get("khto") else "") if e["nas"] else "лише сусідів")
            + (f"; частка {opys_chastky(e['chastka'])}" if e.get("chastka") else "")
            + (f" → {r['postava']}: {r['tekst']}" + (f"; втрата {opys_chastky(r['pravka'])}" if r.get("pravka") else "") if r else " → рішення ще нема"))


def pomylky_rishen(zn, d, m):
    """Для tools/pora.py: на кожну подію села цієї пори — одне рішення з правильною поставою й місяцем."""
    pom = []
    pdd = podii_dani()
    ee = podii_pory(m, zn)
    rr = d.get("hromada", [])
    for i, x in enumerate(rr):
        e = next((q for q in ee if q["podiia"] == x.get("podiia")), None)
        de = f"hromada[{i}]"
        if not e:
            pom.append(f"{de}: події «{x.get('podiia')}» цієї пори нема (є: {', '.join(q['podiia'] for q in ee) or 'жодної'})")
            continue
        ids = [v["id"] for v in postavy(pdd[e["podiia"]], e)]
        if x.get("postava") not in ids:
            pom.append(f"{de}: postava — одна з: {', '.join(ids)}")
        pora_ = zn.split("»")[0].strip("«")
        if not isinstance(x.get("mis"), int) or x["mis"] not in PORY[pora_] or PORY[pora_].index(x["mis"]) < PORY[pora_].index(e["mis"]):
            pom.append(f"{de}: mis — місяць пори не раніше події ({MIS[e['mis']]})")
        if not str(x.get("chomu", "")).strip():
            pom.append(f"{de}: chomu порожнє")
    for e in ee:
        if sum(1 for x in rr if x.get("podiia") == e["podiia"]) != 1:
            pom.append(f"hromada: подія «{pdd[e['podiia']]['nazva']}» ({MIS[e['mis']]}) — рівно одне рішення (постави: "
                       f"{', '.join(v['id'] for v in postavy(pdd[e['podiia']], e))})")
    return pom


def pravky(zn, d, poch, zaraz):
    """Втрати від рішень громади, яких нема в числах двору (проти початку фази А) чи в «inshe»."""
    o = []
    for e in podii_pory(load(), zn):
        pr = (e.get("rishennia") or {}).get("pravka")
        if not pr:
            continue
        zap = [x for x in d.get("inshe", []) if x.get("hromada") == e["id"]]
        if not zap:
            o.append(f"громада «{e['id']}»: втрата {opys_chastky(pr)} — нема запису в «inshe» з \"hromada\": \"{e['id']}\"")
            continue
        if any(str(x.get("bez_zminy", "")).strip() for x in zap) or "vydy" not in poch:
            continue
        if pr.get("holovy") and zaraz["vydy"].get(pr["holovy"], 0) > poch["vydy"].get(pr["holovy"], 0) - pr["skilky"]:
            o.append(f"громада «{e['id']}»: {pr['holovy']} на початку пори {poch['vydy'].get(pr['holovy'], 0):g}, зараз "
                     f"{zaraz['vydy'].get(pr['holovy'], 0):g} — треба −{pr['skilky']} у selo.hudoba")
        if pr.get("zerno") and zaraz["zerno"] > max(0, poch.get("zerno", 0) - pr["zerno"]) + 0.01:
            o.append(f"громада «{e['id']}»: зерно на початку пори {poch.get('zerno', 0):g}, зараз {zaraz['zerno']:g} — треба −{pr['zerno']:g} міри")
    return o


def komandy(p_, n, d):
    return [(x["podiia"], f"{MIS[x['mis']]}: громада — {x['podiia']} → {x['postava']} — {x['chomu']}",
             ["tools/hromada.py", "rishennia", p_, "--rik", str(n), x["podiia"], x["postava"], "--mis", str(x["mis"]), "--chomu", x["chomu"]])
            for x in sorted(d.get("hromada", []), key=lambda x: PORY[p_].index(x["mis"]) if x.get("mis") in PORY[p_] else 99)]


def stan():
    m = load()
    z = m["selo"].get("hromada")
    if not z:
        print("Громада: ще не кидали.")
        return 0
    print(f"Громада (довіра середня {dovira_serednia():g}; відкриті борги громаді: {len(borhy_vidkryti(m))}):")
    for e in z["podii"]:
        print(opys(e))
    for b in z["borhy"]:
        print(f"- борг: {b['za']} — " + (f"віддано {b['viddano']}" if b.get("viddano") else "не віддано"))
    for v in z["vyhnannia"]:
        print(f"- вигнання: {v['pora']} → назад {znak(*z_poriadku(v['do_por']))}")
    for x in z["pokhid"]:
        print(f"- похід: {x['khto']} з {x['pora']} → {znak(*z_poriadku(x['do_por']))}: " + ("вернеться" if x["povernetsia"] else "не вернеться"))
    return 0


def perevir():
    m = load()
    pom = []
    z = m["selo"].get("hromada")
    if z:
        zap = set(m.get("znos", {}).get("zapysani_pory", []))
        for e in z["podii"]:
            if e["pora"] in zap and not e.get("rishennia"):
                pom.append(f"{e['id']}: пору {e['pora']} записано, а рішення на подію «{e['podiia']}» нема")
            if e["podiia"] not in podii_dani():
                pom.append(f"{e['id']}: такої події нема в hromada-dani.json")
        for zn in z["kydky"]:
            if not ryadok_kydka(zn):
                pom.append(f"кидок громади {zn} не знайдено в journal/kydky.md")
    for h in hromada_st().get("hromada", []):
        if any(t > 3 for t in tsyfry(h)):
            pom.append(f"stosunky.json → hromada «{h['hto']}»: довіра понад 3")
    print("\n".join(pom) if pom else "громада: гаразд")
    return 1 if pom else 0


def main(a):
    if not a:
        sys.exit(__doc__)
    f = {"kydok": lambda: kydok(a[1:]), "rishennia": lambda: rishennia(a[1:]), "stan": stan, "perevir": perevir}.get(a[0])
    if not f:
        sys.exit(__doc__)
    return f()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
