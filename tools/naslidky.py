#!/usr/bin/env python3
"""Наслідки нестачі й брак рук у полі (рішення Дена 29.12.2026: «Помірно»; «Від рук і волів»).

  python3 tools/naslidky.py stan   — що діє зараз: голод, холод, брак сіна з минулої пори; руки й воли в полі по порах

Кубиків тут нема. Нестача, що ЛИШИЛАСЬ після рішень персонажа (selo.nestacha_pory, частка потреби 0…1), б'є НАСТУПНОЇ пори:
  голод  — хвороби (множник голоду з таблиці ознак), смерть до ×1,5, руки до −20 %;
  холод  — кашель, груди й суглоби до ×2, смерть до ×1,2;
  сіно   — навесні слабкі голови можуть упасти, отел і окіт рідші, молодняк гине частіше, молока менше.
Врятувався (виміняв, позичив, нарубав, зарізав) — нестачі нема, і кари нема.
Опори [ДЖЕРЕЛО]: Міннесотський дослід 1944–45 — сила кисті й спини −21 % після 24 тижнів напівголоду (Keys);
Marmot Review 2011 — у холодних хатах хвороб дихання вдвічі більше. Решта чисел — [МОДЕЛЬ].
"""
import json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402

FM = pathlib.Path(__file__).resolve().parent.parent / "state" / "mayno.json"
PORY = list(kalendar.PORY)

SMERT_HOLOD, SMERT_KHOLOD = 0.5, 0.2   # +частка до шансу смерті за повної нестачі
RUKY_HOLOD = 0.2                       # Keys: −21 % сили
KHOLOD_LINII = {"груди": 1.0, "суглоби": 0.5}  # груди ×2 за повного холоду (Marmot)
PADE = {"ВРХ": 0.12, "вівця": 0.15}    # шанс голови впасти навесні за повної нестачі сіна
PADE_SLABKI = 2.0                      # старі (ВРХ 10+, вівці 7+) і торішні — удвічі
OTEL, OKIT, MOLODNIAK, MOLOKO = 0.4, 0.3, 1.0, 0.3
RUKY_ZAPAS = 0.15                       # до 15 % браку рук двір надолужує довшим днем
POLE_PORY = {"осінь": (9, 10), "весна": (3, 4), "літо": (7, 8)}


def chastka(m, znak, zid):
    """Яка частка потреби пори лишилась незакрита (0…1); старі записи без частки — 0."""
    if not znak:
        return 0.0
    x = m["selo"].get("nestacha_pory", {}).get(znak, {}).get(zid) or {}
    return min(max(float(x.get("chastka", 0) or 0), 0.0), 1.0)


def ostannia(m):
    z = m.get("znos", {}).get("zapysani_pory") or []
    return z[-1] if z else None


def poperednia(znak):
    """Знак пори перед цією: «весна» 389 → «зима» 388/89."""
    p, r = re.match(r"«([^»]+)» (\d+)", znak).groups()
    r, i = int(r), PORY.index(p)
    pp = PORY[i - 1]
    if pp == "зима":
        return f"«зима» {r - 1}/{r % 100:02d}"
    return f"«{pp}» {r}"


def holod(m, znak):
    return chastka(m, poperednia(znak), "zerno")


def kholod(m, znak):
    """Холод у хаті минулої пори: улітку без дров — лише сира страва, не холод; навесні топлять пів пори."""
    pop = poperednia(znak)
    return chastka(m, pop, "drova") * {"літо": 0.0, "весна": 0.5}.get(re.match(r"«([^»]+)»", pop).group(1), 1.0)


def ruky(m, znak):
    return 1 - RUKY_HOLOD * holod(m, znak)


def bez_sina(m, vesna):
    """Нестача сіна зими перед весною vesna (частка потреби)."""
    return chastka(m, f"«зима» {vesna - 1}/{vesna % 100:02d}", "sino")


def moloko(m, rik):
    return 1 - MOLOKO * bez_sina(m, rik)


def padizh(r, sd, vesna, s):
    """Хто з худоби не дотягнув до трави. → ({рядок selo.hudoba: скільки}, [опис], ids). r — кубик приплоду; s — частка нестачі."""
    import stado
    skilky, opys, ids = {}, [], set()
    if s <= 0:
        return skilky, opys, ids, sd
    sd = json.loads(json.dumps(sd))
    for h in sd.get("holovy", []):
        if h.get("vyd") != "ВРХ" or h.get("vybuv") or h.get("pomer"):
            continue
        v = stado.vik(h.get("nar"), vesna, 3)
        p = PADE["ВРХ"] * s * (PADE_SLABKI if v is not None and (v >= 10 or v <= 1) else 1)
        if r.random() < p:
            h["pomer"] = f"весна {vesna}"
            ids.add(h["id"])
            skilky[h["hrupa"]] = skilky.get(h["hrupa"], 0) + 1
            opys.append(f"{h['id']} ({h['stat']}, {v} весен)")
    for k in sd.get("kohorty", []):
        if k.get("vyd") != "вівця":
            continue
        for nar, n in list(k["nar"].items()):
            v = stado.vik(nar, vesna, 3)
            p = PADE["вівця"] * s * (PADE_SLABKI if v is not None and (v >= 7 or v <= 1) else 1)
            pade = sum(r.random() < p for _ in range(n))
            if pade:
                k["nar"][nar] = n - pade
                skilky[k["hrupa"]] = skilky.get(k["hrupa"], 0) + pade
                opys.append(f"{k['stat']} {nar} р. — {pade}")
    return skilky, opys, ids, sd


# ── поле: руки й тягло ──
def tiahlo(m):
    """Яку частку своїх смуг двір устигне зорати своїм тяглом [МОДЕЛЬ]: пара волів — усе; віл з коровою — 0,8; дві корови — 0,6; вручну — 0,3."""
    n = {r[0]: _ch(r[1]) for r in m["selo"].get("hudoba", [])}
    voly, kor = n.get("воли", 0), n.get("корови", 0)
    return 1.0 if voly >= 2 else 0.8 if voly == 1 and kor >= 1 else 0.6 if kor >= 2 else 0.3


def _ch(x):
    from chysla import chyslo
    return chyslo(x) or 0


def pole(m, pora_, roky, zn, znak=None):
    """Чи стане рук і тягла на сівбу (осінь, весна) й жнива (літо). Поле — перше: по хаті роблять половину, худобу доглядають.
    → None (не польова пора чи смуг нема) або {"treba", "ye", "ruky", "tiahlo"}."""
    import budova
    if pora_ not in POLE_PORY or not m["selo"].get("dilianky", {}).get("smuhy"):
        return None
    d = budova.dani()
    treba = ye = 0.0
    for mi in POLE_PORY[pora_]:
        z = budova.zvychaina(m, d, roky[mi], mi, zn)
        syla = sum(x[2] for x in budova.ruky(m, d, roky[mi], mi)) * (ruky(m, znak) if znak else 1)
        treba += z["поле"]
        ye += max(syla - z["худоба"] - z["хата"] / 2, 0)
    if not treba:
        return None
    return {"treba": round(treba, 1), "ye": round(ye, 1), "ruky": round(min(ye / treba, 1), 2),
            "tiahlo": tiahlo(m) if pora_ != "літо" else 1.0}


def pole_z_vyborom(x, v):
    """Те саме після вибору персонажа (nestachi-dani.json → pole → efekt) і частка поля, що справді засіяна чи зжата."""
    e = (v or {}).get("efekt", {})
    r = min(x["ruky"] + e.get("ruky", 0), 1.0)
    t = max(x["tiahlo"], e.get("tiahlo", 0))
    return {**x, "ruky": round(r, 2), "tiahlo": t, "chastka": round(min(1.0, r + RUKY_ZAPAS) * t, 2)}


def pole_tysk(x, pora_):
    if not x:
        return []
    k = pole_z_vyborom(x, None)["chastka"]
    if k >= 1:
        return []
    shcho = "зжати" if pora_ == "літо" else "засіяти"
    chomu = ([f"рук ≈{x['ye']:.0f} л-д з ≈{x['treba']:.0f}"] if x["ruky"] + RUKY_ZAPAS < 1 else []) \
        + ([f"тягла на {x['tiahlo']:.0%} смуг"] if x["tiahlo"] < 1 else [])
    return [f"поле: бракує сили — самі встигнуть {shcho} ≈{k:.0%} ({'; '.join(chomu)})"]


def ozyma(sm):
    return "ozym" in sm.get("id", "") or "озим" in sm.get("nazva", "")


def urozhai_koef(m_selo, sm, rik):
    """Множник урожаю смуги року rik від рук і тягла (selo.pole); пір без запису — ×1."""
    p = m_selo.get("pole", {})
    siv = p.get(f"«осінь» {rik - 1}" if ozyma(sm) else f"«весна» {rik}", {}).get("chastka", 1.0)
    return round(siv * p.get(f"«літо» {rik}", {}).get("chastka", 1.0), 3)


def stan():
    m = json.loads(FM.read_text(encoding="utf-8"))
    z = ostannia(m)
    print(f"Остання записана пора — {z}. Що лишилось незакритим і б'є наступної пори:")
    for zid, n in (("zerno", "голод"), ("drova", "холод"), ("sino", "худоба без сіна")):
        print(f"- {n}: {chastka(m, z, zid):.0%}")
    print("Поле (частка засіяного чи зжатого):")
    for k, v in m["selo"].get("pole", {}).items():
        if not k.startswith("_"):
            print(f"- {k}: {v['chastka']:.0%} (руки {v['ruky']:.0%}, тягло {v['tiahlo']:.0%}{', ' + v['vybir'] if v.get('vybir') else ''})")


if __name__ == "__main__":
    if sys.argv[1:] == ["stan"]:
        stan()
    else:
        print(__doc__)
        sys.exit(2)
