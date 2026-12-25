# OS XIII — un vrai dessin par chaque modèle d'images demandé (GA6, GA7) : python3 tests/images_modele.py klein zimage
# Affiche la durée et une vignette (base64) pour juger à l'œil. Application développée par Matthieu Lamotte.
import base64, io, os, sys, tempfile, time
os.environ["HOME"] = tempfile.mkdtemp(); sys.path.insert(0, "/usr/lib/xiii")
from xiii import gustave as G, images as IM
rates = 0
for k in sys.argv[1:]:
    G.regler(images=k); t = time.time()
    try:
        f = IM.creer("a red vintage film camera on a wooden table, soft window light, the word LYON on a small card", dire=lambda t: None); from PIL import Image
        im = Image.open(f).convert("RGB"); b = io.BytesIO(); l = im.size; im.thumbnail((256, 256)); im.save(b, "JPEG", quality=70); print("OK        Images : %s, %dx%d en %.0f s" % (k, *l, time.time() - t)); print("VIGNETTE %s %s" % (k, base64.b64encode(b.getvalue()).decode()))
    except Exception as e: rates += 1; print("ÉCHEC     Images : %s, %r" % (k, e)); os.path.exists(IM.DOSSIER + "/moteur.log") and print(open(IM.DOSSIER + "/moteur.log", errors="replace").read()[-2500:])
    for _o, _u, x in IM.fichiers(k): os.path.exists(x) and os.remove(x)
sys.exit(bool(rates))
