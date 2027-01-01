# OS XIII — GUSTAVE pour Gustav0, le boîtier de bureau : il écoute et parle, ce PC réfléchit.
#   Une porte à part, sur le réseau de la maison seulement (port 8016, chiffrée). Elle n'est ouverte que si un boîtier est associé, ou pendant qu'on en associe un.
#   Association : le code affiché ici se recopie sur la page web de Gustav0. Il sert aussi à prouver, des deux côtés, que personne ne s'est glissé au milieu.
#   Une voix ne prouve pas qui parle. Donc : ce qui modifie quelque chose attend un accord sur le téléphone ou ce PC, et messages, agenda et fichiers
#   ne sont lus à voix haute que si on l'a permis pour ce boîtier (GUSTAVE › Réglages › Téléphone et accès à distance).
#   Réponse : une ligne JSON par phrase, dès qu'elle est prête, pour que Gustav0 parle sans attendre la fin.
# Application développée par Matthieu Lamotte.
import hashlib, hmac, http.server, ipaddress, json, os, re, secrets, shutil, socket, ssl, subprocess, sys, threading, time
from . import accords as A, certificat, distance as D, ecoute as E, emprunt, gustave as G, pousser

PORT, OUBLI = 8016 if sys.platform == "linux" else 8017, 300                                              # cinq minutes sans parler : nouvelle conversation
CONSIGNE = ("Tu es GUSTAVE. Tu parles à voix haute, par Gustav0, un petit appareil posé sur un bureau. Tu tutoies.\n"
            "Réponds en une à trois phrases courtes, comme à l'oral : ni liste, ni titre, ni adresse web, ni code. Écris les nombres et les unités comme ils se disent. "
            "Si tu ne sais pas, dis-le en une phrase. Tu n'as accès à aucun fichier, message ou agenda.")
VOIX = "(Réponse lue à voix haute : une à trois phrases courtes, sans liste, sans adresse web, sans chemin de fichier.)"
SANS_ACCORD = ("ajouter_tache", "garder_memo", "ajouter_evenement")  # ajouter se défait d'un mot, et ne montre rien à personne
_verrou = threading.RLock(); _suite = {}

def boitiers(): return [a for a in D.appareils() if a.get("genre") == "boitier"]
def voisins(): return [a for a in D.appareils() if a.get("genre") == "voisin"]        # PC de la maison à qui celui-ci prête son modèle (emprunt.py)
def _certificat():
    """Propre à ce PC, fait une fois. Gustav0 en retient l'empreinte : aucun autre PC ne peut se faire passer pour celui-ci."""
    c, k = (os.path.join(G.DOSSIER, "boitier." + x) for x in ("crt", "key"))
    if not (os.path.exists(c) and os.path.exists(k)):
        os.makedirs(G.DOSSIER, exist_ok=True); vieux = os.umask(0o077)
        try: subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-days", "7300", "-subj", "/CN=gustave", "-keyout", k, "-out", c], check=True, capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):                # pas d'openssl sur ce système
            for f, t in zip((c, k), certificat.fabriquer()):
                with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="ascii") as o: o.write(t)
        finally: os.umask(vieux)
    return c, k
def empreinte(): return hashlib.sha256(ssl.PEM_cert_to_DER_cert(open(_certificat()[0]).read())).hexdigest()

# --- association
def cle_du_code(c): return hashlib.pbkdf2_hmac("sha256", re.sub(r"[^A-Z0-9]", "", c.upper()).encode(), b"GUSTAVE boitier", 200000).hex()
def _f_code(): return os.path.join(G.DOSSIER, "code-boitier.json")
def nouveau_code():
    c = "".join(secrets.choice(D.ALPHABET) for _ in range(8)); os.makedirs(G.DOSSIER, exist_ok=True)
    D.config.ecrire_json(_f_code(), {"k": cle_du_code(c), "fin": time.time() + D.VALIDE, "essais": D.ESSAIS}, 0o600); return c
def _attendu():
    d = D._lire(_f_code(), None); return d if d and time.time() < d["fin"] and d["essais"] > 0 else None
def _preuve(k, *x): return hmac.new(k.encode(), "|".join(x).encode(), hashlib.sha256).hexdigest()

def associer(c):
    """{jeton, nom, preuve}, ou None. La preuve porte sur le certificat que Gustav0 a vu : si ce n'est pas le nôtre, quelqu'un est au milieu."""
    with _verrou:
        d = _attendu(); n = str(c.get("nonce"))
        if not d or not re.fullmatch(r"[0-9a-f]{32}", n): return None
        if not hmac.compare_digest(_preuve(d["k"], "boitier", empreinte(), n), str(c.get("preuve"))): d["essais"] -= 1; D.config.ecrire_json(_f_code(), d, 0o600); return None
        os.remove(_f_code()); j = secrets.token_urlsafe(32); pc = c.get("genre") == "pc"; nom = D.nettoyer_nom(c.get("nom") or ("PC" if pc else "Gustav0")); D.inscrire(nom, j, genre="voisin" if pc else "boitier", perso=False)
    A.noter(nom, "PC relié" if pc else "Appareil associé"); G.notifier("%s est relié" % nom, "Il peut réfléchir avec le modèle de ce PC, sans accès à vos fichiers." if pc else "Il peut poser des questions au GUSTAVE de ce PC."); return {"jeton": j, "nom": socket.gethostname(), "preuve": _preuve(d["k"], "pc", empreinte(), n, j)}

# --- de l'écrit à l'oral
def a_dire(t):
    t = re.sub(r"```.*?(```|$)", " ", t, flags=re.S); t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t); t = re.sub(r"\s*:?\s*https?://\S+", "", t); t = re.sub(r"(?:~|/home/\w+)(?:/[^\s,;]+)*/([^\s/,;]+)", r"\1", t); t = re.sub(r"[*_`#]+", "", t)
    L = [re.sub(r"^\s*(?:[-•]|\d+[.)])\s+", "", l).strip() for l in t.split("\n")]; L = [l for l in L if l and not re.fullmatch(r"[|\s:-]+", l)]
    return re.sub(r"\s+", " ", " ".join(l if re.search(r"[.!?…:,;]$", l) else l + "." for l in L)).strip()

class Oral:
    """L'écran du dialogue, pour une voix : chaque phrase part dès qu'elle est finie."""
    voix = True
    MAXI = 700                                                       # une minute de parole : au-delà, la suite est à lire
    def __init__(self, sortir, nom): self.sortir, self.nom, self.dit, self.coupe = sortir, nom, "", False
    def _phrases(self, t, fini):
        if self.coupe: return
        if not t.startswith(self.dit): return                        # le texte déjà dit a changé de forme : on attend la fin plutôt que de se répéter
        r = t[len(self.dit):]; m = None if fini else list(re.finditer(r"[.!?…](?=\s+[A-ZÀ-Ý«\d])", r)); n = len(r) if fini else m[-1].end() if m else 0
        if r[:n].strip():
            self.dit += r[:n]; self.sortir({"dit": r[:n].strip()})
            if len(self.dit) > self.MAXI: self.coupe = True; self.sortir({"dit": "La suite est sur ton ordinateur."})
    def flux(self, t): self._phrases(a_dire(t), False)
    def reponse(self, t):
        t = a_dire(t); self.dit = os.path.commonprefix([self.dit, t]) if not t.startswith(self.dit) else self.dit
        self._phrases(t, True); self.dit = ""
    def outil(self, t): self.sortir({"fait": t.split("\n")[0][:120]})
    def etat(self, t): pass
    def resultat(self, n, r): pass
    def autoriser(self, t):
        """L'accord vient d'un écran, jamais de la voix. Gustav0 le dit et se remet à écouter ; le travail reprend ici quand on a répondu."""
        n = A.deposer(t, self.nom); self.sortir({"dit": "Il me faut ton accord, sur ton téléphone ou sur ton ordinateur.", "attend": True}); pousser.envoyer("GUSTAVE attend ton accord", t.split("\n")[0], "/#accords")
        try: p = subprocess.Popen(["notify-send", "-a", "GUSTAVE", "-i", "xiii-gustave", "-u", "critical", "--wait", "-A", "oui=Autoriser", "-A", "non=Refuser", "GUSTAVE attend votre accord", t[:400]], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError: p = None
        def locale():
            if p and p.poll() is not None and p.stdout and not p.stdout.closed:
                r = p.stdout.read().strip(); p.stdout.close()
                if r in ("oui", "non"): A.repondre(n, r == "oui")
            return A.arrete()
        try: return A.attendre(n, locale)
        finally: p and p.poll() is None and p.terminate()

def dialogue(a, ecran):
    from . import cerveau as C
    if not a.get("perso"): return C.Dialogue(ecran, outils=[o for o in C.OUTILS if o[0] == "chercher_web"], consignes=lambda: CONSIGNE)      # sans les outils du PC, le guide des petits modèles, qui lit les fichiers lui-même, ne s'active pas
    class Voix(C.Dialogue):
        def a_confirmer(self, o, args): return o[0] not in SANS_ACCORD and super().a_confirmer(o, args)
    return Voix(ecran)

def repondre(a, texte, sortir):
    from . import cerveau as C
    with _verrou:
        d, t, occupe = _suite.get(a["id"], (None, 0, False))
        if not d or occupe or time.time() - t > OUBLI or d.perso != bool(a.get("perso")): d = dialogue(a, None); d.perso = bool(a.get("perso"))
        d.ecran = Oral(sortir, a["nom"]); _suite[a["id"]] = (d, time.time(), True)
    try: d.demander(texte, VOIX if a.get("perso") and not d.guides[0].convient() else "")
    except Exception as e: print("boitier :", e, file=sys.stderr); sortir({"erreur": "Je n'arrive pas à joindre mon modèle."})
    finally:
        with _verrou:
            if _suite.get(a["id"], (None,))[0] is d: _suite[a["id"]] = (d, time.time(), False)

# --- la porte
class Porte(http.server.BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "GUSTAVE", "", 20
    def log_message(self, *_a): pass
    def setup(self):
        self.request.settimeout(10); self.request = self.server.tls.wrap_socket(self.request, server_side=True); super().setup()        # la poignée de main se fait ici, pas dans la boucle qui accueille

    def finish(self):
        super().finish()
        try:                                                         # laisser l'autre lire jusqu'au bout : sous Windows, fermer trop tôt efface ce qu'il n'a pas encore reçu
            self.request.shutdown(socket.SHUT_WR); self.request.settimeout(1)
            while self.request.recv(65536): pass
        except (OSError, ValueError): pass
        self.request.close()                                         # la prise chiffrée a remplacé celle que le serveur referme

    reste = 0
    def lire(self, n): b = self.rfile.read(n); self.reste -= len(b); return b
    def rendre(self, code, d=None):
        while self.reste > 0 and self.reste < 4 << 20 and self.lire(min(self.reste, 65536)): pass        # refuser sans avoir lu couperait la liaison avant la réponse
        b = json.dumps(d or {}, ensure_ascii=False).encode(); self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def lie(self, genres=("boitier",)):
        a = D.appareil((self.headers.get("Authorization") or "").removeprefix("Bearer "))
        if a and a.get("genre") in genres and ipaddress.ip_address(self.client_address[0]).is_private: return a
        self.rendre(401, {"erreur": "Ce boîtier n'est plus associé"}); return None

    def partager(self, n=None):
        """Le même GUSTAVE sur un PC relié (GA11) : seulement si la personne l'a coché sur ce PC."""
        from . import partout
        a = self.lie(("voisin",))
        if not a: return
        if not partout.permis(a): return self.rendre(403, {"erreur": "À cocher aussi sur ce PC"})
        if n is not None and not 0 < n <= partout.MAXI: return self.rendre(413, {"erreur": "Trop gros"})
        if n: self.request.settimeout(120)
        s, d = partout.recevoir(a, self.lire(n) if n else None)
        if not isinstance(d, bytes): return self.rendre(s, d)
        self.send_response(s); self.send_header("Content-Type", "application/zip"); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)

    def do_GET(self):
        from . import ordis
        if self.path == "/partout": return self.partager()
        if self.path not in ("/etat", "/etat?parle"): return self.rendre(404)
        a = self.lie(("boitier", "voisin"))
        if not a: return
        if self.path == "/etat?parle" and a["genre"] == "boitier": E.chauffer()                  # il vient d'entendre son nom
        e = ordis.ici(); self.rendre(200, {k: e[k] for k in ("nom", "pret", "modele", "rang", "occupe", "arret") + (("prete", "ctx", "video") if a["genre"] == "voisin" else ())})

    def do_POST(self):
        try: self.reste = max(0, int(self.headers.get("Content-Length", "")))
        except ValueError: self.reste = 0
        if self.path == "/partout": return self.partager(self.reste)
        if self.path == "/ecouter":                                  # le son de la phrase, transcrit ici, jamais gardé (GS3)
            if not self.lie(): return
            try: n = int(self.headers.get("Content-Length", "")); assert 0 < n <= E.MAXI * 32000
            except (ValueError, AssertionError): return self.rendre(413, {"erreur": "Son trop long"})
            try: return self.rendre(200, {"texte": E.transcrire(self.lire(n))})
            except E.Pas as e: return self.rendre(503, {"erreur": str(e)})
        if self.path == "/modele":                                   # un autre PC emprunte notre modèle : du texte entre, du texte sort
            a = self.lie(("voisin",))
            if not a: return
            try: n = int(self.headers.get("Content-Length", "")); assert 0 < n <= emprunt.TAILLE; c = json.loads(self.lire(n)); assert isinstance(c, dict)
            except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible ou trop longue"})
            self.request.settimeout(300); return emprunt.preter(self, a["nom"], c)
        if self.path == "/pilote":                                   # un PC relié pilote celui-ci, s'il l'a permis (pilotage.py)
            a = self.lie(("voisin",))
            if not a: return
            from . import pilotage
            try: assert 0 < self.reste <= pilotage.MAXI * 2; c = json.loads(self.lire(self.reste)); assert isinstance(c, dict)
            except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible"})
            try: return self.rendre(200, pilotage.servir(a["nom"], c))
            except ValueError as e: return self.rendre(409, {"erreur": str(e)})
        if self.path == "/video":                                    # un PC relié demande une vidéo : un texte entre, un fichier sort (videos.py)
            a = self.lie(("voisin",))
            if not a: return
            try: assert 0 < self.reste <= 20000; c = json.loads(self.lire(self.reste)); assert isinstance(c, dict)
            except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible"})
            from . import videos
            return videos.preter(self, a["nom"], c)
        try: n = int(self.headers.get("Content-Length", "")); assert 0 <= n <= 20000; c = json.loads(self.lire(n) or b"{}"); assert isinstance(c, dict)
        except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible"})
        if self.path == "/lier":
            r = associer(c)
            if not r: time.sleep(.5); A.noter("Gustav0", "Code d'association faux")
            return self.rendre(200, r) if r else self.rendre(403, {"erreur": "Ce code n'est pas bon, ou il n'est plus valable"})
        a = self.lie()
        if not a: return
        t = c.get("texte")
        if self.path != "/demander" or not isinstance(t, str) or not t.strip(): return self.rendre(400, {"erreur": "Demande vide"})
        if A.arrete(): return self.rendre(409, {"erreur": "Tout est arrêté"})
        from . import cerveau as C
        if C.moteur()[1] == "gustave" and not emprunt.capable(): return self.rendre(503, {"erreur": "Le modèle se prépare"})
        A.noter(a["nom"], "Demande", t); self.send_response(200); self.send_header("Content-Type", "application/x-ndjson"); self.end_headers(); self.close_connection = True; fini = threading.Event(); prise = threading.Lock()
        def sortir(d):
            with prise:
                if fini.is_set(): return
                try: self.wfile.write(json.dumps(d, ensure_ascii=False).encode() + b"\n"); self.wfile.flush()
                except (OSError, ValueError): fini.set()
                if d.get("attend"): fini.set()                       # Gustav0 n'attend pas l'accord : la suite se fait ici
        def travail(): repondre(a, t.strip()[:2000], sortir); sortir({"fin": True}); fini.set()
        threading.Thread(target=travail, daemon=True).start(); fini.wait(600); fini.set()

class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = True
    def handle_error(self, *_a): pass

def ouvrir(port=PORT, adresse=""):
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.minimum_version = ssl.TLSVersion.TLSv1_2; c.load_cert_chain(*_certificat())
    try: s = Serveur((adresse, port), Porte)
    except OSError: return None
    s.tls = c; threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def veiller():
    """Ouverte tant qu'il y a un boîtier, ou un code affiché. Annoncée sur le réseau pour que Gustav0 trouve ce PC seul."""
    def boucle():
        s = annonce = fini = None
        while True:
            try:
                on = bool(boitiers() or voisins() or _attendu())
                if boitiers() or G.reglage().get("distance"): E.preparer()        # prête avant la première phrase
                E.ranger()
                if on and not s:
                    s = ouvrir()
                    if s and shutil.which("avahi-publish-service"): annonce = subprocess.Popen(["avahi-publish-service", "GUSTAVE de " + socket.gethostname(), "_gustave._tcp", str(PORT), "id=" + empreinte()[:16]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    elif s: fini = threading.Event(); emprunt.annoncer(PORT, empreinte()[:16], fini)
                elif not on and s:
                    if fini: fini.set(); fini = None
                    s.shutdown(); s.server_close(); s = None
                    if annonce: annonce.terminate(); annonce.wait(5); annonce = None
            except Exception as e: print("boitier :", e, file=sys.stderr)
            time.sleep(3)
    threading.Thread(target=boucle, daemon=True).start()
