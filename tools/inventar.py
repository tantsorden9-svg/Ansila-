#!/usr/bin/env python3
"""Сторінка «Ансіла: речі й двір» — фігура героя зі слотами й інвентар у картинках.

Усе береться з state/mayno.json, тож сторінка оновлюється сама після кожного циклу:
що зникло з mayno.json — зникає з картинки, що з'явилось — з'являється (з іконкою за назвою).

  python3 inventar.py <mayno.json> <вихід.html> [yadro-dani.json]   — окрема сторінка (макет)

У build_book.py: from inventar import rechi_page, CSS, JS — див. README.md поруч.
Іконки й фігура — власні SVG (без чужих картинок), за дослідженням rechi-odyag-zbroya.md.
"""
import html, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kalendar  # noqa: E402  спільний календар (місяці)

e = html.escape

# ---------------------------------------------------------------- іконки: кольорові малюнки 32×32 у стилі фігури
# Кожна річ — свій малюнок: заливка кольором матеріалу + темний контур (#1b1b1b), як у фігури.
# P — замкнена фігура з контуром, L — лінія (колір, товщина), C/E/R — коло, еліпс, прямокутник.

def _budivli(d, dvir="ansily"):
    """Будівлі двору для сторінки — з rozbudova.budivli (єдине місце; tools/budova.py → budivli_riadky)."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import budova
    return budova.budivli_riadky(d, dvir)

def P(d, f):
    return f'<path d="{d}" fill="{f}"/>'


def L(d, s, w=1.2, extra=""):
    return f'<path d="{d}" fill="none" stroke="{s}" stroke-width="{w}"{extra}/>'


def C(cx, cy, r, f):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{f}"/>'


def E(cx, cy, rx, ry, f, rot=""):
    t = f' transform="rotate({rot} {cx} {cy})"' if rot != "" else ""
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{f}"{t}/>'


def R(x, y, w, h, f, rx=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}"/>'


# матеріали
OVCH, HUTRO, LON, LON2, VOVNA, VOVNA2 = "#94714B", "#E2D8C3", "#D8CFB8", "#E9E3D2", "#C9C1AE", "#9C968A"
SHK, SHK2, ZAL, ZAL2, BRONZ = "#8A6240", "#5A3D25", "#9AA0A4", "#B9BEC2", "#C7A65A"
DER, DER2, DER3, GLYNA, SIRYI = "#8B6B45", "#B89466", "#5A3D25", "#A0674A", "#6F7275"
ZOL, ZELEN, ZELEN2, ZEMLIA, SOLOMA = "#D9B44A", "#6F9A4E", "#8DAA5C", "#6E5236", "#C9A64A"
CHERV, KIST = "#A8423A", "#E6DCC4"

I = {
 # одяг
 "kozhukh": P("M11 5 6 8 4 21l4 1 1-7v13h14V15l1 7 4-1-2-13-5-3q-2 3-5 3t-5-3Z", OVCH)
            + P("M10.5 5.5Q12 10 16 10t5.5-4.5L23 6.5Q20 12 16 12T9 6.5Z", HUTRO)
            + R(15, 11, 2, 17, HUTRO) + R(8.5, 25.5, 15, 2.5, HUTRO, 1)
            + P("M4 20l4 1-.4 2.2-4-1Z", HUTRO) + P("M28 20l-4 1 .4 2.2 4-1Z", HUTRO)
            + L("M11 15q1 4 0 8M21 15q-1 4 0 8", "#6E5236", 1),
 "sorochka": P("M11 5 6 8 4 15l4 1 1-4v15h14V12l1 4 4-1-2-7-5-3q-5 4-10 0Z", LON)
             + R(17, 18, 4.5, 4.5, "#B8AE96") + L("M17.6 18.6h3.3v3.3h-3.3z", "#6b6250", .7, ' stroke-dasharray="1 .8"')
             + L("M16 9v5", "#8E866F", 1),
 "sorochka_sv": P("M11 5 6 8 4 15l4 1 1-4v15h14V12l1 4 4-1-2-7-5-3q-5 4-10 0Z", LON2)
                + R(9, 22.5, 14, 3, CHERV) + L("M9.5 24l1.6-1.2 1.6 1.2 1.6-1.2 1.6 1.2 1.6-1.2 1.6 1.2 1.6-1.2 1.6 1.2", ZOL, .8)
                + P("M4.4 13.6 8 14.5l-.3 1.5-3.6-1Z", CHERV) + P("M27.6 13.6 24 14.5l.3 1.5 3.6-1Z", CHERV)
                + L("M11.4 5.6q4.6 3.4 9.2 0", CHERV, 1.6),
 "shtany": P("M10 4h12l2 23h-6l-2-14-2 14H8Z", VOVNA) + R(10, 4, 12, 3, "#8B7B63") + L("M16 7v5", "#8B7B63", 1),
 "onuchi": P("M9 5h6v21H9Z", VOVNA2) + P("M17 5h6v21h-6Z", VOVNA2)
           + L("M9 9l6 3M9 14l6 3M9 19l6 3M17 12l6-3M17 17l6-3M17 22l6-3", "#3E3A33", 1.4)
           + P("M8 26h8v3H7Z", SHK) + P("M16 26h8l1 3h-9Z", SHK),
 "poyas": R(2, 13, 28, 6, SHK2) + L("M4 16h3M25 16h3", "#8A6240", 1, ' stroke-dasharray="1 1"')
          + E(16, 16, 4.3, 3.8, "none").replace('fill="none"', 'fill="none" stroke="#9AA0A4" stroke-width="2.2"')
          + L("M16 12.2v7.6", ZAL, 1.8),
 "choboty": P("M11 4h7v15l8 3q2 1 1 5H11Z", SHK2) + R(10.6, 26, 16.6, 2.2, "#2e2016") + L("M11 8h7", "#8A6240", 1),
 "postoly": P("M4 24q0-5 6-5h12q6 1 6 5l-1 2H5Z", SHK) + L("M11 19l2-6 2 6 2-6 2 6 2-6", "#3B2818", 1.3)
            + L("M6 22q10 2 20 0", "#B08A5E", .8),
 "rukavytsia": P("M11 28V14q0-8 6-8t6 8v14Z", "#C7B79A") + P("M11 18q-5 0-4.5-6 1-2.5 4.5-.5Z", "#C7B79A")
               + R(10.5, 23, 13, 5, "#A89A80"),
 "shapka": P("M6 21q0-12 10-12t10 12Z", "#6E6556") + R(5, 19.5, 22, 5, "#D9CFBA", 2)
           + L("M9 22h.1M13 22.5h.1M17 22h.1M21 22.5h.1", "#A89A80", 1.6),
 "plashch": P("M16 4 7 8 4 28h24L25 8Z", "#7A6A55") + L("M16 5v23M11 9l-3 18M21 9l3 18", "#5E5040", .9)
            + C(10, 9.5, 2.6, BRONZ) + C(10, 9.5, 1, "#8E7230"),
 "fibula": P("M6 18Q10.5 6 19 11l8 5-1.2 2-7.2-4.2Q12 10 8.3 19Z", BRONZ)
           + R(22, 15, 5.5, 5, "#A88A3E", 1) + C(5, 18.5, 2.4, "#A88A3E") + C(5, 18.5, .9, "#6E5A28")
           + L("M6 21H26", ZAL, 1.4),
 # зброя
 "spys": L("M5 28 22 11", DER, 2.4) + P("M20.5 12.5 28 4l-2 9.5-3.2-.8Z", ZAL) + L("M20 13.5l2.5 2.5", "#2e2a25", 2),
 "shchyt": C(16, 16, 12.5, DER) + L("M10 5.5v21M16 3.5v25M22 5.5v21", DER3, .9) + L("M16 16m-12.5 0a12.5 12.5 0 1 0 25 0 12.5 12.5 0 1 0-25 0", "#3B2818", 1.8)
           + C(16, 16, 3.8, ZAL) + C(16, 16, 1.2, "#6E7377"),
 "luk": L("M9 3q15 13 0 26", DER, 2.4) + L("M9 3v26", "#E2D8C3", .8) + L("M6 16h20", DER2, 1.2)
        + P("M26 16l-3-2v4Z", ZAL) + L("M6 16l-2-2M6 16l-2 2", "#C0453A", 1.2),
 "starti": L("M5 28 22 11", DER, 2.2) + P("M20.5 12.5 28 4l-2 9.5-3.2-.8Z", ZAL)
           + L("M24 27Q12 24 6 10", DER2, 2.2) + L("M24 27 6 10", "#E2D8C3", .7)
           + L("M4 4l24 24M28 4 4 28", "#C4664F", 1.6, ' opacity=".55"'),
 # знаряддя
 "nizh": P("m14 18 12-12q1.5 4.5-2 7.5l-8 6.5Z", ZAL2) + L("M15.5 17.5l9-9", "#8A9094", .7)
         + P("m14 18 2 2-7 7.5q-2.5.5-2.5-2Z", "#CDB58C") + L("M10 24l-1-1M12 22l-1-1", "#8E7A58", .8),
 "kresalo": L("M6 14q0-4.5 4.5-4.5h11q4.5 0 4.5 4.5M6 14q0 3 3 3M26 14q0 3-3 3", ZAL, 2.4)
            + P("m11 20 7-1.5 2.5 5.5-7 2.5Z", "#9C9A8E") + L("M22 20.5l3-1.5M21.5 23.5l3 1.5M20 18l1.5-3", "#E3B23C", 1.2),
 "pysalo": P("M8 26 23 8l2.2 1.8L10.2 27.8Z", KIST) + E(25.7, 6.4, 2.8, 1.6, KIST, "-50")
           + L("M8 26l-2.4 3", "#8E866F", 1.4) + L("M12 23.5l1.5 1.2M15 20l1.5 1.2", "#A89A80", .7),
 "horshchyk": P("M9 10h14q3.5 4 2.2 10-1.2 7-9.2 7t-9.2-7Q5.5 14 9 10Z", SIRYI) + R(8, 7.5, 16, 2.8, "#5E6266", 1)
              + L("M9.5 15l2 2 2-2 2 2 2-2 2 2 2-2 2 2", "#A3A7A9", 1) + L("M10 20q6 2 12 0", "#8A8E90", .8),
 "horshchyky": P("M4 13h12q3 3 2 9-1 6-8 6t-8-6Q2 16 4 13Z", SIRYI) + R(3.4, 11, 13.2, 2.4, "#5E6266", 1)
               + L("M5 17l1.6 1.6 1.6-1.6 1.6 1.6 1.6-1.6 1.6 1.6 1.6-1.6", "#A3A7A9", .9)
               + P("M19 17h9q2 2.5 1.2 6.5-.8 4.5-5.7 4.5t-5.7-4.5Q17 19.5 19 17Z", GLYNA) + R(18.6, 15.4, 9.8, 2, "#7E4E36", 1),
 "mishok": P("M10 8q-2-2 0-4l2 2 4-2 4 2 2-2q2 2 0 4 6 6 5 14-1 6-11 6T5 22q-1-8 5-14Z", "#B8A77F")
           + R(18, 16, 5, 5, "#9C8B66") + L("M10 8h12", "#6B5A3A", 1.8) + L("M8 21q2 2 1 5", "#9C8B66", .8),
 "versha": P("M4 9v14l22-4q3-3 0-6Z", "#C9A878") + L("M9 10v12M14 11v10M19 12v8M4 13l22 2M4 19l22-2", "#7A5A3A", .9)
           + E(4, 16, 1.6, 7, "#5A3D25"),
 "hachok": L("M18 2v5", "#D8CFB8", 1) + C(18, 7, 1.6, ZAL) + L("M18 8.5V20q0 7-6 7t-5-5l3 2", ZAL, 2.2),
 "petlia": L("M12 14m-7 0a7 7 0 1 0 14 0 7 7 0 1 0-14 0", "#A0784E", 2) + L("M18 18l7 7", "#A0784E", 2)
           + P("M24 23h4l-1 7h-2Z", DER),
 "zherdyna": L("M6 29 26 3", DER, 2.6) + L("M26 3l-1 5M26 3l-5 1", DER, 1.8) + L("M9 25.5l2 1.5", "#E2D8C3", 1.4),
 "syrytsia": L("M16 16m-2 0a2 2 0 1 1 4 0 4 4 0 1 1-8 0 6 6 0 1 1 12 0 8 8 0 1 1-16 0 10 10 0 1 1 20 0", "#A0784E", 2.2),
 # комора
 "zerno": L("M11 30 13 7M21 30 19 7", "#B8933A", 1.3)
          + "".join(E(x, y, 1.9, 2.9, ZOL) for x, y in [(11, 11), (15, 11), (11, 16), (15, 16), (12, 21), (15.5, 21), (13.3, 6.5),
                                                       (17, 11), (21, 11), (17, 16), (21, 16), (17, 21), (20.5, 21), (19, 6.5)])
          + P("M7 28q9-5 18 0Z", "#C79A3A"),
 "nasinnia": P("M9 11q-1.5-2 0-3.5l2 1.5 3.5-1.5 3.5 1.5 2-1.5q1.5 1.5 0 3.5 5 4.5 4.5 11-1 5-10 5t-10-5Q4 15.5 9 11Z", "#B8A77F")
             + L("M9 11h12", "#6B5A3A", 1.6) + "".join(C(x, y, 1.1, ZOL) for x, y in [(22, 27), (25, 28), (24, 25.5), (27, 26.5)])
             + L("M15 9V4", ZELEN, 1.4) + P("M15 5q-3-2-4 0 2 2 4 0Z", ZELEN) + P("M15 4q3-2 4 0-2 2-4 0Z", ZELEN),
 "lar": R(5, 14, 22, 14, DER) + L("M5 18.5h22M5 23h22", DER3, .9) + R(4, 9.5, 24, 4.5, DER2) + R(14.5, 15, 3, 4, ZAL),
 "horokh": P("M4 20q12-14 24-8-10 12-24 8Z", ZELEN2) + "".join(C(x, y, 2.1, "#B5CC7A") for x, y in [(10.5, 17.5), (15.5, 15.6), (20.5, 14)])
           + L("M28 12q2-3 0-6", ZELEN, 1.3) + E(9, 26, 2.6, 1.7, "#7A4A2E") + E(14.5, 27, 2.6, 1.7, "#8E5A3A"),
 "ripa": P("M16 29q-8-6-7.5-12.5T16 10t7.5 6.5T16 29Z", "#EDE3D6") + P("M8.6 15.5Q9.5 10 16 10t7.4 5.5Q16 18 8.6 15.5Z", "#8E5B8C")
         + P("M16 10q-4-7-8-5 2 4 8 5Z", ZELEN) + P("M16 10q3-8 8-6-2 5-8 6Z", ZELEN) + L("M16 10V4", ZELEN, 1.2),
 "myska": P("M4 15h24q-1 9-12 9T4 15Z", SIRYI) + R(3, 13.6, 26, 2.2, "#5E6266", 1) + L("M8 18.5q8 3 16 0", "#A3A7A9", .8),
 "hlechyk": P("M12 8h8l-1 4q5 3 4 9-1 6-7 6t-7-6q-1-6 4-9Z", GLYNA) + R(11.5, 6, 9, 2.4, "#7E4E36", 1)
            + L("M21.5 13q4.5 1 3 6.5-1 2.5-3 2.5", "#7E4E36", 1.6) + L("M11 18q5 2 10 0", "#C08A6A", .8),
 "dizhka": P("M7 12h18l-1.5 15h-15Z", "#A07A50") + L("M11 12.5l.6 14M16 12.5v14.5M21 12.5l-.6 14", "#7A5A3A", .7)
           + L("M6.5 15.5h19M7.6 23.5h16.8", ZAL, 1.1) + L("M2 7q14-5 28 0", DER3, 1.8) + L("M9 7.5v4.5M23 7.5v4.5", DER3, .8),
 "koryto": P("M3 14h26l-3 9q-10 3-20 0Z", DER) + P("M6 15h20l-2.4 6.5q-7.6 2-15.2 0Z", "#6FA3C0") + L("M3 14h26", DER3, 1),
 "koshyk": P("M5 13h22l-2.5 14h-17Z", SOLOMA) + L("M7 16.5h18M7.6 20h16.8M8.2 23.5h15.6", "#9C7A30", .8)
           + L("M11 13l1 14M16 13v14M21 13l-1 14", "#9C7A30", .7) + L("M8 13q8-10 16 0", "#9C7A30", 1.4),
 "lava": R(3, 15, 26, 3.2, DER2) + L("M6 18v8M26 18v8", DER3, 2) + R(5, 6, 22, 2.4, DER) + L("M8 8.4v3M24 8.4v3", DER3, 1)
         + E(12, 4.6, 2.4, 1.6, "#E2D2A8") + E(18, 4.6, 2.4, 1.6, "#E2D2A8"),
 "kazan": P("M5 12h22q1 12-11 14T5 12Z", "#5C5A55") + E(16, 12, 11, 2.4, "#77736B") + L("M6 11q10-11 20 0", "#3A3835", 1.2)
          + L("M9 17q7 3 14 0", "#8A867E", .8),
 "kadka": P("M8 9h16l-2 19H10Z", "#A07A50") + L("M12 9.5l.8 18M16 9.5v18.5M20 9.5l-.8 18", "#7A5A3A", .7)
          + L("M8.4 13h15.2M9.6 24h12.8", DER3, 1.6) + E(16, 9, 8, 2.4, "#E8E2C8") + L("M12 8.5l2 1M17 8l2.5 1.2", ZELEN, .9),
 "tsybulia": L("M16 2v27", SOLOMA, 1.6) + C(12.3, 10, 3.6, "#C98B4A") + C(19.7, 13, 3.6, "#C98B4A") + C(12.3, 17.5, 3.6, "#EDE6D6")
             + C(19.7, 21, 3.6, "#C98B4A") + C(13, 25.5, 3.4, "#EDE6D6")
             + L("M12.3 6.4v-2M19.7 9.4v-2M12.3 13.9v-1.5M19.7 17.4v-1.5M13 22.1v-1.5", "#8E5A2E", .9),
 "solonyna": P("M8 11h16l-2 17H10Z", "#A07A50") + L("M12 11.5l.8 16M16 11.5v16.5M20 11.5l-.8 16", "#7A5A3A", .7)
             + L("M8.4 15h15.2M9.6 24.5h12.8", DER3, 1.6) + E(16, 11, 8, 2.2, "#F2F0EA")
             + P("M11 10q2-6 7-5.5 4 1 3 5.5Z", "#A9473A") + L("M13 8q3-1.5 6 0", "#EFE6CC", 1),
 "miaso": L("M2 5h28", DER, 2.2) + P("M6.5 5q-2 8 1 18l3.2-1q-2-9-.4-17Z", "#8E3E33") + P("M13.5 5q-1 9 1 21l3.2-1q-2-10-1-20Z", "#9A4636")
          + P("M20.5 5q-2 7 1 15l3.2-1q-2-7-1-14Z", "#8E3E33") + L("M8 9q0 5 .8 9M15 9q0 6 1 12M22 9q-.3 4 .6 8", "#EFE6CC", .9),
 "lii": P("M9 13h14q2.5 4 1.2 8.5Q23 27 16 27t-8.2-5.5Q6.5 17 9 13Z", GLYNA) + E(16, 13, 7, 2.2, "#EFE6CC")
        + L("M16 11V7", "#3B2818", 1) + P("M16 2.5q3 3.5 0 5.5-3-2 0-5.5Z", "#E3B23C"),
 "syr": P("M5 14q0-4 11-4t11 4v6q0 4-11 4T5 20Z", "#C9A04A") + E(16, 14, 11, 4, "#E8C770")
        + L("M9 18.5q7 2 14 0", "#A88238", .7) + L("M12 13.5h.1M19 14.5h.1", "#C9A04A", 1.6),
 "ryba": P("M4 18q8-8 18 0-10 8-18 0Z", "#9DB0B5") + P("M22 18l6-5v10Z", "#7E9297") + P("M6 19q8 4 15-1-8 5-15 1Z", "#C9D3D5")
         + C(8.5, 16.8, .9, "#1b1b1b") + L("M13 2v9", "#D8CFB8", 1) + L("M12 14l1-3 1 3", "#7E9297", .8),
 "plody": L("M12 4v4", DER3, 1.2) + P("M12 8q-3 0-3 5-4 3-4 8 0 6 7 6t7-6q0-5-4-8 0-5-3-5Z", SOLOMA)
          + P("M12 8q3-3 5-1-2 2-5 1Z", ZELEN) + C(22, 21, 3.4, "#3E4A6B") + C(26.5, 25.5, 3.2, "#4A5778") + C(21, 27.5, 3, "#3E4A6B")
          + L("M21 20h.1M25.5 24.5h.1", "#9AA6C2", 1.4),
 "hryb": P("M5 16q0-10 11-10t11 10Z", "#9A6A3F") + P("M13 16h6l.8 10q-3.8 1.6-7.6 0Z", "#E7DCC6")
         + E(16, 16, 11, 1.6, "#C9B28E") + L("M10 10.5h.1M19 9h.1M22 12h.1", "#C9A27A", 1.8),
 "horikh": P("M16 28q-8-2-8-10 0-6 8-6t8 6q0 8-8 10Z", "#9B6A3A") + P("M8 14q2-9 8-9t8 9q-3-3-8-3t-8 3Z", ZELEN2)
           + L("M12 7l-1-3M20 7l1-3", ZELEN, 1.2) + L("M13 19q-1 4 1 7", "#B8875A", .9),
 "zholud": P("M10 14h12q0 12-6 14-6-2-6-14Z", "#B08A4E") + P("M7.5 15q0-8 8.5-8t8.5 8Z", "#6E5A3A")
           + L("M10 10.5l2 2.5M14 9l1.5 3.5M19 9l-1.5 3.5M22 10.5l-2 2.5", "#4E3F28", .8) + L("M16 7V3", DER3, 1.4),
 "med": P("M9 11h14q3 4 2 9-1 7-9 7t-9-7q-1-5 2-9Z", GLYNA) + R(8, 8.5, 16, 2.8, "#7E4E36", 1)
        + P("M11 11h7v4q0 2.5-1.6 2.5T14.8 15v-1.5q0 1.5-1.9 1.5T11 13Z", "#D9A23A")
        + E(24.5, 5, 2.4, 1.6, "#E3B23C") + L("M23.5 4v2M25.2 4v2", "#1b1b1b", .9) + E(23.8, 3.3, 1.4, .9, "#E9EEF0"),
 "pyvo": P("M11 6h10v3q5 5 3 13-1 6-8 6t-8-6Q6 14 11 9Z", GLYNA) + L("M24 12q5 2 1 8", GLYNA, 2.4)
         + P("M10.5 6.5q0-3 2.5-2.5 1.5-2 3.5-.5 2-1.5 3.5.5 2.5 0 1.5 3Z", "#EFE6CC") + L("M9.5 17q6.5 2 13 0", "#7E4E36", .9),
 "sino": P("M3 28q1-10 9-14 3-5 8-3 7 3 9 17Z", "#C9B062") + L("M8 23l3-3M13 18l2 3M18 15l1 4M22 19l2 3M14 25l2-2", "#9E8A44", 1)
         + L("M24 29 29 7", DER, 1.8) + L("M27 6l1.5-4M29 7l2.5-3.5M28 6.5l.5-4.5", ZAL, 1.1),
 "stizhok": P("M6 28q0-14 10-22 10 8 10 22Z", "#C9B062") + P("M10 13q6-6 12 0-6-3-12 0Z", "#9E8A44")
            + L("M16 6V1", DER, 1.8) + L("M7.5 21q8.5 3 17 0M9 16q7 2.5 14 0", "#8C7A3A", 1.1),
 "drova": "".join(C(x, y, 4, DER) for x, y in [(8, 23), (16, 23), (24, 23), (12, 15.5), (20, 15.5), (16, 8)])
          + "".join(C(x, y, 2.6, "#C9A878") for x, y in [(8, 23), (16, 23), (24, 23), (12, 15.5), (20, 15.5), (16, 8)])
          + "".join(L(f"M{x} {y}m-1 0a1 1 0 1 0 2 0 1 1 0 1 0-2 0", "#8B6B45", .7) for x, y in [(8, 23), (16, 23), (24, 23), (12, 15.5), (20, 15.5), (16, 8)]),
 "kizyak": E(10, 25, 6, 3, "#6E5A3A") + E(22, 25, 6, 3, "#5E4C31") + E(16, 19.5, 6, 3, "#6E5A3A")
           + P("M8 16q3-12 8-12t8 12q-4-4-8-4t-8 4Z", SOLOMA) + L("M12 9l1 3M16 6v5M20 9l-1 3", "#9E8A44", .9),
 "sil": P("M4 26h24q-2 4-12 4T4 26Z", GLYNA) + P("M5 26 16 9l11 17Z", "#F2F0EA") + L("M12 20l2-2M18 22l2-3M15 14l1.5-1.5", "#C9CDD0", 1)
        + P("m16 3 1.6 1.6L16 6.2l-1.6-1.6Z", "#F2F0EA") + P("m9.5 7 1.2 1.2L9.5 9.4 8.3 8.2Z", "#F2F0EA") + P("m22.5 7 1.2 1.2-1.2 1.2-1.2-1.2Z", "#F2F0EA"),
 # худоба (профіль, голова праворуч)
 "korova": L("M5 13q-3 2-2 7", "#5A3D25", 1.3) + L("M8 19v8M11 19v8M18 19v8M21 19v8", "#5A3D25", 2)
           + R(5, 11, 18, 9, "#8E5E3C", 3) + P("M9 11h6q1 4-2 7-4 1-4-3Z", "#EDE6D6") + P("M13 20q1.5 3 3 0Z", "#D9A49A")
           + P("M22.5 11l2-1.5", "#8E5E3C") + E(26, 13.5, 3.2, 3.8, "#8E5E3C") + E(26.6, 16.4, 2, 1.4, "#D9A49A")
           + L("M24.3 10.2q-.6-2.2-2.2-2.4M27.7 10.2q.6-2.2 2.2-2.4", "#E7DCC6", 1.4) + C(27, 12.6, .6, "#1b1b1b"),
 "vil": L("M4 12q-3 2-2 7", "#3B2818", 1.3) + L("M7 20v7M10 20v7M18 20v7M21 20v7", "#3B2818", 2.2)
        + R(4, 10, 19, 10.5, "#6E5038", 3) + E(26, 13.5, 3.2, 4, "#6E5038") + E(26.6, 16.6, 2, 1.4, "#B08A78")
        + L("M24.5 10.5q-2.5-4.5-6-3.5M27.5 10.5q2.5-4.5 4.5-3", "#E7DCC6", 1.6) + C(27, 12.6, .6, "#1b1b1b")
        + P("M20 10h3v-2h-3Z", DER2),
 "telia": L("M8 15q-2 1-2 5", "#7A4E2E", 1.1) + L("M10 21v6M13 21v6M17 21v6M20 21v6", "#7A4E2E", 1.8)
          + R(8, 14, 13, 7.5, "#B07A4E", 2.5) + E(23.5, 14.5, 2.6, 3.1, "#B07A4E") + C(24.2, 13.6, .5, "#1b1b1b")
          + L("M22 11.8l-1.4-1.4", "#B07A4E", 1.4),
 "vivtsia": L("M10 21v6M14 22v5M19 22v5M23 21v6", "#3A332C", 1.8)
            + P("M7 13q0-3 3-3 1-2 4-1 2-2 5 0 3-1 4 2 3 1 2 4 1 3-2 4-1 3-4 2-2 2-5 0-3 1-4-1-3 0-3-3-2-2 0-4Z", "#E6DFCF")
            + E(26.5, 12, 2.8, 2.1, "#3A332C", "25") + E(24.8, 10.2, 1.4, .7, "#3A332C", "-30"),
 "kurka": P("M7 18l-3.5-7 5.5 3.5", "#7A4A22") + P("M7 18q0-7 8-7l4-3q4 0 4 4v3q0 9-8 9-8 0-8-6Z", "#C98A3A")
          + L("M13 24v4M17 24v4M12 28h2M16 28h2", "#E3B23C", 1.3) + P("M19 8q0-3 2-3 0 2 2 2 0 2-2 2Z", "#C0453A")
          + P("M23 11l3 1-3 1.2Z", "#E3B23C") + C(21, 11, .7, "#1b1b1b") + L("M10 17q4 3 8 0", "#9A6224", .9),
 "huska": P("M4 19q2-6 10-6h6l2-6q1-3 4-2l2 2-4 1-1 6q2 9-8 11-9 0-11-6Z", "#E8E6E0")
          + P("M24 4.6l4 2.2-3.8.9Z", "#D9893A") + L("M13 25v3M17 25v3M12 28h2M16 28h2", "#D9893A", 1.3)
          + C(24.5, 5.6, .6, "#1b1b1b") + L("M8 19q5 3 10 0", "#B9B6AE", .9),
 "pes": L("M6 13Q3 10 4 6", "#A8875E", 1.8) + L("M8 20v7M11 20v7M19 20v7M22 20v7", "#7E6440", 2)
        + P("M6 13h14l2-4 3-1 3 3-1 3-3 1v6H7Z", "#A8875E") + P("M23 8l1-3 1.5 4Z", "#7E6440") + C(25, 10.2, .6, "#1b1b1b")
        + P("M27.6 12.5l1 .5-.8.8Z", "#1b1b1b"),
 "kit": L("M20 28q8 0 6-8", "#7E7A72", 2) + P("M12 28q-5 0-5-8t6-8h1q4 0 5 6l1 10Z", "#7E7A72")
        + P("M10 12 9 5.5l4 4h2l4-4-1 6.5q0 4-4 4t-4-4Z", "#7E7A72") + L("M9 21q2 1 4 0M10 24q2 1 4 0", "#5E5A54", 1)
        + C(12.2, 11, .7, "#C7A65A") + C(16, 11, .7, "#C7A65A"),
 # двір
 "khata": R(6, 16, 20, 12, "#D9D2C0") + P("M13 28v-7.5h5V28Z", DER) + R(20, 19, 3.5, 3, "#3A332C")
          + P("M2.5 17.5 16 4.5l13.5 13Z", SOLOMA) + L("M7 14l3-4M13 15.5l4-9M19 15l3-5M24 16l2-2", "#9E8A44", .9)
          + L("M22 5v-3", "#9A958A", 1.2, ' stroke-dasharray="1 1"'),
 "povitka": P("M3 12 29 7v4L3 16Z", SOLOMA) + L("M6 15v13M26 12v16", DER, 2) + L("M3 28h26", ZEMLIA, 1.2)
            + P("M8 28q0-6 7-6t7 6Z", "#C9B062"),
 "zahoroda": L("M5 8v20M12 8v20M19 8v20M26 8v20", DER, 2) + L("M3 13q4 2 8 0t8 0 8 0M3 18q4 2 8 0t8 0 8 0M3 23q4 2 8 0t8 0 8 0", DER2, 1.6),
 "kurnyk": P("M3 26q2-12 13-12t13 12Z", "#7A6248") + P("M6 18Q8 10 16 9.5T26 18q-5-4-10-4T6 18Z", SOLOMA)
           + P("M13 26v-5h6v5Z", "#2e2a25") + L("M1 26.5h30", ZEMLIA, 1.4) + E(23, 24.5, 1.8, 1.3, "#C98A3A"),
 "yama": P("M2 11h28v4H2Z", ZEMLIA) + P("M7 15q-3 12 9 14 12-2 9-14Z", "#4E3B26") + P("M9 20q7 3 14 0-1 7-7 7t-7-7Z", ZOL)
         + R(5, 9, 22, 3.6, DER) + L("M12 9v3.6M20 9v3.6", DER3, .9),
 "smuhy": P("M3 27 9 6h4l-6 21Z", ZEMLIA) + P("M7 27l6-21h4l-6 21Z", ZOL) + P("M11 27l6-21h4l-6 21Z", "#7C9A5A")
          + P("M15 27l6-21h4l-6 21Z", ZEMLIA) + P("M19 27l6-21h4l-6 21Z", ZOL),
 "luh": P("M2 27q14-6 28 0v3H2Z", "#7C9A5A") + L("M6 26q0-6-2-9M6 26q1-6 4-8M15 25q0-7-2-10M15 25q1-6 4-9M24 26q0-5-2-8M24 26q1-5 3-7", "#5E7E42", 1.3)
        + C(9, 21, 1.2, "#E3B23C") + C(20, 20, 1.2, "#E2D8C3") + C(27, 22, 1.2, "#C98AB8"),
 "horod": P("M2 20h28v9H2Z", ZEMLIA) + L("M2 24.5h28", "#4E3B26", .8)
          + "".join(P(f"M{x} 20q-3-4 0-7 3 3 0 7Z", ZELEN) for x in (7, 16, 25)) + "".join(E(x, 20.5, 2, 1.4, "#8E5B8C") for x in (7, 16, 25))
          + "".join(L(f"M{x} 28v-3", ZELEN, 1.3) for x in (11, 20)),
 # речі
 "dynarii": C(16, 16, 11.5, "#C9CCCF") + C(16, 16, 8.5, "#B3B7BA") + P("M12.5 21q-1.5-6 3-8.5 4.5 1 3.5 4.5l-2 1 1 3Z", "#8E9296")
            + L("M16 4.8v1.6M16 25.6v1.6M4.8 16h1.6M25.6 16h1.6", "#8E9296", .9),
 "ralo": L("M4 25 18 17 28 4", DER, 2.4) + L("M18 17l-5-6M13 11l-2.5-2", DER2, 2) + P("m3 25.5 7-3.5-2.2 6.5Z", ZAL),
 "viz": P("M3 13h22l2-3h2v4H3Z", DER) + L("M3 15h24", DER3, 1) + L("M27 12 31 9", DER2, 1.6)
          + C(9, 21, 5.5, DER3) + C(9, 21, 3.6, DER2) + C(9, 21, 1.2, DER3)
          + C(21, 21, 5.5, DER3) + C(21, 21, 3.6, DER2) + C(21, 21, 1.2, DER3),
 "yarmo": P("M3 9q13-5.5 26 0v3q-13-5.5-26 0Z", DER) + L("M7.5 11.5q0 9.5 3 9.5t3-9.5M18.5 11.5q0 9.5 3 9.5t3-9.5", DER2, 1.8)
          + C(16, 8.5, 1.2, ZAL),
 "serp": P("M13 20q-8-8 0-14 10-5 14 5-6-5-11-1-4 4-1 10Z", ZAL2) + P("m13 20-6 7.5 2 1.4 6.2-7.4Z", DER),
 "sokyra": L("M8 29 18 6", DER, 2.6) + P("M15 9q6-4 11-3 2 7-3 11l-7.5-3.5Z", ZAL) + L("M25.8 6.5q1.6 5.5-2.6 9.8", ZAL2, 1.2),
 "zhorna": P("M5 22q0-3 11-3t11 3v4q0 3-11 3T5 26Z", "#8C8C88") + E(16, 22, 11, 2.8, "#A5A5A0")
           + P("M7 15q0-3 9-3t9 3v3q0 2-9 2t-9-2Z", "#9A9A95") + E(16, 15, 9, 2.4, "#B5B5B0") + C(16, 15, 1.4, "#5E5E5A")
           + L("M21 14l3-9", DER, 2),
 "verstat": L("M6 3v26M26 3v26", DER, 2.2) + R(4, 3.5, 24, 3, DER2) + L("M9 6.5v15M12 6.5v15M15 6.5v15M18 6.5v15M21 6.5v15M24 6.5v15", "#E2D8C3", .9)
            + R(8.5, 9, 15.5, 6, "#A8423A") + "".join(C(x, y, 1.6, GLYNA) for x, y in [(9, 23), (15, 23), (21, 23), (12, 25.5), (18, 25.5), (24, 25.5)]),
 "pryaslytsia": L("M16 3v26", DER2, 1.8) + P("M9 18q0-6 7-6t7 6Z", GLYNA) + L("M10.5 16.5h11", "#7E4E36", .8)
                + P("M16 3q-3 2 0 4 3-2 0-4Z", "#E2D8C3"),
 "skrynia": R(4, 13, 24, 14, DER) + P("M4 13q0-6 12-6t12 6Z", DER2) + L("M9 7.6V27M23 7.6V27", "#5E6266", 2)
            + R(14.5, 14.5, 3, 4, ZAL),
 "posah": R(6, 20, 20, 7, LON2, 1.5) + R(7, 14, 18, 6, CHERV, 1.5) + R(8, 8.5, 16, 5.5, "#E6DFCF", 1.5)
          + L("M16 8.5V27", ZOL, 1.4) + P("M16 8q-4-4-5 0Zm0 0q4-4 5 0Z", ZOL),
 "lozhka": E(10.5, 10.5, 6, 7.5, DER, "-45") + E(10.8, 10.2, 3.8, 5.2, DER2, "-45")
           + P("M14 14.5 27 27.5l-1.6 1.6L12.5 16Z", DER)
           + P("M19.5 21.5q1.6-1.2 3 .3-1.3 1.5-3 .2Zm3 .3 1.3-1-.1 2.2Z", DER3),
 "hrebin": P("M5 18q0-12 11-12t11 12Z", KIST) + R(4.5, 15.5, 23, 3, "#CDBF9E")
           + L("M7 18v7M10 18v7M13 18v7M16 18v7M19 18v7M22 18v7M25 18v7", KIST, 1.6)
           + L("M8 17h.1M16 17h.1M24 17h.1", "#7A6A55", 1.3) + L("M10 12q6-4 12 0", "#B8AE96", .8),
 "bort": P("M10 30V2h12v28Z", "#6E5A3A") + L("M12 4v24M20 4v24", "#55452C", .8) + E(16, 14, 2.6, 4.2, "#2e2416")
         + L("M14 21l2 2 2-2", ZOL, 1.3) + "".join(C(x, y, .9, "#E3B23C") for x, y in [(25, 9), (27, 12.5), (24.5, 6)]) + L("M4 30h24", ZEMLIA, 1.4),
 "visk": R(6, 11, 20, 13, "#E4C66A", 2) + L("M12 15l2 1.2v2.4l-2 1.2-2-1.2v-2.4ZM18 15l2 1.2v2.4l-2 1.2-2-1.2v-2.4ZM15 20l2 1.2", "#B8973C", 1),
 "vovna": P("M5 18h22l-3 10H8Z", DER2) + L("M8 21h16M9 24.5h14", "#8B6B45", .9)
          + P("M5 18q-2-5 3-6 1-4 6-3 3-3 6 0 5-1 6 3 4 2 1 6Z", "#EEE8DA") + L("M10 14q2-1 3 0M17 12q2-1 3 0", "#C9C1AE", .9),
 "plata": P("M4 16h24l-3 12H7Z", "#C9A878") + L("M6 20h20M7 24h18M10 16l1 12M16 16v12M22 16l-1 12", "#8B6B45", .8)
          + L("M5 16q11-14 22 0", DER, 1.8) + E(12, 14.5, 3, 3.8, "#EFE6D2") + E(17.5, 14, 3, 3.8, "#E8D2B0")
          + P("M20 15h6.5l-1 3.5H20Z", "#F2E7DC") + L("M21.5 15v3.5M24 15v3.5", "#D9A49A", .8),
 "zalizo": P("M6 21 10 12h14l-2 9Z", "#5E6266") + P("M6 21v4h16l2-4Z", "#4A4E52") + L("M12 15h.1M17 17h.1M20 14h.1", "#9AA0A4", 1.6),
}

# темний контур навколо кожної плями кольору — як у фігури (атрибутами, бо CSS не завжди доходить у <use>)
# нові іконки (13.12.2026, сторінка під Гайну): торба, тріска, дощечка, шкіра, сагайдак, коса, баран, бичок, півень
I.update({
 "torba": L("M7 12Q16 -2 25 12", SHK2, 1.8) + P("M6 12h20l-1 14q0 2-2 2H9q-2 0-2-2Z", SHK)
          + P("M6 12h20v6q-10 4-20 0Z", "#6E4C2E") + C(16, 17.5, 1.3, ZAL2) + L("M9 25h14", SHK2, .8),
 "triska": P("M4 24 24 4l4 4L8 28Z", DER2) + L("M8 22l2 2M11 19l2 2M14 16l2 2M17 13l2 2M20 10l2 2M23 7l2 2", "#3B2818", 1.3),
 "doshchechka": R(6, 6, 20, 20, "#C9AE7E", 2) + L("M10 11v6M10 13l3-2M15 11l3 6M18 11l-3 6M22 11v6M22 11l-2 3 2 3", "#3B2818", 1.2)
                + L("M9 21h14", "#8B6B45", .8),
 "shkira": P("M6 9q10-4 20 0v14q-10-4-20 0Z", "#C49A6C") + E(6, 16, 2, 7, "#A87B4E") + E(26, 16, 2, 7, "#A87B4E")
           + L("M10 11h12M10 14h10M10 17h12M10 20h8", "#5A3D25", .9),
 "sahaidak": P("M10 8h8l1 20h-10Z", SHK) + L("M11 8 8 2M14 8V2M17 8l3-6", DER2, 1.2)
             + P("M6.5 1 8 3.5 9.5 1.6ZM12.8 1h2.4L14 3.4ZM18.6 1.6 20 3.5 21.4 1Z", "#C0453A") + L("M10 14h9M10 22h9", SHK2, .9),
 "kosa": L("M24 3 10 29", DER, 2.2) + P("M24 3q-12-2-20 6 10-3 19-3Z", ZAL2) + L("M15 18h5", DER, 1.6),
 "baran": L("M10 21v6M14 22v5M19 22v5M23 21v6", "#3A332C", 1.8)
          + P("M7 13q0-3 3-3 1-2 4-1 2-2 5 0 3-1 4 2 3 1 2 4 1 3-2 4-1 3-4 2-2 2-5 0-3 1-4-1-3 0-3-3-2-2 0-4Z", "#D9D0BC")
          + E(26.5, 12, 2.8, 2.1, "#3A332C", "25") + L("M24.5 10.5q-4-1.5-2.5-5 3-2 4.5 1 .5 2.5-1.8 2.6", "#B8A684", 1.9),
 "bychok": L("M8 15q-2 1-2 5", "#5A3D25", 1.1) + L("M10 21v6M13 21v6M17 21v6M20 21v6", "#5A3D25", 1.8)
           + R(8, 14, 13, 7.5, "#8E5E3C", 2.5) + E(23.5, 14.5, 2.6, 3.1, "#8E5E3C") + C(24.2, 13.6, .5, "#1b1b1b")
           + L("M22.6 11.6l-.8-2M25 11.6l.8-2", "#E7DCC6", 1.2),
 "piven": P("M7 18l-5-8 2-1 3 4-1-6 2 0 2 6", "#2F5E3A") + P("M7 18q0-7 8-7l4-3q4 0 4 4v3q0 9-8 9-8 0-8-6Z", "#B5562C")
          + L("M13 24v4M17 24v4M12 28h2M16 28h2", "#E3B23C", 1.3) + P("M18 8q0-4 2-4 0 2 1.5 1.5 0 2 1.5 2.5 0 2-2 2Z", "#C0453A")
          + P("M23 11l3 1-3 1.2Z", "#E3B23C") + C(21, 11, .7, "#1b1b1b") + P("M21 14q1 3 0 4-1.5-1-1-4Z", "#C0453A"),
})

OBVID = '<g stroke="#1b1b1b" stroke-width="1" stroke-linejoin="round" stroke-linecap="round">'

# що малювати блідим у порожньому слоті — річ, якої бракує
PRYVYD = {"holova": "shapka", "plechi": "plashch", "tilo": "sorochka", "ruky": "rukavytsia",
          "poyas": "poyas", "nohy": "shtany", "vzuttia": "postoly", "zbroia": "spys", "torba": "torba"}

# назва рядка → іконка (порядок важливий: вужче — раніше)
MATCH = [
 (r"миск", "myska"), (r"глеч|глек", "hlechyk"), (r"діжк|коромисл", "dizhka"), (r"корит", "koryto"),
 (r"кошик", "koshyk"), (r"лава|лежанк|полиц", "lava"), (r"кадк", "kadka"), (r"^казан", "kazan"),
 (r"при коморах", "skrynia"), (r"торб", "torba"), (r"тріск", "triska"), (r"дощеч|дошк", "doshchechka"), (r"шкір", "shkira"),
 (r"стріл|сагайдак", "sahaidak"), (r"\bкос[аи]\b", "kosa"), (r"баран", "baran"), (r"бич|бугай", "bychok"),
 (r"ярк", "vivtsia"), (r"півен|півн", "piven"),
 (r"кожух", "kozhukh"), (r"свят|вишит", "sorochka_sv"), (r"сорочк|тунік", "sorochka"), (r"штан", "shtany"), (r"онуч|обмот", "onuchi"),
 (r"ремін|пояс", "poyas"), (r"чобот|черевик", "choboty"), (r"постол", "postoly"), (r"рукавиц", "rukavytsia"),
 (r"шапк|каптур", "shapka"), (r"плащ", "plashch"), (r"фібул", "fibula"),
 (r"стартов", "starti"), (r"спис|дротик", "spys"), (r"щит", "shchyt"), (r"лук\b|стріл", "luk"),
 (r"ніж", "nizh"), (r"кресал", "kresalo"), (r"писал", "pysalo"), (r"сириц", "syrytsia"),
 (r"мішок", "mishok"), (r"верш", "versha"), (r"гачк|гачок", "hachok"), (r"петл", "petlia"), (r"жердин", "zherdyna"),
 (r"насінн", "nasinnia"), (r"пиво", "pyvo"), (r"горох|боб", "horokh"), (r"квашен", "kadka"), (r"ріп", "ripa"),
 (r"цибул|часник", "tsybulia"), (r"солонин", "solonyna"), (r"гриб", "hryb"), (r"риб", "ryba"), (r"м'яс", "miaso"),
 (r"лій|масло", "lii"), (r"сир", "syr"), (r"груш|терен", "plody"), (r"горіх", "horikh"),
 (r"жолуд", "zholud"), (r"мед", "med"), (r"стіж", "stizhok"), (r"сіно", "sino"), (r"дров", "drova"), (r"кізяк|солом", "kizyak"),
 (r"сіль", "sil"), (r"\bям", "yama"), (r"зерн|ячмін|жито|просо|пшени", "zerno"),
 (r"коров", "korova"), (r"віл|вол[иі]", "vil"), (r"молодняк|тел[яи]", "telia"), (r"вівц|ягн", "vivtsia"),
 (r"курник", "kurnyk"), (r"кур", "kurka"), (r"гус", "huska"), (r"собак|пес", "pes"), (r"кіт|кішк", "kit"),
 (r"хата", "khata"), (r"повітк|хлів", "povitka"), (r"загород", "zahoroda"), (r"ям", "yama"), (r"лар", "lar"),
 (r"смуг|нив", "smuhy"), (r"луг", "luh"), (r"город", "horod"),
 (r"срібл|денар", "dynarii"), (r"рало", "ralo"), (r"ярм", "yarmo"), (r"^віз\b", "viz"), (r"серп", "serp"), (r"сокир", "sokyra"),
 (r"жорн", "zhorna"), (r"верстат", "verstat"), (r"пряслиц|верет", "pryaslytsia"), (r"посаг", "posah"), (r"скрин", "skrynia"),
 (r"гребін", "hrebin"), (r"ложк", "lozhka"), (r"борт", "bort"), (r"віск", "visk"), (r"вовн", "vovna"), (r"залізо", "zalizo"),
 (r"плат|яйц", "plata"), (r"горщики|казан", "horshchyky"), (r"горщик|посуд", "horshchyk"),
]


def ikona(nazva):
    n = nazva.lower()
    for rx, i in MATCH:
        if re.search(rx, n):
            return i
    print(f"inventar: для «{nazva}» нема свого малюнка — взяв мішок; додай рядок у MATCH", file=sys.stderr)
    return "mishok"  # невідоме — мішок


def chyslo(s):
    s = str(s)
    m = re.search(r"\d+(?:[.,]\d+)?", s)
    if m:
        return float(m.group(0).replace(",", "."))
    for zn, v in (("½", .5), ("¼", .25), ("¾", .75), ("пів", .5)):
        if zn in s:
            return v
    return None


def nema(q):
    """кількість «нема», 0, −1 — речі вже нема (показати сірим)."""
    q = str(q).strip().lower()
    return q in ("нема", "0", "−1", "-1") or q.startswith("−") or q.startswith("нема")


def nema_vkinets(rows):
    """Рядки, яких уже нема («нема», 0, −1, ≈0,00), — у кінець сітки, решта в своєму порядку (рецензія 14.12.2026)."""
    def pusto(r):
        q = r[1] if len(r) > 1 else ""
        ch = chyslo(q)
        return nema(q) or (ch is not None and ch < 0.005)
    return sorted(rows, key=pusto)


def mitka(z):
    z = str(z)
    if "[?]" in z:
        return "q"
    if "МОДЕЛЬ" in z or "ПРИПУЩЕННЯ" in z:
        return "m"
    return ""


def koroto(q):
    """«≈8,82 міра» → «≈8,8 міра»; задовге — урізати."""
    q = re.sub(r"(\d+),(\d)\d+", r"\1,\2", str(q))
    return q if len(q) <= 28 else q[:26].rstrip() + "…"


# ---------------------------------------------------------------- епоха: що мав би мати чоловік-господар (порожні слоти)
# [МОДЕЛЬ за rechi-odyag-zbroya.md, 13.12.2026]. Для іншої епохи — інший запис (краще винести в state/epokha.json).
EPOKHA_IV = {
    "nazva": "грейтунги, черняхівське село, IV ст.",
    "sloty": [  # id, підпис, бік, regex по назвах ansila.odyah + znaryaddya, що мав би мати (якщо слот порожній)
        ("holova", "Голова", "l", r"шапк|каптур|шолом", "Шапки нема. Вовняна чи хутряна шапка — звичайна річ на зиму; прямих знахідок нема [МОДЕЛЬ]."),
        ("plechi", "Плечі", "l", r"плащ|фібул", "Плаща й фібули нема. Плащ (гот. hakuls), сколотий фібулою на правому плечі, мав би бути в господаря [МОДЕЛЬ за аналогією]."),
        ("tilo", "Тіло", "l", r"кожух|сорочк|тунік|свит", "Вовняна туніка (гот. paida) поверх сорочки — норма; у нього лише сорочки."),
        ("ruky", "Руки", "l", r"рукавиц", "Рукавиць нема."),
        ("torba", "Торба", "l", r"торб", "Торби нема. Торба з полотна чи шкіри через плече — для трісок, кресала, хліба в дорогу [МОДЕЛЬ]."),
        ("poyas", "Пояс", "r", r"ремін|пояс|ніж|кресал|гаман", "Пояс із пряжкою — основа чоловічого вбрання."),
        ("nohy", "Ноги", "r", r"штан|онуч|обмот", "Штанів нема."),
        ("vzuttia", "Взуття", "r", r"чобот|постол|черевик", "Взуття нема."),
        ("zbroia", "Зброя", "r", r"спис|щит|лук\b|меч|дротик|стріл", "Зброї нема. Звичайне для общинника — спис, щит, ніж, сокира [висока: Амміан 31.7.12; Радюш 2023]."),
    ],
}


# ---------------------------------------------------------------- фігура героя (шари вмикаються від того, що є в mayno.json)
# Вигляд героя: волосся й борода. Колір волосся Гайни в книзі не записано [?] — малюнок умовний (темно-русий).
VYHLIAD = {
    "ansila": {"imia": "Ансіла", "volossia": "#A6A196", "pasmo": "#7F7A70", "boroda": "#B8B3A8", "dovha": True, "zmorshky": True, "shram": False},
    "hayna": {"imia": "Гайна", "volossia": "#6B5038", "pasmo": "#4E3826", "boroda": "#6B5038", "dovha": False, "zmorshky": False, "shram": True},
}


def figura(odyah_imena, vik="", hto="ansila"):
    v = VYHLIAD.get(hto, VYHLIAD["ansila"])
    has = lambda rx: any(re.search(rx, n.lower()) for n in odyah_imena)
    kozh, plashch, shapka, spys = has(r"кожух"), has(r"плащ"), has(r"шапк"), has(r"спис")
    postoly, chob = has(r"постол"), has(r"чобот")
    ruk, luk, torba = has(r"рукавиц"), has(r"лук\b"), has(r"торб")
    p = []
    p.append('<ellipse cx="100" cy="384" rx="58" ry="7" fill="#000" opacity=".28"/>')
    if plashch:
        p.append('<path d="M68 120 Q100 108 132 120 L150 300 L50 300 Z" fill="#5B6B5A" stroke="#1b1b1b" stroke-width="1.5"/>')
    # лук — за лівим плечем героя (на малюнку праворуч), тятива знята — на кілку; на лови — у лівій руці
    if luk:
        p.append('<path d="M150 96Q176 209 152 322" stroke="#7A5A3A" stroke-width="4" fill="none" stroke-linecap="round"/>'
                 '<path d="M150 96L152 322" stroke="#E2D8C3" stroke-width=".9"/>')
    # волосся ззаду (довге — «capillati»)
    p.append(f'<path d="M79 76Q77 46 100 46Q123 46 121 76L125 120Q113 114 111 98L111 74Q100 66 89 74L89 98Q87 114 75 120Z" fill="{v["volossia"]}" stroke="#1b1b1b" stroke-width="1.2"/>')
    # ноги: штани з некрашеної вовни
    p.append('<path d="M77 226H99L97 362H80ZM101 226H123L120 362H103Z" fill="#B3AC9D" stroke="#1b1b1b" stroke-width="1.5"/>')
    # онучі з обмотками
    p.append('<path d="M79 300H98L97 362H80ZM102 300H121L120 362H103Z" fill="#7C7468" stroke="#1b1b1b" stroke-width="1.2"/>')
    p.append('<path d="M80 306l17 8M80 318l17 8M80 330l17 8M80 342l17 8M103 314l17-8M103 326l17-8M103 338l17-8M103 350l17-8" stroke="#3E3A33" stroke-width="1.6"/>')
    # взуття
    if postoly or not chob:
        p.append('<path d="M96 360Q100 368 98 376H78Q70 374 73 366Q75 360 81 360ZM104 360Q100 368 102 376H122Q130 374 127 366Q125 360 119 360Z" fill="#6E4C2E" stroke="#1b1b1b" stroke-width="1.5"/>')
        p.append('<path d="M82 362l4-10 4 10 4-10M106 362l4-10 4 10 4-10" stroke="#3B2818" stroke-width="1.3" fill="none"/>')
    else:
        p.append('<path d="M79 330H98V376H72Q70 366 79 362ZM102 330H121V362Q130 366 128 376H102Z" fill="#5A3D25" stroke="#1b1b1b" stroke-width="1.5"/>')
    # сорочка (льон)
    p.append('<path d="M68 122Q100 110 132 122L136 232H64Z" fill="#CFC6B0" stroke="#1b1b1b" stroke-width="1.5"/>')
    p.append('<path d="M68 124 52 200l10 5 16-54M132 124l16 76-10 5-16-54" fill="#CFC6B0" stroke="#1b1b1b" stroke-width="1.5"/>')
    if kozh:
        # кожух: овчина хутром усередину, шкіра назовні, хутро видно на краях
        p.append('<path d="M66 118Q100 106 134 118L143 294H57Z" fill="#94714B" stroke="#1b1b1b" stroke-width="1.6"/>')
        p.append('<path d="M66 120 49 198l14 6 15-55ZM134 120l17 78-14 6-15-55Z" fill="#94714B" stroke="#1b1b1b" stroke-width="1.6"/>')
        p.append('<path d="M100 120V292" stroke="#E2D8C3" stroke-width="5"/><path d="M58 290H142" stroke="#E2D8C3" stroke-width="6" stroke-linecap="round"/>')
        p.append('<path d="M49 198l14 6M151 198l-14 6" stroke="#E2D8C3" stroke-width="6" stroke-linecap="round"/>')
        p.append('<path d="M74 116Q100 128 126 116" stroke="#E2D8C3" stroke-width="8" fill="none" stroke-linecap="round"/>')
        p.append('<path d="M70 150q4 30 0 60M130 150q-4 30 0 60" stroke="#6E5236" stroke-width="1.2" fill="none"/>')
        p.append('<path d="M92 118 100 128 108 118" fill="#CFC6B0" stroke="#1b1b1b" stroke-width="1"/>')
    # пояс Фрітіли з овальною пряжкою; ніж у піхвах, гаманець
    p.append('<rect x="60" y="190" width="80" height="9" fill="#4A3626" stroke="#1b1b1b" stroke-width="1.2"/>')
    p.append('<ellipse cx="100" cy="194.5" rx="7" ry="6" fill="none" stroke="#9AA0A4" stroke-width="2.6"/><path d="M100 189v11" stroke="#9AA0A4" stroke-width="2"/>')
    p.append('<path d="M119 186h5v13h-5z" fill="#B59B74" stroke="#1b1b1b"/><path d="M118 199h7l-2 34h-3z" fill="#5A3D25" stroke="#1b1b1b"/>')
    p.append('<path d="M73 199q-2 16 7 18 8-2 6-18z" fill="#6E4C2E" stroke="#1b1b1b"/>')
    # торба: ремінь через ліве плече, торба на правому стегні
    if torba:
        p.append('<path d="M128 120L70 226" stroke="#4A3626" stroke-width="4.5" stroke-linecap="round"/>'
                 '<path d="M52 222h34l-2 30q0 4-4 4H58q-4 0-4-4Z" fill="#8A6240" stroke="#1b1b1b" stroke-width="1.4"/>'
                 '<path d="M52 222h34v10q-17 6-34 0Z" fill="#6E4C2E" stroke="#1b1b1b" stroke-width="1.2"/><circle cx="69" cy="231" r="2.2" fill="#B9BEC2" stroke="#1b1b1b"/>')
    # руки (кисті); права рука героя — ліворуч на малюнку; спис — під кистю
    if spys:
        p.append('<path d="M57 40V380" stroke="#7A5A3A" stroke-width="3.5"/><path d="M57 18l6 24h-12z" fill="#9AA0A4" stroke="#1b1b1b"/>')
    if ruk:
        p.append('<path d="M50 202q-3 17 8 18 11-1 8-18z" fill="#C7B79A" stroke="#1b1b1b" stroke-width="1.3"/><path d="M51 208q-6 0-5-6" stroke="#1b1b1b" fill="none"/>')
    else:
        p.append('<circle cx="57" cy="209" r="7" fill="#C8A585" stroke="#1b1b1b" stroke-width="1.3"/>')
        if v["shram"]:  # рубець на правій долоні (жовт. 367)
            p.append('<path d="M52.5 206.5l8.5 5" stroke="#8A3B2E" stroke-width="1.6" stroke-linecap="round"/>')
    p.append('<circle cx="143" cy="209" r="7" fill="#C8A585" stroke="#1b1b1b" stroke-width="1.3"/>')
    if plashch:
        p.append('<circle cx="76" cy="124" r="6" fill="none" stroke="#C7A65A" stroke-width="2.6"/>')
    if v["dovha"]:
        p.append(f'<path d="M83 100q-2 10-5 16M117 100q2 10 5 16M86 96q-1 10-4 18" stroke="{v["pasmo"]}" stroke-width="1.1" fill="none"/>')
    # шия, обличчя, борода
    p.append('<rect x="92" y="98" width="16" height="18" fill="#C8A585" stroke="#1b1b1b" stroke-width="1.2"/>')
    p.append('<ellipse cx="100" cy="78" rx="19" ry="23" fill="#C8A585" stroke="#1b1b1b" stroke-width="1.4"/>')
    p.append(f'<path d="M81 74Q83 52 100 52Q117 52 119 74Q111 61 100 62Q89 61 81 74Z" fill="{v["volossia"]}" stroke="#1b1b1b" stroke-width="1.2"/><path d="M100 53v8M92 55q-5 5-7 13M108 55q5 5 7 13" stroke="{v["pasmo"]}" stroke-width="1.1" fill="none"/>')
    if v["dovha"]:
        p.append(f'<path d="M83 84Q85 113 100 118Q115 113 117 84Q109 95 100 95Q91 95 83 84Z" fill="{v["boroda"]}" stroke="#1b1b1b" stroke-width="1.2"/>')
        p.append('<path d="M91 89Q100 85 109 89" stroke="#8F8A80" stroke-width="3" fill="none" stroke-linecap="round"/>')
    else:  # коротка борода
        p.append(f'<path d="M83 82Q85 101 100 104Q115 101 117 82Q109 93 100 93Q91 93 83 82Z" fill="{v["boroda"]}" stroke="#1b1b1b" stroke-width="1.2"/>')
        p.append(f'<path d="M92 88Q100 85 108 88" stroke="{v["pasmo"]}" stroke-width="2.6" fill="none" stroke-linecap="round"/>')
    p.append('<circle cx="92" cy="77" r="1.7" fill="#2a2420"/><circle cx="108" cy="77" r="1.7" fill="#2a2420"/>')
    p.append('<path d="M100 79l-2 8h3M87 71q5-3 9-1M104 70q4-2 9 1" stroke="#2a2420" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
    if v["zmorshky"]:
        p.append('<path d="M86 81q3 2 6 1M114 81q-3 2-6 1" stroke="#2a2420" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
    if shapka:
        p.append('<path d="M80 64Q82 40 100 40Q118 40 120 64Z" fill="#6E6556" stroke="#1b1b1b" stroke-width="1.4"/><path d="M79 60h42v7H79z" fill="#D9CFBA" stroke="#1b1b1b"/>')
    return (f'<svg class="fig" viewBox="0 0 200 392" role="img" aria-label="{e(v["imia"])}{(", " + e(vik)) if vik else ""}">'
            '<defs><radialGradient id="aura" cx="50%" cy="45%" r="55%"><stop offset="0" stop-color="#C7A65A" stop-opacity=".16"/>'
            '<stop offset="1" stop-color="#C7A65A" stop-opacity="0"/></radialGradient></defs>'
            '<rect width="200" height="392" fill="url(#aura)"/>' + "".join(p) + "</svg>")


# ---------------------------------------------------------------- клітинки
MITSNIST = {}  # назва рядка речі → (текст міцності, середній бал, поріг); заповнює rechi_page з tools/rechi.py (14.12.2026)


def smuzhka(nazva):
    """Мала смужка міцності під річчю (0–10); червона — на порозі чи нижче."""
    t = MITSNIST.get(nazva)
    if not t or t[1] is None:
        return ""
    b, por = t[1], t[2]
    return (f'<span class="mb{" lo" if b <= por else ""}" title="міцність {ch(b)} з 10">'
            f'<span style="width:{max(4, min(100, round(b * 10)))}%"></span></span>')


def mitsnist_tekst(nazva):
    t = MITSNIST.get(nazva)
    return f"\n\n{t[0]}" if t else ""


def kl(nazva, q, z="", *zayve, mala=False, cls="", dod=None):
    """Одна клітинка інвентаря; торк показує примітку знизу. 4-те поле рядка — як носить (або доля речі)."""
    i = ikona(nazva)
    m = mitka(z)
    sire = " off" if nema(q) else ""
    if dod is None and zayve and zayve[0]:
        dod = ("Як носить", zayve[0])
    zz = str(z) + (f"\n\n{dod[0]}: {dod[1]}" if dod else "") + mitsnist_tekst(nazva)
    zn = {"q": '<i class="mk">?</i>', "m": '<i class="mk">≈</i>'}.get(m, "")
    return (f'<button class="kl{sire}{" mala" if mala else ""} {cls}" data-n="{e(nazva)}" data-q="{e(str(q))}" data-z="{e(zz)}" data-i="{i}">'
            f'<svg class="ik"><use href="#i-{i}"/></svg>{zn}'
            f'<span class="nz">{e(nazva)}</span><span class="qq">{e(koroto(q))}</span>{smuzhka(nazva)}</button>')


def slot(sid, pidpys, rechi, pidkazka):
    if not rechi:
        pr = PRYVYD.get(sid, "mishok")
        return (f'<button class="slot pust" data-n="{e(pidpys)}: нема" data-q="—" data-z="{e(pidkazka)}" data-i="{pr}">'
                f'<span class="sl">{e(pidpys)}</span><svg class="ik pryvyd"><use href="#i-{pr}"/></svg>'
                f'<span class="pusto">нема</span></button>')
    n, q, z = rechi[0][:3]
    dod = f'<i class="plus">+{len(rechi) - 1}</i>' if len(rechi) > 1 else ""
    vse = "\n\n".join(f"• {r[0]} — {r[1]}: {r[2]}" + (f"\n  Як носить: {r[3]}" if len(r) > 3 and r[3] else "")
                       + mitsnist_tekst(r[0]).replace("\n\n", "\n  ") for r in rechi)
    m = mitka(" ".join(c for r in rechi for c in [r[2]]))
    zn = {"q": '<i class="mk">?</i>', "m": '<i class="mk">≈</i>'}.get(m, "")
    return (f'<button class="slot" data-n="{e(pidpys)}" data-q="{e("; ".join(a for a, *_ in rechi))}" data-z="{e(vse)}" data-i="{ikona(n)}">'
            f'<span class="sl">{e(pidpys)}</span><svg class="ik"><use href="#i-{ikona(n)}"/></svg>{zn}{dod}'
            f'<span class="nz">{e(n)}</span>{smuzhka(n)}</button>')


def ch(x):
    """8.82 → «8,8», 42.0 → «42»."""
    t = f"{x:.1f}".replace(".", ",")
    return t[:-2] if t.endswith(",0") else t


def shkala(maie, treba, odyn, pidpys):
    if maie is None or not treba:
        return ""
    pct = max(0, min(100, maie / treba * 100))
    bida = " bida" if maie < treba else ""
    return (f'<div class="shk{bida}"><div class="shk-t"><b>{e(pidpys)}</b> {ch(maie)} з {ch(treba)} {e(odyn)}</div>'
            f'<div class="shk-b"><span style="width:{pct:.0f}%"></span></div></div>')


def potreba(z):
    """(число, на що) з примітки: «потреба зими ≈42 копиці» → (42, "на зиму"); «норма … ≈7,2 м³ на рік» → (7.2, "на рік")."""
    m = re.search(r"(потреба|норма)([^≈\d]{0,40})≈?\s*(\d+(?:[.,]\d+)?)(?!\s*душ)([^;\[]{0,30})", str(z))
    if not m:
        return None, ""
    na = "на рік" if "на рік" in m.group(4) else ("на зиму" if "зим" in m.group(2) else "")
    return float(m.group(3).replace(",", ".")), na


# ---------------------------------------------------------------- речі двору: на що поділити (Ден, 13.12.2026: «це не речі й срібло»)
KATEHORII = [
    ("Знаряддя праці", "чим орють, жнуть, мелють, тчуть, рубають — без них двір не годує себе",
     r"рало|ярм|серп|сокир|\bкос[аи]\b|жорн|верстат|пряслиц|борт|залізо|віз\b"),
    ("Хатнє начиння", "у чому варять, з чого їдять, у чому носять воду й де тримають", r"казан|горщик|скрин|кадк|ложк|миск|глеч|глек|діжк|корит|кошик|лава|лежанк|полиц"),
    ("Одяг і дрібне в хаті", "що лишилось після Ансіли: лежить у скрині або піде на латки", r"сорочк|онуч|чобот|рукавиц|мішок"),
    ("Кошти й обмінне", "чим платять: срібло, і те, що міняють на сіль, залізо, худобу", r"срібл|денар|віск|вовн|шкур"),
    ("Особисті речі родини", "що носять і бережуть жінки двору, посаг", r"фібул|гребін|посаг|намист"),
]


def koroto_dolia(z):
    s = str(z).lower()
    for rx, k in ((r"могил", "у могилі"), (r"^гайні", "Гайні"), (r"у двір", "у двір"), (r"суньї|коморах", "у Суньї"), (r"розбито", "розбито")):
        if re.search(rx, s):
            return k
    return "—"


def data_pory(d):
    """(рік, місяць) кінця останньої записаної пори (як у yadro.potochna_data)."""
    o = (d.get("znos") or {}).get("ostannia_pora") or ""
    r = re.search(r"«([^»]+)»\s*(\d{3,4})", o)
    if not r:
        return None
    pora, rik = r.group(1), int(r.group(2))
    return {"зима": (rik + 1, 2), "весна": (rik, 5), "літо": (rik, 8), "осінь": (rik, 11)}.get(pora, (rik, 9))


def vik_na_datu(imia, d):
    """Вік людини на кінець останньої записаної пори — правилом check.vik (рік додається в березні)."""
    dp = data_pory(d)
    if not dp:
        return ""
    import check
    p = next((p for p in check.DATA["lyudy"] if check.osnova(p["imya"]) == imia), None)
    if not p or (p.get("pom") and p["pom"] <= dp[0]):
        return ""
    rik = dp[0] if dp[1] >= 3 else dp[0] - 1
    return ("≈" if p.get("pryblyzno") else "") + str(check.vik(p, rik))


STAT = {  # stat → (знак, назва ряду, іконка)
    "корова": ("♀", "корови", "korova"), "телиця": ("♀", "телиці", "telia"), "віл": ("♂", "воли холощені", "vil"),
    "бичок": ("♂", "бички", "bychok"), "вівці": ("♀", "вівці-матки", "vivtsia"), "ярки": ("♀", "ярки", "vivtsia"),
    "баран": ("♂", "баран", "baran"), "баранчики": ("♂", "баранчики", "baran"), "кури": ("♀", "кури", "kurka"),
    "гуски": ("♀", "гуски", "huska"), "пес": ("♂", "пес", "pes"), "кіт": ("", "кіт", "kit"),
}


def hudoba_za_stattiu(d, yadro):
    """Худоба поштучно за статтю й віком — зі selo.stado (khudoba-vik.md §7)."""
    st = d.get("selo", {}).get("stado")
    if not st:
        return ""
    try:
        import stado as STADO
    except ImportError:
        return ""
    dt = data_pory(d) or (386, 2)
    stadii = (yadro or {}).get("stadii") or {}
    ryady = {}
    for opys, vyd, stat, nar, n, ob in STADO.odynytsi(st):
        v = STADO.vik(nar, *dt)
        sd = STADO.stadiia(stadii, vyd, stat, v) if stadii else None
        sg = STAT.get(stat, ("", stat, ikona(stat)))
        dod = []
        if ob.get("otely"): dod.append("телилась " + ", ".join(ob["otely"]))
        if ob.get("yalova"): dod.append("яловіла " + ", ".join(ob["yalova"]))
        if ob.get("pokryta") is True: dod.append("покрита — отел навесні")
        if ob.get("rol"): dod.append(ob["rol"])
        if ob.get("stan") and not ob.get("pokryta"): dod.append(ob["stan"])
        for _ in range(int(n)):
            ryady.setdefault(stat, []).append((sg, v, sd.get("nazva") if sd else "", "; ".join(dod), nar, ob))
    # півень серед курей, гусака нема
    kur = next((k for k in st.get("kohorty", []) if k.get("stat") == "кури"), None)
    o = [f'<h3>Худоба за статтю й віком <span class="age">на {e(d.get("na_datu", {}).get("selo", ""))}</span></h3>'
         '<p class="de">♀ — самиці, ♂ — самці; під картинкою — вік у веснах (+1 щоберезня). Торкни — звідки голова й що з нею.</p><div class="hud">']
    for stat in ("корова", "телиця", "віл", "бичок", "вівці", "ярки", "баран", "баранчики", "кури", "гуски", "пес", "кіт"):
        hol = ryady.get(stat, [])
        znak, nazva, ik = STAT[stat]
        kartky = []
        hol_s = sorted(hol, key=lambda h: -(h[1] or 0))
        # півень: голова його року (piven_nar, кидок 14.12.2026); без року — перша, вік «?»
        i_p = next((i for i, h in enumerate(hol_s) if str(h[4]) == str(kur.get("piven_nar"))), None) if stat == "кури" and kur else None
        if i_p is not None:
            hol_s.insert(0, hol_s.pop(i_p))
        for i_, (sg, v, sdn, dod, nar, ob) in enumerate(hol_s):
            ik_ = ik
            zn_ = znak
            pid = f"{v} р." if v is not None else "?"
            if stat == "кури" and kur and kur.get("piven") and i_ == 0:
                ik_, zn_, sdn = "piven", "♂", "півень — " + kur["piven"]
                if i_p is None:
                    pid, v = "?", None
            z = f"народився: {nar}; вік на кінець пори: {v if v is not None else '?'}" + (f"; стадія: {sdn}" if sdn else "") + (f"\n{dod}" if dod else "")
            kartky.append(f'<button class="hk" data-n="{e(nazva)} {zn_}" data-q="{e(pid)}" data-z="{e(z)}" data-i="{ik_}">'
                          f'<svg class="mi"><use href="#i-{ik_}"/></svg><i class="st">{zn_}</i><span>{e(pid)}</span></button>')
        if not kartky and stat not in ("баранчики",):
            continue
        if not kartky:
            kartky.append('<span class="nema">нема — 7 під ніж, жовт.–лист. 385</span>')
        nadp = f'{znak} {e(nazva)} <b>{len(hol)}</b>'
        if stat == "кури" and kur and kur.get("piven") and hol:
            nadp = f'♀ кури <b>{len(hol) - 1}</b> + ♂ півень <b>1</b>'
        if stat == "віл":
            vy = sum(1 for h in hol if (h[5].get("hrupa") == "воли"))
            nadp += f' <span class="age">у ярмі {vy}' + (f' · молодий холощений {len(hol) - vy}' if len(hol) > vy else "") + "</span>"
        o.append(f'<div class="hr2"><span class="hn">{nadp}</span><span class="hi">{"".join(kartky)}</span></div>')
    gus = next((k for k in st.get("kohorty", []) if k.get("stat") == "гуски"), None)
    if gus is not None and gus.get("husak") is False:
        o.append('<div class="hr2"><span class="hn">♂ гусак <b>0</b></span><span class="hi"><span class="nema">нема — гуски не несуть на виплід</span></span></div>')
    o.append("</div>")
    return "".join(o)


def lyudy_dvoru(s):
    """Люди двору — картки (до родового дерева)."""
    if not s.get("lyudy"):
        return ""
    o = ['<h3>Люди двору</h3><div class="lyudy">']
    for n, rol, z in s["lyudy"]:
        mertvyi = "†" in rol
        poza = rol.strip() in ("—", "")
        o.append(f'<button class="ld{" off" if mertvyi else ""}" data-n="{e(n)}" data-q="{e(rol)}" data-z="{e(z)}" data-i="">'
                 f'<span class="lit">{e(n[:1])}</span><span class="ln">{e(n)}</span><span class="lr">{e(rol if not poza else z)}</span></button>')
    o.append("</div>")
    return "".join(o)


# ---------------------------------------------------------------- сторінка
MISN = [""] + [kalendar.MIS[i] for i in range(1, 13)]


def derevo_html(d):
    """Родове дерево на дату останньої записаної пори (tools/rodovid_page.py)."""
    import rodovid_page
    dp = data_pory(d) or (386, 2)
    return rodovid_page.rodovid_html(dp[0], dp[1], f"кінець {MISN[dp[1]]} {dp[0]}")


LYST = ('<div id="lyst" class="lyst" hidden><div class="lyst-in"><button class="zakr" aria-label="Закрити">×</button>'
        '<svg class="ik big"><use href=""/></svg><h4></h4><p class="lq"></p><p class="lz"></p></div></div>')


def rechi_page(d, yadro=None, epokha=EPOKHA_IV, derevo_okremo=False):
    """derevo_okremo=True (книга): родове дерево — на своїй сторінці #rodovid, тут лише перехід до нього."""
    hid = d.get("geroi", "ansila")
    a = d.get(hid) or d.get("ansila", {})
    ans, s = d.get("ansila", {}), d.get("selo", {})
    nd = d.get("na_datu", {})
    imia = VYHLIAD.get(hid, VYHLIAD["ansila"])["imia"]
    MITSNIST.clear()
    if yadro and d.get("znos", {}).get("rechi"):
        import rechi as _RECHI
        MITSNIST.update(_RECHI.karta(yadro, d))
    o = []
    # --- герой зі слотами
    vsi = a.get("odyah", []) + a.get("znaryaddya", [])
    osobysti = [r for r in vsi if not nema(r[1])]
    zaniati = set()
    sl = {"l": [], "r": []}
    for sid, pidpys, bik, rx, pidk in epokha["sloty"]:
        tut = [r for r in osobysti if re.search(rx, r[0].lower()) and r[0] not in zaniati]
        tut.sort(key=lambda r: "[?]" in r[2])  # певне — наперед, «[?]» — після
        zaniati.update(r[0] for r in tut)
        sl[bik].append(slot(sid, pidpys, tut, pidk))
    vik = vik_na_datu(imia, d) or a.get("vik", "")  # вік — лише з check.py (lyudy.json), не з тексту в mayno
    o.append('<section class="geroi">')
    o.append(f'<div class="col">{"".join(sl["l"])}</div>')
    o.append(f'<div class="mid">{figura([r[0] for r in osobysti], vik, hid)}'
             f'<p class="hto"><b>{e(imia)}</b> <span>{e(vik)}</span></p></div>')
    o.append(f'<div class="col">{"".join(sl["r"])}</div></section>')
    if hid == "hayna":
        o.append('<p class="legend">Колір волосся й борода Гайни в книзі не записані — малюнок умовний. Рубець на правій долоні — з 367.</p>')
    if a.get("de"):
        o.append(f'<p class="tilo"><b>Де живе:</b> {e(a["de"])}</p>')
    if a.get("tilo"):
        o.append(f'<p class="tilo"><b>Тіло:</b> {e(a["tilo"])}</p>')
    if a.get("kharch"):
        o.append(f'<p class="tilo"><b>Їсть:</b> {e(a["kharch"])}</p>')
    # блок «Що при ньому і як носить» прибрано 14.12.2026 (Ден: «дублює картки речей») — «як носить» у картці самої речі
    # --- торба: що в ній
    if a.get("torba"):
        o.append('<h3>У торбі</h3><div class="sitka">' + "".join(kl(*r) for r in nema_vkinets(a["torba"])) + "</div>")
    # --- особисте, що не потрапило в слоти
    reshta = [r for r in vsi if r[0] not in zaniati]
    if reshta:
        o.append('<h3>Ще при собі</h3><div class="sitka">' + "".join(kl(*r) for r in nema_vkinets(reshta)) + "</div>")
    if a.get("vdoma"):
        o.append('<h3>Його снасті й речі вдома</h3><div class="sitka">' + "".join(kl(*r) for r in nema_vkinets(a["vdoma"])) + "</div>")
    # --- родове дерево (люди двору — у ньому); у книзі — окрема сторінка #rodovid (14.12.2026); без даних — старий список
    if derevo_okremo and (pathlib.Path(__file__).resolve().parent.parent / "state" / "rodovid.json").exists():
        o.append('<h3>Родове дерево</h3><p class="maplink"><a href="#rodovid">Родове дерево: рід Ансіли й люди двору — '
                 'імена, роки, від чого померли →</a></p>')
    else:
     try:
        o.append(derevo_html(d))
     except FileNotFoundError:
        o.append(lyudy_dvoru(s))
    # блок «Речі Ансіли — куди пішли» прибрано 14.12.2026 (Ден: «розділити, ніж і кістку підписувати як Ансілин»):
    # що Гайні — у Гайни з підписом «Ансілин», що у двір — у «Одяг і дрібне в хаті», що в могилі й кому — у картці Ансіли в дереві
    # --- комора (+ сіль із речей, як рахує рушій)
    kom = [r for r in s.get("komora", []) if not r[0].startswith("_")]
    kom0 = [r for r in s.get("komora", []) if r[0].startswith("_")]
    sil = [r for r in s.get("rechi", []) if r[0].strip().lower() == "сіль"]
    if kom or sil:
        o.append(f'<h3>Комора <span class="age">{e(nd.get("selo", ""))}</span></h3>')
        if kom0:
            o.append(f'<p class="de">{e(kom0[0][2])}</p>')
        shk = []
        for n, q, z, *_ in kom:
            tr, na = potreba(z)
            if tr and chyslo(q) is not None:
                odyn = re.sub(r"[≈\d.,\s]+", " ", str(q)).strip()
                shk.append(shkala(chyslo(q), tr, f"{odyn} {na}".strip(), n))
            m = re.search(r"(\d+)\s*душ\w*\s*×\s*(\d+(?:[.,]\d+)?)\s*міри на місяць", str(z))
            if m and chyslo(q) is not None:
                mis = chyslo(q) / (int(m.group(1)) * float(m.group(2).replace(",", ".")))
                shk.append(f'<div class="shk"><div class="shk-t"><b>{e(n)}</b> вистачить ≈на {mis:.0f} міс. ({m.group(1)} душі)</div>'
                           f'<div class="shk-b"><span style="width:{min(100, mis / 12 * 100):.0f}%"></span></div></div>')
        o.append("".join(shk))
        def nul(q):  # «≈0,00 копиця» — читачеві просто «нема»
            return "нема" if chyslo(q) is not None and chyslo(q) < 0.005 else q
        o.append('<div class="sitka">' + "".join(kl(r[0], nul(r[1]), *r[2:], cls="nul" if (chyslo(r[1]) or 0) < 0.05 else "") for r in nema_vkinets(kom + sil)) + "</div>")
    # --- худоба за статтю
    hs = hudoba_za_stattiu(d, yadro)
    if hs:
        o.append(hs)
    elif s.get("hudoba"):
        o.append('<h3>Худоба</h3><div class="sitka">' + "".join(kl(*r) for r in s["hudoba"]) + "</div>")
    # як змінювалось стадо — колишня таблиця з «Історії» (14.12.2026), тепер згорнута під самим стадом
    if hs and s.get("hudoba"):
        o.append('<details class="tabl"><summary>Як змінювалось стадо — що пішло, що прийшло</summary><ul class="ruh">'
                 + "".join(f'<li><b>{e(r[0])}</b> — {e(r[2])}</li>' for r in s["hudoba"]) + "</ul></details>")
    # двір Гайни за тином — увесь, картками (раніше худоба тут, а решта — таблицею в «Історії»; злито 14.12.2026)
    dh = d.get("dvir_hayny", {})
    bud_h = _budivli(d, "hayny")
    if dh.get("maino") or bud_h:
        o.append('<h4>Гайнин двір, за тином</h4>' + (f'<p class="de">{e(dh["de"])}</p>' if dh.get("de") else "")
                 + '<div class="sitka">' + "".join(kl(*r) for r in bud_h + nema_vkinets(dh.get("maino", []))) + "</div>")
    # --- двір: будівлі (одне місце — rozbudova.budivli) + яма громади + знос
    bud = _budivli(d)
    if bud:
        o.append(f'<h3>Двір</h3><p class="de">{e(s.get("de", ""))}</p><div class="sitka">' + "".join(kl(*r) for r in bud))
        ya = s.get("yama_hromady")
        if isinstance(ya, list) and ya and not isinstance(ya[0], list):
            o.append(kl(*ya[:3]))
        o.append("</div>")
    zn = d.get("znos")
    if zn and zn.get("hrupy"):
        NZ = {"dakh_stiny": "дах і стіни", "pich": "піч і долівка", "instrument": "інструмент", "odyah": "одяг і взуття", "posud": "посуд і кадки", "snasti": "снасті"}
        por = {}
        if yadro:
            por = {g["id"]: g.get("porih", 4) for g in yadro.get("znos", {}).get("hrupy", [])}
        o.append(f'<h4>Знос <span class="age">бали 0–10, риска — «треба лагодити»</span></h4><div class="znos">')
        for gid, b, z in zn["hrupy"]:
            bal = max(0, chyslo(b) or 0)
            p_ = por.get(gid, 4)
            bida = " bida" if bal <= p_ else ""
            o.append(f'<button class="zn{bida}" data-n="Знос: {e(NZ.get(gid, gid))}" data-q="{e(b)} з 10" data-z="{e(z)}" data-i="">'
                     f'<span class="zt">{e(NZ.get(gid, gid))}</span><span class="zb"><span style="width:{bal * 10:.0f}%"></span>'
                     f'<i style="left:{p_ * 10:.0f}%"></i></span><span class="zv">{bal:.1f}</span></button>')
        o.append("</div>")
    # --- план двору й що можна збудувати (дослідження, не рушій)
    try:
        from dvir_plan import dvir_plan_html
        o.append(dvir_plan_html(d))
    except Exception as ex:  # план — прикраса; книга не падає через нього
        print("dvir_plan:", ex)
    # --- земля: картки «Земля» прибрано 14.12.2026 (на слово читача) — усе про смуги, луки й город у розділі «Смуги, луки, город»
    # --- речі двору за призначенням (сіль — у коморі; «див. selo.komora» і те, що вже в коморі, — дублі)
    u_komori = {r[0].strip().lower() for r in kom}
    dubli = [r[0] for r in s.get("rechi", []) if str(r[1]).startswith("див.") or r[0].strip().lower() in u_komori]
    rechi = [r for r in s.get("rechi", []) if r[0].strip().lower() != "сіль" and r[0] not in dubli]
    vzhe = set()
    for nazva, pro, rx in KATEHORII:
        tut = [r for r in rechi if re.search(rx, r[0].lower()) and r[0] not in vzhe]
        vzhe.update(r[0] for r in tut)
        if not tut:
            continue
        o.append(f'<h3>{e(nazva)}</h3><p class="de">{e(pro)}</p>')
        sribla = next((r for r in tut if re.search(r"срібл|денар", r[0].lower())), None)
        if sribla:
            k = int(chyslo(sribla[1]) or 0)
            o.append(f'<button class="hr srib" data-n="{e(sribla[0])}" data-q="{e(sribla[1])}" data-z="{e(sribla[2])}" data-i="dynarii">'
                     f'<span class="hn">Срібло в батьковій скрині <b>{k}</b> денаріїв</span><span class="hi">'
                     + "".join('<svg class="mi"><use href="#i-dynarii"/></svg>' for _ in range(min(k, 20))) + "</span></button>")
        inshi = [r for r in tut if r is not sribla]
        if inshi:
            o.append('<div class="sitka">' + "".join(kl(*r) for r in nema_vkinets(inshi)) + "</div>")
    reshta = [r for r in rechi if r[0] not in vzhe]
    if reshta:
        o.append('<h3>Інше</h3><div class="sitka">' + "".join(kl(*r) for r in nema_vkinets(reshta)) + "</div>")
    if dubli:
        o.append(f'<p class="legend">Не показано окремо, бо вже є в коморі: {e(", ".join(dubli))}.</p>')
    o.append('<p class="legend">Міри: у книзі — як тоді міряли, тут поруч — у звичних. Уся таблиця — у «Міри» нижче. '
             'Це оцінки [МОДЕЛЬ], бо посудини й копиці тоді не мали однієї мірки.</p>')
    o.append('<p class="legend"><i class="mk">≈</i> оцінка [МОДЕЛЬ] · <i class="mk">?</i> невідомо · сіре — уже нема · '
             'торкни будь-що — звідки воно й що з ним. Числа міняються після кожного розділу.</p>')
    sprite = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
              + "".join(f'<symbol id="i-{k}" viewBox="0 0 32 32">{OBVID}{v}</g></symbol>' for k, v in I.items()) + "</svg>")
    return sprite + "".join(o) + LYST


CSS = r"""__ROD__
details.tabl{margin:.5rem 0 1rem}details.tabl summary{cursor:pointer;color:var(--notch);font-size:.92rem}
ul.ruh{font-size:.88rem;line-height:1.45;padding-left:1.1rem}ul.ruh li{margin:.3rem 0}
.geroi{display:grid;grid-template-columns:4.6rem 1fr 4.6rem;gap:.5rem;align-items:start;margin:1rem 0 .6rem}
.geroi .col{display:flex;flex-direction:column;gap:.5rem}
.geroi .mid{text-align:center}
svg.fig{width:100%;max-width:13rem;height:auto;display:block;margin:0 auto}
.hto{margin:.2rem 0 0;font-size:.95rem}.hto span{color:var(--notch);font-size:.85rem}
button.slot,button.kl,button.hr,button.zn{font:inherit;color:var(--soot);background:var(--daub-2);border:1px solid var(--rule);border-radius:8px;cursor:pointer;text-align:center;position:relative;padding:.3rem .2rem .35rem}
button.slot{display:flex;flex-direction:column;align-items:center;min-height:5.2rem;border-color:color-mix(in srgb,var(--notch) 55%,var(--rule))}
.slot .sl{font-size:.62rem;letter-spacing:.06em;text-transform:uppercase;color:var(--notch)}
.slot .ik{width:2.5rem;height:2.5rem;margin:.15rem 0}
.slot .nz{font-size:.68rem;line-height:1.15;color:var(--soot-2)}
.slot.pust{border-style:dashed;border-color:var(--rule);background:transparent;justify-content:center}
.slot.pust .pusto{color:var(--soot-2);opacity:.8;font-size:.7rem}
.plus{position:absolute;top:.15rem;right:.25rem;font-style:normal;font-size:.62rem;color:var(--notch)}
.mk{position:absolute;top:.15rem;left:.3rem;font-style:normal;font-size:.7rem;color:var(--soot-2)}
.legend .mk{position:static}
svg.ik,svg.mi{overflow:visible}
svg.pryvyd{filter:grayscale(1);opacity:.3}
button.off svg.ik{filter:grayscale(.85)}
p.tilo{font-size:.88rem;color:var(--soot-2);line-height:1.45;margin:.3rem 0}
p.tilo b{color:var(--soot)}
.sitka{display:grid;grid-template-columns:repeat(auto-fill,minmax(4.9rem,1fr));gap:.45rem;margin:.5rem 0 1.2rem}
button.kl{display:flex;flex-direction:column;align-items:center;min-height:6rem}
.kl .ik{width:2.6rem;height:2.6rem;margin:.2rem 0 .15rem}
.kl .nz{font-size:.7rem;line-height:1.15}
.mb{display:block;width:70%;height:4px;margin:.25rem auto 0;border-radius:2px;background:color-mix(in srgb,var(--notch) 25%,transparent);overflow:hidden}
.mb>span{display:block;height:100%;background:#6f8f4e}
.mb.lo>span{background:#b4442f}
.slot .mb{width:60%}
.kl .qq{font-size:.68rem;line-height:1.15;color:var(--notch);margin-top:.15rem;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
button.off{opacity:.42}button.off .nz{text-decoration:line-through}
.hud{display:flex;flex-direction:column;gap:.4rem;margin:.5rem 0 1.2rem}
button.hr{display:flex;flex-direction:column;align-items:flex-start;text-align:left;padding:.4rem .55rem}
.hr .hn{font-size:.8rem}.hr .hn b{color:var(--notch)}
.hr .hi{display:flex;flex-wrap:wrap;gap:.1rem;margin-top:.15rem}
svg.mi{width:1.75rem;height:1.75rem}
.srib svg.mi{width:1.25rem;height:1.25rem}
.bilsh{font-style:normal;font-size:.75rem;color:var(--soot-2);align-self:center}
.shk{margin:.35rem 0 .5rem;font-size:.8rem}.shk b{font-weight:600}
.shk-b{height:.45rem;background:var(--rule);border-radius:4px;overflow:hidden;margin-top:.2rem}
.shk-b span{display:block;height:100%;background:var(--notch)}
.shk.bida .shk-b span{background:#C4664F}
.znos{display:flex;flex-direction:column;gap:.35rem;margin:.4rem 0 1.2rem}
button.zn{display:grid;grid-template-columns:7.2rem 1fr 2rem;align-items:center;gap:.5rem;padding:.35rem .55rem;text-align:left}
.zn .zt{font-size:.78rem}.zn .zv{font-size:.78rem;color:var(--notch);text-align:right}
.zn .zb{position:relative;height:.45rem;background:var(--rule);border-radius:4px}
.zn .zb span{position:absolute;left:0;top:0;bottom:0;background:var(--river);border-radius:4px}
.zn .zb i{position:absolute;top:-.2rem;bottom:-.2rem;width:2px;background:var(--soot-2)}
.zn.bida .zb span{background:#C4664F}.zn.bida .zv{color:#C4664F}
p.de{font-size:.85rem;color:var(--soot-2);margin:.2rem 0}
.lyst{position:fixed;inset:0;background:rgba(0,0,0,.45);display:flex;align-items:flex-end;z-index:9}
.lyst[hidden]{display:none}
.lyst-in{position:relative;width:100%;max-width:36rem;margin:0 auto;background:var(--daub-2);border-top:2px solid var(--notch);border-radius:14px 14px 0 0;padding:1rem 1.1rem calc(1.2rem + env(safe-area-inset-bottom));max-height:70vh;overflow:auto}
.lyst-in .big{width:3.6rem;height:3.6rem;float:left;margin:0 .8rem .3rem 0}
.lyst-in h4{margin:.2rem 0;color:var(--notch);font-size:1.05rem}
.lyst-in .lq{margin:.1rem 0 .5rem;font-weight:600}
.lyst-in .lz{clear:both;font-size:.9rem;color:var(--soot-2);white-space:pre-line;line-height:1.5}
.nos{display:flex;flex-direction:column;gap:.3rem;margin:.4rem 0 1.2rem}
button.ns{font:inherit;color:var(--soot);background:var(--daub-2);border:1px solid var(--rule);border-radius:8px;cursor:pointer;display:flex;align-items:center;gap:.55rem;text-align:left;padding:.3rem .55rem;font-size:.82rem;line-height:1.3}
button.ns b{color:var(--notch);font-weight:600}
.hr2{display:flex;flex-direction:column;gap:.2rem;background:var(--daub-2);border:1px solid var(--rule);border-radius:8px;padding:.4rem .55rem}
.hr2 .hn{font-size:.82rem}.hr2 .hn b{color:var(--notch)}
.hr2 .hi{display:flex;flex-wrap:wrap;gap:.3rem}
button.hk{font:inherit;color:var(--soot);background:transparent;border:1px solid var(--rule);border-radius:6px;cursor:pointer;position:relative;display:flex;flex-direction:column;align-items:center;padding:.15rem .25rem 0;min-width:2.6rem}
button.hk span{font-size:.62rem;color:var(--soot-2)}
.hk .st{position:absolute;top:0;right:.15rem;font-style:normal;font-size:.7rem;color:var(--notch)}
.hr2 .nema{font-size:.75rem;color:var(--soot-2);font-style:italic}
button.kl.nul{opacity:.55}
.lyudy{display:grid;grid-template-columns:repeat(auto-fill,minmax(9.5rem,1fr));gap:.45rem;margin:.5rem 0 1.2rem}
button.ld{font:inherit;color:var(--soot);background:var(--daub-2);border:1px solid var(--rule);border-radius:10px;cursor:pointer;display:grid;grid-template-columns:2.2rem 1fr;grid-template-rows:auto auto;column-gap:.5rem;text-align:left;padding:.45rem .5rem}
.ld .lit{grid-row:1/3;width:2.2rem;height:2.2rem;border-radius:50%;background:color-mix(in srgb,var(--notch) 30%,var(--daub));display:flex;align-items:center;justify-content:center;font-weight:600;color:var(--notch)}
.ld .ln{font-size:.85rem;font-weight:600}.ld .lr{font-size:.7rem;color:var(--soot-2);line-height:1.25}
ul.borhy{list-style:none;padding:0;margin:.4rem 0 1.2rem;font-size:.85rem}
ul.borhy li{padding:.35rem .55rem;border-left:3px solid var(--notch);background:var(--daub-2);margin-bottom:.3rem;border-radius:0 6px 6px 0}
ul.borhy li span{color:var(--soot-2);font-size:.78rem}
ul.borhy li.zkr{opacity:.5;border-left-color:var(--rule)}
.zakr{position:absolute;top:.4rem;right:.6rem;font-size:1.6rem;background:none;border:0;color:var(--soot-2);cursor:pointer}
"""
try:
    from rodovid_page import CSS as _ROD_CSS
except ImportError:
    _ROD_CSS = ""
CSS = CSS.replace("__ROD__", _ROD_CSS)
for _m in ("karty_hud", "selo_plan", "dvir_plan"):
    try:
        CSS += __import__(_m).CSS
    except ImportError:
        pass

JS = r"""
(function(){
  // #lyst шукаємо під час кліку: у книзі сторінку малює route() уже після завантаження
  document.addEventListener('click',ev=>{
    const l=document.getElementById('lyst'); if(!l) return;
    const b=ev.target.closest('[data-n]');
    if(b && !l.contains(b)){
      l.querySelector('h4').textContent=b.dataset.n;
      l.querySelector('.lq').textContent=b.dataset.q||'';
      l.querySelector('.lz').textContent=b.dataset.z||'';
      const u=l.querySelector('use'), i=b.dataset.i;
      u.setAttribute('href', i ? '#i-'+i : ''); const g=l.querySelector('.big'); g.style.display = i ? '' : 'none'; g.classList.toggle('pryvyd', b.classList.contains('pust'));
      l.hidden=false; return;
    }
    if(ev.target===l || ev.target.closest('.zakr')) l.hidden=true;
  });
  document.addEventListener('keydown',ev=>{ const l=document.getElementById('lyst'); if(l && ev.key==='Escape') l.hidden=true;
    const b=(ev.key==='Enter'||ev.key===' ') && ev.target.closest && ev.target.closest('[data-n][role="button"]');
    if(b && b.tagName!=='BUTTON'){ ev.preventDefault(); b.dispatchEvent(new MouseEvent('click',{bubbles:true})); } });
})();
"""

STOR = """<!doctype html>
<html lang="uk" data-theme="dark"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Ансіла — речі й двір (макет)</title>
<link href="https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap" rel="stylesheet">
<style>
:root{--daub:#1E2022;--daub-2:#26292B;--soot:#D6D1C4;--soot-2:#9A958A;--river:#8FB0A6;--notch:#C7A65A;--rule:#3A3D3F;color-scheme:dark}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--daub);color:var(--soot);font-family:"Literata",Georgia,serif;font-size:1.125rem;line-height:1.6}
.wrap{max-width:36rem;margin:0 auto;padding:1.5rem .8rem 5rem}
.head h2{font-size:1.55rem;font-weight:600;margin:.6rem 0 .3rem}.head .sub{color:var(--soot-2);font-style:italic;font-size:1rem;margin:0}
article h3{font-size:1rem;font-weight:600;color:var(--notch);margin:2rem 0 .4rem;border-bottom:1px solid var(--rule);padding-bottom:.25rem}
article h4{font-size:.95rem;color:var(--notch);margin:1rem 0 .3rem}
.age{color:var(--notch);font-size:.8rem;font-weight:400}
.legend{font-size:.8rem;color:var(--soot-2);margin-top:2rem}
.top{color:var(--river);font-size:.9rem;text-decoration:none}
__CSS__
</style></head><body><main class="wrap">
<a class="top" href="#">Зміст</a>
<header class="head"><h2>Ансіла: речі й двір</h2><p class="sub">__SUB__</p></header>
<article>__BODY__</article></main>
<script>__JS__</script></body></html>
"""


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    y = json.loads(pathlib.Path(sys.argv[3]).read_text(encoding="utf-8")) if len(sys.argv) > 3 else None
    nd = d.get("na_datu", {})
    sub = f"Що на ньому, що в торбі, у коморі й у дворі — на {nd.get('ansila', '')}"
    out = (STOR.replace("__CSS__", CSS).replace("__JS__", JS)
           .replace("__SUB__", e(sub)).replace("__BODY__", rechi_page(d, y)))
    pathlib.Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print(f"Сторінка: {sys.argv[2]}")


if __name__ == "__main__":
    main()
