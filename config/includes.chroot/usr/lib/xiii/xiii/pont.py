# OS XIII — le pont de GUSTAVE : laisse la Suite XIII, ouverte dans le navigateur de ce PC, lui poser une question.
# Une porte à part du moteur, sur 127.0.0.1:8014, invisible depuis le réseau. Elle ne donne que la parole : aucun outil, aucun fichier, aucune action.
# Pour passer, il faut les trois : être une page de la Suite XIII (SITES), avoir recopié le code affiché par CE PC, garder le jeton reçu en échange.
# Le jeton ne vaut que pour l'adresse qui l'a obtenu ; seule son empreinte est gardée ici. Aucune interface graphique : sert aussi hors d'OS XIII.
# Application développée par Matthieu Lamotte.
import hashlib, hmac, http.client, http.server, json, os, secrets, subprocess, sys, threading, time
from . import gustave as G

PORT = 8014
# adresses exactes : les aperçus de Netlify (« deploy-preview-… ») portent le code de n'importe qui, ils n'y entrent jamais
SITES = {"https://suite-xiii.netlify.app": "Suite XIII", "https://beta--suite-xiii.netlify.app": "Suite XIII (beta)",
         **{"http://127.0.0.1:%d" % p: "Suite XIII hors ligne" for p in range(8713, 8723)}}
DUREE, ESSAIS, TAILLE = 180, 5, 1 << 20               # code valable 3 minutes et 5 essais ; question d'un mégaoctet au plus
_verrou, _demande, _affiches, _places = threading.Lock(), {}, [], threading.BoundedSemaphore(2)

def fichier(): return os.path.join(G.DOSSIER, "sites.json")

def sites():
    """Les sites associés : [{id, site, depuis, jeton (empreinte)}]."""
    try:
        with open(fichier(), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return []

def _ecrire(L):
    os.makedirs(G.DOSSIER, exist_ok=True); t = fichier() + ".tmp"
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f: json.dump(L, f)
    os.replace(t, fichier())

def retirer(i):
    with _verrou: _ecrire([x for x in sites() if x["id"] != i])

def _empreinte(t): return hashlib.sha256(t.encode()).hexdigest()

def associe(site, jeton):
    """L'association de ce jeton pour ce site, ou None."""
    e = _empreinte(jeton or "")
    return next((x for x in sites() if x["site"] == site and hmac.compare_digest(x["jeton"], e)), None)

def montrer(code, nom):
    """Affiche le code sur l'écran de ce PC, sans bloquer."""
    t, m = "GUSTAVE", "%s veut poser des questions à GUSTAVE.\n\nCode à recopier : %s %s\n\nVous n'avez rien demandé ? Ignorez ce message." % (nom, code[:3], code[3:])
    if sys.platform == "win32":
        import ctypes
        threading.Thread(target=lambda: ctypes.windll.user32.MessageBoxW(None, m, t, 0x40 | 0x40000), daemon=True).start()          # information, au premier plan
        return
    try: subprocess.Popen(["osascript", "-e", "on run a", "-e", "display dialog (item 1 of a) with title (item 2 of a) buttons {\"OK\"} giving up after 180", "-e", "end run", m, t] if sys.platform == "darwin"
                          else ["notify-send", "-a", t, "-i", "xiii-gustave", "-u", "critical", "-t", str(DUREE * 1000), "Code pour la Suite XIII : %s %s" % (code[:3], code[3:]),
                                "%s veut poser des questions à GUSTAVE. Vous n'avez rien demandé ? Ignorez ce message." % nom], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError: pass

def demander_code(site):
    """Une nouvelle demande d'association : affiche un code ici, rend son numéro. None si on en demande trop."""
    t = time.time()
    with _verrou:
        _affiches[:] = [x for x in _affiches if x > t - 600]
        if len(_affiches) >= 6 or (_affiches and _affiches[-1] > t - 3): return None         # une page ne doit pas pouvoir couvrir l'écran de messages
        _affiches.append(t); _demande.clear()
        _demande.update(id=secrets.token_urlsafe(9), site=site, code="%06d" % secrets.randbelow(10 ** 6), fin=t + DUREE, essais=ESSAIS)
        code, i = _demande["code"], _demande["id"]
    montrer(code, SITES[site]); return i

def verifier_code(site, i, code):
    """Le jeton si le code est bon, sinon une phrase : (jeton, erreur)."""
    with _verrou:
        d = _demande
        if not d or d["id"] != i or d["site"] != site or time.time() > d["fin"]: return None, "Ce code n'est plus valable. Demandez-en un autre."
        d["essais"] -= 1
        if not hmac.compare_digest(d["code"], code):
            if d["essais"] > 0: return None, "Ce n'est pas le bon code. Encore %d essai%s." % (d["essais"], "s" if d["essais"] > 1 else "")
            d.clear(); return None, "Trop d'essais. Demandez un autre code."
        d.clear(); jeton = secrets.token_urlsafe(32)
        _ecrire(([x for x in sites() if x["site"] != site] + [{"id": secrets.token_hex(4), "site": site, "depuis": int(time.time()), "jeton": _empreinte(jeton)}])[-20:])
        return jeton, ""

def etat(lie):
    """Ce que la Suite a besoin de savoir ; le détail seulement une fois associée."""
    d = {"nom": "GUSTAVE", "pont": 1, "associe": bool(lie), "pret": G.pret()}
    if lie: e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")); d.update(modele=p[1] if p else "", contexte=e.get("ctx", 0), message=G.message_etat())
    return d

def question(c):
    """Seulement ce qui sert à parler : jamais d'outil, de fichier ni d'option du moteur venus de la page."""
    M = [{"role": m["role"], "content": m["content"]} for m in c["messages"]]
    if not M or len(M) > 200 or any(m["role"] not in ("system", "user", "assistant") or not isinstance(m["content"], str) for m in M): raise ValueError
    n = c.get("max_tokens"); p = G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier()
    d = dict(p[6], model="gustave", messages=M, stream=bool(c.get("stream")), max_tokens=min(n, 8000) if type(n) is int and n > 0 else 4000, chat_template_kwargs={"enable_thinking": False})
    if c.get("json") is True: d["response_format"] = {"type": "json_object"}
    return d

class Porte(http.server.BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "GUSTAVE", "", 30
    def log_message(self, *_a): pass

    def rendre(self, code, d=None):
        b = json.dumps(d or {}, ensure_ascii=False).encode()
        self.send_response(code); self.entetes(); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def entetes(self):
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Vary", "Origin")
        if self.site: self.send_header("Access-Control-Allow-Origin", self.site)

    def entree(self):
        """Vrai si la demande vient d'une page de la Suite, à cette adresse même (un site piégé peut faire pointer son nom vers 127.0.0.1)."""
        o = self.headers.get("Origin"); self.site = o if o in SITES else None; self.close_connection = True
        if self.site and self.headers.get("Host") == "127.0.0.1:%d" % self.server.server_port: return True
        self.site = None; self.rendre(403, {"error": {"message": "Refusé"}}); return False

    def lie(self): return associe(self.site, self.headers.get("Authorization", "").removeprefix("Bearer "))

    def do_OPTIONS(self):
        if not self.entree(): return
        self.send_response(204); self.entetes(); self.send_header("Access-Control-Allow-Methods", "GET, POST"); self.send_header("Access-Control-Allow-Headers", "authorization, content-type")
        self.send_header("Access-Control-Allow-Private-Network", "true"); self.send_header("Access-Control-Max-Age", "600"); self.end_headers()

    def do_GET(self):
        if not self.entree(): return
        if self.path == "/xiii/etat": return self.rendre(200, etat(self.lie()))
        if self.path == "/v1/models" and self.lie(): return self.rendre(200, {"data": [{"id": "gustave"}]})
        self.rendre(404)

    def do_POST(self):
        if not self.entree(): return
        try:
            n = int(self.headers.get("Content-Length", "")); assert 0 <= n <= TAILLE
            if not self.headers.get("Content-Type", "").startswith("application/json"): raise ValueError        # oblige le navigateur à demander la permission d'abord
            c = json.loads(self.rfile.read(n) or b"{}"); assert isinstance(c, dict)
        except (ValueError, AssertionError): return self.rendre(400, {"error": {"message": "Demande illisible ou trop longue"}})
        if self.path == "/xiii/code":
            i = demander_code(self.site); return self.rendre(200, {"demande": i}) if i else self.rendre(429, {"error": {"message": "Trop de codes demandés. Attendez quelques minutes."}})
        if self.path == "/xiii/associer":
            j, e = verifier_code(self.site, c.get("demande"), "".join(x for x in str(c.get("code", "")) if x in "0123456789")); return self.rendre(200, {"jeton": j}) if j else self.rendre(403, {"error": {"message": e}})
        lie = self.lie()
        if not lie: return self.rendre(401, {"error": {"message": "Ce navigateur n'est plus associé à GUSTAVE"}})
        if self.path == "/xiii/dissocier": retirer(lie["id"]); return self.rendre(200)
        if self.path != "/v1/chat/completions": return self.rendre(404)
        try: d = question(c)
        except (ValueError, KeyError, TypeError): return self.rendre(400, {"error": {"message": "Question incorrecte"}})
        if not G.eveille(): return self.rendre(503, {"error": {"message": G.message_etat()}})
        if not _places.acquire(blocking=False): return self.rendre(429, {"error": {"message": "GUSTAVE répond déjà à deux questions"}})
        try: self.passer(d)
        finally: _places.release()

    def passer(self, d):
        """La réponse du moteur, au fil de l'eau. La page se ferme : la connexion aussi, et le moteur s'arrête de calculer."""
        h = http.client.HTTPConnection("127.0.0.1", G.PORT, timeout=900); commence = False
        try:
            h.request("POST", "/v1/chat/completions", json.dumps(d).encode(), G.entetes()); r = h.getresponse()
            if r.status >= 400:
                long = b"exceed" in r.read(4000) and r.status == 400
                return self.rendre(413 if long else 502, {"error": {"message": "Demande trop longue pour le modèle de ce PC. Choisissez-en un plus grand dans GUSTAVE." if long else "Le moteur de GUSTAVE a refusé (%d)" % r.status}})
            commence = True; self.send_response(200); self.entetes(); self.send_header("Content-Type", r.headers.get("Content-Type", "application/json")); self.end_headers()
            while True:
                b = r.read1(65536)
                if not b: break
                self.wfile.write(b); self.wfile.flush()
        except (OSError, http.client.HTTPException):
            if not commence: self.rendre(502, {"error": {"message": "Le moteur de GUSTAVE ne répond plus"}})
        finally: h.close()

class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = sys.platform != "win32"          # sous Windows, ce réglage laisserait un autre programme prendre la même porte
    def handle_error(self, *_a): pass                                             # page fermée en cours de réponse

def ouvrir(port=None):
    """Ouvre la porte en arrière-plan. None si elle est déjà prise."""
    try: s = Serveur(("127.0.0.1", PORT if port is None else port), Porte)
    except OSError: return None
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s
