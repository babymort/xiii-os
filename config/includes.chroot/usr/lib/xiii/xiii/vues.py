# OS XIII — vue des tâches (Super+Tab), dispositions d'ancrage (Super+Z), coins actifs,
# historique du presse-papiers (Super+V), sélecteur d'émojis (Super+.).
# Application développée par Matthieu Lamotte.
import os, subprocess, unicodedata, shutil
import gi
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from gi.repository import Gtk4LayerShell as LS
from . import apps, config, systeme as S
from .ui import *

def surface(app, ns, couche=LS.Layer.OVERLAY, ancres="tblr", clavier=LS.KeyboardMode.EXCLUSIVE, exclusif=-1):
    w = Gtk.Window(application=app); LS.init_for_window(w); LS.set_namespace(w, ns); LS.set_layer(w, couche)
    for c, e in (("t", LS.Edge.TOP), ("b", LS.Edge.BOTTOM), ("l", LS.Edge.LEFT), ("r", LS.Edge.RIGHT)): LS.set_anchor(w, e, c in ancres)
    if exclusif is not None: LS.set_exclusive_zone(w, exclusif)
    LS.set_keyboard_mode(w, clavier); w.add_css_class("xiii-surface")
    return w

def touches(w, rappel_esc):
    k = Gtk.EventControllerKey()
    k.connect("key-pressed", lambda c, kv, code, st: (rappel_esc(), True)[1] if kv == Gdk.KEY_Escape else False)
    w.add_controller(k)

# ================================================================================ VUE DES TÂCHES
class VueTaches:
    def __init__(self, shell):
        self.shell = shell
        self.w = surface(shell, "xiii-vue"); touches(self.w, self.fermer)
        fond = Gtk.Box(); fond.add_css_class("voile-vue")
        g = Gtk.GestureClick(); g.connect("released", lambda *_: self.fermer()); fond.add_controller(g)
        ov = Gtk.Overlay(); ov.set_child(fond); self.w.set_child(ov)
        self.corps = boite(True, 18, "vue-corps", halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        ov.add_overlay(self.corps)

    def nb_bureaux(self):
        try:
            import re
            t = open(os.path.expanduser("~/.config/labwc/rc.xml")).read()
            return max(1, min(6, int(re.search(r'<desktops number="(\d+)"', t).group(1))))
        except Exception:
            return 1

    def envoyer(self, f, n):
        """Glisser une fenêtre sur un bureau : on l'active puis on déclenche le raccourci labwc SendToDesktop."""
        self.fermer(); self.shell.fenetres.activer(f)
        from . import raccourcis
        GLib.timeout_add(250, lambda: (raccourcis.declencher("SendToDesktop", {"to": str(n)}, "W-A-S-%d" % n), False)[1])

    def aller(self, n):
        self.fermer()
        from . import raccourcis
        GLib.timeout_add(150, lambda: (raccourcis.declencher("GoToDesktop", {"to": str(n)}, "W-A-%d" % n), False)[1])

    def ouvrir(self):
        vider(self.corps); self.shell.vue_ouverte = True
        t = label("Fenêtres ouvertes", "panneau-titre", xalign=0.5); self.corps.append(t)
        fen = self.shell.fenetres.liste() if self.shell.fenetres and self.shell.fenetres.ok else []
        g = Gtk.FlowBox(max_children_per_line=4, min_children_per_line=min(4, max(1, len(fen))), selection_mode=Gtk.SelectionMode.NONE,
                        column_spacing=18, row_spacing=18, homogeneous=True, halign=Gtk.Align.CENTER)
        if not fen:
            self.corps.append(label("Aucune fenêtre ouverte", "attenue", xalign=0.5))
        for f in fen:
            a = apps.pour_fenetre(f.app_id)
            c = boite(True, 10, "panneau"); c.set_size_request(260, 170)
            if f.active: c.add_css_class("vue-active")
            h = boite(False, 8)
            h.append(gicon_image(a.get_icon(), 20) if a else ico("app-window", 20))
            h.append(label(a.get_display_name() if a else (f.app_id or "Application"), "gras", hexpand=True, ellipsize=True))
            h.append(bouton(None, "x", "plat", taille=14, tip="Fermer", rappel=lambda f=f: (self.shell.fenetres.fermer(f), GLib.timeout_add(250, lambda: (self.ouvrir(), False)[1]))))
            c.append(h)
            mid = boite(True, 6, valign=Gtk.Align.CENTER, vexpand=True)
            mp = self.shell.miniatures.chemin(f) if getattr(self.shell, "miniatures", None) else None
            if mp:
                pic = Gtk.Picture.new_for_filename(mp); pic.set_content_fit(Gtk.ContentFit.COVER); pic.set_size_request(240, 120); pic.add_css_class("miniature"); mid.append(pic)
            else:
                mid.append(gicon_image(a.get_icon(), 56) if a else ico("app-window", 56, "c"))
            mid.append(label(f.titre or "", "attenue", "petit", xalign=0.5, ellipsize=True, largeur=30))
            if f.reduite: mid.append(label("réduite", "accent", "petit", xalign=0.5))
            c.append(mid)
            gc = Gtk.GestureClick(); gc.connect("released", lambda *_a, f=f: (self.fermer(), self.shell.fenetres.activer(f))); c.add_controller(gc)
            ds = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
            ds.connect("prepare", lambda *_a, f=f: Gdk.ContentProvider.new_for_value(str(f.id)))
            c.add_controller(ds)
            g.append(c)
        self.corps.append(g)
        from . import bureaux as BX
        n, noms = BX.lire(); cour = getattr(self.shell, "bureau_courant", 1)
        rang = boite(False, 12, halign=Gtk.Align.CENTER)
        for i in range(1, n + 1):
            p = boite(True, 4, "panneau", "bureau-puce"); p.set_size_request(160, 84)
            if i == cour: p.add_css_class("vue-active")
            fb = (self.shell.cfg.get("fonds_bureaux") or {}).get(str(i))
            if fb and os.path.exists(fb): p.append(vignette(fb, 120, 40))
            else: p.append(ico("layout-dashboard", 20, "c"))
            p.append(label(noms[i - 1], "gras", "petit", xalign=0.5, ellipsize=True, largeur=18))
            p.set_tooltip_text("Clic : aller sur ce bureau · clic droit : renommer, fond d'écran · glisser une fenêtre ici pour l'y déplacer")
            dt = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)
            def depose(cible, val, x, y, i=i):
                f = next((w for w in fen if str(w.id) == val), None)
                if f: self.envoyer(f, i)
                return bool(f)
            dt.connect("drop", depose)
            dt.connect("enter", lambda *_a, p=p: (p.add_css_class("survol-depot"), Gdk.DragAction.MOVE)[1])
            dt.connect("leave", lambda *_a, p=p: p.remove_css_class("survol-depot"))
            p.add_controller(dt)
            gp = Gtk.GestureClick(); gp.connect("released", lambda *_a, i=i: self.aller(i)); p.add_controller(gp)
            clic_droit_w(p, lambda w, i=i, n=n: self.menu_bureau(w, i, n))
            rang.append(p)
        if n < BX.MAXI:
            plus = Gtk.Button(); plus.add_css_class("panneau"); plus.add_css_class("bureau-puce"); plus.set_size_request(84, 84)
            plus.set_child(ico("plus", 24, "c")); plus.set_tooltip_text("Nouveau bureau (Ctrl + Super + D)")
            plus.connect("clicked", lambda *_: (BX.ajouter(), GLib.timeout_add(400, lambda: (self.ouvrir(), False)[1])))
            rang.append(plus)
        self.corps.append(rang)
        aide = label("Clic : aller à la fenêtre · glisser sur un bureau : l'y déplacer · clic droit sur un bureau : renommer, fond · ✕ : fermer · Échap : quitter", "attenue", "petit", xalign=0.5)
        self.corps.append(aide)
        self.w.present()

    def fermer(self):
        self.w.set_visible(False); self.shell.vue_ouverte = False

    def menu_bureau(self, w, i, n):
        from . import bureaux as BX
        def renommer():
            pop = Gtk.Popover(); pop.set_parent(w); e = Gtk.Entry(text=BX.lire()[1][i - 1], width_chars=18)
            e.connect("activate", lambda *_: (BX.renommer(i, e.get_text()), pop.popdown(), GLib.timeout_add(300, lambda: (self.ouvrir(), False)[1])))
            pop.set_child(e); pop.connect("closed", lambda p_: GLib.idle_add(lambda: (p_.unparent(), False)[1])); pop.popup(); e.grab_focus()
        def fond():
            self.fermer()                          # le sélecteur de fichiers s'ouvrirait sous la Vue des tâches
            d = Gtk.FileDialog(title="Fond d'écran du bureau %d" % i)
            f = Gtk.FileFilter(); f.set_name("Images"); f.add_mime_type("image/*"); fl = Gio.ListStore.new(Gtk.FileFilter); fl.append(f); d.set_filters(fl)
            try: d.set_initial_folder(Gio.File.new_for_path("/usr/share/xiii/wallpapers"))
            except Exception: pass
            def fini(dd, res):
                try: g = dd.open_finish(res)
                except Exception: return
                F = dict(self.shell.cfg.get("fonds_bureaux") or {}); F[str(i)] = g.get_path()
                self.shell.cfg = config.modifier(_histo=False, fonds_bureaux=F); self.shell.services()
                S.detacher(["notify-send", "-a", "OS XIII", "-i", "image", "-t", "2500", "Fond du bureau %d" % i, os.path.basename(g.get_path())])
            d.open(None, None, fini)
        def sans_fond():
            F = dict(self.shell.cfg.get("fonds_bureaux") or {}); F.pop(str(i), None)
            self.shell.cfg = config.modifier(_histo=False, fonds_bureaux=F); self.shell.services(); self.ouvrir()
        items = [("pencil", "Renommer", renommer), ("image", "Fond d'écran de ce bureau…", fond)]
        if str(i) in (self.shell.cfg.get("fonds_bureaux") or {}): items.append(("image-off" if os.path.exists("/usr/share/xiii/lucide/image-off.svg") else "image", "Même fond que les autres bureaux", sans_fond))
        if i == n and n > 1: items += [None, ("trash-2", "Retirer ce bureau (ses fenêtres passent sur le précédent)", lambda: (BX.retirer(), self.shell.bureau_change(BX.courant()), GLib.timeout_add(400, lambda: (self.ouvrir(), False)[1])))]
        popover_menu(w, items)

# ================================================================================ DISPOSITIONS (snap layouts)
# régions définies dans rc.xml (labwc) et déclenchées par Super+Alt+F1…F12
REGIONS = [("gauche", (0, 0, 50, 100)), ("droite", (50, 0, 50, 100)), ("haut-gauche", (0, 0, 50, 50)), ("haut-droite", (50, 0, 50, 50)),
           ("bas-gauche", (0, 50, 50, 50)), ("bas-droite", (50, 50, 50, 50)), ("tiers-gauche", (0, 0, 33, 100)), ("tiers-centre", (33, 0, 34, 100)),
           ("tiers-droite", (67, 0, 33, 100)), ("deux-tiers-gauche", (0, 0, 67, 100)), ("deux-tiers-droite", (33, 0, 67, 100)), ("centre", (15, 10, 70, 80))]
DISPOSITIONS = [("Moitiés", ["gauche", "droite"]), ("Quarts", ["haut-gauche", "haut-droite", "bas-gauche", "bas-droite"]),
                ("Tiers", ["tiers-gauche", "tiers-centre", "tiers-droite"]), ("Deux tiers + un tiers", ["deux-tiers-gauche", "tiers-droite"]),
                ("Un tiers + deux tiers", ["tiers-gauche", "deux-tiers-droite"]), ("Centré", ["centre"])]

class AideRaccourcis:
    """Super + F1 : les raccourcis à connaître, avec les touches réglées sur ce PC."""
    def __init__(self, shell):
        from . import raccourcis as R
        self.shell = shell; self.w = surface(shell, "xiii-aide", ancres="", exclusif=0); touches(self.w, self.fermer)
        p = boite(True, 14, "panneau"); p.set_size_request(620, -1); self.w.set_child(p)
        h = boite(False, 8); h.append(label("Raccourcis à connaître", "w-grand", hexpand=True)); h.append(bouton(None, "x", "plat", tip="Fermer", rappel=self.fermer)); p.append(h)
        g = Gtk.Grid(column_spacing=36, row_spacing=12, column_homogeneous=True); p.append(g)
        for i, (t, k) in enumerate(R.essentiels()):
            r = boite(False, 10); r.append(label(t, hexpand=True, wrap=True)); r.append(label(k, "gras")); g.attach(r, i % 2, i // 2, 1, 1)
        b = bouton("Tous les raccourcis", "keyboard", "fantome", rappel=lambda: (self.fermer(), S.detacher(["xiii-parametres", "--page", "raccourcis"]))); b.set_halign(Gtk.Align.END); p.append(b)
        self.w.present()
    def fermer(self): self.shell.aide_raccourcis = None; self.w.destroy()

class Dispositions:
    def __init__(self, shell):
        self.shell = shell
        # clavier « à la demande » : un clic dans une autre fenêtre lui retire le focus, et elle se ferme
        self.w = surface(shell, "xiii-dispositions", ancres="t", clavier=LS.KeyboardMode.ON_DEMAND, exclusif=None); LS.set_margin(self.w, LS.Edge.TOP, 48)
        touches(self.w, self.fermer); self._src = 0; self._dedans = False
        self.w.connect("notify::is-active", lambda w, _p: self.fermer() if not w.is_active() and getattr(self, "_actif_vu", False) and w.get_visible() else setattr(self, "_actif_vu", w.is_active() or getattr(self, "_actif_vu", False)))
        # souris hors de la fenêtre pendant 2 s : elle se ferme (comme le menu de dispositions de Windows 11)
        m = Gtk.EventControllerMotion(); m.connect("enter", lambda *_: self._entree()); m.connect("leave", lambda *_: self._sortie()); self.w.add_controller(m)
        p = boite(True, 12, "panneau"); self.w.set_child(p)
        p.append(label("Disposer la fenêtre active", "panneau-titre"))
        g = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=3, selection_mode=Gtk.SelectionMode.NONE, column_spacing=14, row_spacing=14)
        for nom, zones in DISPOSITIONS:
            v = boite(True, 6)
            cadre = Gtk.Fixed(); cadre.set_size_request(150, 90); cadre.add_css_class("dispo-cadre")
            for z in zones:
                x, y, w, h = dict(REGIONS)[z]
                b = Gtk.Button(); b.add_css_class("dispo-zone"); b.set_size_request(int(150 * w / 100) - 4, int(90 * h / 100) - 4)
                b.set_tooltip_text(z.replace("-", " ").capitalize())
                b.connect("clicked", lambda _b, z=z: self.appliquer(z))
                cadre.put(b, int(150 * x / 100) + 2, int(90 * y / 100) + 2)
            v.append(cadre); v.append(label(nom, "petit", xalign=0.5)); g.append(v)
        p.append(g)
        p.append(label("Astuce : Super + ← / → ancre à gauche / à droite, Super + ↑ agrandit.", "attenue", "petit"))

    def ouvrir(self):
        self._actif_vu = False; self._dedans = False; self.w.present(); self._sortie()
    def fermer(self):
        self._annuler(); self.w.set_visible(False)
    def _annuler(self):
        if self._src: GLib.source_remove(self._src); self._src = 0
    def _entree(self):
        self._dedans = True; self._annuler()
    def _sortie(self):
        self._dedans = False; self._annuler()
        self._src = GLib.timeout_add(2000, lambda: (setattr(self, "_src", 0), self.fermer() if not self._dedans else None, False)[2])

    def appliquer(self, z):
        self.fermer()
        i = [r[0] for r in REGIONS].index(z) + 1
        GLib.timeout_add(180, lambda: (S.detacher(["wtype", "-M", "logo", "-M", "alt", "-k", "F%d" % i, "-m", "alt", "-m", "logo"]), False)[1])

def regions_rcxml():
    """Fragment rc.xml : régions + raccourcis Super+Alt+F1…F12."""
    r = "\n".join('    <region name="%s" x="%d%%" y="%d%%" width="%d%%" height="%d%%" />' % (n, x, y, w, h) for n, (x, y, w, h) in REGIONS)
    k = "\n".join('    <keybind key="W-A-F%d"><action name="SnapToRegion" region="%s" /></keybind>' % (i + 1, n) for i, (n, _) in enumerate(REGIONS))
    return r, k

# ================================================================================ COINS ACTIFS
ACTIONS_COINS = [("rien", "Rien"), ("bureau", "Afficher le bureau"), ("vue", "Vue des tâches"), ("demarrer", "Menu Démarrer"), ("centre", "Centre de contrôle"),
                 ("volet", "Notifications"), ("widgets", "Widgets"), ("verrouiller", "Verrouiller l'écran")]

class Coins:
    def __init__(self, shell):
        self.shell = shell; self.w = {}
        for c, anc in (("hg", "tl"), ("hd", "tr"), ("bg", "bl"), ("bd", "br")):
            w = surface(shell, "xiii-coin-" + c, ancres=anc, clavier=LS.KeyboardMode.NONE, exclusif=-1)
            b = Gtk.Box(); b.set_size_request(2, 2); w.set_child(b); w.set_default_size(2, 2)
            m = Gtk.EventControllerMotion(); m.connect("enter", lambda *_a, c=c: self.declencher(c)); w.add_controller(m)
            self.w[c] = w
        self.maj()

    def maj(self):
        for c, w in self.w.items():
            w.set_visible(self.shell.cfg.get("coins", {}).get(c, "rien") != "rien")

    def declencher(self, c):
        a = self.shell.cfg.get("coins", {}).get(c, "rien"); sh = self.shell
        if a == "bureau": sh.afficher_bureau()
        elif a == "vue": sh.basculer("vue")
        elif a == "verrouiller": S.detacher("xiii-verrou")
        elif a != "rien": sh.basculer(a)

# ================================================================================ PRESSE-PAPIERS
class PressePapiers:
    largeur = 420
    def __init__(self, shell):
        self.shell = shell
        self.widget = boite(True, 10, "panneau"); self.widget.set_size_request(self.largeur, 520)
        h = boite(False, 10); h.append(ico("clipboard-list", 22, "c")); h.append(label("Presse-papiers", "panneau-titre", hexpand=True))
        h.append(bouton(None, "smartphone", "fantome", tip="Partager avec le téléphone (QR code)", rappel=lambda: (self.shell.fermer(), S.detacher("xiii-presse-telephone"))))
        h.append(bouton("Tout effacer", None, "fantome", rappel=lambda: (S.sh(["cliphist", "wipe"]), self.rafraichir())))
        self.widget.append(h)
        self.liste = boite(True, 4); sc = defilant(self.liste); sc.set_vexpand(True); self.widget.append(sc)
        self.widget.append(label("Super + V · clic : copier · le texte est prêt à coller (Ctrl + V)", "attenue", "petit"))

    def rafraichir(self):
        vider(self.liste)
        import hashlib
        DOS = os.path.join(GLib.get_user_data_dir(), "xiii", "presse"); os.makedirs(DOS, exist_ok=True)
        cache = os.path.join(GLib.get_user_cache_dir(), "xiii", "presse"); os.makedirs(cache, exist_ok=True)
        def copier_texte(t): Gdk.Display.get_default().get_clipboard().set_text(t)
        def copier_image(f): subprocess.Popen(["sh", "-c", "wl-copy --type image/png < " + _q(f)])
        def epingler(el):
            L = [x for x in self.shell.cfg.get("presse_epingles", []) if x != el] + [el]
            self.shell.cfg = config.modifier(_histo=False, presse_epingles=L[-30:]); self.rafraichir()
        def desepingler(el):
            self.shell.cfg = config.modifier(_histo=False, presse_epingles=[x for x in self.shell.cfg.get("presse_epingles", []) if x != el]); self.rafraichir()
        # ---- épinglés (gardés même après « Tout effacer » et redémarrage)
        ep = list(self.shell.cfg.get("presse_epingles", []))
        if ep:
            self.liste.append(label("Épinglés", "section"))
            for el in reversed(ep):
                img = el.get("img") if isinstance(el, dict) else None
                txt = el.get("t", "") if isinstance(el, dict) else str(el)
                r = boite(False, 6)
                b = Gtk.Button(hexpand=True); b.add_css_class("ligne"); b.add_css_class("plat")
                bx = boite(False, 10)
                if img and os.path.exists(img):
                    p = vignette(img, 120, 68); bx.append(p); bx.append(label("Image épinglée", "attenue", "petit"))
                else:
                    bx.append(ico("pin", 16, "c")); bx.append(label(txt.strip()[:160], ellipsize=True, largeur=40, hexpand=True))
                b.set_child(bx)
                b.connect("clicked", lambda _b, img=img, txt=txt: ((copier_image(img) if img else copier_texte(txt)), self.shell.fermer()))
                r.append(b); r.append(bouton(None, "pin-off", "plat", taille=14, role="d", tip="Désépingler", rappel=lambda el=el: desepingler(el)))
                self.liste.append(r)
            self.liste.append(label("Historique", "section"))
        if S.DEMO:
            lignes = ["1\tSTUDIO-XIII / 192.168.10.20", "2\tConducteur captation — 20:30", "3\t[[ binary data 230 KiB png 1600x900 ]]", "4\thttps://suite-xiii.netlify.app/"]
        else:
            lignes = S.out(["cliphist", "list"]).splitlines()[:60]
        if not lignes:
            self.liste.append(etat_vide("clipboard", "Rien de copié", "Copiez du texte ou une image : vous les retrouverez ici.")); return
        n_img = 0
        for l in lignes:
            ident, _, txt = l.partition("\t")
            image = txt.startswith("[[ binary data")
            r = boite(False, 6)
            b = Gtk.Button(hexpand=True); b.add_css_class("ligne"); b.add_css_class("plat")
            bx = boite(False, 10)
            fimg = None
            if image and n_img < 8 and not S.DEMO:          # miniatures des images copiées (8 plus récentes)
                fimg = os.path.join(cache, hashlib.md5(l.encode()).hexdigest() + ".png")
                if not os.path.exists(fimg): subprocess.run("printf '%s' " + _q(l) + " | cliphist decode > " + _q(fimg), shell=True, timeout=5)
                if os.path.getsize(fimg) > 0: bx.append(vignette(fimg, 120, 68)); n_img += 1
                else: fimg = None
            if not fimg: bx.append(ico("image" if image else "type", 16, "d"))
            bx.append(label("Image copiée" + txt.split("png")[-1].replace("]]", "") if image else txt.strip()[:160], ellipsize=True, largeur=40, hexpand=True))
            b.set_child(bx)
            b.connect("clicked", lambda _b, l=l: (subprocess.run("printf '%s' " + _q(l) + " | cliphist decode | wl-copy", shell=True), self.shell.fermer()))
            r.append(b)
            def ep_ligne(l=l, image=image, txt=txt, fimg=fimg):
                if image:
                    f = fimg or os.path.join(cache, hashlib.md5(l.encode()).hexdigest() + ".png")
                    if not fimg: subprocess.run("printf '%s' " + _q(l) + " | cliphist decode > " + _q(f), shell=True, timeout=5)
                    dest = os.path.join(DOS, os.path.basename(f)); shutil.copy(f, dest); epingler({"img": dest})
                else:
                    epingler({"t": S.out(["sh", "-c", "printf '%s' " + _q(l) + " | cliphist decode"], 3) or txt})
            r.append(bouton(None, "pin", "plat", taille=14, role="d", tip="Épingler (gardé même après effacement)", rappel=ep_ligne))
            self.liste.append(r)

def _q(s):
    return "'" + s.replace("'", "'\\''") + "'"

# ================================================================================ ÉMOJIS
PLAGES = [("Visages", [(0x1F600, 0x1F64F), (0x1F910, 0x1F92F), (0x1F970, 0x1F97A)]), ("Gestes et personnes", [(0x1F44A, 0x1F450), (0x1F466, 0x1F487), (0x1F4AA, 0x1F4AA), (0x1F64B, 0x1F64F), (0x1F918, 0x1F91F)]),
          ("Animaux et nature", [(0x1F400, 0x1F43F), (0x1F330, 0x1F343)]), ("Nourriture", [(0x1F345, 0x1F37F)]), ("Activités", [(0x1F380, 0x1F3CA), (0x26BD, 0x26BE)]),
          ("Voyage", [(0x1F680, 0x1F6C5), (0x1F3E0, 0x1F3F0)]), ("Objets", [(0x1F4A1, 0x1F4FF), (0x1F50A, 0x1F53D), (0x1F3A5, 0x1F3BC)]),
          ("Symboles", [(0x2600, 0x26FF), (0x2700, 0x27BF), (0x1F493, 0x1F49F), (0x2705, 0x2705), (0x274C, 0x274C)])]

def emojis():
    L = []
    for cat, plages in PLAGES:
        for a, b in plages:
            for cp in range(a, b + 1):
                c = chr(cp)
                try: n = unicodedata.name(c).lower()
                except ValueError: continue
                L.append((cat, c, n))
    return L

class Emojis:
    largeur = 440
    def __init__(self, shell):
        self.shell = shell; self.tous = emojis()
        self.widget = boite(True, 10, "panneau"); self.widget.set_size_request(self.largeur, 480)
        h = boite(False, 10); h.append(ico("smile-plus", 22, "c")); h.append(label("Émojis", "panneau-titre", hexpand=True)); self.widget.append(h)
        self.e = Gtk.SearchEntry(placeholder_text="Rechercher (en anglais : heart, camera, fire…)"); self.e.connect("search-changed", lambda *_: self.remplir())
        self.widget.append(self.e)
        self.grille = Gtk.FlowBox(max_children_per_line=10, min_children_per_line=10, selection_mode=Gtk.SelectionMode.NONE, homogeneous=True)
        sc = defilant(self.grille); sc.set_vexpand(True); self.widget.append(sc)

    def rafraichir(self):
        self.e.set_text(""); self.remplir(); GLib.idle_add(lambda: (self.e.grab_focus(), False)[1])

    def remplir(self):
        vider(self.grille); q = self.e.get_text().strip().lower()
        n = 0
        for cat, c, nom in self.tous:
            if q and q not in nom: continue
            b = Gtk.Button(label=c); b.add_css_class("plat"); b.add_css_class("emoji"); b.set_tooltip_text(nom)
            b.connect("clicked", lambda _b, c=c: self.choisir(c)); self.grille.append(b); n += 1
            if n >= 400: break

    def choisir(self, c):
        Gdk.Display.get_default().get_clipboard().set_text(c)
        self.shell.fermer()
        GLib.timeout_add(200, lambda: (S.detacher(["wtype", c]), False)[1])


# ================================================================================ ALT + TAB (vignettes, logo en haut)
class AltTab:
    """Alt + Tab : même fonctionnement (Alt maintenu, Tab pour avancer, relâcher Alt pour choisir), mais en petites cartes, sur plusieurs lignes s'il le faut :
    logo de l'appli en haut, nom, aperçu de la fenêtre. Maj + Tab ou ← pour reculer, Échap pour annuler, clic pour choisir."""
    def __init__(self, shell):
        self.shell = shell; self.w = None; self.fen = []; self.i = 0; self.cartes = []; self.mru = []

    def noter_active(self, fen):
        """Ordre « dernière utilisée d'abord » (comme Windows)."""
        a = next((f for f in fen if f.active), None)
        if a:
            self.mru = [a.id] + [x for x in self.mru if x != a.id]
        ids = {f.id for f in fen}; self.mru = [x for x in self.mru if x in ids]

    def ouvrir(self, sens=1):
        if self.w and self.w.get_visible():
            self.deplacer(sens); return
        fen = self.shell.fenetres.liste() if self.shell.fenetres and self.shell.fenetres.ok else []
        if not fen: return
        rang = {x: n for n, x in enumerate(self.mru)}
        self.fen = sorted(fen, key=lambda f: (0 if f.active else 1, rang.get(f.id, 999)))
        self.i = (1 if len(self.fen) > 1 else 0) if sens > 0 else len(self.fen) - 1
        if not self.w:
            self.w = surface(self.shell, "xiii-alttab", ancres="", exclusif=None)
            k = Gtk.EventControllerKey(); k.connect("key-pressed", self._touche); k.connect("key-released", self._relache); self.w.add_controller(k)
            self.w.connect("notify::is-active", self._focus)
        self.construire(); self.w.present()
        # sans le clavier au bout de 0,7 s (aucune touche reçue), la liste ne reste pas affichée
        GLib.timeout_add(700, lambda: (self.fermer() if self.w.get_visible() and not self.w.is_active() and not getattr(self, "_src", 0) else None, False)[1])

    STYLES = [("vignettes", "Vignettes en ligne", "Petites vignettes centrées, sur plusieurs lignes s'il y en a beaucoup"),
              ("liste", "Liste compacte", "Icône, nom, titre et mémoire sur une ligne : rapide sur un PC modeste"),
              ("applis", "Par appli", "Une icône par logiciel, sa fenêtre la plus récente")]

    def construire(self):
        from . import memoire as MEM
        st = self.shell.cfg.get("alttab_style", "vignettes")
        if st == "applis":                                  # une entrée par appli : sa fenêtre la plus récente
            vus, L = {}, []
            for f in self.fen:
                if f.app_id not in vus: vus[f.app_id] = 0; L.append(f)
                vus[f.app_id] += 1
            self.fen, self._nb = L, vus; self.i = min(self.i, len(L) - 1)
        # petites cartes ; la ligne pleine, on passe à la suivante, et les cartes rapetissent encore s'il y a trop de lignes
        le, he = self.ecran(); L_, H_ = 156, 84; self.par_ligne = 1
        if st == "applis": self.par_ligne = max(1, int((le * .8 - 24) // 104))
        elif st != "liste":
            for L_, H_ in ((156, 84), (132, 70), (112, 58)):
                self.par_ligne = max(1, int((le * .8 - 24) // (L_ + 28)))
                if -(-len(self.fen) // self.par_ligne) * (H_ + 92) <= he * .8: break
        bx = boite(True, 2, "panneau", "alttab", "alttab-liste") if st == "liste" else boite(True, 6, "panneau", "alttab", "alttab-" + st)
        self.cartes = []; ram = []; rangee = bx
        for n, f in enumerate(self.fen):
            a = apps.pour_fenetre(f.app_id)
            icone = lambda t: gicon_image(a.get_icon(), t) if a else ico("app-window", t, "c")
            nom = a.get_display_name() if a else (f.app_id or "Application")
            lr = label("", "petit", "attenue", "chiffre"); ram.append((lr, f.app_id, a.get_executable() if a else None))
            if st == "liste":
                c = boite(False, 10, "alttab-carte", "alttab-ligne"); c.set_size_request(460, -1)
                c.append(icone(20)); v = boite(True, 0, hexpand=True); v.append(label(nom, "gras", xalign=0, ellipsize=True))
                v.append(label(f.titre or "", "petit", "attenue", xalign=0, ellipsize=True, largeur=60)); c.append(v); c.append(lr)
            elif st == "applis":
                c = boite(True, 6, "alttab-carte", "alttab-appli", valign=Gtk.Align.START); c.set_size_request(84, -1); im = icone(32); im.set_halign(Gtk.Align.CENTER); c.append(im)
                c.append(label(nom, "petit", xalign=0.5, ellipsize=True, largeur=11))
                k = self._nb.get(f.app_id, 1); c.append(label("%d fenêtres" % k if k > 1 else " ", "petit", "attenue", xalign=0.5))
            else:
                c = boite(True, 5, "alttab-carte"); c.set_size_request(L_, -1)
                h = boite(False, 6); h.append(icone(16))
                h.append(label(nom, "gras", "petit", hexpand=True, ellipsize=True, largeur=max(8, L_ // 13)))
                h.append(bouton(None, "x", "plat", taille=12, role="d", tip="Fermer la fenêtre", rappel=lambda f=f: self.fermer_fenetre(f)))
                c.append(h)
                mp = self.shell.miniatures.chemin(f) if getattr(self.shell, "miniatures", None) else None
                if mp:
                    pic = Gtk.Picture.new_for_filename(mp); pic.set_content_fit(Gtk.ContentFit.COVER); pic.set_size_request(L_, H_); pic.add_css_class("miniature"); c.append(pic)
                else:
                    ph = boite(True, 6, "alttab-vide", valign=Gtk.Align.CENTER); ph.set_size_request(L_, H_)
                    im = icone(36); im.set_vexpand(True); im.set_valign(Gtk.Align.CENTER); ph.append(im); c.append(ph)
                b = boite(False, 6); b.append(label(f.titre or "", "petit", "attenue", xalign=0, hexpand=True, ellipsize=True, largeur=L_ // 13)); b.append(lr); c.append(b)
            g = Gtk.GestureClick(); g.connect("released", lambda *_a, n=n: (setattr(self, "i", n), self.choisir())); c.add_controller(g)
            if st != "liste" and n % self.par_ligne == 0: rangee = boite(False, 6, halign=Gtk.Align.CENTER); bx.append(rangee)
            self.cartes.append(c); rangee.append(c)
        sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_width=True, propagate_natural_height=True); sc.set_max_content_height(int(he * .88))
        sc.set_child(bx); self.sc = sc; self.bx = bx; self.w.set_child(sc); self.marquer()
        def memoire():               # lecture de /proc en arrière-plan : la liste s'affiche sans attendre
            try: P = MEM.processus()
            except Exception: return
            R = []
            for lr, aid, exe in ram:
                try: R.append((lr, MEM.texte(MEM.par_appli(aid, exe, P))))
                except Exception: pass
            GLib.idle_add(lambda: ([lr.set_text(x) for lr, x in R], False)[1])
        import threading; threading.Thread(target=memoire, daemon=True).start()

    def fermer_fenetre(self, f):
        self.shell.fenetres.fermer(f)
        self.fen = [x for x in self.fen if x is not f]
        if not self.fen: self.fermer(); return
        self.i = min(self.i, len(self.fen) - 1); self.construire()

    def marquer(self):
        for n, c in enumerate(self.cartes): (c.add_css_class if n == self.i else c.remove_css_class)("alttab-sel")
        if not self.cartes: return
        ok, r = self.cartes[self.i].compute_bounds(self.bx); va = self.sc.get_vadjustment()        # la fenêtre choisie reste visible
        if ok and va.get_page_size() > 1:
            if r.get_y() < va.get_value(): va.set_value(r.get_y() - 8)
            elif r.get_y() + r.get_height() > va.get_value() + va.get_page_size(): va.set_value(r.get_y() + r.get_height() - va.get_page_size() + 30)

    def ecran(self):
        """Taille de l'écran où s'affiche la liste."""
        d = Gdk.Display.get_default(); s = self.w and self.w.get_surface()
        m = (d.get_monitor_at_surface(s) if s else None) or d.get_monitors().get_item(0); g = m.get_geometry(); return g.width, g.height

    def deplacer(self, sens):
        if self.fen: self.i = (self.i + sens) % len(self.fen); self.marquer()

    def choisir(self):
        f = self.fen[self.i] if 0 <= self.i < len(self.fen) else None
        self.fermer()
        if f: self.shell.fenetres.activer(f)

    def fermer(self):
        if getattr(self, "_src", 0): GLib.source_remove(self._src); self._src = 0
        if self.w: self.w.set_visible(False)

    def _alt_tenu(self):
        try:
            kb = self.w.get_display().get_default_seat().get_keyboard()
            return bool(kb.get_modifier_state() & Gdk.ModifierType.ALT_MASK)
        except Exception:
            return None

    def _focus(self, w, _p):
        # surveillance de la touche Alt tant que la liste est affichée : relâchée (même très vite, ou avant l'apparition) = on choisit
        if not w.is_active() or getattr(self, "_src", 0): return
        self._t0 = GLib.get_monotonic_time()
        def veille():
            if not self.w.get_visible(): self._src = 0; return False
            tenu = self._alt_tenu()
            if tenu is False: self._src = 0; self.choisir(); return False
            if tenu is None and GLib.get_monotonic_time() - self._t0 > 4_000_000: self._src = 0; self.fermer(); return False   # état du clavier inconnu : on ne reste pas bloqué
            return True
        self._src = GLib.timeout_add(80, veille)

    def _touche(self, c, kv, code, st):
        if kv == Gdk.KEY_Escape: self.fermer(); return True
        if kv in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space): self.choisir(); return True
        if kv in (Gdk.KEY_ISO_Left_Tab, Gdk.KEY_Left) or (kv == Gdk.KEY_Tab and st & Gdk.ModifierType.SHIFT_MASK): self.deplacer(-1); return True
        if kv in (Gdk.KEY_Tab, Gdk.KEY_Right): self.deplacer(1); return True
        if kv in (Gdk.KEY_Up, Gdk.KEY_Down): self.deplacer(self.par_ligne if kv == Gdk.KEY_Down else -self.par_ligne); return True
        return False

    def _relache(self, c, kv, code, st):
        if kv in (Gdk.KEY_Alt_L, Gdk.KEY_Alt_R, Gdk.KEY_Meta_L, Gdk.KEY_ISO_Level3_Shift): self.choisir()

# ================================================================================ SCÈNE (façon Stage Manager)
class Scene:
    """Scène : labwc-XIII garde la fenêtre active au centre et réduit les autres ; cette barre à gauche les montre en vignettes
    (dernière utilisée en haut, regroupées par application). Clic = la fenêtre revient au centre. Super + Alt + S."""
    LARGEUR = 214

    def __init__(self, shell):
        self.shell = shell; self.w = None; self.actif = False

    def basculer(self, on=None):
        from . import labwc_xiii as LX
        on = (not self.actif) if on is None else on
        if on and not LX.present():
            S.detacher(["notify-send", "-a", "OS XIII", "Scène indisponible", "Elle demande le gestionnaire de fenêtres labwc-XIII (mise à jour d'OS XIII)."])
            return
        self.actif = on
        try: config.modifier(scene=on)
        except Exception: pass
        if on:
            if not self.w:
                self.w = surface(self.shell, "xiii-scene", couche=LS.Layer.TOP, ancres="tbl", clavier=LS.KeyboardMode.NONE, exclusif=self.LARGEUR)
                self.w.add_css_class("scene-barre")
            self.maj(); self.w.present()
            # la barre réserve d'abord sa place : la fenêtre active est ensuite centrée dans l'espace restant
            GLib.timeout_add(200, lambda: (LX.scene(self.actif), False)[1])
        else:
            LX.scene(False)
            if self.w: self.w.set_visible(False)

    def maj(self, fen=None):
        if not (self.actif and self.w): return
        sh = self.shell
        fen = fen if fen is not None else (sh.fenetres.liste() if sh.fenetres and sh.fenetres.ok else [])
        mru = getattr(getattr(sh, "alttab", None), "mru", [])
        rang = {x: n for n, x in enumerate(mru)}
        autres = sorted([f for f in fen if not f.active], key=lambda f: rang.get(f.id, 999))
        groupes = {}                       # une vignette par application, la plus récente devant (comme macOS)
        for f in autres:
            a = apps.pour_fenetre(f.app_id); groupes.setdefault(a.get_id() if a else "x:" + (f.app_id or f.titre), []).append((f, a))
        bx = boite(True, 14, "scene-liste", valign=Gtk.Align.CENTER, margin_start=16, margin_end=12); bx.set_size_request(self.LARGEUR - 24, -1)
        for cle, lst in list(groupes.items())[:6]:
            f, a = lst[0]
            c = boite(True, 6, "scene-carte"); c.set_size_request(self.LARGEUR - 24, -1)
            mp = sh.miniatures.chemin(f) if getattr(sh, "miniatures", None) else None
            if mp:
                try:          # vignette réduite d'avance : la barre garde sa largeur quelle que soit la taille de la capture
                    from gi.repository import GdkPixbuf
                    pic = Gtk.Picture.new_for_paintable(Gdk.Texture.new_for_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(mp, 180, 112, True)))
                    pic.set_can_shrink(False); pic.set_halign(Gtk.Align.CENTER); pic.add_css_class("miniature"); c.append(pic)
                except Exception: mp = None
            if not mp:
                ph = boite(True, 0, "alttab-vide", valign=Gtk.Align.CENTER); ph.set_size_request(180, 104)
                ph.append(gicon_image(a.get_icon(), 48) if a else ico("app-window", 40, "c")); c.append(ph)
            h = boite(False, 6); h.append(gicon_image(a.get_icon(), 16) if a else ico("app-window", 16, "c"))
            h.append(label(a.get_display_name() if a else (f.app_id or f.titre or "Fenêtre"), "petit", hexpand=True, ellipsize=True, largeur=18))
            if len(lst) > 1: h.append(label("×%d" % len(lst), "petit", "attenue"))
            c.append(h); c.set_tooltip_text(f.titre or "")
            g = Gtk.GestureClick(); g.connect("released", lambda *_x, f=f: sh.fenetres.activer(f)); c.add_controller(g)
            bx.append(c)
        if not groupes: bx.append(label("Les autres fenêtres apparaîtront ici", "petit", "attenue", wrap=True, largeur=20, xalign=0.5))
        q = bouton("Quitter", "x", "fantome", rappel=lambda: self.basculer(False), tip="Quitter la Scène (Ctrl + Super + S)"); q.set_margin_top(8); q.set_halign(Gtk.Align.CENTER); bx.append(q)
        self.w.set_child(bx)
