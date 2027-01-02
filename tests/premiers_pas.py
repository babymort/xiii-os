# OS XIII — premiers pas : la calibration (toutes les cartes NVIDIA de 2018 à 2025), le moteur CUDA sous Linux, et le tutoriel. Sans modèle ni carte : tout est joué.
#   python3 tests/premiers_pas.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]
# Application développée par Matthieu Lamotte.
import json, os, shutil, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
import io, tarfile
from xiii import calibrage as CA, cerveau as C, distance as D, gustave as G, images as IM, moteurs as M, oreille as O, page_locale as L, puissance as PU, souvenirs as SV, tuto as TT, vitesse as V
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, premiers pas : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def leve(f, *a, **k):
    try: f(*a, **k); return ""
    except (ValueError, OSError) as e: return str(e)
def fin(): print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
PC = {"ram": 31.2, "avx2": True, "vram": 12.0, "gpu": "NVIDIA GeForce RTX 4070", "coeurs": 8}; G.materiel = lambda: dict(PC); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; O.veiller = lambda: None; D.pousser.envoyer = lambda *a, **k: None; C.moteur = lambda usage="chat": (G.API, "gustave", ""); G.serveur_llama = lambda *a: "/x/llama-server"; G.moteur_vulkan = lambda e: bool(e) and PC["vram"] > 0; cu = [13.5]; V.cuda = lambda: cu[0]; V.moteurs = lambda: {"base": "/x/llama-server", "cuda": "/y/llama-server"}

# --- toutes les cartes, de la série 20 à la série 50, avec 16, 32 et 64 Go de mémoire
CARTES = {"RTX 2050": 4, "RTX 2060": 6, "RTX 2060 12GB": 12, "RTX 2060 SUPER": 8, "RTX 2070": 8, "RTX 2070 SUPER": 8, "RTX 2080": 8, "RTX 2080 SUPER": 8, "RTX 2080 Ti": 11, "RTX 3050 6GB": 6, "RTX 3050": 8, "RTX 3050 Laptop GPU": 4, "RTX 3060": 12, "RTX 3060 Laptop GPU": 6, "RTX 3060 Ti": 8, "RTX 3070": 8, "RTX 3070 Ti": 8, "RTX 3080": 10, "RTX 3080 12GB": 12, "RTX 3080 Ti": 12, "RTX 3080 Ti Laptop GPU": 16, "RTX 3090": 24, "RTX 3090 Ti": 24,
          "RTX 4050 Laptop GPU": 6, "RTX 4060": 8, "RTX 4060 Ti": 8, "RTX 4060 Ti 16GB": 16, "RTX 4070": 12, "RTX 4070 SUPER": 12, "RTX 4070 Ti": 12, "RTX 4070 Ti SUPER": 16, "RTX 4080": 16, "RTX 4080 SUPER": 16, "RTX 4090": 24, "RTX 4090 Laptop GPU": 16, "RTX 5050": 8, "RTX 5060": 8, "RTX 5060 Ti": 8, "RTX 5060 Ti 16GB": 16, "RTX 5070": 12, "RTX 5070 Ti": 16, "RTX 5080": 16, "RTX 5090": 32, "RTX 5090 Laptop GPU": 24}
mal, vus = [], {}
for n, v in CARTES.items():
    for ram in (15.7, 31.2, 62.7):
        PC.update(gpu="NVIDIA GeForce " + n, vram=float(v), ram=ram); p = CA.plan(); b = G.PAR_CLE[p["base"]]; vus[(v, round(ram))] = (p["base"], tuple(p["metiers"].values()))
        if not V.GPU_NVIDIA.search(PC["gpu"]) or b[4] + 1 > v and not (V.experts(b) and ram > 31): mal.append((n, ram, p["base"]))
        if [k for k in p["metiers"].values() if ":" not in k and M.avis(G.PAR_CLE[k])] or v >= 8 and p["metiers"].get("dessiner") != "dessiner:zimage" or p["pc"]["conseils"]: mal.append((n, ram, p["metiers"], p["pc"]["conseils"]))
dire(not mal, "%d cartes, trois tailles de mémoire : un modèle de base qui tient, et des spécialistes sans ralentir" % len(CARTES), mal[:4]); dire(vus[(8, 31)][0] == "standard" and vus[(6, 31)][0] == "leger" and vus[(24, 31)][0] == "puissant" and vus[(4, 16)][0] == "leger", "4 et 6 Go : Équilibré. De 8 à 16 Go : Capable. À partir de 24 Go : Expert", {k: v[0] for k, v in vus.items()})
PC.update(gpu="NVIDIA GeForce RTX 4070", vram=12.0, ram=31.2); cu[0] = 11.8; dire("pilote" in CA.pc()["conseils"][0], "un pilote trop ancien se voit, et il le dit"); cu[0] = 13.5
FI = G.PAR_CLE; dire(V.longues(FI["standard"], dict(PC, vram=8.0)) == [] and V.longues(FI["standard"], PC) == [32768] and V.longues(FI["standard"], dict(PC, vram=16.0)) == [32768, 65536] and V.longues(FI["leger"], PC) == [], "les longues conversations ne s'essaient que si la carte a de la marge")

# --- le moteur NVIDIA officiel, sous Linux
if sys.platform == "linux":
    import urllib.request as UR
    def tar(F):
        b = io.BytesIO(); t = tarfile.open(fileobj=b, mode="w:gz"); [(lambda i: (setattr(i, "size", len(c)), t.addfile(i, io.BytesIO(c))))(tarfile.TarInfo(n)) for n, c in F.items()]; t.close(); return b.getvalue()
    A = {"llama-b9-bin-ubuntu-cuda-12.8-x64.tar.gz": tar({"llama-b9/llama-server": b"#!", "llama-b9/libggml-cuda.so": b"x"}), "cudart-llama-b9-bin-ubuntu-cuda-12.8-x64.tar.gz": tar({"cudart/libcudart.so.12": b"y"}), "llama-b9-bin-ubuntu-cuda-13.5-x64.tar.gz": b"", "cudart-llama-b9-bin-ubuntu-cuda-13.5-x64.tar.gz": b"", "llama-b9-bin-win-cuda-12.4-x64.zip": b""}
    vrai = UR.urlopen, G.telecharger, G.verifier; UR.urlopen = lambda *a, **k: io.BytesIO(json.dumps([{"assets": [{"name": n, "browser_download_url": n, "size": len(c)} for n, c in A.items()]}]).encode()); G.telecharger = lambda u, z, *a: (os.makedirs(os.path.dirname(z), exist_ok=True), open(z, "wb").write(A[u])); G.verifier = lambda *a: None
    cu[0] = 12.9; V.installer_cuda(); d_ = os.path.join(G.DOSSIER, "moteur-cuda", "llama-b9"); dire(sorted(os.listdir(d_)) == ["libcudart.so.12", "libggml-cuda.so", "llama-server"] and os.access(os.path.join(d_, "llama-server"), os.X_OK), "le moteur CUDA s'installe sous Linux, à la version que le pilote accepte, ses bibliothèques à côté", os.listdir(d_)); UR.urlopen, G.telecharger, G.verifier = vrai; cu[0] = 13.5
    dire(V.nvidia(), "une carte RTX sous Linux y a droit")

# --- la calibration, jouée
poser = lambda k: (os.makedirs(os.path.dirname(G.modele_local(FI[k])), exist_ok=True), open(G.modele_local(FI[k]), "wb").write(b"x")); VIT = {"mini": (900, 90), "leger": (700, 60), "standard": (500, 40), "puissant": (100, 9)}; JUSTE = [True]; relances = []
def mesurer():
    k = G.lire_etat()["actif"]; x = PU.lue(); G.ecrire_etat(puissance={"t": time.time(), "pc": PU.signature(), "modele": k, "carte": True, "lecture": VIT[k][0] * FI[k][4], "ecriture": VIT[k][1] * FI[k][4], "vus": dict(x.get("vus", {}), **{k: list(VIT[k])})})
def regler():
    relances.append(1); k = G.lire_etat()["actif"]
    if suite and suite.pop(0) == "question": raise ValueError("Essai arrêté : tu avais une question.")
    VIT[k] = (VIT[k][0] * gain[0], VIT[k][1] * gain[0]); x = {"moteur": "cuda", "lot": 1024, "fils": 8, "l": VIT[k][0], "v": VIT[k][1], "avant": [500, 40], "pc": V.signature(), "ctx": 32768}; G.ecrire_etat(profils={k: x}); return x
vrai_choisir = M.choisir
def choisir(m, v): vrai_choisir(m, v); m == "discuter" and G.ecrire_etat(actif=v, nom=FI[v][1], etape="pret")
PU.mesurer, V.regler, M.choisir, CA._juste, CA.PAUSE = mesurer, regler, choisir, (lambda: JUSTE[0]), .05; gain, suite = [1.5], []
def depart(k, palier="auto"): G.ecrire_etat(actif=k, nom=FI[k][1], etape="pret", ctx=16384, places=1, puissance={}, profils={}, calibrage={}); G.regler(palier=palier, calibre_base="", moteur="auto"); gain[0] = 1.5; VIT.update({"mini": (900, 90), "leger": (700, 60), "standard": (500, 40), "puissant": (100, 9)})
poser("leger"); poser("standard"); depart("leger"); r = CA.calibrer(); dire(r["base"] == "standard" and G.reglage()["palier"] == "standard" and "remplace" in r["faites"]["base"] and all(r["faites"].get(k) for k, _n in CA.PHASES) and "2 fois plus longues" in r["faites"]["reglages"] and CA.rapport(), "un meilleur modèle est là : il le prend, le mesure, règle le moteur et rend son rapport", r)
CA.revenir(); dire(G.reglage()["palier"] == "auto" and not CA.rapport() and G.lire_etat()["profils"] == {}, "« Revenir aux réglages d'avant » remet tout", G.reglage())
depart("leger", "leger"); r = CA.calibrer(); dire(r["base"] == "leger" and "ton choix" in r["faites"]["base"], "un modèle choisi à la main reste", r["faites"]); depart("standard"); gain[0] = .5; r = CA.calibrer(); dire("remis tes réglages" in r["faites"]["verif"] and G.lire_etat()["profils"] == {}, "pas mieux qu'avant : il remet tout", r["faites"])
depart("standard"); JUSTE[0] = False; dire("répondait faux" in leve(CA.calibrer) and G.lire_etat()["profils"] == {}, "il répond faux après : il remet tout, et le dit"); JUSTE[0] = True
depart("standard"); suite[:] = ["question", "question"]; relances.clear(); r = CA.calibrer(); dire(len(relances) == 3 and r["faites"]["reglages"], "une question l'interrompt : il reprend ensuite", (len(relances), r and r["faites"]))
depart("leger"); VIT["standard"] = (20, 3); r = CA.calibrer(); dire(r["base"] == "leger" and "trop lent" in r["faites"]["base"] and G.lire_etat()["actif"] == "leger", "le modèle prévu rame en vrai : il garde l'ancien", r["faites"])
depart("standard"); V.regler = lambda: (CA.arreter(), regler())[1]; r = CA.calibrer(); dire(r is None and CA._e["etape"] == "arrete" and G.lire_etat()["profils"] == {}, "« Arrêter » s'arrête et remet tout", CA._e); V.regler = regler
pris = []; vm, vp = M.manque, CA._prendre; M.manque = lambda k: 0 if k in pris or k in ("leger", "standard") else 7.0; CA._prendre = lambda K: (pris.extend(K), [])[1]; depart("standard"); r = CA.calibrer(True, ["standard", "dessiner:zimage"]); dire(pris == ["dessiner:zimage"] and "Z-Image" in r["faites"]["metiers"], "il ne télécharge que ce qui est coché", (pris, r["faites"]["metiers"])); M.manque, CA._prendre = vm, vp
import collections, shutil; du = shutil.disk_usage; shutil.disk_usage = lambda d: collections.namedtuple("U", "total used free")(1e12, 9e11, 2e10); dire("Il faut" in leve(CA.lancer, {"telecharger": True}), "pas assez de place : il le dit avant de commencer", leve(CA.lancer, {"telecharger": True})); shutil.disk_usage = du
G.ecrire_etat(etape="modele"); dire("prêt" in leve(CA.lancer), "son premier modèle n'est pas arrivé : il demande d'attendre"); G.ecrire_etat(etape="pret")
dire(all(CA.demandee(t) for t in ("calibre-toi", "Gustave, optimise-toi pour ce PC", "lance la calibration", "règle-toi pour mon serveur !")) and not any(CA.demandee(t) for t in ("calibre mon écran", "comment calibrer une caméra ?", "optimise ce texte")), "« calibre-toi » se dit aussi, sans confondre avec un écran")

# --- le tutoriel
TT.au_besoin(); dire(TT.a_ouvrir(), "première ouverture : il sera proposé"); x = TT.panneau(); dire(len(x["L"]) == 7 and x["total"] > 12 and {y["id"]: y["fait"] for c in x["L"] for y in c["L"]}["parcourir"] and not {y["id"]: y["fait"] for c in x["L"] for y in c["L"]}["moi"], "chaque étape dit si elle est faite", x)
from xiii import reglages as RE; ids = {y["id"] for y in RE.liste()}; dire(not [y["vers"] for c in x["L"] for y in c["L"] if y["vers"] and not y["vers"].startswith("geste:") and y["vers"] not in ids], "chaque bouton mène à une page qui existe", ids)
TT.ordonner({"faire": "moi", "prenom": "camille", "ville": "lyon"}); dire(SV.moi("Prénom") == "Camille" and SV.moi("Ville") == "Lyon" and leve(TT.ordonner, {"faire": "moi"}) and leve(TT.ordonner, {"faire": "vu", "id": "zz"}), "se présenter : retenu dans la mémoire"); TT.ordonner({"faire": "passer"}); TT.au_besoin(); dire(not TT.a_ouvrir(), "passé : il ne revient pas tout seul"); G.regler(tuto="a_voir"); SV.oublier and None if hasattr(SV, "oublier") else None

vues_ = next((a[7:] for a in sys.argv[1:] if a.startswith("--vues=")), "")
try: from playwright.sync_api import sync_playwright
except ImportError: print("INFO      pas de navigateur ici : la page n'est pas essayée"); fin()
s = L.ouvrir(0); G.ecrire_etat(calibrage={}, actif="standard", nom="Capable", etape="pret")
with sync_playwright() as w:
    b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []
    def page(l, h, m): g = b.new_context(viewport={"width": l, "height": h}, color_scheme=m).new_page(); g.on("pageerror", lambda e: X.append(str(e))); g.goto(L.adresse(s.server_port)); return g
    photo = lambda g, n: (g.wait_for_timeout(300), vues_ and g.screenshot(path=os.path.join(vues_, "pas-%s.png" % n)))
    g = page(1300, 860, "dark"); g.wait_for_selector("#tuto[open]", timeout=20000); photo(g, "tuto"); dire(g.locator("#tuto details").count() == 7 and g.locator("#tuto details[open]").count() == 1 and "Camille" in g.inner_text("#tutitre"), "première ouverture : il s'ouvre, un seul chapitre déplié", g.inner_text("#tuto"))
    g.click("#tuto summary >> text=Toi et lui"); g.wait_for_timeout(200); dire(g.locator("#tuto details[open]").count() == 1 and g.is_visible("#tuto input[aria-label='Ton prénom']"), "déplier un chapitre replie l'autre"); g.fill("#tuto input[aria-label='Ta ville']", "Beynes (78)"); g.click("#tuto .tmoi button"); g.wait_for_timeout(500); dire(SV.moi("Ville") == "Beynes (78)", "ville changée sur place", SV.moi("Ville")); photo(g, "tuto-perso")
    g.click("#tuto button[aria-label*='personnalité']"); g.wait_for_selector("#hub[open]"); dire(not g.locator("#tuto").count(), "un bouton mène à la bonne page"); g.keyboard.press("Escape"); g.wait_for_selector("#tuto[open]"); dire(g.locator("#tuto details[open] summary").inner_text().startswith("2") or "Toi et lui" in g.inner_text("#tuto details[open] summary"), "la page fermée, le tuto revient au même chapitre", g.inner_text("#tuto details[open] summary"))
    g.click("#tuto >> text=Passer le tuto"); g.wait_for_timeout(400); dire(G.reglage()["tuto"] == "passe" and not g.locator("#tuto").count(), "« Passer le tuto » : il ne reviendra pas", G.reglage().get("tuto")); g.reload(); g.wait_for_selector("#espace", state="attached"); g.wait_for_timeout(2500); dire(not g.locator("#tuto").count(), "même après un redémarrage")
    g.evaluate("ouvrirHub('tuto')"); g.wait_for_selector("#hupage .tch"); photo(g, "tuto-reglages"); dire(g.locator("#hupage .tch").count() == 7, "il reste dans les réglages")
    g.evaluate("montrerRub('calibrage')"); g.wait_for_selector("#hupage .cmodes"); photo(g, "calibrer"); dire("RTX 4070" in g.inner_text("#hupage") and g.locator(".cmodeles").is_hidden(), "la calibration montre ce PC"); g.click("#hupage .cmodes label >> nth=1"); photo(g, "calibrer-modeles"); dire("télécharger" in g.inner_text("#hupage .paire .fort") and "Go" in g.inner_text("#hupage .paire .fort") and g.locator(".cmodeles input").count() > 3, "et le poids exact avant de télécharger", g.inner_text("#hupage .paire .fort"))
    att_ = threading.Event() if "threading" in globals() else __import__("threading").Event(); V.regler = lambda: (V._e.update(etape="encours", dit="Essai 3 sur 12 : le moteur.", part=.4), att_.wait(6), regler())[2]; depart("standard"); g.click("#hupage .cmodes label >> nth=0"); g.click("#hupage .paire .fort"); g.wait_for_selector(".cphases .la >> text=Essai 3 sur 12", timeout=10000); photo(g, "en-cours"); dire(g.locator(".cphases li.fait").count() == 3, "chaque étape se coche en direct", g.inner_text(".cphases")); att_.set()
    g.wait_for_selector("#hupage >> text=Calibré le", timeout=15000); photo(g, "fini"); dire("Revenir aux réglages d'avant" in g.inner_text("#hupage"), "le rapport, et de quoi revenir en arrière", g.inner_text("#hupage")); g.context.close()
    G.regler(tuto="a_voir"); g = page(390, 800, "light"); g.wait_for_selector("#tuto[open]", timeout=20000); photo(g, "tel"); dire(g.evaluate("(() => { const d = document.getElementById('tuto'); return d.scrollWidth <= d.clientWidth + 1 && d.getBoundingClientRect().right <= innerWidth && d.getBoundingClientRect().bottom <= innerHeight; })()"), "rien ne déborde sur un écran étroit"); dire(not X, "aucune erreur dans la page", X); b.close()
fin()
