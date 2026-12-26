/* GUSTAVE Web, ce qu'une réponse a changé dans les fichiers : une carte sous la réponse, et à côté le détail ligne par ligne. On remet un passage ou un fichier comme avant, on annote une ligne, et les remarques repartent à l'IA.
   Chargé après arbre.js, avant page.js. Aucun texte reçu n'est interprété comme du HTML. Application développée par Matthieu Lamotte. */
"use strict";
Object.assign(TRACES, { lignes: "M5 6h9M5 12h14M5 18h7M18 4v4M16 6h4" });
let chgVu = "", chgNotes = new Map();
const chgApi = d => plusApi("changements", { fil: ici, ...d }), chgCompte = (p, m) => H("span", { className: "chg-n" }, p ? H("i", { className: "pl", textContent: "+" + p, ariaLabel: mot(p, "ligne ajoutée", "lignes ajoutées") }) : null, m ? H("i", { className: "mo", textContent: "−" + m, ariaLabel: mot(m, "ligne retirée", "lignes retirées") }) : null);

function changementsVus(e) {
  const peut = !invite && typeof local !== "undefined" && local && !RAPIDE, noms = e.noms.join(", ") + (e.n > e.noms.length ? ` et ${mot(e.n - e.noms.length, "autre", "autres")}` : "");
  poser(H(peut ? "button" : "div", { className: "carte-page chg", ...(peut ? { onclick: () => ouvrirChangements(e.id) } : {}) }, ic("lignes"), H("span", {}, H("b", { textContent: mot(e.n, "fichier changé", "fichiers changés") }), H("small", { textContent: noms })), chgCompte(e.plus, e.moins)));
}

async function ouvrirChangements(id) {
  fermerFeuille(); if (chgVu !== id) chgNotes = new Map(); chgVu = id; vueActuelle = ""; finApercu(); $("vititre").textContent = "Changements"; $("viversion").hidden = $("viplein").hidden = $("vigarder").hidden = true; $("visuel").hidden = false; document.body.classList.add("avec-visuel");
  const ou = H("div", { className: "chg-page", tabIndex: 0 }); $("vicadre").replaceChildren(ou); ou.append(H("p", { className: "second", role: "status", textContent: "Lecture…" }));
  let r; try { r = await chgApi({ faire: "voir", id }); } catch (x) { return ou.replaceChildren(H("p", { className: "erreur", role: "alert", textContent: x.message })); }
  if (chgVu !== id) return; const dit = H("p", { className: "second", role: "status" }), bas = H("div", { className: "chg-bas", hidden: true });
  const barre = () => { const n = chgNotes.size; bas.hidden = !n; bas.replaceChildren(H("span", { textContent: mot(n, "remarque", "remarques") }), H("button", { type: "button", className: "fort", textContent: "Envoyer", ariaLabel: "Envoyer les remarques", onclick: envoyerNotes })); };
  async function envoyerNotes() {
    if (occupe) return etat("Attends la fin de sa réponse"); const t = "Mes remarques sur tes changements :\n" + [...chgNotes.values()].map(n => `- ${n.f}, ligne ${n.l}${n.t.trim() ? ` (« ${n.t.trim().slice(0, 120)} »)` : ""} : ${n.dit}`).join("\n"); chgNotes = new Map(); fermerVisuel(); await envoyer(t);
  }
  const fichier = f => {
    const s = H("section", { className: "chg-f", ariaLabel: f.f }), nouveau = async d => { try { const g = await chgApi({ id, f: f.f, ...d }); const n = fichier(g); s.replaceWith(n); dit.textContent = d.garder ? `Repris dans ${f.f}` : `Remis comme avant dans ${f.f}`; n.querySelector("button")?.focus(); } catch (x) { dit.textContent = x.message; avertir({ titre: "Rien n'a changé", texte: x.message, genre: "erreur" }); } };
    const tous = f.remis.length && (f.genre === "autre" || f.etat !== "change" || f.remis.length >= f.blocs.length + (f.coupe || 0)), bouge = f.bouge ? H("p", { className: "second", textContent: "Ce fichier a encore changé depuis. Regarde plutôt la dernière réponse, ou reviens avant celle-ci." }) : null;
    const chemin = f.f.split("/"), nom = chemin.pop(); s.append(H("header", {}, H("h3", { title: f.f }, chemin.length ? H("small", { textContent: chemin.join("/") + "/" }) : null, nom), f.etat === "change" ? null : H("em", { textContent: f.etat === "neuf" ? "Nouveau" : "Supprimé" }), chgCompte(f.plus, f.moins),
      f.bouge ? null : tous ? H("button", { type: "button", textContent: "Reprendre", ariaLabel: `Reprendre la version de la réponse, ${f.f}`, onclick: () => nouveau({ faire: "remettre", garder: true }) }) : H("button", { type: "button", textContent: "Remettre", title: f.etat === "neuf" ? "Supprimer ce nouveau fichier" : "Remettre ce fichier comme avant", ariaLabel: `Remettre comme avant, ${f.f}`, onclick: () => nouveau({ faire: "remettre" }) })));
    if (bouge) s.append(bouge); if (tous) s.classList.add("remis");
    if (f.genre === "autre") s.append(H("p", { className: "second", textContent: "Pas un texte : son contenu ne se montre pas ligne par ligne." }));
    f.blocs.forEach((b, i) => {
      const la = f.remis.includes(b.k), seul = f.etat !== "change" || f.blocs.length < 2 && !f.coupe, t = H("div", { className: "chg-b" + (la ? " remis" : ""), role: "group", ariaLabel: `Passage ${i + 1}` });
      if (!seul && !f.bouge) t.append(H("button", { type: "button", className: "petit", textContent: la ? "Reprendre ce passage" : "Remettre ce passage", onclick: () => nouveau({ faire: "remettre", bloc: b.k, garder: la }) }));
      b.l.forEach(([g, n, x]) => {
        const cle = `${f.f}\n${g}${n}`, l = H("div", { className: "chg-l" + (g === "+" ? " pl" : g === "-" ? " mo" : "") }, H("button", { type: "button", className: "chg-num", textContent: n, title: "Annoter cette ligne", ariaLabel: `Annoter la ligne ${n}${g === "+" ? ", ajoutée" : g === "-" ? ", retirée" : ""}`, onclick: () => noter() }), H("span", { className: "chg-s", ariaHidden: "true", textContent: g }), H("code", { textContent: x || " " }));
        const montrer_ = () => { const v = chgNotes.get(cle); l.nextElementSibling?.classList.contains("chg-note") && l.nextElementSibling.remove(); if (v) l.after(H("div", { className: "chg-note" }, H("p", { textContent: v.dit }), H("button", { type: "button", className: "petit", textContent: "Modifier", onclick: () => noter() }), H("button", { type: "button", className: "petit", textContent: "Retirer", onclick: () => { chgNotes.delete(cle); montrer_(); barre(); } }))); };
        const noter = () => { l.nextElementSibling?.classList.contains("chg-note") && l.nextElementSibling.remove(); const z = H("textarea", { rows: 2, maxLength: 600, ariaLabel: `Remarque sur la ligne ${n}`, placeholder: "Plus gros, et en deux colonnes", value: chgNotes.get(cle)?.dit || "" }), fini = e => { e?.preventDefault(); const v = z.value.trim(); if (v) chgNotes.set(cle, { f: f.f, l: n, t: x, dit: v }); else chgNotes.delete(cle); montrer_(); barre(); l.querySelector("button").focus(); };
          l.after(H("form", { className: "chg-note", onsubmit: fini, onkeydown: e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) fini(e); else if (e.key === "Escape") { e.stopPropagation(); montrer_(); l.querySelector("button").focus(); } } }, z, H("div", { className: "paire" }, H("button", { className: "fort", textContent: "Garder la remarque" }), H("button", { type: "button", textContent: "Annuler", onclick: () => { montrer_(); l.querySelector("button").focus(); } })))); z.focus(); };
        t.append(l); if (chgNotes.has(cle)) queueMicrotask(montrer_);
      }); s.append(t);
    });
    if (f.coupe) s.append(H("p", { className: "second", textContent: `${mot(f.coupe, "autre passage", "autres passages")}, trop long pour s'afficher ici.` })); return s;
  };
  ou.replaceChildren(H("p", { className: "second", textContent: `Dans ${r.ou}. Tout est déjà en place : remets ce que tu ne veux pas, ou touche un numéro de ligne pour laisser une remarque.` }), dit, ...r.L.map(fichier), r.autres ? H("p", { className: "second", textContent: `Et ${mot(r.autres, "autre fichier", "autres fichiers")}.` }) : "", bas); barre();
}

/* Revenir juste avant une question : les fichiers reprennent leur état d'alors, et la conversation aussi si on le veut. */
async function revenirAvant(n) {
  if (occupe) return etat("Attends la fin de sa réponse"); let r; try { r = await chgApi({ faire: "avant", n: n - 1 }); } catch (x) { return avertir({ titre: "Impossible de revenir", texte: x.message, genre: "erreur" }); }
  const c = H("input", { type: "checkbox", checked: true, id: "chgconv" }), F = r.fichiers, corps = H("div", { className: "chg-retour" }, F.length ? H("ul", {}, ...F.slice(0, 8).map(x => H("li", { textContent: x })), F.length > 8 ? H("li", { textContent: `et ${mot(F.length - 8, "autre", "autres")}` }) : null) : null, H("label", { className: "coche", htmlFor: "chgconv" }, c, " Reprendre aussi la conversation d'ici"), H("p", { className: "second", textContent: "La suite est gardée dans une copie." }));
  if (!F.length) { c.disabled = true; } if (!await sur("Revenir avant cette question ?", { detail: F.length ? mot(F.length, "fichier reprend son contenu d'alors :", "fichiers reprennent leur contenu d'alors :") : "Aucun fichier n'a changé depuis : seule la conversation revient en arrière.", corps, oui: "Revenir" })) return;
  try {
    const v = await chgApi({ faire: "revenir", n: n - 1, conversation: c.checked }); fermerVisuel(); await ouvrir(ici); lister();
    avertir({ titre: "Revenu en arrière", texte: v.faits.length ? mot(v.faits.length, "fichier remis", "fichiers remis") : "La suite est dans une copie", ...(v.ids.length ? { bouton: "Annuler", faire: async () => { try { const z = await chgApi({ faire: "defaire", ids: v.ids }); etat(`${mot(z.n, "fichier rétabli", "fichiers rétablis")}`); } catch (x) { etat(x.message); } } } : {}) });
  } catch (x) { avertir({ titre: "Rien n'a été remis", texte: x.message, genre: "erreur" }); }
}

/* La page du projet, à côté : elle se recharge quand un fichier change. On touche un élément, il se joint à la demande. */
let apv = null, montres_ = [];
const peutApercu = () => typeof surPc === "function" && surPc() && !RAPIDE && !invite && !mode.prive;
function finApercu() { if (!apv) return; removeEventListener("message", apv.lire); apv = null; }
async function ouvrirApercu(adresse = "") {
  let r; try { r = await plusApi("apercu", { faire: "ouvrir", fil: ici || "", adresse }); } catch (x) { if (!apv) { r = null; } avertir({ titre: "Pas de page à montrer", texte: x.message, genre: "erreur" }); if (!apv && adresse) return; if (apv) return; }
  fermerFeuille(); vueActuelle = chgVu = ""; finApercu(); $("vititre").textContent = "Page du projet"; $("viversion").hidden = $("viplein").hidden = $("vigarder").hidden = true; $("visuel").hidden = false; document.body.classList.add("avec-visuel");
  const champ_ = H("input", { type: "text", ariaLabel: "Page ou serveur d'essai", value: r?.nom || "", placeholder: "localhost:3000", spellcheck: false, autocomplete: "off" }), f = H("iframe", { title: "Page du projet" }), dit = H("p", { className: "second", role: "status" }), liste = H("datalist", { id: "apvpages" }, ...(r?.pages || []).map(p => H("option", { value: p })));
  champ_.setAttribute("list", "apvpages"); f.setAttribute("sandbox", "allow-scripts allow-forms allow-same-origin allow-modals allow-popups"); f.referrerPolicy = "no-referrer"; let erreur = "";
  const parler = d => f.contentWindow?.postMessage({ gustave: true, ...d }, r.origine), montrer_ = H("button", { type: "button", textContent: "Montrer un élément", ariaPressed: "false", disabled: !r, onclick: () => viser(montrer_.ariaPressed !== "true") }), envoyerErr = H("button", { type: "button", className: "lien", textContent: "L'envoyer à l'IA", hidden: true, onclick: () => { $("texte").value = `La page affiche une erreur : ${erreur}\nCorrige-la.`; taille(); $("texte").focus(); } });
  const viser = on => { montrer_.ariaPressed = String(on); montrer_.classList.toggle("fort", on); parler({ montrer: on }); dit.textContent = on ? "Touche ce dont tu veux parler dans la page." : ""; if (on) f.focus(); };
  const largeurs = segment("Largeur de la page", [["", "PC"], ["820px", "Tablette"], ["390px", "Téléphone"]], "", v => { f.style.maxWidth = v || "none"; });
  const lire = e => {
    if (e.source !== f.contentWindow || e.origin !== r?.origine || !e.data?.gustave) return; const d = e.data, t = (v, n) => String(v ?? "").replace(/\s+/g, " ").trim().slice(0, n);
    if (d.quoi === "rien") return viser(false); if (d.quoi === "erreur" || d.quoi === "page") { erreur = t(d.erreur, 300); if (montrer_.ariaPressed !== "true" || erreur) dit.textContent = erreur ? "Erreur dans la page : " + erreur : ""; envoyerErr.hidden = !erreur; return; }
    if (d.quoi === "element") { viser(false); montres_.push({ s: t(d.selecteur, 240), x: t(d.texte, 90), p: decodeURI(t(d.page, 200)).replace(/^\//, "") || "index.html", l: +d.largeur || 0, z: t(d.taille, 30) }); dessinerMontres(); $("texte").focus(); }
  };
  apv = { lire }; addEventListener("message", lire); f.onload = () => parler({ montrer: montrer_.ariaPressed === "true" }); if (r) f.src = r.url;
  $("vicadre").replaceChildren(H("div", { className: "apv" }, H("form", { className: "apv-barre", onsubmit: e => { e.preventDefault(); ouvrirApercu(champ_.value.trim()); } }, champ_, liste, H("button", { textContent: "Ouvrir" }), H("button", { type: "button", className: "rond", ariaLabel: "Recharger la page", title: "Recharger", onclick: () => { f.src = r.url; } }, ic("version"))), H("div", { className: "apv-barre" }, largeurs, montrer_), H("div", { className: "apv-dit" }, dit, envoyerErr), H("div", { className: "apv-page" }, r ? f : H("p", { className: "second", textContent: "Quand le projet aura une page, elle s'affichera ici. Tu peux aussi donner l'adresse d'un serveur d'essai de ce PC." }))));
}
/* Les éléments montrés attendent au-dessus de la zone d'écriture, et partent avec la demande. */
function dessinerMontres() {
  let z = $("montres"); if (!z) { z = H("div", { id: "montres", role: "group", ariaLabel: "Éléments montrés" }); $("ecrire").prepend(z); }
  z.replaceChildren(...montres_.map((m, i) => H("span", { className: "montre", title: m.s }, ic("coche"), H("span", { textContent: m.x ? `« ${m.x.slice(0, 40)}${m.x.length > 40 ? "…" : ""} »` : m.s.split(" > ").at(-1) }), H("button", { type: "button", ariaLabel: "Retirer cet élément", onclick: () => { montres_.splice(i, 1); dessinerMontres(); } }, ic("fermer"))))); z.hidden = !montres_.length;
}
const avecMontres = t => { if (!montres_.length || !t) return t; const L = montres_.map(m => `Élément montré : ${m.s}${m.x ? ` (« ${m.x} »)` : ""}, dans ${m.p}, ${m.z} px sur une page de ${m.l} px`); montres_ = []; dessinerMontres(); return t + "\n\n" + L.join("\n"); };

/* Mes limites : ce qui est consommé de chaque abonnement, et quand ça revient. */
PAGES.compteurs = async function (ou, x, r) {
  if (!r) { ou.replaceChildren(tete(x.nom, "Ce que chaque abonnement a déjà consommé, demandé à son programme officiel. Le lire ne consomme rien."), H("p", { className: "second", role: "status", textContent: "Je demande à chaque compte…" })); r = await plusApi("compteurs"); }
  const relire = H("button", { type: "button", textContent: "Actualiser", onclick: async () => { relire.disabled = true; relire.textContent = "Je demande…"; try { await PAGES.compteurs(ou, x, await plusApi("compteurs", { faire: "relire" })); } catch (e) { relire.disabled = false; relire.textContent = "Actualiser"; avertir({ titre: "Pas de réponse", texte: e.message, genre: "erreur" }); } } });
  const une = (k, w) => H("div", { className: w.part >= .9 ? "plein" : w.part >= .7 ? "haut" : "" }, H("span", {}, H("span", { textContent: w.nom }), H("span", { textContent: pct(w.part) })), H("progress", { max: 1, value: w.part, ariaLabel: `${w.nom}, part consommée de ${k.nom}` }), H("small", { textContent: w.revient ? "Revient à zéro " + (/^(dans|le) /.test(w.revient) ? w.revient : "à " + w.revient) + "." : w.part ? "" : "Repartie de zéro." }));
  ou.replaceChildren(tete(x.nom, "Ce que chaque abonnement a déjà consommé, demandé à son programme officiel. Le lire ne consomme rien."), ...r.L.map(k => H("section", { className: "cpt", ariaLabel: k.nom }, H("header", {}, sigle(k.id), H("h4", { textContent: k.nom }), k.repos ? H("em", { textContent: "Se repose jusqu'à " + k.repos }) : null, H("a", { href: k.site, target: "_blank", rel: "noopener", textContent: "Voir sur son site" })), k.L.length ? H("div", { className: "jauges" }, ...k.L.map(w => une(k, w))) : H("p", { className: "second", textContent: k.dit }))),
    ...(r.L.length ? [H("div", { className: "cpt-bas" }, H("p", { className: "second", textContent: `${mot(r.jour, "question confiée", "questions confiées")} aux autres IA aujourd'hui${r.plafond ? `, sur ${r.plafond}` : ""}.` }), relire)] : [H("p", { textContent: "Aucun compte relié pour l'instant." }), H("button", { type: "button", className: "fort", textContent: "Relier un compte", onclick: () => ouvrirHub("grandes") })]));
};
