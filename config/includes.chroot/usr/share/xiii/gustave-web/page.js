/* GUSTAVE Web — application développée par Matthieu Lamotte. Aucun texte reçu n'est jamais interprété comme du HTML. */
"use strict";
const $ = i => document.getElementById(i), H = (n, p = {}, ...e) => { const x = Object.assign(document.createElement(n), p); x.append(...e.filter(y => y != null)); return x; };
let ici = null, flux = null, suite = 0, occupe = false, joints = [], essai = 0, brouillon = null, attend = 0;
async function api(u, d) {
  const r = await fetch(u, d === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) }), j = await r.json().catch(() => ({}));
  if (r.status === 401) { porte(); throw Error(""); } if (r.status === 423) { fermer(j); throw Error(""); } if (!r.ok) throw Error(j.erreur || "Le PC ne répond pas"); return j;
}
const etat = t => { $("etat").textContent = t; };

/* --- association --- */
function porte() { $("tout").hidden = $("verrou").hidden = true; $("reglages").close(); $("porte").hidden = false; const u = navigator.userAgent; if (!$("nom").value) $("nom").value = /iPhone/.test(u) ? "iPhone" : /iPad/.test(u) ? "iPad" : /Android/.test(u) ? "Téléphone Android" : /Windows/.test(u) ? "PC Windows" : /Mac/.test(u) ? "Mac" : "Ordinateur"; }
$("fporte").onsubmit = async e => {
  e.preventDefault(); $("refus").textContent = "";
  try { await api("/api/associer", { code: $("code").value, nom: $("nom").value, ouverture: $("ouverture").value }); $("code").value = $("ouverture").value = ""; $("porte").hidden = true; demarrer(); } catch (x) { $("refus").textContent = x.message || "Le PC ne répond pas"; }
};
$("quitter").onclick = () => partir("Retirer cet appareil ? Il faudra un nouveau code pour revenir.");

/* --- ouverture : code, empreinte ou visage --- */
const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""), un64 = t => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
let serrure = {}, veille = 0;
function fermer(j) {
  serrure = j; flux?.close(); $("tout").hidden = true; $("reglages").close(); $("porte").hidden = true; if (!$("verrou").hidden) return; $("verrou").hidden = false; $("vcode").value = $("vrefus").textContent = "";
  $("vtitre").textContent = j.code ? "GUSTAVE est fermé" : "Choisis un code"; $("vdit").textContent = j.code ? "" : "Six chiffres au moins. Il sera demandé à chaque ouverture de la page, sur cet appareil."; $("vcode").autocomplete = j.code ? "current-password" : "new-password"; $("fverrou").querySelector(".fort").textContent = j.code ? "Ouvrir" : "Garder ce code";
  $("empreinte").hidden = !(j.empreinte?.length && window.PublicKeyCredential); $("oubli").hidden = !j.code; if (matchMedia("(pointer:fine)").matches) $("vcode").focus();
}
async function entrer(f) { $("vrefus").textContent = ""; try { await f(); $("verrou").hidden = true; $("vcode").value = ""; demarrer(); } catch (x) { $("vrefus").textContent = x.name === "NotAllowedError" ? "Annulé. Tapez le code." : x.message; $("vcode").value = ""; } }
$("fverrou").onsubmit = e => { e.preventDefault(); const code = $("vcode").value; entrer(() => api(serrure.code ? "/api/ouvrir" : "/api/code", { code })); };
$("empreinte").onclick = () => entrer(async () => {
  const { defi } = await api("/api/defi", {}), c = await navigator.credentials.get({ publicKey: { challenge: un64(defi), userVerification: "required", allowCredentials: serrure.empreinte.map(id => ({ type: "public-key", id: un64(id), transports: ["internal"] })) } });
  await api("/api/ouvrir", { cle: c.id, client: b64(c.response.clientDataJSON), donnees: b64(c.response.authenticatorData), signature: b64(c.response.signature) });
});
async function partir(q) { if (!confirm(q)) return; await api("/api/quitter", {}).catch(() => {}); location.reload(); }
$("oubli").onclick = () => partir("Retirer cet appareil ? Tu l'associeras de nouveau avec un code affiché par le PC, et tu choisiras un autre code d'ouverture.");
/* Page laissée ouverte sans y toucher : elle se referme, comme sur le PC. */
const toucher = () => { clearTimeout(veille); veille = setTimeout(() => { if (!$("tout").hidden && !occupe) api("/api/verrouiller", {}).then(pc).catch(() => {}); else toucher(); }, 6e5); }; for (const e of ["pointerdown", "keydown"]) addEventListener(e, toucher, { passive: true }); toucher();

/* --- texte simple vers éléments --- */
function enLigne(p, t) {
  for (const [i, x] of t.split(/(\*\*.+?\*\*|`[^`\n]+`|\[[^\]\n]+\]\(https?:\/\/[^\s)]+\)|https?:\/\/[^\s)>\]]+)/).entries()) {
    if (!x) continue; if (!(i % 2)) { p.append(x); continue; }
    const l = x.match(/^\[(.+)\]\((.+)\)$/); if (x.startsWith("**")) p.append(H("b", { textContent: x.slice(2, -2) })); else if (x.startsWith("`")) p.append(H("code", { textContent: x.slice(1, -1) }));
    else p.append(H("a", { href: l ? l[2] : x, target: "_blank", rel: "noopener noreferrer", textContent: l ? l[1] : x }));
  } return p;
}
function mise(t) {
  const v = H("div", { className: "rep" }); t.split(/```[\w+#.-]*\n?/).forEach((bloc, i) => {
    if (!bloc.trim()) return; if (i % 2) { v.append(H("pre", { textContent: bloc.trimEnd() })); return; }
    let liste = null, para = null; for (const l of bloc.split("\n")) {
      const m = l.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.+)/), h = l.match(/^#{1,6}\s+(.+)/);
      if (m) { para = null; const g = m[1] ? "OL" : "UL"; if (!liste || liste.tagName !== g) { liste = v.appendChild(H(g)); if (m[1]) liste.start = +m[1]; } liste.append(enLigne(H("li"), m[2])); continue; }
      if (/^\s*\|.*\|\s*$/.test(l)) { liste = null; if (/^[\s|:-]+$/.test(l)) continue; if (!para || para.tagName !== "TABLE") para = v.appendChild(H("table")); para.append(H("tr", {}, ...l.trim().slice(1, -1).split("|").map(c => enLigne(H("td"), c.trim())))); continue; }
      liste = null; if (!l.trim()) { para = null; continue; } if (h) { para = null; v.append(enLigne(H("h3"), h[1])); continue; }
      if (para && para.tagName === "P") para.append(H("br")); else para = v.appendChild(H("p")); enLigne(para, l);
    }
  }); return v;
}

/* --- le fil --- */
function poser(e) { const f = $("fil"), bas = f.scrollHeight - f.scrollTop - f.clientHeight < 120; f.querySelector(".vide")?.remove(); f.append(e); if (bas) f.scrollTop = f.scrollHeight; return e; }
function montrer(e) {
  if (e.t === "flux") { const f = $("fil"), bas = f.scrollHeight - f.scrollTop - f.clientHeight < 120; if (!brouillon) brouillon = poser(H("div", { className: "rep" }, H("p"))); brouillon.firstChild.textContent = e.texte; if (bas) f.scrollTop = f.scrollHeight; return etat("Écrit"); }
  if (brouillon) { brouillon.remove(); brouillon = null; }
  if (e.t === "moi") { poser(H("div", { className: "moi" }, H("div", { textContent: e.texte }))); $("fil").scrollTop = 1e9; if (occupe) etat("Réfléchit"); }
  else if (e.t === "reponse") poser(mise(e.texte)); else if (e.t === "outil") { poser(H("p", { className: "outil", textContent: e.texte })); etat("Travaille"); } else if (e.t === "etat") etat(e.texte);
  else if (e.t === "image") poser(H("a", { className: "photo", target: "_blank", href: `/api/image?id=${ici}&n=${e.n}&e=${e.i ?? ""}` }, H("img", { alt: "Image de GUSTAVE", src: `/api/image?id=${ici}&n=${e.n}&e=${e.i ?? ""}` })));
  else if (e.t === "accord") carte(e); else if (e.t === "choix") { const c = $("a" + e.n); if (c) c.lastChild.replaceWith(H("p", { className: "fait", textContent: e.ok ? "Autorisé" : "Refusé" })); etat("Travaille"); }
  else if (e.t === "fin") finir();
}
function fiche(e, fait) {
  const [titre, ...reste] = e.texte.split("\n"), dit = ok => async () => { b.querySelectorAll("button").forEach(x => x.disabled = true); try { await api("/api/accord", { n: e.n, ok }); fait?.(); } catch (x) { etat(x.message); b.querySelectorAll("button").forEach(x => x.disabled = false); } };
  const b = H("div", { className: "b" }, H("button", { textContent: "Refuser", onclick: dit(false) }), H("button", { className: "fort", textContent: "Autoriser", onclick: dit(true) }));
  return H("div", { className: "accord", id: "a" + e.n }, H("div", {}, H("b", { textContent: titre }), e.source ? H("small", { textContent: e.source }) : null), reste.join("").trim() ? H("pre", { textContent: reste.join("\n") }) : null, b);
}
function carte(e) { if (!$("a" + e.n)) poser(fiche(e)); etat("Attend ton accord"); }
/* Accords venus d'ailleurs : une tâche programmée, le PC, une autre conversation. */
let montres = "";
function attente(e) {
  const L = e.accords.filter(a => a.cid !== ici || !occupe), k = JSON.stringify([e.arret, L.map(a => a.n)]); if (k === montres) return; montres = k;
  $("attente").replaceChildren(...e.arret ? [H("div", { className: "bandeau" }, H("span", { textContent: "Tout est arrêté." }), H("button", { textContent: "Reprendre", onclick: () => arreter(false) }))] : [], ...L.map(a => fiche(Object.assign(a, { source: a.source + ", " + new Date(a.t * 1000).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }) }), pc)));
  $("arret").textContent = e.arret ? "Reprendre" : "Tout arrêter"; $("arret").dataset.on = e.arret ? "1" : "";
}
async function arreter(on) { try { await api("/api/arret", { reprendre: !on }); } catch (x) { etat(x.message); } fermerVolet(); pc(); }
$("arret").onclick = () => { if ($("arret").dataset.on) return arreter(false); if (confirm("Tout arrêter ? GUSTAVE cesse ce qu'il fait et ne change plus rien sur le PC jusqu'à ce que tu appuies sur Reprendre.")) arreter(true); };
function occuper(on) { occupe = on; document.body.classList.toggle("occupe", on); $("envoyer").ariaLabel = on ? "Arrêter" : "Envoyer"; }
function finir() { flux?.close(); flux = null; occuper(false); pc(); lister(); }
/* Suit la réponse. Réseau coupé ou téléphone en veille : on reprend au numéro suivant, rien n'est perdu. */
function suivre() {
  flux?.close(); clearTimeout(attend); const id = ici, s = flux = new EventSource(`/api/suivre?id=${id}&depuis=${suite}`);
  s.onmessage = m => { if (id !== ici) return s.close(); const e = JSON.parse(m.data); essai = 0; if (e.i !== undefined) suite = e.i + 1; montrer(e); };
  s.onerror = () => { s.close(); if (id !== ici || !occupe || flux !== s) return; etat("Liaison coupée, nouvel essai"); attend = setTimeout(reprendre, Math.min(15000, 1000 * 2 ** essai++)); };
}
async function reprendre() { const id = ici; try { const c = await api("/api/conversation?id=" + id); if (id !== ici) return; if (c.occupe) suivre(); else ouvrir(id); } catch { if (id === ici && occupe) attend = setTimeout(reprendre, Math.min(15000, 1000 * 2 ** essai++)); } }
document.addEventListener("visibilitychange", () => { if (!document.hidden && !$("tout").hidden) { if (occupe) reprendre(); else pc(); } });

const IDEES = ["Où en est mon agenda ?", "Résume mes messages", "Comment va ce PC ?"];
function neuve() { flux?.close(); flux = null; ici = null; suite = 0; brouillon = null; occuper(false); history.replaceState(0, "", "/"); $("fil").replaceChildren(H("div", { className: "vide" }, H("h1", { textContent: "Que veux-tu faire ?" }), H("p", { textContent: "GUSTAVE agit sur ton PC, et demande ton accord avant de changer quelque chose." }), ...IDEES.map(x => H("button", { textContent: x, onclick: () => envoyer(x) })))); fermerVolet(); marquer(); }
async function ouvrir(id) {
  flux?.close(); flux = null; const c = await api("/api/conversation?id=" + id).catch(x => { etat(x.message); }); if (!c) return neuve();
  ici = id; suite = 0; brouillon = null; history.replaceState(0, "", "/#" + id); $("fil").replaceChildren(); occuper(c.occupe); c.messages.forEach(montrer); $("fil").scrollTop = 1e9; fermerVolet(); marquer(); montres = ""; if (c.occupe) suivre(); else pc();
}
async function envoyer(t) {
  t = (t ?? $("texte").value).trim(); if (occupe) { api("/api/arreter", { id: ici }).catch(x => etat(x.message)); return; } if (!t && !joints.length) return; if (joints.some(j => !j.chemin)) return etat("Le fichier part encore");
  occuper(true); try { const r = await api("/api/demander", { id: ici, texte: t, fichiers: joints.map(j => j.chemin) }); $("texte").value = ""; taille(); joints = []; dessinerJoints(); ici = r.id; suite = 0; history.replaceState(0, "", "/#" + ici); suivre(); } catch (x) { occuper(false); etat(x.message || "Le PC ne répond pas"); }
}
$("ecrire").onsubmit = e => { e.preventDefault(); envoyer(); };
const taille = () => { const t = $("texte"); t.style.height = "auto"; t.style.height = t.scrollHeight + "px"; };
$("texte").oninput = taille; $("texte").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && matchMedia("(pointer:fine)").matches) { e.preventDefault(); if (!occupe) envoyer(); } };

/* --- fichiers joints --- */
$("joindre").onclick = () => $("fichiers").click();
$("fichiers").onchange = e => { for (const f of e.target.files) joindre(f); e.target.value = ""; };
document.addEventListener("dragover", e => e.preventDefault()); document.addEventListener("drop", e => { e.preventDefault(); if (!$("tout").hidden) for (const f of e.dataTransfer.files) joindre(f); });
async function joindre(f) {
  const j = { nom: f.name || "photo.jpg" }; joints.push(j); dessinerJoints();
  try { const r = await fetch("/api/fichier?nom=" + encodeURIComponent(j.nom), { method: "POST", body: f, headers: { "Content-Type": "application/octet-stream" } }), d = await r.json(); if (!r.ok) throw Error(d.erreur); j.chemin = d.chemin; }
  catch (x) { joints = joints.filter(y => y !== j); etat(x.message || "Le fichier n'est pas parti"); } dessinerJoints();
}
function dessinerJoints() { $("joints").replaceChildren(...joints.map(j => H("button", { type: "button", textContent: j.nom + (j.chemin ? "  ×" : "  envoi…"), ariaLabel: "Enlever " + j.nom, onclick: () => { joints = joints.filter(y => y !== j); dessinerJoints(); } }))); }

/* --- liste et état --- */
async function lister() { const r = await api("/api/conversations").catch(() => null); if (!r) return; $("liste").replaceChildren(...r.liste.map(c => { const b = H("button", { onclick: () => ouvrir(c.id) }, H("span", { textContent: c.titre }), H("small", { textContent: c.occupe ? "En cours" : new Date(c.date * 1000).toLocaleString("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) })); b.dataset.id = c.id; return b; })); marquer(); }
function marquer() { for (const b of $("liste").children) if (b.dataset.id === ici) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); }
async function pc() { try { const e = await api("/api/etat"); attente(e); $("pc").textContent = e.pc; if (!occupe) etat(e.pret ? "Prêt" + (e.modele ? ", modèle " + e.modele : "") : e.message); } catch (x) { if (!occupe) etat(x.message ? "Le PC ne répond pas" : ""); } }
const fermerVolet = () => document.body.classList.remove("volet");
$("menu").onclick = () => { document.body.classList.add("volet"); lister(); $("fermer").focus(); }; $("fermer").onclick = $("voile").onclick = fermerVolet; addEventListener("keydown", e => { if (e.key === "Escape") fermerVolet(); });
$("nouvelle").onclick = $("nouvelle2").onclick = () => { neuve(); pc(); $("texte").focus(); };
setInterval(() => { if (!document.hidden && !$("tout").hidden) pc(); }, 20000);
/* --- réglages de cet appareil --- */
let G = null; const D = $("reglages"), Ab = () => navigator.serviceWorker?.getRegistration().then(r => r?.pushManager?.getSubscription());
async function reglages() {
  $("rdit").textContent = ""; G = await api("/api/reglages"); const p = "PushManager" in window && "serviceWorker" in navigator && G.possible, s = p && await Ab(), on = !!(s && G.push);
  $("push").disabled = !p; $("push").textContent = on ? "Couper" : "Activer"; $("push").dataset.on = on ? "1" : ""; if (!p) $("pushdit").textContent = /iPhone|iPad/.test(navigator.userAgent) ? "Sur iPhone, ajoute d'abord la page à l'écran d'accueil, puis ouvre-la depuis son icône." : "Ce navigateur ne sait pas les recevoir.";
  const c = G.possible && window.PublicKeyCredential && await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable().catch(() => false); $("cle").disabled = !c && !G.empreinte; $("cle").textContent = G.empreinte ? "Retirer" : "Activer"; if (!c && !G.empreinte) $("cledit").textContent = "Cet appareil n'en propose pas à cette page.";
  const a = G.absence; $("fabs").hidden = !!a; $("absfin").hidden = !a; $("absdit").textContent = a ? `Dans ${a.dossier}, sans redemander : ${a.gestes.map(k => G.gestes[k].toLowerCase()).join(", ")}. Jusqu'au ${new Date(a.fin * 1000).toLocaleString("fr-FR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}.` : "GUSTAVE pourra changer des fichiers dans un seul dossier sans attendre ton accord. Corbeille, impression, commandes et extinction le demandent toujours.";
  $("dossiers").replaceChildren(...G.dossiers.map(d => H("option", { value: d }))); if ($("gestes").children.length < 2) $("gestes").append(...Object.entries(G.gestes).map(([k, n]) => H("label", {}, H("input", { type: "checkbox", value: k }), n)));
}
const tenter = f => async e => { e?.preventDefault(); $("rdit").textContent = ""; try { await f(); await reglages(); } catch (x) { $("rdit").textContent = x.name === "NotAllowedError" ? "Refusé sur cet appareil. Change-le dans les réglages du navigateur." : x.message; } };
$("ouvrirreglages").onclick = async () => { try { await reglages(); fermerVolet(); D.showModal(); } catch (x) { etat(x.message); } }; $("rfermer").onclick = () => D.close();
$("push").onclick = tenter(async () => {
  if ($("push").dataset.on) { await (await Ab())?.unsubscribe(); return api("/api/push", {}); }
  const w = await navigator.serviceWorker.register("/veilleur.js"); await navigator.serviceWorker.ready; if (await Notification.requestPermission() !== "granted") throw Object.assign(Error(), { name: "NotAllowedError" });
  await (await w.pushManager.getSubscription())?.unsubscribe(); const s = await w.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: un64(G.cle) }); await api("/api/push", { abonnement: s.toJSON() });
});
$("cle").onclick = tenter(async () => {
  if (G.empreinte) return api("/api/cle", { retirer: true }); const { defi } = await api("/api/defi", {});
  const c = await navigator.credentials.create({ publicKey: { challenge: un64(defi), rp: { name: "GUSTAVE" }, user: { id: un64(G.id), name: G.nom, displayName: G.nom }, pubKeyCredParams: [{ type: "public-key", alg: -7 }, { type: "public-key", alg: -257 }], authenticatorSelection: { authenticatorAttachment: "platform", userVerification: "required", residentKey: "discouraged" } } });
  await api("/api/cle", { id: c.id, der: b64(c.response.getPublicKey()), client: b64(c.response.clientDataJSON), donnees: b64(c.response.getAuthenticatorData()) });
});
$("fabs").onsubmit = tenter(() => api("/api/absence", { dossier: $("dossier").value, gestes: [...$("gestes").querySelectorAll(":checked")].map(x => x.value), heures: +$("heures").value })); $("absfin").onclick = tenter(() => api("/api/absence", { fin: true }));
navigator.serviceWorker?.addEventListener("message", e => { const h = e.data?.lien?.slice(1); if (h && h !== "accords" && /^[\w-]+$/.test(h)) ouvrir(h); else pc(); });

async function demarrer() { const r = await api("/api/etat").catch(x => x); if (r instanceof Error && !r.message) return; $("tout").hidden = false; const id = location.hash.slice(1); lister(); if (/^[\w-]+$/.test(id) && id !== "accords") await ouvrir(id); else neuve(); pc(); }
/* Arrivée par le QR code : le code est après le #, il ne part donc dans aucun journal. */
const q = location.hash.match(/^#code=([A-Z0-9]{8})$/); if (q) { history.replaceState(0, "", "/"); porte(); $("code").value = q[1].slice(0, 4) + " " + q[1].slice(4); $("nom").focus(); } else demarrer();
