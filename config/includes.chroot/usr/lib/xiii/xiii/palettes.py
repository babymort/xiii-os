# OS XIII — palettes : liste des thèmes, leurs couleurs, calculs de contraste, thème selon l'heure ou le fond d'écran.
# theme.py reprend tout ce qui est ici : les autres programmes écrivent toujours « theme.palette(…) ».
# Application développée par Matthieu Lamotte.
import os, re
from . import glace as GLACE, relief as RELIEF

LUCIDE = next((d for d in (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "partage", "lucide"),) if os.path.isdir(d)), "/usr/share/xiii/lucide")          # « partage » : dans les applis pour Windows
ACCENTS = [("Cuivre XIII", "#f0b378"), ("Ambre", "#f5a623"), ("Corail", "#ff7a59"), ("Rouge régie", "#e57373"),
           ("Framboise", "#e05a8a"), ("Prune", "#ba68c8"), ("Lavande", "#9fa8ff"), ("Bleu", "#4fc3f7"),
           ("Océan", "#3d8bfd"), ("Turquoise", "#26c6b5"), ("Vert", "#81c784"), ("Citron", "#d4e157"),
           ("Ardoise", "#b0bec5"), ("Blanc", "#f2f2f2")]
# Thèmes de la Suite XIII (mêmes noms et couleurs que ⚙️ › Affichage › Thème de la suite)
THEMES = [("studio", "Studio", "Clair et sobre : surfaces blanches, gris doux, ombres légères, une seule couleur d'accent"),
          ("studionuit", "Studio nuit", "Le Studio en sombre : gris profonds, surfaces élevées, même calme"),
          ("studioauto", "Studio auto", "Studio le jour, Studio nuit le soir (lever et coucher du soleil)"),
          ("glace", "Glace", "Verre pastel : surfaces translucides, bords lumineux, pastilles et dégradé d'accent"),
          ("glacenuit", "Glace nuit", "Le Glace en bleu nuit, reflets lilas"),
          ("glaceauto", "Glace auto", "Glace le jour, Glace nuit le soir (lever et coucher du soleil)"),
          ("relief", "Relief", "Neumorphisme : tout est taillé dans la même matière, les boutons ressortent, les champs se creusent"),
          ("reliefnuit", "Relief nuit", "Graphite en relief, boutons orange qui luisent, lueur chaude"),
          ("reliefauto", "Relief auto", "Relief le jour, Relief nuit le soir (lever et coucher du soleil)"),
          ("sombre", "Sombre", "Verre sombre, lueur cuivre — le thème signature de la suite"),
          ("verre", "Verre XIII", "Verre liquide : panneaux translucides, reflets irisés, mouvements doux — ambre et brun XIII"),
          ("clair", "Clair", "Papier chaud, verre beige, lueur ambre"),
          ("auto", "Auto", "Clair le jour, sombre la nuit (lever et coucher du soleil)"),
          ("sobre", "Sobre", "Noir mat, lignes fines, sans verre ni lueur"),
          ("sobrec", "Sobre clair", "Le Sobre en blanc cassé"),
          ("w2k", "Win 2000", "Gris classique, bleu marine, angles droits"),
          ("xp", "Win XP", "Beige Luna, bleu XP"),
          ("mac9", "Mac OS 9", "Platinum gris et violet-bleu"),
          ("onze", "Façon Windows 11", "Barre des tâches centrée, menu Démarrer, fenêtres et icônes à la manière de Windows 11 (clair ou sombre)"),
          ("macos", "Façon macOS", "Barre des menus, Dock, Launchpad, Spotlight et fenêtres à pastilles à la manière de macOS (clair ou sombre)"),
          ("cyber", "Cyberpunk", "Nuit violette, néons cyan et rose"),
          ("term", "Terminal", "Phosphore vert sur noir"),
          ("gb", "Game Boy", "Quatre verts, pixels"),
          ("regie", "Régie nuit", "Rouge sur noir : ne fatigue pas les yeux en régie"),
          ("soleil", "Plein soleil", "Contraste maximal, lisible en extérieur"),
          ("rainbow", "Rainbow", "Nuit violette, barre arc-en-ciel"),
          ("sepia", "Pellicule", "Sépia, papier, machine à écrire"),
          ("colloid", "Colloid XIII", "Rond et doux, ombres légères, tons bleu-gris"),
          ("encre", "Encre", "Noir profond, texte blanc cassé, accent rouge tally : régie et écrans OLED"),
          ("papier", "Papier", "Clair chaud et très contrasté : bureautique, devis, lecture"),
          ("perso", "Thème perso", "Vos couleurs, vos arrondis, vos ombres")]
NOMS_THEMES = {k: n for k, n, _ in THEMES}

# fond, panneau, carte, carte2, texte, atténué, bord, accent imposé (None = couleur d'accent choisie), arrondi, police, verre, effet
SKINS = {
    # Studio (déc. 2026) : à la manière d'Apple — neutres froids, surfaces élevées par l'ombre plutôt que par le trait,
    # un seul accent (citron) réservé aux pastilles et compteurs ; boutons principaux en encre
    "studio": dict(fond="#ececef", panneau="#f7f7f8", carte="#ffffff", carte2="#f4f4f6", texte="#111113", attenue="#636369", bord="rgba(0,0,0,0.07)",
                   acc=None, r=16, plat=True, clair=True, police="Inter", studio=True, acc_defaut="#c8ef3f", encre="#111113"),
    "studionuit": dict(fond="#0b0b0d", panneau="#161618", carte="#1c1c1f", carte2="#232327", texte="#f2f2f4", attenue="#98989f", bord="rgba(255,255,255,0.08)",
                       acc=None, r=16, plat=True, police="Inter", studio=True, acc_defaut="#c8ef3f", encre="#f2f2f4"),
    "glace": GLACE.CLAIR, "glacenuit": GLACE.NUIT,          # Glace (25/12) : même disposition que le Studio, habillage de verre pastel
    "relief": RELIEF.JOUR, "reliefnuit": RELIEF.NUIT,      # Relief (01/01) : même disposition, neumorphisme
    "sombre": dict(fond="#1e1e1e", panneau="#1c1b1a", carte="#2a2928", carte2="#232221", texte="#eee9e3", attenue="#9b938a", bord="rgba(255,255,255,0.08)", acc=None, r=12, verre=True),
    "verre": dict(fond="#17120e", panneau="#1d1712", carte="#2a221b", carte2="#221b15", texte="#f3ece4", attenue="#a89a8b", bord="rgba(255,236,214,0.14)", acc=None, r=12, verre=True, liquide=True),
    "clair": dict(fond="#eef0f2", panneau="#faf9f7", carte="#ffffff", carte2="#f3f1ee", texte="#1d1b19", attenue="#6d675f", bord="rgba(0,0,0,0.14)", acc=None, r=12, verre=True, clair=True),
    "sobre": dict(fond="#0e0f12", panneau="#121317", carte="#16171b", carte2="#121317", texte="#ececee", attenue="#a3a6ad", bord="#2a2c32", acc=None, r=8, plat=True),
    "sobrec": dict(fond="#f6f5f2", panneau="#ffffff", carte="#ffffff", carte2="#f1efeb", texte="#1b1c1f", attenue="#555960", bord="#d5d1c9", acc=None, r=8, plat=True, clair=True),
    "w2k": dict(fond="#3a6ea5", panneau="#d4d0c8", carte="#e4e1da", carte2="#d4d0c8", texte="#000000", attenue="#404040", bord="#808080", acc="#0a246a", r=0, plat=True, clair=True, police="Tahoma"),
    "xp": dict(fond="#ece9d8", panneau="#fffffe", carte="#ffffff", carte2="#f4f3ee", texte="#000000", attenue="#555555", bord="#7f9db9", acc="#0a5fd8", r=6, plat=True, clair=True, police="Tahoma"),
    "mac9": dict(fond="#dddddd", panneau="#eeeeee", carte="#f4f4f4", carte2="#e4e4e4", texte="#000000", attenue="#555555", bord="#888888", acc="#3333cc", r=2, plat=True, clair=True),
    "cyber": dict(fond="#0d0221", panneau="#140533", carte="#1d0a45", carte2="#150638", texte="#e0f7ff", attenue="#8b7fb8", bord="rgba(255,42,109,0.55)", acc="#05d9e8", acc2="#ff2a6d", r=4, verre=True, police="Rajdhani", neon=True),
    "term": dict(fond="#000000", panneau="#030a03", carte="#061206", carte2="#020802", texte="#33ff66", attenue="#1a9e3c", bord="#1f7a35", acc="#33ff66", r=0, plat=True, police="IBM Plex Mono", phosphore=True),
    "gb": dict(fond="#9bbc0f", panneau="#8bac0f", carte="#9bbc0f", carte2="#8bac0f", texte="#0f380f", attenue="#306230", bord="#0f380f", acc="#0f380f", r=0, plat=True, clair=True, police="Pixelify Sans", pixel=True),
    "regie": dict(fond="#000000", panneau="#0a0000", carte="#140000", carte2="#0a0000", texte="#ff3b30", attenue="#992018", bord="#5a0f0a", acc="#ff3b30", r=8, plat=True),
    "soleil": dict(fond="#ffffff", panneau="#ffffff", carte="#ffffff", carte2="#f2f2f2", texte="#000000", attenue="#222222", bord="#000000", acc="#0033cc", r=6, plat=True, clair=True, fort=True),
    "rainbow": dict(fond="#1a1033", panneau="#241747", carte="#2e1f5a", carte2="#261a4d", texte="#ffffff", attenue="#bfb2e6", bord="#7d5fd6", acc="#ffd166", r=12, verre=True, arcenciel=True),
    "colloid": dict(fond="#1e2129", panneau="#242832", carte="#2b303b", carte2="#262a34", texte="#e8ebf2", attenue="#9aa3b5", bord="rgba(255,255,255,0.07)", acc="#5b9bd5", r=14, plat=True),
    "encre": dict(fond="#000000", panneau="#0a0a0a", carte="#111111", carte2="#0c0c0c", texte="#f2efe9", attenue="#8c8780", bord="#1f1f1f", acc="#e5484d", r=8, plat=True),
    "papier": dict(fond="#f3efe6", panneau="#fbf8f2", carte="#ffffff", carte2="#f4efe5", texte="#1a1714", attenue="#4f4943", bord="#d8d0c2", acc="#b4561a", r=8, plat=True, clair=True),
    "sepia": dict(fond="#e9dcc2", panneau="#f4ead6", carte="#fbf5e8", carte2="#eadcbf", texte="#3b2a1a", attenue="#7a6248", bord="#b49a74", acc="#8a4b14", r=4, plat=True, clair=True, police="Courier Prime"),
}
from . import imitation as IMIT
SKINS.update(IMIT.SKINS)
# thème perso : départs identiques à la suite (⚙️ › Affichage › Thème perso)
DEPARTS = [
    dict(name="Minuit bleu", bg="#0d1320", panel="#16203a", text="#e6ecf7", accent="#4fc3f7", radius="m", shadow="m", glass=0),
    dict(name="Forêt", bg="#0e1612", panel="#17241d", text="#e4efe7", accent="#81c784", radius="l", shadow="m", glass=0),
    dict(name="Ardoise", bg="#16181c", panel="#202329", text="#e8e9ec", accent="#b0bec5", radius="s", shadow="s", glass=0),
    dict(name="Prune", bg="#150f18", panel="#221a27", text="#f0e8f3", accent="#ba68c8", radius="l", shadow="l", glass=.12),
    dict(name="Papier", bg="#f4f1ea", panel="#ffffff", text="#2a2620", accent="#c56f1e", radius="m", shadow="s", glass=0),
    dict(name="Studio", bg="#0a0a0a", panel="#141414", text="#f2f2f2", accent="#e57373", radius="s", shadow="l", glass=0)]


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def rgb_hex(r, g, b):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in (r, g, b))

def melange(a, b, t):
    A, B = hex_rgb(a), hex_rgb(b)
    return rgb_hex(*(A[i] + (B[i] - A[i]) * t for i in range(3)))

def lum(h):
    r, g, b = hex_rgb(h); return (0.299 * r + 0.587 * g + 0.114 * b) / 255

def sur_accent(a):
    return "#1a1a1a" if lum(a) > .55 else "#ffffff"

def contraste(a, b):
    """Rapport de contraste WCAG entre deux couleurs #rrggbb."""
    def L(h):
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = (x / 255 for x in hex_rgb(h)); return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    x, y = sorted((L(a), L(b)), reverse=True); return (x + 0.05) / (y + 0.05)

def lisible(c, fond, mini=4.5):
    """Assombrit (fond clair) ou éclaircit (fond sombre) la couleur jusqu'à un contraste lisible sur le fond."""
    if not (c.startswith("#") and fond.startswith("#")): return c
    vers = "#000000" if lum(fond) > .5 else "#ffffff"
    for i in range(21):
        x = melange(c, vers, i * .05)
        if contraste(x, fond) >= mini: return x
    return vers

def rgba(h, a):
    r, g, b = hex_rgb(h); return "rgba(%d,%d,%d,%s)" % (r, g, b, a)


def jour():
    """Vrai entre le lever et le coucher du soleil (thème Auto), d'après la position météo ; sinon 7 h – 19 h."""
    import datetime, math
    try:                                                   # heures fixes choisies (Paramètres › Personnalisation) : « 07:30-19:00 »
        from . import config
        h = config.charger().get("theme_heures") or ""
        if re.fullmatch(r"\d\d:\d\d-\d\d:\d\d", h):
            n = datetime.datetime.now().strftime("%H:%M"); a, b = h.split("-")
            return a <= n < b
    except Exception: pass
    try:
        from . import config
        c = config.charger(); lat, lon = float(c.get("meteo_lat", 48.85)), float(c.get("meteo_lon", 2.35))
        n = datetime.datetime.now(datetime.timezone.utc); j = n.timetuple().tm_yday
        decl = 23.44 * math.sin(math.radians(360 / 365 * (j - 81)))
        h = math.degrees(math.acos(max(-1, min(1, -math.tan(math.radians(lat)) * math.tan(math.radians(decl))))))
        midi = 12 - lon / 15
        heure = n.hour + n.minute / 60
        return midi - h / 15 <= heure <= midi + h / 15
    except Exception:
        return 7 <= datetime.datetime.now().hour < 19


def _leger():
    """Édition légère ou PC sans carte 3D : pas d'ombres de fenêtres (rendu logiciel)."""
    try:
        if open("/etc/xiii/edition").read().strip() == "leger": return True
    except OSError: pass
    return bool(os.environ.get("WLR_RENDERER") == "pixman")

_ACC_FOND = {}
def accent_du_fond(chemin, clair=False):
    """Couleur d'accent tirée du fond d'écran : teinte vive la plus présente (pixels saturés pondérés),
    ramenée à une luminosité qui reste lisible sur le thème (clair ou sombre)."""
    import colorsys
    try: cle = (chemin, os.path.getmtime(chemin), clair)
    except OSError: return None
    if cle in _ACC_FOND: return _ACC_FOND[cle]
    try:
        from gi.repository import GdkPixbuf
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(chemin, 64, 64, False)
    except Exception:
        return None
    px, n, rs = pb.get_pixels(), pb.get_n_channels(), pb.get_rowstride()
    bacs = [0.0] * 36; somme = [[0.0, 0.0, 0.0] for _ in range(36)]
    for y in range(pb.get_height()):
        for x in range(pb.get_width()):
            i = y * rs + x * n; r, g, b = px[i] / 255, px[i + 1] / 255, px[i + 2] / 255
            h, l, sat = colorsys.rgb_to_hls(r, g, b)
            if sat < .25 or l < .12 or l > .92: continue
            poids = sat * (1 - abs(l - .5) * 1.4)
            k = int(h * 36) % 36; bacs[k] += poids
            somme[k][0] += h * poids; somme[k][1] += sat * poids; somme[k][2] += l * poids
    if max(bacs) < 1:          # fond presque gris : accent XIII par défaut
        _ACC_FOND[cle] = None; return None
    k = max(range(36), key=lambda i: bacs[i] + .5 * (bacs[i - 1] + bacs[(i + 1) % 36]))
    h, sat = somme[k][0] / bacs[k], min(.85, max(.55, somme[k][1] / bacs[k]))
    l = .42 if clair else .66
    r, g, b = colorsys.hls_to_rgb(h, l, sat)
    hx = "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
    _ACC_FOND[cle] = hx; return hx

def theme_effectif(cfg):
    t = cfg.get("theme", "sombre")
    if t == "auto": return "clair" if jour() else "sombre"
    if t == "studioauto": return "studio" if jour() else "studionuit"
    if t == "glaceauto": return "glace" if jour() else "glacenuit"
    if t == "reliefauto": return "relief" if jour() else "reliefnuit"
    if t in IMIT.DISPOSITIONS: return IMIT.variante(t, cfg, jour)
    return t if (t in SKINS or t == "perso") else "sombre"


def imitation(cfg):
    """« onze », « macos » ou None : le bureau imite-t-il Windows 11 ou macOS ?"""
    return IMIT.de(cfg.get("theme"))


def skin_perso(cfg):
    c = cfg.get("theme_perso") or DEPARTS[0]
    bg, pan, tx = c.get("bg", "#0d1320"), c.get("panel", "#16203a"), c.get("text", "#e6ecf7")
    clair = lum(bg) > .55
    return dict(fond=bg, panneau=pan, carte=melange(pan, tx, .05), carte2=melange(pan, bg, .35), texte=tx, attenue=rgba(tx, .62),
                bord=rgba(tx, .16 if clair else .12), acc=c.get("accent"), r={"s": 3, "m": 8, "l": 16}.get(c.get("radius", "m"), 8),
                verre=float(c.get("glass", 0) or 0) > 0, plat=float(c.get("glass", 0) or 0) == 0, clair=clair, ombre_niv=c.get("shadow", "m"))


def palette(cfg):
    t = theme_effectif(cfg)
    s = skin_perso(cfg) if t == "perso" else SKINS[t]
    A = s.get("acc") or cfg.get("accent", "#f0b378")
    if (s.get("imitation") or s.get("studio")) and A.lower() == "#f0b378": A = s["acc_defaut"]      # accent d'origine du système imité / du Studio
    if t in ("sobre", "sobrec") and A.lower() == "#f0b378":
        A = "#ff8a3d" if t == "sobre" else "#c2570c"  # accents du thème Sobre de la suite
    A = (cfg.get("accent_modes") or {}).get(cfg.get("mode_bureau")) or A     # accent propre à chaque mode (Production orange, Fiction violet…)
    clair = s.get("clair", False)
    verre = cfg.get("transparence", True) and s.get("verre", False)
    contraste = cfg.get("contraste", False)
    al = (".78" if s.get("liquide") else ".93") if verre else "1"
    p = dict(theme=t, fond=s["fond"], panneau=rgba(s["panneau"], al) if not s["panneau"].startswith("rgba") else s["panneau"], panneau_plein=s["panneau"],
             carte=s["carte"], carte2=s["carte2"], texte=s["texte"], attenue=s["attenue"] if not contraste else s["texte"] if contraste is True else melange(s["attenue"], s["texte"], .5),
             bord=s["bord"] if not contraste else rgba(s["texte"] if s["texte"].startswith("#") else "#888888", .55 if contraste is True else .3),
             survol=rgba("#000000" if clair else "#ffffff", .06), ombre="rgba(60,40,20,0.18)" if clair else "rgba(0,0,0,0.50)",
             accent_texte=lisible(A, s["carte"] if s["carte"].startswith("#") else s["fond"]), clair=clair)
    # textes atténués toujours lisibles (ZZ : Régie nuit, Game Boy, Pellicule étaient sous le seuil)
    if p["attenue"].startswith("#"):
        for f in (s["panneau"], s["carte2"], s["carte"]):
            if f.startswith("#"): p["attenue"] = lisible(p["attenue"], f)
    p.update(accent=A, accent_survol=melange(A, "#ffffff", 0.18), sur_accent=sur_accent(A), sobre=bool(s.get("plat")), verre=verre,
             rayon="%dpx" % s["r"], rayon_petit="%dpx" % max(0, s["r"] // 2 + (1 if s["r"] else 0)),
             lueur="none" if not verre else "0 0 48px alpha(%s,0.12)" % A,
             police=s.get("police") or cfg.get("police", "IBM Plex Sans"),
             anim="none" if not cfg.get("animations", True) else "all 220ms cubic-bezier(0.2, 0, 0, 1)" if cfg.get("animations_douces") else "all 150ms ease",
             densite={"compact": .7, "aere": 1.35}.get(cfg.get("densite", "normal"), 1.0),
             fort=s.get("fort", False) or contraste is True, mono=cfg.get("police_mono") or "IBM Plex Mono", phosphore=s.get("phosphore", False), neon=s.get("neon", False), pixel=s.get("pixel", False),
             arcenciel=s.get("arcenciel", False), acc2=s.get("acc2") or melange(A, "#ff7a30", .45), liquide=bool(s.get("liquide")) and cfg.get("animations", True) is not None)
    # glassglow (Sombre, Clair, Cyberpunk, Rainbow, perso vitré) : barres et panneaux en verre teinté de l'accent, lueur ambre
    g1, g2 = melange(A, "#f0b429", .45), melange(A, "#ff8a3d", .45)
    p["pilule"] = "linear-gradient(135deg, %s, %s)" % (g1, g2) if verre else A
    p["pilule_lueur"] = "0 0 18px %s" % rgba(g1, .38) if verre else "none"
    if p["arcenciel"]:
        p["barre_fond"] = "linear-gradient(90deg,#ff595e,#ff924c,#ffca3a,#8ac926,#1982c4,#6a4c93)"
    elif verre and clair:
        p["barre_fond"] = "linear-gradient(180deg, rgba(255,250,240,.92), rgba(246,236,218,.86))"
    elif verre:
        p["barre_fond"] = "linear-gradient(180deg, %s, %s 70%%), %s" % (rgba(g2, .11), rgba(g1, .025), rgba(s["panneau"] if s["panneau"].startswith("#") else "#121010", .86))
    else:
        p["barre_fond"] = s["panneau"]
    p["barre_ligne"] = rgba(g1, .22) if verre else s["bord"]
    p["panneau_verre"] = ("linear-gradient(180deg, %s, transparent 30%%), %s" % (rgba(g2, .06 if not clair else .10), p["panneau"])) if verre else p["panneau"]
    p["imitation"] = None
    if s.get("imitation"): IMIT.retoucher(p, s, rgba)
    p["studio"] = bool(s.get("studio"))
    if p["studio"]:                       # Studio : pas de dégradés ni de lueurs, l'accent ne colore que les pastilles
        e = s["encre"]; p.update(pilule=e, pilule_lueur="none", sur_encre="#ffffff" if clair else "#111113", barre_fond=rgba(s["panneau"], .86 if clair else .82),
                                 barre_ligne=s["bord"], panneau_verre=s["carte"], panneau=s["carte"], accent_texte=s["texte"],         # icônes et libellés « accent » en encre
                                 ombre="rgba(0,0,0,0.10)" if clair else "rgba(0,0,0,0.55)", lueur="none", survol=rgba("#000000" if clair else "#ffffff", .045))
        if s.get("glace"):                # Glace : l'encre laisse la place à l'accent, toujours lisible sur blanc comme sur le verre
            p.update(glace=True, pilule=A, sur_encre=sur_accent(A), panneau=s["panneau"], accent_haut=melange(A, "#ffffff", .04 if sur_accent(A) == "#ffffff" else .28), accent_bas=melange(A, "#1b1460", .16) if sur_accent(A) == "#ffffff" else A,
                     accent_lien=lisible(A, s["fond"]), ombre="rgba(60,70,130,0.18)" if clair else "rgba(4,6,20,0.55)", survol=rgba(s["texte"], .06))
        if s.get("relief"):               # Relief : l'accent sert aux boutons principaux et aux choix en cours
            p.update(relief=True, pilule=A, sur_encre=sur_accent(A), panneau=s["panneau"], accent_haut=melange(A, "#ffffff", .04 if sur_accent(A) == "#ffffff" else .22), accent_bas=A, accent_lien=lisible(A, s["carte2"]), barre_fond=s["panneau"])
        p["couleur_forte"] = bool(s.get("glace") or s.get("relief"))
    return p
