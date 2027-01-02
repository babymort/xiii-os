/* GUSTAVE Web : le tutoriel de la première ouverture, et la calibration (OP14). Application développée par Matthieu Lamotte. */

/* --- le tutoriel : des chapitres à déplier, un clic pour le passer --- */
let tutoRetour = false, tutoOuvert = null;
function chapitreTuto(c, r, refaire) {
  const d = H("details", { className: "tch", open: tutoOuvert === c.id, ontoggle: () => { if (d.open) tutoOuvert = c.id; else if (tutoOuvert === c.id) tutoOuvert = null; } }, H("summary", {}, H("span", { className: "trond" + (c.fait === c.L.length ? " fait" : "") }, c.fait === c.L.length ? ic("coche") : String(r.L.indexOf(c) + 1)), H("span", { className: "tnom" }, H("b", { textContent: c.nom }), H("small", { textContent: c.dit })), H("small", { className: "tcompte", textContent: `${c.fait} sur ${c.L.length}` }), H("span", { className: "tfleche", ariaHidden: "true" })),
    H("ul", {}, ...c.L.map(e => H("li", { className: e.fait ? "fait" : "" }, H("span", { className: "tcase", role: "img", ariaLabel: e.fait ? "Fait" : "À faire" }, e.fait ? ic("coche") : ""), H("div", {}, H("b", { textContent: e.nom }), H("p", { textContent: e.dit }), e.id === "moi" ? presenter(r, refaire) : null), e.vers ? H("button", { type: "button", className: e.fait ? "" : "fort", textContent: e.fait ? "Revoir" : e.bouton, ariaLabel: `${e.fait ? "Revoir" : e.bouton} : ${e.nom}`, onclick: () => allerTuto(e) }) : null))));
  d.setAttribute("name", "tuto"); return d;
}
function presenter(r, refaire) {
  const p = H("input", { type: "text", value: r.prenom, placeholder: "Ton prénom", ariaLabel: "Ton prénom", maxLength: 40, autocomplete: "given-name" }), v = H("input", { type: "text", value: r.ville, placeholder: "Ta ville", ariaLabel: "Ta ville", maxLength: 60, autocomplete: "address-level2" }), dit = H("small", { className: "erreur", role: "alert" });
  return H("form", { className: "tmoi", onsubmit: async e => { e.preventDefault(); try { refaire(await plusApi("tuto", { faire: "moi", prenom: p.value, ville: v.value })); } catch (x) { dit.textContent = x.message; } } }, p, v, H("button", { className: r.prenom ? "" : "fort", textContent: r.prenom ? "Changer" : "Garder" }), dit);
}
async function allerTuto(e) {
  plusApi("tuto", { faire: "vu", id: e.id }).catch(() => {}); const b = $("tuto"); tutoRetour = true; b?.close("aller");
  if (e.vers === "geste:projet") { tutoRetour = false; finirTuto("finir"); return $("neufprojet").click(); }
  await ouvrirHub(e.vers);
}
const finirTuto = f => plusApi("tuto", { faire: f }).catch(() => {});
function corpsTuto(r, refaire) {
  tutoOuvert ??= r.L.find(c => c.fait < c.L.length)?.id ?? null;
  return [H("div", { className: "tavance" }, H("progress", { max: r.total, value: r.fait, ariaLabel: "Étapes faites" }), H("small", { textContent: `${r.fait} sur ${r.total}` })), r.pret ? null : H("p", { className: "second tattend", role: "status", textContent: (r.message || "Son premier modèle arrive") + " Tu peux commencer par le reste." }), ...r.L.map(c => chapitreTuto(c, r, refaire))].filter(Boolean);
}
async function ouvrirTuto(r) {
  try { r ||= await plusApi("tuto"); } catch { return; } $("tuto")?.remove(); const corps = H("div", { className: "corps" }), refaire = n => corps.replaceChildren(...corpsTuto(n, refaire)); refaire(r);
  const b = H("dialog", { id: "tuto" }, H("div", { className: "ligne" }, H("div", {}, H("h2", { id: "tutitre", textContent: r.prenom ? `Bienvenue, ${r.prenom}` : "Bienvenue" }), H("p", { className: "second", textContent: "De quoi prendre GUSTAVE en main. Rien n'est obligatoire, et l'ordre est libre." }))), corps,
    H("div", { className: "tpied" }, H("small", { textContent: "Il reste dans Réglages, Ce PC, Tutoriel." }), H("button", { type: "button", className: r.fait === r.total ? "fort" : "", textContent: r.fait === r.total ? "Terminer" : "Passer le tuto", onclick: () => { finirTuto(r.fait === r.total ? "finir" : "passer"); b.close("fin"); } })));
  b.setAttribute("aria-labelledby", "tutitre"); b.onclose = () => { if (b.returnValue !== "aller" && b.returnValue !== "fin") finirTuto("passer"); b.remove(); }; document.body.append(b); b.showModal(); b.querySelector("details[open] summary, summary")?.focus();
}
/* La page d'état dit si c'est la première ouverture. On attend que rien d'autre ne soit ouvert. */
let tutoVu = false;
function premierTuto(e) { if (!e.tuto || tutoVu || RAPIDE || invite || !surPc() || document.querySelector("dialog[open]") || oral) return; tutoVu = true; ouvrirTuto(); }
addEventListener("DOMContentLoaded", () => $("hub").addEventListener("close", () => { if (tutoRetour) { tutoRetour = false; ouvrirTuto(); } }));
PAGES.tuto = async function (ou, x, r) {
  r ||= await plusApi("tuto"); const zone = H("div", { className: "tpage" }), refaire = n => zone.replaceChildren(...corpsTuto(n, refaire)); refaire(r); ou.replaceChildren(tete(x.nom, "Les bonnes choses à faire au début. GUSTAVE coche lui-même ce qui est fait."), zone);
  zone.addEventListener("click", () => { tutoRetour = false; });
};

/* --- la calibration --- */
PAGES.calibrage = async function (ou, x, r) {
  const g = PAGES.calibrage; clearTimeout(g.t); r ||= await plusApi("calibrage"); const refaire = n => { if (ou.isConnected && $("hub").open && hrub === "calibrage") g(ou, x, n); }, ordre = tenterPlus(async d => refaire(await plusApi("calibrage", d))), enc = r.etape === "encours", R = r.rapport || {}, fini = !enc && R.t;
  const phases = L => H("ol", { className: "cphases" }, ...L.map(p => { const la = enc && p.id === r.phase; return H("li", { className: la ? "la" : p.fait ? "fait" : "" }, H("span", { className: "trond" + (p.fait && !la ? " fait" : "") }, p.fait && !la ? ic("coche") : ""), H("div", {}, H("b", { textContent: p.nom }), H("p", { textContent: la ? r.dit || "En cours" : p.fait }))); }));
  if (enc) {
    ou.replaceChildren(tete(x.nom, "Tu peux fermer cette page, et même poser une question : GUSTAVE s'interrompt, répond, puis reprend."), H("progress", { max: 1, value: r.part, ariaLabel: "Avancement de la calibration" }), phases(r.phases), H("div", { className: "paire" }, H("button", { type: "button", textContent: "Arrêter", onclick: async () => { if (await sur("Arrêter la calibration ?", { detail: "Les réglages d'avant reviennent. Les modèles déjà téléchargés restent.", oui: "Arrêter" })) ordre({ faire: "arreter" }); } })));
    g.t = setTimeout(() => plusApi("calibrage").then(refaire, () => {}), 1500); return;
  }
  const P = r.plan, p = P.pc, V = g.choix ||= { telecharger: false, pris: null }; V.pris ||= new Set(P.L.map(y => y.id)); const manque = P.L.filter(y => !y.la), liste = H("div", { className: "cmodeles" }), bouton = H("button", { type: "button", className: "fort" }), dessiner = () => {
    const go = manque.filter(y => V.pris.has(y.id)).reduce((s, y) => s + y.go, 0); liste.hidden = !V.telecharger; bouton.textContent = V.telecharger && go ? `Calibrer, et télécharger ${poidsDit(go >= 10 ? Math.round(go) : Math.round(go * 10) / 10)}` : fini ? "Calibrer à nouveau" : "Calibrer";
  };
  liste.append(...P.L.map(y => { const c = H("input", { type: "checkbox", checked: y.la || V.pris.has(y.id), disabled: y.la, onchange: () => { c.checked ? V.pris.add(y.id) : V.pris.delete(y.id); dessiner(); } }); return H("label", { className: "coche" }, c, H("span", {}, H("b", { textContent: y.nom }), H("small", { textContent: `${y.role}. ${y.la ? "Déjà là" : poidsDit(y.go)}` }))); }));
  const mode_ = (v, n, d) => { const c = H("input", { type: "radio", name: "cmode", checked: V.telecharger === v, onchange: () => { V.telecharger = v; dessiner(); } }); return H("label", { className: "coche" }, c, H("span", {}, H("b", { textContent: n }), H("small", { textContent: d }))); };
  bouton.onclick = () => ordre({ faire: "lancer", telecharger: V.telecharger, modeles: V.telecharger ? [...V.pris] : undefined });
  ou.replaceChildren(tete(x.nom, "GUSTAVE mesure cette machine, choisit ses modèles et ses réglages, puis vérifie. S'il répond moins bien après, il remet tout comme avant."),
    H("p", { className: "cpc" }, H("b", { textContent: p.vram ? p.gpu : "Sans carte graphique à part" }), H("span", { textContent: [p.vram ? `${virgule(Math.round(p.vram))} Go sur la carte` : "", `${Math.round(p.ram)} Go de mémoire`, `${p.coeurs} cœurs`, p.libre === null ? "" : `${poidsDit(p.libre)} libres`].filter(Boolean).join(", ") })), ...p.conseils.map(t => H("p", { className: "avis", textContent: t })),
    r.etape === "rate" || r.etape === "arrete" ? H("p", { className: r.etape === "rate" ? "erreur" : "second", role: "status", textContent: r.dit }) : "",
    ...fini ? [H("h4", { textContent: `Calibré le ${new Date(R.t * 1000).toLocaleDateString("fr", { day: "numeric", month: "long" })}, en ${R.duree < 90 ? R.duree + " s" : Math.round(R.duree / 60) + " min"}` }), phases(r.phases.filter(y => y.fait))] : [],
    H("h4", { textContent: fini ? "Recommencer" : "Avec quels modèles" }), H("div", { className: "cmodes", role: "radiogroup", ariaLabel: "Avec quels modèles" }, mode_(false, "Ceux qui sont déjà là", "Cinq à vingt minutes. Le moteur de ta carte, environ 1 Go, se télécharge s'il manque."), manque.length ? mode_(true, "Ceux qui vont le mieux à ce PC", "Il les télécharge d'abord. Tu peux en retirer.") : ""), liste,
    H("div", { className: "paire" }, bouton, r.peut_revenir ? H("button", { type: "button", textContent: "Revenir aux réglages d'avant", onclick: async () => { if (await sur("Revenir aux réglages d'avant ?", { detail: "Le modèle de base et les réglages du moteur d'avant la calibration reviennent. Rien n'est effacé.", oui: "Revenir" })) ordre({ faire: "revenir" }); } }) : "")); dessiner();
};
