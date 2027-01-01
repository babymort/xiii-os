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
            ("GESTION", [("contacts", "contact", "Contacts"), ("materiel", "package", "Matériel"), ("budget", "wallet", "Budget"), ("factures", "receipt", "Factures"), ("activite", "chart-column", "Mon activité")]),
            ("EN DIRECT", [("direct", "radio-tower", "Tableau en direct")])]
NOMS = {k: n for _s, L in SECTIONS for k, _i, n in L}
NOMS["tableau"] = "Tous les outils"


SESSION = {"duree": 25 * 60, "reste": 25 * 60, "debut": None}      # survit aux reconstructions du tableau de bord


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


class Anneau(Gtk.DrawingArea):
    """Anneau de progression avec un chiffre au centre et une légende dessous."""

    def __init__(self, f, txt, sous, p, taille):
        super().__init__(); self.p = p; self.set_content_width(taille); self.set_content_height(taille); self.set_draw_func(self.dessin)
        self.regler(f, txt, sous)

    def regler(self, f, txt, sous):
        self.f, self.txt, self.sous = max(0, min(1, f)), txt, sous
        self.update_property([Gtk.AccessibleProperty.LABEL], ["%s %s" % (txt, sous)]); self.queue_draw()

    def dessin(self, _a, cr, w, h):
        import math
        r = min(w, h) / 2 - 6; cx, cy = w / 2, h / 2
        cr.set_line_width(max(5, r / 7)); cr.set_line_cap(1)
        cr.set_source_rgba(*rgb(self.p["texte"]), .08); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.stroke()
        if self.f > 0:
            cr.set_source_rgb(*rgb(self.p["accent"] if not self.p.get("studio") else self.p["pilule"])); cr.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * self.f); cr.stroke()
        cr.set_source_rgb(*rgb(self.p["texte"])); cr.select_font_face(self.p.get("police") or "Inter", 0, 1); cr.set_font_size(r * .42)
        e = cr.text_extents(self.txt); cr.move_to(cx - e.width / 2 - e.x_bearing, cy + (e.height / 2 if not self.sous else r * .12)); cr.show_text(self.txt)
        if self.sous:
            cr.set_source_rgb(*rgb(self.p["attenue"])); cr.select_font_face(self.p.get("police") or "Inter", 0, 0); cr.set_font_size(max(10, r * .2))
            e = cr.text_extents(self.sous); cr.move_to(cx - e.width / 2 - e.x_bearing, cy + r * .42); cr.show_text(self.sous)


class Barre(Gtk.DrawingArea):
    """Barre horizontale : longueur f, dont une part pleine."""
    def __init__(self, f, plein, p, texte):
        super().__init__(content_height=10, content_width=120, hexpand=True, valign=Gtk.Align.CENTER, tooltip_text=texte)
        self.update_property([Gtk.AccessibleProperty.LABEL], [texte])
        def dessin(_a, cr, w, h):
            L = max(h, w * f); coul = rgb(p["pilule"] if p.get("studio") else p["accent"])
            for l, a in ((L, .25), (L * plein, 1)):
                if l < h: continue
                cr.set_source_rgba(*coul, a); cr.arc(h / 2, h / 2, h / 2, 1.5708, 4.7124); cr.arc(l - h / 2, h / 2, h / 2, -1.5708, 1.5708); cr.fill()
        self.set_draw_func(dessin)


def meteo_du_jour(date, lieu, lat, lon, ville):
    """{"ville", "approche", "max", "min", "code", "pluie", "vent", "lever", "coucher"} ; sans « max » si la date est trop lointaine."""
    import json, urllib.request, urllib.parse
    lit = lambda u, q: json.load(urllib.request.urlopen(u + "?" + urllib.parse.urlencode(q), timeout=10)); trouve = None
    for nom in ([lieu] + [x.strip() for x in lieu.replace("—", ",").split(",")][::-1]) if lieu else []:          # « Studio 4, Lyon » : l'adresse entière, puis ses morceaux
        if nom: trouve = (lit("https://geocoding-api.open-meteo.com/v1/search", {"name": nom, "count": 1, "language": "fr"}).get("results") or [None])[0]
        if trouve: lat, lon, ville = trouve["latitude"], trouve["longitude"], trouve["name"]; break
    R = {"ville": ville, "approche": not trouve}
    if (datetime.date.fromisoformat(date) - datetime.date.today()).days > 15: return R
    d = lit("https://api.open-meteo.com/v1/forecast", {"latitude": lat, "longitude": lon, "timezone": "auto", "start_date": date, "end_date": date,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max,sunrise,sunset"})["daily"]; x = {k: v[0] for k, v in d.items()}
    return dict(R, max=round(x["temperature_2m_max"]), min=round(x["temperature_2m_min"]), code=x["weather_code"], pluie=x["precipitation_probability_max"] or 0, vent=round(x["wind_speed_10m_max"]), lever=x["sunrise"][-5:], coucher=x["sunset"][-5:])


class Orbite(Gtk.DrawingArea):
    """La journée en anneau de 24 h : un arc par événement de l'agenda, l'aiguille à l'heure qu'il est."""

    def __init__(self, ev, p, taille=150):
        super().__init__(); self.ev, self.p = ev, p
        self.set_content_width(taille); self.set_content_height(taille); self.set_halign(Gtk.Align.CENTER); self.set_draw_func(self.dessin)
        self.update_property([Gtk.AccessibleProperty.LABEL], ["Journée sur 24 heures : %d événement%s" % (len(ev), "s" if len(ev) > 1 else "")])
        GLib.timeout_add_seconds(60, lambda: (self.queue_draw(), self.get_root() is not None)[1])

    def dessin(self, _a, cr, w, h):
        import math
        r = min(w, h) / 2 - 8; cx, cy = w / 2, h / 2; ang = lambda hh: -math.pi / 2 + 2 * math.pi * hh / 24
        cr.set_line_width(r / 5); cr.set_source_rgba(*rgb(self.p["texte"]), .07); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.stroke()
        for e in self.ev:                                   # arcs des événements (couleur de leur agenda)
            cr.set_source_rgba(*rgb(e.get("couleur") or self.p["accent"]), .9); cr.set_line_cap(1)
            cr.arc(cx, cy, r, ang(e["h0"]), ang(max(e["h1"], e["h0"] + .25))); cr.stroke()
        cr.set_source_rgba(*rgb(self.p["attenue"]), 1); cr.select_font_face(self.p.get("police") or "Inter", 0, 0); cr.set_font_size(9)
        for hh in (0, 6, 12, 18):
            x, y = cx + (r - r / 5 - 4) * math.cos(ang(hh)), cy + (r - r / 5 - 4) * math.sin(ang(hh)); t = "%d" % hh; ex = cr.text_extents(t)
            cr.move_to(x - ex.width / 2 - (ex.width / 2 if hh == 18 else -ex.width / 2 if hh == 6 else 0), y + ex.height / 2); cr.show_text(t)
        n = datetime.datetime.now(); hh = n.hour + n.minute / 60
        cr.set_source_rgb(*rgb(self.p["texte"])); cr.set_line_width(2)
        cr.move_to(cx, cy); cr.line_to(cx + (r + r / 10) * math.cos(ang(hh)), cy + (r + r / 10) * math.sin(ang(hh))); cr.stroke()
        cr.arc(cx, cy, 3.5, 0, 2 * math.pi); cr.fill()


class Carte_activite(Gtk.DrawingArea):
    """Grille jours × semaines ; l'intensité suit le nombre d'actions du jour (survol : détail)."""
    SEM, C, E = 14, 12, 3

    def __init__(self, A, p):
        super().__init__(); self.A, self.p = A, p
        self.set_content_width(self.SEM * (self.C + self.E)); self.set_content_height(7 * (self.C + self.E)); self.set_halign(Gtk.Align.START)
        self.set_draw_func(self.dessin); self.set_has_tooltip(True); self.connect("query-tooltip", self.bulle)
        n = sum(1 for v in A.values() if v); self.update_property([Gtk.AccessibleProperty.LABEL], ["Activité : %d jours actifs sur 16 semaines" % n])

    def jour(self, col, lig):
        a = datetime.date.today(); fin = a + datetime.timedelta(days=6 - a.weekday())
        return fin - datetime.timedelta(days=(self.SEM - 1 - col) * 7 + (6 - lig))

    def dessin(self, _a, cr, w, h):
        a = datetime.date.today(); m = max([1] + list(self.A.values()))
        for col in range(self.SEM):
            for lig in range(7):
                d = self.jour(col, lig)
                if d > a: continue
                v = self.A.get(d.isoformat(), 0)
                if v: cr.set_source_rgba(*rgb(self.p["pilule"] if self.p.get("studio") else self.p["accent"]), .25 + .75 * v / m)
                else: cr.set_source_rgba(*rgb(self.p["texte"]), .07)
                x, y = col * (self.C + self.E), lig * (self.C + self.E)
                cr.new_sub_path(); r = 3
                import math
                cr.arc(x + self.C - r, y + r, r, -math.pi / 2, 0); cr.arc(x + self.C - r, y + self.C - r, r, 0, math.pi / 2)
                cr.arc(x + r, y + self.C - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path(); cr.fill()

    def bulle(self, _w, x, y, _k, tip):
        col, lig = int(x // (self.C + self.E)), int(y // (self.C + self.E))
        if not (0 <= col < self.SEM and 0 <= lig < 7): return False
        d = self.jour(col, lig); v = self.A.get(d.isoformat(), 0)
        tip.set_text("%s %d %s : %s" % (JOURS[d.weekday()], d.day, MOIS[d.month - 1], "%d action%s" % (v, "s" if v > 1 else "") if v else "rien"))
        return True


def placer(occ, n, w, h):
    """Première position (rangée par rangée) où une carte w × h tient dans une grille de n colonnes ; occ = cases prises."""
    y = 0
    while True:
        for x in range(n - w + 1):
            if not any((x + a, y + b) in occ for a in range(w) for b in range(h)):
                occ.update((x + a, y + b) for a in range(w) for b in range(h)); return x, y
        y += 1


def initiales(t):
    m = [x for x in (t or "").replace("-", " ").replace("_", " ").split() if x]
    return ("".join(x[0] for x in m[:2]) or "XIII").upper()


def euros(x):
    return ("{:,.0f} €".format(x)).replace(",", " ")


class Production:
    """Construit la vue Production dans VueMode (V) : colonne + pages.
    Les autres modes (bords.py) en héritent : ils changent SECTIONS, NOM, pages(), remplir_accueil() et maj_comptes()."""
    SECTIONS = SECTIONS; NOM = "Production"

    def __init__(self, V, mode):
        self.V = V; self.sh = V.shell; self.mode = mode; self.items = {}; self.comptes = {}; self.textes = []; self.etroite = None; self.cols = 0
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
        self.pages(V, mode)
        k = self.page_gardee()
        self.aller(k if k in self.items else "accueil")
        GLib.timeout_add(700, self.surveiller_taille)
        kc = Gtk.EventControllerKey(); kc.connect("key-pressed", self.touche); V.corps.add_controller(kc)

    def pages(self, V, mode):
        for k in ("organiser", "memos", "taches", "objectifs", "contacts", "materiel", "budget", "factures", "activite"): self.pile.add_named(self.studio.page(k), k)
        self.pile.add_named(V.p_tableau(mode), "tableau")
        self.pile.add_named(V.p_widgets(["jour", "plan", "compte", "meteo", "calendrier"]), "planning")
        self.pile.add_named(V.p_widgets(["projet", "offload", "systeme", "conducteur"]), "direct")

    def page_gardee(self):
        return self.sh.cfg.get("production_page") if self.mode == "production" else (self.sh.cfg.get("mode_pages") or {}).get(self.mode)

    def garder_page(self, k):
        if self.mode == "production":
            if self.sh.cfg.get("production_page") != k: config.modifier(_histo=False, production_page=k)
        else:
            d = dict(self.sh.cfg.get("mode_pages") or {})
            if d.get(self.mode) != k: d[self.mode] = k; config.modifier(_histo=False, mode_pages=d)

    def tete(self, v, sous, boutons=()):
        """Fil d'Ariane, grand titre (projet ou mode), sous-titre et boutons à droite."""
        from . import theme
        self.p = theme.palette(self.sh.cfg); self.sur_encre = self.p.get("sur_encre") or theme.sur_accent(self.p["accent"])
        pj = self.sh.cfg.get("projet_actif") or ""
        v.append(label("%s  /  VUE D'ENSEMBLE" % self.NOM.upper(), "fil"))
        h = boite(False, 12); c = boite(True, 4, hexpand=True); c.append(label(pj or self.NOM, "grand-titre", ellipsize=True))
        c.append(label(sous, "attenue")); h.append(c)
        for b in boutons: h.append(b)
        v.append(h)

    # ------------------------------------------------------------------ taille et clavier
    def surveiller_taille(self):
        """Toutes les 0,7 s : colonne étroite sous 1400 px, nombre de colonnes de la grille selon la place."""
        if self.pile.get_root() is None: return False
        W = self.V.corps.get_width()
        if W <= 0: return True
        e = W < 1400
        if e != self.etroite:
            self.etroite = e
            for w in self.textes: w.set_visible(not e)
            self.nav.set_size_request(68 if e else 256, -1); (self.nav.add_css_class if e else self.nav.remove_css_class)("etroite")
            if e: self.filtrer("")
        if self.nb_colonnes() != self.cols and self.pile.get_visible_child_name() == "accueil": self.remplir_accueil()
        return True

    def nb_colonnes(self):
        w = self.largeur()
        return 5 if w >= 1700 else 4 if w >= 1100 else 2

    def touche(self, _c, kv, _code, st):
        """N : nouveau · / : rechercher un outil · Espace : minuteur · E : personnaliser (hors des champs de saisie)."""
        from gi.repository import Gdk
        f = self.V.corps.get_root().get_focus() if self.V.corps.get_root() else None
        if isinstance(f, (Gtk.Text, Gtk.TextView, Gtk.Entry)) or st & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK): return False
        if kv in (Gdk.KEY_n, Gdk.KEY_N) and getattr(self, "mb_nouveau", None): self.aller("accueil"); self.mb_nouveau.popup(); return True
        if kv == Gdk.KEY_slash:
            if self.etroite: self.sh.basculer("lanceur")          # colonne réduite : la recherche au centre de l'écran
            else: self.recherche.grab_focus()
            return True
        if kv == Gdk.KEY_space and self.pile.get_visible_child_name() == "accueil" and getattr(self, "session_basculer", None): self.session_basculer(); return True
        if kv in (Gdk.KEY_e, Gdk.KEY_E) and self.pile.get_visible_child_name() == "accueil":
            self.edition = not getattr(self, "edition", False); self.remplir_accueil(); return True
        return False

    # ------------------------------------------------------------------ colonne de navigation
    def colonne(self):
        nav = self.nav = boite(True, 0, "prod-nav", hexpand=False); nav.set_size_request(256, -1)     # hexpand fixé : la colonne ne prend jamais la place de la grille
        pj = self.sh.cfg.get("projet_actif") or ""
        # en-tête : projet en cours (clic = changer de projet)
        tete = Gtk.Button(); tete.add_css_class("prod-espace"); tete.set_tooltip_text("Changer de projet")
        h = boite(False, 10); h.append(self.pastille(initiales(pj)[:2], "prod-logo"))
        t = boite(True, 0, hexpand=True, valign=Gtk.Align.CENTER); t.append(label(pj or "Aucun projet", "gras", ellipsize=True)); t.append(label(self.NOM, "petit", "attenue")); h.append(t)
        ch = ico("chevrons-up-down", 14, "d"); h.append(ch); self.textes += [t, ch]; tete.set_child(h); tete.connect("clicked", lambda *_: self.sh.menu_projets()); nav.append(tete)
        # recherche : filtre la liste des outils ; Entrée ouvre le premier
        self.recherche = Gtk.SearchEntry(placeholder_text="Rechercher un outil  /", margin_top=12, margin_bottom=4); self.recherche.add_css_class("recherche")
        self.recherche.connect("search-changed", lambda e: self.filtrer(e.get_text()))
        self.recherche.connect("activate", lambda e: self.ouvrir_premier())
        nav.append(self.recherche); self.textes.append(self.recherche)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); m = boite(True, 1); sc.set_child(m); nav.append(sc)
        for sec, L in self.SECTIONS:
            s_ = label(sec, "prod-titre-section"); m.append(s_); self.textes.append(s_)
            for k, ic, n in L: m.append(self.item(k, ic, n))
            if sec == "EN DIRECT":
                for x in self.etats(): m.append(x); self.textes.append(x)
        s_ = label("OUTILS", "prod-titre-section"); m.append(s_); self.textes.append(s_)
        m.append(self.item("tableau", "layout-grid", "Tous les outils"))
        self.outils = []
        for t_, i, nom, ic in self.V.outils_du_mode(self.mode):
            b = Gtk.Button(); b.add_css_class("prod-item"); b.set_tooltip_text(nom); b.update_property([Gtk.AccessibleProperty.LABEL], [nom]); x = boite(False, 10); x.append(icone_outil(t_, i, ic, 18)); l_ = label(nom, hexpand=True, ellipsize=True); x.append(l_); self.textes.append(l_); b.set_child(x)
            b.connect("clicked", lambda _b, t_=t_, i=i, nom=nom, ic=ic: self.V.ouvrir(t_, i, nom, ic)); m.append(b); self.outils.append((nom.lower(), b, (t_, i, nom, ic)))
        # pied : utilisateur et réglages
        pied = boite(False, 10, "prod-pied", margin_top=8)
        nom = GLib.get_real_name() or GLib.get_user_name()
        pied.append(self.pastille(initiales(nom)[:2], "prod-avatar"))
        u = boite(True, 0, hexpand=True, valign=Gtk.Align.CENTER); u.append(label(nom, "gras", "petit", ellipsize=True)); u.append(label("Ce poste", "petit", "attenue")); pied.append(u)
        rg = bouton(None, "settings", "plat", taille=16, role="d", tip="Réglages du bureau", rappel=lambda: self.sh.parametres("bureau")); pied.append(rg); self.textes += [u, rg]
        nav.append(pied)
        self.maj_comptes()
        return nav

    def pastille(self, txt, cls):
        """Carré (ou rond) de 34 px avec des initiales, qui ne s'étire pas."""
        l = label(txt, cls, xalign=.5, valign=Gtk.Align.CENTER, halign=Gtk.Align.START); l.set_size_request(34, 34)
        return l

    def item(self, k, ic, n):
        b = Gtk.Button(); b.add_css_class("prod-item")
        x = boite(False, 10); x.append(ico(ic, 16, "d")); l_ = label(n, hexpand=True, ellipsize=True); x.append(l_)
        c = label("", "prod-compte", valign=Gtk.Align.CENTER, xalign=.5); x.append(c); self.comptes[k] = c; self.textes += [l_, c]; b.set_tooltip_text(n)
        b.update_property([Gtk.AccessibleProperty.LABEL], [n])          # reste lisible quand la colonne n'affiche que les icônes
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
        self.maj_comptes(); self.garder_page(k)

    # ------------------------------------------------------------------ tableau de bord
    # ------------------------------------------------------------------ tableau de bord : cartes, disposition personnalisable
    def preparer(self):
        """Données lues une fois par affichage, partagées par les cartes."""
        self.T = self.d.taches(); self.ouv = [t for t in self.T if t.get("statut") != "fait"]
        self.dues = self.factures_dues(); self.j = self.prochain_tournage(); self.pj = self.sh.cfg.get("projet_actif") or ""

    def sous_titre(self):
        s = ["%d tâche%s à faire" % (len(self.ouv), "s" if len(self.ouv) > 1 else "")]
        if self.dues: s.append("%d facture%s en attente" % (len(self.dues), "s" if len(self.dues) > 1 else ""))
        if self.j is not None: s.append("tournage aujourd'hui" if self.j == 0 else "tournage dans %d jour%s" % (self.j, "s" if self.j > 1 else ""))
        return " · ".join(s)

    def boutons(self):
        return [bouton("Suite XIII", "layout-grid", "fantome", rappel=lambda: self.V.ouvrir("suite", "index", "Suite XIII", None)), self.menu_nouveau()]

    def specs(self):
        """Cartes du mode : (identifiant, titre, fabrique, largeur sur 4 colonnes, hauteur en rangées)."""
        return [("jour", "Date et avancement", lambda: self.c_jour(self.T, self.j), 1, 1), ("vider", "Vider sa tête", self.c_vider, 2, 1),
                ("session", "Session", lambda: self.c_session(self.ouv), 1, 1), ("semaine", "Cette semaine", lambda: self.c_semaine(self.T), 3, 1),
                ("orbite", "Ma journée", self.c_orbite, 1, 1), ("a_faire", "À faire", lambda: self.c_a_faire(self.T, self.ouv), 2, 2),
                ("habitudes", "Habitudes", self.c_habitudes, 1, 1), ("projet", "Projet", lambda: self.c_projet(self.pj, self.dues), 1, 3),
                ("activite", "Activité", self.c_activite, 1, 1), ("recents", "Récents", self.c_recents, 3, 1),
                ("tableaux", "Tableaux", self.c_tableaux, 1, 1), ("objectifs", "Objectifs et mémos", self.c_objectifs, 1, 1),
                ("plan", "Plan de travail", self.c_plan, 1, 1), ("boite", "Boîte de réception", self.c_boite, 2, 1),
                ("budget", "Budget", self.c_budget, 2, 1), ("meteo_tournage", "Météo du tournage", self.c_meteo_tournage, 1, 1), ("equipe", "Équipe", self.c_equipe, 1, 1),
                ("fenetres", "Applis ouvertes", self.zone, 4, 1)]

    AU_CHOIX = {"budget", "meteo_tournage", "equipe"}          # proposées dans « Personnaliser », absentes au départ

    def zone(self):
        z = self.V.zone_fenetres(); z.add_css_class("w-carte"); return z

    def disposition(self):
        """Disposition du mode pour le projet actif : ordre, cartes masquées, tailles (gardée dans le dossier du projet)."""
        return self.d.lire("disposition", {}).setdefault(self.mode, {"ordre": [], "masquees": [], "tailles": {}})

    def changer_disposition(self, fn):
        D = self.disposition(); fn(D); self.d.ecrire("disposition"); self.remplir_accueil()

    def remplir_accueil(self):
        """Cartes posées dans une grille de 2, 4 ou 5 colonnes, chacune à la première place libre (comme un jeu de briques)."""
        from . import theme
        self.p = theme.palette(self.sh.cfg); self.sur_encre = self.p.get("sur_encre") or theme.sur_accent(self.p["accent"])
        self.preparer(); edition = getattr(self, "edition", False)
        v = boite(True, 20, margin_start=36, margin_end=36, margin_top=28, margin_bottom=36)
        perso = bouton("Terminé" if edition else "Personnaliser", "check" if edition else "layout-dashboard", "pilule" if edition else "fantome",
                       role=self.sur_encre if edition else "t", rappel=lambda: (setattr(self, "edition", not edition), self.remplir_accueil()))
        perso.set_tooltip_text("Déplacer, agrandir ou masquer les cartes de ce tableau de bord (E)")
        self.tete(v, self.sous_titre(), list(self.boutons()) + [perso])
        S_ = self.specs(); par = self._par = {s[0]: s for s in S_}; D = self.disposition()
        ordre = [i for i in D["ordre"] if i in par] + [s[0] for s in S_ if s[0] not in D["ordre"]]
        cachees = [i for i in ordre if i in D["masquees"] or (i in self.AU_CHOIX and i not in D.get("ajoutees", []))]
        if edition: v.append(self.barre_edition(cachees, par))
        self.cols = n = self.nb_colonnes()
        g = Gtk.Grid(column_spacing=16, row_spacing=16, column_homogeneous=True); v.append(g)
        occ = set()
        for i in ordre:
            if i in cachees: continue
            _i, titre, fab, w, h = par[i]; w, h = D["tailles"].get(i, [w, h])
            w = max(1, min(n, w if n != 2 else (2 if w >= 2 else 1)))
            c = fab()
            if not c: continue
            if edition: c = self.cadre_edition(i, titre, c, ordre)
            x, y = placer(occ, n, w, h); g.attach(c, x, y, w, h)
        self.accueil.set_child(v)

    def barre_edition(self, cachees, par):
        b = boite(True, 10, "w-note")
        h = boite(False, 8); h.append(ico("move", 16, "d"))
        h.append(label("Glissez une carte sur une autre pour l'y placer, ou utilisez ses boutons. La disposition est gardée pour ce projet.", "petit", wrap=True, hexpand=True))
        h.append(bouton("Disposition d'origine", "rotate-ccw", "fantome", rappel=lambda: self.changer_disposition(lambda D: D.update(ordre=[], masquees=[], tailles={}, ajoutees=[]))))
        b.append(h)
        if cachees:
            r = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8, column_spacing=6, row_spacing=6)
            r.append(label("À ajouter :", "petit", "attenue", valign=Gtk.Align.CENTER))
            for i in cachees:
                r.append(bouton(par[i][1], "plus", "w-puce", taille=14, rappel=lambda i=i: self.changer_disposition(lambda D: self.montrer(D, i))))
            b.append(r)
        return b

    def montrer(self, D, i):
        if i in D["masquees"]: D["masquees"].remove(i)
        if i in self.AU_CHOIX and i not in D.setdefault("ajoutees", []): D["ajoutees"].append(i)

    def c_budget(self):
        """Dépenses par catégorie : payé en plein, reste prévu ou engagé en clair ; solde du projet."""
        c = self.carte("Budget", droite=bouton("Ouvrir", None, "plat", rappel=lambda: self.aller("budget"))); L = self.d.lire("budget", [])
        n = lambda x: float(x.get("montant") or 0)
        D = [x for x in L if x.get("type", "Dépense") == "Dépense"]; dep = sum(map(n, D)); rec = sum(n(x) for x in L if x.get("type") == "Recette")
        if not L: c.append(label("Ajoutez des lignes dans Budget, ou importez un devis DEVISO : la répartition s'affiche ici.", "petit", "attenue", wrap=True)); return c
        h = boite(False, 28)
        for val, nom in ((euros(dep), "Dépenses"), (euros(rec - dep), "Solde"), (euros(sum(n(x) for x in D if x.get("statut") == "Payé")), "Déjà payé")):
            x = boite(True, 0); x.append(label(val, "w-grand")); x.append(label(nom, "petit", "attenue")); h.append(x)
        c.append(h); C = {}
        for x in D: p = C.setdefault(x.get("categorie") or "Autre", [0, 0]); p[0] += n(x); p[1] += n(x) if x.get("statut") == "Payé" else 0
        g = Gtk.Grid(column_spacing=12, row_spacing=8); c.append(g); maxi = max((v[0] for v in C.values()), default=0) or 1
        for i, (nom, (m, paye)) in enumerate(sorted(C.items(), key=lambda z: -z[1][0])[:6]):
            g.attach(label(nom, "petit"), 0, i, 1, 1); g.attach(Barre(m / maxi, paye / m if m else 0, self.p, "%s : %s, dont %s payés" % (nom, euros(m), euros(paye))), 1, i, 1, 1); g.attach(label(euros(m), "petit", "w-val", xalign=1), 2, i, 1, 1)
        c.append(label("En plein : payé. En clair : prévu ou engagé.", "petit", "attenue"))
        return c

    def c_meteo_tournage(self):
        """Prévision du lieu et du jour de tournage (Open-Meteo, 16 jours au plus)."""
        c = self.carte("Météo du tournage"); z = boite(True, 8); c.append(z); J = []
        try: J = sorted((j for j in (self.studio.plan_de_travail() or {}).get("days") or [] if (j.get("date") or "") >= datetime.date.today().isoformat()), key=lambda j: j["date"])
        except Exception: pass
        from . import projets
        f = (projets.fiche_de(self.pj) if self.pj else None) or {}; date = (J[0]["date"] if J else f.get("debut") or "")[:10]; lieu = (J[0].get("lieu") if J else "") or f.get("lieu") or ""
        if date < datetime.date.today().isoformat(): z.append(label("Pas de tournage à venir : ajoutez une date à la fiche du projet ou un plan de travail PLANO.", "petit", "attenue", wrap=True)); return c
        cfg = self.sh.cfg
        def lire(): return meteo_du_jour(date, lieu, cfg.get("meteo_lat", 48.85), cfg.get("meteo_lon", 2.35), cfg.get("meteo_ville", ""))
        def rendu(m):
            vider(z)
            if isinstance(m, Exception): z.append(label("Prévision indisponible (pas de connexion ?).", "petit", "attenue", wrap=True)); return
            z.append(label("%s · %s" % (self.quand(date).capitalize(), m["ville"]), "petit", "attenue", ellipsize=True))
            if "max" not in m: z.append(label("La prévision arrive seize jours avant le tournage.", "petit", "attenue", wrap=True)); return
            from .panneaux import METEO
            ic, nom = METEO.get(m["code"], ("cloud", "")); h = boite(False, 12); h.append(ico(ic, 36, "c")); t = boite(True, 0); t.append(label("%d° / %d°" % (m["max"], m["min"]), "w-grand")); t.append(label(nom, "petit", "attenue")); h.append(t); z.append(h)
            z.append(label("Pluie %d %% · vent %d km/h" % (m["pluie"], m["vent"]), "petit")); z.append(label("Lever %s · coucher %s" % (m["lever"], m["coucher"]), "petit"))
            if m["approche"]: z.append(label("Lieu « %s » introuvable : prévision de %s." % (lieu, m["ville"]) if lieu else "Aucun lieu indiqué : prévision de votre ville.", "petit", "attenue", wrap=True))
        z.append(label("Chargement…", "petit", "attenue")); S.en_fond(lire, rendu)
        return c

    def c_equipe(self):
        """Qui est confirmé pour le tournage : un clic change l'état."""
        c = self.carte("Équipe", droite=bouton("Contacts", None, "plat", rappel=lambda: self.aller("contacts")))
        E = [x for x in self.d.lire("contacts", []) if x.get("categorie", "Équipe") == "Équipe"]; ETATS = ("À confirmer", "Confirmé", "Absent")
        if not E: c.append(label("Ajoutez votre équipe dans Contacts, ou importez-la de CALL SHEETO.", "petit", "attenue", wrap=True)); return c
        ok = sum(x.get("presence") == "Confirmé" for x in E); c.append(label("%d confirmé%s sur %d" % (ok, "s" if ok > 1 else "", len(E)), "w-grand"))
        for x in sorted(E, key=lambda x: ETATS.index(x.get("presence")) if x.get("presence") in ETATS else 0)[:8]:
            e = x.get("presence") if x.get("presence") in ETATS else ETATS[0]
            b = Gtk.Button(tooltip_text="%s : %s. Cliquez pour changer." % (x.get("nom", ""), e)); b.add_css_class("w-kv"); r = boite(False, 10)
            r.append(boite(False, 0, "w-point", "petit-point", {"Confirmé": "ok", "Absent": "ko"}.get(e, "attente"), valign=Gtk.Align.CENTER)); t = boite(True, 0, hexpand=True)
            t.append(label(x.get("nom") or "?", "petit", "gras", ellipsize=True)); t.append(label(x.get("role") or "", "w-id", ellipsize=True)); r.append(t); r.append(label(e, "petit", "attenue")); b.set_child(r)
            def change(_b, x=x, e=e): x["presence"] = ETATS[(ETATS.index(e) + 1) % 3]; self.d.ecrire("contacts"); GLib.idle_add(lambda: (self.remplir_accueil(), False)[1])
            b.connect("clicked", change); c.append(b)
        if len(E) > 8: c.append(label("+ %d dans Contacts" % (len(E) - 8), "w-id"))
        return c

    def cadre_edition(self, i, titre, c, ordre):
        """Carte en mode édition : boutons (déplacer, taille, masquer) et glisser-déposer sur une autre carte."""
        from gi.repository import Gdk
        ov = boite(True, 6, "w-edition")   # outils au-dessus de la carte : rien du contenu n'est masqué
        par = self._par
        def taille(dw, dh):
            def f(D):
                w, h = D["tailles"].get(i, list(par[i][3:5])); D["tailles"][i] = [max(1, min(4, w + dw)), max(1, min(3, h + dh))]
            self.changer_disposition(f)
        def bouger(k):
            def f(D):
                L = list(ordre); a = L.index(i); b = max(0, min(len(L) - 1, a + k)); L.insert(b, L.pop(a)); D["ordre"] = L
            self.changer_disposition(f)
        bx = boite(False, 2, "w-outils-edition", halign=Gtk.Align.END)
        for ic, tip, fn in (("arrow-left", "Avancer", lambda: bouger(-1)), ("arrow-right", "Reculer", lambda: bouger(1)),
                            ("minus", "Moins large", lambda: taille(-1, 0)), ("plus", "Plus large", lambda: taille(1, 0)),
                            ("chevron-up", "Moins haute", lambda: taille(0, -1)), ("chevron-down", "Plus haute", lambda: taille(0, 1)),
                            ("eye-off", "Masquer", lambda: self.changer_disposition(lambda D: D["masquees"].append(i)))):
            bx.append(bouton(None, ic, "plat", taille=14, tip="%s « %s »" % (tip, titre), rappel=fn))
        c.set_vexpand(True); ov.append(bx); ov.append(c)
        src = Gtk.DragSource(actions=Gdk.DragAction.MOVE); src.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(i)); ov.add_controller(src)
        dst = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)
        def deposer(_t, v, *_):
            if v == i or v not in ordre: return False
            def f(D):
                L = list(ordre); L.remove(v); L.insert(L.index(i), v); D["ordre"] = L
            GLib.idle_add(lambda: (self.changer_disposition(f), False)[1]); return True
        dst.connect("drop", deposer); ov.add_controller(dst)
        return ov

    def largeur(self):
        """Largeur utile du tableau de bord : celle de la pile si elle est déjà affichée, sinon l'écran moins la colonne."""
        w = self.pile.get_width()
        if w > 0: return w - 72
        try:
            from gi.repository import Gdk
            return Gdk.Display.get_default().get_monitors().get_item(0).get_geometry().width - 256 - 72
        except Exception: return 1300

    def menu_nouveau(self):
        """« Nouveau » : les actions rapides de l'ancien tableau de bord (tâche, carte, mémo, objectif, tableau)."""
        mb = self.mb_nouveau = Gtk.MenuButton(tooltip_text="Nouveau (N)"); mb.add_css_class("pilule"); x = boite(False, 6); x.append(ico("plus", 16, self.sur_encre)); x.append(label("Nouveau")); mb.set_child(x)
        pop = Gtk.Popover(); L = boite(True, 2, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6); pop.set_child(L); mb.set_popover(pop)
        S_ = self.studio
        for ic, n, fn in (("list-plus", "Tâche", lambda: self.aller("taches")), ("square-plus", "Carte", S_.nouvelle_carte_rapide),
                          ("sticky-note", "Mémo", lambda: S_.editer_memo(None, mb)), ("trophy", "Objectif", lambda: self.aller("objectifs")),
                          ("repeat", "Habitude", lambda: self.ajouter_habitude(mb)), ("layout-template", "Tableau depuis un modèle", lambda: S_.choisir_modele(mb))):
            L.append(bouton(n, ic, "ligne", "plat", rappel=lambda fn=fn: (pop.popdown(), fn())))
        return mb

    def ajouter_habitude(self, ancre):
        pop = Gtk.Popover(); pop.set_parent(ancre); e = Gtk.Entry(placeholder_text="Nouvelle habitude (ex. sauvegarder les cartes)", width_chars=30)
        def ok(*_):
            if e.get_text().strip(): self.d.habitudes().append({"nom": e.get_text().strip(), "jours": {}}); self.d.ecrire("habitudes")
            pop.popdown(); self.aller("accueil")
        e.connect("activate", ok); pop.set_child(e); pop.popup(); e.grab_focus()

    # --- cartes de la première rangée
    def c_jour(self, T, j):
        """Date en grand + anneau d'avancement du projet (tâches terminées / toutes)."""
        n = datetime.datetime.now(); c = boite(True, 6, "w-carte")
        h = boite(False, 8); h.append(label(JOURS[n.weekday()].upper(), "fil", hexpand=True))
        hh = label(n.strftime("%H:%M"), "w-id"); h.append(hh); c.append(h)
        GLib.timeout_add_seconds(20, lambda: (hh.set_text(datetime.datetime.now().strftime("%H:%M")), hh.get_root() is not None)[1])
        b = boite(False, 12, vexpand=True)
        d = boite(True, 0, hexpand=True, valign=Gtk.Align.CENTER)
        d.append(label(str(n.day), "w-date")); d.append(label(MOIS[n.month - 1], "attenue"))
        b.append(d)
        f = sum(1 for t in T if t.get("statut") == "fait")
        b.append(Anneau(f / len(T) if T else 0, "%d %%" % round(100 * f / len(T)) if T else "—", "fait", self.p, 84)); c.append(b)
        c.append(label("Tournage aujourd'hui" if j == 0 else ("J-%d avant le tournage" % j if j else "Aucune date de tournage"), "petit", "attenue"))
        return c

    def c_vider(self):
        """Vider sa tête : une idée par ligne, rangées en tâches (ou en un mémo)."""
        c = self.carte("Vider sa tête", droite=label("une idée par ligne", "w-id"))
        tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=10, bottom_margin=10, left_margin=12, right_margin=12, vexpand=True)
        tv.add_css_class("w-saisie"); tv.set_size_request(-1, 92); c.append(tv)
        tv.update_property([Gtk.AccessibleProperty.LABEL], ["Idées à ranger, une par ligne"])
        def lignes():
            b = tv.get_buffer(); return [x.strip() for x in b.get_text(b.get_start_iter(), b.get_end_iter(), False).splitlines() if x.strip()]
        def en_taches():
            from .studio import nid, saisie_date
            for x in lignes():
                e = "demain" if "demain" in x.lower() else ("aujourd'hui" if "aujourd" in x.lower() else "")
                self.d.taches().append({"id": nid(), "titre": x, "priorite": "moyenne", "statut": "a_faire", "echeance": saisie_date(e) if e else "", "cree": time.time()})
            self.d.ecrire("taches"); self.studio.rafraichir("taches"); self.aller("accueil")
        def en_memo():
            from .studio import nid
            L = lignes()
            if not L: return
            self.d.memos().append({"id": nid(), "titre": L[0][:60], "texte": "\n".join(L), "liste": [], "epingle": False}); self.d.ecrire("memos"); self.studio.rafraichir("memos"); self.aller("accueil")
        r = boite(False, 8); r.append(label("Écrivez « demain » dans une ligne pour lui donner une échéance.", "petit", "attenue", hexpand=True, wrap=True))
        r.append(bouton("En mémo", None, "fantome", rappel=en_memo)); r.append(bouton("Ranger en tâches", "arrow-right", "pilule", role=self.sur_encre, rappel=en_taches)); c.append(r)
        return c

    def c_session(self, ouv, titre="Session", sujet=None):
        """Minuteur de session de travail (25, 50 ou 90 min), rattaché à la tâche en cours (ou au sujet donné)."""
        c = self.carte(titre)
        en = next((t for t in ouv if t.get("statut") == "en_cours"), ouv[0] if ouv else None) or ({"titre": sujet} if sujet else None)
        S_ = SESSION
        an = Anneau(0, "", "", self.p, 110); an.set_halign(Gtk.Align.CENTER); c.append(an)
        nom = label((en or {}).get("titre") or "Travail libre", "petit", "attenue", xalign=.5, ellipsize=True); c.append(nom)
        dur = boite(False, 6, halign=Gtk.Align.CENTER)
        for m in (25, 50, 90):
            b = Gtk.ToggleButton(label="%d min" % m, active=S_["duree"] == m * 60); b.add_css_class("w-puce")
            b.connect("toggled", lambda w, m=m: w.get_active() and (S_.update(duree=m * 60, debut=None, reste=m * 60), maj()))
            dur.append(b)
        c.append(dur)
        act = boite(False, 8, halign=Gtk.Align.CENTER); go = Gtk.Button(); go.add_css_class("pilule"); fin = bouton("Terminer", None, "fantome")
        act.append(go); act.append(fin); c.append(act)
        def reste():
            return max(0, S_["reste"] - (time.time() - S_["debut"])) if S_["debut"] else S_["reste"]
        def maj():
            r = reste(); an.regler(1 - r / S_["duree"], "%02d:%02d" % (r // 60, r % 60), "en cours" if S_["debut"] else ("en pause" if r < S_["duree"] else "prête"))
            go.set_label("Pause" if S_["debut"] else ("Reprendre" if r < S_["duree"] else "Démarrer"))
            if S_["debut"] and r <= 0:
                S_.update(debut=None, reste=S_["duree"]); S.detacher(["notify-send", "-a", "OS XIII", "Session terminée", (en or {}).get("titre") or "Faites une pause."])
            return an.get_root() is not None
        def basculer(*_):
            if S_["debut"]: S_.update(reste=reste(), debut=None)
            else: S_["debut"] = time.time()
            maj()
        self.session_basculer = basculer; go.set_tooltip_text("Démarrer ou mettre en pause (Espace)")
        go.connect("clicked", basculer); fin.connect("clicked", lambda *_: (S_.update(debut=None, reste=S_["duree"]), maj()))
        maj(); GLib.timeout_add_seconds(1, maj)
        return c

    def c_semaine(self, T):
        """Bande de la semaine : échéances par jour et journées de tournage du plan de travail."""
        c = self.carte("Cette semaine", droite=bouton("Planning", None, "plat", rappel=lambda: self.aller("planning")))
        a = datetime.date.today(); lundi = a - datetime.timedelta(days=a.weekday())
        tournage = {}
        try:
            for j_ in (self.studio.plan_de_travail() or {}).get("days") or []: tournage[(j_.get("date") or "")[:10]] = j_.get("n", "")
        except Exception: pass
        r = Gtk.Grid(column_spacing=8, column_homogeneous=True)
        for k in range(7):
            d = lundi + datetime.timedelta(days=k); iso = d.isoformat()
            L = [t for t in T if (t.get("echeance") or "")[:10] == iso]
            b = Gtk.Button(); b.add_css_class("w-jour")
            if d == a: b.add_css_class("aujourdhui")
            x = boite(True, 4); x.append(label(JOURS[k][:3].upper(), "w-id", xalign=0)); x.append(label(str(d.day), "w-jour-n", xalign=0))
            if iso in tournage: x.append(label("Tournage J%s" % tournage[iso], "puce-accent", halign=Gtk.Align.START, valign=Gtk.Align.CENTER))
            for t in L[:2]: x.append(label(t.get("titre") or "", *(("petit", "fait-barre") if t.get("statut") == "fait" else ("petit",)), ellipsize=True, xalign=0))
            if len(L) > 2: x.append(label("+ %d" % (len(L) - 2), "w-id", xalign=0))
            if not L and iso not in tournage: x.append(label("libre", "w-id", xalign=0))
            b.set_child(x); b.set_tooltip_text("%d échéance%s le %s %d %s" % (len(L), "s" if len(L) > 1 else "", JOURS[k], d.day, MOIS[d.month - 1]))
            b.connect("clicked", lambda *_: self.aller("taches")); r.attach(b, k, 0, 1, 1)
        c.append(r)
        return c

    def c_orbite(self):
        """Ma journée : l'agenda du jour en anneau de 24 h, et l'événement en cours ou le prochain."""
        c = self.carte("Ma journée", droite=bouton("Agenda", None, "plat", rappel=lambda: S.detacher("xiii-calendrier")))
        place = boite(True, 8); c.append(place); place.append(label("Chargement de l'agenda…", "petit", "attenue"))
        def charge():
            from . import agenda
            a = datetime.datetime.combine(datetime.date.today(), datetime.time()).replace(tzinfo=agenda.ICI)
            L = []
            for e in agenda.evenements(a, a + datetime.timedelta(days=1)):
                if e.get("journee"): continue
                try: d0, d1 = datetime.datetime.fromisoformat(e["debut"]), datetime.datetime.fromisoformat(e["fin"])
                except Exception: continue
                h0 = max(0, (d0 - a).total_seconds() / 3600); h1 = min(24, (d1 - a).total_seconds() / 3600)
                if h1 > h0: L.append(dict(e, h0=h0, h1=h1, d0=d0))
            return sorted(L, key=lambda e: e["h0"])
        def fini(L):
            if place.get_root() is None: return
            L = L if isinstance(L, list) else []; vider(place); place.append(Orbite(L, self.p))
            n = datetime.datetime.now(); h = n.hour + n.minute / 60
            cours = next((e for e in L if e["h0"] <= h < e["h1"]), None); suiv = next((e for e in L if e["h0"] > h), None)
            if cours: place.append(label("En ce moment : %s" % cours.get("titre", ""), "petit", "gras", xalign=.5, ellipsize=True))
            if suiv: place.append(label("Ensuite à %s : %s" % (suiv["d0"].strftime("%H:%M"), suiv.get("titre", "")), "petit", "attenue", xalign=.5, ellipsize=True))
            if not L: place.append(label("Rien à l'agenda aujourd'hui.", "petit", "attenue", xalign=.5))
        S.en_fond(charge, fini)
        return c

    def c_habitudes(self):
        H = self.d.habitudes()
        c = self.carte("Habitudes"); c.get_first_child().append(bouton(None, "plus", "plat", taille=16, role="d", tip="Ajouter une habitude", rappel=lambda: self.ajouter_habitude(c)))
        a = datetime.date.today(); j = a.isoformat()
        if not H:
            c.append(label("Aucune habitude suivie pour l'instant.", "petit", "attenue")); c.append(bouton("Ajouter une habitude", "plus", "fantome", rappel=lambda: self.ajouter_habitude(c))); return c
        for h in H[:5]:
            r = boite(False, 8)
            cb = Gtk.CheckButton(active=bool(h["jours"].get(j)), hexpand=True); cb.set_child(label(h["nom"], ellipsize=True)); cb.set_tooltip_text(h["nom"])
            def coche(w, h=h):
                h["jours"][j] = w.get_active(); self.d.ecrire("habitudes"); GLib.idle_add(lambda: (self.aller("accueil"), False)[1])
            cb.connect("toggled", coche); r.append(cb)
            crans = boite(False, 3, valign=Gtk.Align.CENTER); r.append(crans)
            for k in range(6, -1, -1):           # 7 derniers jours
                fait = h["jours"].get((a - datetime.timedelta(days=k)).isoformat())
                crans.append(boite(False, 0, "w-cran", "plein" if fait else "vide"))
            s = 0
            while h["jours"].get((a - datetime.timedelta(days=s + (0 if h["jours"].get(j) else 1))).isoformat()): s += 1
            r.append(label("%d j" % s, "w-id", xalign=1)); r.set_tooltip_text("Série en cours : %d jour%s" % (s, "s" if s > 1 else "")); c.append(r)
        return c

    def c_activite(self):
        """Carte d'activité des 14 dernières semaines (tâches terminées et outils ouverts)."""
        A = self.d.lire("activite", {})
        c = self.carte("Activité", sum(A.values()) or None)
        c.append(Carte_activite(A, self.p)); c.append(label("Tâches terminées et outils ouverts, par jour", "petit", "attenue", wrap=True))
        return c

    def activite(self):
        A = self.d.lire("activite", {}); k = datetime.date.today().isoformat(); A[k] = A.get(k, 0) + 1; self.d.ecrire("activite")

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
            e = boite(False, 8, "w-note"); e.append(label("Rien à faire pour le moment.", "attenue", hexpand=True))
            e.append(bouton("Ajouter une tâche", "plus", "fantome", rappel=lambda: self.aller("taches"))); c.append(e)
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
            b = bouton("Terminer", "check", "pilule", taille=14, role=self.sur_encre, rappel=lambda t=t: self.statut(t, "fait")); b.set_valign(Gtk.Align.CENTER)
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
        t["statut"] = s; t["fait_le"] = time.time() if s == "fait" else None
        self.d.ecrire("taches"); self.studio.rafraichir("taches")
        if s == "fait": self.activite()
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

    def c_boite(self):
        """Boîte XIII : non lues par canal et dernières conversations, un clic ouvre la Boîte."""
        from . import boite as B
        L = B.charger(); n = B.non_lus(L) if L else B.non_lus_comptes(L)
        c = self.carte("Boîte de réception", sum(n.values()) or None, bouton("Ouvrir", None, "plat", rappel=lambda: S.detacher(["xiii-boite"])))
        if not L and B.comptes():
            ch = boite(False, 6)
            for k in B.comptes():
                p = boite(False, 4, "puce-accent" if n.get(k) else "puce-neutre"); p.append(ico(B.CANAUX[B.canal_de(k)][1], 12, "d"))
                p.append(label(B.nom_compte(k) + (" %d" % n[k] if n.get(k) else ""), "petit")); ch.append(p)
            c.append(ch); return c
        if not L:
            c.append(label("Mails Gmail et Outlook, WhatsApp et Teams au même endroit. Aucun compte connecté pour l'instant.", "petit", "attenue", wrap=True))
            c.append(bouton("Ouvrir la Boîte", "inbox", "fantome", rappel=lambda: S.detacher(["xiii-boite"]))); return c
        ch = boite(False, 6)
        for k, (nom, ic) in B.CANAUX.items():
            if n.get(k): p = boite(False, 4, "puce-accent"); p.append(ico(ic, 12, "d")); p.append(label("%s %d" % (nom, n[k]), "petit")); ch.append(p)
        c.append(ch)
        for x in sorted(L, key=lambda x: x["messages"][-1]["quand"] if x["messages"] else "", reverse=True)[:3]:
            b = Gtk.Button(); b.add_css_class("w-ligne"); h = boite(False, 8)
            h.append(ico(B.CANAUX[x["canal"]][1], 14, "d")); h.append(label(x["contact"], "gras" if x.get("non_lu") else "", ellipsize=True))
            h.append(label(x["messages"][-1]["texte"] if x["messages"] else "", "petit", "attenue", hexpand=True, ellipsize=True))
            h.append(label(B.heure(x["messages"][-1]["quand"]) if x["messages"] else "", "w-id")); b.set_child(h)
            b.connect("clicked", lambda _b: S.detacher(["xiii-boite"])); c.append(b)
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
        h = boite(False, 8); h.append(label(etat, "puce-accent" if pj else "w-id", valign=Gtk.Align.CENTER)); h.append(Gtk.Box(hexpand=True))
        h.append(bouton("Changer", None, "plat", rappel=lambda: self.sh.menu_projets())); c.append(h)
        c.append(label(pj or "Choisissez un projet", "w-grand", wrap=True))
        r = projets.resume(pj) if pj else ""
        n = boite(False, 10, "w-note"); n.append(ico("info", 16, "d"))
        n.append(label(r or ("Choisissez un projet pour retrouver ses dossiers et sa fiche dans chaque outil." if not pj else "Pas encore de fiche : remplissez-la dans la Suite XIII."), "petit", wrap=True, hexpand=True)); c.append(n)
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
            r = boite(False, 12, "w-ligne"); r.append(label("J%s" % j.get("n", "?"), "puce-accent", valign=Gtk.Align.START, halign=Gtk.Align.START))
            t = boite(True, 2, hexpand=True); t.append(label(self.quand(j.get("date") or ""), "gras", "petit"))
            t.append(label(", ".join("séq. %s %s" % (x.get("seq", ""), x.get("decor", "")) for x in (j.get("scenes") or [])[:4]) or "—", "petit", "attenue", wrap=True)); r.append(t); c.append(r)
        return c
