# OS XIII — la fenêtre de GUSTAVE et sa place dans le volet (Super + J) : la même page que sous Windows et sur le téléphone, conversations et réglages compris.
#   xiii-gustave fenetre [--demander "texte"] [--conversation ID]      xiii-gustave reglages [rubrique]
#   Page()     à poser dans une fenêtre GTK : attend que GUSTAVE serve sa page, puis l'affiche, et la reprend s'il redémarre
# La page est servie par « xiii-gustave serveur » (page_locale.py). S'il ne tourne pas, il est lancé ; s'il ne vient pas, ce programme la sert lui-même.
# Application développée par Matthieu Lamotte.
import os, re, sys, tempfile, time, urllib.parse
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("WebKit", "6.0")
from gi.repository import Gtk, Gdk, Gio, GLib, WebKit
from . import page_locale as L, systeme as S
from .ui import boite, label, bouton

_session = [None]
def session():
    """Garde sur ce PC ce que la page retient pour cette fenêtre (le PC choisi, par exemple)."""
    if not _session[0]:
        d = os.path.join(GLib.get_user_data_dir(), "xiii", "gustave", "fenetre"); s = _session[0] = WebKit.NetworkSession.new(d, os.path.join(GLib.get_user_cache_dir(), "xiii", "gustave-fenetre")); s.connect("download-started", _fichier)
    return _session[0]

def _fichier(_s, d):
    """Un fichier donné par la page va dans Téléchargements ; une image ouverte en grand, dans la visionneuse."""
    voir = getattr(d, "voir", False) or "/api/image" in (d.get_request().get_uri() or "")
    def ou(_d, nom):
        nom = re.sub(r"[/\\\0]", "-", nom or "gustave").strip(". ") or "gustave"; b = tempfile.mkdtemp(prefix="gustave-") if voir else GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~"); r, e = os.path.splitext(nom); n = 1; p = os.path.join(b, nom)
        while os.path.exists(p): n += 1; p = os.path.join(b, "%s (%d)%s" % (r, n, e))
        d.chemin = p; d.set_destination(p); return True
    def fini(_d):
        if not getattr(d, "chemin", ""): return
        if voir: S.detacher(["xdg-open", d.chemin])
        else: S.detacher(["notify-send", "-a", "GUSTAVE", "-i", "xiii-gustave", "Fichier enregistré", d.chemin])
    d.connect("decide-destination", ou); d.connect("finished", fini)

def vue(port, s=None):
    """Une page qui ne montre que GUSTAVE : tout autre lien s'ouvre dans le navigateur."""
    ici = "http://127.0.0.1:%d/" % port; v = WebKit.WebView(network_session=s or session(), website_policies=WebKit.WebsitePolicies(autoplay=WebKit.AutoplayPolicy.ALLOW), hexpand=True, vexpand=True)          # il répond à voix haute, même si on ne l'a appelé que par son nom
    for p in ("enable-media-stream", "javascript-can-access-clipboard"): v.get_settings().set_property(p, True)
    v.connect("permission-request", lambda _v, r: ((r.allow if (_v.get_uri() or "").startswith(ici) else r.deny)(), True)[1])
    def nouvelle(_v, a):
        u = a.get_request().get_uri() or ""
        if u.startswith(ici): v.download_uri(u)                      # le navigateur n'a pas le droit d'ouvrir cette page : l'image passe par un fichier
        elif u.startswith(("http://", "https://")): S.detacher(["xdg-open", u])
    v.connect("create", nouvelle)
    def aller(_v, d, genre):
        if genre != WebKit.PolicyDecisionType.NAVIGATION_ACTION or (d.get_navigation_action().get_request().get_uri() or "").startswith((ici, "blob:" + ici)): return False
        d.ignore(); return True
    v.connect("decide-policy", aller); return v

class Page(Gtk.Stack):
    def __init__(self, plus=""):
        super().__init__(hexpand=True, vexpand=True); self.vue = None; self.port = 0; self.plus = plus; self.debut = time.time(); self.lance = False; self.seule = None
        b = boite(True, 12, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER, margin_start=24, margin_end=24); self.dit = label("GUSTAVE démarre", "attenue", wrap=True); b.append(Gtk.Spinner(spinning=True, width_request=24, height_request=24)); b.append(self.dit); self.add_named(b, "attente")
        self.chercher(); GLib.timeout_add_seconds(5, self.suivre)
    def chercher(self):
        S.en_fond(L.port_ouvert, self.trouve); return False
    def trouve(self, p):
        p = p if isinstance(p, int) else 0
        if not p and not self.lance: self.lance = True; S.detacher(["xiii-gustave", "serveur"])
        if not p and time.time() - self.debut > 20 and not self.seule: self.seule = L.ouvrir(0, False); p = self.seule.server_port if self.seule else 0
        if p: return self.montrer(p)
        GLib.timeout_add(700, self.chercher)
    def montrer(self, p, plus=None):
        if self.vue and p != self.port: self.remove(self.vue); self.vue = None
        if not self.vue: self.vue = vue(p); self.add_named(self.vue, "page")
        self.port = p; self.vue.load_uri(L.adresse(p, self.plus if plus is None else plus)); self.plus = ""; self.set_visible_child_name("page"); self.vue.grab_focus()
    def aller(self, plus):
        """Une conversation, une rubrique des réglages, une demande : tout de suite, ou dès que la page est là."""
        if self.vue: self.montrer(self.port, plus)
        else: self.plus = plus
    def suivre(self):
        """GUSTAVE a redémarré sur un autre port : la page le suit."""
        def vu(p):
            if isinstance(p, int) and p and self.vue and p != self.port: self.seule = None; self.montrer(p, "")
        if self.vue: S.en_fond(L.port_ouvert, vu)
        return self.get_root() is not None or time.time() - self.debut < 60

def suite(question="", conversation="", reglages=None):
    if question: return "&d=" + urllib.parse.quote(question[:4000])
    if reglages is not None: return "#reglages" + ("." + reglages if re.fullmatch(r"[a-z0-9]+", reglages) else "")
    return "#" + conversation if re.fullmatch(r"[\w-]{4,60}", conversation or "") else ""

class Fenetre(Gtk.Application):
    def __init__(self): super().__init__(application_id="fr.xiii.Gustave", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE); self.page = None
    def do_command_line(self, cl):
        a = cl.get_arguments()[1:]; v = {o: a[a.index(o) + 1] for o in ("--demander", "--conversation") if o in a[:-1]}; r = (a[1] if len(a) > 1 else "") if a[:1] == ["reglages"] else None
        plus = suite(v.get("--demander", ""), v.get("--conversation", ""), r); w = self.get_active_window()
        if not w:
            from . import appli
            appli.preparer(""); w = Gtk.ApplicationWindow(application=self, title="GUSTAVE", default_width=1100, default_height=780); self.page = Page(plus); w.set_child(self.page)
        elif plus: self.page.aller(plus)
        w.present(); return 0

def main(a): os.environ.pop("LD_PRELOAD", None); sys.exit(Fenetre().run(["xiii-gustave"] + a))
