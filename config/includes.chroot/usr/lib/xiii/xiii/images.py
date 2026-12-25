# OS XIII — images créées sur ce PC : moteur KoboldCpp (stable-diffusion.cpp dedans), un seul fichier, qui marche aussi sur les
# processeurs sans AVX2 (ThinkPad T420) et sur toute carte graphique Vulkan. Moteur et modèle se téléchargent à la première image.
# Le moteur ne tourne que pendant le dessin : rien ne reste en mémoire après.
# Application développée par Matthieu Lamotte.
import os, re, json, math, time, base64, struct, hashlib, datetime, subprocess, urllib.request
from gi.repository import GLib
from . import config, gustave as G

PORT = 8014
DOSSIER = os.path.join(G.DOSSIER, "images")
MOTEUR = os.path.join(DOSSIER, "koboldcpp" + (".exe" if G.WINDOWS else "")); FICHIER_MOTEUR = "koboldcpp-linux-x64-nocuda" if not G.WINDOWS else "koboldcpp-nocuda.exe"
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
FORCE = .62                                                             # ce qu'on laisse changer en redessinant : assez pour passer à la nuit, pas assez pour perdre la composition
REFUS = re.compile(r"\b(nude|naked|nudity|nsfw|porn\w*|topless|erotic\w*|hentai|lingerie|sexual\w*|sexy|undress\w*)\b", re.I)

def choisir():
    k = G.reglage().get("images", "auto"); m = G.materiel()
    if k in MODELES and avis(k).startswith("Trop"): k = "auto"
    return k if k in MODELES else "soigne" if (m["avx2"] and m["ram"] >= 11) or m["vram"] >= 4 else "rapide"

def fichiers(k): return [(o, u, os.path.join(DOSSIER, k + "-" + os.path.basename(u))) for o, u in JOINTS.get(k, {}).items()]
def present(k): return os.path.exists(os.path.join(DOSSIER, os.path.basename(MODELES[k][1]))) and all(os.path.exists(f) for _o, _u, f in fichiers(k))
def avis(k):
    m = G.materiel(); go = MODELES[k][2]
    if go < 2.5: return ""
    if m["ram"] < go + 3.5 and m["vram"] < go: return "Trop lourd pour ce PC : il faudrait environ %d Go de mémoire" % round(go + 4)
    return "" if m["vram"] >= min(go, 5.5) else "Plusieurs minutes par image sans carte graphique"

def preparer(k, dire=lambda t: None):
    """Télécharge ce qui manque ; rend (moteur, modèle)."""
    nom, url, go, _e, _s = MODELES[k]; modele = os.path.join(DOSSIER, os.path.basename(url))
    def suivre(quoi): return lambda f, t: dire("Je télécharge %s, une seule fois : %d %%" % (quoi, 100 * f / t if t else 0))
    if not os.path.exists(MOTEUR):
        q = urllib.request.Request("https://api.github.com/repos/LostRuins/koboldcpp/releases/latest", headers={"User-Agent": "OS-XIII-GUSTAVE"})
        try: a = next(x for x in json.load(urllib.request.urlopen(q, timeout=30))["assets"] if x["name"] == FICHIER_MOTEUR)
        except urllib.error.HTTPError: a = {"browser_download_url": "https://github.com/LostRuins/koboldcpp/releases/latest/download/" + FICHIER_MOTEUR}      # API de GitHub saturée
        neuf = MOTEUR + ".neuf"; G.telecharger(a["browser_download_url"], neuf, "image", 0.12, suivre("le moteur d'images"))
        G.verifier(neuf, a.get("digest")); os.chmod(neuf, 0o755); os.replace(neuf, MOTEUR)
    if not os.path.exists(modele): G.telecharger(url, modele, "image", go, suivre("le modèle d'images " + nom))
    for _o, u, f in fichiers(k):
        if not os.path.exists(f): G.telecharger(u, f, "image", 0, suivre("la suite du modèle d'images"))
    return MOTEUR, modele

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

def creer(description, format="carre", dire=lambda t: None, dossier=None, modele=None, source=None, demande=""):
    """Dessine l'image et rend son chemin (Images › GUSTAVE). source : un dessin de GUSTAVE dont on repart, avec ce qu'il faut changer."""
    if source and not dessine(source): raise ValueError("je ne redessine que mes propres images")
    if REFUS.search(description): raise ValueError("je ne dessine pas d'images de nu ni sexuelles")
    k = modele if modele in MODELES else choisir(); k = "soigne" if source and k == "rapide" and G.materiel()["ram"] >= 6.5 else k; exe, modele = preparer(k, dire); _n, _u, _g, etapes, ech = MODELES[k]; T = GRANDES if MODELES[k][2] > 2.5 and G.materiel()["vram"] >= 5 else TAILLES; l, h = _taille(source) if source else T.get(format, T["carre"])
    tmp = os.path.join(DOSSIER, "tmp"); os.makedirs(tmp, exist_ok=True)              # le moteur se déplie ici, pas en mémoire (/tmp)
    journal = os.path.join(DOSSIER, "moteur.log"); t0 = time.time(); dire("Je prépare l'image…")
    pr = subprocess.Popen(commande(exe, modele, k), env=dict(os.environ, TMPDIR=tmp), stdout=open(journal, "w"), stderr=subprocess.STDOUT, preexec_fn=G.avec_parent)
    try:
        while True:
            if pr.poll() is not None: raise OSError("le moteur d'images ne démarre pas (journal : %s)" % journal)
            if time.time() - t0 > 300: raise OSError("le moteur d'images ne répond pas")
            try: urllib.request.urlopen("http://127.0.0.1:%d/sdapi/v1/sd-models" % PORT, timeout=2).read(); break
            except OSError: time.sleep(0.5)
        dire("Je dessine…")
        corps = {"prompt": description, "width": l, "height": h, "steps": etapes, "cfg_scale": 1, "sampler_name": ech, "seed": -1}
        if source:
            with open(source, "rb") as s: im = base64.b64encode(s.read()).decode()
            corps.update({"init_images": [im], "send_as_refimg": 1, "prompt": "Same image, " + demande} if k == "klein" else {"init_images": [im], "denoising_strength": FORCE, "steps": math.ceil(etapes / FORCE)})
        q = urllib.request.Request("http://127.0.0.1:%d/sdapi/v1/%s" % (PORT, "img2img" if source else "txt2img"), json.dumps(corps).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=1800) as r: L = json.load(r).get("images") or []
        if not L or not L[0]: raise OSError("le moteur n'a pas rendu d'image (journal : %s)" % journal)
    finally: G.arreter(pr)
    d = dossier or rangement(); os.makedirs(d, exist_ok=True)
    nom = re.sub(r"[^\w]+", " ", description).strip()[:40] or "image"
    f = os.path.join(d, "%s %s.png" % (datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"), nom))
    with open(f, "wb") as s: s.write(base64.b64decode(L[0].split(",")[-1]))
    noter(f, description); G.ecrire_etat(image_s=round(time.time() - t0, 1)); return f
