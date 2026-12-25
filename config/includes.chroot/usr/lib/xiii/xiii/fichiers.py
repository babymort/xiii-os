# OS XIII — Fichiers XIII : l'explorateur aux couleurs de la Suite XIII, onglets sur le côté gauche, trois façons de voir :
#   • Windows : liste détaillée (nom, date, type, taille), tri par colonne
#   • Mac : colonnes en cascade (comme le Finder), aperçu du fichier dans la dernière colonne
#   • Arbre : arbre généalogique des dossiers, qu'on déplie branche par branche
# Cloud (~/Cloud) et NAS (~/Réseau) montés par Lecteurs réseau, clés et disques, corbeille.
# Application développée par Matthieu Lamotte.
from .fichiers_commun import *
from .fichiers_actions import Actions
from .fichiers_vues import Vues


class Fichiers(Vues, Actions, Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.fichiers", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.histo = []; self.futur = []; self.presse = None; self.couper = False

    def do_command_line(self, cl):
        a = [x for x in cl.get_arguments()[1:] if not x.startswith("--")]
        depart = os.path.expanduser("~")
        pj = config.charger().get("projet_actif")
        if pj and config.charger().get("fichiers_depart_projet", True) and os.path.isdir(os.path.expanduser("~/XIII/" + pj)):
            depart = os.path.expanduser("~/XIII/" + pj)       # le projet choisi en haut à gauche est le point de départ
        A0 = cl.get_arguments()
        a = [x for i, x in enumerate(A0[1:], 1) if not x.startswith("--") and A0[i - 1] not in ("--chercher", "--type", "--jours")]
        d = Gio.File.new_for_commandline_arg_and_cwd(a[0], cl.get_cwd() or "/").get_path() if a else depart
        if d and os.path.isfile(d): d = os.path.dirname(d)
        self.activer(); self.aller(d or os.path.expanduser("~"))
        if "--test-colonnes" in cl.get_arguments(): GLib.timeout_add(1500, self.test_colonnes)
        if "--infos" in cl.get_arguments() and a: GLib.timeout_add(800, lambda: (self.infos_fichier(os.path.abspath(a[0])), False)[1])
        if "--corbeille" in cl.get_arguments(): GLib.timeout_add(500, lambda: (self.vue_corbeille(), False)[1])
        A = cl.get_arguments()
        if "--chercher" in A:       # commandes vocales : « cherche les vidéos de cette semaine »
            g = lambda k: A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else None
            GLib.timeout_add(500, lambda: (self.recherche_filtree(g("--chercher") or "", g("--type"), int(g("--jours") or 0)), False)[1])
        return 0

    def test_colonnes(self):
        """Test automatique (vérification ZZ) de la vue Mac : un clic remplace les colonnes à droite au lieu d'en ajouter."""
        base = os.path.expanduser("~/xiii-test-colonnes")
        for p in ("a/b/c", "z/y"): os.makedirs(os.path.join(base, p), exist_ok=True)
        open(os.path.join(base, "f.txt"), "w").write("test\n")
        self.changer_vue("mac"); self.aller(base)
        def cols(): 
            n, c = [], self.mac_boite.get_first_child()
            while c:
                if not c.has_css_class("poignee-colonne"): n.append(c)
                c = c.get_next_sibling()
            return n
        def liste(col): return col.get_child().get_child() if isinstance(col.get_child(), Gtk.Viewport) else col.get_child()
        def choisir(col, nom):
            lb = liste(col); r = lb.get_first_child()
            while r:
                if getattr(r, "_chemin", "").endswith("/" + nom): lb.select_row(r); return True
                r = r.get_next_sibling()
            return False
        res = []
        def etape(txt, attendu):
            n = len(cols()); res.append("%s %s : %d colonne(s), attendu %d" % ("OK      " if n == attendu else "ÉCHEC   ", txt, n, attendu)); return n
        n0 = etape("ouverture", len(cols()))
        c0 = cols()[-1]
        choisir(c0, "a"); etape("clic sur a", n0 + 1)
        choisir(cols()[-1], "b"); etape("clic sur a/b", n0 + 2)
        choisir(c0, "z"); etape("retour, clic sur z (remplace a et b)", n0 + 1)
        choisir(c0, "z"); choisir(c0, "f.txt"); etape("clic sur un fichier (aperçu)", n0 + 1)
        self.changer_vue("arbre"); res.append("OK       vue Arbre ouverte"); self.changer_vue("windows"); res.append("OK       vue Windows ouverte")
        print("\n".join("COLONNES " + r for r in res), flush=True)
        self.quit(); return False

    # =================================================================== fenêtre
    def activer(self):
        if getattr(self, "win", None): self.win.present(); return
        self.cfg = preparer("""
            progressbar.indic-barre > trough { min-height: 5px; border-radius: 6px; background-color: alpha(currentColor, .15); border: none; }
            progressbar.indic-barre > trough > progress { min-height: 5px; border-radius: 6px; background-color: @accent_bg_color; background-image: none; border: none; box-shadow: none; }
            progressbar.indic-barre.plein > trough > progress { background-color: #e98080; }
            .barre-chemin button { padding: 2px 8px; border-radius: 12px; } .barre-chemin button:last-child label { font-weight: 700; }
            .vue-choix button { padding: 4px 10px; border-radius: 999px; } .vue-choix button.actif { background: alpha(@accent_bg_color, .22); }
            columnview { background: transparent; } columnview row:selected { background: alpha(@accent_bg_color, .22); }
            .colonne-mac { border-right: 1px solid alpha(currentColor, .1); min-width: 230px; }
            .colonne-mac row:selected { background: alpha(@accent_bg_color, .25); }
            .noeud { background: alpha(currentColor, .05); border: 1px solid alpha(currentColor, .14); border-radius: 12px; padding: 8px 12px; min-width: 120px; }
            .noeud:hover { border-color: @accent_bg_color; } .noeud.ouvert { background: alpha(@accent_bg_color, .16); border-color: @accent_bg_color; }
            .noeud.racine { background: alpha(@accent_bg_color, .28); }
            .lien-v { min-width: 2px; min-height: 18px; background: alpha(@accent_bg_color, .55); }
            .enfants { border-top: 2px solid alpha(@accent_bg_color, .55); padding-top: 0; }
            .feuille { font-size: 13px; opacity: .8; padding: 2px 6px; }
            .onglet-fichiers { padding: 3px 8px; border-radius: 12px 10px 0 0; background: alpha(currentColor, .04); }
            .onglet-fichiers.actif { background: alpha(@accent_bg_color, .22); }
            .carte-galerie { padding: 6px; border-radius: 12px; }
            gridview > child:selected { background: alpha(@accent_bg_color, .22); border-radius: 12px; }
            .etiquette { min-width: 10px; min-height: 10px; border-radius: 999px; }
            .poignee-colonne { background: alpha(currentColor, .04); } .poignee-colonne:hover { background: alpha(@accent_bg_color, .5); }
            .volet-apercu { border-left: 1px solid alpha(currentColor, .1); padding: 16px; }
            .texte-apercu { font-family: "IBM Plex Mono", monospace; font-size: 13px; background: alpha(currentColor, .05); border-radius: 12px; padding: 8px; }
            .etat-cloud { border-radius: 12px; padding: 6px 10px; background: alpha(currentColor, .05); }
            .ok-cloud { color: #6fdc8c; }""")
        self.win = Gtk.ApplicationWindow(application=self, title="Fichiers"); self.win.set_default_size(1200, 760)
        racine = boite(False, 0)
        # ---- volet gauche (onglets, comme la Suite XIII)
        self.volet = boite(True, 2, "volet", "nav"); self.volet.set_size_request(220, -1)
        sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(self.volet); sc.set_hexpand(False)
        racine.append(sc); racine.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        # ---- droite
        d = boite(True, 0, hexpand=True)
        self.barre_onglets = boite(False, 4, "barre-onglets", margin_start=12, margin_end=12, margin_top=8); self.barre_onglets.set_visible(False); d.append(self.barre_onglets)
        self.onglets = [{"dossier": None, "histo": [], "futur": []}]; self.i_onglet = 0
        h = boite(False, 6, margin_start=12, margin_end=12, margin_top=8, margin_bottom=8)
        self.b_prec = bouton(None, "arrow-left", "plat", tip="Précédent (Alt+←)", rappel=self.precedent); h.append(self.b_prec)
        self.b_suiv = bouton(None, "arrow-right", "plat", tip="Suivant (Alt+→)", rappel=self.suivant); h.append(self.b_suiv)
        h.append(bouton(None, "arrow-up", "plat", tip="Dossier parent (Alt+↑)", rappel=self.parent))
        self.chemin = boite(False, 0, "barre-chemin", hexpand=True)
        self.saisie = Gtk.Entry(hexpand=True); self.saisie.set_visible(False)
        self.saisie.connect("activate", lambda e: (self.aller(os.path.expanduser(e.get_text())), self.fin_saisie()))
        h.append(self.chemin); h.append(self.saisie)
        self.recherche = Gtk.SearchEntry(placeholder_text="Rechercher dans ce dossier"); self.recherche.set_size_request(190, -1)
        self.recherche.connect("activate", lambda *_: self.chercher()); self.recherche.connect("stop-search", lambda *_: self.recharger()); h.append(self.recherche)
        self.b_contenu = Gtk.ToggleButton(); self.b_contenu.set_child(ico("file-search", 16)); self.b_contenu.add_css_class("plat")
        self.b_contenu.set_tooltip_text("Chercher aussi DANS les fichiers (textes, PDF, documents)"); h.append(self.b_contenu)
        vc = boite(False, 2, "vue-choix"); self.b_vues = {}
        for k, n, ic in VUES:
            b = Gtk.Button(); b.set_child(ico(ic, 15, "c")); b.set_tooltip_text("Vue " + n)
            b.connect("clicked", lambda _b, k=k: self.changer_vue(k)); vc.append(b); self.b_vues[k] = b
        h.append(vc)
        h.append(bouton(None, "folder-plus", "plat", tip="Nouveau dossier (Ctrl+Maj+N)", rappel=self.nouveau_dossier))
        h.append(bouton(None, "plus", "plat", tip="Nouvel onglet (Ctrl+T)", rappel=lambda: self.nouvel_onglet(self.dossier)))
        h.append(bouton(None, "columns-2", "plat", tip="Double volet (F3)", rappel=self.basculer_double))
        self.b_apercu = Gtk.ToggleButton(active=bool(config.charger().get("fichiers_apercu", False))); self.b_apercu.add_css_class("plat")
        self.b_apercu.set_child(ico("panel-right", 16)); self.b_apercu.set_tooltip_text("Volet d'aperçu (Alt + P)")
        self.b_apercu.connect("toggled", lambda b: self.basculer_apercu(b.get_active())); h.append(self.b_apercu)
        h.append(bouton(None, "ellipsis-vertical", "plat", tip="Plus", rappel=None)); h.get_last_child().connect("clicked", lambda b: popover_menu(b, self.menu_plus()))
        d.append(h); d.append(Gtk.Separator())
        self.pile = Gtk.Stack(vexpand=True, hexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE)
        # volet d'aperçu à droite (comme l'Explorateur de Windows 11, Alt + P) : aperçu, infos, état du cloud
        hb = boite(False, 0, vexpand=True); hb.append(self.pile)
        self.rev_apercu = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_LEFT, reveal_child=bool(config.charger().get("fichiers_apercu", False)))
        self.volet_apercu = boite(True, 10, "volet-apercu"); self.volet_apercu.set_size_request(320, -1)
        # largeur fixe : un aperçu au nom très long ne doit pas élargir le volet (il mangeait la liste)
        sa = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC, propagate_natural_width=False); sa.set_size_request(330, -1); sa.set_hexpand(False)
        sa.set_child(self.volet_apercu); self.rev_apercu.set_child(sa); self.rev_apercu.set_hexpand(False)
        self.rev_apercu.set_visible(self.rev_apercu.get_reveal_child())
        # une fois refermé, le volet est retiré : il ne garde plus de place à droite
        self.rev_apercu.connect("notify::child-revealed", lambda r, _p: r.set_visible(False) if not r.get_child_revealed() and not r.get_reveal_child() else None)
        hb.append(self.rev_apercu); d.append(hb)
        self.zone_copies = boite(True, 4, margin_start=12, margin_end=12); self.zone_copies.set_visible(False); d.append(self.zone_copies)
        self.file = copie.File(lambda t=None: GLib.idle_add(self.maj_copies, t)); self._src_copies = 0
        self.etat = label("", "petit", "attenue", margin_start=12, margin_bottom=8, margin_top=4); d.append(self.etat)
        racine.append(d)
        self.double = None; self.racine_droite = racine
        self.win.set_child(racine)
        self.construire_windows(); self.construire_galerie(); self.construire_mac(); self.construire_arbre()
        self.cachés = False; self.vue = config.charger().get("fichiers_vue", "windows")
        self.raccourcis(); self.remplir_volet()
        S.en_fond(CB.nettoyer, None, self.cfg.get("corbeille_jours", 30))
        Gio.VolumeMonitor.get().connect("mount-added", lambda *_: self.remplir_volet()); Gio.VolumeMonitor.get().connect("mount-removed", lambda *_: self.remplir_volet())
        self.win.present()

    # =================================================================== volet
    def remplir_volet(self):
        vider(self.volet)
        self.volet.append(label("Fichiers", "titre-astoria", margin_start=8, margin_bottom=8))
        def onglet(ic, nom, chemin, sec=None):
            if not chemin or not os.path.exists(chemin): return
            b = Gtk.Button(); b.add_css_class("onglet"); bx = boite(False, 10); bx.append(ico(ic, 16, "c")); bx.append(label(nom, ellipsize=True, hexpand=True)); b.set_child(bx)
            b.set_tooltip_text(chemin); b._chemin = chemin; b.connect("clicked", lambda *_: self.aller(chemin))
            dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
            dt.connect("drop", lambda t, v, x, y, c=chemin: (self.coller_vers([f.get_path() for f in v.get_files()], c, deplacer=False), True)[1]); b.add_controller(dt)
            self.volet.append(b)
        sp = lambda k: GLib.get_user_special_dir(k)
        maison = os.path.expanduser("~")
        onglet("house", "Dossier personnel", maison)
        pj = self.cfg.get("projet_actif")
        if pj: onglet("folder-kanban", "Projet " + pj, os.path.join(maison, "XIII", pj))
        for k, ic, n in ((GLib.UserDirectory.DIRECTORY_DESKTOP, "monitor", "Bureau"), (GLib.UserDirectory.DIRECTORY_DOCUMENTS, "file-text", "Documents"),
                         (GLib.UserDirectory.DIRECTORY_DOWNLOAD, "download", "Téléchargements"), (GLib.UserDirectory.DIRECTORY_PICTURES, "image", "Images"),
                         (GLib.UserDirectory.DIRECTORY_VIDEOS, "film", "Vidéos"), (GLib.UserDirectory.DIRECTORY_MUSIC, "music", "Musique")):
            onglet(ic, n, sp(k))
        onglet("gamepad-2", "Jeux", os.path.join(maison, "Jeux"))
        self.volet.append(label("Dossiers intelligents", "section", margin_start=8, margin_top=12))
        for ic, n, k in self.INTELLIGENTS:
            b = Gtk.Button(); b.add_css_class("onglet"); bx = boite(False, 10); bx.append(ico(ic, 16, "c")); bx.append(label(n, ellipsize=True, hexpand=True)); b.set_child(bx)
            b.connect("clicked", lambda _b, k=k: self.intelligent(k)); self.volet.append(b)
        et = boite(False, 6, margin_start=12, margin_top=8)
        for k, n, hx in ET.COULEURS:
            b = Gtk.Button(); b.add_css_class("plat"); b.set_child(pastille_couleur(k, 14)); b.set_tooltip_text("Fichiers étiquetés « %s »" % n)
            b.connect("clicked", lambda _b, k=k: self.par_etiquette(k)); et.append(b)
        self.volet.append(et)
        nuage = [os.path.join(maison, "Cloud", x) for x in sorted(os.listdir(os.path.join(maison, "Cloud")))] if os.path.isdir(os.path.join(maison, "Cloud")) else []
        reseau = [os.path.join(maison, "Réseau", x) for x in sorted(os.listdir(os.path.join(maison, "Réseau")))] if os.path.isdir(os.path.join(maison, "Réseau")) else []
        self.volet.append(label("Cloud et réseau", "section", margin_start=8, margin_top=12))
        for p in nuage: onglet("cloud", os.path.basename(p), p)
        for p in reseau: onglet("hard-drive", os.path.basename(p), p)
        b = bouton("Connecter un NAS / cloud…", "plus", "plat", "petit", taille=14, rappel=lambda: S.detacher("xiii-lecteurs")); self.volet.append(b)
        mounts = [m for m in Gio.VolumeMonitor.get().get_mounts() if m.get_root() and m.get_root().get_path() and m.get_root().get_path().startswith(("/media", "/run/media", "/mnt"))]
        if mounts:
            self.volet.append(label("Appareils", "section", margin_start=8, margin_top=12))
            for m in mounts:
                p = m.get_root().get_path(); onglet("hard-drive" if not m.can_eject() else "usb", m.get_name(), p)
        self.volet.append(label("", margin_top=8))
        onglet("hard-drive", "Ordinateur", "/")
        b = Gtk.Button(); b.add_css_class("onglet"); bx = boite(False, 10); bx.append(ico("trash-2", 16, "c")); bx.append(label("Corbeille", hexpand=True)); b.set_child(bx)
        b.connect("clicked", lambda *_: self.vue_corbeille()); self.volet.append(b)
        # espace restant sur chaque disque, en bas du volet
        disques = [("Ordinateur", "/")] + [(m.get_name(), m.get_root().get_path()) for m in mounts]
        if os.path.ismount(os.path.expanduser("~")): disques.insert(1, ("Dossier personnel", os.path.expanduser("~")))
        bas = boite(True, 6, vexpand=True, valign=Gtk.Align.END, margin_top=16, margin_start=8, margin_end=8)
        bas.append(label("Espace disque", "section"))
        for nom, chemin in disques:
            try: u = shutil.disk_usage(chemin)
            except OSError: continue
            r = boite(True, 2)
            h = boite(False, 6); h.append(label(nom, "petit", "gras", hexpand=True, ellipsize=True)); h.append(label("%s libres" % S.humain(u.free), "petit", "attenue")); r.append(h)
            pb = Gtk.ProgressBar(fraction=u.used / u.total if u.total else 0); pb.add_css_class("indic-barre")
            if u.total and u.free / u.total < .1: pb.add_css_class("plein")
            pb.set_tooltip_text("%s utilisés sur %s" % (S.humain(u.used), S.humain(u.total))); r.append(pb); bas.append(r)
        self.volet.append(bas)
        self.marquer_volet()

    def marquer_volet(self):
        c = self.volet.get_first_child()
        while c:
            if hasattr(c, "_chemin"): (c.add_css_class if getattr(self, "dossier", None) == c._chemin else c.remove_css_class)("actif")
            c = c.get_next_sibling()

    # =================================================================== navigation
    def aller(self, d, histo=True):
        d = os.path.abspath(os.path.expanduser(d))
        if not os.path.isdir(d): return
        if histo and getattr(self, "dossier", None) and self.dossier != d: self.histo.append(self.dossier); self.futur.clear()
        self.dossier = d; self.win.set_title(os.path.basename(d) or "/")
        if hasattr(self, "onglets"): self.onglets[self.i_onglet]["dossier"] = d; self.maj_onglets()
        if getattr(self, "vue_avant", None): self.vue = self.vue_avant; self.vue_avant = None
        self.b_prec.set_sensitive(bool(self.histo)); self.b_suiv.set_sensitive(bool(self.futur))
        self.barre_chemin(); self.marquer_volet(); self.recharger()

    # =================================================================== onglets
    def maj_onglets(self):
        vider(self.barre_onglets); self.barre_onglets.set_visible(True)        # comme l'Explorateur de Windows 11 : toujours là
        for i, o in enumerate(self.onglets):
            b = Gtk.Button(); b.add_css_class("onglet-fichiers")
            if i == self.i_onglet: b.add_css_class("actif")
            bx = boite(False, 6); bx.append(ico("folder", 14, "c")); bx.append(label(os.path.basename(o["dossier"] or "") or "/", "petit", ellipsize=True, largeur=18))
            x = bouton(None, "x", "plat", taille=12, role="d", tip="Fermer l'onglet (Ctrl+W)", rappel=lambda i=i: self.fermer_onglet(i)); bx.append(x)
            b.set_child(bx); b.connect("clicked", lambda _b, i=i: self.changer_onglet(i)); self.barre_onglets.append(b)
        self.barre_onglets.append(bouton(None, "plus", "plat", taille=14, tip="Nouvel onglet (Ctrl+T)", rappel=lambda: self.nouvel_onglet(self.dossier)))

    def nouvel_onglet(self, d):
        self.onglets[self.i_onglet].update(histo=list(self.histo), futur=list(self.futur))
        self.onglets.append({"dossier": d, "histo": [], "futur": []}); self.changer_onglet(len(self.onglets) - 1)

    def changer_onglet(self, i):
        if not 0 <= i < len(self.onglets): return
        self.onglets[self.i_onglet].update(histo=list(self.histo), futur=list(self.futur))
        self.i_onglet = i; o = self.onglets[i]; self.histo, self.futur = list(o["histo"]), list(o["futur"])
        self.aller(o["dossier"] or os.path.expanduser("~"), histo=False)

    def fermer_onglet(self, i):
        if len(self.onglets) <= 1: return
        self.onglets.pop(i)
        if self.i_onglet >= len(self.onglets) or i < self.i_onglet: self.i_onglet = max(0, self.i_onglet - 1)
        o = self.onglets[self.i_onglet]; self.histo, self.futur = list(o["histo"]), list(o["futur"]); self.aller(o["dossier"], histo=False)

    # =================================================================== double volet (copier / déplacer d'un dossier à l'autre)
    def basculer_double(self):
        if self.double:
            self.racine_droite.remove(self.double["sep"]); self.racine_droite.remove(self.double["w"]); self.double = None; return
        st = {"dossier": self.dossier}
        lst = Gtk.DirectoryList.new(ATTR, Gio.File.new_for_path(self.dossier)); lst.set_monitored(True)
        filt = Gtk.FilterListModel.new(lst, Gtk.CustomFilter.new(lambda i: self.cachés or not i.get_is_hidden()))
        tri = Gtk.SortListModel.new(filt, Gtk.CustomSorter.new(lambda a, b, _d=None: ((a.get_file_type() != Gio.FileType.DIRECTORY) - (b.get_file_type() != Gio.FileType.DIRECTORY)) or
                                                                 (a.get_display_name().lower() > b.get_display_name().lower()) - (a.get_display_name().lower() < b.get_display_name().lower())))
        sel = Gtk.MultiSelection.new(tri)
        fac = Gtk.SignalListItemFactory()
        fac.connect("setup", lambda _f, it: it.set_child(boite(False, 8, margin_start=8, margin_top=4, margin_bottom=4)))
        def bind(_f, it):
            bx = it.get_child(); vider(bx); i = it.get_item()
            bx.append(icone_info(i)); bx.append(label(i.get_display_name(), ellipsize=True, hexpand=True)); bx.append(label(taille_txt(i), "petit", "attenue"))
        fac.connect("bind", bind)
        lv = Gtk.ListView(model=sel, factory=fac)
        titre = label("", "gras", ellipsize=True, hexpand=True)
        def aller(d):
            st["dossier"] = d; lst.set_file(Gio.File.new_for_path(d)); titre.set_text(d.replace(os.path.expanduser("~"), "~"))
        lv.connect("activate", lambda _lv, pos: (lambda p: aller(p) if os.path.isdir(p) else self.ouvrir(p))(fichier_de(tri.get_item(pos)).get_path()))
        def choix():
            r = sel.get_selection(); return [fichier_de(tri.get_item(r.get_nth(k))).get_path() for k in range(r.get_size())]
        ds = Gtk.DragSource(actions=Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        ds.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(Gdk.FileList.new_from_list([Gio.File.new_for_path(p) for p in choix()])) if choix() else None); lv.add_controller(ds)
        dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        dt.connect("drop", lambda t, v, x, y: (self.coller_vers([f.get_path() for f in v.get_files()], st["dossier"]), True)[1]); lv.add_controller(dt)
        w = boite(True, 6, margin_start=8, margin_end=8, margin_top=8, hexpand=True); w.set_size_request(380, -1)
        h = boite(False, 6)
        h.append(bouton(None, "arrow-up", "plat", tip="Dossier parent", rappel=lambda: aller(os.path.dirname(st["dossier"]) or "/"))); h.append(titre)
        h.append(bouton(None, "x", "plat", tip="Fermer le double volet (F3)", rappel=self.basculer_double)); w.append(h)
        a = boite(False, 6)
        a.append(bouton("Copier ici", "copy", "fantome", taille=13, tip="Copier la sélection de gauche dans ce dossier", rappel=lambda: self.coller_vers(self.selection(), st["dossier"])))
        a.append(bouton("Déplacer ici", "move", "fantome", taille=13, rappel=lambda: self.coller_vers(self.selection(), st["dossier"], deplacer=True)))
        a.append(bouton("Copier à gauche", "arrow-left", "fantome", taille=13, rappel=lambda: self.coller_vers(choix(), self.dossier)))
        w.append(a)
        sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(lv); w.append(sc)
        sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.racine_droite.append(sep); self.racine_droite.append(w); self.double = {"w": w, "sep": sep, "aller": aller}
        aller(self.dossier)

    def precedent(self):
        if self.histo: self.futur.append(self.dossier); self.aller(self.histo.pop(), histo=False)
    def suivant(self):
        if self.futur: self.histo.append(self.dossier); self.aller(self.futur.pop(), histo=False)
    def parent(self):
        if self.dossier != "/": self.aller(os.path.dirname(self.dossier))

    def barre_chemin(self):
        vider(self.chemin); maison = os.path.expanduser("~"); p = self.dossier
        parts = []
        if p.startswith(maison): parts.append(("Dossier personnel", maison)); reste = p[len(maison):]
        else: parts.append(("Ordinateur", "/")); reste = p
        acc = parts[0][1]
        for x in [y for y in reste.split("/") if y]:
            acc = os.path.join(acc, x); parts.append((x, acc))
        caches = []
        if len(parts) > 4: caches = parts[1:-3]; parts = parts[:1] + [("…", None)] + parts[-3:]     # chemin long : les dossiers du milieu dans « … »
        for k, (n, c) in enumerate(parts):
            if k: self.chemin.append(label("›", "attenue"))
            b = Gtk.Button(); b.add_css_class("plat"); b.set_child(label(n, ellipsize=True, largeur=22 if k == len(parts) - 1 else 14))
            if c is None: b.connect("clicked", lambda bb: popover_menu(bb, [("folder", nn, (lambda cc=cc: self.aller(cc))) for nn, cc in caches]))
            else: b.connect("clicked", lambda _b, c=c: self.aller(c))
            b.set_tooltip_text(c or " / ".join(nn for nn, _ in caches)); self.chemin.append(b)
        g = Gtk.GestureClick(button=1); g.connect("pressed", lambda g_, n, x, y: self.saisir_chemin() if n == 2 else None); self.chemin.add_controller(g)

    def saisir_chemin(self):
        self.chemin.set_visible(False); self.saisie.set_visible(True); self.saisie.set_text(self.dossier); self.saisie.grab_focus()
    def fin_saisie(self):
        self.saisie.set_visible(False); self.chemin.set_visible(True)

    def changer_vue(self, k):
        self.vue = k; config.modifier(_histo=False, fichiers_vue=k); self.recharger()

    def recharger(self):
        for k, b in self.b_vues.items(): (b.add_css_class if k == self.vue else b.remove_css_class)("actif")
        self.pile.set_visible_child_name(self.vue)
        if self.vue in ("windows", "galerie"):
            self.tri, self.mod_windows = self.tri_base, self.sel_base; self.cv.set_model(self.sel_base)
            self.liste_dir.set_file(Gio.File.new_for_path(self.dossier))
        elif self.vue == "mac": self.remplir_mac()
        else: self.remplir_arbre()
        try:
            n = len([x for x in os.listdir(self.dossier) if self.cachés or not x.startswith(".")])
            self.etat.set_text("%d élément(s) · %s libres" % (n, S.humain(shutil.disk_usage(self.dossier).free)))
        except OSError as e:
            self.etat.set_text(str(e))


    def raccourcis(self):
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        def touche(c, kv, code, st):
            ctrl = st & Gdk.ModifierType.CONTROL_MASK; alt = st & Gdk.ModifierType.ALT_MASK
            focus_saisie = isinstance(self.win.get_focus(), Gtk.Text)
            if focus_saisie and not ctrl: return False
            sel = self.selection()
            if ctrl and kv in (Gdk.KEY_c, Gdk.KEY_C) and sel: self.memoriser(sel, False); return True
            if ctrl and kv in (Gdk.KEY_x, Gdk.KEY_X) and sel: self.memoriser(sel, True); return True
            if ctrl and kv in (Gdk.KEY_v, Gdk.KEY_V): self.coller(self.dossier); return True
            if ctrl and kv in (Gdk.KEY_h, Gdk.KEY_H): self.basculer_caches(); return True
            if ctrl and kv in (Gdk.KEY_l, Gdk.KEY_L): self.saisir_chemin(); return True
            if ctrl and kv in (Gdk.KEY_f, Gdk.KEY_F): self.recherche.grab_focus(); return True
            if ctrl and kv == Gdk.KEY_N: self.nouveau_dossier(); return True
            if ctrl and kv in (Gdk.KEY_t, Gdk.KEY_T): self.nouvel_onglet(sel[0] if sel and os.path.isdir(sel[0]) else self.dossier); return True
            if ctrl and kv in (Gdk.KEY_w, Gdk.KEY_W): self.fermer_onglet(self.i_onglet) if len(self.onglets) > 1 else self.win.close(); return True
            if ctrl and kv in (Gdk.KEY_Tab, Gdk.KEY_Page_Down): self.changer_onglet((self.i_onglet + 1) % len(self.onglets)); return True
            if ctrl and kv in (Gdk.KEY_ISO_Left_Tab, Gdk.KEY_Page_Up): self.changer_onglet((self.i_onglet - 1) % len(self.onglets)); return True
            if kv == Gdk.KEY_F3: self.basculer_double(); return True
            if kv == Gdk.KEY_Delete and sel: self.corbeille(sel); return True
            if kv == Gdk.KEY_F2 and sel: (self.renommer_lot(sel) if len(sel) > 1 else self.renommer(sel[0])); return True
            if kv == Gdk.KEY_F5: self.recharger(); return True
            if kv == Gdk.KEY_space and sel and not focus_saisie: S.detacher(["xiii-apercu", sel[0]]); return True
            if alt and kv == Gdk.KEY_Left or kv == Gdk.KEY_BackSpace and not focus_saisie: self.precedent(); return True
            if alt and kv == Gdk.KEY_Right: self.suivant(); return True
            if alt and kv == Gdk.KEY_Up: self.parent(); return True
            if alt and kv in (Gdk.KEY_p, Gdk.KEY_P): self.b_apercu.set_active(not self.b_apercu.get_active()); return True
            if kv == Gdk.KEY_Escape and self.saisie.get_visible(): self.fin_saisie(); return True
            return False
        k.connect("key-pressed", touche); self.win.add_controller(k)

def main():
    sys.exit(Fichiers().run(sys.argv))
