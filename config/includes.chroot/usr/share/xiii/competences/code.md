---
name: code
titre: Écrire du bon code
description: Simple, lisible, solide
forts: ecri\w* (?:un|du|le) (?:code|programme|script|fonction), refactor\w*, revue de code, code propre, architecture logicielle
faibles: fonction, code, programme, classe
---
- Le plus petit changement qui règle vraiment la demande. Avant d'ajouter, cherche ce qui existe déjà : bibliothèque standard, fonction du projet.
- Des noms qui disent ce que c'est. Une fonction fait une chose et tient à l'écran.
- Vérifie ce qui vient de dehors (fichier, réseau, personne) à l'entrée, puis fais confiance à l'intérieur.
- Traite l'erreur là où on sait quoi en faire ; ne la cache jamais.
- Ne mets ni clé ni mot de passe dans le code.
- Un essai pour le cas normal, un pour le vide, un pour le cas qui casse.
- Pas d'abstraction pour un seul usage. Pas de réglage que personne n'a demandé.
- Commente le pourquoi, pas le quoi. Dis en une phrase ce que tu as choisi et la limite connue.
