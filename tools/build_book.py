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
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t


def md_to_html(md):
    """Мінімальний markdown: #, ##, *курсив*, **жирний**, абзаци, --- як розрив."""
    title, sub, parts, para = "", "", [], []

    def flush():
        if para:
            parts.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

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
        elif not s:
            flush()
        elif not sub and not parts and not para and s.startswith("*") and s.endswith("*"):
            sub = s.strip("*")
        else:
            para.append(s)
    flush()
    return title, sub, "\n".join(parts)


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
        f.write(TEMPLATE.replace("__DATA__", json.dumps(chapters, ensure_ascii=False)))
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
</style>
</head>
<body>
<div class="wrap" id="app"></div>
<script>
const CH = __DATA__;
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
  h += "";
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

function route(){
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
