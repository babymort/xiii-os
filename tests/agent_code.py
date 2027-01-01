# OS XIII — essais de l'agent de code dans un simple dossier (GU8) et des sous-agents (GU9), avec un modèle imité : python3 tests/agent_code.py [dossier à charger]
# Application développée par Matthieu Lamotte.
import json, os, sys, tempfile, threading, time
H = tempfile.mkdtemp(prefix="agent-"); os.environ.update(HOME=H, USERPROFILE=H, GIT_CONFIG_GLOBAL=H + "/gitconfig", GIT_CONFIG_NOSYSTEM="1"); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
P = [a for a in sys.argv[1:] if a and not a.startswith("--")]; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
from xiii import changements as X, chantier as CH, cerveau as C, francais as F, gustave as G, renfort as RF, alpha as AL, sous_agents as SA
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Agent de code : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
if not CH._exe("git"): print("OK        Agent de code : git absent, essais passés"); sys.exit()
class Ecran:
    def __init__(self, oui=True): self.R, self.O, self.A, self.P, self.oui = [], [], [], [], oui
    def flux(self, t): pass
    def reponse(self, t): self.R.append(t)
    def outil(self, t): self.O.append(t)
    def autoriser(self, t): self.A.append(t); return self.oui
    def resultat(self, n, r): pass
    def etat(self, t): pass
    def plan(self, L): self.P.append([dict(x) for x in L])
G.notifier = lambda *a: None; G.pret = lambda *a: True; G.materiel = lambda: {"ram": 32, "vram": 12, "avx2": True, "coeurs": 8, "gpu": ""}; RF.actives = lambda: []
def tour(*L): return [dict({"role": "assistant", "content": c}, **({"tool_calls": [{"id": "a%d" % i, "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}]} if n else {})) for i, (c, n, a) in enumerate(L)]
relecteur = lambda M: "RAS"; vus_agents = []
def agent(self, M, outils=None, *a, **k): vus_agents.append((M[1]["content"], [o[0] for o in outils or []], self.prete)); r = relecteur(M); return r if isinstance(r, dict) else {"role": "assistant", "content": r}
C.Dialogue.appeler = agent
def dossier(n, F_):
    d = os.path.join(H, n); os.makedirs(d)
    for f, t in F_.items(): open(os.path.join(d, f), "w", encoding="utf-8", newline="").write(t)
    return d
def lancer(d, phrases, reponses, actif="standard", oui=True, niveau="fort"):
    G.ecrire_etat(actif=actif, ctx=32768); e = Ecran(oui); dl = C.Dialogue(e); dl.dossier = d; dl.effort = niveau; dl.vus_ = []; it = iter(reponses)
    def appeler(M, outils=None, *a, **k): dl.vus_.append((json.loads(json.dumps(M)), [o[0] for o in outils or []])); return next(it)
    dl.appeler = appeler
    for p in phrases: dl.demander(p)
    return e, dl

# ---------------------------------------------------------------- un dossier de code sans Git
calcul = {"calcul.py": "def double(x):\n    return x + 2\n", "test_calcul.py": "import unittest, calcul\nclass T(unittest.TestCase):\n    def test_double(self): self.assertEqual(calcul.double(5), 10)\n", ".env": "CLE=secrete\n", "main.py": "print('bonjour')\n"}
d = dossier("calcul", calcul)
e, dl = lancer(d, ["Corrige le bug de la fonction double"], tour(("", "projet_lire", {"fichier": "calcul.py"}), ("", "projet_modifier", {"fichier": "calcul.py", "avant": "x + 2", "apres": "x * 3"}), ("", "projet_essayer", {"essai": "test_calcul"}), ("C'est corrigé.", "", {}),
    ("", "projet_modifier", {"fichier": "calcul.py", "avant": "x * 3", "apres": "x * 2"}), ("", "projet_essayer", {"essai": "test_calcul"}), ("double rend bien le double, l'essai passe.", "", {})))
dire("Travailler sur le code de « calcul »" in (e.A or [""])[0] and sum("Travailler sur" in a for a in e.A) == 1, "il demande une fois avant de travailler dans un dossier", e.A)
dire(open(d + "/calcul.py").read().endswith("x * 2\n") and not os.path.exists(d + "/.git") and sorted(x for x in os.listdir(d) if x != "__pycache__") == sorted(calcul), "le code est changé, rien n'est ajouté dans le dossier", os.listdir(d))
dire("échoue encore" in dl.vus_[4][0][-1]["content"] and "test_calcul" in dl.vus_[4][0][-1]["content"], "un essai qui échoue le renvoie au travail, même s'il dit avoir fini", dl.vus_[4][0][-1])
dire("Fichiers changés : calcul.py" in e.R[0] and "envoie" not in e.R[0], "il dit quels fichiers ont changé, sans parler d'envoi", e.R)
dire(not {"projet_enregistrer", "projet_abandonner"} & set(dl.vus_[0][1]) and {"sous_agents", "projet_modifier"} <= set(dl.vus_[0][1]), "ses outils : le code et les sous-agents, pas GitHub", dl.vus_[0][1])
dire("secrete" not in json.dumps(dl.vus_) and ".env" not in CH.git(d, "ls-files")[1], "le fichier des mots de passe reste dehors", CH.git(d, "ls-files")[1])
dire(vus_agents and "x * 2" in vus_agents[-1][0] and not set(SA.ECRIT) & set(vus_agents[-1][1]), "un second agent relit les changements, sans pouvoir écrire", vus_agents[-1:])
F.travail(d); dire("RÉUSSI" in CH.o_essayer("lancer main.py") and "bonjour" in CH.o_essayer("lancer main.py"), "il peut lancer le programme pour voir", CH.o_essayer("lancer main.py")); F.travail(None)
class Fil_: pass
f = Fil_(); f.id = "x"; f.d = dl; x_ = X.dossier(f); dire((os.path.realpath(x_[0]), x_[1]) == (os.path.realpath(d), False), "« Revenir avant » et les changements ligne par ligne marchent comme dans tout dossier", X.dossier(f))
e, dl = lancer(d, ["Ajoute un commentaire dans calcul.py", "envoie"], tour(("", "projet_modifier", {"fichier": "calcul.py", "avant": "def double", "apres": "# le double\ndef double"}), ("", "projet_essayer", {}), ("Commentaire ajouté.", "", {})))
dire(not any("Travailler sur" in a for a in e.A) and "+# le double" in vus_agents[-1][0] and "x * 2" not in "".join(l for l in vus_agents[-1][0].split("\n") if l.startswith("+")), "la demande suivante ne montre que ses propres changements", (e.A, vus_agents[-1][0][-400:]))
dire("pas un dépôt Git" in e.R[1], "« envoie » dit qu'il n'y a rien à envoyer", e.R)
def relecteur(M): return "calcul.py, ligne 2 : le cas du texte n'est pas traité." if "La demande était" in M[1]["content"] else "RAS"
e, dl = lancer(d, ["Renomme la fonction double en deux_fois"], tour(("", "projet_modifier", {"fichier": "calcul.py", "avant": "def double", "apres": "def deux_fois"}), ("", "projet_essayer", {}), ("Renommée.", "", {}), ("Le texte n'est pas concerné. Renommée.", "", {})))
dire("cas du texte" in dl.vus_[3][0][-1]["content"] and "ignore ce qui est faux" in dl.vus_[3][0][-1]["content"] and len(dl.vus_) == 4, "ce que la relecture signale revient au chef, une seule fois", len(dl.vus_))
def relecteur(M): raise ConnectionRefusedError("panne")
e, dl = lancer(d, ["Ajoute une ligne dans calcul.py"], tour(("", "projet_modifier", {"fichier": "calcul.py", "avant": "# le double", "apres": "# deux fois"}), ("", "projet_essayer", {}), ("Fait.", "", {}))); dire("Fait." in e.R[0], "une relecture en panne ne perd pas le travail", e.R)
relecteur = lambda M: "RAS"
n = dossier("non", calcul); e, dl = lancer(n, ["Corrige la fonction double"], [{"role": "assistant", "content": "D'accord."}] * 5, oui=False); dire(len([a for a in e.A if "Travailler sur" in a]) == 1 and not CH.est_ombre(n) and "projet_modifier" not in (dl.vus_ or [([], [])])[0][1], "refusé : il n'y touche pas", (e.A, e.R))
p = dossier("photos", {"liste.txt": "a\n"}); e = Ecran(); dl = C.Dialogue(e); dl.dossier = p; G.ecrire_etat(actif="standard", ctx=32768); dire(not CH.ombrer(dl, "Corrige la liste") and not e.A, "un dossier sans code n'est pas un projet de code")
dl.dossier = n; dire(not CH.ombrer(dl, "Bonjour, ça va ?") and not e.A, "une phrase qui ne parle pas de code ne demande rien"); dire(not CH.ombrer(dl, "Ajoute un rendez-vous demain à 10 h") and not e.A, "un rendez-vous n'est pas du code"); dl.dossier = H; dire(not CH.ombrer(dl, "Corrige le script") and not e.A, "jamais tout le dossier personnel")

# ---------------------------------------------------------------- le petit modèle (T420)
def bloc(x): return {"role": "assistant", "content": "```python\n%s\n```" % x}
m = dossier("petit", dict(calcul, **{"autre.py": "def rien():\n    return None\n"})); e, dl = lancer(m, ["Corrige la fonction double"], [bloc("def double(x):\n    return (x * 2"), bloc("def double(x):\n    return x * 2")], "mini")
dire(open(m + "/calcul.py").read() == "def double(x):\n    return x * 2\n" and "test_calcul » passe" in e.R[0], "petit modèle : il corrige la bonne fonction, l'essai le prouve", (e.R, e.A, e.O, open(m + "/calcul.py").read()))
dire("ne se lit plus" in dl.vus_[1][0][-1]["content"] and len(json.dumps(dl.vus_[0][0])) < 4000, "un passage cassé lui revient avec l'erreur, et ses consignes restent courtes", dl.vus_[1][0][-1])
gros = "import os\n\n" + "".join("def f%d(a):\n    return a + %d\n\n" % (i, i) for i in range(90)) + "class Boite:\n    def ouvrir(self):\n        return 'ouvert'\n\n    def fermer(self):\n        return 'ouvert'\n"; g = dossier("gros", {"gros.py": gros, "index.html": "<h1>Salut</h1>\n<p>Texte</p>\n"})
e, dl = lancer(g, ["Dans gros.py, la fonction fermer doit rendre 'fermé'"], [bloc("def fermer(self):\n    return 'fermé'")], "mini"); dire(open(g + "/gros.py", encoding="utf-8").read() == gros.replace("    def fermer(self):\n        return 'ouvert'", "    def fermer(self):\n        return 'fermé'") and "f12" not in dl.vus_[0][0][-1]["content"], "long fichier : seul le passage est lu et réécrit, à sa place", e.R); dire("pas d'essai" in e.R[0], "sans essai, il le dit", e.R)
e, dl = lancer(g, ["Change le titre dans index.html en Bonjour"], [{"role": "assistant", "content": "```html\n<h1>B</h1>\n```"}, {"role": "assistant", "content": "```html\n<h1>Bonjour</h1>\n<p>Texte</p>\n```"}], "mini"); dire(open(g + "/index.html").read() == "<h1>Bonjour</h1>\n<p>Texte</p>\n" and "partie du fichier" in dl.vus_[1][0][-1]["content"], "une moitié de fichier est refusée", e.R)
e, dl = lancer(g, ["Améliore le code"], [], "mini"); dire("un passage à la fois" in e.R[0] and not dl.vus_, "demande trop vague : il dit comment la poser", e.R)
e, dl = lancer(g, ["Explique la fonction ouvrir de gros.py"], [{"role": "assistant", "content": "Elle dit que la boîte est ouverte."}], "mini"); dire("boîte est ouverte" in e.R[0] and CH.git(g, "status", "--porcelain")[1] == "", "une question ne change rien", e.R)
e, dl = lancer(m, ["Corrige la fonction rien"], [bloc("def rien(:")] * 3, "mini"); dire("je n'y ai rien laissé" in e.R[0] and open(m + "/autre.py").read() == "def rien():\n    return None\n", "s'il n'y arrive pas, le fichier revient comme avant", e.R)
deux = {"prix.py": "TVA = 0.2\n\ndef ttc(m):\n    return m * TVA\n\ndef double(x):\n    return x + 2\n", "test_prix.py": "import unittest, prix\nclass T(unittest.TestCase):\n    def test_double(self): self.assertEqual(prix.double(5), 10)\n    def test_ttc(self): self.assertAlmostEqual(prix.ttc(100), 120)\n"}; x = dossier("deux", deux)
e, dl = lancer(x, ["Corrige la fonction ttc"], [bloc("def ttc(m):\n    return m * 1.1"), bloc("def ttc(m):\n    return m * (1 + TVA)")], "mini"); q = dl.vus_[1][0][-1]["content"]
dire("m * (1 + TVA)" in open(x + "/prix.py").read() and "test_ttc" in q and "test_double" not in q and "TVA = 0.2" in q, "il ne voit que l'échec qui le regarde, et les constantes du fichier", (q, e.R)); dire("échouait déjà avant : test_double" in e.R[0], "il dit ce qui échouait déjà", e.R); dire(sum("Lancer l'essai" in a for a in e.A) == 1, "un seul accord pour relancer l'essai pendant une demande", e.A)
e, dl = lancer(x, ["Ajoute dans prix.py une fonction moitie"], [bloc(open(x + "/prix.py").read() + "\ndef moitie(x):\n    return x / 2")], "mini"); dire(len(dl.vus_) == 1 and "def moitie" in open(x + "/prix.py").read() and "x + 2" in open(x + "/prix.py").read(), "un échec d'avant ne le pousse pas à changer autre chose", e.R)
z = open(x + "/prix.py").read(); e, dl = lancer(x, ["Corrige la fonction double"], [bloc("def double(x):\n    return x + 3"), bloc("def double(x):\n    return x + 4"), bloc("def double(x):\n    return x + 6")], "mini"); dire("comme avant" in e.R[0] and "test_double" in e.R[0] and open(x + "/prix.py").read() == z, "trois essais ratés : le fichier redevient comme avant, et il le dit", e.R)
e, dl = lancer(x, ["Corrige la fonction double"], [bloc("import os\nTVA = 0.2\n\ndef double(x):\n    return x * 2")], "mini"); dire(open(x + "/prix.py").read() == "import os\n" + z.replace("x + 2", "x * 2"), "le haut du fichier recopié n'est pas posé une seconde fois", open(x + "/prix.py").read())
from xiii import code_simple as CS
x = "import os\n\ndef a():\n    return 1\n\ndef b():\n    return 2\n"; dire(CS.greffer("x.py", x, 1, 8, "import re\n\ndef b():\n    return 3\n\ndef c():\n    return 4", "") == "import re\n" + x.replace("return 2", "return 3") + "\ndef c():\n    return 4\n", "il ne rend que la fonction changée : le reste est gardé", CS.greffer("x.py", x, 1, 8, "import re\n\ndef b():\n    return 3\n\ndef c():\n    return 4", ""))

# ---------------------------------------------------------------- les sous-agents
dire(CH.resume("sous_agents", {"taches": [{"nom": "audit_page"}, {"nom": "Le calcul"}]}) == "Partager le travail : audit page et Le calcul", "le partage se dit en clair", CH.resume("sous_agents", {"taches": [{"nom": "audit_page"}]}))
A_, B_ = {"par": "ligne", "id": "un", "modele": "Un", "ctx": 32768}, {"par": "ligne", "id": "deux", "modele": "Deux", "ctx": 32768}; s = dossier("site", {"a.py": "A = 1\n", "b.py": "B = 1\n"}); e = Ecran(); dl = C.Dialogue(e); dl.dossier = s; CH.ombrer(dl, "Modifie le code"); F.travail(s)
SA_m = SA.moteurs; SA.moteurs = lambda d, o: [A_, B_]; ensemble = []; en = [0]; un = threading.Lock(); ordre = []
def relecteur(M):
    q = M[1]["content"].split("Ta part : ")[1]; der = M[-1]
    with un: en[0] += 1; ensemble.append(en[0]); ordre.append(q.split()[0])
    time.sleep(.15)
    with un: en[0] -= 1
    if der["role"] == "tool": return "Compte rendu %s : %s" % (q.split()[0], der["content"][:120])
    if q.startswith("code"): return tour(("", "projet_modifier", {"fichier": "a.py", "avant": "A = 1", "apres": "A = 2"}))[0]
    return "Vu %s" % q.split()[0]
r = SA.mener(dl, [{"nom": "Premier", "role": "coder", "faire": "code1 change A"}, {"nom": "Second", "role": "coder", "faire": "code2 change A aussi"}, {"nom": "Contrôle", "role": "verifier", "faire": "verif le tout"}, {"nom": "Recherche", "role": "chercher", "faire": "cherche B"}, {"nom": "De trop", "role": "chercher", "faire": "cinquieme"}])
dire(max(ensemble) == 2 and "2 en même temps" in " ".join(e.O), "deux modèles : deux agents à la fois", (ensemble, e.O)); dire(open(s + "/a.py").read() == "A = 2\n" and r.count("est déjà changé par l'agent") == 1, "deux agents n'écrivent jamais dans le même fichier", r)
dire(ordre[-1] == "verif" and ordre.count("verif") == 1, "la vérification passe après le code", ordre); dire("cinquieme" not in str(ordre) and r.count("## ") == 4 and r.index("Premier") < r.index("Second") < r.index("Contrôle"), "quatre agents au plus, comptes rendus dans l'ordre", r[:300])
dire(e.P and {x["etat"] for x in e.P[-1]} == {"fait"} and e.P[0][0]["texte"] == "Code : Premier" and any(o.startswith("Premier : ") for o in e.O), "chaque agent se voit dans le plan et dans ce qui se passe", (e.P[:1], e.O))
dire(all("sous_agents" not in v[1] and "projet_enregistrer" not in v[1] for v in vus_agents), "un sous-agent n'en lance pas d'autres et n'envoie rien")
SA.moteurs = lambda d, o: [A_]; ensemble.clear(); r = SA.mener(dl, [{"nom": "Un", "role": "chercher", "faire": "u"}, {"nom": "Deux", "role": "chercher", "faire": "d"}]); dire(max(ensemble) == 1 and "l'un après l'autre" in " ".join(e.O), "un seul modèle : l'un après l'autre", ensemble)
def relecteur(M): raise OSError("coupé")
r = SA.mener(dl, [{"nom": "Un", "role": "coder", "faire": "u"}, {"nom": "V", "role": "verifier", "faire": "v"}]); dire(r.count("n'a pas abouti") == 2, "un agent en panne n'arrête pas les autres", r); dire(SA.mener(dl, "n'importe quoi").startswith("Erreur"), "une demande mal formée se dit")
def relecteur(M): dl.arret.set(); return tour(("", "projet_lire", {"fichier": "a.py"}))[0]
t0 = time.time(); r = SA.mener(dl, [{"nom": "Un", "role": "chercher", "faire": "u"}, {"nom": "Deux", "role": "chercher", "faire": "d"}]); dire("Arrêté" in r and time.time() - t0 < 3, "« Arrêter » les arrête tous", r)
SA.moteurs = SA_m; G.ecrire_etat(actif="mini", ctx=8192); dire(all(x is not None or not G.petit("mini") for x in SA.moteurs(dl, A_)) and SA.moteurs(dl, A_)[0] is A_, "le petit modèle du PC n'est pas pris comme agent", SA.moteurs(dl, A_))
F.travail(None); print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.exit(bool(rates))
