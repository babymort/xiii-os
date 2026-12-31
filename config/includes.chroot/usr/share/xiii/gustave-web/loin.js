/* GUSTAVE dans la poche : la même page que sur le PC, qui lui parle par un relais, chiffrée de bout en bout (tunnel.py). Chargé en premier, et seulement par l'application du téléphone et sa page web.
   Il remplace fetch et EventSource pour les demandes au PC ; le reste de la page n'en sait rien. Aucun texte reçu n'est interprété comme du HTML. Application développée par Matthieu Lamotte. */
"use strict";
window.LOIN = (() => {
  const RELAIS = "https://jraoenykrhbaffmdkgjh.supabase.co", CLE = "sb_publishable_sZ-xNCTkwveRuA2rB2szSw_BNNQLK9Q", APK = "https://raw.githubusercontent.com/babymort/suite-xiii/beta/gustave/telephone/GUSTAVE.apk", BLOC = 90000;
  const appli = window.GUSTAVE_APPLI || null, E = new TextEncoder(), T = new TextDecoder(), S = crypto.subtle, dors = ms => new Promise(f => setTimeout(f, ms));
  const b64 = b => { b = new Uint8Array(b); let s = ""; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }, un64 = t => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0)), hasard = n => b64(crypto.getRandomValues(new Uint8Array(n)));
  const passer = async (b, F) => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new F("deflate"))).arrayBuffer()), derive = async (k, u) => S.sign("HMAC", await S.importKey("raw", k, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]), E.encode(u));

  /* --- les PC reliés, sur ce téléphone seulement --- */
  let R = { pcs: [], actif: "" }; try { R = { ...R, ...JSON.parse(localStorage.getItem("loin")) }; } catch { }
  const garder = () => localStorage.setItem("loin", JSON.stringify(R)), pcActif = () => R.pcs.find(p => p.id === R.actif) || R.pcs[0];
  const tiroir = async () => { try { return await caches.open("gustave-" + pcActif().id); } catch { return null; } };

  /* --- un salon : la prise, le chiffrement, les réponses --- */
  class Salon {
    constructor(p) { this.p = p; this.D = new Map(); this.la = 0; this.ecart = 0; this.ferme = false; this.attend = 1; this.n = 0; this.file = Promise.resolve(); this.recu = Promise.resolve(); this.pret = this.clefs(); }
    async clefs() { const k = un64(this.p.k), aes = async (u, q) => S.importKey("raw", await derive(k, u), "AES-GCM", false, [q]); this.id = b64(await derive(k, "GUSTAVE salon")).slice(0, 22); [this.vers, this.de] = await Promise.all([aes("GUSTAVE tel>pc", "encrypt"), aes("GUSTAVE pc>tel", "decrypt")]); }
    async sceller(m) { const iv = crypto.getRandomValues(new Uint8Array(12)), c = new Uint8Array(await S.encrypt({ name: "AES-GCM", iv, additionalData: E.encode(this.id) }, this.vers, await passer(E.encode(JSON.stringify(m)), CompressionStream))), r = new Uint8Array(12 + c.length); r.set(iv); r.set(c, 12); return b64(r); }
    async lire(t) { const b = un64(t); return JSON.parse(T.decode(await passer(await S.decrypt({ name: "AES-GCM", iv: b.slice(0, 12), additionalData: E.encode(this.id) }, this.de, b.slice(12)), DecompressionStream))); }
    ouvrir() {
      if (this.ferme || this.w && this.w.readyState < 2) return this.ouverte; clearTimeout(this.essai);
      return this.ouverte = (async () => {
        await this.pret; await new Promise((ok, non) => {
          const w = this.w = new WebSocket((this.p.r || RELAIS).replace(/^http/, "ws") + "/realtime/v1/websocket?apikey=" + encodeURIComponent(CLE) + "&vsn=1.0.0"), sujet = "realtime:g-" + this.id; let coeur = 0; const phx = (topic, event, payload) => w.readyState === 1 && w.send(JSON.stringify({ topic, event, payload, ref: String(++this.n) })); this.phx = phx;
          w.onopen = () => { phx(sujet, "phx_join", { config: { broadcast: { ack: false, self: false }, presence: { key: "" }, postgres_changes: [], private: false } }); coeur = setInterval(() => phx("phoenix", "heartbeat", {}), 25000); };
          w.onmessage = m => { let d; try { d = JSON.parse(m.data); } catch { return; } if (d.event === "phx_reply" && d.topic === sujet) { if (d.payload?.status === "ok") { this.attend = 1; ok(); } else w.close(); } const x = d.event === "broadcast" && d.payload?.payload; if (x && x.d === "pc" && d.topic === sujet) this.recu = this.recu.then(() => this.lire(x.m)).then(y => this.recevoir(y)).catch(() => { }); };
          w.onclose = () => { clearInterval(coeur); non(Error("coupe")); if (this.w === w) { this.w = null; for (const r of [...this.D.values()]) r.rater(); if (!this.ferme) this.essai = setTimeout(() => this.ouvrir()?.catch(() => { }), Math.min(15, this.attend *= 2) * 1000); } };
        });
      })();
    }
    dire(m) { return this.file = this.file.catch(() => { }).then(async () => { await this.ouvrir(); const t = await this.sceller(m); while (this.w?.bufferedAmount > 1e6) await dors(30); this.phx("realtime:g-" + this.id, "broadcast", { type: "broadcast", event: "m", payload: { m: t, d: "tel" } }); }); }
    recevoir(m) { this.la = Date.now(); if (m.t === "la") { this.ecart = m.h * 1000 - Date.now(); this.nomPc = m.pc; this.repond?.(); } else if (m.t === "pris") this.pris?.(m); else if (m.t === "retire") { if (this === salon) perdu(); } else this.D.get(m.i)?.suite(m); }
    /** Le PC est-il là ? Sa dernière parole de moins de quinze secondes suffit. */
    async present(delai = 5000) { if (Date.now() - this.la < 15000) return true; return this.demande ||= (async () => { try { const v = new Promise(f => { this.repond = () => f(true); }); await Promise.race([this.dire({ t: "salut", n: hasard(6) }), dors(delai).then(() => { throw 0; })]); return await Promise.race([v, dors(delai).then(() => false)]); } catch { return false; } finally { this.demande = null; } })(); }
    async demander(u, d = {}, ev) {
      if (!await this.present()) throw TypeError("Le PC ne répond pas"); const i = hasard(12), v = (d.method || "GET").toUpperCase(), corps = v === "GET" ? null : new Uint8Array(await new Response(d.body ?? "").arrayBuffer()), n = corps ? Math.ceil(corps.length / BLOC) : 0; if (corps?.length > 30 << 20) return new Response(JSON.stringify({ erreur: "Fichier de plus de 30 Mo. Passe par la maison, ou par ton Drive." }), { status: 413 });
      return new Promise((ok, non) => {
        const K = new Map(); let suivant = 0, tete = null, fin = null, garde = 0; const B = [], r = {
          rater: () => { clearTimeout(garde); this.D.delete(i); ev ? ev.rate() : non(TypeError("coupe")); },
          veiller: ms => { clearTimeout(garde); garde = setTimeout(async () => { if (this.D.has(i)) { this.la = 0; (await this.present()) && !fin ? r.veiller(20000) : r.rater(); } }, ms); },
          suite: m => {
            if (m.t === "fin") { if (m.coupe) return r.rater(); fin = m.n ?? 0; r.veiller(6000); } else if (m.t === "tete") { tete = m; r.veiller(ev ? 40000 : 20000); if (ev && m.s === 200) ev.ouvert(); } else { K.set(m.k, m); r.veiller(ev ? 40000 : 20000); }
            while (K.has(suivant)) { const x = K.get(suivant); K.delete(suivant++); if (x.t === "ev") for (const e of x.e) ev?.dire(e); else B.push(un64(x.d)); }
            if (fin !== null && suivant >= fin && tete) { clearTimeout(garde); this.D.delete(i); if (ev) return ev.fini(tete.s); const h = {}; for (const k in tete.h) h[k] = tete.h[k]; ok(new Response([204, 304].includes(tete.s) ? null : new Blob(B), { status: tete.s, headers: h })); }
          }
        }; this.D.set(i, r); r.veiller(12000); if (ev) ev.arret = () => { clearTimeout(garde); if (this.D.delete(i)) this.dire({ t: "stop", i }).catch(() => { }); };
        this.dire({ t: "req", i, m: v, p: u, h: (Date.now() + this.ecart) / 1000, ...(corps ? { n, g: new Headers(d.headers).get("Content-Type") || "application/octet-stream" } : {}) }).catch(r.rater); for (let k = 0; k < n; k++) this.dire({ t: "corps", i, k, d: b64(corps.subarray(k * BLOC, (k + 1) * BLOC)) }).catch(r.rater);
      });
    }
    fermer() { this.ferme = true; clearTimeout(this.essai); this.w?.close(); }
  }
  let salon = null; const ici_ = () => { const p = pcActif(); if (!p) throw TypeError("Aucun PC"); if (salon?.p !== p) { salon?.fermer(); salon = new Salon(p); } return salon; };

  /* --- à la place de fetch et d'EventSource --- */
  const vraiFetch = window.fetch.bind(window), chemin = u => { const x = new URL(typeof u === "string" ? u : u.url || String(u), location.href); return x.origin === location.origin && /^\/(api|pc)\//.test(x.pathname) ? x.pathname + x.search : ""; }, GARDE = /^\/api\/(conversations|etat|regler|plus\/(apparence|visuels|projet_ia|agents)|conversation\?id=[\w-]+|visuel\?id=[\w-]+)$/;
  window.fetch = async (u, d = {}) => {
    const p = chemin(u); if (!p) return vraiFetch(u, d); const lit = !d.method || d.method === "GET", net = p.replace(/&t=\d+$/, ""), tenu = lit && GARDE.test(net);
    try { const r = await ici_().demander(p, d); if (r.status === 401 && lit) { perdu(); } if (tenu && r.ok) tiroir().then(c => c?.put(net, r.clone())).catch(() => { }); eteint(false); return tenu ? r.clone() : r; }
    catch (x) { const g = tenu && await tiroir().then(c => c?.match(net)).catch(() => null); if (x instanceof TypeError) eteint(true); if (g) return g; throw x; }
  };
  let flux = 0; const vivant = n => { flux += n; try { appli?.travail(flux > 0); } catch { } };
  window.EventSource = class {
    constructor(u) { this.vif = true; let brouillon = ""; vivant(1); const ev = this.ev = { ouvert: () => this.onopen?.(), dire: e => { if (!this.vif) return; if (e.t === "flux") e = { t: "flux", texte: brouillon = brouillon.slice(0, e.de) + e.x }; signaler(e); if (e.t === "fin") { const c = ici; setTimeout(() => fetch("/api/conversation?id=" + c).catch(() => { }), 600); } this.onmessage?.({ data: JSON.stringify(e) }); }, fini: () => this.finir(true), rate: () => this.finir(true) }; ici_().demander(chemin(u), {}, ev).catch(() => this.finir(true)); }
    finir(dit) { if (!this.vif) return; this.vif = false; vivant(-1); if (dit) this.onerror?.(); }
    close() { if (this.vif) { this.finir(false); this.ev.arret?.(); } }
  };
  /* Le téléphone est rangé : une réponse finie ou un accord attendu se signale. */
  const signaler = e => { if (!document.hidden || !appli) return; try { if (e.t === "accord" || e.t === "choix") appli.notifier("GUSTAVE attend ta réponse", String(e.texte || e.question || "").slice(0, 160), ici || ""); else if (e.t === "reponse" && !e.enroute) signaler.der = e.texte; else if (e.t === "fin" && signaler.der) { appli.notifier(titre || "GUSTAVE a fini", signaler.der.replace(/[#*`|]/g, "").trim().slice(0, 240), ici || ""); signaler.der = ""; } } catch { } };

  /* --- ce que la page montre --- */
  const el = (n, p, ...c) => { const e = Object.assign(document.createElement(n), p); e.append(...c.filter(x => x != null)); return e; }, eteint = on => { document.body.classList.toggle("pc-eteint", on); if (!on) document.getElementById("lobandeau")?.remove(); else if (!document.getElementById("tout").hidden) couper(); };
  const poser = async (e, u) => { try { const r = await fetch(u); if (!r.ok) throw 0; if (e.tagName === "IFRAME") { const html = await r.text(); let dit = false; e.onload = () => { if (!dit) { dit = true; e.contentWindow.postMessage({ html }, "*"); } }; e.src = "/cadre.html?" + Date.now(); } else { const o = URL.createObjectURL(await r.blob()); e.src = o; if (e.parentElement?.tagName === "A") e.parentElement.href = o; } } catch { e.alt = "Cette image n'a pas pu arriver"; } };
  const ecran = (...c) => { document.getElementById("loin")?.remove(); document.getElementById("tout").hidden = true; const m = el("main", { id: "loin" }, el("div", {}, ...c)); document.body.append(m); return m; }, fermerEcran = () => { document.getElementById("loin")?.remove(); camera?.(); };
  const nomIci = () => { try { const n = appli?.modele(); if (n) return n; } catch { } const u = navigator.userAgent; return /iPhone/.test(u) ? "iPhone" : /iPad/.test(u) ? "iPad" : /Android/.test(u) ? "Téléphone Android" : "Navigateur"; };

  /* Un lien vers le PC (garder une page, voir une image) : le fichier vient par le tunnel, puis se pose dans les téléchargements du téléphone. */
  const poserFichier = async (b, nom) => { if (appli) appli.enregistrer(nom, b.type.split(";")[0] || "application/octet-stream", btoa(Array.from(new Uint8Array(await b.arrayBuffer()), c => String.fromCharCode(c)).join(""))); else { const u = URL.createObjectURL(b); el("a", { href: u, download: nom }).click(); setTimeout(() => URL.revokeObjectURL(u), 6e4); } };
  document.addEventListener("click", async e => {
    const a = e.target.closest?.("a[href]"); if (!a) return; const h = a.getAttribute("href");
    if (a.classList.contains("photo")) { e.preventDefault(); const s = a.querySelector("img")?.src; if (!s) return; const d = el("dialog", { className: "loupe" }, el("img", { src: s, alt: "Image de GUSTAVE" }), el("div", { className: "paire" }, el("button", { type: "button", textContent: "Enregistrer", onclick: async () => poserFichier(await (await vraiFetch(s)).blob(), `GUSTAVE-${Date.now()}.png`) }), el("button", { type: "button", textContent: "Fermer", onclick: () => d.close() }))); d.onclose = () => d.remove(); document.body.append(d); d.showModal(); }
    else if (a.id === "viplein") { e.preventDefault(); document.getElementById("vicadre").requestFullscreen?.().catch(() => { }); }
    else if (h.startsWith("/api/")) { e.preventDefault(); try { const r = await fetch(h), n = r.headers.get("Content-Disposition")?.match(/filename\*=UTF-8''([^;]+)/)?.[1]; if (!r.ok) throw 0; await poserFichier(await r.blob(), n ? decodeURIComponent(n) : "GUSTAVE.html"); etat("Enregistré dans les téléchargements"); } catch { etat("Le fichier n'a pas pu venir"); } }
  }, true);

  /* --- relier : viser le code du PC --- */
  let suite = null, camera = null;
  const lireCode = t => { const m = String(t).match(/[#&]g=([\w-]+)/); if (!m) return null; try { const d = JSON.parse(T.decode(un64(m[1]))); return un64(d.k).length === 32 ? d : null; } catch { return null; } };
  async function relier(d) {
    const dit = el("p", { role: "status", textContent: "Liaison avec " + d.n + "…" }); ecran(el("h1", { textContent: "GUSTAVE" }), dit); const s = new Salon({ k: d.k, r: d.r }), k = hasard(32), id = hasard(6);
    try { const pris = new Promise(f => { s.pris = f; }); for (let n = 0; n < 4; n++) { await Promise.race([s.dire({ t: "neuf", cle: k, nom: nomIci(), appli: !!appli }), dors(8000).then(() => { throw Error("Pas de connexion à Internet."); })]); const r = await Promise.race([pris, dors(3000)]); if (r) { R.pcs = R.pcs.filter(p => p.nom !== r.pc); R.pcs.push({ id, nom: r.pc, k, ...(d.r ? { r: d.r } : {}) }); R.actif = id; garder(); s.fermer(); await dors(600); fermerEcran(); return entrer(); } } throw Error("Ce code ne répond plus. Affiche-en un nouveau sur le PC."); }
    catch (x) { s.fermer(); accueil(x.message); }
  }
  async function viser(dit) {
    const v = el("video", { playsInline: true, muted: true, autoplay: true, ariaLabel: "Appareil photo" }); let vif = true, f = null; camera = () => { vif = false; f?.getTracks().forEach(t => t.stop()); camera = null; };
    ecran(el("h1", { textContent: "Vise le code" }), el("p", { textContent: "Sur le PC : GUSTAVE, Réglages, Appareils, Téléphone, « Afficher le code »." }), el("div", { className: "viseur" }, v), el("button", { type: "button", textContent: "Annuler", onclick: () => { camera?.(); accueil(); } }));
    try {
      f = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment", width: { ideal: 1280 } } }); if (!vif) return f.getTracks().forEach(t => t.stop()); v.srcObject = f; await v.play(); if (!window.jsQR) await new Promise((ok, non) => document.head.append(el("script", { src: "/jsqr.js", onload: ok, onerror: non }))); const c = el("canvas", {}), g = c.getContext("2d", { willReadFrequently: true });
      while (vif) { if (v.videoWidth) { const e = Math.min(1, 800 / Math.max(v.videoWidth, v.videoHeight)); c.width = v.videoWidth * e; c.height = v.videoHeight * e; g.drawImage(v, 0, 0, c.width, c.height); const q = window.jsQR(g.getImageData(0, 0, c.width, c.height).data, c.width, c.height, { inversionAttempts: "dontInvert" }), d = q && lireCode(q.data); if (d) { camera?.(); try { appli?.vibrer(); } catch { } return relier(d); } } await dors(120); }
    } catch (x) { camera?.(); accueil(x.name === "NotAllowedError" ? "GUSTAVE n'a pas le droit d'utiliser l'appareil photo. Autorise-le dans les réglages du téléphone, ou colle le lien." : "L'appareil photo ne répond pas. Colle le lien du code."); }
  }
  function accueil(erreur) {
    const l = el("input", { placeholder: "https://…#g=…", autocomplete: "off", ariaLabel: "Lien du code" }), dit = el("p", { className: "erreur", role: "alert", textContent: erreur || "" });
    ecran(el("img", { src: "/icone.png", alt: "" }), el("h1", { textContent: R.pcs.length ? "Relier un autre PC" : "GUSTAVE dans ta poche" }), el("p", { textContent: "Vise le code affiché par ton PC. Tout ce que GUSTAVE sait faire là-bas, tu l'as ici." }), dit, el("button", { type: "button", className: "fort", textContent: "Viser le code", onclick: () => viser() }), el("details", {}, el("summary", { textContent: "Coller le lien à la place" }), el("form", { onsubmit: e => { e.preventDefault(); const d = lireCode(l.value); d ? relier(d) : dit.textContent = "Ce lien n'est pas celui d'un code de GUSTAVE."; } }, l, el("button", { textContent: "Relier" }))), R.pcs.length ? el("button", { type: "button", className: "discret", textContent: "Revenir", onclick: () => { fermerEcran(); entrer(); } }) : null);
  }
  /* Le code visé avec l'appareil photo du téléphone ouvre cette page dans le navigateur : d'abord l'application, sinon ici. */
  function arrivee(d) {
    const android = /Android/.test(navigator.userAgent), pomme = /iPhone|iPad/.test(navigator.userAgent), h = location.hash;
    ecran(el("img", { src: "/icone.png", alt: "" }), el("h1", { textContent: "Relier ce téléphone à " + d.n }), ...(android ? [el("p", { textContent: "1. Installe l'application. Android demande d'autoriser ce navigateur à installer : c'est normal, elle ne vient pas du Play Store." }), el("a", { className: "bouton", href: APK, textContent: "Télécharger l'application" }), el("p", { textContent: "2. Reviens ici, puis :" }), el("a", { className: "bouton fort", href: "gustave://relier" + h, textContent: "Ouvrir dans GUSTAVE" })] : pomme ? [el("p", { textContent: "Touche le bouton Partager, puis « Sur l'écran d'accueil ». Ouvre ensuite GUSTAVE depuis son icône : il se relie tout seul." })] : []), el("button", { type: "button", className: android || pomme ? "discret" : "fort", textContent: "Continuer ici", onclick: () => relier(d) }), el("p", { className: "second", textContent: "Le code sert une fois, pendant dix minutes." }));
  }

  /* --- entrer, changer de PC, PC éteint --- */
  async function entrer() { local = true; for (const i of ["neufprojet", "ouvrirhub"]) document.getElementById(i).hidden = false; for (const i of ["ouvrircomp", "ouvrirreglages"]) document.getElementById(i).hidden = true; document.body.classList.add("de-loin"); await suite(); document.getElementById("texte").placeholder = "Ta demande"; ici_accueil(); setTimeout(() => prevoir().catch(() => { }), 4000); }
  /* Les douze dernières conversations sont gardées sur le téléphone, pour les relire quand le PC est éteint. */
  async function prevoir() { const { liste } = await (await fetch("/api/conversations")).json(), c = await tiroir(), der = Object.fromEntries((R.lus ||= {}, Object.entries(R.lus))); for (const x of liste.slice(0, 12)) { if (document.hidden || flux) return; const u = "/api/conversation?id=" + x.id; if (der[x.id] === x.date && await c?.match(u)) continue; if (!(await fetch(u)).ok) continue; R.lus[x.id] = x.date; await dors(400); } R.lus = Object.fromEntries(liste.slice(0, 12).filter(x => R.lus[x.id]).map(x => [x.id, R.lus[x.id]])); garder(); }
  const ici_accueil = () => { if (typeof window.ici_ === "function") window.ici_(); if (partage) { const p = partage; partage = null; recevoir(p); } };
  function perdu() { const p = pcActif(); if (!p || p.perdu) return; p.perdu = true; R.pcs = R.pcs.filter(x => x !== p); R.actif = ""; garder(); salon?.fermer(); salon = null; accueil(`${p.nom} ne connaît plus ce téléphone. Relie-le de nouveau.`); }
  function choisir() {
    const d = el("dialog", { className: "chezqui" }), ligne = p => { const etat_ = el("small", { textContent: "Cherche…" }), s = p === salon?.p ? salon : new Salon(p); s.present().then(o => { etat_.textContent = o ? "Allumé" : "Éteint ou hors ligne"; if (s !== salon) s.fermer(); }); return el("div", { className: "pc", ariaCurrent: String(p === pcActif()) }, el("button", { type: "button", onclick: () => { R.actif = p.id; garder(); location.hash = ""; location.reload(); } }, el("span", { textContent: p.nom }), etat_), el("button", { type: "button", textContent: "Oublier", ariaLabel: "Oublier " + p.nom, onclick: async () => { if (!await sur(`Oublier ${p.nom} ?`, { detail: "Pour revenir, il faudra viser un nouveau code. Retire aussi ce téléphone depuis le PC.", oui: "Oublier", danger: true })) return; R.pcs = R.pcs.filter(x => x !== p); if (R.actif === p.id) R.actif = ""; garder(); caches.delete("gustave-" + p.id); location.hash = ""; location.reload(); } })); };
    const v = (() => { try { return appli?.verrou(); } catch { return undefined; } })(), coche = v === undefined ? null : el("label", { className: "coche" }, el("input", { type: "checkbox", checked: v, onchange: e => appli.poserVerrou(e.target.checked) }), " Demander mon empreinte ou mon code à l'ouverture");
    d.append(el("div", { className: "ligne" }, el("h2", { textContent: "Quel ordinateur ?" }), el("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => d.close() }, ic("fermer"))), el("div", { className: "corps" }, ...R.pcs.map(ligne), el("button", { type: "button", className: "fort", textContent: "Relier un autre PC", onclick: () => { d.close(); viser(); } }), coche)); d.onclose = () => d.remove(); document.body.append(d); d.showModal();
  }
  function couper() { if (document.getElementById("lobandeau")) return; const b = el("div", { className: "bandeau", id: "lobandeau" }, el("span", { textContent: `${pcActif()?.nom || "Le PC"} est éteint ou hors ligne. Tu peux relire ce qui a déjà été ouvert.` }), el("button", { type: "button", textContent: "Lui laisser une demande", onclick: laisser })); document.getElementById("fil").before(b); }
  async function laisser() {
    const t = el("textarea", { rows: 4, maxLength: 4000, required: true, value: document.getElementById("texte").value }), dit = el("p", { className: "erreur", role: "alert" }), d = el("dialog", { className: "chezqui" }, el("div", { className: "ligne" }, el("h2", { textContent: "Pour son retour" }), el("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => d.close() }, ic("fermer"))), el("form", { className: "corps", onsubmit: async e => { e.preventDefault(); try { const s = ici_(); await s.pret; const r = await vraiFetch((s.p.r || RELAIS) + "/rest/v1/rpc/gustave_poser", { method: "POST", headers: { "Content-Type": "application/json", apikey: CLE }, body: JSON.stringify({ canal: s.id, corps: await s.sceller({ t: "plus tard", i: hasard(12), h: Date.now() / 1000, texte: t.value.trim() }) }) }), n = await r.json(); if (!r.ok || n < 1) throw Error(n === -2 ? "Vingt demandes l'attendent déjà." : "La demande n'a pas pu être gardée."); document.getElementById("texte").value = ""; d.close(); etat("Il la fera en se rallumant"); } catch (x) { dit.textContent = x.message.includes("fetch") ? "Pas de connexion à Internet." : x.message; } } }, el("p", { textContent: "Il s'en occupera en se rallumant, dans la journée. La demande part chiffrée." }), t, dit, el("button", { className: "fort", textContent: "Laisser la demande" }))); d.onclose = () => d.remove(); document.body.append(d); d.showModal(); t.focus();
  }

  /* --- « Partager » depuis une autre application du téléphone --- */
  let partage = null; const recevoir = async p => { if (!suite || document.getElementById("tout").hidden) { partage = p; return; } const z = document.getElementById("texte"); if (p.texte) { z.value = (z.value ? z.value + "\n" : "") + p.texte; z.dispatchEvent(new Event("input", { bubbles: true })); } if (p.fichiers?.length) { const D_ = new DataTransfer(); for (const f of p.fichiers) D_.items.add(new File([un64(f.d)], f.nom, { type: f.type })); const i = document.querySelector("#ecrire input[type=file]"); i.files = D_.files; i.dispatchEvent(new Event("change", { bubbles: true })); } z.focus(); };
  function demarrer(f) {
    suite = f; const d = lireCode(location.hash); if (d) { history.replaceState(0, "", "/" + (appli || navigator.standalone ? "" : location.hash)); if (R.pcs.length && navigator.standalone) return entrer(); return appli || navigator.standalone ? relier(d) : arrivee(d); }
    if (!pcActif()) return accueil(); entrer();
  }
  /* Le bouton « Retour » du téléphone : il ferme ce qui est ouvert, du plus proche au plus loin. */
  function retour() { const d = [...document.querySelectorAll("dialog[open]")].pop(), v = i => !document.getElementById(i).hidden; if (d) { if (d.id === "hub" && v("huretour") && document.getElementById("huretour").offsetParent) document.getElementById("huretour").click(); else d.close(); } else if (document.querySelector(".menuici")) document.querySelector(".menuici").remove(); else if (v("visuel")) fermerVisuel(); else if (v("feuille")) fermerFeuille(); else if (document.body.classList.contains("volet")) document.body.classList.remove("volet"); else if (document.body.classList.contains("a-voix-haute")) document.getElementById("ofinir").click(); else return false; return true; }
  function maj(v, u) { if (document.getElementById("lomaj")) return; const b = el("div", { className: "bandeau", id: "lomaj" }, el("span", { textContent: `Version ${v} de l'application disponible.` }), el("a", { className: "lien", href: u, textContent: "Télécharger" }), el("button", { type: "button", className: "rond", ariaLabel: "Plus tard", onclick: () => b.remove() }, ic("fermer"))); document.getElementById("fil").before(b); }
  addEventListener("online", () => salon?.ouvrir()?.catch(() => { })); document.addEventListener("visibilitychange", () => { if (!document.hidden && salon) { salon.attend = 1; salon.ouvrir()?.catch(() => { }); } });
  return { demarrer, choisir, couper, poser, garder: poserFichier, recevoir, retour, maj, ouvrir: id => { if (!document.getElementById("tout").hidden) ouvrir(id); }, relier: t => { const d = lireCode(t); d ? relier(d) : accueil("Ce code n'est pas celui de GUSTAVE."); }, etat: () => ({ pcs: R.pcs.length, la: salon?.la }) };
})();
