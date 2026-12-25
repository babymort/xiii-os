# OS XIII — essais du retour en arrière de GUSTAVE (GA10), sans modèle : python3 tests/arriere.py [dossiers à charger]
# Application développée par Matthieu Lamotte.
import datetime, json, os, re, sys, tempfile, time
P = [a for a in sys.argv[1:] if a and not a.startswith("--")]; sys.stdout.reconfigure(encoding="utf-8")
H = tempfile.mkdtemp(prefix="retour-"); os.environ.update(HOME=H, USERPROFILE=H); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
from xiii import arriere as T, gustave as G, moteurs as M, competences as K, cerveau as C, majordome as MJ, modeles as MO
from xiii.francais import plat
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Revenir en arrière : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
G.notifier = lambda *a, **k: None; G.pret = lambda *a: True; G.ecrire_etat(actif="mini", ctx=6144); G.materiel = lambda: {"ram": 31, "avx2": True, "vram": 12, "gpu": "", "coeurs": 8}
G.regler(palier="mini", web="auto"); K.dossier(); dire(T.relever() == [] and T.points() == [], "au départ : rien à annuler"); dire(T.relever() == [] and T.points() == [], "sans changement, aucun point")
def fichiers(): return sorted(os.path.relpath(os.path.join(c, f), K.dossier()).replace(os.sep, "/") for c, _d, fs in os.walk(K.dossier()) for f in fs)
F0 = fichiers()

# --- chaque changement laisse un point
M.choisir("code", "coder-7b"); r = T.relever(); dire(r == ["Programmer : Qwen 2.5 Coder 7B"] and len(T.points()) == 1, "un modèle choisi", r)
i = K.ecrire("Mes devis", "Toujours en euros.", declencheurs="devis maison"); os.makedirs(K.dossier() + "/Trucs/references"); open(K.dossier() + "/Trucs/SKILL.md", "w", encoding="utf-8").write("---\nname: trucs\n---\n# Trucs\nBla"); open(K.dossier() + "/Trucs/references/a.md", "w").write("suite"); r = T.relever(); dire(sorted(r) == ["Compétence ajoutée : Mes devis", "Compétence ajoutée : Trucs"], "une compétence écrite, une autre déposée à la main", r)
F1 = fichiers(); K.basculer(i, False); K.toujours("cuisine", True); r = T.relever(); dire(any("éteinte" in x for x in r) and any("toujours active : cuisine" in x for x in r), "éteinte, ou toujours active", r)
x = next(y for y in K._deposees() if y["id"] == "trucs"); K.ecrire("", "---\nname: trucs\n---\n# Trucs\nAutre", i="trucs"); r = T.relever(); dire(r == ["Compétence modifiée : Trucs"], "modifiée", r)
G.regler(web="non", distance=True); dire(T.relever() == [], "les autres réglages ne comptent pas")
p = T.points(); dire(len(p) == 4 and p[0]["t"] >= p[-1]["t"] and all(y["dit"] for y in p), "quatre points, du plus récent au plus ancien", p)

# --- revenir
a = T.apercu(p[0]["id"]); dire(a == ["Compétence modifiée : Trucs"] and "Autre" in open(x["fichier"], encoding="utf-8").read(), "ce qui va changer se lit avant, et rien n'a bougé", a)
T.revenir(p[0]["id"]); dire("Bla" in open(x["fichier"], encoding="utf-8").read() and len(T.points()) == 5 and "Retour en arrière" in T.points()[0]["dit"][0], "un fichier modifié retrouve son texte", T.points()[0])
r = T.revenir(p[3]["id"]); dire(fichiers() == F0 and M.choisi("code") == "" and not K._etat().get("toujours") and G.reglage()["web"] == "non" and G.reglage()["distance"] is True, "tout au début : modèle, compétences et réglages partis ; le reste intact", (r, fichiers(), G.reglage()))
T.revenir(T.points()[0]["id"]); dire(fichiers() == F1 and M.choisi("code") == "coder-7b" and "Bla" in open(x["fichier"], encoding="utf-8").read() and "cuisine" in K._etat()["toujours"], "et le retour lui-même s'annule : rien n'est perdu", (fichiers(), K._etat()))
T.revenir(p[3]["id"], "moteurs"); dire(M.choisi("code") == "" and fichiers() == F1, "seulement les modèles"); T.revenir(p[3]["id"], "competences"); dire(fichiers() == F0, "seulement les compétences")
dire("n'existe plus" in leve(T.apercu, "1234567890123") and "n'existe plus" in leve(T.revenir, "../../x") and "inconnue" in leve(T.revenir, p[3]["id"], "autre"), "point inconnu : refusé"); dire(T.revenir(T.points()[0]["id"]) is not None and T.relever() == [], "après un retour, pas de faux changement")

# --- « comme hier »
import shutil; shutil.rmtree(T._d()); G.regler(palier="mini", melange={}); T.relever(); J = datetime.date.today(); minuit = datetime.datetime.combine(J, datetime.time()).timestamp()
def le(t, f): f(); T.relever(); n = T._points()[-1]; os.rename(T._d("points", n + ".json"), T._d("points", "%d.json" % (t * 1000)))
le(minuit - 3 * 86400 + 3600, lambda: M.choisir("code", "coder-7b")); le(minuit - 86400 + 3600, lambda: M.choisir("code", "devstral-24b")); le(minuit + 60, lambda: M.choisir("code", "coder-14b")); le(minuit + 120, lambda: M.choisir("ecrire", "gemma-12b"))
Q = {"hier": "devstral-24b", "avant-hier": "coder-7b", "il y a 3 jours": "coder-7b", "il y a quatre jours": "", "la semaine derniere": ""}
r = {q: (lambda i: (json.load(open(T._d("points", i + ".json"), encoding="utf-8"))["reglages"].get("melange") or {}).get("code", ""))(T.avant(T.quand(q))) for q in Q}; dire(r == Q, "hier, avant-hier, il y a trois jours, la semaine dernière", r)
dire(T.quand("lundi") < J and (J - T.quand("lundi")).days <= 7 and T.quand("lundi").weekday() == 0 and T.quand("bonjour") is None, "un jour de la semaine : le dernier passé")
O = ["remets gustave comme hier", "remets-toi comme hier", "annule le dernier changement de modele", "redeviens comme avant", "reviens comme tu etais lundi", "restaure tes competences"]; N = ["annule", "annule ca", "remets le son", "remets le fichier dans documents", "reviens au debut de la video", "tu te souviens d'hier ?", "annule mon rendez-vous de lundi", "raconte-moi le match d'hier"]
dire(all(T.DEMANDE.search(plat(q)) for q in O) and not any(T.DEMANDE.search(plat(q)) for q in N), "reconnu en français, sans se tromper de demande", ([q for q in O if not T.DEMANDE.search(plat(q))], [q for q in N if T.DEMANDE.search(plat(q))]))
class E:
    def __init__(s, oui=True): s.dits, s.ac, s.oui = [], [], oui
    def __getattr__(s, n): return lambda *a: None
    def reponse(s, t): s.dits.append(t)
    def autoriser(s, t): s.ac.append(t); return s.oui
MJ.Majordome.modele = lambda s, c, m, flux=True, **k: '{"action": "discuter"}' if c is MJ.CLASSER else "Réponse."
def conv(q, oui=True): e = E(oui); C.Dialogue(e, moteur=lambda u="chat": (G.API, "gustave", "")).demander(q); return e
e = conv("remets GUSTAVE comme hier", False); dire(len(e.ac) == 1 and "Devstral" in e.ac[0] and M.choisi("code") == "coder-14b", "« remets GUSTAVE comme hier » : il montre ce qui change et attend l'accord", (e.ac, e.dits))
e = conv("remets GUSTAVE comme hier"); dire(M.choisi("code") == "devstral-24b" and M.choisi("ecrire") == "" and "remis" in e.dits[0], "accord donné : c'est fait", e.dits); e = conv("annule le dernier changement de modèle"); dire(M.choisi("code") == "coder-14b", "« annule le dernier changement de modèle »", (e.dits, M.melange()))
shutil.rmtree(T._d()); T.relever(); e = conv("remets GUSTAVE comme hier"); dire("Rien n'a changé" in e.dits[0] and not e.ac, "rien à remettre : dit simplement", e.dits)

# --- la place
T.GARDES = 5
for k in range(9): M.renommer("n%d" % k); G.regler(images="soigne" if k % 2 else "rapide"); K.ecrire("C%d" % k, "texte %d" % k); T.relever(); time.sleep(.002)
n = len(os.listdir(T._d("objets"))); dire(5 <= len(T.points()) <= 6 and not [h for x in T._points() for h in T._json(T._d("points", x + ".json"), {})["fichiers"].values() if not os.path.exists(T._d("objets", h))], "les vieux points s'effacent, jamais ce dont un autre a besoin", (len(T.points()), n))
os.name != "nt" and dire(os.stat(T._d("dernier.json")).st_mode & 0o77 == 0, "lisible par ce compte seulement")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.exit(bool(rates))
