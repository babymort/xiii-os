# OS XIII — essais de la retouche et de l'agrandissement (GA7), moteur de dessin imité : python3 tests/atelier_image.py [dossiers à charger]
# Application développée par Matthieu Lamotte.
import base64, http.server, io, json, os, re, subprocess, sys, tempfile
if "--faux-moteur" in sys.argv:
    class F(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def rendre(self, d): b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self): self.rendre([])
        def do_POST(self):
            c = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); open(os.environ["TRACE"], "a").write(json.dumps(dict(c, chemin=self.path)) + "\n"); from PIL import Image
            b = io.BytesIO(); Image.new("RGB", (c["width"], c["height"]), (200, 40, 40) if "init_images" not in c else (20, 20, 90)).save(b, "PNG"); self.rendre({"images": [base64.b64encode(b.getvalue()).decode()]})
    http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[-1])), F).serve_forever()
P = [a for a in sys.argv[1:] if a and not a.startswith("--")]; sys.stdout.reconfigure(encoding="utf-8")
H = tempfile.mkdtemp(prefix="atelier-"); os.environ.update(HOME=H, USERPROFILE=H, TRACE=H + "/trace"); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "XDG_PICTURES_DIR")]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
if os.name == "nt":                                                  # comme chez la personne : la bibliothèque d'images se pose toute seule
    os.environ["GUSTAVE_DOSSIER"] = H + "/app"; from xiii import atelier_image as AI; AI._pillow(); os.environ["PYTHONPATH"] = H + "/app/bibliotheques"      # le faux moteur aussi en a besoin
from PIL import Image
from xiii import atelier_image as AI, gustave as G, images as IM, cerveau as C, majordome as MJ, registre as J, agrandir as AG
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Atelier d'images : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a, **k):
    try: f(*a, **k); return ""
    except (ValueError, OSError) as e: return str(e)
G.notifier = lambda *a, **k: None; G.pret = lambda *a: True; G.ecrire_etat(actif="mini", ctx=6144); M = {"ram": 31, "avx2": True, "vram": 0, "gpu": "", "coeurs": 8}; G.materiel = lambda: M; G.vulkan = lambda: False
IM.PORT = 18014; IM.preparer = lambda k, dire=None: ("x", "y"); K = []; IM.commande = lambda e, m, k: K.append(k) or [sys.executable, os.path.abspath(__file__), "--faux-moteur", str(IM.PORT)]
trace = lambda: [json.loads(l) for l in open(H + "/trace")]

# --- comprendre
Q = {"mets-la en noir et blanc": {"filtre": "nb"}, "un peu plus claire et en carré": {"lumiere": .125, "format": "1:1"}, "beaucoup plus sombre": {"lumiere": -.32}, "tourne-la vers la gauche": {"rotation": 270}, "pivote la photo": {"rotation": 90}, "retourne-la": {"rotation": 180}, "recadre en 16:9": {"format": "16:9"},
     "en story": {"format": "9:16"}, "plus chaude et moins contrastée": {"chaleur": .8, "contraste": -.2}, "augmente la saturation": {"saturation": .35}, "redresse-la de 2,5 degrés": {"redresser": 2.5}, "façon pellicule": {"filtre": "film"}, "ajoute un chapeau": {}, "agrandis-la": {}}
r = {q: AI.gestes(q)[0] for q in Q}; dire(r == Q, "les demandes en français", {q: (r[q], Q[q]) for q in Q if r[q] != Q[q]})
dire([AI.facteur(q) for q in ("agrandis-la x2", "agrandis 4 fois", "double la taille", "agrandis-la")] == [2, 4, 2, 0] and AI.AGRANDIR.search("ameliore la resolution") and not AI.AGRANDIR.search("un grand chat"), "agrandir, et de combien")

# --- retoucher exactement
D = H + "/Photos"; os.makedirs(D); x = Image.Exif(); x[0x0112] = 6; x[0x010F] = "Sony"; im = Image.new("RGB", (300, 200), (200, 60, 30)); im.paste((10, 10, 200), (0, 0, 150, 200)); f = D + "/plage.jpg"; im.save(f, exif=x.tobytes(), quality=95); avant = open(f, "rb").read()
p = AI.retoucher(f, {"filtre": "nb", "format": "1:1"}); g = Image.open(p); px = g.convert("RGB").getpixel((50, 20)); dire(os.path.basename(p) == "plage (retouchée).jpg" and g.size == (200, 200) and max(px) - min(px) < 6 and open(f, "rb").read() == avant, "noir et blanc et carré, à côté, l'original intact", (p, g.size, px))
dire(g.getexif().get(0x010F) == "Sony" and 0x0112 not in g.getexif(), "infos de prise de vue gardées, une photo de téléphone ne tourne pas deux fois", dict(g.getexif()))
p2 = AI.retoucher(p, {"lumiere": .3}); dire(os.path.basename(p2) == "plage (retouchée) 2.jpg", "deux retouches de suite, deux fichiers", p2); open(D + "/faux.png", "wb").write(b"rien"); dire("pas à ouvrir" in leve(AI.retoucher, D + "/faux.png", {"filtre": "nb"}), "image illisible : dit simplement")

# --- agrandir
p, n, comment = AI.agrandir(D + "/plage.jpg", 2); dire(Image.open(p).size == (400, 600) and (n, comment) == (2, "classique") and "(x2)" in p, "sans carte graphique : agrandie, et dite telle", (p, Image.open(p).size, comment)); Image.new("RGB", (7000, 5000)).save(D + "/geante.jpg"); dire("déjà très grande" in leve(AI.agrandir, D + "/geante.jpg"), "une image déjà géante est refusée, la mémoire est limitée")
dire(AI.agrandir(D + "/plage.jpg")[1] == 4, "sans précision : ×4 pour une petite image")

# --- redessiner : seulement ses propres dessins
d = IM.creer("a red camera", modele="soigne"); dire(IM.dessine(d) == "a red camera" and not IM.dessine(f), "il reconnaît ce qu'il a dessiné"); n = AI.changer(d, "at night"); t = trace()[-1]
dire(t["chemin"].endswith("img2img") and t["prompt"] == "at night, a red camera" and t["denoising_strength"] == IM.FORCE and t["steps"] == 9 and base64.b64decode(t["init_images"][0]) == open(d, "rb").read() and os.path.exists(d) and IM.dessine(n) == "at night, a red camera", "« la même de nuit » repart du dessin", {k: v for k, v in t.items() if k != "init_images"})
G.regler(images="klein"); M["vram"] = 12; IM.creer("x", source=d, demande="at night"); t = trace()[-1]; dire(t["send_as_refimg"] == 1 and t["prompt"].endswith("at night") and "denoising_strength" not in t and K[-1] == "klein", "un modèle qui sait suivre une image de référence reçoit la consigne seule", t["prompt"]); M["vram"] = 0
G.regler(images="rapide"); IM.creer("x", source=d, demande="y"); dire(K[-1] == "soigne", "le modèle en une étape ne sait pas repartir d'une image : l'autre prend le relais", K[-1]); G.regler(images="auto")
dire("dessinées" in leve(AI.changer, f, "add a hat") and "propres images" in leve(IM.creer, "x", source=f, demande="y") and "nu" in leve(AI.changer, d, "naked"), "une photo ne se redessine pas, même par un autre chemin")
q = AI.retoucher(d, {"filtre": "sepia"}); dire(q.endswith(".png") and IM.dessine(q), "un dessin retouché reste un dessin"); s = Image.open(d); dire(IM._taille(d) == s.size, "la taille du dessin est gardée", (IM._taille(d), s.size))

# --- la conversation
class E:
    def __init__(s): s.dits = []
    def __getattr__(s, n): return lambda *a: None
    def reponse(s, t): s.dits.append(t)
    def autoriser(s, t): return True
MJ.Majordome.modele = lambda s, c, m, flux=True, **k: '{"action": "discuter"}' if c is MJ.CLASSER else "with a hat" if "Traduis" in str(m) else "Réponse."
class Conv:
    def __init__(s): s.e = E(); s.d = C.Dialogue(s.e, moteur=lambda u="chat": (G.API, "gustave", ""))
    def __call__(s, q): s.e.dits.clear(); s.d.demander(q); return " ".join(s.e.dits)
c = Conv(); N0 = set(os.listdir(D)); r = c("mets-la en noir et blanc, un peu plus claire et en carré\nFichier joint : " + f); neufs = set(os.listdir(D)) - N0
dire(len(neufs) == 1 and "noir et blanc" in r and "en carré" in r and "n'a pas bougé" in r, "une photo jointe : trois retouches, une seule copie", (r, neufs)); r = c("tourne-la vers la droite"); dire("vers la droite" in r and len(set(os.listdir(D)) - N0) == 2, "la suite porte sur la copie", r)
r = c("agrandis-la deux fois"); dire("agrandie" in r and "carte graphique" in r, "« agrandis-la », franchement", r); r = c("ajoute un chapeau sur la photo"); dire("je ne change pas ce qu'elle montre" in r, "changer le contenu d'une photo : non, et pourquoi", r)
c = Conv(); r = c("mets la photo plage.jpg en sépia"); dire("sépia" in r and "plage" in r, "une photo nommée", r); r = c("agrandis la photo introuvable.jpg"); dire("Je ne trouve pas" in r, "photo introuvable", r)
c = Conv(); r = c("dessine une caméra rouge"); a = c.d.guides[0].dernier["fichiers"][0]; r = c("ajoute un chapeau"); b = c.d.guides[0].dernier["fichiers"][0]; dire("nouvelle version" in r and a != b and trace()[-1]["chemin"].endswith("img2img"), "« ajoute un chapeau » après un dessin", r); r = c("en noir et blanc"); dire("noir et blanc" in r and "(retouchée)" in c.d.guides[0].dernier["fichiers"][0], "puis « en noir et blanc », sans redessiner", r)
c = Conv(); g = c.d.guides[0]; NON = ["mets l'écran plus lumineux", "agrandis la fenêtre", "passe en mode sombre", "tourne la page", "mets le son plus fort", "ajoute du pain à la liste", "baisse la luminosité", "comment mettre une photo en noir et blanc ?", "change le fond d'écran", "supprime la photo", "augmente la taille du texte"]
r = {q: g.g_atelier(q) for q in NON}; dire(not any(r.values()), "ne prend pas les demandes qui parlent d'autre chose", {q: x for q, x in r.items() if x}); g.dernier.update(fichiers=[f], geste="chercher"); r = {q: g.g_atelier(q) for q in NON + ["mets-la à la corbeille", "supprime-la", "renomme-la", "ajoute une note"]}; dire(not any(r.values()), "même juste après avoir parlé d'une photo", {q: x for q, x in r.items() if x})
dire("Quelle image" in (Conv()("mets la photo en noir et blanc")), "sans image connue, il demande laquelle")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.exit(bool(rates))
