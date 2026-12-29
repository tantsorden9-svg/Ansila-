#!/usr/bin/env python3
"""Рушій ядра господарства — сезонний ланцюг (план розвитку 12.12.2026, ZADACHI 0 п. 8а/8д).

  python3 tools/yadro.py stan                                   — що в коморі, худоба, знос (з state/mayno.json)
  python3 tools/yadro.py pora <осінь|зима|весна|літо> "<погода з аркуша року>" --rik N [--vid <місяць>] [--druha-pich] [--zapysaty]
      --vid 10 — почати пору з жовтня (перехідний цикл 255: стан — кінець вересня 383, вересень уже прожито)
  python3 tools/yadro.py pidsumok <пора> --rik N               — таблиця «Господарство на кінець пори» зі знімка (вставити в «Підсумок пори»)
  python3 tools/yadro.py znimok <пора> --rik N                 — зробити знімок для пори, вже записаної до 13.12.2026 (лише якщо його нема)
  python3 tools/yadro.py perevir                                — дані читаються, поля на місці
  python3 tools/yadro.py budova plan|zrobyty|stan …            — будова й розбудова двору (tools/budova.py, doslidzhennya/budova.md)
  python3 tools/yadro.py rechi stan|vypadky|lahodyty|nova|vtracheno …  — міцність кожної речі (tools/rechi.py):
      ПОРЯДОК ПОРИ: rechi vypadky <пора> --rik N (кидок випадків) → pora … → рішення (лагодити, міняти) → pora … --zapysaty

Знімок: з --zapysaty рушій кладе в state/mayno.json → pidsumky_por["«пора» рік"] таблицю на кінець пори
(худоба по головах, зерно, сіно, сіль, дрова, солонина, знос), таблицю й рядки комори на ПОЧАТОК пори
(tablytsia_do, do_pislia — з 15.12.2026) і тиск цього запуску. «До → після» для журналу — лише з `pidsumok`:
повторний запуск `pora` після запису показує вже кінець пори як «на початок» (урок циклу 260). tools/check.py --lint
звіряє таблицю в «Підсумку пори» розділу з цим знімком — числа беруться з рушія, не з голови.

Дані: doslidzhennya/yadro/yadro-dani.json (норми, псування, знос — переважно [МОДЕЛЬ]);
поточні числа — state/mayno.json → selo.komora, selo.hudoba, selo.rechi (сіль), znos.

Правила (yadro-dani.json → pravyla_rushiia):
- Рушій НЕ кидає кубиків: погоду сезону кидає аркуш року (tools/rik.py), рушій її лише застосовує.
  Тому запуск без --zapysaty можна повторювати — це не перекидання. --zapysaty — один раз на пору
  (повтор для тієї ж пори й року рушій відмовляє, щоб не списати пору двічі).
- Рушій НЕ ухвалює рішень: коли запас іде в нуль, він друкує «тиск». Що робити — вирішує персонаж;
  рішення (забій, обмін, рубка, лагодження) вписати в mayno.json і журнал, потім рахувати наступну пору.
- Запас без числа ([?]) рушій не вигадує: друкує лише потребу й просить назвати число в циклі.
- Підсумок пори — вхід наступної: з --zapysaty рушій пише залишки й бали зносу назад у mayno.json.
"""
import json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402  спільний календар (пори, місяці, вік)
import stado as STADO  # noqa: E402  вік і стадії худоби (khudoba-vik.md §7)
import budova as BUDOVA  # noqa: E402  будова й розбудова (doslidzhennya/budova.md §7)
import rechi as RECHI  # noqa: E402  міцність кожної речі (doslidzhennya/rechi-sluzhba.md; Ден 14.12.2026)
import nestachi as NEST  # noqa: E402  нестача → варіанти дії (Ден, 15.12.2026; nestachi-dani.json)
import naslidky as NASL  # noqa: E402  наслідки нестачі; руки й воли в полі (29.12.2026)

ROOT = pathlib.Path(__file__).resolve().parent.parent
FY = ROOT / "doslidzhennya" / "yadro" / "yadro-dani.json"
FM = ROOT / "state" / "mayno.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PORY = kalendar.PORY
PORA_ID = {"осінь": "osin", "зима": "zyma", "весна": "vesna", "літо": "lito"}
PYTTIA_NA_DUSHU = 0.08      # відра свіжого молока на душу на день — п'ють; решта — у сир і кисле [МОДЕЛЬ, hospodarstvo-torhivlya.md §5.2; поправка 13.12.2026, рішення Д. «Підправити»]
VIDRA_NA_HOLOVKU = 4        # відра надлишку на головку (≈2–3 кг сиру ≈ 20–30 л молока) [МОДЕЛЬ, там само]
MEZHA_SYRU_LITO = 20        # головок за літо на одну сироварку, що веде ще й двір [МОДЕЛЬ, розд. 058–143]
MEZHA_POMICHNYTSI = 10      # +головок за літо з помічницею [МОДЕЛЬ]
SIL_NA_HOLOVKU = 0.005      # міри солі на головку (yadro-dani.json → syr)
KORM_PTYTSI_NA_ZYMU = 0.05  # міри зерна на птицю на зиму [МОДЕЛЬ, §5.4]
KORM_MISIATSI = (11, 12, 1, 2, 3)
MIS = kalendar.MIS

# рядок selo.komora (назва) → id запасу в yadro-dani.json
KOMORA_ID = {"зерно": "zerno", "насіння на сівбу": "nasinnia", "горох і боби": "horokh_boby", "ріпа": "ripa",
             "квашена ріпа": "kvashene", "цибуля, часник": "tsybulia_chasnyk", "солонина": "solonyna",
             "в'ялене й підкопчене м'ясо": "miaso_viazlene", "лій, топлене масло": "lii_maslo", "сир": "syr",
             "риба в'ялена": "ryba_viazlena", "груші, терен сушені": "susheni_plody", "жолуді": "zholudi",
             "мед": "med", "ячмінь на пиво": "yachmin_pyvo", "сіль": "sil", "сіно": "sino", "дрова": "drova"}

# Ефекти погоди (yadro-dani.json → sezonnyi_lantsiuh.pory[].efekty), переведені в множники.
# Ключ — слово з назви погоди в POHODA (tools/rik.py). Що не переведено в число — друкується як нагадування.
EFEKTY = {
    ("осінь", "дощова"): {"znos": {"dakh_stiny": 1.5}, "sino_lystopad": True,
                         "tekst": ["сіль не довезли до грудня — обмін на сіль відкладено"]},
    ("осінь", "ранній мороз"): {"sino_lystopad": True, "drova_mis": {10: 1.5}, "tekst": ["ріпу не встигли викопати — ріпа ×0,7 (поповнення)"]},
    ("осінь", "суха"): {"tekst": ["худоба на пасовищі до кінця листопада; є час на дах і піч"]},
    ("зима", "люта"): {"drova": 1.3, "sino": 1.15, "znos": {"odyah": 1.3, "dakh_stiny": 1.5},
                      "tekst": ["вовки біля загород — лихо пори ×1,5 (tools/lykho.py)", "риба з ополонки ×0,5", "дорога в Кінецьпіль — щомісяця кидок, ≈50 % не пройти (tools/maistry.py, maistry-dani.json → doroha)"]},
    ("зима", "м'яка"): {"drova": 0.85, "psuv": {"ripa": 1.5}, "tekst": ["кашель — кидок хвороби +5 %"]},
    ("весна", "пізня"): {"sino_kviten": True, "drova_mis": {4: 1.5}, "tekst": ["заморозок по сходах — урожай літа: шанс «поганий» +"]},
    ("весна", "велика вода"): {"znos": {"snasti": 2.0}, "tekst": ["город ×0,5 — пересівати", "риба на нересті рясна"]},
    ("весна", "рання"): {"tekst": ["худоба на траві з квітня; отел легший"]},
    ("літо", "суховій"): {"tekst": ["сінокіс ×0,7", "город ×0,5", "урожай: шанс «поганий» +"]},
    ("літо", "град"): {"znos": {"dakh_stiny": 1.5}, "tekst": ["урожай: шанс «поганий» +"]},
}


from chysla import chyslo  # noqa: E402  єдиний читач чисел стану


def misiatsi(v):
    """Поле misiatsi з yadro-dani.json → множина місяців."""
    if v in (None, "усі") or (isinstance(v, str) and v.startswith("усі")):
        return set(range(1, 13))
    if isinstance(v, list):
        return set(v)
    if isinstance(v, dict):
        return {int(k) for k in v}
    m = re.match(r"(\d+)\s*[–-]\s*(\d+)", str(v))
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return set(range(a, b + 1)) if a <= b else set(range(a, 13)) | set(range(1, b + 1))
    return set()


def efekty(pora, pohoda):
    for (p, slovo), e in EFEKTY.items():
        if p == pora and slovo in pohoda:
            return e
    if pohoda not in ("звичайна", "звичайне"):
        print(f"!!! Погода «{pohoda}» не впізнана для пори «{pora}» — рахую як звичайну. Скопіюй точно з аркуша (розділ 3б).")
    return {}


def load():
    return json.loads(FY.read_text(encoding="utf-8")), json.loads(FM.read_text(encoding="utf-8"))


def komora(m):
    """{id: [число або None, назва рядка, примітка]} з selo.komora; сіль — з selo.rechi, якщо в коморі нема."""
    s = m["selo"]
    k = {}
    for r in s.get("komora", []):
        if r[0] in KOMORA_ID:
            k[KOMORA_ID[r[0]]] = [chyslo(r[1]) if "[?]" not in str(r[1]) else None, r[0], r[2]]
    if "sil" not in k:
        r = next((r for r in s.get("rechi", []) if r[0] == "сіль"), None)
        if r:
            k["sil"] = [chyslo(r[1]), "сіль (selo.rechi)", r[2]]
    return k


def potochna_data(m):
    """(рік, місяць) кінця останньої записаної пори — для stan/perevir без --rik."""
    o = m.get("znos", {}).get("ostannia_pora") or ""
    r = re.search(r"«([^»]+)»\s*(\d{3,4})(?:/\d+)?", o)
    if not r:
        return None
    pora_, rik = r.group(1), int(r.group(2))
    mis = PORY.get(pora_, [9])[-1]
    return (rik + 1 if pora_ == "зима" else rik), mis


def roky_misiaciv(pora_, args, misy):
    """Календарний рік кожного місяця пори з --rik: зима «383/84» — груд. 383, січ.–лют. 384."""
    base = int(re.match(r"\s*(\d{3,4})", args[args.index("--rik") + 1]).group(1))
    return {mi: (base + 1 if pora_ == "зима" and mi in (1, 2) else base) for mi in misy}


def vrkh_ekv(m, rik=None, mis=None):
    """ВРХ-екв: зі stado за віком на (рік, місяць), якщо stado є; інакше — старий рахунок за selo.hudoba."""
    h = {r[0]: chyslo(r[1]) or 0 for r in m["selo"]["hudoba"]}
    st = m["selo"].get("stado")
    if st:
        if rik is None:
            rik, mis = potochna_data(m) or (None, None)
        if rik is not None:
            return STADO.sino_ekv(st, rik, mis), h
    return h.get("корови", 0) + h.get("воли", 0) + 0.5 * h.get("молодняк ВРХ", 0) + 0.1 * h.get("вівці", 0) + 0.8 * h.get("коні", 0), h


def dushi(m):
    """Скільки їсть із комори; 0 — двір порожній (не «запасні троє»)."""
    x = m["selo"].get("dushi")
    return 3 if x is None else x


def dity_do_12(m, rik):
    """Скільки з їдців двору (selo.yidtsi) — діти до 12: їм менша норма зерна. Віку нема в lyudy.json — рахуємо дорослим."""
    import zdorovya
    if rik is None:
        return 0
    z, ly, n = zdorovya.load(), zdorovya.lyudy(), 0
    for i in m["selo"].get("yidtsi", []):
        try:
            v = zdorovya.vik(i, z, ly, rik)
        except Exception:
            continue
        n += v is not None and v < 12
    return min(n, dushi(m))


def vytrata(z, mis, m, ef, druha_pich, rik=None):
    """Скільки запасу z піде за місяць mis (без псування). None — витрата не щомісячна (рішення, свята, сівба)."""
    v = z.get("vytrata", {})
    t = v.get("typ")
    if t == "na_dushu":
        d = dity_do_12(m, rik) if "dytyna_do_12_na_misiats" in v else 0
        return (dushi(m) - d) * v.get("doroslyi_na_misiats", 0) + d * v.get("dytyna_do_12_na_misiats", 0) if mis in misiatsi(v.get("misiatsi")) else 0.0
    if t == "na_dvir" and "na_misiats" in v:
        return v["na_misiats"] if mis in misiatsi(v.get("misiatsi", "усі")) else 0.0
    if t == "na_holovu":  # сіно
        stiil = set(v["misiatsi_stiilovi"]["bazovo"])
        if ef.get("sino_lystopad"):
            stiil.add(11)
        if ef.get("sino_kviten"):
            stiil.add(4)
        if mis not in stiil:
            return 0.0
        e, _ = vrkh_ekv(m, rik, mis)  # за віком на цей місяць (у березні молодняк переходить у старшу стадію)
        return e * v["kopytsi_na_vrkh_ekv_na_misiats"] * ef.get("sino", 1.0)
    if t == "na_pich":  # дрова
        x = v["na_misiats"][str(mis)] * ef.get("drova", 1.0) * ef.get("drova_mis", {}).get(mis, 1.0)
        return x * (1 + 2 / 3) if druha_pich else x
    if t == "skladena":  # сіль до столу; засолювання — рішенням, з potrebuie
        return dushi(m) * v.get("stil_na_doroslyi_na_misiats", 0)
    return None


def liniia(m, nazva_pochatok):
    lin = m["selo"].get("linii", {}).get("riadky", [])
    return next((x for x in lin if x["liniia"].startswith(nazva_pochatok)), None)


def ptytsia(m):
    """(кури, гуси, чи є півень) зі stado, інакше — з selo.hudoba."""
    sd = m["selo"].get("stado")
    if sd:
        k = sum(n for k_ in sd.get("kohorty", []) if k_["vyd"] == "кури" for n in k_["nar"].values())
        g = sum(n for k_ in sd.get("kohorty", []) if k_["vyd"] == "гуси" for n in k_["nar"].values())
        return k, g, STADO.ye_samets(sd.get("kohorty", []), "кури", "півень", "piven")
    h = {r[0]: chyslo(r[1]) or 0 for r in m["selo"]["hudoba"]}
    return int(h.get("кури", 0)), int(h.get("гуси", 0)), None  # без stado — невідомо, тиску не дає


def doini(m, rik):
    """Корови в доїнні в календарному році rik: телились цього року (otely); без stado — усі корови."""
    sd = m["selo"].get("stado")
    if not sd:
        return int(next((chyslo(r[1]) or 0 for r in m["selo"]["hudoba"] if r[0] == "корови"), 0))
    return sum(1 for h in sd.get("holovy", []) if h.get("stat") == "корова" and not h.get("vybuv") and not h.get("pomer")
               and str(rik) in [str(x) for x in h.get("otely", [])])


def syr_za_misiats(y, m, rik, mis):
    """Головок сиру за місяць (hospodarstvo-torhivlya.md §5.2): min(надлишок молока ÷ VIDRA_NA_HOLOVKU, межа рук). [МОДЕЛЬ]"""
    z = next((z for z in y["zapasy"] if z["id"] == "syr"), None)
    zm = next((z for z in y["zapasy"] if z["id"] == "moloko"), None)
    if not z or not zm or mis not in z["popovnennia"][0]["misiatsi"]:
        return 0.0
    na_den = next((v for k, v in zm["popovnennia"][0]["na_korovu_vidro_na_den"].items() if mis in misiatsi(k)), 0.0)
    nadlyshok = (doini(m, rik) * na_den - dushi(m) * PYTTIA_NA_DUSHU) * 30
    lin = liniia(m, "молоко") or {}
    ruky = MEZHA_SYRU_LITO * lin.get("syrovarky", 1) + MEZHA_POMICHNYTSI * lin.get("pomichnytsi", 0)
    nadlyshok = (nadlyshok / 30 + dushi(m) * PYTTIA_NA_DUSHU) * 30 * NASL.moloko(m, rik) - dushi(m) * PYTTIA_NA_DUSHU * 30  # голодна зима — менше молока
    return max(0.0, min(nadlyshok / VIDRA_NA_HOLOVKU, ruky / len(z["popovnennia"][0]["misiatsi"])))


def roky_do_serpnia(mis0, rik0):
    """[(місяць, календарний рік)] від mis0 року rik0 до кінця серпня включно."""
    out, mi, ri = [], mis0, rik0
    while True:
        out.append((mi, ri))
        if mi == 8:
            return out
        mi, ri = (1, ri + 1) if mi == 12 else (mi + 1, ri)


def dodatky(zid, y, m, rik, mis):
    """(додаткова витрата, прихід) за місяць понад vytrata(): сир — прихід із молока; сіль — на сир;
    зерно — корм птиці взимку (hospodarstvo-torhivlya.md §5.2, §5.4) [МОДЕЛЬ]."""
    if rik is None:
        return 0.0, 0.0
    if zid == "syr":
        return 0.0, syr_za_misiats(y, m, rik, mis)
    if zid == "sil":
        return syr_za_misiats(y, m, rik, mis) * SIL_NA_HOLOVKU, 0.0
    if zid == "zerno" and mis in KORM_MISIATSI:
        k, g, _ = ptytsia(m)
        return (k + g) * KORM_PTYTSI_NA_ZYMU / len(KORM_MISIATSI), 0.0
    return 0.0, 0.0


def psuvannia(z, mis, ef, dakh_teche, oborih=False):
    p = z.get("psuvannia", {})
    x = p.get("na_misiats", 0.0)
    if isinstance(x, dict):  # {"10–12": 0.03, "1–3": 0.1}
        x = next((v for k, v in x.items() if mis in misiatsi(k)), 0.0)
    if "z_berezniu" in p and mis in (3, 4, 5, 6, 7, 8):
        x = p["z_berezniu"]
    x *= ef.get("psuv", {}).get(z["id"], 1.0)
    if z["id"] == "sino" and oborih:  # оборіг над стіжком: «сіно не гниє зверху — псування вдвічі менше» (budova-dani.json)
        x *= 0.5
    if z["id"] == "sino" and dakh_teche:
        x += 0.05
    return x


def potreba_sina(m, zap, ef, rik_o):
    """Сіно на стійлову зиму нинішнього стада: (потреба, місяці стійла, копиць на ВРХ-екв, ВРХ-екв квітня).
    rik_o — рік, у якому зима починається (грудень); січ.–квіт. — наступного року."""
    sz = zap["sino"]
    stiil = list(sz["vytrata"]["misiatsi_stiilovi"]["bazovo"]) + ([11] if ef.get("sino_lystopad") else [])
    kp = sz["vytrata"]["kopytsi_na_vrkh_ekv_na_misiats"]
    ekv = {mi: vrkh_ekv(m, rik_o + (1 if mi < 9 else 0), mi)[0] for mi in stiil + [4]}
    return kp * sum(ekv[mi] for mi in stiil), stiil, kp, ekv[4]


def znos_hrupy(m):
    return {r[0]: r for r in m.get("znos", {}).get("hrupy", [])}


def pora(args):
    pora_, pohoda = args[0], args[1]
    if pora_ not in PORY:
        sys.exit(f"Пора — одна з: {', '.join(PORY)}")
    druha = "--druha-pich" in args
    if "--rik" not in args or args.index("--rik") + 1 >= len(args):
        sys.exit("Потрібно --rik <рік> (як в аркуші, розділ 3б).")
    misy = PORY[pora_]
    if "--vid" in args:
        v = int(args[args.index("--vid") + 1])
        assert v in misy, f"--vid {v}: місяця нема в порі «{pora_}»"
        misy = misy[misy.index(v):]
    y, m = load()
    ef = efekty(pora_, pohoda)
    zap = {z["id"]: z for z in y["zapasy"]}
    k = komora(m)
    zn = znos_hrupy(m)
    dakh = zn.get("dakh_stiny")
    dakh_teche = bool(dakh and chyslo(dakh[1]) is not None and chyslo(dakh[1]) <= next(g["porih"] for g in y["znos"]["hrupy"] if g["id"] == "dakh_stiny"))
    roky = roky_misiaciv(pora_, args, misy)
    oborih = "oborih" in m.get("rozbudova", {}).get("budivli", {})
    e, h = vrkh_ekv(m, roky[misy[0]], misy[0])
    print(f"═══ Рушій ядра: {pora_} — погода «{pohoda}» (з аркуша року; рушій не кидає) ═══")
    if znak_pory(pora_, args) in m.get("znos", {}).get("zapysani_pory", []) and "--zapysaty" not in args:
        print(f"!!! Пору {znak_pory(pora_, args)} УЖЕ ЗАПИСАНО: «на початок» нижче — це вже КІНЕЦЬ пори, а не початок.\n"
              f"    «До → після» для журналу брати лише з `python3 tools/yadro.py pidsumok {pora_} --rik …` (урок циклу 260: лій 1,94 → 0,94).\n")
    print(f"Душ: {dushi(m)}; поголів'я ≈{e:.1f} ВРХ-екв (корови {h.get('корови', 0):g}, воли {h.get('воли', 0):g}, молодняк {h.get('молодняк ВРХ', 0):g}, вівці {h.get('вівці', 0):g})"
          + ("; ДРУГА ПІЧ (хата Гайни)" if druha else ""))
    if ef.get("tekst"):
        print("Наслідки погоди (не в числах — врахувати в розділі): " + "; ".join(ef["tekst"]))
    tysk, kinec, nestacha = [], {}, {}
    sd = m["selo"].get("stado")
    if sd:  # вік і стадії (khudoba-vik.md §7.1): лише тиск і події, рішень рушій не ухвалює
        mi0 = (misy[0] - 2) % 12 + 1  # місяць перед порою: переходи за березень видно навесні
        r0 = roky[misy[0]] - (1 if misy[0] == 1 else 0)
        rk, mk = roky[misy[-1]], misy[-1]
        print(STADO.ryadok(sd, rk, mk) + f" (вік весен на кінець пори, {MIS[mk]} {rk})")
        zv, rozb = STADO.zvedennia(sd), []
        for k_, n_ in h.items():
            if k_ in zv and zv[k_] != n_:
                rozb.append(f"{k_}: у зведенні {n_:g}, у stado {zv[k_]}")
        if rozb:
            print("!!! Розбіжність stado і selo.hudoba (сіно рахую зі stado): " + "; ".join(rozb))
        tysk += ["стадо: " + x for x in STADO.tysk(sd, r0, mi0, rk, mk)]
    print()
    for zid, z in zap.items():
        ye, nazva, _ = k.get(zid, [None, z["nazva"], ""])
        mis_v = [vytrata(z, mis, m, ef, druha, roky[mis]) for mis in misy]
        dod = [dodatky(zid, y, m, roky[mis], mis) for mis in misy]
        if all(v is None for v in mis_v) and not any(a or b for a, b in dod):
            continue
        if all((v or 0) == 0 for v in mis_v) and not any(a or b for a, b in dod) and z.get("psuvannia", {}).get("na_misiats", 0) == 0:
            continue
        rjad = []
        x, kin_mis, zi_snopiv = ye, None, 0.0
        for mis, v, (dv, pr) in zip(misy, mis_v, dod):
            v = (v or 0.0) + dv
            plus = f"+{pr:.2f} " if pr >= 0.005 else ""
            if x is None:
                rjad.append(f"{MIS[mis]} {plus}−{v:.2f}")
                continue
            ps = x * psuvannia(z, mis, ef, dakh_teche, oborih) if x > 0 else 0
            x2 = x - v - ps + pr
            rjad.append(f"{MIS[mis]} {plus}−{v:.2f}" + (f" псув. −{ps:.2f}" if ps >= 0.005 else "") + f" → {x2:.2f}")
            if x2 < -0.004:
                kin_mis = kin_mis or mis
                if zid == "zerno" and pora_ == "літо" and mis >= ZHNYVA_Z:
                    zi_snopiv += min(-x2, max(x, 0) - x2, v)
            x = x2
        if kin_mis and x < 0:  # нестача за всю пору, а не лише за перший місяць без запасу
            potreba_ = sum((v or 0) + dv for v, (dv, _) in zip(mis_v, dod))
            nestacha[zid] = {"brakuie": round(-x, 2), "z": kin_mis, "chastka": round(min(max(-x - zi_snopiv, 0) / potreba_, 1), 2) if potreba_ else 0, **({"zi_snopiv": round(zi_snopiv, 2)} if zi_snopiv else {})}
            tysk.append(f"{z['nazva']}: СКІНЧИТЬСЯ в {MIS[kin_mis]} (бракує ≈{-x:.2f} {z['odynytsia']} до кінця пори)"
                        + (f"; з них ≈{zi_snopiv:.2f} — з перших снопів, відняти при звозі" if zi_snopiv else ""))
        kinec[zid] = x
        poch = "[?] — назвати в циклі" if ye is None else f"{ye:g}"
        print(f"- {z['nazva']} ({z['odynytsia']}): на початок {poch}; " + "; ".join(rjad))
    # сіно: скільки голів зайві (осінь)
    if pora_ == "літо":  # сінокіс: чи дадуть луки зиму + запас на поганий рік (nestachi-dani.json → tsil) — рішення ДО сінокосу
        potreba, stiil, kp, _ = potreba_sina(m, zap, {}, roky[misy[0]])
        ts = NEST.tsil(potreba)
        sk = NEST.sinokis(m)
        mn = 0.7 if "суховій" in pohoda else 0.6 if ("дощ" in pohoda or "мокр" in pohoda) else 1.0
        print(f"\nСінокіс: свої луки дають ≈{sk * mn:.0f} копиць цього літа (звичайно ≈{sk:g}" + (f", погода ×{mn:g}" if mn != 1 else "")
              + f"); зима для нинішнього стада ≈{potreba:.0f}; ціль із запасом на поганий рік ≈{ts:.0f}"
              + ("; оборіг є — гниє вдвічі менше" if oborih else ""))
        for lid, nz, kk, zak, z in NEST.luky(m):
            if zak:
                print(f"  лука «{nz}»: чи косять — не записано (≈{kk} копиць, якщо косити)")
        if sk * mn < ts:
            tysk.append(f"сіно: свої луки дадуть ≈{sk * mn:.0f} копиць, а на зиму з запасом на поганий рік треба ≈{ts:.0f} — вирішити до сінокосу (нова лука, найм, оборіг, листя чи менше голів)")
    if pora_ == "осінь":
        rik_o = roky[misy[0]]  # рік осені; стійло з грудня — січ.–квіт. наступного року
        potreba, stiil, kp, ekv4 = potreba_sina(m, zap, ef, rik_o)
        e_ser = potreba / (kp * len(stiil))
        ye = k.get("sino", [None])[0]
        ts = NEST.tsil(potreba)
        print(f"\nСіно на зиму: потреба ≈{potreba:.0f} копиць ({len(stiil)} міс. стійла × ≈{e_ser:.1f} ВРХ-екв за віком × {kp:g}); +квітень за пізньої весни ≈{ekv4 * kp:.0f}; ціль із запасом на поганий рік ≈{ts:.0f}")
        if ye is None:
            tysk.append("сіно: числа нема [?] — назвати, скільки накошено (ZADACHI 0, цикл 255), тоді рушій скаже, скільки голів зайві")
        elif ye < potreba:
            zaivi = (potreba - ye) / (kp * len(stiil))
            tysk.append(f"сіно: бракує ≈{potreba - ye:.0f} копиць → ≈{zaivi:.1f} ВРХ-екв зайві (різати — лише один з варіантів нижче; вибір персонажа)")
        elif ye < ts:
            tysk.append(f"сіно: на зиму стане (≈{ye:.0f} з ≈{potreba:.0f}), а на поганий рік запасу нема (ціль ≈{ts:.0f}) — вкласти чи свідомо ризикнути")
        # сіль: стіл до кінця серпня + засолювання
        sil = k.get("sil", [None])[0]
        do_serpnia = (12 - misy[0] + 8) % 12 + 1  # місяців від першого місяця пори до кінця серпня включно
        st = dushi(m) * zap["sil"]["vytrata"]["stil_na_doroslyi_na_misiats"] * do_serpnia
        st += sum(dodatky("sil", y, m, rik_mis, mi)[0] for mi, rik_mis in roky_do_serpnia(misy[0], roky[misy[0]]))  # сіль на сир
        if sil is not None:
            vilno = sil - st
            print(f"Сіль: є {sil:g} міри; стіл {dushi(m)} душ і сир до кінця серпня ({do_serpnia} міс.) ≈{st:.2f}; на засолювання лишається ≈{max(vilno, 0):.2f} (кадка солонини бере 0,1, квашене 0,02)")
            if vilno < 0.1:
                tysk.append("сіль: на кадку солонини не вистачить — міняти сир чи вівцю на сіль, або м'ясо в дим (в'ялене)")
    # наперед: чи стане сіна, дров і зерна до кінця «горизонту» (рахунок за звичайною погодою наступних пір)
    # лише до найближчого поповнення: сіно й дрова — осінь і зима (далі трава, сінокіс, рубка); зерно — до жнив (не влітку)
    GORYZONT = {"sino": (3, "до кінця березня", ("осінь", "зима")), "drova": (3, "до кінця березня", ("осінь", "зима")),
                "zerno": (7, "до жнив (кінець липня)", ("осінь", "зима", "весна"))}
    for zid, (do_mis, slova, pory_g) in GORYZONT.items():
        x = kinec.get(zid)
        if x is None or zid not in zap or pora_ not in pory_g:
            continue
        mis, rr, dali = misy[-1], roky[misy[-1]], []
        while mis != do_mis:
            mis = mis % 12 + 1
            rr += 1 if mis == 1 else 0
            dali.append((mis, rr))
            if len(dali) > 12:
                break
        if not dali:
            continue
        treba = sum((vytrata(zap[zid], mi, m, {}, druha, ri) or 0) + dodatky(zid, y, m, ri, mi)[0] - dodatky(zid, y, m, ri, mi)[1] for mi, ri in dali)
        print(f"Наперед — {zap[zid]['nazva']}: на кінець пори ≈{max(x, 0):.2f}, {slova} треба ще ≈{treba:.2f} {zap[zid]['odynytsia']}")
        if max(x, 0) < treba:  # дефіцит усередині пори вже показано вище — тут лише наступні місяці
            tysk.append(f"{zap[zid]['nazva']}: {slova} бракує ≈{treba - max(x, 0):.2f} {zap[zid]['odynytsia']} (звичайна погода) — дія пори: міняти, позичати, різати, рубати, збирати")
    # знос
    print("\nЗнос за пору (бали 0–10; поріг — «треба лагодити»):")
    pid = PORA_ID[pora_]
    nove_zn = {}
    nove_rechi, hrupy_rechei = {}, {}
    if RECHI.spys(m):
        nove_rechi, hrupy_rechei, druk_r, tysk_r = RECHI.pora_rechi(y, m, pora_, ef.get("znos", {}), misy, znak_pory(pora_, args))
        print("Речі по одній (tools/rechi.py; групи нижче — середнє речей в ужитку):")
        print("\n".join(druk_r))
        tysk += tysk_r
    for g in y["znos"]["hrupy"]:
        r = zn.get(g["id"])
        b = chyslo(r[1]) if r else None
        spad = g["spad_na_sezon"][pid] * ef.get("znos", {}).get(g["id"], 1.0) * len(misy) / 3
        if b is None:
            print(f"- {g['nazva']}: бали [?] (спад за пору −{spad:.2f})")
            continue
        b2 = max(round(b - spad, 2), 0)
        if g["id"] in hrupy_rechei:  # з 14.12.2026 — середнє речей групи, не спільний спад
            b2 = hrupy_rechei[g["id"]]
        nove_zn[g["id"]] = b2
        mark = ""
        if b2 <= g["porih"]:
            mark = f"  ← ТРЕБА ЛАГОДИТИ: {g['chym_chynyat']['robota']} ({g['chym_chynyat']['material']}); не лагодити — {g['yakshcho_ne_chynyty']}"
            tysk.append(f"знос «{g['nazva']}»: {b2:g} ≤ {g['porih']}")
        print(f"- {g['nazva']}: {b:g} → {b2:g}{mark}")
    # птиця й молоко (hospodarstvo-torhivlya.md §5.2, §5.4): лише рахунок і тиск, кидків нема
    k_, g_, piven = ptytsia(m)
    yai = [mi for mi in misy if mi in (4, 5, 6, 7, 8)]
    if yai and k_:
        nesuchky = max(k_ - (1 if piven else 0), 0)
        print(f"Яйця: ≈{2 * nesuchky} на тиждень ({nesuchky} несучок × 2; {', '.join(MIS[mi] for mi in yai)}) — на стіл, не в комору [МОДЕЛЬ]")
    syr_pory = sum(syr_za_misiats(y, m, roky[mi], mi) for mi in misy)
    if syr_pory:
        print(f"Сир: +{syr_pory:.1f} головки за пору (корів у доїнні {doini(m, roky[misy[-1]])}; межа рук — {MEZHA_SYRU_LITO} за літо на сироварку) [МОДЕЛЬ]")
    if pora_ == "осінь" and (k_ or g_):
        korm = (k_ + g_) * KORM_PTYTSI_NA_ZYMU
        tysk.append(f"птиця на зиму: кур {k_}, гусей {g_} — корму ≈{korm:.2f} міри зерна (лист.–бер.); що понад зимову зграю — під ніж чи на плату (рішення)")
    if pora_ == "весна" and k_ and piven is not None:
        husak = STADO.ye_samets(m["selo"]["stado"].get("kohorty", []), "гуси", "гусак", "husak")
        tysk.append("птиця: " + ("півень є — квочка сідає (виводок — кидок приплоду цієї весни)" if piven else "півня нема — курчат не буде (міняти?)")
                    + ("; гусака нема — гусенят не буде" if g_ and not husak else ""))
    if pora_ in ("весна", "літо") and doini(m, roky[misy[-1]]) == 0 and any(r_[0] == "корови" and (chyslo(r_[1]) or 0) > 0 for r_ in m["selo"]["hudoba"]):
        tysk.append("молоко: корів у доїнні цього року нема (яловіли) — сиру не буде; молоко лише з торішніх, що не запущені")
    elif pora_ == "літо" and 0 < syr_pory < 3:
        tysk.append(f"сир: за літо лише ≈{syr_pory:.1f} головки — у доїнні {doini(m, roky[misy[-1]])} корова, питво двору забирає решту; на продаж нема")
    # будова: руки пори, ТРЕБА/МОЖНА, наперед (doslidzhennya/budova.md §7)
    zn_ch = {r_[0]: chyslo(r_[1]) for r_ in m.get("znos", {}).get("hrupy", [])}
    tysk += BUDOVA.plan(m, y, pora_, misy, roky, pohoda, zn_ch, tysk, k, znak_pory(pora_, args), druha)
    # поле: чи стане рук і тягла на сівбу й жнива (tools/naslidky.py; рішення Дена 29.12.2026)
    znak_ = znak_pory(pora_, args)
    pole_ = NASL.pole(m, pora_, roky, zn_ch, znak_) if len(misy) == 3 else None
    if pole_:
        print(f"Поле: {'жнива' if pora_ == 'літо' else 'сівба'} — треба ≈{pole_['treba']:.0f} л-д, свої руки дають ≈{pole_['ye']:.0f}; тягло — на {pole_['tiahlo']:.0%} смуг")
        tysk += NASL.pole_tysk(pole_, pora_)
    print("\n── Тиск (рішення — за персонажем; рушій не вирішує) ──")
    print("\n".join("! " + t for t in tysk) if tysk else "нема")
    bud_ = m.get("rozbudova", {}).get("budivli", {})
    print("\n".join(NEST.menu(m, pora_, tysk, bud_, roky[misy[-1]])))
    pz = next(p for p in y["sezonnyi_lantsiuh"]["pory"] if p["pora"] == pora_)
    print("Рішення пори: " + "; ".join(pz["rishennia_personazha"]))
    print("Вихід пори (вхід наступної): " + "; ".join(pz["vykhid"]))
    if "--zapysaty" in args:
        if RECHI.spys(m) and znak_pory(pora_, args) not in m["znos"].get("rechi_vypadky", []):
            sys.exit(f"\n!!! Нічого не записано: випадки з речами для {znak_pory(pora_, args)} ще не кинуто. Спершу:\n"
                     f"    python3 tools/yadro.py rechi vypadky {pora_} --rik … (кидок, раз на пору; tools/rechi.py)\n"
                     "  тоді рішення (rechi lahodyty / nova / vtracheno), тоді знову pora … — і вже --zapysaty.")
        if any(t.startswith("будова: ТРЕБА") for t in tysk) and not BUDOVA.rishennia_pory(m, znak_pory(pora_, args)):
            sys.exit("\n!!! Нічого не записано: цієї пори є «будова: ТРЕБА», а рішення будови не записано. Спершу — що вирішив персонаж у розділі:\n"
                     "    python3 tools/yadro.py budova zrobyty <id> --pora … --rik … --ld …   (зроблене)\n"
                     "    python3 tools/yadro.py budova ne <пора> --rik … --chomu \"…\"          (вирішили не будувати)\n"
                     "  тоді вже --zapysaty (doslidzhennya/budova.md §7, /dali крок 3).")
        bez = [r for r in NEST.resursy_tysku(tysk) if not NEST.zapysano(m, znak_pory(pora_, args), r)]
        if bez:
            sys.exit(f"\n!!! Нічого не записано: на нестачу ({', '.join(bez)}) вибору персонажа нема. Спершу:\n"
                     f"    python3 tools/nestachi.py vybir <ресурс> <id|ne> --pora {pora_} --rik … --mis M --chomu \"…\" [--perehlyad \"<місяць>\"]\n"
                     "  (або ключ «nestachi» у файлі рішень пори); варіанти — вище, «Нестача → дія». Тоді вже --zapysaty.")
        if pole_:
            r_ = next(iter(NEST.zapysano(m, znak_, "pole")), {})
            v_ = next((v for v in NEST.dani()["resursy"]["pole"]["vybory"] if v["id"] == r_.get("vybir")), None)
            m["selo"].setdefault("pole", {"_pro": "Яку частку поля двір засіяв (осінь — озиме, весна — яре) і зжав (літо) — від рук, волів і вибору персонажа (tools/naslidky.py) [МОДЕЛЬ]. Урожай року множиться на це (hospodarstvo.py rik)."})[znak_] = \
                {**NASL.pole_z_vyborom(pole_, v_), **({"vybir": v_["id"]} if v_ else {})}
        zapys(m, kinec, nove_zn, pora_, args, tysk, nove_rechi, nestacha)
    else:
        print("\n(нічого не записано; після рішень — той самий запуск з --zapysaty переносить залишки й знос у mayno.json)")


MITKA = re.compile(r"^рахунок рушія на кінець пори «[^»]+» \S+ \[МОДЕЛЬ\]; запис до рушія: ")


def znak_pory(pora_, args):
    if "--rik" not in args or args.index("--rik") + 1 >= len(args):
        sys.exit("потрібно --rik N (напр. --rik 383/84)")
    rik = re.sub(r"\s+", "", args[args.index("--rik") + 1])
    rik = re.sub(r"^(\d{3})/\d?(\d{2})$", r"\1/\2", rik)  # «383/384» і «383/84» — той самий рік
    if pora_ == "зима" and re.fullmatch(r"\d{3}", rik):  # «зима» 385 = грудень 385 → «зима» 385/86, як у знімках
        rik = f"{rik}/{(int(rik) + 1) % 100:02d}"
    return f"«{pora_}» {rik}"


ZHNYVA_Z = 7  # жнива — липень (pobut.md): з липня їдять нове зерно з перших снопів, хоч звіз — восени


def borh_zi_snopiv(m, rik):
    """Скільки зерна врожаю року rik з'їдено з перших снопів до звозу (рушій записав улітку) — відняти від звозу."""
    return m["selo"].get("nestacha_pory", {}).get(f"«літо» {rik}", {}).get("zerno", {}).get("zi_snopiv", 0)


ZNOS_KOROTKO = {"dakh_stiny": "дах і стіни", "pich": "піч", "instrument": "інструмент", "odyah": "одяг", "posud": "посуд", "snasti": "снасті"}


def znimok(m):
    """Рядки таблиці «Господарство на кінець пори» — з mayno.json як він є (після --zapysaty)."""
    s = m["selo"]
    hud = " · ".join(f"{r[0]} {r[1]}" for r in s.get("hudoba", []) if r[0] not in ("собака", "кіт"))
    kom = {r[0]: r[1] for r in s.get("komora", [])}
    sil = next((r[1] for r in s.get("rechi", []) if r[0] == "сіль"), kom.get("сіль", "[?]"))
    zn = " · ".join(f"{ZNOS_KOROTKO.get(r[0], r[0])} {r[1]}" for r in m.get("znos", {}).get("hrupy", []))
    return [["Худоба", hud], ["Зерно", kom.get("зерно", "[?]")], ["Сіно", kom.get("сіно", "[?]")], ["Сіль", sil],
            ["Дрова", kom.get("дрова", "[?]")], ["Солонина", kom.get("солонина", "[?]")], ["Знос (бали 0–10)", zn]]


def tablytsia(rjadky):
    return "\n".join(["| Господарство на кінець пори (рушій, [МОДЕЛЬ]) | |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rjadky])


def zapys(m, kinec, nove_zn, pora_, args, tysk=(), nove_rechi=None, nestacha=None):
    s = m["selo"]
    znak = znak_pory(pora_, args)
    zn = m.setdefault("znos", {})
    zapysani = zn.setdefault("zapysani_pory", [zn["ostannia_pora"]] if zn.get("ostannia_pora") else [])
    if znak in zapysani:
        sys.exit(f"!!! Пору {znak} уже записано — повтор списав би її двічі. Нічого не змінено. (Записані: {', '.join(zapysani)})")
    if zapysani:
        poryadok = list(PORY)
        ochikuvana = poryadok[(poryadok.index(zapysani[-1].split("»")[0].strip("«")) + 1) % 4]
        if pora_ != ochikuvana:
            sys.exit(f"!!! Остання записана пора — {zapysani[-1]}, наступна має бути «{ochikuvana}», а пишеш {znak}. Пори — по черзі; нічого не записано.")
        r0, r1 = (int(re.search(r"\d+", q.split("»")[1]).group()) for q in (zapysani[-1], znak))
        if r1 != r0 + (pora_ == "весна"):
            sys.exit(f"!!! Остання записана пора — {zapysani[-1]}, а пишеш {znak}: пропущено рік. Нічого не записано.")

    tabl_do = znimok(m)  # знімок ПОЧАТКУ пори — до того, як рушій спише пору (15.12.2026, урок циклу 260)
    do_ = {r[0]: r[1] for r in s.get("komora", [])}
    do_["сіль"] = next((r[1] for r in s.get("rechi", []) if r[0] == "сіль"), do_.get("сіль"))
    do_zn = {r[0]: r[1] for r in m.get("znos", {}).get("hrupy", [])}

    def napysaty(r, x, odyn):
        if MITKA.match(r[2]):
            stare = MITKA.sub("", r[2])
        else:  # перший запис рушія — зберегти й колишню кількість, і примітку
            stare = f"{r[1]} — {r[2]}"
        r[1] = f"≈{max(x, 0):.2f} {odyn}".replace(".", ",")
        r[2] = f"рахунок рушія на кінець пори {znak} [МОДЕЛЬ]; запис до рушія: " + stare

    y = json.loads(FY.read_text(encoding="utf-8"))
    odyn = {z["id"]: z["odynytsia"] for z in y["zapasy"]}
    for r in s.get("komora", []):
        zid = KOMORA_ID.get(r[0])
        if zid in kinec and kinec[zid] is not None:
            napysaty(r, kinec[zid], odyn[zid])
    if "sil" in kinec and kinec["sil"] is not None and not any(KOMORA_ID.get(r[0]) == "sil" for r in s.get("komora", [])):
        for r in s.get("rechi", []):
            if r[0] == "сіль":
                napysaty(r, kinec["sil"], "міри")
    for r in m.get("znos", {}).get("hrupy", []):
        if r[0] in nove_zn:
            r[1] = f"{nove_zn[r[0]]:g}".replace(".", ",")
    if nove_rechi:
        RECHI.zapysaty_pory(m, nove_rechi, znak)
    s.setdefault("nestacha_pory", {"_pro": "Скільки чого забракло за пору [МОДЕЛЬ, рахунок рушія]: комора нижче нуля не йде, а нестача лишається тут. zi_snopiv — з'їдено нового зерна до звозу: відняти від звозу того ж року."})[znak] = nestacha or {}
    zn["ostannia_pora"] = znak
    zapysani.append(znak)
    pislia = {r[0]: r[1] for r in s.get("komora", [])}
    pislia["сіль"] = next((r[1] for r in s.get("rechi", []) if r[0] == "сіль"), pislia.get("сіль"))
    dp = [[n, do_[n], pislia[n]] for n in pislia if n in do_ and not n.startswith("_") and do_[n] != pislia[n]]
    dp += [[f"знос: {ZNOS_KOROTKO.get(r[0], r[0])}", do_zn[r[0]], r[1]] for r in m.get("znos", {}).get("hrupy", [])
           if r[0] in do_zn and do_zn[r[0]] != r[1]]
    m.setdefault("pidsumky_por", {})[znak] = {"tablytsia": znimok(m), "tablytsia_do": tabl_do, "do_pislia": dp, "tysk_zapysu": list(tysk)}
    FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nЗаписано в state/mayno.json: залишки комори й бали зносу на кінець пори {znak} (позначено [МОДЕЛЬ] — рахунок рушія).")
    print("Таблиця для «Підсумку пори» (python3 tools/yadro.py pidsumok …):\n" + tablytsia(m["pidsumky_por"][znak]["tablytsia"]))
    print("\n" + do_pislia_tekst(m["pidsumky_por"][znak]))


def do_pislia_tekst(zn):
    """Блок «до → після» для журналу (розділ «Господарство») — зі знімка запису, не з повторного запуску."""
    dp = zn.get("do_pislia")
    if dp is None:
        return ("До → після: знімка початку нема (пору записано до 15.12.2026) — «до» брати з підсумку попередньої пори, "
                "не з повторного запуску рушія.")
    return "\n".join(["До → після за пору (рушій, знімок запису; рішення до запису вже в «до») [МОДЕЛЬ]:"]
                     + [f"- {a}: {b} → {c}" for a, b, c in dp] + ([] if dp else ["- нічого не змінилось"]))


def pidsumok(args, stvoryty=False):
    if not args or args[0] not in PORY or "--rik" not in args:
        sys.exit("pidsumok|znimok <пора> --rik N")
    y, m = load()
    znak = znak_pory(args[0], args)
    ps = m.setdefault("pidsumky_por", {})
    if stvoryty:
        if znak in ps:
            sys.exit(f"Знімок {znak} уже є — не переписую.")
        if znak not in m.get("znos", {}).get("zapysani_pory", []) or m["znos"].get("ostannia_pora") != znak:
            sys.exit(f"Знімок можна зробити лише для останньої записаної пори (зараз — {m.get('znos', {}).get('ostannia_pora')}).")
        ps[znak] = {"tablytsia": znimok(m), "tysk_zapysu": ["(знімок зроблено після запису, 13.12.2026; тиск першого запуску — у журналі циклу)"]}
        FM.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Знімок {znak} записано в state/mayno.json → pidsumky_por.")
    if znak not in ps:
        sys.exit(f"Знімка {znak} нема: спершу `pora … --zapysaty`.")
    print(tablytsia(ps[znak]["tablytsia"]))
    print("\n" + do_pislia_tekst(ps[znak]))


def stan():
    y, m = load()
    k = komora(m)
    e, _ = vrkh_ekv(m)
    print(f"Комора (state/mayno.json → selo.komora; [?] — числа нема): душ {dushi(m)}, ≈{e:.1f} ВРХ-екв")
    if m["selo"].get("stado") and potochna_data(m):
        print(STADO.ryadok(m["selo"]["stado"], *potochna_data(m)))
    for zid, (x, nazva, prym) in k.items():
        print(f"- {nazva}: {'[?]' if x is None else f'{x:g}'} — {prym[:90]}")
    print("Знос (бали 0–10):")
    for r in m.get("znos", {}).get("hrupy", []):
        print(f"- {r[0]}: {r[1]} — {r[2][:90]}")
    if RECHI.spys(m):
        print(f"Речі по одній: {len(RECHI.spys(m))} записів — python3 tools/yadro.py rechi stan")


def perevir():
    y, m = load()
    ids = {z["id"] for z in y["zapasy"]}
    assert set(KOMORA_ID.values()) <= ids, set(KOMORA_ID.values()) - ids
    assert "komora" in m["selo"], "нема selo.komora"
    assert "znos" in m and "hrupy" in m["znos"], "нема znos.hrupy"
    s = m["selo"]
    if "yidtsi" in s:
        assert dushi(m) == len(s["yidtsi"]), f"selo.dushi {dushi(m)}, а в selo.yidtsi {len(s['yidtsi'])}: {', '.join(s['yidtsi'])}"
        import zdorovya
        z, ly = zdorovya.load(), {p["imya"]: p for g in ("lyudy", "bez_viku") for p in json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8")).get(g, [])}
        bez = [i for i in s["yidtsi"] if zdorovya.nar_mis(i, z, ly)[0] is None]
        assert not bez, "selo.yidtsi: нема року народження в lyudy.json (ім'я — точно як там) — " + ", ".join(bez)
        mertvi = [i for i in s["yidtsi"] if zdorovya.mertvyi(ly.get(i, {}), z["lyudy"].get(i))]
        assert not mertvi, "selo.yidtsi: мертві їдять із комори — " + ", ".join(mertvi)
    gids = {g["id"] for g in y["znos"]["hrupy"]}
    for r in m["znos"]["hrupy"]:
        assert r[0] in gids, f"знос: невідома група {r[0]}"
    for r in m["selo"]["komora"]:
        assert r[0] == "_пояснення" or r[0] in KOMORA_ID or r[0] in ("гриби сушені", "горіхи ліщини", "кізяк, солома на паливо") or r[0].startswith("сирі дрова"), f"комора: рядок без id — {r[0]}"
    sd = m["selo"].get("stado")
    if sd:
        st = y.get("stadii")
        assert st, "selo.stado є, а yadro-dani.json → stadii нема"
        ryadky = {r[0] for r in m["selo"]["hudoba"]}
        for _, vyd, stat, nar, n, o in STADO.odynytsi(sd):
            assert vyd in st, f"stado: вид «{vyd}» не в stadii"
            assert o.get("hrupa") in ryadky, f"stado: hrupa «{o.get('hrupa')}» не рядок selo.hudoba ({o.get('id') or stat})"
        ids = [x["id"] for x in sd.get("holovy", [])]
        assert len(ids) == len(set(ids)), "stado: id голів повторюються"
        zv = STADO.zvedennia(sd)
        h = {r[0]: chyslo(r[1]) or 0 for r in m["selo"]["hudoba"]}
        rozb = [f"{k_}: зведення {h.get(k_, 0):g}, stado {n_}" for k_, n_ in zv.items() if h.get(k_, 0) != n_]
        if rozb:
            assert sd.get("rozbizhnosti"), "stado не сходиться з selo.hudoba і не записано в stado.rozbizhnosti: " + "; ".join(rozb)
            print("yadro: увага — stado ≠ selo.hudoba (записано в stado.rozbizhnosti): " + "; ".join(rozb))
    BUDOVA.perevir(m, y)
    if RECHI.spys(m):
        RECHI.perevir(m, y)
    print("yadro: гаразд")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "budova":
        BUDOVA.main(a[1:]); sys.exit(0)
    if a and a[0] == "rechi":
        RECHI.main(a[1:]); sys.exit(0)
    if not a or a[0] not in ("stan", "pora", "perevir", "pidsumok", "znimok") or (a[0] == "pora" and len(a) < 3):
        print(__doc__); sys.exit(2)
    {"stan": lambda: stan(), "perevir": lambda: perevir(), "pora": lambda: pora(a[1:]),
     "pidsumok": lambda: pidsumok(a[1:]), "znimok": lambda: pidsumok(a[1:], stvoryty=True)}[a[0]]()
