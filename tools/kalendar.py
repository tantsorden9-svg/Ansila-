"""Спільний календар симуляції — одне місце для правил, які раніше повторювались у кількох інструментах.

vik(nar, mis_nar, rik, mis=None) — вік за правилом канону (state/kanon.md): рік додається в березні;
хто народився після березня, у рік народження має 0, далі — на рік менше від «рік − nar».
mis — місяць, на який рахувати: до березня (1–2) ще не додали. Без mis — вік з березня року rik
(так рахують check.py, аркуш і рушій здоров'я).
"""


def vik(nar, mis_nar, rik, mis=None):
    if not isinstance(nar, int):
        return None
    v = rik - nar
    if (mis_nar or 1) > 3:
        v -= 1
    if mis is not None and mis < 3:
        v -= 1
    return max(v, 0)
