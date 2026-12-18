# OS XIII — modes Fiction, Multicam et Backup en tableaux de bord (refonte Studio, lot 3, déc. 2026).
# Même colonne et même grille que le mode Production (prod.py), avec les cartes propres à chaque mode.
# Application développée par Matthieu Lamotte.
import os, time, shutil, datetime
from gi.repository import Gtk, GLib
from . import config, systeme as S
from .ui import *
from .prod import Production, JOURS, MOIS, MOIS_C, Anneau

CHRONO = {"debut": None, "cumul": 0.0}          # chronomètre d'émission (Multicam), garde sa valeur entre deux affichages
PRINCIPAUX = {"fiction": ["scripto", "callsheeto", "decoup", "cadro"], "multicam": ["conduco", "melango", "graphico", "runo"]}
NOMS_SUITE = {"callsheeto": "CALL SHEETO"}


class Bord(Production):
    """Base des tableaux de bord des modes : pages communes et grille à placement automatique."""
    SECTIONS = []

    def pages(self, V, mode):
        self.pile.add_named(self.p_outils(mode), "tableau")
        self.pile.add_named(V.p_widgets(self.DIRECT), "direct")

    def maj_comptes(self): pass

    def nb_colonnes(self):
        return min(4, super().nb_colonnes())

    def disposer(self, v, cartes):
        """cartes : [(widget, largeur sur 4)] ; rangées remplies de gauche à droite, largeurs ramenées à la grille (2 ou 4 colonnes)."""
        self.cols = n = self.nb_colonnes()
        g = Gtk.Grid(column_spacing=16, row_spacing=16, column_homogeneous=True); v.append(g)
        x = y = 0
        for w, l in cartes:
            if not w: continue
            l = max(1, min(n, l if n == 4 else (2 if l >= 2 else 1)))
            if x + l > n: x, y = 0, y + 1
            g.attach(w, x, y, l, 1); x += l
        return g

    def remplir_accueil(self):
        v = boite(True, 20, margin_start=36, margin_end=36, margin_top=28, margin_bottom=36)
        self.tete(v, self.sous_titre(), self.boutons())
        self.disposer(v, self.cartes())
        self.accueil.set_child(v)

    def boutons(self):
        return [bouton("Tous les outils", "layout-grid", "fantome", rappel=lambda: self.aller("tableau"))]

    def zone(self):
        z = self.V.zone_fenetres(); z.add_css_class("w-carte"); return z

    # --- page « Tous les outils » : tuiles et applis épinglées au mode
    def p_outils(self, mode):
        from .modes import OUTILS
        sc, v = self.V.page("Tous les outils", "Clic droit sur une appli épinglée pour la retirer de ce mode.")
        g = Gtk.FlowBox(max_children_per_line=8, min_children_per_line=3, selection_mode=Gtk.SelectionMode.NONE, column_spacing=12, row_spacing=12, homogeneous=True)
        ep = self.sh.cfg.get("mode_epingles", {}).get(mode, [])
        from . import apps
        for t, i, nom, ic in OUTILS.get(mode, []) + [("app", e, None, None) for e in ep]:
            a = apps.par_id(i) if t == "app" else None
            if t == "app" and not a and i != "xiii-blackmagic.desktop": continue
            g.append(self.V.tuile(mode, t, i, nom or (a.get_display_name() if a else i), ic, i in ep))
        plus = Gtk.Button(); plus.add_css_class("tuile-mode"); plus.add_css_class("tuile-plus")
        pv = boite(True, 8, valign=Gtk.Align.CENTER); pv.append(ico("plus", 34, "d")); pv.append(label("Épingler une app", "petit", "attenue", xalign=0.5)); plus.set_child(pv)
        plus.connect("clicked", lambda b: self.V.choisir_app(b, mode)); g.append(plus)
        v.append(g)
        return sc

    # --- cartes partagées
    def c_timecode(self):
        """Timecode en grand : LTC reçu par « Timecode LTC », sinon l'horloge du PC."""
        from . import ltc
        c = self.carte("Timecode", droite=bouton("Générateur LTC", None, "plat", rappel=lambda: S.detacher("xiii-timecode")))
        tc = label("--:--:--:--", "w-tc", xalign=0); c.append(tc)
        et = label("", "petit", "attenue"); c.append(et)
        fps = int(self.sh.cfg.get("timecode_fps", 25)) or 25
        def tic():
            if tc.get_root() is None: return False
            t = "10:24:13:08" if S.DEMO else ltc.lire_partage(1.0)
            if t: et.set_text("Signal LTC reçu · %d i/s" % fps)
            else:
                n = time.time(); lt = time.localtime(n)
                t = "%02d:%02d:%02d:%02d" % (lt.tm_hour, lt.tm_min, lt.tm_sec, int((n % 1) * fps))
                et.set_text("Horloge du PC · %d i/s · pas de signal LTC" % fps)
            tc.set_text(t); return True
        tic(); GLib.timeout_add(80, tic)
        return c

    def c_principaux(self):
        """Les quatre outils du plateau, en grandes tuiles."""
        from .modes import icone_outil, lancer_outil
        c = self.carte("Outils du plateau")
        r = Gtk.Grid(column_spacing=12, row_spacing=12, column_homogeneous=True)
        for k, i in enumerate(PRINCIPAUX[self.mode]):
            b = Gtk.Button(); b.add_css_class("w-outil"); x = boite(False, 12)
            x.append(icone_outil("suite", i, None, 36)); x.append(label(NOMS_SUITE.get(i, i.upper()), "gras", hexpand=True, ellipsize=True)); x.append(ico("arrow-up-right", 16, "d"))
            b.set_child(x); b.connect("clicked", lambda _b, i=i: lancer_outil("suite", i)); r.attach(b, k % 4, k // 4, 1, 1)
        c.append(r)
        return c

    def c_widget(self, nom):
        """Carte du tableau des widgets (météo, conducteur, NDI…), au style des autres cartes."""
        fn = getattr(self.V.tb, "w_" + nom, None)
        try: w = fn()
        except Exception as e: w = self.carte(nom.capitalize()); w.append(label(str(e), "petit", "attenue", wrap=True)); return w
        w.remove_css_class("carte"); w.add_css_class("w-carte"); w.set_size_request(-1, -1)
        return w


class Fiction(Bord):
    NOM = "Fiction"
    DIRECT = ["timecode", "plan", "jour", "meteo", "offload"]
    SECTIONS = [("PLATEAU", [("accueil", "layout-dashboard", "Vue d'ensemble")]), ("EN DIRECT", [("direct", "radio-tower", "Tableau en direct")])]

    def sous_titre(self):
        j = self.journee()
        if not j: return "Pas de plan de travail importé"
        S_ = j.get("scenes") or []; f = len(self.faites(j))
        return "Jour %s · %s · %d séquence%s, %d tournée%s" % (j.get("n", "?"), self.quand(j.get("date") or ""), len(S_), "s" if len(S_) > 1 else "", f, "s" if f > 1 else "")

    def cartes(self):
        return [(self.c_timecode(), 2), (self.c_journee(), 2),
                (self.c_session([], "Minuteur de scène", (self.prochaine() or {}).get("titre")), 1), (self.c_widget("meteo"), 1), (self.c_notes(), 2),
                (self.c_principaux(), 4), (self.c_widget("offload"), 2), (self.c_widget("jour"), 2), (self.zone(), 4)]

    def journee(self):
        """Journée du plan de travail PLANO : aujourd'hui, sinon la prochaine, sinon la dernière."""
        try: J = sorted((self.studio.plan_de_travail() or {}).get("days") or [], key=lambda d: d.get("date") or "")
        except Exception: J = []
        a = datetime.date.today().isoformat()
        return next((d for d in J if (d.get("date") or "") >= a), J[-1] if J else None)

    def faites(self, j):
        return set(self.d.lire("fiction", {}).get("faites", {}).get(j.get("date") or "", []))

    def prochaine(self):
        j = self.journee()
        if not j: return None
        f = self.faites(j)
        s = next((s for s in j.get("scenes") or [] if str(s.get("seq", "")) not in f), None)
        return {"titre": "Séq. %s · %s" % (s.get("seq", ""), s.get("decor", ""))} if s else None

    def c_journee(self):
        from .modes import lancer_outil
        j = self.journee()
        c = self.carte("Journée de tournage", droite=bouton("PLANO", None, "plat", rappel=lambda: lancer_outil("suite", "plano")))
        if not j:
            e = boite(False, 8, "w-note"); e.append(label("Pas encore de plan de travail. Créez-le dans PLANO : il s'affiche ici jour par jour.", "petit", wrap=True, hexpand=True)); c.append(e)
            return c
        L = j.get("scenes") or []; f = self.faites(j)
        h = boite(False, 12)
        h.append(Anneau(len(f) / len(L) if L else 0, "%d/%d" % (len(f), len(L)), "tournées", self.p, 76))
        t = boite(True, 2, valign=Gtk.Align.CENTER); t.append(label("Jour %s" % j.get("n", "?"), "w-grand")); t.append(label(self.quand(j.get("date") or "").capitalize(), "attenue")); h.append(t)
        c.append(h)
        for s in L[:8]:
            k = str(s.get("seq", ""))
            txt = "Séq. %s · %s %s · %s" % (k, s.get("ie", ""), s.get("decor", ""), s.get("effet", ""))
            cb = Gtk.CheckButton(active=k in f, tooltip_text=txt); cb.set_child(label(txt, ellipsize=True))
            def coche(w, k=k, d_=j.get("date") or ""):
                F = self.d.lire("fiction", {}); L_ = set(F.setdefault("faites", {}).get(d_, []))
                (L_.add if w.get_active() else L_.discard)(k); F["faites"][d_] = sorted(L_); self.d.ecrire("fiction")
                GLib.idle_add(lambda: (self.aller("accueil"), False)[1])
            cb.connect("toggled", coche); c.append(cb)
        if len(L) > 8: c.append(label("+ %d séquences dans PLANO" % (len(L) - 8), "w-id"))
        return c

    def c_notes(self):
        """Notes du plateau, gardées par jour dans le projet (enregistrées en tapant)."""
        a = datetime.date.today().isoformat(); N = self.d.lire("notes_plateau", {})
        c = self.carte("Notes du plateau", droite=label("aujourd'hui", "w-id"))
        tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=10, bottom_margin=10, left_margin=12, right_margin=12, vexpand=True)
        tv.add_css_class("w-saisie"); tv.set_size_request(-1, 110); tv.get_buffer().set_text(N.get(a, "")); c.append(tv)
        tv.update_property([Gtk.AccessibleProperty.LABEL], ["Notes du plateau du jour"])
        src = [0]
        def garder():
            b = tv.get_buffer(); N[a] = b.get_text(b.get_start_iter(), b.get_end_iter(), False); self.d.ecrire("notes_plateau"); src[0] = 0; return False
        def change(*_):
            if src[0]: GLib.source_remove(src[0])
            src[0] = GLib.timeout_add(600, garder)
        tv.get_buffer().connect("changed", change)
        c.append(label("Enregistrées dans le projet, une page par jour.", "petit", "attenue"))
        return c


class Multicam(Bord):
    NOM = "Multicam"
    DIRECT = ["timecode", "conducteur", "ndi", "duo", "systeme"]
    SECTIONS = [("RÉGIE", [("accueil", "layout-dashboard", "Vue d'ensemble")]), ("EN DIRECT", [("direct", "radio-tower", "Tableau en direct")])]

    def sous_titre(self):
        return "Émission en cours depuis %s" % self.duree(self.ecoule()) if CHRONO["debut"] else "Régie prête"

    def cartes(self):
        return [(self.c_timecode(), 2), (self.c_chrono(), 1), (self.c_regie(), 1),
                (self.c_principaux(), 4),
                (self.c_widget("conducteur"), 2), (self.c_widget("ndi"), 1), (self.c_stockage(), 1),
                (self.c_widget("duo"), 2), (self.zone(), 4)]

    @staticmethod
    def ecoule():
        return CHRONO["cumul"] + (time.time() - CHRONO["debut"] if CHRONO["debut"] else 0)

    @staticmethod
    def duree(s):
        s = int(s); return "%02d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60)

    def c_chrono(self):
        """Chronomètre d'émission : départ, pause, remise à zéro."""
        c = self.carte("Chrono d'émission")
        l = label("00:00:00", "w-chiffre", xalign=0); c.append(l)
        et = label("", "petit", "attenue"); c.append(et)
        r = boite(False, 8); go = Gtk.Button(); go.add_css_class("pilule"); raz = bouton("Remise à zéro", None, "fantome"); r.append(go); r.append(raz); c.append(r)
        def maj():
            if l.get_root() is None: return False
            l.set_text(self.duree(self.ecoule())); go.set_label("Pause" if CHRONO["debut"] else ("Reprendre" if CHRONO["cumul"] else "Antenne"))
            et.set_text("à l'antenne" if CHRONO["debut"] else ("en pause" if CHRONO["cumul"] else "prêt")); return True
        def basculer(*_):
            if CHRONO["debut"]: CHRONO.update(cumul=self.ecoule(), debut=None)
            else: CHRONO["debut"] = time.time()
            maj()
        go.connect("clicked", basculer); raz.connect("clicked", lambda *_: (CHRONO.update(debut=None, cumul=0.0), maj()))
        self.session_basculer = basculer; go.set_tooltip_text("Lancer ou mettre en pause (Espace)")
        maj(); GLib.timeout_add(500, maj)
        return c

    def c_regie(self):
        """Raccourcis vers les applis de régie installées."""
        from . import apps
        from .modes import lancer_outil
        c = self.carte("Régie")
        for i, n, ic in (("xiii-tally.desktop", "Tally", "lightbulb"), ("xiii-retour.desktop", "Retour plateau", "monitor-play"),
                         ("xiii-multiview.desktop", "Multiview", "grid-2x2"), ("xiii-mires.desktop", "Mires", "rectangle-horizontal")):
            if apps.par_id(i) or S.DEMO:
                b = Gtk.Button(); b.add_css_class("w-kv"); x = boite(False, 10); x.append(ico(ic, 16, "d")); x.append(label(n, hexpand=True)); x.append(ico("arrow-up-right", 14, "d"))
                b.set_child(x); b.connect("clicked", lambda _b, i=i: lancer_outil("app", i)); c.append(b)
        return c

    def c_stockage(self):
        """Place libre sur les disques d'enregistrement branchés (et le disque du PC)."""
        c = self.carte("Enregistreurs")
        L = [("Ce PC", os.path.expanduser("~"))]
        for base in ("/media", "/run/media", "/mnt"):
            for r, ds, _f in os.walk(base):
                if r.count(os.sep) - base.count(os.sep) >= 2: ds[:] = []
                for d in ds:
                    p = os.path.join(r, d)
                    if os.path.ismount(p): L.append((d, p))
        for n, p in L[:4]:
            try: u = shutil.disk_usage(p)
            except OSError: continue
            h = boite(False, 8); h.append(label(n, "petit", "gras", hexpand=True, ellipsize=True)); h.append(label("%s libres" % S.humain(u.free), "w-id")); c.append(h)
            pb = Gtk.ProgressBar(fraction=(u.total - u.free) / u.total if u.total else 0); pb.add_css_class("w-progres"); c.append(pb)
        return c


class Backup(Bord):
    NOM = "Backup"
    DIRECT = ["offload", "systeme"]
    SECTIONS = [("DÉCHARGEMENT", [("accueil", "layout-dashboard", "Vue d'ensemble")]), ("EN DIRECT", [("direct", "radio-tower", "Historique et système")])]

    def __init__(self, V, mode):
        from . import backup as B
        if not V.backup: V.backup = B.Moteur(V.shell)
        self.B = V.backup
        super().__init__(V, mode)

    def sous_titre(self):
        en = sum(1 for t in self.B.transferts if t["etat"] in ("copie", "verification"))
        return ("%d transfert%s en cours" % (en, "s" if en > 1 else "")) if en else ("Déchargement automatique activé" if self.B.auto else "Branchez une carte pour commencer")

    def cartes(self):
        V = self.V
        sup = self.carte("Supports branchés"); V.zone_supports = boite(True, 8); sup.append(V.zone_supports)
        tr = self.carte("Transferts"); V.zone_transferts = boite(True, 8); tr.append(V.zone_transferts)
        V._sig_backup = None
        return [(self.c_reglage(), 2), (self.c_destination(), 2), (sup, 4), (tr, 4), (self.c_apres(), 2), (self.c_widget("offload"), 2), (self.c_arbre(), 4)]

    def remplir_accueil(self):
        super().remplir_accueil(); self.V.maj_backup()

    def c_reglage(self):
        B = self.B; c = self.carte("Transfert")
        en = Gtk.Entry(text=B.nom, placeholder_text="Nom du transfert, ex. J03_CAM-A"); en.connect("changed", lambda w: B.set_nom(w.get_text())); c.append(en)
        en.update_property([Gtk.AccessibleProperty.LABEL], ["Nom du transfert"])
        r = boite(False, 8); r.append(label("Décharger dès qu'une carte est branchée", "petit", hexpand=True, wrap=True))
        sw = Gtk.Switch(active=B.auto, valign=Gtk.Align.CENTER); sw.update_property([Gtk.AccessibleProperty.LABEL], ["Déchargement automatique"]); sw.connect("notify::active", lambda w, *_: B.set_auto(w.get_active())); r.append(sw); c.append(r)
        r = boite(False, 8); r.append(label("Somme de contrôle", "petit", hexpand=True))
        algos = ["xxh64", "md5", "sha256"]; dd = Gtk.DropDown.new_from_strings(["xxHash64 (rapide)", "MD5", "SHA-256"])
        dd.update_property([Gtk.AccessibleProperty.LABEL], ["Somme de contrôle"]); dd.set_selected(algos.index(B.algo) if B.algo in algos else 0); dd.connect("notify::selected", lambda d, *_: B.set_algo(algos[d.get_selected()])); r.append(dd); c.append(r)
        return c

    def c_destination(self):
        B = self.B; c = self.carte("Destinations"); m = os.path.expanduser("~")
        d2 = B.destination2()
        for cle, val, fn in (("Copie principale", B.destination().replace(m, "~"), lambda: B.choisir_destination(self.V.recharger)),
                             ("Deuxième copie", d2.replace(m, "~") if d2 else "aucune", lambda: B.choisir_destination2(self.V.recharger))):
            b = Gtk.Button(); b.add_css_class("w-kv"); b.set_tooltip_text("Changer"); x = boite(False, 8)
            x.append(label(cle, "w-cle", hexpand=True)); x.append(label(val, "w-val", ellipsize=True, largeur=28)); x.append(ico("chevron-right", 14, "d")); b.set_child(x)
            b.connect("clicked", lambda _b, fn=fn: fn()); c.append(b)
        if d2: c.append(bouton("Retirer la deuxième copie", None, "plat", rappel=lambda: (config.modifier(backup_destination2=""), self.V.recharger())))
        try: u = shutil.disk_usage(B.destination()); c.append(label("%s libres sur la copie principale" % S.humain(u.free), "petit", "attenue"))
        except OSError: pass
        return c

    def c_apres(self):
        c = self.carte("Après le déchargement"); cf = self.sh.cfg
        for cle, txt in (("backup_vers_suite", "Envoyer le rapport à BACKUPO et DOSSIER"), ("backup_ejecter", "Éjecter la carte si tout est vérifié")):
            cb = Gtk.CheckButton(label=txt, active=bool(cf.get(cle, cle == "backup_vers_suite")))
            cb.connect("toggled", lambda w, k=cle: config.modifier(_histo=False, **{k: w.get_active()})); c.append(cb)
        px = boite(False, 8); px.append(label("Proxies", "petit", hexpand=True))
        kinds = ["non", "h264", "prores"]; dd = Gtk.DropDown.new_from_strings(["Aucun", "H.264 540p (léger)", "ProRes Proxy 720p"])
        dd.set_selected(kinds.index(cf.get("backup_proxies", "non")) if cf.get("backup_proxies", "non") in kinds else 0)
        dd.connect("notify::selected", lambda w, *_: config.modifier(_histo=False, backup_proxies=kinds[w.get_selected()])); px.append(dd); c.append(px)
        def journee():
            f = self.B.rapport_journee()
            S.detacher(["notify-send", "-a", "Backup", "-i", "file-text", "Rapport de tournage", ("PDF créé et envoyé à DOSSIER : " + os.path.basename(f)) if f else "Aucun déchargement aujourd'hui."])
            if f: S.detacher(["xdg-open", f])
        c.append(bouton("Rapport de la journée", "file-text", "fantome", rappel=journee))
        return c

    def c_arbre(self):
        from .modes import arbre
        c = self.carte("Contenu de la copie principale", droite=bouton("Ouvrir", None, "plat", rappel=lambda: S.detacher(["xiii-fichiers", self.B.destination()])))
        a = arbre(self.B.destination()); a.set_size_request(-1, 220); c.append(a)
        return c
