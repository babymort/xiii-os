# OS XIII — Fichiers : ouvrir, menus du clic droit, copier, renommer, corbeille, étiquettes, recherche.
# Application développée par Matthieu Lamotte.
from .fichiers_commun import *


class Actions:

    # =================================================================== actions
    def ouvrir(self, p):
        if not p: return
        if os.path.isdir(p) and p.rstrip("/").lower().endswith(".app") and os.path.exists(os.path.join(p, "Contents", "Info.plist")): S.detacher(["xiii-mac", p])
        elif os.path.isdir(p): self.aller(p)
        elif p.lower().endswith((".exe", ".msi")): S.detacher(["xiii-windows", p])
        elif p.lower().endswith((".dmg", ".pkg", ".app.zip")): S.detacher(["xiii-mac", p])          # applis Mac
        else: apps.ouvrir_fichier(p)

    def menu_fichiers(self, L):
        try: return grouper(self._menu_fichiers(L), [("app-window", "Ouvrir avec", ("Ouvrir avec ",)), ("send", "Envoyer", ("Envoyer ",)),
            ("wand-sparkles", "Convertir et modifier", ("Convertir", "Redimensionner", "Agrandir par", "Créer un petit film", "Annoter", "Fusionner", "Résumer", "Compresser", "Lire en vignette", "Transcrire", "Séparer")),
            ("ellipsis", "Plus", ("Copier le chemin", "Ouvrir dans le terminal", "Étiquette", "Versions"))])
        except Exception as ex:           # le clic droit ne doit jamais rester sans menu : version réduite + journal
            import traceback
            try:
                os.makedirs(os.path.expanduser("~/.cache/xiii"), exist_ok=True)
                with open(os.path.expanduser("~/.cache/xiii/fichiers.log"), "a") as f: f.write(time.strftime("%F %T ") + repr(L[:3]) + "\n" + traceback.format_exc() + "\n")
            except Exception: pass
            p = L[0] if L else self.dossier
            return [("folder-open", "Ouvrir", lambda: self.ouvrir(p)), None, ("copy", "Copier (Ctrl+C)", lambda: self.memoriser(L, False)),
                    ("scissors", "Couper (Ctrl+X)", lambda: self.memoriser(L, True)), ("trash-2", "Mettre à la corbeille (Suppr)", lambda: self.corbeille(L)),
                    None, ("triangle-alert", "Menu incomplet : %s" % str(ex)[:60], lambda: None)]

    def _menu_fichiers(self, L):
        if not L: return self.menu_dossier()
        p = L[0]; uri = Gio.File.new_for_path(p).get_uri()
        items = [("folder-open", "Ouvrir", lambda: self.ouvrir(p))]
        if os.path.isdir(p): items.append(("plus", "Ouvrir dans un nouvel onglet", lambda: self.nouvel_onglet(p)))
        if os.path.isfile(p):
            items.append(("eye", "Aperçu rapide (Espace)", lambda: S.detacher(["xiii-apercu", p])))
            items.append(("info", "Informations (codec, durée, timecode…)" if medias.est_media(p) or medias.ext(p) in medias.FERMES else "Informations", lambda: self.infos_fichier(p)))
            try:
                for a in Gio.AppInfo.get_recommended_for_type(Gio.content_type_guess(p, None)[0])[:3]:
                    items.append(("app-window", "Ouvrir avec " + a.get_display_name(), lambda a=a: a.launch([Gio.File.new_for_path(p)], None)))
            except Exception: pass
        items += [None, ("scissors", "Couper (Ctrl+X)", lambda: self.memoriser(L, True)), ("copy", "Copier (Ctrl+C)", lambda: self.memoriser(L, False))]
        if self.presse and os.path.isdir(p): items.append(("clipboard-paste", "Coller dans ce dossier", lambda: self.coller(p)))
        if len(L) == 1 and re.search(r"\.(zip|rar|7z|tar|tgz|gz|xz|bz2|zst)$", p, re.I):
            items += [("folder-input", "Extraire…", lambda: S.detacher(["xiii-archives", p]))]
        if len(L) == 1 and re.search(r"deviso.*\.json$", os.path.basename(p), re.I):
            items += [("receipt", "Facturer (FACTURO)", lambda: S.detacher(["xiii-facturo", p]))]
        if len(L) == 1 and p.lower().endswith(".deb"):
            items += [("package", "Installer ce logiciel", lambda: S.detacher(["xiii-paquets", p]))]
        try: e = LEC.etat_cloud(p) if len(L) == 1 else None
        except Exception: e = None
        if e and e[0] == "cloud":
            items += [None, ("download", "Toujours garder sur cet appareil", lambda: self.garder_hors_ligne(e, os.path.isfile(p))),
                      ("hard-drive-download" if os.path.exists("/usr/share/xiii/lucide/hard-drive-download.svg") else "download",
                       "Copier sur cet ordinateur (Téléchargements)", lambda: self.coller_vers(L, GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~")))]
        elif e and e[0] in ("horsligne", "sync") and any(d["distant"] == e[3] for d in e[2].get("hors_ligne", [])):
            items += [None, ("cloud-off" if os.path.exists("/usr/share/xiii/lucide/cloud-off.svg") else "cloud", "Libérer de l'espace (n'est plus synchronisé)", lambda: self.liberer(e))]
        if all(re.search(r"\.(jpe?g|png|webp|tiff?|bmp|heic)$", q, re.I) for q in L):
            items += [("image-down" if os.path.exists("/usr/share/xiii/lucide/image-down.svg") else "image", "Redimensionner %s…" % ("les %d images" % len(L) if len(L) > 1 else "l'image"), lambda: self.redimensionner(L))]
        if all(re.search(r"\.(jpe?g|png|webp|tiff?|bmp|heic|mp4|mov|mkv|webm|avi|m4v|mxf|mts)$", q, re.I) for q in L):
            items += [("image-up" if os.path.exists("/usr/share/xiii/lucide/image-up.svg") else "image", "Agrandir par IA…", lambda: S.detacher(["xiii-agrandir"] + L))]
            if len(L) > 1:
                items += [("clapperboard" if os.path.exists("/usr/share/xiii/lucide/clapperboard.svg") else "video", "Créer un petit film…", lambda: S.detacher(["xiii-film"] + sorted(L)))]
        from . import convertir as CV                                  # Convertir (façon Format Factory)
        fmts = CV.formats_pour(L) if not any(os.path.isdir(q) for q in L) else []
        if fmts:
            pref = {"image": ["jpg", "png", "webp"], "audio": ["mp3", "m4a"], "video": ["mp4", "mp3", "mp4-leger"], "pdf": ["png", "txt"], "document": ["pdf"]}
            cat = CV.categorie(L[0]); rapides = [k for k in pref.get(cat, []) if k in fmts][:2]
            items += [None] + [("repeat", "Convertir en %s" % CV.FORMATS[k][2], lambda k=k: S.detacher(["xiii-convertir", "--vers", k] + L)) for k in rapides]
            items += [("repeat", "Convertir en…", lambda: S.detacher(["xiii-convertir"] + L)), None]
        if len(L) == 1 and p.lower().endswith(".pdf"):           # comme Aperçu (macOS) / Edge (Windows) : surligner, écrire, dessiner, signer, remplir
            items += [("signature" if os.path.exists("/usr/share/xiii/lucide/signature.svg") else "pen-line", "Annoter, remplir ou signer",
                       lambda: S.detacher(["firefox-esr", "--new-window", p] if shutil.which("firefox-esr") else ["xdg-open", p]))]
            items += [("file-pen", "Modifier le texte, les images, les pages (Paperbat)", lambda: S.detacher(["xiii-pack", "paperbat", p]))]
            items += [("pen-tool", "Annoter à main levée (Xournal++)", lambda: S.detacher(["xiii-pack", "xournalpp", p]))]
            items += [("file-stack", "Fusionner, découper, OCR… (Stirling PDF)", lambda: S.detacher(["xiii-pack", "stirling"]))]
        if len(L) == 1 and re.search(r"\.(mp4|mkv|mov|webm|avi|m4v|mxf|mts)$", p, re.I):
            items += [("picture-in-picture", "Lire en vignette flottante", lambda: S.detacher(["xiii-outil", "pip", p]))]
        VID, SON = r"\.(mp4|mkv|mov|webm|avi|m4v|mxf|mts)$", r"\.(wav|mp3|m4a|flac|ogg|opus|aac)$"
        if 2 <= len(L) <= 4 and all(re.search(VID, q, re.I) for q in L): items += [("columns-2", "Comparer côte à côte", lambda: S.detacher(["xiii-rushes", "--comparer"] + L))]
        if all(re.search(VID, q, re.I) or re.search(SON, q, re.I) for q in L): items += [("captions", "Transcrire (texte et sous-titres)", lambda: S.detacher(["xiii-rushes", "--transcrire"] + L)), ("mic-vocal", "Séparer voix et musique…", lambda: S.detacher(["xiii-separer"] + L))]
        if len(L) == 1 and os.path.isfile(p): items += [("history", "Versions du fichier…", lambda: S.detacher(["xiii-versions", p]))]
        if len(L) == 1 and os.path.isdir(p) and os.path.dirname(os.path.realpath(p)) == os.path.realpath(os.path.expanduser("~/XIII")): items += [("archive", "Archiver le projet…", lambda: S.detacher(["xiii-archivage", os.path.basename(p)]))]
        items += [("tag", "Étiquette de couleur…", lambda: self.menu_etiquette(L))]
        if (len(L) == 1 and os.path.isdir(p)) or (len(L) > 1 and all(os.path.isfile(q) for q in L)):
            items += [("text-cursor-input", "Renommer en lot (timecode, bobine, rapports MHL)…", lambda: S.detacher(["xiii-renommer"] + L))]
        items += [("text-cursor-input", "Renommer %d éléments… (F2)" % len(L) if len(L) > 1 else "Renommer (F2)", lambda: self.renommer_lot(L) if len(L) > 1 else self.renommer(p)), ("archive", "Compresser (.zip)", lambda: self.compresser(L)),
                  ("smartphone", "Envoyer à un appareil proche (LocalSend)", lambda: S.detacher(["xiii-envoi"] + L)),
                  ("send", "Envoyer (par lien)", lambda: S.detacher(["xiii-transferts"] + L)), ("folder-input", "Envoyer à DOSSIER XIII", lambda: S.detacher(["xiii-suite", "--dossier"] + L)),
                  None, ("link", "Copier le chemin", lambda: Gdk.Display.get_default().get_clipboard().set_text("\n".join(L))),
                  ("trash-2", "Mettre à la corbeille (Suppr)", lambda: self.corbeille(L)), None,
                  ("square-terminal", "Ouvrir dans le terminal", lambda: S.detacher(["foot", "--app-id=fr.xiii.terminal", "-D", p if os.path.isdir(p) else os.path.dirname(p)])),
                  ("info", "Propriétés", lambda: S.detacher(["dbus-send", "--session", "--dest=org.xfce.FileManager", "--type=method_call", "/org/xfce/FileManager",
                                                            "org.xfce.FileManager.DisplayFileProperties", "string:" + uri, "string:", "string:"]))]
        if len(L) == 1 and L[0].lower().endswith((".pdf", ".docx", ".odt", ".pptx", ".odp", ".txt", ".md", ".srt")):
            items.append(("message-circle-question", "Demander à GUSTAVE", lambda: self.demander_gustave(L[0])))
            items.append(("sparkles", "Résumer avec l'IA", lambda: S.detacher(["xiii-voix", "--resumer", L[0]])))
        return items

    # =================================================================== GUSTAVE : une question sur un document
    def demander_gustave(self, p):
        """Résumer, relever ce qui reste à faire, poser une question. Le document n'est jamais modifié : la réponse se copie ou devient une note à côté."""
        from . import aide
        from .demande import Demande, fenetre
        lu = []                                                      # lu une seule fois, hors de l'écran
        def travail(q, mode, suivre, arret):
            if not lu: lu.append(aide.lire_fichier(p))
            return aide.demander("Fichiers", q, lu[0], "Document : « %s »." % os.path.basename(p), suivre=suivre, arret=arret)
        def garder(t, _m):
            n = aide.a_cote(p)
            try: open(n, "x", encoding="utf-8").write("# %s\n\n%s\n" % (os.path.basename(p), t))
            except OSError as ex: self.etat.set_text(str(ex)); return
            self.recharger(); self.etat.set_text("Gardé dans « %s »" % os.path.basename(n))
        v = boite(True, 12, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16); v.append(label(os.path.basename(p), "page-titre", ellipsize=True))
        d = Demande(travail, garder, aide.FICHIER, source=lambda: lu[0] if lu else "", invite="Par exemple : quel est le montant total ?", mode="lire", second={"lire": ("Garder à côté du document", "garder")}, hauteur=320); v.append(d)
        w = fenetre(self.win, "Demander à GUSTAVE", v, 640, 480); d.e.grab_focus(); return w

    # =================================================================== redimensionner des images (comme PowerToys)
    def redimensionner(self, L):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Redimensionner", default_width=440)
        v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20); d.set_child(v)
        v.append(label("Redimensionner %d image%s" % (len(L), "s" if len(L) > 1 else ""), "page-titre"))
        v.append(label("Des copies sont créées à côté des originales (« nom (1920).jpg ») ; une image plus petite n'est pas agrandie.", "attenue", wrap=True))
        TAILLES = [("Petite — 1280 px de large", 1280), ("Moyenne — 1920 px (HD)", 1920), ("Grande — 2560 px", 2560), ("4K — 3840 px", 3840), ("Vignette — 640 px", 640)]
        dt = Gtk.DropDown.new_from_strings([t for t, _ in TAILLES]); dt.set_selected(1); v.append(dt)
        df = Gtk.DropDown.new_from_strings(["Garder le format", "JPEG", "PNG"]); v.append(df)
        etat = label("", "petit", "attenue", wrap=True); v.append(etat)
        r = boite(False, 8, halign=Gtk.Align.END); v.append(r)
        r.append(bouton("Annuler", None, "fantome", rappel=d.close))
        def go():
            larg = TAILLES[dt.get_selected()][1]; fmt = ["garder", "jpg", "png"][df.get_selected()]
            etat.set_text("Redimensionnement…")
            from .outils import redimensionner
            def fin(res):
                if isinstance(res, Exception): etat.set_text(str(res)); return
                faits, err = res; d.close(); self.recharger()
                self.etat.set_text("%d image(s) redimensionnée(s)%s" % (len(faits), (" · erreurs : " + "; ".join(err)) if err else ""))
            S.en_fond(redimensionner, fin, L, larg, fmt)
        r.append(bouton("Redimensionner", "check", "pilule", rappel=go)); d.present()

    # =================================================================== cloud : hors ligne / libérer de l'espace
    def garder_hors_ligne(self, e, fichier=False):
        _, _, l, dist = e; loc = LEC.dossier_hors_ligne_par_defaut(l, dist)
        LEC.ajouter_hors_ligne(l, dist, loc, fichier); LEC._cache_etat["t"] = 0
        self.etat.set_text("« %s » sera gardé sur cet appareil (%s) : téléchargement en cours…" % (dist or l["nom"], loc.replace(os.path.expanduser("~"), "~")))
        threading.Thread(target=lambda: (LEC.synchroniser_tout(), GLib.idle_add(self.recharger)), daemon=True).start()

    def liberer(self, e):
        _, _, l, dist = e
        def ok():
            LEC.retirer_hors_ligne(l, dist); LEC._cache_etat["t"] = 0; self.recharger()
            self.etat.set_text("« %s » n'est plus synchronisé : les fichiers restent dans le cloud (la copie locale est à supprimer à la main si besoin)." % (dist or l["nom"]))
        confirmer_f(self.win, "Libérer de l'espace ?", "« %s » ne sera plus synchronisé. Les fichiers restent dans le cloud ; la copie sur cet ordinateur n'est plus mise à jour." % (dist or l["nom"]), "Arrêter la synchronisation", ok)

    # =================================================================== volet d'aperçu
    def basculer_apercu(self, on):
        if on: self.rev_apercu.set_visible(True)
        self.rev_apercu.set_reveal_child(on); config.modifier(_histo=False, fichiers_apercu=on)
        if self.b_apercu.get_active() != on: self.b_apercu.set_active(on)
        if on: self.maj_apercu()

    def apercu_bientot(self):
        if not self.rev_apercu.get_reveal_child(): return
        if getattr(self, "_src_ap", 0): GLib.source_remove(self._src_ap)
        def go():
            self._src_ap = 0; self.maj_apercu(); return False
        self._src_ap = GLib.timeout_add(120, go)

    def maj_apercu(self):
        try: self._maj_apercu()
        except Exception as ex:          # un aperçu impossible (fichier du cloud…) ne laisse pas un volet vide
            vider(self.volet_apercu)
            h = boite(False, 6); h.append(label("Aperçu", "gras", hexpand=True)); h.append(bouton(None, "x", "plat", tip="Fermer le volet (Alt + P)", rappel=lambda: self.basculer_apercu(False))); self.volet_apercu.append(h)
            self.volet_apercu.append(label("Aperçu indisponible : %s" % str(ex)[:120], "petit", "attenue", wrap=True))

    def _maj_apercu(self):
        vider(self.volet_apercu)
        h = boite(False, 6); h.append(label("Aperçu", "gras", hexpand=True))
        h.append(bouton(None, "x", "plat", tip="Fermer le volet (Alt + P)", rappel=lambda: self.basculer_apercu(False))); self.volet_apercu.append(h)
        sel = self.selection() if self.vue in ("windows", "galerie") else []
        if len(sel) > 1:
            tot = 0
            for q in sel:
                try: tot += os.path.getsize(q) if os.path.isfile(q) else 0
                except OSError: pass
            self.volet_apercu.append(ico("files" if os.path.exists("/usr/share/xiii/lucide/files.svg") else "copy", 64, "c"))
            self.volet_apercu.append(label("%d éléments sélectionnés" % len(sel), "gras", xalign=0.5))
            self.volet_apercu.append(label("%s (fichiers)" % S.humain(tot), "petit", "attenue", xalign=0.5)); return
        p = sel[0] if sel else self.dossier
        self.volet_apercu.append(self.fiche_apercu(p, depuis_volet=True))

    def menu_etiquette(self, L):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Étiquette", default_width=300)
        v = boite(True, 4, margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        def mettre(c):
            for p in L: ET.poser(p, c)
            d.close(); self.liste_dir.set_file(None); self.recharger(); self.remplir_volet()
        for k, n, hx in ET.COULEURS:
            b = Gtk.Button(); b.add_css_class("ligne"); b.add_css_class("plat"); bx = boite(False, 10); bx.append(pastille_couleur(k, 14)); bx.append(label(n)); b.set_child(bx)
            b.connect("clicked", lambda _b, k=k: mettre(k)); v.append(b)
        v.append(bouton("Retirer l'étiquette", "x", "plat", rappel=lambda: mettre(None)))
        d.set_child(v); d.present()

    def montrer_liste(self, R, titre):
        """Affiche une liste de fichiers venus de n'importe où (recherche, étiquette, dossier intelligent)."""
        st = Gio.ListStore.new(Gio.FileInfo)
        for p in R:
            try: info = Gio.File.new_for_path(p).query_info(ATTR, Gio.FileQueryInfoFlags.NONE, None); info.set_attribute_object("standard::file", Gio.File.new_for_path(p)); st.append(info)
            except GLib.Error: pass
        self.pile.set_visible_child_name("windows")
        tri = Gtk.SortListModel.new(st, self.tri_base.get_sorter()); sel = Gtk.MultiSelection.new(tri)
        self.cv.set_model(sel); self.mod_windows = sel; self.tri = tri; self.vue_avant = self.vue; self.vue = "windows"
        for k, b in self.b_vues.items(): (b.add_css_class if k == "windows" else b.remove_css_class)("actif")
        self.etat.set_text("%d élément(s) · %s" % (len(R), titre))

    def par_etiquette(self, c):
        self.etat.set_text("Recherche des fichiers « %s »…" % ET.NOMS[c])
        S.en_fond(ET.chercher, lambda R: self.montrer_liste(R if isinstance(R, list) else [], "étiquette " + ET.NOMS[c]), c, [os.path.expanduser("~")] + [m.get_root().get_path() for m in Gio.VolumeMonitor.get().get_mounts() if m.get_root() and m.get_root().get_path()])

    def menu_dossier(self):
        L = [("folder-plus", "Nouveau dossier", self.nouveau_dossier), ("file-text", "Nouveau document texte", self.nouveau_texte)]
        if self.presse: L.append(("clipboard-paste", "Coller (Ctrl+V)", lambda: self.coller(self.dossier)))
        L += [None, ("text-cursor-input", "Renommer ce dossier en lot…", lambda: S.detacher(["xiii-renommer", self.dossier])), ("refresh-cw", "Actualiser (F5)", self.recharger), ("square-terminal", "Ouvrir dans le terminal", lambda: S.detacher(["foot", "--app-id=fr.xiii.terminal", "-D", self.dossier])),
              ("share-2", "Partager ce dossier sur le réseau", lambda: S.detacher(["xiii-transferts", "--local", self.dossier]))]
        return L

    def menu_plus(self):
        v = self.cfg.get("fichiers_verifier", True)
        return [(("eye-off" if self.cachés else "eye"), "Masquer les fichiers cachés" if self.cachés else "Afficher les fichiers cachés (Ctrl+H)", self.basculer_caches),
                ("shield-check" if v else "shield", ("✓ " if v else "") + "Vérifier chaque copie (xxHash, plus sûr pour les rushes)",
                 lambda: (config.modifier(fichiers_verifier=not v), self.cfg.__setitem__("fichiers_verifier", not v))),
                ("columns-2", "Double volet (F3)", self.basculer_double),
                ("hard-drive", "Lecteurs réseau et cloud", lambda: S.detacher("xiii-lecteurs")), ("send", "Envoyer par lien", lambda: S.detacher("xiii-transferts")),
                ("folder", "Ouvrir dans Thunar", lambda: S.detacher(["thunar", self.dossier]))]

    def basculer_caches(self):
        self.cachés = not self.cachés; self.filtre.changed(Gtk.FilterChange.DIFFERENT); self.recharger()

    def memoriser(self, L, couper):
        self.presse = list(L); self.couper = couper
        uris = [Gio.File.new_for_path(p).get_uri() for p in L]
        g = (("cut" if couper else "copy") + "\n" + "\n".join(uris)).encode()
        Gdk.Display.get_default().get_clipboard().set_content(Gdk.ContentProvider.new_union([
            Gdk.ContentProvider.new_for_bytes("x-special/gnome-copied-files", GLib.Bytes.new(g)),
            Gdk.ContentProvider.new_for_bytes("text/uri-list", GLib.Bytes.new(("\r\n".join(uris) + "\r\n").encode()))]))
        self.etat.set_text("%d élément(s) %s" % (len(L), "coupé(s)" if couper else "copié(s)"))

    def coller(self, dest):
        if self.presse: self.coller_vers(self.presse, dest, self.couper)
        if self.couper: self.presse = None

    def coller_vers(self, L, dest, deplacer=False):
        L = [p for p in L if p and os.path.exists(p) and not (deplacer and os.path.realpath(os.path.dirname(p.rstrip("/"))) == os.path.realpath(dest))]
        L = [p for p in L if not (os.path.isdir(p) and os.path.realpath(dest).startswith(os.path.realpath(p) + "/"))]   # pas un dossier dans lui-même
        if not L: return
        self.file.ajouter(copie.Tache(L, dest, deplacer, verifier=self.cfg.get("fichiers_verifier", True)))

    def maj_copies(self, fini=None):
        """Panneau des copies en cours : progression, vitesse, temps restant, pause / reprise / annulation."""
        vider(self.zone_copies)
        actives = [t for t in self.file.taches if t.etat not in ("terminée", "annulée") or t is fini or getattr(t, "_vu", 0) > time.time()]
        self.zone_copies.set_visible(bool(actives))
        for t in actives:
            if t is fini: t._vu = time.time() + 8
            r = boite(True, 3, "carte", margin_top=4)
            h = boite(False, 8); h.append(ico("copy" if not t.deplacer else "move", 16, "c")); h.append(label(t.titre, "gras", hexpand=True, ellipsize=True))
            if t.etat in ("copie", "vérification", "attente", "préparation"):
                h.append(bouton(None, "play" if t.pause else "pause", "plat", taille=14, tip="Reprendre" if t.pause else "Pause", rappel=lambda t=t: (setattr(t, "pause", not t.pause), self.maj_copies())))
                h.append(bouton(None, "x", "plat", taille=14, tip="Annuler", rappel=lambda t=t: (setattr(t, "annule", True), setattr(t, "pause", False))))
            elif t.erreurs:
                h.append(bouton("Détails", None, "fantome", taille=13, rappel=lambda t=t: self.erreurs_copie(t)))
            r.append(h)
            pb = Gtk.ProgressBar(fraction=min(1, t.fait / t.total) if t.total else 0); pb.add_css_class("indic-barre")
            if t.erreurs: pb.add_css_class("plein")
            r.append(pb); r.append(label(t.texte(S.humain), "petit", "attenue", ellipsize=True)); self.zone_copies.append(r)
        if fini is not None:
            self.recharger()
            if fini.etat in ("terminée", "erreurs"):
                corps = fini.texte(S.humain) + ((" · " + fini.erreurs[0][1]) if fini.erreurs else "")
                if fini.erreurs: journal("copie : %s → %s : %s" % (fini.erreurs[0][0], fini.dest, fini.erreurs[0][1]))
                S.detacher(["notify-send", "-a", "Fichiers", "-i", "dialog-error" if fini.erreurs else "folder", "-h", "string:sound-name:" + ("dialog-error" if fini.erreurs else "complete"),
                            fini.titre + (" : erreurs" if fini.erreurs else " : terminé"), corps])
        if actives and not self._src_copies:
            self._src_copies = GLib.timeout_add(500, self._tic_copies)
        return False

    def _tic_copies(self):
        if not any(t.etat in ("copie", "vérification", "préparation", "attente") for t in self.file.taches) and not any(getattr(t, "_vu", 0) > time.time() for t in self.file.taches):
            self._src_copies = 0; self.maj_copies(); return False
        self.maj_copies(); return True

    def erreurs_copie(self, t):
        d = Gtk.Window(transient_for=self.win, title="Erreurs de copie", default_width=640, default_height=400)
        v = boite(True, 6, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16)
        v.append(label("%d fichier(s) en erreur" % len(t.erreurs), "page-titre"))
        lst = boite(True, 4)
        for p, e in t.erreurs[:300]: lst.append(label("%s — %s" % (p, e), "petit", wrap=True, selectable=True))
        v.append(defilant(lst, 300)); d.set_child(v); d.present()

    def renommer(self, p):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Renommer", default_width=420)
        v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20)
        v.append(label("Renommer", "page-titre")); e = Gtk.Entry(text=os.path.basename(p)); v.append(e)
        def ok(*_):
            n = e.get_text().strip()
            if n and "/" not in n and n != os.path.basename(p):
                try: os.rename(p, os.path.join(os.path.dirname(p), n))
                except OSError as ex: self.etat.set_text(str(ex))
            d.close(); self.recharger()
        e.connect("activate", ok)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Renommer", None, "pilule", rappel=ok)); v.append(r)
        d.set_child(v); d.present()
        n, ext = os.path.splitext(os.path.basename(p)); GLib.idle_add(lambda: (e.grab_focus(), e.select_region(0, len(n) if os.path.isfile(p) else -1), False)[2])

    def renommer_lot(self, L):
        """Renommer plusieurs fichiers d'un coup : modèle numéroté, remplacer, casse, date ; aperçu avant de valider."""
        L = sorted(L, key=lambda p: os.path.basename(p).lower())
        d = Gtk.Window(transient_for=self.win, modal=True, title="Renommer %d éléments" % len(L), default_width=720, default_height=560)
        v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16)
        v.append(label("Renommer %d éléments" % len(L), "page-titre"))
        g = Gtk.Grid(column_spacing=10, row_spacing=8); v.append(g)
        mode = Gtk.DropDown(model=Gtk.StringList.new(["Nouveau nom numéroté", "Remplacer du texte", "Ajouter au début / à la fin", "Majuscules / minuscules", "Demander à GUSTAVE"]))
        g.attach(label("Méthode", xalign=1), 0, 0, 1, 1); g.attach(mode, 1, 0, 3, 1)
        e1 = Gtk.Entry(hexpand=True); e2 = Gtk.Entry(hexpand=True); l1 = label("", xalign=1); l2 = label("", xalign=1)
        num = Gtk.SpinButton.new_with_range(0, 99999, 1); num.set_value(1); chiffres = Gtk.SpinButton.new_with_range(1, 6, 1); chiffres.set_value(3)
        cas = Gtk.DropDown(model=Gtk.StringList.new(["minuscules", "MAJUSCULES", "Première Lettre En Majuscule"]))
        date = Gtk.CheckButton(label="Ajouter la date du fichier (AAAA-MM-JJ_)")
        g.attach(l1, 0, 1, 1, 1); g.attach(e1, 1, 1, 3, 1); g.attach(l2, 0, 2, 1, 1); g.attach(e2, 1, 2, 3, 1)
        ln = label("Commencer à", xalign=1); lc = label("Chiffres", xalign=1)
        g.attach(ln, 0, 3, 1, 1); g.attach(num, 1, 3, 1, 1); g.attach(lc, 2, 3, 1, 1); g.attach(chiffres, 3, 3, 1, 1)
        g.attach(cas, 1, 4, 3, 1); g.attach(date, 1, 5, 3, 1)
        ia = {"noms": None, "n": 0}; b_ia = bouton("Proposer", None, "fantome", rappel=lambda: proposer()); g.attach(b_ia, 1, 6, 1, 1)
        ap = boite(True, 2); v.append(label("Aperçu", "section")); v.append(defilant(ap, 260))
        msg = label("", "attenue", "petit"); v.append(msg)
        def proposer():
            from . import aide
            q = e1.get_text().strip()
            if not q: e1.grab_focus(); return
            ia["n"] += 1; n = ia["n"]; b_ia.set_sensitive(False); msg.set_text("GUSTAVE cherche des noms…")
            def fini(r):
                if n != ia["n"]: return
                b_ia.set_sensitive(True); ia["noms"] = None if isinstance(r, Exception) else [x for _p, x in r]; maj()
                if isinstance(r, Exception): msg.set_text(str(r) if isinstance(r, aide.Pas) else "GUSTAVE ne répond pas.")
            S.en_fond(lambda: aide.noms(L, q), fini)
        def nouveaux():
            m = mode.get_selected(); out = []
            if m == 4: return list(ia["noms"] or [os.path.basename(p.rstrip("/")) for p in L])
            for i, p in enumerate(L):
                b = os.path.basename(p.rstrip("/")); n, x = os.path.splitext(b) if os.path.isfile(p) else (b, "")
                if m == 0: n = (e1.get_text() or "Fichier") + "_" + str(int(num.get_value()) + i).zfill(int(chiffres.get_value()))
                elif m == 1: n = n.replace(e1.get_text(), e2.get_text()) if e1.get_text() else n
                elif m == 2: n = e1.get_text() + n + e2.get_text()
                else: n = [n.lower(), n.upper(), n.title()][cas.get_selected()]
                if date.get_active():
                    try: n = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d_") + n
                    except OSError: pass
                out.append(n + (x.lower() if m == 3 and cas.get_selected() == 0 else x))
            return out
        def maj(*_):
            m = mode.get_selected()
            l1.set_text(["Nom", "Chercher", "Au début", "", "Demande"][m]); l2.set_text(["", "Remplacer par", "À la fin", "", ""][m]); e1.set_placeholder_text("Par exemple : date, puis lieu, sans majuscules" if m == 4 else ""); b_ia.set_visible(m == 4); date.set_visible(m != 4)
            for w, vis in ((l1, m != 3), (e1, m != 3), (l2, m in (1, 2)), (e2, m in (1, 2)), (ln, m == 0), (num, m == 0), (lc, m == 0), (chiffres, m == 0), (cas, m == 3)): w.set_visible(vis)
            vider(ap); N = nouveaux(); doublons = len(set(N)) != len(N)
            for p, n in list(zip(L, N))[:200]:
                r = boite(False, 8); r.append(label(os.path.basename(p), "attenue", ellipsize=True, hexpand=True)); r.append(ico("arrow-right", 12, "d")); r.append(label(n, "gras", ellipsize=True, hexpand=True)); ap.append(r)
            msg.set_text("Deux fichiers auraient le même nom : modifiez le modèle." if doublons else ""); ok_b.set_sensitive(not doublons and (m != 4 or bool(ia["noms"])))
        def appliquer():
            N = nouveaux(); fait = 0; tmp = []
            for p in L:                                  # deux temps : évite les collisions (a→b, b→a)
                t = os.path.join(os.path.dirname(p), ".xiii-ren-%d-%s" % (os.getpid(), os.path.basename(p))); os.rename(p, t); tmp.append(t)
            for t, n, p in zip(tmp, N, L):
                c = os.path.join(os.path.dirname(t), n)
                if os.path.exists(c): c = os.path.join(os.path.dirname(t), os.path.basename(p))
                try: os.rename(t, c); fait += 1
                except OSError as ex: self.etat.set_text(str(ex))
            d.close(); self.recharger(); self.etat.set_text("%d élément(s) renommé(s)" % fait)
        for w in (e1, e2): w.connect("changed", maj)
        for w in (num, chiffres): w.connect("value-changed", maj)
        mode.connect("notify::selected", lambda *_: e1.set_text("") if mode.get_selected() == 4 else None)
        for w in (mode, cas): w.connect("notify::selected", maj)
        date.connect("toggled", maj)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Annuler", None, "fantome", rappel=d.close)); ok_b = bouton("Renommer", None, "pilule", rappel=appliquer); r.append(ok_b); v.append(r)
        e1.set_text(os.path.splitext(os.path.basename(L[0]))[0].rstrip("0123456789_- ") or "Fichier")
        d.set_child(v); maj(); d.present()

    def corbeille(self, L):
        for p in L:
            try: Gio.File.new_for_path(p).trash(None)
            except GLib.Error as ex: self.etat.set_text(ex.message)
        self.recharger()

    def compresser(self, L):
        base = os.path.join(os.path.dirname(L[0]), os.path.basename(L[0].rstrip("/")) if len(L) == 1 else "Archive")
        S.en_fond(lambda: subprocess.run(["zip", "-qr", base + ".zip"] + ["./" + os.path.basename(x) for x in L], cwd=os.path.dirname(L[0])), lambda r: self.recharger())

    def nouveau_dossier(self):
        k = 1; d = os.path.join(self.dossier, "Nouveau dossier")
        while os.path.exists(d): k += 1; d = os.path.join(self.dossier, "Nouveau dossier %d" % k)
        try: os.makedirs(d); self.recharger(); GLib.timeout_add(300, lambda: (self.renommer(d), False)[1])
        except OSError as e: self.etat.set_text(str(e))

    def nouveau_texte(self):
        k = 1; f = os.path.join(self.dossier, "Nouveau document.txt")
        while os.path.exists(f): k += 1; f = os.path.join(self.dossier, "Nouveau document %d.txt" % k)
        open(f, "w").close(); self.recharger()

    def chercher(self):
        q = self.recherche.get_text().strip().lower()
        if not q: self.recharger(); return
        contenu = self.b_contenu.get_active()
        self.etat.set_text("Recherche de « %s »%s…" % (q, " dans le contenu des fichiers" if contenu else "")); base = self.dossier
        TEXTE = (".txt", ".md", ".csv", ".srt", ".vtt", ".edl", ".xml", ".fcpxml", ".json", ".html", ".log", ".ale", ".rtf", ".tex", ".ini", ".yml", ".yaml", ".py", ".sh")
        def dans(p):
            e = os.path.splitext(p)[1].lower()
            try:
                if e in TEXTE:
                    if os.path.getsize(p) > 20e6: return False
                    with open(p, errors="ignore") as f: return q in f.read().lower()
                if e == ".pdf":
                    return q in subprocess.run(["pdftotext", "-q", p, "-"], capture_output=True, text=True, timeout=20).stdout.lower()
                if e in (".docx", ".odt", ".xlsx", ".ods", ".pptx", ".odp"):
                    import zipfile
                    with zipfile.ZipFile(p) as z:
                        return any(q in re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "ignore")).lower() for n in z.namelist()
                                   if n.endswith(".xml") and ("word/document" in n or n == "content.xml" or "sharedStrings" in n or "slides/slide" in n))
            except Exception: return False
            return False
        def tache():
            R = []; t0 = time.time()
            for r, ds, fs in os.walk(base):
                ds[:] = [d for d in ds if self.cachés or not d.startswith(".")]
                for x in ds + fs:
                    p = os.path.join(r, x)
                    if q in x.lower() or (contenu and x in fs and dans(p)): R.append(p)
                if len(R) > 500 or time.time() - t0 > 60: break
            return R
        S.en_fond(tache, lambda R: None if isinstance(R, Exception) else self.montrer_liste(R, "« %s »%s dans %s" % (q, " (noms et contenu)" if contenu else "", base)))

    # =================================================================== corbeille
    def vue_corbeille(self):
        x = self.pile.get_child_by_name("corbeille")
        if x: self.pile.remove(x)
        v = boite(True, 8, margin_start=16, margin_end=16, margin_top=12, margin_bottom=12)
        h = boite(False, 8); h.append(ico("trash-2", 24, "c")); h.append(label("Corbeille", "page-titre", hexpand=True))
        jours = int(self.cfg.get("corbeille_jours", 30))
        h.append(label("Vider automatiquement après", "petit", "attenue"))
        h.append(deroulant_simple([("0", "jamais"), ("7", "7 jours"), ("30", "30 jours"), ("90", "90 jours")], str(jours), lambda val: (config.modifier(corbeille_jours=int(val)), setattr(self, "cfg", config.charger()))))
        h.append(bouton("Vider la corbeille", "trash-2", "fantome", rappel=lambda: self.vider_corbeille())); v.append(h)
        lst = boite(True, 4); v.append(defilant(lst)); lst.get_parent().get_parent().set_vexpand(True)
        L = CB.elements()
        if not L: lst.append(etat_vide("trash-2", "La corbeille est vide", "Les fichiers supprimés attendent ici avant de disparaître pour de bon."))
        for e in L[:500]:
            r = boite(False, 10, "reglage")
            r.append(gicon_image(apps.icone_fichier(e["fichier"]), 22))
            col = boite(True, 0, hexpand=True); col.append(label(e["nom"], "gras", ellipsize=True))
            col.append(label("Supprimé le %s · venait de %s%s" % (e["date"].strftime("%d/%m/%Y à %H:%M"), os.path.dirname(e["origine"]).replace(os.path.expanduser("~"), "~") or "?",
                                                                     "" if e["disque"] == "Ordinateur" else " · disque " + e["disque"]), "petit", "attenue", ellipsize=True)); r.append(col)
            def rest(e=e):
                try: d = CB.restaurer(e); self.etat.set_text("Restauré : " + d)
                except OSError as ex: self.etat.set_text(str(ex))
                self.vue_corbeille()
            def supp(e=e):
                confirmer_f(self.win, "Supprimer définitivement « %s » ?" % e["nom"], "Impossible à annuler.", "Supprimer", lambda: (CB.supprimer(e), self.vue_corbeille()))
            r.append(bouton("Restaurer", "rotate-ccw", "fantome", taille=13, rappel=rest)); r.append(bouton(None, "x", "plat", taille=14, tip="Supprimer définitivement", rappel=supp))
            lst.append(r)
        self.pile.add_named(v, "corbeille"); self.pile.set_visible_child_name("corbeille")
        S.en_fond(lambda: sum(CB.taille(e) for e in L), lambda t: self.etat.set_text("%d élément(s) à la corbeille · %s" % (len(L), S.humain(t) if isinstance(t, int) else "")))

    def vider_corbeille(self):
        L = CB.elements()
        if not L: return
        confirmer_f(self.win, "Vider la corbeille ?", "%d élément(s) seront supprimés définitivement (toutes les corbeilles, clés et disques compris)." % len(L), "Vider",
                    lambda: S.en_fond(lambda: [CB.supprimer(e) for e in L], lambda r: self.vue_corbeille()))

    # =================================================================== dossiers intelligents
    INTELLIGENTS = [("folder-kanban", "Récents du projet", "projet"), ("film", "Rushes de la semaine", "videos7"), ("hard-drive", "Gros fichiers (plus de 1 Go)", "gros"), ("clock", "Modifiés aujourd'hui", "jour")]
    def intelligent(self, k):
        racines = [os.path.expanduser("~")] + [m.get_root().get_path() for m in Gio.VolumeMonitor.get().get_mounts() if m.get_root() and m.get_root().get_path() and m.get_root().get_path().startswith(("/media", "/run/media", "/mnt"))]
        maintenant = time.time(); titre = dict((c, t) for _, t, c in self.INTELLIGENTS)[k]
        if k == "projet":
            pj = self.cfg.get("projet_actif")
            if not pj: self.etat.set_text("Aucun projet actif : choisissez-en un en haut à gauche de l'écran."); return
            racines = [os.path.expanduser("~/XIII/" + pj)]; titre = "Récents du projet " + pj
        self.etat.set_text(titre + " : recherche…")
        def tache():
            R = []
            for base in racines:
                for r, ds, fs in os.walk(base):
                    ds[:] = [d for d in ds if not d.startswith(".") and d not in ("node_modules", "__pycache__", "Trash")]
                    for x in fs:
                        p = os.path.join(r, x)
                        try: st = os.stat(p)
                        except OSError: continue
                        if k == "videos7" and medias.ext(p) in medias.VIDEO + tuple(medias.FERMES) and maintenant - st.st_mtime < 7 * 86400: R.append(p)
                        elif k == "gros" and st.st_size > 1e9: R.append(p)
                        elif k == "projet" and maintenant - st.st_mtime < 14 * 86400: R.append(p)
                        elif k == "jour" and maintenant - st.st_mtime < 86400 and not r.startswith(os.path.expanduser("~/.")): R.append(p)
                    if len(R) > 800: return R
            return R
        S.en_fond(tache, lambda R: self.montrer_liste(R if isinstance(R, list) else [], titre))

    def recherche_filtree(self, texte, typ=None, jours=0):
        """Recherche par nom, type et ancienneté (projet actif d'abord, puis dossier personnel et disques)."""
        racines = [os.path.expanduser("~")] + [m.get_root().get_path() for m in Gio.VolumeMonitor.get().get_mounts() if m.get_root() and m.get_root().get_path() and m.get_root().get_path().startswith(("/media", "/run/media", "/mnt"))]
        mots = [m for m in sans_accents(texte.lower()).split() if len(m) > 1]; lim = time.time() - jours * 86400 if jours else 0
        EXT = {"video": medias.VIDEO + tuple(medias.FERMES), "image": (".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".dng"),
               "audio": (".wav", ".mp3", ".flac", ".aac", ".m4a", ".ogg", ".bwf"), "pdf": (".pdf",), "doc": (".pdf", ".docx", ".doc", ".odt", ".xlsx", ".ods", ".txt", ".md", ".pptx")}.get(typ)
        titre = "Recherche : " + " ".join(x for x in (texte, {"video": "vidéos", "image": "photos", "audio": "sons", "pdf": "PDF", "doc": "documents"}.get(typ, ""), ("%d derniers jours" % jours) if jours else "") if x)
        self.etat.set_text(titre + "…")
        def tache():
            R = []
            for base in racines:
                for r, ds, fs in os.walk(base):
                    ds[:] = [d for d in ds if not d.startswith(".") and d not in ("node_modules", "__pycache__", "Trash")]
                    for x in fs:
                        if EXT and not x.lower().endswith(EXT): continue
                        nx = sans_accents(x.lower())
                        if mots and not all(m in nx or m in sans_accents(r.lower()) for m in mots): continue
                        p = os.path.join(r, x)
                        if lim:
                            try:
                                if os.stat(p).st_mtime < lim: continue
                            except OSError: continue
                        R.append(p)
                    if len(R) > 800: return R
            return R
        S.en_fond(tache, lambda R: self.montrer_liste(R if isinstance(R, list) else [], titre))
