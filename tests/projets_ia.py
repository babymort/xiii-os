#!/usr/bin/env python3
# OS XIII — les projets de GUSTAVE : questions, compétences, feuille de route, partage entre IA, fichiers, audit et saison suivante. Les IA sont jouées ; GUSTAVE, lui, est le vrai.
#   python3 tests/projets_ia.py [--vues=dossier]          sans Playwright, la partie page est sautée
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile, threading, time
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright"))
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, distance as D, emulateur as EM, equipe_projet as EP, fils, gustave as G, page_locale as L, projet_ia as PI, renfort as RF, trouver_competences as TC, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Projets : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; G.guide = lambda k: False; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; G.regler(puissance_vue=1); os.makedirs(os.path.expanduser("~/Documents"), exist_ok=True)
RF.programme = lambda k: "/x" if k in ("claude", "chatgpt", "gemini") else None; RF.compte = lambda k: (True, "Abonnement connecté"); G.regler(renfort_ia=["claude", "chatgpt", "gemini"], renfort_plafond=0); RF.modeles = lambda k: {"chatgpt": [("gpt-6-astra", "GPT-6 Astra"), ("gpt-6-mini", "GPT-6 mini")], "gemini": [("gemini-3.5-pro", "Pro"), ("gemini-3.5-flash", "Flash")]}.get(k, [])

# --- qui fait quoi
q = {m: EP.qui(m) for m in EP.METIERS}; dire(q["code"] == ("claude", "opus") and q["recherche"][0] == "gemini" and q["image"][0] == "chatgpt" and q["video"][0] == "gustave" and q["controle"][0] == "claude", "sans rien régler, chaque travail va à la mieux placée", q)
dire(q["recherche"][1] == "gemini-3.5-flash" and EP.modele_auto("feuille", "chatgpt") == "gpt-6-astra", "un modèle léger pour ce qui est simple, le meilleur pour ce qui est difficile", (q["recherche"], EP.modele_auto("feuille", "chatgpt")))
dire(EP.avis("image", "claude")[0] == "non" and EP.avis("code", "chatgpt", "gpt-6-mini")[0] == "non" and EP.avis("code", "claude", "opus")[0] == "oui" and EP.avis("feuille", "gustave", "mini")[0] == "non" and all(EP.avis(m, k)[1] for m in EP.METIERS for k in ("gustave", *RF.IA)), "chaque IA et chaque modèle dit s'il est conseillé, et pourquoi")
EP.regler("feuille", "chatgpt", "gpt-6-astra"); dire(EP.qui("feuille") == ("chatgpt", "gpt-6-astra"), "le choix de la personne passe avant")
try: EP.regler("image", "claude"); dire(False, "Claude refusé pour les images")
except ValueError: dire(True, "une IA qui ne sait pas faire est refusée")
RF._noter("chatgpt", time.time() + 900); dire(EP.qui("feuille")[0] == "claude", "l'IA choisie se repose : la suivante prend sa place", EP.qui("feuille")); RF._noter("chatgpt", 0)

T_ = [m for _f, _c, ch in EP.ARBRE for c in ch for m in c] + ["feuille", "controle"]; dire(sorted(T_) == sorted(EP.METIERS) and all(EP.METIERS[m][2] == f for f, _c, ch in EP.ARBRE for c in ch for m in c), "chaque travail a sa place dans l'arbre, dans sa branche", set(EP.METIERS) ^ set(T_))
x = {q_: PI.deviner(q_) for q_ in ("Dessiner la maquette du site", "Le design de l'application mobile", "Créer le logo", "Écrire les tests automatiques", "Animer le générique", "Coder la page")}; dire(list(x.values()) == ["design_web", "design_app", "identite", "essais", "animation", "code"], "le design web, le design d'application et le logo ont leur propre travail", x)
# --- les IA, jouées
appels = []; un = threading.Lock(); vif = [0, 0]
PAGE1 = "<!doctype html>\n<html lang=\"fr\"><head><meta name=\"viewport\" content=\"width=device-width\"><title>Marée</title></head><body style=\"font:18px sans-serif;margin:24px\"><h1>La Marée</h1><img src=\"a.png\"><p>Un court métrage.</p></body></html>"
def echanger(k, q, flux=None, arret=None, voix=False, image=None, niveau="", projet="", avec=None, modele="", dessin=None):
    with un: vif[0] += 1; vif[1] = max(vif); appels.append((k, modele, niveau, q, bool(image)))
    time.sleep(.12)
    with un: vif[0] -= 1
    if "Quelles précisions" in q: return '```json\n{"questions": [{"question": "Pour qui est ce site ?", "options": ["Festivals", "Public", "Producteurs"]}]}\n```'
    if '"recherches"' in q: return '{"recherches": ["site vitrine", "accessibilité web"]}'
    if '"garder"' in q: return '{"garder": [1, 2, 3]}'
    if "On dessine une première ébauche" in q: return json.dumps({"titre": "La Marée <b>", "accroche": "Un court métrage sur la côte.", "fond": "#0f1d26", "accent": "#101010" if "plus sombre" in q else "rouge", "bouton": "Voir", "parties": [{"nom": "L'histoire", "texte": "Une gardienne de phare attend."}, {"nom": "L'équipe", "texte": "Ceux qui l'ont fait."}, {"nom": "<script>alert(1)</script>", "texte": ""}]})
    if "Écris la feuille de route complète" in q: return json.dumps({"but": "Un site d'une page pour La Marée.", "saisons": [{"nom": "Première page", "but": "Une page qui se montre.", "etapes": [{"texte": "Chercher trois sites de courts métrages", "metier": "recherche", "effort": "moyen"}, {"texte": "Écrire la page d'accueil", "metier": "code", "effort": "fort"}, {"texte": "Regarder la page sur téléphone", "metier": "tel", "effort": "faible"}]}, {"nom": "Diffusion", "but": "Le site est en ligne.", "etapes": [{"texte": "Écrire le mail aux festivals", "metier": "redaction", "effort": "moyen"}]}]})
    if '"parts"' in q: return json.dumps({"parts": [{"metier": "code", "faire": "Écris index.html", "apres": True}, {"metier": "redaction", "faire": "Écris le texte de la page"}, {"metier": "recherche", "faire": "Trouve les tailles d'image utiles"}]}) if "page d'accueil" in q[q.find("<travail>"):q.find("</travail>")] else '{"parts": [{"metier": "recherche", "faire": "Trouve trois sites"}]}'
    if '"gravite"' in q: return json.dumps({"note": 8, "bien": "Simple et clair", "points": [{"gravite": "important", "constat": "L'image n'a pas de texte de remplacement", "ou": "index.html", "correction": "Ajouter un texte à l'image"}] if "« Accessibilité »" in q else []})
    if "FICHIER : chemin" in q: return "La page est prête.\n\nFICHIER : index.html\n```html\n" + PAGE1 + "\n```\nFICHIER : ../dehors.txt\n```\nmauvais\n```\nOuvre index.html."
    if "Voici la page, sur" in q: return "- Le titre se lit bien."
    if "Contrôle-le avant de répondre" in q: return "La page est écrite, avec un texte court."
    return "Voici ce que j'ai trouvé, par %s." % k
RF.echanger = echanger
TC.chercher = lambda b, dire=None: [{"id": plat, "nom": plat, "description": "Pour " + b, "depot": "a/b", "licence": "MIT", "date": "2026-12-01", "etoiles": 5, "octets": 900, "adresse": "", "note": 2, "avis": ""} for plat in (b.replace(" ", "-"), b.replace(" ", "-") + "-louche")]
TC.preparer = lambda i: {"alerte": "demande d'ignorer les consignes" if "louche" in i else ""}; poses = []; TC.installer = lambda i: (poses.append(i), {"id": i, "titre": i.replace("-", " ").capitalize()})[1]
class Ecran:
    id = "proj1"; voix = False
    def __init__(s): s.E = []; s.reponses = ["Festivals"]
    def choisir(s, q, o): s.E.append(("choix", q, o)); return s.reponses.pop(0) if s.reponses else ""
    def autoriser(s, t): s.E.append(("accord", t)); return True
    def __getattr__(s, n): return lambda *a: s.E.append((n, *a))
e = Ecran(); d = C.Dialogue(e); p = PI.creer("proj1", "La Marée"); ou = p["dossier"]
dire(os.path.isdir(ou) and ou.endswith(os.path.join("GUSTAVE", "Projets", "La Marée")) and PI.est("proj1"), "le projet a son dossier à lui", ou)
for mauvais in ("~", "/nulle/part"):
    try: PI.creer("x", "y", mauvais); dire(False, "dossier refusé : " + mauvais)
    except PI.Pas: dire(True, "« %s » n'est pas un dossier de projet" % mauvais)
d.demander("Je veux un site pour mon court métrage La Marée"); p = PI.lire("proj1"); r = d.messages[-1]["content"]
dire(any(x[0] == "choix" and x[1] == "Pour qui est ce site ?" and "Choisis pour moi" in x[2] for x in e.E) and ["Pour qui est ce site ?", "Festivals"] in p["precisions"], "il pose ses questions et retient les réponses", p["precisions"])
dire(len(p["competences"]) == 2 and not any("louche" in x for x in poses), "il installe les compétences utiles, et écarte celle qui est louche", (poses, p["competences"]))
dire(len(p["saisons"]) == 2 and [x["metier"] for x in p["saisons"][0]["etapes"]] == ["recherche", "code", "tel"] and p["but"].startswith("Un site"), "la feuille de route a ses saisons et ses étapes")
dire("### Saison 1, Première page" in r and "**Ensuite** : Chercher trois sites" in r and "effort conseillé moyen" in r and "recherche internet, par Gemini" in r, "la réponse montre la route, la suite et l'effort", r)
feuille = next(a for a in appels if "Écris la feuille de route" in a[3]); dire(feuille[:2] == ("chatgpt", "gpt-6-astra"), "la feuille de route est écrite par l'IA choisie", feuille[:2])
from xiii import ebauche as EB, visuels as VI
b = p.get("ebauche") or {}; h_ = (VI.servir(b.get("id")) or (b"", ""))[0].decode(); vu = [x for x in e.E if x[0] == "visuel"]
dire(vu and vu[0][1] == b.get("id") and "**ébauche** est en tête" in r and b["x"]["genre"] == "site" and "Une gardienne de phare attend." in h_ and "<script" not in h_ and "La Marée <b>" not in h_, "dès la première réponse, une ébauche à regarder, et rien d'une IA n'y entre tel quel", (vu, h_[-600:]))
dire(EB.contraste(b["x"]["c"]["texte"], b["x"]["c"]["fond"]) >= 7 and EB.contraste(b["x"]["c"]["accent"], b["x"]["c"]["fond"]) >= 4.4, "une couleur impossible est remplacée, tout se lit", b["x"]["c"])
d.demander("dans l'ébauche, mets un fond plus sombre"); q_ = PI.lire("proj1")["ebauche"]; dire(q_["id"] == b["id"] and len(VI.trouver(b["id"])["f"]) == 2 and "à jour" in d.messages[-1]["content"] and "plus sombre" in appels[-1][3] and "L'histoire" in appels[-1][3], "« dans l'ébauche, … » : elle change, l'ancienne reste", d.messages[-1]["content"])
n = len(appels); e.E.clear(); d.demander("montre-moi l'ébauche"); dire([x for x in e.E if x[0] == "visuel"] and len(appels) == n, "« montre-moi l'ébauche » la rouvre sans rien redemander à une IA", d.messages[-1]["content"])
dire([EB.genre(x) for x in ("un site pour mon court métrage", "une appli de tournage", "mon film de Noël", "un jeu roguelike", "l'affiche du festival", "réparer ma moto")] == ["site", "appli", "film", "jeu", "affiche", "planche"] and all(EB.page(EB.propre({}, {"nom": "X", "but": "Y"}, g)).count("</main>") == 1 for g in EB.DITS), "six sortes de projets, même si aucune IA ne répond")
d.demander("On enchaîne"); p = PI.lire("proj1"); r = d.messages[-1]["content"]; dire(p["saisons"][0]["etapes"][0]["etat"] == "fait" and appels[-1][0] == "gemini" and "**Fait** : Chercher trois sites" in r and "**Ensuite** : Écrire la page d'accueil" in r and "code, par Claude" in r, "« On enchaîne » fait l'étape suivante, avec la bonne IA", r[-400:])
vif[1] = 0; n = len(appels); d.demander("continue"); p = PI.lire("proj1"); r = d.messages[-1]["content"]; A = appels[n:]
dire(vif[1] >= 2 and {a[0] for a in A} == {"claude", "gemini"}, "l'étape est partagée : plusieurs IA travaillent en même temps", (vif, [a[0] for a in A]))
code = next(a for a in A if "FICHIER : chemin" in a[3]); dire("Le résultat dont tu pars" in code[3] and code[2] == "fort" and code[1] == "opus", "le code attend les autres parts, et l'effort conseillé s'applique", code[:3])
dire(open(os.path.join(ou, "index.html"), encoding="utf-8").read().startswith("<!doctype html>") and not os.path.exists(os.path.join(os.path.dirname(ou), "dehors.txt")), "ses fichiers sont écrits dans le dossier du projet, jamais dehors", os.listdir(ou))
dire(d.renfort == "agent" and len(d.voix) == 3 and "La page est écrite" in r, "une IA contrôle et réunit ; ce que chacune a rendu reste consultable")
t, F = PI.ranger(p, "FICHIER : index.html\n```\nneuf\n```\n**FICHIER : sous/b.css**\n\n```css\na{}\n```"); G_ = os.path.join(ou, ".gustave", "avant"); dire(F == ["index.html", "sous/b.css"] and any("index.html" in f for _c, _d, f in os.walk(G_)), "un fichier remplacé garde sa version d'avant", (t, F)); open(os.path.join(ou, "index.html"), "w").write(PAGE1)
for f in ("/etc/passwd", "a/../../b", ".git/config", "C:\\x.txt"): dire(PI.ranger(p, "FICHIER : %s\n```\nx\n```" % f)[1] in ([], ["etc/passwd"]) and not os.path.exists(os.path.join(ou, ".git")), "« %s » ne sort pas du projet" % f)
C.Dialogue.tour = lambda s: {"role": "assistant", "content": "Une seule page."}; d.demander("Merci beaucoup"); d.demander("Le site a combien de pages ?"); dire("Cette conversation est un projet" in str(d.messages[-2].get("ton")) and len(PI.lire("proj1")["saisons"][0]["etapes"]) == 3, "une simple question n'ajoute pas d'étape, et GUSTAVE sait de quel projet on parle", d.messages[-2])
if EM.navigateurs():
    a = EM.capturer(os.path.join(ou, "index.html"), "telephone"); z = tuple(int.from_bytes(open(a, "rb").read(24)[k:k + 4], "big") for k in (16, 20)); dire(z == (520, 844), "l'émulateur photographie la page à la taille d'un téléphone", z)
    N_ = EM.navigateurs(); EM.navigateurs = lambda: [sys.executable] + N_; a = EM.capturer(os.path.join(ou, "index.html"), "portable"); dire(os.path.getsize(a) > 500, "un navigateur qui refuse de partir laisse la place au suivant"); EM.navigateurs = lambda: N_
    d.demander("la suite"); r = d.messages[-1]["content"]; dire(any(x[4] for x in appels[-2:]) and "**Téléphone**" in r and len(os.listdir(os.path.join(ou, "captures"))) >= 2, "l'étape « téléphone » montre la page à une IA qui voit", r[:300])
else: print("SAUTÉ     pas de navigateur pour l'émulateur"); PI.ordonner({"faire": "cocher", "id": "proj1", "etape": PI.lire("proj1")["saisons"][0]["etapes"][2]["id"], "on": True})
for m in ("file:///etc/passwd", "http://192.168.1.1/", "/etc/passwd", "javascript:alert(1)"):
    try: EM.adresse(m); dire(False, "adresse refusée : " + m)
    except EM.Pas: dire(True, "l'émulateur refuse « %s »" % m)
p = PI.lire("proj1"); dire(PI.audit_du(p) and "L'audit de fin de saison" in d.messages[-1]["content"] or not EM.navigateurs(), "la saison finie, l'audit s'annonce")
n = len(appels); d.demander("on enchaîne"); r = d.messages[-1]["content"]; p = PI.lire("proj1"); A = [a for a in appels[n:] if '"gravite"' in a[3]]
dire(len(A) == 7 and "## Audit de la saison 1" in r and "**Le projet est viable.** Moyenne 8,0 sur 10, aucun point bloquant." in r and "| Accessibilité | 8/10 |" in r, "l'audit passe par ses sept domaines et rend un verdict", r[:900])
dire("1 image sans texte de remplacement" in r and all("Mesures faites sur le projet" in a[3] and "<fichier nom=\"index.html\">" in a[3] for a in A), "il s'appuie sur des mesures et sur les vrais fichiers")
dire(p["saisons"][1]["etapes"][0]["texte"] == "Ajouter un texte à l'image", "ce qu'il a trouvé passe en tête de la saison suivante", p["saisons"][1])
n = len(poses); d.demander("on enchaine"); p = PI.lire("proj1"); dire(p["saison"] == 1 and "saison 2, « Diffusion »" in d.messages[-1]["content"], "puis la saison suivante s'ouvre", d.messages[-1]["content"][:200])
dire(PI.verdict({"a": {"note": 9, "points": [{"gravite": "bloquant"}]}})[1] == "À corriger d'abord" and PI.verdict({"a": {"note": 4, "points": []}})[1] == "Fragile", "un point bloquant l'emporte sur une bonne note")
d.demander("Ajoute une page contact au site"); p = PI.lire("proj1"); dire(any(x.get("libre") and x["etat"] == "fait" for x in p["saisons"][1]["etapes"]), "une demande en plus devient une étape faite", [x["texte"] for x in p["saisons"][1]["etapes"]])
RF.echanger = lambda *a, **k: (_ for _ in ()).throw(RF.Pas("en panne")); V_ = C.Dialogue; from xiii import alpha; alpha.dire = lambda *a, **k: ""; d.demander("on enchaîne"); r = d.messages[-1]["content"]; dire("n'a pas abouti" in r and not any(x["etat"] == "en_cours" for x in PI.lire("proj1")["saisons"][1]["etapes"]), "si toutes les IA tombent, l'étape reste à faire et il le dit", r); RF.echanger = echanger
x = p["saisons"][1]["etapes"][0]["id"]; PI.ordonner({"faire": "changer", "id": "proj1", "etape": x, "texte": "Autre chose", "metier": "calcul", "effort": "faible"}); f = PI.ordonner({"faire": "ajouter", "id": "proj1", "saison": 1, "texte": "Relire le mail"})["projet"]; y = [z for z in f["saisons"][1]["etapes"] if z["texte"] == "Autre chose"]; dire(y and y[0]["metier"] == "calcul" and f["saisons"][1]["etapes"][-1]["metier"] == "relecture", "une étape se change et s'ajoute à la main", f["saisons"][1])
for c in ({"faire": "regler", "cle": "questions", "valeur": "x"}, {"faire": "regler", "cle": "audit", "valeur": "oui"}, {"faire": "metier", "metier": "zz", "ia": "claude"}, {"faire": "lire", "id": "../../x"}):
    try: PI.ordonner(c); dire(False, "demande refusée %r" % c)
    except ValueError: dire(True, "une demande sans sens est refusée")
PI.ordonner({"faire": "regler", "cle": "competences", "valeur": "non"}); PI.ordonner({"faire": "regler", "cle": "questions", "valeur": "jamais"}); dire(PI.reglage()["competences"] == "non", "les réglages se gardent"); PI.ordonner({"faire": "regler", "cle": "competences", "valeur": "auto"}); PI.ordonner({"faire": "regler", "cle": "questions", "valeur": "flou"})

# --- la page se vérifie sur capture
cap_, ech_, part_ = EM.capturer, RF.echanger, PI.part; VU = []; DEF = [["Le titre déborde sur téléphone"]]; ou2 = os.path.join(H, "ctrl"); os.makedirs(ou2, exist_ok=True); open(os.path.join(ou2, "index.html"), "w").write("<h1>x</h1>")
EM.capturer = lambda c, a, f, *k: (open(f, "wb").write(b"\x89PNG" + b"0" * 900), f)[1]; RF.echanger = lambda k, q, *a, **kw: (VU.append((k, len(kw.get("image") or []))), json.dumps({"defauts": DEF.pop(0) if DEF else []}))[1]; CO = []; PI.part = lambda d, p, t, texte, avant="": (CO.append(t["faire"]), {"texte": "ok", "par": "claude"})[1]
p_ = {"id": "ctrl", "dossier": ou2, "nom": "x", "but": "y", "saisons": [], "saison": 0}; PI_r = dict(PI.reglage()); dc = type("D", (), {})(); dc.arret = threading.Event(); MI = []; dc.montrer_image = MI.append; dc.ecran = type("E", (), {"etat": lambda s, t: None, "outil": lambda s, t: None})(); resume_ = PI._resume; PI._resume = lambda p: "Projet"; vx = EP.dispo; EP.dispo = lambda k: True; PP = [{"metier": "code", "ia": "claude", "modele": "", "faire": "f"}]; pl_ = RF.plein; RF.plein = lambda k=None: ""
r = PI.controler(dc, p_, {"texte": "La page d'accueil"}, PP, PI_r, time.time() - 5); dire("corrigé" in r and "déborde" in r and CO and VU == [("claude", 2)] and len(MI) == 4, "après l'étape, la page est photographiée, montrée, vérifiée, et un défaut corrigé une fois", (r, VU, MI)); MI.clear(); r = PI.controler(dc, p_, {"texte": "x"}, PP, PI_r, time.time() - 5); dire("correspond" in r and len(MI) == 2, "rien à reprendre : il le dit", r)
dire(PI.controler(dc, p_, {"texte": "x"}, PP, PI_r, time.time() + 60) == "", "aucune page n'a changé : aucune capture, aucun crédit"); n = len(VU); MI.clear(); dire(PI.controler(dc, p_, {"texte": "x"}, PP, dict(PI_r, captures="montrer"), time.time() - 5) == "" and len(VU) == n and len(MI) == 2, "« seulement les montrer » ne demande rien à aucune IA")
EM.capturer, RF.echanger, PI.part, PI._resume, EP.dispo, RF.plein = cap_, ech_, part_, resume_, vx, pl_
try: from playwright.sync_api import sync_playwright
except ImportError: print("SAUTÉ     Playwright n'est pas installé"); sys.exit(min(len(rates), 9))
s = L.ouvrir(0); E = []; n = [0]
with sync_playwright() as w:
    b = w.chromium.launch(); 
    def page(l, h, sch="light"): p = b.new_context(viewport={"width": l, "height": h}, color_scheme=sch).new_page(); p.on("pageerror", lambda e: E.append(str(e))); p.goto(L.adresse(s.server_port, "")); p.wait_for_selector("#neufprojet:not([hidden])", state="attached", timeout=20000); p.wait_for_timeout(500); return p
    def photo(p, t): n[0] += 1; vues and p.screenshot(path="%s/p%02d-%s.png" % (vues, n[0], t))
    p = page(1440, 900); p.click("#neufprojet"); p.wait_for_selector(".neufprojet"); photo(p, "nouveau"); p.fill(".neufprojet input >> nth=0", "Site de La Marée"); p.click("text=Créer le projet"); p.wait_for_selector("#fil .vide h1"); p.wait_for_timeout(600); dire(p.locator(".accord.options").count() == 0 and "premier" not in p.inner_text("#fil") and "Site de La Marée" in p.inner_text("#fil"), "un projet neuf attend le premier message"); photo(p, "vide"); p.fill("#texte", "Un site d'une page pour mon court métrage, à envoyer aux festivals."); p.press("#texte", "Enter"); p.wait_for_selector(".accord.options"); p.wait_for_timeout(300); photo(p, "questions"); p.click(".options >> text=Festivals")
    p.wait_for_selector(".rep >> text=Ensuite", timeout=30000); p.wait_for_timeout(900); photo(p, "route"); x = p.evaluate("[$('feuille').hidden, document.querySelectorAll('.et').length, $('feuilledit').textContent, [...document.querySelectorAll('#liste h3')].map(x => x.textContent), document.querySelector('.rapides button')?.textContent]"); dire(x[0] is False and x[1] == 4 and x[2] == "0 sur 4" and "Projets" in x[3] and x[4] == "On enchaîne", "la feuille de route s'ouvre à côté, et le projet a sa place dans la liste", x)
    z = p.evaluate("(() => { const v = document.querySelector('.ebauche'), i = v?.querySelector('iframe'), a = v?.querySelector('.ebv').getBoundingClientRect(), b = i?.getBoundingClientRect(); return v && [a.width > 200, Math.abs(a.width - b.width) < 3, b.top <= a.top && b.bottom >= a.bottom - 1 && a.height > 150 && v.getBoundingClientRect().height > a.height + 20]; })()"); dire(z == [True, True, True], "l'ébauche reste visible en tête de la feuille de route", z)
    p.click(".ebauche"); p.wait_for_selector("#visuel:not([hidden]) iframe"); p.wait_for_timeout(700); photo(p, "ebauche"); dire("ébauche" in p.inner_text("#vititre"), "un clic l'ouvre en grand"); p.click("#ouvrirfeuille"); p.wait_for_timeout(300)
    p.click(".suite >> text=On enchaîne"); p.wait_for_selector("#feuilledit:has-text('1 sur')", timeout=30000); p.wait_for_timeout(600); photo(p, "etape"); dire(p.locator(".et.fait").count() == 1, "l'étape faite se coche")
    p.locator(".et input").nth(2).check(); p.wait_for_timeout(500); dire(p.evaluate("$('feuilledit').textContent") == "2 sur 4", "une case se coche aussi à la main"); p.locator(".et").nth(1).hover(); p.locator(".et .rond").nth(1).click(); p.click(".menuici >> text=Changer"); p.wait_for_timeout(200); photo(p, "changer"); p.fill(".etchange textarea", "Écrire la page, version courte"); p.click(".etchange >> text=Garder"); p.wait_for_timeout(500); dire(p.locator("#fecorps >> text=Écrire la page, version courte").count() >= 1, "une étape se change sur place")
    p.evaluate("ouvrirHub('projets')"); p.wait_for_selector("#hupage >> text=Au départ"); p.wait_for_timeout(300); photo(p, "reglages"); p.evaluate("montrerRub('metiers')"); p.wait_for_selector("#nd-redaction"); p.wait_for_timeout(300); photo(p, "arbre"); z = p.evaluate("[document.querySelectorAll('.nd').length, document.querySelectorAll('.ar-liens path').length, document.querySelector('#hupage').scrollWidth <= document.querySelector('#hupage').clientWidth]"); dire(z[0] == len(EP.METIERS) and z[1] > len(EP.METIERS) and z[2], "l'arbre montre chaque travail, relié au centre", z)
    p.click("#nd-redaction"); p.wait_for_selector(".ar-bulle"); p.wait_for_timeout(400); photo(p, "arbre-bulle"); a, b_ = p.locator("#nd-redaction .med").bounding_box(), p.locator(".ar-bulle").bounding_box(); dire(b_["x"] >= a["x"] + a["width"] and b_["x"] + b_["width"] <= 1428, "la petite fenêtre s'ouvre à droite du nœud, en entier", (a, b_))
    p.click(".br-ia >> text=ChatGPT"); p.wait_for_timeout(600); dire(EP.choix()["redaction"]["ia"] == "chatgpt" and "choisi" in p.locator("#nd-redaction").get_attribute("class") and p.locator("#nd-redaction small").inner_text() == "ChatGPT", "le travail se confie depuis l'arbre"); o = p.locator(".ar-bulle select").evaluate("e => [...e.options].map(o => o.textContent)"); dire(any("recommandé" in z for z in o) and any("possible" in z for z in o), "chaque modèle dit s'il est conseillé", o); p.keyboard.press("Escape"); p.wait_for_timeout(200); dire(p.locator(".ar-bulle").count() == 0 and p.locator("#hub[open]").count() == 1, "Échap ferme la petite fenêtre, pas les réglages"); p.click("#nd-design_app"); p.wait_for_timeout(400); photo(p, "arbre-droite")
    p.keyboard.press("Escape"); p.close(); p = page(1200, 820, "dark"); p.click(".conv >> nth=0"); p.wait_for_timeout(900); photo(p, "sombre"); p.evaluate("ouvrirHub('metiers')"); p.wait_for_timeout(700); p.click("#nd-securite"); p.wait_for_timeout(300); photo(p, "sombre-metiers"); p.close(); p = page(400, 800); p.click("#menu"); p.wait_for_timeout(300); photo(p, "etroit-liste"); p.click(".conv >> nth=0"); p.wait_for_timeout(600); p.click("#ouvrirfeuille"); p.wait_for_timeout(300); photo(p, "etroit-feuille"); dire("null" not in p.inner_text("#feuille") and "undefined" not in p.inner_text("#feuille"), "rien de technique dans la feuille de route", p.inner_text("#feuille")[-80:]); dire(not p.evaluate("document.documentElement.scrollWidth > innerWidth"), "rien ne déborde sur un écran étroit"); p.set_viewport_size({"width": 360, "height": 740}); p.wait_for_timeout(200); dire(not p.evaluate("document.documentElement.scrollWidth > innerWidth"), "ni sur un petit téléphone"); p.set_viewport_size({"width": 400, "height": 800}); p.click("#fefermer"); p.evaluate("ouvrirHub('metiers')"); p.wait_for_timeout(600); photo(p, "etroit-metiers"); p.click("#nd-code"); p.wait_for_timeout(400); photo(p, "etroit-bulle")
    dire(not E, "la page n'a pas d'erreur", E); b.close()
print("%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))
