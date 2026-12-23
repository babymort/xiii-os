# OS XIII — le bureau : barre des tâches (bas, façon Windows 11), barre du haut (réglages rapides),
# menu Démarrer avec catégories, panneaux rapides, notifications, fond d'écran, veille, lumière nocturne.
# Application développée par Matthieu Lamotte.
import os, re, glob, shutil, sys, time, datetime, subprocess, signal, pwd, unicodedata, threading
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from gi.repository import Gtk4LayerShell as LS
from . import concentration as CONC
from . import config, theme, systeme as S, apps, notifs, panneaux as P, widgets as W, profils, vues, tray, claude
from . import imitation_bureau as IB
from .bureau import Bureau
from .fenetres import Gestionnaire
from .ui import *

HB, HH = 48, 32   # hauteurs barre des tâches / barre du haut (HB suit le réglage « Taille de la barre »)
TAILLES_BARRE = {"petite": (40, 22), "normale": (48, 26), "grande": (58, 32)}     # hauteur de la barre, taille des icônes d'applis
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

def glisser_deposer(b, cle, deposer):
    """Bouton déplaçable (glisser) et cible de dépôt : deposer(cle_source) quand une autre appli est lâchée dessus."""
    src = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
    src.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(cle))
    src.connect("drag-begin", lambda s_, d_: s_.set_icon(Gtk.WidgetPaintable.new(s_.get_widget()), s_.get_widget().get_width() // 2, s_.get_widget().get_height() // 2))   # pas de « b » : pas de cycle
    b.add_controller(src)
    dt = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)
    dt.connect("drop", lambda t, v, x, y: (GLib.idle_add(lambda: (deposer(v), False)[1]), True)[1] if v != cle else False)
    b.add_controller(dt)


def accroches():
    try: return [l.split("\t")[1] for l in open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-accroches")).read().splitlines() if l.count("\t") >= 6]
    except OSError: return []


def couche(win, niveau, ancres, marges=None, clavier=LS.KeyboardMode.NONE, ns="xiii", exclusif=None):
    LS.init_for_window(win)
    LS.set_namespace(win, ns)
    LS.set_layer(win, niveau)
    for e in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
        LS.set_anchor(win, e, e in ancres)
    for e, v in (marges or {}).items():
        LS.set_margin(win, e, v)
    LS.set_keyboard_mode(win, clavier)
    if exclusif == "auto": LS.auto_exclusive_zone_enable(win)
    elif exclusif is not None: LS.set_exclusive_zone(win, exclusif)
    win.add_css_class("xiii-surface")


def EST_PIP(t):
    t = (t or "").lower()
    return t in ("picture-in-picture", "picture in picture", "image dans l'image", "incrustation vidéo") or t.startswith("vignette xiii")


def capteurs_utilises():
    if S.out(["sh", "-c", "pactl list short source-outputs 2>/dev/null | grep -v -e cava -e pavucontrol -e xiii | head -1"], 2).strip(): return "micro utilisé (visio ou enregistrement)"
    if glob.glob("/dev/video*") and S.out(["sh", "-c", "fuser /dev/video* 2>/dev/null | head -c 40"], 2).strip(): return "caméra utilisée"
    return ""

class Shell(Gtk.Application):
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
        GLib.timeout_add_seconds(1, self.tic)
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
        self.barre.set_default_size(1, HB); self.construire_barre(); self.barre.present()
        # barre du haut
        self.haut = Gtk.Window(application=self); couche(self.haut, LS.Layer.TOP, (T, Lf, R), ns="xiii-haut", exclusif="auto")
        self.haut.set_default_size(-1, HH); self.construire_haut()
        if self.imit() != "onze": self.haut.present()        # Façon Windows 11 : pas de barre en haut
        # panneaux
        self.panneaux = {}
        defs = {
            "demarrer": (None, {B: HB + 10}, (B,)),
            "son": (P.Son, {T: HH + 8, R: 8}, (T, R)), "wifi": (P.Wifi, {T: HH + 8, R: 8}, (T, R)),
            "bluetooth": (P.Bluetooth, {T: HH + 8, R: 8}, (T, R)), "batterie": (P.Batterie, {T: HH + 8, R: 8}, (T, R)),
            "centre": (P.Centre, {T: HH + 8, R: 8}, (T, R)), "alim": (P.Alimentation, {T: HH + 8, R: 8}, (T, R)),
            "perf": (P.Performances, {T: HH + 8, R: 8}, (T, R)),
            "volet": (P.Volet, {T: HH + 8, B: HB + 10, R: 8}, (T, B, R)), "widgets": (W.Tableau, {T: HH + 8, B: HB + 10, Lf: 8}, (T, B, Lf)),
            "presse": (vues.PressePapiers, {B: HB + 10}, (B,)), "emoji": (vues.Emojis, {B: HB + 10}, (B,)),
        }
        # mémoire : seuls le menu Démarrer est construit au démarrage ; chaque panneau (émojis, widgets, presse-papiers, volet…)
        # est construit à sa première ouverture, puis gardé
        self._defs = defs
        self.construire_panneau("demarrer")
        # bulles de notification
        self.bulles = Gtk.Window(application=self)
        couche(self.bulles, LS.Layer.OVERLAY, (B, R), {B: HB + 10, R: 10}, ns="xiii-bulles")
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

    def maj_ecoute_sons(self):
        """Reconnaissance des sons (Accessibilité) : le service d'écoute tourne seulement quand l'option est active."""
        p = getattr(self, "_proc_sons", None); voulu = bool(self.cfg.get("sons_actif")) and os.path.exists("/usr/share/xiii/sons/yamnet.onnx")
        if voulu and (p is None or p.poll() is not None):
            try: self._proc_sons = subprocess.Popen(["xiii-ecoute-sons"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            except OSError: self._proc_sons = None
        elif not voulu and p is not None and p.poll() is None:
            p.terminate(); self._proc_sons = None
        return False

    def flash_ecran(self, n=3):
        """L'écran clignote (alerte visuelle pour les personnes malentendantes) : voile clair plein écran, 3 fois."""
        if not getattr(self, "_flash", None):
            w = Gtk.Window(application=self); LS.init_for_window(w); LS.set_namespace(w, "xiii-flash"); LS.set_layer(w, LS.Layer.OVERLAY)
            for e in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT): LS.set_anchor(w, e, True)
            LS.set_exclusive_zone(w, -1); LS.set_keyboard_mode(w, LS.KeyboardMode.NONE); w.add_css_class("flash-ecran"); w.set_child(Gtk.Box())
            w.set_can_target(False); self._flash = w
        etat = {"k": 0}
        def pas():               # allumé 0,4 s, éteint 0,25 s
            etat["k"] += 1
            if etat["k"] > 2 * n: self._flash.set_visible(False); return False
            on = etat["k"] % 2 == 1; self._flash.set_visible(on)
            GLib.timeout_add(400 if on else 250, pas); return False
        pas()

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

    def positionner_barre(self):
        """Barre des tâches en bas, en haut, à gauche ou à droite ; style classique (bord à bord), flottante (détachée, arrondie)
        ou dock (centrée, juste la taille des icônes). Les panneaux (Démarrer, widgets, notifications) s'ouvrent du bon côté."""
        if not hasattr(self, "barre"): return
        global HB
        HB = TAILLES_BARRE.get(self.cfg.get("barre_taille"), TAILLES_BARRE["normale"])[0]
        if self.cfg.get("barre_icones_px"): HB = max(HB, int(self.cfg["barre_icones_px"]) + 18)
        T, B, L, R = LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT
        pos = self.position_barre(); style = self.cfg.get("barre_forme", "classique")
        vert = pos in ("gauche", "droite")
        bord = {"bas": B, "haut": T, "gauche": L, "droite": R}[pos]
        cotes = (L, R) if not vert else (T, B)
        w = self.barre
        # une surface cachée ne doit pas changer de bords d'ancrage (erreur de protocole Wayland au retour) : on l'affiche d'abord,
        # visibilite_barre() la recache ensuite si besoin
        if not w.get_visible() and getattr(self, "_bord_barre", bord) != bord: w.set_visible(True)
        self._bord_barre = bord
        for e in (T, B, L, R): LS.set_anchor(w, e, e == bord or (style == "classique" and e in cotes)); LS.set_margin(w, e, 0)
        if style != "classique": LS.set_margin(w, bord, 8)
        # dock : place transparente côté écran pour que les icônes grossies au survol ne soient pas coupées
        ex = 16 if style == "dock" and self.cfg.get("dock_grossissement", True) else 0
        self.cb.set_margin_top(ex if pos == "bas" else 0); self.cb.set_margin_bottom(ex if pos == "haut" else 0)
        self.cb.set_margin_end(ex if pos == "gauche" else 0); self.cb.set_margin_start(ex if pos == "droite" else 0)
        if self.dock_auto(): LS.set_exclusive_zone(w, 0)      # se cache : ne réserve pas de place
        else: LS.auto_exclusive_zone_enable(w)
        for x in ("barre-flottante", "barre-dock", "barre-verticale", "barre-petite", "barre-grande"): w.remove_css_class(x)
        if self.cfg.get("barre_taille") in ("petite", "grande"): w.add_css_class("barre-" + self.cfg["barre_taille"])
        if style == "flottante": w.add_css_class("barre-flottante")
        if style == "dock": w.add_css_class("barre-dock")
        for x in ("barre-pilule", "barre-studio"): w.remove_css_class(x)
        if style == "pilule": w.add_css_class("barre-flottante"); w.add_css_class("barre-pilule")
        self.barre_studio(w)
        if vert: w.add_css_class("barre-verticale")
        o = Gtk.Orientation.VERTICAL if vert else Gtk.Orientation.HORIZONTAL
        for bx in (self.cb, self.groupe, self.taches, self.droite, getattr(self, "zone_notif", None)):
            if bx is not None: bx.set_orientation(o)
        self.cb.set_size_request(HB + 6 if vert else -1, -1 if vert else HB)
        # jamais -1 ici : à la réapparition, gtk4-layer-shell enverrait une taille de 4294967295 (erreur de protocole, bureau fermé)
        w.set_default_size(HB + 6 if vert else 1, 1 if vert else HB)
        if hasattr(self, "l_date"): self.l_date.set_visible(not vert)
        self._meteo_compacte = vert
        if getattr(self, "_meteo", None): self._rendu_meteo(self._meteo)
        self.visibilite_barre()
        # panneaux : Démarrer / presse-papiers / émojis près de la barre ; widgets à gauche, notifications à droite
        ecart = HB + 10 + (8 if style != "classique" else 0)
        gauche = self.cfg["barre_alignement"] == "gauche"
        for nom in ("demarrer", "presse", "emoji"):
            if nom in getattr(self, "_defs", {}):
                cls, _m, _a = self._defs[nom]
                if pos == "bas": anc, mg = (B,) + ((L,) if gauche else ()), {B: ecart, L: 8}
                elif pos == "haut": anc, mg = (T,) + ((L,) if gauche else ()), {T: HH + ecart, L: 8}
                elif pos == "gauche": anc, mg = (L, T), {L: ecart, T: HH + 8}
                else: anc, mg = (R, T), {R: ecart, T: HH + 8}
                self._defs[nom] = (cls, mg, anc)
                if nom in self.panneaux:
                    pw = self.panneaux[nom][0]
                    for e in (T, B, L, R): LS.set_anchor(pw, e, e in anc); LS.set_margin(pw, e, mg.get(e, 0))
        for nom, cote in (("widgets", L), ("volet", R)):
            if nom in getattr(self, "_defs", {}):
                cls, _m, _a = self._defs[nom]
                mg = {T: HH + 8 + (ecart if pos == "haut" else 0), B: ecart if pos == "bas" else 10, cote: (ecart if (pos == "gauche" and cote == L) or (pos == "droite" and cote == R) else 8)}
                self._defs[nom] = (cls, mg, (T, B, cote))
                if nom in self.panneaux:
                    pw = self.panneaux[nom][0]
                    for e, v_ in mg.items(): LS.set_margin(pw, e, v_)
        IB.ancrer_panneaux(self, ecart, HH)
        if getattr(self, "ecrans", None): self.ecrans.replacer()
        if getattr(self, "mica", None): self.mica.tout()

    def barre_studio(self, w):
        """Barre « Studio » : timecode de l'ordinateur (ou LTC) et pastille d'enregistrement toujours visibles."""
        on = bool(self.cfg.get("barre_studio"))
        if not hasattr(self, "droite"): return
        if on: w.add_css_class("barre-studio")
        if not on:
            if getattr(self, "_tc", None): self._tc.set_visible(False)
            return
        if not getattr(self, "_tc", None):
            self._tc = boite(False, 6, "barre-tc", valign=Gtk.Align.CENTER); self._tc_rec = label("●", "barre-rec"); self._tc_l = label("", "chiffre", "barre-tc-l")
            self._tc.append(self._tc_rec); self._tc.append(self._tc_l); self.droite.prepend(self._tc)
            def tic():
                if not self._tc.get_visible(): return True
                fps = int(self.cfg.get("timecode_fps", 25)) or 25; n = time.time(); lt = time.localtime(n)
                self._tc_l.set_text("%02d:%02d:%02d:%02d" % (lt.tm_hour, lt.tm_min, lt.tm_sec, int((n % 1) * fps)))
                self._tc_rec.set_visible(os.path.exists(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-enregistrement")))
                return True
            GLib.timeout_add(100, tic)
        self._tc.set_visible(True)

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

    def taille_icone(self):
        t = int(self.cfg.get("barre_icones_px") or 0) or TAILLES_BARRE.get(self.cfg.get("barre_taille"), TAILLES_BARRE["normale"])[1]
        return t + 12 if self.imit() == "macos" else t        # icônes du Dock plus grandes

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

    def liberer_bientot(self, delai=3):
        """Libération de la mémoire 3 s après la fermeture d'un panneau (une seule fois si on en ouvre plusieurs)."""
        if getattr(self, "_lib_src", 0): GLib.source_remove(self._lib_src)
        def go(): self._lib_src = 0; self.liberer_memoire(); return False
        self._lib_src = GLib.timeout_add_seconds(delai, go)

    def liberer_memoire(self):
        """Rend au système la mémoire libérée par Python et GTK (malloc_trim) : plusieurs Mo après le démarrage."""
        try:
            import ctypes, gc
            gc.collect(); ctypes.CDLL("libc.so.6").malloc_trim(0)
        except Exception: pass
        return True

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
        t0 = GLib.get_monotonic_time()
        def pas(*_):
            k = min(1, (GLib.get_monotonic_time() - t0) / (duree * 1000))
            w.set_opacity(1 - (1 - k) ** 3)
            return k < 1
        GLib.timeout_add(16, pas)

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

    # ============================================================== barre des tâches (bas)
    def construire_barre(self):
        cb = Gtk.CenterBox(); cb.add_css_class("barre"); cb.set_size_request(-1, HB)
        self.boutons_panneaux = {}
        # gauche : météo
        self.b_meteo = Gtk.Button(); self.b_meteo.add_css_class("tb"); self.b_meteo.set_margin_start(6)
        self.b_meteo.connect("clicked", lambda *_: self.basculer("widgets"))
        self.b_meteo.set_tooltip_text("Widgets")
        clic_droit(self.b_meteo, lambda: self.parametres("widgets"))
        self.boutons_panneaux["widgets"] = [self.b_meteo]
        # centre : Démarrer, recherche, applications
        self.groupe = boite(False, 2)
        self.b_start = Gtk.Button(); self.b_start.add_css_class("tb"); self.b_start.set_tooltip_text("Démarrer")
        logo = vignette("/usr/share/xiii/logos/xiii-orange.png", 27, 22, couvrir=False, echelle=1)
        logo.set_halign(Gtk.Align.CENTER); logo.set_valign(Gtk.Align.CENTER); self.b_start.set_child(logo)
        self.b_start.connect("clicked", lambda *_: self.basculer("demarrer"))
        clic_droit(self.b_start, lambda: popover_menu(self.b_start, [
            ("list", "Gestionnaire des tâches", lambda: S.detacher("xiii-taches")), ("app-window", "Applications installées", lambda: self.parametres("apps")),
            ("gauge", "Bilan matériel", lambda: S.detacher("xiii-bilan")), ("cpu", "Pilotes", lambda: S.detacher("xiii-bilan --pilotes")),
            ("hard-drive", "Disques", lambda: S.detacher("gnome-disks")), ("wifi", "Réseau", lambda: self.parametres("reseau")),
            None, ("globe", "Épingler un site web…", self.epingler_site),
            None, ("settings", "Paramètres", lambda: self.parametres("accueil")), ("folder", "Explorateur de fichiers", lambda: S.detacher("thunar")),
            None, ("log-out", "Se déconnecter", lambda: S.detacher("labwc --exit")), ("power", "Éteindre", lambda: S.detacher("systemctl poweroff"))]))
        self.boutons_panneaux["demarrer"] = [self.b_start]
        self.b_cherche = Gtk.Button(); self.b_cherche.add_css_class("tb"); self.b_cherche.set_tooltip_text("Rechercher")
        self.b_cherche.set_child(ico("search", 20)); self.b_cherche.connect("clicked", lambda *_: self.basculer("demarrer-recherche"))
        self.b_vue = Gtk.Button(); self.b_vue.add_css_class("tb"); self.b_vue.set_tooltip_text("Vue des tâches (Super + Tab)")
        self.b_vue.set_child(ico("layout-dashboard", 19)); self.b_vue.connect("clicked", lambda *_: self.basculer("vue"))
        clic_droit(self.b_vue, lambda: self.basculer("dispositions"))
        self.taches = boite(False, 2)
        dtb = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)        # appli glissée depuis le menu Démarrer sur un vide de la barre : épinglée au bout
        dtb.connect("drop", lambda _t, v, *_: (GLib.idle_add(lambda: (self.epingler(v, True), False)[1]), True)[1] if str(v).endswith(".desktop") else False)
        self.taches.add_controller(dtb)
        for x in (self.b_start, self.b_cherche, self.b_vue, self.taches): self.groupe.append(x)
        # droite : horloge + notifications
        droite = boite(False, 2, margin_end=8)
        self.b_heure = Gtk.Button(); self.b_heure.add_css_class("tb")
        hv = boite(True, 0, valign=Gtk.Align.CENTER)
        self.l_heure = label("", "horloge-h", xalign=1); self.l_date = label("", "horloge-d", xalign=1)
        hv.append(self.l_heure); hv.append(self.l_date); self.b_heure.set_child(hv)
        self.b_heure.connect("clicked", lambda *_: self.basculer("volet"))
        clic_droit(self.b_heure, lambda: self.parametres("heure"))
        self.b_cloche = Gtk.Button(); self.b_cloche.add_css_class("tb"); self.b_cloche.set_tooltip_text("Notifications")
        ov = Gtk.Overlay(); ov.set_child(ico("bell", 19))
        self.badge = label("", "badge", xalign=0.5); self.badge.set_halign(Gtk.Align.END); self.badge.set_valign(Gtk.Align.START)
        self.badge.set_visible(False); ov.add_overlay(self.badge); self.b_cloche.set_child(ov)
        self.b_cloche.connect("clicked", lambda *_: self.basculer("volet"))
        clic_droit(self.b_cloche, lambda: self.parametres("notifications"))
        self.boutons_panneaux["volet"] = [self.b_heure, self.b_cloche]
        # barre Tournage (profil Tournage) : timecode, tally, micro, cartes, batterie
        from .barre_tournage import BarreTournage
        if getattr(self, "b_tournage", None): self.b_tournage.arreter()
        self.b_tournage = BarreTournage(self); self.b_tournage.widget.set_visible(False); droite.append(self.b_tournage.widget)
        # enregistrement de l'écran en cours (xiii-capture video) : pastille rouge avec la durée ; clic = arrêter
        self.h_rec = Gtk.Button(); self.h_rec.add_css_class("tb"); self.h_rec.add_css_class("rec-pastille"); self.h_rec.set_visible(False)
        self.h_rec.set_tooltip_text("Enregistrement de l'écran — cliquer pour arrêter (Super + Maj + R)")
        self.h_rec.connect("clicked", lambda *_: S.detacher(["xiii-capture", "video"])); droite.append(self.h_rec)
        if not getattr(self, "_rec_tic", None): self._rec_tic = GLib.timeout_add(1000, self.maj_enregistrement)
        self.zone_notif = boite(False, 0); droite.append(self.zone_notif)
        droite.append(self.b_heure); droite.append(self.b_cloche)
        # tout au bout à droite : fine bande « Afficher le bureau » (comme Windows) ; 2e clic = les fenêtres reviennent
        if self.cfg.get("coin_bureau", True):
            cbu = Gtk.Button(); cbu.add_css_class("coin-bureau"); cbu.set_size_request(8, -1); cbu.set_tooltip_text("Afficher le bureau (Super + D)")
            cbu.connect("clicked", lambda *_: (self.fermer(), self.afficher_bureau())); droite.append(cbu)
        self.cb = cb; self.droite = droite; droite.add_css_class("barre-droite")
        self.placer_barre(); self.maj_barre_tournage(); self.zone_droite()
        im = self.imit()
        if im == "onze": IB.barre_onze(self)
        elif im == "macos": IB.barre_mac(self)
        self.barre.set_child(cb)

    ZONE_DROITE = [("etat", "Wi-Fi, son, batterie"), ("date", "Date"), ("heure", "Heure"), ("cloche", "Notifications")]

    def zone_droite(self):
        """Éléments de droite de la barre affichés ou non (Paramètres › Personnalisation)."""
        m = set(self.cfg.get("barre_droite_masquee") or [])
        self.zone_notif.set_visible("etat" not in m); self.l_date.set_visible("date" not in m)
        self.b_heure.set_visible(not ("heure" in m and "date" in m)); self.l_heure.set_visible("heure" not in m)
        self.b_cloche.set_visible("cloche" not in m)

    def placer_barre(self):
        cb = self.cb
        cb.set_start_widget(None); cb.set_center_widget(None); cb.set_end_widget(None)
        for w in (self.groupe, self.b_meteo, self.droite):
            par = w.get_parent()
            if par is not None and hasattr(par, "remove"): par.remove(w)
        if self.cfg["barre_alignement"] == "gauche":
            self.groupe.set_margin_start(6); cb.set_start_widget(self.groupe)
            fin = boite(False, 4); fin.append(self.b_meteo); fin.append(self.droite); cb.set_end_widget(fin)
        else:
            self.groupe.set_margin_start(0); cb.set_start_widget(self.b_meteo); cb.set_center_widget(self.groupe); cb.set_end_widget(self.droite)
        self.b_meteo.set_visible(self.cfg["barre_meteo"] and self.imit() != "macos"); self.b_cherche.set_visible(self.cfg["barre_recherche"] and self.imit() != "macos")

    def maj_taches(self):
        if not hasattr(self, "taches"): return
        vider(self.taches)
        fen = self.fenetres.liste() if self.fenetres and self.fenetres.ok else []
        acc = accroches()                                            # logiciels affichés DANS une appli XIII : pas d'icône à part
        if acc: fen = [f for f in fen if not any((f.app_id or "").lower().startswith(a[:-1].lower()) if a.endswith("*") else f.app_id == a for a in acc)]
        if hasattr(self, "miniatures"): self.miniatures.changement(fen)
        if not hasattr(self, "alttab"): self.alttab = vues.AltTab(self)
        self.alttab.noter_active(fen)
        if hasattr(self, "vue_mode"): self.vue_mode.maj_fenetres(fen)
        if hasattr(self, "ile") and self.ile.w.get_visible(): self.ile.maj()
        self.maj_haut_applis(fen)
        if hasattr(self, "scene"): self.scene.maj(fen)
        ad = self.__dict__.setdefault("au_dessus", set())
        ids = {f.id for f in fen}; ad &= ids
        for f in fen:          # vignettes vidéo des navigateurs : règle labwc « toujours au premier plan » (rc.xml › windowRules)
            if f.id not in ad and f.id not in getattr(self, "_pip_vus", set()) and EST_PIP(f.titre):
                ad.add(f.id); self.__dict__.setdefault("_pip_vus", set()).add(f.id)
        groupes = {}   # id d'appli -> [fenetres]
        info = {}
        for f in fen:
            a = apps.pour_fenetre(f.app_id)
            cle = a.get_id() if a else ("x:" + (f.app_id or f.titre))
            groupes.setdefault(cle, []).append(f); info[cle] = a
        if getattr(self, "ecrans", None): groupes = {k: v for k, v in self.ecrans.filtre_principal(groupes).items() if v}
        ordre = [p for p in self.cfg["epingles"] if apps.par_id(p)] + [k for k in groupes if k not in self.cfg["epingles"]]
        self._btn_taches = {}
        if not hasattr(self, "anim_fen"):
            from .anim_fenetres import AnimFenetres; self.anim_fen = AnimFenetres(self)
        cles_f = {f.id: k for k, v in groupes.items() for f in v}
        def cle_de(f, _c=cles_f):
            if f.id in _c: return _c[f.id]
            a_ = apps.pour_fenetre(f.app_id); return a_.get_id() if a_ else ("x:" + (f.app_id or f.titre))
        self.anim_fen.changement(fen, lambda: self._btn_taches, cle_de)
        mac = self.imit() == "macos"
        if mac: ordre = IB.ordre_dock(ordre)
        n = 0
        for cle in ordre:
            a = info.get(cle) or (apps.par_id(cle) if not cle.startswith("x:") else None)
            fs = groupes.get(cle, [])
            if a is None and not fs: continue
            bt = self.bouton_tache(cle, a, fs); self.taches.append(bt); self._btn_taches[cle] = bt; n += 1
            if mac and n == 1: self.taches.append(IB.bouton_launchpad(self))       # Fichiers, puis la tuile Applications
        if mac and n == 0: self.taches.append(IB.bouton_launchpad(self))
        if mac: IB.maj_corbeille(self)
        if getattr(self, "ecrans", None): self.ecrans.maj_taches()
        self.maj_titre()

    def ecouter_progres(self):
        """Progression sous les icônes de la barre (com.canonical.Unity.LauncherEntry, comme Ubuntu / KDE)."""
        try:
            from gi.repository import Gio
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except Exception:
            return
        def signal(conn, exp, chemin, iface, nom, params):
            try:
                uri, props = params.unpack()
                did = uri.replace("application://", "")
                if props.get("progress-visible") is False or ("progress" not in props and "progress-visible" in props): self.progres.pop(did, None)
                elif "progress" in props: self.progres[did] = float(props["progress"])
                GLib.idle_add(lambda: (self.maj_taches(), self.maj_telechargements(), False)[2])
            except Exception:
                pass
        bus.signal_subscribe(None, "com.canonical.Unity.LauncherEntry", "Update", None, None, 0, signal)

    def maj_telechargements(self):
        """Barre du haut : téléchargements et installations en cours (Centre de logiciels, Store GitHub, Flathub, Console…)."""
        b = getattr(self, "b_dl", None)
        if not b: return
        if not self.progres:
            b.set_visible(False); return
        moy = sum(self.progres.values()) / len(self.progres)
        noms = []
        for did in self.progres:
            a = apps.par_id(did); noms.append(a.get_display_name() if a else did.replace(".desktop", ""))
        bx = boite(False, 6, valign=Gtk.Align.CENTER); bx.append(ico("download", 14, "c"))
        pb = Gtk.ProgressBar(fraction=moy, valign=Gtk.Align.CENTER); pb.add_css_class("indic-barre"); pb.set_size_request(54, -1); bx.append(pb)
        bx.append(label("%d %%" % round(moy * 100), "petit", "gras")); b.set_child(bx)
        b.set_tooltip_text("En cours : " + ", ".join(noms)); b.set_visible(True)

    def notifs_de(self, a, fs):
        """Nombre de notifications en attente d'une application (nom, identifiant ou desktop-entry)."""
        if a and a.get_id().startswith("xiii-site-"):        # site épinglé : le compteur vient du titre de la page
            try:
                import json
                return int(json.load(open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-badges.json"))).get(a.get_id(), 0))
            except Exception: return 0
        if not self.serveur: return 0
        noms = set()
        if a:
            noms |= {a.get_display_name().lower(), a.get_id().lower().replace(".desktop", "")}
        for f in fs: noms.add((f.app_id or "").lower())
        noms.discard("")
        n = 0
        for x in self.serveur.liste.values():
            de = str(x.hints.get("desktop-entry") or "").lower()
            if (x.app or "").lower() in noms or de in noms or (de and any(de.endswith("." + k) or k.endswith("." + de) for k in noms)): n += 1
        return n

    def maj_barre_tournage(self):
        from . import barre_tournage as BT
        b = getattr(self, "b_tournage", None)
        if b is None: return
        on = BT.actif(self.cfg) and self.imit() != "macos" and self.position_barre() in ("bas", "haut")
        b.widget.set_visible(on)
        (b.demarrer if on else b.arreter)()

    def reordonner(self, liste, src, cible, menu=False):
        """Glisser-déposer : l'appli « src » prend la place de « cible » (et s'épingle si elle ne l'était pas)."""
        L = list(self.cfg[liste])
        if src == cible or src.startswith("x:"): return
        if src in L: L.remove(src)
        L.insert(L.index(cible) if cible in L else len(L), src)
        self.cfg = config.modifier(**{liste: L})
        if menu and hasattr(self, "menu"): self.menu.remplir_epingles()
        else: self.maj_taches()

    def lancer_depuis_barre(self, cle, a, b=None):
        """Lance l'appli ; son icône rebondit (Dock, Île) jusqu'à l'ouverture de sa fenêtre, 8 s au plus."""
        apps.lancer(a)
        if not self.cfg.get("dock_rebond", True): return
        self._lancements = getattr(self, "_lancements", {}); self._lancements[cle] = time.time() + 8
        if b is not None: b.add_css_class("rebond")
        def fin():
            if self._lancements.pop(cle, None): self.maj_taches()
            return False
        GLib.timeout_add_seconds(8, fin)

    def bouton_tache(self, cle, a, fs):
        b = Gtk.Button(); b.add_css_class("tb")
        actif = any(f.active for f in fs)
        if actif: b.add_css_class("actif")
        v = boite(True, 2, valign=Gtk.Align.CENTER)
        ti = self.taille_icone()
        if a: im = gicon_image(a.get_icon(), ti)
        else:
            i = fs[0].app_id if fs else ""; connu = i and Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).has_icon(i)
            im = gicon_image(Gio.ThemedIcon.new(i), ti) if connu else ico("app-window", ti)
        if not fs and time.time() < getattr(self, "_lancements", {}).get(cle, 0): b.add_css_class("rebond")     # appli en cours d'ouverture
        nom = a.get_display_name() if a else (fs[0].titre if fs else "")
        if self.cfg.get("barre_style") == "onglets" and fs:     # style « onglets » : icône + titre
            b.add_css_class("tb-onglet")
            h = boite(False, 8); im.set_pixel_size(20); h.append(im)
            h.append(label((fs[0].titre if len(fs) == 1 and fs[0].titre else nom) + (" (%d)" % len(fs) if len(fs) > 1 else ""), "petit", ellipsize=True, largeur=18))
            v.append(h)
        else:
            v.append(im)
        pr = self.progres.get(a.get_id()) if a else None
        if pr is not None:                                       # progression (somme, téléchargements…)
            pb = Gtk.ProgressBar(fraction=max(0, min(1, pr)), halign=Gtk.Align.CENTER); pb.set_size_request(26, -1); pb.add_css_class("tb-progres"); v.append(pb)
        else:
            ind = Gtk.Box(halign=Gtk.Align.CENTER); ind.add_css_class("tb-ind")
            if actif: ind.add_css_class("actif")
            elif not fs: ind.add_css_class("vide")
            v.append(ind)
        nb = self.notifs_de(a, fs) if self.cfg.get("barre_badges_apps", True) else 0
        dessus = any(f.id in getattr(self, "au_dessus", ()) for f in fs)
        if dessus:                      # fenêtre épinglée au premier plan : cadre couleur d'accent + punaise
            b.add_css_class("au-dessus")
            ov0 = Gtk.Overlay(); ov0.set_child(v); pu = boite(False, 0, "epingle-badge", halign=Gtk.Align.START, valign=Gtk.Align.START); pu.append(ico("pin", 10, self.p.get("fond", "#1c1a18"))); ov0.add_overlay(pu); v = ov0
        if nb:
            ov = Gtk.Overlay(); ov.set_child(v)
            pa = label(str(nb) if nb < 10 else "9+", "badge", xalign=0.5); pa.set_halign(Gtk.Align.END); pa.set_valign(Gtk.Align.START); ov.add_overlay(pa)
            b.set_child(ov)
        else:
            b.set_child(v)
        b.set_tooltip_text((fs[0].titre if len(fs) == 1 and fs[0].titre else nom + (" — %d fenêtres" % len(fs) if len(fs) > 1 else "")) + (" · %d notification%s" % (nb, "s" if nb > 1 else "") if nb else ""))
        if dessus: b.set_tooltip_text(b.get_tooltip_text() + " · toujours au premier plan (Ctrl+Super+T)")
        def clic(*_):
            if not fs:
                if a: self.lancer_depuis_barre(cle, a, b)
            elif len(fs) == 1:
                self.fenetres.clic(fs[0])
            else:
                # plusieurs fenêtres de la même appli : on choisit laquelle, avec l'aperçu de chacune (comme Windows)
                if etat_ap.get("pop"):
                    p = etat_ap["pop"]; etat_ap["pop"] = None; p.popdown()
                self.apercus_fenetres(b, a, nom, fs, autohide=True)
        etat_ap = {}
        b.connect("clicked", clic)
        if a: clic_milieu(b, lambda: self.lancer_depuis_barre(cle, a, b))
        # glisser une appli sur une autre : nouvel ordre des applis épinglées (une appli ouverte non épinglée s'épingle)
        if a is not None: glisser_deposer(b, cle, lambda src, cle=cle: self.reordonner("epingles", src, cle))
        def menu():
            items = [("app-window", nom[:40], lambda: apps.lancer(a) if a else None)] if a else []
            # liste de raccourcis (comme Windows) : actions de l'appli (nouvelle fenêtre…) et ses fichiers récents
            if a is not None and hasattr(a, "list_actions"):
                try:
                    for act in a.list_actions()[:5]:
                        items.append(("chevron-right", a.get_action_name(act), lambda act=act: a.launch_action(act, None)))
                except Exception: pass
                try: rec = apps.recents_de(a)
                except Exception: rec = []
                if rec:
                    items.append(None)
                    for f in rec: items.append(("file", os.path.basename(f)[:40], lambda f=f: apps.lancer(a, [f])))
                    items.append(None)
            if a:
                ep = cle in self.cfg["epingles"]
                items.append(("pin-off" if ep else "pin", "Désépingler de la barre" if ep else "Épingler à la barre", lambda: self.epingler(cle, not ep)))
                items.append(("swatch-book", "Changer l'icône…", lambda: S.detacher(["xiii-icones", "--app", a.get_id()])))
                if a.get_id().startswith("xiii-site-"):
                    items.append(("trash-2", "Retirer ce site", lambda: (S.detacher(["xiii-site", "--retirer", a.get_id()]), GLib.timeout_add(600, lambda: (setattr(self, "cfg", config.charger()), self.maj_taches(), False)[2]))))
            if fs:
                items.append(None)
                items.append(("x", "Fermer la fenêtre" if len(fs) == 1 else "Fermer toutes les fenêtres", lambda: [self.fenetres.fermer(f) for f in fs]))
            if items: popover_menu(b, items)
        clic_droit(b, menu)
        if fs and self.cfg.get("apercu_survol", True):
            m = Gtk.EventControllerMotion(); etat = {"src": 0, "pop": None}
            def entre(*_):
                def montre():
                    etat["src"] = 0
                    if etat["pop"] or self.ouvert: return False
                    etat["pop"] = self.apercus_fenetres(b, a, nom, fs, autohide=False); etat_ap["pop"] = etat["pop"]
                    return False
                etat["src"] = GLib.timeout_add(650, montre)
            def sort(*_):
                if etat["src"]: GLib.source_remove(etat["src"]); etat["src"] = 0
                if etat["pop"]:
                    p = etat["pop"]; etat["pop"] = None
                    GLib.timeout_add(350, lambda: (p.popdown(), False)[1])
            m.connect("enter", entre); m.connect("leave", sort); b.add_controller(m)
        return b

    def apercus_fenetres(self, b, a, nom, fs, autohide=False):
        """Aperçus des fenêtres d'une appli au-dessus de son bouton : clic = afficher, croix = fermer.
        Côte à côte quand elles sont peu nombreuses (comme Windows), en colonne au-delà de 4."""
        pop = Gtk.Popover(has_arrow=False, autohide=autohide); pop.set_parent(b); pop.set_position(self.cote_popover())
        v = boite(len(fs) > 4, 6, margin_top=8, margin_bottom=8, margin_start=8, margin_end=8)
        for f in fs:
            c = boite(True, 6, "carte"); c.set_size_request(220, -1)
            h = boite(False, 8); h.append(gicon_image(a.get_icon(), 16) if a else ico("app-window", 16)); h.append(label(f.titre or nom, "petit", "gras", hexpand=True, ellipsize=True, largeur=28))
            h.append(bouton(None, "x", "plat", taille=12, role="d", tip="Fermer la fenêtre", rappel=lambda f=f, pop=pop: (self.fenetres.fermer(f), pop.popdown()))); c.append(h)
            mp = self.miniatures.chemin(f) if hasattr(self, "miniatures") else None
            if mp:
                pic = Gtk.Picture.new_for_filename(mp); pic.set_content_fit(Gtk.ContentFit.COVER); pic.set_size_request(220, 124); pic.add_css_class("miniature"); c.append(pic)
            g = Gtk.GestureClick(); g.connect("released", lambda gg, *_x, f=f: (gg.get_widget().get_ancestor(Gtk.Popover).popdown(), self.fenetres.activer(f))); c.add_controller(g)
            v.append(c)
        # groupes d'ancrage (labwc-XIII) : fenêtres ancrées ensemble, rouvertes ensemble d'un clic (comme Windows 11)
        try:
            from . import labwc_xiii as LX
            tous = self.fenetres.liste() if self.fenetres and self.fenetres.ok else []
            for grp in [g for g in LX.groupes(tous) if any(f in g for f in fs)][:2]:
                c = boite(True, 6, "carte", "carte-groupe"); c.set_size_request(220, -1)
                h = boite(False, 4)
                for f in grp[:4]:
                    ag = apps.pour_fenetre(f.app_id); h.append(gicon_image(ag.get_icon(), 18) if ag else ico("app-window", 18))
                h.append(label("Groupe de %d fenêtres" % len(grp), "petit", "gras", hexpand=True, ellipsize=True, largeur=22)); c.append(h)
                c.append(label(" + ".join((f.titre or f.app_id or "")[:24] for f in grp[:3]), "petit", "attenue", ellipsize=True, largeur=30))
                c.set_tooltip_text("Rouvrir les fenêtres ancrées ensemble")
                g = Gtk.GestureClick(); g.connect("released", lambda gg, *_x, f=grp[0]: (gg.get_widget().get_ancestor(Gtk.Popover).popdown(), self.fenetres.activer(f))); c.add_controller(g)
                v.append(c)
        except Exception: pass
        pop.set_child(v); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup()
        return pop

    def icones_zone(self, cachees=None):
        """Icônes des applis en fond, dans l'ordre choisi (glisser pour réordonner). Façon Windows 11 : cachees=True → celles du
        chevron « ^ », cachees=False → celles gardées dans la barre (tray_visibles)."""
        ordre = self.cfg.get("tray_ordre") or []; vis = self.cfg.get("tray_visibles") or []
        L = [(cle, it) for cle, it in list(self.zone.items.items()) if it.get("statut") != "Passive"]
        L.sort(key=lambda x: ordre.index(x[1].get("sid")) if x[1].get("sid") in ordre else len(ordre))
        if cachees is not None: L = [x for x in L if (x[1].get("sid") not in vis) == cachees]
        return L

    def bouton_zone(self, cle, it, taille):
        b = self.zone.bouton(cle, taille); sid = it.get("sid") or cle
        glisser_deposer(b, "tray:" + sid, lambda src, sid=sid: self.deposer_zone(src, sid))
        return b

    def deposer_zone(self, src, cible, visible=None):
        """Icône « src » lâchée sur l'icône « cible » (ou sur la barre / la bulle : cible None, visible True/False)."""
        if not src.startswith("tray:"): return
        s_ = src[5:]; ordre = [x for x in (self.cfg.get("tray_ordre") or []) if x != s_]
        tous = [it.get("sid") for _c, it in self.icones_zone()]
        for x in tous:
            if x and x not in ordre and x != s_: ordre.append(x)
        ordre.insert(ordre.index(cible) if cible in ordre else len(ordre), s_)
        kw = dict(tray_ordre=ordre)
        vis = list(self.cfg.get("tray_visibles") or [])
        if visible is None and cible is not None: visible = cible in vis
        if visible is True and s_ not in vis: vis.append(s_)
        if visible is False and s_ in vis: vis.remove(s_)
        kw["tray_visibles"] = vis
        self.cfg = config.modifier(_histo=False, **kw); self.maj_zone()

    def maj_zone(self):
        vider(self.zone_notif)
        onze = self.imit() == "onze"
        for cle, it in self.icones_zone(False if onze else None):
            self.zone_notif.append(self.bouton_zone(cle, it, 14 if self.cfg.get("notif_petites", True) else 18))
        self.zone_notif.set_visible(bool(self.zone_notif.get_first_child()) if onze else True)
        if not getattr(self, "_zone_cible", False):          # lâcher une icône du chevron sur la barre : elle y reste visible
            self._zone_cible = True
            dt = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)
            dt.connect("drop", lambda t, v, x, y: (GLib.idle_add(lambda: (self.deposer_zone(v, None, True), False)[1]), True)[1] if str(v).startswith("tray:") else False)
            self.zone_notif.add_controller(dt)

    def epingler_site(self):
        """Petite fenêtre : adresse et nom ; le site devient une icône de la barre (xiii-site)."""
        w = Gtk.Window(title="Épingler un site web", modal=False); w.set_default_size(420, -1)
        v = boite(True, 10, margin_start=18, margin_end=18, margin_top=16, margin_bottom=16); w.set_child(v)
        v.append(label("Épingler un site web", "titre")); v.append(label("Il s'ouvrira dans sa propre fenêtre, avec son icône dans la barre et ses notifications.", "attenue", wrap=True, xalign=0))
        u = Gtk.Entry(placeholder_text="Adresse, ex. web.whatsapp.com"); n = Gtk.Entry(placeholder_text="Nom (facultatif)"); v.append(u); v.append(n)
        etat = label("", "petit", "attenue", xalign=0); v.append(etat)
        ok = bouton("Épingler", "pin", "pilule"); v.append(ok)
        def go(*_):
            if not u.get_text().strip(): return
            ok.set_sensitive(False); etat.set_text("Récupération de l'icône du site…")
            def fini(r):
                if r and r.returncode == 0: w.close(); self.cfg = config.charger(); self.maj_taches()
                else: etat.set_text("Échec : vérifiez l'adresse"); ok.set_sensitive(True)
            S.en_fond(lambda: subprocess.run(["xiii-site", "--epingler", u.get_text().strip()] + ([n.get_text().strip()] if n.get_text().strip() else []), capture_output=True, timeout=30), fini)
        ok.connect("clicked", go); u.connect("activate", go); n.connect("activate", go); w.present()

    def epingler(self, cle, on, liste="epingles"):
        L = list(self.cfg[liste])
        if on and cle not in L: L.append(cle)
        if not on and cle in L: L.remove(cle)
        self.cfg = config.modifier(**{liste: L}); self.maj_taches()
        if liste == "menu_epingles": self.menu.remplir_epingles()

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
        pj = boite(False, 6); pj.append(ico("folder-kanban", 14, "c")); pj.append(label(self.cfg.get("projet_actif") or "Choisir un projet", "accent" if self.cfg.get("projet_actif") else "attenue", "petit", "gras")); self.b_projet.set_child(pj)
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
            for k, n, i2, d, _pp in MODES:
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

    def visibilite_barre(self, k=None):
        """Barre des tâches cachée : toujours (réglage), ou dans les modes de travail plein écran (Production, Fiction, Multicam) —
        les applis ouvertes y sont en tuiles, Super + Espace ouvre une appli, Alt + Tab passe de l'une à l'autre."""
        k = k or self.cfg.get("mode_bureau", "classique")
        cache = self.cfg.get("barre_masquee", False) or (k in ("production", "fiction", "multicam") and self.cfg.get("barre_modes_masquee", True))
        auto = self.dock_auto() and not cache
        ile = self.cfg.get("barre_forme") == "ile" and not cache and not self.cfg.get("barre_masquee")
        if hasattr(self, "barre"): self.barre.set_visible(not cache and not auto and not ile)
        self.declencheur_dock(auto)
        if ile and not hasattr(self, "ile"):
            from .ile import Ile
            self.ile = Ile(self)
        if hasattr(self, "ile"):
            self.ile.montrer(ile)
            if ile: self.ile.maj()

    def dock_auto(self):
        """Barre qui se cache toute seule : le Dock (réglage du Dock) ou n'importe quelle forme (« Masquer automatiquement »)."""
        if self.cfg.get("barre_masquee") or self.cfg.get("barre_forme") == "ile": return False
        if self.cfg.get("barre_forme") == "dock": return self.cfg.get("dock_masquage", True)
        return bool(self.cfg.get("barre_auto", False))

    def declencheur_dock(self, actif):
        """Dock qui se cache tout seul : une bande de 3 px au bord de l'écran le fait apparaître au passage de la souris ;
        il se recache 0,8 s après le départ de la souris (sauf si un panneau est ouvert)."""
        T, B, L, R = LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT
        d = getattr(self, "_decl", None)
        if not actif:
            if d: d.set_visible(False)
            return
        bord = {"bas": B, "haut": T, "gauche": L, "droite": R}[self.position_barre()]
        if d is not None and getattr(self, "_bord_decl", bord) != bord:      # autre bord : nouvelle bande (pas de ré-ancrage d'une surface cachée)
            d.destroy(); d = self._decl = None
        self._bord_decl = bord
        if d is None:
            d = Gtk.Window(application=self); couche(d, LS.Layer.TOP, (bord,), ns="xiii-dock-bord", exclusif=0)
            d.set_child(Gtk.Box()); self._decl = d
            m = Gtk.EventControllerMotion(); m.connect("enter", lambda *_: self.montrer_dock()); d.add_controller(m)
            if not getattr(self, "_m_dock", None):
                m2 = Gtk.EventControllerMotion(); m2.connect("leave", lambda *_: self.cacher_dock_bientot()); m2.connect("enter", lambda *_: self._annuler_cache_dock()); self.barre.add_controller(m2); self._m_dock = m2
        vert = bord in (L, R)
        for e in (T, B, L, R): LS.set_anchor(d, e, e == bord or (e in ((T, B) if vert else (L, R))))
        d.set_default_size(3 if vert else 1, 1 if vert else 3); d.get_child().set_size_request(3 if vert else -1, -1 if vert else 3)
        LS.set_exclusive_zone(self.barre, 0); d.present()

    def montrer_dock(self):
        if not self.dock_auto(): return
        self._annuler_cache_dock(); self.barre.set_visible(True)

    def _annuler_cache_dock(self):
        if getattr(self, "_dock_src", 0): GLib.source_remove(self._dock_src); self._dock_src = 0

    def cacher_dock_bientot(self):
        if not self.dock_auto(): return
        self._annuler_cache_dock()
        def go():
            self._dock_src = 0
            if self.ouvert: self._dock_src = GLib.timeout_add(800, go) or 0; return False     # panneau ouvert : on attend
            self.barre.set_visible(False); return False
        self._dock_src = GLib.timeout_add(800, go)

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

    def ecouter_gestes(self):
        """Gestes du pavé tactile (service xiii-gestes) : bureaux, vue des tâches, bureau, menu Démarrer…"""
        f = "/run/xiii/gestes"
        if not os.path.exists(f) or S.DEMO: return
        self._g_pos = os.path.getsize(f)
        def change(*_):
            try:
                with open(f) as o:
                    o.seek(self._g_pos if self._g_pos <= os.path.getsize(f) else 0); txt = o.read(); self._g_pos = o.tell()
            except OSError: return
            for l in txt.splitlines():
                g = l.split(" ", 1)[-1].strip()
                from .raccourcis import GESTES
                if self.cfg.get("gestes", True) and g in GESTES: self.geste(GESTES[g][0])
        self._g_mon = Gio.File.new_for_path(f).monitor_file(Gio.FileMonitorFlags.NONE, None); self._g_mon.connect("changed", change)

    def geste(self, a):
        from . import raccourcis
        if a == "bureau-suivant": raccourcis.declencher("GoToDesktop", {"to": "right"}, "C-W-Right")
        elif a == "bureau-precedent": raccourcis.declencher("GoToDesktop", {"to": "left"}, "C-W-Left")
        else: self.basculer(a)

    def antivol(self):
        """Antivol XIII : écoute du canal privé tant qu'il est activé."""
        if S.DEMO or not self.cfg.get("antivol") or not self.cfg.get("antivol_canal"): return
        p = getattr(self, "_antivol", None)
        if p and p.poll() is None: return
        self._antivol = subprocess.Popen(["xiii-antivol"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    def sauvegarde_auto(self):
        """Sauvegarde XIII : une fois par jour vers chaque destination présente, jamais en mode Tournage."""
        if S.DEMO or self.cfg.get("profil") == "tournage" or not os.path.exists(os.path.expanduser("~/.config/xiii/sauvegarde.json")): return True
        if subprocess.run(["pgrep", "-f", "xiii.sauvegarde import"], capture_output=True).returncode != 0:
            S.detacher(["nice", "-n", "15", "ionice", "-c", "3", "xiii-sauvegarde", "--auto"])
        return True

    def rappels_agenda(self):
        """Rappels de Calendrier XIII, même fenêtre fermée."""
        if S.DEMO or not os.path.exists(os.path.expanduser("~/.local/share/xiii/agenda.json")): return True
        try:
            from . import agenda
            import datetime as _dt
            for e in agenda.rappels_a_venir():
                h = _dt.datetime.fromisoformat(e["debut"]).strftime("%H:%M")
                S.detacher(["notify-send", "-a", "Calendrier XIII", "-i", "xiii-calendrier", "-u", "critical" if e.get("rappel") in (0, 5) else "normal",
                            "%s à %s" % (e["titre"], h), e.get("lieu") or "Dans %d min" % int(e["rappel"])])
        except Exception as ex:
            print("rappels agenda :", ex)
        return True

    def maj_nuit(self):
        """Applications de l'utilisateur (Flathub, GitHub) mises à jour vers 3 h, si activé ; jamais en mode Tournage."""
        if S.DEMO or not self.cfg.get("maj_nuit") or self.cfg.get("profil") == "tournage": return True
        h = time.localtime().tm_hour
        try: der = os.path.getmtime(os.path.expanduser("~/.local/share/xiii/maj-apps.json"))
        except OSError: der = 0
        if (3 <= h < 6 and time.time() - der > 20 * 3600) or time.time() - der > 3 * 86400 and der:
            S.detacher(["xiii-logiciels", "--maj-nuit"])
        return True

    def surveiller_streamdeck(self):
        """Stream Deck branché → Boutons XIII (pages natives), sauf si Companion est choisi."""
        if S.DEMO or not self.cfg.get("streamdeck_xiii", True): return True
        p = getattr(self, "_sd", None)
        if p and p.poll() is None: return True
        from . import streamdeck
        if streamdeck.present():
            import subprocess
            self._sd = subprocess.Popen(["xiii-streamdeck"], stdout=open(os.path.expanduser("~/.cache/xiii/streamdeck.log"), "w"), stderr=subprocess.STDOUT, start_new_session=True)
        return True

    def noter_pret(self):
        """Heure d'affichage du bureau (secondes depuis l'allumage) : mesurée par les essais et par Paramètres › Démarrage."""
        try:
            up = float(open("/proc/uptime").read().split()[0])
            open(os.path.join(GLib.get_user_runtime_dir(), "xiii-bureau-pret"), "w").write("%.1f" % up)
            import json
            f = os.path.expanduser("~/.local/share/xiii/demarrages.json")
            try: L = json.load(open(f))
            except Exception: L = []
            L = (L + [{"date": time.strftime("%Y-%m-%d %H:%M"), "bureau_s": round(up, 1)}])[-30:]
            os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(L, open(f, "w"))
        except Exception: pass
        return False

    def precharger(self):
        """Les 5 applis les plus utilisées sont lues à l'avance dans la mémoire cache (démarrage plus rapide ensuite)."""
        if S.DEMO or not self.cfg.get("precharge", True): return False
        def fond():
            import json, shutil, re as _re
            try: d = json.load(open(apps.USAGE))
            except Exception: return
            fichiers = set()
            for k, _n in sorted(d.items(), key=lambda x: -x[1])[:5]:
                a = Gio.DesktopAppInfo.new(k) if k else None
                if not a: continue
                exe = shutil.which((a.get_executable() or "").split("/")[-1]) or a.get_executable()
                if not exe or not os.path.exists(exe): continue
                fichiers.add(os.path.realpath(exe))
                try:
                    txt = open(exe, "rb").read(4096)
                    m = _re.search(rb"from xiii\.(\w+) import", txt)
                    if m: fichiers.update(f for f in os.popen("ls /usr/lib/xiii/xiii/__pycache__/%s.*.pyc 2>/dev/null" % m.group(1).decode()).read().split())
                    elif not txt.startswith(b"#!"):
                        for l in S.out(["ldd", exe], 5).splitlines():
                            p = l.split("=>")[-1].split("(")[0].strip()
                            if p.startswith("/"): fichiers.add(p)
                except Exception: pass
            for p in list(fichiers)[:200]:
                try:
                    fd = os.open(p, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_WILLNEED); os.close(fd)
                except OSError: pass
        import threading
        threading.Thread(target=fond, daemon=True).start()
        return False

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
        """Retour sur un réseau : les NAS et clouds enregistrés se remontent tout seuls, Envoi XIII se présente aux appareils proches."""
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

    def publier_ecran(self):
        """Modèle, widgets et leurs données (météo, prochains rendez-vous) pour l'écran de connexion (Paramètres › Écran de connexion)."""
        import pwd, json
        d = os.path.join("/var/lib/xiii/connexion", pwd.getpwuid(os.getuid()).pw_name)
        if not os.access("/var/lib/xiii/connexion", os.W_OK): return
        c = self.cfg; e = {"modele": c.get("connexion_modele", "xiii"), "widgets": c.get("connexion_widgets", ["meteo", "batterie"]),
                           "message": c.get("connexion_message", ""), "secondes": c.get("connexion_secondes", False), "fond": c.get("connexion_fond", "compte")}
        m = getattr(self, "_meteo", None)
        if m:
            ic, nom = P.METEO.get(m.get("code"), ("cloud", "")); e["meteo"] = {"t": m.get("t", 0), "icone": ic, "ciel": nom, "ville": c.get("meteo_ville", "")}
        if "agenda" in e["widgets"]:
            try:
                from . import agenda
                n = datetime.datetime.now().astimezone(); L = agenda.evenements(n, n + datetime.timedelta(days=3))
                J = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
                def quand(x):
                    t = datetime.datetime.fromisoformat(x["debut"])
                    return ("aujourd'hui" if t.date() == n.date() else J[t.weekday()]) + ("" if x.get("journee") else " à " + t.strftime("%H:%M"))
                e["agenda"] = [{"titre": x["titre"], "debut": x["debut"][:16], "quand": quand(x)} for x in L if not x.get("journee") or x["debut"][:10] >= n.date().isoformat()][:3]
            except Exception: e["agenda"] = []
        try:
            os.makedirs(d, exist_ok=True); os.chmod(d, 0o755)
            json.dump(e, open(os.path.join(d, "ecran.json.tmp"), "w"), ensure_ascii=False); os.replace(os.path.join(d, "ecran.json.tmp"), os.path.join(d, "ecran.json"))
            os.chmod(os.path.join(d, "ecran.json"), 0o644)
        except Exception as x: print("écran de connexion :", x, file=sys.stderr)

    def publier_connexion(self, fond):
        """Photo du compte et fond d'écran, copiés pour l'écran de connexion (il ne peut pas lire le dossier personnel)."""
        import pwd, json
        d = os.path.join("/var/lib/xiii/connexion", pwd.getpwuid(os.getuid()).pw_name)
        if not os.access("/var/lib/xiii/connexion", os.W_OK): return
        os.makedirs(d, exist_ok=True); os.chmod(d, 0o755)
        face = os.path.expanduser("~/.face")
        sig = json.dumps([fond, os.path.getmtime(fond) if os.path.exists(fond) else 0, os.path.getmtime(face) if os.path.exists(face) else 0])
        try: deja = open(os.path.join(d, ".sig")).read() == sig
        except OSError: deja = False
        from gi.repository import GdkPixbuf
        try:
            if deja: pass
            elif os.path.exists(fond) and not fond.lower().endswith((".mp4", ".webm", ".mkv", ".mov")):
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(fond, 1920, 1920, True); pb.savev(os.path.join(d, "fond.tmp"), "jpeg", ["quality"], ["88"])
                os.replace(os.path.join(d, "fond.tmp"), os.path.join(d, "fond")); os.chmod(os.path.join(d, "fond"), 0o644)
            if os.path.exists(face) and not deja:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(face, 256, 256, True); pb.savev(os.path.join(d, "photo.tmp"), "png", [], [])
                os.replace(os.path.join(d, "photo.tmp"), os.path.join(d, "photo")); os.chmod(os.path.join(d, "photo"), 0o644)
            open(os.path.join(d, ".sig"), "w").write(sig)
        except Exception as e:
            print("connexion :", e, file=sys.stderr)
        # diaporama de l'écran de connexion / verrouillage : jusqu'à 12 photos du dossier choisi, copiées en petit
        src = os.path.expanduser(self.cfg.get("connexion_diaporama") or "")
        L = sorted(os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))[:12] if os.path.isdir(src) else []
        sigd = json.dumps([(f, os.path.getmtime(f)) for f in L])
        try:
            if open(os.path.join(d, ".sig-diapo")).read() == sigd: return
        except OSError: pass
        for f in os.listdir(d):
            if f.startswith("diapo-"): os.remove(os.path.join(d, f))
        for i, f in enumerate(L):
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(f, 1920, 1920, True); pb.savev(os.path.join(d, "diapo-%02d" % i), "jpeg", ["quality"], ["85"])
                os.chmod(os.path.join(d, "diapo-%02d" % i), 0o644)
            except Exception: pass
        open(os.path.join(d, ".sig-diapo"), "w").write(sigd)

    def compter_temps(self):
        """Temps d'écran : 30 s de plus pour l'appli au premier plan (pas quand l'écran est verrouillé)."""
        if not self.cfg.get("temps_ecran", True) or not self.fenetres or not self.fenetres.ok: return True
        f = next((f for f in self.fenetres.liste() if f.active), None)
        if f is None or f.reduite: return True
        if subprocess.run(["pgrep", "-x", "swaylock"], capture_output=True).returncode == 0 or os.path.exists(os.path.join(GLib.get_user_runtime_dir(), "xiii-verrou-actif")): return True
        a = apps.pour_fenetre(f.app_id); nom = a.get_display_name() if a else (f.app_id or "Autre")
        from . import temps_ecran as TE
        try: total = TE.ajouter(nom, 30)
        except Exception: return True
        lim = (self.cfg.get("temps_limites") or {}).get(nom)
        if lim and total >= lim * 60 and total - 30 < lim * 60:
            S.detacher(["notify-send", "-a", "Temps d'écran", "-i", "hourglass", "-u", "critical", "Limite atteinte : " + nom,
                        "Vous avez passé %s dans %s aujourd'hui (limite : %s)." % (TE.duree(total), nom, TE.duree(lim * 60))])
        return True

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

    def bureau_change(self, n):
        """Le bureau affiché a changé : fond d'écran propre à ce bureau (s'il y en a un)."""
        if n == getattr(self, "bureau_courant", 1): return
        self.bureau_courant = n
        if (self.cfg.get("fonds_bureaux") or {}): self.services()
        if getattr(self, "vue_ouverte", False) and hasattr(self, "vue_taches"): self.vue_taches.ouvrir()

    def fond_actuel(self):
        f = (self.cfg.get("fonds_bureaux") or {}).get(str(getattr(self, "bureau_courant", 1)))
        if f and os.path.exists(f): return f
        th = self.cfg.get("fond_dynamique")
        if th:                                  # fond dynamique : l'image de la phase du jour (générée une fois, en arrière-plan)
            from . import fonds_dynamiques as FD
            ph = FD.phase(lat=self.cfg.get("meteo_lat", 48.85), lon=self.cfg.get("meteo_lon", 2.35)); self._phase_fond = ph
            img = os.path.join(FD.CACHE, "%s-%s.png" % (th, ph))
            if os.path.exists(img): return img
            if not getattr(self, "_fd_en_cours", False):
                self._fd_en_cours = True
                S.en_fond(lambda: FD.image(ph, th), lambda _r: (setattr(self, "_fd_en_cours", False), self.services()))
        return self.cfg["fond"]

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
        bx.append(v); self.b_meteo.set_child(bx); self.b_meteo.set_tooltip_text("Widgets — %s, %s" % (self.cfg["meteo_ville"], nom))

    # ============================================================== notifications
    def notif_nouvelle(self, n, remplacee):
        self.maj_badge(); self.maj_taches()
        if n.app not in self._apps_notif:
            self._apps_notif.add(n.app)
            try:
                d = os.path.join(GLib.get_user_cache_dir(), "xiii"); os.makedirs(d, exist_ok=True)
                import json; json.dump(sorted(self._apps_notif), open(os.path.join(d, "notif-apps.json"), "w"))
            except Exception: pass
        if self.ouvert == "volet": self.panneaux["volet"][1].rafraichir()
        if ((self.cfg["ne_pas_deranger"] or getattr(self, "dnd_auto", None)) and n.urgence < 2) or n.app in self.cfg["notif_bloquees"]: return
        if not CONC.laisse_passer(self.cfg, n.app, n.urgence): return          # mode de concentration : seules les applis choisies s'affichent
        if self.ouvert == "volet": return
        if getattr(self, "_visite", None) and self._visite.win.get_visible(): return
        for c in list(self._enfants(self.pile)):
            if getattr(c, "nid", None) == n.id: self.pile.remove(c)
        c = P.carte_notif(n, self); c.nid = n.id
        self.pile.prepend(c)
        while len(self._enfants(self.pile)) > 3: self.pile.remove(self.pile.get_last_child())
        self.bulles.present()
        delai = n.delai if n.delai and n.delai > 0 else (12000 if n.urgence >= 2 else int(self.cfg.get("notif_duree", 6)) * 1000)
        if n.urgence < 2 or n.delai > 0:
            GLib.timeout_add(delai, lambda: (self.retirer_bulle(n.id), False)[1])

    def placer_bulles(self):
        """Position des notifications : bas droite (défaut), haut droite, haut centre (Paramètres › Personnalisation)."""
        HB = TAILLES_BARRE.get(self.cfg.get("barre_taille"), TAILLES_BARRE["normale"])[0]
        pos = self.cfg.get("notif_position", "bas-droite"); w = self.bulles
        for e in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT): LS.set_anchor(w, e, False); LS.set_margin(w, e, 0)
        if pos == "haut-droite": LS.set_anchor(w, LS.Edge.TOP, True); LS.set_anchor(w, LS.Edge.RIGHT, True); LS.set_margin(w, LS.Edge.TOP, 44); LS.set_margin(w, LS.Edge.RIGHT, 10)
        elif pos == "haut-centre": LS.set_anchor(w, LS.Edge.TOP, True); LS.set_margin(w, LS.Edge.TOP, 44)
        else: LS.set_anchor(w, LS.Edge.BOTTOM, True); LS.set_anchor(w, LS.Edge.RIGHT, True); LS.set_margin(w, LS.Edge.BOTTOM, HB + 10); LS.set_margin(w, LS.Edge.RIGHT, 10)

    def _enfants(self, b):
        L = []; c = b.get_first_child()
        while c: L.append(c); c = c.get_next_sibling()
        return L

    def retirer_bulle(self, nid):
        for c in self._enfants(self.pile):
            if getattr(c, "nid", None) == nid: self.pile.remove(c)
        if not self._enfants(self.pile): self.bulles.set_visible(False)

    def notif_fermee(self, nid):
        self.retirer_bulle(nid); self.maj_badge(); self.maj_taches()
        if self.ouvert == "volet": self.panneaux["volet"][1].rafraichir()

    def maj_badge(self):
        n = len(self.serveur.liste) if self.serveur else 0
        self.badge.set_text(str(n) if n < 100 else "99+"); self.badge.set_visible(n > 0 and self.cfg["barre_badge"])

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
        if ancien.get("projet_actif") != cfg.get("projet_actif") and hasattr(self, "b_projet"):
            pj = boite(False, 6); pj.append(ico("folder-kanban", 14, "c"))
            pj.append(label(cfg.get("projet_actif") or "Choisir un projet", "accent" if cfg.get("projet_actif") else "attenue", "petit", "gras")); self.b_projet.set_child(pj)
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

    def processus(self, nom, cmd):
        p = self.procs.get(nom)
        if p and p.poll() is None and getattr(p, "_cmd", None) == cmd: return
        self.arreter(nom)
        if cmd:
            try:
                p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); p._cmd = cmd; self.procs[nom] = p
            except OSError:
                pass

    def arreter(self, nom):
        p = self.procs.pop(nom, None)
        if p and p.poll() is None:
            p.terminate()
            try: p.wait(2)
            except Exception: p.kill()

    def extraits_auto(self, c):
        """Remplacement pendant la frappe : publie les abréviations au service xiii-clavier et tape le texte qu'il demande."""
        uid = os.getuid(); f = "/run/xiii-clavier/abrev-%d.json" % uid; tape = "/run/xiii-clavier/tape-%d" % uid
        if not (c.get("extraits_auto") and os.path.isdir("/run/xiii-clavier")):
            try: os.remove(f)
            except OSError: pass
            return
        from .outils import EXTRAITS_DEFAUT, developper
        L = c.get("extraits") or EXTRAITS_DEFAUT
        try:
            import json; json.dump([e["a"] for e in L if e["a"].isalnum()], open(f, "w")); os.chmod(f, 0o644)
        except OSError: return
        if getattr(self, "_tape_suivi", None): return
        def lu():
            try: a = open(tape).read().strip(); os.remove(tape)
            except OSError: return True
            L2 = config.charger().get("extraits") or EXTRAITS_DEFAUT
            e = next((x for x in L2 if x["a"].lower() == a), None)
            if e: threading.Thread(target=lambda: subprocess.run(["wtype", developper(e["t"])]), daemon=True).start()
            return True
        self._tape_suivi = GLib.timeout_add(150, lu)

    def suivre_badges_sites(self):
        """Pastilles des sites épinglés : relues quand le fichier des compteurs change."""
        if getattr(self, "_badges_suivi", None): return
        f = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-badges.json"); vu = [0]
        def tic():
            try: m = os.path.getmtime(f)
            except OSError: return True
            if m != vu[0]: vu[0] = m; self.maj_taches()
            return True
        self._badges_suivi = GLib.timeout_add_seconds(2, tic)

    def services(self, premier=False):
        c = dict(self.cfg); c["fond"] = self.fond_actuel()          # un fond par bureau virtuel (Vue des tâches › clic droit)
        if os.path.exists(c["fond"]):
            # fond animé (dérive lente + lueur, ou vidéo) ; sinon image fixe — une vidéo choisie comme fond est toujours animée
            if c.get("fond_anime") or c["fond"].lower().endswith((".mp4", ".webm", ".mkv", ".mov", ".m4v")):
                self.processus("fond", ["xiii-fond-anime", c["fond"], theme.palette(c)["accent"]])   # nouvel accent → relancé avec la bonne lueur
            else:
                self.processus("fond", ["swaybg", "-m", c["fond_mode"], "-i", c["fond"]])
        S.en_fond(self.publier_connexion, None, c["fond"])
        GLib.idle_add(lambda: (self.publier_ecran(), False)[1])
        if c.get("presse_sync") and c.get("presse_sync_code") and not S.DEMO: self.processus("presse_sync", ["xiii-presse-sync", "--groupe", __import__("hashlib").sha256(c["presse_sync_code"].encode()).hexdigest()[:8], c.get("presse_sync_nom") or ""])
        else: self.arreter("presse_sync")
        self.extraits_auto(c)
        self.suivre_badges_sites()
        h = c.get("nocturne_heures") or ""
        if re.fullmatch(r"\d\d:\d\d-\d\d:\d\d", h) and not c["lumiere_nocturne"]:       # programmée : chaude le soir, neutre le matin
            a, b = h.split("-"); t = int(c["nocturne_temp"])
            self.processus("nuit", ["wlsunset", "-t", str(t), "-T", "6500", "-s", a, "-S", b, "-d", "1200"])
        elif c["lumiere_nocturne"]:
            t = int(c["nocturne_temp"]); self.processus("nuit", ["wlsunset", "-t", str(t), "-T", str(t + 1), "-S", "00:00", "-s", "23:59", "-d", "60"])
        else:
            self.arreter("nuit")
        if profils.eveil(c):
            self.arreter("veille")
        else:
            cmd = ["swayidle", "-w"]
            if c.get("veille_mode", "aucun") != "aucun" and int(c.get("veille_delai", 0)) > 0:
                cmd += ["timeout", str(int(c["veille_delai"])), "xiii-veille", "resume", "pkill -f xiii.veille"]
            if c["verrou_actif"] and int(c["veille_ecran"]) > 0:
                cmd += ["timeout", str(int(c["veille_ecran"])), "pkill -f xiii.veille; xiii-verrou"]
            cmd += ["before-sleep", "xiii-verrou"]
            self.processus("veille", cmd)
        if premier: self.automontage()
        if premier:
            for nom, e in (c.get("ecrans") or {}).items():
                S.en_fond(S.regler_ecran, None, nom, e.get("w"), e.get("h"), e.get("hz"), e.get("echelle"), e.get("rotation"), None, bool(e.get("perso")), e.get("pos"))
            if profils.courant(c)[0] != "normal": self.appliquer_profil(profils.courant(c)[0], silencieux=True)
            if c.get("reprise_session"): GLib.timeout_add_seconds(4, lambda: (self.reprendre_session(), False)[1])
            if c.get("jeu_console") and profils.courant(c)[0] == "jeu": S.detacher(["steam", "-gamepadui"])
        GLib.timeout_add_seconds(60, self.memoriser_session) if premier else None
        if premier:
            self._auto = theme.theme_effectif(c); GLib.timeout_add_seconds(300, self.theme_auto)

    def automontage(self):
        """Clés USB, cartes et disques externes montés par le bureau lui-même (remplace udiskie : ~30 Mo de mémoire en moins)."""
        self._vm = Gio.VolumeMonitor.get()
        def ajout(vm, vol):
            if not self.cfg.get("montage_auto", True) or vol.get_mount() or not vol.can_mount() or not vol.should_automount(): return
            nom = vol.get_name()
            def fini(v, res):
                try:
                    v.mount_finish(res)
                except GLib.Error as e:
                    if "annul" not in str(e).lower() and "cancel" not in str(e).lower():
                        S.detacher(["notify-send", "-a", "Disques", "-i", "drive-removable-media", "Impossible d'ouvrir « %s »" % nom, e.message])
                    return
                m = v.get_mount(); chemin = m.get_root().get_path() if m and m.get_root() else None
                if not chemin: return
                def attendre():
                    return subprocess.run(["notify-send", "-a", "Disques", "-i", "drive-removable-media", "--action=ouvrir=Ouvrir", "Support branché : " + nom, chemin],
                                          capture_output=True, text=True, timeout=600).stdout.strip()
                S.en_fond(attendre, lambda r: S.detacher(["xiii-fichiers", chemin]) if r == "ouvrir" else None)
            vol.mount(Gio.MountMountFlags.NONE, Gtk.MountOperation.new(None), None, fini)
        self._vm.connect("volume-added", ajout)
        from . import sons
        self._vm.connect("volume-added", lambda *_: sons.jouer("device-added", self.cfg))
        self._vm.connect("volume-removed", lambda *_: sons.jouer("device-removed", self.cfg))

    def theme_auto(self):
        """Thème Auto : passe au clair au lever du soleil, au sombre au coucher."""
        if self.cfg.get("theme") in ("auto", "studioauto") or (theme.imitation(self.cfg) and self.cfg.get("imitation_apparence") == "auto"):
            e = theme.theme_effectif(self.cfg)
            if e != getattr(self, "_auto", e):
                self._auto = e; c = self.cfg
                f = theme.fond_assorti(c)
                if f != c["fond"]: config.modifier(fond=f)
                self.fondu_ecran()
                theme.appliquer_systeme(c); self.p = theme.palette(c); couleurs(c); self.css.load_from_string(theme.css_shell(c))
            self._auto = e
        return True

    def fondu_ecran(self, duree=900):
        """Passage jour / nuit en douceur : une photo de l'écran posée par-dessus s'efface pendant que le thème change."""
        if S.DEMO or not shutil.which("grim"): return
        import tempfile
        from .vues import surface
        mons = Gdk.Display.get_default().get_monitors()
        for i in range(mons.get_n_items()):
            m = mons.get_item(i); f = os.path.join(tempfile.gettempdir(), "xiii-fondu-%d.png" % i)
            try: subprocess.run(["grim", "-o", m.get_connector() or "", f], timeout=2, check=True)
            except Exception: continue
            w = surface(self, "xiii-fondu", clavier=LS.KeyboardMode.NONE); LS.set_monitor(w, m)
            p = Gtk.Picture.new_for_filename(f); p.set_content_fit(Gtk.ContentFit.FILL); w.set_child(p); w.present()
            debut = time.monotonic()
            def pas(w=w, f=f):
                x = (time.monotonic() - debut) * 1000 / duree
                if x >= 1:
                    w.destroy()
                    try: os.remove(f)
                    except OSError: pass
                    return False
                w.set_opacity(1 - x * x * (3 - 2 * x)); return True
            GLib.timeout_add(16, pas)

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
        self.tournage_taches(k == "tournage")
        if (k == "tournage") != bool(self.cfg.get("animations_coupees_tournage")):    # animations coupées le temps de la captation
            if k == "tournage" and self.cfg.get("animations", True): config.modifier(_histo=False, animations=False, animations_coupees_tournage=True)
            elif k != "tournage" and self.cfg.get("animations_coupees_tournage"): config.modifier(_histo=False, animations=True, animations_coupees_tournage=False)
        if not silencieux:
            S.detacher(["notify-send", "-a", "OS XIII", "-i", "preferences-system", "Profil " + nom, desc])

    def mode_tournage(self, on):
        config.modifier(profil="tournage" if on else "normal", mode_tournage=on)

    def tournage_taches(self, on):
        """Mode / profil Tournage : rien ne doit ralentir l'ordinateur pendant une captation."""
        if S.DEMO: return
        if on:
            # indexation des fichiers, miniatures, mises à jour en attente, Envoi XIII silencieux
            for p in ("localsearch-3", "tracker-miner-fs-3", "tracker-extract-3", "tumblerd", "xiii-miniature", "apt-get", "flatpak"):
                S.detacher(["pkill", "-STOP", "-x", p])
            S.detacher(["systemctl", "--user", "stop", "localsearch-3.service", "tracker-miner-fs-3.service"])
        else:
            for p in ("localsearch-3", "tracker-miner-fs-3", "tracker-extract-3", "tumblerd", "xiii-miniature", "apt-get", "flatpak"):
                S.detacher(["pkill", "-CONT", "-x", p])

    # ============================================================== timecode
    def demarrer_timecode(self):
        if getattr(self, "_tc_src", 0): GLib.source_remove(self._tc_src); self._tc_src = 0
        on = bool(self.cfg.get("timecode")); self.l_tc.set_visible(on)
        if not on: return
        fps = int(self.cfg.get("timecode_fps", 25)) or 25
        from . import ltc
        etat = {"ntp": None, "n": 0}
        def tic():
            t = time.time(); lt = time.localtime(t)
            l = ltc.lire_partage(1.5) if self.cfg.get("timecode_source") == "ltc" else None
            self.l_tc.set_text(l or "%02d:%02d:%02d:%02d" % (lt.tm_hour, lt.tm_min, lt.tm_sec, int((t % 1) * fps)))
            etat["n"] += 1
            if etat["n"] % (fps * 60) == 1 and not S.DEMO:        # une fois par minute : l'horloge est-elle synchronisée (NTP) ?
                etat["ntp"] = S.out(["timedatectl", "show", "-p", "NTPSynchronized", "--value"], 2).strip() == "yes"
            self.l_tc.set_tooltip_text(("Timecode LTC reçu" if l else "Timecode de l'horloge") + (" · heure synchronisée par Internet (NTP)" if etat["ntp"] else " · ⚠ heure NON synchronisée" if etat["ntp"] is False else "")
                                       + " · partagé avec la Suite XIII")
            (self.l_tc.add_css_class if etat["ntp"] is False and not l else self.l_tc.remove_css_class)("attenue")
            return True
        self._tc_src = GLib.timeout_add(int(1000 / fps), tic); tic()

    # ============================================================== reprise de session
    def memoriser_session(self):
        try:
            ids = []
            for f in (self.fenetres.liste() if self.fenetres and self.fenetres.ok else []):
                a = apps.pour_fenetre(f.app_id)
                if a and a.get_id() not in ids and not a.get_id().startswith(("xiii-", "fr.xiii")): ids.append(a.get_id())
            d = os.path.join(GLib.get_user_cache_dir(), "xiii"); os.makedirs(d, exist_ok=True)
            import json; json.dump(ids, open(os.path.join(d, "session.json"), "w"))
        except Exception:
            pass
        return True

    def reprendre_session(self):
        import json
        try: ids = json.load(open(os.path.join(GLib.get_user_cache_dir(), "xiii", "session.json")))
        except Exception: return
        ouverts = {apps.pour_fenetre(f.app_id).get_id() for f in (self.fenetres.liste() if self.fenetres and self.fenetres.ok else []) if apps.pour_fenetre(f.app_id)}
        for i in ids:
            a = apps.par_id(i)
            if a and i not in ouverts: apps.lancer(a)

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

def vue_menu(v=None):
    """Vue de « Toutes les applications » retenue (catégories / az), hors réglages pour ne pas reconstruire le bureau."""
    f = os.path.expanduser("~/.cache/xiii/menu-vue")
    if v:
        try: os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(v)
        except OSError: pass
        return v
    try: return open(f).read().strip()
    except OSError: return "az"

def ia_basculer():
    """Volet IA : action D-Bus de l'appli déjà lancée (instantané), sinon lancement."""
    try:
        Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync("fr.xiii.ia", "/fr/xiii/ia", "org.gtk.Actions", "Activate",
                                                               GLib.Variant("(sava{sv})", ("basculer", [], {})), None, Gio.DBusCallFlags.NO_AUTO_START, 400, None)
    except Exception:
        S.detacher("xiii-ia")


def precharger_ia():
    """Volet IA préparé caché 30 s après l'ouverture de session, si le PC a au moins 6 Go de mémoire."""
    try:
        if os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") >= 6 << 30: S.detacher(["xiii-ia", "--precharger"])
    except (ValueError, OSError): pass
    return False

# ======================================================================================================== MENU DÉMARRER
class MenuDemarrer:
    COLS = 6
    TAILLES = {"compact": (520, 560, 5), "normal": (640, 680, 6), "grand": (820, 800, 8)}
    def __init__(self, shell):
        self.shell = shell
        lg, ht, self.COLS = self.TAILLES.get(shell.cfg.get("menu_taille", "normal"), self.TAILLES["normal"])
        if shell.cfg.get("menu_colonnes"): self.COLS = int(shell.cfg["menu_colonnes"]); lg = max(lg, self.COLS * 96 + 48)
        w = boite(True, 12, "panneau"); w.set_size_request(lg, ht); self.widget = w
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
        if onze_menu := (shell.imit() == "onze"):       # Windows 11 : les filtres n'apparaissent qu'en cherchant
            filt.set_visible(False); self.recherche.connect("changed", lambda e: filt.set_visible(bool(e.get_text().strip())))
            self.recherche.set_placeholder_text("Rechercher des applications, des paramètres et des documents")
        self.pile = Gtk.Stack(vexpand=True, transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT if shell.cfg["animations"] else Gtk.StackTransitionType.NONE)
        w.append(self.pile)
        # --- accueil
        acc = boite(True, 10)
        onze = shell.imit() == "onze"
        h = boite(False, 6); h.append(label("Épinglé" if onze else "Épinglées", "gras", hexpand=True))
        h.append(bouton("Toutes les applications", "chevron-right", "fantome", taille=14, rappel=lambda: self.vue("toutes"))); acc.append(h)
        self.grille_ep = self.flow(self.COLS); acc.append(self.grille_ep)
        # espaces : les familles d'outils (Échanges, Photo, Vidéo et son, Plateau…), sous les épingles
        he = boite(False, 6); he.append(label("Espaces", "gras", hexpand=True)); acc.append(he)
        self.grille_esp = self.flow(4); acc.append(self.grille_esp)
        for f in sorted(os.listdir("/usr/share/applications")) if os.path.isdir("/usr/share/applications") else []:
            if f.startswith("xiii-espace-") and f.endswith(".desktop"):
                a = Gio.DesktopAppInfo.new(f)
                if a: self.grille_esp.append(self.tuile_app(a))
        self.bloc_rec = boite(True, 8)
        h2 = boite(False, 6); h2.append(label("Recommandé" if onze else "Recommandés", "gras", hexpand=True)); self.bloc_rec.append(h2)
        self.grille_rec = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=4, homogeneous=True)
        self.bloc_rec.append(self.grille_rec); acc.append(self.bloc_rec)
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
        if not self.shell.cfg["menu_recommandes"]:
            self.bloc_rec.set_visible(False); return
        self.bloc_rec.set_visible(True)
        def lire():
            L = []
            for f in apps.recents(int(self.shell.cfg.get("menu_recents_nb") or 6)):
                try: L.append((f, os.path.getmtime(f)))
                except OSError: L.append((f, None))
            return L
        S.en_fond(lire, self._remplir_recents)

    def _remplir_recents(self, rec):
        if isinstance(rec, Exception): rec = []
        if rec == getattr(self, "_rec_affiches", None): return
        self._rec_affiches = rec
        vider(self.grille_rec)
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

    def remplir_toutes(self):
        vider(self.grille_cat); vider(self.liste_az)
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
            for nom, ic, fn in (("Claude", "sparkles", lambda: claude.demander(brut)),
                                ("ChatGPT", "message-circle", lambda: S.detacher(["xdg-open", "https://chatgpt.com/?q=" + GLib.uri_escape_string(brut, None, False)])),
                                ("Gemini", "gem", lambda: S.detacher(["xdg-open", "https://gemini.google.com/app?q=" + GLib.uri_escape_string(brut, None, False)]))):
                self.res.append(bouton("%s : « %s »" % (nom, brut), ic, "ligne", "plat", taille=18, rappel=lambda f=fn: (self.shell.fermer(), f())))
            self._premier = lambda: (self.shell.fermer(), claude.demander(brut)); self.vue("res"); return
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
        self.res.append(bouton("Demander à Claude : « %s »" % brut0, "sparkles", "ligne", "plat", taille=18,
                               rappel=lambda: (self.shell.fermer(), claude.demander(brut0))))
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

def jauge_ronde(valeur, centre=None, taille=20):
    """Petite jauge circulaire (style « rond » des indicateurs)."""
    o = Gtk.Overlay(); da = Gtk.DrawingArea(); da.set_size_request(taille, taille)
    def dessin(a, cr, w, h):
        import math
        c = a.get_color(); acc = Gdk.RGBA(); acc.parse(ACC.get("c", "#f0b378"))
        r = min(w, h) / 2 - 1.5; cr.set_line_width(2.2)
        cr.set_source_rgba(c.red, c.green, c.blue, .22); cr.arc(w / 2, h / 2, r, 0, 2 * math.pi); cr.stroke()
        cr.set_source_rgba(acc.red, acc.green, acc.blue, 1); cr.arc(w / 2, h / 2, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * max(0, min(1, valeur))); cr.stroke()
    da.set_draw_func(dessin); o.set_child(da)
    if centre: o.add_overlay(centre)
    return o

def main():
    os.environ.pop("LD_PRELOAD", None)   # la bibliothèque est chargée ; ne pas la transmettre aux applis lancées
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    Shell().run(sys.argv[:1])
