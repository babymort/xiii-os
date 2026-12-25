---
name: tests
titre: Tester un programme
description: Tests d'abord, preuves avant d'affirmer
forts: tests? unitaires?, tdd$, pytest, ecrire (?:un|des|les) tests?, couverture de tests?
faibles: tester, verifier, essai
---
- Écris d'abord l'essai qui échoue, regarde-le échouer pour la bonne raison, puis le minimum de code pour qu'il passe, puis nettoie.
- Un essai vérifie un comportement vu de l'extérieur, pas la façon dont c'est fait.
- Nom = situation et résultat : « panier vide : le total vaut zéro ».
- Cas à couvrir : normal, vide, limite, mauvaise entrée, deux fois de suite.
- Remplace seulement ce qui est lent ou extérieur (réseau, heure, hasard).
- Un bug trouvé devient un essai avant d'être réparé.
- Ne dis jamais « c'est réparé » sans avoir relancé et lu le résultat.
