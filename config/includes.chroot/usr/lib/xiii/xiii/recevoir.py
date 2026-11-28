# OS XIII — Recevoir un écran (comme « Projection sur ce PC » de Windows / récepteur AirPlay de macOS) :
# un iPhone, un iPad ou un Mac affiche son écran (et son son) sur OS XIII avec « Recopie de l'écran » (AirPlay).
# Récepteur libre UxPlay (GPL), installé au premier usage ; visible sur le réseau tant que la fenêtre est ouverte.
# Application développée par Matthieu Lamotte.
import os, sys, socket, shutil, subprocess, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from . import systeme as S

PORTS = "7100,7000,7001"        # ports TCP (et UDP 6000, 6001, 7011) fixés pour pouvoir les ouvrir dans le pare-feu


class Recevoir(Gtk.Application):
    def __init__(self): super().__init__(application_id="fr.xiii.recevoir"); self.p = None

    def do_activate(self):
        if getattr(self, "w", None): self.w.present(); return
        from .ui import boite, label, bouton, ico
        from .appli import preparer
        preparer(".nom-recepteur { font-size: 22px; font-weight: 700; }")
        self.nom = "OS XIII — %s" % socket.gethostname()
        w = Gtk.ApplicationWindow(application=self, title="Recevoir un écran"); w.set_default_size(520, -1); self.w = w
        v = boite(True, 12, margin_top=22, margin_bottom=20, margin_start=26, margin_end=26)
        h = boite(False, 12); h.append(ico("cast", 34, "c")); h.append(label("Recevoir un écran", "page-titre")); v.append(h)
        v.append(label("Sur l'iPhone ou l'iPad : Centre de contrôle › Recopie de l'écran › choisissez :", "attenue", wrap=True))
        v.append(label(self.nom, "nom-recepteur", xalign=.5))
        v.append(label("Sur un Mac : Centre de contrôle › Recopie de l'écran. La vidéo et le son du téléphone s'affichent ici, "
                       "dans une fenêtre (double-clic : plein écran). Même Wi-Fi obligatoire.", "attenue", wrap=True))
        self.l = label("", wrap=True); v.append(self.l)
        if S.pare_feu(): v.append(label("Pare-feu actif : autorisez les ports TCP 7000, 7001, 7100 et UDP 6000, 6001, 7011 (Paramètres › Pare-feu).", "attenue", "petit", wrap=True))
        r = boite(False, 8, halign=Gtk.Align.END); self.b = bouton("Arrêter", None, "fantome", rappel=w.close); r.append(self.b); v.append(r)
        w.set_child(v); w.present(); w.connect("close-request", self.fermer)
        if shutil.which("uxplay"): self.demarrer()
        else: self.installer()

    def installer(self):
        self.l.set_text("Première fois : installation du récepteur (UxPlay, quelques Mo)…")
        from . import logiciels as L
        def fini(r):
            if isinstance(r, Exception) or not shutil.which("uxplay"): self.l.set_text("Installation impossible : %s" % (r if isinstance(r, Exception) else "connexion Internet ?")); return
            self.demarrer()
        S.en_fond(lambda: L.installer("apt:uxplay", lambda t: GLib.idle_add(self.l.set_text, t)), fini)

    def demarrer(self):
        self.p = subprocess.Popen(["uxplay", "-n", self.nom, "-nh", "-p", "tcp", PORTS, "-p", "udp", "6000,6001,7011"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, start_new_session=True)
        self.l.set_text("En attente d'un iPhone, d'un iPad ou d'un Mac…")
        GLib.timeout_add_seconds(2, self.surveiller)

    def surveiller(self):
        if self.p and self.p.poll() is not None:
            err = (self.p.stderr.read() or "").strip().splitlines()[-1:]
            self.l.set_text("Le récepteur s'est arrêté%s. Vérifiez qu'Avahi (découverte réseau) fonctionne." % ((" : " + err[0]) if err else "")); self.p = None
            return False
        return True

    def fermer(self, *_):
        if self.p:
            try: os.killpg(self.p.pid, 15)
            except Exception: pass
        return False


def main():
    sys.exit(Recevoir().run(sys.argv[:1]))
