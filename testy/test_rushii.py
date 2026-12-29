#!/usr/bin/env python3
"""Тести рушія — чистий Python, без зовнішніх пакетів.

  python3 -m unittest testy.test_rushii            — усі; відомі помилки (@vidoma) падають
  VIDOMI=1 python3 -m unittest testy.test_rushii   — для CI: відомі помилки очікувані, червоне — лише нове;
                                                     полагодив — «unexpected success»: зняти позначку @vidoma
  ROKIV=20 …                                       — довший прогін (за замовчуванням 2 роки)

Справжнього стану не чіпає: усе діється в тимчасовій копії без .git. Код і таблиці (tools/, doslidzhennya/yadro/) —
теперішні, а стан і журнал — заморожений зразок на кінець серпня 388 (zrazok-388.tar.xz): прожиті далі роки тестів не ламають.
"""
import collections, contextlib, io, json, os, pathlib, random, re, shutil, subprocess, sys, tarfile, tempfile, unittest

TUT = pathlib.Path(__file__).resolve().parent
KORIN = TUT.parent
TYM = pathlib.Path(tempfile.mkdtemp(prefix="rushii-"))
BAZA = TYM / "baza"
sys.dont_write_bytecode = True


def kopiia(kudy, z=KORIN):
    shutil.copytree(z, kudy, ignore=shutil.ignore_patterns(".git", ".github", "docs", "arhiv", "__pycache__", "testy", ".claude",
                                                                                 *(("state", "journal") if z == KORIN else ())))
    if z == KORIN:
        with tarfile.open(TUT / "zrazok-388.tar.xz") as t:
            t.extractall(kudy, filter="data")
        for f in (kudy / "chapters").glob("[0-9]*.md"):  # розділи — теж на серпень 388: пізніші звіряти зі зразком нема з чим
            if int(f.name[:3]) > 265:
                f.unlink()
    return kudy


kopiia(BAZA)
sys.path.insert(0, str(BAZA / "tools"))
import budova as B, hospodarstvo as HO, lykho as L, naslidky as NASL, nahoda as N, nestachi as NEST, pora as P, rechi as RE, stado as ST, yadro as Y, zdorovya as Z  # noqa: E402,E401


def vidoma(kod):
    """Відома помилка зі звіту rozbir-2026-12-29/01-rushii.md."""
    return unittest.expectedFailure if os.environ.get("VIDOMI") else (lambda f: f)


def tyho(f, *a, **k):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        r = f(*a, **k)
    return r, b.getvalue()


def stan():
    return json.loads((BAZA / "state/mayno.json").read_text(encoding="utf-8"))


def z_zapasom(**kv):
    m = stan()
    for r in m["selo"]["komora"]:
        if r[0] in kv:
            r[1] = kv[r[0]]
    return m


def ohliad(m, pora_, pohoda, rik):
    """Огляд рушія над довільним станом (без запису)."""
    stare = Y.load
    y = json.loads(Y.FY.read_text(encoding="utf-8"))
    Y.load = lambda: (y, m)
    try:
        return tyho(Y.pora, [pora_, pohoda, "--rik", rik])[1]
    finally:
        Y.load = stare


class Zapasy(unittest.TestCase):
    def test_minus_cherez_misiatsi(self):
        """Маса: початок − витрати − псування + прихід = кінець, щомісяця, для кожного запасу й пори."""
        for pora_, ph, rik in (("осінь", "дощова", "388"), ("зима", "люта", "388/89"), ("весна", "пізня", "389"), ("літо", "суховій", "389")):
            t = ohliad(stan(), pora_, ph, rik)
            for r in re.findall(r"^- .+: на початок (-?[\d.]+); (.+)$", t, re.M):
                x = float(r[0])
                for ch in r[1].split("; "):
                    pr = re.search(r"\+([\d.]+)", ch); vy = re.search(r"−([\d.]+)", ch); ps = re.search(r"псув\. −([\d.]+)", ch)
                    kin = float(re.search(r"→ (-?[\d.]+)", ch).group(1))
                    x = x + (float(pr.group(1)) if pr else 0) - float(vy.group(1)) - (float(ps.group(1)) if ps else 0)
                    self.assertAlmostEqual(x, kin, delta=0.03, msg=f"{pora_}: {ch}")
                    x = kin

    def test_nestacha_za_vsiu_poru(self):
        """Тиск каже нестачу за всю пору, а не лише за перший місяць без запасу."""
        t = ohliad(z_zapasom(зерно="≈0,00 міра"), "літо", "звичайне", "389")
        q = float(re.search(r"^! зерно.*СКІНЧИТЬСЯ.*бракує ≈([\d.]+)", t, re.M).group(1))
        self.assertAlmostEqual(q, 1.98, delta=0.02)

    def test_nestacha_zerna_vymahaie_rishennia(self):
        t = ohliad(z_zapasom(зерно="≈0,00 міра"), "зима", "люта", "388/89")
        tysk = [l[2:] for l in t.split("── Тиск")[1].splitlines() if l.startswith("! ")]
        self.assertTrue(any("zerno" in x for x in NEST.resursy_tysku(tysk)), "на порожню комору зерна вибору не питають")

    def test_nestacha_sina_vymahaie_rishennia(self):
        t = ohliad(z_zapasom(сіно="≈0,00 копиця"), "зима", "люта", "388/89")
        self.assertIn("sino", NEST.resursy_tysku([l[2:] for l in t.splitlines() if l.startswith("! ")]))

    def test_znos_ne_vidiemnyi(self):
        m = stan()
        for r in m["znos"]["hrupy"]:
            if r[0] in ("dakh_stiny", "pich"):
                r[1] = "0,1"
        t = ohliad(m, "зима", "люта", "388/89")
        self.assertNotRegex(t, r"(дах і стіни хати|піч і долівка).*→ -")

    def test_chyslo_trymaie_znak(self):
        self.assertEqual(Y.chyslo("-0,2"), -0.2)

    def test_chyslo_odnakove_v_modulakh(self):
        for s in ("1/2 міри", "≈пів міри", "≈0,5 міри"):
            self.assertEqual({Y.chyslo(s), HO.chyslo(s), L._chyslo(s), N._kilkist(s)}, {0.5}, s)

    def test_dvir_bez_ludei_ne_yist(self):
        self.assertEqual(Y.dushi({"selo": {"dushi": 0}}), 0)

    def test_luky_pratsia_i_urozhai(self):
        """Праця на сінокосі рахується з тих самих копиць, що й урожай лук."""
        m, d = stan(), B.dani()
        zv = B.zvychaina(m, d, 389, 6, {})["сіно"]
        self.assertAlmostEqual(zv, NEST.sinokis(m) * d["zvychaina_robota"]["sino_ld_na_kopytsiu"] * d["zvychaina_robota"]["sino_rozklad"]["6"], delta=0.05)

    def test_dushi_yidtsi(self):
        s = stan()["selo"]
        self.assertEqual(s["dushi"], len(s["yidtsi"]))


class Zvirka(unittest.TestCase):
    """pora.pravky_lykha — збереження маси між початком фази А й записом."""

    def zvirka(self, zmina, inshe=(), lykho=None, zerno=None):
        p = P.Pora("осінь", "388")
        m = stan()
        if zerno is not None:
            next(r for r in m["selo"]["komora"] if r[0] == "зерно")[1] = f"≈{zerno} міра"
        poch = P.chysla_dvoru(m)
        zmina(m)
        stare, P.hid = P.hid, lambda _: {"pochatok": poch}
        stare_h, P.HROM.pravky = P.HROM.pravky, lambda *a: []
        stare_l, P.LYKHO.lykho_pory = P.LYKHO.lykho_pory, lambda *a: lykho
        try:
            return tyho(P.pravky_lykha, p, {"inshe": list(inshe)}, m)[0]
        finally:
            P.hid, P.HROM.pravky, P.LYKHO.lykho_pory = stare, stare_h, stare_l

    @staticmethod
    def vivtsi(m, n):
        r = next(r for r in m["selo"]["hudoba"] if r[0] == "вівці")
        r[1] = str(int(r[1]) + n)

    def test_bez_zmin(self):
        self.assertEqual(self.zvirka(lambda m: None), [])

    def test_vtrata_i_kupivlia_razom(self):
        """Яма зіпсувала 0,8 міри, того ж листопада купили 2 — записана купівля мусить пройти."""
        def z(m):
            next(r for r in m["selo"]["komora"] if r[0] == "зерно")[1] = "≈9,2 міра"
        ly = {"vypalo": [{"id": "yama", "nazva": "яма", "vtrata": "зерно −0,8", "mis": 9, "pravka": {"zerno": 0.8}}]}
        self.assertEqual(self.zvirka(z, [{"lykho": "yama", "shcho": "зіпсувалось"}, {"vyd": "зерно", "zmina": 2, "shcho": "купили за вівцю"}], ly, 8), [])

    def test_vivtsi_nizvidky(self):
        self.assertTrue(self.zvirka(lambda m: self.vivtsi(m, 50)), "+50 овець без запису пройшли")

    def test_zerno_nizvidky(self):
        def z(m):
            next(r for r in m["selo"]["komora"] if r[0] == "зерно")[1] = "≈100,00 міра"
        self.assertTrue(self.zvirka(z), "+100 мір зерна без запису пройшли")

    def test_zapysana_zmina_skhodytsia(self):
        x = {"vyd": "вівці", "zmina": -3, "shcho": "ніж"}
        self.assertEqual(self.zvirka(lambda m: self.vivtsi(m, -3), [x]), [])
        self.assertTrue(self.zvirka(lambda m: None, [x]))


class Rechi(unittest.TestCase):
    def cli(self, f, *a, m):
        z = []
        s = RE.load, RE.save
        RE.load, RE.save = lambda: (json.loads(Y.FY.read_text(encoding="utf-8")), m), z.append
        try:
            tyho(f, list(a))
        finally:
            RE.load, RE.save = s
        return m

    def rich(self, m, n):
        return next(r for r in RE.spys(m) if r["rich"] == n)

    def test_lahodzhennia_ne_psuie(self):
        m = stan()
        r = self.rich(m, "верші Ансілині")
        r["bal"][3], r["maks"], r["remontiv"] = 10, 5, 3
        self.cli(RE.lahodyty, "верші Ансілині", "--shtuka", "4", "--koly", "вер. 388", "--mis", "9", "--khto", "х", m=m)
        self.assertGreaterEqual(r["bal"][3], 10)

    def test_nova_povertaie_bahatoshtuchnu(self):
        m = stan()
        r = self.rich(m, "миски")
        r["bal"], r["vtracheno"] = [None] * 4, "розбились"
        self.cli(RE.nova, "миски", "--shtuka", "1", "--koly", "вер. 388", "--mis", "9", "--zvidky", "гончар", m=m)
        self.assertFalse(r.get("vtracheno"), "нова миска є, а річ і далі «нема» — рушій її не бачить")


class Stado(unittest.TestCase):
    def test_bez_pivnia_kurchat_nema(self):
        s = stan()["selo"]["stado"]
        for k in s["kohorty"]:
            if k["vyd"] == "кури":
                k["nar"] = {"388": 3}  # півень 380 р. помер
        self.assertFalse(ST.ye_samets(s["kohorty"], "кури", "півень", "piven"))

    def test_piven_nezrozumilyi_riadok_padaie(self):
        k = {"vyd": "кури", "stat": "кури", "nar": {"388": 5}}
        self.assertTrue(ST.ye_samets([dict(k, piven="є — нар. 388")], "кури", "півень", "piven"))
        self.assertFalse(ST.ye_samets([dict(k, piven="нема")], "кури", "півень", "piven"))
        with self.assertRaises(ValueError):
            ST.ye_samets([dict(k, piven="один — нар. 388")], "кури", "півень", "piven")

    def test_bez_barana_yahniat_nema(self):
        s = stan()["selo"]["stado"]
        for k in s["kohorty"]:
            if k["stat"] in ("баран", "баранчики"):
                k["nar"] = {x: 0 for x in k["nar"]}
        self.assertIn(": 0 ягнят", tyho(HO.narodzh, random.Random(1), s, 389)[1])

    def test_zvedennia(self):
        m = stan()
        h = {r[0]: Y.chyslo(r[1]) for r in m["selo"]["hudoba"]}
        self.assertEqual({k: h[k] for k in ST.zvedennia(m["selo"]["stado"])}, ST.zvedennia(m["selo"]["stado"]))


class Kydky(unittest.TestCase):
    def test_poriadok_por_odnakovyi(self):
        import hromada, maistry
        for n in (388, 399, 999, 1000):
            for p in Y.PORY:
                self.assertEqual({L.poriadok(p, n), hromada.poriadok(p, n), maistry.poriadok(p, n), Z.indeks(p, n)}, {Z.indeks(p, n)})
                self.assertEqual({L.znak(p, n), hromada.znak(p, n), N.znak(p, n), P.Pora(p, str(n)).znak}, {L.znak(p, n)})

    def test_arkush_roku_raz(self):
        """Повторний rik.py того самого року не дає другого аркуша."""
        k = kopiia(TYM / "arkush")
        for _ in range(2):
            subprocess.run([sys.executable, "tools/rik.py", "389", "середній"], cwd=k, capture_output=True)
        self.assertEqual((k / "journal/kydky.md").read_text(encoding="utf-8").count("серпень 389 ════"), 1)

    def test_mertvi_ne_diiut(self):
        """Померлий (Ансіла † 385) не може лагодити річ восени 388."""
        p, m = P.Pora("осінь", "388"), stan()
        d = {"rechi": [{"dija": "lahodyty", "rich": "лук", "mis": 9, "khto": "Ансіла", "chomu": "х"}]}
        self.assertTrue(any("Ансіла" in x or "помер" in x for x in tyho(P.pomylky_rishen, p, d, m)[0]))


class Rozbir29(unittest.TestCase):
    """Помилки розбору 29.12.2026, яких перші 29 тестів не мали."""

    def test_perevir_ne_pyshe_v_zhurnal(self):
        """Перевірка й перегляд — не кидки: journal/kydky.md не міняється."""
        f = BAZA / "journal/kydky.md"
        do = f.read_bytes()
        for c in ("perevir", "pokaz"):
            self.assertEqual(subprocess.run([sys.executable, "tools/hospodarstvo.py", c], cwd=BAZA, capture_output=True).returncode, 0)
        self.assertEqual(f.read_bytes(), do)

    def test_dity_sela_rostut(self):
        """Село без пошестей за 60 років не гасне: діти стають дорослими."""
        import svit
        r, dor, dit = random.Random(3), 42, 34
        b = svit.vikova_budova()
        for _ in range(60):
            v = r.choices(range(15), b[:15], k=dit) + r.choices(range(15, len(b)), b[15:], k=dor)
            pomer = [x for x in v if r.random() < svit.shans_smerti(x)]
            for x in pomer:
                v.remove(x)
            vyrosly = svit.dorosly_bezimenni(r, v)
            nar = len(svit.narodzhennia_bezimennykh(r, v))
            dor = sum(x >= 15 for x in v) + vyrosly
            dit = sum(x < 15 for x in v) - vyrosly + nar
        self.assertGreater(dor + dit, 40)

    def test_vist_ne_ranishe_za_podiiu(self):
        """Осіння подія року N не потрапляє в аркуш вересень N−1 — серпень N; вість, що вже дійшла, вдруге не новина."""
        import rik
        kh = json.loads((BAZA / "state/khronika.json").read_text(encoding="utf-8"))
        e = next(x for x in kh["roky"] if x["rik"] == 386)
        stare, rik.ROOT = rik.ROOT, BAZA
        try:
            self.assertTrue(rik.vzhe_diyshla(e))  # у зразку Одотей дійшов (аркуш 388)
            self.assertFalse(rik.vzhe_diyshla(dict(e, rik=399)))
        finally:
            rik.ROOT = stare
        k = kopiia(TYM / "vist")
        (k / "state/khronika.json").write_text(json.dumps({**kh, "roky": [dict(e, rik=389, mis=m_, shcho=s_) for m_, s_ in ((10, "ОСІННЯ"), (3, "ВЕСНЯНА"))]}, ensure_ascii=False), encoding="utf-8")
        o = subprocess.run([sys.executable, "tools/rik.py", "389", "середній", "--proba"], cwd=k, capture_output=True, text=True, encoding="utf-8").stdout
        self.assertIn("ВЕСНЯНА", o)
        self.assertNotIn("ОСІННЯ", o)

    def test_ditina_yist_menshe(self):
        y = json.loads(Y.FY.read_text(encoding="utf-8"))
        z = next(q for q in y["zapasy"] if q["id"] == "zerno")
        m = {"selo": {"dushi": 2, "yidtsi": ["Гайна", "Суїмбал (Гундісів син)"]}}
        self.assertAlmostEqual(Y.vytrata(z, 10, m, {}, False, 388), 0.33 + 0.17)

    def test_borh_snopiv(self):
        """З'їдене з перших снопів лишається боргом звозові, а не стирається нулем."""
        import tempfile as T
        m = z_zapasom(зерно="≈1,28 міра")
        m["znos"]["zapysani_pory"] = [x for x in m["znos"]["zapysani_pory"] if x != "«літо» 388"]
        y, fm = json.loads(Y.FY.read_text(encoding="utf-8")), pathlib.Path(T.mkdtemp(dir=TYM)) / "m.json"
        s = Y.load, Y.FM
        NEST.rishennia(m).append({"pora": "«літо» 388", "resurs": "drova", "vybir": "ne"})
        Y.load, Y.FM = lambda: (y, m), fm
        try:
            tyho(Y.pora, ["літо", "звичайне", "--rik", "388", "--zapysaty"])
        finally:
            Y.load, Y.FM = s
        self.assertAlmostEqual(Y.borh_zi_snopiv(json.loads(fm.read_text(encoding="utf-8")), 388), 0.70, delta=0.02)

    def test_slova_chysla(self):
        import chysla
        for s, x in (("півтора мішка", 1.5), ("пів міри", 0.5), ("півень є", None), ("−½ мішка", -0.5), ("з літа 383", None), ("≈350,00 копиць", 350), ("300", 300)):
            self.assertEqual(chysla.chyslo(s), x, s)

    def test_pora_po_cherzi(self):
        m = stan()
        with self.assertRaises(SystemExit):
            tyho(Y.zapys, m, {}, {}, "весна", ["--rik", "389"])


class Naslidky(unittest.TestCase):
    """П4 і П5 (рішення Дена 29.12.2026): нестача карає помірно, урожай — від рук і волів."""
    def z_nestacheiu(self, znak, **kv):
        m = stan()
        m["selo"].setdefault("nestacha_pory", {})[znak] = {k: {"brakuie": 1, "z": 1, "chastka": v} for k, v in kv.items()}
        return m

    def test_poperednia(self):
        self.assertEqual([NASL.poperednia(z) for z in ("«осінь» 388", "«зима» 388/89", "«весна» 389", "«літо» 389")],
                         ["«літо» 388", "«осінь» 388", "«зима» 388/89", "«весна» 389"])

    def test_chastka_nestachi(self):
        """Порожня комора — ≈100 %; усього вдосталь — нестачі нема; з'їдене з перших снопів — не голод."""
        for zerno, pora_, rik, ph, vid, do in (("0", "зима", "388/89", "звичайна", .95, 1), ("9", "зима", "388/89", "звичайна", 0, 0), ("0,66", "літо", "389", "звичайне", 0, .45)):
            m, vyd = z_zapasom(зерно=zerno), {}
            stare, Y.zapys = Y.zapys, lambda *a: vyd.update(a[7])
            st_, NEST.resursy_tysku = NEST.resursy_tysku, lambda t: []
            sb, B.rishennia_pory = B.rishennia_pory, lambda *a: True
            y = json.loads(Y.FY.read_text(encoding="utf-8"))
            sl, Y.load = Y.load, lambda: (y, m)
            m["znos"].setdefault("rechi_vypadky", []).append(Y.znak_pory(pora_, ["--rik", rik]))
            try:
                tyho(Y.pora, [pora_, ph, "--rik", rik, "--zapysaty"])
            finally:
                Y.zapys, NEST.resursy_tysku, B.rishennia_pory, Y.load = stare, st_, sb, sl
            ch = vyd.get("zerno", {}).get("chastka", 0)
            self.assertTrue(vid <= ch <= do, (zerno, pora_, vyd))

    def test_holod_i_kholod_pidnimaiut_shans(self):
        h = {"mitsnist": "звичайний", "oznaky": [], "linii": {}}
        q = lambda *t: Z.shans_smerti_pory(h, 30, "весна", 1550, False, None, False, (), True, *t)[0]  # noqa: E731
        self.assertLess(q(), q(0, 1)); self.assertLess(q(0, 1), q(1, 0))
        self.assertLess(q(1, 1), q() * 1.9, "помірно: разом менш як удвічі")

    def test_kholod_kashel_udvichi(self):
        def raziv(kh):
            stare, Z.R, n = Z.R, random.Random(5), 0
            try:
                for _ in range(6000):
                    h = {"mitsnist": "звичайний", "oznaky": [], "linii": {}}
                    Z.oznaky_pory(h, 30, "весна", 1550, "389-04", "весна 389", False, [], None, 0.0, kh)
                    n += any(o["liniia"] == "груди" for o in h["oznaky"])
            finally:
                Z.R = stare
            return n
        self.assertAlmostEqual(raziv(1.0) / raziv(0.0), 2, delta=.35)

    def test_ruky_slabnut(self):
        m = self.z_nestacheiu("«зима» 388/89", zerno=1)
        self.assertAlmostEqual(NASL.ruky(m, "«весна» 389"), .8)
        self.assertEqual(NASL.ruky(stan(), "«весна» 389"), 1)

    def test_padizh_pomirnyi(self):
        """Без нестачі не падає ніхто; за повної — у середньому менше третини; стадо в стані кидок не чіпає."""
        sd = stan()["selo"]["stado"]
        self.assertEqual(NASL.padizh(random.Random(1), sd, 389, 0)[0], {})
        do = json.dumps(sd)
        vs = sum(ST.zvedennia(sd).get(k, 0) for k in ("корови", "воли", "молодняк ВРХ", "вівці"))
        pade = [sum(NASL.padizh(random.Random(i), sd, 389, 1)[0].values()) / vs for i in range(200)]
        self.assertEqual(do, json.dumps(sd))
        self.assertTrue(.1 < sum(pade) / 200 < .33, sum(pade) / 200)

    def test_okit_bez_sina_ridshyi(self):
        def yahniat(s):
            return sum(int(re.search(r"Окіт .*?: (\d+) ягнят", tyho(HO.narodzh, random.Random(i), stan()["selo"]["stado"], 389, s)[1]).group(1)) for i in range(60))
        self.assertLess(yahniat(1), yahniat(0) * .85)

    def test_urozhai_vid_ruk(self):
        m = stan()
        s = m["selo"]
        ur = next(u for u in HO.UROZHAI if u[0] == "середній")
        povnyi = HO.urozhai_po_smuhakh(s, ur, random.Random(3), 389)[0]
        s["pole"] = {"«літо» 389": {"chastka": .5}}
        self.assertAlmostEqual(HO.urozhai_po_smuhakh(s, ur, random.Random(3), 389)[0], povnyi / 2, delta=.15)
        s["pole"] = {"«осінь» 388": {"chastka": 0}}
        self.assertTrue(0 < HO.urozhai_po_smuhakh(s, ur, random.Random(3), 389)[0] < povnyi, "без сівби озимого лишається яре")

    def test_pole_teper_vstyhaie(self):
        """Двоє й пара волів — двір устигає; один чоловік чи без волів — ні, і рушій питає рішення."""
        m = stan()
        t = {p: ohliad(m, p, ph, r) for p, ph, r in (("осінь", "тиха", "388"), ("весна", "звичайна", "389"), ("літо", "звичайне", "389"))}
        for p, x in t.items():
            self.assertIn("Поле:", x); self.assertNotIn("! поле:", x, p)
        next(r for r in m["selo"]["hudoba"] if r[0] == "воли")[1] = "0"
        x = ohliad(m, "весна", "звичайна", "389")
        self.assertIn("! поле:", x); self.assertIn("pole_voly", x)
        m = stan()
        m["rozbudova"]["ruky"] = [r for r in m["rozbudova"]["ruky"] if r["hto"] == "Свануільда"]
        self.assertIn("! поле:", ohliad(m, "літо", "звичайне", "389"))

    def test_lito_bez_drov_ne_kholod(self):
        self.assertEqual(NASL.kholod(self.z_nestacheiu("«літо» 389", drova=1), "«осінь» 389"), 0)
        self.assertEqual(NASL.kholod(self.z_nestacheiu("«зима» 388/89", drova=1), "«весна» 389"), 1)

    def test_zastaryile_bez_chastky(self):
        """Старий запис «літо» 388 (борг снопів, частки нема) — не голод восени 388."""
        self.assertEqual(NASL.holod(stan(), "«осінь» 388"), 0)


class Shliub(unittest.TestCase):
    """Сватання: нагода — раз на рік кубиком, рішення — персонажа, весілля міняє весь стан."""
    @classmethod
    def setUpClass(cls):
        cls.k = kopiia(TYM / "shliub")
        cls.vdova = {"id": "vdova", "opys": "вдова", "zvidky": "сусіднє село", "vdova": True, "stat": "ж", "dity_skilky": 1, "znaiomstvo": 3, "stan": "vilna"}
        cls.fs = cls.k / "state/shliub.json"
        cls.pysh([cls.vdova])

    @classmethod
    def pysh(cls, kand):
        cls.fs.write_text(json.dumps({"kandydaty": kand, "roky": {}, "rishennia": []}, ensure_ascii=False))

    def cmd(self, *a):
        return subprocess.run([sys.executable, "tools/shliub.py", *map(str, a)], cwd=self.k, capture_output=True, text=True)

    def j(self, n):
        return json.loads((self.k / "state" / n).read_text(encoding="utf-8"))

    def test_uves_shliakh(self):
        r = self.cmd("kydok", 389, "--seed", 4)
        self.assertEqual(r.returncode, 0, r.stderr)
        k = self.j("shliub.json")["kandydaty"][0]
        self.assertTrue(k["imya"] and 22 <= 388 - k["nar"] <= 38 and len(k["dity"]) == 1, k)
        self.assertTrue(all(q["nar"] - k["nar"] >= 17 for q in k["dity"]), k)
        self.assertIn("не перекидаю", self.cmd("kydok", 389, "--seed", 2).stdout)
        self.assertEqual(k, self.j("shliub.json")["kandydaty"][0])
        self.assertEqual(k["stan"], "vilna")
        self.assertNotEqual(self.cmd("rishennia", "осінь", "--rik", 388, "vesillia", "--khto", "vdova", "--mis", 10, "--chomu", "х").returncode, 0, "без згоди весілля нема")
        for seed in range(1, 9):  # відмова — теж чесний вихід; далі пробуємо іншого року
            if self.j("shliub.json")["kandydaty"][0]["stan"] == "zaruchena":
                break
            self.cmd("rishennia", "осінь", "--rik", 387 + seed, "svataty", "--khto", "vdova", "--mis", 10, "--chomu", "двір без жінки", "--seed", seed)
        self.assertEqual(self.j("shliub.json")["kandydaty"][0]["stan"], "zaruchena")
        r = self.cmd("rishennia", "зима", "--rik", 388, "vesillia", "--khto", "vdova", "--mis", 1, "--chomu", "по святах")
        self.assertEqual(r.returncode, 0, r.stderr)
        m, zd = self.j("mayno.json"), self.j("zdorovya.json")["lyudy"]
        self.assertEqual(m["selo"]["dushi"], 4)
        z = m["selo"]["yidtsi"][2]
        self.assertTrue(zd[z].get("zaminya"))
        self.assertEqual(m["rozbudova"]["ruky"][-1], {"hto": z, "rol": "жінка", "vid": "389-01"})
        self.assertTrue(any(q[:2] == ["Гайна", z] for q in self.j("stosunky.json")["pary"]))
        self.assertEqual(self.cmd("perevir").returncode, 0)
        for c in (["tools/yadro.py", "perevir"], ["tools/zdorovya.py", "perevir"], ["tools/imena.py", "perevir"], ["tools/build_book.py"], ["tools/pislya_hlavy.py"]):
            (self.k / "docs").mkdir(exist_ok=True)
            x = subprocess.run([sys.executable, *c], cwd=self.k, capture_output=True, text=True)
            self.assertEqual(x.returncode, 0, (c, x.stdout[-900:], x.stderr[-600:]))
        r = self.cmd("kydok", 390, "--seed", 5)
        self.assertIn("у шлюбі", r.stdout)


class Spadok(unittest.TestCase):
    """Після оповідача: двір і слово — тому, хто успадкував; прямих нема — найближча рідня (Ден, 29.12.2026)."""
    def setUp(self):
        self.k = kopiia(TYM / ("spadok-" + self._testMethodName))

    def j(self, n, f=None):
        p = self.k / "state" / n
        d = json.loads(p.read_text(encoding="utf-8"))
        if f:
            f(d)
            p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return d

    def cmd(self, *a):
        return subprocess.run([sys.executable, "tools/spadok.py", *a], cwd=self.k, capture_output=True, text=True)

    def smert(self, *im):
        self.j("lyudy.json", lambda d: [x.update(pom=388) for x in d["lyudy"] if x["imya"] in im])

    def dytyna(self, imya, nar, stat):
        self.j("lyudy.json", lambda d: d["lyudy"].append({"imya": imya, "nar": nar, "mis": 3, "hto": "дитина Гайни", "grupa": "Родина Ансіли"}))
        self.j("rodovid.json", lambda d: d["osoby"].append({"id": "d" + str(nar), "imya": imya, "stat": stat, "ryad": 3, "x": 1, "bat": ["hayna"], "lyudy": imya}))
        self.j("mayno.json", lambda d: (d["selo"]["yidtsi"].append(imya), d["selo"].update(dushi=len(d["selo"]["yidtsi"]))))

    def test_bez_ditei_naiblyzhcha_ridnia(self):
        self.assertIn("Сваніла", self.cmd("hotovnist").stdout)
        self.assertEqual(self.cmd("perevir").returncode, 0, self.cmd("perevir").stdout)
        self.smert("Сваніла", "Немовля (хлопчик; мати Сваніла; січ. 387)")
        self.assertIn("Дагамунд", self.cmd("hotovnist").stdout, "сестри нема — двір дядька")

    def test_dytyna_spadkuie_a_dvorom_pravyt_opikun(self):
        self.dytyna("Тестила", 385, "ж")
        t = self.cmd("hotovnist").stdout
        self.assertIn("слово — Тестила", t)
        self.assertIn("опікун: Свануільда", t)

    def test_dytyna_poza_rodovodom_ne_zhubytsia(self):
        self.j("rodovid.json", lambda d: (d["osoby"].append({"id": "zh", "imya": "Зія", "stat": "ж", "ryad": 2, "x": 1, "lyudy": "Зія"}),
                                          next(x for x in d["osoby"] if x["id"] == "hayna")["para"].append("zh")))
        self.j("zdorovya.json", lambda d: d["lyudy"].update({"Немовля (хлопчик; мати Зія; січ. 390)": {"maty": "Зія", "nemovlya": True}}))
        self.assertIn("нема в rodovid.json", self.cmd("perevir").stdout)

    def test_smert_opovidacha(self):
        self.assertNotEqual(self.cmd("opys").returncode, 0, "живого не ділять")
        self.smert("Гайна")
        self.assertEqual(self.cmd("perevir").returncode, 1)
        self.assertEqual(self.cmd("opys").returncode, 0)
        d = json.loads((self.k / "journal/spadok/hayna.json").read_text(encoding="utf-8"))
        self.assertEqual(d["spadkoiemets"], "Сваніла")
        rozd = {x["rozdil"] for x in d["ryadky"]}
        self.assertTrue({"двір", "худоба", "борг", "свій двір", "обов'язок", "ціль"} <= rozd, rozd)
        self.assertTrue(any("Свануільда" in x["shcho"] for x in d["ryadky"]), "стару матір не забути")
        self.assertIn("не розподілено", self.cmd("perevir").stdout)
        r = subprocess.run([sys.executable, "tools/pora.py", "kydky", "осінь", "--rik", "388", *([])], cwd=self.k, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0, "без нового оповідача пори не кидати")


class Prohin(unittest.TestCase):
    """Цикл рік → чотири пори справжніми командами (testy/progin.py), рішення — скриптом."""

    @classmethod
    def setUpClass(cls):
        cls.k = kopiia(TYM / "prohin")
        cls.bulo = (cls.k / "journal/kydky.md").read_text(encoding="utf-8")
        r = subprocess.run([sys.executable, str(TUT / "progin.py"), str(cls.k), "11", os.environ.get("ROKIV", "2"), "rozum", str(TYM / "o.json")],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise RuntimeError(r.stderr[-1500:])
        cls.o = json.loads((TYM / "o.json").read_text(encoding="utf-8"))
        cls.nove = (cls.k / "journal/kydky.md").read_text(encoding="utf-8")[len(cls.bulo):]

    def test_bez_padin(self):
        self.assertEqual(self.o["padinnia"], [])
        self.assertTrue(self.o["kinec"] is None or "вимер" in self.o["kinec"], self.o["kinec"])

    def test_masa(self):
        self.assertEqual(self.o["masa"], [])

    def test_nema_vidiemnykh(self):
        self.assertEqual(self.o["vidiemni"], [])

    def test_perevirky_moduliv(self):
        self.assertEqual(self.o["perevir"], {})

    def test_odyn_kydok_na_poru(self):
        for pochatok in ("Випадки з речами — ", "Лихо пори — ", "Нагода пори — ", "Новинки — ", "Громада — ", "=== Здоров'я, "):
            c = collections.Counter(re.findall(rf"^{pochatok}([^;=]+)", self.nove, re.M))
            self.assertTrue(c, pochatok)
            self.assertEqual({k: v for k, v in c.items() if v > 1}, {}, pochatok)

    def test_mertvym_ne_kydaiut(self):
        """Після «ПОМИРАЄ ЦІЄЇ ПОРИ» людини в кидках здоров'я наступних пір нема."""
        mertvi = set()
        for blok in self.nove.split("=== Здоров'я, ")[1:]:
            blok = blok.split("\n## ")[0]
            for imya in mertvi:
                self.assertNotRegex(blok, rf"(?m)^- {re.escape(imya)}(,| \[|:)")
            tut = None
            for l in blok.splitlines():
                if l.startswith("- "):
                    tut = re.split(r", \d+| \[|: ", l[2:])[0]
                elif "ПОМИРАЄ ЦІЄЇ ПОРИ" in l:
                    mertvi.add(tut)


def tearDownModule():
    shutil.rmtree(TYM, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
