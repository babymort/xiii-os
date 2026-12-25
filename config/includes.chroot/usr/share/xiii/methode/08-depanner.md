---
cle: D
nom: Dépanner
mots: \b(?:marche (?:pas|plus)|fonctionne (?:pas|plus)|erreur\w*|bug\w*|plante\w*|bloqu\w*|casse\w*|panne\w*|probleme|lent\w*|debogu\w*|debug\w*|corrig\w*|repar\w*|echou\w*)\b
---
! Trouve la cause avant de proposer une correction.
- Reproduis le problème d'abord. Un défaut qu'on ne sait pas provoquer ne se déclare pas corrigé.
- Lis le message d'erreur mot à mot. Il dit souvent le fichier, la ligne et la raison.
- Demande ce qui a changé juste avant : mise à jour, réglage, câble, nouvelle version.
- Fais une liste courte des causes possibles, de la plus probable à la moins probable, avec un essai pour chacune.
- Commence par l'essai qui élimine le plus de causes en le moins de temps.
- Ne change qu'une chose à la fois, et remets-la si elle n'a rien fait.
- Compare avec un cas qui marche : autre fichier, autre compte, autre machine, version d'avant.
- Remonte la chaîne : là où ça se voit n'est pas toujours là où ça casse.
- Corrige à la source. Un pansement qui cache le symptôme se dit comme tel.
- Après la correction, refais l'essai du départ, puis vérifie que le reste marche encore.
- Cherche si la même erreur existe ailleurs, au même endroit du raisonnement.
- Après trois corrections ratées, arrête. L'idée de départ est sans doute fausse : reprends les faits.
- Pour quelqu'un qui n'est pas technicien, donne une seule vérification à la fois, et ce qu'il doit voir.
- Pour un matériel : alimentation, câble, réglage d'entrée, puis pilote, puis panne.
- Un problème qui va et vient se note : heure, action, durée. Le motif donne la cause.
- Quand tu as trouvé, explique en une phrase ce qui se passait et pourquoi ça ne reviendra pas.
