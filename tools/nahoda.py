#!/usr/bin/env python3
"""НАГОДА ПОРИ — мала удача двору раз на пору (Ден, 15.12.2026: «Але вдача теж повинна бути ж» → «Так, удачу»;
розбір — doslidzhennya/analohy-mekhaniky.md §2.9; дані — doslidzhennya/yadro/nahody-dani.json).

  python3 tools/nahoda.py kydok <пора> --rik N --pohoda "<погода пори>" [--seed S]
                                        — кидок нагоди пори, ОДИН раз (його кличе tools/pora.py kydky)
  python3 tools/nahoda.py rishennia <пора> --rik N <id вибору> --mis M --chomu "…"
                                        — що персонаж зробив із нагодою (кличе pora.py zapys з ключа «nahoda»)
  python3 tools/nahoda.py diyi <пора> --rik N   — що двір робить цієї пори і який шанс (кубиків нема)
  python3 tools/nahoda.py stan                  — усі нагоди й рішення

Шанс = база + надбавки від того, що двір СПРАВДІ робить цієї пори (читається зі стану: справні верші, петлі, лук зі
стрілами, борть, дальні луки в сінокосі, торг минулої пори, худоба на випасі), не вище стелі. Яка нагода — за вагами;
вага росте від тих самих дій і від погоди пори. Усі шанси й ваги — у журналі кидків. Кубик чесний: не підкручується
під сюжет, не вирівнює погану смугу; не перекидати. Нагода — шанс, а не подарунок: що з нею робити, вирішує персонаж.
Числа комори (риба, мед, вівця) правлять у mayno.json, як решту комори, і пишуть у «inshe» файлу рішень.
"""
import json, pathlib, random, re, secrets, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402  спільний календар (пори, місяці, вік)
from chysla import chyslo  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
FD = ROOT / "doslidzhennya" / "yadro" / "nahody-dani.json"
FM = ROOT / "state" / "mayno.json"
DR = ROOT / "journal" / "rishennia"
FK = ROOT / "journal" / "kydky.md"
PORY = kalendar.PORY
PID = {"осінь": "osin", "зима": "zyma", "весна": "vesna", "літо": "lito"}
MIS = kalendar.MIS
TORH = re.compile(r"торг|Кінецьпол|прода|вимін|купи|купец|перекуп", re.I)
TORH_NESTACHI = ("kupyty", "prodaty_zarano", "zymivlia")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def dani():
    return json.loads(FD.read_text(encoding="utf-8"))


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


def poperednia(pora_, n):
    i = list(PORY).index(pora_)
    pp = list(PORY)[i - 1]
    return pp, (n - 1 if pora_ == "весна" else n)


def zapys_nahod(m):
    return m["selo"].setdefault("nahody", {
        "_pro": "Нагоди пори (tools/nahoda.py; дані — doslidzhennya/yadro/nahody-dani.json): кидок раз на пору, що випало, і що вирішив персонаж.",
        "pory": []})["pory"]


def nahoda_pory(m, zn):
    return next((x for x in m["selo"].get("nahody", {}).get("pory", []) if x["pora"] == zn), None)


# ── що двір робить цієї пори (зі стану, без кубиків) ──
def _rechi(m, slovo):
    import rechi as RECHI
    return [r for r in RECHI.spys(m) if slovo in r["rich"].lower() and RECHI.v_uzhytku(r) and not r.get("lezhyt")]


def _spravna(rr):
    import rechi as RECHI
    return any(b is not None and b > 0 for r in rr for b in RECHI.baly(r))


def _riadky(x):
    """Усі рядки виду [назва, кількість, …] у вкладеному стані."""
    if isinstance(x, list):
        if len(x) >= 2 and all(isinstance(v, str) for v in x[:2]):
            yield x
        for v in x:
            yield from _riadky(v)
    elif isinstance(x, dict):
        for v in x.values():
            yield from _riadky(v)


def _kilkist(s):
    return chyslo(s) or 0.0


def diyi(m, pora_, n):
    """{id дії: чому} — що двір справді робить цієї пори (за станом і файлом рішень попередньої пори)."""
    d = dani()["diyi"]
    o = {}

    def mozhna(k):
        return pora_ in d[k].get("pory", list(PORY))

    vershi = _rechi(m, "верш")
    if mozhna("rybalka") and _spravna(vershi):
        if pora_ != "зима":
            o["rybalka"] = "верші в ужитку"
        elif _spravna(_rechi(m, "жердина для льоду")):
            o["rybalka"] = "верші й жердина для льоду в ужитку"
    if mozhna("petli") and _spravna(_rechi(m, "петлі")):
        o["petli"] = "петлі в ужитку"
    if mozhna("polyuvannia") and _spravna([r for r in _rechi(m, "лук") if r["rich"].lower().startswith("лук")]) and _spravna(_rechi(m, "стріли")):
        o["polyuvannia"] = "лук і стріли в ужитку"
    if mozhna("bort"):
        b = [r for r in _riadky({"selo": m.get("selo"), "dvir_hayny": m.get("dvir_hayny"), "hayna": m.get("hayna"), "geroi": m.get(m.get("geroi", ""))})
             if r[0].strip().lower().startswith("борть") and _kilkist(r[1]) > 0]
        if b:
            o["bort"] = f"борть: {b[0][1]}"
    if mozhna("dalni_luky"):
        import nestachi as NEST
        dal = [nz for lid, nz, k, zak, z in NEST.luky(m) if not zak and (z or re.search(r"дальн|верст", nz))]
        if dal:
            o["dalni_luky"] = "; ".join(dal)
    if mozhna("torh"):
        pp, nn = poperednia(pora_, n)
        f = DR / f"{nn}-{PID[pp]}.json"
        if f.exists():
            r = json.loads(f.read_text(encoding="utf-8"))
            t = [x["shcho"] for x in r.get("inshe", []) if TORH.search(str(x.get("shcho", "")))]
            t += [f"нестача: {x['vybir']}" for x in r.get("nestachi", []) if x.get("vybir") in TORH_NESTACHI]
            if t:
                o["torh"] = f"{f.relative_to(ROOT)}: " + (t[0][:80] + "…" if len(t[0]) > 80 else t[0])
    if mozhna("pasovysko"):
        h = {r[0]: _kilkist(r[1]) for r in m["selo"].get("hudoba", []) if isinstance(r, list) and len(r) >= 2}
        if h.get("вівці", 0) > 0 or h.get("корови", 0) > 0:
            o["pasovysko"] = f"вівці {h.get('вівці', 0):g}, корови {h.get('корови', 0):g}"
    return o


def borzhnyky(m):
    for r in m["selo"].get("borhy", []):
        if isinstance(r, list) and r and str(r[0]).strip().lower().startswith("нам винні"):
            return not re.match(r"\s*(нічого|—|-|0)\s*$", str(r[1]))
    return False


def shans(diyi_):
    s = dani()["shans"]
    d = dani()["diyi"]
    return min(s["baza"] + sum(d[k]["nadbavka"] for k in diyi_), s["stelia"])


def vagy(m, pora_, pohoda, diyi_):
    """[(нагода, вага, чому)] — нагоди, можливі цієї пори, з вагами."""
    o = []
    umovy = dict(diyi_)
    if borzhnyky(m):
        umovy["borzhnyky"] = "у selo.borhy «нам винні»"
    for x in dani()["nahody"]:
        if pora_ not in x["pory"] or not set(x["misiatsi"]) & set(PORY[pora_]):
            continue
        if any(u not in umovy for u in x.get("potribno", [])):
            continue
        if x.get("potribno_odne") and not any(u in umovy for u in x["potribno_odne"]):
            continue
        w, chomu = float(x["vaha"]), [f"база {x['vaha']:g}"]
        for k, mn in x.get("diyi", {}).items():
            if k in diyi_ and mn != 1:
                w *= mn
                chomu.append(f"×{mn:g} {k}")
        for vz, mn in x.get("pohoda", {}).items():
            if pohoda and re.search(vz, pohoda, re.I):
                w *= mn
                chomu.append(f"×{mn:g} погода «{pohoda}»")
                break
        o.append((x, round(w, 3), ", ".join(chomu)))
    return o


# ── команди ──
def kydok(a):
    import kydky_log
    if not a or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_pochatku(a)
    pohoda = (arg(a, "--pohoda") or "").strip()
    if not pohoda:
        sys.exit("--pohoda порожня: погода пори з аркуша року (tools/pora.py дає її сама)")
    zn = znak(pora_, n)
    m = load()
    bulo = nahoda_pory(m, zn)
    if bulo:
        print(f"Нагоду пори {zn} уже кинуто — повтор був би перекиданням. Нічого не змінено.")
        print(opys(bulo))
        return 1
    dy = diyi(m, pora_, n)
    sh = shans(dy)
    vg = vagy(m, pora_, pohoda, dy)
    seed = int(arg(a, "--seed") or secrets.randbits(32))
    rng = random.Random(seed)
    t = kydky_log.start()
    try:
        print(f"Нагода пори — {zn}; seed {seed} (tools/nahoda.py; шанси й ваги — nahody-dani.json, МОДЕЛЬ)")
        print("Що двір робить цієї пори: " + ("; ".join(f"{dani()['diyi'][k]['nazva']} (+{dani()['diyi'][k]['nadbavka']:.0%}: {v})" for k, v in dy.items()) or "нічого понад звичне"))
        s = dani()["shans"]
        print(f"Шанс нагоди: база {s['baza']:.0%} + дії = {sh:.0%} (стеля {s['stelia']:.0%})")
        k1 = rng.random()
        zap = {"pora": zn, "seed": seed, "shans": round(sh, 3), "kydok": round(k1, 3), "diyi": sorted(dy), "pohoda": pohoda}
        if k1 >= sh or not vg:
            print(f"Кидок {k1:.3f} ≥ {sh:.3f} → нагоди цієї пори нема" if vg else f"Кидок {k1:.3f}; можливих нагод цієї пори нема")
            zap["vypalo"] = None
        else:
            suma = sum(w for _, w, _ in vg)
            print(f"Кидок {k1:.3f} < {sh:.3f} → нагода є. Яка (ваги):")
            for x, w, ch in vg:
                print(f"  - {x['nazva']} — {w:g} ({w / suma:.0%}; {ch})")
            k2 = rng.random()
            pid_, vyb = 0.0, vg[-1][0]
            for x, w, _ in vg:
                pid_ += w / suma
                if k2 < pid_:
                    vyb = x
                    break
            misy = [mi for mi in PORY[pora_] if mi in vyb["misiatsi"]]
            mi = misy[int(rng.random() * len(misy))]
            print(f"Кидок {k2:.3f} → {vyb['nazva']}; місяць (кидок з {', '.join(MIS[q] for q in misy)}) → {MIS[mi]}")
            print(f"Що дає: {vyb['daie']}")
            print("Що з нею робити — вирішує персонаж (ключ «nahoda» у файлі рішень пори):")
            for v in vyb["vybory"]:
                print(f"  - {v['id']}: {v['nazva']} — {v['naslidok']}")
            zap.update(vypalo=vyb["id"], nazva=vyb["nazva"], mis=mi, kydok_yaka=round(k2, 3), daie=vyb["daie"])
        zapys_nahod(m).append(zap)
        save(m)
        print("Записано в state/mayno.json → selo.nahody.")
    finally:
        kydky_log.finish(t)
    return 0


def rishennia(a):
    if len(a) < 2 or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_pochatku(a)
    poz = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and not a[i - 1].startswith("--")]
    vid = poz[0] if poz else None
    mis, chomu = arg(a, "--mis"), (arg(a, "--chomu") or "").strip()
    zn = znak(pora_, n)
    m = load()
    e = nahoda_pory(m, zn)
    if not e:
        sys.exit(f"нагоду пори {zn} ще не кидали — спершу tools/pora.py kydky")
    if not e.get("vypalo"):
        sys.exit(f"пори {zn} нагоди не випало — вирішувати нічого")
    if e.get("rishennia"):
        print(f"✓ рішення про нагоду {zn} уже записано — не повторюю: {e['rishennia']['vybir']}")
        return 0
    x = next(q for q in dani()["nahody"] if q["id"] == e["vypalo"])
    v = next((q for q in x["vybory"] if q["id"] == vid), None)
    if not v:
        sys.exit(f"вибору «{vid}» нема (є: {', '.join(q['id'] for q in x['vybory'])})")
    if not (mis and mis.isdigit() and int(mis) in PORY[pora_]):
        sys.exit(f"--mis — місяць пори числом ({PORY[pora_]})")
    if PORY[pora_].index(int(mis)) < PORY[pora_].index(e["mis"]):
        sys.exit(f"--mis {mis}: нагода випала в {MIS[e['mis']]} — рішення не раніше")
    if not chomu:
        sys.exit("--chomu порожнє: чому так — з характеру й становища")
    e["rishennia"] = {"vybir": vid, "nazva": v["nazva"], "naslidok": v["naslidok"], "mis": int(mis), "chomu": chomu}
    if v.get("pravka"):
        e["rishennia"]["pravka"] = v["pravka"]
    save(m)
    print(f"Записано: {zn} — {x['nazva']} → {v['nazva']} ({MIS[int(mis)]}) — {chomu}. Наслідок: {v['naslidok']}")
    if v.get("pravka"):
        pr = v["pravka"]
        print(f"ЗМІНА ДВОРУ: {pr['holovy']} +{pr['skilky']}" + (" (якщо так вийде)" if pr.get("mozhlyvo") else "")
              + f" — руками в mayno.json (selo.hudoba і selo.stado) і в «inshe» з \"nahoda\": \"{e['vypalo']}\"")
    return 0


def opys(e):
    if not e.get("vypalo"):
        return f"- {e['pora']}: нагоди нема (кидок {e['kydok']} ≥ {e['shans']})"
    s = f"- {e['pora']}: {e['nazva']} ({MIS[e['mis']]}; кидок {e['kydok']} < {e['shans']}) — {e['daie']}"
    r = e.get("rishennia")
    return s + (f"\n    рішення: {r['nazva']} ({MIS[r['mis']]}) — {r['chomu']}" if r else "\n    рішення: ще нема")


def pokaz_diyi(a):
    if not a or a[0] not in PORY:
        sys.exit(__doc__)
    pora_, n = a[0], rik_pochatku(a)
    m = load()
    dy = diyi(m, pora_, n)
    print(f"Що двір робить: {znak(pora_, n)}")
    for k, v in dy.items():
        print(f"- {dani()['diyi'][k]['nazva']} (+{dani()['diyi'][k]['nadbavka']:.0%}): {v}")
    print(f"Шанс нагоди: {shans(dy):.0%}")
    vg = vagy(m, pora_, arg(a, "--pohoda") or "", dy)
    suma = sum(w for _, w, _ in vg) or 1
    for x, w, ch in vg:
        print(f"  - {x['nazva']} — {w:g} ({w / suma:.0%}; {ch})")
    return 0


def stan():
    m = load()
    pp = m["selo"].get("nahody", {}).get("pory", [])
    print("Нагоди пори:" if pp else "Нагод ще не кидали.")
    for e in pp:
        print(opys(e))
    return 0


def ryadok_kydka(zn):
    if not FK.exists():
        return None
    for i, l in enumerate(FK.read_text(encoding="utf-8").splitlines(), 1):
        if l.startswith(f"Нагода пори — {zn};"):
            return i
    return None


def perevir(m=None):
    """Помилки в selo.nahody: невідома нагода, рішення без вибору чи причини (для tools/pora.py)."""
    m = m or load()
    pom = []
    ids = {x["id"]: x for x in dani()["nahody"]}
    zapysani = m.get("znos", {}).get("zapysani_pory", [])
    for e in m["selo"].get("nahody", {}).get("pory", []):
        if e.get("vypalo") and not e.get("rishennia") and e["pora"] in zapysani:
            pom.append(f"{e['pora']}: пору записано, а що зробили з нагодою «{e.get('nazva')}» — ні (ключ «nahoda» у файлі рішень)")
        if e.get("vypalo") and e["vypalo"] not in ids:
            pom.append(f"{e['pora']}: нагоди «{e['vypalo']}» нема в nahody-dani.json")
        r = e.get("rishennia")
        if r and (r.get("vybir") not in {v["id"] for v in ids.get(e.get("vypalo"), {}).get("vybory", [])} or not str(r.get("chomu", "")).strip()):
            pom.append(f"{e['pora']}: рішення про нагоду без відомого вибору чи причини")
    return pom


def main(a):
    if not a:
        print(__doc__)
        return 2
    k = {"kydok": kydok, "rishennia": rishennia, "diyi": pokaz_diyi}.get(a[0])
    if k:
        return k(a[1:])
    if a[0] == "stan":
        return stan()
    if a[0] == "perevir":
        p = perevir()
        print("\n".join(p) if p else "Нагоди — гаразд")
        return 1 if p else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
