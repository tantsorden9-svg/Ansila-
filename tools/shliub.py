#!/usr/bin/env python3
"""Сватання й шлюб оповідача: нагода — кубик, рішення — персонажа (Ден, 29.12.2026).

  python3 tools/shliub.py kydok <рік>                 — раз на рік, восени (кличе pora.py kydky осінь): хто з відомих віддався, чи трапилась нова нагода;
                                                        у відомої, чиїх ім'я й віку книга не дала, — кидок їх
  python3 tools/shliub.py rishennia <пора> --rik N <svataty|prydyvytys|ni|vesillia> [--khto <id>] --mis M --chomu "…"
                                                      — що вирішив персонаж: svataty — кидок відповіді її роду (раз на рік на людину);
                                                        prydyvytys — знайомство +1; vesillia — лише по згоді: записує жінку й дітей у двір
  python3 tools/shliub.py stan | perevir

Дані — state/shliub.json. Числа [МОДЕЛЬ]: нова нагода ≈35 % на рік; вільна за рік віддається іншому — 15 % (удова), 30 % (дівчина).
Звичай (викуп худобою, фібули, слово gudja; вік дівчини 15–18) — state/vira.md «Життя людини», state/istoriya.md. Оповідачка-жінка — те саме, стать навпаки.
"""
import json, pathlib, random, re, secrets, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import imena, kalendar, kydky_log  # noqa: E402,E401
import zdorovya as ZD  # noqa: E402

FS, FM, FL, FR, FST = (ROOT / "state" / n for n in ("shliub.json", "mayno.json", "lyudy.json", "rodovid.json", "stosunky.json"))
FK = ROOT / "journal" / "kydky.md"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SHANS_NOVOI = 0.35
VIDDAIETSIA = {True: 0.15, False: 0.30}
ZVIDKY = [("своє село", 35), ("сусіднє село", 45), ("дальше село", 12), ("прийшла людина без роду", 8)]
VYBORY = {"svataty": "іти сватати: староста чи дядько з дарунком; відповідь її роду — кидок",
          "prydyvytys": "придивитись, поговорити, помогти на толоці — без слова про шлюб (знайомство +1)",
          "ni": "цього року ні — з причиною за характером",
          "vesillia": "весілля — лише по згоді її роду"}


def chyt(f):
    if f == FS and not f.exists():
        return {"kandydaty": [], "roky": {}, "rishennia": []}
    return json.loads(f.read_text(encoding="utf-8"))


def pysh(f, d):
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def arg(a, k, default=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else default


def geroi():
    """(ім'я в lyudy.json, особа родоводу) оповідача: mayno.json → geroi ↔ rodovid.json → id."""
    g = chyt(FM).get("geroi")
    o = next((x for x in chyt(FR)["osoby"] if x["id"] == g), None)
    if not o or not o.get("lyudy"):
        sys.exit(f"оповідача «{g}» нема в rodovid.json (id, поле lyudy)")
    return o["lyudy"], o


def liudyna(imya):
    d = chyt(FL)
    return next((x for x in d["lyudy"] + d.get("bez_viku", []) if x["imya"] == imya), {})


def zhyva_para(o):
    """Ім'я живої пари оповідача або None."""
    osoby = {x["id"]: x for x in chyt(FR)["osoby"]}
    zd = ZD.load()["lyudy"]
    for i in o.get("para", []):
        im = osoby.get(i, {}).get("lyudy")
        if im and not ZD.mertvyi(liudyna(im), zd.get(im)):
            return im
    return None


def vilnyi(rik):
    """Чи може оповідач брати шлюб: дорослий (16+), без живої пари. → (так/ні, чому)"""
    im, o = geroi()
    p = zhyva_para(o)
    if p:
        return False, f"{im}: у шлюбі ({p})"
    v = kalendar.vik(liudyna(im).get("nar"), liudyna(im).get("mis"), rik, 9)
    if v is None or v < 16:
        return False, f"{im}: ще не доросле ({v})"
    return True, f"{im}, {v} р., без пари"


def ryadok_kydka(rik):
    if not FK.exists():
        return None
    return next((i for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1) if l.startswith(f"Сватання — рік {rik};")), None)


def kydok_roku(rik):
    return chyt(FS)["roky"].get(str(rik))


def vilni_kandydaty(d=None):
    d = d or chyt(FS)
    return [k for k in d["kandydaty"] if k["stan"] in ("vilna", "zaruchena")]


def opys(k, rik):
    v = kalendar.vik(k.get("nar"), k.get("mis"), rik, 9)
    dity = "; діти: " + ", ".join(f"{x['imya']} ({'син' if x['stat'] == 'ч' else 'дочка'}, {kalendar.vik(x['nar'], x['mis'], rik, 9)})" for x in k["dity"]) if k.get("dity") else ""
    return (f"{k['id']}: {k.get('imya', '[ім’я — кидком]')}, {v if v is not None else '?'} р. — {k['opys']}{dity}; посаг: {k.get('posah', '?')}; "
            f"знайомство {k.get('znaiomstvo', 0)} з 3" + ("; ЗАРУЧЕНІ — згоду є" if k["stan"] == "zaruchena" else ""))


def vyber(r, pary):
    return r.choices([x for x, _ in pary], [w for _, w in pary])[0]


def dopysaty(r, k, rik, vik_g):
    """Чого книга не дала — кидком: ім'я, вік, діти, посаг. Уже відоме не чіпає."""
    stat = k.get("stat", "ж")
    mistse = {"своє село": "selo"}.get(k["zvidky"], "selo")
    if not k.get("imya"):
        k["imya"] = imena.kyn_z_danymy(r, stat, rik, mistse, vzhyti=[])["imya"]
    if not k.get("nar"):
        v = r.randint(22, max(24, min(38, vik_g + 3))) if k.get("vdova") else r.randint(16, 19)
        k["nar"], k["mis"] = rik - 1 - v, r.randint(1, 9)
    v = rik - 1 - k["nar"]
    if k.get("vdova") and "dity" not in k:
        n = k.get("dity_skilky")
        if n is None:
            n = vyber(r, [(0, 35), (1, 40), (2, 25)])
        k["dity"] = []
        for _ in range(n):
            s = r.choice("чж")
            nar_d = rik - 1 - r.randint(1, max(1, min(9, v - 18)))
            z = {q["imya"] for q in k["dity"]} | {k["imya"]}
            while True:
                im = imena.kyn_z_danymy(r, s, nar_d, mistse, vzhyti=[])["imya"]
                if im not in z and not any(imena.skhozhe(im, q) for q in z):
                    break
            k["dity"].append({"imya": im, "stat": s, "nar": nar_d, "mis": r.randint(1, 9)})
    k.setdefault("dity", [])
    if not k.get("posah"):
        k["posah"] = "самі руки" if "без роду" in k["zvidky"] else vyber(r, [("скриня з полотном", 45), ("скриня й дві вівці", 25), ("скриня й корова", 12), ("самі руки", 18)])


def kydok(a):
    if not a or not a[0].isdigit():
        sys.exit(__doc__)
    rik = int(a[0])
    d = chyt(FS)
    if str(rik) in d["roky"] or ryadok_kydka(rik):
        print(f"Сватання {rik} уже кинуто (journal/kydky.md:{ryadok_kydka(rik)}) — не перекидаю.")
        return 0
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    r = random.Random(seed)
    tak, chomu = vilnyi(rik - 1)
    t = kydky_log.start()
    try:
        print(f"Сватання — рік {rik}; seed {seed} (tools/shliub.py; шанси — МОДЕЛЬ)")
        print(chomu)
        z = {"seed": seed, "vilnyi": tak, "nova": None, "viddalys": []}
        if tak:
            im, o = geroi()
            vik_g = kalendar.vik(liudyna(im).get("nar"), liudyna(im).get("mis"), rik - 1, 9)
            for k in d["kandydaty"]:
                if k["stan"] != "vilna":
                    continue
                p, x = VIDDAIETSIA[bool(k.get("vdova"))], r.random()
                if x < p:
                    k["stan"] = "viddana"
                    z["viddalys"].append(k["id"])
                print(f"- {k['opys']}: чи віддалась за іншого — шанс {p:.0%}, кидок {x:.3f} → {'ТАК, вийшла за іншого' if x < p else 'ні'}")
            x = r.random()
            print(f"- нова нагода цього року: шанс {SHANS_NOVOI:.0%}, кидок {x:.3f} → {'ТАК' if x < SHANS_NOVOI else 'ні'}")
            if x < SHANS_NOVOI:
                stat = "ж" if o.get("stat") == "ч" else "ч"
                zv = vyber(r, ZVIDKY)
                vd = r.random() < (0.55 if vik_g >= 28 else 0.15)
                sl = ("вдова" if vd else "дівчина") if stat == "ж" else ("удівець" if vd else "парубок")
                k = {"id": f"nahoda-{rik}", "opys": f"{sl}, {zv}", "zvidky": zv, "vdova": vd, "stat": stat, "znaiomstvo": 1 if zv == "своє село" else 0,
                     "stan": "vilna", "dzherelo": f"кидок сватання {rik} [journal/kydky.md]"}
                d["kandydaty"].append(k)
                z["nova"] = k["id"]
            for k in vilni_kandydaty(d):
                dopysaty(r, k, rik, vik_g)
                print("  " + opys(k, rik - 1))
            if not vilni_kandydaty(d):
                print("Цього року свататись нема до кого.")
        d["roky"][str(rik)] = z
    finally:
        kydky_log.finish(t)
    pysh(FS, d)
    return 0


def shans_zhody(k, rik):
    """Шанс, що її рід скаже «так», і чому [МОДЕЛЬ]."""
    im, _ = geroi()
    r1 = next((r for r in chyt(FM)["selo"].get("dvory", {}).get("riadky", []) if r.get("n") == 1), {})
    st = r1.get("statok", 3)
    p, chomu = 0.45, ["основа 45 %"]
    for x, sl in ((0.12 * k.get("znaiomstvo", 0), f"знайомство {k.get('znaiomstvo', 0)}"), (0.07 * (st - 3), f"статок двору {st}"),
                  (0.10 if k.get("vdova") else 0, "удова, самій тяжко"), (-0.15 * k.get("vidmov", 0), "раніше вже відмовили"),
                  (-0.10 if abs((liudyna(im).get("nar") or 0) - k["nar"]) > 12 else 0, "велика різниця літ")):
        if x:
            p += x
            chomu.append(f"{sl} {x:+.0%}")
    return min(max(p, 0.1), 0.92), ", ".join(chomu)


def rishennia(a):
    p_, rik, vyb = a[0], arg(a, "--rik"), next((x for x in a[1:] if x in VYBORY), None)
    mis, chomu, khto = arg(a, "--mis"), (arg(a, "--chomu") or "").strip(), arg(a, "--khto")
    if p_ not in kalendar.PORY or not vyb or not (rik and rik.isdigit() and mis and mis.isdigit() and int(mis) in kalendar.PORY[p_]) or not chomu:
        sys.exit(__doc__)
    rik, mis = int(rik), int(mis)
    rik_m = rik + (p_ == "зима" and mis in (1, 2))         # календарний рік місяця
    rs = rik_m + (mis >= 9)                                 # рік симуляції
    d = chyt(FS)
    if vyb == "ni":
        k = None
    else:
        vv = vilni_kandydaty(d)
        k = next((x for x in vv if x["id"] == khto), None)
        if not k:
            sys.exit(f"--khto {khto!r}: зараз є {', '.join(x['id'] for x in vv) or 'нікого'}")
        if not k.get("nar"):
            sys.exit(f"«{k['id']}» ще без імені й віку — спершу shliub.py kydok {rs}")
    kl = {"rik": rs, "mis": mis, "vybir": vyb, **({"khto": k["id"]} if k else {}), "chomu": chomu}
    if any(x["rik"] == rs and x["vybir"] == vyb and x.get("khto") == kl.get("khto") for x in d["rishennia"]):
        print(f"✓ «{vyb}» {rs} уже записано — не повторюю")
        return 0
    if vyb == "prydyvytys":
        k["znaiomstvo"] = min(k.get("znaiomstvo", 0) + 1, 3)
    if vyb == "svataty":
        if k["stan"] == "zaruchena":
            sys.exit("згода вже є — далі vesillia")
        tak, chom_v = vilnyi(rik_m)
        if not tak:
            sys.exit(chom_v)
        p, ch = shans_zhody(k, rs)
        seed = int(arg(a, "--seed") or secrets.randbits(32))
        x = random.Random(seed).random()
        t = kydky_log.start()
        try:
            print(f"Сватання, відповідь — {k['imya']} ({k['id']}), {kalendar.MIS[mis]} {rik_m}; seed {seed} (tools/shliub.py)")
            print(f"Шанс згоди {p:.0%} ({ch}); кидок {x:.3f} → {'ЗГОДА' if x < p else 'ВІДМОВА'}")
        finally:
            kydky_log.finish(t)
        kl.update({"shans": round(p, 2), "kydok": round(x, 3), "zhoda": x < p})
        if x < p:
            k["stan"] = "zaruchena"
        else:
            k["vidmov"] = k.get("vidmov", 0) + 1
    if vyb == "vesillia":
        if k["stan"] != "zaruchena":
            sys.exit("весілля — лише по згоді її роду (svataty)")
        odruzhyty(k, mis, rik_m)
        k["stan"] = "pobrani"
    d["rishennia"].append(kl)
    pysh(FS, d)
    print(f"Записано: {kalendar.MIS[mis]} {rik_m} — {vyb}" + (f" ({k['imya']})" if k else "") + f": {chomu}")
    return 0


def zapys_zdorovya(z, imya, nar, mis, r, **kv):
    if imya in z["lyudy"]:
        z["lyudy"][imya].update(kv)
        return
    x = r.randint(1, 100)
    m = "кволий" if x <= 20 else "звичайна" if x <= 80 else "дужий"
    z["lyudy"][imya] = {"mitsnist": m, "mitsnist_chomu": f"кидок {x} з 100 при вході у двір (ваги 20/60/20)", "linii": {}, "oznaky": [], **kv}
    print(f"- {imya}: здоров'я — {m} (кидок {x}, ваги 20/60/20)")


def odruzhyty(k, mis, rik):
    """Усе, що весілля міняє в стані: люди, здоров'я (zaminya → вагітності), родовід, їдці, руки, стосунок."""
    im, o = geroi()
    koly = f"{kalendar.MIS[mis]} {rik}"
    L, M, R_, S, z = chyt(FL), chyt(FM), chyt(FR), chyt(FST), ZD.load()
    grupa = liudyna(im).get("grupa", "Родина Ансіли")
    ye = {x["imya"] for x in L["lyudy"]}
    z_inshoho = o.get("stat") == "ж"
    r = random.Random(secrets.randbits(32))
    pidpys = f"{k['imya']} ({'чоловік' if z_inshoho else 'жінка'} {im})" if k["imya"] in ye else k["imya"]
    L["lyudy"].append({"imya": pidpys, "nar": k["nar"], "mis": k["mis"], "grupa": grupa,
                       "hto": f"{k['opys']}; {'чоловік' if z_inshoho else 'жінка'} — {im}: весілля {koly}; посаг: {k['posah']}"})
    t = kydky_log.start()
    try:
        print(f"Весілля — {im} і {pidpys}, {koly} (tools/shliub.py): здоров'я тих, хто входить у двір")
        zapys_zdorovya(z, pidpys, k["nar"], k["mis"], r, **({} if z_inshoho else {"zaminya": koly}))
        if z_inshoho:
            z["lyudy"].setdefault(im, {})["zaminya"] = koly
        oid = "para-" + k["id"]
        R_["osoby"].append({"id": oid, "imya": k["imya"], "ryad": o["ryad"], "x": o["x"] + 1.5, "stat": k["stat"], "rid": "dahamund", "lyudy": pidpys,
                            "para": [o["id"]], "do_pary": True, "rol": f"{'чоловік' if z_inshoho else 'жінка'} — {im}", "dzherelo": f"state/shliub.json, «{k['id']}» ({koly})",
                            "rysy": [k["opys"]], "shliakh": f"{k['nar']} нар. → {koly} весілля"})
        next(x for x in R_["osoby"] if x["id"] == o["id"]).setdefault("para", []).append(oid)
        novi = [pidpys]
        for n, x in enumerate(k.get("dity", []), 1):
            di = f"{x['imya']} ({'пасинок' if x['stat'] == 'ч' else 'пасербиця'}; мати {k['imya']})"
            L["lyudy"].append({"imya": di, "nar": x["nar"], "mis": x["mis"], "grupa": grupa, "hto": f"{'син' if x['stat'] == 'ч' else 'дочка'} — {k['imya']}, від першого шлюбу; у дворі з {koly}"})
            zapys_zdorovya(z, di, x["nar"], x["mis"], r, maty=pidpys)
            R_["osoby"].append({"id": f"{oid}-d{n}", "imya": x["imya"], "ryad": o["ryad"] + 1, "x": o["x"] + 1.5 + n / 2, "stat": x["stat"], "rid": "dahamund", "lyudy": di,
                                "bat": [oid], "rol": "не за кров'ю — у дворі з весілля", "dzherelo": f"state/shliub.json, «{k['id']}»", "rysy": [], "shliakh": f"{x['nar']} нар. → {koly} у дворі"})
            novi.append(di)
    finally:
        kydky_log.finish(t)
    s = M["selo"]
    s["yidtsi"] = s.get("yidtsi", []) + novi
    s["dushi"] = len(s["yidtsi"])
    s["meshkantsi"] = s.get("meshkantsi", []) + novi
    M.setdefault("rozbudova", {}).setdefault("ruky", []).append({"hto": pidpys, "rol": "чоловік" if z_inshoho else "жінка", "vid": f"{rik}-{mis:02d}"})
    S["pary"].append([im, pidpys, min(k.get("znaiomstvo", 0), 2), f"весілля {koly}", str(rik)])
    for f, x in ((FL, L), (FM, M), (FR, R_), (FST, S)):
        pysh(f, x)
    ZD.zberehty(z)
    print("→ записано: lyudy.json, zdorovya.json, rodovid.json, stosunky.json, mayno.json (їдці, руки, мешканці).\n"
          "Руками: викуп і посаг (худоба — зі stado/hudoba і в «inshe»), рядок двору selo.dvory n=1, розклад дерева (x), kanon.md, картка оповідача, цілі.")


def stan(_=None):
    d = chyt(FS)
    rik = max([int(x) for x in d["roky"]] or [0])
    im, _o = geroi()
    print(f"Оповідач — {im}; пара: {zhyva_para(_o) or 'нема'}; останній кидок сватання — рік {rik or '—'}")
    for k in d["kandydaty"]:
        print(f"- [{k['stan']}] {opys(k, rik or 388)}")
    for x in d["rishennia"]:
        print(f"  · {x['rik']}, {kalendar.MIS[x['mis']]}: {x['vybir']} {x.get('khto', '')}{' → ' + ('згода' if x['zhoda'] else 'відмова') if 'zhoda' in x else ''} — {x['chomu']}")


def pomylky_rishen(p, d, m=None):
    """Для pora.py: восени на кинуту нагоду мусить бути слово персонажа. p — пора обгортки."""
    o = []
    dz = chyt(FS)
    ids = [k["id"] for k in vilni_kandydaty(dz)]
    xs = d.get("shliub", [])
    for i, x in enumerate(xs):
        de = f"shliub[{i}]"
        if x.get("vybir") not in VYBORY:
            o.append(f"{de}: vybir {x.get('vybir')!r} — один з: {', '.join(VYBORY)}")
        if x.get("vybir") != "ni" and x.get("khto") not in ids + [k["id"] for k in dz["kandydaty"] if k["stan"] == "pobrani"]:
            o.append(f"{de}: khto {x.get('khto')!r} — є: {', '.join(ids) or 'нікого'}")
        if not isinstance(x.get("mis"), int) or x["mis"] not in kalendar.PORY[p.p]:
            o.append(f"{de}: mis — місяць пори {kalendar.PORY[p.p]}")
        if not str(x.get("chomu", "")).strip():
            o.append(f"{de}: chomu порожнє")
    if p.p == "осінь" and ids and not xs and vilnyi(p.n)[0]:
        o.append(f"shliub: є до кого свататись ({', '.join(ids)}) — що персонаж вирішив цієї осені (vybir: svataty, prydyvytys, ni)")
    return o


def perevir(_=None):
    d = chyt(FS)
    L = {x["imya"] for x in chyt(FL)["lyudy"]}
    z, pom = ZD.load()["lyudy"], []
    R_ = {x["id"]: x for x in chyt(FR)["osoby"]}
    for k in d["kandydaty"]:
        if k["stan"] not in ("vilna", "zaruchena", "viddana", "pobrani"):
            pom.append(f"{k['id']}: stan {k['stan']!r}")
        if k["stan"] == "zaruchena" and not any(x.get("khto") == k["id"] and x.get("zhoda") for x in d["rishennia"]):
            pom.append(f"{k['id']}: заручена без кидка згоди")
        if k["stan"] == "pobrani":
            im = R_.get("para-" + k["id"], {}).get("lyudy")
            if not im or im not in L or im not in z:
                pom.append(f"{k['id']}: побрались, а запису в rodovid/lyudy/zdorovya нема")
            elif k["stat"] == "ж" and not z[im].get("zaminya"):
                pom.append(f"{im}: побрались, а zaminya в zdorovya.json нема — вагітностей не буде")
    for rik, x in d["roky"].items():
        if not ryadok_kydka(int(rik)):
            pom.append(f"рік {rik}: кидка нема в journal/kydky.md")
    if pom:
        print("shliub.json:\n- " + "\n- ".join(pom))
        return 1
    print("shliub.json: гаразд")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    f = {"kydok": kydok, "rishennia": rishennia, "stan": stan, "perevir": perevir}.get(a[0] if a else "")
    if not f:
        print(__doc__)
        sys.exit(2)
    sys.exit(f(a[1:]) or 0)
