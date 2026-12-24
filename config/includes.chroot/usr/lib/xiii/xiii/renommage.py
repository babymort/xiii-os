# OS XIII — renommage en lot (logique sans interface, testée par ZZ) : modèle à balises, compteur, chercher/remplacer,
# casse, fichiers liés gardés ensemble (A001.MOV + A001.XML + A001.wav), aperçu des conflits, journal pour annuler.
# Application développée par Matthieu Lamotte.
import os, re, json, time, datetime
from . import config

JOURNAL = ".xiii-renommage.json"
BALISES = [("{nom}", "nom d'origine"), ("{n}", "compteur"), ("{date}", "date du fichier"), ("{heure}", "heure du fichier"),
           ("{dossier}", "dossier parent"), ("{projet}", "projet XIII"), ("{ext}", "extension")]
DEFAUT = {"modele": "{nom}", "debut": 1, "pas": 1, "chiffres": 3, "chercher": "", "remplacer": "", "regex": False,
          "casse": "", "espaces": False, "lies": True, "tri": "nom", "sous_dossiers": False, "extensions": ""}


def lister(racine, r):
    """Fichiers visibles du dossier (et des sous-dossiers si demandé), filtrés par extensions « mov, mp4, wav »."""
    ext = {"." + e.strip().lower().lstrip(".") for e in (r.get("extensions") or "").replace(";", ",").split(",") if e.strip()}
    L = []
    for d, ds, fs in os.walk(racine):
        ds[:] = sorted(x for x in ds if not x.startswith(".")) if r.get("sous_dossiers") else []
        for f in fs:
            if f.startswith(".") or f.endswith(".csv") and f.startswith("renommage-"): continue
            if ext and os.path.splitext(f)[1].lower() not in ext: continue
            L.append(os.path.join(d, f))
    if r.get("tri") == "date": L.sort(key=lambda p: (os.path.getmtime(p), p))
    else: L.sort(key=lambda p: (os.path.dirname(p), os.path.basename(p).lower()))
    return L


def _nettoyer(t):
    return re.sub(r'[/\\:*?"<>|\x00-\x1f]', "-", t).strip().strip(".") or "sans-nom"


def plan(fichiers, r, projet=""):
    """[(ancien, nouveau, probleme)] ; probleme = "" si tout va bien."""
    r = dict(DEFAUT, **r)
    groupes, ordre = {}, []
    for p in fichiers:
        cle = (os.path.dirname(p), os.path.splitext(os.path.basename(p))[0]) if r["lies"] else (p,)
        if cle not in groupes: groupes[cle] = []; ordre.append(cle)
        groupes[cle].append(p)
    res = []
    try: motif = re.compile(r["chercher"]) if r["regex"] and r["chercher"] else None
    except re.error: motif = None
    for k, cle in enumerate(ordre):
        p0 = groupes[cle][0]; stem, ext = os.path.splitext(os.path.basename(p0))
        t = time.localtime(os.path.getmtime(p0))
        n = str(int(r["debut"]) + k * int(r["pas"])).zfill(int(r["chiffres"]))
        valeurs = {"nom": stem, "n": n, "date": time.strftime("%Y%m%d", t), "heure": time.strftime("%H%M%S", t),
                   "dossier": os.path.basename(os.path.dirname(p0)), "projet": projet or "", "ext": ext.lstrip(".").lower()}
        nom = re.sub(r"\{(\w+)\}", lambda m: valeurs.get(m.group(1), m.group(0)), r["modele"] or "{nom}")
        if r["chercher"]:
            nom = motif.sub(r["remplacer"], nom) if motif else (nom if r["regex"] else nom.replace(r["chercher"], r["remplacer"]))
        nom = {"maj": nom.upper(), "min": nom.lower(), "titre": nom.title()}.get(r["casse"], nom)
        if r["espaces"]: nom = re.sub(r"\s+", "_", nom)
        nom = _nettoyer(nom)
        for p in groupes[cle]:
            res.append([p, os.path.join(os.path.dirname(p), nom + os.path.splitext(p)[1]), ""])
    # conflits : deux fichiers vers le même nom, ou un nom déjà pris par un fichier qui ne bouge pas
    sources = {a for a, _n, _p in res}; compte = {}
    for _a, nv, _p in res: compte[nv] = compte.get(nv, 0) + 1
    for x in res:
        a, nv = x[0], x[1]
        if compte[nv] > 1 and a != nv: x[2] = "même nom qu'un autre fichier"
        if nv != a and os.path.exists(nv) and nv not in sources and os.path.normcase(nv) != os.path.normcase(a): x[2] = "un fichier porte déjà ce nom"
    return res


def appliquer(racine, P):
    """Renomme (en deux temps pour les échanges de noms), écrit le journal d'annulation et un tableau CSV de correspondance."""
    P = [(a, n) for a, n, pb in P if not pb and a != n]
    if not P: return 0, None
    tmp = []
    for i, (a, n) in enumerate(P):
        t = os.path.join(os.path.dirname(a), ".xiii-ren-%d-%d" % (os.getpid(), i)); os.rename(a, t); tmp.append((t, n))
    for t, n in tmp: os.rename(t, n)
    j = os.path.join(racine, JOURNAL)
    try: anciens = json.load(open(j))
    except Exception: anciens = []
    config.ecrire_json(j, anciens + [{"date": datetime.datetime.now().isoformat(timespec="seconds"), "paires": P}], ensure_ascii=False, indent=1)
    csv = os.path.join(racine, "renommage-%s.csv" % datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    with open(csv, "w", encoding="utf-8") as f:
        f.write("ancien;nouveau\n")
        for a, n in P: f.write("%s;%s\n" % (os.path.relpath(a, racine), os.path.relpath(n, racine)))
    return len(P), csv


def annuler(racine):
    """Défait le dernier renommage du dossier ; renvoie le nombre de fichiers remis."""
    j = os.path.join(racine, JOURNAL)
    try: L = json.load(open(j))
    except Exception: return 0
    if not L: return 0
    P = [(n, a) for a, n in L.pop()["paires"] if os.path.exists(n)]
    tmp = []
    for i, (n, a) in enumerate(P):
        t = os.path.join(os.path.dirname(n), ".xiii-ren-%d-%d" % (os.getpid(), i)); os.rename(n, t); tmp.append((t, a))
    for t, a in tmp: os.rename(t, a)
    if L: config.ecrire_json(j, L, ensure_ascii=False, indent=1)
    else: os.remove(j)
    return len(P)


def peut_annuler(racine):
    try: return bool(json.load(open(os.path.join(racine, JOURNAL))))
    except Exception: return False
