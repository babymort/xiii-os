# XIII pour Windows

Les applis d'OS XIII sur un PC Windows 10 ou 11 (64 bits). Un seul installateur : on coche ce qu'on veut.

| Appli | Ce qu'elle fait |
|---|---|
| Backup | Copie les cartes vers un ou deux disques, relit chaque fichier copié, écrit le rapport (PDF et MHL) |
| Mélangeur | Un faux ATEM, vMix ou OBS sur le réseau, pour préparer Companion, un Stream Deck ou le tally sans la régie |
| Tally | Relié à l'ATEM, à vMix ou au TriCaster ; les cadreurs scannent un QR code et leur téléphone passe au rouge |
| Prompteur | Le texte qui défile, à l'endroit ou en miroir |
| Renommer | Renomme des centaines de fichiers d'un coup, avec l'aperçu avant |
| Calculatrice | Calculs, conversions, et la page Production : timecode, cartes, batteries |
| Applications mobiles | Les QR codes pour avoir GUSTAVE et la Suite XIII sur le téléphone |
| GUSTAVE | Télécharge et ouvre son propre installateur |

- Aucun mot de passe administrateur. Tout s'installe dans votre compte, et se retire dans Paramètres › Applications.
- À la première ouverture, Windows affiche « Windows a protégé votre ordinateur » : l'installateur n'est pas signé. Cliquez sur « Informations complémentaires », puis « Exécuter quand même ».
- Au premier lancement de Tally ou du Mélangeur, Windows demande d'autoriser l'accès au réseau. Acceptez pour les réseaux privés, sinon les téléphones ne verront rien.
- Backup surveille les cartes tant qu'il est ouvert. Il ne modifie jamais la carte.

Le code est celui d'OS XIII. Ce dossier n'ajoute que ce qui change sous Windows :
`compat.py` répond à la place de Linux, `fen_*.py` sont les fenêtres propres à Windows, `assembler.py` réunit Python, GTK et le code, `xiii.iss` fait l'installateur, `essai.py` essaie le tout sur un vrai Windows.

Application développée par Matthieu Lamotte.
