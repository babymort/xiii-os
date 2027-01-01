# Assemble les applis pour Windows, avec le Python de MSYS2 (UCRT64) : Python, GTK et le code d'OS XIII, dans un dossier neuf.
#   python windows/assembler.py windows/dist          (le dossier ne doit pas exister : rien n'est jamais effacé ici)
# Seules les bibliothèques vraiment appelées sont prises. Application développée par Matthieu Lamotte.
import ast, glob, os, re, shutil, subprocess, sys

ICI = os.path.dirname(os.path.abspath(__file__)); X = os.path.join(ICI, "..", "config", "includes.chroot", "usr"); U = sys.prefix; D = os.path.abspath(sys.argv[1])
if os.path.exists(D): sys.exit("Ce dossier existe déjà : " + D)
j = os.path.join; M = j(D, "moteur"); V = "python%d.%d" % sys.version_info[:2]
for d in ("moteur/bin", "moteur/lib", "moteur/share/glib-2.0", "moteur/share/icons/hicolor", "partage/polices", "icones", "xiii"): os.makedirs(j(D, d))

# --- Python : sa bibliothèque sans les essais, et trois modules
SANS_LIB = {"test", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3", "site-packages", "__pycache__"}
shutil.copytree(j(U, "lib", V), j(M, "lib", V), ignore=lambda d, N: [n for n in N if n in SANS_LIB or n.startswith("config-") or n.endswith(".a")])
for p in ("gi", "cairo", "xxhash"): shutil.copytree(j(U, "lib", V, "site-packages", p), j(M, "lib", V, "site-packages", p), ignore=shutil.ignore_patterns("__pycache__", "*.a"))
for e in ("python.exe", "pythonw.exe", "qrencode.exe", "gdbus.exe"): shutil.copy(j(U, "bin", e), j(M, "bin"))

# --- GTK : ce qui se charge par son nom, les descriptions, les images, les réglages
for m in ("libgtk-4-1", "libgirepository-*", "libgdk_pixbuf-2*", "librsvg-2-2", "libpangocairo-1*", "libgraphene-1*", "libgio-2*", "libharfbuzz-*", "libcairo-gobject-2"):
    for f in glob.glob(j(U, "bin", m + ".dll")): shutil.copy(f, j(M, "bin"))
for d in ("girepository-1.0", "gdk-pixbuf-2.0"): shutil.copytree(j(U, "lib", d), j(M, "lib", d), ignore=shutil.ignore_patterns("*.a"))
shutil.copytree(j(U, "share", "glib-2.0", "schemas"), j(M, "share", "glib-2.0", "schemas"))
if os.path.exists(j(U, "share", "icons", "hicolor", "index.theme")): shutil.copy(j(U, "share", "icons", "hicolor", "index.theme"), j(M, "share", "icons", "hicolor"))

# --- les bibliothèques appelées par d'autres, de proche en proche
vu, P = set(), [f for f in glob.glob(j(D, "**", "*"), recursive=True) if f.endswith((".dll", ".exe", ".pyd"))]
while P:
    f = P.pop()
    if f in vu: continue
    vu.add(f)
    for n in re.findall(r"DLL Name: (\S+)", subprocess.run([j(U, "bin", "objdump"), "-p", f], capture_output=True, text=True, errors="replace").stdout):
        s, d = j(U, "bin", n), j(M, "bin", n)
        if os.path.exists(s) and not os.path.exists(d): shutil.copy(s, d); P.append(d)

# --- le code d'OS XIII : les modules que ces applis chargent, et rien d'autre
S = j(X, "lib", "xiii", "xiii"); pris, P = set(), ["__init__", "backup", "dechargement", "rapport_pdf", "somme", "melangeur", "tally", "tally_boitier", "renommer", "prompteur", "calculatrice", "appli", "ui", "config", "systeme"]
SANS = {"reseau", "studio", "studio_donnees", "widgets", "vues", "shell", "sauvegarde", "parental", "aide", "gustave", "page_locale", "hote", "rapport", "fiabilite"}          # le bureau d'OS XIII et GUSTAVE : ces applis ne les demandent que là-bas
while P:
    m = P.pop(); f = j(S, m + ".py")
    if m in pris or m in SANS or not os.path.exists(f): continue
    pris.add(m); shutil.copy(f, j(D, "xiii"))
    for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
        if isinstance(n, ast.ImportFrom) and n.level == 1: P += [n.module.split(".")[0]] if n.module else [a.name for a in n.names]
print(len(pris), "modules :", *sorted(pris))
for f in ["compat.py", "lancer.py", "LISEZMOI.md"] + [os.path.basename(x) for x in glob.glob(j(ICI, "fen_*.py"))]: shutil.copy(j(ICI, f), D)
for f in glob.glob(j(ICI, "icones", "*.ico")): shutil.copy(f, j(D, "icones"))
shutil.copytree(j(X, "share", "xiii", "lucide"), j(D, "partage", "lucide"))
for f in glob.glob(j(X, "share", "fonts", "truetype", "xiii", "SpaceGrotesk*")): shutil.copy(f, j(D, "partage", "polices"))
for f in glob.glob(j(ICI, "polices", "*")): shutil.copy(f, j(D, "partage", "polices"))
for f in ("LICENCES.md", "VERSION"): shutil.copy(j(ICI, "..", f), D)
t = sum(os.path.getsize(f) for f in glob.glob(j(D, "**", "*"), recursive=True) if os.path.isfile(f)); print("%.0f Mo, %d bibliothèques" % (t / 1e6, len(glob.glob(j(M, "bin", "*.dll")))))
