# OS XIII — le bureau : barre des tâches (bas, façon Windows 11), barre du haut (réglages rapides),
# menu Démarrer avec catégories, panneaux rapides, notifications, fond d'écran, veille, lumière nocturne.
# Application développée par Matthieu Lamotte.
from . import shell_commun as COM, veille_reseau
from .shell_commun import *
from .shell_barre import Barre
from .shell_haut import Haut
from .shell_services import Services
from .shell_menu import MenuDemarrer

class Shell(Barre, Haut, Services, Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.Shell", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.cfg = config.charger(); self.p = theme.palette(self.cfg)
        self.ouvert = None; self.procs = {}; self.fenetres = None; self.serveur = None
        self._icones_src = 0; self._meteo = None; self._apps_notif = set()

    # ============================================================== démarrage
    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.hold()
        couleurs(self.cfg)
        self.css = Gtk.CssProvider(); self.css.load_from_string(theme.css_shell(self.cfg))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 10)
        Gtk.Settings.get_default().set_property("gtk-icon-theme-name", theme.nom_icones(self.cfg))
        for nom, typ in (("basculer", "s"), ("fermer", None), ("parametres", "s")):
            a = Gio.SimpleAction.new(nom, GLib.VariantType.new(typ) if typ else None)
            a.connect("activate", getattr(self, "_act_" + nom)); self.add_action(a)
        self.creer_fenetres()
        self.serveur = notifs.Serveur(self.notif_nouvelle, self.notif_fermee)
        from .miniatures import Miniatures
        self.miniatures = Miniatures(self); self.progres = {}
        self.fenetres = Gestionnaire(self.maj_taches)
        self.ecouter_progres()
        # démarrage rapide : ce qui n'est pas visible attend que le bureau soit affiché
        def differe():
            if not S.DEMO: S.detacher(["xiii-lecteurs", "--monter-tout"])      # NAS et clouds reconnectés
            if self.cfg.get("envoi_actif", True) and not S.DEMO: S.detacher(["xiii-envoi", "--recevoir"])     # Envoi XIII : visible des appareils proches (LocalSend)
            self.antivol()
            if self.cfg.get("main_distance") and not S.DEMO: S.detacher(["xiii-main-distance"])     # prise en main par Tailscale, si on l'a allumée
            if not S.DEMO and len(self.cfg.get("sorties_multiples", [])) > 1: S.en_fond(S.sorties_multiples, None, self.cfg["sorties_multiples"])
            if not S.DEMO and self.cfg.get("clavier_visuel"): S.detacher(["xiii-acces", "--clavier", "on"])
            return False
        GLib.timeout_add_seconds(12, differe)
        if self.cfg.get("lecteur_ecran") and not S.DEMO: S.detacher(["xiii-acces", "--lecteur", "on"])     # le lecteur d'écran, lui, n'attend pas
        GLib.timeout_add_seconds(90, self.precharger)
        if not S.DEMO: GLib.timeout_add_seconds(30, precharger_ia)
        # dossiers des clouds gardés hors ligne (Lecteurs réseau › Hors ligne) : synchronisés toutes les 15 min
        if not S.DEMO: GLib.timeout_add_seconds(900, lambda: (S.detacher(["xiii-lecteurs", "--synchroniser"]), True)[1]); GLib.timeout_add_seconds(45, lambda: (S.detacher(["xiii-lecteurs", "--synchroniser"]), False)[1])
        GLib.timeout_add_seconds(30, lambda: (self.liberer_memoire(), False)[1]); GLib.timeout_add_seconds(600, self.liberer_memoire)
        GLib.idle_add(self.noter_pret)
        self.surveiller_batterie()
        self.surveiller_reseau()
        GLib.timeout_add_seconds(15, self.surveiller_streamdeck); self.surveiller_streamdeck()
        GLib.timeout_add_seconds(1800, self.maj_nuit)
        GLib.timeout_add_seconds(60, self.rappels_agenda)
        if not S.DEMO: GLib.timeout_add_seconds(20, lambda: (S.en_fond(veille_reseau.veiller, lambda r: print("veille du réseau :", r, file=sys.stderr) if isinstance(r, Exception) else None) if os.path.exists(veille_reseau.LISTE) else None, True)[1])
        GLib.timeout_add_seconds(3600, self.sauvegarde_auto); GLib.timeout_add_seconds(600, lambda: (self.sauvegarde_auto(), False)[1])
        GLib.timeout_add_seconds(900, lambda: (self.verifier_maj_xiii(), False)[1]); GLib.timeout_add_seconds(86400, self.verifier_maj_xiii)
        if self.cfg.get("decklink_pont") and not S.DEMO:      # pont DeckLink → caméra virtuelle
            try:
                from . import acquisition as A
                if A.pilote_blackmagic() and A.camera_virtuelle() and not A.pont_actif():
                    A.pont_demarrer(int(self.cfg.get("decklink_entree", 0)), self.cfg.get("decklink_mode", "auto"))
            except Exception:
                pass
        self.zone = tray.Zone(self.maj_zone)
        self.mon = config.surveiller(self.cfg_change)
        self.services(premier=True)
        if not S.DEMO:
            S.allegement_auto()                                          # vieux PC : effets coupés une fois, au premier démarrage
            from . import reseau
            import threading; threading.Thread(target=reseau.surveiller, daemon=True).start()   # profils réseau (plus de processus à part)
        theme.appliquer_systeme(self.cfg) if not os.path.exists(os.path.join(config.DOSSIER, ".applique-2")) else None
        try: open(os.path.join(config.DOSSIER, ".applique-2"), "w").close()
        except OSError: pass
        GLib.timeout_add_seconds(1, self.tic); GLib.timeout_add_seconds(1, self.maj_minuteur)
        if not S.DEMO: GLib.timeout_add_seconds(1800, lambda: (S.detacher(["xiii-bilan-semaine", "--notifier"]), True)[1]); self._vm_sauv = Gio.VolumeMonitor.get(); self._vm_sauv.connect("mount-added", self.sauvegarde_branchement)
        GLib.timeout_add_seconds(6, self.maj_icones_periodique)
        GLib.timeout_add_seconds(1800, self.maj_meteo)
        # fiabilité : annonce d'un retour arrière / mode sans échec, santé des disques (une fois par semaine)
        def _fiab():
            try:
                from . import fiabilite; fiabilite.au_demarrage()
                GLib.timeout_add_seconds(86400, lambda: (fiabilite.verifier_sante(), True)[1])
                from . import corbeille
                nett = lambda: (S.en_fond(corbeille.nettoyer, None, self.cfg.get("corbeille_jours", 30)), True)[1]
                nett(); GLib.timeout_add_seconds(86400, nett)
            except Exception as e: print("[xiii] fiabilité :", e)
            return False
        if not S.DEMO: GLib.timeout_add_seconds(25, _fiab)
        if not S.DEMO and self.cfg.get("gustave_actif", True):        # GUSTAVE : prépare et lance l'IA locale (une seule instance)
            GLib.timeout_add_seconds(20, lambda: (S.detacher(["xiii-gustave", "serveur"]), False)[1])
        GLib.timeout_add_seconds(5, self.surveiller_dnd)
        from . import bureaux as BX; self.bureau_courant = BX.courant()
        GLib.timeout_add_seconds(30, self.compter_temps)
        try:
            from .automatisations import Moteur; self.auto = Moteur(self)
        except Exception as e: print("automatisations :", e, file=sys.stderr)
        self.ecouter_gestes()
        # son d'ouverture de session (une fois)
        if not S.DEMO:
            from . import sons
            GLib.timeout_add(2500, lambda: (sons.jouer("desktop-login", self.cfg), False)[1])
        self.maj_icones(); self.maj_meteo(); self.maj_taches(); self.tic(); self.demarrer_timecode()
        if not self.cfg.get("visite_faite") and not os.path.isdir("/run/live/medium"):
            if not self.cfg.get("premiers_pas_fait") and not S.DEMO:
                GLib.timeout_add_seconds(3, lambda: (S.detacher("xiii-premiers-pas"), False)[1])   # la visite suit, une fois les premiers pas finis
            else:
                GLib.timeout_add_seconds(3, lambda: (self.visite(), False)[1])

    def visite(self):
        from .visite import Visite, etapes
        if not getattr(self, "_visite", None): self._visite = Visite(self)
        self._visite.L = etapes(self)
        self._visite.lancer()

    def do_activate(self):
        pass

    def _act_basculer(self, a, v):
        self.basculer(v.get_string())

    def _act_fermer(self, *_):
        self.fermer()

    def _act_parametres(self, a, v):
        self.parametres(v.get_string())

    # ============================================================== fenêtres de couche
    def creer_fenetres(self):
        T, B, Lf, R = LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT
        # fond cliquable qui ferme les panneaux
        self.voile = Gtk.Window(application=self); couche(self.voile, LS.Layer.TOP, (T, B, Lf, R), ns="xiii-voile", exclusif=-1)
        # clic (n'importe quel bouton) en dehors d'un menu ou d'un panneau : il se ferme, rien d'autre ne s'ouvre
        g = Gtk.GestureClick(button=0); g.connect("pressed", lambda gg, *_: (gg.set_state(Gtk.EventSequenceState.CLAIMED), self.fermer())); self.voile.add_controller(g)
        self.voile.set_child(Gtk.Box())
        # barre des tâches
        self.barre = Gtk.Window(application=self); couche(self.barre, LS.Layer.TOP, (B, Lf, R), ns="xiii-barre", exclusif="auto")
        self.barre.set_default_size(1, COM.HB); self.construire_barre(); self.barre.present()
        # barre du haut
        self.haut = Gtk.Window(application=self); couche(self.haut, LS.Layer.TOP, (T, Lf, R), ns="xiii-haut", exclusif="auto")
        self.haut.set_default_size(-1, HH); self.construire_haut()
        if self.imit() != "onze": self.haut.present()        # Façon Windows 11 : pas de barre en haut
        # panneaux
        self.panneaux = {}
        defs = {
            "demarrer": (None, {B: COM.HB + 10}, (B,)),
            "son": (P.Son, {T: HH + 8, R: 8}, (T, R)), "wifi": (P.Wifi, {T: HH + 8, R: 8}, (T, R)),
            "bluetooth": (P.Bluetooth, {T: HH + 8, R: 8}, (T, R)), "batterie": (P.Batterie, {T: HH + 8, R: 8}, (T, R)),
            "centre": (P.Centre, {T: HH + 8, R: 8}, (T, R)), "alim": (P.Alimentation, {T: HH + 8, R: 8}, (T, R)),
            "perf": (P.Performances, {T: HH + 8, R: 8}, (T, R)),
            "volet": (P.Volet, {T: HH + 8, B: COM.HB + 10, R: 8}, (T, B, R)), "widgets": (W.Tableau, {T: HH + 8, B: COM.HB + 10, Lf: 8}, (T, B, Lf)),
            "presse": (vues.PressePapiers, {B: COM.HB + 10}, (B,)), "emoji": (vues.Emojis, {B: COM.HB + 10}, (B,)),
        }
        # mémoire : seuls le menu Démarrer est construit au démarrage ; chaque panneau (émojis, widgets, presse-papiers, volet…)
        # est construit à sa première ouverture, puis gardé
        self._defs = defs
        self.construire_panneau("demarrer")
        # bulles de notification
        self.bulles = Gtk.Window(application=self)
        couche(self.bulles, LS.Layer.OVERLAY, (B, R), {B: COM.HB + 10, R: 10}, ns="xiii-bulles")
        self.pile = boite(True, 8); self.bulles.set_child(self.pile); self.placer_bulles()
        self.aligner_menu()
        self.vue_taches = vues.VueTaches(self); self.dispositions = vues.Dispositions(self); self.coins = vues.Coins(self)
        self.bureau = Bureau(self)
        from .modes import VueMode
        self.vue_mode = VueMode(self); self.appliquer_mode(self.cfg.get("mode_bureau", "classique"), premier=True)
        # plusieurs écrans : écran principal, barre et mode de chaque écran
        from .mica import Mica
        self.mica = Mica(self)
        from .ecrans import Ecrans
        self.ecrans = Ecrans(self); GLib.idle_add(lambda: (self.ecrans.maj(), False)[1])
        # labwc-XIII : réglages alignés (animations, accent) et Scène reprise si elle était active
        GLib.timeout_add(2500, self._labwc_xiii)
        GLib.timeout_add_seconds(8, self.maj_ecoute_sons)
        # une appli installée, retirée ou dont le logo a changé (Icônes XIII) : barre des tâches et menu Démarrer à jour
        self._moni_apps = Gio.AppInfoMonitor.get(); self._moni_apps.connect("changed", lambda *_: self.applis_changees())

    def _labwc_xiii(self):
        from . import labwc_xiii as LX
        if not LX.present(): return False
        S.en_fond(LX.synchro, lambda *_: None, dict(self.cfg))
        if self.cfg.get("scene"): self.basculer("scene-on")
        return False

    def aligner_menu(self):
        self.positionner_barre()

    def position_barre(self):
        return self.cfg.get("barre_position", "bas") if self.cfg.get("barre_position") in ("bas", "haut", "gauche", "droite") else "bas"

    def cote_popover(self):
        return {"bas": Gtk.PositionType.TOP, "haut": Gtk.PositionType.BOTTOM, "gauche": Gtk.PositionType.RIGHT, "droite": Gtk.PositionType.LEFT}[self.position_barre()]

    def _touche(self, ctrl, keyval, code, etat):
        if keyval == Gdk.KEY_Escape:
            self.fermer(); return True
        return False

    # ============================================================== ouverture / fermeture
    def applis_changees(self):
        if getattr(self, "_apps_src", 0): GLib.source_remove(self._apps_src)
        def go():
            self._apps_src = 0; apps.oublier(); self.maj_taches()
            if hasattr(self, "menu"):
                try: self.menu.remplir_epingles(force=True); self.menu.remplir_toutes()
                except Exception: pass
            return False
        self._apps_src = GLib.timeout_add(500, go)

    def imit(self):
        """« onze » (Façon Windows 11), « macos » (Façon macOS) ou None."""
        return theme.imitation(self.cfg)

    def basculer(self, nom):
        im = self.imit()
        if im == "onze" and nom in ("wifi", "son", "batterie", "bluetooth"): nom = "centre"      # réglages rapides de Windows 11
        if im == "macos":
            if nom == "demarrer": nom = "launchpad"
            elif nom == "demarrer-recherche": nom = "spotlight"
        if nom in ("launchpad", "spotlight") and nom not in self._defs: nom = "demarrer"
        if nom == "fondu": self.fondu_ecran(3000); return
        if nom == "epingler-site": self.epingler_site(); return
        if nom == "essai-dialogue":                          # ZZ : un sélecteur de fichiers ouvert depuis le shell (pages des modes)
            Gtk.FileDialog(title="Essai ZZ").open(None, None, lambda d, r: None); return        # xiii-ctl fondu : essai du passage jour / nuit
        if nom.startswith("menu-mac-"):          # xiii-ctl menu-mac-2 : ouvre le 3e menu de la barre des menus (vérifications)
            if getattr(self, "menus_mac", None) and nom[9:].isdigit() and int(nom[9:]) < len(self.menus_mac.titres):
                b, fn = self.menus_mac.titres[int(nom[9:])]; self.menus_mac.ouvrir(b, fn)
            return
        if nom == "demarrer-recherche":
            if self.ouvert != "demarrer": self.ouvrir("demarrer")
            self.menu.recherche.grab_focus(); return
        if nom == "meteo": nom = "widgets"
        if nom == "vue":
            self.fermer(); self.vue_taches.ouvrir(); return
        if nom == "aide":                     # Super + F1 : raccourcis à connaître
            if getattr(self, "aide_raccourcis", None): self.aide_raccourcis.fermer(); return
            self.fermer(); self.aide_raccourcis = vues.AideRaccourcis(self); return
        if nom == "dispositions":
            self.fermer(); self.dispositions.ouvrir(); return
        if nom.startswith("mode-"):          # xiii-ctl mode-classique : change de mode (utilisé par la console du mode Gaming)
            config.modifier(mode_bureau=nom[5:]); return
        if nom == "flash": self.flash_ecran(); return
        if nom == "ne-pas-deranger": config.modifier(ne_pas_deranger=not self.cfg.get("ne_pas_deranger")); return
        if nom == "veille-maintenant": S.detacher(["xiii-veille"]); return
        if nom.startswith("volume"):           # touches son : indicateur façon Android (osd.py)
            if not hasattr(self, "osd"):
                from .osd import OSD; self.osd = OSD(self)
            self.osd.action(nom); return
        if nom == "lanceur":                 # Alt + Espace : recherche au centre de l'écran
            if not hasattr(self, "lanceur"):
                from .lanceur import Lanceur; self.lanceur = Lanceur(self)
            self.fermer(); self.lanceur.basculer(); return
        if nom in ("scene", "scene-on", "scene-off"):     # Scène façon Stage Manager (labwc-XIII), Super + Alt + S
            if not hasattr(self, "scene"): self.scene = vues.Scene(self)
            self.fermer(); self.scene.basculer(None if nom == "scene" else nom == "scene-on"); return
        if nom == "dock":
            self.montrer_dock(); return
        if nom == "ile":
            if hasattr(self, "ile"): (self.ile.fermer if self.ile.ouverte else self.ile.ouvrir)()
            return
        if nom in ("alttab", "alttab-prec"):
            if not hasattr(self, "alttab"): self.alttab = vues.AltTab(self)
            self.fermer(); self.alttab.ouvrir(1 if nom == "alttab" else -1); return
        if nom.startswith("concentration"):     # xiii-ctl concentration-travail | concentration-off | concentration-session-25
            x = nom.split("-")[1:]
            if x[:1] == ["session"]: self.session_concentration(int(x[1]) if len(x) > 1 and x[1].isdigit() else 25)
            elif x and x[0] in CONC.PAR_CLE: self.regler_concentration(x[0])
            elif x[:1] == ["off"]: self.regler_concentration(None)
            else: self.menu_concentration(self.h_conc if self.h_conc.get_visible() else self.h_centre)
            return
        if nom.startswith("bureau-"):          # bureaux virtuels : bureau-est-2|left|right, bureau-nouveau, bureau-retirer
            from . import bureaux as BX
            if nom.startswith("bureau-est-"):
                # labwc-XIII, bureaux par écran : si le changement concernait un écran secondaire, le bureau principal ne bouge pas
                try:
                    fe = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-bureau-ecran")
                    if time.time() - os.path.getmtime(fe) < 0.8: return
                except OSError: pass
                self.bureau_change(BX.noter(nom[11:]))
            elif nom == "bureau-nouveau":
                n = BX.ajouter()
                from . import raccourcis
                GLib.timeout_add(500, lambda: (raccourcis.declencher("GoToDesktop", {"to": str(n)}, "W-A-%d" % n), False)[1])
                S.detacher(["notify-send", "-a", "OS XIII", "-i", "layout-dashboard", "-t", "2000", "Nouveau bureau", "Bureau %d — Ctrl+Super+← / → pour passer de l'un à l'autre" % n])
            elif nom == "bureau-retirer":
                BX.retirer(); self.bureau_change(BX.courant())
            return
        if nom.startswith("auto-"):            # xiii-ctl auto-<id> : lancer une automatisation (raccourci clavier, Stream Deck…)
            r = next((x for x in (self.cfg.get("automatisations") or []) if str(x.get("id")) == nom[5:]), None)
            if r and getattr(self, "auto", None): self.auto.lancer(r)
            return
        if nom == "vignette":              # Super + Alt + P : labwc-XIII réduit la fenêtre active en vignette au premier plan, ou la rend à sa place
            from . import labwc_xiii
            labwc_xiii.vignette(); return
        if nom == "epingle":                # Ctrl+Super+T : labwc a basculé « toujours au premier plan » sur la fenêtre active ; on la signale
            fen = self.fenetres.liste() if self.fenetres and self.fenetres.ok else []
            f = next((f for f in fen if f.active), None)
            if f is None: return
            ad = self.__dict__.setdefault("au_dessus", set())
            on = f.id not in ad; (ad.add if on else ad.discard)(f.id)
            S.detacher(["notify-send", "-a", "OS XIII", "-i", "pin", "-h", "string:x-canonical-private-synchronous:epingle", "-t", "2500",
                        "Toujours au premier plan" if on else "N'est plus au premier plan", (f.titre or f.app_id or "")[:80]])
            self.maj_taches(); return
        if nom.startswith("minuteur"):      # xiii-ctl minuteur-5 (ajoute 5 min), minuteur-pause, minuteur-zero — minuteur de l'Île
            if hasattr(self, "ile"):
                x = nom.split("-", 1)[1] if "-" in nom else "5"
                if x == "pause": self.ile.minuteur_pause()
                elif x == "zero": self.ile.minuteur_zero()
                elif x.isdigit(): self.ile.minuteur_ajouter(60 * int(x))
            return
        if nom == "bureau":
            self.fermer(); self.afficher_bureau(); return
        if nom == "visite":
            self.fermer(); self.visite(); return
        if nom == "visite-suivant":
            if getattr(self, "_visite", None): self._visite.suivant()
            return
        if nom == "demarrer-toutes":
            self.ouvrir("demarrer"); self.menu.vue("toutes"); return
        if nom == "demarrer-categorie":      # vérifications automatiques : première catégorie de « Toutes les applications »
            self.ouvrir("demarrer"); c = apps.par_categorie()
            if c: self.menu.ouvrir_cat(c[0][1], c[0][3])
            return
        if self.ouvert == nom: self.fermer()
        else: self.ouvrir(nom)

    def construire_panneau(self, nom):
        cls, marges, ancres = self._defs[nom]
        T, B, Lf, R = LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT
        w = Gtk.Window(application=self)
        couche(w, LS.Layer.OVERLAY, ancres, marges, LS.KeyboardMode.EXCLUSIVE if nom in ("demarrer", "wifi", "presse", "emoji", "launchpad", "spotlight") else LS.KeyboardMode.ON_DEMAND, ns="xiii-" + nom,
               exclusif=-1 if nom == "launchpad" else None)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self._touche); w.add_controller(k)
        # filet de sécurité : un panneau qui perd le focus (clic dans une autre fenêtre) se ferme
        def focus(win, _p, n=nom):
            if win.is_active(): win._etait_actif = True
            elif popover_ouvert(win): return            # un menu contextuel (clic droit) prend le focus : le panneau reste
            elif getattr(win, "_etait_actif", False) and self.ouvert == n:
                win._etait_actif = False; GLib.idle_add(lambda: (self.fermer() if self.ouvert == n else None, False)[1])
        w.connect("notify::is-active", focus)
        if nom == "demarrer":
            self.menu = MenuDemarrer(self); w.set_child(self.menu.widget); obj = self.menu
        else:
            obj = cls(self); w.set_child(obj.widget)
        self.panneaux[nom] = (w, obj)
        return w, obj

    def ouvrir(self, nom):
        if nom not in self._defs: return
        t0 = time.perf_counter()
        def chrono():          # durée jusqu'à la première image affichée (diagnostic : $XDG_RUNTIME_DIR/xiii-chrono-<panneau>)
            try: open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-chrono-" + nom), "w").write("%d" % ((time.perf_counter() - t0) * 1000))
            except OSError: pass
            return False
        GLib.idle_add(chrono, priority=GLib.PRIORITY_LOW)
        if nom not in self.panneaux: self.construire_panneau(nom)
        self.fermer(garder_voile=True)
        self.bulles.set_visible(False)
        w, obj = self.panneaux[nom]
        self.ouvert = nom
        self.voile.present()
        obj.rafraichir()
        if self.cfg.get("animations", True):
            w.set_opacity(0); w.present(); self.fondu(w)
        else:
            w.set_opacity(1); w.present()
        for b in self.boutons_panneaux.get(nom, []): b.add_css_class("ouvert")
        if getattr(self, "mica", None) and self.mica.actif(): self.mica.appliquer("panneau", w, obj.widget)

    def fondu(self, w, duree=140):
        """Ouverture des panneaux en fondu (comme les panneaux de la suite) ; désactivée par « Animations »."""
        t0 = []
        def pas(_w, h):                       # au rythme de l'écran : une image par rafraîchissement, à 60 comme à 144 Hz
            t0 or t0.append(h.get_frame_time()); k = min(1, (h.get_frame_time() - t0[0]) / (duree * 1000))
            w.set_opacity(1 - (1 - k) ** 3)
            return k < 1
        w.add_tick_callback(pas)

    def fermer(self, garder_voile=False):
        for v in ("vue_taches", "dispositions"):
            if hasattr(self, v): getattr(self, v).fermer()
        if self.ouvert:
            w, obj = self.panneaux[self.ouvert]; w.set_visible(False)
            for b in self.boutons_panneaux.get(self.ouvert, []): b.remove_css_class("ouvert")
            if self.ouvert == "demarrer": self.menu.reinitialiser()
        self.ouvert = None
        if not garder_voile: self.voile.set_visible(False); self.liberer_bientot()

    def parametres(self, page="accueil"):
        self.fermer()
        S.detacher(["xiii-parametres", "--page", page or "accueil"])

    # ============================================================== réglages & services
    def cfg_change(self, cfg):
        ancien = self.cfg
        if ancien["theme"] != cfg["theme"] or ancien.get("theme_perso") != cfg.get("theme_perso") or ancien.get("imitation_apparence") != cfg.get("imitation_apparence") \
                or (ancien["accent"] != cfg["accent"] and theme.fond_par_defaut(cfg["fond"])):
            f = theme.fond_assorti(cfg)
            if f != cfg["fond"]:
                config.modifier(fond=f); return
            theme.appliquer_systeme(cfg)
        if ancien["accent"] != cfg["accent"] and not os.environ.get("XIII_PARAM"):
            theme.appliquer_systeme(cfg)
        self.cfg = cfg; self.p = theme.palette(cfg); couleurs(cfg)
        Gtk.Settings.get_default().set_property("gtk-icon-theme-name", theme.nom_icones(cfg))
        if (ancien.get("antivol"), ancien.get("antivol_canal")) != (cfg.get("antivol"), cfg.get("antivol_canal")):
            if getattr(self, "_antivol", None) and self._antivol.poll() is None: self._antivol.terminate()
            GLib.timeout_add_seconds(1, lambda: (self.antivol(), False)[1])
        self.css.load_from_string(theme.css_shell(cfg))
        theme._cache.clear()
        if theme.imitation(ancien) != theme.imitation(cfg) or (theme.imitation(cfg) and theme.palette(ancien)["accent"] != self.p["accent"]):
            self.construire_barre(); self.positionner_barre(); self.maj_zone()       # Démarrer, Dock, Corbeille… refaits
        if (ancien.get("barre_masquee"), ancien.get("barre_modes_masquee")) != (cfg.get("barre_masquee"), cfg.get("barre_modes_masquee")): self.visibilite_barre()
        if (ancien.get("barre_position"), ancien.get("barre_forme"), ancien.get("barre_alignement"), ancien.get("dock_masquage"), ancien.get("barre_taille"), ancien.get("barre_auto"), ancien.get("barre_studio")) != (cfg.get("barre_position"), cfg.get("barre_forme"), cfg.get("barre_alignement"), cfg.get("dock_masquage"), cfg.get("barre_taille"), cfg.get("barre_auto"), cfg.get("barre_studio")):
            self.positionner_barre()
            if ancien.get("barre_taille") != cfg.get("barre_taille"): self.maj_taches()
        if ancien.get("barre_icones_px") != cfg.get("barre_icones_px"): self.positionner_barre(); self.maj_taches()
        if ancien.get("notif_position") != cfg.get("notif_position"): self.placer_bulles()
        if ancien.get("barre_droite_masquee") != cfg.get("barre_droite_masquee"): self.zone_droite()
        if any(ancien.get(k) != cfg.get(k) for k in ("vue", "metier")) and getattr(self, "menu", None): self.menu.remplir_toutes()
        if any(ancien.get(k) != cfg.get(k) for k in ("menu_taille", "menu_colonnes", "menu_lignes", "menu_recents_nb")) and "demarrer" in self.panneaux:
            w, _o = self.panneaux["demarrer"]; self.menu = MenuDemarrer(self); w.set_child(self.menu.widget); self.panneaux["demarrer"] = (w, self.menu)
        if any(ancien.get(k) != cfg.get(k) for k in ("profil", "mode_tournage", "barre_tournage", "barre_position")): self.maj_barre_tournage()
        if getattr(self, "mica", None) and any(ancien.get(k) != cfg.get(k) for k in ("flou_panneaux", "fond", "theme", "imitation_apparence", "accent", "vieux_pc")):
            GLib.timeout_add(400, lambda: (self.mica.tout(), False)[1])
        if getattr(self, "ecrans", None) and any(ancien.get(k) != cfg.get(k) for k in ("ecran_principal", "barre_tous_ecrans", "modes_ecrans", "barre_applis_ecrans", "barre_masquee", "barre_modes_masquee", "theme", "barre_taille")):
            self.ecrans.maj()
        if ancien.get("automatisations") != cfg.get("automatisations") and getattr(self, "auto", None): GLib.idle_add(lambda: (self.auto.configurer(), False)[1])
        if any(ancien.get(k) != cfg.get(k) for k in ("bureau_piles", "bureau_tri", "bureau_taille")) and hasattr(self, "bureau"): GLib.idle_add(lambda: (self.bureau.remplir(), False)[1])
        if any(ancien.get(k) != cfg.get(k) for k in ("concentration", "concentration_fin", "concentration_modes")):
            GLib.idle_add(lambda: (self.maj_concentration(), False)[1])
        if hasattr(self, "ile") and any(ancien.get(k) != cfg.get(k) for k in ("ile_survol", "ile_minuteur", "ile_tally", "ile_media", "ile_meteo")): self.ile.maj()
        if ancien.get("sons_actif") != cfg.get("sons_actif"): self.maj_ecoute_sons()
        self.liberer_bientot(22)
        if ancien["barre_alignement"] != cfg["barre_alignement"] or ancien["barre_meteo"] != cfg["barre_meteo"] or ancien["barre_recherche"] != cfg["barre_recherche"]:
            self.placer_barre(); self.aligner_menu()
        if (ancien["meteo_lat"], ancien["meteo_lon"]) != (cfg["meteo_lat"], cfg["meteo_lon"]): self.maj_meteo()
        if profils.courant(ancien)[0] != profils.courant(cfg)[0]: self.appliquer_profil(profils.courant(cfg)[0])
        if hasattr(self, "coins"): self.coins.maj()
        if hasattr(self, "bureau"): self.bureau.maj()
        if ancien.get("barre_style") != cfg.get("barre_style"): self.maj_taches()
        if ancien.get("indic_style") != cfg.get("indic_style") or ancien.get("notif_petites") != cfg.get("notif_petites"): self.maj_icones(); self.maj_zone()
        if ancien.get("ia") != cfg.get("ia") and hasattr(self, "b_ia"): self.maj_bouton_ia()
        if (ancien.get("modes_affichage") != cfg.get("modes_affichage") or ancien.get("projet_actif") != cfg.get("projet_actif")) and hasattr(self, "vue_mode"):
            self.vue_mode.mode = None; self.vue_mode.appliquer(cfg.get("mode_bureau", "classique"))
        if ancien.get("mode_bureau") != cfg.get("mode_bureau") and hasattr(self, "vue_mode"):
            self.appliquer_mode(cfg.get("mode_bureau", "classique"))
            if hasattr(self, "sel_mode"): self.remplir_selecteur()
        if cfg.get("premiers_pas_fait") and not ancien.get("premiers_pas_fait") and not cfg.get("visite_faite"):
            GLib.timeout_add_seconds(1, lambda: (self.visite(), False)[1])
        if cfg.get("bureaux_projets") and cfg.get("projet_actif") and ancien.get("projet_actif") != cfg.get("projet_actif"):
            from . import bureaux as BX, raccourcis
            n = BX.pour_projet(cfg["projet_actif"])
            if n and n != getattr(self, "bureau_courant", 1): GLib.timeout_add(500, lambda: (raccourcis.declencher("GoToDesktop", {"to": str(n)}, "W-A-%d" % n), False)[1])
        if ancien.get("projet_actif") != cfg.get("projet_actif") and hasattr(self, "b_projet"):
            pj = boite(False, 6); pj.append(self.puce_projet())
            pj.append(label(cfg.get("projet_actif") or "Choisir un projet", "accent" if cfg.get("projet_actif") else "attenue", "petit", "gras")); self.b_projet.set_child(pj)
        if cfg.get("fen_projet", True) and any(ancien.get(k) != cfg.get(k) for k in ("projet_actif", "couleurs_projets")): S.en_fond(lambda: theme.appliquer_systeme(cfg), lambda _r: theme.reconfigurer_labwc())
        # icônes teintées : reconstruire
        self.construire_haut(); self.demarrer_timecode()
        if not self.imit(): self.b_cherche.set_child(ico("search", 20)); self.b_vue.set_child(ico("layout-dashboard", 19))
        elif self.imit() == "onze": IB.barre_onze_icones(self)
        ov = self.b_cloche.get_child(); ov.set_child(ico("bell", 19))
        self.maj_taches(); self.maj_icones(); self.maj_badge(); self.tic()
        if self._meteo: self._rendu_meteo(self._meteo)
        for nom, (w, obj) in list(self.panneaux.items()):
            if nom == "demarrer":
                self.menu = MenuDemarrer(self); w.set_child(self.menu.widget); self.panneaux[nom] = (w, self.menu)
            else:
                o = type(obj)(self); w.set_child(o.widget); self.panneaux[nom] = (w, o)
                if self.ouvert == nom: o.rafraichir()
            # l'ancien panneau et ses boutons se retiennent mutuellement (gestionnaires → objet → widgets) : on coupe le lien
            # pour que GTK libère l'ancien contenu (sinon ≈ 4 Mo perdus à chaque changement de thème)
            # (après 20 s : une lecture en arrière-plan encore en cours peut finir sans erreur)
            GLib.timeout_add_seconds(20, lambda o=obj: (o.__dict__.clear(), False)[1])
        self.services()

    # ============================================================== bureau
    def afficher_bureau(self):
        fen = self.fenetres.liste() if self.fenetres and self.fenetres.ok else []
        if all(f.reduite for f in fen) and getattr(self, "_reduites", None):
            for f in self._reduites: self.fenetres.activer(f)
            self._reduites = None
        else:
            self._reduites = [f for f in fen if not f.reduite]
            for f in self._reduites: self.fenetres.reduire(f)

    def do_shutdown(self):
        for n in list(self.procs): self.arreter(n)
        Gtk.Application.do_shutdown(self)

def main():
    os.environ.pop("LD_PRELOAD", None)   # la bibliothèque est chargée ; ne pas la transmettre aux applis lancées
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    Shell().run(sys.argv[:1])
