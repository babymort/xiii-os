# OS XIII — Fichiers : ce que partagent la fenêtre (fichiers.py), les vues (fichiers_vues.py) et les actions (fichiers_actions.py).
# Application développée par Matthieu Lamotte.
import os, sys, re, shutil, threading, time, datetime, subprocess, json
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio, GObject, Pango
from . import config, systeme as S, apps, medias, copie, etiquettes as ET, corbeille as CB, lecteurs as LEC
from .ui import *
from .appli import preparer

# pas de « standard::* » : le type exact oblige à lire le début de chaque fichier (très lent sur OneDrive / NAS)
ATTR = "standard::name,standard::display-name,standard::is-hidden,standard::is-backup,standard::type,standard::size,standard::icon,standard::symbolic-icon,standard::fast-content-type,standard::is-symlink,time::modified"
VUES = [("windows", "Windows", "list"), ("galerie", "Galerie", "layout-grid"), ("mac", "Mac", "columns-3"), ("arbre", "Arbre", "network")]

def taille_txt(info):
    return "" if info.get_file_type() == Gio.FileType.DIRECTORY else S.humain(info.get_size())

def date_txt(info):
    t = info.get_modification_date_time()
    if not t: return ""
    d = datetime.datetime.fromtimestamp(t.to_unix()); n = datetime.datetime.now()
    return d.strftime("Aujourd'hui %H:%M") if d.date() == n.date() else d.strftime("%d/%m/%Y %H:%M")

def type_txt(info):
    if info.get_file_type() == Gio.FileType.DIRECTORY: return "Dossier"
    ct = info.get_attribute_string("standard::fast-content-type") or info.get_content_type() or ""
    return _DESC.get(ct) or _DESC.setdefault(ct, Gio.content_type_get_description(ct) if ct else "")

_DESC = {}

def fichier_de(info): return info.get_attribute_object("standard::file")

def journal(t):
    """~/.cache/xiii/fichiers.log : erreurs et lenteurs de Fichiers XIII (diagnostic à distance)."""
    try:
        os.makedirs(os.path.expanduser("~/.cache/xiii"), exist_ok=True)
        with open(os.path.expanduser("~/.cache/xiii/fichiers.log"), "a") as f: f.write(time.strftime("%F %T ") + t.rstrip() + "\n")
    except OSError: pass

def icone_info(info, taille=18):
    g = info.get_icon()
    im = Gtk.Image.new_from_gicon(g) if g else Gtk.Image.new_from_icon_name("text-x-generic")
    im.set_pixel_size(taille); return im


def deroulant_simple(options, courant, rappel):
    d = Gtk.DropDown(model=Gtk.StringList.new([n for _, n in options]))
    d.set_selected(next((i for i, (k, _) in enumerate(options) if k == courant), 0))
    d.connect("notify::selected", lambda w, _p: rappel(options[w.get_selected()][0])); return d

def confirmer_f(parent, titre, sous, action, rappel):
    d = Gtk.Window(transient_for=parent, modal=True, title=titre, default_width=420)
    v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20)
    v.append(label(titre, "page-titre", wrap=True)); v.append(label(sous, "attenue", wrap=True))
    r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton(action, None, "pilule", rappel=lambda: (d.close(), rappel()))); v.append(r)
    d.set_child(v); d.present()

def pastille_couleur(e, taille=10):
    b = Gtk.Box(valign=Gtk.Align.CENTER); b.add_css_class("etiquette"); b.set_size_request(taille, taille); b.set_tooltip_text("Étiquette " + ET.NOMS.get(e, e))
    pr = Gtk.CssProvider(); pr.load_from_string("box { background: %s; }" % ET.HEX.get(e, "#888")); b.get_style_context().add_provider(pr, 900)
    return b
