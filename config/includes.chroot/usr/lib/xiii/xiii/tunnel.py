# OS XIII — GUSTAVE dans la poche : l'application du téléphone parle à ce PC de n'importe où, sans port ouvert, sans compte à créer et sans rien coller (TE1).
#   relier()        un code à viser, valable dix minutes et une seule fois       telephones()   ceux qui sont reliés       retirer(i)
#   veiller()       tient la liaison tant qu'un téléphone est relié
# Le téléphone et le PC se retrouvent dans un salon de la base de Matthieu (Supabase Realtime). Le nom du salon ne se devine pas, et tout ce qui y passe est chiffré de bout en bout
# (sceau.py) : le relais voit des heures et des tailles, jamais un mot. La clé naît sur le téléphone au moment où il vise le code, et le code ne sert plus à rien ensuite.
# Chaque demande du téléphone est rejouée ici, sur une porte de ce PC (Porte) : même page, mêmes accords, mêmes refus que la fenêtre de GUSTAVE, moins ce qui se règle devant le PC.
# Fichier : ~/.local/share/xiii/gustave/telephone-attente.json (le code affiché). Application développée par Matthieu Lamotte.
import base64, http.client, json, os, queue, re, secrets, socket, ssl, struct, tempfile, threading, time, urllib.error, urllib.parse, urllib.request, zlib
from . import accords as A, config, distance as D, gustave as G, page_locale as L, sceau as X

RELAIS = os.environ.get("GUSTAVE_RELAIS") or "https://jraoenykrhbaffmdkgjh.supabase.co"; CLE = "sb_publishable_sZ-xNCTkwveRuA2rB2szSw_BNNQLK9Q"          # une clé publique : elle ouvre la porte du relais, pas les messages
PAGE = "https://gustave-xiii.netlify.app"; APK = "https://raw.githubusercontent.com/babymort/suite-xiii/beta/gustave/telephone/GUSTAVE.apk"
VALIDE, BLOC, MAXI, ECART = 600, 90_000, 30 << 20, 180                # le code dure dix minutes ; 90 Ko par message ; 30 Mo par fichier ; une demande plus vieille que trois minutes est refusée
_laissez = secrets.token_urlsafe(32); _etat = {"relie": False, "vu": 0, "erreur": ""}; _vus = {}; _un = threading.RLock()

# ---------------------------------------------------------------- les téléphones
def _f(): return os.path.join(G.DOSSIER, "telephone-attente.json")
def attente():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if d["fin"] > time.time() else None
    except (OSError, ValueError, KeyError, TypeError): return None
def telephones(): return [a for a in D.appareils() if a.get("genre") == "mobile"]
def salon(cle): return X.b64(X.derive(X.un64(cle), "GUSTAVE salon"))[:22]
def relier():
    """L'adresse à mettre dans le code : la page explique quoi faire si l'application n'est pas encore là. Ce qui suit le # ne part jamais sur Internet."""
    k = X.b64(secrets.token_bytes(32)); os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), {"cle": k, "fin": time.time() + VALIDE}, 0o600); reveiller()
    d = {"v": 1, "n": socket.gethostname()[:40], "k": k}
    if RELAIS != "https://jraoenykrhbaffmdkgjh.supabase.co": d["r"] = RELAIS
    return PAGE + "/#g=" + X.b64(json.dumps(d, ensure_ascii=False).encode())
def oublier_code():
    try: os.remove(_f())
    except OSError: pass
def _f_retires(): return os.path.join(G.DOSSIER, "telephones-retires.json")
def retires():
    """Ceux qu'on a retirés depuis moins d'une semaine : on le leur dit, sinon ils croiraient le PC éteint."""
    try: return [x for x in json.load(open(_f_retires(), encoding="utf-8")) if x["fin"] > time.time()]
    except (OSError, ValueError, KeyError, TypeError): return []
def retirer(i):
    a = next((x for x in telephones() if x["id"] == i), None); D.retirer(i)
    if a and a.get("cle"): config.ecrire_json(_f_retires(), (retires() + [{"cle": a["cle"], "fin": time.time() + 7 * 86400}])[-10:], 0o600)
    reveiller()
def _inscrire(m):
    """Le téléphone apporte sa propre clé, chiffrée avec celle du code."""
    k = str(m.get("cle") or "")
    if len(X.un64(k)) != 32: raise ValueError("Clé incorrecte")
    oublier_code(); nom = D.nettoyer_nom(m.get("nom") or "Téléphone"); D.inscrire(nom, secrets.token_urlsafe(32), genre="mobile", cle=k, appli=m.get("appli") is True)
    G.notifier("Téléphone relié : " + nom, "Il peut parler à GUSTAVE de n'importe où. Ce n'est pas toi ? Retire-le dans Réglages, Appareils, Téléphone."); A.noter(nom, "Téléphone relié", "")

# ---------------------------------------------------------------- la porte qui rejoue ses demandes
RUBRIQUES = {"personnalite", "visi", "voix", "theme", "equipe", "hybride", "agents", "projets", "metiers", "effort", "comps", "memoire", "internet", "visuels", "programmes", "moniteur", "compteurs", "deroules"}          # le reste touche au PC, aux comptes ou aux droits : devant lui seulement
MODULES = {"projet_ia", "agents", "personnalite", "apparence", "parole", "equipe", "visuels", "avis", "moniteur", "compteurs", "deroules", "changements", "reprise", "copies", "fusion", "mesures", "livraison", "orthographe", "lecons"}
class Porte(L.Porte):
    def entree(self, ecrit=False):
        self.close_connection = True; ok = self.headers.get("Host") == "127.0.0.1:%d" % self.server.server_port and self.headers.get("X-Laissez", "") == _laissez
        if not ok: self.rendre(403, {"erreur": "Refusé"})
        return ok
    def lie(self, ferme=False):
        i = self.headers.get("X-Mobile", ""); a = next((x for x in telephones() if x["id"] == i), None)
        if not a: self.rendre(401, {"erreur": "Ce téléphone n'est plus relié", "mobile": True}); return None
        self.nom_appareil = a["nom"]; return a
    def _permis(self, lire):
        u = urllib.parse.urlsplit(self.path); m = L.PLUS.fullmatch(u.path); q = dict(urllib.parse.parse_qsl(u.query))
        if m: return m.group(1) in MODULES
        if u.path == "/api/regler": return not lire or not q.get("s") and "qr" not in q or q.get("s", "").partition("/")[0] in RUBRIQUES
        return u.path not in ("/api/rapide", "/api/grandes", "/api/voisins", "/entrer") and (lire or u.path not in ("/api/melange", "/api/associer", "/api/quitter"))
    def do_GET(self):
        if not self._permis(True): return self.rendre(403, {"erreur": "Ce réglage se fait devant le PC"})
        if self.path == "/api/regler":
            if not self.entree() or not self.lie(): return
            from . import reglages as RG
            return self.rendre(200, {"liste": [x for x in RG.liste() if x["id"] in RUBRIQUES], "groupes": [dict(g, sous=S) for g in RG.groupes() if (S := [x for x in g["sous"] if x["id"] in RUBRIQUES])]})
        super().do_GET()
    def do_POST(self):
        if not self._permis(False): return self.rendre(403, {"erreur": "Ce réglage se fait devant le PC"})
        if self.path == "/api/regler":                                # la rubrique est dans le corps : elle se vérifie avant d'obéir
            if not self.entree(True) or not self.lie(): return
            from . import reglages as RG
            try:
                n = int(self.headers.get("Content-Length", "0")); c = json.loads(self.rfile.read(min(n, D.TEXTE))); f = str(c.get("f") or "")
                if str(c.get("s") or "").partition("/")[0] not in RUBRIQUES or f.startswith("etape:") and f[6:].partition("/")[0] not in RUBRIQUES: return self.rendre(403, {"erreur": "Ce réglage se fait devant le PC"})
                return self.rendre(200, RG.ordonner(c))
            except (ValueError, OSError, AttributeError) as e: return self.rendre(400, {"erreur": str(e)})
        super().do_POST()

_porte = [None]
def porte():
    with _un:
        if not _porte[0]: s = L.Serveur(("127.0.0.1", 0), Porte); threading.Thread(target=s.serve_forever, daemon=True).start(); _porte[0] = s
    return _porte[0].server_port

# ---------------------------------------------------------------- une prise WebSocket, sans rien installer
class Prise:
    def __init__(self, url, delai=15):
        u = urllib.parse.urlsplit(url); sur = u.scheme in ("wss", "https"); s = socket.create_connection((u.hostname, u.port or (443 if sur else 80)), delai)
        try:
            if sur: s = ssl.create_default_context().wrap_socket(s, server_hostname=u.hostname)
            k = base64.b64encode(secrets.token_bytes(16)).decode(); s.sendall(("GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nUser-Agent: GUSTAVE\r\n\r\n" % (u.path + ("?" + u.query if u.query else ""), u.netloc, k)).encode()); t = b""
            while b"\r\n\r\n" not in t:
                x = s.recv(4096)
                if not x or len(t) > 65536: raise OSError("Le relais a raccroché")
                t += x
            if b" 101 " not in t.split(b"\r\n")[0]: raise OSError("Le relais refuse : " + t.split(b"\r\n")[0].decode("latin-1")[:80])
        except BaseException: s.close(); raise
        self.s, self.reste, self.v = s, t.split(b"\r\n\r\n", 1)[1], threading.Lock()
    def _trame(self, op, b):
        m = secrets.token_bytes(4); n = len(b); h = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)); r = int.from_bytes(b, "big") ^ int.from_bytes((m * (n // 4 + 1))[:n], "big") if n else 0
        with self.v: self.s.sendall(h + m + (r.to_bytes(n, "big") if n else b""))
    def envoyer(self, t): self._trame(1, t.encode())
    def _lire(self, n):
        while len(self.reste) < n:
            x = self.s.recv(65536)
            if not x: raise OSError("Liaison coupée")
            self.reste += x
        r, self.reste = self.reste[:n], self.reste[n:]; return r
    def recevoir(self, delai):
        """Le prochain texte, ou None si rien n'est venu à temps."""
        T = b""; self.s.settimeout(delai)
        while True:
            try: a, b = self._lire(2) if len(self.reste) >= 2 else self._tete()
            except (TimeoutError, ssl.SSLWantReadError): return None
            self.s.settimeout(30); n = b & 127; n = struct.unpack(">H", self._lire(2))[0] if n == 126 else struct.unpack(">Q", self._lire(8))[0] if n == 127 else n
            if n > 4 << 20: raise OSError("Message trop gros")
            d = self._lire(n); op = a & 15; self.s.settimeout(delai)
            if op == 8: raise OSError("Le relais a fermé la liaison")
            if op == 9: self._trame(10, d); continue
            if op == 10: continue
            T += d
            if a & 0x80: return T.decode("utf-8", "replace")
    def _tete(self): self.reste += self.s.recv(65536) or (_ for _ in ()).throw(OSError("Liaison coupée")); return self._lire(2)
    def fermer(self):
        try: self.s.close()
        except OSError: pass

# ---------------------------------------------------------------- le salon
class Salon:
    """Un téléphone, ou le code affiché. Scelle, range, et rejoue."""
    def __init__(self, T, cle, a=None): self.T, self.a, self.id = T, a, salon(cle); c = X.un64(cle); self.vers, self.de = X.derive(c, "GUSTAVE pc>tel"), X.derive(c, "GUSTAVE tel>pc"); self.R = {}
    def dire(self, m): self.T.crier(self.id, X.sceller(self.vers, zlib.compress(json.dumps(m, ensure_ascii=False, separators=(",", ":")).encode(), 6), self.id))
    def lire(self, t): return json.loads(zlib.decompressobj().decompress(X.ouvrir(self.de, t, self.id), 4 << 20))
    def recevoir(self, t):
        try: m = self.lire(t); assert isinstance(m, dict)
        except (ValueError, AssertionError, zlib.error, OSError): return    # du bruit, ou quelqu'un d'autre : on n'y répond pas
        q = m.get("t")
        if self.a == "retire": return self.dire({"t": "retire"})
        if not self.a:                                                # le code affiché : une seule phrase est comprise
            if q == "neuf":
                try: _inscrire(m); self.dire({"t": "pris", "pc": socket.gethostname()}); reveiller()
                except (ValueError, TypeError): pass
            return
        if q == "salut": return self.dire({"t": "la", "pc": socket.gethostname(), "h": time.time(), "n": m.get("n")})
        i = str(m.get("i") or "")[:40]
        if q == "corps": r = self.R.get(i); return r and r["f"].put(m)
        if q == "stop": r = self.R.get(i); return r and r.update(stop=True)
        if q == "req" and i:
            if abs(time.time() - float(m.get("h") or 0)) > ECART or i in _vus: return self.dire({"t": "tete", "i": i, "s": 408, "h": {}}) or self.dire({"t": "fin", "i": i})
            with _un:
                for k in [k for k, v in _vus.items() if v < time.time() - 2 * ECART]: del _vus[k]
                _vus[i] = time.time()
            if len(self.R) >= 24: return self.dire({"t": "tete", "i": i, "s": 429, "h": {}}) or self.dire({"t": "fin", "i": i})
            self.R[i] = {"f": queue.Queue(), "stop": False}; threading.Thread(target=self._jouer, args=(i, m), daemon=True).start()
    def _corps(self, i, n):
        """Le corps de la demande, morceau après morceau, dans l'ordre."""
        f = tempfile.SpooledTemporaryFile(4 << 20); K = {}; k = 0; q = self.R[i]["f"]
        while k < n:
            if k in K: f.write(K.pop(k)); k += 1; continue
            m = q.get(timeout=40); K[int(m["k"])] = X.un64(m["d"])
            if f.tell() > MAXI or len(K) > 200: raise ValueError("Fichier trop gros")
        t = f.tell(); f.seek(0); return f, t
    def _jouer(self, i, m):
        c = None
        try:
            v, p = str(m.get("m")), str(m.get("p") or "")
            if v not in ("GET", "POST") or not re.match(r"/(?:api|pc)/[\x21-\x7e]*$", p): raise ValueError("Demande inconnue")
            port = porte(); h = {"Host": "127.0.0.1:%d" % port, "X-Laissez": _laissez, "X-Mobile": self.a["id"]}; f, n = None, 0
            if v == "POST": f, n = self._corps(i, int(m.get("n") or 0)); h.update({"Origin": "http://127.0.0.1:%d" % port, "Content-Length": str(n), "Content-Type": str(m.get("g") or "application/json")[:80]})
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=600); c.request(v, p, f, h); r = c.getresponse(); g = r.headers.get("Content-Type", "")
            self.dire({"t": "tete", "i": i, "s": r.status, "h": {k: r.headers[k] for k in ("Content-Type", "X-Vue", "Content-Disposition") if r.headers.get(k)}})
            self._flux(i, r) if g.startswith("text/event-stream") else self._bloc(i, r)
        except (queue.Empty, ValueError, TypeError, KeyError) as e: self.dire({"t": "tete", "i": i, "s": 400, "h": {}}); self.dire({"t": "bout", "i": i, "k": 0, "d": X.b64(json.dumps({"erreur": str(e) or "Demande coupée en route"}).encode())}); self.dire({"t": "fin", "i": i, "n": 1})
        except (OSError, http.client.HTTPException): self.dire({"t": "fin", "i": i, "coupe": True})
        finally: self.R.pop(i, None); c and c.close()
    def _bloc(self, i, r):
        k = 0
        while not self.R[i]["stop"]:
            b = r.read(BLOC)
            if not b: break
            self.dire({"t": "bout", "i": i, "k": k, "d": X.b64(b)}); k += 1
        self.dire({"t": "fin", "i": i, "n": k})
    def _flux(self, i, r):
        """Ce que GUSTAVE écrit, au fil de l'eau : au plus quatre envois par seconde, et seulement ce qui s'est ajouté au brouillon."""
        k, avant, L_, der, fini = 0, "", [], 0, [False]; Q = queue.Queue()
        def lire():
            try:
                for x in r: x.startswith(b"data: ") and Q.put(json.loads(x[6:]))
            except (OSError, ValueError, http.client.HTTPException): pass
            fini[0] = True; Q.put(None)
        threading.Thread(target=lire, daemon=True).start()
        while not self.R[i]["stop"]:
            try: e = Q.get(timeout=.25)
            except queue.Empty: e = 0
            if e:
                if e.get("t") == "flux":
                    if L_ and L_[-1].get("t") == "flux": L_.pop()
                L_.append(e)
            if L_ and (time.time() - der > .25 or e is None):
                S = []
                for x in L_:
                    if x.get("t") == "flux":
                        t = x["texte"]; n = len(os.path.commonprefix([avant, t])); S.append({"t": "flux", "de": n, "x": t[n:]}); avant = t
                    else: S.append(x)
                self.dire({"t": "ev", "i": i, "k": k, "e": S}); k += 1; L_ = []; der = time.time()
            if e is None: break
        self.dire({"t": "fin", "i": i, "n": k})

class Tunnel:
    def __init__(self): self.p, self.S, self.n, self.debit = None, {}, 0, []
    def _phx(self, topic, ev, d): self.n += 1; self.p.envoyer(json.dumps({"topic": topic, "event": ev, "payload": d, "ref": str(self.n)}, separators=(",", ":")))
    def crier(self, s, t):
        p = self.p
        if not p: return
        with _un:                                                     # quarante messages par seconde au plus : le relais est partagé
            n = time.time(); self.debit = [x for x in self.debit if x > n - 1]; pause = 0 if len(self.debit) < 40 else self.debit[0] + 1 - n; self.debit.append(n + pause)
        if pause > 0: time.sleep(pause)
        try: self._phx("realtime:g-" + s, "broadcast", {"type": "broadcast", "event": "m", "payload": {"m": t, "d": "pc"}})
        except OSError: p.fermer()
    def voulus(self):
        V = {salon(a["cle"]): (a["cle"], a) for a in telephones() if a.get("cle")}; x = attente()
        if x: V[salon(x["cle"])] = (x["cle"], None)
        for y in retires(): V.setdefault(salon(y["cle"]), (y["cle"], "retire"))
        return V
    def accorder(self):
        """Entre dans les salons voulus, sort des autres."""
        V = self.voulus()
        for s in [s for s, z in self.S.items() if s in V and (z.a == "retire") != (V[s][1] == "retire")]: self.S[s] = Salon(self, *V[s]); self.S[s].dire({"t": "retire"})
        for s in [s for s in self.S if s not in V]: self._phx("realtime:g-" + s, "phx_leave", {}); del self.S[s]
        for s, (k, a) in V.items():
            if s not in self.S: self.S[s] = Salon(self, k, a); self._phx("realtime:g-" + s, "phx_join", {"config": {"broadcast": {"ack": False, "self": False}, "presence": {"key": ""}, "postgres_changes": [], "private": False}}); a and a != "retire" and threading.Thread(target=self.relever, args=(self.S[s],), daemon=True).start()
        return V
    def relever(self, S):
        """Ce que le téléphone a laissé pendant que ce PC était éteint. Une demande vieille de plus d'un jour est jetée."""
        for t in boite("prendre", canal=S.id) or []:
            try:
                m = S.lire(t); x = str(m.get("texte") or "").strip()
                if m.get("t") != "plus tard" or not x or time.time() - float(m.get("h") or 0) > 86400 or m.get("i") in _vus: continue
                _vus[m["i"]] = time.time(); from . import travaux
                travaux.ajouter([x[:4000]], source=S.a["nom"]); A.noter(S.a["nom"], "Demande laissée pendant l'absence", x)
            except (ValueError, TypeError, OSError, zlib.error): continue
    def tenir(self):
        self.p = Prise(RELAIS.replace("http", "ws", 1) + "/realtime/v1/websocket?apikey=" + urllib.parse.quote(CLE) + "&vsn=1.0.0"); self.S = {}
        try:
            if not self.accorder(): return
            _etat.update(relie=True, vu=time.time(), erreur=""); coeur = time.time(); marque = self.marque()
            while True:
                t = self.p.recevoir(3)
                if time.time() - coeur > 25: self._phx("phoenix", "heartbeat", {}); coeur = time.time()
                if _reveil.is_set() or marque != self.marque(): _reveil.clear(); marque = self.marque(); V = self.accorder()
                else: V = True
                if not V: return
                if not t: continue
                try: d = json.loads(t)
                except ValueError: continue
                s = str(d.get("topic") or "")[11:]; S = self.S.get(s)
                if d.get("event") == "phx_reply" and (d.get("payload") or {}).get("status") == "error": raise OSError("Le relais refuse ce salon : " + json.dumps(d["payload"].get("response"))[:120])
                if d.get("event") in ("phx_error", "phx_close") and S: raise OSError("Le relais a fermé ce salon")
                x = (d.get("payload") or {}).get("payload") if d.get("event") == "broadcast" else None
                if S and isinstance(x, dict) and x.get("d") == "tel" and isinstance(x.get("m"), str): S.recevoir(x["m"])
        finally: self.p.fermer(); self.p = None; _etat["relie"] = False
    def marque(self):
        def m(f):
            try: return os.stat(f).st_mtime_ns
            except OSError: return 0
        return m(D._f_appareils()), bool(attente())

def boite(quoi, **k):
    """La boîte aux lettres du relais, ou None si elle ne répond pas."""
    try:
        with urllib.request.urlopen(urllib.request.Request("%s/rest/v1/rpc/gustave_%s" % (RELAIS, quoi), json.dumps(k).encode(), {"Content-Type": "application/json", "apikey": CLE}), timeout=15) as r: return json.loads(r.read(8 << 20))
    except (OSError, ValueError, http.client.HTTPException): return None
_reveil = threading.Event(); _vif = [None]
def reveiller(): _reveil.set()
def etat(): return dict(_etat, telephones=len(telephones()))
def veiller():
    """Un seul par compte : la fenêtre et le service ne se disputent pas le salon."""
    if _vif[0]: return
    def boucle():
        T = Tunnel(); attend = 2
        while True:
            if not T.voulus(): _reveil.wait(5); _reveil.clear(); continue
            t = time.time()
            try: T.tenir()
            except (OSError, ValueError, http.client.HTTPException) as e: _etat["erreur"] = str(e)[:160]
            attend = 2 if time.time() - t > 60 else min(60, attend * 2)
            if T.voulus(): _reveil.wait(attend); _reveil.clear()
    _vif[0] = threading.Thread(target=boucle, daemon=True); _vif[0].start()
