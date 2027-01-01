# Clarté : ensembles, noms, recherche par action, menu, vue simple, réglages avancés, raccourcis à connaître, « Prêt à tourner ? », ASCII en couleurs.
# Usage : xvfb-run python3 tests/clarte.py [/usr/lib/xiii]      XIII_SKEL : dossier skel du dépôt (sinon /etc/skel)
import sys, os, json, types, tempfile, shutil, datetime
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii")
H = tempfile.mkdtemp(prefix="xiii-clarte-"); os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", XDG_DATA_HOME=H + "/.local/share", XDG_RUNTIME_DIR=os.environ.get("XDG_RUNTIME_DIR") or H)
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gio
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info and not ok else ""))
from xiii import config, apps, ensemble as EN, espaces as ES, trouver as T, metiers as ME, pages_index as PI, raccourcis as RA, ascii_vivant as AV, systeme as S
APPS = "/usr/share/applications/"

# --- ensembles et espaces
L = [i for e in EN.ENSEMBLES.values() for i, _o in e[3]]
dit(len(L) == len(set(L)) and all(os.path.exists(APPS + i + ".desktop") for i in L) and all(os.path.exists(APPS + EN.PRES + k + ".desktop") for k in EN.ENSEMBLES), "ensembles : %d outils réunis en %d fenêtres" % (len(L), len(EN.ENSEMBLES)))
sans = [i for i in L if i not in EN.ACTIONS and not ES.module_de(i)[0]]
dit(not sans, "chaque onglet a son outil", sans)
dit(all(i + ".desktop" in apps.CACHES for i in L) and not any(EN.PRES + k + ".desktop" in apps.CACHES for k in EN.ENSEMBLES), "les outils réunis sortent du menu, l'ensemble y reste")
dit(EN.remplacer(["xiii-notes.desktop", "a.desktop", "xiii-memos.desktop"]) == ["xiii-ensemble-notes.desktop", "a.desktop"], "épingles : l'ensemble remplace ses outils, sans double")
D = [(i, l) for e in ES.ESPACES.values() for _s, O in e[3] for t, i, l in O if t == "app"]
dit(all(os.path.exists(APPS + i + ".desktop") for i, _l in D), "espaces : aucun outil fantôme", [i for i, _l in D if not os.path.exists(APPS + i + ".desktop")])
noms = {}
for f in os.listdir(APPS):
    if f.startswith("xiii-") and not f.startswith(("xiii-suite-", "xiii-pack-")) and (a := apps.par_id(f)) and not a.get_nodisplay() and f not in apps.CACHES: noms.setdefault(a.get_display_name(), []).append(f)
dit(all(len(v) == 1 for v in noms.values()), "menu : %d applis XIII, un nom chacune" % len(noms), {k: v for k, v in noms.items() if len(v) > 1})
dit(not [n for n in noms if n.endswith(" XIII") and n not in ("Suite XIII", "Clé USB OS XIII")], "plus de « XIII » ajouté à chaque nom", [n for n in noms if n.endswith(" XIII")])

# --- recherche par action
T.S = types.SimpleNamespace(detacher=lambda c: None)
def un(q): r = T.chercher(q); return r[0][0] if r else ""
for q, v in (("vérifier une carte", "Vérifier une copie de rushes"), ("envoyer un rush", "Envoyer un rush ou un gros fichier par lien"), ("pc lent", "Mon PC est lent"), ("pas de son", "Pas de son"), ("copier carte", "Copier une carte ou un disque de rushes"), ("coffre", "Mots de passe"), ("bilan matériel", "Matériel du PC")):
    dit(un(q) == v, "« %s » mène à « %s »" % (q, v), un(q))
dit(not T.chercher("zzqq"), "une recherche sans rapport ne propose rien")
mauvais = [c for _t, _i, c, _m in T.ACTIONS if not shutil.which(c[0]) or (c[0] == "xiii-parametres" and c[2] not in PI.PAR_CLE) or (c[0] == "xiii-ensemble" and c[3] not in [i for i, _o in EN.ENSEMBLES[c[1]][3]])]
dit(not mauvais, "%d actions, toutes branchées" % len(T.ACTIONS), mauvais)

# --- menu : épingles
os.makedirs(H + "/.config/xiii", exist_ok=True)
def avec(**k): json.dump(k, open(config.FICHIER, "w")); return config.charger()
avant = ["xiii-parametres.desktop", "com.anthropic.Claude.desktop", "xiii-pilotes.desktop", "xiii-webcam.desktop"]
dit(avec(menu_epingles=avant)["menu_epingles"] == config.DEFAUTS["menu_epingles"] and len(config.DEFAUTS["menu_epingles"]) == 8, "menu d'origine jamais touché : les huit épingles du quotidien")
dit(avec(menu_epingles=["gimp.desktop", "xiii-notes.desktop"])["menu_epingles"] == ["gimp.desktop", "xiii-ensemble-notes.desktop"], "vos épingles restent, outils réunis compris")
dit(avec(rangement=True, menu_epingles=["xiii-parametres.desktop"])["menu_epingles"] == ["xiii-parametres.desktop"], "le rangement n'est fait qu'une fois")

# --- vue simple
from unittest.mock import MagicMock
try: gi.require_version("Gtk4LayerShell", "1.0")
except ValueError:
    vrai = gi.require_version; gi.require_version = lambda n, v: None if n == "Gtk4LayerShell" else vrai(n, v)
    import gi.repository; gi.repository.Gtk4LayerShell = sys.modules["gi.repository.Gtk4LayerShell"] = MagicMock()
c = {"vue": "simple", "metier": "bureau", "mode_bureau": "multicam"}
dit(ME.visible("gimp.desktop", c) and not ME.visible("xiii-blackmagic.desktop", c) and ME.visible("xiii-espace-documents.desktop", c) and ME.visible("xiii-espace-entretien.desktop", c), "vue simple : vos logiciels restent, la régie disparaît")
dit([m[0] for m in ME.modes(c)] == ["classique", "multicam"], "vue simple : le mode en cours reste proposé", [m[0] for m in ME.modes(c)])
dit(ME.visible("xiii-blackmagic.desktop", dict(c, vue="complete")) and all(e in ES.ESPACES for m in ME.METIERS.values() for e in m[3]), "vue complète : tout revient")

# --- Paramètres
K = set(PI.PAR_CLE); dit(PI.AVANCES <= K and set(PI.DANS) <= K and set(PI.REUNIES) <= K and not PI.AVANCES & set(PI.DANS), "réglages avancés et pages réunies existent")
vues = [p for p in PI.PAGES if p[3] and p[0] not in PI.DANS and p[0] not in PI.AVANCES and p[3] in {x[0] for x in PI.CATEGORIES}]
dit(len(vues) <= 50, "%d réglages visibles d'abord, sur %d pages" % (len(vues), len(PI.PAGES)))

import re, glob
mal = [os.path.basename(f) for f in glob.glob(os.path.dirname(EN.__file__) + "/*.py") if re.search(r"etat_vide\([^\n]*?, bouton\(", open(f, encoding="utf-8").read())]
dit(not mal, "écrans vides : le bouton est donné sous la forme (texte, icône, rappel)", mal)          # un widget à cette place faisait planter Diagnostic et Webcam

# --- raccourcis
RA.RC = RA.SKEL = (os.environ.get("XIII_SKEL") or "/etc/skel") + "/.config/labwc/rc.xml"
E = RA.essentiels(); dit(len(E) == 12, "douze raccourcis à connaître, tous réglés", len(E))
dit(not [s["texte"] for s in RA.lire() if s["texte"].startswith("Commande : xiii")], "chaque raccourci XIII a un nom", [s["texte"] for s in RA.lire() if s["texte"].startswith("Commande : xiii")])
dit(any(s["cle"] == "W-F1" for s in RA.lire()), "Super + F1 affiche l'aide")

# --- Prêt à tourner ?
from xiii import pret as PR
def M(p1=True, l1=900, deux=True): return types.SimpleNamespace(cible=lambda n=1: {"nom": "NAVETTE", "present": p1, "libre": l1 * PR.GO} if n == 1 else ({"nom": "SSD", "present": True, "libre": 900 * PR.GO} if deux else None))
cf = dict(config.charger(), backup_destination="/media/x", projet_actif="Clip", profil="tournage"); et = lambda R, t: next((x[0] for x in R if x[1] == t), None)
R = PR.controles(cf, M()); dit(et(R, "Disque des rushes") == PR.OK and et(R, "Deuxième copie") == PR.OK and et(R, "Projet") == PR.OK and et(R, "Profil Tournage") == PR.OK, "prêt : disques, projet et profil en vert")
R = PR.controles(cf, M(p1=False, deux=False)); dit(et(R, "Disque des rushes") == PR.KO and et(R, "Deuxième copie") == PR.VOIR and PR.verdict(R)[0] == PR.KO, "pas prêt : disque des rushes débranché")
dit(et(PR.controles(cf, M(l1=20)), "Disque des rushes") == PR.KO, "pas prêt : disque presque plein")
dit(all((b is None) or c for _e, _t, _x, b, c in R), "chaque point à voir a son bouton")

# --- ASCII en couleurs
ok = True
for nom, _t, _d, n, b in AV.SCENES:
    A, Z, Y = AV.DESSINS[nom](b, n, b), AV.DESSINS[nom](n - 1, n, b), AV.DESSINS[nom](b + 1, n, b); ecart = lambda p, q: sum(p.get(k) != q.get(k) for k in set(p) | set(q))
    ok &= len(A) > 60 and ecart(A, Z) <= 1.6 * max(1, ecart(A, Y)) + 40
dit(ok, "%d animations ASCII en couleurs, boucles sans saut" % len(AV.SCENES))
shutil.rmtree(H, True); print("%d OK, %d échec(s)" % tuple(N)); sys.exit(1 if N[1] else 0)
