# OS XIII — mode Production, tableau de bord (déc. 2026) : une seule colonne de navigation à gauche,
# un tableau de bord en cartes à droite (à faire, récents, projet, aujourd'hui…). Les pages du Studio restent
# accessibles depuis la colonne ; rien des anciennes fonctions n'est retiré.
# Application développée par Matthieu Lamotte.
import os, time, shutil, datetime
from gi.repository import Gtk, GLib, Gio
from . import config, systeme as S
from .ui import *
from .modes import icone_outil

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS_C = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

# rubriques de la colonne : (section, [(clé de page, icône, nom)])
SECTIONS = [("ESPACE", [("accueil", "layout-dashboard", "Vue d'ensemble"), ("taches", "list-checks", "Tâches"), ("organiser", "square-kanban", "Organiser"),
                        ("planning", "calendar-days", "Planning"), ("memos", "sticky-note", "Mémos"), ("objectifs", "trophy", "Objectifs")]),
            ("GESTION", [("contacts", "contact", "Contacts"), ("materiel", "package", "Matériel"), ("budget", "wallet", "Budget"), ("factures", "receipt", "Factures")]),
            ("EN DIRECT", [("direct", "radio-tower", "Tableau en direct")])]
NOMS = {k: n for _s, L in SECTIONS for k, _i, n in L}
NOMS["tableau"] = "Tous les outils"


def initiales(t):
    m = [x for x in (t or "").replace("-", " ").replace("_", " ").split() if x]
    return ("".join(x[0] for x in m[:2]) or "XIII").upper()


def euros(x):
    return ("{:,.0f} €".format(x)).replace(",", " ")


class Production:
    """Construit la vue Production dans VueMode (V) : colonne + pages."""

    def __init__(self, V, mode):
        self.V = V; self.sh = V.shell; self.mode = mode; self.items = {}; self.comptes = {}
        tout = boite(False, 0, vexpand=True); V.corps.append(tout)
        from .widgets import Tableau
        from .studio import Studio
        V.tb = Tableau(self.sh)
        self.studio = V.studio = Studio(ouvrir_page=self.aller)
        self.d = self.studio.d
        tout.append(self.colonne())
        self.pile = V.pile = Gtk.Stack(hexpand=True, vexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=150)
        tout.append(self.pile)
        self.accueil = Gtk.ScrolledWindow(vexpand=True, hexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); self.pile.add_named(self.accueil, "accueil")
        for k in ("organiser", "memos", "taches", "objectifs", "contacts", "materiel", "budget", "factures"): self.pile.add_named(self.studio.page(k), k)
        self.pile.add_named(V.p_tableau(mode), "tableau")
        self.pile.add_named(V.p_widgets(["jour", "plan", "compte", "meteo", "calendrier"]), "planning")
        self.pile.add_named(V.p_widgets(["projet", "offload", "systeme", "conducteur"]), "direct")
        k = self.sh.cfg.get("production_page")
        self.aller(k if k in self.items else "accueil")

    # ------------------------------------------------------------------ colonne de navigation
    def colonne(self):
        nav = boite(True, 0, "prod-nav"); nav.set_size_request(256, -1)
        pj = self.sh.cfg.get("projet_actif") or ""
        # en-tête : projet en cours (clic = changer de projet)
        tete = Gtk.Button(); tete.add_css_class("prod-espace"); tete.set_tooltip_text("Changer de projet")
        h = boite(False, 10); h.append(self.pastille(initiales(pj)[:2], "prod-logo"))
        t = boite(True, 0, hexpand=True, valign=Gtk.Align.CENTER); t.append(label(pj or "Aucun projet", "gras", ellipsize=True)); t.append(label("Production", "petit", "attenue")); h.append(t)
        h.append(ico("chevrons-up-down", 14, "d")); tete.set_child(h); tete.connect("clicked", lambda *_: self.sh.menu_projets()); nav.append(tete)
        # recherche : filtre la liste des outils ; Entrée ouvre le premier
        self.recherche = Gtk.SearchEntry(placeholder_text="Rechercher un outil", margin_top=12, margin_bottom=4); self.recherche.add_css_class("recherche")
        self.recherche.connect("search-changed", lambda e: self.filtrer(e.get_text()))
        self.recherche.connect("activate", lambda e: self.ouvrir_premier())
        nav.append(self.recherche)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); m = boite(True, 1); sc.set_child(m); nav.append(sc)
        for sec, L in SECTIONS:
            m.append(label(sec, "prod-titre-section"))
            for k, ic, n in L: m.append(self.item(k, ic, n))
            if sec == "EN DIRECT":
                for x in self.etats(): m.append(x)
        m.append(label("OUTILS", "prod-titre-section"))
        m.append(self.item("tableau", "layout-grid", "Tous les outils"))
        self.outils = []
        for t_, i, nom, ic in self.V.outils_prod():
            b = Gtk.Button(); b.add_css_class("prod-item"); x = boite(False, 10); x.append(icone_outil(t_, i, ic, 18)); x.append(label(nom, hexpand=True, ellipsize=True)); b.set_child(x)
            b.connect("clicked", lambda _b, t_=t_, i=i, nom=nom, ic=ic: self.V.ouvrir(t_, i, nom, ic)); m.append(b); self.outils.append((nom.lower(), b, (t_, i, nom, ic)))
        # pied : utilisateur et réglages
        pied = boite(False, 10, "prod-pied", margin_top=8)
        nom = GLib.get_real_name() or GLib.get_user_name()
        pied.append(self.pastille(initiales(nom)[:2], "prod-avatar"))
        u = boite(True, 0, hexpand=True, valign=Gtk.Align.CENTER); u.append(label(nom, "gras", "petit", ellipsize=True)); u.append(label("Ce poste", "petit", "attenue")); pied.append(u)
        pied.append(bouton(None, "settings", "plat", taille=16, role="d", tip="Réglages du bureau", rappel=lambda: self.sh.parametres("bureau")))
        nav.append(pied)
        self.maj_comptes()
        return nav

    def pastille(self, txt, cls):
        """Carré (ou rond) de 34 px avec des initiales, qui ne s'étire pas."""
        l = label(txt, cls, xalign=.5, valign=Gtk.Align.CENTER, halign=Gtk.Align.START); l.set_size_request(34, 34)
        return l

    def item(self, k, ic, n):
        b = Gtk.Button(); b.add_css_class("prod-item")
        x = boite(False, 10); x.append(ico(ic, 16, "d")); x.append(label(n, hexpand=True, ellipsize=True))
        c = label("", "prod-compte"); x.append(c); self.comptes[k] = c
        b.set_child(x); b.connect("clicked", lambda *_: self.aller(k)); self.items[k] = b
        return b

    def etats(self):
        """Pastilles d'état : réseau et place libre sur le disque des projets."""
        L = []
        en_ligne = S.DEMO or bool(Gio.NetworkMonitor.get_default().get_network_available())
        try:
            u = shutil.disk_usage(os.path.expanduser("~")); libre = u.free / u.total
            disque = ("%s libres" % S.humain(u.free), "ok" if libre > .15 else "ko")
        except Exception: disque = ("inconnu", "attente")
        for n, (val, et) in (("Réseau", ("en ligne" if en_ligne else "hors ligne", "ok" if en_ligne else "ko")), ("Stockage", disque)):
            r = boite(False, 10, margin_start=10, margin_end=10, margin_top=4, margin_bottom=4)
            p = boite(False, 0, "w-point", "petit-point", et, valign=Gtk.Align.CENTER); r.append(p)
            r.append(label(n, "petit", hexpand=True)); r.append(label(val, "petit", "attenue")); L.append(r)
        return L

    def filtrer(self, txt):
        t = (txt or "").strip().lower()
        for nom, b, _o in self.outils: b.set_visible(not t or t in nom)

    def ouvrir_premier(self):
        for _n, b, o in self.outils:
            if b.get_visible(): self.V.ouvrir(*o); return

    def maj_comptes(self):
        T = self.d.taches(); ouv = [t for t in T if t.get("statut") != "fait"]
        n = {"taches": len(ouv), "memos": len(self.d.memos()), "contacts": len(self.d.lire("contacts", [])),
             "materiel": sum(1 for x in self.d.lire("materiel", []) if x.get("statut") == "Sorti"), "factures": len(self.factures_dues())}
        try: n["organiser"] = sum(len(c["cartes"]) for t in self.d.tableaux()["tableaux"] for c in t["colonnes"][:-1])
        except Exception: pass
        O = self.d.objectifs(); n["objectifs"] = sum(1 for L in O.values() for x in L if not x.get("ok"))
        for k, lb in self.comptes.items():
            v = n.get(k) or 0; lb.set_text(str(v) if v else "")
            (lb.add_css_class if k == "taches" and v else lb.remove_css_class)("compteur")

    def factures_dues(self):
        try:
            from . import facturo
            return [f for f in facturo.charger()["factures"] if facturo.statut(f) in ("Émise", "En retard", "Payée en partie")]
        except Exception: return []

    def aller(self, k):
        if k not in self.items and k != "tableau": k = "accueil"
        if k == "accueil": self.remplir_accueil()
        self.pile.set_visible_child_name(k)
        for kk, b in self.items.items(): (b.add_css_class if kk == k else b.remove_css_class)("actif")
        self.maj_comptes()
        if self.sh.cfg.get("production_page") != k: config.modifier(_histo=False, production_page=k)

    # ------------------------------------------------------------------ tableau de bord
    def remplir_accueil(self):
        pj = self.sh.cfg.get("projet_actif") or ""
        v = boite(True, 20, margin_start=36, margin_end=36, margin_top=28, margin_bottom=36)
        v.append(label("PRODUCTION  /  VUE D'ENSEMBLE", "fil"))
        h = boite(False, 12); c = boite(True, 4, hexpand=True); c.append(label(pj or "Production", "grand-titre", ellipsize=True))
        T = self.d.taches(); ouv = [t for t in T if t.get("statut") != "fait"]; dues = self.factures_dues(); j = self.prochain_tournage()
        sous = ["%d tâche%s à faire" % (len(ouv), "s" if len(ouv) > 1 else "")]
        if dues: sous.append("%d facture%s en attente" % (len(dues), "s" if len(dues) > 1 else ""))
        if j is not None: sous.append("tournage aujourd'hui" if j == 0 else "tournage dans %d jour%s" % (j, "s" if j > 1 else ""))
        c.append(label(" · ".join(sous), "attenue")); h.append(c)
        h.append(bouton("Suite XIII", "layout-grid", "fantome", rappel=lambda: self.V.ouvrir("suite", "index", "Suite XIII", None)))
        h.append(bouton("Nouvelle tâche", "plus", "pilule", role="#ffffff" if self.clair_encre() else "#111113", rappel=lambda: self.aller("taches")))
        v.append(h)
        g = boite(False, 20); gauche = boite(True, 20, hexpand=True); droite = boite(True, 20); droite.set_size_request(360, -1)
        g.append(gauche); g.append(droite); v.append(g)
        gauche.append(self.c_a_faire(T, ouv))
        gauche.append(self.c_recents())
        z = self.V.zone_fenetres(); z.add_css_class("w-carte"); gauche.append(z)
        gauche.append(self.c_tableaux())
        droite.append(self.c_projet(pj, dues))
        droite.append(self.c_aujourdhui())
        o = self.c_objectifs()
        if o: droite.append(o)
        p = self.c_plan()
        if p: droite.append(p)
        self.accueil.set_child(v)

    def clair_encre(self):
        """Boutons « encre » : texte blanc sur fond noir en clair, noir sur blanc en sombre (thème Studio)."""
        from . import theme
        p = theme.palette(self.sh.cfg)
        return not p.get("studio") or p["clair"]

    def carte(self, titre, compte=None, droite=None):
        c = boite(True, 12, "w-carte")
        h = boite(False, 8); h.append(label(titre, "w-titre"))
        if compte is not None: h.append(label(str(compte), "w-id", valign=Gtk.Align.CENTER))
        h.append(Gtk.Box(hexpand=True))
        if droite: h.append(droite)
        c.append(h)
        return c

    def c_a_faire(self, T, ouv):
        c = self.carte("À faire", len(ouv), bouton("Tout voir", None, "plat", rappel=lambda: self.aller("taches")))
        rang = {"haute": 0, "moyenne": 1, "basse": 2}
        ouv = sorted(ouv, key=lambda t: (t.get("echeance") or "9999", rang.get(t.get("priorite", "moyenne"), 1)))
        if not ouv:
            e = boite(True, 8, "w-note"); e.append(label("Rien à faire pour le moment.", "attenue")); c.append(e)
        from .studio import PRIOS
        P = {k: n for k, n, _c in PRIOS}
        for n, t in enumerate(ouv[:5]):
            r = boite(False, 14, "w-ligne")
            g = boite(True, 3, hexpand=True)
            meta = boite(False, 8); meta.append(label("T-%02d" % (T.index(t) + 1), "w-id"))
            if t.get("echeance"): meta.append(label(self.quand(t["echeance"]), "w-id"))
            if t.get("statut") == "en_cours": meta.append(label("en cours", "w-id", "accent-texte"))
            g.append(meta); g.append(label(t.get("titre") or "Sans titre", "gras", ellipsize=True))
            g.append(label("Priorité %s" % P.get(t.get("priorite", "moyenne"), "moyenne").lower(), "petit", "attenue"))
            r.append(g)
            if t.get("statut") != "en_cours":
                r.append(bouton("Commencer", None, "fantome", rappel=lambda t=t: self.statut(t, "en_cours")))
            b = bouton("Terminer", "check", "pilule", taille=14, role="#ffffff" if self.clair_encre() else "#111113", rappel=lambda t=t: self.statut(t, "fait")); b.set_valign(Gtk.Align.CENTER)
            r.append(b); c.append(r)
        faites = [t for t in T if t.get("statut") == "fait"]
        if faites:
            c.append(label("TERMINÉES  ·  %d" % len(faites), "fil", margin_top=6))
            for t in faites[-4:][::-1]:
                r = boite(False, 12, "w-ligne", "fait"); r.append(boite(False, 0, "w-point", "ok", valign=Gtk.Align.CENTER))
                r.append(label(t.get("titre") or "Sans titre", hexpand=True, ellipsize=True))
                r.append(bouton("Rouvrir", None, "plat", rappel=lambda t=t: self.statut(t, "a_faire"))); c.append(r)
        return c

    def statut(self, t, s):
        t["statut"] = s; self.d.ecrire("taches"); self.studio.rafraichir("taches")
        GLib.idle_add(lambda: (self.aller("accueil"), False)[1])

    def quand(self, iso):
        try: d = datetime.date.fromisoformat(iso[:10])
        except Exception: return iso
        n = (d - datetime.date.today()).days
        return {0: "aujourd'hui", 1: "demain", -1: "hier"}.get(n, ("en retard de %d j" % -n) if n < 0 else "%d %s" % (d.day, MOIS_C[d.month - 1]))

    def c_recents(self):
        from .modes import OUTILS, depuis
        rec = self.sh.cfg.get("production_recents", [])
        c = self.carte("Récents" if rec else "Pour commencer", droite=bouton("Tous les outils", None, "plat", rappel=lambda: self.aller("tableau")))
        L = [tuple(x[:4]) + (x[4],) for x in rec][:6] or [o + (None,) for o in OUTILS["production"][1:7]]
        fl = Gtk.FlowBox(max_children_per_line=6, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for t, i, nom, ic, ts in L:
            b = Gtk.Button(); b.add_css_class("w-tuile"); x = boite(True, 6)
            x.append(icone_outil(t, i, ic, 32)); x.append(label(nom, "gras", "petit", xalign=.5, ellipsize=True))
            x.append(label(depuis(ts) if ts else "à ouvrir", "w-id", xalign=.5)); b.set_child(x)
            b.connect("clicked", lambda _b, t=t, i=i, nom=nom, ic=ic: self.V.ouvrir(t, i, nom, ic)); fl.append(b)
        c.append(fl)
        return c

    def c_tableaux(self):
        L = self.d.tableaux()["tableaux"]
        c = self.carte("Tableaux", len(L), bouton("Organiser", None, "plat", rappel=lambda: self.aller("organiser")))
        for t in L[:4]:
            n = sum(len(k["cartes"]) for k in t["colonnes"]); f = len(t["colonnes"][-1]["cartes"]) if t["colonnes"] else 0
            b = Gtk.Button(); b.add_css_class("w-ligne"); x = boite(True, 8)
            h = boite(False, 8); h.append(label(t["nom"], "gras", hexpand=True, ellipsize=True)); h.append(label("%d / %d" % (f, n), "w-id")); x.append(h)
            pb = Gtk.ProgressBar(fraction=(f / n) if n else 0); pb.add_css_class("w-progres"); x.append(pb); b.set_child(x)
            b.connect("clicked", lambda _b, t=t: (self.d.tableaux().__setitem__("actif", t["id"]), self.d.ecrire("organiser"), self.studio.rafraichir("organiser"), self.aller("organiser"))); c.append(b)
        return c

    def prochain_tournage(self):
        """Jours avant la prochaine journée de tournage (fiche du projet ou plan de travail PLANO), ou None."""
        from . import projets
        dates = []
        pj = self.sh.cfg.get("projet_actif")
        if pj:
            f = projets.fiche_de(pj)
            for k in ("debut", "fin"):
                try: dates.append(datetime.date.fromisoformat((f.get(k) or "")[:10]))
                except Exception: pass
        try:
            o = self.studio.plan_de_travail() or {}
            for j_ in o.get("days") or []:
                try: dates.append(datetime.date.fromisoformat((j_.get("date") or "")[:10]))
                except Exception: pass
        except Exception: pass
        a = datetime.date.today(); futur = sorted(x for x in dates if x >= a)
        return (futur[0] - a).days if futur else None

    def c_projet(self, pj, dues):
        from . import projets
        from .modes import depuis
        c = boite(True, 14, "w-carte")
        j = self.prochain_tournage()
        etat = "Aucun projet" if not pj else ("Tournage aujourd'hui" if j == 0 else "Préparation · J-%d" % j if j else "En cours")
        h = boite(False, 8); h.append(label(etat, "puce-accent" if pj else "w-id")); h.append(Gtk.Box(hexpand=True))
        h.append(bouton("Changer", None, "plat", rappel=lambda: self.sh.menu_projets())); c.append(h)
        c.append(label(pj or "Choisissez un projet", "w-grand", wrap=True))
        r = projets.resume(pj) if pj else ""
        n = boite(False, 10, "w-note"); n.append(ico("info", 16, "d"))
        n.append(label(r or ("Les dossiers et la fiche du projet suivent dans tous les outils." if not pj else "Pas encore de fiche : remplissez-la dans la Suite XIII."), "petit", wrap=True, hexpand=True)); c.append(n)
        Bd = self.d.lire("budget", []); Mt = self.d.lire("materiel", []); Ct = self.d.lire("contacts", [])
        dep = sum(float(x.get("montant") or 0) for x in Bd if x.get("type", "Dépense") == "Dépense"); rec = sum(float(x.get("montant") or 0) for x in Bd if x.get("type") == "Recette")
        try:
            from . import facturo
            du = sum(facturo.totaux(f)["du"] for f in dues)
        except Exception: du = 0
        c.append(label("EN CHIFFRES", "fil", margin_top=4))
        for cle, val, page in (("Dépenses", euros(dep), "budget"), ("Solde", euros(rec - dep), "budget"), ("Factures à encaisser", euros(du) if dues else "aucune", "factures"),
                               ("Matériel sorti", "%d / %d" % (sum(1 for x in Mt if x.get("statut") == "Sorti"), len(Mt)), "materiel"), ("Contacts", str(len(Ct)), "contacts")):
            b = Gtk.Button(); b.add_css_class("w-kv"); x = boite(False, 8); x.append(label(cle, "w-cle", hexpand=True)); x.append(label(val, "w-val")); b.set_child(x)
            b.connect("clicked", lambda _b, page=page: self.aller(page)); c.append(b)
        rec_ = self.sh.cfg.get("production_recents", [])[:5]
        if rec_:
            c.append(label("ACTIVITÉ", "fil", margin_top=4))
            for k, x in enumerate(rec_):
                r = boite(False, 12); col = boite(True, 0)
                col.append(boite(False, 0, "w-point", "petit-point", "ok" if k == 0 else "attente", valign=Gtk.Align.START, halign=Gtk.Align.CENTER))
                r.append(col); t = boite(True, 0, hexpand=True); t.append(label("%s ouvert" % x[2], "petit")); t.append(label("il y a %s" % depuis(x[4]), "w-id")); r.append(t); c.append(r)
        if pj:
            c.append(bouton("Ouvrir le dossier du projet", "folder-open", "fantome", rappel=lambda: S.detacher(["xdg-open", os.path.expanduser("~/XIII/" + pj)])))
        return c

    def c_aujourdhui(self):
        n = datetime.datetime.now()
        c = self.carte("Aujourd'hui")
        hh = label(n.strftime("%H:%M"), "w-chiffre"); c.append(hh)
        c.append(label("%s %d %s" % (JOURS[n.weekday()].capitalize(), n.day, MOIS[n.month - 1]), "attenue"))
        GLib.timeout_add_seconds(20, lambda: (hh.set_text(datetime.datetime.now().strftime("%H:%M")), hh.get_root() is not None)[1])
        j = datetime.date.today().isoformat(); H = self.d.habitudes()
        if H:
            c.append(label("HABITUDES", "fil", margin_top=4))
            for h in H:
                cb = Gtk.CheckButton(label=h["nom"], active=bool(h["jours"].get(j)))
                def coche(w, h=h):
                    h["jours"][j] = w.get_active(); self.d.ecrire("habitudes"); GLib.idle_add(lambda: (self.aller("accueil"), False)[1])
                cb.connect("toggled", coche); c.append(cb)
            f = sum(1 for h in H if h["jours"].get(j)); pb = Gtk.ProgressBar(fraction=f / len(H)); pb.add_css_class("w-progres"); c.append(pb)
        return c

    def c_objectifs(self):
        O = self.d.objectifs(); ep = [m for m in self.d.memos() if m.get("epingle")]
        if not any(O.values()) and not ep: return None
        c = self.carte("Objectifs" if any(O.values()) else "Mémos épinglés", droite=bouton("Ouvrir", None, "plat", rappel=lambda: self.aller("objectifs" if any(O.values()) else "memos")))
        for k, n in (("semaine", "Cette semaine"), ("mois", "Ce mois-ci"), ("annee", "Cette année")):
            L = O.get(k, [])
            if not L: continue
            f = sum(1 for x in L if x.get("ok")); h = boite(False, 8); h.append(label(n, "petit", hexpand=True)); h.append(label("%d / %d" % (f, len(L)), "w-id")); c.append(h)
            pb = Gtk.ProgressBar(fraction=f / len(L)); pb.add_css_class("w-progres"); c.append(pb)
        if ep:
            if any(O.values()): c.append(label("MÉMOS ÉPINGLÉS", "fil", margin_top=4))
            for m in ep[:3]:
                b = Gtk.Button(); b.add_css_class("w-ligne"); x = boite(True, 2); x.append(label(m.get("titre") or "Mémo", "gras", "petit", ellipsize=True))
                x.append(label((m.get("texte") or "").strip().split("\n")[0][:90], "petit", "attenue", ellipsize=True)); b.set_child(x)
                b.connect("clicked", lambda *_: self.aller("memos")); c.append(b)
        return c

    def c_plan(self):
        o = self.studio.plan_de_travail()
        if not o: return None
        c = self.carte("Plan de travail", droite=bouton("Créer les cartes", None, "plat", rappel=self.studio.cartes_du_plan))
        J = sorted([j for j in o.get("days") or [] if (j.get("date") or "") >= datetime.date.today().isoformat()], key=lambda j: j.get("date") or "")[:3]
        if not J: c.append(label("Toutes les journées du plan de travail sont passées.", "petit", "attenue"))
        for j in J:
            r = boite(False, 12, "w-ligne"); r.append(label("J%s" % j.get("n", "?"), "puce-accent", valign=Gtk.Align.START))
            t = boite(True, 2, hexpand=True); t.append(label(self.quand(j.get("date") or ""), "gras", "petit"))
            t.append(label(", ".join("séq. %s %s" % (x.get("seq", ""), x.get("decor", "")) for x in (j.get("scenes") or [])[:4]) or "—", "petit", "attenue", wrap=True)); r.append(t); c.append(r)
        return c
