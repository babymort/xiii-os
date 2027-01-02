# OS XIII — comparer avec Claude sans savoir qui a écrit (AG9), et contrôler ses fiches (ID10). Claude et le modèle sont joués.
#   python3 tests/ecart.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]
# Application développée par Matthieu Lamotte.
import datetime as dt, json, os, shutil, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import alpha, cerveau as C, competences as K, distance as D, ecart as E, gustave as G, moteurs as M, oreille as O, page_locale as L, renfort as RF
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE et Claude : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def leve(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
def fin(): print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
def att(f, s=20):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(.05)
    return False
G.ecrire_etat(actif="standard", ctx=32768, nom="Capable", etape="pret", places=1); G.pret = G.repond = lambda: True; G.notifier = lambda *a, **k: None; O.veiller = lambda: None; D.pousser.envoyer = lambda *a, **k: None; C.moteur = lambda usage="chat": (G.API, "gustave", ""); G.regler(web="non")
os.makedirs(C.HISTO, exist_ok=True)
def conv(i, *Q): json.dump({"titre": "x", "messages": [{"role": "system", "content": "s"}] + [m for q in Q for m in ({"role": "user", "content": q}, {"role": "assistant", "content": "Oui."})]}, open(os.path.join(C.HISTO, "20270102-1000%02d-aaaa.json" % i), "w"))
BON = ["Comment rythmer une scène de poursuite avec trois caméras seulement ?", "Écris un mail à un client pour annoncer un retard de livraison", "Écris une fonction python qui compte les mots d'un texte"]
conv(1, BON[0], "et avec deux caméras tu ferais comment alors ?"); conv(2, BON[1], "Range mes fichiers du bureau par date s'il te plaît"); conv(3, BON[2], "Écris à jean.dupont@exemple.fr que le tournage est décalé"); conv(4, "Je me sens vraiment seul en ce moment et ça m'angoisse")
P = E.proposer(); dire({x["q"] for x in P if x["toi"]} == set(BON) and len(P) == 10 and {x["genre"] for x in P if x["toi"]} == {"discuter", "ecrire", "code"}, "ses vraies questions, sans les suites, les gestes sur le PC ni ce qui est personnel", [x["q"] for x in P if x["toi"]])
dire("Relie d'abord Claude" in leve(E.lancer, BON), "sans compte Claude : il dit où le relier"); RF.actives = lambda: ["claude"]; RF.repos = lambda k: 0
DIT = []; panne = [0]
def echanger(k, q, *a, **o):
    DIT.append(q)
    if panne[0] and len(DIT) > panne[0]: raise RF.Pas("limite atteinte")
    if "écris une demande courte" in q: return '```json\n{"questions": ["Range mes rushes", "Prépare ma scène"]}\n```'
    if '{"choix"' in q: return json.dumps({"choix": [1 if "Réponse 1 : AVEC" in b else 2 if i == 0 else 0 for i, b in enumerate(q.split("Demande ")[1:3])]})
    return "Réponse de Claude, avec **des détails**."
RF.echanger = echanger; C.Dialogue.tour = lambda d: {"role": "assistant", "content": "Réponse de GUSTAVE sur : " + next(m["content"] for m in reversed(d.messages) if m["role"] == "user")[:40]}
E.lancer(BON + [BON[0] + " bis", BON[1] + " bis", BON[1] + " ter", BON[1] + " quater"]); att(lambda: E._e["etape"] == "fini"); r = E.panneau(); dire(len(r["serie"]) == 7 and all(x["premier"] == "" and len(x["L"]) == 2 for x in r["serie"]) and all("GUSTAVE sur" in json.dumps(x["L"], ensure_ascii=False) for x in r["serie"]), "les deux répondent, et la page ne sait pas qui a écrit", r["serie"][:1]); dire(len(DIT) == 7 and "jean.dupont" not in str(DIT) and len([f for f in os.listdir(C.HISTO)]) == 4, "une demande à Claude par question, aucune conversation créée", len(DIT))
S = E.lire()["serie"]; [E.voter(i, "1" if (x["premier"] == "claude") == (x["genre"] == "ecrire") else "2") for i, x in enumerate(S)]; b = {x["genre"]: x for x in E.bilan()}; dire(b["ecrire"]["claude"] == 4 and b["ecrire"]["confier"] and "nettement" in b["ecrire"]["dit"] and "Trop peu" in b["code"]["dit"] and not b["code"]["confier"], "le bilan compte juste, et ne conclut pas sur trop peu", b); dire(E.panneau()["serie"][0]["premier"], "après le vote, on sait qui c'était")
dire(leve(E.confier, "code") and leve(E.voter, 99, "1") and leve(E.voter, 0, "x"), "un vote absurde ou trop rapide est refusé"); E.confier("ecrire"); dire(M.choisi("ecrire") == "compte:claude", "« Confier » règle le métier"); M.choisir("ecrire", "")
DIT.clear(); panne[0] = 2; E.lancer(BON); att(lambda: E._e["etape"] == "rate"); dire("après 2 questions" in E._e["dit"] and len(E.lire()["serie"]) == 2, "sa limite tombe au milieu : ce qui est fait reste", E._e); panne[0] = 0
import threading; stop = threading.Event(); C.Dialogue.tour = lambda d: (stop.wait(5), {"role": "assistant", "content": "Lent."})[1]; E.lancer(BON); E.arreter(); stop.set(); dire(att(lambda: E._e["etape"] == "arrete") and len(E.lire()["serie"]) < 2, "« Arrêter » arrête", E._e)

# --- les fiches
dire("pas encore de fiche" in leve(E.fiches), "aucune fiche : il dit comment en avoir"); d_ = K.dossier()
for n, t in (("rushes", "Ranger les rushes"), ("scene", "Préparer une scène")): os.makedirs(os.path.join(d_, n), exist_ok=True); open(os.path.join(d_, n, "SKILL.md"), "w", encoding="utf-8").write("---\nname: %s\ndescription: %s\norigine: apprise\n---\n# %s\n1. Regarde.\n2. Range.\n" % (n, t, t))
K._cache.clear(); alpha.dire = lambda d, o, s, q, *a, **k: "AVEC la fiche" if "Savoir-faire" in q else "sans la fiche"
for _ in range(2): DIT.clear(); E.fiches(); att(lambda: E._e["etape"] in ("fini", "rate"))
F = {x["id"]: x for x in E.panneau()["fiches"]}; dire(len(DIT) == 2 and F["rushes"]["r"] == "aide" and not F["rushes"]["inutile"] and len(os.listdir(d_)) >= 2, "deux demandes à Claude, à l'aveugle : la fiche utile est reconnue, rien n'est effacé", (len(DIT), F, E._e)); dire(E.inutile({"suite": ["aide", "egal", "gene"]}) and not E.inutile({"suite": ["gene"]}), "signalée inutile après deux essais de suite, pas un seul")

vues_ = next((a[7:] for a in sys.argv[1:] if a.startswith("--vues=")), "")
try: from playwright.sync_api import sync_playwright
except ImportError: print("INFO      pas de navigateur ici : la page n'est pas essayée"); fin()
s = L.ouvrir(0); E._garder(serie=[]); C.Dialogue.tour = lambda d: {"role": "assistant", "content": "Trois idées : commence large, resserre, puis coupe sur le mouvement."}
with sync_playwright() as w:
    b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; g = b.new_context(viewport={"width": 1300, "height": 860}).new_page(); g.on("pageerror", lambda e: X.append(str(e))); photo = lambda n: (g.wait_for_timeout(300), vues_ and g.screenshot(path=os.path.join(vues_, "ecart-%s.png" % n)))
    g.goto(L.adresse(s.server_port)); g.wait_for_selector("#espace", state="attached"); g.wait_for_timeout(600); g.evaluate("ouvrirHub('ecart')"); g.click("#hupage >> text=Choisir les questions"); g.wait_for_selector(".ecq label"); photo("questions"); [g.locator(".ecq input").nth(i).uncheck() for i in range(3, g.locator(".ecq input").count())]; dire("Poser 3 questions" in g.inner_text(".eczone"), "on voit ce qui part, et combien", g.inner_text(".eczone .paire")); g.click(".eczone .fort"); g.wait_for_selector(".ecduel .b button", timeout=15000); att(lambda: (g.wait_for_timeout(200), E._e["etape"] == "fini")[1]); g.wait_for_selector("#hupage >> text=1 sur 3", timeout=8000); photo("duel"); t = g.inner_text(".ecduel"); dire(g.evaluate("(() => { const a = [...document.querySelectorAll('.dpaire article')].map(x => x.getBoundingClientRect()); return a[0].width > 250 && Math.abs(a[0].top - a[1].top) < 2; })()"), "les deux réponses côte à côte, lisibles"); dire("Réponse 1" in t and "Claude\n" not in t.split("Réponse 1")[0], "le duel ne dit pas qui est qui", t)
    for i in range(3): g.click(".ecduel .b >> text=La première"); g.wait_for_timeout(500)
    photo("bilan"); dire("Ce que tes votes disent" in g.inner_text("#hupage") and g.locator("#hupage .ecduel .b").count() == 0, "trois votes, puis le bilan", g.inner_text("#hupage")[:600]); g.set_viewport_size({"width": 390, "height": 800}); g.wait_for_timeout(300); dire(g.evaluate("document.querySelector('#hupage').scrollWidth <= document.querySelector('#hupage').clientWidth + 1"), "rien ne déborde sur un écran étroit"); dire(not X, "aucune erreur dans la page", X); b.close()
fin()
