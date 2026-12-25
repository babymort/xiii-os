# OS XIII — Paramètres : jeux, IA et GUSTAVE, Suite XIII, NDI, acquisition, projet, météo.
# Application développée par Matthieu Lamotte.
from .parametres_commun import *

class PagesSuite:
    def p_jeux(self, c, cle):
        from . import jeux
        self.bloc_console(c)
        vp, ram, vk = jeux.vieux_pc()
        h = boite(False, 16, "hero"); h.append(ico("gamepad-2", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
        v.append(label("Steam + Proton", "hero-grand"))
        v.append(label(("Steam installé" + (" · Proton activé pour tous les jeux" if jeux.proton_actif() else " · Proton pas encore activé")) if jeux.steam_installe() else "Steam non installé", "attenue"))
        h.append(v)
        h.append(bouton("Lancer Steam", None, "pilule", rappel=lambda: S.detacher("steam"))); c.append(h)
        c.append(groupe_titre("Proton (jeux Windows)"))
        def proton():
            ok, m = jeux.activer_proton(); self.toast(m); self.aller("jeux", False)
        c.append(reglage("zap", "Proton pour tous les jeux Windows", "Proton Experimental par défaut (Steam doit être fermé ; à faire après la première connexion)",
                         droite=label("Activé ✓", "accent") if jeux.proton_actif() else bouton("Activer", None, "fantome", rappel=proton)))
        c.append(groupe_titre("Mode console"))
        c.append(reglage("monitor-play" if os.path.exists(theme.LUCIDE + "/monitor-play.svg") else "monitor", "Steam en plein écran (Big Picture)", "Pour jouer à la manette sur la télé",
                         droite=bouton("Lancer", None, "fantome", rappel=lambda: S.detacher(["steam", "-gamepadui"]))))
        c.append(reglage("gamepad-2", "Lancer le mode console avec le profil Jeu", "", droite=interrupteur(self.cfg.get("jeu_console", False), lambda on: self.regler(jeu_console=on))))
        c.append(reglage("clapperboard", "Profil Jeu", "Performances max, silence, pas de veille", clic=lambda: self.aller("profils")))
        c.append(groupe_titre("Performances"))
        c.append(reglage("gauge", "GameMode", "Optimise le processeur pendant le jeu (automatique avec Steam : gamemoderun %command%)",
                         droite=label("Installé ✓" if jeux.gamemode_ok() else "Absent", "accent" if jeux.gamemode_ok() else "attenue")))
        c.append(reglage("activity", "Compteur d'images (MangoHud)", "IPS, températures, mémoire — appliqué à la prochaine connexion",
                         droite=interrupteur(self.cfg.get("mangohud", False), lambda on: (self.regler(mangohud=on), jeux.mangohud(on, self.cfg.get("jeu_30ips"))))))
        c.append(reglage("timer", "Limiter à 30 images/s", "Plus stable et plus frais sur un vieux PC",
                         droite=interrupteur(self.cfg.get("jeu_30ips", False), lambda on: (self.regler(jeu_30ips=on, mangohud=True if on else self.cfg.get("mangohud")), jeux.mangohud(True if on else self.cfg.get("mangohud"), on)))))
        if vp:
            c.append(info("Profil vieux PC : %.1f Go de mémoire%s. Conseils : limiter à 30 i/s, jouer en 720p, préférer Proton 8 si un jeu plante au lancement (Propriétés du jeu › Compatibilité)."
                          % (ram, "" if vk else ", pas de Vulkan (jeux Windows en mode compatibilité, plus lent)")))
        c.append(info("Les jeux protégés par certains anti-triche (Valorant, Fortnite…) ne fonctionnent pas sous Linux. Vérifiez la compatibilité d'un jeu sur protondb.com."))

    def p_claude(self, c, cle):
        from . import claude as CL, gustave as G
        demo = S.DEMO
        e = G.lire_etat()
        c.append(reglage("sparkles", "GUSTAVE", ("Prêt : " + e.get("nom", "")) if e.get("etape") == "pret" else "IA locale qui agit sur ce PC, dans le volet IA (Super + J)", clic=lambda: self.aller("gustave")))
        c.append(reglage("code-xml", "Assistants pour le code", "GUSTAVE, Claude, ChatGPT, Gemini ou OpenJarvis dans l'Atelier de code", clic=lambda: self.aller("iacode")))
        c.append(groupe_titre("Claude"))
        vd = "5.11492.5" if demo else CL.version_paquet("claude-desktop")
        vc = "2.1.311" if demo else (CL.version_code() if CL.code_installe() else None)
        h = boite(False, 16, "hero"); h.append(gicon_image(Gio.ThemedIcon.new("claude-desktop"), 48) if (vd or demo) else ico("sparkles", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
        v.append(label("Claude", "hero-grand"))
        v.append(label(" · ".join(x for x in (("Claude Desktop " + vd) if vd else "Claude Desktop non installé", ("Claude Code " + vc) if vc else "Claude Code non installé") if x), "attenue"))
        h.append(v)
        if vd: h.append(bouton("Ouvrir Claude", None, "pilule", rappel=lambda: CL.ouvrir()))
        else:
            def installer():
                S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", "apt-get update && apt-get install -y --no-install-recommends claude-desktop claude-code " + ("qemu-system-x86 ovmf virtiofsd" if os.uname().machine == "x86_64" else "")]).returncode,
                          lambda r: (self.toast("Claude installé" if r == 0 else "Installation impossible (connexion Internet ?)"), self.aller("claude", False)))
                self.toast("Installation de Claude…")
            h.append(bouton("Installer", None, "pilule", rappel=installer))
        c.append(h)

        c.append(groupe_titre("Outils XIII dans les IA"))
        c.append(reglage("plug", "Brancher les outils XIII à toutes les IA installées", "Claude Desktop, Claude Code, Gemini CLI, Codex (ChatGPT) : PC, projet, Suite XIII, Design XIII",
                         droite=bouton("Brancher", None, "fantome", rappel=lambda: S.en_fond(lambda: __import__("xiii.ia_liens", fromlist=["x"]).resume(__import__("xiii.ia_liens", fromlist=["x"]).brancher()), lambda r: self.toast(str(r))))))
        c.append(groupe_titre("Claude Desktop"))
        c.append(reglage("message-square", "Nouvelle conversation", "Discuter, joindre des fichiers, créer des documents — raccourci Super+C",
                         clic=lambda: CL.ouvrir("claude://claude.ai/new?surface=chat&source=desktop_action")))
        c.append(reglage("code-xml", "Nouvelle session Claude Code dans l'app", "Sessions en parallèle, revue des modifications, terminal et aperçu intégrés",
                         clic=lambda: CL.ouvrir("claude://code/new?source=desktop_action")))
        c.append(reglage("bot", "Cowork", "Confiez une tâche longue : Claude travaille dans une machine virtuelle sécurisée", clic=lambda: CL.ouvrir()))

        c.append(groupe_titre("Claude Code"))
        pj = self.cfg.get("projet_actif")
        c.append(reglage("square-terminal", "Ouvrir Claude Code" + (" dans « %s »" % pj if pj else ""),
                         ("Dans le dossier du projet XIII actif" if pj else "Dans votre dossier personnel") + " — raccourci Super+Maj+C", clic=lambda: CL.code_dans()))
        def dossier():
            d = Gtk.FileDialog(title="Ouvrir Claude Code dans…")
            d.select_folder(self.win, None, lambda dlg, res: (lambda f: f and CL.code_dans(f.get_path()))(self._fichier_ou_rien(dlg.select_folder_finish, res)))
        c.append(reglage("folder-open", "Ouvrir Claude Code dans un dossier…", "Aussi en clic droit sur un dossier dans Fichiers", clic=dossier))
        c.append(reglage("user-round-key", "Compte", "Connecté" if (demo or CL.connecte_code()) else "La connexion est proposée au premier lancement (abonnement Pro ou Max, ou clé API)",
                         droite=label("✓", "accent") if (demo or CL.connecte_code()) else None))

        c.append(groupe_titre("Relier OS XIII à Claude"))
        c.append(info("Claude peut alors voir l'état de l'ordinateur et votre écran, lire le projet XIII actif et les fichiers de la Suite XIII (fiche projet, conducteur, plan de travail), "
                      "appliquer un profil de travail, changer le thème, ouvrir une application, un dossier ou une page des Paramètres, et vous envoyer une notification. "
                      "Claude demande votre accord avant chaque action."))
        c.append(reglage("plug-zap", "Dans Claude Desktop", "Pris en compte au prochain lancement de Claude",
                         droite=interrupteur(demo or CL.mcp_desktop(), lambda on: (CL.regler_mcp_desktop(on), self.toast("Relancez Claude pour appliquer")))))
        def code_mcp(on):
            S.en_fond(CL.regler_mcp_code, lambda ok: self.toast(("OS XIII relié à Claude Code" if on else "Lien retiré") if ok else "Claude Code est absent"), on)
        c.append(reglage("plug", "Dans Claude Code", "Outils « os-xiii » disponibles dans toutes vos sessions",
                         droite=interrupteur(demo or CL.mcp_code(), code_mcp)))

        c.append(groupe_titre("Cowork sur ce PC"))
        conds = [(t, True, a) for t, _, a in CL.cowork()] if demo else CL.cowork()
        for t, ok, conseil in conds:
            c.append(reglage("circle-check" if ok else "circle-x", t, None if ok else conseil, droite=label("OK" if ok else "À régler", "accent" if ok else "attenue")))
        if not all(ok for _, ok, _ in conds[2:]):
            c.append(reglage("wrench", "Réparer Cowork", "Active la virtualisation et installe QEMU (mot de passe administrateur)",
                             droite=bouton("Réparer", None, "pilule", rappel=lambda: S.en_fond(CL.reparer_cowork, lambda ok: (self.toast("Fermez puis rouvrez la session" if ok else "Réparation annulée"), self.aller("claude", False))))))

        c.append(groupe_titre("Mises à jour"))
        c.append(reglage("refresh-cw", "Claude se met à jour avec OS XIII", "Dépôts officiels d'Anthropic (canal stable), comme le reste du système", clic=lambda: self.aller("maj")))
        c.append(info("Pas encore dans la version Linux de Claude : le contrôle de l'écran (Computer Use) et la dictée vocale. "
                      "La capture d'écran d'OS XIII permet déjà à Claude de voir ce qui est affiché."))

    def _fichier_ou_rien(self, fin, res):
        try: return fin(res)
        except GLib.Error: return None

    def p_gustave(self, c, cle):
        """GUSTAVE : état du moteur local, matériel vu, palier (automatique ou choisi), test."""
        from . import gustave as G
        h = boite(False, 16, "hero"); h.append(ico("sparkles", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("GUSTAVE", "hero-grand"))
        l_etat = label("", "attenue", wrap=True); v.append(l_etat); h.append(v); c.append(h)
        pb = Gtk.ProgressBar(show_text=True, visible=False, margin_top=4); c.append(pb)
        c.append(info("GUSTAVE tourne sur ce PC : vos fichiers et vos conversations n'en sortent pas, sauf si vous choisissez un modèle en ligne dans le chat. Au premier démarrage, l'OS télécharge le moteur (llama.cpp) et un modèle "
                      "adapté à la machine, une seule fois, puis le branche à l'Atelier de code et au chat. Rien à installer."))
        m = G.materiel(); auto = G.PAR_CLE[G.choisir(m)]
        vu = "%.0f Go de mémoire%s%s" % (m["ram"], ", carte graphique %s (%.0f Go)" % (m["gpu"], m["vram"]) if m["vram"] else ", sans carte graphique dédiée",
                                         "" if m["avx2"] else ", processeur sans AVX2")
        c.append(reglage("cpu", "Ce PC", vu))
        r = G.reglage()
        def choisir(k):
            G.regler(palier=k, cerveau="local"); p = G.PAR_CLE.get(k)
            self.toast("%s demande %d Go de mémoire : ce PC en a %.0f, GUSTAVE garde un modèle plus léger" % (p[1], p[5], m["ram"]) if p and not G.tient(p, m)
                       else "%s : GUSTAVE change de modèle%s" % (p[1] if p else "Automatique", " après le téléchargement, l'actuel répond en attendant" if p and not os.path.exists(G.modele_local(p)) else ""))
        def nom_palier(p):
            return "%s · %s%s" % (p[1], G.go(p[4]), " (demande %d Go de mémoire)" % p[5] if not G.tient(p, m) else " (lent ici)" if G.lent(p, m) else "")
        c.append(reglage("brain", "Modèle", "Automatique ici : %s (%s). Le changement se fait tout de suite, sans redémarrer." % (auto[1], G.go(auto[4])),
                         droite=deroulant([("auto", "Automatique")] + [(p[0], nom_palier(p)) for p in G.PALIERS[1:]], r.get("palier", "auto"), choisir, 280)))
        from . import images as IM
        c.append(reglage("image", "Images", "« Dessine-moi… » dans le chat. Automatique ici : %s. Téléchargé à la première image." % IM.MODELES[IM.choisir()][0],
                         droite=deroulant([("auto", "Automatique")] + [(k, "%s · %s" % (v[0], G.go(v[2]))) for k, v in IM.MODELES.items()], r.get("images", "auto"),
                                          lambda k: (G.regler(images=k), self.toast("Images : " + (IM.MODELES[k][0] if k in IM.MODELES else "automatique"))), 280)))
        c.append(reglage("globe", "Recherche sur Internet", "Seule la question part vers les moteurs de recherche, sans compte. La réponse cite ses sources.",
                         droite=deroulant([("auto", "Quand il en a besoin"), ("demande", "Seulement si je le demande"), ("non", "Jamais")], r.get("web", "auto"),
                                          lambda k: (G.regler(web=k), self.toast({"auto": "GUSTAVE cherche quand la réponse change avec le temps", "demande": "GUSTAVE attend que vous disiez « cherche sur Internet »"}.get(k, "GUSTAVE n'ira plus sur Internet"))), 280)))
        def tester():
            self.toast("Question posée à GUSTAVE…")
            S.en_fond(lambda: G.demander("Dis bonjour en une phrase courte."), lambda x: self.toast(("GUSTAVE : " + x.strip()[:80]) if isinstance(x, str) else "GUSTAVE ne répond pas encore : %s" % x))
        c.append(reglage("message-circle", "Essayer", "Une question courte pour vérifier qu'il répond", droite=bouton("Tester", None, "fantome", rappel=tester)))
        self._poste(c)
        from . import moteurs as MOT, page_locale as PL
        spe = [MOT.METIERS[k][0].lower() for k in MOT.melange() if k in MOT.METIERS and MOT.choisi(k)]
        def ouvrir_melange():
            p = PL.port_ouvert()
            if p: PL.fenetre(p, "#melange")
            else: self.toast("GUSTAVE n'est pas encore démarré")
        c.append(reglage("layers", "Mon GUSTAVE", "Un modèle par métier : code, réflexion, écriture, images… et le tout s'emporte sur un autre PC." + (" En place : %s." % ", ".join(spe) if spe else ""), clic=ouvrir_melange))
        c.append(reglage("book-open", "Compétences", "Ce que GUSTAVE sait faire, et les vôtres à ajouter", clic=lambda: self.aller("gustavesait")))
        c.append(reglage("zap", "Grandes IA", "Claude, Gemini et ChatGPT en renfort pour les questions difficiles, avec votre compte", clic=lambda: self.aller("gustaveia")))
        c.append(reglage("smartphone", "Accès à distance", "Lui parler depuis le téléphone ou un autre ordinateur, par une liaison privée", clic=lambda: self.aller("gustavedistance")))
        c.append(reglage("list-checks", "Travaux", "Plusieurs demandes à la suite, avec leur avancement et leur bilan", clic=lambda: self.aller("gustavetravaux")))
        c.append(reglage("alarm-clock", "Tâches programmées", "« Chaque matin à 8 h, résume mes mails et mon agenda »", clic=lambda: self.aller("gustaveprog")))
        c.append(reglage("history", "Journal et droits", "Ce qu'il a fait, annuler, lecture seule, dossiers interdits", clic=lambda: self.aller("gustavejournal")))
        self._memoire(c)
        c.append(groupe_titre("Autres logiciels"))
        from . import pont as PT
        for x in PT.sites():
            c.append(reglage("globe", PT.SITES.get(x["site"], x["site"]), "Peut poser des questions à GUSTAVE, sans toucher à ce PC. Associée le %s." % time.strftime("%d/%m/%Y", time.localtime(x["depuis"])),
                             droite=bouton("Retirer", "x", "fantome", rappel=lambda x=x: (PT.retirer(x["id"]), self.aller("gustave", False)))))
        if not PT.sites(): c.append(reglage("globe", "Suite XIII", "Dans la Suite, ouvrez Connexion IA puis choisissez GUSTAVE : un code s'affichera ici."))
        c.append(reglage("plug", "Adresse et clé", "Adresse compatible OpenAI : %s, modèle « gustave ». La clé protège GUSTAVE des pages web et des autres comptes." % G.API,
                         droite=bouton("Copier la clé", "copy", "fantome", rappel=lambda: (c.get_clipboard().set_text(G.cle()), self.toast("Clé copiée")))))
        def maj():
            if not l_etat.get_mapped() and l_etat.get_root() is None: return False
            e = G.lire_etat(); et = e.get("etape", ""); txt = G.message_etat()
            l_etat.set_text(txt)
            enc = et in ("moteur", "modele") and e.get("total")
            pb.set_visible(bool(enc))
            if enc: pb.set_fraction(min(1, e["fait"] / e["total"])); pb.set_text("%.1f / %.1f Go" % (e["fait"] / 1073741824, e["total"] / 1073741824))
            return True
        maj(); GLib.timeout_add_seconds(2, maj)

    def p_gustavesait(self, c, cle):
        """Les compétences de GUSTAVE (GA1) : voir, allumer, ajouter, écrire, retirer."""
        from . import competences as K
        d = K.dossier(); L = K.toutes(); revenir = lambda: self.aller("gustavesait", False)
        c.append(info("Une compétence est un savoir-faire écrit, que GUSTAVE ressort quand la demande s'y prête. Déposez un fichier .md, un dossier ou un .zip dans Documents › GUSTAVE › Compétences : il s'en sert dès la question suivante. "
                      "Les skills de Claude marchent tels quels."))
        z = boite(False, 8); z.append(bouton("Ouvrir le dossier", "folder", "pilule", rappel=lambda: S.detacher(["xdg-open", d]))); z.append(bouton("Écrire", "pencil", "fantome", rappel=lambda: self._competence(None))); c.append(z)
        def ajouter(v):
            def fini(r): self.toast("Ajoutée : %s" % ", ".join(x["titre"] for x in r[:4]) if isinstance(r, list) else str(r)); revenir()
            if v.strip(): S.en_fond(K.ajouter, fini, v.strip())
        e = Gtk.Entry(placeholder_text="https://github.com/…", width_chars=30); e.connect("activate", lambda w: ajouter(w.get_text()))
        b = boite(False, 8); b.append(e); b.append(bouton("Ajouter", "download", "fantome", rappel=lambda: ajouter(e.get_text()))); c.append(reglage("cloud", "Depuis GitHub", "Un dépôt, un dossier ou un fichier SKILL.md", droite=b))
        from . import trouver_competences as TR
        zt = boite(True, 6)
        def chercher():
            q = et.get_text().strip()
            if not q: et.grab_focus(); return
            vider(zt); zt.append(info("Recherche sur GitHub…"))
            def fini(r):
                vider(zt)
                if isinstance(r, Exception) or not r: zt.append(info(str(r) if isinstance(r, Exception) else "Rien de lisible trouvé. Essayez un autre mot, ou en anglais.")); return
                for x in r: zt.append(reglage("cloud", x["nom"].replace("-", " ").capitalize(), "%s\n%s, %s, mise à jour le %s. %s" % (x["description"][:180], TR.taille(x["octets"]), "licence " + x["licence"] if x["licence"] else "sans licence indiquée", TR.jour(x["date"]), x["avis"]), droite=bouton("Regarder", None, "fantome", rappel=lambda x=x: (self.toast("Contrôle en cours…"), S.en_fond(TR.preparer, lambda y: self.toast(str(y)) if isinstance(y, Exception) else self._trouvee(y), x["id"])))))
            S.en_fond(TR.chercher, fini, q)
        et = Gtk.Entry(placeholder_text="sous-titres, étalonnage DaVinci", width_chars=30); et.connect("activate", lambda _w: chercher()); et.update_property([Gtk.AccessibleProperty.LABEL], ["Compétence à chercher sur Internet"])
        b = boite(False, 8); b.append(et); b.append(bouton("Chercher", "search", "fantome", rappel=chercher)); c.append(reglage("globe", "Chercher sur Internet", "Trois propositions au plus, contrôlées avant d'être installées", droite=b)); c.append(zt)
        def ligne(x):
            def basculer(v):
                try: K.basculer(x["id"], v)
                except ValueError as err: self.toast(str(err)); revenir()
            return reglage("triangle-alert" if x["alerte"] else "book-open", x["titre"], "À relire avant de l'allumer : " + x["alerte"] if x["alerte"] else ("Toujours active. " if x["toujours"] else "") + x["description"], droite=interrupteur(x["actif"], basculer), clic=lambda: self._competence(x))
        for t, o in (("Les vôtres", ("deposee", "apprise")), ("Livrées avec GUSTAVE", ("innee",)), ("Références pour le code, le design et les jeux", ("reference",))):
            G_ = [x for x in L if x["origine"] in o]; c.append(groupe_titre("%s (%d)" % (t, len(G_)) if G_ else t))
            if not G_: c.append(info("Vous n'en avez pas encore ajouté."))
            elif o == ("deposee", "apprise"): [c.append(ligne(x)) for x in G_]
            else:
                x = Gtk.Expander(label="Tout voir"); v = boite(True, 6); x.set_child(v); c.append(x)
                x.connect("notify::expanded", lambda w, _p, v=v, G_=G_: w.get_expanded() and not v.get_first_child() and [v.append(ligne(y)) for y in G_] and None)      # 175 lignes : dessinées seulement si on les demande

    def _trouvee(self, x):
        """Une compétence venue d'Internet, contrôlée, avant de l'installer (GA5)."""
        from . import trouver_competences as TR
        w = Gtk.Window(title=x["nom"].replace("-", " ").capitalize(), default_width=640, default_height=640, transient_for=self.get_root() if hasattr(self, "get_root") else None, modal=True); v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16); w.set_child(v)
        v.append(label("De %s, version %s, %s, %s. Elle restera à cette version." % (x["depot"], x["version"][:7], TR.taille(x["octets"]), "licence " + x["licence"] if x["licence"] else "sans licence indiquée"), "attenue", wrap=True, xalign=0))
        if x["alerte"]: v.append(info("Attention : %s. Installée, elle restera éteinte tant que vous ne l'avez pas relue." % x["alerte"]))
        v.append(label("\n".join("• " + t for t in [x["avis"]] + x["droits"]), wrap=True, xalign=0))
        tv = Gtk.TextView(monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR, editable=False, top_margin=8, bottom_margin=8, left_margin=8, right_margin=8); tv.update_property([Gtk.AccessibleProperty.LABEL], ["Texte de la compétence"]); tv.get_buffer().set_text(x["texte"]); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(tv); v.append(sc)
        q = Gtk.Entry(placeholder_text="Une question pour l'essayer sans l'installer", hexpand=True); q.update_property([Gtk.AccessibleProperty.LABEL], ["Question d'essai"])
        def essayer():
            if not q.get_text().strip(): q.grab_focus(); return
            tv.get_buffer().set_text("Essai en cours…"); S.en_fond(TR.essayer, lambda r: tv.get_buffer().set_text(str(r) if isinstance(r, Exception) else r["reponse"]), x["id"], q.get_text())
        q.connect("activate", lambda _w: essayer()); b = boite(False, 8); b.append(q); b.append(bouton("Essayer", None, "fantome", rappel=essayer)); v.append(b)
        def installer():
            def fini(r):
                if isinstance(r, Exception): return self.toast(str(r))
                self.toast("Installée : %s" % r["titre"]); w.close(); self.aller("gustavesait", False)
            S.en_fond(TR.installer, fini, x["id"])
        b = boite(False, 8, halign=Gtk.Align.END); b.append(bouton("Annuler", None, "fantome", rappel=w.close)); b.append(bouton("Installer", "download", "pilule", rappel=installer)); v.append(b); w.present()

    def _competence(self, x):
        """Lire, modifier ou écrire une compétence."""
        from . import competences as K
        moi = not x or x["origine"] in ("deposee", "apprise"); w = Gtk.Window(title=x["titre"] if x else "Nouvelle compétence", default_width=640, default_height=560, transient_for=self.get_root() if hasattr(self, "get_root") else None, modal=True); v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16); w.set_child(v)
        nom, mots_ = Gtk.Entry(placeholder_text="Nom"), Gtk.Entry(placeholder_text="Mots qui la réveillent, séparés par des virgules")
        if not x: v.append(nom); v.append(mots_)
        elif x["alerte"]: v.append(info("Attention : %s. Lisez-la en entier avant de l'allumer." % x["alerte"]))
        tv = Gtk.TextView(monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR, editable=moi, top_margin=8, bottom_margin=8, left_margin=8, right_margin=8); tv.update_property([Gtk.AccessibleProperty.LABEL], ["Texte de la compétence"])
        tv.get_buffer().set_text((open(x["fichier"], encoding="utf-8", errors="replace").read() if moi else K.contenu(x)) if x else ""); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(tv); v.append(sc); b = boite(False, 8); v.append(b)
        def faire(f, *a, **k):
            try: f(*a, **k)
            except (ValueError, OSError) as e: return self.toast(str(e))
            w.close(); self.aller("gustavesait", False)
        def texte(): t = tv.get_buffer(); return t.get_text(t.get_start_iter(), t.get_end_iter(), False)
        def effacer():
            from . import registre as J
            from .outils_gustave import PAR_NOM
            J.executer(PAR_NOM["mettre_a_la_corbeille"], {"cible": K.racine(x)}, "Mettre à la corbeille la compétence « %s »" % x["titre"])
        if moi: b.append(bouton("Enregistrer", "check", "pilule", rappel=lambda: faire(K.ecrire, nom.get_text() or "Compétence", texte(), declencheurs=mots_.get_text() or nom.get_text(), i=x["id"] if x else None)))
        if x and x["alerte"]: b.append(bouton("Je l'ai lue, l'allumer", None, "fantome", rappel=lambda: faire(lambda: (K.relue(x["id"]), K.basculer(x["id"], True)))))
        elif x: b.append(bouton("Seulement quand elle sert" if x["toujours"] else "Toujours active", None, "fantome", rappel=lambda: faire(K.toujours, x["id"], not x["toujours"])))
        if x and moi: b.append(bouton("Mettre à la corbeille", "trash-2", "fantome", rappel=lambda: faire(effacer)))
        w.present()

    def p_gustaveia(self, c, cle):
        """Claude et Gemini avec l'abonnement de la personne (GC3 à GC6)."""
        from . import renfort as RF
        c.append(info("GUSTAVE répond seul le plus souvent. Pour une question difficile, il peut la confier à Claude, Gemini ou ChatGPT, avec le compte que vous avez déjà : pas de clé, pas de crédits. "
                      "Vous vous connectez sur la page officielle ; GUSTAVE ne voit jamais votre mot de passe."))
        c.append(groupe_titre("Vos comptes"))
        for k, sous in (("claude", "Abonnement Pro ou Max, par Claude Code"), ("gemini", "Abonnement Google AI Pro ou Ultra, par Antigravity"), ("chatgpt", "Compte ChatGPT, même gratuit, par Codex")): self._grande_ia(c, k, sous)
        c.append(groupe_titre("Quand demander"))
        r = RF.reglage()
        def regler(**kv):
            from . import gustave as G
            G.regler(**kv)
        c.append(reglage("zap", "Pour les questions difficiles", "Analyse, stratégie, long texte, ou quand GUSTAVE ne sait pas. « Demande à Claude… » marche toujours.",
                         droite=deroulant([("demande", "Me demander d'abord"), ("auto", "Automatiquement"), ("non", "Seulement si je le dis")], r["mode"],
                                          lambda k: (regler(renfort=k), self.toast({"auto": "GUSTAVE enverra seul les questions difficiles, sauf les personnelles", "demande": "GUSTAVE montrera la question avant de l'envoyer"}.get(k, "GUSTAVE attendra « demande à Claude… »"))), 280)))
        if len(RF.actives()) > 1:
            c.append(reglage("list-checks", "En premier", "L'autre prend le relais quand la limite est atteinte",
                             droite=deroulant([(k, RF.IA[k][0]) for k in RF.IA], r["ia"][0], lambda k: regler(renfort_ia=[k] + [x for x in RF.reglage()["ia"] if x != k]), 280)))
        c.append(reglage("gauge", "Plafond par jour", "Aujourd'hui : %d question%s" % (RF.aujourdhui(), "s" if RF.aujourdhui() > 1 else ""),
                         droite=deroulant([(str(n), "%d questions" % n) for n in (10, 20, 40, 100)] + [("0", "Sans plafond")], str(r["plafond"]), lambda k: regler(renfort_plafond=int(k)), 280)))
        c.append(groupe_titre("Ce qui part"))
        c.append(info("Le texte de la question, et la suite du même échange. Jamais vos fichiers, vos messages, votre agenda ni ce que GUSTAVE a retenu de vous. Une question qui semble personnelle est toujours montrée avant de partir. "
                      "Chaque envoi est noté dans le journal."))
        c.append(info("Vos questions comptent dans les limites de votre abonnement. Si une réponse devait être facturée en plus, GUSTAVE arrête l'échange. Anthropic et Google peuvent garder vos échanges et s'en servir pour s'améliorer : "
                      "cela se règle dans les options de confidentialité de chaque compte."))

    def _grande_ia(self, c, k, sous):
        from . import renfort as RF
        nom = RF.IA[k][0]; z = boite(False, 8, valign=Gtk.Align.CENTER); w = reglage("sparkles", nom, sous, droite=z); c.append(w)
        l = w.get_first_child().get_next_sibling().get_last_child()   # la ligne grise sous le nom : l'état du compte y prend place
        def poser(t, *b):
            l.set_text(t or sous); vider(z)
            for x in b: z.append(x)
        def montrer(e):
            ok, t = e if isinstance(e, tuple) else (False, "État inconnu : %s" % e)
            if not RF.programme(k): poser("", bouton("Installer", "download", "fantome", rappel=poser_programme))
            elif not ok: poser(t if t != "Pas encore connecté" else "", bouton("Se connecter", None, "fantome", rappel=connexion))
            elif k in RF.reglage()["ia"]:
                a = RF.repos(k); poser(t + (". Limite atteinte, de retour à %s" % RF.heure(a) if a else ""), label("Relié", "accent"), bouton("Retirer", "x", "fantome", rappel=lambda: relier(False)))
            else: poser(t, bouton("Utiliser", None, "fantome", rappel=lambda: relier(True)))
        def relier(on): RF.relier(k, on); self.toast("%s aide maintenant GUSTAVE" % nom if on else "%s n'aide plus GUSTAVE" % nom); self.aller("gustaveia", False)
        def poser_programme():
            poser("Installation de %s…" % RF.IA[k][3]); S.en_fond(RF.installer, lambda r: (r and self.toast(str(r)), verifier()), k)
        def connexion():
            p = RF.connecter(k); poser("Terminez la connexion dans votre navigateur")
            def suite(e):
                if isinstance(e, tuple) and e[0]: relier(True)
                else: montrer(e)
            S.en_fond(lambda: (p.wait(), RF.compte(k))[1], suite)
        def verifier(): poser("Vérification…" if RF.programme(k) else ""); S.en_fond(RF.compte, montrer, k)
        verifier()

    def _poste(self, c):
        """« Laisser ce PC travailler » (GD1)."""
        from . import poste as PO
        on = PO.actif()
        def basculer(v):
            S.en_fond(PO.regler, lambda r: (self.toast((r if isinstance(r, str) else str(r)) or ("GUSTAVE reste en marche, capot fermé et session fermée" if v else "Ce PC se met de nouveau en veille")), self.aller("gustave", False)), v)
        c.append(reglage("server", "Laisser ce PC travailler", "GUSTAVE et ses tâches continuent capot fermé ou session fermée, et reprennent après une coupure de courant.", droite=interrupteur(on, basculer)))
        if not on: return
        r = PO.rallume()
        c.append(reglage("zap", "Après une coupure de courant", ("Ce PC se rallume tout seul." if r else "Au démarrage du PC, ouvrez les réglages de la carte mère (BIOS) et activez « Power on after power loss » ou « Restore on AC ».")
                         + (" Le disque est chiffré : il attendra votre phrase secrète avant de reprendre." if PO.chiffre() else "")))
        A = PO.lire().get("alertes", [])
        if A: c.append(reglage("triangle-alert", A[-1]["titre"], "%s · %s" % (time.strftime("%d/%m à %H:%M", time.localtime(A[-1]["t"])), A[-1]["texte"])))

    def p_gustavedistance(self, c, cle):
        """Liaison privée par Tailscale (GD2) et appareils associés à GUSTAVE Web (GD3)."""
        from . import liaison as LI, distance as DI, accords as AC, ordis as OR
        css = Gtk.CssProvider(); css.load_from_string(".qr-cadre { background: white; border-radius: 12px; padding: 12px; }"); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 700)
        from . import gustave as G_
        c.append(info("Vos appareils se rejoignent par Tailscale, une liaison chiffrée entre eux. Aucun port ouvert sur la box, rien de visible sur Internet. Le compte Tailscale est gratuit."))
        ici = lambda: self.aller("gustavedistance", False)
        c.append(reglage("octagon-x", "Tout arrêter" if not AC.arrete() else "Tout est arrêté", "Coupe ce que GUSTAVE fait, ici et à distance. Il ne change plus rien jusqu'à la reprise." if not AC.arrete() else "GUSTAVE ne change rien sur ce PC, et les tâches programmées attendent.",
                            droite=bouton("Tout arrêter" if not AC.arrete() else "Reprendre", None, "fantome" if not AC.arrete() else "pilule", rappel=lambda: ((AC.reprendre if AC.arrete() else AC.arreter_tout)(), ici()))))
        zone = boite(True, 12); c.append(zone); c.append(groupe_titre("Gustav0")); bz = boite(True, 12); c.append(bz); self._gu_boitiers(bz, ici)
        c.append(groupe_titre("Emprunter un modèle plus capable")); vz = boite(True, 12); c.append(vz); self._gu_voisins(vz, ici)
        def suite(r):
            """Une étape se finit sur le site de Tailscale : on l'ouvre, puis on regarde toutes les 4 secondes si c'est fait."""
            if isinstance(r, Exception): self.toast(str(r)); return dessiner(LI.etape())
            if r[0] in ("compte", "https") and r[1]: S.detacher(["xdg-open", r[1]])
            dessiner(r)
        def activer(): self.toast("Activation de l'accès à distance…"); S.en_fond(LI.activer, suite, S.admin)
        def ajouter(url):
            code = DI.nouveau_code(); png = LI.qr(url + "/#code=" + code); avant = {x["id"] for x in DI.appareils()}; vider(zone)
            cadre = boite(True, 0, "qr-cadre", halign=Gtk.Align.CENTER)
            if png:
                x = Gdk.Texture.new_from_bytes(GLib.Bytes.new(png)); p = Gtk.Image.new_from_paintable(x); p.set_pixel_size(x.get_width()); p.update_property([Gtk.AccessibleProperty.LABEL], ["QR code de " + url]); cadre.append(p)
            zone.append(cadre); zone.append(label(code[:4] + " " + code[4:], "page-titre", xalign=.5, selectable=True))
            zone.append(label("1. Sur le téléphone, installez Tailscale et connectez-vous avec le même compte.\n2. Scannez ce code avec l'appareil photo.\n3. Dans le menu du navigateur, choisissez « Ajouter à l'écran d'accueil ». Sur iPhone, l'appli ajoutée redemande un code : affichez-en un nouveau ici.\n\nAutre ordinateur : ouvrez %s et recopiez le code. Il sert une fois, pendant dix minutes." % url, "attenue", wrap=True, xalign=0, selectable=True))
            b = bouton("Terminé", None, "fantome", rappel=ici); b.set_halign(Gtk.Align.CENTER); zone.append(b)
            def guetter():
                if zone.get_root() is None: return False
                n = next((x for x in DI.appareils() if x["id"] not in avant), None)
                if n: self.toast("%s est associé" % n["nom"]); ici()
                return not n
            GLib.timeout_add_seconds(2, guetter)
        def dessiner(e):
            if zone.get_root() is None: return
            vider(zone); e = e if isinstance(e, tuple) else ("arrete", "")
            if e[0] != "pret":
                dit = {"absent": "Tailscale sera installé (environ 75 Mo).", "compte": "Connectez-vous dans la page qui s'est ouverte. La suite se fait seule." if e[1] else "Il faudra vous connecter à votre compte Tailscale.",
                       "https": "Sur la page qui s'est ouverte, acceptez « HTTPS » et « Serve ». La suite se fait seule." if e[1] else "Tailscale est prêt, il reste à montrer GUSTAVE à vos appareils."}.get(e[0], "")
                zone.append(reglage("smartphone", "Accès à distance", dit or "Coupé.", droite=bouton("Activer l'accès à distance", None, "pilule", rappel=activer)))
                if e[1]:
                    def voir():
                        if zone.get_root() is None: return False
                        def lu(x):
                            if isinstance(x, tuple) and x[0] not in (e[0], "pret") or e[0] == "https" and isinstance(x, tuple): S.en_fond(LI.activer, lambda r: suite(r) if isinstance(r, tuple) and r[0] != e[0] else GLib.timeout_add_seconds(4, voir), lambda _c: (False, "Appuyez encore sur Activer"))
                            else: GLib.timeout_add_seconds(4, voir)
                        S.en_fond(LI.etape, lu); return False
                    GLib.timeout_add_seconds(4, voir)
                return
            zone.append(reglage("smartphone", "Accès à distance", e[1], droite=interrupteur(True, lambda on: None if on else S.en_fond(LI.couper, lambda _r: ici()))))
            zone.append(reglage("plus", "Ajouter un appareil", "Un QR code pour le téléphone, ou un code à recopier", droite=bouton("Afficher le code", None, "pilule", rappel=lambda: ajouter(e[1]))))
            a = AC.absence()
            if a: zone.append(reglage("plane", "Autorisation d'absence", "Dans %s, sans redemander : %s. Jusqu'au %s." % (a["dossier"].replace(os.path.expanduser("~"), "~", 1), ", ".join(AC.GESTES[k][0].lower() for k in a["gestes"]), time.strftime("%d/%m à %H:%M", time.localtime(a["fin"]))),
                                      droite=bouton("Retirer", "x", "fantome", rappel=lambda: (AC.finir_absence(), ici()))))
            zone.append(groupe_titre("Mes ordinateurs")); lies = boite(True, 12); zone.append(lies); self._gu_ordis(lies, ici, OR)
            zone.append(groupe_titre("Google Drive")); self._gu_drive(zone, ici)
            zone.append(groupe_titre("Écran de ce PC")); from . import ecran as EC
            def voir(k): G_.regler(ecran_distance=k); self.toast({"voir": "Vos appareils peuvent voir cet écran", "main": "Vos appareils peuvent voir cet écran et prendre la main"}.get(k, "Cet écran ne se montre plus à distance"))
            zone.append(reglage("monitor", "Voir et prendre la main", "Depuis la page, quand quelque chose bloque. Ce PC prévient à chaque fois, avec un bouton pour couper. Vos invités n'y ont jamais accès.",
                                droite=deroulant(list(EC.MODES.items()), EC.mode(), voir, 280)))
            zone.append(groupe_titre("Invités sur un projet")); inv = boite(True, 12); zone.append(inv); self._gu_invites(inv, ici, e[1])
            L = [x for x in DI.appareils() if not x.get("genre")]
            if L: zone.append(groupe_titre("Appareils associés"))
            for x in L:
                zone.append(reglage("smartphone" if re.search(r"phone|pad|android|téléphone", x["nom"], re.I) else "laptop", x["nom"], "Associé le %s. Vu le %s." % (time.strftime("%d/%m/%Y", time.localtime(x["depuis"])), time.strftime("%d/%m à %H:%M", time.localtime(x["vu"]))),
                                    droite=bouton("Retirer", "x", "fantome", rappel=lambda x=x: (DI.retirer(x["id"]), ici()))))
            L = AC.demandes(30)
            if L: zone.append(groupe_titre("Demandes reçues"))
            for x in L: zone.append(reglage({"Accord donné": "circle-check", "Accord refusé": "circle-x"}.get(x["genre"], "shield-alert" if "faux" in x["genre"] else "message-circle"), x["texte"] or x["genre"], "%s · %s%s" % (time.strftime("%d/%m à %H:%M", time.localtime(x["t"])), x["appareil"] or "Appareil inconnu", " · " + x["genre"] if x["texte"] else "")))
        zone.append(label("Lecture de l'état de Tailscale…", "attenue")); S.en_fond(LI.etape, dessiner)

    def _gu_invites(self, z, ici, url):
        """Une personne, un projet, et rien d'autre (GD8)."""
        from . import invites as IN, distance as DI, projets, config
        for a in IN.liste():
            i = a["invite"]; dit = "%s. %s%s" % (IN.ROLES[i["role"]], "Dossiers : " + ", ".join(os.path.basename(d) for d in i["dossiers"]) if len(i["dossiers"]) > 1 else "Dossier " + i["dossiers"][0].replace(os.path.expanduser("~"), "~", 1), ". Jusqu'au %s" % time.strftime("%d/%m/%Y", time.localtime(i["fin"])) if i["fin"] else "")
            z.append(reglage("user-round", "%s, projet %s" % (i["qui"], i["projet"]), dit if IN.valable(a) else "Invitation finie", droite=bouton("Retirer", "x", "fantome", rappel=lambda a=a: (IN.retirer(a["id"]), ici()))))
        def inviter():
            vider(z); D = []; pa = config.charger().get("projet_actif") or ""; base = os.path.join(projets.BASE, pa) if pa else ""
            if base and os.path.isdir(base): D.append(base)
            nom = Gtk.Entry(placeholder_text="Julie", max_length=40); nom.update_property([Gtk.AccessibleProperty.LABEL], ["Nom de la personne"]); pj = Gtk.Entry(text=pa, placeholder_text="Nom du projet", max_length=40); pj.update_property([Gtk.AccessibleProperty.LABEL], ["Nom du projet"])
            r = {"role": "lire", "jours": "30"}; ld = boite(True, 6); dit = label("", "attenue", "petit", wrap=True, xalign=0)
            def dossiers():
                vider(ld)
                for d in D: ld.append(bouton(os.path.basename(d) + "  ×", "folder", "fantome", tip="Ne pas partager ce dossier", rappel=lambda d=d: (D.remove(d), dossiers())))
                ld.append(bouton("Ajouter un dossier", "plus", "plat", rappel=choisir))
            def choisir():
                def fait(dlg, res):
                    f = self._fichier_ou_rien(dlg.select_folder_finish, res)
                    if not f: return
                    try: p = IN.verifier([f.get_path()])[0]
                    except ValueError as e: dit.set_text(str(e)); return
                    if p not in D: D.append(p)
                    if not pj.get_text(): pj.set_text(os.path.basename(p))
                    dit.set_text(""); dossiers()
                Gtk.FileDialog(title="Dossier à partager").select_folder(self.win, None, fait)
            def creer():
                try: i = IN.preparer(nom.get_text(), pj.get_text(), D, r["role"], int(r["jours"]))
                except ValueError as e: dit.set_text(str(e)); return
                code = DI.nouveau_code(invite=i); avant = {x["id"] for x in IN.liste()}; vider(z); z.append(label(code[:4] + " " + code[4:], "page-titre", xalign=.5, selectable=True))
                z.append(label("1. Sur le site de Tailscale, menu « Machines », ouvrez « … » à côté de ce PC, choisissez « Share » et envoyez le lien à %s.\n2. %s crée son compte Tailscale gratuit, accepte le lien et installe Tailscale.\n3. Dites-lui d'ouvrir %s et de taper ce code. Il sert une fois, pendant dix minutes : affichez-le quand vous êtes ensemble au téléphone.\n\nCe partage ouvre ce PC, pas vos autres appareils. Mais les services que vous y avez ouverts vous-même (partage de fichiers, SSH) deviennent visibles aussi : ils gardent leur mot de passe." % (i["qui"], i["qui"], url), "attenue", wrap=True, xalign=0))
                b = boite(False, 8, halign=Gtk.Align.CENTER); b.append(bouton("Ouvrir Tailscale", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://login.tailscale.com/admin/machines"]))); b.append(bouton("Terminé", None, "fantome", rappel=ici)); z.append(b)
                def guetter():
                    if z.get_root() is None: return False
                    n = next((x for x in IN.liste() if x["id"] not in avant), None)
                    if n: self.toast("%s a rejoint %s" % (n["invite"]["qui"], n["invite"]["projet"])); ici()
                    return not n
                GLib.timeout_add_seconds(2, guetter)
            z.append(reglage("user-round", "Personne", "", droite=nom)); z.append(reglage("clapperboard", "Projet", "", droite=pj)); z.append(reglage("folder", "Dossiers partagés", "Le reste de ce PC n'existe pas pour elle", droite=ld)); dossiers()
            z.append(reglage("shield-check", "Elle peut", "Un changement attend toujours votre accord, sur ce PC ou votre téléphone. Elle ne peut rien supprimer.", droite=deroulant(list(IN.ROLES.items()), "lire", lambda k: r.update(role=k), 280)))
            z.append(reglage("calendar", "Pendant", "", droite=deroulant([("7", "Une semaine"), ("30", "Un mois"), ("90", "Trois mois"), ("0", "Sans date de fin")], "30", lambda k: r.update(jours=k), 280))); z.append(dit)
            b = boite(False, 8, halign=Gtk.Align.END); b.append(bouton("Annuler", None, "fantome", rappel=ici)); b.append(bouton("Créer l'invitation", None, "pilule", rappel=creer)); z.append(b); nom.grab_focus()
        z.append(reglage("user-plus", "Inviter une personne", "Elle parle à GUSTAVE des fichiers d'un projet, et de rien d'autre.", droite=bouton("Inviter", None, "fantome", rappel=inviter)))

    def _gu_ordis(self, z, ici, OR):
        """Les PC liés : la page du téléphone choisit entre eux (GD4)."""
        def lier():
            vider(z); z.append(label("1. Sur l'autre ordinateur, ouvrez cette même page et appuyez sur « Afficher le code ».\n2. Choisissez-le ici, puis recopiez son code. Les deux seront liés, dans les deux sens.", "attenue", wrap=True, xalign=0))
            H = []; choix = Gtk.DropDown.new_from_strings(["Recherche…"]); choix.set_sensitive(False); choix.update_property([Gtk.AccessibleProperty.LABEL], ["Ordinateur à lier"])
            code = Gtk.Entry(placeholder_text="ABCD 2345", max_length=9); code.update_property([Gtk.AccessibleProperty.LABEL], ["Code affiché par l'autre ordinateur"]); dit = label("", "attenue", "petit", wrap=True, xalign=0)
            def trouves(L):
                H[:] = L if isinstance(L, list) else []; choix.set_model(Gtk.StringList.new([h.split(".")[0] for h in H] or ["Aucun autre ordinateur trouvé"])); choix.set_sensitive(bool(H))
                if not H: dit.set_text("Il doit être allumé, sous OS XIII, et connecté au même compte Tailscale.")
            def go():
                if not H or not code.get_text().strip(): code.grab_focus(); return
                dit.set_text("Liaison en cours…"); S.en_fond(OR.lier, lambda r: dit.set_text(str(r)) if isinstance(r, Exception) else (self.toast("%s est lié" % r), ici()), H[choix.get_selected()] , code.get_text())
            z.append(reglage("laptop", "Ordinateur", "", droite=choix)); z.append(reglage("key-round", "Son code", "", droite=code)); z.append(dit); code.connect("activate", lambda _e: go())
            b = boite(False, 8, halign=Gtk.Align.END); b.append(bouton("Annuler", None, "fantome", rappel=ici)); b.append(bouton("Lier", None, "pilule", rappel=go)); z.append(b); S.en_fond(OR.candidats, trouves)
        def montrer(L):
            if z.get_root() is None: return
            vider(z)
            for e in (L if isinstance(L, list) else [])[1:]:
                dit = ("Allumé, modèle %s, %d Go libres" % (e.get("modele") or "en préparation", e.get("libre", 0))) if e["en_ligne"] else "À lier de nouveau : il ne reconnaît plus ce PC" if e.get("delie") else "Éteint ou hors ligne. Vu le %s." % time.strftime("%d/%m à %H:%M", time.localtime(e.get("vu") or 0))
                d = boite(False, 8)
                if e.get("reveil"): d.append(bouton("Réveiller", None, "fantome", rappel=lambda e=e: (OR.reveiller(e["id"]), self.toast("Réveil envoyé. Il lui faut une à deux minutes, s'il est branché par câble."))))
                d.append(bouton("Retirer", "x", "fantome", rappel=lambda e=e: (OR.retirer(e["id"]), ici()))); z.append(reglage("laptop", e["nom"], dit, droite=d))
            z.append(reglage("plus", "Lier un ordinateur", "Depuis le téléphone, choisir lequel de vos PC travaille. Un PC allumé peut réveiller les autres.", droite=bouton("Lier", None, "fantome", rappel=lier)))
        S.en_fond(OR.liste, montrer)

    def _gu_boitiers(self, z, ici):
        """Gustav0, le boîtier de bureau : sur le réseau de la maison, sans Tailscale."""
        from . import boitier as B, distance as DI
        for a in B.boitiers():
            z.append(reglage("speaker", a["nom"], "Relié le %s. Ce qui modifie quelque chose demande votre accord sur un écran." % time.strftime("%d/%m/%Y", time.localtime(a["depuis"])), droite=bouton("Retirer", "x", "fantome", rappel=lambda a=a: (DI.retirer(a["id"]), ici()))))
            z.append(reglage("eye", "Messages, agenda et fichiers", "Activé : %s peut les lire à voix haute, à toute personne présente dans la pièce qui le demande." % a["nom"], droite=interrupteur(bool(a.get("perso")), lambda on, a=a: DI.changer(a["id"], perso=on))))
        def ajouter():
            code = B.nouveau_code(); avant = {a["id"] for a in B.boitiers()}; vider(z); z.append(label(code[:4] + " " + code[4:], "page-titre", xalign=.5, selectable=True))
            z.append(label("Ouvrez la page de Gustav0 (gustavo.local), menu Gustave, choisissez « %s », puis recopiez ce code. Il sert une fois, pendant dix minutes." % GLib.get_host_name(), "attenue", wrap=True, xalign=0)); b = bouton("Terminé", None, "fantome", rappel=ici); b.set_halign(Gtk.Align.CENTER); z.append(b)
            def guetter():
                if z.get_root() is None: return False
                n = next((a for a in B.boitiers() if a["id"] not in avant), None)
                if n: self.toast("%s est relié" % n["nom"]); ici()
                return not n
            GLib.timeout_add_seconds(2, guetter)
        z.append(reglage("plus", "Relier Gustav0", "Le boîtier de bureau écoute et parle, ce PC réfléchit. Sur le réseau de la maison seulement.", droite=bouton("Afficher le code", None, "fantome", rappel=ajouter)))

    def _gu_voisins(self, z, ici):
        """Réfléchir avec le modèle d'un PC plus puissant de la maison, ou prêter celui-ci (emprunt.py)."""
        from . import boitier as B, distance as DI, emprunt as EM, gustave as G_
        r = G_.reglage()
        z.append(reglage("cpu", "Emprunter quand un PC est libre", "La question et ce que GUSTAVE lit pour y répondre passent par l'autre PC, chiffrés, et n'y sont pas gardés. Vos fichiers restent ici.", droite=interrupteur(r.get("emprunter", True) is not False, lambda on: G_.regler(emprunter=on))))
        z.append(reglage("share-2", "Prêter le modèle de ce PC", "Aux PC liés seulement. Ils n'ont accès à aucun fichier par ce chemin." if EM.rang(G_.lire_etat().get("actif")) >= 2 else "Le modèle de ce PC est trop petit pour aider un autre PC.", droite=interrupteur(r.get("preter", True) is not False, lambda on: G_.regler(preter=on))))
        lus = boite(True, 12); z.append(lus)
        for a in B.voisins(): z.append(reglage("laptop", a["nom"], "Peut emprunter le modèle de ce PC.", droite=bouton("Retirer", "x", "fantome", rappel=lambda a=a: (DI.retirer(a["id"]), ici()))))
        def montrer(p):
            if z.get_root() is None or isinstance(p, Exception): return
            vider(lus)
            for x in p["pcs"]:
                dit = "Il ne reconnaît plus ce PC." if x.get("refuse") else "Éteint ou hors ligne." if not x["allume"] else "Il ne prête pas son modèle." if not x.get("prete") else "Son modèle se prépare." if not x.get("pret") else "Utilisé pour vos questions, modèle %s." % x["modele"] if x["id"] == p["choisi"] else "Libre, modèle %s." % x["modele"] if not x.get("occupe") else "Occupé."
                lus.append(reglage("laptop", x["nom"], dit, droite=bouton("Retirer", "x", "fantome", rappel=lambda x=x: (EM.retirer(x["id"]), ici())) if x["par"] == "maison" else None))
        def afficher():
            code = B.nouveau_code(); avant = {a["id"] for a in B.voisins()}; vider(z); z.append(label(code[:4] + " " + code[4:], "page-titre", xalign=.5, selectable=True))
            z.append(label("Sur le PC à aider, dans GUSTAVE, choisissez « Relier un PC plus puissant », puis « %s », et recopiez ce code. Il sert une fois, pendant dix minutes." % GLib.get_host_name(), "attenue", wrap=True, xalign=0)); b = bouton("Terminé", None, "fantome", rappel=ici); b.set_halign(Gtk.Align.CENTER); z.append(b)
            def guetter():
                if z.get_root() is None: return False
                n = next((a for a in B.voisins() if a["id"] not in avant), None)
                if n: self.toast("%s est relié" % n["nom"]); ici()
                return not n
            GLib.timeout_add_seconds(2, guetter)
        def relier():
            vider(z); z.append(label("Sur l'autre PC : sous OS XIII, cette même page ; sous Windows, GUSTAVE puis « PC de la maison ». Appuyez-y sur « Afficher un code ».", "attenue", wrap=True, xalign=0)); T = []
            choix = Gtk.DropDown.new_from_strings(["Recherche…"]); choix.set_sensitive(False); choix.update_property([Gtk.AccessibleProperty.LABEL], ["Ordinateur à relier"]); adresse = Gtk.Entry(placeholder_text="192.168.1.20"); adresse.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse de l'ordinateur"])
            code = Gtk.Entry(placeholder_text="ABCD 2345", max_length=9); code.update_property([Gtk.AccessibleProperty.LABEL], ["Code affiché par l'autre ordinateur"]); dit = label("", "attenue", "petit", wrap=True, xalign=0)
            def trouves(L): T[:] = L if isinstance(L, list) else []; choix.set_model(Gtk.StringList.new([x["nom"] for x in T] or ["Aucun ordinateur trouvé"])); choix.set_sensitive(bool(T))
            def chercher(): S.en_fond(EM.chercher, trouves)
            def go():
                a = adresse.get_text().strip(); x = T[choix.get_selected()] if T else None
                if not a and not x or not code.get_text().strip(): dit.set_text("Il faut un ordinateur, ou son adresse, et son code."); return
                dit.set_text("Liaison en cours…"); S.en_fond(EM.lier, lambda r: dit.set_text(str(r)) if isinstance(r, Exception) else (self.toast("%s est relié" % r), ici()), a or x["adresse"], code.get_text(), 0 if a else x["port"])
            code.connect("activate", lambda _e: go()); d = boite(False, 8); d.append(choix); d.append(bouton("Chercher", None, "fantome", rappel=chercher)); z.append(reglage("laptop", "Ordinateur", "", droite=d)); z.append(reglage("network", "Ou son adresse", "", droite=adresse)); z.append(reglage("key-round", "Son code", "", droite=code)); z.append(dit)
            b = boite(False, 8, halign=Gtk.Align.END); b.append(bouton("Annuler", None, "fantome", rappel=ici)); b.append(bouton("Relier", None, "pilule", rappel=go)); z.append(b); chercher()
        z.append(reglage("plus", "Relier un PC plus puissant", "Sur le réseau de la maison, sans Tailscale. Les PC liés plus bas servent aussi.", droite=bouton("Relier", None, "fantome", rappel=relier)))
        z.append(reglage("key-round", "Aider un autre PC avec celui-ci", "", droite=bouton("Afficher un code", None, "fantome", rappel=afficher)))
        if EM.sources(): S.en_fond(EM.panneau, montrer, True)

    def _gu_drive(self, z, ici):
        """Le dossier GUSTAVE de Google Drive (GD7)."""
        from . import drive as DR
        r = boite(True, 0); z.append(r); d = DR.lire()
        def montrer(C):
            if r.get_root() is None: return
            C = C if isinstance(C, list) else []; vider(r); v = G_.reglage().get("drive"); c = next((c for c in C if c[1] == v), None)
            if v:
                dit = "Reconnectez ce compte dans les Comptes en ligne." if c and c[2] else d.get("erreur") or ("%s. Déposez vos fichiers dans GUSTAVE, puis « Pour GUSTAVE ». Dernière visite : %s." % (v, time.strftime("%d/%m à %H:%M", time.localtime(d["vu"]))) if d.get("vu") else "%s. Première visite en cours…" % v)
                x = interrupteur(True, lambda on: None if on else (G_.regler(drive=""), ici())); r.append(reglage("cloud", "Dossier GUSTAVE dans Drive", dit, droite=x))
            elif C:
                b = boite(True, 6)
                for c in C[:4]: b.append(bouton(c[1] or "Compte Google", None, "fantome", rappel=lambda c=c: (G_.regler(drive=c[1]), self.toast("Le dossier GUSTAVE arrive dans votre Drive"), ici())))
                r.append(reglage("cloud", "Dossier GUSTAVE dans Drive", "Vos fichiers y arrivent et les résultats y reviennent. Si la liaison directe est coupée, vos demandes passent par là. Avec quel compte ?", droite=b))
            else: r.append(reglage("cloud", "Dossier GUSTAVE dans Drive", "Ajoutez votre compte Google dans les Comptes en ligne, en laissant « Fichiers » activé. Il servira aussi à la Boîte.", droite=bouton("Ajouter mon compte", None, "fantome", rappel=lambda: S.detacher(["gnome-online-accounts-gtk"]))))
        from . import gustave as G_
        S.en_fond(DR.comptes, montrer)

    def p_gustavetravaux(self, c, cle):
        """La file de travaux (GD6) : la même que dans la page du téléphone."""
        from . import travaux as T
        ici = lambda: self.aller("gustavetravaux", False); d = T.lire(); L = d["L"]; vifs = [x for x in L if x["etat"] not in T.FINIS]
        t = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, height_request=90, left_margin=12, right_margin=12, top_margin=10, bottom_margin=10); t.update_property([Gtk.AccessibleProperty.LABEL], ["Demandes, une par ligne"]); t.set_accepts_tab(False); t.set_overflow(Gtk.Overflow.HIDDEN); t.add_css_class("gu-saisie")
        css = Gtk.CssProvider(); css.load_from_string(".gu-saisie { border-radius: 12px; border: 1px solid alpha(currentColor, .18); }"); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 700)
        c.append(label("Une demande par ligne. GUSTAVE les fait dans l'ordre, et la suivante commence si l'une attend votre accord.", "attenue", wrap=True, xalign=0)); c.append(t)
        def ajouter():
            b = t.get_buffer()
            try: T.ajouter(b.get_text(*b.get_bounds(), False).split("\n")); ici()
            except ValueError as e: self.toast(str(e))
        b = boite(False, 8, halign=Gtk.Align.END)
        if any(x["etat"] in T.FINIS for x in L): b.append(bouton("Effacer les finis", None, "fantome", rappel=lambda: (T.ordonner("vider"), ici())))
        if vifs: b.append(bouton("Reprendre la file" if d["pause"] else "Mettre en pause", None, "fantome", rappel=lambda: (T.ordonner("reprendre" if d["pause"] else "pause"), ici())))
        b.append(bouton("Ajouter à la file", "plus", "pilule", rappel=ajouter)); c.append(b)
        noms = {"attente": "En attente", "encours": "En cours", "pause": "En pause", "coupe": "Coupé en route", "fait": "Fait", "rate": "N'a pas abouti", "annule": "Annulé"}; icones = {"fait": "circle-check", "rate": "circle-x", "annule": "circle-x", "encours": "loader", "pause": "pause", "coupe": "pause"}
        gestes = {"attente": [("Passer devant", "monter"), ("Annuler", "annuler")], "encours": [("Pause", "pause"), ("Annuler", "annuler")], "pause": [("Reprendre", "reprendre"), ("Annuler", "annuler")], "coupe": [("Reprendre", "reprendre"), ("Annuler", "annuler")], "rate": [("Refaire", "refaire")], "annule": [("Refaire", "refaire")]}
        for x in vifs + [x for x in reversed(L) if x["etat"] in T.FINIS]:
            a, B = x.get("avance") or {}, x.get("bilan") or {}
            dit = ["A une question" if B.get("question") else "Attend votre accord" if x["etat"] == "encours" and a.get("accord") else noms[x["etat"]] + (", étape %d : %s" % (a["n"], a["dit"]) if x["etat"] == "encours" and a.get("n") else "") + (", " + x["source"] if x["source"] else "")]
            if x["etat"] in T.FINIS + ("coupe",): dit += [B.get("texte", "").replace("**", "")[:200]] + ["Raté : " + y for y in B.get("rates", [])[:3]]
            z = boite(False, 8); [z.append(bouton(n, None, "fantome", rappel=lambda o=o, x=x: (T.ordonner(o, x["id"]), ici()))) for n, o in gestes.get(x["etat"], [])]
            if x["cid"]: z.append(bouton("Voir", None, "fantome", rappel=lambda x=x: S.detacher(["xiii-gustave", "fenetre", "--conversation", x["cid"]])))
            c.append(reglage(icones.get(x["etat"], "clock"), x["texte"].split("\n")[0][:120], "\n".join(y for y in dit if y), droite=z))
        if vifs:
            avant = json.dumps(L, sort_keys=True)
            def suivre():
                if t.get_root() is None: return False
                if json.dumps(T.lire()["L"], sort_keys=True) == avant or t.get_buffer().get_char_count(): return True      # ne pas effacer ce qui est en train d'être écrit
                ici(); return False
            GLib.timeout_add_seconds(3, suivre)

    def p_gustaveprog(self, c, cle):
        """Les tâches que GUSTAVE fait seul : en écrire une, la mettre en pause, l'essayer, la retirer."""
        from . import programmes as P, registre as J
        import datetime
        ici = lambda: self.aller("gustaveprog", False)
        e = Gtk.Entry(placeholder_text="Chaque matin à 8 h, résume mes mails et mon agenda", hexpand=True); e.update_property([Gtk.AccessibleProperty.LABEL], ["Demande à programmer"])
        dit = label("Écrivez quand, puis quoi. Une demande faite ici est acceptée d'avance, dans les limites affichées.", "petit", "attenue", wrap=True, xalign=0)
        def lu(): return P.moment(e.get_text())
        def suivre(_e):
            m = lu(); D = P.droits(m[1])[1] if m and m[1] else []
            dit.set_text("Écrivez quand, puis quoi. Une demande faite ici est acceptée d'avance, dans les limites affichées." if not e.get_text().strip() else "Je ne comprends pas encore quand. Exemples : chaque lundi à 9 h, le 1er de chaque mois, demain à 20 h." if not m else
                         "%s : il manque ce qu'il faut faire." % P.dire(m[0]).capitalize() if not m[1] else "%s : %s. %s" % (P.dire(m[0]).capitalize(), m[1], "Il pourra, sans redemander : %s." % F.liste(D) if D else "Il ne modifiera rien sans votre accord."))
        def ajouter():
            m = lu()
            if not m or not m[1]: e.grab_focus(); suivre(e); return
            if J.lecture_seule(): self.toast("GUSTAVE est en lecture seule"); return
            P.ajouter(*reversed(m)); ici()
        from . import francais as F
        e.connect("changed", suivre); e.connect("activate", lambda _e: ajouter())
        h = boite(False, 8); h.append(e); h.append(bouton("Programmer", None, "pilule", rappel=ajouter)); v = boite(True, 8); v.append(h); v.append(dit); c.append(v)
        L = P.lire()
        c.append(groupe_titre("Programmées"))
        if not L: c.append(info("Rien pour l'instant. Vous pouvez aussi le dire à GUSTAVE dans la conversation : « chaque vendredi soir, range mes téléchargements ».")); return
        ETATS = {"fait": ("circle-check", "Fait"), "accord": ("circle-alert", "Attend votre accord"), "question": ("circle-help", "A une question"), "rate": ("circle-x", "N'a pas marché"), "manque": ("moon", "Pas lancée, le PC était éteint")}; n = datetime.datetime.now()
        def moment(t): d = datetime.datetime.fromtimestamp(t); return "%s à %s" % (F.dire_date(d.date().isoformat()), F.dire_heure(d.strftime("%H:%M")))
        for x in sorted(L, key=lambda x: (not x["on"], str(P.passage(x["regle"], n, 1)))):
            q = P.passage(x["regle"], n, 1) if x["on"] else None; z = x.get("dernier"); passe = x["regle"]["type"] == "une" and not P.passage(x["regle"], n, 1)
            detail = P.dire(x["regle"]).capitalize() + ("" if passe or x["regle"]["type"] == "une" else ", prochaine fois %s" % moment(q.timestamp()) if q else ", en pause") + ("\n%s, %s" % (ETATS[z["etat"]][1], moment(z["t"])) if z else "")
            d = boite(False, 6)
            if z and os.path.exists(os.path.expanduser("~/.local/share/xiii/gustave/conversations/prog-%s.json" % x["id"])): d.append(bouton(None, "message-square-text", "plat", tip="Voir le résultat", rappel=lambda x=x: S.detacher(["xiii-gustave", "fenetre", "--conversation", "prog-" + x["id"]])))
            d.append(bouton(None, "play", "plat", tip="Lancer maintenant", rappel=lambda x=x: (S.detacher(["xiii-gustave", "tache", x["id"]]), self.toast("Lancée, le résultat arrive en notification"))))
            d.append(bouton(None, "trash-2", "plat", tip="Retirer", rappel=lambda x=x: (P.retirer(x["id"]), ici())))
            if not passe: d.append(interrupteur(x["on"], lambda on, x=x: P.activer(x["id"], on)))
            c.append(reglage(ETATS[z["etat"]][0] if z else "alarm-clock", x["texte"], detail, droite=d))
        c.append(info("Elles se lancent tant que votre session est ouverte, ou tout le temps avec « Laisser ce PC travailler ». Si le PC était éteint à l'heure prévue, GUSTAVE rattrape au retour, jusqu'à 12 heures après."))

    def p_gustavejournal(self, c, cle):
        """Ce que GUSTAVE a le droit de faire, puis tout ce qu'il a fait, avec de quoi revenir en arrière."""
        from . import gustave as G, registre as J
        import datetime
        ici = lambda: self.aller("gustavejournal", False)
        c.append(groupe_titre("Ce qu'il a le droit de faire"))
        c.append(reglage("eye", "Lecture seule", "GUSTAVE cherche, lit et ouvre, mais ne change plus rien",
                         droite=interrupteur(J.lecture_seule(), lambda on: (G.regler(lecture_seule=on), self.toast("GUSTAVE ne change plus rien" if on else "GUSTAVE peut de nouveau modifier, avec votre accord")))))
        def choisir():
            d = Gtk.FileDialog(title="Dossier interdit à GUSTAVE")
            def fin(_d, res):
                f = self._fichier_ou_rien(d.select_folder_finish, res)
                if not f: return
                try: J.interdire(f.get_path()); ici()
                except ValueError as e: self.toast(str(e)[:1].upper() + str(e)[1:])
            d.select_folder(c.get_root(), None, fin)
        c.append(reglage("lock", "Dossiers interdits", "Il ne les ouvre pas, ne les cite pas et n'y change rien, même pour une commande", droite=bouton("Ajouter", "plus", "fantome", rappel=choisir)))
        for d in J.interdits():
            c.append(reglage("folder", os.path.basename(d) or d, d.replace(os.path.expanduser("~"), "~", 1), droite=bouton(None, "x", "plat", tip="Autoriser de nouveau", rappel=lambda d=d: (J.permettre(d), ici()))))
        c.append(groupe_titre("Ce qu'il a fait"))
        L = J.lire(n=100)
        if not L: c.append(info("Rien pour l'instant. Chaque fichier déplacé, chaque tâche ajoutée ou réglage changé par GUSTAVE apparaîtra ici.")); return
        ETATS = {"refuse": "Vous avez refusé", "bloque": "Bloqué", "rate": "N'a pas marché"}; hier = datetime.date.today() - datetime.timedelta(days=1); jour = None
        def defaire(x):
            def fini(r): self.toast(str(r).replace("**", "").replace("Erreur : ", "")[:160]); ici()
            S.en_fond(lambda: J.annuler([x["id"]]), fini)
        for x in L:
            t = datetime.datetime.fromtimestamp(x["t"])
            if t.date() != jour:
                jour = t.date(); c.append(label("Aujourd'hui" if jour == datetime.date.today() else "Hier" if jour == hier else t.strftime("%d/%m/%Y"), "petit", "attenue", xalign=0, margin_start=2))
            etat = "Annulé" if x["annule"] else ETATS.get(x["etat"], "")
            c.append(reglage("circle-check" if x["etat"] == "fait" and not x["annule"] else "circle-x" if x["etat"] != "fait" else "undo-2", x["phrase"].split("\n")[0], t.strftime("%H:%M") + (" · " + x["auteur"] if x.get("auteur") else "") + (" · " + etat if etat else ""),
                             droite=bouton("Annuler", "undo-2", "fantome", rappel=lambda x=x: defaire(x)) if J.annulable(x) else None))
        h = boite(False, 8, halign=Gtk.Align.END); b = bouton("Effacer le journal", "trash-2", "fantome")
        def vider_(_b):
            if b.get_child().get_last_child().get_text() != "Confirmer": b.get_child().get_last_child().set_text("Confirmer"); self.toast("Vous ne pourrez plus rien annuler"); return
            J.vider(); ici()
        b.connect("clicked", vider_); h.append(b); c.append(h)

    def _memoire(self, c):
        """Ce que GUSTAVE retient : tout se lit, chaque ligne se retire."""
        from . import gustave as G, souvenirs as M
        c.append(groupe_titre("Mémoire"))
        c.append(reglage("brain", "Retenir ce que je dis de moi", "Prénom, équipe, matériel, projets, préférences. Gardé sur ce PC ; avec un modèle en ligne, la mémoire part avec votre question.",
                         droite=interrupteur(M.active(), lambda on: (G.regler(memoire=on), self.toast("GUSTAVE retient ce que vous lui dites" if on else "GUSTAVE ne retient plus rien de nouveau et n'utilise plus sa mémoire")))))
        L = M.lire()
        if not L: c.append(info("Rien pour l'instant. Dites-lui par exemple « je m'appelle… », « ma caméra c'est… » ou « retiens que… »."))
        ICONES = dict(zip(M.RUBRIQUES, ("user", "heart", "users", "folder-kanban", "camera", "bookmark")))
        for x in L:
            c.append(reglage(ICONES[x[0]], x[1] or x[2][:1].upper() + x[2][1:], x[2] if x[1] else x[0], droite=bouton(None, "x", "plat", tip="Oublier", rappel=lambda x=x: (M.retirer([x]), self.aller("gustave", False)))))
        if L:
            h = boite(False, 8, halign=Gtk.Align.END)
            h.append(bouton("Ouvrir le fichier", "file-text", "fantome", rappel=lambda: S.detacher(["xdg-open", M.fichier()])))
            b = bouton("Tout oublier", "trash-2", "fantome")
            def tout(_b):
                if b.get_child().get_last_child().get_text() != "Confirmer": b.get_child().get_last_child().set_text("Confirmer"); return
                M.vider(); self.aller("gustave", False); self.toast("GUSTAVE a tout oublié")
            b.connect("clicked", tout); h.append(b); c.append(h)

    def p_iacode(self, c, cle):
        """Clés des assistants pour l'atelier de code (mode Création) ; OpenJarvis en local à défaut."""
        from . import ia_code as IC
        r = IC.reglages()
        h = boite(False, 16, "hero"); h.append(ico("code-xml", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Assistants pour le code", "hero-grand"))
        pr = IC.prets(r)
        v.append(label(("Prêts : " + ", ".join(IC.NOMS[k] for k in pr)) if pr else "Aucun assistant prêt : ajoutez une clé ou installez OpenJarvis", "attenue")); h.append(v); c.append(h)
        c.append(info("Une clé donne à GUSTAVE un modèle en ligne bien plus capable que ceux qui tiennent sur ce PC, dans le chat et dans l'atelier de code. Vous le choisissez en bas de la conversation. "
                      "Les clés restent sur ce PC, lisibles par vous seul. Sans clé, GUSTAVE répond en local, sans Internet."))
        c.append(reglage("sparkles", "Assistant par défaut", None, droite=deroulant([(k, n) for k, n, _m in IC.FOURNISSEURS], r["fournisseur"],
                                                                                     lambda k: (r.update(fournisseur=k), IC.sauver(r), self.toast("Assistant par défaut : " + IC.NOMS[k])), 220)))
        liens = {"claude": "https://console.anthropic.com/settings/keys", "chatgpt": "https://platform.openai.com/api-keys", "gemini": "https://aistudio.google.com/apikey"}
        for k, n, m in IC.FOURNISSEURS[1:4]:
            c.append(groupe_titre(n))
            r_ = boite(False, 8, "reglage")
            e = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True, text=r["cles"].get(k, "")); e.set_property("placeholder-text", "Clé d'API %s" % n)
            e.update_property([Gtk.AccessibleProperty.LABEL], ["Clé d'API %s" % n])
            em = Gtk.Entry(text=r["modeles"].get(k, ""), placeholder_text=m); em.set_size_request(200, -1); em.update_property([Gtk.AccessibleProperty.LABEL], ["Modèle %s" % n])
            def garder(_w=None, k=k, e=e, em=em):
                r["cles"][k] = e.get_text().strip(); r["modeles"][k] = em.get_text().strip(); IC.sauver(r); self.toast("%s enregistré" % IC.NOMS[k])
            e.connect("activate", garder); em.connect("activate", garder)
            r_.append(e); r_.append(em); r_.append(bouton("Enregistrer", None, "fantome", rappel=garder)); c.append(r_)
            def tester(k=k):
                self.toast("Test de %s…" % IC.NOMS[k])
                S.en_fond(lambda: IC.demander(k, "Réponds en un mot.", "Dis « prêt »."), lambda x: self.toast(("%s répond : %s" % (IC.NOMS[k], x.strip()[:40])) if isinstance(x, str) else "%s : %s" % (IC.NOMS[k], x)))
            c.append(reglage("key-round", "Obtenir une clé", "Gratuite avec des limites, sans carte bancaire ; à éviter pour des données sensibles" if k == "gemini" else "Sur le site de %s (facturation à l'usage, séparée de l'abonnement)" % n,
                             droite=self._deux(bouton("Tester", None, "fantome", rappel=tester), bouton("Ouvrir le site", None, "fantome", rappel=lambda u=liens[k]: S.detacher(["xdg-open", u])))))
        c.append(groupe_titre("OpenJarvis (sur ce PC)"))
        if IC.openjarvis_installe():
            eu = Gtk.Entry(text=r["openjarvis_url"], hexpand=True); eu.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse du serveur OpenJarvis"])
            eu.connect("activate", lambda w: (r.update(openjarvis_url=w.get_text().strip()), IC.sauver(r), self.toast("Adresse enregistrée")))
            r_ = boite(False, 8, "reglage"); r_.append(label("Serveur", "reglage-titre")); r_.append(eu); c.append(r_)
            c.append(reglage("play", "Démarrer le serveur OpenJarvis", "« jarvis serve » : l'atelier s'y connecte comme à ChatGPT, sans Internet",
                             droite=bouton("Démarrer", None, "fantome", rappel=lambda: S.detacher(["sh", "-c", 'export PATH="$HOME/.local/bin:$PATH"; exec jarvis serve']))))
        else:
            c.append(reglage("download", "Installer OpenJarvis", "Assistant local et libre (Ollama), sans compte ni envoi de données : volet IA › OpenJarvis › Installer", clic=lambda: S.detacher(["xiii-ia"])))

    def _deux(self, a, b):
        x = boite(False, 6); x.append(a); x.append(b); return x

    def p_suite(self, c, cle):
        from . import suite as SU
        rac = SU.racine(); L = SU.outils()
        try: ver = open(os.path.join(rac, "version-os.txt")).read().strip()
        except OSError: ver = "—"
        maj = rac == SU.UTIL
        h = boite(False, 16, "hero"); h.append(gicon_image(Gio.ThemedIcon.new("xiii-suite"), 56))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Suite XIII", "hero-grand"))
        v.append(label("%d outils hors ligne · version %s%s" % (len(L), ver, " (mise à jour)" if maj else " (livrée avec OS XIII)"), "attenue")); h.append(v)
        h.append(bouton("Ouvrir la Suite", None, "pilule", rappel=lambda: S.detacher(["xiii-suite"]))); c.append(h)
        c.append(info("Chaque outil s'ouvre dans sa propre fenêtre, sans navigateur ni connexion. Les outils partagent leurs données entre eux (projets, annuaire, échanges) "
                      "mais pas avec le site en ligne : utilisez les fichiers .xiii.json pour passer de l'un à l'autre."))
        c.append(groupe_titre("Fichiers"))
        c.append(reglage("file-json" if os.path.exists(theme.LUCIDE + "/file-json.svg") else "file", "Double-clic sur un fichier .xiii.json", "Ouvre le bon outil et importe le fichier ; une fiche projet peut aussi devenir le projet XIII de l'ordinateur"))
        c.append(reglage("folder-kanban", "Exports rangés dans le projet actif", ("Projet « %s » : 03_Documents et 06_Exports" % self.cfg["projet_actif"]) if self.cfg.get("projet_actif") else "Sans projet actif : dossier Téléchargements", clic=lambda: self.aller("projet")))
        c.append(reglage("send", "Envoyer à DOSSIER XIII", "Clic droit sur un document dans Fichiers : il rejoint le dossier en cours"))
        c.append(reglage("refresh-cw", "Convertir avec ENCODO XIII", "Clic droit sur une vidéo, un son, une image ou un PDF"))
        c.append(groupe_titre("Passerelles avec l'ordinateur"))
        c.append(reglage("palette", "Même thème pour l'ordinateur et la Suite", "Clair ou sombre choisi d'un côté s'applique de l'autre",
                         droite=interrupteur(self.cfg.get("suite_theme_commun", True), lambda v: self.regler(suite_theme_commun=v))))
        c.append(reglage("bell", "Garder les outils fermés en arrière-plan", "Rappels PLANO, échéances, messages d'équipe : notifiés même après avoir fermé l'outil (4 outils au plus)",
                         droite=interrupteur(self.cfg.get("suite_arriere_plan", True), lambda v: self.regler(suite_arriere_plan=v))))
        c.append(reglage("folder-kanban", "Fichiers s'ouvre sur le projet actif", "Avec « Récents du projet » dans les dossiers intelligents",
                         droite=interrupteur(self.cfg.get("fichiers_depart_projet", True), lambda v: self.regler(fichiers_depart_projet=v))))
        c.append(reglage("bell", "Notifications de la Suite", "Rappels, échéances et messages d'équipe en notifications"))
        c.append(reglage("mouse-pointer-2" if os.path.exists(theme.LUCIDE + "/mouse-pointer-2.svg") else "move", "Glisser-déposer", "Faites glisser des fichiers depuis Fichiers dans un outil ; ce que la Suite exporte arrive dans le projet"))
        c.append(groupe_titre("Mise à jour"))
        def mettre_a_jour():
            self.toast("Téléchargement de la Suite XIII…")
            def fond():
                from . import suite_prep
                try:
                    tmp = SU.UTIL + ".prep"
                    suite_prep.preparer(tmp, journal=lambda *_: None)
                    import shutil
                    if os.path.exists(SU.UTIL): shutil.rmtree(SU.UTIL)
                    os.rename(tmp, SU.UTIL); return True
                except Exception as e:
                    return str(e)
            S.en_fond(fond, lambda r: (self.toast("Suite XIII à jour — rouvrez les outils" if r is True else "Mise à jour impossible : %s" % r), self.aller("suite", False)))
        c.append(reglage("download", "Mettre à jour la Suite XIII", "Dernière version publiée sur suite-xiii.netlify.app (environ 30 Mo)", droite=bouton("Mettre à jour", None, "fantome", rappel=mettre_a_jour)))
        if maj:
            c.append(reglage("rotate-ccw", "Revenir à la version livrée avec OS XIII", "", droite=bouton("Revenir", None, "plat", rappel=lambda: (__import__("shutil").rmtree(SU.UTIL, ignore_errors=True), self.aller("suite", False)))))
        c.append(groupe_titre("Outils"))
        for o in L:
            c.append(reglage(None, o["nom"], o["role"], gicon=Gio.ThemedIcon.new("xiii-suite-" + o["id"]), clic=lambda o=o: S.detacher(["xiii-suite", o["id"]])))

    def p_ndi(self, c, cle):
        from . import ndi
        ok = ndi.disponible() or S.DEMO
        v_ndi = (ndi.version() if ndi.disponible() else ("NDI SDK 6.2 (démo)" if S.DEMO else None))
        h = boite(False, 16, "hero"); h.append(ico("radio-tower", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("NDI", "hero-grand"))
        v.append(label(("Runtime installé · " + (v_ndi or "")) if ok else "Runtime NDI non installé", "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Runtime NDI"))
        if not ok:
            c.append(info("Le runtime NDI est gratuit, mais sa licence ne permet pas de le livrer dans OS XIII. Il se télécharge depuis le site officiel de NDI, "
                          "puis s'installe après acceptation de son contrat de licence."))
            etat = {"dossier": None}
            zone = boite(True, 8); c.append(zone)
            def etape1():
                self.toast("Téléchargement du kit NDI…")
                S.en_fond(lambda: subprocess.run(["xiii-ndi-runtime", "telecharger"], capture_output=True, text=True),
                          lambda r: afficher_licence(r.stdout.strip()) if r.returncode == 0 else self.toast("Téléchargement impossible (connexion Internet ?)"))
            def afficher_licence(d):
                etat["dossier"] = d; vider(zone)
                txt = subprocess.run(["xiii-ndi-runtime", "licence"], capture_output=True, text=True).stdout.strip() or "Contrat de licence du NDI SDK : voir ndi.video."
                tv = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD, monospace=False); tv.get_buffer().set_text(txt)
                sc = Gtk.ScrolledWindow(min_content_height=260, max_content_height=360, propagate_natural_height=True); sc.set_child(tv); sc.add_css_class("reglage"); zone.append(sc)
                cb = Gtk.CheckButton(label="J'ai lu et j'accepte le contrat de licence NDI"); zone.append(cb)
                bi = bouton("Installer le runtime NDI", None, "pilule", rappel=lambda: installer() if cb.get_active() else self.toast("Acceptez d'abord la licence")); zone.append(bi)
            def installer():
                S.en_fond(lambda: subprocess.run(["pkexec", "xiii-ndi-runtime", "installer", etat["dossier"]], capture_output=True, text=True).returncode,
                          lambda r: (self.toast("Runtime NDI installé" if r == 0 else "Installation annulée ou impossible"), self.aller("ndi", False)))
            zone.append(reglage("download", "Installer le runtime NDI", "Téléchargement depuis downloads.ndi.tv, puis lecture du contrat de licence", droite=bouton("Commencer", None, "pilule", rappel=etape1)))
        else:
            c.append(reglage("check", "Runtime NDI", v_ndi or "", droite=label("Installé ✓", "accent")))
            c.append(reglage("trash-2", "Désinstaller le runtime NDI", "", droite=bouton("Désinstaller", None, "plat", "danger",
                             rappel=lambda: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-ndi-runtime", "retirer"]).returncode, lambda r: self.aller("ndi", False)))))
        c.append(groupe_titre("Module NDI XIII"))
        mod = os.path.exists("/opt/ndi-xiii/node_modules/electron/dist/electron") or S.DEMO
        c.append(reglage("radio-tower", "NDI XIII", "GRAPHICO, MELANGO et le son en NDI ; diffusion RTMP et SRT",
                         droite=bouton("Lancer", None, "pilule", rappel=lambda: S.detacher("xiii-ndi")) if mod else label("Absent", "attenue")))
        auto = os.path.join(GLib.get_user_config_dir(), "autostart", "xiii-ndi.desktop")
        def auto_ndi(on):
            os.makedirs(os.path.dirname(auto), exist_ok=True)
            if on: open(auto, "w").write("[Desktop Entry]\nType=Application\nName=NDI XIII\nExec=xiii-ndi\nIcon=xiii-ndi\n")
            elif os.path.exists(auto): os.unlink(auto)
        c.append(reglage("rocket", "Lancer NDI XIII à l'ouverture de session", "", droite=interrupteur(os.path.exists(auto), auto_ndi)))
        c.append(groupe_titre("Retour plateau"))
        c.append(reglage("monitor-play", "Retour plateau", "Une source NDI en plein écran : ce PC devient un écran de retour", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-retour"))))
        rr = os.path.join(GLib.get_user_config_dir(), "autostart", "xiii-retour.desktop")
        def auto_retour(on):
            os.makedirs(os.path.dirname(rr), exist_ok=True)
            if on: open(rr, "w").write("[Desktop Entry]\nType=Application\nName=Retour plateau\nExec=sh -c 'sleep 6; xiii-retour --dernier'\nIcon=xiii-retour\n")
            elif os.path.exists(rr): os.unlink(rr)
        c.append(reglage("tv", "Retour plateau au démarrage", "Dernière source en plein écran dès l'ouverture de session (PC dédié)", droite=interrupteur(os.path.exists(rr), auto_retour)))
        c.append(info("NDI passe par le réseau local : le PC et le mélangeur doivent être sur le même réseau (ou indiquez l'IP du mélangeur dans le retour plateau). "
                      "NDI® est une marque déposée de Vizrt NDI AB."))

    def p_projet(self, c, cle):
        base = os.path.expanduser("~/XIII"); cur = self.cfg.get("projet_actif", "")
        SOUS = ["01_Rushes", "02_Son", "03_Documents", "04_Graphismes", "05_Montage", "06_Exports", "07_Livraison"]
        def activer(nom):
            nom = re.sub(r'[\\/:*?"<>|]', "-", nom).strip()
            if not nom: return
            d = os.path.join(base, nom)
            for x in SOUS: os.makedirs(os.path.join(d, x), exist_ok=True)
            bm = os.path.join(GLib.get_user_config_dir(), "gtk-3.0", "bookmarks"); os.makedirs(os.path.dirname(bm), exist_ok=True)
            try: L = [l for l in open(bm).read().splitlines() if "/XIII/" not in l]
            except OSError: L = []
            L.insert(0, "file://%s Projet %s" % (GLib.uri_escape_string(d, "/", False), nom)); open(bm, "w").write("\n".join(L) + "\n")
            self.regler(projet_actif=nom); self.aller("projet", False)
        h = boite(False, 16, "hero"); h.append(ico("folder-kanban", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label(cur or "Aucun projet actif", "hero-grand"))
        v.append(label(os.path.join(base, cur).replace(os.path.expanduser("~"), "~") if cur else "Le projet actif s'affiche en haut de l'écran, avec ses dossiers prêts.", "attenue")); h.append(v)
        if cur:
            h.append(bouton("Ouvrir", "folder-open", "pilule", taille=14, rappel=lambda: S.detacher(["thunar", os.path.join(base, cur)])))
            h.append(bouton("Désactiver", None, "plat", rappel=lambda: (self.regler(projet_actif=""), self.aller("projet", False))))
        c.append(h)
        c.append(groupe_titre("Nouveau projet"))
        e = Gtk.Entry(placeholder_text="Nom du projet (ex. Concert Dôme de Paris)", hexpand=True)
        r = boite(False, 8, "reglage"); r.append(e); r.append(bouton("Créer et activer", None, "pilule", rappel=lambda: activer(e.get_text()))); c.append(r)
        e.connect("activate", lambda *_: activer(e.get_text()))
        c.append(label("Dossiers créés : " + ", ".join(SOUS), "attenue", "petit", wrap=True))
        try:
            from .widgets import dernier_lien
            o = dernier_lien("project")
            if o:
                n = (o.get("fiche") or {}).get("title") or (o.get("project") or {}).get("name")
                if n: c.append(reglage("download", "Depuis la Suite XIII : « %s »" % n, "Dernière fiche projet exportée (.xiii.json)", droite=bouton("Activer", None, "fantome", rappel=lambda n=n: activer(n))))
        except Exception:
            pass
        exist = sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))) if os.path.isdir(base) else []
        if exist:
            c.append(groupe_titre("Projets existants"))
            for d in exist:
                c.append(reglage("folder", d, None, droite=bouton("Actif" if d == cur else "Activer", "check" if d == cur else None, "fantome", rappel=lambda d=d: activer(d))))

    def p_acquisition(self, c, cle):
        from . import acquisition as A
        bm = A.cartes_blackmagic() if not S.DEMO else ["Blackmagic Design DeckLink Mini Recorder 4K"]
        pil = A.pilote_blackmagic() or S.DEMO
        h = boite(False, 16, "hero"); h.append(ico("video", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Cartes d'acquisition", "hero-grand"))
        v.append(label(" · ".join(bm) if bm else "Aucune carte Blackmagic détectée", "attenue", wrap=True)); h.append(v); c.append(h)
        c.append(groupe_titre("Entrées vidéo reconnues"))
        per = A.peripheriques_video() if not S.DEMO else [("/dev/video0", "USB Video: HDMI Capture"), ("/dev/video42", "Carte d acquisition (OS XIII)")]
        if not per: c.append(info("Aucune entrée vidéo. Les boîtiers HDMI → USB (UVC) et les webcams fonctionnent sans pilote : branchez-les, ils apparaissent ici."))
        for d, n in per:
            c.append(reglage("webcam" if d != A.VIRTUELLE else "cast", n, d + ("  · caméra virtuelle d'OS XIII" if d == A.VIRTUELLE else "  · prête à l'emploi"), droite=label("✓", "accent")))
        c.append(groupe_titre("Blackmagic DeckLink / UltraStudio / Intensity"))
        if not pil:
            c.append(info("Le pilote Blackmagic « Desktop Video » est gratuit mais ne peut pas être livré avec OS XIII. "
                          "1. Téléchargez « Desktop Video pour Linux » sur le site de Blackmagic Design (archive .tar). "
                          "2. Choisissez l'archive ci-dessous : OS XIII installe le pilote et ses dépendances, puis demande un redémarrage."))
            c.append(reglage("external-link", "Page de téléchargement Blackmagic", "blackmagicdesign.com › Support › Desktop Video",
                             droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://www.blackmagicdesign.com/support/family/capture-and-playback"]))))
            def choisir():
                d = Gtk.FileDialog(title="Archive Desktop Video (Linux)")
                ff = Gtk.FileFilter(); ff.set_name("Archive Desktop Video"); [ff.add_pattern(p) for p in ("*.tar", "*.tar.gz", "*.tgz", "*.tar.xz")]
                st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); d.set_filters(st)
                def fini(dlg, res):
                    try: f = dlg.open_finish(res).get_path()
                    except Exception: return
                    self.toast("Installation du pilote Blackmagic… (quelques minutes)")
                    S.en_fond(lambda: subprocess.run(["pkexec", "xiii-acquisition", "desktop-video", f], capture_output=True, text=True),
                              lambda r: (self.toast("Pilote installé : redémarrez le PC" if r.returncode == 0 else (r.stdout.strip().splitlines() or ["Installation annulée ou impossible"])[-1]), self.aller("acquisition", False)))
                d.open(self.win, None, fini)
            c.append(reglage("download", "Installer le pilote Desktop Video", "Depuis l'archive téléchargée chez Blackmagic", droite=bouton("Choisir l'archive…", None, "pilule", rappel=choisir)))
        else:
            c.append(reglage("check", "Pilote Desktop Video", "Installé", droite=bouton("Désinstaller", None, "plat", "danger",
                             rappel=lambda: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-acquisition", "retirer-desktop-video"]).returncode, lambda r: self.aller("acquisition", False)))))
            if os.path.exists("/usr/bin/BlackmagicDesktopVideoSetup"):
                c.append(reglage("settings", "Réglages Blackmagic", "Format vidéo, connecteur d'entrée, mise à jour du firmware", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("BlackmagicDesktopVideoSetup"))))
        c.append(groupe_titre("Pont vers la caméra virtuelle"))
        c.append(info("MELANGO XIII, OBS, les visioconférences et les navigateurs ne savent lire que des webcams. Le pont recopie l'entrée DeckLink "
                      "dans une caméra virtuelle « Carte d'acquisition (OS XIII) »."))
        if not A.camera_virtuelle() and not S.DEMO:
            c.append(reglage("cast", "Caméra virtuelle", "Module v4l2loopback (installé à la demande)",
                             droite=bouton("Installer", None, "pilule", rappel=lambda: (self.toast("Installation de la caméra virtuelle…"),
                                           S.en_fond(lambda: subprocess.run(["pkexec", "xiii-acquisition", "camera-virtuelle"], capture_output=True).returncode,
                                                     lambda r: (self.toast("Caméra virtuelle prête" if r == 0 else "Installation annulée ou impossible"), self.aller("acquisition", False)))))))
        elif not pil:
            c.append(info("Installez d'abord le pilote Desktop Video pour activer le pont."))
        else:
            n = max(1, A.nb_entrees_decklink()) if not S.DEMO else 2
            etat = {"entree": str(self.cfg.get("decklink_entree", 0)), "mode": self.cfg.get("decklink_mode", "auto")}
            c.append(reglage("plug", "Entrée de la carte", None, droite=deroulant([(str(i), "Entrée %d" % (i + 1)) for i in range(n)], etat["entree"],
                             lambda v: (etat.__setitem__("entree", v), self.regler(decklink_entree=int(v))))))
            c.append(reglage("film", "Format du signal", None, droite=deroulant(A.MODES, etat["mode"], lambda v: (etat.__setitem__("mode", v), self.regler(decklink_mode=v)))))
            actif = A.pont_actif() or (S.DEMO and False)
            def basculer(on):
                if on:
                    if not A.gst_decklink(): self.toast("Module GStreamer DeckLink absent"); return
                    A.pont_demarrer(int(etat["entree"]), etat["mode"]); self.toast("Pont actif : choisissez « Carte d'acquisition (OS XIII) » comme caméra")
                else:
                    A.pont_arreter()
                self.regler(decklink_pont=on)
            c.append(reglage("cast", "Envoyer la carte vers la caméra virtuelle", "Relancé automatiquement à l'ouverture de session",
                             droite=interrupteur(bool(actif), basculer)))

    def p_outilsprod(self, c, cle):
        cfg = self.cfg
        c.append(groupe_titre("Horloge timecode"))
        c.append(reglage("clock", "Afficher le timecode en haut de l'écran", "HH:MM:SS:II calé sur l'heure système (synchronisée par Internet)",
                         droite=interrupteur(cfg.get("timecode", False), lambda on: self.regler(timecode=on))))
        c.append(reglage("film", "Images par seconde", None, droite=deroulant([(str(f), "%s i/s" % f) for f in (24, 25, 30, 50, 60)], str(cfg.get("timecode_fps", 25)),
                                                                              lambda v: self.regler(timecode_fps=int(v)))))
        c.append(reglage("radio", "Source du timecode", "Horloge synchronisée ou LTC reçu, partagé avec la Suite XIII",
                         droite=deroulant([("horloge", "Horloge de l'ordinateur"), ("ltc", "LTC reçu (sinon horloge)")], cfg.get("timecode_source", "horloge"), lambda v: self.regler(timecode_source=v))))
        c.append(info("Pour caler plusieurs PC d'un plateau : activez « Régler l'heure automatiquement » (Heure et langue) sur chacun."))
        c.append(groupe_titre("Timecode LTC (entrée audio)"))
        c.append(reglage("audio-waveform", "Lire le timecode d'une entrée son", "LTC d'une caméra ou d'un générateur : grand affichage et widget",
                         droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-timecode"))))
        c.append(groupe_titre("Vérification des copies de rushes"))
        c.append(reglage("hash", "Vérifier une copie de cartes", "Sommes de contrôle et rapport MHL ; aussi au clic droit sur un dossier",
                         droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-somme"))))
        c.append(groupe_titre("Santé du PC"))
        c.append(reglage("heart-pulse", "Note de forme et conseils", "Mémoire, disque, température, batterie…", droite=bouton("Voir", None, "fantome", rappel=lambda: S.detacher(["xiii-bilan", "--sante"]))))

    # ================================================================== SUITE XIII
    def p_xiii(self, c, cle):
        cfg = self.cfg
        h = boite(False, 16, "hero")
        h.append(vignette("/usr/share/xiii/logos/suite-xiii-a.png", 150, 94, couvrir=False))
        v = boite(True, 4, valign=Gtk.Align.CENTER); v.append(label("OS XIII × Suite XIII", "hero-grand")); v.append(label("Outils de production audiovisuelle intégrés au système", "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Suite XIII sur ce PC"))
        c.append(reglage("layout-grid", "Outils de la Suite XIII", "Hors ligne, chacun dans sa fenêtre — fichiers .xiii.json, envoi à DOSSIER, mises à jour", clic=lambda: self.aller("suite")))
        c.append(reglage("radio-tower", "NDI", "Runtime NDI, module NDI XIII, retour plateau", clic=lambda: self.aller("ndi")))
        c.append(reglage("siren", "Tally XIII", "Tally des mélangeurs ATEM, vMix, TriCaster sur les téléphones et boîtiers des cadreurs",
                         droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-tally"))))
        c.append(groupe_titre("Mode tournage"))
        c.append(reglage("clapperboard", "Mode tournage", "Performances maximales, notifications en silence, jamais de mise en veille — pour le plateau",
                         droite=interrupteur(cfg["mode_tournage"], lambda on: self.regler(mode_tournage=on))))
        c.append(reglage("cloud-sun", "Météo de la barre des tâches", cfg["meteo_ville"], clic=lambda: self.aller("meteo")))
        c.append(reglage("sparkles", "Revoir la visite guidée", "Le tour du bureau en une minute", droite=bouton("Lancer", None, "fantome",
                         rappel=lambda: S.detacher(["xiii-ctl", "visite"]))))
        c.append(groupe_titre("Réglages d'OS XIII"))
        c.append(reglage("download", "Exporter mes réglages", "Fichier .xiii.json réutilisable sur un autre PC", droite=bouton("Exporter", None, "fantome", rappel=self.exporter)))
        c.append(reglage("plus", "Importer des réglages", "", droite=bouton("Importer", None, "fantome", rappel=self.importer)))
        c.append(reglage("rotate-ccw", "Réinitialiser l'apparence", "Thème Sombre, accent cuivre, fond XIII",
                         droite=bouton("Réinitialiser", None, "plat", "danger", rappel=lambda: self.regler(theme="sombre", accent="#f0b378", fond=config.DEFAUTS["fond"], transparence=True, animations=True))))
        c.append(reglage("globe", "Suite XIII en ligne", "suite-xiii.netlify.app", clic=lambda: S.detacher(["xdg-open", "https://suite-xiii.netlify.app/"])))

    def exporter(self):
        d = Gtk.FileDialog(title="Exporter les réglages", initial_name="reglages-os-xiii.xiii.json")
        def fini(dlg, res):
            try: f = dlg.save_finish(res)
            except Exception: return
            json.dump({"format": "os-xiii-reglages", "version": 1, "reglages": self.cfg}, open(f.get_path(), "w"), ensure_ascii=False, indent=2)
            self.toast("Réglages exportés")
        d.save(self.win, None, fini)

    def importer(self):
        d = Gtk.FileDialog(title="Importer des réglages")
        def fini(dlg, res):
            try: f = dlg.open_finish(res); data = json.load(open(f.get_path()))
            except Exception: self.toast("Fichier illisible"); return
            r = data.get("reglages", data)
            self.regler(**{k: v for k, v in r.items() if k in config.DEFAUTS and k != "ecrans"}); self.toast("Réglages importés")
        d.open(self.win, None, fini)

    def p_meteo(self, c, cle):
        e = Gtk.Entry(text=self.cfg["meteo_ville"], placeholder_text="Ville")
        zone = boite(True, 3)
        def chercher(*_):
            vider(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
            S.en_fond(geocoder, rendu, e.get_text())
        def rendu(L):
            vider(zone)
            if isinstance(L, Exception) or not L: zone.append(info("Aucune ville trouvée (connexion Internet ?).")); return
            for v in L:
                zone.append(reglage("map-pin" if os.path.exists(theme.LUCIDE + "/map-pin.svg") else "globe", v["name"], ", ".join(x for x in (v.get("admin1"), v.get("country")) if x),
                                    droite=bouton("Choisir", None, "pilule", rappel=lambda v=v: (self.regler(meteo_ville=v["name"], meteo_lat=v["latitude"], meteo_lon=v["longitude"]), self.aller("meteo", False)))))
        e.connect("activate", chercher)
        c.append(reglage("cloud-sun", "Ville actuelle", "%s (%.2f, %.2f)" % (self.cfg["meteo_ville"], self.cfg["meteo_lat"], self.cfg["meteo_lon"])))
        r = boite(False, 8, "reglage"); e.set_hexpand(True); r.append(e); r.append(bouton("Rechercher", None, "pilule", rappel=chercher)); c.append(r)
        c.append(zone)
        c.append(reglage("cloud-sun", "Afficher la météo dans la barre des tâches", "", droite=interrupteur(self.cfg["barre_meteo"], lambda on: self.regler(barre_meteo=on))))
        c.append(info("Données Open-Meteo, sans compte ni clé. Seule la ville choisie est envoyée."))
