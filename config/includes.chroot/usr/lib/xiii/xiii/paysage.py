# OS XIII — paysage vivant : une vallée dessinée qui suit l'heure, le soleil, la lune et la météo de votre ville.
# Ce fichier ne fait que dessiner (cairo, sans fenêtre) ; fond_anime.py met en mouvement les nuages, les oiseaux, la pluie et la neige.
#   etat(date, lat, lon, meteo) → ce qu'il faut peindre      ciel / relief / nuage / tuile → surfaces cairo      image(etat, fichier) → une image fixe
# Dessin original d'OS XIII, idée du paysage qui vit avec la journée d'après Deskland (aucun code ni image repris).
# Application développée par Matthieu Lamotte.
import os, math, random, datetime, functools
import cairo
from . import fonds_dynamiques as FD

# ciel (haut, milieu, bas), relief du plus loin au plus près, nuages
P = {"nuit": (("#070b18", "#101a36", "#26355c"), ("#26345a", "#1c2848", "#141d37", "#0d1427", "#080d1a"), "#2b385c"),
     "aube": (("#3f5688", "#c4909c", "#f7cfa6"), ("#a58a9f", "#7d6d8a", "#58557a", "#3a3d5c", "#23263c"), "#f3c4b4"),
     "jour": (("#4b8fd6", "#93c3ec", "#e2f0f8"), ("#9dbfcf", "#7ba694", "#5c8c69", "#3f6f4d", "#264c35"), "#ffffff"),
     "crepuscule": (("#2f2a5c", "#b25c7c", "#f8a870"), ("#a8667a", "#7c4c6b", "#553856", "#372640", "#1f1729"), "#f0a08c")}
GRIS = (("#667079", "#8d969d", "#bfc5c9"), ("#8f9ba3", "#728078", "#566860", "#3d4f47", "#27362f"), "#c4cad0")
def _h(c): return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
def _m(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def _pal(p): return [[_h(c) for c in p[0]], [_h(c) for c in p[1]], _h(p[2])]
def _entre(a, b, k): return [[_m(x, y, k) for x, y in zip(a[0], b[0])], [_m(x, y, k) for x, y in zip(a[1], b[1])], _m(a[2], b[2], k)]

def etat(n=None, lat=48.85, lon=2.35, meteo=None):
    """meteo : {"code": code WMO, "vent": km/h} ou None (ciel clair avec quelques nuages)."""
    n = n or datetime.datetime.now(); h = n.hour + n.minute / 60 + n.second / 3600; lev, cou = FD.soleil(n.date(), lat, lon)
    if lev is None: reperes = [(0, "nuit"), (24, "nuit")]; lev, cou = 12, 12
    elif cou - lev >= 23.9: reperes = [(0, "jour"), (24, "jour")]
    else: d = min(1.4, (cou - lev) / 4); reperes = [(0, "nuit"), (lev - 1, "nuit"), (lev, "aube"), (lev + d, "jour"), (cou - d, "jour"), (cou, "crepuscule"), (cou + 1, "nuit"), (24, "nuit")]
    i = max(k for k, (t, _p) in enumerate(reperes[:-1]) if t <= h or k == 0); (t0, a), (t1, b) = reperes[i], reperes[i + 1]; k = min(1, max(0, (h - t0) / ((t1 - t0) or 1))); k = k * k * (3 - 2 * k)
    pal = _entre(_pal(P[a]), _pal(P[b]), k); nuit = (a == "nuit") * (1 - k) + (b == "nuit") * k
    c = (meteo or {}).get("code", 1); pluie = {51: .25, 53: .35, 55: .5, 61: .4, 63: .7, 65: 1, 66: .5, 67: .8, 80: .5, 81: .75, 82: 1, 95: .9, 96: 1, 99: 1}.get(c, 0); neige = {71: .4, 73: .7, 75: 1, 77: .5, 85: .6, 86: 1}.get(c, 0); brume = 1 if c in (45, 48) else .3 if pluie or neige else 0
    couvert = {0: 0, 1: .15, 2: .4, 3: .8}.get(c, .9 if pluie or neige or brume else .15)
    g = _pal(GRIS); g = [[_m(x, _h("#0a0e18"), nuit * .86) for x in g[0]], [_m(x, _h("#070a12"), nuit * .82) for x in g[1]], _m(g[2], _h("#1a2030"), nuit * .85)]; pal = _entre(pal, g, min(.92, max(0, couvert - .35) * 1.7))
    if neige: pal[1] = [_m(x, _m((.93, .95, .98), (.2, .24, .34), nuit), .55 - .06 * i) for i, x in enumerate(pal[1])]
    s = (h - lev) / ((cou - lev) or 1); nh = (h - cou) % 24 / ((24 - cou + lev) or 1)
    lune = ((n.astimezone(datetime.timezone.utc) - datetime.datetime(2000, 1, 6, 18, 14, tzinfo=datetime.timezone.utc)).total_seconds() / 86400 / 29.530588) % 1
    return {"pal": pal, "nuit": nuit, "soleil": (.08 + .84 * s, .60 - .46 * math.sin(math.pi * s)) if -.06 < s < 1.06 else None, "lune": (.14 + .72 * nh, .46 - .30 * math.sin(math.pi * nh), lune) if nuit > .25 and 0 <= nh <= 1 else None,
            "couvert": couvert, "pluie": pluie, "neige": neige, "brume": brume, "orage": c in (95, 96, 99), "vent": (meteo or {}).get("vent", 8), "lampes": min(1, max(nuit, couvert - .6) * 1.4), "bas": pal[0][2]}

def moment(phase, lat=48.85, lon=2.35, jour=None):
    """L'heure du jour qui montre le mieux une phase (aperçus, écran de connexion)."""
    j = jour or datetime.date.today(); lev, cou = FD.soleil(j, lat, lon); lev, cou = (8, 18) if lev is None or cou - lev > 22 else (lev, cou)
    h = {"aube": lev + .25, "jour": (lev + cou) / 2, "crepuscule": cou - .25, "nuit": min(23.6, cou + 2.5)}[phase]; return datetime.datetime.combine(j, datetime.time()) + datetime.timedelta(hours=h)

def _surface(W, H, alpha=True): s = cairo.ImageSurface(cairo.FORMAT_ARGB32 if alpha else cairo.FORMAT_RGB24, W, H); return s, cairo.Context(s)
def _halo(cr, x, y, r, c, a, dur=.1):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(dur, *c, a * .5); g.add_color_stop_rgba(.4, *c, a * .13); g.add_color_stop_rgba(1, *c, 0); cr.set_source(g); cr.arc(x, y, r, 0, 7); cr.fill()

@functools.lru_cache(2)
def _grain(n=128):
    """Un grain presque invisible : sans lui, un dégradé de nuit montre des marches."""
    s, cr = _surface(n, n); r = random.Random(5); d = s.get_data()
    for i in range(0, len(d), 4): v = r.randrange(0, 7); d[i] = d[i + 1] = d[i + 2] = v if r.random() < .5 else 0; d[i + 3] = v
    s.mark_dirty(); return s
def _grainer(cr): cr.set_source_surface(_grain(), 0, 0); cr.get_source().set_extend(cairo.EXTEND_REPEAT); cr.paint_with_alpha(.55)

def ciel(e, W, H):
    s, cr = _surface(W, H, False); g = cairo.LinearGradient(0, 0, 0, H * .72)
    for k, c in zip((0, .55, 1), e["pal"][0]): g.add_color_stop_rgb(k, *c)
    cr.set_source(g); cr.paint(); clair = 1 - min(1, e["couvert"] * 1.15)
    if e["nuit"] > .2 and clair > .05:
        r = random.Random(13)
        for _ in range(360):
            x, y, t = r.random() * W, r.random() ** 1.3 * H * .62, r.random(); cr.arc(x, y, (.45 + 1.0 * t ** 4) * H / 1080, 0, 7); cr.set_source_rgba(1, 1, 1, (.18 + .62 * t * t) * (e["nuit"] - .2) / .8 * clair); cr.fill()
    if e["lune"]:
        x, y, ph = e["lune"]; x, y, R = x * W, y * H, H * .024; a = min(1, (e["nuit"] - .25) * 2) * max(.12, clair); _halo(cr, x, y, H * .26 * (.4 + .6 * math.sin(math.pi * ph)), (.8, .87, 1), .30 * a)
        cr.arc(x, y, R, 0, 7); cr.set_source_rgba(.8, .87, 1, .07 * a); cr.fill(); t = math.cos(2 * math.pi * ph)          # la phase du jour : un demi-disque et une ellipse
        cr.save(); cr.translate(x, y); cr.rotate(-.35); cr.scale(1 if ph < .5 else -1, 1); cr.arc(0, 0, R, -math.pi / 2, math.pi / 2)
        for k in range(1, 25): v = math.pi / 2 - math.pi * k / 24; cr.line_to(R * t * math.cos(v), R * math.sin(v))
        cr.close_path(); cr.set_source_rgba(.95, .96, 1, a); cr.fill(); cr.restore()
    if e["soleil"]:
        x, y = e["soleil"]; bas = min(1, max(0, (y - .2) / .4)); c = _m((1, .98, .9), (1, .74, .46), bas); a = max(.12, clair); x, y = x * W, y * H
        _halo(cr, x, y, H * (.55 + .35 * bas), c, .62 * a); cr.arc(x, y, H * (.026 + .012 * bas), 0, 7); cr.set_source_rgba(*_m(c, (1, 1, 1), .5), min(1, a * 1.1)); cr.fill()
    _grainer(cr); return s

BASES = (.565, .635, .715, .80, .90); HAUT = (.085, .06, .05, .045, .04)
def crete(i, x):
    """Hauteur (0 en haut, 1 en bas) de la ligne de crête i à l'abscisse x (0 à 1)."""
    f = 1.4 + i * .55; p = i * 2.1 + .6
    v = math.sin(x * f * 3.1 + p) * .55 + math.sin(x * f * 7.3 + p * 1.7) * .28 + math.sin(x * f * 17 + p * 3.1) * (.13 if i < 2 else .05) + math.sin(x * f * 41 + p) * (.05 if i < 1 else .015)
    if i == 0: v = v * .7 + max(0, 1 - abs(x - .64) * 4.2) * 1.15 + max(0, 1 - abs(x - .47) * 6) * .5      # la montagne
    return BASES[i] - HAUT[i] * v
def _sapin(cr, x, y, t):
    cr.move_to(x, y - t)
    for k in range(1, 5): l = t * .072 * k; cr.line_to(x + l, y - t + t * .23 * k); cr.line_to(x + l * .55, y - t + t * .22 * k)
    cr.line_to(x + t * .02, y + t * .05); cr.line_to(x - t * .02, y + t * .05)
    for k in range(4, 0, -1): l = t * .072 * k; cr.line_to(x - l * .55, y - t + t * .22 * k); cr.line_to(x - l, y - t + t * .23 * k)
    cr.close_path()
MAISONS = ((.285, 1.0), (.312, .8), (.345, .9), (.262, .7))
def relief(e, W, H):
    s, cr = _surface(W, H); bas = e["bas"]
    for i, c in enumerate(e["pal"][1]):
        cr.move_to(0, H + 1); pas = max(3, W // 480)
        for x in range(0, W + pas, pas): cr.line_to(x, crete(i, x / W) * H)
        cr.line_to(W, H + 1); cr.close_path(); haut = (BASES[i] - HAUT[i] * 1.6) * H; g = cairo.LinearGradient(0, haut, 0, haut + H * .30); g.add_color_stop_rgb(0, *_m(c, bas, .10)); g.add_color_stop_rgb(1, *_m(c, (0, 0, 0), .10)); cr.set_source(g); cr.fill()
        if i == 0 and e["nuit"] < .95:                               # neige éternelle au sommet
            cr.save(); cr.move_to(0, 0); [cr.line_to(x, crete(0, x / W) * H) for x in range(0, W + pas, pas)]; cr.line_to(W, H); cr.line_to(0, H); cr.close_path(); cr.clip(); g = cairo.LinearGradient(0, H * .40, 0, H * .50); g.add_color_stop_rgba(0, *_m(c, (1, 1, 1), .75), .9); g.add_color_stop_rgba(1, *c, 0); cr.set_source(g); cr.paint(); cr.restore()
        if i >= 2:
            r = random.Random(i * 7); n = (0, 0, 150, 70, 34)[i]; t0 = (0, 0, .020, .040, .085)[i] * H; cr.set_source_rgb(*_m(c, (0, 0, 0), .14))
            for _ in range(n):
                x = r.random(); b = .5 + .5 * math.sin(x * (9 + 4 * i) + i)
                if r.random() > b * b * 1.1 or (i == 3 and abs(x - .30) < .07): continue
                _sapin(cr, x * W, (crete(i, x) + .004 + r.random() * .012 * (i - 1)) * H, t0 * (.6 + .7 * r.random()))
            cr.fill()
        if i == 3:                                                   # un hameau, ses fenêtres s'allument le soir
            for x, t in MAISONS:
                u = H * .0125 * t; X, Y = x * W, crete(3, x) * H + u * .5; cr.set_source_rgb(*_m(c, (.02, .03, .05), .45)); cr.rectangle(X - u, Y - u * 1.1, u * 2, u * 1.4); cr.fill(); cr.move_to(X - u * 1.25, Y - u * 1.05); cr.line_to(X, Y - u * 2.1); cr.line_to(X + u * 1.25, Y - u * 1.05); cr.close_path(); cr.set_source_rgb(*_m(c, (.02, .03, .05), .6)); cr.fill()
                if e["lampes"] > .05: _halo(cr, X - u * .3, Y - u * .4, u * 4.5, (1, .76, .42), .30 * e["lampes"]); cr.set_source_rgba(1, .84, .55, .95 * e["lampes"]); cr.rectangle(X - u * .62, Y - u * .72, u * .5, u * .55); cr.rectangle(X + u * .15, Y - u * .72, u * .5, u * .55); cr.fill()
        if i < 4:                                                    # la brume au creux des vallées
            y = BASES[i] * H; f = .20 + .55 * e["brume"]; g = cairo.LinearGradient(0, y - H * .05, 0, y + H * .13); g.add_color_stop_rgba(0, *bas, 0); g.add_color_stop_rgba(.75, *bas, f * (1 - i * .16)); g.add_color_stop_rgba(1, *bas, 0); cr.set_source(g); cr.save(); cr.set_operator(cairo.OPERATOR_ATOP); cr.rectangle(0, y - H * .05, W, H * .18); cr.fill(); cr.restore()
    return s

def nuage(i, e, L=640):
    """Un nuage doux de L pixels de large, à agrandir : le flou ne se voit pas, la mémoire si."""
    H = L * 3 // 8; s, cr = _surface(L, H); r = random.Random(90 + i); c = e["pal"][2]; o = _m(c, e["pal"][0][1], .45)
    for passe, (coul, dy, a) in enumerate(((o, .07, .20), (c, 0, .22))):
        r.seed(90 + i)
        for _ in range(46):
            u = r.random(); x = L * (.14 + .72 * u); env = math.sin(math.pi * u) ** .8; y = H * (.62 - .30 * env * r.random() + dy); R = L * (.045 + .075 * env * r.random())
            g = cairo.RadialGradient(x, y, 0, x, y, R); g.add_color_stop_rgba(0, *coul, a); g.add_color_stop_rgba(.55, *coul, a * .55); g.add_color_stop_rgba(1, *coul, 0); cr.set_source(g); cr.arc(x, y, R, 0, 7); cr.fill()
    return s
def nuages(e):
    """[(modèle, x de départ, y, largeur, opacité, vitesse)] en fraction d'écran."""
    r = random.Random(4); n = 3 + round(e["couvert"] * 11); v = .0012 + min(60, e["vent"]) * .00011
    return [(k % 4, k * .618 % 1.3, .03 + .36 * r.random() ** 1.2, .22 + .26 * r.random(), (.35 + .5 * r.random()) * (.75 + .25 * e["couvert"]), v * (.6 + .8 * r.random())) for k in range(n)]

def tuile(sorte, proche=False, n=512):
    """Pluie ou neige sur un carreau qui se répète sans couture."""
    s, cr = _surface(n, n); r = random.Random(3 + proche)
    for _ in range((26 if proche else 46) if sorte == "pluie" else (22 if proche else 44)):
        x, y = r.random() * n, r.random() * n; t = 1.6 if proche else 1
        for dx in (-n, 0, n):
            for dy in (-n, 0, n):
                if sorte == "pluie": cr.move_to(x + dx, y + dy); cr.line_to(x + dx - 2.2 * t, y + dy + 17 * t); cr.set_line_width(.7 * t); cr.set_source_rgba(.86, .92, 1, .34 if proche else .22); cr.stroke()
                else: cr.arc(x + dx, y + dy, (1.1 + 1.1 * (hash((x, y)) % 100) / 100) * t, 0, 7); cr.set_source_rgba(1, 1, 1, .8 if proche else .55); cr.fill()
    return s

def image(e, chemin, W=1920, H=1080):
    """Le paysage en une image fixe : écran de connexion, verrou, PC sans carte graphique."""
    s = ciel(e, W, H); cr = cairo.Context(s)
    for m, x, y, l, a, _v in nuages(e): n = nuage(m, e); k = l * W / n.get_width(); cr.save(); cr.translate((x % 1.3 - .3) * W, y * H); cr.scale(k, k); cr.set_source_surface(n, 0, 0); cr.paint_with_alpha(a); cr.restore()
    cr.set_source_surface(relief(e, W, H), 0, 0); cr.paint()
    for so in ("pluie", "neige"):
        if e[so]: cr.set_source_surface(tuile(so), 0, 0); cr.get_source().set_extend(cairo.EXTEND_REPEAT); cr.paint_with_alpha(e[so])
    os.makedirs(os.path.dirname(chemin), exist_ok=True); t = "%s.%d.tmp" % (chemin, random.randrange(10 ** 9)); s.write_to_png(t); os.replace(t, chemin); return chemin
