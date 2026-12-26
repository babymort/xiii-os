#!/usr/bin/env python3
# OS XIII — GUSTAVE lit un PDF ordinaire, un PDF scanné et un plan de feux (GU2). Demande pdftotext et tesseract, ou Windows.
#   python3 tests/lire_pdf.py
# Application développée par Matthieu Lamotte.
import os, sys, tempfile, time
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import lire_pdf as LP, majordome as MJ
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "PDF : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
D = tempfile.mkdtemp()
def police(n):
    from PIL import ImageFont
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:\\Windows\\Fonts\\arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, n)
    return ImageFont.load_default(n)
def scanner(nom, P, l=1654, h=2339):
    """Un document qui n'est fait que d'images, comme celui d'un copieur."""
    from PIL import Image, ImageDraw
    I = []
    for L in P:
        i = Image.new("RGB", (l, h), "white"); c = ImageDraw.Draw(i)
        for t, x, y, n in L: c.text((x, y), t, "black", font=police(n))
        I.append(i.rotate(.4, fillcolor="white"))
    f = os.path.join(D, nom); I[0].save(f, save_all=True, append_images=I[1:], resolution=200); return f
f = scanner("devis.pdf", [[("DEVIS", 200, 200, 70), ("Location de deux caméras Sony FX6", 200, 400, 40), ("Du 12 au 14 janvier 2027", 200, 480, 40), ("Total TTC : 1 450 euros", 200, 640, 44)], [("Conditions", 200, 200, 60), ("Acompte de 30 % à la commande", 200, 400, 40), ("Matériel assuré par le locataire", 200, 480, 40)]])
dire(all(LP._pauvre(x) for x in LP.pages(f)) and len(LP.pages(f)) == 2, "un scan n'a pas de texte à lui", LP.pages(f)); V = []; t0 = time.time(); t = LP.lire(f, dire=V.append); dt = time.time() - t0; q = t.lower()
dire("sony fx6" in q and "450" in t and "acompte" in q and "locataire" in q, "ses pages sont relues", t); dire(t.startswith("[Document scanné : pages 1, 2 relues") and "— page 2 —" in t and V == ["Lit la page 1 sur 2", "Lit la page 2 sur 2"], "il dit que c'est une reconnaissance, et où il en est (%.1f s)" % dt, (t[:200], V))
t0 = time.time(); LP.lire(f); dire(time.time() - t0 < .05, "la deuxième lecture est immédiate"); dire("Sony" in (MJ.contenu(f) or ""), "GUSTAVE lit ainsi tout PDF qu'on lui donne")
plan = scanner("feux.pdf", [[("PLAN DE FEUX - Concert Le Trabendo", 300, 120, 60), ("Légende", 300, 300, 46), ("12 x PAR 64 CP62", 300, 400, 42), ("8 x PC 1000 W", 300, 470, 42), ("4 x Découpe 614 SX", 300, 540, 42), ("6 x Lyre Mac Aura", 300, 610, 42), ("Gélatines : L201  L201  L106  L132", 300, 760, 42), ("Face : circuit 1 à circuit 12", 300, 860, 42), ("Contre : circuit 24", 300, 930, 42), ("DMX 1/001  1/025  2/101", 300, 1030, 42)]], 2339, 1654)
t = LP.lire(plan); dire("- PAR 64 : 12" in t and "- PC : 8" in t and "- Découpe : 4" in t and "- Lyre : 6" in t and "Total des quantités écrites : 30 projecteurs" in t, "un plan de feux scanné : les projecteurs sont comptés", t); dire("L201 (2 fois)" in t and "L106" in t and "du 1 au 24" in t and "sur 2 univers" in t, "avec ses gélatines, ses circuits et ses adresses", t)
dire(LP.inventaire("Découpe du bois en 4 planches. Le pont est fermé.") == "" and LP.inventaire("Un PC portable à 1000 euros, en face de la gare.") == "" and LP.inventaire("Facture 2026/114, contre remboursement") == "", "un autre document n'est pas pris pour un plan de feux")
dire("Découpe : écrit 2 fois" in LP.inventaire("Plan de feux\nperche 1\ndécoupe L201\ndécoupe L202\nPC 1kW"), "un appareil sans nombre est dit « écrit 2 fois », pas « 2 »", LP.inventaire("Plan de feux\nperche 1\ndécoupe L201\ndécoupe L202\nPC 1kW"))
import shutil; w = shutil.which; LP.shutil.which = lambda n: None if n in ("tesseract", "pdftoppm") else w(n); from xiii import moteurs; moteurs.choisi = lambda m: None; LP._gardes.clear()
if sys.platform != "win32":
    try: import pypdfium2; la = True
    except ImportError: la = False
    t = LP.lire(f); dire("rien pour lire une image" in t and "Un modèle par métier" in t, "sans outil pour lire une image, il le dit et montre où aller", t[:300])
    if la: dire(os.path.getsize(LP.photographier(f, 2, D)) > 5000, "la page se photographie aussi sans les outils de Linux")
open(os.path.join(D, "faux.pdf"), "w").write("pas un pdf"); dire(LP.lire(os.path.join(D, "faux.pdf")) == "", "un faux PDF ne fait rien tomber")
print("%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))
