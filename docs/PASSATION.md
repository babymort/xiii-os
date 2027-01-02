# Passation vers Claude Code — OS XIII (02/12/2026)

À lire en premier dans une session Claude Code ouverte sur ce dépôt. Les consignes permanentes sont dans `CLAUDE.md`.

## Dépôts
- `babymort/xiii-os` : la distribution (Debian 13, live-build). **Travailler sur la branche `beta`.**
- `babymort/suite-xiii` : la Suite XIII (outils web) ; branche `claude-skills` = skills du dépôt.
- Ne rien publier sur `main`, ni tag, ni release, sans accord explicite de Matthieu.

## Boucle de travail
1. Coder (Python GTK4 dans `config/includes.chroot/usr/lib/xiii/xiii/`, scripts dans `usr/local/bin` et `usr/local/sbin`, compositeur dans `labwc-xiii/`).
2. Ajouter un test dans `tests/zz.sh` pour chaque nouveauté.
3. `git pull --rebase origin beta && git push origin HEAD:beta`.
4. Suivre le workflow « Vérification ZZ (fin de saison) » : `gh run list -R babymort/xiii-os -w "Vérification ZZ (fin de saison)" -L 1`.
   S'il ne démarre pas : `gh workflow run "Vérification ZZ (fin de saison)" -R babymort/xiii-os --ref beta`.
   Annuler les anciens runs encore en cours (ils se chevauchent).
5. Lire le résultat : `git fetch -f origin zz:refs/remotes/origin/zz && git show origin/zz:zz.txt`.
   Vérifier que la ligne « version 1.0-beta… » porte bien le commit testé. Les captures sont aussi sur la branche `zz` (`git show origin/zz:NOM.png`).
6. Depuis le 24/12, ZZ se fait une fois à la fin (décision de Matthieu) : ne pas l'attendre, essayer en local, et préciser que ZZ reste à passer.
7. Mettre à jour `docs/feuille-de-route.html` (une ligne par point : `["nom","✅ Fait (beta, JJ/MM) : …","Catégorie","P1","M"]`), puis `python3 docs/verif-feuille.py docs/feuille-de-route.html`.

## Pièges connus
- `config.DEFAUTS` : toute nouvelle clé de réglage doit y être, sinon elle est effacée.
- Un nouveau paquet Debian n'arrive pas sur les PC déjà installés : prévoir une installation à la première utilisation (voir `xiii-clavier-reglage`).
- ZZ ne voit pas Alt maintenu : Alt + Tab n'est pas capturable à l'image.
- Fenêtres modales : ne jamais les rattacher au bureau layer-shell (`studio.parent_normal()`).
- Résultats MCP : toujours des dictionnaires, jamais des listes.
- CSS GTK : pas de `80%, 100%` dans les keyframes ; pas de `transform: scale` sur du texte (flou).

## Partage du travail (24/12)
- Conversation GUSTAVE : feuille de route GU, GA, GD, I3, I4, I6, I7, M6. Fichiers : `majordome.py`, `cerveau.py`, `outils_gustave.py`, `recherche.py`, `documents.py`, `programmes.py`, `registre.py`, `souvenirs.py`, `gustave.py`, `agent.py`, `codeur.py`, `pont.py`, `images.py`, `poste.py`, `liaison.py`, `distance.py`, `accords.py`, `pousser.py`, `ordis.py`, `travaux.py`, `drive.py`, `boitier.py`, `ecoute.py`, `renfort.py`, `invites.py`, `ecran.py`, `conduite.py`, `competences.py`, `page_locale.py`, `aide.py`, `demande.py`, `version.py`, `usr/share/xiii/competences/`, `usr/share/xiii/gustave-web/`, et `tests/epreuve_gustave.py`.
- **Feuille de route de GUSTAVE : `docs/feuille-de-route-gustave.html`** (depuis le 25/12). `docs/feuille-de-route.html` est celle de l'OS ; ses phases GU, GD, GC, GS, GA, AG et GL ne sont plus tenues à jour.
- Conversation OS : tout le reste (bureau, Paramètres, Boîte M4 et M5, modes, Régie, Backup, réseau, listes du 02/12, audit Z).
- Fichiers communs (`pages_suite.py`, `pages_index.py`, `tests/zz.sh`, `docs/`) : petites modifications, `git pull --rebase` juste avant.
- Dernier ZZ complet réussi : 4aca7203 (572 OK, 0 échec). GU5 et GU7 (dbd5ba04 à 13a8ef34) : essais locaux et épreuve du vrai modèle bons (590 sur 594), ZZ pas encore passé.
- Épreuve de GUSTAVE sans modèle (2 min) : `xvfb-run -a python3 tests/epreuve_gustave.py --sans-modele [mots]`. Une trentaine d'échecs sont normaux, ils demandent le modèle. Avec le vrai modèle : le workflow « Épreuve de GUSTAVE », lancé à chaque envoi, 5 à 8 min.

## Dernier état
- Dernier ZZ : commit 17eae4e, 376 OK, 0 échec.
- Fait récemment : galerie de styles (Paramètres › Personnalisation), une seule barre dans les modes, Alt + Tab « par appli » et « éventail » corrigés.

## Fait le 02/12
Sites web épinglés, galerie sans doublons, 30 réglages fins (ZZ 17eae4e : 376 OK, 0 échec).

## Restent ouverts (hors de portée ici)
Shell à 300 Mo, traductions, licence et EULA NDI (décision de Matthieu), flou réel, menu global GTK 4, HDR, Miracast,
tablette, appels HFP, BRAW/R3D, étiquettes dans DOSSIER (côté Suite), essais sur vrai matériel.

## Refonte Studio (17-18/12)
- Thème par défaut `studio` (clair), `studionuit`, `studioauto` : `theme.py` (SKINS, `css_prod`, `css_studio`), migration unique `studio_migre` dans `config.py`.
- Mode Production : `prod.py` (classe `Production`, cartes `c_*`, `Anneau`, `Carte_activite`, `SESSION`) ; `modes.VueMode.v_production` ne fait que l'appeler.
- Activité du tableau de bord : `~/XIII/<projet>/.studio/activite.json` (date → nombre d'actions).
- Fiction, Multicam, Backup : `bords.py` (classes `Fiction`, `Multicam`, `Backup` héritées de `prod.Production`) ; page gardée par mode dans `mode_pages`.
- Création, Gaming : `bords.Creation`, `bords.Gaming`. Mélangeur réseau : `melangeur.py` (xiii-melangeur, état et commandes dans $XDG_RUNTIME_DIR). Renommer en lot : `renommage.py` (logique) + `renommer.py` (fenêtre).
- Suite prévue : tableau de bord personnalisable (lot 4), puis lot 5. Après chaque lot : ui-ux-pro-max, unslop, ponytail, captures ZZ clair et nuit.

## GUSTAVE (19-24/12)
- **Petit modèle (essai, Rapide, Équilibré)** : il ne choisit jamais un outil. `Dialogue.demander` passe la main au premier « guide » qui convient :
  - `majordome.py` : `comprendre()` (règles sur le texte sans accents) → sinon `classer()` (le modèle choisit une action, réponse JSON imposée) → un geste `g_…` → une réponse écrite à partir du résultat réel. Sinon `discuter()`, sans outil.
  - `codeur.py` (Atelier de code) : le modèle écrit le programme entier, `relire()` répare les oublis habituels, l'atelier montre, vérifie, rend l'erreur (deux corrections au plus).
  - `francais.py` : dates, dossiers et fichiers nommés à peu près. `fiches_tournage.py` : savoir de tournage vérifié, servi tel quel ; obturateur et poids des rushes calculés.
  - Tout ce qui décrit ou touche le PC vient du code. Un petit modèle à qui on demande « y a des mises à jour ? » invente la réponse.
  - Ses consignes (`DISCUTER`) restent courtes et données par l'exemple (`EXEMPLES`) : tout savoir ajouté là ressort dans chaque réponse.
- **Grand modèle et modèles en ligne** : boucle d'outils de `cerveau.py`, avec les mêmes outils (`outils_gustave.py`).
- Deux places dans le moteur (`--parallel 2`) pour les petits modèles : 0 pour discuter, 1 pour classer. Chacune garde ses consignes lues.
- `cerveau.py` : consignes, outils, échanges avec le modèle (au fil de l'eau), garde-fous, classe `Dialogue`. Aucune interface : une interface fournit un « écran »
  (`flux`, `reponse`, `outil`, `autoriser`, `resultat`, `etat`). `agent.Chat` en est un ; `atelier.ChatAtelier` y met les outils de l'atelier. À reprendre tel quel pour GUSTAVE à distance (GD).
- `gustave.py` : moteur llama.cpp. `servir()` suit le réglage toutes les 2 s : télécharge pendant que l'ancien modèle répond, bascule, revient en arrière si le nouveau ne démarre pas.
- `images.py` : KoboldCpp, lancé seulement le temps d'une image.
- Consignes fixes (`systeme()`) : ne jamais y mettre une date ou une donnée qui change, le modèle devrait tout relire à chaque question.
- Consignes lues une seule fois par PC et par modèle : `gustave.chauffer()` les fait lire puis enregistre l'état du moteur (`~/.local/share/xiii/gustave/lus/`), `reprendre()` le remet à chaque nouvelle conversation.
- Outil « chaque » : l'accord est redemandé même après « Ne plus demander » (commandes, corbeille, envoi à la carte).

## Essais (tests/)
- `gustave.py` (sans modèle, tourne partout avec un faux moteur), `atelier.py`, `alttab.py`, `audit.py` (un essai par défaut corrigé), `epreuve_gustave.py` : vraies conversations dans un ordinateur d'essai, jugées sur ce qui s'est passé sur le disque. `--sans-modele` : 2 secondes, ce que le code comprend seul. Workflow « Épreuve de GUSTAVE » : tout, avec le vrai modèle, en 3 minutes. `--t420` : la version courte de ZZ.
- `inedits.py` : un lot de demandes jamais vues, pour mesurer honnêtement. Une fois joué et corrigé, il rejoint l'épreuve et on en écrit un autre.
- Toute phrase mal comprise signalée par Matthieu : l'ajouter à l'épreuve d'abord, corriger ensuite, puis relire les réponses à l'œil. Un essai « réussi » peut cacher une réponse bête.
- `noms.py` : noms employés mais jamais définis (cachés par `from .ui import *`) et messages d'erreur perdus. À lancer après chaque modification, il prend 2 secondes.
- Erreurs muettes : `rapport.py` note (sys.monitoring) les fautes de programme avalées par un `except` large dans `~/.local/state/xiii/erreurs-muettes.log`. ZZ échoue s'il y en a.
- `XIII_LISIBLE=1` : chaque fenêtre signale ses textes confondus avec leur fond (`lisible.py`). ZZ échoue s'il en reste.
- `parametres.py` et `shell.py` sont découpés : pages dans `pages_*.py`, outils communs dans `parametres_commun.py` ; barre, haut, menu et services dans `shell_*.py`. La hauteur de barre se lit `COM.HB` (elle change en cours de route).
- Le bureau (`shell.py`) ne relit jamais `gtk.css` : ses couleurs GTK de base viennent de `theme.css_couleurs()` et de `ui.couleurs()` (clair ou nuit). Dans ZZ, la fonction `lisible` lui fait contrôler l'écran affiché.
- Fenêtre sur fond noir : `preparer(css, noir=True)` ou `theme.nuit(cfg)`, sinon le texte est noir sur noir en thème clair.
- GTK se lance aussi hors de l'OS (Ubuntu : python3-gi, gir1.2-gtk-4.0, xvfb) : bien plus rapide que d'attendre ZZ.

## Mémoire de GUSTAVE (GU1)
- `souvenirs.py` (`memoire.py`, lui, mesure la mémoire vive des applis), un seul fichier `~/.local/share/xiii/gustave/memoire.md`. `dit()` reconnaît ce qui est dit clairement, `question()` répond, `pour()` donne au petit modèle les seuls faits utiles, `tout()` donne le reste à un grand modèle avec la première question (jamais dans les consignes : elles ne doivent pas changer).
- Codes, mots de passe, numéros de carte : `SENSIBLE`, jamais en mémoire. Les outils `retenir` et `oublier` demandent l'accord : un document piégé ne doit rien y écrire.
- Nouvelle tournure : l'ajouter à l'épreuve (`m·`), et une phrase ordinaire proche dans `mn·`. « /// » y ouvre une nouvelle conversation.

## Journal et droits de GUSTAVE (GU18)
- `registre.executer()` est le seul chemin vers ses outils (panneau, guide du PC, Atelier) : lecture seule et dossiers interdits, puis accord, puis action, puis une ligne dans `~/.local/share/xiii/gustave/journal.jsonl`. Ne jamais appeler `o[4](...)` ailleurs.
- Nouvel outil qui modifie quelque chose : lui donner une phrase d'accord, ou l'ajouter à `registre.ECRIT` ; appeler `J.trace(genre, …)` pour qu'il puisse s'annuler, avec le retour en arrière dans `_defaire()`. Un argument qui contient un chemin doit porter un nom de `registre.CHEMINS`.
- Annuler ne passe jamais par-dessus un changement plus récent (empreinte du fichier). Ne s'annulent pas : commandes, impression, corbeille vidée, envoi à une carte.
- Commandes : un dossier interdit y est remplacé par un dossier vide (`bwrap --tmpfs`) ; sans bubblewrap, la commande est refusée. Limite connue : une commande acceptée peut demander à un autre programme déjà ouvert de lire le dossier.

## Tâches programmées de GUSTAVE (GU10)
- `programmes.py`, fichier `~/.local/share/xiii/gustave/programmes.json` (écrire seulement par `modifier()`, sous verrou). `moment()` comprend quand, `dire()` le redit : la phrase de l'un doit se relire à l'identique par l'autre (essayé dans `tests/gustave.py`).
- La barre appelle `a_lancer()` à chaque minute et lance `xiii-gustave tache ID`, qui rejoue la demande dans un `Dialogue` sans écran. Rattrapage : 12 h ; 10 min pour éteindre, régler ou ouvrir.
- Droits : `droits(texte)`, déduits de la demande et montrés sur la carte d'accord. Tout le reste attend ; « Autoriser » dans la notification vaut pour l'action exacte (outil et arguments). Nouvel outil qui modifie : l'ajouter à `DROITS` s'il doit pouvoir tourner seul. Jamais `executer_commande`.
- Épreuve : `p·` (l'étape « ⏰ » joue la tâche tout de suite) et `pn·` (phrases ordinaires qui ne programment rien).
- Limites : session ouverte obligatoire, sauf avec « Laisser ce PC travailler » (GD1) ; l'agenda ne sait pas répéter un rendez-vous ; les mails se limitent à ce que la Boîte connaît tant que M3 n'est pas fait.

## Poste toujours allumé (GD1)
- `poste.py` (sans GTK) et `xiii-gustave poste`, lancé par le service de compte `xiii-poste.service`. Partie administrateur : `/usr/local/sbin/xiii-poste on|off` (capot, `loginctl enable-linger`, groupe `render`, réglage de la carte mère par `firmware-attributes`). Tout est défait à l'arrêt, sauf le groupe.
- Bureau ouvert : la barre joue les tâches. Session fermée (aucune prise Wayland qui répond) : c'est le poste. Jamais les deux.
- Le moteur garde son verrou : « serveur » rend la main s'il tourne déjà, et le poste retente toutes les 10 s.
- `programmes.py` : `encours` note la tâche commencée et le démarrage du PC ; coupée, elle est reprise une seule fois, jamais si elle éteint le PC.
- Limites : disque chiffré = phrase secrète à taper après une coupure. Essais : `tests/poste.py`.

## GUSTAVE à distance (GD2, GD3, GD5, GD10)
- `liaison.py` : Tailscale par sa ligne de commande (`etape`, `activer`, `couper`). `tailscale serve` seulement, jamais `funnel`. Port 443, sinon 8443 ou 10000 s'il est pris. `/usr/local/sbin/xiii-liaison` (pkexec) installe, allume et donne la main au compte (`--operator`).
- `distance.py` : la porte, 127.0.0.1:8015, ouverte par `gustave.servir` tant que le réglage `distance` est vrai. Appareils dans `appareils.json` (empreinte du jeton), code dans `code-appareil.json`. Cookie `__Host-`, `Host` en `.ts.net`, `Origin` vérifiée sur chaque envoi.
- `Fil` est l'« écran » du dialogue : événements numérotés, suivis par `/api/suivre?depuis=N`. Même dossier de conversations que la fenêtre du PC. Pas de « ne plus demander » à distance.
- La page : `/usr/share/xiii/gustave-web/`, sans dépendance, texte jamais interprété comme du HTML.
- Fichier joint : une ligne « Fichier joint : ~/… » à la fin de la demande ; `majordome.repondre` la lit pour que « ce document » le désigne.
- Chaque appareil a son code d'ouverture (PBKDF2) et, s'il veut, une clé d'accès WebAuthn. Page fermée : l'API répond 423, sauf `/api/ouvrir`, `/api/defi`, `/api/code` (premier code) et `/api/quitter`. Une page ouverte le reste dix minutes sans demande (`_ouverts`, en mémoire).

### Accords et arrêt (GD5, GD10)
- `accords.py` : une demande = un fichier de `accords/`, la première réponse l'emporte. S'en servent `distance.Fil`, `agent.Chat.autoriser` et `programmes.accord`. `absence.json` : autorisation limitée, lue par `Dialogue.a_confirmer` ; jamais pour un outil « chaque ». Un nouvel outil qui achète, envoie un message ou supprime doit être « chaque ».
- « Tout arrêter » : le fichier `arret`. Tant qu'il existe, `registre.refus` bloque toute modification, `programmes.a_lancer` ne rend rien et chaque conversation s'arrête. Les commandes passent par `accords.courir` pour pouvoir être coupées.
- `pousser.py` : Web Push écrit ici avec pycryptodome (déjà dans l'OS), vérifié avec l'exemple de la RFC 8291. Le contenu est chiffré pour l'appareil ; Google, Apple ou Mozilla ne font que le transporter.
- Pas de bouton « Autoriser » dans la notification elle-même : il contournerait le code d'ouverture.

### Plusieurs PC, travaux, Drive (GD4, GD6, GD7)
- `ordis.py` : deux PC liés sont l'un pour l'autre un appareil de genre « pc », dont le jeton ne vaut que depuis son adresse Tailscale (`X-Forwarded-For`, posé par `tailscale serve`) et seulement pour `ordis.PERMIS`. Une nouvelle route de `distance.py` est donc fermée aux autres PC tant qu'on ne l'y ajoute pas. La page passe par `/pc/ID/api/…`, relayé par le PC qui la sert ; `voie()` dans `page.js` choisit.
- Réveil : adresses des prises réseau gardées quand le PC est vu allumé ; `xiii-poste on` règle NetworkManager sur le paquet magique.
- `travaux.py` : un travail est un `Fil` dont `origine` vaut `trav-ID-` ; le bilan relit le journal avec ce préfixe. Ne pas demander le bilan au modèle.
- `drive.py` : API Drive avec le jeton des Comptes en ligne (GOA), pas rclone. Le trousseau doit être ouvert : rien ne marche avant la première ouverture de session.
- Courrier : enveloppe ECDH P-256, HKDF, AES-GCM, signée ECDSA par une clé non exportable du navigateur ; elle contient le code d'ouverture, vérifié et compté comme dans la page. Même format dans `page.js` (`enveloppe`), `drive.ouvrir` et `tests/travaux.py` : changer les trois.
- **À voir côté OS** : l'identifiant Google partagé de rclone, utilisé par « Lecteurs réseau » pour Drive, est en cours de retrait par Google. Le lecteur Google Drive risque de ne plus se connecter ; le jeton des Comptes en ligne est une voie possible.

### Emprunter le modèle d'un autre PC (GD11)
- `emprunt.py` : seule la réflexion part. Les outils, les fichiers et les accords restent sur le PC où l'on parle. Le PC qui prête reçoit du texte et la description des outils, n'exécute rien et n'écrit rien de la conversation.
- Deux chemins : la maison (porte de `boitier.py`, code à recopier, appareil de genre « voisin », route `/modele`), et les PC liés par Tailscale (`/api/modele`, dans `ordis.PERMIS`). La maison ne demande aucun compte et marche avec l'application Windows (port 8017, 8016 y étant la page locale).
- `Dialogue.cerveau()` dit quel modèle réfléchit ; `Dialogue.moteur` reste le choix de la personne. Pour savoir si les guides servent, employer `d.petit()`, `d.palier()`, `d.ctx()`, jamais `G.lire_etat()` directement. Un tour de modèle passe par `d.appeler()`, qui revient au modèle local si l'autre PC lâche.
- `prendre()` ne va jamais sur le réseau : il lit `emprunt.json`, relevé toutes les 40 secondes par le service et ignoré après 100 secondes. Un PC en échec est écarté deux minutes.
- `corps_permis()` : liste blanche de ce qu'un autre PC peut demander au moteur. Une seule demande prêtée à la fois. Jamais une IA en ligne : on ne prête pas une clé payante.
- `certificat.py` fabrique le certificat là où openssl manque (Windows). `annoncer()` remplace avahi au même endroit.
- Essais : `tests/emprunt.py` (deux programmes, faux modèles). Pas encore essayé entre deux vrais PC ni passé par ZZ.

### Invités et écran (GD8, GD9)
- `invites.py` : appareil de genre « invite ». `distance.lie` n'ouvre que `invites.PERMIS` ; une nouvelle route de `distance.py` lui est donc fermée. Ses conversations sont rangées sous la clé `inv:ID:CID` et dans `invites/ID/`, jamais avec celles du propriétaire.
- Chaque demande lance `enfant()` dans bubblewrap : ni dossier personnel, ni comptes, le projet vu comme `/projet` (lecture seule pour le rôle « lire »). La protection est là, pas dans les consignes du modèle. Un nouvel outil ou un nouveau geste `g_…` du majordome est refusé aux invités tant qu'il n'est pas dans `LIRE`, `CHANGER` ou `GESTES`.
- `rapporter` traduit les chemins et verse le journal du bac à sable dans le vrai, avec `auteur`. `dernier_lot` ignore ces actions.
- Pas d'image pour un invité : le chemin viendrait d'un texte qu'il peut écrire.
- Limite : le partage Tailscale ouvre aussi les autres services de ce PC (Samba, SSH) à la personne, avec leur mot de passe. Le resserrer demande une règle dans la console Tailscale (`autogroup:shared`, port 443).
- `ecran.py` : réglage `ecran_distance` (non, voir, main), celui du PC regardé, même par un PC lié. Images par `grim` en pixels bruts puis GdkPixbuf (le `grim` de Debian peut être construit sans JPEG). Souris : protocole `zwlr_virtual_pointer_v1` écrit à la main ; toujours attendre la réponse de labwc avant de fermer, sinon il oublie les derniers gestes. Clavier : `wtype`, texte par son entrée.
- Essais : `tests/invites.py` (vrai bubblewrap), `tests/ecran.py` (vrai labwc sans moniteur).

### Gustav0, le boîtier (GS1)
- `boitier.py` : porte à part, TLS, port 8016, réseau local (`xiii-parefeu`, clé « gustav0 »), ouverte seulement s'il y a un boîtier ou un code affiché, annoncée en mDNS (`_gustave._tcp`). Le code prouve des deux côtés le certificat vu. Appareil de genre « boitier » : refusé par `distance.py`.
- Sans `perso`, le dialogue n'a que `chercher_web` : le guide des petits modèles lit des fichiers sans passer par les outils, il ne doit pas s'activer.
- L'autre côté est dans babymort/gustavo, `appli/cerveau.py`. Protocole : `/lier`, `/etat`, `/demander` (une ligne JSON par phrase : `dit`, `fait`, `attend`, `erreur`, `fin`). Changer l'un oblige à changer l'autre.
- Essais : `tests/travaux.py`, `tests/boitier.py`.

### Écoute fine (GS3)
- `ecoute.py` lance `ecoute_moteur.py` (deux modèles, `fine` et `legere`) avec `python -I`, dans le dossier des voix, et lui parle par l'entrée standard : aucun port. Arrêté après un quart d'heure, il rend sa mémoire. `transcrire()` lève `Pas` si ce n'est pas prêt ; l'appelant garde alors ce qu'il avait.
- Format unique : 16 kHz, une voie, 16 bits. La page convertit elle-même ; ne pas décoder ici un fichier venu d'ailleurs.
- Modèle choisi sur mesure : le modèle NVIDIA de 114 M, quatre fois plus léger, fait moins bien que Vosk. `METIER` corrige les mots de plateau (« ruches »).
- Essayé avec un processeur imité sans AVX2 (Sandy Bridge, comme le T420) : il tourne, vitesse réelle inconnue.
- `voix.py`, `dictaphone.py` et `controle_vocal.py` utilisent encore Vosk. Le micro du PC (GU13) passe par `oreille.py`, sans eux.
- Protocole de Gustav0 : `/ecouter` (son brut) et `/etat?parle` (chauffe le moteur). Essais : `tests/ecoute.py`.

### Micro, conversation parlée et « Gustave ! » (GU13, GL12), 26/12
- `oreille.py` : réglages, guet du nom, pauses (jeu en plein écran, GUSTAVE qui parle, arrêt général). `ecoute_moteur.py guet` lit le micro lui-même (waveIn, parec, pw-record ou ffmpeg) et ne rend que ce qui suit le nom. Le modèle précis relit la phrase et peut l'annuler (`entendu`).
- Sous Windows, charger le modèle avant de lancer le fil qui lit l'entrée standard : les deux ensemble se bloquent.
- Page : `oral.js` (la barre de conversation), `oreille.js` (page « Micro »). La réponse est demandée courte (`boitier.VOIX`) et lue phrase par phrase.
- Le modèle anglais prévu par sherpa pour les mots d'appel a été essayé et refusé : un appel sur deux manqué.
- Essais : `tests/oral.py`, et `--reel` avec les vrais moteurs.

### Écrire d'avance (OP9 à OP11), 26/12
- `vitesse.py` : `ngram-map-k` pour tous (aucune perte mesurée). `greffe.py` et `modeles/avances.json` ajoutent au modèle déjà présent la partie qui devine les mots suivants ; seulement quand il tient en entier sur une carte graphique, car sur processeur elle ralentit (2B : 18,4 puis 14 mots par seconde).
- Le palier « micro » (0,8B) se trompe souvent : 10 essais ratés sur 43 en conversation, 21 à l'épreuve complète. `puissance.ideal` lui préfère « mini » tant que celui-ci reste supportable.

### Internet et redites (IN1, CV1), 26/12
- `monde.py` : météo (Open-Meteo), ville dite ou ville de la connexion, « tu as Internet ? ». `secourir` remplace un « je n'ai pas accès » par une vraie recherche.
- `recherche.py` interroge directement plusieurs moteurs quand SearXNG n'est pas là (Windows, Mac). Un moteur muet est laissé de côté quelques minutes.
- Le petit modèle peut réclamer une recherche en écrivant « CHERCHER : … » (`conduite.CHERCHE`). Cette ligne n'est jamais montrée.
- `conduite.redite` mesure la part déjà dite dans les six dernières réponses ; `Dialogue.renouveler` fait recommencer deux fois, puis retire les phrases répétées.
- Essais : `tests/monde.py` (`--reel` pour la vraie météo et les vrais moteurs), `tests/causerie.py` (l'audit, 50 conversations, workflow « Audit de GUSTAVE »).

### Grandes IA (GC), 25/12
- Choix de Matthieu : Claude Pro et Gemini Pro, sans acheter de crédits. OpenRouter (GC1) est mis de côté.
- `renfort.py` : `echanger` lance le programme officiel non modifié (`claude -p` ou `agy`), dans un dossier vide, question par l'entrée standard. `confier` passe par `registre.executer`, donc journal et accord. `explicite` traite « demande à Claude… », `au_besoin` le renfort décidé par GUSTAVE.
- Branchement : `Dialogue.demander` (grands modèles et demande expresse) et `Majordome.discuter` (petits modèles, une fois sûr que ce n'est pas une action). Un message écrit par une grande IA porte la clé `renfort`.
- Règles des éditeurs, à relire avant tout changement. Anthropic (`code.claude.com/docs/en/legal-and-compliance`) : une appli ne propose pas elle-même la connexion Claude et ne touche pas aux jetons ; la personne peut se connecter dans Claude Code non modifié. Installer Claude Code d'avance dans un produit distribué demande d'accepter leurs conditions commerciales : à régler avant une version publique. Google (`antigravity.google/terms`, article 6) : `agy` non modifié appelé par un autre outil est permis, s'en servir comme simple moteur derrière notre boucle d'outils est interdit. Donc : une question entière, jamais nos outils.
- Pas de crédits : Claude, arrêt si `apiKeySource` n'est pas `none` ou si `rate_limit_info.isUsingOverage` est vrai ; Gemini, `useG1Credits` à faux.
- Non essayé : une vraie réponse de Claude (pas de compte ici), et tout `agy` (son site est bloqué ici, le faux programme de `tests/renfort.py` suit la documentation). Claude Code démarre sur un processeur imité du T420.
- Recherches gardées : ChatGPT, `developers.openai.com/siwc/token-sharing-open-source`. OpenRouter, OAuth PKCE avec retour sur `http://localhost:PORT`.

- Limites : la même conversation ouverte en même temps sur le PC et sur le téléphone, la dernière qui répond gagne ; sur iPhone, l'appli ajoutée à l'écran d'accueil demande un nouveau code. Essais : `tests/distance.py` (`--garder` laisse la page ouverte).

### Savoir-être, compétences, dossier de travail (GA1 à GA3, GA13 à GA15), 25/12
- `conduite.py` : `CHARTE` (grands modèles, dans `cerveau.systeme`), `PETITE` et `ECHANGES` (petits modèles, dans `majordome.DISCUTER` et `EXEMPLES`), `situation()` (une consigne placée devant la question), `directe()` et `deuil()` (réponses écrites d'avance), `urgence()` (vie en danger : passe avant tout, jamais laissée au modèle). Numéros français : 15, 112, 114, 17, 18, 3114, 3919, 119.
- Leçons du vrai modèle de 2B : il recopie les exemples d'une fiche au lieu de s'en inspirer, donc pas d'exemple tout prêt dans une fiche, et pas de fiche pour un texte à écrire (`Majordome.court`). Un prompt plus long lui fait rater « raccourcis cette phrase ». Il boucle parfois : `cerveau.boucle` coupe. Une consigne juste devant la question marche mieux qu'une règle au début.
- `competences.py` : fiches françaises (`/usr/share/xiii/competences/*.md`, champs `forts` et `faibles`, motifs sur le texte sans accents), skills du dépôt (`depot.zip`, fabriqué par `outils/competences.py` à partir de `.claude/skills` et de `outils/competences.txt` : ajouter un skill demande une ligne dans ce fichier, puis relancer l'outil), dossier de la personne. `pour()` donne le bloc à placer devant la question ; il n'est jamais gardé dans la conversation. Une compétence n'ouvre aucun droit.
- Un invité ne voit pas les compétences de la personne (`competences.INVITE`).
- Dossier de travail : `Dialogue.dossier`, posé pour le fil en cours par `francais.travail()`. `trouver`, `chemin`, `dossier_dit` et les gestes sans dossier nommé commencent là.
- `page_locale.py` : la page web servie à l'ordinateur lui-même (127.0.0.1:8016), avec un laissez-passer signé à usage unique. C'est la fenêtre de l'application Windows.
- Application Windows : `babymort/suite-xiii`, branche beta, dossier `gustave/`. `poste/xiii/` et `poste/partage/` viennent d'ici, ne pas les modifier là-bas. Ce qui remplace Linux est dans `poste/compat/windows/gustave_windows.py`. Le workflow « GUSTAVE » installe l'application sur un vrai Windows, télécharge le modèle, lui parle, puis la retire ; sans ça, aucune version n'est signée.
- Essais : `tests/competences.py`, `tests/page_locale.py`, `tests/conversation.py` (vrais modèles, joué par le workflow « Épreuve de GUSTAVE » ; à relire, le jugement automatique n'attrape que les fautes nettes).


## Visi, l'audit, les disques, le réseau (VI1 à VI3, CV2, DQ1, RS1, 26/12)
- Visi : `gustave-web/visage.js`, chargé avant `plus.js`. Une horloge par Visi (`monterVisi`) : deux Visi ne partagent plus rien, c'était la panne du menu. États dans `ETATSVISI`, gestes dans `GESTES`, bulles par `bulle` et `demanderPar`. Dans la fenêtre rapide, il arrive après la page.
- Ce qu'un petit modèle rate se règle sans modèle, dans `causette.py` : `exact` (répéter, l'heure, le prénom, la suite d'un calcul), `jeu` (quiz, devinettes), `reprise` (retoucher un texte : le texte part seul au modèle, avec le changement), `mesure` (pas deux questions de suite, jamais d'insulte), `tutoyer`. Les consignes par situation restent dans `conduite.SITUATIONS`. Chaque défaut trouvé garde son essai dans `tests/causette.py`.
- Nouvelles : `monde.actus`, cinq titres de Google Actualités, « la 2 » va lire l'article. Après une recherche, une suite introuvable ne passe plus par le modèle : il inventait.
- Audit : `tests/causerie.py`, lancé par `causerie.yml` quand ce fichier, `tests/causette.py` ou `tests/monde.py` change. Les compteurs automatiques ne voient pas tout : relire les conversations.
- Disques : `gustave.lieu(genre, nom)` rend le chemin d'un fichier là où il est, tous disques confondus ; ne plus construire un chemin avec `dossier_modeles()` pour lire. Réglages : `dossiers` (par défaut), `ailleurs` (autres dossiers connus), `racines` (dossier choisi sur un disque), `quitte` (copies en cours d'effacement). Page : `PAGES.disques`, module `emplacements`.
- Réseau : `voisinage.py`. Rien n'est regardé avant une demande. Adresses privées seulement, liens fabriqués ici depuis la liste, aucun mot de passe essayé. Le lecteur de pages web (`recherche._joindre`) continue de refuser le réseau local. `tests/voisinage.py` joue une maison fausse et n'interroge aucune machine ; ne pas y ajouter de vrai tour du réseau.

## Boîte XIII : fil unifié (M3)
- Deux sources, une seule liste (`~/.local/share/xiii/boite/conversations.json`) :
  - pages officielles connectées : `/usr/share/xiii/boite-pages.js`, chargé dans un monde à part (`xiii`) de chaque page WebKit. `lister` ne touche à rien, `ouvrir` ouvre la conversation (donc la marque lue là-bas), `repondre` vérifie le destinataire, écrit, relit, puis envoie ;
  - `courrier.py` : IMAP et SMTP, avec le jeton des « Comptes en ligne » de Linux (GOA, Google et Outlook perso) ou un mot de passe d'application.
- Repères des pages : rôles, `data-*` et identifiants d'essai, jamais les classes brouillées. Si un service change, la Boîte affiche « a changé sa page » ; le bouton Copier donne un diagnostic sans aucun message. Corriger `boite-pages.js` et la page d'essai de `tests/boite/`.
- Les pages restent posées en transparence par-dessus la pile (`Boite.montrer`) : une page masquée ne dessine plus sa liste.
- Règle d'envoi : au moindre doute (nom en double, conversation qui change, texte mal écrit), rien ne part et le texte revient dans la zone de saisie.
- La fenêtre tient le verrou `.ouverte` ; sans elle, `courrier.tout_relever()` relève les mails (GUSTAVE). WhatsApp, Teams et les pages demandent la Boîte ouverte.
- `tests/boite.py` : pages d'essai, serveur IMAP et SMTP chiffré, comptes en ligne imités. Jamais essayé ici sur de vrais comptes.

- Comptes (M4) : clés « gmail », « gmail-2 »… (`boite-comptes.json`, noms dans `boite-noms.json`), une session par clé dans `web/<clé>`. `source(c)` dit d'où vient une conversation ; `non_lus` additionne par service, `non_lus_comptes` compte par compte.
- Équipe (M5) : champs `etiquettes`, `pour`, `rappel`, `projet` de chaque conversation. `veiller()` est appelé chaque minute par la barre et ne fait rien si la fenêtre est ouverte. Les notifications des pages sont coupées, `nouveaux()` et `prevenir()` les remplacent.

### Chercher une compétence, la contrôler, la corriger (GA3 à GA5), 25/12
- `trouver_competences.py` : `chercher()` interroge GitHub (sujets `claude-skills` et `agent-skills`, sans compte), garde trois propositions au plus. `mots_cles()` traduit les mots français courants ; seuls ces mots partent. L'API de GitHub limite à 10 recherches par minute et 60 lectures par heure : une recherche en coûte jusqu'à 10.
- `preparer()` télécharge dans `quarantaine/`, ne garde que des textes, relève le numéro de version dans l'archive, et contrôle aussi les textes joints. `installer()` copie ce dossier-là, sans rien retélécharger. `.origine.json`, à côté du `SKILL.md`, garde dépôt, version, licence et alerte.
- `essayer()` : un `Dialogue` sans aucun outil. C'est l'espace isolé : rien d'exécutable n'est là, et la méthode ne peut rien faire faire.
- Un texte joint suspect n'est jamais rendu par `contenu()`, même si la compétence a été relue et allumée.
- Corrections (GA3) : `Dialogue.proposer_retour()` les propose après une remarque sur la façon de répondre (`RETOUR`), une fois par compétence et par conversation. Elles vivent dans `competences.json` (`retours`), pas dans le fichier de la compétence. Jamais pour une fiche « fidèle » (santé, droit, argent).
- `studio_donnees.py` : les données de Studio XIII (tâches, mémos, tableaux) sorties de `studio.py`, qui les réimporte. Sans ça, « c'est quoi… » et « donne-moi… » plantaient dans l'application Windows. Un module de GUSTAVE ne doit importer aucun module qui ouvre une fenêtre, même dans une fonction.
- Essais : `tests/trouver_competences.py` (faux GitHub), et `--reel` dans « Épreuve de GUSTAVE » (vrai GitHub, rien d'installé). Pas encore passé par ZZ.
- 25/12 : ce module et le retour en arrière avaient pris les noms `trouver.py` et `retour.py`, déjà utilisés par la recherche par action et par Retour plateau. `trouver.py` est resté écrasé sur beta de 12 h 44 à 14 h ; il est rétabli à l'identique. Avant de créer un module, vérifier que le nom est libre (`git ls-files`).

### « Mon GUSTAVE » : un modèle par métier (GA6), 25/12
- `modeles.py` : les données. Catalogue livré (`/usr/share/xiii/modeles/catalogue.json`, refait par `outils/modeles.py` là où Hugging Face est joignable) et modèles ajoutés par la personne (`~/.config/xiii/gustave-modeles.json`). `G.PAR_CLE` contient les deux ; `G.PALIERS` reste la liste des cinq modèles réglés pour GUSTAVE. Utiliser `G.petit(clé)`, jamais `clé in PETITS`.
- `moteurs.py` : le modèle de base (port 8013) ne change pas. Un second llama-server (port 8018) porte un spécialiste à la fois, démarré à la demande par le service, arrêté après dix minutes. Le chat et le service se parlent par `moteurs-veut.json` et `moteurs.json` ; `.second-verrou` fait passer les demandes l'une après l'autre.
- Le spécialiste local passe par le même chemin que le modèle emprunté (`Dialogue.prete`, `emprunt.Perdu`) : s'il ne démarre pas ou lâche, le modèle de base répond.
- `metier()` décide avec des mots, pas avec un modèle. Une demande qui agit sur le PC (`AGIR`) reste au modèle de base ; un spécialiste n'a aucun outil. Avec les petits modèles, il n'est appelé qu'une fois sûr que ce n'est pas une action (`Majordome.discuter`).
- Voir une image : `--mmproj` sur le second moteur seulement. Sur le premier, llama-server ne saurait plus garder les consignes lues.
- Un mélange (`.gustave`) est un fichier reçu, donc suspect : `modeles.valide()` n'accepte qu'un dépôt Hugging Face, un fichier .gguf et une empreinte ; chaque modèle est contrôlé avant de servir, même copié d'une clé USB. Ni clé, ni adresse de serveur n'en sortent.
- Essais : `tests/moteurs.py` (faux moteur), `--reel` et `tests/images_modele.py` dans « Épreuve de GUSTAVE ». Le 25/12, sur les machines de GitHub (4 cœurs, sans carte graphique) : klein 415 s par image, zimage 1063 s, les deux justes. Trop long pour chaque envoi : remettre « images klein » dans la liste des parties quand `images.py` change. Pas encore passé par ZZ.

### Banc d'essai et retour en arrière (GA9, GA10), 25/12
- `arriere.py` : le service compare l'état toutes les vingt secondes et range l'état **d'avant** quand il a changé. Aucun appel à ajouter ailleurs : une nouvelle façon de changer un modèle ou une compétence est suivie d'office. Pour suivre un réglage de plus, l'ajouter à `CLES`. « Comme hier » = le premier point pris après minuit.
- Les contenus sont rangés une fois, sous leur empreinte (`retours/objets`). Les modèles eux-mêmes ne sont pas copiés : effacés, ils se retéléchargent. Les adresses de serveurs, qui portent des clés, ne sont pas suivies.
- `banc.py` : deux passages l'un après l'autre, mêmes consignes, sans outil. Le chargement du modèle n'est pas compté. `a_prendre` dans `moteurs.json` : modèles à télécharger pour comparer, sans les choisir. Le métier « Voir » ne se compare pas encore.
- Essais : `tests/arriere.py`, et la partie banc de `tests/moteurs.py`. Pas encore passé par ZZ.

### Retouche et agrandissement (GA7), 25/12
- `atelier_image.py` : `gestes()` lit la phrase, `retouche.py` (Photos XIII) applique, `agrandir.py` agrandit. Rien de tout ça n'invente : l'original reste, une copie se range à côté.
- `changer()` redessine en partant d'une image, **seulement** si `images.dessine()` la reconnaît : `dessins.json` garde l'empreinte de chaque dessin de GUSTAVE. C'est voulu : un modèle local n'a aucun garde-fou contre le détournement de la photo d'une vraie personne. Ne pas ouvrir ce chemin aux photos.
- `majordome.g_atelier` passe avant le découpage des phrases (« en noir et blanc » contient « et »). Une nouvelle tournure se teste avec la liste NON de `tests/atelier_image.py`.
- Windows : Pillow se pose au premier usage si l'installateur ne l'a pas mis. `agrandir.py` y prend une version fixe de Real-ESRGAN, contrôlée par son empreinte. Sans carte graphique (T420), agrandissement classique, annoncé comme tel.

### L'équipe d'IA, les agents et le confort (EQ, AT, OP, PE, MO, VS), 26/12
- **Qui répond** : `equipe.py`. Une liste `[{id, on, passe}]`, générale (`equipe` dans les réglages) ou propre à une conversation (`Dialogue.equipe`). `mener()` descend la liste : première IA cochée, disponible, capable (`capable()`). `passe` vaut `auto` ou `demander` ; refus : la suivante. Remplace « GUSTAVE, Auto, Claude ». `avec` n'est plus qu'une traduction pour la page du téléphone. `aiguillage.py` ne garde que `poids()`, `jauge()` et `tension()`.
- À garder : au-delà de 80 % de la limite Claude, la carte s'affiche même en Auto ; une question personnelle aussi ; une tâche de fond (`d.origine`) ne confie rien d'elle-même ; ChatGPT et Gemini n'ont pas les outils du PC.
- **Hybride** : `hybride.py`. Addition ou séquençage, questions posées en même temps, une IA réunit. `d.voix` porte ce que chacune a répondu.
- **Agents** : `agents.py`. Reconnus par leurs mots clés (`trouver`), tâches imbriquées sur trois rangs. Une tâche n'a aucun droit sur le PC : elle rend un texte, une image ou une page.
- **Pages créées** : `visuels.py`, rangées dans Documents/GUSTAVE/Pages, servies par `/api/visuel` dans un cadre isolé (`REGLES` : ni réseau, ni accès à la page). Ne jamais ajouter `allow-same-origin`. Les petits modèles passent par `depuis_texte()`.
- **Personnalité** : `personnalite.py`. Un choix fixe entre dans les consignes (`dite()`), Auto se joint à la question (`ton()`) pour ne pas faire relire les consignes. « Parler de tout » (`sans_filtre`) lève la morale et les refus sur les sujets difficiles, en texte seulement. Il ne touche ni à `images.refus`, ni aux photos de vraies personnes, ni aux urgences de `conduite.py`. C'est voulu.
- **Vitesse et repos** : `vitesse.py`. Le modèle est déchargé après dix minutes sans question, pendant un jeu en plein écran, ou quand un spécialiste a besoin de la carte (`G.ceder`) ; `G.eveille()` attend son retour. `regler()` essaie moteur, taille de lecture, cœurs et écriture à l'avance, garde le plus rapide dans `etat.json` (`profils`). Sous Windows `--load-mode none` évite la seconde copie du modèle en mémoire vive. `effort.SECONDES` : 6 s au niveau Moyen, 45 au Fort.
- **Voix** : `parole.py`, sherpa-onnx **1.13.8, version fixée**. La 2.0 a retiré espeak-ng : les voix Piper y restent muettes. Quatorze voix, extraits dans `gustave-web/voix/`. « Gilles » a été écarté, son fichier ignore les voyelles nasales. Pour refaire un extrait : installer la voix et appeler `parole.dire`.
- **Dossiers** : `emplacements.py` (modèles, images et vidéos, voix, compétences). Copie, vérifie, bascule, puis efface. Noms de dossiers sans accent, certains moteurs les lisent mal sous Windows. `poser()` sert à l'installateur.
- **Notifications** : `avis.py`. `avis.dire(titre, texte, genre, vers, cle)` : `vers` est la page qui répare, `cle` remplace au lieu d'empiler. Le liseré lit `avis.telechargements()`.
- **La page** : `plus.js` et `plus.css`, chargés avant `page.js`, sans rien exécuter au chargement. Réglages en colonnes : `reglages.GROUPES`. Un module qui a sa page expose `panneau()` et `ordonner(c)`, servis par `/api/plus/<module>`, seulement devant ce PC. Les anciens dialogues sont déplacés dans la troisième colonne par `accrocher()`. Un identifiant ne sert qu'une fois dans `index.html` : sept étaient en double, et la file de travaux ne marchait plus depuis la page.
- **Visi** : `visi.js` vient de `gustavo` (MIT, joshkim456). Ne pas le modifier ici.
- **Windows** : l'installateur demande le dossier du programme et celui des modèles (`GUSTAVE_BASE`, `GUSTAVE_MODELES`), déménage une installation existante, et ne se mêle jamais à d'autres fichiers (`.gustave` marque son dossier).
- Essais : `tests/equipe.py`, `tests/confort.py` (`--voix` fait vraiment parler chaque voix), `tests/emplacements.py`, `tests/page_reglages.py`. Pas essayés : une vraie carte graphique, de vrais comptes dans l'hybride et les agents, une image faite par ChatGPT ou Gemini, ZZ.

### « Auto » et la jauge de Claude (ID1), 26/12
- `aiguillage.py`, appelé par `avec_claude.tenter` quand `d.avec == "auto"`. `poids()` note la difficulté de 0 à 4 par des règles (aucun modèle n'est appelé), `_force()` dit ce que le modèle du PC sait porter, `tension()` compare la consommation à la réserve (`auto_reserve`, 80 % par défaut) et au temps écoulé. `choisir()` rend qui, pourquoi, et avec quel modèle de Claude (Sonnet pour une question moyenne ou quand la limite file).
- `secours()` : en Auto, si le modèle local dit qu'il ne sait pas, Claude reprend la même question. Appelé par `cerveau.py` et `majordome.py`.
- `d.force = "claude"` : pour un seul tour. C'est le bouton « Avec Claude » sous une réponse de GUSTAVE.
- À garder : une question personnelle ou une confidence ne part jamais d'elle-même en Auto ; un geste sur le PC reste à GUSTAVE ; en Auto, l'absence de Claude ne s'annonce pas.
- Jauge : `renfort._jauger()` lit `rate_limit_event.rate_limit_info.unifiedWindows` de Claude Code (session de cinq heures, semaine). Rien à afficher avant sa première réponse sur ce PC. Ce que la personne consomme dans l'appli Claude y est compté, mais n'apparaît qu'à la réponse suivante.
- `telephone.html` : `PAGE_VERSION` 1.1, le choix GUSTAVE, Auto ou Claude. Essais : `tests/aiguillage.py`, et `tests/avec_claude.py --vrai` avec le programme officiel devant un faux serveur. Jamais essayé avec un vrai abonnement.

### Un seul GUSTAVE par Google (ID6, CG2), 25/12
- `commun.py` : deux usages d'un même script Google (`gustave-web/google/relais.gs`, collé par la personne dans un classeur à elle, `@OnlyCurrentDoc`). PC et PC : coffre de données chiffrées (`h/ID` conversations, `p/ID` paquet de `partout.py`, `telephones`, `page`). Téléphone et PC : courrier par boîte (`pc-…`, `tel-…`), relevé toutes les 15 s au repos, 2 s pendant une conversation.
- Chiffrement : `sceau.py`, AES-256-GCM par l'OpenSSL que Python emploie déjà (ctypes), lisible par WebCrypto dans la page. Une clé par usage (`derive`). Le script ne connaît que l'empreinte du jeton. La clé n'est écrite chez Google que si la personne le choisit (onglet « Nouveau PC »).
- À garder : un téléphone ajouté sur un PC n'est obéi par un autre qu'après « L'accepter ici » devant lui. Chaque demande porte le code d'ouverture, un numéro unique et l'heure ; rejouée, vieille de plus d'un jour ou mal chiffrée, elle est ignorée. Seuls les fichiers de la dernière réponse, d'après le journal, peuvent partir vers le téléphone.
- Conversations : la marque ignore `claude` et `dossier`. Si l'une prolonge l'autre, la plus longue gagne ; sinon les deux restent. Une conversation en cours n'est jamais touchée. Les tâches programmées (`prog-`) et les conversations sans trace ne partent pas.
- `telephone.html` est servie par le script, et un PC la remplace dans le coffre : en la changeant, monter `PAGE_VERSION`. Changer `relais.gs` oblige la personne à le recoller et à redéployer : à éviter.
- `partout.py` porte aussi les réglages de goût (`REGLAGES`, préfixe `s/`). Jamais les droits, les dossiers interdits ni l'accès à distance.
- `qr.py` : QR code sans dépendance. Essais : `tests/commun.py` (deux PC, un téléphone, `faux_google.js` qui joue le vrai script dans Node), `tests/commun_page.py` (navigateur). Jamais essayé avec le vrai Google.

### Puissance du PC (ID5), 25/12
- `puissance.py` : une mesure avec le modèle qui tourne (`/completion`), puis vitesse × poids pour prévoir les autres. `poids()` compte la part active des modèles à experts. `ideal()`, `proposition()` (une fois par mesure), `au_besoin()` au premier démarrage. Rien ne change sans accord.
- `gustave.lent(p)` se sert de la mesure quand elle existe. `tests/puissance.py` a un faux moteur ; `tests/changer.py --reel` compare la prévision à la réalité.

### GUSTAVE apprend de Claude (ID2), 25/12
- `apprendre.py` : `merite()` décide s'il faut proposer, `preparer()` demande la méthode à l'IA qui a répondu, `nettoyer()` retire noms, adresses et chemins, `garder()` l'écrit comme compétence d'origine « apprise ». Rien n'est gardé sans relecture. Trois « Non merci » de suite et il ne propose plus.

### Installateur .exe et logo (WN1, WN2), 25/12
- Dans suite-xiii : `gustave/installer/Installeur.cs` (fenêtre C#, compilateur livré dans Windows) contient le même script que le .cmd. `outils/executable.py` le refait seulement si ses sources ont changé (`executables.json`) ; la CI Windows le construit, l'essaie, et le travail « signer » l'envoie.
- Le logo est le zéro de Gustav0 : `gustave.ico`, `icone.png`, `xiii-gustave.svg`. Sous Windows, `demarrer.icone()` rafraîchit les raccourcis déjà posés.

### Le même GUSTAVE partout (GA11), 25/12
- `partout.py` : un registre par PC, chaque élément porte l'heure de son dernier changement, le plus récent gagne. Un retrait est un élément marqué, jamais une absence.
- Clés du registre : `c/` fichier de compétence, `e/` état (éteinte, allumée, toujours, relue), `r/` corrections, `m/` ligne de mémoire, `g/` modèle d'un métier. Un nouveau genre s'ajoute dans `ici()`, `_bon()` et `_appliquer()`.
- Liaison : `/partout` (boitier.py) et `/api/partout` (distance.py), refusés tant que l'appareil n'est pas dans `accueille`. Prêter son modèle ne donne donc pas accès à la mémoire. Le relais `/pc/ID/` ne laisse pas passer cette route.
- Dossier : `GUSTAVE/Partout/ID.gustave-pc`, un fichier par PC. OS XIII y va par l'API Drive, Windows par le dossier de Google Drive : c'est le même endroit.
- `ecarts` : choix d'un autre PC que celui-ci ne peut pas suivre. Sans lui, le petit PC déferait le choix du gros.
- Essais : `tests/partout.py`, `tests/atelier_image.py`. Pas encore passé par ZZ. Jamais essayé avec un vrai Google Drive.

### Vidéos (GA8), 25/12
- `videos.py` : même moteur que les images. `images.tourner()` démarre KoboldCpp, suit l'avancement et l'arrête ; un seul à la fois sur le PC (`.moteur`). Tout ce qui crée une image ou une vidéo passe par là, et « Arrêter » le coupe.
- Modèles et empreintes dans `videos.MODELES`, relevés par `outils/videos.py` (partie « releve videos » de l'épreuve, à remettre dans la liste au besoin). Le fichier umt5 est commun aux deux Wan : `effacer()` ne le retire que s'il ne sert plus.
- Le moteur rend un WebP animé et un AVI. Le WebP réunit les images semblables : `enregistrer()` les remet, sinon la vidéo accélère. L'AVI ne sert que pour le son (LTX).
- Animer une image : seulement un dessin de GUSTAVE, comme pour la retouche. Ne pas ouvrir ce chemin aux photos.
- Sans carte graphique : `chez()` cherche un PC relié qui a déjà un modèle de vidéo, `demander_a()` lui passe la description par `/video` (maison) ou `/api/video` (Tailscale). Seul un texte part. Sinon `impossible()` explique et prépare la description pour l'application Gemini.
- `registre.MONTRE` : ce qui s'affiche dans la conversation (images jpg comprises, qui manquaient depuis GA7, et vidéos). `/api/image` répond aux demandes par morceaux.
- Wan 2.2 5B ne rend que du bruit sous 832 × 480 : ne pas ajouter de taille plus petite. Vérifié le 25/12 avec les vrais modèles, images regardées : 832 × 480 à partir d'un texte et d'un dessin, 1280 × 704 à partir d'un texte. Un premier essai en 320 × 192 passait pour bon alors que l'image était illisible, d'où `suivi()` dans `tests/videos.py`, qui compare les images entre elles.
- Sans carte graphique, ces essais prennent plus d'une heure : `videos wan-5b 832x480 9` se remet dans la liste de l'épreuve au besoin, `videos wan-petit` y reste.
- Jamais essayé : une vraie carte graphique, LTX, deux vrais PC. Essais : `tests/videos.py`.

### La Méthode, la réflexion et ALPHA (AG1 à AG8), 25/12
- `methode.py` lit `/usr/share/xiii/methode/NN-nom.md` : un chapitre par fichier, `mots` dit quand il sert, « ! » marque les règles du noyau, « chantier: oui » le réserve aux projets. Ajouter une règle : une ligne « - … », courte, sans doublon. Aucune règle ne donne un droit.
- Dosage : petit modèle, une règle jointe à la question (`rappel`) ; modèles moyens, le noyau dans les consignes et les chapitres utiles (`pour`) ; ALPHA dans un projet avec une grande mémoire, tout (`entiere`).
- Contrôles sans modèle : `polir` (formules creuses), `comptes_faux` (calculs refaits), `code_faux`, `fautes`. `Dialogue.soigner()` les applique ; au niveau Fort, il rend une fois les fautes au modèle.
- `effort.py` : un niveau vaut des secondes de réflexion, converties en mots-machine selon la vitesse mesurée (`vitesses` dans l'état). `appel(..., niveau=)` active la réflexion du modèle et son budget (`reasoning_budget_tokens`). Pour agir avec des outils, seuls Fort et Maximum réfléchissent. Un appel de classement ne réfléchit jamais.
- `probleme.py` : un énoncé chiffré (« 3 jours à 45 € plus 0,20 € du km… ») ne passe plus par le calcul du majordome ni par l'agenda, qui le prenaient de travers. Le modèle écrit les calculs, le programme les fait, deux essais doivent tomber d'accord.
  - `oublies()` voit une donnée de l'énoncé ou une étape restée sans usage : l'essai suivant le sait, et à deux oublis le compte est refusé. `arrondir()` : « jours entiers » en dessous, « cartes à acheter » au-dessus. `calendrier()` compte les jours sans modèle.
  - Le modèle « mini » ne réfléchit jamais (`effort.SANS`) : mesuré trois fois, il trouve moins de bonnes réponses en réfléchissant.
  - Mesures du 25/12 avec de vrais modèles, sur huit problèmes jamais vus : 9B 7, léger 7, mini 3. Tous comptent une demi-journée pour une journée. Les neuf autres questions ont servi à régler le code, leur note (9B 9, léger 7 à 9, mini 4 à 7) est flatteuse. Avant `probleme.py`, sur les six premières : 1 et 1.
  - Ces huit questions sont dans `NEUVES` (`tests/alpha.py`). Si l'une sert un jour à corriger le code, la remplacer.
- `alpha.py` : `equipe`, `mener` (plan, parts, assemblage, relecture par un autre, corrections). Le chef est le métier « chef » de `moteurs.py` ; sans choix, le plus fort présent selon `RANG`. Sans modèle assez fort, ALPHA se tait et GUSTAVE répond comme avant.
- Modèles en plusieurs fichiers : `suite` dans la fiche, `gustave.parties()`. Le premier fichier se pose en dernier : tant qu'il manque, le modèle n'est pas là.
- Consigne générale : `methode.consigne()`, réglage « consigne ». Elle ne part que dans une conversation tenue par Claude.
- Relevé des modèles : `outils/modeles.py` et `outils/geants.py`, joués par `.github/workflows/releve.yml`.

### Réglages de GUSTAVE dans sa fenêtre (RG1 à RG4), 25/12
- Décision de Matthieu : aucun réglage de GUSTAVE dans les Paramètres d'OS XIII. `reglages.py` décrit chaque rubrique en lignes (titre, texte, ligne, form, code, etat), la page les dessine (`dessinerLigne`), `page_locale.py` les sert sur `/api/regler`. Ajouter un réglage : une ligne dans la rubrique et son geste dans `GESTES`. Jamais servi à un téléphone.
- `vitre.py` : la page dans une fenêtre WebKit (`xiii-gustave fenetre`, `xiii-gustave reglages [rubrique]`) et dans le volet Super + J (`ia.py`). `agent.Chat` ne sert plus qu'à l'Atelier et à OpenJarvis. Une demande de la barre passe par `/entrer?…&d=`, avec le laissez-passer signé.
- `pages_index.GUSTAVE` : les anciens liens `xiii-parametres --page gustave…` ouvrent la bonne rubrique.
- Changer de modèle (`gustave.py`) : `commande()` ne force plus la carte graphique, `dit_un_mot()` fait écrire un mot avant de dire « prêt », `demarrer()` retente au processeur, `repli()` prend un modèle déjà là, `pourquoi()` donne la raison. `guide()` remplace `petit()` pour choisir entre guides et outils. Essai avec de vrais modèles : `tests/changer.py --reel`.
- Tâches programmées hors d'OS XIII : `gustave._chaque_minute`. Essais : `tests/reglages.py`.

### Claude tient une conversation (CC1, CC2), 25/12
- `avec_claude.py` : `Dialogue.avec == "claude"`. `converser()` lance Claude Code avec un relais d'outils (`relais_claude.py`, MCP par l'entrée standard) vers une porte locale ouverte le temps de la réponse. Chaque outil passe par `Dialogue.agir` : mêmes accords, même journal, mêmes interdits. Ni terminal, ni accès direct aux fichiers, sauf Read, Edit et Write dans un projet.
- Fil : `--session-id` puis `--resume`, depuis un dossier fixe (Claude Code range ses fils par dossier). `d.claude` = fil, dossier et `vu`, le nombre de messages qu'il connaît ; les suivants lui sont racontés. Fil introuvable : toute la conversation est racontée.
- Coupé : `d.relais` (plan, gestes faits, fichiers changés, derniers mots) part dans le contexte du modèle suivant, et dans RELAIS.md pour un projet. Un petit modèle ne tente pas de finir : `point()` dit où on en est.
- Modèle : Opus par défaut (réglage `claude_modele`), comme l'offre Pro. Pas Fable, qui peut passer en crédits. L'arrêt avant tout crédit payant n'a pas changé.
- La consigne générale et la mémoire partent chez Anthropic dans ce mode seulement, et la page le dit.
- `outils_gustave` : `montrer_plan` et `proposer_choix`, montrés par la page sans passer par le journal. `plan_dabord` bloque dans `agir()` tout ce qui modifie tant que le plan n'est pas accepté.
- `fils.py` : reprendre une question (les suites remplacées attendent dans `autres`), chercher, renommer, effacer. Conversation sans trace : `d.prive`, et `souvenirs.sans_trace()`.
- Essais : `tests/avec_claude.py` avec `faux_claude.py` et `faux_anthropic.py` ; `--vrai CHEMIN` joue les mêmes cas avec le programme officiel (partie « claude » de l'épreuve). Jamais essayé : un vrai compte. Pas encore passé par ZZ.

### Projets (AG5 à AG7), 25/12
- `chantier.py` : une conversation dont le dossier est dans un dépôt Git devient un chantier. Outils `projet_*`, jamais une commande libre : seuls les essais du projet se lancent, avec accord.
- Copies de travail dans Documents › GUSTAVE › Chantiers. Là, changer un fichier se fait sans demander (git garde tout) ; dans un autre dépôt de la personne, chaque changement demande. L'envoi demande toujours.
- `preparer()` refuse la branche publique, un secret, un fichier qui ne se lit plus. `GARDES` : les fichiers qui protègent la personne, signalés avant l'envoi.
- Relais : `docs/RELAIS.md`. Claude Code travaille dans la même copie, sans terminal ni Git, et lance les essais par GUSTAVE (`avec_claude.py`) ; sa limite atteinte, `_alpha()` reprend avec `d.relais`.
- GitHub : `gh auth login`, code à recopier. Le jeton reste chez gh.
- Essais : `tests/alpha.py` (`--reel mini|leger|standard`), `tests/chantier.py`. Jamais essayé : un vrai compte GitHub, un vrai Claude dans un projet, un modèle de plus de 20 Go. Pas encore passé par ZZ.

### Veille (GA12), 25/12
- `veille_ia.py` (`veille.py` est l'écran de veille d'OS XIII). Trois sources : version suivante d'une famille employée, compétences GitHub changées, modèles très suivis. Cinq propositions au plus.
- `nom()` lit famille, version, taille et particularités dans le nom d'un dépôt. Une particularité (coder, vl…) doit être la même des deux côtés.
- Mettre à jour une compétence : `trouver_competences.reprendre()` prépare la nouvelle version, qui passe par le contrôle habituel ; `installer()` remplace alors l'ancienne sur place.
- Essais : `tests/veille_ia.py`, et `--reel` dans l'épreuve. GA8 et GA12 : pas encore passés par ZZ.

## Version et mise à jour de GUSTAVE (MJ1, 26/12)
- `version.py` : la page (`PAGES.version` dans `plus.js`), l'annonce de Visi (`annonce()`, servie par `/api/etat` sous `maj`, à cette page seulement), les phrases « quelle version ? » et « mets-toi à jour ».
- Application Windows, Mac et Linux : la page pose un ordre dans `miseajour.DEMANDE` (chercher, installer, relancer), la boucle de `demarrer.py` l'exécute. `miseajour.SUIVI` dit où elle en est. La signature, l'essai sur place et le retour automatique n'ont pas changé.
- Avant, l'application s'installait et redémarrait seule, même pendant une réponse. Maintenant elle demande. L'installation automatique existe au choix (`maj_seule`), et attend dix minutes sans activité.
- OS XIII : `maj.verifier` toutes les 6 h ; l'installation ouvre Paramètres, page « maj ».
- Piège vécu : `maj.py` n'existe pas dans l'application (`ECARTES`). Un `import maj` placé trop tôt empêchait le modèle de démarrer sous Windows ; trouvé par « Essai réel », jamais signé. Depuis, un guetteur en panne n'arrête plus `servir()`.
- Les installateurs déjà téléchargés appellent `miseajour.une_fois()` : ce nom ne change plus (`essais.py` lit les installateurs et vérifie).
- Essais : `tests/version.py`, et `gustave/outils/essais.py` du dépôt suite-xiii avec le vrai lanceur.

## « Demander à GUSTAVE » dans les applis (I4, M6, 26/12)
- `aide.py` (sans interface) : les demandes toutes prêtes de chaque appli, l'appel au modèle, le nettoyage de la réponse, `a_verifier` (chiffres, heures et liens absents de la source, ou perdus dans une réécriture). Toujours le modèle de ce PC, même si une autre IA est choisie ailleurs : ce sont des mails et des notes.
- `demande.py` : le panneau, le même partout. `Demande(travail, accepter, actions, …)` ; `panneau()` et `ouvrir()` pour le replier. Rien ne change avant l'accord, la réponse se corrige sur place, Échap arrête, Ctrl + Entrée accepte.
- Branché dans Notes (sélection ou note entière, un seul Ctrl + Z), la Boîte (brouillon, résumé, étiquettes, onglet « Sans réponse »), Fichiers (question sur un document, noms en lot), Organiser (étapes d'une carte), Paramètres (trouver la page). L'Atelier de code garde sa conversation, qui montre déjà ses changements avant de les poser.
- Boîte : aucun envoi, jamais. Une notification par jour au plus pour les messages sans réponse (`sans-reponse.json`), à couper dans « Comptes ».
- Lu avec de vrais modèles, puis corrigé dans le code et non dans la consigne, qui ne suffisait pas : sans réponse connue à une question, GUSTAVE la demande (`questions`) ; une affirmation que la personne n'a pas dictée est signalée (`pas_dit`) ; une correction est comparée ligne à ligne (`_meme`) et une ligne réécrite est laissée telle quelle ; le modèle « Tout petit » n'écrit pas à la place de quelqu'un.
- Pour une nouvelle appli : une liste d'actions dans `aide.py`, un `panneau` dans la fenêtre, un cas dans `tests/aide.py` et un dans `tests/aide_modele.py`.
- Essais : `tests/aide.py` (faux modèle, vraies fenêtres) ; `tests/aide_modele.py` avec quatre tailles de modèle, dans le workflow « GUSTAVE dans les applis ».

## Recherche web de GUSTAVE (GU5)
- `recherche.py` : `chercher_tout` (SearXNG, plusieurs moteurs, secours par Wikipédia), `lire_page` (HTML ou PDF), `passages` (les morceaux utiles), `repondre` et `verifier` (chiffre absent des pages ou source inventée = phrase retirée), `approfondir` et `rapport` (page HTML dans Documents/GUSTAVE).
- SearXNG (AGPL, non modifié, ≈ 140 Mo installé) va dans `~/.local/share/xiii/gustave/searxng`, 90 s après l'ouverture de session, puis est remis à neuf toutes les trois semaines : les moteurs changent souvent. `recherche-searxng.py` l'appelle une fois par recherche : aucun serveur, aucun port.
- Sécurité : la connexion refuse toute adresse du réseau local, y compris après un renvoi. Pour les grands modèles, `lire_page` demande l'accord si l'adresse ne vient ni d'une recherche ni de la personne. Une page n'a jamais valeur de consigne.
- Quand il cherche : `demandee` (« sur internet »), `approfondie`, et `utile` (prix, version, actualité, fait précis) si le réglage `web` vaut « auto ». `A_MOI` écarte ce qui parle de la personne.
- Essais : `tests/recherche.py`, et les conversations « web·… » de l'épreuve, avec un faux Internet.

## Documents de GUSTAVE (GU7)
- `documents.py` : un texte simple (Markdown) devient un .docx, .xlsx, .pptx ou .pdf selon l'extension (`ecrire`) ; `lire` fait l'inverse ; `remplacer`, `ajouter`, `valeur` modifient sans toucher à la mise en page. python-docx, openpyxl, python-pptx, et Cairo/Pango pour le PDF.
- Excel : les totaux deviennent de vraies formules seulement si le compte était juste ; un texte qui commence par « = » reste un texte. Un classeur avec graphiques ou images est refusé en modification, openpyxl les perdrait.
- `feuille_de_service`, `devis`, `rushes` : modèles remplis avec le projet, l'agenda, Facturo et les fichiers. Ce qui manque est marqué « À compléter », jamais inventé.
- Côté phrases : `majordome.g_document`. Outils des grands modèles : `creer_document`, `modifier_document`, annulables par le journal.
- Essais : `tests/documents.py` et les conversations « doc·… » de l'épreuve.

## Bureau (24/12)
- `paysage.py` dessine (cairo, sans fenêtre), `fond_anime.py --vivant LAT LON` met en mouvement. Ciel et relief sont deux images refaites toutes les deux minutes dans un fil à part ; seuls nuages, oiseaux, pluie et neige sont redessinés. `menager()` ralentit puis arrête l'animation si elle prend plus d'un tiers d'un cœur.
- Réglage `fond_dynamique` = « vivant » (défaut par `studio_lot6`). Choisir une image remet `fond_dynamique` à vide : tout nouveau bouton qui change `fond` doit faire pareil.
- Menu Démarrer : `MenuDemarrer.studio`. Aperçu du thème : `ApercuBureau.suivre(widget, **réglages)`.

## Améliorations de l'existant (24/12)
- Fenêtres à leur place : dans labwc-XIII (`xiii-bureau.c`, `places`), fichier `~/.local/state/xiii/places`, relu à chaque ouverture (l'effacer suffit à tout oublier). La taille à l'ouverture sépare la fenêtre principale d'une appli de ses petites fenêtres. X11 et fenêtres filles exclues.
- Menus : `ui.popover_menu` accepte une liste comme troisième élément (sous-menu) ; `ui.grouper` range par début de libellé. `Fichiers._menu_fichiers` rend la liste entière, `menu_fichiers` la version courte.
- Écran sans contenu : `ui.etat_vide(icône, titre, aide, action)`, pas un simple texte gris.
- `theme.unifier` impose les polices du thème et 11 px au minimum à toutes les applis passées par `appli.preparer`. `theme.css_densite` : compact et aéré.
- Studio : `Donnees.ecrire` garde l'état d'avant (40 fois) ; `annuler()` le remet. Tâches liées : `apres` = identifiants.
- FACTURO : `fec()` n'écrit que ventes et encaissements, acomptes en 4191. Ce n'est pas la comptabilité entière.
- Démarrage : thème Plymouth `xiii` par défaut (il était en ASCII) ; il gère aussi le mot de passe d'un disque chiffré.

## Nouveautés de plateau (24/12)
- `journal.py` : `~/XIII/<projet>/03_Documents/Journal/AAAA-MM-JJ.json`. Le timecode est pris au premier caractère tapé. Lecteur : `n` note, `N` marqueur, `u` LUT, `b` niveaux par piste.
- `rushes.py --comparer` : une seule commande mpv (`--lavfi-complex`), calage par `edl://…,start=`. Sans timecode commun, départ au début et on le dit.
- `archivage.py` ne supprime rien : la corbeille est proposée après une copie sans erreur. `versions.py` ne remplace jamais l'original.
- labwc-XIII : lettre `v` dans `xiii-scene` + SIGUSR1 = fenêtre active en vignette, ou retour (`etat.vignette`).
- Session invité : `/usr/local/sbin/xiii-invite`. Le dossier `/home/invite` n'est effacé que si `/var/lib/xiii/invite` existe (compte créé par nous). LightDM lance `nettoyer` à chaque fin de session.
- Profil « plateau » : `plateau_coupe` retient ce qui était allumé, pour ne rallumer que cela.
- Pas essayé en vrai : réponse à un SMS par KDE Connect, disque de sauvegarde branché, ouverture de la session invité depuis l'écran de connexion.

## Logiciels GitHub validés le 02/12 (24/12)

- Treize sont dans `pack.py` ; Demucs est l'outil `separer.py` (moteur dans `~/.local/share/xiii/demucs`), WinApps est `winapps.py`, affiché dans la page Windows XIII (`vm.py`).
- `.github/workflows/pack.yml` contrôle le pack à chaque changement : sources encore en ligne, installation réelle des paquets hors Debian, Demucs, démarrage des trois conteneurs, menu de Kando sous labwc. Il ne publie rien.
- `conteneurs.py` : nouvelles clés `secret` (clé tirée au hasard), `place` (Go libres exigés), `dossiers` (dossiers personnels en lecture seule), `note` (avertissement affiché après l'installation). Tout reste limité à ce PC sauf `reseau`.
- Kando refuse les bureaux inconnus : on l'installe avec `XDG_CURRENT_DESKTOP=niri`, un mode qui n'emploie que des protocoles wlroots. Il se lance caché, d'où `xiii-outil kando`.
- `config.adapter_deb` corrige les noms « t64 » des paquets faits pour Ubuntu (NDI pour OBS). Le fond virtuel OBS est fixé à la version 1.3.7 : les suivantes visent une Debian plus récente.
- WinApps utilise le mode `manual` : le conteneur Windows appartient à l'administrateur, WinApps s'y connecte seulement. Jamais essayé avec un vrai Windows.

## Rangement et copie des rushes (25/12)

- Noms : le `Name=` du raccourci est la seule référence (nom simple, sans « XIII ») ; l'ancien nom va dans `Keywords`. Après un changement : `python3 -m xiii.ensemble --desktops <dossier>` puis `python3 -m xiii.espaces --desktops <dossier>`.
- Ensembles (`ensemble.py`) : outils voisins dans une fenêtre à onglets, par `hote.embarquer`. Les anciens raccourcis restent, cachés du menu. `apps.lancer` ouvre le bon onglet.
- `trouver.py` : actions en langage courant et outils cachés, pour le menu et Alt + Espace. Un nouvel outil y ajoute sa ligne.
- Paramètres : `pages_index.REUNIES` (pages affichées ensemble, l'ancienne clé marche toujours) et `AVANCES` (repliées).
- Vue simple : `metiers.py`. Elle ne masque que des applis XIII spécialisées, jamais un logiciel installé.
- `pret.controles(cfg)` : points de « Prêt à tourner ? ».
- Copie des rushes : un seul `backup.Moteur`, créé par la barre (`shell.dechargement`) ; ailleurs, `ecouter=False`. Destination = chemin + disque (`backup_destination_disque`) : passer par `poser_destination`. `cible(n)["present"]` avant d'écrire. Copies vérifiées retenues dans `rushes-copies.json`. La notification « Support branché » attend sa décision (`annoncer`).
- ASCII en couleurs : `ascii_vivant.py`, `SCENES` = (nom, titre, phrase, images, début de boucle).
- Essais : `tests/backup.py`, `tests/clarte.py`.

## Thème Glace (25/12)

- `glace.py` : palettes `CLAIR` et `NUIT`, et `css(p)`, posée après `css_studio`. La palette garde `studio=True` (même disposition) et ajoute `glace=True`, `accent_haut`, `accent_bas`, `accent_lien`. Un test sur la disposition lit `studio` ; un test sur l'encre noire doit exclure `glace`.
- Pas de flou en direct dans labwc : `mica.py` peint le fond d'écran flouté sous la barre et les panneaux. Il s'allume avec Glace, sauf si la transparence est coupée ou si le PC est ancien. `opacite_lisible` épaissit la teinte jusqu'à 4,5:1.
- Un panneau n'a pas d'ombre portée : sa fenêtre a sa taille exacte, l'ombre serait coupée aux coins.
- `config.modifier` retire le paysage vivant en passant à Glace et le rend ensuite (`avant_glace`).
- Fonds : `outils/fond-glace.py`. L'idée vient de Nava OS (dépôt public RealNava) ; aucun code, logo ni fond n'en est repris.
- Essai : `tests/glace.py`.

## Tableaux de bord des modes, suite (25/12)

- `Bord.suivre(zone, lire, dessiner, s)` : relit une donnée hors de l'écran tant que la carte est visible, et ne redessine que si elle change. À employer pour toute carte vivante.
- SCRIPTO → OS : le pont de `suite.py` envoie plans et prises (message « horaires », clé `scripte`), gardés par `horaires.py`. Lecture seule : écrire dans SCRIPTO pendant qu'il est ouvert serait écrasé.
- Caméras : `/api/etat` de Tally XIII. Si toutes les régies sont injoignables, les caméras sont dites coupées, jamais en direct.
- `rendus.py` : programmes connus qui ont un fichier de sortie ouvert en écriture (`/proc/<pid>/fdinfo`). Un nouveau logiciel s'ajoute dans `MOTEURS`.
- Jeux : `jeux.dernieres()`, `jeux.jaquette()` ; `xiii-console --jouer CONSOLE JEU` relance sans la fenêtre. `console.commande()` donne la commande d'un jeu.
- `Production.AU_CHOIX` : cartes proposées dans « Personnaliser » et absentes au départ (`ajoutees` dans la disposition).
- Une carte d'une colonne doit tenir dans 266 px, sinon le tableau dépasse d'un écran de 1440.
- Essai : `tests/bords.py`.

## Diffusion avec le son, contrôle parental complet (25/12)

- Diffusion : l'image reste en MJPEG ; le son part à part (`son.pcm`, par `parec`), lu par la page après un clic, avec 0,1 à 0,6 s d'avance au plus. `tv.ts` = H.264 et AAC pour un téléviseur, un `wf-recorder` par lecteur, 8 au plus.
- `dlna.py` : recherche depuis le port 8791/udp, ajouté à l'exception « diffusion » du pare-feu. `xiii-parefeu init` rouvre une exception qui a gagné un port.
- Applis bloquées : `parental.cible(id)` donne le fichier à fermer, `bloquer()` pose une ACL par personne et la repose toutes les dix minutes. `COMMUNS` protège les programmes dont d'autres dépendent.
- Demandes : dossier `/var/lib/xiii/parental/demandes` (1777). Le compte est celui du propriétaire du fichier. `--accorder` reçoit aussi la source lue à l'écran : si elle a changé, rien n'est installé.
- `parental.soumis()` est à vérifier dans tout nouvel installateur. Flatpak en ligne de commande est interdit par `malcontent`, ajouté aux paquets avec `acl`.
- Un compte enfant réglé avant garde son fonctionnement (`accord` à faux).
- Limites : un programme téléchargé à la main n'est pas couvert ; un achat dans une boutique ne s'intercepte pas, on bloque la boutique.
- Essai : `tests/partage.py`, à lancer en administrateur pour le blocage réel.

## Fenêtres homogènes, fichiers découpés (25/12)

- Règle : un seul bouton `pilule` visible à la fois. Une action répétée à chaque ligne, ou secondaire, est en `fantome`. Un choix en cours porte une coche, pas un bouton plein. Des onglets en haut d'une fenêtre : `onglet-haut` et `actif`, dans une boîte `barre-ensemble`.
- `tests/fenetres.py` ouvre 67 applis et tous leurs onglets et vérifie cette règle et le titre. Une appli plein écran de régie se déclare dans `SANS_TITRE`.
- `hote.py` : un dialogue ouvert par un outil embarqué (`transient_for=self.win`, `FileDialog.open(self.win…)`) est rattaché à la fenêtre qui l'accueille. Avant, GTK le refusait et rien ne s'ouvrait.
- `appli.preparer` pose le fond du thème ; `theme.unifier` écrit les couleurs `@accent_bg_color`… en clair, pour les fenêtres sur fond noir.
- `theme.py` est découpé : `palettes.py` (thèmes, couleurs), `styles.py` (feuilles de style), `theme.py` (icônes, fonds, application au système). `theme.` donne toujours accès à tout. Feuilles identiques à l'octet près avant et après, pour tous les thèmes.
- `fichiers.py` est découpé : `fichiers_commun.py`, `fichiers_vues.py`, `fichiers_actions.py`.
- Erreurs passées sous silence : `rapport.py` les note déjà. Aucune sur les 67 applis et les 92 pages.
- Restent gros : `majordome.py` et `pages_suite.py`, communs avec la conversation GUSTAVE.

## Notes de Matthieu du 1er janvier (01/01)

- **Ce qui vient d'où** : Paperbat = TargetZero1/paperbat (hook 1210, version et somme fixées). « USB-display » = l'idée des projets `adb reverse`, refaite dans `tablette.py` et `diffusion.py`. « Extension plugged » = TriptoAfsin/plugged, réécrit dans `branchements.py`. FounderOS = Bennettxai/FounderOS, dont `activite.py` reprend la vue d'ensemble. Ces deux derniers noms sont une lecture de sa note : à lui de confirmer.
- **Mon activité** (`activite.py`, page `activite` de Studio et du mode Production) : lue à chaque ouverture, jamais au démarrage de la session. `etat_vide(icône, titre, aide, (texte, icône, rappel))` : le 4e élément est un triplet, pas un bouton. `tests/clarte.py` le vérifie.
- **Calendrier** : un rendez-vous local peut porter `repete` (clé de `agenda.REPETE`), `jusqu` (date ISO) et `sauf` (dates retirées). `agenda.dates()` les déplie. GUSTAVE peut s'en servir (GU10b).
- **Prise en main à distance** : `main_distance.py` n'écoute que sur l'adresse Tailscale. Ne pas confondre avec `distance.py`, de GUSTAVE.
- **XIII pour Windows** (`windows/`) : le même code que l'OS, avec `compat.py` qui répond à la place de Linux. `assembler.py` prépare, `xiii.iss` installe, `.github/workflows/windows.yml` installe, lance, met à jour et retire sur un vrai Windows, puis pose les captures sur la branche `essai-windows`. Polices : Inter en fichiers séparés, car la version variable change de nom sous Windows. Non signé.
- **Relief** : `relief.py`, thèmes `relief`, `reliefnuit`, `reliefauto`. Studio reste par défaut.

## Suites des outils (25/12)

- Mélangeurs : `melangeur.py`, numéro `--id` 1 à 8 ; `lire_etat(n)`, `commande(txt, n)`, `en_marche()`. Sans numéro, c'est le premier. `outils_gustave.o_melangeur` lit encore le premier seulement : avec plusieurs mélangeurs, passer `--id` et lire le même numéro.
- MELANGO : `PontMELANGO` emploie les voies de la télécommande (API HTTP et salle `melango-remote` du module NDI XIII).
- Renommage : `renommage.metadonnees` (ffprobe), `suivre_rapports` met à jour MHL, texte et fichier BACKUPO. Le renommage simple de Fichiers (F2) ne touche pas aux rapports.
- Atelier : la logique est dans `projet_code.py`. L'envoi sans fil appelle `espota.py` sur le port fixe 8021, ouvert par `xiii-parefeu`.
- Réseau : `demarrer_autonome` (méthode « shared » de NetworkManager), `ajouter_vlan`, `kit_headscale` dans `reseau.py` ; `veille_reseau.py` tourne dans la barre toutes les 20 s si la liste existe.
- Horaires : `suite.py` envoie CALL SHEETO et CONDUCO à `horaires.py`, que l'agenda lit.
- `.github/workflows/suites.yml` essaie pour de vrai DHCP derrière ufw, VLAN, Headscale et la compilation Arduino.

## Fenêtre rapide et grandes IA hors des Paramètres (GS8, GC3, GC4, 25/12)
- `regard.py` : photo prise au raccourci, gardée en mémoire dix minutes ; `lire()` seulement si `vise(question)` ou si le bouton « Regarder » est enfoncé. `FilRapide` répond avec un `Dialogue` sans aucun outil : une page piégée ne peut rien faire faire. Le texte lu n'est jamais enregistré dans la conversation.
- `rapide.py` (`xiii-rapide`, `C-A-g` dans `rc.xml`) : couche layer-shell et la page `/rapide` de `page_locale.py`. Sous Windows, `ecran_windows.py` (Suite XIII, `gustave/poste/compat/windows`) fait le raccourci, la photo et la lecture. `wlrctl` donne le nom de la fenêtre.
- `/api/rapide` et `/api/grandes` n'existent que dans `page_locale.Porte` : ne jamais les ajouter à `distance.Porte`, un téléphone ne doit ni lire l'écran ni toucher aux comptes.
- `renfort.Connexion` : connexion officielle par tuyaux, sans terminal (vérifié avec Claude Code 2.1.358 et Antigravity 1.6.4). Les Paramètres d'OS XIII gardent `connecter()`, avec `foot`. La même logique est recopiée pour Gustav0 dans `babymort/gustavo`, `appli/grandes.py`.
- ChatGPT (GC2) : `codex exec`, vérifié avec Codex 0.180.0. Ses fonctions sont retirées une à une (`renfort.SANS`) : si une version en renomme une, il refuse de partir, et c'est voulu, car son bac à sable « read-only » laisse lire tout le disque. `renfort.INTERDIT` coupe l'échange s'il agit quand même.
- Perplexity (GC8) : `renfort.ouvrir_page()`. Ne pas brancher les programmes qui reprennent les biscuits du navigateur : ses conditions interdisent l'accès automatisé, et le compte risque la fermeture. Le programme officiel (`perplexity computer exec --json`) demande Pro et consomme des crédits.
- Vision : `--mmproj` empêche d'enregistrer les consignes lues (`/slots … save` répond 501), donc pas d'image dans le modèle local tant que ça dure.
- Essais : `tests/regard.py` (sans modèle), `tests/regard_modele.py` (vrai modèle, 7 sur 7 en mini et en leger le 25/12). Pas encore passé par ZZ.

## Projets, mise en page, autres IA et PDF (PJ1 à PJ7, PR1, GC9, GU2, OP14, 26/12)

- `projet_ia.py` mène un projet : questions, feuille de route, saisons, étapes partagées, audits. Son état vit à côté de la conversation (`creer`, `lire`, `garder`, `oublier`). `cerveau.py` l'appelle après l'effort, avant la causette.
- `equipe_projet.py` tient les dix-huit métiers. `qui(metier)` donne l'IA et le modèle, `avis` dit ce qui est conseillé. Un compte à sa limite laisse la place au suivant, jusqu'au modèle local.
- Un fichier remplacé par un projet est d'abord copié dans `.gustave/avant`. Rien n'est écrit hors du dossier du projet.
- `emulateur.py` ouvre le projet dans un navigateur aux tailles d'un PC, d'une tablette ou d'un téléphone. L'émulateur de système (PJ8) n'existe pas encore.
- `mise_en_page.py` et `methode/24-mise-en-page.md` : les règles vont à tous les modèles, le petit reçoit la version courte. La page met en forme sans jamais lire de HTML.
- `renfort.py` : Grok et Copilot se connectent par un code (`APPAREIL`). `install.sh` de Google refuse toute option. Le compte Grok se lit avec `grok models` : `whoami` manque dans certaines versions et ouvre alors l'écran complet.
- `lire_pdf.py` : texte d'abord, puis photo des pages et lecture par l'outil présent (tesseract, Windows ou modèle qui voit). `inventaire` compte les projecteurs d'un plan de feux.
- `page.js` n'affiche que la fin d'une longue conversation, le reste vient en remontant (`derouler`, `lot`, `enDeux`).
- Essais : `mise_en_page`, `projets_ia`, `lire_pdf`, `fil`, `grandes_ia` (ce dernier avec `.github/workflows/grandes-ia.yml`, sans compte).

## Pont de GUSTAVE vers la Suite XIII (24/12)
- `pont.py`, ouvert par `gustave.servir()` sur 127.0.0.1:8014 : la Suite, dans le navigateur de ce PC, pose une question à GUSTAVE. La parole seulement : ni outil, ni fichier, ni action. Ne jamais y brancher `registre.executer()` sans un accord affiché sur le PC.
- Trois conditions : adresse dans `SITES` (exacte, jamais les aperçus `deploy-preview-…`), code à six chiffres affiché par le PC, jeton lié à l'adresse. Associations dans `~/.local/share/xiii/gustave/sites.json` (empreintes seules), à retirer dans Paramètres › GUSTAVE.
- `question()` ne laisse passer que les champs connus. Essais : `tests/pont.py`, à compléter avant tout changement.
- Ce module et le cerveau de GUSTAVE sont recopiés dans `babymort/suite-xiii` (dossier `gustave/`) pour Windows et macOS par `gustave/outils/assembler.py` : ici est la seule source. Les modules du cerveau ne doivent donc pas importer GTK au chargement.

## Sécurité (24/12, Z1) : règles à garder
- Lanceur Python : toujours `python3 -P -c` (sinon un `json.py` du dossier courant est exécuté). `tests/audit.py` refuse un lanceur sans `-P`.
- Rien n'est écrit en administrateur dans un dossier personnel : `maj.en_tant_que(compte, f)`.
- Moteur local de GUSTAVE : clé dans `~/.local/share/xiii/gustave/cle-api`, en-têtes par `gustave.entetes()`.
- `cerveau.a_confirmer()` : adresse web jamais écrite par la personne, fichier caché ou hors du dossier personnel = accord redemandé, même après « Ne plus demander ». `outils_gustave.SECRET` : fichiers jamais lus ; y ajouter tout nouveau fichier de jetons.
- Service ouvert sur le réseau : un code ou une clé dans l'adresse, une taille maximale, et son exception dans `xiii-parefeu` (sinon il est bloqué).
- Écrire un JSON : `config.ecrire_json()`. Télécharger : `config.telecharger()` (jamais `urlretrieve`).
- Deux réglages différents ne partagent jamais une clé de `config.DEFAUTS` : l'audit le vérifie.
- Mise à jour : l'administrateur demande lui-même le dernier commit de la branche (`maj.tete()`), il ne croit pas le numéro reçu : GitHub sert à la même adresse les commits des copies du dépôt.
- Outil lancé par pkexec : un fichier donné par le compte est ouvert puis contrôlé (`fstat`, `PKEXEC_UID`) avant d'être copié ; dans un dossier ouvert à tous, `O_NOFOLLOW` et `O_EXCL`. Réglage polkit qui installe un paquet fourni par le compte : `auth_admin`, jamais `_keep`.
- Conteneurs (Podman) : ils passent devant ufw. Port publié sur `127.0.0.1`, sauf `"reseau": True` (Immich).
- Règle réseau par compte : l'écrire en IPv4 et en IPv6 (`parental.filtrage`).
- Programme écrit dans une chaîne (`python3 -c`) : le compiler dans `tests/audit.py`, rien d'autre ne le relit.
- Accepté tel quel : mises à jour fiées au dépôt GitHub (HTTPS, sans signature) ; code d'Assistance à 8 chiffres, valable tant que la fenêtre est ouverte ; `/api/forcer` du tally sans clé (protocole ouvert pour boîtiers).

## GUSTAVE : ce qui est repris de T3 Code, et le téléphone (26-27/12)
| Sujet | Modules | À savoir |
|---|---|---|
| IA gardées ouvertes (T1) | `renfort.Garde`, `avec_claude.converser` | Claude Code en `--input-format stream-json`. La porte des outils (`Pret`) reste ouverte mais refuse tout entre deux questions (`tour`). Une clé (modèle, consignes, outils, dossier) dit si le programme peut resservir. |
| Changements, retour (T2, T3) | `changements.py`, `changements.js` | L'état du dossier est noté avant chaque question, l'avant et l'après de ce qui change sont gardés 45 jours. Dans un dépôt : seulement ce qui diffère de Git. Rien au-dessus de 2 Mo par fichier, ni les fichiers de clés. |
| Mes limites (T4) | `compteurs.py` | Claude : `control_request` / `get_usage`. ChatGPT : `codex app-server`, `account/rateLimits/read`. Aucun jeton n'est lu. |
| Page du projet (T5) | `apercu.py`, `pointer.js` | Servie sous `xxxx.localhost`, une adresse tirée au sort : ses scripts n'ont pas accès à GUSTAVE. |
| Ctrl + K, éveil, reprise (T6 à T8) | `palette.js`, `veillee.py`, `reprise.py` | Une fiche `en-cours/<fil>.json` vit le temps d'une réponse. |
| Copies, duel (T9, T10) | `copies.py`, `copies.js` | `git worktree` dans un dépôt, copie simple ailleurs. `jeter` n'efface que sous Documents/GUSTAVE/Copies. |
| Déroulés, GitHub, clé (T11, T12, T14) | `deroules.py`, `fusion.py`, `secrets_projet.py` | L'outil `projet_cle` ne rend jamais la clé. |
| Agents ACP (T13) | `acp.py`, `renfort.ACP` | Un nouvel agent : une ligne dans `IA`, une dans `ACP`, son adresse dans `POSES`, ses phrases dans `equipe.py`. |
| Terminal (T15) | `terminal.py`, `terminal.html` | Pseudo-terminal sous Linux, ConPTY sous Windows. xterm.js vit dans sa page : il a besoin de styles que la nôtre interdit. |
| Téléphone (T16) | `tunnel.py`, `loin.js`, `telephone/` | Relais Supabase « gustave » en temps réel, chiffré de bout en bout (`sceau.py`). `tunnel.RUBRIQUES` et `MODULES` disent ce qu'un téléphone peut toucher. L'APK se construit sans Gradle (`gustave/outils/apk.py` de la Suite XIII), et sa clé se déduit de `GUSTAVE_CLE` : `certificat.pem` ne doit jamais changer. |

Un module appelé seulement par la page (`/api/plus/…`) doit figurer dans `RACINES` de l'assembleur, sinon l'application ne l'a pas.
Reste à faire : la table de `telephone/boite.sql` n'est pas créée (accord de Matthieu attendu) ; le site Netlify `gustave-xiii` est vide.

## GUSTAVE : les retours du 1er janvier (0.65 à 0.99)
Liste complète dans la feuille de route, R1 à R36. Ce que GUSTAVE a pris aux autres projets, et pourquoi : `docs/comparatif-projets.html`.

| Sujet | Modules | À savoir |
|---|---|---|
| Pièces jointes, fichiers rendus | `pieces.py`, `livraison.py`, `echange.js` | `pieces.lire` rend du texte et des images JPEG, prêts pour n'importe quelle IA. |
| Modèles | `parcourir.py`, `catalogue.js`, `modeles/catalogue.json` | Recherche sur Hugging Face, file de téléchargement, relais automatique vers un modèle non censuré. `conduite.py` passe toujours avant. |
| Nouveaux modèles | `parcourir.sorties` | Chaque semaine : sortis depuis 45 jours chez sept préparateurs connus, 2 000 téléchargements au moins, et qui tiennent ici. Proposés, jamais installés d'office. |
| Effacer | `sur()` dans `plus.js`, `sur=` dans `reglages.py` | Tout geste qui retire ou efface pose une question. `tests/reglages.py` relit le code et échoue si l'un d'eux l'oublie. |
| Il apprend | `lecons.py` | Sur une preuve prise dans l'échange, jamais sur une affirmation ni une panne passagère. |
| Voix | `lecture.py`, `orthographe.py`, `oral.js`, `oreille.py` | L'écoute de fond prend la suite de la page : ne pas rouvrir le trou entre deux phrases. |
| À voix haute | `parle.py`, `conduite.PARLE_PETIT`, `oral.js` | `parle.dire` transforme ce qu'un modèle écrit en ce qui se dit ; ce qui est déjà lu ne doit jamais changer (`tests/parle.py` le vérifie lettre par lettre). Il ne touche pas aux réponses toutes faites (`dicte`). Ne jamais citer de mots dans la consigne d'un petit modèle : il les recopie (« Et le deuxième ? »). Relire de vraies conversations : workflow « GUSTAVE à voix haute ». |
| Première question | `prechauffe.py` | 4 s après la fenêtre, 20 s après la fenêtre rapide (plus tôt, elle ne s'affichait plus sur un PC lent). Charge en arrière-plan ce que le cerveau importe en route. Mesuré sur le Windows des essais : 9 s avant le premier mot au premier message, 0,1 à 0,4 s ensuite. `tests/oral.py` affiche cette durée. |
| Connecteurs MCP | `connecteurs.py` | Client MCP sans dépendance (HTTP et programme local), connexion OAuth avec PKCE et enregistrement automatique. « lit » n'est cru que pour le catalogue. `tests/connecteurs.py --reel` interroge les vrais services ; le workflow « Connecteurs » le joue à chaque changement. |
| Cartes dans la réponse | `cartes.py`, `cartes.js` | Le modèle écrit un bloc ```quiz, ```fiches ou ```graphique ; mal écrit, il reste du texte. La forme n'est donnée au modèle que si la demande en veut une. |
| Dossiers, fusion | `fils.classer`, `fils.fusionner` | `rangement.json` : {conversation: dossier}. Une fusion n'efface rien, elle archive. Essai : `tests/rangement.py`, avec le côte à côte et le curseur (`images.avant_de`). |
| Style d'écriture, reprise de mémoire, diapos | `mon_style.py`, `importer.py`, `diapos.py` | Rien n'est gardé des messages lus ; rien n'entre en mémoire sans être coché. Essai : `tests/a_ma_facon.py`. |
| Vitesse à chaque version | `tests/vitesse.py`, `vitesse.json` | Si l'essai refuse une hausse voulue : `--noter`, et le dire dans le message d'envoi. |
| Barre de progression | `progres.py`, `progres.js` | Les deux formes marchent. `progres.FORME` vaut « collee », choix de Matthieu ; « posee » reste en réserve, « » la cache. |
| Agenda hors d'OS XIII | `agenda_donnees.py` | Les données de l'agenda sans GTK. Un nouveau calcul va là, la fenêtre reste dans `agenda.py`. Les rappels sortent par `avis.py`, chaque minute. |
| Vidéos du web | `video_web.py` | yt-dlp, ffmpeg et Deno, pris au premier usage, empreinte vérifiée. Ni compte, ni cookie, ni contournement de protection : ne pas en ajouter. Essai réel : `tests/video_web.py --reel`, sur un petit site local, car YouTube refuse les machines de GitHub. |
| Boutique d'outils | `magasin.py`, `competences/outils.json` | La liste est vérifiée par `gustave/outils/outils_choisis.py` (Suite XIII, workflow « Liste des outils »), qui la rend dans son journal. Pour ajouter un outil : là-bas, puis recopier le JSON. Lue aussi par `store_github.py`. |
| Souris | `souris.py`, `mains.py` | Seulement si l'accès d'assistance ne donne rien. Un accord par programme et par conversation ; clic refusé si une autre fenêtre est devant ou si la souris bouge. |
| Modèle en plusieurs morceaux | `adaptateur` dans `catalogue.json` | Un réglage LoRA livré à part (Ajax), chargé par `vitesse.options`. |
| Petites idées | `verifier.py`, `point_matin.py`, `hors_ligne.py`, `appels.py`, `equipe.pretes`, `fils.archiver`, `moniteur.juger` | Un seul essai : `tests/petites_idees.py`. |
| Ta propre voix | `parole.apprendre`, `maVoix` dans `plus.js` | Pocket TTS par sherpa-onnx 1.13.8, paquet fixé par son empreinte. La voix est dans `ma-voix.wav`, à côté de la mémoire. Ne jamais ajouter de dépôt de fichier : la phrase lue au micro tient lieu d'accord. |
| Installer Strata | `strata_ici.py` | Deux accords : le programme, puis le modèle avec sa taille. Arrêter coupe aussi ce que le programme a lancé. |
| Connexions, navigateur | `connexions.py`, `navigateur.py` | La personne entre ses identifiants dans une fenêtre où GUSTAVE n'est pas branché. Champs de mot de passe, de code et de carte, contrôles « pas un robot » : fermés. Publier, envoyer, supprimer : accord. Dans un essai, Edge a besoin du vrai dossier personnel (`GUSTAVE_ESSAI_NAVIGATEUR`). |
| Code sans GitHub | `chantier.ombrer()` | Un dossier de code choisi comme dossier de travail devient un chantier : l'historique Git est tenu dans `G.DOSSIER/ombres`, jamais dans le dossier de la personne. Un accord la première fois. `Chantier.ombre` : pas d'envoi, pas de mise de côté. `de_code()` laisse l'agenda et les mails aux outils habituels. Un essai accordé se relance sans redemander pendant la même demande (`essais_ok`). Les essais tournent sans cache Python : deux corrections dans la même seconde donnaient l'ancien résultat. |
| Sous-agents | `sous_agents.py` | Outil `sous_agents` du chef : 4 parts au plus, un modèle par agent en même temps, un seul auteur par fichier, la vérification après le code. `relire()` : un second agent relit en réflexion forte ou maximum. |
| Code, petit modèle | `code_simple.py` | Le programme choisit le fichier et la fonction, le modèle ne réécrit que ce passage. Un changement qui ne se lit pas ou ne passe pas son essai est retiré. Vrais modèles : workflow « Code par de vrais modèles ». |
| Espaces de travail | `espaces_travail.py`, `espaces.js` | `entrer(d)` au début de `demander` : la mémoire (`souvenirs.fichier`) et la consigne (`methode.dite(d)`) sont celles de l'espace, par fil d'exécution. Passer `d` à `dite` dès qu'un autre fil répond. Une adresse de liste sans valeur (`espace=`) est ignorée par `parse_qsl` : « - » veut dire Général. |
| Passage surligné | `passage.py` | Le modèle ne rend que le passage, le programme le repose. Une page créée le dit par `postMessage`, depuis son cadre isolé. |
| Écrire ailleurs | `ecrire_partout.py`, `ecran_windows.coller` (Suite XIII) | Seulement sur appui de la personne. Jamais Entrée. Essai réel : workflow « Programmes sous Windows ». |
| Réunion | `reunion.py`, `reunion.js` | Le son n'est jamais gardé. Un nom ou une date ne sont repris que s'ils sont dits là où l'on parle de la tâche. Aucune IA extérieure. |
| Autres PC | `pilotage.py` | Chaque geste de loin est dans une liste, à l'arrivée. Mémoire, comptes, droits et clés n'y seront jamais. |
| Programmes ouverts | `mains.py` | Windows seulement, par UI Automation : une aide PowerShell lit une demande par ligne. Accord gardé sur la conversation (`mains_ok`). La table des programmes classiques se pose après une première lecture, sinon Windows ne montre que des cadres ; les variables PowerShell ne distinguent pas les majuscules. Essai rapide : workflow « Programmes sous Windows » (une minute). Ne jamais ouvrir `INTERDITS` à une fenêtre où l'on accorde des droits. Une fenêtre qui pourrait en être une, mais qui ne se reconnaît pas, reste fermée. |
| Boutique | `boutique.py`, `boutique.json.gz` | Nom, licence, adresse, aucun contenu. |
| Projets | `projet_ia.py` | Photos de chaque étape visible. Réponses sèches demandées à chaque IA, pour les jetons. |
| Mac, Linux, ARM | `gustave.systeme()`, `installer/modele.sh` (Suite XIII) | Python autonome, archives vérifiées par leur empreinte. `tests/systemes.py --vrai` télécharge et démarre le vrai moteur. |
| Moteur rapide | `moteur_ici.py` | Reconnaît Strata, Ollama, LM Studio, Jan et Magnitude sur ce PC. Seul Strata s'installe d'ici, par `strata_ici.py`. |
| Mises à jour | `miseajour.signes()` (Suite XIII) | Tant qu'une version passe ses essais, l'installateur prend la dernière version signée. Ne rien envoyer dans `gustave/` pendant les essais d'une version qu'on veut livrer : la signature ne se pose que si la liste n'a pas changé entre-temps. |
| Décharger une carte | `carte_sd.py`, `deroules.py` | La copie passe par un fichier `.gustave`, relu puis renommé. `vider` n'efface que les fichiers copiés partout et inchangés, après accord ; jamais de formatage. Une carte déjà là au démarrage ne lance rien. |
| Déroulé en le disant | `deroule_dit.py` | Sans modèle. Une phrase sans « puis » reste une tâche programmée. |
| Envoyer plus tard | `plus_tard.py`, `plustard.js` | Départ à l'heure ou quand `renfort.repos` tombe. Plus de douze heures de retard : la demande est gardée, pas envoyée. |
| Sauvegarde | `coffre_gustave.py` | À ne pas confondre avec `sauvegarde.py`, la sauvegarde de l'OS. Liste fermée de fichiers : une nouveauté à sauvegarder s'y ajoute. Comptes, clés et appareils n'y vont jamais. Les déroulés reviennent éteints. |
| Bilan du mois | `bilan_mois.py` | Les minutes par geste sont une estimation, et la réponse le dit. |
| Suivre le fil | `suivi.py` | Appelé par `cerveau.suivre` (modèle avec outils) et `majordome.discuter` (petit modèle). `faute` refuse une réponse creuse ou déjà proposée, une seule fois. Les exemples de `majordome.EXEMPLES` ne partent qu'à la première phrase : ensuite, ils débordaient. |
| Carnet de faits | `faits.py` | Un sujet par ligne, moins de 900 caractères, relu à la main, sans prix ni version. Ne pas y copier les sujets d'un examen avant de l'avoir passé. |
| Ville retenue | `monde._ici`, `recherche.situer` | La mémoire passe avant la ville gardée pour la météo dès qu'elle change. `souvenirs.depuis` donne au modèle ce qui a été retenu depuis le début de la conversation. |
| IA d'une conversation | `moteurs.ecarter`, `moteurs.locaux`, `dessinerIas` (plus.js) | Seuls les modèles décochés sont gardés (`Dialogue.ias_hors`, clé `sans` du fichier) : un modèle installé plus tard est coché. `ecarter` vaut pour le fil d'exécution en cours. `Dialogue.sans` est autre chose. |
| Ébauche d'un projet | `ebauche.py` | L'IA décrit en JSON, le dessin est fait ici : couleurs relues, textes échappés. Sans réponse d'une IA, le nom et le but du projet suffisent. |
| Réponse ratée | `pouce.py`, `pouce.js` | `classe.json`, sur ce PC. `cacher` retire prénom, ville, mails, numéros et nom de session avant la copie. Les phrases de `PAS_BON` doivent rester comprises par `suivi.ECHEC`. |
| Calibration | `calibrage.py`, page `calibrage` de `tuto.js` | Enchaîne `puissance.mesurer`, `vitesse.regler` et le choix des modèles. Photo des réglages au départ, remise si c'est pire, faux ou arrêté. Un modèle choisi à la main n'est pas remplacé, sauf s'il est coché. |
| Tutoriel | `tuto.py`, `tuto.js` | Le service met `tuto=a_voir` une seule fois. Une étape n'est cochée que si GUSTAVE constate qu'elle est faite. Les essais de page n'ouvrent pas le tuto : ils ne lancent pas le service. |

Piège trouvé le 1er janvier : `versions_sans_api` lit le flux public des versions quand GitHub limite les demandes. Les notes d'une version peuvent contenir des liens ; seul le numéro compte.
Décidé avec Matthieu : avant ZZ, toute l'interface passe par Unslop puis UI/UX Pro Max (UX1, UX2).
Accords donnés le 1er janvier : la table de `telephone/boite.sql` est créée dans le projet Supabase « gustave » (les deux alertes de sécurité sur ses fonctions sont voulues : elles demandent un nom de case secret) ; `strata_ici.py` installe Strata, en deux accords.
Pas essayé : Strata, Ollama et LM Studio en vrai, de vrais comptes sur les sites, un vrai Home Assistant, le réveil d'un vrai PC, un vrai téléphone, ZZ.
