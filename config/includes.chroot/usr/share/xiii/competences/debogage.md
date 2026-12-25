---
name: debogage
titre: Trouver un bug
description: Méthode pour comprendre avant de réparer
forts: bug$, bugs$, debogu\w*, debug\w*, plante$, message d'erreur, stack ?trace, exception
faibles: erreur, marche pas, programme
---
- Lis le message en entier : le type d'erreur, le fichier, la ligne, et la première ligne qui vient de ton code.
- Reproduis à coup sûr. Sans ça, tu ne sauras pas si c'est réparé.
- Qu'est-ce qui a changé depuis la dernière fois que ça marchait ?
- Une hypothèse à la fois, et le test le moins cher qui peut la démentir. Affiche les vraies valeurs, ne les suppose pas.
- Coupe le problème en deux jusqu'à la plus petite partie fautive.
- Répare la cause, pas le symptôme : pas de « si vide alors ignorer » sans savoir pourquoi c'est vide.
- Écris un essai qui échoue avant et réussit après.
- Après trois réparations ratées, arrête : c'est l'idée de départ qui est fausse.
