# OS XIII — « Pas bon » (CL4) : ranger une réponse ratée, la relire, la préparer pour Claude sans nom ni coordonnée. Sans modèle.
#   python3 tests/pouce.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]
# Application développée par Matthieu Lamotte.
import datetime as dt, json, os, shutil, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, distance as D, gustave as G, oreille as O, page_locale as L, pouce as P, souvenirs as SV
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, la classe : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def leve(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
def fin(): print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
G.ecrire_etat(actif="standard", ctx=32768, nom="Capable", etape="pret", places=1); G.pret = G.repond = lambda: True; G.notifier = lambda *a, **k: None; O.veiller = lambda: None; D.pousser.envoyer = lambda *a, **k: None; C.moteur = lambda usage="chat": (G.API, "gustave", "")
SV.retenir([(SV.TOI, "Prénom", "Théodore"), (SV.TOI, "Ville", "Beynes (78)")]); CID = "20270102-100000-aaaa"; os.makedirs(C.HISTO, exist_ok=True); REP = "Bonjour Théodore. À Cergy, il pleut. Écris à jean.dupont@exemple.fr ou au 06 12 34 56 78."
json.dump({"titre": "Météo", "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "Quel temps fait-il à Beynes ? Mon fichier est dans C:\\Users\\theo\\Documents"}, {"role": "assistant", "content": REP}]}, open(os.path.join(C.HISTO, CID + ".json"), "w"))
c = {"faire": "noter", "id": CID, "texte": REP, "raison": "faux"}; r = P.ordonner(c); P.ordonner(c); x = P.lire(); dire(len(x) == 1 and x[0]["avant"][-1]["qui"] == "toi" and x[0]["reponse"] == REP and r["L"][0]["raison"] == "faux", "rangée avec la question, une seule fois", x)
t = P.pour_claude([x[0]["id"]]); dire("C'est faux" in t and "Quel temps" in t and not [m for m in ("Théodore", "Beynes", "jean.dupont", "06 12", "theo\\") if m in t], "pour Claude : ni prénom, ni ville, ni mail, ni téléphone, ni dossier à son nom", t)
dire(leve(P.ordonner, dict(c, raison="x")) and leve(P.ordonner, dict(c, id="../x")) and leve(P.ordonner, {"faire": "copier", "ids": []}) and leve(P.ordonner, {"faire": "zz"}), "une demande absurde est refusée"); D.fil(CID).d.prive = True; dire("sans trace" in leve(P.ordonner, c), "une conversation sans trace n'y entre pas"); D.fil(CID).d.prive = False
if sys.platform != "win32": dire(os.stat(P._f()).st_mode & 0o77 == 0, "le fichier n'est lisible que par toi")
P.oublier(x[0]["id"]); dire(not P.lire() and "range ici" in P.resume(), "oublier la retire")
vues_ = next((a[7:] for a in sys.argv[1:] if a.startswith("--vues=")), "")
try: from playwright.sync_api import sync_playwright
except ImportError: print("INFO      pas de navigateur ici : la page n'est pas essayée"); fin()
s = L.ouvrir(0)
with sync_playwright() as w:
    b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; g = b.new_context(viewport={"width": 1300, "height": 860}, permissions=["clipboard-read", "clipboard-write"]).new_page(); g.on("pageerror", lambda e: X.append(str(e))); photo = lambda n: vues_ and g.screenshot(path=os.path.join(vues_, "pouce-%s.png" % n))
    g.goto(L.adresse(s.server_port)); g.wait_for_selector("#espace", state="attached"); g.evaluate("ouvrir('%s')" % CID); g.wait_for_selector(".sous >> text=Pas bon", timeout=15000); g.click(".sous >> text=Pas bon"); g.wait_for_selector(".menuici"); g.wait_for_timeout(200); photo("menu"); g.click(".menuici >> text=C'est faux"); g.wait_for_selector(".pasbon"); photo("range"); dire(len(P.lire()) == 1 and "Recommencer" in g.inner_text(".pasbon"), "un clic, une raison : rangée, et « Recommencer » est proposé", P.lire())
    g.evaluate("envoyer = t => { window.envoye = t; }"); g.click(".pasbon >> text=Recommencer"); dire("faux" in g.evaluate("window.envoye"), "« Recommencer » dit à GUSTAVE ce qui n'allait pas")
    g.evaluate("ouvrirHub('pouce')"); g.wait_for_selector("#hupage .rate"); g.click("#hupage >> text=Préparer pour Claude"); g.wait_for_selector("#hupage textarea:visible"); photo("page"); dire("réponse ratée" in g.input_value("#hupage textarea") and "Théodore" not in g.input_value("#hupage textarea"), "la page prépare le texte, à relire avant de copier"); g.click("#hupage >> text='Copier'"); g.wait_for_timeout(200); dire("réponse ratée" in g.evaluate("navigator.clipboard.readText()"), "et le copie")
    g.click("#hupage .rate summary span"); g.click("#hupage .rate >> text=Oublier"); g.click("dialog.sur[open] >> text='Oublier'"); g.wait_for_selector("#hupage >> text=Rien ici"); dire(not P.lire(), "oublier demande d'abord, puis retire"); dire(not X, "aucune erreur dans la page", X); b.close()
fin()
