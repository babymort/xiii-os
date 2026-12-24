/* GUSTAVE Web — reçoit les notifications quand la page est fermée, et garde la page elle-même (aucune conversation) pour qu'elle s'ouvre liaison coupée. Pour donner un accord, il faut ouvrir la page. */
const PAGE = ["/", "/page.js", "/page.css", "/icone.png", "/gustave.webmanifest"];
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open("page").then(c => c.addAll(PAGE)).catch(() => {})); }); self.addEventListener("activate", e => e.waitUntil(clients.claim()));
/* Toujours la version du PC d'abord ; celle d'ici seulement s'il ne répond pas en quatre secondes. */
self.addEventListener("fetch", e => { const u = new URL(e.request.url); if (e.request.method !== "GET" || u.origin !== location.origin || !PAGE.includes(u.pathname)) return;
  e.respondWith((async () => { const c = await caches.open("page"); try { const r = await fetch(e.request, { signal: AbortSignal.timeout(4000) }); if (r.ok) c.put(u.pathname, r.clone()); return r; } catch (x) { const r = await c.match(u.pathname); if (r) return r; throw x; } })()); });
self.addEventListener("push", e => { let m = {}; try { m = e.data.json(); } catch {} e.waitUntil(Promise.all([
  registration.showNotification(m.titre || "GUSTAVE", { body: m.texte || "", icon: "/icone.png", badge: "/icone.png", tag: m.lien || "/", renotify: true, data: m.lien || "/" }),
  clients.matchAll({ type: "window" }).then(L => L.forEach(c => c.postMessage("relire")))])); });
self.addEventListener("notificationclick", e => { e.notification.close(); const u = new URL(e.notification.data || "/", location.origin); if (u.origin !== location.origin) return;
  e.waitUntil(clients.matchAll({ type: "window", includeUncontrolled: true }).then(async L => { if (L[0]) { await L[0].focus(); L[0].postMessage({ lien: u.hash }); } else await clients.openWindow(u.href); })); });
