#!/usr/bin/env python3
"""НЕСТАЧА → ДІЯ: варіанти замість «вистачає чи ні» (Ден, 15.12.2026; розбір — doslidzhennya/nestachi-diyi.md).

  python3 tools/nestachi.py vybir <ресурс> <id|ne> --pora P --rik N --mis M --chomu "…" [--perehlyad "<місяць>"] [--nazva "…"]
                                                            — записати вибір персонажа (раз на ресурс і пору)
  python3 tools/nestachi.py stan                            — записані вибори й луки двору

Рушій НЕ вирішує. Коли сіна менше, ніж треба на зиму, або менше цілі на поганий рік (зима + чверть), він друкує
варіанти трьох родів — дотягнути, обміняти/позичити, вкласти — з ціною, ризиком і довгим наслідком; друкує їх
`yadro.py pora` після «Тиску»
(doslidzhennya/yadro/nestachi-dani.json). Персонаж вибирає; «ne» — лише з причиною й місяцем перегляду
(«але це восени» — не відповідь). Без запису `yadro.py pora --zapysaty` пору не запише.

Довгі наслідки, які рахує рушій:
  - nova_luka — кидок трави (dod.py), лука в selo.dilianky.luky з роком; на 4-те літо — нагадування про право на сході;
  - zakynuta_luka — лука знову в сінокосі (знімає «[?]»);
  - oborih — через будову (`budova zrobyty oborih`); коли стоїть, сіно гниє вдвічі менше (yadro.py).
Решта (купити, продати, різати, листя, солома) — числа комори правлять у mayno.json, як і досі; тут — запис рішення.

Добрий хвіст (удача, doslidzhennya/analohy-mekhaniky.md §2.9): коли персонаж вибрав варіант (не «ne»), рушій раз кидає, чи вийшло
краще за очікуване (dobryi_khvist у nestachi-dani.json, 10–15 %), і пише кидок у journal/kydky.md («Добрий хвіст — …»).
Не перекидається: повтор вибору нічого не кидає. Нова лука з добрим хвостом дає копиць ×1,5 (рушій пише сам).
"""
import json, pathlib, random, re, secrets, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FD = ROOT / "doslidzhennya" / "yadro" / "nestachi-dani.json"
FM = ROOT / "state" / "mayno.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def dani():
    return json.loads(FD.read_text(encoding="utf-8"))


def zapys_m(m):
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def luky(m):
    """[(id, назва, копиць або None, закинута?, рік освоєння або None)]"""
    o = []
    for l in m["selo"].get("dilianky", {}).get("luky", []):
        st = str(l.get("stan", ""))
        zak = "[?]" in st or "закинут" in st
        k = l.get("kopytsi")
        o.append((l["id"], l["nazva"], k if isinstance(k, (int, float)) else None, zak, l.get("z_roku")))
    return o


def sinokis(m):
    """Копиць зі своїх лук у звичайне літо (без закинутих)."""
    return sum(k or 0 for _, _, k, zak, _ in luky(m) if not zak)


def tsil(potreba, resurs="sino"):
    return potreba * (1 + dani()["resursy"][resurs]["tsil"]["strakhovka"])


def rishennia(m):
    return m["selo"].setdefault("nestachi", {"_pro": "Вибори персонажа на нестачу (tools/nestachi.py; дані — doslidzhennya/yadro/nestachi-dani.json). Один запис на ресурс і пору.", "rishennia": []})["rishennia"]


def zapysano(m, znak, resurs):
    return [r for r in m["selo"].get("nestachi", {}).get("rishennia", []) if r["pora"] == znak and r["resurs"] == resurs]


def resursy_tysku(tysk):
    """Ресурси, на які в тиску пори треба відповісти вибором (лише ті, що є в даних)."""
    d = dani()["resursy"]
    o = []
    for rid, r in d.items():
        if rid == "zerno":  # з липня їдять нове зерно з перших снопів — це борг звозові, не голод
            tysk = [t for t in tysk if not re.search(r"СКІНЧИТЬСЯ в (лип|серп)\.", t)]
        if any(t.startswith(r["tysk_pochatok"] + ":") and ("бракує" in t or "СКІНЧИТЬСЯ" in t or "поганий рік" in t) for t in tysk):
            o.append(rid)
    return o


def pravo_nahadaty(m, rik):
    d = dani()["resursy"]["sino"]["pravo_luky"]
    o = []
    for lid, nazva, _, zak, z in luky(m):
        if z and not zak:
            n = rik - z + 1
            if n == d["rokiv"]:
                o.append(f"«{nazva}»: {n}-те літо косіння — на сході питання, чия лука ({d['pro']})")
            elif 0 < n < d["rokiv"]:
                o.append(f"«{nazva}»: {n}-те літо косіння (право — з {d['rokiv']}-го, якщо сход визнає)")
    return o


def menu(m, pora_, tysk, budivli=(), rik=None):
    d = dani()
    rody = d["rody"]
    out = []
    for rid in resursy_tysku(tysk):
        r = d["resursy"][rid]
        rjad = []
        for v in r["vybory"]:
            if pora_ not in v["pory"]:
                continue
            if v.get("budova") and v["budova"] in budivli:
                continue
            if v.get("umova") == "zakynuta":
                zak = [n for _, n, _, z, _ in luky(m) if z]
                if not zak:
                    continue
                v = dict(v, nazva=v["nazva"] + ": " + "; ".join(zak))
            rjad.append(v)
        rjad.sort(key=lambda v: ("vklasty", "obminiaty", "dotiahnuty").index(v["rid"]))
        out.append(f"\n── Нестача → дія: {r['nazva']} (вибір персонажа; nestachi-dani.json) ──")
        for v in rjad:
            out.append(f"- [{rody[v['rid']].split(' — ')[0]}] {v['id']}: {v['nazva']}. Ціна: {v['tsina']}. Ризик: {v['ryzyk']}. Наслідок: {v['naslidok']}")
        out.append("- ne: свідомо нічого — лише з причиною за характером і місяцем перегляду (не «потім»)")
        if rid == "sino" and rik:
            out += ["  " + x for x in pravo_nahadaty(m, rik)]
        out.append(f"  Запис: python3 tools/nestachi.py vybir {rid} <id> --pora {pora_} --rik … --mis M --chomu \"…\"  (або ключ «nestachi» у файлі рішень пори)")
    return out


def arg(a, k, default=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else default


def vybir(a):
    if len(a) < 2:
        sys.exit(__doc__)
    rid, vid = a[0], a[1]
    pora_, rik, mis, chomu = arg(a, "--pora"), arg(a, "--rik"), arg(a, "--mis"), (arg(a, "--chomu") or "").strip()
    d = dani()
    if rid not in d["resursy"]:
        sys.exit(f"ресурсу «{rid}» нема в nestachi-dani.json (є: {', '.join(d['resursy'])})")
    if not (pora_ and rik and mis and mis.isdigit()):
        sys.exit("потрібно --pora P --rik N --mis M (місяць числом)")
    if not chomu:
        sys.exit("--chomu порожнє: чому так — з характеру й тиску")
    sys.path.insert(0, str(ROOT / "tools"))
    import yadro as Y
    znak = Y.znak_pory(pora_, ["--rik", rik])
    m = json.loads(FM.read_text(encoding="utf-8"))
    if zapysano(m, znak, rid):
        print(f"✓ вибір «{rid}» для {znak} уже записано — не повторюю: {zapysano(m, znak, rid)[0]['vybir']}")
        return 0
    zap = {"pora": znak, "resurs": rid, "vybir": vid, "mis": int(mis), "chomu": chomu}
    if vid == "ne":
        p = (arg(a, "--perehlyad") or "").strip()
        if not p:
            sys.exit("«ne» — лише з --perehlyad \"<місяць>\": коли персонаж повернеться до цього (Ден: не жити від року до року)")
        zap["perehlyad"] = p
    else:
        v = next((x for x in d["resursy"][rid]["vybory"] if x["id"] == vid), None)
        if not v:
            sys.exit(f"варіанта «{vid}» нема (є: {', '.join(x['id'] for x in d['resursy'][rid]['vybory'])}, ne)")
        if pora_ not in v["pory"]:
            sys.exit(f"«{vid}» — не в цю пору (лише: {', '.join(v['pory'])})")
        zap["rid"] = v["rid"]
        if v.get("budova"):
            bud = m.get("rozbudova", {}).get("budivli", {})
            if v["budova"] not in bud:
                print(f"!!! «{vid}» робиться будовою: python3 tools/yadro.py budova zrobyty {v['budova']} … (тут лише запис вибору)")
        if vid == "nova_luka":
            zap["luka"] = nova_luka(m, v, rik, arg(a, "--nazva"))
        if vid == "zakynuta_luka":
            zap["luky"] = []
            for l in m["selo"]["dilianky"]["luky"]:
                st = str(l.get("stan", ""))
                if "[?]" in st or "закинут" in st:
                    l["stan"] = f"косять знову з {znak} [рішення, nestachi.py]"
                    zap["luky"].append(l["id"])
    if vid != "ne":
        # добрий хвіст — останнім кидком, тоді ж і запис: не перекидається, коли щось вище впало
        zap["dobryi_khvist"] = dobryi_khvist(v, znak, rid, arg(a, "--seed"))
        ef = v.get("dobryi_khvist", {}).get("efekt", {})
        if zap["dobryi_khvist"].get("vyjshlo") and ef.get("kopytsi_mnozhnyk") and zap.get("luka"):
            l = next(x for x in m["selo"]["dilianky"]["luky"] if x["id"] == zap["luka"])
            l["kopytsi"] = round(l["kopytsi"] * ef["kopytsi_mnozhnyk"], 1)
            l["trava"] += f" — добрий хвіст: краща, ніж розвідали (×{ef['kopytsi_mnozhnyk']:g})".replace(".", ",")
    rishennia(m).append(zap)
    zapys_m(m)
    print(f"Записано: {znak} — {rid}: {vid} (міс. {mis}) — {chomu}"
          + (f". Добрий хвіст: {zap['dobryi_khvist']['shcho']}" if zap.get("dobryi_khvist", {}).get("vyjshlo") else ""))
    return 0


def dobryi_khvist(v, znak, rid, seed=None):
    """Кидок «вийшло краще за очікуване» — раз, у журнал кидків. {} — у варіанта хвоста нема."""
    dk = v.get("dobryi_khvist")
    if not dk:
        return {}
    import kydky_log
    seed = int(seed or secrets.randbits(32))
    k = random.Random(seed).random()
    t = kydky_log.start()
    try:
        print(f"Добрий хвіст — {znak}; {rid}: {v['id']}; seed {seed} (tools/nestachi.py; шанс — nestachi-dani.json, МОДЕЛЬ)")
        print(f"Що може вийти: {dk['shcho']} — шанс {dk['shans']:.0%}")
        vyjshlo = k < dk["shans"]
        print(f"Кидок {k:.3f} → " + ("ТАК — вийшло краще за очікуване" if vyjshlo else "ні — як очікували"))
    finally:
        kydky_log.finish(t)
    o = {"shans": dk["shans"], "kydok": round(k, 3), "seed": seed, "vyjshlo": vyjshlo}
    if vyjshlo:
        o["shcho"] = dk["shcho"]
    return o


def nova_luka(m, v, rik, nazva=None):
    k = v["kydok"]
    rik_n = int(re.match(r"\d+", rik).group())
    bulo = sum(1 for l in m["selo"]["dilianky"]["luky"] if l.get("z_roku") == rik_n)
    nazva = nazva or f"нова лука {rik_n}" + (f", {bulo + 1}-а" if bulo else "")
    pyt = f"{k['pytannia']} — «{nazva}», {rik_n}"
    c = [sys.executable, str(ROOT / "tools" / "dod.py"), pyt] + [f"{n}={w}" for n, w in k["varianty"].items()] + ["--chomu", k["chomu"]]
    r = subprocess.run(c, capture_output=True, text=True, cwd=ROOT)
    print(r.stdout.strip())
    vyp = re.search(r"Кидок [\d.]+ → (.+)", r.stdout)
    if r.returncode or not vyp:
        sys.exit("кидок трави не пройшов (dod.py) — луку не записано")
    trava = vyp.group(1).strip()
    lid = f"luka-{rik_n}"
    ye = {l["id"] for l in m["selo"]["dilianky"]["luky"]}
    lid = next(x for x in [lid] + [f"{lid}-{i}" for i in range(2, 99)] if x not in ye)
    m["selo"]["dilianky"]["luky"].append({
        "id": lid, "nazva": nazva, "zvidky": f"освоєна {rik_n} — вибір на нестачу сіна [nestachi.py; кидок трави — journal/kydky.md]",
        "kopytsi": k["kopytsi"][trava], "trava": trava, "z_roku": rik_n,
        "mitka": "МОДЕЛЬ: копиці за кидком трави (nestachi-dani.json)"})
    return lid


def stan():
    m = json.loads(FM.read_text(encoding="utf-8"))
    print("Луки двору:")
    for lid, n, k, zak, z in luky(m):
        print(f"- {n}: {k if k is not None else '[?]'} копиць" + (" — закинута/не записано" if zak else "") + (f" (з {z})" if z else ""))
    print(f"Сінокіс зі своїх лук у звичайне літо ≈{sinokis(m):g} копиць")
    print("Вибори на нестачу:")
    for r in m["selo"].get("nestachi", {}).get("rishennia", []):
        print(f"- {r['pora']} {r['resurs']}: {r['vybir']} (міс. {r['mis']}) — {r['chomu']}" + (f"; перегляд: {r['perehlyad']}" if r.get("perehlyad") else "")
              + (f"; добрий хвіст: {r['dobryi_khvist']['shcho']}" if r.get("dobryi_khvist", {}).get("vyjshlo") else ""))


def main(a):
    if not a:
        print(__doc__)
        return 2
    if a[0] == "vybir":
        return vybir(a[1:])
    if a[0] == "stan":
        return stan()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
