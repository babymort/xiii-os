/* GUSTAVE Web, les échanges : la demande qui s'affiche tout de suite et celles qui attendent, les fichiers rendus, qui a écrit quoi (une couleur par IA), les chiffres sous la réponse,
   la barre des IA, la dernière demande par la flèche du haut, la correction, la page de droite qu'on élargit, et ce qui se passe ailleurs, suivi en direct.
   Chargé après deroules.js, avant oral.js et page.js. Aucun texte reçu n'est interprété comme du HTML. Application développée par Matthieu Lamotte. */
"use strict";
Object.assign(TRACES, { encre: "M12 3.5s6 6.300 6 10.500a6 6 0 0 1-12 0C6 9.800 12 3.500 12 3.500zM9.500 14.500a2.500 2.500 0 0 0 2.500 2.500", telecharger: "M12 4v11M7 11l5 5 5-5M5 20h14", dossier: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z", fichier: "M6 3.500h8l4 4v13H6zM14 3.500v4h4", oeil: "M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12zM12 9.200a2.800 2.800 0 1 0 0 5.600 2.800 2.800 0 0 0 0-5.600z", orthographe: "M4 16 8.500 5 13 16M5.700 12h5.600M13 19l2.500 2.500L21 15" });
const memo = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return null; } }, nomDe = k => NOMS_IA[k] || "GUSTAVE";

/* --- la demande part : elle se voit tout de suite, même si le PC est loin --- */
const nuTexte = t => (t || "").replace(/\n?^Fichier joint : .+$/gm, "").trim(), fichiersDe = t => [...(t || "").matchAll(/^Fichier joint : (.+)$/gm)].map(m => m[1].split(/[\/\\]/).pop());
function bulleMoi(t) { const F = fichiersDe(t); return H("div", {}, nuTexte(t) || (F.length ? "" : t), F.length ? H("span", { className: "jointes" }, ...F.map(n => H("span", {}, ic("fichier"), n))) : null); }
function anticiper(t, F) { oublierAnticipe(); poser(H("div", { className: "moi part" }, bulleMoi([t, ...F.map(n => "Fichier joint : " + n)].join("\n")))); allerBas(); }
function oublierAnticipe() { $("fil").querySelectorAll(".moi.part").forEach(x => x.remove()); }

/* --- il répond déjà : maintenant, ou à la suite ? --- */
let fileL = [];
function demanderQuand(t, F) {
  $("quand")?.remove(); const partir = quand => async () => { q.querySelectorAll("button").forEach(b => { b.disabled = true; }); try { await api("/api/demander", { id: ici, texte: t, fichiers: F, quand }); q.remove(); $("texte").value = ""; joints = []; dessinerJoints(); taille(); dire_(t); if (quand === "maintenant") etat("Il s'arrête et passe à ta demande"); $("texte").focus(); } catch (x) { q.querySelectorAll("button").forEach(b => { b.disabled = false; }); etat(x.message); } };
  const q = H("div", { id: "quand", role: "group", ariaLabel: "Quand faire cette demande" }, H("p", { textContent: "GUSTAVE travaille encore. Ta nouvelle demande :" }), H("div", { className: "b" }, H("button", { type: "button", className: "fort", textContent: "La mettre à la suite", onclick: partir("suite") }), H("button", { type: "button", textContent: "La lancer maintenant", title: "La réponse en cours s'arrête. Ce qui est déjà écrit reste.", onclick: partir("maintenant") }), H("button", { type: "button", className: "discret", textContent: "Annuler", onclick: () => { q.remove(); $("texte").focus(); } })));
  $("avantsaisie").append(q); q.querySelector(".fort").focus();
}
function fileVue(L) {
  fileL = L; $("filedattente")?.remove(); if (!L.length) return; const agir = (faire, n) => async () => { try { const r = await api("/api/file", { id: ici, faire, n }); if (faire === "retirer" && !$("texte").value.trim()) { $("texte").value = nuTexte(r.texte); taille(); } } catch (x) { etat(x.message); } };
  $("avantsaisie").append(H("ol", { id: "filedattente", ariaLabel: "Demandes en attente" }, ...L.map((t, n) => H("li", {}, H("span", { textContent: t }), H("small", { textContent: n ? "ensuite" : "la prochaine" }), H("button", { type: "button", className: "lien", textContent: "Maintenant", onclick: agir("maintenant", n) }), H("button", { type: "button", className: "rond", ariaLabel: "Retirer de l'attente et la reprendre", title: "La reprendre", onclick: agir("retirer", n) }, ic("fermer"))))));
}

/* --- les fichiers d'une réponse : à voir, à garder, à ouvrir --- */
const poidsDe = n => n < 1000 ? n + " octets" : n < 1e6 ? Math.round(n / 1000) + " Ko" : virgule((n / 1e6).toFixed(1)) + " Mo";
async function prendreFichier(u, nom) { if (window.LOIN) { const r = await fetch(u); if (!r.ok) throw Error("Ce fichier n'est plus là"); return LOIN.garder(await r.blob(), nom); } H("a", { href: u, download: nom }).click(); }
function fichiersVus(e) {
  if (!e.L?.length) return; const u = (x, vue) => voie(`/api/piece?id=${ici}&n=${e.n}&k=${x.k}${vue ? "&vue" : ""}`), pousser_ = (x, faire) => plusApi("livraison", { id: ici, n: e.n, k: x.k, faire });
  const carte_ = x => {
    const vue = x.voir === "image" ? H("a", { className: "photo", target: "_blank", href: u(x, true) }, charger(H("img", { alt: x.nom }), u(x, true))) : null, essayer = f => async () => { try { await f(); } catch (y) { etat(y.message); } };
    return H("li", {}, vue, H("span", { className: "fi-nom" }, ic(x.voir === "page" ? "page" : "fichier"), H("span", {}, H("b", { textContent: x.nom, title: x.ici }), H("small", { textContent: poidsDe(x.taille) }))), H("span", { className: "fi-gestes" },
      x.voir === "page" ? H("button", { type: "button", onclick: essayer(async () => { const r = await pousser_(x, "voir"); ouvrirVisuel(r.visuel, r.titre); }) }, ic("oeil"), "Voir") : null, H("button", { type: "button", className: "fort", onclick: essayer(() => prendreFichier(u(x), x.nom)) }, ic("telecharger"), "Télécharger"),
      local && !pcId && !window.LOIN ? H("button", { type: "button", className: "rond", ariaLabel: `Ouvrir le dossier de ${x.nom}`, title: "Ouvrir son dossier", onclick: essayer(() => pousser_(x, "dossier")) }, ic("dossier")) : null));
  };
  const F = cible || $("fil"), R = [...F.querySelectorAll(".rep")].pop(); for (const c of F.querySelectorAll(".carte-page:not(.chg)")) if (e.L.some(x => x.nom === c.querySelector("b")?.textContent) && !(R && c.compareDocumentPosition(R) & 4)) c.remove();
  if (R) for (const p of R.querySelectorAll("pre")) if (p.textContent.length > 160 && !p.closest("details")) { const d = H("details", { className: "voircode" }, H("summary", { textContent: "Voir le code" })); p.replaceWith(d); d.append(p); }          /* le fichier est là, son texte n'encombre plus la réponse */
  poser(H("ul", { className: "livres", ariaLabel: "Fichiers de la réponse" }, ...e.L.map(carte_)));
}

/* --- en petit, sous la réponse --- */
const dureeDe = s => s < 60 ? virgule(s < 10 ? s.toFixed(1) : String(Math.round(s))) + " s" : `${Math.floor(s / 60)} min ${String(Math.round(s % 60)).padStart(2, "0")} s`, millier = n => n.toLocaleString("fr-FR");
function mesureVue(e) {
  const P = [], qui = [...new Set(e.par.map(x => nomDe(x.ia) + (x.modele ? ` (${x.modele})` : "")))]; if (qui.length) P.push(qui.join(", ")); if (e.skills?.length) P.push("compétences : " + e.skills.join(", ")); if (e.out) P.push(`${e.exact ? "" : "environ "}${millier(e.out)} jetons écrits` + (e.in ? `, ${millier(e.in)} lus` : "")); if (e.v) P.push(virgule(String(e.v)) + " jetons par seconde"); P.push(dureeDe(e.s)); if (e.memoire >= 50) P.push(`mémoire de la conversation remplie à ${e.memoire} %`);
  if (qui.length) [...(cible || $("fil")).querySelectorAll(".rep")].pop()?.querySelector(":scope>.par")?.remove();
  poser(H("p", { className: "mesure-rep", textContent: P.join(" · ") }));
}

/* --- qui a écrit quoi : une couleur par IA --- */
let encres = memo("encres") === "1";
const trigrammes = t => { const M = plat_(t).split(/[^a-z0-9]+/).filter(Boolean), s = new Set(); for (let i = 0; i < M.length - 1; i++) s.add(M[i] + " " + M[i + 1]); if (M.length === 1) s.add(M[0]); return s; }, plat_ = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
function colorer(v, e) {
  const seul = e.par && e.par !== "hybride" && e.par !== "agent" ? e.par : "gustave", V = (e.voix || []).map(x => [x.par || "gustave", trigrammes(x.texte)]);
  const de = t => { if (V.length < 2) return V[0]?.[0] || seul; const s = trigrammes(t); let m = 0, q = ""; for (const [k, S_] of V) { let n = 0; for (const g of s) if (S_.has(g)) n++; const x = n / (s.size || 1); if (x > m) { m = x; q = k; } } return m >= .34 ? q : ""; };
  for (const b of v.querySelectorAll("p:not(.par),li,td,h3,h4,blockquote")) { if (b.closest(".chacun,.sous")) continue; const T = [], w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT, n => n.parentElement.closest("p,li,td,h3,h4,blockquote") === b && !n.parentElement.closest("code,button") ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT); while (w.nextNode()) T.push(w.currentNode); const tout = b.textContent; if (!tout.trim()) continue;
    for (const n of T) { const P = n.data.match(/[^.!?…]+(?:[.!?…]+\s*|$)|[.!?…]+\s*/g) || [n.data]; n.replaceWith(...P.map(p => { const s = H("span", { className: "encre", textContent: p }); s.dataset.ia = p.trim().split(/\s+/).length < 4 ? de(tout) : de(p); return s; })); } }
}
function legendeEncres() { const L = [...new Set([...$("fil").querySelectorAll(".encre")].map(x => x.dataset.ia).filter(Boolean))]; $("legende-encres")?.remove(); if (!encres || !L.length) return; $("fil").before(H("p", { id: "legende-encres" }, ...L.map(k => { const s = H("span", {}, H("i"), nomDe(k)); s.dataset.ia = k; return s; }), $("fil").querySelector(".encre[data-ia='']") ? H("span", { textContent: "En noir : écrit à plusieurs" }) : null)); }
function basculerEncres(on = !encres) { encres = on; memo("encres", on ? "1" : ""); document.body.classList.toggle("encres", on); $("encrer").ariaPressed = String(on); $("encrer").title = $("encrer").ariaLabel = on ? "Remettre le texte en noir" : "Montrer quelle IA a écrit chaque phrase"; if (on) for (const v of $("fil").querySelectorAll(".rep:not(.encree)")) if (v.e) { v.classList.add("encree"); colorer(v, v.e); } legendeEncres(); }

/* --- la barre des IA, sous une réponse --- */
function barreIA(e, ancre) {
  const deja = document.querySelector(".barre-ia"); if (deja) { const meme = deja.ancre === ancre; deja.fermer(); if (meme) return; }
  const L = mode.equipe.liste.filter(x => x.id !== (e.par || "gustave")), b = H("div", { className: "barre-ia", role: "menu", ariaLabel: "Refaire avec une autre IA" }, ...L.map(x => { const n = H("button", { type: "button", role: "menuitem", title: x.nom, ariaLabel: "Refaire avec " + x.nom, onclick: () => { b.fermer(); refaireSous(ancre, x.id); } }, logoIA(x.id), H("span", { textContent: x.nom })); return n; }));
  const dehors = v => { if (!b.contains(v.target) && v.target !== ancre) b.fermer(); }, touche = v => { if (v.key === "Escape") { b.fermer(); ancre.focus(); } }; b.ancre = ancre; b.fermer = () => { b.remove(); ancre.ariaExpanded = "false"; document.removeEventListener("pointerdown", dehors, true); document.removeEventListener("keydown", touche, true); }; ancre.ariaExpanded = "true"; ancre.closest(".sous").after(b); document.addEventListener("pointerdown", dehors, true); document.addEventListener("keydown", touche, true); b.firstChild?.focus({ preventScroll: true });
}

/* --- l'IA qui travaille, sous Visi --- */
function iaVues(L) { let b = $("vi-ia"); if (!L.length || !$("visi")) return b?.remove(); b ||= $("visi").appendChild(H("span", { id: "vi-ia" })); b.replaceChildren(...L.slice(0, 4).map(k => logoIA(k, "petit"))); b.title = L.map(nomDe).join(", "); b.role = "img"; b.ariaLabel = b.title + (L.length > 1 ? " travaillent" : " travaille"); }

/* --- la dernière demande, comme dans un terminal --- */
let rang = -1, brouillonTexte = "";
const dites = () => { try { return JSON.parse(memo("dites") || "[]"); } catch { return []; } }, dire_ = t => { t = nuTexte(t); rang = -1; if (!t || mode.prive || t.length > 4000) return; memo("dites", JSON.stringify([t, ...dites().filter(x => x !== t)].slice(0, 40))); };
function remonterDites(e) {
  const t = $("texte"), haut = e.key === "ArrowUp"; if (!haut && e.key !== "ArrowDown" || e.shiftKey || e.ctrlKey || e.altKey || e.metaKey || e.isComposing) return false; if (rang < 0 && (!haut || t.value)) return false; if (rang >= 0 && t.value !== brouillonTexte) { rang = -1; return false; }
  const ici_ = [...$("fil").querySelectorAll(".moi:not(.part)>div:first-child")].map(x => x.firstChild?.textContent || "").reverse(), L = [...new Set([...ici_, ...dites()].filter(Boolean))]; if (!L.length) return false; e.preventDefault(); rang = Math.max(-1, Math.min(L.length - 1, rang + (haut ? 1 : -1))); t.value = brouillonTexte = rang < 0 ? "" : L[rang]; if (rang < 0) rang = -1; taille(); t.setSelectionRange(t.value.length, t.value.length); return true;
}

/* --- la correction : ce qu'il propose se lit avant d'être pris --- */
async function corriger_() {
  const t = $("texte").value; if (t.trim().length < 4) return; $("correction")?.remove(); $("corriger").disabled = true; etat("Relit ta demande"); let r;
  try { r = await plusApi("orthographe", { texte: t }); } catch (x) { return etat(x.message); } finally { $("corriger").disabled = false; } etat(""); if ($("texte").value !== t) return; if (!r.changements) return etat("Aucune faute trouvée");
  const b = H("div", { id: "correction", role: "group", ariaLabel: "Correction proposée" }, H("p", {}, ...r.morceaux.map(([k, x]) => k === "=" ? x : H(k === "+" ? "ins" : "del", { textContent: x }))), H("div", { className: "b" }, H("button", { type: "button", className: "fort", textContent: r.changements > 1 ? `Prendre les ${r.changements} corrections` : "Prendre la correction", onclick: () => { $("texte").value = r.texte; b.remove(); taille(); $("texte").focus(); } }), H("button", { type: "button", className: "discret", textContent: "Garder mon texte", onclick: () => { b.remove(); $("texte").focus(); } }))); $("avantsaisie").append(b); b.querySelector(".fort").focus();
}

/* --- la page de droite s'élargit --- */
function largeurVisuel() {
  const p = parseFloat(memo("droite")); if (p) document.documentElement.style.setProperty("--droite", p + "%");
  for (const id of ["visuel", "feuille"]) {
    const g = H("div", { className: "elargir", role: "separator", tabIndex: 0, ariaLabel: "Largeur de la page de droite", title: "Glisser pour changer la largeur" }), poser_ = x => { x = Math.max(22, Math.min(74, x)); document.documentElement.style.setProperty("--droite", x + "%"); g.ariaValueNow = String(Math.round(x)); memo("droite", x.toFixed(1)); }; $(id).prepend(g); g.ariaOrientation = "vertical";
    g.onpointerdown = e => { e.preventDefault(); g.setPointerCapture(e.pointerId); document.body.classList.add("elargit"); g.onpointermove = v => poser_(100 * (innerWidth - v.clientX) / innerWidth); g.onpointerup = g.onpointercancel = () => { g.onpointermove = null; document.body.classList.remove("elargit"); }; };
    g.ondblclick = () => { document.documentElement.style.removeProperty("--droite"); memo("droite", ""); }; g.onkeydown = e => { const d = { ArrowLeft: 3, ArrowRight: -3 }[e.key]; if (d) { e.preventDefault(); poser_(100 * $(id).offsetWidth / innerWidth + d); } };
  }
}

/* --- toucher à côté ferme une fenêtre, sauf si quelque chose y est écrit et pas gardé --- */
const entamee = d => [...d.querySelectorAll("textarea,input:not([type=checkbox],[type=radio],[type=search],[type=file],[type=range])")].some(x => x.value.trim() && x.value !== x.defaultValue && x.offsetParent && !x.dataset.sans);
let versDehors = null;
document.addEventListener("pointerdown", e => { const d = e.target; versDehors = null; if (d.tagName !== "DIALOG" || !d.open) return; const r = d.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) versDehors = d; });
document.addEventListener("click", e => { const d = versDehors; versDehors = null; if (!d || e.target !== d || !d.open) return; if (entamee(d)) return d.querySelector("textarea,input")?.focus(); d.dispatchEvent(new Event("cancel", { cancelable: true })) && d.close(); });

/* --- ce qui se passe ailleurs : une demande partie du téléphone, une réponse finie sur le PC --- */
let nVu = -1, dormeur = 0;
async function guetter() {
  clearTimeout(dormeur); dormeur = setTimeout(guetter, window.LOIN ? 6000 : 2500); if (document.hidden || !ici || occupe || RAPIDE || $("tout").hidden || mode.prive || invite) return; const id = ici; let r; try { r = await api("/api/bouge?id=" + id); } catch { return; } if (id !== ici || occupe || !r) return;
  if (r.occupe) { nVu = -1; return reprendreIci(id); } if (nVu >= 0 && r.n !== nVu) { nVu = r.n; return reprendreIci(id); } nVu = r.n; if (r.titre && r.titre !== titre) { titre = r.titre; lister(); } notesVues(r.notes || []);
}
/* Visi laisse un mot quand il apprend quelque chose, ou quand il remarque une habitude. */
const notesLues = new Set();
function notesVues(L) {
  for (const e of L) {
    if (notesLues.has(e.n)) continue; notesLues.add(e.n); const cid = ici, fini = () => { b.remove(); plusApi("lecons", { faire: "vue", conversation: cid, n: e.n }).catch(() => {}); };
    const G_ = e.genre === "lecon" ? [H("button", { textContent: "Oublier", onclick: async () => { fini(); try { await plusApi("lecons", { faire: "oublier", id: e.id }); etat("Oublié"); } catch (x) { etat(x.message); } } }), H("button", { className: "contour", textContent: "Corriger", onclick: () => { fini(); ouvrirHub("lecons"); } }), H("button", { className: "fort", textContent: "D'accord", onclick: fini })]
      : e.genre === "habitude" ? [H("button", { textContent: "Non merci", onclick: fini }), H("button", { className: "fort", textContent: "Programmer", onclick: () => { fini(); envoyer(e.demande); } })] : [H("button", { className: "fort", textContent: "D'accord", onclick: fini })];
    const b = demanderPar(H("div", { className: "accord apprend" }, H("div", {}, H("b", { textContent: e.titre }), H("p", { className: "second", textContent: e.texte })), H("div", { className: "b" }, ...G_.slice(window.LOIN && e.genre === "lecon" ? 2 : 0))));
  }
}
async function reprendreIci(id) { const t = $("texte").value, b = enBas(); await ouvrir(id); if (t) { $("texte").value = t; taille(); } if (b) allerBas(); lister(); }

/* --- arrêter ne se fait pas par accident --- */
let depuisQuand = 0;
async function arreterDemande() { const long = Date.now() - depuisQuand > 20000; if ((enProjet() || long || fileL.length) && !await sur("Arrêter ce travail ?", { detail: (enProjet() ? "L'étape en cours reste à faire. " : "") + (fileL.length ? `${mot(fileL.length, "demande en attente sera retirée", "demandes en attente seront retirées")}. ` : "") + "Ce qui est déjà écrit dans tes fichiers y reste.", oui: "Arrêter", danger: true })) return; if (occupe) api("/api/arreter", { id: ici }).catch(x => etat(x.message)); }
/* Un texte commencé attend dans sa conversation. */
const gardeTexte = () => { const k = "ecrit:" + (ici || ""), t = $("texte").value; try { t.trim() && !mode.prive ? sessionStorage.setItem(k, t) : sessionStorage.removeItem(k); } catch { } }, rendreTexte = () => { try { $("texte").value = sessionStorage.getItem("ecrit:" + (ici || "")) || ""; } catch { } rang = -1; taille(); };

/* --- choisir un dossier en se promenant --- */
function choisirDossier(depart = "") {
  return new Promise(fini => {
    let v = null, r = null; const dit = H("p", { className: "second" }), mal = H("p", { className: "erreur", role: "alert" }), L = H("div", { className: "lignes" }), haut = H("button", { type: "button", textContent: "Dossier au-dessus", onclick: () => aller_(v.parent) }), va = H("button", { type: "button", className: "fort", onclick: () => { r = v.chemin; d.close(); } }), neuf = H("input", { maxLength: 60, placeholder: "Nouveau dossier ici", ariaLabel: "Nom d'un nouveau dossier", autocomplete: "off" });
    const aller_ = async ou => { mal.textContent = ""; try { v = await api("/api/dossiers" + (ou ? "?d=" + encodeURIComponent(ou) : "")); } catch (x) { mal.textContent = x.message; if (ou && !v) return aller_(""); return; } const D = v.racines || v.dossiers.map(n => ({ nom: n, chemin: v.chemin.replace(/[\/\\]$/, "") + "/" + n })); haut.hidden = va.hidden = creer.hidden = !!v.racines; dit.textContent = v.racines ? "Où veux-tu le ranger ?" : v.chemin; va.textContent = v.racines ? "" : `Choisir « ${v.nom} »`; L.replaceChildren(...D.map(x => H("button", { type: "button", onclick: () => aller_(x.chemin) }, ic("dossier"), x.nom)), ...D.length ? [] : [H("p", { className: "second", textContent: "Pas de sous-dossier." })]); L.scrollTop = 0; };
    const creer = H("form", { className: "paire", onsubmit: e => { e.preventDefault(); const n = neuf.value.trim().replace(/[\\/:*?"<>|]/g, " ").trim(); if (n) { r = v.chemin.replace(/[\/\\]$/, "") + "/" + n; d.close(); } } }, neuf, H("button", { textContent: "Créer et choisir" }));
    const d = H("dialog", { className: "neufprojet choixdossier" }, H("div", { className: "ligne" }, H("h2", { textContent: "Choisir un dossier" }), H("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => d.close() }, ic("fermer"))), H("div", { className: "corps" }, dit, mal, L, creer, H("div", { className: "b" }, haut, va))); d.onclose = () => { d.remove(); fini(r); }; document.body.append(d); d.showModal(); aller_(depart);
  });
}

/* --- la caméra : elle s'allume pour une photo, et s'éteint aussitôt. Rien n'est filmé. --- */
const CAMERA = /\b(?:camera|webcam)\b.{0,40}\b(?:vois|voir|regarde|montre|dis|c'est)|\b(?:regarde|vois|montre|qu'est-ce que|c'est quoi|lis|identifie|reconnais).{0,40}\b(?:camera|webcam|que je (?:tiens|te montre)|dans (?:ma|mes) mains?)\b/, CAMERA_ORAL = /\b(?:regarde (?:ca|ce que|cet?|moi)|tu (?:vois|me vois)|qu'est-ce que tu vois|c'est quoi (?:ca|ce truc|cet objet))\b/;
async function photoCamera(seule) {
  if (!navigator.mediaDevices?.getUserMedia) throw Error("Ce navigateur n'a pas accès à la caméra"); let f; try { f = await navigator.mediaDevices.getUserMedia({ video: { facingMode: window.LOIN ? "environment" : "user", width: { ideal: 1600 }, height: { ideal: 1200 } } }); } catch (x) { throw Error(x.name === "NotFoundError" ? "Aucune caméra n'est branchée" : x.name === "NotAllowedError" ? "La caméra est refusée pour cette page. Autorise-la dans le navigateur." : "La caméra ne répond pas. Un autre programme s'en sert peut-être."); }
  const v = H("video", { autoplay: true, muted: true, playsInline: true }), eteindre = () => f.getTracks().forEach(t => t.stop()); v.srcObject = f; let d;
  try {
    const prendre = async () => { const c = H("canvas", { width: v.videoWidth, height: v.videoHeight }); c.getContext("2d").drawImage(v, 0, 0); const b = await new Promise(r => c.toBlob(r, "image/jpeg", .88)), h = new Date(); return new File([b], `camera-${[h.getHours(), h.getMinutes(), h.getSeconds()].map(n => String(n).padStart(2, "0")).join("")}.jpg`, { type: "image/jpeg" }); };
    await new Promise((ok, non) => { v.onloadedmetadata = ok; setTimeout(() => non(Error("La caméra ne donne pas d'image")), 8000); });
    d = H("dialog", { className: "neufprojet camera", ariaLabel: "La caméra" }, v, H("div", { className: "b" }, seule ? H("p", { className: "second", textContent: "GUSTAVE regarde" }) : null)); document.body.append(d); d.showModal(); await v.play().catch(() => {});
    if (seule) { await new Promise(r => setTimeout(r, 1100)); return await prendre(); }          /* le temps que l'image s'éclaire */
    return await new Promise(ok => { d.onclose = () => ok(null); d.querySelector(".b").append(H("button", { type: "button", textContent: "Annuler", onclick: () => d.close() }), H("button", { type: "button", className: "fort", textContent: "Prendre la photo", onclick: async () => { const p = await prendre(); d.onclose = null; ok(p); } })); });
  } finally { eteindre(); d?.remove(); }
}
/* « C'est quoi ce que je tiens ? » : la photo part avec la question. */
async function avecCamera(t) {
  const n = t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/’/g, "'"); if (joints.length || occupe || invite || !(CAMERA.test(n) || oral && CAMERA_ORAL.test(n))) return t;
  let f; try { f = await photoCamera(true); } catch (x) { etat(x.message); return t; } await joindre(f); const j = joints.at(-1); if (RAPIDE && j?.chemin) { joints = []; dessinerJoints(); return `${t}\nFichier joint : ${j.chemin}`; } return t;
}
function brancherEchange() {
  $("camera").hidden = !navigator.mediaDevices?.getUserMedia; $("camera").onclick = async () => { try { const f = await photoCamera(); if (f) { await joindre(f); $("texte").focus(); } } catch (x) { etat(x.message); } };
  $("encrer").onclick = () => basculerEncres(); basculerEncres(encres); largeurVisuel(); $("corriger").onclick = corriger_; $("texte").spellcheck = true; $("texte").lang = "fr"; $("texte").addEventListener("input", () => { gardeTexte(); $("correction")?.remove(); }); guetter();
  addEventListener("beforeunload", e => { if (occupe && !window.LOIN && !local) e.preventDefault(); });
}
