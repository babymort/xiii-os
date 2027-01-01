# OS XIII — le bureau : ce qui tourne derrière : gestes, rappels, session, notifications, thème automatique, timecode.
# Application développée par Matthieu Lamotte.
from . import shell_commun as COM
from .shell_commun import *

class Services:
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

    def sauvegarde_branchement(self, _vm=None, _m=None):
        """Le disque de sauvegarde vient d'être branché : on sauvegarde tout de suite (au plus une fois par heure)."""
        if self.cfg.get("sauvegarde_branchement", True) and self.cfg.get("profil") not in ("tournage", "plateau") and os.path.exists(os.path.expanduser("~/.config/xiii/sauvegarde.json")):
            GLib.timeout_add_seconds(8, lambda: (S.detacher(["nice", "-n", "15", "ionice", "-c", "3", "xiii-sauvegarde", "--branchement"]), False)[1])

    def rappels_agenda(self):
        """Rappels de Calendrier, même fenêtre fermée."""
        if S.DEMO or not os.path.exists(os.path.expanduser("~/.local/share/xiii/agenda.json")): return True
        try:
            from . import agenda
            import datetime as _dt
            for e in agenda.rappels_a_venir():
                h = _dt.datetime.fromisoformat(e["debut"]).strftime("%H:%M")
                S.detacher(["notify-send", "-a", "Calendrier", "-i", "xiii-calendrier", "-u", "critical" if e.get("rappel") in (0, 5) else "normal",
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
        COM.HB = TAILLES_BARRE.get(self.cfg.get("barre_taille"), TAILLES_BARRE["normale"])[0]
        pos = self.cfg.get("notif_position", "bas-droite"); w = self.bulles
        for e in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT): LS.set_anchor(w, e, False); LS.set_margin(w, e, 0)
        if pos == "haut-droite": LS.set_anchor(w, LS.Edge.TOP, True); LS.set_anchor(w, LS.Edge.RIGHT, True); LS.set_margin(w, LS.Edge.TOP, 44); LS.set_margin(w, LS.Edge.RIGHT, 10)
        elif pos == "haut-centre": LS.set_anchor(w, LS.Edge.TOP, True); LS.set_margin(w, LS.Edge.TOP, 44)
        else: LS.set_anchor(w, LS.Edge.BOTTOM, True); LS.set_anchor(w, LS.Edge.RIGHT, True); LS.set_margin(w, LS.Edge.BOTTOM, COM.HB + 10); LS.set_margin(w, LS.Edge.RIGHT, 10)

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

    def services(self, premier=False):
        c = dict(self.cfg); c["fond"] = self.fond_actuel()          # un fond par bureau virtuel (Vue des tâches › clic droit)
        if os.path.exists(c["fond"]):
            # fond animé (dérive lente + lueur, ou vidéo) ; sinon image fixe — une vidéo choisie comme fond est toujours animée
            if c.get("fond_dynamique") == "vivant" and "/vivant-" in c["fond"]: self.processus("fond", ["xiii-fond-anime", "--vivant", str(c.get("meteo_lat", 48.85)), str(c.get("meteo_lon", 2.35))])
            elif c.get("fond_anime") or c["fond"].lower().endswith((".mp4", ".webm", ".mkv", ".mov", ".m4v")):
                self.processus("fond", ["xiii-fond-anime", c["fond"], theme.palette(c)["accent"]])   # nouvel accent → relancé avec la bonne lueur
            else:
                self.processus("fond", ["swaybg", "-m", c["fond_mode"], "-i", c["fond"]])
        S.en_fond(self.publier_connexion, None, c["connexion_image"] if os.path.exists(c.get("connexion_image") or "") else c["fond"])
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
        from . import backup
        self.dechargement = backup.Moteur(self)                       # copie des rushes au branchement, dans tous les modes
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
                def notifier(): S.en_fond(attendre, lambda r: S.detacher(["xiii-fichiers", chemin]) if r == "ouvrir" else None)
                self.dechargement.annoncer(chemin, notifier)          # une seule annonce : cette notification, ou la copie des rushes
            vol.mount(Gio.MountMountFlags.NONE, Gtk.MountOperation.new(None), None, fini)
        self._vm.connect("volume-added", ajout)
        from . import sons
        self._vm.connect("volume-added", lambda *_: sons.jouer("device-added", self.cfg))
        self._vm.connect("volume-removed", lambda *_: sons.jouer("device-removed", self.cfg))

    def theme_auto(self):
        """Thème Auto : passe au clair au lever du soleil, au sombre au coucher."""
        if self.cfg.get("theme") in ("auto", "studioauto", "glaceauto", "reliefauto") or (theme.imitation(self.cfg) and self.cfg.get("imitation_apparence") == "auto"):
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
            m = mons.get_item(i); f = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir(), "xiii-fondu-%d.png" % i)          # une image de l'écran : lisible par ce compte seul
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
