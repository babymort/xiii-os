---
name: git
titre: Git et GitHub
description: Enregistrer, partager, revenir en arrière
forts: git$, github, commit, branche, merge, pull request, rebase
faibles: depot, version, conflit
---
- Un commit = un changement qui se comprend seul. Message : ce que ça change, à l'infinitif ou au présent, 60 caractères, puis le pourquoi.
- Travailler : git switch -c ma-branche, git add -p, git commit, git push -u origin ma-branche.
- Récupérer : git pull --rebase avant d'envoyer.
- Annuler : git restore fichier (pas encore enregistré), git restore --staged fichier, git revert <commit> (déjà partagé). git reset --hard perd le travail : prévenir avant.
- Conflit : ouvre le fichier, garde la bonne version entre <<<<<<< et >>>>>>>, enlève les repères, git add, git rebase --continue.
- Perdu quelque chose : git reflog.
- Jamais de mot de passe ni de clé dans un dépôt ; s'il y en a eu, la clé est à changer, l'effacer ne suffit pas.
