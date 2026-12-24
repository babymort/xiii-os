# OS XIII — Téléphone Android sur le PC (comme « Lien avec le téléphone » de Windows / Caméra de continuité de macOS) :
#   • afficher et piloter l'écran du téléphone dans une fenêtre (souris, clavier, son), par câble USB ou Wi-Fi ;
#   • utiliser sa caméra (avant ou arrière) dans une fenêtre, ou comme webcam du PC pour les visios (OBS, Firefox, Meet, Teams…).
# Moteur libre scrcpy (Genymobile, Apache 2.0) ; webcam virtuelle par v4l2loopback (installée au premier usage).
# Le téléphone : Paramètres › À propos › appuyer 7 fois sur « Numéro de build », puis Options pour les développeurs › Débogage USB
# (ou Débogage sans fil pour le Wi-Fi, Android 11 et plus). La caméra demande Android 12 ou plus.
# Application développée par Matthieu Lamotte.
import os, sys, re, shutil, subprocess, glob
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from . import systeme as S

WEBCAM = "/dev/video42"
LABEL = "Téléphone XIII"


# caméra virtuelle /dev/video42, partagée par le miroir (Android) et DroidCam (iPhone, Android)
PREPARER_WEBCAM = ("modprobe v4l2loopback devices=1 video_nr=42 card_label='%s' exclusive_caps=1 2>/dev/null || { export DEBIAN_FRONTEND=noninteractive; apt-get update -qq; "
       "apt-get install -y v4l2loopback-dkms linux-headers-$(uname -r) && modprobe v4l2loopback devices=1 video_nr=42 card_label='%s' exclusive_caps=1; }; "
       "echo v4l2loopback > /etc/modules-load.d/xiii-webcam.conf; echo \"options v4l2loopback devices=1 video_nr=42 card_label='%s' exclusive_caps=1\" > /etc/modprobe.d/xiii-webcam.conf") % (LABEL, LABEL, LABEL)
DROIDCAM = "https://github.com/dev47apps/droidcam-linux-client/releases/download/v2.2.0/droidcam_2.2.0.zip"

def installer_droidcam(progres=lambda t: None):
    """Client DroidCam (dev47apps, GPL) : deux programmes à poser, sans paquet Debian."""
    import tempfile, zipfile
    from . import config
    with tempfile.TemporaryDirectory() as d:
        progres("Téléchargement…"); zipfile.ZipFile(config.telecharger(DROIDCAM, d + "/d.zip")).extractall(d)
        progres("Installation (mot de passe administrateur)…")
        r = subprocess.run(["pkexec", "sh", "-c", "apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y libgtk-3-0t64 libayatana-appindicator3-1 libusbmuxd-2.0-7 usbmuxd adb; "
                            "install -m 755 \"$0/droidcam\" \"$0/droidcam-cli\" /usr/local/bin/ && { " + PREPARER_WEBCAM + "; }", d], capture_output=True, text=True)
    if r.returncode or not webcam_prete(): raise RuntimeError(((r.stderr or "").strip().splitlines() or ["installation annulée"])[-1][:160] if r.returncode else "caméra virtuelle impossible à préparer (redémarrez le PC)")


def appareils():
    """[(série, modèle)] des téléphones vus par adb (autorisés)."""
    if not shutil.which("adb"): return []
    try: o = subprocess.run(["adb", "devices", "-l"], capture_output=True, text=True, timeout=10).stdout
    except Exception: return []
    L = []
    for l in o.splitlines()[1:]:
        p = l.split()
        if len(p) >= 2 and p[1] == "device":
            m = re.search(r"model:(\S+)", l); L.append((p[0], (m.group(1) if m else p[0]).replace("_", " ")))
        elif len(p) >= 2 and p[1] == "unauthorized": L.append((p[0], "non autorisé — acceptez sur le téléphone"))
    return L


def webcam_prete(): return os.path.exists(WEBCAM)


class Miroir(Gtk.Application):
    def __init__(self): super().__init__(application_id="fr.xiii.miroir"); self.procs = []

    def do_activate(self):
        if getattr(self, "w", None): self.w.present(); return
        from .ui import boite, label, bouton, ico, vider
        from .appli import preparer
        self.U = dict(boite=boite, label=label, bouton=bouton, ico=ico, vider=vider); preparer("")
        w = Gtk.ApplicationWindow(application=self, title="Téléphone Android"); w.set_default_size(620, 560); self.w = w
        v = boite(True, 12, margin_top=20, margin_bottom=16, margin_start=24, margin_end=24); sc = Gtk.ScrolledWindow(); sc.set_child(v); w.set_child(sc)
        h = boite(False, 12); h.append(ico("smartphone", 32, "c")); h.append(label("Téléphone Android", "page-titre", hexpand=True))
        h.append(bouton(None, "refresh-cw", "plat", tip="Chercher à nouveau", rappel=self.maj)); v.append(h)
        self.zone = boite(True, 8); v.append(self.zone)
        v.append(label("Sans câble (Android 11 et plus)", "groupe-titre"))
        v.append(label("Sur le téléphone : Options pour les développeurs › Débogage sans fil › Associer avec un code. Tapez ici l'adresse et le code affichés.", "attenue", wrap=True))
        r = boite(False, 6); self.e_adr = Gtk.Entry(placeholder_text="192.168.1.20:37000", hexpand=True); self.e_code = Gtk.Entry(placeholder_text="code", width_chars=8)
        r.append(self.e_adr); r.append(self.e_code); r.append(bouton("Associer", None, "fantome", rappel=self.associer)); v.append(r)
        r2 = boite(False, 6); self.e_con = Gtk.Entry(placeholder_text="Puis l'adresse de connexion : 192.168.1.20:41234", hexpand=True)
        r2.append(self.e_con); r2.append(bouton("Connecter", None, "fantome", rappel=self.connecter)); v.append(r2)
        self.l = label("", "attenue", wrap=True); v.append(self.l)
        w.connect("close-request", lambda *_: (self.arreter(), False)[1]); w.present()
        if not shutil.which("scrcpy"): self.installer()
        else: self.maj()

    def installer(self):
        self.l.set_text("Première fois : installation de scrcpy…")
        from . import logiciels as L
        S.en_fond(lambda: L.installer("apt:scrcpy", lambda t: GLib.idle_add(self.l.set_text, t)), lambda r: (self.l.set_text("" if shutil.which("scrcpy") else "Installation impossible (connexion ?)"), self.maj()))

    def maj(self):
        U = self.U; U["vider"](self.zone); self.zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
        S.en_fond(appareils, self.rendu)

    def rendu(self, L):
        U = self.U; U["vider"](self.zone)
        if isinstance(L, Exception) or not L:
            self.zone.append(U["label"]("Aucun téléphone. Branchez-le en USB avec le débogage USB activé (Paramètres › À propos › 7 appuis sur « Numéro de build », "
                                        "puis Options pour les développeurs › Débogage USB), et acceptez la demande sur le téléphone.", "attenue", wrap=True)); return
        for serie, modele in L:
            self.zone.append(U["label"](modele, "groupe-titre"))
            if "non autorisé" in modele: continue
            g = Gtk.FlowBox(max_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=8, row_spacing=8)
            for ic, t, args in (("monitor-smartphone" if os.path.exists("/usr/share/xiii/lucide/monitor-smartphone.svg") else "smartphone", "Afficher et piloter l'écran", ["--window-title", "Écran — " + modele]),
                                ("camera", "Caméra arrière (fenêtre)", ["--video-source=camera", "--camera-facing=back", "--no-audio", "--window-title", "Caméra — " + modele]),
                                ("camera", "Caméra avant (fenêtre)", ["--video-source=camera", "--camera-facing=front", "--no-audio", "--window-title", "Caméra — " + modele])):
                g.append(U["bouton"](t, ic, "fantome", rappel=lambda serie=serie, args=args: self.lancer(serie, args)))
            g.append(U["bouton"]("Webcam du PC (visios)", "video", "pilule", rappel=lambda serie=serie: self.webcam(serie)))
            self.zone.append(g)

    def lancer(self, serie, args):
        p = subprocess.Popen(["scrcpy", "-s", serie] + args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, start_new_session=True)
        self.procs.append(p); GLib.timeout_add_seconds(3, lambda: (self.verifier(p), False)[1])

    def verifier(self, p):
        if p.poll() is not None:
            err = [l for l in (p.stderr.read() or "").splitlines() if "ERROR" in l or "error" in l]
            self.l.set_text("scrcpy s'est arrêté : %s" % (err[-1] if err else "voir le téléphone (autorisation ?)") + ("  — la caméra demande Android 12 ou plus." if "camera" in " ".join(err).lower() else ""))

    def webcam(self, serie):
        if not webcam_prete():
            self.l.set_text("Préparation de la webcam virtuelle (une fois, mot de passe administrateur)…")
            def fini(r):
                if webcam_prete(): self.webcam(serie)
                else: self.l.set_text("Webcam virtuelle impossible à préparer (connexion Internet ? noyau ?).")
            S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", PREPARER_WEBCAM]).returncode, fini); return
        self.lancer(serie, ["--video-source=camera", "--camera-facing=back", "--no-audio", "--v4l2-sink=" + WEBCAM, "--no-video-playback"])
        self.l.set_text("La caméra du téléphone est la webcam « %s » : choisissez-la dans OBS, Firefox, Meet, Teams… Fermez cette fenêtre pour arrêter." % LABEL)

    def associer(self):
        a, c = self.e_adr.get_text().strip(), self.e_code.get_text().strip()
        if not a or not c: return
        S.en_fond(lambda: subprocess.run(["adb", "pair", a, c], capture_output=True, text=True, timeout=30).stdout, lambda o: self.l.set_text("Associé ✓ — tapez l'adresse de connexion." if "Success" in str(o) else "Association refusée : %s" % str(o).strip()[-120:]))

    def connecter(self):
        a = self.e_con.get_text().strip()
        if not a: return
        S.en_fond(lambda: subprocess.run(["adb", "connect", a], capture_output=True, text=True, timeout=30).stdout, lambda o: (self.l.set_text(str(o).strip()[-120:]), self.maj()))

    def arreter(self):
        for p in self.procs:
            try: os.killpg(p.pid, 15)
            except Exception: pass


def main():
    sys.exit(Miroir().run(sys.argv[:1]))
