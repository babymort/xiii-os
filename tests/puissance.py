# OS XIII — essais de la mesure de puissance de GUSTAVE (ID5) : python3 tests/puissance.py. Joué aussi sous Windows par la Suite XIII.
# Un faux moteur aux vitesses connues : on vérifie ce qui est prévu, proposé, et que rien ne change sans accord. Application développée par Matthieu Lamotte.
import http.server, json, os, sys, tempfile, threading, time
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME")]
ICI = sys.argv[1:] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]
sys.path[:0] = [x for x in ICI if os.path.isdir(x)] or ["/usr/lib/xiii"]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
from xiii import config
P = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P): config.partage = lambda n: os.path.join(P, n)
from xiii import gustave as G, moteurs as M, puissance as PU, reglages as R
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)

VIT = {"l": 60.0, "v": 9.0}; vu = []
class Moteur(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def rendre(self, d): b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.rendre([] if self.path == "/slots" else {"status": "ok"})
    def do_POST(self): vu.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); self.rendre({"timings": {"prompt_per_second": VIT["l"], "predicted_per_second": VIT["v"]}})
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Moteur); G.PORT = s.server_port; threading.Thread(target=s.serve_forever, daemon=True).start()
PC = {}; G.materiel = lambda: PC; G.serveur_llama = lambda *a: ""; carte = [False]; G.moteur_vulkan = lambda _e: carte[0]; chauffe = []; G.chauffer = lambda *a: chauffe.append(1)
def pc(ram, avx2=True, vram=0, gpu="", coeurs=4): PC.clear(); PC.update(ram=ram, avx2=avx2, vram=vram, gpu=gpu, coeurs=coeurs); carte[0] = vram > 0; G.ecrire_etat(puissance={}, vitesses={}); G.regler(puissance_vue=0, palier="auto")
def tourne(k): G.ecrire_etat(etape="pret", actif=k, nom=G.PAR_CLE[k][1], palier=k)

pc(7.6, avx2=False, coeurs=2); tourne("mini")
dire(PU.proposition() is None and PU.prevoir(G.PAR_CLE["leger"]) is None and PU.ideal() == "mini", "Sans mesure, rien n'est proposé et le choix d'après la mémoire tient")
G.ecrire_etat(etape="modele"); G.PRET = G.pret; G.pret = lambda: False
try: PU.mesurer(); dire(False, "Un modèle pas prêt")
except ValueError as e: dire("pas prêt" in str(e), "Un modèle pas prêt : une phrase claire", e)
G.pret = G.PRET; tourne("mini")

# un T420 : 2 cœurs, 8 Go, sans carte
VIT.update(l=24.0, v=6.5); d = PU.mesurer(); q = vu[-1]
dire(q["cache_prompt"] is False and q["ignore_eos"] and q["n_predict"] >= 64 and chauffe, "La mesure lit un texte neuf, puis remet les consignes en tête", q)
dire(PU.prevoir(G.PAR_CLE["mini"]) == (24.0, 6.5) and PU.prevoir(G.PAR_CLE["leger"])[1] < 3.2, "T420 : le petit modèle est mesuré, le suivant prévu deux fois plus lent", PU.prevoir(G.PAR_CLE["leger"]))
dire(PU.ideal() == "mini" and PU.proposition() is None, "T420 : il a déjà le bon modèle, on ne propose rien", PU.ideal())
x = {y["id"]: y for y in PU.panneau()["modeles"]}; dire(x["mini"]["ideal"] and not x["puissant"]["tient"] and "32 Go" in x["puissant"]["dit"] and "secondes" in x["leger"]["dit"], "Le tableau dit pourquoi, en mots de tous les jours", x)

# un portable récent sans carte : le 4B va bien, le 9B est lent
pc(15.5, coeurs=8); tourne("mini"); VIT.update(l=300.0, v=24.0); PU.mesurer(); p = PU.proposition()
dire(PU.ideal() == "leger" and p and p["id"] == "leger" and p["mieux"], "Portable récent : un modèle plus capable est proposé", (PU.ideal(), p)); dire(G.reglage().get("palier") == "auto", "Rien ne change sans accord")
PU.repondre(False); dire(PU.proposition() is None and G.reglage()["palier"] == "auto", "« Garder l'actuel » : on n'en reparle plus")
PU.mesurer(); PU.repondre(True); dire(G.reglage()["palier"] == "leger", "« Passer à » : le modèle est choisi", G.reglage())

# une tour de 32 Go sans carte : le grand modèle à experts y est plus vif que sa taille ne le dit
pc(31.2, coeurs=12); tourne("leger"); VIT.update(l=220.0, v=21.0); PU.mesurer(); a, b = PU.prevoir(G.PAR_CLE["standard"]), PU.prevoir(G.PAR_CLE["puissant"])
dire(PU.poids(G.PAR_CLE["puissant"]) < 4 and b[1] > a[1] and PU.ideal() == "puissant", "32 Go sans carte : le modèle à experts passe devant", (a, b, PU.ideal()))

# une carte de 8 Go : vite dessus, bien moins vite à côté
pc(15.5, vram=8, gpu="Carte", coeurs=8); tourne("leger"); VIT.update(l=2500.0, v=70.0); PU.mesurer(); a, b = PU.prevoir(G.PAR_CLE["standard"]), PU.prevoir(G.PAR_CLE["puissant"], dict(PC, ram=40))
dire(a[1] > 25 and PU.ideal() == "standard" and b[1] < a[1], "Carte de 8 Go : le 9B tient dessus ; ce qui déborde est prévu plus lent", (a, b, PU.ideal()))
tourne("standard"); dire(PU.proposition() is None, "Déjà le modèle idéal : rien à proposer")

# trop lent pour ce PC : on propose plus léger
pc(15.5, coeurs=4); tourne("standard"); VIT.update(l=14.0, v=2.4); PU.mesurer(); p = PU.proposition(); dire(p and not p["mieux"] and "plus vite" in p["dit"], "Un modèle qui rame : un plus vif est proposé", p)
dire(G.lent(G.PAR_CLE["standard"]) and G.guide("standard"), "Mesuré lent : GUSTAVE passe par les guides"); r = G.reglage().get("relance")
VIT.update(l=90.0, v=9.5); PU.mesurer(); dire(not G.lent(G.PAR_CLE["standard"]) and G.reglage().get("relance") != r, "Mesuré assez vif : il travaille sans les guides, et le moteur se règle en conséquence")
PC["ram"] = 31.2; dire(not PU.lue(), "Une barrette de mémoire ajoutée : la mesure est à refaire"); PC["ram"] = 15.5

pg = R.panneau("modele/puissance"); dire(pg["titre"] == "Puissance de ce PC" and pg["retour"] == "modele" and any("idéal" in l.get("nom", "") for l in pg["L"]), "La page « Puissance de ce PC »", pg)
passage = PU._passage; PU._passage = lambda *x: (time.sleep(.6), passage(*x))[1]; r = R.ordonner({"s": "modele/puissance", "f": "mesurer"}); dire(r["page"]["id"] == "modele/puissance" and r["page"]["suivre"], "Refaire la mesure depuis la page", r); time.sleep(1.5); dire(not R.panneau("modele/puissance")["suivre"], "Elle se termine")
r = R.ordonner({"s": "modele/puissance", "f": "palier:mini"}); dire(G.reglage()["palier"] == "mini" and "arrive" in r["dit"], "Choisir un modèle depuis la page", r)
print("Tout est bon" if not rates else "%d échec(s)" % len(rates)); sys.exit(bool(rates))
