# OS XIII — demandes jamais vues par GUSTAVE au moment où elles sont écrites : la mesure honnête de ce qu'il comprend du premier coup.
# Même ordinateur d'essai que tests/epreuve_gustave.py. Une fois un lot joué et corrigé, il rejoint l'épreuve et on en écrit un autre.
#   python3 tests/inedits.py
# Application développée par Matthieu Lamotte.
import os, runpy
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "epreuve_gustave.py"), run_name="epreuve")
globals().update({k: v for k, v in g.items() if not k.startswith("__")})

LOT = [
("retrouver photo", ["t'aurais pas vu ma photo de montagne ?"], et(tout("montagne.jpg"), calme)),
("bureau propre", ["mon bureau est plein, mets tout ce qu'il y a dessus dans un dossier Vrac"], monde_ok(lambda: existe("Bureau/Vrac/idees.txt", "Bureau/Vrac/brouillon.txt"))),
("envoyer vers clé", ["copie le devis sur ma clé usb"], et(monde_ok(lambda: existe("Documents/Devis Lumen 2026.pdf")), utile(10))),
("numéroter", ["numérote mes photos"], monde_ok(lambda: len([x for x in noms("Images") if re.search(r"\d", x)]) >= 3)),
("lire idees", ["rappelle moi mes idées pour le film, c'est dans idees.txt"], et(tout("salle vide"), calme)),
("corriger fichier", ["dans budget.csv passe les repas à 300"], monde_ok(lambda: "300" in open(M + "/Documents/budget.csv").read() and "1400" in open(M + "/Documents/budget.csv").read())),
("budget équipe", ["l'équipe me coûte combien dans le budget ?"], et(dit("1 ?400"), calme)),
("contrat signé", ["marque le contrat de Léa comme signé dans son nom"], monde_ok(lambda: any("sign" in x.lower() for x in noms("Téléchargements")))),
("tâche courte", ["todo : nettoyer les objectifs"], monde_ok(lambda: any("objectifs" in x["titre"].lower() for x in taches()))),
("planning demain", ["résume moi ma journée de demain"], et(tout("pleyel"), calme)),
("déjeuner", ["déjeuner avec le producteur mardi midi"], monde_ok(lambda: any("producteur" in r["titre"].lower() and r["debut"].startswith(prochain("mardi") + "T12:00") for r in rdv()))),
("annule tout demain", ["annule ce que j'ai demain"], monde_ok(lambda: not rdv())),
("plus de son", ["y a plus de son"], ou(lance("volume"), et(calme, utile(20)))),
("concentration", ["je veux plus être dérangé pendant une heure"], A("reglage_systeme", nom="ne_pas")),
("trop clair", ["j'y vois rien avec ce soleil, monte la luminosité"], lance("luminosite")),
("espace video", ["mes vidéos prennent combien de place ?"], et(dit(r"3,4 ?go"), calme)),
("ouvre note", ["ouvre ma note de tournage"], lance("note tournage")),
("lecteur", ["lis la vidéo GH010012"], lance("GH010012")),
("réglages wifi", ["je veux changer de wifi"], ou(lance("parametres|wifi"), utile(20))),
("teleprompteur", ["ouvre le téléprompteur"], lance("prompteur")),
("dessin suite", ["dessine un vieux camion de tournage", "plutôt de nuit"], lambda e: len([1 for o, _a in e.outils if o == "creer_image"]) == 2 and "night" in str(e.outils[-1][1]).lower()),
("mail client", ["fais moi un mail pour demander un acompte de 30% au client"], et(sans(), tout("30"), tout("acompte"))),
("résume mail", ["simplifie : suite à notre entretien téléphonique de ce jour, je vous confirme par la présente notre accord concernant la location"], et(sans(), sobre(150), tout("accord|location"))),
("culture film", ["qui a réalisé Le Grand Bleu ?"], et(sans(), dit("besson"))),
("différence", ["quelle différence entre 1080p et 1080i ?"], et(sans(), dit("entrelac|lignes|progressi"))),
("vitesse drone", ["je filme au drone en 25 images secondes, je mets quel obturateur ?"], et(sans(), dit("1/50"))),
("quart heure", ["3 quarts d'heure de rushes en prores 422 hq ça pèse combien ?"], et(sans(), dit(r"6[0-9] ?go"))),
("remise", ["2400 moins 10%"], dit(r"2 ?160")),
("heure alarme", ["réveille moi à 6h30 demain"], monde_ok(lambda: any("06:30" in str(x) for x in taches() + rdv()))),
("ras", ["non rien, merci quand même"], et(calme, sans(), sobre(80)))
]
if __name__ == "__main__":
    R = {}
    if SEUL: pr = None; MJ.Majordome.modele = g["sans_modele"]; json.dump({"actif": "mini"}, open(G.ETAT, "w"))
    else: pr = moteur(); G.chauffer()
    try:
        for nom, ph, ju in LOT: R[nom], _a = jouer("x·" + nom, ph, ju)
    finally: G.arreter(pr)
    print("\n== INÉDITS : %d / %d\n   ratés : %s" % (sum(R.values()), len(R), ", ".join(k for k, v in R.items() if not v) or "aucun"))
