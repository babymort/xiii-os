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
- Dernier ZZ : commit 6903600, 375 OK, 0 échec.
- Fait récemment : galerie de styles (Paramètres › Personnalisation), une seule barre dans les modes, Alt + Tab « par appli » et « éventail » corrigés.

## À faire (validé par Matthieu le 02/12)
1. **Épingler des sites web dans la barre des tâches** : favicon, fenêtre à part (mode application), badge de notifications.
2. **Retirer les doublons de la galerie de styles** :
   Alt + Tab = vignettes, liste, par appli ; Alt + Espace = centrée (sections en option), Spotlight, commandes ;
   barres = classique, pilule, latérale + option timecode pour toutes ; modes = origine, étapes, palette, moniteur ;
   fusionner les thèmes et écrans de connexion en double (Graphite/Sombre, Fluent/Façon Windows 11, Encre/Régie nuit, carte/Minimal, glisser/Windows 11).
   Migrer les réglages déjà enregistrés vers les styles gardés.
3. **30 réglages de personnalisation**, tous dans Paramètres › Personnalisation :
   épinglage par glisser-déposer ; barre différente par écran ; masquage seulement si une fenêtre touche la barre ;
   zone de droite au choix et ordonnée ; horloge (format, secondes, 2e fuseau) ; taille des icônes de barre 24–48 px ;
   icônes du bureau (grille, taille, tri, vide) ; widgets sur le bureau ; arrondi des fenêtres 0/4/8/12 ; ombres ;
   boutons de fenêtre gauche/droite ; bordure de la fenêtre active ; grille d'ancrage perso ; transparence des inactives ;
   accent par mode ; thème à heure fixe ; 3 niveaux de contraste ; police monospace ; espacement des menus ;
   lumière nocturne programmée ; menu Démarrer (épinglés / récents / recommandés) ; lignes et colonnes du menu ;
   ordre des réglages rapides ; position des notifications ; durée des notifications ; fond et photo par compte ;
   message sur l'écran verrouillé ; diaporama de verrouillage ; profils de personnalisation ; export / import.

## Restent ouverts (hors de portée ici)
Shell à 300 Mo, traductions, licence et EULA NDI (décision de Matthieu), flou réel, menu global GTK 4, HDR, Miracast,
tablette, appels HFP, BRAW/R3D, étiquettes dans DOSSIER (côté Suite), essais sur vrai matériel.
