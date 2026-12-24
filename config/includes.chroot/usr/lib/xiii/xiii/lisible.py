# OS XIII — contrôle de lisibilité, pour la vérification ZZ (XIII_LISIBLE=1) : compare la couleur de chaque texte et de chaque icône
# à ce qui est vraiment dessiné derrière. Un test qui ouvre une fenêtre ne voit pas un texte noir sur noir ; celui-ci, si.
# Application développée par Matthieu Lamotte.
import os
from collections import Counter
from gi.repository import Gtk, GLib, Gdk, Graphene

def _lum(c):
    f = lambda x: x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])

def contraste(a, b):
    a, b = _lum(a), _lum(b); return (max(a, b) + .05) / (min(a, b) + .05)

def _parcourir(w):
    if not w.get_mapped() or w.get_opacity() < .5 or isinstance(w, Gtk.Popover): return         # un menu a sa propre surface, dessinée à part
    yield w
    c = w.get_first_child()
    while c: yield from _parcourir(c); c = c.get_next_sibling()

def _pixels(win):
    pa = Gtk.WidgetPaintable.new(win); l, h = win.get_width(), win.get_height(); s = Gtk.Snapshot(); pa.snapshot(s, l, h); n = s.to_node()
    if not n: return None
    t = win.get_native().get_renderer().render_texture(n, Graphene.Rect().init(0, 0, l, h)); l, h = t.get_width(), t.get_height()
    d = Gdk.TextureDownloader.new(t); d.set_format(Gdk.MemoryFormat.R8G8B8A8); b, pas = d.download_bytes(); return b.get_data(), pas, l, h

def defauts(win, seuil=2.2):
    """[(texte, contraste)] des textes et icônes qui se confondent avec leur fond (seuil bas : on cherche l'illisible, pas le gris clair)."""
    P = _pixels(win); R = []
    if not P: return R
    data, pas, L, H = P
    for w in _parcourir(win):
        texte = w.get_text().strip() if isinstance(w, Gtk.Label) else "[icône]" if isinstance(w, (Gtk.Image, Gtk.Picture)) and w.get_width() <= 48 else ""
        ok, r = w.compute_bounds(win)
        if not texte or not ok or not w.is_sensitive(): continue
        v = w.get_ancestor(Gtk.ScrolledWindow)                         # sorti de la partie visible d'une liste : rien à juger
        if v:
            _o, z = v.compute_bounds(win)
            if not z.contains_rect(r): continue
        x0, y0, x1, y1 = max(0, int(r.get_x())), max(0, int(r.get_y())), min(L, int(r.get_x() + r.get_width())), min(H, int(r.get_y() + r.get_height()))
        if x1 - x0 < 4 or y1 - y0 < 4: continue
        px = Counter(tuple(c >> 3 for c in data[y * pas + x * 4:y * pas + x * 4 + 3]) for y in range(y0, y1) for x in range(x0, x1, 1 if x1 - x0 < 200 else 2))
        if data[(y0 + y1) // 2 * pas + x0 * 4 + 3] < 200: continue                       # posé sur une surface transparente (bureau, barre) : le vrai fond est ailleurs
        fond = [c / 31 for c in px.most_common(1)[0][0]]                    # la couleur la plus fréquente : le fond ; la plus éloignée : le trait
        mieux = max(contraste([c / 31 for c in k], fond) for k in px)
        if mieux < seuil: R.append((texte[:60].replace("\n", " "), round(mieux, 1)))
    return R

def surveiller(delai=3000):
    """Contrôle à l'ouverture, puis chaque fois que ZZ touche $XDG_RUNTIME_DIR/xiii-lisible : le bureau change d'écran sans rouvrir de fenêtre."""
    signal = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-lisible"); vus = set(); date = [0]
    def fenetres(): return [w for w in Gtk.Window.list_toplevels() if w.get_mapped()]
    def go():
        avant = {w: defauts(w) for w in fenetres()}
        def confirmer():                                              # vu deux fois de suite : pas un fondu ou un panneau qui s'ouvre
            for w in fenetres():
                for t, c in (d for d in defauts(w) if d in avant.get(w, [])):
                    m = "ILLISIBLE %s : « %s » (contraste %.1f)" % (w.get_title() or "fenêtre", t, c)
                    if m not in vus or t == "[icône]": vus.add(m); print(m, flush=True)
            return False
        if any(avant.values()): GLib.timeout_add(700, confirmer)
        return False
    def attendre():
        d = os.path.getmtime(signal) if os.path.exists(signal) else 0
        if d != date[0]: date[0] = d; go()
        return True
    GLib.timeout_add(delai, go); GLib.timeout_add(delai + 400, lambda: (attendre(), GLib.timeout_add(400, attendre), False)[2])
