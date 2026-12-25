# OS XIII — essais des vidéos (GA8), moteur imité, avec un second PC qui en fait une pour le premier : python3 tests/videos.py [dossiers à charger]      --reel : avec les vrais modèles
# Application développée par Matthieu Lamotte.
import base64, http.server, io, json, os, subprocess, sys, tempfile, threading, time
if "--faux-moteur" in sys.argv:
    from PIL import Image
    class F(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def rendre(self, d): b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self): self.rendre({"progress": .4} if "progress" in self.path else [])
        def do_POST(self):
            c = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); open(os.environ["TRACE"], "a").write(json.dumps(dict(c, chemin=self.path)) + "\n")
            if "SLOW" in c["prompt"]: time.sleep(30)
            if "BROKEN" in c["prompt"]: return self.rendre({"images": [""], "animated": False})
            L = [Image.new("RGB", (c["width"], c["height"]), (min(255, 6 * i), 60, 120)) for i in range(c.get("frames", 1))]; b = io.BytesIO()
            if len(L) < 2: L[0].save(b, "PNG"); return self.rendre({"images": [base64.b64encode(b.getvalue()).decode()]})
            L[0].save(b, "WEBP", save_all=True, append_images=L[1:], duration=[round((i + 1) * 1000 / c["fps"]) - round(i * 1000 / c["fps"]) for i in range(len(L))], quality=80); self.rendre({"images": [base64.b64encode(b.getvalue()).decode()], "animated": True, "extra_data": base64.b64encode(open(os.environ["SON"], "rb").read()).decode() if os.path.exists(os.environ["SON"]) else ""})
    http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[-1])), F).serve_forever()
AUTRE = "--autre" in sys.argv; REEL = "--reel" in sys.argv; P = [] if REEL else [a for a in sys.argv[1:] if a and not a.startswith("--")]; sys.stdout.reconfigure(encoding="utf-8")
H = tempfile.mkdtemp(prefix="videos-"); os.environ.update(HOME=H, USERPROFILE=H, TRACE=H + "/trace", SON=H + "/son.avi"); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "XDG_PICTURES_DIR", "XDG_VIDEOS_DIR")]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
from xiii import videos as V, images as IM, gustave as G
if os.name == "nt":                                                  # comme chez la personne : les outils se posent tout seuls
    B_ = os.environ.get("BIBLIOTHEQUES") or H + "/app"; os.environ["BIBLIOTHEQUES"] = os.environ["GUSTAVE_DOSSIER"] = B_; sys.path.append(B_ + "/bibliotheques"); IM.bibliotheque("PIL", "pillow==13.0.0"); IM.bibliotheque("imageio_ffmpeg", "imageio-ffmpeg==0.8.2"); os.environ["PYTHONPATH"] = B_ + "/bibliotheques"
from PIL import Image
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Vidéos : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a, **k):
    try: f(*a, **k); return ""
    except (ValueError, OSError) as e: return str(e)
def sonde(f):
    """(largeur, hauteur, images, son, images claires de la première à la dernière) d'une vidéo, lue par ffmpeg."""
    e = subprocess.run([V._ffmpeg(), "-i", f, "-map", "0:v", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "16x16", "-"], capture_output=True); t = e.stderr.decode(errors="replace"); import re
    m = re.search(r"Video: (\w+).*? (\d{2,5})x(\d{2,5})", t); b = e.stdout; return {"codec": m.group(1), "l": int(m.group(2)), "h": int(m.group(3)), "n": len(b) // 256, "son": "Audio:" in t, "lum": [sum(b[i:i + 256]) / 256 for i in (0, max(0, len(b) - 256))]}

def vues(f):
    """Quatre images réparties dans la vidéo, montrées aussi dans le journal."""
    n = max(4, sonde(f)["n"]); o = H + "/p.jpg"; subprocess.run([V._ffmpeg(), "-v", "error", "-y", "-i", f, "-vf", "select='not(mod(n,%d))',scale=320:-2,tile=4x1" % (n // 4), "-frames:v", "1", o]); print("VIGNETTE %s" % open(o, "rb").read().hex(), flush=True)
    i = Image.open(o).convert("L"); return [i.crop((k * 320, 0, k * 320 + 320, i.height)) for k in range(4)]
def ecart(a, b): a, b = (x.convert("L").resize((40, 24)).tobytes() for x in (a, b)); return round(sum(abs(x - y) for x, y in zip(a, b)) / 960, 1)
def suivi(v): return max(ecart(v[i], v[i + 1]) for i in range(3))         # une vraie vidéo : 3 à 21 ; une bouillie : 40 à 78

if REEL:                                                             # --reel modèle [largeurxhauteur] [images] [texte : sans animer de dessin]
    A_ = sys.argv[sys.argv.index("--reel") + 1:] + ["", ""]; k = A_[0]; T_ = tuple(int(x) for x in (A_[1] or ("832x480" if k == "wan-5b" else "320x192")).split("x")); N = int(A_[2] or 17)
    G.regler(videos=k); G.materiel = lambda _m=G.materiel(): dict(_m, vram=99, ram=99); G.vulkan = lambda: False; t = time.time(); _c = V.commande; V.commande = lambda e, k: [x for x in _c(e, k) if x != "--quiet"]
    try:
        f = V.creer("a red sailing boat on a calm blue sea, the camera slowly moves forward", taille=T_, images=N, modele=k, dire=lambda t: None); s = sonde(f); print("DUREE %.0f s avec le téléchargement, %s s de calcul" % (time.time() - t, G.lire_etat().get("video_s")), s, flush=True)
        v = vues(f); dire(s["n"] >= N - 4 and s["l"] == T_[0], "une vidéo de %d images" % s["n"], s); dire(suivi(v) < 32, "les images se suivent (écart %s)" % suivi(v), suivi(v))
        if V.MODELES[k]["image"] and "texte" not in A_:
            from PIL import ImageDraw
            d = H + "/bateau.png"; i = Image.new("RGB", T_, (150, 195, 235)); p = ImageDraw.Draw(i); l, h = T_; p.rectangle((0, h * .6, l, h), fill=(35, 85, 150)); p.ellipse((l * .75, h * .1, l * .85, h * .1 + l * .1), fill=(255, 235, 150)); p.polygon([(l * .5, h * .15), (l * .5, h * .55), (l * .68, h * .55)], fill=(205, 40, 35)); p.polygon([(l * .36, h * .58), (l * .7, h * .58), (l * .63, h * .7), (l * .42, h * .7)], fill=(110, 60, 35)); i.save(d); IM.noter(d, "a red sailing boat on a calm blue sea")
            t = time.time(); v = vues(V.creer(IM.dessine(d), source=d, demande="the boat slowly sails to the left", taille=T_, images=N, modele=k)); print("DUREE %.0f s pour animer" % (time.time() - t), flush=True)
            dire(ecart(v[0], i) < 20, "le mouvement part bien du dessin (écart %s)" % ecart(v[0], i), ecart(v[0], i)); dire(suivi(v) < 32 and ecart(v[3], i) < 40, "le dessin reste reconnaissable (écart %s à la fin)" % ecart(v[3], i), (suivi(v), ecart(v[3], i)))
    except Exception as e: dire(False, "essai réel", e)
    print("\n".join(l[-1][:220] for l in (x.rstrip().split("\r") for x in open(IM.journal(), errors="replace")) if any(m in l[-1] for m in ("sampling", "s/it", "generat", "decod", "Wan", "shift", "WARN", "ERROR", "rror")))[-4500:] if os.path.exists(IM.journal()) else "")
    sys.exit(bool(rates))

G.notifier = lambda *a, **k: None; G.pret = lambda *a: True; G.ecrire_etat(actif="mini", ctx=6144); M = {"ram": 31, "avx2": True, "vram": 12 if AUTRE else 0, "gpu": "", "coeurs": 8}; G.materiel = lambda: M; G.vulkan = lambda: False
IM.PORT = 18017 if AUTRE else 18016; IM.preparer_moteur = lambda dire=None: "x"; K = []; _c = V.commande; V.commande = lambda e, k: K.append(_c(e, k)) or [sys.executable, os.path.abspath(__file__), "--faux-moteur", str(IM.PORT)]
def poser(k): os.makedirs(IM.DOSSIER, exist_ok=True); [open(p, "wb").write(b"x") for _f, p in V.chemins(k)]
trace = lambda: [json.loads(l) for l in open(H + "/trace")]
from xiii import boitier as B, emprunt as EM, cerveau as C, majordome as MJ, accords as A
if AUTRE:
    import socket; socket.gethostname = lambda: "Tour"; poser("wan-5b"); G.regler(preter=True); porte = B.ouvrir(0, "127.0.0.1"); print(json.dumps({"port": porte.server_port}), flush=True)
    for l in sys.stdin:
        o = json.loads(l); r = B.nouveau_code() if o == "code" else trace() if o == "trace" else G.regler(preter=False) if o == "ferme" else G.regler(preter=True) if o == "ouvre" else [x for x in os.listdir(IM.DOSSIER) if x.startswith("pretee-")] if o == "reste" else None; print(json.dumps(r), flush=True)
    sys.exit()

# --- quel modèle
dire(V.choisir() == "" and "6 Go" in V.avis("wan-petit"), "sans carte graphique : aucun, et il dit pourquoi", V.avis("wan-petit")); M["vram"] = 6; dire(V.choisir() == "wan-petit" and V.choisir(True) == "", "carte de 6 Go : le petit, qui ne part pas d'un dessin")
M["vram"] = 8; dire(V.choisir() == V.choisir(True) == "wan-5b", "carte de 8 Go : le 5B"); G.regler(videos="ltx"); dire(V.choisir() == "wan-5b", "un choix trop lourd ne bloque pas"); M["vram"] = 24; M["ram"] = 63; dire(V.choisir() == "ltx", "LTX seulement si on le choisit, et s'il tient"); G.regler(videos="auto"); M.update(vram=12, ram=31)
dire(all(len(f[4]) == 64 and f[3] > 1e7 for x in V.MODELES.values() for f in x["fichiers"]) and len({os.path.basename(p) for k in V.MODELES for _f, p in V.chemins(k)}) == sum(len(x["fichiers"]) for x in V.MODELES.values()) - 1, "chaque fichier a son empreinte ; un seul est commun")

# --- faire
subprocess.run([V._ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "sine=440:d=1", "-f", "lavfi", "-i", "color=red:s=64x64:d=1:r=24", "-c:v", "mjpeg", "-c:a", "pcm_s16le", H + "/son.avi"]); poser("wan-5b"); dits = []
f = V.creer("a lighthouse", 2, dire=dits.append); s = sonde(f); t = trace()[-1]; dire(f.endswith(".mp4") and s["codec"] == "h264" and (s["l"], s["h"], s["n"]) == (1280, 704, 49) and s["lum"][1] > s["lum"][0] + 20 and s["son"], "une vidéo de deux secondes, lisible partout, avec son son", (f, s))
dire(t["frames"] == 49 and t["fps"] == 24 and t["steps"] == 4 and t["video_output_type"] == 4 and t["flow_shift"] == 5 and any("40 %" in x for x in dits) and "GUSTAVE" in f, "ce que reçoit le moteur, et l'avancement dit", (t, dits)); c = K[-1]; dire(all(o in c for o in ("--sdllm", "--sdvae", "--sdflashattention", "--usecpu")) and "--sdlora" not in c, "options du moteur", c)
M["vram"] = 8; V.creer("x y", 3, "portrait", taille=None, images=5); t = trace()[-1]; dire((t["width"], t["height"], t["frames"]) == (480, 832, 5), "petite carte : plus petite image, en vertical", (t["width"], t["height"])); M["vram"] = 12
d = IM.rangement() + "/phare.png"; os.makedirs(os.path.dirname(d), exist_ok=True); Image.new("RGB", (768, 512), (9, 9, 90)).save(d); dire("dessinées" in leve(V.creer, "x", source=d), "une photo ne se met pas en mouvement"); IM.noter(d, "a lighthouse"); V.creer("a lighthouse", source=d, demande="waves crash", images=5); t = trace()[-1]
dire(base64.b64decode(t["video_start_frame"]) == open(d, "rb").read() and t["prompt"] == "waves crash. a lighthouse" and t["width"] > t["height"], "un dessin, oui : la vidéo part de lui"); dire("nu" in leve(V.creer, "naked people") and "nu" in leve(V.creer, "x", source=d, demande="undress her"), "ni nu ni sexuel")
dire("journal" in leve(V.creer, "BROKEN", images=5), "le moteur ne rend rien : dit clairement"); a = C.Arret(); threading.Timer(2.5, a.arreter).start(); t0 = time.time(); dire("arrêté" in leve(V.creer, "SLOW", images=5, arret=a) and time.time() - t0 < 8, "Arrêter coupe tout de suite", time.time() - t0)
v = V.enregistrer(b"rien", b"RIFFxxxx" * 50, 24, H + "/secours"); dire(v.endswith(".avi") and os.path.exists(v), "conversion impossible : la vidéo n'est pas perdue", v)

# --- la conversation
class E:
    def __init__(s): s.dits, s.res = [], []
    def __getattr__(s, n): return lambda *a: None
    def reponse(s, t): s.dits.append(t)
    def resultat(s, n, r): s.res.append(r)
    def autoriser(s, t): return True
MJ.Majordome.modele = lambda s, c, m, flux=True, **k: '{"action": "discuter"}' if c is MJ.CLASSER else "EN " + str(m[-1]["content"]).split(" : ", 1)[-1] if "Traduis" in str(m) else "Réponse."
class Conv:
    def __init__(s): s.e = E(); s.d = C.Dialogue(s.e, moteur=lambda u="chat": (G.API, "gustave", ""))
    def __call__(s, q): s.e.dits.clear(); s.e.res.clear(); s.d.demander(q); return " ".join(s.e.dits)
G_ = {}; vrai = MJ.Majordome.g_video; MJ.Majordome.g_video = lambda s, description, duree=3, format="paysage": G_.update(q=(description, duree, format)) or "vu"; g = Conv().d.guides[0]
Q = {"Fais une vidéo d'un phare dans la tempête": ("un phare dans la tempête", 3, "paysage"), "crée-moi un clip de 5 secondes d'une caméra rouge qui tourne": ("une caméra rouge qui tourne", 5, "paysage"), "tu peux générer une courte vidéo verticale où un chat saute ?": ("un chat saute", 3, "portrait"), "je voudrais une vidéo": None,
     "Imagine une animation carrée avec des feuilles qui tombent": ("des feuilles qui tombent", 3, "carre"), "fais une vidéo en story de la mer, trois secondes": ("la mer", 3, "portrait")}
r = {}
for q in Q: G_.clear(); g.attente = None; g.g_filmer(q); r[q] = G_.get("q")
dire(r == Q, "les demandes en français", {q: (r[q], Q[q]) for q in Q if r[q] != Q[q]})
NON = ["fais une vidéo avec mes photos de vacances", "convertis la vidéo en mp4", "fais un montage vidéo", "ouvre la vidéo", "crée une vidéo à partir de rush.mov", "donne-moi des idées de vidéo", "fais une vidéo avec les rushes d'hier", "anime une réunion demain", "écris le scénario d'une vidéo", "crée un dossier vidéo", "comment faire une vidéo ?", "fais une copie de la vidéo"]
G_.clear(); r = {q: g.g_filmer(q) for q in NON}; dire(not any(r.values()) and not G_, "ne prend pas ce qui parle d'autre chose", (r, G_)); MJ.Majordome.g_video = vrai
c = Conv(); r = c("Fais une vidéo de 1 seconde d'un phare"); f = c.d.guides[0].dernier["fichiers"][0]; dire("Voilà « un phare »" in r and f.endswith(".mp4") and trace()[-1]["prompt"].startswith("EN un phare") and any(x.startswith("Vidéo créée : ") for x in c.e.res), "« fais une vidéo d'un phare »", r)
c = Conv(); c.d.guides[0].dernier.update(fichiers=[d], geste="image"); r = c("anime-la, les vagues montent"); dire("en mouvement" in r and "vagues" in trace()[-1]["prompt"], "« anime-la » après un dessin", r); p = H + "/vraie.jpg"; Image.new("RGB", (99, 99)).save(p); r = Conv()("anime cette photo\nFichier joint : " + p); dire("pas les photos" in r, "« anime cette photo » : non, et pourquoi", r)
from xiii import distance as D, registre as J
dire(D.genre_de(f) == "video" and J.MONTRE.match("Vidéo créée (par Tour) : " + f).group(1) == f and J.MONTRE.match("Image créée (×2) : /a/b (x2).jpg") and not J.MONTRE.match("Vidéo créée : /etc/passwd"), "elle s'affiche dans la conversation")

# --- demander à un autre PC
M["vram"] = 0; r = Conv()("fais une vidéo d'un phare"); dire("PC plus puissant" in r and "gemini.google.com" in r and "EN un phare" in r and "sans rien payer" in r, "sans carte graphique : ce qui reste possible, et la description prête", r)
b = subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), "--autre", *P], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8"); port = json.loads(b.stdout.readline())["port"]
def dem(o): b.stdin.write(json.dumps(o) + "\n"); b.stdin.flush(); return json.loads(b.stdout.readline())
EM.lier("127.0.0.1", dem("code"), port); EM.relever(True); o = V.chez(); dire(o and o["nom"] == "Tour", "la tour reliée sait en faire", EM.liste()); c = Conv(); r = c("fais une vidéo d'un phare la nuit"); f = c.d.guides[0].dernier["fichiers"][0]; dire("faite par Tour" in r and sonde(f)["codec"] == "h264" and f.startswith(V.rangement().replace(os.sep, "/")) and "phare la nuit" in dem("trace")[-1]["prompt"] and not dem("reste"), "elle la fait, l'envoie, et ne garde rien", r)
dire("nu" in leve(V.demander_a, o, "naked", 3, "paysage") and "Demande illisible" in leve(V.demander_a, o, "x y z", 99, "paysage"), "les mêmes limites là-bas"); a = C.Arret(); threading.Timer(3, a.arreter).start(); t0 = time.time(); dire("arrêté" in leve(V.demander_a, o, "SLOW boat", 1, "paysage", arret=a) and time.time() - t0 < 9, "Arrêter ici arrête là-bas"); time.sleep(3); r = leve(V.demander_a, o, "a boat", 1, "paysage"); dire(r == "", "et la tour est de nouveau libre", r)
dem("ferme"); EM.relever(True); dire(V.chez() is None and "Pas de modèle" in leve(V.demander_a, o, "a boat", 1, "paysage"), "prêt coupé : la porte est fermée"); b.kill(); EM.relever(True); dire(V.chez() is None and "ne répond plus" in leve(V.demander_a, o, "a boat", 1, "paysage"), "PC éteint : dit simplement")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.exit(bool(rates))
