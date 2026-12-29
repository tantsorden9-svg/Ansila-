#!/usr/bin/env python3
"""Багаторічний прогін: progin.py <копія репо> <зерно> <років> <політика: rozum|bezdii|luky|holod> <вихід.json>"""
import json, os, pathlib, random, re, subprocess, sys, collections
ROOT = pathlib.Path(sys.argv[1]).resolve()
assert not (ROOT / ".git").exists(), "лише в копії без .git: прогін кидає кубики й переписує стан"
SEED, ROKIV, POL, OUT = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
sys.path.insert(0, str(ROOT / "tools"))
import yadro as Y, stado as ST, nestachi as NEST, budova as B, lykho as L, hromada as H, nahoda as N, zdorovya as Z, rechi as RE
rr = random.Random(SEED * 7 + 1)
env = {**os.environ, "SIMSEED": str(SEED), "SIMCNT": str(ROOT / "simcnt"), "PYTHONPATH": str(pathlib.Path(__file__).parent / "zerno"), "PYTHONIOENCODING": "utf-8"}
FM = ROOT / "state/mayno.json"
log = {"zerno": SEED, "polityka": POL, "roky": [], "padinnia": [], "pomylky": collections.Counter(), "masa": [], "obnuleno": collections.defaultdict(float), "vidiemni": [], "perevir": {}, "kinec": None}
PORY = Y.PORY
def run(*c):
    r = subprocess.run([sys.executable, *map(str, c)], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    if "Traceback" in r.stderr:
        log["padinnia"].append([" ".join(map(str, c)), r.stderr.strip().splitlines()[-3:]])
    return r
def load(): return json.loads(FM.read_text())
def save(m): FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n")
OD = {"зерно": "міра", "сіно": "копиця", "дрова": "м³"}
def kom(m, n): return next(r for r in m["selo"]["komora"] if r[0] == n)
def kget(m, n): return (Y.chyslo(kom(m, n)[1]) or 0) if n != "сіль" else Y.chyslo(next(r for r in m["selo"]["rechi"] if r[0] == "сіль")[1])
def kset(m, n, x, pro=None):
    r = kom(m, n) if n != "сіль" else next(r for r in m["selo"]["rechi"] if r[0] == "сіль")
    od = r[1].split()[-1]
    r[1] = f"≈{max(x,0):.2f} {od}".replace(".", ","); r[2] = (pro or "прогін") + "; раніше: " + r[2][:60]
def hud(m, n): return next(r for r in m["selo"]["hudoba"] if r[0] == n)
def sync(m):
    zv = ST.zvedennia(m["selo"]["stado"])
    for r in m["selo"]["hudoba"]: r[1] = str(zv.get(r[0], 0))
def koh(m, st, vyd="вівця"): return next(k for k in m["selo"]["stado"]["kohorty"] if k["vyd"] == vyd and k["stat"] == st)
def zniaty(m, vyd, n, chomu):
    """−n голів виду: найстарші; повертає скільки знято"""
    s = m["selo"]["stado"]; k0 = n
    if vyd in ("вівці", "кури", "гуси"):
        ks = [k for k in s["kohorty"] if k["hrupa"] == vyd]
        poriad = {"баранчики": 0, "вівці": 1, "ярки": 2, "баран": 3}
        ks.sort(key=lambda k: poriad.get(k["stat"], 0))
        for k in ks:
            for nar in sorted(k["nar"]):
                while n and k["nar"][nar] > 0: k["nar"][nar] -= 1; n -= 1
    else:
        hh = [h for h in s["holovy"] if h["hrupa"] == vyd and not h.get("vybuv") and not h.get("pomer")]
        for h in sorted(hh, key=lambda h: h["nar"])[:n]: h["vybuv"] = chomu; n -= 1
    sync(m); return k0 - n
def zhyvi(m, stat=None):
    return [h for h in m["selo"]["stado"]["holovy"] if h["vyd"] == "ВРХ" and not h.get("vybuv") and not h.get("pomer") and (stat is None or h["stat"] == stat)]
def arkush(rik):
    t = (ROOT / "journal/kydky.md").read_text().split(f"серпень {rik} ════")[1]
    return t.split("════ АРКУШ РОКУ")[0]
def rish_zah(pora, n): return ROOT / "journal/rishennia" / f"{n}-{Y.PORA_ID[pora]}.json"
TREBA = {p["nazva"]: p for p in B.dani()["proekty"]}
urozh, vidn, zhyva_dity = "середній", 0.15, {}
brak_rik = None
def pora_run(p, n, rik, ark, stat):
    global vidn
    m = load(); pog = Z.pohoda_arkusha(rik); sl = pog["літо"]
    inshe = []
    def zap(mis, shcho, **kv): inshe.append({"mis": mis, "shcho": shcho, "chomu": "прогін", **kv})
    M = PORY[p]
    if p == "осінь":
        zv = float(re.search(r"чистими ≈([\d.]+)", ark).group(1)); stat["zviz"] = zv
        litoshnie = Z.pohoda_arkusha(rik - 1); f = 0.5 if ("суховій" in litoshnie["літо"] or "велика вода" in litoshnie["весна"]) else 1
        if POL == "holod": zv = 0
        yama = 1 if zv > 8 else 0
        nove = kget(m, "зерно") + zv - vidn - yama
        kset(m, "зерно", nove, f"звіз {n} — {zv} − {vidn:.2f} з'їдено до звозу − {yama} в яму")
        for nz, x in (("ріпа", 12), ("цибуля, часник", 7), ("горох і боби", .75), ("груші, терен сушені", 3), ("квашена ріпа", 1), ("мед", .5)):
            kset(m, nz, kget(m, nz) + x * f)
        if POL != "bezdii": kset(m, "дрова", kget(m, "дрова") + 3.6)
        kset(m, "сіль", kget(m, "сіль") - .02)
        save(m)
    if p == "зима" and POL != "bezdii": kset(m, "дрова", kget(m, "дрова") + 3.6); save(m)
    a = run("tools/pora.py", "kydky", p, "--rik", n)
    if a.returncode or "■ СТОП фази А" not in a.stdout:
        log["pomylky"]["A: " + (a.stdout + a.stderr)[-400:]] += 1; return "А не пройшла"
    if "голод: ТАК" in a.stdout: stat["holod"] = stat.get("holod", 0) + 1
    t0 = json.loads(json.dumps(load()))
    m = load(); d = {"pora": p, "rik": n, "hotovo": True, **{k: [] for k in ("rechi", "budova", "nestachi", "lykho", "nahoda", "hromada")}, "inshe": inshe}
    tysk = [l[2:] for l in a.stdout.split("══ Тиск рушія")[1].splitlines() if l.startswith("! ")]
    zn = Y.znak_pory(p, ["--rik", f"{n}/{(n+1)%100:02d}" if p == "зима" else str(n)])
    # смерті у дворі
    ly = {x["imya"]: x for x in json.loads((ROOT / "state/lyudy.json").read_text())["lyudy"]}; zd = Z.load()["lyudy"]
    zh = [i for i in m["selo"]["yidtsi"] if not Z.mertvyi(ly.get(i, {}), zd.get(i, {}))]
    if zh != m["selo"]["yidtsi"]:
        stat["pomer"] = [i for i in m["selo"]["yidtsi"] if i not in zh]
        if not zh: return "двір вимер"
        m["selo"]["yidtsi"] = zh; m["selo"]["dushi"] = len(zh)
    dl = json.loads((ROOT / "state/lyudy.json").read_text()); ch = 0  # pom — руками, як велить perevir
    for x in dl["lyudy"] + dl.get("bez_viku", []):
        if zd.get(x["imya"], {}).get("smert") and not x.get("pom"): x["pom"] = n + (p == "зима"); ch = 1
    if ch: (ROOT / "state/lyudy.json").write_text(json.dumps(dl, ensure_ascii=False, indent=2) + "\n")
    # нагода, лихо, громада
    e = N.nahoda_pory(m, zn)
    if e and e.get("vypalo"):
        x = next(q for q in N.dani()["nahody"] if q["id"] == e["vypalo"]); v = rr.choice(x["vybory"])
        d["nahoda"] = [{"vybir": v["id"], "mis": M[-1], "chomu": "прогін"}]
        if v.get("pravka") and not (v["pravka"].get("mozhlyvo") and rr.random() < .5):
            if v["pravka"]["holovy"] == "вівці": koh(m, "ярки")["nar"].setdefault(str(rik - 1), 0); koh(m, "ярки")["nar"][str(rik - 1)] += 1
            else: m["selo"]["stado"]["holovy"].append({"id": f"pryb-{zn}", "vyd": "ВРХ", "stat": "телиця", "nar": str(rik - 2), "hrupa": "молодняк ВРХ", "pokryta": False})
            sync(m)
        if v.get("pravka"): zap(M[-1], "нагода", nahoda=e["vypalo"])
    for q in (L.lykho_pory(m, zn) or {}).get("vypalo", []):
        x = L.vsi()[q["id"]]; vv = [v for v in x["vybory"] if not v.get("budova") and not (v.get("treba_psa"))]
        d["lykho"].append({"id": q["id"], "vybir": rr.choice(vv)["id"], "mis": M[-1], "chomu": "прогін"})
    for q in H.podii_pory(m, zn):
        v = rr.choice(H.postavy(H.podii_dani()[q["podiia"]], q))
        d["hromada"].append({"podiia": q["podiia"], "postava": v["id"], "mis": M[-1], "chomu": "прогін"})
    import shliub as SHL
    ids = [k["id"] for k in SHL.vilni_kandydaty()]
    if p == "осінь" and ids and SHL.vilnyi(n)[0]:
        d["shliub"] = [{"vybir": "ni", "mis": M[0], "chomu": "прогін"}] if POL == "bezdii" else [{"vybir": "svataty", "khto": ids[0], "mis": M[0], "chomu": "прогін"}]
    zar = [k["id"] for k in SHL.vilni_kandydaty() if k["stan"] == "zaruchena"]
    if p == "зима" and zar and SHL.vilnyi(n)[0]:
        d["shliub"] = [{"vybir": "vesillia", "khto": zar[0], "mis": 1, "chomu": "прогін"}]; stat["vesillia"] = zar[0]
    # стадо
    if p == "весна":
        ark = a.stdout
        for i, s, pm in re.findall(r"([\w-]+) → (телиця|бичок)( † при отелі)?", ark.split("Отел ")[1].splitlines()[0].replace("(", "").replace(")", "")):
            h = next((h for h in zhyvi(m) if h["id"] == i), None)
            if not h: stat["otel_mertvoi"] = stat.get("otel_mertvoi", 0) + 1; continue
            if h["stat"] == "телиця": h["stat"] = "корова"; h["hrupa"] = "корови"; h["otely"] = []; zap(3, "телиця стала коровою", vyd="молодняк ВРХ", zmina=-1); zap(3, "→", vyd="корови", zmina=1)
            h["otely"].append(str(n))
            if not pm: m["selo"]["stado"]["holovy"].append({"id": f"{i}-{n}", "vyd": "ВРХ", "stat": s, "nar": str(n), "hrupa": "молодняк ВРХ", **({"pokryta": False} if s == "телиця" else {})}); zap(3, "теля", vyd="молодняк ВРХ", zmina=1)
        ya, ba = map(int, re.search(r"живих ярок (\d+), баранчиків (\d+)", ark).groups())
        koh(m, "ярки")["nar"][str(n)] = ya; koh(m, "баранчики")["nar"][str(n)] = ba; zap(3, "ягнята", vyd="вівці", zmina=ya + ba)
        km = re.search(r"до осені (\d+) курчат", ark); kn = int(km.group(1)) if km else 0
        koh(m, "кури", "кури")["nar"][str(n)] = koh(m, "кури", "кури")["nar"].get(str(n), 0) + kn; zap(5, "курчата", vyd="кури", zmina=kn)
        pad = m["selo"].get("padizh_sina", {}).get(str(n), {}).get("pravka", {})
        for nz, c in pad.items():  # зима без сіна: хто не дотяг до трави
            zniaty(m, nz, c, "впала навесні"); inshe.append({"mis": 3, "shcho": "впали без сіна", "chomu": "прогін", "brak_sina": True})
        if pad: stat["padizh_sina"] = pad
        for h in zhyvi(m, "бичок"):
            if n - int(h["nar"]) >= 2: h["stat"] = "віл"
    if p == "літо":
        for h in zhyvi(m, "телиця"):
            if n - int(h["nar"]) >= 2 and rr.random() < .8: h["pokryta"] = True
        mn = .7 if "суховій" in sl else 1
        kset(m, "сіно", kget(m, "сіно") + NEST.sinokis(m) * mn); zap(6, f"сінокіс {NEST.sinokis(m)*mn:.0f}")
        stat["sinokis"] = NEST.sinokis(m) * mn
    # природна смерть старих (рушій каже «щопори кидок», інструмента нема)
    st_ = ST.stadii(); kin = rik if p != "осінь" else n
    for o, vyd, sta, nar, c, ob in list(ST.odynytsi(m["selo"]["stado"])):
        v = ST.vik(nar, n + (p == "зима"), M[-1]); mz = next((z["smert_vid"] for z in st_.get(vyd, []) if "smert_vid" in z and z.get("stat") in (None, sta)), None)
        if mz and v is not None and v >= mz:
            for _ in range(c):
                if rr.random() < .25:
                    if "nar" in ob and isinstance(ob["nar"], dict): ob["nar"][nar] -= 1
                    else: ob["pomer"] = zn
                    if ob["hrupa"] in [r[0] for r in m["selo"]["hudoba"]]: zap(M[0], "старість", vyd=ob["hrupa"], zmina=-1)
    sync(m)
    if p == "осінь" and POL != "bezdii":
        # воли: наступник; зайві бички на торг; баранчики під ніж; забій до сіна
        vol = [h for h in zhyvi(m, "віл") if h["hrupa"] == "воли"]
        for h in vol:
            if n - int(h["nar"]) >= 14: h["vybuv"] = "під ніж"; zap(11, "старий віл", vyd="воли", zmina=-1); kset(m, "солонина", kget(m, "солонина") + 1); kset(m, "лій, топлене масло", kget(m, "лій, топлене масло") + 1)
        vol = [h for h in zhyvi(m, "віл") if h["hrupa"] == "воли"]
        for h in [h for h in zhyvi(m, "віл") if h["hrupa"] != "воли" and n - int(h["nar"]) >= 3]:
            if len(vol) < 2: h["hrupa"] = "воли"; vol.append(h); zap(11, "у ярмо", vyd="воли", zmina=1); zap(11, "у ярмо", vyd="молодняк ВРХ", zmina=-1)
        zapas_b = 2
        for h in [h for h in zhyvi(m) if h["hrupa"] == "молодняк ВРХ" and h["stat"] in ("віл", "бичок")][:-zapas_b or None]:
            h["vybuv"] = "торг"; zap(11, "бичок на торг", vyd="молодняк ВРХ", zmina=-1); kset(m, "зерно", kget(m, "зерно") + 1.2); stat["prodano"] = stat.get("prodano", 0) + 1
        b = koh(m, "баранчики")["nar"]
        if not sum(koh(m, "баран")["nar"].values()):
            for k_ in b:
                if b[k_]: b[k_] -= 1; koh(m, "баран")["nar"][k_] = 1; break
        k0 = 0
        for k_ in list(b): k0 += b[k_]; b[k_] = 0
        def shyia(x):
            kset(m, "солонина", kget(m, "солонина") + x * .17); kset(m, "лій, топлене масло", kget(m, "лій, топлене масло") + x * .33); kset(m, "сіль", kget(m, "сіль") - x * .017); kset(m, "в'ялене й підкопчене м'ясо", kget(m, "в'ялене й підкопчене м'ясо") + x)
        if k0: zap(11, "баранчики під ніж", vyd="вівці", zmina=-k0); shyia(k0)
        sync(m)
        y = json.loads(Y.FY.read_text()); zz = {z["id"]: z for z in y["zapasy"]}
        ef = Y.efekty(p, pog[p]); riz = 0
        while Y.potreba_sina(m, zz, ef, n)[0] * 1.08 > kget(m, "сіно") and ST.zvedennia(m["selo"]["stado"]).get("вівці", 0) > 8: zniaty(m, "вівці", 1, "ніж"); riz += 1
        if riz: zap(11, "вівці під ніж — сіно", vyd="вівці", zmina=-riz); shyia(riz)
        rk = 0
        while Y.potreba_sina(m, zz, ef, n)[0] * 1.08 > kget(m, "сіно") and [h for h in zhyvi(m) if h["hrupa"] == "молодняк ВРХ"]: zniaty(m, "молодняк ВРХ", 1, "торг"); rk += 1; kset(m, "зерно", kget(m, "зерно") + 1.8)
        while Y.potreba_sina(m, zz, ef, n)[0] * 1.08 > kget(m, "сіно") and len(zhyvi(m, "корова")) > 2:
            h = min(zhyvi(m, "корова"), key=lambda h: h["nar"]); h["vybuv"] = "ніж"; zap(11, "стара корова", vyd="корови", zmina=-1); kset(m, "солонина", kget(m, "солонина") + 1.5)
        if rk: zap(11, "молодняк на торг", vyd="молодняк ВРХ", zmina=-rk)
        stat["rizano"] = riz + k0; stat["vrkh_torh"] = rk
        kk = koh(m, "кури", "кури")["nar"]; zg = sum(kk.values()); sk = 0
        for k_ in sorted(kk):
            while zg - sk > 8 and kk[k_]: kk[k_] -= 1; sk += 1
        if sk: zap(11, "кури під ніж", vyd="кури", zmina=-sk)
        sync(m)
        # сіль і зерно на торзі: сир, потім вівці
        if kget(m, "сіль") < .8:
            x = min(kget(m, "сир"), 5); kset(m, "сир", kget(m, "сир") - x); kset(m, "сіль", kget(m, "сіль") + x * .36 / 1.5)
        treba = 2 * .33 * 9 + .4
        while kget(m, "зерно") < treba and ST.zvedennia(m["selo"]["stado"])["вівці"] > 8: zniaty(m, "вівці", 1, "торг"); zap(11, "вівця за зерно", vyd="вівці", zmina=-1); kset(m, "зерно", kget(m, "зерно") + .7)
    if p == "зима": kset(m, "риба в'ялена", kget(m, "риба в'ялена") + 1)
    sync(m); 
    # нестача сіна
    for res in NEST.resursy_tysku(tysk):
        v = "nova_luka" if (POL == "luky" and res == "sino" and p in ("весна", "літо")) else "pole_toloka" if (POL in ("rozum", "luky") and res == "pole") else "ne"
        d["nestachi"].append({"resurs": res, "vybir": v, "mis": M[0], "chomu": "прогін", **({"perehlyad": "березень"} if v == "ne" else {})})
    # речі
    if POL != "bezdii":
        for r in RE.spys(m):
            if r.get("vtracheno") or not RE.v_uzhytku(r): continue
            for k_, bb in enumerate(RE.baly(r)):
                if bb is not None and bb <= 2.5: d["rechi"].append({"dija": "lahodyty" if (POL == "luky" and bb > 0) else "nova", "rich": r["rich"], "shtuka": k_ + 1, "mis": M[0], "chomu": "прогін", "zvidky": "двір", "khto": "Гайна"} | ({} if len(RE.baly(r)) > 1 else {"shtuka": 1}))
    # будова
    if any(t.startswith("будова: ТРЕБА") for t in tysk):
        if POL != "bezdii":
            for t in tysk:
                pr = next((x for nz, x in TREBA.items() if t.startswith(f"будова: ТРЕБА {nz} —")), None)
                if pr and "; вміщається" in t and "матеріалу бракує" not in t: d["budova"].append({"dija": "zrobyty", "id": pr["id"], "ld": pr["ld"][0], "mis": next((x for x in M if x in pr["misiatsi"]), M[0]), "chomu": "прогін"})
        if not d["budova"]: d["budova"] = [{"dija": "ne", "chomu": "прогін"}]
    if POL != "bezdii" and p == "зима": d["budova"].append({"dija": "zrobyty", "id": "zah_ocheret", "ld": 2, "mis": 1, "chomu": "прогін"})
    # зміни запасів після фази А — одним записом на запас, як вимагає двостороння звірка
    for nz in ("зерно", "сіно", "дрова", "сіль"):
        dz = round(kget(m, nz) - kget(t0, nz), 2)
        if dz: zap(M[0], f"{nz}: разом за рішеннями пори", vyd=nz, zmina=dz)
    save(m); F = rish_zah(p, n)
    zrobleni_pravky = False
    for sproba in range(30):
        F.write_text(json.dumps(d, ensure_ascii=False)); b_ = run("tools/pora.py", "zapys", p, "--rik", n); o = b_.stdout
        if zn in load()["znos"]["zapysani_pory"]: break
        if "не зійшлися з mayno.json" in o and not zrobleni_pravky:
            zrobleni_pravky = True; m = load()
            for e in (L.lykho_pory(m, zn) or {}).get("vypalo", []):
                pr = e.get("pravka") or {}
                if not pr: continue
                nn = 0
                if pr.get("holovy"): nn = zniaty(m, pr["holovy"], pr.get("skilky", 1), "лихо")
                mn_ = next((v.get("vtrata_pry_uspikhu") for v in L.lykha()[e["id"]]["vybory"] if v["id"] == e["rishennia"]["vybir"]), None)
                mn_ = mn_ if mn_ is not None and e["rishennia"].get("vyjshlo") else 1
                mz_ = pr.get("zerno", 0) * mn_ > kget(m, "зерно")
                if pr.get("zerno"): kset(m, "зерно", kget(m, "зерно") - pr["zerno"] * mn_)
                if pr.get("sino_chastka"): kset(m, "сіно", kget(m, "сіно") - log_poch["sino"] * pr["sino_chastka"] * mn_)
                d["inshe"].append({"mis": M[-1], "shcho": "втрата", "chomu": "лихо", "lykho": e["id"], **({"bez_zminy": "нема голів"} if mz_ or pr.get("holovy") and nn < pr.get("skilky", 1) else {})})
            for e in H.podii_pory(m, zn):
                pr = (e.get("rishennia") or {}).get("pravka")
                if not pr: continue
                nn = 0
                if pr.get("holovy"): nn = zniaty(m, pr["holovy"], pr["skilky"], "громада")
                mz_ = pr.get("zerno", 0) > kget(m, "зерно")
                if pr.get("zerno"): kset(m, "зерно", kget(m, "зерно") - pr["zerno"])
                d["inshe"].append({"mis": M[-1], "shcho": "громада", "chomu": "х", "hromada": e["id"], **({"bez_zminy": "нема"} if mz_ or pr.get("holovy") and nn < pr["skilky"] else {})})
            save(m); continue
        zv = re.search(r"рішення не пройшло: (.*)", o)
        kl = "; ".join(l for l in o.splitlines() if l.startswith("!!!"))[-200:]
        log["pomylky"][f"Б {p}: " + ((zv.group(1)[:60] + " | ") if zv else "") + (kl or o[-300:])[:300]] += 1
        if zv and d["budova"]:
            hid = json.loads((ROOT / "state/pora-hid.json").read_text())[zn].get("provedeno", [])
            d["budova"] = [x for x in d["budova"] if x["dija"] == "ne" or any(f'"budova", "{x["id"]}"' in h for h in hid)] or [{"dija": "ne", "chomu": "рук нема"}]
            continue
        if "є «будова: ТРЕБА»" in o: d["budova"].append({"dija": "ne", "chomu": "рук нема"}); continue
        z2 = re.search(r"на нестачу \(([^)]*)\)", o)
        if z2: d["nestachi"] += [{"resurs": q.strip(), "vybir": "ne", "mis": M[0], "chomu": "прогін", "perehlyad": "березень"} for q in z2.group(1).split(",")]; continue
        return "Б: " + o[-600:]
    else: return "Б: 30 спроб"
    m2 = load(); dn = (m2["pidsumky_por"][zn])
    # маса: незалежний рахунок з рядків огляду неможливий після запису — беремо стан до запису (do_pislia) і тиск запису
    for t in dn["tysk_zapysu"]:
        z3 = re.match(r"(.+?): СКІНЧИТЬСЯ в (\S+) \(бракує ≈([\d.]+)", t)
        if z3 and z3.group(1) in ("зерно", "сіно", "дрова", "сіль"): pass
    for r in m2["selo"]["komora"] + m2["selo"]["hudoba"] + m2["znos"]["hrupy"]:
        if re.search(r"[-−]\s*\d", str(r[1])): log["vidiemni"].append([zn, r[0], r[1]])
    y = json.loads(Y.FY.read_text()); zz = {z["id"]: z for z in y["zapasy"]}; ef = Y.efekty(p, pog[p])
    roky = {mi: (n + 1 if p == "зима" and mi < 3 else n) for mi in M}
    dop = {q[0]: q[1:] for q in dn["do_pislia"]}
    zn_d = next(Y.chyslo(q[1]) for q in t0["znos"]["hrupy"] if q[0] == "dakh_stiny")
    for r in m2["selo"]["komora"]:
        zid = Y.KOMORA_ID.get(r[0])
        if not zid or zid not in zz: continue
        x = x0 = Y.chyslo(dop[r[0]][0]) if r[0] in dop else Y.chyslo(r[1])
        if x is None or (zid != "sino" and Y.vytrata(zz[zid], M[0], m2, ef, False, roky[M[0]]) is None and zid != "syr"): continue
        obn = 0.0
        for mi in M:
            ub = (Y.vytrata(zz[zid], mi, m2, ef, False, roky[mi]) or 0); dv, prx = Y.dodatky(zid, y, m2, roky[mi], mi)
            x = x - (x * Y.psuvannia(zz[zid], mi, ef, zn_d <= 4, "oborih" in m2["rozbudova"]["budivli"]) if x > 0 else 0) - ub - dv + prx
        if x < 0: obn, x = -x, 0
        if zid in ("zerno", "sino", "drova", "sil"):
            if obn: stat["brak_" + zid] = round(stat.get("brak_" + zid, 0) + obn, 2)
            if p == "літо" and zid == "zerno": vidn = obn; stat["pokazano_lito"] = float((re.search(r"бракує ≈([\d.]+)", next((q for q in dn["tysk_zapysu"] if q.startswith("зерно") and "СКІНЧ" in q), "")) or [0, 0])[1]); stat["spravdi_lito"] = round(obn, 2)
        if abs(x - Y.chyslo(r[1])) > 0.06 and zn_d > 4.4: log["masa"].append([zn, r[0], x0, round(x, 2), r[1]])
    rb_ = next((t for t in dn["tysk_zapysu"] if t.startswith("будова: рук бракує")), None)
    if rb_: stat["ruk_brak"] = round(stat.get("ruk_brak", 0) + sum(map(float, re.findall(r"≈(\d+) л-д", rb_))), 1)
    for nm, c in () if p != "літо" else (("yadro", ["tools/yadro.py", "perevir"]), ("rechi", ["tools/yadro.py", "rechi", "perevir"]), ("hosp", ["tools/hospodarstvo.py", "perevir"]), ("zdor", ["tools/zdorovya.py", "perevir"]), ("shliub", ["tools/shliub.py", "perevir"]), ("lykho", ["tools/lykho.py", "perevir"]), ("nahoda", ["tools/nahoda.py", "perevir"]), ("maistry", ["tools/maistry.py", "perevir"]), ("novynky", ["tools/novynky.py", "perevir"]), ("hromada", ["tools/hromada.py", "perevir"])):
        x = run(*c)
        if x.returncode: log["perevir"].setdefault(nm, [zn, (x.stdout + x.stderr)[-500:]])
    return None
log_poch = {}
_pr = pora_run
for i in range(ROKIV):
    rik = 389 + i
    a = run("tools/rik.py", rik, urozh)
    if a.returncode or "Кидок зроблено" not in a.stdout: log["kinec"] = f"rik {rik}: " + (a.stdout + a.stderr)[-800:]; break
    ark = arkush(rik); stat = {"rik": rik, "urozhai_torik": urozh, "pohoda": Z.pohoda_arkusha(rik)}
    urozh = re.search(rf"Урожай {rik}: (\S+)  \(шанси", ark).group(1); r_ = None
    for p in PORY:
        n = rik - 1 if p in ("осінь", "зима") else rik
        # числа початку пори для частки сіна
        m = load(); log_poch["sino"] = kget(m, "сіно")
        r_ = pora_run(p, n, rik, ark, stat)
        if r_: break
        m = load(); stat[p] = {k: kget(m, k) for k in ("зерно", "сіно", "дрова", "сіль")}
    m = load(); stat["pole"] = {k: v["chastka"] for k, v in m["selo"].get("pole", {}).items() if str(rik) in k or str(rik - 1) in k}
    stat["nest"] = {k: {z: v[z].get("chastka") for z in v} for k, v in m["selo"].get("nestacha_pory", {}).items() if k in m["znos"]["zapysani_pory"][-4:] and v}
    zv = ST.zvedennia(m["selo"]["stado"])
    stat.update({"stado": zv, "ekv": round(Y.vrkh_ekv(m, rik, 8)[0], 1), "syr": kget(m, "сир"), "dushi": m["selo"]["dushi"], "luky": NEST.sinokis(m), "znos": {r[0]: r[1] for r in m["znos"]["hrupy"]}, "roz_kb": FM.stat().st_size // 1024})
    log["roky"].append(stat)
    json.dump(log, open(OUT, "w"), ensure_ascii=False, indent=1)
    if r_: log["kinec"] = f"{rik} {p}: {r_}"; break
json.dump(log, open(OUT, "w"), ensure_ascii=False, indent=1); print(OUT, len(log["roky"]), "років;", log["kinec"])
