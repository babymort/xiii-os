# OS XIII — consignes pour Claude

- Langue : tout en français (interface, commentaires, messages de commit).
- Skills du dépôt (`.claude/skills/`, voir SOURCES.md) : suivre `ponytail` (code minimal) et la méthode `superpowers`
  (plan → exécution → `verification-before-completion`) ; passer les textes visibles par `unslop` ; `ui-ux-pro-max` pour les
  interfaces ; `skillevaluator` pour valider les skills.
- Lire `docs/PASSATION.md` en début de session, puis `docs/RELAIS.md` : ALPHA GUSTAVE et Claude s'y passent la main. Y noter son passage en partant (fait, vérifié, pas essayé, ensuite).
- Vérification ZZ (`tests/zz.sh`) : décision de Matthieu du 24/12, elle se fait une bonne fois à la fin, avant toute version publique. En attendant :
  essais ciblés en local, ne pas attendre ZZ, et dire « pas encore passé par ZZ » tant que c'est le cas. Chaque nouveauté garde son test.
- Deux conversations travaillent sur `beta` : l'une sur GUSTAVE, l'autre sur l'OS. Toujours `git pull --rebase` avant de pousser ; voir « Partage du travail » dans `docs/PASSATION.md`.
- Ne rien publier (release, tag, branche main) sans accord explicite de Matthieu.
