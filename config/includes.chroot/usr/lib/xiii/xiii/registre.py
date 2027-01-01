# OS XIII — le registre de GUSTAVE : ce qu'il a le droit de faire, ce qu'il a fait, et de quoi le défaire.
#   executer() est le seul chemin vers ses outils : lecture seule et dossiers interdits d'abord, accord ensuite, action, puis une ligne dans le journal.
#   Pendant l'action, les outils disent par trace() ce qu'ils ont changé ; annuler() s'en sert pour revenir en arrière.
# Journal : ~/.local/share/xiii/gustave/journal.jsonl (une ligne par action, on ajoute sans jamais réécrire ; 600 lignes gardées) ;
# copies des fichiers remplacés : ~/.local/share/xiii/gustave/avant/. GUSTAVE › Réglages › Droits et journal montre tout.
# Application développée par Matthieu Lamotte.
import os, re, json, time, shutil, hashlib, threading, uuid
from . import gustave as G

GARDEES, COPIE_MAXI = 600, 5 << 20
ECRIT = {"creer_page", "creer_image", "retoucher_image", "agrandir_image", "creer_video", "animer_image", "capture_ecran", "modifier_code", "ecrire_programme", "envoyer_a_la_carte", "remettre", "recuperer", "annuler_action", "arreter_programme"}      # modifient quelque chose sans demander d'accord
CHEMINS = ("fichier", "dossier", "source", "destination", "cible", "chemins")
_ici = threading.local(); _verrou = threading.Lock()

def dossier(): return G.DOSSIER
def fichier(): return os.path.join(dossier(), "journal.jsonl")

# --- droits
def lecture_seule(): return bool(G.reglage().get("lecture_seule"))
def interdits(): return [os.path.realpath(os.path.expanduser(d)) for d in G.reglage().get("interdits") or []]
def interdire(d):
    d = os.path.realpath(os.path.expanduser(d))
    if d in (os.path.realpath(os.path.expanduser("~")), "/"): raise ValueError("ton dossier personnel entier ne peut pas être interdit : choisis la lecture seule")
    L = interdits(); G.regler(interdits=L + [d] if d not in L else L)
def permettre(d): G.regler(interdits=[x for x in interdits() if x != os.path.realpath(os.path.expanduser(d))])
def interdit(p, L=None):
    """Vrai si ce chemin est un dossier interdit, ou dedans (liens suivis)."""
    p = os.path.realpath(p) + "/"; return any(p.startswith(d + "/") for d in (interdits() if L is None else L))

# ce qu'un outil vient de créer et qui se montre dans la conversation
MONTRE = re.compile(r"(?:Image créée|Vidéo créée|Capture enregistrée)(?: \([^)\n]*\))? : (.+\.(?:png|jpe?g|webp|mp4|avi))$", re.I)
def modifie(o): return bool(o[3]) or o[0] in ECRIT
def refus(o, args):
    """Pourquoi cette action est impossible, ou « »."""
    from .accords import arrete
    if (modifie(o) or o[0] == "ouvrir") and arrete(): return "tout est arrêté, je ne touche à rien. Pour reprendre : GUSTAVE, bouton « Reprendre »"
    if modifie(o) and lecture_seule(): return "je suis en lecture seule, je n'ai rien changé. Dis « tu peux modifier » pour me redonner la main"
    L = interdits()
    if not L: return ""
    from .outils_gustave import chemin
    P = [chemin(str(x)) for k in CHEMINS for x in (args.get(k) if isinstance(args.get(k), (list, tuple)) else [args.get(k)]) if x and "://" not in str(x)]
    P += [y for x in args.get("paires") or [] for y in x]
    for p in P:
        if interdit(p, L): return "ce dossier m'est interdit (GUSTAVE › Réglages › Droits et journal)"
        if modifie(o) and o[0] not in ("ecrire_fichier", "creer_dossier") and any((d + "/").startswith(os.path.realpath(p).rstrip("/") + "/") for d in L) and "destination" not in [k for k in CHEMINS if args.get(k) and chemin(str(args[k])) == p]: return "%s contient un dossier qui m'est interdit" % os.path.basename(p.rstrip("/"))
    return ""

# --- journal
def trace(genre, *valeurs):
    """Appelé par un outil : ce qu'il vient de changer. genre : deplace [(avant, après)] [dossiers créés], cree [chemins], dossier chemin, ecrit chemin copie empreinte, corbeille [chemins], fiche quoi projet id avant, reglage nom avant, souvenirs [ajoutés] [retirés], programme id avant."""
    if getattr(_ici, "T", None) is not None: _ici.T.append([genre, *valeurs])

def empreinte(p):
    try:
        with open(p, "rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()
    except OSError: return ""

def copie_avant(p):
    """Copie d'un fichier sur le point d'être remplacé ; « » s'il n'existe pas ou s'il est trop gros."""
    if not os.path.isfile(p) or os.path.getsize(p) > COPIE_MAXI: return ""
    d = os.path.join(dossier(), "avant"); os.makedirs(d, mode=0o700, exist_ok=True); c = os.path.join(d, uuid.uuid4().hex[:12]); shutil.copy2(p, c); os.chmod(c, 0o600); return c

def _ajouter(l):
    with _verrou:
        f = fichier(); os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as s: s.write(json.dumps(l, ensure_ascii=False) + "\n")
        if os.path.getsize(f) > 1 << 20 or l.get("id", "").endswith("0"): _menage()

def _lignes():
    try: L = open(fichier(), encoding="utf-8", errors="replace").read().splitlines()
    except OSError: return []
    R = []
    for l in L:
        try: R.append(json.loads(l))
        except ValueError: pass
    return R

def _menage():
    L = _lignes()
    if len(L) > GARDEES * 1.5:
        L = L[-GARDEES:]; t = fichier() + ".tmp"
        with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as s: s.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in L))
        os.replace(t, fichier())
    utiles = {os.path.basename(v[2]) for x in L for v in x.get("trace") or [] if v[0] == "ecrit" and v[2]}; d = os.path.join(dossier(), "avant")
    for x in os.listdir(d) if os.path.isdir(d) else []:
        if x not in utiles and time.time() - os.path.getmtime(os.path.join(d, x)) > 60: os.remove(os.path.join(d, x))

def lire(lectures=False, n=200):
    """Les actions, la plus récente d'abord : [{id, t, outil, phrase, res, etat, lot, trace, modifie, annule}]."""
    A, D = [], set()
    for x in _lignes():
        if "annule" in x: D.add(x["annule"])
        elif "id" in x: A.append(x)
    return [dict(x, annule=x["id"] in D) for x in reversed(A) if lectures or x.get("modifie") or x.get("outil") == "grande_ia"][:n]        # ce qui est parti chez une grande IA se voit toujours

def vider():
    shutil.rmtree(os.path.join(dossier(), "avant"), ignore_errors=True)
    if os.path.exists(fichier()): os.remove(fichier())

def executer(o, args, phrase, demander=None, avant=None, lot=""):
    """Rend (résultat, identifiant si l'action peut s'annuler). Résultat None : l'utilisateur a refusé."""
    l = {"id": uuid.uuid4().hex[:10], "t": round(time.time()), "outil": o[0], "phrase": phrase[:300], "lot": lot, "modifie": modifie(o)}; b = refus(o, args)
    if b: _ajouter(dict(l, etat="bloque", res=b, modifie=True)); return "Erreur : " + b, None
    if demander and not demander(phrase): _ajouter(dict(l, etat="refuse", res="")); return None, None
    if avant: avant(phrase)
    vieux = getattr(_ici, "T", None); _ici.T = T = []
    try: r = str(o[4](**args))
    except Exception as e: r = "Erreur : %s" % e
    finally: _ici.T = vieux
    _ajouter(dict(l, etat="rate" if re.match(r"Erreur|Échec", r) else "fait", res=r[:300] if modifie(o) else "", trace=T)); return r, l["id"] if T else None

# --- retour en arrière
def annulable(x): return bool(x.get("trace")) and not x.get("annule") and x.get("etat") == "fait"

def annuler(ids):
    """Défait ces actions, la dernière d'abord. Rend la phrase qui dit ce qui s'est passé."""
    P = {x["id"]: x for x in lire(n=GARDEES * 2)}; R = []; B = []
    for i in reversed(ids):
        x = P.get(i)
        if not x or not annulable(x): continue
        ok = True
        for v in reversed(x["trace"]):
            try: r = _defaire(*v)
            except Exception as e: r = "Erreur : %s" % e
            if r.startswith("Erreur"): ok = False; B.append(r[9:])
            else: R.append(r)
        if ok: _ajouter({"annule": i, "t": round(time.time())})
    R = list(dict.fromkeys(x for x in R if x))
    if not R and not B: return "Erreur : il n'y a rien à annuler"
    return ("Erreur : " if not R else "C'est annulé : ") + " ; ".join(R + B)

def dernier_lot():
    """Les actions de la dernière demande qu'on peut annuler."""
    L = [x for x in lire(n=60) if annulable(x) and not x.get("auteur")]; return [x["id"] for x in reversed(L) if x["lot"] == L[0]["lot"]] if L else []

def _defaire(genre, *v):
    from . import outils_gustave as O, francais as F
    if genre == "deplace":
        r = O.o_remettre([tuple(x) for x in v[0]], v[1]); return r if r.startswith("Erreur") else "%s à %s place d'avant" % (F.pluriel(len(v[0]), "fichier remis"), "sa" if len(v[0]) == 1 else "leur")
    if genre == "corbeille":
        r = O.o_recuperer(v[0]); return r if r.startswith("Erreur") else "%s sorti%s de la corbeille" % (F.liste(["**%s**" % os.path.basename(x) for x in v[0][:4]]), "s" if len(v[0]) > 1 else "")
    if genre == "dossier":
        if not os.path.isdir(v[0]): return ""
        if os.listdir(v[0]): return "Erreur : le dossier %s n'est plus vide, je le laisse" % F.court(v[0])
        os.rmdir(v[0]); return "dossier **%s** retiré" % os.path.basename(v[0])
    if genre == "cree":
        L = [p for p in v[0] if os.path.exists(p)]
        if not L: return ""
        r = O.o_corbeille(L); return "%s à la corbeille" % F.liste(["**%s**" % os.path.basename(p) for p in L[:4]]) if r.startswith("Mis") else "Erreur : " + r
    if genre == "ecrit":
        p, c, e = v
        if empreinte(p) != e: return "Erreur : **%s** a changé depuis, je n'y touche pas" % os.path.basename(p)
        if not c: r = O.o_corbeille([p]); return "**%s** à la corbeille" % os.path.basename(p) if r.startswith("Mis") else "Erreur : " + r
        if c == "trop gros" or not os.path.exists(c): return "Erreur : je n'ai pas gardé l'ancienne version de %s" % os.path.basename(p)
        shutil.copyfile(c, p); return "**%s** comme avant" % os.path.basename(p)
    if genre == "fiche":
        quoi, projet, i, avant = v; nom = {"taches": "tâche", "memos": "mémo", "agenda": "rendez-vous"}[quoi]
        if quoi == "agenda":
            from . import agenda_donnees as AG
            L = AG.locaux()
        else:
            from .studio_donnees import Donnees
            d = Donnees(projet); L = getattr(d, quoi)()
        k = next((n for n, x in enumerate(L) if x.get("id") == i), None); t = (avant or (L[k] if k is not None else {})).get("titre", "")
        if avant is None:
            if k is None: return ""
            del L[k]
        elif k is None: L.append(avant)
        else: L[k] = avant
        AG.sauver(L) if quoi == "agenda" else d.ecrire(quoi); return "%s « %s » %s" % (nom, t, {"taches": "retirée", "memos": "retiré", "agenda": "retiré"}[quoi] if avant is None else "comme avant")
    if genre == "reglage": O.o_reglage(v[0], v[1]); return "%s comme avant" % {"theme": "thème", "ne_pas_deranger": "Ne pas déranger", "luminosite": "luminosité"}.get(v[0], v[0])
    if genre == "souvenirs":
        from . import souvenirs as M
        a, r = [[tuple(x) for x in y] for y in v]; M.ecrire([x for x in M.lire() if x not in a] + [x for x in r if x not in M.lire()]); return "mémoire comme avant"
    if genre == "programme":
        from . import programmes as P
        P.remettre(v[1]) if v[1] else P.retirer(v[0]); return "tâche programmée %s" % ("comme avant" if v[1] else "retirée")
    return "Erreur : je ne sais pas défaire ça"
