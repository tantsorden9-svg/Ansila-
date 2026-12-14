"""Перекидок імені двору 13 (рецензія окремим агентом 14.12.2026, Ден: «Виправити все»).
Чому: Сунільда — та сама жінка роду росомонів, яку Германаріх ≈375 звелів розірвати кіньми (Йордан, Getica 129) —
у тому ж грейтунзькому світі й за десять років до 386: відома людина, для невістки з Болеславчика не годиться
(так само, як раніше перекинуто Вереку й Оптариса). Інші перекинуті 14.12 імена (Ідаріз, Усіґард, Сусаг, Зенон)
засвідчені в інших століттях і землях або звичайні — лишаються. Кидок — tools/imena.kyn, як у dod_dvory_imena3.py."""
import secrets, sys, random
sys.path.insert(0, "/home/claude/ansila-/tools")
import kydky_log, imena

seed = secrets.randbits(32)
r = random.Random(seed)
t = kydky_log.start()
print(f"=== Перекидок імені двору 13 (рецензія 14.12.2026); seed {seed} ===")
zab = imena.zaborona_z_danykh()
zab.add("Сунільда")
skh = {im for im, _, _ in imena.lyudy_v_danykh()} - {"Сунільда"}
k = imena.kyn(r, "ж", 362, "selo", vzhyti=(), zaborona=zab, skhozhi=skh)
print(f"двір 13: невістка з Болеславчика в Аудагісовому дворі — {k['imya']} ({imena.NAZVA[k['kultura']]}; нар. ≈362); було Сунільда")
kydky_log.finish(t)
