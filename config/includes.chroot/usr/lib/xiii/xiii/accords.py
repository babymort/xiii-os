# OS XIII — les accords de GUSTAVE quand personne n'est devant l'écran (GD5), et de quoi tout arrêter (GD10).
#   deposer / repondre / reponse : une demande d'accord, à laquelle répond le premier appareil qui la voit. Sans réponse, l'action attend, le reste continue.
#   absence : une autorisation donnée d'avance, limitée à un dossier, à des gestes et à une durée. Jamais pour ce qui se redemande à chaque fois.
#   arreter_tout : coupe tout et bloque chaque modification jusqu'à reprendre().
# Le chat, les tâches programmées et la page du téléphone sont des programmes différents : tout passe par des fichiers privés de ~/.local/share/xiii/gustave/.
# Application développée par Matthieu Lamotte.
import json, os, secrets, signal, subprocess, time
from . import config, gustave as G

DUREE = 12 * 3600                                                    # au-delà, une demande sans réponse vaut refus
GESTES = {"creer": ("Créer et modifier des fichiers", ("ecrire_fichier", "creer_document", "modifier_document", "creer_dossier")),
          "deplacer": ("Déplacer, copier et ranger", ("deplacer", "copier", "ranger_dossier")), "renommer": ("Renommer", ("renommer_en_lot",)),
          "agenda": ("Tâches, mémos et rendez-vous", ("ajouter_tache", "modifier_tache", "garder_memo", "ajouter_evenement", "modifier_evenement"))}
CHEMINS = ("fichier", "dossier", "source", "destination", "cible")

def _f(*x): return os.path.join(G.DOSSIER, *x)
def _lire(f, sinon=None):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return sinon
def _ecrire(f, d): config.ecrire_json(f, d, 0o600, ensure_ascii=False)
def _oter(f):
    try: os.remove(f)
    except OSError: pass

# --- demandes d'accord
def deposer(texte, source, cid=""):
    n = secrets.token_hex(6); os.makedirs(_f("accords"), mode=0o700, exist_ok=True)
    _ecrire(_f("accords", n + ".json"), {"n": n, "t": time.time(), "texte": texte[:4000], "source": source, "cid": cid, "pid": os.getpid()}); return n

def _vivant(pid): return os.path.exists("/proc/%d" % pid) if os.path.isdir("/proc/self") else pid == os.getpid()        # hors de Linux, un seul programme pose les demandes

def en_attente():
    """Les demandes sans réponse, la plus ancienne d'abord. Celles d'un programme disparu sont effacées."""
    R = []
    for x in sorted(os.listdir(_f("accords"))) if os.path.isdir(_f("accords")) else []:
        if not x.endswith(".json"): continue
        d = _lire(_f("accords", x))
        if not d or time.time() - d["t"] > DUREE + 60 or not _vivant(d["pid"]): _oter(_f("accords", x)); _oter(_f("accords", x[:-5] + ".rep")); continue
        if not os.path.exists(_f("accords", d["n"] + ".rep")): R.append(d)
    return sorted(R, key=lambda d: d["t"])

def repondre(n, ok):
    """Vrai si cette réponse compte : la première l'emporte."""
    if not isinstance(n, str) or not n.isalnum() or not os.path.exists(_f("accords", n + ".json")): return False
    try:
        with open(os.open(_f("accords", n + ".rep"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f: f.write("oui" if ok is True else "non")
        return True
    except OSError: return False

def reponse(n):
    """True, False, ou None tant que personne n'a répondu."""
    try: t = open(_f("accords", n + ".rep")).read()
    except OSError: return None
    return None if not t else t == "oui"

def retirer(n): _oter(_f("accords", n + ".json")); _oter(_f("accords", n + ".rep"))

def attendre(n, stop=lambda: False, apres=None, delai=0):
    """Attend la réponse, puis retire la demande. « apres » est appelé une fois si personne n'a répondu au bout de « delai » secondes."""
    fin = time.time() + DUREE; quand = time.time() + delai
    try:
        while time.time() < fin and not stop():
            r = reponse(n)
            if r is not None: return r
            if apres and time.time() >= quand: apres(); apres = None
            time.sleep(.3)
        return False
    finally: retirer(n)

# --- autorisation d'absence
def absence():
    d = _lire(_f("absence.json")); return d if d and d["fin"] > time.time() else None

def autoriser_absence(dossier, gestes, heures):
    """Lève ValueError avec une phrase à montrer."""
    p = os.path.realpath(os.path.expanduser(str(dossier))); maison = os.path.realpath(os.path.expanduser("~")); g = [k for k in GESTES if k in gestes]
    if not os.path.isdir(p): raise ValueError("Ce dossier n'existe pas")
    if p == maison or not p.startswith((maison + "/", "/media/", "/run/media/", "/mnt/")) or "/." in p: raise ValueError("Choisissez un dossier précis, pas tout le dossier personnel ni un dossier caché")
    if not g: raise ValueError("Choisissez au moins une action")
    if not 0 < heures <= 24 * 30: raise ValueError("Trente jours au plus")
    os.makedirs(G.DOSSIER, exist_ok=True); _ecrire(_f("absence.json"), {"dossier": p, "gestes": g, "debut": time.time(), "fin": time.time() + heures * 3600})

def finir_absence(): _oter(_f("absence.json"))

def couvre(o, args):
    """Cette action entre-t-elle dans l'autorisation d'absence ? Tous ses chemins doivent être dans le dossier, liens suivis."""
    a = absence()
    if not a or o[3] is not True or not any(o[0] in GESTES[k][1] for k in a["gestes"] if k in GESTES): return False
    from .outils_gustave import chemin
    P = [str(x) for k in CHEMINS for x in (args.get(k) if isinstance(args.get(k), (list, tuple)) else [args.get(k)]) if x]
    if o[0] in GESTES["agenda"][1]: return not P
    if not P or any("/" in str(args.get(k) or "") for k in ("modele", "remplacer")): return False
    return all((q := os.path.realpath(chemin(x)) + "/").startswith(a["dossier"] + "/") and "/." not in q[len(a["dossier"]):] for x in P)

# --- tout arrêter
def arrete(): return os.path.exists(_f("arret"))

def arreter_tout():
    """Rien ne change plus sur ce PC du fait de GUSTAVE : demandes refusées, absence finie, tâche en cours coupée, réponses arrêtées (chaque conversation regarde arrete())."""
    os.makedirs(G.DOSSIER, exist_ok=True)
    with open(_f("arret"), "w") as f: f.write(str(int(time.time())))
    finir_absence()
    for d in en_attente(): repondre(d["n"], False)
    from . import programmes as P
    for x in P.lire():
        pid = (x.get("encours") or {}).get("pid")
        try:
            if pid and b"tache\0" + x["id"].encode() in open("/proc/%d/cmdline" % pid, "rb").read(): os.kill(pid, signal.SIGTERM); P.changer(x["id"], encours=None, dernier={"t": time.time(), "etat": "rate", "texte": "Arrêtée par « Tout arrêter »."})
        except (OSError, TypeError): pass

def reprendre(): _oter(_f("arret"))

def courir(cmd, delai, **k):
    """subprocess.run pour une commande de GUSTAVE, que « Tout arrêter » coupe avec tout ce qu'elle a lancé."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True, **k); fin = time.time() + delai
    while True:
        try: o, e = p.communicate(timeout=.3); return subprocess.CompletedProcess(cmd, p.returncode, o, e)
        except subprocess.TimeoutExpired:
            if time.time() < fin and not arrete(): continue
            try: os.killpg(p.pid, signal.SIGKILL)
            except OSError: pass
            p.communicate()
            if arrete(): raise RuntimeError("arrêtée par « Tout arrêter »")
            raise

# --- journal des demandes reçues à distance
def noter(appareil, genre, texte=""):
    f = _f("demandes.jsonl"); os.makedirs(G.DOSSIER, exist_ok=True)
    with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as s: s.write(json.dumps({"t": int(time.time()), "appareil": appareil, "genre": genre, "texte": " ".join(texte.split())[:160]}, ensure_ascii=False) + "\n")
    if os.path.getsize(f) > 1 << 17:
        L = open(f, encoding="utf-8").read().splitlines()[-300:]; t = f + ".tmp"
        with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as s: s.write("\n".join(L) + "\n")
        os.replace(t, f)

def demandes(n=40):
    try: L = open(_f("demandes.jsonl"), encoding="utf-8").read().splitlines()[-n:]
    except OSError: return []
    R = []
    for l in reversed(L):
        try: R.append(json.loads(l))
        except ValueError: pass
    return R
