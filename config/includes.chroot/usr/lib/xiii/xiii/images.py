# OS XIII — images créées sur ce PC : moteur KoboldCpp (stable-diffusion.cpp dedans), un seul fichier, qui marche aussi sur les
# processeurs sans AVX2 (ThinkPad T420) et sur toute carte graphique Vulkan. Moteur et modèle se téléchargent à la première image.
# Le moteur ne tourne que pendant le dessin : rien ne reste en mémoire après.
# Application développée par Matthieu Lamotte.
import os, re, json, time, base64, datetime, subprocess, urllib.request
from gi.repository import GLib
from . import gustave as G

PORT = 8014
DOSSIER = os.path.join(G.DOSSIER, "images")
MOTEUR = os.path.join(DOSSIER, "koboldcpp" + (".exe" if G.WINDOWS else "")); FICHIER_MOTEUR = "koboldcpp-linux-x64-nocuda" if not G.WINDOWS else "koboldcpp-nocuda.exe"
# (clé, nom, adresse, taille en Go, étapes, échantillonneur) : SDXS dessine en une étape, DreamShaper LCM en six, plus soigné
MODELES = {"rapide": ("Rapide (SDXS)", "https://huggingface.co/koboldcpp/imgmodel/resolve/main/sdxs-512-tinySDdistilled_Q8_0.gguf", 0.65, 1, "Euler"),
           "soigne": ("Soigné (DreamShaper)", "https://huggingface.co/Lykon/dreamshaper-8-lcm/resolve/main/DreamShaper8_LCM.safetensors", 2.1, 6, "LCM")}
TAILLES = {"carre": (512, 512), "paysage": (768, 512), "portrait": (512, 768)}
REFUS = re.compile(r"\b(nude|naked|nudity|nsfw|porn\w*|topless|erotic\w*|hentai|lingerie|sexual\w*|sexy|undress\w*)\b", re.I)

def choisir():
    k = G.reglage().get("images", "auto"); m = G.materiel()
    return k if k in MODELES else "soigne" if (m["avx2"] and m["ram"] >= 11) or m["vram"] >= 4 else "rapide"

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
    return MOTEUR, modele

def commande(exe, modele, k):
    m = G.materiel(); c = [exe, "--sdmodel", modele, "--host", "127.0.0.1", "--port", str(PORT), "--quiet", "--skiplauncher", "--sdthreads", str(m["coeurs"])]
    c += ["--usevulkan"] if G.vulkan() else ["--usecpu"]
    if not m["avx2"]: c += ["--noavx2"]
    return c + (["--sdvaeauto", "--sdquant", "1"] if k == "soigne" else [])

def creer(description, format="carre", dire=lambda t: None, dossier=None):
    """Dessine l'image et rend son chemin (Images › GUSTAVE)."""
    if REFUS.search(description): raise ValueError("je ne dessine pas d'images de nu ni sexuelles")
    k = choisir(); exe, modele = preparer(k, dire); _n, _u, _g, etapes, ech = MODELES[k]; l, h = TAILLES.get(format, TAILLES["carre"])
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
        q = urllib.request.Request("http://127.0.0.1:%d/sdapi/v1/txt2img" % PORT, json.dumps(corps).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=1800) as r: L = json.load(r).get("images") or []
        if not L or not L[0]: raise OSError("le moteur n'a pas rendu d'image (journal : %s)" % journal)
    finally: G.arreter(pr)
    d = dossier or os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or os.path.expanduser("~"), "GUSTAVE"); os.makedirs(d, exist_ok=True)
    nom = re.sub(r"[^\w]+", " ", description).strip()[:40] or "image"
    f = os.path.join(d, "%s %s.png" % (datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"), nom))
    with open(f, "wb") as s: s.write(base64.b64decode(L[0].split(",")[-1]))
    G.ecrire_etat(image_s=round(time.time() - t0, 1)); return f
