# OS XIII — essais des nouveautés de plateau : journal, rushes, antenne, versions, archives, bilan, bureaux par projet, réponses.
#   python3 tests/nouveautes.py [DOSSIER_DES_CAPTURES]
import os, sys, json, time, tempfile, subprocess, datetime as dt
H = tempfile.mkdtemp(); os.environ["HOME"] = H; [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")]
sys.path.insert(0, "/usr/lib/xiii")
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "Nouveautés : " + t, flush=True); return ok
from xiii import config, projets
for p in ("Concert", "Vieux clip"): os.makedirs(os.path.join(projets.BASE, p, "01_Rushes"))
config.modifier(projet_actif="Concert")

from xiii import journal as J, calculs_prod as P
J.ajouter("Bonne énergie, garder la fin", "bon", "10:00:05:12", H + "/A001.mov"); J.ajouter("=2+2; micro qui frotte | piste 3", "son", "10:01:00:00"); J.ajouter("", "revoir", "09:59:59:24"); L = J.lire()
d = J.exporter(L, dt.date.today().isoformat()); F = {os.path.splitext(f)[1]: open(os.path.join(d, f), "rb").read() for f in os.listdir(d)}; e = F[".edl"].decode()
dire(len(L) == 3 and L[0]["type"] == "bon" and F[".pdf"][:4] == b"%PDF" and "'=2+2" in F[".csv"].decode("utf-8-sig"), "journal : PDF et tableau (une formule tapée reste du texte)")
dire("001  001      V     C        09:59:59:24 10:00:00:00" in e and "|C:ResolveColorGreen |M:Bonne énergie, garder la fin |D:1" in e and e.count("|M:") == 3 and "frotte / piste" in e, "journal : marqueurs EDL pour Resolve, dans l'ordre du timecode")
t, ips = J.timecode(); dire(P.tc_images(t, "25") > 0 and ips == 25, "journal : timecode de l'horloge (%s)" % t)

from xiii import rushes as R
def rush(n, tc, coul, s=4):
    f = "%s/%s" % (H, n); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=%s:s=320x180:r=25:d=%d" % (coul, s), "-f", "lavfi", "-i", "sine=1000:d=%d" % s, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=%d" % s, "-map", "0:v", "-map", "1:a", "-map", "2:a",
                    "-filter:a:0", "volume=0dB", "-c:v", "mjpeg", "-c:a", "pcm_s16le", "-timecode", tc, f]); return f
a, b = rush("cam A,1.mov", "10:00:00:00", "red"), rush("cam é 2.mov", "09:59:58:00", "blue"); I = [R.sonde(a), R.sonde(b)]
dire(I[0]["tc"] == "10:00:00:00" and R.calages(I) == [0, 2] and R.calages([I[0], dict(I[1], tc="12:00:00:00")]) is None and R.calages([I[0], dict(I[1], tc=None)]) is None, "rushes : calage sur le timecode commun")
cmd, cale = R.commande_comparer([a, b], I)
if subprocess.run(["which", "mpv"], capture_output=True).returncode == 0:
    s = subprocess.run(["mpv", "--no-config", "--vo=image", "--vo-image-outdir=" + H + "/im", "--vo-image-format=png", "--ao=null", "--frames=1", "--untimed"] + cmd[2:], capture_output=True, text=True); f = H + "/im/00000001.png"
    from PIL import Image; im = Image.open(f).convert("RGB") if os.path.exists(f) else Image.new("RGB", (4, 4)); g, dr = im.getpixel((im.width // 4, im.height // 2)), im.getpixel((im.width * 3 // 4, im.height // 2))
    dire(im.width == 3840 and g[0] > 150 > g[2] and dr[2] > 150 > dr[0], "rushes : les deux plans côte à côte dans la même image %s %s %s" % (im.size, g, dr) + ("" if im.width > 4 else s.stdout[-300:]))
lua = "/usr/share/xiii/lecteur/xiii.lua"
if subprocess.run(["which", "mpv"], capture_output=True).returncode == 0:
    import socket
    os.makedirs(H + "/.local/share/xiii/LUT"); open(H + "/.local/share/xiii/LUT/Négatif, test.cube", "w").write("LUT_3D_SIZE 2\n" + "".join("%d %d %d\n" % (1 - r, 1 - g, 1 - bl) for bl in (0, 1) for g in (0, 1) for r in (0, 1)))
    so = H + "/mpv.sock"; p = subprocess.Popen(["mpv", "--no-config", "--vo=null", "--ao=null", "--pause", "--script=" + lua, "--input-conf=/usr/share/xiii/lecteur/input.conf", "--input-ipc-server=" + so, a], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(2)
    c = socket.socket(socket.AF_UNIX); c.connect(so); c.settimeout(5); fl = c.makefile("rw")
    def mpv(*x):
        fl.write(json.dumps({"command": x, "request_id": 9}) + "\n"); fl.flush()
        while True:
            z = json.loads(fl.readline())
            if z.get("request_id") == 9: return z.get("data")
    mpv("keypress", "u"); time.sleep(1); v1 = mpv("get_property", "vf"); mpv("keypress", "u"); time.sleep(.5); v2 = mpv("get_property", "vf"); p.kill()
    dire(len(v1) == 1 and v1[0]["label"] == "xiiilut" and v2 == [], "Lecteur : touche u, la LUT s'applique puis s'enlève")
N = R.niveaux(a); t = R.dire_niveaux(N); dire(len(N) == 2 and -20 < N[0][1] < -15 and N[1][1] < -80 and "muette" in t.splitlines()[1] and "muette" not in t.splitlines()[0], "rushes : niveau de chaque piste, la muette est signalée")
m = [{"word": w, "start": i * .5, "end": i * .5 + .4} for i, w in enumerate("on se retrouve demain à huit heures devant le théâtre".split())] + [{"word": "coupez", "start": 9, "end": 9.5}]
s = R.decouper(m); dire(len(s) == 2 and s[1][2] == "coupez" and s[0][1] <= 6 and R.srt(s).startswith("1\n00:00:00,000 --> 00:00:04,900\n") and all(len(l) <= 42 for l in R.srt(s).splitlines()), "transcription : sous-titres coupés aux silences")

from xiii import antenne as AN
h = lambda s: time.mktime(time.strptime("2026-12-24 " + s, "%Y-%m-%d %H:%M:%S"))
dire(AN.restant("20:30", h("20:29:15")) == 45 and AN.restant("20:30:00", h("20:31:00")) == -60 and AN.restant("00:10", h("23:50:00")) == 1200 and AN.restant("25:00") is None and AN.restant("bientôt") is None, "horloge d'antenne : compte à rebours, passage de minuit compris")

from xiii import versions as V
f = H + "/devis.txt"; open(f, "w").write("un"); V.garder(f); x = V.garder(f); time.sleep(.01); open(f, "w").write("deux !"); V.garder(f); L = V.lister(f); c = V.ressortir(f, L[1])
dire(x is None and len(L) == 2 and open(c).read() == "un" and open(f).read() == "deux !" and c != V.ressortir(f, L[1]), "versions : l'ancienne ressort à côté, rien n'est écrasé")

from xiii import archivage as AR, copie
q = os.path.join(projets.BASE, "Vieux clip"); os.makedirs(q + "/Proxies"); open(q + "/01_Rushes/é 1.mov", "wb").write(os.urandom(3000)); open(q + "/Proxies/p.mov", "wb").write(b"x" * 500); os.makedirs(H + "/disque")
r = AR.archiver("Vieux clip", H + "/disque"); z = [l.split("  ") for l in open(os.path.join(r["dossier"], "SOMMES." + ("xxh64" if copie.ALGO == "xxHash64" else "md5")))]; k = copie._h(); k.update(open(os.path.join(r["dossier"], "01_Rushes/é 1.mov"), "rb").read())
dire(r["fichiers"] == 1 and r["laisses_de_cote"] == 500 and not r["erreurs"] and z[0][0] == k.hexdigest() and os.path.exists(q + "/01_Rushes/é 1.mov"), "archivage : copie vérifiée, sommes jointes, proxies laissés, original intact")
def rate(*a, **k):
    try: AR.archiver(*a, **k); return False
    except RuntimeError: return True
n = len(os.listdir(H + "/disque")); dire(rate("Vieux clip", q + "/01_Rushes") and rate("Vieux clip", H + "/disque", arret=lambda: True) and len(os.listdir(H + "/disque")) == n, "archivage : refusé dans le projet lui-même, un arrêt ne laisse rien derrière")

from xiii import bilan as B, temps_ecran as T, studio as ST
hier = dt.date.today() - dt.timedelta(days=1); T.ajouter("Kdenlive", 7200, hier); T.ajouter("Kdenlive", 60, dt.date.today()); D = ST.Donnees("Concert"); D.taches().append({"id": "1", "titre": "Livrer V1", "statut": "fait", "fait_le": hier.isoformat()}); D.ecrire("taches")
b = B.calculer(); dire(b["applis"] == [("Kdenlive", 7200)] and b["taches"] == ["Livrer V1"] and b["avenir"] == [] and "2 h 00" in B.phrase(b), "bilan : la semaine écoulée, sans aujourd'hui (%s)" % B.phrase(b))
dire(B.notifier() is False and config.charger()["bilan_vu"] != "" and B.notifier() is False, "bilan : jamais deux fois la même semaine")

from xiii import bureaux as BX
rc = os.path.join(H, ".config/labwc/rc.xml"); os.makedirs(os.path.dirname(rc), exist_ok=True); open(rc, "w").write('<labwc_config><desktops number="2"><names><name>Bureau 1</name><name>Bureau 2</name></names></desktops></labwc_config>'); BX.RC = rc
for fn in (BX.lire, BX.ecrire): fn.__defaults__ = tuple(rc if isinstance(x, str) and x.endswith("rc.xml") else x for x in fn.__defaults__)
x = BX.pour_projet("Concert"), BX.pour_projet("Vieux clip"), BX.pour_projet("Concert"); dire(x == (2, 3, 2) and BX.lire()[1][:3] == ["Bureau 1", "Concert", "Vieux clip"], "un bureau par projet, retrouvé par son nom %s" % (x,))

from xiii import notifs as NO, profils as PR
class C:
    def emit_signal(self, *a): self.a = a
s = NO.Serveur.__new__(NO.Serveur); s.conn = C(); s.liste = {7: 1}; vus = []; s.fermee = vus.append; envoye = []; s._signal = lambda n, v: envoye.append((n, v.unpack())); s.repondre(7, "J'arrive")
dire(envoye[0] == ("NotificationReplied", (7, "J'arrive")) and vus == [7] and "NotificationReplied" in NO.XML and PR.PAR_CLE["plateau"][4]["coupe"], "réponse directe à une notification, profil Plateau silencieux")

# ------------------------------------------------------------------ à l'écran
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
if not Gtk.init_check(): print("(pas d'écran : fenêtres non essayées)"); sys.exit()
SORTIE = sys.argv[1] if len(sys.argv) > 1 else None
def tourner(s): b = GLib.MainLoop(); GLib.timeout_add(int(s * 1000), b.quit); b.run()
def photo(w, nom):
    if not SORTIE: return
    pa = Gtk.WidgetPaintable.new(w); n = None
    for _i in range(20):
        sn = Gtk.Snapshot(); pa.snapshot(sn, w.get_width(), w.get_height()); n = sn.to_node()
        if n: break
        tourner(.03)
    if n: w.get_native().get_renderer().render_texture(n, None).save_to_png(os.path.join(SORTIE, nom + ".png"))
erreurs = []; sys.excepthook = lambda *e: (erreurs.append(str(e[1])), sys.__excepthook__(*e))
a = J.fenetre(); a.register(None); a.activate(); tourner(.6); photo(a.get_active_window(), "nouv-journal"); dire(not erreurs and a.get_active_window(), "fenêtre du journal"); a.get_active_window().destroy()
run = Gtk.Application.run
def essai(mod, arg, nom, avant=None):
    """Lance main() du module, attend, photographie, ferme."""
    def r(self, _a=None):
        self.register(None); self.activate(); tourner(.9); w = self.get_windows()[0]; photo(w, nom); w.destroy(); return 0
    Gtk.Application.run = r; sys.argv = ["x"] + arg
    try: mod.main()
    except SystemExit: pass
    finally: Gtk.Application.run = run
    dire(not erreurs, "fenêtre " + nom); erreurs.clear()
config.modifier(regie_antenne=time.strftime("%H:%M:%S", time.localtime(time.time() + 50)))
essai(AN, [], "nouv-antenne"); essai(V, [f], "nouv-versions"); essai(AR, ["Vieux clip"], "nouv-archivage"); essai(B, [], "nouv-bilan")
