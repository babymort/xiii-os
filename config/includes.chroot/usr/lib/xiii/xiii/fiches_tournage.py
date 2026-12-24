# OS XIII — ce que GUSTAVE sait du tournage, écrit et vérifié une fois pour toutes. Un petit modèle invente facilement une vitesse
# d'obturation ou un micro qui n'existe pas : sur ces sujets il ne parle pas, le code sert la fiche, et calcule quand il y a un chiffre.
# Application développée par Matthieu Lamotte.
import re
from .francais import plat

# (ce qui doit être dans la question, sans accents ; ce que GUSTAVE répond)
FICHES = [
(r"contre-?\s?jour", """**Contre-jour, sans visage noir ni ciel brûlé :**
- Expose pour le visage, puis vérifie le ciel : zébra à 70 % sur la peau, 95 % pour les hautes lumières.
- Renvoie de la lumière sur le visage : réflecteur blanc ou panneau LED, juste à côté de la caméra.
- Cache le soleil derrière la tête ou un décor : le contour s'allume et l'image ne voile plus. Un pare-soleil aide.
- Tourne en log ou en RAW si ta caméra le permet, tu garderas plus de détails dans le ciel."""),
(r"(?:lumieres?|eclair\w*|projecteurs?|leds?).*(?:interview|entretien|portrait|visage|place\w*|dispos\w*|installe\w*)|(?:interview|portrait).*(?:lumieres?|eclair\w*)|trois points|3 points|key light", """**Éclairage d'interview en trois points :**
- **Principale** : à 45° du visage, un peu au-dessus des yeux, la plus douce possible (softbox ou diffuseur, près du sujet).
- **Débouchage** : de l'autre côté, deux à quatre fois moins fort. Un simple réflecteur blanc suffit souvent.
- **Contre** : derrière, en hauteur, à l'opposé de la principale, pour détacher la tête du fond.
- Une seule lampe ? Garde la principale douce, et mets un réflecteur en face.
- Même température de couleur partout, et éloigne le sujet du fond d'au moins 1,5 m."""),
(r"180\s?(?:degres|°)|regle des 180|axe des 180|saute d'axe|franchi\w* l'axe", """**Règle des 180 degrés :** trace une ligne imaginaire entre tes deux personnages et garde la caméra toujours du même côté.
- Ainsi, celui qui regarde vers la droite regarde vers la droite dans tous les plans, et on a l'impression qu'ils se parlent.
- Si tu passes de l'autre côté, ils semblent regarder dans la même direction.
- Pour changer de côté proprement : franchis la ligne pendant un mouvement de caméra, ou passe par un plan pile dans l'axe."""),
(r"diaphragme|ouverture (?:du|de l'|a f|en video)|(?:quelle|mon|bonne) ouverture|f/\d", """**Le diaphragme**, c'est la pupille de l'objectif.
- **Petit chiffre** (f/1.8) : grande ouverture, beaucoup de lumière, fond flou.
- **Grand chiffre** (f/11) : petite ouverture, peu de lumière, tout est net.
- D'un cran au suivant (f/2.8, f/4, f/5.6, f/8), la lumière est divisée par deux.
- Repères : f/2.8 pour une interview au fond flou, f/5.6 à f/8 pour un plan large ou un sujet qui bouge."""),
(r"profondeur de champ|fond flou|flou (?:d'arriere|derriere)|bokeh", """**Pour un fond bien flou :**
- Ouvre le diaphragme (f/2.8 ou moins).
- Prends une focale plus longue (50, 85 mm) et rapproche-toi du sujet.
- Éloigne le sujet du fond : c'est souvent ce qui compte le plus.
- En plein soleil, un filtre ND te permet de rester à grande ouverture."""),
(r"\bnd\b|filtre (?:nd|gris|neutre)|densite neutre", """**Le filtre ND** assombrit l'image sans changer les couleurs : tu gardes ton obturateur et ton ouverture en plein soleil.
- ND 0.3 enlève 1 diaph, 0.6 en enlève 2, 0.9 en enlève 3, 1.8 en enlève 6.
- Soleil franc, f/2.8, 1/50 : compte ND 1.8 à 100 ISO, et ND 2.7 à 800 ISO.
- Un ND variable est pratique, mais peut créer une croix sombre au maximum, surtout au grand-angle."""),
(r"balance des? blancs?|temperature de couleur|\bkelvins?\b", """**Balance des blancs :**
- Plein jour : 5600 K. Ombre ou ciel couvert : 6500 à 7500 K. Ampoules classiques et tungstène : 3200 K.
- Règle-la à la main, jamais en automatique : la couleur changerait au milieu du plan.
- Deux sources mélangées : choisis celle du visage, et corrige l'autre avec un filtre ou une LED réglable.
- Même réglage sur toutes les caméras."""),
(r"(?:quels?|mon|mes|les|monter|regler|en|haut) iso\b|\biso (?:natif|en|pour|\d)|c'est quoi l'iso|sensibilite|bruit (?:dans|numerique|a l'image)|image bruitee", """**ISO :** reste à la sensibilité native de ta caméra, c'est là que l'image est la plus propre.
- Trop sombre ? Dans l'ordre : ajoute de la lumière, ouvre le diaphragme, puis monte l'ISO.
- Beaucoup de caméras ont deux ISO natifs (800 et 12 800 sur une Sony FX6 en S-Log3) : passe directement au second plutôt que de t'arrêter entre les deux."""),
(r"\bmicros?\b|\bperche\b|cravate|\bhf\b|prise de son|enregistre\w* (?:la voix|le son)|son .*(?:interview|dehors|exterieur)", """**Quel micro pour une interview ?**
- **Micro-cravate (HF)** : le plus sûr dehors ou quand la personne bouge. À une main sous le menton, avec une bonnette à poils s'il y a du vent. Attention aux frottements de vêtement.
- **Perche** : le son le plus naturel. Juste hors cadre, 30 à 50 cm au-dessus de la bouche, pointée vers elle, avec une bonnette. Il faut quelqu'un pour la tenir ou un pied.
- L'idéal : les deux, chacun sur sa piste.
- Voix entre -18 et -12 dBFS, jamais plus haut que -6, et toujours un casque sur les oreilles."""),
(r"dbfs|niveau\w* (?:de |du |des )?(?:son|audio|voix|micro)|vu-?metre|sature", """**Niveaux du son à l'enregistrement :**
- Voix autour de -18 à -12 dBFS, crêtes à -6 au maximum. À 0, c'est saturé et irrécupérable.
- Enregistre une deuxième piste 10 à 12 dB plus bas, en sécurité.
- Au mixage : -23 LUFS pour la télévision, environ -14 LUFS pour le web."""),
(r"lufs|loudness|r128", """**Volume final (loudness) :**
- Télévision en Europe (EBU R128) : -23 LUFS, crêtes à -1 dBTP au plus.
- YouTube et la plupart des plateformes : environ -14 LUFS. Podcast : -16 LUFS.
- L'outil Mesure audio d'OS XIII te donne la valeur de ton fichier."""),
(r"\blog\b|s-?log|v-?log|c-?log|\bluts?\b", """**Log et LUT :**
- Le **log** enregistre une image grise et plate qui garde plus de détails dans les ombres et le ciel. Il faut l'étalonner.
- La **LUT** est une table de couleurs : elle transforme le log en image normale, ou donne un style.
- Au tournage, affiche la LUT sur l'écran sans l'enregistrer. Expose un peu au-dessus en log (+1 à +2 diaphs) pour des ombres propres.
- Au montage : la LUT de conversion d'abord, tes réglages avant elle."""),
(r"focale|(?:quel|bon|choisir\w*) (?:un |mon )?objectif|(?:quelle|bonne|choisir\w*) (?:une |mon )?optique|\b(?:24|35|50|85)\s?mm", """**Choisir sa focale (plein format) :**
- **24 mm** : large, montre le lieu. Déforme un visage de près.
- **35 mm** : le plus polyvalent, reportage et plan taille.
- **50 mm** : proche de ce que voit l'œil, plan poitrine.
- **85 mm** : portrait et gros plan, visage flatteur et fond flou.
- En Super 35, multiplie par 1,5 : un 35 mm y cadre comme un 50 mm."""),
(r"multi-?cam|plusieurs cameras|synchro\w* .*(?:son|camera)|timecode|time code", """**Plusieurs caméras :**
- Même cadence, même obturateur, même balance des blancs, et si possible même profil d'image.
- Cale les timecodes le matin et revérifie à midi. Sans timecode : un clap devant toutes les caméras, et le son enregistré partout.
- Laisse tourner sans couper, les prises se synchroniseront toutes seules au montage.
- Un cadre par caméra : un large de sécurité, un serré, un libre."""),
(r"captation|filmer .*(?:concert|spectacle|scene)|(?:conseils?|comment) .*(?:concert|spectacle)", """**Captation de concert :**
- Une caméra large qui ne bouge jamais : c'est ta sécurité au montage.
- Expose pour le visage éclairé par la poursuite, pas pour la salle. Balance des blancs fixe, entre 4000 et 5000 K.
- Récupère le son de la console, et ajoute deux micros d'ambiance dans la salle.
- Écran LED ou projecteurs qui scintillent : ajuste finement la vitesse d'obturation (clear scan).
- Prévois cartes et batteries pour deux fois la durée du concert."""),
(r"stabili\w*|gimbal|image (?:qui )?tremble|a l'epaule", """**Une image stable :**
- Trépied dès que le plan est fixe. À la main : coudes au corps, courroie tendue, plans larges plutôt que serrés.
- Au stabilisateur : genoux souples, marche talon puis pointe, focale de 35 mm ou moins, stabilisation du capteur en douceur ou coupée.
- Filme 5 secondes de plus au début et à la fin de chaque plan."""),
(r"(?:24|25|30|50).*(?:24|25|30|50) ?(?:i/s|images|fps|p\b)|quelle cadence|(?:quelle|bonne) frequence d'images|cadence .*(?:tele|cinema|web|youtube)", """**24, 25 ou 50 images par seconde ?**
- **25** : la télévision et le web en Europe, et aucun souci avec les éclairages à 50 Hz. C'est le choix par défaut en France.
- **24** : le cinéma en salle, ou si la production le demande.
- **50** : le sport, le direct, et tout ce que tu veux ralentir deux fois.
- L'important : la même cadence sur toutes les caméras et dans le montage."""),
(r"ralenti|slow ?motion", """**Un beau ralenti :**
- Filme en 50 i/s pour ralentir deux fois dans un film en 25, en 100 i/s pour quatre fois.
- L'obturateur suit : 1/100 en 50 i/s, 1/200 en 100 i/s. Il faut donc deux à quatre fois plus de lumière.
- Attention aux éclairages qui scintillent : fais un essai avant.
- Le son est souvent coupé à ces cadences, enregistre-le à part."""),
(r"scintill\w*|flicker|bandes? (?:noires?|qui)", """**Lumière qui scintille :**
- En Europe le courant est à 50 Hz : reste sur 1/50 ou 1/100.
- Écran ou LED récalcitrants : règle la vitesse au dixième près (clear scan, synchro scan) jusqu'à ce que les bandes disparaissent.
- Une LED dont on baisse l'intensité scintille plus : pousse-la à fond et éloigne-la."""),
(r"drone", """**Avant de voler avec un drone en France :**
- Enregistre-toi comme exploitant sur AlphaTango et passe la formation en ligne.
- Regarde la carte Géoportail : l'agglomération et les abords d'aéroports sont réglementés, 120 m de hauteur au maximum.
- Jamais au-dessus d'un public, et toujours à vue.
- Pour l'image : filtre ND, mouvements lents, 1/50 en 25 i/s, retour prévu à 30 % de batterie.
Vérifie les règles à jour sur le site de la DGAC, elles changent."""),
(r"(?:luminosite|regler|calibr\w*|reglage).*(?:moniteur|ecran).*(?:etalon|couleur|montage)|(?:etalonner|etalonnage).*(?:moniteur|ecran)", """**Régler un écran pour l'étalonnage (vidéo classique, SDR) :**
- Luminosité : 100 cd/m² (nits). Blanc : 6500 K (D65). Espace : Rec. 709.
- Gamma 2,4 dans une pièce sombre, 2,2 dans une pièce éclairée.
- Lumière neutre derrière l'écran, jamais un reflet dessus.
- Une sonde de calibration coûte bien moins cher qu'un film à refaire. Sans elle, compare sur un téléphone et une télé."""),
(r"bruit (?:de fond|parasite|du vent)|(?:enlever|supprimer|baisser|reduire|nettoyer) (?:le |un |du )?(?:bruit|souffle|vent|echo)|souffle dans", """**Réduire un bruit de fond :**
- Coupe d'abord les graves inutiles : filtre passe-haut vers 80 Hz pour une voix.
- Puis une réduction de bruit légère : fais-lui écouter une seconde où personne ne parle. Trop forte, la voix devient métallique.
- Remets un peu de son d'ambiance du lieu sous l'interview : l'oreille n'entend plus les coupes.
- La prochaine fois : micro plus près, frigo et ventilation coupés, et 30 secondes de silence enregistrées sur place."""),
(r"(?:renommer|ranger|organiser|classer|nommer) .*(?:rush|fichiers? .*mont|tournage|projet)|organisation .*rush", """**Ranger ses rushes :**
- Un dossier par projet, puis par jour, puis par caméra : `2026-12-24_Concert/CAM-A/`.
- Garde entier le dossier copié depuis la carte, sans rien changer dedans : certains formats en ont besoin.
- Renomme **avant** d'importer dans le montage, jamais après : le logiciel perdrait les fichiers.
- Un nom qui se trie tout seul : date, projet, caméra, numéro. Je peux le faire : « renomme mes vidéos en Concert »."""),
(r"saccad\w*|(?:video|lecture) (?:qui )?(?:rame|lag)|pas fluide", """**Une vidéo saccadée, trois causes possibles :**
- **À la lecture seulement** : le fichier est trop lourd pour le PC (H.265, 4K). Monte avec des proxys.
- **Dans le fichier** : la cadence du projet n'est pas celle du tournage (24 dans un projet en 25), ou un téléphone a filmé en cadence variable. Convertis en cadence fixe avant de monter.
- **Au tournage** : obturateur trop rapide, chaque image est trop nette. Reviens à 1/50 en 25 i/s."""),
(r"(?:format|taille|dimensions?|ratio|resolution).*(?:instagram|insta|tiktok|reels?|story|stories|youtube|linkedin|facebook)", """**Formats pour les réseaux :**
- Reels, Stories, TikTok, Shorts : vertical 9:16, 1080 × 1920.
- Publication Instagram : 4:5, 1080 × 1350, elle prend plus de place à l'écran qu'un carré.
- YouTube : 16:9, 1920 × 1080 ou 3840 × 2160.
- Garde visages et textes loin des bords, l'interface de l'appli les recouvre. Et pense aux sous-titres : beaucoup regardent sans le son."""),
(r"carte .*(?:illisible|corrompue|formatee|vide|reconnue|morte)|(?:supprime|efface|perdu|formate).*(?:par erreur|sans faire expres|accident)|recuperer .*(?:rush|video|photo|fichier|carte)", """**Des images perdues, dans l'ordre :**
- N'écris plus rien sur la carte ou le disque, et ne le formate pas : c'est ce qui efface vraiment.
- Supprimé sur ce PC ? Regarde d'abord dans la corbeille (« remets-le » marche aussi si je viens de le faire).
- Carte illisible : essaie un autre lecteur et un autre câble.
- Ensuite, ouvre **Récupérer** (« ouvre Récupérer ») et enregistre ce qu'il trouve sur un **autre** disque.
- Images irremplaçables et carte abîmée : arrête tout et confie-la à un laboratoire."""),
(r"plan (?:americain|taille|poitrine|large|serre|moyen|d'ensemble)|gros plan|echelle des plans|valeurs? de plan", """**Les valeurs de plan, du plus large au plus serré :**
- **Général / ensemble** : le lieu, les personnages petits dedans.
- **Moyen** : la personne des pieds à la tête. **Américain** : jusqu'à mi-cuisse.
- **Taille** : jusqu'à la ceinture. **Poitrine** : l'interview classique.
- **Gros plan** : le visage. **Très gros plan** : les yeux, une main, un détail.
- Ne coupe jamais le cadre pile sur une articulation (genou, coude, cou)."""),
(r"combien de temps .*(?:mont\w+|etalonn\w+)|temps de montage", """**Temps de montage, ordre de grandeur :**
- Dérushage : compte la durée des rushes, et la moitié en plus.
- Film d'entreprise ou interview de 3 minutes : un à trois jours, corrections du client à part.
- Aftermovie ou clip : deux à cinq jours. Captation multicaméra simple : une à deux fois sa durée.
- Prévois toujours une journée de marge pour les retours et les exports."""),
(r"logiciels? de montage|(?:monter|montage) avec quoi", """**Logiciels de montage :**
- **DaVinci Resolve** : très complet, le meilleur pour les couleurs, et une version gratuite. OS XIII a un outil pour l'installer (« ouvre Resolve »).
- **Kdenlive** : libre et léger, bien pour un PC modeste.
- **Premiere Pro** (abonnement) et **Final Cut Pro** (Mac) ne tournent pas sous Linux.
- Pour commencer : Resolve si ton PC a une bonne carte graphique, Kdenlive sinon."""),
(r"(?:voix|parole|dialogue).*musique|musique.*(?:voix|parole|dialogue)", """**Voix et musique :**
- Règle la voix d'abord, autour de -12 dBFS au montage, puis monte la musique dessous.
- Sous une voix : musique 15 à 20 dB plus bas. Quand personne ne parle, elle peut remonter.
- Baisse-la une demi-seconde avant la phrase, pas pendant. La plupart des logiciels le font seuls (ducking).
- Creuse un peu la musique entre 1 et 4 kHz : la voix ressort sans qu'on baisse tout."""),
(r"batteries?.*(?:camera|appareil|boitier|drone|tient|autonomie)|autonomie .*(?:camera|boitier)", """**Une batterie de caméra qui tient plus longtemps :**
- Baisse la luminosité de l'écran, coupe le Wi-Fi et le Bluetooth, éteins entre deux scènes.
- Le froid divise l'autonomie : garde les batteries de rechange dans une poche, contre toi.
- Alimente en USB-C ou avec une batterie V-mount pour les longues journées.
- Prévois deux fois la durée annoncée. Une batterie de plus de trois ans qui chute vite est à remplacer."""),
(r"(?:image|rush\w*|video|plan).*trop sombre|sous-?expos\w*|trop sombre.*(?:rush|image|video)", """**Des rushes trop sombres :**
- Remonte d'abord les tons moyens, puis les hautes lumières. Touche aux ombres en dernier : c'est là que le bruit apparaît.
- Un diaph se rattrape bien, deux avec du bruit, trois seulement en RAW ou en log.
- Ajoute une réduction de bruit légère avant l'étalonnage, et garde un peu de noir vrai pour ne pas voiler l'image.
- La prochaine fois : contrôle à l'histogramme ou au zébra, pas à l'écran, qui trompe en plein soleil."""),
(r"(?:interview\w*|personne|sujet|visage).*(?:dans (?:l'image|le cadre)|cadre\w*|place\w*)|regle des tiers|composition|comment cadrer", """**Cadrer une interview :**
- Place les yeux sur la ligne du tiers supérieur, et la personne sur le tiers gauche ou droit, jamais pile au milieu si elle ne regarde pas la caméra.
- Laisse de l'air du côté où elle regarde. L'intervieweur s'assoit juste à côté de l'objectif, à la même hauteur.
- Caméra à hauteur des yeux. Un peu d'air au-dessus de la tête, pas trop.
- Regard caméra (message, présentation) : là, centre-la."""),
(r"checklist|on tourne demain|check-?list|(?:rien|ne pas) oublier|veille (?:de|du) tournage", """**La veille d'un tournage :**
- Batteries chargées et cartes formatées dans la caméra, après double sauvegarde.
- Date, timecode, cadence et profil identiques sur toutes les caméras.
- Son : piles neuves, casque, bonnettes, câbles de secours.
- Feuille de service envoyée, adresse et contact du lieu, plan B s'il pleut.
- Sur place : un essai image et son de 30 secondes, relu."""),
(r"sauvegarde\w* .*(?:rush|carte|tournage)|(?:rush\w*|cartes?) .*sauvegard\w*|3-?2-?1", """**Sauvegarder ses rushes :** la règle 3-2-1. Trois copies, sur deux supports différents, dont une ailleurs.
- Copie avec vérification (Déchargement dans OS XIII compare chaque fichier), jamais un simple glisser-déposer.
- Ne formate une carte que quand deux copies vérifiées existent.
- Garde un disque pour toi et donne l'autre à quelqu'un d'autre pour le trajet."""),
]
FICHES = [(re.compile(r"\b(?:%s)" % k), t) for k, t in FICHES]

# mots du métier : définition courte, servie telle quelle
MOTS = {
"silence plateau": "C'est l'ordre donné juste avant de tourner : tout le monde se tait et s'arrête, parce que le son va être enregistré. Suivent « moteur », « ça tourne », l'annonce au clap, puis « action ».",
"moteur": "C'est l'ordre de lancer l'enregistrement. L'équipe son répond « ça tourne », puis la caméra, on clappe, et le réalisateur dit « action ». Le mot vient du moteur qui entraînait la pellicule.",
"clap|claquette|clapet": "L'ardoise filmée au début de chaque prise : elle porte le numéro du plan et de la prise. Le claquement sert à recaler le son sur l'image au montage.",
"gimbal|stabilisateur": "Un stabilisateur motorisé : des moteurs compensent les mouvements de la main sur deux ou trois axes, et l'image reste fluide même en marchant.",
"rush|rushs|rushes": "Les images brutes du tournage, avant tout montage.", r"derush\w*": "Visionner tous les rushes, noter et garder les bonnes prises avant de monter.",
"raccord": "La continuité entre deux plans : mêmes gestes, mêmes accessoires, même lumière. Un « faux raccord » est une erreur de continuité.",
"etalonnage": "Le travail des couleurs après le montage : d'abord égaliser les plans entre eux, puis donner un style.", "script|scripte": "La personne qui veille à la continuité et note chaque prise pour le montage.",
"perchman|perchiste": "La personne de l'équipe son qui tient le micro au bout d'une perche, juste hors cadre.", "champ-? ?contre-? ?champ|contre-? ?champ": "Deux plans filmés face à face, en général pour un dialogue : on voit l'un, puis l'autre, en restant du même côté de la ligne des 180 degrés.",
"b-? ?roll|plans? de coupe": "Des images d'illustration (mains, lieu, détails) qui recouvrent les coupes d'une interview et rendent le montage plus vivant.",
"timecode|tc": "Un compteur heures:minutes:secondes:images inscrit dans chaque fichier. Le même sur toutes les caméras, et tout se synchronise seul.",
"genlock": "Un signal commun qui fait commencer chaque image au même instant sur toutes les caméras, indispensable en direct multicaméra.", "tally": "La lampe rouge qui indique quelle caméra est à l'antenne. En vert, celle qui est prête à passer.",
"ndi": "Un format qui fait passer la vidéo et le son par le réseau informatique, à la place des câbles SDI ou HDMI.", "sdi": "La liaison vidéo professionnelle par câble coaxial : verrouillable, et fiable sur des dizaines de mètres, là où le HDMI s'arrête vers dix.",
"atem": "La gamme de mélangeurs vidéo de Blackmagic Design : on y branche plusieurs caméras et on choisit celle qui passe à l'antenne.", "companion": "Bitfocus Companion, le logiciel gratuit qui relie un Stream Deck à la régie : mélangeur, OBS, vMix, lumières.",
"proxy|proxys|proxies": "Des copies légères des rushes pour monter sans ralentir. Le logiciel reprend les originaux à l'export.", "mhl": "Un fichier d'empreintes qui prouve que chaque rush copié est identique à l'original.",
"master": "La version finale du film dans la meilleure qualité, dont on tire toutes les autres.", "conducteur": "Le déroulé minuté d'une émission ou d'un spectacle : qui parle, quoi montrer, à quelle heure.",
"feuille de service|call ?sheet": "Le document envoyé la veille à toute l'équipe : horaires, adresse, contacts, scènes du jour.", "decoupage(?: technique)?": "La liste de tous les plans à tourner, avec leur cadre, leur axe et leur mouvement.",
"zebra": "Des hachures affichées sur les zones trop claires. Réglé à 95 %, il montre ce qui va brûler.", "peaking": "Un liseré de couleur sur ce qui est net, pour faire le point à la main.", "moire": "Des vagues colorées sur les tissus à motifs fins ou les écrans. Change un peu de distance, de focale ou de point.",
"rolling shutter": "La déformation des images filmées vite, parce que le capteur est lu ligne par ligne : les verticales penchent dans un panoramique rapide."}
MOTS = [(re.compile(r"(?:%s)" % k), v) for k, v in MOTS.items()]
SENS = re.compile(r"(?:c'est quoi|ca veut dire quoi|que veut dire|qu'est-ce qu(?:e c'est qu)?'?(?:un|une|e)?|ca sert a quoi|definition (?:de|du)|pourquoi on dit|c'est quoi la definition de|explique[- ]moi ce qu'est)\s+(?:l'|le |la |les |un |une |du |des |de |en |ca )*(.{2,40}?)[ ?.!]*$|^\W*(.{2,30}?),? (?:ca veut dire quoi|c'est quoi|ca sert a quoi)[ ?.!]*$")
def mot(p):
    m = SENS.search(p); x = (m.group(1) or m.group(2)) if m else ""
    return next((v for k, v in MOTS if x and k.fullmatch(x.strip())), None)

CADENCE = re.compile(r"\b(\d{2,3})(?:[.,]\d+)?\s*(?:i/s|i\b|p\b|fps|images?(?: par seconde| ?/ ?s\w*)?)")
def obturateur(p, suite=False):
    """« en 25 images par seconde » → 1/50 ; « et en 50 ? » juste après → 1/100."""
    m = CADENCE.search(p) or (re.search(r"\b(?:en|a|pour|avec)?\s*(\d{2,3})\b", p) if suite else None)
    if not m: return "Règle l'obturateur au double de la cadence : **1/50** en 24 ou 25 i/s, **1/60** en 30, **1/100** en 50, **1/120** en 60. Plus rapide, le mouvement devient saccadé ; plus lent, il bave."
    c = int(m.group(1)); return "En %d images par seconde, règle l'obturateur sur **1/%d** : toujours le double de la cadence%s." % (c, 50 if c == 24 else 2 * c, ", donc 1/48, et 1/50 est ce qui s'en approche le plus" if c == 24 else "")

# débits en Mb/s à 25 images par seconde (Apple ProRes White Paper pour ProRes)
DEBITS = {"prores 4444": (275, 1106), "prores 422 hq": (184, 737), "prores hq": (184, 737), "prores 422 lt": (85, 342), "prores lt": (85, 342), "prores proxy": (38, 151), "prores 422": (122, 492), "prores": (122, 492),
          "dnxhr hq": (184, 737), "dnxhd": (185, 737), "xavc-i": (112, 250), "xavc i": (112, 250), "h.265": (25, 100), "h265": (25, 100), "hevc": (25, 100), "h.264": (50, 100), "h264": (50, 100)}
NOMS = {"prores": "ProRes 422", "prores hq": "ProRes 422 HQ", "prores lt": "ProRes 422 LT"}
def poids(p):
    """Poids d'un enregistrement : codec, définition, cadence et durée lus dans la question. None s'il manque le codec."""
    c = next((k for k in DEBITS if k in p), None)
    if not c or not re.search(r"\b(?:poids|pese|pesent|combien|go|to|place|taille|heures?|minutes?|temps)\b", p): return None
    uhd = bool(re.search(r"\b(?:4k|uhd|2160)", p)); m = CADENCE.search(re.sub(r"\b(?:1080|2160|720|422|4444)\s?p?", " ", p)) or re.search(r"(?:1080|2160)\s?p\s?(\d{2})", p); i = int(m.group(1)) if m and 20 < int(m.group(1)) <= 120 else 25
    for x, y in ((r"(?:3|trois) quarts? d'heure", "45 min"), (r"(?:un )?quart d'heure", "15 min"), (r"(?:une )?demi[- ]heure", "30 min")): p = re.sub(r"\b" + x, y, p)
    h = re.search(r"\b(\d+|une?|deux|trois|quatre|cinq|six)\s*(h\b|heures?|min)", p); n = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6}.get(h.group(1)) or int(h.group(1)) if h else 1; n = n / 60 if h and h.group(2).startswith("min") else n
    place = re.search(r"\b(\d+(?:[.,]\d+)?) ?(go|to)\b", p) if re.search(r"combien de temps|quelle duree|combien d'heures|combien de minutes|tient|tenir", p) else None
    d = DEBITS[c][uhd] * (i / 25 if "prores" in c or "dnx" in c or "xavc" in c else 1); go = d * n * 3600 / 8 / 1000
    nom = NOMS.get(c) or c.upper().replace("PRORES", "ProRes").replace("PROXY", "Proxy").replace("DNXHR", "DNxHR").replace("DNXHD", "DNxHD").replace("H265", "H.265").replace("H264", "H.264")
    if place:
        m_ = float(place.group(1).replace(",", ".")) * (1000 if place.group(2) == "to" else 1) * 8000 / d / 60 * .95; return "Environ **%d h %02d** de %s en %s à %d i/s sur %s %s (%d Mb/s)." % (m_ // 60, m_ % 60, nom, "UHD" if uhd else "Full HD", i, place.group(1), {"go": "Go", "to": "To"}[place.group(2)], d)
    return "Environ **%s** pour %s de %s en %s à %d i/s (%d Mb/s).%s" % ("%.1f To" % (go / 1000) if go >= 1000 else "%d Go" % round(go), "%d heure%s" % (n, "s" if n > 1 else "") if n >= 1 else "%d minutes" % round(n * 60), nom, "UHD" if uhd else "Full HD", i, d, "" if "h26" not in c and "h.26" not in c and c != "hevc" else " C'est un débit courant, vérifie celui de ta caméra.")

ANGLAIS = {"feuille de service": "call sheet", "perchman|perchiste": "boom operator", "perche": "boom pole", "chef operateur|directeur de la photo(?:graphie)?": "director of photography (DP)", "cadreur|cadreuse": "camera operator", "realisateur|realisatrice": "director", "scripte|script": "script supervisor",
           "etalonnage": "color grading", "montage": "editing", "monteur|monteuse": "editor", "plan de travail": "shooting schedule", "decoupage(?: technique)?": "shot list", "reperages?": "location scouting", "tournage": "shoot", "prise": "take", "gros plan": "close-up", "plan large": "wide shot", "plan taille": "medium shot", "raccord": "continuity",
           "clap": "clapperboard", "trepied|pied": "tripod", "contre-?jour": "backlight", "ingenieur du son|ingenieur son": "sound engineer", "conducteur": "rundown", "regie": "control room", "regisseur": "location manager", "melangeur": "switcher", "devis": "quote", "cachet": "fee", "droit a l'image|autorisation de droit a l'image": "image release form"}
def en_anglais(p):
    m = re.search(r"(?:comment (?:on dit|dit-on|tu dis|se dit)|c'est quoi|traduction de|traduis)\s+(?:l'|le |la |les |un |une |du |de |« ?|\"|:)*(.{2,40}?)(?: ?»|\")? en anglais", p)
    v = m and next((v for k, v in ANGLAIS.items() if re.fullmatch(k, m.group(1).strip())), None); return "On dit **%s**." % v if v else None

CONSEIL = re.compile(r"\b(?:comment|quels?|quelles?|pourquoi|c'est quoi|qu'est-ce qu|explique\w*|conseils?|astuces?|difference|regle\w*|combien|faut|mieux|ou|parle|filmer|rappelle|aide|grave|solution|probleme|tient pas|trop sombre|trop clair|illisible)\b")
def fiche(question, suite=""):
    """Réponse sûre à une question de tournage, ou None. suite : le sujet dont on vient de parler."""
    p = plat(question)
    if en_anglais(p) or mot(p): return en_anglais(p) or mot(p)
    if re.search(r"\b(?:coute|coutent|prix|achete\w*|loue\w*|marque|budget)\b", p): return None
    if not CONSEIL.search(p) and not suite and len(p.split()) > 3: return None
    r = poids(p)
    if r: return r
    if re.search(r"\bobturat|vitesse d'obtu|shutter", p) or (suite == "obturateur" and re.search(r"\b\d{2,3}\b", p) and len(p.split()) < 9): return obturateur(p, suite == "obturateur")
    L = sorted(((m.start(), i) for i, (k, _t) in enumerate(FICHES) for m in [k.search(p)] if m), key=lambda x: x[1])
    return FICHES[L[0][1]][1] if L else None
