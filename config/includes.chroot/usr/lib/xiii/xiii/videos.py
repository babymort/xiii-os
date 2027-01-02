# OS XIII — vidéos créées sur ce PC (GA8) : un texte, ou un dessin de GUSTAVE à mettre en mouvement. Même moteur que les images (KoboldCpp), avec les modèles Wan et LTX.
#   creer(description, duree, format)      rend le chemin d'un .mp4, dans Vidéos › GUSTAVE        creer(…, source=dessin)  met ce dessin en mouvement
#   choisir(image)                         le modèle qui tient sur ce PC, ou « » : il faut une vraie carte graphique
#   preter(), demander_a()                 un PC sans carte graphique demande sa vidéo à un PC relié : le texte part, la vidéo revient, rien n'est gardé là-bas
# Une photo ne se met pas en mouvement : seulement ce que GUSTAVE a dessiné (images.dessine), pour la même raison que la retouche.
# Les modèles se téléchargent à la première vidéo, contrôlés par leur empreinte. Application développée par Matthieu Lamotte.
import base64, http.client, io, json, os, re, select, shutil, subprocess, sys, tempfile, threading, time, datetime
from . import gustave as G, images as IM

_UMT5 = ("--sdllm", "city96/umt5-xxl-encoder-gguf", "umt5-xxl-encoder-Q4_K_M.gguf", 3655145312, "17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40")
_LTX = "unsloth/LTX-2.3-GGUF"
# vram, ram : ce qu'il faut, en Go ; image : sait partir d'un dessin ; pas : le nombre d'images vaut pas × n + 1 ; fichiers : (option du moteur, dépôt, fichier, octets, sha256)
MODELES = {
    "wan-petit": {"nom": "Wan 2.1 1,3B", "dit": "Clips courts, sans le son, à partir d'un texte. Pour une carte de 6 Go.", "licence": "apache-2.0", "vram": 5.5, "ram": 12, "image": False, "etapes": 5, "fps": 16, "pas": 4, "maxi": 5, "shift": 5,
                  "tailles": {"paysage": (832, 480), "portrait": (480, 832), "carre": (624, 624)},
                  "fichiers": [("--sdmodel", "samuelchristlie/Wan2.1-T2V-1.3B-GGUF", "Wan2.1-T2V-1.3B-Q8_0.gguf", 1535768800, "30a44f695b4275a915810120360d6fd26152ec303c2226b5152ec33a93c380e4"), _UMT5,
                               ("--sdvae", "Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/vae/wan_2.1_vae.safetensors", 253815318, "2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b"),
                               ("--sdlora", "Kijai/WanVideo_comfy", "LoRAs/Wan2_1_self_forcing_1_3B/Wan2_1_self_forcing_dmd_1_3B_lora_rank_32_fp16.safetensors", 91233416, "c873cfe2f60d77d6e7fb787ce3ba728e19fbb958f21bf5d5da0ddfe7c37649db")]},
    "wan-5b": {"nom": "Wan 2.2 5B Turbo", "dit": "Plus net, sans le son. Sait aussi mettre un dessin en mouvement. Pour une carte de 8 Go.", "licence": "apache-2.0", "vram": 7.5, "ram": 15, "image": True, "etapes": 4, "fps": 24, "pas": 4, "maxi": 5, "shift": 5,
               "tailles": {"paysage": (1280, 704), "portrait": (704, 1280), "carre": (960, 960)}, "leger": {"paysage": (832, 480), "portrait": (480, 832), "carre": (640, 640)},
               "fichiers": [("--sdmodel", "hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF", "Wan2_2-TI2V-5B-Turbo-Q4_K_M.gguf", 3437927136, "13b3bee8fcafd9f9a3778ed1a0ca973f4a7d152094ea305f8384b0abd7e1ad51"), _UMT5,
                            ("--sdvae", "Comfy-Org/Wan_2.2_ComfyUI_Repackaged", "split_files/vae/wan2.2_vae.safetensors", 1409400960, "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156")]},
    "ltx": {"nom": "LTX 2.3", "dit": "Le plus grand, avec le son. Pour une carte de 16 Go et 32 Go de mémoire. GUSTAVE ne l'a pas encore essayé.", "licence": "ltx-2-community", "vram": 15, "ram": 30, "image": True, "etapes": 8, "fps": 24, "pas": 8, "maxi": 8, "shift": None,
            "tailles": {"paysage": (1216, 704), "portrait": (704, 1216), "carre": (896, 896)},
            "fichiers": [("--sdmodel", _LTX, "distilled-1.1/ltx-2.3-22b-distilled-1.1-Q4_K_S.gguf", 12961578016, "f9e2b72221a9b9bc0a3ade678ddda102b14af7a4f83476b7319e3ec38423cd80"),
                         ("--sdclip1", "unsloth/gemma-3-12b-it-GGUF", "gemma-3-12b-it-Q4_K_S.gguf", 6935333216, "d4d0712f25909254578c9eefddbdf30009e699d0ee8d9d2323689e0d6a925fe4"),
                         ("--sdclip2", _LTX, "text_encoders/ltx-2.3-22b-distilled_embeddings_connectors.safetensors", 2312144712, "c61cbb396e2a8175d8b2da51f0fdac885a4ccd22c9f64dafa5aa2c455dc8a507"),
                         ("--sdvae", _LTX, "vae/ltx-2.3-22b-distilled_video_vae.safetensors", 1452256522, "e68d6d8f8a42942ac9b862cc315beb3bc30805a8876c7ad63ba5bf7a2b8e168a"),
                         ("--sdaudiovae", _LTX, "vae/ltx-2.3-22b-distilled_audio_vae.safetensors", 364853140, "3cd6a6eb8cb28f5ecc12f1f3126952b2a3d2b0b42ad3270e63cefafafe0d9b57")]}}
ORDRE = ("wan-5b", "wan-petit")                                        # LTX, trop gros pour être pris d'office, se choisit dans « Mon GUSTAVE »
_prets = threading.Lock()
class Pas(ValueError):
    """Une phrase à montrer."""

def nom(k): return MODELES[k]["nom"]
def go(k): return round(sum(f[3] for f in MODELES[k]["fichiers"]) / 1e9, 1)
def chemins(k): return [(f, IM.ici(f[2])) for f in MODELES[k]["fichiers"]]
def present(k): return all(os.path.exists(p) for _f, p in chemins(k))
def avis(k):
    m = G.materiel(); x = MODELES[k]
    if m["vram"] < x["vram"]: return "Trop lourd pour ce PC : il faut une carte graphique de %d Go" % round(x["vram"] + .5)
    if m["ram"] < x["ram"]: return "Trop lourd pour ce PC : il faut %d Go de mémoire" % round(x["ram"] + 1)
    return ""
def choisir(image=False):
    """Le modèle à employer ici, ou « ». image : il faut partir d'un dessin."""
    from . import moteurs as MT
    k = G.reglage().get("videos", "auto"); S = MT.sans(); bon = lambda k: k not in S and not avis(k) and (MODELES[k]["image"] or not image)
    return k if k in MODELES and bon(k) else next((k for k in ORDRE if bon(k)), "")
def effacer(k):
    garde = {p for j in MODELES if j != k and present(j) for _f, p in chemins(j)}
    for _f, p in chemins(k):
        if p not in garde and os.path.exists(p): os.remove(p)
def poids(k): return round(sum(os.path.getsize(p) for _f, p in chemins(k) if os.path.exists(p)) / 1e9, 1)

def preparer(k, dire=lambda t: None):
    exe = IM.preparer_moteur(dire); manque = [(f, p) for f, p in chemins(k) if not os.path.exists(p)]; total = sum(f[3] for f, _p in manque); fait = 0
    if total and shutil.disk_usage(os.path.dirname(exe)).free < total * 1.05 + 2e9: raise OSError("place insuffisante : ce modèle demande %.0f Go sur le disque" % (total / 1e9 + 2))
    for (_o, depot, f, n, sha), p in manque:
        def suivre(a, _t, avant=fait): dire("Je télécharge le modèle de vidéo %s, une seule fois : %d %% de %.0f Go" % (nom(k), 100 * (avant + a) / total, total / 1e9))
        G.telecharger("https://huggingface.co/%s/resolve/main/%s" % (depot, f), p + ".verif", "", 0, suivre); dire("Je contrôle le modèle de vidéo"); G.verifier(p + ".verif", "sha256:" + sha); os.replace(p + ".verif", p); fait += n
    return exe

def commande(exe, k):
    m = G.materiel(); gpu = G.vulkan(); c = [exe, "--host", "127.0.0.1", "--port", str(IM.PORT), "--quiet", "--skiplauncher", "--sdthreads", str(m["coeurs"]), "--sdflashattention"]
    for f, p in chemins(k): c += [f[0], p]
    return c + (["--usevulkan", "--sdoffloadcpu"] if gpu else ["--usecpu"]) + ([] if m["avx2"] else ["--noavx2"])        # les poids restent en mémoire vive et passent sur la carte au besoin : le chat garde sa place

def rangement():
    from gi.repository import GLib
    return os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS) or os.path.expanduser("~"), "GUSTAVE")

def creer(description, duree=3, format="paysage", dire=lambda t: None, dossier=None, modele=None, source=None, demande="", arret=None, taille=None, images=0):
    """Fait la vidéo et rend son chemin. taille, images : pour les essais."""
    if IM.REFUS.search(description + " " + demande): raise Pas("je ne fais pas de vidéos de nu ni sexuelles")
    if source and not IM.dessine(source): raise Pas("je ne mets en mouvement que les images que j'ai dessinées")
    k = modele or choisir(bool(source))
    if not k: raise Pas("ce PC n'a pas la carte graphique qu'il faut pour faire une vidéo")
    x = MODELES[k]; exe = preparer(k, dire)
    if arret is not None and arret.is_set(): raise IM.Arrete("arrêté")
    T = x.get("leger") if x.get("leger") and G.materiel()["vram"] < 11 else x["tailles"]
    if source: l, h = IM._taille(source); format = "carre" if .8 < l / h < 1.25 else "paysage" if l > h else "portrait"
    l, h = taille or T.get(format, T["paysage"]); n = images or int(min(max(1, float(duree or 3)), x["maxi"]) * x["fps"] / x["pas"]) * x["pas"] + 1
    corps = {"prompt": demande + ". " + description if source else description, "width": l, "height": h, "steps": x["etapes"], "cfg_scale": 1, "sampler_name": "Euler", "scheduler": "simple", "frames": n, "fps": x["fps"], "video_output_type": 4, "seed": -1, **({"flow_shift": x["shift"]} if x["shift"] else {})}
    if source:
        with open(source, "rb") as s: corps["video_start_frame"] = base64.b64encode(s.read()).decode()
    from . import moteurs
    try: moteurs._demander("")                                       # le spécialiste du chat rend sa place sur la carte
    except OSError: pass
    t0 = time.time(); r = IM.tourner(commande(exe, k), corps, dire=dire, verbe="Je fais la vidéo", delai=3 * 3600, arret=arret)
    if not r.get("animated") or not (r.get("images") or [""])[0]: raise OSError("le moteur n'a pas rendu de vidéo (journal : %s)" % IM.journal())
    d = dossier or rangement(); os.makedirs(d, exist_ok=True); dire("J'enregistre la vidéo")
    base = os.path.join(d, "%s %s" % (datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"), re.sub(r"[^\w]+", " ", demande or description).strip()[:40] or "video"))
    f = enregistrer(base64.b64decode(r["images"][0].split(",")[-1]), base64.b64decode((r.get("extra_data") or "").split(",")[-1]), x["fps"], base, dire); G.ecrire_etat(video_s=round(time.time() - t0)); return f

def _ffmpeg(dire=lambda t: None):
    f = shutil.which("ffmpeg")
    if f: return f
    IM.bibliotheque("imageio_ffmpeg", "imageio-ffmpeg==0.8.2", dire); import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def enregistrer(anime, avi, fps, base, dire=lambda t: None):
    """Le moteur rend un WebP animé, net, et un AVI plus compressé qui porte le son. De là, un .mp4 lisible partout."""
    try:
        exe = _ffmpeg(dire); IM.bibliotheque("PIL", "pillow==13.0.0", dire); from PIL import Image, ImageSequence
        t = tempfile.mkdtemp(prefix="xiii-video-", dir=IM.DOSSIER)
        try:
            son = os.path.join(t, "son.avi"); open(son, "wb").write(avi); im = Image.open(io.BytesIO(anime)); l, h = (x // 2 * 2 for x in im.size)
            pr = subprocess.Popen([exe, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (l, h), "-r", str(fps), "-i", "-", *(["-i", son, "-map", "0:v", "-map", "1:a?", "-c:a", "aac", "-b:a", "192k"] if avi else []), "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", base + ".mp4"],
                                  stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                fin = ecrites = 0
                for i in ImageSequence.Iterator(im):                 # deux images semblables n'en font qu'une, plus longue : on les remet toutes, sinon la vidéo accélère
                    b = i.convert("RGB").crop((0, 0, l, h)).tobytes(); fin += i.info.get("duration") or 1000 / fps; n = max(1, round(fin * fps / 1000) - ecrites); ecrites += n
                    for _ in range(n): pr.stdin.write(b)
                pr.stdin.close()
            except BrokenPipeError: pass
            e = pr.stderr.read().decode(errors="replace"); pr.wait(600)
            if pr.returncode == 0 and os.path.getsize(base + ".mp4") > 1000: return base + ".mp4"
            print("video :", e[-600:], file=sys.stderr)
        finally: shutil.rmtree(t, ignore_errors=True)
    except (OSError, ValueError, ImportError) as e: print("video :", e, file=sys.stderr)
    f = base + (".avi" if avi else ".webp")                         # sans outil de conversion, la vidéo n'est pas perdue
    with open(f, "wb") as o: o.write(avi or anime)
    return f

# --- la demander à un autre PC
def pret_a_preter():
    """Ce PC peut-il faire une vidéo pour un PC relié ? Seulement si le modèle y est déjà : on ne lui fait rien télécharger de loin."""
    k = choisir(); return G.reglage().get("preter", True) is not False and bool(k) and present(k)
def chez():
    """Le PC relié, allumé et libre, qui sait faire une vidéo ; ou None."""
    from . import emprunt as EM
    if G.reglage().get("emprunter", True) is False: return None
    x = next((x for x in EM.liste() if x.get("video") and not x.get("arret") and not x.get("occupe")), None); o = x and next((o for o in EM.sources() if o["id"] == x["id"]), None); return dict(o, nom=x["nom"]) if o else None

def preter(p, nom_, c):
    """Fait la vidéo d'un autre PC et la lui envoie : l'avancement ligne par ligne, puis le fichier. p : la porte (http.server) par où il est venu."""
    from . import accords as A
    from .cerveau import Arret
    t, f = c.get("description"), c.get("format"); duree = c.get("duree")
    if A.arrete(): return p.rendre(409, {"erreur": "Tout est arrêté"})
    if not pret_a_preter(): return p.rendre(503, {"erreur": "Pas de modèle de vidéo ici"})
    if not isinstance(t, str) or not 2 < len(t) <= 800 or f not in ("paysage", "portrait", "carre") or type(duree) not in (int, float) or not 0 < duree < 20: return p.rendre(400, {"erreur": "Demande illisible"})
    if IM.REFUS.search(t): return p.rendre(400, {"erreur": "je ne fais pas de vidéos de nu ni sexuelles"})
    if not _prets.acquire(blocking=False): return p.rendre(429, {"erreur": "Une vidéo est déjà en cours"})
    d = tempfile.mkdtemp(prefix="pretee-", dir=(os.makedirs(IM.DOSSIER, exist_ok=True), IM.DOSSIER)[1]); arret = Arret(); fini = {}
    try:
        A.noter(nom_, "Vidéo faite pour lui", t[:200]); p.close_connection = True; p.request.settimeout(60); p.send_response(200); p.send_header("Content-Type", "application/x-ndjson"); p.send_header("Cache-Control", "no-store"); p.end_headers(); dit = ["Il prépare la vidéo"]
        def faire():
            try: fini["f"] = creer(t, duree, f, dire=lambda x: dit.__setitem__(0, x), dossier=d, arret=arret)
            except Exception as e: fini["e"] = str(e)[:200] or "échec"
        th = threading.Thread(target=faire, daemon=True); th.start(); vu = ""; t0 = 0
        while th.is_alive():
            if dit[0] != vu or time.time() - t0 > 10: vu, t0 = dit[0], time.time(); p.wfile.write(json.dumps({"dit": vu}, ensure_ascii=False).encode() + b"\n"); p.wfile.flush()        # toutes les dix secondes au moins : la liaison reste ouverte, et on sait s'il est parti
            th.join(1)
            if select.select([p.request], [], [], 0)[0]: raise OSError("parti")        # il n'a plus rien à nous dire : c'est qu'il a raccroché
        if "e" in fini: p.wfile.write(json.dumps({"erreur": fini["e"]}, ensure_ascii=False).encode() + b"\n"); return
        with open(fini["f"], "rb") as s: p.wfile.write(json.dumps({"octets": os.path.getsize(fini["f"]), "ext": os.path.splitext(fini["f"])[1]}).encode() + b"\n"); shutil.copyfileobj(s, p.wfile, 1 << 16); p.wfile.flush()
    except (OSError, http.client.HTTPException): arret.arreter()     # il est parti : on arrête de calculer
    finally:
        while "f" not in fini and "e" not in fini and arret.is_set(): time.sleep(.2)
        shutil.rmtree(d, ignore_errors=True); _prets.release()

def demander_a(o, description, duree, format, dire=lambda t: None, arret=None):
    """La vidéo, faite par ce PC relié. Rend son chemin ici."""
    from . import emprunt as EM, ordis
    b = json.dumps({"description": description[:800], "duree": duree, "format": format}).encode(); c = None
    try:
        if o["par"] == "maison": c, _v = EM._maison(o, 6); h = {"Authorization": "Bearer " + o["jeton"]}; chemin = "/video"
        else: c = ordis._connexion(o, 6); c.connect(); h = ordis._entetes(o); chemin = "/api/video"
        if arret is not None: arret.prise = c.sock
        c.sock.settimeout(120); c.request("POST", chemin, b, dict(h, **{"Content-Type": "application/json"})); r = c.getresponse()
        if r.status != 200:
            try: e = json.loads(r.read(4000)).get("erreur")
            except ValueError: e = None
            raise Pas("%s n'a pas pu la faire : %s" % (o["nom"], e or "il ne répond pas comme prévu"))
        while True:
            l = r.readline(4000)
            if not l: raise OSError("coupé")
            x = json.loads(l)
            if x.get("erreur"): raise Pas("%s n'a pas pu la faire : %s" % (o["nom"], str(x["erreur"])[:200]))
            if "octets" in x: break
            dire("%s : %s" % (o["nom"], str(x.get("dit") or "")[:120]))
        n = int(x["octets"]); ext = x.get("ext") if x.get("ext") in (".mp4", ".avi", ".webp") else ".mp4"
        if not 0 < n < 1 << 30: raise Pas("Réponse inattendue de %s" % o["nom"])
        d = rangement(); os.makedirs(d, exist_ok=True); f = os.path.join(d, "%s %s%s" % (datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"), re.sub(r"[^\w]+", " ", description).strip()[:40] or "video", ext))
        with open(f + ".part", "wb") as s:
            while n > 0:
                b = r.read(min(n, 1 << 16))
                if not b: raise OSError("coupé")
                s.write(b); n -= len(b)
        os.replace(f + ".part", f); return f
    except (OSError, http.client.HTTPException, ValueError) as e:
        if isinstance(e, Pas): raise
        if arret is not None and arret.is_set(): raise IM.Arrete("arrêté") from e
        raise OSError("%s ne répond plus" % o["nom"]) from e
    finally: c and c.close()

# --- les outils
def impossible(description, image=False):
    """Ce PC ne peut pas : pourquoi, et ce qui reste possible. Aucune dépense n'est proposée."""
    from . import renfort as RF
    m = G.materiel(); d = "Ce PC %s : je ne peux pas %s ici, il en faut une de %d Go au moins." % ("n'a pas de carte graphique à part" if m["vram"] < 1 else "a une carte graphique de %d Go" % round(m["vram"]), "mettre un dessin en mouvement" if image else "faire de vidéo", 8 if image else 6)
    gem = "gemini" in RF.actives()
    return d + "\n\n- **Un PC plus puissant à la maison** : relie-le dans « PC de la maison », puis fais une première vidéo dessus. Ensuite, je lui passerai tes demandes tout seul.\n- **%s** : l'application Gemini fait des vidéos, dans la limite de %sabonnement Google AI, sans rien payer de plus. Ouvre gemini.google.com et colle ceci :\n\n> %s" % ("Ton compte Gemini" if gem else "Gemini, si tu y es abonné", "ton " if gem else "l'", description)
def _voie(source=False): return choisir(source) or (None if source else chez())
def o_creer(description, duree=3, format="paysage"):
    from . import outils_gustave as O, registre as J
    v = _voie(); format = format if format in ("paysage", "portrait", "carre") else "paysage"
    try: duree = min(8, max(1, float(duree or 3)))
    except (TypeError, ValueError): duree = 3
    if not v: return "Impossible ici. " + impossible(description)
    try: f = creer(description, duree, format, O.DIRE[0], arret=O.ARRET[0]) if isinstance(v, str) else demander_a(v, description, duree, format, O.DIRE[0], O.ARRET[0])
    except (ValueError, OSError) as e: return "Erreur : %s." % str(e).rstrip(".")
    J.trace("cree", [f]); return "Vidéo créée%s : %s" % ("" if isinstance(v, str) else " (par %s)" % re.sub(r"[()]", "", v["nom"]), f)
def o_animer(fichier, mouvement=""):
    from . import outils_gustave as O, registre as J
    f = O.chemin(fichier)
    if not os.path.isfile(f): return "Erreur : le fichier « %s » n'existe pas." % fichier
    if not IM.dessine(f): return "Erreur : je ne mets en mouvement que les images que j'ai dessinées, pas les photos."
    if not choisir(True): return "Impossible ici. " + impossible("%s. %s" % (mouvement or "Subtle natural motion", IM.dessine(f)), True)
    try: v = creer(IM.dessine(f), 3, source=f, demande=mouvement or "subtle natural motion, slow camera push in", dire=O.DIRE[0], arret=O.ARRET[0])
    except (ValueError, OSError) as e: return "Erreur : %s." % str(e).rstrip(".")
    J.trace("cree", [v]); return "Vidéo créée : " + v
