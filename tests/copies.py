#!/usr/bin/env python3
# OS XIII — essayer dans une copie du projet, et la même demande à plusieurs IA (T9, T10). Les IA sont jouées ; les fichiers, Git et la page sont vrais.
#   python3 tests/copies.py [--vues=dossier]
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
from xiii import cerveau as C, changements as X, chantier as CH, copies as K, distance as D, equipe as EQ, gustave as G, page_locale as L, renfort as RF, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Copies : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False
RF.programme = lambda k: "/x" if k in ("claude", "chatgpt", "gemini") else None; RF.compte = lambda k: (True, "Connecté"); G.regler(renfort_ia=["claude", "chatgpt", "gemini"])
S = os.path.join(H, "Site"); os.makedirs(S); ec = lambda n, t, ou=S: open(os.path.join(ou, n), "w", encoding="utf-8").write(t); li = lambda n, ou=S: open(os.path.join(ou, n), encoding="utf-8").read() if os.path.exists(os.path.join(ou, n)) else None
ec("index.html", "un\n"); ec("autre.txt", "autre\n"); FAIRE = []
def demander(self, t, contexte=""):
    self.messages.append({"role": "user", "content": t}); self.arret = C.Arret(); k, self.force = self.force or "gustave", ""; self.renfort = k if k != "gustave" else ""; self.ecran.outil("%s lit index.html" % k); time.sleep(ATTEND)
    if self.dossier: ec("index.html", "par %s\n" % k, self.dossier)
    r = "## %s\n\nMa version de la page : %s." % (EQ.NOMS[k], {"claude": "sobre, un grand titre", "chatgpt": "avec une galerie", "gemini": "en deux colonnes"}.get(k, "simple")); self.messages.append(dict({"role": "assistant", "content": r}, **({"renfort": self.renfort} if self.renfort else {}))); self.ecran.reponse(r)
C.Dialogue.demander = demander; ATTEND = .1; finir = lambda f: [time.sleep(.03) for _ in range(300) if f.occupe]
def refus(f, dit, t):
    try: f(); dire(False, t)
    except K.Pas as e: dire(dit in str(e), t, str(e))
f = D.fil("cp-1", True); refus(lambda: K.creer(f), "dossier", "sans dossier choisi, rien à copier"); f.travailler(S); f.d.messages += [{"role": "user", "content": "Bonjour"}, {"role": "assistant", "content": "Bonjour."}]; f.garder()
n = K.creer(f); c = K.de(n.id); dire(c["ou"].startswith(K.racine()) and li("index.html", c["ou"]) == "un\n" and [m["content"] for m in n.d.messages[1:]] == ["Bonjour", "Bonjour."] and n.d.dossier == c["ou"], "la copie a les fichiers et la conversation", c["ou"]); refus(lambda: K.creer(n), "déjà", "pas de copie de copie")
n.demander("Change"); finir(n); ec("neuf.txt", "neuf\n", c["ou"]); os.remove(c["ou"] + "/autre.txt"); dire(li("index.html") == "un\n" and li("index.html", c["ou"]) == "par gustave\n", "le projet n'est pas touché pendant l'essai"); F, Z = K.bilan(c); dire(sorted(F) == ["autre.txt", "index.html", "neuf.txt"] and not Z, "on sait ce qui changerait", (F, Z))
ec("index.html", "à la main\n"); refus(lambda: K.garder(n.id), "index.html", "changé des deux côtés : rien n'est écrasé"); dire(li("index.html") == "à la main\n" and li("neuf.txt") is None, "rien du tout n'a bougé"); ec("index.html", "un\n"); r = K.garder(n.id); dire(li("index.html") == "par gustave\n" and li("neuf.txt") == "neuf\n" and li("autre.txt") is None and not os.path.exists(c["ou"]) and K.de(n.id) is None, "garder : les fichiers reviennent dans le projet, la copie s'efface", r)
g = f.d.messages[-1]["changements"]; dire(g["n"] == 3 and f.d.messages[-2]["content"] == "Change", "et la conversation d'origine le sait", f.d.messages[-2:]); [X.remettre(f.id, g["id"], x) for x in ("index.html", "neuf.txt", "autre.txt")]; dire(li("index.html") == "un\n" and li("neuf.txt") is None and li("autre.txt") == "autre\n", "tout s'annule ensuite")
n = K.creer(f); c = K.de(n.id); K.jeter(n.id); dire(not os.path.exists(c["ou"]) and not D.fil(n.id) and li("index.html") == "un\n", "jeter : la copie et sa conversation disparaissent"); d = K.lire(); d["copies"]["faux"] = dict(c, ou=S); K._ecrire(d); refus(lambda: K.jeter("faux"), "pas une copie", "jamais un dossier que GUSTAVE n'a pas créé"); dire(os.path.exists(S), "le projet est toujours là"); d = K.lire(); d["copies"].pop("faux", None); K._ecrire(d)
if CH._exe("git"):
    R = os.path.join(H, "Depot"); os.makedirs(R); gi = lambda *a: subprocess.run(["git", "-C", R, "-c", "user.name=x", "-c", "user.email=x@x", *a], capture_output=True, text=True).stdout; gi("init", "-q"); ec("a.txt", "a\n", R); ec("b.txt", "b\n", R); gi("add", "-A"); gi("commit", "-qm", "un"); ec("b.txt", "b en cours\n", R); h = D.fil("cp-2", True); h.travailler(R); n = K.creer(h); c = K.de(n.id)
    dire(li("b.txt", c["ou"]) == "b en cours\n" and li("a.txt", c["ou"]) == "a\n" and "worktree" in gi("worktree", "list", "--porcelain"), "un dépôt Git : la copie a aussi le travail pas encore enregistré"); ec("a.txt", "a neuf\n", c["ou"]); K.garder(n.id); dire(li("a.txt", R) == "a neuf\n" and li("b.txt", R) == "b en cours\n" and gi("worktree", "list").count("\n") == 1, "garder ne ramène que ce qui a changé", gi("worktree", "list"))
# --- à plusieurs
refus(lambda: K.duel(f, "Fais", ["claude"]), "deux", "il faut deux IA"); i = K.duel(f, "Fais la page", ["claude", "chatgpt", "gemini"])["id"]; [time.sleep(.05) for _ in range(300) if any(x["etat"] != "fini" for x in K.etat_duel(i)["L"])]; E = K.etat_duel(i)["L"]; dire([x["nom"] for x in E] == ["Claude", "ChatGPT", "Gemini"] and all(x["changements"]["n"] == 1 and x["copie"] for x in E) and li("index.html") == "un\n", "trois IA, trois copies, le projet intact", E)
K.choisir(i, E[1]["fil"]); dire(li("index.html") == "par chatgpt\n" and "galerie" in f.d.messages[-1]["content"] and f.d.messages[-1]["renfort"] == "chatgpt" and f.d.messages[-1]["changements"]["n"] == 1 and f.d.messages[-2]["content"] == "Fais la page" and not K.lire()["copies"] and not os.listdir(K.racine()), "garder une réponse : ses fichiers viennent, les autres copies s'effacent", (li("index.html"), f.d.messages[-3:], K.lire()["copies"])); refus(lambda: K.choisir(i, E[0]["fil"]), "déjà", "un seul choix")
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    ATTEND = 1.2; ec("index.html", "un\n"); L.ouvrir(0); port = L.port_ouvert() or L._ici[0].server_port
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1320, "height": 860}); Er = []; p.on("pageerror", lambda e: Er.append(str(e))); p.goto(L.adresse(port)); p.wait_for_selector("#tout:not([hidden])"); p.evaluate("ouvrir('cp-1')"); p.wait_for_selector("#fil .rep"); vue = lambda n: vues and (os.makedirs(vues, exist_ok=True), p.wait_for_timeout(300), p.screenshot(path="%s/%s.png" % (vues, n)))
        p.keyboard.press("Control+k"); p.keyboard.type("copie du projet"); p.wait_for_timeout(200); p.keyboard.press("Enter"); p.wait_for_selector("#copie"); dire("Site" in p.inner_text("#copie"), "un bandeau dit qu'on est dans une copie", p.inner_text("#copie")); p.fill("#texte", "Change le titre"); p.keyboard.press("Enter"); p.wait_for_selector(".chg >> nth=-1", timeout=8000); p.wait_for_timeout(500); vue("copie"); p.click("#copie .fort"); p.wait_for_selector("dialog.sur[open]"); vue("garder"); p.click("dialog.sur .fort"); p.wait_for_timeout(900); dire(li("index.html") == "par gustave\n" and not p.locator("#copie").count(), "« Garder » ramène les fichiers", li("index.html"))
        p.keyboard.press("Control+k"); p.keyboard.type("plusieurs"); p.wait_for_timeout(200); p.keyboard.press("Enter"); p.wait_for_selector(".duel-choix[open]"); p.fill("#dutexte", "Refais la page d'accueil"); vue("duel-choix"); p.click(".duel-choix .fort"); p.wait_for_selector(".duel-un >> nth=2"); vue("duel-travaille"); p.wait_for_selector(".duel-un .fort:not([disabled]) >> nth=2", timeout=20000); vue("duel"); p.click(".duel-un[aria-label=Claude] .fort"); p.click("dialog.sur .fort"); p.wait_for_timeout(1200); dire(li("index.html") == "par claude\n" and "sobre" in p.inner_text("#fil") and not p.locator(".duel").count(), "la réponse gardée prend sa place", li("index.html")); dire(not Er, "sans erreur dans la page", Er); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
