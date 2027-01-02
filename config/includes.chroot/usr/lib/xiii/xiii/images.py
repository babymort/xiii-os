# OS XIII — images créées sur ce PC : moteur KoboldCpp (stable-diffusion.cpp dedans), un seul fichier, qui marche aussi sur les
# processeurs sans AVX2 (ThinkPad T420) et sur toute carte graphique Vulkan. Moteur et modèle se téléchargent à la première image.
# Le moteur ne tourne que pendant le dessin : rien ne reste en mémoire après.
# Application développée par Matthieu Lamotte.
import os, re, sys, json, math, time, base64, fcntl, struct, hashlib, datetime, threading, subprocess, urllib.request
from gi.repository import GLib
from . import config, gustave as G

PORT = 8014
DOSSIER = os.path.join(G.DOSSIER, "images")
MOTEUR = os.path.join(DOSSIER, "koboldcpp" + (".exe" if G.WINDOWS else "")); FICHIER_MOTEUR = "koboldcpp-nocuda.exe" if G.WINDOWS else "koboldcpp-mac-arm64" if sys.platform == "darwin" else "koboldcpp-linux-x64-nocuda"
SANS_IMAGES = not G.WINDOWS and G.ARM != (sys.platform == "darwin")          # Mac Intel, Raspberry Pi : ce moteur n'existe pas pour eux
_K = "https://huggingface.co/koboldcpp/imgmodel/resolve/main/"
# (clé, nom, adresse, taille en Go, étapes, échantillonneur) : SDXS dessine en une étape, DreamShaper LCM en six, plus soigné
MODELES = {"rapide": ("Rapide (SDXS)", "https://huggingface.co/koboldcpp/imgmodel/resolve/main/sdxs-512-tinySDdistilled_Q8_0.gguf", 0.65, 1, "Euler"),
           "soigne": ("Soigné (DreamShaper)", "https://huggingface.co/Lykon/dreamshaper-8-lcm/resolve/main/DreamShaper8_LCM.safetensors", 2.1, 6, "LCM"),
           "xl": ("DreamShaper XL", _K + "dreamshaperXL_v2_q4_k.gguf", 2.8, 6, "Euler a"),
           "klein": ("FLUX.2 klein 4B", _K + "flux2klein4b/flux-2-klein-4b-Q4_0.gguf", 5.3, 4, "Euler"),
           "zimage": ("Z-Image Turbo", _K + "z-image/z_image_turbo-Q4_0.gguf", 6.4, 8, "Euler")}
# fichiers à joindre : ce qui comprend la phrase, et ce qui rend l'image
JOINTS = {"klein": {"--sdclip1": _K + "flux2klein4b/Qwen3-4B-Q4_K_M.gguf", "--sdvae": _K + "flux2klein4b/flux2vae.safetensors"}, "zimage": {"--sdclip1": _K + "z-image/Qwen3-4B-Instruct-2507-Q4_K_S.gguf", "--sdvae": _K + "z-image/flux1vae.safetensors"}}
DITS = {"rapide": "Une image en une étape. Suit la demande de loin.", "soigne": "Illustrations et portraits, sur presque tous les PC.", "xl": "Plus détaillé, pour une carte graphique de 6 Go.", "klein": "Suit bien la demande, sait écrire des mots courts. Pour une carte de 8 Go.", "zimage": "Le plus réaliste, écrit du texte dans l'image. Pour une carte de 8 Go."}
LICENCES = {"rapide": "openrail++", "soigne": "creativeml-openrail-m", "xl": "openrail++", "klein": "apache-2.0", "zimage": "apache-2.0"}
GRANDES = {"carre": (1024, 1024), "paysage": (1216, 832), "portrait": (832, 1216)}        # ceux-là dessinent mal en petit
TAILLES = {"carre": (512, 512), "paysage": (768, 512), "portrait": (512, 768)}
FORCE = .72                                                             # ce qu'on laisse changer en redessinant : assez pour passer à la nuit, pas assez pour perdre la composition
REFUS = re.compile(r"\b(nude|naked|nudity|nsfw|porn\w*|topless|erotic\w*|hentai|lingerie|sexual\w*|sexy|undress\w*)\b", re.I)

_NU = re.compile(r"\b(?:nue?s?|nudite|denude\w*|deshabill\w*|seins?|topless|porno\w*|erotique\w*|sexuel\w*|sexy|lingerie|hentai)\b")
def refus(t):
    """La phrase à dire si cette image ne se fait pas, sinon « ». La même règle ici et chez les autres IA, quels que soient les réglages."""
    from .francais import plat
    return "Je ne crée pas d'images de nu ni sexuelles" if REFUS.search(t) or _NU.search(re.sub(r"\b(?:pieds?|mains?|oeil|arbres?|murs?) nue?s?\b", " ", plat(t))) else ""

def choisir():
    """Le modèle de dessin à employer. Décoché dans cette conversation : un autre de ceux qui sont là, ou un refus clair."""
    from . import moteurs as MT
    k = _choisir(); S = MT.sans()
    if k not in S: return k
    x = next((j for j in MODELES if j not in S and present(j)), "")
    if not x: raise ValueError("le modèle qui dessine est décoché dans cette conversation : recoche-le avec le bouton des IA, au-dessus de la zone de saisie")
    return x
def _choisir():
    k = G.reglage().get("images", "auto"); m = G.materiel()
    if k in MODELES and avis(k).startswith("Trop"): k = "auto"
    return k if k in MODELES else "soigne" if (m["avx2"] and m["ram"] >= 11) or m["vram"] >= 4 else "rapide"

def nom(k): return MODELES[k][0]
def go(k): return MODELES[k][2]
def ici(u):
    """Un fichier de modèle, dans le dossier choisi par la personne (emplacements.py)."""
    return G.lieu("images", os.path.basename(u))
def fichiers(k): return [(o, u, ici(k + "-" + os.path.basename(u))) for o, u in JOINTS.get(k, {}).items()]
def present(k): return os.path.exists(ici(MODELES[k][1])) and all(os.path.exists(f) for _o, _u, f in fichiers(k))
def poids(k): return round(sum(os.path.getsize(f) for f in [ici(MODELES[k][1])] + [f for _o, _u, f in fichiers(k)] if os.path.exists(f)) / 1e9, 1)
def effacer(k): [os.remove(f) for f in [ici(MODELES[k][1])] + [f for _o, _u, f in fichiers(k)] if os.path.exists(f)]
def avis(k):
    m = G.materiel(); go = MODELES[k][2]
    if go < 2.5: return ""
    if m["ram"] < go + 3.5 and m["vram"] < go: return "Trop lourd pour ce PC : il faudrait environ %d Go de mémoire" % round(go + 4)
    return "" if m["vram"] >= min(go, 5.5) else "Plusieurs minutes par image sans carte graphique"

class Arrete(OSError):
    """La personne a appuyé sur Arrêter."""
def bibliotheque(module, paquet, dire=lambda t: None):
    """Une bibliothèque Python livrée avec OS XIII. Sous Windows, elle se pose toute seule au premier usage."""
    import importlib
    try: importlib.import_module(module); return
    except ImportError: pass
    d = os.path.join(os.environ.get("GUSTAVE_DOSSIER") or "", "bibliotheques")
    if not os.environ.get("GUSTAVE_DOSSIER"): raise OSError("il manque la bibliothèque %s" % module)
    dire("Je prépare un outil, une seule fois"); exe = os.path.join(os.path.dirname(sys.executable), "python.exe")
    r = subprocess.run([exe if os.path.exists(exe) else sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-input", "--only-binary", ":all:", "--no-deps", "--target", d, paquet], capture_output=True, text=True, timeout=900)
    if d not in sys.path: sys.path.append(d)
    importlib.invalidate_caches()
    try: importlib.import_module(module)
    except ImportError: print("pip :", r.stderr[-400:], file=sys.stderr); raise OSError("un outil n'a pas pu être téléchargé. Ce PC est-il connecté ?") from None

def preparer_moteur(dire=lambda t: None):
    if not os.path.exists(MOTEUR):
        if SANS_IMAGES: raise OSError("le moteur d'images n'existe pas pour ce processeur. Relie un autre PC de la maison, ou demande l'image à une IA en ligne")
        q = urllib.request.Request("https://api.github.com/repos/LostRuins/koboldcpp/releases/latest", headers={"User-Agent": "OS-XIII-GUSTAVE"})
        try: a = next(x for x in json.load(urllib.request.urlopen(q, timeout=30))["assets"] if x["name"] == FICHIER_MOTEUR)
        except urllib.error.HTTPError: a = {"browser_download_url": "https://github.com/LostRuins/koboldcpp/releases/latest/download/" + FICHIER_MOTEUR}      # API de GitHub saturée
        neuf = MOTEUR + ".neuf"; G.telecharger(a["browser_download_url"], neuf, "image", 0.12, lambda f, t: dire("Je télécharge le moteur d'images, une seule fois : %d %%" % (100 * f / t if t else 0)))
        G.verifier(neuf, a.get("digest")); os.chmod(neuf, 0o755); os.replace(neuf, MOTEUR)
    return MOTEUR

def preparer(k, dire=lambda t: None):
    """Télécharge ce qui manque ; rend (moteur, modèle)."""
    nom_, url, go_, _e, _s = MODELES[k]; modele = ici(url); preparer_moteur(dire)
    def suivre(quoi): return lambda f, t: dire("Je télécharge %s, une seule fois : %d %%" % (quoi, 100 * f / t if t else 0))
    if not os.path.exists(modele): G.telecharger(url, modele, "image", go_, suivre("le modèle d'images " + nom_))
    for _o, u, f in fichiers(k):
        if not os.path.exists(f): G.telecharger(u, f, "image", 0, suivre("la suite du modèle d'images"))
    return MOTEUR, modele

def journal(): return os.path.join(DOSSIER, "moteur.log")
def tourner(cmd, corps, chemin="txt2img", dire=lambda t: None, verbe="Je dessine", delai=1800, arret=None):
    """Démarre le moteur, lui passe une demande, dit où il en est, l'arrête. Un seul à la fois sur ce PC. Lève Arrete si la personne arrête."""
    tmp = os.path.join(DOSSIER, "tmp"); os.makedirs(tmp, exist_ok=True)              # le moteur se déplie ici, pas en mémoire (/tmp)
    stop = lambda: arret is not None and arret.is_set(); base = "http://127.0.0.1:%d/sdapi/v1/" % PORT; pr = None
    with open(os.path.join(DOSSIER, ".moteur"), "a") as v:
        while True:
            try: fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB); break
            except OSError: dire("Une autre création est en cours, j'attends mon tour"); time.sleep(1)
            if stop(): raise Arrete("arrêté")
        try:
            t0 = time.time(); dire("Je prépare le moteur"); pr = subprocess.Popen(cmd, env=dict(os.environ, TMPDIR=tmp), stdout=open(journal(), "w"), stderr=subprocess.STDOUT, preexec_fn=G.avec_parent)
            while True:
                if stop(): raise Arrete("arrêté")
                if pr.poll() is not None: raise OSError("le moteur d'images ne démarre pas (journal : %s)" % journal())
                if time.time() - t0 > 600: raise OSError("le moteur d'images ne répond pas")
                try: urllib.request.urlopen(base + "sd-models", timeout=2).read(); break
                except OSError: time.sleep(0.5)
            dire(verbe); cle = os.urandom(6).hex(); fini = {}
            def demander():
                q = urllib.request.Request(base + chemin, json.dumps(dict(corps, genkey=cle)).encode(), {"Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(q, timeout=delai) as r: fini["r"] = json.load(r)
                except Exception as e: fini["e"] = e
            th = threading.Thread(target=demander, daemon=True); th.start(); vu = 0
            while th.is_alive():
                th.join(.25)
                if stop(): raise Arrete("arrêté")
                if time.time() - vu < 2 or not th.is_alive(): continue
                vu = time.time()
                try: a = json.load(urllib.request.urlopen(base + "progress?genkey=" + cle, timeout=3)).get("progress") or 0
                except (OSError, ValueError, AttributeError): continue
                if 0 < a < 1: dire("%s : %d %%" % (verbe, 100 * a))
            if "e" in fini: raise OSError("le moteur d'images s'est arrêté en route (journal : %s)" % journal()) from fini["e"]
            return fini["r"] if isinstance(fini["r"], dict) else {}
        finally: pr and G.arreter(pr)

def commande(exe, modele, k):
    m = G.materiel(); c = [exe, "--sdmodel", modele, "--host", "127.0.0.1", "--port", str(PORT), "--quiet", "--skiplauncher", "--sdthreads", str(m["coeurs"])]
    c += ["--usevulkan"] if G.vulkan() else ["--usecpu"]
    if not m["avx2"]: c += ["--noavx2"]
    for o, _u, f in fichiers(k): c += [o, f]
    return c + (["--sdvaeauto", "--sdquant", "1"] if k == "soigne" else ["--sdflashattention"] if k in JOINTS else [])

def rangement(): return os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or os.path.expanduser("~"), "GUSTAVE")
# --- ce que GUSTAVE a dessiné lui-même : empreinte du fichier → description. Lui seul peut être redessiné (atelier_image.py)
def _f_dessins(): return os.path.join(DOSSIER, "dessins.json")
def _dessins():
    try: return json.load(open(_f_dessins(), encoding="utf-8"))
    except (OSError, ValueError): return {}
def _empreinte(f):
    with open(f, "rb") as o: return hashlib.file_digest(o, "sha256").hexdigest()
def dessine(f):
    """La description de cette image si GUSTAVE l'a dessinée, sinon « »."""
    try: return str(_dessins().get(_empreinte(f)) or "")
    except OSError: return ""
def noter(f, description): d = _dessins(); d[_empreinte(f)] = description[:600]; os.makedirs(DOSSIER, exist_ok=True); config.ecrire_json(_f_dessins(), dict(list(d.items())[-2000:]), 0o600, ensure_ascii=False)
def _taille(f):
    """Largeur et hauteur d'un PNG, au multiple de 64 voulu par les modèles, 1216 au plus."""
    with open(f, "rb") as o: b = o.read(24)
    if b[:8] != b"\x89PNG\r\n\x1a\n": raise ValueError("ce dessin n'est plus au format d'origine")
    l, h = struct.unpack("!2I", b[16:24]); k = min(1, 1216 / max(l, h)); return tuple(max(256, round(x * k / 64) * 64) for x in (l, h))

def ranger(f, demande, dossier=None):
    """Copie une image créée par une autre IA dans Images › GUSTAVE. Elle n'est pas notée comme un dessin d'ici : seul son auteur la redessine."""
    import shutil
    d = dossier or rangement(); os.makedirs(d, exist_ok=True); e = os.path.splitext(f)[1].lower(); nom_ = re.sub(r"[^\w]+", " ", demande).strip()[:40] or "image"
    p = os.path.join(d, "%s %s%s" % (datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"), nom_, e)); k = 2
    while os.path.exists(p): p = os.path.join(d, "%s %s (%d)%s" % (datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"), nom_, k, e)); k += 1
    shutil.copyfile(f, p); return p

def creer(description, format="carre", dire=lambda t: None, dossier=None, modele=None, source=None, demande="", arret=None):
    """Dessine l'image et rend son chemin (Images › GUSTAVE). source : un dessin de GUSTAVE dont on repart, avec ce qu'il faut changer."""
    if source and not dessine(source): raise ValueError("je ne redessine que mes propres images")
    if REFUS.search(description): raise ValueError("je ne dessine pas d'images de nu ni sexuelles")
    k = modele if modele in MODELES else choisir(); k = "soigne" if source and k == "rapide" and G.materiel()["ram"] >= 6.5 else k; exe, modele = preparer(k, dire); _n, _u, _g, etapes, ech = MODELES[k]; T = GRANDES if MODELES[k][2] > 2.5 and G.materiel()["vram"] >= 5 else TAILLES; l, h = _taille(source) if source else T.get(format, T["carre"])
    t0 = time.time(); corps = {"prompt": description, "width": l, "height": h, "steps": etapes, "cfg_scale": 1, "sampler_name": ech, "seed": -1}
    if source:
        with open(source, "rb") as s: im = base64.b64encode(s.read()).decode()
        corps.update({"init_images": [im], "send_as_refimg": 1, "prompt": "Same image, " + demande} if k == "klein" else {"init_images": [im], "denoising_strength": FORCE, "steps": math.ceil(etapes / FORCE)})
    L = tourner(commande(exe, modele, k), corps, "img2img" if source else "txt2img", dire, arret=arret).get("images") or []
    if not L or not L[0]: raise OSError("le moteur n'a pas rendu d'image (journal : %s)" % journal())
    d = dossier or rangement(); os.makedirs(d, exist_ok=True)
    nom = re.sub(r"[^\w]+", " ", description).strip()[:40] or "image"
    f = os.path.join(d, "%s %s.png" % (datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"), nom))
    with open(f, "wb") as s: s.write(base64.b64decode(L[0].split(",")[-1]))
    noter(f, description); G.ecrire_etat(image_s=round(time.time() - t0, 1)); return f

def avant_de(p):
    """L'image d'avant, pour le curseur « avant, après » (NV5) : la photo d'origine d'une retouche, ou la capture précédente du même appareil dans un projet. « » sinon."""
    d, n = os.path.split(p); m = re.match(r"(.+) \((?:retouchée|x\d|modifiée)\)(?: \d+)?(\.\w+)$", n)
    try:
        if m: return next((q for e in (m.group(2), ".jpg", ".jpeg", ".png", ".webp") for q in (os.path.join(d, m.group(1) + e),) if os.path.exists(q)), "")
        m = re.fullmatch(r"\d{8}-\d{6}-([\w-]+)\.png", n)
        if not m or os.path.basename(d) != "captures": return ""
        L = sorted(x for x in os.listdir(d) if re.fullmatch(r"\d{8}-\d{6}-%s\.png" % re.escape(m.group(1)), x) and x < n); return os.path.join(d, L[-1]) if L else ""
    except OSError: return ""
