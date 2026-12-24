# OS XIII — Horloge d'antenne : grande horloge de studio pour un écran du plateau, à la seconde près, avec voyant d'antenne et compte à rebours.
#   xiii-antenne        Espace : antenne · T : heure du direct · F11 : plein écran · Échap : quitter
# L'heure du direct est la même que dans la Régie XIII.
# Application développée par Matthieu Lamotte.
import sys, math, time


def restant(cible, t=None):
    """Secondes avant l'heure du direct (« 20:30 »), négatives après, sur la journée la plus proche ; None si l'heure est illisible."""
    t = time.time() if t is None else t; P = cible.strip().split(":")
    if not 2 <= len(P) <= 3 or not all(x.isdigit() for x in P): return None
    h, m, s = (list(map(int, P)) + [0])[:3]
    if h > 23 or m > 59 or s > 59: return None
    l = time.localtime(t); d = h * 3600 + m * 60 + s - (l.tm_hour * 3600 + l.tm_min * 60 + l.tm_sec)
    return d + 86400 if d < -43200 else d - 86400 if d > 43200 else d


def dessiner(c, W, H, t, antenne=None, cible=""):
    """antenne : heure de début du direct, ou None."""
    l = time.localtime(t); c.set_source_rgb(.035, .035, .04); c.paint(); R = min(W, H * .92) * .44; cx, cy = W / 2, H * .47; rouge = (.93, .2, .18)
    if antenne: c.set_source_rgb(*rouge); c.set_line_width(max(6, H * .014)); c.rectangle(0, 0, W, H); c.stroke()
    for i in range(60):
        a = i * math.pi / 30 - math.pi / 2; on = i <= l.tm_sec; gros = i % 5 == 0
        c.set_source_rgb(*(rouge if antenne else (.95, .95, .96)) if on else (.17, .17, .19)); c.arc(cx + R * math.cos(a), cy + R * math.sin(a), R * (.026 if gros else .017), 0, 7); c.fill()
    def txt(s, y, h, coul, gras=1, mono=True):
        c.select_font_face("IBM Plex Mono" if mono else "Inter", 0, gras); c.set_font_size(h); c.set_source_rgb(*coul); e = c.text_extents(s); c.move_to(cx - e.x_advance / 2, y); c.show_text(s)
    txt("%02d:%02d" % (l.tm_hour, l.tm_min), cy + R * .10, R * .52, (.95, .95, .96)); txt("%02d" % l.tm_sec, cy + R * .43, R * .26, (.6, .6, .63), 0)
    hms = lambda s: "%02d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60); d = restant(cible, t) if cible else None
    if antenne: txt("ANTENNE", cy - R * .52, R * .13, rouge, 1, False); txt(hms(int(t - antenne)), H * .985 - R * .02, R * .13, rouge)
    elif d is not None:
        s = int(abs(d)); txt(("Direct dans " if d >= 0 else "Direct depuis ") + hms(s), H * .985 - R * .02, R * .11, rouge if 0 <= d <= 60 else (.6, .6, .63), 1 if 0 <= d <= 60 else 0, False)


def main():
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gdk, GLib
    from . import config
    from .appli import preparer
    app = Gtk.Application(application_id="fr.xiii.antenne"); E = {"antenne": None, "vu": None}
    def activer(app):
        if app.get_active_window(): app.get_active_window().present(); return
        preparer(noir=True); w = Gtk.ApplicationWindow(application=app, title="Horloge d'antenne", default_width=1100, default_height=760); z = Gtk.DrawingArea(hexpand=True, vexpand=True); w.set_child(z)
        z.set_tooltip_text("Espace : antenne · T : heure du direct · F11 : plein écran")
        z.set_draw_func(lambda _a, c, W, H: dessiner(c, W, H, time.time(), E["antenne"], config.charger().get("regie_antenne", "")))
        def tic():
            if int(time.time()) != E["vu"]: E["vu"] = int(time.time()); z.queue_draw()
            return True
        GLib.timeout_add(40, tic)
        def heure():
            from .parametres import demander
            demander(w, "Heure du direct", "Exemple : 20:30:00 (vide pour l'enlever)", config.charger().get("regie_antenne", ""), lambda h: (config.modifier(_histo=False, regie_antenne=h.strip()), z.queue_draw()))
        def touche(_c, kv, _k, _s):
            if kv == Gdk.KEY_space: E["antenne"] = None if E["antenne"] else time.time(); z.queue_draw()
            elif kv in (Gdk.KEY_t, Gdk.KEY_T): heure()
            elif kv in (Gdk.KEY_F11, Gdk.KEY_f): (w.unfullscreen if w.is_fullscreen() else w.fullscreen)()
            elif kv == Gdk.KEY_Escape: w.unfullscreen() if w.is_fullscreen() else w.close()
            else: return False
            return True
        k = Gtk.EventControllerKey(); k.connect("key-pressed", touche); w.add_controller(k); g = Gtk.GestureClick(); g.connect("pressed", lambda _g, n, x, y: n == 2 and (w.unfullscreen if w.is_fullscreen() else w.fullscreen)()); z.add_controller(g); w.present()
        app.inhibit(w, Gtk.ApplicationInhibitFlags.IDLE, "Horloge d'antenne")
    app.connect("activate", activer); sys.exit(app.run([]))
