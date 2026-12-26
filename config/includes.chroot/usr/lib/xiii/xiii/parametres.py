# OS XIII — Paramètres (aussi complets que ceux de Windows 11, aux couleurs de la Suite XIII).
# Lancement : xiii-parametres [--page clé]
# Application développée par Matthieu Lamotte.
from .parametres_commun import *
from .pages_systeme import PagesSysteme
from .pages_appareils import PagesAppareils
from .pages_reseau import PagesReseau
from .pages_perso import PagesPerso
from .pages_comptes import PagesComptes
from .pages_suite import PagesSuite

class Parametres(PagesSysteme, PagesAppareils, PagesReseau, PagesPerso, PagesComptes, PagesSuite, Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.Parametres", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.cfg = config.charger(); self.win = None; self.page = "accueil"; self.histo = []; self.avances = set(); self.resultats = []

    def do_command_line(self, cl):
        args = cl.get_arguments()[1:]
        page = "accueil"
        if "--page" in args:
            i = args.index("--page")
            if i + 1 < len(args): page = args[i + 1]
        if page in GUSTAVE:                                            # ses réglages sont dans sa fenêtre
            S.detacher(["xiii-gustave", "reglages"] + ([GUSTAVE[page]] if GUSTAVE[page] else [])); page = "claude"
            if not self.win: return 0
        self.activate(); self.aller(ALIAS.get(page, page))
        return 0

    def do_activate(self):
        if self.win:
            self.win.present(); return
        couleurs(self.cfg)
        self.css = Gtk.CssProvider(); self.css.load_from_string(theme.css_parametres(self.cfg))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 10)
        Gtk.Settings.get_default().set_property("gtk-icon-theme-name", theme.nom_icones(self.cfg))
        w = Gtk.ApplicationWindow(application=self, title="Paramètres", default_width=1180, default_height=780)
        w.add_css_class("parametres"); self.win = w
        corps = boite(False, 0); w.set_child(corps)
        # navigation
        nav = boite(True, 6, "nav"); nav.set_size_request(290, -1)
        nav.set_margin_top(0)
        tete = boite(False, 10, margin_top=16, margin_start=16, margin_end=16)
        tete.append(label("Paramètres", "nav-titre")); nav.append(tete)
        self.carte_compte = Gtk.Button(); self.carte_compte.add_css_class("nav-item"); self.carte_compte.set_margin_start(10); self.carte_compte.set_margin_end(10)
        self.carte_compte.connect("clicked", lambda *_: self.aller("compte")); nav.append(self.carte_compte)
        self.cherche = Gtk.SearchEntry(placeholder_text="Rechercher un paramètre", margin_start=16, margin_end=16, margin_bottom=8)
        self.cherche.connect("search-changed", self.rechercher); nav.append(self.cherche)
        self.cherche.connect("activate", lambda e: self.demander_gustave(e.get_text().strip()) if e.get_text().strip() and not self.resultats else self.resultats and (setattr(self, "trouve", sans_accents(e.get_text().strip().lower())), self.aller(self.resultats[0][0])))
        self.nav_liste = boite(True, 2, margin_start=12, margin_end=12)
        nav.append(defilant(self.nav_liste)); self.nav_liste.set_vexpand(True)
        nav.append(label("Application développée par Matthieu Lamotte", "credit", xalign=0.5, margin_bottom=12, margin_top=8))
        corps.append(nav)
        # contenu
        droite = boite(True, 0, hexpand=True)
        self.fil = boite(False, 4, margin_top=24, margin_start=40, margin_end=40, margin_bottom=12); droite.append(self.fil)
        self.defil = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        droite.append(self.defil); corps.append(droite)
        self.remplir_nav(); self.maj_compte()
        self.mon = config.surveiller(self.cfg_change)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); w.add_controller(k)
        w.present()
        if not self.page or self.page == "accueil": self.aller("accueil")

    def touche(self, c, kv, code, etat):
        if kv == Gdk.KEY_f and etat & Gdk.ModifierType.CONTROL_MASK:
            self.cherche.grab_focus(); return True
        if kv == Gdk.KEY_BackSpace and etat & Gdk.ModifierType.ALT_MASK or kv == Gdk.KEY_Escape and self.histo:
            self.retour(); return True
        return False

    def cfg_change(self, cfg):
        self.cfg = cfg; couleurs(cfg); theme._cache.clear()
        self.css.load_from_string(theme.css_parametres(cfg))

    def regler(self, **kw):
        """Enregistre des réglages ; propage le thème au système si besoin."""
        if ("fond" in kw and self.cfg.get("accent_fond") and kw.get("accent_fond", True)) or kw.get("accent_fond"):
            a = theme.couleur_dominante(kw.get("fond") or self.cfg.get("fond"))
            if a: kw["accent"] = a
        if {"theme", "accent", "theme_perso", "imitation_apparence"} & set(kw) and "fond" not in kw and theme.fond_par_defaut(self.cfg.get("fond")):
            c2 = dict(self.cfg); c2.update(kw); kw["fond"] = theme.fond_assorti(c2)
        acc_avant = self.cfg.get("accent")
        self.cfg = config.modifier(**kw)
        if {"animations", "animations_fenetres", "accent", "theme", "theme_perso", "fen_transparence_inactives", "fen_memoire", "fen_projet"} & set(kw):
            from . import labwc_xiii as LX
            if LX.present(): S.en_fond(LX.synchro, lambda *_: None, dict(self.cfg))
        if CLES_THEME & set(kw) or self.cfg.get("accent") != acc_avant:
            Gtk.Settings.get_default().set_property("gtk-icon-theme-name", theme.nom_icones(self.cfg))
            theme.appliquer_systeme(self.cfg)
            couleurs(self.cfg); theme._cache.clear(); self.css.load_from_string(theme.css_parametres(self.cfg))
            GLib.idle_add(lambda: (self.remplir_nav(), self.aller(self.page, histo=False), False)[-1])

    # ------------------------------------------------------------------ navigation
    def maj_compte(self):
        u = pwd.getpwuid(os.getuid()); nom = u.pw_gecos.split(",")[0] or u.pw_name
        bx = boite(False, 12, margin_top=8, margin_bottom=8)
        bx.append(avatar(48, nom))
        v = boite(True, 2, valign=Gtk.Align.CENTER); v.append(label(nom, "gras")); v.append(label("Compte local · " + u.pw_name, "attenue", "petit"))
        bx.append(v); self.carte_compte.set_child(bx)

    def remplir_nav(self):
        vider(self.nav_liste); self.boutons_nav = {}
        for cle, titre, ic, _, _, _ in CATEGORIES:
            b = Gtk.Button(); b.add_css_class("nav-item")
            bx = boite(False, 12); barre = Gtk.Box(); barre.add_css_class("nav-barre"); bx.append(barre)
            if theme.imitation(self.cfg) == "macos":     # Réglages Système de macOS : pictogramme blanc sur pastille de couleur
                pa = Gtk.Box(valign=Gtk.Align.CENTER); pa.add_css_class("mac-pastille"); pa.append(ico(ic, 13, "#ffffff"))
                pr = Gtk.CssProvider(); pr.load_from_string(".mac-pastille { background: %s; }" % PASTILLES_MAC[len(self.boutons_nav) % len(PASTILLES_MAC)])
                pa.get_style_context().add_provider(pr, 900); bx.append(pa)
            else: bx.append(ico(ic, 18, "c"))
            bx.append(label(titre)); b.set_child(bx); b._barre = barre
            b.connect("clicked", lambda _b, c=cle: self.aller(c))
            self.nav_liste.append(b); self.boutons_nav[cle] = b
        self.surligner()

    def surligner(self):
        p = PAR_CLE.get(self.page); cat = (p[3] or p[0]) if p else "accueil"
        if self.page == "recherche": cat = None
        for c, b in getattr(self, "boutons_nav", {}).items():
            on = c == cat
            (b.add_css_class if on else b.remove_css_class)("sel")
            (b._barre.add_css_class if on else b._barre.remove_css_class)("sel")

    def aller(self, cle, histo=True):
        cle = ALIAS.get(cle, cle)
        if cle not in PAR_CLE: cle = "accueil"
        if cle in DANS: self.trouve = sans_accents(PAR_CLE[cle][1].lower()); cle = DANS[cle]          # page réunie à une autre : on y va, à sa partie
        if histo and self.page != cle and self.win: self.histo.append(self.page)
        self.page = cle
        if not self.win: return
        p = PAR_CLE[cle]
        vider(self.fil)
        if self.histo and p[3]:
            self.fil.append(bouton(None, "chevron-left", "plat", taille=18, tip="Retour", rappel=self.retour))
        if p[3]:
            pb = Gtk.Button(); pb.add_css_class("fil-lien"); pb.set_child(label(PAR_CLE[p[3]][1], "fil-txt"))
            pb.connect("clicked", lambda *_: self.aller(p[3])); self.fil.append(pb)
            self.fil.append(label("›", "page-titre", "attenue"))
        self.fil.append(label(p[1], "page-titre"))
        contenu = boite(True, 4, margin_start=40, margin_end=40, margin_bottom=40, hexpand=True)
        try:
            getattr(self, "p_" + cle, self.p_categorie)(contenu, cle)
            for k in REUNIES.get(cle, []): contenu.append(groupe_titre(PAR_CLE[k][1])); getattr(self, "p_" + k)(contenu, k)
        except Exception as e:
            import traceback; traceback.print_exc()
            contenu.append(label("Erreur dans cette page : %s" % e, "attenue", wrap=True))
        regrouper(contenu, self.cfg)
        self.defil.set_child(contenu)
        self.defil.get_vadjustment().set_value(0)
        self.win.set_title("Paramètres — " + p[1])
        self.surligner()
        if getattr(self, "trouve", None): GLib.timeout_add(250, self.montrer_trouve, contenu, self.trouve); self.trouve = None

    def montrer_trouve(self, contenu, q):
        """Arrivée depuis la recherche : le réglage dont le titre correspond est surligné et amené à l'écran."""
        def chercher(w):
            while w:
                if (w.has_css_class("reglage-titre") or w.has_css_class("groupe-titre")) and q in sans_accents(w.get_text().lower()): return w
                r = chercher(w.get_first_child())
                if r: return r
                w = w.get_next_sibling()
        lb = chercher(contenu.get_first_child()); row = lb
        while row and not row.has_css_class("reglage"): row = row.get_parent()
        row = row or lb     # un titre de groupe : on l'amène à l'écran sans le surligner
        if not row: return False
        ok, pt = row.compute_point(contenu, Graphene.Point())
        if ok: self.defil.get_vadjustment().set_value(max(0, pt.y - 80))
        if row is lb: return False
        row.add_css_class("trouve"); row.grab_focus()
        GLib.timeout_add(2200, lambda: (row.remove_css_class("trouve"), False)[1])
        return False

    def retour(self):
        if self.histo: self.aller(self.histo.pop(), histo=False)

    def rechercher(self, e):
        q = e.get_text().strip().lower()
        if not q:
            self.resultats = []; self.aller("accueil"); return
        q = sans_accents(q)
        res = self.resultats = [x for x in INDEX if q in sans_accents(x[1] + " " + x[4])]
        vider(self.fil); self.fil.append(label("Résultats pour « %s »" % e.get_text().strip(), "page-titre"))
        c = boite(True, 4, margin_start=40, margin_end=40, margin_bottom=40)
        if not res: c.append(etat_vide("search-x", "Aucun réglage trouvé", "Essayez un mot plus simple : « son », « écran », « Wi-Fi »."))
        for cle, t, ic, ch, _ in res:
            c.append(reglage(ic, t, ch, clic=lambda c=cle, q=q: (setattr(self, "trouve", q), self.aller(c))))
        if not res or " " in q: c.append(reglage("message-circle-question", "Demander à GUSTAVE", "Il cherche la bonne page d'après « %s »" % e.get_text().strip(), clic=lambda t=e.get_text().strip(): self.demander_gustave(t)))
        regrouper(c, self.cfg); self.page = "recherche"; self.surligner(); self.defil.set_child(c)

    def demander_gustave(self, q):
        """« Tout est écrit trop petit » : GUSTAVE trouve la page. Il n'y change rien."""
        from . import aide
        from .demande import logo
        def montrer(titre, L):
            vider(self.fil); self.fil.append(label("GUSTAVE propose", "page-titre")); c = boite(True, 4, margin_start=40, margin_end=40, margin_bottom=40)
            h = boite(False, 10, margin_bottom=8); h.append(logo(20)); h.append(label(titre, "attenue", wrap=True)); c.append(h)
            for k in L: p = next(x for x in INDEX if x[0] == k); c.append(reglage(p[2], p[1], p[3], clic=lambda k=k: self.aller(k)))
            regrouper(c, self.cfg); self.page = "recherche"; self.defil.set_child(c)
        montrer("Il cherche…", []); self.question = q
        def fini(r):
            if self.question != q or self.page != "recherche" or self.cherche.get_text().strip() != q: return          # la personne est passée à autre chose
            self.resultats = [] if isinstance(r, Exception) else [x for x in INDEX if x[0] in r[:1]]
            montrer((str(r) if isinstance(r, aide.Pas) else "GUSTAVE ne répond pas.") if isinstance(r, Exception) else "Pour « %s »" % q if r else "Aucune page ne règle « %s »." % q, [] if isinstance(r, Exception) else r)
        S.en_fond(lambda: aide.pages(q, INDEX), fini)

    # ------------------------------------------------------------------ page catégorie générique
    def p_categorie(self, c, cle):
        L = [p for p in PAGES if p[3] == cle and p[0] not in DANS]; plus = [p for p in L if p[0] in AVANCES]
        def ligne(p): return reglage(p[2], p[1], p[4], clic=lambda k=p[0]: self.aller(k))
        for p in L:
            if p not in plus or len(plus) < 2: c.append(ligne(p))
        if len(plus) < 2: return
        suite = boite(True, 4); suite.set_visible(cle in self.avances)
        for p in plus: suite.append(ligne(p))
        b = Gtk.Button(margin_top=12, halign=Gtk.Align.START); b.add_css_class("fantome")
        def texte(): bx = boite(False, 8); bx.append(label("Réglages avancés (%d)" % len(plus))); bx.append(ico("chevron-up" if suite.get_visible() else "chevron-down", 16, "d")); b.set_child(bx)
        def basculer(*_): suite.set_visible(not suite.get_visible()); (self.avances.add if suite.get_visible() else self.avances.discard)(cle); texte()
        b.connect("clicked", basculer); texte(); c.append(b); c.append(suite)

    # ================================================================== ACCUEIL
    def p_accueil(self, c, cle):
        i = S.infos_systeme(); cfg = self.cfg
        hero = boite(False, 20, "hero")
        pic = vignette(cfg["fond"], 220, 124)
        f = Gtk.Frame(); f.set_child(pic); f.add_css_class("apercu-theme"); hero.append(f)
        v = boite(True, 4, valign=Gtk.Align.CENTER, hexpand=True)
        v.append(label(i["hote"], "hero-grand")); v.append(label(i["nom"] + (" · " + i["version"] if i["version"] else ""), "attenue"))
        v.append(label(i["cpu"] + " · " + i["ram"], "attenue", "petit", ellipsize=True))
        r = boite(False, 8, margin_top=8); r.append(bouton("Renommer", None, "fantome", rappel=lambda: self.aller("apropos")))
        r.append(bouton("Personnaliser", "palette", "fantome", taille=14, rappel=lambda: self.aller("perso"))); v.append(r)
        hero.append(v); c.append(hero)
        g = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True, margin_top=12)
        c.append(g)
        def carte(ic, titre, sous_fn, page):
            b = Gtk.Button(); b.add_css_class("reglage")
            bx = boite(False, 14); bx.append(ico(ic, 26, "c"))
            vv = boite(True, 2); vv.append(label(titre, "reglage-titre")); sl = label("…", "reglage-sous", ellipsize=True); vv.append(sl); bx.append(vv)
            b.set_child(bx); b.connect("clicked", lambda *_: self.aller(page)); g.append(b)
            S.en_fond(sous_fn, lambda t: sl.set_text(t if isinstance(t, str) else "—"))
        def reseau():
            e = S.etat_reseau()
            return ("Connecté à " + e["nom"]) if e["type"] else "Non connecté"
        carte("globe", "Réseau et Internet", reseau, "reseau")
        carte("bluetooth", "Bluetooth", lambda: ("Activé · %d appareil(s)" % len([d for d in S.bt_appareils() if d["connecte"]])) if S.bt_actif() else "Désactivé", "bluetooth")
        carte("palette", "Personnalisation", lambda: "Thème %s · accent %s" % (theme.NOMS_THEMES.get(cfg["theme"], cfg["theme"]), theme.palette(cfg)["accent"]), "theme")
        carte("battery-full", "Alimentation", lambda: (lambda b: ("%d %% · %s" % (b["pct"], b["etat"])) if b else "Sur secteur")(S.batterie()), "alimentation")
        carte("hard-drive", "Stockage", lambda: (lambda d: "%s libres sur %s" % (S.humain(d[0]["libre"]), S.humain(d[0]["total"])) if d else "—")(S.disques()), "stockage")
        carte("refresh-cw", "Mises à jour", lambda: "Rechercher des mises à jour", "maj")
        c.append(groupe_titre("Réglages fréquents"))
        g2 = Gtk.FlowBox(max_children_per_line=4, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        c.append(g2)
        for ic, t_, s_, pg in (("monitor", "Écran", "Résolution, échelle", "ecran"), ("volume-2", "Son", "Sorties et volume", "son"),
                               ("image", "Fond d'écran", "Fonds XIII ou vos images", "fond"), ("lock", "Écran verrouillé", "Image et widgets", "verrou"),
                               ("languages", "Langue", "Français ou anglais", "langue"), ("clapperboard", "Mode tournage", "Rien ne ralentit le PC", "xiii"),
                               ("wifi", "Wi-Fi par QR code", "Partager le réseau", "wifi"), ("sparkles", "Claude", "Relier OS XIII à Claude", "claude")):
            b = Gtk.Button(); b.add_css_class("reglage"); bx = boite(False, 12); bx.append(ico(ic, 22, "c"))
            vv = boite(True, 2); vv.append(label(t_, "reglage-titre")); vv.append(label(s_, "reglage-sous", ellipsize=True)); bx.append(vv)
            b.set_child(bx); b.connect("clicked", lambda _b, pg=pg: self.aller(pg)); g2.append(b)

    # ------------------------------------------------------------------ utilitaires
    def plus_tard(self, page):
        GLib.timeout_add(800, lambda: (self.aller(page, False), False)[1])

    def toast(self, msg):
        S.detacher(["notify-send", "-a", "Paramètres", "-i", "preferences-system", "-t", "3000", "Paramètres", msg])

def main():
    Parametres().run(sys.argv)
