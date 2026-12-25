# OS XIII — Fichiers : les façons de voir un dossier (Windows, Galerie, Mac, Arbre) et la fiche d'aperçu.
# Application développée par Matthieu Lamotte.
from .fichiers_commun import *


class Vues:

    # =================================================================== vue Windows (détails)
    def construire_windows(self):
        self.liste_dir = Gtk.DirectoryList.new(ATTR, None); self.liste_dir.set_monitored(True)
        self.filtre = Gtk.CustomFilter.new(lambda info: self.cachés or not info.get_is_hidden())
        filtree = Gtk.FilterListModel.new(self.liste_dir, self.filtre)
        self.cv = Gtk.ColumnView(show_column_separators=False, reorderable=False); self.cv.add_css_class("data-table")
        def col(titre, rempl, cmp, expand=False, larg=None):
            f = Gtk.SignalListItemFactory()
            f.connect("setup", lambda _f, it: it.set_child(boite(False, 8)))
            def bind(_f, it):
                bx = it.get_child(); vider(bx); info = it.get_item(); rempl(bx, info); bx._pos = it.get_position()
            f.connect("bind", bind)
            c = Gtk.ColumnViewColumn(title=titre, factory=f, expand=expand, resizable=True)
            if larg: c.set_fixed_width(larg)
            c.set_sorter(Gtk.CustomSorter.new(lambda a, b, _d=None: cmp(a, b)))
            self.cv.append_column(c); return c
        def nom_et_etiquette(bx, i):
            bx.append(icone_info(i)); bx.append(label(i.get_display_name(), ellipsize=True, hexpand=True))
            e = ET.lire(fichier_de(i).get_path() or "")
            if e: bx.append(pastille_couleur(e))
        nom = col("Nom", nom_et_etiquette,
                  lambda a, b: (a.get_display_name().lower() > b.get_display_name().lower()) - (a.get_display_name().lower() < b.get_display_name().lower()), True)
        def etat(bx, i):
            e = LEC.etat_cloud(fichier_de(i).get_path())
            if e:
                ic, role = {"cloud": ("cloud", "d"), "horsligne": ("circle-check", "#6fdc8c"), "sync": ("refresh-cw", "c")}[e[0]]
                bx.append(ico(ic, 15, role)); bx.set_tooltip_text(e[1])
            else: bx.set_tooltip_text(None)
        col("État", etat, lambda a, b: 0, larg=56)
        col("Modifié", lambda bx, i: bx.append(label(date_txt(i), "attenue", "petit")),
            lambda a, b: ((a.get_modification_date_time() or GLib.DateTime.new_now_utc()).to_unix() > (b.get_modification_date_time() or GLib.DateTime.new_now_utc()).to_unix()) - ((a.get_modification_date_time() or GLib.DateTime.new_now_utc()).to_unix() < (b.get_modification_date_time() or GLib.DateTime.new_now_utc()).to_unix()), larg=160)
        col("Type", lambda bx, i: bx.append(label(type_txt(i), "attenue", "petit", ellipsize=True)), lambda a, b: (type_txt(a) > type_txt(b)) - (type_txt(a) < type_txt(b)), larg=180)
        col("Taille", lambda bx, i: bx.append(label(taille_txt(i), "attenue", "petit", "chiffre", xalign=1, hexpand=True)), lambda a, b: (a.get_size() > b.get_size()) - (a.get_size() < b.get_size()), larg=100)
        dossiers_dabord = Gtk.CustomSorter.new(lambda a, b, _d=None: (a.get_file_type() != Gio.FileType.DIRECTORY) - (b.get_file_type() != Gio.FileType.DIRECTORY))
        ms = Gtk.MultiSorter(); ms.append(dossiers_dabord); ms.append(self.cv.get_sorter())
        self.tri = Gtk.SortListModel.new(filtree, ms)
        self.mod_windows = Gtk.MultiSelection.new(self.tri); self.cv.set_model(self.mod_windows)
        self.tri_base, self.sel_base = self.tri, self.mod_windows
        self.mod_windows.connect("selection-changed", lambda *_: self.apercu_bientot())
        self.cv.sort_by_column(nom, Gtk.SortType.ASCENDING)
        self.cv.connect("activate", lambda cv, pos: self.ouvrir(fichier_de(self.tri.get_item(pos)).get_path()))
        g = Gtk.GestureClick(button=3); g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); g.connect("pressed", self.clic_droit_windows); self.cv.add_controller(g)
        ds = Gtk.DragSource(actions=Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        ds.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(Gdk.FileList.new_from_list([Gio.File.new_for_path(p) for p in self.selection()])) if self.selection() else None)
        self.cv.add_controller(ds)
        dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        dt.connect("drop", lambda t, v, x, y: (self.coller_vers([f.get_path() for f in v.get_files()], self.dossier, deplacer=False), True)[1]); self.cv.add_controller(dt)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.cv); self.pile.add_named(sc, "windows")

    def selection(self):
        if self.vue in ("windows", "galerie"):
            sel = self.mod_windows.get_selection(); L = []
            for k in range(sel.get_size()):
                it = self.tri.get_item(sel.get_nth(k))
                if it: L.append(fichier_de(it).get_path())
            return L
        return [self.choix] if getattr(self, "choix", None) else []

    def clic_droit_windows(self, g, n, x, y):
        t0 = time.time()
        try:
            w = self.cv.pick(x, y, Gtk.PickFlags.DEFAULT)          # clic droit sur une ligne non sélectionnée : elle le devient (comme Windows)
            while w is not None and not hasattr(w, "_pos"): w = w.get_parent()
            if w is not None and not self.mod_windows.is_selected(w._pos): self.mod_windows.select_item(w._pos, True)
            elif w is None: self.mod_windows.unselect_all()
            sel = self.selection()
            pop = popover_menu(self.cv, self.menu_fichiers(sel) if sel else self.menu_dossier())
        except Exception:
            import traceback; journal("clic droit : " + traceback.format_exc()); return
        if time.time() - t0 > 0.3: journal("clic droit lent : %.1f s dans %s" % (time.time() - t0, self.dossier))
        if pop:
            r = Gdk.Rectangle(); r.x, r.y, r.width, r.height = int(x), int(y), 1, 1; pop.set_pointing_to(r)

    # =================================================================== vue Galerie (miniatures : rushes, photos RAW…)
    def construire_galerie(self):
        self._lies = {}                  # chemin → Gtk.Picture affichée (mise à jour quand la miniature est prête)
        self._file_min = []; self._fil_min = None
        f = Gtk.SignalListItemFactory()
        def setup(_f, it):
            v = boite(True, 4, "carte-galerie"); v.set_size_request(176, 150)
            pic = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, can_shrink=True); pic.set_size_request(168, 104); v.append(pic)
            lb = boite(False, 4, halign=Gtk.Align.CENTER); et = boite(False, 0); lb.append(et)
            l = label("", "petit", xalign=0.5, ellipsize=True); l.set_max_width_chars(22); lb.append(l); v.append(lb)
            it.set_child(v); it._pic, it._l, it._et = pic, l, et
        def bind(_f, it):
            info = it.get_item(); p = fichier_de(info).get_path(); it._l.set_text(info.get_display_name()); it._p = p
            vider(it._et); e = ET.lire(p or "")
            if e: it._et.append(pastille_couleur(e))
            self._lies[p] = it._pic
            mini = medias.chemin_miniature(p)[0] if p and medias.est_media(p) else None
            if mini and os.path.exists(mini):
                it._pic.set_filename(mini)
            else:
                ic = info.get_icon(); th = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
                pt = th.lookup_by_gicon(ic, 96, 1, Gtk.TextDirection.NONE, 0) if ic else None
                it._pic.set_paintable(pt)
                if mini: self.demander_miniature(p)
        def unbind(_f, it):
            if self._lies.get(getattr(it, "_p", None)) is it._pic: self._lies.pop(it._p, None)
        f.connect("setup", setup); f.connect("bind", bind); f.connect("unbind", unbind)
        self.grille = Gtk.GridView(model=self.sel_base, factory=f, max_columns=12, min_columns=2, enable_rubberband=True)
        self.grille.connect("activate", lambda gv, pos: self.ouvrir(fichier_de(self.tri.get_item(pos)).get_path()))
        g = Gtk.GestureClick(button=3); g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); g.connect("pressed", lambda g_, n, x, y: popover_menu(self.grille, self.menu_fichiers(self.selection()) if self.selection() else self.menu_dossier())); self.grille.add_controller(g)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.grille); self.pile.add_named(sc, "galerie")

    def demander_miniature(self, p):
        """Miniatures fabriquées une à une en arrière-plan (les plus visibles d'abord)."""
        if p in self._file_min: return
        self._file_min.append(p)
        if self._fil_min and self._fil_min.is_alive(): return
        def fil():
            while self._file_min:
                q = self._file_min.pop()
                if q not in self._lies: continue          # plus à l'écran
                m = medias.miniature(q)
                if m: GLib.idle_add(lambda q=q, m=m: (self._lies[q].set_filename(m) if q in self._lies else None, False)[1])
        self._fil_min = threading.Thread(target=fil, daemon=True); self._fil_min.start()

    def infos_fichier(self, p):
        """Fenêtre d'informations : miniature + codec, résolution, i/s, durée, timecode, caméra… (ffprobe / exiftool)."""
        d = Gtk.Window(transient_for=self.win, modal=False, title="Informations — " + os.path.basename(p), default_width=520)
        v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20)
        pic = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN); pic.set_size_request(480, 220); v.append(pic)
        v.append(label(os.path.basename(p), "page-titre", wrap=True))
        try: st = os.stat(p); v.append(label("%s · modifié le %s" % (S.humain(st.st_size), datetime.datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y à %H:%M")), "attenue"))
        except OSError: pass
        g = Gtk.Grid(column_spacing=16, row_spacing=6); v.append(g); g.attach(label("Lecture des informations…", "attenue"), 0, 0, 2, 1)
        r = boite(False, 8, halign=Gtk.Align.END)
        r.append(bouton("Copier", "copy", "fantome", rappel=lambda: Gdk.Display.get_default().get_clipboard().set_text(getattr(d, "_txt", ""))))
        r.append(bouton("Ouvrir", "external-link", "pilule", rappel=lambda: self.ouvrir(p))); v.append(r)
        d.set_child(v); d.present()
        def fin(res):
            m, L = res if isinstance(res, tuple) else (None, [])
            if m: pic.set_filename(m)
            else: pic.set_visible(False)
            c = g.get_first_child()
            while c: n = c.get_next_sibling(); g.remove(c); c = n
            for i, (k, val) in enumerate(L or [("Informations", "aucune information technique pour ce type de fichier")]):
                g.attach(label(k, "attenue", xalign=1), 0, i, 1, 1); g.attach(label(str(val), "gras", wrap=True, selectable=True, xalign=0), 1, i, 1, 1)
            d._txt = os.path.basename(p) + "\n" + "\n".join("%s : %s" % kv for kv in L)
        S.en_fond(lambda: (medias.miniature(p, 512) if medias.est_media(p) else None, medias.infos(p)), fin)

    # =================================================================== vue Mac (colonnes)
    def construire_mac(self):
        self.mac_boite = boite(False, 0)
        sc = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(self.mac_boite); self.mac_sc = sc
        self.pile.add_named(sc, "mac")

    def remplir_mac(self):
        vider(self.mac_boite)
        # colonnes depuis le dossier personnel (ou /) jusqu'au dossier courant
        maison = os.path.expanduser("~"); base = maison if self.dossier.startswith(maison) else "/"
        chaine = [base]; p = base
        for x in [y for y in self.dossier[len(base):].split("/") if y]: p = os.path.join(p, x); chaine.append(p)
        for k, d in enumerate(chaine): self.colonne_mac(d, chaine[k + 1] if k + 1 < len(chaine) else None)
        GLib.timeout_add(80, lambda: (self.mac_sc.get_hadjustment().set_value(self.mac_sc.get_hadjustment().get_upper()), False)[1])

    def colonne_mac(self, d, choisi=None):
        try: noms = sorted((x for x in os.listdir(d) if self.cachés or not x.startswith(".")), key=lambda x: (not os.path.isdir(os.path.join(d, x)), x.lower()))
        except OSError: noms = []
        lb = Gtk.ListBox(); lb.add_css_class("colonne-mac"); lb.set_selection_mode(Gtk.SelectionMode.SINGLE)
        for x in noms[:2000]:
            p = os.path.join(d, x); r = Gtk.ListBoxRow(); r._chemin = p
            bx = boite(False, 8, margin_start=8, margin_end=8, margin_top=4, margin_bottom=4)
            bx.append(gicon_image(apps.icone_fichier(p), 16)); bx.append(label(x, ellipsize=True, hexpand=True))
            if os.path.isdir(p): bx.append(ico("chevron-right", 12, "d"))
            r.set_child(bx); lb.append(r)
            if p == choisi: lb.select_row(r)
            g = Gtk.GestureClick(button=3); g.connect("pressed", lambda *_a, p=p, r=r: (setattr(self, "choix", p), popover_menu(r, self.menu_fichiers([p])))); r.add_controller(g)
            g2 = Gtk.GestureClick(); g2.connect("pressed", lambda g_, n, *_a, p=p: self.ouvrir(p) if n == 2 and not os.path.isdir(p) else None); r.add_controller(g2)
        sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(lb); sc.set_size_request(int(self.cfg.get("fichiers_col_mac", 240)), -1)
        def choisir(_lb, row):
            if not row or sc.get_parent() is None: return
            self.choix = row._chemin
            # retire les colonnes à droite
            c = pg.get_next_sibling()          # garde la poignée de cette colonne
            while c: n = c.get_next_sibling(); self.mac_boite.remove(c); c = n
            if os.path.isdir(row._chemin):
                self.dossier = row._chemin; self.barre_chemin(); self.colonne_mac(row._chemin)
            else:
                self.apercu_mac(row._chemin)
            GLib.timeout_add(60, lambda: (self.mac_sc.get_hadjustment().set_value(self.mac_sc.get_hadjustment().get_upper()), False)[1])
        lb.connect("row-selected", choisir)
        self.mac_boite.append(sc)
        # poignée : glisser pour élargir les colonnes (mémorisé), double-clic pour revenir à la largeur normale
        pg = Gtk.Box(); pg.add_css_class("poignee-colonne"); pg.set_size_request(6, -1); pg.set_cursor(Gdk.Cursor.new_from_name("col-resize"))
        dr = Gtk.GestureDrag(); dep = {}
        dr.connect("drag-begin", lambda g, x, y: dep.update(l=sc.get_width()))
        def bouge(g, dx, dy):
            l = max(150, min(700, int(dep.get("l", 240) + dx)))
            c = self.mac_boite.get_first_child()
            while c:
                if isinstance(c, Gtk.ScrolledWindow): c.set_size_request(l, -1)
                c = c.get_next_sibling()
            dep["n"] = l
        dr.connect("drag-update", bouge)
        dr.connect("drag-end", lambda *_: (config.modifier(_histo=False, fichiers_col_mac=dep.get("n", 240)), self.cfg.__setitem__("fichiers_col_mac", dep.get("n", 240))))
        pg.add_controller(dr)
        dc = Gtk.GestureClick(); dc.connect("pressed", lambda g, n, x, y: (bouge(None, 240 - dep.get("l", 240), 0), dr.emit("drag-end", 0, 0)) if n == 2 else None); pg.add_controller(dc)
        self.mac_boite.append(pg)

    def apercu_mac(self, p):
        self.mac_boite.append(self.fiche_apercu(p))

    def fiche_apercu(self, p, depuis_volet=False):
        """Aperçu d'un fichier ou d'un dossier : image ou miniature vidéo, début d'un texte, 1re page d'un PDF, infos, état du cloud."""
        v = boite(True, 10, margin_start=0 if depuis_volet else 16, margin_end=0 if depuis_volet else 16, margin_top=0 if depuis_volet else 16); v.set_size_request(290, -1)
        if os.path.isdir(p):
            v.append(gicon_image(Gio.ThemedIcon.new("folder"), 96)); v.append(label(os.path.basename(p) or p, "gras", wrap=True, xalign=0.5))
            try:
                n = len([x for x in os.listdir(p) if not x.startswith(".")]); v.append(label("%d élément(s)" % n, "petit", "attenue", xalign=0.5))
            except OSError: pass
            self._etat_cloud(v, p); return v
        ct = Gio.content_type_guess(p, None)[0] or ""
        if medias.est_media(p):
            pic = Gtk.Picture(); pic.set_size_request(260, 200); pic.set_content_fit(Gtk.ContentFit.CONTAIN); v.append(pic)
            S.en_fond(medias.miniature, lambda m: pic.set_filename(m) if isinstance(m, str) else pic.set_paintable(None), p, 512)
        elif p.lower().endswith(".pdf") and shutil.which("pdftoppm"):
            pic = Gtk.Picture(); pic.set_size_request(260, 300); pic.set_content_fit(Gtk.ContentFit.CONTAIN); v.append(pic)
            def page1(p=p):
                import tempfile, hashlib
                f = os.path.join(tempfile.gettempdir(), "xiii-pdf-" + hashlib.sha1(p.encode()).hexdigest()[:12])
                if not os.path.exists(f + ".png"): subprocess.run(["pdftoppm", "-png", "-f", "1", "-singlefile", "-scale-to", "520", p, f], capture_output=True, timeout=20)
                return f + ".png" if os.path.exists(f + ".png") else None
            S.en_fond(page1, lambda m: pic.set_filename(m) if isinstance(m, str) else pic.set_visible(False))
        else:
            v.append(gicon_image(apps.icone_fichier(p), 96))
        v.append(label(os.path.basename(p), "gras", wrap=True, xalign=0.5))
        try: st = os.stat(p); v.append(label("%s · %s" % (S.humain(st.st_size), datetime.datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M")), "petit", "attenue", xalign=0.5))
        except OSError: pass
        v.append(label(Gio.content_type_get_description(ct) if ct else "", "petit", "attenue", xalign=0.5))
        if medias.ext(p) in medias.VIDEO + medias.RAW + tuple(medias.FERMES) or ct.startswith("audio/"):
            g = Gtk.Grid(column_spacing=10, row_spacing=3, halign=Gtk.Align.CENTER); v.append(g)
            def rempl(L):
                for i, (k, val) in enumerate((L if isinstance(L, list) else [])[:8]):
                    g.attach(label(k, "petit", "attenue", xalign=1), 0, i, 1, 1); g.attach(label(str(val), "petit", xalign=0, ellipsize=True, largeur=26), 1, i, 1, 1)
            S.en_fond(medias.infos, rempl, p)
        if (ct.startswith("text/") or medias.ext(p) in (".srt", ".md", ".json", ".csv", ".xml", ".edl", ".ale", ".py", ".sh", ".log")) and os.path.getsize(p) < 4 << 20:
            try:
                txt = "".join(open(p, encoding="utf-8", errors="replace").readlines()[:40])[:3000]
                t = label(txt, "texte-apercu", wrap=True, selectable=True); v.append(t)
            except OSError: pass
        self._etat_cloud(v, p)
        r = boite(False, 6, halign=Gtk.Align.CENTER)
        r.append(bouton("Ouvrir", "external-link", "pilule", rappel=lambda: self.ouvrir(p))); r.append(bouton("Aperçu", "eye", "fantome", rappel=lambda: S.detacher(["xiii-apercu", p])))
        v.append(r)
        return v

    def _etat_cloud(self, v, p):
        e = LEC.etat_cloud(p)
        if not e: return
        ic, role = {"cloud": ("cloud", "d"), "horsligne": ("circle-check", "#6fdc8c"), "sync": ("refresh-cw", "c")}[e[0]]
        b = boite(False, 8, "etat-cloud"); b.append(ico(ic, 16, role)); b.append(label(e[1], "petit", wrap=True, hexpand=True)); v.append(b)

    # =================================================================== vue Arbre (généalogique)
    def construire_arbre(self):
        self.arbre_sc = Gtk.ScrolledWindow(); self.arbre_boite = boite(True, 0, halign=Gtk.Align.CENTER, margin_top=20, margin_bottom=30, margin_start=20, margin_end=20)
        self.arbre_sc.set_child(self.arbre_boite); self.pile.add_named(self.arbre_sc, "arbre"); self.ouverts = set()

    def remplir_arbre(self):
        vider(self.arbre_boite); self.arbre_boite.append(self.noeud(self.dossier, racine=True))

    def noeud(self, p, racine=False, profondeur=0):
        v = boite(True, 0, halign=Gtk.Align.CENTER)
        est_dir = os.path.isdir(p); ouvert = racine or p in self.ouverts
        b = Gtk.Button(); b.add_css_class("noeud")
        if racine: b.add_css_class("racine")
        if ouvert and not racine: b.add_css_class("ouvert")
        bx = boite(True, 2); bx.append(gicon_image(apps.icone_fichier(p), 28)); bx.append(label(os.path.basename(p) or "/", "gras" if est_dir else "", ellipsize=True, largeur=18, xalign=0.5))
        if est_dir:
            try: n = len([x for x in os.listdir(p) if self.cachés or not x.startswith(".")])
            except OSError: n = 0
            bx.append(label("%d élément(s)" % n, "petit", "attenue", xalign=0.5))
        b.set_child(bx)
        def clic(*_):
            if not est_dir: self.ouvrir(p); return
            if racine: return
            (self.ouverts.discard if p in self.ouverts else self.ouverts.add)(p); self.remplir_arbre()
        b.connect("clicked", clic)
        g = Gtk.GestureClick(button=3); g.connect("pressed", lambda *_a: (setattr(self, "choix", p), popover_menu(b, self.menu_fichiers([p]) + ([None, ("folder-open", "Entrer dans ce dossier", lambda: self.aller(p))] if est_dir and not racine else [])))); b.add_controller(g)
        v.append(b)
        if est_dir and ouvert and profondeur < 6:
            try: enfants = sorted((x for x in os.listdir(p) if self.cachés or not x.startswith(".")), key=lambda x: (not os.path.isdir(os.path.join(p, x)), x.lower()))
            except OSError: enfants = []
            dossiers = [os.path.join(p, x) for x in enfants if os.path.isdir(os.path.join(p, x))]
            fichiers = [os.path.join(p, x) for x in enfants if not os.path.isdir(os.path.join(p, x))]
            if dossiers or fichiers:
                lien = Gtk.Box(halign=Gtk.Align.CENTER); lien.add_css_class("lien-v"); v.append(lien)
                rang = boite(False, 14, "enfants", halign=Gtk.Align.CENTER)
                for c in dossiers[:24]:
                    col = boite(True, 0, valign=Gtk.Align.START); l2 = Gtk.Box(halign=Gtk.Align.CENTER); l2.add_css_class("lien-v"); col.append(l2)
                    col.append(self.noeud(c, profondeur=profondeur + 1)); rang.append(col)
                if fichiers:
                    col = boite(True, 0, valign=Gtk.Align.START); l2 = Gtk.Box(halign=Gtk.Align.CENTER); l2.add_css_class("lien-v"); col.append(l2)
                    f = boite(True, 0, "noeud")
                    f.append(label("%d fichier(s)" % len(fichiers), "petit", "gras", xalign=0.5))
                    for x in fichiers[:8]:
                        fb = Gtk.Button(); fb.add_css_class("plat"); fb.add_css_class("feuille"); fb.set_child(label(os.path.basename(x), "petit", ellipsize=True, largeur=20))
                        fb.connect("clicked", lambda _b, x=x: self.ouvrir(x)); f.append(fb)
                    if len(fichiers) > 8: f.append(label("+ %d autres" % (len(fichiers) - 8), "petit", "attenue", xalign=0.5))
                    col.append(f); rang.append(col)
                if len(dossiers) > 24: rang.append(label("+ %d dossiers" % (len(dossiers) - 24), "attenue", valign=Gtk.Align.CENTER))
                v.append(rang)
        return v
