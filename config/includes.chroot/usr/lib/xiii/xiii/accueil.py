# OS XIII — écran de connexion (greeter LightDM), façon Windows 11 / macOS : grande horloge sur le fond d'écran du compte,
# choix du compte, puis connexion au choix par mot de passe, empreinte ou visage (le mot de passe reste toujours possible).
# La vérification biométrique est faite par PAM (/usr/local/lib/xiii/connexion-biometrie) selon la méthode choisie ici ;
# l'écran ne fait que transmettre le choix (fichier xiii-methode dans le dossier de LightDM) et afficher les messages.
# Éteindre, redémarrer, mettre en veille. Les fonds et photos des comptes sont publiés par la session dans /var/lib/xiii/connexion.
#   XIII_DEMO=1 xiii-accueil    aperçu sans LightDM (comptes fictifs, mot de passe « xiii »)
# Application développée par Matthieu Lamotte.
import os, sys, json, time, datetime
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf

DEMO = os.environ.get("XIII_DEMO") == "1"
VERROU = os.environ.get("XIII_VERROU") == "1"      # même écran, pour verrouiller la session (Super + L, xiii-verrou)
MAISON = os.environ.get("XDG_RUNTIME_DIR", "/tmp") if VERROU else (os.path.expanduser("~") if not DEMO else "/tmp/xiii-accueil-demo")
METHODE = os.path.join(MAISON, "xiii-methode")              # lu par PAM (connexion-biometrie)
RESULTAT = os.path.join(MAISON, "xiii-resultat")            # écrit par PAM : raison d'un échec biométrique
MEMOIRE = os.path.join(MAISON, "xiii-accueil.json")         # dernier compte, méthode préférée de chacun
PUBLIC = "/var/lib/xiii/connexion"
FOND = "/usr/share/xiii/wallpapers/xiii-connexion.png"
SESSION = "xiii"
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
METHODES = [("motdepasse", "key-round", "Mot de passe"), ("empreinte", "fingerprint", "Empreinte"), ("visage", "scan-face", "Visage")]

CSS = """
window.accueil { background: #0d0c0b; }
.voile { background: alpha(black, .38); }
.heure { font-family: "IBM Plex Sans"; font-size: 96px; font-weight: 200; color: white; text-shadow: 0 2px 12px alpha(black, .5); }
.heure-epure { font-size: 128px; font-weight: 200; letter-spacing: -3px; text-shadow: 0 2px 24px alpha(black, .25); }
.carte-epure entry.mdp { min-width: 230px; min-height: 36px; border-radius: 999px; background: alpha(white, .20); border: none; }
.carte-epure button.rond { min-width: 36px; min-height: 36px; background: alpha(white, .20); }
.carte-epure button.methode:checked { background: alpha(white, .36); color: white; }
.carte-epure .nom { font-size: 20px; }
.avatar-moyen { border-radius: 999px; background: alpha(white, .85); color: #111113; font-size: 40px; font-weight: 600; min-width: 92px; min-height: 92px; }
.heure-onze { font-size: 120px; font-weight: 600; } .heure-mac { font-size: 112px; font-weight: 300; letter-spacing: -2px; }
.heure-studio { font-family: "IBM Plex Mono", monospace; font-size: 104px; font-weight: 300; color: #f0b378; }
.carte-centre { background: alpha(black, .42); border-radius: 18px; padding: 34px 40px; border: 1px solid alpha(white, .10); }
.panneau-droit { background: alpha(#101010, .86); padding: 60px 48px; }
.heure-regie { font-family: "IBM Plex Mono", monospace; font-size: 88px; font-weight: 500; }
.carte-studio, .carte-mac { background: alpha(black, .35); border-radius: 26px; padding: 30px 36px; border: 1px solid alpha(white, .12); }
.widget { background: alpha(black, .32); border-radius: 12px; padding: 10px 16px; border: 1px solid alpha(white, .10); }
.widget-titre { color: white; font-weight: 600; font-size: 15px; } .widget-sous { color: alpha(white, .75); font-size: 13px; }
.date { font-size: 22px; color: alpha(white, .9); text-shadow: 0 1px 6px alpha(black, .6); }
.nom { font-size: 26px; font-weight: 600; color: white; text-shadow: 0 1px 6px alpha(black, .6); }
.message { color: alpha(white, .92); font-size: 14px; } .message.erreur { color: #ffb4a8; }
.avatar-grand { border-radius: 999px; background: alpha(#f0b378, .9); color: #1c1a18; font-size: 58px; font-weight: 700; min-width: 132px; min-height: 132px; }
.avatar-petit { border-radius: 999px; background: alpha(#f0b378, .85); color: #1c1a18; font-weight: 700; min-width: 40px; min-height: 40px; }
entry.mdp { min-width: 300px; min-height: 40px; border-radius: 12px; background: alpha(white, .16); color: white; border: 1px solid alpha(white, .25); font-size: 15px; }
button.methode { border-radius: 99px; padding: 6px 14px; background: alpha(white, .10); color: white; border: 1px solid alpha(white, .18); }
button.methode:checked { background: alpha(#f0b378, .92); color: #1c1a18; }
button.compte { border-radius: 12px; padding: 6px 12px 6px 6px; background: alpha(black, .25); color: white; }
button.compte:hover, button.compte.choisi { background: alpha(white, .18); }
button.rond { border-radius: 999px; min-width: 42px; min-height: 42px; background: alpha(white, .14); color: white; }
button.rond:hover { background: alpha(white, .26); }
"""


# ------------------------------------------------------------------ comptes (LightDM ou aperçu)
class CompteDemo:
    def __init__(self, n, d): self.n, self.d = n, d
    def get_name(self): return self.n
    def get_display_name(self): return self.d
    def get_image(self): return None
    def get_background(self): return None
    def get_logged_in(self): return False


class GreeterDemo:
    """Imite LightDM.Greeter pour les tests : mot de passe « xiii », visage refusé, empreinte acceptée."""
    def __init__(self): self.rappels = {}; self.u = None; self.ok = False
    def connect(self, sig, f): self.rappels[sig] = f
    def connect_to_daemon_sync(self): return True
    def authenticate(self, u):
        self.u = u; m = open(METHODE).read().strip() if os.path.exists(METHODE) else "motdepasse"
        def suite():
            if m == "empreinte":
                self.ok = True; self.rappels["authentication-complete"](self); return False
            if m == "visage": open(RESULTAT, "w").write("Visage non reconnu")
            self.rappels["show-prompt"](self, "Mot de passe :", 1); return False
        GLib.timeout_add(1500 if m != "motdepasse" else 50, suite)
    def respond(self, t):
        self.ok = t == "xiii"; GLib.timeout_add(300, lambda: (self.rappels["authentication-complete"](self), False)[1])
    def get_is_authenticated(self): return self.ok
    def get_in_authentication(self): return self.u is not None
    def cancel_authentication(self): self.u = None
    def start_session_sync(self, s): print("SESSION", self.u, s); sys.stdout.flush(); return True


class CompteLocal:
    """Le compte de la session (écran verrouillé)."""
    def __init__(self):
        import pwd; p = pwd.getpwuid(os.getuid()); self.n, self.d = p.pw_name, (p.pw_gecos.split(",")[0] or p.pw_name)
    def get_name(self): return self.n
    def get_display_name(self): return self.d
    def get_image(self): return os.path.expanduser("~/.face") if os.path.exists(os.path.expanduser("~/.face")) else None
    def get_background(self): return None
    def get_logged_in(self): return True


class GreeterVerrou(GreeterDemo):
    """Imite LightDM.Greeter pour l'écran verrouillé : PAM « swaylock » (mot de passe ; visage / empreinte si la pile PAM les prévoit)."""
    def authenticate(self, u):
        self.u = u; GLib.timeout_add(30, lambda: (self.rappels["show-prompt"](self, "Mot de passe :", 1), False)[1])
    def respond(self, t):
        import threading
        from .verrou import verifier
        def f():
            self.ok = verifier(t); GLib.idle_add(lambda: (self.rappels["authentication-complete"](self), False)[1])
        threading.Thread(target=f, daemon=True).start()
    def start_session_sync(self, s): return True


def reglages_ecran(nom):
    """Modèle et widgets choisis par le compte (publiés par sa session) ; XIII_ACCUEIL_ECRAN force un fichier (aperçu)."""
    d = {"modele": "xiii", "widgets": ["meteo", "batterie"], "message": "", "secondes": False, "fond": "compte"}
    for f in (os.environ.get("XIII_ACCUEIL_ECRAN"), os.path.join(PUBLIC, nom, "ecran.json")):
        if f and os.path.isfile(f):
            try: d.update(json.load(open(f))); break
            except Exception: pass
    return d


def batterie():
    import glob
    for b in glob.glob("/sys/class/power_supply/BAT*"):
        try: return int(open(b + "/capacity").read()), open(b + "/status").read().strip() in ("Charging", "Full")
        except Exception: pass
    return (76, False) if DEMO else None


def ip_locale():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError: return ""
    finally: s.close()


def comptes():
    if VERROU: return [CompteLocal()]
    if DEMO: return [CompteDemo("matthieu", "Matthieu Lamotte"), CompteDemo("invite", "Invité"), CompteDemo("regie", "Régie Studio B")]
    from gi.repository import LightDM
    return list(LightDM.UserList.get_instance().get_users())


def diapos(u):
    d = os.path.join(PUBLIC, u.get_name())
    try: return sorted(os.path.join(d, f) for f in os.listdir(d) if f.startswith("diapo-"))
    except OSError: return []


def image_compte(u, quoi):
    """Photo ou fond publiés par la session (/var/lib/xiii/connexion/<compte>/), sinon ceux d'AccountsService."""
    for f in (os.path.join(PUBLIC, u.get_name(), quoi), (u.get_image() if quoi == "photo" else u.get_background())):
        if f and os.path.isfile(f) and os.access(f, os.R_OK): return f
    return None


def icone(nom, taille=16, couleur="#ffffff"):
    f = "/usr/share/xiii/lucide/%s.svg" % nom
    try:
        svg = open(f).read().replace('stroke="currentColor"', 'stroke="%s"' % couleur)
        im = Gtk.Image.new_from_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(svg.encode()))); im.set_pixel_size(taille); return im
    except Exception:
        return Gtk.Image.new_from_icon_name("dialog-password-symbolic")


# ------------------------------------------------------------------ écran
class Accueil(Gtk.Application):
    def __init__(self): super().__init__(application_id="fr.xiii.accueil"); self.u = None; self.methode = "motdepasse"

    def do_activate(self):
        if DEMO: os.makedirs(MAISON, exist_ok=True)
        try: self.mem = json.load(open(MEMOIRE))
        except Exception: self.mem = {}
        prov = Gtk.CssProvider(); prov.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov, 900)
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
        if VERROU:
            self.g = GreeterVerrou()
        elif DEMO:
            self.g = GreeterDemo()
        else:
            gi.require_version("LightDM", "1"); from gi.repository import LightDM
            self.g = LightDM.Greeter()
        self.g.connect("show-prompt", self.prompt); self.g.connect("show-message", self.message_pam); self.g.connect("authentication-complete", self.fin_auth)
        self.g.connect_to_daemon_sync()
        self.L = comptes()
        w = Gtk.ApplicationWindow(application=self, title="OS XIII"); w.add_css_class("accueil"); self.w = w
        mon = Gdk.Display.get_default().get_monitors().get_item(0)
        if mon: g = mon.get_geometry(); w.set_default_size(g.width, g.height)
        ov = Gtk.Overlay(); w.set_child(ov)
        self.fond = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True); ov.set_child(self.fond)
        voile = Gtk.Box(); voile.add_css_class("voile"); ov.add_overlay(voile)
        # horloge (haut, centrée)
        h = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=70); self.h = h
        self.l_heure = Gtk.Label(); self.l_heure.add_css_class("heure"); self.l_date = Gtk.Label(); self.l_date.add_css_class("date")
        h.append(self.l_heure); h.append(self.l_date)
        self.wg = Gtk.Box(spacing=10); h.append(self.wg)          # widgets XIII (météo, agenda, batterie, message…)
        ov.add_overlay(h)
        # compte choisi (centre)
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, margin_top=120); self.c = c
        self.av = Gtk.Box(halign=Gtk.Align.CENTER); c.append(self.av)
        self.l_nom = Gtk.Label(); self.l_nom.add_css_class("nom"); c.append(self.l_nom)
        self.b_meth = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER); c.append(self.b_meth)
        r = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        self.e = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Mot de passe"); self.e.add_css_class("mdp"); self.e.connect("activate", self.envoyer)
        self.b_ok = Gtk.Button(icon_name="go-next-symbolic"); self.b_ok.add_css_class("rond"); self.b_ok.connect("clicked", self.envoyer)
        r.append(self.e); r.append(self.b_ok); c.append(r); self.r_mdp = r
        self.attente = Gtk.Spinner(spinning=True, halign=Gtk.Align.CENTER); c.append(self.attente)
        self.l_msg = Gtk.Label(wrap=True, max_width_chars=50, justify=Gtk.Justification.CENTER); self.l_msg.add_css_class("message"); c.append(self.l_msg)
        ov.add_overlay(c)
        # autres comptes (bas gauche) et alimentation (bas droite)
        self.b_comptes = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, halign=Gtk.Align.START, valign=Gtk.Align.END, margin_start=28, margin_bottom=28)
        ov.add_overlay(self.b_comptes)
        p = Gtk.Box(spacing=10, halign=Gtk.Align.END, valign=Gtk.Align.END, margin_end=28, margin_bottom=28)
        for ic, tip, f in (("weather-clear-night-symbolic", "Mettre en veille", "suspend"), ("view-refresh-symbolic", "Redémarrer", "restart"),
                           ("system-shutdown-symbolic", "Éteindre", "shutdown")):
            b = Gtk.Button(icon_name=ic, tooltip_text=tip); b.add_css_class("rond"); b.connect("clicked", lambda _b, f=f: self.alim(f)); p.append(b)
        ov.add_overlay(p)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); w.add_controller(k)
        self.tic(); GLib.timeout_add_seconds(1, self.tic)
        dernier = self.mem.get("dernier")
        u = next((x for x in self.L if x.get_name() == dernier), self.L[0] if self.L else None)
        if VERROU: self.verrouiller(w)
        else: w.present(); w.fullscreen()
        if u: self.choisir(u)
        else: self.l_nom.set_text("Aucun compte"); self.r_mdp.set_visible(False)

    def verrouiller(self, w):
        """Verrou de session (ext-session-lock) : cette fenêtre sur le 1er écran, un fond noir sur les autres."""
        gi.require_version("Gtk4SessionLock", "1.0"); from gi.repository import Gtk4SessionLock as SL
        etat = os.path.join(MAISON, "xiii-verrou-actif")
        self.lock = SL.Instance.new(); self.code = 0
        self.lock.connect("locked", lambda *_: open(etat, "w").write(str(os.getpid())))
        self.lock.connect("failed", lambda *_: (setattr(self, "code", 3), self.quit()))
        def fini(*_):
            try: os.remove(etat)
            except OSError: pass
            self.quit()
        self.lock.connect("unlocked", fini)
        if not self.lock.lock(): self.code = 3; self.quit(); return
        mons = Gdk.Display.get_default().get_monitors()
        for i in range(mons.get_n_items()):
            fw = w if i == 0 else Gtk.Window()
            if i: fw.add_css_class("accueil")
            self.lock.assign_window_to_monitor(fw, mons.get_item(i)); fw.present()
        self.hold()

    def tic(self):
        n = datetime.datetime.now(); self.l_heure.set_text(n.strftime("%H:%M:%S" if getattr(self, "ecran", {}).get("secondes") or getattr(self, "ecran", {}).get("modele") == "regie" else "%H:%M"))
        if n.second == 0 and getattr(self, "ecran", None): self.remplir_widgets()
        self.l_date.set_text("%s %d %s" % (JOURS[n.weekday()].capitalize(), n.day, MOIS[n.month - 1])); return True

    def avatar(self, u, taille):
        f = image_compte(u, "photo")
        if f:
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(f, taille, taille, False); pic = Gtk.Picture.new_for_paintable(Gdk.Texture.new_for_pixbuf(pb))
                pic.set_size_request(taille, taille); fr = Gtk.Frame(); fr.set_child(pic); fr.set_overflow(Gtk.Overflow.HIDDEN)
                pr = Gtk.CssProvider(); pr.load_from_string("frame { border-radius: 999px; border: 2px solid alpha(white,.6); }"); fr.get_style_context().add_provider(pr, 900)
                return fr
            except Exception: pass
        l = Gtk.Label(label=(u.get_display_name() or u.get_name())[:1].upper()); l.add_css_class("avatar-grand" if taille > 100 else "avatar-moyen" if taille > 60 else "avatar-petit"); return l

    def diaporama(self, u):
        """Les photos du dossier choisi défilent en fond, une toutes les 15 s, en fondu."""
        if getattr(self, "_diapo", None): GLib.source_remove(self._diapo); self._diapo = None
        L = diapos(u)
        if not L: return
        i = [0]
        def suivante():
            i[0] = (i[0] + 1) % len(L)
            try: self.fond.set_filename(L[i[0]])
            except Exception: pass
            return True
        self.fond.set_filename(L[0]); self._diapo = GLib.timeout_add_seconds(15, suivante)

    def choisir(self, u):
        if self.g.get_in_authentication(): self.g.cancel_authentication()
        self.u = u
        while self.av.get_first_child(): self.av.remove(self.av.get_first_child())
        self.ecran = reglages_ecran(u.get_name())
        self.av.append(self.avatar(u, 92 if self.ecran.get("modele") == "epure" else 132)); self.l_nom.set_text(u.get_display_name() or u.get_name())
        self.appliquer_modele(); self.remplir_widgets()
        f = (image_compte(u, "fond") if self.ecran.get("fond") != "xiii" else None) or FOND
        try:
            if self.ecran.get("fond") == "flou" or self.ecran.get("modele") in ("minimal", "epure"):
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(f, 96, 54, False).scale_simple(480, 270, GdkPixbuf.InterpType.BILINEAR).scale_simple(1920, 1080, GdkPixbuf.InterpType.BILINEAR)
                self.fond.set_paintable(Gdk.Texture.new_for_pixbuf(pb))
            else: self.fond.set_filename(f)
        except Exception: pass
        self.diaporama(u)
        while self.b_comptes.get_first_child(): self.b_comptes.remove(self.b_comptes.get_first_child())
        if len(self.L) > 1:
            for x in self.L:
                b = Gtk.Button(); b.add_css_class("compte")
                if x is u: b.add_css_class("choisi")
                bx = Gtk.Box(spacing=10); bx.append(self.avatar(x, 40)); bx.append(Gtk.Label(label=x.get_display_name() or x.get_name())); b.set_child(bx)
                b.connect("clicked", lambda _b, x=x: self.choisir(x)); self.b_comptes.append(b)
        if VERROU: self.b_meth.set_visible(False); self.demarrer("motdepasse", memoriser=False); return
        self.poser_methodes(self.mem.get("methodes", {}).get(u.get_name(), "motdepasse"))

    # ---------------------------------------------------------------- modèles et widgets (Paramètres › Écran de connexion)
    def appliquer_modele(self):
        m = self.ecran.get("modele", "xiii"); A = Gtk.Align
        def pos(w, ha, va, **mg):
            w.set_halign(ha); w.set_valign(va)
            for k in ("top", "bottom", "start", "end"): getattr(w, "set_margin_" + k)(mg.get(k, 0))
        for cl in ("heure-onze", "heure-mac", "heure-studio", "heure-epure"): self.l_heure.remove_css_class(cl)
        for cl in ("carte-studio", "carte-mac", "carte-centre", "panneau-droit", "carte-epure"): self.c.remove_css_class(cl)
        self.l_heure.remove_css_class("heure-regie")
        self.c.set_size_request(-1, -1)
        self.b_comptes.set_orientation(Gtk.Orientation.VERTICAL); pos(self.b_comptes, A.START, A.END, start=28, bottom=28)
        self.h.set_visible(m != "minimal"); self.wg.set_orientation(Gtk.Orientation.HORIZONTAL); self.wg.set_halign(A.CENTER); self.wg.set_margin_top(18)
        self.h.reorder_child_after(self.l_date, self.l_heure)
        if m == "onze":
            pos(self.h, A.CENTER, A.START, top=90); self.l_heure.add_css_class("heure-onze"); pos(self.c, A.CENTER, A.END, bottom=110)
        elif m == "macos":
            pos(self.h, A.CENTER, A.START, top=46); self.l_heure.add_css_class("heure-mac"); self.h.reorder_child_after(self.l_heure, self.l_date)
            pos(self.c, A.CENTER, A.END, bottom=60); self.c.add_css_class("carte-mac")
        elif m == "studio":
            pos(self.h, A.START, A.START, start=90, top=70); self.l_heure.add_css_class("heure-studio"); self.l_heure.set_xalign(0); self.l_date.set_xalign(0)
            self.wg.set_orientation(Gtk.Orientation.VERTICAL); self.wg.set_halign(A.START); self.wg.set_margin_top(28)
            pos(self.c, A.END, A.CENTER, end=110); self.c.add_css_class("carte-studio")
        elif m == "epure":       # Studio : date puis heure fine en grand, compte en bas, champ discret, fond flouté
            pos(self.h, A.CENTER, A.START, top=64); self.l_heure.add_css_class("heure-epure"); self.h.reorder_child_after(self.l_heure, self.l_date)
            pos(self.c, A.CENTER, A.END, bottom=88); self.c.add_css_class("carte-epure")
        elif m == "minimal":
            pos(self.c, A.CENTER, A.CENTER)
        elif m == "partage":
            pos(self.h, A.START, A.END, start=80, bottom=90); self.l_heure.set_xalign(0); self.l_date.set_xalign(0); self.wg.set_halign(A.START)
            pos(self.c, A.END, A.FILL); self.c.add_css_class("panneau-droit"); self.c.set_size_request(460, -1)
            pos(self.b_comptes, A.START, A.START, start=28, top=28)              # en haut : l'heure occupe le bas gauche
        elif m == "multi":
            pos(self.h, A.CENTER, A.START, top=50); pos(self.c, A.CENTER, A.CENTER, top=40)
            self.b_comptes.set_orientation(Gtk.Orientation.HORIZONTAL); pos(self.b_comptes, A.CENTER, A.END, bottom=70)
        elif m == "regie":
            pos(self.h, A.START, A.START, start=80, top=70); self.l_heure.add_css_class("heure-regie"); self.l_heure.set_xalign(0); self.l_date.set_xalign(0)
            self.wg.set_orientation(Gtk.Orientation.VERTICAL); self.wg.set_halign(A.START); self.wg.set_margin_top(24)
            pos(self.c, A.END, A.CENTER, end=110); self.c.add_css_class("carte-centre")
        else:
            pos(self.h, A.CENTER, A.START, top=70); pos(self.c, A.CENTER, A.CENTER, top=120)
        if m not in ("studio", "partage", "regie"): self.l_heure.set_xalign(.5); self.l_date.set_xalign(.5)
    def remplir_widgets(self):
        while self.wg.get_first_child(): self.wg.remove(self.wg.get_first_child())
        e = self.ecran; W = e.get("widgets") or []
        def carte(ic, titre, sous=None):
            b = Gtk.Box(spacing=10); b.add_css_class("widget"); b.append(icone(ic, 22))
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); l = Gtk.Label(label=titre, xalign=0); l.add_css_class("widget-titre"); v.append(l)
            if sous: s_ = Gtk.Label(label=sous, xalign=0); s_.add_css_class("widget-sous"); v.append(s_)
            b.append(v); self.wg.append(b)
        for w in W:
            if w == "meteo" and e.get("meteo"): carte(e["meteo"].get("icone", "cloud"), "%d°C" % e["meteo"].get("t", 0), "%s · %s" % (e["meteo"].get("ville", ""), e["meteo"].get("ciel", "")))
            elif w == "agenda":
                ev = [x for x in e.get("agenda", []) if x.get("debut", "") >= datetime.datetime.now().isoformat()[:16]][:2]
                carte("calendar", ev[0]["titre"][:34] if ev else "Rien à l'agenda", ev[0]["quand"] if ev else "aujourd'hui")
            elif w == "batterie":
                b = batterie()
                if b: carte("battery-charging" if b[1] else ("battery-low" if b[0] < 20 else "battery-full"), "%d %%" % b[0], "en charge" if b[1] else "sur batterie")
            elif w == "message" and e.get("message"): carte("message-square", e["message"][:60])
            elif w == "machine": carte("monitor", os.uname().nodename, ip_locale())
        self.wg.set_visible(bool(self.wg.get_first_child()))

    def poser_methodes(self, m):
        while self.b_meth.get_first_child(): self.b_meth.remove(self.b_meth.get_first_child())
        groupe = None
        for cle, ic, nom in METHODES:
            b = Gtk.ToggleButton(); b.add_css_class("methode"); bx = Gtk.Box(spacing=6)
            im = icone(ic)
            bx.append(im); bx.append(Gtk.Label(label=nom)); b.set_child(bx)
            if groupe: b.set_group(groupe)
            else: groupe = b
            b.set_active(cle == m); b._cle = cle; b.connect("toggled", lambda b, cle=cle: b.get_active() and not self._muet and self.demarrer(cle))
            self.b_meth.append(b)
        self.demarrer(m)

    _muet = False

    def montrer_methode(self, m):
        """Coche le bouton de la méthode m sans relancer l'authentification."""
        self._muet = True
        for b in self._enfants(self.b_meth): b.set_active(b._cle == m)
        self._muet = False

    def demarrer(self, m, memoriser=True):
        """Lance l'authentification PAM du compte choisi avec la méthode m."""
        self.methode = m
        if self.g.get_in_authentication(): self.g.cancel_authentication()
        try:
            open(METHODE, "w").write(m)
            if os.path.exists(RESULTAT): os.remove(RESULTAT)
        except OSError: pass
        if memoriser: self.mem.setdefault("methodes", {})[self.u.get_name()] = m; self.memoriser()
        self.e.set_text(""); self.e.set_sensitive(False); self.b_ok.set_sensitive(False)
        bio = m != "motdepasse"
        self.r_mdp.set_visible(not bio); self.attente.set_visible(bio)
        self.msg({"empreinte": "Posez votre doigt sur le lecteur d'empreinte…", "visage": "Regardez la caméra…"}.get(m, ""))
        self._dernier_msg = ""
        self.g.authenticate(self.u.get_name())

    def prompt(self, g, texte, sorte):
        # demande de PAM : mot de passe (méthode choisie, ou repli après un échec biométrique)
        if self.methode != "motdepasse":
            raison = ""
            try: raison = open(RESULTAT).read().strip()
            except OSError: pass
            self.r_mdp.set_visible(True); self.attente.set_visible(False)
            self.msg((raison or "Non reconnu") + " — entrez votre mot de passe, ou choisissez une autre méthode.", True)
        self.e.set_sensitive(True); self.b_ok.set_sensitive(True); self.e.grab_focus()

    def message_pam(self, g, texte, sorte):
        if texte: self.msg(texte, sorte == 1); self._dernier_msg = texte.strip()

    def envoyer(self, *_):
        if not self.e.get_sensitive(): return
        self.e.set_sensitive(False); self.b_ok.set_sensitive(False); self.attente.set_visible(True); self.msg("")
        self.g.respond(self.e.get_text())

    def fin_auth(self, g):
        self.attente.set_visible(False)
        if g.get_is_authenticated():
            self.msg("Bienvenue"); self.mem["dernier"] = self.u.get_name(); self.memoriser()
            GLib.timeout_add(200, self.ouvrir_session); return
        raison = getattr(self, "_dernier_msg", ""); self._dernier_msg = ""
        self.montrer_methode("motdepasse"); self.demarrer("motdepasse", memoriser=False)
        self.msg(raison or "Mot de passe incorrect. Réessayez.", True)     # ex. contrôle parental : « Hors des horaires autorisés »

    def ouvrir_session(self):
        if VERROU: self.lock.unlock(); return False
        try: open(os.path.join(MAISON, "xiii-session-ouverte"), "w").write("1")       # le lanceur ne doit pas se replier sur l'autre écran
        except OSError: pass
        try:
            if not self.g.start_session_sync(SESSION): self.msg("Impossible d'ouvrir la session.", True)
        except Exception as e:
            self.msg("Impossible d'ouvrir la session : %s" % e, True)
        if DEMO: self.quit()
        return False

    def msg(self, t, erreur=False):
        self.l_msg.set_text(t); (self.l_msg.add_css_class if erreur else self.l_msg.remove_css_class)("erreur")

    def memoriser(self):
        try: json.dump(self.mem, open(MEMOIRE, "w"))
        except OSError: pass

    def alim(self, f):
        if DEMO: print("ALIM", f); return
        if VERROU:
            import subprocess; subprocess.Popen(["systemctl", {"suspend": "suspend", "restart": "reboot", "shutdown": "poweroff"}[f]]); return
        from gi.repository import LightDM
        try: getattr(LightDM, f)()
        except Exception as e: self.msg("Impossible : %s" % e, True)

    def touche(self, c, kv, *_):
        if kv == Gdk.KEY_Escape and self.methode != "motdepasse":          # Échap : arrêter la biométrie, taper le mot de passe
            self.montrer_methode("motdepasse"); self.demarrer("motdepasse", memoriser=False); return True
        if kv == Gdk.KEY_Escape and DEMO: self.quit(); return True
        if kv in (Gdk.KEY_Up, Gdk.KEY_Down) and len(self.L) > 1 and not self.e.has_focus():
            i = self.L.index(self.u) + (1 if kv == Gdk.KEY_Down else -1); self.choisir(self.L[i % len(self.L)]); return True
        return False

    @staticmethod
    def _enfants(w):
        c = w.get_first_child()
        while c: yield c; c = c.get_next_sibling()


def main():
    a = Accueil(); r = a.run(sys.argv[:1])
    sys.exit(getattr(a, "code", r) if VERROU else r)
