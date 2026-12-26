#!/usr/bin/env python3
# OS XIII — la barre de commandes, le PC gardé éveillé pendant un travail, et la reprise d'un travail coupé (T6, T7, T8). GUSTAVE est vraiment tué en plein travail, puis relancé.
#   python3 tests/reprise.py [--vues=dossier]
# Application développée par Matthieu Lamotte.
import json, os, subprocess, sys, tempfile, time
if "--victime" in sys.argv: os.environ["HOME"] = os.environ["USERPROFILE"] = sys.argv[sys.argv.index("--victime") + 1]; MORT = True
else: MORT = False
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.environ["HOME"] if MORT else os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = [*map(os.path.abspath, ICI)]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import avis as AV, cerveau as C, changements as X, distance as D, gustave as G, page_locale as L, reprise as R, veillee as W, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Reprise : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; S = os.path.join(H, "Site"); recu = []
def demander(self, t, contexte=""):
    self.messages.append(dict({"role": "user", "content": t}, **({"contexte": contexte} if contexte else {}))); self.arret = C.Arret(); recu.append((t, contexte))
    if MORT: self.ecran.outil("Claude écrit un.txt"); open(S + "/un.txt", "w").write("un\n"); self.ecran.outil("Claude lit deux.txt"); print("pret", flush=True); time.sleep(60)
    time.sleep(.3); self.messages.append({"role": "assistant", "content": "Terminé."}); self.ecran.reponse("Terminé.")
C.Dialogue.demander = demander
if MORT: f = D.fil(sys.argv[sys.argv.index("--fil") + 1], True); "--prive" in sys.argv and setattr(f.d, "prive", True); f.travailler(S); f.demander("Écris les trois fichiers"); time.sleep(60); sys.exit()
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); os.makedirs(S)
def tuer(fil, *plus):
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; p = subprocess.Popen([sys.executable, os.path.abspath(__file__), *a, "--victime", H, "--fil", fil, *plus], stdout=subprocess.PIPE, text=True); p.stdout.readline(); time.sleep(.3); p.kill(); p.wait()
tuer("tue-1"); dire(os.path.exists(R._f("tue-1")) and not os.path.exists(os.path.join(C.HISTO, "tue-1.json")), "GUSTAVE tué en plein travail : la fiche reste"); T = R.recenser(); f = D.fil("tue-1"); m = f and f.d.messages[-1]
dire(len(T) == 1 and f and f.d.messages[-2]["content"] == "Écris les trois fichiers" and m["coupe"]["fait"] == ["Claude écrit un.txt", "Claude lit deux.txt"] and not os.path.exists(R._f("tue-1")), "au redémarrage, la question retrouve sa conversation, avec ce qui était fait", (T, m)); dire(m.get("changements", {}).get("noms") == ["un.txt"], "et les fichiers déjà changés", m)
dire(R.recenser() == [], "une seule fois"); R.reprendre(f); [time.sleep(.05) for _ in range(100) if f.occupe]; dire(recu[-1][0] == "Écris les trois fichiers" and "ne le refais pas" in recu[-1][1] and "Claude écrit un.txt" in recu[-1][1] and "un.txt" in recu[-1][1].split("Fichiers déjà changés")[1] and f.d.messages[-1]["content"] == "Terminé." and sum(x["content"] == "Écris les trois fichiers" for x in f.d.messages) == 1, "reprendre : l'IA sait ce qui est fait, et la question n'est posée qu'une fois", recu[-1]); dire(not os.listdir(R._rep()), "un travail fini ne laisse pas de fiche")
try: R.reprendre(f); dire(False, "rien à reprendre deux fois")
except R.Pas: dire(True, "rien à reprendre deux fois")
tuer("tue-2", "--prive"); dire(not os.path.exists(R._f("tue-2")), "sans trace : aucune fiche"); tuer("tue-3"); d = json.load(open(R._f("tue-3"))); d["pid"] = os.getppid(); json.dump(d, open(R._f("tue-3"), "w")); dire(R.recenser() == [], "un autre GUSTAVE y travaille encore : on n'y touche pas"); d["pid"] = 999999 if sys.platform != "win32" else 4000000; json.dump(d, open(R._f("tue-3"), "w"))
G.regler(reprise="auto"); recu.clear(); R.veiller(); [time.sleep(.05) for _ in range(100) if not recu or D.fil("tue-3").occupe]; dire(recu and D.fil("tue-3").d.messages[-1]["content"] == "Terminé." and any("reprends" in x["titre"] for x in AV.liste()["L"]), "« Reprendre tout seul » le fait au démarrage, et le dit", (recu, AV.liste())); G.regler(reprise="demander")
# --- éveillé
[time.sleep(.1) for _ in range(120) if W._fil[0]]; vus = []; W._poser = lambda: (vus.append("tenu"), lambda: vus.append("lâché"))[1]; W.batterie = lambda: None; g = D.fil("ev-1", True); g.demander("Travaille"); time.sleep(.15); dire(vus == ["tenu"] and W.tenue(), "le PC est gardé éveillé pendant la réponse", vus); [time.sleep(.05) for _ in range(100) if g.occupe]; g.demander("Encore"); [time.sleep(.05) for _ in range(100) if g.occupe]; dire(vus == ["tenu"], "deux questions de suite : il ne lâche pas entre les deux", vus); [time.sleep(.1) for _ in range(80) if len(vus) < 2]; dire(vus == ["tenu", "lâché"], "puis il peut se rendormir", vus)
W.batterie = lambda: 12; g.demander("Travaille"); time.sleep(.2); dire(len(vus) == 2, "batterie presque vide : il laisse le PC dormir", vus); [time.sleep(.05) for _ in range(100) if g.occupe]; time.sleep(4.3); W.batterie = lambda: None; G.regler(eveil=False); g.demander("Travaille"); time.sleep(.2); dire(len(vus) == 2, "éteint dans les réglages : rien", vus); G.regler(eveil=True); [time.sleep(.05) for _ in range(100) if g.occupe]
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    tuer("tue-4"); R.recenser(); h = D.fil("page-1", True); h.d.messages += [{"role": "user", "content": "Prépare le planning du tournage à Lyon"}, {"role": "assistant", "content": "Trois jours, dont une nuit."}]; h.garder(); L.ouvrir(0); port = L.port_ouvert() or L._ici[0].server_port
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1200, "height": 820}); E = []; p.on("pageerror", lambda e: E.append(str(e))); p.goto(L.adresse(port)); p.wait_for_selector("#tout:not([hidden])"); vue = lambda n: vues and (os.makedirs(vues, exist_ok=True), p.wait_for_timeout(300), p.screenshot(path="%s/%s.png" % (vues, n)))
        p.keyboard.press("Control+k"); p.wait_for_selector("dialog.pal[open]"); p.wait_for_selector("#palliste >> text=planning"); vue("palette"); prem = lambda: p.inner_text("#palliste [aria-selected=true]"); p.keyboard.type("them"); p.wait_for_timeout(150); dire(prem().startswith("Thème"), "« them » trouve le réglage du thème", prem()); vue("palette-reglage"); p.keyboard.press("Enter"); p.wait_for_selector("#hub[open]"); dire("Thème" in p.inner_text("#hupage"), "et Entrée l'ouvre"); p.keyboard.press("Escape")
        p.keyboard.press("Control+k"); p.keyboard.type("plann lyo"); p.wait_for_timeout(200); dire("planning du tournage" in prem(), "deux bouts de mots retrouvent une conversation", prem()); p.keyboard.press("Enter"); p.wait_for_selector(".rep"); dire("Trois jours" in p.inner_text("#fil"), "et l'ouvre"); p.keyboard.press("Control+k"); p.keyboard.type("nuit"); p.wait_for_timeout(700); dire("planning" in p.inner_text("#palliste"), "un mot dit dans une réponse la retrouve aussi", p.inner_text("#palliste")); p.keyboard.press("Control+a"); p.keyboard.type("zzz qqq xxx"); p.wait_for_timeout(300); dire("Rien de ce nom" in p.inner_text("#palliste"), "rien trouvé : elle le dit"); p.keyboard.press("Escape"); p.wait_for_timeout(200); dire(not p.locator("dialog.pal").count(), "Échap la ferme")
        p.evaluate("ouvrir('tue-4')"); p.wait_for_selector(".coupe"); vue("coupe"); dire("Claude écrit un.txt" in p.inner_text(".coupe"), "la carte dit où il en était"); p.click(".coupe .fort"); p.wait_for_selector("text=Terminé."); p.wait_for_timeout(300); dire(not p.locator(".coupe").count() and p.locator("#fil .moi").count() == 1, "« Reprendre » continue dans la même conversation", (p.locator(".coupe").count(), p.locator("#fil .moi").count())); dire(not E, "sans erreur dans la page", E); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
