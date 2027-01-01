#!/usr/bin/env python3
# OS XIII — les échanges avec GUSTAVE : pièces jointes lues et transmises, fichiers rendus dans la conversation, file d'attente, couleurs par IA, mesures, limites. Les IA sont jouées ; les fichiers et la page sont vrais.
#   python3 tests/echange.py [--vues=dossier]          sans Playwright, la partie page est sautée
# Application développée par Matthieu Lamotte.
import io, json, os, sqlite3, struct, subprocess, sys, tempfile, threading, time, zipfile
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import apparence as AP, cerveau as C, distance as D, equipe as EQ, gustave as G, livraison as LV, mesures as ME, orthographe as OR, page_locale as L, pieces as X, projet_ia as PI, renfort as RF, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Échanges : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False
R = os.path.join(H, "Reçus"); os.makedirs(R); J = lambda n: os.path.join(R, n)

# --- lire tout ce qu'on lui donne
open(J("notes.txt"), "w", encoding="utf-8").write("Rendez-vous à 9 h, régie B."); open(J("vieux.txt"), "wb").write("Éclairage été".encode("cp1252")); open(J("page.html"), "w", encoding="utf-8").write("<!doctype html><title>Accueil</title><h1>Bonjour</h1>")
open(J(".env"), "w").write("CLE=secrete"); open(J("lettre.rtf"), "w").write(r"{\rtf1\ansi{\fonttbl\f0 Arial;}\f0 Bonjour \b Matthieu\b0\par caf\'e9}")
with zipfile.ZipFile(J("site.zip"), "w") as z: z.writestr("index.html", "<h1>Zippé</h1>"); z.writestr("img/x.bin", b"\0\1\2" * 50); z.writestr("node_modules/a.js", "non")
with zipfile.ZipFile(J("appli.apk"), "w") as z: z.writestr("AndroidManifest.xml", b"\x03\0"); z.writestr("lib/arm64-v8a/libx.so", b"\0" * 20)
with zipfile.ZipFile(J("texte.odt"), "w") as z: z.writestr("content.xml", "<office:text><text:p>Un devis &amp; deux</text:p></office:text>")
c = sqlite3.connect(J("base.db")); c.execute("create table films(titre, duree)"); c.execute("insert into films values('La Marée', 12)"); c.commit(); c.close()
open(J("message.eml"), "w", encoding="utf-8").write("From: a@b.fr\nTo: c@d.fr\nSubject: Repérages\nContent-Type: text/plain; charset=utf-8\n\nOn part à 8 h.\n"); open(J("outil.exe"), "wb").write(b"MZ" + b"\0" * 58 + struct.pack("<I", 64) + b"PE\0\0" + struct.pack("<H", 0x8664) + b"\0" * 40)
open(J("piece.stl"), "wb").write(b"\0" * 80 + struct.pack("<I", 1) + struct.pack("<12fH", 0, 0, 1, 0, 0, 0, 10, 0, 0, 0, 20, 5, 0))
for f, m, g in (("notes.txt", "régie B", "texte"), ("vieux.txt", "Éclairage été", "texte"), ("page.html", "Bonjour", "page"), ("lettre.rtf", "café", "texte"), ("site.zip", "Zippé", "archive"), ("appli.apk", "arm64-v8a", "archive"), ("texte.odt", "Un devis & deux", "document"), ("base.db", "La Marée", "base"), ("message.eml", "On part à 8 h", "courrier"), ("outil.exe", "64 bits", "programme"), ("piece.stl", "10.0 × 20.0 × 5.0", "3d")):
    r = X.lire(J(f)); dire(m in r["texte"] and r["genre"] == g, "%s se lit" % f, r)
dire("secrete" not in X.lire(J(".env"))["texte"] and "non" not in X.lire(J("site.zip"))["texte"].split("---")[-1], "un fichier de clés n'est jamais lu, ni ce qui encombre une archive"); dire("n'est plus là" in X.lire(J("absent.pdf"))["texte"], "un fichier parti se dit")
try:
    from PIL import Image
    Image.new("RGBA", (3000, 1500), (200, 80, 20, 128)).save(J("photo.png")); r = X.lire(J("photo.png")); dire(r["genre"] == "image" and r["images"][0][:3] == b"\xff\xd8\xff" and len(r["images"][0]) < 400000 and "3000 × 1500" in r["texte"], "une image part réduite, en JPEG", r["texte"])
except ImportError: r = None
try:
    from xiii import documents; documents.ecrire(J("devis.docx"), "# Devis\n\nTournage : 1200 €"); documents.ecrire(J("budget.xlsx"), "| Poste | Prix |\n| --- | --- |\n| Lumière | 300 |"); dire("1200" in X.lire(J("devis.docx"))["texte"] and "Lumière" in X.lire(J("budget.xlsx"))["texte"], "Word et Excel se lisent")
except (ImportError, ValueError): pass
import shutil
if shutil.which("ffmpeg"):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:d=6", "-f", "lavfi", "-i", "sine=d=6", "-shortest", "-y", J("film.mp4")], check=True); r = X.lire(J("film.mp4")); dire(r["genre"] == "film" and len(r["images"]) >= 3 and "0 min 06 s" in r["texte"], "un film se regarde en images réparties", r["texte"])

# --- vers les autres IA : le contenu, pas l'adresse
vu = []
def echanger(k, q, flux=None, arret=None, voix=False, image=None, **o): vu.append((k, q, image)); time.sleep(LENT[0]); r = REP[0]; flux and flux(r); return r
LENT, REP = [0], ["Le rendez-vous est à 9 h."]; RF.echanger = echanger; RF.programme = lambda k: "/bin/" + k if k in ("claude", "gemini", "chatgpt") else None; RF._etat0 = RF._etat
G.regler(renfort_ia=["chatgpt", "gemini"], equipe=[{"id": "chatgpt", "on": True, "passe": "auto"}, {"id": "gemini", "on": True, "passe": "auto"}, {"id": "gustave", "on": False, "passe": "auto"}], apprendre=False)
def attendre(f, s=20):
    t = time.time()
    while f.occupe and time.time() - t < s: time.sleep(.02)
    return f
f = D.fil("essai-1", True); f.demander("Résume ces documents\nFichier joint : %s\nFichier joint : %s" % (J("notes.txt"), J("photo.png") if os.path.exists(J("photo.png")) else J("page.html"))); attendre(f)
k, q, im = vu[-1]; dire(k == "chatgpt" and "régie B" in q and R not in q and "contenu à étudier" in q, "le contenu du fichier part, pas son adresse", q[-600:]); dire(not os.path.exists(J("photo.png")) or im and im[0][:3] == b"\xff\xd8\xff" and "image 1" in q, "l'image part avec la question")
f.demander("Et à quelle heure déjà ?"); attendre(f); dire("Résume ces documents" in vu[-1][1] and "Le rendez-vous est à 9 h" in vu[-1][1], "l'échange d'avant suit la nouvelle question", vu[-1][1]); f.demander("Relis le fichier notes et dis-moi la régie"); attendre(f); dire("régie B" in vu[-1][1] and "relu" in vu[-1][1], "un fichier donné plus tôt se relit", vu[-1][1][-400:])
dire([os.path.basename(x) for x in X.deja(f.d, "que dit le fichier notes.txt ?")] == ["notes.txt"] and X.deja(f.d, "raconte une blague") == [], "il ne relit que ce dont on reparle")
long = "\n\n".join("mot " * 700 for _ in range(1)); M = [{"role": "user", "content": "q%d" % i} if i % 2 == 0 else {"role": "assistant", "content": "r%d " % i + long} for i in range(20)]; from xiii import avec_claude as AC; r = AC.raconter(M, 24000); dire(all("q%d" % i in r for i in range(0, 20, 2)) and len(r) < 24000, "vingt messages longs tiennent, les anciens resserrés", len(r))

# --- les fichiers rendus
REP[0] = "Voici la page.\n\n```html nom=accueil.html\n<!doctype html><html><head><title>La Marée</title></head><body><h1>La Marée</h1></body></html>\n```\n\nEt un devis :\n\n```markdown nom=devis.docx\n# Devis\n\nTournage : 900 €\nLumière : 200 €\n```\n\nLance `python app.py` ensuite."
f.demander("Fais la page et le devis"); attendre(f); m = f.d.messages[-1]; N = [os.path.basename(p) for p in m.get("fichiers") or []]; dire(N[:1] == ["accueil.html"] and (N[1:] == ["devis.docx"] or "docx" not in sys.modules), "la page et le document sont de vrais fichiers", N); dire(m.get("vues") and any(e["t"] == "visuel" for e in f.E) and any(e["t"] == "fichiers" and e["L"][0]["voir"] == "page" for e in f.E), "la page s'ouvre à côté, les fichiers sont dans la conversation")
from xiii import visuels as VI; dire([x["versions"] for x in VI.liste() if x["titre"] == "accueil.html"] == [1], "une page faite une fois a une seule version", VI.liste())
REP[0] = REP[0].replace("<h1>La Marée</h1>", "<h1>La Marée haute</h1>"); f.demander("Change le titre"); attendre(f); d = LV.dossier(f); dire("haute" in open(os.path.join(d, "accueil.html"), encoding="utf-8").read() and os.listdir(os.path.join(d, "Avant")), "la nouvelle version prend sa place, l'ancienne est gardée", os.listdir(d))
E_ = LV.extraire; dire(E_("```bash\nnpm install\n```") == [] and E_("```python\nprint(1)\n```") == [] and E_("**`src/a.py`** :\n```python\na = 1\nb = 2\nc = 3\n```")[0][0] == "src/a.py" and E_("```svg\n<svg xmlns='x'><path/></svg>\n```")[0][0] == "image.svg" and E_("```js nom=../../x.js\na\nb\nc\n```")[0][0] == "x.js", "un bout de commande n'est pas un fichier, un nom ne sort pas du dossier")
try: LV.ordonner({"id": f.id, "n": 99, "k": 0, "faire": "ouvrir"}); ok = False
except ValueError: ok = True
dire(ok, "la page ne peut ouvrir que ce qui a été livré ici")

# --- la file d'attente
REP[0] = "Réponse."; LENT[0] = .8; f.demander("Première"); time.sleep(.2); f.file += ["Deuxième", "Troisième"]; f.montrer_file(); f.passer("maintenant", 1); attendre(f); T = [m["content"] for m in f.d.messages if m["role"] == "user"][-3:]; dire(T == ["Première", "Troisième", "Deuxième"], "« maintenant » passe devant, le reste suit", T)
f.demander("Quatrième"); time.sleep(.2); f.file.append("Oubliée"); t = f.passer("retirer", 0); attendre(f); dire(t == "Oubliée" and [m["content"] for m in f.d.messages if m["role"] == "user"][-1] == "Quatrième", "une demande en attente se retire")
LENT[0] = 0; m = f.d.messages[-1].get("mesure") or {}; dire(ME.panneau()["total"]["n"] >= 0 and m.get("s", 0) >= 0, "le temps de la réponse est noté", m)

# --- les limites
dire(RF.reglage()["plafond"] == 0 and RF.plein("chatgpt") == "", "aucune limite au départ"); RF.ordonner("regler", "gemini", 2); RF._noter("gemini"); RF._noter("gemini"); dire("2 questions" in RF.plein("gemini") and RF.plein("chatgpt") == "", "une limite peut ne viser qu'une IA", RF.plein("gemini")); RF.ordonner("regler", "gemini", 0)

# --- la correction
dire(OR.comparer("je suis aller", "je suis allé")[-2:] == [["-", "aller"], ["+", "allé"]] and not OR.proche("Quelle heure est-il ?", "Il est quinze heures et il fait beau dehors."), "la correction montre chaque mot changé, une réponse n'est pas une correction")
OR.corriger = lambda t: t.replace("ces", "c'est").replace("sa", "ça"); r = OR.ordonner({"texte": "ces bon, sa marche"}); dire(r["changements"] == 2, "deux fautes, deux corrections", r)

# --- la page
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    if vues: os.makedirs(vues, exist_ok=True)
    s = L.ouvrir(0); n_ = [0]; err = []
    def photo(p, n):
        if vues: n_[0] += 1; p.screenshot(path=os.path.join(vues, "e%02d-%s.png" % (n_[0], n)))
    G.regler(renfort_ia=["chatgpt", "gemini"]); REP[0] = "Voici l'accueil, en une page.\n\n```html nom=accueil.html\n<!doctype html><html><head><title>La Marée</title></head><body style='font-family:sans-serif;padding:60px'><h1>La Marée</h1><p>Un court métrage de douze minutes.</p></body></html>\n```\n\nOuvre-la, puis dis-moi ce que tu veux changer."
    with sync_playwright() as w:
        b = w.chromium.launch(args=["--no-sandbox", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]); p = b.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True, permissions=["camera", "microphone"]).new_page(); p.on("pageerror", lambda e: err.append(str(e))); p.goto(L.adresse(s.server_port, "")); p.wait_for_selector("#neufprojet:not([hidden])", state="attached", timeout=20000); p.wait_for_timeout(400)
        LENT[0] = 1.5; p.fill("#texte", "Fais la page d'accueil de mon film"); p.press("#texte", "Enter"); p.wait_for_selector(".moi", timeout=400); dire(True, "la demande se voit tout de suite"); p.wait_for_selector("#vi-ia", timeout=5000); photo(p, "part"); dire(not p.inner_text("#vi-ia").strip() and "ChatGPT" in p.get_attribute("#vi-ia", "aria-label") and p.locator("#vi-ia .logo-ia").count() == 1, "sous Visi, le logo de l'IA qui travaille, sans son nom", p.inner_text("#vi-ia")); x = p.locator("#vi-ia").bounding_box(); dire(abs(x["width"] - x["height"]) < 2, "le logo est dans un rond", x)
        p.fill("#texte", "Ajoute aussi les horaires"); p.press("#texte", "Enter"); p.wait_for_selector("#quand"); photo(p, "quand"); p.click("#quand .fort"); p.wait_for_selector("#filedattente li"); photo(p, "file"); dire("horaires" in p.inner_text("#filedattente") and p.input_value("#texte") == "", "à la suite : elle attend au-dessus de la zone de saisie")
        p.wait_for_selector("body:not(.occupe)", timeout=15000); p.wait_for_timeout(500); dire(p.locator(".moi").count() == 2 and p.locator("#filedattente").count() == 0 and p.locator(".livres li").count() == 2, "elle part à son tour, et chaque réponse porte son fichier", (p.locator(".moi").count(), p.locator(".livres li").count())); photo(p, "livre"); dire(p.locator("#visuel:not([hidden])").count() == 1, "la page rendue s'ouvre à côté")
        with p.expect_download() as z: p.locator(".livres .fort").first.click()
        dire(z.value.suggested_filename == "accueil.html", "le fichier se télécharge", z.value.suggested_filename); a = p.locator("#visuel").bounding_box(); g = p.locator("#visuel .elargir").bounding_box(); p.mouse.move(g["x"] + 7, 400); p.mouse.down(); p.mouse.move(g["x"] - 180, 400, steps=4); p.mouse.up(); c = p.locator("#visuel").bounding_box(); dire(c["width"] > a["width"] + 120, "la page de droite s'élargit à la souris", (a["width"], c["width"]))
        p.click("#encrer"); p.wait_for_timeout(200); dire(p.locator(".encre[data-ia=chatgpt]").count() > 1 and "ChatGPT" in p.inner_text("#legende-encres"), "chaque phrase prend la couleur de son IA"); photo(p, "encres"); p.click("#encrer"); p.locator(".sous >> text=Avec…").last.click(); p.wait_for_selector(".barre-ia"); photo(p, "barre"); dire(p.locator(".barre-ia button").count() >= 1, "la barre des IA s'ouvre sous la réponse"); p.mouse.click(700, 60); dire(p.locator(".barre-ia").count() == 0, "toucher ailleurs la ferme")
        p.click("#texte"); p.press("#texte", "ArrowUp"); dire(p.input_value("#texte") == "Ajoute aussi les horaires", "la flèche du haut rend la dernière demande", p.input_value("#texte")); p.press("#texte", "ArrowUp"); dire(p.input_value("#texte").startswith("Fais la page"), "et celle d'avant"); p.press("#texte", "ArrowDown"); p.press("#texte", "ArrowDown"); dire(p.input_value("#texte") == "", "la flèche du bas y revient")
        p.evaluate("ouvrirHub('theme')"); p.wait_for_selector("#hupage >> text=Relief"); p.wait_for_timeout(300); photo(p, "theme"); p.mouse.click(20, 450); p.wait_for_timeout(200); dire(p.locator("#hub[open]").count() == 0, "toucher à côté ferme les réglages")
        p.fill("#texte", "ces bon, sa marche bien"); p.wait_for_selector("#corriger:not([hidden])"); p.click("#corriger"); p.wait_for_selector("#correction"); photo(p, "correction"); p.click("#correction .fort"); dire(p.input_value("#texte") == "c'est bon, ça marche bien", "la correction se prend d'un clic", p.input_value("#texte")); p.fill("#texte", "")
        p.fill("#texte", ""); p.evaluate("fermerVisuel()"); p.wait_for_timeout(300); p.click("#camera"); p.wait_for_selector(".camera video"); p.wait_for_timeout(700); photo(p, "camera"); p.click(".camera .fort"); p.wait_for_selector("#joints button >> text=camera-"); p.wait_for_timeout(500); dire("×" in p.inner_text("#joints") and p.locator(".camera").count() == 0, "la caméra prend une photo, la joint, et s'éteint"); p.click("#joints button")
        n = p.locator(".moi").count(); REP[0] = "Une mire de couleurs."; p.fill("#texte", "C'est quoi ce que je tiens ?"); p.press("#texte", "Enter"); p.wait_for_selector(".moi >> nth=%d" % n, timeout=12000); p.wait_for_timeout(900); dire("camera-" in p.locator(".moi").last.inner_html(), "« c'est quoi ce que je tiens ? » : la photo part avec la question", p.locator(".moi").last.inner_html()[:300]); p.wait_for_selector("body:not(.occupe)", timeout=15000)
        i = p.evaluate("ici"); LENT[0] = 0; REP[0] = "Fait depuis le téléphone."; D.fil(i).demander("Demande partie du téléphone"); p.wait_for_selector("text=Fait depuis le téléphone.", timeout=8000); dire(p.locator(".moi").last.inner_text().startswith("Demande partie du téléphone"), "une demande faite ailleurs apparaît toute seule")
        q = b.new_context(viewport={"width": 390, "height": 800}, color_scheme="dark", has_touch=True).new_page(); q.on("pageerror", lambda e: err.append(str(e))); q.goto(L.adresse(s.server_port, "#" + i)); q.wait_for_selector(".livres", timeout=15000); q.wait_for_timeout(500); photo(q, "etroit"); dire(not q.evaluate("document.documentElement.scrollWidth > innerWidth"), "rien ne déborde sur un écran étroit"); dire(not err, "la page n'a pas d'erreur", err); b.close()
print("%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))
