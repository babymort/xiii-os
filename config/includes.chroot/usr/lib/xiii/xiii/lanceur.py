# OS XIII — Lanceur (Alt + Espace) : une barre de recherche au centre de l'écran, la plus légère possible.
# Applications, paramètres, projets, fichiers (index plocate, en arrière-plan) et petits calculs ; flèches pour choisir,
# Entrée pour ouvrir, Échap pour fermer. La surface est créée une fois puis gardée : l'ouverture est instantanée.
# Application développée par Matthieu Lamotte.
import os, threading, subprocess
from gi.repository import Gtk, Gdk, GLib
from gi.repository import Gtk4LayerShell as LS
from . import apps, systeme as S
from .ui import boite, label, ico, gicon_image, sans_accents

MAX = 9


class Lanceur:
    def __init__(self, shell):
        self.shell = shell; self.w = None; self.gen = 0; self.items = []; self._src = 0; self._index_apps = None

    # ------------------------------------------------------------ surface
    def _construire(self):
        w = Gtk.Window(application=self.shell); self.w = w
        LS.init_for_window(w); LS.set_namespace(w, "xiii-lanceur"); LS.set_layer(w, LS.Layer.OVERLAY)
        LS.set_anchor(w, LS.Edge.TOP, True); LS.set_margin(w, LS.Edge.TOP, 180)
        LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE); w.add_css_class("xiii-surface")
        v = boite(True, 6, "panneau", "lanceur"); v.set_size_request(640, -1); w.set_child(v)
        self.e = Gtk.Entry(placeholder_text="Rechercher une appli, un fichier, un paramètre…", hexpand=True); self.e.add_css_class("recherche"); self.e.add_css_class("lanceur-champ")
        self.e.connect("changed", self._change); self.e.connect("activate", lambda *_: self._ouvrir(self.liste.get_selected_row()))
        v.append(self.e)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE); self.liste.add_css_class("lanceur-liste")
        self.liste.connect("row-activated", lambda _l, r: self._ouvrir(r)); v.append(self.liste)
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); k.connect("key-pressed", self._touche); w.add_controller(k)
        w.connect("notify::is-active", lambda win, _p: GLib.timeout_add(150, lambda: (self.fermer() if self.w.get_visible() and not self.w.is_active() else None, False)[1]) if not win.is_active() else None)

    def basculer(self):
        if self.w and self.w.get_visible(): self.fermer()
        else: self.ouvrir()

    def ouvrir(self):
        if not self.w: self._construire()
        self.e.set_text(""); self._afficher([]); self.w.present(); self.e.grab_focus()

    def fermer(self):
        if self.w: self.w.set_visible(False)

    # ------------------------------------------------------------ recherche
    def _apps(self):
        if self._index_apps is None or getattr(self.shell, "_gen_apps_lanceur", 0) != getattr(self, "_gen", 0):
            self._index_apps = [(sans_accents(a.get_display_name()), sans_accents((a.get_description() or "") + " " + " ".join(a.get_keywords() or [])), a) for a in apps.toutes()]
        return self._index_apps

    def _change(self, *_):
        self.gen += 1; g = self.gen; brut = self.e.get_text().strip(); q = sans_accents(brut)
        if not q: self._afficher([]); return
        R = []
        expr = brut.lstrip("=").replace(",", ".").replace("x", "*").replace("÷", "/")
        if expr and all(c in "0123456789.+-*/() %" for c in expr) and any(c in expr for c in "+-*/%") and any(c.isdigit() for c in expr):
            try:
                r = ("%.10g" % eval(expr, {"__builtins__": {}}, {})).replace(".", ",")
                R.append(("calculator", None, "= " + r, "Calcul · Entrée pour copier", lambda r=r: Gdk.Display.get_default().get_clipboard().set_text(r)))
            except Exception: pass
        A = [(not n.startswith(q), n, a) for n, d, a in self._apps() if q in n or (len(q) > 2 and q in d)]
        for _p, _n, a in sorted(A, key=lambda x: (x[0], x[1]))[:6]:
            R.append((None, a.get_icon(), a.get_display_name(), "Application", lambda a=a: apps.lancer(a)))
        try:
            from .pages_index import INDEX
            for cle, t, ic, chemin, mots in INDEX:
                if q in sans_accents(t + " " + mots):
                    R.append((ic, None, t, chemin if chemin.startswith("Paramètres") else "Paramètres · " + chemin, lambda c=cle: S.detacher(["xiii-parametres", "--page", c])))
                    if sum(1 for x in R if x[3].startswith("Paramètres")) >= 3: break
        except Exception: pass
        self._afficher(R)
        # fichiers : index plocate dans un fil, seulement si on s'arrête de taper (pas de blocage à chaque touche)
        if len(q) >= 3 and not S.DEMO:
            if self._src: GLib.source_remove(self._src)
            self._src = GLib.timeout_add(160, self._fichiers, g, brut, R)

    def _fichiers(self, g, brut, R):
        self._src = 0
        def fil():
            maison = os.path.expanduser("~")
            try: out = subprocess.run(["plocate", "-i", "-l", "60", "--", brut], capture_output=True, text=True, timeout=2).stdout.splitlines()
            except Exception: out = []
            F = [l for l in out if l.startswith(maison + "/") and "/." not in l[len(maison):]][:5]
            GLib.idle_add(lambda: (self._ajouter_fichiers(g, F, R), False)[1])
        threading.Thread(target=fil, daemon=True).start()
        return False

    def _ajouter_fichiers(self, g, F, R):
        if g != self.gen or not F: return
        maison = os.path.expanduser("~")
        self._afficher(R[:MAX - len(F)] + [(None, apps.icone_fichier(f), os.path.basename(f), os.path.dirname(f).replace(maison, "~"), lambda f=f: apps.ouvrir_fichier(f)) for f in F], garder=True)

    # ------------------------------------------------------------ affichage
    def _afficher(self, R, garder=False):
        sel = self.liste.get_selected_row(); i = sel.get_index() if (garder and sel) else 0
        while (c := self.liste.get_first_child()): self.liste.remove(c)
        self.items = R[:MAX]
        for ic, gic, titre, sous, _f in self.items:
            r = boite(False, 12, margin_top=4, margin_bottom=4, margin_start=8, margin_end=8)
            r.append(gicon_image(gic, 28) if gic is not None else ico(ic or "file", 22, "c"))
            v = boite(True, 0); v.append(label(titre, "gras", ellipsize=True)); v.append(label(sous, "petit", "attenue", ellipsize=True)); r.append(v)
            self.liste.append(r)
        self.liste.set_visible(bool(self.items))
        row = self.liste.get_row_at_index(min(i, len(self.items) - 1)) if self.items else None
        if row: self.liste.select_row(row)

    def _ouvrir(self, row):
        if not row or row.get_index() >= len(self.items): return
        f = self.items[row.get_index()][4]; self.fermer(); f()

    def _touche(self, c, kv, code, st):
        if kv == Gdk.KEY_Escape: self.fermer(); return True
        if kv in (Gdk.KEY_Down, Gdk.KEY_Up, Gdk.KEY_Tab):
            sel = self.liste.get_selected_row(); i = sel.get_index() if sel else -1
            i = (i + (-1 if kv == Gdk.KEY_Up else 1)) % max(1, len(self.items))
            r = self.liste.get_row_at_index(i)
            if r: self.liste.select_row(r)
            return True
        return False
