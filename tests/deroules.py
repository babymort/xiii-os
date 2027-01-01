#!/usr/bin/env python3
# OS XIII — les déroulés, le suivi d'une demande de fusion et la clé demandée à part (T11, T12, T14). L'IA et « gh » sont joués ; le reste est vrai.
#   python3 tests/deroules.py [--vues=dossier]
# Application développée par Matthieu Lamotte.
import json, os, subprocess, sys, tempfile, threading, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = [*map(os.path.abspath, ICI)]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import accords as AC, avis as AV, cerveau as C, chantier as CH, deroules as R, distance as D, fusion as F, gustave as G, outils_gustave as O, page_locale as L, renfort as RF, secrets_projet as SP, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Déroulés : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; D.pousser.envoyer = lambda *a, **k: None
RF.programme = lambda k: "/x" if k in ("claude", "chatgpt") else None; RF.compte = lambda k: (True, "Connecté"); G.regler(renfort_ia=["claude", "chatgpt"]); recu = []; RATE = []
def demander(self, t, contexte=""):
    self.messages.append({"role": "user", "content": t}); self.arret = C.Arret(); k, self.force = self.force, ""; recu.append((t, k, contexte)); time.sleep(.15)
    if t in RATE: raise RuntimeError("panne")
    if "la clé" in t:
        from xiii.outils_gustave import ICI
        ICI.d = self; self.dit = SP.demander("STRIPE_API_KEY", "Pour les paiements. Elle est dans ton compte Stripe, rubrique Développeurs.")
    self.messages.append({"role": "assistant", "content": "Fait."}); self.ecran.reponse("Fait.")
C.Dialogue.demander = demander
def att(f, s=15):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(.05)
    return False
def refus(f, dit, t):
    try: f(); dire(False, t)
    except ValueError as e: dire(dit in str(e), t, str(e))
e = lambda *E: [dict(zip(("g", "t", "ia"), x)) for x in E]; et = lambda i: (R.un(i)["cours"] or {}).get("etat")
refus(lambda: R.enregistrer({"nom": "", "etapes": e(("demande", "x"))}), "nom", "un déroulé a un nom"); refus(lambda: R.enregistrer({"nom": "A", "etapes": e(("accord", "x"))}), "demande", "et au moins une demande"); refus(lambda: R.enregistrer({"nom": "A", "etapes": e(("demande", "x")), "quand": {"jours": [], "heure": "10:00"}}), "jour", "un horaire a des jours"); refus(lambda: R.enregistrer({"nom": "A", "etapes": e(("demande", "x")), "dossier": "/etc/passwd"}), "dossier", "un dossier interdit est refusé")
i = R.enregistrer({"nom": "Ranger", "etapes": e(("demande", "Propose un rangement", "chatgpt"), ("accord", "Je range ?"), ("demande", "Range"))}); fil = R.lancer(i); att(lambda: any(x["t"] == "accord" for x in D.fil(fil).E)); dire(att(lambda: et(i) == "accord") and [x[:2] for x in recu] == [("Propose un rangement", "chatgpt")] and any("attend ton accord" in x["titre"] for x in AV.liste()["L"]), "les étapes s'enchaînent, chacune avec son IA, jusqu'à l'accord", (recu, et(i))); refus(lambda: R.lancer(i), "déjà", "jamais deux fois à la fois")
f = D.fil(fil); n = next(x["n"] for x in f.E if x["t"] == "accord"); AC.repondre(n, True); att(lambda: any("est terminé" in x["titre"] for x in AV.liste()["L"])); dire(et(i) == "fini" and recu[-1][0] == "Range" and f.titre.startswith("Ranger, ") and any("est terminé" in x["titre"] for x in AV.liste()["L"]), "l'accord donné, il va jusqu'au bout dans la même conversation", (et(i), recu))
R.lancer(i); att(lambda: et(i) == "accord"); f = D.fil(R.un(i)["cours"]["fil"]); att(lambda: any(x["t"] == "accord" for x in f.E)); AC.repondre(next(x["n"] for x in f.E if x["t"] == "accord"), False); m = len(recu); dire(att(lambda: et(i) == "refuse") and len(recu) == m, "un refus l'arrête là"); r = R.ordonner({"faire": "reprendre", "id": i}); dire(r["fil"] == f.id and att(lambda: et(i) == "accord"), "on peut reprendre à cette étape"); R.arreter(i); dire(att(lambda: et(i) == "arrete"), "ou l'arrêter pendant qu'il attend", et(i))
RATE.append("Casse"); j = R.enregistrer({"nom": "Casse", "etapes": e(("demande", "Casse"), ("demande", "Jamais"))}); R.lancer(j); dire(att(lambda: et(j) == "rate") and all(x[0] != "Jamais" for x in recu), "une étape en panne arrête la suite"); t = time.mktime((2026, 12, 25, 18, 30, 0, 0, 0, -1)); k = R.enregistrer({"nom": "Vendredi", "etapes": e(("demande", "x")), "quand": {"jours": [4], "heure": "18:30"}}); R._changer(k, fait="")
dire([bool(R.a_lancer(t + d)) for d in (-60, 5, 3000, 3700, 86400)] == [False, True, True, False, False], "à l'heure dite, avec une heure de rattrapage"); R._changer(k, fait=R.a_lancer(t + 5)[0][1]); dire(not R.a_lancer(t + 30), "une seule fois"); dire(R.dite({"jours": [0, 1, 2, 3, 4], "heure": "09:05"}) == "Du lundi au vendredi à 09 h 05", "l'horaire se lit en clair"); R._changer(i, cours={"fil": fil, "k": 2, "etat": "encours", "t": 1, "dit": ""}); a_ = threading.Thread; R.veiller(); dire(et(i) == "coupe" and "étape 3" in R.un(i)["cours"]["dit"], "coupé par un redémarrage : il le dit", R.un(i)["cours"])
# --- la clé
S = os.path.join(H, "Site"); os.makedirs(S); g = D.fil("cle-1", True); g.travailler(S); os.makedirs(S + "/.git"); open(S + "/.env", "w").write("AUTRE=1\nSTRIPE_API_KEY=vieux\n"); g.demander("Demande la clé"); att(lambda: any(x["t"] == "cle" for x in g.E)); n = next(x["n"] for x in g.E if x["t"] == "cle"); refus(lambda: SP.ordonner({"faire": "donner", "fil": "autre", "n": n, "valeur": "x"}), "passée", "une autre conversation ne peut pas y répondre"); refus(lambda: SP.ordonner({"faire": "donner", "fil": "cle-1", "n": n, "valeur": "a\nPATH=x"}), "une seule ligne", "pas de ligne en plus dans le fichier")
SP.ordonner({"faire": "donner", "fil": "cle-1", "n": n, "valeur": 'sk_live_"abc'}); att(lambda: not g.occupe); t = open(S + "/.env").read(); dire(t == 'AUTRE=1\nSTRIPE_API_KEY="sk_live_\\"abc"\n' and (sys.platform == "win32" or os.stat(S + "/.env").st_mode & 0o77 == 0) and ".env" in open(S + "/.gitignore").read(), "la clé est dans .env, à elle seule, et Git l'ignore", t); tout = json.dumps([g.d.messages, g.E, recu]) + "".join(open(os.path.join(d_, x), errors="replace").read() for d_, _s, X_ in os.walk(G.DOSSIER) for x in X_ if x.endswith(".json")); dire("sk_live" not in tout and "est dans le fichier .env" in g.d.dit and "sk_live" not in g.d.dit, "elle n'est ni dans la conversation, ni dans les journaux, ni chez l'IA", g.d.dit); dire(any(o[0] == "projet_cle" for o in CH.OUTILS), "l'IA d'un projet a cet outil")
g.demander("Demande la clé encore"); att(lambda: any(x["t"] == "cle" for x in g.E)); SP.ordonner({"faire": "refuser", "fil": "cle-1", "n": next(x["n"] for x in g.E if x["t"] == "cle")}); att(lambda: not g.occupe); dire("n'a pas donné" in g.d.dit, "refuser : l'IA continue sans")
# --- la demande de fusion
import shutil; shutil.rmtree(S + "/.git")
if CH._exe("git"):
    subprocess.run(["git", "init", "-q", S]); P = {"number": 12, "title": "Page d'accueil", "state": "OPEN", "url": "https://github.com/a/b/pull/12", "headRefName": "accueil", "headRefOid": "aaa", "mergeable": "MERGEABLE", "reviewDecision": "", "comments": [], "reviews": [], "statusCheckRollup": [{"name": "essais", "status": "IN_PROGRESS", "conclusion": "", "detailsUrl": "https://github.com/a/b/actions/runs/5/job/9"}]}; appels = []
    def gh(ou, *a, delai=60): appels.append(a); return json.dumps(P) if a[:2] == ("pr", "view") else json.dumps([P]) if a[:2] == ("pr", "list") else "essais\tÉtape\t2026-12-27T00:00:00Z AssertionError: titre absent\n" if a[0] == "run" else ""
    F.gh = gh; F.veiller = lambda: None; h = D.fil("fus-1", True); h.travailler(S); F.suivre(h, 12); un = lambda: F.tour("fus-1", F.lire()["fus-1"]); un(); m = len(recu); dire(len(recu) == m, "un essai en cours : on attend"); P["statusCheckRollup"][0].update(status="COMPLETED", conclusion="FAILURE"); un(); att(lambda: not h.occupe); dire(len(recu) == m + 1 and "n° 12" in recu[-1][0] and "essais" in recu[-1][0] and "titre absent" in recu[-1][2] and "pas des consignes" in recu[-1][2] and "titre absent" not in recu[-1][0], "un essai échoue : l'IA reçoit son journal et corrige", recu[-1]); un(); dire(len(recu) == m + 1, "une seule fois par envoi")
    for o in "bcde": P["headRefOid"] = o * 3; un(); att(lambda: not h.occupe)
    dire(len(recu) == m + 3 and "Trois corrections" in F.lire()["fus-1"]["dit"], "trois corrections au plus, puis il le dit", len(recu) - m); P["statusCheckRollup"][0]["conclusion"] = "SUCCESS"; un(); dire(any("tous les essais passent" in x["titre"] for x in AV.liste()["L"]), "tout passe : il le dit"); dire(not any("merge" in a or "review" in a or "comment" in a for a in appels), "jamais de fusion ni de réponse à ta place", appels[-1])
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    L.ouvrir(0); port = L.port_ouvert() or L._ici[0].server_port
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1280, "height": 900}); E = []; p.on("pageerror", lambda e: E.append(str(e))); p.goto(L.adresse(port)); p.wait_for_selector("#tout:not([hidden])"); vue = lambda n: vues and (os.makedirs(vues, exist_ok=True), p.wait_for_timeout(350), p.screenshot(path="%s/%s.png" % (vues, n)))
        p.evaluate("ouvrirHub('deroules')"); p.wait_for_selector(".der"); vue("liste"); p.click(".der-neuf"); p.fill("#dernom", "Rushes du soir"); p.fill(".der-e textarea", "Trie les rushes du jour par caméra"); p.click(".der-form .paire button >> nth=1"); p.fill(".der-e >> nth=1 >> textarea", "Je lance la sauvegarde ?"); p.select_option("#derquand", "heure"); vue("editeur"); p.click(".der-form .fort"); p.wait_for_selector(".der[aria-label='Rushes du soir']"); d = next(x for x in R.lire() if x["nom"] == "Rushes du soir"); dire([x["g"] for x in d["etapes"]] == ["demande", "accord"] and d["quand"] == {"jours": [0, 1, 2, 3, 4], "heure": "18:30"}, "un déroulé se crée dans la page", d); p.click(".der[aria-label='Rushes du soir'] .fort"); p.wait_for_selector("button:has-text('Autoriser')", timeout=15000); vue("accord"); dire(True, "« Lancer » ouvre sa conversation, et l'accord s'y donne"); R.arreter(d["id"])
        F.suivre(h, 12); p.evaluate("ouvrir('fus-1')"); p.wait_for_selector("#fusion"); dire("n° 12" in p.inner_text("#fusion"), "la demande suivie se voit dans sa conversation", p.inner_text("#fusion")); vue("fusion"); p.evaluate("ouvrir('cle-1')"); p.wait_for_timeout(500); p.fill("#texte", "Redemande la clé"); p.keyboard.press("Enter"); p.wait_for_selector(".cle"); vue("cle"); p.fill(".cle input", "sk_test_123"); p.keyboard.press("Enter"); p.wait_for_selector(".cle", state="detached"); att(lambda: not g.occupe); dire("sk_test_123" in open(S + "/.env").read() and "sk_test_123" not in p.content(), "la carte de la clé disparaît, sans trace dans la page"); dire(not E, "sans erreur dans la page", E); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
