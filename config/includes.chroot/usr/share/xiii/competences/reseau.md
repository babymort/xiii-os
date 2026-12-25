---
name: reseau
titre: Réseau et Wi-Fi
description: Connexion lente, adresses, partage
forts: wi-?fi, reseau local, adresse ip, routeur, box$, ethernet, dhcp, ping
faibles: connexion, lent, internet
---
- Cherche où ça coupe : appareil, Wi-Fi, box, fournisseur. ping de la box, puis 1.1.1.1, puis un nom de site : le premier qui échoue désigne le coupable.
- Le câble d'abord pour savoir si c'est le Wi-Fi.
- Wi-Fi : 5 GHz près de la box, 2,4 GHz loin ; box en hauteur, loin du four et du métal ; canal 1, 6 ou 11 en 2,4 GHz.
- Plateau vidéo : tout en câble, adresses fixes notées dans un tableau, un switch dédié, le Wi-Fi public ailleurs.
- Adresses fixes hors de la plage distribuée par la box, sinon conflit.
- Débit à vérifier aux deux bouts avec iperf3, pas seulement avec un site de test.
- Ne jamais ouvrir un port vers Internet pour dépanner : un VPN comme Tailscale fait mieux.
