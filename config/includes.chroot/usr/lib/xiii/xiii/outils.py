# OS XIII — petits outils du quotidien (comme PowerToys et macOS) :
#   xiii-outil pipette      prendre une couleur à l'écran (Super + Maj + P) : code HEX copié, RGB et HSL en notification
#   xiii-outil pip [FICHIER|URL] vidéo en vignette flottante, toujours au premier plan (Super + Maj + V)
#   xiii-outil extraits     remplacement de texte : abréviation → texte saisi (Super + Maj + E)
#   xiii-outil redimensionner [--largeur N] [--format jpg|png|garder] FICHIERS…   redimensionner des images en lot
# Application développée par Matthieu Lamotte.
import os, sys, subprocess, shutil, colorsys


def notifier(titre, corps="", icone="dialog-information"):
    subprocess.run(["notify-send", "-a", "OS XIII", "-i", icone, titre, corps], capture_output=True)


# --------------------------------------------------------------------------------------------- pipette
def lire_ppm(d):
    """Premier pixel d'une image PPM (P6) renvoyée par grim."""
    parts, i = [], 0
    while len(parts) < 4:
        while d[i:i + 1].isspace(): i += 1
        if d[i:i + 1] == b"#":
            while d[i:i + 1] not in (b"\n", b""): i += 1
            continue
        j = i
        while not d[j:j + 1].isspace(): j += 1
        parts.append(d[i:j]); i = j
    i += 1
    return d[i], d[i + 1], d[i + 2]


def pipette():
    try:
        pt = subprocess.run(["slurp", "-p"], capture_output=True, text=True, timeout=120).stdout.strip()
    except Exception:
        return 1
    if not pt: return 1
    xy = pt.split()[0]
    img = subprocess.run(["grim", "-g", "%s 1x1" % xy, "-t", "ppm", "-"], capture_output=True).stdout
    if not img.startswith(b"P6"): notifier("Pipette", "Impossible de lire la couleur à l'écran", "dialog-error"); return 1
    r, g, b = lire_ppm(img)
    hx = "#%02x%02x%02x" % (r, g, b)
    h, l, s_ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    subprocess.run(["wl-copy", hx], capture_output=True)
    hist = os.path.expanduser("~/.local/share/xiii/pipette.txt")
    try:
        os.makedirs(os.path.dirname(hist), exist_ok=True)
        L = [x for x in open(hist).read().split() if x != hx][:19] if os.path.exists(hist) else []
        open(hist, "w").write("\n".join([hx] + L) + "\n")
    except OSError:
        pass
    notifier("Couleur copiée : %s" % hx.upper(), "rgb(%d, %d, %d) · hsl(%d, %d %%, %d %%)\nCollez avec Ctrl + V (20 dernières dans ~/.local/share/xiii/pipette.txt)"
             % (r, g, b, round(h * 360), round(s_ * 100), round(l * 100)), "color-select")
    print(hx); return 0


# --------------------------------------------------------------------------------------------- remplacement de texte
EXTRAITS_DEFAUT = [{"a": "date", "t": "{date}"}, {"a": "heure", "t": "{heure}"}, {"a": "merci", "t": "Merci beaucoup, bonne journée !"},
                   {"a": "adr", "t": "(votre adresse postale — à régler dans Paramètres › Clavier)"}]


def developper(t):
    """Champs dynamiques : {date} {heure} {jour} {presse} (le texte copié)."""
    import datetime
    n = datetime.datetime.now()
    J = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    M = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    rep = {"{date}": n.strftime("%d/%m/%Y"), "{heure}": n.strftime("%H:%M"), "{jour}": "%s %d %s %d" % (J[n.weekday()], n.day, M[n.month - 1], n.year)}
    for k, v in rep.items(): t = t.replace(k, v)
    if "{presse}" in t: t = t.replace("{presse}", subprocess.run(["wl-paste", "--no-newline"], capture_output=True, text=True).stdout)
    return t


def extraits():
    """Remplacement de texte (Super + Maj + E) : on tape l'abréviation dans la liste, Entrée, le texte est saisi là où était le curseur."""
    import json
    try: L = json.load(open(os.path.expanduser("~/.config/xiii/reglages.json"))).get("extraits") or EXTRAITS_DEFAUT
    except Exception: L = EXTRAITS_DEFAUT
    lignes = ["%s  —  %s" % (e["a"], e["t"].replace("\n", " ")[:60]) for e in L]
    r = subprocess.run(["fuzzel", "--dmenu", "--prompt", "Texte › ", "--width", "60", "--lines", str(min(12, len(lignes)))],
                       input="\n".join(lignes), capture_output=True, text=True).stdout.strip()
    if not r: return 1
    cle = r.split("  —  ")[0]
    e = next((x for x in L if x["a"] == cle), None)
    t = developper(e["t"]) if e else r
    import time; time.sleep(0.25)                       # le temps que la liste se ferme et rende le clavier à l'appli
    subprocess.run(["wtype", t]); return 0


def regle():
    """Mesure une zone de l'écran : on trace un rectangle, ses dimensions s'affichent puis sont copiées."""
    r = subprocess.run(["slurp", "-d", "-b", "1a1a1a55", "-c", "f0b378", "-w", "2", "-f", "%x %y %w %h"], capture_output=True, text=True)
    if r.returncode: return 0
    from math import gcd, hypot
    x, y, l, h = map(int, r.stdout.split()); g = gcd(l, h) or 1; t = "%d × %d px" % (l, h)
    subprocess.run(["wl-copy", "%dx%d" % (l, h)]); notifier(t, "%sdiagonale %d px, coin haut gauche %d, %d. Dimensions copiées." % ("rapport %d:%d, " % (l // g, h // g) if l // g < 100 else "", hypot(l, h), x, y), "accessories-calculator"); return 0


def pip(cible=None):
    """Vignette vidéo flottante (image dans l'image) : un fichier, ou l'adresse copiée (YouTube… si yt-dlp est là)."""
    cible = cible or subprocess.run(["wl-paste", "--no-newline"], capture_output=True, text=True).stdout.strip()
    if not cible or not (os.path.exists(cible) or cible.startswith(("http://", "https://"))):
        notifier("Vignette vidéo", "Copiez l'adresse d'une vidéo, ou faites clic droit › Lire en vignette dans Fichiers", "picture-in-picture"); return 1
    if not shutil.which("mpv"): notifier("Vignette vidéo", "Le lecteur mpv n'est pas installé", "dialog-error"); return 1
    nom = os.path.basename(cible) if os.path.exists(cible) else cible.split("//", 1)[-1][:50]
    subprocess.Popen(["mpv", "--force-window=immediate", "--autofit=480x270", "--keep-open=no", "--no-border",
                      "--title=Vignette XIII — " + nom, "--wayland-app-id=fr.xiii.vignette", cible],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return 0


# --------------------------------------------------------------------------------------------- redimensionner des images
def redimensionner(fichiers, largeur=1920, fmt="garder", qualite=88):
    """Chaque image réduite à « largeur » pixels de large (jamais agrandie), à côté de l'original : « nom (1920).jpg »."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    faits, erreurs = [], []
    for f in fichiers:
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(f)
            try: pb = pb.apply_embedded_orientation() or pb
            except Exception: pass
            w, h = pb.get_width(), pb.get_height()
            if w > largeur: pb = pb.scale_simple(largeur, max(1, round(h * largeur / w)), GdkPixbuf.InterpType.HYPER)
            base, ext = os.path.splitext(f); ext = ext.lower()
            if fmt == "jpg" or (fmt == "garder" and ext in (".jpg", ".jpeg", ".heic", ".webp", ".tif", ".tiff", ".bmp")): typ, ext2 = "jpeg", ".jpg"
            elif fmt == "png" or ext == ".png": typ, ext2 = "png", ".png"
            else: typ, ext2 = "jpeg", ".jpg"
            dest = "%s (%d)%s" % (base, pb.get_width(), ext2); k = 2
            while os.path.exists(dest): dest = "%s (%d) %d%s" % (base, pb.get_width(), k, ext2); k += 1
            if typ == "jpeg":
                if pb.get_has_alpha(): pb = pb.composite_color_simple(pb.get_width(), pb.get_height(), GdkPixbuf.InterpType.NEAREST, 255, 8, 0xffffff, 0xffffff)
                pb.savev(dest, "jpeg", ["quality"], [str(qualite)])
            else:
                pb.savev(dest, "png", [], [])
            faits.append(dest)
        except Exception as e:
            erreurs.append("%s : %s" % (os.path.basename(f), e))
    return faits, erreurs


def kando():
    """Super + Alt + Espace : le menu en cercle de Kando sous la souris. Kando se lance caché : on l'attend, puis on lui demande son premier menu."""
    import json, time
    app = "menu.kando.Kando"; f = os.path.expanduser("~/.var/app/%s/config/kando/menus.json" % app)
    if subprocess.run(["flatpak", "info", app], capture_output=True).returncode: return subprocess.call(["xiii-pack", "kando"])
    if app not in subprocess.run(["flatpak", "ps", "--columns=application"], capture_output=True, text=True).stdout:
        subprocess.Popen(["flatpak", "run", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); time.sleep(4)
        for _ in range(20):
            if os.path.exists(f): break
            time.sleep(.5)
    try: nom = json.load(open(f))["menus"][0]["root"]["name"]
    except (OSError, ValueError, LookupError): return subprocess.call(["flatpak", "run", app, "--settings"])
    return subprocess.call(["flatpak", "run", app, "--menu", nom])


def main():
    a = sys.argv[1:]
    if not a: print(__doc__ if __doc__ else "xiii-outil pipette | extraits | pip | redimensionner"); sys.exit(2)
    if a[0] == "pipette": sys.exit(pipette())
    if a[0] == "regle": sys.exit(regle())
    if a[0] == "kando": sys.exit(kando())
    if a[0] == "pip": sys.exit(pip(a[1] if len(a) > 1 else None))
    if a[0] == "extraits": sys.exit(extraits())
    if a[0] == "redimensionner":
        larg, fmt, L = 1920, "garder", []
        i = 1
        while i < len(a):
            if a[i] == "--largeur": larg = int(a[i + 1]); i += 2; continue
            if a[i] == "--format": fmt = a[i + 1]; i += 2; continue
            L.append(a[i]); i += 1
        faits, err = redimensionner(L, larg, fmt)
        print("\n".join(faits)); [print("ERREUR", e) for e in err]
        notifier("%d image(s) redimensionnée(s)" % len(faits), ("Erreurs : " + "; ".join(err)) if err else "À côté des originales, largeur %d px" % larg, "image-x-generic")
        sys.exit(0 if not err else 1)
    print("commande inconnue :", a[0]); sys.exit(2)
