#!/usr/bin/env python3
"""Будова й розбудова двору — частина рушія ядра (задача «Будівництво в рушії симуляції», 14.12.2026).

Дослідження: doslidzhennya/budova.md (руки за місяцями, вік будівель, дах, толока, правило §7);
перелік робіт і норми на одиницю — doslidzhennya/rozbudova.md. Дані: doslidzhennya/yadro/budova-dani.json.
Стан: state/mayno.json → rozbudova (ruky, budivli — єдине місце будівель, materialy, materialy_pryznacheno, proekty, pory, toloka_borhy).
Руки — з віку й здоров'я людей (lyudy.json, zdorovya.json); толока — з дворів села (selo.dvory.riadky).

  python3 tools/yadro.py budova plan <пора> --rik N [--pohoda "…"] [--stan-z "«літо» 385"]
      — що двір мусить і може будувати цієї пори; нічого не пише.
        --stan-z: знос, зерно, сіно й тиск — зі знімка тієї пори (перевірка на минулих порах).
  python3 tools/yadro.py budova zrobyty <id> --pora P --rik N --ld X [--toloka L --dniv D] [--na <id>] [--ponad "чому"]
      — записати зроблене (не більше вільних рук пори; --ponad — лише з причиною): л-д у проєкт; заготівля додає матеріал; готовий проєкт піднімає знос,
        оновлює будівлю чи додає нову; харч толоки — з комори, борг толоки — у rozbudova.toloka_borhy.
  python3 tools/yadro.py budova ne <пора> --rik N --chomu "…"   — назване рішення не будувати цієї пори
  python3 tools/yadro.py budova stan        — руки, будівлі з віком, матеріал, незакінчене, борги толоки
  python3 tools/budova.py toloka <id> --pora P --rik N --klyche "…"|громада   — КИДОК: хто з дворів села прийшов на толоку

Рушій нічого не будує сам: друкує «ТРЕБА», «МОЖНА» й тиск; що робити — вирішує персонаж (budova.md §7 п. 5).
Пора «pora» в yadro.py друкує той самий розділ («── Будова й розбудова пори ──») і кладе ТРЕБА в тиск.
"""
import json, pathlib, random, re, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402  спільний календар (пори, місяці, вік)

ROOT = pathlib.Path(__file__).resolve().parent.parent
FD = ROOT / "doslidzhennya" / "yadro" / "budova-dani.json"
FM = ROOT / "state" / "mayno.json"
FST = ROOT / "state" / "stosunky.json"
FTS = ROOT / "state" / "tsili.md"
PORY = kalendar.PORY
MIS = kalendar.MIS
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def Y():
    import yadro  # пізно: yadro імпортує budova
    return yadro


def dani():
    return json.loads(FD.read_text(encoding="utf-8"))


def rb(m):
    return m.get("rozbudova") or {}


def kom(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",") if isinstance(x, float) else str(x)


def ym(s):
    """«385-11» → (385, 11)."""
    a, b = str(s).split("-")
    return int(a), int(b)


_LY, _ZD = {}, {}


def lyudy_i_zdorovya():
    """({ім'я: запис lyudy.json}, {ім'я: запис zdorovya.json → lyudy}) — читається раз за запуск."""
    if not _LY:
        _LY.update({p["imya"]: p for p in json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))["lyudy"]})
        fz = ROOT / "state" / "zdorovya.json"
        if fz.exists():
            _ZD.update(json.loads(fz.read_text(encoding="utf-8")).get("lyudy", {}))
    return _LY, _ZD


def k_misiatsia(rik, mis):
    """Номер пори (як zdorovya.indeks) для календарного місяця: осінь N = 4N, зима N/N+1 = 4N+1, весна = 4N+2, літо = 4N+3."""
    pora_ = next(p for p, ms in PORY.items() if mis in ms)
    i = list(PORY).index(pora_)
    if pora_ == "осінь":
        return 4 * rik + i
    if pora_ == "зима":
        return 4 * (rik if mis == 12 else rik - 1) + i
    return 4 * (rik - 1) + i


def chastka(imya, d, rik, mis):
    """(частка повного дня, чому) з віку, смерті й здоров'я (budova-dani.json → ruky; budova.md §2.1)."""
    ly, zd = lyudy_i_zdorovya()
    rr = d["ruky"]
    p = ly.get(imya)
    if not p:
        return 0.0, "нема в lyudy.json"
    pom, pmis = p.get("pom"), p.get("pom_mis") or 12
    if pom and (rik, mis) > (pom, pmis):
        return 0.0, f"помер ({MIS.get(pmis, '')} {pom})"
    nar, nmis = p.get("nar"), p.get("mis") or 1
    if nar is None:
        ch, chomu = 1.0, ["рік народження невідомий"]
    else:
        vik_ = rik - nar - (1 if mis < nmis else 0)
        ch = next((c for v, c in reversed(rr["chastka_za_vikom"]) if vik_ >= v), 0.0)
        chomu = [f"{vik_} р."]
    h = zd.get(imya, {})
    if h.get("mitsnist") == "кволий":
        ch *= rr["kvolyi"]
        chomu.append("кволий змалку")
    elif h.get("mitsnist") == "дужий":
        ch *= rr["dughyi"]
    khr = [l for l, v in h.get("linii", {}).items() if v.get("khronichna")]
    if khr:
        ch *= rr["khronichna"]
        chomu.append("хронічне: " + ", ".join(khr))
    k = k_misiatsia(rik, mis)
    hv = [o for o in h.get("oznaky", []) if o.get("k") in (k, k - 1)]
    mn, shcho = 1.0, ""
    for o in hv:
        x = (rr["tyazhko_tsiiei_pory"] if o.get("vazhkist") == "тяжко" else rr["lehko_tsiiei_pory"]) if o["k"] == k \
            else (rr["tyazhko_mynuloi_pory"] if o.get("vazhkist") == "тяжко" else 1.0)
        if x < mn:
            mn, shcho = x, f"{o.get('shcho', 'хворів')} ({o.get('koly', '')})"
    if mn < 1.0:
        ch *= mn
        chomu.append(shcho)
    if pom and (rik, mis) == (pom, pmis):
        ch *= rr["misiats_smerti"]
        chomu.append("місяць смерті")
    return round(ch, 2), ", ".join(chomu)


def ruky(m, d, rik, mis):
    """[(хто, роль, л-д за місяць, частка, чому)] — люди двору (rozbudova.ruky), живі в цьому місяці;
    частку дня рушій рахує з віку й здоров'я (chastka)."""
    out = []
    for r in rb(m).get("ruky", []):
        if r.get("do") and (rik, mis) > ym(r["do"]):
            continue
        if r.get("vid") and (rik, mis) < ym(r["vid"]):
            continue
        ch, chomu = chastka(r["hto"], d, rik, mis)
        if ch > 0:
            out.append((r["hto"], r["rol"], ch * d["dni_na_misiats"][str(mis)], ch, chomu))
    return out


def ekv_hayny(m, d):
    """ВРХ-екв худоби Гайниного двору (dvir_hayny.maino) — доглядають ті самі руки."""
    z = d["zvychaina_robota"].get("dvir_hayny_ekv", {})
    s = 0.0
    for r in m.get("dvir_hayny", {}).get("maino", []):
        n = Y().chyslo(str(r[1])) or 0
        k = next((k for k in z if not k.startswith("_") and r[0].startswith(k)), None)
        if k:
            s += n * z[k]
    return s


def drova_na_rik():
    y = json.loads(Y().FY.read_text(encoding="utf-8"))
    return next(z for z in y["zapasy"] if z["id"] == "drova")["vytrata"]["razom_na_rik"]


def tupa_sokyra(m, zn, d):
    g = zn.get("instrument")
    return d["zvychaina_robota"]["tupa_sokyra"] if g is not None and g <= 4 else 1.0


def zvychaina(m, d, rik, mis, zn, druha=False):
    """{складова: л-д} звичайної роботи двору за місяць (budova.md §2.2)."""
    z = d["zvychaina_robota"]
    dil = m["selo"].get("dilianky", {})
    smuhy = sum(s.get("chastka", 1.0) for s in dil.get("smuhy", []))
    import nestachi
    kopytsi = nestachi.sinokis(m)  # ті самі копиці, що й урожай лук: закинутої не косять
    ekv = Y().vrkh_ekv(m, rik, mis)[0] + ekv_hayny(m, d)
    out = {"поле": smuhy * z["pole_na_smuhu"][str(mis)],
           "сіно": kopytsi * z["sino_ld_na_kopytsiu"] * z["sino_rozklad"].get(str(mis), 0),
           "худоба": ekv * (z["hudoba_stiilo_na_ekv"] if mis in z["stiilovi_misiatsi"] else z["hudoba_pasovyshche_na_ekv"])}
    if mis in z["drova_misiatsi"]:
        rik_dr = drova_na_rik() * (5 / 3 if druha else 1)  # друга піч ≈⅔ (yadro-dani.json → zapasy.drova.prymitka)
        out["дрова"] = rik_dr * z["drova_ld_na_m3"] * tupa_sokyra(m, zn, d) / len(z["drova_misiatsi"])
    dn = d["dni_na_misiats"][str(mis)]
    out["хата"] = z["khata_chastka_hospodyni"] * dn
    if mis in z["moloko_misiatsi"] and Y().doini(m, rik):
        out["хата"] += z["moloko_chastka_hospodyni"] * dn
    return out


def mnozhnyk_pohody(d, pora_, pohoda):
    return next((v for k, v in d["pohoda_nadvori"].items() if not k.startswith("_") and k.split("|")[0] == pora_ and k.split("|")[1] in (pohoda or "")), 1.0)


def vilni(m, d, pora_, misy, roky, pohoda, zn, znak=None, druha=False):
    """{місяць: {"чоловік": вільно, "жінка": вільно}} + рядки пояснення + уже вкладене.
    Звичайну роботу розкладено за ролями (budova.md §2.3): хата — на жінок (решта — на чоловіків),
    дрова — на чоловіків, поле, сіно й худоба — порівну за силою [МОДЕЛЬ]."""
    k = mnozhnyk_pohody(d, pora_, pohoda)
    out, ryad = {}, []
    for mi in misy:
        rr = ruky(m, d, roky[mi], mi)
        cap = {"чоловік": sum(x[2] for x in rr if x[1] == "чоловік"), "жінка": sum(x[2] for x in rr if x[1] == "жінка")}
        zv = zvychaina(m, d, roky[mi], mi, zn, druha)
        zal = dict(cap)

        def vziaty(rol, x):
            inshyi = "жінка" if rol == "чоловік" else "чоловік"
            a_ = min(x, max(zal[rol], 0))
            zal[rol] -= a_
            zal[inshyi] -= x - a_

        vziaty("жінка", zv["хата"])
        vziaty("чоловік", zv.get("дрова", 0))
        spilne = zv["поле"] + zv["сіно"] + zv["худоба"]
        pos = {r_: max(v, 0) for r_, v in zal.items()}
        sp = sum(pos.values())
        for r_ in zal:
            zal[r_] -= spilne * (pos[r_] / sp if sp else 0.5)
        vil = {r_: (v * k if v > 0 else v) for r_, v in zal.items()}
        out[mi] = vil
        syla, w, vs = sum(cap.values()), sum(zv.values()), sum(vil.values())
        ryad.append(f"  {MIS[mi]}: руки ≈{syla:.0f} л-д ({', '.join(f"{x[0]} {kom(x[3])}" for x in rr) or 'нікого'}) − звичайна ≈{w:.0f} "
                    f"(поле {zv['поле']:.0f} · сіно {zv['сіно']:.0f} · худоба {zv['худоба']:.0f}"
                    + (f" · дрова {zv['дрова']:.0f}" if "дрова" in zv else "") + f" · хата {zv['хата']:.0f})"
                    + (f" → вільно ≈{vs:.0f} (чоловічих {max(vil['чоловік'], 0):.0f}, жіночих {max(vil['жінка'], 0):.0f})" if vs >= 0 else f" → БРАКУЄ ≈{-vs:.0f}"))
    if k != 1.0:
        ryad.append(f"  погода «{pohoda}»: вільні дні надворі ×{kom(k)}")
    vzhe = rb(m).get("pory", {}).get(znak, {}) if znak else {}
    if vzhe.get("ld"):
        ryad.append(f"  уже вкладено в будову цієї пори: {kom(float(vzhe['ld']))} л-д")
    return out, ryad, vzhe


def zniaty_vkladene(pul, misy, vzhe):
    """Відняти з пулу рук те, що вже записано в будову цієї пори (за ролями; старі записи — без ролі)."""
    po_roliakh = vzhe.get("rol", {})
    for r_, x in po_roliakh.items():
        vziaty_ruky(pul, misy, r_, x)
    rest = vzhe.get("ld", 0) - sum(po_roliakh.values())
    if rest > 0.01:
        vziaty_ruky(pul, misy, None, rest)


def kg_miry():
    """Кг зерна в мірі — з однієї таблиці переведення (tools/poznachky.py → SUCH)."""
    try:
        import poznachky
        return poznachky.SUCH["міра"][0]
    except Exception:
        return 45


def vik(b, rik, pole="rik"):
    x = b.get(pole) if pole != "rik" else b.get("rik")
    return rik - x if isinstance(x, int) else None


def material_stan(m, d, potreba, misy=(), zapas=None, pid=None, pryzn=None):
    """[(ключ, треба, є для цієї роботи, бракує, варіанти)].
    Матеріал, відкладений на іншу роботу (rozbudova.materialy_pryznacheno), сюди не йде.
    «a|b»: той, якого вистачає; інакше той, що можна заготувати цієї пори; інакше той, що вже почато; інакше перший.
    zapas — залишок після попередніх проєктів."""
    ye = rb(m).get("materialy", {}) if zapas is None else zapas
    pz = rb(m).get("materialy_pryznacheno", {}) if pryzn is None else pryzn

    def dost(v):
        return max(ye.get(v, 0) - sum(n for k, n in pz.get(v, {}).items() if k != pid), 0)

    out = []
    for kl, n in (potreba or {}).items():
        vary = kl.split("|")
        vyb = (next((v for v in vary if dost(v) >= n), None)
               or next((v for v in vary if set(d["materialy"][v]["misiatsi"]) & set(misy)), None)
               or (max(vary, key=dost) if any(dost(v) for v in vary) else None)
               or vary[0])
        out.append((vyb, n, dost(vyb), max(n - dost(vyb), 0), vary))
    return out


def vidkladeno_inshym(m, kl, pid, pryzn=None):
    """[(id роботи, скільки)] — матеріал kl, відкладений на інші роботи."""
    pz = rb(m).get("materialy_pryznacheno", {}) if pryzn is None else pryzn
    return [(k, n) for k, n in pz.get(kl, {}).items() if k != pid and n]


def vikno(p_mis, misy):
    zaraz = [mi for mi in misy if mi in p_mis]
    if zaraz:
        return zaraz, "зараз: " + ", ".join(MIS[mi] for mi in zaraz)
    mi = misy[-1]
    for _ in range(12):
        mi = mi % 12 + 1
        if mi in p_mis:
            return [], "найближче — " + MIS[mi]
    return [], "—"


def tsil_tekst():
    t = FTS.read_text(encoding="utf-8") if FTS.exists() else ""
    i = t.find("## ВЕЛИКА ЦІЛЬ ОПОВІДАЧА")
    return t[i:i + 1500].lower() if i >= 0 else ""


TRYHERY = ("znos", "znos_nyzhche", "vik_stovpiv", "vik_dakhu", "nedokryto", "tysk", "psuvannia", "tsil", "vik_budivli", "holodna", "nema", "pohana")


def tryher(p, m, d, y, zn, rik, pora_, tysk, kom_):
    """Причина зі стану, чому проєкт зараз на столі, або None (budova.md §6)."""
    bud = rb(m).get("budivli", {})
    porih = {g["id"]: g["porih"] for g in y["znos"]["hrupy"]}
    for t in p.get("tryhery", []):
        (kl, v), = t.items()
        if kl == "znos" and zn.get(v) is not None and zn[v] <= porih[v]:
            return f"знос {v} {kom(zn[v])} ≤ {porih[v]}"
        if kl == "znos_nyzhche" and zn.get(v[0]) is not None and zn[v[0]] <= v[1]:
            return f"знос {v[0]} {kom(zn[v[0]])} ≤ {v[1]}: латка вже не рятує"
        if kl == "vik_stovpiv" and v in bud:
            a = rik - (bud[v].get("stovpy_rik") or bud[v].get("rik") or rik)
            if a >= d["vik"]["stovpy_mezha"]:
                return f"стовпам {bud[v]['nazva']} {a} р. (межа {d['vik']['stovpy_mezha']})"
        if kl == "vik_dakhu" and v in bud and isinstance(bud[v].get("dakh_rik"), int):
            a = rik - bud[v]["dakh_rik"]
            mezha = d["vik"]["dakh_ocheret_mezha" if bud[v].get("dakh") == "очерет" else "dakh_soloma_mezha"]
            if a >= mezha:
                return f"дахові {bud[v]['nazva']} {a} р. ({bud[v].get('dakh')}, межа {mezha})"
        if kl == "nedokryto" and bud.get(v, {}).get("nedokryto"):
            return f"{bud[v]['nazva']}: {bud[v]['nedokryto']}"
        if kl == "tysk":
            hit = next((x for x in tysk if x.lower().startswith(v) and ("бракує" in x or "СКІНЧИТЬСЯ" in x)), None)
            if hit:
                return "тиск: " + hit[:90]
        if kl == "psuvannia" and pora_ == "осінь":
            x = kom_.get(v, [None])[0]
            if x is None or x > 0:
                return "ріпа з січня гниє −10 % на місяць (yadro-dani.json)"
        if kl == "tsil" and v in tsil_tekst():
            return f"велика ціль оповідача — {v}"
        if kl == "holodna" and bud.get(v, {}).get("holodna_z"):
            b = bud[v]
            kin = (rik, PORY[pora_][-1])
            pm = ym(b["pidmazano"]) if b.get("pidmazano") else None
            if kin > ym(b["holodna_z"]) and (pm is None or (kin[0] - pm[0]) * 12 + kin[1] - pm[1] >= 12):
                a, mi = ym(b["holodna_z"])
                return f"{b['nazva']}: нетоплена з {MIS[mi]} {a}"
        if kl == "pohana" and bud.get(v, {}).get("stan") == "погана":  # після лиха (tools/lykho.py)
            return f"{bud[v]['nazva']}: {bud[v].get('stan_pro') or 'погана'}"
        if kl == "nema" and v not in bud:
            return p.get("prychyna") or f"{p['nazva']} — нема"
        if kl == "vik_budivli":
            b, n = v
            a = vik(bud.get(b, {}), rik)
            if a is not None and a >= n:
                return f"{bud[b]['nazva']}: {a} р."
    return None


def zroblenyi(p, m):
    nb = p.get("efekt", {}).get("nova_budivlia")
    return bool(nb and nb["id"] in rb(m).get("budivli", {}))


def rol_proektu(p):
    """Чиї руки потрібні: «чоловік», «жінка» або None (будь-чиї / мішані)."""
    kh = p.get("khto", "")
    if kh.startswith("чоловік") and "жінк" not in kh:
        return "чоловік"
    if kh.startswith("жінка") and "чоловік" not in kh:
        return "жінка"
    return None


def vziaty_ruky(pul, zaraz, rol, x, kudy=None):
    """Скільки л-д вдалося взяти з пулу (по місяцях вікна, лише потрібної ролі); пул зменшується.
    kudy — {роль: взято}, якщо треба знати, чиї руки пішли."""
    vziato = 0.0
    for mi in zaraz:
        for r_ in ([rol] if rol else ["чоловік", "жінка"]):
            t = min(max(pul[mi][r_], 0), x - vziato)
            pul[mi][r_] -= t
            vziato += t
            if kudy is not None and t:
                kudy[r_] = round(kudy.get(r_, 0) + t, 2)
    return vziato


def plan(m, y, pora_, misy, roky, pohoda, zn, tysk_vkh, kom_, znak=None, druha=False, zbir=None, tykho=False):
    """Друкує розділ будови; вертає рядки, що йдуть у тиск пори.
    ТРЕБА рахується наростом: кожна наступна робота бере руки й матеріал, що лишились після попередніх;
    руки й матеріал забирає лише та, що вміщається в руки цієї пори (велика, що не вміщається, не відбирає їх у дрібних).
    zbir — список, куди скласти роботи для сторінки двору (dvir_plan.py); tykho — нічого не друкувати."""
    d = dani()
    pr_ = (lambda *x: None) if tykho else print
    if "rozbudova" not in m:
        pr_("\n── Будова й розбудова пори ──\n(нема state/mayno.json → rozbudova — рушій будови вимкнено)")
        return []
    rik = roky[misy[-1]]
    vil, ryad, vzhe = vilni(m, d, pora_, misy, roky, pohoda, zn, znak, druha)
    pul = {mi: dict(v) for mi, v in vil.items()}
    zniaty_vkladene(pul, misy, vzhe)
    pr_("\n── Будова й розбудова пори (budova.md §7; рішення — за персонажем) ──")
    pr_("Руки двору за місяцями [МОДЕЛЬ]:")
    pr_("\n".join(ryad))
    vsogo = sum(max(v, 0) for mv in pul.values() for v in mv.values())
    pr_(f"  Разом вільних рук пори ≈{vsogo:.0f} л-д.")
    tysk, bud = [], rb(m).get("budivli", {})
    brak_mis = [(mi, -sum(v.values())) for mi, v in vil.items() if sum(v.values()) < -0.5]
    if brak_mis:
        tysk.append("будова: рук бракує навіть на звичайну роботу — " + ", ".join(f"{MIS[mi]} ≈{x:.0f} л-д" for mi, x in brak_mis)
                    + ": толока родини (Дагамундів двір), наймит за зерно чи щось відкласти — вирішує персонаж")
    vr = []
    for bid, b in bud.items():
        if b.get("dvir") == "hromada":
            continue
        a, a_st = vik(b, rik), (rik - b["stovpy_rik"]) if isinstance(b.get("stovpy_rik"), int) else vik(b, rik)
        s = f"{b['nazva']} {a} р." if a is not None else f"{b['nazva']} (рік [?])"
        if isinstance(b.get("dakh_rik"), int):
            s += f", дах ({b.get('dakh', '?')}) {rik - b['dakh_rik']} р."
        if b.get("holodna_z"):
            s += f", нетоплена з {b['holodna_z']}"
        vr.append(s)
        if b.get("stovpy") and a_st is not None and d["vik"]["stovpy_oznaka"] <= a_st < d["vik"]["stovpy_mezha"]:
            tysk.append(f"будова: {b['nazva']} — стовпам {a_st} р.: ОЗНАКИ (двері заїдають, стіна відходить, кроква просіла) — до межі {d['vik']['stovpy_mezha'] - a_st} р.")
    pr_("Будівлі: " + "; ".join(vr))
    treba, mozhna, nap, suma = [], [], [], [0, 0]
    zapas = dict(rb(m).get("materialy", {}))
    pryzn = json.loads(json.dumps(rb(m).get("materialy_pryznacheno", {})))
    dr = kom_.get("drova", [None])[0]
    dr = dr if dr is not None else 0.0
    tysk_slova = list(tysk_vkh)
    proekty = sorted((p for p in d["proekty"] if p["typ"] != "zahotivlia"), key=lambda p: p["typ"] != "remont")
    for p in proekty:
        if zroblenyi(p, m):
            continue
        chomu = tryher(p, m, d, y, zn, rik, pora_, tysk_slova, kom_)
        if not chomu:
            continue
        remont = p["typ"] == "remont"
        zaraz, vk = vikno(p["misiatsi"], misy)
        a, b = p["ld"]
        mat = material_stan(m, d, p.get("material"), misy, zapas, p["id"], pryzn)
        ms, mat_pizno, z_ld = [], False, 0.0
        for kl, n, ye, brak, vary in mat:
            nz = d["materialy"][kl]["nazva"]
            alt = " (або " + " / ".join(d["materialy"][v]["nazva"] for v in vary if v != kl) + ")" if len(vary) > 1 else ""
            korm = "; солома — ще й корм і паливо кінця зими (budova.md §4)" if kl == "солома_м2" else ""
            insh = vidkladeno_inshym(m, kl, p["id"], pryzn)
            vidk = ("; " + ", ".join(f"{kom(float(x))} відкладено на «{next((q['nazva'] for q in d['proekty'] if q['id'] == k), k)}»" for k, x in insh)
                    + " — взяти звідти може лише рішення персонажа") if insh and brak else ""
            if brak:
                zah = d["materialy"][kl]
                ld_z = brak / zah["na_ld"]
                z_zaraz = [mi for mi in misy if mi in zah["misiatsi"]]
                ms.append(f"бракує {nz} {kom(float(brak))}{alt} — заготувати ≈{ld_z:.0f} л-д ({', '.join(MIS[x] for x in zah['misiatsi'])}; {zah['de']}){korm}{vidk}")
                if z_zaraz and remont:
                    nap.append(f"будова: НАПЕРЕД — {nz} на «{p['nazva']}»: ≈{ld_z:.0f} л-д зараз ({', '.join(MIS[x] for x in z_zaraz)}; заготовляють лише {', '.join(MIS[x] for x in zah['misiatsi'])})")
                    z_ld += ld_z
                elif not z_zaraz:
                    mat_pizno = True
            else:
                ms.append(f"{nz} є ({kom(float(ye))}){korm}")
        if p.get("drova_m3"):
            if dr < p["drova_m3"]:
                ms.append(f"дров {kom(float(p['drova_m3']))} м³ — у коморі ≈{kom(float(max(dr, 0)))}: бракує")
            else:
                ms.append(f"дров {kom(float(p['drova_m3']))} м³ є")
        tol = p.get("toloka")
        kh_kg = 0.0
        if tol:
            l0, l1 = tol["liudei"]
            kh = (l0 + l1) / 2 * tol["dniv"] * d["toloka"]["kharch_miry_na_ld"]
            kh_kg = kh * kg_miry()
            ts = f"; толока {l0}–{l1} людей × {tol['dniv']} дні (харч ≈{kom(kh)} міри ≈ {kh_kg:.0f} кг зерна; кого кликати — рішення, скільки прийде — budova.py toloka)"
        else:
            ts = ""
        rol = rol_proektu(p)
        rs = {"чоловік": "чоловічих", "жінка": "жіночих"}.get(rol, "будь-чиїх")
        vmishch = False
        if zaraz and mat_pizno:
            vm = "чекає матеріалу (цієї пори його не заготуєш)"
        elif zaraz:
            probnyi = {mi: dict(v) for mi, v in pul.items()}
            vz = vziaty_ruky(probnyi, zaraz, rol, a + z_ld)
            if vz >= a + z_ld - 0.01:
                vmishch = True
                vm = ("вміщається у вільні руки" if remont else "вміщається в те, що лишиться після ТРЕБА") + (f" (з заготівлею ≈{a + z_ld:.0f})" if z_ld else "")
            else:
                vm = (f"не вміщається: {rs} рук лишилось ≈{kom(round(vz, 1))} з ≈{kom(round(a + z_ld, 1))}" + ("; лише з толокою" if tol else ""))
            if remont and vmishch:  # руки бере лише робота, що вміщається; та, що не вміщається, не відбирає їх у дрібніших
                pul = probnyi
        else:
            vm = "не зараз"
        if remont and vmishch:  # матеріал іде лише на роботу, що справді вміщається
            for kl, n, ye, _, _ in mat:  # зі складу йде лише те, що було доступне цій роботі; решту заготовлять наново
                zapas[kl] = max(zapas.get(kl, 0) - min(n, ye), 0)
                if pryzn.get(kl, {}).get(p["id"]):
                    pryzn[kl][p["id"]] = max(pryzn[kl][p["id"]] - n, 0)
        pz = next((x for x in rb(m).get("proekty", []) if x.get("id") == p["id"] and not x.get("hotovo")), None)
        s = (f"{p['nazva']} — ≈{a}" + (f"–{b}" if b != a else "") + f" л-д ({p['khto']}); {vk}; {vm}{ts}"
             + (f"; почато: {kom(float(pz['ld']))} л-д" if pz else "")
             + (f"\n      матеріал: " + "; ".join(ms) if ms else "")
             + f"\n      чому: {chomu}. Дасть: {p['dae']}." + (f" Не робити: {p['yakshcho_ni']}." if p.get("yakshcho_ni") and p["yakshcho_ni"] != "—" else ""))
        if p.get("abo"):
            s += f"\n      це одне з: {p['abo']} — що саме, вирішує персонаж"
        if zbir is not None:
            zbir.append({"id": p["id"], "nazva": p["nazva"], "status": "треба" if remont else "можна", "ld": [a, b],
                         "toloka": tol, "kharch_kg": round(kh_kg), "koly": vk, "vm": vm, "chomu": chomu, "dae": p["dae"],
                         "yakshcho_ni": p.get("yakshcho_ni", "—"), "material": ms, "hromada": bool(p.get("hromada")),
                         "abo": p.get("abo"), "pochato": pz["ld"] if pz else 0, "mapa": p.get("mapa", {})})
        if remont:
            treba.append(s)
            if zaraz and not mat_pizno:
                suma[0] += a
                suma[1] += b
                tysk.append(f"будова: ТРЕБА {p['nazva']} — ≈{a}" + (f"–{b}" if b != a else "") + f" л-д; {vm}"
                            + ("; матеріалу бракує" if any(x[3] for x in mat) else "")
                            + (f" (це дія на «{chomu.split(' ')[1]}» зі зносу вище)" if chomu.startswith("знос ") else ""))
        else:
            if p.get("hromada"):
                s += "\n      спільне: потрібна згода громади на зборах"
            mozhna.append(s)
    pr_("ТРЕБА (знос, вік, недокрите; кожне наступне — з того, що лишилось після тих, що вміщаються):")
    pr_("\n".join(f"  - {s}" for s in treba) if treba else "  нема")
    if suma[0]:
        pr_(f"  Разом ТРЕБА зараз ≈{suma[0]}–{suma[1]} л-д (без заготівлі й толоки) з вільних ≈{vsogo:.0f}.")
        if suma[0] > vsogo:
            tysk.append(f"будова: ТРЕБА ≈{suma[0]}–{suma[1]} л-д, а вільних рук ≈{vsogo:.0f} — усього не зробити: що відкласти, кого кликати (толока, наймит) — вирішує персонаж")
    pr_("МОЖНА (розвиток, коли є причина в стані):")
    pr_("\n".join(f"  - {s}" for s in mozhna) if mozhna else "  нема")
    tysk += nap
    pr = [x for x in rb(m).get("proekty", []) if not x.get("hotovo")]
    if pr:
        pr_("Незакінчене: " + "; ".join(f"{x['id']} {kom(float(x['ld']))} л-д" for x in pr))
    bor = [x for x in rb(m).get("toloka_borhy", []) if not x.get("viddano")]
    if bor:
        pr_("Борги толоки (віддати днем на їхній толоці): " + "; ".join(f"{x['komu']} {x['dniv']} д." for x in bor))
    if treba and not tykho:
        pr_("Після рішення в розділі: `yadro.py budova zrobyty <id> …` (зроблене) або `yadro.py budova ne <пора> --rik N --chomu \"…\"`"
            " (вирішили не будувати), а тоді вже `pora … --zapysaty`.")
    return tysk


# ── запис і кидок ──
def arg(a, k, typ=str, default=None):
    return typ(a[a.index(k) + 1]) if k in a and a.index(k) + 1 < len(a) else default


def zapysaty_m(m):
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def zrobyty(a):
    if not a or "--pora" not in a or "--rik" not in a or "--ld" not in a:
        sys.exit("budova zrobyty <id> --pora P --rik N --ld X [--toloka L --dniv D] [--na <id роботи>] [--pohoda \"…\"] [--ponad \"чому\"]")
    pid, pora_, ld = a[0], arg(a, "--pora"), arg(a, "--ld", float)
    d = dani()
    p = next((x for x in d["proekty"] if x["id"] == pid), None)
    if not p:
        sys.exit("нема проєкту " + pid + "; є: " + ", ".join(x["id"] for x in d["proekty"]))
    y, m = Y().load()
    if "rozbudova" not in m:
        sys.exit("нема state/mayno.json → rozbudova")
    import novynky
    znak = Y().znak_pory(pora_, a)
    zk = novynky.potribna_sproba(m, p, znak)
    if zk:
        sys.exit(f"«{p['nazva']}»: {zk}")
    rik = int(re.match(r"\d+", arg(a, "--rik")).group())
    r = m["rozbudova"]
    misy_p = PORY.get(pora_, [])
    vikno_p = d["materialy"][p["material"]]["misiatsi"] if p["typ"] == "zahotivlia" else p.get("misiatsi", [])
    if misy_p and not set(misy_p) & set(vikno_p):
        print(f"!!! Увага: «{p['nazva']}» роблять у {', '.join(MIS[x] for x in vikno_p)}, а пишеш «{pora_}» — перевір, чи так у розділі.")
    if p["typ"] != "zahotivlia":
        brak = [(k_, b_) for k_, _, _, b_, _ in material_stan(m, d, p.get("material"), misy_p, None, pid) if b_]
        if brak:
            sys.exit("!!! Бракує матеріалу: " + "; ".join(f"{d['materialy'][k_]['nazva']} {kom(float(b_))}" for k_, b_ in brak)
                     + " — спершу заготівля (zah_…); відкладене на іншу роботу (materialy_pryznacheno) сюди не йде. Нічого не записано.")
    # руки: більше, ніж є вільних рук потрібної ролі в місяці роботи цієї пори, записати не можна (budova.md §7 п. 1)
    zapys = r.setdefault("pory", {}).setdefault(znak, {"ld": 0, "roboty": []})
    kudy, ponad = {}, arg(a, "--ponad")
    if misy_p:
        roky = Y().roky_misiaciv(pora_, a, misy_p)
        zn = {g[0]: Y().chyslo(g[1]) for g in m["znos"]["hrupy"]}
        vil, _, _ = vilni(m, d, pora_, misy_p, roky, arg(a, "--pohoda", str, ""), zn)
        pul = {mi: dict(v) for mi, v in vil.items()}
        zniaty_vkladene(pul, misy_p, zapys)
        vikno_r = [mi for mi in misy_p if mi in vikno_p] or misy_p
        rol = rol_proektu(p)
        vz = vziaty_ruky(pul, vikno_r, rol, ld, kudy)
        if vz < ld - 0.01:
            rs = {"чоловік": "чоловічих", "жінка": "жіночих"}.get(rol, "вільних")
            msg = (f"«{p['nazva']}»: {kom(ld)} л-д, а {rs} рук у {', '.join(MIS[x] for x in vikno_r)} лишилось ≈{vz:.1f} "
                   f"(після звичайної роботи й уже записаної будови цієї пори)")
            if not ponad:
                sys.exit("!!! " + msg + ". Нічого не записано. Якщо в розділі справді більше (толока — через --toloka; наймит, ночі) — "
                         "--ponad \"чому\".")
            print("!!! " + msg + f"; записую понад руки: {ponad}")
    zapys["ld"] = round(zapys["ld"] + ld, 2)
    for r_, x in kudy.items():
        zapys.setdefault("rol", {})[r_] = round(zapys.get("rol", {}).get(r_, 0) + x, 2)
    zapys["roboty"].append(f"{pid} {kom(ld)} л-д" + (f" (понад руки: {ponad})" if ponad else ""))
    if p["typ"] == "zahotivlia":
        mt = d["materialy"][p["material"]]
        x = ld * mt["na_ld"]
        r.setdefault("materialy", {})[p["material"]] = round(r.get("materialy", {}).get(p["material"], 0) + x, 2)
        print(f"Заготовлено {mt['nazva']} +{kom(x)} → {kom(float(r['materialy'][p['material']]))}")
        na = arg(a, "--na")
        if na:
            if not any(q["id"] == na for q in d["proekty"]):
                sys.exit("--na: нема роботи " + na)
            pz = r.setdefault("materialy_pryznacheno", {}).setdefault(p["material"], {})
            pz[na] = round(pz.get(na, 0) + x, 2)
            print(f"  відкладено на «{next(q['nazva'] for q in d['proekty'] if q['id'] == na)}»")
        if p["material"] == "солома_м2":
            print(f"  Солома на дах береться з соломи свого врожаю (≈20–25 кг на м²): ≈{x * 0.0225:.2f} т — стільки менше на корм і паливо кінця зими; у розділі сказати [МОДЕЛЬ, budova.md §4]")
        zapysaty_m(m)
        return
    pr = next((x for x in r.setdefault("proekty", []) if x["id"] == pid and not x.get("hotovo")), None)
    if not pr:
        pr = {"id": pid, "nazva": p["nazva"], "ld": 0, "pochato": znak}
        r["proekty"].append(pr)
    tl, dn = arg(a, "--toloka", int, None), arg(a, "--dniv", int, 1)
    ost = r.get("toloka_ostannia", {})
    prysh = ost.get("pryishly") if ost.get("proekt") == pid else None
    if prysh is not None:
        kydok = sum(n for _, n in prysh)
        if tl is None:
            tl = kydok
        elif tl != kydok:
            print(f"!!! Увага: кидок толоки дав {kydok} людей, а пишеш --toloka {tl}. Борги — за кидком; харч — за --toloka.")
    tl = tl or 0
    if tl:
        kh = tl * dn * d["toloka"]["kharch_miry_na_ld"]
        for row in m["selo"]["komora"]:
            if row[0] == "зерно":
                x = Y().chyslo(row[1]) or 0
                row[1] = f"≈{max(x - kh, 0):.2f} міра".replace(".", ",")
                row[2] += f" · −{kh:.2f} харч толоки «{p['nazva']}» ({znak})".replace(".", ",")
        for hto, n in (prysh or [["толока (хто — не кинуто)", tl]]):
            r.setdefault("toloka_borhy", []).append({"komu": hto, "dniv": n * dn, "za": p["nazva"], "koly": znak})
        r.pop("toloka_ostannia", None)
        pr["ld"] = round(pr["ld"] + tl * dn, 2)
        print(f"Толока: {tl} людей × {dn} д.; харч −{kom(kh)} міри зерна; борги толоки записано")
    pr["ld"] = round(pr["ld"] + ld, 2)
    if pr["ld"] < p["ld"][0]:
        print(f"«{p['nazva']}»: {kom(pr['ld'])} з ≈{p['ld'][0]}–{p['ld'][1]} л-д — не закінчено, переходить у наступну пору")
        zapysaty_m(m)
        return
    mat = material_stan(m, d, p.get("material"), misy_p, None, pid)
    brak = [(kl, b) for kl, _, _, b, _ in mat if b]
    if brak:
        print("!!! Праці досить, але бракує матеріалу: " + "; ".join(f"{d['materialy'][k]['nazva']} {kom(float(b))}" for k, b in brak) + " — проєкт стоїть")
        zapysaty_m(m)
        return
    for kl, n, _, _, _ in mat:
        r["materialy"][kl] = round(r["materialy"][kl] - n, 2)
        pz = r.get("materialy_pryznacheno", {}).get(kl, {})
        if pid in pz:
            pz[pid] = round(max(pz[pid] - n, 0), 2)
            if not pz[pid]:
                del pz[pid]
        if kl in r.get("materialy_pryznacheno", {}) and not r["materialy_pryznacheno"][kl]:
            del r["materialy_pryznacheno"][kl]
    if p.get("drova_m3"):
        for row in m["selo"]["komora"]:
            if row[0] == "дрова":
                x = Y().chyslo(row[1]) or 0
                row[1] = f"≈{max(x - p['drova_m3'], 0):.2f} м³".replace(".", ",")
                row[2] += f" · −{kom(float(p['drova_m3']))} на «{p['nazva']}» ({znak})"
                if x < p["drova_m3"]:
                    print(f"!!! Дров було ≈{kom(float(x))} м³, а треба {kom(float(p['drova_m3']))} — у розділі сказати, чим палили")
    ef = p.get("efekt", {})
    zn = {g[0]: g for g in m["znos"]["hrupy"]}
    for g, v in ef.get("znos", {}).items():
        zn[g][1] = kom(float(v))
    for g, v in ef.get("znos_plius", {}).items():
        b = (Y().chyslo(zn[g][1]) or 0) + v
        cur = Y().chyslo(zn[g][1]) or 0
        zn[g][1] = kom(float(max(cur, min(b, ef.get("znos_max", 10)))))
    if ef.get("budivlia") and p.get("budivlia"):
        for k_, v in ef["budivlia"].items():
            if v == "rik_mis":  # рік-місяць кінця пори, коли зроблено (холодна хата — раз на 12 місяців)
                mk = misy_p[-1] if misy_p else 12
                v = f"{Y().roky_misiaciv(pora_, a, [mk])[mk]}-{mk}"
            r["budivli"][p["budivlia"]][k_] = rik if v == "rik" else v
        if ef["budivlia"].get("dakh") and mat:
            r["budivli"][p["budivlia"]]["dakh"] = mat[0][0].split("_")[0]
    if ef.get("nova_budivlia"):
        nb = dict(ef["nova_budivlia"])
        r["budivli"][nb.pop("id")] = dict(nb, rik=rik)
    pr["hotovo"] = znak
    print(f"Готово: «{p['nazva']}» ({znak}). {p['dae']}")
    zapysaty_m(m)


def dovira(hrom, slovo):
    h = next((x for x in hrom if slovo in x["hto"]), None)
    return max([int(x) for x in re.findall(r"\d", str(h.get("dovira", "1")))] or [1]) if h else 1


def dorosli(riadok):
    mm = re.search(r"(\d+)\s*доросл", str(riadok.get("ruky", "")))
    return int(mm.group(1)) if mm else 1


def toloka(a):
    """КИДОК: хто прийшов на толоку (budova.md §5). Кидок іде по живих дворах села (selo.dvory.riadky), довіра —
    зі stosunky.json → hromada. Пише в rozbudova.toloka_ostannia і journal/kydky.md."""
    sys.path.insert(0, str(ROOT / "tools"))
    import kydky_log
    if not a or "--pora" not in a or "--rik" not in a:
        sys.exit("budova.py toloka <id проєкту> --pora P --rik N --klyche \"Дагамунд,Мерил,…\" | --klyche громада [--mis 7]")
    if "--klyche" not in a:
        sys.exit("Кого кликати — рішення персонажа (budova.md §5): --klyche \"слова з назв дворів через кому\" (mayno.json → selo.dvory.riadky) або «громада» — усіх")
    klyche = [w.strip() for w in arg(a, "--klyche").split(",") if w.strip()]
    d = dani()
    p = next((x for x in d["proekty"] if x["id"] == a[0]), None)
    if not p or not p.get("toloka"):
        sys.exit("проєкт без толоки: " + a[0])
    y, m = Y().load()
    znak = Y().znak_pory(arg(a, "--pora"), a)
    t = d["toloka"]
    hrom = json.loads(FST.read_text(encoding="utf-8")).get("hromada", [])
    riadky = [x for x in m["selo"]["dvory"]["riadky"] if x["n"] not in t["svoi_dvory"]]
    vsi = any(w.lower() == "громада" for w in klyche)
    kandydaty = [x for x in riadky if vsi or any(w.lower()[:max(4, len(w) - 1)] in x["dvir"].lower() for w in klyche)]  # «Мерила» → «Мерили»
    if not kandydaty:
        sys.exit("!!! Жодне слово з --klyche не знайдено в назвах дворів села (selo.dvory.riadky → «dvir»)")
    vynni = {x["komu"] for x in rb(m).get("toloka_borhy", []) if not x.get("viddano")}
    misy_p = PORY.get(arg(a, "--pora"), [0])
    mis0 = arg(a, "--mis", int, next((x for x in misy_p if x in p.get("misiatsi", [])), misy_p[0]))  # місяць роботи в цій порі
    seed = int(time.time())
    r = random.Random(seed)
    log = kydky_log.start()
    print(f"Толока на «{p['nazva']}» ({znak}); кличе: {'усю громаду' if vsi else ', '.join(klyche)}; seed {seed}")
    prysh, vs = [], 0
    for x in kandydaty:
        hto = x["dvir"]
        dor = dorosli(x)
        if dor <= 0:
            print(f"- {hto}: дорослих нема — нікому йти")
            continue
        rid = any(w in hto for w in t["rid_slova"])
        dv = dovira(hrom, t["dovira_dvoriv"].get(str(x["n"]), t["dovira_inshym"]))
        pr = t["imovirnist_rid"] if rid else t["imovirnist_bazova"] + t["imovirnist_na_dovira"] * dv
        if hto in vynni:
            pr += t["plius_yakshcho_my_vynni"]
        pr *= t["mnozhnyk_zhnyva"].get(str(mis0), 1.0)
        k = r.random()
        n = min(t["liudei_vid_rodu"] if rid else t["liudei_vid_dvoru"], dor)
        ok = k < min(pr, 1.0)
        print(f"- {hto} (довіра {dv}" + (", рід" if rid else "") + f"): шанс {kom(min(pr, 1.0))}, кидок {k:.3f} → " + (f"прийшли ({n})" if ok else "не прийшли"))
        if ok:
            prysh.append([hto, n])
            vs += n
    tr = p["toloka"]["liudei"]
    print(f"Разом прийшло {vs} (на «{p['nazva']}» треба {tr[0]}–{tr[1]})" + (" — мало: решту днів робити своїми руками або кликати ще" if vs < tr[0] else ""))
    kydky_log.finish(log)
    m.setdefault("rozbudova", {})["toloka_ostannia"] = {"proekt": p["id"], "koly": znak, "seed": seed, "pryishly": prysh}
    zapysaty_m(m)


def ne(a):
    """Назване рішення не будувати цієї пори (ТРЕБА відкладено) — щоб --zapysaty знав, що будову вирішено."""
    if not a or a[0] not in PORY or "--rik" not in a or "--chomu" not in a:
        sys.exit('budova ne <пора> --rik N --chomu "що вирішили й чому (своїми словами з розділу)"')
    _, m = Y().load()
    if "rozbudova" not in m:
        sys.exit("нема state/mayno.json → rozbudova")
    znak = Y().znak_pory(a[0], a)
    e = m["rozbudova"].setdefault("pory", {}).setdefault(znak, {"ld": 0, "roboty": []})
    e["ne"] = arg(a, "--chomu")
    zapysaty_m(m)
    print(f"Записано: {znak} — будову відкладено: {e['ne']}")


def rishennia_pory(m, znak):
    """Чи записано рішення будови цієї пори (зроблене або назване «не будуємо»)."""
    e = rb(m).get("pory", {}).get(znak) or {}
    return bool(e.get("ld") or e.get("ne"))


def budivli_riadky(m, dvir="ansily"):
    """[[назва, скільки, що відомо]] для сторінки двору — з rozbudova.budivli (єдине місце будівель).
    dvir: «ansily» — двір Ансіли (без «dvir»), «hayny» — Гайнин, «hromada» — спільне."""
    out = []
    for bid, b in rb(m).get("budivli", {}).items():
        if b.get("dvir", "ansily") != dvir:
            continue
        out.append([b.get("riadok", b["nazva"]), str(b.get("kilkist", 1)), b.get("pro", "")])
    return out


def stan(m=None):
    d = dani()
    if m is None:
        _, m = Y().load()
    r = rb(m)
    if not r:
        sys.exit("нема state/mayno.json → rozbudova")
    rik, mis = Y().potochna_data(m) or (0, 0)
    if not rik:
        sys.exit("нема поточної дати (pidsumky_por порожні) — руки рахувати нема від чого")
    print(f"Руки ({MIS.get(mis, '')} {rik}): " + "; ".join(f"{x[0]} ({x[1]}, частка {kom(float(x[3]))}: {x[4]})" for x in ruky(m, d, rik, mis)))
    print(f"Будівлі (вік на {rik}):")
    for bid, b in r.get("budivli", {}).items():
        a = vik(b, rik)
        print(f"- {bid}: {b['nazva']} — " + (f"{a} р." if a is not None else "рік [?]")
              + (f"; дах {b.get('dakh')} з {b['dakh_rik']}" if b.get("dakh_rik") else "") + (f"; недокрито: {b['nedokryto']}" if b.get("nedokryto") else ""))
    print("Матеріал: " + ("; ".join(f"{d['materialy'][k]['nazva']} {kom(float(v))}" for k, v in r.get("materialy", {}).items()) or "нема"))
    for x in r.get("proekty", []):
        print(f"- проєкт {x['id']}: {kom(float(x['ld']))} л-д" + (f", готово {x['hotovo']}" if x.get("hotovo") else ", не закінчено"))
    for x in r.get("toloka_borhy", []):
        print(f"- борг толоки: {x['komu']} {x['dniv']} д. за «{x['za']}» ({x['koly']})" + (" — віддано" if x.get("viddano") else ""))


def perevir(m, y):
    d = dani()
    r = rb(m)
    if not r:
        return
    assert {"ruky", "budivli"} <= set(r), "rozbudova: треба ruky й budivli"
    ly, _ = lyudy_i_zdorovya()
    for x in r["ruky"]:
        assert x["rol"] in ("чоловік", "жінка"), f"rozbudova.ruky: {x}"
        assert x["hto"] in ly, f"rozbudova.ruky: «{x['hto']}» — нема в lyudy.json (руки рахуються з віку й здоров'я)"
        assert "chastka" not in x, f"rozbudova.ruky: {x['hto']} — частку рушій рахує сам (budova-dani.json → ruky), не вписувати"
        for k_ in ("do", "vid"):
            assert not x.get(k_) or re.fullmatch(r"\d{3}-\d{1,2}", str(x[k_])), f"rozbudova.ruky.{k_}: «{x[k_]}» — формат «385-11»"
    for bid, b in r["budivli"].items():
        assert b.get("nazva"), f"rozbudova.budivli.{bid}: нема nazva"
    for p in d["proekty"]:
        for t in p.get("tryhery", []):
            assert set(t) <= set(TRYHERY), f"{p['id']}: невідомий тригер {t} (рушій знає: {', '.join(TRYHERY)})"
    gids = {g["id"] for g in y["znos"]["hrupy"]}
    bids = set(r["budivli"])
    for p in d["proekty"]:
        for kl in (p.get("material") or {}) if isinstance(p.get("material"), dict) else [p.get("material")]:
            for v in kl.split("|"):
                assert v in d["materialy"], f"{p['id']}: матеріал {v}"
        for g in list(p.get("efekt", {}).get("znos", {})) + list(p.get("efekt", {}).get("znos_plius", {})):
            assert g in gids, f"{p['id']}: група зносу {g}"
        if p.get("budivlia"):
            assert p["budivlia"] in bids, f"{p['id']}: будівля {p['budivlia']} не в rozbudova.budivli"
    for k in r.get("materialy", {}):
        assert k in d["materialy"], f"rozbudova.materialy: {k}"
    pids = {p["id"] for p in d["proekty"]}
    for k, v in r.get("materialy_pryznacheno", {}).items():
        assert k in d["materialy"], f"rozbudova.materialy_pryznacheno: {k}"
        for pid, n in v.items():
            assert pid in pids, f"rozbudova.materialy_pryznacheno.{k}: нема роботи {pid}"
        assert sum(v.values()) <= r.get("materialy", {}).get(k, 0) + 0.01, f"rozbudova.materialy_pryznacheno.{k}: відкладено більше, ніж є"
    assert "budivli" not in m.get("selo", {}), "selo.budivli повернулось: будівлі живуть лише в rozbudova.budivli (budova.budivli_riadky)"
    t = d["toloka"]
    ns = {x["n"] for x in m["selo"]["dvory"]["riadky"]}
    for n in [k for k in t["dovira_dvoriv"] if not k.startswith("_")] + [str(x) for x in t["svoi_dvory"]]:
        assert int(n) in ns, f"budova-dani.json → toloka: двору №{n} нема в selo.dvory.riadky"
    for p in d["proekty"]:
        for tr in p.get("tryhery", []):
            if "nema" in tr:
                assert p.get("prychyna"), f"{p['id']}: тригер nema без prychyna"
    assert len(d["dni_na_misiats"]) == 12


# ── план на минулу пору (перевірка рушія на 385–386) ──
def zi_znimka(m, znak):
    """(знос, комора-оверрайд, тиск) зі знімка pidsumky_por[znak] — стан на ПОЧАТОК наступної пори."""
    s = m.get("pidsumky_por", {}).get(znak)
    if not s:
        sys.exit(f"нема знімка {znak}; є: " + ", ".join(m.get("pidsumky_por", {})))
    t = dict(s["tablytsia"])
    obr = {v: k for k, v in Y().ZNOS_KOROTKO.items()}
    zn = {}
    for ch in t.get("Знос (бали 0–10)", "").split(" · "):
        mm = re.match(r"(.+?) (-?[\d,]+)$", ch.strip())
        if mm and mm.group(1) in obr:
            zn[obr[mm.group(1)]] = float(mm.group(2).replace(",", "."))
    return zn, {"zerno": Y().chyslo(t.get("Зерно", "")), "sino": Y().chyslo(t.get("Сіно", ""))}, s.get("tysk_zapysu", [])


def plan_cli(a):
    if not a or a[0] not in PORY or "--rik" not in a:
        sys.exit('budova plan <пора> --rik N [--pohoda "…"] [--stan-z "«літо» 385"]')
    y, m = Y().load()
    pora_ = a[0]
    misy = PORY[pora_]
    roky = Y().roky_misiaciv(pora_, a, misy)
    kom_ = Y().komora(m)
    zn = {r[0]: Y().chyslo(r[1]) for r in m["znos"]["hrupy"]}
    tysk = []
    if "--stan-z" in a:
        zn2, k2, tysk = zi_znimka(m, arg(a, "--stan-z"))
        zn.update(zn2)
        for k_, v in k2.items():
            if v is not None:
                kom_[k_] = [v] + kom_.get(k_, [None, k_, ""])[1:]
        print(f"(стан на початок пори — зі знімка {arg(a, '--stan-z')}: знос " + ", ".join(f"{k} {kom(v)}" for k, v in zn2.items())
              + "; ціль оповідача, будівлі й матеріал — сьогоднішні, не тієї пори)")
    pohoda = arg(a, "--pohoda", str, "")
    tk = plan(m, y, pora_, misy, roky, pohoda, zn, tysk, kom_, Y().znak_pory(pora_, a), "--druha-pich" in a)
    print("\n── Тиск будови ──\n" + ("\n".join("! " + t for t in tk) if tk else "нема"))


def main(a):
    if not a or a[0] not in ("plan", "zrobyty", "stan", "toloka", "ne"):
        print(__doc__)
        sys.exit(2)
    {"plan": lambda: plan_cli(a[1:]), "zrobyty": lambda: zrobyty(a[1:]), "stan": lambda: stan(),
     "toloka": lambda: toloka(a[1:]), "ne": lambda: ne(a[1:])}[a[0]]()


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "tools"))
    main(sys.argv[1:])
