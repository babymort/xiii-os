# OS XIII — la boutique d'outils : une soixantaine de logiciels libres de GitHub que GUSTAVE recommande, installés d'un geste. Une fois là, il s'en sert quand la demande s'y prête.
#   panneau() / ordonner({faire})   chercher, installer, rafraîchir        pour(texte)   ce qu'on dit au modèle des outils présents
# La liste (share/xiii/competences/outils.json) est vérifiée à la source par gustave/outils/outils_choisis.py (Suite XIII). GUSTAVE ne télécharge rien lui-même : winget sous Windows, Flathub ou Debian sous Linux, Homebrew sur Mac.
# Ce sont eux qui vérifient l'empreinte. Application développée par Matthieu Lamotte.
import functools, json, os, re, shutil, subprocess, sys, threading, time
from . import competences as K
from .francais import plat

WIN, MAC = sys.platform == "win32", sys.platform == "darwin"; _un = threading.Lock(); _T = {"id": "", "file": [], "rates": {}}; _la = {"L": None, "t": 0, "encours": False}
# quand parler au modèle d'une commande installée
MOTS = {"ffmpeg": r"video|film|rush|mp4|mov\b|prores|proxy|sous-?titr|audio|mp3|wav|convert|encod", "auto-editor": r"silence|blancs?\b|entretien|interview", "magick": r"image|photo|jpe?g|png|webp|miniature|redimension", "exiftool": r"photo|rush|prise de vue|metadonn|exif|renomm", "7z": r"archive|zip|7z|rar\b|compress|decompress",
        "rclone": r"cloud|drive|dropbox|onedrive|synchron|sauvegard", "restic": r"sauvegard|backup", "pandoc": r"epub|docx|markdown|convert|livre", "tesseract": r"scan|recopi|ocr", "ebook-convert": r"epub|livre|kindle|mobi", "inkscape": r"svg|logo|vecto", "scrcpy": r"telephone|android",
        "git": r"git\b|depot|commit", "gh": r"github|pull request|issue", "syncthing": r"synchron|syncthing", "mpv": r"mpv\b"}
class Pas(ValueError): pass

@functools.lru_cache(1)
def liste():
    try: d = json.load(open(os.path.join(K.donnees(), "outils.json"), encoding="utf-8")); return d["L"], d.get("date", "")
    except (OSError, ValueError, KeyError): return [], ""
def _lancer(c, delai=900):
    try: r = subprocess.run(c, capture_output=True, timeout=delai, stdin=subprocess.DEVNULL, **({"creationflags": 0x08000000} if WIN else {})); return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError) as e: return -1, str(e)
def _winget(): p = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\winget.exe"); return shutil.which("winget") or (p if os.path.lexists(p) else "")
def moyen(x):
    """(par qui l'installer ici, la commande), ou ("", []) : il reste alors son site."""
    if WIN: w = _winget(); return ("winget", [w, "install", "--id", x["winget"], "--exact", "--source", "winget", "--silent", "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"]) if x["winget"] and w else ("", [])
    if MAC: b = shutil.which("brew") or next((p for p in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew") if os.path.exists(p)), ""); k, _p, n = x["brew"].partition(":"); return ("Homebrew", [b, "install", *(["--cask"] if k == "c" else []), n]) if n and b else ("", [])
    if x["flathub"] and shutil.which("flatpak"): return "Flathub", ["flatpak", "install", "--user", "--noninteractive", "-y", "flathub", x["flathub"]]
    if x.get("apt") and shutil.which("apt-get") and shutil.which("pkexec"): return "Debian", ["pkexec", "apt-get", "install", "-y", *x["apt"].split()]
    return "", []

# ---------------------------------------------------------------- ce qui est déjà là
def _regarder():
    """Les identifiants présents. Quelques secondes sous Windows : jamais pendant que la page attend."""
    A, _d = liste(); R = {x["id"] for x in A if x["commande"] and shutil.which(x["commande"])}
    if WIN and _winget(): t = plat(_lancer([_winget(), "list", "--accept-source-agreements", "--disable-interactivity"], 60)[1]); R |= {x["id"] for x in A if x["winget"] and re.search(r"(?<![\w.-])%s(?![\w-])" % re.escape(plat(x["winget"])), t)}
    elif MAC and shutil.which("brew"): t = _lancer(["brew", "list", "-1"], 60)[1].split(); R |= {x["id"] for x in A if x["brew"].partition(":")[2] in t}
    elif shutil.which("flatpak"): t = _lancer(["flatpak", "list", "--app", "--columns=application"], 30)[1].split(); R |= {x["id"] for x in A if x["flathub"] in t}
    return R
def regarder(force=False):
    if _la["encours"] or _la["L"] is not None and not force and time.time() - _la["t"] < 600: return
    _la["encours"] = True
    def f():
        try: _la.update(L=_regarder(), t=time.time())
        finally: _la["encours"] = False
    threading.Thread(target=f, daemon=True).start()

# ---------------------------------------------------------------- installer, l'un après l'autre
def _raison(t, code=0):
    p = plat(t)
    for m, dit in ((r"cancel|annul|0x800704c7|1223|not authorized|dismissed", "L'autorisation a été refusée."), (r"no applicable|aucun programme d.installation applicable|not supported|unsupported", "Il n'existe pas pour ce PC."), (r"hash|empreinte", "Le fichier reçu n'est pas celui attendu : rien n'a été installé. Réessaie demain."),
                   (r"no space|espace disque|disk full", "Il manque de la place sur le disque."), (r"network|internet|resolve|timed out|0x80072|connexion", "Pas de connexion à Internet, ou le site ne répond pas.")):
        if re.search(m, p): return dit
    return "L'installation s'est arrêtée : %s" % (re.sub(r"\s+", " ", t.strip()[-160:]) or "code %s, sans explication." % (hex(code & 0xFFFFFFFF) if code else 0))
def _poser(x):
    from . import avis
    par, c = moyen(x); _T["rates"].pop(x["id"], None)
    if par == "Flathub": _lancer(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"], 60)
    code, t = _lancer(c, 3600); la = code == 0 or bool(re.search(r"already installed|deja installe|no available upgrade|aucune mise a (?:jour|niveau)", plat(t)))
    if la: _la["L"] = (_la["L"] or set()) | {x["id"]}; avis.dire("%s est installé" % x["nom"], "Demande-moi par exemple : « %s »" % x["demande"] if x["demande"] else "Il est dans ton menu.", "info", "outils", "outil-" + x["id"])
    else: _T["rates"][x["id"]] = _raison(t, code); avis.dire("%s n'a pas pu s'installer" % x["nom"], _T["rates"][x["id"]], "erreur", "outils", "outil-" + x["id"])
def _tourner():
    while True:
        with _un:
            if not _T["file"]: _T["id"] = ""; return
            i = _T["id"] = _T["file"].pop(0)
        try: _poser(next(x for x in liste()[0] if x["id"] == i))
        except Exception as e: print("magasin :", e, file=sys.stderr); _T["rates"][i] = str(e)[:200]
def installer(i):
    x = next((x for x in liste()[0] if x["id"] == i), None)
    if not x: raise Pas("Outil inconnu")
    if not moyen(x)[0]: raise Pas("Je ne sais pas l'installer sur ce PC. Son site donne la marche à suivre.")
    with _un:
        if i == _T["id"] or i in _T["file"]: return x
        _T["file"].append(i); libre = not _T["id"]; _T["id"] = _T["id"] or i
    if libre: threading.Thread(target=_tourner, daemon=True).start()
    return x

AGIR = re.compile(r"\b(?:convert\w*|encod\w*|reencod\w*|compress\w*|extrai\w*|extrac\w*|coupe\w*|decoupe\w*|assembl\w*|fusionn\w*|redimension\w*|renomm\w*|telecharg\w*|transform\w*|enleve\w*|retire\w*|supprim\w*|nettoi\w*|change\w*|ajout\w*|incrust\w*|analys\w*|lance\w*|genere\w*|cree\w*|fais|traite\w*|mets|passe\w*|ffmpeg|commande|ligne de commande)\b.{0,80}(?:\.\w{2,4}\b|\b(?:fichiers?|dossiers?|videos?|films?|rushes|photos?|images?|sons?|audio|sous-?titres?|silences?|mp[34]|mov|wav|pdf|prores|proxy|gif|metadonnees)\b)|ffmpeg|ligne de commande")
def pour(texte):
    """Une ligne pour le modèle : les commandes installées qui peuvent servir à cette demande. Il les lance avec executer_commande, donc avec accord."""
    p = plat(texte)
    if not AGIR.search(p): return ""          # « à quoi sert le log ? », « j'ai deux films à monter » : il en parlait à tout propos
    L = ["« %s » (%s)" % (x["commande"], x["nom"]) for x in liste()[0] if x["commande"] in MOTS and re.search(r"\b(?:%s)" % MOTS[x["commande"]], p) and shutil.which(x["commande"])][:4]
    return "Installé sur ce PC et utilisable en ligne de commande : %s." % ", ".join(L) if L else ""

# ---------------------------------------------------------------- la page
def panneau(q="", genre=""):
    regarder(); A, date = liste(); M = re.findall(r"[a-z0-9-]{2,}", plat(q)); la = _la["L"] or set(); R = []; GE = {}
    for x in A:
        GE[x["genre"]] = GE.get(x["genre"], 0) + 1; t = plat("%s %s %s" % (x["nom"], x["dit"], x["genre"]))
        if genre and x["genre"] != genre or not all(m in t for m in M): continue
        R.append({"id": x["id"], "nom": x["nom"], "genre": x["genre"], "depot": x["depot"], "dit": x["dit"], "demande": x["demande"], "etoiles": x["etoiles"], "licence": x["licence"], "par": moyen(x)[0], "la": x["id"] in la, "encours": x["id"] == _T["id"], "attend": x["id"] in _T["file"], "rate": _T["rates"].get(x["id"], "")})
    return {"L": R, "total": len(A), "genres": list(GE.items()), "date": date, "travail": bool(_T["id"]) or _la["encours"], "sans": "" if any(moyen(x)[0] for x in A) else "winget" if WIN else "Homebrew" if MAC else "Flatpak"}
def ordonner(c):
    from . import accords as A
    f = c.get("faire"); q, g = str(c.get("q") or "")[:80], str(c.get("genre") or "")
    if f == "installer":
        if A.arrete(): raise Pas("Tout est arrêté")
        A.noter("Ce PC", "Outil installé", installer(str(c.get("id")))["nom"])
    elif f == "regarder": regarder(True)
    elif f != "chercher": raise Pas("Demande inconnue")
    return panneau(q, g)
