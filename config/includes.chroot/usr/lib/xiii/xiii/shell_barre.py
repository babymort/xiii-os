# OS XIII — le bureau : la barre des tâches : applis, sites, dock, téléchargements.
# Application développée par Matthieu Lamotte.
from . import shell_commun as COM
from .shell_commun import *

class Barre:
    def positionner_barre(self):
        """Barre des tâches en bas, en haut, à gauche ou à droite ; style classique (bord à bord), flottante (détachée, arrondie)
        ou dock (centrée, juste la taille des icônes). Les panneaux (Démarrer, widgets, notifications) s'ouvrent du bon côté."""
        if not hasattr(self, "barre"): return
        COM.HB = TAILLES_BARRE.get(self.cfg.get("barre_taille"), TAILLES_BARRE["normale"])[0]
        if self.cfg.get("barre_icones_px"): COM.HB = max(COM.HB, int(self.cfg["barre_icones_px"]) + 18)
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
        self.cb.set_size_request(COM.HB + 6 if vert else -1, -1 if vert else COM.HB)
        # jamais -1 ici : à la réapparition, gtk4-layer-shell enverrait une taille de 4294967295 (erreur de protocole, bureau fermé)
        w.set_default_size(COM.HB + 6 if vert else 1, 1 if vert else COM.HB)
        if hasattr(self, "l_date"): self.l_date.set_visible(not vert)
        self._meteo_compacte = vert
        if getattr(self, "_meteo", None): self._rendu_meteo(self._meteo)
        self.visibilite_barre()
        # panneaux : Démarrer / presse-papiers / émojis près de la barre ; widgets à gauche, notifications à droite
        ecart = COM.HB + 10 + (8 if style != "classique" else 0)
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

    def taille_icone(self):
        t = int(self.cfg.get("barre_icones_px") or 0) or TAILLES_BARRE.get(self.cfg.get("barre_taille"), TAILLES_BARRE["normale"])[1]
        return t + 12 if self.imit() == "macos" else t        # icônes du Dock plus grandes

    # ============================================================== barre des tâches (bas)
    def construire_barre(self):
        cb = Gtk.CenterBox(); cb.add_css_class("barre"); cb.set_size_request(-1, COM.HB)
        self.boutons_panneaux = {}
        # gauche : météo
        self.b_meteo = Gtk.Button(); self.b_meteo.add_css_class("tb"); self.b_meteo.set_margin_start(6)
        self.b_meteo.connect("clicked", lambda *_: self.basculer("widgets"))
        self.b_meteo.set_tooltip_text("Widgets (Super + W)")
        clic_droit(self.b_meteo, lambda: self.parametres("widgets"))
        self.boutons_panneaux["widgets"] = [self.b_meteo]
        # centre : Démarrer, recherche, applications
        self.groupe = boite(False, 2)
        self.b_start = Gtk.Button(); self.b_start.add_css_class("tb"); self.b_start.set_tooltip_text("Démarrer (Super)")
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
        self.b_cherche = Gtk.Button(); self.b_cherche.add_css_class("tb"); self.b_cherche.set_tooltip_text("Rechercher (Super + S)")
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
        self.b_cloche = Gtk.Button(); self.b_cloche.add_css_class("tb"); self.b_cloche.set_tooltip_text("Notifications (Super + N)")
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
        self.h_minuteur = Gtk.Button(visible=False); self.h_minuteur.add_css_class("tb"); self.h_minuteur.connect("clicked", lambda *_: S.detacher("xiii-horloge")); droite.append(self.h_minuteur)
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
        co = Gtk.Entry(placeholder_text="Autre compte, ex. Pro (facultatif)"); v.append(co)
        v.append(label("Pour ouvrir le même site avec deux comptes, épinglez-le une fois par compte : chacun reste connecté de son côté.", "petit", "attenue", wrap=True, xalign=0))
        etat = label("", "petit", "attenue", xalign=0); v.append(etat)
        ok = bouton("Épingler", "pin", "pilule"); v.append(ok)
        def go(*_):
            if not u.get_text().strip(): return
            ok.set_sensitive(False); etat.set_text("Récupération de l'icône du site…")
            def fini(r):
                if getattr(r, "returncode", 1) == 0: w.close(); self.cfg = config.charger(); self.maj_taches()
                else: etat.set_text("Échec : vérifiez l'adresse"); ok.set_sensitive(True)
            S.en_fond(lambda: subprocess.run(["xiii-site", "--epingler", u.get_text().strip()] + ([n.get_text().strip()] if n.get_text().strip() else []) + (["--compte", co.get_text().strip()] if co.get_text().strip() else []), capture_output=True, timeout=30), fini)
        ok.connect("clicked", go); u.connect("activate", go); n.connect("activate", go); w.present()

    def epingler(self, cle, on, liste="epingles"):
        L = list(self.cfg[liste])
        if on and cle not in L: L.append(cle)
        if not on and cle in L: L.remove(cle)
        self.cfg = config.modifier(**{liste: L}); self.maj_taches()
        if liste == "menu_epingles": self.menu.remplir_epingles()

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

    def maj_badge(self):
        n = len(self.serveur.liste) if self.serveur else 0
        self.badge.set_text(str(n) if n < 100 else "99+"); self.badge.set_visible(n > 0 and self.cfg["barre_badge"])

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
