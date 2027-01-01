# OS XIII — renommage en lot (logique sans interface, testée par ZZ) : modèle à balises, compteur, chercher/remplacer,
# casse, fichiers liés gardés ensemble (A001.MOV + A001.XML + A001.wav), aperçu des conflits, journal pour annuler.
# Application développée par Matthieu Lamotte.
import os, re, json, time, datetime, subprocess
from . import config

JOURNAL = ".xiii-renommage.json"
BALISES = [("{nom}", "nom d'origine"), ("{n}", "compteur"), ("{date}", "date du fichier"), ("{heure}", "heure du fichier"),
           ("{dossier}", "dossier parent"), ("{projet}", "projet XIII"), ("{ext}", "extension"),
           ("{bobine}", "bobine (carte) écrite par la caméra"), ("{tc}", "timecode de début"), ("{camera}", "modèle de caméra")]
RAPPORTS = (".mhl", ".xiii.json", ".xiii-somme.txt")
DEFAUT = {"modele": "{nom}", "debut": 1, "pas": 1, "chiffres": 3, "chercher": "", "remplacer": "", "regex": False,
          "casse": "", "espaces": False, "lies": True, "tri": "nom", "sous_dossiers": False, "extensions": ""}


def besoin_meta(r):
    """Vrai si le modèle demande une information écrite dans le fichier (il faut alors l'ouvrir)."""
    return bool(re.search(r"\{(bobine|tc|camera)\}", r.get("modele") or ""))


_meta = {}
def metadonnees(p):
    """{"bobine", "tc", "camera"} lus dans le fichier par ffprobe ; la bobine est aussi reconnue dans un nom de caméra (A001C002_…, A001_0815…)."""
    try: cle = (p, os.path.getmtime(p))
    except OSError: return {}
    if cle in _meta: return _meta[cle]
    T = {}
    try:
        d = json.loads(subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", "file:" + p], capture_output=True, text=True, timeout=20).stdout or "{}")
        for o in [d.get("format") or {}] + (d.get("streams") or []):
            for k, v in (o.get("tags") or {}).items(): T.setdefault(k.lower(), str(v).strip())
    except (OSError, ValueError, subprocess.TimeoutExpired): pass
    prend = lambda *K: next((T[k] for k in K if T.get(k)), "")
    m = re.match(r"([A-Z]{1,2}\d{3,4})(?=[_C-])", os.path.basename(p))
    tc = re.sub(r"\D", "", prend("timecode", "time_code"))
    _meta[cle] = {"bobine": prend("reel_name", "com.apple.proapps.reel", "com.arri.camera.reelname", "reel") or (m.group(1) if m else ""), "tc": tc if len(tc) == 8 else "",
                  "camera": prend("com.apple.quicktime.model", "com.arri.camera.cameramodel", "model", "product_name")}
    return _meta[cle]


def rapports(dossier, haut=3):
    """Rapports de copie qui parlent des fichiers de ce dossier : dans le dossier, ou dans l'un des dossiers au-dessus (la racine de la carte)."""
    R = []
    for _ in range(haut + 1):
        try: L = sorted(os.listdir(dossier))
        except OSError: break
        for f in L:
            if f.endswith(RAPPORTS): R.append(os.path.join(dossier, f))
            if f.endswith(".mhl") and f[:-4] + ".txt" in L: R.append(os.path.join(dossier, f[:-4] + ".txt"))
        if dossier in ("/", os.path.expanduser("~")): break
        dossier = os.path.dirname(dossier)
    return R


def suivre_rapports(racine, P):
    """Remet à jour les noms dans les rapports de copie (MHL, texte, fichier BACKUPO). Les sommes de contrôle ne changent pas : le contenu est le même.
    Renvoie le nombre de rapports modifiés."""
    ech = lambda t: t.replace("&", "&amp;").replace("<", "&lt;"); fait = 0
    for f in rapports(racine):
        d = os.path.dirname(f); N = {os.path.relpath(a, d): os.path.relpath(n, d) for a, n in P}
        try: t = open(f, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError): continue
        if f.endswith(".mhl"):          # MHL 1 : <file>chemin</file> ; ASC MHL 2 : <path …>chemin</path>
            X = {ech(a): ech(n) for a, n in N.items()}
            neuf = re.sub(r"(<(?:file|path)\b[^>]*>)([^<]*)(</(?:file|path)>)", lambda m: m.group(1) + X.get(m.group(2), m.group(2)) + m.group(3), t)
        elif f.endswith(".txt"):         # le chemin est la dernière colonne
            neuf = "\n".join("\t".join(c[:-1] + [N.get(c[-1], c[-1])]) if len(c := l.split("\t")) > 2 else l for l in t.split("\n"))
        else:
            try: o = json.loads(t)
            except ValueError: continue
            S_ = {os.path.splitext(os.path.basename(a))[0]: os.path.splitext(os.path.basename(n))[0] for a, n in N.items()}
            def suit(x, liste=False):
                if isinstance(x, dict): return {k: suit(v) for k, v in x.items()}
                if isinstance(x, list): return [suit(v, True) for v in x]
                return (N.get(x) or (S_.get(x) if liste else None) or x) if isinstance(x, str) else x
            o2 = suit(o); neuf = t if o2 == o else json.dumps(o2, ensure_ascii=False, indent=1)
        if neuf != t:
            tmp = f + ".tmp"; open(tmp, "w", encoding="utf-8").write(neuf); os.replace(tmp, f); fait += 1
    return fait


def cache(p):
    """Fichier caché ou de système, sous Windows (ailleurs, un point devant le nom suffit)."""
    if os.name != "nt": return False
    try: return bool(os.stat(p).st_file_attributes & 6)
    except OSError: return False


def lister(racine, r):
    """Fichiers visibles du dossier (et des sous-dossiers si demandé), filtrés par extensions « mov, mp4, wav »."""
    ext = {"." + e.strip().lower().lstrip(".") for e in (r.get("extensions") or "").replace(";", ",").split(",") if e.strip()}
    L = []
    for d, ds, fs in os.walk(racine):
        ds[:] = sorted(x for x in ds if not x.startswith(".")) if r.get("sous_dossiers") else []
        for f in fs:
            if f.startswith(".") or f.endswith(".csv") and f.startswith("renommage-") or cache(os.path.join(d, f)): continue
            if f.endswith(RAPPORTS) or f.endswith(".txt") and f[:-4] + ".mhl" in fs: continue          # les rapports de copie gardent leur nom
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
        manque = ""
        if besoin_meta(r):               # le premier fichier du groupe qui sait répondre (le .MOV, pas son .XML)
            M = [metadonnees(p) for p in groupes[cle]]
            for k_, nom_ in (("bobine", "bobine"), ("tc", "timecode"), ("camera", "caméra")):
                valeurs[k_] = next((x[k_] for x in M if x.get(k_)), "")
                if not valeurs[k_] and "{%s}" % k_ in r["modele"]: manque = "pas de %s dans ce fichier" % nom_
        nom = re.sub(r"\{(\w+)\}", lambda m: valeurs.get(m.group(1), m.group(0)), r["modele"] or "{nom}")
        if r["chercher"]:
            nom = motif.sub(r["remplacer"], nom) if motif else (nom if r["regex"] else nom.replace(r["chercher"], r["remplacer"]))
        nom = {"maj": nom.upper(), "min": nom.lower(), "titre": nom.title()}.get(r["casse"], nom)
        if r["espaces"]: nom = re.sub(r"\s+", "_", nom)
        nom = _nettoyer(nom)
        for p in groupes[cle]:
            res.append([p, os.path.join(os.path.dirname(p), nom + os.path.splitext(p)[1]), manque])
    # conflits : deux fichiers vers le même nom, ou un nom déjà pris par un fichier qui ne bouge pas
    sources = {a for a, _n, _p in res}; compte = {}
    for _a, nv, _p in res: compte[nv] = compte.get(nv, 0) + 1
    for x in res:
        a, nv = x[0], x[1]
        if x[2]: x[1] = a; continue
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
    suivre_rapports(racine, P)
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
    suivre_rapports(racine, P)
    if L: config.ecrire_json(j, L, ensure_ascii=False, indent=1)
    else: os.remove(j)
    return len(P)


def peut_annuler(racine):
    try: return bool(json.load(open(os.path.join(racine, JOURNAL))))
    except Exception: return False
