# OS XIII — GUSTAVE retouche et agrandit les images depuis la conversation (GA7). L'original n'est jamais modifié : le résultat se range à côté.
#   gestes(phrase)          « en noir et blanc, un peu plus clair, en carré » → réglages de retouche.py, ou {}
#   retoucher(f, r)         applique ces réglages, exactement : rien n'est inventé dans l'image
#   agrandir(f, facteur)    ×2 ou ×4 par Real-ESRGAN (agrandir.py), avec une carte graphique ; sinon agrandissement classique, annoncé comme tel
#   changer(f, demande)     redessine en partant de l'image (« la même de nuit »). Seulement pour un dessin fait par GUSTAVE (images.dessine) : le contenu d'une photo ne se change pas
# Sous Windows, la bibliothèque d'images (Pillow) se pose toute seule au premier usage.
# Application développée par Matthieu Lamotte.
import os, re, subprocess, sys
from . import gustave as G, images as IM
from .francais import plat

LUES = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic")
MAXI = 50_000_000                                                      # points de l'image rendue : au-delà, un petit PC n'a plus de mémoire
def est_image(f): return str(f).lower().endswith(LUES)

def _pillow(dire=lambda t: None):
    try: import PIL; return
    except ImportError: pass
    d = os.path.join(os.environ.get("GUSTAVE_DOSSIER") or "", "bibliotheques")
    if not G.WINDOWS or not os.environ.get("GUSTAVE_DOSSIER"): raise OSError("il manque la bibliothèque d'images (Pillow)")
    dire("Je prépare l'atelier d'images, une seule fois")
    exe = os.path.join(os.path.dirname(sys.executable), "python.exe")
    r = subprocess.run([exe if os.path.exists(exe) else sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-input", "--only-binary", ":all:", "--target", d, "pillow==13.0.0"], capture_output=True, text=True, timeout=600)
    if d not in sys.path: sys.path.append(d)
    import importlib; importlib.invalidate_caches()
    try: import PIL
    except ImportError: raise OSError("la bibliothèque d'images n'a pas pu être téléchargée. Ce PC est-il connecté ?") from (print("pillow :", r.stderr[-400:], file=sys.stderr) or None)

# --- comprendre
_G = [(r"\b(?:noir et blanc|noir & blanc|n ?& ?b|nb)\b", "filtre", "nb", "en noir et blanc"), (r"\bsepia\b", "filtre", "sepia", "en sépia"), (r"\b(?:style |facon |effet |look )(?:film|argentique|pellicule)\b", "filtre", "film", "façon pellicule"),
      (r"\b(?:plus (?:lumineu(?:x|se)|clair\w*)|eclairci\w*|(?:plus|davantage) de lumiere|moins sombre)\b", "lumiere", .25, "plus claire"), (r"\b(?:plus sombre|assombri\w*|moins (?:lumineu(?:x|se)|clair\w*|de lumiere))\b", "lumiere", -.2, "plus sombre"),
      (r"\b(?:plus (?:contraste\w*|de contraste)|(?:augmente|monte|renforce)\w* (?:le |les )?contrastes?)\b", "contraste", .25, "plus contrastée"), (r"\b(?:moins (?:contraste\w*|de contraste)|(?:baisse|diminue|reduis)\w* (?:le |les )?contrastes?)\b", "contraste", -.2, "moins contrastée"),
      (r"\b(?:couleurs? plus vives?|plus (?:satur\w+|coloree?|vives?|de couleurs?)|(?:augmente|monte|renforce)\w* (?:la saturation|les couleurs))\b", "saturation", .35, "plus colorée"), (r"\b(?:couleurs? moins vives?|moins (?:satur\w+|coloree?|vives?|de couleurs?)|(?:baisse|diminue|reduis)\w* (?:la saturation|les couleurs))\b", "saturation", -.35, "moins colorée"),
      (r"\b(?:plus chaude?s?|rechauffe\w*)\b", "chaleur", .8, "plus chaude"), (r"\b(?:plus froide?s?|refroidi\w*)\b", "chaleur", -.8, "plus froide"), (r"\b(?:plus nette?s?|(?:plus de |augmente\w* la )nettete|moins floue?)\b", "nettete", .6, "plus nette"), (r"\b(?:plus floue?|(?:mets|rends|floute)\w*[- ].{0,20}\bflou\w*|floute\w*)\b", "nettete", -1.5, "floue"),
      (r"\bvignett\w+\b", "vignette", .5, "avec un vignettage"), (r"\b(?:en |au format |format )?(?:carree?|1:1)\b", "format", "1:1", "en carré"), (r"\b(?:16[:/ ]9e?)\b", "format", "16:9", "en 16:9"), (r"\b(?:9[:/ ]16e?|(?:en |format |pour une )(?:story|reel|tiktok|short)|en vertical)\b", "format", "9:16", "en 9:16"), (r"\b4[:/]3\b", "format", "4:3", "en 4:3"), (r"\b3[:/]2\b", "format", "3:2", "en 3:2")]
_TOURNE = re.compile(r"\b(?:tourne|pivote|fais (?:tourner|pivoter)|retourne)\w*\b")
def gestes(phrase):
    """(réglages, ce que c'est en clair). Vide si la phrase ne demande aucune retouche exacte."""
    p = plat(phrase); R, D = {}, []; force = .5 if re.search(r"\b(?:un (?:petit )?peu|legerement|un poil)\b", p) else 1.6 if re.search(r"\b(?:beaucoup|bien|tres|vraiment)\b", p) else 1
    for m, k, v, d in _G:
        if k not in R and re.search(m, p): R[k] = round(v * force, 3) if isinstance(v, float) else v; D.append(d)
    if _TOURNE.search(p):
        a = 180 if re.search(r"\b180\b|envers|retourne|demi[- ]tour", p) else 270 if re.search(r"\bgauche\b|\b270\b|anti[- ]?horaire|contraire", p) else 90; R["rotation"] = a; D.append({180: "à l'endroit", 90: "tournée vers la droite", 270: "tournée vers la gauche"}[a])
    m = re.search(r"\bredresse\w*\b.*?(-?\d+(?:[.,]\d+)?)\s*(?:degres?|°)", p)
    if m: R["redresser"] = max(-20.0, min(20.0, float(m.group(1).replace(",", ".")))); D.append("redressée")
    return R, D
AGRANDIR = re.compile(r"\b(?:agrandi\w*|upscale\w*|double\w* (?:la taille|la definition|la resolution)|(?:augmente|ameliore|monte)\w* (?:la |sa )?(?:taille|resolution|definition|qualite))\b")
def facteur(phrase): p = plat(phrase); return 2 if re.search(r"\b(?:x ?2|2 ?x|2 fois|deux fois|double\w*)\b|×\s*2", p) else 4 if re.search(r"\b(?:x ?4|4 ?x|4 fois|quatre fois)\b|×\s*4", p) else 0

# --- faire
def _place(f, mot, ext):
    """À côté de l'original, ou dans Images si ce dossier ne se laisse pas écrire."""
    d, n = os.path.split(os.path.abspath(f)); d = d if os.access(d, os.W_OK) else IM.rangement(); b = re.sub(r" \((?:retouchée|x\d|modifiée)\)(?: \d+)?$", "", os.path.splitext(n)[0]); p = os.path.join(d, "%s (%s)%s" % (b, mot, ext)); k = 2
    while os.path.exists(p): p = os.path.join(d, "%s (%s) %d%s" % (b, mot, k, ext)); k += 1
    return p
def _suite(avant, apres):
    d = IM.dessine(avant)
    if d: IM.noter(apres, d)
    return apres

def retoucher(f, r, dire=lambda t: None):
    _pillow(dire); from . import retouche as RT
    try: im, exif = RT.ouvrir(f)
    except (OSError, ValueError, SyntaxError) as e: raise ValueError("je n'arrive pas à ouvrir cette image") from e
    im = RT.appliquer(im, dict(RT.DEFAUT, **r)); ext = ".jpg" if f.lower().endswith((".jpg", ".jpeg", ".heic")) else ".png"; p = _place(f, "retouchée", ext)
    if exif and ext == ".jpg":                                       # l'image est déjà remise droite : la garder ferait tourner une seconde fois
        from PIL import Image
        x = Image.Exif(); x.load(exif); x.pop(0x0112, None); exif = x.tobytes()
    im.save(p, **(dict(quality=95, **({"exif": exif} if exif else {})) if ext == ".jpg" else {})); return _suite(f, p)

def agrandir(f, fois=0, dire=lambda t: None):
    """(chemin, facteur, « ia » ou « classique »). Sans facteur : ×4, ou ×2 si l'image est déjà grande."""
    _pillow(dire); from . import agrandir as AG; from PIL import Image
    try:
        with Image.open(f) as im: n = im.width * im.height
    except (OSError, ValueError, SyntaxError) as e: raise ValueError("je n'arrive pas à ouvrir cette image") from e
    fois = fois or (4 if n * 16 <= MAXI else 2)
    if n * fois * fois > MAXI: raise ValueError("cette image est déjà très grande : %s millions de points" % str(round(n / 1e6, 1)).replace(".", ","))
    if not AG.moteur() and G.vulkan():
        dire("Je télécharge le moteur d'agrandissement, une seule fois")
        try: AG.installer(dire)
        except Exception as e: print("agrandir :", e, file=sys.stderr)
    dire("J'agrandis l'image"); p, comment = AG.agrandir_image(f, fois, "dessin" if IM.dessine(f) and re.search(r"\b(?:logo|cartoon|drawing|illustration|anime|flat|icon)\b", IM.dessine(f)) else "photo", bool(AG.moteur()) and G.vulkan()); return _suite(f, p), fois, comment

def changer(f, demande, dire=lambda t: None):
    d = IM.dessine(f)
    if not d: raise ValueError("je ne change que le contenu des images que j'ai dessinées. Sur une photo, je règle la lumière, les couleurs, le cadrage et la taille")
    return IM.creer(d + ", " + demande, dire=dire, source=f, demande=demande)

# --- les outils
def o_retoucher(fichier, demande):
    from . import registre as J, outils_gustave as O
    f = O.chemin(fichier)
    if not os.path.isfile(f) or not est_image(f): return "Erreur : ce n'est pas une image."
    r, dit = gestes(demande)
    try: p = retoucher(f, r, O.DIRE[0]) if r else changer(f, demande, O.DIRE[0])
    except (ValueError, OSError) as e: return "Erreur : %s." % e
    J.trace("cree", [p]); return "Image créée : " + p
def o_agrandir(fichier, facteur=0):
    from . import registre as J, outils_gustave as O
    f = O.chemin(fichier)
    if not os.path.isfile(f) or not est_image(f): return "Erreur : ce n'est pas une image."
    try: p, n, comment = agrandir(f, int(facteur or 0) if int(facteur or 0) in (2, 4) else 0, O.DIRE[0])
    except (ValueError, OSError) as e: return "Erreur : %s." % e
    J.trace("cree", [p]); return "Image créée%s : %s" % (" (×%d, sans IA, faute de carte graphique)" % n if comment == "classique" else " (×%d)" % n, p)
