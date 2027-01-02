/* GUSTAVE Web, à voix haute (GU13) : on parle, il répond, et l'on enchaîne sans toucher au clavier. Chargé après plus.js et avant page.js.
   Le navigateur entend, retire l'écho de GUSTAVE et coupe les phrases ; le PC transcrit (ecoute.py) et parle (parole.py). Aucun son n'est gardé. On peut lui couper la parole.
   Dans la fenêtre rapide, « Gustave, … » arrive ici déjà entendu par le guet du PC (oreille.py). Application développée par Matthieu Lamotte. */
"use strict";
let oral = null, oralVoix = false, appelVu = 0;
const ORAL = { ouvre: "Un instant", appel: "Je t'écoute", ecoute: "Je t'écoute", entend: "Je t'écoute", transcrit: "Je transcris", pense: "Je réfléchis", parle: "Je te réponds", accord: "J'attends ton accord", coupe: "Micro coupé" };
const nuOral = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/’/g, "'").replace(/[^a-z' -]+/g, " ").replace(/\s+/g, " ").trim();
const ORAL_FIN = /^(?:(?:ok|bon|non|super|parfait|d'accord) )*(?:merci(?: beaucoup| bien)?|c'est (?:bon|tout)|au revoir|bonne nuit|a plus(?: tard)?|a demain|termine)(?: (?:merci|gustave|c'est tout|c'est bon))*$/, ORAL_TAIS = /^(?:(?:ok|non) )*(?:stop|arrete|arrete-toi|tais-toi|chut|silence|attends)(?: gustave)?$/;
/* Une phrase qui s'arrête sur « et », « de » ou « euh » n'est pas finie : il attend la suite au lieu de répondre à la moitié. Un « oui » ou un « mhm » pendant qu'il parle ne le coupe pas. */
const ORAL_OUVERTE = /(?:^| )(?:et|ou|mais|donc|car|de|du|des|le|les|un|une|que|qui|pour|avec|dans|sur|par|a|au|aux|en|je|tu|il|mon|ma|mes|ton|ta|ce|cette|parce que|quand|comme|euh|heu|hum|genre|enfin|alors)$/, ORAL_ACQUIESCE = /^(?:(?:oui|ouais|ok|okay|d'accord|mh+m*|hm+|hum|ah|oh|bien|super|voila|exactement|carrement|c'est vrai|je vois|ah bon|ah oui|haha|mdr)(?: |$))+$/;
const ORAL_PATIENCE = ["Attends, je regarde.", "Laisse-moi deux secondes.", "Hmm, je réfléchis."];
const enMain = () => surPc() || !!window.LOIN;
const surPc = () => !window.LOIN && typeof local !== "undefined" && local || typeof RAPIDE !== "undefined" && RAPIDE;

function oralEtat(n, dit) {
  const o = oral; if (!o) return; o.etat = n; $("oral").dataset.etat = n; const t = dit || ORAL[n]; if ($("oetat").textContent !== t) $("oetat").textContent = t; $("opasser").hidden = n !== "parle";
  humeurVisi({ appel: "ecoute", ecoute: "ecoute", entend: "ecoute", transcrit: "reflexion", pense: "reflexion", accord: "reflexion", parle: "parole" }[n] || "veille");
}
const oralDit = t => { $("odit").textContent = t || ""; };
/* Ce qui s'est dit, en retrait à droite de Visi : la question, puis la réponse phrase après phrase. */
function oralFil(t, moi) { const f = $("ofil"), d = f.lastElementChild; t = t.replace(/[*_#`]+/g, "").trim(); if (!t) return; if (!moi && d && !d.classList.contains("moi-oral")) d.textContent += " " + t; else { f.append(H("li", { className: moi ? "moi-oral" : "", textContent: t })); while (f.children.length > 12) f.firstChild.remove(); } f.scrollTop = f.scrollHeight; }
/* Il répondait encore : il s'arrête, et la nouvelle question part. */
async function oralLibre() { if (!occupe) return; await api("/api/arreter", { id: ici }).catch(() => {}); for (let i = 0; i < 50 && occupe; i++) await new Promise(r => setTimeout(r, 100)); }

/* --- ouvrir et fermer --- */
/* La colonne de côté reprend la conversation en cours : les derniers échanges, en petit. */
function oralDebut() { $("ofil").replaceChildren(); for (const x of [...$("fil").children].filter(x => x.matches(".moi,.rep")).slice(-10)) { const moi = x.matches(".moi"), t = (moi ? x.firstElementChild?.textContent : x.e?.texte || x.textContent || "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/\s+/g, " ").trim(); oralFil(t.length > 320 ? t.slice(0, 320).replace(/\s\S*$/, "") + "…" : t, moi); } }
async function ouvrirOral(par = {}) {
  if (oral) return; if (lecture) lecture.fin(); if (prise) prise.stop(); document.body.classList.toggle("ile", RAPIDE && !!par.appel);
  const o = oral = { vif: true, etat: "", coupe: false, avant: [], son: null, debut: 0, calme: 0, voix: 0, bruit: .004, hz: 16000, file: [], dit: "", fini: true, attend: false, options: null, appel: !!par.appel, suite: true, reste: "", coupee: "", lue: "", tours: 0, patient: -9 };
  $("oral").hidden = false; document.body.classList.add("a-voix-haute"); oralDebut(); $("ocouper").ariaPressed = "false"; oralDit(""); $("ovoix").hidden = true; oralEtat(par.appel ? "appel" : "ouvre"); oralVisi();
  if (surPc()) { const tenir = () => plusApi("oreille", { faire: "pause", duree: 9, geste: !!navigator.userActivation?.hasBeenActive }).catch(() => {}); if (!par.appel) tenir(); o.tenir = setInterval(() => { if (!(o.appel && ["appel", "ecoute", "ouvre"].includes(o.etat))) tenir(); if (o.flux && !o.coupe && o.etat === "ecoute" && Date.now() - (o.vu || Date.now()) > 3000) { o.vu = Date.now(); o.flux.getTracks().forEach(t => { t.onended = null; t.stop(); }); o.ctx?.close().catch(() => {}); o.flux = null; oralMicro(o); } }, 4000);          /* un micro qui ne donne plus rien se rouvre */ plusApi("oreille", { faire: "chauffer" }).then(r => { oralVoix = r.voix; if (oral === o) $("ovoix").hidden = r.voix || !local; }, () => {}); lireVoix(); }
  if (!par.appel) await oralMicro(o);
  if (oral === o && par.appel !== true) { if (o.vif && o.etat === "ouvre") reecouter(o); $("ofinir").focus({ preventScroll: true }); }
}
async function oralMicro(o) {
  if (o.flux) return true;
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw Error("Ce navigateur ne sait pas écouter"); const voulu = surPc() ? await plusApi("oreille").then(r => { o.suite = r.reglage.suite; const m = r.micros.find(x => x.id === r.reglage.micro); return m?.nom; }, () => null) : null;
    let c = { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true }; if (voulu) { const d = (await navigator.mediaDevices.enumerateDevices()).find(x => x.kind === "audioinput" && x.label.startsWith(voulu.slice(0, 30))); if (d) c = { ...c, deviceId: d.deviceId }; }
    let f; try { f = await navigator.mediaDevices.getUserMedia({ audio: c }); } catch (x) { throw Error(x.name === "NotFoundError" ? "Aucun micro n'est branché" : x.name === "NotAllowedError" ? "Le micro est refusé pour cette page. Autorise-le dans le navigateur, à gauche de l'adresse ou dans ses réglages." : "Le micro ne répond pas"); }
    if (oral !== o) { f.getTracks().forEach(t => t.stop()); return false; } o.flux = f; f.getTracks()[0].onended = () => { if (oral === o) fermerOral("Le micro a été débranché"); }; await oralLire(o); return true;
  } catch (x) { if (oral === o) fermerOral(x.message); return false; }
}
/* Le son arrive déjà à 16 kHz quand le navigateur sait le faire ; sinon la phrase est ramenée à cette cadence avant de partir. */
async function oralLire(o) {
  const brancher = async c => { await c.audioWorklet.addModule("/oreille.js"); c.createMediaStreamSource(o.flux).connect(o.noeud = new AudioWorkletNode(c, "oreille", { numberOfOutputs: 0 })); o.noeud.port.onmessage = e => entendre(o, e.data); };
  try { o.ctx = new AudioContext({ sampleRate: 16000 }); await brancher(o.ctx); } catch { o.ctx?.close().catch(() => {}); o.ctx = new AudioContext(); await brancher(o.ctx); }
  o.hz = o.ctx.sampleRate; await Promise.race([o.ctx.resume(), new Promise(r => setTimeout(r, 400))]);
  if (o.ctx.state !== "running" && window.MediaStreamTrackProcessor) {            /* ouverte par la voix, sans un seul clic : le navigateur retient l'autre chemin */
    o.noeud.port.onmessage = null; const l = new MediaStreamTrackProcessor({ track: o.flux.getAudioTracks()[0] }).readable.getReader();
    (async () => { let m = [], n = 0; while (oral === o) { const { value: v, done } = await l.read(); if (done) break; const x = new Float32Array(v.numberOfFrames); v.copyTo(x, { planeIndex: 0, format: "f32-planar" }); o.hz = v.sampleRate; v.close(); m.push(x); n += x.length; if (n >= o.hz * .03) { entendre(o, unir(m)); m = []; n = 0; } } l.cancel().catch(() => {}); })().catch(() => {});
  }
}
function fermerOral(dit, garder) {
  const o = oral; if (!o) return; oral = null; o.vif = false; clearTimeout(o.fin); clearTimeout(o.ouverte); clearTimeout(o.attente); clearInterval(o.tenir); oralTaire(o); o.flux?.getTracks().forEach(t => t.stop()); o.ctx?.close().catch(() => {});
  $("oral").hidden = true; document.body.classList.remove("a-voix-haute", "ile"); if (surPc()) plusApi("oreille", { faire: "reprendre" }).catch(() => {}); visiVue?.destroy(); visiVue = visi = null; logerBulles(); $("ovisi").querySelector("canvas")?.remove(); humeurVisi("veille"); if (allure) poserVisi();
  if (dit) { etat(dit); if (/refus|branch|sait pas|répond pas/.test(dit)) avertir({ titre: "Conversation à voix haute arrêtée", texte: dit, genre: "erreur", vers: "micro" }); } if (!garder) $("texte").focus();
}
async function oralVisi() {
  const o = oral; try { if (!allure && surPc()) allure = await plusApi("apparence"); const v = allure?.visi; if (!v || v.place === "non") return; await chargerVisi(); if (oral !== o) return; visiVue?.destroy(); $("visi")?.remove(); $("oeil")?.remove(); logerBulles(); const c = H("canvas", { ariaHidden: "true" }); $("ovisi").append(c); visiVue = monterVisi(c, v, { framing: v.entier === false ? "face" : "bust", target: { x: 0, y: 0 } }); visi = visiVue.moi; visiNom = ""; oralEtat(o.etat, $("oetat").textContent); } catch (x) { console.warn(x); }
}

/* --- entendre : ce qui dépasse le bruit de la pièce est une phrase ; elle finit après un silence --- */
const unir = L => { const r = new Float32Array(L.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of L) { r.set(x, i); i += x.length; } return r; };
function entendre(o, x) {
  if (oral !== o) return; o.vu = Date.now(); let s = 0; for (let i = 0; i < x.length; i++) s += x[i] * x[i]; const e = Math.sqrt(s / x.length), ms = 1000 * x.length / o.hz; o.bruit = e < o.bruit ? Math.max(5e-4, e) : Math.min(.03, o.bruit * (1 + ms / 8000));
  const parle = o.etat === "parle", libre = !o.coupe && (o.etat === "ecoute" || o.etat === "entend" || o.etat === "transcrit" || o.etat === "pense" && o.attend && !o.options || parle && !o.sourd); $("oniveau").style.transform = `scale(${libre && !parle ? 1 + Math.min(.34, Math.max(0, .22 * Math.log10(e / Math.max(.002, o.bruit)))) : 1})`;
  if (!libre) { o.avant = []; o.son = null; o.debut = 0; return; }
  const pense = o.etat === "pense", fort = e > Math.max(parle ? .02 : pense ? .01 : .0045, o.bruit * (parle ? 5 : pense ? 4 : 2.8));
  if (!o.son) {
    o.avant.push(x); if (o.avant.length * ms > 420) o.avant.shift(); o.debut = fort ? o.debut + ms : Math.max(0, o.debut - ms); if (o.debut < (parle || pense ? 260 : 110)) return;
    o.son = o.avant; o.avant = []; o.voix = o.debut; o.debut = o.calme = 0; clearTimeout(o.fin); clearTimeout(o.ouverte); if (parle || pense) o.retour = o.etat; if (parle) oralPause(o); oralEtat("entend"); return;
  }
  o.son.push(x); if (fort) { o.calme = 0; o.voix += ms; } else o.calme += ms; if (o.calme > 650 || o.son.length * ms > 50000) phraseFinie(o);
}
async function phraseFinie(o) {
  const L = o.son; o.son = null; if (o.voix < 200) return oralReprendre(o); oralEtat("transcrit");             /* une porte, un clavier : trop court pour être un mot */
  const tour = o.ecrit = (o.ecrit || Promise.resolve()).then(async () => {             /* deux bouts de phrase se transcrivent dans l'ordre où ils ont été dits */
    try {
      const dit = await transcrireSon(unir(L), o.hz); if (oral !== o) return; if (!dit) return o.son || o.reste ? oralAttendre(o) : oralReprendre(o);
      if (o.retour && !o.reste && ORAL_ACQUIESCE.test(nuOral(dit)) && !(o.retour === "parle" && o.lue.endsWith("?"))) return o.son ? undefined : oralReprendre(o);
      o.reste = o.reste ? o.reste.replace(/[\s.…,]+$/, "") + " " + dit.replace(/^\p{Lu}(?=\p{Ll}|['’ ])/u, c => c.toLowerCase()) : dit; if (o.son || tour !== o.ecrit) return;             /* la suite arrive déjà */
      if (ORAL_OUVERTE.test(nuOral(dit)) || /(?:…|\.\.\.|,)$/.test(dit)) { oralDit(`«\u00a0${o.reste}\u00a0»`); return oralAttendre(o); } oralPartir(o);
    } catch (x) { if (oral !== o) return; oralDit(x.message); o.reste = ""; oralTaire(o); o.retour = ""; reecouter(o, true); }
  });
}
function oralPartir(o) { clearTimeout(o.ouverte); const t = o.reste; o.reste = ""; const coupe = o.retour === "parle"; o.retour = ""; if (coupe) { o.coupee = o.lue; oralTaire(o); } if (t) oralRecu(o, t); else reecouter(o); }
function oralAttendre(o) { if (o.son) return; oralEtat("ecoute"); clearTimeout(o.ouverte); o.ouverte = setTimeout(() => { if (oral === o && !o.son && o.reste) oralPartir(o); }, 2200); }
/* Un bruit ou un simple « oui » : il reprend là où il en était. */
function oralReprendre(o) {
  if (o.reste) return oralAttendre(o); const r = o.retour; o.retour = ""; if (r === "parle" && o.lect?.pause) { o.lect.pause = false; oralEtat("parle"); if (o.lect.a && !o.lect.a.ended) o.lect.a.play().catch(() => o.lect.passe?.()); return; }
  if (r && o.attend) return oralEtat(o.joue ? "parle" : "pense"); reecouter(o);
}
function oralPause(o) { if (o.lect) { o.lect.pause = true; o.lect.a?.pause(); } }
/* Rien à dire depuis deux secondes et demie : un mot pour qu'on sache qu'il a entendu. Jamais deux fois de suite. */
function oralPatience(o) { clearTimeout(o.attente); if (!oralVoix || o.tours - o.patient < 3) return; o.attente = setTimeout(() => { if (oral !== o || o.etat !== "pense" || !o.attend || o.joue || o.file.length) return; o.patient = o.tours; o.file.push(o.attends = ORAL_PATIENCE[o.tours % ORAL_PATIENCE.length]); oralParler(o); }, 2500); }
async function transcrireSon(f, hz) {
  if (hz !== 16000) { const o = new OfflineAudioContext(1, Math.max(1, Math.ceil(f.length * 16000 / hz)), 16000), b = o.createBuffer(1, f.length, hz), s = o.createBufferSource(); b.copyToChannel(f, 0); s.buffer = b; s.connect(o.destination); s.start(); f = (await o.startRendering()).getChannelData(0); }
  const b = new Int16Array(f.length); for (let i = 0; i < f.length; i++) b[i] = Math.max(-1, Math.min(1, f[i])) * 32767;
  const r = await fetch(voie("/api/voix"), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: b }), d = await r.json(); if (!r.ok) throw Error(d.erreur || "Le PC ne répond pas"); return d.texte;
}
function reecouter(o, garder) {
  if (oral !== o) return; if (o.appel && !o.suite && o.repondu) return finirOral(o); if (o.appel && !o.flux && !o.coupe) { if (!garder) oralDit(""); oralEtat("ecoute"); return oralGuet(o); } if (!garder) oralDit(""); oralEtat(o.coupe ? "coupe" : "ecoute"); clearTimeout(o.fin); if (!o.coupe) o.fin = setTimeout(() => { if (oral === o && o.etat === "ecoute") finirOral(o); }, o.appel ? 12000 : 90000);          /* le micro ne reste pas ouvert pour rien */
}
/* Après « Gustave », c'est le guet du PC qui entend aussi la suite : le micro n'est jamais fermé puis rouvert, rien ne se perd. */
function oralGuet(o) { const fin = Date.now() + 13000; plusApi("oreille", { faire: "suite", duree: 12 }).then(() => { const voir = () => { if (oral !== o || o.etat !== "ecoute") return; if (Date.now() > fin && !o.parle) return finirOral(o); relireVue(); setTimeout(voir, 300); }; setTimeout(voir, 300); }, async () => { if (oral === o && await oralMicro(o)) reecouter(o); }); }
function finirOral(o) { const a = o.appel; fermerOral("", a); if (RAPIDE && a) cacher(); }

/* --- la question --- */
async function oralRecu(o, t) {
  const n = nuOral(t); oralDit(`«\u00a0${t}\u00a0»`); oralFil(t, true); if (ORAL_FIN.test(n)) return finirOral(o); if (ORAL_TAIS.test(n)) { if (occupe) api("/api/arreter", { id: ici }).catch(() => {}); return reecouter(o); }
  Object.assign(o, { file: [], dit: "", fini: false, attend: !!o.options, repondu: true, long: 0 }); o.tours++; oralEtat("pense");
  if (o.options) { const e = o.options; o.options = null; try { await conversation0("/api/choisir", { n: e.n, valeur: t }); } catch (x) { oralDit(x.message); reecouter(o, true); } return; }
  await oralLibre(); if (oral !== o) return; Object.assign(o, { file: [], dit: "", fini: false, attend: true }); oralPatience(o); const avant = $("texte").value; await envoyer(t); o.coupee = ""; if (avant && avant !== t) { $("texte").value = avant; taille(); } if (oral === o && !occupe) { oralDit($("etat").textContent); reecouter(o, true); }
}

/* --- la réponse : chaque phrase part dès qu'elle est finie, pendant que la suite s'écrit --- */
function oralVu(e) {
  const o = oral; if (!o?.attend) return;
  if (e.t === "flux") oralTexte(o, e.texte, false); else if (e.t === "reponse") oralTexte(o, e.texte, true);
  else if (e.t === "outil") { o.dit = ""; if (!o.joue) oralEtat("pense", "Je m'en occupe"); } else if (e.t === "accord") { oralTexte(o, "Il me faut ton accord. Il est à l'écran.", true); o.accord = true; } else if (e.t === "choix") { o.accord = false; Object.assign(o, { dit: "", fini: false }); if (!o.joue) oralEtat("pense"); }
  else if (e.t === "options") { o.options = e; oralTexte(o, `${e.question} ${e.options.join(", ou ")}\u00a0?`, true); } else if (e.t === "fin") { o.fini = true; o.attend = false; if (!o.joue) reecouter(o); }
}
function oralTexte(o, t, fini) {
  t = t.replace(/```[\s\S]*?(```|$)/g, "\n").replace(/\n[ \t]*(?:#+[ \t]*|\*\*)?(?:sources?|références?|liens utiles)\b[^\n]{0,24}(?:\n[\s\S]*|:[\s\S]*)?$/i, "\n").replace(/(^|\n)[ \t]*\|[^\n]*(?=\n|$)/g, "$1");          /* ni programme, ni sources, ni tableau : ils sont à l'écran */ if (!t.startsWith(o.dit)) { if (!fini) return; let i = 0; while (i < t.length && t[i] === o.dit[i]) i++; o.dit = t.slice(0, i); }
  const r = t.slice(o.dit.length); let n = fini ? r.length : 0; if (!fini) for (const m of r.matchAll(/[.!?…](?:["»)]|\s»)?\s+(?=[A-ZÀ-Ý«\d*-])|\n+/g)) n = m.index + m[0].length;
  if (n) { o.dit += r.slice(0, n); for (const x of r.slice(0, n).match(/[^.!?…\n]+(?:[.!?…]+["»)]*|\n|$)\s*/g) || []) { if (!/[\p{L}\d]/u.test(x) || o.long > 900) continue; if (o.file.length && (o.file.at(-1) + x).length < 60) o.file[o.file.length - 1] += x; else o.file.push(x); o.long += x.length; if (o.long > 900) o.file.push("La suite est à l'écran."); } }
  if (fini) { o.fini = true; o.dit = ""; } oralParler(o);
}
const sonOral = x => fetch(surPc() ? "/api/plus/parole" : voie("/api/dire"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ faire: "dire", texte: x }) }).then(async r => { if (!r.ok) throw Error((await r.json().catch(() => ({}))).erreur || "La voix ne répond pas"); return URL.createObjectURL(await r.blob()); });
async function oralParler(o) {
  if (o.joue || !o.file.length || oral !== o) return; if (!oralVoix) { o.file.forEach(x => oralFil(x)); o.file = []; if (o.fini && !occupe) reecouter(o); return; }
  o.joue = true; const L = o.lect = { vif: true, a: null }; let prete = null; const cherche = x => { const p = sonOral(x); p.catch(() => {}); return { x, p }; };
  try {
    while (oral === o && L.vif) {
      if (L.pause || o.son || o.etat === "transcrit") { await new Promise(r => setTimeout(r, 50)); continue; } const x = o.file.shift(); if (!x) { if (o.fini) break; await new Promise(r => setTimeout(r, 50)); continue; }
      const u = await (prete?.x === x ? prete : cherche(x)).p; prete = o.file[0] ? cherche(o.file[0]) : null; while ((L.pause || o.son || o.etat === "transcrit") && L.vif) await new Promise(r => setTimeout(r, 50)); if (!L.vif || oral !== o) break; o.lue = x.trim(); oralEtat("parle"); oralDit(x.replace(/[*_#`]+/g, "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").trim()); oralFil(x.replace(/\[([^\]]+)\]\([^)]*\)/g, "$1"));
      try { await jouer(u, L); } catch (y) { if (y.name !== "NotAllowedError" || !surPc()) throw y; o.sourd = true; await plusApi("parole", { faire: "dire", texte: x, ici: true }); }          /* sans clic, certains navigateurs se taisent : c'est alors le PC qui parle */
      URL.revokeObjectURL(u); if (x === o.attends) { o.attends = ""; if (L.vif && !o.file.length && o.attend && o.etat === "parle") oralEtat("pense"); }
    }
  } catch (x) { o.file = []; avertir({ titre: "GUSTAVE n'a pas pu parler", texte: x.message, genre: "erreur", vers: "voix" }); }
  if (o.lect === L) o.joue = false; if (oral === o && L.vif) { if (o.accord) oralEtat("accord"); else if (o.attend && !o.options) oralEtat("pense"); else reecouter(o); }
}
function oralTaire(o) { if (o.lect) { o.lect.vif = false; o.lect.pause = false; o.lect.a?.pause(); o.lect.passe?.(); } if (o.sourd) plusApi("parole", { faire: "taire" }).catch(() => {}); o.file = []; o.joue = false; }

/* --- « Gustave, … » : la fenêtre rapide vient de s'ouvrir toute seule --- */
async function oralAppel(r) {
  const a = r.appel; if (!a?.n) return; if (a.n !== appelVu) { appelVu = a.n; if (oral && !oral.appel) return; if (oral) { oralTaire(oral); if (a.etat !== "demande") oralEtat("appel"); } else await ouvrirOral({ appel: true }); if (oral) oral.traite = 0; }
  const o = oral; if (!o?.appel || o.traite === a.n) return; if (a.etat === "ecoute" && !o.flux) { if (o.etat !== "ecoute") { oralEtat("ecoute"); oralGuet(o); } return; } if (a.etat === "entend") return void setTimeout(relireVue, 250);
  o.traite = a.n; if (a.etat === "erreur") return finirOral(o); const t = a.texte; if (a.etat === "demande") oralDit(`«\u00a0${t}\u00a0»`); oralEtat(a.etat === "demande" ? "pense" : "ouvre"); if (surPc()) plusApi("oreille", { faire: "pause", duree: 9 }).catch(() => {});
  if (a.etat === "demande") oralRecu(o, t); else if (await oralMicro(o)) reecouter(o);
}

/* --- la page « Micro » des réglages --- */
PAGES.micro = async (ou, x, r) => {
  r ||= await plusApi("oreille"); clearTimeout(PAGES.micro.t); const g = r.reglage, refaire_ = n => PAGES.micro(ou, x, n), regler_ = tenterPlus(async d => { refaire_(await plusApi("oreille", { faire: "regler", ...d })); sousMenu(); }), la = r.ecoute[0].la, enc = r.ecoute.find(e => e.encours), essai = PAGES.micro.essai && Date.now() < PAGES.micro.essai;
  const jauge = H("div", { className: "niveau-micro", role: "meter", ariaLabel: "Volume du micro", ariaValueMin: "0", ariaValueMax: "100", ariaValueNow: String(Math.round(100 * (r.niveau || 0))) }, H("span")); jauge.firstChild.style.transform = `scaleX(${r.niveau || 0})`;
  const entendu = PAGES.micro.n0 !== undefined && r.appel.n > PAGES.micro.n0 ? r.appel.etat === "entend" ? "Entendu" : r.appel.etat === "erreur" ? "Il a cru entendre son nom, puis a vérifié : non." : r.appel.texte ? `Entendu, avec la question «\u00a0${r.appel.texte}\u00a0»` : "Entendu" : "";
  ou.replaceChildren(tete(x.nom, "Parle au lieu d'écrire. Le son est transcrit sur ce PC, puis oublié : rien n'est enregistré ni envoyé."), r.souci ? H("p", { className: "erreur", textContent: r.souci }) : "",
    la ? "" : H("div", { className: "etatia" }, H("b", { textContent: enc ? "L'écoute arrive" : "L'écoute n'est pas encore installée" }), H("p", { textContent: "57 Mo pour commencer, puis une version plus précise si ce PC a 6 Go de mémoire. Tout se fait seul." }), enc ? H("progress", { ariaLabel: "Téléchargement de l'écoute" }) : H("div", { className: "paire" }, H("button", { className: "fort", textContent: "Installer l'écoute", onclick: tenterPlus(async () => refaire_(await plusApi("oreille", { faire: "preparer" }))) }))),
    r.micros.length ? champ("Micro", choixDe([["", "Celui du système"], ...r.micros.map(m => [m.id, m.nom]), ...g.micro && !r.micros.some(m => m.id === g.micro) ? [[g.micro, g.micro.slice(0, 40) + " (débranché)"]] : []], g.micro, v => regler_({ micro: v }))) : "",
    la ? lignePlus("Essayer", essai ? entendu || (r.alerte ? r.dit : "Dis «\u00a0Gustave\u00a0», puis une question.") : "Vérifie que ce PC t'entend et reconnaît son nom.", H("button", { textContent: essai ? "Arrêter" : "Essayer", onclick: () => { if (essai) { PAGES.micro.essai = 0; refaire_(r); } else { PAGES.micro.essai = Date.now() + 60000; PAGES.micro.n0 = r.appel.n; PAGES.micro.tour(ou, x); } } })) : "", essai ? jauge : "",
    H("h4", { textContent: "L'appeler par son nom" }), lignePlus("Répondre à «\u00a0Gustave\u00a0»", g.nom ? r.dit : "«\u00a0Gustave, quelle heure est-il ?\u00a0» ouvre la fenêtre rapide et pose la question. Le micro reste alors ouvert, sur ce PC seulement.", inter(g.nom, "Répondre à « Gustave »", on => regler_({ nom: on }))), g.nom && r.alerte && !essai ? H("p", { className: "erreur", textContent: r.dit }) : "",
    ...g.nom ? [champ("Oreille", segment("Oreille", r.sens, g.sens, v => regler_({ sens: v })), { basse: "Il lui arrive de ne pas t'entendre, presque jamais de se tromper.", normale: "Le bon réglage dans la plupart des pièces.", haute: "T'entend de plus loin. Peut s'ouvrir pour un mot qui ressemble à son nom." }[g.sens]), lignePlus("Enchaîner sans redire son nom", "Après sa réponse, il t'écoute encore douze secondes.", inter(g.suite, "Enchaîner sans redire son nom", on => regler_({ suite: on })))] : [],
    H("h4", { textContent: "Au clavier" }), lignePlus("Le raccourci ouvre en écoute", "La fenêtre rapide écoute dès qu'elle s'ouvre, au lieu d'attendre que tu écrives.", inter(g.raccourci, "Le raccourci ouvre en écoute", on => regler_({ raccourci: on }))),
    ...la ? [H("h4", { textContent: "Ce qui transcrit" })] : [], ...(la ? r.ecoute : []).map(e => lignePlus(e.nom, e.id === "legere" ? "Comprend le français sur tous les PC. C'est elle aussi qui guette son nom." : e.possible ? "Plus précise, surtout dans le bruit. Prend le relais quand elle est là." : "Demande 6 Go de mémoire. Ce PC garde l'écoute légère.", e.la ? H("small", { className: "surpc", textContent: "Installée" }) : e.possible ? H("button", { textContent: e.encours ? "Arrive" : `Télécharger, ${Math.round(e.go * 1000)} Mo`, ariaLabel: "Télécharger " + e.nom, disabled: !!enc, onclick: tenterPlus(async () => refaire_(await plusApi("oreille", { faire: "preparer" }))) }) : null)),
    r.voix ? "" : lignePlus("Sa voix", "Aucune n'est installée : il te répond par écrit.", H("button", { textContent: "Choisir une voix", onclick: () => ouvrirHub("voix") })), H("p", { className: "second", textContent: "Écoute légère : Kroko, de Banafo, licence CC BY-SA. Écoute fine : Parakeet, de NVIDIA, licence CC BY." }));
  if ((enc || !la && g.nom || g.nom && ["demarre", "prepare"].includes(r.etat)) && !essai) PAGES.micro.t = setTimeout(() => { if ($("hub").open && hrub === "micro") plusApi("oreille").then(refaire_, () => {}); }, 1500);
};
PAGES.micro.tour = async (ou, x) => { if (!$("hub").open || hrub !== "micro" || Date.now() > PAGES.micro.essai) return; try { await PAGES.micro(ou, x, await plusApi("oreille", { faire: "essayer" })); } catch (y) { hdire(y.message, true); return; } if (Date.now() < PAGES.micro.essai) setTimeout(() => PAGES.micro.tour(ou, x), 300); };

function brancherOral() {
  $("ouvriroral").onclick = () => ouvrirOral(); $("ofinir").onclick = () => { const o = oral; o && (RAPIDE && o.appel ? finirOral(o) : fermerOral("")); }; $("opasser").onclick = () => { const o = oral; if (!o) return; oralTaire(o); o.fini = true; if (occupe) { o.attend = false; } reecouter(o); }; $("ovoix").onclick = () => { fermerOral("", true); ouvrirHub("voix"); };
  $("ocouper").onclick = () => { const o = oral; if (!o) return; o.coupe = !o.coupe; $("ocouper").ariaPressed = String(o.coupe); $("ocouper").ariaLabel = o.coupe ? "Rallumer le micro" : "Couper le micro"; o.flux?.getTracks().forEach(t => { t.enabled = !o.coupe; }); if (["ecoute", "entend", "coupe"].includes(o.etat)) { o.son = null; reecouter(o); } };
  addEventListener("keydown", e => { if (e.key === "Escape" && oral && !document.querySelector("dialog[open]")) { e.stopImmediatePropagation(); $("ofinir").click(); } }, true); addEventListener("pagehide", () => fermerOral("", true)); document.addEventListener("visibilitychange", () => { if (document.hidden && RAPIDE) fermerOral("", true); });
}
