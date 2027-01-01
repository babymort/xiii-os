# OS XIII — petits composants GTK4 partagés (bureau et Paramètres).
# Application développée par Matthieu Lamotte.
import os, re, unicodedata
from gi.repository import Gtk, Gdk, GLib, Pango
from . import theme, i18n
i18n.installer()          # interface en anglais si la langue d'affichage est l'anglais


def _chrono():
    """XIII_CHRONO=fichier : temps entre le lancement du processus et la 1re fenêtre affichée (vérification ZZ, Diagnostic)."""
    import os, sys
    f = os.environ.get("XIII_CHRONO")
    if not f: return
    orig = Gtk.Window.present
    def present(self, *a):
        if not getattr(present, "fait", False):
            present.fait = True
            try:
                debut = int(open("/proc/self/stat").read().rsplit(")", 1)[1].split()[19]) / os.sysconf("SC_CLK_TCK")
                ecoule = float(open("/proc/uptime").read().split()[0]) - debut
                GLib.idle_add(lambda: (open(f, "a").write("%.2f %s\n" % (float(open("/proc/uptime").read().split()[0]) - debut, os.environ.get("XIII_CHRONO_NOM") or " ".join(sys.argv[1:]) or sys.argv[0])), False)[1])
            except Exception: pass
        return orig(self, *a)
    Gtk.Window.present = present
_chrono()

PICTO = {"⚠": "#e8a33d", "✓": "#3fb950", "✅": "#3fb950", "✗": "#e5534b", "●": "#e5534b"}
ACC = {"c": "#f0b378", "t": "#eee9e3", "d": "#9b938a", "e": "#111113"}

def couleurs(cfg):
    p = theme.palette(cfg)
    ACC.update(c=p["accent_texte"], t=p["texte"], d=p["attenue"], e=p.get("sur_encre") or theme.sur_accent(p["accent"]))
    s = Gtk.Settings.get_default()                                # champs et boutons de base GTK : en clair ou en nuit avec le thème, sans attendre la prochaine session
    if s and s.get_property("gtk-application-prefer-dark-theme") == p["clair"]: s.set_property("gtk-application-prefer-dark-theme", not p["clair"])

def ico(nom, taille=18, role="t"):
    """Icône Lucide teintée : role c=accent, t=texte, d=atténué, e=sur un bouton plein, ou couleur #hex."""
    im = theme.image(nom, taille, ACC.get(role, role))
    im.set_halign(Gtk.Align.CENTER); im.set_valign(Gtk.Align.CENTER)
    return im

_vign = {}
def vignette(chemin, l, h, couvrir=True, echelle=2):
    """Gtk.Picture d'une image réduite (évite les tailles naturelles géantes)."""
    from gi.repository import GdkPixbuf
    cle = (chemin, l, h, echelle)
    tex = _vign.get(cle)
    if tex is None:
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(chemin, l * echelle, h * echelle, True)
            tex = Gdk.Texture.new_for_pixbuf(pb)
        except Exception:
            tex = None
        _vign[cle] = tex
    p = Gtk.Picture.new_for_paintable(tex) if tex else Gtk.Picture()
    p.set_content_fit(Gtk.ContentFit.COVER if couvrir else Gtk.ContentFit.CONTAIN)
    p.set_size_request(l, h); p.set_can_shrink(True)
    return p

# classes de titres (ex-Astoria, sans accents) : Space Grotesk a tous les accents, plus rien à retirer
ASTORIA = set()
_ANCIEN_ASTORIA = {"hero-grand", "page-titre", "panneau-titre", "nav-titre", "titre-astoria", "haut-logo", "filigrane", "fil-txt", "grand-titre", "v-titre", "surimp-titre-astoria"}

def sans_accents_astoria(s):
    s = (s or "").replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae").replace("Æ", "AE")
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"))

def _astoria(l, _p=None):
    t = l.get_label(); s = sans_accents_astoria(t)
    if s != t: l.set_label(s)

def label(txt, *classes, xalign=0, wrap=False, ellipsize=False, markup=False, largeur=None, **kw):
    l = Gtk.Label(xalign=xalign, **kw)
    if ASTORIA & set(classes) and not markup: txt = sans_accents_astoria(txt)
    if not markup and isinstance(txt, str) and txt[:1] in PICTO:          # ⚠ ✓ ✗ ● en couleur (alerte, validé, erreur, actif)
        from . import i18n
        txt = i18n.tr(txt); txt = '<span foreground="%s" weight="bold">%s</span>%s' % (PICTO[txt[:1]], txt[:1], GLib.markup_escape_text(txt[1:])) if txt[:1] in PICTO else GLib.markup_escape_text(txt)
        markup = True
    l.set_markup(txt) if markup else l.set_text(txt)
    for c in classes: l.add_css_class(c)
    if ASTORIA & set(classes) and not markup: l.connect("notify::label", _astoria)
    if wrap: l.set_wrap(True); l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    if ellipsize: l.set_ellipsize(Pango.EllipsizeMode.END)
    if largeur: l.set_max_width_chars(largeur)
    return l

def boite(vertical=False, esp=0, *classes, **kw):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=esp, **kw)
    for c in classes: b.add_css_class(c)
    return b

def bouton(texte=None, icone=None, *classes, rappel=None, taille=16, role="t", tip=None):
    b = Gtk.Button()
    if "pilule" in classes and role == "t": role = "e"         # bouton plein : icône de la couleur de son texte, sinon elle disparaît
    for c in classes: b.add_css_class(c)
    if icone and texte:
        bx = boite(False, 8); bx.append(ico(icone, taille, role)); bx.append(label(texte)); b.set_child(bx)
    elif icone:
        b.set_child(ico(icone, taille, role))
    else:
        b.set_label(texte or "")
    if rappel: b.connect("clicked", lambda *_: rappel())
    if tip:
        b.set_tooltip_text(tip)
        if not texte: b.update_property([Gtk.AccessibleProperty.LABEL], [tip])     # bouton icône : nom lu par le lecteur d'écran
    return b

def clic_droit(widget, rappel):
    g = Gtk.GestureClick(button=3)
    g.connect("pressed", lambda g, n, x, y: rappel())
    widget.add_controller(g)
    return g

def clic_droit_w(widget, rappel):
    """Clic droit dont le rappel reçoit le widget (rappel(w)) : à préférer à une fonction qui cite le widget lui-même,
    car un widget retenu par son propre gestionnaire n'est jamais libéré (fuite de mémoire à chaque reconstruction)."""
    g = Gtk.GestureClick(button=3)
    g.connect("pressed", lambda g, n, x, y: rappel(g.get_widget()))
    widget.add_controller(g)
    return g

def survol_revele(widget, rv):
    """Révèle rv au survol de widget, sans que le gestionnaire retienne le widget (pas de fuite)."""
    widget._rv = rv
    m = Gtk.EventControllerMotion()
    m.connect("enter", lambda c, *_: c.get_widget()._rv.set_reveal_child(True))
    m.connect("leave", lambda c, *_: c.get_widget()._rv.set_reveal_child(False))
    widget.add_controller(m)
    return m

def clic_milieu(widget, rappel):
    g = Gtk.GestureClick(button=2)
    g.connect("pressed", lambda g, n, x, y: rappel())
    widget.add_controller(g)

def vider(b):
    c = b.get_first_child()
    while c:
        n = c.get_next_sibling(); b.remove(c); c = n

def interrupteur(actif, rappel):
    s = Gtk.Switch(active=bool(actif), valign=Gtk.Align.CENTER)
    s._bloque = False
    def chg(sw, _p):
        if not sw._bloque: rappel(sw.get_active())
    s.connect("notify::active", chg)
    def poser(v):
        s._bloque = True; s.set_active(bool(v)); s._bloque = False
    s.poser = poser
    return s

def curseur(val, rappel, mini=0, maxi=100, pas=1, delai=60):
    """Gtk.Scale avec rappel « anti-rebond » (n'inonde pas pactl)."""
    s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, mini, maxi, pas)
    s.set_draw_value(False); s.set_hexpand(True); s.set_value(val)
    s._bloque = False; s._src = 0
    def chg(sc):
        if sc._bloque: return
        if sc._src: GLib.source_remove(sc._src)
        def go():
            sc._src = 0; rappel(sc.get_value()); return False
        sc._src = GLib.timeout_add(delai, go)
    s.connect("value-changed", chg)
    def poser(v):
        s._bloque = True; s.set_value(v); s._bloque = False
    s.poser = poser
    return s

def popover_ouvert(fenetre):
    """Un menu contextuel (Gtk.Popover) est-il ouvert dans cette fenêtre ?"""
    pile = [fenetre.get_child()] if fenetre.get_child() else []
    while pile:
        w = pile.pop()
        if isinstance(w, Gtk.Popover) and w.get_visible(): return True
        c = w.get_first_child()
        while c: pile.append(c); c = c.get_next_sibling()
    return False

def popover_menu(parent, items):
    """items = [(icone, texte, rappel) | (icone, texte, [sous-menu]) | None (séparateur)]"""
    pop = Gtk.Popover(has_arrow=False)
    pop.set_parent(parent)
    bx = boite(True, 2, margin_top=4, margin_bottom=4, margin_start=4, margin_end=4)
    def remplir(L, titre=None):
        vider(bx); premier = None
        for it in ([("chevron-left", titre, None), None] if titre else []) + L:
            if it is None:
                bx.append(Gtk.Separator(margin_top=4, margin_bottom=4)); continue
            icone, texte, rap = it
            b = bouton(texte, icone, "ligne", "plat", taille=15); premier = premier or b
            if rap is None: b.update_property([Gtk.AccessibleProperty.LABEL], ["Retour au menu"])
            if isinstance(rap, list): b.get_child().append(ico("chevron-right", 13, "d")); b.get_child().get_last_child().set_hexpand(True); b.get_child().get_last_child().set_halign(Gtk.Align.END)
            b.connect("clicked", lambda _b, r=rap, t=texte: GLib.idle_add(lambda: (remplir(items) if r is None else remplir(r, t), False)[1]) if r is None or isinstance(r, list) else (pop.popdown(), r()))
            bx.append(b)
        if L is not items or titre is None and pop.get_visible(): premier.grab_focus()
    remplir(items)
    pop.set_child(bx)
    pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1]))
    pop.popup()
    return pop

def grouper(items, groupes):
    """Raccourcit un menu : groupes = [(icone, nom, (débuts de libellé))]. Chaque groupe prend la place de son premier élément ;
    un groupe d'un seul élément reste une ligne ordinaire."""
    def de(it): return next((g for g in groupes if it and it[1].startswith(g[2])), None)
    R = []; faits = set()
    for it in items:
        g = de(it)
        if g is None: R.append(it)
        elif g[1] not in faits:
            faits.add(g[1]); L = [x for x in items if de(x) is g]; R.append(L[0] if len(L) == 1 else (g[0], g[1], L))
    return [x for i, x in enumerate(R) if x is not None or 0 < i < len(R) - 1 and R[i - 1] is not None]

def etat_vide(icone, titre, aide=None, action=None):
    """Écran sans contenu : une icône dans un rond, ce qui manque, comment le remplir. action = (texte, icône, rappel)."""
    v = boite(True, 8, margin_top=36, margin_bottom=36, margin_start=20, margin_end=20, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
    r = boite(False, 0, "etat-vide", halign=Gtk.Align.CENTER, margin_bottom=4); i = ico(icone, 26, "d"); i.set_hexpand(True); r.append(i); v.append(r)
    v.append(label(titre, "gras", xalign=.5, wrap=True, justify=Gtk.Justification.CENTER))
    if aide: v.append(label(aide, "attenue", xalign=.5, wrap=True, largeur=44, justify=Gtk.Justification.CENTER))
    if action: b = bouton(action[0], action[1], "fantome", rappel=action[2]); b.set_halign(Gtk.Align.CENTER); b.set_margin_top(6); v.append(b)
    return v

def defilant(enfant, hauteur_max=None, h=False):
    sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC if h else Gtk.PolicyType.NEVER)
    if hauteur_max:
        sc.set_max_content_height(hauteur_max); sc.set_propagate_natural_height(True)
    sc.set_child(enfant)
    return sc

def gicon_image(gicon, taille):
    im = Gtk.Image.new_from_gicon(gicon) if gicon else Gtk.Image.new_from_icon_name("application-x-executable")
    im.set_pixel_size(taille); im.set_halign(Gtk.Align.CENTER); im.set_valign(Gtk.Align.CENTER)
    return im

def icone_wifi(signal):
    return "wifi" if signal >= 70 else "wifi-high" if signal >= 50 else "wifi-low" if signal >= 25 else "wifi-zero"

def icone_volume(v, muet):
    return "volume-x" if muet or v == 0 else "volume-2" if v >= 60 else "volume-1" if v >= 25 else "volume"

def icone_batterie(b):
    if not b: return "plug"
    if b["charge"]: return "battery-charging"
    return "battery-full" if b["pct"] >= 70 else "battery-medium" if b["pct"] >= 35 else "battery-low" if b["pct"] >= 12 else "battery-warning"

def calculer(texte):
    """« 12 x 3,5 » → « 42 », ou None si ce n'est pas un calcul. Pas de puissances : « 9**9**9 » figerait le bureau."""
    e = texte.strip().lstrip("=").replace(",", ".").replace("x", "*").replace("÷", "/")
    if len(e) > 80 or "**" in e or not re.fullmatch(r"[0-9.+\-*/() %]+", e) or not re.search(r"[+\-*/%]", e) or not re.search(r"\d", e): return None
    try: return ("%.10g" % eval(e, {"__builtins__": {}}, {})).replace(".", ",")
    except Exception: return None

def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def glisser_deposer(b, cle, deposer):
    """Widget déplaçable (glisser) et cible de dépôt : deposer(cle_source) quand un autre élément est lâché dessus."""
    src = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
    src.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(cle))
    src.connect("drag-begin", lambda s_, d_: s_.set_icon(Gtk.WidgetPaintable.new(s_.get_widget()), s_.get_widget().get_width() // 2, s_.get_widget().get_height() // 2))
    b.add_controller(src)
    dt = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)
    dt.connect("drop", lambda t, v, x, y: (GLib.idle_add(lambda: (deposer(v), False)[1]), True)[1] if v != cle else False)
    b.add_controller(dt)

if os.environ.get("XIII_LISIBLE"):                              # vérification ZZ : textes et icônes confondus avec leur fond
    from . import lisible; lisible.surveiller()

# ---------------------------------------------------------------- une ligne de réglage : pictogramme, titre, explication, commande à droite
def groupe_titre(t):
    return label(t, "groupe-titre")

def reglage(icone, titre, sous=None, droite=None, clic=None, gicon=None):
    bx = boite(False, 16)
    if gicon is not None: bx.append(gicon_image(gicon, 26))
    elif icone: bx.append(ico(icone, 20, "c"))
    v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
    v.append(label(titre, "reglage-titre", wrap=True))
    if sous: v.append(label(sous, "reglage-sous", wrap=True))
    bx.append(v)
    if droite is not None:
        droite.set_valign(Gtk.Align.CENTER); bx.append(droite)
    if clic:
        bx.append(ico("chevron-right", 16, "d"))
        b = Gtk.Button(); b.add_css_class("reglage"); b.set_child(bx); b.connect("clicked", lambda *_: clic()); return b
    bx.add_css_class("reglage")
    return bx
