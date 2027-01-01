# OS XIII — la boutique d'outils (magasin.py) : la liste, l'installation l'une après l'autre, ce que GUSTAVE en dit au modèle, et la page.
#   python3 tests/magasin.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]        --reel : installe un vrai petit outil (rclone) par winget, Flathub ou Homebrew
# Application développée par Matthieu Lamotte.
import json, os, sys, tempfile, threading, time
VRAIS = dict(os.environ)
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import accords as A, avis as AV, gustave as G, magasin as M, oreille as O, page_locale as L, reglages as R
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, outils : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def attendre(f, n=10):
    t = time.time() + n
    while time.time() < t and not f(): time.sleep(.03)
    return f()
X, _d = M.liste(); I = [x["id"] for x in X]
dire(len(X) >= 50 and len(set(I)) == len(I) and all(x["depot"].count("/") == 1 and x["dit"].endswith(".") and x["etoiles"] > 1000 for x in X), "plus de cinquante outils, chacun avec son dépôt", len(X)); x = [x["nom"] for x in X if x["commande"] and x["id"] not in ("7zip",) and x["commande"] not in M.MOTS]; dire(not x, "chaque commande a ses mots", x)
if "--reel" not in sys.argv:
    vus = []; suite = threading.Event(); M._winget = lambda: "winget"; M.regarder = lambda force=False: None; M.moyen = lambda x: ("winget", ["poser", x["id"]]) if x["id"] != "autoeditor" else ("", [])
    def lancer(c, delai=900):
        if c[0] != "poser": return 0, ""
        vus.append(c[1]); suite.wait(5); return (1, "Installer hash does not match") if c[1] == "krita" else (0, "ok")
    M._lancer = lancer
    for i in ("gimp", "krita", "gimp"): M.ordonner({"faire": "installer", "id": i})
    p = {x["id"]: x for x in M.panneau()["L"]}; dire(attendre(lambda: vus == ["gimp"]) and p["gimp"]["encours"] and p["krita"]["attend"], "un seul à la fois, le suivant attend", vus); suite.set(); attendre(lambda: not M._T["id"]); p = {x["id"]: x for x in M.panneau()["L"]}
    dire(vus == ["gimp", "krita"] and p["gimp"]["la"] and not p["krita"]["la"] and "rien n'a été installé" in p["krita"]["rate"], "installé, ou raté avec la raison", (vus, p["krita"])); dire("GIMP est installé" in json.dumps(AV.liste(), ensure_ascii=False), "GUSTAVE prévient")
    try: M.installer("autoeditor"); dire(False, "sans paquet pour ce PC, il le dit")
    except ValueError: dire(True, "sans paquet pour ce PC, il le dit")
    dire([y["id"] for y in M.panneau("pdf")["L"]][:1] == ["stirling"] and len(M.panneau("", "Son")["L"]) == 4, "chercher par mot et par genre", [y["id"] for y in M.panneau("pdf")["L"]])
    import shutil; w = shutil.which; M.shutil.which = lambda n, **k: "/x/" + n if n in ("magick", "exiftool") else None; t = M.pour("passe mes photos en JPEG"); M.shutil.which = w; dire("« magick » (ImageMagick)" in t and "exiftool" in t and not M.pour("raconte-moi une histoire"), "le modèle sait quelles commandes sont là, seulement quand elles servent", t)
    dire("outils" in [s["id"] for g in R.groupes() for s in g["sous"]], "la page est dans les réglages")
    def page():
        try: from playwright.sync_api import sync_playwright
        except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
        vues = next((a[7:] for a in sys.argv if a.startswith("--vues=")), ""); vues and os.makedirs(vues, exist_ok=True); G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; O.veiller = lambda: None; s = L.ouvrir(0)
        with sync_playwright() as w:
            b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); E = []; g = b.new_context(viewport={"width": 1240, "height": 860}).new_page(); g.on("pageerror", lambda e: E.append(str(e))); g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvriroral", state="attached", timeout=15000)
            g.evaluate("ouvrirHub('outils')"); g.wait_for_selector(".mod"); dire(g.locator(".mod").count() == len(X), "toute la liste s'affiche", g.locator(".mod").count()); vues and g.screenshot(path=os.path.join(vues, "outils.png"))
            g.fill(".mod-outils input", "blender"); attendre(lambda: (g.wait_for_timeout(50), g.locator(".mod").count() == 1)[1]); g.click(".mod button:text-is('Installer')"); g.wait_for_selector("dialog[open] >> text=Installer Blender ?"); vues and g.screenshot(path=os.path.join(vues, "accord.png")); g.click("dialog[open] button.fort:text-is('Installer')"); g.wait_for_selector(".mod .cx-oui", timeout=8000); dire(vus[-1] == "blender", "un clic, un accord, c'est installé", vus)
            g.click(".mod .essayer"); g.wait_for_timeout(300); dire("script Blender" in g.input_value("#texte") and not g.is_visible("#hub"), "l'exemple part dans une nouvelle conversation", g.input_value("#texte")); dire(not E, "aucune erreur dans la page", E); b.close()
    page()
else:
    os.environ.update(VRAIS); x = next(x for x in X if x["id"] == "rclone")
    if not M.moyen(x)[0]: print("SAUTÉ     rien pour installer sur cette machine"); sys.stdout.flush(); os._exit(0)
    print("INFO      par", M.moyen(x)); t = time.time(); M.ordonner({"faire": "installer", "id": "rclone"}); attendre(lambda: not M._T["id"], 600); M.regarder(True); attendre(lambda: not M._la["encours"], 90); dire("rclone" in M._la["L"], "un vrai outil s'installe et se retrouve (%.0f s)" % (time.time() - t), (M._T["rates"], sorted(M._la["L"]))); print("INFO      déjà là :", sorted(M._la["L"]))
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
