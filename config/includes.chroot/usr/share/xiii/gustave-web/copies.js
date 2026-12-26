/* GUSTAVE Web, les copies d'essai d'un projet, et la même demande posée à plusieurs IA.
   Chargé après palette.js, avant page.js. Aucun texte reçu n'est interprété comme du HTML. Application développée par Matthieu Lamotte. */
"use strict";
let copieVue = "";
const copApi = d => plusApi("copies", { fil: ici, ...d }), copRate = x => avertir({ titre: "Ça n'a pas marché", texte: x.message, genre: "erreur" });
/* Un bandeau au-dessus de la zone d'écriture : on sait toujours qu'on est dans une copie. */
function copieIci(vers) {
  copieVue = vers || ""; let z = $("copie"); if (!copieVue) { z?.remove(); return; } if (!z) { z = H("div", { id: "copie", role: "status" }); $("ecrire").before(z); }
  z.replaceChildren(H("span", {}, "Dans une copie de ", H("b", { textContent: copieVue.split(/[\\/]/).pop() }), ". Le projet n'est pas touché."), H("button", { type: "button", textContent: "Jeter", onclick: async () => { if (!await sur("Jeter cette copie ? Ses fichiers et cette conversation s'effacent. Le projet ne change pas.", { oui: "Jeter", danger: true })) return; try { const r = await copApi({ faire: "jeter" }); await ouvrir(r.fil); lister(); } catch (x) { copRate(x); } } }), H("button", { type: "button", className: "fort", textContent: "Garder", onclick: garderCopie }));
}
async function garderCopie() {
  if (occupe) return etat("Attends la fin de sa réponse"); try {
    const b = await copApi({ faire: "bilan" }); if (!b.L.length) return avertir({ titre: "Rien à garder", texte: "Aucun fichier n'a changé dans cette copie." });
    const l = H("ul", {}, ...b.L.slice(0, 8).map(f => H("li", { textContent: f + (b.conflits.includes(f) ? " (changé aussi dans le projet)" : "") })), b.L.length > 8 ? H("li", { textContent: `et ${mot(b.L.length - 8, "autre", "autres")}` }) : null);
    if (!await sur(b.conflits.length ? "Remplacer les fichiers du projet ?" : "Garder ces changements ?", { detail: b.conflits.length ? "Certains ont changé des deux côtés. La version de la copie remplacera celle du projet, et tu pourras la remettre." : `${mot(b.L.length, "fichier va", "fichiers vont")} dans le projet, puis la copie s'efface.`, corps: H("div", { className: "chg-retour" }, l), oui: b.conflits.length ? "Remplacer" : "Garder", danger: !!b.conflits.length })) return;
    const r = await copApi({ faire: "garder", force: !!b.conflits.length }); await ouvrir(r.vers); lister(); avertir({ titre: "C'est dans le projet", texte: mot(r.faits.length, "fichier changé", "fichiers changés"), genre: "bien" });
  } catch (x) { copRate(x); }
}
async function essayerCopie() { if (occupe) return etat("Attends la fin de sa réponse"); etat("Je copie le projet"); try { const r = await copApi({ faire: "creer" }); await ouvrir(r.fil); lister(); $("texte").focus(); } catch (x) { copRate(x); } }

async function ouvrirDuel() {
  let p; try { p = await plusApi("copies"); } catch (x) { return copRate(x); } if (p.ias.length < 2) return avertir({ titre: "Il faut deux IA", texte: "Relie un compte d'IA dans les réglages pour comparer.", vers: "grandes" });
  const t = H("textarea", { id: "dutexte", rows: 4, maxLength: 20000, value: $("texte").value, placeholder: "Fais la page d'accueil du film" }), B = p.ias.map((x, i) => H("input", { type: "checkbox", value: x.id, checked: i < 3 })), choisies = () => B.filter(b => b.checked).map(b => b.value), va = H("button", { className: "fort" }), dit = H("p", { className: "second", role: "status" });
  const maj = () => { const n = choisies().length; va.textContent = n < 2 ? "Demander" : `Demander aux ${n}`; va.disabled = n < 2 || n > 4 || !t.value.trim(); dit.textContent = n > 4 ? "Quatre au plus." : `${lieu ? "Chacune travaille dans sa copie du projet. " : ""}Chaque réponse compte dans la limite de son abonnement.`; }; t.oninput = maj; B.forEach(b => { b.onchange = maj; });
  const d = H("dialog", { className: "duel-choix", ariaLabelledby: "dutitre" }, H("form", { onsubmit: async e => { e.preventDefault(); va.disabled = true; try { if (!ici) throw Error("Commence d'abord la conversation, puis compare."); await copApi({ faire: "duel", texte: t.value, ias: choisies() }); $("texte").value = ""; taille(); d.close(); await ouvrir(ici); lister(); } catch (x) { dit.textContent = x.message; va.disabled = false; } } }, H("h2", { id: "dutitre", textContent: "Demander à plusieurs IA" }), H("label", { htmlFor: "dutexte", textContent: "Ta demande" }), t, H("div", { className: "duel-ias", role: "group", ariaLabel: "Qui répond" }, ...p.ias.map((x, i) => H("label", {}, B[i], sigle(x.id), H("span", { textContent: x.nom })))), dit, H("div", { className: "b" }, H("button", { type: "button", textContent: "Annuler", onclick: () => d.close() }), va)));
  d.setAttribute("aria-labelledby", "dutitre"); d.onclose = () => d.remove(); d.onclick = e => { if (e.target === d) d.close(); }; document.body.append(d); maj(); d.showModal(); t.focus();
}
/* Les réponses côte à côte, qui se remplissent au fur et à mesure. */
function duelVu(e) {
  const z = H("div", { className: "duel", role: "group", ariaLabel: "Les réponses" }); poser(z); let vieux = "", posee = false, premier = true; const mien = ici, ETATS_ = { file: "Attend son tour", travaille: "Travaille", attend: "Attend ton accord", parti: "Effacée", fini: "A fini" };
  const tour = async () => {
    if (!z.isConnected) return ici === mien ? setTimeout(tour, posee ? 1e4 : 300) : 0; posee = true; let r; try { r = await plusApi("copies", { faire: "etat", id: e.id }); } catch { z.remove(); return; } const s = JSON.stringify(r); if (s !== vieux) { vieux = s;
      z.replaceChildren(...r.L.map(x => H("section", { className: "duel-un", ariaLabel: x.nom }, H("header", {}, sigle(x.ia), H("h3", { textContent: x.nom }), H("em", { role: "status", textContent: x.etat === "travaille" && x.dit ? x.dit : ETATS_[x.etat] })), x.texte ? H("div", { className: "duel-texte", tabIndex: 0 }, mise(x.texte)) : null, x.changements ? H("p", { className: "second" }, mot(x.changements.n, "fichier changé", "fichiers changés"), " ", chgCompte(x.changements.plus, x.changements.moins)) : null,
        r.fini || x.etat === "parti" ? null : H("div", { className: "b" }, H("button", { type: "button", textContent: "Ouvrir", ariaLabel: "Ouvrir la conversation avec " + x.nom, onclick: () => ouvrir(x.fil) }), H("button", { type: "button", className: "fort", textContent: "Garder", ariaLabel: "Garder la réponse de " + x.nom, disabled: x.etat !== "fini", onclick: async () => { if (!await sur(`Garder la réponse de ${x.nom} ? Les autres s'effacent, avec leurs copies.`, { oui: "Garder", danger: false })) return; try { await plusApi("copies", { faire: "choisir", id: e.id, fil: x.fil }); await ouvrir(ici); lister(); } catch (y) { copRate(y); } } })))));
      if (premier) { premier = false; if (z.nextElementSibling === null) allerBas(); }
    } if (!r.fini && r.L.some(x => !["fini", "parti"].includes(x.etat))) setTimeout(tour, 1500);
  }; if (typeof local !== "undefined" && local) setTimeout(tour, 0);
}
