# OS XIII — la page du projet à côté de la conversation (T5) : on la voit changer pendant que l'IA travaille, et on montre un élément du doigt pour en parler.
# Deux sources : les fichiers du dossier de la conversation, ou un serveur d'essai déjà lancé sur ce PC (http://localhost:3000). Jamais un site d'Internet : lui s'ouvre dans le navigateur.
# La page est servie sur ce PC seulement, sous une adresse à part tirée au sort (xxxx.localhost) : ses scripts ne peuvent ni lire ni commander GUSTAVE, dont ils n'ont ni l'adresse ni le laissez-passer.
#   panneau() / ordonner({faire: "ouvrir", fil, adresse}) → {url, nom, pages}          pour la fenêtre, devant ce PC. Application développée par Matthieu Lamotte.
import http.client, http.server, mimetypes, os, re, secrets, socketserver, threading, time, urllib.parse
from . import changements as X, emulateur as EM
from .config import partage
LOCAL = re.compile(r"(?:https?://)?(localhost|127\.0\.0\.1)(?::(\d{1,5}))?(/[^\s]*)?$", re.I)
_srv, _vues, _verrou = [None], {}, threading.Lock()                   # {jeton: {"ou": dossier} ou {"port": n}, "t": …}
INJECTE = b'<script src="/__gustave/pointer.js"></script>'

class Pas(ValueError):
    """Impossible, avec la raison."""

def injecter(b):
    m = re.search(rb"<head[^>]*>|<html[^>]*>|<!doctype[^>]*>", b[:4000], re.I); i = m.end() if m else 0; return b[:i] + INJECTE + b[i:]

class Porte(http.server.BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "GUSTAVE", "", 60
    def log_message(self, *_a): pass
    def rendre(self, code, b=b"", genre="text/plain; charset=utf-8", plus=()):
        self.send_response(code); self.send_header("Content-Type", genre); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.send_header("Referrer-Policy", "no-referrer")
        for k, v in plus: self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(b)
    def vue(self):
        self.close_connection = True; m = re.fullmatch(r"([a-z0-9]{20})\.localhost:%d" % self.server.server_port, self.headers.get("Host", "")); v = _vues.get(m.group(1)) if m else None
        if not v: self.rendre(403, "Cette page ne s'ouvre que dans la fenêtre de GUSTAVE.".encode())
        else: v["t"] = time.time()
        return v
    def do_GET(self):
        v = self.vue(); u = urllib.parse.urlsplit(self.path)
        if not v: return
        if u.path == "/__gustave/pointer.js": return self.rendre(200, open(os.path.join(partage("gustave-web"), "pointer.js"), "rb").read(), "text/javascript; charset=utf-8")
        if u.path == "/__gustave/etat": return self.rendre(200, etat(v).encode())
        if "port" in v: return self.passer(v)
        base = v["ou"]; p = os.path.realpath(os.path.join(base, *[x for x in urllib.parse.unquote(u.path).replace("\\", "/").split("/") if x]))
        if p != base and not p.startswith(base + os.sep) or X._secret(os.path.relpath(p, base).replace(os.sep, "/")) or any(x in (".git", ".gustave") for x in os.path.relpath(p, base).split(os.sep)): return self.rendre(404, b"Absent")
        if os.path.isdir(p):
            if not u.path.endswith("/"): return self.rendre(302, plus=[("Location", urllib.parse.quote(u.path) + "/")])
            p = os.path.join(p, "index.html")
        if not os.path.isfile(p): return self.rendre(404, "<!doctype html><meta charset=utf-8><title>Absent</title><p style='font:16px system-ui;padding:24px'>Cette page n'existe pas dans le projet.</p>".encode(), "text/html; charset=utf-8")
        g = mimetypes.guess_type(p)[0] or "application/octet-stream"; n = os.path.getsize(p); r = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if g == "text/html": return self.rendre(200, injecter(open(p, "rb").read(20 << 20)), "text/html; charset=utf-8")
        d, f = (int(r.group(1)), min(int(r.group(2) or n - 1), n - 1)) if r and int(r.group(1)) < n else (0, n - 1)
        self.send_response(206 if r else 200); self.send_header("Content-Type", g + ("; charset=utf-8" if g.startswith("text/") or g.endswith(("javascript", "json")) else "")); self.send_header("Content-Length", str(max(0, f - d + 1))); self.send_header("Accept-Ranges", "bytes"); self.send_header("Cache-Control", "no-store")
        if r: self.send_header("Content-Range", "bytes %d-%d/%d" % (d, f, n))
        self.end_headers()
        if self.command == "HEAD": return
        with open(p, "rb") as o:
            o.seek(d); reste = f - d + 1
            while reste > 0 and (b := o.read(min(reste, 1 << 18))): self.wfile.write(b); reste -= len(b)
    do_HEAD = do_GET
    def passer(self, v):
        """Le serveur d'essai du projet, tel quel, avec notre petit script dans ses pages."""
        n = int(self.headers.get("Content-Length") or 0); corps = self.rfile.read(n) if 0 < n < 50 << 20 else None; H = {k: x for k, x in self.headers.items() if k.lower() not in ("host", "connection", "accept-encoding", "origin", "referer", "if-none-match", "if-modified-since")}; H["Host"] = "localhost:%d" % v["port"]
        try: c = http.client.HTTPConnection("127.0.0.1", v["port"], timeout=30); c.request(self.command, self.path, corps, H); r = c.getresponse()
        except (OSError, http.client.HTTPException): return self.rendre(502, "<!doctype html><meta charset=utf-8><title>Arrêté</title><p style='font:16px system-ui;padding:24px'>Le serveur d'essai ne répond pas sur le port {}. Lance-le, puis recharge.</p>".format(v["port"]).encode(), "text/html; charset=utf-8")
        g = r.getheader("Content-Type") or ""; html = g.startswith("text/html"); self.send_response(r.status)
        for k, x in r.getheaders():
            if k.lower() in ("transfer-encoding", "connection", "content-length", "x-frame-options", "content-security-policy", "strict-transport-security"): continue
            if k.lower() == "location": x = re.sub(r"^https?://(?:localhost|127\.0\.0\.1):%d" % v["port"], "", x)
            self.send_header(k, x)
        if html: b = injecter(r.read(20 << 20)); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.command != "HEAD" and self.wfile.write(b)
        else:
            if r.getheader("Content-Length"): self.send_header("Content-Length", r.getheader("Content-Length"))
            self.end_headers()
            while b := r.read1(1 << 16): self.wfile.write(b); self.wfile.flush()
        c.close()
    def autre(self):
        v = self.vue()
        if v: self.passer(v) if "port" in v else self.rendre(405, "Une page simple ne reçoit rien.".encode())
    do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = autre

class Serveur(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    def handle_error(self, *_a): pass

def etat(v):
    """Ce qui change quand un fichier du projet change : la page se recharge toute seule."""
    if "port" in v: return "0"
    if time.time() - v.get("lu", 0) > 1: v["lu"] = time.time(); v["etat"] = str(max([os.path.getmtime(os.path.join(v["ou"], *f.split("/"))) for f, _o in EM.fichiers(v["ou"], 3000) if os.path.exists(os.path.join(v["ou"], *f.split("/")))] or [0]))
    return v["etat"]

def pages(ou): L = [f for f, _o in EM.fichiers(ou, 3000) if f.lower().endswith((".html", ".htm"))]; return sorted(L, key=lambda f: (f.count("/"), os.path.basename(f).lower() != "index.html", f))[:40]
def _nos_ports():
    from . import gustave as G, page_locale as PL
    return {G.PORT, PL._ici[0].server_port if PL._ici[0] else 0, _srv[0].server_port if _srv[0] else 0}
def ouvrir(fil, adresse=""):
    """Une adresse pour la page de ce dossier, ou pour le serveur d'essai demandé."""
    from . import distance as D
    f = D.fil(fil) if re.fullmatch(r"[\w-]{1,40}", fil) else None; ou, _g = X.dossier(f) if f else ("", False); m = LOCAL.match(adresse.strip()) if adresse else None
    if adresse and not m and re.match(r"(?i)https?://|[\w-]+\.[a-z]{2,}(?:/|$)", adresse) and not adresse.lower().endswith((".html", ".htm")): raise Pas("Ici, seulement une page du projet ou un serveur de ce PC. Un site d'Internet s'ouvre dans ton navigateur.")
    if m:
        n = int(m.group(2) or 80)
        if n in _nos_ports() or not 0 < n < 65536: raise Pas("Ce port est celui de GUSTAVE")
        cible, chemin, L = {"port": n}, m.group(3) or "/", []
    else:
        if not ou: raise Pas("Choisis d'abord un dossier de travail pour cette conversation")
        L = pages(ou); p = adresse.strip().lstrip("/") or (L[0] if L else "")
        if not p: raise Pas("Aucune page dans ce dossier pour l'instant. Tu peux aussi donner l'adresse d'un serveur d'essai, comme localhost:3000.")
        cible, chemin = {"ou": ou}, "/" + urllib.parse.quote(p)
    with _verrou:
        if not _srv[0]: _srv[0] = Serveur(("127.0.0.1", 0), Porte); threading.Thread(target=_srv[0].serve_forever, daemon=True).start()
        j = next((k for k, v in _vues.items() if all(v.get(c) == x for c, x in cible.items())), None) or "".join(secrets.choice("abcdefghijkmnpqrstuvwxyz23456789") for _ in range(20)); _vues.setdefault(j, dict(cible)); _vues[j]["t"] = time.time()
        while len(_vues) > 12: del _vues[min(_vues, key=lambda k: _vues[k]["t"])]
    return {"url": "http://%s.localhost:%d%s" % (j, _srv[0].server_port, chemin), "origine": "http://%s.localhost:%d" % (j, _srv[0].server_port), "nom": "localhost:%d%s" % (cible["port"], chemin) if m else p, "pages": L}

def panneau(): return {}
def ordonner(c):
    if c.get("faire") == "ouvrir": return ouvrir(str(c.get("fil") or ""), str(c.get("adresse") or "")[:400])
    raise Pas("Demande inconnue")
