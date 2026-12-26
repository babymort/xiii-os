#!/usr/bin/env python3
# OS XIII — GUSTAVE au téléphone : le tunnel chiffré, un vrai PC et une vraie page, avec un relais joué ici (même langage que Supabase Realtime).
#   python3 tests/tunnel.py [--vues=dossier] [--vrai]          --vrai : passe par le vrai relais ; sans Playwright, la partie page est sautée
# Application développée par Matthieu Lamotte.
import base64, functools, hashlib, http.server, json, os, struct, sys, tempfile, threading, time, urllib.request, zlib
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright"))
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]; VRAI = "--vrai" in sys.argv
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Téléphone : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)

# --- le relais, joué ici : salons, messages, boîte aux lettres
vu = []; boite = {}; coupe = [False]
class Relais(http.server.BaseHTTPRequestHandler):
    P = {}; un = threading.Lock(); protocol_version = "HTTP/1.1"
    def log_message(self, *_a): pass
    def _t(self, t):
        b = t.encode(); n = len(b); h = b"\x81" + (bytes([n]) if n < 126 else b"\x7e" + struct.pack(">H", n) if n < 65536 else b"\x7f" + struct.pack(">Q", n))
        with self.v: self.wfile.write(h + b); self.wfile.flush()
    def do_OPTIONS(self): self.send_response(204); self._c(); self.send_header("Content-Length", "0"); self.end_headers()
    def _c(self): self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "*")
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); f = self.path.rsplit("_", 1)[1]
        if f == "poser": boite.setdefault(d["canal"], []).append(d["corps"]); r = len(boite[d["canal"]])
        else: r = boite.pop(d["canal"], [])
        b = json.dumps(r).encode(); self.send_response(200); self._c(); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if coupe[0]: self.close_connection = True; return
        self.v = threading.Lock(); self.S = set(); k = self.headers["Sec-WebSocket-Key"]; self.send_response(101); self.send_header("Upgrade", "websocket"); self.send_header("Connection", "Upgrade"); self.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1((k + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()); self.end_headers(); self.wfile.flush()
        try:
            while True:
                a, b = self.rfile.read(2); n = b & 127; n = struct.unpack(">H", self.rfile.read(2))[0] if n == 126 else struct.unpack(">Q", self.rfile.read(8))[0] if n == 127 else n; m = self.rfile.read(4); d = bytes(x ^ m[i & 3] for i, x in enumerate(self.rfile.read(n))) if n < 2000 else (int.from_bytes(self.rfile.read(n), "big") ^ int.from_bytes((m * (n // 4 + 1))[:n], "big")).to_bytes(n, "big")
                if a & 15 == 8 or coupe[0]: break
                if a & 15 != 1: continue
                d = json.loads(d); t = d["topic"]; ev = d["event"]
                if ev == "phx_join":
                    with self.un: self.P.setdefault(t, set()).add(self); self.S.add(t)
                if ev == "phx_leave": self.P.get(t, set()).discard(self)
                if ev == "broadcast":
                    vu.append(d["payload"]["payload"]["m"])
                    for x in list(self.P.get(t, ())):
                        try: x is not self and x._t(json.dumps({"topic": t, "event": "broadcast", "payload": d["payload"], "ref": None}))
                        except OSError: pass
                else: self._t(json.dumps({"topic": t, "event": "phx_reply", "payload": {"status": "ok", "response": {}}, "ref": d["ref"]}))
        except (OSError, ValueError, struct.error): pass
        for t in self.S: self.P[t].discard(self)
        self.close_connection = True
class Serveur(http.server.ThreadingHTTPServer): daemon_threads = True; handle_error = lambda *_a: None
rel = Serveur(("127.0.0.1", 0), Relais); threading.Thread(target=rel.serve_forever, daemon=True).start()
if not VRAI: os.environ["GUSTAVE_RELAIS"] = "http://127.0.0.1:%d" % rel.server_port

from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, distance as D, gustave as G, majordome as MJ, page_locale as L, reglages as RG, sceau as X, travaux, tunnel as TU, visuels as VI, vitesse as V
D.PAGES = config.partage("gustave-web") if P_ else D.PAGES; notes = []
G.ecrire_etat(actif="leger", ctx=8192, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: notes.append(a[0]); G.pret = G.repond = lambda: True; G.guide = lambda k: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; G.regler(puissance_vue=1); os.makedirs(os.path.expanduser("~/Documents"), exist_ok=True)

# --- le PC seul
x = json.loads(X.un64(TU.relier().split("#g=")[1])); dire(len(X.un64(x["k"])) == 32 and x["n"] and TU.attente()["cle"] == x["k"], "le code porte le nom du PC et une clé neuve", x)
t = TU.relier(); dire(json.loads(X.un64(t.split("#g=")[1]))["k"] != x["k"], "chaque code a sa clé"); from xiii import qr as Q; dire(Q.png(t)[:4] == b"\x89PNG", "il tient dans un QR code", len(t))
class Faux:
    def __init__(s): s.D = []
    def crier(s, i, t): s.D.append((i, t))
def tel(cle, m): c = X.un64(cle); return X.sceller(X.derive(c, "GUSTAVE tel>pc"), zlib.compress(json.dumps(m).encode()), TU.salon(cle))
def lu(cle, t): return json.loads(zlib.decompress(X.ouvrir(X.derive(X.un64(cle), "GUSTAVE pc>tel"), t, TU.salon(cle))))
k0 = TU.attente()["cle"]; F = Faux(); S = TU.Salon(F, k0); k1 = X.b64(os.urandom(32))
S.recevoir(tel(k0, {"t": "req", "i": "a", "m": "GET", "p": "/api/etat", "h": time.time()})); S.recevoir("n'importe quoi"); S.recevoir(tel(k1, {"t": "neuf", "cle": k1})); dire(not F.D and not TU.telephones(), "le code affiché ne sert qu'à se relier, et seulement avec sa clé")
S.recevoir(tel(k0, {"t": "neuf", "cle": k1, "nom": "Pixel <b>", "appli": True})); T = TU.telephones(); dire(len(T) == 1 and T[0]["cle"] == k1 and T[0]["nom"] == "Pixel b" and lu(k0, F.D[0][1])["t"] == "pris" and not TU.attente() and any("Pixel" in n for n in notes), "le téléphone relié apporte sa clé, le code ne sert plus, et le PC le dit", (T, notes))
def jouer(m, attend=4, S_=None):
    F = Faux(); S = TU.Salon(F, k1, TU.telephones()[0] if S_ is None else S_); S.recevoir(tel(k1, dict({"t": "req", "i": os.urandom(4).hex(), "h": time.time()}, **m))); c = m.get("corps"); fin = time.time() + attend
    while time.time() < fin and not any(lu(k1, t)["t"] == "fin" for _i, t in F.D): time.sleep(.02)
    R = [lu(k1, t) for _i, t in F.D]; s = next((r["s"] for r in R if r["t"] == "tete"), 0); b = b"".join(X.un64(r["d"]) for r in R if r["t"] == "bout"); return s, b
s, b = jouer({"m": "GET", "p": "/api/etat"}); dire(s == 200 and json.loads(b)["appareil"] == "Pixel b", "une demande est rejouée ici, et la réponse revient", (s, b[:200]))
R = {p: jouer({"m": "GET", "p": p})[0] for p in ("/api/grandes", "/api/voisins", "/api/plus/emplacements", "/api/plus/voisinage", "/api/plus/oreille", "/api/regler?s=droits", "/api/regler?s=dossiers", "/api/regler?s=mobile", "/api/regler?qr=1", "/entrer?p=x", "/page.js")}; dire(all(v == 403 for k, v in R.items() if k.startswith("/api")) and R["/page.js"] == 400, "comptes, disques, droits et réseau ne se règlent pas du téléphone", R)
s, b = jouer({"m": "GET", "p": "/api/regler"}); L_ = {y["id"] for y in json.loads(b)["liste"]}; dire(s == 200 and L_ and L_ <= TU.RUBRIQUES and "projets" in L_, "il voit les réglages qui le concernent", L_)
F = Faux(); S = TU.Salon(F, k1, TU.telephones()[0]); m = {"t": "req", "i": "deux", "h": time.time(), "m": "GET", "p": "/api/etat"}; S.recevoir(tel(k1, m)); time.sleep(.6); n = len(F.D); S.recevoir(tel(k1, m)); S.recevoir(tel(k1, dict(m, i="vieux", h=time.time() - 999))); time.sleep(.3); dire([lu(k1, t).get("s") for _i, t in F.D[n:]] == [408, None, 408, None], "un message rejoué ou trop vieux est refusé", [lu(k1, t) for _i, t in F.D[n:]])
def poster(p, d, g="application/json"):
    F = Faux(); S = TU.Salon(F, k1, TU.telephones()[0]); i = os.urandom(4).hex(); B = [d[z:z + 50000] for z in range(0, len(d), 50000)]; S.recevoir(tel(k1, {"t": "req", "i": i, "h": time.time(), "m": "POST", "p": p, "n": len(B), "g": g}))
    for z in reversed(range(len(B))): S.recevoir(tel(k1, {"t": "corps", "i": i, "k": z, "d": X.b64(B[z])}))
    fin = time.time() + 6
    while time.time() < fin and not any(lu(k1, t)["t"] == "fin" for _i, t in F.D): time.sleep(.02)
    R = [lu(k1, t) for _i, t in F.D]; return next((r["s"] for r in R if r["t"] == "tete"), 0), b"".join(X.un64(r["d"]) for r in R if r["t"] == "bout")
gros = os.urandom(180000); s, b = poster("/api/fichier?nom=photo.jpg", gros, "application/octet-stream"); c = json.loads(b or b"{}").get("chemin", ""); dire(s == 200 and open(os.path.expanduser(c), "rb").read() == gros, "un fichier arrive entier, même dans le désordre", (s, b[:200]))
dire(poster("/api/regler", json.dumps({"s": "droits", "f": "lecture", "v": False}).encode())[0] == 403 and poster("/api/regler", json.dumps({"s": "projets", "f": "etape:droits"}).encode())[0] == 403 and poster("/api/grandes", b"{}")[0] == 403, "le corps d'une demande ne contourne pas la règle")
dire(jouer({"m": "GET", "p": "/api/etat"}, S_=dict(TU.telephones()[0], id="autre"))[0] == 401, "un téléphone retiré n'est plus obéi")
import http.client; h = http.client.HTTPConnection("127.0.0.1", TU.porte()); h.request("GET", "/api/etat", headers={"X-Mobile": TU.telephones()[0]["id"]}); dire(h.getresponse().status == 403, "un autre programme de ce PC ne peut pas s'en servir")
D.retirer(TU.telephones()[0]["id"])

# --- la vraie page, d'un bout à l'autre
try: from playwright.sync_api import sync_playwright
except ImportError: print("SAUT      Téléphone : la page (Playwright absent)"); print("%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))
REP = ["Voici la réponse.\n\n- **Un** : le premier point\n- **Deux** : le second"]
def modele(s, c, m, flux=True, **k):
    if c is MJ.CLASSER: return '{"action": "discuter"}'
    if flux:
        for i in range(8): s.d.ecran.flux(REP[0][:(i + 1) * len(REP[0]) // 8]); time.sleep(.12)
    return REP[0]
MJ.Majordome.modele = modele
ou = tempfile.mkdtemp()
F_ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "telephone", "page.py")
if os.path.exists(F_): import importlib.util; m_ = importlib.util.spec_from_file_location("page_tel", F_); TP = importlib.util.module_from_spec(m_); m_.loader.exec_module(TP); TP.ecrire(ou)
else: ou = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "telephone", "page")          # dans l'application : déjà écrite
class Page(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_a): pass
    def end_headers(self):
        r = [l.split(": ", 1)[1] for l in open(os.path.join(ou, "_headers"), encoding="utf-8").read().split("\n") if "Content-Security-Policy: " in l][1 if self.path.startswith("/cadre") else 0]; self.send_header("Content-Security-Policy", r.replace("connect-src 'self'", "connect-src 'self' http://127.0.0.1:* ws://127.0.0.1:*")); super().end_headers()
w3 = Serveur(("127.0.0.1", 0), functools.partial(Page, directory=ou)); threading.Thread(target=w3.serve_forever, daemon=True).start(); A = "http://127.0.0.1:%d/" % w3.server_port
TU.veiller(); i_ = VI.creer("Budget du film", "<!doctype html><html><head><title>B</title></head><body><h1 id=h>Budget</h1><script>document.getElementById('h').textContent='Budget vivant'</script></body></html>")
with sync_playwright() as w:
    b = w.chromium.launch(); c = b.new_context(viewport={"width": 400, "height": 820}, device_scale_factor=2, user_agent="Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", has_touch=True); p = c.new_page(); E = []; n = [0]
    p.on("pageerror", lambda e: E.append(str(e))); p.on("console", lambda m: m.type == "error" and "net::ERR" not in m.text and "Failed to load" not in m.text and "WebSocket connection" not in m.text and E.append(m.text))
    def photo(t): n[0] += 1; vues and (os.makedirs(vues, exist_ok=True), p.screenshot(path="%s/t%02d-%s.png" % (vues, n[0], t)))
    p.goto(A); p.wait_for_selector("#loin >> text=Viser le code"); photo("accueil"); lien = TU.relier(); p.goto("about:blank"); p.goto(A + "#g=" + lien.split("#g=")[1]); p.wait_for_selector("text=Ouvrir dans GUSTAVE"); photo("arrivee"); dire(p.locator("a:has-text('Télécharger')").get_attribute("href").endswith(".apk"), "le code visé avec l'appareil photo propose l'application")
    p.click("text=Continuer ici"); p.wait_for_selector("#tout:not([hidden]) #texte", timeout=40000); p.wait_for_timeout(1500); photo("relie"); T = TU.telephones(); dire(len(T) == 1 and "Android" in T[0]["nom"], "le téléphone se relie en touchant un bouton", T)
    p.fill("#texte", "Bonjour, dis-moi deux choses"); p.click("#envoyer"); p.wait_for_selector(".rep li >> text=le second", timeout=30000); p.wait_for_timeout(700); photo("reponse"); dire(p.locator(".rep li").count() == 2 and p.locator(".rep li :is(b, strong)").count() == 2, "GUSTAVE répond, mis en page comme sur le PC")
    clair = [m for m in vu if any(z in m for z in ("Bonjour", "Voici"))]; dire(VRAI or len(vu) > 10 and not clair, "le relais n'a vu passer aucun mot", clair[:1])
    p.evaluate("ouvrirVisuel('%s', 'Budget du film')" % (i_ if isinstance(i_, str) else i_["id"])); [p.wait_for_timeout(250) for _ in range(48) if not any("cadre" in z.url for z in p.frames)]; p.wait_for_timeout(700); f = next((z for z in p.frames if "cadre" in z.url), None); dire(f and f.locator("#h").inner_text() == "Budget vivant", "une page créée s'ouvre au téléphone, isolée", [z.url for z in p.frames]); photo("page"); p.click("#vifermer")
    p.click("#menu"); p.wait_for_timeout(500); photo("menu"); dire(p.locator(".conv").count() >= 1 and p.locator("#neufprojet").is_visible() and p.locator("#ouvrirhub").is_visible(), "conversations, projets et réglages sont là"); p.click("#ouvrirhub"); p.wait_for_selector("#hunav button"); p.wait_for_timeout(300); photo("reglages"); dire(p.locator("#hunav >> text=Appareils").count() == 0, "les réglages du PC n'apparaissent pas"); p.evaluate("montrerRub('metiers')"); p.wait_for_selector("#nd-code"); photo("arbre"); p.keyboard.press("Escape")
    p.click("#qui"); p.wait_for_selector(".chezqui >> text=Allumé", timeout=9000); photo("pcs"); p.click(".chezqui .rond"); dire(True, "le PC choisi se dit allumé")
    if not VRAI:
        coupe[0] = True
        for s in list(Relais.P.values()):
            for y in list(s):
                try: y.connection.shutdown(2)
                except OSError: pass
        time.sleep(1); p.evaluate("neuve(); pc()"); p.wait_for_selector("#lobandeau", timeout=30000); p.click("#menu"); p.wait_for_timeout(600); p.locator(".conv").first.click(); p.wait_for_selector(".rep li", timeout=30000); photo("eteint"); dire(p.locator(".rep li").count() == 2, "PC éteint : une conversation déjà ouverte se relit")
        p.click("text=Lui laisser une demande"); p.fill(".chezqui textarea", "Range mes rushes"); photo("laisser"); p.click(".chezqui >> text=Laisser la demande"); p.wait_for_timeout(700); dire(sum(map(len, boite.values())) == 1 and "rushes" not in json.dumps(boite), "une demande l'attend, chiffrée", boite)
        coupe[0] = False; fin = time.time() + 40
        while time.time() < fin and not any("rushes" in t["texte"] for t in travaux.lire()["L"]): time.sleep(.5)
        dire(any("rushes" in t["texte"] for t in travaux.lire()["L"]), "il la prend en revenant", travaux.lire()["L"])
    TU.retirer(TU.telephones()[0]["id"]); p.reload(); p.wait_for_selector("#loin", timeout=40000); dire("connaît plus" in p.locator("#loin").inner_text(), "retiré sur le PC, il doit être relié de nouveau"); photo("retire")
    dire(not E, "la page n'a pas d'erreur", E[:4]); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
