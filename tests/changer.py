# OS XIII — changer de modèle avec de vrais modèles et le vrai moteur : GUSTAVE répond toujours, pendant et après.
#   python3 tests/changer.py --reel        (joué par « Épreuve de GUSTAVE » ; télécharge environ 5 Go)
# Application développée par Matthieu Lamotte.
import os, re, subprocess, sys, tempfile, time
if "--reel" not in sys.argv: print("Rien à faire sans --reel"); sys.exit(0)
H = os.environ.get("MODELES") or tempfile.mkdtemp(prefix="changer-"); os.environ.update(HOME=H); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME")]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path.insert(0, L); sys.dont_write_bytecode = True
from xiii import cerveau as C, emprunt as EM, gustave as G, page_locale as PL
rates = []
def dire(ok, t, *plus): print(("OK        " if ok else "ÉCHEC     ") + t, *(plus if not ok else ()), flush=True); ok or rates.append(t)
class Ecran:
    def __init__(self): self.R, self.E = [], []
    def reponse(self, t): self.R.append(t)
    def etat(self, t): self.E.append(t)
    def autoriser(self, *_a): return False
    def __getattr__(self, _n): return lambda *_a, **_k: None
def demander(q, attendu, titre):
    e = Ecran(); d = C.Dialogue(e); t = time.time()
    try: d.demander(q)
    except Exception as x: e.R.append("panne : %s" % x)
    r = " ".join(e.R); dire(bool(re.search(attendu, r, re.I)), "%s : « %s » en %.0f s, par %s" % (titre, re.sub(r"\s+", " ", r)[:90], time.time() - t, G.lire_etat().get("nom")), e.E[-3:])
def attendre(f, s):
    fin = time.time() + s
    while time.time() < fin:
        if f(): return True
        time.sleep(.3)
    return False
G.regler(palier="essai", web="non", emprunter=False); s = subprocess.Popen([sys.executable, "-c", "import sys; sys.path.insert(0, %r); from xiii import gustave as G; G.servir()" % L])
try:
    pret = lambda k: lambda: G.lire_etat().get("actif") == k and G.lire_etat().get("etape") == "pret"
    dire(attendre(pret("essai"), 600), "premier modèle prêt", G.lire_etat())
    dire(bool(PL.port_ouvert()), "la page de GUSTAVE est ouverte par le service")
    G.regler(palier="mini"); demander("Quelle est la capitale de l'Italie ?", r"^(?!panne)[^.]*\w{3}", "pendant le téléchargement du suivant")          # le modèle d'essai (0,6 B) ne sait pas sa géographie : on vérifie qu'il répond
    dire(attendre(pret("mini"), 900), "deuxième modèle prêt", G.lire_etat()); demander("Quelle est la capitale de l'Italie ?", "rome", "après le premier changement")
    from xiii import puissance as PU
    PU.mesurer(); prevu = PU.prevoir(G.PAR_CLE["leger"]); print("mesure du petit modèle :", G.lire_etat()["puissance"]["vus"], ", prévu pour le suivant :", prevu, ", idéal :", PU.ideal(), flush=True)
    G.regler(palier="leger"); attendre(G.bientot, 900); demander("Quelle est la capitale de l'Espagne ?", "madrid", "posée pendant le démarrage du suivant"); dire(attendre(pret("leger"), 600), "troisième modèle prêt", G.lire_etat())
    PU.mesurer(); vrai = G.lire_etat()["puissance"]["vus"]["leger"]; dire(all(.55 < a / b < 1.8 for a, b in zip(prevu, vrai)), "la vitesse prévue pour ce modèle est la bonne : prévu %s, mesuré %s" % (prevu, vrai))
    f = G.modele_local(G.PAR_CLE["standard"]); open(f, "wb").write(b"GGUF" + os.urandom(200000)); G.regler(palier="standard"); ok = attendre(lambda: "pas démarré" in G.lire_etat().get("refus", ""), 300) and attendre(pret("leger"), 300)
    dire(ok, "un fichier abîmé est écarté, le modèle d'avant revient : " + G.message_etat(), G.lire_etat()); demander("Quelle est la capitale du Portugal ?", "lisbonne", "après le modèle abîmé"); os.remove(f)
    G.regler(palier="mini"); demander("Combien font 6 fois 7 ?", "42", "retour au petit, question posée aussitôt"); dire(attendre(pret("mini"), 300), "retour au deuxième modèle", G.lire_etat())
finally: s.terminate(); s.wait(20)
print("Tout est bon." if not rates else "%d échec(s)" % len(rates)); sys.exit(bool(rates))
