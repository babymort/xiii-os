# OS XIII — Paramètres : applications, comptes, heure et langue, accessibilité, sécurité.
# Application développée par Matthieu Lamotte.
from .parametres_commun import *

class PagesComptes:
    # ================================================================== APPLICATIONS
    def p_apps(self, c, cle):
        from .windows import applis_windows, desinstaller as des_win
        L = applis_windows()
        c.append(groupe_titre("Applications Windows"))
        c.append(reglage("app-window", "Installer un logiciel Windows", "Double-cliquez sur un .exe ou un .msi, ou choisissez-le ici", droite=bouton("Choisir…", None, "pilule", rappel=lambda: S.detacher("xiii-windows"))))
        for a in L:
            def suppr(a=a):
                confirmer(self.win, "Désinstaller « %s » ?" % a["nom"], "Le logiciel, ses réglages et ses fichiers dans son disque C: seront supprimés.", "Désinstaller",
                          lambda _: S.en_fond(des_win, lambda r: (self.toast("%s désinstallé" % a["nom"]), self.aller("apps", False)), a))
            dr = boite(False, 6)
            dr.append(bouton(None, "folder", "plat", taille=15, tip="Ouvrir son disque C:", rappel=lambda a=a: S.detacher(["xdg-open", os.path.join(a["prefixe"], "drive_c")])))
            dr.append(bouton("Désinstaller", None, "fantome", rappel=suppr))
            gi_ = Gio.FileIcon.new(Gio.File.new_for_path(a["icone"])) if a.get("icone") and os.path.exists(a["icone"]) else None
            c.append(reglage("app-window" if not gi_ else None, a["nom"], "Application Windows · " + ("installée" if a.get("type") == "installeur" else "portable"), droite=dr, gicon=gi_))
        c.append(groupe_titre("Applications Linux"))
        e = Gtk.SearchEntry(placeholder_text="Rechercher une application"); c.append(e)
        zone = boite(True, 3); c.append(zone)
        tous = apps.toutes()
        def rendu(*_):
            vider(zone); q = e.get_text().lower()
            for a in tous:
                if q and q not in a.get_display_name().lower(): continue
                dr = boite(False, 6)
                dr.append(bouton(None, "app-window", "plat", taille=15, tip="Ouvrir", rappel=lambda a=a: apps.lancer(a)))
                if not (a.get_id() or "").startswith("xiii-"):
                    dr.append(bouton("Désinstaller", None, "fantome", rappel=lambda a=a: self.desinstaller(a)))
                else:
                    dr.append(label("Intégrée à OS XIII", "attenue", "petit"))
                zone.append(reglage(None, a.get_display_name(), a.get_description() or a.get_id(), droite=dr, gicon=a.get_icon()))
        e.connect("search-changed", rendu); rendu()

    def desinstaller(self, a):
        f = a.get_filename() or ""
        pq = S.out(["dpkg", "-S", f]).split(":")[0] if f else ""
        if not pq:
            self.toast("Impossible de trouver le paquet de cette application"); return
        def ok(_):
            self.toast("Désinstallation de %s…" % a.get_display_name())
            S.en_fond(S.admin, lambda r: (self.toast("Désinstallée" if not isinstance(r, Exception) and r[0] else "Échec"), self.aller("apps", False)),
                      ["apt-get", "remove", "-y", pq])
        confirmer(self.win, "Désinstaller « %s » ?" % a.get_display_name(), "Le paquet %s sera supprimé." % pq, "Désinstaller", ok)

    def p_defaut(self, c, cle):
        for ic, nom, mime in (("globe", "Navigateur web", "x-scheme-handler/https"), ("folder", "Fichiers", "inode/directory"),
                              ("file-text", "Éditeur de texte", "text/plain"), ("image", "Visionneuse d'images", "image/png"),
                              ("film", "Lecteur vidéo", "video/mp4"), ("headphones", "Lecteur audio", "audio/mpeg"), ("file-text", "Lecteur PDF", "application/pdf")):
            L = Gio.AppInfo.get_all_for_type(mime); d = Gio.AppInfo.get_default_for_type(mime, False)
            if not L: continue
            def poser(v, mime=mime, L=L):
                for x in L:
                    if x.get_id() == v:
                        x.set_as_default_for_type(mime)
                        if mime.startswith("x-scheme-handler/https"): x.set_as_default_for_type("x-scheme-handler/http"); x.set_as_default_for_type("text/html")
                        if mime == "image/png":
                            for m in ("image/jpeg", "image/webp", "image/gif"): x.set_as_default_for_type(m)
                        if mime == "video/mp4":
                            for m in ("video/x-matroska", "video/quicktime", "video/webm"): x.set_as_default_for_type(m)
            c.append(reglage(ic, nom, mime, droite=deroulant([(x.get_id(), x.get_display_name()) for x in L], d.get_id() if d else L[0].get_id(), poser, 260)))

    def p_autostart(self, c, cle):
        perso = os.path.join(GLib.get_user_config_dir(), "autostart"); os.makedirs(perso, exist_ok=True)
        vus = {}
        for p in sorted(glob.glob("/etc/xdg/autostart/*.desktop")) + sorted(glob.glob(perso + "/*.desktop")):
            vus[os.path.basename(p)] = p
        if not vus: c.append(info("Aucune application au démarrage."))
        for b, p in sorted(vus.items()):
            try: a = Gio.DesktopAppInfo.new_from_filename(p)
            except Exception: a = None
            if not a: continue
            kf = GLib.KeyFile()
            try: kf.load_from_file(p, GLib.KeyFileFlags.NONE); cache = kf.get_boolean("Desktop Entry", "Hidden")
            except Exception: cache = False
            def bascule(on, b=b, p=p):
                dest = os.path.join(perso, b)
                txt = open(p).read()
                txt = re.sub(r"(?m)^Hidden=.*\n?", "", txt).rstrip("\n") + ("\n" if on else "\nHidden=true\n")
                open(dest, "w").write(txt)
            c.append(reglage(None, a.get_display_name(), a.get_description() or b, droite=interrupteur(not cache, bascule), gicon=a.get_icon()))

    # ================================================================== COMPTES
    def p_compte(self, c, cle):
        u = pwd.getpwuid(os.getuid()); nom = u.pw_gecos.split(",")[0] or u.pw_name
        h = boite(False, 20, "hero"); h.append(avatar(96, nom))
        v = boite(True, 4, valign=Gtk.Align.CENTER); v.append(label(nom, "hero-grand")); v.append(label("Compte local · administrateur", "attenue")); h.append(v); c.append(h)
        c.append(reglage("image", "Votre photo", "Utilisée dans le menu Démarrer et à la connexion",
                         droite=bouton("Choisir une photo", None, "fantome", rappel=self.photo)))
        c.append(reglage("user", "Nom affiché", nom, droite=bouton("Modifier", None, "fantome", rappel=lambda: demander(self.win, "Nom affiché", "Votre nom", nom,
                         lambda n: S.en_fond(S.admin, lambda r: (self.maj_compte(), self.aller("compte", False)), ["usermod", "-c", n, u.pw_name])))))
        c.append(reglage("lock", "Options de connexion", "Mot de passe, connexion automatique", clic=lambda: self.aller("connexion")))

    def photo(self):
        d = Gtk.FileDialog(title="Choisir une photo")
        ff = Gtk.FileFilter(); ff.set_name("Images"); ff.add_mime_type("image/*")
        st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); d.set_filters(st)
        def fini(dlg, res):
            try: f = dlg.open_finish(res)
            except Exception: return
            try:
                from gi.repository import GdkPixbuf
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(f.get_path(), 256, 256, True); pb.savev(os.path.expanduser("~/.face"), "png", [], [])
            except Exception:
                shutil.copy(f.get_path(), os.path.expanduser("~/.face"))
            self.maj_compte(); self.aller("compte", False); self.toast("Photo mise à jour")
        d.open(self.win, None, fini)

    def p_connexion(self, c, cle):
        u = pwd.getpwuid(os.getuid()).pw_name
        c.append(reglage("lock", "Mot de passe", "Changer le mot de passe de votre compte", droite=bouton("Modifier", None, "fantome", rappel=lambda: self.mdp(u))))
        auto = False
        for f in glob.glob("/etc/lightdm/lightdm.conf.d/*.conf"):
            try:
                if re.search(r"^autologin-user=%s" % u, open(f).read(), re.M): auto = True
            except OSError: pass
        c.append(groupe_titre("Écran de connexion"))
        c.append(info("Au démarrage, choisissez votre compte puis connectez-vous au choix par mot de passe, empreinte ou visage "
                      "(enregistrés plus bas). Le mot de passe marche toujours. L'écran affiche votre fond d'écran et votre photo de compte."))
        c.append(reglage("monitor", "Voir l'écran de connexion", "Aperçu avec des comptes fictifs (mot de passe « xiii »), Échap ou une connexion pour quitter",
                         droite=bouton("Aperçu", None, "fantome", rappel=lambda: subprocess.Popen(["env", "XIII_DEMO=1", "xiii-accueil"]))))
        c.append(reglage("log-out", "Connexion automatique", "Ouvrir la session sans passer par l'écran de connexion au démarrage",
                         droite=interrupteur(auto, lambda on: S.en_fond(S.admin, lambda r: self.toast("Enregistré"),
                                                                       ("printf '[Seat:*]\\nautologin-user=%s\\nautologin-session=xiii\\n' > /etc/lightdm/lightdm.conf.d/60-autologin.conf" % u) if on
                                                                       else "rm -f /etc/lightdm/lightdm.conf.d/60-autologin.conf"))))
        sans = False
        try: sans = S.out(["passwd", "-S", u]).split()[1] == "NP"
        except Exception: pass
        c.append(reglage("lock-open", "Sans mot de passe", "Ouvrir la session et déverrouiller sans mot de passe (déconseillé sur un portable)",
                         droite=interrupteur(sans, lambda on: S.en_fond(S.admin, lambda r: self.toast("Compte sans mot de passe" if on else "Choisissez un mot de passe"),
                                                                      ["passwd", "-d", u]) if on else self.mdp(u))))
        c.append(reglage("timer", "Verrouillage automatique", "", clic=lambda: self.aller("alimentation")))
        # empreinte digitale
        c.append(groupe_titre("Empreinte digitale"))
        lecteur = S.DEMO or (shutil.which("fprintd-list") and "no devices" not in S.out(["fprintd-list", u], 4).lower() and S.out(["fprintd-list", u], 4).strip() != "")
        if not shutil.which("fprintd-enroll"):
            c.append(info("Le service d'empreinte (fprintd) n'est pas installé."))
        elif not lecteur:
            c.append(info("Aucun lecteur d'empreinte détecté sur ce PC."))
        else:
            doigts = [l.split("-", 1)[1].strip() if "-" in l else l.strip() for l in S.out(["fprintd-list", u], 4).splitlines() if l.strip().startswith("-")]
            c.append(reglage("fingerprint", "Empreintes enregistrées", ", ".join(NOMS_DOIGTS.get(d, d) for d in doigts) or "Aucune",
                             droite=bouton("Ajouter un doigt", None, "fantome", rappel=lambda: self.empreinte(u))))
            if doigts:
                c.append(reglage("trash-2", "Effacer mes empreintes", "", droite=bouton("Effacer", None, "plat", "danger",
                                 rappel=lambda: S.en_fond(lambda: S.sh(["fprintd-delete", u]), lambda r: self.aller("connexion", False)))))
            c.append(info("L'empreinte sert à la connexion, au déverrouillage et aux demandes administrateur."))
        # visage (webcam)
        c.append(groupe_titre("Reconnaissance du visage"))
        try:
            import importlib.util; cv = importlib.util.find_spec("cv2") is not None
        except Exception: cv = False
        modeles = all(os.path.exists("/usr/share/xiii/visage/" + m) for m in ("face_detection_yunet_2023mar.onnx", "face_recognition_sface_2021dec.onnx"))
        cam = bool(glob.glob("/dev/video[0-9]*")) or S.DEMO
        if not (cv or S.DEMO):
            def inst():
                self.toast("Installation de la reconnaissance du visage…")
                S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", "apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3-opencv python3-numpy"]).returncode,
                          lambda r: (self.toast("Installé" if r == 0 else "Installation annulée ou impossible"), self.aller("connexion", False)))
            c.append(reglage("scan-face" if os.path.exists(theme.LUCIDE + "/scan-face.svg") else "user", "Installer la reconnaissance du visage", "OpenCV, environ 100 Mo",
                             droite=bouton("Installer", None, "fantome", rappel=inst)))
        elif not modeles and not S.DEMO:
            c.append(info("Les modèles de reconnaissance sont absents : relancez une mise à jour d'OS XIII (Paramètres › Mises à jour)."))
        elif not cam:
            c.append(info("Aucune webcam détectée sur ce PC."))
        else:
            fait = os.path.exists(os.path.expanduser("~/.local/share/xiii/visage.npy"))
            c.append(reglage("scan-face" if os.path.exists(theme.LUCIDE + "/scan-face.svg") else "user", "Mon visage", "Enregistré" if fait else "Pas encore enregistré",
                             droite=bouton("Recommencer" if fait else "Enregistrer mon visage", None, "fantome", rappel=self.visage)))
            if fait:
                c.append(reglage("trash-2", "Effacer mon visage", "", droite=bouton("Effacer", None, "plat", "danger",
                                 rappel=lambda: S.en_fond(lambda: S.sh(["xiii-visage", "effacer"]), lambda r: self.aller("connexion", False)))))
            c.append(info("Avec une webcam ordinaire, une photo de vous pourrait suffire à tromper la reconnaissance : gardez un mot de passe sur un PC qui sort du bureau."))
        c.append(groupe_titre("Au verrouillage"))
        c.append(info("Tapez votre mot de passe, ou appuyez simplement sur Entrée : OS XIII regarde alors la caméra (visage), puis attend votre doigt sur le lecteur (empreinte)."))
        c.append(reglage("shield-check", "Tester le déverrouillage", "Essai comme sur l'écran verrouillé : visage, puis empreinte",
                         droite=bouton("Tester", None, "fantome", rappel=self.tester_verrou)))
        c.append(info("Quoi qu'il arrive, le mot de passe reste accepté immédiatement : la caméra ou le lecteur ne peuvent plus bloquer l'écran verrouillé."))

    def tester_verrou(self):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Test du déverrouillage", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Test du déverrouillage", "page-titre"))
        msg = label("Regardez la caméra, puis posez un doigt enregistré sur le lecteur si on vous le demande…", "attenue", wrap=True); v.append(msg)
        sp = Gtk.Spinner(spinning=True, halign=Gtk.Align.CENTER); sp.set_size_request(32, 32); v.append(sp)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Fermer", None, "fantome", rappel=d.close)); v.append(r)
        d.set_child(v); d.present()
        def essai():
            t = time.time()
            env = dict(os.environ, PAM_USER=pwd.getpwuid(os.getuid()).pw_name)
            try: rc = subprocess.run(["/usr/local/lib/xiii/verrou-biometrie"], env=env, timeout=25, capture_output=True).returncode
            except subprocess.TimeoutExpired: rc = 99
            return rc, time.time() - t
        def fin(res):
            sp.set_spinning(False); sp.set_visible(False)
            if isinstance(res, Exception): msg.set_text("Le test n'a pas pu se lancer : %s" % res); return
            rc, dt = res
            if rc == 0: msg.set_text("Reconnu en %.1f s : le déverrouillage par visage ou empreinte fonctionne." % dt)
            elif rc == 99: msg.set_text("Pas de réponse au bout de 25 s : la caméra ou le lecteur ne répond pas. Le mot de passe, lui, marche toujours.")
            else: msg.set_text("Non reconnu (%.1f s). Vérifiez l'éclairage ou réenregistrez votre visage / votre empreinte. Le mot de passe marche toujours." % dt)
        S.en_fond(essai, fin)

    def empreinte(self, u):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Empreinte digitale", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Ajouter une empreinte", "page-titre"))
        choix = list(NOMS_DOIGTS.items()); etat = {"doigt": "right-index-finger"}
        v.append(deroulant([(k, n) for k, n in choix], etat["doigt"], lambda x: etat.__setitem__("doigt", x)))
        im = ico("fingerprint", 72, "d"); v.append(im)
        msg = label("Choisissez le doigt, puis « Commencer ».", "attenue", wrap=True, xalign=0.5); v.append(msg)
        pb = Gtk.ProgressBar(); v.append(pb)
        r = boite(False, 8, halign=Gtk.Align.END)
        def lancer():
            import subprocess
            p = subprocess.Popen(["fprintd-enroll", "-f", etat["doigt"], u], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            n = [0]
            def lire(src, cond):
                l = p.stdout.readline()
                if not l: return False
                if "enroll-stage-passed" in l: n[0] += 1; pb.set_fraction(min(1, n[0] / 8)); msg.set_text("Encore… levez puis reposez le doigt.")
                elif "enroll-retry" in l or "enroll-swipe-too-short" in l or "finger-not-centered" in l: msg.set_text("Recommencez : doigt bien à plat, au centre.")
                elif "enroll-completed" in l: pb.set_fraction(1); msg.set_text("Empreinte enregistrée ✓"); GLib.timeout_add(1200, lambda: (d.close(), self.aller("connexion", False), False)[2])
                elif "enroll-failed" in l or "error" in l.lower(): msg.set_text("Échec de l'enregistrement. Réessayez.")
                return True
            GLib.io_add_watch(p.stdout, GLib.IO_IN | GLib.IO_HUP, lire)
            msg.set_text("Posez le doigt sur le lecteur.")
        r.append(bouton("Fermer", None, "fantome", rappel=d.close)); r.append(bouton("Commencer", None, "pilule", rappel=lancer)); v.append(r)
        d.set_child(v); d.present()

    def visage(self):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Reconnaissance du visage", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Enregistrer mon visage", "page-titre"))
        v.append(ico("scan-face" if os.path.exists(theme.LUCIDE + "/scan-face.svg") else "user", 72, "d"))
        msg = label("Placez-vous face à la caméra, bien éclairé, puis « Commencer ».", "attenue", wrap=True, xalign=0.5); v.append(msg)
        pb = Gtk.ProgressBar(); v.append(pb)
        r = boite(False, 8, halign=Gtk.Align.END)
        def lancer():
            p = subprocess.Popen(["xiii-visage", "enregistrer"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            def lire(src, cond):
                l = p.stdout.readline()
                if not l: return False
                if l.startswith("ETAPE "): msg.set_text(l[6:].strip())
                elif l.startswith("PROGRES "): a, b = l.split()[1:3]; pb.set_fraction(int(a) / int(b))
                elif l.startswith("ERREUR "): msg.set_text("Échec : " + l[7:].strip())
                elif l.startswith("FINI"): pb.set_fraction(1); msg.set_text("Visage enregistré"); GLib.timeout_add(1200, lambda: (d.close(), self.aller("connexion", False), False)[2])
                return True
            GLib.io_add_watch(p.stdout, GLib.IO_IN | GLib.IO_HUP, lire)
        r.append(bouton("Fermer", None, "fantome", rappel=d.close)); r.append(bouton("Commencer", None, "pilule", rappel=lancer)); v.append(r)
        d.set_child(v); d.present()

    def p_utilisateurs(self, c, cle):
        moi = pwd.getpwuid(os.getuid()).pw_name
        admins = set(grp.getgrnam("sudo").gr_mem) if "sudo" in [g.gr_name for g in grp.getgrall()] else set()
        L = [u for u in pwd.getpwall() if 1000 <= u.pw_uid < 60000 and u.pw_shell not in ("/usr/sbin/nologin", "/bin/false")] if not S.DEMO else []
        c.append(info("Chaque personne a son compte : ses fichiers, ses réglages, son thème, son mot de passe. Les comptes apparaissent sur l'écran de connexion."))
        for u in L:
            nom = u.pw_gecos.split(",")[0] or u.pw_name
            r = reglage("user", nom, "%s · %s" % (u.pw_name, "administrateur" if u.pw_name in admins else "standard") + (" · vous" if u.pw_name == moi else ""),
                        droite=None if u.pw_name == moi else bouton("Supprimer", None, "plat", "danger", rappel=lambda n=u.pw_name: self.supprimer_compte(n)))
            c.append(r)
        c.append(reglage("user-plus", "Ajouter un compte", "Pour un membre de la famille, de l'équipe, ou un compte invité", droite=bouton("Ajouter", None, "pilule", rappel=self.nouveau_compte)))

    def p_famille(self, c, cle):
        from . import parental as PA
        moi = pwd.getpwuid(os.getuid()).pw_name
        admins = set(grp.getgrnam("sudo").gr_mem) if "sudo" in [g.gr_name for g in grp.getgrall()] else set()
        L = [u for u in pwd.getpwall() if 1000 <= u.pw_uid < 60000 and u.pw_shell not in ("/usr/sbin/nologin", "/bin/false") and u.pw_name != moi and u.pw_name not in admins]
        if S.DEMO: L = [pwd.struct_passwd(("lea", "x", 1001, 1001, "Léa", "/home/lea", "/bin/bash"))]
        c.append(info("Pour les comptes standard (non administrateurs) : heures où l'ordinateur peut être utilisé, temps maximum par jour (5 min de préavis, "
                      "puis la session se ferme), sites pour adultes bloqués et recherche sûre imposée. Seul un administrateur peut changer ces réglages."))
        c.append(reglage("user-plus", "Créer un compte enfant", "Un compte standard, puis activez le contrôle parental ci-dessous", droite=bouton("Créer", None, "fantome", rappel=self.nouveau_compte)))
        inv = S.out(["/usr/local/sbin/xiii-invite", "etat"]) == "oui"
        c.append(reglage("user-round", "Session invité", "Pour prêter le PC : sans mot de passe, sans accès à vos fichiers, tout est effacé à la déconnexion.", droite=interrupteur(inv, lambda on: S.en_fond(
            lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-invite", "activer" if on else "desactiver"], capture_output=True, text=True),
            lambda r: (self.toast("Déconnectez-vous puis choisissez « Invité »" if on else "Session invité supprimée") if getattr(r, "returncode", 1) == 0 else self.toast("Non modifié. " + (getattr(r, "stderr", "") or "").strip()[-120:]), self.aller("famille", False))))))
        L = [u for u in L if u.pw_name != "invite"]
        if not L: c.append(info("Aucun compte standard pour l'instant.")); return
        conf = PA.charger(); D = PA.demandes()
        if S.DEMO: conf = {"lea": dict(PA.DEFAUT, bloquees=["steam.desktop"])}; D = [{"fichier": "x", "nom": "Minetest", "compte": "lea", "source": "flatpak:net.minetest.Minetest", "t": time.time()}]
        if D: c.append(groupe_titre("Demandes en attente"))
        for d in D:
            r_ = boite(False, 8)
            def repondre(oui, d=d):
                self.toast("Installation de « %s »…" % d["nom"] if oui else "Refus envoyé")
                S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/bin/xiii-parental", "--accorder" if oui else "--refuser", d["fichier"], d["source"]], capture_output=True).returncode,
                          lambda k: (self.toast(("« %s » est installé" % d["nom"] if oui else "Demande refusée") if k == 0 else "Rien n'a changé : installation impossible ou annulée"), self.aller("famille", False)))
            r_.append(bouton("Refuser", None, "fantome", rappel=lambda f=repondre: f(False))); r_.append(bouton("Installer", None, "fantome", rappel=lambda f=repondre: f(True)))
            c.append(reglage("download", "%s demande « %s »" % (d["compte"], d["nom"]), "%s : %s · installé pour tout l'ordinateur" % ("Flathub" if d["source"].startswith("flatpak") else "Logiciel Debian", d["source"].partition(":")[2]), droite=r_))
        for u in L:
            nom = u.pw_gecos.split(",")[0] or u.pw_name; r = json.loads(json.dumps(PA.DEFAUT)); r["accord"] = u.pw_name not in conf; r.update(conf.get(u.pw_name, {})); actif = u.pw_name in conf and r.get("on", True)
            c.append(groupe_titre(nom))
            auj = PA.usage().get(u.pw_name, 0)
            zone = boite(True, 6)
            def enregistrer(u=u, r=r, on=None):
                if on is not None: r["on"] = on
                S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/bin/xiii-parental", "--regler", u.pw_name, json.dumps(r)]).returncode,
                          lambda code: (self.toast("Contrôle parental enregistré" if code == 0 else "Non enregistré"), self.aller("famille", False)))
            c.append(reglage("shield", "Contrôle parental", "Aujourd'hui : %s devant l'écran" % PA.duree(auj) + ((" · reste %s" % PA.duree(PA.restant(u.pw_name))) if actif and PA.restant(u.pw_name) else ""),
                             droite=interrupteur(actif, lambda on, enregistrer=enregistrer: enregistrer(on=on))))
            if not actif: continue
            for k, nomk in (("semaine", "Du lundi au vendredi"), ("weekend", "Samedi et dimanche")):
                hb = boite(False, 6); de = Gtk.Entry(text=r["horaires"][k][0], width_chars=5, max_length=5); fi = Gtk.Entry(text=r["horaires"][k][1], width_chars=5, max_length=5)
                def poser(*_, k=k, de=de, fi=fi, r=r):
                    if re.fullmatch(r"\d\d:\d\d", de.get_text()) and re.fullmatch(r"\d\d:\d\d", fi.get_text()): r["horaires"][k] = [de.get_text(), fi.get_text()]
                de.connect("changed", poser); fi.connect("changed", poser); hb.append(de); hb.append(label("→", "attenue")); hb.append(fi)
                c.append(reglage("clock", nomk, "Heures où l'ordinateur peut être utilisé", droite=hb))
            dd = deroulant([("0", "Sans limite"), ("30", "30 min"), ("60", "1 h"), ("90", "1 h 30"), ("120", "2 h"), ("180", "3 h"), ("240", "4 h")], str(r.get("limite", 120)),
                           lambda v, r=r: r.__setitem__("limite", int(v)), 160)
            c.append(reglage("hourglass", "Temps d'écran par jour", "Cinq minutes de préavis, puis la session se ferme", droite=dd))
            ck = Gtk.Switch(active=r.get("web", True), valign=Gtk.Align.CENTER); ck.connect("notify::active", lambda s_, _p, r=r: r.__setitem__("web", s_.get_active()))
            c.append(reglage("globe", "Filtrage web", "Sites pour adultes bloqués et recherche sûre (Google, Bing, YouTube)", droite=ck))
            ca = Gtk.Switch(active=r.get("accord", True), valign=Gtk.Align.CENTER); ca.connect("notify::active", lambda s_, _p, r=r: r.__setitem__("accord", s_.get_active()))
            c.append(reglage("hand", "Demander avant d'installer", "Un logiciel choisi dans le Centre de logiciels attend votre accord. Un programme téléchargé à la main sur Internet n'est pas couvert.", droite=ca))
            nb = len(r.get("bloquees") or []); lb = label("%d appli%s bloquée%s" % (nb, "s" if nb > 1 else "", "s" if nb > 1 else "") if nb else "Aucune", "attenue", "petit"); hb = boite(False, 10); hb.append(lb)
            hb.append(bouton("Choisir", None, "fantome", rappel=lambda r=r, lb=lb, nom=nom: self.choisir_bloquees(r, lb, nom)))
            c.append(reglage("ban", "Applications bloquées", "Elles disparaissent du menu et ne s'ouvrent plus. Pour éviter les achats, bloquez la boutique ou le lanceur (Steam, Heroic).", droite=hb))
            sem = []
            for k_ in range(6, -1, -1):
                j = datetime.date.today() - datetime.timedelta(days=k_); sem.append("%s %s" % (["lun", "mar", "mer", "jeu", "ven", "sam", "dim"][j.weekday()], PA.duree(PA.usage(j).get(u.pw_name, 0))))
            c.append(info("Activité des 7 derniers jours : " + " · ".join(sem)))
            c.append(reglage("check", "Enregistrer ces réglages pour %s" % nom, "Un mot de passe administrateur est demandé", droite=bouton("Enregistrer", None, "pilule", rappel=enregistrer)))

    def choisir_bloquees(self, r, lb, nom):
        """Liste des applis avec une recherche ; celles qu'on ne peut pas bloquer sans en casser d'autres ne sont pas proposées."""
        from . import apps, parental as PA
        d = Gtk.Window(transient_for=self.win, modal=True, title="Applications bloquées", default_width=460, default_height=600); d.add_css_class("parametres")
        v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24); d.set_child(v)
        v.append(label("Applications bloquées pour " + nom, "gras", wrap=True)); e = Gtk.SearchEntry(placeholder_text="Rechercher une application"); v.append(e)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); z = boite(True, 2); sc.set_child(z); v.append(sc); choix = set(r.get("bloquees") or []); L = []
        for a in apps.toutes():
            i = a.get_id()
            if not PA.cible(i) and not S.DEMO: continue
            k = Gtk.CheckButton(active=i in choix); x = boite(False, 10); x.append(gicon_image(a.get_icon(), 22)); x.append(label(a.get_display_name(), ellipsize=True)); k.set_child(x)
            k.connect("toggled", lambda w, i=i: (choix.add if w.get_active() else choix.discard)(i)); z.append(k); L.append((sans_accents(a.get_display_name().lower()), k))
        e.connect("search-changed", lambda w: [k.set_visible(sans_accents(w.get_text().lower().strip()) in n) for n, k in L])
        def garder():
            r["bloquees"] = sorted(choix); n = len(choix); lb.set_text("%d appli%s, à enregistrer" % (n, "s" if n > 1 else "") if n else "Aucune, à enregistrer"); d.close()
        b = boite(False, 8, halign=Gtk.Align.END); b.append(bouton("Annuler", None, "fantome", rappel=d.close)); b.append(bouton("Garder ce choix", None, "pilule", rappel=garder)); v.append(b); d.present()

    def nouveau_compte(self):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Nouveau compte", default_width=440); d.add_css_class("parametres")
        v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Nouveau compte", "page-titre"))
        nom = Gtk.Entry(placeholder_text="Nom complet"); ident = Gtk.Entry(placeholder_text="Identifiant (minuscules, sans espace)")
        a = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Mot de passe (vide = sans mot de passe)")
        adm = Gtk.CheckButton(label="Administrateur (peut installer des logiciels et changer les réglages du système)")
        def auto(*_):
            if not ident.get_text() or getattr(ident, "_auto", False):
                ident.set_text(re.sub(r"[^a-z0-9]", "", sans_accents(nom.get_text().lower().split(" ")[0]))[:24]); ident._auto = True
        nom.connect("changed", auto)
        msg = label("", "attenue", "petit")
        for w in (nom, ident, a, adm, msg): v.append(w)
        def ok(*_):
            i = ident.get_text().strip()
            if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", i): msg.set_text("Identifiant invalide."); return
            cmd = "useradd -m -s /bin/bash -c %s -G audio,video,plugdev,netdev,bluetooth,kvm,dialout%s %s" % (shlex.quote(nom.get_text().strip() or i), ",sudo" if adm.get_active() else "", i)
            cmd += " && " + ("printf '%%s:%%s\\n' %s %s | chpasswd" % (i, shlex.quote(a.get_text())) if a.get_text() else "passwd -d " + i)
            S.en_fond(S.admin, lambda r: (d.close(), self.toast("Compte créé" if r[0] else "Échec : " + r[1][-80:]), self.aller("utilisateurs", False)), cmd)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Créer", None, "pilule", rappel=ok)); v.append(r)
        d.set_child(v); d.present()

    def supprimer_compte(self, n):
        confirmer(self.win, "Supprimer le compte « %s » ?" % n, "Ses fichiers personnels seront supprimés. Cette action est définitive.", "Supprimer",
                  lambda: S.en_fond(S.admin, lambda r: (self.toast("Compte supprimé" if r[0] else "Échec"), self.aller("utilisateurs", False)), ["userdel", "-r", n]))

    def bloc_console(self, c):
        """Jeux à la manette : ouverture, jaquettes ScreenScraper."""
        from . import scraper
        c.append(groupe_titre("Jeux à la manette"))
        c.append(reglage("gamepad-2", "Jeux à la manette", "Toutes vos consoles en plein écran, à la manette (mode Gaming)", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-console"))))
        c.append(reglage("folder", "Dossier des jeux", "~/Jeux — un sous-dossier par console, BIOS dans ~/Jeux/bios", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["thunar", os.path.expanduser("~/Jeux")]))))
        cf = scraper.conf()
        c.append(groupe_titre("Jaquettes et fiches des jeux"))
        c.append(info("Sans compte : jaquettes et captures libres (libretro-thumbnails), pour les jeux dont le fichier porte son nom officiel. "
                      "Avec ScreenScraper : jaquettes, captures, année, genre, éditeur, joueurs et résumé en français, même pour les fichiers mal nommés. "
                      "ScreenScraper demande un compte gratuit (screenscraper.fr) et des identifiants développeur, à demander sur leur forum."))
        champs = {}
        for k, t, secret in (("ssid", "Identifiant ScreenScraper", False), ("sspassword", "Mot de passe ScreenScraper", True),
                             ("devid", "Identifiant développeur", False), ("devpassword", "Mot de passe développeur", True)):
            e = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry()
            e.set_text(cf.get(k, "")); e.set_size_request(260, -1); champs[k] = e
            c.append(reglage("key-round" if secret else "user", t, None, droite=e))
        def sauver():
            scraper.enregistrer_conf({k: e.get_text().strip() for k, e in champs.items()}); self.toast("Identifiants ScreenScraper enregistrés")
        c.append(reglage("save", "Enregistrer", "Les jaquettes se récupèrent depuis le menu de « Jeux à la manette »", droite=bouton("Enregistrer", None, "fantome", rappel=sauver)))
        c.append(reglage("external-link", "Créer un compte ScreenScraper", "screenscraper.fr", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://www.screenscraper.fr/membreinscription.php"]))))
        c.append(groupe_titre("Steam"))

    def mdp(self, u):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Mot de passe", default_width=420); d.add_css_class("parametres")
        v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Nouveau mot de passe", "page-titre"))
        a = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Nouveau mot de passe"); b = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Confirmer")
        msg = label("", "attenue", "petit"); v.append(a); v.append(b); v.append(msg)
        r = boite(False, 8, halign=Gtk.Align.END)
        def ok(*_):
            if len(a.get_text()) < 4: msg.set_text("4 caractères minimum."); return
            if a.get_text() != b.get_text(): msg.set_text("Les mots de passe ne correspondent pas."); return
            S.en_fond(lambda: S.admin(["chpasswd"], entree="%s:%s\n" % (u, a.get_text())), lambda r: (d.close(), self.toast("Mot de passe modifié" if not isinstance(r, Exception) and r[0] else "Échec")))
        r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Enregistrer", None, "pilule", rappel=ok)); v.append(r)
        d.set_child(v); d.present()

    # ================================================================== HEURE ET LANGUE
    def p_heure(self, c, cle):
        n = label("", "hero-grand")
        h = boite(False, 16, "hero"); h.append(ico("clock", 40, "c")); h.append(n); c.append(h)
        def tic():
            if n.get_root() is None: return False
            d = datetime.datetime.now(); n.set_text(d.strftime("%H:%M:%S") + "  ·  " + d.strftime("%d/%m/%Y")); return True
        tic(); GLib.timeout_add_seconds(1, tic)
        c.append(reglage("refresh-cw", "Régler l'heure automatiquement", "Synchronisation par Internet (NTP)",
                         droite=interrupteur(S.ntp(), lambda on: S.en_fond(S.admin, None, ["timedatectl", "set-ntp", "true" if on else "false"]))))
        # réglage à la main (plateau sans Internet) : la synchronisation automatique est coupée d'abord
        man = boite(False, 8, valign=Gtk.Align.CENTER)
        d0 = datetime.datetime.now()
        e_date = Gtk.Entry(text=d0.strftime("%d/%m/%Y"), width_chars=10); e_h = Gtk.Entry(text=d0.strftime("%H:%M:%S"), width_chars=8)
        def appliquer_heure():
            try: d = datetime.datetime.strptime(e_date.get_text().strip() + " " + e_h.get_text().strip(), "%d/%m/%Y %H:%M:%S")
            except ValueError:
                try: d = datetime.datetime.strptime(e_date.get_text().strip() + " " + e_h.get_text().strip(), "%d/%m/%Y %H:%M")
                except ValueError: self.toast("Format attendu : 27/11/2026 et 14:30 (ou 14:30:00)"); return
            # la synchronisation automatique met un instant à s'arrêter (sinon « Automatic time synchronization is enabled ») ;
            # sans timesyncd, « set-ntp » échoue : on continue quand même, et « date -s » prend le relais si timedatectl refuse
            t = d.strftime("%Y-%m-%d %H:%M:%S")
            cmd = ("timedatectl set-ntp false 2>/dev/null; systemctl stop systemd-timesyncd chrony ntpsec 2>/dev/null; "
                   "for i in 1 2 3 4 5; do timedatectl set-time '%s' 2>/tmp/xiii-heure.err && break; sleep 1; done "
                   "|| date -s '%s' >/dev/null; hwclock --systohc 2>/dev/null; true") % (t, t)
            def fin(r):
                ecart = abs((datetime.datetime.now() - d).total_seconds())
                self.toast("Date et heure réglées : " + datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S") if ecart < 120
                           else "Réglage impossible : %s" % ((r[1] if not isinstance(r, Exception) else str(r)) or "mot de passe refusé ?")[-120:])
                self.aller(cle, False)
            S.en_fond(S.admin, fin, cmd)
        man.append(e_date); man.append(e_h); man.append(bouton("Régler", None, "pilule", rappel=appliquer_heure))
        c.append(reglage("calendar-clock" if os.path.exists(theme.LUCIDE + "/calendar-clock.svg") else "calendar", "Régler la date et l'heure à la main",
                         "Coupe la synchronisation automatique (plateau sans Internet, horloge à caler sur un timecode…)", droite=man))
        fz = S.fuseaux()
        dd = deroulant([(z, z.replace("_", " ")) for z in fz], S.fuseau(), lambda v: S.en_fond(S.admin, lambda r: self.toast("Fuseau horaire : " + v), ["timedatectl", "set-timezone", v]), 300, recherche=True)
        c.append(reglage("globe", "Fuseau horaire", "", droite=dd))
        c.append(reglage("clock", "Format 24 heures", "", droite=interrupteur(self.cfg["horloge_24h"], lambda on: self.regler(horloge_24h=on))))

    def p_langue(self, c, cle):
        cur = os.environ.get("LANG", "fr_FR.UTF-8")
        c.append(reglage("languages", "Langue d'affichage", "Appliquée à la prochaine connexion",
                         droite=deroulant([("fr_FR.UTF-8", "Français (France)"), ("fr_BE.UTF-8", "Français (Belgique)"), ("fr_CA.UTF-8", "Français (Canada)"),
                                           ("fr_CH.UTF-8", "Français (Suisse)"), ("en_US.UTF-8", "English (US)"), ("en_GB.UTF-8", "English (UK)"),
                                           ("es_ES.UTF-8", "Español"), ("de_DE.UTF-8", "Deutsch"), ("it_IT.UTF-8", "Italiano")], cur,
                                          lambda v: S.en_fond(S.admin, lambda r: self.toast("Langue enregistrée — reconnectez-vous"),
                                                              "sed -i 's/^# *%s/%s/' /etc/locale.gen && locale-gen && localectl set-locale LANG=%s" % (v.replace(".", "\\."), v.replace(".", "\\."), v)), 260)))
        c.append(reglage("languages", "Interface d'OS XIII", "Anglais partiel ; s'applique au prochain lancement des applis",
                         droite=deroulant([("", "Comme la langue du système"), ("fr", "Français"), ("en", "English")], self.cfg.get("langue", ""), lambda v: self.regler(langue=v), 220)))
        c.append(reglage("keyboard", "Clavier", "Disposition et raccourcis", clic=lambda: self.aller("clavier")))

    # ---- Phase L : aides (vision, audition, saisie)
    def p_vision(self, c, cle):
        from . import acces as AC
        e = AC.etat()
        c.append(groupe_titre("Lecteur d'écran"))
        c.append(reglage("speech" if os.path.exists(theme.LUCIDE + "/speech.svg") else "volume-2", "Lire l'écran à voix haute (Orca)",
                         "Annonce les fenêtres, boutons et textes sous le focus clavier. Super + Alt + S partout, même sans voir l'écran." if e["orca_installe"] else "Orca n'est pas installé sur cette édition : Applications › Logiciels › « orca ».",
                         droite=interrupteur(e["lecteur_ecran"], lambda on: AC.lecteur(on)) if e["orca_installe"] else None))
        c.append(groupe_titre("Loupe"))
        c.append(reglage("zoom-in", "Zoomer autour du pointeur", "Super + = zoomer, Super + - dézoomer, Super + Alt + M couper",
                         droite=bouton("Essayer", None, "fantome", rappel=lambda: S.detacher(["wtype", "-M", "logo", "-M", "alt", "-k", "m", "-m", "alt", "-m", "logo"]))))
        c.append(groupe_titre("Lisibilité"))
        c.append(reglage("contrast", "Contraste renforcé", "Super + Alt + C. Bordures marquées, texte plus gras, avec n'importe quel thème",
                         droite=interrupteur(self.cfg.get("contraste", False), lambda on: self.regler(contraste=on))))
        c.append(reglage("sun", "Thème Plein soleil", "Contraste maximal (noir sur blanc)", clic=lambda: self.regler(theme="soleil")))
        c.append(reglage("type", "Taille du texte", "%d %%" % round(self.cfg["taille_texte"] * 100), clic=lambda: self.aller("texte")))
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "", clic=lambda: self.aller("curseur")))
        c.append(reglage("wand-sparkles", "Réduire les animations", "Rien ne bouge ni ne clignote à l'écran",
                         droite=interrupteur(not self.cfg["animations"], lambda on: self.regler(animations=not on))))

    def p_audition(self, c, cle):
        from . import acces as AC
        c.append(groupe_titre("Sous-titres en direct"))
        c.append(reglage("captions", "Sous-titrer ce qui se dit", "Super + Ctrl + L. Vidéos, visios, appels : le texte s'affiche en bas de l'écran, "
                         "par-dessus toutes les fenêtres. Tout est reconnu sur ce PC, rien n'est envoyé.",
                         droite=bouton("Arrêter" if AC.actif_st() else "Lancer", None, "fantome", rappel=lambda: (S.detacher(["xiii-acces", "--soustitres"]), GLib.timeout_add(800, lambda: (self.aller(cle, False), False)[1])))))
        c.append(reglage("audio-lines", "Ce qu'on sous-titre", "",
                         droite=deroulant([("pc", "Le son du PC"), ("micro", "Le micro (personne en face)")], self.cfg.get("soustitres_source", "pc"), lambda v: self.regler(soustitres_source=v), 230)))
        c.append(reglage("type", "Taille des sous-titres", "", droite=dim(curseur(self.cfg.get("soustitres_taille", 28), lambda v: self.regler(soustitres_taille=int(v)), 18, 56, 2, 400), 260)))
        c.append(info("La reconnaissance est en français. Le copier, en haut à droite des sous-titres, met toute la transcription dans le presse-papiers."))
        # reconnaissance des sons (modèle YAMNet, sur ce PC)
        from . import ecoute_sons as ES
        c.append(groupe_titre("Reconnaissance des sons"))
        if not os.path.exists(ES.MODELE):
            c.append(info("Le modèle de reconnaissance des sons n'est pas encore installé : faites une mise à jour d'OS XIII (Paramètres › Mises à jour)."))
        else:
            c.append(reglage("ear", "Prévenir quand un son est reconnu", "Notification et écran qui clignote : sonnette, bébé, alarme incendie… Le micro écoute en continu ; "
                             "tout est reconnu sur ce PC, aucun son n'est enregistré ni envoyé", droite=interrupteur(self.cfg.get("sons_actif", False), lambda on: self.regler(sons_actif=on))))
            actives = set(self.cfg.get("sons_categories") or ES.DEFAUT)
            g = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=4)
            for k, (nom, _ic, _c) in ES.CATEGORIES.items():
                cb = Gtk.CheckButton(label=nom, active=k in actives)
                def bascule(w, k=k):
                    a = set(self.cfg.get("sons_categories") or ES.DEFAUT); (a.add if w.get_active() else a.discard)(k); self.regler(sons_categories=sorted(a))
                cb.connect("toggled", bascule); g.append(cb)
            c.append(g)
        c.append(groupe_titre("Son"))
        c.append(reglage("volume-2", "Son mono, sons d'alerte, volume", "", clic=lambda: self.aller("son")))
        c.append(reglage("bell", "Notifications", "Durée d'affichage, ne pas déranger", clic=lambda: self.aller("notifications")))

    def p_saisie(self, c, cle):
        from . import acces as AC
        e = AC.etat()
        c.append(groupe_titre("Contrôle vocal"))
        c.append(reglage("mic-vocal", "Piloter l'ordinateur à la voix", "Super + Alt + V. « Clique sur Enregistrer », « tape bonjour », « défile vers le bas », « ferme la fenêtre », "
                         "« ouvre Fichiers », « arrête l'écoute »… Reconnu sur ce PC, hors ligne",
                         droite=bouton("Activer / couper", None, "fantome", rappel=lambda: S.detacher("xiii-controle-vocal"))))
        c.append(groupe_titre("Clavier"))
        rem = os.path.exists("/etc/keyd/xiii-remanentes.conf")
        c.append(reglage("keyboard", "Touches rémanentes", "Maj, Ctrl, Alt et Super restent appuyées jusqu'à la touche suivante",
                         droite=interrupteur(rem, lambda on: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-touches-remanentes", "on" if on else "off"]).returncode,
                                                                       lambda r: self.toast(("Touches rémanentes activées" if on else "Touches rémanentes désactivées") if r == 0 else "Non modifié")))))
        try: lentes = int(__import__("json").load(open("/etc/xiii/clavier.json")).get("lentes") or 0)
        except Exception: lentes = 0
        CHOIX = [(0, "Désactivées"), (200, "0,2 s"), (400, "0,4 s"), (700, "0,7 s"), (1000, "1 s")]
        dl = Gtk.DropDown.new_from_strings([n for _v, n in CHOIX]); dl.set_selected(min(range(len(CHOIX)), key=lambda i: abs(CHOIX[i][0] - lentes)))
        dl.connect("notify::selected", lambda d, _p: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-clavier-reglage", "lentes", str(CHOIX[d.get_selected()][0])]).returncode,
                                                              lambda r: self.toast("Touches lentes : " + CHOIX[d.get_selected()][1] if r == 0 else "Non modifié")))
        c.append(reglage("keyboard", "Touches lentes", "Une touche ne compte que si elle reste appuyée ce temps-là (évite les frappes accidentelles)", droite=dl))
        c.append(groupe_titre("Dictée partout"))
        c.append(reglage("mic", "Écrire en parlant", "Super + Alt + H dans n'importe quelle application : parlez, le texte s'écrit là où est le curseur. "
                         "Dites « virgule », « point », « à la ligne », « point d'interrogation ». Hors ligne.",
                         droite=bouton("Essayer", None, "fantome", rappel=lambda: S.detacher(["xiii-acces", "--dicter"]))))
        c.append(reglage("audio-lines", "Commandes vocales", "Super + H : « ouvre CONDUCO », « mode production », « cherche les vidéos de cette semaine »",
                         droite=bouton("Essayer", None, "fantome", rappel=lambda: S.detacher(["xiii-voix"]))))
        c.append(groupe_titre("Clavier visuel"))
        c.append(reglage("keyboard", "Clavier à l'écran", "Super + Alt + K. Pour un écran tactile, ou si le clavier est difficile à utiliser"
                         if e["clavier_installe"] else "wvkbd n'est pas installé sur cette édition",
                         droite=interrupteur(e["clavier_visuel"], lambda on: AC.clavier(on)) if e["clavier_installe"] else None))
        c.append(groupe_titre("Traduction"))
        c.append(reglage("languages", "Traduire le texte sélectionné", "Super + Alt + T : sélectionnez un texte dans n'importe quelle appli, "
                         "l'IA choisie en haut de l'écran le traduit (français ↔ anglais). Le texte part vers cette IA.",
                         droite=bouton("Essayer", None, "fantome", rappel=lambda: S.detacher(["xiii-acces", "--traduire"]))))
        c.append(groupe_titre("Tous les raccourcis d'accessibilité"))
        for k, t in AC.RACCOURCIS:
            r = boite(False, 12, "reglage"); r.append(label(k, "gras", width_chars=24)); r.append(label(t, "attenue", wrap=True)); c.append(r)

    # ================================================================== ACCESSIBILITÉ
    def p_effets(self, c, cle):
        cfg = self.cfg
        def leger(on):
            self.regler(vieux_pc=on, animations=not on, transparence=not on)
        c.append(reglage("feather" if os.path.exists(theme.LUCIDE + "/feather.svg") else "gauge", "Mode léger (vieux PC)",
                         "Sans transparence ni animation, état du réseau et de la batterie relu moins souvent. Activé tout seul sur les PC de 3 Go ou moins.",
                         droite=interrupteur(cfg.get("vieux_pc", False), leger)))
        c.append(reglage("sparkles", "Effets de transparence", "", droite=interrupteur(cfg["transparence"], lambda on: self.regler(transparence=on))))
        c.append(reglage("wand-sparkles", "Effets d'animation", "", droite=interrupteur(cfg["animations"], lambda on: self.regler(animations=on))))
        c.append(reglage("contrast", "Contraste renforcé", "Texte atténué et bordures plus marqués, texte en demi-gras — avec n'importe quel thème",
                         droite=interrupteur(cfg.get("contraste", False), lambda on: self.regler(contraste=on))))
        c.append(reglage("sun", "Thème Plein soleil", "Contraste maximal pour l'extérieur ou une vue fatiguée", clic=lambda: self.regler(theme="soleil")))
        c.append(reglage("rows-3" if os.path.exists(theme.LUCIDE + "/rows-3.svg") else "list", "Densité", "Aérée : cibles plus grandes, plus faciles à toucher",
                         droite=deroulant([("compact", "Compacte"), ("normal", "Normale"), ("aere", "Aérée")], cfg.get("densite", "normal"), lambda v: self.regler(densite=v), 160)))
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "", clic=lambda: self.aller("curseur")))

    # ================================================================== SÉCURITÉ
    def p_parefeu(self, c, cle):
        """Qui peut se connecter à ce PC : pare-feu activé par défaut, exceptions nommées, ouvertes au réseau local seulement."""
        on = S.pare_feu()
        if on is None: c.append(info("Le pare-feu n'est pas installé.")); return
        try: E = json.load(open("/etc/xiii/parefeu.json"))
        except Exception: E = {"exceptions": {}, "ouvert": {}}
        if S.DEMO: E = {"actif": True, "ouvert": {"envoi": True, "kdeconnect": True, "ndi": True, "decouverte": True, "tally": True},
                        "exceptions": {"decouverte": {"nom": "Découverte des appareils", "description": "Imprimantes, NAS (mDNS)", "ports": ["5353/udp"]},
                                       "envoi": {"nom": "Envoyer à proximité / LocalSend", "description": "Recevoir des fichiers", "ports": ["53317/tcp"]},
                                       "ssh": {"nom": "Connexion à distance (SSH)", "description": "Ligne de commande à distance", "ports": ["22/tcp"]}}}
        h = boite(False, 16, "hero"); h.append(ico("shield-check" if on else "shield-alert", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Ce PC est protégé" if on else "Pare-feu désactivé", "hero-grand"))
        v.append(label("Personne ne peut se connecter à cet ordinateur, sauf les exceptions ci-dessous — et seulement depuis votre réseau local, jamais depuis Internet." if on
                       else "Tout le monde sur le réseau peut tenter de se connecter aux services de ce PC.", "attenue", wrap=True)); h.append(v)
        h.append(interrupteur(bool(on), lambda val: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-parefeu", "activer" if val else "desactiver"]).returncode,
                                                            lambda r: self.aller("parefeu", False))))
        c.append(h)
        c.append(groupe_titre("Qui peut se connecter à ce PC"))
        for k, x in (E.get("exceptions") or {}).items():
            ouvert = bool((E.get("ouvert") or {}).get(k))
            c.append(reglage("door-open" if ouvert and os.path.exists(theme.LUCIDE + "/door-open.svg") else ("unlock" if ouvert else "lock"), x["nom"],
                             "%s · %s" % (x["description"], ", ".join(x["ports"])),
                             droite=interrupteur(ouvert, lambda val, k=k: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-parefeu", "ouvrir" if val else "fermer", k]).returncode,
                                                                                   lambda r: (self.toast("Exception %s" % ("ouverte" if val else "fermée")) if r == 0 else self.toast("Annulé"), self.aller("parefeu", False))))))
        c.append(groupe_titre("En ce moment, à l'écoute sur ce PC"))
        L = []
        for l in (S.out(["ss", "-tulnpH"]) if not S.DEMO else "tcp LISTEN 0 128 0.0.0.0:53317 0.0.0.0:* users:((\"python3\",pid=1,fd=3))").splitlines():
            p = l.split()
            if len(p) < 5: continue
            adr = p[4]; port = adr.rsplit(":", 1)[-1]
            if adr.startswith(("127.", "[::1]", "::1")) or "%lo" in adr: continue
            m = re.search(r'\(\("([^"]+)"', l); L.append((p[0], port, m.group(1) if m else "service du système"))
        vus = set()
        for proto, port, qui in L:
            if (proto, port) in vus: continue
            vus.add((proto, port))
            c.append(reglage("radio", "%s — port %s/%s" % (qui, port, proto), "Écoute sur le réseau" + ("" if on else " (aucun filtrage)")))
        if not L: c.append(info("Aucun service n'attend de connexion venant du réseau."))
        c.append(info("Les applications qui se connectent vers l'extérieur (navigateur, Suite XIII, mises à jour, ATEM, NDI en réception) ne sont jamais bloquées."))

    def p_antivol(self, c, cle):
        """Antivol : verrouiller, afficher un message, faire sonner, localiser ce PC depuis son téléphone (canal ntfy privé)."""
        on = bool(self.cfg.get("antivol")); canal = self.cfg.get("antivol_canal") or ""
        serveur = (self.cfg.get("antivol_serveur") or "https://ntfy.sh").rstrip("/")
        h = boite(False, 16, "hero"); h.append(ico("map-pin", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Antivol", "hero-grand"))
        v.append(label("Si ce PC est perdu ou volé : le verrouiller, afficher un message, le faire sonner ou le localiser depuis votre téléphone.", "attenue", wrap=True)); h.append(v)
        def basculer(val):
            kw = {"antivol": val}
            if val and not canal:
                import secrets as _s
                kw["antivol_canal"] = "xiii-" + "".join(ch for ch in _s.token_urlsafe(24) if ch.isalnum())[:24]
            self.regler(**kw); GLib.timeout_add(300, lambda: (self.aller("antivol", False), False)[1])
        h.append(interrupteur(on, basculer)); c.append(h)
        if not on:
            c.append(info("Aucun compte nécessaire. OS XIII écoute un canal privé (24 caractères aléatoires) sur le service gratuit ntfy.sh, ou sur votre propre serveur ntfy.")); return
        url = "%s/%s" % (serveur, canal)
        chemin = os.path.join(GLib.get_user_cache_dir(), "xiii", "antivol-qr.png"); os.makedirs(os.path.dirname(chemin), exist_ok=True)
        S.sh(["qrencode", "-o", chemin, "-s", "8", "-m", "2", url])
        q = boite(False, 18, "carte")
        if os.path.exists(chemin): q.append(vignette(chemin, 200, 200, couvrir=False))
        t = boite(True, 6, valign=Gtk.Align.CENTER)
        t.append(label("Sur votre téléphone", "gras"))
        t.append(label("Installez l'application gratuite « ntfy » et abonnez-vous à ce canal en scannant le code (ou ouvrez l'adresse dans un navigateur). Gardez cette adresse secrète.", "petit", "attenue", wrap=True))
        t.append(label(url, "mono", "petit", selectable=True, wrap=True))
        t.append(label("Écrivez dans le canal : verrouiller · message <texte> · sonner · localiser · etat", "petit", "accent", wrap=True))
        q.append(t); c.append(q)
        c.append(reglage("send", "Envoyer un message d'essai", "Vérifie que le téléphone le reçoit",
                         droite=bouton("Essayer", None, "pilule", rappel=lambda: S.en_fond(lambda: subprocess.run(["xiii-antivol", "--essai"], capture_output=True).returncode,
                                                                                         lambda r: self.toast("Message envoyé ✓" if r == 0 else "Envoi impossible (connexion ?)")))))
        e = Gtk.Entry(text=self.cfg.get("antivol_serveur", ""), placeholder_text="https://ntfy.sh (par défaut)"); e.connect("activate", lambda w: self.regler(antivol_serveur=w.get_text().strip()))
        c.append(reglage("server", "Serveur ntfy", "Votre propre serveur (NAS…) : plus privé", droite=dim(e, 260)))
        c.append(reglage("refresh-cw", "Changer d'adresse secrète", "L'ancienne cesse de fonctionner",
                         droite=bouton("Changer", None, "fantome", rappel=lambda: (self.regler(antivol_canal=""), basculer(True)))))
        c.append(info("La position est approximative (déduite de l'adresse Internet, souvent la ville) ; la liste des réseaux Wi-Fi visibles est jointe pour la police ou l'assurance. "
                      "L'ordinateur doit être allumé et connecté à Internet. Chiffrez le disque à l'installation pour que vos fichiers restent illisibles."))

    def p_permissions(self, c, cle):
        """Permissions des applis : qui utilise la caméra et le micro en ce moment ; caméra, micro, fichiers, réseau des applis Flathub."""
        c.append(groupe_titre("En ce moment"))
        qui = {"camera": set(), "micro": set()}
        if S.DEMO: qui = {"camera": {"OBS Studio"}, "micro": {"Firefox"}}
        else:
            for d in glob.glob("/dev/video*"):
                for pid in os.listdir("/proc"):
                    if not pid.isdigit(): continue
                    try:
                        if any(os.readlink("/proc/%s/fd/%s" % (pid, fd)) == d for fd in os.listdir("/proc/%s/fd" % pid)):
                            qui["camera"].add(open("/proc/%s/comm" % pid).read().strip())
                    except OSError: pass
            for l in S.out(["pactl", "list", "source-outputs"]).splitlines():
                if "application.name" in l: qui["micro"].add(l.split("=", 1)[1].strip().strip('"'))
        c.append(reglage("camera", "Caméra", ", ".join(sorted(qui["camera"])) or "Personne ne l'utilise"))
        c.append(reglage("mic", "Micro", ", ".join(sorted(qui["micro"])) or "Personne ne l'utilise"))
        c.append(groupe_titre("Applications Flathub (isolées)"))
        apps_f = []
        if S.DEMO: apps_f = [("com.spotify.Client", "Spotify"), ("org.signal.Signal", "Signal")]
        elif shutil.which("flatpak"):
            apps_f = [tuple(l.split("\t")[:2]) for l in S.out(["flatpak", "list", "--app", "--columns=application,name"]).splitlines() if "\t" in l]
        if not apps_f: c.append(info("Aucune application Flathub installée."))
        for app_id, nom in apps_f:
            perm = S.out(["flatpak", "info", "--show-permissions", app_id]) if not S.DEMO else "sockets=pulseaudio;\ndevices=all;\nfilesystems=home;\nshared=network;"
            ov = S.out(["flatpak", "override", "--user", "--show", app_id]) if not S.DEMO else ""
            def a(mot, txt): return re.search(r"(^|;|=)%s(;|$)" % re.escape(mot), txt, re.M) is not None
            etat = {"camera": a("all", perm.split("devices=")[-1].split("\n")[0] if "devices=" in perm else "") and not a("!all", ov),
                    "micro": a("pulseaudio", perm) and not a("!pulseaudio", ov),
                    "fichiers": (a("home", perm) or a("host", perm)) and not (a("!home", ov) or a("!host", ov)),
                    "reseau": a("network", perm) and "network" not in ov.split("unshare=")[-1] if "unshare=" in ov else a("network", perm)}
            d = boite(False, 4)
            for k, ic, tip, on_, off_ in (("camera", "camera", "Caméra et périphériques", ["--device=all"], ["--nodevice=all"]),
                                          ("micro", "mic", "Micro et son", ["--socket=pulseaudio"], ["--nosocket=pulseaudio"]),
                                          ("fichiers", "folder", "Vos fichiers", ["--filesystem=home"], ["--nofilesystem=home", "--nofilesystem=host"]),
                                          ("reseau", "globe", "Internet", ["--share=network"], ["--unshare=network"])):
                b = Gtk.ToggleButton(active=bool(etat[k]), tooltip_text=tip); b.set_child(ico(ic, 16, "c" if etat[k] else "d")); b.add_css_class("plat")
                b.connect("toggled", lambda w, app_id=app_id, on_=on_, off_=off_: S.en_fond(S.sh, lambda r: self.toast("Réglé — relancez l'application"),
                                                                                        ["flatpak", "override", "--user"] + (on_ if w.get_active() else off_) + [app_id]))
                d.append(b)
            c.append(reglage("package", nom, app_id, droite=d))
        c.append(groupe_titre("Suite XIII"))
        c.append(reglage("app-window", "Caméra et micro dans les outils de la Suite", "Visio, enregistrement, prompteur, tally",
                         droite=interrupteur(self.cfg.get("suite_media", True), lambda v: self.regler(suite_media=v))))
        c.append(info("Les applications installées autrement (Debian, GitHub, Windows) ont les mêmes droits que vous : préférez la version Flathub d'un logiciel quand vous voulez pouvoir le limiter."))

    def p_confidentialite(self, c, cle):
        xbel = os.path.join(GLib.get_user_data_dir(), "recently-used.xbel")
        c.append(reglage("history", "Fichiers récents", "Affichés dans « Recommandés » du menu Démarrer", droite=interrupteur(self.cfg["menu_recommandes"], lambda on: self.regler(menu_recommandes=on))))
        c.append(reglage("trash-2", "Effacer l'historique des fichiers récents", "", droite=bouton("Effacer", None, "fantome", rappel=lambda: (os.path.exists(xbel) and os.remove(xbel), self.toast("Historique effacé")))))
        c.append(reglage("cloud-sun", "Localisation pour la météo", "Seule la ville choisie est utilisée — aucune géolocalisation", clic=lambda: self.aller("meteo")))
