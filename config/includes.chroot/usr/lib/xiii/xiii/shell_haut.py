# OS XIII — le bureau : la barre du haut : modes, projets, icônes d'état, concentration, météo, profils.
# Application développée par Matthieu Lamotte.
import json
from . import shell_commun as COM
from .shell_commun import *

class Haut:
    # ============================================================== barre du haut
    def construire_haut(self):
        for k in ("wifi", "bluetooth", "son", "batterie", "centre", "alim"): self.boutons_panneaux.pop(k, None)
        cb = Gtk.CenterBox(); cb.add_css_class("haut"); cb.set_size_request(-1, HH)
        g = boite(False, 4, margin_start=8)
        # secteur 1 : accueil · logo · projet (comme la barre du haut de la suite : 🏠 · logo · document)
        g.append(self.bouton_survol("house", "Démarrer", lambda: self.basculer("demarrer"),
                                   [("layout-grid", "Toutes les applications", lambda: self.basculer("demarrer-toutes")),
                                    ("settings", "Réglages du menu Démarrer", lambda: self.parametres("demarrer"))]))
        lg = Gtk.Button(); lg.add_css_class("hb"); lg.set_child(label("XIII", "haut-logo")); lg.set_tooltip_text("À propos d'OS XIII")
        lg.connect("clicked", lambda *_: self.parametres("apropos"))
        clic_droit(lg, lambda: popover_menu(lg, [("info", "À propos d'OS XIII", lambda: self.parametres("apropos")), ("refresh-cw", "Mises à jour", lambda: self.parametres("maj")),
                                                 ("gauge", "Santé du PC", lambda: S.detacher(["xiii-bilan", "--sante"]))]))
        g.append(lg)
        self.b_projet = Gtk.Button(); self.b_projet.add_css_class("hb"); self.b_projet.set_tooltip_text("Projet XIII actif")
        pj = boite(False, 6); pj.append(self.puce_projet()); pj.append(label(self.cfg.get("projet_actif") or "Choisir un projet", "accent" if self.cfg.get("projet_actif") else "attenue", "petit", "gras")); self.b_projet.set_child(pj)
        self.b_projet.connect("clicked", lambda *_: self.menu_projets())
        clic_droit(self.b_projet, self.menu_projets)
        g.append(self.b_projet)
        self.l_titre = label("", "haut-titre", ellipsize=True, largeur=60, margin_start=8); g.append(self.l_titre)
        cb.set_start_widget(g)
        centre = boite(False, 10)
        centre.append(self.selecteur_modes())
        pr = profils.courant(self.cfg)
        self.l_tournage = Gtk.Button(); self.l_tournage.add_css_class("hb"); self.l_tournage.set_tooltip_text("Profil de travail — clic : changer")
        lt = boite(False, 6); lt.append(ico(pr[2], 14, "c")); lt.append(label("Profil " + pr[1], "accent", "petit", "gras")); self.l_tournage.set_child(lt)
        self.l_tournage.connect("clicked", lambda *_: self.menu_profils(self.l_tournage))
        clic_droit(self.l_tournage, lambda: self.parametres("profils"))
        centre.append(self.l_tournage)
        self.l_tc = label("", "timecode"); centre.append(self.l_tc)
        cb.set_center_widget(centre)
        d = boite(False, 2, margin_end=8)
        # secteur 2 : rechercher · Suite XIII · fichiers · Claude (libellés au survol, comme dans la suite)
        outils = boite(False, 2)
        self.haut_applis = boite(False, 2, valign=Gtk.Align.CENTER); outils.append(self.haut_applis)     # applis ouvertes (option)
        outils.append(self.bouton_survol("search", "Rechercher", lambda: self.basculer("demarrer-recherche"),
                                         [("search", "Rechercher (Super + Espace)", lambda: self.basculer("demarrer-recherche")), ("sparkles", "Demander à l'IA", lambda: S.detacher("xiii-ia"))]))
        outils.append(self.bouton_survol("layout-grid", "Suite XIII", lambda: S.detacher(["xiii-suite"]),
                                         [("folder-kanban", "DOSSIER du projet", lambda: S.detacher(["xiii-suite", "dossier"])), ("settings", "Réglages de la Suite XIII", lambda: self.parametres("suite"))]))
        # performances (à la place de Fichiers, déjà dans la barre des tâches) : panneau façon Centre de contrôle
        bp = self.bouton_survol("activity", "Performances", lambda: self.basculer("perf"),
                                [("list", "Gestionnaire des tâches (Ctrl + Maj + Échap)", lambda: S.detacher("xiii-taches")), ("sparkles", "Libérer de la mémoire", lambda: self.liberer_memoire())])
        self.boutons_panneaux.setdefault("perf", []).append(bp); outils.append(bp)
        # IA en cours (pastille au trait, comme la suite) : volet IA XIII · assistant de synthèse · téléphone
        self.b_ia = Gtk.Button(); self.b_ia.add_css_class("hb"); self.maj_bouton_ia()
        self.b_ia.connect("clicked", lambda *_: ia_basculer()); clic_droit(self.b_ia, lambda: self.menu_ia(self.b_ia)); outils.append(self.b_ia)
        self.b_dl = Gtk.Button(); self.b_dl.add_css_class("hb"); self.b_dl.set_visible(False)
        self.b_dl.connect("clicked", lambda *_: S.detacher("xiii-logiciels")); outils.append(self.b_dl)
        outils.append(self.bouton_survol("audio-lines", "Synthèse", lambda: S.detacher("xiii-synthese"), lambda: [("sparkles", "Choisir l'IA", lambda: self.menu_ia(self.b_ia))]))
        outils.append(self.bouton_survol("smartphone", "Téléphone", lambda: S.detacher("xiii-phonebox"),
                                         [("share-2", "Envoyer des fichiers (LocalSend, Transferts)", lambda: S.detacher("xiii-transferts")), ("bluetooth", "Bluetooth", lambda: self.parametres("bluetooth"))]))
        d.append(outils)
        if theme.palette(self.cfg).get("studio"):      # Studio : barre du haut allégée (Suite, performances, synthèse et téléphone restent au menu Démarrer et au clic droit de l'IA)
            enf = []; c_ = outils.get_first_child()
            while c_: enf.append(c_); c_ = c_.get_next_sibling()
            for k_ in (2, 3, 6, 7):         # Suite XIII, Performances, Synthèse, Téléphone
                if k_ < len(enf): enf[k_].set_visible(False)
        etat = boite(False, 2); etat.add_css_class("haut-secteur"); d.append(etat); self.haut_etat = etat
        def hb(nom, page, tip):
            b = Gtk.Button(); b.add_css_class("hb"); b.set_tooltip_text(tip + " — clic droit : paramètres")
            b.connect("clicked", lambda *_: self.basculer(nom)); clic_droit(b, lambda: self.parametres(page))
            self.boutons_panneaux.setdefault(nom, []).append(b); etat.append(b); return b
        self.h_dnd = ico("bell-off", 16, "d"); etat.append(self.h_dnd)
        self.h_conc = Gtk.Button(); self.h_conc.add_css_class("hb"); self.h_conc.set_visible(False); etat.append(self.h_conc)
        self.h_conc.connect("clicked", lambda b: self.menu_concentration(b)); clic_droit(self.h_conc, lambda: self.parametres("notifications"))
        self.h_wifi = hb("wifi", "reseau", "Réseau"); self.h_bt = hb("bluetooth", "bluetooth", "Bluetooth")
        self.h_son = hb("son", "son", "Son"); self.h_bat = hb("batterie", "alimentation", "Énergie")
        self.h_centre = hb("centre", "accueil", "Centre de contrôle"); self.h_centre.set_child(ico("sliders-horizontal", 16))
        # secteur 3 : pastille du nom (comme la suite) et session
        fin = boite(False, 4); fin.add_css_class("haut-secteur"); d.append(fin)
        u = pwd.getpwuid(os.getuid()); nomu = (u.pw_gecos.split(",")[0] or u.pw_name).strip()
        pn = Gtk.Button(); pn.add_css_class("hb"); pn.set_tooltip_text("Votre compte")
        pb = boite(False, 0); pb.add_css_class("pastille-nom"); pb.append(label(nomu.split()[0][:14] if nomu else "Moi")); pn.set_child(pb)
        pn.connect("clicked", lambda pn: popover_menu(pn, [("user", "Votre compte", lambda: self.parametres("compte")), ("palette", "Thème et couleurs", lambda: self.parametres("theme")),
                                                          ("clapperboard", "Profil de travail", lambda: self.menu_profils(pn)), None, ("lock", "Verrouiller", lambda: S.detacher("xiii-verrou"))]))
        clic_droit(pn, lambda: self.parametres("compte"))
        fin.append(pn)
        self.h_alim = Gtk.Button(); self.h_alim.add_css_class("hb"); self.h_alim.set_tooltip_text("Session — clic droit : paramètres")
        self.h_alim.connect("clicked", lambda *_: self.basculer("alim")); clic_droit(self.h_alim, lambda: self.parametres("alimentation"))
        self.boutons_panneaux.setdefault("alim", []).append(self.h_alim); self.h_alim.set_child(ico("power", 16, "c")); fin.append(self.h_alim)
        cb.set_end_widget(d); self.zone_haut = d
        self.haut.set_child(cb)
        self.disposer_haut()

    def disposer_haut(self):
        """Façon Windows 11 : pas de barre en haut (Wi-Fi, son, batterie dans la barre des tâches).
        Façon macOS : barre des menus (menu système, appli active, Fichier, Édition…, état, Spotlight, heure)."""
        im = self.imit(); self.menus_mac = None
        if im == "onze": IB.haut_onze(self)
        elif im == "macos":
            self.menus_mac = IB.MenusMac(self); self.menus_mac.construire()
        else:
            self.haut.set_visible(True)

    def selecteur_modes(self):
        """Modes d'utilisation (en haut au centre) : icônes, libellé du mode actif."""
        from .modes import MODES
        self.sel_mode = boite(False, 2, "sel-mode"); self.remplir_selecteur()
        return self.sel_mode

    def remplir_selecteur(self):
        """Menu déroulant des modes, au style de la Suite XIII : pastille du mode actif + flèche, liste au clic."""
        from .modes import MODES, PAR_CLE
        sel = self.sel_mode; vider(sel)
        cur = self.cfg.get("mode_bureau", "classique"); _, nom, ic, desc, _p = PAR_CLE.get(cur, MODES[0])
        b = Gtk.Button(); b.add_css_class("plat"); b.add_css_class("actif"); b.set_tooltip_text("Mode d'utilisation — " + desc)
        bx = boite(False, 6); bx.append(ico(ic, 14, "c")); bx.append(label(nom, "petit", "gras", "accent")); bx.append(ico("chevron-down", 12, "d")); b.set_child(bx)
        def ouvrir(_b):
            pop = Gtk.Popover(has_arrow=False); pop.set_parent(b); pop.set_position(Gtk.PositionType.BOTTOM); pop.add_css_class("menu-modes")
            v = boite(True, 2, margin_top=8, margin_bottom=8, margin_start=8, margin_end=8); v.set_size_request(340, -1)
            v.append(label("Mode d'utilisation", "section", margin_start=8))
            from . import metiers
            for k, n, i2, d, _pp in metiers.modes(self.cfg):
                it = Gtk.Button(); it.add_css_class("ligne"); it.add_css_class("plat")
                if k == cur: it.add_css_class("mode-actif")
                r = boite(False, 12); r.append(ico(i2, 20, "c" if k == cur else "t"))
                col = boite(True, 0, hexpand=True); col.append(label(n, "gras")); col.append(label(d, "petit", "attenue", wrap=True, largeur=36)); r.append(col)
                if k == cur: r.append(ico("check", 16, "c"))
                it.set_child(r); it.connect("clicked", lambda _x, k=k: (pop.popdown(), config.modifier(mode_bureau=k))); v.append(it)
            # plusieurs écrans : le mode de chacun des autres écrans
            sec = self.ecrans.secondaires() if getattr(self, "ecrans", None) else []
            if sec:
                from .ecrans import nom as nom_ecran, description
                v.append(Gtk.Separator(margin_top=8, margin_bottom=4))
                v.append(label("Mode de l'écran principal ci-dessus · autres écrans :", "section", margin_start=8))
                modes_e = dict(self.cfg.get("modes_ecrans") or {})
                for i, m in enumerate(sec):
                    n_ = nom_ecran(m)
                    r = boite(False, 10, margin_start=8, margin_end=4); r.append(ico("monitor", 16, "t"))
                    r.append(label("Écran %d · %s" % (i + 2, description(m)), "petit", hexpand=True, ellipsize=True, largeur=24))
                    dd = Gtk.DropDown.new_from_strings([x[1] for x in MODES]); cles = [x[0] for x in MODES]
                    dd.set_selected(cles.index(modes_e.get(n_, "classique")) if modes_e.get(n_, "classique") in cles else 0)
                    def chg(d_, _p, n_=n_, cles=cles):
                        me = dict(self.cfg.get("modes_ecrans") or {}); me[n_] = cles[d_.get_selected()]; config.modifier(modes_ecrans=me)
                    dd.connect("notify::selected", chg); r.append(dd); v.append(r)
            pop.set_child(v); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup()
        b.connect("clicked", ouvrir); clic_droit_w(b, ouvrir); sel.append(b)

    def appliquer_mode(self, k, premier=False):
        from .modes import PAR_CLE
        k = k if k in PAR_CLE else "classique"
        self.vue_mode.appliquer(k)
        if (self.cfg.get("accent_modes") or {}) and not premier:          # accent par mode : le thème suit le mode
            theme.appliquer_systeme(self.cfg); self.p = theme.palette(self.cfg); self.css.load_from_string(theme.css_shell(self.cfg))
        self.visibilite_barre(k)
        self.bureau.w.set_visible(k == "classique" and bool(self.cfg.get("icones_bureau", True) or self.cfg.get("widgets_bureau")))
        prof = PAR_CLE[k][4]
        avant = getattr(self, "_mode_prec", None); self._mode_prec = k
        if not premier and avant != k:
            # le profil suit le mode : Tournage (Fiction, Multicam), Jeu (Gaming), retour à Normal en quittant ces modes
            if prof: config.modifier(profil=prof)
            elif avant and PAR_CLE.get(avant, (0, 0, 0, 0, None))[4]: config.modifier(profil="normal", mode_tournage=False)
        if k in ("fiction", "multicam") and not self.cfg.get("timecode"): config.modifier(_histo=False, timecode=True)
        if k == "gaming" and (not premier or avant is None): S.detacher("xiii-console")      # l'interface console plein écran
        if avant == "gaming" and k != "gaming": S.detacher(["pkill", "-f", "from xiii.console import"])   # on quitte Gaming : la console plein écran se ferme

    def maj_haut_applis(self, fen=None):
        """Option : petites icônes des applis ouvertes dans la barre du haut, à gauche de Rechercher (clic = réduire / rouvrir)."""
        z = getattr(self, "haut_applis", None)
        if z is None: return
        vider(z)
        if not self.cfg.get("haut_applis", False): return
        fen = fen if fen is not None else (self.fenetres.liste() if self.fenetres and self.fenetres.ok else [])
        for f in fen[:14]:
            a = apps.pour_fenetre(f.app_id)
            b = Gtk.Button(); b.add_css_class("hb"); b.add_css_class("haut-appli")
            if f.active: b.add_css_class("actif")
            if f.reduite: b.add_css_class("reduite")
            b.set_child(gicon_image(a.get_icon(), 16) if a else ico("app-window", 16))
            b.set_tooltip_text((f.titre or (a.get_display_name() if a else f.app_id or "")) + (" (réduite)" if f.reduite else ""))
            b.connect("clicked", lambda *_x, f=f: self.fenetres.clic(f))
            # clic droit, comme la barre des tâches : rouvrir / réduire, agrandir, fermer
            clic_droit_w(b, lambda w, f=f, a=a: popover_menu(w, [("app-window", "Afficher", lambda: self.fenetres.activer(f)),
                ("minus", "Réduire", lambda: self.fenetres.reduire(f)), ("maximize-2", "Agrandir", lambda: self.fenetres.agrandir(f))]
                + ([("plus", "Nouvelle fenêtre", lambda: apps.lancer(a))] if a else []) + [None, ("x", "Fermer la fenêtre", lambda: self.fenetres.fermer(f))]))
            z.append(b)
        if fen: z.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL, margin_start=4, margin_end=4))

    def puce_projet(self):
        """Rond à la couleur du projet, la même que sur les barres de titre ; un dossier s'il n'y a pas de projet."""
        from . import projets
        p = self.cfg.get("projet_actif"); return ico("circle-small" if not p else "folder-kanban", 14, projets.couleur(p, self.cfg) if p else "c")

    def menu_projets(self):
        """Sélecteur de projet (en haut à gauche, comme la suite) : changer, créer, ajouter depuis un fichier .xiii."""
        from . import projets
        pop = Gtk.Popover(has_arrow=False); pop.set_parent(self.b_projet); pop.set_position(Gtk.PositionType.BOTTOM)
        v = boite(True, 4, margin_top=8, margin_bottom=8, margin_start=8, margin_end=8); v.set_size_request(300, -1)
        cur = self.cfg.get("projet_actif", "")
        v.append(label("Projets", "section"))
        if cur and projets.resume(cur):      # fiche remplie dans la Suite XIII (DOSSIER, CALL SHEETO…)
            v.append(label(projets.resume(cur), "petit", "attenue", wrap=True, xalign=0))
        for p in projets.liste()[:12]:
            b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat")
            bx = boite(False, 8); bx.append(ico("check" if p == cur else "folder", 16, "c" if p == cur else "d")); bx.append(label(p, "gras" if p == cur else "", hexpand=True, ellipsize=True)); b.set_child(bx)
            b.connect("clicked", lambda _b, p=p: (pop.popdown(), projets.activer(p))); v.append(b)
        if cur:
            v.append(label("Couleur de « %s »" % cur, "section")); r = boite(False, 6, margin_start=8, margin_bottom=6); v.append(r); c0 = projets.couleur(cur, self.cfg)
            for n, h in projets.COULEURS:
                b = Gtk.Button(tooltip_text=n); b.add_css_class("plat"); b.set_child(ico("circle-check" if h == c0 else "circle", 18, h)); b.update_property([Gtk.AccessibleProperty.LABEL], [n])
                b.connect("clicked", lambda _b, h=h: (pop.popdown(), config.modifier(couleurs_projets=dict(self.cfg.get("couleurs_projets") or {}, **{cur: h})))); r.append(b)
        e = Gtk.Entry(placeholder_text="Nouveau projet…"); e.set_icon_from_paintable(Gtk.EntryIconPosition.PRIMARY, theme.icone("plus", 14, ACC["d"]))
        e.connect("activate", lambda w: (pop.popdown(), projets.activer(w.get_text())) if w.get_text().strip() else None); v.append(e)
        def depuis_fichier():
            pop.popdown()
            d = Gtk.FileDialog(title="Ajouter un projet depuis un fichier .xiii")
            # extensions sans tenir compte des majuscules (.xiii, .XIII, .Xiii.json…)
            ff = Gtk.FileFilter(); ff.set_name("Fichiers XIII (.xiii, .xiii.json)"); [ff.add_suffix(x) for x in ("xiii", "json")]
            tout = Gtk.FileFilter(); tout.set_name("Tous les fichiers"); tout.add_pattern("*")
            st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); st.append(tout); d.set_filters(st); d.set_default_filter(ff)
            def fini(dlg, res):
                try: g = dlg.open_finish(res)
                except GLib.Error: return          # fenêtre fermée sans choisir
                f = g.get_path() if g else None
                if not f: return
                def fait(n):
                    if isinstance(n, Exception):
                        S.detacher(["notify-send", "-a", "Projet XIII", "-i", "dialog-error", "Import impossible", str(n)]); return
                    S.detacher(["notify-send", "-a", "Projet XIII", "-i", "folder", "Projet « %s » importé et activé" % n,
                                "Le fichier est rangé dans 03_Documents" + (" ; la Suite XIII restaure toutes ses données." if f.lower().endswith(".xiii") else ".")])
                S.en_fond(projets.importer, fait, f)
            d.open(None, None, fini)
        v.append(bouton("Ajouter depuis un fichier .xiii…", "file-plus", "ligne", "plat", taille=16, rappel=depuis_fichier))
        if cur:
            v.append(Gtk.Separator())
            v.append(bouton("Ouvrir le dossier du projet", "folder-open", "ligne", "plat", taille=16, rappel=lambda: (pop.popdown(), S.detacher(["thunar", os.path.join(projets.BASE, cur)]))))
            v.append(bouton("Widgets du projet", "layout-dashboard", "ligne", "plat", taille=16, rappel=lambda: (pop.popdown(), self.basculer("widgets"))))
            v.append(bouton("Fiche du projet dans la Suite (DOSSIER)", "folder-kanban", "ligne", "plat", taille=16, rappel=lambda: (pop.popdown(), S.detacher(["xiii-suite", "dossier"]))))
        v.append(bouton("Gérer les projets", "settings", "ligne", "plat", taille=16, rappel=lambda: (pop.popdown(), self.parametres("projet"))))
        pop.set_child(v); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup()

    def verifier_maj_xiii(self):
        """Une fois par jour : nouvelle version d'OS XIII sur GitHub ? (notification, une seule fois par version)"""
        if not self.cfg.get("maj_auto", True) or S.DEMO: return True
        from . import maj
        def fin(r):
            if isinstance(r, dict) and r.get("dispo") and r.get("distant") != self.cfg.get("maj_vue"):
                config.modifier(_histo=False, maj_vue=r["distant"])
                S.detacher(["notify-send", "-a", "OS XIII", "-i", "software-update-available", "Nouvelle version d'OS XIII",
                            "%d nouveauté(s) — Paramètres › Mises à jour" % len(r.get("nouveautes", []))])
        S.en_fond(maj.verifier, fin)
        return True

    def maj_bouton_ia(self):
        from .ia_base import pastille, PAR_CLE
        k = self.cfg.get("ia", "claude"); k = k if k in PAR_CLE else "claude"
        self.b_ia.set_child(pastille(k, 18))
        self.b_ia.set_tooltip_text("%s — clic : volet IA (Super + J) · clic droit : changer d'IA" % PAR_CLE[k][1])
        if getattr(self, "_mv_ia", None) and self._mv_ia.get_widget() is self.b_ia: self.b_ia.remove_controller(self._mv_ia); self._mv_ia = None

    def menu_ia(self, ancre):
        from .ia_base import IAS
        popover_menu(ancre, [("sparkles", n + ("  ✓" if self.cfg.get("ia", "claude") == k else ""), lambda k=k: (config.modifier(_histo=False, ia=k), S.detacher(["xiii-ia", "--montrer"])))
                             for k, n, *_ in IAS] + [None, ("app-window", "Claude Desktop (application)", lambda: S.detacher("claude-desktop"))])

    def bouton_survol(self, icone, texte, rappel, droit=None):
        """Bouton icône dont le libellé glisse au survol (barre du haut de la suite). droit : [(icône, texte, action)] du clic droit."""
        b = Gtk.Button(); b.add_css_class("hb"); b.set_tooltip_text(texte + (" — clic droit : plus d'options" if droit else ""))
        if droit: clic_droit_w(b, lambda w: popover_menu(w, droit() if callable(droit) else droit))
        b.set_child(ico(icone, 16))      # le nom s'affiche en bulle sous l'icône (la barre ne s'allonge plus au survol)
        b.connect("clicked", lambda *_: rappel())
        return b

    def maj_titre(self):
        f = self.fenetres.active() if self.fenetres and self.fenetres.ok else None
        t = f.titre if (f and self.cfg["haut_titre"]) else ""
        if t != self.l_titre.get_text(): self.l_titre.set_text(t)
        if getattr(self, "menus_mac", None): self.menus_mac.maj_appli()

    def icones_bientot(self):
        if self._icones_src: GLib.source_remove(self._icones_src)
        def go():
            self._icones_src = 0; self.maj_icones(); return False
        self._icones_src = GLib.timeout_add(700, go)

    def maj_icones_periodique(self):
        # mode léger : réseau, son et batterie relus toutes les 18 s au lieu de 6 (moins de processeur sur un vieux PC)
        self._n_ic = (getattr(self, "_n_ic", 0) + 1) % 3
        if self.cfg.get("vieux_pc") and self._n_ic: return True
        return self.maj_icones()

    def maj_icones(self):
        S.en_fond(lambda: (S.etat_reseau(), S.wifi_actif(), S.bt_present(), S.bt_actif(), S.bt_appareils() if S.bt_actif() else [],
                           S.volume(), S.batterie()), self._rendu_icones)
        return True

    def _rendu_icones(self, r):
        if isinstance(r, Exception): return
        et, wifi, btp, bt, btd, (vol, muet), bat = r
        style = self.cfg.get("indic_style", "icone")
        # vieux PC : rien n'est redessiné si rien n'a changé depuis le dernier passage
        cle = repr((r, style, self.cfg.get("notif_petites", True), self.cfg["haut_pourcentage"], self.cfg["ne_pas_deranger"], getattr(self, "dnd_auto", None), profils.courant(self.cfg)[0]))
        if cle == getattr(self, "_icones_cle", None): return
        self._icones_cle = cle
        def met(b, icone, texte=None, role="t", valeur=None):
            """valeur 0..1 (signal, volume, charge) : dessinée selon le style choisi (Paramètres › Barre du haut)."""
            if self.imit() and role == "c": role = "t"        # Windows 11 / macOS : icônes d'état monochromes
            bx = boite(False, 5, valign=Gtk.Align.CENTER)
            if valeur is not None and style == "rond":
                bx.append(jauge_ronde(valeur, ico(icone, 11, role)))
            elif valeur is not None and style == "minimal":
                bx.append(label("%d%%" % round(valeur * 100), "petit", "gras"))
            else:
                bx.append(ico(icone, 14 if self.cfg.get("notif_petites", True) else 16, role))
                if valeur is not None and style == "barre":
                    pb = Gtk.ProgressBar(fraction=valeur, valign=Gtk.Align.CENTER); pb.add_css_class("indic-barre"); pb.set_size_request(24, -1); bx.append(pb)
                elif valeur is not None and style == "pourcentage" and not texte:
                    texte = "%d%%" % round(valeur * 100)
            if texte and not (valeur is not None and style in ("rond", "minimal", "barre")): bx.append(label(texte))
            b.set_child(bx)
        if et["avion"]: met(self.h_wifi, "plane", role="c")
        elif et["type"] == "ethernet": met(self.h_wifi, "ethernet-port")
        elif et["type"] == "wifi": met(self.h_wifi, icone_wifi(et["signal"]), valeur=et["signal"] / 100)
        else: met(self.h_wifi, "wifi-off" if not wifi else "wifi-zero", role="d")
        self.h_bt.set_visible(btp)
        met(self.h_bt, "bluetooth-connected" if any(d["connecte"] for d in btd) else ("bluetooth" if bt else "bluetooth-off"), role="t" if bt else "d")
        met(self.h_son, icone_volume(vol, muet), "%d%%" % vol if not muet else None, valeur=None if muet else vol / 100)
        self.h_bat.set_visible(True)
        met(self.h_bat, icone_batterie(bat), ("%d%%" % bat["pct"]) if (bat and self.cfg["haut_pourcentage"]) else None,
            role="c" if bat and bat["pct"] < 15 and not bat["charge"] else "t", valeur=bat["pct"] / 100 if bat else None)
        self.h_dnd.set_visible(self.cfg["ne_pas_deranger"] or bool(getattr(self, "dnd_auto", None)))
        self.maj_icone_concentration()
        if getattr(self, "dnd_auto", None): self.h_dnd.set_tooltip_text("Ne pas déranger automatique : " + self.dnd_auto)
        self.l_tournage.set_visible(profils.courant(self.cfg)[0] != "normal")

    def surveiller_batterie(self):
        """Sur batterie : profil Économie ; sur secteur : retour au profil choisi (Paramètres › Alimentation)."""
        def change(*_a):
            try:
                v = self._upower.get_cached_property("OnBattery")
                sur_batt = bool(v.unpack()) if v is not None else False
            except Exception: return
            if not self.cfg.get("energie_auto", True) or self.cfg.get("profil", "normal") not in ("normal", "voyage"): return
            if sur_batt == getattr(self, "_sur_batt", None): return
            premier = getattr(self, "_sur_batt", None) is None; self._sur_batt = sur_batt
            S.en_fond(S.regler_profil, None, "power-saver" if sur_batt else "balanced")
            if self.cfg.get("frequence_dynamique", True): S.en_fond(S.frequence_dynamique, None, sur_batt)     # 60 Hz sur batterie
            if not premier: S.detacher(["notify-send", "-a", "OS XIII", "-i", "battery", "Économie d'énergie" if sur_batt else "Sur secteur",
                                       "Sur batterie : performances réduites pour durer plus longtemps." if sur_batt else "Performances normales rétablies."])
        try:
            self._upower = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None, "org.freedesktop.UPower", "/org/freedesktop/UPower", "org.freedesktop.UPower", None)
            self._upower.connect("g-properties-changed", change); change()
        except Exception as e:
            print("batterie : UPower indisponible", e)

    def surveiller_reseau(self):
        """Retour sur un réseau : les NAS et clouds enregistrés se remontent tout seuls, Envoyer à proximité se présente aux appareils proches."""
        self._reseau_src = 0; self._reseau_etat = None
        mon = Gio.NetworkMonitor.get_default()
        def agir():
            self._reseau_src = 0
            if S.DEMO: return False
            S.detacher(["xiii-lecteurs", "--monter-tout", "--reseau"]); S.detacher(["xiii-lecteurs", "--synchroniser"])
            if self.cfg.get("envoi_actif", True): S.detacher(["xiii-envoi", "--recevoir"])     # sans effet s'il tourne déjà (port pris)
            return False
        def change(m, dispo):
            sig = (dispo, S.out(["ip", "-4", "-o", "route", "show", "default"])[:200] if not S.DEMO else "")
            if sig == self._reseau_etat: return
            self._reseau_etat = sig
            if dispo:
                if self._reseau_src: GLib.source_remove(self._reseau_src)
                self._reseau_src = GLib.timeout_add_seconds(6, agir)      # laisser l'adresse IP et le DNS s'installer
        mon.connect("network-changed", change)
        self._reseau_etat = (mon.get_network_available(), "")

    # ============================================================== modes de concentration
    def regler_concentration(self, cle, duree_min=0):
        kw = dict(concentration=cle, concentration_fin=(time.time() + 60 * duree_min) if (cle and duree_min) else 0)
        a = CONC.actif(self.cfg)
        if cle is None and a and a[1] == "horaires":        # couper un mode programmé : il se tait jusqu'à la fin de sa plage
            kw["concentration_saute"] = sorted(set((self.cfg.get("concentration_saute") or []) + [a[0]]))
        config.modifier(_histo=False, **kw); self.cfg.update(kw); self.maj_concentration()

    def session_concentration(self, minutes):
        """Session de concentration (Windows 11) : mode Travail pendant N minutes, minuteur dans l'Île, son à la fin."""
        self.regler_concentration(self.cfg.get("concentration_session_mode", "travail"), minutes)
        if hasattr(self, "ile") and self.cfg.get("ile_minuteur", True):
            self.ile.minuteur_zero(); self.ile.minuteur_ajouter(60 * minutes)

    def maj_concentration(self, n=None):
        c = self.cfg
        if c.get("concentration") and c.get("concentration_fin") and time.time() >= c["concentration_fin"]:
            config.modifier(_histo=False, concentration=None, concentration_fin=0)
            from . import sons; sons.jouer("complete", c, force=True)
            S.detacher(["notify-send", "-a", "OS XIII", "-i", "focus", "-u", "critical", "Session de concentration terminée", "Bravo ! Faites une pause de 5 minutes."])
        sa = [k for k in (c.get("concentration_saute") or []) if CONC.dans_horaires(CONC.reglages(c, k).get("horaires", {}), n or datetime.datetime.now())]
        if sa != (c.get("concentration_saute") or []): config.modifier(_histo=False, concentration_saute=sa)
        a = CONC.actif(self.cfg)
        k = a[0] if a else None
        if k != getattr(self, "_conc_avant", "?"):
            if getattr(self, "_conc_avant", "?") != "?":
                S.detacher(["notify-send", "-a", "OS XIII", "-i", "focus", "-h", "string:x-canonical-private-synchronous:concentration", "-t", "3000",
                            ("Concentration : " + CONC.nom(k)) if k else "Concentration désactivée", CONC.PAR_CLE[k][3] if k else "Toutes les notifications s'affichent à nouveau"])
            av = getattr(self, "_conc_avant", None); self._conc_avant = k
            nuit = (CONC.reglages(c, k).get("nuit") if k else False)
            if nuit and not c.get("lumiere_nocturne"): config.modifier(_histo=False, lumiere_nocturne=True, conc_nuit=True)
            elif not nuit and c.get("conc_nuit"): config.modifier(_histo=False, lumiere_nocturne=False, conc_nuit=False)
        self.maj_icone_concentration()

    def maj_icone_concentration(self):
        if not hasattr(self, "h_conc"): return
        a = CONC.actif(self.cfg)
        self.h_conc.set_visible(bool(a))
        if a:
            self.h_conc.set_child(ico(CONC.icone(a[0]), 16, "c")); self.h_conc.set_tooltip_text("Concentration : %s (%s) — clic : changer" % (CONC.nom(a[0]), a[1]))

    def menu_concentration(self, parent):
        a = CONC.actif(self.cfg); k = a[0] if a else None
        items = [(ic, ("● " if k == c else "") + nm + " — " + desc, (lambda c=c: self.regler_concentration(c))) for c, nm, ic, desc, _ in CONC.MODES]
        items += [None] + [("timer", "Session de concentration : %d min" % m, (lambda m=m: self.session_concentration(m))) for m in (25, 50, 90)]
        if k: items += [None, ("bell", "Désactiver la concentration", lambda: self.regler_concentration(None))]
        items += [("settings", "Régler les modes de concentration", lambda: self.parametres("notifications"))]
        popover_menu(parent, items)

    def maj_enregistrement(self):
        f = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-enregistrement")
        try: t0, *mode = open(f).read().split()
        except Exception: t0 = None
        b = getattr(self, "h_rec", None)
        if b is None: return True
        if not t0:
            if b.get_visible(): b.set_visible(False)
            return True
        d = max(0, int(time.time() - int(t0)) - 1)
        bx = boite(False, 6, valign=Gtk.Align.CENTER); pt = Gtk.Box(valign=Gtk.Align.CENTER); pt.add_css_class("rec-point"); bx.append(pt)
        bx.append(label("%s%02d:%02d" % ("GIF " if "gif" in mode else "", d // 60, d % 60), "petit", "gras")); b.set_child(bx); b.set_visible(True)
        return True

    def maj_minuteur(self):
        """Le minuteur qui finit le premier (Horloge XIII), à côté de l'heure ; clic : ouvrir l'Horloge."""
        b = getattr(self, "h_minuteur", None)
        if b is None: return True
        try: L = [m for m in json.load(open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-minuteurs.json"))) if m["fin"] > time.time()]
        except (OSError, ValueError, KeyError, TypeError): L = []
        if not L:
            if b.get_visible(): b.set_visible(False)
            return True
        m = min(L, key=lambda m: m["fin"]); s = int(m["fin"] - time.time() + .999); t = "%d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60) if s >= 3600 else "%02d:%02d" % (s // 60, s % 60)
        if not b.get_visible(): bx = boite(False, 6, valign=Gtk.Align.CENTER); bx.append(ico("timer", 14)); b._l = label("", "petit", "gras", "chiffre"); bx.append(b._l); b.set_child(bx); b.set_visible(True)
        b._l.set_text(t); b.set_tooltip_text("%s%s" % (m["nom"], " · %d minuteurs" % len(L) if len(L) > 1 else "")); return True

    def surveiller_dnd(self):
        """Ne pas déranger automatique (Paramètres › Notifications) : une fenêtre en plein écran (film, jeu, présentation),
        ou le micro / la caméra utilisés (visio, enregistrement). Les notifications urgentes passent toujours."""
        c = self.cfg; raison = None
        if not S.DEMO and c.get("dnd_auto", True):
            fen = self.fenetres.liste() if self.fenetres and self.fenetres.ok else []
            from .fenetres import ETAT_PLEIN
            pleins = [f for f in fen if ETAT_PLEIN in f.etats]
            if pleins:
                t = (pleins[0].app_id or "").lower() + " " + (pleins[0].titre or "").lower()
                raison = "présentation en cours" if any(x in t for x in ("impress", "présentation", "presentation", "slides", "keynote")) else "plein écran"
        def poser(r):
            r = r if isinstance(r, str) and r else None
            if r != getattr(self, "dnd_auto", None): self.dnd_auto = r; self.maj_icones()
        # micro et caméra : hors du fil de l'interface (parcourir tous les programmes prend du temps, la barre saccadait toutes les 5 s)
        if not S.DEMO and not raison and c.get("dnd_visio", True): S.en_fond(capteurs_utilises, poser)
        else: poser(raison)
        return True

    # ============================================================== horloge & météo
    def tic(self):
        n = datetime.datetime.now()
        fmt = ("%H:%M" if self.cfg["horloge_24h"] else "%I:%M %p") + (":%S" if self.cfg["haut_secondes"] else "")
        h = n.strftime(fmt)
        if h != self.l_heure.get_text():
            self.l_heure.set_text(h)
            d = n.strftime("%d/%m/%Y") if self.imit() == "onze" else "%d %s %d" % (n.day, MOIS[n.month - 1], n.year)
            z = self.cfg.get("horloge_fuseau2")                  # deuxième fuseau horaire sous l'heure : « New York 08:14 »
            if z:
                try:
                    from zoneinfo import ZoneInfo
                    d = "%s %s" % (z.split("/")[-1].replace("_", " "), datetime.datetime.now(ZoneInfo(z)).strftime("%H:%M" if self.cfg["horloge_24h"] else "%I:%M %p"))
                except Exception: pass
            self.l_date.set_text(d)
        if getattr(self, "menus_mac", None): self.menus_mac.tic()
        if self.fenetres: self.maj_titre()
        if n.minute != getattr(self, "_minute_alarme", None):          # alarmes d'Horloge XIII : la barre veille, appli fermée ou non
            self._minute_alarme = n.minute
            self.maj_concentration(n)
            if n.minute % 15 == 0: self.publier_ecran()
            if getattr(self, "auto", None): self.auto.minute(n)
            if self.cfg.get("gustave_actif", True):                   # tâches programmées de GUSTAVE
                try:
                    from . import programmes
                    for i in programmes.a_lancer(): S.detacher(["xiii-gustave", "tache", i])
                except Exception as e: print("tâches programmées :", e, file=sys.stderr)       # un fichier abîmé ne doit pas arrêter les alarmes
            try:                                                      # rappels de la Boîte XIII, fenêtre fermée ou non
                from . import boite as BT
                BT.veiller()
            except Exception as e: print("rappels de la Boîte :", e, file=sys.stderr)
            if self.cfg.get("fond_dynamique") and n.minute % 5 == 0:
                from . import fonds_dynamiques as FD
                if FD.phase(lat=self.cfg.get("meteo_lat", 48.85), lon=self.cfg.get("meteo_lon", 2.35)) != getattr(self, "_phase_fond", None): self.services()
            try:
                from . import horloge
                for a in horloge.alarmes_dues(n): S.detacher(["xiii-horloge", "--sonner", a.get("nom") or "Alarme"])
            except Exception as e: print("alarmes :", e, file=sys.stderr)
        return True

    def maj_meteo(self):
        if not self.cfg["barre_meteo"]: return True
        S.en_fond(P.meteo, self._rendu_meteo, self.cfg["meteo_lat"], self.cfg["meteo_lon"])
        return True

    def _rendu_meteo(self, m):
        if isinstance(m, Exception) or not m:
            self.b_meteo.set_child(boite(False, 6)); self.b_meteo.get_child().append(ico("cloud-off" if os.path.exists(theme.LUCIDE + "/cloud-off.svg") else "cloud", 20, "d"))
            GLib.timeout_add_seconds(120, lambda: (self.maj_meteo(), False)[1]); return
        self._meteo = m
        if hasattr(self, "bureau") and "meteo" in self.cfg.get("widgets_bureau", []): self.bureau.wb.maj(force=True)
        ic, nom = P.METEO.get(m["code"], ("cloud", ""))
        bx = boite(False, 8, margin_start=4, margin_end=4); bx.append(ico(ic, 22, "c"))
        v = boite(True, 0, valign=Gtk.Align.CENTER); v.append(label("%d°C" % m["t"], "meteo-t"))
        if not getattr(self, "_meteo_compacte", False): v.append(label(nom, "horloge-d", ellipsize=True, largeur=16))
        else: bx.set_orientation(Gtk.Orientation.VERTICAL)
        bx.append(v); self.b_meteo.set_child(bx); self.b_meteo.set_tooltip_text("Widgets (Super + W) · %s, %s" % (self.cfg["meteo_ville"], nom))

    # ============================================================== profils de travail
    def menu_profils(self, parent):
        items = [(ic, ("● " if self.cfg.get("profil", "normal") == k else "") + nom + " — " + desc, (lambda k=k: config.modifier(profil=k, mode_tournage=(k == "tournage"))))
                 for k, nom, ic, desc, _ in profils.PROFILS]
        popover_menu(parent, items + [None, ("settings", "Régler les profils", lambda: self.parametres("profils"))])

    def appliquer_profil(self, k, silencieux=False):
        _, nom, ic, desc, r = profils.PAR_CLE.get(k, profils.PROFILS[0])
        S.en_fond(S.regler_profil, None, r.get("perf", "balanced"))
        kw = dict(ne_pas_deranger=r.get("dnd", False))
        if r.get("nuit") is not None: kw["lumiere_nocturne"] = r["nuit"]
        if any(self.cfg.get(x) != v for x, v in kw.items()): config.modifier(_histo=False, **kw)
        if r.get("jeu") and self.cfg.get("jeu_console") and not silencieux: S.detacher(["steam", "-gamepadui"])
        self.tournage_taches(k in ("tournage", "plateau"))
        if r.get("coupe") and not self.cfg.get("plateau_coupe"):          # on ne rallumera que ce qu'on a coupé
            c = {"wifi": S.wifi_actif(), "bt": S.bt_actif(), "son": not S.volume()[1]}; config.modifier(_histo=False, plateau_coupe=c)
            S.en_fond(lambda: (S.mode_avion(True), c["son"] and S.basculer_muet()))
        elif not r.get("coupe") and self.cfg.get("plateau_coupe"):
            c = self.cfg["plateau_coupe"]; config.modifier(_histo=False, plateau_coupe=None)
            S.en_fond(lambda: (c.get("wifi") and S.sh(["nmcli", "radio", "all", "on"]), c.get("bt") and S.bt_activer(True), c.get("son") and S.volume()[1] and S.basculer_muet()))
        if (k == "tournage") != bool(self.cfg.get("animations_coupees_tournage")):    # animations coupées le temps de la captation
            if k == "tournage" and self.cfg.get("animations", True): config.modifier(_histo=False, animations=False, animations_coupees_tournage=True)
            elif k != "tournage" and self.cfg.get("animations_coupees_tournage"): config.modifier(_histo=False, animations=True, animations_coupees_tournage=False)
        if not silencieux:
            S.detacher(["notify-send", "-a", "OS XIII", "-i", "preferences-system", "Profil " + nom, desc])
