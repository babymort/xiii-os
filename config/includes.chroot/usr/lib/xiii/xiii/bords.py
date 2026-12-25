# OS XIII — modes Fiction, Multicam et Backup en tableaux de bord (refonte Studio, lot 3, déc. 2026).
# Même colonne et même grille que le mode Production (prod.py), avec les cartes propres à chaque mode.
# Application développée par Matthieu Lamotte.
import os, time, shutil, datetime, json
from gi.repository import Gtk, GLib, Gio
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

    def preparer(self): pass

    def boutons(self):
        return [bouton("Tous les outils", "layout-grid", "fantome", rappel=lambda: self.aller("tableau"))]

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

    def suivre(self, zone, lire, dessiner, secondes=2):
        """Rappelle lire() hors de l'écran tant que la carte est visible ; dessiner(valeur) seulement quand la valeur change."""
        vu = [None]; occupe = [False]
        def recu(v):
            occupe[0] = False
            if isinstance(v, Exception) or zone.get_root() is None: return
            s_ = repr(v)
            if s_ != vu[0]: vu[0] = s_; vider(zone); dessiner(v)
        def tic():
            if not zone.get_mapped(): return False
            if not occupe[0]: occupe[0] = True; S.en_fond(lire, recu)
            return True
        zone.connect("map", lambda *_: (tic(), GLib.timeout_add(int(secondes * 1000), tic)))

    def c_sources(self, titre="Caméras"):
        """État de chaque caméra d'après Tally XIII : en direct, prête, au repos ; une régie qui ne répond plus est dite coupée."""
        c = self.carte(titre, droite=bouton("Tally", None, "plat", rappel=lambda: S.detacher("xiii-tally"))); z = boite(True, 10); c.append(z)
        MOTS = {"programme": ("En direct", "pgm"), "preview": ("Prête", "pvw"), "repos": ("Au repos", "")}
        def dessiner(d):
            if not d:
                z.append(label("Ouvrez Tally et indiquez votre régie (ATEM, vMix, TriCaster, MELANGO) : chaque caméra s'affiche ici, en direct ou prête.", "petit", "attenue", wrap=True)); return
            coupees = [s for s in d["sources"] if not s.get("connecte")]
            for s in coupees: z.append(label("%s coupé : %s" % (s["nom"], s.get("message") or "ne répond plus"), "petit", "w-alerte", wrap=True))
            perdu = bool(d["sources"]) and len(coupees) == len(d["sources"])
            g = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8, min_children_per_line=2, column_spacing=8, row_spacing=8, homogeneous=True)
            for k, v in sorted(d["cameras"].items(), key=lambda x: int(x[0])):
                mot, cl = ("Coupée", "") if perdu else MOTS.get(v["etat"], MOTS["repos"])
                x = boite(True, 2, "w-bus", "w-camera", *([cl] if cl else []))
                x.append(label(v.get("nom") or "Caméra %s" % k, "gras", xalign=.5, ellipsize=True)); x.append(label(mot, "petit", xalign=.5))
                g.append(x)
            z.append(g)
        def lire():
            if S.DEMO: return {"cameras": {str(i): {"etat": e, "nom": n} for i, (n, e) in enumerate((("Large", "repos"), ("Épaule", "programme"), ("Grue", "preview"), ("Public", "repos")), 1)}, "sources": [{"nom": "ATEM", "connecte": True}]}
            from . import tally_moteur as TM
            import urllib.request
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/api/etat" % int(TM.charger().get("port", 8790)), timeout=1) as r: d = json.load(r)
            except (OSError, ValueError): return None
            return {"cameras": {k: {"etat": v.get("etat"), "nom": v.get("nom")} for k, v in (d.get("cameras") or {}).items()}, "sources": [{x: s.get(x) for x in ("nom", "connecte", "message")} for s in d.get("sources") or []]}
        self.suivre(z, lire, dessiner, 1)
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

    def specs(self):
        return [("timecode", "Timecode", self.c_timecode, 2, 1), ("journee", "Journée de tournage", self.c_journee, 2, 1),
                ("minuteur", "Minuteur de scène", lambda: self.c_session([], "Minuteur de scène", (self.prochaine() or {}).get("titre")), 1, 1),
                ("meteo", "Météo", lambda: self.c_widget("meteo"), 1, 1), ("notes", "Notes du plateau", self.c_notes, 2, 1),
                ("scripte", "Carnet de scripte", self.c_scripte, 2, 1), ("cameras", "Caméras", self.c_sources, 2, 1),
                ("outils", "Outils du plateau", self.c_principaux, 4, 1), ("copies", "Copie des rushes", lambda: self.c_widget("offload"), 2, 1),
                ("jour", "Journée", lambda: self.c_widget("jour"), 2, 1), ("fenetres", "Applis ouvertes", self.zone, 4, 1)]

    def journee(self):
        """Journée du plan de travail PLANO : aujourd'hui, sinon la prochaine, sinon la dernière."""
        try: J = sorted((self.studio.plan_de_travail() or {}).get("days") or [], key=lambda d: d.get("date") or "")
        except Exception: J = []
        a = datetime.date.today().isoformat()
        return next((d for d in J if (d.get("date") or "") >= a), J[-1] if J else None)

    def faites(self, j):
        """Séquences cochées ici, et celles dont SCRIPTO a tous les plans du jour tournés."""
        d_ = j.get("date") or ""; P = {}
        for x in self.scripte().get("plans") or []:
            if x.get("date") == d_ and x.get("etat") != "drop": P.setdefault(str(x.get("seq", "")), []).append(x.get("etat") == "done")
        return set(self.d.lire("fiction", {}).get("faites", {}).get(d_, [])) | {k for k, v in P.items() if all(v)}

    def scripte(self):
        """Carnet envoyé par SCRIPTO (suite.py), relu à chaque affichage."""
        from . import horaires
        if S.DEMO: return {"nom": "Nuit blanche", "courant": "b", "plans": [{"id": "a", "date": "", "seq": "12", "plan": "1", "nom": "Léa entre", "etat": "done", "raccord": "", "prises": [{"n": "1", "st": "ok", "note": ""}]},
                           {"id": "b", "date": "", "seq": "12", "plan": "2", "nom": "Léa découvre Max", "etat": "wip", "raccord": "Lampe allumée, verre à moitié plein main gauche.",
                            "prises": [{"n": "1", "st": "ng", "note": "Avion"}, {"n": "2", "st": "ok", "note": "Bonne pour le jeu"}]}]}
        return horaires.lire().get("scripte") or {}

    def c_scripte(self):
        """Plan en cours dans SCRIPTO : ses prises, le raccord à surveiller, et ce qu'il reste à tourner."""
        from .modes import lancer_outil
        c = self.carte("Carnet de scripte", droite=bouton("SCRIPTO", None, "plat", rappel=lambda: lancer_outil("suite", "scripto"))); z = boite(True, 8); c.append(z)
        MOTS = {"ok": ("Bonne", "circle-check"), "mid": ("Moyenne", "circle-minus"), "ng": ("Mauvaise", "circle-x"), "fd": ("Faux départ", "undo-2")}
        def dessiner(d):
            P = d.get("plans") or []
            if not P: z.append(label("Ouvrez votre script dans SCRIPTO : le plan en cours et ses prises s'affichent ici.", "petit", "attenue", wrap=True)); return
            x = next((p for p in P if p["id"] == d.get("courant")), P[-1]); f = sum(p["etat"] == "done" for p in P)
            z.append(label("Séq. %s · plan %s" % (x["seq"] or "?", x["plan"] or "?"), "w-grand"))
            z.append(label("%s%d plan%s tourné%s sur %d" % ((x["nom"] + " · ") if x["nom"] else "", f, "s" if f > 1 else "", "s" if f > 1 else "", len(P)), "petit", "attenue", ellipsize=True))
            for t in x["prises"][-4:][::-1]:
                mot, ic = MOTS.get(t["st"], ("À noter", "circle")); r = boite(False, 10); r.append(ico(ic, 16, "t" if t["st"] == "ok" else "d")); r.append(label("Prise %s" % t["n"], "gras")); r.append(label(mot, "petit"))
                r.append(label(t["note"], "petit", "attenue", hexpand=True, ellipsize=True)); z.append(r)
            if not x["prises"]: z.append(label("Aucune prise notée sur ce plan.", "petit", "attenue"))
            if x["raccord"]: n = boite(False, 8, "w-note"); n.append(ico("link", 16, "d")); n.append(label("Raccord : " + x["raccord"], "petit", wrap=True, hexpand=True)); z.append(n)
        self.suivre(z, self.scripte, dessiner, 3)
        return c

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

    def specs(self):
        return [("timecode", "Timecode", self.c_timecode, 2, 1), ("chrono", "Chrono d'émission", self.c_chrono, 1, 1), ("regie", "Régie", self.c_regie, 1, 1),
                ("sources", "Caméras", self.c_sources, 4, 1), ("outils", "Outils du plateau", self.c_principaux, 4, 1), ("melangeur", "Mélangeur réseau", self.c_melangeur, 4, 1),
                ("conducteur", "Conducteur", lambda: self.c_widget("conducteur"), 2, 1), ("ndi", "Sources NDI", lambda: self.c_widget("ndi"), 1, 1),
                ("stockage", "Enregistreurs", self.c_stockage, 1, 1), ("duo", "Réseau", lambda: self.c_widget("duo"), 2, 1), ("fenetres", "Applis ouvertes", self.zone, 4, 1)]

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

    def c_melangeur(self):
        """Mélangeurs réseau : des ATEM, vMix ou OBS virtuels que Companion, Tally XIII et les Stream Deck pilotent comme les vrais."""
        from . import melangeur as M
        c = self.carte("Mélangeur réseau", droite=label("compatible Companion", "w-id"))
        vifs = boite(True, 14); form = boite(True, 10); c.append(vifs); c.append(form); sig = [None]; essai = [None]      # essai : numéro lancé, pour afficher son erreur
        def ips():
            L = []
            for l in S.out(["ip", "-4", "-o", "addr", "show"], 2).splitlines():
                p_ = l.split()
                if len(p_) > 3 and p_[1] != "lo": L.append((p_[3].split("/")[0], p_[1]))
            return L
        def note(ic, texte):
            n_ = boite(False, 10, "w-note"); n_.append(ico(ic, 16, "d")); n_.append(label(texte, "petit", wrap=True, hexpand=True)); return n_
        def formulaire(ouvert):
            vider(form); L = M.en_marche(); n = M.libre(L); R = M.reglages()
            if not ouvert:
                if n:
                    b = bouton("Ajouter un mélangeur", "plus", "fantome", rappel=lambda: formulaire(True)); b.set_halign(Gtk.Align.START); form.append(b)
                return
            if not L:
                form.append(label("Créez un mélangeur virtuel sur le réseau : Companion, Tally XIII et les Stream Deck le voient comme un vrai, "
                                  "à sa propre adresse IP, sur le même câble que ce PC. Pratique pour préparer une régie sans le matériel.", "petit", "attenue", wrap=True))
            g = Gtk.Grid(column_spacing=12, row_spacing=8)
            cles = list(M.TYPES); dt = Gtk.DropDown.new_from_strings([M.TYPES[k][0] for k in cles]); dt.set_selected(cles.index(R["type"]) if R["type"] in cles else 0)
            dt.update_property([Gtk.AccessibleProperty.LABEL], ["Type de mélangeur"])
            I = ips(); choix = ["propre", ""] + [a for a, _d in I] + ["autre"]
            di = Gtk.DropDown.new_from_strings(["Adresse propre au mélangeur (proposée)", "Celles du PC (même adresse que ce PC)"] + ["%s (adresse de ce PC, %s)" % x for x in I] + ["Choisir l'adresse…"])
            di.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse IP du mélangeur"])
            autre = Gtk.Entry(placeholder_text="ex. 192.168.1.240", visible=False); autre.update_property([Gtk.AccessibleProperty.LABEL], ["Autre adresse IP"])
            if not L and R["ip"] and R["ip"] in choix: di.set_selected(choix.index(R["ip"]))
            elif not L and R["ip"]: di.set_selected(len(choix) - 1); autre.set_text(R["ip"]); autre.set_visible(True)
            di.connect("notify::selected", lambda w, *_: autre.set_visible(choix[w.get_selected()] == "autre"))
            mel = Gtk.CheckButton(label="Piloter MELANGO : les coupes partent vers la vraie image", active=bool(R["melango"]))
            code = Gtk.Entry(text=R["code"], placeholder_text="Code (s'il y en a un)", visible=mel.get_active(), width_chars=16); code.update_property([Gtk.AccessibleProperty.LABEL], ["Code de la télécommande de MELANGO"])
            mel.connect("toggled", lambda w: code.set_visible(w.get_active()))
            g.attach(label("Type", "w-cle"), 0, 0, 1, 1); g.attach(dt, 1, 0, 1, 1)
            g.attach(label("Adresse IP", "w-cle"), 0, 1, 1, 1); g.attach(di, 1, 1, 1, 1); g.attach(autre, 2, 1, 1, 1)
            g.attach(mel, 0, 2, 2, 1); g.attach(code, 2, 2, 1, 1); form.append(g)
            e = M.lire_etat(essai[0]) if essai[0] else None
            if e and e.get("erreur"): form.append(note("triangle-alert", e["erreur"]))
            def go():
                ip = choix[di.get_selected()]; ip = autre.get_text().strip() if ip == "autre" else ip
                def lancer(ip):
                    num = M.libre() or 1; R2 = dict(R, type=cles[dt.get_selected()], ip=ip, melango=mel.get_active(), code=code.get_text().strip())
                    os.makedirs(os.path.dirname(M.REGLAGES), exist_ok=True); config.ecrire_json(M.REGLAGES, R2, ensure_ascii=False)
                    try: os.remove(M.fichier(M.ETAT, num))         # l'erreur d'un essai précédent
                    except OSError: pass
                    S.detacher(["xiii-melangeur", "--type", R2["type"], "--ip", ip, "--id", str(num)] + (["--melango"] + (["--code", R2["code"]] if R2["code"] else []) if R2["melango"] else [])); essai[0] = num
                if ip != "propre": lancer(ip); return
                from . import reseau as Rz                      # une adresse libre du réseau du PC, finissant par .240 comme un ATEM d'usine
                form.append(label("Recherche d'une adresse libre…", "petit", "attenue"))
                S.en_fond(lambda: (Rz.adresse_libre(Rz.route_defaut() or "") or "/").split("/")[0], lambda a: lancer(a if isinstance(a, str) and a else ""))
            r = boite(False, 8); r.append(bouton("Démarrer le mélangeur", "play", "pilule", role=self.sur_encre, rappel=go))
            if L: r.append(bouton("Annuler", None, "plat", rappel=lambda: formulaire(False)))
            form.append(r)
        def bloc(num, e):
            """Un mélangeur en marche : ses deux rangées, ses boutons, qui est connecté."""
            corps = boite(True, 10); dire = lambda t: M.commande(t, num)
            ip = e["ip"] if e["ip"] != "toutes" else (ips() or [("127.0.0.1", "")])[0][0]
            h = boite(False, 10); h.append(boite(False, 0, "w-point", "petit-point", "ok", valign=Gtk.Align.CENTER))
            h.append(label("%s · en écoute sur %s:%d" % (e["nom_type"], ip, e["port"]), "gras", hexpand=True, ellipsize=True))
            h.append(bouton("Arrêter", "square", "fantome", rappel=lambda: dire("stop"))); corps.append(h)
            for bus, cle_, cls in (("PROGRAMME", "programme", "pgm"), ("PREVIEW", "preview", "pvw")):
                r = boite(False, 6); r.append(label(bus, "w-id", width_chars=10, xalign=0, valign=Gtk.Align.CENTER))
                for i in range(1, e["entrees"] + 1):
                    nm = e["noms"].get(str(i), "Caméra %d" % i)
                    b = Gtk.Button(label=str(i), tooltip_text=nm); b.add_css_class("w-bus"); b.update_property([Gtk.AccessibleProperty.LABEL], ["%s : %s" % (bus.capitalize(), nm)])
                    if e[cle_] == i: b.add_css_class(cls)
                    b.connect("clicked", lambda _b, i=i, k=cls: dire("%s %d" % (k, i))); r.append(b)
                corps.append(r)
            r = boite(False, 8)
            for n_, k in (("CUT", "cut"), ("AUTO", "auto"), ("NOIR", "noir")):
                b = Gtk.Button(label=n_); b.add_css_class("w-bus"); b.add_css_class("large")
                if (k == "auto" and e["transition"]) or (k == "noir" and e["noir"]): b.add_css_class("pgm")
                b.connect("clicked", lambda _b, k=k: dire(k)); r.append(b)
            corps.append(r)
            mel = e.get("melango")
            if mel == "relie": corps.append(note("circle-check", "Relié à MELANGO : les coupes changent la vraie image, les noms viennent de MELANGO."))
            elif mel == "code": corps.append(note("lock", "MELANGO demande un code : arrêtez ce mélangeur et relancez-le avec le code de la télécommande."))
            elif mel: corps.append(note("triangle-alert", "MELANGO ne répond pas. Ouvrez NDI XIII, puis dans MELANGO : Sorties › Télécommande web › Autoriser la télécommande."))
            fam = {"atem": "Blackmagic: ATEM", "vmix": "Studio Coast: vMix", "obs": "OBS: Studio"}[e["famille"]]
            corps.append(note("info", "Dans Companion : ajoutez une connexion « %s » vers %s.%s" % (fam, ip, " Port 4455, sans mot de passe." if e["famille"] == "obs" else " Tally XIII s'y branche de la même façon.")))
            cl = e.get("clients") or []
            corps.append(label(("Connectés : " + ", ".join(cl)) if cl else "Aucun appareil connecté pour l'instant.", "petit", "attenue", wrap=True))
            for j in (e.get("journal") or [])[:3]: corps.append(label("%s  %s · %s" % (j["t"], j["qui"], j["quoi"]), "w-id", ellipsize=True))
            return corps
        def maj():
            if not c.get_mapped(): return False
            L = M.en_marche(); s_ = json.dumps(L, sort_keys=True); err = (M.lire_etat(essai[0]) or {}).get("erreur") if essai[0] else None
            if s_ != sig[0]:
                avant = set(json.loads(sig[0])) if sig[0] else None; sig[0] = s_; vider(vifs)
                for n, e in L.items(): vifs.append(bloc(n, e))
                if avant is None or {str(n) for n in L} != avant: formulaire(not L)
            if err != getattr(form, "_err", None):
                form._err = err
                if err: formulaire(True)
            return True
        c.connect("map", lambda *_: (maj(), GLib.timeout_add(400, maj)))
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
    SECTIONS = [("COPIE", [("accueil", "layout-dashboard", "Vue d'ensemble")]), ("EN DIRECT", [("direct", "radio-tower", "Historique et système")])]

    def __init__(self, V, mode):
        from . import backup as B
        if not V.backup: V.backup = getattr(V.shell, "dechargement", None) or B.Moteur(V.shell)
        self.B = V.backup
        super().__init__(V, mode)

    def sous_titre(self):
        en = sum(1 for t in self.B.transferts if t["etat"] in ("copie", "verification"))
        return ("%d copie%s en cours" % (en, "s" if en > 1 else "")) if en else ({"auto": "Une carte branchée est copiée tout de suite", "rien": "Copie à la demande : cliquez sur Copier"}.get(self.B.branchement(), "Branchez une carte : la copie vous est proposée"))

    def specs(self):
        self.V._sig_backup = None
        self.V.zone_supports = boite(True, 8); self.V.zone_transferts = boite(True, 8)       # toujours là, même si la carte est masquée
        return [("transfert", "Quand une carte est branchée", self.c_reglage, 2, 1), ("destinations", "Où vont les rushes", self.c_destination, 2, 1),
                ("supports", "Supports branchés", lambda: self.c_zone("Supports branchés", self.V.zone_supports), 4, 1),
                ("transferts", "Copies", lambda: self.c_zone("Copies", self.V.zone_transferts), 4, 1),
                ("apres", "Après la copie", self.c_apres, 2, 1), ("renommer", "Renommer en lot", self.c_renommer, 2, 1),
                ("historique", "Copie des rushes", lambda: self.c_widget("offload"), 2, 1), ("contenu", "Contenu de la copie", self.c_arbre, 2, 1)]

    def c_zone(self, titre, z):
        c = self.carte(titre)
        if z.get_parent(): z.get_parent().remove(z)
        c.append(z); return c

    def c_renommer(self):
        """Renommer en lot les rushes déchargés (dernier transfert terminé, ou la copie principale)."""
        c = self.carte("Renommer en lot")
        fini = [t for t in self.B.transferts if t["etat"] == "fini"]
        d = fini[-1]["dossier"] if fini else self.B.cible()["chemin"]; m = os.path.expanduser("~")
        c.append(label("Nouveaux noms pour tout un dossier de rushes : modèle à balises ({projet}, {n}, {date}…), aperçu des conflits, "
                       "fichiers liés gardés ensemble, annulation possible.", "petit", "attenue", wrap=True))
        b = Gtk.Button(); b.add_css_class("w-kv"); x = boite(False, 8); x.append(label("Dossier", "w-cle", hexpand=True))
        x.append(label(d.replace(m, "~"), "w-val", ellipsize=True, largeur=30)); b.set_child(x); b.set_tooltip_text(d); c.append(b)
        r = boite(False, 8); r.append(bouton("Renommer ce dossier", "pencil-line", "pilule", role=self.sur_encre, rappel=lambda: S.detacher(["xiii-renommer", d])))
        r.append(bouton("Autre dossier…", None, "fantome", rappel=lambda: S.detacher(["xiii-renommer"]))); c.append(r)
        return c

    def remplir_accueil(self):
        super().remplir_accueil(); self.V.maj_backup()

    def c_reglage(self):
        from .dechargement import choix_quand
        B = self.B; c = self.carte("Quand une carte est branchée")
        def rang(t, w): r = boite(False, 8); r.append(label(t, "petit", hexpand=True, wrap=True)); r.append(w); c.append(r)
        rang("Ce que fait OS XIII, dans tous les modes", choix_quand(B, lambda: self.V.recharger()))
        en = Gtk.Entry(text=B.nom, placeholder_text="ex. J03_CAM-A (sinon la date)"); en.connect("changed", lambda w: B.set_nom(w.get_text()))
        en.update_property([Gtk.AccessibleProperty.LABEL], ["Nom du transfert"]); rang("Nom du transfert", en)
        algos = ["xxh64", "md5", "sha256"]; dd = Gtk.DropDown.new_from_strings(["xxHash64 (rapide)", "MD5", "SHA-256"])
        dd.update_property([Gtk.AccessibleProperty.LABEL], ["Somme de contrôle"]); dd.set_selected(algos.index(B.algo) if B.algo in algos else 0); dd.connect("notify::selected", lambda d, *_: B.set_algo(algos[d.get_selected()]))
        rang("Somme de contrôle", dd)
        return c

    def c_destination(self):
        from .dechargement import choix_disque
        B = self.B; c = self.carte("Où vont les rushes"); m = os.path.expanduser("~")
        for n, t in ((1, "Copier vers"), (2, "Deuxième copie")):
            r = boite(False, 8); r.append(label(t, "petit", hexpand=True)); r.append(choix_disque(B, n, lambda: self.V.recharger())); c.append(r)
            x = B.cible(n)
            if x: c.append(label(x["chemin"].replace(m, "~") if x["present"] else "Branchez « %s » : rien n'est copié ailleurs en attendant." % x["nom"], "petit", "attenue", ellipsize=x["present"], wrap=not x["present"]))
        return c

    def c_apres(self):
        c = self.carte("Après la copie"); cf = self.sh.cfg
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
        c = self.carte("Contenu de la copie principale", droite=bouton("Ouvrir", None, "plat", rappel=lambda: S.detacher(["xiii-fichiers", self.B.cible()["chemin"]])))
        if not self.B.destination(): c.append(label("« %s » n'est pas branché." % self.B.cible()["nom"], "petit", "attenue")); return c
        a = arbre(self.B.destination()); a.set_size_request(-1, 220); c.append(a)
        return c


class Creation(Bord):
    NOM = "Création"
    DIRECT = ["systeme", "media", "meteo"]
    SECTIONS = [("ATELIER", [("accueil", "layout-dashboard", "Vue d'ensemble"), ("code", "code-xml", "Atelier de code")]),
                ("EN DIRECT", [("direct", "radio-tower", "Système et lecture")])]
    EXT = (".blend", ".kra", ".xcf", ".psd", ".svg", ".kdenlive", ".mlt", ".drp", ".ntp", ".sifz", ".ardour", ".aup3", ".fcstd", ".tscn", ".godot", ".png", ".jpg", ".tif", ".exr", ".wav", ".mp4", ".mov")

    def sous_titre(self):
        n = sum(1 for _t, _c, L in self.disciplines() if L)
        return "%d disciplines prêtes · les logiciels du Pack s'installent au premier clic" % n

    def pages(self, V, mode):
        super().pages(V, mode)
        from .atelier import Atelier
        self.atelier = Atelier(self.sh); self.pile.add_named(self.atelier.widget, "code")

    def c_code(self):
        """Atelier de code : cartes branchées, dernier programme, assistant prêt."""
        from . import atelier as AT, ia_code as IC
        c = self.carte("Atelier de code", droite=bouton("Ouvrir", None, "plat", rappel=lambda: self.aller("code")))
        P = AT.ports(); r = AT.reglages(); pr = IC.prets()
        for ic, cle, val in (("usb", "Carte branchée", P[0][1] if P else "aucune"), ("file-code", "Dernier programme", os.path.basename(r.get("fichier") or "") or "aucun"),
                             ("sparkles", "Assistant", ", ".join(IC.NOMS[k] for k in pr) if pr else "à régler")):
            b = Gtk.Button(); b.add_css_class("w-kv"); x = boite(False, 10); x.append(ico(ic, 16, "d")); x.append(label(cle, "w-cle", hexpand=True))
            x.append(label(val, "w-val", ellipsize=True, largeur=26)); b.set_child(x)
            b.connect("clicked", (lambda *_: S.detacher(["xiii-gustave", "reglages", "logiciels"])) if cle == "Assistant" and not pr else (lambda *_: self.aller("code"))); c.append(b)
        c.append(label("Kode Dot, Arduino, ESP32, Raspberry Pi Pico et Raspberry Pi : écrivez à la main ou demandez à l'assistant, puis envoyez à la carte.", "petit", "attenue", wrap=True))
        return c

    def disciplines(self):
        from .modes import CREATION
        from . import apps
        return [(t, c, [o for o in L if o[0] != "app" or apps.par_id(o[1])]) for t, c, L in CREATION]

    def specs(self):
        D = [("d-" + t, t, lambda t=t, coul=coul, L=L: self.c_discipline(t, coul, L), 1, 1) for t, coul, L in self.disciplines() if L]
        return [("reprendre", "Reprendre", self.c_recents_fichiers, 2, 1), ("code", "Atelier de code", self.c_code, 2, 1), ("rendus", "Rendus en cours", self.c_rendus, 2, 1),
                ("session", "Session de création", lambda: self.c_session([], "Session de création", "Travail libre"), 1, 1),
                ("lecture", "Lecture en cours", lambda: self.c_widget("media"), 1, 1)] + D + [("fenetres", "Applis ouvertes", self.zone, 4, 1)]

    def c_rendus(self):
        """Rendus et conversions en cours, quel que soit le logiciel, puis les tâches qui donnent leur avancement."""
        from . import rendus as R, apps
        c = self.carte("Rendus en cours"); z = boite(True, 10); c.append(z)
        def lire():
            if S.DEMO: return [("Kdenlive", "/home/xiii/XIII/Clip/06_Exports/clip_v3.mp4", "1,2 Go écrits · depuis 14 min")], [("Film XIII", .42)]
            av = [((a.get_display_name() if (a := apps.par_id(k)) else k.replace(".desktop", "")), round(f, 2)) for k, f in dict(getattr(self.sh, "progres", {})).items()]
            return [(r["appli"], r["fichier"], "%s écrits · depuis %s" % (S.humain(r["octets"]), R.duree(r["depuis"]))) for r in R.lister()], av
        def dessiner(d):
            L, av = d
            if not L and not av: z.append(label("Rien en cours. Un export lancé dans Kdenlive, Blender, HandBrake ou Shotcut s'affiche ici.", "petit", "attenue", wrap=True))
            for appli, f, t in L[:5]:
                b = Gtk.Button(tooltip_text="Ouvrir le dossier : " + f); b.add_css_class("w-kv"); x = boite(True, 2); h = boite(False, 8); h.append(label(os.path.basename(f), "gras", hexpand=True, ellipsize=True))
                h.append(label(appli, "w-id")); x.append(h); x.append(label(t, "petit", "attenue")); b.set_child(x); b.connect("clicked", lambda _b, f=f: S.detacher(["xiii-fichiers", os.path.dirname(f)])); z.append(b)
            for n, f in av[:4]:
                h = boite(False, 8); h.append(label(n, "gras", hexpand=True, ellipsize=True)); h.append(label("%d %%" % (100 * f), "w-id")); z.append(h)
                pb = Gtk.ProgressBar(fraction=f); pb.add_css_class("w-progres"); z.append(pb)
        self.suivre(z, lire, dessiner, 3)
        return c

    def c_discipline(self, titre, coul, L):
        from .modes import icone_outil
        c = self.carte(titre)
        for t, i, nom, ic in L:
            b = Gtk.Button(); b.add_css_class("w-kv"); x = boite(False, 10); x.append(icone_outil(t, i, ic, 20)); x.append(label(nom, hexpand=True, ellipsize=True))
            b.set_child(x); b.connect("clicked", lambda _b, t=t, i=i, nom=nom, ic=ic: self.V.ouvrir(t, i, nom, ic)); c.append(b)
        return c

    def c_recents_fichiers(self):
        """Derniers fichiers de création ouverts (Blender, Krita, Kdenlive, GIMP…), pour reprendre où on en était."""
        from . import apps
        c = self.carte("Reprendre")
        try: R = [x for x in Gtk.RecentManager.get_default().get_items() if x.get_uri().lower().endswith(self.EXT) and x.exists()]
        except Exception: R = []
        R.sort(key=lambda x: x.get_modified().to_unix(), reverse=True)
        if not R: c.append(label("Vos derniers projets (Blender, Krita, Kdenlive, GIMP…) apparaîtront ici.", "petit", "attenue", wrap=True))
        for x in R[:6]:
            p = Gio.File.new_for_uri(x.get_uri()).get_path() or ""
            b = Gtk.Button(); b.add_css_class("w-kv"); r = boite(False, 10); r.append(gicon_image(x.get_gicon(), 20))
            r.append(label(os.path.basename(p), hexpand=True, ellipsize=True)); r.append(label(self.quand(datetime.datetime.fromtimestamp(x.get_modified().to_unix()).date().isoformat()), "w-id"))
            b.set_child(r); b.set_tooltip_text(p); b.connect("clicked", lambda _b, p=p: apps.ouvrir_fichier(p)); c.append(b)
        return c


class Gaming(Bord):
    NOM = "Gaming"
    DIRECT = ["systeme", "media"]
    SECTIONS = [("JEU", [("accueil", "layout-dashboard", "Vue d'ensemble")]), ("EN DIRECT", [("direct", "radio-tower", "Performances")])]

    def __init__(self, V, mode):
        super().__init__(V, mode)
        if not getattr(V, "manettes", None):            # la manette rouvre la console : A (sur cet écran) ou le bouton Accueil
            try:
                from .manette import Manettes
                V.manettes = Manettes(V.pad)
            except Exception: V.manettes = None

    def sous_titre(self):
        n = sum(len(L) for _c, L in self.consoles())
        return "%d jeu%s dans le dossier Jeux · la manette ouvre la console" % (n, "x" if n > 1 else "")

    def consoles(self):
        base = os.path.expanduser("~/Jeux")
        try: return [(d, sorted(f for f in os.listdir(os.path.join(base, d)) if not f.startswith("."))) for d in sorted(os.listdir(base)) if os.path.isdir(os.path.join(base, d))]
        except OSError: return []

    def specs(self):
        return [("console", "Jeux à la manette", self.c_console, 2, 1), ("bibliotheque", "Bibliothèque", self.c_bibliotheque, 2, 1), ("dernieres", "Dernières parties", self.c_dernieres, 4, 1),
                ("lanceurs", "Lanceurs", self.c_lanceurs, 2, 1), ("systeme", "Système", lambda: self.c_widget("systeme"), 2, 1), ("fenetres", "Applis ouvertes", self.zone, 4, 1)]

    def c_console(self):
        c = boite(True, 12, "w-carte")
        b = Gtk.Button(); b.add_css_class("w-outil"); x = boite(False, 16)
        x.append(ico("gamepad-2", 48, "t")); t = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
        t.append(label("Jeux à la manette", "w-grand")); t.append(label("Toutes vos consoles à la manette · Entrée pour ouvrir", "petit", "attenue")); x.append(t)
        b.set_child(x); b.connect("clicked", lambda *_: S.detacher("xiii-console")); c.append(b)
        c.append(label("Vos jeux vont dans le dossier Jeux de votre dossier personnel, une console par sous-dossier.", "petit", "attenue", wrap=True))
        GLib.idle_add(lambda: (b.grab_focus(), False)[1])
        return c

    def c_dernieres(self):
        """Jaquettes des derniers jeux lancés ; un clic relance la partie."""
        from . import jeux
        from .modes import depuis
        c = self.carte("Dernières parties"); z = boite(False, 0); c.append(z)
        def dessiner(L):
            if not L: z.append(label("Vos derniers jeux apparaîtront ici avec leur jaquette, qu'ils viennent de Steam ou de la console.", "petit", "attenue", wrap=True)); return
            fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8, min_children_per_line=2, column_spacing=12, row_spacing=12, hexpand=True, halign=Gtk.Align.START)
            for g in L:
                b = Gtk.Button(tooltip_text="Reprendre « %s »" % g["nom"]); b.add_css_class("w-tuile"); x = boite(True, 6); x.set_size_request(118, -1)
                im = None
                if g["image"]:
                    from gi.repository import GdkPixbuf, Gdk
                    try: im = Gtk.Picture.new_for_paintable(Gdk.Texture.new_for_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(g["image"], 236, 320, True))); im.set_content_fit(Gtk.ContentFit.CONTAIN); im.set_can_shrink(True); im.set_size_request(118, 160)
                    except GLib.Error: im = None
                if im is None: im = boite(False, 0, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER); im.append(ico("gamepad-2", 40, "d")); im.set_size_request(-1, 160); im.get_first_child().set_hexpand(True)
                x.append(im); x.append(label(g["nom"], "petit", "gras", xalign=.5, ellipsize=True))
                x.append(label("il y a " + depuis(g["t"]), "petit", "attenue", xalign=.5))
                x.append(label(self.temps(g["secondes"]) + " de jeu" if g["secondes"] >= 60 else "", "petit", "attenue", xalign=.5)); b.set_child(x)
                b.connect("clicked", lambda _b, g=g: S.detacher(["xiii-console", "--jouer", g["sid"], g["chemin"]])); fl.append(b)
            z.append(fl)
        def lire():
            if S.DEMO: return [{"sid": "snes", "chemin": "x%d" % i, "nom": n, "t": time.time() - i * 90000 - 3600, "secondes": i * 2400, "image": None} for i, n in enumerate(("Course de nuit", "Le donjon perdu", "Rétro Rally"))]
            return [{k: g.get(k, 0) for k in ("sid", "chemin", "nom", "t", "secondes")} | {"image": jeux.jaquette(g["sid"], g["chemin"])} for g in jeux.dernieres(8)]
        self.suivre(z, lire, dessiner, 15)
        return c

    @staticmethod
    def temps(s):
        return "%d min" % (s // 60) if s < 3600 else "%d h %02d" % (s // 3600, s // 60 % 60)

    def c_bibliotheque(self):
        c = self.carte("Bibliothèque", droite=bouton("Dossier Jeux", None, "plat", rappel=lambda: S.detacher(["xiii-fichiers", os.path.expanduser("~/Jeux")])))
        C = [(d, L) for d, L in self.consoles() if L]
        if not C: c.append(label("Aucun jeu pour l'instant. Créez un sous-dossier par console dans Jeux (ex. Jeux/SNES).", "petit", "attenue", wrap=True))
        for d, L in C[:6]:
            h = boite(False, 8); h.append(label(d, "gras", hexpand=True, ellipsize=True)); h.append(label("%d jeu%s" % (len(L), "x" if len(L) > 1 else ""), "w-id")); c.append(h)
        return c

    def c_lanceurs(self):
        from . import apps
        from .modes import lancer_outil
        c = self.carte("Lanceurs")
        for i, n, ic in (("steam.desktop", "Steam (Big Picture)", "gamepad"), ("com.heroicgameslauncher.hgl.desktop", "Heroic (Epic, GOG)", "swords"),
                         ("net.lutris.Lutris.desktop", "Lutris", "joystick"), ("xiii-console.desktop", "Jeux à la manette", "gamepad-2")):
            if apps.par_id(i):
                b = Gtk.Button(); b.add_css_class("w-kv"); x = boite(False, 10); x.append(ico(ic, 16, "d")); x.append(label(n, hexpand=True)); x.append(ico("arrow-up-right", 14, "d"))
                b.set_child(x); b.connect("clicked", lambda _b, i=i: lancer_outil("app", i)); c.append(b)
        b = Gtk.Button(); b.add_css_class("w-kv"); x = boite(False, 10); x.append(ico("download", 16, "d")); x.append(label("Lichii (émulateur Switch)", hexpand=True)); b.set_child(x)
        b.connect("clicked", lambda *_: self.V.lichii()); c.append(b)
        return c
