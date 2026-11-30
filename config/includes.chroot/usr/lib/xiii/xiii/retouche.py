# OS XIII — retouche photo de base (comme Photos de Windows 11 / macOS) pour Photos XIII (touche E) :
# pivoter, redresser, recadrer (format libre ou 1:1, 4:3, 3:2, 16:9, 9:16), lumière, contraste, saturation, chaleur,
# netteté, vignettage, filtres (N&B, sépia, vif, doux, froid, film). L'original n'est jamais modifié :
# « Enregistrer une copie » crée « photo (retouchée).jpg » à côté, avec les infos de prise de vue (EXIF).
# Application développée par Matthieu Lamotte.
import os
from PIL import Image, ImageEnhance, ImageOps, ImageFilter, ImageDraw

FORMATS = [("libre", "Original", None), ("1:1", "Carré", 1.0), ("4:3", "4:3", 4 / 3), ("3:2", "3:2", 3 / 2), ("16:9", "16:9", 16 / 9), ("9:16", "9:16 (story)", 9 / 16)]
FILTRES = [("aucun", "Aucun"), ("nb", "Noir et blanc"), ("sepia", "Sépia"), ("vif", "Vif"), ("doux", "Doux"), ("froid", "Froid"), ("film", "Film")]
DEFAUT = {"rotation": 0, "redresser": 0.0, "format": "libre", "lumiere": 0.0, "contraste": 0.0, "saturation": 0.0, "chaleur": 0.0,
          "nettete": 0.0, "vignette": 0.0, "filtre": "aucun"}


def ouvrir(chemin, maxi=None):
    im = Image.open(chemin); exif = im.info.get("exif")
    im = ImageOps.exif_transpose(im).convert("RGB")
    if maxi: im.thumbnail((maxi, maxi))
    return im, exif


def recadrer(im, ratio):
    if not ratio: return im
    w, h = im.size
    if w / h > ratio: nw = int(h * ratio); x = (w - nw) // 2; return im.crop((x, 0, x + nw, h))
    nh = int(w / ratio); y = (h - nh) // 2; return im.crop((0, y, w, y + nh))


def appliquer(im, r):
    """r = réglages (voir DEFAUT) ; renvoie une nouvelle image."""
    if r["rotation"] % 360: im = im.rotate(-r["rotation"], expand=True)
    if r["redresser"]:
        a = r["redresser"]; w, h = im.size
        im = im.rotate(-a, resample=Image.BICUBIC, expand=False)
        import math
        t = math.radians(abs(a)); k = 1 / (math.cos(t) + max(w / h, h / w) * math.sin(t))     # zoom pour cacher les coins vides
        nw, nh = int(w * k), int(h * k); im = im.crop(((w - nw) // 2, (h - nh) // 2, (w + nw) // 2, (h + nh) // 2))
    im = recadrer(im, dict((k, v) for k, _n, v in FORMATS).get(r["format"]))
    if r["lumiere"]: im = ImageEnhance.Brightness(im).enhance(1 + r["lumiere"])
    if r["contraste"]: im = ImageEnhance.Contrast(im).enhance(1 + r["contraste"])
    if r["saturation"]: im = ImageEnhance.Color(im).enhance(max(0, 1 + r["saturation"]))
    if r["chaleur"]:
        c = r["chaleur"]; rr, g, b = im.split()
        rr = rr.point(lambda v: int(min(255, max(0, v + 28 * c)))); b = b.point(lambda v: int(min(255, max(0, v - 28 * c))))
        im = Image.merge("RGB", (rr, g, b))
    if r["nettete"] > 0: im = ImageEnhance.Sharpness(im).enhance(1 + 2 * r["nettete"])
    elif r["nettete"] < 0: im = im.filter(ImageFilter.GaussianBlur(-r["nettete"] * 3))
    f = r["filtre"]
    if f == "nb": im = ImageOps.grayscale(im).convert("RGB")
    elif f == "sepia":
        g = ImageOps.grayscale(im); im = ImageOps.colorize(g, (40, 26, 14), (255, 240, 205))
    elif f == "vif": im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.35)).enhance(1.12)
    elif f == "doux": im = ImageEnhance.Contrast(Image.blend(im, im.filter(ImageFilter.GaussianBlur(4)), .35)).enhance(.92)
    elif f == "froid":
        rr, g, b = im.split(); im = Image.merge("RGB", (rr.point(lambda v: int(v * .92)), g, b.point(lambda v: int(min(255, v * 1.08 + 6)))))
    elif f == "film":
        im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(.9)).enhance(.85)
        im = Image.blend(im, Image.new("RGB", im.size, (255, 236, 205)), .07)
    if r["vignette"]:
        w, h = im.size; m = Image.new("L", (w // 4 or 1, h // 4 or 1), 0); d = ImageDraw.Draw(m)
        d.ellipse((-w // 16, -h // 16, w // 4 + w // 16, h // 4 + h // 16), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(max(w, h) // 40 or 1)).resize((w, h))
        sombre = ImageEnhance.Brightness(im).enhance(1 - .6 * r["vignette"]); im = Image.composite(im, sombre, m)
    return im


def enregistrer_copie(chemin, r):
    im, exif = ouvrir(chemin)
    im = appliquer(im, r)
    base, ext = os.path.splitext(chemin)
    ext = ext.lower() if ext.lower() in (".jpg", ".jpeg", ".png", ".webp") else ".jpg"
    dest = base + " (retouchée)" + ext; k = 2
    while os.path.exists(dest): dest = "%s (retouchée %d)%s" % (base, k, ext); k += 1
    kw = {"quality": 92} if ext in (".jpg", ".jpeg", ".webp") else {}
    if exif and ext in (".jpg", ".jpeg"):
        try:      # orientation remise à « normale » : l'image est déjà tournée
            ex = Image.Exif(); ex.load(exif); ex[0x0112] = 1; kw["exif"] = ex.tobytes()
        except Exception: pass
    im.save(dest, **kw)
    return dest
