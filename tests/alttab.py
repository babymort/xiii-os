# OS XIII — Alt + Tab : toutes les fenêtres doivent tenir à l'écran, même sur un T420 (1366 × 768).   python3 tests/alttab.py [capture.png]
# Application développée par Matthieu Lamotte.
import sys, types, subprocess; sys.path.insert(0, "/usr/lib/xiii")
import gi; gi.require_version("Gtk", "4.0")
try: gi.require_version("Gtk4LayerShell", "1.0")
except ValueError:                                                  # poste de développement sans layer-shell : la liste s'affiche dans une fenêtre
    from unittest.mock import MagicMock
    vrai = gi.require_version; gi.require_version = lambda n, v: None if n == "Gtk4LayerShell" else vrai(n, v); sys.modules["gi.repository.Gtk4LayerShell"] = MagicMock()
    import gi.repository; gi.repository.Gtk4LayerShell = MagicMock()
from gi.repository import Gtk, GLib
from xiii import vues, appli, config, theme
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + t, flush=True)
F = lambda i: types.SimpleNamespace(id=i, app_id="fr.xiii." + ["calculatrice", "notes", "taches", "fichiers", "blackmagic"][i % 5], titre="Fenêtre %d" % i, active=i == 0, reduite=i % 4 == 3, etats=set(), sorties=[])
app = Gtk.Application(application_id="fr.xiii.essaialttab")
def act(_a):
    cfg = appli.preparer(theme.css_shell(config.charger())); app.hold()
    def surface(*a, **k): w = Gtk.Window(application=app, decorated=False); w.add_css_class("parametres"); return w
    vues.surface = surface; vues.AltTab.ecran = lambda s: (1366, 768); etat = {"style": "vignettes"}
    sh = types.SimpleNamespace(cfg=dict(cfg, alttab_style="vignettes"), miniatures=None, fenetres=types.SimpleNamespace(ok=True, liste=lambda: [F(i) for i in range(N[0])], activer=lambda f: None))
    N = [5]; a = vues.AltTab(sh); a._focus = lambda *_: None; cas = [("vignettes", 5), ("vignettes", 14), ("vignettes", 24), ("applis", 14), ("liste", 30)]
    def suivant():
        if not cas: app.quit(); return False
        st, N[0] = cas.pop(0); sh.cfg["alttab_style"] = st; a.w = None; a.ouvrir()
        def juger():
            l, h = a.sc.get_width(), a.sc.get_height(); attendu = N[0] if st != "applis" else 5
            for _ in range(len(a.cartes) - 1 - a.i): a.deplacer(1)
            ok, r = a.cartes[-1].compute_bounds(a.sc)
            def fin():
                ok, r = a.cartes[-1].compute_bounds(a.sc)
                if st == "vignettes": dire(l <= 1366 * .86 and h <= 768 * (.28 if N[0] == 5 else .8), "  plus petit : %d %% de la largeur, %d %% de la hauteur, %d par ligne" % (l * 100 // 1366, h * 100 // 768, a.par_ligne))
                dire(len(a.cartes) == attendu and l <= 1366 and h <= 768 and ok and r.get_y() >= 0 and r.get_y() + r.get_height() <= h + 1, "Alt + Tab %s : %d fenêtres, %d × %d sur un écran 1366 × 768, la dernière est visible" % (st, N[0], l, h))
                if len(sys.argv) > 1 and N[0] == 14 and st == "vignettes": subprocess.run(["sh", "-c", "grim -s 0.6 '%s' 2>/dev/null || import -window root '%s'" % (sys.argv[1], sys.argv[1])])
                a.w.destroy(); GLib.timeout_add(200, suivant); return False
            GLib.timeout_add(300, fin); return False
        GLib.timeout_add(500, juger); return False
    suivant()
app.connect("activate", act); app.run(None)
