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
6. Ne rien annoncer comme fait avant un ZZ à 0 échec.
7. Mettre à jour `docs/feuille-de-route.html` (une ligne par point : `["nom","✅ Fait (beta, JJ/MM) : …","Catégorie","P1","M"]`), puis `python3 docs/verif-feuille.py docs/feuille-de-route.html`.

## Pièges connus
- `config.DEFAUTS` : toute nouvelle clé de réglage doit y être, sinon elle est effacée.
- Un nouveau paquet Debian n'arrive pas sur les PC déjà installés : prévoir une installation à la première utilisation (voir `xiii-clavier-reglage`).
- ZZ ne voit pas Alt maintenu : Alt + Tab n'est pas capturable à l'image.
- Fenêtres modales : ne jamais les rattacher au bureau layer-shell (`studio.parent_normal()`).
- Résultats MCP : toujours des dictionnaires, jamais des listes.
- CSS GTK : pas de `80%, 100%` dans les keyframes ; pas de `transform: scale` sur du texte (flou).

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

## GUSTAVE (19-23/12)
- `cerveau.py` : consignes, outils, échanges avec le modèle (au fil de l'eau), garde-fous, classe `Dialogue`. Aucune interface : une interface fournit un « écran »
  (`flux`, `reponse`, `outil`, `autoriser`, `resultat`, `etat`). `agent.Chat` en est un ; `atelier.ChatAtelier` y met les outils de l'atelier. À reprendre tel quel pour GUSTAVE à distance (GD).
- `gustave.py` : moteur llama.cpp. `servir()` suit le réglage toutes les 2 s : télécharge pendant que l'ancien modèle répond, bascule, revient en arrière si le nouveau ne démarre pas.
- `images.py` : KoboldCpp, lancé seulement le temps d'une image.
- Consignes fixes (`systeme()`) : ne jamais y mettre une date ou une donnée qui change, le modèle devrait tout relire à chaque question.
- Consignes lues une seule fois par PC et par modèle : `gustave.chauffer()` les fait lire puis enregistre l'état du moteur (`~/.local/share/xiii/gustave/lus/`), `reprendre()` le remet à chaque nouvelle conversation.
- Outil « chaque » : l'accord est redemandé même après « Ne plus demander » (commandes, corbeille, envoi à la carte).

## Essais (tests/)
- `gustave.py` (sans modèle, tourne partout avec un faux moteur), `atelier.py`, `alttab.py`, `audit.py` (un essai par défaut corrigé), `banc_gustave.py` (vrai modèle, processeur de T420 imité).
- `noms.py` : noms employés mais jamais définis (cachés par `from .ui import *`) et messages d'erreur perdus. À lancer après chaque modification, il prend 2 secondes.
- `XIII_LISIBLE=1` : chaque fenêtre signale ses textes confondus avec leur fond (`lisible.py`). ZZ échoue s'il en reste.
- Le bureau (`shell.py`) ne relit jamais `gtk.css` : ses couleurs GTK de base viennent de `theme.css_couleurs()` et de `ui.couleurs()` (clair ou nuit). Dans ZZ, la fonction `lisible` lui fait contrôler l'écran affiché.
- Fenêtre sur fond noir : `preparer(css, noir=True)` ou `theme.nuit(cfg)`, sinon le texte est noir sur noir en thème clair.
- GTK se lance aussi hors de l'OS (Ubuntu : python3-gi, gir1.2-gtk-4.0, xvfb) : bien plus rapide que d'attendre ZZ.
