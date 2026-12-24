# OS XIII — le bureau : ce que la barre, le haut, le menu et les services partagent.
# Application développée par Matthieu Lamotte.
import os, re, glob, shutil, sys, time, datetime, subprocess, signal, pwd, unicodedata, threading
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from gi.repository import Gtk4LayerShell as LS
from . import concentration as CONC
from . import config, theme, systeme as S, apps, notifs, panneaux as P, widgets as W, profils, vues, tray, claude
from . import imitation_bureau as IB
from .bureau import Bureau
from .fenetres import Gestionnaire
from .ui import *

HB, HH = 48, 32   # hauteurs barre des tâches / barre du haut (HB suit le réglage « Taille de la barre »)
TAILLES_BARRE = {"petite": (40, 22), "normale": (48, 26), "grande": (58, 32)}     # hauteur de la barre, taille des icônes d'applis
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

def glisser_deposer(b, cle, deposer):
    """Bouton déplaçable (glisser) et cible de dépôt : deposer(cle_source) quand une autre appli est lâchée dessus."""
    src = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
    src.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(cle))
    src.connect("drag-begin", lambda s_, d_: s_.set_icon(Gtk.WidgetPaintable.new(s_.get_widget()), s_.get_widget().get_width() // 2, s_.get_widget().get_height() // 2))   # pas de « b » : pas de cycle
    b.add_controller(src)
    dt = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)
    dt.connect("drop", lambda t, v, x, y: (GLib.idle_add(lambda: (deposer(v), False)[1]), True)[1] if v != cle else False)
    b.add_controller(dt)


def accroches():
    try: return [l.split("\t")[1] for l in open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-accroches")).read().splitlines() if l.count("\t") >= 6]
    except OSError: return []


def couche(win, niveau, ancres, marges=None, clavier=LS.KeyboardMode.NONE, ns="xiii", exclusif=None):
    LS.init_for_window(win)
    LS.set_namespace(win, ns)
    LS.set_layer(win, niveau)
    for e in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
        LS.set_anchor(win, e, e in ancres)
    for e, v in (marges or {}).items():
        LS.set_margin(win, e, v)
    LS.set_keyboard_mode(win, clavier)
    if exclusif == "auto": LS.auto_exclusive_zone_enable(win)
    elif exclusif is not None: LS.set_exclusive_zone(win, exclusif)
    win.add_css_class("xiii-surface")


def EST_PIP(t):
    t = (t or "").lower()
    return t in ("picture-in-picture", "picture in picture", "image dans l'image", "incrustation vidéo") or t.startswith("vignette xiii")


def capteurs_utilises():
    if S.out(["sh", "-c", "pactl list short source-outputs 2>/dev/null | grep -v -e cava -e pavucontrol -e xiii | head -1"], 2).strip(): return "micro utilisé (visio ou enregistrement)"
    if glob.glob("/dev/video*") and S.out(["sh", "-c", "fuser /dev/video* 2>/dev/null | head -c 40"], 2).strip(): return "caméra utilisée"
    return ""

def jauge_ronde(valeur, centre=None, taille=20):
    """Petite jauge circulaire (style « rond » des indicateurs)."""
    o = Gtk.Overlay(); da = Gtk.DrawingArea(); da.set_size_request(taille, taille)
    def dessin(a, cr, w, h):
        import math
        c = a.get_color(); acc = Gdk.RGBA(); acc.parse(ACC.get("c", "#f0b378"))
        r = min(w, h) / 2 - 1.5; cr.set_line_width(2.2)
        cr.set_source_rgba(c.red, c.green, c.blue, .22); cr.arc(w / 2, h / 2, r, 0, 2 * math.pi); cr.stroke()
        cr.set_source_rgba(acc.red, acc.green, acc.blue, 1); cr.arc(w / 2, h / 2, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * max(0, min(1, valeur))); cr.stroke()
    da.set_draw_func(dessin); o.set_child(da)
    if centre: o.add_overlay(centre)
    return o

def vue_menu(v=None):
    """Vue de « Toutes les applications » retenue (catégories / az), hors réglages pour ne pas reconstruire le bureau."""
    f = os.path.expanduser("~/.cache/xiii/menu-vue")
    if v:
        try: os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(v)
        except OSError: pass
        return v
    try: return open(f).read().strip()
    except OSError: return "az"

def ia_basculer():
    """Volet IA : action D-Bus de l'appli déjà lancée (instantané), sinon lancement."""
    try:
        Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync("fr.xiii.ia", "/fr/xiii/ia", "org.gtk.Actions", "Activate",
                                                               GLib.Variant("(sava{sv})", ("basculer", [], {})), None, Gio.DBusCallFlags.NO_AUTO_START, 400, None)
    except Exception:
        S.detacher("xiii-ia")


def precharger_ia():
    """Volet IA préparé caché 30 s après l'ouverture de session, si le PC a au moins 6 Go de mémoire."""
    try:
        if os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") >= 6 << 30: S.detacher(["xiii-ia", "--precharger"])
    except (ValueError, OSError): pass
    return False
