#!/usr/bin/env python3
"""Спадок і наступний оповідач (рішення Дена 29.12.2026: «Той, хто успадкував двір»; прямих нащадків нема — «Далі найближча рідня»).

  python3 tools/spadok.py hotovnist      — якби оповідач помер цього року: хто спадкує, хто опікун, чого про них бракує в стані
  python3 tools/spadok.py kola           — усі живі кандидати за колами
  python3 tools/spadok.py opys           — оповідач помер: опис усього, що лишилось, у journal/spadok/<id>.json (кожному рядкові — «komu» або «skinchylos»)
  python3 tools/spadok.py perevir        — перехід цілий: живий оповідач, усі рядки опису розподілено, мертвий ніде не лишився діяти

Кубиків тут нема: спірне між двома — один `tools/dod.py`. Протокол і джерела — doslidzhennya/rozbir-2026-12-29/03-*.md §3–4.
Кола: 1 діти · 2 прийняті у двір (пасинки) · 3 онуки · 4 брати, сестри і їхні діти · 5 батькові й материні брати, сестри, їхні діти й онуки ·
6 дальша кров · 7 не кров, та жили в цьому дворі (удова, учень). У колі — хто при дворі, тоді старший.
"""
import json, pathlib, re, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import kalendar  # noqa: E402
import zdorovya as ZD  # noqa: E402

DOROSLYI = 14  # [МОДЕЛЬ]; молодшому двором править опікун
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def chyt(n):
    return json.loads((ROOT / "state" / n).read_text(encoding="utf-8"))


class Rid:
    """Родовід із живими й мертвими та двором оповідача."""
    def __init__(self):
        self.m = chyt("mayno.json")
        self.o = {x["id"]: x for x in chyt("rodovid.json")["osoby"]}
        d = chyt("lyudy.json")
        self.ly = {x["imya"]: x for x in d["lyudy"] + d.get("bez_viku", [])}
        self.zd = ZD.load()["lyudy"]
        self.g = self.m.get("geroi")
        self.dvir = set(self.m["selo"].get("yidtsi", []))
        self.dity = {}
        for x in self.o.values():
            for b in x.get("bat", []):
                self.dity.setdefault(b, []).append(x["id"])

    def zhyvyi(self, i):
        x = self.o[i]
        im = x.get("lyudy")
        if not im or im not in self.ly:
            return False  # поза станом (без запису) — не кандидат: «нікого не знаходити заднім числом»
        return not ZD.mertvyi(self.ly[im], self.zd.get(im)) and not (x.get("prych") or x.get("pom"))

    def vik(self, i, rik, mis=9):
        p = self.ly.get(self.o[i].get("lyudy"), {})
        return kalendar.vik(p.get("nar"), p.get("mis"), rik, mis)

    def d(self, ids):
        return [q for i in ids for q in self.dity.get(i, [])]

    def bat(self, ids):
        return [b for i in ids for b in self.o.get(i, {}).get("bat", []) if b in self.o]

    def braty(self, ids):
        return [q for q in self.d(self.bat(ids)) if q not in ids]

    def kola(self):
        g = [self.g]
        pary = [p for p in self.o[self.g].get("para", []) if p in self.o]
        dity = self.d(g)
        pas = [x for x in self.d(pary) if x not in dity]
        br, dd = self.braty(g), self.braty(self.bat(g))
        k = [("діти", dity), ("прийняті у двір", pas), ("онуки", self.d(dity)), ("брати, сестри і їхні діти", br + self.d(br)),
             ("дядьки, тітки, їхні діти й онуки", dd + self.d(dd) + self.d(self.d(dd)))]
        krov = set(g)
        while True:  # уся записана кров: угору й униз по родоводу
            dali = krov | set(self.d(krov)) | set(self.bat(krov))
            if dali == krov:
                break
            krov = dali
        k.append(("дальша кров", sorted(krov)))
        k.append(("не кров, жили в цьому дворі", [i for i, x in self.o.items() if x.get("lyudy") in self.dvir]))
        batky = set(self.bat(g))
        bulo, out = {self.g}, []
        for n, (nz, ids) in enumerate(k, 1):
            ryad = []
            for i in dict.fromkeys(ids):
                if i in bulo or i in batky or not self.zhyvyi(i):  # батьки не спадкують — вони при дворі довіку
                    continue
                bulo.add(i)
                ryad.append(i)
            nar = lambda i: self.ly[self.o[i]["lyudy"]].get("nar") or 9999  # noqa: E731
            out.append((n, nz, sorted(ryad, key=lambda i: (self.o[i]["lyudy"] not in self.dvir, nar(i)))))
        return out

    def spadkoiemets(self):
        return next(((n, nz, r[0]) for n, nz, r in self.kola() if r), None)

    def opikun(self, i):
        """Для малого: мати чи батько живі й при дворі → старший дорослий двору → старший роду."""
        for b in self.o[i].get("bat", []):
            if b in self.o and b != self.g and self.zhyvyi(b):
                return b
        dor = [q for q in self.o if q != i and q != self.g and self.zhyvyi(q)]
        rik = self.rik()
        dor = [q for q in dor if (self.vik(q, rik) or 0) >= 18]
        u_dvori = [q for q in dor if self.o[q]["lyudy"] in self.dvir]
        nar = lambda q: self.ly[self.o[q]["lyudy"]].get("nar") or 9999  # noqa: E731
        rod = [q for _, _, r in self.kola() for q in r if q in dor]
        return min(u_dvori, key=nar) if u_dvori else (rod[0] if rod else None)

    def rik(self):
        z = (self.m.get("znos", {}).get("zapysani_pory") or ["«літо» 388"])[-1]
        return int(re.search(r"» (\d+)", z).group(1))


def opys_kand(r, i):
    x = r.o[i]
    v = r.vik(i, r.rik())
    return f"{x['lyudy']}, {v if v is not None else '?'} р." + (" — при дворі" if x["lyudy"] in r.dvir else "")


def kola(_=None):
    r = Rid()
    print(f"Після оповідача ({r.o[r.g]['lyudy']}) — живі, про кого стан знає:")
    for n, nz, ids in r.kola():
        print(f"{n}. {nz}: " + ("; ".join(opys_kand(r, i) for i in ids) or "—"))


def hotovnist(_=None):
    r = Rid()
    s = r.spadkoiemets()
    if not s:
        print("Живих у родоводі нема — лінія обривається: доведеться шукати того, хто житиме на цьому місці (протокол §4.5).")
        return 0
    n, nz, i = s
    im = r.o[i]["lyudy"]
    v = r.vik(i, r.rik())
    print(f"Якби цього року: двір і слово — {opys_kand(r, i)} (коло {n}: {nz})")
    if v is None or v < DOROSLYI:
        op = r.opikun(i)
        print(f"  малий(а) — двором править опікун: {opys_kand(r, op) if op else 'нема кого'}")
    brak = []
    p = r.ly[im]
    if p.get("nar") is None:
        brak.append("рік народження (lyudy.json)")
    if im.startswith("Немовля"):
        brak.append("ім'я (zdorovya.py imya)")
    if im not in r.zd:
        brak.append("запис здоров'я (zdorovya.py)")
    gi = r.o[r.g]["lyudy"]
    if not any({gi, im} == set(x[:2]) for x in chyt("stosunky.json")["pary"]):
        brak.append(f"стосунок {gi} ↔ {im} (stosunky.json)")
    print("  бракує в стані: " + ("; ".join(brak) if brak else "нічого"))
    return 0


def faly_opysu(g):
    return ROOT / "journal" / "spadok" / f"{g}.json"


def ryadky_opysu(m, g):
    """Усе, що лишилось: [(розділ, що)] — збирає код, а не пам'ять."""
    s, o = m["selo"], []
    o += [("двір", d["dvir"]) for d in s.get("dvory", {}).get("riadky", [])[:1]]
    o += [("земля", x["nazva"]) for k in ("smuhy", "luky", "horody") for x in s.get("dilianky", {}).get(k, []) if isinstance(x, dict)]
    o += [("худоба", f"{r[0]}: {r[1]}") for r in s.get("hudoba", []) if str(r[1]) != "0"]
    o += [("комора", "усе в коморі, ямах і скрині двору")]
    for kl, v in m.items():
        if kl.startswith("dvir_") and kl[5:9] == g[:4]:  # hayna → dvir_hayny
            o += [("свій двір", f"{r[0]}: {r[1]}") for r in v.get("maino", []) if str(r[1]) != "0"]
    for kl, v in (m.get(g) or {}).items():
        if isinstance(v, list):
            o += [(f"при ньому: {kl}", str(r[0])) for r in v if isinstance(r, list) and r and str(r[1] if len(r) > 1 else "1") != "0"]
    o += [("борг", " — ".join(map(str, r[:3]))[:200]) for r in s.get("borhy", []) if len(r) > 1 and "віддано" not in str(r[1]) and "сплачено" not in str(r[1])]
    o += [("борг толоки", f"{r['komu']}: {r['dniv']} дн.") for r in m.get("rozbudova", {}).get("toloka_borhy", []) if r.get("dniv") and not r.get("viddano")]
    o += [("обов'язок", f"хто дбає про: {i}") for i in s.get("yidtsi", [])]
    o += [("ціль", "велика ціль — взяти, змінити чи покинути (state/tsili.md)"), ("уміння", "чого він умів, а ніхто інший ні (картка героя)")]
    return o


def opys(_=None):
    r = Rid()
    if r.zhyvyi(r.g):
        sys.exit(f"{r.o[r.g]['lyudy']} — живий(а): опису спадку нема з чого робити. Готовність — spadok.py hotovnist")
    f = faly_opysu(r.g)
    if f.exists():
        print(f"Опис уже є: {f.relative_to(ROOT)} — не переписую")
        return 0
    s = r.spadkoiemets()
    f.parent.mkdir(parents=True, exist_ok=True)
    d = {"_yak": "Кожному рядкові — «komu» (ім'я) або «skinchylos» (чому). Порядок: що в могилу → борги → місце вдові й старій матері → спадкоємець → пам'ятки. Спірне — один tools/dod.py. Тоді geroi, картка, lyudy, rodovid, їдці, руки, борги, цілі — і spadok.py perevir.",
         "pomer": r.o[r.g]["lyudy"], "pomer_id": r.g, "spadkoiemets": r.o[s[2]]["lyudy"] if s else None, "spadkoiemets_id": s[2] if s else None,
         "kolo": s[1] if s else "нікого", "opikun": r.o[r.opikun(s[2])]["lyudy"] if s and (r.vik(s[2], r.rik()) or 0) < DOROSLYI and r.opikun(s[2]) else None,
         "opovidach_id": s[2] if s else None, "chomu_inshyi": "",
         "ryadky": [{"rozdil": a, "shcho": b, "komu": "", "skinchylos": ""} for a, b in ryadky_opysu(r.m, r.g)]}
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"→ {f.relative_to(ROOT)}: {len(d['ryadky'])} рядків; двір і слово — {d['spadkoiemets'] or 'нікого'} ({d['kolo']})")
    return 0


def pomylky():
    r, o = Rid(), []
    g = r.g
    if g not in r.o:
        return [f"mayno.json geroi «{g}» — такої особи нема в rodovid.json"]
    im = r.o[g].get("lyudy")
    if not r.zhyvyi(g):
        f = faly_opysu(g)
        o.append(f"оповідач {im} мертвий, а mayno.json → geroi досі він: " + (f"доведи перехід ({f.relative_to(ROOT)})" if f.exists() else "spadok.py opys"))
    if not (ROOT / "state" / f"{g}.md").exists() and g != "ansila":
        o.append(f"нема картки оповідача state/{g}.md (зразок — hayna.md)")
    if r.zhyvyi(g) and "оповідач" not in r.ly[im].get("hto", ""):
        o.append(f"lyudy.json: у {im} нема слова «оповідач» у hto — сторінка книги не знатиме, хто говорить")
    if r.zhyvyi(g) and not re.search(r"оповідач з[^\d]*\d{3}", r.o[g].get("rol", "")):
        o.append(f"rodovid.json: rol у {im} — «оповідач з <місяць> <рік>»")
    if g not in r.m:
        o.append(f"mayno.json: нема розділу «{g}» — речі, що при ньому")
    if (r.m.get("shlyakh") or {}).get("khto") not in (im, None):
        o.append(f"mayno.json → shlyakh.khto — {r.m['shlyakh']['khto']}, а оповідач — {im}")
    # дитина оповідача поза родоводом = спадкоємець, якого код не побачить
    batky = {r.o[i]["lyudy"]: i for i in [g, *r.o[g].get("para", [])] if i in r.o and r.o[i].get("lyudy")}
    for i, h in r.zd.items():
        if h.get("maty") in batky and not ZD.mertvyi(r.ly.get(i, {}), h):
            zap = next((x for x in r.o.values() if x.get("lyudy") == i), None)
            if not zap or not set(zap.get("bat", [])) & set(batky.values()):
                o.append(f"{i}: дитина двору — нема в rodovid.json з «bat» [{g}, {batky[h['maty']]}]")
    for f in sorted((ROOT / "journal" / "spadok").glob("*.json")) if (ROOT / "journal" / "spadok").exists() else []:
        d = json.loads(f.read_text(encoding="utf-8"))
        bez = [f"{x['rozdil']}: {x['shcho']}" for x in d["ryadky"] if not str(x.get("komu", "")).strip() and not str(x.get("skinchylos", "")).strip()]
        if bez:
            o.append(f"{f.name}: не розподілено {len(bez)} — " + "; ".join(bez[:6]))
        if d["pomer_id"] != g and d.get("opovidach_id") != d.get("spadkoiemets_id") and not d.get("chomu_inshyi", "").strip():
            o.append(f"{f.name}: оповідач не той, хто успадкував двір, а «chomu_inshyi» порожнє")
    for x in r.m.get("rozbudova", {}).get("ruky", []):
        p = r.ly.get(x["hto"], {})
        if (r.zd.get(x["hto"], {}).get("smert")) and not p.get("pom") and not x.get("do"):
            o.append(f"rozbudova.ruky: {x['hto']} помер(ла), а «do» чи pom нема")
    return o


def perevir(_=None):
    o = pomylky()
    if o:
        print("Спадок:\n- " + "\n- ".join(o))
        return 1
    print("спадок: гаразд")
    return 0


def merlyi_do(k):
    """Для pora.py: оповідач помер ДО пори k (індекс zdorovya) → його ім'я; інакше None. Помер цієї ж пори — її ще дописують."""
    r = Rid()
    im = r.o.get(r.g, {}).get("lyudy")
    h = r.zd.get(im, {})
    if r.g in r.o and r.zhyvyi(r.g) or (h.get("pomre_pory") or {}).get("k") == k:
        return None
    return im


if __name__ == "__main__":
    a = sys.argv[1:]
    f = {"hotovnist": hotovnist, "kola": kola, "opys": opys, "perevir": perevir}.get(a[0] if a else "")
    if not f:
        print(__doc__)
        sys.exit(2)
    sys.exit(f(a[1:]) or 0)
