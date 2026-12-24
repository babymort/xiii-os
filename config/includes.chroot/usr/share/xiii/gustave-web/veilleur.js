/* GUSTAVE Web — reçoit les notifications quand la page est fermée. Ne garde rien, ne répond à rien : pour donner un accord, il faut ouvrir la page. */
self.addEventListener("install", () => self.skipWaiting()); self.addEventListener("activate", e => e.waitUntil(clients.claim()));
self.addEventListener("push", e => { let m = {}; try { m = e.data.json(); } catch {} e.waitUntil(Promise.all([
  registration.showNotification(m.titre || "GUSTAVE", { body: m.texte || "", icon: "/icone.png", badge: "/icone.png", tag: m.lien || "/", renotify: true, data: m.lien || "/" }),
  clients.matchAll({ type: "window" }).then(L => L.forEach(c => c.postMessage("relire")))])); });
self.addEventListener("notificationclick", e => { e.notification.close(); const u = new URL(e.notification.data || "/", location.origin); if (u.origin !== location.origin) return;
  e.waitUntil(clients.matchAll({ type: "window", includeUncontrolled: true }).then(async L => { if (L[0]) { await L[0].focus(); L[0].postMessage({ lien: u.hash }); } else await clients.openWindow(u.href); })); });
