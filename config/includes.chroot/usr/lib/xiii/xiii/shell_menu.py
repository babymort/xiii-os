# OS XIII — le menu Démarrer : catégories, recherche, épingles.
# Application développée par Matthieu Lamotte.
import json
from . import shell_commun as COM
from .shell_commun import *

class MenuDemarrer:
    COLS = 6
    TAILLES = {"compact": (520, 560, 5), "normal": (640, 680, 6), "grand": (820, 800, 8)}
    def __init__(self, shell):
        self.shell = shell
        lg, ht, self.COLS = self.TAILLES.get(shell.cfg.get("menu_taille", "normal"), self.TAILLES["normal"])
        if shell.cfg.get("menu_colonnes"): self.COLS = int(shell.cfg["menu_colonnes"]); lg = max(lg, self.COLS * 96 + 48)
        self.studio = bool(theme.palette(shell.cfg).get("studio")) and not shell.imit()          # Studio : les épingles, les fichiers récents, et une ligne vers le reste
        w = boite(True, 14 if self.studio else 12, "panneau"); w.set_size_request(lg, ht - 60 if self.studio else ht); self.widget = w
        self.recherche = Gtk.Entry(placeholder_text="Rechercher des applications, des paramètres, des fichiers…", hexpand=True)
        self.recherche.add_css_class("recherche")
        self.recherche.set_icon_from_paintable(Gtk.EntryIconPosition.PRIMARY, theme.icone("search", 16, ACC["d"]))
        self.recherche.connect("changed", self._rebond); self.recherche.connect("activate", self.valider)
        w.append(self.recherche)
        # filtres de recherche (Super + Espace) : Tout · Fichiers · Applications · IA
        self.mode = "tout"; filt = boite(False, 6); prem = None
        for cle, nom, ic in (("tout", "Tout", "search"), ("fichiers", "Fichiers", "file"), ("apps", "Applications", "layout-grid"), ("ia", "IA", "sparkles")):
            t = Gtk.ToggleButton(group=prem); t.add_css_class("fantome"); t.add_css_class("filtre-recherche")
            bx = boite(False, 6); bx.append(ico(ic, 14, "c")); bx.append(label(nom, "petit")); t.set_child(bx)
            if not prem: prem = t; t.set_active(True)
            t.connect("toggled", lambda b, c=cle: b.get_active() and (setattr(self, "mode", c), self.chercher() if self.recherche.get_text().strip() else None))
            filt.append(t)
        self.filtres = filt; w.append(filt)
        if self.studio or shell.imit() == "onze":       # Studio et Windows 11 : les filtres n'apparaissent qu'en cherchant
            filt.set_visible(False); self.recherche.connect("changed", lambda e: filt.set_visible(bool(e.get_text().strip())))
            self.recherche.set_placeholder_text("Rechercher" if self.studio else "Rechercher des applications, des paramètres et des documents")
        self.pile = Gtk.Stack(vexpand=True, transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT if shell.cfg["animations"] else Gtk.StackTransitionType.NONE)
        w.append(self.pile)
        # --- accueil
        acc = boite(True, 10)
        onze = shell.imit() == "onze"
        toutes = lambda: self.vue("toutes")
        h = boite(False, 6); h.append(label("Épinglé" if onze else "Épinglées", "gras", hexpand=True))
        h.append(bouton("Toutes les applications", "chevron-right", "fantome", taille=14, rappel=toutes))
        if not self.studio: acc.append(h)
        self.grille_ep = self.flow(self.COLS); acc.append(self.grille_ep)
        self.titre_mode = label("", "gras", margin_top=4); self.grille_mode = self.flow(4)
        if self.studio: acc.append(self.titre_mode); acc.append(self.grille_mode)            # les outils du mode en cours, sinon ceux ouverts le plus souvent
        # espaces : les familles d'outils (Échanges, Photo, Vidéo et son, Plateau…), sous les épingles
        he = boite(False, 6); he.append(label("Espaces", "gras", hexpand=True)); self.grille_esp = self.flow(5 if self.studio else 4)
        if not self.studio: acc.append(he); acc.append(self.grille_esp)            # en Studio, les espaces ouvrent la page « Toutes les applications »
        self.bloc_rec = boite(True, 8)
        h2 = boite(False, 6); h2.append(label("Récents" if self.studio else "Recommandé" if onze else "Recommandés", "gras", hexpand=True)); self.bloc_rec.append(h2)
        self.grille_rec = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=4, homogeneous=True)
        self.bloc_rec.append(self.grille_rec); acc.append(self.bloc_rec)
        if self.studio:
            b = Gtk.Button(valign=Gtk.Align.END, vexpand=True); b.add_css_class("ligne"); b.add_css_class("plat"); x = boite(False, 10); x.append(ico("layout-grid", 18, "d")); x.append(label("Toutes les applications", hexpand=True)); x.append(ico("chevron-right", 16, "d")); b.set_child(x); b.connect("clicked", lambda _b: toutes()); acc.append(b)
        self.pile.add_named(acc, "accueil")
        # --- toutes (catégories / A-Z)
        tt = boite(True, 10)
        h = boite(False, 6)
        h.append(bouton("Retour", "chevron-left", "fantome", taille=14, rappel=lambda: self.vue("accueil")))
        h.append(label("Toutes les applications", "gras", hexpand=True, xalign=0.5))
        self.seg_cat = Gtk.ToggleButton(label="Catégories"); self.seg_az = Gtk.ToggleButton(label="A – Z", group=self.seg_cat)
        for s in (self.seg_cat, self.seg_az): s.add_css_class("fantome")
        # la vue choisie (catégories ou liste A – Z) est retenue d'une ouverture à l'autre
        self.seg_cat.connect("toggled", lambda b: b.get_active() and (self.sous.set_visible_child_name("cats"), vue_menu("categories")))
        self.seg_az.connect("toggled", lambda b: b.get_active() and (self.sous.set_visible_child_name("az"), vue_menu("az")))
        sg = boite(False, 4); sg.append(self.seg_cat); sg.append(self.seg_az); h.append(sg); tt.append(h)
        sg.set_visible(False)          # liste A – Z seule : les familles d'outils sont dans les espaces
        self.sous = Gtk.Stack(vexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.grille_cat = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=3, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True, valign=Gtk.Align.START)
        self.sous.add_named(defilant(self.grille_cat), "cats")
        self.liste_az = boite(True, 2); self.sous.add_named(defilant(self.liste_az), "az")
        if self.studio: tt.append(self.grille_esp)
        self.vue_simple = boite(False, 8); self.texte_simple = label("", "petit", "attenue", hexpand=True); self.vue_simple.append(self.texte_simple); tt.append(self.vue_simple)
        self.vue_simple.append(bouton("Tout afficher", None, "fantome", rappel=lambda: config.modifier(vue="complete")))
        tt.append(self.sous); self.pile.add_named(tt, "toutes")
        # --- une catégorie
        cv = boite(True, 10)
        h = boite(False, 6); h.append(bouton("Catégories", "chevron-left", "fantome", taille=14, rappel=lambda: self.vue("toutes")))
        self.titre_cat = label("", "panneau-titre", hexpand=True, xalign=0.5); h.append(self.titre_cat); h.append(Gtk.Box(width_request=100)); cv.append(h)
        self.grille_une = self.flow(self.COLS); sc_une = defilant(self.grille_une); sc_une.set_vexpand(True); cv.append(sc_une); self.pile.add_named(cv, "cat")
        # --- résultats
        self.res = boite(True, 4); self.pile.add_named(defilant(self.res), "res")
        # --- pied
        pied = boite(False, 8, "menu-pied")
        u = pwd.getpwuid(os.getuid()); nom = (u.pw_gecos.split(",")[0] or u.pw_name)
        ub = Gtk.Button(); ub.add_css_class("ligne"); ub.add_css_class("plat")
        ux = boite(False, 10); av = Gtk.Overlay(); av.add_css_class("avatar")
        face = os.path.expanduser("~/.face")
        if os.path.exists(face):
            av.set_child(vignette(face, 34, 34))
        else:
            av.set_child(label(nom[:1].upper(), xalign=0.5))
        av.set_size_request(34, 34); ux.append(av); ux.append(label(nom, "gras")); ub.set_child(ux)
        ub.connect("clicked", lambda *_: shell.parametres("compte")); pied.append(ub); pied.append(Gtk.Box(hexpand=True))
        for ic, tip, rap in (("folder", "Fichiers", lambda: (shell.fermer(), S.detacher("thunar"))),
                             ("settings", "Paramètres", lambda: shell.parametres("accueil"))):
            pied.append(bouton(None, ic, "plat", taille=18, tip=tip, rappel=rap))
        self.b_power = bouton(None, "power", "plat", taille=18, role="c", tip="Marche / arrêt")
        self.b_power.connect("clicked", lambda *_: popover_menu(self.b_power, [
            ("lock", "Verrouiller", lambda: (shell.fermer(), S.detacher("xiii-verrou"))), ("moon", "Mettre en veille", lambda: (shell.fermer(), S.detacher("systemctl suspend"))),
            ("log-out", "Se déconnecter", lambda: S.detacher("labwc --exit")), None,
            ("rotate-ccw", "Redémarrer", lambda: S.detacher("systemctl reboot")), ("power", "Éteindre", lambda: S.detacher("systemctl poweroff"))]))
        pied.append(self.b_power); w.append(pied)
        self.remplir_epingles(); self.remplir_toutes()
        self.pile.set_visible_child_name("accueil")

    def flow(self, cols):
        return Gtk.FlowBox(max_children_per_line=cols, min_children_per_line=cols, selection_mode=Gtk.SelectionMode.NONE,
                           column_spacing=4, row_spacing=4, homogeneous=True, valign=Gtk.Align.START)

    def tuile_app(self, a, liste="menu_epingles"):
        b = Gtk.Button(); b.add_css_class("app")
        v = boite(True, 6); v.append(gicon_image(a.get_icon(), 34))
        n = label(a.get_display_name(), "app-nom", xalign=0.5, ellipsize=True); n.set_max_width_chars(11); v.append(n)
        b.set_child(v); b.set_tooltip_text(a.get_description() or a.get_display_name())
        b.connect("clicked", lambda *_: self.lancer(a))
        clic_droit_w(b, lambda w, a=a: self.menu_app(w, a))
        if liste == "menu_epingles" and a.get_id() in self.shell.cfg["menu_epingles"]:
            glisser_deposer(b, a.get_id(), lambda src, cle=a.get_id(): self.shell.reordonner("menu_epingles", src, cle, menu=True))
        return b

    def menu_app(self, b, a):
        cle = a.get_id(); c = self.shell.cfg
        em, eb = cle in c["menu_epingles"], cle in c["epingles"]
        dd = [("gpu" if os.path.exists(theme.LUCIDE + "/gpu.svg") else "cpu", "Lancer avec la carte dédiée", lambda: (self.shell.fermer(), apps.lancer(a, dediee=True)))] if apps.deux_cartes() else []
        popover_menu(b, [("app-window", "Ouvrir", lambda: self.lancer(a))] + dd + [
                         ("pin-off" if em else "pin", "Désépingler du menu" if em else "Épingler au menu", lambda: self.shell.epingler(cle, not em, "menu_epingles")),
                         ("pin-off" if eb else "panel-bottom", "Désépingler de la barre" if eb else "Épingler à la barre des tâches", lambda: self.shell.epingler(cle, not eb, "epingles")),
                         ("swatch-book", "Changer l'icône…", lambda: (self.shell.fermer(), S.detacher(["xiii-icones", "--app", a.get_id()]))),
                         None, ("trash-2", "Désinstaller…", lambda: self.shell.parametres("apps"))])

    def lancer(self, a):
        self.shell.fermer(); apps.lancer(a)

    def rafraichir(self):
        self.remplir_epingles()
        GLib.idle_add(lambda: (self.recherche.grab_focus(), False)[1])

    def remplir_epingles(self, force=False):
        # rapidité : les tuiles épinglées ne sont reconstruites que si la liste a changé ; les fichiers récents sont lus
        # en arrière-plan (le menu s'affiche tout de suite, la liste arrive juste après)
        sig = (tuple(self.shell.cfg["menu_epingles"]), getattr(self.shell, "_gen_apps", 0))
        if force or sig != getattr(self, "_sig_ep", None):
            self._sig_ep = sig; vider(self.grille_ep)
            nmax = int(self.shell.cfg.get("menu_lignes") or 0) * self.COLS or 999        # lignes d'applis épinglées affichées
            for i in [x for x in self.shell.cfg["menu_epingles"] if apps.par_id(x)][:nmax]:
                a = apps.par_id(i)
                if a: self.grille_ep.append(self.tuile_app(a))
            n = len([1 for x in self.shell.cfg["menu_epingles"] if apps.par_id(x)]); cols = 4 if self.studio and n <= 8 else self.COLS
            self.grille_ep.set_min_children_per_line(cols); self.grille_ep.set_max_children_per_line(cols)
        if self.studio: self.remplir_mode()
        if not self.shell.cfg["menu_recommandes"]:
            self.bloc_rec.set_visible(False); return
        self.bloc_rec.set_visible(True)
        def lire():
            L = []
            for f in apps.recents(int(self.shell.cfg.get("menu_recents_nb") or (4 if self.studio else 6))):
                try: L.append((f, os.path.getmtime(f)))
                except OSError: L.append((f, None))
            return L
        S.en_fond(lire, self._remplir_recents)

    def remplir_mode(self):
        """Quatre outils en plus des épingles : ceux du mode en cours ; en mode Classique, les plus ouverts."""
        c = self.shell.cfg; m = c.get("mode_bureau", "classique")
        from .modes import OUTILS, PAR_CLE
        if m in OUTILS: L = [i for t, i, _n, _ic in OUTILS[m] if t == "app"] + ["xiii-suite-%s.desktop" % i for t, i, _n, _ic in OUTILS[m] if t == "suite"]
        else:
            try: u = json.load(open(apps.USAGE)); L = sorted((k for k in u if u[k] > 2), key=lambda k: -u[k])
            except (OSError, ValueError, TypeError, AttributeError): L = []
        L = [a for a in (apps.par_id(i) for i in L if i not in c["menu_epingles"]) if a][:4]
        sig = (m, tuple(a.get_id() for a in L))
        if sig == getattr(self, "_sig_mode", None): return
        self._sig_mode = sig; vider(self.grille_mode)
        self.titre_mode.set_text("Mode " + PAR_CLE[m][1] if m in OUTILS and m in PAR_CLE else "Souvent ouverts")
        self.titre_mode.set_visible(bool(L)); self.grille_mode.set_visible(bool(L))
        for a in L: self.grille_mode.append(self.tuile_app(a, "mode"))

    def _remplir_recents(self, rec):
        if isinstance(rec, Exception): rec = []
        if rec == getattr(self, "_rec_affiches", None): return
        self._rec_affiches = rec
        vider(self.grille_rec)
        if self.studio: self.bloc_rec.set_visible(bool(rec))           # rien de récent : rien à dire
        if not rec:
            self.grille_rec.append(label("Vos fichiers récents apparaîtront ici.", "attenue", "petit"))
        for f, t in rec:
            b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
            bx = boite(False, 10); bx.append(gicon_image(apps.icone_fichier(f), 28))
            v = boite(True, 0); v.append(label(os.path.basename(f), ellipsize=True, largeur=26))
            v.append(label(P.depuis(t or time.time()), "attenue", "petit")); bx.append(v); b.set_child(bx)
            b.connect("clicked", lambda _b, f=f: (self.shell.fermer(), apps.ouvrir_fichier(f)))
            self.grille_rec.append(b)

    def avec_apercu(self, b, f):
        """Ligne de résultat fichier + bouton œil (aperçu rapide sans ouvrir)."""
        r = boite(False, 4); b.set_hexpand(True); r.append(b)
        r.append(bouton(None, "eye", "plat", taille=16, role="d", tip="Aperçu rapide", rappel=lambda: (self.shell.fermer(), S.detacher(["xiii-apercu", f]))))
        return r

    def remplir_espaces(self):
        from . import metiers
        vider(self.grille_esp); cfg = self.shell.cfg
        for f in sorted(os.listdir("/usr/share/applications")) if os.path.isdir("/usr/share/applications") else []:
            if (f.startswith("xiii-espace-") or f == "xiii-blackmagic.desktop") and f.endswith(".desktop") and metiers.visible(f, cfg):
                a = apps.par_id(f)
                if a: self.grille_esp.append(self.tuile_app(a))
        m = metiers.simple(cfg); self.vue_simple.set_visible(bool(m))
        if m: self.texte_simple.set_text("Vue simple : " + m[0])

    def remplir_toutes(self):
        from . import metiers
        self.remplir_espaces(); vider(self.grille_cat); vider(self.liste_az)
        for cle, nom, ic, L in apps.par_categorie():
            b = Gtk.Button(); b.add_css_class("cat")
            v = boite(True, 8)
            h = boite(False, 8); h.append(ico(ic, 18, "c")); h.append(label(nom, "cat-nom", hexpand=True, ellipsize=True))
            h.append(label(str(len(L)), "attenue", "petit")); v.append(h)
            g = Gtk.Grid(column_spacing=6, row_spacing=6, halign=Gtk.Align.CENTER)
            for i, a in enumerate(L[:4]): g.attach(gicon_image(a.get_icon(), 30), i % 2, i // 2, 1, 1)
            v.append(g); b.set_child(v)
            b.connect("clicked", lambda _b, n=nom, L=L: self.ouvrir_cat(n, L))
            self.grille_cat.append(b)
        lettre = None
        for a in apps.toutes():
            if a.get_id().startswith("xiii-espace-") or a.get_id() == "xiii-blackmagic.desktop" or not metiers.visible(a.get_id(), self.shell.cfg): continue          # les espaces sont déjà au-dessus
            l = sans_accents(a.get_display_name()[:1]).upper()
            l = l if l.isalpha() else "#"
            if l != lettre:
                lettre = l; self.liste_az.append(label(l, "accent", "gras", margin_top=8, margin_start=12))
            b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
            bx = boite(False, 12); bx.append(gicon_image(a.get_icon(), 26)); bx.append(label(a.get_display_name(), ellipsize=True))
            b.set_child(bx); b.connect("clicked", lambda _b, a=a: self.lancer(a)); clic_droit_w(b, lambda w, a=a: self.menu_app(w, a))
            self.liste_az.append(b)
        az = True
        (self.seg_az if az else self.seg_cat).set_active(True)
        self.sous.set_visible_child_name("az" if az else "cats")

    def ouvrir_cat(self, nom, L):
        self.titre_cat.set_text(nom); vider(self.grille_une)
        for a in L: self.grille_une.append(self.tuile_app(a))
        self.vue("cat")

    def vue(self, v):
        self.pile.set_visible_child_name(v)

    def reinitialiser(self):
        self.recherche.set_text(""); self.pile.set_visible_child_name("accueil")

    # ---------------------------------------------------- recherche
    def chercher(self, *_):
        q = sans_accents(self.recherche.get_text().strip())
        if not q:
            self.vue("accueil"); return
        vider(self.res); self._premier = None
        mode = getattr(self, "mode", "tout")
        if mode == "ia":
            brut = self.recherche.get_text().strip()
            self.res.append(label("Demander à une IA", "section"))
            gus = lambda: S.detacher(["xiii-gustave", "fenetre", "--demander", brut])
            for nom, ic, fn in (("GUSTAVE", "sparkles", gus), ("Claude", "sparkles", lambda: claude.demander(brut)),
                                ("ChatGPT", "message-circle", lambda: S.detacher(["xdg-open", "https://chatgpt.com/?q=" + GLib.uri_escape_string(brut, None, False)])),
                                ("Gemini", "gem", lambda: S.detacher(["xdg-open", "https://gemini.google.com/app?q=" + GLib.uri_escape_string(brut, None, False)]))):
                self.res.append(bouton("%s : « %s »" % (nom, brut), ic, "ligne", "plat", taille=18, rappel=lambda f=fn: (self.shell.fermer(), f())))
            self._premier = lambda: (self.shell.fermer(), gus()); self.vue("res"); return
        trouves = [a for a in apps.toutes() if q in sans_accents(a.get_display_name()) or q in sans_accents(a.get_description() or "")
                   or q in sans_accents(" ".join(a.get_keywords() or []) if hasattr(a, "get_keywords") else "")]
        trouves.sort(key=lambda a: (not sans_accents(a.get_display_name()).startswith(q), a.get_display_name()))
        # calcul
        r = calculer(self.recherche.get_text())
        if r:
            self.res.append(label("Calculatrice", "section"))
            b = bouton("%s = %s" % (self.recherche.get_text().strip(), r), "calculator", "ligne", "plat", taille=18,
                       rappel=lambda r=r: (Gdk.Display.get_default().get_clipboard().set_text(r), self.shell.fermer()))
            b.set_tooltip_text("Copier le résultat"); self.res.append(b)
        # conversions d'unités (« 12 pouces en cm », « 50 Mb/s », « 100 °F »…)
        from . import conversions
        cv = conversions.convertir(self.recherche.get_text()) if mode in ("tout", "apps") else []
        if cv:
            self.res.append(label("Conversion", "section"))
            for x in cv[:5]:
                r = x.split(" = ")[-1].split(" ≈ ")[-1]
                b = bouton(x, "ruler", "ligne", "plat", taille=18, rappel=lambda r=r: (Gdk.Display.get_default().get_clipboard().set_text(r.split(" ")[0]), self.shell.fermer()))
                b.set_tooltip_text("Copier le résultat"); self.res.append(b)
            if not self._premier: self._premier = lambda r=cv[0].split(" = ")[-1]: (Gdk.Display.get_default().get_clipboard().set_text(r.split(" ")[0]), self.shell.fermer())
        # devises (taux du jour de la BCE) et définitions (Wiktionnaire), comme la recherche de macOS / Windows
        dv = conversions.devises(self.recherche.get_text()) if mode in ("tout", "apps") else []
        if dv:
            self.res.append(label("Devises", "section"))
            for x in dv[:4]:
                r = x.split(" = ")[-1].split(" ")[0]
                b = bouton(x, "banknote" if os.path.exists(theme.LUCIDE + "/banknote.svg") else "euro", "ligne", "plat", taille=18,
                           rappel=lambda r=r: (Gdk.Display.get_default().get_clipboard().set_text(r), self.shell.fermer()))
                b.set_tooltip_text("Copier le montant"); self.res.append(b)
        mot = conversions.mot_a_definir(self.recherche.get_text()) if mode in ("tout", "apps") else None
        if mot:
            texte = self.recherche.get_text()
            D = conversions.definitions(mot, lambda: GLib.idle_add(lambda: (self.chercher() if self.recherche.get_text() == texte else None, False)[1]))
            self.res.append(label("Définition — " + mot, "section"))
            if D is None: self.res.append(label("Recherche dans le Wiktionnaire…", "attenue", margin_start=12))
            elif not D: self.res.append(label("Aucune définition trouvée (hors ligne ?)", "attenue", margin_start=12))
            for nat, d in (D or [])[:3]:
                b = bouton(None, None, "ligne", "plat", rappel=lambda: (self.shell.fermer(), S.detacher(["xdg-open", "https://fr.wiktionary.org/wiki/" + GLib.uri_escape_string(mot, None, False)])))
                v_ = boite(True, 2); v_.append(label(nat, "attenue", "petit")); v_.append(label(d, wrap=True, largeur=60)); b.set_child(v_)
                b.set_tooltip_text("Ouvrir dans le Wiktionnaire"); self.res.append(b)
        # « > commande » : lancée dans le terminal
        brut_c = self.recherche.get_text().strip()
        if brut_c.startswith(">") and len(brut_c) > 1:
            cmd = brut_c[1:].strip()
            lancer_cmd = lambda: (self.shell.fermer(), S.detacher(["foot", "--app-id=fr.xiii.terminal", "sh", "-c", cmd + "; echo; read -p '[Entrée pour fermer] ' x"]))
            self.res.append(label("Commande", "section"))
            self.res.append(bouton("Lancer dans le terminal : %s" % cmd, "square-terminal", "ligne", "plat", taille=18, rappel=lancer_cmd))
            self._premier = lancer_cmd; self.vue("res"); return
        if mode == "fichiers": trouves = []
        if trouves:
            self.res.append(label("Applications", "section"))
            for a in trouves[:8]:
                b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
                bx = boite(False, 12); bx.append(gicon_image(a.get_icon(), 28))
                v = boite(True, 0); v.append(label(a.get_display_name(), "gras")); v.append(label(a.get_description() or "Application", "attenue", "petit", ellipsize=True, largeur=60))
                bx.append(v); b.set_child(bx); b.connect("clicked", lambda _b, a=a: self.lancer(a)); clic_droit_w(b, lambda w, a=a: self.menu_app(w, a)); self.res.append(b)
                if not self._premier: self._premier = lambda a=a: self.lancer(a)
        from .trouver import chercher
        deja = {a.get_display_name() for a in trouves}
        T = [x for x in chercher(self.recherche.get_text()) if x[0] not in deja] if mode in ("tout", "apps") else []
        if T:
            self.res.append(label("Outils et actions", "section"))
            for t, s_, ic, gic, fn in T:
                b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat"); bx = boite(False, 12); bx.append(gicon_image(gic, 28) if gic else ico(ic, 22, "c"))
                v = boite(True, 0); v.append(label(t, "gras")); v.append(label(s_, "attenue", "petit", ellipsize=True, largeur=60)); bx.append(v); b.set_child(bx)
                b.connect("clicked", lambda _b, fn=fn: (self.shell.fermer(), fn())); self.res.append(b)
                if not self._premier: self._premier = lambda fn=fn: (self.shell.fermer(), fn())
        from .pages_index import INDEX
        pg = [(cle, t, ic, chemin) for cle, t, ic, chemin, mots in INDEX if q in sans_accents(t + " " + mots)] if mode in ("tout", "apps") else []
        if pg:
            self.res.append(label("Paramètres", "section"))
            for cle, t, ic, chemin in pg[:6]:
                b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
                bx = boite(False, 12); bx.append(ico(ic, 22, "c"))
                v = boite(True, 0); v.append(label(t, "gras")); v.append(label(chemin, "attenue", "petit")); bx.append(v); b.set_child(bx)
                b.connect("clicked", lambda _b, c=cle: self.shell.parametres(c)); self.res.append(b)
                if not self._premier: self._premier = lambda c=cle: self.shell.parametres(c)
        # projets XIII (nom, ou lieu / client de la fiche remplie dans la Suite) : un clic l'active sur l'ordinateur et dans la Suite
        from . import projets
        pj = [p for p in projets.liste() if q in sans_accents(p + " " + projets.resume(p))] if mode in ("tout", "fichiers") else []
        if pj:
            self.res.append(label("Projets XIII", "section"))
            for p in pj[:4]:
                b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
                bx = boite(False, 12); bx.append(ico("check" if p == self.shell.cfg.get("projet_actif") else "folder-kanban", 22, "c"))
                v = boite(True, 0); v.append(label(p, "gras")); v.append(label(projets.resume(p) or "Projet XIII · ~/XIII/" + p, "attenue", "petit", ellipsize=True, largeur=60)); bx.append(v)
                b.set_child(bx); b.connect("clicked", lambda _b, p=p: (self.shell.fermer(), projets.activer(p), S.detacher(["xiii-fichiers", os.path.join(projets.BASE, p)])))
                self.res.append(b)
                if not self._premier: self._premier = lambda p=p: (self.shell.fermer(), projets.activer(p))
        fic = [f for f in apps.recents(30) if q in sans_accents(os.path.basename(f))] if mode in ("tout", "fichiers") else []
        if fic:
            self.res.append(label("Fichiers récents", "section"))
            for f in fic[:5]:
                b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
                bx = boite(False, 12); bx.append(gicon_image(apps.icone_fichier(f), 24))
                v = boite(True, 0); v.append(label(os.path.basename(f))); v.append(label(os.path.dirname(f).replace(os.path.expanduser("~"), "~"), "attenue", "petit", ellipsize=True)); bx.append(v)
                b.set_child(bx); b.connect("clicked", lambda _b, f=f: (self.shell.fermer(), apps.ouvrir_fichier(f))); self.res.append(self.avec_apercu(b, f))
        if len(q) >= (2 if mode == "fichiers" else 3) and not S.DEMO and mode in ("tout", "fichiers"):
            # plocate en arrière-plan : les applis s'affichent tout de suite, les fichiers arrivent ensuite
            maison = os.path.expanduser("~"); tout_pc = mode == "fichiers"; zone = boite(True, 4); self.res.append(zone)
            brut_f = self.recherche.get_text().strip(); jeton = self._jeton = getattr(self, "_jeton", 0) + 1
            def chercher_f():
                L = [l for l in S.out(["plocate", "-i", "-l", "200" if tout_pc else "40", "--", brut_f], 2).splitlines()
                     if (l.startswith(maison + "/") and "/." not in l[len(maison):] or tout_pc and l.startswith(("/media/", "/mnt/", "/run/media/", "/srv/")))
                     and l not in fic][:20 if tout_pc else 6]
                def afficher():
                    if jeton != self._jeton or not L: return False
                    zone.append(label("Fichiers", "section"))
                    for f in L:
                        b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
                        bx = boite(False, 12); bx.append(gicon_image(apps.icone_fichier(f), 24))
                        v = boite(True, 0); v.append(label(os.path.basename(f))); v.append(label(os.path.dirname(f).replace(maison, "~"), "attenue", "petit", ellipsize=True)); bx.append(v)
                        b.set_child(bx); b.connect("clicked", lambda _b, f=f: (self.shell.fermer(), apps.ouvrir_fichier(f))); zone.append(self.avec_apercu(b, f))
                    return False
                GLib.idle_add(afficher)
            threading.Thread(target=chercher_f, daemon=True).start()
        if mode != "tout":
            if self.res.get_first_child() is None: self.res.append(label("Aucun résultat.", "attenue"))
            self.vue("res"); return
        self.res.append(label("Web et assistant", "section"))
        brut0 = self.recherche.get_text().strip()
        self.res.append(bouton("Demander à GUSTAVE : « %s »" % brut0, "sparkles", "ligne", "plat", taille=18,
                               rappel=lambda: (self.shell.fermer(), S.detacher(["xiii-gustave", "fenetre", "--demander", brut0]))))
        brut = self.recherche.get_text().strip()
        self.res.append(bouton("Rechercher « %s » sur le Web" % brut, "globe", "ligne", "plat", taille=18,
                               rappel=lambda: (self.shell.fermer(), S.detacher(["xdg-open", "https://duckduckgo.com/?q=" + GLib.uri_escape_string(brut, None, False)]))))
        if not self._premier:
            self._premier = lambda: (self.shell.fermer(), S.detacher(["xdg-open", "https://duckduckgo.com/?q=" + GLib.uri_escape_string(brut, None, False)]))
        self.vue("res")

    def _rebond(self, *_):
        """Recherche lancée 90 ms après la dernière touche (pas à chaque lettre)."""
        if getattr(self, "_rb", None): GLib.source_remove(self._rb)
        self._rb = GLib.timeout_add(90, lambda: (setattr(self, "_rb", None), self.chercher(), False)[2])

    def valider(self, *_):
        if getattr(self, "_rb", None): GLib.source_remove(self._rb); self._rb = None; self.chercher()
        if self.recherche.get_text().strip() and getattr(self, "_premier", None):
            self._premier()
