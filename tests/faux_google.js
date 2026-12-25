// OS XIII — un faux Google pour essayer le relais de GUSTAVE : le vrai script (relais.gs) tourne ici, avec des feuilles qui ont les mêmes défauts que les vraies
// (un texte qui ressemble à un nombre devient un nombre, 50 000 caractères par case, pas d'écriture hors de la grille). node faux_google.js relais.gs  → écrit « port N »
// Application développée par Matthieu Lamotte.
const fs = require("fs"), http = require("http"), crypto = require("crypto"), vm = require("vm");
class Feuille {
  constructor(n) { this.nom = n; this.L = Array.from({ length: 1000 }, () => []); this.larg = 26; }
  getMaxRows() { return this.L.length; } getMaxColumns() { return this.larg; } setFrozenRows() {} setColumnWidth() {}
  getLastRow() { for (let i = this.L.length; i; i--) if (this.L[i - 1].some(x => x !== undefined && x !== "")) return i; return 0; }
  insertRowsAfter(a, n) { this.L.splice(a, 0, ...Array.from({ length: n }, () => [])); } insertColumnsAfter(a, n) { this.larg += n; }
  deleteRows(a, n) { if (this.L.length - n < 2) throw Error("Vous ne pouvez pas supprimer toutes les lignes non figées."); this.L.splice(a - 1, n); }
  getRange(l, c, nl = 1, nc = 1) {
    if (l < 1 || c < 1 || nl < 1 || nc < 1 || l + nl - 1 > this.L.length || c + nc - 1 > this.larg) throw Error("Les coordonnées de la plage sont en dehors des dimensions de la feuille.");
    const S = this; return {
      getValues: () => Array.from({ length: nl }, (_, i) => Array.from({ length: nc }, (_, j) => S.L[l - 1 + i][c - 1 + j] ?? "")),
      setValues: V => { if (V.length !== nl || V.some(v => v.length !== nc)) throw Error("Le nombre de données ne correspond pas à la plage."); V.forEach((v, i) => v.forEach((x, j) => { if (typeof x === "string") { if (x.length > 50000) throw Error("Plus de 50 000 caractères dans une cellule."); if (x.startsWith("=")) x = "#ERROR!"; else if (/^[+-]?\d+(\.\d+)?(e[+-]?\d+)?$/i.test(x)) x = Number(x); } S.L[l - 1 + i][c - 1 + j] = x; })); },
    };
  }
}
const F = new Map(), P = new Map(), C = new Map(); let lentes = 0; const stat = { appels: 0, lectures: 0 };
const classeur = { getSheetByName: n => F.get(n) || null, insertSheet: n => { const f = new Feuille(n); F.set(n, f); return f; }, deleteSheet: f => F.delete(f.nom) };
const sortie = t => ({ t, setMimeType() { return this; }, setTitle() { return this; }, addMetaTag() { return this; }, setFaviconUrl() { return this; } });
const G = {
  SpreadsheetApp: { getActiveSpreadsheet: () => classeur, flush() {} }, LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: k => P.has(k) ? P.get(k) : null, setProperty: (k, v) => { if (String(v).length > 9000) throw Error("Propriété trop longue"); P.set(k, String(v)); } }) },
  CacheService: { getScriptCache: () => ({ get: k => { const x = C.get(k); return x && x[1] > Date.now() ? x[0] : null; }, put: (k, v, s) => { if (s > 21600) throw Error("Durée"); C.set(k, [String(v), Date.now() + s * 1000]); } }) },
  Utilities: { DigestAlgorithm: { SHA_256: 1 }, Charset: { UTF_8: 1 }, computeDigest: (_a, t) => [...crypto.createHash("sha256").update(t, "utf8").digest()].map(b => b > 127 ? b - 256 : b) },
  ContentService: { createTextOutput: sortie, MimeType: { JSON: 1 } }, HtmlService: { createHtmlOutput: sortie }, console,
};
vm.createContext(G); let source = fs.readFileSync(process.argv[2], "utf8"); vm.runInContext(source, G);
const echos = new Map(), PONT = `<script>window.google={script:{url:{getLocation:f=>f({hash:location.hash.slice(1),parameter:{}})},run:new Proxy({},{get:(_,k)=>{const c={};const o=new Proxy({},{get:(_,n)=>n==="withSuccessHandler"?f=>(c.ok=f,o):n==="withFailureHandler"?f=>(c.ko=f,o):a=>fetch("/run",{method:"POST",body:a}).then(r=>r.text()).then(c.ok,c.ko)});return o[k]}})}}</script>`;
http.createServer((q, r) => {
  const b = []; q.on("data", x => b.push(x)).on("end", () => {
    const corps = Buffer.concat(b).toString("utf8"), u = new URL(q.url, "http://x"), dire = (c, t, h = {}) => { r.writeHead(c, { "Access-Control-Allow-Origin": "*", ...h }); r.end(t); };
    try {
      if (u.pathname === "/essai") { const d = JSON.parse(corps || "{}"); if (d.script) { source = d.script; vm.runInContext(source, G); } if (d.panne !== undefined) lentes = d.panne; if (d.cache) C.clear(); return dire(200, JSON.stringify({ stat, feuilles: Object.fromEntries([...F].map(([k, f]) => [k, f.L.slice(0, f.getLastRow())])), props: Object.fromEntries(P) })); }
      if (lentes > 0) { lentes--; return dire(503, "<html>Service indisponible</html>"); }
      stat.appels++;
      if (u.pathname === "/run") return dire(200, G.demande(corps));
      if (u.pathname === "/echo") { const t = echos.get(u.search); echos.delete(u.search); return dire(200, t, { "Content-Type": "application/json" }); }
      if (q.method === "POST") { const k = "?user_content_key=" + crypto.randomUUID(); echos.set(k, G.doPost({ postData: { contents: corps } }).t); return dire(302, "", { Location: "/echo" + k }); }
      const h = G.doGet({}).t; dire(200, u.searchParams.has("nu") ? h : h.replace("<head>", "<head>" + PONT), { "Content-Type": "text/html; charset=utf-8" });
    } catch (e) { dire(200, "<html>" + e.stack + "</html>"); }
  });
}).listen(0, "127.0.0.1", function () { console.log("port " + this.address().port); });
