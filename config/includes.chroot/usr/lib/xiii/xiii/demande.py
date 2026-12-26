# OS XIII — « Demander à GUSTAVE » (I4) : le même panneau dans toutes les applis. Une zone pour dire ce qu'on veut, des demandes toutes prêtes,
# la réponse qui s'écrit, puis Accepter ou Refuser. Rien ne change avant l'accord. La réponse se corrige sur place. Ce qui réfléchit est dans aide.py.
# Application développée par Matthieu Lamotte.
from gi.repository import Gtk, Gdk, GLib, Gio
from . import aide, systeme as S
from .ui import *

CSS = """
.dg { border-radius: 16px; border: 1px solid alpha(currentColor, .14); padding: 12px; background: @view_bg_color; }
.dg-idee { border-radius: 999px; padding: 4px 12px; border: 1px solid alpha(currentColor, .16); background: transparent; min-height: 28px; }
.dg-idee:hover { background: alpha(currentColor, .06); }
.dg-texte { border-radius: 12px; background: alpha(currentColor, .05); }
.dg-texte textview, .dg-texte textview text { background: transparent; }
.dg-doute { padding: 8px 10px; border-radius: 10px; background: alpha(#e0a34a, .16); }
"""
_pose = [False]
def _css():
    if _pose[0]: return
    _pose[0] = True; c = Gtk.CssProvider(); c.load_from_string(CSS); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), c, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

def logo(taille=18): return gicon_image(Gio.ThemedIcon.new("xiii-gustave"), taille)
def bouton_gustave(rappel, texte="GUSTAVE", tip="Demander à GUSTAVE", *classes):
    """Le bouton qui ouvre le panneau, le même partout."""
    b = Gtk.Button(); [b.add_css_class(c) for c in classes or ("plat",)]; h = boite(False, 6); h.append(logo(16)); texte and h.append(label(texte)); b.set_child(h); b.set_tooltip_text(tip)
    b.update_property([Gtk.AccessibleProperty.LABEL], [tip]); b.connect("clicked", lambda *_: rappel()); return b

class Demande(Gtk.Box):
    """travail(consigne, mode, suivre, arret) → texte, appelé hors de l'écran.
    actions : [(id, nom, consigne, mode)] ; accepter(texte, mode) reçoit la réponse, corrigée ou non. source() : le texte de départ, pour signaler les chiffres qui n'en viennent pas.
    verifier(texte, consigne, mode) : une phrase de plus à relire, propre à l'appli. libelles : {mode: texte du bouton d'accord} ; second : {mode: (texte, autre mode)}, une autre façon d'accepter. fermer : appelé quand le panneau n'a plus rien à dire."""
    def __init__(self, travail, accepter, actions=(), source=None, invite="Dites ce que vous voulez", libelles=None, fermer=None, mode="remplacer", titre="Demander à GUSTAVE", hauteur=220, second=None, verifier=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10); _css(); self.add_css_class("dg")
        self.travail, self.accepter, self.source, self.fermer, self.mode_libre = travail, accepter, source or (lambda: ""), fermer, mode
        self.libelles = dict({"remplacer": "Remplacer", "ajouter": "Ajouter", "lire": "Copier"}, **(libelles or {})); self.second = second or {}; self.verifier = verifier; self.arret = None; self.n = 0; self.dernier = None
        t = boite(False, 8); t.append(logo()); t.append(label(titre, "gras", hexpand=True)); t.append(label("Reste sur ce PC", "petit", "attenue"))
        if fermer: t.append(bouton(None, "x", "plat", tip="Fermer", taille=14, rappel=self.quitter))
        self.append(t)
        r = boite(False, 8); self.e = Gtk.Entry(placeholder_text=invite, hexpand=True); self.e.update_property([Gtk.AccessibleProperty.LABEL], [titre + " : " + invite]); self.e.connect("activate", lambda *_: self.libre()); r.append(self.e)
        self.b_ok = bouton("Demander", None, "fantome", rappel=self.libre); r.append(self.b_ok); self.append(r)
        self.idees = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=6, min_children_per_line=1, column_spacing=6, row_spacing=6, homogeneous=False)
        for a in actions:
            b = bouton(a[1], None, "dg-idee", rappel=lambda a=a: self.lancer(a[2], a[3])); self.idees.append(b); b.get_parent().set_focusable(False)
        if actions: self.append(self.idees)
        self.zone = boite(True, 8, visible=False); self.append(self.zone)
        h = boite(False, 8); self.roue = Gtk.Spinner(); h.append(self.roue); self.etat = label("", "petit", "attenue", hexpand=True, wrap=True); h.append(self.etat); self.b_stop = bouton("Arrêter", "square", "plat", taille=12, rappel=self.arreter); h.append(self.b_stop); self.zone.append(h)
        self.tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=10, bottom_margin=10, left_margin=12, right_margin=12); self.tv.update_property([Gtk.AccessibleProperty.LABEL], ["Réponse de GUSTAVE, modifiable"]); self.buf = self.tv.get_buffer()
        self.sc = defilant(self.tv, hauteur); self.sc.add_css_class("dg-texte"); self.sc.set_min_content_height(64); self.zone.append(self.sc)
        self.doute = label("", "petit", "dg-doute", wrap=True, visible=False); self.zone.append(self.doute)
        self.gestes = boite(False, 8); self.b_oui = bouton("", None, "pilule", rappel=self.oui); self.b_autre = bouton("", None, "fantome", rappel=lambda: self.oui(self.second[self.mode][1])); self.b_non = bouton("Refuser", None, "fantome", rappel=self.non); self.b_re = bouton("Refaire", "rotate-ccw", "plat", taille=14, rappel=self.refaire)
        for b in (self.b_oui, self.b_autre, self.b_non, self.b_re): self.gestes.append(b)
        self.zone.append(self.gestes); k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.add_controller(k)
        self.connect("unmap", lambda *_: self.arreter())             # l'appli passe à autre chose : le moteur n'écrit pas pour personne

    def texte(self): return self.buf.get_text(self.buf.get_start_iter(), self.buf.get_end_iter(), False)
    def libre(self):
        t = self.e.get_text().strip()
        if t: self.lancer(t, self.mode_libre)
        else: self.e.grab_focus()
    def refaire(self): self.dernier and self.lancer(*self.dernier)
    def lancer(self, consigne, mode):
        """Une demande à la fois : la précédente s'arrête."""
        self.arreter(); from .cerveau import Arret
        a = self.arret = Arret(); self.n += 1; n = self.n; self.dernier = (consigne, mode); self.mode = mode; self.depart = self.source(); self.buf.set_text(""); self.dit("GUSTAVE lit…", True)
        ici = lambda f: GLib.idle_add(lambda: (f() if n == self.n else None, False)[1])
        def suivre(t): ici(lambda: (self.etat.set_text("GUSTAVE écrit…"), self.idees.set_visible(False), self.sc.set_visible(True), self.buf.set_text(t)))
        def fini(r):
            if n != self.n: return
            coupe = a.is_set(); self.arret = None
            if isinstance(r, Exception): self.dit(str(r) if isinstance(r, aide.Pas) else "GUSTAVE ne répond pas : %s." % str(r)[:120], False, erreur=True); self.e.grab_focus(); return
            t = r or self.texte(); self.buf.set_text(t); self.dit("Arrêté avant la fin. Relisez avant d'accepter." if coupe and t else "Arrêté." if coupe else "", False)
            if t and mode == "remplacer" and t.strip() == self.depart.strip(): self.etat.set_text("Rien à changer."); self.gestes.set_visible(False); return
            # le bouton prend le clavier après la mise en page : la fenêtre défile jusqu'à lui
            # un document n'est lu qu'après le départ : la source est redemandée si elle était vide
            d = aide.a_verifier((self.depart or self.source()) + " " + consigne, t, mode, consigne in aide.FIDELES); d = " ".join(x for x in (self.verifier(t, consigne, mode) if self.verifier else "", d) if x); self.doute.set_text(d); self.doute.set_visible(bool(d)); t and GLib.timeout_add(60, lambda: (self.b_oui.get_mapped() and self.b_oui.grab_focus(), False)[1])
        S.en_fond(lambda: self.travail(consigne, mode, suivre, a), fini)
    def dit(self, t, occupe, erreur=False):
        """L'état du panneau : ce qui se passe, et les boutons qui vont avec."""
        self.zone.set_visible(True); self.etat.set_text(t); self.etat.set_visible(bool(t)); self.roue.set_visible(occupe); self.roue.set_spinning(occupe); self.b_stop.set_visible(occupe); self.b_ok.set_sensitive(not occupe); self.idees.set_sensitive(not occupe)
        p = bool(self.texte().strip()); self.sc.set_visible(p); self.idees.set_visible(not occupe and not p); self.gestes.set_visible(not occupe); self.b_oui.set_visible(p and not erreur); self.b_non.set_visible(p); s = self.second.get(getattr(self, "mode", "")); self.b_autre.set_visible(bool(p and s and not erreur)); s and self.b_autre.set_label(s[0]); self.b_oui.set_label(self.libelles.get(getattr(self, "mode", ""), "Accepter")); self.doute.set_visible(False)
    def arreter(self):
        if self.arret: self.arret.arreter()
    def oui(self, mode=None):
        t = self.texte().strip()
        if not t: return
        if (mode or self.mode) == "lire": self.get_clipboard().set_text(t); self.dit("Copié.", False); self.gestes.set_visible(False); return
        self.accepter(t, mode or self.mode); self.vide(); self.fermer and self.fermer()
    def non(self): self.vide(); self.e.grab_focus()
    def vide(self): self.arreter(); self.n += 1; self.arret = None; self.buf.set_text(""); self.e.set_text(""); self.zone.set_visible(False); self.b_ok.set_sensitive(True); self.idees.set_sensitive(True); self.idees.set_visible(True)
    def quitter(self): self.vide(); self.fermer and self.fermer()
    def touche(self, _c, kv, _k, st):
        if kv == Gdk.KEY_Escape: self.arreter() if self.arret else self.quitter(); return True
        if kv == Gdk.KEY_Return and st & Gdk.ModifierType.CONTROL_MASK and self.b_oui.get_visible() and not self.arret: self.oui(); return True
        return False

def panneau(p, enfant):
    """Un panneau replié qui s'ouvre et se referme ; rend le Revealer."""
    r = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_UP, transition_duration=180, child=enfant); r.set_visible(False)
    r.connect("notify::child-revealed", lambda w, _p: w.get_child_revealed() or w.set_visible(False)); p.append(r); return r
def ouvrir(r, oui=True):
    if oui: r.set_visible(True); r.get_child().e.grab_focus()
    r.set_reveal_child(oui)

def fenetre(parent, titre, enfant, l=640, h=560):
    w = Gtk.Window(transient_for=parent, modal=False, title=titre, default_width=l, default_height=h); w.set_child(enfant); w.present(); return w
