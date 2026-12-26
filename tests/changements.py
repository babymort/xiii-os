#!/usr/bin/env python3
# OS XIII — ce qu'une réponse a changé dans les fichiers (T2, T3) : le suivi, le retour d'un passage ou d'un fichier, le retour à une réponse, et la page. Le modèle est joué ; les fichiers, Git et la page sont vrais.
#   python3 tests/changements.py [--vues=dossier]          sans Playwright, la partie page est sautée
# Application développée par Matthieu Lamotte.
import json, os, subprocess, sys, tempfile, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = [*map(os.path.abspath, ICI)]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, changements as X, chantier as CH, distance as D, gustave as G, majordome as MJ, page_locale as L, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Changements : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False
S = os.path.join(H, "Site"); os.makedirs(S + "/css"); ec = lambda n, t: (os.makedirs(os.path.dirname(os.path.join(S, n)), exist_ok=True), open(os.path.join(S, n), "w", encoding="utf-8", newline="").write(t)); li = lambda n: open(os.path.join(S, n), encoding="utf-8", newline="").read() if os.path.exists(os.path.join(S, n)) else None
A1 = "".join("ligne %d\n" % i for i in range(1, 41)); ec("index.html", A1); ec("css/s.css", "h1{color:red}\r\nh2{color:blue}\r\n"); ec(".env", "CLE=secret"); open(S + "/logo.png", "wb").write(b"\x89PNG\0\1\2")
FAIRE = []
def demander(self, t, contexte=""): self.messages.append({"role": "user", "content": t}); self.arret = C.Arret(); FAIRE.pop(0)(); self.messages.append({"role": "assistant", "content": "Fait : " + t}); self.ecran.reponse("Fait : " + t)
C.Dialogue.demander = demander
def jouer(f, t, faire): FAIRE[:] = [faire]; f.demander(t); [time.sleep(.02) for _ in range(500) if f.occupe]; return f.d.messages[-1].get("changements")
f = D.fil("essai-1", True); f.travailler(S)
def un(): ec("index.html", A1.replace("ligne 3\n", "ligne trois\n").replace("ligne 30\n", "ligne trente\nligne trente bis\n")); ec("css/s.css", "h1{color:green}\r\nh2{color:blue}\r\n"); ec("neuf.txt", "tout neuf\n"); ec(".env", "CLE=autre"); open(S + "/logo.png", "wb").write(b"\x89PNG\0\1\3")
c = jouer(f, "Change trois choses", un); dire(c and c["n"] == 4 and (c["plus"], c["moins"]) == (5, 3), "les fichiers touchés par la réponse sont relevés", c); v = X.voir(f.id, c["id"]); d = {x["f"]: x for x in v["L"]}
dire(".env" not in d and "secret" not in json.dumps(v), "un fichier de clés n'est ni suivi ni montré", list(d)); dire([b["k"] for b in d["index.html"]["blocs"]] == [0, 1] and ["-", 3, "ligne 3"] in d["index.html"]["blocs"][0]["l"] and ["+", 31, "ligne trente bis"] in d["index.html"]["blocs"][1]["l"], "ligne par ligne, avec leurs numéros", d["index.html"]["blocs"]); dire(d["neuf.txt"]["etat"] == "neuf" and d["logo.png"]["genre"] == "autre", "nouveau fichier et image reconnus")
x = X.remettre(f.id, c["id"], "index.html", 0); dire("ligne 3\n" in li("index.html") and "trente bis" in li("index.html") and x["remis"] == [0], "un passage se remet, l'autre reste"); X.remettre(f.id, c["id"], "index.html", 0, True); dire("ligne trois" in li("index.html"), "et se reprend"); X.remettre(f.id, c["id"], "index.html"); dire(li("index.html") == A1, "tout le fichier d'un coup")
X.remettre(f.id, c["id"], "css/s.css"); dire(li("css/s.css") == "h1{color:red}\r\nh2{color:blue}\r\n", "les fins de ligne de Windows sont gardées", li("css/s.css")); X.remettre(f.id, c["id"], "neuf.txt"); dire(li("neuf.txt") is None, "un nouveau fichier remis disparaît"); X.remettre(f.id, c["id"], "neuf.txt", None, True); dire(li("neuf.txt") == "tout neuf\n", "et revient"); X.remettre(f.id, c["id"], "logo.png"); dire(open(S + "/logo.png", "rb").read()[-1] == 2, "une image aussi")
ec("css/s.css", "à la main\n")
try: X.remettre(f.id, c["id"], "css/s.css"); dire(False, "changé à la main : rien n'est écrasé")
except X.Pas as e: dire("encore changé" in str(e) and li("css/s.css") == "à la main\n", "changé à la main : rien n'est écrasé", str(e))
for m in ({"faire": "voir", "fil": "../x", "id": c["id"]}, {"faire": "voir", "fil": f.id, "id": "../../etc"}, {"faire": "remettre", "fil": f.id, "id": c["id"], "f": "../../x"}):
    try: X.ordonner(m); dire(False, "demande piégée refusée", m)
    except X.Pas: dire(True, "demande piégée refusée")

# --- revenir à une réponse
g = D.fil("essai-2", True); ec("index.html", "zéro\n"); g.travailler(S); jouer(g, "Un", lambda: ec("index.html", "un\n")); jouer(g, "Deux", lambda: (ec("index.html", "deux\n"), ec("deux.txt", "2"))); dire(jouer(g, "Sans rien toucher", lambda: None) is None, "une réponse qui ne touche à rien ne montre rien"); jouer(g, "Trois", lambda: os.remove(S + "/deux.txt"))
r = X.ordonner({"faire": "avant", "fil": g.id, "n": 1}); dire(r["fichiers"] == ["deux.txt", "index.html"] and r["suite"], "avant de revenir, on sait ce qui va changer", r); r = X.ordonner({"faire": "revenir", "fil": g.id, "n": 1}); dire(li("index.html") == "un\n" and li("deux.txt") is None and len(g.d.messages) == 9, "les fichiers reviennent, la conversation reste", (li("index.html"), r))
dire(X.ordonner({"faire": "defaire", "fil": g.id, "ids": r["ids"]})["n"] == len(r["faits"]) and li("index.html") == "deux\n", "un retour s'annule"); g.d.claude = {"fil": "x"}; r = X.ordonner({"faire": "revenir", "fil": g.id, "n": 3, "conversation": True}); k = json.load(open(g.ou(r["copie"]), encoding="utf-8")); dire(li("deux.txt") == "2" and len(g.d.messages) == 5 and len(k["messages"]) == 9 and k["titre"].startswith("Suite de") and g.d.claude is None, "avec la conversation : la suite est dans une copie, et Claude ne se souvient pas de ce qui n'existe plus", (len(g.d.messages), k["titre"]))
i = k["messages"][-1]["changements"]["id"]; dire(X.voir(r["copie"], i)["L"][0]["f"] == "deux.txt", "la copie garde ses changements"); r = X.ordonner({"faire": "revenir", "fil": g.id, "n": -1}); dire(li("index.html") == "zéro\n", "revenir avant la première question", li("index.html"))
h = D.fil("essai-3", True); h.travailler(S); h.d.prive = True; dire(jouer(h, "Secret", lambda: ec("p.txt", "x")) is None and not os.path.exists(X._rep(h.id)), "sans trace : rien n'est gardé"); D.fil("essai-4", True); h = D.fil("essai-4"); dire(X.avant(h) is None, "sans dossier choisi : rien n'est suivi")
# --- dans un dépôt Git
if CH._exe("git"):
    R = os.path.join(H, "Depot"); os.makedirs(R); gi = lambda *a: subprocess.run(["git", "-C", R, "-c", "user.name=x", "-c", "user.email=x@x", *a], capture_output=True); gi("init", "-q"); open(R + "/a.txt", "w").write("a\n"); open(R + "/b.txt", "w").write("b\n"); open(R + "/.gitignore", "w").write("sortie/\n"); gi("add", "-A"); gi("commit", "-qm", "un"); open(R + "/b.txt", "w").write("b sale\n")
    g = D.fil("essai-5", True); g.travailler(R)
    def deux(): open(R + "/a.txt", "w").write("a changé\n"); os.makedirs(R + "/sortie"); open(R + "/sortie/x", "w").write("x"); gi("add", "a.txt"); gi("commit", "-qm", "deux")
    c = jouer(g, "Change et enregistre", deux); v = X.voir(g.id, c["id"]); dire([x["f"] for x in v["L"]] == ["a.txt"] and ["-", 1, "a"] in v["L"][0]["blocs"][0]["l"], "un dépôt Git : seulement ce que la réponse a changé, même enregistré", [x["f"] for x in v["L"]]); X.remettre(g.id, c["id"], "a.txt"); dire(open(R + "/a.txt").read() == "a\n" and open(R + "/b.txt").read() == "b sale\n", "et le reste ne bouge pas")
t0 = time.time(); B = os.path.join(H, "Gros"); [(os.makedirs("%s/%d" % (B, i), exist_ok=True), [open("%s/%d/%d.txt" % (B, i, j), "w").write("x%d\n" % j * 50) for j in range(100)]) for i in range(20)]; g = D.fil("essai-6", True); g.travailler(B); t0 = time.time(); X.avant(g); t1 = time.time(); X.avant(g); t2 = time.time(); dire(t2 - t1 < 1, "2 000 fichiers : %.2f s la première fois, %.2f s ensuite" % (t1 - t0, t2 - t1)); [open("%s/%d.bin" % (B, i), "wb").truncate(1 << 20) for i in range(90)]; dire(X.avant(g) is None, "un dossier trop gros n'est pas suivi")
X.oublier("essai-1"); dire(not os.path.exists(X._rep("essai-1")), "effacer la conversation efface ses changements")

try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    ec("index.html", A1); [os.path.exists(os.path.join(S, n)) and os.remove(os.path.join(S, n)) for n in ("neuf.txt", "p.txt", "deux.txt")]; ec("css/s.css", "h1{color:red}\r\nh2{color:blue}\r\n"); f = D.fil("page-1", True); f.travailler(S); jouer(f, "Refais le titre", un); srv = L.ouvrir(0) or L._ici[0]; port = srv.server_port if hasattr(srv, "server_port") else L.port_ouvert()
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1320, "height": 860}); E = []; p.on("pageerror", lambda e: E.append(str(e))); p.on("console", lambda m: m.type == "error" and "Failed to load" not in m.text and E.append(m.text)); p.goto(L.adresse(port)); p.wait_for_selector("#tout:not([hidden])"); p.evaluate("ouvrir('page-1')"); p.wait_for_selector(".chg")
        def vue(n): vues and (os.makedirs(vues, exist_ok=True), p.wait_for_timeout(300), p.screenshot(path="%s/%s.png" % (vues, n)))
        dire("4 fichiers changés" in p.inner_text(".chg"), "la réponse porte sa carte", p.inner_text(".chg")); p.click(".chg"); p.wait_for_selector(".chg-f"); dire(p.locator(".chg-f").count() == 4 and p.locator(".chg-l.pl").count() == 5, "le détail s'ouvre à côté"); vue("detail")
        p.click(".chg-f[aria-label='index.html'] .chg-b:nth-of-type(1) .petit"); p.wait_for_selector(".chg-b.remis"); dire("ligne 3\n" in li("index.html"), "« Remettre ce passage » change le fichier"); p.click(".chg-f[aria-label='index.html'] .chg-b:nth-of-type(2) .chg-l.pl .chg-num >> nth=0"); p.fill(".chg-note textarea", "Écris-le en chiffres"); vue("remarque"); p.keyboard.press("Enter"); p.wait_for_selector(".chg-bas:not([hidden])"); vue("remarque-gardee")
        FAIRE[:] = [lambda: ec("index.html", "réponse\n")]; p.click(".chg-bas .fort"); p.wait_for_selector(".moi >> nth=1"); [time.sleep(.05) for _ in range(100) if f.occupe]; q = f.d.messages[-2]["content"]; dire("index.html, ligne 30" in q and "Écris-le en chiffres" in q, "les remarques repartent à l'IA avec leur ligne", q); p.wait_for_selector(".chg >> nth=1")
        p.wait_for_timeout(400); p.locator(".moi .petit", has_text="Revenir avant").last.click(); p.wait_for_selector("dialog.sur[open]"); vue("revenir"); dire("index.html" in p.inner_text("dialog.sur"), "revenir : la question dit quels fichiers"); p.click("dialog.sur .fort"); p.wait_for_timeout(900); dire(p.locator("#fil .moi").count() == 1 and "trente bis" in li("index.html"), "la conversation et les fichiers sont revenus", (p.locator("#fil .moi").count(), li("index.html")[:40])); vue("revenu"); dire(p.locator("text=Suite de").count() > 0, "la suite est dans la liste des conversations")
        p.set_viewport_size({"width": 390, "height": 800}); p.click(".chg"); p.wait_for_selector(".chg-f"); vue("telephone"); dire(p.evaluate("document.documentElement.scrollWidth") <= 390, "rien ne déborde sur un écran de téléphone"); p.emulate_media(color_scheme="dark"); vue("telephone-sombre"); dire(not E, "la page n'a pas d'erreur", E[:3]); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
