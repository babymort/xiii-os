# OS XIII — hôte d'outils : fait tourner un outil XIII (Tally, Multiview, Timecode…) DANS une autre application, comme une
# page de son interface, sans ouvrir de fenêtre à part. L'outil n'est pas modifié : on lance son main() en remplaçant, le
# temps de sa construction, la fenêtre d'application par une boîte et le démarrage de l'appli par un simple « activate ».
#   w = hote.embarquer("tally")            → Gtk.Widget prêt à poser dans une page (None si l'outil n'a pas pu se construire)
#   hote.page_web(url) / hote.page_fichier(chemin.html) → outil web dans la page (WebKit), reste actif d'un onglet à l'autre
# Les outils restent vivants quand on change d'onglet (minuteries, flux NDI, timecode…).
# Application développée par Matthieu Lamotte.
import importlib, sys, traceback
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

_SIGNAUX_FENETRE = ("close-request", "notify::is-active", "notify::fullscreened", "notify::maximized", "notify::default-width", "notify::default-height")


class FenetreHote(Gtk.Box):
    """Remplace Gtk.ApplicationWindow pendant la construction d'un outil embarqué : même interface, mais c'est une boîte."""
    derniere = None

    def __init__(self, application=None, title="", default_width=None, default_height=None, **kw):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        self._enfant = None; self._titre = title or ""; self._app = application; self._plein = False
        FenetreHote.derniere = self

    # fenêtre → boîte
    def set_child(self, w):
        if self._enfant is not None: self.remove(self._enfant)
        self._enfant = w
        if w is not None: w.set_vexpand(True); w.set_hexpand(True); self.append(w)
    def get_child(self): return self._enfant
    def set_title(self, t): self._titre = t or ""
    def get_title(self): return self._titre
    def get_application(self): return self._app
    def set_application(self, a): self._app = a
    def present(self): pass
    def show(self): pass
    def set_titlebar(self, *_): pass
    def set_default_size(self, *_): pass
    def get_default_size(self): return self.get_width(), self.get_height()
    def set_decorated(self, *_): pass
    def set_resizable(self, *_): pass
    def set_icon_name(self, *_): pass
    def set_show_menubar(self, *_): pass
    def set_hide_on_close(self, *_): pass
    def set_deletable(self, *_): pass
    def set_modal(self, *_): pass
    def set_transient_for(self, *_): pass
    def maximize(self): pass
    def unmaximize(self): pass
    def minimize(self): pass
    def close(self): pass
    def is_active(self): return True
    def get_surface(self): r = self.get_root(); return r.get_surface() if r and r is not self else None
    # plein écran : c'est la fenêtre qui accueille l'outil qui passe en plein écran
    def _hote(self):
        r = self.get_root()
        return r if isinstance(r, Gtk.Window) else None
    def fullscreen(self):
        r = self._hote(); self._plein = True
        if r: r.fullscreen()
    def unfullscreen(self):
        r = self._hote(); self._plein = False
        if r: r.unfullscreen()
    def is_fullscreen(self):
        r = self._hote()
        return bool(r and r.is_fullscreen())
    def connect(self, sig, *a, **kw):
        if sig in _SIGNAUX_FENETRE: return 0                    # signaux propres aux fenêtres : sans objet dans une page
        return super().connect(sig, *a, **kw)


def _vraies_fenetres():
    """Un outil embarqué ouvre ses dialogues « au-dessus de self.win », qui est ici une boîte : GTK les refusait (Lecteurs réseau, Enregistreur, Sauvegarde…).
    La boîte est remplacée au passage par la fenêtre qui l'accueille."""
    vrai = lambda x: x._hote() if isinstance(x, FenetreHote) else x
    def habiller(cls, nom):
        f = getattr(cls, nom, None)
        if f is None: return
        def appel(self, *a, **k): return f(self, *map(vrai, a), **{c: vrai(v) for c, v in k.items()})
        appel.__name__ = nom; setattr(cls, nom, appel)
    for cls, noms in ((Gtk.Window, ("__init__", "set_transient_for")), (Gtk.FileDialog, ("open", "open_multiple", "save", "select_folder", "select_multiple_folders")),
                      (Gtk.AlertDialog, ("choose", "show")), (Gtk.ColorDialog, ("choose_rgba",)), (Gtk.FontDialog, ("choose_font", "choose_family")),
                      (Gtk.FileLauncher, ("launch", "open_containing_folder")), (Gtk.UriLauncher, ("launch",)), (Gtk.PrintOperation, ("run",))):
        for n in noms: habiller(cls, n)
_vraies_fenetres()


class _Ligne:
    """Ligne de commande d'un outil qui s'ouvre par là (Retour plateau, Transferts, Lecteurs réseau) au lieu de « activate »."""
    def get_arguments(self): return list(sys.argv)
    def get_cwd(self): return None


def _activer_sans_enregistrer(app, *a, **kw):
    """Remplace Gtk.Application.run : déclenche « activate » sans prendre de nom sur le bus (l'appli à part peut tourner aussi)."""
    # do_startup propre à l'outil (moteur, actions…) ; celui de GTK est sauté : sur une appli non enregistrée il fait planter
    if type(app).do_startup is not Gtk.Application.do_startup:
        vieux = Gtk.Application.do_startup; Gtk.Application.do_startup = lambda *_: None
        try: type(app).do_startup(app)
        except Exception: traceback.print_exc()
        finally: Gtk.Application.do_startup = vieux
    C = vars(type(app))
    try: app.do_command_line(_Ligne()) if "do_command_line" in C and "do_activate" not in C else app.emit("activate")
    except Exception: traceback.print_exc()
    return 0


def embarquer(module, argv=None):
    """Construit l'outil xiii.<module> dans une boîte. Renvoie (widget, appli) ; widget None en cas d'échec."""
    from . import config, theme, ui
    vieux = (Gtk.ApplicationWindow, Gtk.Application.run, sys.argv); charger_css = Gtk.CssProvider.load_from_string; portee = "hote-" + module.rsplit("/", 1)[-1].replace("_", "-")
    Gtk.ApplicationWindow = FenetreHote; Gtk.Application.run = _activer_sans_enregistrer
    Gtk.CssProvider.load_from_string = lambda p, css: charger_css(p, theme.limiter(css, "." + portee))      # son thème (nuit en régie…) reste chez lui
    sys.argv = [module if "/" in module else "xiii-" + module] + list(argv or []); FenetreHote.derniere = None
    app = None
    try:
        r = __import__("runpy").run_path(module, run_name="__main__") and None if "/" in module else importlib.import_module("xiii." + module).main()
        app = r if isinstance(r, Gtk.Application) else None
    except SystemExit:
        pass
    except Exception:
        traceback.print_exc()
    finally:
        Gtk.ApplicationWindow, Gtk.Application.run, sys.argv = vieux; Gtk.CssProvider.load_from_string = charger_css; ui.couleurs(config.charger())
    w = FenetreHote.derniere
    if w is not None: w.add_css_class(portee)
    if w is not None: w._app = w._app or app
    return w, (w._app if w is not None else app)


def page_web(url, session=None):
    """Outil web (interface d'un appareil, Companion, serveur maison…) affiché dans la page."""
    gi.require_version("WebKit", "6.0")
    from gi.repository import WebKit
    v = WebKit.WebView(network_session=session) if session else WebKit.WebView()
    v.set_vexpand(True); v.set_hexpand(True); v.load_uri(url)
    return v


def page_fichier(chemin):
    import os
    return page_web("file://" + os.path.abspath(chemin))


# ------------------------------------------------------------------ logiciels tiers accrochés dans une page
ACCROCHES = None


def _fichier_accroches():
    import os
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-accroches")


def _ecrire_accroches(hote, client, lignes):
    """Remplace la ligne (hôte, logiciel) dans le fichier partagé, puis prévient labwc-XIII (SIGUSR2)."""
    import os, subprocess
    f = _fichier_accroches()
    try: L = [l for l in open(f).read().splitlines() if l and l.split("\t")[:2] != [hote, client]]
    except OSError: L = []
    L += lignes
    open(f + ".tmp", "w").write("\n".join(L) + ("\n" if L else "")); os.replace(f + ".tmp", f)
    subprocess.run(["pkill", "-USR2", "-x", "labwc"], capture_output=True)


class Accroche(Gtk.Box):
    """Emplacement d'une page où s'affiche la fenêtre d'un logiciel tiers (Resolve, ATEM Software Control, OBS…).
    Le logiciel garde sa propre fenêtre (Wayland ne permet pas de l'insérer), mais labwc-XIII la pose exactement sur cet
    emplacement, sans cadre, la fait suivre la fenêtre hôte et la cache quand on change d'onglet : à l'usage, il est dans l'appli."""

    def __init__(self, cmd, app_id, nom="Logiciel"):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        from .ui import label, ico
        self.cmd, self.client, self.nom, self._dernier = cmd, app_id, nom, None
        self.add_css_class("accroche")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER, vexpand=True)
        v.append(ico("loader", 32, "d")); v.append(label("Ouverture de %s…" % nom, "attenue")); self.append(v)
        self.proc = None
        self.connect("map", lambda *_: self.demarrer()); self.connect("unmap", lambda *_: self.maj(False))
        self._src = GLib.timeout_add(300, self.tic)

    def hote_id(self):
        r = self.get_root(); a = r.get_application() if isinstance(r, Gtk.Window) else None
        return a.get_application_id() if a else None

    def demarrer(self):
        import subprocess
        if self.proc is None or self.proc.poll() is not None:
            try: self.proc = subprocess.Popen(self.cmd if isinstance(self.cmd, list) else ["sh", "-c", self.cmd], start_new_session=True)
            except OSError: self.proc = None
        self.maj(True)

    def maj(self, visible):
        h = self.hote_id(); r = self.get_root()
        if not h or not isinstance(r, Gtk.Widget): return
        ok, p = self.compute_point(r, __import__("gi").repository.Graphene.Point().init(0, 0))
        if not ok: return
        ligne = "\t".join(str(x) for x in (h, self.client, int(p.x), int(p.y), max(1, self.get_width()), max(1, self.get_height()), 1 if visible and self.get_mapped() else 0))
        if ligne != self._dernier: self._dernier = ligne; _ecrire_accroches(h, self.client, [ligne])

    def tic(self):
        if self.get_root() is None: return True
        if self.get_mapped(): self.maj(True)
        return True

    def liberer(self):
        h = self.hote_id()
        if h: _ecrire_accroches(h, self.client, [])
        if self._src: GLib.source_remove(self._src); self._src = None
