# OS XIII — les petites idées de la feuille de route : équipes toutes prêtes (EQ4), relecture (EQ6, ID3), agents à échanger (EQ8), commandes courtes (GL17), rendez-vous répétés (GU10b), prêt sans Internet (ID4), alertes du PC (MO2), une voix par personnalité (VS2).
#   python3 tests/petites_idees.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import agenda_donnees as AG, agents as AT, appels as AP, avis as AV, cerveau as C, competences as K, distance as D, ecoute as E, equipe as EQ, gustave as G, hors_ligne as HL, hybride as HY, majordome as MJ, moniteur as MO, oreille as O, outils_gustave as OG, page_locale as L, parole as PA, personnalite as PE, renfort as RF, verifier as VF
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, idées : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; O.veiller = lambda: None; G.regler(puissance_vue=1)
class Ecran:
    voix = False
    def __init__(s, ok=True): s.R, s.A, s.T, s.ok = [], [], [], ok
    def reponse(s, t): s.R.append(t)
    def outil(s, t): s.T.append(t)
    def autoriser(s, t): s.A.append(t); return s.ok
    def __getattr__(s, n): return lambda *a, **k: None
LIEES = ["claude", "chatgpt"]; RF.actives = lambda: list(LIEES); RF.plein = lambda k="": ""; RF.repos = lambda k: 0

# --- équipes toutes prêtes
P = {x["id"]: x for x in EQ.pretes()}; noms = lambda l: [(x["id"], x["passe"]) for x in l if x["on"]]
dire(noms(P["econome"]["liste"]) == [("gustave", "auto"), ("chatgpt", "demander"), ("claude", "demander")] and noms(P["qualite"]["liste"])[0] == ("claude", "auto") and noms(P["ici"]["liste"]) == [("gustave", "auto")], "Économe, Qualité, Hors ligne", P)
EQ.regler(P["qualite"]["liste"]); dire([x["id"] for x in EQ.pretes() if x["la"]] == ["qualite"], "celle en service se reconnaît"); EQ.ordonner({"faire": "nommer", "nom": "  Plateau ", "liste": [{"id": "chatgpt", "on": True, "passe": "auto"}, {"id": "gustave", "on": True, "passe": "auto"}]})
dire(EQ.pretes()[-1]["nom"] == "Plateau" and not EQ.pretes()[-1]["la"], "un ordre se garde sous un nom"); EQ.nommer("Plateau", None); dire(len(EQ.pretes()) == 3, "et s'oublie"); EQ.regler(P["econome"]["liste"])

# --- faire vérifier
q = []; vrai = EQ.demander
def faux(d, k, question, mod="", systeme="", **kw): q.append((k, question, systeme)); return faux.r
faux.r = "- La FX3 n'a pas 24 mégapixels mais 12."; EQ.demander = faux
def dialogue(ok=True): d = C.Dialogue(Ecran(ok)); d.messages += [{"role": "user", "content": "Le capteur de la FX3 ?"}, {"role": "assistant", "content": "La Sony FX3 a un capteur plein format de 24 mégapixels, avec une bonne tenue de nuit."}, {"role": "user", "content": "x"}]; return d
d = dialogue(); r = VF.repondre(d, "Fais vérifier cette réponse"); dire(q[-1][0] == "claude" and "24 mégapixels" in q[-1][1] and "Claude" in d.ecran.A[0] and "12" in r and "corrige" in r and d.renfort == "claude", "une autre IA relit, avec accord", (r, d.ecran.A, q[-1:]))
faux.r = "Rien à corriger."; d = dialogue(); r = VF.repondre(d, "fais relire ta réponse par ChatGPT"); dire(q[-1][0] == "chatgpt" and "Rien à corriger" in r, "on peut choisir laquelle", r); d = dialogue(False); r = VF.repondre(d, "fais vérifier ta réponse"); dire(len(d.ecran.A) == 2 and q[-1][0] == "gustave" and "même modèle" in r, "refusé : il relit ici, et dit que c'est moins sûr", (r, d.ecran.A))
dire(all(VF.repondre(dialogue(), x) is None for x in ("Vérifie l'orthographe de ce texte", "fais vérifier mon contrat par un avocat", "tu peux vérifier la météo ?")), "une autre vérification n'est pas prise pour celle-là")
G.regler(hybride={"on": True, "mode": "relecture", "avec": ["claude", "chatgpt"]}); rep = iter(["Première réponse, avec une erreur.", "- L'erreur est là.", "Réponse corrigée."]); EQ.demander = lambda d, k, x, *a, **kw: (q.append((k, x, "")), next(rep))[1]; d = dialogue(); r = HY.repondre(d, "Une question ?")
dire(r == "Réponse corrigée." and [x[0] for x in q[-3:]] == ["claude", "chatgpt", "claude"] and len(d.voix) == 2, "l'hybride « Relecture » : répondre, relire, corriger", (r, q[-3:])); EQ.demander = vrai; G.regler(hybride={})

# --- agents à échanger
a = AT.garder({"nom": "Météo du plateau", "mots": "météo tournage", "consigne": "Court.", "taches": [{"nom": "Chercher", "consigne": "La météo de {lieu}"}]}); f = AT.ordonner({"faire": "donner", "id": a["id"]}); b = AT.ordonner({"faire": "recevoir", "fichier": f["fichier"]})["agent"]
dire(b["id"] != a["id"] and b["nom"] == a["nom"] and b["on"] is False and b["taches"][0]["consigne"] == a["taches"][0]["consigne"], "un agent se donne et arrive éteint", b); x = 0
for t in ("{}", "pas du json", '{"gustave":"agent"}', "[1]"):
    try: AT.ordonner({"faire": "recevoir", "fichier": t})
    except ValueError: x += 1
dire(x == 4, "un autre fichier est refusé", x)

# --- commandes courtes
i = next(y["id"] for y in K.toutes() if y["origine"] == "innee"); dire(K.appelee("/%s mon texte à moi" % i) == (i, "mon texte à moi") and K.appelee("/inconnue bonjour") == ("", "/inconnue bonjour") and K.appelee("/home/moi est plein") == ("", "/home/moi est plein") and len(AP.panneau()["L"]) > 20, "« /nom » appelle une compétence, un chemin non", K.appelee("/%s x" % i))
vus = []; MJ.Majordome.modele = lambda self, c, m, *a, **k: (vus.append(m), "Voilà une réponse du modèle.")[1]; C.Dialogue.tour = lambda s: (vus.append(s.messages), {"role": "assistant", "content": "Voilà une réponse du modèle."})[1]; e = Ecran(); C.Dialogue(e).demander("/%s mon texte à moi" % i); t = K.trouver(i)["titre"]; c = [l for l in K.contenu(K.trouver(i)).split("\n") if len(l) > 40][0][:40]; dire(vus and c in json.dumps(vus[-1], ensure_ascii=False), "elle est jointe à la question", (t, c, str(vus[-1:])[:900]))

# --- rendez-vous qui se répètent
AG.sauver([]); e = Ecran(); C.Dialogue(e).demander("ajoute chaque lundi à 10h une réunion avec Marc"); X = AG.locaux(); dire(len(X) == 1 and X[0].get("repete") == "semaine" and "chaque semaine" in e.R[-1] and "Seulement le prochain" not in e.R[-1], "« chaque lundi » se répète", (X, e.R))
import datetime as dt
n = dt.datetime.now(AG.ICI); dire(len(AG.evenements(n, n + dt.timedelta(days=29))) >= 4, "on le retrouve les semaines suivantes"); AG.sauver([]); e = Ecran(); C.Dialogue(e).demander("ajoute tous les mardis et jeudis à 18h une réunion de préparation"); dire([x.get("repete") for x in AG.locaux()] == ["semaine"] * 2, "deux jours : deux séries", (AG.locaux(), e.R))
r = OG.o_ajouter_evenement("Paie", "2027-02-01T09:00", repete="mois", jusqu="2027-06-01"); dire("chaque mois" in r and AG.locaux()[-1]["jusqu"] == "2027-06-01", "un grand modèle sait le demander aussi", r); AG.sauver([])

# --- prêt sans Internet
r = HL.repondre(None, "tu es prêt à marcher sans internet ?"); dire(r and "Presque" in r and "modèle" in r and "météo" in r, "il dit ce qui manque", r); dire(HL.repondre(None, "j'ai plus internet sur mon téléphone") is None, "une panne n'est pas cette question"); b = HL.bilan; HL.bilan = lambda: [dict(x, ok=True) for x in b()]; dire("prêt" in HL.repondre(None, "ça marche hors ligne ?"), "et le dit quand tout y est"); HL.bilan = b

# --- alertes du PC
go = 1073741824; R = {"cpu": {"part": 20, "degres": 60}, "ram": {"utilise": 8 * go, "total": 16 * go}, "carte": {"part": 90, "degres": 70, "utilise": 1, "total": 2}, "disques": [{"nom": "C:", "utilise": 400 * go, "total": 500 * go}], "gourmands": [{"nom": "Premiere", "ram": 6 * go}]}
chaud = json.loads(json.dumps(R)); chaud["carte"]["degres"] = 91; chaud["ram"]["utilise"] = 15.6 * go; plein = json.loads(json.dumps(R)); plein["disques"][0]["utilise"] = 495 * go
dire(MO.juger(R, R) == [] and MO.juger(chaud, R) == [] and [x[0] for x in MO.juger(chaud, chaud)] == ["ram", "carte"] and "Premiere" in MO.juger(chaud, chaud)[0][2] and [x[0] for x in MO.juger(plein)] == ["disque-C:"], "un pic ne dit rien ; une chauffe qui dure ou un disque plein, si", (MO.juger(chaud, chaud), MO.juger(plein)))

# --- une voix par personnalité
PA.la = lambda v: True; PE.regler({"choix": "calme"}); v = list(PA.PAR_ID)[1]; PA.regler({"voix": list(PA.PAR_ID)[0]}); PA.ordonner({"faire": "regler", "par": "calme", "valeur": v}); dire(PA.de_personnalite() == v and PE.panneau()["par"] == {"calme": v}, "chaque personnalité peut avoir sa voix", PA.reglage()); PE.regler({"choix": "equilibre"}); dire(PA.de_personnalite() == "", "les autres gardent la voix habituelle"); PE.regler({"choix": "calme"})

# --- l'heure de ce PC sans le nom du fuseau (Windows), et un rappel dit une seule fois
import time
if hasattr(time, "tzset"):
    os.environ["TZ"] = "Europe/Paris"; time.tzset()
    from zoneinfo import ZoneInfo
    M_ = AG._Montre(); Z_ = ZoneInfo("Europe/Paris"); J_ = [dt.datetime(2027, 1, 1, 9) + dt.timedelta(hours=k * 7) for k in range(1250)]
    dire(all(x.replace(tzinfo=M_).isoformat() == x.replace(tzinfo=Z_).isoformat() and x.replace(tzinfo=dt.timezone.utc).astimezone(M_).isoformat() == x.replace(tzinfo=dt.timezone.utc).astimezone(Z_).isoformat() for x in J_), "l'heure d'été suit, même sans le nom du fuseau")
a_ = dt.datetime.now(AG.ICI) + dt.timedelta(minutes=15, seconds=-20); AG.sauver([{"id": "r", "titre": "Repérage", "debut": a_.isoformat(), "fin": (a_ + dt.timedelta(hours=1)).isoformat(), "lieu": "", "journee": False, "rappel": 15}]); AG.rappeler(); AG.rappeler(); X = [x for x in AV.liste()["L"] if x["titre"].startswith("Repérage à")]; dire(len(X) == 1 and X[0]["texte"] == "Dans 15 min", "un rendez-vous se rappelle, une fois", X); AG.sauver([])
# --- le point du matin, les agents à heure fixe, archiver
from xiii import fils as FI, mesures as ME, monde as MD, point_matin as PM, programmes as PR
MD.repondre = lambda d, t: "À Lille, 7 °C, averses.\n\nSource : x"; n = dt.datetime.now(AG.ICI).replace(hour=11, minute=0, second=0, microsecond=0); AG.sauver([{"id": "a", "titre": "Repérage", "debut": n.isoformat(), "fin": (n + dt.timedelta(hours=1)).isoformat(), "lieu": "Lille", "notes": "", "journee": False}]); r = PM.repondre(None, "Fais-moi le point du matin")
dire("11 h : Repérage, Lille" in r and "7 °C" in r and "Source" not in r, "le point du matin : agenda et météo", r); dire(PM.repondre(None, "fais le point sur la guerre du matin calme") is None and PM.repondre(None, "qu'est-ce qui m'attend aujourd'hui ?"), "et rien d'autre ne le déclenche"); AG.sauver([])
from xiii import reglages as RG
RG.GESTES[("programmes", "programmer")]("Chaque matin à 8 h, fais-moi le point du matin", None, {}); RG.GESTES[("programmes", "programmer")]("Chaque matin à 7 h, lance l'agent Météo du plateau", None, {}); X = PR.lire(); dire([x["texte"] for x in X] == ["Fais-moi le point du matin", "Lance l'agent Météo du plateau"] and X[1]["regle"]["heure"] == "07:00", "les deux se programment d'un bouton", X)
vu = []; AT._arbre = lambda d, a, t, m: vu.append(a["nom"]) or {a["taches"][0]["id"]: "Il fera beau."}; RF.PERSO = __import__("re").compile("(?!)"); d = C.Dialogue(Ecran(False)); d.origine = "prog-1-"
try: AT.mener(d, "Lance l'agent Météo du plateau")
except Exception as e: print("INFO      ", repr(e))
dire(vu == ["Météo du plateau"], "un agent part tout seul à l'heure dite", (vu, AT.trouver("Lance l'agent Météo du plateau"), d.ecran.A, d.origine, EQ.perso())); d = C.Dialogue(Ecran()); d.origine = "prog-1-"; dire(AT.mener(d, "quelle météo pour le tournage ?") is None, "mais une tâche de fond n'en réveille pas d'elle-même")
FI.epingler("c1", True); FI.archiver("c1", True); L_ = FI.ranger([{"id": "c1", "titre": "A"}, {"id": "c2", "titre": "B"}]); dire([x.get("archivee") for x in L_ if x["id"] == "c1"] == [True] and FI.epinglees() == [] and len(L_) == 2, "archiver range sans effacer", L_); FI.archiver("c1", False); dire(FI.archivees() == [], "et se défait")

def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    vues = next((a[7:] for a in sys.argv if a.startswith("--vues=")), ""); vues and os.makedirs(vues, exist_ok=True); n = time.time(); import math; json.dump([[n - 86000 + 300 * k, round(20 + 15 * math.sin(k / 9) + k % 7), round(55 + 8 * math.sin(k / 30)), round(40 + 38 * math.sin(k / 22))] for k in range(286)], open(MO._journee(), "w")); s = L.ouvrir(0)
    with sync_playwright() as w:
        b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; g = b.new_context(viewport={"width": 1240, "height": 900}).new_page(); g.on("pageerror", lambda e: X.append(str(e))); g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvriroral", state="attached", timeout=15000); photo = lambda n: vues and g.screenshot(path=os.path.join(vues, n + ".png"))
        g.fill("#texte", "/"); g.wait_for_selector("#appels button"); g.type("#texte", "de"); g.wait_for_timeout(200); photo("slash"); g.press("#texte", "ArrowDown"); g.press("#texte", "Enter"); t = g.input_value("#texte"); dire(re.fullmatch(r"/[\w-]+ ", t) and not g.is_visible("#appels"), "« / » ouvre la liste, Entrée choisit sans envoyer", t); g.fill("#texte", "")
        g.evaluate("ouvrirHub('equipe')"); g.wait_for_selector(".pretes button"); g.click(".pretes button:text-is('Qualité')"); g.wait_for_selector(".pretes button[aria-pressed=true]:text-is('Qualité')"); photo("equipe"); dire(noms(EQ.generale())[0][0] == "claude", "une équipe se choisit en un clic", EQ.generale())
        g.evaluate("ouvrirHub('moniteur')"); g.wait_for_selector(".journee svg path.a", timeout=15000); photo("moniteur"); dire(g.locator(".journee .leg").count() == 3, "la journée du PC se dessine"); g.evaluate("ouvrirHub('horsligne')"); g.wait_for_selector("#hupage >> text=Son modèle"); photo("horsligne"); dire("À régler" in g.inner_text("#hupage"), "la page « Prêt sans Internet »")
        C.Dialogue.tour = lambda s: {"role": "assistant", "content": "Oui."}
        for q in ("Idées pour le teaser", "Liste du matériel lumière"): f = D.Fil("p%d" % time.time_ns()); f.demander(q); [time.sleep(.05) for _ in range(200) if f.occupe]
        g.reload(); g.wait_for_selector("#liste >> text=Idées pour le teaser"); n = g.locator("#liste .conv, #liste li, #liste button").count(); g.locator("#liste >> text=Idées pour le teaser").first.click(button="right"); g.click("text=Archiver"); g.wait_for_selector("#liste summary:has-text('Archivées (1)')"); g.click("#liste summary"); photo("archives"); dire(g.locator("#liste details >> text=Idées pour le teaser").count() > 0, "une conversation s'archive d'un clic droit")
        g.evaluate("ouvrirHub('personnalite')"); g.wait_for_selector("#hupage >> text=Sa voix avec cette personnalité"); dire(True, "la voix se choisit avec la personnalité"); g.evaluate("ouvrirHub('agents')"); g.wait_for_selector(".depot-agent"); photo("agents"); dire(g.is_visible("text=En faire un fichier"), "un agent devient un fichier"); dire(not X, "aucune erreur dans la page", X); b.close()
page()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
