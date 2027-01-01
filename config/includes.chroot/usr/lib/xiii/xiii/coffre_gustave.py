# OS XIII — la sauvegarde de GUSTAVE (ID7) : conversations, mémoire, espaces, compétences, déroulés et réglages dans un seul fichier, fermé par un mot de passe, à remettre sur un autre PC.
#   faire(mot)               écrit Documents/GUSTAVE/Sauvegardes/GUSTAVE 2027-01-01.gustave-sauvegarde
#   remettre(fichier, mot)   réunit : rien de ce qui est déjà sur ce PC n'est perdu, et l'état d'avant est gardé à côté
# Jamais dedans : comptes, clés, jetons, appareils reliés, voix, modèles. Mot de passe étiré par scrypt, contenu scellé en AES-256-GCM (sceau.py) : sans lui, personne ne l'ouvre, GUSTAVE non plus.
# Application développée par Matthieu Lamotte.
import hashlib, io, json, os, re, secrets, shutil, time, zipfile
from . import config, gustave as G, sceau

TETE = b"GUSTAVE-SAUVEGARDE-1\n"; EXT = ".gustave-sauvegarde"; MAXI = 1 << 30; GROS = 5 << 20; POUR = b"sauvegarde de GUSTAVE"
LISTES = ("programmes.json", "deroules.json", "lecons.json"); DICOS = ("espaces-travail.json", "rangement.json", "mesures.json", "mon-style.json", "competences.json"); SUITES = ("epingles.json", "archivees.json")
SECRET = re.compile(r"cle|jeton|token|secret|passe|password|code|compte|bearer|adresse_ia|moteur_ia", re.I); ICI = ("palier", "dossiers", "racines", "relance", "raccourci", "puissance", "renfort_ia", "interdits", "mises", "banc", "appareil", "oreille")          # propres à ce PC
NOM = re.compile(r"(?:conversations/[\w-]{1,60}\.json|memoire\.md|espaces-travail/[0-9a-f]{8}/memoire\.md|projets/[\w-]{1,60}\.json|competences/[^\x00-\x1f:*?\"<>|\\]{1,300}|reglages\.json|%s)" % "|".join(re.escape(x) for x in LISTES + DICOS + SUITES))
class Pas(ValueError):
    """Impossible, avec la raison."""
def dossier():
    from gi.repository import GLib
    return os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.expanduser("~/Documents"), "GUSTAVE", "Sauvegardes")
def _reglages():
    def net(x): return {k: net(v) for k, v in x.items() if not SECRET.search(k)} if isinstance(x, dict) else [net(y) for y in x] if isinstance(x, list) else x
    return {k: v for k, v in net(G.reglage()).items() if not any(k.startswith(i) for i in ICI)}
def _contenu():
    """[(nom dans la sauvegarde, chemin)]"""
    from . import cerveau as C, competences as K
    R = [("conversations/" + f, os.path.join(C.HISTO, f)) for f in (sorted(os.listdir(C.HISTO)) if os.path.isdir(C.HISTO) else []) if f.endswith(".json")]
    for n in ("memoire.md", *LISTES, *DICOS, *SUITES): R.append((n, os.path.join(G.DOSSIER, n)))
    for d in ("espaces-travail", "projets"):
        for a, _ds, fs in os.walk(os.path.join(G.DOSSIER, d)): R += [(os.path.relpath(os.path.join(a, f), G.DOSSIER).replace(os.sep, "/"), os.path.join(a, f)) for f in sorted(fs)]
    c = K.dossier(False)
    for a, ds, fs in os.walk(c) if os.path.isdir(c) else []: ds[:] = [x for x in ds if not x.startswith(".") and x not in ("node_modules", "__pycache__")]; R += [("competences/" + os.path.relpath(os.path.join(a, f), c).replace(os.sep, "/"), os.path.join(a, f)) for f in sorted(fs)]
    return [(n, p) for n, p in R if NOM.fullmatch(n) and ".." not in n.split("/") and os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) <= (GROS if n.startswith("competences/") else 1 << 28)]
def _cle(mot, sel): return hashlib.scrypt(mot.encode(), salt=sel, n=1 << 15, r=8, p=1, maxmem=80 << 20, dklen=32)
def faire(mot, ou=""):
    if len(mot or "") < 8: raise Pas("Choisis un mot de passe d'au moins huit caractères")
    b = io.BytesIO(); n = 0
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, p in _contenu():
            i = zipfile.ZipInfo(nom, time.localtime(max(315619200, os.path.getmtime(p)))[:6]); i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, open(p, "rb").read()); n += nom.startswith("conversations/")
        z.writestr("reglages.json", json.dumps(_reglages(), ensure_ascii=False))
    x = b.getvalue()
    if len(x) > MAXI: raise Pas("Cette sauvegarde dépasse 1 Go")
    sel, iv = secrets.token_bytes(16), secrets.token_bytes(12); d = ou or dossier(); os.makedirs(d, exist_ok=True); f = os.path.join(d, "GUSTAVE " + time.strftime("%Y-%m-%d") + EXT); k = 2
    while os.path.exists(f): f = os.path.join(d, "GUSTAVE %s (%d)%s" % (time.strftime("%Y-%m-%d"), k, EXT)); k += 1
    s = sceau._aes(_cle(mot, sel), iv, x, POUR, True)
    with open(f + ".neuf", "wb") as o: o.write(TETE + sel + iv + s)
    os.replace(f + ".neuf", f); ouvrir(f, mot); return {"fichier": f, "conversations": n, "octets": os.path.getsize(f)}          # relue aussitôt : une sauvegarde qui ne s'ouvre pas n'en est pas une
def ouvrir(f, mot):
    try:
        if os.path.getsize(f) > MAXI + 4096: raise Pas("Ce fichier est trop gros pour être une sauvegarde de GUSTAVE")
        b = open(f, "rb").read()
    except OSError as e: raise Pas("Je ne peux pas lire ce fichier") from e
    if not b.startswith(TETE) or len(b) < len(TETE) + 44: raise Pas("Ce n'est pas une sauvegarde de GUSTAVE")
    b = b[len(TETE):]
    try: z = zipfile.ZipFile(io.BytesIO(sceau._aes(_cle(mot or "", b[:16]), b[16:28], b[28:-16], POUR, False, b[-16:])))
    except (ValueError, zipfile.BadZipFile) as e: raise Pas("Mot de passe incorrect, ou fichier abîmé") from e
    L = z.infolist()
    if sum(i.file_size for i in L) > 2 * MAXI or any(not NOM.fullmatch(i.filename) or ".." in i.filename.split("/") for i in L): raise Pas("Cette sauvegarde contient autre chose que les affaires de GUSTAVE : je ne l'ouvre pas")
    return z
def _json(p, sinon):
    try: x = json.load(open(p, encoding="utf-8")); return x if isinstance(x, type(sinon)) else sinon
    except (OSError, ValueError): return sinon
def _profond(vieux, neuf):
    """Les deux réunis. En cas de désaccord, ce PC a raison."""
    return {**vieux, **{k: _profond(vieux[k], v) if isinstance(v, dict) and isinstance(vieux.get(k), dict) else v for k, v in neuf.items()}}
def remettre(f, mot):
    from . import cerveau as C, competences as K, souvenirs as SV
    z = ouvrir(f, mot); avant = os.path.join(G.DOSSIER, "avant-remise", time.strftime("%Y%m%d-%H%M%S")); R = {"conversations": 0, "souvenirs": 0, "competences": 0}; comps = K.dossier(False)
    for n, p in _contenu():
        if not n.startswith("conversations/"): q = os.path.join(avant, *n.split("/")); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy2(p, q)
    if os.path.exists(G.REGLAGE): os.makedirs(avant, exist_ok=True); shutil.copy2(G.REGLAGE, os.path.join(avant, "reglages.json"))
    for i in z.infolist():
        n = i.filename; b = z.read(i); t = time.mktime((*i.date_time, 0, 0, -1))
        if n == "reglages.json":
            x = json.loads(b); x = {k: v for k, v in x.items() if not SECRET.search(k) and not any(k.startswith(y) for y in ICI)} if isinstance(x, dict) else {}; G.regler(**x)
        elif n.startswith("conversations/"):
            p = os.path.join(C.HISTO, n.split("/")[1])
            if os.path.exists(p) and os.path.getmtime(p) >= t - 2: continue
            if os.path.exists(p): q = os.path.join(avant, *n.split("/")); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy2(p, q)
            x = json.loads(b); d = x.get("dossier"); d and not os.path.isdir(d) and x.pop("dossier"); os.makedirs(C.HISTO, exist_ok=True); config.ecrire_json(p, x, 0o600, ensure_ascii=False); os.utime(p, (t, t)); R["conversations"] += 1
        elif n.endswith("memoire.md"):
            p = os.path.join(G.DOSSIER, *n.split("/")); os.makedirs(avant, exist_ok=True); q = os.path.join(avant, "remise.md"); open(q, "wb").write(b); ici = SV.lire(p); C_ = {(r, c) for r, c, _v in ici if c}; neuf = [x for x in SV.lire(q) if x not in ici and (not x[1] or (x[0], x[1]) not in C_)]; os.remove(q)
            if neuf: SV.ecrire((ici + neuf)[-SV.MAXI:], p); R["souvenirs"] += len(neuf)
        elif n.startswith("competences/"):
            p = os.path.join(comps, *n.split("/")[1:])
            if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b); R["competences"] += p.endswith("SKILL.md")
        else:
            p = os.path.join(G.DOSSIER, *n.split("/")); x = json.loads(b); os.makedirs(os.path.dirname(p), exist_ok=True)
            if n in LISTES and isinstance(x, list):
                ici = _json(p, []); la = {y.get("id") for y in ici if isinstance(y, dict)}; neuf = [y for y in x if isinstance(y, dict) and y.get("id") not in la]
                if n == "deroules.json": neuf = [dict(y, cours=None, dossier=y.get("dossier") if y.get("dossier") and os.path.isdir(y["dossier"]) else "", on=False) for y in neuf]          # rien ne part tout seul sur un autre PC sans que la personne l'allume
                if n == "programmes.json": neuf = [dict(y, on=False) for y in neuf]
                x = ici + neuf
            elif n in SUITES and isinstance(x, list): ici = _json(p, []); x = ici + [y for y in x if y not in ici]
            elif isinstance(x, dict): x = _profond(x, _json(p, {}))
            config.ecrire_json(p, x, 0o600, ensure_ascii=False)
    from . import distance as D, mesures
    mesures._d.clear()
    with D._verrou: [D._fils.pop(k) for k in [k for k, v in D._fils.items() if not v.occupe]]
    return R
def trouver():
    """Les sauvegardes posées aux endroits habituels : son dossier, Téléchargements, le bureau, une clé USB."""
    from . import emplacements as E
    from gi.repository import GLib
    U = GLib.UserDirectory; L = [dossier()] + [GLib.get_user_special_dir(x) or "" for x in (U.DIRECTORY_DOWNLOAD, U.DIRECTORY_DESKTOP, U.DIRECTORY_DOCUMENTS)] + [p for p, _n, a in E._montes() if a]; R = []
    for d in dict.fromkeys(L):
        try: R += [os.path.join(d, x) for x in os.listdir(d) if x.endswith(EXT)] if d else []
        except OSError: pass
    return [{"fichier": f, "nom": os.path.basename(f)[:-len(EXT)], "ou": os.path.dirname(f).replace(os.path.expanduser("~"), "~", 1), "t": os.path.getmtime(f), "octets": os.path.getsize(f)} for f in sorted(R, key=lambda f: -os.path.getmtime(f))[:30]]
def panneau(): return {"L": trouver(), "ou": dossier().replace(os.path.expanduser("~"), "~", 1)}
def resume():
    L = trouver(); return "La dernière : %s." % time.strftime("%d/%m/%Y", time.localtime(L[0]["t"])) if L else "Aucune pour l'instant."
def ordonner(c):
    q = c.get("faire")
    if q == "faire": x = faire(str(c.get("mot") or "")); return dict(panneau(), fait=x)
    if q == "remettre":
        f = str(c.get("fichier") or "")
        if f not in [x["fichier"] for x in trouver()]: raise Pas("Cette sauvegarde n'est plus là")
        return dict(panneau(), remis=remettre(f, str(c.get("mot") or "")))
    if q == "montrer":
        from . import outils_gustave as O
        os.makedirs(dossier(), exist_ok=True); O.o_ouvrir(dossier()); return panneau()
    raise Pas("Demande inconnue")
