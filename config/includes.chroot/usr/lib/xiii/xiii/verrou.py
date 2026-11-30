# OS XIII — écran de verrouillage XIII avec widgets (comme l'écran verrouillé de Windows 11 / macOS / iPhone) :
# grande horloge, date, météo, prochain rendez-vous de l'agenda, batterie, morceau en cours (avec lecture / pause),
# sur le fond de connexion. Mot de passe vérifié par PAM (service « swaylock » : visage et empreinte inclus, Entrée seule).
# Protocole ext-session-lock (labwc) via gtk4-layer-shell 1.3 construit à part (/usr/lib/xiii/gtk4ls) : si l'appli
# s'arrête, l'écran RESTE verrouillé et xiii-verrou passe la main à swaylock. Réglages › Écran verrouillé : widgets affichés,
# ou swaylock classique (verrou_xiii = false).
#   xiii-verrou            verrouiller (rend la main une fois l'écran verrouillé, comme swaylock -f)
# Application développée par Matthieu Lamotte.
import os, sys, time, datetime, ctypes, ctypes.util, threading, subprocess, pwd

ETAT = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-verrou-actif")
WIDGETS = [("meteo", "Météo"), ("agenda", "Prochain rendez-vous"), ("batterie", "Batterie"), ("media", "Musique en cours")]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


# ---------------------------------------------------------------- PAM (ctypes, sans dépendance)
class _Msg(ctypes.Structure): _fields_ = [("msg_style", ctypes.c_int), ("msg", ctypes.c_char_p)]
class _Rep(ctypes.Structure): _fields_ = [("resp", ctypes.c_char_p), ("resp_retcode", ctypes.c_int)]
_CONV = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.POINTER(_Msg)), ctypes.POINTER(ctypes.POINTER(_Rep)), ctypes.c_void_p)
class _Conv(ctypes.Structure): _fields_ = [("conv", _CONV), ("appdata_ptr", ctypes.c_void_p)]


def verifier(mdp, service="swaylock", user=None):
    """True si PAM accepte le mot de passe (ou le visage / l'empreinte prévus par la pile PAM)."""
    user = user or pwd.getpwuid(os.getuid()).pw_name
    pam = ctypes.CDLL(ctypes.util.find_library("pam") or "libpam.so.0"); libc = ctypes.CDLL(ctypes.util.find_library("c"))
    libc.calloc.restype = ctypes.c_void_p; libc.strdup.restype = ctypes.c_void_p; libc.strdup.argtypes = [ctypes.c_char_p]
    def conv(n, msgs, rep, _d):
        p = libc.calloc(n, ctypes.sizeof(_Rep)); rep[0] = ctypes.cast(p, ctypes.POINTER(_Rep))
        for i in range(n):
            if msgs[i].contents.msg_style in (1, 2): rep[0][i].resp = ctypes.cast(libc.strdup(mdp.encode()), ctypes.c_char_p)   # ECHO_OFF / ECHO_ON
        return 0
    cb = _CONV(conv); h = ctypes.c_void_p(); c = _Conv(cb, None)
    pam.pam_start.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(_Conv), ctypes.POINTER(ctypes.c_void_p)]
    if pam.pam_start(service.encode(), user.encode(), ctypes.byref(c), ctypes.byref(h)) != 0: return False
    r = pam.pam_authenticate(h, 0)
    if r == 0: r = pam.pam_acct_mgmt(h, 0)
    pam.pam_end(h, r); return r == 0


# ---------------------------------------------------------------- données des widgets
def texte_date(n): return "%s %d %s" % (JOURS[n.weekday()].capitalize(), n.day, MOIS[n.month - 1])


def prochain_rdv():
    try:
        from . import agenda
        n = datetime.datetime.now(); L = sorted(agenda.evenements(n, n + datetime.timedelta(days=2)), key=lambda e: e["debut"])
        e = next((e for e in L if datetime.datetime.fromisoformat(e["fin"]) > n), None)
        if not e: return None
        d = datetime.datetime.fromisoformat(e["debut"]); j = "Aujourd'hui" if d.date() == n.date() else "Demain" if (d.date() - n.date()).days == 1 else JOURS[d.weekday()].capitalize()
        return "%s %s · %s" % (j, d.strftime("%H:%M"), e.get("titre") or e.get("nom") or "Rendez-vous")
    except Exception: return None


def media():
    try:
        r = subprocess.run(["playerctl", "metadata", "--format", "{{status}}|{{artist}}|{{title}}"], capture_output=True, text=True, timeout=1.5)
        st, a, t = (r.stdout.strip().split("|") + ["", "", ""])[:3]
        return (st == "Playing", (a + " — " + t) if a else t) if t else None
    except Exception: return None


# ---------------------------------------------------------------- interface
def main():
    from . import config
    cfg = config.charger()
    if not cfg.get("verrou_xiii", True): sys.exit(3)
    import gi; gi.require_version("Gtk", "4.0")
    try: gi.require_version("Gtk4SessionLock", "1.0")
    except ValueError: sys.exit(3)
    from gi.repository import Gtk, Gdk, GLib, Gtk4SessionLock as SL
    from .ui import boite, label, bouton, ico
    from .appli import preparer
    from . import theme, systeme as S

    app = Gtk.Application(application_id="fr.xiii.verrou")
    etat = {"verrouille": False, "fenetres": [], "code": 0}

    def fin(code=0):
        etat["code"] = code
        try: os.remove(ETAT)
        except OSError: pass
        app.quit()

    def activer(app):
        app.hold(); preparer("""
            .verrou-fond { background-size: cover; background-position: center; }
            .verrou-heure { font-size: 112px; font-weight: 300; color: white; text-shadow: 0 2px 18px alpha(black, .45); }
            .verrou-date { font-size: 24px; color: alpha(white, .92); text-shadow: 0 1px 8px alpha(black, .5); }
            .verrou-widget { background: alpha(black, .32); border-radius: 12px; padding: 12px 16px; color: white; }
            .verrou-mdp { min-width: 300px; border-radius: 22px; padding: 6px 16px; background: alpha(black, .35); color: white; }
            .verrou-erreur { color: #ffb4a8; }""")
        fond = theme.image_verrou(cfg.get("verrou_fond", "/usr/share/xiii/wallpapers/xiii-connexion.png"), theme.palette(cfg))
        css = Gtk.CssProvider(); css.load_from_string(".verrou-fond { background-image: url('file://%s'); }" % fond)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 900)
        lock = SL.Instance.new()
        lock.connect("locked", lambda *_: (etat.update(verrouille=True), open(ETAT, "w").write(str(os.getpid()))))
        lock.connect("failed", lambda *_: fin(3))
        lock.connect("unlocked", lambda *_: fin(0))
        if not lock.lock(): fin(3); return
        mons = Gdk.Display.get_default().get_monitors()
        for i in range(mons.get_n_items()):
            w = fenetre(lock, i == 0); lock.assign_window_to_monitor(w, mons.get_item(i)); w.present()
        app._lock = lock

    def fenetre(lock, principal):
        w = Gtk.Window(); w.add_css_class("verrou-fond"); etat["fenetres"].append(w)
        o = Gtk.Overlay(); w.set_child(o); o.set_child(Gtk.Box(hexpand=True, vexpand=True))
        haut = boite(True, 0, halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=90)
        h = label("", "verrou-heure", xalign=.5); d = label("", "verrou-date", xalign=.5); haut.append(h); haut.append(d); o.add_overlay(haut)
        rang = boite(False, 12, halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=300); o.add_overlay(rang)
        def tic():
            n = datetime.datetime.now(); h.set_text(n.strftime("%H:%M")); d.set_text(texte_date(n)); return True
        tic(); GLib.timeout_add_seconds(1, tic)
        if principal:
            choix = cfg.get("verrou_widgets", [k for k, _ in WIDGETS])
            def widget(ic, txt, extra=None):
                b = boite(False, 10, "verrou-widget"); b.append(ico(ic, 20, "#ffffff")); b.append(label(txt, ellipsize=True, largeur=34))
                if extra: b.append(extra)
                rang.append(b)
            def remplir():
                while rang.get_first_child(): rang.remove(rang.get_first_child())
                for k in choix:
                    if k == "batterie":
                        bt = S.batterie()
                        if bt: widget("battery-charging" if bt.get("charge") else "battery-medium", "%d %% · %s" % (bt["pct"], bt["etat"]))
                    elif k == "agenda" and etat.get("rdv"): widget("calendar-clock", etat["rdv"])
                    elif k == "meteo" and etat.get("meteo"):
                        from . import panneaux as P
                        m = etat["meteo"]; ic, nom = P.METEO.get(m["code"], ("cloud", "")); widget(ic, "%d° · %s · %s" % (m["t"], nom, cfg.get("meteo_ville", "")))
                    elif k == "media" and etat.get("media"):
                        joue, t = etat["media"]
                        widget("music", t, bouton(None, "pause" if joue else "play", "plat", tip="Lecture / pause", rappel=lambda: (S.detacher(["playerctl", "play-pause"]), GLib.timeout_add(400, rafraichir_fond))))
                return False
            def rafraichir_fond():
                def f():
                    etat["rdv"] = prochain_rdv(); etat["media"] = media()
                    if "meteo" in choix and (not etat.get("meteo_t") or time.time() - etat["meteo_t"] > 1200):
                        try:
                            from . import panneaux as P
                            etat["meteo"] = P.meteo(cfg.get("meteo_lat", 48.85), cfg.get("meteo_lon", 2.35)); etat["meteo_t"] = time.time()
                        except Exception: pass
                    GLib.idle_add(remplir)
                threading.Thread(target=f, daemon=True).start(); return True
            rafraichir_fond(); GLib.timeout_add_seconds(30, rafraichir_fond)
            bas = boite(True, 8, halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=110); o.add_overlay(bas)
            nom = pwd.getpwuid(os.getuid()); bas.append(label((nom.pw_gecos.split(",")[0] or nom.pw_name), "gras", "verrou-date", xalign=.5))
            e = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Mot de passe (ou Entrée : visage, empreinte)"); e.add_css_class("verrou-mdp"); bas.append(e)
            msg = label("", "petit", "verrou-erreur", xalign=.5); bas.append(msg)
            def valider(*_):
                mdp = e.get_text(); e.set_sensitive(False); msg.set_text("Vérification…")
                def f():
                    ok = verifier(mdp)
                    def apres():
                        if ok: lock.unlock(); return False
                        e.set_text(""); e.set_sensitive(True); e.grab_focus(); msg.set_text("Mot de passe incorrect"); return False
                    GLib.idle_add(apres)
                threading.Thread(target=f, daemon=True).start()
            e.connect("activate", valider)
            GLib.idle_add(lambda: (e.grab_focus(), False)[1])
        return w

    app.connect("activate", activer)
    app.run([]); sys.exit(etat["code"])
