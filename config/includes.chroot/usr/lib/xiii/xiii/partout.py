# OS XIII — le même GUSTAVE sur tous ses PC (GA11) : compétences, mémoire, choix de modèles et réglages suivent d'un PC à l'autre.
#   Chaque PC tient un registre : pour chaque compétence, chaque ligne de mémoire, chaque choix, sa valeur et l'heure de son dernier changement. Le changement le plus récent gagne.
#   Trois chemins, au choix ou ensemble : le relais Google, chiffré (commun.py), qui porte aussi les conversations ; la liaison directe entre PC reliés (emprunt.py, ordis.py), à autoriser des DEUX côtés ; un dossier du Drive, ou n'importe quel dossier synchronisé (OneDrive, Dropbox, disque réseau).
#   Dans un dossier, chaque PC n'écrit que son propre fichier (GUSTAVE/Partout/ID.gustave-pc, un zip) et lit ceux des autres : jamais deux PC sur le même fichier.
# Ne partent jamais : clés, comptes, adresses de serveurs, accès à distance, conversations, fichiers. Le modèle de base reste propre à chaque PC ; un modèle trop lourd pour un PC y est remplacé, sans toucher au choix des autres.
# Avant d'appliquer ce qui arrive, un point de retour est pris (arriere.py). Si beaucoup de compétences disparaissent d'un coup, rien n'est retiré ailleurs sans l'accord de la personne.
# Fichier : ~/.local/share/xiii/gustave/partout.json. Application développée par Matthieu Lamotte.
import glob, hashlib, http.client, io, json, os, re, secrets, socket, sys, threading, time, zipfile
from . import arriere as RE, competences as K, config, gustave as G, modeles as MO, moteurs as M, souvenirs as S

TOUS, MAXI, EXT = 60, 80 << 20, ".gustave-pc"
QUOI = {"competences": "cer", "memoire": "m", "modeles": "g", "reglages": "s"}           # c fichiers, e états, r corrections ; m mémoire ; g modèles ; s réglages
REGLAGES = {"effort": ("auto", "faible", "moyen", "fort", "maximum"), "consigne": str, "web": ("auto", "demande", "non"), "avec": ("", "claude", "auto"), "auto_reserve": (50, 65, 80, 95), "claude_modele": ("opus", "sonnet", "haiku"), "apprendre": bool, "equipe": list, "equipe_perso": ("demander", "ici", "libre"), "hybride": dict, "agents": list, "personnalite": str, "personnalite_texte": str, "visi": dict}          # ce qui est un goût de la personne ; jamais les droits, les dossiers interdits ni l'accès à distance, propres à chaque PC
CHOIX = ("code", "reflechir", "ecrire", "traduire", "voir", "dessiner", "filmer")
INTERDIT = re.compile(r'[<>:"\\|?*\x00-\x1f]|(?:^|/)\.{1,2}(?:/|$)|(?:^|/)(?:con|prn|aux|nul|com\d|lpt\d)(?:\.|/|$)|[. ](?:/|$)', re.I)
_etats = {}; _seul = threading.RLock()
class Pas(ValueError):
    """Une phrase à montrer."""

def _f(): return os.path.join(G.DOSSIER, "partout.json")
def _json(f, sinon):
    try: d = json.load(open(f, encoding="utf-8")); return d if isinstance(d, type(sinon)) else sinon
    except (OSError, ValueError): return sinon
def reglage(): r = G.reglage().get("partout"); return dict({"actif": False, "competences": True, "memoire": True, "modeles": True, "reglages": True, "pcs": [], "accueille": [], "dossier": "", "drive": False}, **(r if isinstance(r, dict) else {}))
def regler(**kv): G.regler(partout=dict(reglage(), **kv))
def actif(): return bool(reglage()["actif"])
def _lire():
    d = _json(_f(), {})
    return dict({"id": "", "items": {}, "ecarts": {}, "vus": {}}, **d)
def _garder(d): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
class _Main:
    """Une seule main à la fois sur le registre, dans ce programme et entre programmes."""
    def __enter__(self): _seul.acquire(); self.v = RE._Seul(".partout"); self.v.__enter__()
    def __exit__(self, *a): self.v.__exit__(*a); _seul.release()
def suivi(k):
    r = reglage(); return any(r[q] and k[:1] in L and (q != "memoire" or S.active()) for q, L in QUOI.items())

# --- ce qu'il y a sur ce PC
def ici():
    """{clé: valeur} de tout ce qui suit. Un fichier vaut son empreinte ; son contenu est rangé par arriere.py."""
    r = reglage(); R = {}
    if r["competences"]:
        R.update({"c/" + f: h for f, h in RE._fichiers().items() if not INTERDIT.search(f)}); e = K._etat()
        for n in ("eteintes", "allumees", "toujours"): R.update({"e/%s/%s" % (n, i): True for i in e.get(n, [])})
        R.update({"e/relues/" + i: v for i, v in e.get("relues", {}).items()}); R.update({"r/" + i: L for i, L in e.get("retours", {}).items() if L})
    if r["memoire"] and S.active(): R.update({"m/%s/%s" % (rub, c or "« " + v): v for rub, c, v in S.lire()})
    if r["modeles"]:
        for m in CHOIX:
            v = M.choisi(m); g = v.partition(":")[0]
            if v and v != "auto" and g != "adresse": R["g/" + m] = {"v": v, "fiche": M.fiche(v)} if v in G.PAR_CLE.perso() else {"v": v}
        n = M.melange().get("nom")
        if n: R["g/nom"] = {"v": n}
    if r["reglages"]: x = G.reglage(); R.update({"s/" + k: x[k] for k, V in REGLAGES.items() if k in x and x[k] is not None and _permis(k, x[k])})
    return R

def _permis(k, v): V = REGLAGES.get(k); return isinstance(v, V) and len(str(v)) < (200000 if k == "agents" else 6000) if isinstance(V, type) else V is not None and v in V
def relever(d, maintenant=None):
    """Note dans le registre ce qui a changé ici. Rend vrai si quelque chose a bougé."""
    a = ici(); I = d["items"]; n = maintenant or time.time(); neuf = not d["id"]; bouge = False; attente = d.get("disparues", 0)
    if neuf: d["id"] = secrets.token_hex(6)
    for k, (voulu, mis) in list(d["ecarts"].items()):                # un choix d'un autre PC que celui-ci ne peut pas suivre : tant que la personne n'y touche pas ici, on garde celui des autres
        if a.get(k) == mis: a[k] = voulu if voulu is not None else a.get(k)
        else: del d["ecarts"][k]
        if a.get(k) is None: a.pop(k, None)
    for k, v in a.items():
        x = I.get(k)
        if x and x.get("v") == v and not x.get("x"): continue
        t = max(n, x["t"] + .001) if x else _age(k, n)
        I[k] = {"t": round(t, 3), "v": v}; bouge = True
    partis = [k for k, x in I.items() if not x.get("x") and k not in a and suivi(k)]
    noms = lambda L: {k.split("/")[1] for k in L}; C = noms(k for k in partis if k[0] == "c") - noms(k for k in a if k[0] == "c"); total = len(noms(k for k, x in I.items() if k[0] == "c" and not x.get("x")))
    if (len(C) > 2 and len(C) * 2 > total or C and not os.path.isdir(K.dossier(False))) and d.get("accord") != "retirer": d["disparues"] = len(C); partis = [k for k in partis if k[0] not in "ce"]        # dossier débranché, renommé, vidé par erreur ?
    else: d.pop("disparues", None); d.pop("accord", None)
    for k in partis: I[k] = {"t": round(max(n, I[k]["t"] + .001), 3), "x": True}; bouge = True
    return bouge or attente != d.get("disparues", 0)
def _age(k, n):
    """À la première fois, l'heure du fichier : sur deux PC déjà remplis, la version la plus récente gagne."""
    f = os.path.join(K.dossier(False), *k[2:].split("/")) if k[0] == "c" else K._f() if k[0] in "er" else S.fichier() if k[0] == "m" else G.REGLAGE
    try: return min(n, os.path.getmtime(f))
    except OSError: return n

def empreinte(I): return hashlib.sha256(json.dumps(sorted((k, x["t"], x.get("v"), bool(x.get("x"))) for k, x in I.items() if suivi(k)), ensure_ascii=False).encode()).hexdigest()

# --- le paquet
def paquet(d):
    I = {k: x for k, x in d["items"].items() if suivi(k)}; b = io.BytesIO(); n = 0
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("etat.json", json.dumps({"version": 1, "id": d["id"], "nom": socket.gethostname(), "items": I}, ensure_ascii=False))
        for h, k in sorted({x["v"]: k for k, x in I.items() if k[0] == "c" and not x.get("x")}.items()):
            for f in (RE._d("objets", h), os.path.join(K.dossier(False), *k[2:].split("/"))):
                try: o = open(f, "rb").read()
                except OSError: continue
                if hashlib.sha256(o).hexdigest() == h: n += len(o); z.writestr("c/" + h, o); break
            if n > MAXI: raise Pas("Tes compétences dépassent 80 Mo : retire les plus gros fichiers joints.")
    return b.getvalue()

def _bon(k, x):
    """Un élément venu d'ailleurs a-t-il la bonne forme ? Rien n'est cru sur parole."""
    if not isinstance(k, str) or len(k) > 400 or not isinstance(x, dict) or type(x.get("t")) not in (int, float) or not 0 <= x["t"] < 1e11: return False
    v = x.get("v"); g, _s, r = k.partition("/")
    if not r or g not in ("c", "e", "r", "m", "g", "s"): return False
    if g == "s": return r in REGLAGES and (bool(x.get("x")) or _permis(r, v))
    if g == "c" and (INTERDIT.search(r) or r.startswith("/") or r.count("/") > 8): return False
    if g == "e" and not re.fullmatch(r"(?:eteintes|allumees|toujours|relues)/[a-z0-9-]{1,80}", r): return False
    if g == "r" and not re.fullmatch(r"[a-z0-9-]{1,80}", r): return False
    if g == "m" and (r.split("/")[0] not in S.RUBRIQUES or "\n" in r): return False
    if g == "g" and r not in CHOIX + ("nom",): return False
    if x.get("x"): return True
    if g == "c": return isinstance(v, str) and bool(re.fullmatch(r"[0-9a-f]{64}", v))
    if g == "e": return isinstance(v, str) and len(v) < 80 if r.startswith("relues/") else v is True
    if g == "r": return isinstance(v, list) and len(v) <= K.MAXI_RETOURS and all(isinstance(t, str) and len(t) < 600 for t in v)
    if g == "m": return isinstance(v, str) and 0 < len(v) < 600 and "\n" not in v and not S.SENSIBLE.search(S.plat(v))
    return isinstance(v, dict) and isinstance(v.get("v"), str) and len(v["v"]) < 80 and len(json.dumps(v)) < 4000

def ouvrir(b):
    """(état, {empreinte: contenu}) d'un paquet. Lève Pas s'il est abîmé."""
    try:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if sum(i.file_size for i in z.infolist()) > MAXI * 2 or len(z.infolist()) > 8000: raise Pas("Ce paquet est trop gros.")
            e = json.loads(z.read("etat.json")); C = {}
            if e.get("version") != 1: raise Pas("Ce PC a une version de GUSTAVE plus récente : mets celui-ci à jour.")
            for i in z.namelist():
                if re.fullmatch(r"c/[0-9a-f]{64}", i):
                    o = z.read(i)
                    if len(o) <= RE.MAXI and hashlib.sha256(o).hexdigest() == i[2:]: C[i[2:]] = o
            return {"id": str(e["id"])[:20], "nom": re.sub(r"[\x00-\x1f<>]", "", str(e["nom"]))[:40], "items": {k: x for k, x in e["items"].items() if _bon(k, x)}}, C
    except (zipfile.BadZipFile, KeyError, ValueError, TypeError, AttributeError, OSError, RuntimeError) as x:
        if isinstance(x, Pas): raise
        raise Pas("Ce paquet est abîmé.") from x

# --- réunir
def _cle(x): return (x["t"], bool(x.get("x")), json.dumps(x.get("v"), sort_keys=True))
def reunir(d, e, C):
    """Prend ce que l'autre a de plus récent, et l'applique ici. Rend le nombre de changements."""
    I = d["items"]; n = time.time(); N = {}
    for k, x in e["items"].items():
        if not suivi(k): continue
        x = {"t": min(x["t"], n), **({"x": True} if x.get("x") else {"v": x["v"]})}                    # une horloge en avance ne gagne pas pour toujours
        if k in I and _cle(x) <= _cle(I[k]): continue
        if k[0] == "c" and not x.get("x") and x["v"] not in C and not os.path.exists(RE._d("objets", x["v"])): continue        # le contenu n'est pas arrivé : ce sera pour la prochaine fois
        if k in I and x.get("v") == I[k].get("v") and bool(x.get("x")) == bool(I[k].get("x")): I[k] = x; continue            # même valeur, seule l'heure change
        if k not in I and x.get("x"): I[k] = x; continue
        N[k] = x
    if N: _appliquer(d, N, C); I.update(N); _garder(d); RE.relever("Reçu de %s" % e["nom"])
    return len(N)

def _appliquer(d, N, C):
    RE.relever(); b = K.dossier(); racine = os.path.realpath(b) + os.sep
    for k, x in N.items():
        if k[0] != "c": continue
        p = os.path.join(b, *k[2:].split("/"))
        if not os.path.realpath(p).startswith(racine): continue      # un lien dans le dossier mènerait ailleurs
        if x.get("x"):
            if os.path.isfile(p):
                os.remove(p); q = os.path.dirname(p)
                while os.path.realpath(q) + os.sep != racine and not os.listdir(q): os.rmdir(q); q = os.path.dirname(q)
            continue
        o = C.get(x["v"])
        if o is None: o = open(RE._d("objets", x["v"]), "rb").read()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "wb") as f: f.write(o)
        os.replace(p + ".tmp", p)
    E = {k: x for k, x in N.items() if k[0] in "er"}
    if E:
        e = K._etat(); L = {n: list(e.get(n, [])) for n in ("eteintes", "allumees", "toujours")}; rel, ret = dict(e.get("relues", {})), dict(e.get("retours", {}))
        for k, x in E.items():
            g, *r = k.split("/"); i = r[-1]; ou = ret if g == "r" else rel if r[0] == "relues" else None
            if ou is None: L[r[0]] = [y for y in L[r[0]] if y != i] + ([] if x.get("x") else [i])
            elif x.get("x"): ou.pop(i, None)
            else: ou[i] = x["v"]
        L["toujours"] = L["toujours"][-3:]; K._regler(relues=rel, retours=ret, **{n: (v if n == "toujours" else sorted(v)) for n, v in L.items()})
    K._cache.clear(); E = {k: x for k, x in N.items() if k[0] == "m"}
    if E and S.active():
        T = {"m/%s/%s" % (r, c or "« " + v): (r, c, v) for r, c, v in S.lire()}
        for k, x in E.items():
            _m, rub, c = k.split("/", 2)
            if x.get("x"): T.pop(k, None)
            else: T[k] = (rub, "" if c.startswith("« ") else c, x["v"])
        S.ecrire(list(T.values())[-S.MAXI:])
    for k, x in N.items():
        if k[0] == "g": _choisir(d, k, x)
    E = {k[2:]: None if x.get("x") else x["v"] for k, x in N.items() if k[0] == "s"}
    if E: G.regler(**E)

def _choisir(d, k, x):
    """Un choix de modèle fait ailleurs. S'il ne convient pas à ce PC, celui d'ici reste, et le choix des autres n'est pas touché."""
    from . import cerveau as C, renfort as RF
    m = k[2:]; v = "" if x.get("x") else x["v"]["v"]; g, _p, i = v.partition(":"); d["ecarts"].pop(k, None)
    if m == "nom": return M.renommer(v or "Mon GUSTAVE")
    ok = True; f = None if x.get("x") else x["v"].get("fiche")
    if m in M.REGLAGES: ok = not v or v in M.studio(m).MODELES and not M.studio(m).avis(v).startswith("Trop")
    elif g == "compte": ok = i in RF.actives()
    elif g == "cle": ok = i in C.en_ligne()
    elif v:
        try:
            if v not in G.PAR_CLE and f: M.ajouter(MO.valide(dict(f, cle=v)))
            ok = v in G.PAR_CLE and not M.avis(G.PAR_CLE[v], m == "discuter").startswith("Trop")
        except ValueError: ok = False
    if ok:
        try: return M.choisir(m, v or ("auto" if m in M.REGLAGES else ""))
        except ValueError: pass
    d["ecarts"][k] = [x.get("v"), ici().get(k)]

# --- par un PC relié
def _echange(o, chemin, corps=None):
    """(code, octets) d'un PC relié, par la maison ou par Tailscale."""
    from . import emprunt as EM, ordis
    try:
        if o["par"] == "maison": c, _v = EM._maison(o, 6); h = {"Authorization": "Bearer " + o["jeton"]}; chemin = "/partout" + chemin
        else: c = ordis._connexion(o, 6); h = ordis._entetes(o); chemin = "/api/partout" + chemin
        try:
            c.connect() if not c.sock else None; c.sock.settimeout(120); c.request("GET" if corps is None else "POST", chemin, corps, dict(h, **({"Content-Type": "application/zip"} if corps is not None else {}))); r = c.getresponse(); return r.status, r.read(MAXI)
        finally: c.close()
    except http.client.HTTPException as e: raise OSError(str(e)) from e

def permis(a):
    """Cet appareil (un PC relié à celui-ci) peut-il partager son GUSTAVE avec le nôtre ? Seulement si la personne l'a coché ici."""
    return actif() and a.get("genre") in ("voisin", "pc") and a["id"] in reglage()["accueille"]
def recevoir(a, corps=None):
    """Un PC relié appelle : (code, réponse). Sans corps, notre empreinte ; avec, son paquet contre le nôtre."""
    if not permis(a): return 403, {"erreur": "À cocher aussi sur ce PC"}
    try:
        e = ouvrir(corps) if corps is not None else None
        with _Main():
            d = _lire(); bouge = relever(d); bouge and _garder(d)
            if e is None: return 200, {"empreinte": empreinte(d["items"])}
            n = reunir(d, *e); d["vus"][e[0]["id"]] = {"nom": e[0]["nom"], "t": time.time(), "par": "liaison"}; _garder(d); b = paquet(d)
        if n: _prevenir(e[0]["nom"], n)
        return 200, b
    except Pas as x: return 400, {"erreur": str(x)}

def _avec(o):
    s, r = _echange(o, "")
    if s in (401, 403, 404): raise Pas({403: "Coche aussi ce PC sur %s" % o["nom"], 404: "GUSTAVE n'est pas à jour sur %s" % o["nom"]}.get(s, "%s ne reconnaît plus ce PC" % o["nom"]))
    if s != 200: raise OSError("%s répond %d" % (o["nom"], s))
    with _Main(): d = _lire(); m = empreinte(d["items"]); b = None
    if json.loads(r).get("empreinte") == m: return 0
    with _Main(): b = paquet(_lire())
    s, r = _echange(o, "", b)
    if s != 200: raise Pas(json.loads(r or b"{}").get("erreur") or "%s répond %d" % (o["nom"], s))
    e, C = ouvrir(r)
    with _Main(): d = _lire(); n = reunir(d, e, C); d["vus"][e["id"]] = {"nom": e["nom"], "t": time.time(), "par": "liaison"}; _garder(d)
    if n: _prevenir(e["nom"], n)
    return n

# --- par un dossier synchronisé
def propositions():
    """Les dossiers synchronisés trouvés sur ce PC : [(nom, chemin)]."""
    R = [("OneDrive", os.environ.get("OneDrive") or "~/OneDrive"), ("Dropbox", "~/Dropbox"), ("Nextcloud", "~/Nextcloud"), ("Google Drive", "~/Google Drive"), ("iCloud Drive", "~/iCloudDrive")]
    if G.WINDOWS: R += [("Google Drive", "%s:/%s" % (l, n)) for l in "GHIJDEF" for n in ("Mon Drive", "My Drive")]
    V = [(n, os.path.expanduser(c)) for n, c in R]; return [(n, c) for n, c in V if os.path.isdir(c)]
def _classeur(c): return os.path.join(c, "GUSTAVE", "Partout")
def _avec_dossier(c):
    if not os.path.isdir(c): raise Pas("Le dossier synchronisé n'est pas là en ce moment")
    p = _classeur(c); os.makedirs(p, exist_ok=True); n = 0
    for f in sorted(glob.glob(os.path.join(glob.escape(p), "*" + EXT))):
        if os.path.basename(f) == _lire()["id"] + EXT: continue
        s = os.stat(f); m = (s.st_mtime_ns, s.st_size)
        if _etats.get(f) == m or s.st_size > MAXI: continue
        try: e, C = ouvrir(open(f, "rb").read())
        except (OSError, Pas): continue                              # encore en cours d'arrivée : au prochain passage
        n += _prendre(e, C, "dossier"); _etats[f] = m
    with _Main(): d = _lire(); h = empreinte(d["items"]); f = os.path.join(p, d["id"] + EXT); b = None if _etats.get("ecrit") == (f, h) and os.path.exists(f) else paquet(d)
    if b:
        t = os.path.join(p, "." + d["id"] + ".tmp")
        with open(t, "wb") as o: o.write(b)
        os.replace(t, f); _etats["ecrit"] = (f, h)
    return n
def _prendre(e, C, par):
    with _Main(): d = _lire(); n = reunir(d, e, C) if e["id"] != d["id"] else 0; d["vus"][e["id"]] = {"nom": e["nom"], "t": time.time(), "par": par}; _garder(d)
    if n: _prevenir(e["nom"], n)
    return n
def _avec_drive():
    """Le compte Google d'OS XIII (drive.py), au même endroit que le dossier de Google Drive sous Windows."""
    from . import drive as DR
    if not DR.actif(): raise Pas("Google Drive n'est pas branché sur ce PC")
    c = _etats.get("drive") or DR.dossier("Partout", DR.dossier("GUSTAVE")); _etats["drive"] = c; n = 0; moi = _lire()["id"] + EXT
    for f in DR.chercher("'%s' in parents" % c):
        m = f.get("md5Checksum")
        if not f["name"].endswith(EXT) or f["name"] == moi or _etats.get(f["id"]) == m or int(f.get("size") or 0) > MAXI: continue
        with DR.appel("GET", DR.API + "/files/" + f["id"], brut=True, alt="media") as r: b = r.read(MAXI)
        try: e, C = ouvrir(b)
        except Pas: continue
        n += _prendre(e, C, "Google Drive"); _etats[f["id"]] = m
    with _Main(): d = _lire(); h = empreinte(d["items"]); b = None if _etats.get("monte") == h else paquet(d)
    if b:
        p = os.path.join(G.DOSSIER, "partout"); os.makedirs(p, exist_ok=True); p = os.path.join(p, moi)
        with open(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as o: o.write(b)
        DR.monter(p, c); _etats["monte"] = h
    return n

def _avec_google():
    """Le relais dans le compte Google de la personne : un paquet chiffré par PC."""
    from . import commun as CO
    V = _etats.setdefault("google", {}); n = 0
    for i, b in CO.paquets(V):
        if i == _lire()["id"]: continue
        try: e, C = ouvrir(b)
        except Pas: continue
        n += _prendre(e, C, "Google")
    with _Main(): d = _lire(); h = empreinte(d["items"]); b = None if _etats.get("google_monte") == h else paquet(d)
    if b: V["p/" + d["id"]] = CO.deposer_paquet(d["id"], b); _etats["google_monte"] = h
    return n

def _prevenir(nom, n): _etats["recu"] = {"nom": nom, "n": n, "t": time.time()}
def passer():
    """Un passage complet, par tous les chemins choisis. Rend le nombre de changements reçus."""
    from . import commun as CO, emprunt as EM
    if not actif(): return 0
    with _Main():
        d = _lire()
        if relever(d): _garder(d)
    r = reglage(); n = 0; E = {}
    chemins = [(o["id"], o["nom"], lambda o=o: _avec(o)) for o in EM.sources() if o["id"] in r["pcs"]] + ([("dossier", "Dossier", lambda: _avec_dossier(r["dossier"]))] if r["dossier"] else []) + ([("drive", "Google Drive", _avec_drive)] if r["drive"] else []) + ([("google", "Google", _avec_google)] if CO.relie() else [])
    for i, nom, f in chemins:
        try: n += f(); E[i] = {"t": time.time()}
        except Pas as e: E[i] = {"erreur": str(e)}
        except (OSError, ValueError, KeyError) as e:
            E[i] = {"erreur": str(e) if i in ("drive", "google") else "Le dossier ne se laisse pas écrire" if i == "dossier" else "Éteint, ou GUSTAVE n'y tourne pas"}
            if i == "drive": _etats.pop("drive", None)
    config.ecrire_json(os.path.join(G.DOSSIER, "partout-etat.json"), {"t": time.time(), "L": E, "recu": _etats.get("recu")}, 0o600, ensure_ascii=False); return n

# --- pour la page
def panneau():
    from . import boitier as B, distance as D, drive as DR, emprunt as EM
    r = reglage(); e = _json(os.path.join(G.DOSSIER, "partout-etat.json"), {}); L = e.get("L", {}); d = _lire(); P = {}
    for o in EM.sources(): P["o" + o["id"]] = {"id": "o" + o["id"], "nom": o["nom"], "coche": o["id"] in r["pcs"], "etat": L.get(o["id"], {}) if o["id"] in r["pcs"] else {}, "hote": o.get("hote")}
    for a in B.voisins() + [a for a in D.appareils() if a.get("genre") == "pc"]:
        x = next((x for x in P.values() if a.get("hote") and x["hote"] == a["hote"]), None)
        if x: x["id"] += ",a" + a["id"]; x["coche"] = x["coche"] and a["id"] in r["accueille"]
        else: P["a" + a["id"]] = {"id": "a" + a["id"], "nom": a["nom"], "coche": a["id"] in r["accueille"], "etat": {}, "appelle": True, "hote": None}
    T = [("Google Drive, avec le compte de ce PC", "drive")] if not G.WINDOWS and DR.actif() else []
    return dict({k: r[k] for k in ("actif", *QUOI, "dossier", "drive")}, pcs=[{k: v for k, v in x.items() if k != "hote"} for x in P.values()], dossiers=[{"nom": n, "chemin": c} for n, c in T + propositions()], etat_dossier=L.get("dossier") or {}, etat_drive=L.get("drive") or {},
                memoire_coupee=not S.active(), disparues=d.get("disparues", 0), vus=sorted(({"nom": v["nom"], "t": v["t"], "par": v["par"]} for v in d["vus"].values()), key=lambda v: -v["t"]), recu=e.get("recu"),
                ecarts=["%s : %s est trop lourd ou absent ici, ce PC garde « %s »" % (M.METIERS[k[2:]][0], M.nommer((v[0] or {}).get("v")), M.nommer(M.choisi(k[2:]))) for k, v in d["ecarts"].items() if k[2:] in M.METIERS])
def ordonner(c):
    """Ce que demande la page de ce PC. Lève ValueError avec une phrase à montrer."""
    f, v = c.get("quoi"), c.get("valeur"); r = reglage()
    if f in ("actif", *QUOI): regler(**{f: bool(v)})
    elif f == "pc":
        I = str(c.get("id") or "").split(","); S_ = {"o": set(r["pcs"]), "a": set(r["accueille"])}
        for i in I: (S_[i[:1]].add if v else S_[i[:1]].discard)(i[1:]) if i[:1] in S_ else None
        regler(pcs=sorted(S_["o"]), accueille=sorted(S_["a"]))
    elif f == "dossier":
        v = str(v or "").strip().strip('"')
        if v == "drive": regler(drive=True, dossier="")
        elif not v: regler(drive=False, dossier="")
        else:
            v = os.path.abspath(os.path.expanduser(v))
            if not os.path.isdir(v): raise Pas("Ce dossier n'existe pas.")
            if os.path.realpath(v) == os.path.realpath(os.path.expanduser("~")): raise Pas("Choisis un dossier synchronisé, pas tout ton dossier personnel.")
            regler(dossier=v, drive=False)
    elif f == "disparues" and v in ("retirer", "remettre"):
        with _Main():
            d = _lire()
            if v == "retirer": d["accord"] = "retirer"; relever(d); _garder(d)
            else:
                b = ici(); N = {k: x for k, x in d["items"].items() if k[0] == "c" and not x.get("x") and k not in b and os.path.exists(RE._d("objets", x["v"]))}; _appliquer(d, N, {}); relever(d); _garder(d)
    elif f != "maintenant": raise Pas("Demande inconnue")
    if f != "maintenant" or actif(): passer()
    return panneau()

def veiller():
    def boucle():
        while True:
            try: actif() and passer()
            except Exception as e: print("partout :", e, file=sys.stderr)
            time.sleep(TOUS)
    threading.Thread(target=boucle, daemon=True).start()
