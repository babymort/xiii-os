# OS XIII — la fenêtre rapide de GUSTAVE (Ctrl + Alt + G) : une question sans quitter ce qu'on fait, ou sur ce qu'on a à l'écran.
#   xiii-rapide            montre la fenêtre, ou la cache si elle est déjà là
#   xiii-rapide --appel    « Gustave » vient d'être dit (oreille.py) : la montre, sans jamais la cacher
# La photo de l'écran est prise avant que la fenêtre ne s'affiche (regard.py). La page est celle de GUSTAVE, servie à ce compte seul (page_locale.py).
# Dix minutes sans servir : le programme s'arrête et rend sa mémoire.
# Application développée par Matthieu Lamotte.
import os, sys
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("WebKit", "6.0"); gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio, WebKit
from gi.repository import Gtk4LayerShell as LS
from . import page_locale as L, regard as V, systeme as S
from .appli import preparer
from .ui import label

class Rapide(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.rapide", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE); self.win = None; self.fin = 0

    def do_command_line(self, cl):
        if self.win and self.win.get_visible():
            if "--appel" in cl.get_arguments(): self.win.present()     # « Gustave » alors qu'elle est déjà là : la page suit l'appel, à la même place
            else: self.cacher()
            return 0
        V.prendre()
        if not self.win: self.construire()
        if self.fin: GLib.source_remove(self.fin); self.fin = 0
        self.placer("--appel" in cl.get_arguments()); self.win.set_visible(True); self.win.present(); self.vue and self.vue.grab_focus(); return 0

    def placer(self, ile):
        """Appelée par la voix : un visage et une phrase, en haut à droite. Par le raccourci : la fenêtre entière, au milieu."""
        w = self.win; l, h = (468, 172) if ile else (648, 548); w.set_default_size(l, h); w.set_size_request(l, h)
        if LS.is_supported():
            LS.set_anchor(w, LS.Edge.RIGHT, ile); LS.set_margin(w, LS.Edge.TOP, 0 if ile else 90); LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND if ile else LS.KeyboardMode.EXCLUSIVE)          # l'île ne prend pas le clavier à ce qu'on est en train de faire
        b = w.get_child(); b and (b.add_css_class if ile else b.remove_css_class)("ile")
    def construire(self):
        preparer(".rapide { background: @window_bg_color; border: 1px solid alpha(currentColor, .14); border-radius: 18px; box-shadow: 0 12px 40px alpha(black, .4); margin: 24px; } .rapide.ile { background: alpha(@window_bg_color, .72); border-radius: 62px; margin: 12px 18px; }")
        w = self.win = Gtk.Window(application=self, title="GUSTAVE rapide"); self.hold(); self.vue = None
        if LS.is_supported():
            LS.init_for_window(w); LS.set_namespace(w, "xiii-rapide"); LS.set_layer(w, LS.Layer.OVERLAY); LS.set_anchor(w, LS.Edge.TOP, True); LS.set_margin(w, LS.Edge.TOP, 90); LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE)
        w.set_decorated(False); w.set_default_size(648, 548); b = Gtk.Box(css_classes=["rapide"], overflow=Gtk.Overflow.HIDDEN); w.set_child(b)
        s = L.ouvrir(0, False); V.fermer[0] = lambda: GLib.idle_add(self.cacher); V.grand[0] = lambda cid: S.detacher(["xiii-gustave", "fenetre"] + (["--conversation", cid] if cid else []))
        if not s: b.append(label("GUSTAVE ne peut pas ouvrir sa page sur ce PC.", wrap=True, margin_top=24, margin_start=24, margin_end=24)); return
        from .vitre import vue
        v = self.vue = vue(s.server_port, WebKit.NetworkSession.new_ephemeral()); c = Gdk.RGBA(); c.parse("rgba(0,0,0,0)"); v.set_background_color(c)
        v.load_uri(L.adresse(s.server_port, "&rapide")); b.append(v)
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); k.connect("key-pressed", lambda _c, t, *_: (self.cacher(), True)[1] if t == Gdk.KEY_Escape else False); w.add_controller(k)

    def cacher(self):
        self.win.set_visible(False)
        if self.fin: GLib.source_remove(self.fin)
        self.fin = GLib.timeout_add_seconds(600, lambda: (setattr(self, "fin", 0), self.quit(), False)[2]); return False

def main():
    os.environ.pop("LD_PRELOAD", None)                               # chargé ; ne pas le transmettre à ce qu'on ouvre
    sys.exit(Rapide().run(sys.argv))
