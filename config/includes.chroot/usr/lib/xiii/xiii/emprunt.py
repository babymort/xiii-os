# OS XIII — GUSTAVE emprunte le modèle d'un autre PC de la maison : le petit PC garde ses fichiers, ses outils et ses accords ; seule la réflexion se fait ailleurs.
#   Deux chemins : le réseau de la maison (porte de boitier.py, chiffrée, reliée une fois par un code), et les PC déjà liés par Tailscale (ordis.py).
#   prendre()          le PC le plus capable, prêt, libre, et plus fort que celui-ci ; None sinon
#   envoyer(o, corps)  la réponse de son modèle, au fil de l'eau
#   preter(p, corps)   de l'autre côté : sert notre modèle, et rien d'autre. Rien n'est gardé de ce qui passe
# S'il ne répond plus, GUSTAVE continue avec son propre modèle. Le service relève l'état des autres toutes les 40 secondes : une question n'attend jamais un PC éteint.
# Application développée par Matthieu Lamotte.
import concurrent.futures, hashlib, hmac, http.client, json, os, re, secrets, shutil, socket, ssl, struct, subprocess, sys, threading, time
from . import config, effort as EF, gustave as G

SERVICE = "_gustave._tcp.local"; PORTS = (8016, 8017)                 # 8017 : l'application Windows
FRAIS, TAILLE = 100, 1 << 19
_verrou = threading.RLock(); _prets = threading.BoundedSemaphore(1); _ecartes = {}; _notes = {}
class Perdu(Exception):
    """L'autre PC ne répond pas, ou n'est plus libre."""
class Occupe(Perdu): pass
class Refus(ValueError):
    """Une phrase à montrer."""

def _f(): return os.path.join(G.DOSSIER, "voisins.json")
def _fe(): return os.path.join(G.DOSSIER, "emprunt.json")
def _json(f, sinon):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return sinon
def voisins(): return _json(_f(), [])
def _ecrire(L): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), L, 0o600, ensure_ascii=False)
def retirer(i):
    with _verrou: _ecrire([x for x in voisins() if x["id"] != i]); relever(True)

# --- parler à un PC de la maison
def _maison(o, delai):
    """Connexion chiffrée, refusée si le certificat n'est pas celui du PC relié. Rend aussi l'empreinte vue."""
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); c.check_hostname = False; c.verify_mode = ssl.CERT_NONE          # certificat fait par ce PC : c'est son empreinte qui compte, juste dessous
    h = http.client.HTTPSConnection(o["adresse"], o["port"], timeout=delai, context=c); h.connect(); vu = hashlib.sha256(h.sock.getpeercert(binary_form=True)).hexdigest()
    if o.get("empreinte") and not hmac.compare_digest(vu, o["empreinte"]): h.close(); raise OSError("ce n'est pas le PC relié")
    return h, vu

def _demande(o, chemin, d=None, delai=4):
    h, vu = _maison(o, delai)
    try:
        h.request("GET" if d is None else "POST", chemin, None if d is None else json.dumps(d).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + o.get("jeton", "")}); r = h.getresponse()
        return r.status, json.loads(r.read(48 << 20 if chemin == "/pilote" else 1 << 20) or b"{}"), vu
    except (http.client.HTTPException, ValueError) as e: raise OSError(str(e))
    finally: h.close()

def lier(adresse, code, port=0):
    """Relie un PC de la maison avec le code qu'il affiche. Rend son nom. Le code prouve, des deux côtés, que personne n'est au milieu."""
    from .boitier import _preuve, cle_du_code, empreinte
    code = re.sub(r"[^A-Z0-9]", "", str(code).upper()); adresse = str(adresse).strip()
    if len(code) != 8: raise Refus("Le code fait huit caractères.")
    if not re.fullmatch(r"[\w.-]{1,100}", adresse): raise Refus("Cette adresse n'est pas bonne.")
    for p in [int(port)] if port else PORTS:
        try: h, vu = _maison({"adresse": adresse, "port": p}, 4); h.close(); break
        except OSError: vu = None
    if not vu: raise Refus("Ce PC ne répond pas. Le code est-il encore affiché dessus ?")
    if vu == empreinte(): raise Refus("C'est l'adresse de ce PC.")
    k, n = cle_du_code(code), secrets.token_hex(16)
    try: s, r, _v = _demande({"adresse": adresse, "port": p, "empreinte": vu}, "/lier", {"nom": socket.gethostname(), "genre": "pc", "nonce": n, "preuve": _preuve(k, "boitier", vu, n)})
    except OSError: raise Refus("Ce PC ne répond pas. Le code est-il encore affiché dessus ?")
    if s != 200: raise Refus("Ce code n'est pas bon, ou il n'est plus valable.")
    if not hmac.compare_digest(str(r.get("preuve")), _preuve(k, "pc", vu, n, str(r.get("jeton")))): raise Refus("Ce PC n'est pas celui qui affiche le code. Rien n'a été relié.")
    x = {"id": vu[:16], "nom": str(r.get("nom") or "PC")[:40], "adresse": adresse, "port": p, "empreinte": vu, "jeton": r["jeton"]}
    with _verrou: _ecrire([y for y in voisins() if y["id"] != x["id"]] + [x])
    relever(True); return x["nom"]

# --- trouver les PC de la maison
def _lire_mdns(b):
    def nom(i):
        L, fin, sauts = [], None, 0
        while b[i]:
            if b[i] >= 192: fin, i, sauts = fin or i + 2, (b[i] & 63) << 8 | b[i + 1], sauts + 1
            else: L.append(b[i + 1:i + 1 + b[i]].decode()); i += 1 + b[i]
            if sauts > 20: raise IndexError
        return L, fin or i + 1
    _i, drapeau, nq, *n = struct.unpack("!6H", b[:12]); i, R, Q = 12, {}, []
    for _ in range(nq): L, i = nom(i); i += 4; Q.append(".".join(L).lower())
    for _ in range(sum(n)):
        L, i = nom(i); g, _c, _t, t = struct.unpack("!2HIH", b[i:i + 10]); i += 10
        if ".".join(L[1:]).lower() == SERVICE:
            x = R.setdefault(L[0], {"nom": re.sub(r"^GUSTAVE de ", "", L[0])[:40], "port": PORTS[0], "id": ""})
            if g == 33: x["port"] = struct.unpack("!H", b[i + 4:i + 6])[0]
            if g == 16: m = re.search(rb"id=([0-9a-f]{16})", b[i:i + t]); x["id"] = m.group(1).decode() if m else ""
        i += t
    return drapeau >> 15, Q, list(R.values())

def _question(): return struct.pack("!6H", 0, 0, 1, 0, 0, 0) + b"".join(bytes([len(x)]) + x.encode() for x in SERVICE.split(".")) + b"\0" + struct.pack("!2H", 12, 0x8001)
def chercher(duree=2.0):
    """Les PC de la maison où un GUSTAVE attend un appareil : [{nom, adresse, port, id}]."""
    vus = {}
    if shutil.which("avahi-browse"):                                 # OS XIII : son pare-feu laisserait passer la question, pas les réponses
        try: t = subprocess.run(["avahi-browse", "-rptk", "_gustave._tcp"], capture_output=True, text=True, timeout=duree + 6).stdout
        except (OSError, subprocess.TimeoutExpired): t = ""
        for l in t.splitlines():
            c = l.split(";")
            if len(c) > 9 and c[0] == "=" and c[2] == "IPv4": m = re.search(r"id=([0-9a-f]{16})", l); n = re.sub(r"\\(\d{3})", lambda m: chr(int(m.group(1))), c[3]); vus[m.group(1) if m else c[7]] = {"nom": re.sub(r"^GUSTAVE de ", "", n)[:40], "adresse": c[7], "port": int(c[8]), "id": m.group(1) if m else ""}
    else:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255); fin = time.monotonic() + duree
            try: s.sendto(_question(), ("224.0.0.251", 5353))
            except OSError: return []
            while (reste := fin - time.monotonic()) > 0:
                s.settimeout(reste)
                try:
                    b, (ip, _p) = s.recvfrom(9000)
                    for x in _lire_mdns(b)[2]: vus[x["id"] or ip] = dict(x, adresse=ip)
                except (OSError, struct.error, IndexError, UnicodeDecodeError): continue
    from .boitier import empreinte
    moi = empreinte()[:16]; return sorted((x for x in vus.values() if x["id"] != moi), key=lambda x: x["nom"])

def annoncer(port, ident, fini):
    """Là où avahi n'existe pas (Windows) : répond aux appareils de la maison qui cherchent un GUSTAVE."""
    e = lambda *L: b"".join(bytes([len(x.encode())]) + x.encode() for x in L) + b"\0"; T = SERVICE.split("."); moi = ("GUSTAVE de " + socket.gethostname())[:60]; hote = re.sub(r"[^A-Za-z0-9-]", "-", socket.gethostname())
    rr = lambda n, g, d, c=0x8001: n + struct.pack("!2HIH", g, c, 120, len(d)) + d; txt = ("id=" + ident).encode()
    rep = struct.pack("!6H", 0, 0x8400, 0, 3, 0, 0) + rr(e(*T), 12, e(moi, *T), 1) + rr(e(moi, *T), 33, struct.pack("!3H", 0, 0, port) + e(hote, "local")) + rr(e(moi, *T), 16, bytes([len(txt)]) + txt)
    def boucle():
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("", 5353)); s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, struct.pack("4s4s", socket.inet_aton("224.0.0.251"), socket.inet_aton("0.0.0.0"))); s.settimeout(1)
        except OSError as x: return print("annonce sur le réseau :", x, file=sys.stderr)
        with s:
            while not fini.is_set():
                try: b, a = s.recvfrom(9000); r, Q, _R = _lire_mdns(b)
                except (OSError, struct.error, IndexError, UnicodeDecodeError): continue
                if not r and SERVICE in Q:
                    for vers in (a, ("224.0.0.251", 5353)):
                        try: s.sendto(rep, vers)
                        except OSError: pass
    threading.Thread(target=boucle, daemon=True).start()

# --- choisir
def sources():
    from . import moteur_ici, ordis
    return moteur_ici.sources() + [dict(x, par="maison") for x in voisins()] + [dict(o, par="tailscale") for o in ordis.lire()]
def autres():
    """Les PC seulement, sans le moteur installé à côté sur celui-ci."""
    return [o for o in sources() if o["par"] != "moteur"]
def _etat(o):
    from . import moteur_ici, ordis
    if o["par"] == "moteur": return moteur_ici.etat(o)
    try: s, e = _demande(o, "/etat", delai=3)[:2] if o["par"] == "maison" else ordis.appeler(o, "/api/pc", delai=4)
    except OSError: return {"id": o["id"], "nom": o["nom"], "par": o["par"], "allume": False}
    if s != 200: return {"id": o["id"], "nom": o["nom"], "par": o["par"], "allume": True, "refuse": s in (401, 403)}
    return dict({k: e.get(k) for k in ("nom", "pret", "modele", "rang", "occupe", "arret", "prete", "ctx", "video")}, id=o["id"], par=o["par"], allume=True)

def relever(tout_de_suite=False):
    """Demande leur état à tous, en même temps. Rend et garde la liste."""
    S = sources()
    with concurrent.futures.ThreadPoolExecutor(8) as x: L = list(x.map(_etat, S)) if S else []
    absents = [o for o, e in zip(S, L) if o["par"] == "maison" and not e["allume"]]
    if absents:                                                      # la box lui a peut-être donné une autre adresse : son empreinte, elle, ne change pas
        for x in chercher(1.5):
            for o in absents:
                if x["id"] == o["id"] and (x["adresse"], x["port"]) != (o["adresse"], o["port"]):
                    with _verrou: _ecrire([dict(y, adresse=x["adresse"], port=x["port"]) if y["id"] == o["id"] else y for y in voisins()])
    os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_fe(), {"t": time.time(), "L": L}, 0o600, ensure_ascii=False); return L

def liste():
    d = _json(_fe(), {}); return d.get("L", []) if time.time() - d.get("t", 0) < FRAIS else []
def cle_du_rang(n):
    """Le palier de ce rang : l'inverse de rang()."""
    E = [q[0] for q in G.PALIERS if q[0] != "micro"]; return E[max(0, min(int(n), len(E) - 1))]
def rang(cle):
    """Sa place parmi les paliers ; un modèle du catalogue prend celle du palier de même poids."""
    E = [q for q in G.PALIERS if q[0] != "micro"]; p = G.PAR_CLE.get(cle); return next((i for i, q in enumerate(E) if q[0] == cle), max(0, sum(p[4] >= q[4] * .9 for q in E) - 1) if p else 0)          # « micro » ne compte pas : deux PC de versions différentes doivent parler des mêmes rangs
def prendre():
    """Le PC à emprunter en ce moment, ou None. Ne va jamais sur le réseau : il lit ce que le service a relevé."""
    m = next((x for x in liste() if x.get("par") == "moteur" and x.get("pret") and _ecartes.get(x["id"], 0) < time.time()), None); s = m and next((o for o in sources() if o["id"] == m["id"]), None)
    if s: return dict(s, modele=s["modele"], rang=m["rang"])          # la personne l'a choisi : il passe avant tout, même à taille égale. « cle » y est la clé du moteur, jamais un palier
    if G.reglage().get("emprunter", True) is False: return None
    e = G.lire_etat(); moi = rang(e.get("actif") or G.palier()[0]) if e.get("actif") and G.pret() else -1; n = time.time()
    P = [x for x in liste() if x.get("par") != "moteur" and x.get("prete") and x.get("pret") and not x.get("arret") and not x.get("occupe") and (x.get("rang") or 0) > moi and _ecartes.get(x["id"], 0) < n]
    if not P: return None
    x = max(P, key=lambda x: x["rang"]); o = next((o for o in sources() if o["id"] == x["id"]), None); return o and dict(o, nom=x["nom"], modele=x.get("modele") or "", ctx=x.get("ctx") or 8192, rang=min(int(x["rang"]), len(G.PALIERS) - 2))

def capable():
    """Une question peut-elle être traitée tout de suite, ici ou chez un autre ?"""
    return G.pret() or G.bientot() or bool(prendre())

def ecarter(o, duree=120): _ecartes[o["id"]] = time.time() + duree

def envoyer(o, corps, arret=None):
    """(connexion, réponse) du modèle emprunté, à lire ligne par ligne. Lève Perdu."""
    if o["par"] == "ici":                                            # pas un autre PC : le spécialiste de « mon GUSTAVE », sur celui-ci
        from . import moteurs
        return moteurs.envoyer(o, corps, arret)
    if o["par"] == "moteur":
        from . import moteur_ici
        return moteur_ici.envoyer(o, corps, arret)
    for i in range(3):
        try: return _envoyer(o, corps, arret)
        except Occupe:                                               # il finit peut-être d'abandonner notre demande précédente
            if i == 2 or arret is not None and arret.wait(1): raise

def lignes(o, r):
    """La réponse, ligne par ligne. Lève Perdu si la liaison tombe."""
    try: yield from r
    except (OSError, http.client.HTTPException, ValueError) as e: raise Perdu("%s ne répond plus" % o["nom"]) from e

def _envoyer(o, corps, arret):
    from . import ordis
    b = json.dumps(corps).encode(); c = None
    try:
        if o["par"] == "maison": c, _v = _maison(o, 5); h = {"Authorization": "Bearer " + o["jeton"]}; chemin = "/modele"
        else: c = ordis._connexion(o, 5); c.connect(); h = ordis._entetes(o); chemin = "/api/modele"
        if arret is not None: arret.prise = c.sock
        c.sock.settimeout(240); c.request("POST", chemin, b, dict(h, **{"Content-Type": "application/json"})); r = c.getresponse()
        if r.status != 200: r.read(2000); raise (Occupe if r.status == 429 else Perdu)("%s n'est pas libre" % o["nom"] if r.status in (409, 429, 503) else "%s a refusé" % o["nom"])
        return c, r
    except (OSError, http.client.HTTPException) as e:
        c and c.close(); raise Perdu("%s ne répond plus" % o["nom"]) from e
    except Perdu: c.close(); raise

# --- prêter
def ouvert():
    """Ce PC peut-il prêter son modèle ? Seulement le sien : jamais une clé payante, ni le modèle qu'il emprunterait lui-même."""
    from . import cerveau as C
    from . import moteur_ici
    v = moteur_ici.actif(); return G.reglage().get("preter", True) is not False and C.choix() == "local" and (v["rang"] if v else rang(G.lire_etat().get("actif"))) >= 2
def en_cours(): return _prets._value == 0

def corps_permis(c):
    """Seulement ce qui sert à réfléchir : ni option du moteur, ni fichier."""
    M = c["messages"]; R = []
    if not isinstance(M, list) or not 0 < len(M) < 400: raise ValueError
    for m in M:
        if m.get("role") not in ("system", "user", "assistant", "tool") or not isinstance(m.get("content") or "", str): raise ValueError
        R.append({k: m[k] for k in ("role", "content", "tool_calls", "tool_call_id") if k in m})
    n = c.get("max_tokens"); d = dict((G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier())[6], model="gustave", messages=R, stream=True, max_tokens=min(n, 4096) if type(n) is int and n > 0 else 2048, **EF.moteur(c.get("niveau") if c.get("niveau") in EF.ORDRE else "faible", ctx=G.lire_etat().get("ctx", 8192))); d["max_tokens"] += d.pop("reflexion", 0)
    if c.get("tools"):
        if not isinstance(c["tools"], list) or len(c["tools"]) > 200: raise ValueError
        d["tools"] = c["tools"]
        if c.get("tool_choice") in ("required", "none"): d["tool_choice"] = c["tool_choice"]
    return d

def preter(p, nom, c):
    """Répond à un autre PC avec notre modèle. p : la porte (http.server) par où il est venu."""
    from . import accords as A
    if A.arrete(): return p.rendre(409, {"erreur": "Tout est arrêté"})
    from . import moteur_ici
    v = moteur_ici.actif()
    if not ouvert() or not (v or G.eveille()): return p.rendre(503, {"erreur": "Le modèle n'est pas disponible"})
    try: d = corps_permis(c)
    except (ValueError, KeyError, TypeError, AttributeError): return p.rendre(400, {"erreur": "Demande illisible"})
    if not _prets.acquire(blocking=False): return p.rendre(429, {"erreur": "Déjà prêté"})
    h = http.client.HTTPConnection("127.0.0.1", G.PORT, timeout=900) if not v else None; parti = False
    try:
        if time.time() - _notes.get(nom, 0) > 600: _notes[nom] = time.time(); A.noter(nom, "Modèle prêté")
        if v: h, r = moteur_ici.envoyer(v, {"messages": d["messages"], "max_tokens": c.get("max_tokens"), "niveau": c.get("niveau"), "tools": d.get("tools"), "tool_choice": d.get("tool_choice")})
        else: h.request("POST", "/v1/chat/completions", json.dumps(d).encode(), G.entetes()); r = h.getresponse()
        if r.status != 200: r.read(2000); return p.rendre(503, {"erreur": "Le modèle ne répond pas"})
        p.close_connection = True; p.send_response(200); p.send_header("Content-Type", "text/event-stream; charset=utf-8"); p.send_header("Cache-Control", "no-store"); p.end_headers(); parti = True
        while b := r.read1(65536): p.wfile.write(b); p.wfile.flush()
    except (OSError, http.client.HTTPException, Perdu):              # il est parti, ou notre moteur s'est arrêté : fermer la connexion fait cesser le calcul
        if not parti: p.rendre(503, {"erreur": "Le modèle ne répond pas"})
    finally: h and h.close(); _prets.release()

# --- pour les réglages
def panneau(frais=False):
    from . import boitier as B
    if frais and autres(): relever()
    r = G.reglage(); L = {x["id"]: x for x in liste()}; o = prendre()
    return {"emprunter": r.get("emprunter", True) is not False, "preter": r.get("preter", True) is not False, "possible": rang(G.lire_etat().get("actif")) >= 2, "choisi": o["id"] if o else "",
            "pcs": [dict({"allume": False}, **{k: v for k, v in (L.get(s["id"]) or {}).items() if k in ("allume", "refuse", "pret", "modele", "occupe", "arret", "prete")}, id=s["id"], nom=s["nom"], par=s["par"]) for s in autres()],
            "voisins": [{"id": a["id"], "nom": a["nom"]} for a in B.voisins()]}
def ordonner(c):
    """Ce que demande la page de ce PC. Lève ValueError avec une phrase à montrer."""
    from . import boitier as B, distance as D
    f, i = c.get("faire"), str(c.get("id") or "")
    if f == "code": x = B.nouveau_code(); return {"code": x[:4] + " " + x[4:]}
    if f == "chercher": return {"trouves": chercher(2.5)}
    if f == "relier": return {"nom": lier(c.get("adresse"), c.get("code"), c.get("port") or 0)}
    if f == "regler" and c.get("quoi") in ("emprunter", "preter"): G.regler(**{c["quoi"]: bool(c.get("valeur"))}); return {}
    if f == "retirer": retirer(i); return {}
    if f == "congedier" and any(a["id"] == i for a in B.voisins()): D.retirer(i); return {}
    raise ValueError("Demande inconnue")

def veiller():
    def boucle():
        while True:
            try:
                from . import moteur_ici
                if moteur_ici.choisi() or G.reglage().get("emprunter", True) is not False and (sources() or os.path.exists(_fe()) and liste()): relever()
            except Exception as e: print("emprunt :", e, file=sys.stderr)
            time.sleep(40)
    threading.Thread(target=boucle, daemon=True).start()
