---
name: web
titre: Site web : HTML, CSS, JavaScript
description: Pages propres, rapides, adaptées au téléphone
forts: html, css$, javascript, site (?:web|internet), page web, responsive
faibles: page, balise, bouton
---
- HTML d'abord, avec les bonnes balises : header, nav, main, button pour agir, a pour aller ailleurs, label pour chaque champ.
- CSS : variables pour les couleurs et les espaces, flex pour une rangée, grid pour une page, gap plutôt que des marges. Commence par le téléphone, élargis avec min-width.
- <meta name="viewport" content="width=device-width, initial-scale=1">. Jamais de défilement horizontal.
- JavaScript seulement pour ce que HTML et CSS ne font pas. Texte venu d'une personne : textContent, jamais innerHTML.
- Images : dimensions indiquées, format WebP ou AVIF, loading="lazy" sous le premier écran.
- Vérifie au clavier, en 360 px de large, avec prefers-reduced-motion et en thème sombre si tu l'annonces.
- Un seul fichier suffit pour un petit outil.
