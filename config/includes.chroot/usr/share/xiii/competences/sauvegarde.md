---
name: sauvegarde
titre: Sauvegarder ses fichiers
description: Rushes, photos, documents : règle 3-2-1
forts: sauvegard\w*, backup, disque dur externe, perdu mes (?:fichiers|photos|rushes), cartes? sd
faibles: disque, copie, rushes
fidele: oui
---
- Trois copies, deux supports différents, une ailleurs. Un disque branché en permanence n'est pas une sauvegarde.
- Tournage : copie de la carte vers deux disques avec vérification par empreinte (xxHash ou MD5), contrôle d'un plan au hasard, et la carte n'est effacée qu'après.
- Nomme : AAAA-MM-JJ_Projet_Caméra_Carte.
- Un RAID protège d'une panne, pas d'une erreur ni d'un vol.
- Fichier effacé par erreur : arrête d'écrire sur le support, puis récupération (PhotoRec, TestDisk) vers un AUTRE disque.
- Teste la restauration deux fois par an : une sauvegarde jamais relue n'existe pas.
