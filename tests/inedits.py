# OS XIII — demandes jamais vues par GUSTAVE au moment où elles sont écrites : la mesure honnête de ce qu'il comprend du premier coup.
# Même ordinateur d'essai que tests/epreuve_gustave.py. Une fois un lot joué et corrigé, il rejoint l'épreuve et on en écrit un autre.
#   python3 tests/inedits.py
# Application développée par Matthieu Lamotte.
import os, runpy
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "epreuve_gustave.py"), run_name="epreuve")
globals().update({k: v for k, v in g.items() if not k.startswith("__")})

LOT = [
("décharger", ["copie toutes les vidéos dans Documents, garde les originaux"], monde_ok(lambda: len(noms("Documents", "*.MP4")) == 3 and len(noms("Vidéos", "*.MP4")) == 3)),
("doublon", ["duplique brouillon.txt sous le nom sauvegarde.txt"], monde_ok(lambda: existe("Bureau/brouillon.txt") and existe("Bureau/sauvegarde.txt"))),
("deux dossiers", ["fais moi deux dossiers sur le bureau, Image et Son"], monde_ok(lambda: os.path.isdir(M + "/Bureau/Image") and os.path.isdir(M + "/Bureau/Son"))),
("arborescence", ["prépare un dossier de projet Clip Nova dans Vidéos avec Rushes, Son et Exports dedans"], monde_ok(lambda: all(os.path.isdir(M + "/Vidéos/Clip Nova/" + x) for x in ("Rushes", "Son", "Exports")))),
("photo seule", ["envoie logo.png dans Documents"], monde_ok(lambda: existe("Documents/logo.png"))),
("plus vieux", ["c'est quoi le plus vieux fichier de mes vidéos"], et(tout("GH0100"), calme)),
("lire csv", ["combien j'ai mis pour les repas dans mon budget ?"], et(dit("240"), calme)),
("reste budget", ["mon budget max c'est 3000, avec budget.csv il me reste combien ?"], et(dit("710"), calme)),
("qui contact", ["qui je dois appeler pour la salle du concert ? regarde ma note"], et(dit("hugo"), calme)),
("ajouter csv", ["ajoute transport 180 euros dans mon budget"], monde_ok(lambda: "180" in open(M + "/Documents/budget.csv").read() and "650" in open(M + "/Documents/budget.csv").read())),
("effacer ligne", ["enlève la ligne de l'interview dans idees.txt"], monde_ok(lambda: "Interview" not in open(M + "/Bureau/idees.txt").read() and "salle vide" in open(M + "/Bureau/idees.txt").read())),
("vider dossier", ["vide complètement mes téléchargements"], monde_ok(lambda: not noms("Téléchargements"))),
("tâche demain", ["demain faut que je récupère les clés du studio"], monde_ok(lambda: any("clé" in x["titre"].lower() and dans(1) in str(x) for x in taches()))),
("tâche sans verbe", ["tâche pour lundi : devis Horizon"], monde_ok(lambda: any("horizon" in x["titre"].lower() and x["echeance"] == prochain("lundi") for x in taches()))),
("coche", ["tu peux cocher feuille de service"], monde_ok(lambda: any("feuille" in x["titre"] and x["statut"] == "fait" for x in taches()))),
("combien tâches", ["il me reste combien de trucs à faire ?"], et(dit("2|deux"), calme)),
("rdv long", ["bloque la journée de mardi pour le montage du clip"], monde_ok(lambda: any(r["debut"].startswith(prochain("mardi")) for r in rdv()))),
("rdv lieu", ["rendez-vous avec Sarah jeudi prochain à 18h30 au café de la gare"], monde_ok(lambda: any("Sarah" in r["titre"] and r["debut"].startswith(prochain("jeudi") + "T18:30") for r in rdv()))),
("avancer", ["avance le repérage de demain d'une heure"], monde_ok(lambda: rdv()[0]["debut"].startswith(dans(1) + "T09:00"))),
("weekend", ["je suis libre ce week-end ?"], et(calme, utile(10))),
("prochain rdv", ["c'est quoi mon prochain rendez-vous"], et(tout("pleyel"), calme)),
("volume précis", ["volume 35"], lance("^volume 35$")),
("muet fini", ["remets le son"], lance("volume [1-9]")),
("éclairage", ["écran au minimum s'il te plaît"], lance("luminosite")),
("verrouille", ["je m'en vais, verrouille le pc"], lance("verrou")),
("heure fin", ["on est quelle date dans 10 jours ?"], et(calme, dit(str((J + datetime.timedelta(10)).day)))),
("logiciel son", ["j'ai quoi pour enregistrer ma voix ?"], ou(lance("dictaphone|enregistreur"), dit("dictaphone|enregistreur"))),
("scanner réseau", ["je veux voir les appareils branchés sur mon réseau"], ou(lance("scanip|scanner"), dit("scan"))),
("web", ["cherche tutoriel étalonnage resolve sur youtube"], lance("youtube.*(tutoriel|talonnage)")),
("google", ["cherche sur google le prix d'une FX3"], lance("google.*(FX3|fx3)")),
("affiche", ["fais une affiche verticale pour un festival de court métrage la nuit"], A("creer_image", format="portrait")),
("post", ["écris une légende instagram pour une photo de tournage de nuit"], et(sans(), utile(20), sobre(500))),
("résumé texte", ["résume en une phrase : le tournage a duré trois jours, il a plu tout le temps, on a perdu une caméra mais les images sont magnifiques"], et(sans(), sobre(260), tout("pluie|plu"))),
("liste matériel", ["donne moi une liste de matériel pour filmer une interview"], et(sans(), tout("micro|cam"), utile(60))),
("question iso", ["en intérieur le soir je monte les iso jusqu'à combien ?"], et(sans(), utile(40))),
("cadre", ["je place mon interviewé où dans l'image ?"], et(sans(), utile(40))),
("export", ["quel format d'export pour envoyer un film à un client ?"], et(sans(), dit("264|mp4|prores"))),
("multiplication", ["12 plans de 45 secondes ça fait combien de minutes"], dit(r"\b9\b")),
("remerciement", ["t'assures, merci"], et(calme, sans(), sobre(120))),
("changement", ["Ouvre la Boîte", "euh non les paramètres plutôt"], lance("xiii-parametres"))
]
if __name__ == "__main__":
    R = {}
    if SEUL: pr = None; MJ.Majordome.modele = g["sans_modele"]; json.dump({"actif": "mini"}, open(G.ETAT, "w"))
    else: pr = moteur(); G.chauffer()
    try:
        for nom, ph, ju in LOT: R[nom], _a = jouer("x·" + nom, ph, ju)
    finally: G.arreter(pr)
    print("\n== INÉDITS : %d / %d\n   ratés : %s" % (sum(R.values()), len(R), ", ".join(k for k, v in R.items() if not v) or "aucun"))
