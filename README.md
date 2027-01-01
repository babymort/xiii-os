# OS XIII

Un Linux léger et complet aux couleurs de la Suite XIII, pour redonner vie aux vieux ordinateurs.
Basé sur Debian 13 « Trixie ». Application développée par Matthieu Lamotte.

## Télécharger l'ISO
Onglet **Actions** → dernier « Build ISO OS XIII » réussi → section *Artifacts* → `OS-XIII-beta` (ou `OS-XIII-main`).
Le fichier est un zip contenant l'ISO et sa somme SHA256.

## Les applis XIII sous Windows
Un seul installateur, et vous cochez ce que vous voulez : Backup, Mélangeur, Tally, Prompteur, Renommer, Calculatrice, applications mobiles, GUSTAVE.

1. Téléchargez [XIII-pour-Windows.zip](https://nightly.link/babymort/xiii-os/workflows/windows/beta/XIII-pour-Windows.zip) (environ 30 Mo, version de test, sans compte GitHub).
2. Ouvrez le .zip, puis lancez `Installer-XIII.exe`.
3. Windows affiche « Windows a protégé votre ordinateur », car l'installateur n'est pas signé : cliquez sur « Informations complémentaires », puis « Exécuter quand même ».
4. Cochez vos applis. Pour en ajouter ou en retirer plus tard, relancez l'installateur.

Windows 10 ou 11, 64 bits, sans droits d'administrateur. Détails : [windows/LISEZMOI.md](windows/LISEZMOI.md).

## Tester
- **VirtualBox** : nouvelle VM « Linux / Debian 64-bit », 2 Go de RAM, 20 Go de disque, démarrer sur l'ISO.
- **Vrai PC** : copier l'ISO sur une clé formatée avec Ventoy.

## Branches
- `beta` : versions de test, chaque push compile une ISO.
- `main` : version publique (on n'y met que ce qui a été validé).

## Construire en local (Debian/Ubuntu)
```
sudo apt install live-build
lb config && sudo lb build
```
