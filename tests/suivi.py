# OS XIII — GUSTAVE suit le fil (suivi.py) : une précision n'est pas un nouveau sujet, un échec appelle une autre piste, et rien n'est proposé deux fois. Sans modèle.
#   python3 tests/suivi.py [CHEMINS DU CERVEAU]
# Application développée par Matthieu Lamotte.
import os, sys, tempfile
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import cerveau as C, gustave as G, recherche as R, suivi as S
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE suit le fil : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def M(*T): return [{"role": r, "content": t} for i, t in enumerate(T) for r in [("user", "assistant")[i % 2]]]
lu = lambda *T: (lambda f: (f.genre, f.geste))(S.lire(M(*T[:-1]), T[-1]))
B = ("la batterie de mon téléphone tient plus la journée", "Baisse la luminosité et regarde quelle application consomme le plus.")
L = {("probleme", "depart"): [("ma clé usb s'affiche plus",), ("j'ai du riz, du thon et des tomates",), ("je déménage dans un mois",)], ("probleme", "info"): [(*B, "il a 3 ans"), (*B, "80% de santé")], ("probleme", "echec"): [(*B, "j'ai déjà baissé la luminosité"), (*B, "toujours pareil"), (*B, "trouve moi une autre solution"), (*B, "ça marche pas ton truc")],
     ("probleme", "decide"): [(*B, "donc je fais quoi ?"), (*B, "ça vaut le coup de la changer ?")], ("creation", "refus"): [("trouve moi un nom pour ma chaîne", "Ciné Club", "trop classique"), ("raconte une blague", "Ha.", "nulle")], ("savoir", "autrement"): [("c'est quoi une api", "Une interface.", "pas clair"), ("c'est quoi une api", "Une interface.", "toujours pas")],
     ("savoir", "question"): [("c'est quoi un nas", "Un serveur.", "et un disque dur ça suffit pas ?")], ("perso", "mots"): [("je me suis embrouillé avec mon meilleur pote", "C'est dur.", "je lui écris quoi ?")], ("parler", "depart"): [("il fait beau aujourd'hui",), ("j'ai acheté un nouveau trépied",)], ("probleme", "ferme"): [(*B, "nickel ça marche"), (*B, "merci")]}
faux = [(T, k, lu(*T)) for k, V in L.items() for T in V if lu(*T) != k]; dire(not faux, "ce que chaque phrase attend", faux)
f = lambda *T: S.lire(M(*T[:-1]), T[-1]); dire(f(*B, "toujours rien").reste("discuter") and f(*B, "la corbeille est vide").reste("discuter") and not f(*B, "ouvre mes photos").reste("discuter") and not f(*B, "j'ai rdv jeudi à 14h").reste("discuter") and not f(*B, "toujours rien").reste("corbeille"), "la suite d'un échange n'est pas une commande, et une commande le reste")
dire(not f(*B, "merci", "Avec plaisir.", "c'est quoi un codec ?").U and not f(*B, "au fait, il est bien le dernier Dune ?").U, "un nouveau sujet repart de zéro"); n = f(*B, "il a 3 ans").note(); dire("la batterie de mon téléphone" in n and "pas un nouveau sujet" in n, "le rappel dit d'où l'on est parti", n); n = f(*B, "toujours pareil").note(); dire("Baisse la luminosité" in n and "à ne pas redire" in n, "et ce qui a déjà été proposé", n)
T = ("ma clé usb s'affiche plus", "Change de port.", "pareil", "Regarde la gestion des disques.", "toujours rien"); dire("clé usb" in f(*T).question_web() and not f(*T[:3]).question_web() and not f("ma copine me parle plus", "Dis-lui.", "ça marche pas", "Écris-lui.", "toujours rien").question_web(), "Internet au deuxième échec, jamais pour la vie privée"); dire("supermarché" in f("c'est quoi le nom du film avec un mec seul au monde", "Seul au monde ?", "y a une scène dans un supermarché").question_web(), "un titre à retrouver : la recherche se précise")
x = f(*B, "il a 3 ans"); dire(x.faute("C'est un âge adorable.") and not x.faute("À trois ans, la batterie est souvent usée : ouvre Réglages, Batterie, puis État, et dis-moi la capacité maximale affichée en pourcentage."), "une politesse vide est refusée"); dire(f(*B, "toujours pareil").faute("Baisse encore la luminosité et regarde quelle application consomme le plus la batterie chaque journée."), "redire la même piste aussi")
dire(x.nettoyer("C'est frustrant quand ça arrive. Regarde l'état de la batterie dans les réglages du téléphone.") == "Regarde l'état de la batterie dans les réglages du téléphone.", "la formule creuse s'en va"); g = f("à partir de maintenant réponds moi en une seule phrase", "Entendu.", "c'est quoi un codec ?"); dire(g.nettoyer("Un codec compresse la vidéo. Il en existe plusieurs.") == "Un codec compresse la vidéo.", "la forme demandée tient toute la conversation", g.forme())
c = S.compter("un plan de 12 secondes à 25 images par seconde ça fait combien d'images ?"); A = M("x", c); dire("**300**" in c and "**600**" in S.compter("et à 50 images par seconde ?", A) and "**300**" in S.compter("t'es sûr ? moi je trouve 250", A) and S.compter("je filme à 50 images par seconde, je mets quelle vitesse ?") is None, "compter les images, et tenir bon", c)
V = M("j'ai reçu un sms de la poste qui demande 1,99 euro pour un colis", "C'est une arnaque."); dire("opposition" in S.arnaque("j'ai mis ma carte", V) and "n'y tape rien" in S.arnaque("j'ai cliqué", V) and S.arnaque("j'ai mis ma carte", M("je monte une vidéo", "Ok.")) is None, "carte donnée à un escroc : la banque, tout de suite")

# ---------------------------------------------------------------- dans la vraie conversation, avec un faux modèle
G.ecrire_etat(actif="leger", ctx=8192, nom="Léger", etape="pret", places=1); G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); R.mode = lambda: "non"; G.regler(renfort="non"); vus = []; rep = []
def appel(url, L, modele, cle, outils=None, flux=None, arret=None, penser=None, **o): vus.append(L); return {"role": "assistant", "content": rep.pop(0) if rep else "Regarde dans les réglages du téléphone, à la ligne Batterie, puis note la capacité maximale affichée et dis-la-moi."}
C.appel = appel
class Ecran:
    USAGE = ""; id = ""; oral = voix = False
    def __init__(s): s.R = []
    def autoriser(s, t): return True
    def reponse(s, t): s.R.append(t)
    def __getattr__(s, n): return (lambda *a, **k: None) if n not in ("coupe", "dicte") else False
e = Ecran(); d = C.Dialogue(e); d.demander(B[0]); d.demander("il a 3 ans"); t = vus[-1]; dire("la batterie de mon téléphone" in t[-1]["content"] and "[Ma dernière phrase] il a 3 ans" in t[-1]["content"], "le modèle reçoit le fil avec la phrase", t[-1]["content"][:300]); dire(not any("Lisbonne" in m["content"] or "ciel est bleu" in m["content"] for m in t) and any("Lisbonne" in m["content"] for m in vus[0]), "les exemples ne débordent plus sur la suite")
rep[:] = ["C'est un âge adorable.", "Passe en économie d'énergie, puis fais changer la batterie chez un réparateur si elle est sous quatre-vingts pour cent de capacité."]; d.demander("il chauffe un peu aussi"); dire("réparateur" in e.R[-1], "une réponse vide est refaite avant d'être montrée", e.R[-1]); n = len(vus); d.demander("cherche encore"); dire(len(vus) > n and "ressemble" not in e.R[-1], "« cherche encore » continue l'échange", e.R[-1])
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
