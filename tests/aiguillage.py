# OS XIII — essais du choix entre GUSTAVE et Claude (ID1, EQ) : qui prend une question, et la jauge de la limite. La liste entière est essayée dans equipe.py. python3 tests/aiguillage.py. Joué aussi sous Windows par la Suite XIII. Aucune IA n'est appelée.
# Application développée par Matthieu Lamotte.
import json, os, sys, tempfile, time
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
ICI = sys.argv[1:] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]
sys.path[:0] = [x for x in ICI if os.path.isdir(x)] or ["/usr/lib/xiii"]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
from xiii import config
P = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P): config.partage = lambda n: os.path.join(P, n)
from xiii import aiguillage as AG, avec_claude as AC, cerveau as C, competences as K, equipe as EQ, fils, gustave as G, majordome as MJ, renfort as RF
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.notifier = lambda *a: None; G.pret = lambda: True; G.materiel = lambda: {"ram": 31.0, "avx2": True, "vram": 0, "gpu": "", "coeurs": 8}; RF.programme = lambda k: "/x" if k == "claude" else None; G.regler(renfort_ia=["claude"], effort="auto", web="non", renfort_plafond=0)
def modele(k): G.ecrire_etat(actif=k, etape="pret", nom=k)
u = lambda t: {"role": "user", "content": t}; a = lambda t, **k: dict({"role": "assistant", "content": t}, **k)
class E:
    voix = False
    def __init__(self, ok=True): self.R, self.O, self.A, self.ok = [], [], [], ok
    def reponse(self, t): self.R.append(t)
    def outil(self, t): self.O.append(t)
    def autoriser(self, t): self.A.append(t); return self.ok
    def __getattr__(self, _n): return lambda *a, **k: None
def dial(*M): e = E(); d = C.Dialogue(e); d.avec = "auto"; d.messages += list(M); return e, d
vrai_confier = EQ._confier
def qui(q, *M, ok=False):
    """(« ici » ou l'IA, ce qui est dit, le modèle de Claude, les cartes montrées)"""
    e, d = dial(*M); e.ok = ok; d.messages.append(u(q)); pris = []; EQ._confier = lambda d, k, b, _t: pris.append((k, b["raison"], EQ.modele_pour(d, b), e.A)) or "R"
    try: EQ.mener(d, q)
    finally: EQ._confier = vrai_confier
    return pris[0] if pris else ("ici", " ".join(e.O), "", e.A)

ICI_ = """Bonjour !
Merci beaucoup
Quelle heure est-il ?
Ouvre Firefox
Monte le son
Range mon dossier Téléchargements par type de fichier
Renomme les vidéos du dossier Rushes avec la date
Ajoute un rendez-vous avec le loueur demain à 14 h
Rappelle-moi d'appeler le régisseur à 18 h
Quels sont mes rendez-vous de la semaine prochaine ?
Cherche le devis de Lyon dans mes documents
Combien font 18 % de 240 ?
Quelle est la capitale du Portugal ?
Traduis « bonne nuit » en anglais
Corrige : je suis aller au marché
Mets le PC en veille dans une heure
Retiens que ma caméra est une FX6
Supprime les doublons de mes photos de vacances
Je suis stressé par ce tournage, j'arrive plus à dormir
Vérifie les fautes de ma note d'intention
Installe Blender
Convertis ces rushes en ProRes""".splitlines()
CLAUDE = """Compare la location et l'achat d'une caméra à 6 000 euros pour 40 jours de tournage par an
Écris le synopsis d'un court métrage de science-fiction qui se passe dans un phare, avec un retournement à la fin
Analyse ce contrat de cession de droits et dis-moi ce qui pourrait me poser problème
Écris un script Python qui synchronise deux dossiers et garde trois versions de chaque fichier
Quelle est la meilleure stratégie pour lancer une chaîne YouTube de fiction sans budget ?
Explique-moi pourquoi ce code plante : for i in range(4): print(L[i])
Programme un Arduino pour qu'il allume une led tally quand le vMix passe en direct
Ajoute une fonction au script Python qui trie les fichiers par date de tournage
Construis un plan de financement détaillé pour un documentaire de 52 minutes""".splitlines()
for k in ("mini", "leger"):
    modele(k); mal = [q for q in ICI_ if qui(q)[0] != "ici"]; dire(not mal, "Petit modèle (%s) : %d demandes de tous les jours restent sur le PC" % (k, len(ICI_)), mal); mal = [q for q in CLAUDE if qui(q)[0] != "claude"]; dire(not mal, "et %d demandes difficiles partent chez Claude" % len(CLAUDE), mal)
modele("standard"); mal = [q for q in ICI_ if qui(q)[0] != "ici"] + [q for q in CLAUDE if qui(q)[0] != "claude"]; vagues = "Pourquoi le ciel devient-il rouge au coucher du soleil en hiver ?"
G.ecrire_etat(puissance={}); dire(not mal, "Modèle de taille moyenne : les mêmes", mal)
from xiii import puissance as PU
PU.lue = lambda: {}; modele("mini"); x = qui(vagues); dire(x[0] == "claude" and x[2] == "sonnet", "Question moyenne et petit modèle : Claude, avec son modèle économe", x); dire(qui(CLAUDE[1])[2] == "opus", "Question difficile : le modèle choisi dans les réglages", qui(CLAUDE[1]))
G.lent = lambda p, m=None: False; modele("standard"); dire(qui(vagues)[0] == "ici", "La même question avec un modèle capable : elle reste ici"); modele("puissant"); dire(qui(CLAUDE[0])[0] == "ici" and qui("Réfléchis à fond : " + CLAUDE[0])[0] == "claude", "Modèle expert : seulement si tu veux le maximum", qui(CLAUDE[0])); modele("mini")

x = qui("Analyse mon relevé de banque et dis-moi où je peux faire des économies"); dire(x[0] == "ici" and "personnelle" in x[3][0], "Une question personnelle ne part pas sans un oui", x); x = qui("Quel est le numéro de téléphone de mon médecin ?"); dire(x[0] == "ici", "Même simple", x)
x = qui("Et la fin, tu peux la rendre plus sombre ?", u(CLAUDE[1]), a("Un phare…", renfort="claude")); dire(x[0] == "claude" and "suite" in x[1], "La suite d'une réponse de Claude lui revient", x)
x = qui("Ouvre le dossier Rushes", u(CLAUDE[1]), a("Un phare…", renfort="claude")); dire(x[0] == "ici", "Une action, elle, reste à GUSTAVE", x)
x = qui("Non, c'est pas ça", u("Quel objectif pour un portrait ?"), a("Un 24 mm.")); dire(x[0] == "claude" and x[1], "« C'est pas ça » après GUSTAVE : Claude reprend", x); x = qui("Non, c'est pas ça", u("Quel objectif ?"), a("Un 85 mm.", renfort="claude")); dire(x[0] != "claude" or x[1], "Après Claude : sa suite", x)
K.ecrire("Comparer achat et location", "1. Calcule le coût par jour.\n2. Compare au prix de location.", "Choisir entre louer et acheter du matériel de tournage", "location et l'achat, louer ou acheter", "apprise"); x = qui(CLAUDE[0]); dire(x[0] == "ici", "Ce qu'il a déjà appris de Claude, GUSTAVE le fait seul", x)

# --- la jauge
n = time.time(); dire(AG.jauge() == [] and AG.tension() == 0, "Sans réponse de Claude, pas de jauge inventée")
def lim(p5, r5, p7, r7, ms=1): RF._jauger({"status": "allowed", "unifiedWindows": {"five_hour": {"utilization": p5, "resetsAt": (n + r5) * ms}, "seven_day": {"utilization": p7, "resetsAt": (n + r7) * ms}, "seven_day_overage_included": {"utilization": .9, "resetsAt": n}}})
lim(.34, 9000, .12, 500000); J = AG.jauge(); dire([(x["nom"], x["part"]) for x in J] == [("Cette session", .34), ("Cette semaine", .12)] and J[0]["revient"] and AG.tension() == 0, "La jauge montre la session et la semaine", J)
lim(.34, 9000, .12, 500000, 1000); dire(abs(RF.limites()["five_hour"]["reset"] - n - 9000) < 2, "Heure donnée en millièmes : comprise aussi")
q = CLAUDE[1]; lim(.45, 14000, .1, 500000); dire(AG.tension() == 1 and qui(vagues)[0] == "ici" and qui(q)[0] == "claude", "Ça file : les questions moyennes restent ici, les difficiles partent encore", (AG.tension(), qui(q)))
lim(.7, 15000, .1, 500000); dire(AG.tension() == 2 and qui(q)[0] == "ici" and qui("Réfléchis à fond : " + q)[0] == "claude", "Ça file vraiment : seulement si tu demandes le maximum", (AG.tension(), qui(q)))
lim(.1, 9000, .82, 200000); x = qui("Réfléchis à fond : " + q); dire(x[0] == "ici" and "82 %" in x[3][0], "Au-delà de 80 % : il demande toujours avant d'envoyer", x); dire(qui("Réfléchis à fond : " + q, ok=True)[0] == "claude", "et un oui suffit"); RF.ordonner("regler", "reserve", 95); dire(AG.tension() < 3 and qui("Réfléchis à fond : " + q)[0] == "claude", "La réserve se règle"); RF.ordonner("regler", "reserve", 80)
try: RF.ordonner("regler", "reserve", 3); dire(False, "Réserve farfelue")
except ValueError: dire(True, "Une réserve farfelue est refusée")
RF._jauger({"status": "allowed_warning", "rateLimitType": "five_hour", "utilization": .91, "resetsAt": n - 5}); dire(AG.jauge()[0]["part"] == 0, "Une session refermée repart de zéro", AG.jauge()); RF._jauger({"status": "allowed", "unifiedWindows": "?"}); RF._jauger({"unifiedWindows": {"five_hour": {"utilization": "a"}}}); lim(.1, 9000, .1, 500000)
dire(RF.panneau()["reserve"] == 80 and len(RF.panneau()["jauge"]) == 2 and fils.etat()["jauge"], "Les réglages et la page la reçoivent")
G.regler(renfort_plafond=10); [RF._noter("claude") for _ in range(10)]; x = qui(q); dire(x[0] == "ici" and "plafond" in x[1], "Le plafond de questions par jour compte aussi", x); G.regler(renfort_plafond=0)

# --- dans une vraie conversation
recu = []; REP = ["Réponse de Claude."]
def converser(d, texte, ch=None): recu.append((texte, d.modele_claude, d.messages[-1]["content"])); d.renfort = "claude"; return REP[0], ""
AC.converser = converser; local = ["Réponse de GUSTAVE."]; G.guide = lambda k: False; C.Dialogue.tour = lambda s: {"role": "assistant", "content": local[0]}; modele("leger")
e, d = dial(); d.demander(q); dire(e.R == ["Réponse de Claude."] and recu[-1][1] == "opus" and any("Claude Opus répond" in x for x in e.O), "Auto : la question difficile part, et la personne le voit", (e.R, e.O)); d.demander("Quelle heure est-il ?"); dire(len(recu) == 1, "La simple reste")
e, d = dial(); local[0] = "Je ne sais pas, je n'ai pas cette information."; d.demander("Qui a composé la musique de ce film ?"); dire(e.R == ["Réponse de Claude."] and [m["role"] for m in d.messages[1:]] == ["user", "assistant"], "GUSTAVE ne sait pas : Claude reprend la question, une seule réponse s'affiche", (e.R, d.messages[1:]))
e, d = dial(); d.avec = ""; d.demander("Qui a composé la musique de ce film ?"); dire(e.R == [local[0]], "Réglé sur GUSTAVE : rien ne part"); d.force = "claude"; d.demander("Et celle-ci ?"); dire(e.R[-1] == "Réponse de Claude." and not d.force, "« Avec Claude » : pour cette question seulement"); d.demander("Et l'autre ?"); dire(e.R[-1] == local[0], "La suivante revient à GUSTAVE", e.R)
RF._noter("claude", time.time() + 900); m = len(recu); e, d = dial(); local[0] = "Voilà."; d.demander(q); dire(len(recu) == m and e.R == ["Voilà."] and sum("revient" in x for x in e.O) == 1, "Claude se repose : GUSTAVE répond, et le dit une fois", e.O); d.demander(q); dire(sum("revient" in x for x in e.O) == 1, "sans le répéter à chaque question", e.O); RF._noter("claude", 0)
G.guide = lambda k: True; e, d = dial(); MJ.Majordome.modele = lambda s, c, M, flux=True, **k: '{"action": "discuter"}' if "json" in c.lower() or c == MJ.CLASSER else "Je ne sais pas qui a composé cette musique."; d.demander("Dis-moi qui a composé la musique de ce vieux film muet de mon enfance"); dire(e.R == ["Réponse de Claude."], "Avec le petit modèle aussi, Claude reprend ce qu'il ne sait pas", e.R)
G.regler(avec="claude"); dire(EQ.liste()[0]["id"] == "claude" and fils.defaut() == "claude", "Le réglage d'avant le 26/12 devient une liste, dans le bon ordre", EQ.liste())
print("Tout est bon" if not rates else "%d échec(s)" % len(rates)); sys.exit(bool(rates))
