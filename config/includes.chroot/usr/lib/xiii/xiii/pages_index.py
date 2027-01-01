# OS XIII — plan des Paramètres : catégories, sous-pages, mots-clés (aussi utilisé par la recherche du menu Démarrer).
# (clé, titre, icône Lucide, parent, description, mots-clés)
PAGES = [
    ("accueil", "Accueil", "house", None, "Vue d'ensemble de l'ordinateur", "accueil"),
    ("systeme", "Système", "monitor", None, "Écran, son, notifications, alimentation, stockage", "systeme"),
    ("ecran", "Écran", "monitor", "systeme", "Résolution, échelle, orientation, lumière nocturne", "resolution echelle rotation moniteur luminosite nuit hz frequence"),
    ("son", "Son", "volume-2", "systeme", "Sorties, entrées, volume des applications", "audio haut-parleur casque micro volume focusrite"),
    ("notifications", "Notifications", "bell", "systeme", "Ne pas déranger, applications bloquées", "alertes ne pas deranger"),
    ("alimentation", "Alimentation et batterie", "battery-full", "systeme", "Mode d'alimentation, mise en veille, capot", "batterie energie veille economie performance"),
    ("stockage", "Stockage", "hard-drive", "systeme", "Espace utilisé, nettoyage", "disque espace nettoyer corbeille"),
    ("multitache", "Multitâche", "app-window", "systeme", "Ancrage des fenêtres, bureaux virtuels", "fenetres snap bureaux virtuels alt tab"),
    ("profils", "Profils de travail", "clapperboard", "systeme", "Tournage, montage, voyage, présentation, jeu", "profil tournage montage voyage presentation jeu mode"),
    ("automatisations", "Automatisations", "bot", "systeme", "Quand un fichier arrive, à une heure, une clé branchée… alors convertir, ranger, sauvegarder", "automatisation raccourcis power automate regle dossier surveille convertir ranger automatique quand alors"),
    ("temps", "Temps d'écran", "hourglass", "systeme", "Temps passé dans chaque appli, limites quotidiennes", "temps d'ecran bien-etre numerique usage limites applis heures"),
    ("historique", "Historique des réglages", "undo-2", "systeme", "Annuler un changement", "annuler historique retour arriere"),
    ("evenements", "Ce qui s'est passé", "scroll-text", "systeme", "Démarrages, mises à jour, plantages, retours arrière, santé du disque", "journal evenements plantage crash rapport demarrage disque smart sante arret brutal"),
    ("reinitialiser", "Réinitialiser ce PC", "rotate-ccw", "systeme", "Réglages d'origine, en gardant vos fichiers et logiciels", "reinitialiser remettre a zero usine origine reset defaut parametres d'origine"),
    ("apropos", "À propos", "info", "systeme", "Nom de l'appareil, caractéristiques, version", "version materiel nom pc processeur memoire"),
    ("appareils", "Bluetooth et appareils", "bluetooth", None, "Bluetooth, imprimantes, souris, clavier", "peripheriques"),
    ("bluetooth", "Bluetooth et téléphone", "bluetooth", "appareils", "Appareils appairés, téléphone Android, presse-papiers partagé", "casque enceinte appairer"),
    ("presse", "Presse-papiers partagé", "clipboard-copy", "appareils", "Copier sur un PC ou un téléphone, coller sur l'autre", "presse-papiers partage synchronise universel continuite copier coller autre pc iphone"),
    ("telephone", "Téléphone", "smartphone", "appareils", "Notifications, SMS, presse-papiers, fichiers avec votre téléphone Android", "telephone android kde connect sms notifications presse-papiers sonner mobile"),
    ("imprimantes", "Imprimantes et scanners", "printer", "appareils", "Ajouter, imprimante par défaut", "imprimer scanner"),
    ("souris", "Souris et pavé tactile", "mouse", "appareils", "Vitesse, défilement, tap pour cliquer, taille du pointeur", "touchpad trackpad pointeur defilement"),
    ("clavier", "Clavier", "keyboard", "appareils", "Disposition, répétition, raccourcis", "azerty qwerty raccourcis disposition"),
    ("raccourcis", "Raccourcis clavier", "command", "appareils", "Changer, ajouter, supprimer tous les raccourcis", "raccourci touche combinaison clavier shortcut super ctrl alt"),
    ("webcam", "Caméras", "webcam", "appareils", "Tester la webcam", "camera video"),
    ("autoplay", "Clés, cartes et disques", "usb", "appareils", "Ce qui se passe au branchement, copie des rushes, disque de destination", "cle usb disque montage execution automatique autoplay carte memoire rushes backup dechargement copie destination navette"),
    ("reseau", "Réseau et Internet", "globe", None, "Wi-Fi, Ethernet, VPN, partage de connexion", "internet"),
    ("wifi", "Wi-Fi", "wifi", "reseau", "Réseaux, mots de passe, QR code", "sans fil reseau mot de passe qr code"),
    ("ethernet", "Ethernet et adresses IP", "ethernet-port", "reseau", "Câble réseau, IP fixe ou automatique, sortie Internet", "cable rj45 ip"),
    ("vpn", "VPN", "shield", "reseau", "Connexions VPN", "wireguard openvpn"),
    ("partage", "Partage de connexion", "radio-tower", "reseau", "Point d'accès Wi-Fi", "hotspot point d'acces"),
    ("interfaces", "Interfaces et adresses IP", "network", "reseau", "IP fixe ou automatique par connexion, sortie Internet, test de la régie", "ip fixe statique dhcp interface rj45 usb regie masque passerelle ping scanner appareils atem"),
    ("iface", "Réglage de l'interface", "network", "interfaces", "Adresse IP, rôle Internet", "ip fixe dhcp"),
    ("profilsreseau", "Profils réseau", "bookmark", "reseau", "Réglages par lieu appliqués en un clic", "profil lieu regie bureau reseau"),
    ("plateau", "Réseau de plateau", "layers", "reseau", "Plusieurs adresses sur une prise, routes vers d'autres réseaux", "plusieurs adresses ip alias meme prise rj45 sous-reseau route passerelle gateway regie atem plateau vlan"),
    ("mainadistance", "Prendre la main à distance", "screen-share", "reseau", "Voir et commander ce PC depuis un téléphone ou un autre ordinateur, où que vous soyez", "controler pc distance telecommande vnc bureau a distance tailscale teamviewer anydesk ecran telephone"),
    ("tailscale", "Tailscale", "shield", "reseau", "Réseau privé entre vos appareils, partout, et partage du réseau de tournage", "tailscale vpn reseau prive acces distance nas maison exit node routeur sous-reseau tournage plateau"),
    ("duo", "XIII Duo", "network", "reseau", "Plusieurs liens ensemble : secours, répartition, Plexo", "agregation plexo double bande passante secours repartition 4g partage"),
    ("perso", "Personnalisation", "palette", None, "Thème, couleurs, fond, barre des tâches", "personnaliser apparence"),
    ("theme", "Thème et couleurs", "palette", "perso", "Sombre, clair, sobre, couleur d'accent", "couleur accent sombre clair sobre transparence"),
    ("ecranconnexion", "Connexion et verrouillage", "log-in", "perso", "Modèles, widgets, message, fond, délai de verrouillage", "ecran de connexion verrouillage login greeter modele widgets horloge message accueil"),
    ("fond", "Arrière-plan", "image", "perso", "Fond d'écran", "fond d'ecran wallpaper image"),
    ("verrou", "Écran de verrouillage", "lock", "perso", "Image, délai", "verrouillage"),
    ("barre", "Barre des tâches", "panel-bottom", "perso", "Alignement, épingles, météo", "taskbar epingler alignement"),
    ("demarrer", "Menu Démarrer et vue simple", "layout-grid", "perso", "Ce qui s'affiche selon votre métier, épingles, fichiers récents", "menu demarrer vue simple complete metier masquer outils alleger"),
    ("widgets", "Widgets", "layout-dashboard", "perso", "Météo, système, projets Suite XIII…", "widgets tableau meteo notes media projet conducteur"),
    ("bureau", "Bureau et coins actifs", "monitor", "perso", "Icônes du bureau, coins de l'écran, écran de veille", "icones bureau coins actifs veille ecran de veille mire horloge"),
    ("haut", "Barre du haut", "panel-top", "perso", "Horloge, titre, batterie", "horloge secondes"),
    ("polices", "Polices", "type", "perso", "Police et taille du texte", "police texte taille"),
    ("curseur", "Curseur", "mouse-pointer-2", "perso", "Taille du pointeur", "pointeur souris"),
    ("demarrage", "Animation de démarrage", "clapperboard", "perso", "Choisir ou importer", "boot plymouth animation"),
    ("applications", "Applications", "layout-grid", None, "Installées, par défaut, démarrage", "logiciels"),
    ("android", "Applis Android", "smartphone", "applications", "Installer des .apk, Google Play, démarrer ou arrêter Android", "android apk waydroid play store google applis telephone"),
    ("apps", "Applications installées", "package", "applications", "Désinstaller", "desinstaller logiciels"),
    ("defaut", "Applications par défaut", "star", "applications", "Navigateur, lecteur vidéo…", "navigateur defaut ouvrir avec"),
    ("autostart", "Démarrage", "rocket", "applications", "Applications lancées à l'ouverture", "autostart demarrage"),
    ("comptes", "Comptes", "circle-user-round", None, "Vos informations, connexion", "utilisateur"),
    ("compte", "Votre compte", "user", "comptes", "Nom, photo, mot de passe, empreinte, connexion automatique", "avatar photo nom"),
    ("connexion", "Options de connexion", "lock", "comptes", "Mot de passe, empreinte, connexion automatique", "mot de passe autologin empreinte digitale fingerprint biometrie sans mot de passe"),
    ("famille", "Contrôle parental", "shield", "comptes", "Comptes enfants : horaires, temps d'écran, filtrage web, activité", "controle parental enfant famille horaires limite temps d'ecran filtrage web sites adultes"),
    ("utilisateurs", "Autres utilisateurs", "users", "comptes", "Ajouter ou supprimer des comptes", "utilisateur compte profil famille invite ajouter supprimer administrateur"),
    ("heurelangue", "Heure et langue", "clock", None, "Date, fuseau horaire, langue", "temps"),
    ("heure", "Date, heure et langue", "calendar", "heurelangue", "Fuseau horaire, synchronisation, langue du système", "date heure fuseau horloge"),
    ("langue", "Langue et région", "languages", "heurelangue", "Langue du système", "langue francais anglais region"),
    ("accessibilite", "Accessibilité", "accessibility", None, "Lecteur d'écran, loupe, sous-titres, dictée", "accessibilite handicap"),
    ("vision", "Vision et texte", "eye", "accessibilite", "Lecteur d'écran, loupe, contraste, taille du texte, animations", "orca lecteur ecran narrateur aveugle malvoyant loupe zoom contraste lisibilite"),
    ("audition", "Audition", "ear", "accessibilite", "Sous-titres en direct", "sous-titres soustitres malentendant sourd captions transcription"),
    ("saisie", "Dictée, clavier et traduction", "keyboard", "accessibilite", "Écrire en parlant, clavier à l'écran, traduire", "dictee dicter voix clavier visuel tactile traduction traduire anglais raccourcis"),
    ("texte", "Taille du texte", "type", "accessibilite", "Agrandir le texte", "grand texte zoom"),
    ("effets", "Effets visuels", "sparkles", "accessibilite", "Animations, transparence, contraste", "animations transparence contraste"),
    ("securite", "Confidentialité et sécurité", "shield-check", None, "Pare-feu, historique", "securite"),
    ("parefeu", "Pare-feu", "flame", "securite", "Qui peut se connecter à ce PC", "firewall ufw ports exceptions reseau local"),
    ("antivol", "Antivol", "map-pin", "securite", "Verrouiller, afficher un message, localiser ce PC à distance", "vol perte localiser verrouiller distance ntfy"),
    ("permissions", "Permissions des applis", "shield-check", "securite", "Caméra, micro, fichiers, réseau par application", "permissions camera micro fichiers flatpak confidentialite"),
    ("confidentialite", "Confidentialité", "eye", "securite", "Historique, localisation, caméra, micro et fichiers par application", "historique recents localisation"),
    ("jeux", "Jeux", "gamepad-2", None, "Steam, Proton, mode console, GameMode, MangoHud", "steam proton jeux gamemode mangohud console big picture"),
    ("sauvegarde", "Sauvegardes", "archive", "securite", "Sauvegarde des dossiers, instantanés du système", "sauvegarde backup time machine timeshift deja dup instantane snapshot btrfs retour arriere restaurer"),
    ("claude", "Intelligence artificielle", "sparkles", None, "Ouvrir GUSTAVE sur ses réglages, Claude Desktop, Claude Code, lien avec OS XIII", "claude ia ai gustave anthropic assistant code cowork mcp intelligence artificielle chat openjarvis chatgpt gemini perplexity modele llama qwen cle api competence skill memoire journal droits taches programmees travaux distance telephone tailscale"),
    ("maj", "Mises à jour", "refresh-cw", None, "Mettre à jour OS XIII", "update mise a jour"),
    ("xiii", "Production", "clapperboard", None, "Suite XIII, projet actif, NDI, cartes d'acquisition", "tournage xiii suite production"),
    ("suite", "Outils de la Suite XIII", "layout-grid", "xiii", "Hors ligne, fichiers .xiii.json, envoi à DOSSIER, mise à jour", "suite outils conduco syno plano dossier encodo melango graphico hors ligne xiii json"),
    ("ndi", "NDI", "radio-tower", "xiii", "Runtime NDI, module NDI XIII, retour plateau", "ndi retour plateau moniteur source graphico melango stream rtmp srt tally"),
    ("acquisition", "Cartes d'acquisition", "video", "xiii", "Blackmagic DeckLink, boîtiers HDMI USB, caméra virtuelle", "decklink blackmagic ultrastudio intensity carte acquisition capture hdmi sdi webcam v4l2 camera virtuelle desktop video"),
    ("projet", "Projet XIII actif", "folder-kanban", "xiii", "Dossiers du projet en cours, affiché dans la barre", "projet dossier rushes tournage"),
    ("outilsprod", "Outils de production", "hash", "xiii", "Timecode, vérification des copies de rushes, santé du PC", "timecode checksum offload somme controle mhl sante"),
    ("meteo", "Météo", "cloud-sun", "perso", "Ville affichée dans la barre des tâches", "meteo ville"),
]
# pages voisines affichées ensemble : la première garde sa place, les autres suivent en dessous (leur ancien lien y mène)
REUNIES = {"vision": ["texte", "effets"], "souris": ["curseur"], "confidentialite": ["permissions"], "compte": ["connexion"], "heure": ["langue"], "ecranconnexion": ["verrou"], "bluetooth": ["telephone", "presse"], "ethernet": ["interfaces"]}
DANS = {x: k for k, L in REUNIES.items() for x in L}
# les réglages de GUSTAVE sont dans sa fenêtre : ces anciens liens l'ouvrent (xiii-gustave reglages RUBRIQUE)
GUSTAVE = {"gustave": "", "gustavesait": "comps", "gustaveia": "grandes", "gustaveprog": "programmes", "gustavetravaux": "", "gustavedistance": "distance", "gustavejournal": "droits", "iacode": "logiciels"}
# le reste de chaque catégorie passe sous « Réglages avancés »
AVANCES = {"historique", "evenements", "reinitialiser", "automatisations", "profils", "temps", "multitache", "profilsreseau", "plateau", "tailscale", "duo", "vpn", "polices", "haut", "bureau", "widgets", "autostart", "famille", "utilisateurs",
           "antivol", "outilsprod", "acquisition"}
ALIAS = {"avion": "reseau", "duo": "duo"}
PAR_CLE = {p[0]: p for p in PAGES}
CATEGORIES = [p for p in PAGES if p[3] is None]

def chemin(cle):
    p = PAR_CLE.get(cle)
    if not p: return ""
    return ("Paramètres › " + PAR_CLE[p[3]][1] + " › " + p[1]) if p[3] else ("Paramètres › " + p[1])

INDEX = [(p[0], p[1], p[2], chemin(p[0]), p[4] + " " + p[5]) for p in PAGES]
