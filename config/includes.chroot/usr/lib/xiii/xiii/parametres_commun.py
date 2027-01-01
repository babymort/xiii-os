# OS XIII — Paramètres : ce que toutes les pages partagent (lignes de réglage, listes, questions, rc.xml de labwc).
# Application développée par Matthieu Lamotte.
import os, sys, re, glob, json, ipaddress, shutil, subprocess, pwd, time, datetime, threading, urllib.request, urllib.parse, grp, shlex
import xml.etree.ElementTree as ET
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, Graphene
from . import config, theme, systeme as S, apps
from .ui import *
from . import animations as A
from .pages_index import GUSTAVE, PAGES, PAR_CLE, CATEGORIES, ALIAS, INDEX, REUNIES, DANS, AVANCES
from .panneaux import METEO

FONDS_PERSO = os.path.join(GLib.get_user_data_dir(), "xiii", "fonds")
RC = os.path.join(GLib.get_user_config_dir(), "labwc", "rc.xml")
PASTILLES_MAC = ["#8e8e93", "#007aff", "#0a84ff", "#34c759", "#ff9500", "#af52de", "#5856d6", "#ff3b30", "#ff2d55", "#30b0c7", "#ffcc00", "#64d2ff", "#a2845e", "#5ac8fa", "#ff9f0a"]
CLES_THEME = {"theme", "fen_arrondi", "fen_ombres", "fen_bordure", "fen_bordure_accent", "fen_boutons", "fen_projet", "police_mono", "contraste", "accent_modes", "icones_style", "curseur_style", "animations_douces", "sons_feutres", "imitation_apparence", "accent", "icones_tierces", "transparence", "animations", "taille_texte", "curseur_taille", "police", "verrou_fond", "theme_perso", "contraste", "densite"}

# ------------------------------------------------------------------------------------------------ rc.xml de labwc
def rc_lire():
    try:
        return ET.parse(RC)
    except Exception:
        return ET.ElementTree(ET.fromstring("<labwc_config/>"))

def rc_noeud(racine, chemin, attrs=None):
    """Trouve/crée racine/a/b ; attrs pour le dernier (ex : device category=touchpad)."""
    n = racine
    parts = chemin.split("/")
    for i, p in enumerate(parts):
        a = attrs if i == len(parts) - 1 else None
        trouve = None
        for e in n.findall(p):
            if not a or all(e.get(k) == v for k, v in a.items()):
                trouve = e; break
        if trouve is None:
            trouve = ET.SubElement(n, p, a or {})
        n = trouve
    return n

def rc_ecrire(modif):
    t = rc_lire(); modif(t.getroot())
    os.makedirs(os.path.dirname(RC), exist_ok=True)
    t.write(RC, encoding="unicode", xml_declaration=True)
    theme.reconfigurer_labwc()

def rc_valeur(chemin, attrs=None, defaut=None):
    t = rc_lire().getroot()
    n = t
    for i, p in enumerate(chemin.split("/")):
        a = attrs if i == len(chemin.split("/")) - 1 else None
        n2 = None
        for e in n.findall(p):
            if not a or all(e.get(k) == v for k, v in a.items()):
                n2 = e; break
        if n2 is None: return defaut
        n = n2
    return (n.text or "").strip() or defaut

# ================================================================================================ application
NOMS_DOIGTS = {"right-index-finger": "Index droit", "left-index-finger": "Index gauche", "right-thumb": "Pouce droit", "left-thumb": "Pouce gauche",
               "right-middle-finger": "Majeur droit", "left-middle-finger": "Majeur gauche"}

def geocoder(ville):
    if S.DEMO: return [dict(name="Paris", admin1="Île-de-France", country="France", latitude=48.85, longitude=2.35)]
    q = urllib.parse.urlencode(dict(name=ville, count=6, language="fr", format="json"))
    return json.load(urllib.request.urlopen("https://geocoding-api.open-meteo.com/v1/search?" + q, timeout=10)).get("results", [])

# ================================================================================================ composants de page
def prefixe(masque):
    import ipaddress
    masque = masque.strip().lstrip("/")
    if masque.isdigit(): return int(masque)
    return ipaddress.ip_network("0.0.0.0/" + masque).prefixlen


def ipaddress_masque(adr):
    import ipaddress
    try: return ipaddress.ip_interface(adr if "/" in adr else adr + "/24").network.netmask if adr else "255.255.255.0"
    except ValueError: return "255.255.255.0"


def regrouper(racine, cfg):
    """Studio, façon Réglages : les réglages qui se suivent dans une même colonne forment une seule carte à lignes séparées."""
    if not theme.palette(cfg).get("studio"): return
    def passe(b):
        w = b.get_first_child(); suite = []
        while w is not None:
            n = w.get_next_sibling()
            if w.has_css_class("reglage") and not w.has_css_class("groupe-studio"): suite.append(w)
            else:
                fermer(b, suite); suite = []
                if isinstance(w, Gtk.Box) and not w.has_css_class("groupe-studio"): passe(w)
            w = n
        fermer(b, suite)
    def fermer(b, suite):
        if len(suite) < 2 or not (isinstance(b, Gtk.Box) and b.get_orientation() == Gtk.Orientation.VERTICAL): return
        g = boite(True, 0, "groupe-studio"); b.insert_child_after(g, suite[-1])
        for w in suite: b.remove(w); g.append(w)
    passe(racine)

def groupe_titre(t):
    return label(t, "groupe-titre")

def reglage(icone, titre, sous=None, droite=None, clic=None, gicon=None):
    bx = boite(False, 16)
    if gicon is not None: bx.append(gicon_image(gicon, 26))
    elif icone: bx.append(ico(icone, 20, "c"))
    v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
    v.append(label(titre, "reglage-titre", wrap=True))
    if sous: v.append(label(sous, "reglage-sous", wrap=True))
    bx.append(v)
    if droite is not None:
        droite.set_valign(Gtk.Align.CENTER); bx.append(droite)
    if clic:
        bx.append(ico("chevron-right", 16, "d"))
        b = Gtk.Button(); b.add_css_class("reglage"); b.set_child(bx); b.connect("clicked", lambda *_: clic()); return b
    bx.add_css_class("reglage")
    return bx

def info(t):
    b = boite(False, 10, "info-bulle", margin_top=8); b.append(ico("info", 16, "c")); b.append(label(t, wrap=True, hexpand=True)); return b

def dim(w, largeur):
    w.set_size_request(largeur, -1); return w

def deroulant(options, courant, rappel, largeur=200, recherche=False):
    sl = Gtk.StringList.new([o[1] for o in options])
    d = Gtk.DropDown(model=sl)
    if recherche:
        d.set_enable_search(True)
        d.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
    idx = next((i for i, o in enumerate(options) if str(o[0]) == str(courant)), 0)
    d.set_selected(idx); d.set_size_request(largeur, -1)
    dernier = [str(courant)]
    def chg(dd, _p):
        i = dd.get_selected()
        if 0 <= i < len(options) and str(options[i][0]) != dernier[0]:
            dernier[0] = str(options[i][0]); rappel(options[i][0])
    d.connect("notify::selected", chg)
    return d

def avatar(taille, nom):
    face = os.path.expanduser("~/.face")
    ov = Gtk.Overlay(); ov.add_css_class("avatar"); ov.set_size_request(taille, taille)
    if os.path.exists(face):
        p = vignette(face, taille, taille)
        fr = Gtk.Frame(); fr.set_child(p); fr.set_overflow(Gtk.Overflow.HIDDEN)
        pr = Gtk.CssProvider(); pr.load_from_string("frame { border-radius: 50%%; border: none; min-width: %dpx; min-height: %dpx; }" % (taille, taille))
        fr.get_style_context().add_provider(pr, 900); ov.set_child(fr)
    else:
        l = label(nom[:1].upper(), xalign=0.5)
        pr = Gtk.CssProvider(); pr.load_from_string("label { font-size: %dpx; }" % int(taille * 0.42)); l.get_style_context().add_provider(pr, 900)
        ov.set_child(l)
    ov.set_halign(Gtk.Align.START); ov.set_valign(Gtk.Align.CENTER)
    return ov

def apercu_theme(cle, accent, cfg=None):
    c = dict(cfg or {}); c.update(theme=cle, accent=accent, transparence=True)
    if cle in ("auto", "studioauto", "glaceauto", "reliefauto"): c["theme"] = theme.theme_effectif(c)
    p = theme.palette(c); accent = p["accent"]
    da = Gtk.DrawingArea(); da.set_size_request(168, 94); da.add_css_class("apercu-theme")
    def dessin(area, cr, w, h):
        def rgb(hx): hx = theme.couleur_pleine(hx, p["panneau_plein"]); return tuple(int(hx.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
        cr.set_source_rgb(*rgb(p["fond"])); cr.rectangle(0, 0, w, h); cr.fill()
        im = p.get("imitation")
        if im == "onze":        # barre des tâches centrée, pas de barre en haut
            cr.set_source_rgb(*rgb(p["panneau_plein"])); cr.rectangle(0, h - 14, w, 14); cr.fill()
            for i in range(5):
                cr.set_source_rgb(*rgb(accent if i == 0 else p["attenue"])); cr.rectangle(w / 2 - 26 + i * 11, h - 10, 7, 7); cr.fill()
        elif im == "macos":     # barre des menus fine + Dock flottant
            cr.set_source_rgb(*rgb(p["panneau_plein"])); cr.rectangle(0, 0, w, 7); cr.fill()
            cr.rectangle(w / 2 - 36, h - 15, 72, 11); cr.fill()
            for i, col in enumerate(("#4dabf7", "#ff6b6b", "#ffd43b", "#69db7c", "#da77f2")):
                cr.set_source_rgb(*rgb(col)); cr.rectangle(w / 2 - 31 + i * 13, h - 13, 8, 7); cr.fill()
        else:
            cr.set_source_rgb(*rgb(p["panneau_plein"])); cr.rectangle(0, h - 16, w, 16); cr.fill()
            cr.rectangle(0, 0, w, 9); cr.fill()
        cr.set_source_rgb(*rgb(p["carte"])); cr.rectangle(w * 0.28, h * 0.22, w * 0.44, h * 0.52); cr.fill()
        cr.set_source_rgb(*rgb(accent)); cr.rectangle(w * 0.33, h * 0.30, w * 0.16, 6); cr.fill()
        if not im: cr.rectangle(w / 2 - 6, h - 12, 12, 8); cr.fill()
        cr.set_source_rgb(*rgb(p["attenue"]))
        for i in range(3): cr.rectangle(w * 0.33, h * 0.42 + i * 9, w * 0.32, 4); cr.fill()
    da.set_draw_func(dessin)
    return da

def demander(parent, titre, sous, valeur, rappel, secret=False):
    d = Gtk.Window(transient_for=parent, modal=True, title=titre, default_width=420); d.add_css_class("parametres")
    v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
    v.append(label(titre, "page-titre", wrap=True)); v.append(label(sous, "attenue"))
    e = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry(text=valeur)
    v.append(e)
    r = boite(False, 8, halign=Gtk.Align.END)
    def ok(*_): d.close(); rappel(e.get_text())
    e.connect("activate", ok)
    r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Valider", None, "pilule", rappel=ok)); v.append(r)
    d.set_child(v); d.present(); e.grab_focus()

def confirmer(parent, titre, sous, action, rappel):
    d = Gtk.Window(transient_for=parent, modal=True, title=titre, default_width=420); d.add_css_class("parametres")
    v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
    v.append(label(titre, "page-titre", wrap=True)); v.append(label(sous, "attenue", wrap=True))
    r = boite(False, 8, halign=Gtk.Align.END)
    r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton(action, None, "pilule", rappel=lambda: (d.close(), rappel(True)))); v.append(r)
    d.set_child(v); d.present()
