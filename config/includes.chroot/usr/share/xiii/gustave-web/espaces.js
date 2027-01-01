/* GUSTAVE Web : les espaces de travail (GL3), la réflexion à déplier (GL9), le passage surligné à faire changer (GL15), et écrire dans un autre programme (GL11). Application développée par Matthieu Lamotte. */
Object.assign(TRACES, { valise: "M4 8h16v11H4zM9 8V5h6v3M4 13h16", plume: "M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3", "fleche-bas": "M7 10l5 5 5-5", son: "M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3" });

/* --- les espaces --- */
let espace = memo("espace") || "", espaces = [], espacesPlus = null; const nomEspace = () => espaces.find(x => x.id === espace)?.nom || "";
const voieListe = q => "/api/conversations?espace=" + (espace || "-") + (q ? "&q=" + encodeURIComponent(q) : "");
function espacesVus(r) {
  if (!r.espaces) return; espaces = r.espaces; if (r.espace !== espace) { espace = r.espace; memo("espace", espace); } let b = $("espace"); if (invite || RAPIDE || !espaces.length && !surPc()) return b?.remove();
  if (!b) $("chercher").before(b = H("button", { type: "button", id: "espace", ariaHasPopup: "menu", onclick: () => menuEspaces(b) }));
  b.replaceChildren(ic("valise"), H("span", { textContent: nomEspace() || "Général" }), ic("fleche-bas")); b.ariaLabel = `Espace de travail : ${nomEspace() || "Général"}. Changer`; b.classList.toggle("choisi", !!espace); if (surPc() && !espacesPlus) lireEspaces();
}
const lireEspaces = async () => { espacesPlus = await plusApi("espaces_travail").then(r => r.L, () => null); lieuEspace(); };
function lieuEspace() { if (ici || lieu || !espace) return; const d = espacesPlus?.find(x => x.id === espace)?.dossier; if (d) dessinerLieu(d); }
function menuEspaces(b) {
  menuIci(b, [...[{ id: "", nom: "Général" }, ...espaces].map(x => [x.id === espace ? "coche" : "valise", x.nom, () => allerEspace(x.id)]), ...surPc() ? [null, ...espace ? [["crayon", "Régler cet espace", () => reglerEspace(espace)]] : [], ["plus", "Nouvel espace", () => reglerEspace("")]] : []]);
}
async function allerEspace(id) { if (id === espace) return; espace = id; memo("espace", id); dessinerLieu(""); neuve(); await lister(); $("texte").focus(); }
async function reglerEspace(id) {
  let r; try { r = await plusApi("espaces_travail"); } catch (x) { return etat(x.message); } const x = r.L.find(y => y.id === id) || { nom: "", consigne: "", dossier: "", memoire: [], n: 0 }; let dossier = x.dossier;
  const nom = H("input", { value: x.nom, maxLength: 40, autocomplete: "off", placeholder: "Un client, un film" }), con = H("textarea", { value: x.consigne, rows: 4, maxLength: r.maxi, placeholder: "Le ton, le contexte, ce qu'il faut toujours savoir" }), dit = H("p", { className: "erreur", role: "alert" }), ou = H("span", { className: "second" }), oter = H("button", { type: "button", textContent: "Retirer", onclick: () => { dossier = ""; voir(); } });
  const voir = () => { ou.textContent = dossier ? court(dossier) : "Aucun : tout l'ordinateur"; oter.hidden = !dossier; }, mem = H("div", {}), memoire = L => mem.replaceChildren(H("h4", { textContent: "Ce qu'il retient ici" }), L.length ? H("ul", { className: "retenu" }, ...L.map(t => H("li", {}, H("span", { textContent: t }), H("button", { type: "button", className: "rond", ariaLabel: "Oublier : " + t, onclick: async () => { if (!await sur(`Oublier « ${t} » ?`, { detail: "GUSTAVE ne s'en servira plus dans cet espace.", oui: "Oublier" })) return; try { const z = await plusApi("espaces_travail", { faire: "oublier", id, quoi: t }); memoire(z.L.find(y => y.id === id).memoire); } catch (e) { dit.textContent = e.message; } } }, ic("fermer"))))) : H("p", { className: "second", textContent: "Rien pour l'instant. Ce que tu lui dis de retenir dans cet espace n'en sort pas." }));
  const b = H("dialog", { className: "neufprojet" }, H("div", { className: "ligne" }, H("h2", { textContent: id ? "Régler cet espace" : "Nouvel espace" }), H("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => b.close() }, ic("fermer"))), H("form", { className: "corps", onsubmit: async e => {
    e.preventDefault(); dit.textContent = ""; try { const z = await plusApi("espaces_travail", { faire: id ? "changer" : "creer", id, nom: nom.value, consigne: con.value, dossier }); espacesPlus = z.L; b.close(); if (id) lister(); else { espaces.push({ id: z.id, nom: nom.value }); allerEspace(z.id); } } catch (y) { dit.textContent = y.message; }
  } }, champ("Son nom", nom), champ("Sa consigne", con, "Donnée à toutes les IA qui répondent dans cet espace."), H("div", { className: "champ" }, H("b", { textContent: "Son dossier" }), ou, H("div", { className: "paire" }, H("button", { type: "button", textContent: "Choisir un dossier", onclick: async () => { const c = await choisirDossier(dossier); if (c) { dossier = c; voir(); } } }), oter)), id ? mem : null, dit, H("div", { className: "b" }, id ? H("button", { type: "button", className: "danger", textContent: "Effacer l'espace", onclick: async () => {
    if (!await sur(`Effacer l'espace « ${x.nom} » ?`, { detail: `${x.n ? mot(x.n, "conversation revient", "conversations reviennent") + " dans Général. " : ""}Sa consigne et sa mémoire sont perdues. Le dossier reste.`, oui: "Effacer", danger: true })) return; try { espacesPlus = (await plusApi("espaces_travail", { faire: "effacer", id })).L; b.close(); espace = ""; memo("espace", ""); dessinerLieu(""); lister(); } catch (y) { dit.textContent = y.message; } } }) : H("button", { type: "button", textContent: "Annuler", onclick: () => b.close() }), H("button", { className: "fort", textContent: id ? "Garder" : "Créer" }))));
  voir(); memoire(x.memoire); b.onclose = () => b.remove(); document.body.append(b); b.showModal(); nom.focus();
}
function rangerEspace(c) {
  const dit = H("p", { className: "erreur", role: "alert" }), b = H("dialog", { className: "neufprojet" }, H("div", { className: "ligne" }, H("h2", { textContent: "Mettre dans un espace" }), H("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => b.close() }, ic("fermer"))), H("div", { className: "corps" }, dit, H("div", { className: "choix-dossier" }, ...[{ id: "", nom: "Général" }, ...espaces].filter(x => x.id !== espace).map(x => H("button", { type: "button", onclick: async () => { try { await api("/api/conversation", { id: c.id, faire: "espace", espace: x.id }); b.close(); lister(); } catch (y) { dit.textContent = y.message; } } }, ic("valise"), x.nom)))));
  b.onclose = () => b.remove(); document.body.append(b); b.showModal();
}

/* --- ce qu'il s'est dit avant de répondre --- */
const penseesVues = t => H("details", { className: "pensees" }, H("summary", { textContent: "Voir sa réflexion" }), H("div", { className: "pensees-t", tabIndex: 0 }, ...t.split(/\n{2,}/).map(p => H("p", { textContent: p }))));

/* --- surligner, dire quoi changer : le reste ne bouge pas --- */
let surligne = null; const oterSurligne = () => { $("surligne")?.remove(); surligne = null; };
function proposerPassage(x, y, texte, faire) {
  oterSurligne(); surligne = { texte }; const d = H("div", { id: "surligne", role: "dialog", ariaLabel: "Changer ce passage" }), placer = () => { const r = d.getBoundingClientRect(); d.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, x)) + "px"; d.style.top = (y + r.height + 16 > innerHeight ? Math.max(8, y - r.height - 40) : y + 8) + "px"; };
  const ouvrirForme = () => {
    const t = H("input", { type: "text", maxLength: 600, placeholder: "Plus simple, en une phrase", ariaLabel: "Ta remarque sur ce passage", autocomplete: "off" }), dit = H("p", { className: "erreur", role: "alert" }), ok = H("button", { className: "fort", textContent: "Changer" });
    const partir = async q => { if (!q.trim() || ok.disabled) return; dit.textContent = ""; for (const b of d.querySelectorAll("button,input")) b.disabled = true; ok.textContent = "Réécrit"; try { await faire(q.trim()); oterSurligne(); getSelection().removeAllRanges(); } catch (e) { for (const b of d.querySelectorAll("button,input")) b.disabled = false; ok.textContent = "Changer"; dit.textContent = e.message || "Ça n'a pas marché"; placer(); } };
    d.classList.add("ouverte"); d.replaceChildren(H("p", { className: "second cite", textContent: "« " + (texte.length > 90 ? texte.slice(0, 90) + "…" : texte) + " »" }), H("div", { className: "pastilles" }, ...["Plus court", "Plus simple", "Plus précis", "Enlève"].map(q => H("button", { type: "button", textContent: q, onclick: () => partir(q) }))), H("form", { onsubmit: e => { e.preventDefault(); partir(t.value); } }, t, ok), dit); placer(); t.focus();
  };
  d.append(H("button", { type: "button", className: "fort", onmousedown: e => e.preventDefault(), onclick: ouvrirForme }, ic("plume"), "Changer ce passage")); document.body.append(d); placer();
}
const repDe = n => (n?.nodeType === 1 ? n : n?.parentElement)?.closest("#fil > .rep");
function regarderSurligne() {
  if ($("surligne")?.classList.contains("ouverte")) return; const s = getSelection(), t = String(s).trim(), r = s.rangeCount && repDe(s.anchorNode); if (t.length < 2 || t.length > 6000 || document.querySelector("dialog[open]") || occupe || invite || RAPIDE || !r || r !== repDe(s.focusNode) || r.e?.n === undefined || r.e.voix?.[0]?.cote || s.anchorNode.parentElement.closest("pre,.pensees,.sous,.par,.chacun")) return oterSurligne();
  const b = s.getRangeAt(0).getBoundingClientRect(); proposerPassage(b.left, b.bottom, t, async q => { const z = await api("/api/conversation", { id: ici, faire: "passage", n: r.e.n, choisi: t, remarque: q }); remplacerRep(r, z); });
}
function remplacerRep(r, z) { getSelection().removeAllRanges(); oterSurligne(); const v = reponseVue({ ...r.e, texte: z.texte, retouches: z.retouches, voix: undefined }); r.replaceWith(v); v.classList.add("retouchee"); setTimeout(() => v.classList.remove("retouchee"), 1600); etat(z.neuf === undefined ? "Remis comme avant" : "Passage changé"); }
const annulerRetouche = e => e.retouches && !RAPIDE && !invite ? petit("Annuler la retouche", async ev => { const r = ev.target.closest(".rep"); try { remplacerRep(r, await api("/api/conversation", { id: ici, faire: "passage_annuler", n: e.n })); } catch (x) { etat(x.message); } }) : null;
document.addEventListener("pointerup", e => { if (!e.target.closest?.("#surligne")) setTimeout(regarderSurligne, 20); }); document.addEventListener("keyup", e => { if (e.shiftKey || e.key === "Shift") regarderSurligne(); });
document.addEventListener("keydown", e => { if (e.key === "Escape" && $("surligne")) { e.stopPropagation(); oterSurligne(); } }, true); addEventListener("scroll", () => { if (!$("surligne")?.classList.contains("ouverte")) oterSurligne(); }, true);
/* Dans une page créée : elle vit dans un cadre isolé et ne fait que dire ce qui est surligné. */
addEventListener("message", e => {
  const f = $("vicadre")?.querySelector("iframe"); if (!f || e.source !== f.contentWindow || typeof e.data?.surligne !== "string" || !vueActuelle || !surPc() || $("surligne")?.classList.contains("ouverte")) return; const t = e.data.surligne.trim().slice(0, 6000), b = f.getBoundingClientRect(), id = vueActuelle, nom = $("vititre").textContent;
  if (t.length < 2) return oterSurligne(); proposerPassage(b.left + Math.max(0, Math.min(b.width, +e.data.x || 0)), b.top + Math.max(0, Math.min(b.height, +e.data.y || 0)), t, async q => { await plusApi("visuels", { faire: "passage", id, choisi: t, remarque: q }); if (vueActuelle === id) ouvrirVisuel(id, nom); etat("Passage changé. L'ancienne version est gardée."); });
});

/* --- la fenêtre rapide écrit là où tu étais --- */
function dessinerEcrire(r) {
  let b = $("ecrirela"); const x = r.ecrire; if (!x) return b?.remove(); const k = x.ou + Object.keys(x.gestes); if (b?.dataset.k === k) return; b?.remove();
  $("regard").append(b = H("div", { id: "ecrirela", className: "pastilles", role: "group", ariaLabel: "Changer le texte surligné dans " + x.ou }, ...Object.entries(x.gestes).map(([g, n]) => H("button", { type: "button", textContent: n, title: "Le texte surligné dans « " + x.ou + " »", onclick: () => preparerEcrit({ geste: g }) })))); b.dataset.k = k;
}
async function preparerEcrit(c) {
  if (occupe) return; occuper(true); etat("Lit ce que tu as surligné"); humeurVisi("reflexion"); try { ecritPose(await api("/api/rapide", { faire: "ecrire", ...c }), c); etat(""); } catch (x) { etat(x.message); } occuper(false); humeurVisi("veille");
}
function ecritPose(r, c) {
  const t = H("textarea", { value: r.texte, rows: Math.min(9, r.texte.split("\n").length + Math.ceil(r.texte.length / 70)), ariaLabel: "Le nouveau texte. Tu peux le changer." }), dit = H("p", { className: "erreur", role: "alert" }), b = H("div", { className: "rep ecrit" }, r.pareil ? H("p", { className: "second", textContent: "Rien à changer : ton texte est bon." }) : null, t, dit, H("div", { className: "b" },
    H("button", { type: "button", textContent: "Copier", onclick: async e => { await copier(t.value); e.target.textContent = "Copié"; } }), H("button", { type: "button", textContent: "Refaire", onclick: () => { b.remove(); preparerEcrit({ ...c, texte: r.avant }); } }), H("button", { type: "button", className: "fort", textContent: r.surligne ? "Remplacer" : "Écrire", title: `Dans « ${r.ou} »`, onclick: () => ecrireLa(t.value, dit) })));
  $("fil").querySelectorAll(".ecrit").forEach(x => x.remove()); poser(b); allerBas(); b.querySelector(".fort").focus();
}
async function ecrireLa(texte, dit) { try { await api("/api/rapide", { faire: "poser", texte }); } catch (x) { dit ? dit.textContent = x.message : etat(x.message); } }
const texteNu = t => t.replace(/```\w*\n?|\*\*|__|`/g, "").replace(/^#{1,6}\s+/gm, "").replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").trim();
const ecrireSous = e => regardVu.ecrire && !oral ? H("div", { className: "sous" }, petit("Copier", ev => copier(e.texte).then(() => { ev.target.textContent = "Copié"; })), petit(`Écrire dans « ${regardVu.ecrire.ou.slice(0, 28)} »`, () => ecrireLa(texteNu(e.texte)))) : null;
