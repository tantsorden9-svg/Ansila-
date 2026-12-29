"""Сайт показує лише чистий текст (Ден, 29.12.2026): жодних позначок, кидків, рахунку рушія й назв файлів."""
import html
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

KOR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOR / "tools"))
import chysto  # noqa: E402

BRUD = re.compile(r"\[(?!…)|⚄|МОДЕЛЬ|ПРИПУЩЕНН|рушій|рушія|\bкидо?к\b|\bжурнал\w* (?:кид|розд)|\bseed\b|\w\.(?:md|json|py)\b|\bstate/|розд\. ?\d|запис до")


class Tekst(unittest.TestCase):
    def test_istoriia_chysel_vidrizana(self):
        self.assertEqual(chysto.tekst("рахунок рушія на кінець пори «літо» 389 [МОДЕЛЬ]; запис до рушія: ≈1,2 міри [журнал 266]"), "")
        self.assertEqual(chysto.tekst("з волової сириці (січ. 386) [запис 259]; раніше: старі, дод. кидок"), "з волової сириці (січ. 386)")

    def test_vkladeni_duzhky(self):
        self.assertEqual(chysto.tekst("батькові [МОДЕЛЬ: як 385 [журнал 262]]; ставить чи ні — [?]"), "батькові; ставить чи ні")

    def test_slova_lyudei_tsili(self):
        t = "«Віддана — значить їхня; у мене четверо»; говорив Дагамунд (квіт. 384)"
        self.assertEqual(chysto.tekst(t), t)

    def test_rozdil_lyshaie_prozu(self):
        self.assertEqual(chysto.rozdil("<p>Сказав: «[…] ні». <em>Чому?</em> — <code>vira.md</code> §5; далі</p>"), "<p>Сказав: «[…] ні». <em>Чому?</em>; далі</p>")
        self.assertEqual(chysto.rozdil("<li>[середня] Оборіг відомий [МОДЕЛЬ].</li>"), "<li>Оборіг відомий.</li>")


class Sait(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_book as b
        cls.st = {"двір": b.storinka(b.dlia_chytacha(b.hosp_page())), "люди": b.storinka(b.people_page([])), "дерево": b.storinka(b.rodovid_storinka())}

    def test_storinky_chysti(self):
        for n, s in self.st.items():
            s = re.sub(r"<(script|style)\b.*?</\1>", "", s, flags=re.S)
            t = html.unescape(re.sub(r"<[^>]+>", " ¦ ", s) + " ¦ " + " ¦ ".join(re.findall(r'(?:data-[nqz]|title)="([^"]*)"', s)))
            self.assertEqual([t[max(0, m.start() - 40):m.end() + 40] for m in BRUD.finditer(t)][:5], [], n)
            self.assertGreater(len(t), 5000, n)

    def test_tablytsi_rushiia_skhovano(self):
        self.assertEqual(chysto.rozdil('<p>а</p><table class="geo"><tr><th>Господарство на кінець пори (рушій, [МОДЕЛЬ])</th></tr></table><p>б</p>'), '<p>а</p><p>б</p>')

    def test_rozdily_bez_poznachok(self):
        import build_book as b
        for f in sorted((KOR / "chapters").glob("*.md")):
            t = re.sub(r"<[^>]+>", "", chysto.rozdil(b.md_to_html(f.read_text(encoding="utf-8"))[2]))
            self.assertEqual(re.findall(r"(?i)пам.ять стану|\d/10\b|НАСЛІДКИ ЦИКЛУ", t), [], f.name)
            self.assertGreater(len(t), 900, f.name)
            self.assertEqual(re.findall(r"\[(?!…)[^\]]{0,40}|МОДЕЛЬ|\w+\.(?:md|json)\b", t)[:3], [], f.name)


if __name__ == "__main__":
    unittest.main()
