# OS XIII — texte dans les images (comme « Texte en direct » de macOS / « Actions de texte » de Windows) :
# reconnaissance hors ligne (tesseract, français + anglais), position de chaque ligne, liens / e-mails / téléphones
# repérés, QR codes lus (zbarimg). Utilisé par Photos XIII (touche T).
# Application développée par Matthieu Lamotte.
import re, shutil, subprocess

LIEN = re.compile(r"\b(?:https?://|www\.)[^\s<>\"']+[^\s<>\"'.,;:!?)]", re.I)
MAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
TEL = re.compile(r"(?:(?:\+|00)33[\s.-]?|0)[1-9](?:[\s.-]?\d{2}){4}\b")


def langues():
    try: L = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=10).stdout.split()
    except Exception: return "eng"
    return "+".join(x for x in ("fra", "eng") if x in L) or "eng"


def analyser(chemin):
    """→ {"lignes": [(texte, (x, y, l, h))], "texte": str, "actions": [(sorte, valeur)], "taille": (l, h)} ; None si tesseract manque."""
    if not shutil.which("tesseract"): return None
    o = subprocess.run(["tesseract", chemin, "-", "-l", langues(), "--psm", "3", "tsv"], capture_output=True, text=True, timeout=120).stdout
    lignes = {}; taille = (0, 0)
    for l in o.splitlines()[1:]:
        c = l.split("\t")
        if len(c) < 12: continue
        niv, x, y, w, h, conf, mot = int(c[0]), int(c[6]), int(c[7]), int(c[8]), int(c[9]), float(c[10]), c[11]
        if niv == 1: taille = (w, h); continue
        if niv != 5 or not mot.strip() or conf < 35: continue
        k = (c[2], c[3], c[4])                                   # bloc, paragraphe, ligne
        t, (x0, y0, x1, y1) = lignes.get(k, ("", (x, y, x + w, y + h)))
        lignes[k] = ((t + " " + mot).strip(), (min(x0, x), min(y0, y), max(x1, x + w), max(y1, y + h)))
    L = [(t, (a, b, c_ - a, d - b)) for t, (a, b, c_, d) in lignes.values() if len(t) > 1]
    texte = "\n".join(t for t, _ in L)
    return {"lignes": L, "texte": texte, "actions": actions(texte) + codes(chemin), "taille": taille}


def actions(texte):
    A = []
    for m in LIEN.findall(texte): A.append(("lien", m if m.lower().startswith("http") else "https://" + m))
    for m in MAIL.findall(texte): A.append(("mail", m))
    for m in TEL.findall(texte): A.append(("tel", re.sub(r"[\s.-]", "", m)))
    vu = set(); return [a for a in A if not (a in vu or vu.add(a))]


def codes(chemin):
    if not shutil.which("zbarimg"): return []
    try: o = subprocess.run(["zbarimg", "-q", "--raw", chemin], capture_output=True, text=True, timeout=30).stdout
    except Exception: return []
    return [("qr", l) for l in o.splitlines() if l.strip()]
