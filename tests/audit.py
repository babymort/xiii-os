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
open(d + "/Partage/a.txt", "w").write("a" * 1000); open(d + "/Partage/sous/b.txt", "w").write("b"); open(d + "/Partage-prive/secret.txt", "w").write("secret"); os.symlink(d + "/Partage-prive/secret.txt", d + "/Partage/lien.txt")
T.S.detacher = lambda *a: None; p = T.Partage(d + "/Partage"); u = "http://127.0.0.1:%d/%s/" % (p.port, p.cle)
def code(url, **k):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, **k), timeout=10) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, b""
dire(code(u + "a.txt")[0] == 200 and code(u + "..%2FPartage-prive%2Fsecret.txt")[0] == 403 and code(u + "lien.txt")[0] == 403 and code(u.replace(p.cle, "x") + "a.txt")[0] == 404, "Partage réseau : impossible de sortir du dossier partagé")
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
