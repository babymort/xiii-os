# OS XIII — Dictaphone XIII (comme l'Enregistreur vocal de Windows / Dictaphone de macOS) : un gros bouton rouge,
# pause et reprise dans le même fichier, niveau du micro en direct, liste des enregistrements (écouter, renommer,
# supprimer, transcrire hors ligne avec Vosk, envoyer). Fichiers M4A (AAC) dans Musique › Enregistrements.
# Application développée par Matthieu Lamotte.
import os, sys, time, math, struct, array, shutil, datetime, threading, subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio

TAUX = 48000


def dossier():
    d = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_MUSIC) or os.path.expanduser("~/Musique")
    d = os.path.join(d, "Enregistrements"); os.makedirs(d, exist_ok=True); return d


def niveau(b):
    """Niveau (0..1) d'un bloc PCM 16 bits."""
    if len(b) < 2: return 0.0
    a = array.array("h"); a.frombytes(b[:len(b) // 2 * 2])
    pic = max(abs(min(a)), abs(max(a))) / 32768
    return max(0.0, min(1.0, 1 + 20 * math.log10(max(pic, 1e-5)) / 60))     # échelle −60 dB … 0 dB


def duree(f):
    try: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True, timeout=10).stdout.strip() or 0)
    except Exception: return 0


def hms(s):
    s = int(s); return ("%d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60)) if s >= 3600 else "%02d:%02d" % (s // 60, s % 60)


class Enregistrement:
    """micro (ffmpeg pulse) → PCM → Python (niveau, pause) → encodeur ffmpeg → .m4a"""
    def __init__(self, sortie, source="default", entree=None):
        self.sortie = sortie; self.pause = False; self.niv = 0.0; self.ecrit = 0; self.fini = False
        self.cap = None if entree else subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-f", "pulse", "-i", source, "-ac", "1", "-ar", str(TAUX), "-f", "s16le", "-"], stdout=subprocess.PIPE)
        self.entree = entree or self.cap.stdout
        self.enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ac", "1", "-ar", str(TAUX), "-i", "-", "-c:a", "aac", "-b:a", "128k",
                                    "-metadata", "title=" + os.path.splitext(os.path.basename(sortie))[0], sortie], stdin=subprocess.PIPE)
        self.t = threading.Thread(target=self.boucle, daemon=True); self.t.start()

    def boucle(self):
        while True:
            b = self.entree.read(TAUX // 10 * 2)          # 0,1 s
            if not b: break
            self.niv = niveau(b)
            if not self.pause:
                try: self.enc.stdin.write(b); self.ecrit += len(b)
                except (BrokenPipeError, ValueError): break
        try: self.enc.stdin.close()
        except Exception: pass
        self.enc.wait(); self.fini = True

    def secondes(self): return self.ecrit / 2 / TAUX

    def arreter(self):
        if self.cap: self.cap.terminate()
        self.t.join(10)
        return self.sortie


class Dictaphone(Gtk.Application):
    def __init__(self): super().__init__(application_id="fr.xiii.dictaphone"); self.enr = None; self.lecture = None

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        from .ui import boite, label, bouton, ico, vider
        from .appli import preparer
        self.U = dict(boite=boite, label=label, bouton=bouton, ico=ico, vider=vider)
        preparer(""".rec-gros { border-radius: 999px; min-width: 104px; min-height: 104px; background: #d83a3a; color: white; }
            .rec-gros.actif { background: #8f2424; } .chrono-rec { font-family: "IBM Plex Mono", monospace; font-size: 46px; font-weight: 300; }
            .carte-e { background: alpha(currentColor, .05); border-radius: 12px; padding: 10px 14px; } .carte-e.joue { background: alpha(@accent_bg_color, .18); }""")
        w = Gtk.ApplicationWindow(application=self, title="Dictaphone XIII"); w.set_default_size(860, 560); self.win = w
        r = boite(False, 0)
        g = boite(True, 14, margin_start=28, margin_end=28, margin_top=28, margin_bottom=24, valign=Gtk.Align.CENTER); g.set_size_request(320, -1)
        self.l_temps = label("00:00", "chrono-rec", xalign=.5); g.append(self.l_temps)
        self.vu = Gtk.LevelBar(min_value=0, max_value=1, value=0); self.vu.set_size_request(240, 10); self.vu.set_halign(Gtk.Align.CENTER); g.append(self.vu)
        self.b_rec = Gtk.Button(halign=Gtk.Align.CENTER); self.b_rec.add_css_class("rec-gros"); self.b_rec.set_child(ico("mic", 40, "#ffffff"))
        self.b_rec.set_tooltip_text("Enregistrer (Espace)"); self.b_rec.connect("clicked", lambda *_: self.basculer()); g.append(self.b_rec)
        h = boite(False, 10, halign=Gtk.Align.CENTER)
        self.b_pause = bouton("Pause", "pause", "fantome", rappel=self.pause); self.b_pause.set_sensitive(False); h.append(self.b_pause)
        self.b_stop = bouton("Terminer", "square", "pilule", rappel=self.terminer); self.b_stop.set_sensitive(False); h.append(self.b_stop)
        g.append(h)
        self.micros = self.lister_micros()
        self.dd = Gtk.DropDown.new_from_strings([n for n, _ in self.micros] or ["Micro par défaut"]); g.append(self.dd)
        self.l_info = label("Rangés dans Musique › Enregistrements", "attenue", "petit", xalign=.5, wrap=True); g.append(self.l_info)
        r.append(g); r.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        d = boite(True, 8, hexpand=True, margin_start=16, margin_end=16, margin_top=16, margin_bottom=16)
        t = boite(False, 8); t.append(label("Enregistrements", "page-titre", hexpand=True))
        t.append(bouton(None, "folder-open", "plat", tip="Ouvrir le dossier", rappel=lambda: subprocess.Popen(["xdg-open", dossier()]))); d.append(t)
        self.liste = boite(True, 6); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(self.liste); d.append(sc)
        r.append(d); w.set_child(r)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); w.add_controller(k)
        w.connect("close-request", self.fermer)
        self.remplir(); w.present()
        GLib.timeout_add(100, self.tic)

    def lister_micros(self):
        L = []
        try:
            for l in subprocess.run(["pactl", "list", "short", "sources"], capture_output=True, text=True, timeout=3).stdout.splitlines():
                c = l.split("\t")
                if len(c) > 1 and ".monitor" not in c[1]: L.append((c[1].split(".")[-1].replace("_", " ")[:40] or c[1], c[1]))
        except Exception: pass
        return L

    def touche(self, c, kv, *_):
        if kv == Gdk.KEY_space and not isinstance(self.win.get_focus(), (Gtk.Entry, Gtk.Text)): self.basculer(); return True
        return False

    # ---------------------------------------------------------------- enregistrement
    def basculer(self):
        if self.enr: self.pause(); return
        n = datetime.datetime.now()
        f = os.path.join(dossier(), "Enregistrement %s.m4a" % n.strftime("%Y-%m-%d %H-%M-%S"))
        src = self.micros[self.dd.get_selected()][1] if self.micros else "default"
        try: self.enr = Enregistrement(f, src)
        except Exception as e: self.l_info.set_text("Micro indisponible : %s" % e); return
        self.b_rec.add_css_class("actif"); self.b_pause.set_sensitive(True); self.b_stop.set_sensitive(True); self.dd.set_sensitive(False)
        self.l_info.set_text("Enregistrement en cours… Espace : pause")

    def pause(self):
        if not self.enr: return
        self.enr.pause = not self.enr.pause
        self.b_pause.get_child().get_last_child().set_text("Reprendre" if self.enr.pause else "Pause")
        self.l_info.set_text("En pause — Espace ou Reprendre pour continuer dans le même fichier" if self.enr.pause else "Enregistrement en cours… Espace : pause")

    def terminer(self):
        if not self.enr: return
        e = self.enr; self.enr = None
        self.b_rec.remove_css_class("actif"); self.b_pause.set_sensitive(False); self.b_stop.set_sensitive(False); self.dd.set_sensitive(True)
        self.b_pause.get_child().get_last_child().set_text("Pause")
        def fond():
            f = e.arreter(); GLib.idle_add(lambda: (self.l_info.set_text("Enregistré : " + os.path.basename(f)), self.remplir(), False)[2])
        threading.Thread(target=fond, daemon=True).start()

    def tic(self):
        e = self.enr
        if e:
            self.l_temps.set_text(hms(e.secondes())); self.vu.set_value(0 if e.pause else e.niv)
        else:
            self.vu.set_value(0)
        return True

    def fermer(self, *_):
        if self.enr: self.terminer()
        if self.lecture: self.lecture.terminate()
        return False

    # ---------------------------------------------------------------- liste
    def remplir(self):
        U = self.U; U["vider"](self.liste)
        F = sorted((os.path.join(dossier(), x) for x in os.listdir(dossier()) if x.lower().endswith((".m4a", ".ogg", ".opus", ".wav", ".mp3", ".flac"))),
                   key=os.path.getmtime, reverse=True)
        if not F: self.liste.append(U["label"]("Aucun enregistrement. Appuyez sur le bouton rouge.", "attenue", xalign=.5))
        for f in F[:200]:
            c = U["boite"](True, 4, "carte-e")
            h = U["boite"](False, 8)
            g = U["boite"](True, 0, hexpand=True)
            g.append(U["label"](os.path.splitext(os.path.basename(f))[0], "gras", ellipsize=True))
            g.append(U["label"]("%s · %s" % (hms(duree(f)), datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime("%d/%m/%Y %H:%M")), "attenue", "petit"))
            h.append(g)
            h.append(U["bouton"](None, "play", "plat", tip="Écouter / arrêter", rappel=lambda f=f, c=c: self.ecouter(f, c)))
            h.append(U["bouton"](None, "captions", "plat", tip="Transcrire en texte (hors ligne)", rappel=lambda f=f, c=c: self.transcrire(f, c)))
            h.append(U["bouton"](None, "pencil", "plat", tip="Renommer", rappel=lambda f=f, h=h: self.renommer(f, h)))
            h.append(U["bouton"](None, "share-2", "plat", tip="Envoyer (Transferts XIII)", rappel=lambda f=f: subprocess.Popen(["xiii-transferts", f])))
            h.append(U["bouton"](None, "trash-2", "plat", tip="Mettre à la corbeille", rappel=lambda f=f: (Gio.File.new_for_path(f).trash(None), self.remplir())))
            c.append(h)
            tx = os.path.splitext(f)[0] + ".txt"
            if os.path.exists(tx): c.append(U["label"](open(tx, encoding="utf-8", errors="replace").read()[:400], "petit", wrap=True))
            self.liste.append(c)

    def ecouter(self, f, c):
        if self.lecture and self.lecture.poll() is None:
            self.lecture.terminate(); joue = getattr(self, "_joue", None); self.lecture = None
            if joue: joue.remove_css_class("joue")
            if joue is c: return
        self.lecture = subprocess.Popen(["mpv", "--no-video", "--really-quiet", f]); self._joue = c; c.add_css_class("joue")
        def fin():
            if self.lecture is None or self.lecture.poll() is not None:
                c.remove_css_class("joue"); return False
            return True
        GLib.timeout_add(500, fin)

    def renommer(self, f, h):
        pop = Gtk.Popover(); pop.set_parent(h); e = Gtk.Entry(text=os.path.splitext(os.path.basename(f))[0], width_chars=30)
        def ok(*_):
            n = e.get_text().strip().replace("/", "-")
            if n:
                d = os.path.join(dossier(), n + os.path.splitext(f)[1])
                if not os.path.exists(d):
                    os.rename(f, d); tx = os.path.splitext(f)[0] + ".txt"
                    if os.path.exists(tx): os.rename(tx, os.path.splitext(d)[0] + ".txt")
            pop.popdown(); self.remplir()
        e.connect("activate", ok); pop.set_child(e); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup(); e.grab_focus()

    def transcrire(self, f, c):
        from . import synthese
        pb = Gtk.ProgressBar(); c.append(pb)
        def fond():
            try:
                if not synthese.modele(): synthese.telecharger_modele()
                t = synthese.transcrire(f, lambda x: GLib.idle_add(pb.set_fraction, x))
                open(os.path.splitext(f)[0] + ".txt", "w", encoding="utf-8").write(t)
                GLib.idle_add(lambda: (Gdk.Display.get_default().get_clipboard().set_text(t), self.l_info.set_text("Transcription copiée et rangée à côté de l'enregistrement"), self.remplir(), False)[3])
            except Exception as e:
                GLib.idle_add(lambda e=e: (self.l_info.set_text("Transcription impossible : %s" % e), c.remove(pb), False)[2])
        threading.Thread(target=fond, daemon=True).start()


def main():
    sys.exit(Dictaphone().run(sys.argv[:1]))
