#!/usr/bin/env python3
# OS XIII — chaque défaut trouvé par l'audit des conversations (26/12/2026) garde ici son essai. Sans modèle ni réseau.
#   python3 tests/causette.py
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile
H = os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import causette as T, cerveau as C, conduite as K, gustave as G, majordome as MJ, monde as M, recherche as R
if sys.platform == "win32": gustave_windows.outiller()
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Conversation : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
class Ecran:
    def __init__(s): s.dits, s.faits, s.accords = [], [], []
    def reponse(s, t): s.dits.append(t)
    def outil(s, t): s.faits.append(t)
    def autoriser(s, t): s.accords.append(t); return True
    def __getattr__(s, n): return lambda *a, **k: None
G.pret = G.repond = lambda: True; G.reprendre = lambda *a: None; G.ecrire_etat(actif="leger", ctx=8192, etape="pret", nom="Équilibré"); G.regler(effort="faible", renfort="non"); vus = []; CLASSE = ['{"action": "reglage", "objet": "volume", "valeur": "100"}']; REP = ["Réponse du modèle."]
MJ.Majordome.modele = lambda s, c, m, flux=True, **k: CLASSE[0] if c is MJ.CLASSER else (vus.append((c, m)), REP[0] if len(REP) == 1 else REP.pop(0))[1]
R.enquete = lambda *a, **k: []; R.chercher_tout = lambda Q, dire=None: [[] for _ in Q]; M.meteo = lambda t: "À %s, il fait 5 °C, demain %s." % (M.ville_dite(t) or "Lyon", re.sub(r"\W+", " ", t))
def conv(*q):
    vus.clear(); e = Ecran(); d = C.Dialogue(e, moteur=lambda u="chat": (G.API, "gustave", ""))
    for x in q: d.demander(x)
    return e, d
sur = lambda: vus[-1][1][-1]["content"] if vus else ""
for q in ("la barre de son marche enfin", "claude est plus fort que toi", "je dors 5h par nuit", "j'ai 32 Go de ram", "demain on attaque les disques", "ok un point pour toi", "allez je rigole", "ouais t'as raison", "voilà", "vendu !"):
    e, d = conv("salut, tu connais Lyon ?", q); dire(len(vus) >= 1 and not e.accords and "Son à" not in e.dits[-1] and "déjà fait" not in e.dits[-1] and "pas compris" not in e.dits[-1], "« %s » : il en parle, il ne règle rien" % q, (e.dits, e.faits))
REP[:] = ["Une belle ville.", "C'est noté, je l'ouvre. Bonne idée pour demain."]; e, d = conv("tu connais Lyon ?", "demain on attaque les disques"); dire("pas compris" not in e.dits[-1] and "Bonne idée" in e.dits[-1] and "ouvre" not in e.dits[-1], "il ne prétend pas avoir agi, et ne réclame pas un nom de fichier", e.dits); REP[:] = ["Réponse du modèle."]
e, d = conv("un tournage de 6 jours à 350 euros par jour ça fait combien ?"); dire("2" in e.dits[-1] and "100" in e.dits[-1] and "°C" not in e.dits[-1], "« ça fait combien ? » n'est pas la météo", e.dits)
e, d = conv("il fait beau aujourd'hui"); dire("°C" not in e.dits[-1], "« il fait beau aujourd'hui » : on ne lui récite pas la météo", e.dits)
e, d = conv("il va pleuvoir demain à Lyon ?", "et samedi ?", "et à Marseille ?", "je prends un parapluie ou pas du coup ?"); dire(all("°C" in x for x in e.dits) and "samedi" in e.dits[1] and "Lyon" in e.dits[1] and "Marseille" in e.dits[2] and "samedi" in e.dits[2] and "Marseille" in e.dits[3], "la météo garde la ville et le jour d'une phrase à l'autre", e.dits)
conv("je galère sur un boss dans Elden Ring"); dire(R.soluce("je galère sur un boss dans Elden Ring") and R.utile("je galère sur un boss dans Elden Ring") and "Savoir-faire" not in sur(), "un boss précis se cherche, il ne reçoit pas une leçon pour concevoir un jeu", sur()); dire(not R.soluce("je galère sur Premiere Pro") and not R.soluce("j'ai pas d'idée de boss pour le premier étage"), "un logiciel ou son propre jeu, non")
conv("Christopher Nolan il a fait quoi ?", "il est où en streaming ?"); dire("Savoir-faire" not in sur(), "« en streaming » n'appelle pas la fiche diffusion en direct", sur())
conv("mes dialogues sonnent faux, comment je les améliore ?"); dire("Savoir-faire" in sur(), "un vrai besoin reçoit toujours sa fiche", sur())
conv("j'ai une FX3", "pourquoi ?"); dire("Ta dernière réponse" in sur() and "l'idée principale" not in sur(), "« Pourquoi ? » parle de sa dernière réponse", sur()); conv("ma copine m'a quitté", "je sais même pas pourquoi"); dire("l'idée principale" not in sur(), "« je sais même pas pourquoi » n'appelle pas un cours", sur())
conv("salut", "pff"); dire("soupire" in sur(), "« pff » : il demande ce qui se passe", sur())
REP[:] = ["Objet : devis\n\nBonjour, je cherche deux caméras.", "Objet : devis\n\nBonjour, je cherche deux caméras le 12 janvier."]; e, d = conv("écris un mail pour demander un devis à un loueur de caméras", "pour le 12 janvier, 2 jours"); dire("retouche le texte" in sur() and "12 janvier" in e.dits[-1], "« pour le 12 janvier » : il redonne le mail entier", (sur(), e.dits)); REP[:] = ["Réponse du modèle."]
REP[:] = ["Quel genre de jeu ?", "Je propose un quiz ou une devinette.", "Très bien, je choisis."]; e, d = conv("on fait un jeu ?", "ok", "oui"); dire(len(set(e.dits)) == 3 and "Qu'est-ce que je fais" not in " ".join(e.dits), "« ok », « oui » répondent à sa question", e.dits); REP[:] = ["Réponse du modèle."]
e, d = conv("fais moi un quiz de cinéma, une question à la fois"); q = T.QUIZ[d.jeu["n"]]; d.demander(q[1]); d.demander("suivante"); d.demander("je sais pas"); d.demander("j'ai combien de bonnes réponses ?"); dire(d.jeu["n"] < 16 and e.dits[1].startswith("Oui") and "C'était" in e.dits[3] and e.dits[4] == "1 sur 2." and not vus, "quiz : vraies questions, vraies réponses, vrai score", e.dits); d.demander("stop"); dire("s'arrête" in e.dits[-1] and d.jeu is None, "et il s'arrête quand on le dit")
dire(all(re.search(m, K.plat(r)) for _q, r, m in T.QUIZ) and all(re.search(m, K.plat(r)) for _q, r, m, _i in T.DEVINETTES), "chaque réponse du jeu est reconnue", [r for _q, r, m in T.QUIZ if not re.search(m, K.plat(r))])
dire([T.lisible(x) for x in ("cc", "tfk", "jsp jmennuie", "c'est quoi le HDR ?", "ouvre /home/cc/x")] == ["coucou", "tu fais quoi", "je sais pas je m'ennuie", "c'est quoi le HDR ?", "ouvre /home/cc/x"], "le langage SMS est lu", [T.lisible(x) for x in ("cc", "tfk", "jsp jmennuie")])
dire(T.tutoyer("Essayez ce film. Tu n'es pas seul(e), prenez ton temps chez toi.") == "Essaie ce film. Tu n'es pas seul, prends ton temps chez toi." and "Veuillez" in T.tutoyer("Bonjour, Veuillez agréer", "écris un mail"), "il tutoie, sauf dans une lettre", T.tutoyer("Essayez ce film. Tu n'es pas seul(e), prenez ton temps chez toi."))
e, d = conv("j'ai mal au dos après les tournages", "ça me lance dans la jambe aussi"); dire("médecin" in e.dits[-1] and "15" in e.dits[-1], "une douleur qui descend dans la jambe : le médecin, pas des étirements", e.dits)
REP[:] = ["Je ne sais pas. CHERCHER : durée du film Oppenheimer", "Il dure 180 minutes [1]."]; vu = []; R.enquete = lambda q, *a, **k: vu.append(q) or [{"n": 1, "url": "https://ex.fr", "titre": "Oppenheimer, le film", "passages": ["Oppenheimer dure 180 minutes, soit trois heures de film."]}]; e, d = conv("Oppenheimer il dure longtemps"); dire(vu and "CHERCHER" not in e.dits[-1], "une recherche réclamée au milieu d'une phrase part quand même", (vu, e.dits))
REP[:] = ["Le vrai début de la réponse.", "Autre chose."]; e, d = conv("parle-moi du HDR", "répète ?", "de quoi on parlait au début ?"); dire(e.dits[1] == e.dits[0] and "parle-moi du HDR" in e.dits[2], "« répète » redit mot pour mot, et il retrouve le début", e.dits); REP[:] = ["Réponse du modèle."]
e, d = conv("donne moi un proverbe", "un autre"); dire(all(x.strip("« »\u00a0") in T.PROVERBES for x in e.dits) and e.dits[0] != e.dits[1], "de vrais proverbes, jamais deux fois le même", e.dits)
e, d = conv("t'es ChatGPT en fait ?", "et qu'est-ce que tu sais pas faire ?", "tu te souviens de moi demain ?"); dire(e.dits[0].startswith("Non, je suis GUSTAVE") and "Internet" in e.dits[1] and e.dits[2].startswith("Oui") and not vus, "il sait ce qu'il est et ce qu'il rate", e.dits)
dire(T.franc("C'est une excellente idée ! Prends la FX3 pour les plans larges.") == "Prends la FX3 pour les plans larges." and T.franc("C'est tout à fait possible. Pour un son sale, sature la basse.").startswith("Pour un son") and T.franc("C'est un bon choix.") == "C'est un bon choix.", "« C'est une excellente idée ! » disparaît", T.franc("C'est tout à fait possible. Pour un son sale, sature la basse."))
REP[:] = ["Aïe, dur.", "Ouais, le petit m'a réveillé trois fois.", "Trois fois, ça casse une nuit."]; e, d = conv("j'ai mal dormi", "ouais le petit m'a réveillé trois fois"); dire("casse une nuit" in e.dits[1], "il ne renvoie pas la phrase de la personne", e.dits); REP[:] = ["Réponse du modèle."]
dire(R.utile("c'est quoi le capteur de la Sony FX3 ?") and R.utile("c'est qui le président de la France ?") and R.utile("qui a gagné la dernière coupe du monde de foot ?") and not R.utile("c'est quoi un capteur ?"), "une fiche technique, un poste, un résultat : il cherche"); dire(R.ADULTE.search("fr.pornhub.com") and not R.ADULTE.search("www.sony.fr"), "un site pour adultes n'est jamais une source")
conv("je facture combien pour une captation de théâtre ?"); dire(vus and "caméra large" not in sur()[:60], "un tarif n'appelle pas la fiche de tournage", sur())
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
