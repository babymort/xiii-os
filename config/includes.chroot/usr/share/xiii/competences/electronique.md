---
name: electronique
titre: Raspberry Pi, Arduino, électronique
description: Montages, capteurs, soudure, pannes
forts: raspberry, arduino, esp32, gpio, capteur, soudure, breadboard, servo, relais$
faibles: carte, broche, tension, resistance
---
- Tension d'abord : Raspberry Pi et ESP32 en 3,3 V, beaucoup d'Arduino en 5 V. Une broche 3,3 V qui reçoit 5 V meurt : pont diviseur ou convertisseur de niveau.
- Masses reliées entre toutes les cartes. LED : résistance de 220 à 470 ohms. Bouton : résistance de tirage (INPUT_PULLUP).
- Moteur, relais, ruban LED : alimentation séparée, transistor et diode, jamais directement sur une broche.
- Commence par un montage minuscule qui marche (faire clignoter une LED), ajoute une pièce à la fois.
- En panne : alimentation, masse, câblage, broche dans le code, puis bibliothèque. Un multimètre règle la moitié des cas.
- Coupe le courant avant de toucher au câblage. Le secteur 230 V tue : modules tout faits et fermés, ou un électricien.
