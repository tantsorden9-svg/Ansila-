// сторінка для читання без мережі: спершу мережа, нема її — те, що збережено минулого разу
const K = "ansila";
addEventListener("install", () => skipWaiting());
addEventListener("activate", e => e.waitUntil(clients.claim()));
addEventListener("fetch", e => {
  if (e.request.mode !== "navigate") return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok) { const c = r.clone(); e.waitUntil(caches.open(K).then(k => k.put("knyha", c))); }
    return r;
  }).catch(() => caches.match("knyha").then(r => r || Response.error())));
});
