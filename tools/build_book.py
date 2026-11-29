#!/usr/bin/env python3
"""Збирає всі розділи з chapters/ в одну сторінку docs/index.html для читання з телефона.

  python3 tools/build_book.py
"""
import html, json, pathlib, re, sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows (cp1251) не друкує →

ROOT = pathlib.Path(__file__).resolve().parent.parent
CH = ROOT / "chapters"
OUT = ROOT / "docs" / "index.html"


def roman(n):
    if n == 0:
        return "·"
    out = ""
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                 (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += s
            n -= v
    return out


def inline(t):
    t = html.escape(t, quote=False)
    t = t.replace("^*", '<sup class="nt">&#42;</sup>')  # позначка «див. Де це сьогодні»; &#42; — щоб курсив не склеював зірочки
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t


def md_to_html(md):
    """Мінімальний markdown: #, ##, *курсив*, **жирний**, абзаци, --- як розрив."""
    title, sub, parts, para, items = "", "", [], [], []

    def flush():
        if para:
            parts.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if items:
            parts.append('<ul class="notes">' + "".join("<li>" + inline(i) + "</li>" for i in items) + "</ul>")
            items.clear()

    for line in md.splitlines():
        s = line.strip()
        if s.startswith("# ") and not title:
            title = s[2:].strip()
        elif s.startswith("## "):
            flush()
            parts.append("<h3>" + inline(s[3:]) + "</h3>")
        elif s == "---":
            flush()
            parts.append('<hr>')
        elif s.startswith("- "):
            if para:
                parts.append("<p>" + inline(" ".join(para)) + "</p>")
                para.clear()
            items.append(s[2:])
        elif not s:
            flush()
        elif not sub and not parts and not para and s.startswith("*") and s.endswith("*"):
            sub = s.strip("*")
        elif s == "**Де це сьогодні**":
            flush()
            if parts and parts[-1] == "<hr>":
                parts[-1] = '<hr class="notes-hr">'
            parts.append('<h4 class="notes-h">Де це сьогодні <a href="#mapa">→ карта</a></h4>')
        else:
            if items:
                flush()
            para.append(s)
    flush()
    return title, sub, "\n".join(parts)


GEO = ROOT / "state" / "heohrafiya.json"


def svg_map(geo, lon0, lon1, lat0, lat1, W, ids=None, modern=True, title=""):
    """Проста еквідистантна проєкція: ріки, узбережжя, місця. ids — які місця підписувати (None = всі)."""
    import math
    k = W / ((lon1 - lon0) * math.cos(math.radians((lat0 + lat1) / 2)))
    H = (lat1 - lat0) * k
    cx = math.cos(math.radians((lat0 + lat1) / 2))
    def xy(lon, lat):
        return ((lon - lon0) * cx * k, (lat1 - lat) * k)
    def path(pts):
        return " ".join(("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}" for i, (x, y) in enumerate(xy(*p) for p in pts))
    o = [f'<svg viewBox="0 0 {W} {H:.0f}" class="map" role="img" aria-label="{html.escape(title)}">',
         f'<rect x="0" y="0" width="{W}" height="{H:.0f}" class="land"/>']
    sea = geo["uzberezhzhya"]
    poly = sea + [[lon1 + 5, lat0 - 5], [lon1 + 5, sea[0][1]]]
    o.append(f'<path d="{path(poly)} Z" class="sea"/>')
    o.append(f'<path d="{path(sea)}" class="coast"/>')
    for r in geo["riky"]:
        o.append(f'<path d="{path(r["tochky"])}" class="river"/>')
        mid = r["tochky"][len(r["tochky"]) // 2]
        x, y = xy(*mid)
        if 0 < x < W and 0 < y < H:
            o.append(f'<text x="{x+4:.0f}" y="{y-4:.0f}" class="rname">{html.escape(r["nazva"])}</text>')
    if modern:
        for m in geo["suchasni"]:
            x, y = xy(m["lon"], m["lat"])
            if 0 < x < W and 0 < y < H:
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" class="mod"/><text x="{x+4:.0f}" y="{y+10:.0f}" class="mname">{html.escape(m["nazva"])}</text>')
    for p in geo["mistsya"]:
        if ids is not None and p["id"] not in ids:
            continue
        x, y = xy(p["lon"], p["lat"])
        if not (0 < x < W and 0 < y < H):
            continue
        cls = "sim" if p["typ"] == "sim" else "ist"
        mark = "≈ " if p["dovir"] == "ПРИПУЩЕННЯ" else ""
        if cls == "sim":
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" class="psim"/>')
        else:
            o.append(f'<rect x="{x-4:.1f}" y="{y-4:.1f}" width="8" height="8" transform="rotate(45 {x:.1f} {y:.1f})" class="pist"/>')
        pos = p.get("pos", "r")
        tx, ty, anc = {"l": (x - 7, y - 6, "end"), "b": (x, y + 17, "middle"), "t": (x, y - 10, "middle")}.get(pos, (x + 7, y - 6, "start"))
        o.append(f'<text x="{tx:.0f}" y="{ty:.0f}" text-anchor="{anc}" class="{cls}n">{mark}{html.escape(p.get("kor", p["nazva"]))}</text>')
    km = 10 if (lon1 - lon0) < 1 else (50 if (lon1 - lon0) < 6 else 200)
    dx = km / (111.32 * cx) * cx * k
    o.append(f'<g class="scale"><path d="M12,22 h{dx:.1f}"/><text x="12" y="16">{km} км</text></g>')
    o.append("</svg>")
    return "".join(o)


def map_page():
    if not GEO.exists():
        return ""
    geo = json.loads(GEO.read_text(encoding="utf-8"))
    near = {"kinetspil", "kammist", "synbrid", "boleslav"}
    big = svg_map(geo, 27.6, 31.95, 46.45, 48.75, 420, ids={p["id"] for p in geo["mistsya"]} - near,
                  title="Побужжя й Подністров'я")
    home = svg_map(geo, 30.55, 31.2, 47.85, 48.30, 420, ids=near | {"selo"}, title="Околиці села")
    over = svg_map(geo, 23.6, 32.0, 43.5, 48.9, 420, modern=False,
                   ids={"selo", "dvir", "tira", "olviya", "noviodun", "dafne", "sukidava", "olt", "atanarih"},
                   title="Шлях до Дунаю")
    rows = "".join(
        f'<tr><td>{html.escape(p["nazva"])}</td><td>{html.escape(p["suchasne"])}</td><td>{html.escape(p["dovir"])}</td></tr>'
        for p in geo["mistsya"])
    return (f'<h3>Побужжя й Подністров\'я</h3>{big}'
            '<p class="legend"><span class="ls">●</span> місця симуляції · <span class="li">◆</span> історичні місця · '
            '<span class="lm">•</span> сучасні міста для орієнтиру · «≈» — розміщено нами, точного місця наука не знає</p>'
            f'<h3>Околиці села (гирло Синюхи)</h3>{home}'
            f'<h3>Шлях до Дунаю (360–362)</h3>{over}'
            f'<h3>Де це сьогодні</h3><table class="geo"><tr><th>У книзі</th><th>Сьогодні</th><th>Певність</th></tr>{rows}</table>')


def build():
    chapters = []
    def num(f):
        m = re.match(r"(\d+)", f.name)
        return (int(m.group(1)) if m else -1, f.name)

    for f in sorted(CH.glob("*.md"), key=num):
        m = re.match(r"(\d+)", f.name)
        if not m:
            continue
        n = int(m.group(1))
        title, sub, body = md_to_html(f.read_text(encoding="utf-8"))
        title = re.sub(r"^Розділ\s+\d+\.\s*", "", title)
        yr = re.search(r"\b(3\d\d|4\d\d|[5-9]\d\d|1\d\d\d|20\d\d)\b", sub)
        chapters.append({"n": n, "num": roman(n), "title": title, "sub": sub,
                         "year": (yr.group(1) if yr and n > 0 else ""), "body": body,
                         "words": len(re.sub(r"<[^>]+>", " ", body).split())})
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:  # LF і на Windows, щоб git не бачив змін
        f.write(TEMPLATE.replace("__DATA__", json.dumps(chapters, ensure_ascii=False))
                .replace("__MAP__", json.dumps(map_page(), ensure_ascii=False)))
    print(f"Книга зібрана: {len(chapters)} розділів → {OUT.relative_to(ROOT)}")


TEMPLATE = r"""<!doctype html>
<html lang="uk" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Ансіла</title>
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Ансіла">
<meta name="theme-color" content="#1E2022">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&family=Noto+Sans+Gothic&display=swap" rel="stylesheet">
<style>
:root{
  --daub:#D9D6CC;      /* глиняна обмазка, побілена */
  --daub-2:#CFCBBF;
  --soot:#26241F;      /* сажа з печі */
  --soot-2:#5B574D;
  --river:#3D5C56;     /* вода Бугу під кручею */
  --notch:#8E6F28;     /* свіжа насічка на дереві */
  --rule:#B8B3A5;
  color-scheme:light;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --daub:#1E2022;      /* сірий лощений посуд */
  --daub-2:#26292B;
  --soot:#D6D1C4;
  --soot-2:#9A958A;
  --river:#8FB0A6;
  --notch:#C7A65A;
  --rule:#3A3D3F;
  color-scheme:dark;
}}
:root[data-theme="dark"]{--daub:#1E2022;--daub-2:#26292B;--soot:#D6D1C4;--soot-2:#9A958A;--river:#8FB0A6;--notch:#C7A65A;--rule:#3A3D3F;color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--daub);color:var(--soot);
  font-family:"Literata",Georgia,serif;font-optical-sizing:auto;
  font-size:1.125rem;line-height:1.68}
.wrap{max-width:36rem;margin:0 auto;padding:2.5rem 1rem 5rem}
a{color:var(--river)}
a:focus-visible,button:focus-visible{outline:2px solid var(--notch);outline-offset:3px}

/* Обкладинка */
.mast{margin:1.5rem 0 3rem}
.goth{font-family:"Noto Sans Gothic",serif;font-size:clamp(2.6rem,13vw,4.2rem);
  line-height:1;color:var(--river);letter-spacing:.04em;margin:0}
.mast h1{font-size:1.05rem;font-weight:600;margin:.9rem 0 .2rem;letter-spacing:.01em}
.mast p{margin:0;color:var(--soot-2);font-size:.95rem;line-height:1.5}

/* Зміст */
.year{margin:2.2rem 0 .4rem;font-size:.9rem;color:var(--notch);font-weight:600;
  border-bottom:1px solid var(--rule);padding-bottom:.3rem}
.toc{list-style:none;margin:0;padding:0}
.toc a{display:grid;grid-template-columns:4.6rem 1fr;gap:.6rem;padding:.55rem 0;
  text-decoration:none;color:var(--soot);border-bottom:1px solid transparent}
.toc .n{color:var(--river);font-size:.88rem;letter-spacing:.06em;padding-top:.12rem}
.toc .t{line-height:1.35}
.toc .s{display:block;color:var(--soot-2);font-size:.85rem;margin-top:.1rem}
.toc a.last .t::after{content:" — тут зупинився";color:var(--notch);font-size:.8rem}

/* Розділ */
.head{margin:1rem 0 2.2rem}
.big{font-size:clamp(3rem,16vw,5rem);line-height:.9;color:var(--river);
  letter-spacing:.06em;font-weight:400;margin:0}
.head h2{font-size:1.55rem;line-height:1.25;font-weight:600;margin:.8rem 0 .4rem}
.head .sub{color:var(--soot-2);font-style:italic;font-size:1rem;margin:0}
article h3{font-size:1rem;font-weight:600;color:var(--notch);margin:2.4rem 0 .6rem}
article p{margin:0 0 1em;hyphens:auto;-webkit-hyphens:auto}
article p + p{text-indent:1.4em;margin-top:-.4em}
article h3 + p, article hr + p{text-indent:0}
hr{border:0;text-align:center;margin:2rem 0}
hr::before{content:"⁞  ⁞  ⁞";color:var(--notch)}

.nav{display:flex;justify-content:space-between;gap:1rem;margin-top:3.5rem;
  padding-top:1.2rem;border-top:1px solid var(--rule);font-size:.95rem}
.nav a{text-decoration:none;max-width:48%}
.nav .r{text-align:right;margin-left:auto}
.top{display:inline-block;margin-bottom:1rem;font-size:.9rem;text-decoration:none}
.empty{color:var(--soot-2)}
@media (prefers-reduced-motion:no-preference){
  .big{animation:carve .6s ease-out both}
  @keyframes carve{from{opacity:0;letter-spacing:.3em}to{opacity:1;letter-spacing:.06em}}
}
sup.nt{color:var(--notch);font-size:.75em;margin-left:1px}
hr.notes-hr{border:0;border-top:1px solid var(--rule);margin:2.4rem 0 1rem}
hr.notes-hr::before{content:none}
h4.notes-h{font-size:.95rem;color:var(--notch);margin:0 0 .4rem;font-weight:600}
h4.notes-h a{color:var(--river);font-weight:400;font-size:.85rem;text-decoration:none;margin-left:.4rem}
ul.notes{font-size:.9rem;color:var(--soot-2);padding-left:1.1rem;line-height:1.5}
ul.notes li{margin:.3rem 0}
.maplink{margin:1.4rem 0 0}
.maplink a{color:var(--notch);text-decoration:none;border-bottom:1px solid var(--rule)}
svg.map{width:100%;height:auto;display:block;margin:.6rem 0;border:1px solid var(--rule);border-radius:6px}
svg.map .land{fill:var(--daub-2)}
svg.map .coast{fill:none;stroke:var(--soot-2);stroke-width:1.2;stroke-dasharray:3 2}
svg.map .sea{fill:var(--river);opacity:.18}
svg.map .river{fill:none;stroke:var(--river);stroke-width:2;stroke-linecap:round;stroke-linejoin:round;opacity:.85}
svg.map text{font-family:inherit}
svg.map .rname{fill:var(--river);font-size:12px;font-style:italic}
svg.map .mod{fill:var(--soot-2)}
svg.map .mname{fill:var(--soot-2);font-size:11px}
svg.map .psim{fill:var(--notch);stroke:var(--daub);stroke-width:1.5}
svg.map .pist{fill:var(--river);stroke:var(--daub);stroke-width:1}
svg.map .simn{fill:var(--soot);font-size:13px;font-weight:600;paint-order:stroke;stroke:var(--daub-2);stroke-width:3px}
svg.map .istn{fill:var(--river);font-size:12px;font-weight:600;paint-order:stroke;stroke:var(--daub-2);stroke-width:3px}
svg.map .scale path{stroke:var(--soot);stroke-width:2}
svg.map .scale text{fill:var(--soot-2);font-size:10px}
.legend{font-size:.85rem;color:var(--soot-2)}
.legend .ls{color:var(--notch)} .legend .li{color:var(--river)}
table.geo{width:100%;border-collapse:collapse;font-size:.85rem;margin:.6rem 0 2rem}
table.geo th,table.geo td{text-align:left;padding:.35rem .4rem;border-bottom:1px solid var(--rule);vertical-align:top}
table.geo th{color:var(--notch);font-weight:600}
.mapwrap{overflow-x:hidden}
</style>
</head>
<body>
<div class="wrap" id="app"></div>
<script>
const CH = __DATA__;
const MAP = __MAP__;
const app = document.getElementById("app");
const store = {
  get(){try{return localStorage.getItem("ansila-last")}catch(e){return null}},
  set(v){try{localStorage.setItem("ansila-last", v)}catch(e){}}
};

function toc(){
  const last = store.get();
  let h = `<header class="mast"><p class="goth" aria-label="Ансіла, готським письмом">𐌰𐌽𐍃𐌹𐌻𐌰</p>
    <h1>Ансіла і ті, хто після нього</h1>
    <p>Життя одного роду від гирла Синюхи, з 355 року. Так він уперше написав своє ім'я — знаками, яких його навчили в зимовому стані над Дунаєм.</p></header>`;
  if(!CH.length){ return app.innerHTML = h + `<p class="empty">Розділів ще нема. У Claude Code напиши /dali.</p>`; }
  let yr = null;
  if(MAP) h += `<p class="maplink"><a href="#mapa">Карта: де село, двір reiks, брід і Дунай →</a></p>`;
  CH.forEach(c=>{
    const y = c.year || "";
    if(y !== yr){ if(yr!==null) h += "</ol>"; h += `<div class="year">${y ? y + " рік" : "Передмова"}</div><ol class="toc">`; yr = y; }
    h += `<li><a href="#${c.n}" class="${String(c.n)===last?'last':''}"><span class="n">${c.n ? c.num : ""}</span>
      <span class="t">${c.title}<span class="s">${c.sub.split('.')[0]}</span></span></a></li>`;
  });
  h += "</ol>";
  app.innerHTML = h;
}

function chapter(n){
  const i = CH.findIndex(c=>c.n===n);
  if(i<0) return toc();
  const c = CH[i], p = CH[i-1], nx = CH[i+1];
  store.set(String(n));
  app.innerHTML = `<a class="top" href="#">Зміст</a>
    <header class="head">${c.n ? `<p class="big" aria-hidden="true">${c.num}</p>` : ""}
    <h2>${c.title}</h2><p class="sub">${c.sub}</p></header>
    <article>${c.body}</article>
    <nav class="nav">${p?`<a href="#${p.n}">‹ ${p.title}</a>`:"<span></span>"}
    ${nx?`<a class="r" href="#${nx.n}">${nx.title} ›</a>`:`<a class="r" href="#">Зміст</a>`}</nav>`;
  window.scrollTo(0,0);
}

function mapa(){
  app.innerHTML = `<a class="top" href="#">Зміст</a><header class="head"><h2>Карта</h2><p class="sub">Землі Ансіли, IV століття — із сучасними назвами</p></header><article class="mapwrap">${MAP}</article>`;
  window.scrollTo(0,0);
}

function route(){
  if(location.hash === "#mapa") return mapa();
  const n = parseInt(location.hash.slice(1),10);
  isNaN(n) ? toc() : chapter(n);
}
addEventListener("hashchange", route);
route();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
