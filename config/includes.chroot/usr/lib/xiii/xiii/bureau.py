# OS XIII — icônes sur le bureau : contenu du dossier Bureau, double-clic pour ouvrir, glisser-déposer pour copier,
# clic droit sur le bureau pour les actions courantes.
# Application développée par Matthieu Lamotte.
import os, shutil, subprocess
import gi
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from gi.repository import Gtk4LayerShell as LS
from . import apps, config, systeme as S
from .ui import *

def dossier_bureau():
    p = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP) or os.path.expanduser("~/Bureau")
    if p == os.path.expanduser("~"): p = os.path.expanduser("~/Bureau")
    os.makedirs(p, exist_ok=True)
    return p

PILES_TYPE = [("dossiers", "Dossiers", "folder"), ("captures", "Captures d'écran", "camera"), ("images", "Images", "image"), ("videos", "Vidéos", "video"),
              ("audio", "Audio", "music"), ("pdf", "PDF", "file-text"), ("documents", "Documents", "file-text"), ("tableurs", "Tableurs", "sheet"),
              ("presentations", "Présentations", "presentation"), ("archives", "Archives", "archive"), ("autres", "Autres", "file")]
PILES_DATE = [("auj", "Aujourd'hui", "calendar"), ("hier", "Hier", "calendar"), ("semaine", "7 derniers jours", "calendar"), ("mois", "30 derniers jours", "calendar"),
              ("ancien", "Plus ancien", "calendar")]


def pile_de(p, mode):
    import time
    if mode == "date":
        a = (time.time() - os.path.getmtime(p)) / 86400; d = time.localtime(os.path.getmtime(p)); n = time.localtime()
        if d.tm_yday == n.tm_yday and d.tm_year == n.tm_year: return "auj"
        return "hier" if a < 2 else "semaine" if a < 7 else "mois" if a < 30 else "ancien"
    if os.path.isdir(p): return "dossiers"
    n = os.path.basename(p).lower(); e = os.path.splitext(n)[1]
    if n.startswith(("capture", "screenshot")): return "captures"
    for k, L in (("images", (".png", ".jpg", ".jpeg", ".webp", ".gif", ".heic", ".svg", ".bmp", ".tif", ".tiff", ".raw", ".cr2", ".nef", ".arw", ".dng")),
                 ("videos", (".mp4", ".mov", ".mkv", ".avi", ".webm", ".mxf", ".mts")), ("audio", (".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus", ".aif", ".aiff")),
                 ("pdf", (".pdf",)), ("documents", (".doc", ".docx", ".odt", ".txt", ".md", ".rtf", ".pages")), ("tableurs", (".xls", ".xlsx", ".ods", ".csv")),
                 ("presentations", (".ppt", ".pptx", ".odp", ".key")), ("archives", (".zip", ".7z", ".rar", ".tar", ".gz", ".xz", ".iso"))):
        if e in L: return k
    return "autres"


class Bureau:
    def __init__(self, shell):
        self.shell = shell; self.dossier = dossier_bureau()
        w = Gtk.Window(application=shell); self.w = w
        LS.init_for_window(w); LS.set_namespace(w, "xiii-bureau"); LS.set_layer(w, LS.Layer.BOTTOM)
        for e in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT): LS.set_anchor(w, e, True)
        LS.set_exclusive_zone(w, 0); LS.set_keyboard_mode(w, LS.KeyboardMode.ON_DEMAND); w.add_css_class("xiii-surface")
        self.grille = Gtk.FlowBox(orientation=Gtk.Orientation.VERTICAL, max_children_per_line=7, min_children_per_line=1,
                                  selection_mode=Gtk.SelectionMode.NONE, column_spacing=4, row_spacing=4, halign=Gtk.Align.START, valign=Gtk.Align.START,
                                  margin_top=16, margin_start=16)
        fond = Gtk.Box(hexpand=True, vexpand=True); ov = Gtk.Overlay(); ov.set_child(fond); ov.add_overlay(self.grille)
        ov.set_measure_overlay(self.grille, False)
        from .widgets import WidgetsBureau
        self.wb = WidgetsBureau(shell); ov.add_overlay(self.wb.widget); ov.set_measure_overlay(self.wb.widget, False)
        GLib.timeout_add_seconds(1800, lambda: (self.wb.maj(force=True), True)[1])      # météo, calendrier, compte à rebours
        w.set_child(ov)
        g = Gtk.GestureClick(button=3); g.connect("pressed", self.menu_bureau); fond.add_controller(g)
        g1 = Gtk.GestureClick(button=1); g1.connect("pressed", lambda *_: self.shell.fermer() if self.shell.ouvert else None); fond.add_controller(g1)
        dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY); dt.connect("drop", self.depot); ov.add_controller(dt)
        self.mon = Gio.File.new_for_path(self.dossier).monitor_directory(Gio.FileMonitorFlags.NONE, None)
        self.mon.connect("changed", lambda *_: GLib.timeout_add(300, lambda: (self.remplir(), False)[1]))
        self.remplir(); self.maj()

    def maj(self):
        self.w.set_visible(bool(self.shell.cfg.get("icones_bureau", True) or self.shell.cfg.get("widgets_bureau")) and self.shell.cfg.get("mode_bureau", "classique") == "classique")
        self.grille.set_visible(bool(self.shell.cfg.get("icones_bureau", True)))
        if hasattr(self, "wb"): self.wb.maj()

    def remplir(self):
        vider(self.grille)
        try:
            tri = self.shell.cfg.get("bureau_tri", "nom")              # nom | date | type (Paramètres › Personnalisation)
            def cle(n):
                p = os.path.join(self.dossier, n)
                k = -os.path.getmtime(p) if tri == "date" else os.path.splitext(n)[1].lower() if tri == "type" else ""
                return (not os.path.isdir(p), k, n.lower())
            noms = sorted((n for n in os.listdir(self.dossier) if not n.startswith(".")), key=cle)
        except OSError:
            noms = []
        mode = self.shell.cfg.get("bureau_piles", "")
        if not mode:
            for n in noms: self.grille.append(self.icone(os.path.join(self.dossier, n)))
            return
        # piles (comme macOS) : les fichiers rangés tout seuls par type ou par date ; clic sur une pile = l'ouvrir / la refermer
        groupes = {}
        for n in noms:
            p = os.path.join(self.dossier, n)
            k = pile_de(p, mode) if not n.endswith(".desktop") else None
            groupes.setdefault(k, []).append(p)
        for p in groupes.pop(None, []): self.grille.append(self.icone(p))
        ordre = [k for k, *_ in (PILES_TYPE if mode == "type" else PILES_DATE) if k in groupes]
        ouverte = getattr(self, "pile_ouverte", None)
        for k in ordre:
            L = groupes[k]
            if len(L) == 1 and mode == "type": self.grille.append(self.icone(L[0])); continue
            self.grille.append(self.icone_pile(k, L, mode, k == ouverte))
            if k == ouverte:
                for p in L: self.grille.append(self.icone(p))

    def icone_pile(self, k, L, mode, ouverte):
        nom, ic = next((n, i) for kk, n, i in (PILES_TYPE if mode == "type" else PILES_DATE) if kk == k)
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); b.add_css_class("icone-bureau"); b.add_css_class("pile-bureau"); b.set_size_request(92, 84)
        if ouverte: b.add_css_class("pile-ouverte")
        ov = Gtk.Overlay(); ov.set_halign(Gtk.Align.CENTER)
        fond = Gtk.Box(); fond.add_css_class("pile-dos"); fond.set_size_request(48, 48); ov.set_child(fond)
        im = gicon_image(apps.icone_fichier(L[0]), 40); im.set_halign(Gtk.Align.CENTER); im.set_valign(Gtk.Align.CENTER); ov.add_overlay(im)
        n_ = label(str(len(L)), "badge", xalign=.5); n_.set_halign(Gtk.Align.END); n_.set_valign(Gtk.Align.START); ov.add_overlay(n_)
        b.append(ov); l = label(nom, "app-nom", xalign=0.5, wrap=True, ellipsize=True, largeur=12); b.append(l)
        b.set_tooltip_text("%s — %d éléments · clic : %s" % (nom, len(L), "refermer" if ouverte else "ouvrir la pile"))
        g = Gtk.GestureClick(); g.connect("released", lambda *_: (setattr(self, "pile_ouverte", None if ouverte else k), self.remplir())); b.add_controller(g)
        return b

    def icone(self, p):
        tx = {"petite": (72, 32), "grande": (120, 64)}.get(self.shell.cfg.get("bureau_taille"), (92, 44))
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); b.add_css_class("icone-bureau"); b.set_size_request(tx[0], tx[0] - 8)
        nom = os.path.basename(p); gicon = None
        if p.endswith(".desktop"):
            try:
                a = Gio.DesktopAppInfo.new_from_filename(p); gicon = a.get_icon(); nom = a.get_display_name()
            except Exception:
                a = None
        b.append(gicon_image(gicon or apps.icone_fichier(p), tx[1]))
        l = label(nom, "app-nom", xalign=0.5, wrap=True, ellipsize=True, largeur=12); l.set_lines(2); b.append(l)
        b.set_tooltip_text(nom)
        g = Gtk.GestureClick(); g.connect("pressed", lambda gg, n, x, y: self.ouvrir(p) if n == 2 else None); b.add_controller(g)
        g3 = Gtk.GestureClick(button=3); g3.connect("pressed", lambda gg, *_: self.menu_icone(gg.get_widget(), p)); b.add_controller(g3)
        ds = Gtk.DragSource(actions=Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        ds.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(Gdk.FileList.new_from_list([Gio.File.new_for_path(p)])))
        b.add_controller(ds)
        return b

    def ouvrir(self, p):
        if p.endswith(".desktop"):
            try:
                a = Gio.DesktopAppInfo.new_from_filename(p)
                if a: apps.lancer(a); return
            except Exception:
                pass
        if p.lower().endswith((".exe", ".msi")):
            S.detacher(["xiii-windows", p]); return
        apps.ouvrir_fichier(p)

    def menu_icone(self, w, p):
        """Menu clic droit d'un fichier, comme sur Windows / Mac."""
        uri = Gio.File.new_for_path(p).get_uri()
        items = [("folder-open", "Ouvrir", lambda: self.ouvrir(p))]
        if os.path.isfile(p):
            items.append(("eye", "Aperçu rapide", lambda: S.detacher(["xiii-apercu", p])))
            try:
                ct = Gio.content_type_guess(p, None)[0]
                for a in Gio.AppInfo.get_recommended_for_type(ct)[:4]:
                    items.append(("app-window", "Ouvrir avec " + a.get_display_name(), lambda a=a: a.launch([Gio.File.new_for_path(p)], None)))
            except Exception:
                pass
        items += [None,
                  ("scissors", "Couper", lambda: self.presse_papiers(p, couper=True)),
                  ("copy", "Copier", lambda: self.presse_papiers(p)),
                  ("text-cursor-input", "Renommer", lambda: self.renommer(p)),
                  ("archive", "Compresser (.zip)", lambda: S.detacher(["sh", "-c", 'cd "$1" && zip -qr "./$2.zip" "./$2"', "-", os.path.dirname(p), os.path.basename(p)])),
                  ("send", "Envoyer à DOSSIER XIII", lambda: S.detacher(["xiii-suite", "--dossier", p])), None,
                  ("folder", "Afficher dans le dossier", lambda: S.detacher(["thunar", self.dossier])),
                  ("link", "Copier le chemin", lambda: Gdk.Display.get_default().get_clipboard().set_text(p)),
                  ("trash-2", "Mettre à la corbeille", lambda: Gio.File.new_for_path(p).trash(None)), None,
                  ("info", "Propriétés", lambda: S.detacher(["dbus-send", "--session", "--dest=org.xfce.FileManager", "--type=method_call", "/org/xfce/FileManager",
                                                            "org.xfce.FileManager.DisplayFileProperties", "string:" + uri, "string:", "string:"]))]
        popover_menu(w, grouper(items, [("app-window", "Ouvrir avec", ("Ouvrir avec ",)), ("ellipsis", "Plus", ("Compresser", "Envoyer", "Copier le chemin", "Afficher dans"))]))

    def presse_papiers(self, p, couper=False):
        """Copier / couper au format des gestionnaires de fichiers (collable dans Fichiers)."""
        uri = Gio.File.new_for_path(p).get_uri()
        gnome = ("cut" if couper else "copy") + "\n" + uri
        prov = Gdk.ContentProvider.new_union([
            Gdk.ContentProvider.new_for_bytes("x-special/gnome-copied-files", GLib.Bytes.new(gnome.encode())),
            Gdk.ContentProvider.new_for_bytes("text/uri-list", GLib.Bytes.new((uri + "\r\n").encode())),
            Gdk.ContentProvider.new_for_value(p)])
        Gdk.Display.get_default().get_clipboard().set_content(prov)

    def renommer(self, p):
        from .parametres import demander
        demander(None, "Renommer", "Nouveau nom", os.path.basename(p),
                 lambda n: os.rename(p, os.path.join(os.path.dirname(p), n)) if n and "/" not in n and not os.path.exists(os.path.join(os.path.dirname(p), n)) else None)

    def menu_bureau(self, g, n, x, y):
        if self.shell.ouvert or self.shell.voile.get_visible():      # un menu était ouvert : ce clic sert seulement à le fermer
            self.shell.fermer(); return
        def nouveau_dossier():
            i = 1; d = os.path.join(self.dossier, "Nouveau dossier")
            while os.path.exists(d): i += 1; d = os.path.join(self.dossier, "Nouveau dossier %d" % i)
            os.makedirs(d)
        ancre = Gtk.Box(); ancre.set_size_request(1, 1)
        self.grille.get_parent().add_overlay(ancre); ancre.set_halign(Gtk.Align.START); ancre.set_valign(Gtk.Align.START)
        ancre.set_margin_start(int(x)); ancre.set_margin_top(int(y))
        def nouveau_texte():
            i = 1; f = os.path.join(self.dossier, "Nouveau document.txt")
            while os.path.exists(f): i += 1; f = os.path.join(self.dossier, "Nouveau document %d.txt" % i)
            open(f, "w").close()
        mode = self.shell.cfg.get("bureau_piles", "")
        piles = lambda m: (setattr(self, "pile_ouverte", None), config.modifier(bureau_piles=m), self.shell.cfg.__setitem__("bureau_piles", m), self.remplir())
        pop = popover_menu(ancre, grouper([("folder", "Nouveau dossier", nouveau_dossier), ("file-text", "Nouveau document texte", nouveau_texte),
                                   ("refresh-cw", "Actualiser", self.remplir), None,
                                   ("layers", ("● " if mode == "type" else "") + "Piles par type", lambda: piles("" if mode == "type" else "type")),
                                   ("layers", ("● " if mode == "date" else "") + "Piles par date", lambda: piles("" if mode == "date" else "date")), None,
                                   ("layout-dashboard", "Vue des tâches", lambda: self.shell.basculer("vue")),
                                   ("layout-panel-left", "Disposer les fenêtres", lambda: self.shell.basculer("dispositions")), None,
                                   ("image", "Changer de fond d'écran", lambda: S.detacher("xiii-fonds")),
                                   ("monitor", "Paramètres d'affichage", lambda: self.shell.parametres("ecran")),
                                   ("palette", "Personnaliser", lambda: self.shell.parametres("perso")), None,
                                   ("folder-open", "Ouvrir le dossier Bureau", lambda: S.detacher(["thunar", self.dossier])),
                                   ("square-terminal", "Ouvrir dans le terminal", lambda: S.detacher(["foot", "--app-id=fr.xiii.terminal", "-D", self.dossier]))],
                                  [("layers", "Ranger en piles", ("Piles", "● Piles")), ("ellipsis", "Plus", ("Actualiser", "Ouvrir", "Vue des", "Disposer"))]))
        pop.connect("closed", lambda *_: GLib.idle_add(lambda: (ancre.get_parent() and ancre.get_parent().remove_overlay(ancre), False)[1]))

    def depot(self, cible, valeur, x, y):
        for f in valeur.get_files():
            src = f.get_path()
            if not src or os.path.dirname(src) == self.dossier: continue
            dest = os.path.join(self.dossier, os.path.basename(src))
            try:
                (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dest)
            except Exception:
                pass
        return True
