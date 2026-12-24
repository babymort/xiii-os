# OS XIII — fonds d'écran dynamiques (comme macOS) : le même paysage à l'aube, en journée, au crépuscule et la nuit,
# qui change tout seul selon l'heure du lever et du coucher du soleil là où vous êtes (ville de la météo).
# Dessins originaux d'OS XIII (cairo), générés une fois puis gardés en cache. Paramètres › Fond d'écran › Fond dynamique.
# Application développée par Matthieu Lamotte.
import os, math, datetime, random

CACHE = os.path.expanduser("~/.cache/xiii/fonds-dynamiques-2")      # -2 : dessins revus, l'ancien cache est ignoré
PHASES = ("aube", "jour", "crepuscule", "nuit")
NOMS = {"aube": "Aube", "jour": "Jour", "crepuscule": "Crépuscule", "nuit": "Nuit"}
THEMES = {"vivant": "Paysage vivant", "collines": "Collines XIII", "dunes": "Dunes XIII"}

PALETTES = {   # ciel (haut, milieu, bas), astre (couleur, x, y, rayon de lueur, opacité), couches du paysage (avant-plan en dernier)
    "aube": (("#3b4a7a", "#c98aa0", "#f6c7a0"), ("#ffe2b8", .22, .62, .45, .9), ("#8c6f8f", "#6e5a80", "#53496d", "#3c375a", "#2a2745")),
    "jour": (("#5d9fe0", "#9cc8f0", "#e4f0fa"), ("#fff8e6", .62, .22, .5, .8), ("#9fc28a", "#7fae73", "#5f945f", "#47794d", "#31603c")),
    "crepuscule": (("#2b2350", "#a3507a", "#f29a63"), ("#ffb36b", .78, .58, .55, .95), ("#9a4f5e", "#7a3f58", "#5c3150", "#402546", "#2a1a38")),
    "nuit": (("#05070f", "#0d1430", "#1d2752"), ("#e8eeff", .7, .2, .16, .35), ("#1d2446", "#171d3a", "#12172f", "#0d1124", "#080b19")),
}


def _rgb(h, a=1):
    h = h.lstrip("#"); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def dessiner(phase, chemin, theme="collines", W=2560, H=1440):
    import cairo
    ciel, (ca, sx, sy, sr, so), couches = PALETTES[phase]
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H * .75)
    for k, c in zip((0, .55, 1), ciel): g.add_color_stop_rgba(k, *_rgb(c))
    cr.set_source(g); cr.paint()
    if phase == "nuit":                                    # étoiles (toujours les mêmes : graine fixe)
        r = random.Random(13)
        for _ in range(420):
            x, y, t = r.random() * W, r.random() * H * .6, r.random()
            cr.arc(x, y, .6 + 1.6 * t ** 3, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, .25 + .6 * t); cr.fill()
    lu = cairo.RadialGradient(W * sx, H * sy, 0, W * sx, H * sy, H * sr)
    lu.add_color_stop_rgba(0, *_rgb(ca, so)); lu.add_color_stop_rgba(.12, *_rgb(ca, so * .55)); lu.add_color_stop_rgba(1, *_rgb(ca, 0))
    cr.set_source(lu); cr.paint()
    if phase == "nuit":                                    # croissant de lune : disque dont on retire un disque décalé (transparent, pas noir)
        cr.push_group()
        cr.arc(W * sx, H * sy, H * .028, 0, 2 * math.pi); cr.set_source_rgba(*_rgb(ca, .95)); cr.fill()
        cr.set_operator(cairo.OPERATOR_CLEAR); cr.arc(W * sx + H * .013, H * sy - H * .007, H * .025, 0, 2 * math.pi); cr.fill()
        cr.set_operator(cairo.OPERATOR_OVER); cr.pop_group_to_source(); cr.paint()
    else:
        cr.arc(W * sx, H * sy, H * .035, 0, 2 * math.pi); cr.set_source_rgba(*_rgb(ca, .95)); cr.fill()
    for i, c in enumerate(couches):
        base = H * (.56 + i * .095); amp = H * ((.07 if theme == "collines" else .035) - i * .006); ph = i * 1.9 + (0 if theme == "collines" else 2.4)
        cr.move_to(0, H)
        for x in range(0, W + 41, 40):
            if theme == "collines":
                y = base - amp * math.sin(x / W * math.pi * (1.3 + i * .4) + ph) - amp * .4 * math.sin(x / W * math.pi * 5.1 + ph * 2)
            else:
                y = base - amp * abs(math.sin(x / W * math.pi * (1.1 + i * .3) + ph)) ** .6 * 2
            cr.line_to(x, y)
        cr.line_to(W, H); cr.close_path()
        lg = cairo.LinearGradient(0, base - amp, 0, H); lg.add_color_stop_rgba(0, *_rgb(c)); lg.add_color_stop_rgba(1, *_rgb(c, .9))
        cr.set_source(lg); cr.fill()
        if phase in ("aube", "crepuscule", "nuit"):          # brume entre les couches
            bg = cairo.LinearGradient(0, base - amp * 2, 0, base + H * .05)
            bg.add_color_stop_rgba(0, *_rgb(ciel[2], 0)); bg.add_color_stop_rgba(1, *_rgb(ciel[2], .10 if phase != "nuit" else .05))
            cr.rectangle(0, base - amp * 2, W, H * .12); cr.set_source(bg); cr.fill()
    os.makedirs(os.path.dirname(chemin), exist_ok=True); s.write_to_png(chemin)
    return chemin


def image(phase, theme="collines"):
    f = os.path.join(CACHE, "%s-%s.png" % (theme, phase))
    if theme == "vivant" and not os.path.exists(f):
        from . import paysage
        return paysage.image(paysage.etat(paysage.moment(phase)), f)
    if not os.path.exists(f): dessiner(phase, f, theme)
    return f


def soleil(jour, lat, lon):
    """(lever, coucher) en heure locale décimale — formule de la NOAA, précise à quelques minutes."""
    n = jour.timetuple().tm_yday; g = 2 * math.pi / 365 * (n - 1)
    eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    d = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g) - .002697 * math.cos(3 * g) + .00148 * math.sin(3 * g)
    la = math.radians(lat)
    c = (math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(d))) - math.tan(la) * math.tan(d)
    if c >= 1: return None, None             # nuit polaire
    if c <= -1: return 0.0, 24.0             # jour polaire
    ha = math.degrees(math.acos(c))
    dec = datetime.datetime.combine(jour, datetime.time(12)).astimezone().utcoffset().total_seconds() / 3600     # heure d'été comprise
    lever = (720 - 4 * (lon + ha) - eq) / 60 + dec; coucher = (720 - 4 * (lon - ha) - eq) / 60 + dec
    return lever, coucher


def phase(maintenant=None, lat=48.85, lon=2.35):
    n = maintenant or datetime.datetime.now(); h = n.hour + n.minute / 60
    lev, cou = soleil(n.date(), lat, lon)
    if lev is None: return "nuit"
    if lev - .75 <= h < lev + 1: return "aube"
    if lev + 1 <= h < cou - 1: return "jour"
    if cou - 1 <= h < cou + .75: return "crepuscule"
    return "nuit"
