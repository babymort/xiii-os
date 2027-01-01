# OS XIII — les cartes de tournage pour les déroulés (NV3) : reconnaître une carte qu'on branche, la copier, vérifier chaque fichier, ranger par caméra, puis la vider si la personne le veut.
#   cartes()                  [{ou, nom, id}] des cartes branchées           camera(ou)      « Sony FX3 », « Canon », « Blackmagic »… d'après ce que la caméra a écrit dessus
#   copier(ou, vers, dire)    la structure de la carte est gardée telle quelle ; chaque copie est relue et comparée (SHA-256). Un ou plusieurs disques à la fois
#   vider(i)                  efface de la carte les seuls fichiers copiés et vérifiés, s'ils n'ont pas changé depuis. Jamais de formatage
# Aucun modèle ici : ni la copie ni l'effacement ne dépendent d'une IA. Un fichier déjà là n'est jamais remplacé. Application développée par Matthieu Lamotte.
import hashlib, json, os, re, secrets, shutil, sys, time
from . import config, gustave as G

SIGNES = {"dcim", "private", "contents", "xdroot", "bpav", "avf_info", "clips001"}; FILMS = (".braw", ".r3d", ".mxf", ".mov", ".mp4", ".mts", ".ari", ".arx", ".crm", ".nev", ".wav")
LAISSER = re.compile(r"^(?:System Volume Information|\$RECYCLE\.BIN|\.Trash.*|\.Spotlight.*|\.fseventsd|\.TemporaryItems|\.DocumentRevisions.*|LOST\.DIR|lost\+found|desktop\.ini|Thumbs\.db|autorun\.inf|\.DS_Store|\._.*)$", re.I)
PREUVE = "Vérification.sha256"; BLOC = 4 << 20
class Pas(ValueError):
    """Impossible, avec la raison."""

def _volumes():
    from . import emplacements as E
    if not G.WINDOWS: return [(p, n) for p, n, a in E._montes() if a and p.startswith(("/media/", "/run/media/", "/mnt/", "/Volumes/"))]
    import ctypes
    s = os.environ.get("SystemDrive", "C:").upper(); return [(p, n) for p, n, _a in E._montes() if p[:2].upper() != s and ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(p)) != 4]          # un lecteur rapide se présente parfois comme un disque interne : c'est le contenu qui décide
def _amovible(p):
    if not G.WINDOWS: return True
    import ctypes
    return ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(p)) == 2
def _est(p):
    try: N = os.listdir(p)
    except OSError: return False
    return bool(SIGNES & {x.lower() for x in N}) or _amovible(p) and any(x.lower().endswith(FILMS) or x.lower().endswith((".rdm", ".rdc")) for x in N)
def _id(p, n):
    try: return hashlib.sha256(("%s|%s|%d" % (p, n, shutil.disk_usage(p).total)).encode()).hexdigest()[:12]
    except OSError: return ""
def cartes(): return [{"ou": p, "nom": re.sub(r" \([A-Z]:\)$", "", n), "id": i} for p, n in _volumes() if _est(p) and (i := _id(p, n))]

MARQUES = [(re.compile(m, re.I), n) for m, n in ((r"CANON|^EOS", "Canon"), (r"GOPRO", "GoPro"), (r"PANA", "Panasonic"), (r"NIKON|NZ|NC[DZ]", "Nikon"), (r"OLYMP|OMSYS", "OM System"), (r"APPLE", "iPhone"), (r"FUJI", "Fujifilm"), (r"DJI|MEDIA$", "DJI"), (r"LEICA", "Leica"), (r"SIGMA", "Sigma"), (r"MSDCF|SONY", "Sony"), (r"INSTA|CAMERA01", "Insta360"))]
def camera(ou):
    """Le nom que la caméra donne d'elle-même, sinon sa marque, sinon « Caméra » ou « Son »."""
    F = []
    for d, ds, fs in os.walk(ou):
        ds[:] = [x for x in ds if not LAISSER.match(x)]; F += [os.path.join(d, x) for x in fs if not LAISSER.match(x)]
        if len(F) > 3000: break
    for f in [x for x in F if x.lower().endswith(".xml")][:40]:
        try: t = open(f, encoding="utf-8", errors="replace").read(60000)
        except OSError: continue
        m = re.search(r'<Device[^>]*\bmanufacturer="([^"]{2,30})"[^>]*\bmodelName="([^"]{2,40})"', t)
        if m: n = re.sub(r"^ILME-", "", m.group(2)); return _propre("%s %s" % (m.group(1), n))
        m = re.search(r"<(?:\w+:)?ModelName>([^<]{2,40})<", t)
        if m: return _propre(m.group(1))
    E = {os.path.splitext(x)[1].lower() for x in F}
    for e, n in ((".braw", "Blackmagic"), (".r3d", "RED"), (".ari", "ARRI"), (".arx", "ARRI"), (".crm", "Canon"), (".nev", "Nikon")):
        if e in E: return n
    D = [x for r in ("DCIM", "dcim") if os.path.isdir(os.path.join(ou, r)) for x in sorted(os.listdir(os.path.join(ou, r)))]
    for x in D:
        for r, n in MARQUES:
            if r.search(re.sub(r"^\d{3}_?", "", x)): return n
    if any(os.path.isdir(os.path.join(ou, "PRIVATE", x)) for x in ("M4ROOT", "AVCHD")) : return "Sony"
    return "Son" if E & {".wav", ".mp3"} and not E & {".mov", ".mp4", ".mxf", ".mts"} else "Caméra"
def _propre(t): return re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", t).strip(" .")[:60] or "Caméra"
def fichiers(ou):
    R = []
    for d, ds, fs in os.walk(ou, onerror=lambda e: (_ for _ in ()).throw(Pas("Je ne peux pas lire toute la carte : %s" % e))):
        ds[:] = sorted(x for x in ds if not LAISSER.match(x) and not os.path.islink(os.path.join(d, x)))
        for x in sorted(fs):
            p = os.path.join(d, x)
            if not LAISSER.match(x) and not os.path.islink(p): s = os.stat(p); R.append((os.path.relpath(p, ou).replace(os.sep, "/"), s.st_size, s.st_mtime))
    return R

def _sha(p, stop=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        if hasattr(os, "posix_fadvise"): os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)          # relire le disque, pas la mémoire
        while b := f.read(BLOC):
            if stop and stop(): raise Pas("Arrêté")
            h.update(b)
    return h.hexdigest()
def _d(): return os.path.join(G.DOSSIER, "cartes")
def defaut(): return os.path.join(_videos(), "Rushes")
def _videos():
    from gi.repository import GLib
    return GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS) or os.path.expanduser("~/Videos")
def _place(racine, jour, cam, F):
    """Un dossier où rien ne se contredit : « Carte 1 », ou la même si c'est la suite d'une copie."""
    for n in range(1, 200):
        d = os.path.join(racine, jour, cam, "Carte %d" % n)
        if not os.path.isdir(d): return d
        la = [(r, t) for r, t, _m in F if os.path.exists(os.path.join(d, *r.split("/")))]
        if la and all(os.path.getsize(os.path.join(d, *r.split("/"))) == t for r, t in la): return d          # la même carte, copiée avant ou à moitié : chaque fichier sera comparé
    raise Pas("Trop de cartes ce jour-là")
def copier(ou, vers=(), dire=lambda t: None, stop=lambda: False):
    """{i, ou, camera, dest, n, octets, deja}. Lève Pas si une seule copie n'est pas identique : la carte reste alors intacte."""
    if not os.path.isdir(ou): raise Pas("La carte n'est plus branchée")
    F = fichiers(ou)
    if not F: raise Pas("Cette carte est vide")
    V = list(vers) or [defaut()]; cam = camera(ou); jour = time.strftime("%Y-%m-%d"); total = sum(t for _r, t, _m in F); D = []
    for v in V:
        v = os.path.realpath(os.path.expanduser(v))
        if (v + os.sep).startswith(os.path.realpath(ou).rstrip(os.sep) + os.sep): raise Pas("La destination est sur la carte elle-même")
        try: os.makedirs(v, exist_ok=True)
        except OSError as e: raise Pas("Je ne peux pas écrire dans %s" % v) from e
        d = _place(v, jour, cam, F); reste = sum(t for r, t, _m in F if not os.path.exists(os.path.join(d, *r.split("/"))))
        if shutil.disk_usage(v).free < reste + (1 << 30): raise Pas("Pas assez de place dans %s : il faut %s." % (v, _go(reste)))
        D.append(d)
    R, fait, deja, t0 = [], 0, 0, 0
    for k, (r, taille, m) in enumerate(F):
        if stop(): raise Pas("Arrêté")
        if time.time() - t0 > 2: t0 = time.time(); dire("Copie %d sur %d, %s sur %s" % (k + 1, len(F), _go(fait), _go(total)))
        src = os.path.join(ou, *r.split("/")); C = [os.path.join(d, *r.split("/")) for d in D]; neufs = [c for c in C if not os.path.exists(c)]; h = hashlib.sha256(); O = []
        try:
            for c in neufs: os.makedirs(os.path.dirname(c), exist_ok=True); O.append(open(c + ".gustave", "wb"))
            with open(src, "rb") as f:
                while b := f.read(BLOC):
                    if stop(): raise Pas("Arrêté")
                    h.update(b); [o.write(b) for o in O]
                    if time.time() - t0 > 2: t0 = time.time(); dire("Copie %d sur %d, %s sur %s" % (k + 1, len(F), _go(fait + f.tell()), _go(total)))
            for o in O: o.flush(); os.fsync(o.fileno()); o.close()
            a = h.hexdigest()
            for c in neufs:
                if _sha(c + ".gustave", stop) != a: raise Pas("La copie de « %s » n'est pas identique à l'original. Rien n'est effacé de la carte : essaie un autre lecteur ou un autre disque." % r)
                shutil.copystat(src, c + ".gustave"); os.replace(c + ".gustave", c)
            for c in C:
                if c not in neufs and _sha(c, stop) != a: raise Pas("« %s » existe déjà, avec un contenu différent. Je n'y ai pas touché." % c)
        except OSError as e: raise Pas("La copie s'est arrêtée sur « %s » : %s. La carte est intacte." % (r, e.strerror or e)) from e
        finally:
            for o in O: o.close()
            for c in neufs:
                if os.path.exists(c + ".gustave"): os.remove(c + ".gustave")
        deja += not neufs; fait += taille; R.append([r, taille, m, a])
    for d in D:
        with open(os.path.join(d, PREUVE), "w", encoding="utf-8", newline="\n") as o: o.write("".join("%s *%s\n" % (a, r) for r, _t, _m, a in R))
    i = secrets.token_hex(6); x = {"i": i, "ou": ou, "camera": cam, "dest": D, "n": len(F), "octets": total, "deja": deja, "t": time.time(), "F": R}; os.makedirs(_d(), exist_ok=True); config.ecrire_json(os.path.join(_d(), i + ".json"), x, 0o600, ensure_ascii=False)
    for f in sorted(os.listdir(_d()), key=lambda f: -os.path.getmtime(os.path.join(_d(), f)))[30:]: os.remove(os.path.join(_d(), f))
    return {k: v for k, v in x.items() if k != "F"}
def _go(n): return ("%.1f Go" % (n / 1e9)).replace(".", ",") if n >= 1e9 else "%d Mo" % max(1, round(n / 1e6)) if n >= 1e6 else "%d Ko" % max(1, round(n / 1e3))
def dit(x):
    return "**%s** : %d fichier%s, %s, copié%s et vérifié%s un par un%s.\n\n%s" % (x["camera"], x["n"], "s" * (x["n"] > 1), _go(x["octets"]), *["s" * (x["n"] > 1)] * 2, ", dont %d déjà là" % x["deja"] if x["deja"] else "", "\n".join("- `%s`" % d for d in x["dest"]))
def question(i):
    x = _lire(i); return "Vider la carte « %s » ?\n%d fichiers, %s. Chacun est copié et vérifié dans %s. C'est définitif : ils disparaissent de la carte." % (x["camera"], x["n"], _go(x["octets"]), " et ".join(x["dest"]))
def _lire(i):
    if not re.fullmatch(r"[0-9a-f]{12}", str(i)): raise Pas("Je n'ai pas copié cette carte")
    try: return json.load(open(os.path.join(_d(), i + ".json"), encoding="utf-8"))
    except (OSError, ValueError) as e: raise Pas("Je n'ai pas copié cette carte") from e
def derniere(ou):
    """La copie de cette carte faite aujourd'hui, pour reprendre après un redémarrage."""
    for f in sorted(os.listdir(_d()) if os.path.isdir(_d()) else [], key=lambda f: -os.path.getmtime(os.path.join(_d(), f))):
        x = _lire(f[:-5])
        if x["ou"] == ou and time.time() - x["t"] < 86400 and sum(os.path.exists(os.path.join(ou, *r.split("/"))) for r, *_ in x["F"]) == x["n"]: return x["i"]
    return ""
def vider(i, stop=lambda: False):
    """(effacés, laissés). Un fichier changé, ou dont une copie manque, reste sur la carte."""
    x = _lire(i); n = reste = 0
    if not os.path.isdir(x["ou"]) or not any(os.path.exists(os.path.join(x["ou"], *r.split("/"))) for r, *_ in x["F"]): raise Pas("La carte n'est plus branchée. Rien n'a été effacé.")
    for r, t, m, _a in x["F"]:
        if stop(): break
        p = os.path.join(x["ou"], *r.split("/"))
        if not os.path.exists(p): continue
        s = os.stat(p); C = [os.path.join(d, *r.split("/")) for d in x["dest"]]
        if s.st_size != t or abs(s.st_mtime - m) > 2 or not all(os.path.isfile(c) and os.path.getsize(c) == t for c in C): reste += 1; continue
        try: os.remove(p); n += 1
        except OSError: reste += 1
    return n, reste
