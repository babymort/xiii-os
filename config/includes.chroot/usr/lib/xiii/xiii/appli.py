# OS XIII — gabarit commun des applications XIII : fenêtre, thème, volet d'onglets à gauche (comme la Suite XIII).
# Application développée par Matthieu Lamotte.
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib
from . import config, theme
from .ui import *

def preparer(css_en_plus="", noir=False):
    cfg = config.charger(); cfg = theme.nuit(cfg) if noir else cfg; couleurs(cfg)
    css = Gtk.CssProvider(); css.load_from_string(theme.unifier("window { background-color: %s; }" % theme.palette(cfg)["fond"] + """
        .volet { padding: 12px 8px; min-width: 210px; }
        .volet .onglet { border-radius: 12px; padding: 8px 12px; background: transparent; border: none; }
        .volet .onglet:hover { background: alpha(currentColor, .06); }
        .volet .onglet.actif { background: alpha(@accent_bg_color, .2); }
        .volet .onglet.actif label { font-weight: 700; }
        .barre-ensemble { background: alpha(currentColor, .06); border-radius: 999px; padding: 4px; }
        .onglet-haut { background: transparent; border: none; box-shadow: none; border-radius: 999px; padding: 6px 16px; min-height: 26px; }
        .onglet-haut:hover { background: alpha(currentColor, .05); }
        .onglet-haut.actif { background: @card_bg_color; box-shadow: 0 1px 3px rgba(0,0,0,.14); } .onglet-haut.actif label { font-weight: 600; }
        .chiffre { font-family: "IBM Plex Mono", monospace; }
        .carte { padding: 12px 16px; }
        .ligne-tab { padding: 6px 10px; border-radius: 12px; }
        .ligne-tab:hover { background: alpha(currentColor, .05); }
        .ligne-tab.choisi { background: alpha(@accent_bg_color, .22); }
    """ + theme.css_parametres(cfg) + css_en_plus, theme.palette(cfg)))        # le thème après : le Studio reprend la main sur ces réglages de base
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    return cfg

def habiller():
    """Utilitaires écrits en GTK nu (Bilan matériel, Animation de démarrage) : le thème du bureau, avec leurs classes à eux."""
    p = theme.palette(config.charger())
    return preparer(""".titre { font-family: "Space Grotesk", sans-serif; font-weight: 600; font-size: 24px; color: %(texte)s; }
        .sous, .val { color: %(attenue)s; } .nom { font-weight: 600; } .credit { color: %(attenue)s; font-size: 11px; } .conseil, .etat { font-size: 12px; color: %(accent_texte)s; }
        .carte { padding: 12px 16px; } .carte.actif { border: 1.5px solid %(texte)s; }
        .ok { color: #2f9e5b; font-size: 16px; } .ko { color: #d64545; font-size: 16px; } .neutre { color: %(attenue)s; font-size: 16px; }
        stackswitcher { border-spacing: 4px; } stackswitcher button { background: none; border: none; box-shadow: none; padding: 6px 14px; border-radius: 999px; }
        stackswitcher button:checked { background: %(carte)s; } stackswitcher button:checked label { font-weight: 600; }""" % p)

class Volet:
    """Volet d'onglets à gauche + pile de pages à droite."""
    def __init__(self, titre, sous=None):
        self.racine = boite(False, 0)
        self.nav = boite(True, 2, "volet", "nav"); self.nav.set_hexpand(False); self.nav.set_size_request(230, -1)
        self.nav.append(label(titre, "titre-astoria", margin_bottom=4, margin_start=8))
        if sous: self.nav.append(label(sous, "petit", "attenue", margin_start=8, margin_bottom=12, wrap=True, largeur=26))
        self.liste = boite(True, 2)
        sl = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, propagate_natural_height=True); sl.set_child(self.liste); self.nav.append(sl)
        self.pied = boite(True, 2, valign=Gtk.Align.END, margin_top=12); self.nav.append(self.pied)
        self.pied.append(label("Application développée par Matthieu Lamotte", "petit", "attenue", margin_start=8, wrap=True, largeur=26))
        self.pile = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, hexpand=True, vexpand=True)
        self.racine.append(self.nav); self.racine.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)); self.racine.append(self.pile)
        self.boutons = {}; self.rappels = {}

    def ajouter(self, cle, icone, nom, widget=None, rappel=None, section=None):
        if section: self.liste.append(label(section, "section", margin_start=8, margin_top=8))
        b = Gtk.Button(); b.add_css_class("onglet")
        bx = boite(False, 10)
        if icone is not None and not isinstance(icone, str): bx.append(gicon_image(icone, 16))          # icône d'appli (Gio.Icon)
        else: bx.append(ico(icone or "chevron-right", 16, "c"))
        bx.append(label(nom, ellipsize=True, hexpand=True)); b.set_child(bx)
        b.connect("clicked", lambda *_: self.aller(cle)); self.liste.append(b); self.boutons[cle] = b
        if widget is not None: self.pile.add_named(widget, cle)
        if rappel: self.rappels[cle] = rappel
        return b

    def aller(self, cle):
        for k, b in self.boutons.items(): (b.add_css_class if k == cle else b.remove_css_class)("actif")
        if cle in self.rappels: self.rappels[cle]()
        if self.pile.get_child_by_name(cle): self.pile.set_visible_child_name(cle)

def page(titre, sous=None, icone=None):
    """Page avec en-tête (titre en Space Grotesk) ; renvoie (défilant, contenu)."""
    v = boite(True, 12, margin_start=24, margin_end=24, margin_top=16, margin_bottom=16)
    h = boite(False, 12)
    if icone: h.append(ico(icone, 30, "c"))
    t = boite(True, 0, hexpand=True); t.append(label(titre, "page-titre")); h.append(t)
    if sous: t.append(label(sous, "attenue", wrap=True))
    v.append(h); v._entete = h
    sc = Gtk.ScrolledWindow(vexpand=True, hexpand=True); sc.set_child(v)
    return sc, v
