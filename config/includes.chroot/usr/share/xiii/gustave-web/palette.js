/* GUSTAVE Web, la barre de commandes (Ctrl + K) : trois lettres pour retrouver une conversation, un réglage ou une action. Et la carte d'un travail coupé par un redémarrage.
   Chargé après changements.js, avant page.js. Aucun texte reçu n'est interprété comme du HTML. Application développée par Matthieu Lamotte. */
"use strict";
Object.assign(TRACES, { chercher: "M10.500 4a6.500 6.500 0 1 1 0 13 6.500 6.500 0 0 1 0-13M15.500 15.500 20 20", bulle: "M5 5h14v10H10l-4 4v-4H5z", regler: "M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4", geste: "M13 3 6 13h5l-1 8 8-11h-5z" });
const palNu = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[’']/g, " ");
/* Toutes les lettres tapées doivent se retrouver, mot par mot ; un mot qui commence pareil passe devant. */
function palNote(mots, texte, aussi = "") {
  const t = palNu(texte), a = palNu(aussi); let n = 0;
  for (const m of mots) { const i = t.indexOf(m), deb = i === 0 || i > 0 && /[^a-z0-9]/.test(t[i - 1]); if (i === 0) n += 12; else if (deb) n += 8; else if (i > 0) n += 3; else if (a.includes(m)) n += 2; else { let k = 0; for (const c of t) if (c === m[k]) k++; if (m.length < 3 || k < m.length || t.length > 40) return 0; n += 1; } }
  return n + 2 / (1 + t.length / 20);
}
function palActions() {
  const clic = id => () => $(id).click(), vu = id => !$(id).hidden, L = [
    ["Nouvelle conversation", "neuf commencer", () => { neuve(); pc(); $("texte").focus(); }], ["Nouveau projet", "neuf site application film", clic("neufprojet")],
    ici && ["Renommer cette conversation", "titre nom", () => { $("ouvrirmode").click(); $("monom").focus(); }], vu("ouvrirfeuille") && ["Feuille de route du projet", "étapes saison", ouvrirFeuille], vu("ouvrirapercu") && ["Voir la page du projet", "aperçu navigateur site à côté", () => ouvrirApercu()],
    ["Travailler dans un dossier", "choisir projet lieu", clic("choisirlieu")], vu("ouvrirmode") && ["Qui répond ici", "claude chatgpt gemini plan sans trace", clic("ouvrirmode")], vu("ouvrireffort") && ["Régler la réflexion", "niveau effort alpha consigne", clic("ouvrireffort")],
    ici && !$("choisirlieu").hidden && lieu && !copieVue && ["Essayer dans une copie du projet", "brouillon double sans risque", essayerCopie], surPc() && ["Compte rendu de réunion", "écouter enregistrer notes décisions micro visio", demanderReunion], surPc() && ["Envoyer plus tard", "programmer message heure limite claude", choisirPlusTard], surPc() && ["Nouvel espace de travail", "client film séparer conversations mémoire consigne", () => reglerEspace("")], surPc() && ["Ouvrir un terminal", "commande powershell bash shell", ouvrirTerminal], ici && lieu && enMain() && ["Suivre une demande de fusion GitHub", "pull request pr essais", choisirFusion], mode.equipe?.liste.length > 1 && !copieVue && ["Demander à plusieurs IA", "duel comparer claude chatgpt gemini", ouvrirDuel], ["Travaux en cours", "file attente", () => montrerTravaux()], ["Notifications", "cloche messages", ouvrirNouvelles], ["Tout arrêter", "stop couper urgence", () => $("arret").click()], ["Joindre un fichier", "pièce photo pdf", clic("joindre")]];
  return L.filter(Boolean).map(([nom, mots, f]) => ({ nom, mots, f, g: "Actions", i: "geste" }));
}
let palReglages = null, palTour = 0;
async function ouvrirPalette() {
  if (RAPIDE || invite || $("tout").hidden) return; const deja = document.querySelector("dialog.pal"); if (deja) return deja.close();
  const z = H("input", { type: "text", role: "combobox", ariaExpanded: "true", ariaAutoComplete: "list", ariaLabel: "Trouver une conversation, un réglage ou une action", placeholder: "Conversation, réglage, action", autocomplete: "off", spellcheck: false }), l = H("div", { role: "listbox", id: "palliste", ariaLabel: "Résultats" }), d = H("dialog", { className: "pal", ariaLabel: "Barre de commandes" }, H("div", { className: "pal-haut" }, ic("chercher"), z), l, H("p", { className: "second pal-bas" }, H("kbd", { textContent: "↑" }), H("kbd", { textContent: "↓" }), " choisir  ", H("kbd", { textContent: "Entrée" }), " ouvrir  ", H("kbd", { textContent: "Échap" }), " fermer"));
  z.setAttribute("aria-controls", "palliste"); let V = [], k = 0, conv = [], trouvees = [], attend = 0;
  const viser = n => { k = V.length ? (n + V.length) % V.length : 0; [...l.querySelectorAll("[role=option]")].forEach((b, i) => { b.ariaSelected = String(i === k); if (i === k) { z.setAttribute("aria-activedescendant", b.id); b.scrollIntoView({ block: "nearest" }); } }); if (!V.length) z.removeAttribute("aria-activedescendant"); };
  const partir_ = x => { d.close(); x.f(); };
  const dessiner = () => {
    const q = palNu(z.value).split(/\s+/).filter(Boolean), A = palActions(), R = (palReglages || []).map(x => ({ nom: x.nom, dit: x.g, mots: x.dit + " " + x.g, g: "Réglages", i: "regler", f: () => ouvrirHub(x.id) })), C = (q.length ? [...conv, ...trouvees.filter(t => !conv.some(c => c.id === t.id))] : conv.slice(0, 6)).map(c => ({ nom: c.titre, dit: c.extrait || "", mots: c.extrait || "", sur_: trouvees.some(t => t.id === c.id), g: "Conversations", i: "bulle", f: () => ouvrir(c.id) }));
    const N = q.length ? [C, A, R].map(L => L.map(x => ({ ...x, n: Math.max(palNote(q, x.nom, x.mots), x.sur_ ? 1.5 : 0) })).filter(x => x.n > 0).sort((a, b) => b.n - a.n).slice(0, 7)).sort((a, b) => (b[0]?.n || 0) - (a[0]?.n || 0)) : [C, A.slice(0, 7)];
    V = N.flat(); let n = 0; l.replaceChildren(...N.filter(L => L.length).map(L => H("div", { role: "group", ariaLabel: L[0].g }, H("p", { className: "pal-g", ariaHidden: "true", textContent: L[0].g }), ...L.map(x => { const i = n++; return H("div", { role: "option", id: "pal" + i, onclick: () => partir_(x), onpointermove: () => { if (k !== i) viser(i); } }, ic(x.i), H("span", {}, H("b", { textContent: x.nom }), x.dit ? H("small", { textContent: x.dit }) : null)); }))), ...(V.length ? [] : [H("p", { className: "second pal-rien", role: "status", textContent: "Rien de ce nom. Entrée pose la question à GUSTAVE." })])); viser(0);
  };
  z.oninput = () => { dessiner(); clearTimeout(attend); const q = z.value.trim(), t = ++palTour; if (q.length < 3) { trouvees = []; return; } attend = setTimeout(async () => { const r = await api(voieListe(q)).catch(() => null); if (r && t === palTour) { trouvees = r.liste; dessiner(); } }, 180); };
  z.onkeydown = e => { const s = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (s) { e.preventDefault(); viser(k + s); } else if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); if (V[k]) partir_(V[k]); else if (z.value.trim()) { const t = z.value.trim(); d.close(); envoyer(t); } } };
  d.onclick = e => { if (e.target === d) d.close(); }; d.onclose = () => { palTour++; d.remove(); }; document.body.append(d); d.showModal(); dessiner(); z.focus();
  const [c, r] = await Promise.all([api(voieListe("")).catch(() => null), enMain() ? api("/api/regler").catch(() => null) : null]); if (c) conv = c.liste; if (r) palReglages = r.groupes.flatMap(g => g.sous.map(x => ({ ...x, g: g.nom }))); if (d.isConnected) { const n = k; dessiner(); viser(n); }
}
function brancherPalette() { addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === "k" && !document.querySelector("dialog[open]:not(.pal)")) { e.preventDefault(); ouvrirPalette(); } }); if (matchMedia("(pointer:fine)").matches) $("chercher").placeholder = "Chercher, ou Ctrl K"; }

/* Un travail coupé par un redémarrage : ce qui était fait, et un bouton pour continuer. */
function coupeVue(e) {
  const faire = async f => { b.querySelectorAll("button").forEach(x => { x.disabled = true; }); try { await plusApi("reprise", { faire: f, fil: ici }); await ouvrir(ici); } catch (x) { etat(x.message); b.querySelectorAll("button").forEach(y => { y.disabled = false; }); } };
  const b = H("div", { className: "accord coupe" }, H("div", {}, H("b", { textContent: "Coupé avant la fin" }), H("p", { className: "second", textContent: e.fait.length ? "Il en était là :" : "Rien n'avait encore été fait." }), e.fait.length ? H("ul", {}, ...e.fait.slice(-5).map(t => H("li", { textContent: t }))) : null), invite || !enMain() ? null : H("div", { className: "b" }, H("button", { textContent: "Laisser", onclick: () => faire("laisser") }), H("button", { className: "fort", textContent: "Reprendre", onclick: () => faire("reprendre") }))); poser(b);
}

/* --- « / » : appeler une compétence par son nom --- */
let appelables = null;
function menuAppels() {
  const T = $("texte"), m = /^\/([\w-]*)$/.exec(T.value), vieux = $("appels"); if (!m || invite || typeof local === "undefined" || !local) return vieux?.remove();
  if (!appelables) { appelables = []; plusApi("appels").then(r => { appelables = r.L; menuAppels(); }, () => { appelables = null; }); return; }
  const q = palNu(m[1].replace(/-/g, " ")).split(" ").filter(Boolean), V = appelables.map(x => ({ ...x, n: q.length ? palNote(q, x.titre, x.id + " " + x.dit) : 1 })).filter(x => x.n > 0).sort((a, b) => b.n - a.n).slice(0, 7); vieux?.remove(); if (!V.length) return;
  const d = H("div", { id: "appels", role: "listbox", ariaLabel: "Compétences" }, ...V.map((x, i) => { const b = H("button", { type: "button", role: "option", id: "appel" + i, tabIndex: -1, onmousedown: e => e.preventDefault(), onclick: () => prendreAppel(x.id) }, H("b", { textContent: x.titre }), H("small", { textContent: x.dit })); b.ariaSelected = String(!i); b.dataset.id = x.id; return b; }));
  $("ecrire").append(d); T.setAttribute("aria-controls", "appels"); T.setAttribute("aria-activedescendant", "appel0");
}
function prendreAppel(id) { const T = $("texte"); T.value = `/${id} `; $("appels")?.remove(); T.removeAttribute("aria-activedescendant"); taille(); T.focus(); }
addEventListener("DOMContentLoaded", () => {
  const T = $("texte"); T.addEventListener("input", menuAppels); T.addEventListener("blur", () => setTimeout(() => $("appels")?.remove(), 150));
  T.addEventListener("keydown", e => {
    const d = $("appels"); if (!d || e.isComposing) return; const L = [...d.children], i = L.findIndex(b => b.ariaSelected === "true");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { const k = (i + (e.key === "ArrowDown" ? 1 : L.length - 1)) % L.length; L.forEach((b, j) => { b.ariaSelected = String(j === k); }); L[k].scrollIntoView({ block: "nearest" }); T.setAttribute("aria-activedescendant", L[k].id); }
    else if (e.key === "Enter" || e.key === "Tab") prendreAppel(L[i].dataset.id); else if (e.key === "Escape") d.remove(); else return;
    e.preventDefault(); e.stopImmediatePropagation();
  }, true);
});
