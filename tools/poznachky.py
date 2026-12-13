"""Позначки без квадратних дужок (13.12.2026, прохання автора: «ці скобки бісять… везде… чимось замінити»).

У файлах (розділи, state/, журнал) позначки лишаються як є: [запис], [МОДЕЛЬ], [?], [ПРИПУЩЕННЯ], [журнал N],
[середня] тощо — так велить CLAUDE.md. Тут лише показ на сайті: перед вставкою в docs/index.html кожна
позначка в дужках стає тихим знаком без дужок, а повний текст відкривається натиском (у SVG і в атрибутах —
просто знак і пояснення текстом, бо там розмітки нема).

  [запис …]       ✓   є в книзі (з джерелом, якщо вказане)
  [МОДЕЛЬ …]      ≈   оцінка моделі
  [?…]            ?   невідомо
  [ПРИПУЩЕННЯ …]  ~   припущення
  [журнал …]      ⚄   кидок кубика / журнал
  [висока|середня|низька …]  ●●● / ●●○ / ●○○ — впевненість дослідження
  [агрономія] на початку рядка — тема, малою плашкою
  будь-що інше в дужках — тим самим текстом, дрібно й без дужок.
"""
import html as _h
import re

ZNAK = (
    (re.compile(r"^(запис|розд\.|архів)\b", re.I), "✓", "z", "є в книзі"),
    (re.compile(r"^модель\b", re.I), "≈", "m", "оцінка моделі"),
    (re.compile(r"^припущення\b", re.I), "~", "p", "припущення"),
    (re.compile(r"^журнал\b", re.I), "⚄", "k", "кидок кубика, записаний у журналі"),
    (re.compile(r"^\?"), "?", "n", "невідомо"),
    (re.compile(r"^(назва не записана|борг\b)", re.I), "?", "n", "невідомо"),
    (re.compile(r"^(?=\d)"), "✓", "z", "є в книзі"),
)


def _dzherelo(kl, rest):
    """Хвіст позначки людськими словами: «259» → «розд. 259»."""
    rest = rest.lstrip("/ ").strip()
    if not rest:
        return ""
    if kl in "zk" and re.fullmatch(r"[\d–\-—/, ]+", rest):
        return ("розд. " if kl == "z" else "журнал розд. ") + rest
    if kl == "k":
        return "журнал " + rest
    return rest
VPEVN = {"висока": "●●●", "середня": "●●○", "низька": "●○○"}
_BR = re.compile(r"\[([^\[\]\n<>]{1,160})\](?!\()")
_TEMA = re.compile(r"^[а-яіїєґʼ'’ -]{3,40}(?:, ?(?:МОДЕЛЬ|ПРИПУЩЕННЯ))?$", re.I)


def rozibraty(vn):
    """Вміст дужок → (знак, клас, пояснення)."""
    s = vn.strip()
    if s in ("…", "...", ""):
        return None
    for rx, zn, kl, poiasn in ZNAK:
        if rx.search(s):
            rest = rx.sub("", s, count=1).strip(" :,—–-").strip() if kl != "n" else ""
            if kl == "n":
                rest = re.sub(r"^\?|^назва не записана|^борг", "", s).strip(" :,—–-")
                if not s.startswith("?"):
                    rest = s
            rest = _dzherelo(kl, rest)
            if kl == "k":
                poiasn = "кидок кубика"
            return zn, kl, poiasn + (" — " + rest if rest else "")
    head = re.split(r"[,; ]", s)[0].lower()
    if head in VPEVN:
        rest = s[len(head):].strip(" ,;").replace("`", "")
        return VPEVN[head], "v", "впевненість: " + s.lower() if not rest else "впевненість: " + head + ", " + rest
    return s, "i", ""


def _span(vn, tema=False):
    r = rozibraty(vn)
    if r is None:
        return "[" + vn + "]"
    zn, kl, poiasn = r
    if kl == "i":
        if tema:
            t, _, dod = zn.partition(",")
            return f'<span class="tg">{t.strip()}</span>' + (_span(dod.strip()) if dod.strip() else "")
        return f'<span class="pz i">{zn}</span>'
    t = _h.escape(_h.unescape(poiasn), quote=True)
    if kl == "v":
        zn = "".join('<i class="on"></i>' if c == "●" else "<i></i>" for c in zn)
        return f'<span class="pz v" data-t="{t}" title="{t}" aria-label="{t}" role="button" tabindex="0">{zn}</span>'
    return f'<span class="pz {kl}" data-t="{t}" title="{t}" role="button" tabindex="0">{zn}</span>'


def _plain(vn):
    r = rozibraty(_h.unescape(vn))
    if r is None:
        return "[" + vn + "]"
    zn, kl, poiasn = r
    if kl == "i":
        return "(" + vn + ")" if False else vn
    if kl == "v":
        return zn
    dod = poiasn.split(" — ", 1)[1] if " — " in poiasn else ""
    return zn + (" " + _h.escape(dod, quote=False) if dod else "")


def _attr(tag):
    return re.sub(r'="([^"]*)"', lambda m: '="' + _BR.sub(lambda b: _plain(b.group(1)), m.group(1)) + '"', tag)


_TOK = re.compile(r"(<[^>]+>)")


def ochystyty(s):
    """HTML (рядок) → той самий HTML, де позначки в дужках замінені знаками."""
    if not s or "[" not in s:
        return s
    out, svg, start = [], 0, True
    for part in _TOK.split(s):
        if not part:
            continue
        if part.startswith("<"):
            low = part[:5].lower()
            if low.startswith("<svg"):
                svg += 1
            elif low.startswith("</svg"):
                svg = max(0, svg - 1)
            if re.match(r"</?(li|p|td|th|h\d|div|br)\b", part, re.I):
                start = True
            out.append(_attr(part) if "[" in part else part)
            continue
        if "[" in part:
            if svg:
                part = _BR.sub(lambda b: _plain(b.group(1)), part)
            else:
                def rep(m, part=part):
                    tema = start and not part[:m.start()].strip() and _TEMA.match(m.group(1).strip()) \
                        and not rozibraty(m.group(1))[1] in "zmpkn" and re.split(r"[,; ]", m.group(1))[0].lower() not in VPEVN
                    return _span(m.group(1), bool(tema))
                part = _BR.sub(rep, part)
        if part.strip():
            start = False
        out.append(part)
    return "".join(out)


CSS = r"""
.pz{font-size:.8em;vertical-align:.3em;line-height:1;margin:0 .1em;padding:0 .15em;border-radius:.3em;
  color:var(--soot-2);cursor:pointer;font-family:system-ui,-apple-system,sans-serif;white-space:nowrap;
  -webkit-tap-highlight-color:transparent}
.pz.z{color:#6E9A62}.pz.m{color:var(--notch)}.pz.p{color:#B0745A}.pz.k{color:var(--river)}
.pz.v{vertical-align:.12em;color:var(--notch);padding:.1em .2em}
.pz.v i{display:inline-block;width:.45em;height:.45em;border-radius:50%;border:1.5px solid var(--notch);margin:0 .07em;
  vertical-align:middle;box-sizing:border-box}
.pz.v i.on{background:var(--notch)}
.legend .pz{font-size:1em;vertical-align:0;margin:0 .05em}
.pz.i{cursor:default;font-style:italic;font-size:.8em;vertical-align:0}
.pz.vid::after{content:" " attr(data-t);font-size:.95em;color:var(--soot-2);white-space:normal;
  font-family:"Literata",Georgia,serif;font-style:italic;letter-spacing:0;vertical-align:0}
.pz.v.vid::after{font-size:1.15em}
.tg{font-family:system-ui,-apple-system,sans-serif;font-size:.68em;text-transform:uppercase;letter-spacing:.06em;
  color:var(--soot-2);border:1px solid var(--rule);border-radius:.6em;padding:.05em .5em;margin-right:.35em;
  vertical-align:.12em;white-space:nowrap}
"""

JS = r"""
(function(){
  function tog(el){ el.classList.toggle('vid'); }
  document.addEventListener('click',ev=>{
    const m=ev.target.closest(".pz[data-t]")); if(!m || m.closest('[data-n]')) return;
    ev.preventDefault(); tog(m);
  });
  document.addEventListener('keydown',ev=>{
    const m=ev.target.closest && ev.target.closest(".pz[data-t]"));
    if(m && (ev.key==='Enter'||ev.key===' ')){ ev.preventDefault(); tog(m); }
  });
})();
"""

LEGENDA = ('<span class="pz z">✓</span> є в книзі · <span class="pz m">≈</span> оцінка · '
           '<span class="pz n">?</span> невідомо · <span class="pz p">~</span> припущення · '
           '<span class="pz k">⚄</span> кидок кубика. Натисни на знак — побачиш, звідки.')
