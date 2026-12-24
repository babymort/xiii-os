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
