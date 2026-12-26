/* GUSTAVE Web : Visi. Sa place à gauche de la zone de saisie, ce qu'il regarde, ses gestes, le pictogramme qui dit ce qui se passe, et ses bulles.
   Chargé avant page.js, qui fournit H, S, $ et api : ici, rien ne s'exécute avant brancherVisi(). Visi est dessiné par visi.js, de joshkim456, licence MIT. Application développée par Matthieu Lamotte. */

/* --- chaque Visi a sa propre horloge : celui de la barre et celui des réglages ne se coupent pas l'image. À l'arrêt, il ne calcule rien. --- */
const vues = new Map(); let vueNait = null;
function visiImage(f) { let v = vues.get(f); if (!v) { v = vueNait || {}; vues.set(f, v); v.f = f; } v.attente = true; battreVue(v); return v; }
function visiAnnuler(v) { if (v) { v.attente = v.actif = false; vues.delete(v.f); } }
function battreVue(v) { if (!v.actif || !v.attente || v.image) return; v.image = requestAnimationFrame(function pas(t) { v.image = 0; if (!v.actif || !v.attente) return; if (t - (v.avant || 0) < 30) { v.image = requestAnimationFrame(pas); return; } v.avant = t; v.attente = false; v.f(t); }); }
function monterVisi(toile, v, options) {
  const moi = creerVisi(v), vue = vueNait = { moi, actif: false, attente: false, image: 0 }; let m; try { m = VISI.mount(toile, moi, options); } finally { vueNait = null; }
  vue.marche = on => { if (vue.actif === !!on) return; vue.actif = !!on; battreVue(vue); }; vue.destroy = () => { arreterGeste(vue); m.destroy(); toile.getContext("webgl")?.getExtension("WEBGL_lose_context")?.loseContext(); }; return vue;
}
function chargerVisi() { return window.VISI ? Promise.resolve() : chargerVisi.p ||= new Promise((ok, non) => { document.head.append(H("script", { src: "/visi.js", onload: ok, onerror: () => non(Error("Visi n'a pas pu se charger")) })); }); }
const calme = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
const nuance = (h, vers, part) => "#" + [1, 3, 5].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * (1 - part) + vers * part).toString(16).padStart(2, "0")).join("");
/* La couleur choisie habille ses humeurs de tous les jours ; la surprise ou la colère gardent la leur, à peine teintée. */
function creerVisi(v) { const h = allure.teintes[v.teinte], l = h && [nuance(h, 255, .55), h, nuance(h, 0, .45)], c = h && { tint: h, feelings: Object.fromEntries(["calm", "neutral", "curious", "warm", "docile"].map(n => [n, l])) }; return VISI.createVisi({ figure: v.figure, ...(v.tete ? { head: v.tete } : {}), ...(v.corps ? { body: v.corps } : {}), followPointer: false, restingMood: "calm", expressiveness: v.expressif / 100, ballWhileWorking: v.boule, ...(c ? { colours: c } : {}) }); }

/* --- les états et les gestes. Un état dure tant que la chose dure ; un geste est joué une fois, puis l'état revient. --- */
const accent = (m, n, o) => { m.speak(); m.voice(0); m.accent(n, o); };
const ETATSVISI = {
  veille: ["Au repos", m => { m.idle(); m.voice(null); m.feel(null); }],
  ecoute: ["Écoute", m => { m.listen(); m.feel("curious", { over: .3 }); }],
  reflexion: ["Réfléchit", m => { m.think(); m.feel("curious"); }],
  parole: ["Parle", m => { m.speak(); m.voice(null); m.feel("warm", { over: .4 }); }],
  ecrit: ["Écrit", m => { m.speak(); m.voice(null); m.feel("warm", { over: .4, settleMotion: true }); }],
  cherche: ["Cherche", m => { m.listen(); m.feel("curious", { over: .3 }); }],
  travail: ["Travaille", m => { m.work(); m.feel("calm"); }],
  regarde: ["Lit l'écran", m => { m.listen(); m.feel("neutral"); }],
  dessine: ["Dessine", m => { m.think(); m.feel("delighted", { settleMotion: true }); }],
  code: ["Programme", m => { m.think(); m.feel("neutral"); }],
  confie: ["Passe la main", m => { m.listen(); m.feel("warm"); }],
  accord: ["Attend ta réponse", m => { m.listen(); m.feel("unsure", { settleMotion: true }); }],
  dodo: ["Dort", m => { m.idle(); m.voice(null); m.feel("docile", { over: 1.5 }); }],
};
/* [nom affiché, durée en ms, [[quand, quoi], …]] : le premier temps se voit toujours tout de suite. */
const GESTES = {
  salut: ["Salue", 2200, [[0, m => { m.feel("delighted", { over: .25 }); accent(m, "up-nod", { size: 1.6 }); }], [700, m => accent(m, "up-nod", { size: 1.3, side: "left" })]]],
  oui: ["Fait oui", 1900, [[0, m => { m.feel("warm", { over: .3 }); accent(m, "hard-nod", { size: 1.6 }); }], [650, m => accent(m, "hard-nod", { size: 1.4 })]]],
  non: ["Fait non", 2000, [[0, m => { m.feel("unsure", { over: .3 }); accent(m, "shake", { size: 1.8 }); }], [900, m => accent(m, "shake", { size: 1.4 })]]],
  rit: ["Rit", 2200, [[0, m => { m.feel("delighted", { over: .2 }); m.setSpikiness(.7); accent(m, "small-beat", { size: 2, speed: 1.6 }); }], ...[320, 640, 960, 1280].map((t, i) => [t, m => accent(m, "small-beat", { size: 2, speed: 1.6, side: i % 2 ? "left" : "right" })])]],
  surprise: ["Sursaute", 1900, [[0, m => { m.feel("startled", { over: .2 }); accent(m, "take", { size: 1.8 }); }]]],
  penche: ["Penche la tête", 1900, [[0, m => { m.feel("curious", { over: .3 }); accent(m, "tilt", { size: 1.8 }); }]]],
  approche: ["S'approche", 1900, [[0, m => { m.feel("curious", { over: .3 }); accent(m, "lean-in", { size: 2 }); }]]],
  boule: ["Se roule en boule", 3200, [[0, m => { m.feel("warm"); m.form("ball"); }], [2300, m => m.form("figure")]]],
  herisse: ["Se hérisse", 2000, [[0, m => { m.feel("startled", { over: .2 }); m.setSpikiness(1); }]]],
  danse: ["Danse", 4200, [[0, m => { m.feel("delighted", { over: .3 }); accent(m, "reverse", { size: 2, side: "left" }); }], ...[500, 1000, 1500, 2000, 2500, 3000, 3500].map((t, i) => [t, m => accent(m, i % 2 ? "reverse" : "body-lift", { size: 2, speed: 1.3, side: i % 4 < 2 ? "right" : "left" })])]],
  tour: ["Regarde autour", 3400, [[0, (m, v) => { m.feel("neutral"); m.listen(); v.regard?.(-1, 0); }], [900, (m, v) => v.regard?.(1, -.2)], [1900, (m, v) => v.regard?.(0, -1)], [2700, (m, v) => v.regard?.(0, 0)]]],
  boude: ["Boude", 2600, [[0, m => { m.feel("disdainful", { over: .3 }); accent(m, "look-away", { size: 2 }); }]]],
  triste: ["Est déçu", 2600, [[0, m => { m.feel("deflated", { over: .5 }); accent(m, "soft-nod", { size: 1.6 }); }]]],
  fache: ["S'énerve", 2200, [[0, m => { m.feel("angry", { over: .25 }); accent(m, "hard-nod", { size: 1.8 }); }], [800, m => accent(m, "hard-nod", { size: 1.4 })]]],
  doute: ["Hésite", 2400, [[0, m => { m.feel("unsure", { over: .3 }); accent(m, "tilt", { size: 1.8, side: "left" }); }], [1100, m => accent(m, "tilt", { size: 1.6, side: "right" })]]],
  calin: ["Se blottit", 2600, [[0, m => { m.feel("docile", { over: .4 }); accent(m, "soft-nod", { size: 1.8 }); }]]],
};
function arreterGeste(v) { (v.temps || []).forEach(clearTimeout); v.temps = []; if (v.geste) { v.geste = ""; try { v.moi.form("figure"); v.moi.setSpikiness(v.piquant ?? .3); } catch { } } }
/* Joue un état quelques secondes, ou un geste ; apres() remet Visi où il en était. Un nouveau clic remplace ce qui se jouait. */
function jouerVisi(v, n, apres) {
  arreterGeste(v); v.marche(true); v.piquant ??= v.moi.state.spikiness; v.geste = n; const e = ETATSVISI[n], g = GESTES[n]; if (!e && !g) return;
  if (e) { v.moi.idle(); e[1](v.moi, v); if (n === "travail") v.moi.form("ball"); } else for (const [t, f] of g[2]) { if (t) v.temps.push(setTimeout(() => f(v.moi, v), t)); else f(v.moi, v); }
  v.temps.push(setTimeout(() => { arreterGeste(v); v.regard?.(0, 0); apres(); }, e ? 3600 : g[1]));
}

/* --- les pictogrammes, au-dessus de sa tête --- */
const PICTOS = {
  reflexion: ["Il réfléchit", '<circle class="p1" cx="6" cy="12" r="2"/><circle class="p2" cx="12" cy="12" r="2"/><circle class="p3" cx="18" cy="12" r="2"/>', "points"], ecrit: ["Il écrit", '<g class="bouge"><path d="M15.5 4.5l4 4L9 19H5v-4z"/></g><path d="M12.5 20H20"/>', "plume"],
  cherche: ["Il cherche", '<g class="bouge"><circle cx="10.5" cy="10.5" r="5.5"/><path d="M15 15l5 5"/></g>', "loupe"], travail: ["Il travaille", '<g class="bouge"><circle cx="12" cy="12" r="3.2"/><path d="M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3M6 6l2.1 2.1M15.9 15.9L18 18M18 6l-2.1 2.1M8.1 15.9L6 18"/></g>', "roue"],
  ecoute: ["Il t'écoute", '<path class="b1" d="M7 9v6"/><path class="b2" d="M12 6v12"/><path class="b3" d="M17 9v6"/>', "barres"], parole: ["Il parle", '<path d="M4 10v4h3l4 3.5v-11L7 10z"/><path class="o1" d="M14.5 9.5a4 4 0 0 1 0 5"/><path class="o2" d="M17.5 7a8 8 0 0 1 0 10"/>', "ondes"],
  accord: ["Il attend ta réponse", '<g class="bouge"><path d="M9 9a3 3 0 1 1 4.2 2.8c-.8.4-1.2 1-1.2 2.2"/><path d="M12 17.6v.1"/></g>', "tete"], erreur: ["Quelque chose n'a pas marché", '<g class="bouge"><path d="M12 5.5v8"/><path d="M12 17.8v.1"/></g>', "secoue"], fini: ["C'est fait", '<path class="trace" pathLength="1" d="M5.5 12.5l4.5 4.5 8.5-9.5"/>', "coche"],
  dodo: ["Il dort", '<path class="z1" d="M5 13h5l-5 6h5"/><path class="z2" d="M13 5h5.5L13 11.500h5.5"/>', "zed"], regarde: ["Il regarde ton écran", '<g class="bouge"><path d="M3.5 12S7 6.5 12 6.5 20.5 12 20.5 12 17 17.5 12 17.5 3.5 12 3.5 12z"/><circle cx="12" cy="12" r="2.3"/></g>', "oeil"],
  dessine: ["Il dessine", '<g class="bouge"><path d="M19.5 4.500c-4 1.5-7.5 4.5-9.5 8l2 2c3.5-2 6.5-5.5 7.5-10z"/><path d="M9.5 13.500c-3 0-2.5 4-5.5 5.5 4 1 7.5 0 7.5-3.5"/></g>', "plume"], code: ["Il programme", '<path class="c1" d="M8 7l-5 5 5 5"/><path class="c2" d="M16 7l5 5-5 5"/>', "chevrons"],
  confie: ["Il passe la main à une autre IA", '<g class="bouge"><path d="M20 4.500L4 11l6 2.500L12.5 20z"/><path d="M10 13.500l4-4"/></g>', "envol"], coeur: ["Il est content", '<g class="bouge"><path d="M12 19s-7-4.3-7-9.300A3.7 3.7 0 0 1 12 7.800a3.7 3.7 0 0 1 7 1.900C19 14.7 12 19 12 19z"/></g>', "bat"], telecharge: ["Un téléchargement est en cours", '<g class="bouge"><path d="M12 4.500v9.500M8 10.500l4 4 4-4"/></g><path d="M5 19h14"/>', "tombe"],
};
function poserPicto(n) {
  const p = $("vipicto"); if (!p || p.dataset.n === (n || "")) return; p.dataset.n = n || ""; if (!n || !PICTOS[n]) { p.classList.remove("la"); return; }
  const [dit, dessin, vie] = PICTOS[n], s = new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">${dessin}</svg>`, "image/svg+xml").documentElement; p.className = "v-" + vie; p.title = dit; p.replaceChildren(s); void p.offsetWidth; p.classList.add("la");
}

/* --- ce qu'il est en train de faire, en toutes lettres au-dessus de sa tête. Le texte suit la tête, image par image ; il s'efface dès que la réponse s'écrit. --- */
const PHASES = { reflet: "Reflet", vague: "Vague", machine: "Machine à écrire", souffle: "Souffle", points: "Trois points", fixe: "Sans animation", non: "Pas de texte" };
let phaseT = 0;
function poserPhase(ou, t, style) {
  clearTimeout(phaseT); if (!t || style === "non") { ou.classList.remove("la"); ou.dataset.t = ""; return; } if (ou.dataset.t === t && ou.dataset.style === style) return; ou.dataset.t = t; ou.dataset.style = style;
  const mots_ = t.replace(/[….]+$/, ""), s = H("span", { className: "ph-" + style }); if (calme() || style === "fixe") s.textContent = mots_;
  else if (style === "vague") [...mots_].forEach((c, i) => { const l = H("i", { textContent: c === " " ? "\u00a0" : c }); l.style.animationDelay = i * 45 + "ms"; s.append(l); });
  else if (style === "machine") { let n = 0; const tape = () => { if (!s.isConnected) return; s.textContent = mots_.slice(0, ++n); if (n < mots_.length) phaseT = setTimeout(tape, 34); }; phaseT = setTimeout(tape, 0); }
  else { s.textContent = mots_; if (style === "points") s.append(H("i", { textContent: "." }), H("i", { textContent: "." }), H("i", { textContent: "." })); }
  ou.replaceChildren(s); ou.classList.add("la");
}
/* La tête tourne : le texte part du même côté, monte, descend et penche avec elle. d = [droite-gauche, haut-bas, penché], en radians. */
const tetes = new Map(); globalThis.visiTete = (moi, d) => { const e = tetes.get(moi); if (e) e.style.transform = `translate(${(d[0] * 26).toFixed(1)}px,${(-d[1] * 22).toFixed(1)}px) rotate(${(-d[2] * 34).toFixed(2)}deg)`; };
/* La phase en cours, pas la réponse : réfléchir, chercher, lire, travailler. */
function direPhase(t) { const e = $("viphase"); if (!e) return; const on = occupe && !oral && visiNom !== "ecrit" && visiNom !== "parole" && visiNom !== "accord" && t && !/^(?:écrit|prêt|attend)/i.test(t); poserPhase(e, on ? t : "", allure?.visi.phase || "reflet"); $("ecrire").classList.toggle("dit-phase", !!on); }

/* --- le Visi de la barre --- */
let visi = null, visiVue = null, visiNom = "", visiArret = 0, visiVie = 0, visiGeste = 0, allure = null, dernierSigne = 0, vuSouris = 0, ecritVu = 0;
const oeil = () => $("oeil"); let regarde = null;                       /* l'endroit qu'il regarde, dans la fenêtre */
function poserRegard(x, y) { const o = oeil(); if (o) { regarde = [x, y]; o.style.transform = `translate(${Math.round(x)}px,${Math.round(y)}px)`; } }
function regarderVers(e, dx = .5, dy = .5) { const r = e?.getBoundingClientRect(); if (r?.width) poserRegard(r.left + r.width * dx, r.top + r.height * dy); }
function regarderDevant(dx = 0, dy = 0) { const r = $("visi")?.getBoundingClientRect(); if (r?.width) poserRegard(r.left + r.width * (.5 + 1.2 * dx), r.top + r.height * (.5 + 1.2 * dy)); }
/* Où en est le curseur dans la zone de saisie : la largeur de la dernière ligne, mesurée. */
function regarderTexte() {
  const t = $("texte"), r = t.getBoundingClientRect(), s = getComputedStyle(t), c = regarderTexte.c ||= document.createElement("canvas").getContext("2d"); c.font = s.font; const l = t.value.slice(0, t.selectionEnd ?? t.value.length).split("\n").pop(), w = c.measureText(l).width, u = Math.max(40, r.width - 8);
  poserRegard(r.left + 4 + w % u, r.bottom - 14);
}
async function poserVisi() {
  const avant = visi && visiNom !== "dodo" ? visiNom : ""; visiVue?.destroy(); visiVue = visi = null; clearTimeout(visiVie); clearTimeout(visiArret); $("visi")?.remove(); $("viphase")?.remove(); $("oeil")?.remove(); const v = allure?.visi; if (!v || v.place === "non") return logerBulles();
  try {
    await chargerVisi(); const c = H("canvas", { ariaHidden: "true" }), b = H("button", { type: "button", id: "visi", ariaLabel: "Visi, le visage de GUSTAVE. Clique pour jouer avec lui", title: "Visi" }, c, H("span", { id: "vipicto", ariaHidden: "true" })), ph = H("span", { id: "viphase", className: "phase", ariaHidden: "true" }); $("visi")?.remove(); $("viphase")?.remove(); $("ecrire").prepend(b, ph); document.body.append(H("span", { id: "oeil", ariaHidden: "true" }));
    visiVue = monterVisi(c, v, { framing: "face", target: { current: oeil() } }); visi = visiVue.moi; tetes.clear(); tetes.set(visi, ph); visiVue.regard = (x, y) => regarderDevant(x, y); b.onclick = toucherVisi; b.oncontextmenu = e => { if (surPc() && !RAPIDE) { e.preventDefault(); ouvrirHub("visi"); } }; visiNom = ""; logerBulles(); regarderDevant(); humeurVisi(occupe && avant && avant !== "veille" ? avant : "veille"); if (occupe) direPhase($("etat").textContent); else if (!RAPIDE) setTimeout(() => gesteVisi("salut"), 600);          // changé en pleine réponse, le nouveau reprend ce que faisait l'ancien
  } catch (x) { console.warn(x); $("visi")?.remove(); $("oeil")?.remove(); visi = visiVue = null; logerBulles(); }
}
/* La page dit ce qui se passe : « veille », « ecoute », « reflexion »… Le même mot deux fois ne change rien. */
function humeurVisi(n) {
  if (!visi || n === visiNom) return; const avant = visiNom; visiNom = n; dernierSigne = Date.now(); clearTimeout(visiArret); clearTimeout(visiVie); arreterGeste(visiVue); visiVue.marche(true); ETATSVISI[n][1](visi, visiVue); poserPicto(PICTOS[n] ? n : ""); direPhase(occupe ? $("etat").textContent : "");
  if (n === "veille") { if (avant && avant !== "dodo") regarderDevant(); return reposer(); } if (calme()) { visiArret = setTimeout(() => visiVue?.marche(false), 900); return; }
  if (n === "ecoute") visiArret = setTimeout(() => { if (visiNom === "ecoute" && !oral) visiVue?.marche(false); }, 6000);
  if (n === "ecrit") suivreEcriture(); else if (n === "cherche" || n === "regarde") balayer(n); else if (n === "accord") regarderVers($("bulles").firstChild || $("fil").lastElementChild); else if (n === "travail" || n === "code" || n === "dessine") regarderDevant(.3, .4); else if (n === "dodo") { regarderDevant(0, .6); visiArret = setTimeout(() => visiVue?.marche(false), 3000); }
}
function suivreEcriture() { if (visiNom !== "ecrit") return; const p = brouillon?.lastElementChild; if (p) { const r = p.getBoundingClientRect(); poserRegard(r.left + r.width * (.2 + .6 * ((Date.now() / 1400) % 1)), Math.min(r.bottom - 10, innerHeight - 160)); } visiVie = setTimeout(suivreEcriture, 160); }
function balayer(n) { if (visiNom !== n) return; const t = Date.now() / 1000; regarderDevant(.9 * Math.sin(t * 1.7), n === "cherche" ? -.35 + .25 * Math.sin(t * 2.3) : -.8); visiVie = setTimeout(() => balayer(n), 120); }
/* Au repos : il s'arrête de calculer, cligne, et de temps en temps bouge un peu. Après cinq minutes, il s'endort. */
function reposer() {
  clearTimeout(visiArret); clearTimeout(visiVie); visiArret = setTimeout(() => { if (visiNom === "veille" && !visiVue?.geste) visiVue?.marche(false); }, 2500); if (calme() || document.hidden) return;
  visiVie = setTimeout(() => { if (visiNom !== "veille" || document.hidden) return; if (Date.now() - dernierSigne > 300000) return humeurVisi("dodo"); if (allure?.visi.vivant && !document.querySelector("dialog[open]") && Math.random() < .5) gesteVisi(["tour", "penche", "tour", "approche"][Math.floor(4 * Math.random())], true); else { visiVue?.marche(true); reposer(); } }, 9000 + 9000 * Math.random());
}
function reveillerVisi() { dernierSigne = Date.now(); if (visiNom === "dodo") { humeurVisi("veille"); gesteVisi("surprise", true); } }
/* Un geste par-dessus l'état du moment, avec son pictogramme si besoin. discret : seulement s'il n'a rien d'autre à faire. */
function gesteVisi(n, discret, picto) {
  if (!visi || calme() || document.hidden || discret && visiNom !== "veille") return; const la = visiNom; clearTimeout(visiVie); if (picto) poserPicto(picto);
  jouerVisi(visiVue, n, () => { if (picto) poserPicto(PICTOS[visiNom] ? visiNom : ""); const k = visiNom === la ? la : visiNom; visiNom = ""; humeurVisi(k); });
}
const MOTS_DOUX = ["Hé, ça chatouille.", "Encore ?", "Je suis réveillé, promis.", "Tu voulais me demander quelque chose ?", "D'accord, une dernière fois."];
function toucherVisi() {
  reveillerVisi(); const L = ["rit", "boule", "calin", "surprise", "danse", "herisse", "penche", "boude"], n = L[visiGeste++ % L.length]; gesteVisi(n, false, n === "calin" || n === "rit" ? "coeur" : ""); if (visiGeste % 3 === 1) bulleMot(MOTS_DOUX[Math.floor(visiGeste / 3) % MOTS_DOUX.length]);
}
/* Ce que la page écrit en haut dit aussi ce que fait Visi. */
const SIGNES = [[/internet|recherche|cherch|météo|\blis? (?:la page|le site)|wikip/i, "cherche"], [/écran|regarde (?:ta|la|l')/i, "regarde"], [/image|dessin|photo|vidéo/i, "dessine"], [/programme|code|projet|compil|fichier .*\.(?:py|js|cpp|ino)/i, "code"], [/claude|chatgpt|gemini|perplexity|réunit|met en page|confi/i, "confie"], [/réfléch|pose le problème|relis|reformule|compare/i, "reflexion"], [/accord/i, "accord"]];
function signeVisi(t, sinon) { if (!visi || !occupe) return; const s = SIGNES.find(([r]) => r.test(t || ""))?.[1] || sinon; if (s) humeurVisi(s); }

/* --- les bulles. Tout ce que GUSTAVE a à dire hors de la conversation sort de Visi ; sans lui, chaque message garde sa place d'avant. --- */
const parBulle = () => !!visi && !oral;
function logerBulles() {
  const la = !!visi; document.body.classList.toggle("avec-visi", la); let b = $("bulles"); if (!b) { $("ecrire").prepend(b = H("div", { id: "bulles" })); new ResizeObserver(mesurerBulles).observe(b); } if (la) b.prepend($("attente")); else { $("fil").before($("attente")); for (const x of [...b.children]) if (x.classList.contains("accord")) poser(x); else x.remove(); }
}
/* Le bas du fil : la fin de la réponse, avec quelques lignes d'air. La place prise par une bulle n'y compte pas : elle passe par-dessus, le texte ne bouge pas, et on peut défiler pour lire dessous. */
let hautBulles = 0; const finFil = () => { const f = $("fil"); return f.scrollHeight - f.clientHeight - hautBulles; }, enBas = () => $("fil").scrollTop > finFil() - 120, allerBas = () => { $("fil").scrollTop = Math.max(0, finFil()); };
function mesurerBulles() { const f = $("fil"), h = document.body.classList.contains("avec-visi") ? Math.round($("bulles")?.getBoundingClientRect().height || 0) : 0; if (h === hautBulles) return; hautBulles = h; f.style.setProperty("--bulles", h + "px"); }
function bulle(e) { $("bulles").append(e); $("bulles").scrollTop = 1e9; while ([...$("bulles").querySelectorAll(":scope>.message")].length > 2) $("bulles").querySelector(":scope>.message").remove(); regarderVers(e, .4); return e; }
function oterBulle(e) { e.remove(); }
/* Une autre conversation s'ouvre : les cartes de la précédente s'en vont, les messages et les accords du PC restent. */
function viderBulles() { $("bulles")?.querySelectorAll(":scope>.accord").forEach(x => x.remove()); }
/* Une carte qui attend une réponse : dans une bulle s'il y a Visi, dans le fil sinon. */
function demanderPar(e) { if (!parBulle()) return poser(e); bulle(e); humeurVisi("accord"); gesteVisi("penche", false, "accord"); return e; }
function bulleMot(t) { if (!parBulle()) return; $("bulles").querySelector(".mot")?.remove(); const m = bulle(H("p", { className: "mot", textContent: t })); setTimeout(() => { if (m.isConnected) oterBulle(m); }, 2600); }

/* --- le contour d'un bouton n'apparaît qu'au clavier --- */
function brancherVisi() {
  addEventListener("pointerdown", () => { document.documentElement.classList.add("a-la-souris"); }, true); addEventListener("keydown", e => { if (e.key === "Tab" || e.key.startsWith("Arrow") || e.key === "Escape") document.documentElement.classList.remove("a-la-souris"); }, true);
  const lent = (navigator.hardwareConcurrency || 8) <= 4; addEventListener("pointermove", e => { if (!visi || lent || calme() || !allure?.visi.suivre || visiNom !== "veille" || visiVue.geste || e.pointerType !== "mouse") return; if (e.timeStamp - vuSouris < 50) return; vuSouris = e.timeStamp; poserRegard(e.clientX, e.clientY); visiVue.marche(true); clearTimeout(visiArret); visiArret = setTimeout(() => { if (visiNom === "veille" && !visiVue?.geste) visiVue?.marche(false); }, 1500); }, { passive: true });
  document.addEventListener("visibilitychange", () => { if (!visiVue) return; if (document.hidden) { visiVue.marche(false); clearTimeout(visiVie); } else if (visiNom === "veille") reposer(); else visiVue.marche(true); });
  addEventListener("dragenter", () => { if (visi && !visiVue.geste) gesteVisi("approche", true); }, { passive: true });
  $("texte").addEventListener("input", () => { if ($("texte").value) reveillerVisi(); if (!visi || occupe && visiNom !== "ecoute") return; const n = $("texte").value.length, avant = ecritVu; ecritVu = n; if (!n) { if (avant > 40) setTimeout(() => gesteVisi("doute", true), 60); return; } if (visiNom === "ecoute") visiVue.marche(true); clearTimeout(visiArret); regarderTexte(); visiArret = setTimeout(() => { if (visiNom === "ecoute" && !oral) visiVue?.marche(false); }, 4000); });
}
