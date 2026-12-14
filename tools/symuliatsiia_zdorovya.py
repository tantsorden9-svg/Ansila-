#!/usr/bin/env python3
"""Симуляція рушія здоров'я — перевірка, не кидок (стан не читає й не пише, у журнал кидків не йде).

  python3 -I tools/symuliatsiia_zdorovya.py [--lyudei 4000] [--rokiv 60] [--seed 1]
  (--rokiv — скільки років народжуються; кожного стежимо до 90)

Бере ті самі функції, що й кидок пори (tools/zdorovya.py: oznaky_pory, oznaka_udaru, rik_liudyna, shans_smerti_pory,
POSHESTI), на вигаданих людях від народження: погода пір — за вагами rik.POHODA; поганий рік — з частотою
NEDORID_CHASTKA (тоді взимку й навесні голод); пошесть — POSHEST_RIK (×2 після поганого року). Вагітності нема:
материнську смерть рушій кидає окремо (kydok_pologiv), а таблиця смерті за віком тут — повна.

Друкує за віком: смертність рушія проти таблиці svit.shans_smerti; середній множник людини (з нього —
NORMA_SMERTI у zdorovya.py); ознаки й тяжкі ознаки на рік; частку хронічно хворих; частку кволих.
[doslidzhennya/kydky-shansy.md §5.4]
"""
import pathlib, random, sys

TOOLS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import zdorovya as Z  # noqa: E402
import svit  # noqa: E402
from rik import POHODA  # noqa: E402

PASMA = [(0, 1), (1, 5), (5, 15), (15, 40), (40, 50), (50, 60), (60, 70), (70, 120)]


def pasmo(v):
    return next(i for i, (a, b) in enumerate(PASMA) if a <= v < b)


def arg(nazva, typ, default):
    return typ(sys.argv[sys.argv.index(nazva) + 1]) if nazva in sys.argv else default


def main():
    n_l, rokiv, seed = arg("--lyudei", int, 4000), arg("--rokiv", int, 60), arg("--seed", int, 1)
    # народжуються рівно впродовж перших rokiv років, живуть до 90 — так пошесть б'є людей різного віку, як у селі
    R = random.Random(seed)
    Z.R.seed(seed + 1)
    Z.zakripyty = lambda h, t: None  # «назавжди» тут не потрібне
    lyudy = []
    for _ in range(n_l):
        kk = R.randint(1, 100)
        h = {"mitsnist": "кволий" if kk <= 20 else "звичайна" if kk <= 80 else "дужий", "linii": {}, "oznaky": [],
             "k_nar": R.randint(0, 4 * rokiv - 1)}
        if R.random() < Z.NEONAT:
            continue  # перший місяць — кидок при пологах
        lyudy.append(h)
    zhyvi = lyudy
    nb = len(PASMA)
    rokiv_zhyttia, smerti, m_suma, m_n = [0.0] * nb, [0] * nb, [0.0] * nb, [0] * nb
    ozn, tiazh, khron, kvoli, oglyad = [0] * nb, [0] * nb, [0] * nb, [0] * nb, [0] * nb
    for rik in range(rokiv + 90):
        k0 = 4 * rik
        pohanyi = R.random() < Z.NEDORID_CHASTKA
        posh = []
        if R.random() < Z.POSHEST_RIK * (2 if pohanyi else 1):
            x = R.choices(Z.POSHESTI, [p[2] for p in Z.POSHESTI])[0]
            posh = [{"k": k0 + Z.PORY.index(x[1]), "shcho": x[0], "liniia": x[3], "hrupa": [list(g) for g in x[5]],
                     "p_smerti": x[6]}]
        for h in zhyvi:
            if k0 <= h["k_nar"]:
                continue
            v = (k0 - h["k_nar"]) // 4
            if v == 0:
                continue  # немовля: річна частина — з першої осені після року
            Z.rik_liudyna(R, h, v, k0, rik + 400)
            b = pasmo(v)
            oglyad[b] += 1
            khron[b] += bool(Z.khronichni(h))
            kvoli[b] += h["mitsnist"] == "кволий"
        for i, p_ in enumerate(Z.PORY):
            k = k0 + i
            pohoda = R.choices([t for t, _ in POHODA[p_]], [w for _, w in POHODA[p_]])[0]
            holod = pohanyi and p_ in ("зима", "весна")
            posh_tut = [x for x in posh if x["k"] == k]
            dali = []
            for h in zhyvi:
                if k <= h["k_nar"]:
                    dali.append(h); continue
                v = (k - h["k_nar"]) // 4
                if v >= 90:
                    continue  # далі не стежимо
                b = 0 if k - h["k_nar"] <= 4 else pasmo(v)  # перші 4 пори після народження — шанс немовляти (як у рушії)
                pered = len(h["oznaky"])
                Z.oznaky_pory(h, v, p_, k, "м", "п", holod, posh_tut, pohoda)
                Z.oznaka_udaru(h, v, p_, k, "м", "п")
                nove = h["oznaky"][pered:]
                ozn[b] += len(nove)
                tiazh[b] += sum(o["vazhkist"] == "тяжко" for o in nove)
                for o in nove:  # лікування: навпіл (у книзі вирішує персонаж)
                    if o["vazhkist"] == "тяжко":
                        o["likuvannia"] = R.choice(("так", "ні"))
                if k - h["k_nar"] > 4:
                    m, _ = Z.mnozhnyk_h(h, k + 1, holod)
                    m_suma[b] += m; m_n[b] += 1
                q, _ = Z.shans_smerti_pory(h, v, p_, k, holod, None, False, posh_tut)
                rokiv_zhyttia[b] += 0.25
                if R.random() < q:
                    smerti[b] += 1
                else:
                    dali.append(h)
            zhyvi = dali
            for h in zhyvi:  # пам'ять: старі ознаки (понад 3 роки) рушію вже не потрібні
                if len(h["oznaky"]) > 40:
                    h["oznaky"] = [o for o in h["oznaky"] if k - o["k"] <= 12]
    print(f"Симуляція здоров'я: {len(lyudy)} людей (після першого місяця), народжені за {rokiv} років, кожен — до 90; seed {seed}")
    print("вік     | смертність рушія | таблиця | рушій/таблиця | сер. множник | ознак/рік | тяжких/рік | хронічні | кволі")
    for b, (a, c) in enumerate(PASMA):
        if not rokiv_zhyttia[b]:
            continue
        q_r = smerti[b] / rokiv_zhyttia[b]
        q_t = sum(svit.shans_smerti(v) for v in range(a, min(c, 90))) / (min(c, 90) - a)
        if a == 0:
            q_t = 1 - (1 - 0.27) / (1 - Z.NEONAT)  # перший місяць кинуто при народженні
        print(f"{a:>3}–{c - 1:<3} | {q_r:16.4f} | {q_t:7.4f} | {q_r / q_t:13.2f} | "
              f"{(m_suma[b] / m_n[b]) if m_n[b] else float('nan'):12.2f} | {ozn[b] / rokiv_zhyttia[b]:9.2f} | "
              f"{tiazh[b] / rokiv_zhyttia[b]:10.2f} | {khron[b] / max(oglyad[b], 1):8.1%} | {kvoli[b] / max(oglyad[b], 1):5.1%}")
    print("Таблиця для 70+ — середнє 70–89 (0,13 на рік). Рушій/таблиця ≈1 — вирівняно; сер. множник — у NORMA_SMERTI.")


if __name__ == "__main__":
    main()
