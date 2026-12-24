# OS XIII — Paramètres : écran, son, notifications, alimentation, stockage, automatisations, mises à jour, sauvegardes.
# Application développée par Matthieu Lamotte.
from .parametres_commun import *

class PagesSysteme:
    # ================================================================== SYSTÈME
    def p_ecran(self, c, cle):
        cfg = self.cfg
        c.append(groupe_titre("Luminosité et couleur"))
        lum = S.luminosite()
        if lum is not None:
            c.append(reglage("sun-medium", "Luminosité", "Réglez la luminosité de l'écran intégré",
                             droite=dim(curseur(lum, lambda v: S.en_fond(S.regler_luminosite, None, v)), 260)))
        c.append(reglage("moon-star", "Lumière nocturne", "Réduit la lumière bleue pour reposer les yeux",
                         droite=interrupteur(cfg["lumiere_nocturne"], lambda on: self.regler(lumiere_nocturne=on))))
        c.append(reglage("thermometer", "Intensité de la lumière nocturne", "Plus chaud = plus orangé",
                         droite=dim(curseur(cfg["nocturne_temp"], lambda v: self.regler(nocturne_temp=int(v)), 2500, 6000, 100, 400), 260)))
        E = S.ecrans()
        if len(E) > 1: self.plusieurs_ecrans(c, E)
        for e in E:
            c.append(groupe_titre("Écran " + e["nom"] + (" — " + e["desc"] if e["desc"] != e["nom"] else "")))
            modes = sorted({(w, h) for w, h, _ in e["modes"]}, key=lambda m: -m[0] * m[1])
            res = deroulant([("%dx%d" % m, "%d × %d%s" % (m[0], m[1], " (recommandé)" if i == 0 else "")) for i, m in enumerate(modes)],
                            "%dx%d" % (e["w"], e["h"]), lambda v, e=e: self.ecran(e, mode=v))
            c.append(reglage("monitor", "Résolution de l'écran", "", droite=res))
            pr = boite(False, 6)
            ew = Gtk.SpinButton.new_with_range(320, 7680, 2); ew.set_value(e["w"]); eh = Gtk.SpinButton.new_with_range(200, 4320, 2); eh.set_value(e["h"])
            ez = Gtk.SpinButton.new_with_range(20, 360, 1); ez.set_value(round(e["hz"] or 60))
            for x, l in ((ew, None), (eh, "×"), (ez, "Hz")):
                if l == "×": pr.append(label("×"))
                pr.append(x)
                if l == "Hz": pr.append(label("Hz"))
            pr.append(bouton("Essayer", None, "fantome", rappel=lambda e=e, ew=ew, eh=eh, ez=ez: self.ecran_perso(e, int(ew.get_value()), int(eh.get_value()), float(ez.get_value()))))
            c.append(reglage("ruler", "Résolution personnalisée", "Pour un écran ou un vidéoprojecteur mal reconnu", droite=pr))
            hz = sorted({r for w, h, r in e["modes"] if (w, h) == (e["w"], e["h"])}, reverse=True)
            if len(hz) > 1:
                c.append(reglage("gauge", "Fréquence de rafraîchissement", "", droite=deroulant([(str(h), "%.0f Hz" % h) for h in hz], str(e["hz"]),
                                                                                                  lambda v, e=e: self.ecran(e, hz=float(v)))))
            c.append(reglage("move-horizontal", "Mise à l'échelle", "Taille du texte, des applications et des éléments",
                             droite=deroulant([(str(x), "%d %%" % int(x * 100)) for x in (1.0, 1.25, 1.5, 1.75, 2.0)], str(float(e["echelle"])),
                                              lambda v, e=e: self.ecran(e, echelle=float(v)))))
            c.append(reglage("rotate-ccw", "Orientation", "", droite=deroulant([("normal", "Paysage"), ("90", "Portrait"), ("180", "Paysage (retourné)"), ("270", "Portrait (retourné)")],
                                                                                e["rotation"], lambda v, e=e: self.ecran(e, rotation=v))))
        c.append(info("Les réglages d'écran sont mémorisés et réappliqués à chaque ouverture de session."))

    def plusieurs_ecrans(self, c, E):
        """Écran principal, disposition, barre des tâches sur chaque écran et mode de chaque écran."""
        from .modes import MODES
        cfg = self.cfg
        c.append(groupe_titre("Plusieurs écrans"))
        noms = [e["nom"] for e in E]
        defaut = next((n for n in noms if n.startswith(("eDP", "LVDS", "DSI"))), None) or min(E, key=lambda e: (e["x"], e["y"]))["nom"]
        princ = cfg.get("ecran_principal") if cfg.get("ecran_principal") in noms else defaut
        c.append(reglage("star", "Écran principal", "Garde la barre du haut, la barre des tâches, les icônes et le mode choisi",
                         droite=deroulant([(e["nom"], "%s — %s" % (e["nom"], e["desc"]) if e["desc"] != e["nom"] else e["nom"]) for e in E], princ,
                                          lambda v: self.regler(ecran_principal=v), 300)))
        c.append(reglage("panel-bottom", "Barre des tâches sur tous les écrans", "Démarrer, applis et heure sur chaque écran",
                         droite=interrupteur(cfg.get("barre_tous_ecrans", True), lambda on: self.regler(barre_tous_ecrans=on))))
        c.append(reglage("app-window", "Applis affichées dans les barres", "Comme Windows : toutes les applis sur chaque barre, ou chaque appli sur la barre de son écran",
                         droite=deroulant([("toutes", "Toutes les barres"), ("ecran", "La barre de son écran")], cfg.get("barre_applis_ecrans", "toutes"),
                                          lambda v: self.regler(barre_applis_ecrans=v), 220)))
        p = next(e for e in E if e["nom"] == princ)
        pw, ph = S.taille_logique(p)
        modes_e = dict(cfg.get("modes_ecrans") or {})
        for i, e in enumerate([e for e in E if e["nom"] != princ]):
            t = "Écran %d — %s" % (i + 2, e["desc"] if e["desc"] != e["nom"] else e["nom"])
            c.append(reglage("layout-dashboard", t + " : mode", "Un mode à part sur cet écran (ex. Multicam ici, Fiction sur l'écran principal)",
                             droite=deroulant([(k, n) for k, n, *_ in MODES], modes_e.get(e["nom"], "classique"),
                                              lambda v, n=e["nom"]: self.regler(modes_ecrans=dict(self.cfg.get("modes_ecrans") or {}, **{n: v})), 200)))
            ew, eh = S.taille_logique(e)
            if e["x"] >= p["x"] + pw: cote = "droite"
            elif e["x"] + ew <= p["x"]: cote = "gauche"
            elif e["y"] + eh <= p["y"]: cote = "dessus"
            else: cote = "dessous"
            c.append(reglage("move", t + " : position", "Par rapport à l'écran principal (la souris passe d'un écran à l'autre par ce bord)",
                             droite=deroulant([("droite", "À droite"), ("gauche", "À gauche"), ("dessus", "Au-dessus"), ("dessous", "En dessous")], cote,
                                              lambda v, e=e: self.placer_ecran(p, e, v), 200)))

    def placer_ecran(self, p, e, cote):
        pw, ph = S.taille_logique(p); ew, eh = S.taille_logique(e)
        pp, pe = {"droite": ((0, 0), (pw, 0)), "gauche": ((ew, 0), (0, 0)), "dessus": ((0, eh), (0, 0)), "dessous": ((0, 0), (0, ph))}[cote]
        ec = dict(self.cfg.get("ecrans", {}))
        for x, pos in ((p, pp), (e, pe)):
            S.en_fond(S.regler_ecran, None, x["nom"], None, None, None, None, None, None, False, pos)
            d = dict(ec.get(x["nom"], {})); d["pos"] = list(pos); ec[x["nom"]] = d
        self.regler(ecrans=ec)

    def ecran_perso(self, e, w, h, hz):
        """Essaie une résolution personnalisée : retour automatique à l'ancienne au bout de 15 s si on ne confirme pas (écran noir)."""
        ancien = (e["w"], e["h"], e["hz"])
        S.en_fond(S.regler_ecran, None, e["nom"], w, h, hz, None, None, None, True)
        d = Gtk.Window(transient_for=self.win, modal=True, title="Résolution personnalisée", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Garder %d × %d à %.0f Hz ?" % (w, h, hz), "page-titre")); msg = label("", "attenue", wrap=True); v.append(msg)
        n = [15]; fini = [False]
        def retour():
            if fini[0]: return
            fini[0] = True; S.en_fond(S.regler_ecran, None, e["nom"], ancien[0], ancien[1], ancien[2]); d.close()
        def garder():
            fini[0] = True
            ec = dict(self.cfg.get("ecrans", {})); dd = dict(ec.get(e["nom"], {})); dd.update(w=w, h=h, hz=hz, perso=True); ec[e["nom"]] = dd; self.regler(ecrans=ec); d.close()
        def tic():
            if fini[0]: return False
            n[0] -= 1; msg.set_text("Retour à l'ancienne résolution dans %d s." % n[0])
            if n[0] <= 0: retour(); return False
            return True
        tic(); GLib.timeout_add_seconds(1, tic)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Revenir", None, "fantome", rappel=retour)); r.append(bouton("Garder", None, "pilule", rappel=garder)); v.append(r)
        d.set_child(v); d.connect("close-request", lambda *_: (retour() if not fini[0] else None, False)[1]); d.present()

    def ecran(self, e, mode=None, hz=None, echelle=None, rotation=None):
        w = h = None
        if mode: w, h = map(int, mode.split("x"))
        S.en_fond(S.regler_ecran, None, e["nom"], w, h, hz, echelle, rotation)
        ec = dict(self.cfg.get("ecrans", {})); d = dict(ec.get(e["nom"], {}))
        if mode: d.update(w=w, h=h); d.pop("perso", None)
        if hz: d["hz"] = hz
        if echelle: d["echelle"] = echelle
        if rotation: d["rotation"] = rotation
        ec[e["nom"]] = d; self.regler(ecrans=ec)

    def p_son(self, c, cle):
        so, en, fl = S.sorties(), S.entrees(), S.flux_apps()
        from .osd import STYLES
        c.append(groupe_titre("Indicateur de volume (touches du clavier)"))
        c.append(reglage("sliders-vertical", "Style", "Comme Android : pilule au bord, barre, ligne ou jauge ronde",
                         droite=deroulant(STYLES + [("aucun", "Aucun")], self.cfg.get("osd_style", "android"), lambda v: (self.regler(osd_style=v), S.detacher(["xiii-ctl", "volume"])), 260)))
        c.append(groupe_titre("Sortie"))
        if so:
            d = next((s for s in so if s["defaut"]), so[0])
            c.append(reglage("speaker", "Choisir où lire le son", "", droite=deroulant([(s["nom"], s["desc"]) for s in so], d["nom"],
                                                                                    lambda v: S.en_fond(S.sortie_defaut, lambda _: self.aller("son", False), v), 320)))
            c.append(reglage("volume-2", "Volume", d["desc"], droite=dim(curseur(d["vol"], lambda v: S.en_fond(S.regler_volume, None, v)), 280)))
            c.append(reglage("volume-x", "Couper le son", "", droite=interrupteur(d["muet"], lambda on: S.en_fond(S.basculer_muet))))
            c.append(reglage("audio-lines" if os.path.exists(theme.LUCIDE + "/audio-lines.svg") else "volume-2", "Tester le son", "Joue un son court sur la sortie choisie",
                             droite=bouton("Tester", None, "fantome", rappel=lambda: S.detacher("timeout 2 speaker-test -t sine -f 523 -c 2 -l 1"))))
        else:
            c.append(info("Aucune sortie audio détectée."))
        c.append(groupe_titre("Entrée"))
        if en:
            d = next((s for s in en if s["defaut"]), en[0])
            c.append(reglage("mic", "Choisir un périphérique pour parler ou enregistrer", "", droite=deroulant([(s["nom"], s["desc"]) for s in en], d["nom"],
                                                                                                          lambda v: S.en_fond(S.entree_defaut, None, v), 320)))
            c.append(reglage("mic", "Volume d'entrée", d["desc"], droite=dim(curseur(d["vol"], lambda v: S.en_fond(S.regler_entree, None, v), 0, 150), 280)))
        else:
            c.append(info("Aucun micro détecté."))
        c.append(groupe_titre("Mélangeur de volume"))
        if not fl: c.append(info("Aucune application ne joue de son actuellement."))
        for f in fl:
            c.append(reglage("app-window", f["nom"], "", droite=dim(curseur(f["vol"], lambda v, i=f["idx"]: S.en_fond(S.regler_flux, None, i, v)), 280)))
        c.append(reglage("sliders-horizontal", "Réglages audio avancés", "Profils de carte son, ports, niveaux (pavucontrol)", clic=lambda: S.detacher("pavucontrol")))
        c.append(groupe_titre("Dépannage"))
        c.append(reglage("wrench", "Réparer le son", "Pas de son ? Relance le son et réactive les sorties muettes",
                         droite=bouton("Réparer", None, "pilule", rappel=lambda: (self.toast("Réparation du son…"), S.detacher("xiii-reparer-son")))))
        c.append(reglage("cpu", "Pilotes et firmwares", "Recherche approfondie du matériel son, graphique, Wi-Fi", clic=lambda: S.detacher("xiii-bilan --pilotes")))

        # ---- sons système (thème XIII)
        from . import sons
        c.append(groupe_titre("Sons système"))
        c.append(reglage("bell-ring", "Sons d'OS XIII", "Session, notifications, clés USB, captures, erreurs ; muets en Ne pas déranger",
                         droite=interrupteur(self.cfg.get("sons_systeme", True), lambda on: self.regler(sons_systeme=on))))
        c.append(reglage("volume-1", "Volume des sons système", "", droite=dim(curseur(int(self.cfg.get("sons_volume", 70)), lambda v: self.regler(_histo=False, sons_volume=int(v)), 5, 100, 5), 260)))
        fl = Gtk.FlowBox(max_children_per_line=4, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=6)
        for k, n in (("desktop-login", "Ouverture"), ("message-new-instant", "Notification"), ("device-added", "Clé branchée"), ("device-removed", "Clé retirée"),
                     ("screen-capture", "Capture"), ("complete", "Terminé"), ("dialog-warning", "Attention"), ("dialog-error", "Erreur"), ("battery-low", "Batterie faible"), ("desktop-logout", "Fermeture")):
            fl.append(bouton(n, "play", "fantome", taille=13, rappel=lambda k=k: sons.jouer(k, self.cfg, force=True)))
        c.append(fl)
    def p_notifications(self, c, cle):
        from . import concentration as CONC
        c.append(groupe_titre("Modes de concentration"))
        c.append(info("Un mode ne laisse passer que les notifications des applis choisies (les urgentes passent toujours). "
                      "Il s'active d'un clic (Centre de contrôle › Concentration), tout seul à des horaires, ou pour une session minutée."))
        act = CONC.actif(self.cfg)
        c.append(reglage("timer", "Mode utilisé par les sessions minutées", "Centre de contrôle › Concentration › Session de 25, 50 ou 90 min",
                         droite=deroulant([(k, n) for k, n, *_ in CONC.MODES], self.cfg.get("concentration_session_mode", "travail"), lambda v: self.regler(concentration_session_mode=v), 160)))
        for k, nom, ic, desc, _ in CONC.MODES:
            r = CONC.reglages(self.cfg, k)
            def ecrire(k=k, **kw):
                m = dict(self.cfg.get("concentration_modes") or {}); d = dict(CONC.reglages(self.cfg, k)); d.update(kw); m[k] = d
                self.regler(concentration_modes=m)
            c.append(reglage(ic, nom + ("  ●" if act and act[0] == k else ""), desc,
                             droite=interrupteur(bool(act and act[0] == k), lambda on, k=k: self.regler(concentration=k if on else None, concentration_fin=0))))
            e = Gtk.Entry(text=", ".join(r.get("apps", [])), placeholder_text="Applis autorisées, séparées par des virgules", hexpand=True)
            e.connect("changed", lambda e, ecrire=ecrire: ecrire(apps=[x.strip() for x in e.get_text().split(",") if x.strip()]))
            c.append(reglage("bell-ring", "Applis autorisées", None, droite=e))
            h = r.get("horaires", {})
            l = boite(False, 6)
            sw = interrupteur(h.get("on"), lambda on, ecrire=ecrire, h=h: ecrire(horaires=dict(h, on=on)))
            de = Gtk.Entry(text=h.get("debut", "09:00"), width_chars=5, max_length=5); fi = Gtk.Entry(text=h.get("fin", "18:00"), width_chars=5, max_length=5)
            def hor(*_, ecrire=ecrire, h=h, de=de, fi=fi, k=k):
                import re
                if re.fullmatch(r"\d\d?:\d\d", de.get_text()) and re.fullmatch(r"\d\d?:\d\d", fi.get_text()):
                    ecrire(horaires=dict(CONC.reglages(self.cfg, k).get("horaires", h), debut=de.get_text(), fin=fi.get_text()))
            de.connect("activate", hor); fi.connect("activate", hor)
            for w in (de, label("→", "attenue"), fi): l.append(w)
            for j, jn in enumerate(["L", "M", "M", "J", "V", "S", "D"]):
                t = Gtk.ToggleButton(label=jn, active=j in h.get("jours", [])); t.add_css_class("fantome")
                def jour(t, j=j, ecrire=ecrire, k=k):
                    hh = dict(CONC.reglages(self.cfg, k).get("horaires", {})); js = set(hh.get("jours", []))
                    (js.add if t.get_active() else js.discard)(j); hh["jours"] = sorted(js); ecrire(horaires=hh)
                t.connect("toggled", jour); l.append(t)
            l.append(sw)
            c.append(reglage("clock", "S'active tout seul", "Heures au format 23:00, puis Entrée", droite=l))
        c.append(groupe_titre("Ne pas déranger automatique"))
        c.append(reglage("monitor-play", "En plein écran et en présentation", "Film, jeu, diaporama : les notifications attendent (les urgentes passent toujours)",
                         droite=interrupteur(self.cfg.get("dnd_auto", True), lambda on: self.regler(dnd_auto=on))))
        c.append(reglage("video", "Pendant une visio ou un enregistrement", "Quand le micro ou la caméra sont utilisés",
                         droite=interrupteur(self.cfg.get("dnd_visio", True), lambda on: self.regler(dnd_visio=on))))
        c.append(reglage("bell-dot", "Pastilles sur les icônes de la barre", "Nombre de notifications en attente de chaque application",
                         droite=interrupteur(self.cfg.get("barre_badges_apps", True), lambda on: self.regler(barre_badges_apps=on))))
        cfg = self.cfg
        c.append(reglage("bell-off", "Ne pas déranger", "Les notifications arrivent en silence dans le volet",
                         droite=interrupteur(cfg["ne_pas_deranger"], lambda on: self.regler(ne_pas_deranger=on))))
        c.append(reglage("bell-dot", "Pastille sur l'icône de notifications", "Nombre de notifications non lues dans la barre des tâches",
                         droite=interrupteur(cfg["barre_badge"], lambda on: self.regler(barre_badge=on))))
        c.append(groupe_titre("Applications bloquées"))
        vues = []
        try: vues = json.load(open(os.path.join(GLib.get_user_cache_dir(), "xiii", "notif-apps.json")))
        except Exception: pass
        for a in sorted(set(vues + cfg["notif_bloquees"])):
            c.append(reglage("app-window", a, "Afficher les notifications de cette application",
                             droite=interrupteur(a not in cfg["notif_bloquees"], lambda on, a=a: self.bloquer(a, not on))))
        if not vues and not cfg["notif_bloquees"]:
            c.append(info("Les applications qui envoient des notifications apparaîtront ici."))
        c.append(reglage("bell", "Envoyer une notification de test", "", droite=bouton("Tester", None, "fantome",
                         rappel=lambda: S.detacher(["notify-send", "-a", "Paramètres", "-i", "preferences-system", "Notification de test", "Tout fonctionne. — OS XIII"]))))

    def bloquer(self, a, on):
        L = list(self.cfg["notif_bloquees"])
        if on and a not in L: L.append(a)
        if not on and a in L: L.remove(a)
        self.regler(notif_bloquees=L)

    def p_alimentation(self, c, cle):
        cfg = self.cfg; b = S.batterie()
        if b:
            h = boite(False, 16, "hero"); h.append(ico(icone_batterie(b), 44, "c"))
            v = boite(True, 2, valign=Gtk.Align.CENTER); v.append(label("%d %%" % b["pct"], "hero-grand")); v.append(label(b["etat"].capitalize() + (" · " + b["temps"] if b["temps"] else ""), "attenue"))
            h.append(v); c.append(h)
        import glob as _g
        seuil = _g.glob("/sys/class/power_supply/BAT*/charge_control_end_threshold")
        if seuil or S.DEMO:
            try: cur = int(open(seuil[0]).read()) if seuil else 100
            except Exception: cur = 100
            def proteger(on):
                S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-batterie-limite", "80" if on else "off"]).returncode == 0,
                          lambda ok: self.toast(("Charge limitée à 80 %" if on else "Charge complète rétablie") if ok is True else "Annulé ou non pris en charge par ce PC"))
            c.append(reglage("battery-charging" if os.path.exists(theme.LUCIDE + "/battery-charging.svg") else "battery", "Protéger la batterie",
                             "Sur secteur, la charge s'arrête à 80 % : la batterie s'use beaucoup moins vite (comme macOS et Windows). Gardé après un redémarrage",
                             droite=interrupteur(cur <= 85, proteger)))
        c.append(groupe_titre("Mode d'alimentation"))
        dispo = S.profils_dispo()
        if dispo:
            c.append(reglage("gauge", "Mode d'alimentation", "Équilibre entre autonomie et performances",
                             droite=deroulant([(k, n) for k, n, _ in S.PROFILS if k in dispo], S.profil(), lambda v: S.en_fond(S.regler_profil, None, v))))
        else:
            c.append(info("Les profils d'alimentation ne sont pas disponibles sur cet ordinateur."))
        c.append(reglage("battery-charging" if os.path.exists(theme.LUCIDE + "/battery-charging.svg") else "battery", "Économie automatique sur batterie",
                         "Mode Économie dès que le portable est débranché, retour au mode Équilibré sur secteur",
                         droite=interrupteur(cfg.get("energie_auto", True), lambda v: self.regler(energie_auto=v))))
        c.append(reglage("monitor", "Fréquence d'écran dynamique", "Écran à 60 Hz sur batterie, à sa fréquence maximale sur secteur",
                         droite=interrupteur(cfg.get("frequence_dynamique", True), lambda v: self.regler(frequence_dynamique=v))))
        c.append(groupe_titre("Démarrage"))
        try:
            L = json.load(open(os.path.expanduser("~/.local/share/xiii/demarrages.json")))
            moy = sum(x["bureau_s"] for x in L[-5:]) / len(L[-5:])
            c.append(reglage("timer", "Temps de démarrage", "Bureau affiché %.0f s après l'allumage (moyenne des derniers démarrages, mot de passe compris)" % moy))
        except Exception: pass
        c.append(reglage("rocket", "Préchargement des applis fréquentes", "Vos 5 applis favorites sont préparées au démarrage et s'ouvrent plus vite",
                         droite=interrupteur(cfg.get("precharge", True), lambda v: self.regler(precharge=v))))
        c.append(groupe_titre("Écran et mise en veille"))
        c.append(reglage("lock", "Verrouiller l'écran après inactivité", "", droite=interrupteur(cfg["verrou_actif"], lambda on: self.regler(verrou_actif=on))))
        c.append(reglage("timer", "Délai avant verrouillage", "", droite=deroulant([(str(s), t) for s, t in ((60, "1 minute"), (120, "2 minutes"), (300, "5 minutes"),
                         (600, "10 minutes"), (900, "15 minutes"), (1800, "30 minutes"), (3600, "1 heure"))], str(cfg["veille_ecran"]), lambda v: self.regler(veille_ecran=int(v)))))
        if b:
            capot = "suspend"
            try:
                capot = re.search(r"HandleLidSwitch=(\w+)", open("/etc/systemd/logind.conf.d/xiii.conf").read()).group(1)
            except Exception: pass
            c.append(reglage("laptop" if os.path.exists(theme.LUCIDE + "/laptop.svg") else "monitor", "Quand je ferme le capot", "",
                             droite=deroulant([("suspend", "Mettre en veille"), ("ignore", "Ne rien faire"), ("poweroff", "Éteindre"), ("lock", "Verrouiller")], capot,
                                              lambda v: S.en_fond(S.admin, None, "mkdir -p /etc/systemd/logind.conf.d && printf '[Login]\\nHandleLidSwitch=%s\\nHandleLidSwitchExternalPower=%s\\n' > /etc/systemd/logind.conf.d/xiii.conf && systemctl kill -s HUP systemd-logind" % (v, v)))))

    def p_stockage(self, c, cle):
        for d in S.disques():
            r = boite(True, 6, "reglage")
            h = boite(False, 10); h.append(ico("hard-drive", 22, "c")); h.append(label(d["nom"], "reglage-titre", hexpand=True))
            h.append(label("%s utilisés sur %s" % (S.humain(d["utilise"]), S.humain(d["total"])), "attenue")); r.append(h)
            lb = Gtk.LevelBar(min_value=0, max_value=1, value=d["utilise"] / max(1, d["total"])); r.append(lb)
            r.append(label("%s libres" % S.humain(d["libre"]), "reglage-sous")); c.append(r)
        c.append(groupe_titre("Dossiers personnels"))
        dossiers = [(GLib.get_user_special_dir(x) or "", n, ic) for x, n, ic in ((GLib.UserDirectory.DIRECTORY_DOCUMENTS, "Documents", "file-text"),
                    (GLib.UserDirectory.DIRECTORY_DOWNLOAD, "Téléchargements", "download"), (GLib.UserDirectory.DIRECTORY_PICTURES, "Images", "image"),
                    (GLib.UserDirectory.DIRECTORY_VIDEOS, "Vidéos", "film"), (GLib.UserDirectory.DIRECTORY_MUSIC, "Musique", "headphones"))]
        dossiers.append((os.path.join(GLib.get_user_data_dir(), "Trash"), "Corbeille", "trash-2"))
        for p, n, ic in dossiers:
            if not p: continue
            l = label("…", "attenue")
            c.append(reglage(ic, n, p.replace(os.path.expanduser("~"), "~"), droite=l, clic=lambda p=p: S.detacher(["thunar", p]) if os.path.isdir(p) else None))
            S.en_fond(S.taille_dossier, lambda t, l=l: l.set_text(S.humain(t) if not isinstance(t, Exception) else "—"), p)
        c.append(groupe_titre("Libérer de l'espace"))
        c.append(reglage("trash-2", "Vider la corbeille", "", droite=bouton("Vider", None, "fantome", rappel=lambda: (S.detacher("gio trash --empty"), self.plus_tard("stockage")))))
        c.append(reglage("image", "Miniatures en cache", "Recréées automatiquement au besoin",
                         droite=bouton("Nettoyer", None, "fantome", rappel=lambda: (shutil.rmtree(os.path.join(GLib.get_user_cache_dir(), "thumbnails"), True), self.plus_tard("stockage")))))
        c.append(reglage("package", "Paquets téléchargés et inutiles", "Nettoyage des fichiers d'installation (mot de passe demandé)",
                         droite=bouton("Nettoyer", None, "fantome", rappel=lambda: S.en_fond(S.admin, lambda r: self.toast("Nettoyage terminé"), "apt-get clean && apt-get -y autoremove"))))
        c.append(reglage("hard-drive", "Disques et partitions", "Formater, vérifier, monter (application Disques)", clic=lambda: S.detacher("gnome-disks")))

    def p_multitache(self, c, cle):
        snap = rc_valeur("snapping/range", defaut="10") != "0"
        c.append(reglage("app-window", "Ancrer les fenêtres", "Glisser une fenêtre contre un bord de l'écran pour la redimensionner (Super + flèches)",
                         droite=interrupteur(snap, lambda on: rc_ecrire(lambda r: setattr(rc_noeud(r, "snapping/range"), "text", "10" if on else "0")))))
        coin = rc_valeur("snapping/cornerRange", defaut="60") != "0"
        c.append(reglage("layout-grid", "Quarts d'écran dans les coins", "Glisser une fenêtre dans un coin de l'écran la cale sur un quart",
                         droite=interrupteur(coin, lambda on: rc_ecrire(lambda r: setattr(rc_noeud(r, "snapping/cornerRange"), "text", "60" if on else "0")))))
        c.append(info("Astuce : en déplaçant une fenêtre, maintenez la touche Super pour la déposer dans une zone (moitiés, tiers, centre…). Super + Alt + F1 à F12 font de même au clavier."))
        n = rc_valeur("desktops/number", defaut=None)
        if n is None:
            t = rc_lire().getroot().find("desktops"); n = t.get("number") if t is not None else "1"
        def bureaux(v):
            def m(r):
                d = rc_noeud(r, "desktops"); d.set("number", v)
            rc_ecrire(m)
        c.append(reglage("layout-dashboard", "Bureaux virtuels", "Nombre de bureaux (Super + Ctrl + ←/→ pour changer)",
                         droite=deroulant([(str(i), str(i)) for i in range(1, 7)], str(n or "1"), bureaux)))
        c.append(reglage("layout-panel-left", "Dispositions des fenêtres", "Moitiés, tiers, quarts… (Super + Z ou clic droit sur la vue des tâches)",
                         droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xiii-ctl", "dispositions"]))))
        from . import labwc_xiii as LX
        if LX.present():
            c.append(groupe_titre("Gestionnaire de fenêtres XIII"))
            oui = lambda cle, d="yes": (LX.lire(cle, d) or d) == "yes"
            c.append(reglage("presentation", "Scène", "Fenêtre active au centre, les autres en vignettes à gauche (Ctrl + Super + S)",
                             droite=interrupteur(LX.scene_active(), lambda on: S.detacher(["xiii-ctl", "scene-on" if on else "scene-off"]))))
            c.append(reglage("group", "Groupes d'ancrage", "Les fenêtres ancrées côte à côte reviennent et se rouvrent ensemble",
                             droite=interrupteur(oui("snapGroups"), lambda on: LX.regler(snapGroups=on))))
            c.append(reglage("move", "Secouer pour réduire les autres", "Secouer une fenêtre réduit les autres ; la secouer encore les ramène",
                             droite=interrupteur(oui("shake"), lambda on: LX.regler(shake=on))))
            c.append(reglage("maximize-2", "Dispositions au survol d'Agrandir", "Laisser la souris sur le bouton Agrandir propose moitiés, tiers et quarts (comme Windows 11)",
                             droite=interrupteur(bool(LX.lire("maximizeHoverCommand", "")), lambda on: LX.regler(maximizeHoverCommand="xiii-ctl dispositions" if on else ""))))
            c.append(reglage("monitor-smartphone" if os.path.exists("/usr/share/xiii/lucide/monitor-smartphone.svg") else "monitor", "Des bureaux propres à chaque écran",
                             "Comme macOS : changer de bureau n'agit que sur l'écran où se trouve la souris ; chaque écran garde ses fenêtres sur ses propres bureaux",
                             droite=interrupteur(oui("desktopsPerOutput", "no"), lambda on: LX.regler(desktopsPerOutput=on))))
            c.append(reglage("monitor", "Bureaux sur l'écran principal seulement", "Changer de bureau n'agit que sur l'écran où se trouve la souris",
                             droite=interrupteur(oui("desktopsPrimaryOnly", "no"), lambda on: LX.regler(desktopsPrimaryOnly=on))))
            c.append(reglage("pin", "Cadre des fenêtres au premier plan", "Un cadre de la couleur d'accent entoure les fenêtres épinglées au premier plan (Ctrl + Super + T)",
                             droite=interrupteur(oui("ontopFrame"), lambda on: LX.regler(ontopFrame=on))))
        c.append(reglage("layout-dashboard", "Vue des tâches", "Toutes les fenêtres en un coup d'œil (Super + Tab)", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xiii-ctl", "vue"]))))
        c.append(reglage("history", "Rouvrir mes applications au démarrage", "Reprend les applications ouvertes lors de la dernière session",
                         droite=interrupteur(self.cfg.get("reprise_session", False), lambda on: self.regler(reprise_session=on))))
        c.append(reglage("layout-template", "Aperçu Alt + Tab", "Afficher la liste des fenêtres en changeant avec Alt + Tab",
                         droite=interrupteur(rc_lire().getroot().find("windowSwitcher") is None or rc_lire().getroot().find("windowSwitcher").get("show", "yes") == "yes",
                                             lambda on: rc_ecrire(lambda r: rc_noeud(r, "windowSwitcher").set("show", "yes" if on else "no")))))

    def p_profils(self, c, cle):
        from . import profils
        cur = profils.courant(self.cfg)[0]
        c.append(info("Un profil règle en un clic le silence des notifications, les performances et la mise en veille. Aussi dans le centre de contrôle et en haut de l'écran."))
        for k, nom, ic, desc, r in profils.PROFILS:
            det = ", ".join(x for x in (("silence" if r.get("dnd") else ""), {"performance": "performances max", "power-saver": "économie", "balanced": ""}.get(r.get("perf"), ""),
                                         ("jamais de veille" if r.get("eveil") else ""), ("lumière nocturne" if r.get("nuit") else "")) if x)
            b = bouton("Actif" if k == cur else "Activer", None, "pilule" if k == cur else "fantome",
                       rappel=lambda k=k: (self.regler(profil=k, mode_tournage=(k == "tournage")), self.aller("profils", False)))
            c.append(reglage(ic, nom, desc, droite=b))
        c.append(reglage("gamepad-2", "Profil Jeu : lancer Steam en mode console", "Big Picture plein écran, à la manette", droite=interrupteur(self.cfg.get("jeu_console", False), lambda on: self.regler(jeu_console=on))))

    def p_historique(self, c, cle):
        h = config.historique()
        if not h: c.append(info("Aucun changement enregistré pour l'instant.")); return
        c.append(info("Chaque changement de réglage peut être annulé ici, même plusieurs jours après."))
        noms = {"theme": "Thème", "accent": "Couleur d'accent", "fond": "Fond d'écran", "barre_alignement": "Alignement de la barre", "transparence": "Transparence",
                "animations": "Animations", "profil": "Profil", "ne_pas_deranger": "Ne pas déranger", "lumiere_nocturne": "Lumière nocturne", "taille_texte": "Taille du texte",
                "police": "Police", "widgets": "Widgets", "coins": "Coins actifs", "timecode": "Timecode", "projet_actif": "Projet actif"}
        def fmt(v):
            if isinstance(v, bool): return "activé" if v else "désactivé"
            if isinstance(v, str) and v.startswith("/"): return os.path.basename(v)
            if isinstance(v, (list, dict)): return "…"
            return str(v)
        for i, e in enumerate(h[:40]):
            t = ", ".join("%s : %s → %s" % (noms.get(k, k.replace("_", " ")), fmt(v), fmt(e["apres"].get(k))) for k, v in e["avant"].items())
            quand = datetime.datetime.fromtimestamp(e["t"]).strftime("%d/%m %H:%M")
            c.append(reglage("undo-2", t, quand, droite=bouton("Annuler", None, "fantome", rappel=lambda e=e: (self.regler(**e["avant"]), self.toast("Réglage rétabli"), self.aller("historique", False)))))

    def p_apropos(self, c, cle):
        c.append(reglage("footprints", "Premiers pas", "Apparence, fichiers de l'ancien ordinateur, comptes en ligne, logiciels", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-premiers-pas"))))
        c.append(reglage("folder-input", "Récupérer mes fichiers", "Depuis un ancien Windows ou Mac", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-recuperer"))))
        i = S.infos_systeme()
        h = boite(False, 18, "hero")
        h.append(vignette("/usr/share/xiii/logos/xiii-orange.png", 90, 74, couvrir=False))
        v = boite(True, 4, hexpand=True, valign=Gtk.Align.CENTER); v.append(label(i["hote"], "hero-grand")); v.append(label(i["nom"], "attenue")); h.append(v)
        h.append(bouton("Renommer ce PC", None, "fantome", rappel=self.renommer)); c.append(h)
        c.append(groupe_titre("Caractéristiques de l'appareil"))
        txt = []
        for k, n in (("cpu", "Processeur"), ("ram", "Mémoire vive"), ("gpu", "Carte graphique"), ("arch", "Architecture")):
            c.append(reglage(None, n, None, droite=label(i[k], "attenue", xalign=1, selectable=True, ellipsize=True, largeur=60))); txt.append("%s : %s" % (n, i[k]))
        tot, util, zu, zc = S.memoire()
        if tot:
            pb = Gtk.ProgressBar(fraction=min(1, util / tot), valign=Gtk.Align.CENTER, hexpand=True); pb.set_size_request(160, -1)
            c.append(reglage(None, "Mémoire utilisée", "%s sur %s" % (S.humain(util), S.humain(tot)), droite=pb))
            c.append(reglage(None, "Mémoire compressée (zram)",
                             ("Active · %s rangés dans %s" % (S.humain(zu), S.humain(zc))) if zu else ("Active · inutilisée pour l'instant" if S.zram_actif() else "Inactive"),
                             droite=None))
        c.append(groupe_titre("Caractéristiques du système"))
        for k, n in (("nom", "Système"), ("base", "Base"), ("noyau", "Noyau Linux"), ("uptime", "Allumé depuis")):
            c.append(reglage(None, n, None, droite=label(i[k], "attenue", xalign=1, selectable=True))); txt.append("%s : %s" % (n, i[k]))
        r = boite(False, 8, margin_top=12)
        r.append(bouton("Copier", "copy", "fantome", taille=14, rappel=lambda: (Gdk.Display.get_default().get_clipboard().set_text("\n".join(txt)), self.toast("Copié"))))
        r.append(bouton("Bilan matériel", "gauge", "fantome", taille=14, rappel=lambda: S.detacher("xiii-bilan")))
        r.append(bouton("Pilotes", "cpu", "fantome", taille=14, rappel=lambda: S.detacher("xiii-bilan --pilotes"))); c.append(r)
        c.append(info("OS XIII — basé sur Debian. Titres en Space Grotesk et texte en IBM Plex (licence OFL), icônes Lucide (licence ISC). "
                      "NDI® is a registered trademark of Vizrt NDI AB. Application développée par Matthieu Lamotte."))
        c.append(reglage("scale", "Licences des logiciels", "Ce que contient OS XIII et sous quelles conditions", droite=bouton("Lire", None, "fantome",
                         rappel=lambda: S.detacher(["xdg-open", "/usr/share/xiii/LICENCES.md"]))))
        c.append(reglage("usb", "Créer une clé OS XIII", "Clé à emporter en tournage, qui garde vos fichiers et réglages", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-cle"))))

    def renommer(self):
        def ok(nom):
            nom = re.sub(r"[^a-zA-Z0-9-]", "-", nom).strip("-")[:63]
            if nom: S.en_fond(S.admin, lambda r: self.aller("apropos", False), ["hostnamectl", "set-hostname", nom])
        demander(self.win, "Renommer ce PC", "Nouveau nom (lettres, chiffres, tirets)", os.uname().nodename, ok)

    def p_extraits(self, c):
        from .outils import EXTRAITS_DEFAUT
        c.append(groupe_titre("Remplacement de texte (Super + Maj + E)"))
        c.append(info("Tapez une abréviation dans la liste qui s'ouvre puis Entrée : le texte est saisi dans l'appli. Champs : {date}, {heure}, {jour}, {presse} (texte copié)."))
        L = [dict(x) for x in (self.cfg.get("extraits") or EXTRAITS_DEFAUT)]
        zone = boite(True, 6); c.append(zone)
        def enregistrer(): self.regler(extraits=[x for x in L if x["a"].strip() and x["t"].strip()])
        def remplir():
            vider(zone)
            for x in L:
                r = boite(False, 6)
                a = Gtk.Entry(text=x["a"], width_chars=10, placeholder_text="abréviation"); t = Gtk.Entry(text=x["t"], hexpand=True, placeholder_text="texte")
                a.connect("changed", lambda e, x=x: x.__setitem__("a", e.get_text())); t.connect("changed", lambda e, x=x: x.__setitem__("t", e.get_text()))
                for e in (a, t): e.connect("activate", lambda *_: (enregistrer(), self.toast("Enregistré")))
                r.append(a); r.append(t); r.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda x=x: (L.remove(x), enregistrer(), remplir())))
                zone.append(r)
            b = boite(False, 6); b.append(bouton("Ajouter", "plus", "fantome", rappel=lambda: (L.append({"a": "", "t": ""}), remplir())))
            b.append(bouton("Enregistrer", "check", "pilule", rappel=lambda: (enregistrer(), self.toast("Remplacements enregistrés")))); zone.append(b)
        remplir()
        def auto(on):
            self.regler(extraits_auto=on)
            S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-clavier-reglage", "auto", "on" if on else "off"]).returncode,
                      lambda r: self.toast(("Remplacement pendant la frappe activé" if on else "Remplacement pendant la frappe désactivé") if r == 0 else "Non modifié"))
        c.append(reglage("type", "Remplacer pendant la frappe", "Tapez l'abréviation puis Espace, n'importe où : elle est remplacée par le texte. "
                         "Choisissez des abréviations qui ne sont pas des mots (adr1, sig, …). Lettres et chiffres seulement.",
                         droite=interrupteur(self.cfg.get("extraits_auto", False), auto)))

    def p_reinitialiser(self, c, cle):
        from . import reinitialiser as RZ
        h = boite(False, 16, "hero"); h.append(ico("rotate-ccw", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Réinitialiser ce PC", "hero-grand"))
        v.append(label("Vos fichiers, projets et logiciels restent ; les réglages reviennent à ceux d'origine", "attenue")); h.append(v); c.append(h)
        c.append(info("Thème, barre, raccourcis, fonds, panneaux, préférences des applis XIII… tout revient comme au premier démarrage. "
                      "Rien n'est effacé : les réglages actuels sont rangés et peuvent être remis d'un clic ci-dessous."))
        def go(_):
            d = RZ.reinitialiser(); self.toast("Réglages d'origine remis — le bureau redémarre")
            RZ.relancer_bureau(); GLib.timeout_add(1500, lambda: (self.win.close(), False)[1])
        c.append(reglage("rotate-ccw", "Remettre les réglages d'origine", "Le bureau redémarre (les fenêtres ouvertes restent)",
                         droite=bouton("Réinitialiser", None, "pilule", rappel=lambda: confirmer(self.win, "Remettre les réglages d'origine ?",
                                       "Vos fichiers ne bougent pas. Les réglages actuels sont rangés et pourront être remis.", "Réinitialiser", go))))
        L = RZ.sauvegardes()
        if L:
            c.append(groupe_titre("Réglages rangés lors d'une réinitialisation"))
            for d in L[:8]:
                n = os.path.basename(d)
                def remettre(_, d=d): RZ.restaurer(d); self.toast("Réglages remis — le bureau redémarre"); RZ.relancer_bureau(); GLib.timeout_add(1500, lambda: (self.win.close(), False)[1])
                c.append(reglage("history", n.replace(" ", " à ", 1)[:22], d, droite=bouton("Remettre ces réglages", None, "fantome",
                                 rappel=lambda d=d, n=n, remettre=remettre: confirmer(self.win, "Remettre les réglages du %s ?" % n[:10], "Les réglages actuels seront rangés à leur tour.", "Remettre", remettre))))
        c.append(groupe_titre("Tout effacer"))
        c.append(info("Pour repartir d'un ordinateur vide (vente, don), démarrez sur la clé USB d'OS XIII et choisissez « Installer » en effaçant le disque. "
                      "Pensez d'abord à une sauvegarde (Paramètres › Sauvegarde)."))

    def p_automatisations(self, c, cle):
        from . import automatisations as AU
        R = [dict(r) for r in (self.cfg.get("automatisations") or [])]
        c.append(info("Une automatisation fait le travail répétitif à votre place : « quand une capture arrive, la convertir en JPEG et la ranger par mois », "
                      "« chaque soir à 19 h, lancer la sauvegarde »… Elles tournent tant que vous êtes connecté."))
        c.append(reglage("plus", "Nouvelle automatisation", None, droite=bouton("Créer", None, "pilule", rappel=lambda: self.editer_auto(None))))
        if R: c.append(groupe_titre("Mes automatisations"))
        for r in R:
            def bascule(on, r=r):
                L = [dict(x, on=on) if x.get("id") == r.get("id") else x for x in (self.cfg.get("automatisations") or [])]; self.regler(automatisations=L)
            d = boite(False, 6)
            d.append(bouton(None, "play", "plat", tip="Exécuter maintenant (xiii-ctl auto-%s)" % r.get("id"), rappel=lambda r=r: S.detacher(["xiii-ctl", "auto-%s" % r.get("id")])))
            d.append(bouton(None, "pencil", "plat", tip="Modifier", rappel=lambda r=r: self.editer_auto(r)))
            d.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda r=r: (self.regler(automatisations=[x for x in (self.cfg.get("automatisations") or []) if x.get("id") != r.get("id")]),
                                                                                         self.aller("automatisations", False))))
            d.append(interrupteur(r.get("on", True), bascule))
            c.append(reglage(next((i for k, _n, i in AU.DECLENCHEURS if k == r.get("quand", {}).get("type")), "bot"), r.get("nom", "Automatisation"), AU.resume(r), droite=d))
        c.append(groupe_titre("Modèles prêts à l'emploi"))
        for m in AU.MODELES:
            c.append(reglage("sparkles", m["nom"], AU.resume(m), droite=bouton("Ajouter", None, "fantome", rappel=lambda m=m: self.editer_auto(dict(m, id=None)))))
        try: j = open(AU.JOURNAL).read().splitlines()[-6:]
        except OSError: j = []
        if j: c.append(groupe_titre("Dernières exécutions")); c.append(info("\n".join(reversed(j))))

    def editer_auto(self, r):
        from . import automatisations as AU, convertir as CV, profils as PR
        neuf = not r or not r.get("id"); r = json.loads(json.dumps(r or {"nom": "", "quand": {"type": "dossier", "chemin": "~/Bureau", "motif": "*"}, "faire": []}))
        d = Gtk.Window(transient_for=self.win, modal=True, title="Automatisation", default_width=620, default_height=640); d.add_css_class("parametres")
        v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=24, margin_end=24); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(v)
        nom = Gtk.Entry(text=r.get("nom", ""), placeholder_text="Nom de l'automatisation"); v.append(label("Nom", "groupe-titre")); v.append(nom)
        v.append(label("Quand…", "groupe-titre"))
        dq = Gtk.DropDown.new_from_strings([n for _k, n, _i in AU.DECLENCHEURS]); ks = [k for k, *_ in AU.DECLENCHEURS]
        dq.set_selected(ks.index(r["quand"].get("type", "dossier")) if r["quand"].get("type") in ks else 0); v.append(dq)
        zq = boite(True, 6); v.append(zq)
        def remplir_q(*_):
            vider(zq); q = r["quand"]; q["type"] = ks[dq.get_selected()]
            if q["type"] == "dossier":
                e = Gtk.Entry(text=q.get("chemin", "~/Bureau"), hexpand=True); e.connect("changed", lambda e: q.__setitem__("chemin", e.get_text()))
                rr = boite(False, 6); rr.append(e)
                def choisir():
                    fd = Gtk.FileDialog(title="Dossier surveillé")
                    def fini(dd, res):
                        try: e.set_text(dd.select_folder_finish(res).get_path())
                        except Exception: pass
                    fd.select_folder(d, None, fini)
                rr.append(bouton("Choisir…", None, "fantome", rappel=choisir)); zq.append(rr)
                m = Gtk.Entry(text=q.get("motif", "*"), placeholder_text="Quels fichiers : *.png;*.jpg  (« * » = tous)"); m.connect("changed", lambda e: q.__setitem__("motif", e.get_text()))
                zq.append(m)
            elif q["type"] == "heure":
                rr = boite(False, 6); h = Gtk.Entry(text=q.get("heure", "19:00"), width_chars=6, max_length=5); h.connect("changed", lambda e: q.__setitem__("heure", e.get_text())); rr.append(h)
                for j, jn in enumerate(["L", "M", "M", "J", "V", "S", "D"]):
                    t = Gtk.ToggleButton(label=jn, active=j in q.get("jours", list(range(7))))
                    def tj(t, j=j):
                        js = set(q.get("jours", list(range(7)))); (js.add if t.get_active() else js.discard)(j); q["jours"] = sorted(js)
                    t.connect("toggled", tj); rr.append(t)
                zq.append(rr)
        dq.connect("notify::selected", remplir_q); remplir_q()
        v.append(label("Alors…", "groupe-titre")); za = boite(True, 6); v.append(za)
        def remplir_a():
            vider(za)
            for i, a in enumerate(r["faire"]):
                rr = boite(False, 6, "reglage"); rr.append(label("%d. %s" % (i + 1, AU.NOMS_A.get(a["type"], a["type"]).rstrip("…")), "gras"))
                t = a["type"]
                def champ(cle, defaut, ph="", a=a):
                    e = Gtk.Entry(text=str(a.get(cle, defaut)), placeholder_text=ph, hexpand=True); a.setdefault(cle, defaut); e.connect("changed", lambda e: a.__setitem__(cle, e.get_text())); return e
                if t == "convertir":
                    F = list(CV.FORMATS); dd = Gtk.DropDown.new_from_strings([CV.FORMATS[k][2] for k in F]); a.setdefault("format", "jpg")
                    dd.set_selected(F.index(a["format"]) if a["format"] in F else 0); dd.connect("notify::selected", lambda x, _p, a=a: a.__setitem__("format", F[x.get_selected()])); rr.append(dd)
                    ck = Gtk.CheckButton(label="Mettre l'original à la corbeille", active=a.get("supprimer", False)); ck.connect("toggled", lambda x, a=a: a.__setitem__("supprimer", x.get_active())); rr.append(ck)
                elif t == "redimensionner": rr.append(champ("largeur", 1920, "largeur en pixels"))
                elif t == "renommer": rr.append(champ("modele", "{date} {nom}", "{date} {heure} {mois} {nom}"))
                elif t in ("deplacer", "copier"): rr.append(champ("vers", "~/Images", "dossier ({mois} possible)"))
                elif t == "notifier": rr.append(champ("texte", "{nom}", "texte ({nom} = le fichier)"))
                elif t == "ouvrir": rr.append(champ("cible", "", "appli (ex. xiii-photos) ou fichier / dossier"))
                elif t == "commande": rr.append(champ("cmd", "", "commande ($1 = le fichier)"))
                elif t == "profil":
                    P = [k for k, *_ in PR.PROFILS]; dd = Gtk.DropDown.new_from_strings([n for _k, n, *_r in PR.PROFILS]); a.setdefault("profil", "tournage")
                    dd.set_selected(P.index(a["profil"]) if a["profil"] in P else 0); dd.connect("notify::selected", lambda x, _p, a=a: a.__setitem__("profil", P[x.get_selected()])); rr.append(dd)
                if not rr.get_last_child() or isinstance(rr.get_last_child(), Gtk.Label): rr.append(Gtk.Box(hexpand=True))
                rr.append(bouton(None, "x", "plat", tip="Retirer", rappel=lambda i=i: (r["faire"].pop(i), remplir_a())))
                za.append(rr)
            ra = boite(False, 6); dd = Gtk.DropDown.new_from_strings([n for _k, n, _i in AU.ACTIONS]); ra.append(dd)
            ra.append(bouton("Ajouter l'action", "plus", "fantome", rappel=lambda: (r["faire"].append({"type": AU.ACTIONS[dd.get_selected()][0]}), remplir_a()))); za.append(ra)
        remplir_a()
        def ok():
            r["nom"] = nom.get_text().strip() or AU.NOMS_D.get(r["quand"]["type"], "Automatisation")
            if not r["faire"]: self.toast("Ajoutez au moins une action"); return
            L = list(self.cfg.get("automatisations") or [])
            if neuf: r["id"] = str(int(time.time() * 1000) % 10 ** 9); r["on"] = True; L.append(r)
            else: L = [r if x.get("id") == r.get("id") else x for x in L]
            self.regler(automatisations=L); d.close(); self.aller("automatisations", False)
        b = boite(False, 8, halign=Gtk.Align.END, margin_top=8, margin_end=24, margin_bottom=16)
        b.append(bouton("Annuler", None, "fantome", rappel=d.close)); b.append(bouton("Enregistrer", "check", "pilule", rappel=ok))
        racine = boite(True, 0); racine.append(sc); racine.append(b); d.set_child(racine); d.present()

    def p_temps(self, c, cle):
        from . import temps_ecran as TE
        d = TE.charger(); auj = TE.jour(d=d); total = sum(v for _, v in auj)
        h = boite(False, 16, "hero"); h.append(ico("hourglass", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label(TE.duree(total), "hero-grand")); v.append(label("devant l'écran aujourd'hui", "attenue")); h.append(v); c.append(h)
        c.append(reglage("hourglass", "Compter le temps d'écran", "Toutes les 30 s, l'appli au premier plan ; écran verrouillé exclu. Tout reste sur ce PC",
                         droite=interrupteur(self.cfg.get("temps_ecran", True), lambda on: self.regler(temps_ecran=on))))
        c.append(reglage("chart-column", "Bilan de la semaine", "Chaque lundi : temps par appli, tâches finies, cartes, factures. Calculé sur ce PC.", droite=interrupteur(self.cfg.get("bilan_semaine", True), lambda on: self.regler(bilan_semaine=on))))
        c.append(bouton("Ouvrir le bilan", "chart-column", "fantome", rappel=lambda: S.detacher("xiii-bilan-semaine")))
        c.append(groupe_titre("Les 7 derniers jours"))
        sem = TE.semaine(d); mx = max([t for _, t in sem] + [1])
        g = boite(False, 10, halign=Gtk.Align.CENTER, margin_top=8)
        JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]
        for jj, t in sem:
            col = boite(True, 4, valign=Gtk.Align.END)
            b = Gtk.LevelBar(orientation=Gtk.Orientation.VERTICAL, inverted=True, min_value=0, max_value=1, value=t / mx); b.set_size_request(22, 110)
            col.append(label(TE.duree(t) if t else "—", "petit", "attenue", xalign=.5)); col.append(b); col.append(label(JOURS[jj.weekday()], "petit", xalign=.5)); g.append(col)
        c.append(g)
        c.append(groupe_titre("Aujourd'hui, par appli — limite quotidienne (une alerte, rien n'est bloqué)"))
        if not auj: c.append(info("Rien encore aujourd'hui."))
        lim = dict(self.cfg.get("temps_limites") or {})
        for nom, t in auj[:15]:
            def poser(v, nom=nom):
                L = dict(self.cfg.get("temps_limites") or {})
                if v == "0": L.pop(nom, None)
                else: L[nom] = int(v)
                self.regler(temps_limites=L)
            dd = deroulant([("0", "Sans limite"), ("15", "15 min"), ("30", "30 min"), ("60", "1 h"), ("120", "2 h"), ("180", "3 h"), ("240", "4 h")],
                           str(lim.get(nom, 0)), poser, 140)
            c.append(reglage("app-window", nom, TE.duree(t) + (" · limite %s" % TE.duree(lim[nom] * 60) if nom in lim else ""), droite=dd))

    def p_sauvegarde(self, c, cle):
        c.append(info("Deux protections complémentaires : vos dossiers (photos, documents, projets) sur un disque externe ou en ligne, et des instantanés du système pour revenir en arrière après une mauvaise mise à jour."))
        c.append(reglage("archive", "Sauvegarde de mes dossiers", "Automatique, chiffrée, sur disque externe ou en ligne (Déjà Dup)", droite=bouton("Configurer", None, "pilule", rappel=lambda: S.detacher("deja-dup"))))
        c.append(reglage("rotate-ccw", "Restaurer un fichier", "Retrouver une version précédente d'un fichier ou d'un dossier", droite=bouton("Restaurer", None, "fantome", rappel=lambda: S.detacher(["deja-dup", "--restore"]))))
        c.append(groupe_titre("Instantanés du système"))
        etat = (S.out("/usr/local/sbin/xiii-instantanes etat 2>/dev/null") or "? 0").split()
        fs = etat[0] if etat else "?"
        if fs == "btrfs" and os.path.exists("/etc/snapper/configs/root"):
            c.append(info("Un instantané est pris avant chaque installation ou mise à jour, et chaque jour. Ils ne copient rien : ils ne prennent presque pas de place. "
                          "Si l'ordinateur ne démarre plus, choisissez « Revenir à un état précédent » dans le menu de démarrage ; après trois démarrages ratés, OS XIII revient tout seul en arrière. "
                          "Vos fichiers personnels ne sont jamais touchés."))
            c.append(reglage("camera", "Créer un point de retour maintenant", "Avant une manipulation risquée", droite=bouton("Créer", "plus", "pilule", rappel=lambda: demander(self.win, "Nouveau point de retour", "Description (facultative)", "",
                     lambda t: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-instantanes", "creer", t or "Point de retour manuel"]).returncode,
                                         lambda r: (self.toast("Point de retour créé" if r == 0 else "Création annulée"), self.aller("sauvegarde", False)))))))
            L = [l.split("|", 3) for l in (S.out("/usr/local/sbin/xiii-instantanes liste 2>/dev/null") or "").splitlines() if l.count("|") >= 3]
            TY = {"pre": "Avant installation", "post": "Après installation", "single": "Point de retour"}
            for n, d, t, de in reversed(L[-15:]):
                try: dd = datetime.datetime.strptime(d, "%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc).astimezone().strftime("%d/%m/%Y à %H:%M")
                except ValueError: dd = d
                if "timeline" in de: de = "Instantané quotidien"
                c.append(reglage("history", dd, "%s — %s" % (TY.get(t, t), de), droite=bouton("Revenir", None, "fantome", rappel=lambda n=n, dd=dd: confirmer(self.win, "Revenir à l'état du %s ?" % dd,
                         "Le système (logiciels et réglages) redeviendra tel qu'il était. Vos fichiers personnels ne changent pas. Le système actuel est gardé 7 jours. L'ordinateur redémarrera.", "Revenir et redémarrer",
                         lambda _: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-instantanes", "restaurer", n, "manuel"]).returncode,
                                             lambda r: S.detacher(["systemctl", "reboot"]) if r == 0 else self.toast("Retour annulé ou impossible"))))))
            if not L: c.append(info("Aucun instantané pour le moment : le premier sera créé au prochain démarrage."))
        elif fs == "btrfs":
            c.append(info("Les instantanés seront activés automatiquement une minute après le prochain démarrage."))
        else:
            if fs in ("overlay", "squashfs", "tmpfs"):
                c.append(info("Vous utilisez OS XIII depuis la clé : rien n'est modifié sur l'ordinateur. Les instantanés seront actifs une fois OS XIII installé (en Btrfs, le choix par défaut)."))
            else:
                c.append(info("Le disque système de cet ordinateur est formaté en %s. Les instantanés rapides demandent Btrfs, le choix par défaut des nouvelles installations d'OS XIII "
                              "(il faudrait réinstaller pour en profiter). En attendant, Timeshift peut faire des copies du système (plus lentes, elles prennent de la place) "
                              "et le menu de démarrage propose toujours un démarrage de secours." % fs))
            c.append(reglage("history", "Copies du système (Timeshift)", "Restaurer le système à une date précédente", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("pkexec timeshift-launcher"))))
        c.append(groupe_titre("Si l'ordinateur ne démarre plus"))
        c.append(info("Au démarrage, le menu OS XIII propose : démarrage de secours (dernier noyau qui a fonctionné), mode sans échec graphique, Réparer OS XIII (menu de réparation sans bureau) "
                      "et Revenir à un état précédent. Depuis la clé OS XIII, l'outil « Réparer OS XIII » refait aussi le démarrage."))

    def p_evenements(self, c, cle):
        from . import fiabilite as F
        c.append(info("Tout ce qui est arrivé au système ces 30 derniers jours, en clair."))
        haut = boite(False, 8)
        filtre = [None]; liste = boite(True, 0)
        TY = F.TYPES
        def remplir():
            vider(liste); n = 0
            for d, t, msg in EV:
                if filtre[0] and t != filtre[0]: continue
                ic, nom = TY.get(t, ("info", t))
                sous = d.strftime("%d/%m/%Y à %H:%M") + " · " + nom
                droite = None
                if t == "plantage":
                    f = os.path.join(os.path.expanduser("~/Rapports XIII"), msg.split("rapport : ")[-1])
                    droite = bouton("Voir", None, "fantome", rappel=lambda f=f: S.detacher(["xdg-open", f]))
                liste.append(reglage(ic, msg, sous, droite=droite)); n += 1
                if n >= 200: break
            if not n: liste.append(info("Rien à signaler."))
        EV = []
        types = [(None, "Tout"), ("echec", "Démarrages ratés"), ("arret", "Arrêts brutaux"), ("restauration", "Retours arrière"), ("plantage", "Plantages"),
                 ("logiciel", "Logiciels"), ("maj", "Mises à jour"), ("disque", "Disque"), ("demarrage", "Démarrages")]
        haut.append(dim(deroulant(types, None, lambda v: (filtre.__setitem__(0, v or None), remplir())), 220))
        haut.append(boite(False, 0, hexpand=True))
        haut.append(bouton("Dossier des rapports", "folder-open", "fantome", rappel=lambda: (os.makedirs(os.path.expanduser("~/Rapports XIII"), exist_ok=True), S.detacher(["xdg-open", os.path.expanduser("~/Rapports XIII")]))))
        c.append(haut)
        c.append(groupe_titre("Santé des disques"))
        sd = boite(True, 0); c.append(sd); sd.append(info("Vérification…"))
        def sante(L):
            vider(sd)
            if not L: sd.append(info("L'état de santé des disques n'est pas disponible sur cet ordinateur.")); return
            IC = {"bon": ("circle-check", "Bon état"), "attention": ("triangle-alert", "À surveiller"), "critique": ("octagon-alert", "En danger"), "inconnu": ("circle-help", "Inconnu")}
            for d in L:
                ic, et = IC.get(d["etat"], IC["inconnu"])
                plus = []
                if d.get("temperature"): plus.append("%d °C" % d["temperature"])
                if d.get("heures"): plus.append("%d h d'utilisation" % d["heures"])
                sd.append(reglage(ic, "%s (%s) — %s" % (d["nom"], d["taille"], et), d["detail"] + ((" · " + " · ".join(plus)) if plus else "")))
        S.en_fond(F.sante_disques, sante)
        c.append(groupe_titre("Événements"))
        c.append(liste); liste.append(info("Chargement…"))
        def charge(L): EV[:] = L; remplir()
        S.en_fond(F.evenements, charge)

    # ================================================================== MISES À JOUR
    def p_maj(self, c, cle):
        """Une seule page, un seul bouton : OS XIII (depuis GitHub) et logiciels Debian, vérifiés dès l'ouverture."""
        from . import maj
        v = maj.version(); i = S.infos_systeme()
        etat = {"canal": "stable" if v.get("branche") in ("main", "stable") else "beta", "xiii": None, "deb": None}
        h = boite(False, 16, "hero"); h.append(ico("refresh-cw", 40, "c"))
        col = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
        self.maj_titre = label("Recherche des mises à jour…", "hero-grand"); col.append(self.maj_titre)
        col.append(label("OS XIII %s · canal %s · %s" % (v.get("version", "?"), "Stable" if etat["canal"] == "stable" else "Beta", i["base"]), "attenue", wrap=True))
        h.append(col)
        b_tout = bouton("Tout mettre à jour", "download", "pilule", rappel=lambda: tout()); b_tout.set_visible(False); h.append(b_tout); c.append(h)
        zone = boite(True, 6); c.append(zone)
        suivi = boite(True, 6); c.append(suivi)

        def verifier():
            vider(zone); vider(suivi); b_tout.set_visible(False); self.maj_titre.set_text("Recherche des mises à jour…")
            etat["xiii"] = etat["deb"] = None
            S.en_fond(lambda: maj.verifier(etat["canal"]), lambda r: (etat.__setitem__("xiii", r), rendu()))
            S.en_fond(lambda: S.maj_disponibles(False), lambda r: (etat.__setitem__("deb", r), rendu()))

        def rendu():
            if etat["xiii"] is None or etat["deb"] is None: return
            vider(zone); x, d = etat["xiii"], etat["deb"]
            xi = isinstance(x, dict) and x.get("dispo"); di = isinstance(d, list) and len(d) > 0
            if isinstance(x, Exception):
                zone.append(reglage("cloud-off" if os.path.exists(theme.LUCIDE + "/cloud-off.svg") else "cloud", "OS XIII : vérification impossible", "Pas de connexion à GitHub ? (%s)" % str(x)[:80]))
            elif xi:
                zone.append(reglage("sparkles", "OS XIII : nouvelle version disponible", "%d nouveauté(s) — interface, applis XIII, corrections" % len(x["nouveautes"])))
                ex = Gtk.Expander(label="Voir les nouveautés"); lb = boite(True, 2, margin_start=12)
                for dt, m in x["nouveautes"][:40]: lb.append(label("• %s — %s" % (dt, m), "petit", wrap=True))
                ex.set_child(lb); zone.append(ex)
            elif x.get("plus_ancien"):
                zone.append(reglage("check", "OS XIII : rien de plus récent sur le canal Stable", "Votre version Beta est plus récente que la version Stable actuelle"))
            else:
                zone.append(reglage("check", "OS XIII est à jour", "Dernière version du canal : %s (%s)" % (x["distant"], x["date"])))
            if di:
                zone.append(reglage("package", "Logiciels et système Debian : %d mise(s) à jour" % len(d), ", ".join(p for p, _ in d[:6]) + ("…" if len(d) > 6 else "")))
            elif isinstance(d, list):
                zone.append(reglage("check", "Logiciels et système Debian à jour", "Selon la dernière recherche du système"))
            if xi or di:
                self.maj_titre.set_text("Mises à jour disponibles"); b_tout.set_visible(True)
            else:
                self.maj_titre.set_text("Tout est à jour")

        def tout():
            x = etat["xiii"]; xi = isinstance(x, dict) and x.get("dispo")
            b_tout.set_visible(False); vider(suivi)
            if xi: suivi.append(info("Un instantané du système est créé d'abord : en cas de souci, revenez en arrière depuis le menu de démarrage ou Paramètres › Sauvegardes. "
                                     "Vos fichiers, projets, jeux et réglages ne sont pas touchés."))
            pb = Gtk.ProgressBar(pulse_step=.04); suivi.append(pb); journal = label("", "petit", "attenue", wrap=True); suivi.append(journal)
            src = GLib.timeout_add(120, lambda: (pb.pulse(), True)[1])
            cmd = ["pkexec", "xiii-maj-systeme", "appliquer", x["canal"] if xi else etat["canal"], x["distant"] if xi else "-"] + (["--avec-debian"] if xi else [])
            self.maj_titre.set_text("Mise à jour en cours…")
            p_ = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            def lire(src_, cond):
                l = p_.stdout.readline()
                if l: journal.set_text(l.strip()[20:] or l.strip()); return True
                GLib.source_remove(src); pb.set_fraction(1); ok = p_.wait() == 0
                if not ok:
                    self.maj_titre.set_text("Mise à jour interrompue"); journal.set_text("Rien n'a été perdu. Détails : journal des mises à jour (bouton ci-dessous)."); return False
                self.maj_titre.set_text("Tout est à jour ✓")
                if xi:
                    S.detacher(["xiii-relancer-bureau"])        # barre, panneaux et modes relancés avec le nouveau code, fenêtres gardées
                    journal.set_text("OS XIII est à jour : la barre, les panneaux et les modes du bureau viennent d'être relancés avec la nouvelle version "
                                     "(vos fenêtres restent ouvertes). Les applis XIII déjà ouvertes, dont ces Paramètres, se mettent à jour en les rouvrant.")
                    r = boite(False, 8)
                    r.append(bouton("Rouvrir les Paramètres", None, "pilule", rappel=lambda: (S.detacher(["xiii-parametres", "--page", "maj"]), self.win.close())))
                    r.append(bouton("Redémarrer la session", None, "fantome", rappel=lambda: S.detacher(["labwc", "--exit"])))
                    suivi.append(r)
                else:
                    journal.set_text("Logiciels et système Debian à jour.")
                return False
            GLib.io_add_watch(p_.stdout, GLib.IO_IN | GLib.IO_HUP, lire)

        c.append(groupe_titre("Réglages"))
        def chg_canal(x): etat["canal"] = x; verifier()
        c.append(reglage("git-branch", "Canal d'OS XIII", "Stable : versions publiées · Beta : nouveautés en avant-première",
                         droite=deroulant([("stable", "Stable"), ("beta", "Beta")], etat["canal"], chg_canal)))
        c.append(reglage("bell", "Vérifier automatiquement", "Une fois par jour, notification quand une nouvelle version d'OS XIII est disponible",
                         droite=interrupteur(self.cfg.get("maj_auto", True), lambda on: self.regler(maj_auto=on))))
        r = boite(False, 8)
        r.append(bouton("Rechercher à nouveau", "refresh-cw", "fantome", rappel=verifier))
        if os.path.exists("/usr/share/xiii/NOUVEAUTES.md"): r.append(bouton("Nouveautés de la version", "sparkles", "fantome", rappel=lambda: S.detacher(["xdg-open", "/usr/share/xiii/NOUVEAUTES.md"])))
        r.append(bouton("Journal des mises à jour", "scroll-text" if os.path.exists(theme.LUCIDE + "/scroll-text.svg") else "file-text", "fantome",
                        rappel=lambda: S.detacher(["xdg-open", "/var/log/xiii-maj.log"])))
        c.append(r)
        verifier()
