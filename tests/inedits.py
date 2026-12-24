# OS XIII — demandes jamais vues par GUSTAVE au moment où elles sont écrites : la mesure honnête de ce qu'il comprend du premier coup.
# Même ordinateur d'essai que tests/epreuve_gustave.py. Une fois un lot joué et corrigé, il rejoint l'épreuve et on en écrit un autre.
#   python3 tests/inedits.py
# Application développée par Matthieu Lamotte.
import os, runpy
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "epreuve_gustave.py"), run_name="epreuve")
globals().update({k: v for k, v in g.items() if not k.startswith("__")})

LOT = [
("sortir du dossier", ["range mes téléchargements", "où est passée la facture ?"], et(dit("facture-orange"), dit("document"))),
("photo à renommer", ["la photo IMG_2201 appelle la portrait Léa"], monde_ok(lambda: existe("Téléchargements/portrait Léa.jpg"))),
("toutes sauf une", ["mets toutes les photos sauf le logo dans un dossier Paysages"], monde_ok(lambda: existe("Images/Paysages/plage.jpg", "Images/Paysages/montagne.jpg") and existe("Images/logo.png"))),
("fichiers lourds", ["quels fichiers prennent le plus de place ?"], et(tout("GH010013"), calme)),
("ouvre contenu", ["montre moi mes photos"], ou(lance("Images|photos"), tout("plage"))),
("devis contrat", ["mets le devis et le contrat dans Documents/Clients"], monde_ok(lambda: existe("Documents/Clients/Devis Lumen 2026.pdf", "Documents/Clients/contrat Lea.pdf"))),
("supprime dossier", ["Crée un dossier Vieux sur le bureau", "ouvre-le", "en fait j'en veux plus, supprime ce dossier"], monde_ok(lambda: not existe("Bureau/Vieux"))),
("horaire public", ["le public arrive à quelle heure au concert ? c'est dans mes notes"], et(dit("20"), calme)),
("optiques note", ["quelles optiques je dois louer déjà ?"], et(dit("24-70|optiques"), calme)),
("tva devis", ["si je facture 1800 ht, le client paie combien ttc ?"], dit(r"2 ?160")),
("demi journée", ["je prends 380 la journée, combien pour une demi-journée ?"], dit("190")),
("kilomètres", ["240 km à 0,60 du kilomètre"], dit("144")),
("conversion", ["10 pouces en centimètres"], dit(r"25[,.]4")),
("durée carte", ["combien de temps je peux filmer en prores 422 sur une carte de 256 Go ?"], dit(r"\b4 ?h|heures")),
("tâche passée", ["j'ai envoyé la feuille de service, tu peux la rayer"], monde_ok(lambda: any("feuille" in x["titre"] and x["statut"] == "fait" for x in taches()))),
("tâche reporter", ["les optiques ça peut attendre mercredi"], monde_ok(lambda: any("optiques" in x["titre"] and x["echeance"] == prochain("mercredi") for x in taches()))),
("ajouter urgent", ["urgent : rappeler le régisseur ce soir"], monde_ok(lambda: any("régisseur" in x["titre"].lower() for x in taches() + [dict(titre=r["titre"]) for r in rdv()]))),
("rdv double", ["j'ai un tournage samedi de 9h à 17h à Lyon"], monde_ok(lambda: any(r["debut"].startswith(prochain("samedi") + "T09:00") and "T17:00" in r["fin"] for r in rdv()))),
("rdv supprimé", ["Hugo a annulé le repérage"], ou(monde_ok(lambda: not rdv()), et(calme, utile(10)))),
("à quelle heure", ["demain je commence à quelle heure ?"], et(dit("10 ?h"), calme)),
("musique fort", ["mets le volume à trente pour cent"], lance("^volume 30$")),
("nuit auto", ["ça pique, mets tout en sombre"], A("reglage_systeme", nom="theme", valeur="sombre|nuit")),
("silence", ["coupe toutes les notifications jusqu'à ce soir"], A("reglage_systeme", nom="ne_pas")),
("redémarre", ["redémarre l'ordinateur"], lance("reboot")),
("version os", ["t'es sur quelle version d'os xiii ?"], A("etat_du_pc", quoi="systeme")),
("température", ["il fait combien dehors ?"], A("etat_du_pc", quoi="meteo")),
("appli convertir", ["je veux convertir une vidéo en mp4"], ou(lance("convertir"), dit("convertir"))),
("appli capture vidéo", ["comment j'enregistre mon écran ?"], ou(lance("enregistreur|capture"), dit("enregistreur|capture"))),
("sous-titres", ["lance l'appli de sous-titres"], lance("soustitres|soustitro")),
("casting", ["je dois gérer mon casting, t'as un truc pour ça ?"], ou(lance("casto"), dit("casto"))),
("image refaite", ["dessine un phare dans la tempête", "ajoute un bateau"], lambda e: len([1 for o, _a in e.outils if o == "creer_image"]) == 2 and "boat|ship" and re.search("boat|ship", str(e.outils[-1][1]).lower())),
("relance facture", ["écris une relance polie pour une facture impayée depuis 30 jours"], et(sans(), tout("facture"), utile(80))),
("pitch", ["écris un pitch de deux phrases pour un court métrage sur un gardien de phare"], et(sans(), tout("phare"), sobre(500))),
("synonyme", ["un synonyme de magnifique"], et(sans(), sobre(120))),
("traduction es", ["traduis en espagnol : on commence à huit heures"], et(sans(), dit("ocho"), sobre(90))),
("plan b", ["il pleut demain pour mon tournage en extérieur, je fais quoi ?"], et(sans("ajouter_tache"), utile(80))),
("autofocus", ["autofocus ou manuel pour une interview ?"], et(sans(), utile(40))),
("fx6 a7s", ["c'est quoi la différence entre une caméra et un appareil photo pour filmer ?"], et(sans(), utile(60))),
("bah non", ["Renomme mes vidéos en Test", "bah non remets les anciens noms"], monde_ok(lambda: existe("Vidéos/GH010012.MP4"))),
("tu fais quoi", ["tu peux faire quoi avec mes fichiers ?"], et(calme, utile(40)))
]
if __name__ == "__main__":
    R = {}
    if SEUL: pr = None; MJ.Majordome.modele = g["sans_modele"]; json.dump({"actif": "mini"}, open(G.ETAT, "w"))
    else: pr = moteur(); G.chauffer()
    try:
        for nom, ph, ju in LOT: R[nom], _a = jouer("x·" + nom, ph, ju)
    finally: G.arreter(pr)
    print("\n== INÉDITS : %d / %d\n   ratés : %s" % (sum(R.values()), len(R), ", ".join(k for k, v in R.items() if not v) or "aucun"))
