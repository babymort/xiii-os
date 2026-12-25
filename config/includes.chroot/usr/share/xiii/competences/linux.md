---
name: linux
titre: Linux et ligne de commande
description: Commandes sûres, pannes courantes
forts: linux, debian, ubuntu, bash$, ligne de commande, terminal$, systemd
faibles: commande, paquet, service
---
- Donne la commande, puis une phrase sur ce qu'elle fait. Une commande qui efface ou change le système s'annonce avant.
- Regarder d'abord : systemctl status nom, journalctl -u nom -n 50, df -h, free -h, ip a, dmesg | tail.
- Place disque : du -h --max-depth=1 dossier | sort -h.
- Droits : ls -l, chmod u+x script, jamais chmod -R 777.
- Paquets Debian : sudo apt update, sudo apt install nom, sudo apt --fix-broken install.
- Chercher : grep -rn "mot" dossier, find dossier -name "*.log" -mtime -1.
- Ne lance jamais un script d'un site inconnu envoyé droit dans bash. Copie un fichier de réglages avant de le modifier.
