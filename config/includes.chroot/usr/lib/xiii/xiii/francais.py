# OS XIII — comprendre le français courant sans modèle : dates, dossiers, fichiers nommés à peu près. Sert à GUSTAVE.
# Application développée par Matthieu Lamotte.
import os, re, datetime, difflib, functools, threading, unicodedata
from gi.repository import GLib

MAISON = os.path.expanduser("~")
_ici = threading.local()                                               # le dossier de travail de la conversation en cours : chacune tourne dans son fil
def travail(d=False):
    """Le dossier où la conversation travaille (« Travailler dans un dossier »), ou None. travail(chemin) le choisit pour ce fil."""
    if d is not False: _ici.d = d if d and os.path.isdir(d) else None
    return getattr(_ici, "d", None)

def plat(t):
    """Sans accents ni majuscules, de la même longueur : une position trouvée ici vaut dans le texte d'origine."""
    return "".join((unicodedata.normalize("NFD", c)[0] if c not in "’‘ʼ" else "'") for c in t).lower().replace("\u00a0", " ")

# --- dates
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
MOIS = "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()
MOIS_VRAI = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
NOMBRES = {n: i for i, n in enumerate("zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize".split())}; NOMBRES["une"] = 1
NB = r"(\d+|" + "|".join(sorted(NOMBRES, key=len, reverse=True)) + r")"
def nombre(t): return int(t) if t.isdigit() else NOMBRES[t]
_J, _M = "|".join(JOURS), "|".join(MOIS) + r"|janv|fev|avr|juil|sept|oct|nov|dec"
DATE = re.compile(r"""\b(?:(?:pour|le|ce|d'ici|avant|des|du|de|au)\s+)*(?:
    (?P<auj>aujourd'hui|ce\s+(?:matin|midi|soir)|cet?\s+apres[- ]midi|ce\s+jour) | (?P<apres>apres[- ]demain) | (?P<demain>demain)(?:\s+(?:matin|midi|soir|apres[- ]midi))? | (?P<hier>hier) |
    dans\s+%s\s+(?P<unite>jours?|semaines?|mois) | (?P<iso>\d{4}-\d\d-\d\d) | (?P<j2>\d{1,2})/(?P<m2>\d{1,2})(?:/(?P<a2>\d{2,4}))? |
    (?:(?:%s)\s+)?(?P<j1>\d{1,2}|1er)\s+(?P<m1>%s)\b\.?(?:\s+(?P<a1>\d{4}))? | (?P<js>%s)(?:\s+(?P<proch>prochain|qui\s+vient))?(?:\s+(?:matin|midi|soir|apres[- ]midi))? |
    (?P<sem>(?:la\s+)?semaine\s+prochaine) | (?P<we>week-?\s?end) )(?!\w)""" % (NB, _J, _M, _J), re.X)
HEURE = re.compile(r"\b(?:(?:a|vers|pour|des|de)\s+)?(?:(?P<h>\d{1,2})\s?(?:h|heures?|:)\s?(?P<m>[0-5]\d)?(?!\w)|(?P<midi>midi|minuit)\b)")

def quand(t, base=None):
    """(date ou None, heure « HH:MM » ou "", heure de fin ou "", texte sans la date ni l'heure)."""
    a = base or datetime.date.today(); p = plat(t); d = None; trous = []
    m = DATE.search(p)
    if m:
        g = m.groupdict(); trous.append(m.span())
        try:
            if g["auj"]: d = a
            elif g["apres"]: d = a + datetime.timedelta(2)
            elif g["demain"]: d = a + datetime.timedelta(1)
            elif g["hier"]: d = a - datetime.timedelta(1)
            elif g["unite"]: d = a + datetime.timedelta(nombre(m.group(5)) * (1 if g["unite"][0] == "j" else 7 if g["unite"][0] == "s" else 30))
            elif g["iso"]: d = datetime.date.fromisoformat(g["iso"])
            elif g["sem"]: d = a + datetime.timedelta(7 - a.weekday())
            elif g["we"]: d = a + datetime.timedelta((5 - a.weekday()) % 7)
            elif g["js"]: d = a + datetime.timedelta((JOURS.index(g["js"]) - a.weekday() - 1) % 7 + 1)
            else:
                j = g["j1"] or g["j2"]; an = g["a1"] or g["a2"]; k = int(g["m2"]) if g["m2"] else next(i for i, x in enumerate(MOIS, 1) if x.startswith(g["m1"][:4]) or x[:3] == g["m1"][:3])
                d = datetime.date(int(an) + (2000 if an and len(an) == 2 else 0) if an else a.year, k, 1 if j == "1er" else int(j))
                if not an and d < a: d = d.replace(year=a.year + 1)
        except (ValueError, StopIteration): d = None; trous.pop()
    H = []
    for m in HEURE.finditer(p):
        if m.group("h") and int(m.group("h")) > 23: continue
        H.append("%02d:%02d" % ((12 if m.group("midi") == "midi" else 0, 0) if m.group("midi") else (int(m.group("h")), int(m.group("m") or 0)))); trous.append(m.span())
        if len(H) == 2: break
    if len(H) == 2 and H[1] <= H[0]: H = H[:1]; trous.pop()
    r = t
    for x, y in sorted(trous, reverse=True): r = r[:x] + " " + r[y:]
    r = re.sub(r"\s+", " ", r).strip(" ,;:.-")
    while True:
        s = re.sub(r"\s+(?:a|à|le|la|pour|de|du|au|et|vers|avant|dès|des)$", "", r)
        if s == r: break
        r = s
    return d, H[0] if H else "", H[1] if len(H) > 1 else "", r

def dire_date(d):
    """« demain », « vendredi 26 décembre »."""
    if isinstance(d, str): d = datetime.date.fromisoformat(d[:10])
    n = (d - datetime.date.today()).days
    return {0: "aujourd'hui", 1: "demain", -1: "hier"}.get(n) or "%s %s%s" % (JOURS[d.weekday()], "1er" if d.day == 1 else d.day, " " + MOIS_VRAI[d.month - 1])
def dire_heure(h): return "%dh%s" % (int(h[:2]), "" if h[3:5] == "00" else h[3:5])

# --- dossiers et fichiers
EXT = {"vidéo": "mp4 mov mkv avi mxf m4v webm mts braw r3d", "photo": "jpg jpeg png heic webp gif tif tiff dng cr2 cr3 nef arw raf bmp svg", "son": "wav mp3 flac aac m4a ogg aif aiff opus",
       "pdf": "pdf", "document": "pdf doc docx odt txt md rtf xls xlsx ods csv ppt pptx odp", "texte": "txt md", "archive": "zip rar 7z tar gz xz", "programme": "deb appimage exe msi apk iso dmg sh"}
EXT = {k: {"." + x for x in v.split()} for k, v in EXT.items()}
GENRES = [("vidéo", r"videos?|rush(?:s|es)?|clips?|films?"), ("photo", r"photos?|images?|captures?"), ("son", r"sons?|musiques?|audios?|chansons?|morceaux?"), ("pdf", r"pdfs?"), ("archive", r"archives?|zips?"),
          ("texte", r"notes?|textes?|txt"), ("programme", r"installeurs?|installations?|programmes? d'installation"), ("document", r"documents?|docs?")]
CONNUS = [("Bureau", "DESKTOP", r"bureau|desktop"), ("Téléchargements", "DOWNLOAD", r"telechargements?|downloads?"), ("Documents", "DOCUMENTS", r"(?:mes )?documents"), ("Images", "PICTURES", r"images|photos"),
          ("Vidéos", "VIDEOS", r"videos"), ("Musique", "MUSIC", r"musiques?")]
VIDES = set("le la les l un une des du de d mon ma mes ton ta tes son sa ses ce cet cette ces mon notre nos votre vos au aux a en et ou avec dans sur pour par qui que est sont fichier fichiers dossier dossiers nomme appelle appele intitule truc machin moi me m je j tu il elle on se s y celui celle ceux the of fichiersous tout tous toute toutes".split())

def connu(nom):
    """Chemin d'un dossier personnel (Bureau, Vidéos…), selon le système, sinon dans le dossier personnel."""
    n, cle, _r = next(x for x in CONNUS if x[0] == nom)
    p = GLib.get_user_special_dir(getattr(GLib.UserDirectory, "DIRECTORY_" + cle))
    return p if p and os.path.realpath(p) != os.path.realpath(MAISON) and p.startswith(MAISON) else os.path.join(MAISON, n)

def court(p):
    """Chemin lisible : « Vidéos/Concert »."""
    p = os.path.normpath(p); return "ton dossier personnel" if p == MAISON else p[len(MAISON) + 1:] if p.startswith(MAISON + "/") else p

def genre(t):
    """Genre de fichiers dont parle le texte : « vidéo », « photo »… ou None."""
    p = plat(t); L = [(m.start(), g) for g, r in GENRES for m in [re.search(r"\b(?:%s)\b" % r, p)] if m]
    return min(L)[1] if L else None

def extensions(t):
    """Extensions citées : « les mp4 », « tous les .jpg »."""
    toutes = set().union(*EXT.values()); return {"." + x for x in re.findall(r"\b(?:\.|\*\.)?([a-z0-9]{2,8})s?\b", plat(t)) if "." + x in toutes and x not in ("raw", "raf", "opus", "iso", "sh", "arw")}

def mots(t): return [m for m in re.findall(r"[a-z0-9]+", plat(t)) if m not in VIDES]

def parcourir(racine=None, profondeur=6, maxi=30000):
    """(chemin, est_un_dossier) de tout ce qui est visible, les plus proches d'abord."""
    from .registre import interdits, interdit
    racine = racine or MAISON; n = 0; base = racine.count(os.sep); I = interdits()                 # dossiers interdits à GUSTAVE : ni ouverts, ni cités
    if I and interdit(racine, I): return
    for d, ds, fs in os.walk(racine):
        ds[:] = [] if d.count(os.sep) - base >= profondeur else sorted(x for x in ds if not x.startswith(".") and x not in ("node_modules", "__pycache__", "venv") and not (I and interdit(os.path.join(d, x), I)))
        for x in ds: yield os.path.join(d, x), True
        for x in fs:
            if x.startswith("."): continue
            n += 1; yield os.path.join(d, x), False
        if n > maxi: return

def _proche(a, b): return a == b or not re.search(r"\d", a + b) and ((len(a) > 3 and (b.startswith(a) or a.startswith(b) and len(b) > 3)) or (len(a) > 4 and difflib.SequenceMatcher(None, a, b).ratio() >= .84)) or (len(a) > 3 and b.startswith(a))

def trouver(texte, dossiers=False, racine=None):
    """Fichiers (ou dossiers) dont le nom ressemble à ce qui est dit, les plus ressemblants d'abord : « le contrat avec léa » → « contrat Lea.pdf »."""
    t = texte.strip(" «»\"'`.,;:!?"); direct = os.path.expanduser(t)
    if racine is None and travail():                                   # d'abord là où l'on travaille, ailleurs seulement si rien n'y ressemble
        L = trouver(texte, dossiers, travail())
        if L: return L
    for p in (direct if os.path.isabs(direct) else os.path.join(racine or MAISON, direct),):
        if t and os.path.exists(p) and os.path.isdir(p) == dossiers:
            from .registre import interdit
            return [] if interdit(p) else [p]
    M = mots(t); g = genre(t); generiques = {x for x in M if g and re.fullmatch("|".join(r for _g, r in GENRES), x)}; vrais = [x for x in M if x not in generiques]
    if not vrais and not generiques: return []
    R = []
    for p, est_d in parcourir(racine):
        if est_d != dossiers: continue
        nom = plat(os.path.basename(p)); N = re.findall(r"[a-z]+|\d+", nom) + re.findall(r"[a-z0-9]+", nom); e = os.path.splitext(nom)[1]
        bons = sum(any(_proche(x, y) for y in N) for x in vrais); bonus = sum(any(_proche(x, y) for y in N) for x in generiques)
        if plat(t) == nom: bons += 10
        if not bons and not (not vrais and bonus): continue
        if vrais and bons < max(1, (len(vrais) + 1) // 2): continue
        R.append((-(bons * 10 + bonus * 4 + (3 if g and e in EXT[g] else 0)) + len(N) * .1, -os.path.getmtime(p) if os.path.exists(p) else 0, p))
    R.sort()
    return [p for s, _d, p in R if s <= R[0][0] + 6][:12]

def dossier_dit(texte, defaut=None):
    """Dossier dont parle le texte (« sur mon bureau », « dans Concert Dôme »), ou défaut."""
    p = plat(texte)
    for n, _c, r in CONNUS:
        if re.search(r"\b(?:%s)\b" % r, p): return connu(n)
    if travail() and re.search(r"\b(?:ici|ce dossier|dossier de travail|dossier courant|dossier choisi)\b", p) or travail() and p.strip(" .!?") in ("", "dossier", "le dossier", "les fichiers", "mes fichiers", "fichiers"): return travail()
    if re.search(r"\b(dossier personnel|mon pc|mon ordi\w*|partout|home)\b", p): return MAISON
    L = trouver(texte, True); return L[0] if L else defaut

def fichiers(dossier, g=None, sous=False):
    """Fichiers visibles d'un dossier, d'un genre donné (« vidéo ») ou d'extensions données ({".mp4"}) si demandé."""
    from .registre import interdit
    if interdit(dossier): return []
    L = [p for p, d in parcourir(dossier) if not d] if sous else [os.path.join(dossier, x) for x in sorted(os.listdir(dossier), key=plat) if not x.startswith(".") and os.path.isfile(os.path.join(dossier, x))]
    return [p for p in L if not g or os.path.splitext(p)[1].lower() in (EXT[g] if isinstance(g, str) else g)]

def liste(L, et="et"): return L[0] if len(L) == 1 else ", ".join(L[:-1]) + " %s " % et + L[-1] if L else ""
def pluriel(n, mot): return "%s %s" % (n, " ".join(x + "s" if n > 1 and not x.endswith(("s", "x")) else x for x in mot.split()))
