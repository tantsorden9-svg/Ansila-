// ═══ РУШІЙ ГРИ «Ансіла» ═══
// Кидок року — перенесено з tools/rik.py, tools/hospodarstvo.py, tools/shlyakh.py, tools/svit.py.
// Таблиці й імовірності — з DATA.tabl (зібрано з цих скриптів у build_gra.py). Що додано рушієм понад
// скрипти — у M (моделі) з позначкою [МОДЕЛЬ]; ці числа показано гравцеві в «Як рахує гра».
// Зерно тримаємо в десятих частках міри (ціле число), щоб не було похибки дробів.

const T = DATA.tabl;

// ── Моделі рушія: числа, яких нема в скриптах, але без яких гра не порахує рік ──
const M = {
  moloko_na_korovu10: 5,    // корова дає молока й сиру на пів міри хліба на рік [МОДЕЛЬ]
  ryba10: 10,               // верші й риба — міра на рік, якщо верші є [МОДЕЛЬ]
  vivtsia_na_mjaso10: 5,    // вівця під ніж — пів міри їжі [МОДЕЛЬ]
  sino_odynyts: 15,         // 40 копиць сіна держать ≈15 голів великої худоби (вівця = 0,2; молодняк = 0,5) [МОДЕЛЬ]
  zyma_zahybel: 0.5,        // понад сіно — кожна зайва голова гине взимку з імовірністю 0,5 [МОДЕЛЬ]
  holod_smert: 0.10,        // голодний рік: малим (до 5) і старим (від 60) — ще кидок смерті 0,1 [МОДЕЛЬ]
  vahitnist: 0.35,          // заміжня жінка 16–42 при живому чоловікові — дитина за рік [МОДЕЛЬ]
  smert_u_polohah: 0.03,    // смерть матері в пологах [МОДЕЛЬ; вузол — pravyla.md]
  nemovlia_smert: 0.15,     // немовля не доживає першої зими — понад звичайний кидок [МОДЕЛЬ; Лісові Гринівці: діти до 2 р. — третина поховань, istoriya.md 2.4]
  danyna_chastka: 0.2,      // данина гунам — п'ята частина овець (не менше двох) [МОДЕЛЬ]
  balka_znaishly: 0.4,      // худобу в балці знайшли [МОДЕЛЬ]
  vykup_hlopcia: 2,         // відкупити хлопця від походу — 2 денарії [МОДЕЛЬ]
  pohid_vertaietsia: 0.5,   // узятий у похід вертається наступного року [МОДЕЛЬ]
  utikachi_zyma10: 20,      // прийняти втікачів на зиму — 2 міри [МОДЕЛЬ]
  vykup_molodniak: 2,       // викуп за молоду — 2 голови молодняку [МОДЕЛЬ: «викуп худобою», vira.md §5]
  zhertva_chastka: 1,       // частка двору в складчину — 1 вівця [МОДЕЛЬ: складчина з 357, vira.md §5]
  telytsia_v_korovy: 1,     // щороку 1 телиця з молодняку стає коровою, поки корів менше 4 [МОДЕЛЬ]
  robochi_baza: 3,          // база звозу (10 мір) — це двір із трьома робочими (Ансіла, Свануільда, Гайна, 382); звіз ∝ робочим 15–59 р., не більше 6 [МОДЕЛЬ]
  robochi_max: 6,
  psuvannia: 0.2,           // зерно понад річну потребу псується в ямі (миші, волога) — п'ята частина за рік [МОДЕЛЬ]
};

// Шлях героя: ваги з tools/shlyakh.py (rik_)
const SHLYAKH_VAGY = [
  ["tysha", "тиша — рік без зміни щабля", 45, null],
  ["nahoda", "нагода — можна піднятися на щабель або взяти нове", 20, null],
  ["udar", "удар — втрата щабля чи майна", 15, "holod"],
  ["viina", "війна чи набір торкається героя чи близьких", 6, "viina"],
  ["rushyty", "змушений рушити: втеча, переселення", 3, "vtecha"],
  ["povorot", "поворот — зміна самого шляху", 8, null],
  ["slava", "сором чи слава — громада змінює погляд на героя", 8, null],
];

// Імена для дітей, що народяться в грі: готські за складом, як у селі (Гайна, Райла, Сваніла, Гундіс, Ауділа…).
// Конкретних імен саме цього села в джерелах нема — [МОДЕЛЬ]. Ім'я дають після першої зими (vira.md §5).
const IMENA = {
  ч: ["Гунтаріс", "Ваккіс", "Фріділа", "Ансемунд", "Сватіла", "Агіла", "Валіс", "Гайзеріх", "Ранісвінт", "Туділа", "Ейріх", "Ортвін", "Бадвіла", "Сігіла", "Аудіс", "Гільдіс"],
  ж: ["Гунтільда", "Аудефледа", "Сванегільда", "Ранільда", "Валія", "Тейда", "Фрідегунда", "Ейлія", "Аміла", "Гізела", "Вінібалда", "Бадегунда", "Сігія", "Ранніла", "Аудала"],
};

// ── Випадковість: mulberry32 із зерном у стані (щоб рік можна було відтворити й перевірити) ──
function rnd(S) {
  let a = (S.rng = (S.rng + 0x6D2B79F5) | 0);
  let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
const tak = (S, p) => rnd(S) < p;
const randint = (S, a, b) => a + Math.floor(rnd(S) * (b - a + 1));
const vyb = (S, arr) => arr[Math.floor(rnd(S) * arr.length)];
function vybVagy(S, tabl) { // [[що, вага], …]
  const sum = tabl.reduce((s, x) => s + x[1], 0);
  let r = rnd(S) * sum;
  for (const x of tabl) { if ((r -= x[1]) < 0) return x[0]; }
  return tabl[tabl.length - 1][0];
}
function vybirka(S, arr, n) { const a = arr.slice(), out = []; while (a.length && out.length < n) out.push(a.splice(Math.floor(rnd(S) * a.length), 1)[0]); return out; }

// ── Люди ──
const vik = (p, rik) => Math.max(rik - p.nar - ((p.mis || 1) > 3 ? 1 : 0), 0);
const zhyvyi = (p, rik) => !(p.pom && p.pom <= rik) && p.nar <= rik;
function shansSmerti(v) { // tools/svit.py shans_smerti
  if (v === null || v === undefined) return 0.02;
  if (v < 5) return 0.06;
  if (v < 50) return 0.015;
  if (v < 60) return 0.04;
  return 0.08;
}
const osoba = (S, id) => S.lyudy.find(p => p.id === id);
const zhyve = (S, id) => { const p = osoba(S, id); return !!(p && !p.pom); };
const zhyvaNazva = (S, imya, R) => { const p = osoba(S, imya); if (p) return zhyvyi(p, R); const b = S.bez_viku.find(x => x.imya === imya); return !(b && b.mertvyi); };
const geroi = S => osoba(S, S.geroi);
const domashni = (S, rik) => S.lyudy.filter(p => p.u_dvori && zhyvyi(p, rik) && !p.v_pokhodi);
const dushi = (S, rik) => domashni(S, rik).length;
const robochi = (S, rik) => domashni(S, rik).filter(p => vik(p, rik) >= 15 && vik(p, rik) < 60).length;

function novyiStan(seed) {
  const P = JSON.parse(JSON.stringify(DATA.pochatok));
  const S = {
    versiia: 1, seed: seed >>> 0, rng: seed | 0, rik: P.rik + 1, kat: P.kat, geroi: P.geroi,
    lyudy: P.lyudy, bez_viku: P.bez_viku, dvir: P.dvir, dvir_hayny: P.dvir_hayny,
    stosunky: P.stosunky, shlyakh: { id: P.shlyakh.id || "hospodar", shchabel: 2 },
    urozhai_istoriia: ["середній", "середній", P.kat], // останні категорії (довідково)
    visti: {},              // рік події → дійшла (true)
    roky: [],               // зіграні роки: запис, кидки, рішення
    potochnyi: null,        // кидок поточного року до рішень
    spadok: null,           // коли герой помер — кандидати
    kinets: null,
    porushennia: [],
  };
  // зерно: у десятих мір
  S.dvir.zerno10 = Math.round((S.dvir.zerno || 0) * 10); delete S.dvir.zerno;
  S.dvir.syr = S.dvir.syr || 0;
  return S;
}

// ── Епоха (tools/shlyakh.py) ──
function epokha(rik) { return DATA.shlyakhy.find(e => e.vid <= rik && rik < e.do) || DATA.shlyakhy[DATA.shlyakhy.length - 1]; }
function tyskEpokhy(rik) {
  const k = { viina: 1, holod: 1, vtecha: 1 }, opys = [];
  for (const t of epokha(rik).tysk || []) if (t.vid <= rik && rik <= t.do) { opys.push(t.shcho); for (const x in k) k[x] *= (t[x] || 1); }
  return { k, opys };
}

// ── Худоба: «голови» на сіно ──
const odynytsi = d => d.korovy + d.voly + d.molodniak * 0.5 + d.vivci * 0.2;

// ═══ 1. ПОЧАТОК РОКУ: усі кидки (як аркуш rik.py), потім рішення ═══
function pochatyRik(S) {
  const R = S.rik, n = R - 1, d = S.dvir, K = { rik: R };
  // 1. Звіз і господарство (hospodarstvo.rik з уже відомою категорією)
  const ur = T.urozhai.find(u => u[0] === S.kat);
  K.kat_zvozu = S.kat;
  const rob = Math.max(1, Math.min(M.robochi_max, robochi(S, n)));
  K.robochi = rob;
  K.zviz10 = Math.round(T.baza * ur[1] * (rob / M.robochi_baza) * (0.85 + rnd(S) * 0.3) * 10);
  let tel = 0; for (let i = 0; i < d.korovy; i++) if (tak(S, 0.7)) tel++;
  let tel_pom = 0; for (let i = 0; i < tel; i++) if (tak(S, 0.15)) tel_pom++;
  let yag = 0; for (let i = 0; i < d.vivci; i++) if (tak(S, 0.85)) yag += 1 + (tak(S, 0.2) ? 1 : 0);
  let yag_pom = 0; for (let i = 0; i < yag; i++) if (tak(S, 0.2)) yag_pom++;
  K.tel = tel; K.tel_pom = tel_pom; K.yag = yag; K.yag_pom = yag_pom;
  K.lykho = {
    vovky: tak(S, 0.25) ? randint(S, 1, 3) : 0,
    padizh: tak(S, 0.10),
    zlodii: tak(S, 0.08),
    pozhezha: tak(S, 0.05),
    myshi10: tak(S, 0.15) ? randint(S, 5, 10) : 0,
  };
  K.prybutok = {
    syr: tak(S, 0.5), prodaly: tak(S, 0.3), promysel10: tak(S, 0.2) ? randint(S, 10, 20) : 0, dar: tak(S, 0.1),
  };
  // 2. Урожай нового року (ваги — hospodarstvo.UROZHAI; правила «не три добрі поспіль» у рушії книги вже нема)
  const nov = vybVagy(S, T.urozhai.map(u => [u[0], u[2]]));
  K.kat_novyi = nov;
  K.prychyna = (nov === "поганий" || nov === "провал") ? vyb(S, T.prychyna) : null;
  // 3. Погода (у грі — підігнана під причину поганого врожаю; у книзі навпаки: урожай з погоди, tools/rik.py)
  K.pohoda = {};
  for (const pora of ["осінь", "зима", "весна", "літо"]) K.pohoda[pora] = vybVagy(S, T.pohoda[pora]);
  if (K.prychyna) {
    if (K.prychyna.startsWith("суховій")) K.pohoda["літо"] = "суховій зі сходу";
    if (K.prychyna.startsWith("град")) K.pohoda["літо"] = "грози з градом";
    if (K.prychyna.startsWith("заморозок")) K.pohoda["весна"] = "пізня, заморозок у квітні";
    if (K.prychyna.startsWith("вимокання")) K.pohoda["літо"] = "дощі в жнива — зерно проросло в полукіпках";
  }
  // 4. Природа
  K.pryroda = {};
  for (const pora of ["осінь", "зима", "весна", "літо"]) K.pryroda[pora] = vyb(S, T.pryroda[pora]);
  // 5. Віра
  K.znak = vybVagy(S, T.znaky);
  K.obriad = vybVagy(S, T.obriady);
  // 6. Історія: тло епохи й тиск, події з вістями
  K.tlo = null; K.tysk = {};
  for (const f of DATA.khronika.fon) if (f.vid <= R && R < f.do) {
    K.tlo = { shcho: f.shcho, pevnist: f.pevnist };
    for (const [shcho, p] of Object.entries(f.tysk)) K.tysk[shcho] = tak(S, p);
  }
  K.podii = [];
  for (const e of DATA.khronika.roky) if (n - 2 <= e.rik && e.rik <= R) {
    const [kanal, p, koly] = e.dokhodyt;
    const vzhe = !!S.visti[e.rik];
    const mozhe = /того ж року/.test(koly) ? e.rik <= R : e.rik < R;
    const doishla = !vzhe && mozhe && tak(S, p);
    if (doishla) S.visti[e.rik] = R;
    K.podii.push({ rik: e.rik, shcho: e.shcho, pevnist: e.pevnist, kanal, koly, doishla, vzhe, selo: e.selo });
  }
  // 7. Шлях героя
  const tk = tyskEpokhy(R);
  K.tysk_epokhy = tk.opys;
  K.shlyakh = vybVagy(S, SHLYAKH_VAGY.map(x => [x[0], x[2] * (x[3] ? tk.k[x[3]] : 1)]));
  // 8. Живий світ і смерть кожного (річна імовірність — svit.shans_smerti)
  K.smerti = []; K.svit = [];
  const pod = T.svit;
  const blyzki = [], daleki = [];
  for (const p of S.lyudy) {
    if (!zhyvyi(p, R)) continue;
    const v = p.pryblyzno === undefined && p.nar === undefined ? null : vik(p, R);
    if (tak(S, shansSmerti(v))) { K.smerti.push({ id: p.id, prychyna: "rik" }); continue; }
    if (p.u_dvori || p.grupa === "Родина Ансіли" || p.id === S.geroi) continue;
    (["Родина брата", "Село над гирлом Синюхи"].includes(p.grupa) ? blyzki : daleki).push(p.id);
  }
  for (const p of S.bez_viku) if (!p.mertvyi && !p.ne_osoba) {
    if (["Родина брата", "Село над гирлом Синюхи", "Родина Ансіли"].includes(p.grupa)) blyzki.push("bv:" + p.imya); else daleki.push("bv:" + p.imya);
  }
  const svitKydok = (id, blyzko) => {
    if (id.startsWith("bv:")) { const p = S.bez_viku.find(x => x.imya === id.slice(3)); if (tak(S, shansSmerti(null))) { p.mertvyi = true; p.pom = R; K.svit.push({ id, shcho: "ПОМИРАЄ", blyzko }); return; } }
    K.svit.push({ id, shcho: vybVagy(S, pod), blyzko });
  };
  for (const id of vybirka(S, blyzki, 5)) svitKydok(id, true);
  for (const id of vybirka(S, daleki, 2)) svitKydok(id, false);
  // 9. Двір: здоров'я кожного домашнього й близької рідні
  K.dvir = [];
  for (const p of S.lyudy) {
    if (!zhyvyi(p, R) || !(p.u_dvori || p.grupa === "Родина Ансіли") || K.smerti.some(s => s.id === p.id)) continue;
    let h = vybVagy(S, T.dvir);
    if (h.startsWith("старіє") && vik(p, R) < 45) h = "здоровий рік";
    K.dvir.push({ id: p.id, shcho: h });
  }
  // народження: заміжні жінки двору героя при живому чоловікові
  K.narodzhennia = [];
  for (const p of S.lyudy) {
    if (!zhyvyi(p, R) || p.stat !== "ж" || !p.podruzhzhia || !p.u_dvori) continue;
    const ch = osoba(S, p.podruzhzhia);
    const v = vik(p, R);
    if (!ch || !zhyvyi(ch, R) || ch.v_pokhodi || v < 16 || v > 42 || K.smerti.some(s => s.id === p.id)) continue;
    if (tak(S, M.vahitnist)) {
      const mis = randint(S, 1, 12);
      K.narodzhennia.push({ maty: p.id, stat: tak(S, 0.5) ? "ч" : "ж", mis, maty_pomerla: tak(S, M.smert_u_polohah), dytyna_pomerla: tak(S, M.nemovlia_smert) });
    }
  }
  // 10. Село
  K.selo = {}; for (const [shcho, p] of T.selo) K.selo[shcho] = tak(S, p);
  // 11. Стосунки: 2 пари між живими
  K.stosunky = [];
  const zhyvi_pary = S.stosunky.map((x, i) => i).filter(i => zhyvaNazva(S, S.stosunky[i].a, R) && zhyvaNazva(S, S.stosunky[i].b, R));
  for (const i of vybirka(S, zhyvi_pary, 2)) {
    const s = S.stosunky[i].s;
    const z = (-3 < s && s < 3) ? vyb(S, [-1, -1, 1, 1, 1]) : (s === 3 ? -1 : 1);
    K.stosunky.push({ i, z });
  }
  // Баланс їжі до рішень
  K.balans = balans(S, K);
  K.rishennia = rishennia(S, K);
  S.potochnyi = K;
  return K;
}

function balans(S, K) {
  const d = S.dvir, R = S.rik;
  const zapas10 = d.zerno10 + K.zviz10 - K.lykho.myshi10 + K.prybutok.promysel10;
  const moloko10 = d.korovy * M.moloko_na_korovu10;
  const ryba10 = d["verші"] > 0 ? M.ryba10 : 0;
  const potreba10 = dushi(S, R) * T.norma * 10;
  return { zapas10: Math.max(zapas10, 0), moloko10, ryba10, potreba10, defitsyt10: Math.max(potreba10 - zapas10 - moloko10 - ryba10, 0), nadlyshok10: Math.max(zapas10 + moloko10 + ryba10 - potreba10, 0) };
}

// ═══ 2. РІШЕННЯ РОКУ ═══
// Кожне рішення: {id, koly, pytannia, varianty:[{id, nazva, tsina}]}. Наслідки рахує zastosuvaty().
function rishennia(S, K) {
  const R = S.rik, d = S.dvir, out = [];
  const torg = !K.tysk["торг у Кінецьполі порожній — нема солі чи заліза"] && !K.tysk["торгу нема"];
  const pohanyi = K.kat_zvozu === "поганий" || K.kat_zvozu === "провал";
  // а) похорон близького
  const blyzki_smerti = K.smerti.filter(s => { const p = osoba(S, s.id); return p && p.u_dvori && !p.v_pokhodi && !p.bez_imeni && s.prychyna !== "nemovlia"; });
  for (const s of blyzki_smerti.slice(0, 1)) {
    const p = osoba(S, s.id);
    out.push({ id: "pokhoron", osoba: p.id, koly: "коли помре", pytannia: `${p.imya} помре цього року. Як ховати?`,
      varianty: [
        { id: "poklasty", nazva: "Покласти головою на північ, як у роді", tsina: "вівця на напутню їжу; горщик, гребінь у яму" },
        { id: "spalyty", nazva: "Спалити, попіл — у горщику", tsina: zhyve(S, "Свануільда") && p.id !== "Свануільда" ? "дрова й вівця; Свануільда проти — у роді кладуть" : "дрова й вівця; у роді кладуть" },
        { id: "skromno", nazva: "Покласти скромно, без вівці", tsina: "нічого з двору; люди скажуть — пожаліли для свого" },
      ] });
  }
  // б) данина гунам
  if ((K.tysk["данина гунам худобою/зерном"] || K.tysk["данина гунам"]) && d.vivci > 0) {
    const chastka = Math.min(d.vivci, Math.max(2, Math.round(d.vivci * M.danyna_chastka)));
    out.push({ id: "danyna", chastka, koly: "зима", pytannia: `Гуни беруть данину з дворів. З нас — ${chastka} ${vivts(chastka)}.`,
      varianty: [
        { id: "daty", nazva: `Дати ${chastka} ${vivtsZn(chastka)}`, tsina: `−${chastka} ${vivts(chastka)}` },
        { id: "balka", nazva: "Загнати отару в балку, дати мало", tsina: `знайдуть (≈${Math.round(M.balka_znaishly * 100)}%) — візьмуть удвічі й поб'ють` },
      ] });
  }
  // в) беруть юнаків
  const yunak = domashni(S, R).find(p => p.stat === "ч" && vik(p, R) >= 15 && vik(p, R) <= 35 && p.id !== S.geroi && !p.buv_u_pokhodi && !K.smerti.some(s => s.id === p.id));
  if (yunak && (K.tysk["беруть юнаків у похід"] || K.tysk["беруть чоловіків у далекий похід"])) {
    out.push({ id: "pokhid", osoba: yunak.id, koly: "весна", pytannia: `Гуни беруть хлопців у похід. З нашого двору — ${yunak.imya} (${vik(yunak, R)}).`,
      varianty: [
        { id: "vidpustyty", nazva: `Відпустити ${yunak.imya}`, tsina: "рук у полі менше; чи вернеться — як випаде" },
        { id: "vykupyty", nazva: `Відкупити за ${M.vykup_hlopcia} денарії`, tsina: `−${M.vykup_hlopcia} денарії`, ne: d.sriblo < M.vykup_hlopcia },
        { id: "skhovaty", nazva: "Сховати в плавнях", tsina: "знайдуть — візьмуть і його, і худобу" },
      ] });
  }
  // г) їжа: дефіцит
  const b = K.balans;
  if (b.defitsyt10 > 0) {
    const vivtsi_tsina = pohanyi ? [7, 4] : [8, 6]; // mayno.json → tsiny: 8 овець : 6 мір; 7 : 4 у голод
    out.push({ id: "yizha", koly: "зима", pytannia: `До нового хліба нестача — ${mir(b.defitsyt10)}. Чим закрити?`,
      varianty: [
        { id: "vivtsi", nazva: `Продати овець у Кінецьполі (${vivtsi_tsina[0]} овець : ${vivtsi_tsina[1]} мір)`, tsina: torg ? "вівці підуть" : "торг порожній — дадуть удвічі менше", ne: d.vivci < 2 },
        { id: "sriblo", nazva: "Відкопати срібло з-під стовпа (денарій : 2 міри)", tsina: `є ${d.sriblo} ${denar(d.sriblo)}`, ne: d.sriblo < 1 },
        { id: "rizaty", nazva: "Різати овець і пити молоко, сир — на обмін", tsina: "вівця під ніж ≈ пів міри [МОДЕЛЬ]; 4 сири : 2 міри" },
        { id: "pasy", nazva: "Затягти паси: жолуді, лобода, риба", tsina: "голодна весна — малі й старі можуть не пережити" },
      ] });
  }
  // д) втікачі
  if (K.tysk["утікачі просяться в село"]) {
    out.push({ id: "utikachi", koly: "осінь", pytannia: "Родина втікачів-гревтунгів проситься перезимувати в нас.",
      varianty: [
        { id: "pryiniaty", nazva: "Прийняти на зиму", tsina: `−${mir(M.utikachi_zyma10)} зерна; за них відповідаєш перед радою` },
        { id: "khlib", nazva: "Дати хліба й показати дорогу", tsina: "−пів міри" },
        { id: "vidmovyty", nazva: "Відмовити", tsina: zhyve(S, "Свануільда") ? "нічого з двору; Свануільда не схвалить" : "нічого з двору" },
      ] });
  }
  // е) шлюб удівця / неодруженого сина
  // є) дочка на виданні: іде в чужий двір із посагом (як Сваніла, лист. 381 — mayno.json)
  const dochka = domashni(S, R).find(p => p.stat === "ж" && !K.smerti.some(s => s.id === p.id) && !uShliubi(S, p, R) && !p.zamizh && vik(p, R) >= 16 && vik(p, R) <= 30 && p.id !== S.geroi && (p.batky || []).length);
  if (dochka && out.length < 3 && (K.selo["сватання або весілля в селі"] || tak(S, 0.3))) {
    out.push({ id: "dochka", osoba: dochka.id, koly: "осінь, після звозу", pytannia: `До ${dochka.imya} (${vik(dochka, R)}) сватаються.`,
      varianty: [
        { id: "selo", nazva: "Віддати в село, за сусідського сина", tsina: "посаг: телиця й 3 вівці; рук у дворі менше, рота теж", ne: d.molodniak < 1 || d.vivci < 3 },
        { id: "brid", nazva: "Віддати в Синюхин Брід, у більший рід", tsina: "посаг: телиця, 3 вівці й денарій", ne: d.molodniak < 1 || d.vivci < 3 || d.sriblo < 1 },
        { id: "ni", nazva: "Ще потримати вдома", tsina: "робочі руки лишаються; люди питатимуть, чого сидить" },
      ] });
  }
  const nezhonatyi = domashni(S, R).find(p => !K.smerti.some(s => s.id === p.id) && !uShliubi(S, p, R) && !p.zamizh && R - (p.vdivets || 0) >= 2 && vik(p, R) >= 18 && vik(p, R) <= 45 && (p.stat === "ч" || p.id === S.geroi));
  if (nezhonatyi && out.length < 3 && (nezhonatyi.id === S.geroi || K.selo["сватання або весілля в селі"] || tak(S, 0.3))) {
    const zhinka = nezhonatyi.stat === "ж";
    out.push({ id: "shliub", osoba: nezhonatyi.id, koly: "осінь, після звозу", pytannia: zhinka ? `${nezhonatyi.imya} без чоловіка. Брати приймака в двір?` : `${nezhonatyi.imya} без жінки. Сватати?`,
      varianty: zhinka ? [
        { id: "pryimak", nazva: "Узяти приймака — молодшого сина з бідного двору", tsina: "ще один рот; зате руки за ралом" },
        { id: "zhdaty", nazva: "Ще почекати", tsina: "рук у дворі не прибуде" },
      ] : [
        { id: "selo", nazva: "Сватати дівчину з села", tsina: `викуп — ${M.vykup_molodniak} голови молодняку [МОДЕЛЬ]`, ne: d.molodniak < M.vykup_molodniak },
        { id: "kinetspil", nazva: "Сватати в Кінецьполі, з багатшого двору", tsina: `викуп — ${M.vykup_molodniak} молодняку й корова [МОДЕЛЬ]`, ne: d.molodniak < M.vykup_molodniak || d.korovy < 2 },
        { id: "zhdaty", nazva: "Ще почекати", tsina: "рук у дворі не прибуде" },
      ] });
  }
  // є) сіно: худоби більше, ніж сіна
  const od = Math.round((odynytsi(d) + K.tel - K.tel_pom + (K.yag - K.yag_pom) * 0.2) * 10) / 10;
  if (od > M.sino_odynyts && out.length < 3) {
    const zaivi = Math.round((od - M.sino_odynyts) * 10) / 10;
    out.push({ id: "sino", koly: "жовтень, забій", pytannia: `Сіна на зиму — на ${M.sino_odynyts} голів, а худоби ≈${fmt1(od)}. Зайвого ≈${fmt1(zaivi)}.`,
      varianty: [
        { id: "biky", nazva: "Продати бичків у Кінецьполі (2 бички : денарій)", tsina: torg ? "молодняк — у срібло" : "торг порожній — не продаси", ne: !torg || d.molodniak < 2 },
        { id: "zabii", nazva: "Заколоти зайвих овець (дві лишити на розплід)", tsina: "м'ясо в їжу цієї зими; надлишок молодняку лишиться" , ne: d.vivci < 3 },
        { id: "ryzyk", nazva: "Лишити всіх — може, зима м'яка", tsina: `зайві голови гинуть з імовірністю ${M.zyma_zahybel}` },
      ] });
  }
  // ж) весняна жертва складчиною — щороку (vira.md §5)
  if (out.length < 3 && d.vivci > 0) {
    out.push({ id: "zhertva", koly: "весна, як зійде вода", pytannia: "Весняна жертва складчиною: від кожного двору — частка.",
      varianty: [
        { id: "daty", nazva: `Дати вівцю`, tsina: `−${M.zhertva_chastka} вівця; м'ясо їдять усі` },
        { id: "ne", nazva: "Цього разу не давати", tsina: zhyve(S, "Дагамунд") ? "громада запам'ятає; Дагамунд скаже над ямою" : "громада запам'ятає" },
      ] });
  }
  if (out.length < 2) {
    out.push({ id: "verші", koly: "зима", pytannia: "Зима довга. Чим зайняти руки?",
      varianty: [
        { id: "plesty", nazva: "Плести верші з лози", tsina: "+1 верша на весну" },
        { id: "rakhunok", nazva: "Перерахувати борги й межі на дощечці", tsina: "громада кличе «по число»" },
      ] });
  }
  const kryt = ["pokhoron", "yizha", "danyna", "pokhid", "utikachi"];
  const a = out.filter(x => kryt.includes(x.id)), b2 = out.filter(x => !kryt.includes(x.id));
  return a.concat(b2.slice(0, Math.max(0, 3 - a.length)));
}

// ═══ 3. КІНЕЦЬ РОКУ: застосувати кидки й рішення ═══
function zavershytyRik(S, vybory) {
  const K = S.potochnyi, R = S.rik, d = S.dvir, Z = { podii: [], vtraty: [], prybulo: [] }; // Z — факти року для тексту
  // рішення: лише з запропонованих і дозволених; що вже не по кишені — не відбувається (Z.ne_vyishlo)
  vybory = Object.assign({}, vybory);
  for (const r of K.rishennia) {
    const o = r.varianty.find(x => x.id === vybory[r.id]);
    if (!o || o.ne) vybory[r.id] = (r.varianty.find(x => !x.ne) || r.varianty[r.varianty.length - 1]).id;
  }
  for (const k of Object.keys(vybory)) if (!K.rishennia.some(r => r.id === k)) delete vybory[k];
  const v = id => vybory[id];
  Z.vybory = vybory; Z.ne_vyishlo = [];
  // звіз
  d.zerno10 += K.zviz10;
  Z.zviz10 = K.zviz10;
  // худоба: приплід, втрати
  d.molodniak += K.tel - K.tel_pom;
  d.vivci += K.yag - K.yag_pom;
  if (K.lykho.vovky) { const x = Math.min(K.lykho.vovky, d.vivci); d.vivci -= x; Z.vovky = x; }
  if (K.lykho.padizh) { if (d.molodniak > 0) { d.molodniak--; Z.padizh = "молодняк"; } else if (d.korovy > 0) { d.korovy--; Z.padizh = "корова"; } }
  if (K.lykho.myshi10) { const x = Math.min(K.lykho.myshi10, d.zerno10); d.zerno10 -= x; Z.myshi10 = x; }
  if (K.lykho.zlodii) { if (d.kury > 0) { d.kury--; Z.zlodii = "курка"; } }
  if (K.lykho.pozhezha) { const x = Math.min(10, d.zerno10); d.zerno10 -= x; Z.pozhezha = x; } // пожежа повітки: −1 міра [МОДЕЛЬ]
  if (K.prybutok.promysel10) { d.zerno10 += K.prybutok.promysel10; Z.promysel10 = K.prybutok.promysel10; }
  if (K.prybutok.dar) { d.sriblo += 1; Z.dar = true; } // «дар/плата — річ або срібло» (hospodarstvo.py): +1 денарій [МОДЕЛЬ]
  const torg = !K.tysk["торг у Кінецьполі порожній — нема солі чи заліза"] && !K.tysk["торгу нема"];

  // данина
  if (v("danyna")) {
    const chastka = K.rishennia.find(x => x.id === "danyna").chastka;
    if (v("danyna") === "daty") { const x = Math.min(chastka, d.vivci); d.vivci -= x; Z.danyna = { dav: x }; }
    else {
      if (tak(S, M.balka_znaishly)) { const x = Math.min(chastka * 2, d.vivci); d.vivci -= x; Z.danyna = { balka: true, znaishly: true, vziali: x }; zdorovia(S, S.geroi, -1); }
      else { const x = Math.min(1, d.vivci); d.vivci -= x; Z.danyna = { balka: true, znaishly: false, dav: x }; }
    }
  }
  if (K.tysk["грабіж перехожим загоном"]) { const x = Math.min(randint(S, 1, 3), d.vivci); d.vivci -= x; if (x) Z.hrabizh = x; }
  // похід
  if (v("pokhid")) {
    const r = S.potochnyi.rishennia.find(x => x.id === "pokhid"), p = osoba(S, r.osoba);
    if (v("pokhid") === "vidpustyty") { p.v_pokhodi = R; p.buv_u_pokhodi = true; Z.pokhid = { id: p.id, pishov: true }; }
    else if (v("pokhid") === "vykupyty" && d.sriblo >= M.vykup_hlopcia) { d.sriblo -= M.vykup_hlopcia; Z.pokhid = { id: p.id, vykup: M.vykup_hlopcia }; }
    else if (v("pokhid") === "vykupyty") { p.v_pokhodi = R; p.buv_u_pokhodi = true; Z.pokhid = { id: p.id, pishov: true }; Z.ne_vyishlo.push("vykup"); }
    else if (tak(S, M.balka_znaishly)) { p.v_pokhodi = R; p.buv_u_pokhodi = true; const x = Math.min(2, d.vivci); d.vivci -= x; Z.pokhid = { id: p.id, znaishly: true, vziali: x }; }
    else Z.pokhid = { id: p.id, skhovaly: true };
  }
  // повернення з походу
  for (const p of S.lyudy) if (p.v_pokhodi && p.v_pokhodi < R && zhyvyi(p, R) && !K.smerti.some(s => s.id === p.id)) { // хто цього року помре — помре в поході
    if (tak(S, M.pohid_vertaietsia)) { delete p.v_pokhodi; Z.vernuvsia = p.id; }
    else if (R - p.v_pokhodi >= 3) { p.pom = R; p.propav = true; p.prychyna = "propav"; Z.propav = p.id; const q = p.podruzhzhia && osoba(S, p.podruzhzhia); if (q) q.vdivets = R; } // три роки нема — кенотаф [МОДЕЛЬ]
  }
  // втікачі
  if (v("utikachi") === "pryiniaty") { const x = Math.min(M.utikachi_zyma10, d.zerno10); d.zerno10 -= x; Z.utikachi = { pryinialy: x }; zsuv(S, S.geroi, "Дагамунд", 1, R, "прийняв утікачів"); }
  if (v("utikachi") === "khlib") { const x = Math.min(5, d.zerno10); d.zerno10 -= x; Z.utikachi = { khlib: x }; }
  if (v("utikachi") === "vidmovyty") { Z.utikachi = { vidmovyly: true }; if (S.geroi !== "Свануільда") zsuv(S, S.geroi, "Свануільда", -1, R, "відмовив утікачам"); }
  // шлюб
  if (v("dochka") && v("dochka") !== "ni") {
    const r = K.rishennia.find(x => x.id === "dochka"), p = osoba(S, r.osoba);
    if (d.molodniak < 1 || d.vivci < 3 || (v("dochka") === "brid" && d.sriblo < 1)) { Z.ne_vyishlo.push("posah"); vybory.dochka = "ni"; }
  }
  if (v("dochka") && v("dochka") !== "ni") {
    const r = K.rishennia.find(x => x.id === "dochka"), p = osoba(S, r.osoba);
    d.molodniak -= 1; d.vivci -= 3; if (v("dochka") === "brid") d.sriblo -= 1;
    p.u_dvori = false; p.de = v("dochka") === "brid" ? "Синюхин Брід" : "село, у чоловіковому дворі"; p.zamizh = R;
    Z.dochka = { id: p.id, kudy: v("dochka") };
  }
  if (v("shliub") === "pryimak") {
    const r = K.rishennia.find(x => x.id === "shliub"), p = osoba(S, r.osoba);
    const ch = novaOsoba(S, "ч", R - randint(S, 18, 24), randint(S, 1, 12), "приймак із бідного двору", null);
    ch.u_dvori = true; ch.hto = `приймак, чоловік ${p.imya} (${R})`;
    p.podruzhzhia = ch.id; ch.podruzhzhia = p.id;
    Z.shliub = { id: p.id, ch: ch.id, zvidky: "pryimak" };
  }
  if (v("shliub") && !["zhdaty", "pryimak"].includes(v("shliub")) && (d.molodniak < M.vykup_molodniak || (v("shliub") === "kinetspil" && d.korovy < 2))) { Z.ne_vyishlo.push("vykup_molodoi"); vybory.shliub = "zhdaty"; }
  if (v("shliub") && !["zhdaty", "pryimak"].includes(v("shliub"))) {
    const r = K.rishennia.find(x => x.id === "shliub"), p = osoba(S, r.osoba);
    d.molodniak -= M.vykup_molodniak;
    if (v("shliub") === "kinetspil") d.korovy -= 1;
    const zh = novaOsoba(S, "ж", R - randint(S, 17, 22), randint(S, 1, 12), v("shliub") === "kinetspil" ? "з Кінецьполя" : "з села", p.id);
    zh.u_dvori = true; zh.grupa = "Родина Ансіли"; zh.de = "село"; zh.hto = `жінка ${p.imya} (${R})`;
    p.podruzhzhia = zh.id; zh.podruzhzhia = p.id;
    Z.shliub = { id: p.id, zh: zh.id, zvidky: v("shliub") };
  }
  // молодняк дорослішає: телиця в корови [МОДЕЛЬ]
  if (d.molodniak > 0 && d.korovy < 4) { d.molodniak -= M.telytsia_v_korovy; d.korovy += M.telytsia_v_korovy; Z.telytsia = true; }
  let mjaso10 = 0; // м'ясо з'їдають цього ж року — у яму не кладуть
  // сіно
  if (v("sino") === "biky") { const par = Math.floor(Math.min(d.molodniak, 4) / 2); d.molodniak -= par * 2; d.sriblo += par; if (par) Z.biky = par; else Z.ne_vyishlo.push("biky"); }
  if (v("sino") === "zabii") { const x = Math.min(Math.ceil((odynytsi(d) - M.sino_odynyts) / 0.2 - 1e-9), Math.max(d.vivci - 2, 0)); if (x > 0) { d.vivci -= x; mjaso10 += x * M.vivtsia_na_mjaso10; Z.zabii = x; } else Z.ne_vyishlo.push(d.vivci <= 2 ? "zabii" : "zabii_sino"); }
  // жертва
  if (v("zhertva") === "daty") { const x = Math.min(M.zhertva_chastka, d.vivci); d.vivci -= x; Z.zhertva = x ? "dav" : "nema"; }
  if (v("zhertva") === "ne") { Z.zhertva = "ne"; if (zhyve(S, "Дагамунд")) zsuv(S, S.geroi, "Дагамунд", -1, R, "не дав частку на жертву"); }
  if (v("verші") === "plesty") { d["verші"] += 1; Z.verші = true; }

  // похорон — рішення ще знадобиться нижче, коли рахуємо смерті
  // їжа: дефіцит після всіх змін
  const potreba10 = dushi(S, R) * T.norma * 10;
  const moloko10 = d.korovy * M.moloko_na_korovu10, ryba10 = d["verші"] > 0 ? M.ryba10 : 0;
  let def = potreba10 - d.zerno10 - moloko10 - ryba10 - mjaso10;
  Z.potreba10 = potreba10; Z.moloko10 = moloko10; Z.ryba10 = ryba10;
  Z.yizha = [];
  if (def > 0) {
    const plan = v("yizha") || "pasy";
    const pohanyi = K.kat_zvozu === "поганий" || K.kat_zvozu === "провал";
    const vivtsi = () => { // вівці на зерно
      const [ov, mir_] = pohanyi ? [7, 4] : [8, 6];
      let prod, otr;
      // продаємо стільки, щоб закрити: ціна за вівцю mir_/ov міри; без торгу — удвічі менше
      const za_vivtsiu10 = (mir_ * 10 / ov) / (torg ? 1 : 2);
      prod = Math.min(d.vivci, Math.ceil(def / za_vivtsiu10));
      otr = Math.round(prod * za_vivtsiu10);
      if (prod > 0) { d.vivci -= prod; d.zerno10 += otr; def -= otr; Z.yizha.push({ shcho: "vivtsi", prod, otr }); }
    };
    const sriblo = () => { const x = Math.min(d.sriblo, Math.ceil(def / 20)); if (x > 0) { d.sriblo -= x; d.zerno10 += x * 20; def -= x * 20; Z.yizha.push({ shcho: "sriblo", x, otr: x * 20, lyshylos: d.sriblo }); } };
    const rizaty = () => {
      const za4 = pohanyi ? 10 : 20; // 4 сири : 2 міри (у голод — 1)
      const syr = Math.min(Math.floor(d.syr / 4) * 4, Math.ceil(def / za4) * 4);
      if (syr > 0) { const otr = (syr / 4) * za4; d.syr -= syr; d.zerno10 += otr; def -= otr; Z.yizha.push({ shcho: "syr", syr, otr }); }
      const x = Math.min(Math.max(d.vivci - 2, 0), Math.ceil(Math.max(def, 0) / M.vivtsia_na_mjaso10));
      if (x > 0) { d.vivci -= x; mjaso10 += x * M.vivtsia_na_mjaso10; def -= x * M.vivtsia_na_mjaso10; Z.yizha.push({ shcho: "rizaty", x, otr: x * M.vivtsia_na_mjaso10 }); }
    };
    if (plan === "vivtsi") vivtsi(); else if (plan === "sriblo") sriblo(); else if (plan === "rizaty") rizaty();
    if (def > 0) { Z.holod10 = def; Z.yizha.push({ shcho: "holod", def }); }
  }
  // з'їли за рік
  Z.mjaso10 = mjaso10;
  const ziily = Math.min(d.zerno10, Math.max(potreba10 - moloko10 - ryba10 - mjaso10, 0));
  d.zerno10 -= ziily; Z.ziily10 = ziily;
  const zaive = d.zerno10 - potreba10;
  if (zaive > 0) { const x = Math.round(zaive * M.psuvannia); d.zerno10 -= x; Z.zipsuvalos10 = x; }
  Z.zalyshok10 = d.zerno10;
  // сіно: що не влізло — може загинути
  const od = odynytsi(d);
  if (od > M.sino_odynyts + 0.001) {
    let zayvi = od - M.sino_odynyts, pomerlo = { vivci: 0, molodniak: 0 };
    while (zayvi > 0.001) {
      if (d.molodniak > 0 && zayvi >= 0.5) { if (tak(S, M.zyma_zahybel)) { d.molodniak--; pomerlo.molodniak++; } zayvi -= 0.5; }
      else if (d.vivci > 0) { if (tak(S, M.zyma_zahybel)) { d.vivci--; pomerlo.vivci++; } zayvi -= 0.2; }
      else break;
    }
    if (pomerlo.vivci || pomerlo.molodniak) Z.zyma = pomerlo;
  }
  // сир: корови дають (prybutok.syr — обмін на сіль/зерно)
  if (K.prybutok.syr && d.syr >= 4 && torg) { d.syr -= 4; d.sil += 1; Z.syr_na_sil = true; } // «сир — обмін на сіль» (hospodarstvo.py); 4 сири : міра солі [МОДЕЛЬ]
  d.syr += d.korovy; // кожна корова — головка сиру на рік понад з'їдене [МОДЕЛЬ]

  // здоров'я
  for (const x of K.dvir) {
    const dz = x.shcho.startsWith("здоровий") ? 1 : x.shcho.startsWith("хворіє") ? 0 : x.shcho.startsWith("травма") ? -1 : x.shcho.startsWith("тяжка") ? -2 : -1;
    zdorovia(S, x.id, dz);
  }
  // голод
  const smerti = K.smerti.slice();
  if (Z.holod10) {
    for (const p of domashni(S, R)) {
      zdorovia(S, p.id, -1);
      const vv = vik(p, R);
      if ((vv < 5 || vv >= 60) && !smerti.some(s => s.id === p.id) && tak(S, M.holod_smert)) smerti.push({ id: p.id, prychyna: "holod" });
    }
  }
  // народження
  Z.narodzheni = [];
  for (const n of K.narodzhennia) {
    const maty = osoba(S, n.maty);
    if (!maty || maty.pom) continue;
    const nar = n.mis >= 10 ? R - 1 : R;
    const dyt = novaOsoba(S, n.stat, nar, n.mis, "народжена в дворі", null);
    dyt.batky = [maty.id, maty.podruzhzhia].filter(Boolean); dyt.u_dvori = true; dyt.grupa = "Родина Ансіли"; dyt.de = "село";
    dyt.imya = n.stat === "ч" ? "малий без імені" : "мала без імені"; dyt.bez_imeni = true;
    dyt.hto = `дитина ${maty.imya}`;
    Z.narodzheni.push(dyt.id);
    if (n.dytyna_pomerla) smerti.push({ id: dyt.id, prychyna: "nemovlia" });
    if (n.maty_pomerla) smerti.push({ id: maty.id, prychyna: "polohy" });
  }
  // ім'я після першої зими — дітям, що пережили рік народження
  Z.imena = [];
  for (const p of S.lyudy) if (p.bez_imeni && zhyvyi(p, R) && p.nar < R && !smerti.some(s => s.id === p.id)) {
    const zhyvi_imena = new Set(S.lyudy.filter(q => zhyvyi(q, R)).map(q => q.imya));
    const vilni = IMENA[p.stat].filter(x => !zhyvi_imena.has(x));
    p.imya = vilni.length ? vyb(S, vilni) : vyb(S, IMENA[p.stat]) + " Молодший";
    delete p.bez_imeni; Z.imena.push(p.id);
  }
  // смерті
  Z.smerti = [];
  for (const s of smerti) {
    const p = osoba(S, s.id);
    if (!p || p.pom) continue;
    p.pom = R; p.prychyna = s.prychyna;
    Z.smerti.push({ id: p.id, prychyna: s.prychyna, blyzkyi: !!(p.u_dvori || p.grupa === "Родина Ансіли"), u_dvori: !!(p.u_dvori && !p.v_pokhodi), de: p.de, v_pokhodi: !!p.v_pokhodi });
    if (p.podruzhzhia) { const q = osoba(S, p.podruzhzhia); if (q) { q.vdivets = R; } }
  }
  // похорон за рішенням (вівця з двору)
  const pk = K.rishennia.find(x => x.id === "pokhoron");
  if (pk && v("pokhoron")) {
    const p = osoba(S, pk.osoba);
    if (p.pom === R) {
      const vivtsia = v("pokhoron") !== "skromno" && d.vivci > 0;
      if (vivtsia) d.vivci -= 1;
      Z.pokhoron = { id: p.id, obriad: v("pokhoron"), vivtsia };
      if (v("pokhoron") === "spalyty" && zhyve(S, "Свануільда") && S.geroi !== "Свануільда") zsuv(S, S.geroi, "Свануільда", -1, R, "спалили, а в роді кладуть");
      if (v("pokhoron") === "skromno" && zhyve(S, "Дагамунд")) zsuv(S, S.geroi, "Дагамунд", -1, R, "поховали без напутньої вівці");
    }
  } else {
    const blyz = Z.smerti.find(s => s.u_dvori && s.prychyna !== "nemovlia" && !(osoba(S, s.id) || {}).bez_imeni);
    if (blyz) { const vivtsia = d.vivci > 0; if (vivtsia) d.vivci -= 1; Z.pokhoron = { id: blyz.id, obriad: "poklasty", vivtsia }; }
  }
  // стосунки (кидок)
  Z.stosunky = [];
  for (const x of K.stosunky) { const p = S.stosunky[x.i]; const bulo = p.s; p.s = Math.max(-3, Math.min(3, p.s + x.z)); p.koly = R; Z.stosunky.push({ a: p.a, b: p.b, bulo, stalo: p.s }); }
  // шлях
  Z.shlyakh = K.shlyakh;
  if (K.shlyakh === "udar") { if (d.sriblo > 0) { d.sriblo -= 1; Z.udar = "sriblo"; } else if (d.kury > 0) { d.kury -= 1; Z.udar = "kury"; } }
  if (K.shlyakh === "slava" && zhyve(S, "Дагамунд") && S.geroi !== "Дагамунд") zsuv(S, S.geroi, "Дагамунд", 1, R, "громада кличе «по число»");
  // урожай нового року — у наступний звіз
  S.urozhai_istoriia.push(K.kat_novyi); if (S.urozhai_istoriia.length > 6) S.urozhai_istoriia.shift();
  S.kat = K.kat_novyi;
  // герой помер?
  if (osoba(S, S.geroi).pom === R) S.spadok = kandydaty(S, R);
  // запис року
  const zapys = { rik: R, kydok: K, Z, dvir: JSON.parse(JSON.stringify(d)), geroi: S.geroi, vik_geroia: vik(osoba(S, S.geroi), R) };
  zapys.tekst = tekstRoku(S, K, Z);
  zapys.arch = archKartka(zapys.tekst.kluch);
  S.roky.push(zapys);
  S.potochnyi = null;
  S.rik = R + 1;
  const por = invarianty(S);
  if (por.length) S.porushennia.push(...por.map(x => `${R}: ${x}`));
  if (S.spadok && !S.spadok.length) S.kinets = `${R}: лінія обірвалася — живих нащадків і небожів нема`;
  return zapys;
}

function uShliubi(S, p, R) { const q = p.podruzhzhia && osoba(S, p.podruzhzhia); return !!(q && zhyvyi(q, R)); }
function zdorovia(S, id, dz) { const p = osoba(S, id); if (!p) return; p.zdorovia = Math.max(0, Math.min(10, (p.zdorovia ?? 7) + dz)); }
function zsuv(S, a, b, z, R, chomu) {
  if (!zhyve(S, a) || (osoba(S, b) && !zhyve(S, b))) return;
  let p = S.stosunky.find(x => (x.a === a && x.b === b) || (x.a === b && x.b === a));
  if (!p) { if (!osoba(S, b) && !S.bez_viku.some(x => x.imya === b)) return; p = { a, b, s: 0, chomu: "", koly: R }; S.stosunky.push(p); }
  p.s = Math.max(-3, Math.min(3, p.s + z)); p.chomu = chomu; p.koly = R;
}
function novaOsoba(S, stat, nar, mis, zvidky, cholovik) {
  const id = "о" + (S.lyudy.length + 1) + "-" + nar;
  const imya = IMENA[stat][Math.floor(rnd(S) * IMENA[stat].length)];
  const p = { id, imya, nar, mis, stat, batky: [], podruzhzhia: null, grupa: "Родина Ансіли", hto: zvidky, de: "село", zdorovia: 7, nova: true };
  // ім'я дорослої нареченої — не на честь живих (CLAUDE.md «Відомі уточнення»)
  const zhyvi = new Set(S.lyudy.filter(q => zhyvyi(q, S.rik)).map(q => q.imya));
  if (zhyvi.has(p.imya)) { const vilni = IMENA[stat].filter(x => !zhyvi.has(x)); p.imya = vilni.length ? vilni[0] : p.imya + " з Кінецьполя"; }
  S.lyudy.push(p);
  return p;
}

// ── Спадок: за виживанням (rodovid.md §3) — діти, онуки, у крайньому разі небожі ──
function nashchadky(S, id) {
  const out = [];
  for (const p of S.lyudy) if ((p.batky || []).includes(id)) { out.push(p); out.push(...nashchadky(S, p.id)); }
  return out;
}
function kandydaty(S, R) {
  const g = osoba(S, S.geroi);
  const ids = new Set();
  const out = [];
  const dodaty = (p, khto) => { if (!ids.has(p.id) && zhyvyi(p, R + 1) && p.id !== g.id) { ids.add(p.id); out.push({ id: p.id, khto }); } };
  for (const p of nashchadky(S, g.id)) dodaty(p, (p.batky || []).includes(g.id) ? "дитина" : "онук чи правнук");
  if (g.podruzhzhia) for (const p of nashchadky(S, g.podruzhzhia)) dodaty(p, "дитина жінки");
  if (!out.length) for (const p of S.lyudy) if (p.grupa === "Родина брата" && (p.batky || []).length) dodaty(p, "небіж");
  const doma = out.filter(k => !osoba(S, k.id).zamizh);
  const res = doma.length ? doma : out;
  return res.sort((a, b) => vik(osoba(S, b.id), R) - vik(osoba(S, a.id), R)); // старші — першими
}
function obratySpadkoiemtsia(S, id) {
  const p = osoba(S, id);
  S.geroi = id; S.spadok = null;
  if (!p.u_dvori) { p.u_dvori = true; p.de = "село"; p.pryishov = S.rik; }
  if (p.v_pokhodi) { delete p.v_pokhodi; p.pryishov = S.rik; } // спадкоємця відпускають додому [МОДЕЛЬ]
  S.roky[S.roky.length - 1].spadkoiemets = id;
}

// ── Інваріанти: порушення — помилка рушія ──
function invarianty(S) {
  const e = [], d = S.dvir, R = S.rik - 1;
  for (const k of ["zerno10", "korovy", "voly", "molodniak", "vivci", "kury", "husy", "sriblo", "syr", "verші"]) {
    if (!Number.isInteger(d[k])) e.push(`${k} не ціле: ${d[k]}`);
    if (d[k] < 0) e.push(`${k} від'ємне: ${d[k]}`);
  }
  for (const p of S.lyudy) {
    if (p.pom && p.pom < p.nar) e.push(`${p.imya}: помер раніше, ніж народився`);
    if (p.nar > R) e.push(`${p.imya}: народжений у майбутньому`);
    if (vik(p, R) < 0) e.push(`${p.imya}: від'ємний вік`);
    if (p.podruzhzhia && !osoba(S, p.podruzhzhia)) e.push(`${p.imya}: шлюб із неіснуючим`);
  }
  for (const x of S.stosunky) if (x.s < -3 || x.s > 3) e.push(`стосунки ${x.a}–${x.b} поза межами: ${x.s}`);
  const z = S.roky[S.roky.length - 1];
  if (z) {
    for (const s of z.Z.smerti) { const p = osoba(S, s.id); if (!p || p.pom !== R) e.push(`смерть ${s.id} не записана`); }
    for (const id of [z.Z.vernuvsia].filter(Boolean)) if (osoba(S, id).pom) e.push(`мертвий вернувся: ${id}`);
    if (z.vik_geroia !== vik(osoba(S, z.geroi), R)) e.push("вік героя не сходиться");
    // числа в тексті мають бути з Z: перевіряємо, що в записі нема NaN чи undefined
    const t = z.tekst.ryadky.join(" ") + " " + (z.tekst.stsenka || "");
    if (/NaN|undefined|null/.test(t)) e.push("у тексті — NaN/undefined");
  }
  if (!S.spadok && !S.kinets) { const g = osoba(S, S.geroi); if (!g || g.pom) e.push("герой мертвий, а спадкоємця не питали"); }
  return e;
}

// ── Автопрогін: випадкові рішення на N років; ловить порушення ──
function autoplay(n, seed) {
  let s0 = seed ?? 12345, vsogo = 0, por = [], kintsi = [], r;
  while (vsogo < n) { r = autoplay1(n - vsogo, s0++); vsogo += r.rokiv; por.push(...r.porushennia); if (r.kinets) kintsi.push(r.kinets); }
  return { rokiv: vsogo, porushennia: por, kintsi, ost: r };
}
function autoplay1(n, seed) {
  const S = novyiStan(seed);
  for (let i = 0; i < n; i++) {
    if (S.kinets) break;
    const K = pochatyRik(S);
    const vyb_ = {};
    for (const r of K.rishennia) { const dozv = r.varianty.filter(x => !x.ne); vyb_[r.id] = vyb(S, dozv.length ? dozv : r.varianty).id; }
    zavershytyRik(S, vyb_);
    if (S.spadok && S.spadok.length) obratySpadkoiemtsia(S, vyb(S, S.spadok).id);
  }
  const zhyvi = S.lyudy.filter(p => zhyvyi(p, S.rik - 1));
  return { vid: DATA.pochatok.rik + 1, do: S.rik - 1, rokiv: S.roky.length, porushennia: S.porushennia, kinets: S.kinets,
    geroi: osoba(S, S.geroi).imya, zhyvykh: zhyvi.length, dvir: S.dvir, heroiv: new Set(S.roky.map(z => z.geroi)).size };
}

// ── Допоміжне: числа з відмінками ──
function fmt1(x) { return (Math.round(x * 10) / 10).toString().replace(".", ","); }
function mir(x10) { // десяті частки міри → «3 міри», «5 мір», «2,5 міри»
  const x = x10 / 10;
  if (x10 % 10) return `${fmt1(x)} міри`;
  return `${x} ${forma(x, "міра", "міри", "мір")}`;
}
function mirZn(x10) { const t = mir(x10); return t.replace(/ міра$/, " міру"); } // «виміняв 1 міру», «за 21 міру»
function forma(n, a, b, c) { n = Math.abs(n) % 100; const n1 = n % 10; if (n > 10 && n < 20) return c; if (n1 > 1 && n1 < 5) return b; if (n1 === 1) return a; return c; }
const vivts = n => forma(n, "вівця", "вівці", "овець");
const denar = n => forma(n, "денарій", "денарії", "денаріїв");
