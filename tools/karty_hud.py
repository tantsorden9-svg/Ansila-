"""Карти для сторінки «Двір і господарство» (13.12.2026, прохання Дена, п. 11; перероблено 29.12.2026: один стиль,
читається з телефона, тягнеться двома пальцями, є темна тема, певність кожної точки видно).

Карти за координатами: 1) околиці гирла Синюхи; 2) від села до Дністра; 3) шлях Ансіли 360–362; і умовний план двору reiks.
Координати — лише state/heohrafiya.json (місця, ріки, черняхівські пам'ятки «pamiatky»). Певність — одними знаками скрізь:
  суцільне червоне коло — місце з книги, прив'язане до сучасного села; пунктирне коло й «≈» — поставили ми;
  синій ромб — черняхівська пам'ятка (порожній — відоме лише село, біля якого вона); пунктир ріки — русло схематичне.
Русла з OpenStreetMap не «хитаємо від руки»: лінія стоїть там, де дані. Дерева й кургани — умовні знаки [МОДЕЛЬ].

Написи: розмір — у style="--s:N" (див. CSS); на екрані телефона не дрібніші ≈10 px. Два рівні: клас n1 — видно одразу,
n2 — після збільшення (JS вішає клас z1 на обгортку). Кольори — змінні CSS, щоб працювала темна тема.
"""
import html
import json
import math
import random
from pathlib import Path

KOR = Path(__file__).resolve().parent.parent
e = html.escape

PAP, PAP2 = "var(--kp)", "var(--kp2)"      # тло, світла земля
INK, INK2 = "var(--ki)", "var(--ki2)"      # чорнило
VODA, VODA2 = "var(--kv)", "var(--kv2)"    # русло, вода
LIS, LIS2 = "var(--kl)", "var(--kl2)"      # ліс
POLE = "var(--kpo)"                        # нива, солома
CHERV = "var(--kc)"                        # шлях, місця книги
ZOL = "var(--kz)"

DEFS = f"""<defs>
<pattern id="KHhv" width="10" height="6" patternUnits="userSpaceOnUse"><path d="M0 4 q2.5 -3 5 0 t5 0" fill="none" stroke="{VODA}" stroke-width=".6" opacity=".55"/></pattern>
<pattern id="KHbol" width="9" height="7" patternUnits="userSpaceOnUse"><path d="M1 5 h3 M5.5 2 h3" stroke="{VODA}" stroke-width=".7" opacity=".6"/><path d="M2.5 5 v-2 M7 2 v-1.6" stroke="{LIS}" stroke-width=".6"/></pattern>
<g id="KHder"><path d="M0 0 v-3" stroke="{INK2}" stroke-width=".8"/><circle cy="-5.2" r="2.9" fill="{LIS}" stroke="{INK}" stroke-width=".45"/></g>
<g id="KHder2"><path d="M0 0 v-2.4" stroke="{INK2}" stroke-width=".7"/><circle cy="-4.2" r="2.3" fill="{LIS2}" stroke="{INK}" stroke-width=".4"/></g>
<g id="KHtr"><path d="M-2.2 0 l.9 -3 M0 0 v-3.6 M2.2 0 l-.9 -3" stroke="{INK2}" stroke-width=".55" fill="none" opacity=".7"/></g>
<g id="KHkur"><path d="M-5 0 q5 -6 10 0 z" fill="{PAP2}" stroke="{INK}" stroke-width=".6"/><path d="M-2 -2.5 q2 -1.5 4 0" stroke="{INK2}" stroke-width=".4" fill="none"/></g>
<g id="KHhor"><path d="M-9 0 l9 -11 l9 11" fill="{PAP2}" stroke="{INK}" stroke-width=".8"/><path d="M0 -11 l-3 11 M-4 -5 l2 0" stroke="{INK2}" stroke-width=".5" fill="none"/></g>
<g id="KHhor2"><path d="M-6 0 l6 -7 l6 7" fill="{PAP2}" stroke="{INK}" stroke-width=".7"/><path d="M0 -7 l-2 7" stroke="{INK2}" stroke-width=".45" fill="none"/></g>
<g id="KHhata"><path d="M-3.6 0 v-3.4 l3.6 -3.2 l3.6 3.2 v3.4 z" fill="{PAP}" stroke="{INK}" stroke-width=".6"/><path d="M-4.3 -3 l4.3 -4 l4.3 4" fill="none" stroke="{ZOL}" stroke-width="1.1"/></g>
<g id="KHmohyl"><path d="M0 0 v-6 M-2.2 -4 h4.4" stroke="{INK}" stroke-width=".8"/></g>
<g id="KHkin"><path d="M-6 0 q1 -6 6 -6 q4 0 5 -3 l2 1 q-1 4 -3 5 v3 M-4 0 v-3 M3 0 v-3" fill="none" stroke="{INK}" stroke-width=".8"/></g>
</defs>"""


_SVITLA = "--kp:#F2EAD6;--kp2:#E4D5B1;--ki:#3F3327;--ki2:#66543C;--kv:#35707E;--kv2:#B5D0D3;--kl:#66794A;--kl2:#8E9A62;--kpo:#CDB06A;--kc:#98352A;--kz:#8F6A1E"
_TEMNA = "--kp:#24231F;--kp2:#3A3429;--ki:#EDE3CD;--ki2:#C0B193;--kv:#8FC3CC;--kv2:#2B4B54;--kl:#8FA36C;--kl2:#5F6F47;--kpo:#8B7544;--kc:#F39480;--kz:#DDB663"
CSS = ":root{" + _SVITLA + "}@media (prefers-color-scheme:dark){:root:not([data-theme=\"light\"]){" + _TEMNA + "}}:root[data-theme=\"dark\"]{" + _TEMNA + "}:root:root[data-karty=\"perg\"]{" + _SVITLA + "}" + """
.khk{margin:.8rem 0 1.6rem}
.kzh{margin:0 0 .4rem;line-height:1.35;text-indent:0}
.kzh b{display:block;font-size:1.05rem}.kzh span{font-size:.85rem;color:var(--soot-2)}
.kzw{position:relative;border:1px solid var(--rule);border-radius:8px;overflow:hidden;background:var(--kp)}
.kzw svg{width:100%;height:auto;display:block;touch-action:pan-x pan-y;-webkit-user-select:none;user-select:none}
.kzw svg text{font-family:"Literata",Georgia,serif;font-size:calc(var(--s,12)*1px*var(--f,1));fill:var(--ki);paint-order:stroke;stroke-linejoin:round}
.kzw svg text.h{stroke:var(--kp);stroke-width:3.2px}
.kzw svg text.i{font-style:italic}.kzw svg text.b{font-weight:600}
.kzw svg .n2{display:none;--f:1}.kzw.z1 svg .n2{display:inline}.kzw.z1 svg .n1{display:none}
.kzb{display:flex;border-top:1px solid var(--rule)}
.kzb button{flex:1;height:2.75rem;border:0;background:var(--daub-2);color:var(--soot);font:600 1.25rem/1 Georgia,serif;cursor:pointer;padding:0}
.kzb i{display:inline-block;width:1.05rem;height:1.05rem;border-radius:50%;border:2px solid currentColor;background:linear-gradient(90deg,currentColor 50%,transparent 50%);vertical-align:-.15rem}
.kzb button+button{border-left:1px solid var(--rule)}
.kzb button:focus-visible{outline:2px solid var(--notch);outline-offset:-3px}
.kzw.kzf{position:fixed;inset:0;z-index:8;border:0;border-radius:0;display:flex;flex-direction:column;padding:env(safe-area-inset-top) 0 env(safe-area-inset-bottom)}
.kzw.kzf svg{flex:1 1 0;min-height:0;height:0;touch-action:none}
.kzw.kzf .kzb{flex:none;position:relative}
.khk figcaption{font-size:.86rem;color:var(--soot-2);line-height:1.5;margin:.5rem 0 0}
.khk figcaption b{color:var(--soot)}
.khk .hz{display:block;margin-top:.4rem;padding-left:.55rem;border-left:2px solid var(--notch)}
.kzl{display:flex;flex-wrap:wrap;gap:.2rem .9rem;margin:.1rem 0 .4rem}
.kzl span{display:inline-flex;align-items:center;gap:.35rem}.kzl svg{width:1.05rem;height:1.05rem;flex:none}
ol.kzp{margin:.4rem 0;padding-left:1.7rem;font-size:.86rem;line-height:1.45;color:var(--soot-2)}
ol.kzp b{color:var(--soot)}ol.kzp li{margin:.2rem 0}
.khk .kzo{font-size:.8rem;margin:.5rem 0 0;color:var(--soot-2)}
.khk .hz+.kzo,.khk p{text-indent:0}
.khk details summary{cursor:pointer;color:var(--soot);padding:.5rem 0}
.khk text.n1,.khk text.n2{pointer-events:none}
"""

# Два пальці (або Ctrl+коліщатко) — ближче/далі; коли збільшено — один палець соває карту, а не сторінку; подвійний дотик —
# ближче. Міняємо viewBox, тож усе чітке. Картинка з'являється після route(), тому чекаємо MutationObserver.
JS = r"""
(function(){
  // «пергамент» — карти світлі й у темній темі; вибір пам'ятає цей телефон
  const R = document.documentElement, KL = 'ansila-karty';
  try{ if(localStorage.getItem(KL)) R.dataset.karty = 'perg'; }catch(e){}
  const perg = () => { const t = R.dataset.karty !== 'perg'; if(t) R.dataset.karty = 'perg'; else delete R.dataset.karty;
    try{ t ? localStorage.setItem(KL, 1) : localStorage.removeItem(KL); }catch(e){} };
  function init(w){
    if(w.dataset.kz) return; w.dataset.kz = 1;
    const s = w.querySelector('svg'), v = s.viewBox.baseVal, X = v.x, Y = v.y, W = v.width, H = v.height;
    let k = 1, cx = X + W/2, cy = Y + H/2, bulo = 0, tap = 0;
    const masht = () => { const r = s.getBoundingClientRect(); return {r, m: Math.min(r.width/W, r.height/H) * k}; };
    const maluj = () => {
      const a = W/k/2, b = H/k/2;
      cx = Math.max(X + a, Math.min(X + W - a, cx)); cy = Math.max(Y + b, Math.min(Y + H - b, cy));
      s.setAttribute('viewBox', [cx - a, cy - b, 2*a, 2*b].map(q => q.toFixed(2)).join(' '));
      s.style.setProperty('--f', Math.pow(k, -.7).toFixed(3));
      w.classList.toggle('z1', k >= 2);
    };
    const zum = (nk, px, py) => {
      nk = Math.max(1, Math.min(8, nk));
      const {r, m} = masht();
      const dx = px === undefined ? 0 : px - r.left - r.width/2, dy = px === undefined ? 0 : py - r.top - r.height/2;
      cx += dx/m * (1 - k/nk); cy += dy/m * (1 - k/nk); k = nk; maluj();
    };
    const zsuv = (dx, dy) => { const {m} = masht(); cx -= dx/m; cy -= dy/m; maluj(); };
    const vid = t => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
    let d0 = 0, k0 = 1, p = null, ruh = 0;
    s.addEventListener('touchstart', ev => { const t = ev.touches;
      if(t.length === 2){ d0 = vid(t); k0 = k; p = null; bulo = 1; } else { p = [t[0].clientX, t[0].clientY]; ruh = 0; bulo = 0; } }, {passive:true});
    s.addEventListener('touchmove', ev => { const t = ev.touches;
      if(t.length === 2 && d0){ ev.preventDefault(); zum(k0 * vid(t)/d0, (t[0].clientX + t[1].clientX)/2, (t[0].clientY + t[1].clientY)/2); }
      else if(t.length === 1 && p && (k > 1.05 || w.classList.contains('kzf'))){ if(ev.cancelable) ev.preventDefault();
        const q = [t[0].clientX, t[0].clientY]; ruh += Math.hypot(q[0] - p[0], q[1] - p[1]); zsuv(q[0] - p[0], q[1] - p[1]); p = q; if(ruh > 8) bulo = 1; }
    }, {passive:false});
    s.addEventListener('touchend', ev => { if(ev.touches.length < 2) d0 = 0;
      if(ev.touches.length === 1) p = [ev.touches[0].clientX, ev.touches[0].clientY];
      if(!ev.touches.length && !bulo && !ev.target.closest('[data-n]')){ const t = ev.changedTouches[0], z = Date.now();
        if(z - tap < 320){ tap = 0; zum(k > 3 ? 1 : k * 2.1, t.clientX, t.clientY); } else tap = z; } });
    s.addEventListener('wheel', ev => { if(!ev.ctrlKey) return; ev.preventDefault(); zum(k * Math.exp(-ev.deltaY/200), ev.clientX, ev.clientY); }, {passive:false});
    s.addEventListener('mousedown', ev => { let q = [ev.clientX, ev.clientY]; bulo = 0; ruh = 0;
      const m = e2 => { if(k <= 1) return; ruh += Math.abs(e2.clientX - q[0]) + Math.abs(e2.clientY - q[1]); if(ruh > 6) bulo = 1; zsuv(e2.clientX - q[0], e2.clientY - q[1]); q = [e2.clientX, e2.clientY]; };
      const u = () => { removeEventListener('mousemove', m); removeEventListener('mouseup', u); };
      addEventListener('mousemove', m); addEventListener('mouseup', u); });
    s.addEventListener('click', ev => { if(bulo){ ev.stopPropagation(); bulo = 0; } }, true);  // совали карту — не відкривати картку хати
    ['gesturestart','gesturechange'].forEach(t => s.addEventListener(t, ev => ev.preventDefault()));
    const rozmir = na => { const V = window.visualViewport, z = w.style;  // точно за видимим екраном, хоч би сторінка й була ширша
      z.left = na && V ? V.offsetLeft + 'px' : ''; z.top = na && V ? V.offsetTop + 'px' : ''; z.width = na && V ? V.width + 'px' : ''; z.height = na && V ? V.height + 'px' : ''; };
    addEventListener('resize', () => { if(w.isConnected && w.classList.contains('kzf')) rozmir(true); });
    const povnyi = na => { const b = w.querySelector('[data-k="f"]'); w.classList.toggle('kzf', na); document.body.style.overflow = na ? 'hidden' : ''; rozmir(na);
      b.textContent = na ? '×' : '⛶'; b.setAttribute('aria-label', na ? 'Закрити' : 'На весь екран'); if(!na){ k = 1; maluj(); } };
    w.querySelectorAll('.kzb button').forEach(b => b.onclick = () => { const z = b.dataset.k;
      z === 'p' ? perg() : z === '+' ? zum(k * 1.6) : z === '-' ? zum(k / 1.6) : povnyi(!w.classList.contains('kzf')); });
    w.addEventListener('keydown', ev => { if(ev.key === 'Escape' && w.classList.contains('kzf')){ ev.stopPropagation(); povnyi(false); } });
  }
  const vsi = () => { if(!document.querySelector('.kzf')) document.body.style.overflow = ''; document.querySelectorAll('.kzw').forEach(init); };
  new MutationObserver(vsi).observe(document.getElementById('app') || document.body, {childList:true});
  vsi();
})();
"""


def obhortka(svg, nazva="", pid=""):
    """SVG → рамка з кнопками «ближче», «далі», «на весь екран» і заголовком над картою (не на ній — місця мало)."""
    zah = f'<p class="kzh"><b>{e(nazva)}</b><span>{e(pid)}</span></p>' if nazva else ""
    return (zah + '<div class="kzw">' + svg + '<div class="kzb"><button type="button" data-k="-" aria-label="Далі">−</button>'
            '<button type="button" data-k="+" aria-label="Ближче">+</button>'
            '<button type="button" data-k="p" aria-label="Пергамент: світлі карти"><i></i></button>'
            '<button type="button" data-k="f" aria-label="На весь екран">⛶</button></div></div>')


class Proj:
    def __init__(s, lon0, lon1, lat0, lat1, W):
        s.lon0, s.lon1, s.lat0, s.lat1, s.W = lon0, lon1, lat0, lat1, W
        s.cx = math.cos(math.radians((lat0 + lat1) / 2))
        s.k = W / ((lon1 - lon0) * s.cx)
        s.H = (lat1 - lat0) * s.k

    def __call__(s, lon, lat):
        return ((lon - s.lon0) * s.cx * s.k, (s.lat1 - lat) * s.k)

    def km(s, km):
        return km / 111.32 * s.k

    def vseredyni(s, x, y, m=4):
        return m < x < s.W - m and m < y < s.H - m


def zhvyvyty(P, rnd, amp, krok=14):
    """Згладжену лінію ламаємо на дрібні відрізки й трохи хитаємо вбік — «від руки». Кінці лишаються на місці."""
    out = [P[0]]
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        d = math.dist((x1, y1), (x2, y2))
        n = max(1, int(d / krok))
        nx, ny = (-(y2 - y1) / (d or 1), (x2 - x1) / (d or 1))
        faza = rnd.uniform(0, 6.28)
        for i in range(1, n + 1):
            t = i / n
            a = amp * math.sin(t * math.pi) * math.sin(t * 6.28 * max(1, n / 3) + faza) if i < n else 0
            out.append((x1 + (x2 - x1) * t + nx * a, y1 + (y2 - y1) * t + ny * a))
    return out


def gladko(P):
    if len(P) < 3:
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in P)
    d = f"M{P[0][0]:.1f},{P[0][1]:.1f}"
    for i in range(len(P) - 1):
        p0 = P[i - 1] if i > 0 else P[i]
        p1, p2 = P[i], P[i + 1]
        p3 = P[i + 2] if i + 2 < len(P) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def vidst_do(P, x, y):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, math.dist((x, y), (x1 + t * dx, y1 + t * dy)))
    return best


KRUH = 6.371e3


def vidstan(a, b):
    """Км по прямій між двома (довгота, широта)."""
    (x1, y1), (x2, y2) = [[math.radians(q) for q in p] for p in (a, b)]
    h = math.sin((y2 - y1) / 2) ** 2 + math.cos(y1) * math.cos(y2) * math.sin((x2 - x1) / 2) ** 2
    return 2 * KRUH * math.asin(math.sqrt(h))


def bik(a, b):
    """Сторона світу від a до b — скорочено."""
    k = math.degrees(math.atan2((b[0] - a[0]) * math.cos(math.radians(a[1])), b[1] - a[1])) % 360
    return ("пн.", "пн. сх.", "сх.", "пд. сх.", "пд.", "пд. зх.", "зх.", "пн. зх.")[int(((k + 22.5) % 360) // 45)]


def napys(o, x, y, t, size=12, klas="", anchor="middle", kolir=INK, bold=False, ital=False, ls="", halo=True, kut=0):
    """Напис. klas: "n1" — лише до збільшення, "n2" — лише після; порожньо — завжди."""
    kl = " ".join(q for q in (klas, "h" if halo else "", "b" if bold else "", "i" if ital else "") if q)
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" style="--s:{size}' + (f";fill:{kolir}" if kolir != INK else "") + '"'
             + (f' class="{kl}"' if kl else "") + (f' text-anchor="{anchor}"' if anchor != "start" else "")
             + (f' letter-spacing="{ls}"' if ls and ls != ".02em" else "")
             + (f' transform="rotate({kut} {x:.1f} {y:.1f})"' if kut else "") + f'>{e(t)}</text>')


class Mistsia:
    """Підписи без накладання: кожен займає прямокутник; наступний шукає вільне місце довкола своєї точки."""
    def __init__(s, o, W, H, x0=0, y0=0):
        s.o, s.r, s.boxes = o, (x0 + 3, y0 + 3, x0 + W - 3, y0 + H - 3), []

    def zainiaty(s, x0, y0, x1, y1):
        s.boxes.append((x0, y0, x1, y1))

    def napys(s, x, y, t, size=12, d=8, kudy="rltb", obov=True, **kw):
        w, h = len(t) * size * (.56 if kw.get("bold") else .52), size
        var = {"r": (d, h * .34, "start"), "l": (-d, h * .34, "end"), "t": (0, -d - h * .2, "middle"), "b": (0, d + h * .72, "middle"),
               "R": (d, -d * .6, "start"), "L": (-d, -d * .6, "end"), "q": (d, d + h * .5, "start"), "p": (-d, d + h * .5, "end"), "c": (0, h * .34, "middle")}
        for k in kudy:
            dx, dy, a = var[k]
            lx = x + dx - (w / 2 if a == "middle" else w if a == "end" else 0)
            b = (lx, y + dy - h * .8, lx + w, y + dy + h * .25)
            if b[0] >= s.r[0] and b[1] >= s.r[1] and b[2] <= s.r[2] and b[3] <= s.r[3] and not any(
                    b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] for q in s.boxes):
                break
        else:
            if not obov:
                return False
            dx, dy, a = var[kudy[0]]
            lx = x + dx - (w / 2 if a == "middle" else w if a == "end" else 0)
            b = (lx, y + dy - h * .8, lx + w, y + dy + h * .25)
        s.boxes.append(b)
        napys(s.o, x + dx, y + dy, t, size, anchor=a, **kw)
        return True


# Вікно, де русла — з OpenStreetMap; поза ним лінії схематичні (heohrafiya.json → _kontury)
TOCHNO = (30.598, 31.098, 47.9, 48.242)


def gidrografiia(o, pr, geo, shyr=1.0, delikatno=False):
    """Ріки й море. delikatno — великий масштаб: схематичні ділянки русел — пунктиром. Повертає ламані рік."""
    ryky = []
    SP = [pr(*p) for p in geo["uzberezhzhya"]]
    if any(pr.vseredyni(x, y, -40) for x, y in SP):
        kr = gladko(SP)
        more = f'{kr} L{pr.W + 60:.0f},{max(pr.H + 60, SP[-1][1]):.0f} L{pr.W + 60:.0f},{SP[0][1]:.0f} Z'
        o.append(f'<path d="{more}" fill="{VODA2}"/><path d="{more}" fill="url(#KHhv)"/><path d="{kr}" fill="none" stroke="{VODA}" stroke-width="1.2"/>')
    for r in geo["riky"]:
        P = [pr(*p) for p in r["tochky"]]
        if not any(pr.vseredyni(x, y, -60) for x, y in P):
            continue
        ryky.append((r["nazva"], P))
        w = r.get("shyryna", 2) * shyr
        chast = [(P, True)]
        if delikatno:                                  # ріжемо русло на точні й схематичні частини
            tak = lambda q: not r.get("skhematychno") and TOCHNO[0] <= q[0] <= TOCHNO[1] and TOCHNO[2] <= q[1] <= TOCHNO[3]
            chast, cur, st = [], [P[0]], None
            for q0, q1, p1 in zip(r["tochky"], r["tochky"][1:], P[1:]):
                t = tak(q0) and tak(q1)
                if st is not None and t != st:
                    chast.append((cur, st)); cur = [cur[-1]]
                cur.append(p1); st = t
            chast.append((cur, st))
        o.append(f'<path d="{gladko(P)}" fill="none" stroke="{VODA2}" stroke-width="{w * 3:.1f}" stroke-linecap="round" stroke-linejoin="round" opacity=".6"/>')
        for C, t in chast:
            o.append(f'<path d="{gladko(C)}" fill="none" stroke="{VODA}" stroke-width="{w:.1f}" stroke-linejoin="round"'
                     + ('' if t else ' stroke-dasharray="5 3.5"') + '/>')
    return ryky


def rika_nazva(o, L, pr, t, lon, lat, kut=0, size=12):
    x, y = pr(lon, lat)
    w = len(t) * size * .56
    a = math.radians(kut)
    for q in (-.38, -.13, .13, .38):
        cx, cy = x + w * q * math.cos(a), y + w * q * math.sin(a)
        L.zainiaty(cx - w * .13, cy - size * .8, cx + w * .13, cy + size * .3)
    napys(o, x, y, t, size, kolir=VODA, ital=True, kut=kut)


def rozkyd(o, pr, rnd, ryky, sushi, n, symbol, umova, zain=()):
    """Умовні знаки там, де umova(відстань до ріки) — правда, і не під підписами."""
    pts = []
    for _ in range(n * 8):
        if len(pts) >= n:
            break
        x, y = rnd.uniform(8, pr.W - 8), rnd.uniform(10, pr.H - 6)
        if not sushi(x, y) or any(b[0] - 5 < x < b[2] + 5 and b[1] - 3 < y < b[3] + 9 for b in zain):
            continue
        if umova(min((vidst_do(Z, x, y) for _, Z in ryky), default=999)) and all(math.dist((x, y), q) > 9 for q in pts):
            pts.append((x, y))
    o.append('<g opacity=".6">' + "".join(f'<use href="#{symbol}" x="{x:.0f}" y="{y:.0f}"/>' for x, y in sorted(pts, key=lambda q: q[1])) + "</g>")


def troiandа(o, x, y, r=17, sz=11):
    o.append(f'<g transform="translate({x:.0f} {y:.0f})"><path d="M0 {-r} L{r * .42:.1f} {r * .55:.1f} L0 {r * .22:.1f} L{-r * .42:.1f} {r * .55:.1f} Z" fill="{CHERV}" stroke="{PAP}" stroke-width="1.2" paint-order="stroke"/></g>')
    napys(o, x, y + r * .55 + sz, "Пн", sz, bold=True)


def masshtab(o, x, y, km, px, sz=11):
    """Лінійка: km — скільки, px — довжина в пікселях."""
    o.append(f'<path d="M{x:.1f} {y - 4} v4 h{px:.1f} v-4 M{x + px / 2:.1f} {y - 3} v3" fill="none" stroke="{PAP}" stroke-width="4.5"/>'
             f'<path d="M{x:.1f} {y - 4} v4 h{px:.1f} v-4 M{x + px / 2:.1f} {y - 3} v3" fill="none" stroke="{INK}" stroke-width="1.5"/>')
    napys(o, x + px + 5, y + 2, km, sz, anchor="start")


def misce(o, x, y, prypushchennia=False, holovne=False, r=5):
    """Місце книги: суцільне коло — сучасне село відоме; пунктирне — поставили ми."""
    if holovne:
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 5}" fill="{CHERV}" opacity=".18"/>')
    if prypushchennia:
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{PAP}" stroke="{CHERV}" stroke-width="1.7" stroke-dasharray="2.4 1.9"/>')
    else:
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{CHERV}" stroke="{PAP}" stroke-width="1.4"/>')


def romb(o, x, y, tochno=True, r=4.6):
    o.append(f'<path class="romb" d="M{x:.1f} {y - r:.1f} l{r} {r} l{-r} {r} l{-r} {-r} z" fill="{VODA if tochno else PAP}" stroke="{VODA if not tochno else PAP}" stroke-width="1.4"/>')


def kvadrat(o, x, y, r=3):
    o.append(f'<rect x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r}" height="{2 * r}" fill="{INK}" stroke="{PAP}" stroke-width="1"/>')


def shliakh(o, pts, kolir=CHERV, w=1.4, dash="5 3", rnd=None, amp=0):
    d = gladko(zhvyvyty(pts, rnd or random.Random(3), amp, 12) if amp else pts)
    o.append(f'<path d="{d}" fill="none" stroke="{PAP}" stroke-width="{w + 2.4}" opacity=".8"/><path d="{d}" fill="none" stroke="{kolir}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
    return pts


def pochatok(pr, title):
    return [f'<svg viewBox="0 0 {pr.W} {pr.H:.0f}" role="img" aria-label="{e(title)}" xmlns="http://www.w3.org/2000/svg">', DEFS,
            f'<rect x="-900" y="-900" width="{pr.W + 1800}" height="{pr.H + 1800:.0f}" fill="{PAP}"/>']


def mista(geo):
    return {m["id"]: m for m in geo["mistsya"]}


def _dvoriv():
    """Скільки дворів — із state/mayno.json → selo.dvory.kilkist."""
    try:
        d = json.loads((KOR / "state/mayno.json").read_text(encoding="utf-8"))
        return d["selo"]["dvory"]["kilkist"]
    except Exception:
        return "≈20"


_Z = '<svg viewBox="-9 -9 18 18" aria-hidden="true">'


def legenda(*shcho):
    """Знаки певності — ті самі, що на картах."""
    zn = {"misce": ("сучасне село відоме", lambda o: misce(o, 0, 0)), "pryp": ("≈ поставили ми", lambda o: misce(o, 0, 0, True)),
          "romb": ("пам'ятка: відомі село, відстань і бік", lambda o: romb(o, 0, 0, r=6)), "romb0": ("пам'ятка: відоме лише село", lambda o: romb(o, 0, 0, False, r=6)),
          "such": ("сучасне місто чи село", lambda o: kvadrat(o, 0, 0, 3.5)),
          "rika": ("русло схематичне", lambda o: o.append(f'<path d="M-9 0 h18" stroke="{VODA}" stroke-width="2.4" stroke-dasharray="4 3"/>')),
          "shliakh": ("шлях, приблизно", lambda o: o.append(f'<path d="M-9 0 h18" stroke="{CHERV}" stroke-width="2.2" stroke-dasharray="5 3"/>'))}
    out = []
    for k in shcho:
        o = [_Z]; zn[k][1](o)
        out.append("<span>" + "".join(o) + "</svg>" + e(zn[k][0]) + "</span>")
    return '<div class="kzl">' + "".join(out) + "</div>"


OSM = '<p class="kzo">Русла рік: © учасники OpenStreetMap, ODbL</p>'


def znaky(T, L, x, y, rows, menshe="пам'ятка, місце менш певне"):
    """Пояснення знаків просто на карті — на вільному місці; під картою те саме докладніше."""
    for i, k in enumerate(rows):
        yy = y + i * 15
        {"romb": lambda: romb(T, x, yy), "romb0": lambda: romb(T, x, yy, False), "pryp": lambda: misce(T, x, yy, True)}[k]()
        t = {"romb": "пам'ятка", "romb0": menshe, "pryp": "≈ наша модель"}[k]
        L.napys(x, yy, t, 11, d=9, kudy="r", kolir=INK2)
        L.zainiaty(x - 6, yy - 6, x + 6, yy + 6)


def pamiatky(geo, karta):
    return [p for p in geo.get("pamiatky", {}).get("spysok", []) if p["karta"] == karta]


def spysok_pamiatok(geo, karta):
    m = mista(geo)["selo"]
    v = (m["lon"], m["lat"])
    li = "".join(f"<li><b>{e(p['nazva'])}</b> — {e(p['de'])}" + ("" if vidstan(v, (p["lon"], p["lat"])) < 1 else
                 f"; від нашого ≈{vidstan(v, (p['lon'], p['lat'])):.0f} км на {bik(v, (p['lon'], p['lat']))}") + "</li>" for p in pamiatky(geo, karta))
    return f'<ol class="kzp">{li}</ol>'


def _romby(o, L, pr, geo, karta):
    ps = pamiatky(geo, karta)
    for p in ps:
        x, y = pr(p["lon"], p["lat"])
        if p["id"] == "p_pervomaisk2":          # це й є наше село — номер стоїть у його підписі
            continue
        romb(o, x, y, p["pevn"] == "bik")
        L.zainiaty(x - 5, y - 5, x + 5, y + 5)
    return [(i, p, *pr(p["lon"], p["lat"])) for i, p in enumerate(ps, 1)]


# ---------------------------------------------------------------- 1. околиці

def karta_mistsevist(geo):
    pr = Proj(30.56, 31.12, 47.87, 48.265, 360)
    rnd = random.Random(386)
    o = pochatok(pr, "Околиці села: гирло Синюхи, Буг, Кодима, Чорний Ташлик")
    M = mista(geo)
    T = []                                          # знаки й написи — поверх рік
    ryky = gidrografiia(o, pr, geo, 1.5, delikatno=True)
    tlo = len(o)
    L = Mistsia(T, pr.W, pr.H)
    P_ = lambda i: pr(M[i]["lon"], M[i]["lat"])
    syn = next(Z for n, Z in ryky if n == "Синюха")[::-1]        # від гирла вгору
    # дороги [МОДЕЛЬ]: на Синюхин Брід — нашим (правим) берегом, через Синюху аж біля броду; на Кам'яний Міст і Кінецьпіль — через Буг
    s_ = P_("selo")
    for pts in ([s_, pr(30.797, 48.072), P_("boleslav"), pr(30.79, 48.115), pr(30.8, 48.139), P_("synbrid")],
                [s_, pr(30.829, 48.028), pr(30.8, 48.0145), P_("kinetspil")], [s_, pr(30.852, 48.03), pr(30.84, 47.99), P_("kammist")]):
        shliakh(T, pts, kolir=INK2, w=1.1, dash="1.5 3")
    # три балки над Синюхою: 3, 6 і 9 км від гирла — [МОДЕЛЬ]; «за третьою балкою» — розд. 7
    for i, kmr in enumerate((3, 6, 9)):
        d_, j = 0.0, 0
        while j < len(syn) - 2 and d_ < pr.km(kmr):
            d_ += math.dist(syn[j], syn[j + 1]); j += 1
        bx, by = syn[j]
        T.append(f'<path d="M{bx:.1f} {by:.1f} q{-pr.km(.9):.1f} {-2 if i % 2 else 2} {-pr.km(1.9):.1f} {pr.km(.5):.1f}" fill="none" stroke="{LIS}" stroke-width="2.6" stroke-linecap="round" opacity=".8"/>')
        napys(T, bx + 6, by + 3, f"≈ балка {i + 1}", 9, "n2", anchor="start", ital=True, kolir=INK2)
    # дальні луки над Синюхою, з нашого боку: за третьою балкою (розд. 7, 25) і за 11 верст (розд. 116) — [МОДЕЛЬ]
    luky = []
    for kmr, nm in ((10.2, "≈ дальня лука"), (13.4, "≈ лука за 11 верст")):
        d_, j = 0.0, 0
        while j < len(syn) - 2 and d_ < pr.km(kmr):
            d_ += math.dist(syn[j], syn[j + 1]); j += 1
        lx, ly = syn[j][0] - 7, syn[j][1]
        T.append(f'<ellipse cx="{lx:.1f}" cy="{ly:.1f}" rx="6" ry="4" fill="{LIS}" opacity=".75"/>')
        L.zainiaty(lx - 6, ly - 4, lx + 6, ly + 4)
        luky.append((lx, ly, nm))
    ps = _romby(T, L, pr, geo, "1")
    for pid in ("selo", "kinetspil", "kammist", "synbrid", "boleslav"):
        x, y = P_(pid)
        misce(T, x, y, holovne=pid == "selo", r=6 if pid == "selo" else 5)
        L.zainiaty(x - 6, y - 6, x + 6, y + 6)
    L.napys(*P_("selo"), "СЕЛО (1)", 15, d=12, kudy="r", bold=True, kolir=CHERV)
    for pid, nm, kudy in (("kinetspil", "Кінецьпіль", "l"), ("kammist", "Кам'яний Міст", "r"), ("synbrid", "Синюхин Брід", "r"), ("boleslav", "Болеславчик", "l")):
        L.napys(*P_(pid), nm, 13, kudy=kudy, bold=True)
    for lx, ly, nm in luky:
        L.napys(lx, ly, nm, 10, d=8, kudy="l", kolir=LIS, ital=True)
    for t, lon, lat, k in (("Південний Буг", 30.657, 48.113, 27), ("Буг", 31.062, 47.952, 52), ("Синюха", 30.797, 48.183, -84), ("Кодима", 30.735, 47.952, 0), ("Чорний Ташлик", 30.985, 48.206, 3)):
        rika_nazva(T, L, pr, t, lon, lat, k)
    for nm, kudy in (("Вільшанка", "r"), ("Мигія", "t")):
        c = next(q for q in geo["suchasni"] if q["nazva"] == nm)
        x, y = pr(c["lon"], c["lat"])
        if c.get("typ") == "porohy":
            T.append(f'<path d="M{x - 5:.1f} {y - 3:.1f} l3 -3 l3 3 l3 -3 l3 3 M{x - 5:.1f} {y + 2:.1f} l3 -3 l3 3 l3 -3 l3 3" fill="none" stroke="{INK}" stroke-width="1.3"/>')
            L.napys(x, y, "Мигія, пороги", 11, d=9, kudy="Rt", kolir=INK2)
        else:
            kvadrat(T, x, y)
            L.napys(x, y, nm, 11, d=6, kudy=kudy, kolir=INK2)
    znaky(T, L, pr.W - 148, pr(0, 48.125)[1], ("romb", "romb0"))
    x, y = pr(30.572, 48.198)
    L.napys(x, y, "← до двору reiks — 5 днів", 11.5, d=0, kudy="r", kolir=CHERV, ital=True)
    x, y = pr(31.108, 47.878)
    L.napys(x, y, "до Ольвії ↘", 11.5, d=0, kudy="l", kolir=INK2, ital=True)
    for i, p, x, y in ps[1:]:
        L.napys(x, y, str(i), 11, d=6.5, kudy="tR" if p["id"] == "p_synbrid3" else "rltbRLqp", bold=True, kolir=VODA)
    L.zainiaty(0, pr.H - 34, 118, pr.H); L.zainiaty(pr.W - 28, 0, pr.W, 44)
    sushi = lambda x, y: True
    rozkyd(o, pr, rnd, ryky, sushi, 46, "KHder2", lambda d: 7 < d < 16, L.boxes)
    rozkyd(o, pr, rnd, ryky, sushi, 60, "KHtr", lambda d: d > 26, L.boxes)
    rozkyd(o, pr, rnd, ryky, sushi, 9, "KHkur", lambda d: d > 40, L.boxes)
    o += T
    masshtab(o, 12, pr.H - 12, "10 км", pr.km(10))
    troiandа(o, pr.W - 15, 18, 11)
    return "".join(o) + "</svg>"


# ---------------------------------------------------------------- 2. від села до Дністра

def karta_reiks(geo):
    pr = Proj(28.48, 31.02, 47.2, 48.5, 360)
    rnd = random.Random(362)
    o = pochatok(pr, "Від села до двору reiks над Дністром")
    M = mista(geo)
    ryky = gidrografiia(o, pr, geo, .95)
    T = []
    L = Mistsia(T, pr.W, pr.H)
    P_ = lambda i: pr(M[i]["lon"], M[i]["lat"])
    shliakh(T, [P_("selo"), pr(30.73, 47.985), P_("kodyma_per"), pr(29.95, 47.93), P_("kambalka"), P_("dvir")], w=1.8)
    ps = _romby(T, L, pr, geo, "2")
    for pid in ("selo", "kodyma_per", "kambalka", "dvir", "brid", "vitimer"):
        x, y = P_(pid)
        misce(T, x, y, M[pid]["dovir"] == "ПРИПУЩЕННЯ", pid in ("selo", "dvir"))
        L.zainiaty(x - 6, y - 6, x + 6, y + 6)
    L.napys(*P_("dvir"), "≈ ДВІР", 13, d=10, kudy="l", bold=True, kolir=CHERV)
    L.napys(*P_("selo"), "СЕЛО", 13.5, d=11, kudy="t", bold=True, kolir=CHERV)
    for pid, nm, kudy in (("kodyma_per", "≈ переправа, мито", "b"), ("kambalka", "≈ перша ночівля", "b"), ("brid", "≈ село над бродом", "r"), ("vitimer", "≈ Вітімерові двори", "r")):
        L.napys(*P_(pid), nm, 11.5, kudy=kudy)
    for t, lon, lat, k in (("Південний Буг", 30.42, 48.1, 0), ("Синюха", 30.8, 48.4, 0), ("Кодима", 30.0, 47.995, 0), ("Ягорлик", 29.68, 47.325, -47), ("Дністер", 28.93, 47.72, 75)):
        rika_nazva(T, L, pr, t, lon, lat, k, 11.5)
    x, y = pr(28.64, 47.42); L.napys(x, y, "ТЕРВІНГИ", 12, d=0, kudy="r", kolir=INK2, ls=".1em")
    znaky(T, L, pr.W - 158, pr(0, 47.76)[1], ("romb", "romb0", "pryp"))
    x, y = pr(30.35, 47.47); L.napys(x, y, "ГРЕВТУНГИ", 12, d=0, kudy="c", kolir=INK2, ls=".2em")
    for i, p, x, y in ps:
        L.napys(x, y, f'{i} {p["nazva"].split(" «")[0]}', 11, d=7, kudy="t" if p["id"] in ("p_danylova", "yevtodiya", "rashkiv") else "Rtblr", kolir=VODA)
    for nm in ("Рибниця", "Дубоссари", "Балта", "Саврань", "Гайворон", "Ямпіль"):
        c = next(q for q in geo["suchasni"] if q["nazva"] == nm)
        x, y = pr(c["lon"], c["lat"])
        if not pr.vseredyni(x, y, 3):
            continue
        kvadrat(T, x, y, 2.4)
        L.napys(x, y, nm, 10.5, d=6, kudy="l" if nm == "Дубоссари" else "brltRLqp", obov=False, kolir=INK2)
    L.zainiaty(pr.W - 150, pr.H - 34, pr.W, pr.H); L.zainiaty(0, 0, 32, 44)
    rozkyd(o, pr, rnd, ryky, lambda x, y: True, 34, "KHder2", lambda d: 5 < d < 12, L.boxes)
    rozkyd(o, pr, rnd, ryky, lambda x, y: True, 60, "KHtr", lambda d: d > 16, L.boxes)
    o += T
    masshtab(o, pr.W - 145, pr.H - 12, "50 км", pr.km(50))
    troiandа(o, 16, 18, 11)
    return "".join(o) + "</svg>"


# ---------------------------------------------------------------- 2а. план двору reiks

def plan_dvoru_reiks():
    """Умовний план двору reiks з опису (mistsevist.md §1 «Двір reiks», §5а). Двір — на лівому (східному) березі Дністра,
    тож ріка на заході, лозняк «на тому березі» — за нею. Розміри й розстановка — [МОДЕЛЬ]."""
    W, H = 480, 310
    rnd = random.Random(377)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Умовний план двору reiks" xmlns="http://www.w3.org/2000/svg">', DEFS,
         f'<rect x="-900" y="-900" width="{W + 1800}" height="{H + 1800}" fill="{PAP}"/>']
    riv = zhvyvyty([(W * .27, -5), (W * .22, H * .35), (W * .2, H * .7), (W * .13, H + 5)], rnd, 4, 10)
    o.append(f'<path d="{gladko(riv)}" fill="none" stroke="{VODA2}" stroke-width="46" opacity=".5"/>'
             f'<path d="{gladko(riv)}" fill="none" stroke="{VODA2}" stroke-width="26"/>')
    for _ in range(26):
        q = riv[int(rnd.uniform(.03, .7) * (len(riv) - 1))]
        if H * .2 < q[1] < H * .5:              # місце для підписів «лозняк» і «переправа»
            continue
        o.append(f'<use href="#KHder2" x="{q[0] - rnd.uniform(28, 52):.1f}" y="{q[1] + rnd.uniform(-6, 6):.1f}"/>')
    napys(o, 8, H * .245, "≈ лозняк", 14, kolir=INK2, ital=True, anchor="start")
    q = riv[int(len(riv) * .42)]
    napys(o, q[0] - 2, q[1] + 34, "Дністер", 16, kolir=INK, ital=True, halo=False, kut=-84, ls=".1em")
    # огорожа
    cx, cy, rx, ry = W * .6, H * .44, 116, 82
    P = [(cx + rx * math.cos(t) * (1 + rnd.uniform(-.04, .04)), cy + ry * math.sin(t) * (1 + rnd.uniform(-.04, .04))) for t in [i * 6.283 / 28 for i in range(28)]]
    P.append(P[0])
    o.append(f'<path d="{gladko(P)}" fill="{PAP2}" opacity=".6" stroke="{INK}" stroke-width="2.2" stroke-dasharray="1 2.2" stroke-linecap="round"/>')
    o.append(f'<path d="{gladko(P)}" fill="none" stroke="{INK2}" stroke-width=".7"/>')
    napys(o, cx + rx - 4, cy + ry - 2, "огорожа", 13.5, kolir=INK2, ital=True, anchor="start")

    def dovha(x, y, w, h, ang, t):
        o.append(f'<g transform="rotate({ang} {x:.0f} {y:.0f})"><rect x="{x - w / 2:.0f}" y="{y - h / 2:.0f}" width="{w}" height="{h}" rx="3" fill="{PAP}" stroke="{INK}" stroke-width="1"/>'
                 f'<path d="M{x - w / 2 + 3:.0f} {y:.0f} h{w - 6}" stroke="{ZOL}" stroke-width="1.6"/></g>')
        napys(o, x, y + h / 2 + 14, t, 14, kolir=INK)
    dovha(cx + 8, cy - 42, 80, 20, -5, "довга хата")
    dovha(cx + 62, cy + 2, 54, 15, 8, "челядь")
    dovha(cx - 48, cy - 8, 52, 15, -4, "дружина")
    for i in range(4):
        x, y = cx - 4 + i * 17, cy + 34 + (i % 2) * 4
        o.append(f'<rect x="{x - 6:.0f}" y="{y - 7:.0f}" width="12" height="14" fill="{POLE}" stroke="{INK}" stroke-width=".8"/>'
                 f'<path d="M{x - 7:.0f} {y - 7:.0f} l7 -5 l7 5" fill="none" stroke="{INK}" stroke-width=".8"/>')
    napys(o, cx + 21, cy + 62, "комори", 15, kolir=CHERV, bold=True)
    # стайні — на західному краї, ближче до ріки; калабаня нижче стаєнь
    sx, sy = cx - rx + 30, cy + 34
    o.append(f'<rect x="{sx - 18:.0f}" y="{sy - 8:.0f}" width="36" height="16" fill="{PAP}" stroke="{INK}" stroke-width=".9"/><use href="#KHkin" x="{sx - 2:.0f}" y="{sy + 5:.0f}"/>')
    napys(o, sx + 21, sy + 6, "стайні", 14, kolir=INK, anchor="start")
    kx_, ky_ = sx - 34, sy + 54
    o.append(f'<ellipse cx="{kx_:.0f}" cy="{ky_:.0f}" rx="17" ry="8" fill="{VODA2}" stroke="{VODA}" stroke-width=".8"/>')
    napys(o, kx_ + 22, ky_ + 5, "калабаня", 13.5, kolir=VODA, ital=True, anchor="start")
    # криниця за двором (на сході)
    kx, ky = cx + rx + 16, cy - 14
    o.append(f'<circle cx="{kx:.0f}" cy="{ky:.0f}" r="5" fill="{VODA2}" stroke="{INK}" stroke-width="1"/><path d="M{kx:.0f} {ky - 5:.0f} v-9 l-9 4" stroke="{INK}" stroke-width=".9" fill="none"/>')
    napys(o, W - 8, ky + 20, "криниця", 14, kolir=INK, anchor="end")
    # табір зігнаних у полі за огорожею
    tx, ty = cx + 6, H * .88
    for i in range(12):
        x, y = tx + (i % 6) * 15 + rnd.uniform(-2, 2), ty + (i // 6) * 12 + rnd.uniform(-2, 2) - 8
        o.append(f'<path d="M{x - 5:.1f} {y + 4:.1f} l5 -9 l5 9 z" fill="{PAP2}" stroke="{INK}" stroke-width=".7"/>')
    o.append(f'<path d="M{tx - 12:.0f} {ty - 20:.0f} h104 v32 h-104 z" fill="none" stroke="{CHERV}" stroke-width=".8" stroke-dasharray="3 2"/>')
    napys(o, tx - 18, ty - 2, "табір", 14, kolir=CHERV, bold=True, anchor="end")
    napys(o, tx - 18, ty + 13, "зігнаних", 14, kolir=CHERV, bold=True, anchor="end")
    # переправа через Дністер від західних воріт
    q = riv[int(len(riv) * .36)]
    o.append(f'<path d="M{q[0] - 24:.0f} {q[1] + 3:.0f} L{q[0] + 24:.0f} {q[1] - 3:.0f}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="3 2"/>')
    shliakh(o, [(q[0] + 26, q[1] - 3), (cx - rx - 2, cy - 22)], kolir=INK2, w=.9, dash="2 2", rnd=rnd)
    napys(o, q[0] - 30, q[1] + 20, "переправа", 14, kolir=INK, anchor="end")
    # гай нижче броду і луг Вітімерового табору
    q2 = riv[int(len(riv) * .87)]
    for j in range(7):
        o.append(f'<use href="#KHder" x="{q2[0] + 30 + j * 6:.0f}" y="{q2[1] - 8 + (j % 2) * 4:.0f}"/>')
    napys(o, q2[0] + 38, q2[1] + 13, "гай", 13.5, kolir=INK2, ital=True, anchor="start")
    # ворота на схід і шлях до села
    gx, gy = cx + rx * .55, cy - ry * .82
    shliakh(o, [(gx, gy), (gx + 30, gy - 24), (W - 8, 16)], rnd=rnd)
    napys(o, W - 60, 20, "до села, 5 днів →", 14, kolir=CHERV, anchor="end", ital=True)
    troiandа(o, 20, 22, 14, 14)
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- 3. шлях Ансіли до Дунаю

ZUPYNKY = (  # (id або (довгота, широта), куди номер, підпис під картою)
    ("selo", "R", "<b>Село</b> — вийшли в липні 360"),
    ("dvir", "L", "<b>Двір reiks</b> ≈ — 5 днів ходу"),
    ((27.95, 45.45), "R", "<b>Нижній Дунай</b> ≈ — 22 дні на захід, дві переправи; лічба й порон, 360–361. Книга місця не називає"),
    ("olt", "R", "<b>Стан на Олті</b> ≈ — 32 дні вгору по Дунаю; зима 361/62, письмо від Ауділи. Звідси назад ≈50 днів"),
    ("sukidava", "p", "<b>Міст Ескус — Сукідава</b> — римський, 328 року; Ансіла бачив його покинутим"))


def karta_shliakh(geo):
    pr = Proj(23.4, 32.4, 42.95, 49.2, 360)
    rnd = random.Random(360)
    o = pochatok(pr, "Шлях Ансіли 360–362 до Дунаю й Олту")
    M = mista(geo)
    ryky = gidrografiia(o, pr, geo, .72)
    sea = [pr(*p) for p in geo["uzberezhzhya"]]
    sushi = lambda x, y: not (y > sea[0][1] - 4 and x > min(sea, key=lambda p: abs(p[1] - y))[0] - 6)
    T = []
    L = Mistsia(T, pr.W, pr.H)
    P_ = lambda i: pr(M[i]["lon"], M[i]["lat"]) if isinstance(i, str) else pr(*i)
    # рамка другої карти й «світ Гайни»
    a, b = pr(28.62, 48.5), pr(31.02, 47.2)
    T.append(f'<rect x="{a[0]:.1f}" y="{a[1]:.1f}" width="{b[0] - a[0]:.1f}" height="{b[1] - a[1]:.1f}" fill="none" stroke="{INK2}" stroke-width=".9" stroke-dasharray="2 2.5"/>')
    x, y = P_("selo")
    T.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{pr.km(15):.1f}" fill="{ZOL}" opacity=".45"/>')
    dun = (27.95, 45.45)
    shliakh(T, [P_("selo"), P_("kodyma_per"), P_("dvir"), pr(28.4, 47.3), pr(27.7, 46.6), pr(27.45, 46.0), pr(*dun),
                pr(27.85, 44.75), pr(27.6, 44.32), pr(26.64, 44.2), pr(25.9, 44.0), pr(25.3, 43.8), pr(24.8, 43.86), P_("olt")], w=2, dash="6 3")
    ps = _romby(T, L, pr, geo, "3")
    for i, (z, kudy, _) in enumerate(ZUPYNKY, 1):
        x, y = P_(z)
        r = 7.5
        if z == "sukidava":
            y += 9
        pryp = not isinstance(z, str) or M[z]["dovir"] == "ПРИПУЩЕННЯ"
        T.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{PAP if pryp else CHERV}" stroke="{CHERV if pryp else PAP}" stroke-width="1.5"' + (' stroke-dasharray="2.6 1.9"' if pryp else "") + '/>')
        napys(T, x, y + 4, str(i), 11.5, "", kolir=CHERV if pryp else PAP, bold=True, halo=False)
        L.zainiaty(x - 8, y - 8, x + 8, y + 8)
    for t, lon, lat, sz in (("ТЕРВІНГИ", 29.13, 46.3, 12), ("ГРЕВТУНГИ", 30.5, 47.0, 12), ("РИМСЬКА ІМПЕРІЯ", 26.4, 43.35, 12)):
        x, y = pr(lon, lat)
        L.napys(x, y, t, sz, d=0, kudy="c", kolir=INK2, ls=".08em")
    x, y = pr(30.75, 44.5)
    L.napys(x, y, "Понт Евксинський", 12.5, d=0, kudy="c", kolir=VODA, ital=True)
    for t, lon, lat, k in (("Дністер", 27.0, 48.75, 0), ("Прут", 27.62, 47.62, 52), ("Серет", 26.62, 47.0, 58), ("Дунай", 28.35, 44.75, 0), ("Олт", 24.1, 44.95, 0), ("Буг", 31.72, 47.62, 0)):
        rika_nazva(T, L, pr, t, lon, lat, k, 11)
    for pid, nm in (("tira", "Тіра"), ("noviodun", "Новіодун"), ("dafne", "Дафне")):
        x, y = P_(pid)
        kvadrat(T, x, y, 2.6)
        L.napys(x, y, nm, 11, d=6, kudy="qblrtRL")
    for i, p, x, y in ps:
        L.napys(x, y, p["nazva"], 11, d=7, kudy="lrtb", kolir=VODA)
    znaky(T, L, pr(29.45, 0)[0], pr(0, 43.95)[1], ("romb0", "pryp"), "могильник")
    x, y = pr(24.6, 47.0)
    L.napys(x, y, "Карпати", 12, d=0, kudy="c", kolir=INK2, ital=True)
    L.zainiaty(0, 0, 32, 44); L.zainiaty(pr.W - 130, pr.H - 30, pr.W, pr.H)
    karp = [pr(*q) for q in ((24.4, 48.7), (25.1, 47.9), (25.6, 47.2), (25.95, 46.5), (26.2, 45.9), (25.7, 45.5), (25.0, 45.45), (24.2, 45.4), (23.6, 45.35))]
    hory = [(x + rnd.uniform(-9, 5), y + rnd.uniform(-5, 7)) for x, y in zhvyvyty(karp, rnd, 0, 8)]
    hory = [q for q in hory if not any(b[0] - 8 < q[0] < b[2] + 8 and b[1] - 2 < q[1] < b[3] + 9 for b in L.boxes)]
    o.append('<g opacity=".75">' + "".join(f'<use href="#KHhor2" x="{x:.0f}" y="{y:.0f}"/>' for x, y in sorted(hory, key=lambda q: q[1])) + "</g>")
    rozkyd(o, pr, rnd, ryky, sushi, 55, "KHtr", lambda d: d > 9, L.boxes + [(x - 9, y - 9, x + 9, y + 4) for x, y in hory])
    o += T
    masshtab(o, pr.W - 160, pr.H - 12, "200 км", pr.km(200))
    troiandа(o, 16, 18, 11)
    return "".join(o) + "</svg>"


def de_ce_sohodni(geo):
    """Таблиця «у книзі — сьогодні — певність» (колись під «Точними картами»)."""
    zn = {"висока": "точно", "середня": "ймовірно", "ПРИПУЩЕННЯ": "≈ поставили ми"}
    rows = "".join(f'<li><b>{e(p["nazva"])}</b> — {e(p["suchasne"])}. <i>{e(zn.get(p["dovir"], p["dovir"]))}</i></li>' for p in geo["mistsya"])
    return f'<details class="tabl" id="dnes"><summary>Де це сьогодні: {len(geo["mistsya"])} місць книги</summary><ol class="kzp">{rows}</ol></details>'


def karty_html(geo=None):
    if geo is None:
        geo = json.loads((KOR / "state/heohrafiya.json").read_text(encoding="utf-8"))
    M = mista(geo)
    v = (M["selo"]["lon"], M["selo"]["lat"])
    km = lambda i: f'{vidstan(v, (M[i]["lon"], M[i]["lat"])):.0f}'
    hz = '<span class="hz">'
    hryf = lambda svg, n, p: f'<figure class="khk">{obhortka(svg, n, p)}<figcaption>'
    return ('<p class="de">Карту можна збільшити двома пальцями або кнопкою ⛶ відкрити на весь екран. '
            "Знаки скрізь однакові: суцільне — місце відоме, пунктир і «≈» — поставили ми. Дерева, трава й кургани — лише умовні знаки.</p>"
            + hryf(karta_mistsevist(geo), "Околиці села", "гирло Синюхи, ≈40 км упоперек · місця книги й черняхівські пам'ятки")
            + legenda("misce", "romb", "romb0", "rika")
            + f"<b>Черняхівські пам'ятки, за номерами на карті</b>{spysok_pamiatok(geo, '1')}"
            "<p>Це справжні пам'ятки з переліку, але більшість відома з розвідок, а не з розкопок, і датована загально — «III–IV ст.». "
            "Перелік прочитано уривками й не звірено з каталогом Гребенникових.</p>"
            + f"Навколо {_dvoriv()} дворів села — степ, кургани на плато, байраки й заплавний ліс. Сучасні села по прямій від нас: Кінецьпіль — {km('kinetspil')} км, "
            f"Болеславчик — {km('boleslav')}, Кам'яний Міст — {km('kammist')}, Синюхин Брід — {km('synbrid')}. Два останні в книзі ближчі (6 і 8 верст): "
            "давні селища, мабуть, стояли не там, де нинішні. Дороги, три балки й дальні луки проведено приблизно: книга каже «за третьою балкою, пів дня ходу» й «одинадцять верст». "
            "Русла Бугу, Синюхи й Кодими — сучасні; греблі й шістнадцять століть могли їх зсунути."
            f"{hz}Це світ Гайни: у Синюхин Брід він ходив до Оди з п'ятнадцяти (розд. 242), у Кінецьпіль — гнати худобу й по сіль. Чи бував далі сам — книга не каже; вважаємо, що ні [МОДЕЛЬ].</span>" + OSM +
            "</figcaption></figure>"
            + hryf(karta_reiks(geo), "Від села до Дністра", f"≈{km('dvir')} км по прямій, п'ять днів пішки")
            + legenda("misce", "pryp", "romb", "romb0", "such", "shliakh")
            + f"<b>Черняхівські пам'ятки</b>{spysok_pamiatok(geo, '2')}"
            + "Де стояв двір reiks, наука не знає. Ми поставили його на березі Дністра, при переправі, як у книзі. "
            "Найближче справжнє черняхівське поселення — Великий Молокиш, кілометрів за вісім на схід. Тож вірна околиця, а не точка. "
            "Шлях, переправу, броди й ночівлю теж поставили ми. Русла тут схематичні, похибка — кілька кілометрів."
            f"{hz}Гайна тут, наскільки відомо, не був [?]. Для нього це «де батько робив у вождя» (розд. 182) — п'ятнадцять років батькової відсутності, звідки той вертав восени.</span>" + OSM + "</figcaption></figure>"
            + hryf(plan_dvoru_reiks(), "Двір reiks — план з уяви", "за описами книги, не за розкопками, без масштабу")
            + "Довгі хати, комори, стайні й калабаня нижче стаєнь, криниця за двором, ≈40 зігнаних у таборі за огорожею, лозняк «ничиє» на тому березі, "
            "за гаєм — луг, де у квітні 367 стояв Вітімерів табір. Жодної резиденції готського вождя археологи досі не впізнали."
            "</figcaption></figure>"
            + hryf(karta_shliakh(geo), "Шлях Ансіли 360–362", "від Синюхи до Дунаю й Олту")
            + '<ol class="kzp">' + "".join(f"<li>{t}</li>" for *_, t in ZUPYNKY) + "</ol>"
            + legenda("pryp", "romb0", "shliakh")
            + "Шлях між зупинками проведено приблизно. Рамка — попередня карта, жовте коло — усе, що Гайна, наскільки відомо, бачив сам [МОДЕЛЬ]. "
            "Сині ромби — великі черняхівські могильники й Ольвія. Береги й русла схематичні."
            f"{hz}Для Гайни це «десь там, за Дністром». Батько ходив, бачив римський міст і навчився письма; синові він передав письмо й лічбу, але не дорогу.</span>" + OSM +
            "</figcaption></figure>" + de_ce_sohodni(geo))
    # місця, яких нема на картах навмисно: "atanarih" — напис «ТЕРВІНГИ», "olviya", "molokysh", "rashkiv", "yevtodiya" — ромби з pamiatky


if __name__ == "__main__":
    import sys
    geo = json.loads((KOR / "state/heohrafiya.json").read_text(encoding="utf-8"))
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/ans")
    out.mkdir(exist_ok=True, parents=True)
    for n, f in (("k1", karta_mistsevist), ("k2", karta_reiks), ("k3", karta_shliakh)):
        (out / f"{n}.svg").write_text(f(geo), encoding="utf-8")
    (out / "k2a.svg").write_text(plan_dvoru_reiks(), encoding="utf-8")
