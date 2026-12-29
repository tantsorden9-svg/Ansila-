"""Єдиний читач числа з рядка стану («≈1,28 міра», «1/2 міри», «≈пів міри», «-0,2»). Ним читають усі інструменти:
досі кожен мав свого, і «пів міри» було то 0,5, то 0, то «нема» (розбір 29.12.2026, П14)."""
import re

_CH = r"\d+(?:[.,]\d+)?"
SLOVA = {"½": 0.5, "¼": 0.25, "¾": 0.75, "пів": 0.5, "півтора": 1.5, "півтори": 1.5, "чверть": 0.25}
_POCH = re.compile(rf"\s*≈?\s*([-−])?\s*({_CH})(?!\d|\s*р\.|\s*рік|\s*року)")


def chyslo(s):
    """Число або None. На початку рядка — кількість (зі знаком, будь-яка величина); далі в тексті перше число,
    крім цілих 300–2100: це рік («з літа 383»)."""
    if isinstance(s, (int, float)) and not isinstance(s, bool):
        return float(s)
    s = str(s)
    d = re.match(r"\s*≈?\s*(\d+)\s*/\s*(\d+)\b", s)
    if d and int(d.group(2)):
        return int(d.group(1)) / int(d.group(2))
    d = re.match(r"\s*≈?\s*([-−]?)\s*(½|¼|¾|півтор[аи]\b|пів\b|чверть\b)", s)
    if d:
        return SLOVA[d.group(2)] * (-1 if d.group(1) else 1)
    d = _POCH.match(s)
    if d:
        x = float(d.group(2).replace(",", "."))
        return -x if d.group(1) else x
    for d in re.finditer(_CH, s):
        t = d.group(0)
        x = float(t.replace(",", "."))
        if not (t.isdigit() and 300 <= x <= 2100):
            return x
    return next((v for k, v in SLOVA.items() if k in "½¼¾" and k in s), None)
