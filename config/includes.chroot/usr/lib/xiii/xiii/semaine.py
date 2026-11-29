# OS XIII — planning de la semaine façon Google Agenda (mode Production › Planning) : 7 colonnes, heures à gauche,
# événements en blocs de couleur (agenda local, abonnements, comptes en ligne, jours de tournage du plan de travail),
# journées entières en haut. Tout est dessiné dans une seule zone Cairo : léger même sur un vieux PC.
# Clic sur un événement : ses détails ; double-clic sur un créneau vide : ouvre le Calendrier XIII.
# Application développée par Matthieu Lamotte.
import datetime as dt
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo
from . import agenda, systeme as S
from .ui import boite, label, bouton

JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
H0, H1 = 7, 23            # heures affichées
GAUCHE, HAUT_JOUR, HAUT_JOURNEE, PAR_HEURE = 54, 46, 24, 44


def _rgba(h, a=1.0):
    h = (h or "#6aa8ff").lstrip("#")
    try: return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)
    except ValueError: return (.42, .66, 1, a)


class Semaine:
    def __init__(self, accent="#f0b378", texte=(0.92, 0.92, 0.94)):
        self.accent, self.texte = accent, texte
        aujourd = dt.date.today(); self.lundi = aujourd - dt.timedelta(days=aujourd.weekday())
        self.ev = []; self.zones = []
        self.widget = boite(True, 8, hexpand=True)
        h = boite(False, 8)
        h.append(bouton("Aujourd'hui", None, "fantome", rappel=lambda: self.aller(0)))
        h.append(bouton(None, "chevron-left", "plat", tip="Semaine précédente", rappel=lambda: self.aller(-1)))
        h.append(bouton(None, "chevron-right", "plat", tip="Semaine suivante", rappel=lambda: self.aller(1)))
        self.titre = label("", "panneau-titre", hexpand=True); h.append(self.titre)
        h.append(bouton("Ouvrir le calendrier", "calendar-plus", "fantome", rappel=lambda: S.detacher("xiii-calendrier")))
        self.widget.append(h)
        self.d = Gtk.DrawingArea(hexpand=True); self.d.set_content_height(HAUT_JOUR + HAUT_JOURNEE + (H1 - H0) * PAR_HEURE + 4)
        self.d.set_draw_func(self.dessiner)
        g = Gtk.GestureClick(); g.connect("released", self.clic); self.d.add_controller(g)
        self.widget.append(self.d)
        self.charger()
        GLib.timeout_add_seconds(60, lambda: (self.d.queue_draw(), True)[1])     # trait « maintenant »

    def aller(self, sens):
        if sens == 0: aujourd = dt.date.today(); self.lundi = aujourd - dt.timedelta(days=aujourd.weekday())
        else: self.lundi += dt.timedelta(days=7 * sens)
        self.charger()

    def charger(self):
        fin = self.lundi + dt.timedelta(days=7)
        self.titre.set_text("%d – %d %s %d" % (self.lundi.day, (fin - dt.timedelta(days=1)).day, MOIS[(fin - dt.timedelta(days=1)).month - 1], fin.year)
                            if self.lundi.month == (fin - dt.timedelta(days=1)).month else
                            "%d %s – %d %s %d" % (self.lundi.day, MOIS[self.lundi.month - 1], (fin - dt.timedelta(days=1)).day, MOIS[(fin - dt.timedelta(days=1)).month - 1], fin.year))
        d0 = dt.datetime.combine(self.lundi, dt.time()).replace(tzinfo=agenda.ICI); d1 = d0 + dt.timedelta(days=7)
        S.en_fond(lambda: agenda.evenements(d0, d1), self._charge)

    def _charge(self, L):
        self.ev = L if isinstance(L, list) else []; self.d.queue_draw()

    # ------------------------------------------------------------------ dessin
    def dessiner(self, area, cr, w, h):
        larg = (w - GAUCHE) / 7; y0 = HAUT_JOUR + HAUT_JOURNEE
        lay = PangoCairo.create_layout(cr)
        def texte(t, x, y, taille=10, gras=False, couleur=None, largeur=None):
            lay.set_font_description(Pango.FontDescription.from_string("IBM Plex Sans %s%d" % ("Bold " if gras else "", taille)))
            lay.set_text(t, -1)
            if largeur: lay.set_width(int(largeur * Pango.SCALE)); lay.set_ellipsize(Pango.EllipsizeMode.END)
            else: lay.set_width(-1)
            cr.set_source_rgba(*(couleur or self.texte + (1,))); cr.move_to(x, y); PangoCairo.show_layout(cr, lay)
        aujourd = dt.date.today()
        # quadrillage
        cr.set_line_width(1)
        for i in range(H1 - H0 + 1):
            y = y0 + i * PAR_HEURE + .5
            cr.set_source_rgba(*self.texte, .08); cr.move_to(GAUCHE, y); cr.line_to(w, y); cr.stroke()
            if i < H1 - H0: texte("%02d:00" % (H0 + i), 6, y - 7, 8, couleur=self.texte + (.45,))
        for j in range(8):
            x = GAUCHE + j * larg + .5
            cr.set_source_rgba(*self.texte, .08); cr.move_to(x, HAUT_JOUR - 6); cr.line_to(x, h); cr.stroke()
        # en-têtes des jours
        for j in range(7):
            jour = self.lundi + dt.timedelta(days=j); x = GAUCHE + j * larg
            if jour == aujourd:
                cr.set_source_rgba(*_rgba(self.accent, 1)); cr.arc(x + larg / 2, 30, 14, 0, 6.2832); cr.fill()
                texte(str(jour.day), x + larg / 2 - (7 if jour.day > 9 else 4), 21, 12, True, (0.1, 0.1, 0.1, 1))
            else: texte(str(jour.day), x + larg / 2 - (7 if jour.day > 9 else 4), 21, 12, True)
            texte(JOURS[j], x + larg / 2 - 10, 2, 8, couleur=self.texte + (.55,))
        # événements
        self.zones = []; lundi = dt.datetime.combine(self.lundi, dt.time()).replace(tzinfo=agenda.ICI)
        par_jour = [[] for _ in range(7)]; journees = []
        for e in self.ev:
            try:
                a, b = dt.datetime.fromisoformat(e["debut"]), dt.datetime.fromisoformat(e["fin"])
                if a.tzinfo is None: a = a.replace(tzinfo=agenda.ICI)
                if b.tzinfo is None: b = b.replace(tzinfo=agenda.ICI)
            except Exception: continue
            if e.get("journee") or (b - a) >= dt.timedelta(hours=23):
                j0 = max(0, (a - lundi).days); j1 = min(7, max(j0 + 1, (b - lundi + dt.timedelta(seconds=-1)).days + 1)); journees.append((j0, j1, e))
            else:
                j = (a - lundi).days
                if 0 <= j < 7: par_jour[j].append((a, b, e))
        for k, (j0, j1, e) in enumerate(journees[:2]):
            x = GAUCHE + j0 * larg + 2; y = HAUT_JOUR + k * 11; ww = (j1 - j0) * larg - 4
            cr.set_source_rgba(*_rgba(e.get("couleur"), .9)); self._rect(cr, x, y, ww, 10, 3); cr.fill()
            texte(e.get("titre", ""), x + 4, y - 2, 7, True, (0.08, 0.08, 0.08, 1), ww - 8); self.zones.append((x, y, ww, 10, e))
        for j in range(7):
            L = sorted(par_jour[j], key=lambda t: t[0]); cols = []      # chevauchements : côte à côte
            for a, b, e in L:
                c = next((i for i, fin in enumerate(cols) if fin <= a), None)
                if c is None: cols.append(b); c = len(cols) - 1
                else: cols[c] = b
                e["_col"] = c
            n = max(1, len(cols))
            for a, b, e in L:
                ha = a.hour + a.minute / 60; hb = b.hour + b.minute / 60 if b.date() == a.date() else 24
                ha, hb = max(H0, ha), min(H1, max(hb, ha + .4))
                if hb <= H0 or ha >= H1: continue
                x = GAUCHE + j * larg + 2 + e["_col"] * (larg - 4) / n; ww = (larg - 4) / n - 2
                y = y0 + (ha - H0) * PAR_HEURE + 1; hh = max(16, (hb - ha) * PAR_HEURE - 2)
                cr.set_source_rgba(*_rgba(e.get("couleur"), .88)); self._rect(cr, x, y, ww, hh, 5); cr.fill()
                texte(e.get("titre", ""), x + 5, y + 2, 8, True, (0.07, 0.07, 0.07, 1), ww - 8)
                if hh > 30: texte("%s – %s" % (a.strftime("%H:%M"), b.strftime("%H:%M")) + ((" · " + e["lieu"]) if e.get("lieu") else ""), x + 5, y + 16, 7, False, (0.1, 0.1, 0.1, .85), ww - 8)
                self.zones.append((x, y, ww, hh, e))
        # trait « maintenant »
        mtn = dt.datetime.now()
        if self.lundi <= mtn.date() < self.lundi + dt.timedelta(days=7) and H0 <= mtn.hour < H1:
            j = (mtn.date() - self.lundi).days; y = y0 + (mtn.hour + mtn.minute / 60 - H0) * PAR_HEURE
            cr.set_source_rgba(.9, .33, .29, 1); cr.set_line_width(2); cr.move_to(GAUCHE + j * larg, y); cr.line_to(GAUCHE + (j + 1) * larg, y); cr.stroke()
            cr.arc(GAUCHE + j * larg, y, 4, 0, 6.2832); cr.fill()

    @staticmethod
    def _rect(cr, x, y, w, h, r):
        r = min(r, w / 2, h / 2)
        cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -1.5708, 0); cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
        cr.arc(x + r, y + h - r, r, 1.5708, 3.1416); cr.arc(x + r, y + r, r, 3.1416, 4.7124); cr.close_path()

    def clic(self, g, n, x, y):
        for zx, zy, zw, zh, e in reversed(self.zones):
            if zx <= x <= zx + zw and zy <= y <= zy + zh:
                pop = Gtk.Popover(); pop.set_parent(self.d); r = Gdk.Rectangle(); r.x, r.y, r.width, r.height = int(x), int(y), 1, 1; pop.set_pointing_to(r)
                v = boite(True, 4, margin_top=8, margin_bottom=8, margin_start=10, margin_end=10)
                v.append(label(e.get("titre", ""), "gras", wrap=True, largeur=40))
                try:
                    a, b = dt.datetime.fromisoformat(e["debut"]), dt.datetime.fromisoformat(e["fin"])
                    v.append(label(("Toute la journée · " + a.strftime("%d/%m")) if e.get("journee") else "%s · %s – %s" % (a.strftime("%d/%m"), a.strftime("%H:%M"), b.strftime("%H:%M")), "petit", "attenue"))
                except Exception: pass
                for k in ("lieu", "notes"):
                    if e.get(k): v.append(label(e[k], "petit", wrap=True, largeur=40))
                v.append(label(e.get("source", ""), "petit", "attenue"))
                pop.set_child(v); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup(); return
        if n >= 2: S.detacher("xiii-calendrier")
