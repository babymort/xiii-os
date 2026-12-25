# OS XIII — Agrandir XIII (upscale) : agrandit photos et vidéos ×2 ou ×4 par IA, hors ligne.
# Moteur : Real-ESRGAN (ncnn-vulkan, le même que celui d'Upscayl), téléchargé au premier usage (~45 Mo) ; il tourne sur
# toute carte graphique Vulkan (Intel, AMD, NVIDIA) et, à défaut, sur le processeur (plus lent). Sans moteur : agrandissement
# classique (Lanczos + netteté), signalé comme tel. Un serveur ComfyUI local (127.0.0.1:8188) est signalé s'il tourne :
# les flux ComfyUI (MMH3 Ultimate Upscale…) restent à lancer depuis ComfyUI, qui demande une carte NVIDIA.
# Les originaux ne bougent pas : « photo (x4).png », « clip (x2).mp4 » à côté.
#   xiii-agrandir [--x2|--x4] [--dessin] FICHIERS…
# Clic droit › Agrandir (Upscale), et Photos XIII › bouton « Agrandir ».
# Avec une carte NVIDIA : moteur « diffusion » KandiSuperRes (ai-forever), plus lent mais qui redessine les détails.
# Application développée par Matthieu Lamotte.
import os, sys, json, glob, shutil, hashlib, subprocess, tempfile, zipfile, urllib.request
from . import config

DOSSIER = os.path.expanduser("~/.local/share/xiii/realesrgan")
DEPOT = "xinntao/Real-ESRGAN"
IMAGES = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic")
VIDEOS = (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mxf", ".mts")
MODELES = {"photo": "realesrgan-x4plus", "dessin": "realesrgan-x4plus-anime", "video": "realesr-animevideov3"}


def moteur():
    b = os.path.join(DOSSIER, "realesrgan-ncnn-vulkan" + (".exe" if os.name == "nt" else ""))
    if os.access(b, os.X_OK): return b
    return shutil.which("realesrgan-ncnn-vulkan") or shutil.which("upscayl-bin")


def installer(progres=lambda t: None):
    """Télécharge Real-ESRGAN ncnn (binaire + modèles) depuis GitHub. amd64 uniquement (pas de version ARM publiée)."""
    if os.name == "nt":                                              # l'application Windows : une version connue, contrôlée à l'octet près
        progres("Téléchargement du moteur d'agrandissement (45 Mo)…"); os.makedirs(DOSSIER, exist_ok=True); z = os.path.join(DOSSIER, "moteur.zip")
        config.telecharger("https://github.com/%s/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip" % DEPOT, z)
        with open(z, "rb") as f: bon = hashlib.file_digest(f, "sha256").hexdigest() == "abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d"
        if bon:
            with zipfile.ZipFile(z) as f: f.extractall(DOSSIER)
        os.remove(z)
        if not bon: raise RuntimeError("le téléchargement est abîmé")
        return moteur()
    if os.uname().machine not in ("x86_64", "amd64"): raise RuntimeError("moteur IA non publié pour ce processeur (%s)" % os.uname().machine)
    progres("Recherche du moteur Real-ESRGAN…")
    req = urllib.request.Request("https://api.github.com/repos/%s/releases?per_page=10" % DEPOT, headers={"User-Agent": "OS-XIII"})
    with urllib.request.urlopen(req, timeout=25) as r: rel = json.load(r)
    a = next((a for v in rel for a in v.get("assets", []) if "ncnn-vulkan" in a["name"] and "ubuntu" in a["name"] and a["name"].endswith(".zip")), None)
    if not a: raise RuntimeError("aucune archive Linux trouvée sur GitHub")
    progres("Téléchargement de %s (%d Mo)…" % (a["name"], a["size"] // 1048576))
    os.makedirs(DOSSIER, exist_ok=True); z = os.path.join(DOSSIER, "moteur.zip")
    config.telecharger(a["browser_download_url"], z)
    with zipfile.ZipFile(z) as f: f.extractall(DOSSIER)
    os.remove(z)
    for p in glob.glob(DOSSIER + "/**/realesrgan-ncnn-vulkan", recursive=True):
        if p != os.path.join(DOSSIER, "realesrgan-ncnn-vulkan"):
            racine = os.path.dirname(p)
            for x in os.listdir(racine): shutil.move(os.path.join(racine, x), os.path.join(DOSSIER, x))
    b = os.path.join(DOSSIER, "realesrgan-ncnn-vulkan"); os.chmod(b, 0o755); return b


# ---------------------------------------------------------------- KandiSuperRes (ai-forever) : diffusion, plus de détails, carte NVIDIA
KANDI = os.path.expanduser("~/.local/share/xiii/kandisuperres")

def nvidia(): return bool(shutil.which("nvidia-smi"))

def kandi_pret(): return os.path.exists(os.path.join(KANDI, "venv/bin/python"))

def kandi_installer(progres=lambda t: None):
    """≈ 10 Go (PyTorch CUDA + modèles), une seule fois."""
    progres("Installation de KandiSuperRes (PyTorch + modèle, plusieurs Go)…")
    os.makedirs(KANDI, exist_ok=True); py = os.path.join(KANDI, "venv/bin/python")
    for c in ([sys.executable, "-m", "venv", os.path.join(KANDI, "venv")],
              [py, "-m", "pip", "install", "-q", "torch", "torchvision"],
              [py, "-m", "pip", "install", "-q", "git+https://github.com/ai-forever/KandiSuperRes.git"]):
        r = subprocess.run(c, capture_output=True, text=True)
        if r.returncode: raise RuntimeError((r.stderr or "installation impossible").strip().splitlines()[-1][:160])

def agrandir_kandi(f, facteur=4):
    dst = destination(f, facteur, ".png")
    code = ("import sys, torch; from PIL import Image; from KandiSuperRes import get_SR_pipeline;"
            "p = get_SR_pipeline(device='cuda', fp16=True, flash=%s, scale=%d); p(Image.open(sys.argv[1]).convert('RGB')).save(sys.argv[2])" % (facteur == 2, facteur))
    r = subprocess.run([os.path.join(KANDI, "venv/bin/python"), "-c", code, f, dst], capture_output=True, text=True, timeout=7200)
    if r.returncode or not os.path.exists(dst): raise RuntimeError((r.stderr or "échec").strip().splitlines()[-1][:160])
    return dst, "ia"


def comfyui():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8188/system_stats", timeout=1): return True
    except Exception: return False


def destination(f, facteur, ext=None):
    base, e = os.path.splitext(f); d = "%s (x%d)%s" % (base, facteur, ext or e); n = 2
    while os.path.exists(d): d = "%s (x%d) %d%s" % (base, facteur, n, ext or e); n += 1
    return d


def _classique(src, dst, facteur):
    from PIL import Image, ImageOps, ImageFilter
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im = im.resize((im.width * facteur, im.height * facteur), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 2))
    im.save(dst)


def _ia(b, src, dst, facteur, modele):
    m = MODELES[modele]
    if facteur == 2 and modele != "video": m = "realesr-animevideov3"       # seul modèle ×2 natif livré
    r = subprocess.run([b, "-i", src, "-o", dst, "-s", str(facteur), "-n", m, "-f", os.path.splitext(dst)[1].lstrip(".") or "png"],
                       capture_output=True, text=True, timeout=7200, cwd=os.path.dirname(b))
    if r.returncode != 0 or not os.path.exists(dst): raise RuntimeError((r.stderr or "échec du moteur IA").strip().splitlines()[-1])


def agrandir_image(f, facteur=4, modele="photo", ia=True):
    """Renvoie (chemin, 'ia' | 'classique')."""
    dst = destination(f, facteur, ".png" if not f.lower().endswith((".jpg", ".jpeg", ".webp")) else None)
    b = moteur() if ia else None
    if b:
        try: _ia(b, f, dst, facteur, modele); return dst, "ia"
        except Exception as e: print("Agrandir une image : IA impossible (%s), agrandissement classique" % e, file=sys.stderr)
    _classique(f, dst, facteur); return dst, "classique"


def agrandir_video(f, facteur=2, progres=lambda x: None, ia=True):
    dst = destination(f, facteur, ".mp4"); b = moteur() if ia else None
    if not b:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", "scale=iw*%d:ih*%d:flags=lanczos" % (facteur, facteur),
                        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-c:a", "copy", dst], check=True, timeout=86400)
        return dst, "classique"
    t = tempfile.mkdtemp(prefix="xiii-agrandir-"); i, o = os.path.join(t, "in"), os.path.join(t, "out"); os.makedirs(i); os.makedirs(o)
    try:
        fps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", f],
                             capture_output=True, text=True).stdout.strip() or "25"
        subprocess.run(["ffmpeg", "-v", "error", "-i", f, os.path.join(i, "%08d.png")], check=True); progres(.1)
        _ia(b, i, o, facteur, "video"); progres(.85)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", fps, "-i", os.path.join(o, "%08d.png"), "-i", f, "-map", "0:v", "-map", "1:a?",
                        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "copy", dst], check=True)
        return dst, "ia"
    finally: shutil.rmtree(t, ignore_errors=True)


def agrandir(f, facteur=4, modele="photo", progres=lambda x: None):
    if modele == "kandi" and not f.lower().endswith(VIDEOS): return agrandir_kandi(f, facteur)
    if f.lower().endswith(VIDEOS): return agrandir_video(f, facteur, progres)
    return agrandir_image(f, facteur, modele)


def main():
    a = sys.argv[1:]; facteur = 2 if "--x2" in a else 4; modele = "dessin" if "--dessin" in a else "photo"
    F = [x for x in a if not x.startswith("--")]
    F = [urllib.request.url2pathname(x[7:]) if x.startswith("file://") else x for x in F]
    if "--cli" in a:
        for f in F: print(*agrandir(f, facteur, modele))
        return
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, GLib, Gio
    from .ui import boite, label, bouton, ico
    from .appli import preparer
    from . import systeme as S

    class App(Gtk.Application):
        def __init__(s): super().__init__(application_id="fr.xiii.agrandir", flags=Gio.ApplicationFlags.NON_UNIQUE)
        def do_activate(s):
            preparer()
            w = Gtk.ApplicationWindow(application=s, title="Agrandir une image", default_width=560); s.w = w
            v = boite(True, 12, margin_top=20, margin_bottom=16, margin_start=24, margin_end=24); w.set_child(v)
            h = boite(False, 12); h.append(ico("image-up", 28, "c")); h.append(label("Agrandir une image", "page-titre", hexpand=True)); v.append(h)
            v.append(label("%d fichier(s) : %s" % (len(F), ", ".join(os.path.basename(f) for f in F[:4]) + ("…" if len(F) > 4 else "")), "attenue", wrap=True))
            s.fa = Gtk.DropDown.new_from_strings(["×2", "×4"]); s.fa.set_selected(0 if facteur == 2 else 1)
            s.modeles = ["photo", "dessin"] + (["kandi"] if nvidia() else [])
            s.mo = Gtk.DropDown.new_from_strings(["Photo (réaliste)", "Dessin, logo, animation"] + (["Diffusion KandiSuperRes : plus de détails (NVIDIA)"] if nvidia() else []))
            s.mo.set_selected(1 if modele == "dessin" else 0)
            r = boite(False, 8); r.append(label("Taille", hexpand=True)); r.append(s.fa); v.append(r)
            r = boite(False, 8); r.append(label("Type d'image", hexpand=True)); r.append(s.mo); v.append(r)
            m = moteur()
            s.info = label("Moteur IA : Real-ESRGAN prêt." if m else "Moteur IA pas encore installé : il sera téléchargé (~45 Mo) au premier agrandissement.", "petit", "attenue", wrap=True); v.append(s.info)
            if comfyui(): v.append(label("ComfyUI tourne sur ce PC : vos flux (MMH3 Ultimate Upscale…) restent disponibles dans ComfyUI.", "petit", "attenue", wrap=True))
            if any(f.lower().endswith(VIDEOS) for f in F): v.append(label("Vidéo : image par image, compter plusieurs minutes par minute de film sans carte graphique dédiée.", "petit", "attenue", wrap=True))
            s.pb = Gtk.ProgressBar(); v.append(s.pb); s.etat = label("", "attenue", wrap=True); v.append(s.etat)
            r = boite(False, 8, halign=Gtk.Align.END); v.append(r)
            r.append(bouton("Ouvrir Upscayl", "external-link", "plat", tip="Upscayl (même moteur, plus de modèles) — installé au premier clic", rappel=lambda: S.detacher(["xiii-pack", "upscayl"] + F)))
            r.append(bouton("Fermer", None, "fantome", rappel=w.close)); s.go = bouton("Agrandir", "image-up", "pilule", rappel=s.lancer); r.append(s.go)
            w.present()

        def lancer(s):
            fa = 2 if s.fa.get_selected() == 0 else 4; mo = s.modeles[s.mo.get_selected()]; s.go.set_sensitive(False)
            def tache():
                if mo == "kandi" and not kandi_pret(): kandi_installer(lambda t: GLib.idle_add(s.etat.set_text, t))
                if mo != "kandi" and not moteur():
                    try: installer(lambda t: GLib.idle_add(s.etat.set_text, t))
                    except Exception as e: GLib.idle_add(s.etat.set_text, "Moteur IA indisponible (%s) : agrandissement classique." % e)
                faits, modes = [], set()
                for n, f in enumerate(F):
                    GLib.idle_add(s.etat.set_text, "Agrandissement de %s…" % os.path.basename(f))
                    d, md = agrandir(f, fa, mo, lambda x, n=n: GLib.idle_add(s.pb.set_fraction, (n + x) / len(F)))
                    faits.append(d); modes.add(md); GLib.idle_add(s.pb.set_fraction, (n + 1) / len(F))
                return faits, modes
            def fini(r):
                s.go.set_sensitive(True)
                if isinstance(r, Exception): s.etat.set_text("Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic." % r); return
                faits, modes = r
                s.etat.set_text("%d fichier(s) agrandi(s)%s, à côté des originaux." % (len(faits), " par IA" if modes == {"ia"} else " (classique, sans IA)" if modes == {"classique"} else ""))
                subprocess.Popen(["notify-send", "-a", "Agrandir une image", "-i", "emblem-default", "Agrandissement terminé", os.path.basename(faits[-1])], stderr=subprocess.DEVNULL)
            S.en_fond(tache, fini)
    sys.exit(App().run(sys.argv[:1]))
