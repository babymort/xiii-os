# OS XIII — essais du paysage vivant : heure, météo, lune, réglage par défaut, images.
import os, sys, json, tempfile, datetime as d
H = tempfile.mkdtemp(); os.environ["HOME"] = H; [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME")]
sys.path.insert(0, "/usr/lib/xiii")
from xiii import paysage as P, fonds_dynamiques as FD
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "Paysage vivant : " + t, flush=True)
J = d.datetime(2026, 6, 18); a = lambda h, c=0: P.etat(J + d.timedelta(hours=h), meteo={"code": c, "vent": 10})
dire(a(13)["nuit"] == 0 and a(1)["nuit"] == 1 and a(13)["soleil"][1] < a(8)["soleil"][1] and a(1)["soleil"] is None and a(1)["lampes"] == 1, "le soleil monte, la nuit tombe et les fenêtres s'allument")
dire(all(max(abs(x - y) for c, e in zip(a(h)["pal"][0], a(h + 1 / 30)["pal"][0]) for x, y in zip(c, e)) < .06 for h in [k / 4 for k in range(0, 94)]), "les couleurs glissent sans saut toute la journée")
dire(a(13, 63)["pluie"] > 0 and a(13, 73)["neige"] > 0 and a(13, 45)["brume"] == 1 and a(13, 95)["orage"] and len(P.nuages(a(13, 3))) > len(P.nuages(a(13, 0))), "pluie, neige, brouillard, orage et nuages suivent la météo")
L = P.etat(d.datetime(2026, 12, 24, 22), meteo={"code": 0})["lune"][2]; dire(.45 < L < .55, "pleine lune du 24 décembre 2026 (%.2f)" % L)
dire(all(P.etat(d.datetime(2026, m, 21, 12), 78.2, 15.6)["pal"] for m in (6, 12)), "jour et nuit polaires sans erreur")
f = P.image(a(13), H + "/x.png", 640, 360); import cairo; s = cairo.ImageSurface.create_from_png(f); px = lambda y: bytes(s.get_data())[y * s.get_stride() + 4 * 5:][:3]
dire(s.get_width() == 640 and px(3)[0] > px(3)[2] and px(350)[1] > px(350)[0] and all(os.path.exists(FD.image(p, "vivant")) for p in FD.PHASES), "image fixe pour la connexion : ciel bleu, premier plan vert, quatre moments")
from xiii import config
c = config.charger(); os.makedirs(os.path.dirname(config.FICHIER), exist_ok=True)
json.dump({"fond": "/home/moi/photo.jpg", "studio_migre": True}, open(config.FICHIER, "w")); p = config.charger(); json.dump({"fond_dynamique": "", "studio_lot6": True}, open(config.FICHIER, "w")); q = config.charger()
dire(c["fond_dynamique"] == "vivant" and not p.get("fond_dynamique") and not q.get("fond_dynamique"), "actif par défaut, jamais à la place d'une photo choisie ni si on l'a coupé")
