# OS XIII — Paramètres : Bluetooth, imprimantes, souris, clavier, raccourcis, caméras, téléphone, Android.
# Application développée par Matthieu Lamotte.
from .parametres_commun import *

class PagesAppareils:
    # ================================================================== APPAREILS
    def p_bluetooth(self, c, cle):
        if not S.bt_present():
            c.append(info("Aucun adaptateur Bluetooth détecté sur cet ordinateur.")); return
        on = S.bt_actif()
        c.append(reglage("bluetooth", "Bluetooth", "Visible sous le nom « %s »" % os.uname().nodename if on else "Désactivé",
                         droite=interrupteur(on, lambda v: S.en_fond(S.bt_activer, lambda _: self.aller("bluetooth", False), v))))
        if not on: return
        c.append(groupe_titre("Appareils"))
        L = S.bt_appareils()
        if not L: c.append(info("Aucun appareil appairé."))
        for d in L:
            dr = boite(False, 6)
            dr.append(bouton("Déconnecter" if d["connecte"] else "Connecter", None, "fantome",
                             rappel=lambda d=d: S.en_fond(S.bt_connecter, lambda _: self.aller("bluetooth", False), d["mac"], not d["connecte"])))
            dr.append(bouton(None, "trash-2", "plat", taille=16, tip="Supprimer l'appareil", rappel=lambda d=d: S.en_fond(S.bt_oublier, lambda _: self.aller("bluetooth", False), d["mac"])))
            sous = ("Connecté" if d["connecte"] else "Appairé") + (" · batterie %d %%" % d["batterie"] if d["batterie"] is not None else "")
            c.append(reglage(None, d["nom"], sous, droite=dr, gicon=Gio.ThemedIcon.new(d["icone"])))
        c.append(groupe_titre("Ajouter un appareil"))
        zone = boite(True, 4)
        sp = Gtk.Spinner()
        def scan():
            vider(zone); zone.append(sp); sp.start()
            S.en_fond(S.bt_rechercher, trouves)
        def trouves(L):
            vider(zone)
            if isinstance(L, Exception) or not L: zone.append(info("Aucun appareil trouvé. Mettez l'appareil en mode appairage puis relancez.")); return
            for d in L:
                b = bouton("Appairer", None, "fantome")
                b.connect("clicked", lambda _b, d=d: (_b.set_sensitive(False), S.en_fond(S.bt_appairer, lambda r: self.aller("bluetooth", False), d["mac"])))
                zone.append(reglage(None, d["nom"], d["mac"], droite=b, gicon=Gio.ThemedIcon.new(d["icone"])))
        c.append(reglage("plus", "Rechercher des appareils à proximité", "Casques, enceintes, souris, claviers, manettes…", droite=bouton("Rechercher", None, "pilule", rappel=scan)))
        c.append(zone)
        c.append(reglage("settings-2", "Gestionnaire Bluetooth avancé", "Code PIN, transfert de fichiers, profils", clic=lambda: S.detacher("blueman-manager")))

    def p_imprimantes(self, c, cle):
        o = S.out("lpstat -p 2>/dev/null"); d = S.out("lpstat -d 2>/dev/null")
        defaut = d.split(":")[-1].strip() if ":" in d else ""
        L = re.findall(r"^printer (\S+)", o, re.M) if not S.DEMO else ["Brother_HL-L2350DW"]
        c.append(reglage("plus", "Ajouter une imprimante ou un scanner", "Détection automatique des imprimantes réseau et USB", droite=bouton("Ajouter", None, "pilule", rappel=lambda: S.detacher("system-config-printer"))))
        c.append(groupe_titre("Imprimantes"))
        if not L: c.append(info("Aucune imprimante installée."))
        for p in L:
            dr = boite(False, 6)
            if p != defaut:
                dr.append(bouton("Définir par défaut", None, "fantome", rappel=lambda p=p: (S.sh(["lpoptions", "-d", p]), self.aller("imprimantes", False))))
            c.append(reglage("printer", p.replace("_", " "), "Par défaut" if p == defaut else "Prête", droite=dr))
        c.append(reglage("settings-2", "Gérer les imprimantes", "Files d'attente, options, page de test", clic=lambda: S.detacher("system-config-printer")))

    def p_souris(self, c, cle):
        def _li(cat, k, d):
            r = rc_lire().getroot().find("libinput")
            if r is None: return d
            for dev in r.findall("device"):
                if dev.get("category") == cat:
                    e = dev.find(k)
                    if e is not None and e.text: return e.text.strip()
            return d
        def ecrire(cat, k, v):
            def m(r):
                dev = rc_noeud(r, "libinput/device", {"category": cat})
                e = dev.find(k)
                if e is None: e = ET.SubElement(dev, k)
                e.text = v
            rc_ecrire(m)
        c.append(groupe_titre("Souris"))
        c.append(reglage("mouse", "Vitesse du pointeur", "", droite=dim(curseur(float(_li("default", "pointerSpeed", "0")) * 50 + 50,
                         lambda v: ecrire("default", "pointerSpeed", "%.2f" % ((v - 50) / 50)), 0, 100, 1, 400), 260)))
        c.append(reglage("move-horizontal", "Bouton principal", "", droite=deroulant([("no", "Gauche"), ("yes", "Droit (gaucher)")], _li("default", "leftHanded", "no"),
                                                                                       lambda v: ecrire("default", "leftHanded", v))))
        c.append(reglage("chevron-down", "Défilement naturel (souris)", "Le contenu suit le mouvement de la molette",
                         droite=interrupteur(_li("default", "naturalScroll", "no") == "yes", lambda on: ecrire("default", "naturalScroll", "yes" if on else "no"))))
        c.append(groupe_titre("Pavé tactile"))
        c.append(reglage("hand", "Toucher pour cliquer", "", droite=interrupteur(_li("touchpad", "tap", "yes") == "yes", lambda on: ecrire("touchpad", "tap", "yes" if on else "no"))))
        c.append(reglage("chevron-down", "Défilement naturel", "", droite=interrupteur(_li("touchpad", "naturalScroll", "yes") == "yes",
                                                                                      lambda on: ecrire("touchpad", "naturalScroll", "yes" if on else "no"))))
        c.append(reglage("keyboard", "Désactiver pendant la frappe", "", droite=interrupteur(_li("touchpad", "disableWhileTyping", "yes") == "yes",
                                                                                            lambda on: ecrire("touchpad", "disableWhileTyping", "yes" if on else "no"))))
        c.append(reglage("mouse-pointer-2", "Vitesse du pavé tactile", "", droite=dim(curseur(float(_li("touchpad", "pointerSpeed", "0")) * 50 + 50,
                         lambda v: ecrire("touchpad", "pointerSpeed", "%.2f" % ((v - 50) / 50)), 0, 100, 1, 400), 260)))
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "", clic=lambda: self.aller("curseur")))

        # ---- gestes à plusieurs doigts (service xiii-gestes)
        c.append(groupe_titre("Gestes du pavé tactile"))
        c.append(reglage("hand", "Gestes à 3 et 4 doigts", "Balayez avec plusieurs doigts sur le pavé tactile",
                         droite=interrupteur(self.cfg.get("gestes", True), lambda on: self.regler(gestes=on))))
        from .raccourcis import GESTES
        for g, (_, nom) in GESTES.items():
            t = g.replace("balayage", "Balayer").replace("pincement", "Pincer").replace(" 3 ", " à 3 doigts vers ").replace(" 4 ", " à 4 doigts vers ")
            t = t.replace("vers resserrer", "(resserrer)").replace("vers ecarter", "(écarter)")
            c.append(reglage(None, nom, t))
        if not os.path.exists("/run/xiii/gestes"):
            c.append(info("Le service des gestes n'est pas actif sur cet ordinateur (pas de pavé tactile détecté, ou redémarrage nécessaire après la mise à jour)."))
    def p_clavier(self, c, cle):
        self.p_extraits(c)
        env = os.path.join(GLib.get_user_config_dir(), "labwc", "environment")
        try: lay = re.search(r"XKB_DEFAULT_LAYOUT=(\S+)", open(env).read()).group(1)
        except Exception: lay = "fr"
        def disp(v):
            try: lignes = [l for l in open(env).read().splitlines() if not l.startswith("XKB_DEFAULT_LAYOUT=")]
            except OSError: lignes = []
            lignes.append("XKB_DEFAULT_LAYOUT=" + v)
            open(env, "w").write("\n".join(lignes) + "\n")
            S.en_fond(S.admin, None, ["localectl", "set-x11-keymap", v.split(",")[0]])
            self.toast("Disposition enregistrée — effective à la prochaine connexion")
        c.append(reglage("keyboard", "Disposition du clavier", "Appliquée à la prochaine ouverture de session",
                         droite=deroulant([("fr", "Français (AZERTY)"), ("fr(mac)", "Français (Mac)"), ("be", "Belge"), ("ch(fr)", "Suisse romand"), ("ca", "Canadien français"),
                                           ("us", "Anglais (US, QWERTY)"), ("gb", "Anglais (UK)"), ("de", "Allemand"), ("es", "Espagnol"), ("it", "Italien")], lay, disp, 260)))
        rate = rc_valeur("keyboard/repeatRate", defaut="25"); delay = rc_valeur("keyboard/repeatDelay", defaut="600")
        c.append(reglage("timer", "Délai avant répétition", "", droite=dim(curseur(int(delay), lambda v: rc_ecrire(lambda r: setattr(rc_noeud(r, "keyboard/repeatDelay"), "text", str(int(v)))), 150, 1000, 10, 500), 260)))
        c.append(reglage("gauge", "Vitesse de répétition", "", droite=dim(curseur(int(rate), lambda v: rc_ecrire(lambda r: setattr(rc_noeud(r, "keyboard/repeatRate"), "text", str(int(v)))), 5, 60, 1, 500), 260)))
        c.append(groupe_titre("Raccourcis clavier"))
        c.append(reglage("command", "Tous les raccourcis clavier", "Changer, ajouter ou supprimer n'importe quel raccourci du système", clic=lambda: self.aller("raccourcis")))

    def p_raccourcis(self, c, cle):
        from . import raccourcis as R
        L = R.lire(); lignes = []
        def enregistrer(msg="Raccourcis enregistrés"):
            R.ecrire(L); self.toast(msg); self.aller("raccourcis", False)
        haut = boite(False, 8)
        rech = Gtk.SearchEntry(placeholder_text="Rechercher un raccourci ou une touche…", hexpand=True); haut.append(rech)
        haut.append(bouton("Ajouter", "plus", "pilule", rappel=lambda: self.raccourci_nouveau(L, enregistrer)))
        haut.append(bouton(None, "more-vertical", "fantome", tip="Plus d'options", rappel=lambda: popover_menu(haut, [
            ("download", "Exporter mes raccourcis…", lambda: self.raccourcis_fichier(L, True)),
            ("upload", "Importer des raccourcis…", lambda: self.raccourcis_fichier(L, False)),
            None,
            ("rotate-ccw", "Revenir aux raccourcis d'origine", lambda: confirmer(self.win, "Revenir aux raccourcis d'origine ?", "Tous vos changements de raccourcis seront perdus.", "Réinitialiser",
                                                                            lambda _: (R.reinitialiser(), self.toast("Raccourcis d'origine rétablis"), self.aller("raccourcis", False))))])))
        c.append(haut)
        ess = groupe_titre("L'essentiel"); c.append(ess); ge = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=6, homogeneous=True); c.append(ge)
        for txt, touches in R.essentiels(L):
            r = boite(False, 10, "reglage"); r.append(label(txt, hexpand=True, ellipsize=True)); r.append(label(touches, "mono", "gras")); ge.append(r)
        c.append(info("Super + F1 les affiche à l'écran, à tout moment."))
        c.append(groupe_titre("Tous les raccourcis"))
        c.append(info("Cliquez sur une combinaison pour la changer, puis appuyez sur les nouvelles touches. Les changements s'appliquent tout de suite. "
                      "Les raccourcis internes aux applications (Ctrl+C, Ctrl+S…) se règlent dans chaque application."))
        for cat in R.CATEGORIES:
            idx = [i for i, s in enumerate(L) if s["categorie"] == cat]
            if not idx: continue
            t = Gtk.Expander(); t.set_label_widget(label("%s (%d)" % (cat, len(idx)), "gras")); t.set_margin_top(6); corps = boite(True, 4, margin_top=6); t.set_child(corps); c.append(t); grp = []
            for i in sorted(idx, key=lambda i: L[i]["texte"].lower()):
                s = L[i]
                droite = boite(False, 6)
                bk = bouton(R.humain(s["cle"]), None, "fantome", "mono", tip="Changer la combinaison"); bk.connect("clicked", lambda _b, i=i: self.raccourci_capturer(L, i, enregistrer)); droite.append(bk)
                droite.append(bouton(None, "more-vertical", "fantome", tip="Options", rappel=lambda i=i, w=droite: popover_menu(w, [
                    ("keyboard", "Changer la combinaison", lambda: self.raccourci_capturer(L, i, enregistrer)),
                    ("copy-plus", "Ajouter une autre combinaison", lambda: self.raccourci_capturer(L, i, enregistrer, doubler=True)),
                    ("pencil", "Changer l'action", lambda: self.raccourci_nouveau(L, enregistrer, remplacer=i)),
                    None,
                    ("trash-2", "Supprimer ce raccourci", lambda: (L.pop(i), enregistrer("Raccourci supprimé")))])))
                r = reglage(None, s["texte"], None, droite=droite); corps.append(r)
                lignes.append((r, (s["texte"] + " " + R.humain(s["cle"]) + " " + s["cle"]).lower(), t)); grp.append(r)
        def filtrer(*_):
            q = rech.get_text().lower().strip(); vis_titres = {}
            for r, txt, t in lignes:
                v = not q or all(m in txt for m in q.split()); r.set_visible(v); vis_titres[t] = vis_titres.get(t, False) or v
            for t, v in vis_titres.items(): t.set_visible(v); t.set_expanded(bool(q) and v)
            ess.set_visible(not q); ge.set_visible(not q)
        rech.connect("search-changed", filtrer)

    def raccourci_capturer(self, L, i, enregistrer, doubler=False, nouveau=None):
        """Fenêtre qui attend la nouvelle combinaison. i = index dans L (None si nouveau raccourci → nouveau = dict)."""
        from . import raccourcis as R
        cible = nouveau if nouveau is not None else L[i]
        d = Gtk.Window(transient_for=self.win, modal=True, title="Nouveau raccourci", default_width=460); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label(cible.get("texte") or R.decrire(cible["actions"])[0], "page-titre", wrap=True))
        v.append(label("Appuyez sur la nouvelle combinaison de touches. Échap pour annuler, Retour arrière pour retirer la touche.", "attenue", wrap=True))
        aff = label("…", "hero-grand", xalign=0.5); v.append(aff)
        msg = label("", "attenue", wrap=True, xalign=0.5); v.append(msg)
        res = {"cle": None, "onrelease": False, "super_seul": False}
        # saisie manuelle (si une touche est déjà prise par le système et n'arrive pas ici)
        man = boite(False, 6, halign=Gtk.Align.CENTER)
        cases = {}
        for m, n in (("W", "Super"), ("C", "Ctrl"), ("A", "Alt"), ("S", "Maj")):
            cb = Gtk.CheckButton(label=n); cases[m] = cb; man.append(cb)
        ent = Gtk.Entry(placeholder_text="touche (ex : e, F5, Print)", width_chars=14); man.append(ent)
        def manuel(*_):
            t = ent.get_text().strip()
            if not t: return
            choisir("-".join([m for m in R.ORDRE_MODS if cases[m].get_active()] + [t]), False)
        ent.connect("activate", manuel)
        exp = Gtk.Expander(label="Saisir à la main"); bx = boite(True, 6); bx.append(man); bx.append(bouton("Utiliser", None, "fantome", rappel=manuel)); exp.set_child(bx); v.append(exp)
        r = boite(False, 8, halign=Gtk.Align.END)
        b_ok = bouton("Enregistrer", None, "pilule"); b_ok.set_sensitive(False)
        r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(b_ok); v.append(r)
        conf = [None]
        def choisir(cle, onrel):
            res["cle"], res["onrelease"] = cle, onrel
            aff.set_text(R.humain(cle))
            conf[0] = R.conflit(L, cle, sauf=None if doubler or i is None else i)
            if conf[0] is not None:
                msg.set_text("Déjà utilisé par « %s ». Enregistrer le retirera de cette action." % L[conf[0]]["texte"])
            else: msg.set_text("")
            b_ok.set_sensitive(True)
        def valider(*_):
            if not res["cle"]: return
            j = conf[0]
            if j is not None: L[j] = dict(L[j], cle="")
            if nouveau is not None: L.append(dict(nouveau, cle=res["cle"], onrelease=res["onrelease"]))
            elif doubler: L.append(dict(L[i], cle=res["cle"], onrelease=res["onrelease"]))
            else: L[i] = dict(L[i], cle=res["cle"], onrelease=res["onrelease"])
            L[:] = [s for s in L if s.get("cle")]
            d.close(); enregistrer()
        b_ok.connect("clicked", valider)
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        def appui(_c, kv, _code, etat):
            if ent.has_focus(): return False
            nom = Gdk.keyval_name(kv) or ""
            if kv == Gdk.KEY_Escape and not (etat & Gtk.accelerator_get_default_mod_mask()): d.close(); return True
            if kv == Gdk.KEY_BackSpace and not (etat & Gtk.accelerator_get_default_mod_mask()):
                if nouveau is None and not doubler:
                    L.pop(i); d.close(); enregistrer("Raccourci retiré")
                return True
            if nom in ("Super_L", "Super_R"): res["super_seul"] = nom; return True
            res["super_seul"] = False
            c2 = R.depuis_gdk(kv, etat)
            if c2: choisir(c2, False)
            return True
        def relache(_c, kv, _code, etat):
            nom = Gdk.keyval_name(kv) or ""
            if res["super_seul"] == nom: choisir(nom, True); res["super_seul"] = False
        k.connect("key-pressed", appui); k.connect("key-released", relache); d.add_controller(k)
        d.set_child(v); d.present()
        # demande au compositeur de laisser passer ses propres raccourcis pendant la saisie
        def inhiber():
            try: d.get_surface().inhibit_system_shortcuts(None)
            except Exception: pass
            return False
        GLib.timeout_add(150, inhiber)
        def liberer(*_):
            try: d.get_surface().restore_system_shortcuts()
            except Exception: pass
            return False
        d.connect("close-request", liberer)

    def raccourci_nouveau(self, L, enregistrer, remplacer=None):
        """Choisir l'action d'un raccourci : application, action du système ou commande libre."""
        from . import raccourcis as R
        d = Gtk.Window(transient_for=self.win, modal=True, title="Action du raccourci", default_width=480); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Que doit faire ce raccourci ?", "page-titre"))
        pile = Gtk.Stack(); choix = Gtk.StackSwitcher(stack=pile, halign=Gtk.Align.CENTER); v.append(choix); v.append(pile)
        aps = apps.toutes()
        dd_app = Gtk.DropDown(model=Gtk.StringList.new([a.get_display_name() for a in aps])); dd_app.set_enable_search(True)
        dd_app.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        p1 = boite(True, 8); p1.append(label("Ouvrir une application", "attenue")); p1.append(dd_app); pile.add_titled(p1, "app", "Application")
        dd_act = Gtk.DropDown(model=Gtk.StringList.new(["%s — %s" % (x[3], x[2]) for x in R.ACTIONS])); dd_act.set_enable_search(True)
        dd_act.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        p2 = boite(True, 8); p2.append(label("Fenêtres, bureaux, système, son…", "attenue")); p2.append(dd_act); pile.add_titled(p2, "act", "Action du système")
        e_cmd = Gtk.Entry(placeholder_text="ex : firefox --private-window"); e_nom = Gtk.Entry(placeholder_text="Nom affiché (facultatif)")
        p3 = boite(True, 8); p3.append(label("N'importe quelle commande", "attenue")); p3.append(e_cmd); p3.append(e_nom); pile.add_titled(p3, "cmd", "Commande")
        def suite(*_):
            page = pile.get_visible_child_name()
            if page == "app":
                if not aps: return
                a = aps[dd_app.get_selected()]; acts = [("Execute", {"command": "gio launch " + (a.get_filename() or "")})]; txt = "Ouvrir " + a.get_display_name()
            elif page == "act":
                x = R.ACTIONS[dd_act.get_selected()]; acts = [(x[0], dict(x[1]))]; txt = x[2]
            else:
                cmd = e_cmd.get_text().strip()
                if not cmd: return
                acts = [("Execute", {"command": cmd})]; txt = e_nom.get_text().strip() or "Commande : " + cmd
            d.close()
            if remplacer is not None:
                L[remplacer] = dict(L[remplacer], actions=acts, texte=txt); enregistrer("Action changée")
            else:
                self.raccourci_capturer(L, None, enregistrer, nouveau={"actions": acts, "texte": txt, "categorie": "Personnalisés"})
        r = boite(False, 8, halign=Gtk.Align.END)
        r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Valider" if remplacer is not None else "Choisir la touche…", None, "pilule", rappel=suite)); v.append(r)
        d.set_child(v); d.present()

    def raccourcis_fichier(self, L, export):
        from . import raccourcis as R
        fd = Gtk.FileDialog(title="Exporter les raccourcis" if export else "Importer des raccourcis")
        f = Gtk.FileFilter(); f.set_name("Raccourcis OS XIII (.json)"); f.add_pattern("*.json"); st = Gio.ListStore.new(Gtk.FileFilter); st.append(f); fd.set_filters(st)
        def fini(dlg, res):
            try: g = dlg.save_finish(res) if export else dlg.open_finish(res)
            except GLib.Error: return
            try:
                if export: R.exporter(g.get_path(), L); self.toast("Raccourcis exportés")
                else: n = R.importer(g.get_path()); self.toast("%d raccourcis importés" % n); self.aller("raccourcis", False)
            except Exception as e: self.toast("Échec : %s" % e)
        if export: fd.set_initial_name("raccourcis-xiii.json"); fd.save(self.win, None, fini)
        else: fd.open(self.win, None, fini)

    def p_webcam(self, c, cle):
        cams = sorted(glob.glob("/dev/video*")) if not S.DEMO else ["/dev/video0"]
        if not cams: c.append(info("Aucune caméra détectée.")); return
        for v in cams:
            nom = S.out("cat /sys/class/video4linux/%s/name 2>/dev/null" % os.path.basename(v)) or v
            c.append(reglage("webcam", nom, v, droite=bouton("Tester", None, "fantome", rappel=lambda v=v: S.detacher(["mpv", "--title=Test caméra XIII", "--profile=low-latency", "--untimed", "av://v4l2:" + v]))))

    def p_autoplay(self, c, cle):
        c.append(reglage("usb", "Monter automatiquement les clés et disques", "Ils apparaissent dans les fichiers dès leur branchement, avec une notification",
                         droite=interrupteur(self.cfg["montage_auto"], lambda on: self.regler(montage_auto=on))))
        from . import backup, dechargement as DE
        M = backup.Moteur(__import__("types").SimpleNamespace(cfg=self.cfg), ecouter=False); refaire = lambda: self.aller("autoplay", False)
        c.append(groupe_titre("Copie des rushes"))
        c.append(reglage("memory-stick", "Quand une carte ou un disque de rushes est branché", "Dans tous les modes. Une clé sans vidéo, son ni photo s'ouvre normalement.", droite=DE.choix_quand(M, refaire)))
        for n, ic, t in ((1, "hard-drive-download", "Copier vers"), (2, "copy-plus", "Deuxième copie")):
            x = M.cible(n); m = os.path.expanduser("~")
            c.append(reglage(ic, t, ("Aucune" if not x else x["chemin"].replace(m, "~") if x["present"] else "« %s » n'est pas branché : rien ne sera copié ailleurs" % x["nom"]), droite=DE.choix_disque(M, n, refaire)))
        c.append(reglage("arrow-up-from-line", "Éjecter la carte quand tout est vérifié", None, droite=interrupteur(self.cfg.get("backup_ejecter", False), lambda on: self.regler(backup_ejecter=on))))
        R = self.cfg.get("backup_regles") or {}
        if R:
            c.append(groupe_titre("Réponses retenues"))
            for k, r in R.items():
                c.append(reglage("memory-stick", r["nom"], "Copié sans demander" if r["regle"] == "copier" else "Jamais copié",
                                 droite=bouton("Redemander", None, "fantome", rappel=lambda k=k, r=r: (M.regle({"id": k, "nom": r["nom"]}, None), refaire()))))
        c.append(groupe_titre("Disques"))
        c.append(reglage("hard-drive", "Gérer les disques", "Formater, vérifier, créer des partitions", clic=lambda: S.detacher("gnome-disks")))

    def p_android(self, c, cle):
        from . import android as AN
        h = boite(False, 16, "hero"); h.append(ico("smartphone", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Applis Android", "hero-grand"))
        v.append(label("Double-cliquez sur un .apk : il s'installe et s'ouvre dans sa fenêtre, avec son raccourci dans le menu", "attenue")); h.append(v); c.append(h)
        if not AN.installe() or not AN.initialise():
            c.append(info("La prise en charge Android s'installe au premier .apk (≈ 1 Go, avec ou sans Google Play)."))
            c.append(reglage("download", "Installer maintenant", None, droite=bouton("Installer", None, "pilule", rappel=lambda: S.detacher("xiii-android"))))
            return
        zone = boite(True, 6); c.append(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
        def rendu(e):
            vider(zone)
            on = isinstance(e, dict) and e.get("session")
            zone.append(reglage("power", "Android", "En marche" if on else "Arrêté (il démarre tout seul à l'ouverture d'une appli)",
                                droite=bouton("Arrêter" if on else "Démarrer", None, "fantome", rappel=lambda: S.en_fond(
                                    (lambda: subprocess.run(["waydroid", "session", "stop"], timeout=60)) if on else AN.demarrer_session, lambda _r: self.aller("android", False)))))
            zone.append(reglage("app-window", "Mes applis Android", "Ouvrir, installer un .apk, désinstaller", droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-android"))))
            zone.append(reglage("maximize", "Android en plein écran", "Comme une tablette (Play Store, réglages d'Android)", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["waydroid", "show-full-ui"]))))
            zone.append(reglage("trash-2", "Retirer Android", "Supprime Android et toutes ses applis et données",
                                droite=bouton("Retirer", None, "fantome", rappel=lambda: confirmer(self.win, "Retirer Android ?", "Toutes les applis Android et leurs données seront supprimées.", "Retirer",
                                    lambda _: S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", "waydroid session stop; systemctl disable --now waydroid-container; "
                                                                                 "apt-get purge -y waydroid; rm -rf /var/lib/waydroid"]), lambda _r: (shutil.rmtree(os.path.expanduser("~/.local/share/waydroid"), True), self.aller("android", False)))))))
        S.en_fond(AN.etat, rendu)

    def p_presse(self, c, cle):
        """Presse-papiers partagé : téléphone (QR code, sans appli) et autres PC OS XIII (code de groupe chiffré)."""
        from . import presse_sync as PS
        h = boite(False, 16, "hero"); h.append(ico("clipboard-copy", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Presse-papiers partagé", "hero-grand"))
        v.append(label("Copier sur un appareil, coller sur l'autre — même Wi-Fi ou même réseau", "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Avec un téléphone (iPhone ou Android)"))
        c.append(reglage("smartphone", "Ouvrir le partage avec le téléphone", "Un QR code à scanner : texte et photos dans les deux sens, sans appli à installer",
                         droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-presse-telephone"))))
        c.append(groupe_titre("Avec mes autres PC OS XIII"))
        cfg = self.cfg
        c.append(reglage("monitor-smartphone" if os.path.exists(theme.LUCIDE + "/monitor-smartphone.svg") else "monitor", "Synchroniser le presse-papiers",
                         "Chaque texte copié ici est aussitôt prêt à coller sur les PC qui ont le même code (et inversement)",
                         droite=interrupteur(cfg.get("presse_sync"), lambda on: self.regler(presse_sync=on, presse_sync_code=self.cfg.get("presse_sync_code") or PS.nouveau_code()))))
        code = cfg.get("presse_sync_code") or ""
        e = Gtk.Entry(text=code, width_chars=16, placeholder_text="XXXX-XXXX-XXXX"); e.add_css_class("chiffre")
        def poser(*_):
            t = e.get_text().strip().upper()
            if len(t.replace("-", "")) >= 8: self.regler(presse_sync_code=t); self.toast("Code du groupe enregistré")
            else: self.toast("Le code doit faire au moins 8 caractères")
        e.connect("activate", poser)
        r = boite(False, 6); r.append(e); r.append(bouton("Nouveau", None, "fantome", rappel=lambda: (e.set_text(PS.nouveau_code()), poser())))
        c.append(reglage("key-round", "Code du groupe", "Le même code sur chaque PC ; il chiffre aussi les échanges, gardez-le pour vous", droite=r))
        ne = Gtk.Entry(text=cfg.get("presse_sync_nom") or "", placeholder_text=__import__("socket").gethostname(), width_chars=16)
        ne.connect("activate", lambda *_: (self.regler(presse_sync_nom=ne.get_text().strip()), self.toast("Nom enregistré")))
        c.append(reglage("tag", "Nom de ce PC dans le groupe", None, droite=ne))
        z = label("", "attenue", wrap=True); c.append(z)
        def etat():
            if not z.get_root(): return False
            try: d = json.load(open(PS.etat_fichier()))
            except Exception: d = None
            if not self.cfg.get("presse_sync"): z.set_text("Désactivé.")
            elif not d: z.set_text("Démarrage…")
            else: z.set_text(("PC du groupe trouvés : " + ", ".join(d["pairs"])) if d["pairs"] else "Aucun autre PC du groupe trouvé pour l'instant (même réseau, même code ?)")
            return True
        etat(); GLib.timeout_add_seconds(3, etat)
        if S.pare_feu():
            c.append(reglage("flame", "Pare-feu actif", "Autoriser les autres PC à envoyer leur presse-papiers (port UDP 8743)",
                             droite=bouton("Autoriser", None, "fantome", rappel=lambda: subprocess.Popen(["pkexec", "xiii-parefeu", "ouvrir", "presse"]))))
        c.append(info("Texte seulement (jusqu'à 32 Ko), chiffré. Les mots de passe copiés depuis « Mots de passe » ou un autre gestionnaire ne sont jamais envoyés."))

    def p_telephone(self, c, cle):
        """Téléphone connecté (KDE Connect) : notifications du téléphone sur l'ordinateur, SMS, presse-papiers partagé, fichiers, sonnerie."""
        h = boite(False, 16, "hero"); h.append(ico("smartphone", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Téléphone connecté", "hero-grand"))
        v.append(label("Android avec l'application gratuite KDE Connect (Play Store, F-Droid), sur le même réseau", "attenue")); h.append(v); c.append(h)
        if not shutil.which("kdeconnect-cli") and not S.DEMO:
            c.append(info("Le module téléphone n'est pas installé (édition légère). Il pèse environ 150 Mo."))
            c.append(reglage("download", "Installer le module téléphone", "KDE Connect, depuis le Centre de logiciels",
                             droite=bouton("Installer", None, "fantome", rappel=lambda: S.detacher(["xiii-logiciels", "--installer", "kdeconnect"]))))
            return
        c.append(info("Sur le téléphone : ouvrez KDE Connect, choisissez cet ordinateur et acceptez le jumelage. Ensuite les notifications du téléphone arrivent ici, "
                      "le presse-papiers est partagé et la musique de l'ordinateur se commande depuis le téléphone."))
        zone = boite(True, 4); c.append(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
        def lister():
            if S.DEMO: return [("a1b2", "Pixel 8 de Matthieu", True, True), ("c3d4", "Galaxy Tab", False, True)]
            S.sh(["kdeconnect-cli", "--refresh"], 8); time.sleep(2)
            L = []
            for l in S.out(["kdeconnect-cli", "-l", "--id-name-only"], 8).splitlines():
                p = l.split(" ", 1)
                if len(p) == 2: L.append((p[0], p[1], None, True))
            app = set(x.split(" ", 1)[0] for x in S.out(["kdeconnect-cli", "-l", "--paired", "--id-name-only"], 8).splitlines())
            return [(i, n, i in app, d) for i, n, _, d in L]
        def rendu(L):
            vider(zone)
            if isinstance(L, Exception) or not L:
                zone.append(info("Aucun téléphone trouvé. Vérifiez que KDE Connect est ouvert sur le téléphone et que les deux sont sur le même Wi-Fi.")); return
            for i, n, apparie, _ in L:
                d = boite(False, 6)
                if apparie:
                    for t_, ic, args in (("Faire sonner", "bell-ring", ["--ring"]), ("Envoyer le presse-papiers", "clipboard", ["--send-clipboard"]), ("Ping", "radio", ["--ping"])):
                        d.append(bouton(None, ic, "plat", tip=t_, rappel=lambda i=i, args=args: S.en_fond(S.sh, lambda r: self.toast("Envoyé au téléphone"), ["kdeconnect-cli", "-d", i] + args)))
                    d.append(bouton("Envoyer un fichier…", None, "fantome", rappel=lambda i=i: self._tel_fichier(i)))
                    d.append(bouton("SMS", None, "fantome", rappel=lambda: S.detacher("kdeconnect-sms")))
                else:
                    d.append(bouton("Jumeler", None, "fantome", rappel=lambda i=i: S.en_fond(S.sh, lambda r: (self.toast("Acceptez le jumelage sur le téléphone"), self.aller("telephone", False)), ["kdeconnect-cli", "-d", i, "--pair"])))
                zone.append(reglage("smartphone", n, "Jumelé" if apparie else "Disponible, pas encore jumelé", droite=d))
        S.en_fond(lister, rendu)
        c.append(reglage("refresh-cw", "Rechercher à nouveau", "", clic=lambda: self.aller("telephone", False)))
        c.append(reglage("send", "Envoyer des fichiers sans KDE Connect", "Envoyer à proximité marche aussi avec iPhone et Android (application LocalSend)", clic=lambda: S.detacher("xiii-envoi")))

    def _tel_fichier(self, i):
        d = Gtk.FileDialog(title="Fichier à envoyer au téléphone")
        d.open(self.win, None, lambda dd, res: (lambda g: S.en_fond(S.sh, lambda r: self.toast("Fichier envoyé au téléphone"), ["kdeconnect-cli", "-d", i, "--share", g.get_path()], 300) if g else None)(self._fin_fichier(dd, res)))
