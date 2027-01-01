# OS XIII — les ordinateurs de GUSTAVE (GD4) : depuis la page d'un PC, demander à un autre, voir s'il est libre, le réveiller.
#   lier(adresse, code) : le code affiché par l'autre PC relie les deux, dans les deux sens. Chacun garde pour l'autre un jeton qui ne vaut que depuis son adresse Tailscale.
#   liste()             : état de chaque PC. conseil() : celui qui répondra le mieux. relayer() : la page parle à l'autre PC à travers celui-ci.
#   reveiller()         : Wake-on-LAN, envoyé par tous les PC allumés : il suffit que l'un d'eux soit sur place.
# Fichier : ~/.local/share/xiii/gustave/ordis.json (privé). Un PC lié ne peut que demander, suivre, répondre à un accord et tout arrêter : ni réglages, ni nouvel appareil.
# L'écran et la main (GD9) dépendent du réglage du PC regardé, pas de celui qui sert la page.
# Application développée par Matthieu Lamotte.
import concurrent.futures, glob, http.client, json, os, re, secrets, shutil, socket, ssl, threading, time
from . import config, gustave as G, liaison

PERMIS = {"/api/etat", "/api/conversations", "/api/conversation", "/api/suivre", "/api/image", "/api/piece", "/api/bouge", "/api/file", "/api/demander", "/api/dire", "/api/arreter", "/api/accord", "/api/choisir", "/api/apprendre", "/api/arret", "/api/fichier", "/api/voix", "/api/effort", "/api/travaux", "/api/pc", "/api/reveil", "/api/avis", "/api/ecran", "/api/ecrans", "/api/main", "/api/modele", "/api/partout", "/api/video", "/api/pilote"}
_verrou = threading.RLock(); _demande = threading.Lock(); _vu = {"t": 0, "L": []}; _reseau = {"t": 0, "d": {}}

def _f(): return os.path.join(G.DOSSIER, "ordis.json")
def lire():
    try: return json.load(open(_f(), encoding="utf-8"))
    except (OSError, ValueError): return []
def _ecrire(L): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), L, 0o600, ensure_ascii=False); _vu["t"] = 0
def trouver(i): return next((o for o in lire() if o["id"] == i), None)
def garder(o):
    with _verrou: _ecrire([x for x in lire() if x["hote"] != o["hote"]] + [o])
def changer(i, **kv):
    with _verrou: L = lire(); [x.update(kv) for x in L if x["id"] == i]; _ecrire(L)

def retirer(i):
    """Des deux côtés de ce PC : on ne lui parle plus, il ne nous parle plus."""
    from . import distance as D
    with _verrou:
        o = trouver(i); _ecrire([x for x in lire() if x["id"] != i])
        for a in D.appareils():
            if o and a.get("genre") == "pc" and a.get("hote") == o["hote"]: D.retirer(a["id"])

# --- le réseau privé
def reseau():
    """{nom complet: {ip, en_ligne, os}} des autres machines du même compte Tailscale, et sous « » la nôtre."""
    if time.time() - _reseau["t"] > 15:
        s = liaison._json("status", "--json"); moi = s.get("Self") or {}; d = {}
        for p in [moi] + list((s.get("Peer") or {}).values()):
            if p.get("UserID") != moi.get("UserID"): continue        # machine partagée par quelqu'un d'autre
            x = {"hote": (p.get("DNSName") or "").rstrip("."), "ip": p.get("TailscaleIPs") or [], "en_ligne": bool(p.get("Online")), "os": p.get("OS", "")}
            d["" if p is moi else x["hote"]] = x
        _reseau.update(t=time.time(), d=d)
    return _reseau["d"]

def vient_de(hote, ip): return bool(hote) and ip in (reseau().get(hote) or {}).get("ip", [])
def qui(ip): return next((h for h, x in reseau().items() if h and ip in x["ip"]), "")

def candidats():
    """Les machines Linux du compte qui ne sont pas encore liées."""
    pris = {o["hote"] for o in lire()}; return sorted(h for h, x in reseau().items() if h and x["os"] == "linux" and h not in pris)

# --- parler à un autre PC
def _connexion(o, delai):
    """HTTPS vers l'adresse Tailscale de ce PC ; son certificat doit porter son nom."""
    c = http.client.HTTPSConnection(o["hote"], o.get("port", 443), timeout=delai, context=ssl.create_default_context()); ip = next((x for x in (reseau().get(o["hote"]) or {}).get("ip", []) if ":" not in x), o["hote"])
    c._create_connection = lambda a, *k, **kv: socket.create_connection((ip, a[1]), *k, **kv); return c

def _entetes(o, pour=""):
    from .distance import BISCUIT
    h = o["hote"] + ("" if o.get("port", 443) == 443 else ":%d" % o["port"])
    return dict({"Host": h, "Origin": "https://" + h, "X-Appareil": pour.encode("ascii", "ignore").decode()}, **({"Cookie": "%s=%s" % (BISCUIT, o["jeton"])} if o.get("jeton") else {}))

def appeler(o, chemin, d=None, delai=6):
    """(code, réponse). Lève OSError si l'autre PC ne répond pas."""
    c = _connexion(o, delai)
    try:
        c.request("GET" if d is None else "POST", chemin, None if d is None else json.dumps(d).encode(), dict(_entetes(o), **({} if d is None else {"Content-Type": "application/json"}))); r = c.getresponse()
        try: return r.status, json.loads(r.read(1 << 22) or b"{}")
        except ValueError: return r.status, {}
    except http.client.HTTPException as e: raise OSError(str(e))
    finally: c.close()

def relayer(p, o, chemin, n=None):
    """Recopie la demande de la page vers ce PC, et sa réponse au fil de l'eau. « n » : taille de ce que la page envoie."""
    c = _connexion(o, 90); parti = False
    class Corps:                                                     # lu au fur et à mesure : une vidéo ne passe jamais en entier en mémoire
        reste = n or 0
        def read(self, k=65536): b = p.rfile.read(min(k if k > 0 else 65536, self.reste)) if self.reste else b""; self.reste -= len(b); return b
    try:
        h = _entetes(o, p.nom_appareil)
        if n is not None: h.update({"Content-Length": str(n), "Content-Type": p.headers.get("Content-Type", "")})
        c.request("GET" if n is None else "POST", chemin, None if n is None else Corps(), h); r = c.getresponse()
        genre = r.headers.get("Content-Type", "application/json"); code = 502 if r.status in (401, 403) else r.status     # la page, elle, reste associée à ce PC
        if code == 502: r.read(); return p.rendre(502, {"erreur": "%s ne reconnaît plus ce PC. Liez-les de nouveau dans GUSTAVE › Réglages › Téléphone et accès à distance." % o["nom"]})
        p.send_response(code); p.entetes(genre); [p.send_header(k, r.headers[k]) for k in ("Content-Length", "X-Vue", "Content-Disposition") if r.headers.get(k)]; p.end_headers(); parti = True
        while b := r.read1(65536): p.wfile.write(b); p.wfile.flush()
    except (OSError, http.client.HTTPException):
        if not parti: p.rendre(504, {"erreur": "%s ne répond pas" % o["nom"]})
    finally: c.close()

# --- lier deux PC
def lire_adresse(t):
    m = re.fullmatch(r"(?:https://)?([a-z0-9-]+(?:\.[a-z0-9-]+)*\.ts\.net)\.?(?::(\d{2,5}))?/?", (t or "").strip().lower())
    if not m: raise ValueError("Cette adresse ne ressemble pas à https://nom-du-pc.….ts.net")
    return m.group(1), int(m.group(2) or 443)

def lier(adresse, code):
    """Rend le nom du PC lié. Lève ValueError avec une phrase à montrer."""
    from . import distance as D
    hote, port = lire_adresse(adresse); moi = liaison.etape(); _reseau["t"] = 0
    if moi[0] != "pret": raise ValueError("Activez d'abord l'accès à distance sur ce PC")
    if hote == lire_adresse(moi[1])[0]: raise ValueError("C'est l'adresse de ce PC")
    if hote not in reseau(): raise ValueError("Ce PC n'est pas sur votre compte Tailscale")
    retour = secrets.token_urlsafe(32); r = None
    for p in ([port] if port != 443 else [443, 8443, 10000]):
        try: r = appeler({"hote": hote, "port": p}, "/api/lier", {"code": code, "nom": socket.gethostname(), "adresse": moi[1], "retour": retour}); port = p
        except OSError: continue
        if r[0] == 200 or "erreur" in r[1]: break                    # 443 sert peut-être déjà à autre chose sur ce PC
    if not r: raise ValueError("Ce PC ne répond pas. Est-il allumé, avec l'accès à distance activé ?")
    if r[0] != 200 or not r[1].get("jeton"): raise ValueError(r[1].get("erreur") or "Ce PC a refusé la liaison. OS XIII y est-il à jour ?")
    D.inscrire(r[1]["nom"], retour, genre="pc", hote=hote); garder({"id": secrets.token_hex(4), "nom": r[1]["nom"], "hote": hote, "port": port, "jeton": r[1]["jeton"], "vu": time.time(), "etat": r[1].get("etat") or {}}); return r[1]["nom"]

def accepter(c, ip):
    """De l'autre côté : le code vient d'être vérifié. Rend ce qu'il faut répondre."""
    from . import distance as D
    hote, port = lire_adresse(c.get("adresse")); j = secrets.token_urlsafe(32)
    if not vient_de(hote, ip) or not re.fullmatch(r"[\w-]{40,60}", str(c.get("retour"))): raise ValueError("Ce PC n'est pas sur le même compte Tailscale")
    nom = D.nettoyer_nom(c.get("nom")); [D.retirer(a["id"]) for a in D.appareils() if a.get("genre") == "pc" and a.get("hote") == hote]
    D.inscrire(nom, j, genre="pc", hote=hote); garder({"id": secrets.token_hex(4), "nom": nom, "hote": hote, "port": port, "jeton": c["retour"], "vu": time.time(), "etat": {}})
    return {"jeton": j, "nom": socket.gethostname(), "etat": ici()}

# --- état
def cartes():
    """Adresses matérielles des prises réseau de ce PC : les seules qui savent le réveiller."""
    R = []
    for d in glob.glob("/sys/class/net/*"):
        if os.path.exists(d + "/device") and not os.path.isdir(d + "/wireless"):
            try: a = open(d + "/address").read().strip()
            except OSError: continue
            if re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}", a) and a != "00:00:00:00:00:00": R.append(a)
    return R

def ici():
    """Ce PC, vu d'un autre."""
    from . import accords as A, cerveau as C, distance as D, emprunt, moteur_ici, travaux as T, videos
    k = C.choix(); local = k == "local"; v = moteur_ici.actif() if local else None; e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")); d = shutil.disk_usage(os.path.expanduser("~"))
    return {"nom": socket.gethostname(), "pret": not local or G.pret(), "message": G.message_etat() if local else "", "modele": v["modele"].split("/")[-1][:60] if v else (p[1] if p else "") if local else C.EN_LIGNE.get(k, ("OpenJarvis",))[0],
            "rang": v["rang"] if v else emprunt.rang(e.get("actif")) if local else len(G.PALIERS), "occupe": sum(f.occupe and not f.attend for f in list(D._fils.values())), "file": len([x for x in T.lire()["L"] if x["etat"] == "attente"]),
            "libre": d.free // 10**9, "total": d.total // 10**9, "accords": len(A.en_attente()), "arret": A.arrete(), "cartes": cartes(), "prete": emprunt.ouvert(), "video": videos.pret_a_preter(), "ctx": v["ctx"] if v else e.get("ctx", 8192)}

def liste(frais=False):
    """[ce PC, puis les autres] : {id, nom, en_ligne, vu, …état}. Demandé à tous en même temps, gardé dix secondes."""
    with _demande:
        if frais or time.time() - _vu["t"] > 10:
            def un(o):
                try: c, e = appeler(o, "/api/pc", delai=4)
                except OSError: c, e = 0, {}
                if c == 200:
                    if time.time() - o.get("vu", 0) > 300 or o.get("etat", {}).get("cartes") != e.get("cartes"): changer(o["id"], vu=time.time(), etat=e, nom=str(e.get("nom") or o["nom"])[:40])
                    return dict(e, id=o["id"], en_ligne=True)
                return dict(o.get("etat") or {}, id=o["id"], nom=o["nom"], en_ligne=False, vu=o.get("vu", 0), pret=False, delie=c in (401, 403))
            L = lire()
            with concurrent.futures.ThreadPoolExecutor(8) as x: _vu["L"] = list(x.map(un, L)) if L else []
            _vu["t"] = time.time()
        return [dict(ici(), id="", en_ligne=True)] + [{k: v for k, v in e.items() if k != "cartes"} | {"reveil": bool(e.get("cartes")) and not e["en_ligne"]} for e in _vu["L"]]

def conseil(L=None):
    """L'identifiant du PC à prendre : prêt, libre, puis le modèle le plus capable. À égalité, celui-ci."""
    P = [e for e in L or liste() if e["en_ligne"] and e.get("pret") and not e.get("arret") and e.get("libre", 1) > 0]
    return max(P, key=lambda e: (not e.get("occupe") and not e.get("file"), e.get("rang", 0), -e.get("file", 0), e["id"] == ""))["id"] if P else ""

# --- réveil
def appel_reveil(adresses):
    """Le paquet qui réveille, sur chaque réseau de ce PC."""
    A = [a for a in adresses if re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}", str(a))][:8]; n = 0; D = {"255.255.255.255"}
    try:
        import subprocess
        D |= {m for m in re.findall(r"\bbrd (\d+\.\d+\.\d+\.\d+)", subprocess.run(["ip", "-4", "addr"], capture_output=True, text=True, timeout=5).stdout)}
    except (OSError, subprocess.SubprocessError): pass
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for a in A:
            for d in D:
                try: s.sendto(b"\xff" * 6 + bytes.fromhex(a.replace(":", "")) * 16, (d, 9)); n += 1
                except OSError: pass
    return n

def reveiller(i):
    o = trouver(i); a = (o or {}).get("etat", {}).get("cartes") or []
    if not a: raise ValueError("Je ne connais pas la prise réseau de ce PC : il faut l'avoir vu allumé une fois, branché par câble")
    appel_reveil(a)
    for x in lire():
        if x["id"] != i: threading.Thread(target=_demander_reveil, args=(x, a), daemon=True).start()

def _demander_reveil(x, a):
    try: appeler(x, "/api/reveil", {"cartes": a}, 5)
    except OSError: pass

def avertir(titre, texte, lien):
    """Aucun téléphone n'est abonné ici : les PC liés préviennent les leurs."""
    def un(o):
        try: appeler(o, "/api/avis", {"titre": titre[:80], "texte": texte[:300], "lien": lien}, 10)
        except OSError: pass
    T = [threading.Thread(target=un, args=(o,), daemon=True) for o in lire()]; [t.start() for t in T]; return T
