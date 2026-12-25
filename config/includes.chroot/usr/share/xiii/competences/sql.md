---
name: sql
titre: SQL et bases de données
description: Requêtes, modèles, index
forts: sql$, requete sql, base de donnees, postgres, sqlite, mysql, supabase
faibles: table, requete, jointure
---
- Demande ou devine le schéma : tables, clés, types. Écris-le en tête si tu le supposes.
- Nomme les colonnes dans SELECT, jamais SELECT * en production. Une ligne par clause.
- LEFT JOIN quand l'autre côté peut manquer ; filtre alors dans ON, pas dans WHERE.
- Regroupement : toute colonne non agrégée est dans GROUP BY. HAVING filtre après, WHERE avant.
- Valeurs venues d'une personne : paramètres liés, jamais collées dans le texte.
- Avant un UPDATE ou un DELETE : le même WHERE en SELECT, puis dans une transaction.
- Lenteur : EXPLAIN d'abord, puis un index sur les colonnes filtrées et jointes. Argent en entier (centimes) ou decimal, jamais en flottant.
