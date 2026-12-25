/**
 * GUSTAVE · Relais personnel, dans ton propre compte Google (script Google Apps Script)
 * À coller dans : Google Sheets › Extensions › Apps Script. GUSTAVE te guide pas à pas.
 * Ce script n'agit QUE sur ce classeur (@OnlyCurrentDoc) : il n'a accès à rien d'autre dans ton Drive, ni à tes mails.
 * Il garde et transmet des messages déjà chiffrés par tes appareils. La clé n'est écrite ici que si tu le choisis (onglet « Nouveau PC »).
 * Pour tout couper : Déployer › Gérer les déploiements › Archiver.
 * Application développée par Matthieu Lamotte.
 *
 * @OnlyCurrentDoc
 */
var VERSION = 1, PORTE = '@PORTE@';          // l'empreinte de la clé de tes PC : la clé elle-même n'est jamais écrite ici
var MORCEAU = 45000, JOURS = 3, T_COFFRE = '_coffre', T_COURRIER = '_courrier';

/** ▶️ À exécuter une fois, pour que Google demande ton autorisation. */
function installer() {
  feuille_(T_COFFRE, ['clé', 'révision', 'quand', 'taille', 'données…']); feuille_(T_COURRIER, ['numéro', 'pour', 'quand', 'taille', 'données…']);
  var r = feuille_('Lisez-moi', ['GUSTAVE · Relais personnel']);
  r.getRange(2, 1, 3, 1).setValues([['Ce classeur relie tes PC et ton téléphone. GUSTAVE le remplit tout seul, avec des données chiffrées.'], ['Ne modifie pas les onglets « _coffre » et « _courrier ».'], ['Pour couper l\'accès : Extensions › Apps Script › Déployer › Gérer les déploiements › Archiver.']]);
  return 'Installation terminée. Reviens dans GUSTAVE.';
}

function doGet() {
  var p = lire_('page'), h = p ? p.d : '<p style="font:16px sans-serif;padding:24px">Le relais marche. Ouvre GUSTAVE sur ton PC pour finir le réglage.</p>';
  return HtmlService.createHtmlOutput(h).setTitle('GUSTAVE').addMetaTag('viewport', 'width=device-width, initial-scale=1, viewport-fit=cover').setFaviconUrl('https://raw.githubusercontent.com/babymort/suite-xiii/beta/gustave/poste/partage/gustave-web/icone.png');
}
function doPost(e) { return ContentService.createTextOutput(demande(e && e.postData ? e.postData.contents : '')).setMimeType(ContentService.MimeType.JSON); }

/** Le seul point d'entrée, pour les PC comme pour la page du téléphone. Texte JSON en entrée et en sortie. */
function demande(t) {
  try { return JSON.stringify(traiter_(JSON.parse(t))); } catch (x) { return JSON.stringify({ ok: false, err: 'script', msg: String(x && x.message || x).slice(0, 200) }); }
}

function qui_(jeton) {
  var h = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(jeton || ''), Utilities.Charset.UTF_8).map(function (b) { return ('0' + (b & 255).toString(16)).slice(-2); }).join('');
  if (h === PORTE) return { pc: true };
  var T = JSON.parse(PropertiesService.getScriptProperties().getProperty('telephones') || '{}'); return T[h] ? { tel: T[h] } : null;
}

function traiter_(p) {
  var q = qui_(p.j), C = CacheService.getScriptCache(); if (!q) return { ok: false, err: 'cle' };
  if (p.a === 'bonjour') return { ok: true, v: VERSION, pc: !!q.pc, t: Date.now() };
  if (p.a === 'relever') { // le courrier arrivé depuis le numéro « depuis », et ce qui a changé dans le coffre
    if (!nom_(p.boite) || (q.tel && p.boite !== 'tel-' + q.tel)) return { ok: false, err: 'droit' };
    if (q.pc) { C.put('vu-' + p.boite, String(Date.now()), 21600); }
    var R = { ok: true, t: Date.now(), n: Number(p.depuis) || 0, L: [] }, haut = C.get('n-' + p.boite);
    if (haut === null || Number(haut) > R.n) { var L = courrier_(p.boite, R.n); R.L = L.L; R.n = Math.max(R.n, L.n); if (!L.reste) C.put('n-' + p.boite, String(L.haut), 21600); R.reste = L.reste; }
    if (q.pc) R.rev = Number(PropertiesService.getScriptProperties().getProperty('rev')) || 0;
    if (q.tel) { R.pcs = {}; JSON.parse(PropertiesService.getScriptProperties().getProperty('pcs') || '[]').forEach(function (i) { var v = C.get('vu-' + i); R.pcs[i] = v ? Math.round((Date.now() - Number(v)) / 1000) : null; }); }
    return R;
  }
  if (p.a === 'poster') {
    if (!nom_(p.vers) || typeof p.d !== 'string' || p.d.length > 9e6 || (q.tel && !/^pc-/.test(p.vers))) return { ok: false, err: 'droit' };
    return seul_(function () {
      var P = PropertiesService.getScriptProperties(), n = (Number(P.getProperty('n')) || 0) + 1, F = feuille_(T_COURRIER, ['numéro', 'pour', 'quand', 'taille', 'données…']);
      P.setProperty('n', String(n)); ligne_(F, F.getLastRow() + 1, [n, p.vers, Date.now(), p.d.length], p.d); C.put('n-' + p.vers, String(n), 21600); if (n % 50 === 0) menage_(F); return { ok: true, n: n };
    });
  }
  if (!q.pc) return { ok: false, err: 'droit' };
  if (p.a === 'index') return { ok: true, L: index_().filter(function (x) { return x[1] > (Number(p.depuis) || 0); }), rev: Number(PropertiesService.getScriptProperties().getProperty('rev')) || 0 };
  if (p.a === 'lire') { var r = {}, total = 0; (p.cles || []).slice(0, 200).forEach(function (c) { if (total > 8e6) return; var x = lire_(c); if (x) { r[c] = x; total += x.d.length; } }); return { ok: true, r: r }; }
  if (p.a === 'ecrire') return seul_(function () { return { ok: true, L: (p.L || []).slice(0, 200).map(ecrire_) }; });
  if (p.a === 'inscrire') { // un PC s'annonce
    if (!nom_(p.boite) || !/^pc-/.test(p.boite)) return { ok: false, err: 'droit' };
    return seul_(function () { var P = PropertiesService.getScriptProperties(), L = JSON.parse(P.getProperty('pcs') || '[]').filter(function (i) { return i !== p.boite; }); if (!p.oter) L.push(p.boite); P.setProperty('pcs', JSON.stringify(L.slice(-20))); return { ok: true, pcs: L }; });
  }
  if (p.a === 'telephones') { var T = {}; Object.keys(p.L || {}).slice(0, 20).forEach(function (h) { if (/^[0-9a-f]{64}$/.test(h) && /^[a-z0-9]{4,20}$/.test(p.L[h])) T[h] = p.L[h]; }); PropertiesService.getScriptProperties().setProperty('telephones', JSON.stringify(T)); return { ok: true }; }
  if (p.a === 'cle') { // seulement si la personne l'a choisi : retrouver son GUSTAVE depuis son compte Google
    if (!p.lien) { var S = SpreadsheetApp.getActiveSpreadsheet(), V = S.getSheetByName('Nouveau PC'); if (V) S.deleteSheet(V); return { ok: true }; }
    var N = feuille_('Nouveau PC', ['Relier un nouveau PC à ton GUSTAVE']); N.getRange(2, 1, 3, 1).setValues([['Sur le nouveau PC : GUSTAVE › Réglages › « Mon GUSTAVE partout » › « J\'ai déjà un relais », puis colle la ligne ci-dessous.'], [String(p.lien).slice(0, 400)], ['Ne la donne à personne : elle ouvre tes conversations et tes réglages.']]); N.setColumnWidth(1, 900); return { ok: true };
  }
  return { ok: false, err: 'demande' };
}

function nom_(b) { return /^(?:pc|tel)-[a-z0-9]{4,20}$/.test(String(b || '')); }
function seul_(f) { var v = LockService.getScriptLock(); v.waitLock(25000); try { return f(); } finally { SpreadsheetApp.flush(); v.releaseLock(); } }
function feuille_(n, tete) {
  var S = SpreadsheetApp.getActiveSpreadsheet(), F = S.getSheetByName(n); if (F) return F;
  F = S.insertSheet(n); F.getRange(1, 1, 1, tete.length).setValues([tete]); F.setFrozenRows(1); return F;
}
/** Chaque morceau commence par « x » : Sheets n'y voit jamais un nombre, une date ou une formule. */
function ligne_(F, l, debut, d) {
  var L = debut.slice(); for (var i = 0; i < d.length; i += MORCEAU) L.push('x' + d.substr(i, MORCEAU));
  if (l > F.getMaxRows()) F.insertRowsAfter(F.getMaxRows(), l - F.getMaxRows() + 20); if (L.length > F.getMaxColumns()) F.insertColumnsAfter(F.getMaxColumns(), L.length - F.getMaxColumns());
  var fin = F.getMaxColumns(); while (L.length < fin) L.push(''); F.getRange(l, 1, 1, L.length).setValues([L]);
}
function donnees_(F, l, taille) { var n = Math.ceil(taille / MORCEAU); return n ? F.getRange(l, 5, 1, n).getValues()[0].map(function (x) { return String(x).slice(1); }).join('') : ''; }
function index_() { var F = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(T_COFFRE); return !F || F.getLastRow() < 2 ? [] : F.getRange(2, 1, F.getLastRow() - 1, 4).getValues().map(function (x) { return [String(x[0]).slice(1), Number(x[1]), Number(x[2]), Number(x[3])]; }); }
function place_(c) { var I = index_(); for (var i = 0; i < I.length; i++) if (I[i][0] === c) return { l: i + 2, rev: I[i][1], taille: I[i][3] }; return null; }
function lire_(c) { var x = place_(String(c)); return x && { r: x.rev, d: donnees_(SpreadsheetApp.getActiveSpreadsheet().getSheetByName(T_COFFRE), x.l, x.taille) }; }
/** x : {c: clé, d: données, si: révision connue}. Une donnée vide marque un élément retiré. Si quelqu'un a écrit entre-temps, rien n'est remplacé. */
function ecrire_(x) {
  var c = String(x.c || ''), d = String(x.d || ''); if (!c || c.length > 200 || d.length > 9e6) return { c: c, err: 'taille' };
  var F = feuille_(T_COFFRE, ['clé', 'révision', 'quand', 'taille', 'données…']), a = place_(c); if (x.si !== undefined && (a ? a.rev : 0) !== Number(x.si)) return { c: c, conflit: a ? a.rev : 0 };
  var P = PropertiesService.getScriptProperties(), rev = (Number(P.getProperty('rev')) || 0) + 1; P.setProperty('rev', String(rev)); ligne_(F, a ? a.l : F.getLastRow() + 1, ['x' + c, rev, Date.now(), d.length], d); SpreadsheetApp.flush(); return { c: c, r: rev };
}
function courrier_(boite, depuis) {
  var F = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(T_COURRIER), R = { L: [], n: depuis, haut: depuis, reste: false }, total = 0; if (!F || F.getLastRow() < 2) return R;
  F.getRange(2, 1, F.getLastRow() - 1, 4).getValues().forEach(function (x, i) {
    if (x[1] !== boite) return; var n = Number(x[0]); R.haut = Math.max(R.haut, n); if (n <= depuis || R.reste) return; if (total + Number(x[3]) > 8e6 && total) { R.reste = true; return; }
    total += Number(x[3]); R.L.push([n, donnees_(F, i + 2, Number(x[3]))]); R.n = n;
  }); return R;
}
/** Le courrier de plus de trois jours s'efface : il ne sert qu'à passer d'un appareil à l'autre. */
function menage_(F) { var V = F.getRange(2, 1, F.getLastRow() - 1, 3).getValues(), k = 0; while (k < V.length - 1 && Number(V[k][2]) < Date.now() - JOURS * 864e5) k++; if (k) F.deleteRows(2, k); if (V.length - k > 1500) F.deleteRows(2, V.length - k - 1500); }
