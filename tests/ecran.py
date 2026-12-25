# OS XIII — essais de « voir l'écran et prendre la main » (GD9), sur un vrai bureau labwc sans moniteur : image, souris, clavier, droits.
#   python3 tests/ecran.py [dossier du paquet xiii]
# Application développée par Matthieu Lamotte.
import os, sys
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a != "--garder"]; _dits = sys.stdout; sys.stdout = open(os.devnull, "w")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "distance.py"), encoding="utf-8").read().split("# --- entrée")[0])
sys.stdout = _dits; rates.clear()
import atexit, shutil, subprocess
from xiii import ecran as E, ordis as O
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE, écran : " + t, flush=True); ok or rates.append(t)
script("notify-send", "#!/bin/sh\necho \"$@\" >> %s/avis\n[ -e %s/couper ] && echo couper\nexit 0\n" % (M, M))
k = D.nouveau_code(); J = aller("POST", "/api/associer", {"code": k, "nom": "iPhone", "ouverture": OUV})[2]["Set-Cookie"].split("=", 1)[1].split(";")[0]
R = M + "/rt"; os.makedirs(R, mode=0o700); os.environ["XDG_RUNTIME_DIR"] = R; os.environ.pop("WAYLAND_DISPLAY", None)

r = [aller("GET", "/api/ecrans", b=J), aller("GET", "/api/ecran", b=J), aller("POST", "/api/main", {"g": [["t", "a"]]}, b=J)]
dire([x[0] for x in r] == [503] * 3 and "Paramètres" in r[0][1]["erreur"] and aller("GET", "/api/etat", b=J)[1]["ecran"] == "non", "coupé tant que tu ne l'as pas permis devant le PC")
G.regler(ecran_distance="voir"); r = aller("GET", "/api/ecran", b=J); dire(r[0] == 503 and "session" in r[1]["erreur"], "session fermée : dit clairement"); dire([aller("GET", "/api/ecran")[0], aller("POST", "/api/main", {})[0]] == [401, 401], "appareil inconnu : rien")
if not all(map(shutil.which, ("labwc", "grim", "wtype"))): dire(True, "labwc, grim ou wtype manque ici : l'image et la main ne sont pas essayées"); print("%d échec(s)" % len(rates)); sys.stdout.flush(); os._exit(bool(rates))

# --- un vrai bureau et une fenêtre qui note ce qu'elle reçoit
P_ = [subprocess.Popen(["labwc"], env=dict(os.environ, WLR_BACKENDS="headless", WLR_LIBINPUT_NO_DEVICES="1", WLR_RENDERER="pixman", XDG_CONFIG_HOME=M + "/vide"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
def finir(c): [p.kill() for p in P_]; print("%d échec(s)" % len(rates)); sys.stdout.flush(); os._exit(c)
fin = time.time() + 10
while not E.prise() and time.time() < fin: time.sleep(.1)
if "unrecognized" in subprocess.run(["wlr-randr", "--json"], env=E._env(), capture_output=True, text=True).stderr:                 # vieille version : la même réponse, réécrite
    vrai = shutil.which("wlr-randr"); script("wlr-randr", "#!%s\nimport subprocess, json, re\nprint(json.dumps([{'name': n, 'enabled': True} for n in re.findall(r'^(\\S+) \"', subprocess.run([%r], capture_output=True, text=True).stdout, re.M)]))\n" % (sys.executable, vrai))
LOG = M + "/temoin"; open(LOG, "w").close(); open(M + "/temoin.py", "w").write('''
import gi; gi.require_version("Gtk", "4.0"); from gi.repository import Gtk, Gdk
f = open(%r, "a", buffering=1); a = Gtk.Application()
def act(a):
    w = Gtk.ApplicationWindow(application=a); t = Gtk.TextView(); w.set_child(t); b = t.get_buffer()
    g = Gtk.GestureClick(button=0); g.set_propagation_phase(1); g.connect("pressed", lambda g, n, x, y: f.write("clic %%d %%d %%d %%d\\n" %% (g.get_current_button(), n, x, y))); g.connect("released", lambda g, n, x, y: f.write("fin %%d\\n" %% g.get_current_button())); w.add_controller(g)
    s = Gtk.EventControllerScroll(flags=3); s.set_propagation_phase(1); s.connect("scroll", lambda c, x, y: (f.write("molette %%g\\n" %% y), False)[1]); w.add_controller(s)
    k = Gtk.EventControllerKey(); k.set_propagation_phase(1); k.connect("key-pressed", lambda c, v, _k, st: (f.write("touche %%s %%d\\n" %% (Gdk.keyval_name(v), bool(st & Gdk.ModifierType.CONTROL_MASK))), False)[1]); w.add_controller(k)
    b.connect("changed", lambda b: f.write("texte " + b.get_text(b.get_start_iter(), b.get_end_iter(), False).replace("\\n", "|") + "\\n")); w.connect("notify::is-active", lambda *_: f.write("pret\\n")); w.maximize(); w.present()
a.connect("activate", act); a.run()
''' % LOG)
P_.append(subprocess.Popen([sys.executable, M + "/temoin.py"], env=dict(os.environ, WAYLAND_DISPLAY=os.path.basename(E.prise() or ""), GDK_BACKEND="wayland", GSK_RENDERER="cairo", GTK_A11Y="none"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
fin = time.time() + 15
while "pret" not in open(LOG).read() and time.time() < fin: time.sleep(.1)
time.sleep(.5)
def note(): return open(LOG, encoding="utf-8").read()
def main(*g, s=""): n = len(note()); r = aller("POST", "/api/main", {"g": list(g), "s": s}, b=J); time.sleep(.35); return r[0], note()[n:].strip().split("\n")

# --- voir
r = aller("GET", "/api/ecrans", b=J)[1]; dire(r["mode"] == "voir" and len(r["sorties"]) == 1, "l'écran est trouvé"); S_ = r["sorties"][0]
r = aller("GET", "/api/ecran?e=0.5&s=" + S_, b=J); dire(r[0] == 200 and r[1][:2] == b"\xff\xd8" and len(r[1]) < 200000, "l'écran arrive, en petite image (%d Ko)" % (len(r[1]) // 1024))
t = time.time(); x = aller("GET", "/api/ecran?e=0.5&s=%s&v=%s" % (S_, r[2]["X-Vue"]), b=J); dire(x[0] == 204 and 1.5 < time.time() - t < 6, "rien n'a bougé : rien n'est renvoyé"); V = r[2]["X-Vue"]
r = aller("GET", "/api/ecran?plein=1", b=J); dire(r[1][:4] == b"\x89PNG" and "attachment" in r[2]["Content-Disposition"], "une capture à garder, en pleine taille")
dire(aller("GET", "/api/ecran?s=" + "x;reboot", b=J)[0] in (200, 503) and open(M + "/avis").read().count("voit cet écran") == 1 and any(x["genre"] == "Écran regardé" for x in AC.demandes()), "le PC prévient une fois par visite, et le note")
dire(aller("POST", "/api/main", {"g": [["b", 0, 1]]}, b=J)[0] == 503 and "clic" not in note(), "permis de voir seulement : la souris ne répond pas")

# --- prendre la main
G.regler(ecran_distance="main"); r = main(["m", 32768, 32768], ["b", 0, 1], ["b", 0, 0]); dire(r[0] == 200 and any(l.startswith("clic 1 1") for l in r[1]) and "fin 1" in r[1], "un clic, au bon endroit %s" % r[1])
time.sleep(.6); r = main(["b", 0, 1], ["b", 0, 0], ["b", 0, 1], ["b", 0, 0]); dire(any(l.startswith("clic 1 2") for l in r[1]), "un double-clic"); r = main(["r", 2, 0]); dire("molette 2" in r[1], "la molette")
r = main(["t", "Été à 5 € « ça marche »"]); dire(r[1][-1] == "texte Été à 5 € « ça marche »", "du texte, accents compris"); r = main(["k", "Return"], ["k", "a", ["ctrl"]]); dire("touche Return 0" in r[1] and "touche a 1" in r[1], "Entrée et Ctrl + A")
n = len(note()); r = [main(["k", x])[1] for x in ("rm", "-h", "XF86PowerOff", "a")]; dire(len(note()) == n, "une touche hors liste est ignorée"); dire([main(["m", "x", 1])[0], main(["m"])[0], main(["b", 7, 1], ["b", 7, 0])[0]] == [503, 503, 200], "un geste illisible ne casse rien")
r = aller("GET", "/api/ecran?e=0.5&s=%s&v=%s" % (S_, V), b=J); dire(r[0] == 200 and r[2]["X-Vue"] != V, "l'écran change : la nouvelle image part")
main(["b", 0, 1]); n = len(note()); E.lacher(); time.sleep(.3); dire("fin 1" in note()[n:] or "fin 1" in note()[-40:], "page disparue bouton enfoncé : il est relâché")
open(M + "/couper", "w").close(); E._vus.clear(); aller("GET", "/api/ecran", b=J); time.sleep(.5); dire(E.mode() == "non" and aller("GET", "/api/ecran", b=J)[0] == 503, "bouton Couper de la notification : l'écran ne se montre plus")

# --- depuis un autre de tes ordinateurs, jamais sans le réglage de celui-ci
G.regler(ecran_distance="voir"); jp = "p" * 43; D.inscrire("montage", jp, genre="pc", hote="montage.tail1234.ts.net"); O.vient_de = lambda h, ip: True; a = aller("GET", "/api/ecran", b=jp)[0]; G.regler(ecran_distance="non"); dire([a, aller("GET", "/api/ecran", b=jp)[0]] == [200, 503], "un PC lié voit l'écran seulement si ce PC-ci le permet")
finir(bool(rates))
