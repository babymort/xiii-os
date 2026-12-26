/* GUSTAVE Web, la suite : équipe d'IA, agents, Visi, voix, notifications, pages créées, surveillance. Chargé avant page.js, qui fournit H, $ et api : ici, rien ne s'exécute avant brancherPlus().
   Comme ailleurs, aucun texte reçu n'est jamais interprété comme du HTML. Application développée par Matthieu Lamotte. */
"use strict";
const S = (n, p = {}, ...e) => { const x = document.createElementNS("http://www.w3.org/2000/svg", n); for (const [k, v] of Object.entries(p)) x.setAttribute(k, v); x.append(...e); return x; };
const TRACES = {
  perso: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.5 20c.8-3.6 3.8-5.5 7.5-5.5s6.7 1.9 7.5 5.5", ias: "M6 8.500a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM18 8.500a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM12 20.500a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM7.3 8.200l3.5 7.500M16.7 8.200l-3.5 7.500M8.5 6h7",
  moteur: "M4 17a8 8 0 1 1 16 0M12 17l4.5-6M7 20h10", savoir: "M5 5.500A2.5 2.5 0 0 1 7.5 3H19v15H7.500A2.5 2.5 0 0 0 5 20.500zM5 20.500A2.5 2.5 0 0 0 7.5 21H19v-3", limites: "M12 3l7.5 3v5.500c0 4.6-3.1 8-7.5 9.5-4.4-1.5-7.5-4.9-7.5-9.500V6zM9 12l2.2 2.200L15.3 10",
  appareils: "M3 5h12v9H3zM6.5 18h5M17 9h4v11h-4z", "ce-pc": "M3 4.500h18v11.500H3zM9 20h6M12 16v4", poignee: "M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01", haut: "M6 14l6-6 6 6", bas: "M6 10l6 6 6-6", plus: "M12 5v14M5 12h14", jouer: "M8 5.500v13l10.5-6.500z", stop: "M7 7h10v10H7z", page: "M6 3h8l4 4v14H6zM14 3v4h4", oter: "M5 7h14M10 7V4.500h4V7M7 7l1 13h8l1-13", image: "M4 5h16v14H4zM4 16l4.5-4.5 4 4 2.5-2.5 5 5M15.5 9.500h.01", texte: "M5 6h14M5 11h14M5 16h9"
};
const ic = n => { const s = S("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, S("path", { d: TRACES[n] || TRACES.page })); s.classList.add("ic", "i-" + n); return s; };
const plusApi = (n, d) => api("/api/plus/" + n, d), mot = (n, un, des) => `${n} ${n > 1 ? des : un}`, virgule = n => String(n).replace(".", ",");
const SIGLES = { gustave: "Gu", claude: "Cl", chatgpt: "Ch", gemini: "Ge", hybride: "Hy" }, sigle = k => { const e = H("span", { className: "sigle s-" + k, ariaHidden: "true", textContent: SIGLES[k] || "?" }); return e; };
const champ = (nom, e, dit) => { e.id ||= "c" + Math.random().toString(36).slice(2, 9); return H("div", { className: "champ" }, H("label", { htmlFor: e.id, textContent: nom }), e, dit ? H("p", { className: "second", textContent: dit }) : null); };
const choixDe = (L, v, f, plus = {}) => { const e = H("select", { onchange: () => f(e.value), ...plus }, ...L.map(([k, n]) => H("option", { value: k, textContent: n }))); e.value = v; return e; };
const inter = (on, nom, f) => { const e = H("button", { type: "button", className: "inter", role: "switch", ariaLabel: nom, onclick: async () => { e.disabled = true; try { await f(e.ariaChecked !== "true"); } finally { e.disabled = false; } } }); e.ariaChecked = String(!!on); return e; };
const segment = (nom, L, v, f) => { const g = H("div", { className: "segment", role: "radiogroup", ariaLabel: nom }, ...L.map(([k, n]) => { const b = H("button", { type: "button", role: "radio", textContent: n, onclick: () => { for (const x of g.children) x.ariaChecked = String(x === b); f(k); } }); b.ariaChecked = String(k === v); return b; })); g.onkeydown = e => { const p = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!p) return; e.preventDefault(); const B = [...g.children], b = B[(B.indexOf(document.activeElement) + p + B.length) % B.length]; b.focus(); b.click(); }; return g; };
const lignePlus = (nom, dit, ...g) => H("div", { className: "choix reglage" }, H("div", {}, H("b", { textContent: nom }), dit ? H("p", { textContent: dit }) : null), g.length ? H("div", { className: "gestes" }, ...g) : null);
const tete = (nom, dit) => H("div", { className: "tete" }, H("h3", { textContent: nom }), dit ? H("p", { className: "second", textContent: dit }) : null);

/* --- messages en haut à droite, et la cloche --- */
let vuAvis = -1, avisSuite = 0, tele = [];
function avertir(a) {
  if (typeof RAPIDE !== "undefined" && RAPIDE) return; const mal = a.genre === "erreur", oter = () => { m.classList.add("part"); setTimeout(() => m.remove(), 180); };
  const m = H("div", { className: "message m-" + (a.genre || "info"), role: mal ? "alert" : "status" }, H("div", {}, H("b", { textContent: a.titre }), a.texte ? H("p", { textContent: a.texte }) : null, a.vers && local ? H("button", { type: "button", className: "lien", textContent: mal ? "Régler ça" : "Voir", onclick: () => { oter(); ouvrirHub(a.vers); } }) : null), H("button", { type: "button", className: "rond", ariaLabel: "Fermer ce message", onclick: oter }, S("svg", { viewBox: "0 0 24 24" }, S("path", { d: "M18 6 6 18M6 6l12 12" }))));
  const boite = document.querySelector("dialog[open]") || document.body; if ($("messages").parentNode !== boite) boite.append($("messages")); $("messages").append(m); while ($("messages").childElementCount > 3) $("messages").firstChild.remove();
  let t = 0; const partir_ = () => { t = setTimeout(oter, mal ? 14000 : 7000); }; m.onpointerenter = m.onfocusin = () => clearTimeout(t); m.onpointerleave = m.onfocusout = partir_; partir_();
}
async function suivreAvis() {
  clearTimeout(avisSuite); let r = null; if (!document.hidden) try { r = await plusApi("avis"); } catch { }
  if (r) { $("nneufs").hidden = !r.neufs; $("nneufs").textContent = r.neufs > 9 ? "9+" : r.neufs || ""; $("cloche").ariaLabel = r.neufs ? `Notifications, ${r.neufs} à lire` : "Notifications"; if (vuAvis >= 0) for (const a of r.L.filter(x => x.n > vuAvis).reverse().slice(-3)) avertir(a); vuAvis = r.dernier; tele = r.telechargements; dessinerLisere(); if ($("nouvelles").open) dessinerNouvelles(r); }
  avisSuite = setTimeout(suivreAvis, tele.length ? 1500 : 6000);
}
/* Un trait fin en bas de l'écran tant que quelque chose se télécharge. */
function dessinerLisere() {
  const x = tele[0]; $("lisere").hidden = !x; if (!x) return; const p = x.part, t = `${x.nom}${p === null ? "" : ", " + Math.floor(100 * p) + "\u00a0%"}${x.go >= .1 ? ` sur ${virgule(x.go)}\u00a0Go` : ""}${tele.length > 1 ? `, et ${mot(tele.length - 1, "autre", "autres")}` : ""}`;
  $("liserebarre").style.transform = `scaleX(${p ?? 1})`; $("liserebarre").classList.toggle("vague", p === null); $("liseredit").textContent = t; $("lisere").ariaLabel = "Téléchargement : " + t;
}
const ditQuand = t => { const d = new Date(t * 1000), j = new Date().toDateString() === d.toDateString(); return d.toLocaleString("fr-FR", j ? { hour: "2-digit", minute: "2-digit" } : { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }); };
function dessinerNouvelles(r, ou = $("lnouvelles")) {
  ou.replaceChildren(...r.telechargements.map(x => H("div", { className: "etatia" }, H("b", { textContent: x.nom }), H("p", { textContent: x.part === null ? "Téléchargement en cours" : `${Math.floor(100 * x.part)} % sur ${virgule(x.go)} Go` }), H("progress", { max: 1, ...(x.part === null ? {} : { value: x.part }), ariaLabel: "Téléchargement de " + x.nom }))),
    ...r.L.map(a => H("div", { className: "nouvelle m-" + a.genre }, H("div", {}, H("b", { textContent: a.titre }), a.texte ? H("p", { textContent: a.texte }) : null, H("small", { textContent: ditQuand(a.t) })), a.vers ? H("button", { className: "petit", textContent: "Voir", ariaLabel: "Voir : " + a.titre, onclick: () => ouvrirHub(a.vers) }) : null)),
    ...r.L.length ? [H("button", { className: "discret", textContent: "Tout effacer", onclick: async () => { dessinerNouvelles(await plusApi("avis", { faire: "vider" }), ou); suivreAvis(); } })] : r.telechargements.length ? [] : [H("p", { className: "second", textContent: "Rien pour l'instant. Une installation finie, une IA déconnectée ou une erreur s'affichera ici." })]);
}
async function ouvrirNouvelles() { try { dessinerNouvelles(await plusApi("avis")); $("nouvelles").showModal(); await plusApi("avis", { faire: "lus" }); suivreAvis(); } catch (x) { etat(x.message); } }
/* La personne commence à écrire : si le modèle se reposait, il revient pendant qu'elle tape. */
let eveil = 0; function reveiller() { if (typeof local === "undefined" || !local || Date.now() - eveil < 60000) return; eveil = Date.now(); plusApi("avis", { faire: "eveil" }).catch(() => {}); }
function conseilVitesse() {
  const b = H("div", { className: "accord" }, H("div", {}, H("b", { textContent: "GUSTAVE peut se régler pour ce PC" }), H("p", { className: "second", textContent: "Il essaie son moteur de plusieurs façons et garde la plus rapide. Trois à quinze minutes, sans rien changer d'autre. Une question l'interrompt." })),
    H("div", { className: "b" }, H("button", { textContent: "Plus tard", onclick: () => faire("plus-tard") }), H("button", { className: "fort", textContent: "Régler", onclick: () => faire("regler") })));
  const faire = async f => { b.querySelectorAll("button").forEach(x => { x.disabled = true; }); try { await api("/api/regler", { s: "vitesse", f }); if (f === "regler") ouvrirHub("vitesse"); } catch (x) { etat(x.message); } montres = ""; pc(); }; return b;
}

/* --- qui répond : la liste que l'on range --- */
async function lireEquipe() { try { mode.equipe = await plusApi("equipe"); dessinerMode(); } catch { } }
async function changerEquipe(L) {
  $("moerreur").textContent = "";
  if (ici && !occupe) { try { mode = { ...mode, ...(await conversation({ faire: "regler", equipe: L })).mode }; } catch (x) { $("moerreur").textContent = x.message; } }
  else if (ici) $("moerreur").textContent = "Attends la fin de sa réponse.";
  else if (!L) { mode.liste = null; await lireEquipe(); }
  else { const q = mode.equipe; mode.liste = L; const N = L.map(x => ({ ...q.liste.find(y => y.id === x.id), ...x })), on = N.filter(x => x.on); if (!on.length) $("moerreur").textContent = "Garde au moins une IA cochée."; else mode.equipe = { ...q, liste: N, propre: true, resume: on.length === 1 ? on[0].nom + " seul" : on[0].nom + ", puis " + on[1].nom + (on.length > 2 ? ` et ${mot(on.length - 2, "autre", "autres")}` : "") }; }
  dessinerMode(); pc();
}
function listeEquipe(q, garder) {
  const annonce = H("p", { className: "cache", role: "status" }), ol = H("ol", { className: "equipe", ariaLabel: "Ordre des IA" }), lire = () => [...ol.children].map(l => ({ id: l.dataset.id, on: l.dataset.on === "1", passe: l.dataset.passe }));
  const numeros = () => { let n = 0; for (const l of ol.children) l.querySelector(".rang").textContent = l.dataset.on === "1" ? ++n : ""; }, fini = () => { numeros(); garder(lire()); };
  const bouger = (l, sens) => { const v = sens < 0 ? l.previousElementSibling : l.nextElementSibling; if (!v) return; sens < 0 ? v.before(l) : v.after(l); annonce.textContent = `${l.dataset.nom}, place ${[...ol.children].indexOf(l) + 1} sur ${ol.childElementCount}`; };
  const seule = q.liste.length < 2;
  for (const x of q.liste) {
    const l = H("li", { className: seule ? "ia seule" : "ia" }); Object.assign(l.dataset, { id: x.id, on: x.on ? "1" : "", passe: x.passe, nom: x.nom });
    const p = H("button", { type: "button", className: "poignee", ariaLabel: `Déplacer ${x.nom}. Flèches haut et bas`, hidden: seule }, ic("poignee"));
    p.onkeydown = e => { const s = { ArrowUp: -1, ArrowDown: 1 }[e.key]; if (!s) return; e.preventDefault(); bouger(l, s); p.focus(); fini(); };
    p.onpointerdown = e => { if (e.button) return; e.preventDefault(); l.classList.add("tenu"); document.body.style.cursor = "grabbing"; const avant = lire().map(y => y.id).join(), suivre_ = m => { const h = l.previousElementSibling, b = l.nextElementSibling, c = r => r.top + r.height / 2; if (h && m.clientY < c(h.getBoundingClientRect())) bouger(l, -1); else if (b && m.clientY > c(b.getBoundingClientRect())) bouger(l, 1); }, lacher = () => { for (const [n, f] of [["pointermove", suivre_], ["pointerup", lacher], ["pointercancel", lacher]]) document.removeEventListener(n, f); document.body.style.cursor = ""; l.classList.remove("tenu"); if (avant !== lire().map(y => y.id).join()) fini(); }; for (const [n, f] of [["pointermove", suivre_], ["pointerup", lacher], ["pointercancel", lacher]]) document.addEventListener(n, f); };
    const c = inter(x.on, `Utiliser ${x.nom}`, on => { l.dataset.on = on ? "1" : ""; c.ariaChecked = String(on); fini(); });
    l.append(p, H("span", { className: "rang" }), sigle(x.id), H("div", { className: "qui" }, H("b", { textContent: x.nom + (x.modele ? ", " + x.modele : "") }), H("small", { textContent: x.repos ? `Sa limite est atteinte. De retour ${x.repos.startsWith("le ") ? x.repos : "à " + x.repos}.` : x.dit })),
      x.id === "gustave" ? H("small", { className: "surpc", textContent: "Sur ce PC" }) : segment(`Avant de confier à ${x.nom}`, [["auto", "Auto"], ["demander", "Demander"]], x.passe, v => { l.dataset.passe = v; fini(); }), ...seule ? [] : [c]); ol.append(l);
  }
  numeros(); return H("div", {}, ol, annonce);
}
const refaireAvec = e => { if (invite || !mode.equipe) return []; const L = mode.equipe.liste.filter(x => x.id !== (e.par || "gustave")); if (!L.length) return []; if (L.length === 1) return [petit("Avec " + L[0].nom, ev => refaireSous(ev.target, L[0].id))]; const b = petit("Avec…", () => { b.ariaExpanded = "true"; b.replaceWith(...L.map(x => petit("Avec " + x.nom, ev => refaireSous(ev.target, x.id)))); }, { ariaLabel: "Refaire avec une autre IA" }); b.ariaExpanded = "false"; return [b]; };
function chacun(V) { return H("details", { className: "chacun" }, H("summary", { textContent: `Ce que chacun a répondu (${V.length})` }), ...V.map(v => H("div", {}, H("p", { className: "par" }, sigle(v.par), (NOMS_IA[v.par] || "GUSTAVE") + (v.titre ? ", " + v.titre : "")), mise(v.texte)))); }

/* --- les pages créées, à côté de la conversation --- */
let vueActuelle = "";
function visuelVu(e) { poser(H("button", { className: "carte-page", onclick: () => ouvrirVisuel(e.id, e.titre) }, ic("page"), H("span", {}, H("b", { textContent: e.titre }), H("small", { textContent: "Page à regarder" })))); if (e.i !== undefined && !RAPIDE) ouvrirVisuel(e.id, e.titre); }
function ouvrirVisuel(id, t) {
  if (RAPIDE) return open(voie("/api/visuel?id=" + id)); vueActuelle = id; $("vititre").textContent = t; const u = voie(`/api/visuel?id=${id}`), f = H("iframe", { title: t, src: u + "&t=" + Date.now() }); f.setAttribute("sandbox", "allow-scripts allow-modals"); f.referrerPolicy = "no-referrer"; $("vicadre").replaceChildren(f);
  $("viplein").href = u; $("vigarder").href = u + "&garder"; $("viversion").hidden = true; $("visuel").hidden = false; document.body.classList.add("avec-visuel");
  if (local) plusApi("visuels").then(r => { const n = r.L.find(x => x.id === id)?.versions || 1; if (n < 2 || vueActuelle !== id) return; $("viversion").replaceChildren(...Array.from({ length: n }, (_, k) => H("option", { value: k, textContent: "Version " + (k + 1) }))); $("viversion").value = n - 1; $("viversion").hidden = false; }, () => {});
}
function fermerVisuel() { if ($("visuel").hidden) return; $("visuel").hidden = true; $("vicadre").replaceChildren(); vueActuelle = ""; document.body.classList.remove("avec-visuel"); }

/* --- la voix --- */
let voixR = null, lecture = null, aLire = false;
const lireVoix = () => plusApi("parole").then(r => { voixR = r.reglage; return r; }, () => null);
function ecouterSous(e) { return invite || typeof local === "undefined" || !local || !voixR?.voix || e.n === undefined && !e.texte ? null : petit("Écouter", ev => lire(e.texte, ev.target)); }
/* Une réponse est lue phrase après phrase : la première part tout de suite, la suite se prépare pendant ce temps. */
async function lire(t, b, plus = {}) {
  if (lecture) { const m = lecture.b === b; lecture.fin(); if (m) return; }
  const P = []; for (const x of t.replace(/```[\s\S]*?(```|$)/g, " ").match(/[^.!?\n]+[.!?]*\s*|\n+/g) || []) { if (P.length && (P.at(-1) + x).length < 220) P[P.length - 1] += x; else if (x.trim()) P.push(x); }
  const dit = b?.textContent, L = lecture = { b, vif: true, a: null, fin() { this.vif = false; this.a?.pause(); if (surPc()) plusApi("oreille", { faire: "reprendre" }).catch(() => {}); if (b) b.textContent = dit; if (lecture === this) lecture = null; humeurVisi("veille"); } }; if (b) b.textContent = "Arrêter"; if (surPc()) plusApi("oreille", { faire: "pause", duree: 120 }).catch(() => {});
  const son = async x => { const r = await fetch("/api/plus/parole", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ faire: "dire", texte: x, ...plus }) }); if (!r.ok) throw Error((await r.json().catch(() => ({}))).erreur || "La voix ne répond pas"); return URL.createObjectURL(await r.blob()); };
  try { let suivant = son(P[0] || t); for (let i = 0; i < Math.max(1, P.length) && L.vif; i++) { const u = await suivant; suivant = P[i + 1] ? son(P[i + 1]) : null; suivant?.catch(() => {}); if (!L.vif) break; await jouer(u, L); URL.revokeObjectURL(u); } } catch (x) { avertir({ titre: "GUSTAVE n'a pas pu parler", texte: x.message, genre: "erreur", vers: "voix" }); }
  if (L.vif) L.fin();
}
function jouer(u, L) {
  return new Promise((ok, non) => {
    const a = L.a = new Audio(u); a.onended = a.onpause = ok; a.onerror = () => non(Error("Ce son ne se lit pas")); humeurVisi("parole");
    try { const c = jouer.c ||= new AudioContext(), s = c.createMediaElementSource(a), n = c.createAnalyser(), v = new Uint8Array(n.fftSize = 512); s.connect(n); n.connect(c.destination); c.resume(); const battre = () => { if (a.paused || !L.vif) return; n.getByteTimeDomainData(v); visi?.voice(Math.min(1, Math.max(...v.map(x => Math.abs(x - 128))) / 70)); requestAnimationFrame(battre); }; a.onplaying = battre; } catch { }
    a.play().catch(non);
  });
}
function finLue() { if (!voixR?.auto || !voixR.voix || !local) return; const r = [...$("fil").querySelectorAll(".rep")].at(-1), b = r && [...r.querySelectorAll(".petit")].find(x => x.textContent === "Écouter"); b?.click(); }

/* --- Visi, à côté de la zone de saisie. Il ne calcule rien quand il n'a rien à dire : au repos, une clignée toutes les dix secondes. --- */
let visi = null, visiVue = null, visiActif = false, visiAttente = null, visiAvant = 0, visiNom = "", visiArret = 0, visiClin = 0, allure = null;
function visiImage(f) { visiAttente = f; if (visiActif) requestAnimationFrame(function pas(t) { if (!visiActif || visiAttente !== f) return; if (t - visiAvant < 30) return requestAnimationFrame(pas); visiAvant = t; visiAttente = null; f(t); }); return 1; }
function visiAnnuler() { visiAttente = null; }
function visiMarche(on) { if (on === visiActif) return; visiActif = on; if (on && visiAttente) visiImage(visiAttente); }
function chargerVisi() { return window.VISI ? Promise.resolve() : chargerVisi.p ||= new Promise((ok, non) => { document.head.append(H("script", { src: "/visi.js", onload: ok, onerror: () => non(Error("Visi n'a pas pu se charger")) })); }); }
const calme = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
const nuance = (h, vers, part) => "#" + [1, 3, 5].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * (1 - part) + vers * part).toString(16).padStart(2, "0")).join("");
/* La couleur choisie habille ses humeurs de tous les jours ; la surprise ou la colère gardent la leur, à peine teintée. */
function creerVisi(v) { const h = allure.teintes[v.teinte], l = h && [nuance(h, 255, .55), h, nuance(h, 0, .45)], c = h && { tint: h, feelings: Object.fromEntries(["calm", "neutral", "curious", "warm", "docile"].map(n => [n, l])) }; return VISI.createVisi({ figure: v.figure, ...(v.tete ? { head: v.tete } : {}), ...(v.corps ? { body: v.corps } : {}), followPointer: false, restingMood: "calm", expressiveness: v.expressif / 100, ballWhileWorking: v.boule, ...(c ? { colours: c } : {}) }); }
async function poserVisi() {
  visiVue?.destroy(); visiVue = visi = null; $("visi")?.remove(); const v = allure?.visi; document.body.classList.remove("visi-gauche", "visi-dessus"); if (!v || v.place === "non" || RAPIDE) return;
  try { await chargerVisi(); const c = H("canvas"), b = H("div", { id: "visi", ariaHidden: "true" }, c); $("ecrire").prepend(b); document.body.classList.add("visi-" + v.place); visi = creerVisi(v); visiVue = VISI.mount(c, visi, { framing: "face", target: { x: 0, y: 0 } }); visiNom = ""; humeurVisi("veille"); } catch (x) { console.warn(x); $("visi")?.remove(); visi = null; document.body.classList.remove("visi-gauche", "visi-dessus"); }
}
function humeurVisi(n) {
  if (!visi || n === visiNom || n === "parole" && visiNom === "parole") return; visiNom = n; clearTimeout(visiArret); clearTimeout(visiClin); visiMarche(true);
  if (n === "veille") { visi.idle(); visi.voice(null); visi.feel(null); visiArret = setTimeout(() => { visiMarche(false); cligner(); }, 2500); return; }
  if (calme()) { visiArret = setTimeout(() => visiMarche(false), 900); }
  if (n === "ecoute") { visi.listen(); visi.feel("curious", { over: .3 }); visiArret = setTimeout(() => { if (visiNom === "ecoute") visiMarche(false); }, 4000); } else if (n === "reflexion") { visi.think(); visi.feel("curious"); } else if (n === "travail") { visi.work(); visi.feel("calm"); } else { visi.speak(); visi.feel("warm", { over: .4, settleMotion: true }); }
}
function cligner() { if (calme() || document.hidden) return; visiClin = setTimeout(() => { if (visiNom !== "veille") return; visiMarche(true); setTimeout(() => { if (visiNom === "veille") { visiMarche(false); cligner(); } }, 1200); }, 10000); }

/* --- le thème --- */
function poserTheme(t) { const r = document.documentElement; r.dataset.mode = t.mode; r.dataset.accent = t.accent; r.dataset.taille = t.taille; try { localStorage.setItem("theme", JSON.stringify(t)); } catch { } }
function themeGarde() { try { const t = JSON.parse(localStorage.getItem("theme")); if (t) poserTheme(t); } catch { } }

/* --- une fenêtre déjà faite, montrée dans la troisième colonne des réglages --- */
let accroche = null;
async function accrocher(x) {
  const d = $(({ effort: "effort", grandes: "grandes", comps: "comps", voisins: "voisins", melange: "melange", reglages: "reglages" })[x.vers]), c = d.querySelector(".corps"); accroche = { d, c }; const t = H("h3", { textContent: x.nom });
  d.showModal = () => { $("hupage").replaceChildren(t, c); }; d.close = () => {}; Object.defineProperty(d, "open", { configurable: true, get: () => true }); $("hupage").classList.add("accroche"); await $(VERS[x.vers]).onclick();
}
function decrocher() { if (!accroche) return; const { d, c } = accroche; accroche = null; delete d.showModal; delete d.close; delete d.open; d.append(c); $("hupage").classList.remove("accroche"); d.dispatchEvent(new Event("close")); }

/* --- les pages des réglages dessinées ici --- */
const tenterPlus = f => async (...a) => { hdire(); try { return await f(...a); } catch (x) { hdire(x.message, true); } }, sousMenu = () => dessinerHub().catch(() => {});
const PAGES = {
  async equipe(ou, x, r) {
    r ||= await plusApi("equipe"); mode.equipe = ici || mode.liste ? mode.equipe : r; const refaire_ = r2 => { PAGES.equipe(ou, x, r2); sousMenu(); pc(); };
    ou.replaceChildren(tete(x.nom, "GUSTAVE descend cette liste et confie chaque demande à la première IA qui sait la faire. Une question simple reste sur ce PC s'il est en tête."), listeEquipe(r, tenterPlus(async L => refaire_(await plusApi("equipe", { faire: "liste", liste: L })))),
      r.liste.length < 2 ? lignePlus("Une seule IA pour l'instant", "Relie Claude, ChatGPT ou Gemini avec le compte que tu as déjà : elles s'ajoutent à cette liste.", H("button", { className: "fort", textContent: "Relier", onclick: () => montrerRub("grandes") })) : H("p", { className: "second", textContent: "Auto : la demande part sans rien te demander. Demander : une carte d'abord. Si tu refuses, la suivante de la liste est proposée." }),
      ...r.jauge.length ? [H("h4", { textContent: "Ta limite Claude" }), H("div", { className: "jauges" }, ...jauges(r.jauge, r.reserve)), H("p", { className: "second", textContent: `Au-delà de ${r.reserve} %, GUSTAVE demande toujours avant de confier quelque chose à Claude.` })] : [],
      H("h4", { textContent: "Ce qui est personnel" }), lignePlus("Une question qui semble personnelle", "Santé, argent, mots de passe, mails. Une confidence reste toujours sur ce PC, sauf avec « Comme les autres ».", choixDe(Object.entries(r.persos), r.perso, tenterPlus(async v => refaire_(await plusApi("equipe", { faire: "perso", valeur: v }))), { ariaLabel: "Une question qui semble personnelle" })));
    for (const k of ["claude", "chatgpt", "gemini"]) if (r.liste.some(y => y.id === k)) { if (!ou.querySelector(".modeles")) ou.append(H("h4", { textContent: "Le modèle de chacune" }), H("div", { className: "modeles" })); plusApi("equipe", { faire: "modeles", ia: k }).then(m => ou.querySelector(".modeles")?.append(lignePlus(r.noms[k], "", choixDe(m.modeles.map(y => [y.id, y.nom]), r.liste.find(y => y.id === k).id === "claude" ? m.modeles.find(y => y.nom === r.liste.find(z => z.id === k).modele)?.id || "" : r.liste.find(y => y.id === k).modele || "", tenterPlus(async v => refaire_(await plusApi("equipe", { faire: "modele", ia: k, valeur: v }))), { ariaLabel: "Modèle de " + r.noms[k] }))), () => {}); }
  },
  async hybride(ou, x, r) {
    r ||= await plusApi("equipe"); const h = r.hybride, N = Object.entries(r.noms), envoyer_ = tenterPlus(async d => { PAGES.hybride(ou, x, await plusApi("equipe", { faire: "hybride", ...d })); sousMenu(); });
    const dessin = m => { const g = S("svg", { viewBox: "0 0 200 72", "aria-hidden": "true" }), t = (a, b, c, d) => g.append(S("path", { d: `M${a} ${b}C${(a + c) / 2} ${b} ${(a + c) / 2} ${d} ${c} ${d}` })), p = (a, b, k) => g.append(S("circle", { cx: a, cy: b, r: 6, class: k || "" })); [14, 36, 58].forEach((y, i) => { t(20, 36, 100, y); t(100, y, 180, 36); if (m === "sequence") g.append(S("rect", { x: 48 + i * 2, y: (36 + y) / 2 - 3, width: 12, height: 6, rx: 3, class: "part" })); p(100, y); }); p(20, 36, "q"); p(180, 36, "f"); g.classList.add("schema"); return g; };
    ou.replaceChildren(tete(x.nom, "Plusieurs IA répondent, GUSTAVE en fait une seule réponse. Chaque IA cochée consomme ses crédits."), ...N.length < 2 ? [lignePlus("Il faut au moins deux IA", "Relie Claude, ChatGPT ou Gemini d'abord.", H("button", { className: "fort", textContent: "Relier", onclick: () => montrerRub("grandes") }))] : [
      lignePlus("Réponse hybride", h.on ? "Elle a sa place dans la liste des priorités." : "Allumée, elle apparaît dans la liste des priorités, à la place que tu choisis.", ...h.on ? [H("button", { textContent: "Choisir sa place", onclick: () => montrerRub("equipe") })] : [], inter(h.on, "Réponse hybride", on => envoyer_({ on }))),
      H("div", { className: "cartes deux", role: "radiogroup", ariaLabel: "Façon de travailler" }, ...Object.entries(r.modes).map(([k, [n, d]]) => { const b = H("button", { type: "button", role: "radio", className: "carte-choix", onclick: () => envoyer_({ mode: k }) }, dessin(k), H("b", { textContent: n }), H("small", { textContent: d })); b.ariaChecked = String(h.mode === k); return b; })),
      H("h4", { textContent: "Qui participe" }), ...N.map(([k, n]) => H("label", { className: "coche ligne-ia" }, H("input", { type: "checkbox", checked: h.avec.includes(k), onchange: e => envoyer_({ avec: e.target.checked ? [...h.avec, k] : h.avec.filter(y => y !== k) }) }), sigle(k), n)),
      H("h4", { textContent: "La synthèse" }), lignePlus("Qui réunit les réponses", "Auto prend la plus capable de celles qui ont répondu.", choixDe([["auto", "Auto"], ...N], h.synthese, v => envoyer_({ synthese: v }), { ariaLabel: "Qui réunit les réponses" })), lignePlus("Montrer ce que chacune a répondu", "Repliées sous la réponse finale.", inter(h.montrer, "Montrer ce que chacune a répondu", on => envoyer_({ montrer: on })))]);
  },
  async agents(ou, x) { await dessinerAgents(ou, x); },
  async personnalite(ou, x, r) {
    r ||= await plusApi("personnalite"); const t = H("textarea", { rows: 4, maxLength: 1200, value: r.texte, placeholder: "Parle-moi comme un chef opérateur : court, concret, avec le vocabulaire du plateau." }), envoyer_ = tenterPlus(async d => { PAGES.personnalite(ou, x, await plusApi("personnalite", d)); sousMenu(); });
    ou.replaceChildren(tete(x.nom, "Sa façon de parler, avec toutes les IA. Elle ne change ni ce qu'il sait, ni ce qu'il a le droit de faire."), H("div", { className: "cartes", role: "radiogroup", ariaLabel: "Personnalité" }, ...r.L.map(p => { const b = H("button", { type: "button", role: "radio", className: "carte-choix", onclick: () => p.id === "perso" && !r.texte ? t.focus() : envoyer_({ choix: p.id }) }, H("b", { textContent: p.nom }), H("small", { textContent: p.dit }), p.ex ? H("q", { textContent: p.ex }) : null); b.ariaChecked = String(p.id === r.choix); return b; })),
      H("form", { className: "fregle", onsubmit: e => { e.preventDefault(); envoyer_({ texte: t.value, choix: t.value.trim() ? "perso" : r.choix === "perso" ? "equilibre" : r.choix }); } }, champ("La mienne : comment doit-il parler ?", t), H("button", { textContent: "Enregistrer et l'utiliser" })));
  },
  async visi(ou, x) {
    allure = await plusApi("apparence"); let v = { ...allure.visi }, vue = null, moi = null; const toile = H("canvas"), scene = H("div", { className: "scene" }, toile), dit = H("p", { className: "second" });
    const monter = () => { vue?.destroy(); try { moi = creerVisi(v); vue = VISI.mount(toile, moi, { framing: "bust", target: { x: 0, y: 0 } }); visiMarche(true); } catch (y) { dit.textContent = "Visi a besoin de l'accélération graphique du navigateur."; } };
    const garder = tenterPlus(async d => { v = { ...v, ...d }; monter(); allure = await plusApi("apparence", { visi: v }); v = { ...allure.visi }; choisir_(); sousMenu(); }), F = Object.entries(allure.figures), groupe = H("div", { className: "pastilles", role: "radiogroup", ariaLabel: "Personnage" }), teintes = H("div", { className: "teintes", role: "radiogroup", ariaLabel: "Couleur" });
    const choisir_ = () => { groupe.replaceChildren(...F.map(([k, n]) => { const b = H("button", { type: "button", role: "radio", textContent: n, onclick: () => garder({ figure: k, tete: "", corps: "" }) }); b.ariaChecked = String(k === v.figure && !v.tete && !v.corps); return b; })); teintes.replaceChildren(...Object.entries(allure.teintes).map(([k, c]) => { const b = H("button", { type: "button", role: "radio", className: "teinte", ariaLabel: k, title: k, onclick: () => garder({ teinte: k }) }, H("span")); b.firstChild.style.background = c || "conic-gradient(#f0a050,#ff6f9f,#4f8dff,#4cc38a,#f0a050)"; b.ariaChecked = String(k === v.teinte); return b; })); };
    const jouerEtat = (n, f) => H("button", { type: "button", textContent: n, onclick: () => { if (!moi) return; f(moi); setTimeout(() => { moi.idle(); moi.feel(null); }, 3200); } });
    ou.replaceChildren(H("div", { className: "deuxcols" }, H("div", { className: "colvisi" }, scene, H("div", { className: "pastilles" }, jouerEtat("Écoute", m => { m.listen(); m.feel("curious"); }), jouerEtat("Réfléchit", m => { m.think(); m.feel("curious"); }), jouerEtat("Travaille", m => m.work()), jouerEtat("Parle", m => { m.speak(); m.feel("warm"); })), dit),
      H("div", { className: "colreg" }, tete(x.nom, "Le visage de GUSTAVE, à côté de la zone de saisie. Au repos il ne calcule presque rien."), champ("Où le voir", choixDe(Object.entries(allure.places), v.place, k => garder({ place: k }).then(poserVisi))), H("h4", { textContent: "Personnage" }), groupe,
        H("div", { className: "paire2" }, champ("Tête", choixDe([["", "D'origine"], ...Object.entries(allure.tetes)], v.tete, k => garder({ tete: k }))), champ("Corps", choixDe([["", "D'origine"], ...Object.entries(allure.corps)], v.corps, k => garder({ corps: k })))), H("h4", { textContent: "Couleur" }), teintes,
        champ("Expressivité", H("input", { type: "range", min: 0, max: 100, step: 5, value: v.expressif, onchange: e => garder({ expressif: +e.target.value }) })), lignePlus("Se met en boule quand il travaille", "", inter(v.boule, "Se met en boule quand il travaille", async on => { await garder({ boule: on }); PAGES.visi(ou, x); })))));
    choisir_(); try { await chargerVisi(); monter(); } catch (y) { dit.textContent = y.message; }
    const fin = new MutationObserver(() => { if (!toile.isConnected || !$("hub").open) { fin.disconnect(); vue?.destroy(); vue = null; if (visiNom === "veille") visiMarche(false); poserVisi(); } }); fin.observe(ou, { childList: true }); fin.observe($("hub"), { attributes: true, attributeFilter: ["open"] });
  },
  async voix(ou, x, r) {
    r ||= await lireVoix(); if (!r) return; const g = voixR = r.reglage, envoyer_ = tenterPlus(async d => { const n = await plusApi("parole", d); PAGES.voix(ou, x, n); sousMenu(); }); clearTimeout(PAGES.voix.t);
    const extrait = (v, b) => { if (v.la) return lire(r.essai, b, { voix: v.id, vitesse: g.vitesse, hauteur: g.hauteur }); if (lecture) { const m = lecture.b === b; lecture.fin(); if (m) return; } const L = lecture = { b, vif: true, a: null, fin() { this.vif = false; this.a?.pause(); b.ariaPressed = "false"; if (lecture === this) lecture = null; } }; b.ariaPressed = "true"; jouer("/voix/" + v.id + ".mp3", L).then(() => L.vif && L.fin(), () => { L.fin(); hdire("Pas d'extrait pour cette voix.", true); }); };
    const rang = v => { const p = r.packs[v.pack], e = r.encours.pack === v.pack, b = H("button", { type: "button", className: "rond", ariaLabel: "Écouter " + v.nom, hidden: !v.extrait && !v.la, onclick: () => extrait(v, b) }, ic("jouer")); return H("div", { className: "voix", ariaCurrent: g.voix === v.id ? "true" : null }, b, H("div", { className: "qui" }, H("b", { textContent: v.nom }), H("small", { textContent: v.dit + "." })), v.la ? g.voix === v.id ? H("small", { className: "surpc", textContent: "Sa voix" }) : H("button", { textContent: "Choisir", ariaLabel: "Choisir " + v.nom, onclick: () => envoyer_({ faire: "regler", voix: v.id }) }) : H("button", { textContent: e ? "Arrive" : `Télécharger, ${p.mo} Mo`, ariaLabel: "Télécharger " + v.nom, disabled: !!r.encours.pack, onclick: () => envoyer_({ faire: "installer", pack: v.pack }) })); };
    const phrase = H("input", { value: r.essai, maxLength: 300, ariaLabel: "Phrase d'essai" }), curseur = (nom, k, min, max, pas, dit) => { const s = H("output", { textContent: dit(g[k]) }), e = H("input", { type: "range", min, max, step: pas, value: g[k], oninput: () => { s.textContent = dit(+e.value); }, onchange: () => envoyer_({ faire: "regler", [k]: +e.value }) }), c = champ(nom, e); c.firstChild.append(s); return c; }, essayer = H("button", { textContent: "Essayer", onclick: () => lire(phrase.value, essayer) });
    ou.replaceChildren(tete(x.nom, "Elles parlent sur ce PC, sans Internet. Écoute un extrait, puis télécharge celle qui te plaît."), r.encours.erreur ? H("p", { className: "erreur", textContent: r.encours.erreur }) : "", ...g.voix ? [H("h4", { textContent: "Réglages" }), H("div", { className: "paire2" }, curseur("Vitesse", "vitesse", .7, 1.5, .05, n => virgule(n.toFixed(2)) + " ×"), curseur("Hauteur", "hauteur", -6, 6, 1, n => !n ? "d'origine" : `${n > 0 ? "plus aiguë" : "plus grave"}, ${mot(Math.abs(n), "demi-ton", "demi-tons")}`)), H("form", { className: "paire", onsubmit: e => { e.preventDefault(); lire(phrase.value, essayer); } }, phrase, essayer), lignePlus("Lire ses réponses à voix haute", "Un bouton « Écouter » reste sous chaque réponse.", inter(g.auto, "Lire ses réponses à voix haute", on => envoyer_({ faire: "regler", auto: on })))] : [],
      H("h4", { textContent: "Voix féminines" }), ...r.voix.filter(v => v.genre === "f").map(rang), H("h4", { textContent: "Voix masculines" }), ...r.voix.filter(v => v.genre === "h").map(rang),
      ...Object.entries(r.packs).filter(([, p]) => p.la).map(([k, p], i) => H("div", {}, i ? null : H("h4", { textContent: "Installées" }), lignePlus(p.nom, `${p.auteur}. Licence ${p.licence}.`, H("button", { textContent: "Retirer", ariaLabel: "Retirer " + p.nom, onclick: () => confirm(`Retirer « ${p.nom} » ?`) && envoyer_({ faire: "retirer", pack: k }) })))), H("p", { className: "second", textContent: "Ces voix sont fabriquées par une machine. Ne les fais pas passer pour quelqu'un." }));
    if (r.encours.pack) PAGES.voix.t = setTimeout(() => { if ($("hub").open && hrub === "voix") plusApi("parole").then(n => PAGES.voix(ou, x, n), () => {}); }, 1500);
  },
  async theme(ou, x) {
    allure = await plusApi("apparence"); const t = allure.theme, garder = tenterPlus(async d => { allure = await plusApi("apparence", { theme: { ...t, ...d } }); poserTheme(allure.theme); PAGES.theme(ou, x); sousMenu(); });
    ou.replaceChildren(tete(x.nom, "Pour cette fenêtre, sur ce PC."), champ("Clair ou sombre", segment("Clair ou sombre", Object.entries(allure.modes), t.mode, k => garder({ mode: k }))), H("h4", { textContent: "Couleur d'accent" }), H("div", { className: "teintes", role: "radiogroup", ariaLabel: "Couleur d'accent" }, ...Object.entries(allure.accents).map(([k, n]) => { const b = H("button", { type: "button", role: "radio", className: "teinte a-" + k, ariaLabel: n, title: n, onclick: () => garder({ accent: k }) }, H("span")); b.ariaChecked = String(k === t.accent); return b; })), champ("Taille du texte", segment("Taille du texte", Object.entries(allure.tailles), t.taille, k => garder({ taille: k }))));
  },
  async moniteur(ou, x) {
    const go = n => n >= 1e9 ? virgule((n / 1073741824).toFixed(1)) + " Go" : Math.round(n / 1048576) + " Mo", part = (a, b) => b ? Math.round(100 * a / b) : 0; clearTimeout(PAGES.moniteur.t); let vieux = null;
    const carte_ = (nom, grand, dit, p, k, C) => { const L = C.map(c => c[k]).filter(v => v !== null && v !== undefined), n = Math.max(1, L.length - 1); return H("div", { className: "mesure" }, H("span", { className: "second", textContent: nom }), H("b", { textContent: grand }), H("small", { textContent: dit }), L.length > 1 ? (() => { const s = S("svg", { viewBox: "0 0 100 28", preserveAspectRatio: "none", role: "img", "aria-label": `${nom}, dernières minutes` }, S("path", { d: "M" + L.map((v, i) => `${(100 * i / n).toFixed(1)} ${(27 - .26 * Math.min(100, v)).toFixed(1)}`).join("L"), "vector-effect": "non-scaling-stroke" })); s.classList.add("courbe"); return s; })() : H("progress", { max: 100, value: p, ariaLabel: nom })); };
    const tour = async () => {
      let r; try { r = await plusApi("moniteur"); } catch (y) { hdire(y.message, true); return; } if (!$("hub").open || hrub !== "moniteur") return; const g = r.gustave, c = r.carte, C = r.courbe, m = g.moteur + g.service;
      ou.replaceChildren(vieux ||= tete(x.nom, "Mesuré pendant que tu regardes. Tu peux aussi demander à GUSTAVE : « pourquoi tu prends autant de mémoire ? »"), H("div", { className: "mesures" }, carte_("Processeur", (r.cpu.part ?? 0) + " %", r.cpu.degres ? Math.round(r.cpu.degres) + " °C" : mot(r.cpu.coeurs, "cœur", "cœurs"), r.cpu.part, 0, C), carte_("Mémoire vive", part(r.ram.utilise, r.ram.total) + " %", `${go(r.ram.utilise)} sur ${go(r.ram.total)}`, part(r.ram.utilise, r.ram.total), 1, C), ...c ? [carte_("Carte graphique", Math.round(c.part || 0) + " %", [c.nom, c.degres ? Math.round(c.degres) + " °C" : "", c.watts ? Math.round(c.watts) + " W" : ""].filter(Boolean).join(", "), c.part, 2, C), carte_("Mémoire de la carte", part(c.utilise, c.total) + " %", `${go(c.utilise)} sur ${go(c.total)}`, part(c.utilise, c.total), 3, C)] : []),
        H("h4", { textContent: "GUSTAVE" }), lignePlus(g.etape === "charge" ? `« ${g.modele} » est chargé` : g.etape === "repos" ? "Au repos" : "Pas encore prêt", g.etape === "charge" ? `${go(m)} de mémoire vive${g.carte ? `, ${go(g.carte)} sur la carte graphique` : ""}. Le modèle pèse ${virgule(g.go)} Go, il doit être chargé en entier pour répondre vite.` : `${go(m)}. Son modèle a rendu sa mémoire.`, ...g.etape === "charge" ? [H("button", { textContent: "Rendre la mémoire", onclick: tenterPlus(async () => { await plusApi("moniteur", { faire: "liberer" }); hdire("Il a rendu sa mémoire. Il revient à ta prochaine question."); }) })] : [], H("button", { textContent: "Régler", ariaLabel: "Régler le repos", onclick: () => montrerRub("vitesse") })),
        H("h4", { textContent: "Ce qui prend le plus de mémoire" }), H("div", { className: "barres" }, ...r.gourmands.map(y => { const u = H("u"); u.style.width = 100 * y.ram / r.gourmands[0].ram + "%"; return H("div", {}, H("span", { textContent: y.nom }), H("i", {}, u), H("b", { textContent: go(y.ram) })); })),
        H("h4", { textContent: "Disques" }), H("div", { className: "barres" }, ...r.disques.map(y => { const u = H("u"); u.style.width = part(y.utilise, y.total) + "%"; return H("div", {}, H("span", { textContent: y.nom }), H("i", {}, u), H("b", { textContent: go(y.total - y.utilise) + " libres" })); })));
      PAGES.moniteur.t = setTimeout(tour, 2500);
    }; await tour();
  },
  async visuels(ou, x, r) {
    r ||= await plusApi("visuels"); ou.replaceChildren(tete(x.nom, "Un comparatif, un planning, un schéma : quand une réponse gagne à être vue, GUSTAVE en fait une page. Dis « fais-moi une page » pour en avoir une."), ...r.L.map(v => lignePlus(v.titre, `${ditQuand(v.t)}${v.versions > 1 ? `, ${v.versions} versions` : ""}.`, H("button", { textContent: "Voir", ariaLabel: "Voir " + v.titre, onclick: () => { $("hub").close(); ouvrirVisuel(v.id, v.titre); } }), H("button", { textContent: "Effacer", ariaLabel: "Effacer " + v.titre, onclick: tenterPlus(async () => { if (confirm(`Mettre « ${v.titre} » à la corbeille ?`)) { PAGES.visuels(ou, x, await plusApi("visuels", { faire: "effacer", id: v.id })); sousMenu(); } }) }))), r.L.length ? H("button", { className: "discret", textContent: "Ouvrir le dossier", onclick: tenterPlus(() => plusApi("visuels", { faire: "dossier" })) }) : H("p", { className: "second", textContent: "Aucune pour l'instant." }));
  },
  async avis(ou, x) { const r = await plusApi("avis"), l = H("div", { className: "lnouvelles" }); ou.replaceChildren(tete(x.nom, "Elles s'affichent en haut à droite, puis restent ici."), l); dessinerNouvelles(r, l); plusApi("avis", { faire: "lus" }).then(suivreAvis, () => {}); }
};

/* --- les agents : l'arbre à gauche, la page de réglage à droite --- */
let agentR = null, agentVu = null, noeudVu = "", agentPlie = new Set(), agentAttente = 0;
async function dessinerAgents(ou, x, garde) {
  agentR = await plusApi("agents"); if (!garde || !agentR.L.some(a => a.id === agentVu)) { agentVu = agentR.L[0]?.id || null; noeudVu = ""; }
  const arbre = H("div", { className: "arbre", role: "tree", ariaLabel: "Agents" }), page = H("div", { className: "fiche" });
  const neuf = tenterPlus(async d => { const r = await plusApi("agents", d); agentVu = r.agent.id; noeudVu = ""; await dessinerAgents(ou, x, true); sousMenu(); }), restants = agentR.exemples.filter(n => !agentR.L.some(a => a.nom === n));
  const menu = restants.length ? choixDe([["", "Partir d'un exemple"], ...restants.map(n => [n, n])], "", n => n && neuf({ faire: "exemple", nom: n }), { ariaLabel: "Partir d'un exemple" }) : "";
  ou.replaceChildren(tete(x.nom, "Un travail que tu demandes souvent, réparti entre plusieurs IA. GUSTAVE le reconnaît à ses mots clés, distribue les tâches, puis te rend un seul résultat."), H("div", { className: "paire" }, H("button", { className: agentR.L.length ? "" : "fort", textContent: "Nouvel agent", onclick: () => neuf({ faire: "neuf" }) }), menu), agentR.L.length ? H("div", { className: "agents" }, arbre, page) : H("div", { className: "videagents" }, H("p", { className: "second", textContent: "Par exemple « Météo » : Gemini écrit le bulletin, ChatGPT l'illustre, Claude met le tout en page." })));
  if (agentR.L.length) { dessinerArbre(arbre, page, ou, x); dessinerFiche(arbre, page, ou, x); }
}
const trouverTache = (L, id, parent = null) => { for (const t of L) { if (t.id === id) return { t, L, parent }; const r = trouverTache(t.sous, id, t); if (r) return r; } return null; };
const nomIa = k => agentR.ias.find(i => i.id === k)?.nom || k;
function dessinerArbre(arbre, page, ou, x) {
  const tenu = document.activeElement?.dataset?.noeud, choisir_ = (a, n) => { agentVu = a.id; noeudVu = n; dessinerArbre(arbre, page, ou, x); dessinerFiche(arbre, page, ou, x); if (etroit.matches) page.scrollIntoView({ block: "start" }); };
  const noeud = (a, id, prof, contenu, plus = {}) => { const b = H("button", { type: "button", role: "treeitem", className: "noeud p" + prof, onclick: () => choisir_(a, id), ...plus }, ...contenu); b.dataset.noeud = a.id + "/" + id; b.ariaSelected = String(a.id === agentVu && id === noeudVu); b.ariaLevel = String(prof + 1); return b; }, R = [];
  for (const a of agentR.L) {
    const plie = agentPlie.has(a.id); R.push(H("div", { className: "racine" + (a.on ? "" : " eteint") }, H("button", { type: "button", className: "rond chevron" + (plie ? " plie" : ""), ariaLabel: (plie ? "Déplier " : "Replier ") + a.nom, onclick: () => { plie ? agentPlie.delete(a.id) : agentPlie.add(a.id); dessinerArbre(arbre, page, ou, x); } }, ic("bas")), noeud(a, "", 0, [H("span", { className: "badge b" + (parseInt(a.id.slice(0, 2), 16) % 6), ariaHidden: "true", textContent: a.nom.slice(0, 2) }), H("span", { textContent: a.nom })], { ariaExpanded: String(!plie) }))); if (plie) continue;
    const vers = (L, p) => { for (const t of L) { R.push(noeud(a, t.id, p, [H("span", { className: "coude", ariaHidden: "true" }), sigle(t.ia), H("span", { textContent: t.nom }), t.genre === "texte" ? null : ic(t.genre)], { className: `noeud p${p}${t.on && a.on ? "" : " eteint"}` })); vers(t.sous, p + 1); } }; vers(a.taches, 1);
    R.push(noeud(a, "fin", 1, [H("span", { className: "coude", ariaHidden: "true" }), sigle(a.fin.ia), H("span", { textContent: "Assemblage" }), a.fin.genre === "page" ? ic("page") : null]));
  }
  arbre.replaceChildren(...R); if (tenu) arbre.querySelector(`[data-noeud="${tenu}"]`)?.focus();
  arbre.onkeydown = e => { const s = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (!s) return; e.preventDefault(); const N = [...arbre.querySelectorAll(".noeud")]; N[(N.indexOf(document.activeElement) + s + N.length) % N.length]?.focus(); };
}
function dessinerFiche(arbre, page, ou, x) {
  const a = agentR.L.find(y => y.id === agentVu); if (!a) return; const dit = H("p", { className: "second", role: "status" }), n = noeudVu && noeudVu !== "fin" ? trouverTache(a.taches, noeudVu) : null; if (noeudVu && noeudVu !== "fin" && !n) noeudVu = "";
  const garder = (tout_) => { clearTimeout(agentAttente); dit.textContent = ""; agentAttente = setTimeout(async () => { try { const r = await plusApi("agents", { faire: "garder", agent: a }); Object.assign(a, tout_ ? r.agent : { nom: r.agent.nom }); dit.className = "second"; dit.textContent = "Enregistré"; if (tout_) dessinerFiche(arbre, page, ou, x); } catch (y) { dit.className = "erreur"; dit.textContent = y.message; } }, tout_ ? 0 : 600); dessinerArbre(arbre, page, ou, x); };
  const texte = (o, k, plus = {}) => H(plus.rows ? "textarea" : "input", { value: o[k], ...plus, oninput: e => { o[k] = e.target.value; garder(); } });
  const quelleIa = (o, images) => { const m = H("div"), modeles = () => plusApi("agents", { faire: "modeles", ia: o.ia }).then(r => { const L = r.modeles.map(y => [y.id, y.nom]); if (!L.some(y => y[0] === "")) L.unshift(["", "Celui de ses réglages"]); if (o.modele && !L.some(y => y[0] === o.modele)) L.push([o.modele, o.modele]); m.replaceChildren(champ("Modèle", choixDe(L, o.modele, v => { o.modele = v; garder(); }))); }, () => m.replaceChildren()); modeles(); return H("div", { className: "paire2" }, champ("IA", choixDe(agentR.ias.filter(i => !images || i.images).map(i => [i.id, i.nom + (i.la ? "" : ", pas reliée")]), o.ia, v => { o.ia = v; o.modele = ""; garder(); modeles(); })), m); };
  const absente = o => agentR.ias.find(i => i.id === o.ia)?.la ? null : H("p", { className: "second" }, `${nomIa(o.ia)} n'est pas relié : GUSTAVE fera cette part. `, H("button", { type: "button", className: "lien", textContent: "Le relier", onclick: () => montrerRub("grandes") }));
  const ajouter = (L, nom) => { const t = { id: Array.from(crypto.getRandomValues(new Uint8Array(4)), v => v.toString(16).padStart(2, "0")).join(""), nom, ia: agentR.ias.find(i => i.la && i.id !== "gustave")?.id || "gustave", modele: "", genre: "texte", consigne: "", on: true, sous: [] }; L.push(t); noeudVu = t.id; garder(); dessinerFiche(arbre, page, ou, x); page.querySelector("input")?.select(); };
  if (noeudVu === "fin") page.replaceChildren(H("h4", { textContent: "Assemblage" }), H("p", { className: "second", textContent: "Qui réunit le travail de tous, et sous quelle forme tu le reçois." }), quelleIa(a.fin), absente(a.fin) || "", champ("Forme", segment("Forme", [["texte", "Un texte"], ["page", "Une page à regarder"]], a.fin.genre, v => { a.fin.genre = v; garder(); })), champ("Consigne", texte(a.fin, "consigne", { rows: 5, maxLength: 3000, placeholder: "Mets le bulletin et l'image en forme, avec les températures bien visibles." }), "Vide : GUSTAVE fait une mise en page simple, sans consommer de crédits."), dit);
  else if (n) {
    const t = n.t, i = n.L.indexOf(t), deplacer = s => { n.L.splice(i, 1); n.L.splice(i + s, 0, t); garder(); dessinerFiche(arbre, page, ou, x); }, prof = (() => { let p = 1, z = n.parent; while (z) { p++; z = trouverTache(a.taches, z.id).parent; } return p; })();
    page.replaceChildren(H("div", { className: "ligne-tete" }, H("h4", { textContent: "Tâche" }), H("button", { type: "button", className: "rond", ariaLabel: "Monter", disabled: !i, onclick: () => deplacer(-1) }, ic("haut")), H("button", { type: "button", className: "rond", ariaLabel: "Descendre", disabled: i === n.L.length - 1, onclick: () => deplacer(1) }, ic("bas")), H("button", { type: "button", className: "rond", ariaLabel: "Effacer cette tâche", onclick: () => { n.L.splice(i, 1); n.L.splice(i, 0, ...t.sous); noeudVu = ""; garder(); dessinerFiche(arbre, page, ou, x); } }, ic("oter")), inter(t.on, "Tâche active", on => { t.on = on; garder(); dessinerFiche(arbre, page, ou, x); })),
      champ("Nom", texte(t, "nom", { maxLength: 50 })), champ("Ce qu'elle rend", segment("Ce qu'elle rend", Object.entries(agentR.genres), t.genre, v => { t.genre = v; if (v === "image" && t.ia === "claude") { t.ia = agentR.ias.find(y => y.la && y.images && y.id !== "gustave")?.id || "gustave"; t.modele = ""; } garder(); dessinerFiche(arbre, page, ou, x); })), quelleIa(t, t.genre === "image"), absente(t) || "",
      champ("Instruction", texte(t, "consigne", { rows: 7, maxLength: 3000, placeholder: t.genre === "image" ? "Une illustration du temps décrit, sans texte, format paysage." : "Écris le bulletin du jour : températures, pluie, vent, et quoi porter." }), n.parent ? `Elle part du résultat de « ${n.parent.nom} ».` : "Elle reçoit ta demande. Les tâches d'un même rang se font en même temps."),
      prof < 3 ? H("button", { type: "button", textContent: "Ajouter une suite à cette tâche", onclick: () => ajouter(t.sous, "Suite") }) : "", dit);
  } else page.replaceChildren(H("div", { className: "ligne-tete" }, H("h4", { textContent: "Agent" }), H("button", { type: "button", className: "rond", ariaLabel: "Effacer cet agent", onclick: tenterPlus(async () => { if (!confirm(`Effacer l'agent « ${a.nom} » ?`)) return; await plusApi("agents", { faire: "effacer", id: a.id }); await dessinerAgents(ou, x); sousMenu(); }) }, ic("oter")), inter(a.on, "Agent actif", on => { a.on = on; garder(); dessinerFiche(arbre, page, ou, x); })),
    champ("Nom", texte(a, "nom", { maxLength: 50 })), champ("Mots clés", texte(a, "mots", { maxLength: 300, placeholder: "météo, quel temps, bulletin" }), "Séparés par des virgules. Une demande qui en contient un réveille cet agent. Tu peux aussi dire « lance l'agent " + a.nom + " »."), champ("Instructions pour tout le projet", texte(a, "consigne", { rows: 4, maxLength: 3000, placeholder: "Le lieu est Lyon, sauf si je dis autre chose." })),
    champ("Avant de partir", segment("Avant de partir", [["auto", "Il se lance seul"], ["demander", "Il me demande"]], a.passe, v => { a.passe = v; garder(); })), H("button", { type: "button", textContent: "Ajouter une tâche", onclick: () => ajouter(a.taches, "Nouvelle tâche") }), dit);
}

/* --- au démarrage --- */
function brancherPlus() {
  themeGarde(); $("cloche").onclick = $("lisere").onclick = ouvrirNouvelles; $("vifermer").onclick = fermerVisuel; $("viversion").onchange = () => { $("vicadre").firstChild.src = voie(`/api/visuel?id=${vueActuelle}&v=${$("viversion").value}`); };
  $("moremettre").onclick = () => changerEquipe(null); $("mohabituel").onclick = async () => { try { await plusApi("equipe", { faire: "liste", liste: mode.equipe.liste.map(({ id, on, passe }) => ({ id, on, passe })) }); await changerEquipe(null); $("moportee").textContent = "C'est maintenant ton ordre habituel."; } catch (x) { $("moerreur").textContent = x.message; } }; $("moreglages").onclick = () => ouvrirHub("equipe");
  $("hub").addEventListener("close", () => { decrocher(); clearTimeout(PAGES.moniteur.t); clearTimeout(PAGES.voix.t); clearTimeout(PAGES.micro.t); PAGES.micro.essai = 0; lecture?.fin(); document.body.append($("messages")); });
  document.addEventListener("visibilitychange", () => { if (document.hidden) visiMarche(false); else if (typeof local !== "undefined" && local) { suivreAvis(); if (visi && visiNom !== "veille") visiMarche(true); else cligner(); } });
}
/* La fenêtre est sur le PC de GUSTAVE : tout ce qui ne se règle qu'ici s'allume. */
function ici_() { if (RAPIDE) return; $("cloche").hidden = false; suivreAvis(); lireVoix(); if (!ici) lireEquipe(); plusApi("apparence").then(r => { allure = r; poserTheme(r.theme); poserVisi(); }, () => {}); }
