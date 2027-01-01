# OS XIII — ce qu'une réponse a changé dans les fichiers (T2, T3) : on le relit ligne par ligne, on remet ce qu'on ne veut pas, et on revient à n'importe quelle réponse.
# Le dossier suivi est celui où la conversation travaille (projet, dépôt Git ou dossier choisi). Avant chaque question, on note l'état de ses fichiers ; après la réponse, on garde l'avant et l'après de ceux qui ont changé.
#   avant(f) / apres(f, etat, base)       autour d'une réponse (distance.py)
#   ordonner({faire: "voir" | "remettre" | "revenir", fil, id, …})          pour la page
# Rien n'est suivi sans dossier choisi (le journal de GUSTAVE sait déjà annuler), dans une conversation sans trace, ni pour les fichiers qui portent des clés. Application développée par Matthieu Lamotte.
import difflib, hashlib, json, os, re, shutil, threading, time, uuid, zlib
from . import config, gustave as G
LOURD, TOTAL, NOMBRE, JOURS = 2 << 20, 80 << 20, 3000, 45              # octets par fichier et en tout, nombre de fichiers, jours gardés
IGNORES = {".git", ".gustave", "node_modules", "__pycache__", ".venv", "venv", ".cache", ".next", "dist", "build"}
_verrou = threading.RLock(); _vus = {}                                # {chemin: (taille, date, empreinte)} : un fichier qui n'a pas bougé n'est pas relu

class Pas(ValueError):
    """Impossible, avec la raison."""

def _rep(*x): return os.path.join(G.DOSSIER, "changements", *x)
def _poser(b):
    e = hashlib.sha256(b).hexdigest(); p = _rep("contenus", e[:2], e)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True); t = "%s.%s" % (p, uuid.uuid4().hex[:6])
        with open(t, "wb") as f: f.write(zlib.compress(b, 1))
        os.replace(t, p)
    else: os.utime(p)
    return e
def contenu(e):
    if e is None: return None
    try: return zlib.decompress(open(_rep("contenus", e[:2], e), "rb").read())
    except (OSError, zlib.error): raise Pas("GUSTAVE n'a plus cette ancienne version")

def _secret(r):
    from .outils_gustave import SECRET
    return SECRET.search("/" + r)
def _lire(p):
    """L'empreinte d'un fichier, son contenu gardé de côté. None : absent, trop lourd, ou un lien."""
    try:
        s = os.lstat(p); v = _vus.get(p)
        if not os.path.isfile(p) or os.path.islink(p) or s.st_size > LOURD: return None
        if v and v[:2] == (s.st_size, s.st_mtime_ns): return v[2]
        e = _poser(open(p, "rb").read()); _vus[p] = (s.st_size, s.st_mtime_ns, e); return e
    except OSError: return None

def dossier(f):
    """Où cette conversation travaille, et si c'est un dépôt Git."""
    from . import chantier as CH, projet_ia as PI
    p = PI.lire(f.id) if PI.est(f.id) else None; d = os.path.realpath(p["dossier"]) if p else f.d.dossier
    if not d or not os.path.isdir(d) or d in (os.path.realpath(os.path.expanduser("~")), os.path.realpath("/")): return "", False
    c = CH.de(d); return (c.racine, True) if c and not c.ombre else (d, False)

def _photo(ou, git):
    """L'état des fichiers. Dans un dépôt, Git connaît déjà le reste : on ne garde que ce qui diffère de lui."""
    from . import chantier as CH
    if git:
        ok, t = CH.git(ou, "rev-parse", "HEAD"); S = {r: _lire(os.path.join(ou, *r.split("/"))) for r in CH.Chantier(ou, ou).changes()[:NOMBRE] if not _secret(r)}; return {"tete": t if ok else "", "F": S}
    F, n = {}, 0
    for d, ds, fs in os.walk(ou):
        ds[:] = sorted(x for x in ds if x not in IGNORES and not os.path.islink(os.path.join(d, x)))
        for x in sorted(fs):
            p = os.path.join(d, x); r = os.path.relpath(p, ou).replace(os.sep, "/")
            if _secret(r): continue
            try: o = os.lstat(p).st_size
            except OSError: continue
            if o > LOURD: continue
            n += o
            if n > TOTAL or len(F) >= NOMBRE: return None               # un dossier de rushes ou tout un disque : pas suivi
            F[r] = _lire(p)
    return {"tete": None, "F": F}

def _de(ou, ph, r):
    """L'empreinte de ce fichier dans cette photo."""
    from . import chantier as CH
    if r in ph["F"] or ph["tete"] is None: return ph["F"].get(r)
    if not ph["tete"]: return None
    import subprocess
    x = subprocess.run([CH._exe("git") or "git", "-C", ou, "show", "%s:%s" % (ph["tete"], r)], capture_output=True, stdin=subprocess.DEVNULL, timeout=30, **CH._CACHE); return _poser(x.stdout) if x.returncode == 0 and len(x.stdout) <= LOURD else None

def avant(f):
    try:
        if getattr(f.d, "prive", False): return None
        ou, git = dossier(f)
        with _verrou: ph = _photo(ou, git) if ou else None
        return (ou, git, ph) if ph else None
    except Exception: return None                                     # suivre ne doit jamais empêcher de répondre

def _comparer(ou, A, B):
    from . import chantier as CH
    N = set(A["F"]) | set(B["F"])
    if A["tete"] and B["tete"] and A["tete"] != B["tete"]: N |= {r for r in CH.git(ou, "diff", "--name-only", A["tete"], B["tete"])[1].split("\n") if r and not _secret(r)}
    R = {}
    for r in sorted(N):
        a, b = _de(ou, A, r), _de(ou, B, r)
        if a != b: R[r] = [a, b]
    return R

def _f(fil, i): return _rep(fil, i + ".json")
def lire(fil, i):
    if not re.fullmatch(r"[\w-]{1,60}", str(fil)) or not re.fullmatch(r"[0-9a-f]{10}", str(i)): raise Pas("Ces changements n'existent pas")
    try: return json.load(open(_f(fil, i), encoding="utf-8"))
    except (OSError, ValueError): raise Pas("GUSTAVE ne garde plus ces changements : ils ont plus de %d jours" % JOURS)
def _ecrire(fil, p): os.makedirs(_rep(fil), mode=0o700, exist_ok=True); config.ecrire_json(_f(fil, p["id"]), p, 0o600, ensure_ascii=False)
def _creer(fil, ou, F, **plus): p = dict({"id": uuid.uuid4().hex[:10], "t": time.time(), "ou": ou, "F": F, "remis": {}}, **plus); _ecrire(fil, p); return p

def apres(f, etat, base):
    """Après la réponse : ce qui a changé se range avec elle, et la page le montre."""
    if not etat: return None
    try:
        ou, git, A = etat
        with _verrou:
            B = _photo(ou, git); F = _comparer(ou, A, B) if B else {}
            if not F: return None
            p = _creer(f.id, ou, F)
        m = next((m for m in reversed(f.d.messages[base:]) if m["role"] == "assistant"), None); X = [_compte(*x) for x in F.values()]
        c = {"id": p["id"], "n": len(F), "plus": sum(x[0] for x in X), "moins": sum(x[1] for x in X), "noms": [r.rsplit("/", 1)[-1] for r in list(F)[:3]]}
        if m is not None: m["changements"] = c
        f.dire("changements", **c); _menage(); return p
    except Exception as e: print("changements :", e); return None

# --- les différences
def _texte(b):
    if b is None: return ""
    if b"\0" in b[:8000]: return None
    try: return b.decode("utf-8")
    except UnicodeDecodeError:
        try: return b.decode("cp1252")
        except UnicodeDecodeError: return None
def _lignes(t): return t.splitlines(True)
def _ops(a, b): return [o for o in difflib.SequenceMatcher(None, a, b, autojunk=len(a) + len(b) > 8000).get_opcodes() if o[0] != "equal"]
def _compte(ea, eb):
    a, b = _texte(contenu(ea)), _texte(contenu(eb))
    if a is None or b is None: return 0, 0
    O = _ops(_lignes(a), _lignes(b)); return sum(o[4] - o[3] for o in O), sum(o[2] - o[1] for o in O)

def _entier(p, r):
    """Ce fichier ne se remet que d'un coup : nouveau, effacé, ou illisible en lignes."""
    a, b = p["F"][r]; return a is None or b is None or _texte(contenu(a)) is None or _texte(contenu(b)) is None
def _construit(p, r, remis):
    """Le contenu attendu sur le disque quand ces blocs-là ont été remis comme avant."""
    a, b = p["F"][r]
    if _entier(p, r): return contenu(a if remis else b)
    ca, cb = contenu(a), contenu(b)
    if not remis: return cb
    A, B = _lignes(_texte(ca)), _lignes(_texte(cb)); O = _ops(A, B)
    if len(remis) >= len(O): return ca
    R, j = [], 0
    for k, (_g, a1, a2, b1, b2) in enumerate(O): R += B[j:b1] + (A[a1:a2] if k in remis else B[b1:b2]); j = b2
    t = "".join(R + B[j:])
    try: cb.decode("utf-8"); return t.encode("utf-8")
    except UnicodeDecodeError: return t.encode("cp1252")
def _ici(p, r):
    x = os.path.join(p["ou"], *r.split("/")); base = os.path.realpath(p["ou"]); v = os.path.realpath(x)
    if v != base and not v.startswith(base + os.sep) or os.path.islink(x): raise Pas("Ce fichier est sorti du dossier")
    return x
def _disque(p, r):
    try: return open(_ici(p, r), "rb").read()
    except FileNotFoundError: return None

def _vue(p, r, contexte=3):
    a, b = p["F"][r]; x = {"f": r, "etat": "neuf" if a is None else "efface" if b is None else "change", "remis": p["remis"].get(r, []), "blocs": []}
    try: x["bouge"] = _disque(p, r) != _construit(p, r, x["remis"])
    except (Pas, OSError): x["bouge"] = True
    ta, tb = _texte(contenu(a)), _texte(contenu(b))
    if ta is None or tb is None: x["genre"] = "autre"; x["plus"] = x["moins"] = 0; return x
    A, B = _lignes(ta), _lignes(tb); O = _ops(A, B); net = lambda l: l.rstrip("\r\n")[:600]; x["plus"], x["moins"] = sum(o[4] - o[3] for o in O), sum(o[2] - o[1] for o in O); n = 0
    for k, (_g, a1, a2, b1, b2) in enumerate(O):
        av = O[k - 1][4] if k else 0; ap = O[k + 1][3] if k + 1 < len(O) else len(B); L = []
        for i in range(max(av, b1 - contexte), b1): L.append([" ", i + 1, net(B[i])])
        L += [["-", i + 1, net(A[i])] for i in range(a1, a2)] + [["+", i + 1, net(B[i])] for i in range(b1, b2)] + [[" ", i + 1, net(B[i])] for i in range(b2, min(ap, b2 + contexte))]
        if n + len(L) > 1500: x["coupe"] = len(O) - k; break
        n += len(L); x["blocs"].append({"k": k, "l": L})
    return x

def voir(fil, i):
    p = lire(fil, i); return {"id": i, "t": p["t"], "ou": p["ou"].replace(os.path.expanduser("~"), "~", 1), "retour": bool(p.get("retour")), "L": [_vue(p, r) for r in list(p["F"])[:200]], "autres": max(0, len(p["F"]) - 200)}

def _mettre(p, r, b):
    x = _ici(p, r)
    if b is None:
        if os.path.exists(x): os.remove(x)
    else:
        os.makedirs(os.path.dirname(x), exist_ok=True); t = x + ".gustave-neuf"
        with open(t, "wb") as f: f.write(b)
        if os.path.exists(x): shutil.copymode(x, t)
        os.replace(t, x)
    _vus.pop(x, None)

def remettre(fil, i, r, bloc=None, garder=False):
    """Ce fichier, ou ce bloc, comme avant la réponse. garder : l'inverse, on reprend la version de la réponse."""
    with _verrou:
        p = lire(fil, i)
        if r not in p["F"]: raise Pas("Ce fichier n'est pas dans ces changements")
        deja = p["remis"].get(r, []); tous = [0] if _entier(p, r) else list(range(len(_ops(*(_lignes(_texte(contenu(e))) for e in p["F"][r])))))
        if bloc is not None and bloc not in tous: raise Pas("Ce passage n'existe pas")
        if _disque(p, r) != _construit(p, r, deja): raise Pas("%s a encore changé depuis cette réponse : regarde plutôt la dernière, ou reviens à celle-ci" % r)
        v = [] if bloc is None else [x for x in deja if x != bloc]; neuf = sorted(v if garder else tous if bloc is None else v + [bloc]); _mettre(p, r, _construit(p, r, neuf)); p["remis"][r] = neuf; _ecrire(fil, p); return _vue(p, r)

# --- revenir à une réponse
def _points(d, n):
    """Les changements notés après le message n, dans l'ordre."""
    return [m["changements"]["id"] for m in d.messages[n + 1:] if isinstance(m.get("changements"), dict) and m["changements"].get("id")]
def _but(fil, I):
    """{dossier: {fichier: empreinte}} : comment étaient les fichiers juste avant le premier de ces changements."""
    R = {}
    for i in I:
        p = lire(fil, i); D = R.setdefault(p["ou"], {})
        for r, (a, _b) in p["F"].items(): D.setdefault(r, a)
    return R
def revenir(f, n, conversation=False):
    """Les fichiers tels qu'ils étaient après la réponse n (l'index du message). Se défait : l'état d'avant est noté comme un changement de plus. conversation : la suite est rangée dans une copie."""
    d = f.d
    if f.occupe: raise Pas("Attends la fin de sa réponse")
    if not 0 <= n < len(d.messages): raise Pas("Cette réponse n'est plus là")
    I = _points(d, n); faits, ids = [], []
    with _verrou:
        B = _but(f.id, I)
        for ou, D in B.items():
            p = {"ou": ou}; F = {}
            for r, e in D.items():
                b = _disque(p, r); a = _poser(b) if b is not None else None
                if a != e: F[r] = [a, e]
            for r, (_a, e) in F.items(): contenu(e)                    # tout doit être là avant de toucher au premier
            if F: ids.append(_creer(f.id, ou, F, retour=True)["id"])
            for r, (_a, e) in F.items(): _mettre(p, r, contenu(e)); faits.append(r)
    copie = ""
    if conversation and n + 1 < len(d.messages):
        copie = uuid.uuid4().hex[:12]; x = json.load(open(f.fichier, encoding="utf-8")); x["titre"] = ("Suite de « %s »" % (x.get("titre") or ""))[:80]; x.pop("claude", None); config.ecrire_json(f.ou(copie), x, 0o600, ensure_ascii=False)
        if os.path.isdir(_rep(f.id)): shutil.copytree(_rep(f.id), _rep(copie), dirs_exist_ok=True)
        d.messages[n + 1:] = []
    if I or copie: d.claude = None; f.garder()                         # Claude se souviendrait de fichiers qui n'existent plus
    return {"faits": faits, "ids": ids, "copie": copie}
def defaire(fil, ids):
    """Annule un retour."""
    n = 0
    with _verrou:
        for i in ids[:20]:
            p = lire(fil, i)
            for r in p["F"]: remettre(fil, i, r); n += 1
    return n

def oublier(fil): shutil.rmtree(_rep(fil), ignore_errors=True)
_menage_fait = [0]
def _menage():
    """Une fois par jour : ce qui a plus de JOURS jours, et les contenus que plus rien ne cite."""
    if time.time() - _menage_fait[0] < 86400: return
    _menage_fait[0] = time.time(); vieux = time.time() - JOURS * 86400; C = set()
    for d, _ds, fs in os.walk(_rep()):
        for x in fs:
            if not x.endswith(".json"): continue
            p = os.path.join(d, x)
            try:
                if os.path.getmtime(p) < vieux: os.remove(p); continue
                for a, b in json.load(open(p, encoding="utf-8"))["F"].values(): C |= {a, b}
            except (OSError, ValueError, KeyError): pass
    for d, _ds, fs in os.walk(_rep("contenus")):
        for x in fs:
            p = os.path.join(d, x)
            if x not in C and os.path.getmtime(p) < time.time() - 2 * 86400: os.remove(p); [_vus.pop(k) for k, v in list(_vus.items()) if v[2] == x]

def panneau(): return {}
def ordonner(c):
    from . import distance as D
    q, fil = c.get("faire"), str(c.get("fil") or "")
    if q == "voir": return voir(fil, str(c.get("id")))
    if q == "remettre": b = c.get("bloc"); return remettre(fil, str(c.get("id")), str(c.get("f")), b if isinstance(b, int) and not isinstance(b, bool) else None, c.get("garder") is True)
    if q == "defaire": return {"n": defaire(fil, [str(x) for x in c.get("ids") or []])}
    f = D.fil(fil) if re.fullmatch(r"[\w-]{1,60}", fil) else None
    if not f: raise Pas("Cette conversation n'existe plus")
    n = c.get("n")
    if not isinstance(n, int) or isinstance(n, bool): raise Pas("Quelle réponse ?")
    n += 1                                                            # la page compte sans les consignes
    if q == "avant": I = _points(f.d, n); F = _but(f.id, I) if I else {}; return {"fichiers": sorted({r for D_ in F.values() for r in D_})[:60], "suite": len(f.d.messages) > n + 1}
    if q == "revenir": return revenir(f, n, c.get("conversation") is True)
    raise Pas("Demande inconnue")
