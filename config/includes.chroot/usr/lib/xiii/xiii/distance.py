# OS XIII — GUSTAVE Web (GD3) : la conversation de l'OS dans une page, pour le téléphone et les autres ordinateurs.
# La porte n'écoute que sur ce PC (127.0.0.1:8015) ; seul Tailscale y amène les autres appareils (liaison.py). Elle n'est ouverte que si l'accès à distance l'est.
# Il faut en plus être un appareil associé : le code affiché par ce PC sert une fois, dix minutes ; seule l'empreinte du jeton est gardée ici.
# Mêmes garde-fous que devant l'écran : tout ce qui demande un accord l'attend dans la page, à chaque fois.
# Application développée par Matthieu Lamotte.
import datetime, hashlib, hmac, http.server, json, mimetypes, os, re, secrets, socket, sys, threading, time, urllib.parse
from . import config, gustave as G, liaison

PAGES = "/usr/share/xiii/gustave-web"
FICHIERS = {"/": "index.html", "/page.js": "page.js", "/page.css": "page.css", "/icone.png": "icone.png", "/gustave.webmanifest": "gustave.webmanifest"}
VALIDE, ESSAIS, TEXTE, FICHIER = 600, 10, 1 << 18, 200 << 20         # code : dix minutes, dix essais ; fichier joint : 200 Mo au plus
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"                         # sans les signes qui se confondent
BISCUIT = "__Host-gustave"
_verrou = threading.RLock(); _fils = {}

# --- appareils
def _f_appareils(): return os.path.join(G.DOSSIER, "appareils.json")
def _f_code(): return os.path.join(G.DOSSIER, "code-appareil.json")
def _lire(f, sinon):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return sinon
def _empreinte(t): return hashlib.sha256(t.encode()).hexdigest()

def appareils(): return _lire(_f_appareils(), [])
def _ecrire(L): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f_appareils(), L, 0o600, ensure_ascii=False)
def retirer(i): _ecrire([x for x in appareils() if x["id"] != i])

def nouveau_code():
    """Le code à scanner ou à recopier. Demandé par Paramètres, vérifié par le service : il passe par un fichier privé."""
    c = "".join(secrets.choice(ALPHABET) for _ in range(8)); os.makedirs(G.DOSSIER, exist_ok=True)
    config.ecrire_json(_f_code(), {"code": _empreinte(c), "fin": time.time() + VALIDE, "essais": ESSAIS}, 0o600); return c

def associer(code, nom):
    """Le jeton de ce nouvel appareil, ou None."""
    with _verrou:
        d = _lire(_f_code(), None); c = re.sub(r"[^A-Z0-9]", "", str(code).upper())
        if not d or time.time() > d["fin"] or d["essais"] < 1: return None
        if not hmac.compare_digest(d["code"], _empreinte(c)): d["essais"] -= 1; config.ecrire_json(_f_code(), d, 0o600); return None
        os.remove(_f_code()); j = secrets.token_urlsafe(32); nom = re.sub(r"[^\w .'()-]", "", str(nom)).strip()[:40] or "Appareil"
        _ecrire((appareils() + [{"id": secrets.token_hex(4), "nom": nom, "depuis": int(time.time()), "vu": int(time.time()), "jeton": _empreinte(j)}])[-20:])
    G.notifier("Nouvel appareil : " + nom, "Il peut parler à GUSTAVE à distance. Ce n'est pas vous ? Retirez-le dans Paramètres › GUSTAVE › Accès à distance."); return j

def appareil(jeton):
    e = _empreinte(jeton or "")
    with _verrou:
        L = appareils(); x = next((x for x in L if hmac.compare_digest(x["jeton"], e)), None)
        if x and time.time() - x["vu"] > 300: x["vu"] = int(time.time()); _ecrire(L)
        return x

# --- conversations
IMAGE = re.compile(r"(?:Image créée|Capture enregistrée) : (.+\.png)$")
CID = re.compile(r"[\w-]{1,40}")

def _montrer(messages):
    """Ce qui se montre d'une conversation enregistrée : les outils restent dans le PC, sauf leurs images."""
    R = []
    for i, m in enumerate(messages):
        c = m.get("content")
        if m["role"] == "user": R.append({"t": "moi", "texte": c})
        elif m["role"] == "assistant" and c: R.append({"t": "reponse", "texte": c})
        elif m["role"] == "tool" and IMAGE.match(c or ""): R.append({"t": "image", "n": i})
    return R

class Fil:
    """Une conversation suivie depuis la page. Sert d'« écran » au dialogue : ce qu'il dit part en événements numérotés, qu'on peut reprendre après une coupure."""
    def __init__(self, cid):
        from . import cerveau as C
        self.id = cid; self.d = C.Dialogue(self); self.c = threading.Condition(); self.E = []; self.brouillon = None; self.occupe = False; self.accords = {}; self.lu = 0
        self.fichier = os.path.join(C.HISTO, cid + ".json"); self.relire()

    def relire(self):
        """La même conversation a pu continuer dans la fenêtre du PC."""
        try: t = os.stat(self.fichier).st_mtime_ns
        except OSError: return
        if t != self.lu and not self.occupe: self.lu = t; self.d.messages = self.d.messages[:1] + [m for m in _lire(self.fichier, {}).get("messages", []) if m["role"] != "system"]

    def garder(self):
        u = next((m["content"] for m in self.d.messages if m["role"] == "user"), None)
        if not u: return
        os.makedirs(os.path.dirname(self.fichier), exist_ok=True); config.ecrire_json(self.fichier, {"titre": u[:60].split("\n")[0], "messages": self.d.messages}, 0o600, ensure_ascii=False); self.lu = os.stat(self.fichier).st_mtime_ns

    def dire(self, t, **k):
        with self.c: self.brouillon = None; self.E.append(dict(k, t=t)); self.c.notify_all()

    # l'écran du dialogue
    def flux(self, t):
        with self.c: self.brouillon = t; self.c.notify_all()
    def reponse(self, t): self.dire("reponse", texte=t)
    def outil(self, t): self.dire("outil", texte=t.split("\n")[0])
    def etat(self, t): self.dire("etat", texte=t)
    def resultat(self, _n, r):
        if IMAGE.match(r): self.dire("image", n=-1, f=IMAGE.match(r).group(1))
    def autoriser(self, texte):
        n = secrets.token_hex(4); ev = threading.Event(); self.accords[n] = [ev, False]; self.dire("accord", n=n, texte=texte); fin = time.time() + 12 * 3600
        while not ev.wait(.3) and not self.d.arret.is_set() and time.time() < fin: pass
        ok = self.accords.pop(n)[1] and not self.d.arret.is_set(); self.dire("choix", n=n, ok=ok); return ok

    def demander(self, texte):
        self.relire(); self.base = len(self.d.messages); self.occupe = True; self.E.clear(); self.dire("moi", texte=texte)
        def travail():
            try: self.d.demander(texte)
            except Exception as e: print("distance :", e, file=sys.stderr); self.reponse("Je n'arrive pas à joindre le modèle : %s" % e)
            self.occupe = False
            try: self.garder()
            except OSError as e: print("distance :", e, file=sys.stderr)
            self.dire("fin")
        threading.Thread(target=travail, daemon=True).start()

def fil(cid, creer=False):
    with _verrou:
        if cid not in _fils:
            from . import cerveau as C
            if not creer and not os.path.exists(os.path.join(C.HISTO, cid + ".json")): return None
            for k in [k for k, f in _fils.items() if not f.occupe][:max(0, len(_fils) - 7)]: del _fils[k]
            _fils[cid] = Fil(cid)
        return _fils[cid]

def recevoir(nom, n, lire):
    """Range un fichier envoyé par l'appareil dans Téléchargements/GUSTAVE, sans jamais en remplacer un. Rend son chemin, écrit avec ~."""
    from gi.repository import GLib
    d = os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~/Téléchargements"), "GUSTAVE"); os.makedirs(d, exist_ok=True)
    nom = re.sub(r"[^\w .()-]", "_", os.path.basename(nom.replace("\\", "/"))).strip(" .")[-100:] or "fichier"; b, e = os.path.splitext(nom); i = 1
    while True:
        p = os.path.join(d, nom if i == 1 else "%s (%d)%s" % (b, i, e))
        try: o = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600); break
        except FileExistsError: i += 1
    try:
        with open(o, "wb") as f:
            while n:
                x = lire(min(n, 1 << 20))
                if not x: raise OSError("coupé")
                f.write(x); n -= len(x)
    except OSError: os.remove(p); raise
    return p.replace(os.path.expanduser("~"), "~", 1)

# --- la porte
class Porte(http.server.BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "GUSTAVE", "", 60
    def log_message(self, *_a): pass

    def rendre(self, code, d=None, genre="application/json; charset=utf-8", **plus):
        b = d if isinstance(d, bytes) else json.dumps(d or {}, ensure_ascii=False).encode()
        self.send_response(code); self.entetes(genre); self.send_header("Content-Length", str(len(b)))
        for k, v in plus.items(): self.send_header(k.replace("_", "-"), v)
        self.end_headers(); self.wfile.write(b)

    def entetes(self, genre):
        self.send_header("Content-Type", genre); self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")

    def entree(self, ecrit=False):
        """Adresse de la liaison privée (ou ce PC) : un site piégé qui ferait pointer son nom ici est refusé. Une page d'ailleurs ne peut rien envoyer."""
        self.close_connection = True; h = self.headers.get("Host", ""); nu = h.rsplit(":", 1)[0]
        ok = nu.endswith(".ts.net") or h == "127.0.0.1:%d" % self.server.server_port
        if ok and ecrit: ok = self.headers.get("Origin") in ("https://" + h, "http://" + h if nu == "127.0.0.1" else None)
        if not ok: self.rendre(403, {"erreur": "Refusé"})
        return ok

    def lie(self):
        m = re.search(r"(?:^|;\s*)%s=([\w-]+)" % BISCUIT, self.headers.get("Cookie", "")); a = appareil(m.group(1)) if m else None
        if not a: self.rendre(401, {"erreur": "Cet appareil n'est pas associé"})
        return a

    def do_GET(self):
        if not self.entree(): return
        u = urllib.parse.urlsplit(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path in FICHIERS:
            f = os.path.join(PAGES, FICHIERS[u.path])
            try: return self.rendre(200, open(f, "rb").read(), "application/manifest+json" if f.endswith("manifest") else mimetypes.guess_type(f)[0] + ("; charset=utf-8" if not f.endswith("png") else ""))
            except OSError: return self.rendre(404)
        a = self.lie()
        if not a: return
        if u.path == "/api/etat":
            from . import cerveau as C
            e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")); local = C.moteur()[1] == "gustave"
            return self.rendre(200, {"pc": socket.gethostname(), "appareil": a["nom"], "pret": not local or G.pret(), "message": G.message_etat() if local else "", "modele": (p[1] if p else "") if local else C.EN_LIGNE.get(C.choix(), ("OpenJarvis",))[0]})
        if u.path == "/api/conversations":
            from . import cerveau as C
            return self.rendre(200, {"liste": [{"id": i, "titre": t, "date": int(d), "occupe": i in _fils and _fils[i].occupe} for i, t, d in C.conversations()]})
        f = fil(q["id"]) if CID.fullmatch(q.get("id", "")) else None
        if not f: return self.rendre(404, {"erreur": "Conversation introuvable"})
        if u.path == "/api/conversation":
            f.relire(); return self.rendre(200, {"id": f.id, "occupe": f.occupe, "messages": _montrer(f.d.messages[1:] if not f.occupe else self.avant(f))})
        if u.path == "/api/image": return self.image(f, q)
        if u.path == "/api/suivre": return self.suivre(f, q)
        self.rendre(404)

    def avant(self, f):
        """Réponse en cours : la suite vient par /api/suivre, elle ne doit pas paraître deux fois."""
        return f.d.messages[1:f.base]

    def image(self, f, q):
        """Seulement une image que GUSTAVE a annoncée dans cette conversation, jamais un chemin venu de la page."""
        try: n = int(q.get("n", "")); e = f.E[int(q["e"])] if n < 0 else None; p = e["f"] if e else IMAGE.match(f.d.messages[1 + n]["content"]).group(1); b = open(p, "rb").read()
        except (ValueError, KeyError, IndexError, AttributeError, TypeError, OSError): return self.rendre(404)
        self.rendre(200, b, "image/png")

    def suivre(self, f, q):
        """Événements au fil de l'eau. « depuis » : le numéro du prochain attendu, pour reprendre après une coupure du réseau."""
        try: i = max(0, int(q.get("depuis", 0)))
        except ValueError: i = 0
        self.send_response(200); self.entetes("text/event-stream; charset=utf-8"); self.send_header("X-Accel-Buffering", "no"); self.end_headers(); vu = None
        try:
            while True:
                with f.c:
                    if i >= len(f.E) and f.brouillon in (None, vu) and f.occupe: f.c.wait(15)
                    L = [dict(e, i=k) for k, e in enumerate(f.E[i:], i)]; b = f.brouillon; fini = not f.occupe
                for e in L: e.pop("f", None); self.wfile.write(b"data: " + json.dumps(e, ensure_ascii=False).encode() + b"\n\n")
                i += len(L); vu = None if L else vu
                if b is not None and b != vu: vu = b; self.wfile.write(b"data: " + json.dumps({"t": "flux", "texte": b}, ensure_ascii=False).encode() + b"\n\n")
                elif not L: self.wfile.write(b": \n\n")               # garde la liaison ouverte
                self.wfile.flush()
                if any(e["t"] == "fin" for e in L) or (fini and not L): return
                time.sleep(.08)
        except OSError: pass                                         # téléphone en veille : la réponse continue ici

    def do_POST(self):
        if not self.entree(True): return
        try: n = int(self.headers.get("Content-Length", "")); assert n >= 0
        except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible"})
        u = urllib.parse.urlsplit(self.path)
        if u.path == "/api/fichier":
            if not self.lie(): return
            if not 0 < n <= FICHIER: return self.rendre(413, {"erreur": "Fichier vide ou de plus de 200 Mo"})
            try: return self.rendre(200, {"chemin": recevoir(dict(urllib.parse.parse_qsl(u.query)).get("nom", ""), n, self.rfile.read)})
            except OSError: return self.rendre(507, {"erreur": "Le fichier n'est pas arrivé en entier, ou le disque du PC est plein"})
        try:
            assert n <= TEXTE and self.headers.get("Content-Type", "").startswith("application/json"); c = json.loads(self.rfile.read(n) or b"{}"); assert isinstance(c, dict)
        except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible ou trop longue"})
        if u.path == "/api/associer":
            j = associer(c.get("code", ""), c.get("nom", ""))
            if not j: time.sleep(.5); return self.rendre(403, {"erreur": "Ce code n'est pas bon, ou il n'est plus valable. Affichez-en un autre sur le PC."})
            return self.rendre(200, {}, Set_Cookie="%s=%s; Path=/; Max-Age=31536000; Secure; HttpOnly; SameSite=Strict" % (BISCUIT, j))
        a = self.lie()
        if not a: return
        if u.path == "/api/quitter": retirer(a["id"]); return self.rendre(200, {}, Set_Cookie=BISCUIT + "=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Strict")
        cid = str(c.get("id") or "")
        if u.path == "/api/demander": return self.demander(cid, c)
        f = fil(cid) or _fils.get(cid) if CID.fullmatch(cid) else None
        if not f: return self.rendre(404, {"erreur": "Conversation introuvable"})
        if u.path == "/api/arreter": f.d.arret.arreter(); return self.rendre(200)
        if u.path == "/api/accord":
            x = f.accords.get(str(c.get("n")))
            if not x: return self.rendre(404, {"erreur": "Cette demande n'attend plus de réponse"})
            x[1] = c.get("ok") is True; x[0].set(); return self.rendre(200)
        self.rendre(404)

    def demander(self, cid, c):
        t = c.get("texte"); J = c.get("fichiers") or []
        if not isinstance(t, str) or not isinstance(J, list) or len(J) > 10 or not all(isinstance(x, str) for x in J) or not (t.strip() or J): return self.rendre(400, {"erreur": "Écrivez une demande"})
        if cid and not CID.fullmatch(cid): return self.rendre(400, {"erreur": "Conversation incorrecte"})
        from . import cerveau as C
        if C.moteur()[1] == "gustave" and not G.pret(): return self.rendre(503, {"erreur": G.message_etat()})
        with _verrou:
            if cid.startswith("prog-"): cid = ""                     # le compte rendu d'une tâche programmée reste tel quel
            f = fil(cid) if cid else fil(datetime.datetime.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2), True)
            if not f: return self.rendre(404, {"erreur": "Conversation introuvable"})
            if f.occupe: return self.rendre(409, {"erreur": "GUSTAVE répond déjà ici"})
            if sum(x.occupe for x in _fils.values()) >= 2: return self.rendre(429, {"erreur": "GUSTAVE répond déjà à deux conversations"})
            f.demander("\n".join([t.strip() or "Voici un fichier."] + ["Fichier joint : " + x[:300] for x in J]))
        self.rendre(200, {"id": f.id})

class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = True
    def handle_error(self, *_a): pass

def ouvrir(port=None):
    try: s = Serveur(("127.0.0.1", liaison.PORT if port is None else port), Porte)
    except OSError: return None
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def veiller():
    """La porte suit l'interrupteur de Paramètres, sans redémarrer GUSTAVE."""
    def boucle():
        s = None
        while True:
            on = bool(G.reglage().get("distance"))
            if on and not s: s = ouvrir()
            elif not on and s: s.shutdown(); s.server_close(); s = None
            time.sleep(3)
    threading.Thread(target=boucle, daemon=True).start()
