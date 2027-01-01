#!/usr/bin/env python3
# OS XIII — GUSTAVE apprend en travaillant (lecons.py) : corrections, faits vérifiés, ratés, habitudes, et la page « Ce qu'il a appris ». Le modèle et Internet sont joués.
#   python3 tests/lecons.py [--vues=dossier]          sans Playwright, la partie page est sautée
# Application développée par Matthieu Lamotte.
import json, os, sys, tempfile, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, distance as D, gustave as G, lecons as LC, page_locale as L, recherche as R, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Leçons : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); LC.ATTENTE = .05

# --- reconnaître une correction
OUI = {"Non, je préfère sans listes": "facon", "Trop long, la prochaine fois fais plus court": "facon", "Je t'ai déjà dit de mettre les prix en gras": "facon", "Non c'est faux, Canberra est la capitale de l'Australie": "fait", "Tu te trompes, le tournage est mardi": "fait", "Arrête de me vouvoyer": "facon", "N'utilise jamais de tirets": "facon"}
NON = ["Merci c'est parfait", "Non merci", "Plus court, juste pour cette fois", "Et pour demain ?", "Trop long sur celui-ci", "Explique la différence entre les deux", "Mon mot de passe n'est pas bon, c'est faux", "Je suis déprimé, tu te trompes sur moi"]
dire({k: LC.signe(k) for k in OUI} == OUI, "une correction se reconnaît", {k: LC.signe(k) for k in OUI if LC.signe(k) != OUI[k]}); dire(not any(LC.signe(x) for x in NON), "« juste pour cette fois », un merci ou une confidence n'apprennent rien", [x for x in NON if LC.signe(x)])

# --- en tirer une règle
REP = [""]; VU = []
def modele(consigne, demande, schema=None, maxi=220): VU.append(demande); return REP[0](demande) if callable(REP[0]) else REP[0]
LC._modele = modele
class F:
    def __init__(s, *M): s.d = type("D", (), {"messages": [{"role": "system", "content": ""}] + list(M), "prive": False, "danger": False, "origine": ""})()
u = lambda t: {"role": "user", "content": t}; a = lambda t: {"role": "assistant", "content": t}
def jouer(*M): f = F(*M); f.notes = []; LC.apres(f); time.sleep(.4); return f.notes
REP[0] = json.dumps({"genre": "facon", "quand": "un devis", "faire": "commencer par le prix total, sans liste"}); N = jouer(u("Fais le devis de samedi"), a("- poste 1\n- poste 2"), u("Non, je préfère sans listes, le prix total d'abord"))
dire(len(N) == 1 and N[0]["titre"] == "C'est noté" and "prix total" in N[0]["texte"] and LC.lire()[0]["quand"] == "un devis", "une façon de faire est retenue, et Visi le dit", N); dire("prix total" in LC.pour("Prépare un devis pour le client") and LC.pour("Quelle heure est-il ?") == "", "elle sert pour un devis, pas pour l'heure", LC.pour("Quelle heure est-il ?")); dire(LC.lire()[0]["sert"] == 1, "il compte quand elle sert")
N = jouer(u("Un devis"), a("x"), u("Je t'ai déjà dit : je préfère le total d'abord dans un devis")); dire(len(LC.lire()) == 1 and LC.lire()[0]["n"] == 2 and "m'y tiens" in N[0]["titre"], "redite, elle se renforce au lieu de se répéter", LC.lire())
REP[0] = json.dumps({"genre": "facon", "quand": "toujours", "faire": "acheter des chaussures rouges"}); dire(jouer(u("Un devis"), a("x"), u("Non, je préfère sans tirets")) == [], "une règle inventée par le modèle est jetée"); REP[0] = json.dumps({"genre": "rien", "quand": "", "faire": ""}); dire(jouer(u("x"), a("y"), u("Non, pas comme ça du tout")) == [], "rien à retenir : rien n'est retenu")
REP[0] = ""; N = jouer(u("Un mail"), a("x"), u("Arrête de mettre des emojis dans mes mails")); dire(N and LC.lire()[-1]["faire"].startswith("Arrête de mettre des emojis") and "emojis" in LC.pour("écris un mail à Paul"), "sans modèle prêt, ses mots sont gardés tels quels", LC.lire())

# --- un fait n'est pas cru sur parole
R.mode = lambda: "auto"; R.chercher = lambda q, *a, **k: [{"titre": "Canberra", "extrait": "Canberra est la capitale de l'Australie.", "url": "https://x"}]
def fait(t, avis): REP[0] = lambda d: avis if d.startswith("Affirmation") else json.dumps({"genre": "fait", "quand": "la capitale de l'Australie", "faire": t}); return jouer(u("La capitale de l'Australie ?"), a("Sydney."), u("Non c'est faux, %s" % t))
N = fait("Canberra est la capitale de l'Australie", "confirmé"); dire(LC.lire()[-1].get("sur") is True and "Vérifié" in N[0]["texte"], "un fait confirmé est retenu", N); k = len(LC.lire())
N = fait("Melbourne est la capitale de l'Australie", "démenti"); dire(len(LC.lire()) == k and N[0]["genre"] == "doute" and "contraire" in N[0]["texte"] and not any("Melbourne" in x["faire"] for x in LC.lire()), "un fait démenti n'est pas retenu, et c'est dit", N)
REP[0] = lambda d: "démenti" if d.startswith("Affirmation") else json.dumps({"genre": "fait", "quand": "le tournage", "faire": "mon tournage est mardi"}); N = jouer(u("Quand est mon tournage ?"), a("Lundi."), u("Tu te trompes, mon tournage est mardi")); dire("D'après toi" in N[0]["texte"] and "non vérifié" in LC.pour("le tournage, c'est quand ?"), "ce qui la concerne, elle le sait mieux qu'Internet", N)
dire("Canberra" not in LC.pour("la capitale de l'Australie", ("facon",)) and "Canberra" in LC.pour("la capitale de l'Australie"), "un fait ne part pas vers une autre IA")

# --- ses ratés
app = lambda i, c: {"role": "assistant", "content": None, "tool_calls": [{"id": i, "function": {"name": "commande", "arguments": json.dumps({"commande": c})}}]}; out = lambda i, t: {"role": "tool", "tool_call_id": i, "content": t}
N = jouer(u("installe ffmpeg"), app("1", "apt install ffmpeg"), out("1", "Erreur : apt n'existe pas"), app("2", "winget install ffmpeg"), out("2", "C'est installé"), a("C'est fait.")); dire(N and "winget install ffmpeg" in N[0]["texte"] and LC.lire()[-1]["genre"] == "marche", "raté puis réussi : il retient ce qui a marché", N)
dire(jouer(u("x"), app("1", "a"), out("1", "Erreur : délai dépassé"), app("2", "b"), out("2", "ok"), a("ok")) == [] and jouer(u("x"), app("1", "a"), out("1", "ok"), a("ok")) == [], "une panne passagère ou un travail bien fait n'apprennent rien")

# --- les habitudes
T = time.time; L_t = time.localtime; jours = [0]; LC.time = type("T", (), {"time": staticmethod(lambda: T() + jours[0] * 86400), "localtime": staticmethod(lambda t=None: L_t(T() + jours[0] * 86400 if t is None else t)), "strftime": staticmethod(time.strftime), "sleep": staticmethod(time.sleep)}); H_ = []
for j in range(5): jours[0] = j; H_.append(LC.habitude("Donne-moi la météo de Lyon"))
dire([bool(x) for x in H_] == [False, False, True, False, False] and " h" in H_[2]["heure"], "la même demande trois jours de suite : il propose de la programmer, une seule fois", H_); jours[0] = 0; dire(not any(LC.habitude("raconte une blague sur les chats") for _ in range(4)), "une blague n'est pas une habitude"); LC.time = time

# --- une conversation sans trace, et l'arrêt
k = len(LC.lire()); REP[0] = json.dumps({"genre": "facon", "quand": "toujours", "faire": "écrire sans tirets"}); f = F(u("a"), a("b"), u("N'utilise jamais de tirets")); f.d.prive = True; f.notes = []; LC.apres(f); time.sleep(.3); dire(len(LC.lire()) == k and not f.notes, "une conversation sans trace n'apprend rien"); LC.ordonner({"faire": "regler", "valeur": False}); dire(jouer(u("a"), a("b"), u("N'utilise jamais de tirets")) == [] and LC.pour("un devis") == "", "éteint : ni apprendre, ni se servir"); LC.ordonner({"faire": "regler", "valeur": True})
i = LC.lire()[0]["id"]; LC.ordonner({"faire": "changer", "id": i, "texte": "commencer par le total TTC"}); dire("TTC" in LC.pour("un devis"), "une règle se corrige"); LC.ordonner({"faire": "oublier", "id": i}); dire("TTC" not in LC.pour("un devis"), "et s'oublie")

# --- jusque dans la question
m = {}
def appeler(self, messages, *a, **k): m["L"] = json.dumps(messages, ensure_ascii=False); return {"role": "assistant", "content": "Voilà."}
C.Dialogue.appeler = appeler; G.guide = lambda k: False; LC.ajouter({"genre": "facon", "quand": "toujours", "faire": "répondre sans jamais utiliser de tirets"}); d = C.Dialogue(LC._Muet()); d.ecran.__class__ = type("E", (LC._Muet,), {"oral": False}); d.demander("Explique comment marche un diaphragme photo"); dire("sans jamais utiliser de tirets" in m.get("L", ""), "la règle arrive jusqu'au modèle", m.get("L", "")[-700:])

try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    if vues: os.makedirs(vues, exist_ok=True)
    s = L.ouvrir(0); err = []; photo = lambda p, n: vues and p.screenshot(path=os.path.join(vues, "l-%s.png" % n)); REP[0] = json.dumps({"genre": "facon", "quand": "un devis", "faire": "commencer par le prix total"})
    with sync_playwright() as w:
        b = w.chromium.launch(args=["--no-sandbox"]); p = b.new_context(viewport={"width": 1280, "height": 820}).new_page(); p.on("pageerror", lambda e: err.append(str(e))); p.goto(L.adresse(s.server_port, "")); p.wait_for_selector("#neufprojet:not([hidden])", state="attached", timeout=20000); p.wait_for_timeout(400)
        p.fill("#texte", "Explique-moi le diaphragme"); p.press("#texte", "Enter"); p.wait_for_selector("text=Voilà."); p.wait_for_timeout(600); p.fill("#texte", "Non, je préfère le prix total d'abord dans un devis"); p.press("#texte", "Enter"); p.wait_for_selector("text=C'est noté", timeout=15000); p.wait_for_timeout(400); photo(p, "note"); dire("prix total" in p.inner_text(".apprend"), "la note paraît dans la conversation"); p.click(".apprend .fort"); p.wait_for_timeout(300); dire(p.locator(".apprend").count() == 0, "« D'accord » la referme")
        p.evaluate("ouvrirHub('lecons')"); p.wait_for_selector("#hupage >> text=Ta façon de faire"); p.wait_for_timeout(300); photo(p, "page"); n = p.locator("#hupage >> text=Oublier").count(); p.locator("#hupage >> text=Oublier").first.click(); p.wait_for_selector("dialog.sur"); dire(p.locator("#hupage >> text=Oublier").count() == n, "il demande d'abord"); p.locator("dialog.sur button", has_text="Oublier").click(); p.wait_for_timeout(500); dire(p.locator("#hupage >> text=Oublier").count() == n - 1, "une leçon s'oublie depuis la page"); dire(not err, "aucune erreur dans la page", err); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
