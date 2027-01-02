# OS XIII — la page de GUSTAVE sur son propre ordinateur (GS4) : la fenêtre de l'application Windows, et de tout PC sans le bureau d'OS XIII.
# La même page que le téléphone (distance.py), servie sur 127.0.0.1 seulement. Pas de code d'association : un laissez-passer à usage unique, donné par le
# programme qui ouvre la fenêtre, pose un biscuit propre à ce navigateur. Un site ouvert ailleurs ne peut ni le lire ni envoyer une demande (Host et Origin vérifiés).
# Cette page a en plus tous les réglages de GUSTAVE (reglages.py), la fenêtre rapide (regard.py) et la connexion aux grandes IA (renfort.py), qui ne se règlent jamais depuis un téléphone.
#   ouvrir() → serveur      adresse(port) → l'adresse à ouvrir une fois      fenetre(port) : ouvre la page comme une application, depuis n'importe quel programme de ce compte
# Application développée par Matthieu Lamotte.
import hashlib, hmac, http.client, http.server, json, os, re, secrets, shutil, subprocess, sys, threading, time, urllib.parse
from . import config, distance as D, emprunt, gustave as G

BISCUIT = "gustave-ici"; PORT = 8016 if sys.platform == "win32" else 8019        # 8016 : la porte de Gustav0, sous OS XIII
PLUS = re.compile(r"/api/plus/(equipe|ecart|pouce|calibrage|tuto|agents|espaces_travail|reunion|coffre_gustave|plus_tard|personnalite|apparence|parole|oreille|avis|moniteur|visuels|emplacements|voisinage|version|projet_ia|changements|compteurs|apercu|reprise|copies|deroules|fusion|secrets_projet|terminal|mesures|livraison|orthographe|parcourir|lecons|connexions|connecteurs|progres|mon_style|importer|boutique|magasin|appels|pilotage|moteur_ici)")          # chaque module dit ce qu'il montre (panneau) et ce qu'il accepte (ordonner)
def _module(n): import importlib; return importlib.import_module("xiii." + n)
_servis = {}                                                           # laissez-passer déjà employés, jusqu'à leur fin de validité
def _f(): return os.path.join(G.DOSSIER, "page-locale")
def _secret():
    """Ce que doit contenir le biscuit. Gardé d'une session à l'autre : une fenêtre restée ouverte continue de marcher après un redémarrage de GUSTAVE."""
    try: s = open(_f(), encoding="utf-8").read().strip()
    except OSError: s = ""
    if len(s) < 40:
        s = secrets.token_urlsafe(40); os.makedirs(G.DOSSIER, exist_ok=True)
        with open(os.open(_f(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f: f.write(s)
    return s

TERMINAL = ("/terminal.html", "/terminal.js", "/terminal.css", "/xterm.js", "/xterm-fit.js", "/xterm.css")
class Porte(D.Porte):
    regles = D.Porte.regles.replace("frame-src 'self'", "frame-src 'self' http://*.localhost:*")          # la page d'un projet (apercu.py), sur son adresse à part
    def entree(self, ecrit=False):
        self.close_connection = True; h = self.headers.get("Host", ""); ok = h == "127.0.0.1:%d" % self.server.server_port and (not ecrit or self.headers.get("Origin") == "http://" + h)
        if not ok: self.rendre(403, {"erreur": "Refusé"})
        return ok

    def lie(self, ferme=False):
        m = re.search(r"(?:^|;\s*)%s=([\w-]+)" % BISCUIT, self.headers.get("Cookie", ""))
        if not m or not hmac.compare_digest(m.group(1), _secret()): self.rendre(401, {"erreur": "Ouvre GUSTAVE depuis son icône", "ici": True}); return None
        self.nom_appareil = "Ce PC"; return {"id": "ici", "nom": "Ce PC", "genre": "ici"}

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path); m = PLUS.fullmatch(u.path)
        if u.path in TERMINAL:                                         # sa page à lui : son affichage a besoin de styles que la page de GUSTAVE s'interdit
            if not self.entree() or not self.lie(): return
            self.regles = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
            return self.rendre(200, open(os.path.join(D.PAGES, u.path[1:]), "rb").read(), {"html": "text/html", "js": "text/javascript", "css": "text/css"}[u.path.rsplit(".", 1)[1]] + "; charset=utf-8")
        if m:
            if not self.entree() or not self.lie(): return
            try: return self.rendre(200, _module(m.group(1)).panneau())
            except (ValueError, OSError) as e: return self.rendre(400, {"erreur": str(e)})
        if u.path in ("/api/rapide", "/api/grandes", "/api/voisins", "/api/melange", "/api/regler"):   # l'écran et les comptes : devant ce PC seulement, jamais depuis un téléphone
            if not self.entree() or not self.lie(): return
            from . import regard, renfort
            if u.path == "/api/melange":
                from . import banc, moteurs
                n = dict(urllib.parse.parse_qsl(u.query)).get("dessin"); f = n and banc.image(n)
                if n: return self.rendre(200, open(f, "rb").read(), "image/png") if f and os.path.exists(f) else self.rendre(404)
                return self.rendre(200, moteurs.panneau())
            if u.path == "/api/regler":
                from . import reglages as RG
                q = dict(urllib.parse.parse_qsl(u.query))
                if "qr" in q: return self.rendre(200, RG.qr(), "image/png") if RG.qr() else self.rendre(404)
                try: return self.rendre(200, RG.panneau(q["s"]) if q.get("s") else {"liste": RG.liste(), "groupes": RG.groupes()})
                except ValueError as e: return self.rendre(400, {"erreur": str(e)})
            if u.path == "/api/voisins": return self.rendre(200, emprunt.panneau("frais" in u.query))
            return self.rendre(200, regard.etat() if u.path == "/api/rapide" else renfort.panneau("frais" in u.query))
        if u.path != "/entrer": return super().do_GET()
        if not self.entree(): return
        if not valable(dict(urllib.parse.parse_qsl(u.query)).get("p", "")): return self.rendre(403, {"erreur": "Ce lien a déjà servi. Ouvre GUSTAVE depuis son icône."})
        d = dict(urllib.parse.parse_qsl(u.query)).get("d", "").strip(); suite = "/rapide" if "&rapide" in "&" + u.query else "/"
        if d:                                                          # une demande faite ailleurs sur ce PC (barre, menu) : le laissez-passer prouve qu'elle vient d'un programme de ce compte
            from . import accords as A, regard as V
            if not A.arrete(): A.noter("Ce PC", "Demande", d); suite = "/#" + V.demander("", d, None)
        self.send_response(303); self.send_header("Set-Cookie", "%s=%s; Path=/; Max-Age=31536000; HttpOnly; SameSite=Strict" % (BISCUIT, _secret())); self.send_header("Location", suite); self.send_header("Content-Length", "0"); self.send_header("Cache-Control", "no-store"); self.end_headers()

    def do_POST(self):
        plus = PLUS.fullmatch(self.path)
        if not plus and self.path not in ("/api/rapide", "/api/grandes", "/api/voisins", "/api/melange", "/api/regler"): return super().do_POST()
        if not self.entree(True) or not self.lie(): return
        from . import version; version.touche()
        try:
            n = int(self.headers.get("Content-Length", "")); assert 0 < n <= (30_000_000 if self.path == "/api/melange" else 2_500_000 if self.path == "/api/plus/parole" else D.TEXTE) and self.headers.get("Content-Type", "").startswith("application/json"); c = json.loads(self.rfile.read(n)); assert isinstance(c, dict)
        except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible ou trop longue"})
        from . import accords as A, cerveau as C, regard as V, renfort
        try:
            if plus:
                M_ = _module(plus.group(1))
                if not hasattr(M_, "ordonner"): return self.rendre(404)
                r = M_.ordonner(c); return self.rendre(200, r, "audio/wav") if isinstance(r, bytes) else self.rendre(200, r)
            if self.path == "/api/melange": from . import moteurs; return self.rendre(200, moteurs.ordonner(c))
            if self.path == "/api/regler": from . import reglages as RG; return self.rendre(200, RG.ordonner(c))
            if self.path == "/api/voisins": return self.rendre(200, emprunt.ordonner(c))
            if self.path == "/api/grandes":
                f, k = str(c.get("faire")), str(c.get("ia") or c.get("quoi") or ""); renfort.ordonner(f, k, c.get("valeur"))
                if f in ("relier", "retirer", "connecter", "installer"): A.noter("Ce PC", "Grande IA", "%s : %s" % (f, k))
                return self.rendre(200, renfort.panneau())
            f, cid = c.get("faire"), str(c.get("id") or "")
            if cid and not D.CID.fullmatch(cid): raise ValueError("Conversation incorrecte")
            if f == "fermer": V.fermer[0]()
            elif f == "grand": V.grand[0](cid)
            elif f == "raccourci" and V.raccourci[0]: V.raccourci[0][1](str(c.get("valeur"))); return self.rendre(200, V.etat())
            elif f in ("ecrire", "poser"):
                from . import ecrire_partout as EP
                if f == "poser": r = EP.poser(c.get("texte")); A.noter("Ce PC", "Écrit dans un programme", "à ta demande"); return self.rendre(200, r)
                if A.arrete(): return self.rendre(409, {"erreur": "Tout est arrêté. Appuyez sur Reprendre pour continuer."})
                if C.moteur()[1] == "gustave" and not emprunt.capable(): return self.rendre(503, {"erreur": G.message_etat()})
                return self.rendre(200, EP.preparer(c))
            elif f == "demander":
                t = c.get("texte")
                if not isinstance(t, str) or not t.strip(): raise ValueError("Écrivez une demande")
                if A.arrete(): return self.rendre(409, {"erreur": "Tout est arrêté. Appuyez sur Reprendre pour continuer."})
                if C.moteur()[1] == "gustave" and not emprunt.capable(): return self.rendre(503, {"erreur": G.message_etat()})
                A.noter("Ce PC", "Demande", t); return self.rendre(200, {"id": V.demander(cid, t.strip(), c.get("ecran"), c.get("oral") is True, **({"coupe": c["coupe"]} if c.get("coupe") else {}))})
            else: raise ValueError("Demande inconnue")
        except (ValueError, OSError) as e: return self.rendre(400, {"erreur": str(e)})
        self.rendre(200)

    def porte(self, u, c): self.rendre(404)                            # ni code d'ouverture ni association : c'est la session de l'ordinateur qui protège

class Serveur(D.Serveur):
    allow_reuse_address = sys.platform != "win32"                      # sous Windows, cette option laisserait un autre programme prendre le même port

_ici = [None]
def servie(): return bool(_ici[0])
def ouvrir(port=PORT, noter=True):
    """noter=False : la fenêtre rapide ouvre sa propre porte, sans que les autres viennent s'y adresser."""
    for p in (port, 0):
        try: s = Serveur(("127.0.0.1", p), Porte); break
        except OSError: s = None
    if not s: return None
    threading.Thread(target=s.serve_forever, daemon=True).start()
    from . import prechauffe; prechauffe.lancer(4 if noter else 20)          # la fenêtre rapide affiche d'abord sa page : sur un PC lent, tout charger en même temps l'a déjà empêchée de s'ouvrir
    if noter: _ici[0] = s; os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(os.path.join(G.DOSSIER, "page-locale.json"), {"port": s.server_port, "pid": os.getpid()}, 0o600)
    return s

def _signe(t): return hmac.new(_secret().encode(), t.encode(), hashlib.sha256).hexdigest()
def valable(p):
    """Un laissez-passer signé avec le secret de ce compte, de moins d'une minute, jamais employé."""
    t, _s, h = p.rpartition("."); fin = t.partition("-")[0]; n = time.time()
    for k in [k for k, f in _servis.items() if f < n]: del _servis[k]
    if not fin.isdigit() or not hmac.compare_digest(h, _signe(t)) or not n < int(fin) < n + 90 or p in _servis: return False
    _servis[p] = int(fin); return True

def adresse(port, plus=""):
    """plus : « &rapide » pour la fenêtre rapide, « #… » pour une conversation."""
    t = "%d-%s" % (time.time() + 60, secrets.token_hex(16)); return "http://127.0.0.1:%d/entrer?p=%s.%s%s" % (port, t, _signe(t), plus)

def port_ouvert():
    """Le port de la page si GUSTAVE la sert en ce moment, sinon 0."""
    try:
        p = json.load(open(os.path.join(G.DOSSIER, "page-locale.json"), encoding="utf-8"))["port"]; c = http.client.HTTPConnection("127.0.0.1", p, timeout=3); c.request("GET", "/api/etat"); r = c.getresponse(); return p if r.status == 401 and b'"ici"' in r.read() else 0
    except (OSError, ValueError, KeyError, http.client.HTTPException): return 0

def navigateurs():
    """Ceux qui savent ouvrir une page en fenêtre d'application, sans onglets ni barre d'adresse."""
    if sys.platform == "win32":
        L = [os.path.join(os.environ.get(b, ""), *c.split("/")) for c in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe", "BraveSoftware/Brave-Browser/Application/brave.exe") for b in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA") if os.environ.get(b)]
        return [x for x in L if os.path.isfile(x)]
    if sys.platform == "darwin": return [x for x in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge") if os.path.isfile(x)]
    return [x for x in map(shutil.which, ("chromium", "google-chrome", "microsoft-edge", "brave-browser")) if x]

def fenetre(port, plus="", taille="1100,780"):
    """Ouvre la page dans une fenêtre à elle ; à défaut, dans le navigateur habituel."""
    a = adresse(port, plus)
    for x in navigateurs():
        try: subprocess.Popen([x, "--app=" + a, "--window-size=" + taille], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return True
        except OSError: pass
    import webbrowser
    return webbrowser.open(a)
