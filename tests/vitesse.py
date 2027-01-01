# OS XIII — GUSTAVE ne ralentit pas d'une version à l'autre (OP12). Le modèle est remplacé : on mesure ce que GUSTAVE ajoute autour de lui, ce qui ne dépend pas de la machine.
#   python3 tests/vitesse.py [CHEMINS DU CERVEAU] [--noter]
# Pour dix demandes ordinaires : combien de fois le modèle est appelé, combien de texte il doit lire, et le temps passé hors du modèle (rapporté à la vitesse de ce PC). Comparé à tests/vitesse.json.
# --noter enregistre les nouvelles valeurs : seulement quand une hausse est voulue, et en le disant dans le message d'envoi.
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
import hashlib
from xiii import cerveau as C, gustave as G, oreille as O, recherche as R, renfort as RF
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.path.splitext(os.path.basename(__file__))[0] + ".json"); rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, vitesse : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %s" % (plus,)), flush=True); ok or rates.append(quoi)
G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.bientot = lambda: False; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; O.veiller = lambda: None; RF.actives = lambda: []; G.regler(web="non", puissance_vue=1)
DEMANDES = ("Salut, ça va ?", "Pourquoi la mer est salée ?", "Explique-moi la profondeur de champ", "Donne-moi trois idées de court métrage", "Écris un mail pour décaler un rendez-vous", "Merci beaucoup", "Quel objectif pour un portrait ?", "Raconte-moi une histoire courte", "Traduis « bonne nuit » en anglais", "J'ai passé une mauvaise journée")
class Ecran:
    voix = False
    def __getattr__(s, n): return lambda *a, **k: None
vu = {"n": 0, "lu": 0, "t": 0.0}
def faux(url, messages, modele, cle="", outils=None, flux=None, arret=None, **k):
    t = time.perf_counter(); vu["n"] += 1; vu["lu"] += sum(len(str(m.get(x) or "")) for m in messages for x in ("content", "jour", "ton", "contexte", "suivi")) + (len(json.dumps(C.schemas(outils), ensure_ascii=False)) if outils else 0); r = {"role": "assistant", "content": '{"action": "discuter"}' if k.get("response_format") else "Voici une réponse claire et suffisante, écrite par le modèle pour cet essai."}; vu["t"] += time.perf_counter() - t; return r
C.appel = faux
def etalon():
    t = time.perf_counter(); x = b"x" * 1000
    for _ in range(60000): x = hashlib.sha256(x).digest() * 31
    return time.perf_counter() - t
def passer(petit):
    C.Dialogue.petit = lambda s: petit; vu.update(n=0, lu=0, t=0.0); T = []
    for _ in range(3):
        t = time.perf_counter(); avant = vu["t"]
        for q in DEMANDES: C.Dialogue(Ecran(), moteur=lambda: (G.API, "gustave", "")).demander(q)
        T.append(time.perf_counter() - t - vu["t"] + avant)
    return {"appels": round(vu["n"] / 30, 2), "lu": round(vu["lu"] / 30), "temps": round(min(T) / 10 / min(etalon() for _ in range(3)), 3)}, 1000 * min(T) / 10
N = {}
for k, petit in (("petit", True), ("grand", False)): N[k], ms = passer(petit); print("INFO       VITESSE %s : %s, soit %.0f ms par demande ici" % (k, N[k], ms))
if "--noter" in sys.argv: json.dump(N, open(REF, "w"), indent=1); print("noté"); os._exit(0)
try: A = json.load(open(REF))
except (OSError, ValueError): A = None
if not A: print("SAUTÉ     pas de mesure à comparer")
else:
    for k in N:
        nom = "avec un %s modèle" % k; dire(N[k]["appels"] <= A[k]["appels"] + .01, "pas un appel de plus %s" % nom, (A[k], N[k])); dire(N[k]["lu"] <= A[k]["lu"] * 1.05, "pas plus de texte à lire %s" % nom, "%d lettres, c'était %d. Chaque millier ajoute une à deux secondes sur un vieux PC." % (N[k]["lu"], A[k]["lu"])); dire(N[k]["temps"] <= max(A[k]["temps"] * 3, .5), "rien ne traîne autour du modèle, %s" % nom, (A[k], N[k]))
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
