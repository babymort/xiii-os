/* GUSTAVE Web — application développée par Matthieu Lamotte. Aucun texte reçu n'est jamais interprété comme du HTML. */
"use strict";
const $ = i => document.getElementById(i), H = (n, p = {}, ...e) => { const x = Object.assign(document.createElement(n), p); x.append(...e.filter(y => y != null)); return x; };
const depart = location.hash; if (/^#(melange|reglages)/.test(depart)) history.replaceState(0, "", location.pathname);
let mode = { avec: "", defaut: "", plan: false, prive: false, claude: false, claude_modele: "", revient: "", jauge: [], reserve: 80, equipe: null, liste: null }, titre = "", local = false, pcId = "", noms = {}, auto = false, conseil = "", ici = null, flux = null, suite = 0, occupe = false, joints = [], essai = 0, brouillon = null, attend = 0;
/* Le PC choisi (GD4) : les demandes passent par celui qui sert la page. Ce qui touche à cet appareil reste chez lui. */
const voie = u => pcId && !/^\/api\/(reglages|push|cle|absence|courrier|rapide|grandes|voisins|melange|regler|plus|verrouiller|ouvrir|defi|code|quitter|associer|pcs|reveil)\b/.test(u) ? "/pc/" + pcId + u : u;
const RAPIDE = location.pathname === "/rapide"; const lien = id => RAPIDE ? "/rapide" : "/" + (pcId ? `#pc.${pcId}${id ? "." + id : ""}` : id ? "#" + id : ""), lireLien = h => { const m = h.match(/^#(?:pc\.([0-9a-f]{8})(?:\.|$))?([\w-]*)$/); return m ? { pc: m[1] || "", id: m[2] } : { pc: "", id: "" }; };
async function api(u, d) {
  const r = await fetch(voie(u), d === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) }).catch(() => { throw Object.assign(Error("Le PC ne répond pas"), { coupe: true }); }), j = await r.json().catch(() => ({}));
  if (r.status === 401) { porte(j.ici); throw Error(""); } if (r.status === 423) { fermer(j); throw Error(""); } if (!r.ok) throw Error(j.erreur || "Le PC ne répond pas"); return j;
}
const etat = t => { $("etat").textContent = t; if (typeof direPhase === "function") direPhase(t); };

/* Une image, une vidéo ou une page demandée au PC. Au téléphone, elle arrive par le tunnel (loin.js). */
const charger = (e, u) => { if (window.LOIN) LOIN.poser(e, u); else e.src = u; return e; };

/* --- association --- */
function porte(ici) { if (ici) { $("fporte").replaceChildren(H("h1", { textContent: "GUSTAVE" }), H("p", { textContent: "Cette fenêtre n'est plus reliée. Ferme-la, puis ouvre GUSTAVE depuis son icône." })); $("tout").hidden = $("verrou").hidden = true; $("porte").hidden = false; return; } $("tout").hidden = $("verrou").hidden = true; $("reglages").close(); $("porte").hidden = false; const u = navigator.userAgent; if (!$("nom").value) $("nom").value = /iPhone/.test(u) ? "iPhone" : /iPad/.test(u) ? "iPad" : /Android/.test(u) ? "Téléphone Android" : /Windows/.test(u) ? "PC Windows" : /Mac/.test(u) ? "Mac" : "Ordinateur"; }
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
$("empreinte").onclick = async () => entrer(async () => {
  const { defi } = await api("/api/defi", {}), c = await navigator.credentials.get({ publicKey: { challenge: un64(defi), userVerification: "required", allowCredentials: serrure.empreinte.map(id => ({ type: "public-key", id: un64(id), transports: ["internal"] })) } });
  await api("/api/ouvrir", { cle: c.id, client: b64(c.response.clientDataJSON), donnees: b64(c.response.authenticatorData), signature: b64(c.response.signature) });
});
async function partir(q) { if (!await sur(q)) return; await api("/api/quitter", {}).catch(() => {}); location.reload(); }
$("oubli").onclick = () => partir("Retirer cet appareil ? Tu l'associeras de nouveau avec un code affiché par le PC, et tu choisiras un autre code d'ouverture.");
/* Page laissée ouverte sans y toucher : elle se referme, comme sur le PC. */
const toucher = () => { clearTimeout(veille); veille = setTimeout(() => { if (!$("tout").hidden && !occupe) api("/api/verrouiller", {}).then(pc).catch(() => {}); else toucher(); }, 6e5); }; for (const e of ["pointerdown", "keydown"]) addEventListener(e, toucher, { passive: true }); toucher();

/* --- texte simple vers éléments : gras, italique, code, liens, titres, listes dans les listes, cases, citations, tableaux --- */
function enLigne(p, t) {
  for (const [i, x] of t.split(/(\*\*.+?\*\*|`[^`\n]+`|\[[^\]\n]+\]\(https?:\/\/[^\s)]+\)|https?:\/\/[^\s)>\]]+|(?<![\w*])\*[^\s*][^*\n]*[^\s*]\*(?![\w*]))/).entries()) {
    if (!x) continue; if (!(i % 2)) { p.append(x); continue; }
    const l = x.match(/^\[(.+)\]\((.+)\)$/); if (x.startsWith("**")) p.append(enLigne(H("b"), x.slice(2, -2))); else if (x.startsWith("*")) p.append(H("em", { textContent: x.slice(1, -1) })); else if (x.startsWith("`")) p.append(H("code", { textContent: x.slice(1, -1) }));
    else p.append(H("a", { href: l ? l[2] : x, target: "_blank", rel: "noopener noreferrer", textContent: l ? l[1] : x }));
  } return p;
}
/* Une réponse, coupée en morceaux qui ne changeront plus : pendant qu'elle s'écrit, seul le dernier est redessiné. */
function morceaux(t) {
  const R = []; let m = [], code = false; const fin = () => { if (m.length) R.push(m.join("\n")); m = []; }, sorte = l => /^\s*(?:[-*•]|\d+[.)])\s/.test(l) ? "liste" : /^\s*\|/.test(l) ? "table" : /^\s*>/.test(l) ? "cite" : /^#{1,6}\s/.test(l) ? "titre" : "texte"; let avant = "";
  for (const l of t.split("\n")) {
    if (/^\s*```/.test(l)) { if (!code) fin(); m.push(l); if (code) fin(); code = !code; avant = ""; continue; } if (code) { m.push(l); continue; }
    if (!l.trim()) { if (avant !== "liste") { fin(); avant = ""; } else m.push(l); continue; } const s = sorte(l), suite = avant === "liste" && s === "texte" && /^\s{2,}/.test(l);
    if (!suite && (s !== avant || s === "titre")) fin(); m.push(l); if (!suite) avant = s;
  } fin(); return R;
}
function dessinerMorceau(b) {
  const L = b.split("\n"), l0 = L.find(l => l.trim()) || ""; if (/^\s*```/.test(l0)) { const finie = L.length > 1 && /^\s*```\s*$/.test(L.at(-1)), c = carteDe(l0.trim().slice(3).trim().toLowerCase(), L.slice(1, finie ? -1 : undefined), finie); if (c) return c; } if (/^\s*```/.test(l0)) return H("pre", { textContent: L.slice(1, /^\s*```\s*$/.test(L[L.length - 1]) && L.length > 1 ? -1 : undefined).join("\n").trimEnd() });
  const h = l0.match(/^(#{1,6})\s+(.+)/); if (h) return enLigne(H(h[1].length < 3 ? "h3" : "h4"), h[2].replace(/\s*#+$/, "").replace(/^\*\*(.+)\*\*$/, "$1")); if (/^\s*(?:-{3,}|\*{3,})\s*$/.test(l0)) return H("hr");
  if (/^\s*>/.test(l0)) return enLigne(H("blockquote"), L.map(l => l.replace(/^\s*>\s?/, "")).join(" "));
  if (/^\s*\|/.test(l0)) {
    const T = L.filter(l => l.trim()).map(l => l.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim())), i = T.findIndex(r => r.every(c => /^:?-{2,}:?$/.test(c))), nb = c => /^[-+]?[\d\s.,]+(?:\s?(?:€|%|[a-zA-Z]{1,4}))?$/.test(c), tete = i === 1 ? T[0] : null, C = T.filter((r, k) => k !== i && !(tete && !k)), t = H("table"); if (i < 0 && !C.length) return H("p");
    if (tete) t.append(H("thead", {}, H("tr", {}, ...tete.map(c => enLigne(H("th", { scope: "col" }), c))))); t.append(H("tbody", {}, ...C.map(r => H("tr", {}, ...r.map(c => { const d = enLigne(H("td"), c); if (nb(c)) d.className = "nb"; return d; }))))); { triable(t); const v = H("div", { className: "tableau", tabIndex: 0, role: "region", ariaLabel: "Tableau" }, t); return C.length < 4 ? v : H("div", { className: "tableau-bloc" }, v, H("button", { type: "button", className: "lien copier-tab", textContent: "Copier le tableau", onclick: e => copierTableau(t, e.target) })); }
  }
  if (/^\s*(?:[-*•]|\d+[.)])\s/.test(l0)) {
    const pile = []; let racine = null, li = null; for (const l of L) {
      if (!l.trim()) continue; const m = l.match(/^(\s*)(?:[-*•]|(\d+)[.)])\s+(.*)/); if (!m) { if (li) { li.append(" "); enLigne(li, l.trim()); } continue; } const p = m[1].replace(/\t/g, "    ").length, tag = m[2] ? "OL" : "UL"; while (pile.length && p < pile[pile.length - 1].p) pile.pop(); let c = pile[pile.length - 1];
      if (!c || p > c.p + 1 && li) { const e = H(tag); if (m[2]) e.start = +m[2]; c ? li.append(e) : racine = e; pile.push(c = { p, e }); } const k = m[3].match(/^\[([ xX])\]\s+(.*)/); li = H("li"); if (k) { li.className = "afaire" + (k[1] === " " ? "" : " faite"); li.append(H("span", { className: "pcoche", role: "img", ariaLabel: k[1] === " " ? "À faire" : "Fait" })); } const la_ = k ? H("span") : li; if (k) li.append(la_); enLigne(la_, k ? k[2] : m[3]); c.e.append(li);
    } return racine;
  }
  const p = H("p"); L.forEach((l, i) => { if (i) p.append(H("br")); enLigne(p, l); }); return p;
}
function mise(t) { return H("div", { className: "rep" }, ...morceaux(t).map(dessinerMorceau)); }
/* La réponse arrive : les morceaux finis restent en place, le dernier se met à jour. Dix fois par seconde au plus, le reste attend l'image suivante. */
function ecrireVif(ou, t) {
  ou.vif = t; if (ou.image) return; const faire = () => { ou.image = 0; const M = morceaux(ou.vif), V = ou.vus ||= []; for (let i = 0; i < M.length; i++) if (V[i] !== M[i]) { const e = dessinerMorceau(i === M.length - 1 ? clore(M[i]) : M[i]); ou.children[i] ? ou.children[i].replaceWith(e) : ou.append(e); V[i] = M[i]; } while (ou.children.length > M.length) ou.lastChild.remove(); V.length = M.length; if (ou.suit) allerBas(); };
  ou.suit = enBas(); if (Date.now() - (ou.avant || 0) > 90) { ou.avant = Date.now(); faire(); } else ou.image = setTimeout(() => { ou.suit = enBas(); ou.avant = Date.now(); faire(); }, 90);
}
/* « Il coûte **4 200 » : le gras se voit déjà, sans ses étoiles. */
const clore = b => { const l = b.slice(b.lastIndexOf("\n") + 1); return (l.match(/\*\*/g) || []).length % 2 ? /\*\*\s*$/.test(b) ? b.replace(/\*\*\s*$/, "") : b + "**" : (l.match(/`/g) || []).length % 2 && !/^\s*```/.test(b) ? b + "`" : b; };

/* --- le fil --- */
let cible = null, avant = [];                                          /* cible : une série de messages dessinée à part, posée d'un coup */
function poser(e) { if (cible) { cible.append(e); return e; } const f = $("fil"), bas = enBas(); f.querySelector(".vide")?.remove(); f.append(e); if (bas) allerBas(); return e; }
/* Une longue conversation s'ouvre par la fin : les derniers échanges tout de suite, les autres quand on remonte. Dessiner huit cents échanges d'un coup prenait une demi-minute. */
const LOT = 60; const lot = L => { const f = cible = new DocumentFragment(), p = planVu; try { L.forEach(montrer); } finally { cible = null; } return [f, p]; };
function enDeux(L) { let d = Math.max(0, L.length - LOT); while (d && L[d].t !== "moi") d--; return [L.slice(0, d), L.slice(d)]; }
function derouler(L) { const [a, b] = enDeux(L); avant = a; $("fil").replaceChildren(...a.length ? [boutonAvant()] : [], lot(b)[0]); }
/* Avant, après : un curseur entre les deux images. Si leurs proportions diffèrent (recadrée, tournée), un bouton passe de l'une à l'autre. */
function avantApres(u) {
  const a = charger(H("img", { className: "aa-avant", alt: "Avant" }), u + "&avant=1"), b = charger(H("img", { alt: "Après" }), u), r = H("input", { type: "range", min: 0, max: 100, value: 50, ariaLabel: "Curseur entre avant et après", oninput: () => f.style.setProperty("--x", r.value + "%") }), f = H("div", { className: "aa", hidden: false }, b, a, H("span", { className: "aa-trait", ariaHidden: "true" }), H("small", { textContent: "Avant" }), H("small", { textContent: "Après" }), r), bouton = petit("Voir l'image d'avant", () => { const on = f.classList.toggle("vieille"); bouton.textContent = on ? "Revenir à la nouvelle" : "Voir l'image d'avant"; }), tout = H("div", { className: "aa-bloc" }, f, H("div", { className: "sous" }, H("a", { className: "petit", href: u, target: "_blank", textContent: "Ouvrir" })));
  const voir = () => { if (!a.naturalWidth || !b.naturalWidth) return; const x = a.naturalWidth / a.naturalHeight, y = b.naturalWidth / b.naturalHeight; if (Math.abs(x - y) / y > .02) { f.classList.add("simple"); r.hidden = true; if (!bouton.isConnected) tout.lastChild.prepend(bouton); } }; a.addEventListener("load", voir); b.addEventListener("load", voir); a.addEventListener("error", () => { a.remove(); f.classList.add("simple"); r.hidden = true; }); return tout;
}
const voirHaut = new IntersectionObserver(E => { if (E.some(x => x.isIntersecting) && $("fil").scrollHeight > $("fil").clientHeight) remonter(); }, { root: $("fil"), rootMargin: "500px 0px 0px" });
function boutonAvant() { const b = H("button", { type: "button", className: "avant", textContent: "Voir les messages d'avant", onclick: remonter }); voirHaut.disconnect(); voirHaut.observe(b); return b; }
function remonter() {
  const f = $("fil"), b = f.querySelector(".avant"); if (!b || !avant.length) return b?.remove(); const [a, L] = enDeux(avant), [F, p] = lot(L), ancre = b.nextElementSibling, y = ancre?.getBoundingClientRect().top; avant = a; planVu = p;
  b.after(F); if (a.length) { voirHaut.unobserve(b); voirHaut.observe(b); } else b.remove(); if (ancre) f.scrollTop += ancre.getBoundingClientRect().top - y;
}
function montrer(e) {
  if (!cible) oralVu(e);
  if (e.t === "flux") { avEcrit = true; const bas = enBas(); if (!brouillon) brouillon = poser(H("div", { className: "rep" })); ecrireVif(brouillon, e.texte); if (bas) allerBas(); humeurVisi(oral ? "parole" : "ecrit"); return etat("Écrit"); }
  if (brouillon) { brouillon.remove(); brouillon = null; }
  if (e.t === "avance") return cible ? null : avancer(e);
  if (!["rapides", "fin", "etat", "file", "mesure", "fichiers", "ia"].includes(e.t)) (cible || $("fil")).querySelector(".rapides")?.remove();
  if (e.t === "file") return cible ? null : fileVue(e.L); if (e.t === "ia") return cible ? null : iaVues(e.L); if (e.t === "mesure") return mesureVue(e); if (e.t === "fichiers") return fichiersVus(e);
  if (e.t === "moi") { if (!cible) oublierAnticipe(); const m = poser(H("div", { className: "moi" }, bulleMoi(e.texte), sousQuestion(e))); m.dataset.n = e.n ?? ""; planVu = null; if (cible) return; allerBas(); if (occupe) { etat(mode.avec === "claude" ? "Claude réfléchit" : "Réfléchit"); humeurVisi("reflexion"); } }
  else if (e.t === "reponse") poser(reponseVue(e)); else if (e.t === "plan") { montrerPlan(e.etapes); if (!cible && enProjet()) lireProjet(true); } else if (e.t === "options") montrerOptions(e); else if (e.t === "choisi") choisi(e);
  else if (e.t === "rapides") poser(H("div", { className: "rapides" }, ...e.options.map(([v, n]) => H("button", { textContent: n, onclick: () => envoyer(v) })))); else if (e.t === "apprend") proposerApprendre(e); else if (e.t === "nom") lister(); else if (e.t === "visuel") visuelVu(e); else if (e.t === "changements") changementsVus(e); else if (e.t === "coupe") coupeVue(e); else if (e.t === "duel") duelVu(e); else if (e.t === "cle") cleVue(e); else if (e.t === "cle-fin") $("cle-" + e.n)?.remove(); else if (e.t === "outil") { poser(H("p", { className: "outil", textContent: e.texte })); etat("Travaille"); signeVisi(e.texte, "travail"); } else if (e.t === "etat") { etat(e.texte); signeVisi(e.texte); }
  else if (e.t === "video") poser(charger(H("video", { className: "photo", controls: true, loop: true, muted: true, playsInline: true, preload: "metadata", ariaLabel: "Vidéo de GUSTAVE" }), voie(`/api/image?id=${ici}&n=${e.n}${e.k === undefined ? "" : "&k=" + e.k}&e=${e.i ?? ""}`)));
  else if (e.t === "image" && e.avant) poser(avantApres(voie(`/api/image?id=${ici}&n=${e.n}${e.k === undefined ? "" : "&k=" + e.k}&e=${e.i ?? ""}`)));
  else if (e.t === "image") poser(H("a", { className: "photo", target: "_blank", href: voie(`/api/image?id=${ici}&n=${e.n}${e.k === undefined ? "" : "&k=" + e.k}&e=${e.i ?? ""}`) }, charger(H("img", { alt: "Image de GUSTAVE" }), voie(`/api/image?id=${ici}&n=${e.n}${e.k === undefined ? "" : "&k=" + e.k}&e=${e.i ?? ""}`))));
  else if (e.t === "accord") carte(e); else if (e.t === "choix") { const c = $("a" + e.n); if (c) { c.lastChild.replaceWith(H("p", { className: "fait", textContent: e.ok ? "Autorisé" : "Refusé" })); if (c.closest("#bulles")) poser(c); } etat("Travaille"); if (occupe) { humeurVisi("travail"); if (!e.ok) gesteVisi("triste"); } }
  else if (e.t === "fin") { finir(); const d = [...$("fil").querySelectorAll(":scope > .rep")].at(-1); if (d?.e && d.e.n === undefined && e.n !== undefined) d.e.n = e.n - 2; if (e.n !== undefined) nVu = e.n; }
}
function fiche(e, fait) {
  const [titre, ...reste] = e.texte.split("\n"), dit = ok => async () => { b.querySelectorAll("button").forEach(x => x.disabled = true); try { await api("/api/accord", { n: e.n, ok }); fait?.(); } catch (x) { etat(x.message); b.querySelectorAll("button").forEach(x => x.disabled = false); } };
  const b = H("div", { className: "b" }, H("button", { textContent: "Refuser", onclick: dit(false) }), H("button", { className: "fort", textContent: "Autoriser", onclick: dit(true) }));
  return H("div", { className: "accord", id: "a" + e.n }, H("div", {}, H("b", { textContent: titre }), e.source ? H("small", { textContent: e.source }) : null), reste.join("").trim() ? H("pre", { textContent: reste.join("\n") }) : null, b);
}
function carte(e) { if (!$("a" + e.n)) demanderPar(fiche(e)); etat("Attend ton accord"); }
/* Accords venus d'ailleurs : une tâche programmée, le PC, une autre conversation. */
let montres = "";
function attente(e) {
  const L = e.accords.filter(a => a.cid !== ici || !occupe), p = RAPIDE ? null : e.puissance, m = !RAPIDE && e.maj, z = !RAPIDE && !p && !m && e.vitesse, k = JSON.stringify([e.arret, L.map(a => a.n), p?.id, z, m]); if (k === montres) return; montres = k;
  $("attente").replaceChildren(...e.arret ? [H("div", { className: "bandeau" }, H("span", { textContent: "Tout est arrêté." }), H("button", { textContent: "Reprendre", onclick: () => arreter(false) }))] : [], ...m ? [conseilVersion(m)] : [], ...p ? [conseilPuissance(p)] : [], ...z ? [conseilVitesse()] : [], ...L.map(a => fiche(Object.assign(a, { source: a.source + ", " + new Date(a.t * 1000).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }) }), pc)));
  $("arret").textContent = e.arret ? "Reprendre" : "Tout arrêter"; $("arret").dataset.on = e.arret ? "1" : "";
}
/* Le PC a été mesuré : un autre modèle lui irait mieux. Dit une fois, rien ne change sans son accord. */
function conseilPuissance(p) {
  const dire = v => async () => { b.querySelectorAll("button").forEach(x => { x.disabled = true; }); try { await api("/api/regler", { s: "modele", f: "proposition", v }); if (v) etat(`« ${p.nom} » arrive`); montres = ""; pc(); } catch (x) { etat(x.message); b.querySelectorAll("button").forEach(x => { x.disabled = false; }); } };
  const b = H("div", { className: "accord" }, H("div", {}, H("b", { textContent: p.mieux ? "Ton PC peut faire mieux" : "Un modèle plus vif irait mieux à ton PC" }), H("p", { className: "second", textContent: p.dit })), H("div", { className: "b" }, H("button", { textContent: "Garder l'actuel", onclick: dire(false) }), H("button", { className: "fort", textContent: `Passer à « ${p.nom} » (${String(p.go).replace(".", ",")} Go)`, onclick: dire(true) }))); return b;
}
async function arreter(on) { try { await api("/api/arret", { reprendre: !on }); } catch (x) { etat(x.message); } fermerVolet(); pc(); }
$("arret").onclick = async () => { if ($("arret").dataset.on) return arreter(false); if (await sur("Tout arrêter ? GUSTAVE cesse ce qu'il fait et ne change plus rien sur le PC jusqu'à ce que tu appuies sur Reprendre.")) arreter(true); };
function occuper(on) { if (on && !occupe) depuisQuand = Date.now(); occupe = on; document.body.classList.toggle("occupe", on); taille(); }
let gentil = false;                                                    /* il vient d'être remercié */
function finir() { flux?.close(); flux = null; occuper(false); avanceFinie(); fileVue([]); iaVues([]); legendeEncres(); $("quand")?.remove(); nVu = -1; pc(); lister(); if (enProjet()) lireProjet(true); humeurVisi("veille"); if (!oral) { gesteVisi(gentil ? "calin" : "oui", true, gentil ? "coeur" : "fini"); finLue(); } gentil = false; }
/* Suit la réponse. Réseau coupé ou téléphone en veille : on reprend au numéro suivant, rien n'est perdu. */
function suivre() {
  flux?.close(); clearTimeout(attend); const id = ici, s = flux = new EventSource(voie(`/api/suivre?id=${id}&depuis=${suite}`));
  s.onmessage = m => { if (id !== ici) return s.close(); const e = JSON.parse(m.data); essai = 0; if (e.i !== undefined) suite = e.i + 1; montrer(e); };
  s.onerror = () => { s.close(); if (id !== ici || !occupe || flux !== s) return; etat("Liaison coupée, nouvel essai"); attend = setTimeout(reprendre, Math.min(15000, 1000 * 2 ** essai++)); };
}
async function reprendre() { const id = ici; try { const c = await api("/api/conversation?id=" + id); if (id !== ici) return; if (c.occupe) suivre(); else ouvrir(id); } catch { if (id === ici && occupe) attend = setTimeout(reprendre, Math.min(15000, 1000 * 2 ** essai++)); } }
document.addEventListener("visibilitychange", () => { if (!document.hidden && !$("tout").hidden) { if (occupe) reprendre(); else pc(); } });

const IDEES = ["Où en est mon agenda ?", "Résume mes messages", "Comment va ce PC ?"];
function neuve() { gardeTexte(); fileVue([]); iaVues([]); $("quand")?.remove(); $("correction")?.remove(); $("legende-encres")?.remove(); quitterPrive(); viderBulles(); mode = { ...mode, avec: mode.defaut, plan: false, prive: false, liste: null, sans: [] }; fermerVisuel(); projetR = null; copieIci(""); fusionIci(); $("ouvrirfeuille").hidden = true; fermerFeuille(); if (local) lireEquipe(); dessinerMode(); titre = ""; flux?.close(); flux = null; ici = null; suite = 0; avant = []; brouillon = null; occuper(false); history.replaceState(0, "", lien()); if (RAPIDE) { $("fil").replaceChildren(); $("engrand").hidden = true; return; } $("fil").replaceChildren(H("div", { className: "vide" }, H("h1", { textContent: "Que veux-tu faire ?" }), H("p", { textContent: !invite ? "GUSTAVE agit sur ton PC, et demande ton accord avant de changer quelque chose." : invite.role === "demander" ? `Tu es invité sur « ${invite.projet} ». GUSTAVE en voit les fichiers et rien d'autre. Chaque changement attend l'accord du propriétaire.` : `Tu es invité sur « ${invite.projet} ». Pose tes questions sur ses fichiers ; tu ne peux rien y changer.` }), ...(invite ? ["Liste les fichiers", "Quels sont les derniers fichiers modifiés ?"] : IDEES).map(x => H("button", { textContent: x, onclick: () => envoyer(x) })))); fermerVolet(); marquer();  lieuEspace(); }
async function ouvrir(id) {
  gardeTexte(); const neuve_ = id !== ici; if (neuve_) quitterPrive(); viderBulles(); fileVue([]); iaVues([]); $("quand")?.remove(); $("correction")?.remove(); nVu = -1;   flux?.close(); flux = null; const c = await api("/api/conversation?id=" + id).catch(x => { etat(x.message); }); if (!c) return neuve();
  ici = id; suite = 0; brouillon = null; if (neuve_) rendreTexte(); history.replaceState(0, "", lien(id)); avant = []; occuper(c.occupe); dessinerLieu(c.dossier); titre = c.titre || ""; if (c.mode) { mode = c.mode; dessinerMode(); } derouler(c.messages); if (!c.messages.length) projetVide(); allerBas(); legendeEncres(); lireProjet(); copieIci(c.copie); fusionIci(); suivreDeroule(c.deroule); fermerVolet(); marquer(); montres = ""; if (c.occupe) suivre(); else pc();
}
async function envoyer(t) {
  t = (t ?? $("texte").value).trim(); if (t) t = await avecCamera(t); if (occupe && (t || joints.length) && !RAPIDE) {                             /* pendant qu'il répond : maintenant, ou à la suite dans la même conversation */
    if (joints.some(j => !j.chemin)) return etat("Le fichier part encore"); if (invite) return etat("GUSTAVE répond déjà"); return demanderQuand(avecMontres(t), joints.map(j => j.chemin)); }
  if (RAPIDE && t && !occupe) return envoyerRapide(t);
  if (occupe) return RAPIDE ? void api("/api/arreter", { id: ici }).catch(x => etat(x.message)) : arreterDemande(); if (!t && !joints.length) return; if (joints.some(j => !j.chemin)) return etat("Le fichier part encore");
  if (DIT_REUNION.test(t) && surPc()) { $("texte").value = ""; taille(); return demanderReunion(); }
  t = avecMontres(t); gentil = /\b(?:merci|bravo|t'es (?:le meilleur|génial|top)|je t'adore|bien joué)\b/i.test(t); anticiper(t, joints.map(j => j.nom)); occuper(true); humeurVisi("reflexion"); try { if (auto && !ici && !joints.length) await choisirPc((await api("/api/pcs")).conseil, true); const r = await api("/api/demander", { id: ici, texte: t, fichiers: joints.map(j => j.chemin), oral: oral ? true : undefined, coupe: oral?.coupee || undefined, espace: ici || !espace ? undefined : espace, dossier: ici || !lieu && espace && !surPc() ? undefined : lieu, ...(ici ? {} : { ...(mode.liste ? { equipe: mode.liste } : {}), ...(mode.sans?.length ? { sans: mode.sans } : {}), plan: mode.plan, prive: mode.prive }) }); dire_(t); $("texte").value = ""; gardeTexte(); taille(); joints = []; dessinerJoints(); ici = r.id; suite = 0; history.replaceState(0, "", lien(ici)); suivre(); } catch (x) { occuper(false); oublierAnticipe(); etat(x.message || "Le PC ne répond pas"); humeurVisi("veille"); if (x.message) avertir({ titre: "Ta demande n'est pas partie", texte: x.message, genre: "erreur", vers: /modèle|téléchargement|démar/i.test(x.message) ? "modele" : "" }); }
}
$("ecrire").onsubmit = e => { e.preventDefault(); envoyer(); };
const taille = () => { const t = $("texte"); $("corriger").hidden = !local || t.value.trim().length < 12; t.style.height = "auto"; t.style.height = t.scrollHeight + "px"; document.body.classList.toggle("ajoute", occupe && !!t.value.trim()); document.body.classList.toggle("rien-ecrit", !t.value.trim() && !joints.length); $("envoyer").ariaLabel = !occupe ? "Envoyer" : t.value.trim() ? "Envoyer à la suite" : "Arrêter"; };
$("texte").oninput = () => { taille(); reveiller(); if (!occupe) humeurVisi($("texte").value ? "ecoute" : "veille"); }; $("texte").onkeydown = e => { if (remonterDites(e)) return; if (e.key === "Enter" && !e.shiftKey && !e.isComposing && matchMedia("(pointer:fine)").matches) { e.preventDefault(); envoyer(); } };

/* --- fichiers joints --- */
$("joindre").onclick = () => $("fichiers").click();
$("fichiers").onchange = e => { for (const f of e.target.files) joindre(f); e.target.value = ""; };
document.addEventListener("dragover", e => e.preventDefault()); document.addEventListener("drop", e => { e.preventDefault(); if ($("tout").hidden) return; const I = [...e.dataTransfer.items || []].map(x => x.kind === "file" ? x.webkitGetAsEntry?.() : null), F = [...e.dataTransfer.files]; if (I.some(x => x?.isDirectory)) I.forEach((x, k) => x?.isDirectory ? joindreDossier(x) : F[k] && joindre(F[k])); else for (const f of F) joindre(f); });
/* Un dossier déposé part fichier par fichier, et se joint d'un bloc. */
async function joindreDossier(d) {
  const j = { nom: d.name }, lot_ = Date.now().toString(36).slice(-5); joints.push(j); dessinerJoints(); let n = 0;
  try { const L = await contenuDe(d), gros = L.reduce((s, x) => s + x[1].size, 0); if (!L.length) throw Error("Ce dossier est vide"); if (gros > 5e8) throw Error("Ce dossier fait plus de 500 Mo. Choisis-le plutôt avec le bouton dossier, sans le copier."); let c = "";
    for (const [p, f] of L) { if (!joints.includes(j)) return; if (!f.size) continue; const k = p.lastIndexOf("/"), r = await fetch(voie(`/api/fichier?nom=${encodeURIComponent(p.slice(k + 1))}&lot=${lot_}&dossier=${encodeURIComponent(d.name + "/" + p.slice(0, Math.max(0, k)))}`), { method: "POST", body: f, headers: { "Content-Type": "application/octet-stream" } }), x = await r.json(); if (!r.ok) throw Error(x.erreur); c ||= x.chemin.slice(0, x.chemin.length - p.length - 1); j.nom = `${d.name}, ${++n} sur ${L.length}`; dessinerJoints(); }
    if (!n) throw Error("Ce dossier est vide"); j.nom = `${d.name}, ${n} fichiers`; j.chemin = c; }
  catch (x) { joints = joints.filter(y => y !== j); etat(x.message || "Le dossier n'est pas parti"); } dessinerJoints();
}
async function joindre(f) {
  const j = { nom: f.name || "photo.jpg" }; joints.push(j); dessinerJoints();
  try { const r = await fetch(voie("/api/fichier?nom=" + encodeURIComponent(j.nom)), { method: "POST", body: f, headers: { "Content-Type": "application/octet-stream" } }), d = await r.json(); if (!r.ok) throw Error(d.erreur); j.chemin = d.chemin; }
  catch (x) { joints = joints.filter(y => y !== j); etat(x.message || "Le fichier n'est pas parti"); } dessinerJoints();
}
function dessinerJoints() { $("joints").replaceChildren(...joints.map(j => H("button", { type: "button", textContent: j.nom + (j.chemin ? "  ×" : "  envoi…"), ariaLabel: "Enlever " + j.nom, onclick: () => { joints = joints.filter(y => y !== j); dessinerJoints(); } }))); }

/* --- le dossier où l'on travaille --- */
let lieu = "", vueLieu = null; const court = c => c.replace(/[\/\\]+$/, "").split(/[\/\\]/).pop() || c;
function dessinerLieu(d) { $("ouvrirapercu").hidden = !(d && ici && peutApercu()); lieu = d || ""; $("lieudit").textContent = lieu ? court(lieu) : "Tout l'ordinateur"; $("choisirlieu").title = lieu || "Travailler dans un dossier"; $("lieuoter").hidden = !lieu; $("lieu").classList.toggle("choisi", !!lieu); }
async function poserLieu(d) { if (ici) { try { d = (await api("/api/dossiers", { id: ici, dossier: d })).dossier; } catch (x) { return etat(x.message); } } dessinerLieu(d); $("lieux").close(); $("texte").focus(); }
async function montrerLieux(d) {
  $("lerreur").textContent = ""; try { vueLieu = await api("/api/dossiers" + (d ? "?d=" + encodeURIComponent(d) : "")); } catch (x) { $("lerreur").textContent = x.message; return; }
  const v = vueLieu, L = v.racines || v.dossiers.map(n => ({ nom: n, chemin: v.chemin.replace(/[\/\\]$/, "") + "/" + n })), n = v.fichiers || 0;
  if (!v.racines) $("projets").hidden = true; else if ($("lprojets").childElementCount) $("projets").hidden = false; $("lhaut").hidden = !!v.racines; $("lchoisir").hidden = !!v.racines; if (v.chemin) $("lchoisir").textContent = `Travailler dans « ${v.nom} »`; $("ldit").textContent = v.racines ? "GUSTAVE cherche, lit et range d'abord là. Il demande toujours avant de changer quelque chose." : `${v.chemin}, ${n ? n + (n > 1 ? " fichiers" : " fichier") : "aucun fichier"}`;
  $("llieux").replaceChildren(...L.map(x => H("button", { textContent: x.nom, onclick: () => montrerLieux(x.chemin) })), ...(L.length ? [] : [H("p", { className: "second", textContent: "Pas de sous-dossier." })])); $("llieux").scrollTop = 0;
}
$("choisirlieu").onclick = async () => { await montrerLieux(lieu); if (!vueLieu) await montrerLieux(""); $("lieux").showModal(); if (local) chantiers().then(dessinerProjets, () => {}); }; $("lhaut").onclick = () => montrerLieux(vueLieu.parent); $("lchoisir").onclick = () => poserLieu(vueLieu.chemin); $("lieuoter").onclick = () => poserLieu("");

/* --- qui répond, plan d'abord, sans trace ; reprendre une question ; plan coché et choix à toucher --- */
let planVu = null;
const NOMS_IA = { claude: "Claude", gemini: "Gemini", chatgpt: "ChatGPT", grok: "Grok", copilot: "Copilot", opencode: "OpenCode", kiro: "Kiro", hybride: "Hybride", agent: "Agent" }, IAS = ["claude", "gemini", "chatgpt", "grok", "copilot", "opencode", "kiro"], conversation = d => api("/api/conversation", { id: ici, ...d });
const pct = x => Math.round(100 * x) + "\u00a0%", plein = () => Math.max(0, ...mode.jauge.map(x => x.part));
/* La jauge de l'abonnement : ce que Claude a annoncé avec sa dernière réponse. */
function jauges(L, r) { return L.length ? L.map(x => H("div", {}, H("span", {}, H("span", { textContent: x.nom }), H("span", { textContent: pct(x.part) })), H("progress", { max: 1, value: x.part, ariaLabel: `${x.nom}, limite de Claude consommée` }), H("small", { textContent: (x.revient ? "Revient à zéro " + (x.revient.startsWith("le ") ? x.revient : "à " + x.revient) + "." : "Repartie de zéro.") + (x.part * 100 >= r ? " Réserve atteinte." : x.avance > .1 ? " Tu vas plus vite que d'habitude." : "") }))) : [H("small", { textContent: "Ta limite Claude s'affiche ici après sa première réponse." })]; }
function dessinerMode() {
  dessinerIas();
  const q = mode.equipe, un = q?.liste.find(x => x.on); $("ouvrirmode").hidden = RAPIDE || !!invite; $("texte").placeholder = un && un.id !== "gustave" && un.id !== "hybride" ? (innerWidth < 420 ? "Ta demande" : "Demander à " + un.nom) : innerWidth < 420 ? "Ta demande" : "Demander à GUSTAVE"; $("modedit").textContent = (q ? q.resume : "GUSTAVE") + (mode.prive ? ", sans trace" : mode.plan ? ", plan d'abord" : ""); if (!$("mode").open) return;
  if (q) { $("moliste").replaceChildren(equipesPretes(q, L => changerEquipe(L)), listeEquipe(q, L => changerEquipe(L))); $("moportee").textContent = q.liste.length < 2 ? "" : q.propre ? "Cet ordre vaut pour cette conversation seulement." : "C'est ton ordre habituel. Un changement ici ne vaut que pour cette conversation."; $("moremettre").hidden = $("mohabituel").hidden = !q.propre; $("mohabituel").hidden ||= !local; }
  $("mojauge").replaceChildren(...mode.claude ? jauges(mode.jauge, mode.reserve) : []); $("morelier").hidden = !local || (q?.liste.length || 0) > 1; $("moreglages").hidden = !local || (q?.liste.length || 0) < 2;
  $("moplan").checked = mode.plan; $("moprive").checked = mode.prive; $("moprive").disabled = !!ici; $("moprivel").hidden = $("moprivedit").hidden = !!ici && !mode.prive; $("fnom").hidden = $("moeffacer").hidden = !ici || mode.prive; if (document.activeElement !== $("monom")) $("monom").value = titre;
}
async function changerMode(d) { $("moerreur").textContent = ""; if (ici && !occupe) { try { mode = { ...mode, ...(await conversation({ faire: "regler", ...d })).mode }; } catch (x) { $("moerreur").textContent = x.message; } } else if (ici) $("moerreur").textContent = "Attends la fin de sa réponse."; else mode = { ...mode, ...d }; dessinerMode(); pc(); }
$("ouvrirmode").onclick = () => { $("moerreur").textContent = ""; $("mode").showModal(); dessinerMode(); pc(); };
$("moplan").onchange = () => changerMode({ plan: $("moplan").checked }); $("moprive").onchange = () => changerMode({ prive: $("moprive").checked }); $("morelier").onclick = () => { $("mode").close(); ouvrirHub("grandes"); };
$("fnom").onsubmit = async e => { e.preventDefault(); try { titre = (await conversation({ faire: "renommer", titre: $("monom").value })).titre; lister(); $("mode").close(); } catch (x) { $("moerreur").textContent = x.message; } };
$("moeffacer").onclick = async () => { if (!await sur("Effacer cette conversation ? Elle ne pourra pas être retrouvée.")) return; try { await conversation({ faire: "effacer" }); ici = null; $("mode").close(); neuve(); lister(); } catch (x) { $("moerreur").textContent = x.message; } };
function quitterPrive() { if (ici && mode.prive && !occupe) conversation({ faire: "effacer" }).catch(() => {}); }
const petit = (t, f, plus = {}) => H("button", { type: "button", className: "petit", textContent: t, onclick: f, ...plus });
function sousQuestion(e) {
  if (RAPIDE || invite || e.n === undefined || e.n === "") return null; const L = [petit("Modifier", ev => editer(ev.target.closest(".moi"), e)), typeof local !== "undefined" && local && !mode.prive ? petit("Revenir avant", () => revenirAvant(e.n), { title: "Les fichiers et la conversation comme avant cette question" }) : null];
  if (e.versions > 1) L.unshift(petit("‹", () => changerVersion(e.n, e.rang - 1), { ariaLabel: "Version précédente", disabled: !e.rang }), H("span", { textContent: `${e.rang + 1} sur ${e.versions}` }), petit("›", () => changerVersion(e.n, e.rang + 1), { ariaLabel: "Version suivante", disabled: e.rang + 1 === e.versions }));
  return H("div", { className: "sous" }, ...L);
}
async function changerVersion(n, rang) { try { await conversation({ faire: "version", n, rang }); await ouvrir(ici); while (avant.length && !$("fil").querySelector(`[data-n="${n}"]`)) remonter(); $("fil").querySelector(`[data-n="${n}"]`)?.scrollIntoView({ block: "center" }); } catch (x) { etat(x.message); } }
function editer(m, e) {
  if (occupe || !m) return etat("Attends la fin de sa réponse"); const vieux = [...m.children], t = H("textarea", { value: e.texte.replace(/\n?^Fichier joint : .+$/gm, ""), rows: Math.min(10, e.texte.split("\n").length + 1), ariaLabel: "Ta question" }), rendre = () => m.replaceChildren(...vieux);
  m.replaceChildren(H("form", { className: "editer", onsubmit: v => { v.preventDefault(); refaire(e.n, t.value); }, onkeydown: v => { if (v.key === "Escape") rendre(); else if (v.key === "Enter" && !v.shiftKey && !v.isComposing && matchMedia("(pointer:fine)").matches) { v.preventDefault(); refaire(e.n, t.value); } } }, t, H("p", { className: "second", textContent: "L'ancienne suite est gardée. Ce qui a déjà été fait sur le PC n'est pas défait." }), H("div", { className: "paire" }, H("button", { className: "fort", textContent: "Envoyer" }), H("button", { type: "button", textContent: "Annuler", onclick: rendre })))); t.focus(); t.setSelectionRange(t.value.length, t.value.length);
}
async function refaire(n, texte, par) { if (occupe) return etat("Attends la fin de sa réponse"); try { await conversation({ faire: "reprendre", n, texte, par }); const L = [...$("fil").children], i = L.findIndex(x => x.dataset.n === String(n)); if (i >= 0) L.slice(i).forEach(x => x.remove()); occuper(true); suite = 0; suivre(); } catch (x) { etat(x.message); } }
const refaireSous = (b, par) => { const q = [...$("fil").querySelectorAll(".moi")].findLast(m => m.compareDocumentPosition(b) & 4); if (q?.dataset.n) refaire(+q.dataset.n, "", par); };
function reponseVue(e) {
  const v = e.voix?.[0]?.cote ? H("div", { className: "rep" }, coteACote(e.voix)) : mise(e.texte); v.e = e; if (encres) { v.classList.add("encree"); colorer(v, e); } if (e.par && NOMS_IA[e.par]) v.prepend(H("p", { className: "par", textContent: NOMS_IA[e.par] })); if (e.pensees && !e.enroute) v.prepend(penseesVues(e.pensees)); if (RAPIDE || e.enroute) { const s = RAPIDE && !e.enroute && ecrireSous(e); s && v.append(s); return v; }
  const c = petit("Copier", async () => { await copier(e.texte); c.textContent = "Copié"; setTimeout(() => { c.textContent = "Copier"; }, 1500); }); v.append(H("div", { className: "sous" }, c, annulerRetouche(e), invite || mode.prive || !IAS.includes(e.par) || e.n === undefined ? null : petit("Garder la méthode", () => apprendre(e.n)), invite ? null : petit("Refaire", ev => refaireSous(ev.target)), pasBon(e), invite || e.n === undefined || (e.texte || "").length < 200 ? null : petit("Faire vérifier", () => { if (!occupe) envoyer("Fais vérifier cette réponse"); }), ...refaireAvec(e), ecouterSous(e))); if (e.voix?.length > 1 && !e.voix[0].cote) v.append(chacun(e.voix)); return v;
}
/* GUSTAVE apprend de Claude : la méthode est écrite par l'IA qui a répondu, relue ici, et gardée seulement si la personne le veut. */
let apn = -1, apsuite = 0;
function proposerApprendre(e) {
  if (RAPIDE || invite) return; const dire = async d => { b.remove(); return conversation0("/api/apprendre", d); }, b = demanderPar(H("div", { className: "accord apprend" }, H("div", {}, H("b", { textContent: `${e.par} a montré comment faire` }), H("p", { className: "second", textContent: "GUSTAVE peut garder sa méthode et refaire ce genre de travail seul, sans Internet." }),
    e.premier && local ? H("p", { className: "second" }, `Elle ira dans ${e.dossier}. `, H("button", { type: "button", className: "lien", textContent: "Changer de dossier", onclick: () => ouvrirHub("dossiers") })) : null),
    H("div", { className: "b" }, H("button", { textContent: "Non merci", onclick: async () => { const r = await dire({ faire: "refuser" }).catch(() => ({})); if (r.fini) etat("Je ne le proposerai plus. Réglages, Mémoire, pour le remettre."); } }), H("button", { className: "contour", textContent: "Voir la méthode", onclick: () => { b.remove(); apprendre(e.n); } }), H("button", { className: "fort", textContent: "Ok", ariaLabel: "Ok, garder la méthode", onclick: async () => { try { await dire({ faire: "direct", n: e.n }); etat("Je garde la méthode"); } catch (x) { avertir({ titre: "Méthode non gardée", texte: x.message, genre: "erreur" }); } } }))));
}
async function apprendre(n) { apn = n; $("aperreur").textContent = ""; dessinerApprendre({ etape: "encours", dit: "Un instant" }); $("apprend").showModal(); try { dessinerApprendre(await conversation0("/api/apprendre", { faire: "preparer", n })); } catch (x) { dessinerApprendre({ etape: "rate", dit: x.message }); } }
function dessinerApprendre(r) {
  clearTimeout(apsuite); const pret = r.etape === "pret"; $("apdit").textContent = r.dit || ""; $("apdit").classList.toggle("tourne", r.etape === "encours"); $("fap").hidden = !pret; $("aprefaire").hidden = r.etape !== "rate"; $("apfini").hidden = true;
  if (pret) { for (const k of ["titre", "quand", "mots", "texte"]) $("ap" + k).value = r.fiche[k]; $("apretire").textContent = r.alerte ? "Attention : " + r.alerte + "." : r.retire.length ? "Remplacé pour rester entre nous : " + r.retire.join(", ") + "." : "Relis : aucun nom ni chemin ne doit y rester."; $("apdit").textContent = `Écrite par ${r.par}. Corrige ce que tu veux.`; }
  if (r.etape === "encours") apsuite = setTimeout(async () => { if ($("apprend").open) try { dessinerApprendre(await conversation0("/api/apprendre", { faire: "etat" })); } catch (x) { dessinerApprendre({ etape: "rate", dit: x.message }); } }, 1500);
}
function montrerPlan(L) {
  const fini = L.filter(x => x.etat === "fait").length, v = H("div", { className: "plan" }, H("b", { textContent: fini === L.length ? "Plan terminé" : `Plan, ${fini} sur ${L.length}` }), H("ol", {}, ...L.map(x => { const l = H("li", { className: x.etat }, H("span", { className: "case", ariaHidden: "true" }), H("span", { textContent: x.texte }), H("span", { className: "cache", textContent: { fait: ", fait", en_cours: ", en cours", a_faire: "" }[x.etat] })); return l; })));
  if (planVu?.isConnected) { planVu.replaceWith(v); planVu = v; } else planVu = poser(v);
}
function montrerOptions(e) {
  if ($("o" + e.n)) return; const dire = v => async () => { c.querySelectorAll("button,input").forEach(b => { b.disabled = true; }); try { await conversation0("/api/choisir", { n: e.n, valeur: v ?? t.value }); } catch (x) { etat(x.message); c.querySelectorAll("button,input").forEach(b => { b.disabled = false; }); } }, t = H("textarea", { rows: 1, maxLength: 4000, ariaLabel: "Autre réponse", placeholder: "Autre réponse", oninput: () => { t.style.height = "auto"; t.style.height = Math.min(innerHeight * .4, t.scrollHeight + 2) + "px"; }, onkeydown: v => { if (v.key === "Enter" && !v.shiftKey && !v.isComposing) { v.preventDefault(); if (t.value.trim()) dire()(); } } });
  const c = H("div", { className: "accord options", id: "o" + e.n }, H("b", { textContent: e.question }), H("div", { className: "lignes" }, ...e.options.map(o => H("button", { textContent: o, onclick: dire(o) }))), H("form", { className: "paire autre", onsubmit: v => { v.preventDefault(); if (t.value.trim()) dire()(); } }, t, H("button", { textContent: "Répondre" }))); poser(c); etat("Attend ton choix");
}
const conversation0 = (u, d) => api(u, { id: ici, ...d });
function choisi(e) { const v = H("div", { className: "accord", id: e.n ? "o" + e.n : "" }, H("b", { textContent: e.question }), H("p", { className: "fait", textContent: e.valeur || "Pas de réponse" })), c = e.n && $("o" + e.n); if (c) c.replaceWith(v); else poser(v); }
let attenteRecherche = 0; $("chercher").oninput = () => { clearTimeout(attenteRecherche); attenteRecherche = setTimeout(lister, 220); };

/* --- réflexion, ALPHA et consigne générale --- */
let eff = null;
function dessinerEffort(r) {
  eff = r; const n = r.niveaux.find(x => x.id === r.niveau); $("ouvrireffort").hidden = false; $("effortdit").replaceChildren(H("span", { className: r.alpha ? "" : "long", textContent: r.alpha ? "ALPHA, " : "Réflexion " }), n.nom.toLowerCase()); if (!$("effort").open) return;
  if ($("eniveaux").childElementCount < 2) $("eniveaux").append(...r.niveaux.map(x => H("label", { className: "niveau" }, H("input", { type: "radio", name: "niveau", value: x.id, onchange: () => changerEffort({ niveau: x.id }) }), H("span", {}, H("b", { textContent: x.nom }), H("span", { className: "second", textContent: x.dit })))));
  $("eniveaux").querySelector(`[value=${r.niveau}]`).checked = true; $("enote").textContent = r.note || ""; $("ealpha").checked = r.alpha; $("ealphadit").textContent = r.equipe.dit; $("eequipe").replaceChildren(...r.equipe.capable ? r.equipe.equipe.map(x => H("li", { textContent: `${x.role} : ${x.nom}` })) : []);
  $("ejournal").hidden = !r.equipe.journal.length; $("ltravauxalpha").replaceChildren(...r.equipe.journal.map(j => H("p", { className: "second", textContent: `«\u00a0${j.demande.slice(0, 90).replace(/ (?=[?!:;])/g, "\u00a0")}${j.demande.length > 90 ? "…" : ""}\u00a0» ${j.parts.length ? j.parts.join(", ") + ". " : ""}Relu par ${j.relu}, ${j.corriges ? j.corriges + (j.corriges > 1 ? " corrections" : " correction") : "rien à corriger"}, ${j.duree < 100 ? j.duree + " s" : Math.round(j.duree / 60) + " min"}.` })));
}
const lireEffort = () => api("/api/effort").then(dessinerEffort, () => { $("ouvrireffort").hidden = true; });
async function changerEffort(d, dit = "") { $("eerreur").textContent = $("edit").textContent = ""; try { dessinerEffort(await api("/api/effort", d)); $("edit").textContent = dit; } catch (x) { $("eerreur").textContent = x.message; if (eff) dessinerEffort(eff); } }
$("ouvririas").onclick = () => { $("iaerreur").textContent = ""; $("ias").showModal(); dessinerIas(); }; $("iaordre").onclick = () => { $("ias").close(); $("ouvrirmode").click(); };
$("iatout").onclick = async () => { await reglerIas({ sans: [] }); if (mode.equipe?.liste.some(x => !x.on)) await changerEquipe(mode.equipe.liste.map(x => ({ id: x.id, on: true, passe: x.passe }))); dessinerIas(); };
$("ouvrireffort").onclick = async () => { $("eerreur").textContent = $("edit").textContent = ""; $("effort").showModal(); await lireEffort(); $("econsigne").value = eff?.consigne || ""; $("echef").hidden = !local; };
$("ealpha").onchange = () => changerEffort({ alpha: $("ealpha").checked }); $("fconsigne").onsubmit = e => { e.preventDefault(); changerEffort({ consigne: $("econsigne").value }, $("econsigne").value.trim() ? "Enregistré. Elle vaut dès ta prochaine demande." : "Consigne retirée."); };
$("echef").onclick = async () => { $("effort").close(); if (local) await ouvrirHub("melange"); else $("ouvrirmelange").click(); try { const r = await melange({ faire: "effort" }), m = (await api("/api/melange")).metiers.find(x => x.id === "chef"); if (r && m) ouvrirMetier(m); } catch (x) { etat(x.message); } };

/* --- compétences (GA1 à GA3) --- */
const FAMILLES = [["Les tiennes", c => c.a_moi], ["Livrées avec GUSTAVE", c => c.origine === "innee"], ["Références pour le code, le design et les jeux", c => c.origine === "reference"]]; let comps = [], ouverte = null;
const faireComp = (faire, plus) => api("/api/competence", { faire, ...plus });
async function lireComps() { comps = (await api("/api/competences")).liste; dessinerComps(); }
function dessinerComps() {
  const nu = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(), q = nu($("cchercher").value.trim()), ouverts = new Set([...$("lcomps").querySelectorAll("details[open]")].map(d => d.dataset.f));
  $("lcomps").replaceChildren(...FAMILLES.map(([nom, dedans], i) => { const L = comps.filter(dedans).filter(c => !q || nu(c.titre + " " + c.description).includes(q)); if (!L.length) return i || q ? "" : H("p", { className: "second", textContent: "Tu n'en as pas encore ajouté." });
    const d = H("details", { open: !i || !!q || ouverts.has(nom) }, H("summary", {}, nom, H("small", { textContent: ` ${L.length}` })), ...L.map(c => H("div", { className: "comp" }, H("button", { onclick: () => ouvrirComp(c) }, H("span", { textContent: c.titre }), H("small", { textContent: c.alerte ? "À relire : " + c.alerte : (c.toujours ? "Toujours active. " : "") + c.description })),
      H("button", { className: "inter", role: "switch", ariaChecked: String(c.actif), ariaLabel: c.titre, onclick: async () => { $("cerreur").textContent = ""; try { await faireComp(c.actif ? "eteindre" : "allumer", { c: c.id }); await lireComps(); } catch (x) { $("cerreur").textContent = x.message; if (c.alerte) ouvrirComp(c); } } })))); d.dataset.f = nom; return d; }));
}
async function ouvrirComp(c) {
  ouverte = c; const x = c ? await api("/api/competence?c=" + encodeURIComponent(c.id)) : { titre: "Nouvelle compétence", texte: "", a_moi: true }; $("cotitre").textContent = x.titre; $("coneuf").hidden = !!c; $("conom").value = $("cowhen").value = $("coerreur").textContent = ""; $("cotexte").value = x.texte; $("cotexte").readOnly = !x.a_moi;
  const v = x.provenance; $("coorigine").textContent = v?.depot ? `Vient de ${v.depot}, version ${(v.version || "").slice(0, 7)} du ${datefr(v.date)}${v.licence ? ", licence " + v.licence : ""}. Elle ne se met pas à jour seule.` : "";
  $("coretours").replaceChildren(...x.retours?.length ? [H("h3", { textContent: "Ce que tu as corrigé" }), ...x.retours.map((t, n) => H("div", { className: "choix" }, H("p", { textContent: t }), H("button", { textContent: "Oublier", onclick: async () => { if (!await sur("Oublier cette correction ?", { detail: t, oui: "Oublier" })) return; try { await faireComp("oublier", { c: c.id, n }); await ouvrirComp(c); } catch (y) { $("coerreur").textContent = y.message; } } })))] : []);
  $("coalerte").textContent = x.alerte ? `Attention : ${x.alerte}. Lis-la en entier avant de l'allumer.` : ""; $("cogarder").hidden = !x.a_moi; $("cogarder").textContent = "Enregistrer"; $("coeffacer").hidden = !c || !x.a_moi; $("cotoujours").hidden = !c; $("cotoujours").textContent = x.alerte ? "Je l'ai lue, l'allumer" : c?.toujours ? "Seulement quand elle sert" : "Toujours active"; if (!$("comp").open) $("comp").showModal();
}
const tenterComp = f => async e => { e?.preventDefault(); $("coerreur").textContent = ""; try { await f(); $("comp").close(); await lireComps(); } catch (x) { $("coerreur").textContent = x.message; } };
$("fcomp").onsubmit = tenterComp(() => faireComp("ecrire", ouverte ? { c: ouverte.id, texte: $("cotexte").value } : { nom: $("conom").value || "Compétence", declencheurs: $("cowhen").value || $("conom").value, texte: $("cotexte").value }));
$("cotoujours").onclick = tenterComp(() => faireComp(ouverte.alerte ? "relue" : ouverte.toujours ? "parfois" : "toujours", { c: ouverte.id })); $("coeffacer").onclick = tenterComp(async () => { if (!await sur(`Mettre « ${ouverte.titre} » à la corbeille ?`)) return; await faireComp("effacer", { c: ouverte.id }); });
async function ajouterComp(source) { $("cerreur").textContent = ""; $("cdit").textContent = "Ajout en cours"; try { const r = await faireComp("ajouter", { source }), n = r.ajoutees.length; $("cdit").textContent = `${n > 1 ? n + " compétences ajoutées" : "Ajoutée"} : ${r.ajoutees.slice(0, 5).join(", ")}${n > 5 ? "…" : ""}` + (r.alertes ? ". À relire avant de s'en servir." : ""); await lireComps(); } catch (x) { $("cdit").textContent = ""; $("cerreur").textContent = x.message; } }
async function fichiersComp(L) { for (const f of L) { try { const r = await fetch(voie("/api/fichier?nom=" + encodeURIComponent(f.name)), { method: "POST", body: f, headers: { "Content-Type": "application/octet-stream" } }), d = await r.json(); if (!r.ok) throw Error(d.erreur); await ajouterComp(d.chemin); } catch (x) { $("cerreur").textContent = x.message; } } }
$("ouvrircomp").onclick = async () => { fermerVolet(); $("cdit").textContent = $("cerreur").textContent = $("cchercher").value = ""; try { await lireComps(); $("comps").showModal(); } catch (x) { etat(x.message); } };
$("cfichier").onclick = () => $("cfichiers").click(); $("cfichiers").onchange = e => { fichiersComp([...e.target.files]); e.target.value = ""; }; $("cecrire").onclick = () => ouvrirComp(null); $("cchercher").oninput = dessinerComps; $("cdossier").onclick = () => faireComp("ouvrir").catch(x => { $("cerreur").textContent = x.message; });
$("fgit").onsubmit = e => { e.preventDefault(); ajouterComp($("cgit").value).then(() => { if (!$("cerreur").textContent) $("cgit").value = ""; }); }; $("comps").addEventListener("drop", e => { e.preventDefault(); e.stopPropagation(); fichiersComp([...e.dataTransfer.files]); });

/* --- dicter (GS3) : le téléphone enregistre, le PC transcrit, le texte se relit avant de partir --- */
let prise = null; const parler = on => { $("parler").classList.toggle("ecoute", on); $("parler").ariaLabel = on ? "Finir la dictée" : "Dicter"; };
$("parler").onclick = async () => {
  if (prise) return prise.stop(); if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return etat("Ce navigateur ne sait pas enregistrer");
  let m; try { m = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true } }); } catch { return etat("Micro refusé sur cet appareil"); }
  if (surPc()) plusApi("oreille", { faire: "pause", duree: 60 }).catch(() => {});
  const L = []; prise = new MediaRecorder(m); const fin = setTimeout(() => prise?.stop(), 58000); prise.ondataavailable = e => L.push(e.data); prise.start(); parler(true); etat("Je t'écoute");
  prise.onstop = async () => {
    clearTimeout(fin); m.getTracks().forEach(t => t.stop()); prise = null; parler(false); etat("Je transcris"); $("parler").disabled = true;
    try {
      const x = new AudioContext(), a = await x.decodeAudioData(await new Blob(L).arrayBuffer()); x.close(); if (surPc()) plusApi("oreille", { faire: "reprendre" }).catch(() => {}); const d = { texte: await transcrireSon(a.getChannelData(0), a.sampleRate) };
      if (d.texte) { const t = $("texte"); t.value = (t.value.trimEnd() + " " + d.texte).trim(); taille(); t.focus(); etat("Relis, puis envoie"); } else etat("Je n'ai rien entendu");
    } catch (x) { etat(x.message || "Je n'ai pas pu lire ce son"); } $("parler").disabled = false;
  };
};

/* --- liste et état --- */
async function lister() {
  const q = $("chercher").value.trim(), r = await api(voieListe(q)).catch(() => null); if (r) espacesVus(r); if (!r || q !== $("chercher").value.trim() || $("liste").querySelector("input")) return; if (q && !r.liste.length) { $("liste").replaceChildren(H("p", { className: "second rien", textContent: "Aucune conversation n'en parle." })); return; }
  const rang = c => {
    const b = H("button", { type: "button", title: c.titre, onclick: () => ouvrir(c.id), ondblclick: e => { e.preventDefault(); nommerIci(l, c); } }, H("span", { textContent: c.titre }), c.occupe ? H("i", { className: "vit", role: "img", ariaLabel: "En cours" }) : null, c.extrait ? H("small", { className: "extrait", textContent: c.extrait }) : null);
    const l = H("div", { className: "conv" }, b, H("button", { type: "button", className: "rond trois", ariaLabel: "Que faire de « " + c.titre + " »", ariaHasPopup: "menu", onclick: e => menuConv(e.currentTarget, l, c) }, ic("trois"))); l.dataset.id = c.id; l.oncontextmenu = e => { e.preventDefault(); menuConv(l, l, c, e); }; return l;
  }, E = r.liste.filter(c => c.epingle && !q), Z = r.liste.filter(c => c.archivee && !q), P = r.liste.filter(c => c.projet && !c.epingle && !c.archivee && !q), A = r.liste.filter(c => q || !c.epingle && !c.projet && !c.archivee && !c.dossier), ouvertes = !!$("liste").querySelector("details.archivees:not(.dossier)[open]"), F = {}; if (!q) for (const c of r.liste) if (c.dossier && !c.archivee && !c.epingle && !c.projet) (F[c.dossier] ||= []).push(c); rangements = [...new Set(r.liste.map(c => c.dossier).filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr")); liste_ = r.liste;
  const dossier = n => { const s = H("summary", { title: "Clic droit pour renommer" }, ic("dossier"), H("span", { textContent: n }), H("small", { textContent: F[n].length })), d = H("details", { className: "archivees dossier", open: !plies.has(n), ontoggle: () => { d.open ? plies.delete(n) : plies.add(n); memo("plies", JSON.stringify([...plies])); } }, s, ...F[n].map(rang)); s.oncontextmenu = e => { e.preventDefault(); menuIci(s, [["crayon", "Renommer le dossier", () => demanderDossier("Renommer le dossier", n, v => api("/api/conversation", { id: F[n][0].id, faire: "dossier", nom: n, neuf: v }))], ["fermer", "Défaire le dossier", async () => { try { await api("/api/conversation", { id: F[n][0].id, faire: "dossier", nom: n, neuf: "" }); } catch (x) { etat(x.message); } lister(); }]], e); }; return d; };
  $("liste").replaceChildren(...E.length ? [H("h3", { textContent: "Épinglées" }), ...E.map(rang)] : [], ...P.length ? [H("h3", { textContent: "Projets" }), ...P.map(rang)] : [], ...Object.keys(F).length ? [H("h3", { textContent: "Dossiers" }), ...Object.keys(F).sort((a, b) => a.localeCompare(b, "fr")).map(dossier)] : [], ...(E.length || P.length || Object.keys(F).length) && A.length ? [H("h3", { textContent: "Conversations" })] : [], ...A.map(rang), ...Z.length ? [(() => { const d = H("details", { className: "archivees", open: ouvertes }, H("summary", { textContent: `Archivées (${Z.length})` }), ...Z.map(rang)); return d; })()] : []); marquer();
}
let rangements = [], liste_ = []; const plies = new Set((() => { try { return JSON.parse(memo("plies") || "[]"); } catch { return []; } })());
function demanderDossier(titre_, valeur, garder) {
  const n = H("input", { value: valeur, maxLength: 40, autocomplete: "off", ariaLabel: "Nom du dossier", placeholder: "Court métrage, Clients…" }), dit = H("p", { className: "erreur", role: "alert" }), va = async v => { dit.textContent = ""; try { await garder(v); b.close(); lister(); } catch (x) { dit.textContent = x.message; } }, autres = valeur ? [] : rangements;
  const b = H("dialog", { className: "neufprojet" }, H("div", { className: "ligne" }, H("h2", { textContent: titre_ }), H("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => b.close() }, ic("fermer"))), H("form", { className: "corps", onsubmit: e => { e.preventDefault(); if (n.value.trim()) va(n.value); } }, autres.length ? H("div", { className: "choix-dossier" }, ...autres.map(x => H("button", { type: "button", onclick: () => va(x) }, ic("dossier"), x))) : null, champ(autres.length ? "Ou un nouveau" : "Son nom", n), dit, H("div", { className: "b" }, H("button", { type: "button", textContent: "Annuler", onclick: () => b.close() }), H("button", { className: "fort", textContent: "Garder" }))));
  b.onclose = () => b.remove(); document.body.append(b); b.showModal(); n.focus();
}
function fusionner(c) {
  const L = liste_.filter(x => x.id !== c.id && !x.projet && !x.archivee && !x.occupe).slice(0, 60), dit = H("p", { className: "erreur", role: "alert" }); const b = H("dialog", { className: "neufprojet" }, H("div", { className: "ligne" }, H("h2", { textContent: "Fusionner avec" }), H("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => b.close() }, ic("fermer"))), H("div", { className: "corps" }, H("p", { className: "second", textContent: "Une nouvelle conversation reprend les deux, la plus ancienne d'abord. Celles d'origine vont dans les archives." }), dit, H("div", { className: "choix-dossier" }, ...L.map(x => H("button", { type: "button", textContent: x.titre, onclick: async () => { try { const r = await api("/api/conversation", { id: c.id, faire: "fusionner", avec: x.id }); b.close(); await ouvrir(r.id); lister(); } catch (y) { dit.textContent = y.message; } } })))));
  b.onclose = () => b.remove(); document.body.append(b); b.showModal();
}
/* Renommer sur place : Entrée garde, Échap laisse. */
function nommerIci(l, c) {
  const e = H("input", { value: c.titre, maxLength: 80, ariaLabel: "Nom de la conversation" }); let fait = false; const fin = async garder => { if (fait) return; fait = true; const n = e.value.trim(); e.remove(); l.classList.remove("nomme"); if (garder && n && n !== c.titre) try { await api("/api/conversation", { id: c.id, faire: "renommer", titre: n }); if (c.id === ici) titre = n; } catch (x) { etat(x.message); } lister(); };
  l.classList.add("nomme"); l.append(e); e.focus(); e.select(); e.onblur = () => fin(true); e.onkeydown = x => { x.stopPropagation(); if (x.key === "Enter") fin(true); else if (x.key === "Escape") fin(false); };
}
function menuConv(ancre, l, c, clic) {
  menuIci(ancre, [["crayon", "Renommer", () => nommerIci(l, c)], ["punaise", c.epingle ? "Ne plus épingler" : "Épingler en haut", async () => { try { await api("/api/conversation", { id: c.id, faire: "epingler", on: !c.epingle }); } catch (x) { etat(x.message); } lister(); }],
    ...c.projet ? [] : [["dossier", c.dossier ? "Changer de dossier" : "Mettre dans un dossier", () => demanderDossier("Ranger dans un dossier", "", v => api("/api/conversation", { id: c.id, faire: "classer", nom: v }))], ...c.dossier ? [["haut", "Sortir du dossier", async () => { try { await api("/api/conversation", { id: c.id, faire: "classer", nom: "" }); } catch (x) { etat(x.message); } lister(); }]] : [], ["plus", "Fusionner avec…", () => fusionner(c)]], ...espaces.length ? [["valise", "Changer d'espace", () => rangerEspace(c)]] : [],
    ["boite", c.archivee ? "Remettre dans la liste" : "Archiver", async () => { try { await api("/api/conversation", { id: c.id, faire: "archiver", on: !c.archivee }); } catch (x) { etat(x.message); } lister(); }], null,
    ["corbeille", "Effacer", async () => { if (!await sur(`Effacer « ${c.titre} » ? ` + (c.occupe ? "GUSTAVE y travaille en ce moment : il s'arrête, et ce qu'il préparait est perdu. " : "") + (c.projet ? "La conversation et sa feuille de route ne pourront pas être retrouvées. Le dossier du projet reste." : "La conversation ne pourra pas être retrouvée."))) return; try { await api("/api/conversation", { id: c.id, faire: "effacer" }); if (c.id === ici) { ici = null; neuve(); } } catch (x) { etat(x.message); } lister(); }, true]], clic);
}
function marquer() { for (const b of $("liste").querySelectorAll(".conv")) if (b.dataset.id === ici) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); }
async function pc() { try { const e = await api("/api/etat"); suivreVersion(e.version); attente(e); premierTuto(e); $("pc").textContent = RAPIDE ? "GUSTAVE" : e.pc; ouTravaille(e); $("ntravaux").textContent = e.travaux || ""; if (e.mode) { mode = { ...mode, ...(ici || mode.liste ? {} : { equipe: e.mode.equipe }), ...(ici ? {} : { locaux: (e.mode.locaux || []).map(x => ({ ...x, on: !mode.sans?.includes(x.id) })) }), claude: e.mode.claude, claude_modele: e.mode.claude_modele, revient: e.mode.revient, jauge: e.mode.jauge || [], reserve: e.mode.reserve || 80, ...(mode.defaut !== e.mode.defaut && !ici ? { avec: e.mode.defaut } : {}), defaut: e.mode.defaut }; dessinerMode(); } $("parler").hidden = !e.voix; document.body.classList.toggle("avec-oral", !!e.voix && !e.invite); oralVoix = !!e.oral; $("ouvrirecran").hidden = !e.ecran || e.ecran === "non"; commeInvite(e.invite); if (e.courrier) preparerCourrier(e.courrier).catch(() => {}); if ($("travaux").open) travaux(); if (!occupe) { const un = mode.equipe?.liste.find(x => x.on); etat(un && un.id !== "gustave" && un.id !== "hybride" ? (un.repos ? `${un.nom} revient ${un.repos.startsWith("le ") ? un.repos : "à " + un.repos}, la suite de ta liste répond` : `${un.nom} ${un.modele}`.trim() + ", avec ton abonnement") : e.pret ? "Prêt" + (e.modele ? ", modèle " + e.modele : "") : e.message); } } catch (x) { if (x.coupe) couper(); if (!occupe) etat(x.message && x.coupe ? "Le PC ne répond pas" : x.message); } }
/* Un invité (GD8) n'a que son projet : pas d'autre PC, pas de travaux, pas d'écran. */
let invite = null; function commeInvite(i) { const neuf = JSON.stringify(i || null) !== JSON.stringify(invite); invite = i || null; document.body.classList.toggle("invite", !!i); if (!i || !neuf) return; $("ouvrirreglages").textContent = "Quitter ce projet"; $("joindre").hidden = i.role !== "demander"; if ($("fil").querySelector(".vide")) neuve(); }
const fermerVolet = () => document.body.classList.remove("volet");
$("menu").onclick = () => { document.body.classList.add("volet"); lister(); $("fermer").focus(); }; $("fermer").onclick = $("voile").onclick = fermerVolet; addEventListener("keydown", e => { if (e.key === "Escape") fermerVolet(); });
$("nouvelle2").onclick = () => { neuve(); pc(); $("texte").focus(); };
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
$("ouvrirreglages").onclick = async () => { if (invite) return partir("Quitter ce projet ? Il faudra une nouvelle invitation pour revenir."); try { await reglages(); fermerVolet(); D.showModal(); } catch (x) { etat(x.message); } }; $("rfermer").onclick = () => D.close();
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
/* --- choix de l'ordinateur --- */
const garde = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch { return null; } };
async function choisirPc(id, muet) { if (id === pcId) return; pcId = id; lireEffort(); montres = ""; $("ntravaux").textContent = ""; if (!muet) { neuve(); lister(); pc(); } }
const ditPc = e => e.en_ligne ? [e.arret ? "Tout est arrêté" : e.occupe ? "Occupé" : e.pret ? "Libre" : e.message || "Pas prêt", e.file ? e.file + (e.file > 1 ? " travaux en attente" : " travail en attente") : "", e.accords ? "attend ton accord" : "", e.modele && "modèle " + e.modele, e.libre !== undefined && e.libre + " Go libres"].filter(Boolean).join(", ") : e.delie ? "À lier de nouveau dans ses réglages" : "Éteint ou hors ligne" + (e.vu ? ", vu " + new Date(e.vu * 1000).toLocaleString("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");
async function pcs(frais) {
  const r = await api("/api/pcs" + (frais ? "?frais=1" : "")), ligne = (nom, dit, on, clic, ...plus) => { const l = H("div", { className: "pc" }, H("button", { onclick: clic }, H("span", { textContent: nom }), H("small", { textContent: dit })), ...plus); if (on) l.setAttribute("aria-current", "true"); return l; }; conseil = r.conseil; noms = Object.fromEntries(r.liste.map(e => [e.id, e.nom]));
  const prendre = (id, a) => () => { auto = a; garde("pc", a ? "auto" : id); $("pcs").close(); choisirPc(id); };
  $("lpcs").replaceChildren(...r.liste.length > 1 ? [ligne("GUSTAVE choisit", "Pour chaque nouvelle conversation, le plus capable de ceux qui sont libres. En ce moment : " + noms[conseil], auto, prendre(conseil, true))] : [], ...r.liste.map(e => ligne(e.nom, ditPc(e), !auto && e.id === pcId, e.en_ligne ? prendre(e.id, false) : () => { $("pcdit").textContent = e.nom + " ne répond pas."; },
    e.reveil ? H("button", { textContent: "Réveiller", onclick: async v => { v.target.disabled = true; try { await api("/api/reveil", { pc: e.id }); $("pcdit").textContent = `Réveil envoyé à ${e.nom}. Il lui faut une à deux minutes, s'il est branché par câble et si sa carte mère l'autorise.`; } catch (x) { $("pcdit").textContent = x.message; } } }) : null)));
  $("pcdit").textContent = r.liste.length > 1 ? "" : "Pour en ajouter un : sur ce PC, Réglages, « Téléphone et accès à distance », « Lier un ordinateur ».";
}
$("qui").onclick = async () => { if (window.LOIN) return LOIN.choisir(); if (invite) return; $("pcdit").textContent = ""; try { await pcs(); $("pcs").showModal(); pcs(true).catch(() => {}); } catch (x) { etat(x.message); } };
for (const b of document.querySelectorAll("dialog .ferme")) b.onclick = () => b.closest("dialog").close();

/* --- file de travaux --- */
const ETATS = { attente: "En attente", encours: "En cours", pause: "En pause", coupe: "Coupé en route", fait: "Fait", rate: "N'a pas abouti", annule: "Annulé" };
async function travaux() {
  const r = await api("/api/travaux"), L = r.liste, vifs = L.filter(x => !["fait", "rate", "annule"].includes(x.etat)), ouverts = new Set([...$("ltravaux").querySelectorAll("details[open]")].map(d => d.dataset.id)), faits = L.filter(x => x.etat === "fait").length;
  $("tbilan").textContent = L.length ? `${faits} fait${faits > 1 ? "s" : ""}, ${vifs.length} à venir${r.pause ? ". La file est en pause" : ""}` : ""; $("tbouton").hidden = !vifs.length; $("tbouton").textContent = r.pause ? "Reprendre" : "Mettre en pause"; $("tbouton").dataset.o = r.pause ? "reprendre" : "pause"; $("tvider").hidden = vifs.length === L.length;
  const un = x => {
    const b = (t, o) => H("button", { textContent: t, onclick: () => ordre(o, x.id) }), a = x.avance || {}, B = x.bilan, h = t => new Date(t * 1000).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }), liste = (t, L, c = "") => L?.length ? [H("small", { textContent: t }), H("ul", { className: c }, ...L.map(y => H("li", { textContent: y })))] : [];
    const d = B && (B.texte || B.faits.length || B.rates.length) ? H("details", { open: ouverts.has(x.id) }, H("summary", { textContent: "Bilan" }), mise(B.texte || ""), ...liste("Fait", B.faits), ...liste("Raté ou refusé", B.rates, "rate"), ...liste("Fichiers", B.fichiers.map(f => f.split("/").pop()))) : null; if (d) d.dataset.id = x.id;
    return H("div", { className: "travail" }, H("div", {}, H("span", { textContent: x.texte.split("\n")[0] }), H("small", { textContent: [B?.question ? "A une question" : x.etat === "encours" && a.accord ? "Attend ton accord" : ETATS[x.etat], x.etat === "encours" && a.n ? `étape ${a.n} : ${a.dit}` : x.fin ? "à " + h(x.fin) : "", x.source].filter(Boolean).join(", ") })), d,
      H("div", { className: "b" }, x.cid ? H("button", { textContent: B?.question ? "Répondre" : "Voir", onclick: () => { $("travaux").close(); ouvrir(x.cid); } }) : null, ...{ attente: [b("Passer devant", "monter"), b("Annuler", "annuler")], encours: [b("Pause", "pause"), b("Annuler", "annuler")], pause: [b("Reprendre", "reprendre"), b("Annuler", "annuler")], coupe: [b("Reprendre", "reprendre"), b("Annuler", "annuler")], rate: [b("Refaire", "refaire")], annule: [b("Refaire", "refaire")] }[x.etat] || []));
  };
  $("ltravaux").replaceChildren(...vifs.map(un), ...L.filter(x => !vifs.includes(x)).reverse().map(un));
}
async function ordre(o, id = "") { $("tdit").textContent = ""; try { await api("/api/travaux", { ordre: o, travail: id }); } catch (x) { $("tdit").textContent = x.message; } travaux().catch(() => {}); }
async function montrerTravaux() { try { $("tdit").textContent = ""; await travaux(); fermerVolet(); if (!$("travaux").open) $("travaux").showModal(); } catch (x) { etat(x.message); } }
$("ouvrirtravaux").onclick = montrerTravaux; $("tbouton").onclick = () => ordre($("tbouton").dataset.o); $("tvider").onclick = () => ordre("vider");
$("ftravaux").onsubmit = async e => { e.preventDefault(); $("tdit").textContent = ""; try { await api("/api/travaux", { ajouter: $("ttexte").value.split("\n") }); $("ttexte").value = ""; await travaux(); } catch (x) { $("tdit").textContent = x.message; } };
setInterval(() => { if (!document.hidden && $("travaux").open) travaux().catch(() => {}); }, 3000);

/* --- voir l'écran et prendre la main (GD9) --- */
let vuOn = false, main = false, zoom = 1, vsuite = 0, gestes = [], part = false, avec = new Set(); const V = $("vue"), I = $("vimage"), ditVue = t => { $("vudit").textContent = t; }, sortieVue = () => $("vsortie").value || "";
async function ouvrirVue() {
  fermerVolet(); try { const r = await api("/api/ecrans"); $("vsortie").replaceChildren(...r.sorties.map((s, i) => H("option", { value: s, textContent: "Écran " + (i + 1) }))); $("vsortie").hidden = r.sorties.length < 2; $("vmain").hidden = r.mode !== "main"; } catch (x) { return etat(x.message); }
  $("vuetitre").textContent = $("pc").textContent; lienPhoto(); prendre(false); zoomer(1); I.removeAttribute("src"); ditVue("Connexion à l'écran"); V.showModal(); vuOn = true; regarder(++vsuite);
}
const lienPhoto = () => { $("vphoto").href = voie("/api/ecran?plein=1&s=" + encodeURIComponent(sortieVue())); };
/* Une image à la fois : le PC attend qu'elle change, la suivante n'est demandée qu'une fois celle-ci affichée. */
async function regarder(n) {
  let v = "", rate = 0; const l = Math.max(.3, Math.min(1, $("vcadre").clientWidth * devicePixelRatio / 1920));
  while (vuOn && n === vsuite) {
    if (document.hidden) { await new Promise(r => setTimeout(r, 500)); continue; }
    try {
      const r = await fetch(voie(`/api/ecran?s=${encodeURIComponent(sortieVue())}&e=${Math.min(1, l * zoom).toFixed(2)}&v=${v}`)); if (r.status === 423 || r.status === 401) { V.close(); return pc(); } if (r.status === 204) { rate = 0; continue; }
      if (!r.ok) throw Error((await r.json().catch(() => ({}))).erreur || "Le PC ne répond pas"); v = r.headers.get("X-Vue") || ""; const u = URL.createObjectURL(await r.blob()), a = I.src; if (n !== vsuite) return URL.revokeObjectURL(u); I.src = u; await I.decode().catch(() => {}); if (a) URL.revokeObjectURL(a); ditVue(""); rate = 0;
    } catch (x) { ditVue(x instanceof TypeError ? "Liaison coupée, nouvel essai" : x.message); if (!(x instanceof TypeError) && ++rate > 2) return; await new Promise(r => setTimeout(r, 2000)); }
  }
}
V.onclose = () => { vuOn = false; vsuite++; prendre(false); if (I.src) URL.revokeObjectURL(I.src); I.removeAttribute("src"); };
$("ouvrirecran").onclick = ouvrirVue; $("vsortie").onchange = () => { lienPhoto(); regarder(++vsuite); };
function zoomer(z) { zoom = z; $("vcadre").style.setProperty("--z", z); $("vzoom").textContent = z + "×"; } $("vzoom").onclick = () => { zoomer(zoom === 1 ? 2 : zoom === 2 ? 3 : 1); regarder(++vsuite); };
function prendre(on) { main = on; V.classList.toggle("main", on); $("vprendre").setAttribute("aria-pressed", on); $("vprendre").textContent = on ? "Rendre la main" : "Prendre la main"; $("voutils").hidden = !on; $("vaide").textContent = !on ? "Pour cliquer et écrire sur le PC." : matchMedia("(pointer:fine)").matches ? "Clique et tape directement dans l'image." : "Touche l'image pour cliquer, appuie longtemps pour le clic droit."; avec.clear(); touches(); if (on && matchMedia("(pointer:fine)").matches) $("vcadre").focus(); }
$("vprendre").onclick = () => prendre(!main);
/* Les gestes partent dans l'ordre, un envoi à la fois ; pendant ce temps, les déplacements se fondent en un seul. */
async function geste(...L) {
  for (const g of L) { if (g[0] === "m" && gestes.at(-1)?.[0] === "m") gestes.pop(); gestes.push(g); } if (part) return; part = true;
  try { while (gestes.length) await api("/api/main", { s: sortieVue(), g: gestes.splice(0, 100) }); } catch (x) { gestes = []; ditVue(x.message); } part = false; toucher();
}
const ou = e => { const r = I.getBoundingClientRect(), f = (a, b, t) => Math.max(0, Math.min(65535, Math.round((a - b) / t * 65535))); return ["m", f(e.clientX, r.left, r.width), f(e.clientY, r.top, r.height)]; };
let appui = null; const clic = (e, b) => geste(ou(e), ["b", b, 1], ["b", b, 0]);
I.onpointerdown = e => { if (!main) return; if (e.pointerType === "mouse") { e.preventDefault(); $("vcadre").focus(); I.setPointerCapture(e.pointerId); return geste(ou(e), ["b", [0, 2, 1][e.button] ?? 0, 1]); } appui = { x: e.clientX, y: e.clientY, t: setTimeout(() => { if (appui) { appui = null; navigator.vibrate?.(20); clic(e, 1); } }, 550) }; };
I.onpointermove = e => { if (!main) return; if (e.pointerType === "mouse") return geste(ou(e)); if (appui && Math.hypot(e.clientX - appui.x, e.clientY - appui.y) > 10) { clearTimeout(appui.t); appui = null; } };
I.onpointerup = e => { if (!main) return; if (e.pointerType === "mouse") return geste(ou(e), ["b", [0, 2, 1][e.button] ?? 0, 0]); if (appui) { clearTimeout(appui.t); appui = null; clic(e, 0); } }; I.onpointercancel = () => { if (appui) clearTimeout(appui.t); appui = null; }; I.oncontextmenu = e => { if (main) e.preventDefault(); };
let roule = 0; $("vcadre").addEventListener("wheel", e => { if (!main) return; e.preventDefault(); roule += e.deltaY / (e.deltaMode ? 3 : 100); const n = Math.trunc(roule); if (n) { roule -= n; geste(ou(e), ["r", n, 0]); } }, { passive: false });
const XKB = { Enter: "Return", Backspace: "BackSpace", Tab: "Tab", Escape: "Escape", Delete: "Delete", Insert: "Insert", ArrowLeft: "Left", ArrowRight: "Right", ArrowUp: "Up", ArrowDown: "Down", Home: "Home", End: "End", PageUp: "Prior", PageDown: "Next", " ": "space" };
$("vcadre").onkeydown = e => { if (!main || e.isComposing) return; const m = [e.ctrlKey && "ctrl", e.altKey && !e.getModifierState("AltGraph") && "alt", e.metaKey && "logo"].filter(Boolean), k = XKB[e.key] || (/^F\d+$/.test(e.key) ? e.key : ""); if (k) geste(["k", k, e.shiftKey ? [...m, "shift"] : m]); else if (e.key.length === 1) geste(m.length ? ["k", e.key.toLowerCase(), e.shiftKey ? [...m, "shift"] : m] : ["t", e.key]); else return; e.preventDefault(); e.stopPropagation(); };
V.addEventListener("cancel", e => { if (main) e.preventDefault(); });
$("vtaper").onsubmit = e => { e.preventDefault(); const t = $("vtexte").value; if (t) geste(["t", t]); $("vtexte").value = ""; };
function touches() {
  const m = (k, t) => { const b = H("button", { type: "button", textContent: t, onclick: () => { avec.has(k) ? avec.delete(k) : avec.add(k); touches(); } }); b.setAttribute("aria-pressed", avec.has(k)); return b; }, k = (x, t, n) => H("button", { type: "button", textContent: t, ariaLabel: n || t, onclick: () => { geste(["k", x, [...avec]]); if (avec.size) { avec.clear(); touches(); } } }), r = (n, t, l) => H("button", { type: "button", textContent: t, ariaLabel: l, onclick: () => geste(["r", n, 0]) });
  $("vtouches").replaceChildren(k("Return", "Entrée"), k("BackSpace", "Effacer"), k("Escape", "Échap"), k("Tab", "Tab"), r(-3, "Monter", "Faire défiler vers le haut"), r(3, "Descendre", "Faire défiler vers le bas"), m("ctrl", "Ctrl"), m("alt", "Alt"), m("shift", "Maj"), m("logo", "Super"), k("Left", "←", "Flèche gauche"), k("Up", "↑", "Flèche haut"), k("Down", "↓", "Flèche bas"), k("Right", "→", "Flèche droite"), k("Delete", "Suppr"), k("F4", "F4"));
}

/* --- liaison coupée : la demande passe par Google Drive (GD7) --- */
const rangement = (m, f) => new Promise((ok, non) => { const o = indexedDB.open("gustave", 1); o.onupgradeneeded = () => o.result.createObjectStore("c"); o.onerror = () => non(o.error); o.onsuccess = () => { const q = f(o.result.transaction("c", m).objectStore("c")); q.onsuccess = () => { o.result.close(); ok(q.result); }; q.onerror = () => non(q.error); }; });
const P256 = n => ({ name: n, namedCurve: "P-256" }), INFO = "GUSTAVE courrier 1", octets = t => new TextEncoder().encode(t); let pretCourrier = false;
/* La clé qui signe ne peut pas sortir de ce navigateur, même lue par cette page. */
async function preparerCourrier(c) {
  if (pretCourrier) return; pretCourrier = true; const v = await rangement("readonly", s => s.get("courrier")).catch(() => null);
  if (!(v && c.connu && v.cle === c.cle && v.app === c.app)) { const k = await crypto.subtle.generateKey(P256("ECDSA"), false, ["sign", "verify"]); await rangement("readwrite", s => s.put({ k, cle: c.cle, app: c.app, nom: $("pc").textContent }, "courrier")); await api("/api/courrier", { cle: b64(await crypto.subtle.exportKey("spki", k.publicKey)) }); }
  await navigator.serviceWorker?.register("/veilleur.js");
}
async function enveloppe(texte, code) {
  const S = crypto.subtle, c = await rangement("readonly", s => s.get("courrier")), e = await S.generateKey(P256("ECDH"), false, ["deriveBits"]), eph = await S.exportKey("raw", e.publicKey), z = await S.deriveBits({ name: "ECDH", public: await S.importKey("raw", un64(c.cle), P256("ECDH"), false, []) }, e.privateKey, 256);
  const k = await S.deriveKey({ name: "HKDF", hash: "SHA-256", salt: eph, info: octets(INFO) }, await S.importKey("raw", z, "HKDF", false, ["deriveKey"]), { name: "AES-GCM", length: 256 }, false, ["encrypt"]), iv = crypto.getRandomValues(new Uint8Array(12));
  const m = { v: 1, app: c.app, pc: c.cle, eph: b64(eph), iv: b64(iv), c: b64(await S.encrypt({ name: "AES-GCM", iv }, k, octets(JSON.stringify({ texte, code, t: Date.now() / 1000, n: b64(crypto.getRandomValues(new Uint8Array(16))) })))) };
  m.s = b64(await S.sign({ name: "ECDSA", hash: "SHA-256" }, c.k.privateKey, octets([INFO, m.app, m.pc, m.eph, m.iv, m.c].join("|")))); return JSON.stringify(m);
}
const secours = () => rangement("readonly", s => s.get("courrier")).catch(() => null);
async function couper() { if (window.LOIN) return LOIN.couper(); if (!$("tout").hidden && await secours() && !$("fbandeau")) { montres = ""; $("attente").replaceChildren(H("div", { className: "bandeau", id: "fbandeau" }, H("span", { textContent: "Liaison coupée." }), H("button", { textContent: "Passer par Drive", onclick: ouvrirSecours }))); } }
async function ouvrirSecours() { if (window.LOIN) return false; const c = await secours(); if (!c) return false; $("tout").hidden = $("verrou").hidden = $("porte").hidden = true; $("secours").hidden = false; $("srefus").textContent = ""; $("secdit").textContent = `${c.nom} ne répond pas en direct. Ta demande peut l'attendre dans ton Google Drive : elle est chiffrée, et il la relève chaque minute s'il est allumé.`; if ($("texte").value) $("stexte").value = $("texte").value; return true; }
let pretes = null; $("stexte").oninput = $("scode").oninput = () => { pretes = null; };
$("fsecours").onsubmit = async e => {
  e.preventDefault(); $("srefus").textContent = ""; try {
    pretes ||= new File([await enveloppe($("stexte").value.trim(), $("scode").value)], `gustave-demande-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-")}.txt`, { type: "text/plain" });
    if (navigator.canShare?.({ files: [pretes] })) await navigator.share({ files: [pretes] }); else { const u = URL.createObjectURL(pretes); H("a", { href: u, download: pretes.name }).click(); setTimeout(() => URL.revokeObjectURL(u), 6e4); }
    $("secdit").textContent = "Enregistre ce fichier dans ton Drive, à n'importe quel endroit. La réponse viendra dans le dossier GUSTAVE, puis Résultats."; $("stexte").value = $("scode").value = $("texte").value = ""; pretes = null;
  } catch (x) { $("srefus").textContent = x.name === "NotAllowedError" ? "Appuie encore une fois : la demande est prête." : x.name === "AbortError" ? "Pas enregistré. Appuie encore pour recommencer." : "Ce navigateur ne sait pas préparer la demande."; }
};
$("sretour").onclick = () => { $("secours").hidden = true; demarrer(); };

async function aller(h) { const l = lireLien(h); if (l.pc !== pcId && (l.pc || l.id)) await choisirPc(l.pc, true); lister(); if (l.id === "travaux") { neuve(); montrerTravaux(); } else if (l.id && l.id !== "accords") await ouvrir(l.id); else neuve(); pc(); }
navigator.serviceWorker?.addEventListener("message", e => { if (e.data?.lien && !$("tout").hidden) aller(e.data.lien.slice(1)); else pc(); });

async function demarrer() {
  const h = location.hash, g = garde("pc"); auto = g === "auto"; pcId = ""; const r = await api("/api/etat").catch(x => x); if (r instanceof Error && !r.message) return; if (r.coupe && await ouvrirSecours()) return;
  $("secours").hidden = true; $("tout").hidden = false; lireEffort(); if (/^[0-9a-f]{8}$/.test(g || "") && !lireLien(h).id) { pcId = g; if (await api("/api/etat").then(() => false, x => !!x.message)) { pcId = ""; etat("L'autre PC ne répond pas"); } } await aller(h);
}
/* --- la fenêtre rapide : une question, la réponse, et l'on revient à ce qu'on faisait. L'écran n'est lu que si la question en parle, ou si l'on appuie sur « Regarder ». --- */
let regardOn = null, vueN = -1;
function dessinerRegard(r) { $("regard").hidden = !r.ecran; $("voirdit").textContent = (regardOn ? "Regarde " : "Regarder ") + (r.titre ? "« " + r.titre + " »" : "l'écran"); $("voir").setAttribute("aria-pressed", String(!!regardOn)); $("voir").title = regardOn ? "Tes questions portent sur l'écran. Appuie pour arrêter." : "Poser la question sur ce qui est à l'écran"; }
let regardVu = {}; async function relireVue() { const r = await api("/api/rapide").catch(() => null); if (!r) return; regardVu = r; if (r.vue !== vueN) { const neuf = vueN !== r.vue && r.vue; if (vueN >= 0 && !occupe && r.vue) { neuve(); etat(""); } vueN = r.vue; regardOn = null; $("fil").querySelectorAll(".ecrit").forEach(x => x.remove()); $("texte").focus(); if (neuf && r.parle && !r.appel?.n && !document.hidden) ouvrirOral(); } dessinerRegard(r); dessinerEcrire(r); oralAppel(r); }
async function envoyerRapide(t) {
  occuper(true); try { const r = await api("/api/rapide", { faire: "demander", id: ici || "", texte: t, ecran: regardOn, oral: !!oral, coupe: oral?.coupee || undefined }); $("texte").value = ""; taille(); ici = r.id; suite = 0; $("engrand").hidden = false; suivre(); } catch (x) { occuper(false); etat(x.message || "GUSTAVE ne répond pas"); }
}
const cacher = () => { fermerOral("", true); return api_cacher(); }, api_cacher = () => api("/api/rapide", { faire: "fermer" }).catch(() => {});
if (RAPIDE) {
  document.title = "GUSTAVE rapide"; document.body.classList.add("rapide"); $("cacher").hidden = false; $("menu").hidden = $("lieu").hidden = $("joindre").hidden = true; $("texte").placeholder = "Une question ? « Résume cette page »"; $("qui").disabled = true;
  $("cacher").onclick = cacher; $("engrand").onclick = async () => { await api("/api/rapide", { faire: "grand", id: ici || "" }).catch(x => etat(x.message)); cacher(); };
  $("voir").onclick = () => { regardOn = !regardOn; dessinerRegard(regardVu); $("texte").focus(); };
  addEventListener("keydown", e => { if (e.key === "Escape") cacher(); }); addEventListener("focus", () => { relireVue(); $("texte").focus(); }); setInterval(() => { if (!document.hidden) relireVue(); }, 1500); relireVue();
}

/* --- chercher une compétence sur Internet, la contrôler, l'essayer, puis l'installer --- */
let vuee = null; const datefr = d => d ? d.split("-").reverse().join("/") : "date inconnue", poids = n => n < 1e6 ? Math.max(1, Math.round(n / 1000)) + " Ko" : (n / 1e6).toFixed(1).replace(".", ",") + " Mo";
const titreComp = n => { const t = n.replace(/-/g, " "); return t[0].toUpperCase() + t.slice(1); }, detailComp = x => [poids(x.octets), x.licence ? "licence " + x.licence : "sans licence indiquée", "mise à jour le " + datefr(x.date)].join(", ");
$("ftrouver").onsubmit = async e => { e.preventDefault(); const b = e.submitter; $("cerreur").textContent = ""; $("cdit").textContent = "Recherche sur GitHub"; $("ltrouvees").replaceChildren(); if (b) b.disabled = true;
  try { const { liste } = await faireComp("chercher", { besoin: $("tbesoin").value }); $("cdit").textContent = liste.length ? "Rien n'est installé tant que tu ne l'as pas dit." : "Rien de lisible trouvé. Essaie un autre mot, ou en anglais.";
    $("ltrouvees").replaceChildren(...liste.map(x => H("section", { className: "grande" }, H("div", {}, H("b", { textContent: titreComp(x.nom) }), H("p", { textContent: x.description.length > 200 ? x.description.slice(0, 200) + "…" : x.description }), H("p", { className: "second", textContent: detailComp(x) }), H("p", { textContent: x.avis })), H("button", { textContent: "Regarder", onclick: v => regarderComp(x, v.currentTarget) })))); }
  catch (x) { $("cdit").textContent = ""; $("cerreur").textContent = x.message; } if (b) b.disabled = false; };
async function regarderComp(c, b, zone = "cerreur") { const avant = b.textContent; b.disabled = true; b.textContent = "Contrôle en cours"; $(zone).textContent = "";
  try { const x = vuee = await faireComp("examiner", { c: c.id }); $("trtitre").textContent = titreComp(x.nom); $("trdit").textContent = x.description; $("talerte").textContent = x.alerte ? `Attention : ${x.alerte}. Installée, elle restera éteinte tant que tu ne l'auras pas relue.` : "";
    $("torigine").replaceChildren(H("a", { href: x.adresse, target: "_blank", rel: "noopener noreferrer", textContent: x.depot }), `, version ${x.version.slice(0, 7)}, ${detailComp(x)}. Elle restera à cette version.`);
    $("tdroits").replaceChildren(...[x.avis, ...x.droits].map(t => H("li", { textContent: t }))); $("trtexte").textContent = x.texte; $("tessai").textContent = $("terreur").textContent = $("tquestion").value = ""; $("trouvee").showModal(); }
  catch (x) { $(zone).textContent = x.message; } b.disabled = false; b.textContent = avant; }
$("fessai").onsubmit = async e => { e.preventDefault(); const b = e.submitter, i = vuee.id; $("terreur").textContent = ""; $("tessai").textContent = "Essai en cours. Sur un petit PC, compte une à deux minutes."; if (b) b.disabled = true;
  try { const r = await faireComp("essayer", { c: i, question: $("tquestion").value }); if (vuee.id === i) $("tessai").textContent = r.reponse; } catch (x) { $("tessai").textContent = ""; $("terreur").textContent = x.message; } if (b) b.disabled = false; };
$("tinstaller").onclick = async e => { const b = e.currentTarget; b.disabled = true; $("terreur").textContent = ""; try { const r = await faireComp("installer", { c: vuee.id }); $("trouvee").close(); $("ltrouvees").replaceChildren(); $("tbesoin").value = ""; $("cdit").textContent = `Installée : ${r.titre}` + (r.alerte ? ". Relis-la avant de l'allumer." : ""); await lireComps(); } catch (x) { $("terreur").textContent = x.message; } b.disabled = false; };
/* --- « mon GUSTAVE » : un modèle par métier, et le tout s'emporte. Seulement devant ce PC. --- */
let msuivi = 0, mvu = "", mquoi = null, mrecu = null; const melange = d => api("/api/melange", d), goDit = n => String(n).replace(".", ",") + " Go";
const mtente = (zone, f) => async e => { e?.preventDefault?.(); const b = e?.submitter || e?.currentTarget; if (b?.tagName === "BUTTON") b.disabled = true; $(zone).textContent = ""; try { await f(e); } catch (x) { $(zone).textContent = x.message; } if (b?.tagName === "BUTTON") b.disabled = false; };
const fichem = (titre, lignes, ...B) => H("section", { className: "grande" }, H("div", { className: "choix" }, H("div", {}, H("b", { textContent: titre }), ...lignes.filter(Boolean).map(t => typeof t === "string" ? H("p", { textContent: t }) : t)), H("div", { className: "paire" }, ...B.filter(Boolean))));
/* --- projets : CAVO, Suite XIII, OS XIII, GUSTAVE, et les dépôts de la personne --- */
const chantiers = d => melange({ faire: "chantiers", ...d }); let prsuivi = 0;
const prtente = f => mtente("prerreur", f);
function dessinerProjets(r) {
  $("projets").hidden = false; $("prpar").value = r.par;
  $("lprojets").replaceChildren(...r.projets.map(p => fichem(p.nom, [p.dit, `${p.depot}, branche «\u00a0${p.branche}\u00a0»`], p.perso && H("button", { textContent: "Retirer", ariaLabel: "Retirer " + p.nom, onclick: prtente(async () => { if (await sur(`Retirer ${p.nom} de la liste ?`, { detail: "Les fichiers restent sur ce PC et sur GitHub.", oui: "Retirer" })) dessinerProjets(await chantiers({ quoi: "retirer", valeur: p.id })); }) }), H("button", { textContent: p.la ? "Ouvrir" : "Récupérer", ariaLabel: (p.la ? "Ouvrir " : "Récupérer ") + p.nom, onclick: prtente(() => ouvrirProjet(p.id)) }))));
  const l = r.lien || {}; $("prgithub").replaceChildren(...r.compte ? [H("p", { className: "second", textContent: `GitHub : relié au compte ${r.compte}.` })] : l.etat === "attend" ? [H("p", { textContent: "Recopie ce code sur la page de GitHub :" }), H("p", { className: "codegh", textContent: l.code }), H("a", { href: l.url, target: "_blank", rel: "noreferrer", textContent: "Ouvrir la page de GitHub" })] : [H("p", { className: "second", textContent: l.etat === "ouvre" ? "GitHub se prépare" : l.etat === "rate" ? "La connexion n'a pas abouti. Recommence." : "Pour envoyer tes changements, relie ton compte GitHub." }), H("button", { textContent: "Relier GitHub", disabled: l.etat === "ouvre", onclick: prtente(async () => dessinerProjets(await chantiers({ quoi: "relier" }))) })]);
  clearTimeout(prsuivi); if ($("lieux").open && !r.compte && ["ouvre", "attend"].includes(l.etat)) prsuivi = setTimeout(() => chantiers().then(dessinerProjets, () => {}), 2000);
}
async function ouvrirProjet(id) {
  let o = (await chantiers({ quoi: "ouvrir", valeur: id })).ouverture; while (o.etat === "encours") { $("prdit").textContent = o.dit; await new Promise(f => setTimeout(f, 900)); o = (await chantiers({ quoi: "ouverture" })).ouverture; }
  $("prdit").textContent = ""; if (o.etat === "rate") throw Error(o.dit); if (ici && $("fil").childElementCount) neuve(); await poserLieu(o.dossier);
}
$("prpar").onchange = prtente(async () => dessinerProjets(await chantiers({ quoi: "par", valeur: $("prpar").value })));
$("fprojet").onsubmit = prtente(async () => { dessinerProjets(await chantiers({ quoi: "ajouter", valeur: $("pradresse").value, branche: $("prbranche").value })); $("fprojet").reset(); });

async function dessinerMelange(r) {
  r ||= await melange(); clearTimeout(msuivi); if ($("melange").open) msuivi = setTimeout(() => dessinerMelange().catch(() => {}), 2000);
  const vu = JSON.stringify(r); if (vu === mvu) return; mvu = vu;
  $("mpc").textContent = "Ce PC : " + r.pc + "."; $("menligne").textContent = r.en_ligne ? "Tu as choisi une IA en ligne pour le chat : ces choix ne servent que quand tu reviens au modèle local." : ""; if (document.activeElement !== $("mnom")) $("mnom").value = r.nom;
  $("lmetiers").replaceChildren(...r.metiers.map(m => fichem(m.nom, [m.choisi, m.etat ? H("p", { className: m.erreur ? "erreur" : "second", textContent: m.etat }) : ""], m.erreur && H("button", { textContent: "Réessayer", onclick: mtente("merreur", async () => dessinerMelange(await melange({ faire: "reessayer" }))) }), H("button", { textContent: "Changer", ariaLabel: "Changer le modèle : " + m.nom, onclick: () => ouvrirMetier(m) }))));
  $("lstyles").replaceChildren(...r.styles.map(s => H("button", { textContent: s.nom, onclick: mtente("merreur", async () => { const p = await melange({ faire: "proposer", valeur: s.id });
    $("mpropose").replaceChildren(H("section", { className: "grande" }, H("ul", {}, ...p.choix.map(c => H("li", { textContent: `${c.metier} : ${c.nom}` }))), H("p", { className: "second", textContent: p.go ? `${goDit(p.go)} à télécharger. Le modèle de base ne change pas.` : "Tout est déjà là. Le modèle de base ne change pas." }), H("button", { className: "fort", textContent: "Prendre ce mélange", onclick: mtente("merreur", async () => { const n = await melange({ faire: "appliquer", valeur: s.id }); $("mpropose").replaceChildren(); await dessinerMelange(n); }) }))); }) })));
  const c = r.copie; $("mcopiedit").textContent = !c ? "" : c.erreur ? c.erreur : c.fini ? "Copié dans " + c.fini : `Copie en cours, ${Math.floor(100 * c.fait / Math.max(1, c.total))} %`; $("mcopie").disabled = !!c && !c.fini && !c.erreur;
  $("ltrouves").replaceChildren(...r.trouves.map(t => fichem(t.nom, [t.modeles ? "Avec ses modèles" : "Sans ses modèles, à télécharger"], H("button", { textContent: "Regarder", onclick: mtente("merreur", () => recevoir({ fichier: t.fichier })) }))));
  $("lsurpc").replaceChildren(...r.sur_ce_pc.map(x => fichem(x.nom, [goDit(x.go) + (x.sert ? ", utilisé" : "")], !x.sert && H("button", { textContent: "Effacer", ariaLabel: "Effacer " + x.nom, onclick: mtente("merreur", async () => { if (await sur(`Effacer ${x.nom} (${goDit(x.go)}) de ce PC ? Il se retélécharge si tu le reprends.`)) await dessinerMelange(await melange({ faire: "effacer", valeur: x.id })); }) }))));
}
$("ouvrirmelange").onclick = async () => { fermerVolet(); $("merreur").textContent = ""; $("mpropose").replaceChildren(); mvu = ""; $("melange").showModal(); try { await dessinerMelange(); await dessinerPoints(); await dessinerPartout(); await dessinerVeille(); } catch (x) { $("merreur").textContent = x.message; } };
/* revenir en arrière */
async function dessinerPoints() { const { points } = await melange({ faire: "points" }); $("lpoints").replaceChildren(...points.length ? points.map(p => { const b = H("button", { textContent: "Annuler", ariaLabel: "Revenir avant : " + p.dit.join(", ") }); b.onclick = mtente("merreur", async () => { const { dit } = await melange({ faire: "apercu", valeur: p.id }); if (!dit.length) throw Error("GUSTAVE est déjà comme à ce moment-là."); if (!await sur("GUSTAVE redevient comme avant ce changement :\n\n" + dit.join("\n"))) return; await melange({ faire: "revenir", valeur: p.id }); mvu = ""; await dessinerMelange(); await dessinerPoints(); });
  return fichem(new Date(p.t * 1000).toLocaleString("fr", { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" }), p.dit.slice(0, 4), b); }) : [H("p", { className: "second", textContent: "Aucun changement pour l'instant." })]); }
/* banc d'essai */
let bsuivi = 0, bquestions = [], bn = 0, bliste = [], bcomp = null, bchoisi = false, bvu = "";
const BMETIERS = [["discuter", "Discuter"], ["code", "Programmer"], ["reflechir", "Réfléchir"], ["ecrire", "Écrire"], ["traduire", "Traduire"], ["dessiner", "Dessiner"]];
$("bmetier").replaceChildren(...BMETIERS.map(([v, t]) => new Option(t, v)));
const blister = mtente("berreur", async () => { const m = $("bmetier").value, a = $("ba").value, b = $("bb").value, r = await melange({ faire: "banc-liste", metier: m }); bliste = r.liste; if (bquestions !== r.questions && r.questions[0] !== bquestions[0]) { bquestions = r.questions; bn = 0; $("bq").value = bquestions[0]; }
  const L = () => bliste.map(x => new Option(x.nom + (x.la ? "" : `, ${goDit(x.go)} à télécharger`) + (x.avis ? ", lent ici" : ""), x.id)), ici = bliste.filter(x => x.la); $("ba").replaceChildren(...L()); $("bb").replaceChildren(...L()); $("ba").value = bliste.some(x => x.id === a) ? a : (ici[0] || bliste[0])?.id; $("bb").value = bliste.some(x => x.id === b) ? b : (ici[1] || bliste.find(x => x.id !== $("ba").value))?.id; bmanque(); });
function bmanque() { const M = [...new Set([$("ba").value, $("bb").value])].map(v => bliste.find(x => x.id === v)).filter(x => x && !x.la && $("bmetier").value !== "dessiner"); $("blancer").disabled = M.length > 0;
  $("bmanque").replaceChildren(...M.map(x => fichem(x.nom, [x.prend ? "Téléchargement en cours" : `Pas encore sur ce PC, ${goDit(x.go)}`], !x.prend && H("button", { type: "button", textContent: "Télécharger", onclick: mtente("berreur", async () => { await melange({ faire: "banc-prendre", valeur: x.id }); await blister(); }) })))); }
$("bmetier").onchange = blister; $("ba").onchange = $("bb").onchange = bmanque; $("bautre").onclick = () => { if (bquestions.length) $("bq").value = bquestions[bn = (bn + 1) % bquestions.length]; };
const bduree = s => s < 90 ? String(s).replace(".", ",") + " s" : Math.round(s / 60) + " min";
function dessinerBanc(r) {
  const fini = r.etape === "fini", cache = $("bcache").checked && !bchoisi, enc = r.etape === "encours"; $("fbanc").hidden = enc || r.essais.length > 0; const vu = JSON.stringify([r, cache]); if (vu === bvu) return; bvu = vu;
  $("bdit").textContent = r.question ? "Question : " + r.question : "";
  $("lbanc").replaceChildren(...r.essais.map((x, i) => H("section", { className: "grande" }, H("b", { textContent: cache ? "Réponse " + "AB"[i] : x.nom }), x.dit ? H("p", { className: "second", textContent: x.dit }) : "", x.erreur ? H("p", { className: "erreur", textContent: x.erreur }) : "", x.reponse ? H("pre", { textContent: x.reponse, tabIndex: 0 }) : "", x.image ? H("img", { src: "/api/melange?dessin=" + i + "&t=" + x.secondes, alt: "Dessin " + "AB"[i] }) : "",
      !cache && x.secondes ? H("p", { className: "second", textContent: [bduree(x.secondes), x.premier && "premier mot après " + bduree(x.premier), x.vitesse && String(x.vitesse).replace(".", ",") + " morceaux de mots par seconde", x.memoire && goDit(x.memoire) + " de mémoire"].filter(Boolean).join(", ") }) : "",
      fini && !x.erreur && cache ? H("button", { textContent: "Je préfère celle-ci", ariaLabel: "Je préfère la réponse " + "AB"[i], onclick: () => { bchoisi = true; dessinerBanc(r); } }) : "",
      fini && !x.erreur && !cache && !bcomp && x.modele !== "base" ? H("button", { textContent: "Le prendre pour ce métier", onclick: mtente("berreur", async () => { await melange({ faire: "choisir", metier: r.metier, valeur: x.modele }); $("berreur").textContent = ""; $("bdit").textContent = x.nom + " est maintenant ton modèle pour ce métier. Ça s'annule dans « Revenir en arrière »."; }) }) : "")),
    ...enc ? [H("button", { textContent: "Arrêter", onclick: mtente("berreur", () => melange({ faire: "banc-arreter" })) })] : r.essais.length ? [H("button", { textContent: bcomp ? "Fermer" : "Une autre comparaison", onclick: () => { if (bcomp) return $("banc").close(); bvu = ""; dessinerBanc({ etape: "", essais: [], question: "" }); blister(); } })] : []); }
async function suivreBanc() { clearTimeout(bsuivi); if (!$("banc").open) return; try { const r = await melange({ faire: "banc" }); if (r.etape === "encours" || !$("fbanc").hidden && bliste.some(x => x.prend)) { if (r.etape === "encours") dessinerBanc(r); else { const t = r.telecharge; await blister(); if (t && t.total > 1) $("bdit").textContent = `Téléchargement, ${Math.floor(100 * t.fait / t.total)} %`; } bsuivi = setTimeout(suivreBanc, r.etape === "encours" ? 700 : 3000); } else if (r.essais.length && $("fbanc").hidden) dessinerBanc(r); else bsuivi = setTimeout(suivreBanc, 3000); } catch (x) { $("berreur").textContent = x.message; } }
const blancer = async d => { bchoisi = false; bvu = ""; dessinerBanc(await melange({ faire: "banc-lancer", ...d })); suivreBanc(); };
async function ouvrirBanc(metier, b) { bcomp = null; bvu = ""; $("berreur").textContent = ""; $("btitre").textContent = "Comparer deux modèles"; $("banc").showModal(); const r = await melange({ faire: "banc" }); dessinerBanc(r.etape === "encours" ? r : { etape: "", essais: [], question: "" }); if (typeof metier === "string") $("bmetier").value = metier; await blister(); if (b && bliste.some(x => x.id === b)) { $("bb").value = b; bmanque(); } suivreBanc(); }
$("ouvrirbanc").onclick = () => ouvrirBanc();
$("fbanc").onsubmit = mtente("berreur", () => blancer({ metier: $("bmetier").value, question: $("bq").value, a: { modele: $("ba").value }, b: { modele: $("bb").value } }));
$("tcomparer").onclick = mtente("terreur", async () => { const q = $("tquestion").value.trim(); if (!q) { $("tquestion").focus(); throw Error("Écris d'abord une question."); } bcomp = vuee.id; await melange({ faire: "banc-lancer", metier: "discuter", question: q, a: { modele: "base" }, b: { modele: "base", competence: vuee.id } }).then(r => { bchoisi = false; bvu = ""; $("berreur").textContent = ""; $("btitre").textContent = "Avec et sans la compétence"; $("banc").showModal(); dessinerBanc(r); suivreBanc(); }); });
/* --- la veille : ce qui existe de mieux, à comparer ou à relire (GA12) --- */
const faireVeille = d => melange({ faire: "veille", ...d }), vetente = f => mtente("veerreur", f);
const relireVeille = x => { const b = H("button", { textContent: "Relire", ariaLabel: "Relire " + x.titre }); b.onclick = vetente(async () => regarderComp(await faireVeille({ quoi: "relire", id: x.id }), b, "veerreur")); return b; };
async function dessinerVeille(r) { r ||= await faireVeille(); $("veactive").checked = r.active; $("vedit").textContent = !r.t || r.t > Date.now() / 1000 - 60 && !r.liste.length ? (r.t ? "Rien de mieux pour ce PC en ce moment." : "") : r.liste.length ? "" : `Rien de mieux pour ce PC. Regardé le ${poheure(r.t)}.`;
  $("lveille").replaceChildren(...r.liste.map(x => fichem(x.titre, [x.dit, H("p", { className: "second", textContent: [x.depot, x.go && goDit(x.go)].filter(Boolean).join(", ") })],
    x.genre === "modele" ? H("button", { textContent: "Comparer", ariaLabel: "Comparer " + x.titre + " à mon modèle", onclick: vetente(async () => { const c = await faireVeille({ quoi: "comparer", id: x.id }); await ouvrirBanc(c.metier, c.id); }) }) : relireVeille(x),
    H("button", { className: "discret", textContent: "Ne plus en parler", ariaLabel: "Ne plus parler de " + x.titre, onclick: vetente(async () => dessinerVeille(await faireVeille({ quoi: "taire", id: x.id }))) })))); }
$("veactive").onchange = vetente(async () => dessinerVeille(await faireVeille({ quoi: "regler", valeur: $("veactive").checked })));
$("vemaintenant").onclick = vetente(async () => { $("vedit").textContent = "Je regarde, compte une minute"; try { await dessinerVeille(await faireVeille({ quoi: "maintenant" })); } catch (x) { $("vedit").textContent = ""; throw x; } });
$("trouvee").addEventListener("close", () => { if ($("melange").open) dessinerVeille().catch(() => {}); });
/* --- le même GUSTAVE sur tous les PC (GA11) --- */
const partout = d => melange({ faire: "partout", ...d }), poheure = t => { const d = new Date(t * 1000), h = d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }); return d.toDateString() === new Date().toDateString() ? h : d.toLocaleDateString("fr-FR", { day: "numeric", month: "long" }) + " à " + h; };
const potente = d => mtente("poerreur", async e => { const c = e?.currentTarget; $("podit").textContent = "Mise à jour en cours"; try { await dessinerPartout(await partout(typeof d === "function" ? d(c) : d)); } catch (x) { await dessinerPartout(); throw x; } });
async function dessinerPartout(r) { r ||= await partout(); $("poactif").checked = r.actif; $("pocorps").hidden = !r.actif; for (const q of ["competences", "memoire", "modeles", "reglages"]) $("po" + q).checked = r[q];
  $("pomemoire").disabled = r.memoire_coupee; $("podemande").hidden = !r.disparues; $("podisparues").textContent = r.disparues ? `${r.disparues} compétences ne sont plus sur ce PC. Rien n'a été retiré des autres.` : "";
  const suivi = e => e.erreur ? H("p", { className: e.erreur.startsWith("Éteint") ? "second" : "erreur", textContent: e.erreur }) : e.t ? H("p", { className: "second", textContent: "Vu à " + poheure(e.t) }) : "";
  $("popcs").replaceChildren(...r.pcs.length ? r.pcs.map(p => { const c = H("input", { type: "checkbox", checked: p.coche }); c.onchange = potente(c => ({ quoi: "pc", id: p.id, valeur: c.checked })); return H("div", {}, H("label", { className: "coche" }, c, " " + p.nom), p.coche ? suivi(p.etat) : ""); }) : [H("p", { className: "second", textContent: "Aucun PC relié. Va dans « PC de la maison » pour en relier un." })], r.pcs.length ? H("p", { className: "second", textContent: "À cocher sur les deux PC." }) : "");
  const choix = [...r.dossiers, ...r.dossier && !r.dossiers.some(d => d.chemin === r.dossier) ? [{ nom: "Dossier choisi", chemin: r.dossier }] : []], pris = d => d.chemin === "drive" ? r.drive : d.chemin === r.dossier;
  $("podossiers").replaceChildren(...choix.map(d => fichem(d.nom, [d.chemin === "drive" ? "" : d.chemin, pris(d) ? suivi(d.chemin === "drive" ? r.etat_drive : r.etat_dossier) : ""], H("button", { textContent: pris(d) ? "Ne plus utiliser" : "Utiliser", ariaLabel: (pris(d) ? "Ne plus utiliser " : "Utiliser ") + d.nom, onclick: potente({ quoi: "dossier", valeur: pris(d) ? "" : d.chemin }) }))));
  $("poecarts").replaceChildren(...r.ecarts.map(t => H("li", { textContent: t }))); $("podit").textContent = r.recu ? `Dernière réception : ${r.recu.n} changement${r.recu.n > 1 ? "s" : ""} de ${r.recu.nom}, ${poheure(r.recu.t)}.` : ""; }
for (const q of ["actif", "competences", "memoire", "modeles"]) $("po" + q).onchange = potente(c => ({ quoi: q, valeur: c.checked }));
$("pomaintenant").onclick = potente({ quoi: "maintenant" }); $("poremettre").onclick = potente({ quoi: "disparues", valeur: "remettre" });
$("poretirer").onclick = async e => { if (await sur("Retirer ces compétences de tous tes PC ? Elles restent dans « Revenir en arrière ».")) potente({ quoi: "disparues", valeur: "retirer" })(e); };
$("podossier").onsubmit = potente(() => ({ quoi: "dossier", valeur: $("pochemin").value }));
$("mnom").onchange = mtente("merreur", async () => dessinerMelange(await melange({ faire: "nommer", valeur: $("mnom").value })));
async function ouvrirMetier(m) { mquoi = m; $("metitre").textContent = m.nom; $("medit").textContent = m.dit; $("meerreur").textContent = $("hfdit").textContent = $("hfq").value = ""; $("lhf").replaceChildren(); $("meplus").hidden = m.id === "dessiner"; $("meadresse").hidden = m.id === "discuter"; $("lmodeles").replaceChildren(H("p", { textContent: "Lecture de la liste" })); if (!$("metier").open) $("metier").showModal(); await listerModeles(); }
const listerModeles = mtente("meerreur", async () => { const { liste } = await melange({ faire: "liste", metier: mquoi.id }), prendre = v => mtente("meerreur", async () => { await dessinerMelange(await melange({ faire: "choisir", metier: mquoi.id, valeur: v })); $("metier").close(); });
  const rien = ["discuter", "dessiner", "filmer"].includes(mquoi.id) ? { id: "auto", nom: "Automatique", dit: "GUSTAVE choisit selon ce PC.", avis: "" } : { id: "", nom: "Le modèle de base", dit: mquoi.id === "voir" ? "Il ne voit pas les images." : "Pas de spécialiste pour ce métier.", avis: "" };
  $("lmodeles").replaceChildren(...[rien, ...liste].map(x => { const trop = x.avis?.startsWith("Trop"), ici = x.id === mquoi.choix; return fichem(x.nom, [x.conseille && H("p", { className: "conseil", textContent: "Conseillé pour ce PC" }), x.dit, H("p", { className: "second", textContent: [x.auteur, x.go && goDit(x.go), x.la && "déjà sur ce PC", x.licence && "licence " + x.licence].filter(Boolean).join(", ") }), x.avis && H("p", { className: "second", textContent: x.avis })],
    x.genre === "adresse" && H("button", { textContent: "Retirer", onclick: mtente("meerreur", async () => { if (!await sur(`Retirer ${x.nom} ?`, { detail: "Son adresse et sa clé s'effacent de ce PC.", oui: "Retirer" })) return; await melange({ faire: "oublier", valeur: x.id.slice(8) }); await listerModeles(); }) }), ici ? H("span", { className: "second", textContent: "Choisi" }) : H("button", { textContent: "Choisir", ariaLabel: "Choisir " + x.nom, disabled: trop, onclick: prendre(x.id) })); })); });
$("fhf").onsubmit = mtente("meerreur", async () => { $("hfdit").textContent = "Recherche"; $("lhf").replaceChildren(); let liste; try { ({ liste } = await melange({ faire: "chercher", valeur: $("hfq").value })); } finally { $("hfdit").textContent = ""; } $("hfdit").textContent = liste.length ? "" : "Aucun modèle utilisable trouvé.";
  $("lhf").replaceChildren(...liste.map(x => { const b = H("button", { textContent: "Regarder" }), s = fichem(x.depot, [[x.telechargements && x.telechargements.toLocaleString("fr") + " téléchargements", x.licence && "licence " + x.licence].filter(Boolean).join(", ")], b);
    b.onclick = mtente("meerreur", async () => { const f = await melange({ faire: "regarder", valeur: x.depot }), trop = f.avis.startsWith("Trop"); s.replaceWith(fichem(f.nom, [f.dit, H("p", { className: "second", textContent: [f.auteur, goDit(f.go), f.licence ? "licence " + f.licence : "sans licence indiquée", f.vision && "voit les images"].filter(Boolean).join(", ") }), f.avis], H("button", { className: "fort", textContent: "Choisir", disabled: trop || mquoi.id === "voir" && !f.vision, onclick: mtente("meerreur", async () => { const { id } = await melange({ faire: "ajouter", valeur: x.depot }); await dessinerMelange(await melange({ faire: "choisir", metier: mquoi.id, valeur: id })); $("metier").close(); }) }))); }); return s; })); });
$("fadresse").onsubmit = mtente("meerreur", async () => { const { id } = await melange({ faire: "adresse", nom: $("anom").value, url: $("aurl").value, modele: $("amodele").value.trim(), cle: $("acle").value }); await dessinerMelange(await melange({ faire: "choisir", metier: mquoi.id, valeur: id })); $("fadresse").reset(); $("metier").close(); });
$("mfichier").onclick = mtente("merreur", async () => { const r = await melange({ faire: "exporter", competences: $("mcomps").checked }), u = URL.createObjectURL(new Blob([JSON.stringify(r.contenu, null, 1)], { type: "application/json" })); H("a", { href: u, download: r.nom + ".gustave" }).click(); setTimeout(() => URL.revokeObjectURL(u), 9000); });
$("mcopie").onclick = mtente("merreur", async () => dessinerMelange(await melange({ faire: "emporter", competences: $("mcomps").checked })));
$("mouvrir").onclick = () => $("mrecu").click(); $("mrecu").onchange = async e => { const f = e.target.files[0]; e.target.value = ""; $("merreur").textContent = ""; if (!f) return; try { let c; try { c = JSON.parse(await f.text()); } catch { throw Error("Ce fichier n'est pas un mélange de GUSTAVE."); } await recevoir({ contenu: c }); } catch (x) { $("merreur").textContent = x.message; } };
async function recevoir(d) { const r = await melange({ faire: "examiner", ...d }); mrecu = d; $("mrtitre").textContent = r.nom; $("mrdit").replaceChildren(...r.dit.map(t => H("li", { textContent: t }))); $("rgo").textContent = r.go ? (r.modeles ? `${goDit(r.go)} de modèles, pris dans le dossier s'ils y sont, téléchargés sinon.` : `${goDit(r.go)} à télécharger.`) : "Tout est déjà sur ce PC."; $("rerreur").textContent = ""; $("recu").showModal(); }
$("rinstaller").onclick = mtente("rerreur", async () => { await melange({ faire: "importer", ...mrecu, competences: $("rcomps").checked }); $("recu").close(); mvu = ""; await dessinerMelange(); });
/* --- PC de la maison : emprunter le modèle d'un PC plus puissant, ou prêter celui-ci. Seulement devant ce PC. --- */
const voisin = d => api("/api/voisins", d), vdire = t => $("verreur").textContent = t || "";
const vfaire = f => async e => { const b = e?.currentTarget; if (b) b.disabled = true; vdire(); try { await f(); } catch (x) { vdire(x.message); } if (b) b.disabled = false; };
async function dessinerVoisins(frais) {
  const r = await api("/api/voisins" + (frais ? "?frais" : "")), pc = (nom, dit, texte, f) => H("section", { className: "grande" }, H("div", { className: "choix" }, H("div", {}, H("b", { textContent: nom }), H("p", { textContent: dit })), H("button", { textContent: texte, onclick: vfaire(f) })));
  $("lvoisins").replaceChildren(...r.pcs.filter(x => x.par === "maison").map(x => pc(x.nom, x.refuse ? "Il ne reconnaît plus ce PC. Retire-le, puis relie-le de nouveau." : !x.allume ? "Éteint, ou GUSTAVE n'y tourne pas" : !x.prete ? "Il ne prête pas son modèle" : !x.pret ? "Son modèle se prépare" : x.arret ? "Tout est arrêté là-bas" : x.occupe ? "Occupé" : r.choisi === x.id ? `Utilisé en ce moment, modèle ${x.modele}` : `Libre, modèle ${x.modele}`, "Retirer", async () => { if (!await sur(`Retirer ${x.nom} ?`, { detail: "Pour t'en resservir, il faudra un nouveau code.", oui: "Retirer" })) return; await voisin({ faire: "retirer", id: x.id }); await dessinerVoisins(); })));
  $("lemprunteurs").replaceChildren(...r.voisins.map(x => pc(x.nom, "Peut emprunter le modèle de ce PC", "Retirer", async () => { if (!await sur(`Retirer ${x.nom} ?`, { detail: "Il ne pourra plus emprunter le modèle de ce PC. S'il s'en sert en ce moment, sa réponse s'arrête.", oui: "Retirer" })) return; await voisin({ faire: "congedier", id: x.id }); await dessinerVoisins(); })));
  $("vemprunter").checked = r.emprunter; $("vpreter").checked = r.preter; $("vpossible").textContent = r.possible ? "Un autre PC peut utiliser le modèle de celui-ci. Il n'a accès à aucun fichier." : "Le modèle de ce PC est trop petit pour aider un autre PC."; $("vmontrer").hidden = $("vpreter").parentElement.hidden = !r.possible;
}
const vlister = vfaire(async () => { $("vpc").replaceChildren(new Option("Recherche en cours", "")); const { trouves } = await voisin({ faire: "chercher" }); $("vpc").replaceChildren(...trouves.map(x => new Option(x.nom, x.adresse + " " + x.port)), ...trouves.length ? [] : [new Option("Aucun PC trouvé. Le code est-il affiché ?", "")]); });
$("ouvrirvoisins").onclick = async () => { fermerVolet(); vdire(); $("fvoisin").hidden = true; $("vajouter").hidden = false; $("vaffiche").textContent = ""; $("voisins").showModal(); try { await dessinerVoisins(); await dessinerVoisins(true); } catch (x) { vdire(x.message); } };
$("vajouter").onclick = () => { $("fvoisin").hidden = false; $("vajouter").hidden = true; $("voicode").focus(); vlister(); };
$("vannuler").onclick = () => { $("fvoisin").hidden = true; $("vajouter").hidden = false; vdire(); };
$("vchercher").onclick = vlister;
$("fvoisin").onsubmit = async e => { e.preventDefault(); const [a, p] = $("vpc").value.split(" "), main = $("vadresse").value.trim(), b = e.submitter; if (!main && !a) return vdire("Choisis un ordinateur, ou écris son adresse."); vdire(); if (b) b.disabled = true;
  try { await voisin({ faire: "relier", adresse: main || a, port: main ? 0 : Number(p), code: $("voicode").value }); $("fvoisin").reset(); $("fvoisin").hidden = true; $("vajouter").hidden = false; await dessinerVoisins(); } catch (x) { vdire(x.message); } if (b) b.disabled = false; };
$("vmontrer").onclick = vfaire(async () => { const { code } = await voisin({ faire: "code" }); $("vaffiche").replaceChildren(H("b", { className: "vcode", textContent: code }), " À recopier sur l'autre PC. Il sert une fois, pendant dix minutes. Si Windows demande d'autoriser GUSTAVE ou Python sur les réseaux privés, accepte."); });
for (const quoi of ["emprunter", "preter"]) $("v" + quoi).onchange = async e => { try { await voisin({ faire: "regler", quoi, valeur: e.target.checked }); await dessinerVoisins(); } catch (x) { vdire(x.message); e.target.checked = !e.target.checked; } };
/* --- grandes IA : Claude et Gemini, avec l'abonnement de la personne. Seulement devant ce PC. --- */
let gsuivi = 0; const grande = d => api("/api/grandes", d);
async function dessinerGrandes(r) {
  r ||= await api("/api/grandes"); $("lgrandes").replaceChildren(...r.ia.map(x => {
    const c = x.connexion, faire = (f, t, fort) => H("button", { className: fort ? "fort" : "", textContent: t, onclick: async e => { e.target.disabled = true; $("gerreur").textContent = ""; try { await dessinerGrandes(await grande({ faire: f, ia: x.ia })); } catch (y) { $("gerreur").textContent = y.message; e.target.disabled = false; } } });
    const B = [], dit = x.installation ? `Installation de ${x.programme}. Une à trois minutes.` : x.erreur ? x.erreur : c && c.etat !== "fini" ? { ouvre: "La page officielle s'ouvre dans ton navigateur", attend: "Termine la connexion dans ton navigateur", verifie: "Vérification", rate: c.dit }[c.etat] : !x.installe ? `Il faut d'abord ${x.programme}, le programme officiel. Il s'installe tout seul.` : !x.connecte ? (x.dit && x.dit !== "Pas encore connecté" ? x.dit : "Pas encore connecté") : x.dit + (x.repos ? `. Limite atteinte, de retour ${x.repos}` : "");
    if (x.installation) ; else if (!x.installe) B.push(faire("installer", x.erreur ? "Réessayer" : "Installer")); else if (c && ["ouvre", "attend", "verifie"].includes(c.etat)) B.push(faire("annuler", "Annuler")); else if (!x.connecte) B.push(faire("connecter", c?.etat === "rate" ? "Recommencer" : "Se connecter", true)); else if (x.relie) B.push(faire("retirer", "Ne plus utiliser")); else B.push(faire("relier", "Utiliser", true));
        const vieux = $("gcode-" + x.ia), plus = c?.etat === "attend" ? H("form", { className: "gcode", onsubmit: async e => { e.preventDefault(); $("gerreur").textContent = ""; try { await dessinerGrandes(await grande({ faire: "code", ia: x.ia, valeur: $("gcode-" + x.ia).value })); } catch (y) { $("gerreur").textContent = y.message; } } },
      H("a", { href: c.url, target: "_blank", rel: "noopener noreferrer", textContent: "La page ne s'est pas ouverte ?" }), ...c.montre ? [H("p", { className: "second", textContent: "Vérifie que la page montre ce code, ou recopie-le là-bas :" }), H("p", { className: "codegh", textContent: c.montre })] : [], ...c.code ? [H("label", { htmlFor: "gcode-" + x.ia, textContent: "Si la page affiche un code, ou reste blanche, colle ici ce code ou son adresse" }), H("div", { className: "paire" }, H("input", { id: "gcode-" + x.ia, autocomplete: "off", spellcheck: false, value: vieux?.value || "", required: true }), H("button", { textContent: "Valider" }))] : []) : null;
    return H("section", { className: "grande" }, H("div", { className: "choix" }, H("div", {}, H("b", { textContent: x.nom }), H("p", { textContent: dit })), H("div", { className: "paire" }, ...B)), x.relie && x.connecte ? H("label", { className: "glimite" }, `Par jour, au plus${x.jour ? ` (${x.jour} aujourd'hui)` : ""}`, (() => { const s = H("select", { onchange: async () => { try { await dessinerGrandes(await grande({ faire: "regler", ia: x.ia, quoi: x.ia, valeur: Number(s.value) })); } catch (y) { $("gerreur").textContent = y.message; } } }, ...[...new Set([0, 10, 20, 40, 80, 150, 300, x.limite])].sort((a, b) => a - b).map(n => H("option", { value: n, textContent: n ? n + " questions" : "Aucune limite" }))); s.value = x.limite; return s; })()) : null, plus);
  }));
  $("greglages").hidden = !r.ia.some(x => x.relie && x.connecte); $("gplafond").value = r.plafond; $("gmodele").replaceChildren(...Object.entries(r.modeles).map(([k, [n, d]]) => H("option", { value: k, textContent: `${n}. ${d}` }))); $("gmodele").value = r.modele; $("greserve").value = r.reserve; $("gjauge").replaceChildren(...jauges(r.jauge, r.reserve)); $("gcompte").textContent = r.aujourdhui ? `Aujourd'hui : ${r.aujourdhui} question${r.aujourdhui > 1 ? "s" : ""}` : "";
  clearTimeout(gsuivi); if ($("grandes").open && r.ia.some(x => x.installation || ["ouvre", "attend", "verifie"].includes(x.connexion?.etat))) gsuivi = setTimeout(() => document.activeElement?.id?.startsWith("gcode-") ? suivreGrandes() : dessinerGrandes().catch(() => {}), 1500);
}
/* Pendant que la personne colle son code, on ne redessine rien sous ses doigts, sauf quand c'est fini. */
async function suivreGrandes() { const r = await api("/api/grandes").catch(() => null); if (r && r.ia.some(x => x.connexion?.etat === "attend")) gsuivi = setTimeout(suivreGrandes, 1500); else if (r) dessinerGrandes(r); }
$("ouvrirgrandes").onclick = async () => { $("gerreur").textContent = ""; fermerVolet(); $("grandes").showModal(); $("lgrandes").replaceChildren(H("p", { textContent: "Vérification des comptes" })); try { await dessinerGrandes(); } catch (x) { $("gerreur").textContent = x.message; } };
for (const [i, quoi, f] of [["gplafond", "plafond", Number], ["gmodele", "modele", v => v], ["greserve", "reserve", Number]]) $(i).onchange = async e => { try { await grande({ faire: "regler", quoi, valeur: f(e.target.value) }); } catch (x) { $("gerreur").textContent = x.message; } };
if (!window.LOIN && !RAPIDE && location.hostname === "127.0.0.1") api("/api/rapide").then(r => { local = true; $("tcomparer").hidden = $("neufprojet").hidden = false; $("ouvrircomp").hidden = $("ouvrirreglages").hidden = true; $("ouvrirhub").hidden = false; dessinerRaccourci(r.raccourci); const h = depart.match(/^#(melange|reglages(?:\.([a-z0-9]+))?)$/); ici_(); if (h) ouvrirHub(h[1] === "melange" ? "melange" : h[2]); }, () => {});
if (RAPIDE && surPc()) ici_();
function dessinerRaccourci(r) { $("raccourci").hidden = !r; if (!r) return; $("rchoix").replaceChildren(...Object.entries(r.choix).map(([k, n]) => H("option", { value: k, textContent: n }))); $("rchoix").value = r.choisi; $("rpris").textContent = r.libre ? "" : "Un autre programme emploie déjà ce raccourci. Choisis-en un autre."; }
$("rchoix").onchange = async e => { try { dessinerRaccourci((await api("/api/rapide", { faire: "raccourci", valeur: e.target.value })).raccourci); } catch (x) { $("rpris").textContent = x.message; } };

$("fap").onsubmit = async e => {
  e.preventDefault(); $("aperreur").textContent = ""; try { const r = await conversation0("/api/apprendre", { faire: "garder", ...Object.fromEntries(["titre", "quand", "mots", "texte"].map(k => [k, $("ap" + k).value])) });
    $("fap").hidden = true; $("apdit").textContent = `C'est retenu : « ${r.titre} ». GUSTAVE s'en servira quand tu lui demanderas ce genre de chose.`; $("apfini").hidden = false; $("apessai").hidden = !local; $("apessai").onclick = async () => { const q = [...$("fil").querySelectorAll(".moi")].findLast(m => +m.dataset.n < apn)?.firstChild.textContent || ""; try { bcomp = r.id; await melange({ faire: "banc-lancer", metier: "discuter", question: q, a: { modele: "base" }, b: { modele: "base", competence: r.id } }); bchoisi = false; bvu = ""; $("apprend").close(); $("btitre").textContent = "Avec et sans la méthode"; $("banc").showModal(); suivreBanc(); } catch (x) { $("aperreur").textContent = x.message; } }; } catch (x) { $("aperreur").textContent = x.message; }
};
$("aprefaire").onclick = () => apprendre(apn); $("apok").onclick = $("apjeter").onclick = () => $("apprend").close();

/* --- tous les réglages de GUSTAVE, dans sa fenêtre : reglages.py décrit chaque rubrique, la page la dessine --- */
let hrub = "", htenu = "", hsuite = 0, hguette = 0, hliste = []; const hdire = (t, mal) => { $("hudit").textContent = t || ""; $("hudit").classList.toggle("erreur", !!mal); }, etroit = matchMedia("(max-width:760px)");
const VERS = { effort: "ouvrireffort", grandes: "ouvrirgrandes", comps: "ouvrircomp", voisins: "ouvrirvoisins", melange: "ouvrirmelange", reglages: "ouvrirreglages" };
let hgroupes = [], hgroupe = "";
async function ouvrirHub(s) { fermerVolet(); hdire(); hrub = ""; for (const d of ["mode", "nouvelles"]) $(d).close(); try { await dessinerHub(); } catch (x) { return etat(x.message); } if (!$("hub").open) { $("hub").showModal(); $("hupage").focus({ preventScroll: true }); } const x = hliste.find(y => y.id === s); if (x || !etroit.matches) montrerRub(x ? s : "modele"); else dessinerHub(); }
/* Trois colonnes : les rubriques, leurs sous-menus, puis la page. Sur un écran étroit, l'une après l'autre. */
async function dessinerHub() {
  const r = await api("/api/regler"); hliste = r.liste; hgroupes = r.groupes; const base = hrub.split("/")[0], a = document.activeElement, tenu = a?.dataset?.r || a?.dataset?.g; if (base && !hgroupes.find(g => g.id === hgroupe)?.sous.some(x => x.id === base)) hgroupe = hgroupes.find(g => g.sous.some(x => x.id === base))?.id || hgroupe;
  const ligneNav = (x, cle, clic, icone, courant) => { const e = H("button", { onclick: clic }, icone ? ic(x.id) : null, H("span", {}, H("span", { textContent: x.nom }), icone ? null : H("small", { textContent: x.dit }))); e.dataset[cle] = x.id; if (courant) e.setAttribute("aria-current", icone ? "true" : "page"); return e; };
  $("hunav").replaceChildren(...hgroupes.map(g => ligneNav(g, "g", () => { hgroupe = g.id; if (etroit.matches) { hrub = ""; dessinerHub().then(() => $("husous").querySelector("button")?.focus()); } else montrerRub(g.sous[0].id); }, true, g.id === hgroupe)));
  const G_ = hgroupes.find(g => g.id === hgroupe); $("husous").replaceChildren(...(G_?.sous || []).map(x => ligneNav(x, "r", () => montrerRub(x.id), false, x.id === base)));
  const n = !etroit.matches ? 0 : hrub ? 3 : hgroupe ? 2 : 1; $("hunav").hidden = n > 1; $("husous").hidden = n === 1 || n === 3; $("hupage").hidden = n === 1 || n === 2; $("huretour").hidden = !(n > 1 || $("huretour").dataset.vers); if (tenu) $("hucorps").querySelector(`[data-r="${tenu}"],[data-g="${tenu}"]`)?.focus();
}
async function montrerRub(s) { hdire(); const x = hliste.find(y => y.id === s); try { decrocher(); if (x?.page || x?.vers) { clearTimeout(hsuite); clearTimeout(hguette); hrub = s; $("huretour").dataset.vers = ""; $("hupage").replaceChildren(); $("hupage").className = "p-" + (x.page || x.vers); if (x.page) await PAGES[x.page]($("hupage"), x); else await accrocher(x); } else { $("hupage").className = ""; poserRub(await api("/api/regler?s=" + encodeURIComponent(s))); } $("hupage").scrollTop = 0; await dessinerHub(); if (etroit.matches) $("hupage").focus(); } catch (y) { hdire(y.message, true); } }
/* La rubrique se redessine sous les doigts : le bouton qui avait la main la garde, un champ en cours de saisie n'est jamais effacé. */
function poserRub(p) {
  clearTimeout(hsuite); clearTimeout(hguette); const a = document.activeElement, tenu = $("hupage").contains(a) ? a.dataset.f || a.id : htenu, haut = $("hupage").scrollTop, change = p.id !== hrub; hrub = p.id;
  $("hupage").replaceChildren(H("h3", { textContent: p.titre }), ...p.L.map(dessinerLigne)); $("huretour").dataset.vers = p.retour || ""; $("huretour").hidden = !(p.retour || etroit.matches); $("hupage").scrollTop = change ? 0 : haut;
  if (tenu) ([...$("hupage").querySelectorAll("[data-f],[id]")].find(e => (e.dataset.f || e.id) === tenu))?.focus({ preventScroll: true });
  htenu = ""; if (p.suivre) hsuite = setTimeout(suivreRub, p.suivre * 1000); if (p.guette) hguette = setTimeout(guetterRub, 2000);
}
async function suivreRub() { if (!$("hub").open || document.hidden) { hsuite = setTimeout(suivreRub, 4000); return; } const e = document.activeElement; if ($("hupage").contains(e) && /INPUT|SELECT|TEXTAREA/.test(e.tagName) || $("hupage").querySelector("[data-touche]")) { hsuite = setTimeout(suivreRub, 3000); return; } const s = hrub; try { const p = await api("/api/regler?s=" + encodeURIComponent(s)); if (s === hrub && $("hub").open) poserRub(p); } catch { hsuite = setTimeout(suivreRub, 6000); } }
async function guetterRub() { if (!$("hub").open) return; const s = hrub; try { const r = await api("/api/regler", { s: s.split("/")[0], f: "guetter" }); if (s !== hrub) return; if (r.arrive) { await montrerRub(s.split("/")[0]); return hdire(r.arrive + " est relié."); } } catch { } if (s === hrub) hguette = setTimeout(guetterRub, 2000); }
async function reglerHub(f, v, champs) {
  hdire(); htenu = f; try { const r = await api("/api/regler", { s: hrub, f, v, champs }); if (r.copier) await copier(r.copier); if (r.page) poserRub(r.page); hdire(r.dit); dessinerHub().catch(() => {}); pc(); lireEffort(); return true; }
  catch (x) { hdire(x.message, true); return false; }
}
async function copier(t) { try { await navigator.clipboard.writeText(t); } catch { const e = H("textarea", { value: t }); $("hub").append(e); e.select(); document.execCommand("copy"); e.remove(); } }
function dessinerGeste(a, nom) {
  const f = a.f || "", poser = e => { e.dataset.f = f || a.vers || a.url || ""; return e; };
  if (a.g === "bascule") { const e = H("button", { className: "inter", role: "switch", ariaLabel: nom, onclick: async () => { e.disabled = true; if (!await reglerHub(f, !a.v)) e.disabled = false; } }); e.setAttribute("aria-checked", a.v); return poser(e); }
  if (a.g === "choix") { const e = H("select", { ariaLabel: nom, onchange: () => reglerHub(f, e.value) }, ...a.options.map(([k, n]) => H("option", { value: k, textContent: n }))); e.value = a.v; return poser(e); }
  if (a.g === "lien") return poser(H("a", { className: "bouton", href: a.url, target: "_blank", rel: "noopener noreferrer", textContent: a.nom, ariaLabel: a.nom + " : " + nom }));
  if (a.g === "aller") return poser(H("button", { textContent: a.nom, ariaLabel: a.nom + " : " + nom, onclick: async () => { const [q, id] = a.vers.split(":"); if (q === "conversation") { $("hub").close(); return ouvrir(id); } if (q === "rub") return montrerRub(id); if (q === "metier") { try { const m = (await api("/api/melange")).metiers.find(x => x.id === id); if (m) await ouvrirMetier(m); } catch (x) { hdire(x.message, true); } return; } hliste.some(x => x.id === q) ? montrerRub(q) : $(VERS[q]).click(); } }));
  return poser(H("button", { className: a.fort ? "fort" : "", textContent: a.nom, ariaLabel: nom ? a.nom + " : " + nom : a.nom, onclick: async e => { if (a.sur && !await sur(a.sur)) return; e.target.disabled = true; if (!await reglerHub(f)) e.target.disabled = false; } }));
}
function dessinerLigne(x) {
  if (x.t === "titre") return H("h4", { textContent: x.dit }); if (x.t === "texte") return H("p", { className: x.alerte ? "erreur" : "second", textContent: x.dit });
  if (x.t === "etat") return H("div", { className: "etatia" }, H("b", { textContent: x.nom }), H("p", { textContent: x.dit }), x.part == null ? null : H("progress", { max: 1, value: x.part, ariaLabel: "Téléchargement" }));
  if (x.t === "code") return H("div", { className: "codeappareil" }, x.qr ? H("img", { alt: "Code à viser avec le téléphone", src: "/api/regler?qr=" + Date.now() }) : null, H("p", { className: "codegh", textContent: x.code }), H("p", { className: "pas", textContent: x.dit }));
  if (x.t === "form") return H("form", { className: "fregle", onsubmit: async e => { e.preventDefault(); const F = e.target; F.querySelectorAll("[data-touche]").forEach(c => delete c.dataset.touche); if (!await reglerHub(x.f, null, Object.fromEntries([...F.querySelectorAll("[name]")].map(c => [c.name, c.value])))) F.querySelector("[name]").dataset.touche = 1; } },
    ...x.champs.flatMap(c => { const id = "h-" + (x.f + "-" + c.id).replace(/\W/g, "-"), e = c.genre === "choix" ? H("select", { id, name: c.id }, ...c.options.map(([k, n]) => H("option", { value: k, textContent: n }))) : H("input", { id, name: c.id, type: c.genre === "secret" ? "password" : "text", placeholder: c.ex, autocomplete: "off", spellcheck: false }); e.value = c.v; e.oninput = () => { e.dataset.touche = 1; }; return [H("label", { htmlFor: id, textContent: c.nom }), e]; }), H("button", { className: x.fort ? "fort" : "", textContent: x.nom }));
  const g = x.actions.map(a => dessinerGeste(a, x.nom)); return H("div", { className: "choix reglage" }, H("div", {}, H("b", { textContent: x.nom }), x.dit ? H("p", { textContent: x.dit }) : null), g.length ? H("div", { className: "gestes" }, ...g) : null);
}
$("ouvrirhub").onclick = () => ouvrirHub(); $("huretour").onclick = () => { const v = $("huretour").dataset.vers; if (v) return montrerRub(v); decrocher(); if (hrub) hrub = ""; else hgroupe = ""; hdire(); dessinerHub().then(() => $(hgroupe ? "husous" : "hunav").querySelector("button")?.focus(), () => {}); };
etroit.onchange = () => { if ($("hub").open) hrub || etroit.matches ? montrerRub(hrub || "modele") : montrerRub("modele"); };
/* Un réglage fait dans une autre page de la fenêtre se voit en revenant ici. */
for (const d of ["effort", "grandes", "comps", "voisins", "melange", "metier", "reglages"]) $(d).addEventListener("close", () => { if ($("hub").open) { dessinerHub().catch(() => {}); if (hrub === "modele") suivreRub(); } });

brancherPlus(); brancherProjets(); brancherOral(); brancherEchange();
/* Arrivée par le QR code : le code est après le #, il ne part donc dans aucun journal. */
const q = location.hash.match(/^#code=([A-Z0-9]{8})$/); if (window.LOIN) LOIN.demarrer(demarrer); else if (q) { history.replaceState(0, "", "/"); porte(); $("code").value = q[1].slice(0, 4) + " " + q[1].slice(4); $("nom").focus(); } else demarrer();
