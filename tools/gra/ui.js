// ═══ ІНТЕРФЕЙС ═══
const KLUCH = "ansila-gra-1";
let S = null, TAB = "rik", VYBORY = {};
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const mitka = t => esc(t).replace(/\[(МОДЕЛЬ|ПРИПУЩЕННЯ|ВИБІР ПРОЄКТУ|висока|середня|низька)[^\]]*\]/g, m => `<span class="pm">${m}</span>`);

function zberehty() { try { localStorage.setItem(KLUCH, JSON.stringify({ S, VYBORY })); } catch (e) { /* приватне вікно — гра йде без збереження */ } }
function zavantazhyty() {
  try { const x = JSON.parse(localStorage.getItem(KLUCH) || "null"); if (x && x.S && x.S.versiia === 1) { S = x.S; VYBORY = x.VYBORY || {}; return true; } } catch (e) { }
  return false;
}
function novaGra() { S = novyiStan((Date.now() ^ (Math.random() * 1e9)) >>> 0); VYBORY = {}; zberehty(); }

const MISIATS = R => `жовтень ${R - 1} — вересень ${R}`;
function shapka() {
  const g = geroi(S), R = S.rik;
  const ep = epokha(R);
  return `<header><div class="t1">Ансіла <span class="sub">· симуляція</span></div>
  <div class="t2">${esc(MISIATS(R))} · ${esc(g.imya)}, ${vik(g, R - 1)}${vik(g, R) !== vik(g, R - 1) ? ` (з березня ${vik(g, R)})` : ""}</div>
  <div class="t3">${esc(ep.nazva)}</div>
  <nav>${[["rik", "Рік"], ["dvir", "Двір"], ["lyudy", "Люди"], ["svit", "Світ"], ["litopys", "Літопис"], ["mapa", "Карта"], ["zber", "Збереження"]]
    .map(([k, n]) => `<button class="tab${TAB === k ? " on" : ""}" data-tab="${k}">${n}</button>`).join("")}</nav></header>`;
}

// ── Рік ──
function zapysHtml(z, povnyi = true) {
  const t = z.tekst;
  return `<article class="zapys"><h2>${esc(z.rik - 1)}–${esc(z.rik)}: ${esc(t.holovna)}</h2>
  <div class="ryadky">${t.ryadky.map(r => `<p>${esc(r)}</p>`).join("")}</div>
  ${t.stsenka ? `<div class="stsenka"><div class="lbl">✦ ${esc(t.holovna)}</div><p>${esc(t.stsenka)}</p></div>` : ""}
  ${povnyi ? `<div class="arch"><div class="lbl">Що з цього знайдуть у землі</div><p>${esc(z.arch.tekst)}</p><div class="dz">певність: ${esc(z.arch.pevnist)} · ${esc(z.arch.dzherelo)}</div></div>
  <details class="kydok"><summary>Аркуш кидка й рішення</summary>${kydokHtml(z.kydok, z.Z)}</details>` : ""}</article>`;
}
function kydokHtml(K, Z) {
  const tysk = Object.entries(K.tysk).map(([k, v]) => `<li class="${v ? "tak" : ""}">${esc(k)}: <b>${v ? "так" : "ні"}</b></li>`).join("");
  const podii = K.podii.map(e => `<li>${esc(e.rik)}: ${esc(e.shcho)} <span class="pm">${esc(e.pevnist)}</span> — вість через «${esc(e.kanal)}»: <b>${e.vzhe ? "дійшла раніше" : e.doishla ? "дійшла" : "не дійшла"}</b></li>`).join("");
  const lyud = K.dvir.map(x => `<li>${esc((osoba(S, x.id) || {}).imya)}: ${esc(x.shcho)}</li>`).join("");
  const svit = K.svit.map(x => `<li>${esc((osoba(S, x.id) || {}).imya || x.id.replace("bv:", ""))}: ${esc(x.shcho)}</li>`).join("");
  const sm = K.smerti.map(x => `<li>${esc((osoba(S, x.id) || {}).imya)}</li>`).join("") || "<li>нікого</li>";
  const vyb_ = Z ? Object.entries(Z.vybory || {}).map(([k, v]) => { const r = K.rishennia.find(x => x.id === k); const o = r && r.varianty.find(x => x.id === v); return r ? `<li>${esc(r.pytannia)} → <b>${esc(o ? o.nazva : v)}</b></li>` : ""; }).join("") : "";
  return `<ul class="ks">
  <li>Звіз: урожай ${esc(K.kat_zvozu)} → ${esc(mir(K.zviz10))} (база ${T.baza} × ${T.urozhai.find(u => u[0] === K.kat_zvozu)[1]} × 0,85–1,15)</li>
  <li>Отел: ${K.tel} телят, загинуло ${K.tel_pom}; окіт: ${K.yag} ягнят, загинуло ${K.yag_pom}</li>
  <li>Лихо: ${[K.lykho.vovky ? `вовки — ${K.lykho.vovky}` : "", K.lykho.padizh ? "падіж" : "", K.lykho.zlodii ? "злодій" : "", K.lykho.pozhezha ? "пожежа" : "", K.lykho.myshi10 ? `миші — ${mir(K.lykho.myshi10)}` : ""].filter(Boolean).join("; ") || "нема"}</li>
  <li>Урожай ${K.rik}: <b>${esc(K.kat_novyi)}</b>${K.prychyna ? ` — ${esc(K.prychyna)}` : ""} (звіз — наступного року)</li>
  <li>Погода: ${Object.entries(K.pohoda).map(([p, x]) => `${p} — ${esc(x)}`).join("; ")}</li>
  <li>Природа: ${Object.entries(K.pryroda).map(([p, x]) => `${p} — ${esc(x)}`).join("; ")}</li>
  <li>Знак: ${esc(K.znak)}; обряд: ${esc(K.obriad)}</li>
  <li>Шлях: ${esc(SHLYAKH_VAGY.find(x => x[0] === K.shlyakh)[1])}</li>
  <li>Тиск епохи (khronika.json):<ul>${tysk || "<li>нема</li>"}</ul></li>
  <li>Події світу:<ul>${podii || "<li>цього року — нічого з літопису</li>"}</ul></li>
  <li>Здоров'я двору:<ul>${lyud}</ul></li><li>Смерть (кидок року):<ul>${sm}</ul></li><li>Поруч і далеко:<ul>${svit}</ul></li>
  ${vyb_ ? `<li>Рішення:<ul>${vyb_}</ul></li>` : ""}</ul>`;
}

function rikHtml() {
  let h = "";
  const ost = S.roky[S.roky.length - 1];
  if (S.kinets) return `<div class="kinets"><h2>Кінець лінії</h2><p>${esc(S.kinets)}</p></div>` + (ost ? zapysHtml(ost) : "");
  if (S.spadok) {
    h += ost ? zapysHtml(ost) : "";
    h += `<section class="rish"><h3>За ким іти далі?</h3><p class="mal">Лінію продовжує той, хто вижив (state/rodovid.md §3).</p>${S.spadok.map(k => { const p = osoba(S, k.id); return `<button class="spad" data-spad="${esc(k.id)}"><b>${esc(p.imya)}</b>, ${vik(p, S.rik - 1)} — ${esc(k.khto)}; ${esc(p.de)}</button>`; }).join("")}</section>`;
    return h;
  }
  if (!S.potochnyi) { pochatyRik(S); VYBORY = {}; zberehty(); }
  const K = S.potochnyi, d = S.dvir, b = K.balans;
  if (ost) h += `<details class="mynulyi" open><summary>Минулий рік</summary>${zapysHtml(ost)}</details>`;
  h += `<section class="rik"><h2>${esc(MISIATS(S.rik))}</h2>
  <div class="stat">
    <div><b>${esc(mir(K.zviz10))}</b><span>звіз (урожай ${esc(K.kat_zvozu)})</span></div>
    <div><b>${esc(mir(b.potreba10))}</b><span>треба на ${dushi(S, S.rik)} ${forma(dushi(S, S.rik), "душу", "душі", "душ")}</span></div>
    <div><b>${b.defitsyt10 ? "−" + esc(mir(b.defitsyt10)) : "досить"}</b><span>з молоком і рибою <i class="pm">МОДЕЛЬ</i></span></div>
    <div><b>${d.vivci}</b><span>овець</span></div><div><b>${d.korovy}+${d.voly}+${d.molodniak}</b><span>корови, воли, молодняк</span></div><div><b>${d.sriblo}</b><span>${denar(d.sriblo)}</span></div>
  </div>
  <p class="mal">Кидок року вже зроблено — він не перекидається. Що випало, видно в аркуші після року.</p>`;
  for (const r of K.rishennia) {
    h += `<div class="rish"><div class="koly">${esc(r.koly)}</div><h3>${esc(r.pytannia)}</h3>${r.varianty.map(o => `<label class="var${o.ne ? " ne" : ""}${VYBORY[r.id] === o.id ? " on" : ""}"><input type="radio" name="${esc(r.id)}" value="${esc(o.id)}"${o.ne ? " disabled" : ""}${VYBORY[r.id] === o.id ? " checked" : ""}><span><b>${esc(o.nazva)}</b><small>${mitka(o.tsina)}</small></span></label>`).join("")}</div>`;
  }
  const hotovo = K.rishennia.every(r => VYBORY[r.id]);
  h += `<button id="prozhyty" class="big"${hotovo ? "" : " disabled"}>Прожити рік</button></section>`;
  return h;
}

// ── Двір ──
function dvirHtml() {
  const d = S.dvir, R = S.rik - 1, dh = S.dvir_hayny;
  const row = (a, b, c = "") => `<tr><td>${esc(a)}</td><td><b>${esc(b)}</b></td><td>${mitka(c)}</td></tr>`;
  return `<h2>Двір у селі над гирлом Синюхи</h2>
  <table class="t"><tr><th>Що</th><th>Скільки</th><th>Звідки / стан</th></tr>
  ${row("зерно в ямі", mir(d.zerno10), "до звозу; новий урожай — " + (S.potochnyi ? S.potochnyi.kat_zvozu : S.kat))}
  ${row("корови", d.korovy, "з корови — молоко й сир")}${row("воли", d.voly, "ярмо від батька")}${row("молодняк", d.molodniak, "телята й бички")}
  ${row("вівці", d.vivci)}${row("кури", d.kury)}${row("гуси", d.husy)}${row("собака, кіт", `${d.sobaka}, ${d.kit}`)}
  ${row("срібло — денарії", d.sriblo, "під стовпом")}${row("сир", d.syr + " гол.")}${row("сіль", d.sil + " міра [?]")}${row("верші", d["verші"])}
  ${row("сіно", "40 копиць", `≈${M.sino_odynyts} голів; зараз ≈${fmt1(odynytsi(d))} [МОДЕЛЬ]`)}</table>
  <h3>Речі (зі стану на осінь 382)</h3><table class="t">${d.rechi.filter(r => !/^срібло|^сир|^сіно|^посаг/.test(r[0])).map(r => row(r[0], r[1], r[2])).join("")}</table>
  <h3>Будівлі</h3><table class="t">${d.budivli.map(r => row(r[0], r[1], r[2])).join("")}</table>
  <h3>Земля</h3><table class="t">${d.zemlia.map(r => row(r[0], r[1], r[2])).join("")}</table>
  <h3>Сванилин двір (Гайнин)</h3><p class="mal">${esc(dh.opys)}</p><p>Корова ${dh.korovy}, телиця ${dh.molodniak}, вівці ${dh.vivci}, кури ${dh.kury}.</p>
  <h3>Як рахує гра</h3><p class="mal">З tools/hospodarstvo.py: база ${T.baza} мір у середній рік, × 0,5 / 1 / 1,4; норма ${T.norma} міри на душу (міра ≈ три місяці хліба). Отел 0,7 на корову, окіт 0,85, вовки 0,25. Решта — моделі рушія:</p>
  <ul class="mal">
  <li>корова — молока й сиру на ${mir(M.moloko_na_korovu10)} хліба на рік; верші — ${mir(M.ryba10)} <span class="pm">МОДЕЛЬ</span></li>
  <li>вівця під ніж — ${mir(M.vivtsia_na_mjaso10)}; сіно — на ${M.sino_odynyts} голів (вівця 0,2, молодняк 0,5); зайва голова гине взимку з імов. ${M.zyma_zahybel} <span class="pm">МОДЕЛЬ</span></li>
  <li>данина гунам — п'ята частина овець, не менше 2; у балці знаходять з імов. ${M.balka_znaishly} <span class="pm">МОДЕЛЬ</span></li>
  <li>дитина за рік — ${M.vahitnist}; смерть у пологах — ${M.smert_u_polohah}; немовля не доживає зими — ${M.nemovlia_smert} <span class="pm">МОДЕЛЬ</span></li>
  <li>смерть за рік — як у tools/svit.py: до 5 років 0,06; до 50 — 0,015; до 60 — 0,04; далі 0,08; голод — ще ${M.holod_smert} малим і старим <span class="pm">МОДЕЛЬ</span></li>
  <li>ціни — з mayno.json: 8 овець : 6 мір (у голод 7 : 4); денарій : 2 міри; 4 сири : 2 міри; 2 бички : денарій</li></ul>`;
}

// ── Люди ──
function lyudyHtml() {
  const R = S.rik - 1;
  const zh = S.lyudy.filter(p => zhyvyi(p, R));
  const grupy = [["У хаті", p => p.u_dvori && !p.v_pokhodi], ["У поході", p => p.v_pokhodi], ["Рідня", p => !p.u_dvori && !p.v_pokhodi && p.grupa === "Родина Ансіли"], ["Родина брата", p => !p.u_dvori && p.grupa === "Родина брата"], ["Село", p => !p.u_dvori && p.grupa === "Село над гирлом Синюхи"], ["Двір reiks", p => !p.u_dvori && ["Двір reiks", "Коло Ансіли при дворі"].includes(p.grupa)], ["Далеко", p => !p.u_dvori && p.grupa === "Сусіди й історичні особи"]];
  const os = p => `<li><b>${esc(p.imya)}</b> <span class="age">${p.pryblyzno ? "≈" : ""}${vik(p, R)}</span>${p.id === S.geroi ? ' <span class="pm">герой</span>' : ""} <span class="zd" title="здоров'я">${"●".repeat(Math.round((p.zdorovia ?? 7) / 2))}${"○".repeat(5 - Math.round((p.zdorovia ?? 7) / 2))}</span> — ${esc(p.de)}<br><small>${esc(p.hto)}</small></li>`;
  let h = `<h2>Люди на ${R} рік</h2><p class="mal">Вік — правилом «рік додається в березні» (tools/check.py). ● — здоров'я.</p>`;
  for (const [n, f] of grupy) { const l = zh.filter(f); if (l.length) h += `<h3>${n}</h3><ul class="who">${l.map(os).join("")}</ul>`; }
  h += `<h3>Без року народження</h3><ul class="who">${S.bez_viku.map(p => `<li class="${p.mertvyi ? "dead" : ""}"><b>${esc(p.imya)}</b> — ${esc(p.hto)}</li>`).join("")}</ul>`;
  h += `<h3>Стосунки</h3><ul class="st">${S.stosunky.map(x => { const a = osoba(S, x.a), b = osoba(S, x.b); const mertvi = (a && a.pom) || (b && b.pom); return `<li class="${mertvi ? "dead" : ""}"><span class="bar">${[-3, -2, -1, 0, 1, 2, 3].map(i => `<i class="${i === 0 ? "z" : (x.s > 0 && i > 0 && i <= x.s) ? "p" : (x.s < 0 && i < 0 && i >= x.s) ? "m" : ""}"></i>`).join("")}</span> ${esc(x.a)} ↔ ${esc(x.b)} <b>${x.s > 0 ? "+" : ""}${x.s}</b><br><small>${esc(x.chomu)} (${esc(x.koly)})</small></li>`; }).join("")}</ul>`;
  const mertvi = S.lyudy.filter(p => p.pom && p.pom <= R).sort((a, b) => b.pom - a.pom);
  h += `<details><summary>Померлі (${mertvi.length})</summary><ul class="who">${mertvi.map(p => `<li class="dead"><b>${esc(p.imya)}</b> † ${p.pom}${p.propav ? " (пропав)" : ""} — ${esc(p.hto)}</li>`).join("")}</ul></details>`;
  return h;
}

// ── Світ ──
function svitHtml() {
  const R = S.rik, ep = epokha(R), tk = tyskEpokhy(R);
  const fon = DATA.khronika.fon.find(f => f.vid <= R && R < f.do);
  let h = `<h2>Великий світ</h2><h3>${esc(ep.nazva)}</h3>`;
  if (fon) h += `<p>${esc(fon.shcho)}</p><p class="mal">певність: ${esc(fon.pevnist)}</p><h3>Що тисне на село (імовірність на рік)</h3><table class="t">${Object.entries(fon.tysk).map(([k, v]) => `<tr><td>${esc(k)}</td><td><b>${Math.round(v * 100)}%</b></td><td>${S.potochnyi && k in S.potochnyi.tysk ? (S.potochnyi.tysk[k] ? "цього року — так" : "цього року — ні") : ""}</td></tr>`).join("")}</table><p class="mal">Місцева проєкція — <span class="pm">МОДЕЛЬ</span> (state/khronika.json).</p>`;
  else h += `<p class="mal">Для цих років годинника історії ще нема — епоха лише каркасом (state/shlyakhy.json). Записано в ZADACHI.md.</p>`;
  if (tk.opys.length) h += `<p class="mal">Тиск епохи на шлях героя: ${esc(tk.opys.join("; "))}</p>`;
  h += `<h3>Події й вісті</h3><ul class="pod">${DATA.khronika.roky.map(e => `<li><b>${esc(e.rik)}</b> — ${esc(e.shcho)} <span class="pm">${esc(e.pevnist)}</span><br><small>шлях вісті: ${esc(e.dokhodyt[0])}, ${esc(e.dokhodyt[2])}. ${S.visti[e.rik] ? `<b>Дійшла в ${S.visti[e.rik]}.</b>` : e.rik <= R ? "У село ще не дійшла." : "Ще не сталося."} Для села: ${mitka(e.selo)}</small></li>`).join("")}</ul>
  <h3>Способи жити в цю епоху</h3><ul class="pod">${ep.shlyakhy.map(s => `<li><b>${esc(s.nazva)}</b>${s.shchabli ? `<br><small>${esc(s.shchabli.join(" → "))}</small>` : ""}</li>`).join("")}</ul>`;
  return h;
}

// ── Літопис ──
function litopysHtml() {
  let h = `<h2>Літопис</h2><p class="mal">355–382 — прожито в книзі (state/kanon.md, journal/*.md «Коротко»). Далі — зіграні роки.</p><ul class="lit">`;
  for (const x of DATA.litopys) h += `<li><span class="r">${esc(x.rik)}</span> <span class="k">${esc(x.koly)}</span> ${esc(x.shcho)}${x.rozdil ? ` <a href="index.html#${x.rozdil}">розділ ${x.rozdil}</a>` : ""}</li>`;
  h += `</ul><h3>Зіграні роки</h3>`;
  if (!S.roky.length) h += `<p class="mal">Ще нічого — перший рік попереду.</p>`;
  for (const z of S.roky.slice().reverse()) h += `<details><summary><span class="r">${z.rik}</span> ${esc(z.tekst.holovna)}</summary>${zapysHtml(z)}</details>`;
  return h;
}

function zberHtml() {
  return `<h2>Збереження</h2><p>Гра зберігається в цьому браузері сама після кожного кроку. Файлом — щоб не втратити й щоб за станом можна було написати розділ книги.</p>
  <p><button id="eksport">Вивантажити стан (JSON)</button></p>
  <p><label class="file">Завантажити стан із файлу <input type="file" id="import" accept=".json,application/json"></label></p>
  <p><button id="nova" class="warn">Почати заново з осені 382</button></p>
  <h3>Самоперевірка</h3><p class="mal">Автопрогін: окрема гра з випадковими рішеннями; після кожного року — інваріанти (нема від'ємних запасів, мертві не діють, вік сходиться, стосунки в межах −3…+3).</p>
  <p><button id="test">Прогнати 300 років</button></p><pre id="testout"></pre>
  <p><a href="index.html">← Книга (архів, розділи 218–251)</a></p>
  <p class="mal">Зерно гри: ${S.seed}. Порушень у цій грі: ${S.porushennia.length}.</p>`;
}

function render() {
  const body = { rik: rikHtml, dvir: dvirHtml, lyudy: lyudyHtml, svit: svitHtml, litopys: litopysHtml, mapa: () => `<h2>Карта</h2>${MAPA}`, zber: zberHtml }[TAB]();
  $("#app").innerHTML = shapka() + `<main>${body}</main>`;
}

document.addEventListener("click", e => {
  const t = e.target.closest("[data-tab],[data-spad],#prozhyty,#eksport,#nova,#test");
  if (!t) return;
  if (t.dataset.tab) { TAB = t.dataset.tab; render(); window.scrollTo(0, 0); return; }
  if (t.dataset.spad) { obratySpadkoiemtsia(S, t.dataset.spad); zberehty(); render(); return; }
  if (t.id === "prozhyty") { zavershytyRik(S, VYBORY); VYBORY = {}; zberehty(); render(); window.scrollTo(0, 0); return; }
  if (t.id === "eksport") {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify({ S, VYBORY }, null, 1)], { type: "application/json" }));
    a.download = `ansila-${S.rik - 1}.json`; a.click(); return;
  }
  if (t.id === "nova") { if (confirm("Почати заново? Поточна гра зникне з цього браузера (вивантаж її спершу).")) { novaGra(); TAB = "rik"; render(); } return; }
  if (t.id === "test") {
    const r = autoplay(300, Date.now() >>> 0);
    $("#testout").textContent = `Прожито ${r.rokiv} років (окремою грою, рішення навмання).\nПорушень інваріантів: ${r.porushennia.length}${r.porushennia.length ? "\n" + r.porushennia.slice(0, 20).join("\n") : ""}\nЛінія обривалась: ${r.kintsi.length} раз(и)${r.kintsi.length ? " — " + r.kintsi.join("; ") : ""}\nОстання лінія: ${r.ost.vid}–${r.ost.do}, герой ${r.ost.geroi}, живих ${r.ost.zhyvykh}, героїв ${r.ost.heroiv}.`;
  }
});
document.addEventListener("change", e => {
  if (e.target.matches(".rish input[type=radio]")) { VYBORY[e.target.name] = e.target.value; zberehty(); render(); }
  if (e.target.id === "import" && e.target.files[0]) {
    e.target.files[0].text().then(t => { try { const x = JSON.parse(t); if (!x.S || x.S.versiia !== 1) throw 0; S = x.S; VYBORY = x.VYBORY || {}; zberehty(); TAB = "rik"; render(); } catch (er) { alert("Це не стан гри «Ансіла»."); } });
  }
});

window.ANSILA = { autoplay, novyiStan, pochatyRik, zavershytyRik, stan: () => S };
if (!zavantazhyty()) novaGra();
render();
