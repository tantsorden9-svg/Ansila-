#!/usr/bin/env python3
"""НОВИНКА ВІД ДВОРУ ДО ДВОРУ — і може загубитись (Ден, 16.12.2026: «світ розвивається, щось винаходять … не індустріальна
епоха»; «Ансіла вигадував щось, ну як і всі»; «персонаж як жива людина повинна мислити сама, а не кодом, а лиш правила
симуляції, пам'ять і контроль»; розбір — doslidzhennya/zhyvi-mekhaniky.md §4).

Нічого не закрито: оборіг, коптильню, загату (budova-dani.json → proekty з полем «novynka») Гайна може взятися робити
коли сама вирішить. Код тримає:
  ПРАВИЛО — уперше зроблене нове йде спробою з кидком (`sprobuvaty`, між фазами А і Б, як похід до майстра): шанс вищий,
    коли двір бачив, як це роблять (двір села — з довірою, прийшлий, Кінецьпіль), нижчий, коли не бачив ніде;
    не вийшло — праця пропала, нова спроба — наступної пори; вийшло — двір уміє, і будова йде звичайно;
  ПАМ'ЯТЬ — хто в селі й у Кінецьполі вміє (засів першим кидком), уміння саме ходить між дворами (і від Гайниного),
    прийшлий може принести своє, побачене в Кінецьполі пам'ятають рік; зникли всі двори, що вміли, — село забуло;
  КОНТРОЛЬ — `yadro.py budova zrobyty` новинки, якої двір ще не вміє, — лише після вдалої спроби цієї пори.

  python3 tools/novynky.py kydok <пора> --rik N [--seed S]   — пам'ять села за пору (крок 8 tools/pora.py kydky)
  python3 tools/novynky.py sprobuvaty <id> <пора> --rik N --mis M --chomu "…" [--seed S] — спроба зробити вперше
  python3 tools/novynky.py stan | perevir
Стан — state/mayno.json → selo.novynky. Кидки — journal/kydky.md, не перекидаються.
"""
import json, pathlib, random, re, secrets, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import kalendar  # noqa: E402

FB = ROOT / "doslidzhennya" / "yadro" / "budova-dani.json"
FM = ROOT / "state" / "mayno.json"
FS = ROOT / "state" / "stosunky.json"
FK = ROOT / "journal" / "kydky.md"
PORY = kalendar.PORY
MIS = kalendar.MIS
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def bud():
    return json.loads(FB.read_text(encoding="utf-8"))


def nalashtuvannia():
    return bud()["novynky"]


def proekty():
    """{id: проєкт} — лише новинки."""
    return {p["id"]: p for p in bud()["proekty"] if p.get("novynka")}


def load():
    return json.loads(FM.read_text(encoding="utf-8"))


def save(m):
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def zapys(m):
    return m["selo"].setdefault("novynky", {
        "_pro": "Хто що вміє з новинок (tools/novynky.py; дані — budova-dani.json → novynky й proekty[].novynka). "
                "my — коли Гайнин двір зробив уперше й з чого знав як; sproby — спроби з кидком; dvory — номери дворів села (selo.dvory.riadky), що вміють; "
                "inshi — прийшлі й побачене в Кінецьполі (do_por — до якої пори пам'ятають); zabuto — коли село забуло.",
        "zasiv": None, "kydky": [], "pryishli": [], "vminnia": {}})


def znak(pora_, n):
    return f"«{pora_}» {n}/{(n + 1) % 100:02d}" if pora_ == "зима" else f"«{pora_}» {n}"


def poriadok(pora_, n):
    i = list(PORY).index(pora_)
    return (n - 1 if pora_ in ("весна", "літо") else n) * 4 + i


def rik_tsyklu(pora_, n):
    return n + 1 if pora_ in ("осінь", "зима") else n


def arg(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def svoi():
    return set(bud()["toloka"]["svoi_dvory"])


def zhyvi_dvory(m):
    return {x["n"]: x for x in m["selo"]["dvory"]["riadky"]}


def dovira_dvoru(n, dvir):
    t = bud()["toloka"]
    if any(w in dvir for w in t["rid_slova"]):
        return "rid", None
    slovo = t["dovira_dvoriv"].get(str(n), t["dovira_inshym"])
    hrom = json.loads(FS.read_text(encoding="utf-8")).get("hromada", []) if FS.exists() else []
    h = next((x for x in hrom if slovo in x["hto"]), None)
    dv = max([int(x) for x in re.findall(r"\d", str(h.get("dovira", "1")))] or [1]) if h else 1
    return "dovira", dv


def dzherela_znannia(m, v, nl):
    """[(звідки бачила, шанс спроби, чому)] — з чого двір знає, як роблять."""
    zhyvi = zhyvi_dvory(m)
    o = []
    for k in v["dvory"]:
        if k not in zhyvi:
            continue
        kind, dv = dovira_dvoru(k, zhyvi[k]["dvir"])
        s = nl["sproba_rid"] if kind == "rid" else nl["sproba_dvir_bazova"] + nl["sproba_na_dovira"] * dv
        o.append((f"{zhyvi[k]['dvir']} (№{k})", min(nl["sproba_maks"], s), "свій рід — покажуть" if kind == "rid" else f"довіра {dv}"))
    o += [(q["hto"], nl["sproba_inshi"], "бачила") for q in v["inshi"]]
    o += [(f"{imya} — пам'ятає, як робили в роду", nl["sproba_z_rodu"], "розкаже й покаже")
          for imya, ye in v.get("rid", {}).items() if ye and zhyvyi(imya)]
    return o


def zhyvyi(imya):
    import maistry
    p = maistry.lyudyna(imya)
    return bool(p) and not p.get("pom")


def rid_dvoru(m, z, rng):
    """Хто з Гайниного двору (selo.yidtsi) ще не кинутий — раз: що пам'ятає з роду."""
    import maistry
    kynuto = z.setdefault("rid_kynuto", [])
    for imya in m["selo"].get("yidtsi", []):
        if imya in kynuto or not zhyvyi(imya):
            continue
        kynuto.append(imya)
        hto = str((maistry.lyudyna(imya) or {}).get("hto", ""))
        tut = hto.startswith(("син", "дочка", "донька"))
        print(f"{imya} ({'рід із цього села' if tut else 'прийшли в двір з іншого роду'}) — що пам'ятає з роду, як там робили:")
        for pid, v in sorted(z["vminnia"].items()):
            nv = proekty()[pid]["novynka"]
            s_ = nv["pochatkovo_dvoru"] if tut else nv["pochatkovo_rid"]
            kd = rng.random()
            v.setdefault("rid", {})[imya] = kd < s_
            print(f"- {v['nazva']}: {'ТАК, пам' + chr(39) + 'ятає' if kd < s_ else 'ні'} (шанс {s_:.0%}, кидок {kd:.3f})")


def my_vmiiemo(m, pid):
    v = m["selo"].get("novynky", {}).get("vminnia", {}).get(pid)
    return bool(v and v.get("my"))


def sproba_pory(m, pid, zn):
    v = m["selo"].get("novynky", {}).get("vminnia", {}).get(pid) or {}
    return next((x for x in v.get("sproby", []) if x["pora"] == zn), None)


def potribna_sproba(m, p, zn):
    """Для budova.py (контроль): None — можна будувати; інакше — що зробити спершу."""
    if not p.get("novynka") or my_vmiiemo(m, p["id"]):
        return None
    sp = sproba_pory(m, p["id"], zn)
    if sp and not sp["vyishlo"]:
        return f"спроба цієї пори не вийшла ({MIS[sp['mis']]}) — нова спроба наступної пори"
    return (f"«{p['nazva']}» двір робить уперше — спершу спроба з кидком: tools/novynky.py sprobuvaty {p['id']} <пора> --rik N "
            f"--mis M --chomu \"…\" (шанс від того, де бачила, як роблять)")


def pomylky_rishen(zn, d, m):
    """Для tools/pora.py: будова новинки, якої двір ще не вміє, — лише після вдалої спроби цієї пори не пізніше місяця."""
    pom = []
    pr = proekty()
    for i, x in enumerate(d.get("budova", [])):
        p = pr.get(x.get("id"))
        if not p or x.get("dija") == "ne" or my_vmiiemo(m, p["id"]) and not sproba_pory(m, p["id"], zn):
            continue
        sp = sproba_pory(m, p["id"], zn)
        if not sp or not sp["vyishlo"]:
            pom.append(f"budova[{i}]: {potribna_sproba(m, p, zn)}")
        elif isinstance(x.get("mis"), int) and mis_idx(zn, x["mis"]) < mis_idx(zn, sp["mis"]):
            pom.append(f"budova[{i}]: «{p['nazva']}» — місяць будови раніше за вдалу спробу ({MIS[sp['mis']]})")
    for pid, v in m["selo"].get("novynky", {}).get("vminnia", {}).items():
        sp = sproba_pory(m, pid, zn)
        if sp and not any(q.get("novynka") == pid for q in d.get("inshe", [])):
            pom.append(f"спроба «{v['nazva']}» ({MIS[sp['mis']]}, {'вийшла' if sp['vyishlo'] else 'не вийшла'}): запис в «inshe» "
                       f"з \"novynka\": \"{pid}\" — що робили й скільки праці пішло")
    return pom


def mis_idx(zn, mis):
    pora_ = zn.split("»")[0].strip("«")
    return PORY[pora_].index(mis) if mis in PORY[pora_] else -1


def kydok_pory(m, zn):
    return zn in m["selo"].get("novynky", {}).get("kydky", [])


def ryadok_kydka(zn):
    if not FK.exists():
        return None
    for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1):
        if l.startswith(f"Новинки — {zn};"):
            return i
    return None


def zasiv(m, z, rng, zn):
    nl = nalashtuvannia()
    dvory = [x for x in m["selo"]["dvory"]["riadky"] if x["n"] not in svoi()]
    print("Засів (перший кидок): хто вміє від початку — у селі й у Кінецьполі")
    for pid, p in proekty().items():
        nv = p["novynka"]
        maiut = [x["n"] for x in dvory if rng.random() < nv["pochatkovo_dvoru"]]
        kp = rng.random() < nv["pochatkovo_kinetspil"]
        z["vminnia"][pid] = {"nazva": p["nazva"], "my": None, "dvory": maiut, "inshi": [], "kinetspil": kp, "zabuto": None}
        hto = ", ".join(next(x["dvir"] for x in dvory if x["n"] == k) for k in maiut) or "ніхто"
        print(f"- {p['nazva']}: у селі — {hto} (шанс на двір {nv['pochatkovo_dvoru']:.0%}); "
              f"у Кінецьполі — {'вміють' if kp else 'ні'} ({nv['pochatkovo_kinetspil']:.0%})")
    z["zasiv"] = {"zn": zn}


def pryishlyi(m, z, rng, pora_, n):
    """Аркуш циклу §10 «хтось чужий оселився: ТАК» — раз на цикл кидок, чи приніс уміння."""
    import lykho
    tsykl = rik_tsyklu(pora_, n)
    if tsykl in z["pryishli"]:
        return
    selo = lykho.rozdil_arkusha(tsykl, "Село")
    if not any("чужий оселився" in l and l.endswith("ТАК") for l in selo):
        return
    z["pryishli"].append(tsykl)
    nl = nalashtuvannia()
    kd = rng.random()
    if kd >= nl["pryishlyi_prynis"]:
        print(f"Прийшлий (аркуш {tsykl}): нового вміння не приніс (кидок {kd:.3f} ≥ {nl['pryishlyi_prynis']})")
        return
    pid = rng.choice(sorted(proekty()))
    v = z["vminnia"][pid]
    v["inshi"].append({"hto": f"прийшлий (аркуш {tsykl})", "dovira": 1, "do_por": None})
    print(f"Прийшлий (аркуш {tsykl}) уміє: {v['nazva']} (кидок {kd:.3f} < {nl['pryishlyi_prynis']}) — у селі тепер є в кого побачити")


def kinetspil(m, z, rng, zn, por):
    """Похід до коваля в Кінецьпіль МИНУЛОЇ пори (майстер — між фазами А і Б, тобто після цього кидка)."""
    zam = [x for x in m["selo"].get("maistry", {}).get("zamovlennia", [])
           if x["maister"] == "koval_kinetspil" and x["vyhid"] != "дорога" and x.get("por") == por - 1]
    if not zam:
        return
    nl = nalashtuvannia()
    mis = zam[0]["mis"]
    for pid, v in sorted(z["vminnia"].items()):
        if v["my"] or not v["kinetspil"] or any(q["hto"].startswith("Кінецьпіль") for q in v["inshi"]):
            continue
        kd = rng.random()
        if kd < nl["kinetspil_pobachyty"]:
            v["inshi"].append({"hto": f"Кінецьпіль (бачила в {MIS[mis]} {zam[0]['pora']})", "dovira": 1, "do_por": por + nl["kinetspil_pamiat_por"]})
            print(f"Кінецьпіль ({MIS[mis]}, похід до коваля): побачила — {v['nazva']} (кидок {kd:.3f} < {nl['kinetspil_pobachyty']}); пам'ятає рік")
        else:
            print(f"Кінецьпіль ({MIS[mis]}): {v['nazva']} там роблять, але не помітила (кидок {kd:.3f})")


def kydok(a):
    if not a or a[0] not in PORY:
        sys.exit(__doc__)
    pora_ = a[0]
    z_ = re.match(r"\s*(\d{3,4})", str(arg(a, "--rik") or ""))
    if not z_:
        sys.exit("потрібно --rik N — рік, у якому пора починається")
    n = int(z_.group(1))
    zn, por = znak(pora_, n), poriadok(pora_, n)
    m = load()
    z = zapys(m)
    if zn in z["kydky"]:
        print(f"Новинки {zn} уже кинуто ({ryadok_kydka(zn) and f'journal/kydky.md:{ryadok_kydka(zn)}'}) — не перекидаю.")
        return 0
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    nl = nalashtuvannia()
    import kydky_log
    t = kydky_log.start()
    try:
        print(f"Новинки — {zn}; seed {seed} (tools/novynky.py)")
        if not z["zasiv"]:
            zasiv(m, z, rng, zn)
        for pid, p in proekty().items():  # новий проєкт-новинка в даних після засіву
            if pid not in z["vminnia"]:
                z["vminnia"][pid] = {"nazva": p["nazva"], "my": None, "dvory": [], "inshi": [], "kinetspil": False, "zabuto": None}
        rid_dvoru(m, z, rng)
        zhyvi = zhyvi_dvory(m)
        # 1. зниклі двори й забута пам'ять
        for pid, v in sorted(z["vminnia"].items()):
            bulo = bool(v["dvory"] or v["inshi"])
            znykly = [k for k in v["dvory"] if k not in zhyvi]
            v["dvory"] = [k for k in v["dvory"] if k in zhyvi]
            v["inshi"] = [q for q in v["inshi"] if q["do_por"] is None or q["do_por"] > por]
            if znykly:
                print(f"{v['nazva']}: двору №{', №'.join(map(str, znykly))} більше нема — від нього вже не перейняти")
            if bulo and not v["dvory"] and not v["inshi"] and not v["my"] and not v["zabuto"]:
                v["zabuto"] = zn
                print(f"{v['nazva']}: у селі більше ніхто так не робить — забули ({zn})")
        # 2. прийшлий і Кінецьпіль — нові джерела
        pryishlyi(m, z, rng, pora_, n)
        kinetspil(m, z, rng, zn, por)
        # 3. поширення між дворами села (і від Гайниного двору — теж)
        for pid, v in sorted(z["vminnia"].items()):
            nosii = len(v["dvory"]) + (1 if v["my"] else 0)
            ne_vmiiut = [k for k in zhyvi if k not in v["dvory"] and k not in svoi()]
            if not nosii or not ne_vmiiut:
                continue
            shans = 1 - (1 - nl["poshyrennia_na_dvir"]) ** nosii
            kd = rng.random()
            if kd < shans:
                k = rng.choice(ne_vmiiut)
                v["dvory"].append(k)
                print(f"У селі: {zhyvi[k]['dvir']} (№{k}) теж узявся — {v['nazva']} (шанс {shans:.0%}, кидок {kd:.3f})")
        z["kydky"].append(zn)
        save(m)
    finally:
        kydky_log.finish(t)
    return 0


def sprobuvaty(a):
    if len(a) < 2 or a[1] not in PORY:
        sys.exit(__doc__)
    pid, pora_ = a[0], a[1]
    z_ = re.match(r"\s*(\d{3,4})", str(arg(a, "--rik") or ""))
    if not z_:
        sys.exit("потрібно --rik N — рік, у якому пора починається")
    n = int(z_.group(1))
    zn = znak(pora_, n)
    pr = proekty()
    if pid not in pr:
        sys.exit(f"«{pid}» — не новинка; новинки: {', '.join(pr)}")
    mis = int(arg(a, "--mis") or 0)
    if mis not in PORY[pora_]:
        sys.exit(f"--mis — місяць пори числом ({PORY[pora_]})")
    chomu = str(arg(a, "--chomu") or "").strip()
    if not chomu:
        sys.exit("--chomu порожнє: навіщо взялися")
    m = load()
    z = zapys(m)
    if zn not in z["kydky"]:
        sys.exit(f"пору {zn} ще не кидали — спершу tools/pora.py kydky (спроба — між фазами А і Б)")
    if zn in m.get("znos", {}).get("zapysani_pory", []):
        sys.exit(f"пору {zn} уже записано")
    v = z["vminnia"][pid]
    if v["my"]:
        print(f"«{v['nazva']}» двір уже вміє (з {v['my']['zn']}) — спроба не потрібна, будова йде звичайно.")
        return 0
    sp = sproba_pory(m, pid, zn)
    if sp:
        print(f"«{v['nazva']}» цієї пори вже пробували ({MIS[sp['mis']]}) — {'вийшло' if sp['vyishlo'] else 'не вийшло'}. Повтору не кидаю.")
        return 1
    nl = nalashtuvannia()
    dz = dzherela_znannia(m, v, nl)
    best = max(dz, key=lambda x: x[1]) if dz else ("ніде не бачила — додумується сама", nl["sproba_ne_bachyla"], "навпомацки")
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    import kydky_log
    t = kydky_log.start()
    try:
        print(f"Новинка, спроба — {zn}; {pid}: {v['nazva']}, {MIS[mis]}; seed {seed} (tools/novynky.py)")
        print(f"Чому: {chomu}")
        print("З чого знає, як роблять: " + ("; ".join(f"{h} — {s:.0%} ({c})" for h, s, c in dz) if dz else best[0] + f" — {best[1]:.0%}"))
        kd = rng.random()
        vyishlo = kd < best[1]
        ld = proekty()[pid].get("ld", [0, 0])[0]
        e = {"pora": zn, "mis": mis, "vyishlo": vyishlo, "kydok": round(kd, 3), "shans": best[1], "z_choho": best[0], "chomu": chomu}
        if vyishlo:
            v["my"] = {"zn": zn, "vid": best[0]}
            v["zabuto"] = None
            print(f"→ ВИЙШЛО (шанс {best[1]:.0%}, кидок {kd:.3f}): двір уміє «{v['nazva']}» — будова звичайно "
                  f"(yadro.py budova; у файлі рішень — budova з mis ≥ {mis})")
        else:
            marno = round(ld * nl["sproba_marno_chastka_ld"], 1)
            e["marno_ld"] = marno
            print(f"→ НЕ ВИЙШЛО (шанс {best[1]:.0%}, кидок {kd:.3f}): ≈{marno:g} людино-днів пропало; нова спроба — наступної пори")
        print(f"   У файлі рішень: «inshe» з \"novynka\": \"{pid}\" — що робили й скільки праці пішло.")
        v.setdefault("sproby", []).append(e)
        save(m)
    finally:
        kydky_log.finish(t)
    return 0 if vyishlo else 2


def ryadky_sprob(zn):
    if not FK.exists():
        return []
    return [(l.split(";")[1].split(":")[0].strip(), i) for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1)
            if l.startswith(f"Новинка, спроба — {zn};")]


def opys(v, zhyvi):
    dv = ", ".join(f"{zhyvi[k]['dvir']} (№{k})" if k in zhyvi else f"№{k}" for k in v["dvory"]) or "ніхто"
    inshi = "; ".join(q["hto"] for q in v["inshi"])
    my = f"ВМІЄМО з {v['my']['zn']} (знали від: {v['my']['vid']})" if v["my"] else "ще не робили"
    return (f"- {v['nazva']}: {my}; у селі — {dv}" + (f"; ще: {inshi}" if inshi else "")
            + "".join(f"; {i} пам'ятає з роду" for i, ye in v.get("rid", {}).items() if ye)
            + f"; у Кінецьполі — {'вміють' if v['kinetspil'] else 'ні'}" + (f"; забуто {v['zabuto']}" if v.get("zabuto") else "")
            + "".join(f"; спроба {x['pora']} {MIS[x['mis']]}: {'вийшло' if x['vyishlo'] else 'не вийшло'}" for x in v.get("sproby", [])))


def stan():
    m = load()
    z = m["selo"].get("novynky")
    if not z or not z.get("zasiv"):
        print("Новинки: ще не кидали (перший кидок пори зробить засів).")
        return 0
    zhyvi = zhyvi_dvory(m)
    print(f"Новинки (засів {z['zasiv']['zn']}; кинуто пір: {len(z['kydky'])}):")
    for pid, v in sorted(z["vminnia"].items()):
        print(opys(v, zhyvi))
    return 0


def perevir():
    m = load()
    pom = []
    pr = proekty()
    z = m["selo"].get("novynky")
    if z:
        zhyvi = zhyvi_dvory(m)
        for pid, v in z.get("vminnia", {}).items():
            if pid not in pr:
                pom.append(f"selo.novynky.vminnia.{pid}: такого проєкту-новинки нема в budova-dani.json")
            for k in v["dvory"]:
                if k in svoi():
                    pom.append(f"{pid}: свій двір №{k} у dvory — свій двір позначається полем my")
            if v["my"] and not str(v["my"].get("vid", "")).strip():
                pom.append(f"{pid}: my без «vid» — від кого перейняли")
        for zn in z.get("kydky", []):
            if not ryadok_kydka(zn):
                pom.append(f"кидок новинок {zn} не знайдено в journal/kydky.md")
        for pid, v in z.get("vminnia", {}).items():
            for x in v.get("sproby", []):
                if not any(pid in shcho for shcho, _ in ryadky_sprob(x["pora"])):
                    pom.append(f"спроба «{pid}» {x['pora']} не знайдена в journal/kydky.md")
    budivli = (m.get("rozbudova") or {}).get("budivli", {})
    for pid, p in pr.items():
        nb = p.get("efekt", {}).get("nova_budivlia", {}).get("id")
        if nb in budivli and not my_vmiiemo(m, pid):
            pom.append(f"новинку «{p['nazva']}» збудовано, а двір її не вміє (selo.novynky)")
    print("\n".join(pom) if pom else "новинки: гаразд")
    return 1 if pom else 0


def main(a):
    if not a:
        sys.exit(__doc__)
    if a[0] == "kydok":
        return kydok(a[1:])
    if a[0] == "sprobuvaty":
        return sprobuvaty(a[1:])
    if a[0] == "stan":
        return stan()
    if a[0] == "perevir":
        return perevir()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
