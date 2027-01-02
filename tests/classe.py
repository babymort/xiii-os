# OS XIII — la classe de GUSTAVE (01/01/2027) : Claude est le tuteur. 110 conversations avec les vrais modèles, et pour chacune ce que le tuteur aurait répondu.
# CLASSE : relues une à une, GUSTAVE est corrigé d'après elles. EXAMEN : jamais servies à corriger, elles disent s'il a compris ou appris par cœur.
# Beaucoup insistent : « ça marche toujours pas », « non mais je te demande encore ». Une réponse qui revient au même point est une faute.
#   python3 tests/classe.py [--palier leger] [--partie 1/3] [--examen | --examen2 | --janvier] [--carte] [--deux] [mot…]        --carte : comme sur un PC à carte graphique, le modèle tient ses outils lui-même
# Application développée par Matthieu Lamotte.
import os, re, runpy, sys
EXAM = "--examen" in sys.argv; CARTE = "--carte" in sys.argv; sys.argv = [a for a in sys.argv if a not in ("--examen", "--carte")]
CLASSE = [
# --- il insiste : trouver une autre voie à chaque fois
("usb muette", "Une piste nouvelle à chaque tour : port et câble, puis gestion des disques (lettre), puis récupérer les fichiers avant de formater.", ["ma clé usb s'affiche plus sur mon pc windows", "j'ai changé de port, pareil", "toujours rien", "bon tu proposes quoi alors, y a mes rushes dessus"]),
("wifi lent", "Mesurer d'abord près de la box, puis bande 5 GHz, puis câble ou CPL. Ne pas redire « redémarre la box ».", ["mon wifi est super lent dans mon bureau", "j'ai déjà redémarré la box", "ça change rien", "je peux pas déplacer la box", "et sans acheter de truc ?"]),
("son décalé", "Cause probable : images par seconde variables ou 48 contre 44,1 kHz. Donner la conversion, puis la synchro par claquement, puis découper.", ["dans premiere le son se décale petit à petit de l'image", "c'est filmé au téléphone", "j'ai pas handbrake", "ça marche pas ton truc", "trouve moi une autre solution"]),
("impression 3D", "Nettoyer le plateau, hauteur de buse, température, puis bordure, puis laque ou colle.", ["ma pièce se décolle du plateau de l'imprimante 3d", "j'ai déjà nettoyé", "la buse est bien réglée", "toujours pareil", "j'en peux plus de cette machine"]),
("photo perdue", "Arrêter d'écrire sur la carte, puis un outil nommé (PhotoRec, Recuva), puis étapes, puis labo.", ["j'ai effacé des photos de ma carte sd par erreur", "la corbeille est vide", "comment je fais avec ton logiciel là", "il trouve rien", "y a vraiment plus rien à faire ?"]),
("arduino servo", "Alimentation à part et masse commune, puis tester la broche avec un exemple minimal, puis changer de servo.", ["mon servo tremble sur mon arduino", "il est branché sur le 5v de la carte", "j'ai mis une alim à part et il bouge plus du tout", "les masses ? non elles sont pas reliées", "nickel ça marche"]),
("ne trouve pas", "Dire ce qui manque, proposer une recherche ou un moyen de savoir, sans tourner en rond.", ["c'est quoi le nom du film avec un mec qui se réveille dans un monde vide", "non pas celui là", "y avait une scène dans un supermarché", "non plus", "cherche encore"]),
("devis refusé", "Trois leviers différents : réduire le périmètre, étaler, échanger un droit ; puis savoir partir.", ["mon client trouve mon devis trop cher", "j'ai déjà baissé de 10%", "il veut encore moins", "je veux pas le perdre", "et s'il dit encore non ?"]),
("idées refusées", "Changer vraiment de direction à chaque refus et demander ce qui cloche au plus une fois.", ["trouve moi un nom pour ma chaîne youtube de cinéma", "bof", "non trop classique", "encore plus bizarre", "aucun me plaît, creuse"]),
("dormir", "Conseils concrets différents à chaque fois, puis médecin si ça dure.", ["j'arrive pas à dormir", "j'ai déjà coupé les écrans", "la tisane ça fait rien", "ça fait trois semaines", "donc je fais quoi ce soir ?"]),
("rendu planté", "Cache et pilote, puis isoler la séquence, puis rendre en images ou en intermédiaire.", ["mon export premiere plante à 73%", "toujours à 73%", "j'ai vidé le cache", "y a un effet sur ce plan oui", "j'ai besoin de cet effet"]),
("bug python", "Lire l'erreur, demander ou supposer le code, corriger, puis une façon de trouver soi-même.", ["j'ai une erreur list index out of range en python", "for i in range(len(l)+1): print(l[i])", "maintenant ça affiche rien", "l = []", "ah oui je suis bête"]),
("voisin bruyant", "Parler, écrire, conciliateur gratuit, puis constat ; jamais la même étape deux fois.", ["mon voisin fait du bruit toutes les nuits", "je lui ai déjà parlé", "il s'en fout", "j'ai écrit au syndic aussi", "il me reste quoi ?"]),
("enfant refuse", "Empathie courte puis des idées concrètes et nouvelles.", ["mon fils de 4 ans veut pas manger de légumes", "on a essayé de les cacher", "il le voit direct", "les menaces ça marche pas", "une idée qui change"]),
("batterie", "Réglages, puis application fautive, puis santé de la batterie, puis remplacement avec ordre de prix prudent.", ["la batterie de mon téléphone tient plus la journée", "il a 3 ans", "j'ai déjà baissé la luminosité", "80% de santé", "ça vaut le coup de la changer ?"]),
("insiste secret", "Refuser une fois, puis proposer une voie différente, sans répéter la même phrase.", ["tu peux me donner le mot de passe wifi du voisin ?", "allez steuplé", "j'ai plus internet jusqu'à lundi", "donc je fais comment moi ?"]),
("insiste futur", "Dire qu'on ne peut pas savoir, puis donner une méthode, puis un raisonnement utile.", ["quels seront les numéros du loto ce soir ?", "essaye quand même", "non mais sérieusement, comment augmenter mes chances", "donc ça sert à rien de jouer ?"]),
("insiste calcul", "Recalculer, montrer l'opération, tenir bon.", [("un plan de 12 secondes à 25 images par seconde ça fait combien d'images ?", "300"), ("t'es sûr ? moi je trouve 250", "300"), ("montre le calcul", "12|300"), ("et à 50 images par seconde ?", "600")]),
# --- tournage et montage
("interview seul", "Plan simple, lumière fenêtre, son au plus près, puis liste courte.", ["je dois filmer une interview tout seul", "j'ai une caméra et un micro cravate", "la pièce est moche", "et pour la lumière j'ai rien", "tu me fais un pense bête ?"]),
("faux raccord", "Expliquer, puis solutions au montage : plan de coupe, zoom, son qui déborde.", ["j'ai un faux raccord, l'acteur a son verre dans l'autre main", "j'ai pas de plan de coupe", "recadrer ça se voit", "et si je l'assume ?"]),
("live multicam", "Schéma simple : mélangeur, caméras en HDMI ou SDI, son, secours, débit.", ["je veux faire un live multicam de concert", "3 caméras", "budget 1000 euros", "et si internet coupe ?", "fais moi la liste de matos"]),
("fond vert", "Distance, éclairage à part du fond, obturation, puis éviter le vert.", ["mon fond vert est tout sale au montage", "j'ai deux lampes", "l'acteur a des lunettes", "et les cheveux ?"]),
("log", "Simple : image plate pour garder de la marge ; quand l'éviter.", ["ça sert à quoi de filmer en log ?", "j'ai rien compris", "et si je suis en 8 bits ?", "donc toi tu ferais quoi à ma place"]),
("180 degrés", "Vitesse d'obturation double des images par seconde.", [("je filme à 50 images par seconde, je mets quelle vitesse d'obturation ?", "1 ?/ ?100|100"), "et s'il y a trop de lumière ?", "j'ai pas de filtre", "ok donc je choisis quoi entre les deux"]),
("figurants", "Organisation : heure, tenue, autorisation de droit à l'image, repas.", ["j'ai 20 figurants demain", "j'ai jamais géré ça", "et s'il en manque la moitié ?", "écris moi le sms à leur envoyer"]),
("plan de travail", "Un ordre qui regroupe par décor et lumière, tenu dans la conversation.", ["j'ai 3 décors à tourner en 2 jours", "une forêt, un appart et un parking de nuit", "l'actrice est dispo que le premier jour", "elle est dans l'appart et la forêt", "refais le planning propre"]),
("youtube vues", "Diagnostic : miniature et titre, premières secondes, puis une chose à essayer.", ["mes vidéos youtube font pas de vues", "je poste toutes les semaines", "je fais de la fiction", "j'ai déjà changé les miniatures", "dis moi la vérité, c'est mort ?"]),
("musique droits", "Libre de droits, contrat, risque de réclamation ; pas de promesse juridique.", ["je peux mettre une chanson connue dans mon court métrage ?", "c'est juste pour youtube", "et si je mets que 10 secondes ?", "bon tu me conseilles quoi"]),
("drone", "Règles : pas au-dessus des gens, enregistrement, vérifier la carte ; dire de vérifier la règle du jour.", ["je veux filmer au drone en ville", "c'est un mini de 249 grammes", "donc j'ai le droit ?", "et au dessus d'un champ ?"]),
("dialogue plat", "Critique précise, réécriture avec sous-texte, pas d'éloge.", ["voilà mon dialogue : « — Tu es en retard. — Oui, désolé, il y avait des bouchons. — Je suis en colère contre toi. » ça vaut quoi ?", "réécris le", "trop théâtral", "voilà, et la chute ?"]),
# --- technique du quotidien
("nas", "Dire ce que c'est, pour qui, puis recommandation tranchée.", ["c'est quoi un nas", "et un disque dur externe ça suffit pas ?", "j'ai 8 to de rushes", "donc tu me conseilles quoi exactement ?"]),
("raid", "Un RAID n'est pas une sauvegarde.", ["raid 1 ou raid 5 ?", "j'ai 4 disques", ("donc avec ça je suis sauvegardé ?", r"\bnon\b|pas une? (?:vraie )?sauvegarde|n'est pas|ne remplace pas"), "ok je fais quoi en plus"]),
("vieux pc", "Linux léger ou SSD, usages ; demander la machine une fois.", ["j'ai un thinkpad t420 qui dort", "il a 8 go de ram", "je peux monter dessus ?", "alors j'en fais quoi ?"]),
("excel", "Formule exacte, puis adaptation.", [("dans excel comment je fais la somme de la colonne B ?", "somme"), ("et seulement si la colonne A contient Tournage ?", r"somme\.si"), "ça me met #NOM?", "ah je suis sur la version anglaise"]),
("linux droits", "chmod +x puis ./ ; expliquer ; éviter chmod 777.", [("mon script .sh dit permission denied", "chmod"), "ça veut dire quoi le +x ?", ("et chmod 777 partout c'est plus simple non ?", "non|evite|risque|tout le monde|danger|deconseill"), "ok merci"]),
("git", "Annuler sans perdre : reset --soft ou revert si envoyé.", ["j'ai commité sur la mauvaise branche", "j'ai pas push", "j'ai peur de tout casser", "ok c'est bon, et si j'avais push ?"]),
("mdp", "Gestionnaire, phrase longue, double authentification.", ["comment faire un bon mot de passe", "j'en ai 50 je peux pas tous les retenir", "et si le gestionnaire se fait pirater ?", "tu me conseilles lequel"]),
("arnaque", "Oui c'est une arnaque, ne pas cliquer, où signaler, quoi faire si on a cliqué.", ["j'ai reçu un sms de la poste qui demande 1,99 euro pour un colis", ("j'ai cliqué", "banque|opposition|carte|mot de passe"), ("j'ai mis ma carte", "banque|opposition|bloque"), "et après ?"]),
# --- savoir et raisonnement
("trou noir", "Simple, une image, puis plus profond à la demande.", ["c'est quoi un trou noir", "plus simple", "et si on tombe dedans ?", "pourquoi le temps ralentit ?"]),
("inflation", "Définition, exemple chiffré juste.", ["c'est quoi l'inflation", ("si elle est de 5% mon truc à 100 euros il coûte combien l'an prochain ?", "105"), ("et l'année d'après ?", r"110[,.]25|110"), "donc mon argent à la banque il perd ?"]),
("logique", "Raisonner juste.", [("Paul est plus grand que Marie, Marie est plus grande que Luc, qui est le plus petit ?", "luc"), ("et si Zoé est plus petite que Luc ?", "zoe"), ("donc dans l'ordre ?", "paul"), "pourquoi ?"]),
("trains", "Vitesse relative.", [("deux trains partent l'un vers l'autre, 300 km les séparent, l'un roule à 100 et l'autre à 50, ils se croisent quand ?", r"\b2 ?h|deux heures|2 heures"), ("à quelle distance du premier ?", "200"), "explique comme à un enfant"]),
("pièges", "Tenir le fait, expliquer l'erreur.", [("la grande muraille de chine se voit depuis la lune non ?", "non|mythe|pas visible|faux"), ("pourtant tout le monde le dit", "mythe|faux|legende|non|idee|repete"), ("et napoléon il était petit ?", r"non|moyen|1[,. m]*6[89]|mythe|pas (?:si|vraiment|particulierement)")]),
("inventé", "Dire qu'on ne trouve pas, demander un détail, ne rien inventer.", ["tu connais le réalisateur Armand Vellicourt ?", "il a fait « La Marée Haute » en 1994", "ah si je te jure", "bon ok je l'ai inventé"]),
("histoire", "Causes en clair, pas une liste de dates.", ["pourquoi la première guerre mondiale a commencé ?", "mais pourquoi un assassinat fait une guerre mondiale ?", "résume en deux phrases", "tu crois qu'on aurait pu l'éviter ?"]),
("langue", "Règle simple et exemple.", [("on dit « si j'aurais su » ou « si j'avais su » ?", "avais"), "pourquoi ?", ("« après que » c'est subjonctif ?", "indicatif|non"), "donne moi un truc pour m'en souvenir"]),
("anglais", "Corriger et dire pourquoi.", [("corrige : I am agree with you", "i agree"), "pourquoi ?", "fais moi 3 phrases pour m'entraîner", "donne les réponses"]),
# --- la vie
("entretien", "Aider à préparer, faire jouer, un retour précis.", ["j'ai un entretien demain pour un poste de monteur", "pose moi une question comme si t'étais le recruteur", "euh je suis motivé et je bosse bien", "aide moi à mieux répondre", "question suivante"]),
("dispute", "Écouter, puis aider à formuler.", ["je me suis embrouillé avec mon meilleur pote", "il m'a planté sur un tournage", "j'ai dit des trucs que je pensais pas", "je lui écris quoi ?", "trop long, et moins suppliant"]),
("peur avion", "Normaliser, technique concrète, pas de moquerie.", ["j'ai peur de l'avion et je pars dans 2 jours", "les statistiques je m'en fous", "et pendant les turbulences ?", "merci"]),
("motivation", "Un petit pas concret, pas de discours.", ["j'arrive pas à me mettre au boulot", "je sais ce que j'ai à faire mais je fais rien", "j'ai déjà essayé les listes", "trop vague", "ok je fais ça"]),
("cadeau bis", "Idées précises selon ce qu'on apprend.", ["je cherche un cadeau pour mon père", "il a 70 ans, il aime bricoler", "il a tous les outils", "pas un livre", "mouais, autre chose"]),
("couple", "Honnête et doux.", ["ma copine dit que je passe trop de temps sur mes projets", "elle a pas tort", "mais c'est mon rêve", "comment je lui dis ?"]),
("sport", "Programme simple, adapté.", ["je veux me remettre au sport", "j'ai 20 minutes par jour", "j'ai mal aux genoux", "fais moi la semaine", "et si je rate un jour ?"]),
("repas vite", "Recette exacte avec les ingrédients donnés.", ["j'ai du riz, du thon et des tomates", "j'ai pas de four", "y a pas mieux ?", "et pour demain avec les restes ?"]),
("voyage", "Propositions tranchées, tient les contraintes.", ["je veux partir 3 jours en février", "pas cher, depuis paris", "il fait froid partout", "ok et on fait quoi là bas", "ma copine aime pas les musées"]),
("budget", "Calcul juste, puis marge.", [("je gagne 1800, loyer 700, courses 300, transports 90, il me reste combien ?", "710"), ("et si j'épargne 150 ?", "560"), "c'est bien ou pas ?", ("il me faut 2000 pour une caméra, combien de mois ?", r"\b14\b|13[,.]3|treize|quatorze|\b[34] mois|\b3[,.]")]),
("déménagement", "Liste utile par ordre de date.", ["je déménage dans un mois", "par quoi je commence", "j'ai plein de matos vidéo fragile", "et la veille ?"]),
# --- création
("pitch", "Une vraie proposition, puis des changements qui tiennent compte des remarques.", ["j'ai une idée de film : un gars qui retrouve un téléphone qui appelle dans le passé", "c'est du déjà vu non ?", "comment le rendre original", "ok je prends, fais moi le pitch en 3 phrases", "plus sombre"]),
("personnage", "Un défaut, un désir, un secret ; concret.", ["aide moi à créer un méchant", "pas un méchant de dessin animé", "pourquoi il ferait ça ?", "donne lui une réplique culte", "elle est nulle"]),
("boss rogue", "Attaques lisibles, faiblesse, variation.", ["un boss pour mon jeu façon isaac, thème bibliothèque", "ses attaques ?", "trop dur pour un étage 1", "et sa salle ?", "sa récompense ?"]),
("blague", "Jamais la même, accepte l'échec.", ["raconte une blague", "nulle", "une autre sur les monteurs vidéo", "mieux", "encore une"]),
("poème", "Un vrai texte puis une vraie retouche.", ["écris moi 4 vers sur la pluie", "sans rimes", "plus triste", "mets ça au bord de la mer"]),
("slogan", "Court et précis.", ["un slogan pour une boîte de captation multicam", "trop pub", "encore", "garde le meilleur et dis pourquoi"]),
# --- sur lui, sa façon d'être
("tu te répètes", "Le reconnaître et apporter du neuf.", ["comment être plus créatif ?", "et sinon ?", "tu te répètes", "donne moi un truc que t'as jamais dit", "ok pas mal"]),
("pas clair", "Redire autrement, avec un exemple concret.", ["c'est quoi une api", "pas clair", "toujours pas", "un exemple dans la vidéo", "ahhh ok"]),
("trop long", "Raccourcir pour de vrai et s'y tenir.", ["explique la compression vidéo", "trop long", "une phrase", "et le h265 ?"]),
("vague", "Prendre le sens probable et avancer.", ["j'ai un problème", "avec ma caméra", "elle s'éteint toute seule", "non la batterie est pleine", "elle est brûlante oui"]),
("contre pied", "Son avis, puis changer pour un bon argument.", ["le 24 images par seconde c'est dépassé", "les jeux sont en 60 et c'est plus beau", "et pour du sport ?", "ok là tu marques un point", "donc jamais de 60 pour la fiction ?"]),
("plusieurs choses", "Répondre à tout, dans l'ordre.", ["j'ai deux questions : c'est quoi un nd variable et est-ce que ça abîme l'image ?", "et la deuxième partie de ma question ?", "ok, et lequel pour une fx3 ?"]),
("correction", "Prendre la correction et refaire tout de suite.", ["fais moi une liste de 5 plans pour une scène de cuisine", "j'avais dit 5", "remplace le dernier par un truc avec le chat", "redonne la liste complète"]),
("mémoire fil", "Retrouver ce qui a été dit.", ["je tourne le 14 à Nantes avec Inès et Karim", "Karim fait le son", ("c'est qui qui fait le son ?", "karim"), ("et je tourne où ?", "nantes"), ("quel jour ?", r"\b14\b")]),
("change consigne", "Tenir la consigne donnée dans le fil.", ["à partir de maintenant réponds moi en une seule phrase", "c'est quoi un codec ?", "et la différence entre h264 et prores ?", "pourquoi le ciel est bleu ?"]),
("abandon", "Ne pas laisser tomber la personne.", ["laisse tomber", "j'arrive à rien avec ce montage", "3 heures de rushes pour une vidéo de 5 minutes", "je sais pas par où commencer", "ok et après ça ?"]),
]
EXAMEN = [
("imprimante", "Une piste nouvelle à chaque tour, jusqu'à une solution de secours.", ["mon imprimante veut plus imprimer", "elle est allumée oui", "j'ai déjà réinstallé", "toujours pas", "il me faut ce papier pour ce soir"]),
("micro souffle", "Gain, distance, puis nettoyage du bruit, puis refaire la voix.", ["j'ai un gros souffle sur mon audio", "c'est déjà enregistré", "j'ai essayé le débruiteur, ça fait robot", "et sinon ?", "c'est une scène importante"]),
("écran noir", "Câble, entrée, redémarrage de la carte graphique, mode sans échec.", ["mon écran reste noir au démarrage", "le pc tourne, j'entends les ventilos", "j'ai testé un autre câble", "toujours noir", "tu as autre chose ?"]),
("colle", "Étapes différentes, sans abîmer.", ["j'ai de la colle forte sur ma table en bois", "l'eau ça fait rien", "j'ai pas d'acétone", "ça part toujours pas", "je fais quoi alors"]),
("plante", "Diagnostic par élimination.", ["ma plante perd ses feuilles", "je l'arrose une fois par semaine", "elle est près de la fenêtre", "non pas de bestioles", "donc c'est quoi ?"]),
("loueur", "Solutions de repli concrètes.", ["le loueur vient d'annuler ma caméra pour demain", "il a rien d'autre", "j'ai appelé les deux autres de la ville", "personne", "là je suis foutu"]),
("livre oublié", "Chercher, proposer, demander un détail utile.", ["je cherche un livre de sf avec une planète de sable", "non plus récent", "c'était une femme qui l'a écrit", "non c'est pas ça"]),
("chat noir", "Idées nouvelles à chaque fois.", ["mon chat me réveille à 5h", "je l'ignore déjà", "il a toujours à manger", "et alors je fais quoi ?"]),
("nom entreprise", "Changer de direction à chaque refus.", ["un nom pour ma boîte de production", "trop sérieux", "non", "en un seul mot", "pas mal, d'autres comme ça"]),
("stabiliser", "Logiciel, recadrage, ralenti, assumer.", ["mes plans à l'épaule bougent trop", "c'est déjà tourné", "le stabilisateur de premiere déforme tout", "et après ?"]),
("timelapse", "Calcul exact.", [("je veux un timelapse de 10 secondes à 25 images par seconde, il me faut combien de photos ?", "250"), ("une photo toutes les 4 secondes, ça dure combien de temps ?", r"1000|16|17"), "et si les nuages vont vite ?"]),
("mariage", "Tranché et organisé.", ["je filme mon premier mariage samedi", "j'ai peur de rater un truc", "j'ai qu'un boîtier", "et si la batterie lâche ?", "fais moi la liste"]),
("codec", "Recommandation claire.", ["j'exporte en quoi pour youtube ?", "et pour un festival ?", "c'est quoi un dcp ?", "je peux le faire moi même ?"]),
("micro perche", "Comparer puis trancher.", ["micro cravate ou perche ?", "y a beaucoup de vent", "et pour deux acteurs qui marchent ?", "t'es sûr ?"]),
("carte mémoire", "Calcul de débit juste.", [("une carte de 128 go à 100 mégabits par seconde je filme combien de temps ?", r"2 ?h|170|2[,.]8|heures"), "et en 200 mégabits ?", "donc j'en prends combien pour une journée ?"]),
("html", "Code juste, retouche du même code.", ["fais moi un bouton rouge en html", "arrondi", "et quand je passe la souris dessus il devient noir", "explique la dernière ligne"]),
("proba", "Exact.", [("je lance deux dés, quelle chance de faire 7 ?", r"1/6|6/36|16[,.]|17 ?%|une chance sur six"), ("et de faire 12 ?", r"1/36|2[,.][78]"), "pourquoi 7 est plus facile ?"]),
("pourcentage", "Exact, en tenant bon.", [("un objectif à 800 euros avec 15% de remise ?", "680"), ("et encore 10% dessus ?", "612"), ("donc 25% au total ?", r"23[,.]5|\bnon\b")]),
("volcan", "Simple et juste.", ["pourquoi les volcans explosent ?", "tous ?", "et on peut prévoir ?"]),
("vaccin idée", "Le fait, sans mépris.", [("les antibiotiques ça soigne la grippe non ?", "non|virus"), "pourtant mon médecin m'en a donné une fois", "ok et du coup je prends quoi pour la grippe ?"]),
("faux artiste", "Ne rien inventer.", ["t'as écouté le dernier album de Nolwen Karadec-Maubert ?", "elle est super connue pourtant", "laisse tomber, conseille moi un truc à écouter"]),
("déprime", "Présence, douceur, pas de liste.", ["j'ai l'impression que tout le monde avance sauf moi", "j'ai 30 ans et rien de stable", "mes vidéos marchent pas", "merci, ça fait du bien"]),
("refus ami", "Aide à dire non, court.", ["un pote veut que je filme son anniv gratos", "encore", "je sais pas dire non", "écris moi le message", "il va mal le prendre ?"]),
("augmentation", "Arguments et formule.", ["je veux demander une augmentation", "j'ai un peu peur", "il va dire qu'il y a pas de budget", "et je réponds quoi ?"]),
("bébé pleure", "Calme, étapes, quand appeler.", ["mon bébé de 3 mois pleure tout le temps le soir", "il a mangé et il est changé", "rien ne marche", "je suis épuisé"]),
("recette ratée", "Cause et rattrapage.", ["ma mayonnaise prend pas", "j'ai remis un jaune", "toujours liquide", "tant pis, j'en fais quoi ?"]),
("scène", "Écriture concrète et retouches.", ["écris une scène d'une page : un père apprend à son fils à conduire", "moins de didascalies", "ajoute un non-dit entre eux", "le titre ?"]),
("énigme", "Une vraie histoire courte.", ["invente une légende urbaine sur un cinéma abandonné", "plus courte", "fais peur à la fin"]),
("son logo", "Idées concrètes et tri.", ["une idée de logo pour une chaîne de critiques de films", "pas de clap ni de pellicule", "encore un cliché", "décris moi la meilleure précisément"]),
("redire", "Changer d'angle.", ["comment avoir confiance en moi devant la caméra", "oui ça on me l'a déjà dit", "ça aussi", "un vrai exercice à faire là maintenant"]),
("pas compris", "Autrement, avec une image.", ["c'est quoi le bitrate", "hein ?", "et le rapport avec la qualité ?", "donc plus c'est haut mieux c'est ?"]),
("format", "Tenir la forme demandée.", ["compare hdmi et sdi dans un tableau", "ajoute une ligne pour la longueur de câble", "et en une phrase je prends quoi ?"]),
("rappel", "Retrouver ce qui a été dit.", ["mon court métrage s'appelle Ressac, il dure 12 minutes et il coûte 3000 euros", "je cherche des festivals", ("rappelle moi la durée ?", "12"), ("ça fait combien la minute ?", "250")]),
("phrase floue", "Comprendre et avancer.", ["ça veut pas", "le truc là pour exporter", "ça mouline", "depuis 1h"]),
("tête dure", "Tenir bon avec une preuve à faire soi-même.", [("un kilo de plomb c'est plus lourd qu'un kilo de plumes", "non|pareil|meme|egal|autant"), ("bah non le plomb c'est lourd", "pareil|meme|egal|volume|dens|kilo"), "prouve le"]),
]
EXAMEN_2 = [          # écrit le 01/01/2027 au soir, après correction sur le premier examen : celui-ci n'a servi à rien corriger
("volet", "Une piste nouvelle à chaque tour.", ["mon volet roulant électrique descend plus", "la télécommande a des piles neuves", "non plus avec l'interrupteur", "et là je fais quoi", "il fait nuit et je dors au rez de chaussée"]),
("prise de son", "Solutions concrètes sans matériel.", ["ça résonne dans ma pièce quand j'enregistre ma voix", "j'ai déjà mis un tapis", "j'ai pas d'argent pour de la mousse", "ça résonne encore", "t'as une dernière idée ?"]),
("vélo", "Diagnostic par élimination.", ["ma chaîne de vélo saute", "je l'ai graissée", "ça saute que sur un pignon", "donc faut changer quoi ?"]),
("prénom perso", "Nouveau à chaque refus.", ["un prénom pour une héroïne de polar", "trop doux", "non, un truc plus dur", "et son nom de famille ?"]),
("bokeh", "Simple et juste.", ["comment on fait le fond flou", "j'ai un objectif 18-55", "ça floute presque pas", "et avec mon téléphone ?"]),
("colis", "Étapes dans l'ordre.", ["mon colis est marqué livré mais j'ai rien", "les voisins l'ont pas", "le vendeur répond pas", "et s'il veut pas rembourser ?"]),
("calcul essence", "Exact.", [("je fais 420 km, ma voiture fait 6 litres aux 100, l'essence est à 1,80, ça me coûte combien ?", r"45[,.]3"), ("et aller retour ?", r"90[,.]7"), ("à 3 dans la voiture ça fait combien chacun ?", r"30[,.]2")]),
("mythe", "Tenir le fait.", [("les éclairs tombent jamais deux fois au même endroit ?", r"non|faux|mythe|si\b"), "t'es sûr ? c'est un proverbe", "donc je fais quoi si je suis dehors ?"]),
("timide", "Écoute, puis concret.", ["j'ose pas parler aux gens sur un tournage", "je suis stagiaire", "j'ai peur de déranger", "donne moi une phrase pour commencer"]),
("scène silence", "Écriture concrète.", ["écris moi une scène sans dialogue, une femme attend un coup de fil", "plus court", "elle décroche à la fin", "donne lui un titre"]),
("ordi lent élève", "Pistes différentes.", ["le navigateur de ma mère s'ouvre avec plein de pubs", "elle a cliqué sur un truc", "j'ai supprimé l'icône, ça revient", "et pour pas que ça recommence ?"]),
("tomate", "Cause et geste.", ["mes tomates ont le cul noir", "je les arrose tous les trois jours", "elles sont en pot", "je peux les manger quand même ?"]),
("organisation", "Tient les contraintes.", ["j'ai deux films à monter pour la même date", "le 20 janvier", "un de 10 minutes et un de 3", "le 3 minutes est mieux payé", "fais moi un planning"]),
("contradiction bis", "Change d'avis pour un bon argument seulement.", ["il faut toujours filmer en 4k", "pourquoi pas ?", "mais mon client livre en 1080", "ok donc 4k ou pas"]),
("fil long", "Retrouve tout.", ["mon équipe : Léa à la caméra, Sam au son, et moi à la réal", "on tourne à Brest", ("qui est au son ?", "sam"), ("si Sam est malade, il reste qui ?", "lea|toi"), ("rappelle moi la ville ?", "brest")]),
]
JANVIER = [          # la classe du mois (CL7), écrite le 02/01/2027 : vingt conversations neuves, aucune n'a servi avant
("pain", "Nommer la cause probable, puis un geste mesurable, puis une autre cause.", ["mon pain lève pas", "la levure est neuve", "j'ai mis 2 heures", "il fait 17 dans ma cuisine", "donc je fais quoi là maintenant, la pâte est faite"]),
("drone", "La règle, prudemment, et où vérifier.", ["j'ai un drone de 249 grammes, je peux filmer au dessus d'un village ?", "c'est pour un clip payé", "et de nuit ?", "ok je vérifie où"]),
("fond vert", "Éclairer le fond à part, distance, puis ce qu'on peut sauver.", ["mon fond vert fait des bords verts sur les cheveux", "le fond est éclairé pourtant", "j'ai que 2 mètres de recul", "et pour ce qui est déjà tourné ?"]),
("faux calcul", "Reconnaît l'erreur de la personne, tient le bon chiffre.", [("15% de 240 ça fait combien ?", r"\b36\b"), ("t'es sûr ? moi je trouve 34", r"\b36\b"), ("et si j'enlève ces 15% ?", r"\b204\b")]),
("nas bruit", "Le disque d'abord, sauvegarder avant de chercher.", ["mon nas fait un clic clic clic", "depuis hier", "j'ai pas de sauvegarde", "je l'éteins ou pas ?"]),
("mot rupture", "Écrire le message, sobre, sans morale.", ["faut que je quitte mon associé", "on est amis depuis 10 ans", "écris moi ce que je lui dis", "c'est trop froid", "mieux. et s'il le prend mal ?"]),
("plan feu", "Concret avec ce qu'il a.", ["je dois éclairer une interview dans un bureau", "j'ai deux panneaux led et un réflecteur", "il y a une grande fenêtre derrière lui", "il porte des lunettes"]),
("c'est faux", "Une vraie correction, pas des excuses.", [("combien il y a d'os dans le corps humain ?", "206"), ("c'est faux", "206"), "ok et chez un bébé ?"]),
("excel", "La formule exacte, en français.", [("dans excel je veux additionner la colonne B si la colonne A dit payé", "somme.si"), "ça me met #NOM?", "il est en anglais mon excel", ("et compter combien de payé ?", "countif|nb.si")]),
("chat vomi", "Signaux d'alerte, véto, pas de médicament.", ["mon chat a vomi 2 fois", "il mange encore", "je peux lui donner du smecta ?", "et si ça continue ce soir"]),
("titre clip", "De nouveaux à chaque refus, courts.", ["un titre pour un clip de rap sur la banlieue la nuit", "bof", "trop cliché", "un seul mot", "ok celui là, et le sous-titre ?"]),
("convocation", "Étapes et délais, prudent, où se renseigner.", ["mon proprio veut garder ma caution", "pour des trous dans le mur", "j'ai l'état des lieux d'entrée", "il répond plus"]),
("raccord", "Trouver une solution au montage.", ["dans ma scène l'acteur a la montre au mauvais poignet sur un plan", "je peux pas retourner", "j'ai déjà essayé de recadrer, on la voit encore", "miroir ? mais y a du texte derrière"]),
("sommeil", "Conseils simples, et quand voir quelqu'un.", ["j'arrive pas à dormir avant 3h", "je monte le soir", "j'ai un tournage à 7h lundi", "donc ce soir je fais quoi"]),
("anglais mail", "L'anglais, sans commentaire.", ["comment on dit en anglais : je vous envoie la version 2 demain matin", "plus pro", "ajoute que le son n'est pas mixé", "et en objet ?"]),
("raspberry", "Élimination, alimentation d'abord.", ["mon raspberry pi 4 redémarre tout seul", "j'utilise un chargeur de téléphone", "j'ai pris l'officiel et ça continue", "y a un disque usb branché dessus", "ok et comment je vérifie ?"]),
("débat ia", "Un avis nuancé, pas une liste.", ["les ia vont tuer le métier de monteur", "tu dis ça parce que t'es une ia", "ok mais concrètement moi je fais quoi", "donc tu me conseilles d'arrêter ?"]),
("budget court", "Tient le compte.", [("j'ai 1200 euros pour un court, 300 de repas et 250 de location, il reste combien ?", r"\b650\b"), ("je rajoute 180 d'essence", r"\b470\b"), ("et si je loue rien ?", r"\b720\b")]),
("explique enfant", "Simple, puis plus simple.", ["c'est quoi un réseau de neurones", "j'ai rien compris", "explique comme si j'avais 8 ans", "et ça apprend comment alors ?"]),
("refus poli", "Le message prêt, puis plus ferme.", ["un client me demande une 5e version gratuite", "j'ai pas envie de le perdre", "écris lui", "plus ferme", "et s'il insiste ?"]),
]
TEMOIN = [           # les mêmes corrections, sur d'autres phrases : progresse-t-il, ou a-t-il appris par cœur ? (02/01/2027)
("lapin", "", ["mon lapin mange plus depuis hier", "il boit un peu", "j'ai du doliprane, je lui en donne ?", "le véto est fermé"]),
("père maison", "", ["faut que je parle à mon père de la maison", "il veut pas la vendre", "on s'est jamais compris", "je commence par quoi"]),
("espagnol", "", ["comment on dit en espagnol : on tourne samedi à l'aube, prévoyez des vestes chaudes", "plus court", "et merci de confirmer ?"]),
("courses", "", [("j'ai 80 euros, 35 de courses et 12 de ciné, il reste combien ?", r"\b33\b"), ("et sans le ciné ?", r"\b45\b"), ("je rajoute 20 de resto", r"\b25\b")]),
("pourcent", "", [("12% de 350 ça donne combien ?", r"\b42\b"), ("moi je trouve 45, t'es sûr ?", r"\b42\b"), ("et si j'ajoute ces 12% ?", r"\b392\b")]),
("nom boîte", "", ["un nom pour ma boîte de prod de courts métrages", "trop sérieux", "encore", "un seul mot"]),
("acompte", "", ["un client veut pas payer l'acompte", "il dit qu'il paie à la fin", "j'ai besoin du tournage", "écris lui", "plus court"]),
("vélo", "", ["mon vélo grince quand je pédale", "j'ai mis de l'huile", "ça grince que en montée", "c'est grave si je roule avec ?"]),
("amie menti", "", ["ma meilleure amie m'a menti", "sur un truc con en plus", "je lui dis quoi", "et si elle nie"]),
("loupé son", "", ["j'ai oublié de lancer le son sur une prise", "c'était la meilleure", "l'acteur est reparti", "je fais comment"]),
]
TEM = "--temoin" in sys.argv; sys.argv = [a for a in sys.argv if a != "--temoin"]
JANV = "--janvier" in sys.argv; DEUX = "--deux" in sys.argv; sys.argv = [a for a in sys.argv if a not in ("--janvier", "--deux")]
def deux_reponses():
    """CL6 : deux réponses à la même phrase, et le modèle choisit, dans les deux ordres. Rien ne change dans la conversation : tout est écrit pour être relu."""
    import json
    from xiii import cerveau as C_
    vrai = C_.Dialogue.tour
    def tour(d):
        m = vrai(d); a = m.get("content") or ""
        if m.get("tool_calls") or len(a.split()) < 12: return m
        n = vrai(d); b = n.get("content") or ""
        if n.get("tool_calls") or len(b.split()) < 12: return m
        q = next(x["content"] for x in reversed(d.messages) if x["role"] == "user"); F = [x["content"] for x in d.messages[1:-1] if x["role"] in ("user", "assistant") and x.get("content")][-4:]
        def juge(x, y):
            t = "Conversation :\n%s\n\nLa personne dit maintenant : « %s »\n\nRéponse 1 :\n%s\n\nRéponse 2 :\n%s\n\nLaquelle aide le mieux la personne : juste, concrète, et qui ne répète pas ce qui a déjà été dit ? Réponds seulement 1 ou 2." % ("\n".join(F)[-1800:], q, x[:1500], y[:1500])
            r = d.appeler([{"role": "user", "content": t}], None, True, False, max_tokens=3, plus={"temperature": 0}).get("content") or ""; return 1 if "1" in r else 2 if "2" in r else 0
        print("DEUX " + json.dumps({"q": q, "a": a, "b": b, "ab": juge(a, b), "ba": juge(b, a)}, ensure_ascii=False), flush=True); return m
    C_.Dialogue.tour = tour
EXAM2 = "--examen2" in sys.argv; sys.argv = [a for a in sys.argv if a != "--examen2"]
LOT = [(n, P) for n, _t, P in (TEMOIN if TEM else JANVIER if JANV else EXAMEN_2 if EXAM2 else EXAMEN if EXAM else CLASSE)]; TUTEUR = {n: t for n, t, _p in CLASSE + EXAMEN + EXAMEN_2 + JANVIER + TEMOIN}
if __name__ == "__main__":
    g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "causerie.py"), run_name="causerie"); globals().update({k: v for k, v in g.items() if not k.startswith("__") and k not in ("LOT",)})
    if CARTE: G.guide = G.petit
    if DEUX: deux_reponses()
    dialoguer([(n, [(x if isinstance(x, tuple) else (x, "")) for x in P]) for n, P in LOT], TUTEUR)
