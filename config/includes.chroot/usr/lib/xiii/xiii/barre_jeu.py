# OS XIII — Barre de jeu (comme la Xbox Game Bar de Windows, Super + G) : par-dessus le jeu, sans le quitter —
# performances en direct (processeur, carte graphique, mémoire, températures), capture d'écran et vidéo, son et micro,
# compteur d'images (MangoHud) pour les prochains lancements, Ne pas déranger. Super + G ou Échap pour refermer.
# Application développée par Matthieu Lamotte.
import os, sys, time, subprocess, signal
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gtk4LayerShell as LS

PID = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-barre-jeu.pid")


def volume():
    try:
        o = subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True, text=True, timeout=2).stdout.split()
        return float(o[1]), "[MUTED]" in o
    except Exception: return .5, False


def micro_coupe():
    try: return "[MUTED]" in subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"], capture_output=True, text=True, timeout=2).stdout
    except Exception: return False


class BarreJeu(Gtk.Application):
    def __init__(self): super().__init__(application_id="fr.xiii.barre-jeu"); self.prec = None

    def do_activate(self):
        if getattr(self, "w", None): self.quit(); return
        from .ui import boite, label, bouton, ico, interrupteur
        from .appli import preparer
        from . import config, jeux, taches
        self.T = taches; self.cfg = config.charger()
        preparer("""window.xiii-surface { background: transparent; } .bj { background: alpha(#141210, .9); border-radius: 12px; padding: 14px; border: 1px solid alpha(#f0b378, .25); }
            .bj-carte { background: alpha(white, .05); border-radius: 12px; padding: 10px 12px; } .bj-val { font-family: "IBM Plex Mono", monospace; font-size: 20px; }
            .bj-titre { color: #f0b378; font-weight: 700; letter-spacing: .06em; font-size: 13px; }""", noir=True)
        w = Gtk.Window(application=self); self.w = w
        LS.init_for_window(w); LS.set_namespace(w, "xiii-barre-jeu"); LS.set_layer(w, LS.Layer.OVERLAY)
        LS.set_anchor(w, LS.Edge.TOP, True); LS.set_margin(w, LS.Edge.TOP, 28); LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND)
        w.add_css_class("xiii-surface")
        k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda c, kv, *_: (self.quit(), True)[1] if kv == Gdk.KEY_Escape else False); w.add_controller(k)
        racine = boite(False, 12, "bj")
        # ---- performances
        perf = boite(True, 6, "bj-carte"); perf.append(label("PERFORMANCES", "bj-titre"))
        self.v = {}
        for cle, nom in (("cpu", "Processeur"), ("gpu", "Carte graphique"), ("ram", "Mémoire"), ("temp", "Température")):
            r = boite(False, 10); r.append(label(nom, "attenue", hexpand=True)); l = label("—", "bj-val"); r.append(l); perf.append(r)
            pb = Gtk.LevelBar(min_value=0, max_value=1); pb.set_size_request(200, 4); perf.append(pb); self.v[cle] = (l, pb)
        racine.append(perf)
        # ---- capture
        cap = boite(True, 6, "bj-carte"); cap.append(label("CAPTURE", "bj-titre"))
        cap.append(bouton("Capture d'écran", "camera", "fantome", rappel=lambda: self.apres(["xiii-capture", "ecran"])))
        self.b_rec = bouton("Enregistrer", "circle-dot" if os.path.exists("/usr/share/xiii/lucide/circle-dot.svg") else "video", "fantome",
                            rappel=lambda: self.apres(["xiii-capture", "video", "ecran", "son"])); cap.append(self.b_rec)
        cap.append(bouton("Dossier des captures", "folder-open", "plat", rappel=lambda: self.apres(["xiii-fichiers", os.path.expanduser("~/Images/Captures")])))
        racine.append(cap)
        # ---- son
        son = boite(True, 6, "bj-carte"); son.append(label("SON", "bj-titre"))
        vol, muet = volume()
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); sc.set_value(vol * 100); sc.set_size_request(200, -1); sc.set_draw_value(False)
        sc.connect("value-changed", lambda s: subprocess.Popen(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "%d%%" % s.get_value()]))
        son.append(label("Volume", "attenue")); son.append(sc)
        r = boite(False, 8); r.append(label("Micro coupé", hexpand=True))
        r.append(interrupteur(micro_coupe(), lambda on: subprocess.Popen(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "1" if on else "0"]))); son.append(r)
        racine.append(son)
        # ---- jeu
        jeu = boite(True, 6, "bj-carte"); jeu.append(label("JEU", "bj-titre"))
        r = boite(False, 8); r.append(label("Compteur d'images (MangoHud)", hexpand=True))
        r.append(interrupteur("MANGOHUD=1" in jeux.env_lire(), lambda on: jeux.mangohud(on))); jeu.append(r)
        jeu.append(label("Pour les jeux lancés ensuite", "attenue", "petit"))
        r = boite(False, 8); r.append(label("Ne pas déranger", hexpand=True))
        r.append(interrupteur(self.cfg.get("ne_pas_deranger"), lambda on: config.modifier(ne_pas_deranger=on))); jeu.append(r)
        gm = "actif" if subprocess.run(["sh", "-c", "gamemoded -s 2>/dev/null | grep -q 'is active'"]).returncode == 0 else "inactif"
        jeu.append(label("GameMode : " + gm, "attenue", "petit"))
        jeu.append(bouton("Gestionnaire des tâches", "activity", "plat", rappel=lambda: self.apres(["xiii-taches"])))
        racine.append(jeu)
        w.set_child(racine); w.present()
        try: open(PID, "w").write(str(os.getpid()))
        except Exception: pass
        self.mesurer(); GLib.timeout_add(1000, self.mesurer)
        self.hold()

    def apres(self, cmd):
        self.w.set_visible(False)
        GLib.timeout_add(300, lambda: (subprocess.Popen(cmd, start_new_session=True), self.quit(), False)[2])

    def mesurer(self):
        T = self.T
        tot, idle = T.cpu_total()
        if self.prec:
            dt, di = tot - self.prec[0], idle - self.prec[1]; c = max(0, min(1, 1 - di / dt)) if dt else 0
            self.v["cpu"][0].set_text("%d %%" % (c * 100)); self.v["cpu"][1].set_value(c)
        self.prec = (tot, idle)
        mt, mu = T.memoire(); self.v["ram"][0].set_text("%.1f / %.0f Go" % (mu / 1e9, mt / 1e9)); self.v["ram"][1].set_value(mu / mt if mt else 0)
        g = T.gpu()
        if g and g[1] is not None: self.v["gpu"][0].set_text("%d %%" % g[1]); self.v["gpu"][1].set_value(g[1] / 100)
        else: self.v["gpu"][0].set_text("—")
        t = T.temperatures()
        if t:
            m = max(x for _, x in t); self.v["temp"][0].set_text("%d °C" % m); self.v["temp"][1].set_value(min(1, m / 100))
        return True


def main():
    try:                                     # Super + G une 2e fois : referme la barre
        pid = int(open(PID).read())
        if pid != os.getpid(): os.kill(pid, signal.SIGTERM); os.remove(PID); return
    except Exception: pass
    sys.exit(BarreJeu().run(sys.argv[:1]))
