# OS XIII — tablette en second écran : adresse par le câble USB, taille d'écran lue sur la tablette, gestes du doigt rejoués par le bureau.
#   python3 tests/tablette.py        (avec labwc installé, le doigt est essayé pour de vrai dans un bureau sans écran)
# Application développée par Matthieu Lamotte.
import sys, os, json, time, tempfile, subprocess, urllib.request, urllib.error, shutil
sys.path.insert(0, "/usr/lib/xiii")
import gi; gi.require_version("Gtk", "4.0")
from xiii import tablette as T, diffusion as D
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info != "" and not ok else ""), flush=True)
B = tempfile.mkdtemp(prefix="xiii-tab-"); os.environ["PATH"] = B + ":" + os.environ["PATH"]; J = B + "/journal"
open(B + "/adb", "w").write('#!/bin/sh\necho "$*" >> %s\ncase "$*" in\n  *"wm size"*) echo "Physical size: 1752x2800";;\n  *"am start"*) [ -f %s/sansnav ] && echo "Error: Activity not started" || echo "Starting: Intent";;\n  *reverse*) [ -f %s/debranche ] && { echo "error: device offline" >&2; exit 1; };;\nesac\nexit 0\n' % (J, B, B)); os.chmod(B + "/adb", 0o755)

# --- la taille : toujours en paysage, paire, jamais plus large que ce que le PC tient
R = {t: T.taille_usb(t) for t in ("Physical size: 1752x2800", "Physical size: 800x1280", "Physical size: 2560x1600\nOverride size: 1600x1000", "")}
dit(list(R.values()) == [(1920, 1200), (1280, 800), (1600, 1000), (1280, 800)], "taille lue sur la tablette, en paysage, 1920 de large au plus", R)

# --- le câble : l'adresse revient sur la tablette, la page s'ouvre, et un échec se dit
e = T.ouvrir_usb("R52X", 8792, "abc234"); j = open(J).read()
dit(e == "" and "-s R52X reverse tcp:8792 tcp:8792" in j and "http://localhost:8792/abc234/" in j, "par le câble : la page s'ouvre seule sur la tablette", (e, j))
open(B + "/sansnav", "w"); e = T.ouvrir_usb("R52X", 8792, "abc234"); dit("http://localhost:8792/abc234/" in e, "sans navigateur : l'adresse à ouvrir est donnée", e)
open(B + "/debranche", "w"); e = T.ouvrir_usb("R52X", 8792, "abc234"); dit("device offline" in e, "câble débranché : on dit pourquoi", e)

# --- les gestes : seulement de notre page, avec le code, et seulement si l'écran les accepte
recu = []; d = D.Diffusion(port=18792, nom="essai"); d.capturer = lambda: None; url = d.demarrer(); base = "http://127.0.0.1:18792/"
def poster(chemin, corps=b'[["m",1,2]]', origine="http://127.0.0.1:18792"):
    try: return urllib.request.urlopen(urllib.request.Request(base + chemin, corps, {"Origin": origine}), timeout=5).status
    except urllib.error.HTTPError as x: return x.code
page = lambda: urllib.request.urlopen(base + d.code + "/", timeout=5).read().decode()
muet = (poster(d.code + "/doigt"), "if(false)" in page()); d.geste = recu.append
dit(muet == (404, True) and not recu, "un écran seulement montré refuse les gestes", muet)
ok = poster(d.code + "/doigt"); c = (poster("zzzzzz/doigt"), poster(d.code + "/doigt", origine="http://ailleurs.exemple"), poster(d.code + "/doigt", b"pas du json"))
dit(ok == 204 and recu == [[["m", 1, 2]]] and c == (404, 404, 404) and "if(true)" in page() and "{" + "CODE}" not in page(), "gestes reçus de notre page, refusés sans le code ou depuis un autre site", (ok, recu, c)); d.arreter()

# --- le doigt, pour de vrai : labwc sans écran, une fenêtre témoin qui note les clics
if shutil.which("labwc") and sys.argv[-1] != "--dedans":
    r = tempfile.mkdtemp(prefix="xiii-run-"); os.chmod(r, 0o700)
    env = dict(os.environ, XDG_RUNTIME_DIR=r, WLR_BACKENDS="headless", WLR_RENDERER="pixman", WLR_LIBINPUT_NO_DEVICES="1", GDK_BACKEND="wayland", HOME=r, GSK_RENDERER="cairo"); env.pop("DISPLAY", None); env.pop("WAYLAND_DISPLAY", None)
    f = r + "/temoin.py"; open(f, "w").write("""
import sys, threading, time; sys.path.insert(0, "/usr/lib/xiii")
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from xiii import tablette as T
V = []; app = Gtk.Application(application_id="fr.xiii.temoin")
def act(a):
    w = Gtk.ApplicationWindow(application=a); w.fullscreen(); z = Gtk.Box(); w.set_child(z)
    for n in (1, 3): g = Gtk.GestureClick(button=n); g.connect("released", lambda g, k, x, y, n=n: V.append((n, round(x / z.get_width(), 1), round(y / z.get_height(), 1)))); z.add_controller(g)
    s = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL); s.connect("scroll", lambda s, x, y: V.append(("r", y > 0)) or False); z.add_controller(s); w.present()
    def jouer():
        d = T.Doigt("HEADLESS-1"); time.sleep(1.5); d([["m", 32768, 16384]]); time.sleep(.2); d([["b", 0, 1], ["b", 0, 0]]); time.sleep(.3); d([["m", 6554, 52428], ["b", 1, 1], ["b", 1, 0]]); time.sleep(.3); d([["r", 1]]); time.sleep(.5); d.fermer()
        print("VU", V, flush=True); GLib.idle_add(a.quit)
    threading.Thread(target=jouer, daemon=True).start()
app.connect("activate", act); app.run(None)
""")
    try: o = subprocess.run(["dbus-run-session", "--", "timeout", "25", "labwc", "-s", "sh -c \"%s %s; kill $LABWC_PID\"" % (sys.executable, f)], env=env, capture_output=True, text=True, timeout=40); t = o.stdout + o.stderr
    except subprocess.TimeoutExpired as x: t = str(x.stdout)
    vu = [l for l in t.splitlines() if l.startswith("VU")]
    dit(vu and "(1, 0.5, 0." in vu[0] and "(3, 0.1, 0.8)" in vu[0] and "('r', True)" in vu[0], "le doigt clique, clique à droite et fait défiler au bon endroit, dans un vrai labwc", vu or t[-600:])
print("%d OK, %d échec(s)" % tuple(N)); sys.exit(bool(N[1]))
