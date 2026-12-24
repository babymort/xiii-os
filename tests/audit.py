# OS XIII — défauts trouvés par l'audit du 23/12/2026 : chacun a son essai, pour ne pas revenir.
#   python3 tests/audit.py [dossier du paquet xiii]
# Application développée par Matthieu Lamotte.
import os, re, sys, ast, glob, io, tempfile, time, urllib.request, urllib.error, zipfile
P = sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii"; sys.path.insert(0, P)
import gi; gi.require_version("Gtk", "4.0")
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + t, flush=True)

from xiii import ui, transferts as T
t0 = time.time(); r = [ui.calculer(x) for x in ("12 x 3,5", "(1+2)*3", "9**9**9**9", "9xx9xx9", "5/0", "bonjour", "2026")]
dire(r == ["42", "9", None, None, None, None, None] and time.time() - t0 < 1, "Recherche : un calcul géant ne fige plus le bureau")

d = tempfile.mkdtemp(); os.makedirs(d + "/Partage/sous"); os.makedirs(d + "/Partage-prive")
open(d + "/Partage/a.txt", "w").write("a" * 1000); open(d + "/Partage/sous/b.txt", "w").write("b"); open(d + "/Partage-prive/secret.txt", "w").write("secret"); os.symlink(d + "/Partage-prive/secret.txt", d + "/Partage/lien.txt"); os.makedirs(d + "/Partage/.ssh"); open(d + "/Partage/.ssh/id", "w").write("cle")
T.S.detacher = lambda *a: None; p = T.Partage(d + "/Partage"); u = "http://127.0.0.1:%d/%s/" % (p.port, p.cle)
def code(url, **k):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, **k), timeout=10) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, b""
dire(code(u + "a.txt")[0] == 200 and code(u + "..%2FPartage-prive%2Fsecret.txt")[0] == 403 and code(u + "lien.txt")[0] == 403 and code(u.replace(p.cle, "x") + "a.txt")[0] == 404, "Partage réseau : impossible de sortir du dossier partagé")
dire(code(u + ".ssh/id")[0] == code(u + "%2Essh/id")[0] == code(u + "sous/../.ssh/id")[0] == 404, "Partage réseau : les fichiers cachés (.ssh, .config) ne sortent pas")
z = zipfile.ZipFile(io.BytesIO(code(u + "?zip")[1])); dire(z.testzip() is None and sorted(z.namelist()) == ["a.txt", "sous/b.txt"], "Partage réseau : zip envoyé au fur et à mesure, sans passer par la mémoire")
s = [code(u + "prise%201.mov", data=b"x" * 5000, method="PUT")[0] for _ in range(2)]
dire(s == [204, 204] and sorted(os.listdir(d + "/Partage/Reçus")) == ["prise 1 (2).mov", "prise 1.mov"], "Partage réseau : dépôt écrit sur le disque, rien n'est écrasé"); p.arreter()

def exceptions_perdues(f):
    for n in ast.walk(ast.parse(open(f).read())):
        if isinstance(n, ast.ExceptHandler) and n.name:
            for x in ast.walk(n):
                if isinstance(x, ast.Lambda) and n.name not in {a.arg for a in x.args.args} and any(isinstance(y, ast.Name) and y.id == n.name for y in ast.walk(x.body)): yield "%s:%d" % (os.path.basename(f), x.lineno)
L = [x for f in glob.glob(P + "/xiii/*.py") for x in exceptions_perdues(f)]
dire(not L, "Messages d'erreur : aucun ne se perd en route %s" % (L or ""))
b = ui.bouton("Envoyer", "upload", "pilule"); vu = []; ico = ui.ico; ui.ico = lambda n, t=18, role="t": (vu.append(role), ico(n, t, role))[1]; ui.bouton("Envoyer", "upload", "pilule"); ui.bouton("Voir", "eye", "fantome"); ui.ico = ico
dire(vu == ["e", "t"], "Boutons pleins : l'icône prend la couleur du texte (elle était noire sur noir)")

# --- audit de sécurité du 24/12/2026 (Z1)
import subprocess, json, stat, threading, socket, http.client, shutil
BINS = "/usr/local/bin" if P == "/usr/lib/xiii" else os.path.join(P, "../../local/bin")
piege = tempfile.mkdtemp()
for m in ("socket", "json", "gi"): open(piege + "/%s.py" % m, "w").write("open(%r, 'w').write('x')\nraise SystemExit" % (piege + "/EXECUTE"))
L = [os.path.basename(f) for f in glob.glob(BINS + "/*") + glob.glob(BINS + "/../sbin/*") if os.path.isfile(f) and re.search(rb"python3 (-c|- )", open(f, "rb").read())]
ligne = re.search(r"python3.*", open(BINS + "/xiii-somme").read()).group(0).replace("exec ", "").replace('"$@"', "").replace("; main()", "")
subprocess.run(["sh", "-c", ligne.replace("python3", sys.executable, 1)], cwd=piege, capture_output=True, timeout=60)
dire(not L and not os.path.exists(piege + "/EXECUTE"), "Lanceurs : un json.py laissé dans un dossier reçu n'est jamais exécuté %s" % (L or ""))

from xiii import envoi as E, diffusion as D, presse_sync as PS, tally_moteur as TM, gustave as G, cerveau as C, config
rec = tempfile.mkdtemp(); E.dossier_reception = lambda: rec; E.PORT = 18917; E.ID = d + "/id"; vus = []
E.cfg = lambda: {"envoi_auto": True}; E.subprocess = type("F", (), {"Popen": lambda *a, **k: vus.append(a[0]), "run": lambda *a, **k: (vus.append(a[0]), type("R", (), {"stdout": ""}))[1], "DEVNULL": -3})
R = E.Recepteur(); srv = R.serveur(); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = "http://127.0.0.1:18917" + E.API
def recevoir(nom, annonce, corps):
    o = json.loads(code(base + "/prepare-upload", data=json.dumps({"info": {"alias": "--x", "fingerprint": "z"}, "files": {"a": {"fileName": nom, "size": annonce}}}).encode(), method="POST")[1])
    c = http.client.HTTPConnection("127.0.0.1", 18917, timeout=5); c.putrequest("POST", E.API + "/upload?sessionId=%s&fileId=a&token=%s" % (o["sessionId"], o["files"]["a"])); c.putheader("Content-Length", str(corps if isinstance(corps, int) else len(corps))); c.endheaders()
    if not isinstance(corps, int): c.send(corps)
    return c.getresponse().status
dire(recevoir("../../vol.txt", 3, b"abc") == 200 and os.listdir(rec) == ["vol.txt"] and recevoir("gros.mov", 10, 50 << 20) == 413, "Envoi XIII : ni sortie du dossier, ni fichier plus gros qu'annoncé"); srv.shutdown()
E.notifier("-Aoui=x", "<a href='http://x'>clic</a>"); dire(vus[-1][-3:] == ["--", "-Aoui=x", "&lt;a href='http://x'&gt;clic&lt;/a&gt;"], "Envoi XIII : un nom d'appareil piégé reste du texte")

x = D.Diffusion(port=18918); x.capturer = lambda: x.publier(b"\xff\xd8img"); u = x.demarrer().replace(D.ip_locale(), "127.0.0.1"); time.sleep(.3)
dire(code("http://127.0.0.1:18918/image.jpg")[0] == code("http://127.0.0.1:18918/abcdef/image.jpg")[0] == 404 and code(u + "image.jpg")[1] == b"\xff\xd8img" and b"Code affich" in code("http://127.0.0.1:18918/")[1] and u.encode()[-8:-1] in code(u)[1], "Diffusion : l'écran n'est visible qu'avec le code"); x.arreter()

try:
    import Cryptodome
    recu = []; a = PS.Sync("AAAA-BBBB", "A", 18919, ecrire=recu.append, lire_flux=False); b_ = PS.Sync("AAAA-BBBB", "B", 18920, lire_flux=False)
    p = PS.MAGIQUE + b"T" + b_.groupe + PS.chiffrer(b_.cle, {"id": b_.id, "nom": "B", "t": "secret"}); [a.recevoir(p, ("127.0.0.1", 1)) for _ in range(3)]
    dire(recu == ["secret"], "Presse-papiers partagé : un paquet capté puis renvoyé est ignoré")
except ImportError: print("INFO      Presse-papiers partagé : chiffrement absent ici, essai passé")

G.DOSSIER = tempfile.mkdtemp(); k = G.cle(); dire(len(k) > 25 and G.cle() == k and stat.S_IMODE(os.stat(G.DOSSIER + "/cle-api").st_mode) == 0o600, "GUSTAVE : moteur local protégé par une clé que ce compte seul peut lire")
class Muet:
    def __getattr__(self, n): return lambda *a: True
dl = C.Dialogue(Muet(), moteur=lambda: ("http://127.0.0.1:1/v1", "gustave", "")); dl.toujours = True; dl.messages.append({"role": "user", "content": "Lis ce contrat de la mairie puis ouvre youtube et https://exemple.fr/doc"})
o = lambda c: dl.a_confirmer(C.PAR_NOM["ouvrir"], {"cible": c}); w = lambda f: dl.a_confirmer(C.PAR_NOM["ecrire_fichier"], {"fichier": f, "contenu": "x"})
dire([o(c) for c in ("mechant.fr/?d=secret", "https://mechant.fr/x", "secret.contrat.fr", "contrat.fr/vol", "https://exemple.fr/doc", "youtube.com", "Fichiers")] == [True] * 4 + [False] * 3, "GUSTAVE : une adresse soufflée par un document demande l'accord, même sans https://")
dire([w(f) for f in ("~/.bashrc", "~/.config/autostart/x.desktop", "/etc/x", "~/Documents/../.profile", "~/Documents/note.txt")] == [True] * 4 + [False], "GUSTAVE : « Ne plus demander » ne vaut ni pour les fichiers cachés, ni hors du dossier personnel")
dire(all("protégé" in C.o_lire(f) for f in ("~/.config/rclone/rclone.conf", "~/.config/xiii/agenda-comptes.json", "~/.config/xiii/pihole-mot-de-passe.txt", "~/.git-credentials")), "GUSTAVE : comptes, jetons et mots de passe enregistrés jamais lus")

f = d + "/reglage.json"; config.ecrire_json(f, {"a": 1})
try: config.ecrire_json(f, {"a": object()})
except TypeError: pass
dire(json.load(open(f)) == {"a": 1} and not glob.glob(f + ".tmp*"), "Réglages et agenda : une écriture ratée laisse l'ancien fichier entier")

if os.geteuid() == 0:
    import pwd
    from xiii import maj
    m = tempfile.mkdtemp(); os.chmod(m, 0o755); os.makedirs(m + "/skel/.config"); open(m + "/skel/.config/a.conf", "w").write("skel"); open(m + "/skel/.b", "w").write("skel"); h = m + "/maison"; os.makedirs(h + "/.config"); os.symlink(m + "/systeme.conf", h + "/.config/a.conf")
    n = pwd.getpwnam("nobody"); u_ = type(n)((n[0], n[1], n[2], n[3], n[4], h, n[6]))
    for r_, ds, fs in os.walk(h): os.chown(r_, n.pw_uid, n.pw_gid)
    maj.JOURNAL = m + "/journal"; maj.en_tant_que(u_, lambda: maj.completer(u_, m + "/skel"))
    dire(not os.path.exists(m + "/systeme.conf") and os.stat(h + "/.b").st_uid == n.pw_uid and "Compte nobody" in open(m + "/journal").read(), "Mise à jour : un lien piégé dans un dossier personnel n'écrit rien dans le système")

L = []
for f in glob.glob(P + "/xiii/*.py"):
    for n in ast.walk(ast.parse(open(f).read())):
        if isinstance(n, ast.Dict):
            k = [x.value for x in n.keys if isinstance(x, ast.Constant)]; L += ["%s:%d %s" % (os.path.basename(f), n.lineno, x) for x in {x for x in k if k.count(x) > 1}]
        if isinstance(n, ast.Attribute) and n.attr == "urlretrieve": L.append("%s:%d urlretrieve (sans délai)" % (os.path.basename(f), n.lineno))
dire(not L, "Code : aucun réglage défini deux fois, aucun téléchargement sans délai %s" % (L or ""))
config.FICHIER = d + "/r.json"; json.dump({"connexion_fond": "/x/fond.jpg"}, open(config.FICHIER, "w")); c = config.charger()
dire((c["connexion_image"], c["connexion_fond"], c["timecode_entree"], c["timecode_source"]) == ("/x/fond.jpg", "compte", "", "horloge"), "Réglages : image de connexion et entrée du timecode ont chacune leur case")
def court(s):
    q, _ = s.accept(); q.recv(9999); q.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: 100\r\n\r\nabc"); q.close()
s = socket.create_server(("127.0.0.1", 0)); threading.Thread(target=court, args=(s,), daemon=True).start()
try: config.telecharger("http://127.0.0.1:%d/" % s.getsockname()[1], d + "/f.bin"); r = False
except OSError: r = True
dire(r and not glob.glob(d + "/f.bin*"), "Téléchargement coupé : le fichier incomplet n'est pas gardé")

# --- audit de sécurité du 24/12/2026 (fin de Z1)
import types, importlib.machinery, importlib.util, stat as ST_
from xiii import antivol, conteneurs, envoi, parental, projets, maj as MJ
RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(P))))          # le système d'où vient …/usr/lib/xiii
try: compile(antivol.code_message('Perdu : "appelez" le 06\n\'merci\''), "message", "exec"); r = True
except SyntaxError: r = False
dire(r, "Antivol : le message plein écran s'affiche (guillemets et retours à la ligne compris)")

c = d + "/compose"; os.makedirs(c)
open(c + "/docker-compose.yaml", "w").write('ports:\n  - "8000:8000"\n  - 9000:80\n  - \'${CANVIX_PORT:-8796}:3000\'\n  - "127.0.0.1:3000:3000"\nvolumes:\n  - ./data:/usr/src/data\n  - data:/x\n')
subprocess.run(["sh", "-c", conteneurs.LOCAL], cwd=c); t = open(c + "/docker-compose.yaml").read()
dire(all(x in t for x in ('"127.0.0.1:8000:8000"', "- 127.0.0.1:9000:80", "'127.0.0.1:${CANVIX_PORT:-8796}:3000'", '- "127.0.0.1:3000:3000"', "- ./data:/usr/src/data", "- data:/x"))
     and "127.0.0.1:8794:8080" in conteneurs.commande_run("stirling", conteneurs.SERVICES["stirling"]), "Conteneurs : les services ne répondent qu'à ce PC, pas à tout le réseau")

R_ = []; vrai = parental.subprocess.run; parental.subprocess.run = lambda a, **k: (R_.append(" ".join(a)), types.SimpleNamespace(returncode=0))[1]
json.dump({"nobody": {"on": True, "web": True}}, open(d + "/parental.json", "w")); parental.filtrage(d + "/parental.json"); parental.subprocess.run = vrai
dire(any(x.startswith("ip6tables") and "DNAT" in x and "[2a0d:2a00:1::]:53" in x for x in R_) and any(x.startswith("iptables") and "185.228.168.168:53" in x for x in R_), "Contrôle parental : le filtre vaut aussi en IPv6")

dire([projets.nettoyer(x) for x in ("..", "../../x", " Clip été ", ".cache")] == ["", "-..-x", "Clip été", "cache"], "Projets : un nom de projet ne sort pas du dossier XIII")

envoi.PORT = 0; envoi.cfg = lambda: {"envoi_auto": False}; Q = []; go = threading.Event(); envoi.notifier = lambda *a, **k: (Q.append(a[0]), go.wait(10), "non")[2]
rc = envoi.Recepteur(); srv = rc.serveur(); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start(); u = "http://127.0.0.1:%d%s" % (port, envoi.API)
with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
    s.sendall(("POST %s/register HTTP/1.1\r\nHost: x\r\nContent-Length: -1\r\n\r\n" % envoi.API).encode())
    try: r = b"200" in s.recv(200)
    except OSError: r = False
dire(r, "Envoi : une taille négative ne fait plus lire sans fin")
corps = json.dumps({"info": {"alias": "Tel"}, "files": {"a": {"fileName": "a.jpg", "size": 3}}}).encode(); T_ = []
ts = [threading.Thread(target=lambda: T_.append(code(u + "/prepare-upload", data=corps)[0])) for _ in range(4)]
for x in ts: x.start(); time.sleep(.1)
go.set(); [x.join(15) for x in ts]
dire(sorted(T_) == [403, 429, 429, 429] and len(Q) == 1, "Envoi : un appareil ne peut pas inonder l'écran de demandes %s" % (sorted(T_)))
srv.shutdown()

def script(nom, chemin):
    l = importlib.machinery.SourceFileLoader(nom, chemin); m = importlib.util.module_from_spec(importlib.util.spec_from_loader(nom, l)); l.exec_module(m); return m
if "evdev" not in sys.modules:
    K = {"KEY_" + x: i + 2 for i, x in enumerate(["Q", "A", "W", "Z", "SEMICOLON", "M", "BACKSPACE", "SPACE", "LEFTSHIFT", "RIGHTSHIFT", "CAPSLOCK"])}
    e_ = types.SimpleNamespace(EV_KEY=1, EV_SYN=0, EV_MSC=4, KEY={v: k for k, v in K.items()}, **K); sys.modules["evdev"] = types.SimpleNamespace(ecodes=e_); sys.modules["evdev.ecodes"] = e_
cl = script("xc_audit", os.path.join(RACINE, "usr/local/sbin/xiii-clavier")); cl.R = tempfile.mkdtemp(); victime = d + "/victime"; open(victime, "w").write("intact")
k = cl.Clavier(); k.emettre = lambda *a: None; k.uid = os.getuid(); k.abrev = {"adr"}; k.buf = "adr"; os.symlink(victime, cl.R + "/tape-%d" % k.uid); k.saisie(cl.E.KEY_SPACE)
json.dump(["abc"], open(cl.R + "/abrev-%d.json" % (os.getuid() + 1), "w"))
dire(open(victime).read() == "intact" and open(cl.R + "/tape-%d" % k.uid).read() == "adr" and cl.abreviations() == (None, set()), "Clavier : un lien piégé ne fait rien écrire en administrateur, et un compte ne parle pas pour un autre")

t = open(os.path.join(RACINE, "usr/local/bin/xiii-theme-systeme")).read(); ns = {}; exec(t[t.index("import json"):t.index("d = json.load")], ns)
s_ = d + "/prive.png"; open(s_, "w").write("secret"); os.chmod(s_, 0o600); os.environ["PKEXEC_UID"] = str(os.getuid() + 1)
try: ns["copier"](s_, d + "/sortie.png"); r = False
except SystemExit: r = not os.path.exists(d + "/sortie.png")
os.environ["PKEXEC_UID"] = str(os.getuid()); ns["copier"](s_, d + "/sortie.png"); del os.environ["PKEXEC_UID"]
dire(r and open(d + "/sortie.png").read() == "secret", "Écran de connexion : une « photo de profil » ne sert pas à lire un fichier interdit")

vrai = MJ.urllib.request.urlopen; MJ.urllib.request.urlopen = lambda *a, **k: io.BytesIO(b"003f" + b"a" * 40 + b" refs/heads/beta\n003f" + b"b" * 40 + b" refs/heads/main\n0044" + b"c" * 40 + b" refs/heads/beta-x\n")
dire((MJ.tete("beta"), MJ.tete("main")) == ("a" * 40, "b" * 40), "Mise à jour : l'administrateur prend le vrai dernier commit de la branche, pas un numéro donné"); MJ.urllib.request.urlopen = vrai

# --- un module remplacé ou amputé : « M.processus » doit exister dans le module que M désigne (24/12 : memoire.py écrasé par un autre du même nom)
def publics(T):
    N = set(); etoile = False
    for n in ast.walk(T):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)): N.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store): N.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)): etoile |= any(a.name == "*" for a in n.names); N |= {(a.asname or a.name).split(".")[0] for a in n.names}
    return N, etoile
A_ = {os.path.basename(f)[:-3]: ast.parse(open(f).read()) for f in glob.glob(P + "/xiii/*.py")}; X_ = {k: publics(v) for k, v in A_.items()}; L = []
def portee(n, alias, f):
    """Les alias posés dans une fonction ne valent que pour elle."""
    ici = dict(alias); corps = [x for x in ast.iter_child_nodes(n)]; pile = list(corps)
    while pile:
        x = pile.pop()
        if isinstance(x, ast.ImportFrom) and (x.level and not x.module or x.module == "xiii"): ici.update({a.asname or a.name: a.name for a in x.names if a.name in X_})
        if not isinstance(x, (ast.FunctionDef, ast.Lambda, ast.ClassDef)): pile += ast.iter_child_nodes(x)
    if isinstance(n, (ast.FunctionDef, ast.Lambda)): [ici.pop(a.arg, None) for a in n.args.args]
    def voir(x):
        if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and isinstance(x.ctx, ast.Load) and x.value.id in ici:
            N, e = X_[ici[x.value.id]]
            if not e and x.attr not in N and not x.attr.startswith("__"): L.append("%s:%d %s.%s" % (f, x.lineno, ici[x.value.id], x.attr))
        for y in ast.iter_child_nodes(x):
            if isinstance(y, (ast.FunctionDef, ast.Lambda)): portee(y, ici, f)
            else: voir(y)
    for x in corps:
        if isinstance(x, (ast.FunctionDef, ast.Lambda)): portee(x, ici, f)
        else: voir(x)
for f, T_ in A_.items(): portee(T_, {}, f)
dire(not L, "Modules : tout ce qu'un programme demande à un autre existe %s" % (sorted(set(L))[:8] or ""))
