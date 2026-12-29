"""Чистий текст для сайту (Ден, 29.12.2026: «щоб для тебе вони були в коді, а мені не показувалось; щоб текст був чистий»).

У файлах (state/, journal/, розділи) позначки, кидки, рахунок рушія й історія чисел лишаються — з них рахують рушії й
перевіряють. Сюди текст приходить лише перед показом: звідси виходять тільки слова, які читає людина.

  tekst("вер. 388: віддано [журнал 266]; раніше: кидок 0.4 …")  → "вер. 388: віддано"
  storinka(html)   → те саме в кожному тексті сторінки й у шторках (data-z/q/n, title); малюнки не чіпає
  SLUZHBOVE        → за чим впізнати службове; ним же перевіряє testy/test_chysto.py
"""
import html as _h
import re

# службове: з чого взято число, хто кинув, який файл, — читачеві не потрібне
SLUZHBOVE = re.compile(
    r"кид(?:ок|к[уиао]|ком|ків|ками)\b|кинуто|журнал|рушій|рушія|\bseed\b|\b\w+\.(?:py|md|json)\b|\bstate/|\bselo\.|yadro|kanon|канон\w*\b"
    r"|МОДЕЛЬ|ПРИПУЩЕНН|\bоцінка\b|запис до|\bзаписано\b|цикл(?:у|и|ом)?\s+\d|\bцикл\b|аркуш|дослідження|\bдод\.|vhidni|лагодин|\bбал[иу]?\b"
    r"|\d\d\.\d\d\.20\d\d|людино-д|л-д\b|м³ на|\bкн(?:ига|изі) (?:не|про|мовчить)|за книгою|випадок пори|не записан|дописується|книг\w+ [^;.]{0,20}не (?:каже|згад)|зсунуто|×\s*\d|\d − \d|^\s*скільки\s*$|рішення пори|перечитано|стартов", re.I)
_ISTORIIA = re.compile(r"^\s*(?:раніше|давніше|було \d|запис до|рахунок рушія)", re.I)
_DUZHKY = re.compile(r"\s*\(([^()]*)\)")
_KUTNI = re.compile(r"\s*`?\[[^\[\]\n<>]*\](?!\()`?")
_ROZD = re.compile(r"\s*[,—–-]?\s*\b(?:журнал\w*\s+)?розд(?:іли?|\.)\s*\d+(?:\s*[–,-]\s*\d+)*")
_SKOR = r"(?:січ|лют|бер|квіт|трав|черв|лип|серп|вер|жовт|лист|груд|поч|кін|сер|див|нар|пом|ур|р|с|м|ст|обл|пд|пн|зх|сх|тис|е|св|ім)"
_RECHENNIA = re.compile(r"(?<!\b" + r")(?<!\b".join(("січ", "лют", "бер", "квіт", "трав", "черв", "лип", "серп", "вер", "жовт", "лист", "груд",
                        "поч", "кін", "сер", "див", "нар", "ур", "р", "с", "м", "ст", "обл", "пд", "пн", "зх", "сх", "е")) + r")\.\s+(?=[«А-ЯІЇЄҐ])")


def bez_poznachok(t):
    """[МОДЕЛЬ …], [журнал 266], [?] — геть, і вкладені теж; «[…]» у цитаті лишається."""
    t = t.replace("[…]", "\x01").replace("[...]", "\x01")
    while _KUTNI.search(t):
        t = _KUTNI.sub("", t)
    return t.replace("\x01", "[…]")


def _chastyny(t, rozd=";"):
    """Поділ за «;», але не всередині дужок і лапок-ялинок."""
    out, hlyb, buf = [], 0, ""
    for c in t:
        hlyb += (c in "(«") - (c in ")»")
        if c == rozd and hlyb <= 0:
            out.append(buf)
            buf, hlyb = "", 0
        else:
            buf += c
    return out + [buf]


def _okhain(t):
    t = re.sub(r"≈\s*(?=[\d¼½¾⅓⅔])", "\x02", t.replace("«≈»", "\x05"))
    t = t.replace("≈", "").replace("⚄", "")
    t = re.sub(r"(?<=[(,/–])(\s?)\x02", r"\1", t).replace("\x02", "близько ")
    t = re.sub(r"\(\s*[,;:—–-]*\s*\)", "", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\s+([,.;:!?)])", r"\1", t)
    t = re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", t)
    t = re.sub(r"\.{2}(?!\.)", ".", t)
    t = re.sub(r"[:,;—–-]\s*\.", ".", t).replace("\x05", "«≈»")
    return t


def _riadok(t):
    m = re.match(r"(\s*(?:•\s*)?)(.*?)(\s*)$", t, re.S)
    pered, t, pislia = m.groups()
    t = bez_poznachok(t).replace("**", "").replace("`", "")
    while True:
        n = _DUZHKY.sub(lambda m: "" if SLUZHBOVE.search(m[1]) or re.match(r"\s*(?:розд|ім'я —|картка|OpenStreetMap)", m[1]) else m[0].replace("(", "\x03").replace(")", "\x04"), t)
        if n == t:
            break
        t = n
    t = _ROZD.sub("", t.replace("\x03", "(").replace("\x04", ")"))
    lysh = []
    for ch in _chastyny(t):
        if _ISTORIIA.match(ch):
            break
        re_ = [r for r in _RECHENNIA.split(ch) if not SLUZHBOVE.search(r)]
        ch = ". ".join(r.strip() for r in re_ if r.strip())
        if ch.strip(" .,—–-:"):
            lysh.append(ch.strip())
    t = _okhain("; ".join(lysh)).strip(" ;,—–")
    return pered, t, pislia


def tekst(t, velyka_=False):
    """Текст із state/ → текст для читача (порожній рядок, коли в ньому було лише службове)."""
    out = []
    for r in str(t).split("\n"):
        p, s, _ = _riadok(r)
        if s:
            out.append((p if "•" in p else "") + s)
        elif not r.strip():
            out.append("")
    # заголовок («Риси:»), під яким нічого не лишилось, — теж геть
    lysh = []
    for i, r in enumerate(out):
        if re.fullmatch(r"[^•]{1,40}:", r) and not (i + 1 < len(out) and out[i + 1]):
            continue
        lysh.append(r)
    return velyka(re.sub(r"\n{3,}", "\n\n", "\n".join(lysh)).strip()) if velyka_ else re.sub(r"\n{3,}", "\n\n", "\n".join(lysh)).strip()


_ATR = re.compile(r'((?:data-[znq]|title|aria-label)=")([^"]*)(")')
_SHMAT = re.compile(r"(<svg\b.*?</svg>|<(?:script|style)\b.*?</(?:script|style)>|<[^>]+>)", re.S)
_TEH = re.compile(r"<[^>]+>")


def _atr(m):
    return m[1] + _h.escape(tekst(_h.unescape(m[2]), velyka_=m[1].startswith("data-z")), quote=True) + m[3]


def storinka(s):
    """Кожен текст і кожна шторка сторінки — через tekst(); усередині <svg> — лише підписи для шторок."""
    out = []
    for p in _SHMAT.split(s or ""):
        if p.startswith(("<script", "<style")):
            out.append(p)
        elif p.startswith("<svg"):
            p = _TEH.sub(lambda m: _ATR.sub(_atr, m[0]), p)
            out.append(re.sub(r">([^<]*≈[^<]*)<", lambda m: ">" + re.sub(r"≈\s*", "", m[1]) + "<", p))  # приблизне на карті — пунктиром
        elif p.startswith("<"):
            out.append(_ATR.sub(_atr, p) if "data-z=\"-\"" not in p and "data-z=\"+\"" not in p else p)
        elif p.strip():
            a, t, b = re.match(r"(\s*)(.*?)(\s*)$", p, re.S).groups()
            u = _h.unescape(t)
            m = re.match(r"^([—–:;,.·+]\s*)(.*)$", u, re.S)   # « — текст» після жирного імені: розділовий лишається
            z, u = m.groups() if m else ("", u)
            c = _riadok(u)[1] if re.search(r"\w", u) else bez_poznachok(u)
            if u.endswith(":") and c and not c.endswith(":"):
                c += ":"
            out.append(a + (_h.escape(z + c, quote=False) if c or not re.search(r"\w", u) else "") + b)
        else:
            out.append(p)
    return "".join(out)


def velyka(t):
    """Перша літера — велика (примітка на картці — це речення)."""
    return re.sub(r"^(\W*)([а-яіїєґ])", lambda m: m[1] + m[2].upper(), t, count=1)


_FAIL = re.compile(r"\s*\((?:<code>|`)[^`<>()]*\.(?:md|json)(?:</code>|`)[^()]*\)|\s*[—–-]?\s*(?:<code>|`)[^`<>]*\.(?:md|json)(?:</code>|`)(?:\s*§\s*\d+)?")
_BLOK = re.compile(r"</?(?:li|p|td|th|h\d|div|br)\b")


_TABL = re.compile(r"(?:<div class=\"tw\">\s*)?<table\b(?:(?!</table>).)*?на кінець пори(?:(?!</table>).)*</table>(?:\s*</div>)?", re.S)


# розділи 1–217: блок «Пам'ять стану» (останній у розділі — самі числа), бал здоров'я й нумерація заголовків — робоче
_PAMIAT = re.compile(r"<h3\b[^>]*>[^<]*ПАМ.ЯТЬ СТАНУ[^<]*</h3>.*\Z", re.S | re.I)
_BAL = re.compile(r"\s*Здоров.я \d+/10[^.<]*\.?")
_NOMER = re.compile(r"(<h3\b[^>]*>)\s*\d+\.\s*([^<]+?)(?=</h3>)")


def _zah(m):
    t = re.sub(r"\s+ЦИКЛУ$", "", m[2].strip(), flags=re.I)
    return m[1] + (t[:1] + t[1:].lower() if t.isupper() else t)


def rozdil(s):
    """Розділ книги: прибрати позначки в дужках і назви файлів із коментаря; самі слова не чіпає."""
    if not s:
        return s
    s = _NOMER.sub(_zah, _BAL.sub("", _PAMIAT.sub("", s)))
    s = _TABL.sub("", s)  # таблиця рушія в кінці пори — для звірки (tools/check.py), не для читання
    s = _FAIL.sub("", s).replace("ПРИПУЩЕННЯ", "припущення").replace("МОДЕЛЬ", "оцінка") if "`" in s or ".md" in s or "МОДЕЛЬ" in s or "ПРИПУЩ" in s else s
    out, start = [], True
    for p in re.split(r"(<[^>]+>)", s):
        if p.startswith("<"):
            start = start or bool(_BLOK.match(p))
            out.append(p)
            continue
        n = bez_poznachok(p)
        if n != p:
            n = re.sub(r"\(\s*\)", "", re.sub(r"[ \t]+([,.;:!?])(?!\.)", r"\1", n))
            n = re.sub(r"\s*[—–:,;]\s*\.", ".", n)
        if start:
            n = re.sub(r"^\s*[:;,.]\s*(?=\w)", "", n)
            n = n.lstrip() if n != p and not p[:1].isspace() else n
        start = start and not n.strip()
        out.append(n)
    return re.sub(r"<(code|em|strong)>\s*</\1>", "", "".join(out))
