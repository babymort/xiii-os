# OS XIII — demandes jamais vues par GUSTAVE au moment où elles sont écrites : la mesure honnête de ce qu'il comprend du premier coup.
# Même ordinateur d'essai que tests/epreuve_gustave.py. Une fois un lot joué et corrigé, il rejoint l'épreuve et on en écrit un autre.
#   python3 tests/inedits.py
# Application développée par Matthieu Lamotte.
import os, runpy
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "epreuve_gustave.py"), run_name="epreuve")
globals().update({k: v for k, v in g.items() if not k.startswith("__")})

LOT = [
("vidéo hier", ["mets moi la vidéo la plus lourde sur le bureau"], monde_ok(lambda: existe("Bureau/GH010013.MP4"))),
("photo mail", ["j'ai besoin de la photo de la montagne, tu la mets sur mon bureau ?"], monde_ok(lambda: existe("Bureau/montagne.jpg"))),
("factures", ["regroupe tous mes pdf dans un dossier Papiers sur le bureau"], monde_ok(lambda: len(noms("Bureau/Papiers", "*.pdf")) >= 2)),
("nettoyage", ["vire les fichiers d'installation qui traînent dans téléchargements"], monde_ok(lambda: not existe("Téléchargements/installeur.deb") and existe("Téléchargements/facture-orange.pdf"))),
("contenu devis", ["y a quoi d'écrit dans idees.txt ?"], et(tout("salle vide"), calme)),
("modifier note", ["dans la note tournage remplace 14h par 15h"], monde_ok(lambda: "balances 15h" in open(M + "/Documents/note tournage.txt").read() and "20h" in open(M + "/Documents/note tournage.txt").read())),
("fichier vide", ["crée moi un fichier texte vide qui s'appelle script sur le bureau"], monde_ok(lambda: existe("Bureau/script.txt"))),
("combien pèse dossier", ["il fait combien mon dossier vidéos ?"], et(dit(r"3,4 ?go|3 fichiers|3 vid"), calme)),
("renommer date", ["renomme mes photos avec la date d'aujourd'hui et un numéro"], monde_ok(lambda: len([x for x in noms("Images") if str(J.year) in x]) == 3)),
("compte musique", ["j'ai de la musique sur ce pc ?"], et(calme, utile(8))),
("tâche double", ["ajoute deux tâches : acheter des piles et laver les optiques"], monde_ok(lambda: any("pile" in x["titre"].lower() for x in taches()) and any("laver" in x["titre"].lower() for x in taches()))),
("tâches en retard", ["est ce que j'ai oublié de faire un truc ?"], et(calme, utile(20))),
("rdv matin", ["demain matin j'ai quelque chose ?"], et(tout("pleyel"), calme)),
("rdv client", ["cale un appel avec le client mercredi à 11h"], monde_ok(lambda: any("client" in r["titre"].lower() and r["debut"].startswith(prochain("mercredi") + "T11:00") for r in rdv()))),
("rdv heure en plus", ["en fait le repérage demain ça sera plutôt 9h30"], monde_ok(lambda: rdv()[0]["debut"].startswith(dans(1) + "T09:30"))),
("prévenir", ["préviens moi demain à 8h pour sortir les poubelles"], monde_ok(lambda: any("poubelle" in str(x).lower() for x in taches() + rdv()))),
("semaine pro", ["je fais quoi la semaine prochaine"], et(calme, utile(15))),
("son plus", ["monte le son à fond"], lance("^volume 100$")),
("un peu moins", ["baisse un peu la luminosité"], lance("luminosite")),
("mode clair", ["remets le thème clair stp"], A("reglage_systeme", nom="theme", valeur="clair|jour")),
("place", ["est-ce que j'ai assez de place pour 100 Go de rushes ?"], et(dit(r"\d+([.,]\d+)? ?(Go|To)"), calme)),
("internet marche", ["j'ai internet là ?"], et(calme, utile(8))),
("quelle carte", ["c'est quoi ma carte graphique"], A("etat_du_pc", quoi="systeme")),
("appli dessin", ["tu peux me lancer la calculatrice"], lance("calculatrice")),
("prompteur", ["j'ai besoin du prompteur"], lance("prompteur")),
("feuille de service", ["ouvre l'outil pour faire une feuille de service"], lance("callsheeto|service")),
("logo", ["fais moi un logo pour une boîte de prod qui s'appelle Horizon"], A("creer_image")),
("mail retard", ["rédige un mail au loueur pour dire qu'on rend le matériel demain à 10h"], et(tout("10 ?h|10:00"), pas("Gustave\\s*$"))),
("raccourcir", ["raccourcis cette phrase : nous sommes au regret de vous annoncer que le tournage de demain est annulé en raison de la météo"], et(sans(), sobre(130), tout("annul"))),
("anglais mail", ["comment on dit feuille de service en anglais"], et(sans(), dit("call ?sheet"))),
("conseil vent", ["il va y avoir du vent demain sur mon tournage, je fais gaffe à quoi pour le son ?"], et(sans("ajouter_tache"), utile(80))),
("60 images", ["je filme en 60 images par seconde, quel obturateur"], et(sans(), dit("1/120"))),
("poids h264", ["3 heures de h264 en 1080 ça prend combien de place"], et(sans(), dit(r"6\d ?go|7\d ?go"))),
("calcul équipe", ["4 techniciens à 320 euros par jour pendant 2 jours, total ?"], dit(r"2 ?560")),
("pourcentage", ["j'ai fait 1400 sur un budget de 2290, ça fait quel pourcentage ?"], dit(r"61")),
("arduino", ["écris un programme arduino qui fait clignoter une led sur la broche 13"], tout("digitalWrite|LED_BUILTIN")),
("annuler dossier", ["crée un dossier Test sur le bureau", "non finalement supprime le"], monde_ok(lambda: not existe("Bureau/Test"))),
("précision", ["renomme la photo", "la montagne", "sommet"], monde_ok(lambda: existe("Images/sommet.jpg"))),
("merci fin", ["il est où le devis", "nickel merci", "ouvre le"], lance("Devis Lumen")),
("impatience", ["Trouve la facture", "bon alors ?"], et(calme, pas(DEFAIT))),
]
if __name__ == "__main__":
    pr = moteur(); G.chauffer(); R = {}
    try:
        for nom, ph, ju in LOT: R[nom], _a = jouer("x·" + nom, ph, ju)
    finally: G.arreter(pr)
    print("\n== INÉDITS : %d / %d\n   ratés : %s" % (sum(R.values()), len(R), ", ".join(k for k, v in R.items() if not v) or "aucun"))
