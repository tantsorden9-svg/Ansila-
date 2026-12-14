"""Кидки: далека рідня в родовому дереві (запит Дена 14.12.2026: «там ще багато прогалин…
там де сестра немає сина, хоча вона померла в пологах, а він живе; розумію, що Ансіла й брат не знали,
бо вістей не було й самі не їздили, але для симуляції рід важливий для механіки, а не для вибору персонажа»).

Сім'ї: Раґнільда (сестра Гайдили), Маміка й Таргіла (брат і сестра Ансіли), Філгас і Гаата (брат і сестра
Свануільди), Зорсан (материн брат). Для кожної — чоловік чи жінка, усі народжені діти, хто з них помер
малим і від чого, хто вижив і що з ним на кінець лют. 386. Що книга вже сказала — умова (перекидка, доки
не збіжеться): Філгас — «дітей вижило четверо», Гаата — «дітей вижило одне», Гаата вагітна в бер. 359,
Раґнільда — † черв. 354 у пологах, «дитина вижила, росте в батька», Маміка жива на 386, Таргіла † зима 366/67,
Зорсан — «перший онук (літо 368)».
"""
import json, random, secrets, sys
sys.path.insert(0, "/home/claude/ansila-/tools")
import kydky_log
from svit import shans_smerti

seed = int(sys.argv[1]) if len(sys.argv) > 1 else secrets.randbits(32)
r = random.Random(seed)
t = kydky_log.start()
MIS = ["січ.", "лют.", "бер.", "квіт.", "трав.", "черв.", "лип.", "серп.", "вер.", "жовт.", "лист.", "груд."]
print(f"=== Далека рідня в родовому дереві (запит Дена 14.12.2026 «прогалини… рід важливий для механіки»); seed {seed} ===")
print("Перекидка попереднього запуску (seed 3895778328, вище) — три помилки моделі: дитина Таргіли народилась у 368, коли він † 367;")
print("у Зорсана доросла дочка вже 343–350 мала б дітей, а книга каже «перший онук — літо 368»; Ден: «сестра… померла в пологах, а він живе» — син Раґнільди живий.")
print("Тепер: дитина — не пізніше року смерті батька; Зорсан оженився пізно (≈335, жінка 315–320), дорослі діти — не раніше 344 р. н.; син Раґнільди — син і живий на 386;")
print("Друга перекидка (seed 1149895737, вище): Гаату в 15 модель не пускала до пологів 359, хоч книга каже «вагітна в бер. 359»; у Зорсана вісім років без дітей без причини —")
print("тепер перші пологи Гаати — восени 359, а Зорсан оженився пізно (кидок 340–343; жінка 322–326; [МОДЕЛЬ] — у книзі про його шлюб нічого).")
print("у кожного, хто дожив до 17 (живого чи ні), — кидок: чи мав сім'ю і скільки дітей вижило.")
print("Модель [МОДЕЛЬ, doslidzhennya/zdorovya.md §2]: заміжня жінка 16–42 народжує з імовірністю 0,40 на рік (0,15 — у рік після пологів, бо годує; після 38 — удвічі менше);")
print("смерть у пологах 1,2 % на пологи; решта смертей — рік за роком за svit.shans_smerti (до року ≈27 %, до п'яти ≈5,5 % на рік);")
print("«вижив» — дожив до 15. Імена — засвідчені готські IV–VI ст. (мученики в Готії ≈375; Йордан; равеннські папіруси VI ст.: Ґуделіва, Тульгіло, Гільдевара, Ранило, Віліаріт),")
print("для Синюхиного Броду (материн рід, іраномовний) — сарматські (Ольвія, Танаїс: Аспандан, Набаз, Сарак, Борасп; Мада, Санея). Без тезок живих і без схожих на вже наявні.")

M = ["Фравіта", "Модарес", "Колліас", "Гуннімунд", "Гезімунд", "Аґіульф", "Беремуд", "Відерік", "Ебрімуд", "Оптіла", "Гундерід", "Сунієрід", "Ульфарід", "Віліаріт"]
F = ["Гільдегунда", "Ґуделіва", "Відіґото", "Тіудіґото", "Анімаїда", "Мунка", "Онеко", "Тульгіло", "Гільдевара", "Ранило", "Амалафріда"]
BM = ["Аспандан", "Набаз", "Сарак", "Борасп"]
BF = ["Мада", "Санея"]
r.shuffle(M); r.shuffle(F); r.shuffle(BM); r.shuffle(BF)
pul = {("г", "ч"): M, ("г", "ж"): F, ("б", "ч"): BM, ("б", "ж"): BF}
def imya(stat, rid="г"):
    p = pul[(rid, stat)]
    if not p:
        p = pul[("г", stat)]
    return p.pop()

DOROSLI = [(.30, "груди", "кашель і гарячка взимку — груди не витримали"), (.18, "живіт", "кишкова — гнила вода чи зіпсована їжа"),
           (.17, "гарячка", "гарячка з дрижаками, ≈тиждень — пошесть"), (.15, "рана", "рана загноїлась — порізався чи вдарила худоба"),
           (.10, "знесилення", "голодна весна, згас за місяць"), (.10, "удар", "раптом відняло бік і мову")]
STARI = [(.25, "груди", "кашель і гарячка взимку"), (.20, "удар", "раптом відняло бік і мову, кілька днів"),
         (.20, "старість", "згасав із осені, заснув і не встав"), (.15, "живіт", "кишкова пошесть"),
         (.10, "гарячка", "гарячка з дрижаками, ≈тиждень"), (.10, "падіння", "впав, стегно — більше не встав")]
MALI = [(.35, "груди", "кашель і гарячка взимку, кілька днів"), (.30, "пронос", "пронос улітку, висох за тиждень"),
        (.20, "гарячка з висипом", "дитяча пошесть, ходила по дворах"), (.15, "знесилення", "голодна весна, у матері пропало молоко")]
NEMOVLIA = [(.35, "не взяв груди", "слабке з народження, згасло за кілька днів"), (.30, "пупок", "пупок загноївся, гарячка"),
            (.20, "застуда", "мороз у хаті, кашель і гарячка"), (.15, "живіт", "пронос, висохло за кілька днів")]
def prych(v):
    tb = NEMOVLIA if v < 1 else MALI if v < 15 else STARI if v >= 55 else DOROSLI
    k, s = r.random(), 0
    for w, a, b in tb:
        s += w
        if k < s:
            return a, b
    return tb[-1][1], tb[-1][2]

def dozhyv(nar, vid, do=386):
    """рік смерті (вік рахується від nar) або None — живий на лют. 386."""
    for rk in range(vid, do):
        if r.random() < shans_smerti(rk - nar):
            return rk
    return None

def simia(maty_nar, vid, do_maty, do_batko, pershi=None):
    """Пологи жінки від року vid; do_* — рік смерті (або 386). → список дітей, смерть матері в пологах (рік або None)."""
    dity, ostanni = [], None
    for rk in range(vid, 386):
        v = rk - maty_nar
        if rk > do_maty or rk > do_batko or v > 42 or (v < 16 and rk != pershi):
            continue
        p = 0.15 if ostanni == rk - 1 else 0.40
        if v > 38:
            p /= 2
        if pershi and rk == pershi:
            p = 1.0
        if r.random() < p:
            ostanni = rk
            m = r.randint(9, 12) if rk == pershi else r.randint(1, 12)   # вагітна в бер. → пологи восени
            stat = "ч" if r.random() < .5 else "ж"
            d = {"nar": rk, "mis": m, "stat": stat}
            pom = dozhyv(rk, rk)
            if pom is not None:
                d["pom"] = pom
                d["v"] = pom - rk
                d["prych"] = prych(pom - rk)
            dity.append(d)
            if r.random() < 0.012:
                return dity, rk
    return dity, None

def dorosli(dity):
    return [d for d in dity if d.get("pom") is None or d["v"] >= 15]

vsi = {}
def zapys(kliuch, sprob, opys):
    vsi[kliuch] = opys
    print(f"\n— {kliuch} (кидків до збігу з книгою: {sprob})")

# 1. Раґнільда: заміж 352, † черв. 354 у пологах; дитина вижила
for s in range(1, 999):
    ch_nar = r.randint(328, 334)
    ch_pom = dozhyv(ch_nar, 352)
    st = "ч" if r.random() < .5 else "ж"
    d_pom = dozhyv(354, 355)        # вижила перший рік (так у кидку 14.12)
    if (ch_pom is None or ch_pom >= 355) and st == "ч" and d_pom is None:
        break
ch = {"imya": imya("ч"), "nar": ch_nar, "pom": ch_pom, "prych": prych(ch_pom - ch_nar) if ch_pom else None,
      "vdruhe": r.random() < .75}
dyt = {"imya": imya(st), "stat": st, "nar": 354, "mis": 6, "pom": d_pom, "prych": prych(d_pom - 354) if d_pom else None}
dyt["simia"] = r.random() < .85
dyt["dity"] = r.choice([0, 1, 1, 2, 2, 3, 3, 4]) if dyt["simia"] else 0
zapys("Раґнільда", s, {"choloviky": ch, "dity": [dyt]})
print(f"  чоловік: {ch['imya']}, нар. ≈{ch_nar}; " + (f"† {ch_pom} ({ch['prych'][0]})" if ch_pom else "живий на 386") + f"; одружився вдруге: {'так' if ch['vdruhe'] else 'ні'}")
print(f"  дитина: {dyt['imya']} ({'син' if st == 'ч' else 'дочка'}), нар. черв. 354 — мати з цих пологів не встала; " +
      (f"† {d_pom} ({dyt['prych'][0]})" if d_pom else f"жив{'а' if st == 'ж' else ''} на 386, {'одружений' if st == 'ч' else 'заміжня'}: {'так' if dyt.get('simia') else 'ні'}, дітей вижило {dyt.get('dity', 0)}"))

def rodyna(kliuch, osoba_nar, osoba_stat, shliub, umova, partner_vid, partner_rid="г", osoba_pom=None, pershi=None, maty_ne_vmyrae=False, osoba_rid="г"):
    for s in range(1, 5000):
        p_nar = r.randint(*partner_vid)
        p_pom = dozhyv(p_nar, shliub)
        if osoba_stat == "ж":
            maty_nar, do_m, do_b = osoba_nar, (osoba_pom or 386), (p_pom or 386)
        else:
            maty_nar, do_m, do_b = p_nar, (p_pom or 386), (osoba_pom or 386)
        dity, v_pol = simia(maty_nar, shliub, do_m, do_b, pershi)
        if osoba_stat == "ж" and v_pol and maty_ne_vmyrae:
            continue
        if osoba_stat == "ч" and v_pol:
            p_pom = v_pol
        if umova(dity, p_pom):
            break
    pstat = "ч" if osoba_stat == "ж" else "ж"
    partner = {"imya": imya(pstat, partner_rid), "stat": pstat, "nar": p_nar, "pom": p_pom,
               "prych": ("пологи", "кровотеча в пологах, повитуха не спинила") if (osoba_stat == "ч" and v_pol and p_pom == v_pol) else (prych(p_pom - p_nar) if p_pom else None)}
    for d in dity:
        if d.get("pom") is None or d["v"] >= 15:
            d["imya"] = imya(d["stat"], osoba_rid)
            dv = (d["pom"] if d.get("pom") is not None else 386) - d["nar"]
            if dv >= 17:
                d["simia"] = r.random() < (.85 if dv >= 20 else .5)
                d["dity"] = (r.choice([0, 1, 1, 2, 2, 3, 3, 4]) if dv >= 25 else r.choice([0, 0, 1, 1, 2])) if d["simia"] else 0
    zapys(kliuch, s, {"partner": partner, "dity": dity})
    print(f"  {'чоловік' if pstat == 'ч' else 'жінка'}: {partner['imya']}, нар. ≈{p_nar}; " + (f"† {p_pom} ({partner['prych'][0]})" if p_pom else "жив" + ("а" if pstat == "ж" else "ий") + " на 386"))
    for d in dity:
        sl = "син" if d["stat"] == "ч" else "дочка"
        if d.get("pom") is not None and d["v"] < 15:
            print(f"  {sl}, нар. {MIS[d['mis']-1]} {d['nar']} — † {d['pom']} малим ({d['v']} р.): {d['prych'][0]} — {d['prych'][1]}")
        elif d.get("pom") is not None:
            print(f"  {sl} {d['imya']}, нар. {MIS[d['mis']-1]} {d['nar']} — † {d['pom']} ({d['v']} р.): {d['prych'][0]} — {d['prych'][1]}" +
                  (f"; мав{'ла' if d['stat']=='ж' else ''} сім'ю, дітей вижило {d['dity']}" if d.get("simia") else ("; сім'ї не мав" + ("ла" if d['stat']=='ж' else "") if "simia" in d else "")))
        else:
            print(f"  {sl} {d['imya']}, нар. {MIS[d['mis']-1]} {d['nar']} — жив{'а' if d['stat']=='ж' else ''} на лют. 386" +
                  (f"; {'одружений' if d['stat']=='ч' else 'заміжня'}, дітей вижило {d['dity']}" if d.get("simia") else ("; ще не " + ("одружений" if d['stat']=='ч' else "заміжня") if 386 - d['nar'] >= 17 else "")))
    print(f"  разом: народжено {len(dity)}, дожили до 15 — {len(dorosli(dity))}")

# 2. Маміка: нар. серп. 332, заміж 347; жива на 386
rodyna("Маміка", 332, "ж", 348, lambda d, pp: True, (326, 331), maty_ne_vmyrae=True)
# 3. Таргіла: нар. груд. 336, прийми ≈354, † лют. 367
rodyna("Таргіла", 336, "ч", 355, lambda d, pp: True, (334, 338), osoba_pom=367)
# 4. Філгас: нар. ≈339, батьків двір; «дітей вижило четверо»
shl_f = r.randint(358, 361)
rodyna("Філгас", 339, "ч", shl_f, lambda d, pp: len(dorosli(d)) == 4, (shl_f - 20, shl_f - 16))
print(f"  (оженився {shl_f} — кидок 358–361)")
# 5. Гаата: нар. ≈344, віддана осінь 358, вагітна бер. 359 → перші пологи 359; «дітей вижило одне»
rodyna("Гаата", 344, "ж", 359, lambda d, pp: len(dorosli(d)) == 1, (336, 343), pershi=359)
# 6. Зорсан: ≈303–375, Синюхин Брід; «перший онук (літо 368)» — є дитина ≥17 у 368 і жива тоді
shl_z = r.randint(340, 343)
print(f"\n(Зорсан оженився {shl_z} — кидок 340–343)")
rodyna("Зорсан", 303, "ч", shl_z, lambda d, pp: dorosli(d) and all(x["nar"] >= 344 for x in dorosli(d)) and any((x.get("pom") is None or x["pom"] > 368) and 368 - x["nar"] >= 17 for x in dorosli(d)),
       (shl_z - 18, shl_z - 16), partner_rid="б", osoba_pom=375, osoba_rid="б")

json.dump({"seed": seed, "simi": vsi}, open("/tmp/ans/ridnia.json", "w"), ensure_ascii=False, indent=1)
kydky_log.finish(t)
