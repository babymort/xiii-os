# OS XIII — dossiers et fusion de conversations (GL18), réponses côte à côte (GC7), curseur avant et après (NV5).
#   python3 tests/rangement.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
import struct, zlib
from xiii import cerveau as C, distance as D, equipe as EQ, fils as FI, gustave as G, hybride as HY, images as IM, oreille as O, page_locale as L, renfort as RF
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, rangement : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; O.veiller = lambda: None; G.regler(puissance_vue=1)
def png(p, l, h, c): r = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d)); open(p, "wb").write(b"\x89PNG\r\n\x1a\n" + r(b"IHDR", struct.pack(">IIBBBBB", l, h, 8, 2, 0, 0, 0)) + r(b"IDAT", zlib.compress((b"\0" + bytes(c) * l) * h)) + r(b"IEND", b""))

# --- d'où vient une image
cap = os.path.join(H, "Jeu", "captures"); os.makedirs(cap); [png(os.path.join(cap, n + ".png"), 400, 250, c) for n, c in (("20270101-100000-ordinateur", (200, 80, 60)), ("20270101-100001-telephone", (9, 9, 9)), ("20270101-110000-ordinateur", (60, 120, 200)))]; neuve = os.path.join(cap, "20270101-110000-ordinateur.png")
dire(IM.avant_de(neuve).endswith("100000-ordinateur.png") and IM.avant_de(os.path.join(cap, "20270101-100000-ordinateur.png")) == "", "une capture se compare à la précédente du même appareil"); png(os.path.join(H, "a.png"), 300, 200, (1, 2, 3)); png(os.path.join(H, "a (retouchée) 2.png"), 200, 200, (90, 90, 90)); dire(IM.avant_de(os.path.join(H, "a (retouchée) 2.png")) == os.path.join(H, "a.png") and IM.avant_de(os.path.join(H, "a.png")) == "", "une retouche, à sa photo d'origine")

# --- dossiers et fusion
def conv(i, titre, *M):
    os.makedirs(C.HISTO, exist_ok=True); json.dump({"titre": titre, "messages": [{"role": "system", "content": "s"}] + [{"role": r, "content": c} for r, c in M]}, open(os.path.join(C.HISTO, i + ".json"), "w", encoding="utf-8"))
conv("20270101-090000-aaaa", "Teaser", ("user", "Une idée de teaser ?"), ("assistant", "Un plan unique.")); conv("20270101-100000-bbbb", "Affiche", ("user", "Et l'affiche ?"), ("assistant", "Fond noir.")); conv("20270101-110000-cccc", "Courses", ("user", "Liste ?"), ("assistant", "Pain."))
FI.classer("20270101-090000-aaaa", " Court  métrage "); dire(FI.classer("20270101-100000-bbbb", "court metrage") == "Court métrage" and len(set(FI.dossiers().values())) == 1, "le même nom, écrit autrement, reste un seul dossier", FI.dossiers()); R = FI.ranger([]); dire({x["id"][-4:] for x in R} == {"aaaa", "bbbb"} and all(x["dossier"] == "Court métrage" for x in R), "une vieille conversation rangée reste visible", R)
n = FI.fusionner(D.fil("20270101-100000-bbbb"), "20270101-090000-aaaa"); d = json.load(open(os.path.join(C.HISTO, n + ".json"), encoding="utf-8")); dire([m["content"] for m in d["messages"][1:]] == ["Une idée de teaser ?", "Un plan unique.", "Et l'affiche ?", "Fond noir."] and d["titre"] == "Teaser + Affiche" and len(FI.archivees()) == 2 and FI.dossiers()[n] == "Court métrage" and all(os.path.exists(os.path.join(C.HISTO, x + ".json")) for x in FI.archivees()), "deux conversations en font une, dans l'ordre, et les originales restent", d)
try: FI.fusionner(D.fil(n), n); dire(False, "pas avec elle-même")
except ValueError: dire(True, "pas avec elle-même")
FI.renommer_dossier("Court métrage", "Film"); dire(set(FI.dossiers().values()) == {"Film"}, "un dossier se renomme")

# --- côte à côte
RF.actives = lambda: ["claude", "chatgpt"]; RF.repos = lambda k: 0; G.regler(hybride={"on": True, "mode": "comparer", "avec": ["claude", "chatgpt"]}); EQ.demander = lambda d, k, q, *a, **kw: "Réponse de %s." % k
class Ecran:
    voix = False
    def __getattr__(s, n): return lambda *a, **k: None
d = C.Dialogue(Ecran()); r = HY.repondre(d, "Quel objectif pour un portrait ?"); dire("### Claude\nRéponse de claude." in r and "### ChatGPT" in r and [v.get("cote") for v in d.voix] == [True, True] and EQ.hybride()["mode"] == "comparer", "les deux réponses, sans résumé", (r, d.voix)); G.regler(hybride={}); RF.actives = lambda: []

def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    vues = next((a[7:] for a in sys.argv if a.startswith("--vues=")), ""); vues and os.makedirs(vues, exist_ok=True); s = L.ouvrir(0); i = "20270101-120000-dddd"
    conv(i, "Essai d'images", ("user", "Retouche"), ("assistant", "Voilà."), ("user", "Compare"), ("assistant", "### Claude\nUn 85 mm.\n\n### ChatGPT\nUn 50 mm.")); p = os.path.join(C.HISTO, i + ".json"); d = json.load(open(p)); d["messages"][2]["images"] = [neuve, os.path.join(H, "a (retouchée) 2.png"), os.path.join(H, "a.png")]; d["messages"][4].update(renfort="hybride", voix=[{"par": "claude", "texte": "Un 85 mm, pour la perspective.", "cote": True}, {"par": "chatgpt", "texte": "Un 50 mm, plus polyvalent.", "cote": True}]); json.dump(d, open(p, "w"))
    with sync_playwright() as w:
        b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; g = b.new_context(viewport={"width": 1240, "height": 1000}).new_page(); g.on("pageerror", lambda e: X.append(str(e))); photo = lambda n: vues and (g.wait_for_timeout(500), g.screenshot(path=os.path.join(vues, n + ".png")))
        g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvriroral", state="attached", timeout=15000); g.wait_for_selector(".dossier summary >> text=Film"); dire(g.locator(".dossier .conv").count() == 1 and "Teaser + Affiche" in g.inner_text(".dossier"), "le dossier est dans la liste")
        g.locator("#liste >> text=Courses").first.click(button="right"); g.click("text=Mettre dans un dossier"); g.wait_for_selector(".choix-dossier >> text=Film"); photo("dossier-choix"); g.fill("dialog[open] input", "Maison"); g.click("dialog[open] >> text=Garder"); g.wait_for_selector(".dossier summary >> text=Maison"); dire(FI.dossiers()["20270101-110000-cccc"] == "Maison", "ranger par un clic droit")
        g.locator("#liste >> text=Courses").first.click(button="right"); g.click("text=Fusionner avec"); g.click(".choix-dossier >> text=Essai d'images"); g.wait_for_selector("#fil >> text=Liste ?"); dire("Retouche" in g.inner_text("#fil"), "fusionner depuis la liste"); g.evaluate("ouvrir('%s')" % i); g.wait_for_selector(".cote section >> nth=1"); dire(g.locator(".cote section").count() == 2 and g.locator(".cote section").nth(0).bounding_box()["y"] == g.locator(".cote section").nth(1).bounding_box()["y"], "deux colonnes, l'une à côté de l'autre"); photo("cote")
        dire(g.locator(".aa").count() == 2 and g.locator("a.photo").count() == 1, "le curseur n'apparaît que s'il y a une image d'avant"); g.locator(".aa").first.scroll_into_view_if_needed(); g.locator(".aa input").first.focus(); [g.keyboard.press("ArrowRight") for _ in range(20)]; dire(g.evaluate("document.querySelector('.aa').style.getPropertyValue('--x')") == "70%", "il se déplace, au clavier aussi"); dire("Voir l'image d'avant" in g.locator(".aa-bloc").nth(1).inner_text(), "une image recadrée bascule d'un bouton"); photo("avant-apres")
        g.set_viewport_size({"width": 390, "height": 840}); photo("cote-tel"); dire(g.evaluate("document.documentElement.scrollWidth <= innerWidth"), "rien ne déborde sur un téléphone", g.evaluate("[...document.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).slice(0, 6).map(e => e.tagName + '#' + e.id + '.' + e.className)")); dire(not X, "aucune erreur dans la page", X); b.close()
page()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
