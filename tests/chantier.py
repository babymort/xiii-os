# OS XIII — essais des chantiers : un faux GitHub sur le disque, un faux modèle qui tient les outils, un faux Claude : python3 tests/chantier.py [dossier à charger]
# Application développée par Matthieu Lamotte.
import json, os, subprocess, sys, tempfile
H = tempfile.mkdtemp(prefix="chantier-"); os.environ.update(HOME=H, USERPROFILE=H, GIT_CONFIG_GLOBAL=H + "/gitconfig", GIT_CONFIG_NOSYSTEM="1"); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
P = [a for a in sys.argv[1:] if a and not a.startswith("--")]; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
from xiii import chantier as CH, cerveau as C, francais as F, gustave as G, renfort as RF, alpha as AL
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Chantiers : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a, **k):
    try: f(*a, **k); return ""
    except (ValueError, OSError) as e: return str(e)
def sh(d, *a): r = subprocess.run(["git", "-C", d, "-c", "user.name=T", "-c", "user.email=t@t", *a], capture_output=True, text=True); assert not r.returncode, (a, r.stderr); return r.stdout.strip()
if not CH._exe("git"): print("OK        Chantiers : git absent, essais passés"); sys.exit()
CH.connecte = lambda: "essai"; _exe = CH._exe; CH._exe = lambda n: "" if n == "gh" else _exe(n)

# un faux GitHub
D = H + "/github/babymort"; os.makedirs(D); base = D.replace("\\", "/").rsplit("/", 1)[0]; open(H + "/gitconfig", "w").write('[url "file://%s/"]\n\tinsteadOf = https://github.com/\n[core]\n\tautocrlf = false\n' % ("/" * (os.name == "nt") + base))
def depot(n, fichiers):
    s = H + "/src-" + n; os.makedirs(s); sh(s, "init", "-q", "-b", "main")
    for f, t in fichiers.items(): os.makedirs(os.path.dirname(os.path.join(s, f)) or s, exist_ok=True); open(os.path.join(s, f), "w", encoding="utf-8", newline="").write(t)
    sh(s, "add", "-A"); sh(s, "commit", "-qm", "Départ"); sh(s, "branch", "beta"); subprocess.run(["git", "clone", "-q", "--bare", s, D + "/%s.git" % n], check=True); return D + "/%s.git" % n
PAGE = "<!doctype html><title>CAVO</title>\n<script>\nconst VERSION = '9.42';\nfunction sauter(h) { return h * 2; }\n</script>\n"
suite = depot("suite-xiii", {"ludo/cavo-xiii/index.html": PAGE, "index.html": "<h1>Suite</h1>\n", "tests/cavo.py": "import sys\nt = open('ludo/cavo-xiii/index.html', encoding='utf-8').read()\nsys.exit('h * 3' not in t)\n", "windows.txt": "a\r\nb\r\n", "gustave/outils/assembler.py": "import sys\nopen('gustave/fait.txt', 'w').write(sys.argv[-1])\n"})
xos = depot("xiii-os", {"CLAUDE.md": "Tout en français.", "docs/PASSATION.md": "# Passation\n\nIntro\n\n" + "".join("## Sujet %d\n\n%s\n\n" % (i, "remplissage " * 60) for i in range(30)) + "## Volume du son\n\nLe volume se règle dans son.py.\n", "son.py": "def volume(v):\n    return v\n", "accords.py": "X = 1\n"})

dire("jamais" not in leve(CH.ajouter, "https://github.com/moi/projet", "main") and leve(CH.ajouter, "https://github.com/moi/projet", "main") and leve(CH.ajouter, "pas une adresse") and leve(CH.ajouter, "moi/projet", "../x"), "la branche publique et les adresses louches sont refusées")
k = CH.ajouter("https://github.com/moi/projet.git"); dire(CH.tous()[k][3] == "gustave" and [CH.retirer(k)] and k not in CH.tous(), "un dépôt à soi, sur sa propre branche")
d = CH.ouvrir("cavo"); c = CH.de(d); dire(d.replace("\\", "/").endswith("GUSTAVE/Chantiers/suite-xiii/ludo/cavo-xiii") and c.cle == "cavo" and c.branche == "beta" and c.a_nous, "CAVO s'ouvre dans la Suite, sur la branche d'essai", (d, c.__dict__))
dire(CH.de(CH.ouvrir("suite")).cle == "suite" and CH.de(H) is None, "la Suite est le même dépôt, et un dossier ordinaire n'est pas un chantier")
F.travail(d)
dire("sauter" in CH.o_chercher("sauter") and "index.html" in CH.o_chercher("SAUTER") and "Rien trouvé" in CH.o_chercher("licorne") and "a.b(" not in CH.o_chercher("sauter(h"), "chercher dans le projet, même avec une parenthèse seule")
r = CH.o_lire("index.html", 3, 4); dire("    3  const VERSION" in r and "sur 6" in r and "CAVO" not in r, "lire des lignes numérotées", r)
dire(all("n'est pas dans ce projet" in leve(CH.o_lire, f) for f in ("../../../../secret", "/etc/passwd", "../../.git/config", ".git/config")), "ni hors du dépôt, ni dans .git", [leve(CH.o_lire, f) for f in ("../../../../secret", "/etc/passwd", "../../.git/config", ".git/config")])
dire("n'est pas dans" in CH.o_modifier("index.html", "h * 9", "x") and "identiques" in CH.o_modifier("index.html", "h * 2", "h * 2") and "existe déjà" in CH.o_creer("index.html", "x"), "un passage introuvable, une création par-dessus : refusés")
open(os.path.join(c.racine, ".env"), "w").write("CLE=licorne-secrete\n"); dire("mots de passe" in leve(CH.o_lire, "../../.env") and "secrete" not in CH.o_chercher("licorne", "../.."), "les fichiers de clés du projet restent fermés"); os.remove(os.path.join(c.racine, ".env"))
r = CH.o_modifier("index.html", "h * 2", "h * 3"); dire(r.startswith("Modifié") and "h * 3" in CH.o_changements() and "-function" in CH.o_changements(), "changer un passage exact, voir la différence", r)
b = open(os.path.join(c.racine, "windows.txt"), "rb").read(); CH.o_modifier("../../windows.txt", "a\nb", "a\nc"); dire(open(os.path.join(c.racine, "windows.txt"), "rb").read() == b"a\r\nc\r\n", "les fins de ligne Windows restent")
E = CH.essais(c); dire("cavo" in E and CH.o_essayer("cavo").startswith("RÉUSSI") and "inconnu" in CH.o_essayer("rm -rf /"), "lancer un essai du projet, jamais une commande libre", CH.o_essayer("cavo"))
dire("RÉUSSI" not in [CH.o_modifier("index.html", "h * 3", "h * 4"), CH.o_essayer("cavo")][1], "un essai raté est dit raté"); CH.o_modifier("index.html", "h * 4", "h * 3")
t = CH.preparer(c, "Saut plus haut"); dire("beta" in t and "ludo/cavo-xiii/index.html" in t and "publique n'est pas touchée" in t and "protège" not in t, "l'accord montre ce qui part", t)
r = CH.o_enregistrer("Saut plus haut", "Le saut passe de 2 à 3.", "essai cavo", "sur téléphone", "régler la gravité"); dire(r.startswith("Envoyé") and "h * 3" in sh(suite, "show", "beta:ludo/cavo-xiii/index.html") and "h * 2" in sh(suite, "show", "main:ludo/cavo-xiii/index.html"), "envoyé sur la branche d'essai, la publique n'a pas bougé", r)
j = sh(suite, "show", "beta:RELAIS.md"); dire("ALPHA GUSTAVE" in j and "Pas essayé : sur téléphone" in j and "Ensuite : régler la gravité" in j, "le carnet de relais part avec")
CH.o_modifier("index.html", "9.42", "ghp_" + "a" * 36); dire("clé" in leve(CH.preparer, c, "x") and leve(CH.o_enregistrer, "x", "y"), "un secret n'est jamais envoyé"); dire("mis de côté" in CH.o_abandonner() and not c.changes() and "revenus" in CH.o_reprendre() and c.changes(), "abandonner se défait"); CH.o_modifier("index.html", "ghp_" + "a" * 36, "9.43")
# quelqu'un d'autre a envoyé entre-temps
s = H + "/autre"; subprocess.run(["git", "clone", "-q", "-b", "beta", suite, s], check=True); open(s + "/index.html", "a").write("<p>autre</p>\n"); sh(s, "commit", "-qam", "Autre"); sh(s, "push", "-q", "origin", "beta")
r = CH.o_enregistrer("Version 9.43", "Numéro de version."); dire(r.startswith("Envoyé") and "autre" in sh(suite, "show", "beta:index.html") and "9.43" in sh(suite, "show", "beta:ludo/cavo-xiii/index.html"), "les envois des autres sont gardés", r)
CH.git(c.racine, "checkout", "-q", "main"); open(c.racine + "/index.html", "a").write("x"); dire("publique" in leve(CH.preparer, CH.de(d), "x"), "rien ne part de la branche publique"); CH.git(c.racine, "checkout", "-q", "-f", "beta")

# GUSTAVE se modifie lui-même
g = CH.ouvrir("gustave"); F.travail(g); cg = CH.de(g); x = CH.connaitre(cg, "corrige le volume du son", 9000); dire("Tout en français" in x and "son.py" in x and "Le volume se règle dans son.py" in x and len(x) < 9500, "il lit les consignes et la bonne page de la passation", (len(x), x[:300]))
CH.o_modifier("accords.py", "X = 1", "X = 2"); dire("te protège (accords.py)" in CH.preparer(cg, "x"), "changer un garde-fou se voit avant l'envoi"); CH.o_modifier("accords.py", "X = 2", "X = 1")
r = CH.o_modifier("son.py", "return v", "return (v"); dire("ne se lit plus" in r and "cassé" in leve(CH.preparer, cg, "x"), "un fichier cassé se dit tout de suite et ne part pas", r); CH.o_modifier("son.py", "return (v", "return v")
CH.o_modifier("son.py", "return v", "return max(0, v)"); dire("envoie d'abord" in CH.o_windows() and CH.o_enregistrer("Volume jamais négatif", "Fait.").startswith("Envoyé") and CH.o_windows().startswith("Envoyé") and sh(suite, "show", "beta:gustave/fait.txt"), "la version Windows est refaite après l'envoi, jamais avant")

# une vraie conversation, avec un modèle imité
class Ecran:
    def __init__(self): self.R, self.O, self.A, self.oui = [], [], [], True
    def flux(self, t): pass
    def reponse(self, t): self.R.append(t)
    def outil(self, t): self.O.append(t)
    def autoriser(self, t): self.A.append(t); return self.oui
    def resultat(self, n, r): self.O.append("%s → %s" % (n, r[:90]))
    def etat(self, t): pass
G.notifier = lambda *a: None; G.pret = lambda *a: True; G.ecrire_etat(actif="standard", ctx=32768); G.materiel = lambda: {"ram": 32, "vram": 12, "avx2": True, "coeurs": 8, "gpu": ""}; CH.ouvrir("cavo")
def tour(*L): return [dict({"role": "assistant", "content": c}, **({"tool_calls": [{"id": "a%d" % i, "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}]} if n else {})) for i, (c, n, a) in enumerate(L)]
def conversation(phrases, reponses, actif="standard"):
    G.ecrire_etat(actif=actif); e = Ecran(); dl = C.Dialogue(e); dl.dossier = d; dl.vus_ = []; it = iter(reponses)
    def appeler(L, outils=None, *a, **k): dl.vus_.append((json.loads(json.dumps(L)), [o[0] for o in outils or []], k)); return next(it)
    dl.appeler = appeler
    for p in phrases: dl.demander(p)
    return e, dl
e, dl = conversation(["Mets la version 9.44 dans CAVO", "envoie"], tour(("", "projet_chercher", {"motif": "VERSION"}), ("", "projet_modifier", {"fichier": "index.html", "avant": "9.43", "apres": "9.44"}), ("Version changée.", "", {}), ("", "projet_essayer", {"essai": "cavo"}), ("La version est 9.44, l'essai cavo réussit.", "", {})))
dire("9.44" in e.R[0] and "Changements prêts" in e.R[0] and any("Lancer l'essai" in a for a in e.A) and not any("Modifier" in a for a in e.A), "il change sans demander dans sa copie, demande pour lancer un programme", (e.R, e.A))
dire("lance l'essai" in dl.vus_[3][0][-1]["content"] and "projet_modifier" in dl.vus_[0][1] and "mettre_a_la_corbeille" not in dl.vus_[0][1] and "La branche d'essai s'appelle" in dl.vus_[0][0][0]["content"], "pressé de conclure, il est renvoyé à l'essai ; ses outils sont ceux du projet", dl.vus_[3][0][-1])
dire(e.R[1].startswith("Envoyé") and "Envoyer CAVO XIII sur « beta »" in e.A[-1] and "9.44" in sh(suite, "show", "beta:ludo/cavo-xiii/index.html"), "« envoie » demande l'accord, puis envoie", (e.R[1], e.A[-1]))
e, dl = conversation(["Change le titre"], [], "mini"); dire("modèle plus fort" in e.R[0] and not dl.vus_, "un petit modèle ne touche pas au projet, et dit quoi faire", e.R)
RF.actives = lambda: ["claude"]; RF.aujourdhui = lambda: 0; recu = []
def echanger(k, q, *a, **o): recu.append((q, o)); open(o["projet"] + "/index.html", "a").write("<p>claude</p>\n"); return "J'ai ajouté le paragraphe."
RF.echanger = echanger; e, dl = conversation(["Ajoute un paragraphe"], []); dire("Changements prêts" in e.R[0] and "Confier CAVO XIII à Claude" in e.A[0] and "RELAIS.md" in recu[0][0] and "GitHub" in e.A[0] and dl.messages[-1].get("renfort") == "claude", "Claude relié : il travaille dans le même dossier, après accord", (e.R, e.A))
def limite(*a, **k): raise RF.Pas("La limite de ton abonnement Claude est atteinte", 9e9)
RF.echanger = limite; e, dl = conversation(["Continue le paragraphe"], tour(("", "projet_changements", {}), ("", "projet_essayer", {}), ("Le paragraphe est là.", "", {}))); dire(any("ALPHA prend le relais" in o for o in e.O) and "Le paragraphe est là" in e.R[0] and "<p>claude</p>" in dl.vus_[1][0][-1]["content"], "sa limite atteinte, ALPHA reprend au même endroit", (e.O, e.R))
F.travail(None); print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.exit(bool(rates))
