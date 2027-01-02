# OS XIII — les IA de cette conversation : une case par IA reliée et par modèle installé, toutes cochées au départ. Sans modèle.
#   python3 tests/choix_ia.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]
# Application développée par Matthieu Lamotte.
import datetime as dt, json, os, shutil, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import alpha, cerveau as C, distance as D, fils, gustave as G, images as IM, moteurs as MT, oreille as O, page_locale as L, parcourir as PC, renfort as RF, videos as VD
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, choix des IA : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def leve(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
G.ecrire_etat(actif="standard", ctx=32768, nom="Capable", etape="pret", places=1); G.pret = G.repond = lambda: True; G.notifier = lambda *a, **k: None; G.materiel = lambda: {"ram": 31.0, "avx2": True, "vram": 12, "gpu": "RTX 4070", "coeurs": 12}; O.veiller = lambda: None; C.moteur = lambda usage="chat": (G.API, "gustave", ""); D.pousser.envoyer = lambda *a, **k: None
RF.programme = lambda k: "/x" if k in ("claude", "gemini") else None; G.regler(renfort_ia=["claude", "gemini"], web="non")
K = [k for k in MT.ORDRE["code"].split() if k in G.PAR_CLE and "code" in (MT.fiche(k).get("metiers") or ())][:2]; LA = set(K); MT.present = lambda k, metier="": k in LA; IM.present = lambda k: k == "rapide"; VD.present = lambda k: False; MT.cohabite = lambda *a: True

d = C.Dialogue(type("E", (), {"voix": False, "__getattr__": lambda s, n: lambda *a, **k: None})()); V = MT.locaux(d); dire({x["id"] for x in V} == LA | {"rapide"} and all(x["on"] and x["dit"] for x in V), "tout ce qui est installé est dans la liste, et coché", V)
G.regler(melange={"code": K[0]}); dire(MT.voulu("code") == K[0], "au départ, le spécialiste choisi sert"); MT.ecarter([K[0]]); dire(MT.voulu("code") != K[0] and MT.prendre("code") is None or MT.voulu("code") == K[-1], "décoché ici : un autre prend sa place, ou le modèle de base", MT.voulu("code"))
MT.ecarter(LA); dire(MT.voulu("code") == "" and MT.prendre("code") is None and PC.libre() == "" and not alpha.chef(d), "tous décochés : le modèle de base répond seul", (MT.voulu("code"), alpha.chef(d)))
import threading; R_ = []; f = threading.Thread(target=lambda: R_.append(MT.voulu("code"))); f.start(); f.join(); dire(R_ == [K[0]], "une autre conversation, au même moment, garde les siennes", R_)
MT.ecarter(list(IM.MODELES)); dire("décoché" in leve(IM.choisir), "le modèle qui dessine est décoché : il le dit", leve(IM.choisir)); MT.ecarter(); dire(IM.choisir() in IM.MODELES, "recoché : il dessine")

s = L.ouvrir(0); os.makedirs(C.HISTO, exist_ok=True); F = os.path.join(C.HISTO, "20270102-100000-aaaa.json"); json.dump({"titre": "Essai", "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "Bonjour"}, {"role": "assistant", "content": "Bonjour."}]}, open(F, "w"))
def att(g, js, timeout=8000):
    for _ in range(timeout // 100):
        if g.evaluate(js): return
        g.wait_for_timeout(100)
    raise SystemExit("Jamais vrai : " + js + " · " + g.inner_text("#iasdit"))
vues_ = next((a[7:] for a in sys.argv[1:] if a.startswith("--vues=")), "")
def fin(): print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
try: from playwright.sync_api import sync_playwright
except ImportError: print("INFO      pas de navigateur ici : la page n'est pas essayée"); fin()
with sync_playwright() as w:
    b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []
    for l_, h_, mode_ in ((1300, 860, "dark"), (390, 800, "light")):
        g = b.new_context(viewport={"width": l_, "height": h_}, color_scheme=mode_).new_page(); g.on("pageerror", lambda e: X.append(str(e))); g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvririas:visible", timeout=20000); n = 1 + len(V) + 2
        dire(g.text_content("#iasdit") == "%d IA" % n and g.evaluate("(() => { const a = document.getElementById('ouvrireffort').getBoundingClientRect(), b = document.getElementById('ouvririas').getBoundingClientRect(); return Math.abs(a.top - b.top) < 2 && b.left >= a.right - 1 && b.right <= innerWidth && document.documentElement.scrollWidth <= innerWidth; })()"), "%d : le bouton est juste à côté de « Réflexion », sans rien déborder" % l_, g.inner_text("#iasdit")); vues_ and g.screenshot(path=os.path.join(vues_, "ias-barre%d.png" % l_))
        g.click("#ouvririas"); g.wait_for_selector("#ias[open] input"); dire(g.locator("#ialiste input").count() == n and g.locator("#ialiste input:checked").count() == n, "%d : une case par IA, toutes cochées" % l_, g.inner_text("#ias")); vues_ and g.wait_for_timeout(300); vues_ and g.screenshot(path=os.path.join(vues_, "ias%d.png" % l_))
        if l_ > 1000:
            c = g.locator("#ialiste label", has_text=G.PAR_CLE[K[0]][1]).locator("input"); c.uncheck(); att(g, "document.getElementById('iasdit').textContent === '%d IA sur %d'" % (n - 1, n)); g.wait_for_timeout(2500); dire(not c.is_checked(), "conversation neuve : le choix tient, même quand la page se rafraîchit"); g.evaluate("document.getElementById('ias').close()")
            g.evaluate("ouvrir('20270102-100000-aaaa')"); att(g, "ici === '20270102-100000-aaaa'"); att(g, "document.getElementById('iasdit').textContent === '%d IA'" % n, timeout=8000); g.click("#ouvririas"); c.uncheck(); g.locator("#ialiste label", has_text="Gemini").locator("input").uncheck(); att(g, "document.getElementById('iasdit').textContent === '%d IA sur %d'" % (n - 2, n), timeout=8000); j = json.load(open(F))
            dire(j.get("sans") == [K[0]] and [x["id"] for x in j["equipe"] if not x["on"]] == ["gemini"], "une conversation ouverte : gardé avec elle, et avec elle seule", (j.get("sans"), j.get("equipe")))
            g.locator("#ialiste label").first.locator("input").uncheck(); att(g, "document.querySelectorAll('#ialiste input:disabled').length === %d" % len(V), timeout=8000); dire(True, "GUSTAVE décoché : ses spécialistes aussi, ils travaillent sous ses ordres"); vues_ and g.screenshot(path=os.path.join(vues_, "ias-sans.png"))
            g.locator("#ialiste label", has_text="Claude").locator("input").click(); g.wait_for_timeout(500); dire("au moins une" in g.inner_text("#iaerreur") and g.locator("#ialiste label", has_text="Claude").locator("input").is_checked(), "la dernière case ne se décoche pas", g.inner_text("#iaerreur"))
            g.click("#iatout"); att(g, "document.getElementById('iasdit').textContent === '%d IA'" % n, timeout=8000); dire(not json.load(open(F)).get("sans"), "« Tout cocher » remet tout")
        g.context.close()
    dire(not X, "aucune erreur dans la page", X); b.close()
fin()
