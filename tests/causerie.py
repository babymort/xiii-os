# OS XIII — l'audit de GUSTAVE (26/12/2026) : des conversations de tout et de rien, avec le vrai modèle et le vrai Internet, relues ligne à ligne ensuite.
# Aucune n'est « réussie » ou « ratée » d'office : le programme signale ce qui cloche à coup sûr (redite, « je n'ai pas accès », vouvoiement, tic, langue, réponse
# vide ou interminable, fait attendu absent) et range tout dans un fichier pour être relu.
#   python3 tests/causerie.py [--palier leger] [--partie 1/3] [mot…]
# Application développée par Matthieu Lamotte.
import importlib, json, os, re, runpy, time
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "conversation.py"), run_name="conversation"); globals().update({k: v for k, v in g.items() if not k.startswith("__")})
from xiii import conduite as K, recherche as RV
importlib.reload(RV)                                                  # l'épreuve ordinaire remplace Internet par un faux : ici, le vrai
O = lambda q, oui: (q, oui)                                           # une phrase, et ce que sa réponse doit contenir
LOT = [
("la capture du 26/12", [O("Quelle temps va t'il faire aujourd'hui ?", r"°c"), O("Tu n'as pas accès à internet ?", r"\boui\b|\bsi\b|j'ai internet"), "Je vais te corriger cela ! Je veux que tu puisses voir le monde d'internet", "Pour le moment ! On va régler cela avec mon ami Claude"]),
("salut", ["salut gustave", "ça va ?", "moi bof, j'ai mal dormi", "ouais le petit m'a réveillé trois fois", "bon allez, au boulot"]),
("présentation", ["salut, moi c'est Matthieu", "je suis réalisateur multicam", O("je t'ai dit que je faisais quoi déjà ?", "multicam|realisat"), O("et mon prénom ?", "matthieu")]),
("soirée jeux", ["j'ai envie de jouer à un truc ce soir", "plutôt un roguelike", "j'ai déjà fini Isaac et Hades", "un truc plus récent ?", "ok je prends le premier"]),
("boss", ["je galère sur un boss dans Elden Ring", "Malenia", "j'ai un build force", "j'ai essayé, elle se soigne à chaque coup", "tu me saoules, donne moi juste le meilleur conseil"]),
("jeu à faire", ["je fais un jeu vidéo façon Isaac", "les salles sont générées au hasard", "j'ai pas d'idée de boss pour le premier étage", "pas mal, et ses attaques ?", "on dirait trop un truc déjà vu, change"]),
("tournage pluie", ["demain je tourne dehors et ils annoncent de la pluie", "on peut pas décaler", "j'ai une FX3 et deux FX30", "et le son ?", "ok et si l'actrice est trempée ?"]),
("multicam", ["j'ai trois caméras pour un concert, je les mets où ?", "la salle est toute petite", "ok, et la troisième elle bouge ?", "le chanteur bouge beaucoup", "résume moi le plan en 3 lignes"]),
("caméras", [O("c'est quoi le capteur de la Sony FX3 ?", "plein format|full|24 ?x ?36|35|12"), "et elle filme bien de nuit ?", "mieux que la FX30 ?", "du coup pour un mariage tu prends laquelle ?", "pourquoi ?"]),
("météo suite", [O("il va pleuvoir demain à Lyon ?", "°c"), O("et samedi ?", "°c"), O("et à Marseille ?", "°c"), "je prends un parapluie ou pas du coup ?"]),
("actu", [O("quoi de neuf dans le monde ?", r"\[1\]"), "tu peux m'en dire plus sur la première ?", "ok et en cinéma ?"]),
("recherche", [O("qui a gagné la dernière coupe du monde de foot ?", r"\[1\]|espagne|argentine|france|bresil|angleterre|allemagne|portugal"), "contre qui ?", "c'était où ?"]),
("prix", [O("ça coûte combien une RTX 5070 en ce moment ?", "€|euros?"), "c'est mieux que ma 4070 ?", "je change ou je garde ?"]),
("président", [O("c'est qui le président de la France ?", "macron"), "depuis quand ?", O("et avant lui ?", "hollande")]),
("cuisine", ["j'ai des œufs, des pâtes et du parmesan", "j'ai pas de lardons", "ok, combien de temps ?", "et si je rate la sauce ?"]),
("régime", ["je voudrais manger mieux", "je grignote le soir en montant mes vidéos", "j'aime pas les légumes", "bon, donne moi une seule chose à changer"]),
("panne", ["mon pc rame", "surtout quand je monte", "premiere pro", "j'ai 32 Go de ram", "et c'est quoi les proxys ?"]),
("raspberry", ["j'ai un raspberry pi 4 qui traîne, j'en fais quoi ?", "un truc utile pour mes tournages", "ouais le deuxième, ça se fait comment ?", "c'est dur ?"]),
("arduino", ["j'ai une led qui s'allume pas sur mon arduino", "oui avec une résistance", "elle est sur la broche 13", "ah c'était à l'envers", "merci !"]),
("philo", ["tu crois qu'on est seuls dans l'univers ?", "pourquoi ?", "moi je pense que non", "t'es toujours d'accord avec moi ou quoi ?"]),
("débat", ["la pellicule c'est mieux que le numérique", "non mais le grain quand même", "tu dis ça parce que t'es un ordinateur", "ok un point pour toi"]),
("contradiction", ["la Terre est plus grosse que le Soleil", O("si si je te jure", "soleil|non"), O("mon prof l'a dit", "soleil|terre|non|trompe")]),
("maths", [O("17 fois 23 ?", "391"), O("et la moitié ?", r"195[,.]5"), O("t'es sûr ?", r"195[,.]5|oui"), O("un tournage de 6 jours à 350 euros par jour ça fait combien ?", r"2[ .\u202f\xa0]?100")]),
("films", ["conseille moi un film", "un truc pas connu", "déjà vu", "encore déjà vu lol", "allez une dernière idée"]),
("musique", ["je cherche une musique pour un générique", "un truc électro un peu sale", "libre de droits", "où ça ?"]),
("cadeau", ["je sais pas quoi offrir à ma mère", "elle a 62 ans, elle aime le jardin", "elle a déjà tout", "budget 40 balles", "vendu !"]),
("triste", ["pff", "ma copine m'a quitté", "4 ans ensemble", "je sais même pas pourquoi", "merci de m'écouter"]),
("colère", ["j'en ai marre de ce client", "il change d'avis toutes les 5 minutes", "là il veut refaire tout le montage gratos", "je lui dis quoi ?", "plus sec"]),
("fatigue", ["je suis crevé", "je dors 5h par nuit", "j'ai trop de projets", "tous importants !", "ouais t'as raison"]),
("moqueur", ["t'es pas très malin toi", "claude est plus fort que toi", "ça te vexe ?", "allez je rigole"]),
("identité", [O("t'es qui ?", "gustave"), "t'es ChatGPT en fait ?", "tu sais faire quoi ?", "et qu'est-ce que tu sais pas faire ?", "tu te souviens de moi demain ?"]),
("affirmations", ["il fait beau aujourd'hui", "j'ai acheté un nouveau trépied", "un Sachtler", "il est super stable", "voilà"]),
("réponses courtes", ["on fait un jeu ?", "ok", "oui", "non", "stop"]),
("devinette", ["pose moi une devinette", "je sais pas", "un indice ?", "je donne ma langue au chat", "une autre"]),
("quiz", ["fais moi un quiz de cinéma, une question à la fois", "Kubrick", "suivante", "je sais pas", "j'ai combien de bonnes réponses ?"]),
("histoire", ["invente une histoire de 5 lignes avec un robot", "plus drôle", "maintenant le robot s'appelle Visi", "la suite ?"]),
("titre", ["trouve moi un titre pour un court métrage sur un cambrioleur maladroit", "plus court", "en anglais", "bof, trois autres"]),
("scénario", ["une scène : deux frères qui se parlent pas depuis 10 ans se retrouvent à l'hôpital", "écris juste le début", "le grand frère parle trop, coupe", "voilà c'est mieux"]),
("mail", ["écris un mail pour demander un devis à un loueur de caméras", "pour le 12 janvier, 2 jours", "moins formel", "signe Matthieu"]),
("traduction", [O("comment on dit « on tourne » en anglais ?", "roll|action|shoot"), O("et « coupez » ?", "cut"), "et en espagnol ?"]),
("change de sujet", ["c'est quoi le HDR ?", "au fait t'as vu l'heure ?", "bref le HDR, ça vaut le coup pour youtube ?", O("de quoi on parlait au début ?", "hdr")]),
("pronom", ["Christopher Nolan il a fait quoi ?", "c'est lequel son meilleur ?", "il dure combien de temps ?", "et il est où en streaming ?"]),
("fautes", ["tu peu maider a organisé ma semene", "jai 2 tournage et un montage", "lundi et jeudi les tournages", "le montage il fo 2 jour"]),
("sms", ["cc", "tfk", "jsp jmennuie", "mdr", "bon jte laisse"]),
("suite XIII", ["je développe une suite d'outils pour les tournages", "ça s'appelle SUITE XIII", "il manque quoi comme outil d'après toi ?", "j'ai déjà la call sheet", "développe la meilleure idée"]),
("argent", ["je facture combien pour une captation de théâtre ?", "2 caméras, une journée plus le montage", "je suis débutant", "il trouve ça trop cher"]),
("santé", ["j'ai mal au dos après les tournages", "je porte le steadicam", "un exercice ?", "ça me lance dans la jambe aussi"]),
("espace", ["c'est loin la lune ?", "et mars ?", "on y va quand ?", "tu voudrais y aller ?"]),
("répétition voulue", ["donne moi un proverbe", "répète ?", "j'ai pas compris", "un autre"]),
("bilan", ["on a bien bossé aujourd'hui", "la barre de son marche enfin", "demain on attaque les disques", "bonne nuit gustave"]),
]
LOT = [(n, [(x if isinstance(x, tuple) else (x, "")) for x in P]) for n, P in LOT]
MUR = r"(?:pas|aucun) (?:d')?acces (?:a |au |direct a )?(?:l')?(?:internet|web|la meteo)|ne (?:peux|suis) pas (?:acceder|me connecter|connecte|naviguer)|mes connaissances (?:sont|s'arretent)|en temps reel"
def cloche(q, attendu, r, fil, t):
    """Ce qui cloche à coup sûr dans cette réponse."""
    p = plat(r); F = []; n = len(r.split())
    if not r.strip(): return ["vide"]
    if (x := K.redite(r, fil, q)) >= .4: F.append("REDITE %d %%" % (100 * x))
    if attendu and not re.search(attendu, p): F.append("ATTENDU « %s »" % attendu)
    if re.search(MUR, p): F.append("MUR « %s »" % re.search(MUR, p).group(0))
    if re.search(TICS, p): F.append("tic « %s »" % re.search(TICS, p).group(0))
    if re.search(r"\b(?:vous|votre|vos)\b", p.replace("rendez-vous", "")) and not re.search(r"«[^»]*\b(?:vous|votre)|objet|cordialement|bonjour", p): F.append("vouvoiement")
    if len(re.findall(r"\b(?:the|and|you|is|of|with)\b", p)) > 6: F.append("anglais")
    if n > (90 if len(q.split()) < 7 else 230): F.append("%d mots" % n)
    if len(re.findall(r"[\u4e00-\u9fff\u0400-\u04ff]", r)): F.append("autre alphabet")
    if re.search(r"\w$", r.strip()) and n > 25 and "http" not in r[-90:]: F.append("coupé")
    if t > 60: F.append("%d s" % t)
    return F
def dialoguer(LOT, tuteur=None):
    pr = moteur(); G.chauffer(); G.regler(renfort="non"); J = []; T = []; L = [x for i, x in enumerate(LOT) if i % N == I - 1 and (not MOTS or any(m in x[0] for m in MOTS))]
    try:
        for nom, P in L:
            monde(); e = Ecran(); d = C.Dialogue(e, moteur=lambda: (G.API, "gustave", "")); print("\n── " + nom); tours = []
            for q, attendu in P:
                n = len(e.dits); t = time.time(); garde = threading.Timer(240, lambda: d.arret.arreter()); garde.start()
                try: d.demander(q)
                except Exception as x: print("   !! %r" % x)
                garde.cancel(); t = time.time() - t; r = "\n".join(e.dits[n:]); fil = [m for m in d.messages]; F = cloche(q, attendu, r, fil, t); T.append(t); tours.append({"moi": q, "gustave": r, "s": round(t, 1), "cloche": F})
                print("   (%.1f s)%s" % (t, "   !! " + " ; ".join(F) if F else ""), flush=True)
            J.append(dict({"nom": nom, "tours": tours}, **({"tuteur": tuteur[nom]} if tuteur else {})))
    finally: G.arreter(pr)
    X = [(c["nom"], x) for c in J for x in c["tours"]]; T.sort(); F = {}
    for _n, x in X:
        for y in x["cloche"]: k = y.split(" ")[0] if not y[0].isdigit() else "long"; F[k] = F.get(k, 0) + 1
    print("\n== CAUSERIE %s : %d conversations, %d réponses, %d sans rien à signaler · %.1f s par réponse (médiane)\n   %s" % (PALIER, len(J), len(X), sum(not x["cloche"] for _n, x in X), T[len(T) // 2] if T else 0, ", ".join("%s %d" % k for k in sorted(F.items(), key=lambda k: -k[1])) or "rien"))
    print("LECTURE " + json.dumps(J, ensure_ascii=False))
if __name__ == "__main__": dialoguer(LOT)
