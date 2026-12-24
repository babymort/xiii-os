# OS XIII — Paramètres : thème, styles, fond d'écran, verrouillage, barres, menu, widgets, démarrage.
# Application développée par Matthieu Lamotte.
from .parametres_commun import *
gi.require_version("PangoCairo", "1.0")
from gi.repository import GdkPixbuf, PangoCairo

class ApercuBureau(Gtk.DrawingArea):
    """Un bureau en petit, avec le vrai fond d'écran : le thème survolé s'y essaie, rien ne change tant qu'on n'a pas cliqué."""
    def __init__(self, cfg):
        super().__init__(content_height=250, hexpand=True, overflow=Gtk.Overflow.HIDDEN); self.add_css_class("vignette"); self.cfg = self.vu = cfg; self.im = None; self.set_draw_func(self.dessin); self.update_property([Gtk.AccessibleProperty.LABEL], ["Aperçu du thème"])
        def lire():
            f = cfg.get("fond", "")
            if cfg.get("fond_dynamique"):
                from . import fonds_dynamiques as FD
                f = FD.image(FD.phase(lat=cfg.get("meteo_lat", 48.85), lon=cfg.get("meteo_lon", 2.35)), cfg["fond_dynamique"])
            elif theme.fond_par_defaut(f): return None                 # le fond change avec le thème : on montre sa couleur
            return GdkPixbuf.Pixbuf.new_from_file_at_scale(f, 900, -1, True)
        S.en_fond(lire, lambda r: None if isinstance(r, Exception) else (setattr(self, "im", r), self.queue_draw()))
    def suivre(self, w, **kw):
        """Survol ou focus clavier sur w : l'aperçu montre ces réglages ; en partant, il revient."""
        voir = lambda *_a: (setattr(self, "vu", dict(self.cfg, **kw)), self.queue_draw()); rendre = lambda *_a: (setattr(self, "vu", self.cfg), self.queue_draw())
        m = Gtk.EventControllerMotion(); m.connect("enter", voir); m.connect("leave", rendre); w.add_controller(m); f = Gtk.EventControllerFocus(); f.connect("enter", voir); f.connect("leave", rendre); w.add_controller(f)
    def dessin(self, _a, cr, W, H):
        c = dict(self.vu, theme=theme.theme_effectif(self.vu)); p = theme.palette(c)
        def coul(c, a=1):
            r = Gdk.RGBA()
            if not r.parse(c): r.parse("#888888")
            cr.set_source_rgba(r.red, r.green, r.blue, r.alpha * a)
        def carre(x, y, l, h, r):
            r = min(r, l / 2, h / 2); cr.new_sub_path(); cr.arc(x + l - r, y + r, r, -1.5708, 0); cr.arc(x + l - r, y + h - r, r, 0, 1.5708); cr.arc(x + r, y + h - r, r, 1.5708, 3.1416); cr.arc(x + r, y + r, r, 3.1416, 4.7124); cr.close_path()
        def texte(t, x, y, taille, c, gras=False, droite=False):
            l = self.create_pango_layout(t); d = Pango.FontDescription(theme.SKINS.get(self.vu["theme"], {}).get("police") or "Inter"); d.set_absolute_size(taille * Pango.SCALE); d.set_weight(Pango.Weight.SEMIBOLD if gras else Pango.Weight.NORMAL); l.set_font_description(d); w, h = l.get_pixel_size(); coul(c); cr.move_to(x - (w if droite else 0), y - h / 2); PangoCairo.show_layout(cr, l); return w
        ray = lambda c, d: float(re.sub(r"[^0-9.]", "", str(p.get(c, d))) or d)
        carre(0, 0, W, H, 12); cr.clip(); coul(p["fond"]); cr.paint()
        if self.im: k = max(W / self.im.get_width(), H / self.im.get_height()); cr.save(); cr.scale(k, k); Gdk.cairo_set_source_pixbuf(cr, self.im, (W / k - self.im.get_width()) / 2, (H / k - self.im.get_height()) / 2); cr.paint(); cr.restore()
        if p.get("imitation") != "onze": coul(p["panneau_plein"]); cr.rectangle(0, 0, W, 24); cr.fill(); texte("Fichiers", 14, 12, 11, p["texte"], True); texte("20:13", W - 14, 12, 11, p["texte"], droite=True)
        L, HF = min(430, W * .56), 160; x, y = (W - L) / 2, 40; r = ray("rayon", 14); carre(x, y + 5, L, HF, r); coul("#000000", .16); cr.fill(); carre(x, y, L, HF, r); coul(p["panneau_plein"]); cr.fill()
        texte("Rushes du jour", x + 20, y + 24, 14, p["texte"], True); texte("Trois cartes copiées et vérifiées", x + 20, y + 44, 11.5, p["attenue"])
        carre(x + 20, y + 60, L - 40, 42, max(4, r * .7)); coul(p["carte2"]); cr.fill(); texte("Caméra 1", x + 34, y + 81, 12, p["texte"]); texte("128 Go", x + L - 34, y + 81, 12, p["attenue"], droite=True)
        carre(x + 20, y + 116, 104, 28, ray("rayon_petit", 8) if not p.get("studio") else 14); coul(p["texte"] if p.get("studio") else p["accent"]); cr.fill(); texte("Décharger", x + 42, y + 130, 11.5, p["fond"] if p.get("studio") else p["sur_accent"], True)
        carre(x + L - 58, y + 120, 38, 20, 10); coul(p["accent"]); cr.fill(); cr.arc(x + L - 30, y + 130, 8, 0, 7); coul("#ffffff"); cr.fill()
        LB = 210; carre((W - LB) / 2, H - 38, LB, 30, r); coul(p["panneau_plein"]); cr.fill()
        for i in range(6): carre((W - LB) / 2 + 14 + i * 32, H - 32, 18, 18, 5); coul(p["accent"] if i == 0 else p["attenue"], 1 if i == 0 else .55); cr.fill()

class PagesPerso:
    def p_ecranconnexion(self, c, cle):
        cfg = self.cfg
        MOD = [("epure", "Épuré (Studio)", "Date puis heure fine en grand, fond flouté, compte en bas avec un champ discret"),
               ("xiii", "XIII", "Grande horloge en haut, compte au centre"), ("onze", "Façon Windows 11", "Horloge large et grasse, compte en bas"),
               ("macos", "Façon macOS", "Date puis heure fine en haut, compte dans une carte en bas"), ("studio", "Studio", "Horloge façon timecode à gauche, widgets en colonne, compte à droite"),
               ("minimal", "Minimal", "Rien que le compte, sur le fond flouté"),
               ("partage", "Partagé", "La photo à gauche, la connexion sur un panneau uni à droite"),
               ("multi", "Plusieurs comptes", "Les comptes en ligne en bas, pour un ordinateur partagé"),
               ("regie", "Régie", "Heure à la seconde, météo et rendez-vous à gauche, connexion à droite")]
        c.append(info("L'écran qui s'affiche au démarrage. Chaque compte a le sien : celui-ci apparaît quand votre compte est choisi."))
        def apercu():
            import json, tempfile
            f = os.path.join(tempfile.gettempdir(), "xiii-ecran-apercu.json")
            json.dump({"modele": self.cfg.get("connexion_modele", "xiii"), "widgets": self.cfg.get("connexion_widgets", ["meteo", "batterie"]), "message": self.cfg.get("connexion_message", ""),
                       "secondes": self.cfg.get("connexion_secondes", False), "fond": self.cfg.get("connexion_fond", "compte"),
                       "meteo": {"t": 14, "icone": "cloud-sun", "ciel": "Éclaircies", "ville": self.cfg.get("meteo_ville", "Paris")},
                       "agenda": [{"titre": "Tournage du clip", "debut": "2999-01-01T09:00", "quand": "demain à 9:00"}]}, open(f, "w"), ensure_ascii=False)
            subprocess.Popen(["env", "XIII_DEMO=1", "XIII_ACCUEIL_ECRAN=" + f, "xiii-accueil"])
        c.append(reglage("monitor", "Aperçu", "Voir l'écran de connexion avec ces réglages (Échap pour quitter)", droite=bouton("Aperçu", None, "pilule", rappel=apercu)))
        c.append(groupe_titre("Modèle"))
        for k, nom, desc in MOD:
            c.append(reglage("layout-template" if os.path.exists(theme.LUCIDE + "/layout-template.svg") else "layout-dashboard", nom, desc,
                             droite=bouton("Choisi" if cfg.get("connexion_modele", "xiii") == k else "Choisir", None,
                                                       "pilule" if cfg.get("connexion_modele", "xiii") == k else "fantome", rappel=lambda k=k: (self.regler(connexion_modele=k), self.aller("ecranconnexion", False)))))
        c.append(groupe_titre("Widgets XIII"))
        W = list(cfg.get("connexion_widgets", ["meteo", "batterie"]))
        def bascule(w, on):
            L = [x for x in self.cfg.get("connexion_widgets", ["meteo", "batterie"]) if x != w] + ([w] if on else []); self.regler(connexion_widgets=L)
        for w, ic, nom, desc in (("meteo", "cloud-sun", "Météo", "Température et ciel de votre ville"), ("batterie", "battery-full", "Batterie", "Charge et branchement"),
                                 ("agenda", "calendar", "Prochain rendez-vous", "Visible par toute personne devant l'écran : à éviter sur un PC partagé"),
                                 ("message", "message-square", "Message", "Le texte ci-dessous (ex. « Studio B — régie »)"), ("machine", "monitor", "Nom et adresse du PC", "Pratique en régie ou en salle machine")):
            c.append(reglage(ic, nom, desc, droite=interrupteur(w in W, lambda on, w=w: bascule(w, on))))
        e = Gtk.Entry(text=cfg.get("connexion_message", ""), placeholder_text="Message affiché sur l'écran de connexion", width_chars=30)
        e.connect("activate", lambda *_: (self.regler(connexion_message=e.get_text().strip()), self.toast("Message enregistré")))
        c.append(reglage("message-square", "Texte du message", "Puis Entrée", droite=e))
        c.append(groupe_titre("Horloge et fond"))
        c.append(reglage("clock", "Afficher les secondes", None, droite=interrupteur(cfg.get("connexion_secondes", False), lambda on: self.regler(connexion_secondes=on))))
        c.append(reglage("image", "Fond", None, droite=deroulant([("compte", "Mon fond d'écran"), ("flou", "Mon fond d'écran, flouté"), ("xiii", "Fond XIII")],
                                                                    cfg.get("connexion_fond", "compte"), lambda v: self.regler(connexion_fond=v), 200)))

    # ================================================================== PERSONNALISATION
    CATEGORIES_THEMES = [("Studio (par défaut)", ("studio", "studionuit", "studioauto")),
                         ("Essentiels", ("sombre", "clair", "auto", "verre", "sobre", "sobrec")),
                         ("Modernes", ("colloid", "papier", "encre")),
                         ("À la manière d'un autre système", ("onze", "macos", "xp", "w2k", "mac9")),
                         ("Studio et régie", ("regie", "term", "sepia")),
                         ("Fantaisie", ("cyber", "gb", "rainbow", "soleil")),
                         ("Sur mesure", ("perso",))]
    VOLETS = [("theme", "palette", "Thème et couleurs", "Thème, accent, contraste, jour et nuit"),
              ("barre", "panel-bottom", "Barre des tâches", "Style, timecode, épingles, zone de droite, horloge"),
              ("menu", "search", "Menu Démarrer et recherche", "Alt + Espace, colonnes, applis épinglées"),
              ("fenetres", "app-window", "Fenêtres et Alt + Tab", "Coins, ombres, boutons, transparence, Alt + Tab"),
              ("modes", "layout-dashboard", "Modes de travail", "Affichage de Production, Fiction, Multicam et Création"),
              ("bureau", "monitor", "Bureau", "Icônes, tri, widgets"),
              ("texte", "type", "Texte, icônes et curseurs", "Polices, taille, icônes, curseurs, animations, sons"),
              ("notifs", "bell", "Notifications et réglages rapides", "Position, durée, tuiles affichées et leur ordre"),
              ("connexion", "log-in", "Connexion et verrouillage", "Style, message, diaporama, photo du compte"),
              ("sites", "globe", "Sites web épinglés", "Sites ouverts comme des applis, dans la barre"),
              ("profils", "bookmark", "Profils, export et import", "Enregistrer et retrouver toute l'apparence")]

    def p_perso(self, c, cle):
        # en-tête : aperçu du fond et thème actuel
        h = boite(False, 18, "hero")
        f = Gtk.Frame(); f.set_child(vignette(self.cfg["fond"], 240, 135)); h.append(f)
        v = boite(True, 4, valign=Gtk.Align.CENTER)
        nom_t = next((n for k, n, _d in theme.THEMES if k == self.cfg.get("theme")), self.cfg.get("theme"))
        v.append(label("Personnalisation", "titre", xalign=0)); v.append(label("Thème : " + nom_t, "attenue", xalign=0))
        v.append(bouton("Changer de fond d'écran", "image", "fantome", rappel=lambda: self.aller("fond"))); h.append(v); c.append(h)
        V = {}
        for k, ic, titre, desc in self.VOLETS: V[k] = self.volet(c, k, ic, titre, desc)
        self.themes_par_categorie(V["theme"])
        self.p_styles(V)
        c.append(groupe_titre("Autres réglages"))
        self.p_categorie(c, "perso")

    def volet(self, c, cle, ic, titre, desc):
        """Volet déroulant : une ligne (icône, titre, résumé, chevron) ; un clic l'ouvre ou le ferme. Les volets ouverts le restent
        quand la page se redessine après un réglage."""
        ouverts = self.__dict__.setdefault("_volets_ouverts", set(x for x in os.environ.get("XIII_VOLETS", "").split(",") if x))
        bloc = boite(True, 0, "volet")
        tete = Gtk.Button(); tete.add_css_class("volet-tete")
        h = boite(False, 12); h.append(ico(ic, 20, "c"))
        t = boite(True, 0, hexpand=True); t.append(label(titre, "gras", xalign=0)); t.append(label(desc, "petit", "attenue", xalign=0, ellipsize=True)); h.append(t)
        chev = ico("chevron-down" if cle in ouverts else "chevron-right", 16, "d"); h.append(chev); tete.set_child(h)
        corps = boite(True, 6, "volet-corps")
        rv = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=180, reveal_child=cle in ouverts); rv.set_child(corps)
        if cle in ouverts: bloc.add_css_class("ouvert")
        def basculer(*_):
            on = not rv.get_reveal_child(); rv.set_reveal_child(on)
            (ouverts.add if on else ouverts.discard)(cle)
            (bloc.add_css_class if on else bloc.remove_css_class)("ouvert")
            nouv = ico("chevron-down" if on else "chevron-right", 16, "d"); h.remove(h.get_last_child()); h.append(nouv)
        tete.connect("clicked", basculer)
        bloc.append(tete); bloc.append(rv); c.append(bloc)
        return corps

    def themes_par_categorie(self, c):
        """Les thèmes rangés par famille, en cartes avec un aperçu de leurs couleurs."""
        D = {k: (n, d) for k, n, d in theme.THEMES}
        for titre, cles in self.CATEGORIES_THEMES:
            cles = [k for k in cles if k in D]
            if not cles: continue
            c.append(label(titre, "petit", "attenue", "volet-sous-titre", xalign=0))
            fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, min_children_per_line=2, column_spacing=8, row_spacing=8, homogeneous=True)
            for k in cles:
                n, d = D[k]
                b = Gtk.Button(); b.add_css_class("carte-style"); b.set_tooltip_text(d)
                if self.cfg.get("theme") == k: b.add_css_class("choisi")
                x = boite(False, 10)
                try: pl = theme.palette(dict(self.cfg, theme=k))
                except Exception: pl = None
                if pl:
                    pa = boite(False, 0, "pastilles", valign=Gtk.Align.CENTER)
                    for coul in (pl["fond"], pl["carte"], pl["accent"]):
                        z = Gtk.Box(); z.set_size_request(12, 24); z.add_css_class("pastille-couleur")
                        pr = Gtk.CssProvider(); pr.load_from_string("box { background: %s; }" % coul); z.get_style_context().add_provider(pr, 800); pa.append(z)
                    x.append(pa)
                x.append(label(n, *(["gras"] if self.cfg.get("theme") == k else []), xalign=0, hexpand=True, ellipsize=True))
                if self.cfg.get("theme") == k: x.append(ico("check", 14, "c"))
                b.set_child(x); b.connect("clicked", lambda _b, k=k: (self.regler(theme=k), self.aller(self.page, False))); fl.append(b)
            c.append(fl)

    # --------------------------------------------------------------- galerie de styles (barre, modes, Alt+Tab, connexion, Alt+Espace)
    BARRES = [("", "Classique", "Toute la largeur, comme réglée dans Barre des tâches"),
              ("pilule", "Flottante en pilule", "Centrée, détachée du bord, icônes seules, trait d'accent sous l'appli active"),
              ("laterale", "Latérale", "Verticale à gauche : idéale sur un écran large")]
    PRESETS_BARRE = {"": dict(barre_forme="classique", barre_position="bas"),
                     "pilule": dict(barre_forme="pilule", barre_masquee=False, barre_style="icones", barre_position="bas"),
                     "laterale": dict(barre_forme="classique", barre_masquee=False, barre_position="gauche")}

    def galerie(self, c, titre, options, actuel, choisir, icone="layout-template"):
        c.append(label(titre, "petit", "attenue", "volet-sous-titre", xalign=0))
        fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, min_children_per_line=1, column_spacing=10, row_spacing=10, homogeneous=True)
        for k, nom, desc in options:
            b = Gtk.Button(); b.add_css_class("carte-style")
            if k == actuel: b.add_css_class("choisi")
            v = boite(True, 4); h = boite(False, 8); h.append(ico("check" if k == actuel else icone, 16, "c" if k == actuel else "d")); h.append(label(nom, "gras", hexpand=True, xalign=0)); v.append(h)
            v.append(label(desc, "petit", "attenue", wrap=True, xalign=0)); b.set_child(v)
            b.connect("clicked", lambda _b, k=k: (choisir(k), self.aller(self.page, False))); fl.append(b)
        c.append(fl)

    def p_styles(self, V):
        """Personnalisation, rangée en volets (comme les Paramètres de Windows 11) : chaque volet s'ouvre d'un clic."""
        from . import modes as MO, lanceur as LA
        from .vues import AltTab
        cfg = self.cfg
        def champ(cle, aide, largeur=170, valider=None):
            e = Gtk.Entry(text=str(cfg.get(cle) or ""), placeholder_text=aide); e.set_size_request(largeur, -1)
            def ok(*_):
                v = e.get_text().strip()
                if valider and v and not valider(v): self.toast("Format attendu : " + aide); return
                self.regler(**{cle: v})
            e.connect("activate", ok); f = Gtk.EventControllerFocus(); f.connect("leave", ok); e.add_controller(f); return e
        import re as _re
        heures = lambda v: bool(_re.fullmatch(r"\d\d:\d\d-\d\d:\d\d", v))
        def dossier(cle, titre):
            def choisir():
                d = Gtk.FileDialog(title=titre)
                def fin(d, r):
                    try: self.regler(**{cle: d.select_folder_finish(r).get_path()}); self.aller(self.page, False)
                    except Exception: pass
                d.select_folder(self.win, None, fin)
            h = boite(False, 6); h.append(bouton(os.path.basename(cfg.get(cle) or "") or "Choisir…", None, "fantome", rappel=choisir))
            if cfg.get(cle): h.append(bouton(None, "x", "plat", tip="Retirer", rappel=lambda: (self.regler(**{cle: ""}), self.aller(self.page, False))))
            return h
        # ---- barre
        V["barre"].append(reglage("move", "Épingler en glissant", "Glissez une appli du menu Démarrer sur la barre pour l'épingler ; glissez une icône pour la déplacer"))
        V["barre"].append(reglage("monitor", "Barre des autres écrans", None, droite=deroulant([("complete", "Complète"), ("reduite", "Applis ouvertes seulement")],
                                                                                   cfg.get("barre_secondaires", "complete"), lambda v: self.regler(barre_secondaires=v), 210)))
        V["barre"].append(reglage("eye-off", "Masquer la barre quand une fenêtre la touche", "Elle revient quand la souris approche du bord",
                         droite=interrupteur(cfg.get("barre_auto", False), lambda on: self.regler(barre_auto=on))))
        fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, column_spacing=6, row_spacing=6)
        masq = set(cfg.get("barre_droite_masquee") or [])
        for k, nom in (("etat", "Wi-Fi, son, batterie"), ("date", "Date"), ("heure", "Heure"), ("cloche", "Notifications")):
            tb = Gtk.ToggleButton(label=nom, active=k not in masq)
            tb.connect("toggled", lambda b, k=k: self.regler(barre_droite_masquee=sorted((set(self.cfg.get("barre_droite_masquee") or []) - {k}) if b.get_active() else (set(self.cfg.get("barre_droite_masquee") or []) | {k}))))
            fl.append(tb)
        V["barre"].append(reglage("panel-right", "Zone de droite", "Ce qui s'affiche à droite de la barre")); V["barre"].append(fl)
        V["barre"].append(reglage("clock", "Horloge", None, droite=deroulant([("24", "24 h"), ("24s", "24 h + secondes"), ("12", "12 h"), ("12s", "12 h + secondes")],
                         ("24" if cfg.get("horloge_24h", True) else "12") + ("s" if cfg.get("haut_secondes") else ""),
                         lambda v: self.regler(horloge_24h=v.startswith("24"), haut_secondes=v.endswith("s")), 170)))
        V["barre"].append(reglage("globe", "Deuxième fuseau horaire", "Sous l'heure, ex. America/New_York, Asia/Tokyo", droite=champ("horloge_fuseau2", "Europe/London", 200)))
        V["barre"].append(reglage("scaling", "Taille des icônes de la barre", None, droite=deroulant([("0", "Selon la taille de la barre"), ("24", "24 px"), ("28", "28 px"), ("32", "32 px"), ("40", "40 px"), ("48", "48 px")],
                         str(cfg.get("barre_icones_px") or 0), lambda v: self.regler(barre_icones_px=int(v)), 210)))
        # ---- bureau
        V["bureau"].append(reglage("layout-grid", "Icônes du bureau", None, droite=interrupteur(cfg.get("icones_bureau", True), lambda on: self.regler(icones_bureau=on))))
        V["bureau"].append(reglage("arrow-down-a-z", "Tri des icônes", None, droite=deroulant([("nom", "Nom"), ("date", "Date"), ("type", "Type")], cfg.get("bureau_tri", "nom"), lambda v: self.regler(bureau_tri=v), 150)))
        V["bureau"].append(reglage("scaling", "Taille des icônes", None, droite=deroulant([("petite", "Petites"), ("normale", "Normales"), ("grande", "Grandes")], cfg.get("bureau_taille", "normale"), lambda v: self.regler(bureau_taille=v), 150)))
        V["bureau"].append(reglage("layout-panel-left", "Widgets sur le bureau", "Horloge, météo, agenda, note, timecode", droite=bouton("Choisir…", None, "fantome", rappel=lambda: self.aller("widgets"))))
        # ---- fenêtres
        V["fenetres"].append(reglage("square-round-corner", "Coins des fenêtres", None, droite=deroulant([("", "Selon le thème"), ("0", "Droits"), ("4", "4 px"), ("8", "8 px"), ("12", "12 px")],
                         str(cfg.get("fen_arrondi") or ""), lambda v: self.regler(fen_arrondi=v), 160)))
        V["fenetres"].append(reglage("box", "Ombres", None, droite=deroulant([("", "Selon le thème"), ("aucune", "Aucune"), ("legere", "Légères"), ("marquee", "Marquées")], cfg.get("fen_ombres") or "", lambda v: self.regler(fen_ombres=v), 160)))
        V["fenetres"].append(reglage("app-window", "Boutons des fenêtres", None, droite=deroulant([("", "Selon le thème"), ("droite", "À droite"), ("droite-sans", "À droite, sans réduire"), ("gauche", "À gauche"), ("gauche-sans", "À gauche, sans réduire")],
                         cfg.get("fen_boutons") or "", lambda v: self.regler(fen_boutons=v), 220)))
        V["fenetres"].append(reglage("frame", "Bordure de la fenêtre active", None, droite=deroulant([("", "Selon le thème"), ("aucune", "Aucune"), ("fine", "Fine"), ("marquee", "Marquée")], cfg.get("fen_bordure") or "", lambda v: self.regler(fen_bordure=v), 160)))
        V["fenetres"].append(reglage("palette", "Bordure à la couleur d'accent", None, droite=interrupteur(cfg.get("fen_bordure_accent", True), lambda on: self.regler(fen_bordure_accent=on))))
        V["fenetres"].append(reglage("blend", "Fenêtres inactives transparentes", None, droite=deroulant([("100", "Non"), ("95", "Un peu (95 %)"), ("88", "Moyennement (88 %)"), ("80", "Nettement (80 %)")],
                         str(cfg.get("fen_transparence_inactives") or 100), lambda v: self.regler(fen_transparence_inactives=int(v)), 200)))
        V["fenetres"].append(reglage("folder-kanban", "Barre de titre à la couleur du projet", "Teinte légère de la fenêtre active. La couleur se choisit dans le menu du projet, en haut à gauche.", droite=interrupteur(cfg.get("fen_projet", True), lambda on: self.regler(fen_projet=on))))
        V["fenetres"].append(reglage("layers", "Un bureau par projet", "Choisir un projet ouvre le bureau qui porte son nom, créé au besoin.", droite=interrupteur(cfg.get("bureaux_projets", False), lambda on: self.regler(bureaux_projets=on))))
        V["fenetres"].append(reglage("history", "Rouvrir les fenêtres à leur place", "Taille et position retenues pour chaque application. Les anciens logiciels X11 se placent eux-mêmes.", droite=interrupteur(cfg.get("fen_memoire", True), lambda on: self.regler(fen_memoire=on))))
        V["fenetres"].append(reglage("layout-panel-top", "Grille d'ancrage", "Zones où poser les fenêtres (Super + Z)", droite=bouton("Régler…", None, "fantome", rappel=lambda: S.detacher(["xiii-ctl", "dispositions"]))))
        # ---- couleurs et texte
        from .modes import MODES
        am = dict(cfg.get("accent_modes") or {})
        for k, nom, ic, _d, _p in MODES:
            if k == "classique": continue
            b = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False)); rg = Gdk.RGBA(); rg.parse(am.get(k) or cfg.get("accent", "#f0b378")); b.set_rgba(rg)
            def chg(b, _p, k=k):
                x = b.get_rgba(); d = dict(self.cfg.get("accent_modes") or {}); d[k] = "#%02x%02x%02x" % (int(x.red * 255), int(x.green * 255), int(x.blue * 255)); self.regler(accent_modes=d)
            b.connect("notify::rgba", chg)
            h = boite(False, 6); h.append(b)
            if am.get(k): h.append(bouton(None, "x", "plat", tip="Accent général", rappel=lambda k=k: (self.regler(accent_modes={x: v for x, v in (self.cfg.get("accent_modes") or {}).items() if x != k}), self.aller(self.page, False))))
            V["theme"].append(reglage(ic, "Accent du mode " + nom, None, droite=h))
        V["theme"].append(reglage("sun-moon", "Thème Auto à heures fixes", "Clair entre ces heures, sombre le reste du temps ; vide = selon le soleil", droite=champ("theme_heures", "07:30-19:30", 150, heures)))
        V["theme"].append(reglage("contrast", "Contraste", None, droite=deroulant([("0", "Normal"), ("1", "Renforcé"), ("2", "Élevé")],
                         {False: "0", "moyen": "1", True: "2"}.get(cfg.get("contraste", False), "0"), lambda v: self.regler(contraste={"0": False, "1": "moyen", "2": True}[v]), 150)))
        V["texte"].append(reglage("terminal", "Police à chasse fixe", "Timecode, terminal, journaux", droite=deroulant([("", "IBM Plex Mono"), ("JetBrains Mono", "JetBrains Mono"), ("Noto Sans Mono", "Noto Sans Mono"), ("DejaVu Sans Mono", "DejaVu Sans Mono")],
                         cfg.get("police_mono") or "", lambda v: self.regler(police_mono=v), 190)))
        V["texte"].append(reglage("rows-3", "Espacement des menus", None, droite=deroulant([("compact", "Compact"), ("normal", "Normal"), ("aere", "Aéré")], cfg.get("densite", "normal"), lambda v: self.regler(densite=v), 150)))
        V["theme"].append(reglage("moon-star", "Lumière nocturne programmée", "Plus chaude entre ces heures, ex. 21:00-07:00 ; vide = à la main", droite=champ("nocturne_heures", "21:00-07:00", 150, heures)))
        V["theme"].append(reglage("thermometer", "Intensité", None, droite=deroulant([("5000", "Légère"), ("4000", "Moyenne"), ("3200", "Forte"), ("2600", "Très forte")],
                         str(cfg.get("nocturne_temp", 4000)), lambda v: self.regler(nocturne_temp=int(v)), 150)))
        # ---- menu et panneaux
        V["menu"].append(reglage("layout-grid", "Menu Démarrer", None, droite=deroulant([("epingles", "Épinglés seuls"), ("recents", "Épinglés + récents"), ("categories", "Par catégories")],
                         "categories" if cfg.get("menu_vue") == "categories" else ("recents" if cfg.get("menu_recommandes", True) else "epingles"),
                         lambda v: self.regler(menu_vue="categories" if v == "categories" else "epingles", menu_recommandes=v != "epingles"), 200)))
        V["menu"].append(reglage("columns-3", "Colonnes d'applis", None, droite=deroulant([("0", "Selon la taille"), ("4", "4"), ("5", "5"), ("6", "6"), ("7", "7"), ("8", "8")],
                         str(cfg.get("menu_colonnes") or 0), lambda v: self.regler(menu_colonnes=int(v)), 160)))
        V["menu"].append(reglage("rows-3", "Lignes d'applis épinglées", None, droite=deroulant([("0", "Toutes"), ("2", "2"), ("3", "3"), ("4", "4")], str(cfg.get("menu_lignes") or 0), lambda v: self.regler(menu_lignes=int(v)), 160)))
        from .panneaux import TUILES_RAPIDES
        ordre = [x for x in (cfg.get("centre_ordre") or []) if x in TUILES_RAPIDES] + [x for x in TUILES_RAPIDES if x not in (cfg.get("centre_ordre") or [])]
        V["notifs"].append(reglage("arrow-up-down", "Ordre des réglages rapides", "Flèches pour monter ou descendre une tuile"))
        lb = boite(True, 2)
        for i, n in enumerate(ordre):
            r = boite(False, 6, "reglage"); r.append(label(n, hexpand=True, xalign=0))
            def bouger(d, i=i):
                L = list(ordre); j = i + d
                if 0 <= j < len(L): L[i], L[j] = L[j], L[i]; self.regler(centre_ordre=L); self.aller(self.page, False)
            r.append(bouton(None, "chevron-up", "plat", tip="Monter", rappel=lambda b=bouger: b(-1))); r.append(bouton(None, "chevron-down", "plat", tip="Descendre", rappel=lambda b=bouger: b(1)))
            lb.append(r)
        V["notifs"].append(lb)
        V["notifs"].append(reglage("bell", "Position des notifications", None, droite=deroulant([("bas-droite", "En bas à droite"), ("haut-droite", "En haut à droite"), ("haut-centre", "En haut au centre")],
                         cfg.get("notif_position", "bas-droite"), lambda v: self.regler(notif_position=v), 200)))
        V["notifs"].append(reglage("timer", "Durée des notifications", None, droite=deroulant([("3", "3 s"), ("6", "6 s"), ("10", "10 s"), ("20", "20 s")], str(cfg.get("notif_duree", 6)), lambda v: self.regler(notif_duree=int(v)), 150)))
        # ---- connexion et verrouillage
        V["connexion"].append(reglage("user", "Photo et fond du compte", "Chaque compte a les siens sur l'écran de connexion", droite=bouton("Compte…", None, "fantome", rappel=lambda: self.aller("compte"))))
        V["connexion"].append(reglage("message-square", "Message sur l'écran verrouillé", "Ex. « Si trouvé : 06 12 34 56 78 »", droite=champ("connexion_message", "Message", 240)))
        V["connexion"].append(reglage("images", "Diaporama", "Les photos d'un dossier défilent en fond (12 au plus)", droite=dossier("connexion_diaporama", "Dossier du diaporama")))
        # ---- profils et export
        P = dict(cfg.get("profils_perso") or {})
        for nom in sorted(P):
            h = boite(False, 6)
            h.append(bouton("Appliquer", None, "fantome", rappel=lambda nom=nom: (self.regler(**{k: v for k, v in P[nom].items() if k in config.CLES_PERSO}), self.toast("Profil « %s » appliqué" % nom), self.aller(self.page, False))))
            h.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda nom=nom: (self.regler(profils_perso={k: v for k, v in P.items() if k != nom}), self.aller(self.page, False))))
            V["profils"].append(reglage("bookmark", nom, None, droite=h))
        e = Gtk.Entry(placeholder_text="Nom, ex. Régie, Bureau, Présentation"); e.set_size_request(240, -1)
        def garder(*_):
            n = e.get_text().strip()
            if not n: return
            P[n] = {k: self.cfg.get(k) for k in config.CLES_PERSO}; self.regler(profils_perso=P); self.toast("Profil « %s » enregistré" % n); self.aller(self.page, False)
        e.connect("activate", garder)
        h = boite(False, 6); h.append(e); h.append(bouton("Enregistrer", None, "fantome", rappel=garder))
        V["profils"].append(reglage("bookmark-plus", "Enregistrer l'apparence actuelle", None, droite=h))
        def exporter():
            d = Gtk.FileDialog(title="Exporter la personnalisation", initial_name="personnalisation-XIII.json")
            def fin(d, r):
                try:
                    import json; f = d.save_finish(r).get_path()
                    json.dump({"os_xiii_personnalisation": 1, "reglages": {k: self.cfg.get(k) for k in config.CLES_PERSO}, "profils": self.cfg.get("profils_perso") or {}}, open(f, "w"), ensure_ascii=False, indent=1)
                    self.toast("Exporté : " + os.path.basename(f))
                except Exception: pass
            d.save(self.win, None, fin)
        def importer():
            d = Gtk.FileDialog(title="Importer une personnalisation")
            def fin(d, r):
                try:
                    import json; x = json.load(open(d.open_finish(r).get_path()))
                    if not x.get("os_xiii_personnalisation"): self.toast("Ce fichier n'est pas une personnalisation OS XIII"); return
                    kw = {k: v for k, v in x.get("reglages", {}).items() if k in config.CLES_PERSO}
                    kw["profils_perso"] = dict(self.cfg.get("profils_perso") or {}, **x.get("profils", {})); self.regler(**kw)
                    self.toast("Personnalisation importée"); self.aller(self.page, False)
                except Exception: self.toast("Import impossible")
            d.open(self.win, None, fin)
        h = boite(False, 6); h.append(bouton("Exporter…", "download", "fantome", rappel=exporter)); h.append(bouton("Importer…", "upload", "fantome", rappel=importer))
        V["profils"].append(reglage("file-json", "Exporter ou importer", "Toute l'apparence dans un fichier, pour la retrouver sur un autre PC", droite=h))

        self.galerie(V["barre"], "Barre des tâches", self.BARRES, cfg.get("barre_modele", ""), lambda k: self.regler(barre_modele=k, **self.PRESETS_BARRE.get(k, {})), "panel-bottom")
        V["barre"].append(reglage("timer", "Timecode dans la barre", "Heure à l'image près et pastille rouge pendant un enregistrement, quelle que soit la barre",
                         droite=interrupteur(cfg.get("barre_studio", False), lambda on: self.regler(barre_studio=on))))
        self.galerie(V["modes"], "Modes Production, Fiction, Multicam et Création", MO.AFFICHAGES, cfg.get("modes_affichage", "colonnes"), lambda k: self.regler(modes_affichage=k), "layout-dashboard")
        self.galerie(V["fenetres"], "Alt + Tab", AltTab.STYLES, cfg.get("alttab_style", "vignettes"), lambda k: self.regler(alttab_style=k), "app-window")
        self.galerie(V["menu"], "Alt + Espace (recherche)", LA.STYLES, cfg.get("lanceur_style", "centre"), lambda k: self.regler(lanceur_style=k), "search")
        V["menu"].append(reglage("rows-3", "Résultats rangés par sections", "Applications, Paramètres, Fichiers, Calcul, Commandes séparés",
                         droite=interrupteur(cfg.get("lanceur_sections", False), lambda on: self.regler(lanceur_sections=on))))
        CX = [("epure", "Épuré", "Heure fine en grand, fond flouté, compte en bas"), ("partage", "Partagé", "La photo à gauche, la connexion sur un panneau à droite"), ("multi", "Plusieurs comptes", "Les comptes en ligne en bas"),
              ("regie", "Régie", "Heure à la seconde, météo et rendez-vous, connexion à droite"), ("xiii", "XIII", "L'écran d'origine")]
        self.galerie(V["connexion"], "Écran de connexion", CX, cfg.get("connexion_modele", "xiii"), lambda k: self.regler(connexion_modele=k), "log-in")
        V["connexion"].append(reglage("log-in", "Appliquer à l'écran de connexion", "Mot de passe administrateur ; visible au prochain démarrage",
                         droite=bouton("Appliquer", None, "fantome", rappel=lambda: S.en_fond(theme.appliquer_connexion, lambda ok: self.toast("Écran de connexion mis à jour" if ok is True else "Annulé"), dict(self.cfg)))))
        for f in sorted(os.listdir(os.path.expanduser("~/.local/share/applications"))) if os.path.isdir(os.path.expanduser("~/.local/share/applications")) else []:
            if f.startswith("xiii-site-"):
                try: nom = next(l[5:].strip() for l in open(os.path.expanduser("~/.local/share/applications/" + f)) if l.startswith("Name="))
                except Exception: nom = f
                V["sites"].append(reglage("globe", nom, None, droite=bouton("Retirer", None, "fantome", rappel=lambda f=f: (subprocess.run(["xiii-site", "--retirer", f]), self.aller(self.page, False)))))
        V["sites"].append(reglage("pin", "Épingler un site web", "Il s'ouvre dans sa fenêtre, avec son icône et ses notifications dans la barre",
                         droite=bouton("Épingler…", None, "fantome", rappel=lambda: subprocess.Popen(["xiii-ctl", "epingler-site"]))))
        V["theme"].append(reglage("pipette", "Couleur d'accent tirée du fond d'écran", "Comme Windows 11 et Android ; suit chaque changement de fond",
                         droite=interrupteur(cfg.get("accent_fond", False), lambda on: self.regler(accent_fond=on))))
        V["theme"].append(reglage("droplets", "Matière Mica", "Barre et panneaux teintés par le fond d'écran flouté", droite=interrupteur(cfg.get("flou_panneaux", False), lambda on: self.regler(flou_panneaux=on))))
        V["texte"].append(reglage("shapes", "Icônes", "XIII, Fluent (Windows 11) ou Papirus ; les icônes XIII complètent celles qui manquent",
                         droite=deroulant([("xiii", "XIII"), ("fluent", "Fluent"), ("papirus", "Papirus")], cfg.get("icones_style", "xiii"), lambda v: self.regler(icones_style=v), 160)))
        def curseur(v):
            self.regler(curseur_style=v)
            if v == "bibata" and not any(os.path.isdir(d + "/Bibata-Modern-Classic") for d in ("/usr/share/icons", os.path.expanduser("~/.local/share/icons"))):
                S.en_fond(lambda: subprocess.run(["pkexec", "apt-get", "install", "-y", "bibata-cursor-theme"]).returncode,
                          lambda r: (self.regler(curseur_style="bibata"), self.toast("Curseurs Bibata installés")) if r == 0 else self.toast("Curseurs Bibata non installés"))
        V["texte"].append(reglage("mouse-pointer-2", "Curseurs", "XIII, Fluent ou Bibata (nets en 4K)",
                         droite=deroulant([("xiii", "XIII"), ("fluent", "Fluent"), ("bibata", "Bibata")], cfg.get("curseur_style", "xiii"), curseur, 160)))
        V["texte"].append(reglage("type", "Police de l'interface", "Inter, IBM Plex Sans ou Noto Sans",
                         droite=deroulant([("IBM Plex Sans", "IBM Plex Sans"), ("Inter", "Inter"), ("Noto Sans", "Noto Sans")], cfg.get("police", "IBM Plex Sans"), lambda v: self.regler(police=v), 180)))
        V["texte"].append(reglage("a-large-small", "Taille du texte", None, droite=deroulant([("0.9", "Petite"), ("1.0", "Normale"), ("1.15", "Grande")], str(cfg.get("taille_texte", 1.0)),
                                                                                    lambda v: self.regler(taille_texte=float(v)), 160)))
        V["texte"].append(reglage("wand-sparkles", "Animations calmes", "Durées de 150 à 250 ms, mouvement amorti ; « Animations » coupé = aucune animation",
                         droite=interrupteur(cfg.get("animations_douces", False), lambda on: self.regler(animations_douces=on))))
        V["texte"].append(reglage("volume-1", "Sons système feutrés", "Plus bas et plus doux", droite=interrupteur(cfg.get("sons_feutres", False), lambda on: self.regler(sons_feutres=on))))
        from .panneaux import TUILES_RAPIDES
        cach = set(cfg.get("centre_masquees") or [])
        V["notifs"].append(label("Réglages rapides affichés", "petit", "attenue", "volet-sous-titre", xalign=0))
        fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, column_spacing=6, row_spacing=6)
        for n in TUILES_RAPIDES:
            tb = Gtk.ToggleButton(label=n, active=n not in cach)
            tb.connect("toggled", lambda b, n=n: self.regler(centre_masquees=sorted((set(self.cfg.get("centre_masquees") or []) - {n}) if b.get_active() else (set(self.cfg.get("centre_masquees") or []) | {n}))))
            fl.append(tb)
        V["notifs"].append(fl)
        V["notifs"].append(info("Glisser une notification sur le côté l'efface ; elles sont regroupées par appli. Fonds sobres XIII : Paramètres › Fond d'écran."))


    def p_theme(self, c, cle):
        cfg = self.cfg; p = theme.palette(cfg)
        ap = self.apercu = ApercuBureau(cfg); c.append(ap)
        c.append(groupe_titre("Thème"))
        c.append(label("Survolez un thème ou une couleur pour l'essayer dans l'aperçu, cliquez pour l'adopter. Les mêmes thèmes que la Suite XIII : un choix s'applique aux applications, aux fenêtres, au terminal, au fond d'écran et au verrouillage.", "attenue", wrap=True))
        g = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, min_children_per_line=2, column_spacing=10, row_spacing=10, homogeneous=True)
        for k, n, d in theme.THEMES:
            b = Gtk.Button(); b.add_css_class("vignette"); b.set_tooltip_text(d)
            if cfg["theme"] == k: b.add_css_class("sel")
            v = boite(True, 4)
            v.append(apercu_theme(k, cfg["accent"], cfg))
            v.append(label(n, "gras", xalign=0.5))
            b.set_child(v); b.connect("clicked", lambda _b, k=k: self.regler(theme=k)); ap.suivre(b, theme=k); g.append(b)
        c.append(g)
        c.append(info(dict((k, d) for k, _, d in theme.THEMES).get(cfg["theme"], "") + ("" if not theme.SKINS.get(cfg["theme"], {}).get("acc") else " — ce thème impose sa couleur d'accent.")))
        im = theme.imitation(cfg)
        if im:
            c.append(reglage("sun-moon", "Apparence", "Mode clair ou sombre, comme dans " + ("Windows 11" if im == "onze" else "macOS") + " ; Auto suit le lever et le coucher du soleil",
                             droite=deroulant([("clair", "Clair"), ("sombre", "Sombre"), ("auto", "Auto")], cfg.get("imitation_apparence", "clair"), lambda v: self.regler(imitation_apparence=v), 160)))
            from . import imitation as IMIT
            ic = IMIT.icones(im, not p["clair"]); cu = IMIT.curseur(im)
            c.append(info(("Barre des tâches centrée, menu Démarrer, réglages rapides en bas à droite, fenêtres à boutons larges. " if im == "onze" else
                           "Barre des menus (Fichier, Édition… envoient les raccourcis à l'appli active), Dock, Launchpad (Super), Spotlight (Super + Espace), pastilles de fenêtre à gauche. ")
                          + "Icônes : %s · curseur : %s · police : %s. " % (ic or "XIII", cu or "XIII", "Selawik" if im == "onze" else "Inter")
                          + "Revenir à un thème XIII rend votre barre des tâches d'avant. Le nouveau curseur s'applique à la prochaine session."))
        # ---- thème perso
        c.append(groupe_titre("Thème perso"))
        tp = dict(cfg.get("theme_perso") or theme.DEPARTS[0])
        def maj(**kw):
            n = dict(tp); n.update(kw); self.regler(theme_perso=n, theme="perso")
        dep = boite(False, 6, "reglage"); dep.append(label("Départs", "reglage-titre", hexpand=True))
        for d_ in theme.DEPARTS:
            b = bouton(d_["name"], None, "fantome", taille=12, rappel=lambda d_=d_: self.regler(theme_perso=dict(d_), theme="perso")); ap.suivre(b, theme_perso=dict(d_), theme="perso"); dep.append(b)
        c.append(dep)
        def btn_couleur(cle_, titre, sous):
            dlg = Gtk.ColorDialog(with_alpha=False); cb = Gtk.ColorDialogButton(dialog=dlg)
            rg = Gdk.RGBA(); rg.parse(tp.get(cle_, "#888888")); cb.set_rgba(rg)
            def chg(btn, _p):
                x = btn.get_rgba(); hx = "#%02x%02x%02x" % (int(x.red * 255), int(x.green * 255), int(x.blue * 255))
                if hx != tp.get(cle_): maj(**{cle_: hx})
            cb.connect("notify::rgba", chg)
            c.append(reglage("palette", titre, sous, droite=cb))
        btn_couleur("bg", "Fond", "Fond des fenêtres et du bureau")
        btn_couleur("panel", "Panneaux", "Barres, menus, cartes (les teintes secondaires se déduisent)")
        btn_couleur("text", "Texte", "Le texte atténué et les bordures se déduisent")
        btn_couleur("accent", "Accent", "Actions principales, sélection, repères")
        c.append(reglage("square", "Arrondis", "", droite=deroulant([("s", "Petits"), ("m", "Moyens"), ("l", "Grands")], tp.get("radius", "m"), lambda v: maj(radius=v), 160)))
        c.append(reglage("layers", "Ombres", "", droite=deroulant([("s", "Discrètes"), ("m", "Normales"), ("l", "Profondes")], tp.get("shadow", "m"), lambda v: maj(shadow=v), 160)))
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 0.6, 0.02); sc.set_value(float(tp.get("glass", 0) or 0)); sc.set_size_request(220, -1)
        sc.connect("value-changed", lambda s: GLib.timeout_add(350, lambda v=s.get_value(): (maj(glass=round(v, 2)) if abs(v - sc.get_value()) < 1e-6 else None, False)[1]))
        c.append(reglage("droplet", "Transparence", "0 = opaque ; au-delà : verre (glassglow)", droite=sc))
        ie = boite(False, 8, "reglage"); ie.append(label("Fichier .xiii-theme.json (compatible avec la Suite XIII)", "reglage-titre", hexpand=True))
        ie.append(bouton("Importer…", None, "fantome", rappel=self.importer_theme)); ie.append(bouton("Exporter…", None, "fantome", rappel=lambda: self.exporter_theme(tp)))
        c.append(ie)
        # ---- accent
        c.append(groupe_titre("Couleur d'accent"))
        r = boite(False, 8, "reglage")
        fl = Gtk.FlowBox(max_children_per_line=14, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=6, hexpand=True)
        for n, hx in theme.ACCENTS:
            b = Gtk.Button(); b.add_css_class("pastille")
            if hx.lower() == cfg["accent"].lower(): b.add_css_class("sel")
            pr = Gtk.CssProvider(); pr.load_from_string("button { background: %s; }" % hx)
            b.get_style_context().add_provider(pr, 900); b.set_tooltip_text(n)
            b.connect("clicked", lambda _b, hx=hx: self.regler(accent=hx, accent_auto=False)); ap.suivre(b, accent=hx); fl.append(b)
        r.append(fl); c.append(r)
        dlg = Gtk.ColorDialog(with_alpha=False); cb = Gtk.ColorDialogButton(dialog=dlg)
        rg = Gdk.RGBA(); rg.parse(cfg["accent"]); cb.set_rgba(rg)
        def couleur(btn, _p):
            x = btn.get_rgba(); hx = "#%02x%02x%02x" % (int(x.red * 255), int(x.green * 255), int(x.blue * 255))
            if hx != self.cfg["accent"]: self.regler(accent=hx, accent_auto=False)
        cb.connect("notify::rgba", couleur)
        c.append(reglage("palette", "Couleur personnalisée", "Choisissez n'importe quelle couleur", droite=cb))
        c.append(reglage("swatch-book", "Changer le logo d'une application", "Plusieurs milliers d'icônes libres (Lucide, Tabler, Phosphor), couleur, trait et fond, ou une image",
                         droite=bouton("Ouvrir Icônes XIII", None, "fantome", rappel=lambda: S.detacher("xiii-icones"))))
        c.append(reglage("shapes", "Icônes XIII pour les logiciels tiers", "130 logos d'applis redessinés au trait XIII ; désactivez pour les logos d'origine",
                         droite=interrupteur(cfg.get("icones_tierces", True), lambda on: self.regler(icones_tierces=on))))
        c.append(reglage("pipette", "Assortir l'accent au fond d'écran", "L'accent prend la couleur dominante du fond d'écran, toujours lisible",
                         droite=interrupteur(cfg.get("accent_auto", False), lambda on: self.regler(accent_auto=on))))
        # ---- effets, typographie
        c.append(groupe_titre("Effets et typographie"))
        c.append(reglage("sparkles", "Effets de transparence (glassglow)", "Verre teinté, lueur ambre, action principale en pilule lumineuse",
                         droite=interrupteur(cfg["transparence"], lambda on: self.regler(transparence=on))))
        c.append(reglage("wand-sparkles", "Animations", "Ouverture des menus et panneaux, indicateur glissant de la barre des tâches", droite=interrupteur(cfg["animations"], lambda on: self.regler(animations=on))))
        c.append(reglage("app-window", "Animer les fenêtres", "Les fenêtres s'ouvrent depuis leur icône et y retournent",
                         droite=interrupteur(cfg.get("animations_fenetres", True), lambda on: self.regler(animations_fenetres=on))))
        c.append(reglage("droplets", "Flou derrière la barre et les panneaux (effet Mica)", "Le fond d'écran flouté transparaît sous la barre des tâches, la barre du haut et les panneaux, comme Windows 11. "
                         "Désactivé par défaut et sans effet en mode léger (vieux PC)", droite=interrupteur(cfg.get("flou_panneaux", False), lambda on: self.regler(flou_panneaux=on))))
        c.append(reglage("rows-3" if os.path.exists(theme.LUCIDE + "/rows-3.svg") else "list", "Densité", "Espacement des listes et réglages",
                         droite=deroulant([("compact", "Compacte"), ("normal", "Normale"), ("aere", "Aérée")], cfg.get("densite", "normal"), lambda v: self.regler(densite=v), 160)))
        c.append(reglage("type", "Taille et police du texte", "Space Grotesk pour les titres, IBM Plex pour le texte", clic=lambda: self.aller("texte")))
        c.append(groupe_titre("Partout"))
        c.append(reglage("log-in", "Écran de connexion et démarrage", "Aussi sur l'écran de connexion et au démarrage (mot de passe administrateur)",
                         droite=bouton("Appliquer", None, "pilule", rappel=lambda: S.en_fond(theme.appliquer_connexion, lambda ok: self.toast("Écran de connexion et démarrage mis à jour" if ok is True else "Annulé"), dict(self.cfg)))))
        anim = S.out(["plymouth-set-default-theme"]) or "xiii"
        c.append(reglage("clapperboard", "Animation de démarrage", "Appliquée : " + A.nom_lisible(anim), clic=lambda: self.aller("demarrage"),
                         droite=bouton("Aperçu", "play", "fantome", rappel=lambda: A.fenetre_apercu(self.win, A.nom_lisible(anim), theme=anim))))

    def importer_theme(self):
        d = Gtk.FileDialog(title="Importer un thème (.xiii-theme.json)")
        def fini(dlg, res):
            try:
                o = json.load(open(dlg.open_finish(res).get_path(), encoding="utf-8"))
                th = o.get("theme") if isinstance(o, dict) and o.get("format") == "xiii-theme" else o
                if not all(k in th for k in ("bg", "panel", "text", "accent")): raise ValueError
                self.regler(theme_perso={k: th[k] for k in ("name", "bg", "panel", "text", "accent", "radius", "shadow", "glass") if k in th}, theme="perso")
                self.toast("Thème « %s » importé" % th.get("name", "perso"))
            except GLib.Error:
                pass
            except Exception:
                self.toast("Ce fichier n'est pas un thème XIII")
        d.open(self.win, None, fini)

    def exporter_theme(self, tp):
        nom = re.sub(r"[^\w\- ]+", "", tp.get("name") or "theme") or "theme"
        d = Gtk.FileDialog(title="Exporter le thème", initial_name=nom + ".xiii-theme.json")
        def fini(dlg, res):
            try: f = dlg.save_finish(res)
            except GLib.Error: return
            json.dump({"format": "xiii-theme", "version": 1, "theme": tp}, open(f.get_path(), "w"), ensure_ascii=False, indent=2)
            self.toast("Thème exporté — importable dans la Suite XIII (Réglages › Affichage › Thème perso)")
        d.save(self.win, None, fini)

    def p_fond(self, c, cle):
        cfg = self.cfg
        video = cfg["fond"].lower().endswith((".mp4", ".webm", ".mkv", ".mov", ".m4v"))
        if video:
            m = Gtk.MediaFile.new_for_filename(cfg["fond"]); m.set_loop(True); m.set_muted(True); m.play()
            pic = Gtk.Picture.new_for_paintable(m); pic.set_size_request(640, 260); pic.set_content_fit(Gtk.ContentFit.COVER)
        else:
            pic = Gtk.Picture(content_fit=Gtk.ContentFit.COVER); pic.set_size_request(640, 260); vu = cfg.get("fond_dynamique")
            from . import fonds_dynamiques as FD
            if vu: S.en_fond(lambda: FD.image(FD.phase(lat=cfg.get("meteo_lat", 48.85), lon=cfg.get("meteo_lon", 2.35)), vu), lambda f: pic.set_filename(f) if isinstance(f, str) else None)
            else: pic = vignette(cfg["fond"], 640, 260)
        f = Gtk.Frame(); f.set_child(pic); c.append(f)
        c.append(reglage("orbit" if os.path.exists(theme.LUCIDE + "/orbit.svg") else "image", "Choisir en anneau", "Les fonds tournent autour d'un grand aperçu, en plein écran (flèches, molette, Entrée)",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-fonds"))))
        c.append(groupe_titre("Fond dynamique"))
        from . import fonds_dynamiques as FD
        th = cfg.get("fond_dynamique") or ""
        c.append(reglage("sunrise" if os.path.exists(theme.LUCIDE + "/sunrise.svg") else "sun", "Fond qui suit le soleil",
                         "Paysage vivant : il suit aussi la météo et la lune, avec nuages, oiseaux, pluie et neige. Les autres changent à l'aube, au crépuscule et la nuit. Ville : %s" % (cfg.get("meteo_ville") or "votre ville"),
                         droite=deroulant([("", "Désactivé")] + list(FD.THEMES.items()), th, lambda v: self.regler(fond_dynamique=v), 180)))
        if th:
            fl2 = Gtk.FlowBox(max_children_per_line=4, min_children_per_line=4, selection_mode=Gtk.SelectionMode.NONE, column_spacing=8, homogeneous=True)
            actuelle = FD.phase(lat=cfg.get("meteo_lat", 48.85), lon=cfg.get("meteo_lon", 2.35))
            for ph in FD.PHASES:
                v = boite(True, 4); im = Gtk.Picture(); im.set_size_request(150, 84); im.set_content_fit(Gtk.ContentFit.COVER); v.append(im)
                v.append(label(FD.NOMS[ph] + ("  ● maintenant" if ph == actuelle else ""), "petit", "accent" if ph == actuelle else "attenue", xalign=.5)); fl2.append(v)
                S.en_fond(lambda ph=ph: FD.image(ph, th), lambda f, im=im: im.set_filename(f) if isinstance(f, str) else None)
            c.append(fl2)
            lev, cou = FD.soleil(datetime.date.today(), cfg.get("meteo_lat", 48.85), cfg.get("meteo_lon", 2.35))
            if lev is not None:
                c.append(info("Aujourd'hui : lever vers %dh%02d, coucher vers %dh%02d. La ville se règle dans Widgets › Météo." % (int(lev), int(lev % 1 * 60), int(cou), int(cou % 1 * 60))))
        c.append(groupe_titre("Images récentes et fonds XIII"))
        fl = Gtk.FlowBox(max_children_per_line=5, min_children_per_line=3, selection_mode=Gtk.SelectionMode.NONE, column_spacing=8, row_spacing=8, homogeneous=True)
        for p in sorted(glob.glob(config.FONDS + "/*.png") + glob.glob(config.FONDS + "/*.jpg")) + sorted(glob.glob(FONDS_PERSO + "/*")):
            if "connexion" in p: continue
            b = Gtk.Button(); b.add_css_class("vignette")
            if p == cfg["fond"] and not cfg.get("fond_dynamique"): b.add_css_class("sel")
            im = vignette(p, 160, 90)
            b.set_child(im); b.set_tooltip_text(os.path.basename(p)); b.connect("clicked", lambda _b, p=p: self.regler(fond=p, fond_dynamique="")); fl.append(b)
        c.append(fl)
        c.append(reglage("image", "Choisir une photo", "JPG, PNG, WebP…", droite=bouton("Parcourir les photos", None, "pilule", rappel=lambda: self.choisir_image("fond"))))
        c.append(groupe_titre("Animation"))
        leger = theme._leger()
        c.append(reglage("wind", "Fond animé", ("L'image dérive très lentement sous une lueur de l'accent. " +
                         ("Déconseillé sur ce PC (rendu sans carte 3D) : " if leger else "") + "En pause sur batterie et en mode Tournage."),
                         droite=interrupteur(cfg.get("fond_anime", False), lambda on: self.regler(fond_anime=on))))
        c.append(reglage("clapperboard", "Vidéo en fond d'écran", "Une boucle vidéo (MP4, WebM…) sans le son ; en pause sur batterie",
                         droite=bouton("Choisir une vidéo", None, "fantome", rappel=lambda: self.choisir_image("fond", video=True))))
        c.append(reglage("sparkles", "Fond assorti au thème", "Fond du thème « %s », lueur de l'accent, logo XIII en filigrane — suit les changements de thème" % theme.NOMS_THEMES.get(cfg["theme"], cfg["theme"]),
                         droite=bouton("Utiliser", None, "fantome", rappel=lambda: S.en_fond(theme.fond_theme, lambda f: self.regler(fond=f, fond_dynamique="") if isinstance(f, str) else None, dict(self.cfg)))))
        if not video: c.append(reglage("move-horizontal", "Ajustement", "", droite=deroulant([("fill", "Remplir"), ("fit", "Ajuster"), ("stretch", "Étirer"), ("center", "Centrer"), ("tile", "Mosaïque")],
                                                                                cfg["fond_mode"], lambda v: self.regler(fond_mode=v))))

    def choisir_image(self, cle, video=False):
        d = Gtk.FileDialog(title="Choisir une vidéo" if video else "Choisir une image")
        ff = Gtk.FileFilter(); ff.set_name("Vidéos" if video else "Images"); ff.add_mime_type("video/*" if video else "image/*")
        st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); d.set_filters(st)
        def fini(dlg, res):
            try: f = dlg.open_finish(res)
            except Exception: return
            os.makedirs(FONDS_PERSO, exist_ok=True)
            dest = os.path.join(FONDS_PERSO, os.path.basename(f.get_path()))
            try: shutil.copy(f.get_path(), dest)
            except Exception: dest = f.get_path()
            self.regler(**dict({cle: dest}, **({"fond_dynamique": ""} if cle == "fond" else {})))          # une image choisie remplace le paysage
        d.open(self.win, None, fini)

    def p_verrou(self, c, cle):
        cfg = self.cfg
        pic = vignette(cfg["verrou_fond"], 640, 220)
        f = Gtk.Frame(); f.set_child(pic); c.append(f)
        c.append(reglage("image", "Image de l'écran de verrouillage", "", droite=bouton("Parcourir", None, "pilule", rappel=lambda: self.choisir_image("verrou_fond"))))
        c.append(reglage("image", "Utiliser le fond d'écran actuel", "", droite=bouton("Utiliser", None, "fantome", rappel=lambda: self.regler(verrou_fond=cfg["fond"]))))
        c.append(reglage("timer", "Verrouillage automatique", "Délai et options", clic=lambda: self.aller("alimentation")))
        c.append(reglage("lock", "Verrouiller maintenant", "Super + L", droite=bouton("Verrouiller", None, "fantome", rappel=lambda: S.detacher("xiii-verrou"))))
        c.append(groupe_titre("Widgets sur l'écran verrouillé"))
        dispo = bool(glob.glob("/usr/lib/xiii/gtk4ls/lib/libgtk4-layer-shell.so.*"))
        c.append(reglage("layout-dashboard", "Écran verrouillé XIII", "Horloge, date et widgets ci-dessous" if dispo else "Indisponible sur ce PC : écran verrouillé classique",
                         droite=interrupteur(cfg.get("verrou_xiii", True) and dispo, lambda v: self.regler(verrou_xiii=v))))
        from .verrou import WIDGETS as VW
        choix = cfg.get("verrou_widgets", [k for k, _ in VW])
        for k, nom in VW:
            c.append(reglage({"meteo": "cloud-sun", "agenda": "calendar-clock", "batterie": "battery-medium", "media": "music"}[k], nom, None,
                             droite=interrupteur(k in choix, lambda v, k=k: self.regler(verrou_widgets=[x for x, _ in VW if (x == k and v) or (x != k and x in cfg.get("verrou_widgets", [y for y, _ in VW]))]))))
        # ---- écran de connexion (au démarrage, avant d'ouvrir la session)
        c.append(groupe_titre("Écran de connexion"))
        av = cfg.get("connexion_avatar")
        r = reglage("circle-user-round", "Photo de profil", "Affichée en rond au-dessus du mot de passe",
                    droite=bouton("Choisir…", None, "fantome", rappel=lambda: self.choisir_image("connexion_avatar")))
        if av and os.path.exists(av):
            im = vignette(av, 44, 44); im.add_css_class("avatar-rond"); im.set_overflow(Gtk.Overflow.HIDDEN); r.prepend(im)
        c.append(r)
        c.append(reglage("image", "Image de fond", os.path.basename(cfg.get("connexion_image") or "") or "Fond d'écran du bureau (ou fond XIII du thème)",
                         droite=bouton("Choisir…", None, "fantome", rappel=lambda: self.choisir_image("connexion_image"))))
        c.append(reglage("droplets", "Fond flouté", "Image adoucie pour mettre le formulaire en valeur",
                         droite=interrupteur(cfg.get("connexion_flou", False), lambda on: self.regler(connexion_flou=on))))
        c.append(reglage("align-horizontal-justify-center", "Position du formulaire", "",
                         droite=deroulant([("gauche", "À gauche"), ("centre", "Au centre"), ("droite", "À droite")], cfg.get("connexion_position", "centre"), lambda v: self.regler(connexion_position=v))))
        c.append(reglage("clock", "Horloge", "",
                         droite=deroulant([("%H:%M  ·  %a %d %b", "14:30 · dim. 22 nov."), ("%H:%M", "14:30"), ("%H:%M:%S", "14:30:05"), ("%A %d %B  ·  %H:%M", "dimanche 22 novembre · 14:30")],
                                          cfg.get("connexion_horloge", "%H:%M  ·  %a %d %b"), lambda v: self.regler(connexion_horloge=v), 260)))
        c.append(reglage("log-in", "Appliquer à l'écran de connexion", "Mot de passe administrateur ; visible au prochain démarrage",
                         droite=bouton("Appliquer", None, "pilule", rappel=lambda: S.en_fond(theme.appliquer_connexion, lambda ok: self.toast("Écran de connexion mis à jour" if ok is True else "Annulé"), dict(self.cfg)))))

    def p_barre(self, c, cle):
        cfg = self.cfg
        c.append(groupe_titre("Position et forme"))
        c.append(reglage("move", "Position", "Bord de l'écran où se trouve la barre des tâches",
                         droite=deroulant([("bas", "En bas"), ("haut", "En haut"), ("gauche", "À gauche"), ("droite", "À droite")], cfg.get("barre_position", "bas"), lambda v: self.regler(barre_position=v), 180)))
        forme = "sans" if cfg.get("barre_masquee") else cfg.get("barre_forme", "classique")
        def chg_forme(v):
            if v == "sans": self.regler(barre_masquee=True, haut_applis=True)
            else: self.regler(barre_forme=v, barre_masquee=False)
        c.append(reglage("panel-bottom", "Forme", "Classique, Flottante, Dock, Île dynamique ou Sans barre",
                         droite=deroulant([("classique", "Classique"), ("flottante", "Flottante"), ("pilule", "Pilule"), ("dock", "Dock"), ("ile", "Île dynamique"), ("sans", "Sans barre")], forme, chg_forme, 180)))
        if cfg.get("barre_forme") == "dock" and not cfg.get("barre_masquee"):
            c.append(reglage("eye", "Dock : se cacher tout seul", "Il apparaît quand la souris touche le bord de l'écran",
                             droite=interrupteur(cfg.get("dock_masquage", True), lambda on: self.regler(dock_masquage=on))))
            c.append(reglage("zoom-in", "Dock : grossir les icônes au survol", "", droite=interrupteur(cfg.get("dock_grossissement", True), lambda on: self.regler(dock_grossissement=on))))
            c.append(reglage("arrow-up-from-line", "Dock : rebond au lancement", "L'icône sautille jusqu'à l'ouverture de la fenêtre",
                             droite=interrupteur(cfg.get("dock_rebond", True), lambda on: self.regler(dock_rebond=on))))
        if cfg.get("barre_forme") == "ile" and not cfg.get("barre_masquee"):
            c.append(reglage("mouse-pointer", "Île : s'ouvrir au survol", "Sinon, elle s'ouvre d'un clic (ou Super + Maj + I)",
                             droite=interrupteur(cfg.get("ile_survol", True), lambda on: self.regler(ile_survol=on))))
            for k, ic, t, d in (("ile_minuteur", "timer", "Île : minuteur", "+1 / +5 / +15 min, compte à rebours dans la pilule, sonnerie à la fin"),
                                ("ile_tally", "radio-tower", "Île : tally", "Caméra au programme (rouge) et en preview (vert) quand Tally XIII tourne"),
                                ("ile_media", "music", "Île : lecture en cours", "Morceau ou vidéo en cours, avec ses boutons"),
                                ("ile_meteo", "cloud-sun", "Île : météo", "")):
                c.append(reglage(ic, t, d, droite=interrupteur(cfg.get(k, True), lambda on, k=k: self.regler(**{k: on}))))
        c.append(reglage("maximize-2", "Taille", "Hauteur de la barre et taille des icônes d'applications (toutes les formes, Dock compris)",
                         droite=deroulant([("petite", "Petite"), ("normale", "Normale"), ("grande", "Grande")], cfg.get("barre_taille", "normale"), lambda v: self.regler(barre_taille=v), 180)))
        if cfg.get("barre_forme") not in ("dock", "ile") and not cfg.get("barre_masquee"):
            c.append(reglage("eye", "Masquer automatiquement la barre des tâches", "Elle apparaît quand la souris touche le bord de l'écran (comme Windows et macOS)",
                             droite=interrupteur(cfg.get("barre_auto", False), lambda on: self.regler(barre_auto=on))))
        c.append(groupe_titre("Afficher la barre des tâches"))
        c.append(reglage("eye-off", "Cacher complètement la barre des tâches", "Applis par Super + Espace, Alt + Tab, ou leurs icônes dans la barre du haut (option ci-dessous)",
                         droite=interrupteur(cfg.get("barre_masquee", False), lambda on: self.regler(barre_masquee=on, **({"haut_applis": True} if on else {})))))
        c.append(reglage("clapperboard", "Cacher dans les modes Production, Fiction et Multicam", "Les applis ouvertes s'affichent alors en tuiles sur l'accueil du mode",
                         droite=interrupteur(cfg.get("barre_modes_masquee", True), lambda on: self.regler(barre_modes_masquee=on))))
        c.append(reglage("panel-top", "Applis ouvertes dans la barre du haut", "Petites icônes à gauche de Rechercher : un clic réduit ou rouvre la fenêtre",
                         droite=interrupteur(cfg.get("haut_applis", False), lambda on: self.regler(haut_applis=on))))
        c.append(groupe_titre("Éléments de la barre des tâches"))
        c.append(reglage("clapperboard", "Barre Tournage", "En Tournage : timecode, caméra au programme, micro, cartes et batterie dans la barre",
                         droite=interrupteur(cfg.get("barre_tournage", True), lambda on: self.regler(barre_tournage=on))))
        c.append(info("Glissez une icône de la barre (ou du menu Démarrer) sur une autre pour changer l'ordre des applis épinglées."))
        c.append(reglage("search", "Recherche", "Bouton de recherche à côté de Démarrer", droite=interrupteur(cfg["barre_recherche"], lambda on: self.regler(barre_recherche=on))))
        c.append(reglage("cloud-sun", "Météo", "Température et ciel à gauche de la barre", droite=interrupteur(cfg["barre_meteo"], lambda on: self.regler(barre_meteo=on))))
        c.append(reglage("bell-dot", "Pastille de notifications", "", droite=interrupteur(cfg["barre_badge"], lambda on: self.regler(barre_badge=on))))
        c.append(reglage("app-window", "Aperçu des fenêtres au survol", "Liste des fenêtres d'une application en passant la souris", droite=interrupteur(cfg.get("apercu_survol", True), lambda on: self.regler(apercu_survol=on))))
        c.append(groupe_titre("Comportement"))
        c.append(reglage("panel-bottom", "Alignement", "Position du bouton Démarrer et des applications",
                         droite=deroulant([("centre", "Centré"), ("gauche", "À gauche")], cfg["barre_alignement"], lambda v: self.regler(barre_alignement=v))))
        c.append(reglage("app-window", "Style de la barre des tâches", "Icônes seules (Windows 11) ou onglets avec le titre de la fenêtre",
                         droite=deroulant([("icones", "Icônes"), ("onglets", "Onglets")], cfg.get("barre_style", "icones"), lambda v: self.regler(barre_style=v))))
        c.append(groupe_titre("Applications épinglées"))
        self.liste_epingles(c, "epingles")

    def liste_epingles(self, c, cle):
        L = list(self.cfg[cle])
        for i, idd in enumerate(L):
            a = apps.par_id(idd)
            if not a: continue
            dr = boite(False, 4)
            def bouger(i=i, d=0):
                L2 = list(self.cfg[cle]); j = i + d
                if 0 <= j < len(L2): L2[i], L2[j] = L2[j], L2[i]; self.regler(**{cle: L2}); self.aller(self.page, False)
            def retirer(idd=idd):
                L2 = [x for x in self.cfg[cle] if x != idd]; self.regler(**{cle: L2}); self.aller(self.page, False)
            dr.append(bouton(None, "chevron-up", "plat", taille=14, tip="Monter", rappel=lambda i=i: bouger(i, -1)))
            dr.append(bouton(None, "chevron-down", "plat", taille=14, tip="Descendre", rappel=lambda i=i: bouger(i, 1)))
            dr.append(bouton(None, "pin-off", "plat", taille=14, tip="Désépingler", rappel=retirer))
            c.append(reglage(None, a.get_display_name(), None, droite=dr, gicon=a.get_icon()))
        c.append(info("Pour épingler : clic droit sur une application dans le menu Démarrer."))

    def p_demarrer(self, c, cle):
        cfg = self.cfg
        c.append(reglage("maximize-2", "Taille du menu", "Plus grand : plus d'applications épinglées visibles d'un coup",
                         droite=deroulant([("compact", "Compacte"), ("normal", "Normale"), ("grand", "Grande")], self.cfg.get("menu_taille", "normal"), lambda v: self.regler(menu_taille=v))))
        c.append(reglage("history", "Afficher les fichiers récents (Recommandés)", "", droite=interrupteur(cfg["menu_recommandes"], lambda on: self.regler(menu_recommandes=on))))
        c.append(reglage("layout-grid", "Affichage de « Toutes les applications »", "",
                         droite=deroulant([("categories", "Par catégories"), ("az", "Liste A – Z")], cfg["menu_vue"], lambda v: self.regler(menu_vue=v))))
        c.append(groupe_titre("Épinglées dans le menu"))
        self.liste_epingles(c, "menu_epingles")

    def p_widgets(self, c, cle):
        from .widgets import WIDGETS
        actifs = list(self.cfg["widgets"]); noms = {w[0]: w for w in WIDGETS}
        c.append(info("Les widgets s'ouvrent d'un clic sur la météo, à gauche de la barre des tâches. Les widgets Suite XIII lisent les fichiers .xiii.json exportés depuis la suite (dossiers ~/XIII, Téléchargements, Documents)."))
        c.append(groupe_titre("Widgets affichés"))
        for i, k in enumerate(actifs):
            if k not in noms: continue
            _, nom, ic, desc = noms[k]
            dr = boite(False, 4)
            def bouger(i=i, d=0):
                L = list(self.cfg["widgets"]); j = i + d
                if 0 <= j < len(L): L[i], L[j] = L[j], L[i]; self.regler(widgets=L); self.aller("widgets", False)
            dr.append(bouton(None, "chevron-up", "plat", taille=14, tip="Monter", rappel=lambda i=i: bouger(i, -1)))
            dr.append(bouton(None, "chevron-down", "plat", taille=14, tip="Descendre", rappel=lambda i=i: bouger(i, 1)))
            dr.append(interrupteur(True, lambda on, k=k: (self.regler(widgets=[x for x in self.cfg["widgets"] if x != k]), self.aller("widgets", False))))
            c.append(reglage(ic, nom, desc, droite=dr))
        autres = [w for w in WIDGETS if w[0] not in actifs]
        if autres:
            c.append(groupe_titre("Autres widgets"))
            for k, nom, ic, desc in autres:
                c.append(reglage(ic, nom, desc, droite=interrupteur(False, lambda on, k=k: (self.regler(widgets=self.cfg["widgets"] + [k]), self.aller("widgets", False)))))
        c.append(reglage("cloud-sun", "Ville de la météo", self.cfg["meteo_ville"], clic=lambda: self.aller("meteo")))
        # ---- widgets posés sur le bureau
        c.append(groupe_titre("Sur le bureau"))
        c.append(info("Épinglez des widgets en colonne, en haut à droite du bureau : toujours visibles, sous les fenêtres."))
        sb = list(self.cfg.get("widgets_bureau", []))
        for k, nom, ic, desc in WIDGETS:
            c.append(reglage(ic, nom, None, droite=interrupteur(k in sb, lambda on, k=k: (self.regler(widgets_bureau=[x for x in self.cfg.get("widgets_bureau", []) if x != k] + ([k] if on else []))))))
        c.append(groupe_titre("Compte à rebours"))
        e_nom = Gtk.Entry(text=self.cfg.get("compte_nom") or "", placeholder_text="Nom (ex. Tournage Concert Dôme)", hexpand=True)
        e_date = Gtk.Entry(text=self.cfg.get("compte_date") or "", placeholder_text="AAAA-MM-JJ", width_chars=12)
        def ok(*_):
            d = e_date.get_text().strip()
            try:
                if d: datetime.date.fromisoformat(d)
            except ValueError:
                self.toast("Date à écrire sous la forme 2026-12-31"); return
            self.regler(compte_nom=e_nom.get_text().strip(), compte_date=d); self.toast("Compte à rebours enregistré")
        r = boite(False, 8, "reglage"); r.append(e_nom); r.append(e_date); r.append(bouton("Enregistrer", None, "pilule", rappel=ok)); c.append(r)
        c.append(info("Laissez la date vide pour compter jusqu'au premier jour du projet actif (fiche projet de la Suite XIII)."))

    def p_bureau(self, c, cle):
        from .vues import ACTIONS_COINS
        cfg = self.cfg
        c.append(groupe_titre("Bureau"))
        c.append(reglage("monitor", "Icônes sur le bureau", "Contenu du dossier Bureau, glisser-déposer, clic droit", droite=interrupteur(cfg.get("icones_bureau", True), lambda on: self.regler(icones_bureau=on))))
        c.append(groupe_titre("Coins actifs"))
        coins = dict(cfg.get("coins", {}))
        for k, n in (("hg", "Coin supérieur gauche"), ("hd", "Coin supérieur droit"), ("bg", "Coin inférieur gauche"), ("bd", "Coin inférieur droit")):
            c.append(reglage("mouse-pointer-click", n, None, droite=deroulant(ACTIONS_COINS, coins.get(k, "rien"),
                                                                                lambda v, k=k: self.regler(coins=dict(self.cfg.get("coins", {}), **{k: v})), 220)))
        c.append(groupe_titre("Écran de veille"))
        c.append(reglage("timer", "Écran de veille", "Affiché après inactivité, avant le verrouillage",
                         droite=deroulant([("aucun", "Aucun"), ("horloge", "Horloge plateau"), ("mire", "Mire de barres"), ("conducteur", "Conducteur CONDUCO"), ("flip", "Horloge à volets"), ("logo", "Logo XIII flottant"), ("video", "Vidéo en boucle")],
                                          cfg.get("veille_mode", "horloge"), lambda v: self.regler(veille_mode=v), 220)))
        def choisir_video(dossier):
            d = Gtk.FileDialog(title="Vidéo de l'écran de veille" if not dossier else "Dossier de vidéos (une au hasard)")
            fin = (lambda d, r: self.regler(veille_video=d.select_folder_finish(r).get_path())) if dossier else (lambda d, r: self.regler(veille_video=d.open_finish(r).get_path()))
            def ok(d, r):
                try: fin(d, r); self.toast("Vidéo de veille : " + os.path.basename(self.cfg.get("veille_video", "")))
                except Exception: pass
            (d.select_folder if dossier else d.open)(self.win, None, ok)
        vv = boite(False, 6); vv.append(bouton("Un fichier…", None, "fantome", rappel=lambda: choisir_video(False))); vv.append(bouton("Un dossier…", None, "fantome", rappel=lambda: choisir_video(True)))
        c.append(reglage("film", "Vidéo de veille", os.path.basename(cfg.get("veille_video") or "") or "Aucune vidéo choisie", droite=vv))
        c.append(reglage("timer", "Délai", None, droite=deroulant([(str(s), t) for s, t in ((60, "1 minute"), (180, "3 minutes"), (300, "5 minutes"), (600, "10 minutes"))],
                                                                  str(cfg.get("veille_delai", 300)), lambda v: self.regler(veille_delai=int(v)))))
        c.append(reglage("eye", "Aperçu", None, droite=bouton("Voir", None, "fantome", rappel=lambda: S.detacher(["xiii-veille", self.cfg.get("veille_mode", "horloge")]))))

    def p_haut(self, c, cle):
        cfg = self.cfg
        c.append(reglage("layout-grid", "Applis ouvertes", "Petites icônes à gauche de Rechercher : un clic réduit ou rouvre la fenêtre",
                         droite=interrupteur(cfg.get("haut_applis", False), lambda on: self.regler(haut_applis=on))))
        c.append(reglage("app-window", "Titre de la fenêtre active", "Affiché à gauche de la barre du haut", droite=interrupteur(cfg["haut_titre"], lambda on: self.regler(haut_titre=on))))
        c.append(reglage("clock", "Afficher les secondes", "", droite=interrupteur(cfg["haut_secondes"], lambda on: self.regler(haut_secondes=on))))
        c.append(reglage("clock", "Format 24 heures", "", droite=interrupteur(cfg["horloge_24h"], lambda on: self.regler(horloge_24h=on))))
        c.append(reglage("battery-full", "Pourcentage de batterie", "", droite=interrupteur(cfg["haut_pourcentage"], lambda on: self.regler(haut_pourcentage=on))))
        c.append(reglage("wifi", "Style des indicateurs", "Wi-Fi, son et batterie : icône, rond (jauge), barre, pourcentage ou minimal",
                         droite=deroulant([("icone", "Icône"), ("rond", "Rond"), ("barre", "Barre"), ("pourcentage", "Pourcentage"), ("minimal", "Minimal")],
                                          cfg.get("indic_style", "icone"), lambda v: self.regler(indic_style=v))))
        c.append(reglage("minimize-2", "Petites icônes de notification", "Wi-Fi, son, batterie et icônes des applis en fond (Discord, Steam…) plus discrètes",
                         droite=interrupteur(cfg.get("notif_petites", True), lambda on: self.regler(notif_petites=on))))
        c.append(reglage("film", "Horloge timecode", "HH:MM:SS:II au centre de la barre", droite=interrupteur(cfg.get("timecode", False), lambda on: self.regler(timecode=on))))
        c.append(info("Clic gauche sur une icône de la barre du haut : réglage rapide. Clic droit : la page complète des paramètres."))

    def p_polices(self, c, cle):
        cfg = self.cfg
        fams = sorted({f.get_name() for f in Gtk.Label().get_pango_context().list_families()})
        choix = [f for f in ("IBM Plex Sans", "Noto Sans", "DejaVu Sans", "Cantarell", "Liberation Sans", "Ubuntu") if f in fams] or fams[:10]
        if cfg["police"] not in choix: choix.insert(0, cfg["police"])
        c.append(reglage("type", "Police de l'interface", "", droite=deroulant([(f, f) for f in choix], cfg["police"], lambda v: self.regler(police=v), 240)))
        self.p_texte(c, cle)

    def p_texte(self, c, cle):
        cfg = self.cfg
        ex = label("Aperçu : Portez ce vieux whisky au juge blond qui fume.", wrap=True); c.append(boite(False, 0, "reglage")); c.get_last_child().append(ex)
        c.append(reglage("type", "Taille du texte", "Agrandit le texte des applications", droite=dim(curseur(cfg["taille_texte"] * 100, lambda v: self.regler(taille_texte=round(v / 100, 2)), 80, 160, 5, 600), 280)))

    def p_curseur(self, c, cle):
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "Appliquée à la prochaine connexion pour toutes les applications",
                         droite=deroulant([(str(s), n) for s, n in ((24, "Normale"), (32, "Grande"), (48, "Très grande"), (64, "Énorme"))], str(self.cfg["curseur_taille"]),
                                          lambda v: self.regler(curseur_taille=int(v)))))

    def p_demarrage(self, c, cle):
        cur = S.out(["plymouth-set-default-theme"]) or "xiii"
        # animation appliquée : son nom, une image et l'aperçu en grand
        h = boite(False, 14, "carte")
        vg = A.vignette(cur)
        if vg:
            pic = Gtk.Picture.new_for_filename(vg); pic.set_content_fit(Gtk.ContentFit.CONTAIN); pic.set_size_request(200, 112); pic.add_css_class("miniature"); pic.add_css_class("apercu-noir"); h.append(pic)
        col = boite(True, 4, valign=Gtk.Align.CENTER, hexpand=True)
        col.append(label("Animation de démarrage appliquée", "petit", "attenue")); col.append(label(A.nom_lisible(cur), "gras"))
        col.append(label("Elle s'affiche au prochain démarrage, avant l'écran de connexion.", "petit", "attenue", wrap=True))
        rb = boite(False, 6); rb.append(bouton("Aperçu", "play", "pilule", rappel=lambda: A.fenetre_apercu(self.win, A.nom_lisible(cur), theme=cur)))
        rb.append(bouton("Importer une vidéo ou un GIF…", "upload", "fantome", rappel=lambda: S.detacher("xiii-demarrage"))); col.append(rb); h.append(col)
        c.append(h)
        from .lancement_boot import VARIANTES as LANCEMENTS
        c.append(groupe_titre("Lancement XIII"))
        g0 = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for nom, titre, desc in LANCEMENTS:
            th = "xiii-lancement-" + nom; d = "/usr/share/plymouth/themes/" + th
            imgs = sorted(glob.glob(d + "/f-*.png"))
            if not imgs: continue
            carte = boite(True, 6, "carte")
            pic = Gtk.Picture.new_for_filename(imgs[len(imgs) * 3 // 4]); pic.set_content_fit(Gtk.ContentFit.COVER); pic.set_size_request(220, 124); pic.add_css_class("miniature"); carte.append(pic)
            carte.append(label(titre + ("  ✓" if cur == th else ""), "gras")); carte.append(label(desc, "petit", "attenue", wrap=True))
            rb = boite(False, 6)
            rb.append(bouton("Aperçu", "play", "fantome", rappel=lambda th=th, t=titre: A.fenetre_apercu(self.win, t, theme=th)))
            rb.append(bouton("Actuelle" if cur == th else "Utiliser", None, "pilule" if cur == th else "fantome", rappel=lambda th=th: self.appliquer_animation(th)))
            carte.append(rb); g0.append(carte)
        c.append(g0)
        from .ascii_boot import VARIANTES
        c.append(groupe_titre("Logo XIII en ASCII"))
        g = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for nom, titre, desc in VARIANTES:
            th = "xiii-ascii-" + nom; d = "/usr/share/plymouth/themes/" + th
            imgs = sorted(glob.glob(d + "/f-*.png"))
            carte = boite(True, 6, "carte")
            if imgs:
                pic = Gtk.Picture.new_for_filename(imgs[len(imgs) * 2 // 3]); pic.set_content_fit(Gtk.ContentFit.COVER); pic.set_size_request(220, 124); pic.add_css_class("miniature"); carte.append(pic)
            carte.append(label(titre + ("  ✓" if cur == th else ""), "gras")); carte.append(label(desc, "petit", "attenue", wrap=True))
            rb = boite(False, 6)
            rb.append(bouton("Aperçu", "play", "fantome", rappel=lambda th=th, t=titre: A.fenetre_apercu(self.win, t, theme=th)))
            rb.append(bouton("Actuelle" if cur == th else "Utiliser", None, "pilule" if cur == th else "fantome", rappel=lambda th=th: self.appliquer_animation(th)))
            carte.append(rb); g.append(carte)
        c.append(g)
        # ---- store d'animations (façon Bazzite)
        cat = A.catalogue()
        c.append(groupe_titre("Store d'animations (%d)" % len(cat)))
        if not cat:
            c.append(info("Le catalogue d'animations n'est pas disponible sur cette version : faites une mise à jour d'OS XIII."))
            return
        c.append(info("Animations libres de la collection adi1090x (licence GPL). Survolez une vignette pour la voir bouger, « Aperçu » pour la voir en grand."))
        g2 = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for t in cat:
            carte = boite(True, 6, "carte")
            lec = A.Lecteur(220, 124); lec.add_css_class("miniature"); carte.append(lec)
            def charger(lec=lec, url=t["apercu"]):
                S.en_fond(A.apercu_local, lambda f, lec=lec: lec.gif(f, jouer=False) if isinstance(f, str) else None, url)
            charger()
            mv = Gtk.EventControllerMotion()
            mv.connect("enter", lambda *_ , lec=lec, url=t["apercu"]: lec.gif(os.path.join(A.CACHE, os.path.basename(url))) if os.path.exists(os.path.join(A.CACHE, os.path.basename(url))) else None)
            mv.connect("leave", lambda *_ , lec=lec, url=t["apercu"]: (lec.stop(), lec.gif(os.path.join(A.CACHE, os.path.basename(url)), jouer=False)) if os.path.exists(os.path.join(A.CACHE, os.path.basename(url))) else None)
            lec.add_controller(mv)
            ok = A.installe(t["dossier"])
            carte.append(label(t["nom"] + ("  ✓" if cur == t["dossier"] else ""), "gras"))
            rb = boite(False, 6)
            rb.append(bouton("Aperçu", "play", "fantome", rappel=lambda t=t: S.en_fond(A.apercu_local, lambda f, t=t: A.fenetre_apercu(self.win, t["nom"], gif=f) if isinstance(f, str) else self.toast("Aperçu indisponible (connexion Internet ?)"), t["apercu"])))
            if ok: rb.append(bouton("Actuelle" if cur == t["dossier"] else "Utiliser", None, "pilule" if cur == t["dossier"] else "fantome", rappel=lambda d=t["dossier"]: self.appliquer_animation(d)))
            else: rb.append(bouton("Installer", "download", "pilule", rappel=lambda d=t["dossier"], n=t["nom"]: self.installer_animation(d, n)))
            carte.append(rb); g2.append(carte)
        c.append(g2)

    def appliquer_animation(self, th):
        self.toast("Application de l'animation… (une minute)")
        S.en_fond(S.admin, lambda r: (self.toast("Animation appliquée au prochain démarrage" if r[0] else "Annulé"), self.aller("demarrage", False)), ["xiii-demarrage-appliquer", th])

    def installer_animation(self, d, nom):
        self.toast("Téléchargement de « %s »… (mot de passe administrateur)" % nom)
        S.progres("xiii-parametres.desktop", 0.05)
        def t():
            p = subprocess.Popen(["pkexec", "/usr/local/sbin/xiii-animation-installer", d], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for l in p.stdout:
                m = re.match(r"PROGRES (\d+) (\d+)", l)
                if m: S.progres("xiii-parametres.desktop", int(m.group(1)) / int(m.group(2)))
            return p.wait()
        S.en_fond(t, lambda r: (S.progres("xiii-parametres.desktop", None), self.toast(("« %s » installée et appliquée" % nom) if r == 0 else "Installation annulée ou impossible"), self.aller("demarrage", False)))
