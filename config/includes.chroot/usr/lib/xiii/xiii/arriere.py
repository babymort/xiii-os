# OS XIII — revenir en arrière (GA10) : « remets GUSTAVE comme hier » annule un modèle ou une compétence, sans toucher au reste.
#   Le service compare l'état de GUSTAVE toutes les vingt secondes. Dès qu'il a changé, l'état d'avant devient un point de retour : aucun changement n'y échappe, même un fichier déposé à la main.
#   points()            du plus récent au plus ancien : {id, t, dit}     avant(jour) : l'état à une date
#   revenir(id, quoi)   quoi : « tout », « moteurs » ou « competences ». L'état quitté devient lui aussi un point : on peut toujours changer d'avis
# Suivi : modèles choisis, modèles ajoutés, compétences et leurs réglages. Pas suivi : conversations, mémoire, accès à distance, clés et comptes.
# Les gros fichiers de modèles ne sont pas copiés : un modèle effacé se retélécharge. Dossier : ~/.local/share/xiii/gustave/retours.
# Application développée par Matthieu Lamotte.
import datetime, fcntl, hashlib, json, os, re, sys, threading, time
from . import competences as K, config, gustave as G, modeles as MO
from .francais import plat

GARDES, MAXI, CLES = 40, 2_000_000, ("palier", "images", "videos", "melange", "cerveau")
_vus = {}
def _d(*x): return os.path.join(G.DOSSIER, "retours", *x)
def _json(f, sinon):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return sinon
def _ecrire(f, d): os.makedirs(os.path.dirname(f), exist_ok=True); config.ecrire_json(f, d, 0o600, ensure_ascii=False)
class _Seul:
    """Une seule main à la fois, d'un programme à l'autre."""
    def __init__(self, nom=".verrou"): self.nom = nom
    def __enter__(self): os.makedirs(_d(), exist_ok=True); self.f = open(_d(self.nom), "a"); fcntl.flock(self.f, fcntl.LOCK_EX)
    def __exit__(self, *_a): self.f.close()

def _fichiers():
    """{chemin: empreinte} des compétences de la personne ; le contenu est rangé une seule fois, sous son empreinte."""
    b = K.dossier(False); R = {}
    for c, ds, fs in os.walk(b):
        ds[:] = sorted(x for x in ds if not x.startswith(".") and x not in ("node_modules", "__pycache__"))
        for f in sorted(fs):
            p = os.path.join(c, f)
            try: s = os.stat(p)
            except OSError: continue
            if f.startswith(".") and f != ".origine.json" or f.endswith((".tmp", ".part", ".zip", ".skill")) or s.st_size > MAXI or len(R) > 4000: continue
            k = (p, s.st_mtime_ns, s.st_size); h = _vus.get(k)
            if not h or not os.path.exists(_d("objets", h)):
                try: o = open(p, "rb").read()
                except OSError: continue
                h = _vus[k] = hashlib.sha256(o).hexdigest()
                if not os.path.exists(_d("objets", h)):
                    os.makedirs(_d("objets"), exist_ok=True); t = _d("objets", h + ".tmp")
                    with open(t, "wb") as x: x.write(o)
                    os.replace(t, _d("objets", h))
            R[os.path.relpath(p, b).replace(os.sep, "/")] = h
    return R
def photo(): r = G.reglage(); return {"reglages": {k: r[k] for k in CLES if k in r}, "modeles": MO.lire(MO.PERSO), "etats": K._etat(), "fichiers": _fichiers()}

def _titre(h, f):
    """Le nom d'une compétence d'après son contenu rangé."""
    try: C, t = K.entete(open(_d("objets", h), encoding="utf-8", errors="replace").read()); m = re.search(r"^#\s+(.+)$", t, re.M); return (m.group(1).strip() if m else C.get("name") or f)[:50]
    except OSError: return f
def dire(a, b):
    """Ce qui distingue deux états, en quelques mots."""
    from . import moteurs as M
    R = []; x, y = a["reglages"], b["reglages"]; nom = lambda v: M.nommer(v or "")
    if x.get("palier", "auto") != y.get("palier", "auto"): R.append("%s : %s" % (M.METIERS["discuter"][0], nom(y.get("palier", "auto"))))
    R += ["%s : %s" % (M.METIERS[m][0], nom(y.get(r, "auto"))) for m, r in M.REGLAGES.items() if x.get(r, "auto") != y.get(r, "auto")]
    if x.get("cerveau", "local") != y.get("cerveau", "local"): R.append("Chat : %s" % ("modèle de ce PC" if y.get("cerveau", "local") == "local" else y["cerveau"].capitalize()))
    p, q = x.get("melange") or {}, y.get("melange") or {}; R += ["%s : %s" % (M.METIERS[k][0], nom(q.get(k))) for k in M.METIERS if (p.get(k) or "") != (q.get(k) or "")]
    p, q = a["fichiers"], b["fichiers"]; fiche = lambda f: f.lower().endswith(".md") and (f.lower().endswith("skill.md") or "/" not in f); dos = lambda f: f.split("/")[0]; n = {dos(f) for f in q if fiche(f) and f not in p}; m = {dos(f) for f in p if fiche(f) and f not in q}
    R += ["Compétence ajoutée : %s" % _titre(q[f], f) for f in q if fiche(f) and f not in p] + ["Compétence retirée : %s" % _titre(p[f], f) for f in p if fiche(f) and f not in q] + ["Compétence modifiée : %s" % (d.removesuffix(".md")) for d in sorted({dos(f) for f in {*p, *q} if p.get(f) != q.get(f)} - n - m) if not d.endswith(".txt")]
    e, f = a["etats"], b["etats"]
    for k, t in (("eteintes", "Compétence éteinte"), ("allumees", "Compétence allumée"), ("toujours", "Compétence toujours active")):
        R += ["%s : %s" % (t, i) for i in sorted(set(f.get(k, [])) - set(e.get(k, [])))]
    if not R and e != f: R.append("Réglages des compétences")
    if not R and a["modeles"] != b["modeles"]: R.append("Liste des modèles ajoutés")
    return R

def _points(): return sorted(x[:-5] for x in (os.listdir(_d("points")) if os.path.isdir(_d("points")) else []) if re.fullmatch(r"\d{13}\.json", x))
def points(): return [{"id": i, "t": int(i) / 1000, "dit": _json(_d("points", i + ".json"), {}).get("dit", [])} for i in reversed(_points())]
def relever(dit=None):
    """Compare avec le dernier état connu ; s'il a changé, celui d'avant devient un point de retour. Rend ce qui a changé."""
    with _Seul():
        p = photo(); a = _json(_d("dernier.json"), None)
        if a == p: return []
        if a:
            R = [dit] if dit else dire(a, p)
            if R:
                i = str(int(time.time() * 1000))
                while os.path.exists(_d("points", i + ".json")): i = str(int(i) + 1)
                _ecrire(_d("points", i + ".json"), dict(a, dit=R[:12]))
        _ecrire(_d("dernier.json"), p); _trier(); return R if a else []
def _trier():
    """Garde les quarante derniers points, et le premier de chaque jour pendant un mois."""
    P = _points(); garde = set(P[-GARDES:]); jours = {}
    for i in P: jours.setdefault(time.strftime("%Y-%m-%d", time.localtime(int(i) / 1000)), i)
    garde |= {i for i in jours.values() if time.time() - int(i) / 1000 < 31 * 86400}
    if garde == set(P): return
    [os.remove(_d("points", i + ".json")) for i in P if i not in garde]; H = {h for x in [_json(_d("dernier.json"), {})] + [_json(_d("points", i + ".json"), {}) for i in garde] for h in x.get("fichiers", {}).values()}
    [os.remove(_d("objets", h)) for h in os.listdir(_d("objets")) if h not in H] if os.path.isdir(_d("objets")) else None

def avant(jour):
    """L'état tel qu'il était à la fin de ce jour : le premier point pris ensuite. None si rien n'a changé depuis."""
    t = datetime.datetime.combine(jour + datetime.timedelta(days=1), datetime.time()).timestamp(); return next((i for i in _points() if int(i) / 1000 >= t), None)
def apercu(i, quoi="tout"):
    """Ce que le retour changera, avant de le faire."""
    p = _json(_d("points", str(i) + ".json"), None) if re.fullmatch(r"\d{13}", str(i)) else None
    if not p: raise ValueError("Ce point de retour n'existe plus")
    a = photo(); return dire(a, dict(a, **{k: p[k] for k in _parts(quoi)}))
def _parts(quoi):
    if quoi not in ("tout", "moteurs", "competences"): raise ValueError("Demande inconnue")
    return (() if quoi == "competences" else ("reglages", "modeles")) + (() if quoi == "moteurs" else ("etats", "fichiers"))
def revenir(i, quoi="tout"):
    """Remet l'état de ce point. Rend ce qui a changé."""
    R = apercu(i, quoi); relever(); p = _json(_d("points", str(i) + ".json"), None)
    if not p: raise ValueError("Ce point de retour n'existe plus")
    if not R: return []
    if "reglages" in _parts(quoi):
        r = G.reglage(); [r.pop(k, None) for k in CLES]; r.update({k: v for k, v in p["reglages"].items() if k in CLES}); config.ecrire_json(G.REGLAGE, r, 0o600); config.ecrire_json(MO.PERSO, p["modeles"], 0o600, ensure_ascii=False)
    if "fichiers" in _parts(quoi):
        b = K.dossier(); a = _fichiers(); racine = os.path.realpath(b) + os.sep
        for f, h in p["fichiers"].items():
            d = os.path.join(b, *f.split("/")); o = _d("objets", h)
            if a.get(f) == h or not os.path.exists(o) or not os.path.realpath(d).startswith(racine): continue
            os.makedirs(os.path.dirname(d), exist_ok=True)
            with open(d + ".tmp", "wb") as s: s.write(open(o, "rb").read())
            os.replace(d + ".tmp", d)
        for f in a:
            if f not in p["fichiers"]:                               # son contenu est rangé : le point pris juste avant sait le rendre
                d = os.path.join(b, *f.split("/")); os.remove(d); d = os.path.dirname(d)
                while os.path.realpath(d) + os.sep != racine and not os.listdir(d): os.rmdir(d); d = os.path.dirname(d)
        config.ecrire_json(K._f(), p["etats"], 0o600, ensure_ascii=False); K._cache.clear()
    relever("Retour en arrière : " + ", ".join(R)[:200]); return R

JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
def quand(p):
    """« hier », « avant-hier », « lundi », « il y a 3 jours », « la semaine dernière » → le jour, ou None."""
    a = datetime.date.today(); m = re.search(r"\bil y a (\d{1,2}|un|une|deux|trois|quatre|cinq) (jour|semaine)s?\b", p); N = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5}
    if m: return a - datetime.timedelta(days=(N.get(m.group(1)) or int(m.group(1))) * (7 if m.group(2) == "semaine" else 1))
    if re.search(r"\bavant[- ]hier\b", p): return a - datetime.timedelta(days=2)
    if re.search(r"\bhier\b", p): return a - datetime.timedelta(days=1)
    if re.search(r"\bsemaine (?:derniere|passee)\b", p): return a - datetime.timedelta(days=7)
    j = next((i for i, x in enumerate(JOURS) if re.search(r"\b%s\b" % x, p)), None); return a - datetime.timedelta(days=(a.weekday() - j - 1) % 7 + 1) if j is not None else None
DEMANDE = re.compile(r"\b(?:re(?:mets|met|mettre|viens|venir|tour\w*)|restaure\w*|annule\w*)\b.{0,40}\b(?:gustave|tes? (?:reglages?|modeles?|competences?|skills?)|(?:dernier )?changement de (?:modele|competence|skill|moteur)|comme (?:tu etais|avant|hier))\b|\bredeviens? comme\b")
def choisir(p):
    """(point, quoi) pour une phrase sans accents. point : None si rien n'a changé depuis."""
    quoi = "competences" if re.search(r"\b(?:competence|skill)s?\b", p) else "moteurs" if re.search(r"\b(?:modele|moteur|melange)s?\b", p) else "tout"; j = quand(p); L = [avant(j)] if j else [x["id"] for x in points()]
    return next((i for i in L if i and apercu(i, quoi)), None), quoi
def o_revenir(quand):
    """quand : « hier », « lundi », « dernier changement de modèle », ou l'identifiant d'un point."""
    try:
        i, quoi = (quand, "tout") if re.fullmatch(r"\d{13}", str(quand)) else choisir(plat(quand))
        if not i: return "Rien n'a changé depuis."
        R = revenir(i, quoi)
    except (ValueError, OSError) as e: return "Erreur : %s" % e
    return "Retour fait. %s." % ". ".join(R) if R else "Rien à changer."
def resume(quand):
    try:
        point, quoi = (quand, "tout") if re.fullmatch(r"\d{13}", str(quand)) else choisir(plat(quand))
        return "Remettre GUSTAVE comme avant le %s\n%s" % (time.strftime("%d/%m à %H:%M", time.localtime(int(point) / 1000)), "\n".join(apercu(point, quoi)))
    except (ValueError, OSError, TypeError): return "Revenir en arrière"

def veiller():
    def boucle():
        while True:
            try: relever()
            except Exception as e: print("retour :", e, file=sys.stderr)
            time.sleep(20)
    threading.Thread(target=boucle, daemon=True).start()
