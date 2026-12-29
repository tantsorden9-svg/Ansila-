#!/usr/bin/env python3
"""Стадо за віком: вік, стадії, сіно, зведення, тиск (doslidzhennya/khudoba-vik.md §7).

Модуль для yadro.py, hospodarstvo.py і check.py; сам нічого не кидає і нічого не пише.
Дані: state/mayno.json → selo.stado; стадії — doslidzhennya/yadro/yadro-dani.json → stadii.
Вік = кількість весен = рік − nar, +1 щоберезня (до березня — на рік менше).
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
FY = ROOT / "doslidzhennya" / "yadro" / "yadro-dani.json"
SINO_VYD = {"вівця": 0.1, "кінь": 0.8}  # частка ВРХ-екв (yadro-dani.json → odynytsi «вівця = 0,1; кінь = 0,8»)
SAMYTSI_OVETS = ("вівці", "ярки", "матки")
SAMTSI_OVETS = ("баран", "барани", "баранчики")
NEMA_STADII = {("ВРХ", "телиця"): ("доросла телиця", "не покрита — їсть як корова, не телиться"),
               ("ВРХ", "бичок"): ("бичок, не холощений", "дорослий бичок — холостити, вести в бугаї чи різати")}


def stadii():
    return json.loads(FY.read_text(encoding="utf-8"))["stadii"]


def vik(nar, rik, mis=9):
    """Вік (весен) на місяць mis календарного року rik; None, якщо рік народження невідомий."""
    m = re.match(r"[≈~]?\s*(\d{3,4})", str(nar or ""))
    if not m:
        return None
    return rik - int(m.group(1)) - (1 if mis < 3 else 0)


def stadiia(st, vyd, stat, v):
    """Запис стадії з таблиці (вид, стать, вік) або None. Записи зі stat — лише для тієї статі."""
    if v is None:
        return None
    for z in st.get(vyd, []):
        if z.get("stat") not in (None, stat):
            continue
        if z["vid"] <= v < z.get("do", 999):
            if vyd == "вівця" and stat in SAMTSI_OVETS and "okit" in z:  # стадії маток — не для баранів
                return {"nazva": "старий баран" if "smert_vid" in z else "баран", **({"smert_vid": z["smert_vid"]} if "smert_vid" in z else {})}
            return z
    return None


def odynytsi(stado):
    """Рівні записи: (опис, вид, стать, рік народження, скільки, об'єкт). Голови — по 1; когорти — по роках."""
    for h in stado.get("holovy", []):
        if h.get("pomer") or h.get("vybuv"):
            continue
        yield h["stat"], h["vyd"], h["stat"], h.get("nar"), 1, h
    for k in stado.get("kohorty", []):
        for nar, n in k.get("nar", {}).items():
            if n:
                yield k["stat"], k["vyd"], k["stat"], nar, n, k


def sino_ekv(stado, rik, mis, st=None):
    """ВРХ-екв за віком на місяць: ВРХ — sino стадії (нема — 1,0), вівця 0,1, кінь 0,8, решта 0."""
    st = st or stadii()
    e = 0.0
    for _, vyd, stat, nar, n, _o in odynytsi(stado):
        if vyd == "ВРХ":
            z = stadiia(st, vyd, stat, vik(nar, rik, mis))
            e += n * (z.get("sino", 1.0) if z else 1.0)
        else:
            e += n * SINO_VYD.get(vyd, 0.0)
    return e


def zvedennia(stado):
    """{рядок selo.hudoba: голів} — за полем hrupa."""
    z = {}
    for _, _v, _s, _nar, n, o in odynytsi(stado):
        z[o["hrupa"]] = z.get(o["hrupa"], 0) + n
    return z


def nazva(st, vyd, stat, v):
    z = stadiia(st, vyd, stat, v)
    if z:
        return z["nazva"]
    return NEMA_STADII.get((vyd, stat), (stat, ""))[0]


def ryadok(stado, rik, mis=9, st=None):
    """Рядок «Стадо» для розділу (format.md): голови з віком, когорти з розкидом віку."""
    st = st or stadii()
    chast = []
    for h in stado.get("holovy", []):
        if h.get("pomer") or h.get("vybuv"):
            continue
        v = vik(h.get("nar"), rik, mis)
        dod = [x.replace(" (", ", ").replace(")", "") for x in (h.get("rol"), h.get("stan") if h["stat"] == "телиця" else None,
                           f"яловіла {', '.join(h['yalova'])}" if h.get("yalova") else None) if x]
        chast.append(f"{h['stat']} {'?' if v is None else v}" + (f" ({'; '.join(dod)})" if dod else ""))
    for k in stado.get("kohorty", []):
        vs = [vik(n, rik, mis) for n, c in k["nar"].items() if c for _ in range(c)]
        if not vs:
            continue
        viky = sorted(v for v in vs if v is not None)
        roz = "?" if not viky else (f"{viky[0]}" if viky[0] == viky[-1] else f"{viky[0]}–{viky[-1]}") + (", ?" if len(viky) < len(vs) else "")
        chast.append(f"{k['stat']} {len(vs)} (вік {roz})")
    return "Стадо: " + ", ".join(chast)


def tysk(stado, rik_poch, mis_poch, rik_kin, mis_kin, st=None):
    """Тиск і події стада між двома датами (не рішення): переходи стадій (у березні), межа віку, голови без стадії."""
    st = st or stadii()
    out = []
    for opys, vyd, stat, nar, n, o in odynytsi(stado):
        v0, v1 = vik(nar, rik_poch, mis_poch), vik(nar, rik_kin, mis_kin)
        if v1 is None:
            out.append(f"{opys} ({vyd}): рік народження невідомий — вік і стадію не порахувати")
            continue
        hto = f"{stat} нар. {nar}" + (f" ×{n}" if n > 1 else "")
        z0, z1 = stadiia(st, vyd, stat, v0), stadiia(st, vyd, stat, v1)
        if v1 != v0 and z1 and (z0 or {}).get("nazva") != z1["nazva"]:
            out.append(f"{hto}: вік {v1} — «{z1['nazva']}»" + (f" → {z1['podiia']}" if z1.get("podiia") else ""))
        if z1 is None and (vyd, stat) in NEMA_STADII:
            if stat == "телиця" and o.get("pokryta"):
                out.append(f"{hto}: вік {v1} — покрита: отел навесні (кидок hospodarstvo.py)")
            else:
                out.append(f"{hto}: вік {v1} — {NEMA_STADII[(vyd, stat)][1]}")
        if stat == "віл" and "нероба" in str(o.get("rol", "")) and v1 >= 3:
            out.append(f"{hto}: вік {v1} — віл-нероба, у ярмі не був: привчати до ярма чи міняти")
        mezha = next((z["smert_vid"] for z in st.get(vyd, []) if "smert_vid" in z and z.get("stat") in (None, stat)), None)
        if mezha is not None and v1 >= mezha:
            out.append(f"{hto}: {v1} ≥ межі {mezha} — щопори кидок природної смерті (рушій не кидає)")
    for k in stado.get("kohorty", []):
        if k["vyd"] == "гуси" and k.get("husak") is False:
            out.append("гуси без гусака — гусенят не буде (міняти гуску на гусака чи доживати)")
    return out


def perestarili(stado, rik, mis=9, st=None):
    """Голови/когорти, що пережили межу smert_vid і не мають запису смерті — для check.py."""
    st = st or stadii()
    out = []
    for opys, vyd, stat, nar, n, _o in odynytsi(stado):
        v = vik(nar, rik, mis)
        mezha = next((z["smert_vid"] for z in st.get(vyd, []) if "smert_vid" in z and z.get("stat") in (None, stat)), None)
        if v is not None and mezha is not None and v > mezha:
            out.append(f"{opys} ({vyd}) нар. {nar}{f' ×{n}' if n > 1 else ''}: вік {v} > межі {mezha} — нема запису смерті (з межі щопори кидок природної смерті)")
    return out


def ye_samets(kohorty, vyd, slovo, pole):
    """Чи є півень/гусак (hospodarstvo-torhivlya.md §5.4): окрема когорта зі stat == slovo, або поле pole
    в когорті виду: True чи рядок, що починається з «є». Рядок «нема…», False, None — нема."""
    for k in kohorty:
        if k.get("vyd") != vyd:
            continue
        if k.get("stat") == slovo and sum(k.get("nar", {}).values() or [1]) > 0:
            return True
        v = k.get(pole)
        if v is True:
            return True
        if isinstance(v, str) and v.strip().startswith("є"):
            z = re.search(r"нар\.\s*(\d{3,4})", v)  # «є серед них — нар. 380»: лише поки є голови того року
            if not z or k.get("nar", {}).get(z.group(1), 0) > 0:
                return True
        elif isinstance(v, str) and v.strip() and not v.strip().startswith("нема"):
            raise ValueError(f"{vyd} → {pole}: «{v[:40]}…» — рядок має починатись з «є» або «нема», інакше самця мовчки нема")
    return False
