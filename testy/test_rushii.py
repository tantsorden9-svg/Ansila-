#!/usr/bin/env python3
"""Тести рушія — чистий Python, без зовнішніх пакетів.

  python3 -m unittest testy.test_rushii            — усі; відомі помилки падають (видно, що лагодити)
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
    return kudy


kopiia(BAZA)
sys.path.insert(0, str(BAZA / "tools"))
import budova as B, hospodarstvo as HO, lykho as L, nahoda as N, nestachi as NEST, pora as P, rechi as RE, stado as ST, yadro as Y, zdorovya as Z  # noqa: E402,E401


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

    @vidoma("П3")
    def test_nestacha_za_vsiu_poru(self):
        """Тиск каже нестачу за всю пору, а не лише за перший місяць без запасу."""
        t = ohliad(z_zapasom(зерно="≈0,00 міра"), "літо", "звичайне", "389")
        q = float(re.search(r"^! зерно.*СКІНЧИТЬСЯ.*бракує ≈([\d.]+)", t, re.M).group(1))
        self.assertAlmostEqual(q, 1.98, delta=0.02)

    @vidoma("П4")
    def test_nestacha_zerna_vymahaie_rishennia(self):
        t = ohliad(z_zapasom(зерно="≈0,00 міра"), "зима", "люта", "388/89")
        tysk = [l[2:] for l in t.split("── Тиск")[1].splitlines() if l.startswith("! ")]
        self.assertTrue(any("zerno" in x for x in NEST.resursy_tysku(tysk)), "на порожню комору зерна вибору не питають")

    def test_nestacha_sina_vymahaie_rishennia(self):
        t = ohliad(z_zapasom(сіно="≈0,00 копиця"), "зима", "люта", "388/89")
        self.assertIn("sino", NEST.resursy_tysku([l[2:] for l in t.splitlines() if l.startswith("! ")]))

    @vidoma("П8")
    def test_znos_ne_vidiemnyi(self):
        m = stan()
        for r in m["znos"]["hrupy"]:
            if r[0] in ("dakh_stiny", "pich"):
                r[1] = "0,1"
        t = ohliad(m, "зима", "люта", "388/89")
        self.assertNotRegex(t, r"(дах і стіни хати|піч і долівка).*→ -")

    @vidoma("П8")
    def test_chyslo_trymaie_znak(self):
        self.assertEqual(Y.chyslo("-0,2"), -0.2)

    @vidoma("П14")
    def test_chyslo_odnakove_v_modulakh(self):
        for s in ("1/2 міри", "≈пів міри", "≈0,5 міри"):
            self.assertEqual({Y.chyslo(s), HO.chyslo(s), L._chyslo(s), N._kilkist(s)}, {0.5}, s)

    @vidoma("П15")
    def test_dvir_bez_ludei_ne_yist(self):
        self.assertEqual(Y.dushi({"selo": {"dushi": 0}}), 0)

    @vidoma("П13")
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

    @vidoma("П1")
    def test_vtrata_i_kupivlia_razom(self):
        """Яма зіпсувала 0,8 міри, того ж листопада купили 2 — записана купівля мусить пройти."""
        def z(m):
            next(r for r in m["selo"]["komora"] if r[0] == "зерно")[1] = "≈9,2 міра"
        ly = {"vypalo": [{"id": "yama", "nazva": "яма", "vtrata": "зерно −0,8", "mis": 9, "pravka": {"zerno": 0.8}}]}
        self.assertEqual(self.zvirka(z, [{"lykho": "yama", "shcho": "зіпсувалось"}, {"vyd": "зерно", "zmina": 2, "shcho": "купили за вівцю"}], ly, 8), [])

    @vidoma("П2")
    def test_vivtsi_nizvidky(self):
        self.assertTrue(self.zvirka(lambda m: self.vivtsi(m, 50)), "+50 овець без запису пройшли")

    @vidoma("П2")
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

    @vidoma("П6")
    def test_lahodzhennia_ne_psuie(self):
        m = stan()
        r = self.rich(m, "верші Ансілині")
        r["bal"][3], r["maks"], r["remontiv"] = 10, 5, 3
        self.cli(RE.lahodyty, "верші Ансілині", "--shtuka", "4", "--koly", "вер. 388", "--mis", "9", "--khto", "х", m=m)
        self.assertGreaterEqual(r["bal"][3], 10)

    @vidoma("П7")
    def test_nova_povertaie_bahatoshtuchnu(self):
        m = stan()
        r = self.rich(m, "миски")
        r["bal"], r["vtracheno"] = [None] * 4, "розбились"
        self.cli(RE.nova, "миски", "--shtuka", "1", "--koly", "вер. 388", "--mis", "9", "--zvidky", "гончар", m=m)
        self.assertFalse(r.get("vtracheno"), "нова миска є, а річ і далі «нема» — рушій її не бачить")


class Stado(unittest.TestCase):
    @vidoma("П10")
    def test_bez_pivnia_kurchat_nema(self):
        s = stan()["selo"]["stado"]
        for k in s["kohorty"]:
            if k["vyd"] == "кури":
                k["nar"] = {"388": 3}  # півень 380 р. помер
        self.assertFalse(ST.ye_samets(s["kohorty"], "кури", "півень", "piven"))

    @vidoma("П10")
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

    @vidoma("П16")
    def test_arkush_roku_raz(self):
        """Повторний rik.py того самого року не дає другого аркуша."""
        k = kopiia(TYM / "arkush")
        for _ in range(2):
            subprocess.run([sys.executable, "tools/rik.py", "389", "середній"], cwd=k, capture_output=True)
        self.assertEqual((k / "journal/kydky.md").read_text(encoding="utf-8").count("серпень 389 ════"), 1)

    @vidoma("П9")
    def test_mertvi_ne_diiut(self):
        """Померлий (Ансіла † 385) не може лагодити річ восени 388."""
        p, m = P.Pora("осінь", "388"), stan()
        d = {"rechi": [{"dija": "lahodyty", "rich": "лук", "mis": 9, "khto": "Ансіла", "chomu": "х"}]}
        self.assertTrue(any("Ансіла" in x or "помер" in x for x in tyho(P.pomylky_rishen, p, d, m)[0]))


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
