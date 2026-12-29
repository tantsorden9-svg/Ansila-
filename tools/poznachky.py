"""Слова й міри для сторінки двору: назви файлів і полів — людською мовою, тодішні міри — у кг, літрах, кілометрах.

Позначки [журнал …], [МОДЕЛЬ …], [?] з 29.12.2026 на сайті не показуються зовсім (Ден: «щоб текст був чистий») —
їх прибирає tools/chysto.py; у файлах вони лишаються."""
import re


# --- Службові слова → слова для читача (14.12.2026, перевірка сторінки двору: шляхи до файлів, назви полів і
# «МОДЕЛЬ» видно читачеві). У файлах лишається як є; міняється лише показ на сторінці двору.
_CHYT = (
    (re.compile(r"(?:\.\./)?journal/kydky\.md(?::\d+…?)?|журнал/kydky\.md(?::\d+…?)?"), "журнал кидків"),
    (re.compile(r"(?:journal/)?dod_[a-z_]+(?:\.py)?"), "журнал кидків"),
    (re.compile(r"(?:doslidzhennya/)?[a-z0-9-]+\.md(?:\s*§\s*[\d.а-яa-z]+)?\.?"), "дослідження"),
    (re.compile(r"(?:tools/)?yadro\.py|yadro-dani\.json(?:\s*→\s*\w+)?"), "рушій"),
    (re.compile(r"(?:tools/)?(?:rik|hospodarstvo|svit|arkush)\.py(?:\s+\S+)?"), "рушій"),
    (re.compile(r"\bselo\.komora\b"), "комора"),
    (re.compile(r"\bselo\.dilianky\b"), "ділянки села"),
    (re.compile(r"\bselo\b(?=\))"), "двір"),
    (re.compile(r"\bdakh_stiny\b"), "дах і стіни"),
    (re.compile(r"\bdvir_hayny\b"), "Гайнин двір"),
    (re.compile(r"\bdvory_rik\b"), "кидок дворів"),
    (re.compile(r"\b(?:mira_seredni|ruky_zhnyva|susheni_plody)\b"), "рушій"),
    (re.compile(r"(?<!\[)\bМОДЕЛЬ\b"), "оцінка"),
)


# слова, які чіпаємо лише у видимому тексті й підказках (data-z/n/q), не в класах та іконках
_SLOVA = (
    (re.compile(r"\bmayno(?:\s+[a-z_]+(?:\.[a-z_]+)*)?(?![a-z_])"), "стан двору"),
    (re.compile(r"\bkanon\b"), "канон книги"),
    (re.compile(r"\bmistsevist\b"), "опис місцевості"),
    (re.compile(r"\blyudy\b"), "люди"),
    (re.compile(r"\bsluzhba\b"), "служба"),
    (re.compile(r"(рушій|ділянки села|кидок)\.[a-z_][a-z_.0-9]*"), r"\1"),
    (re.compile(r"\bsvit\.(?=кидок)"), ""),
    (re.compile(r"рушій\s*→\s*рушій"), "рушій"),
    (re.compile(r"\bbazovi\b"), "базових"),
    (re.compile(r"\bslava\b"), "слава"),
    (re.compile(r"\bkanal:"), "збут:"),
    (re.compile(r"\bstan:"), "стан:"),
    (re.compile(r"«daie»"), "«дає»"),
    (re.compile(r"(журнал кидків»?)(,?\s*[\d.]*\s*)«?журнал кидків»?"), r"\1\2"),
    # 14.12.2026, рецензія: заміни вище подекуди давали «рушій (рушій)», «кидок кидок», «аркуш 386 §10б», «ВРХ»
    (re.compile(r"(рушій|кидок|журнал кидків|дослідження)\s*\(\1\)"), r"\1"),
    (re.compile(r"\b(кидок|рушій)\s+\1\b"), r"\1"),
    (re.compile(r"аркуша?\s+(\d{3})(?:\s*§\s*[\dа-яa-z]+(?:\.[\dа-яa-z]+)*)?"), r"кидки на \1 рік"),
    (re.compile(r"\bаркуш(?=[),;])"), "кидки"),
    (re.compile(r"молодняк ВРХ"), "телята й підтелки"),
    (re.compile(r"ВРХ-екв\.?"), "голів великої худоби"),
    (re.compile(r"\bВРХ\b"), "великої рогатої худоби"),
)
_VNUTR = re.compile(r"(\[[^\[\]]*)\[([^\[\]]*)\]")  # [МОДЕЛЬ; … [журнал …] …] → [МОДЕЛЬ; … (журнал …) …]
_ATR = re.compile(r'(data-[znq]=")([^"]*)(")')


def _slova(x):
    for rx, slovo in _SLOVA:
        x = rx.sub(slovo, x)
    while _VNUTR.search(x):
        x = _VNUTR.sub(r"\1(\2)", x)
    return x


def dlia_chytacha(s):
    """HTML сторінки → той самий HTML без шляхів до файлів і назв полів (і в тексті, і в підказках)."""
    if not s:
        return s
    for rx, slovo in _CHYT:
        s = rx.sub(slovo, s)
    out = []
    for part in re.split(r"(<(?:script|style)\b.*?</(?:script|style)>|<[^>]+>)", s, flags=re.S):
        if part.startswith("<script") or part.startswith("<style"):
            out.append(part)
        elif part.startswith("<"):
            out.append(_ATR.sub(lambda m: m.group(1) + _slova(m.group(2)) + m.group(3), part))
        else:
            out.append(_slova(part))
    return zvychni_miry("".join(out))


# --- Звичні міри для Дена (14.12.2026: «для мене хай буде в кг, грамах, літрах… а в самій книзі — як тоді міряли»).
# На сторінці двору біля кожної тодішньої міри — сучасна, з «≈», бо це оцінка моделі (doslidzhennya/yadro/yadro-dani.json
# → odynytsi; hospodarstvo-torhivlya.md §5.2). Розділи книги не чіпаємо.
def _such_z_danykh():
    """Одна таблиця переведення — state/mayno.json → odynytsi (pravyla.md §0є): 4-та клітинка «≈45 кг»."""
    import json, pathlib
    m = json.loads((pathlib.Path(__file__).resolve().parent.parent / "state" / "mayno.json").read_text(encoding="utf-8"))
    klyuch = {"міра солі": "міра_солі", "головка сиру": "головка", "пів міри": None, "денарій": None}
    such = {}
    for r in m.get("odynytsi", []):
        if len(r) < 4:
            continue
        k = klyuch.get(r[0], r[0])
        mm = re.match(r"≈\s*(\d+(?:[.,]\d+)?)\s*(кг|л|км|м)\b", r[3])
        if k and mm:
            such[k] = (float(mm.group(1).replace(",", ".")), mm.group(2))
    return such


SUCH = _such_z_danykh()
_ODN = {"міри": "міра", "мір": "міра", "міра": "міра", "копиць": "копиця", "копиці": "копиця", "копиця": "копиця",
        "головок": "головка", "головки": "головка", "головка": "головка", "верст": "верста", "версти": "верста",
        "верста": "верста", "кроків": "крок", "кроки": "крок", "крок": "крок", "відра": "відро", "відер": "відро",
        "відро": "відро", "кадка": "кадка", "кадки": "кадка", "кадок": "кадка",
        "кошик": "кошик", "кошики": "кошик", "кошиків": "кошик",
        "в'язка": "в'язка", "в'язки": "в'язка", "в'язок": "в'язка", "в’язка": "в'язка", "в’язки": "в'язка", "в’язок": "в'язка",
        "в&#x27;язка": "в'язка", "в&#x27;язки": "в'язка", "в&#x27;язок": "в'язка",
        "горщик": "горщик", "горщики": "горщик", "горщиків": "горщик",
        "мішечок": "мішечок", "мішечки": "мішечок", "мішечків": "мішечок",
        "мішок": "мішок", "мішки": "мішок", "мішків": "мішок"}
_N = r"\d+(?:[.,]\d+)?(?:/\d+)?"
_MIRA = re.compile(r"(?<![\d/,.])(" + _N + r"(?:\s*[–-]\s*" + _N + r")?|пів)\s*("
                   + "|".join(sorted(_ODN, key=len, reverse=True)) + r")(?![а-яіїєґ'’])(?!\s*[(,]\s*≈)")


def _chyslo(t):
    if t == "пів":
        return 0.5
    if "/" in t:
        a, b = t.split("/")
        return float(a.replace(",", ".")) / float(b)
    return float(t.replace(",", "."))


def _okr(v):
    """Округлення до цілого «як у школі» (22,5 → 23), не банківське, як у round()."""
    return int(v + 0.5) if v >= 0 else -int(-v + 0.5)


def _format(v, u):
    if u == "кг" and v >= 1000:
        v, u = v / 1000, "т"
    if u == "м" and v >= 1000:
        v, u = v / 1000, "км"
    if u == "т":
        s = f"{v:.1f}" if v < 10 else f"{_okr(v):d}"
    elif v >= 100:
        s = f"{int(_okr(v / 5) * 5):d}"  # ≈518 кг — хибна точність; до 5 кг
    elif v < 10 and abs(v - _okr(v)) > 0.05:
        s = f"{v:.1f}"
    else:
        s = f"{_okr(v):d}"
    return s.replace(".", ",").replace(",0", "") if s.endswith(",0") else s.replace(".", ","), u


def suchasne(k, odn, k2=None):
    """k (або k–k2) одиниць тодішньої міри → «≈140 кг», «≈290–540 кг»."""
    f, u = SUCH[odn]
    if k2 is None:
        s, uu = _format(k * f, u)
        return f"≈{s} {uu}"
    s2, uu = _format(k2 * f, u)
    s1, u1 = _format(k * f, u)
    if u1 != uu:  # 0,6 т–1,4 т → у тоннах обидва
        s1 = f"{k * f / 1000:.1f}".replace(".", ",")
    return f"≈{s1}–{s2} {uu}"


def zvychni_miry(s):
    """Після «3,11 міри», «36 копиць», «20 верст», «100 кроків» — сучасна міра (лише в тексті, не в тегах).
    Поза дужками — «(≈140 кг)», усередині дужок — «, ≈140 кг», щоб не було дужок у дужках.
    Сіль шукаємо і в сусідніх тегах: у коморі «сіль» і «0,6 міри» — різні клітинки."""
    out, bufer, bez = [], "", False
    for part in re.split(r"(<[^>]+>)", s):
        if part.startswith("<"):
            out.append(part)
            if "data-bezmir" in part:  # таблиця «Міри» сама каже звичну міру в 4-й колонці
                bez = True
            elif bez and part.startswith("</table"):
                bez = False
            if re.match(r"</?(?:button|td|tr|li|p|div)\b", part):
                bufer += " ¶ "
            continue
        if bez:
            out.append(part)
            continue
        def rep(m, part=part):
            odn = _ODN[m.group(2)]
            pered = (bufer + part[:m.start()])[-16:]
            pislia = part[m.end():m.end() + 8]
            if re.search(r"км\s*≈\s*$", pered):  # підпис масштабу «10 км ≈ 9 верст» — км уже є
                return m.group(0)
            if odn == "міра" and (re.match(r"\s*сол", pislia) or re.search(r"(сіль|солі)[^¶]{0,4}$", pered)):
                odn = "міра_солі"
            try:
                ch = re.split(r"\s*[–-]\s*", m.group(1))
                k2 = _chyslo(ch[1]) if len(ch) > 1 else None
                su = suchasne(_chyslo(ch[0]), odn, k2)
            except (ValueError, KeyError, ZeroDivisionError):
                return m.group(0)
            ryadok = (bufer + part[:m.start()]).rsplit("¶", 1)[-1]
            v_duzhkah = ryadok.count("(") > ryadok.count(")")
            return f"{m.group(0)}, {su}" if v_duzhkah else f"{m.group(0)} ({su})"
        nove = _MIRA.sub(rep, part)
        out.append(nove)
        bufer = (bufer + part)[-200:]
    return "".join(out)
