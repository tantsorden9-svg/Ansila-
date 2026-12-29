#!/usr/bin/env python3
"""ОБГОРТКА ПОРИ — одна пора симуляції в три фази з зупинками (Ден, 15.12.2026: «спершу малий крок»;
розбір плану — /dali, рушій пори).

  python3 tools/pora.py kydky   <осінь|зима|весна|літо> --rik N   — ФАЗА А: усі кидки пори, по разу
  python3 tools/pora.py zapys   <пора> --rik N                     — ФАЗА Б: рішення з файлу → запис пори
  python3 tools/pora.py perevir <пора> --rik N [--lint-pereviryv "чому"]  — ФАЗА В: перевірки по черзі
  python3 tools/pora.py stan    <пора> --rik N                     — що з пори вже зроблено (нічого не кидає й не пише)

--rik N — ОДИН рік на всі кроки: рік, у якому пора ПОЧИНАЄТЬСЯ (осінь 386, зима 386 = груд. 386 — лют. 387,
весна 387, літо 387; «386/87» для зими теж можна). Обгортка сама дає кожному інструменту його запис року
(yadro: зима «386/87»; zdorovya: 386; аркуш року: 387) і бере погоду пори з аркуша року (journal/kydky.md).

ФАЗА А — kydky (кубики кидають лише наявні інструменти, кожен раз на пору; повторний запуск показує готове):
  1. є аркуш року (tools/rik.py) і попередню пору записано;
  2. випадки з речами — `yadro.py rechi vypadky`;
  3. огляд рушія — `yadro.py pora` БЕЗ --zapysaty (кубиків нема): тиск, ТРЕБА/МОЖНА будови;
  4. здоров'я — `zdorovya.py pora` ПІСЛЯ огляду рушія, з --holod, коли рушій показав, що зерно скінчиться
     цієї пори (голод множить шанс смерті ×1,2 — тому здоров'я не кидають до рушія);
  5. смерть пори — `zdorovya.py smert` для кожного «ПОМИРАЄ ЦІЄЇ ПОРИ» (причина й місяць);
  6. лихо двору — `lykho.py kydok` (вовки, яма, злодій чи потрава, падіж, пожежа; doslidzhennya/lykho-dvoru.md): шанс пори
     × захисти двору (пес, загорода, доглянуті ями, сіно) × погода; що робити з лихом — вирішує персонаж (ключ «lykho»);
  7. нагода пори — `nahoda.py kydok` (удача, §2.9 doslidzhennya/analohy-mekhaniky.md): шанс росте від того, що двір робить цієї пори;
  8. новинки — `novynky.py kydok` (doslidzhennya/zhyvi-mekhaniky.md §4): пам'ять села — хто вміє оборіг, коптильню, загату,
     що пам'ятає з роду кожен у Гайниному дворі, що принесли прийшлі й що бачила в Кінецьполі; нічого не закрито;
  9. громада — `hromada.py kydok` (§5): тиск тла аркуша (данина, похід, грабіж, утікачі) → подія села цієї пори; постава —
     рішення персонажа (ключ «hromada»), кидок «чи прикриє громада» — у фазі Б.
  Зупинка: далі персонаж вирішує, а модель пише journal/rishennia/<N>-<пора>.json (каркас обгортка кладе сама).
  Між А і Б — похід до майстра за межею села, коли двору треба коваль: `maistry.py zamovyty` (кидок раз: дорога, чи живий,
  чи зайнятий); лагодження ковалем у файлі рішень — лише з походом «зроблено» (doslidzhennya/zhyvi-mekhaniky.md §3).
  Там само — спроба зробити новинку вперше: `novynky.py sprobuvaty <id> <пора> --rik N --mis M --chomu "…"` (кидок раз;
  шанс від того, де бачила; не вийшло — праця пропала); будова новинки — лише після вдалої спроби (§4).

ФАЗА Б — zapys: перевіряє файл рішень (місяць у порі, річ і проєкт існують, причина не порожня; нічого не
  вирішує й не підставляє «за замовчуванням») → проводить рішення наявними командами (rechi lahodyty / nova /
  vtracheno, budova toloka / zrobyty / ne, nestachi vybir з добрим хвостом, lykho rishennia, nahoda rishennia), кожне раз (стан — state/pora-hid.json) → `yadro.py pora --zapysaty`
  → таблиця «Підсумку пори», «до → після» і каркас журналу (кидки з рядками kydky.md, рішення, здоров'я).
  Комору (город, забій, торг) поки правлять руками в mayno.json ДО фази Б і пишуть у «inshe» файлу рішень.
  ЗВІЗ — ДО фази А осені (у рядку «зерно» — «звіз N — …»): без нього осінь не кидається, бо голод був би хибний.
  Вибір на нестачу «rizaty», «prodaty_zarano», «kupyty», «zymivlia» мусить змінити числа двору (голови в selo.hudoba
  і selo.stado, сіно в коморі) — обгортка звіряє з числами початку фази А й не запише пору без правки.
  Голод у кидку здоров'я — лише тим, хто їсть із комори (selo.yidtsi); улітку, коли зерно кінчається в липні–серпні,
  голоду нема — нові снопи (нестачу відняти при звозі).
  Втрату від лиха (вівці, зерно, курка, сіно) правлять у mayno.json руками й пишуть в «inshe» з "lykho": id — обгортка
  звіряє голови виду й зерно з числами початку фази А.
  Зупинка: модель пише пору розділу й журнал.

ФАЗА В — perevir: yadro / rechi / hospodarstvo / zdorovya / lykho / nahoda / maistry / novynky / hromada / imena perevir → check.py --lint (розділ цієї пори — за посиланнями журналу)
  → pislya_hlavy.py → domysly.py (що домислила модель, з розд. 265) → кожен кидок пори має посилання «kydky.md:рядок» у журналі циклу. Перше падіння — стоп;
  нічого не відкочується й не перекидається: виправ і запусти perevir знову. Перевірки auditor і lohika — не Python:
  модель проходить їхні списки сама, без агента (Ден, 15.12.2026); обгортка лише нагадує про них, про build_book і коміт.
"""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import yadro as Y  # noqa: E402
import rechi as RECHI  # noqa: E402
import zdorovya as ZD  # noqa: E402
import nahoda as NAH  # noqa: E402
import lykho as LYKHO  # noqa: E402
import maistry as MAI  # noqa: E402
import novynky as NOV  # noqa: E402
import hromada as HROM  # noqa: E402
import spadok as SPAD  # noqa: E402
import shliub as SHL  # noqa: E402  сватання: нагода — кубик, рішення — персонажа (29.12.2026)

FH = ROOT / "state" / "pora-hid.json"
DR = ROOT / "journal" / "rishennia"
FK = ROOT / "journal" / "kydky.md"
FB = ROOT / "doslidzhennya" / "yadro" / "budova-dani.json"
PORY = Y.PORY
PID = Y.PORA_ID
MIS = Y.MIS
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ── роки й імена пори ──
class Pora:
    def __init__(self, pora, rik_arg):
        if pora not in PORY:
            sys.exit(f"Пора — одна з: {', '.join(PORY)}")
        z = re.fullmatch(r"\s*(\d{3,4})(?:\s*/\s*\d{1,4})?\s*", str(rik_arg))
        if not z:
            sys.exit(f"--rik {rik_arg}: потрібен рік, у якому пора починається (осінь 386, зима 386 або 386/87, весна 387)")
        self.p, self.n = pora, int(z.group(1))
        self.rik_y = f"{self.n}/{(self.n + 1) % 100:02d}" if pora == "зима" else str(self.n)
        self.znak = Y.znak_pory(pora, ["--rik", self.rik_y])
        self.kod = ZD.kod_pory(pora, self.n)
        self.rik_ark = ZD.rik_tsyklu(pora, self.n)
        self.misy = PORY[pora]
        self.fail_rishen = DR / f"{self.n}-{PID[pora]}.json"

    def rik_misiatsia(self, mi):
        return self.n + 1 if self.p == "зима" and mi in (1, 2) else self.n

    def poperednia(self):
        i = list(PORY).index(self.p)
        pp = list(PORY)[i - 1]
        nn = self.n - 1 if self.p == "весна" else self.n  # весна N ← зима N−1; решта — той самий рік початку
        return Pora(pp, nn)

    def pohoda(self):
        return ZD.pohoda_arkusha(self.rik_ark).get(self.p)


def run(cmd, tykho=False):
    """Наявна команда репозиторію як окремий процес (журнал кидків пише сама команда, як при ручному запуску)."""
    print(f"\n$ python3 {' '.join(_lap(c) for c in cmd)}")
    r = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    if not tykho:
        print(r.stdout.rstrip())
    if r.stderr.strip():
        print(r.stderr.rstrip())
    return r


def _lap(c):
    return f'"{c}"' if (" " in c or not c) else c


def mayno():
    return json.loads((ROOT / "state" / "mayno.json").read_text(encoding="utf-8"))


def hid_vse():
    return json.loads(FH.read_text(encoding="utf-8")) if FH.exists() else {}


def hid(p):
    return hid_vse().get(p.znak, {})


def hid_zberehty(p, **kv):
    v = hid_vse()
    e = v.setdefault(p.znak, {})
    e.update(kv)
    FH.write_text(json.dumps(v, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stop(t):
    print(f"\n■ СТОП: {t}")
    sys.exit(1)


# ── де в журналі кидків ──
def kydky_ryadky():
    return FK.read_text(encoding="utf-8").splitlines() if FK.exists() else []


def blok_kydka(ryadky, i):
    """(перший, останній) рядок блоку журналу кидків (від «## …» до наступного «## »), що містить рядок i (1-based)."""
    a = i
    while a > 1 and not ryadky[a - 1].startswith("## "):
        a -= 1
    b = i
    while b < len(ryadky) and not ryadky[b].startswith("## "):
        b += 1
    return a, b


def ryadok_zdorovya(p, ryadky):
    for i, l in enumerate(ryadky, 1):
        if l.startswith(f"=== Здоров'я, {p.kod}") and "ПРОБА" not in l:
            return i
    return None


def ryadky_toloky(p, ryadky):
    return [i for i, l in enumerate(ryadky, 1) if l.startswith("Толока на «") and f"({p.znak})" in l]


def kydky_pory(p):
    """[(що, рядок kydky.md)] — кидки цієї пори, які знає обгортка."""
    ry = kydky_ryadky()
    o = []
    rv = RECHI.ryadok_kydkiv(p.znak)
    if rv:
        o.append((f"випадки з речами {p.znak}", rv))
    rz = ryadok_zdorovya(p, ry)
    if rz:
        o.append((f"здоров'я {p.kod}", rz))
    for i, l in enumerate(ry, 1):
        if l.startswith("=== Смерть:") and f"(пора {p.kod})" in l:
            o.append((l[4:l.index(" —")] if " —" in l else l[:60], i))
    o += [(ry[i - 1][:70], i) for i in ryadky_toloky(p, ry)]
    rl = LYKHO.ryadok_kydka(p.znak)
    if rl:
        o.append((f"лихо пори {p.znak}", rl))
    o += [(f"відповідь на лихо {shcho}", i) for shcho, i in LYKHO.ryadky_vidpovidei(p.znak)]
    o += [(f"майстер {shcho}", i) for shcho, i in MAI.ryadky_kydkiv(p.znak)]
    rn = NAH.ryadok_kydka(p.znak)
    if rn:
        o.append((f"нагода пори {p.znak}", rn))
    rv_ = NOV.ryadok_kydka(p.znak)
    if rv_:
        o.append((f"новинки {p.znak}", rv_))
    o += [(f"спроба новинки {shcho}", i) for shcho, i in NOV.ryadky_sprob(p.znak)]
    rh = HROM.ryadok_kydka(p.znak)
    if rh:
        o.append((f"громада {p.znak}", rh))
    o += [(f"громада, рішення {shcho}", i) for shcho, i in HROM.ryadky_rishen(p.znak)]
    o += [("добрий хвіст " + l.split(";")[1].strip(), i) for i, l in enumerate(ry, 1) if l.startswith(f"Добрий хвіст — {p.znak};")]
    return o


# ── ФАЗА А ──
def holod_nazvy():
    y = json.loads(Y.FY.read_text(encoding="utf-8"))
    return [z["nazva"] for z in y["zapasy"] if z["id"] in HOLOD_ZAPASY]


# Голод для кидка здоров'я (--holod, ×1,2 до смерті): рушій показав, що ЗЕРНО скінчиться цієї пори.
# Ден, 15.12.2026: «Лише зерно» — інша їжа (ріпа, м'ясо, риба) кінчається щозими й заміняється.
HOLOD_ZAPASY = ("zerno",)


def tysk_z_vyvodu(t):
    if "── Тиск" not in t:
        return []
    return [l[2:] for l in t.split("── Тиск", 1)[1].splitlines() if l.startswith("! ")]


MIS_NOM = {v: k for k, v in MIS.items()}
ZHNYVA_Z = Y.ZHNYVA_Z


def mis_tysku(t):
    """Місяць (числом) із рядка тиску «…: СКІНЧИТЬСЯ в серп. (…)»."""
    z = re.search(r"СКІНЧИТЬСЯ в (\S+)", t)
    return MIS_NOM.get(z.group(1)) if z else None


def zviz_vneseno(m, rik):
    """Чи звіз урожаю року rik уже внесено в комору: рядок «зерно» в selo.komora має «звіз <rik>»
    (саме «звіз», не «при звозі» — так пишуть, що відняти НАПЕРЕД)."""
    ryad = next((r for r in m["selo"].get("komora", []) if r[0] == "зерно"), None)
    return bool(ryad and re.search(rf"(?<![А-Яа-яІіЇїЄєҐґ'])звіз {rik}(?!\d)", " ".join(map(str, ryad[1:]))))


def holod_z_tysku(p, holod_tysk):
    """(голод?, чому) для кидка здоров'я. Літо: якщо зерно кінчається в липні чи серпні — нові снопи вже є,
    голоду нема (нестачу відняти при звозі). Голод — коли зерна нема ДО жнив або восени–взимку–навесні."""
    if not holod_tysk:
        return False, "зерна за оглядом рушія вистачає до кінця пори"
    t = holod_tysk[0]
    if p.p == "літо" and (mis_tysku(t) or 0) >= ZHNYVA_Z:
        return False, f"{t} — але з липня нове зерно з перших снопів; голоду нема, нестачу відняти при звозі"
    return True, t


# Вибір на нестачу, що мусить змінити числа двору (перевірка 15.12.2026: «різати» записали, а стадо лишилось те саме).
# Обгортка знімає числа на початку фази А і перед записом пори дивиться, чи правку зроблено.
PRAVKA_NESTACHI = {
    "rizaty": (("hudoba", "stado"), -1, "менше голів і в selo.hudoba, і в selo.stado (сіно рушій рахує зі stado)"),
    "prodaty_zarano": (("hudoba", "stado"), -1, "менше голів і в selo.hudoba, і в selo.stado (сіно рушій рахує зі stado)"),
    "kupyty": (("sino",), +1, "більше сіна в selo.komora «сіно»"),
    "zymivlia": (("sino",), +1, "більше сіна в selo.komora «сіно» (позичене чи виміняне)"),
}
HOLOVY = ("корови", "воли", "молодняк ВРХ", "вівці", "коні")
# Запаси, які звіряються так само, як голови: рядок комори (сіль — ще й у selo.rechi) → ключ знімка
ZAPASY = {"зерно": "zerno", "сіно": "sino", "дрова": "drova", "сіль": "sil"}

# Вибір на нестачу, після якого запас мусить прибути (скільки — запис у «inshe» з vyd і zmina)
PRYBUTOK = {"kupyty": "сіно", "zymivlia": "сіно", "zerno_vyminiaty": "зерно", "zerno_pozychyty": "зерно",
            "drova_rubaty": "дрова", "drova_vyminiaty": "дрова", "drova_vliku": "дрова"}


def chysla_dvoru(m):
    """Голови худоби (selo.hudoba), сіно й зерно в коморі — те, що мусить змінитись після вибору на нестачу чи лиха."""
    hol = sum(Y.chyslo(r[1]) or 0 for r in m["selo"]["hudoba"] if r[0] in HOLOVY)
    kom = {r[0]: Y.chyslo(r[1]) or 0 for r in m["selo"].get("rechi", []) if r[0] == "сіль"}
    kom.update({r[0]: Y.chyslo(r[1]) or 0 for r in m["selo"].get("komora", [])})
    return {"hudoba": hol, "stado": round(Y.vrkh_ekv(m)[0], 2), **{kl: round(kom.get(n, 0), 2) for n, kl in ZAPASY.items()}, "vydy": {r[0]: Y.chyslo(r[1]) or 0 for r in m["selo"]["hudoba"]}}


def zminy_pory(p, d, m, poch):
    """Що мусило змінитись у числах двору від УСІХ джерел пори разом (лихо, громада, нагода, «inshe» з «zmina»).
    Повертає ([(ключ, lo, hi, звідки)], [помилки запису]); ключ — вид із selo.hudoba, «zerno», «sino», «drova» чи «sil»;
    lo/hi — найменша й найбільша зміна від цього джерела (None — не обмежено)."""
    z, o = [], []

    def dod(kl, zmina, zvidky, bez_zminy=False, mozhlyvo=False):
        lo, hi = (min(zmina, 0), max(zmina, 0)) if (bez_zminy or mozhlyvo) else (zmina, zmina)
        z.append((kl, lo, hi, zvidky + (" [bez_zminy]" if bez_zminy else "")))

    def zap(pole, id_):
        return [x for x in d.get("inshe", []) if x.get(pole) == id_]

    def bz(zz):
        return any(str(x.get("bez_zminy", "")).strip() for x in zz)

    e = LYKHO.lykho_pory(m, p.znak) or {}
    for q in e.get("vypalo", []):
        pr = dict(q.get("pravka") or {})
        if not pr:
            continue
        rr = q.get("rishennia") or {}
        mn = next((v.get("vtrata_pry_uspikhu") for v in LYKHO.lykha()[q["id"]]["vybory"] if v["id"] == rr.get("vybir")), None)
        if mn is not None and rr.get("vyjshlo"):
            for k_ in ("zerno", "sino_chastka"):
                if k_ in pr:
                    pr[k_] = round(pr[k_] * mn, 2)
        zz = zap("lykho", q["id"])
        if not zz:
            o.append(f"лихо «{q['nazva']}» ({q['vtrata']}): нема запису в «inshe» з \"lykho\": \"{q['id']}\" — що правили руками")
            continue
        nz = f"лихо «{q['nazva']}»"
        if pr.get("holovy"):
            dod(pr["holovy"], -pr.get("skilky", 1), nz, bz(zz))
        if pr.get("zerno"):
            dod("zerno", -pr["zerno"], nz, bz(zz))
        if pr.get("sino_chastka"):
            dod("sino", -round(poch.get("sino", 0) * pr["sino_chastka"], 2), nz, bz(zz))
    for e in HROM.podii_pory(HROM.load(), p.znak):
        pr = (e.get("rishennia") or {}).get("pravka")
        zz = zap("hromada", e["id"])
        if not pr or not zz:
            continue  # без запису — скаже HROM.pravky
        nz = f"громада «{e['id']}»"
        if pr.get("holovy"):
            dod(pr["holovy"], -pr["skilky"], nz, bz(zz))
        if pr.get("zerno"):
            dod("zerno", -pr["zerno"], nz, bz(zz))
    pad = m["selo"].get("padizh_sina", {}).get(str(p.n), {}) if p.p == "весна" else {}
    if pad.get("pravka"):
        zz = [x for x in d.get("inshe", []) if x.get("brak_sina")]
        if not zz:
            o.append("після зими без сіна впали голови (" + ", ".join(f"{k_} −{v}" for k_, v in pad["pravka"].items())
                     + ") — нема запису в «inshe» з \"brak_sina\": true; зняти зі stado й hudoba руками")
        else:
            for k_, v in pad["pravka"].items():
                dod(k_, -v, "зима без сіна")
    nah = NAH.nahoda_pory(m, p.znak) or {}
    pr = (nah.get("rishennia") or {}).get("pravka")
    if pr:
        zz = zap("nahoda", nah["vypalo"])
        if not zz:
            o.append(f"нагода «{nah['nazva']}» → {nah['rishennia']['vybir']}: {pr['holovy']} +{pr['skilky']} — нема запису в «inshe» з "
                     f"\"nahoda\": \"{nah['vypalo']}\" — що правили руками")
        else:
            dod(pr["holovy"], pr["skilky"], f"нагода «{nah['nazva']}»", bz(zz), pr.get("mozhlyvo", False))
    for x in d.get("inshe", []):
        if x.get("vyd") and isinstance(x.get("zmina"), (int, float)):
            dod(ZAPASY.get(x["vyd"], x["vyd"]), x["zmina"], f"«inshe»: {x.get('shcho', x['vyd'])}")
    for kl, v in hid(p).get("avto", {}).items():  # що списали самі команди рішень: харч толоки, дрова на будову
        dod(kl, v, "рушій списав сам (толока, будова)")
    return z, o


def pravky_lykha(p, d, m):
    """Числа двору проти початку фази А — РАЗОМ по всіх джерелах пори (лихо, громада, нагода, вибір на нестачу, «inshe»):
    дві втрати однієї вівці мусять дати −2, приблуда й данина — нуль. Плюс записи «inshe» для кожного джерела."""
    poch = hid(p).get("pochatok") or {}
    z, o = zminy_pory(p, d, m, poch)
    o += HROM.pravky(p.znak, d)
    if "vydy" not in poch:
        if z:
            print("(чисел початку пори нема — фазу А кинуто до 16.12.2026; перевір руками: " + "; ".join(f"{k} {lo:+g}…{hi:+g} ({zv})" for k, lo, hi, zv in z) + ")")
        return o
    zaraz = chysla_dvoru(m)
    vybory = {x.get("vybir") for x in d.get("nestachi", [])}
    minus_holovy = bool(vybory & {"rizaty", "prodaty_zarano"})
    INF = float("inf")
    sumy = {}
    for kl, lo, hi, zv in z:
        s = sumy.setdefault(kl, [0.0, 0.0, []])
        s[0] += lo
        s[1] += hi
        s[2].append(f"{zv} {lo:+g}" if lo == hi else f"{zv} {lo:+g}…{hi:+g}")
    def zvirka(kl, nazva, bulo, stalo, dopusk):
        """Стало = було + записані зміни, з обох боків; виду без жодного джерела — зміна 0. Нижче нуля запас не йде."""
        lo, hi, zv = sumy.get(kl, [0.0, 0.0, []])
        lo_ = -INF if (minus_holovy and kl in HOLOVY) else lo
        if max(bulo + lo_, 0) - dopusk <= stalo <= max(bulo + hi, 0) + dopusk:
            return
        treba = f"{lo:+g}" if lo == hi else f"від {lo:+g} до {hi:+g}"
        if lo_ == -INF:
            treba = f"не більше {hi:+g} (різали чи продали — ще менше)"
        o.append(f"{nazva}: на початку пори {bulo:g}, зараз {stalo:g} (зміна {stalo - bulo:+.4g}); за джерелами пори разом — {treba}: "
                 + ("; ".join(zv) or "жодного запису про зміну"))

    for kl in sorted(set(poch["vydy"]) | set(zaraz["vydy"])):
        zvirka(kl, kl, poch["vydy"].get(kl, 0), zaraz["vydy"].get(kl, 0), 0.01)
    for nazva, kl in ZAPASY.items():
        if kl in poch:  # дрова й сіль — у знімках з 29.12.2026
            zvirka(kl, nazva, poch[kl], zaraz[kl], 0.03)
    if minus_holovy:
        hi_hol = sum(hi for kl, (lo, hi, zv) in sumy.items() if kl in HOLOVY)
        rizn_hol = zaraz["hudoba"] - poch.get("hudoba", 0)
        if rizn_hol > hi_hol - 1 + 0.01:
            o.append(f"нестача → різати чи продати: голів на початку пори {poch.get('hudoba', 0):g}, зараз {zaraz['hudoba']:g} "
                     f"(зміна {rizn_hol:+g}); інші джерела пори вже дають {hi_hol:+g} — під ніж чи на продаж мусить піти ще хоч одна голова")
    for v in sorted(vybory & set(PRYBUTOK)):
        n = PRYBUTOK[v]
        if ZAPASY[n] in poch and not any(x.get("vyd") == n and isinstance(x.get("zmina"), (int, float)) and x["zmina"] > 0 for x in d.get("inshe", [])):
            o.append(f"нестача → {v}: «{n}» мусить прибути — запиши скільки в «inshe»: {{\"vyd\": \"{n}\", \"zmina\": +N, …}}")
    if o:
        o.append("(зміна, якої не дали кидки — ягнята, торг, сінокіс, рубка: у «inshe» {\"vyd\": \"вівці\" (чи інший рядок худоби, або зерно|сіно|дрова|сіль), \"zmina\": ±N, \"shcho\": …, \"chomu\": …}; "
                 "\"bez_zminy\": \"чому\" у записі джерела — лише коли втрати справді не було, напр. відкупились іншим)")
    return o


def pravky_nestach(p, d, m):
    """Список вибраних на нестачу варіантів, чиїх правок у mayno.json нема (порівняно з початком фази А)."""
    poch = hid(p).get("pochatok")
    zaraz = chysla_dvoru(m)
    o = []
    for x in d.get("nestachi", []):
        tr = PRAVKA_NESTACHI.get(x.get("vybir"))
        if not tr:
            continue
        kluchi, znak_, shcho = tr
        if not poch:
            print(f"(вибір «{x['vybir']}»: чисел початку пори нема — фазу А кинуто до 16.12.2026; перевір руками: {shcho})")
            continue
        for kl in kluchi:
            if kl in poch and (zaraz[kl] - poch[kl]) * znak_ <= 0:
                o.append(f"nestachi «{x['resurs']}» → {x['vybir']}: у mayno.json нема правки ({kl}) — треба {shcho}; "
                         f"на початку пори {poch[kl]:g}, зараз {zaraz[kl]:g}")
    return o


def kydky(p):
    m = mayno()
    zn = m.get("znos", {})
    ph = p.pohoda()
    print(f"═══ ФАЗА А — кидки пори {p.znak} (рушій --rik {p.rik_y}; здоров'я --rik {p.n}; аркуш року {p.rik_ark}) ═══")
    if not ph:
        stop(f"аркуша року {p.rik_ark} нема (або в ньому нема погоди пори «{p.p}»). Спершу кидок року, один раз:\n"
             f"    python3 tools/rik.py {p.rik_ark} <урожай {p.rik_ark - 1}: провал|поганий|середній|добрий>")
    print(f"Погода пори з аркуша року: «{ph}»")
    if p.znak in zn.get("zapysani_pory", []):
        print(f"Пору {p.znak} уже ЗАПИСАНО — кидки давно готові. Далі — фаза В: python3 tools/pora.py perevir {p.p} --rik {p.n}")
        for shcho, i in kydky_pory(p):
            print(f"- {shcho}: journal/kydky.md:{i}")
        return
    merlyi = SPAD.merlyi_do(ZD.indeks(p.p, p.n))
    if merlyi:
        stop(f"оповідач ({merlyi}) помер минулої пори — спершу спадок і новий оповідач:\n"
             "    python3 tools/spadok.py hotovnist → spadok.py opys → розподілити journal/spadok/<id>.json → стан (geroi, картка, lyudy, rodovid, їдці, руки, борги, цілі) → spadok.py perevir")
    pp = p.poperednia()
    if zn.get("zapysani_pory") and pp.znak not in zn["zapysani_pory"]:
        stop(f"попередню пору {pp.znak} ще не записано (остання — {zn['zapysani_pory'][-1]}). Пори — по черзі.")
    if p.p == "осінь" and p.kod not in ZD.load().get("pory", {}) and not zviz_vneseno(m, p.n):
        stop(f"звозу {p.n} в коморі нема. Осінь кидати лише після звозу: урожай {p.n} — з аркуша року {p.rik_ark} (§1), "
             f"чистими (мінус насіння, частка reiks, з'їдене з перших снопів ≈{Y.borh_zi_snopiv(m, p.n):.2f} — писати «… − N з'їдено до звозу») — вписати в mayno.json selo.komora «зерно» "
             f"з «звіз {p.n} — …» і в «inshe» файлу рішень; тоді kydky знову. Інакше голод у кидку здоров'я буде хибним.")
    borh = Y.borh_zi_snopiv(m, p.n) if p.p == "осінь" and p.kod not in ZD.load().get("pory", {}) else 0
    if borh > 0.05:
        ryad = " ".join(map(str, next(r for r in m["selo"]["komora"] if r[0] == "зерно")[1:])).split(f"звіз {p.n}", 1)[-1]
        z_ = re.search(r"(\d+(?:[.,]\d+)?)\s+з'їдено до звозу", ryad)
        if not z_ or float(z_.group(1).replace(",", ".")) < borh - 0.05:
            stop(f"звіз {p.n} внесено без боргу: улітку з перших снопів з'їдено ≈{borh:.2f} міри (selo.nestacha_pory). "
                 f"Відняти від звозу й написати в рядку «зерно»: «звіз {p.n} — … − {borh:.2f} з'їдено до звозу …»; тоді kydky знову.")
    if "pochatok" not in hid(p):
        # знімок — ПІСЛЯ перевірок (аркуш, черга пір, звіз осені): інакше зупинений запуск лишав знімок без звозу
        # (осінь 387: «зерно на початку пори 0»), і фаза Б рахувала звіз як втрату; до ручних правок комори й стада
        hid_zberehty(p, pochatok=chysla_dvoru(m))
    # 2. випадки з речами
    if p.znak in zn.get("rechi_vypadky", []):
        print(f"\n1) Випадки з речами {p.znak} — уже кинуто:")
        print("\n".join(RECHI.pokazaty_vypadky(m, p.znak)))
    else:
        print("\n1) Випадки з речами — кидок:")
        r = run(["tools/yadro.py", "rechi", "vypadky", p.p, "--rik", p.rik_y])
        if r.returncode:
            stop("кидок випадків не пройшов — нічого далі не кидаю")
    # 3. огляд рушія (без кубиків)
    print("\n2) Огляд рушія (кубиків нема, нічого не пише):")
    r = run(["tools/yadro.py", "pora", p.p, ph, "--rik", p.rik_y])
    if r.returncode:
        stop("рушій не порахував пору — виправ дані й запусти kydky знову (кинуте вже не перекидається)")
    tysk = tysk_z_vyvodu(r.stdout)
    holod_tysk = [t for t in tysk if any(t.startswith(f"{n}: СКІНЧИТЬСЯ") for n in holod_nazvy())]
    # 4. здоров'я — після огляду рушія
    z = ZD.load()
    e = hid(p)
    if p.kod in z.get("pory", {}):
        holod = e.get("holod")
        print(f"\n3) Здоров'я {p.kod} — уже кинуто" + ("" if holod is None else f" ({'з голодом' if holod else 'без голоду'})")
              + (f": journal/kydky.md:{ryadok_zdorovya(p, kydky_ryadky())}" if ryadok_zdorovya(p, kydky_ryadky()) else ""))
    else:
        holod, chomu = holod_z_tysku(p, holod_tysk)
        print(f"\n3) Здоров'я {p.kod} — кидок; голод: {'ТАК' if holod else 'ні'} ({chomu})")
        cmd = ["tools/zdorovya.py", "pora", p.p, "--rik", str(p.n), "--pohoda", ph] + (["--holod"] if holod else [])
        r = run(cmd)
        if r.returncode:
            stop("кидок здоров'я не пройшов — нічого далі не кидаю")
        hid_zberehty(p, holod=holod, holod_chomu=chomu)
    # 5. смерть пори: причина й місяць
    z = ZD.load()
    k = ZD.indeks(p.p, p.n)
    pomre = [i for i, h in z["lyudy"].items() if h.get("pomre_pory", {}).get("k") == k and not h.get("smert")]
    for imya in pomre:
        print(f"\n4) ПОМИРАЄ цієї пори — {imya}: причина й місяць (кидок)")
        r = run(["tools/zdorovya.py", "smert", imya, "--pora", p.p, "--rik", str(p.n)])
        if r.returncode:
            stop(f"кидок смерті «{imya}» не пройшов")
    if p.p == "весна" and mayno()["selo"].get("stado"):
        if str(p.n) in mayno()["selo"].get("pryplid", {}):
            i = next((i for i, l in enumerate(kydky_ryadky(), 1) if l.startswith(f"Приплід — «весна» {p.n}")), None)
            print(f"\n4б) Приплід {p.n} — уже кинуто" + (f" (journal/kydky.md:{i})" if i else ""))
        else:
            print("\n4б) Приплід — отел, окіт, виводок (кидок на тих, хто перезимував):")
            r = run(["tools/hospodarstvo.py", "pryplid", str(p.n)])
            if r.returncode:
                stop("кидок приплоду не пройшов — нічого далі не кидаю")
    # 6. лихо двору — після огляду рушія (тиск сіна), до нагоди
    ly = LYKHO.lykho_pory(mayno(), p.znak)
    if ly:
        print(f"\n5) Лихо двору {p.znak} — уже кинуто:\n" + LYKHO.opys(ly))
    else:
        print("\n5) Лихо двору — кидок (шанс пори × захисти двору × погода):")
        sino_brak = any(t.lower().startswith("сіно") and ("бракує" in t or "СКІНЧИТЬСЯ" in t) for t in tysk)
        r = run(["tools/lykho.py", "kydok", p.p, "--rik", str(p.n), "--pohoda", ph] + (["--sino-brak"] if sino_brak else []))
        if r.returncode:
            stop("кидок лиха не пройшов — нічого далі не кидаю")
    # 7. нагода пори — після всього, що могло змінити двір цієї пори
    nah = NAH.nahoda_pory(mayno(), p.znak)
    if nah:
        print(f"\n6) Нагода пори {p.znak} — уже кинуто:\n" + NAH.opys(nah))
    else:
        print("\n6) Нагода пори — кидок (шанс від того, що двір робить цієї пори):")
        r = run(["tools/nahoda.py", "kydok", p.p, "--rik", str(p.n), "--pohoda", ph])
        if r.returncode:
            stop("кидок нагоди не пройшов — нічого далі не кидаю")
    # 8. новинки — після нагоди: похід до майстра цієї пори ще попереду (між А і Б), тому Кінецьпіль — з минулих походів пори
    if NOV.kydok_pory(mayno(), p.znak):
        print(f"\n7) Новинки {p.znak} — уже кинуто (journal/kydky.md:{NOV.ryadok_kydka(p.znak)})")
    else:
        print("\n7) Новинки — пам'ять села: хто вміє оборіг, коптильню, загату; що пам'ятають у дворі з роду:")
        r = run(["tools/novynky.py", "kydok", p.p, "--rik", str(p.n)])
        if r.returncode:
            stop("кидок новинок не пройшов — нічого далі не кидаю")
    # 9. громада перед зовнішньою силою — подія з тла аркуша
    if HROM.kydok_pory(mayno(), p.znak):
        print(f"\n8) Громада {p.znak} — уже кинуто (journal/kydky.md:{HROM.ryadok_kydka(p.znak)})")
        for e in HROM.podii_pory(mayno(), p.znak):
            print(HROM.opys(e))
    else:
        print("\n8) Громада — тиск тла аркуша на село цієї пори:")
        r = run(["tools/hromada.py", "kydok", p.p, "--rik", str(p.n)])
        if r.returncode:
            stop("кидок громади не пройшов — нічого далі не кидаю")
    # 10. сватання — раз на рік, восени: рік симуляції починається з цієї осені
    if p.p == "осінь":
        if SHL.kydok_roku(p.n + 1):
            print(f"\n9) Сватання {p.n + 1} — уже кинуто (journal/kydky.md:{SHL.ryadok_kydka(p.n + 1)})")
            SHL.stan()
        else:
            print("\n9) Сватання — чи трапилась нагода (рішення — персонажа, ключ «shliub»):")
            r = run(["tools/shliub.py", "kydok", str(p.n + 1)])
            if r.returncode:
                stop("кидок сватання не пройшов — нічого далі не кидаю")
    if p.p == "осінь":
        print("\nХто далі, якби оповідач помер цього року (кубика нема, лише нагад — бракує в стані дописати цього року):")
        SPAD.hotovnist()
    # підсумок фази
    print("\n══ Кидки пори (журнал кидків) ══")
    for shcho, i in kydky_pory(p):
        print(f"- {shcho}: journal/kydky.md:{i}")
    print("\n══ Тиск рушія на початок пори (рішення — персонажа) ══")
    print("\n".join("! " + t for t in tysk) if tysk else "нема")
    z = ZD.load()
    nemovlia = [i for i, h in z["lyudy"].items() if h.get("k_nar") == k and i.startswith("Немовля")]
    if nemovlia:
        print("Немовля без імені: " + ", ".join(nemovlia) + " — ім'я: python3 tools/zdorovya.py imya … (коли й чи дають — за звичаєм і рішенням родини)")
    karkas_rishen(p)
    print(f"\n■ СТОП фази А. Далі: персонаж вирішує з тиску й кидків; модель пише {p.fail_rishen.relative_to(ROOT)} "
          f"(«hotovo»: true), ручні правки комори — у mayno.json; тоді: python3 tools/pora.py zapys {p.p} --rik {p.n}")


# ── файл рішень ──
KARKAS = {
    "_yak": ("Рішення персонажа пори — пише модель ПІСЛЯ кидків і тиску (фаза А). У кожного рішення — місяць (число), "
             "хто, чому (з характеру й тиску). Обгортка лише перевіряє й проводить наявними командами; нічого не вирішує сама. "
             "rechi: dija lahodyty|nova|vtracheno, rich — точна назва з `yadro.py rechi stan`, shtuka K (для кількох штук; "
             "vtracheno без shtuka — штука з випадку пори; іншу — \"inshu\": true), mis, khto (lahodyty), zvidky (nova), chomu. "
             "budova: dija zrobyty (id з budova-dani.json, ld, mis, chomu; toloka {\"klyche\": \"…\"|\"громада\", \"dniv\": D}; na; ponad) "
             "або dija ne (chomu). nestachi: вибір на нестачу з «Нестача → дія» рушія — {resurs: \"sino\", vybir: id з "
             "nestachi-dani.json або \"ne\" (тоді perehlyad — місяць, коли повернутися), mis, chomu; nazva — для нової луки}. "
             "lykho: на кожне лихо, що випало у фазі А, — що персонаж робить: {id: id лиха, vybir: id з переліку лиха, mis "
             "(не раніше, ніж сталося), chomu}; вибір із шансом кидається раз; «lahodyty_zahorodu» чи «vypalyty_yamy» — ще й "
             "робота в «budova». Втрату (вівці, зерно, курка, сіно) — руками в mayno.json і в «inshe» з \"lykho\": id. "
             "Робота коваля (у khto чи zvidky — «коваль») — лише після походу `tools/maistry.py zamovyty <пора> --rik N "
             "<майстер> <робота> --rich \"…\" --mis M --chomu \"…\"` з виходом «зроблено»: ім'я майстра в khto/zvidky, "
             "плата — в «inshe» з \"maister\": id походу. "
             "Новинка (оборіг, коптильня, загата), якої двір ще не робив, — у «budova» лише після вдалої спроби цієї пори "
             "`tools/novynky.py sprobuvaty <id> <пора> --rik N --mis M --chomu \"…\"`; кожна спроба — в «inshe» з \"novynka\": id. "
             "hromada: на кожну подію села цієї пори (фаза А, крок «Громада») — {podiia: id, postava: id з переліку, mis (не "
             "раніше події), chomu}; кидок «чи прикриє громада» — раз; втрату — руками в mayno.json і в «inshe» з \"hromada\": id. "
             "nahoda: коли фаза А дала нагоду пори — що персонаж з нею робить: {vybir: id з переліку нагоди, mis (не раніше, "
             "ніж випала), chomu}; числа комори й худоби від нагоди — руками в mayno.json і в «inshe» (худоба — з \"nahoda\": id нагоди). Лихо, громада, нагода й нестача звіряються з mayno.json РАЗОМ: дві втрати — двоє голів, приблуда й данина — нуль; зміну, якої не дали кидки (ягнята, торг, сінокіс, рубка дров, сіль), пиши в «inshe» як {\"vyd\": \"вівці\" (рядок худоби) або зерно|сіно|дрова|сіль, \"zmina\": ±N, \"shcho\", \"mis\", \"chomu\"}; зміна без запису пору не пропустить. "
             "shliub: восени, коли є до кого свататись, — {vybir: svataty|prydyvytys|ni|vesillia, khto: id зі state/shliub.json, mis, chomu}; "
             "весілля — лише по згоді, будь-якої пори; викуп худобою — в «inshe». "
             "inshe: що правили руками (комора, стадо) ПІСЛЯ фази А — {shcho, mis, chomu}; для худоби, зерна, сіна, дров і солі — з vyd і zmina. "
             "Коли все вписано — \"hotovo\": true."),
    "hotovo": False,
    "rechi": [],
    "budova": [],
    "nestachi": [],
    "lykho": [],
    "nahoda": [],
    "hromada": [],
    "shliub": [],
    "inshe": [],
}


def karkas_rishen(p):
    if not p.fail_rishen.exists():
        DR.mkdir(parents=True, exist_ok=True)
        k = {"pora": p.p, "rik": p.n, **KARKAS}
        p.fail_rishen.write_text(json.dumps(k, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nКаркас рішень: {p.fail_rishen.relative_to(ROOT)} (порожній; «hotovo»: false)")


def chytaty_rishennia(p):
    if not p.fail_rishen.exists():
        karkas_rishen(p)
        stop(f"рішень пори ще нема — заповни {p.fail_rishen.relative_to(ROOT)}")
    try:
        d = json.loads(p.fail_rishen.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        stop(f"{p.fail_rishen.relative_to(ROOT)} — не JSON: {e}")
    if d.get("pora") != p.p or d.get("rik") != p.n:
        stop(f"{p.fail_rishen.relative_to(ROOT)}: pora/rik ({d.get('pora')} {d.get('rik')}) не ця пора ({p.p} {p.n})")
    if d.get("hotovo") is not True:
        stop(f"{p.fail_rishen.relative_to(ROOT)}: «hotovo» не true — рішення ще не дописано")
    return d


def mertvi_v_teksti(t, p):
    """Імена померлих до цієї пори в тексті «хто» (коли живого з тим самим ім'ям нема)."""
    t = str(t or "")
    z = ZD.load()["lyudy"]
    dl = json.loads((ROOT / "state" / "lyudy.json").read_text(encoding="utf-8"))
    mer, zhy = set(), set()
    for x in dl.get("lyudy", []) + dl.get("bez_viku", []):
        im = x["imya"].split(" (")[0].strip()
        h = z.get(x["imya"], {})
        tsieiu = h.get("pomre_pory", {}).get("k") == ZD.indeks(p.p, p.n)  # помирає цієї пори — до свого місяця ще міг
        (zhy if tsieiu or not ZD.mertvyi(x, h) else mer).add(im)
    return [im for im in sorted(mer - zhy) if re.search(rf"(?<![\w'’]){re.escape(im)}(?![\w'’])", t)]


def pomylky_rishen(p, d, m):
    pom = []
    imena = {r["rich"]: r for r in RECHI.spys(m)}
    bd = json.loads(FB.read_text(encoding="utf-8"))
    proekty = {x["id"]: x for x in bd["proekty"]}
    zahotovleno = set()  # матеріали, що заготовлять раніше в цьому ж файлі

    def mis_ok(x, de):
        if not isinstance(x.get("mis"), int) or x["mis"] not in p.misy:
            pom.append(f"{de}: mis {x.get('mis')!r} — має бути число з місяців пори {p.misy}")

    def chomu_ok(x, de):
        if not str(x.get("chomu", "")).strip():
            pom.append(f"{de}: chomu порожнє — причина з характеру чи тиску")

    for i, x in enumerate(d.get("rechi", [])):
        de = f"rechi[{i}]"
        if x.get("dija") not in ("lahodyty", "nova", "vtracheno"):
            pom.append(f"{de}: dija {x.get('dija')!r} — lahodyty|nova|vtracheno")
        r = imena.get(x.get("rich"))
        if not r:
            pom.append(f"{de}: речі «{x.get('rich')}» нема — точна назва з `yadro.py rechi stan`")
        mis_ok(x, de)
        chomu_ok(x, de)
        if x.get("dija") == "lahodyty" and not str(x.get("khto", "")).strip():
            pom.append(f"{de}: lahodyty без khto")
        for im in mertvi_v_teksti(x.get("khto"), p):
            pom.append(f"{de}: khto — {im} вже помер(ла); мертві не працюють")
        if x.get("dija") == "nova" and not str(x.get("zvidky", "")).strip():
            pom.append(f"{de}: nova без zvidky (хто зробив, за що виміняли)")
        if r:
            n = len(RECHI.baly(r))
            sh = x.get("shtuka")
            if sh is not None and not (isinstance(sh, int) and 1 <= sh <= n):
                pom.append(f"{de}: shtuka {sh!r} — є 1…{n}")
            if sh is None and n > 1 and x.get("dija") != "vtracheno":
                pom.append(f"{de}: «{r['rich']}» — {n} штук; shtuka котра")
    ne = 0
    for i, x in enumerate(d.get("budova", [])):
        de = f"budova[{i}]"
        if x.get("dija") == "ne":
            ne += 1
            chomu_ok(x, de)
            continue
        if x.get("dija") != "zrobyty":
            pom.append(f"{de}: dija {x.get('dija')!r} — zrobyty|ne")
            continue
        if x.get("id") not in proekty:
            pom.append(f"{de}: проєкту «{x.get('id')}» нема в budova-dani.json")
        if not isinstance(x.get("ld"), (int, float)) or x["ld"] <= 0:
            pom.append(f"{de}: ld {x.get('ld')!r} — людино-днів, число > 0")
        mis_ok(x, de)
        chomu_ok(x, de)
        t = x.get("toloka")
        pr = proekty.get(x.get("id"), {})
        if t is not None and not (isinstance(t, dict) and str(t.get("klyche", "")).strip()):
            pom.append(f"{de}: toloka — {{\"klyche\": \"двори через кому\" або \"громада\", \"dniv\": D}}")
        elif t is not None and pr and not pr.get("toloka"):
            pom.append(f"{de}: на «{pr['nazva']}» толоки не кличуть")
        elif t is not None and pr and pr["typ"] != "zahotivlia" and not (mat_kliuchi(pr.get("material")) & zahotovleno):
            # толока — кидок; не кидати його, коли саму роботу рушій не запише через брак матеріалу
            import budova as B
            brak = [(k_, b_) for k_, _, _, b_, _ in B.material_stan(m, bd, pr.get("material"), p.misy, None, pr["id"]) if b_]
            if brak:
                pom.append(f"{de}: толока на «{pr['nazva']}», а матеріалу бракує: "
                           + "; ".join(f"{bd['materialy'][k_]['nazva']} {b_:g}" for k_, b_ in brak) + " — спершу заготівля")
        if pr.get("typ") == "zahotivlia":
            zahotovleno |= mat_kliuchi(pr.get("material"))
    if ne > 1:
        pom.append("budova: «ne» — одне на пору")
    import nestachi as NEST
    nd = NEST.dani()["resursy"]
    for i, x in enumerate(d.get("nestachi", [])):
        de = f"nestachi[{i}]"
        r = nd.get(x.get("resurs"))
        if not r:
            pom.append(f"{de}: resurs {x.get('resurs')!r} — один з: {', '.join(nd)}")
            continue
        ids = {v["id"]: v for v in r["vybory"]}
        if x.get("vybir") != "ne" and x.get("vybir") not in ids:
            pom.append(f"{de}: vybir {x.get('vybir')!r} — один з: {', '.join(ids)}, ne")
        elif x.get("vybir") != "ne" and p.p not in ids[x["vybir"]]["pory"]:
            pom.append(f"{de}: «{x['vybir']}» не в цю пору (лише {', '.join(ids[x['vybir']]['pory'])})")
        if x.get("vybir") == "ne" and not str(x.get("perehlyad", "")).strip():
            pom.append(f"{de}: «ne» без perehlyad — місяць, коли персонаж повернеться до цього")
        mis_ok(x, de)
        chomu_ok(x, de)
    ly = LYKHO.lykho_pory(m, p.znak)
    vyp = {q["id"]: q for q in (ly or {}).get("vypalo", [])}
    lyd = LYKHO.vsi()
    bachyly = set()
    for i, x in enumerate(d.get("lykho", [])):
        de = f"lykho[{i}]"
        q = vyp.get(x.get("id"))
        if not q:
            pom.append(f"{de}: id {x.get('id')!r} — цієї пори випало: {', '.join(vyp) or 'нічого'}")
            continue
        if x["id"] in bachyly:
            pom.append(f"{de}: одне рішення на лихо")
        bachyly.add(x["id"])
        ids = [v["id"] for v in lyd[x["id"]]["vybory"]]
        if x.get("vybir") not in ids:
            pom.append(f"{de}: vybir {x.get('vybir')!r} — один з: {', '.join(ids)}")
        if isinstance(x.get("mis"), int) and x["mis"] in p.misy and p.misy.index(x["mis"]) < p.misy.index(q["mis"]):
            pom.append(f"{de}: mis {x['mis']} — лихо сталося в {MIS[q['mis']]}, рішення не раніше")
        mis_ok(x, de)
        chomu_ok(x, de)
    for lid, q in vyp.items():
        if lid not in bachyly and not q.get("rishennia"):
            pom.append(f"lykho: цієї пори — «{q['nazva']}» ({MIS[q['mis']]}, {q['vtrata']}): що персонаж робить "
                       f"(vybir: {', '.join(v['id'] for v in lyd[lid]['vybory'])})")
    pom += MAI.pomylky_rishen(p.znak, d, m)
    pom += NOV.pomylky_rishen(p.znak, d, m)
    pom += HROM.pomylky_rishen(p.znak, d, m)
    pom += SHL.pomylky_rishen(p, d, m)
    nah = NAH.nahoda_pory(m, p.znak)
    nd_ = d.get("nahoda", [])
    if nah and nah.get("vypalo") and not nah.get("rishennia") and not nd_:
        pom.append(f"nahoda: цієї пори випала нагода «{nah['nazva']}» ({MIS[nah['mis']]}) — що персонаж з нею робить "
                   f"(vybir: {', '.join(v['id'] for v in next(q for q in NAH.dani()['nahody'] if q['id'] == nah['vypalo'])['vybory'])})")
    if nd_ and not (nah and nah.get("vypalo")):
        pom.append("nahoda: цієї пори нагоди не випало — ключ «nahoda» має бути порожнім")
    if len(nd_) > 1:
        pom.append("nahoda: одне рішення на пору")
    for i, x in enumerate(nd_[:1]):
        de = f"nahoda[{i}]"
        if nah and nah.get("vypalo"):
            ids = [v["id"] for v in next(q for q in NAH.dani()["nahody"] if q["id"] == nah["vypalo"])["vybory"]]
            if x.get("vybir") not in ids:
                pom.append(f"{de}: vybir {x.get('vybir')!r} — один з: {', '.join(ids)}")
            if isinstance(x.get("mis"), int) and x["mis"] in p.misy and p.misy.index(x["mis"]) < p.misy.index(nah["mis"]):
                pom.append(f"{de}: mis {x['mis']} — нагода випала в {MIS[nah['mis']]}, рішення не раніше")
        mis_ok(x, de)
        chomu_ok(x, de)
    for i, x in enumerate(d.get("inshe", [])):
        de = f"inshe[{i}]"
        if not str(x.get("shcho", "")).strip():
            pom.append(f"{de}: shcho порожнє")
        if "vyd" in x or "zmina" in x:
            vydy = [r[0] for r in m["selo"]["hudoba"]] + list(ZAPASY)
            if x.get("vyd") not in vydy or isinstance(x.get("zmina"), bool) or not isinstance(x.get("zmina"), (int, float)):
                pom.append(f"{de}: «vyd» — рядок selo.hudoba чи запас ({', '.join(vydy)}), «zmina» — число (+3, −1)")
        mis_ok(x, de)
        chomu_ok(x, de)
    return pom


def mat_kliuchi(mt):
    """Ключі матеріалів проєкту (рядок, «a|b» чи словник потреби) — множиною."""
    ks = mt.keys() if isinstance(mt, dict) else ([mt] if mt else [])
    return {x for k in ks for x in str(k).split("|")}


def komandy_rishen(p, d):
    """[(ключ, опис, команда)] у порядку проведення: речі, толока перед своїм проєктом, будова."""
    ph = p.pohoda()
    o = []
    for i, x in enumerate(d.get("rechi", [])):
        koly = f"{MIS[x['mis']]} {p.rik_misiatsia(x['mis'])}"
        c = ["tools/yadro.py", "rechi", x["dija"], x["rich"], "--koly", koly, "--mis", str(x["mis"])]
        if x.get("shtuka") is not None:
            c += ["--shtuka", str(x["shtuka"])]
        if x["dija"] == "lahodyty":
            c += ["--khto", x["khto"], "--chomu", x["chomu"]]
        elif x["dija"] == "nova":
            c += ["--zvidky", x["zvidky"]]
        else:
            c += ["--chomu", x["chomu"]] + (["--inshu"] if x.get("inshu") else [])
        o.append((kliuch("rechi", x["dija"], x["rich"], x.get("shtuka"), x["mis"]), f"{koly}: {x['rich']} — {x['dija']}", c))
    for i, x in enumerate(d.get("budova", [])):
        if x["dija"] == "ne":
            o.append((kliuch("budova", "ne"), f"будову відкладено — {x['chomu']}", ["tools/yadro.py", "budova", "ne", p.p, "--rik", p.rik_y, "--chomu", x["chomu"]]))
            continue
        t = x.get("toloka")
        if t:
            o.append((kliuch("toloka", x["id"]), f"толока на {x['id']} — кличе {t['klyche']}",
                      ["tools/budova.py", "toloka", x["id"], "--pora", p.p, "--rik", p.rik_y, "--klyche", t["klyche"], "--mis", str(x["mis"])]))
        c = ["tools/yadro.py", "budova", "zrobyty", x["id"], "--pora", p.p, "--rik", p.rik_y, "--ld", f"{x['ld']:g}", "--pohoda", ph]
        if t:
            c += ["--dniv", str(t.get("dniv", 1))]
        if x.get("na"):
            c += ["--na", x["na"]]
        if x.get("ponad"):
            c += ["--ponad", x["ponad"]]
        o.append((kliuch("budova", x["id"], x["mis"], x["ld"]), f"{MIS[x['mis']]}: {x['id']} {x['ld']:g} л-д — {x['chomu']}", c))
    for x in d.get("nestachi", []):
        c = ["tools/nestachi.py", "vybir", x["resurs"], x["vybir"], "--pora", p.p, "--rik", p.rik_y, "--mis", str(x["mis"]), "--chomu", x["chomu"]]
        if x.get("perehlyad"):
            c += ["--perehlyad", x["perehlyad"]]
        if x.get("nazva"):
            c += ["--nazva", x["nazva"]]
        o.append((kliuch("nestachi", x["resurs"]), f"{MIS[x['mis']]}: нестача «{x['resurs']}» → {x['vybir']} — {x['chomu']}", c))
    for x in d.get("lykho", []):
        o.append((kliuch("lykho", x["id"]), f"{MIS[x['mis']]}: лихо «{x['id']}» → {x['vybir']} — {x['chomu']}",
                  ["tools/lykho.py", "rishennia", p.p, "--rik", str(p.n), x["id"], x["vybir"], "--mis", str(x["mis"]), "--chomu", x["chomu"]]))
    for kl_, op_, c_ in HROM.komandy(p.p, p.n, d):
        o.append((kliuch("hromada", kl_), op_, c_))
    for x in d.get("shliub", []):
        o.append((kliuch("shliub", x["vybir"], x.get("khto")), f"{MIS[x['mis']]}: сватання → {x['vybir']} {x.get('khto', '')} — {x['chomu']}",
                  ["tools/shliub.py", "rishennia", p.p, "--rik", str(p.n), x["vybir"], *(["--khto", x["khto"]] if x.get("khto") else []), "--mis", str(x["mis"]), "--chomu", x["chomu"]]))
    for x in d.get("nahoda", [])[:1]:
        o.append((kliuch("nahoda"), f"{MIS[x['mis']]}: нагода пори → {x['vybir']} — {x['chomu']}",
                  ["tools/nahoda.py", "rishennia", p.p, "--rik", str(p.n), x["vybir"], "--mis", str(x["mis"]), "--chomu", x["chomu"]]))
    # однакові рішення (дві однакові латки) — #1, #2: ключ за змістом, не за місцем у файлі, тож перестановка не повторює й не губить
    bulo = {}
    for j, (kl, op, c) in enumerate(o):
        bulo[kl] = bulo.get(kl, 0) + 1
        o[j] = (f"{kl}#{bulo[kl]}", op, c)
    return o


def kliuch(*ch):
    return json.dumps(ch, ensure_ascii=False)


# ── ФАЗА Б ──
def zapys(p):
    m = mayno()
    zn = m.get("znos", {})
    print(f"═══ ФАЗА Б — рішення й запис пори {p.znak} ═══")
    if p.znak in zn.get("zapysani_pory", []):
        print(f"Пору {p.znak} уже записано — нічого не проводжу. Підсумок і каркас журналу:")
        pidsumok_i_karkas(p)
        return
    if p.znak not in zn.get("rechi_vypadky", []) or p.kod not in ZD.load().get("pory", {}) or not LYKHO.lykho_pory(m, p.znak) \
            or (p.p == "весна" and m["selo"].get("stado") and str(p.n) not in m["selo"].get("pryplid", {})) or not NAH.nahoda_pory(m, p.znak) or not NOV.kydok_pory(m, p.znak) or not HROM.kydok_pory(m, p.znak) \
            or (p.p == "осінь" and not SHL.kydok_roku(p.n + 1)):
        stop(f"кидки пори ще не всі (випадки з речами, здоров'я, приплід навесні, лихо двору, нагода, новинки, громада) — спершу: python3 tools/pora.py kydky {p.p} --rik {p.n}")
    z = ZD.load()
    k = ZD.indeks(p.p, p.n)
    bez = [i for i, h in z["lyudy"].items() if h.get("pomre_pory", {}).get("k") == k and not h.get("smert")]
    if bez:
        stop(f"кидок пори дав «ПОМИРАЄ», а причини й місяця нема: {', '.join(bez)} — спершу: python3 tools/pora.py kydky {p.p} --rik {p.n}")
    d = chytaty_rishennia(p)
    pom = pomylky_rishen(p, d, m)
    if pom:
        stop("файл рішень не пройшов перевірку — нічого не проведено:\n  " + "\n  ".join(pom))
    nema = pravky_nestach(p, d, mayno())
    if nema:
        stop("вибір на нестачу записано, а числа двору не змінено — поправ mayno.json (і «inshe» у файлі рішень), "
             "нічого не проведено; тоді zapys знову:\n  " + "\n  ".join(nema))
    zrobleno = set(hid(p).get("provedeno", []))
    for kl, opys, cmd in komandy_rishen(p, d):
        if kl in zrobleno:
            print(f"✓ уже проведено: {opys}")
            continue
        if kl.startswith('["toloka"'):
            nz = next(x["nazva"] for x in json.loads(FB.read_text(encoding="utf-8"))["proekty"] if x["id"] == cmd[2])
            ry = kydky_ryadky()
            bula = [i for i in ryadky_toloky(p, ry) if ry[i - 1].startswith(f"Толока на «{nz}»")]
            if bula:
                print(f"✓ толоку на «{nz}» цієї пори вже кинуто (journal/kydky.md:{bula[-1]}) — не перекидаю")
                hid_zberehty(p, provedeno=sorted(zrobleno | {kl}))
                zrobleno.add(kl)
                continue
        print(f"\n→ {opys}")
        do_ = chysla_dvoru(mayno())
        r = run(cmd)
        pislia = chysla_dvoru(mayno())
        avto = dict(hid(p).get("avto", {}))
        for k_ in ZAPASY.values():
            if abs(pislia[k_] - do_[k_]) > 0.001:
                avto[k_] = round(avto.get(k_, 0) + pislia[k_] - do_[k_], 2)
        if avto:
            hid_zberehty(p, avto=avto)
        if r.returncode:
            stop(f"рішення не пройшло: {opys}. Проведене раніше лишається (state/pora-hid.json); виправ і запусти zapys знову")
        zrobleno.add(kl)
        hid_zberehty(p, provedeno=sorted(zrobleno))
    # втрати лиха — після відповідей на нього (вибір із шансом уже кинуто: «пересипали» — половина втрати)
    nema = pravky_lykha(p, d, mayno())
    if nema:
        stop("лихо пори, громада, нагода чи вибір на нестачу (разом) не зійшлися з mayno.json чи «inshe» — поправ (проведене лишається, кидки не перекидаються); "
             "тоді zapys знову:\n  " + "\n  ".join(nema))
    r = run(["tools/yadro.py", "pora", p.p, p.pohoda(), "--rik", p.rik_y, "--zapysaty"], tykho=True)
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("!!!", "Записано"))))
    if r.returncode:
        print(r.stdout[-3000:])
        stop("рушій не записав пору (див. вище) — допиши рішення в файл і запусти zapys знову")
    hid_zberehty(p, zapysano=True)
    pidsumok_i_karkas(p)
    print(f"\n■ СТОП фази Б. Далі: модель пише пору розділу (таблицю вище — у «Підсумок пори») і журнал (каркас вище); "
          f"тоді: python3 tools/pora.py perevir {p.p} --rik {p.n}")


def pidsumok_i_karkas(p):
    r = run(["tools/yadro.py", "pidsumok", p.p, "--rik", p.rik_y], tykho=True)
    print("\n══ Таблиця «Підсумку пори» і «до → після» (yadro.py pidsumok) ══\n" + r.stdout.rstrip())
    print("\n══ Каркас журналу (вставити; прозові розділи журналу — модель) ══")
    print("## Кидки пори (tools/pora.py)")
    for shcho, i in kydky_pory(p):
        print(f"- {shcho} — `journal/kydky.md:{i}`")
    e = hid(p)
    if "holod" in e:
        print(f"- голод для кидка здоров'я: {'так' if e['holod'] else 'ні'} — {e.get('holod_chomu', '')}")
    print("\n## Рішення пори (" + str(p.fail_rishen.relative_to(ROOT)) + ")")
    d = json.loads(p.fail_rishen.read_text(encoding="utf-8")) if p.fail_rishen.exists() else {}
    for x in d.get("rechi", []):
        print(f"- {MIS[x['mis']]} {x['rich']}" + (f" #{x['shtuka']}" if x.get("shtuka") else "") + f": {x['dija']} — {x.get('chomu', '')}"
              + (f" ({x['khto']})" if x.get("khto") else "") + (f" ({x['zvidky']})" if x.get("zvidky") else ""))
    for x in d.get("budova", []):
        print(f"- будова: " + (f"відкладено — {x['chomu']}" if x["dija"] == "ne" else f"{MIS[x['mis']]} {x['id']} {x['ld']:g} л-д — {x['chomu']}"))
    for x in d.get("inshe", []):
        print(f"- {MIS[x['mis']]} {x['shcho']} — {x['chomu']}")
    ly = LYKHO.lykho_pory(mayno(), p.znak)
    if ly:
        print("\n## Лихо двору (state/mayno.json → selo.lykho)\n" + LYKHO.opys(ly))
    nah = NAH.nahoda_pory(mayno(), p.znak)
    if nah:
        print("\n## Нагода пори (state/mayno.json → selo.nahody)\n" + NAH.opys(nah))
    nk = [r for r in mayno()["selo"].get("nestachi", {}).get("rishennia", []) if r["pora"] == p.znak and r.get("dobryi_khvist")]
    for r in nk:
        dk = r["dobryi_khvist"]
        print(f"- добрий хвіст «{r['vybir']}»: " + (dk["shcho"] if dk.get("vyjshlo") else "як очікували") + f" (кидок {dk['kydok']} / шанс {dk['shans']})")
    print(f"\n## Здоров'я пори {p.kod} (state/zdorovya.json — дані кидка)")
    z = ZD.load()
    k = ZD.indeks(p.p, p.n)
    bulo = False
    for imya, h in z["lyudy"].items():
        rr = [f"{o['shcho']} [{o['liniia']}, {o.get('vazhkist')}]" for o in h.get("oznaky", []) if o.get("k") == k]
        rr += [f"пологи: мати — {x.get('maty')}; дитина — {x.get('dytyna')}, {x.get('stat')}" for x in h.get("pology", []) if x.get("k") == k]
        if h.get("k_nar") == k:
            rr.append(f"народилось — {h.get('mitsnist')}")
        if h.get("smert") and h.get("pomre_pory", {}).get("k") == k:
            rr.append(f"† {h['smert']['koly']} — {h['smert']['prychyna']}")
        if rr:
            bulo = True
            print(f"- {imya}: " + "; ".join(rr))
    if not bulo:
        print("- нічого не випало")
    print("\n## Домисли (state/format.md §4а; рядок: «- що — тип — джерело», типи: сцена, побут, хто, місце, річ, минуле, чутка; нема — «- нема»)")


# ── ФАЗА В ──
def ostannii_rozdil():
    n = [int(x.name[:3]) for x in (ROOT / "chapters").glob("[0-9][0-9][0-9]-*.md")]
    return max(n) if n else None


def rozdil_pory(p):
    """Номер розділу, що пише цю пору: журнал циклу, який посилається на кидок здоров'я чи речей цієї пори.
    Раніше брали просто останній розділ — і осінь 387 перевіряла б розділ 264 (перевірка 15.12.2026)."""
    ry = kydky_ryadky()
    bloky = [blok_kydka(ry, i) for _, i in kydky_pory(p)[:2]]
    if not bloky:
        return None
    for jf in sorted((ROOT / "journal").glob("[0-9][0-9][0-9].md"), reverse=True):
        posylannia = {int(x) for x in re.findall(r"kydky\.md:(\d+)", jf.read_text(encoding="utf-8"))}
        if any(a <= x <= b for a, b in bloky for x in posylannia):
            return int(jf.name[:3])
    return None


def perevir(p, args):
    m = mayno()
    print(f"═══ ФАЗА В — перевірки пори {p.znak} (по черзі; перше падіння — стоп, нічого не відкочується) ═══")
    if p.znak not in m.get("znos", {}).get("zapysani_pory", []):
        stop(f"пору {p.znak} ще не записано — спершу: python3 tools/pora.py zapys {p.p} --rik {p.n}")
    n = rozdil_pory(p)
    if n is None:
        o = ostannii_rozdil() or 0
        stop(f"жоден журнал циклу не посилається на кидки пори {p.znak} (здоров'я, речі). Спершу розділ і журнал "
             f"(мабуть, {o + 1:03d}) з каркасом кидків, який дала фаза Б")
    rozd = sorted((ROOT / "chapters").glob(f"{n:03d}-*.md"))
    jf = ROOT / "journal" / f"{n:03d}.md"
    if not rozd:
        stop(f"журнал journal/{n:03d}.md є, а розділу chapters/{n:03d}-*.md нема — спершу розділ")
    print(f"Розділ цієї пори — {n:03d} (за посиланнями журналу на кидки пори)")
    kroky = [
        ("рушій", ["tools/yadro.py", "perevir"]),
        ("речі", ["tools/yadro.py", "rechi", "perevir"]),
        ("господарство", ["tools/hospodarstvo.py", "perevir"]),
        ("здоров'я", ["tools/zdorovya.py", "perevir"]),
        ("лихо двору", ["tools/lykho.py", "perevir"]),
        ("нагоди", ["tools/nahoda.py", "perevir"]),
        ("майстри", ["tools/maistry.py", "perevir"]),
        ("новинки", ["tools/novynky.py", "perevir"]),
        ("громада", ["tools/hromada.py", "perevir"]),
        ("імена", ["-I", "tools/imena.py", "perevir"]),
        ("лінт розділу", ["tools/check.py", "--lint"] + [str(x.relative_to(ROOT)) for x in rozd]),
        ("глава → стан", ["-I", "tools/pislya_hlavy.py"]),
        ("домисли", ["-I", "tools/domysly.py", "perevir", str(n)]),
    ]
    for nazva, cmd in kroky:
        print(f"\n── {nazva} ──")
        r = run(cmd)
        if r.returncode:
            zauv = [l for l in r.stdout.splitlines() if l.strip() and not l.startswith("Лінт:")]
            lyshe_mertvi = bool(zauv) and all(re.search(r":\d+: згадано .+ \(помер", l) for l in zauv)
            if nazva == "лінт розділу" and r.returncode == 1 and "--lint-pereviryv" in args and not lyshe_mertvi:
                stop("--lint-pereviryv — лише для згадок померлих («згадано … (помер …)»); решту зауважень лінту треба виправити")
            if nazva == "лінт розділу" and r.returncode == 1 and "--lint-pereviryv" in args:
                chomu = args[args.index("--lint-pereviryv") + 1] if args.index("--lint-pereviryv") + 1 < len(args) else ""
                if not chomu.strip():
                    stop("--lint-pereviryv без причини")
                print(f"(зауваження лінту переглянуто: {chomu} — записано в state/pora-hid.json)")
                hid_zberehty(p, lint_pereviryv=chomu)
                continue
            stop(f"перевірка «{nazva}» не пройшла. Виправ і запусти perevir знову — кидки не чіпаю."
                 + (" (Згадку померлого, що справді як мертвого, можна лишити: --lint-pereviryv \"чому\"; решту — виправити.)" if nazva == "лінт розділу" else ""))
    print("\n── кожен кидок пори — у журналі циклу ──")
    ry = kydky_ryadky()
    j = jf.read_text(encoding="utf-8")
    posylannia = {int(x) for x in re.findall(r"kydky\.md:(\d+)", j)}
    bez = []
    for shcho, i in kydky_pory(p):
        a, b = blok_kydka(ry, i)
        if not any(a <= x <= b for x in posylannia):
            bez.append(f"{shcho} (journal/kydky.md:{i}, блок {a}–{b})")
    if bez:
        stop(f"у journal/{n:03d}.md нема посилання «kydky.md:рядок» на кидки:\n  " + "\n  ".join(bez))
    print("гаразд")
    hid_zberehty(p, perevireno=True)
    print("\n✓ Перевірки Python пройдено. Лишилось (не Python):")
    print("  1. перевірки auditor (числа, віки) і lohika (причина → наслідок) — сам, без агента: списки .claude/agents/auditor.md і lohika.md "
          "пункт за пунктом на цю пору й журнал; підтверджене виправити, потім perevir ще раз;")
    print("  2. python3 tools/build_book.py;  3. коміт.")
    if p.p == "літо":
        print("  Кінець року: «Наслідки року», «Науковий коментар», річне оновлення стану (stan.md — «Кінець року»).")


def stan_(p):
    m = mayno()
    zn = m.get("znos", {})
    e = hid(p)
    print(f"Пора {p.znak}: рушій --rik {p.rik_y}; здоров'я --rik {p.n} ({p.kod}); аркуш року {p.rik_ark}; погода — «{p.pohoda() or 'НЕМА аркуша'}»")
    print(f"- випадки з речами: {'кинуто' if p.znak in zn.get('rechi_vypadky', []) else 'ні'}")
    print(f"- здоров'я: {'кинуто' if p.kod in ZD.load().get('pory', {}) else 'ні'}" + (f" (голод: {'так' if e['holod'] else 'ні'})" if 'holod' in e else ""))
    ly = LYKHO.lykho_pory(m, p.znak)
    print("- лихо двору: " + ("не кинуто" if not ly else LYKHO.opys(ly)[2:]))
    zm = MAI.zamovlennia_pory(m, p.znak)
    print("- майстри: " + ("походів нема" if not zm else "\n  " + "\n  ".join(MAI.opys_zam(z) for z in zm)))
    nah = NAH.nahoda_pory(m, p.znak)
    print("- нагода пори: " + ("ні" if not nah else NAH.opys(nah)[2:]))
    print(f"- новинки: {'кинуто' if NOV.kydok_pory(m, p.znak) else 'ні'}")
    hh = HROM.podii_pory(m, p.znak)
    print(f"- громада: {'кинуто' if HROM.kydok_pory(m, p.znak) else 'ні'}" + ("".join("\n  " + HROM.opys(e) for e in hh)))
    print(f"- рішення: {p.fail_rishen.relative_to(ROOT)} — " + ("є" if p.fail_rishen.exists() else "нема") + f"; проведено: {', '.join(e.get('provedeno', [])) or '—'}")
    print(f"- записано: {'так' if p.znak in zn.get('zapysani_pory', []) else 'ні'}; перевірено: {'так' if e.get('perevireno') else 'ні'}")
    for shcho, i in kydky_pory(p):
        print(f"- кидок: {shcho} — journal/kydky.md:{i}")


def main(a):
    if len(a) < 2 or a[0] not in ("kydky", "zapys", "perevir", "stan") or "--rik" not in a or a.index("--rik") + 1 >= len(a):
        print(__doc__)
        sys.exit(2)
    p = Pora(a[1], a[a.index("--rik") + 1])
    {"kydky": lambda: kydky(p), "zapys": lambda: zapys(p), "perevir": lambda: perevir(p, a), "stan": lambda: stan_(p)}[a[0]]()


if __name__ == "__main__":
    main(sys.argv[1:])
