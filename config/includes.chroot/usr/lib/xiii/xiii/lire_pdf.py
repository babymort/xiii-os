# OS XIII — GUSTAVE lit les PDF (GU2) : le texte quand il y en a, les pages scannées par reconnaissance, et les plans de feux avec leur inventaire.
#   lire(f, maxi)          le texte du document, page par page. Une page sans texte est photographiée puis relue
#   inventaire(t)          ce qu'un plan de feux ou une fiche technique nomme : projecteurs, gélatines, circuits, adresses. Compté ici, pas par un modèle
# Tout se fait sur ce PC : tesseract (OS XIII, Linux), la reconnaissance de Windows, sinon le modèle de vision branché dans « Un modèle par métier ».
# Application développée par Matthieu Lamotte.
import os, re, shutil, subprocess, sys, tempfile, threading
from collections import Counter
from .francais import plat

PAGES = 20                                                            # pages reconnues au plus en une fois : une page demande une à cinq secondes
_gardes = {}; _verrou = threading.Lock()

def pages(f):
    """Le texte de chaque page, tel que le PDF le donne. « » pour une page qui n'est qu'une image."""
    try: r = subprocess.run(["pdftotext", "-layout", f, "-"], capture_output=True, timeout=60); t = r.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError): return []
    if r.returncode and not t.strip(): return []
    P = [re.sub(r"\n{3,}", "\n\n", x).strip("\n") for x in t.split("\f")]
    return P[:-1] if len(P) > 1 and not P[-1].strip() else P
def _pdfium():
    from . import images
    try: import pypdfium2
    except ImportError: images.bibliotheque("pypdfium2", "pypdfium2==5.16.1"); import pypdfium2
    return pypdfium2
def photographier(f, n, d, points=200):
    """La page n (à partir de 1) en image. Un grand plan est ramené à une taille que la reconnaissance accepte."""
    s = os.path.join(d, "p%d.png" % n)
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-png", "-r", str(points), "-f", str(n), "-l", str(n), "-singlefile", f, s[:-4]], capture_output=True, timeout=120)
        if os.path.exists(s): return _reduire(s)
    p = _pdfium().PdfDocument(f)
    try: x = p[n - 1]; l, h = x.get_size(); k = min(points / 72, 5000 / max(l, h, 1)); x.render(scale=k).to_pil().save(s)
    finally: p.close()
    return s
def _reduire(s):
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = 300_000_000; i = Image.open(s)
        if max(i.size) > 6000: i.thumbnail((6000, 6000)); i.save(s)
    except (ImportError, OSError, ValueError): pass
    return s
def reconnaitre(s, dense=False):
    """Ce qui est écrit sur cette image, ou « » si rien sur ce PC ne sait lire."""
    if shutil.which("tesseract"):
        from . import texte_image as TI
        try: return subprocess.run(["tesseract", s, "-", "-l", TI.langues(), "--psm", "11" if dense else "3"], capture_output=True, timeout=180).stdout.decode("utf-8", "replace").strip()
        except (OSError, subprocess.SubprocessError): return ""
    if sys.platform == "win32":
        try: import ecran_windows as EW
        except ImportError: EW = None
        if EW:
            with open(s, "rb") as o: r = EW.lire_tout(0, o.read())
            if len(r.get("texte") or "") > 20: return r["texte"].strip()
    from . import moteurs, cerveau as C
    if not moteurs.choisi("voir"): return ""
    class E:
        def __getattr__(self, _n): return lambda *a: None
    try: return (moteurs.voir(C.Dialogue(E(), outils=[], consignes=lambda: ""), "Recopie tout le texte de cette page, dans l'ordre de lecture, sans rien ajouter ni commenter. Ce qui est illisible : [illisible].", [s]) or "").strip()
    except (OSError, RuntimeError, ValueError): return ""
def _pauvre(t): return len(re.findall(r"\w", t)) < 25
def lire(f, maxi=20000, dire=lambda t: None):
    """Le texte du PDF. Les pages scannées sont reconnues, et c'est dit : une reconnaissance se trompe parfois sur un chiffre."""
    try: k = (os.path.realpath(f), os.stat(f).st_mtime_ns)
    except OSError: return ""
    with _verrou: t = _gardes.get(k)
    if t is None:
        P = pages(f); L = [i for i, x in enumerate(P) if _pauvre(x)]; lues = []; muettes = 0
        if L:
            d = tempfile.mkdtemp(prefix="xiii-pdf-")
            try:
                for i in L[:PAGES]:
                    dire("Lit la page %d sur %d" % (i + 1, len(P)))
                    try: r = reconnaitre(photographier(f, i + 1, d))
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e: print("lire_pdf :", e, file=sys.stderr); r = ""
                    if len(r) > len(P[i].strip()): P[i] = r; lues.append(i + 1)
                    else: muettes += 1
            finally: shutil.rmtree(d, ignore_errors=True)
        T = []
        if lues: T.append("[Document scanné : page%s %s relue%s par reconnaissance de caractères. Un chiffre ou un nom peut être mal lu : signale-le si c'est important.]" % ("s" * (len(lues) > 1), ", ".join(map(str, lues[:12])) + ("…" if len(lues) > 12 else ""), "s" * (len(lues) > 1)))
        if muettes or len(L) > PAGES: T.append("[%d page%s sans texte lisible%s.]" % (max(muettes, 0) + max(0, len(L) - PAGES), "s" * (muettes + max(0, len(L) - PAGES) > 1), "" if not muettes or lues else " : ce PC n'a rien pour lire une image. Branche un modèle qui voit dans Réglages, Un modèle par métier"))
        i = inventaire("\n".join(P))
        if i: T.append(i)
        T += ["— page %d —\n%s" % (n, x) for n, x in enumerate(P, 1) if x.strip()] if len(P) > 1 else P; t = "\n\n".join(x for x in T if x.strip())
        with _verrou:
            _gardes[k] = t
            for x in list(_gardes)[:-12]: del _gardes[x]
    return t[:maxi]

# ---------------------------------------------------------------- les plans de feux
PROJOS = [("Découpe", r"decoupes?|614 ?s?x?|613 ?s?x?|713 ?s?x?|714 ?s?x?|source ?(?:four|4)|s4 ?\d{2}|juliat"), ("PC", r"pc ?(?:\d(?:[.,]\d)? ?kw?|\d{3,4} ?w?)|plan[- ]convexe"), ("Fresnel", r"fresnels?"), ("PAR 64", r"par ?64|cp ?6[0-2]"), ("PAR LED", r"par ?led|led ?par"), ("PAR 56, 36, 16", r"par ?(?:56|36|16)|f ?1"), ("Barre LED", r"barres? ?led|led ?bar"),
          ("Cycliode", r"cycliodes?|cyc ?\d|horizi?odes?"), ("BT", r"bt ?\d{3}|svoboda"), ("Lyre", r"lyres?|moving ?heads?|spots? ?mobiles?|wash ?mobiles?|mac ?(?:aura|viper|quantum|ultra|one|\d{3,4})|robe|sharpy|ayrton"), ("Poursuite", r"poursuites?|followspot"), ("Stroboscope", r"strobo\w*|atomic"), ("Blinder", r"blinders?|molefay"), ("HMI", r"hmi ?\d*|m18|m40|m90|joker"), ("Panneau LED", r"panneaux? ?led|skypanel ?\w*|s60|s30|astera|nova ?p?\d+|aputure ?\w*|ls ?\d{3}\w?"), ("Machine à fumée", r"machine a fumee|hazer|brouillard|unique ?2")]
GEL = re.compile(r"(?<![\w.])(?:lee ?|l ?|# ?)(\d{3})(?!\d)|(?<![\w.])(?:rosco ?|r ?)(\d{2,3})(?!\d)", re.I); DMX = re.compile(r"(?<![\w.])(\d{1,2})[./](\d{3})(?!\d)"); CIRCUIT = re.compile(r"\b(?:circuits?|circ|ch|canal|canaux|channel|dimmer|gradateur|c)[ .:n°]*(\d{1,3})\b", re.I)
SIGNES = re.compile(r"\b(?:plan de feux?|plan (?:d'|de )eclairage|lighting plot|gelatines?|gelat|projecteurs?|patch|gradateurs?|jeu d'orgues?|face|contre|douche|lateral|rattrapage|perche|pont|cintre|dmx|conduite lumiere|fiche technique)\b")
def inventaire(t):
    """Ce que le document nomme, compté. « » si ce n'est ni un plan de feux ni une fiche lumière."""
    p = plat(t); s = len(set(SIGNES.findall(p))); C = Counter(); N = {}
    for l in p.splitlines():
        for nom, r in PROJOS:
            for m in re.finditer(r"(?:(?<![\w.,/])(\d{1,3}) ?(?:x|×|\*)? ?)?(?<![a-z0-9])(?:%s)(?![a-z0-9])" % r, l):
                q = int(m.group(1)) if m.group(1) and 0 < int(m.group(1)) <= 300 else 0; a = re.match(r"\s*(?:x|×|:|=)\s*(\d{1,3})\b", l[m.end():]); q = q or (int(a.group(1)) if a else 0)
                if q: N[nom] = N.get(nom, 0) + q
                else: C[nom] += 1
                break                                                # un appareil par ligne : « découpe 614 SX Juliat » n'en fait pas trois
    G = Counter("L%s" % (a or "") if a else "R%s" % b for a, b in GEL.findall(t)); D = DMX.findall(t); K = sorted({int(x) for x in CIRCUIT.findall(p)})
    genres = len(set(N) | set(C))
    if not (genres and s >= 2 or genres >= 3 and (G or D or K) or s >= 1 and sum(N.values()) >= 6): return ""
    L = ["[Plan de feux ou fiche lumière. Relevé dans le texte du document, à vérifier sur le plan :"]
    for nom, _r in PROJOS:
        if nom in N: L.append("- %s : %d" % (nom, N[nom]) + (", et écrit %d autre%s fois sans nombre" % (C[nom], "s" * (C[nom] > 1)) if C[nom] else ""))
        elif nom in C: L.append("- %s : écrit %d fois sur le plan" % (nom, C[nom]))
    if N: L.append("- Total des quantités écrites : %d projecteurs" % sum(v for k, v in N.items() if k != "Machine à fumée"))
    if G: L.append("- Gélatines : %s" % ", ".join("%s%s" % (g, " (%d fois)" % n if n > 1 else "") for g, n in G.most_common(16)))
    if K: L.append("- Circuits ou canaux cités : %d, du %d au %d" % (len(K), K[0], K[-1]))
    if D: L.append("- Adresses DMX citées : %d, sur %d univers" % (len(D), len({u for u, _a in D})))
    return "\n".join(L) + "]"
