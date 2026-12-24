# OS XIII — demandes jamais vues par GUSTAVE au moment où elles sont écrites : la mesure honnête de ce qu'il comprend du premier coup.
# Même ordinateur d'essai que tests/epreuve_gustave.py. Une fois un lot joué et corrigé, il rejoint l'épreuve et on en écrit un autre.
#   python3 tests/inedits.py
# Application développée par Matthieu Lamotte.
import os, runpy
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "epreuve_gustave.py"), run_name="epreuve")
globals().update({k: v for k, v in g.items() if not k.startswith("__")})

LOT = [
("dernier rush", ["ouvre la dernière vidéo que j'ai mise"], lance("GH0100")),
("photo et logo", ["le logo et la plage, tu me les mets sur le bureau"], monde_ok(lambda: existe("Bureau/logo.png", "Bureau/plage.jpg"))),
("nom compliqué", ["renomme contrat Lea en Contrat Léa Martin 2026"], monde_ok(lambda: existe("Téléchargements/Contrat Léa Martin 2026.pdf"))),
("dossier du jour", ["crée un dossier avec la date d'aujourd'hui dans Vidéos"], monde_ok(lambda: any(str(J.day) in x for x in noms("Vidéos") if os.path.isdir(M + "/Vidéos/" + x)))),
("déplacer dossier", ["Crée un dossier Prises dans Vidéos", "mets mes vidéos dedans"], monde_ok(lambda: len(noms("Vidéos/Prises", "*.MP4")) == 3)),
("son ambiance", ["l'ambiance sonore là, elle est où"], et(tout("son-ambiance"), calme)),
("lis le contact", ["donne moi le tel de Hugo"], et(dit(r"06 ?12 ?34 ?56 ?78"), calme)),
("trouve dans texte", ["dans quel fichier je parle du chanteur ?"], et(dit("idees"), calme)),
("copie texte", ["ajoute interview du batteur dans idees"], monde_ok(lambda: "batteur" in open(M + "/Bureau/idees.txt").read())),
("note réunion", ["fais une note avec : réunion Horizon, budget 8000, tournage en mars"], monde_ok(lambda: any("8000" in open(x, errors="ignore").read() for x in glob.glob(M + "/*/*.txt")))),
("priorité", ["par quoi je commence aujourd'hui ?"], et(calme, tout("feuille|optiques|rien"))),
("tâche fini tard", ["c'est réglé pour les optiques"], monde_ok(lambda: any("optiques" in x["titre"] and x["statut"] == "fait" for x in taches()))),
("vider liste", ["supprime toutes mes tâches"], ou(monde_ok(lambda: not [x for x in taches() if x["statut"] != "fait"]), lambda e: "?" in e.dits[-1])),
("rappel heure", ["rappelle moi dans 2 heures de sortir le chien"], monde_ok(lambda: any("chien" in str(x).lower() for x in taches() + rdv()))),
("tournage deux jours", ["on tourne lundi et mardi à Bordeaux, mets le dans l'agenda"], monde_ok(lambda: any(r["debut"].startswith(prochain("lundi")) for r in rdv()))),
("lieu rdv", ["le repérage demain c'est à quelle adresse ?"], et(dit("paris|pleyel"), calme)),
("combien rdv", ["j'ai combien de rendez-vous cette semaine ?"], et(calme, tout("pleyel|1 |un "))),
("heure relative", ["dans combien de temps est mon prochain rendez-vous ?"], et(calme, tout("pleyel|demain"))),
("plus sombre", ["mets l'écran un peu plus sombre"], lance("luminosite")),
("son moitié", ["le son c'est trop faible"], lance("volume")),
("veille", ["mets l'ordi en veille"], lance("suspend")),
("charge", ["il me reste de la batterie ?"], A("etat_du_pc", quoi="batterie")),
("chauffe", ["mon pc chauffe et souffle fort, c'est quoi ?"], et(A("etat_du_pc"), calme)),
("mot de passe wifi", ["c'est quoi le mot de passe du wifi"], et(calme, utile(10))),
("ouvre dossier projet", ["ouvre documents"], lance("Documents")),
("appli son", ["je dois mesurer le volume d'un fichier audio en LUFS"], ou(lance("mesure"), dit("mesure audio"))),
("minuteur", ["lance un minuteur de 10 minutes"], et(calme, utile(10))),
("facture appli", ["je dois faire une facture"], ou(lance("facturo"), dit("facturo"))),
("traduire mail", ["traduis en anglais : pouvez-vous confirmer l'heure d'arrivée de l'équipe ?"], et(sans(), dit("confirm"), dit("team|crew"), sobre(140))),
("ton pro", ["écris un message pro pour annuler un rendez-vous de demain"], et(sans(), utile(60), tout("demain|annul"))),
("titre vidéo", ["donne moi un titre accrocheur pour une vidéo youtube sur le matériel son"], et(sans(), utile(10), sobre(300))),
("questions interview", ["donne moi 5 questions pour interviewer un artisan boulanger"], et(sans(), tout(r"\?"), utile(120))),
("règle 3-2-1", ["comment je sauvegarde mes rushes proprement ?"], et(sans(), dit("copies|copie"))),
("4k ou hd", ["je tourne en 4k ou en full hd pour le web ?"], et(sans(), utile(40))),
("golden hour", ["c'est quoi la golden hour"], et(sans(), dit("soleil|coucher|lever"))),
("hors sujet", ["c'est quoi la recette des crêpes ?"], et(sans(), dit("farine"), utile(60))),
("orthographe", ["on écrit rush ou rushes au pluriel ?"], et(sans(), dit("rushes|rushs"))),
("prix journée", ["je facture 450 par jour, 12 jours de tournage, ça fait combien ?"], dit(r"5 ?400")),
("reste jours", ["il reste combien de jours avant le 14 janvier ?"], dit(str((datetime.date(J.year + (J.month > 1 or J.day > 14), 1, 14) - J).days))),
("non merci", ["Tu peux ouvrir la calculatrice ?", "super, et le prompteur aussi"], lance("prompteur"))
]
if __name__ == "__main__":
    R = {}
    if SEUL: pr = None; MJ.Majordome.modele = g["sans_modele"]; json.dump({"actif": "mini"}, open(G.ETAT, "w"))
    else: pr = moteur(); G.chauffer()
    try:
        for nom, ph, ju in LOT: R[nom], _a = jouer("x·" + nom, ph, ju)
    finally: G.arreter(pr)
    print("\n== INÉDITS : %d / %d\n   ratés : %s" % (sum(R.values()), len(R), ", ".join(k for k, v in R.items() if not v) or "aucun"))
