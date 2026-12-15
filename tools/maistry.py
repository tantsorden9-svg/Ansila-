#!/usr/bin/env python3
"""МАЙСТЕР ЗА МЕЖЕЮ СЕЛА — свого коваля в селі нема (doslidzhennya/zhyvi-mekhaniky.md §3; дані —
doslidzhennya/yadro/maistry-dani.json; хто й де — state/mayno.json → selo.maistry; сама людина — state/lyudy.json
і здоров'я в state/zdorovya.json: старіє, хворіє, помирає кидком пори, як усі).

  python3 tools/maistry.py zamovyty <пора> --rik N <id майстра> <id роботи> --rich "<річ>" --mis M --chomu "…" [--seed S]
        — піти до майстра (між фазами А і Б пори, ДО файлу рішень): кидок раз — дорога (погода пори), чи живий,
          чи не хворіє, чи не зайнятий. «зроблено» — тоді в файлі рішень rechi lahodyty/nova з цим майстром у khto/zvidky
          і плата в «inshe» з "maister": id замовлення. Не вийшло — інший місяць цієї пори (новий кидок) або інший майстер.
  python3 tools/maistry.py zavesty <id майстра> --nar VID-DO [--rik R]
        — коли майстра ще не знають поіменно: ім'я й рік народження кидком (tools/imena.py), запис у lyudy.json,
          здоров'я — `zdorovya.py zavesty` (міцність кидком). Раз на майстра.
  python3 tools/maistry.py stan        — майстри, де, чи живі, замовлення
  python3 tools/maistry.py perevir     — помилки в selo.maistry

Кубики чесні: що випало — не перекидається; той самий майстер у той самий місяць пори — лише раз.
"""
import json, pathlib, random, re, secrets, subprocess, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import kalendar  # noqa: E402

FD = ROOT / "doslidzhennya" / "yadro" / "maistry-dani.json"
FM = ROOT / "state" / "mayno.json"
FL = ROOT / "state" / "lyudy.json"
FK = ROOT / "journal" / "kydky.md"
PORY = kalendar.PORY
MIS = kalendar.MIS
HRUPA = "Сусіди й історичні особи"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def dani():
    return json.loads(FD.read_text(encoding="utf-8"))


def roboty():
    return {r["id"]: r for r in dani()["roboty"]}


def load():
    return json.loads(FM.read_text(encoding="utf-8"))


def save(m):
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def arg(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def rik_pochatku(a):
    z = re.match(r"\s*(\d{3,4})", str(arg(a, "--rik") or ""))
    if not z:
        sys.exit("потрібно --rik N — рік, у якому пора починається")
    return int(z.group(1))


def znak(pora_, n):
    return f"«{pora_}» {n}/{(n + 1) % 100:02d}" if pora_ == "зима" else f"«{pora_}» {n}"


def poriadok(pora_, n):
    i = list(PORY).index(pora_)
    return (n - 1 if pora_ in ("весна", "літо") else n) * 4 + i


def rik_misiatsia(pora_, n, mis):
    return n + 1 if pora_ == "зима" and mis in (1, 2) else n


def zapys(m):
    return m["selo"].setdefault("maistry", {"_pro": "Майстри за межею села (tools/maistry.py).", "maistry": [], "zamovlennia": []})


def maister(m, mid):
    return next((x for x in m["selo"].get("maistry", {}).get("maistry", []) if x["id"] == mid), None)


def zamovlennia_pory(m, zn):
    return [z for z in m["selo"].get("maistry", {}).get("zamovlennia", []) if z["pora"] == zn]


def lyudyna(imya):
    d = json.loads(FL.read_text(encoding="utf-8"))
    return next((p for p in d["lyudy"] + d.get("bez_viku", []) if p["imya"] == imya), None)


def stan_osoby(x, pora_, n):
    """(«живий»|«хворіє»|«помер»|«невідомо», чому) — з lyudy.json і zdorovya.json."""
    import zdorovya as ZD
    if not x.get("osoba"):
        return "невідомо", "майстра поіменно ще не знають — `maistry.py zavesty`"
    p = lyudyna(x["osoba"])
    if not p:
        return "невідомо", f"«{x['osoba']}» нема в lyudy.json"
    h = ZD.load()["lyudy"].get(x["osoba"], {})
    rik = ZD.rik_pory(pora_, n)
    if ZD.mertvyi(p, h, rik):
        return "помер", (p.get("hto") or "")[-120:]
    k = ZD.indeks(pora_, n)
    ozn = [o for o in h.get("oznaky", []) if o.get("k") == k]
    if ozn:
        return "хворіє", "; ".join(o.get("shcho", "") for o in ozn)
    return "живий", ""


def doroha_zakryta(m, x):
    """Дорога закрита рішенням світу (selo.dvory.susidni_sela «vidkryto»: «ні…»)."""
    for s in m["selo"].get("dvory", {}).get("susidni_sela", []):
        if s.get("selo") == x["selo"] and str(s.get("vidkryto", "")).startswith("ні"):
            return s.get("vidkryto")
    return None


def pohoda_pory(pora_, n):
    import zdorovya as ZD
    return ZD.pohoda_arkusha(ZD.rik_tsyklu(pora_, n)).get(pora_) or ""


def novyi_maister(m, x, rng, nar_vid, nar_do, rik, chomu):
    """Ім'я й рік народження кидком, запис у lyudy.json і здоров'я (`zdorovya.py zavesty`). Повертає ім'я з роллю."""
    import imena
    nar = rng.randint(nar_vid, nar_do)
    r = imena.kyn_z_danymy(rng, "ч", nar, "selo")
    imia = r["imya"] + (f" {r['prizvysko']}" if r.get("prizvysko") else "")
    osoba = dani()["nazva_osoby"].format(imia=imia, remeslo=x["remeslo"], selo=x["selo"])
    d = json.loads(FL.read_text(encoding="utf-8"))
    d["lyudy"].append({"imya": osoba, "nar": nar, "grupa": HRUPA,
                       "hto": f"{x['remeslo']} у {x['selo']} ({x.get('vidomo', '')}); {chomu}; ім'я й рік — кидок "
                              f"[МОДЕЛЬ, tools/maistry.py, {r['kultura']}{', тезка' if r['povtor'] else ''}]"})
    FL.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    vahy = dani()["remesla"].get(x["remeslo"], {}).get("mitsnist_vahy", "15/70/15")
    print(f"{x['remeslo']} у {x['selo']}: {osoba}, нар. {nar} (кидок {nar_vid}–{nar_do}; ім'я — {r['kultura']})")
    rz = subprocess.run([sys.executable, str(TOOLS / "zdorovya.py"), "zavesty", osoba, "--vahy", vahy, "--chomu",
                         dani()["remesla"].get(x["remeslo"], {}).get("mitsnist_mitka", "МОДЕЛЬ")],
                        cwd=ROOT, capture_output=True, text=True)
    print(rz.stdout.strip())
    if rz.returncode:
        sys.exit("здоров'я майстра не заведено:\n" + rz.stderr)
    x["osoba"] = osoba
    return osoba


def zavesty(a):
    import kydky_log
    if not a:
        sys.exit(__doc__)
    m = load()
    x = maister(m, a[0])
    if not x:
        sys.exit(f"майстра «{a[0]}» нема в selo.maistry")
    if x.get("osoba"):
        print(f"«{a[0]}» уже поіменно: {x['osoba']} — не перекидаю")
        return 1
    z = re.match(r"(\d+)-(\d+)$", arg(a, "--nar") or "")
    if not z:
        sys.exit("потрібно --nar VID-DO")
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    t = kydky_log.start()
    try:
        print(f"Майстер поіменно — {x['remeslo']}, {x['selo']}; seed {seed} (tools/maistry.py zavesty)")
        novyi_maister(m, x, random.Random(seed), int(z.group(1)), int(z.group(2)), None, "відомий з книги, ім'я дали тепер")
        save(m)
    finally:
        kydky_log.finish(t)
    return 0


def zamovyty(a):
    import kydky_log
    if len(a) < 3 or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_pochatku(a)
    poz = [q for i, q in enumerate(a[1:], 1) if not q.startswith("--") and not a[i - 1].startswith("--")]
    if len(poz) < 2:
        sys.exit("потрібно <id майстра> <id роботи>")
    mid, rid = poz[0], poz[1]
    rich, mis, chomu = (arg(a, "--rich") or "").strip(), arg(a, "--mis"), (arg(a, "--chomu") or "").strip()
    zn = znak(pora_, n)
    m = load()
    import lykho
    zap_pory = m.get("znos", {}).get("zapysani_pory", [])
    if not lykho.lykho_pory(m, zn):
        sys.exit(f"пору {zn} ще не кидали — спершу tools/pora.py kydky (майстер — між фазами А і Б)")
    if zn in zap_pory:
        sys.exit(f"пору {zn} уже записано — до майстра цієї пори вже не піти")
    x = maister(m, mid)
    if not x:
        sys.exit(f"майстра «{mid}» нема (є: {', '.join(q['id'] for q in zapys(m)['maistry'])})")
    rb = roboty().get(rid)
    if not rb or rb["remeslo"] != x["remeslo"]:
        sys.exit(f"роботи «{rid}» у {x['remeslo']} нема (є: {', '.join(k for k, v in roboty().items() if v['remeslo'] == x['remeslo'])})")
    if not rich:
        sys.exit("--rich порожнє: точна назва речі з `yadro.py rechi stan`")
    if not (mis and mis.isdigit() and int(mis) in PORY[pora_]):
        sys.exit(f"--mis — місяць пори числом ({PORY[pora_]})")
    mis = int(mis)
    if not chomu:
        sys.exit("--chomu порожнє: навіщо йти")
    bulo = next((z for z in zamovlennia_pory(m, zn) if z["maister"] == mid and z["mis"] == mis), None)
    if bulo:
        print(f"До «{mid}» у {MIS[mis]} цієї пори вже ходили — {bulo['vyhid']}. Повтор був би перекиданням; інший місяць — інший кидок.")
        return 1
    zrob = next((z for z in zamovlennia_pory(m, zn) if z["maister"] == mid and z["rich"] == rich and z["vyhid"] == "зроблено"), None)
    if zrob:
        print(f"«{rich}» у «{mid}» цієї пори вже зроблено ({zrob['id']}, {MIS[zrob['mis']]}) — вдруге ту саму річ не несуть.")
        return 1
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    zn_z = len(zapys(m)["zamovlennia"]) + 1
    zid = f"m{poriadok(pora_, n)}-{zn_z}"
    e = {"id": zid, "pora": zn, "por": poriadok(pora_, n), "mis": mis, "maister": mid, "robota": rid, "rich": rich,
         "chomu": chomu, "seed": seed}
    t = kydky_log.start()
    try:
        print(f"Майстер — {zn}; {zid}: {x['remeslo']} ({x['selo']}), {rb['nazva']} — «{rich}», {MIS[mis]}; seed {seed} (tools/maistry.py)")
        vyhid = None
        zakr = doroha_zakryta(m, x)
        if zakr:
            vyhid, tx = "дорога", f"дорога до {x['selo']} закрита ({zakr}) — не піти"
        if not vyhid:
            ph = pohoda_pory(pora_, n)
            p_ = next((v for k, v in dani()["doroha"]["pohoda"].get(pora_, {}).items() if k in ph), 0)
            if p_:
                k = rng.random()
                print(f"Дорога ({ph}): шанс, що не пройти, {p_:.0%}; кидок {k:.3f} → " + ("НЕ ПРОЙТИ" if k < p_ else "пройшли"))
                if k < p_:
                    vyhid, tx = "дорога", f"до {x['selo']} цього місяця не дійти ({ph})"
            else:
                print(f"Дорога ({ph or 'погоди пори нема'}): прохідна")
        if not vyhid:
            st, pro = stan_osoby(x, pora_, n)
            if st == "невідомо" and not x.get("osoba"):
                nv, nd = x.get("nar_nevidomo", [330, 365])
                novyi_maister(m, x, rng, nv, nd, rik_misiatsia(pora_, n, mis), "уперше поїхали до нього")
                st, pro = stan_osoby(x, pora_, n)
            if st == "помер":
                ns = x.get("naslidnyk")
                if ns is None:
                    nd_ = dani()["naslidnyk"]
                    k = rng.random()
                    ns = {"ye": k < nd_["shans"], "kydok": round(k, 3), "shans": nd_["shans"], "pora": zn}
                    x["naslidnyk"] = ns
                    print(f"Майстра {x['osoba']} нема живого ({pro}). Чи взяв кузню син чи учень: шанс {nd_['shans']:.0%}; "
                          f"кидок {k:.3f} → " + ("ТАК" if ns["ye"] else "ні — ремесло шукати далі"))
                    if ns["ye"]:
                        p0 = lyudyna(x["osoba"])
                        b = (p0 or {}).get("nar") or 340
                        x.setdefault("buly", []).append(x["osoba"])
                        x["osoba"] = None
                        novyi_maister(m, x, rng, b + nd_["nar_vid_batka"][0], b + nd_["nar_vid_batka"][1],
                                      rik_misiatsia(pora_, n, mis), f"узяв кузню після {x['buly'][-1]}")
                        st, pro = stan_osoby(x, pora_, n)
                if st == "помер":
                    vyhid, tx = "нема", f"майстра нема — {pro}; наступника нема: {x['remeslo']} шукати в іншому селі"
            if not vyhid and st == "хворіє":
                vyhid, tx = "хворіє", f"{x['osoba']} хворіє ({pro}) — кузня стоїть цієї пори"
        if not vyhid:
            p_ = float(dani()["remesla"][x["remeslo"]]["zainiatist"].get(str(mis), 0.2))
            k = rng.random()
            print(f"Зайнятість {x['osoba']} у {MIS[mis]}: {p_:.0%}; кидок {k:.3f} → " + ("ЗАЙНЯТИЙ" if k < p_ else "візьметься"))
            if k < p_:
                vyhid, tx = "зайнятий", f"{x['osoba']} зайнятий — «прийди за місяць» (інший місяць цієї пори чи наступна пора)"
        if not vyhid:
            lo, hi = rb["plata_miry"]
            q = round(lo + rng.random() * (hi - lo), 2)
            vyhid = "зроблено"
            dniv = rb.get("chekaty_dniv", 0)
            tx = (f"{x['osoba']} зробить: {rb['nazva']}; плата ≈{q:g} міри зерна або рівне ({rb['plata']}); "
                  + ("забрати того ж дня" if not dniv else f"чекати {dniv} дн."))
            e.update(plata_miry=q, osoba=x["osoba"])
        e.update(vyhid=vyhid, tekst=tx)
        print(f"→ {vyhid.upper()}: {tx}")
        if vyhid == "зроблено":
            print(f"   Далі в файлі рішень: rechi lahodyty/nova «{rich}» (mis ≥ {mis}) з «{x['osoba'].split(' (')[0]}» у khto/zvidky; "
                  f"плату — руками в mayno.json і в «inshe» з \"maister\": \"{zid}\".")
        zapys(m)["zamovlennia"].append(e)
        save(m)
    finally:
        kydky_log.finish(t)
    return 0


def ryadky_kydkiv(zn):
    """[(що, рядок kydky.md)] — походи до майстрів цієї пори."""
    if not FK.exists():
        return []
    return [(l.split(";")[1].split(":")[0].strip(), i)
            for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1) if l.startswith(f"Майстер — {zn};")]


def pomylky_rishen(zn, d, m):
    """Для tools/pora.py: робота майстра в «rechi» — лише після походу «зроблено» цієї пори; плата — в «inshe»."""
    pom = []
    slova = {r: v["slova"] for r, v in dani()["remesla"].items()}
    zam = zamovlennia_pory(m, zn)
    for i, x in enumerate(d.get("rechi", [])):
        tekst = str(x.get("khto") if x.get("dija") == "lahodyty" else x.get("zvidky") if x.get("dija") == "nova" else "")
        for rem, sl in slova.items():
            if not any(w in tekst.lower() for w in sl):
                continue
            ok = [z for z in zam if z["vyhid"] == "зроблено" and z["rich"] == x.get("rich") and z.get("osoba")
                  and z["osoba"].split(" (")[0] in tekst and isinstance(x.get("mis"), int)
                  and mis_idx(zn, z["mis"]) <= mis_idx(zn, x["mis"])]
            if not ok:
                zz = [f"{z['id']} {MIS[z['mis']]} → {z['vyhid']}" for z in zam if z["rich"] == x.get("rich")]
                pom.append(f"rechi[{i}]: «{x.get('rich')}» — {rem} за межею села: спершу похід "
                           f"`tools/maistry.py zamovyty …` з виходом «зроблено» цієї пори (не пізніше місяця рішення), "
                           f"і ім'я майстра в {'khto' if x.get('dija') == 'lahodyty' else 'zvidky'}"
                           + (f" (походи: {'; '.join(zz)})" if zz else ""))
    for z in zam:
        if z["vyhid"] == "зроблено" and not any(q.get("maister") == z["id"] for q in d.get("inshe", [])):
            pom.append(f"майстер {z['id']} ({z['osoba']}, «{z['rich']}»): плата ≈{z['plata_miry']:g} міри — руками в mayno.json "
                       f"і в «inshe» з \"maister\": \"{z['id']}\" (або з \"bez_zminy\": чому не платили зерном)")
    return pom


def mis_idx(zn, mis):
    pora_ = zn.split("»")[0].strip("«")
    return PORY[pora_].index(mis) if mis in PORY[pora_] else -1


def opys_zam(z):
    return f"- {z['pora']} {MIS[z['mis']]}: {z['maister']} — {z['robota']} «{z['rich']}» → {z['vyhid']}: {z['tekst']}"


def stan():
    m = load()
    s = m["selo"].get("maistry", {})
    import zdorovya as ZD
    print("Майстри за межею села:")
    for x in s.get("maistry", []):
        st = ""
        if x.get("osoba"):
            p = lyudyna(x["osoba"])
            st = (f"; нар. {p.get('nar')}" if p else "") + ("; † " + str(p.get("pom")) if p and p.get("pom") else "")
        zk = doroha_zakryta(m, x)
        print(f"- {x['id']}: {x['remeslo']}, {x['selo']} ({x['vidstan_km']:g} км) — {x.get('osoba') or 'поіменно не знають'}{st}"
              + (f"; дорога закрита ({zk})" if zk else ""))
    for z in s.get("zamovlennia", []):
        print(opys_zam(z))
    return 0


def perevir(m=None):
    m = m or load()
    pom = []
    s = m["selo"].get("maistry")
    if not s:
        return ["selo.maistry нема — майстрів за межею села не записано"]
    rb = roboty()
    ids = set()
    for x in s.get("maistry", []):
        ids.add(x["id"])
        if x.get("remeslo") not in dani()["remesla"]:
            pom.append(f"{x['id']}: ремесла «{x.get('remeslo')}» нема в maistry-dani.json")
        if x.get("osoba") and not lyudyna(x["osoba"]):
            pom.append(f"{x['id']}: «{x['osoba']}» нема в lyudy.json")
    for z in s.get("zamovlennia", []):
        if z.get("maister") not in ids:
            pom.append(f"{z.get('id')}: майстра «{z.get('maister')}» нема")
        if z.get("robota") not in rb:
            pom.append(f"{z.get('id')}: роботи «{z.get('robota')}» нема")
        if z.get("vyhid") not in ("зроблено", "зайнятий", "дорога", "хворіє", "нема"):
            pom.append(f"{z.get('id')}: вихід «{z.get('vyhid')}» невідомий")
    return pom


def main(a):
    if not a:
        print(__doc__)
        return 2
    k = {"zamovyty": zamovyty, "zavesty": zavesty}.get(a[0])
    if k:
        return k(a[1:])
    if a[0] == "stan":
        return stan()
    if a[0] == "perevir":
        p = perevir()
        print("\n".join(p) if p else "Майстри за межею села — гаразд")
        return 1 if p else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
