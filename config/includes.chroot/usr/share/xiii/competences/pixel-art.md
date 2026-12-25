---
name: pixel-art
titre: Pixel art
description: Sprites, palettes, animations, tuiles
forts: pixel art, sprites?$, tileset, aseprite, spritesheet
faibles: palette, animation, pixels
---
- Fixe la taille d'abord (16, 32 ou 48 pixels) et garde la même partout. N'agrandis que par multiples entiers.
- Silhouette avant détail : en noir plein, on doit reconnaître le personnage.
- Palette courte : trois tons par matière, avec un décalage de teinte (ombres vers le bleu, lumières vers le jaune).
- Une seule direction de lumière pour tout le jeu.
- Évite les pixels isolés, les lignes en escalier irrégulières, les ombres tout autour du bord.
- Marche : quatre images suffisent (contact, passage, contact, passage). Attaque : préparation longue, frappe en une image, retour lent.
- Tuiles : teste-les en 3 × 3 pour voir les raccords ; prévois deux ou trois variantes pour casser la répétition.
- Exporte en PNG, sans lissage.
