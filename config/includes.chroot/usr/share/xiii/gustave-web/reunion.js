/* GUSTAVE Web : la réunion (GL16). Le micro, et le son de l'ordinateur si on veut, partent par morceaux vers l'écoute de ce PC ; seul le texte est gardé. On peut continuer à se servir de GUSTAVE pendant ce temps.
   Application développée par Matthieu Lamotte. */
let reunion = null; const chrono = s => { s = Math.floor(s); const d = n => String(n).padStart(2, "0"); return (s >= 3600 ? Math.floor(s / 3600) + ":" + d(Math.floor(s / 60) % 60) : Math.floor(s / 60)) + ":" + d(s % 60); };
const DIT_REUNION = /^\W*(?:gustave\W+)?(?:écoute|enregistre|prends? (?:des |les )?notes (?:de|pendant)|fais le compte rendu de) (?:la |cette |ma |notre )?réunion\b(?! d)/i;
async function demanderReunion() {
  if (!surPc()) return etat("Une réunion s'écoute depuis le PC où GUSTAVE est installé"); if (reunion) return etat("Une réunion est déjà en cours"); if (!navigator.mediaDevices?.getUserMedia) return etat("Ce navigateur n'a pas accès au micro"); let r; try { r = await plusApi("reunion"); } catch (x) { return etat(x.message); }
  if (!r.possible) return etat("Ce PC n'a pas assez de mémoire pour l'écoute");
  const nom = H("input", { maxLength: 80, autocomplete: "off", placeholder: "Préparation du tournage" }), ok = H("input", { type: "checkbox" }), pc = H("input", { type: "checkbox" }), dit = H("p", { className: "erreur", role: "alert" }), go = H("button", { className: "fort", textContent: "Commencer", disabled: true }); ok.onchange = () => { go.disabled = !ok.checked; };
  const vieilles = r.L.map(x => H("li", {}, H("span", {}, H("b", { textContent: x.titre }), H("small", { textContent: " Coupée avant la fin" })), petit("Écrire le compte rendu", () => { b.close(); reunion = { id: x.id, titre: x.titre, file: [], fini: true }; barreReunion(); finirReunion(); }), petit("Effacer", async e => { const l = e.target.closest("li"); if (await sur(`Effacer « ${x.titre} » ?`, { detail: "Ce qui a été dit sera perdu.", oui: "Effacer", danger: true })) { await plusApi("reunion", { faire: "jeter", id: x.id }); l.remove(); } })));
  const b = H("dialog", { className: "neufprojet" }, H("div", { className: "ligne" }, H("h2", { textContent: "Compte rendu de réunion" }), H("button", { type: "button", className: "rond", ariaLabel: "Fermer", onclick: () => b.close() }, ic("fermer"))), H("form", { className: "corps", onsubmit: async e => { e.preventDefault(); if (!ok.checked) return; go.disabled = true; dit.textContent = ""; try { await commencerReunion(nom.value, pc.checked); b.close(); } catch (x) { dit.textContent = x.message; go.disabled = false; } } },
    H("p", { className: "second", textContent: "GUSTAVE écoute, puis rend les décisions et qui fait quoi. Tout se passe sur ce PC. Le son n'est pas gardé, seulement le texte." }), champ("Son nom", nom), H("label", { className: "coche" }, pc, H("span", {}, "Prendre aussi le son de l'ordinateur", H("small", { textContent: "Pour une visio. On te demande quel écran partager : coche le son. L'image n'est pas regardée." }))), H("label", { className: "coche" }, ok, H("span", {}, "Tout le monde est d'accord", H("small", { textContent: "Demande-le à voix haute avant de commencer." }))),
    r.ecoute ? null : H("p", { className: "second", textContent: "La première fois, l'écoute se télécharge. Les premières minutes arrivent un peu après." }), vieilles.length ? H("ul", { className: "retenu" }, ...vieilles) : null, dit, H("div", { className: "b" }, H("button", { type: "button", textContent: "Annuler", onclick: () => b.close() }), go)));
  b.onclose = () => b.remove(); document.body.append(b); b.showModal(); nom.focus();
}
async function commencerReunion(titre_, avecPc) {
  const F = []; try { F.push(await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, echoCancellation: avecPc, autoGainControl: true } })); } catch (x) { throw Error(x.name === "NotFoundError" ? "Aucun micro n'est branché" : "Le micro est refusé. Autorise-le dans la barre d'adresse."); }
  try {
    if (avecPc) { const e = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true }).catch(() => { throw Error("Le son de l'ordinateur n'a pas été partagé"); }); F.push(e); if (!e.getAudioTracks().length) throw Error("L'écran est partagé sans son. Recommence en cochant le son."); e.getVideoTracks().forEach(t => { t.enabled = false; }); }
    const r = await plusApi("reunion", { faire: "commencer", titre: titre_, accord: true, espace }), R = { id: r.id, titre: r.titre, flux: F, file: [], morceau: [], n: 0, calme: 0, bruit: .01, t0: 0, lu: 0, pause: false, essais: 0 };
    try { R.ctx = new AudioContext({ sampleRate: 16000 }); await R.ctx.audioWorklet.addModule("/oreille.js"); } catch { R.ctx?.close().catch(() => {}); R.ctx = new AudioContext(); await R.ctx.audioWorklet.addModule("/oreille.js"); }
    const melange = R.ctx.createGain(); melange.channelCount = 1; melange.channelCountMode = "explicit"; for (const f of F) R.ctx.createMediaStreamSource(new MediaStream(f.getAudioTracks())).connect(melange); R.noeud = new AudioWorkletNode(R.ctx, "oreille", { numberOfOutputs: 0 }); melange.connect(R.noeud); await R.ctx.resume(); R.hz = R.ctx.sampleRate;
    R.noeud.port.onmessage = e => entendreReunion(R, e.data); F[0].getTracks()[0].onended = () => { if (reunion === R && !R.fini) { avertir({ titre: "Micro débranché", texte: "La réunion s'arrête là. Ce qui a été dit est gardé.", genre: "erreur" }); finirReunion(); } };
    reunion = R; navigator.wakeLock?.request("screen").then(v => { R.veille = v; }, () => {}); plusApi("oreille", { faire: "pause", duree: 120 }).catch(() => {}); R.tenir = setInterval(() => plusApi("oreille", { faire: "pause", duree: 120 }).catch(() => {}), 60000); barreReunion();
  } catch (x) { F.forEach(f => f.getTracks().forEach(t => t.stop())); throw x; }
}
/* On coupe dans un silence, entre quinze et quarante-cinq secondes : un mot n'est pas tranché en deux. */
function entendreReunion(R, m) {
  if (R.fini || R.pause) return; let s = 0; for (const v of m) s += v * v; s = Math.sqrt(s / m.length); R.bruit += (s - R.bruit) * (s < R.bruit ? .05 : .002); const bas = s < Math.max(.004, R.bruit * 2); R.calme = bas ? R.calme + m.length / R.hz : 0; if (!bas) R.parle = true; R.niveau = s;
  R.morceau.push(m); R.n += m.length; const d = R.n / R.hz; if (d > 45 || d > 15 && R.calme > (d > 25 ? .22 : .45)) couperReunion(R);
}
function couperReunion(R) { if (!R.n) return; const t = R.t0; R.t0 += R.n / R.hz; if (R.parle) { R.file.push({ t, fin: R.t0, son: unir(R.morceau) }); envoyerReunion(R); } R.morceau = []; R.n = 0; R.parle = false; }
async function envoyerReunion(R) {
  if (R.part) return; R.part = true;
  while (R.file.length) {
    const x = R.file[0]; try { x.texte ??= await transcrireSon(x.son, R.hz); const r = await plusApi("reunion", { faire: "ajouter", id: R.id, t: x.t, fin: x.fin, texte: x.texte }); if (x.texte) R.dernier = x.texte; R.lu = r.n; R.essais = 0; R.file.shift(); R.souci = ""; }
    catch (e) { R.souci = e.message || "L'écoute ne répond pas"; if (++R.essais > 60) { R.file.shift(); R.essais = 0; } else await new Promise(f => setTimeout(f, 5000)); }          /* l'écoute se télécharge, ou redémarre : rien n'est perdu, la suite attend */
    barreReunion();
  }
  R.part = false;
}
function barreReunion() {
  const R = reunion; let b = $("reunion"); if (!R) return b?.remove();
  if (!b) { b = H("section", { id: "reunion", ariaLabel: "Réunion en cours" }, H("i", { className: "vit", ariaHidden: "true" }), H("div", { className: "re-t" }, H("b"), H("small", { role: "status" })), H("div", { className: "re-g" }, H("button", { type: "button", className: "re-pause", onclick: () => { reunion.pause = !reunion.pause; if (reunion.pause) couperReunion(reunion); barreReunion(); } }), H("button", { type: "button", className: "fort re-fin", textContent: "Terminer", onclick: () => finirReunion() }))); $("fil").before(b); b.minuteur = setInterval(() => { if (!b.isConnected) return clearInterval(b.minuteur); const r = reunion; if (r && !r.fini) b.querySelector("b").textContent = `${r.titre}, ${chrono(r.t0 + r.n / r.hz)}`; }, 1000); }
  b.classList.toggle("en-pause", !!R.pause); b.querySelector("b").textContent = R.fini ? R.titre : `${R.titre}, ${chrono(R.t0 + R.n / R.hz)}`; b.querySelector("small").textContent = R.dit || (R.souci ? R.souci + ". Rien n'est perdu." : R.pause ? "En pause, le micro n'est pas écouté" : R.dernier ? "« " + R.dernier.slice(-90) + " »" : "J'écoute"); b.querySelector(".re-pause").textContent = R.pause ? "Reprendre" : "Pause"; b.querySelector(".re-g").hidden = !!R.fini;
}
async function finirReunion() {
  const R = reunion; if (!R || R.ecrit) return; R.ecrit = true; if (R.flux) couperReunion(R); R.fini = true; R.pause = false; clearInterval(R.tenir); R.flux?.forEach(f => f.getTracks().forEach(t => { t.onended = null; t.stop(); })); R.ctx?.close().catch(() => {}); R.veille?.release?.(); if (R.flux) plusApi("oreille", { faire: "reprendre" }).catch(() => {});
  const dire = t => { R.dit = t; barreReunion(); }; dire("Finit de transcrire"); while (R.file.length) await new Promise(f => setTimeout(f, 300));
  try {
    await plusApi("reunion", { faire: "finir", id: R.id }); let r; do { await new Promise(f => setTimeout(f, 1000)); r = await plusApi("reunion", { faire: "etat", id: R.id }); dire(r.dit || "Écrit le compte rendu"); } while (r.etat === "encours"); if (r.etat !== "fini") throw Error(r.dit || "Le compte rendu n'a pas pu être écrit");
    reunion = null; barreReunion(); await lister(); if (!ici && !occupe && !$("texte").value.trim()) ouvrir(r.fil); else avertir({ titre: "Compte rendu prêt", texte: R.titre, bouton: "Ouvrir", faire: () => ouvrir(r.fil) });
  } catch (x) { reunion = null; barreReunion(); avertir({ titre: "Réunion", texte: x.message + " Retrouve-la dans « Compte rendu de réunion ».", genre: "erreur" }); }
}
addEventListener("beforeunload", e => { if (reunion && !reunion.fini) { e.preventDefault(); e.returnValue = ""; } });
