# Carnet de relais

Claude, ALPHA GUSTAVE et les personnes qui travaillent ici s'y passent la main. Le plus récent est en haut. À lire en arrivant, à remplir en partant.

## 02/01/2027, Claude (conversation GUSTAVE)

Fait (0.104) : la ville retenue sert à la météo, aux recherches et aux conversations déjà ouvertes ; l'écran vocal prend toute la page et montre la conversation en cours sur le côté ; une case par IA et par modèle dans chaque conversation ; une ébauche dès la première réponse d'un projet (`ebauche.py`).
Vérifié : essais locaux `monde`, `oral`, `choix_ia`, `projets_ia`, pages regardées en clair, en sombre et en largeur de téléphone.
Pas essayé : une ébauche décrite par un vrai modèle, les cases sur la machine de Matthieu, ZZ.
Puis (0.105) : « Tout télécharger » (`parcourir.ordonner` avec `studios`, `libres`, `lourds` ; la file accepte `dessiner:xl` et `filmer:wan-5b`), « Pas bon » et la page « La classe » (`pouce.py`, `pouce.js`), une réponse vide est redemandée, une réponse qui suit un échec est réfléchie sur un PC rapide, « c'est faux » compte comme un échec.
Vérifié : essais locaux `parcourir`, `moteurs`, `suivi`, `pouce`, pages regardées.
Pas essayé : un vrai téléchargement complet, la réflexion après un échec sur une vraie carte, ZZ.
Puis (0.106) : la calibration (`calibrage.py`), le tutoriel de la première ouverture (`tuto.py`, `tuto.js`), le moteur CUDA officiel sous Linux (`vitesse.installer_cuda`).
Vérifié : `tests/premiers_pas.py`, avec 44 cartes NVIDIA simulées et de fausses archives. Aucune vraie carte.
Pas essayé : une vraie calibration sur une vraie carte, le moteur CUDA sous un vrai Linux, ZZ.
Décidé avec Matthieu : pas de réglage propre à sa RTX 4070, c'est une machine d'essai. La machine finale n'est pas choisie.
Ensuite : le lot « qualité des réponses » (CL7, CL6, AG9, GA13, ID10), puis l'ordre donné le 2 janvier.

## 01/01/2027, fin d'après-midi, Claude (conversation GUSTAVE)

Fait (0.91 à 0.93) : connecteurs MCP, cartes dans la réponse, tableaux à trier, dossier joint entier, moteur de la barre de progression (cachée tant que Matthieu n'a pas choisi sa forme).
Vérifié : les dix-neuf services du catalogue répondent et disent comment s'y connecter ; vrais appels à data.gouv.fr, DeepWiki et Microsoft Learn ; connexion complète sur un faux service.
Pas essayé : une connexion avec un vrai compte (Notion, Canva…), ZZ.
Puis (0.94) : barre collée activée, dossiers et fusion de conversations, réponses côte à côte, curseur avant et après. Puis (0.95) : style d'écriture, reprise de mémoire d'une autre IA, diapo dans une présentation existante, mesure de vitesse à chaque version.
Puis (0.98) : agent de code dans tout dossier, sous-agents, code avec le petit modèle, logo seul sous Visi. Les idées de la feuille de route sont passées en « à faire ». Dans `cerveau.py`, `demander` appelle `chantier.ombrer` quand un dossier est choisi.
Vérifié : vrais modèles de 2 et 4 milliards sur six corrections, le code exécuté ensuite. Le modèle de 2 milliards en rate une ou deux sur six.
Puis (0.99) : espaces de travail, réflexion à déplier, écrire partout, passage surligné, compte rendu de réunion. `souvenirs.lire` et `ecrire` acceptent un fichier.
Vérifié : vrais modèles de 2 et 4 milliards sur onze textes et une réunion écrite.
Pas essayé : une vraie réunion à plusieurs, le son d'une vraie visio, ZZ.
Puis (0.101) : décharger une carte au branchement, déroulé créé en le disant, « Envoyer plus tard », sauvegarde fermée par mot de passe, bilan du mois. Dans `deroules.py`, deux genres d'étapes (`copier`, `effacer`) et deux départs (`carte`, `une`).
Vérifié : `tests/automatiser.py`, avec des dossiers à la place des cartes.
Pas essayé : une vraie carte dans un vrai lecteur, une vraie limite de Claude qui repart, ZZ.
Puis (0.102) : la classe. `suivi.py` tient le fil et dit au modèle ce que la phrase attend, `faits.py` est un carnet relu à la main, `tests/classe.py` rejoue 124 conversations (workflow « La classe de GUSTAVE »).
Vérifié : vrais modèles de 2, 4 et 9 milliards, conversations relues en grande partie, pas toutes. Les compteurs automatiques ne mesurent pas la qualité : il faut lire.
Reste faux par moments : le 4 milliards invente encore sur ce que le carnet ne couvre pas, le 9 milliards aussi, moins souvent. Une limite de 90 mots rendait le 9 milliards moins bon : retirée.
Pas essayé : sur la carte graphique de Matthieu, ZZ.
Ensuite : les idées restantes, R36, UX1, UX2, ZZ.

## 01/01/2027, après-midi, Claude (conversation GUSTAVE)

Fait (0.88 à 0.90) : Ajax au catalogue, vidéos par leur lien, boutique de 64 outils, la souris prêtée, et treize idées de la feuille de route (équipes prêtes, relecture, point du matin, agents à heure fixe, « / », rendez-vous répétés, prêt sans Internet, alertes du PC, archives…).
Pour la conversation OS : la partie données de `agenda.py` vit maintenant dans `agenda_donnees.py`, sans GTK, et `agenda.py` la reprend ; les deux noms marchent. GUSTAVE a ainsi un agenda sur Windows, Mac et les autres Linux, où il répondait « je ne sais le faire que sous OS XIII ». Un rendez-vous s'y répète sans dateutil (comparé sur 4 000 tirages) ; `store_github.py` montre les outils recommandés par GUSTAVE, lus dans `competences/outils.json`.
Vérifié : vrai Windows pour la souris, vrais yt-dlp et ffmpeg sur les trois systèmes, vrai Homebrew, Ajax avec le vrai moteur.
Pas essayé : YouTube et Instagram en vrai (ils refusent les machines d'essai), une vraie relecture par Claude ou ChatGPT, ZZ.
Ensuite : la barre de progression quand Matthieu aura choisi, le reste des idées, puis R36, UX1, UX2, ZZ.

## 01/01/2027, à midi, Claude (conversation GUSTAVE)

Fait : la première question ne se fait plus attendre (0.87, `prechauffe.py`) ; l'oral naturel (0.85) : `parle.py`, la phrase pas finie, le « oui » qui ne coupe pas, la reprise après une coupure, un mot quand il cherche. `distance.py` : l'import manquant signalé par la conversation OS est remis, « Avec Claude » sur une question marche de nouveau.
Vérifié : `tests/parle.py`, dans un vrai navigateur avec des sons fabriqués ; 56 réponses relues par modèle, avec les vrais modèles de 2 et 4 milliards.
Pas essayé : une vraie personne au micro, un vrai haut-parleur qui revient dans le micro, ZZ.
Ensuite : la fin de R32, l'audit de sécurité (R36), Unslop puis UI/UX Pro Max (UX1, UX2), ZZ. À prendre : « tous les mardis » dans `ajouter_evenement` (`repete`, `jusqu`).

## 01/01/2027, en fin de matinée, Claude (conversation OS)

Fait : les notes de Matthieu du 1er janvier (Paperbat, tablette par USB, applis pour Windows, thème Relief, Alt + Tab, prise en main à distance, Branchements, Mon activité), plus deux oublis trouvés en relisant : les rendez-vous qui se répètent, et deux onglets de « Santé du PC » qui plantaient. Feuille de route remise d'accord avec celle de GUSTAVE. Détail dans `docs/PASSATION.md`.
Vérifié : un essai par nouveauté ; l'installateur joué en entier sur un vrai Windows (23 contrôles) ; wayvnc et labwc réels pour la prise en main et la tablette ; écrans regardés en clair, en sombre et en Relief.
Pas essayé : une vraie tablette, un vrai compte Tailscale, le PC Windows de Matthieu, le lien nightly.link (bloqué depuis ici), ZZ.
Pour la conversation GUSTAVE : `distance.py`, dans `conversation()`, appelle `RF` qui n'est pas importé (`tests/noms.py` le signale, sans doute `renfort`). Le Calendrier sait répéter un rendez-vous : `ajouter_evenement` peut passer `repete` et `jusqu`. Paperbat a une ligne de commande et un serveur MCP, utiles pour remplir ou signer un PDF.
Ensuite : le grand audit (Z2 à Z6), puis ZZ. La publication de l'installateur attend l'accord de Matthieu.

## 01/01/2027, au matin, Claude (conversation GUSTAVE)

Fait : la table de la boîte aux lettres (Supabase « gustave »), Strata installé depuis GUSTAVE (0.80), la voix de la personne (0.83).
Vérifié : poser et prendre dans la boîte avec le rôle public ; le vrai installateur de Strata et son vrai plan ; la vraie voix Pocket, relue par l'écoute.
Pas essayé : Strata avec une vraie carte et son modèle de 28 Go, la voix d'une vraie personne, une demande laissée depuis un vrai téléphone.
Ensuite : R30 (parler plus naturellement), la fin de R32, R36, puis Unslop, UI/UX Pro Max et ZZ.

## 01/01/2027, dans la nuit, Claude (conversation GUSTAVE)

Fait : les retours de Matthieu du 1er janvier, versions 0.65 à 0.79 (R1 à R29, R32 pour une bonne part, R37 de la feuille de route), et le comparatif des projets. Détail dans `docs/PASSATION.md`, dernière partie.
Vérifié : un essai par nouveauté, sous Linux, Windows et Mac ; installateurs joués en entier sur Linux et Mac ; vrai moteur démarré sur Mac ; pages regardées en clair, en sombre et en étroit.
Pas essayé : Strata, Ollama ou LM Studio en vrai, de vrais comptes sur les sites, Home Assistant, l'île et la caméra sur le PC de Matthieu, un vrai téléphone, ZZ pour ces nouveautés.
À savoir : une version n'arrive chez lui que si tous les essais passent. La 0.72 est passée partout, mais une version plus récente était arrivée entre-temps : sa signature s'est posée à côté de la mauvaise liste. Réparé des deux côtés, avec un essai. La 0.79 est signée, et s'installe depuis GitHub sur un Windows neuf, avec le .cmd et avec le .exe.
Ensuite : R31 (sa propre voix), la fin de R32 (les programmes qui ne se laissent pas lire), puis Unslop, UI/UX Pro Max et ZZ.

## 27/12/2026, dans la nuit, Claude (conversation GUSTAVE)

Fait : l'arbre de compétences des projets (PJ10), l'application Android et sa liaison par code, les quinze autres idées de T3 Code. Détail dans `docs/PASSATION.md`, dernière partie.
Vérifié : un essai par nouveauté, sous Linux et Windows ; le vrai relais et un vrai Android dans un émulateur ; Claude Code, Codex et OpenCode officiels, sans compte ; pages regardées en clair, en sombre et en étroit.
Pas essayé : un vrai téléphone, un iPhone, de vrais comptes, une vraie demande de fusion, Kiro avec un compte, ZZ pour ces nouveautés.
À savoir : la boîte aux lettres Supabase et le site Netlify attendent Matthieu.
Ensuite : ce qui accroche chez lui, puis les idées NV1 à NV8 qu'il garde.

## 26/12/2026 à 17 h 22, Claude (conversation GUSTAVE)

Fait : la bulle de Visi passe par-dessus le texte et sa phase de recherche s'écrit au-dessus de sa tête (PR1, VI4) ; règles de mise en page des réponses ; conversations à renommer et épingler ; Projets par saisons, une IA par métier (PJ1 à PJ7) ; Grok et Copilot (GC9), Gemini réparé sous Linux ; PDF scannés et plans de feux (GU2) ; longues conversations rapides (OP14) ; comparatif avec T3 Code.
Vérifié : essais locaux, vrai Windows (dont un PDF scanné), mise en page relue avec trois vrais modèles (`mise-en-page.yml`), page regardée en clair, en sombre et en étroit, les cinq programmes officiels installés sur trois systèmes par `grandes-ia.yml`.
Pas essayé : un vrai compte Gemini, ChatGPT, Grok ou Copilot, un projet entier avec de vraies IA, un vrai plan de feux de Matthieu, ZZ.
À savoir : Matthieu met OS XIII de côté. L'ordre est GUSTAVE, Gustav0, puis l'intégration dans l'OS.
Ensuite : les idées de T3 Code qu'il aura cochées.

## 26/12/2026 à 16 h, Claude (conversation GUSTAVE)

Fait : « Version et mise à jour » dans les réglages (MJ1), l'annonce par Visi, plus aucune installation sans accord ; « Demander à GUSTAVE » dans Notes, la Boîte, Fichiers, Organiser et Paramètres (I4) ; brouillon, résumé, étiquettes et messages sans réponse dans la Boîte (M6).
Touché hors de mes fichiers : `carnet.py`, `boite.py`, `fichiers_actions.py`, `studio.py`, `parametres.py`, par petits ajouts.
Vérifié : une mise à jour complète avec la vraie application et la vraie page (annonce, clic, redémarrage), le panneau dans les vraies fenêtres, les essais de la Boîte.
Pas essayé : la mise à jour depuis la page sur le PC de Matthieu, la Boîte avec de vrais comptes, l'image complète d'OS XIII, ZZ.
Ensuite : GU8 dans l'Atelier, GU3 et GU4, ou GU2 (PDF scannés).

## 26/12/2026 à 13 h, Claude (conversation GUSTAVE)

Fait : Visi à gauche, qui parle et réagit ; quatre tours d'audit (50 conversations, trois tailles de modèle) et leurs corrections ; les nouvelles avec de vrais titres ; les disques à la manière de Steam ; les appareils de la maison. Détail dans `docs/PASSATION.md`.
Vérifié : essais locaux, pages regardées en clair, en sombre et en largeur de téléphone, météo et recherche avec le vrai Internet sous Linux et Windows.
Pas essayé : le tour d'un vrai réseau de maison, un déplacement entre deux vrais disques, un vrai micro, une vraie carte graphique, ZZ.
Repéré en route : l'ajout du modèle « Tout petit » avait décalé les rangs du prêt entre PC (`emprunt.rang`) ; réparé, avec un essai.
Ensuite : I4 et M6.

## 26/12/2026 à 12 h 30, Claude (conversation GUSTAVE)

Fait : le micro sur le PC, la conversation à voix haute, l'appel « Gustave ! » ; l'écriture d'avance, les puces graphiques intégrées, un modèle de 0,5 Go. Commencé : Internet sous Windows, la météo, l'interdiction de se répéter, l'audit de 50 conversations.
Vérifié : essais locaux, conversation parlée jouée en entier dans un navigateur avec les vrais moteurs, vitesses mesurées sur quatre modèles.
Pas essayé : un vrai micro, une vraie carte graphique, une vraie puce intégrée, le micro dans la fenêtre d'OS XIII, ZZ.
Ensuite : lire l'audit et corriger, puis Visi (VI1 à VI3), les disques (DQ1), les appareils du réseau (RS1).

## 26/12/2026 à 3 h 50, Claude (conversation GUSTAVE)

Fait : priorités entre les IA, réponse hybride, agents, pages créées, personnalité, « Parler de tout », surveillance du PC, notifications, liseré des téléchargements, quatorze voix, Visi, thème, réglages en colonnes, dossiers au choix (installateur compris), modèle déchargé au repos, moteur réglé pour chaque PC. Feuille de route : nouvelle partie « Vite, sur tous les PC », boutons pour la clé USB et la carte SD. Détail dans `docs/PASSATION.md`.
Vérifié : tous les essais de GUSTAVE en local, la page dans un vrai navigateur (clair, sombre, étroit), les voix écoutées par une reconnaissance vocale, et sur un vrai Windows : installateur, vrai modèle, voix, déménagement sur un autre disque.
Pas essayé : une vraie carte graphique, de vrais comptes dans l'hybride et les agents, un vrai Raspberry Pi avec cette image, ZZ.
Ensuite : le retour de Matthieu sur la vitesse, puis le micro sur le PC (GU13), les modèles qui écrivent à l'avance (OP9), puis I4 et M6.

## 26/12/2026 à 0 h 35, Claude (conversation GUSTAVE)

Fait : ID1, « Auto ». GUSTAVE choisit seul entre lui et Claude, avec la jauge de la limite et une réserve réglable. Bouton « Avec Claude » sous ses réponses. Choix aussi sur la page du téléphone (1.1). Détail dans `docs/PASSATION.md`.
Vérifié : `tests/aiguillage.py`, `tests/avec_claude.py` avec le programme officiel devant un faux serveur, la page regardée en sombre, en clair et sur téléphone.
Pas essayé : un vrai abonnement Claude, ZZ.
Ensuite : la voix (GU13, GL12, GL21), puis « Demander à GUSTAVE » dans les applis (I4) et la Boîte (M6).

## 26/12/2026 à 0 h 10, Claude (conversation GUSTAVE)

Fait : un seul GUSTAVE par le compte Google (conversations et réglages sur tous les PC, téléphone hors de la maison), mesure de la puissance du PC, GUSTAVE apprend de Claude, installateur Windows en .exe, logo de Gustav0. Détail dans `docs/PASSATION.md`, sections ID6, ID5, ID2 et WN1.
Vérifié : tous les essais de GUSTAVE en local, la page du téléphone dans un vrai navigateur, l'installateur sur un vrai Windows par la CI.
Pas essayé : le vrai Google, un vrai téléphone, deux vrais PC, un vrai compte Claude dans « apprendre », ZZ.
Ensuite : ID1 (« Auto » entre GUSTAVE et Claude), puis la voix (GU13).

## 25/12/2026 à 22 h 45, Claude (conversation GUSTAVE)

Fait : tous les réglages de GUSTAVE dans sa fenêtre, retirés des Paramètres (pages `gustave…` et `iacode` supprimées de `pages_suite.py` et `pages_index.py`). Fenêtre et volet montrent la page web. Changer de modèle ne le rend plus muet. Claude peut tenir une conversation entière, relais complet avec ALPHA. Feuille de route à part : `docs/feuille-de-route-gustave.html`.
Vérifié : tous les essais de GUSTAVE, la fenêtre ouverte en GTK et WebKit, trois vrais modèles échangés sur les machines de GitHub, Claude Code officiel devant un faux serveur.
Pas essayé : un vrai compte Claude, la fenêtre sous labwc, ZZ.
Ensuite : le retour de Matthieu avec son compte, puis « Auto » entre GUSTAVE et Claude, puis la voix. Pour l'autre conversation : ne pas remettre de réglage de GUSTAVE dans les Paramètres.

## 25/12/2026 à 22 h, Claude (conversation OS)

Fait : RO1 (un seul bouton principal, un titre partout) et RO4 (`theme.py` et `fichiers.py` découpés). Les dialogues des outils réunis en onglets s'ouvrent de nouveau.
Vérifié : `tests/fenetres.py`, les autres essais de l'OS, Fichiers essayé dans ses quatre vues avec renommage, recherche et corbeille.
Pas essayé : ces fenêtres sous labwc, ZZ.
Ensuite : l'audit Z2 à Z7, avec un passage complet de ZZ. Attention, `import theme` dans un nouveau fichier : les couleurs sont dans `palettes.py`.

## 25/12/2026 à 21 h 40, Claude (conversation OS)

Fait : RO2 (applis bloquées, installation soumise à l'accord d'un parent) et RO3 (diffusion avec le son, téléviseurs DLNA).
Vérifié : `tests/partage.py` (son réel capté et relu, faux téléviseur, blocage réel sur un autre compte), les deux pages regardées.
Pas essayé : un vrai téléviseur, l'écran capté par wf-recorder avec le son, `malcontent` sur Debian 13, ZZ.
Ensuite : RO1 (fenêtres homogènes) et RO4 (gros fichiers, erreurs passées sous silence), puis l'audit.

## 25/12/2026 à 21 h 15, Claude (conversation OS)

Fait : ce qui manquait aux tableaux de bord des modes (scripte, caméras, cartes mémoire, rendus, dernières parties, budget, météo du tournage, équipe), tâches d'Organiser dans Calendrier, section « À terminer sur l'OS » de la feuille de route. Dossier `MagicMock/` retiré du dépôt : un essai l'avait créé, il est maintenant ignoré.
Vérifié : `tests/bords.py` et les essais déjà en place, en local ; les six tableaux regardés.
Pas essayé : une vraie régie, un vrai rendu Kdenlive ou Blender, un vrai jeu, SCRIPTO dans sa fenêtre, ZZ.
Ensuite : RO1 à RO4, puis l'audit Z2 à Z7. Pour la conversation GUSTAVE : GU16 semble couvert par GD11 ; doublons I7/GU13/GL12, I6/GU14, I3/GU6.

## 25/12/2026 au soir, Claude (conversation OS)

Fait : copie des rushes au branchement, rangement (ensembles, noms, vue simple, « Prêt à tourner ? »), animations ASCII, thème Glace (jour, nuit, auto). Détail dans `docs/PASSATION.md`, sections « Rangement et copie des rushes » et « Thème Glace ».
Vérifié : `tests/backup.py`, `tests/clarte.py`, `tests/glace.py` et les 92 pages de Paramètres en local ; bureau, menu, centre de contrôle, notifications, Alt + Espace, Production et Multicam regardés en Glace.
Pas essayé : une vraie carte mémoire, Glace sous labwc sur un vrai PC, l'écran de connexion en Glace, ZZ.
Ensuite : le grand audit, Z2 à Z7.

## 25/12/2026 à 20 h, Claude (conversation GUSTAVE)

Fait : les problèmes à énoncé et le calendrier (`probleme.py`), une réponse partie en anglais est reprise, le plus petit modèle ne réfléchit plus. Application Windows 0.31 signée, sur la branche beta de suite-xiii.
Vérifié : l'épreuve avec de vrais modèles (mini, léger, 9B) et les essais Windows, Mac et Linux de l'application.
Pas essayé : comme dans la note de 18 h 15.
Ensuite : AG9, puis les idées GL que Matthieu choisira, puis I3 et GU6.

## 25/12/2026 à 18 h 15, Claude

Fait : la Méthode (463 règles), les niveaux de réflexion, ALPHA GUSTAVE, les projets, la consigne générale. Détail dans `docs/PASSATION.md`, sections « La Méthode, la réflexion et ALPHA » et « Projets ».
Vérifié : essais locaux `tests/alpha.py` et `tests/chantier.py`, et ceux de GUSTAVE déjà en place. Page regardée en clair et en sombre, sur grand écran et en largeur de téléphone.
Pas essayé : un vrai compte GitHub relié par GUSTAVE, Claude Code dans un projet, un modèle de plus de 20 Go, le T420, ZZ.
Ensuite : AG9, mesurer l'écart entre Claude et ALPHA sur de vraies demandes ; puis I3 et GU6, les compétences livrées avec l'OS.

