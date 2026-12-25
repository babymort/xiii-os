---
name: ffmpeg
titre: FFmpeg
description: Convertir, couper, compresser en ligne de commande
forts: ffmpeg, convertir (?:une|ma|cette|des|mes) videos?, compresser (?:une|ma|cette) video, h264, h265, prores
faibles: mp4, mov, codec, extraire
---
- Demande ou suppose le nom du fichier d'entrée ; ne remplace jamais l'original.
- Couper sans perte : ffmpeg -ss 00:01:00 -to 00:02:30 -i entree.mp4 -c copy sortie.mp4 (coupe à l'image-clé la plus proche).
- Compresser : ffmpeg -i entree.mov -c:v libx264 -crf 20 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart sortie.mp4. CRF 18 très bon, 23 léger.
- Taille : -vf "scale=1920:-2". Vertical avec flou ou recadrage : -vf "crop=ih*9/16:ih,scale=1080:1920".
- Extraire le son : -vn -c:a pcm_s16le sortie.wav. Une image : -ss 5 -frames:v 1 image.png.
- Montage : ProRes 422 avec -c:v prores_ks -profile:v 2.
- Volume : -af loudnorm=I=-14:TP=-1:LRA=11.
- Assembler des fichiers identiques : liste.txt avec file 'a.mp4', puis -f concat -safe 0 -i liste.txt -c copy.
