# OS XIII — indicateur de volume (touches son du clavier) façon Android, plusieurs styles au choix (Paramètres › Son) :
#   android : pilule verticale au bord droit, glissable ; pilule : barre horizontale en bas au centre ;
#   ligne : fine barre en haut de l'écran ; rond : jauge circulaire au centre.
# Disparaît 1,6 s après la dernière action ; molette ou glisser dessus pour régler.
# Application développée par Matthieu Lamotte.
import subprocess, re, math
import gi
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, GLib
from gi.repository import Gtk4LayerShell as LS
from . import theme
from .ui import boite, label, ico

STYLES = [("android", "Android : pilule au bord droit"), ("pilule", "Pilule en bas"), ("ligne", "Ligne en haut de l'écran"), ("rond", "Jauge ronde au centre")]
CIBLE = "@DEFAULT_AUDIO_SINK@"


def _run(c, **k):
    try: return subprocess.run(c, timeout=2, **k)
    except (OSError, subprocess.SubprocessError): return None      # pas de PipeWire (machine virtuelle, test) : l'indicateur s'affiche quand même


def lire():
    """(volume 0..1.5, muet)"""
    r = _run(["wpctl", "get-volume", CIBLE], capture_output=True, text=True); o = r.stdout if r else ""
    m = re.search(r"([\d.]+)", o or "")
    return (float(m.group(1)) if m else 0.0), "MUTED" in (o or "")


def regler(v=None, pas=None, muet=None):
    if muet is not None: _run(["wpctl", "set-mute", CIBLE, "toggle" if muet == "bascule" else ("1" if muet else "0")])
    if pas is not None: _run(["wpctl", "set-volume", "-l", "1.0", CIBLE, "%d%%%s" % (abs(pas), "+" if pas > 0 else "-")])
    if v is not None: _run(["wpctl", "set-volume", "-l", "1.0", CIBLE, "%.2f" % max(0, min(1, v))])


class OSD:
    def __init__(self, shell):
        self.shell = shell; self.w = None; self.style = None; self._src = 0; self._muet_maj = False

    def construire(self, style):
        if self.w: self.w.destroy()
        self.style = style
        w = Gtk.Window(application=self.shell); LS.init_for_window(w); LS.set_namespace(w, "xiii-osd"); LS.set_layer(w, LS.Layer.OVERLAY)
        LS.set_keyboard_mode(w, LS.KeyboardMode.NONE); w.add_css_class("xiii-surface"); w.add_css_class("osd-" + style)
        ancres = {"android": "r", "pilule": "b", "ligne": "tlr", "rond": ""}[style]
        for c, e in (("t", LS.Edge.TOP), ("b", LS.Edge.BOTTOM), ("l", LS.Edge.LEFT), ("r", LS.Edge.RIGHT)): LS.set_anchor(w, e, c in ancres)
        if style == "android": LS.set_margin(w, LS.Edge.RIGHT, 18)
        if style == "pilule": LS.set_margin(w, LS.Edge.BOTTOM, 90)
        self.ic = ico("volume-2", 20, "t")
        if style == "rond":
            self.da = Gtk.DrawingArea(content_width=150, content_height=150); self.da.set_draw_func(self.dessiner_rond)
            ov = Gtk.Overlay(); ov.set_child(self.da); c = boite(True, 2, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER); c.append(self.ic)
            self.l = label("", "osd-chiffre", xalign=0.5); c.append(self.l); ov.add_overlay(c); w.set_child(ov); self.sc = None
        else:
            vert = style == "android"
            self.sc = Gtk.Scale.new_with_range(Gtk.Orientation.VERTICAL if vert else Gtk.Orientation.HORIZONTAL, 0, 1, .01)
            self.sc.set_draw_value(False); self.sc.set_inverted(vert); self.sc.add_css_class("osd-echelle")
            if vert: self.sc.set_size_request(-1, 220)
            elif style == "pilule": self.sc.set_size_request(320, -1)
            self.sc.connect("value-changed", lambda s: None if self._muet_maj else (regler(v=s.get_value()), self.relancer()))
            self.l = label("", "osd-chiffre", xalign=0.5)
            b = boite(vert, 10, "osd-boite", margin_top=4, margin_bottom=4, margin_start=4, margin_end=4)
            if style == "ligne": b = boite(False, 10, "osd-boite"); self.sc.set_hexpand(True)
            for x in ((self.sc, self.ic) if vert else (self.ic, self.sc, self.l)): b.append(x)
            if vert: b.append(self.l)
            w.set_child(b)
        sc = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.VERTICAL)
        sc.connect("scroll", lambda c, dx, dy: (regler(pas=-5 if dy > 0 else 5), self.montrer(), True)[2]); w.add_controller(sc)
        g = Gtk.GestureClick(); g.connect("released", lambda *_: (regler(muet="bascule"), self.montrer()) if self.style == "rond" else None); self.ic.add_controller(g)
        self.w = w

    def dessiner_rond(self, da, cr, l, h):
        v, m = getattr(self, "_v", (0, False)); r = min(l, h) / 2 - 8
        p = self.shell.p; F, T = ([int(theme.couleur_pleine(p[k], p["fond"])[i:i + 2], 16) / 255 for i in (1, 3, 5)] for k in ("panneau_plein", "texte"))
        cr.set_source_rgba(*F, .92); cr.arc(l / 2, h / 2, r + 6, 0, 2 * math.pi); cr.fill()
        cr.set_line_width(8); cr.set_source_rgba(*T, .15); cr.arc(l / 2, h / 2, r - 6, 0, 2 * math.pi); cr.stroke()
        a = (self.shell.cfg.get("accent") or "#f0b378").lstrip("#"); rgb = [int(a[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        cr.set_source_rgba(*(rgb if not m else (.5, .5, .5)), 1); cr.arc(l / 2, h / 2, r - 6, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(v, 1)); cr.stroke()

    def action(self, nom):
        """volume-plus, volume-moins, volume-muet, volume (montrer)."""
        if nom == "volume-plus": regler(pas=5)
        elif nom == "volume-moins": regler(pas=-5)
        elif nom == "volume-muet": regler(muet="bascule")
        self.montrer()

    def montrer(self):
        style = self.shell.cfg.get("osd_style", "android")
        if style == "aucun": return
        if style != self.style or not self.w: self.construire(style)
        v, m = lire(); self._v = (v, m)
        self.ic.set_from_paintable(ico("volume-x" if m or v == 0 else "volume-1" if v < .34 else "volume-2", 20, "t").get_paintable())
        self.l.set_text("Muet" if m else "%d" % round(v * 100))
        if self.sc: self._muet_maj = True; self.sc.set_value(min(v, 1)); self._muet_maj = False
        else: self.da.queue_draw()
        self.w.set_visible(True); self.w.present(); self.relancer()

    def relancer(self):
        if self._src: GLib.source_remove(self._src)
        self._src = GLib.timeout_add(1600, lambda: (setattr(self, "_src", 0), self.w.set_visible(False), False)[2])
