# OS XIII — thèmes (Sombre, Clair, Sobre), couleur d'accent, CSS du bureau et des Paramètres,
# application du thème au reste du système (GTK3/4, fenêtres labwc, verrouillage).
# Application développée par Matthieu Lamotte.
import os, subprocess, re
from gi.repository import GLib, Gdk, GdkPixbuf
from . import glace as GLACE

LUCIDE = "/usr/share/xiii/lucide"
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
    return p


def css_prod(p):
    """Mode Production (prod.py) : colonne de navigation et cartes du tableau de bord, pour tous les thèmes."""
    c = p["clair"]; st = p.get("studio")
    o1 = ("0 1px 2px rgba(0,0,0,.04), 0 8px 24px rgba(0,0,0,.06)" if c else "0 1px 0 rgba(255,255,255,.04) inset, 0 10px 30px rgba(0,0,0,.45)") if st else "none"
    o2 = ("0 1px 2px rgba(0,0,0,.05), 0 20px 48px rgba(0,0,0,.12)" if c else "0 24px 60px rgba(0,0,0,.6)") if st else "none"
    e = p.get("pilule", p["accent"]); se = p.get("sur_encre", sur_accent(p["accent"]))
    survol = p.get("survol") or ("rgba(0,0,0,.045)" if c else "rgba(255,255,255,.05)")
    carte2 = p.get("carte2", p["carte"]); R = "20px" if st else p["rayon"]; r = "14px" if st else p["rayon_petit"]
    vert, rouge = ("#248a3d", "#d70015") if c else ("#30d158", "#ff453a")          # contraste ≥ 3:1 sur les cartes (non-texte)
    focus = "alpha(%s, .55)" % p["texte"] if st else p["accent"]
    return f"""
.prod-nav {{ background: {p['carte'] if st else p.get('panneau_verre', p['carte'])}; border-right: 1px solid {p['bord']}; padding: 16px 12px 12px 12px; }}
.prod-espace {{ border-radius: 12px; padding: 6px 8px; background: transparent; border: none; box-shadow: none; }}
.prod-espace:hover {{ background: {survol}; }}
.prod-logo {{ background: {e}; color: {se}; border-radius: 10px; font-weight: 700; font-size: 13px; }}
.prod-avatar {{ border-radius: 999px; background: {carte2}; border: 1px solid {p['bord']}; color: {p['texte']}; font-weight: 600; font-size: 12px; }}
.prod-item {{ border-radius: 10px; padding: 5px 10px; background: transparent; border: none; box-shadow: none; min-height: 30px; }}
.prod-item:hover {{ background: {survol}; }}
.prod-item.actif {{ background: {survol}; }}
.prod-item.actif label {{ font-weight: 600; color: {p['texte']}; }}
.prod-titre-section {{ font-family: "{p['mono']}", monospace; font-size: 10px; letter-spacing: 1.6px; color: {p['attenue']}; margin: 16px 10px 4px 10px; }}
.prod-compte {{ font-size: 12px; color: {p['attenue']}; }}
.prod-compte.compteur {{ background: {p['accent']}; color: {sur_accent(p['accent'])}; border-radius: 999px; padding: 0 7px 1px 7px; font-weight: 600; min-height: 18px; min-width: 6px; }}
.prod-pied {{ border-top: 1px solid {p['bord']}; padding-top: 12px; padding-left: 6px; }}
.recherche {{ border-radius: 10px; }}
.fil {{ font-family: "{p['mono']}", monospace; font-size: 11px; letter-spacing: 1.6px; color: {p['attenue']}; }}
.w-carte {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {R}; box-shadow: {o1}; padding: 18px 18px 16px 18px; }}
.w-titre {{ font-weight: 600; font-size: 15px; }}
.w-grand {{ font-size: 22px; font-weight: 600; letter-spacing: -0.4px; }}
.w-ligne {{ border-radius: {r}; padding: 12px 14px; background: {p['carte']}; border: 1px solid {p['bord']}; box-shadow: {'0 1px 2px rgba(0,0,0,.04)' if st and c else 'none'}; }}
button.w-ligne:hover, button.w-tuile:hover, button.w-kv:hover {{ background: {survol}; }}
.w-ligne.fait {{ background: transparent; box-shadow: none; border-color: transparent; padding: 6px 14px; }} .w-ligne.fait label {{ color: {p['attenue']}; }}
.w-tuile {{ border-radius: {r}; padding: 14px 6px 10px 6px; background: {carte2}; border: 1px solid transparent; box-shadow: none; }}
.w-tc {{ font-family: "{p['mono']}", monospace; font-size: 54px; font-weight: 600; letter-spacing: -1px; }}
.w-outil {{ border-radius: {r}; padding: 14px 16px; background: {carte2}; border: 1px solid transparent; box-shadow: none; min-height: 64px; }}
button.w-outil:hover {{ background: {survol}; }}
.w-bus {{ min-width: 40px; min-height: 36px; border-radius: 10px; background: {carte2}; border: 1px solid {p['bord']}; box-shadow: none; font-weight: 600; font-feature-settings: "tnum"; }}
.w-bus.large {{ padding: 0 18px; }} .w-camera {{ padding: 10px 14px; min-width: 96px; }}
.w-bus.pgm {{ background: {rouge}; border-color: {rouge}; color: #ffffff; }} .w-bus.pgm label {{ color: #ffffff; }}
.w-bus.pvw {{ background: {vert}; border-color: {vert}; color: #ffffff; }} .w-bus.pvw label {{ color: #ffffff; }}
.w-code, .w-code text {{ font-family: "{p['mono']}", monospace; font-size: 13px; }}
.w-console, .w-console text {{ background: {carte2}; font-family: "{p['mono']}", monospace; font-size: 12px; border-radius: 12px; }}
.w-note textview, .w-note textview text, .w-carte > scrolledwindow textview.w-saisie text {{ background: transparent; color: {p['texte']}; }}
.w-edition > .w-carte {{ border: 1.5px dashed alpha({p['texte']}, .35); }}
.w-outils-edition {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: 999px; padding: 2px 4px; }}
.w-outils-edition button {{ min-height: 28px; min-width: 28px; padding: 0; border-radius: 999px; }}
.w-alerte {{ color: {rouge}; font-weight: 600; }}
.w-kv {{ border-radius: 8px; padding: 7px 4px; background: transparent; border: none; border-bottom: 1px solid {p['bord']}; box-shadow: none; }}
.w-id {{ font-family: "{p['mono']}", monospace; font-size: 11px; color: {p['attenue']}; }}
.accent-texte {{ color: {p['accent_texte']}; }}
.w-cle {{ font-size: 13px; color: {p['attenue']}; }} .w-val {{ font-size: 13px; font-weight: 500; }}
.w-note {{ background: {carte2}; border-radius: 12px; padding: 10px 12px; border: 1px solid {p['bord']}; }}
.w-point {{ min-width: 18px; min-height: 18px; border-radius: 999px; }}
.w-point.petit-point {{ min-width: 8px; min-height: 8px; margin-top: 5px; }}
.w-point.ok {{ background: {vert}; }} .w-point.ko {{ background: {rouge}; }} .w-point.attente {{ background: transparent; border: 1.5px solid {p['attenue']}; }}
.w-chiffre {{ font-size: 34px; font-weight: 600; letter-spacing: -1px; }}
.puce-accent {{ background: {p['accent']}; border-radius: 6px; padding: 1px 9px 3px 9px; color: {sur_accent(p['accent'])}; font-weight: 600; font-size: 12px; }}
.puce-neutre {{ background: alpha(currentColor, .07); border-radius: 6px; padding: 1px 9px 3px 9px; font-weight: 600; font-size: 12px; }}
.w-carte button:focus-visible, .prod-nav button:focus-visible, .w-carte checkbutton:focus-visible, .w-carte textview:focus-within {{ outline: 2px solid {focus}; outline-offset: 2px; }}
.w-carte button.plat, .w-carte button.fantome, .w-carte button.pilule {{ min-height: 32px; }}
.prod-nav.etroite {{ padding: 16px 8px 12px 8px; }}
.prod-nav.etroite .prod-item, .prod-nav.etroite .prod-espace {{ padding: 8px; }}
.lanceur-tuile {{ border-radius: 12px; padding: 10px 4px 8px 4px; background: transparent; border: none; box-shadow: none; }}
.lanceur-tuile:hover {{ background: {survol}; }}
.lanceur-grille {{ margin-top: 6px; }}
menubutton.pilule > button {{ background: {e}; color: {se}; border-radius: 999px; padding: 7px 16px; font-weight: 600; border: none; box-shadow: none; min-height: 32px; }}
menubutton.pilule > button label {{ color: {se}; }}
.w-date {{ font-size: 52px; font-weight: 600; letter-spacing: -2px; }}
.w-saisie, .w-saisie text {{ background: {carte2}; border-radius: 12px; }}
.w-saisie {{ border: 1px solid {p['bord']}; }}
.w-puce {{ border-radius: 999px; padding: 3px 12px; min-height: 28px; background: transparent; border: 1px solid {p['bord']}; box-shadow: none; font-size: 12px; }}
.w-puce:checked {{ background: {e}; color: {se}; border-color: {e}; }} .w-puce:checked label {{ color: {se}; }}
.w-carte checkbutton check {{ background: transparent; border: 1.5px solid alpha({p['texte']}, .35); box-shadow: none; }}
.w-carte checkbutton check:checked {{ background: {e}; border-color: {e}; color: {se}; }}
.w-jour {{ border-radius: {r}; padding: 10px 12px; background: {carte2}; border: 1px solid transparent; box-shadow: none; min-height: 96px; }}
.w-jour > box {{ min-width: 0; }}
.w-jour.aujourdhui {{ background: {p['carte']}; border-color: {p['texte']}; }}
.w-jour-n {{ font-size: 22px; font-weight: 600; letter-spacing: -0.5px; }}
.fait-barre {{ text-decoration: line-through; color: {p['attenue']}; }}
.w-cran {{ min-width: 6px; min-height: 14px; border-radius: 3px; }}
.w-cran.plein {{ background: {e}; }} .w-cran.vide {{ background: alpha({p['texte']}, .08); }}
progressbar.w-progres trough {{ min-height: 6px; border-radius: 999px; background: {carte2}; }}
progressbar.w-progres progress {{ min-height: 6px; border-radius: 999px; background: {e}; }}
"""


def css_studio(p):
    """Couche « Studio » : posée après le CSS commun et celui du bureau quand le thème Studio est actif."""
    if not p.get("studio"): return ""
    c = p["clair"]; e = "#111113" if c else "#f2f2f4"; se = "#ffffff" if c else "#111113"
    o1 = "0 1px 2px rgba(0,0,0,.04), 0 8px 24px rgba(0,0,0,.06)" if c else "0 1px 0 rgba(255,255,255,.04) inset, 0 10px 30px rgba(0,0,0,.45)"
    o2 = "0 1px 2px rgba(0,0,0,.05), 0 20px 48px rgba(0,0,0,.12)" if c else "0 1px 0 rgba(255,255,255,.05) inset, 0 24px 60px rgba(0,0,0,.6)"
    mute = "#f2f2f4" if c else "#2a2a2e"; mute_h = "#e8e8eb" if c else "#323236"
    return f"""
/* ---------------------------------------------------------------- Studio */
button:focus-visible, checkbutton:focus-visible, switch:focus-visible, dropdown:focus-visible, scale:focus-visible, row:focus-visible, flowboxchild:focus-visible {{ outline: 2px solid alpha({p['texte']}, .55); outline-offset: 2px; }}
window {{ font-feature-settings: "cv11", "ss01"; }}
.titre-astoria, .page-titre, .hero-grand, .panneau-titre, .nav-titre, .haut-logo {{ font-family: Inter, "Inter Display", sans-serif; font-weight: 600; letter-spacing: -0.4px; color: {p['texte']}; }}
.grand-titre {{ font-size: 30px; font-weight: 600; letter-spacing: -0.8px; }}
.hero-titre {{ font-size: 30px; font-weight: 600; letter-spacing: -0.8px; }}
.surtitre, .fil {{ font-family: "{p['mono']}", monospace; font-size: 11px; letter-spacing: 1.6px; font-weight: 500; color: {p['attenue']}; }}
.section {{ font-family: "{p['mono']}", monospace; font-size: 11px; letter-spacing: 1.4px; font-weight: 500; color: {p['attenue']}; text-transform: uppercase; }}
.attenue, .attenue label {{ color: {p['attenue']}; }}
.panneau, .toast, popover > contents {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: 18px; box-shadow: {o2}; }}
.carte, .notif, .tuile-mode, .hero-prod, .carte-kanban, .studio-bloc, .reglage, .widget, .carte-style, .volet-tete {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: 16px; box-shadow: {o1}; }}
.tuile-mode:hover, .carte-kanban:hover {{ border-color: {p['bord']}; background: {p['carte2']}; box-shadow: {o2}; }}
.colonne-kanban {{ background: {mute}; border: none; border-radius: 16px; }}
button.pilule {{ background: {e}; color: {se}; border-radius: 999px; padding: 7px 16px; font-weight: 600; box-shadow: none; border: none; }}
button.pilule label, button.pilule image {{ color: {se}; }}
button.pilule:hover {{ background: {'#2a2a2e' if c else '#ffffff'}; }}
button.fantome {{ background: {mute}; border: none; border-radius: 999px; padding: 6px 14px; box-shadow: none; }}
button.fantome label, button.fantome image {{ color: {p['texte']}; }}
button.fantome:hover {{ background: {mute_h}; }}
button.plat:hover, button.ligne:hover, button.tb:hover, button.hb:hover {{ background: {p['survol']}; }}
button.ligne.sel, button.nav-item.sel, .rail-btn.actif {{ background: {p['carte']}; box-shadow: {o1}; }}
button.ligne.sel label, button.nav-item.sel label {{ color: {p['texte']}; font-weight: 600; }}
entry, spinbutton, dropdown > button, .champ, .recherche {{ background: {mute}; border: 1px solid transparent; border-radius: 10px; box-shadow: none; }}
entry:focus-within, .recherche:focus-within {{ background: {p['carte']}; border-color: alpha({p['texte']}, .25); box-shadow: 0 0 0 3px alpha({p['texte']}, .08); }}
switch:checked {{ background: {'#34c759' if c else '#30d158'}; }}
checkbutton check {{ border-radius: 999px; min-width: 18px; min-height: 18px; }}
button.tuile {{ background: {mute}; border: none; border-radius: 16px; padding: 12px; min-height: 74px; box-shadow: none; }}
button.tuile:hover {{ background: {mute_h}; border: none; }}
button.tuile.on {{ background: {p['carte']}; border: none; box-shadow: {o1}; }}
button.tuile.on label {{ color: {p['texte']}; }}
.tuile-rond {{ background: {p['carte']}; border-radius: 999px; min-width: 16px; min-height: 30px; padding: 0 7px; }}
button.tuile.on .tuile-rond {{ background: {e}; }}
.tuile-sous {{ color: {p['attenue']}; opacity: 1; }}
.alttab-carte.alttab-sel {{ background: alpha({p['texte']}, .07); border-color: {p['texte']}; }}
.alttab-carte {{ border-radius: 14px; }}
.tuile-fenetre.actif, .vue-active {{ border-color: {p['texte']}; }}
.ligne-curseur {{ background: {mute}; border-radius: 16px; padding: 10px 14px; }}
.pile-notif {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: 16px; box-shadow: {o1}; }}
.pile-notif > .notif {{ background: transparent; border: none; border-radius: 0; box-shadow: none; }}
.pile-notif > .notif + .notif {{ border-top: 1px solid {p['bord']}; }}
.pile-notif > button {{ border-top: 1px solid {p['bord']}; border-radius: 0 0 16px 16px; padding: 8px; }}
checkbutton check:checked {{ background: {p['accent']}; border-color: {p['accent']}; color: #111113; }}
progressbar progress, scale highlight {{ background: {e}; }}
.badge, .badge-nb, .compteur {{ background: {p['accent']}; color: #111113; border-radius: 999px; font-size: 11px; font-weight: 600; min-width: 18px; min-height: 18px; padding: 0 6px; }}
.badge-nb label, .compteur label {{ color: #111113; }}
.barre {{ background: {p['barre_fond']}; border-top: 1px solid {p['bord']}; box-shadow: none; }}
.haut {{ background: {p['barre_fond']}; border-bottom: 1px solid {p['bord']}; }}
.barre-flottante .barre, .barre-dock .barre, .barre-pilule .barre {{ border-radius: 20px; border: 1px solid {p['bord']}; box-shadow: {o2}; }}
button.tb.actif, button.tb.ouvert {{ background: {p['survol']}; }}
.tb-ind {{ background: {p['attenue']}; }} .tb-ind.actif {{ background: {e}; }}
/* barres : indicateurs regroupés en une pastille, comme sur macOS */
.barre-droite {{ background: alpha({p['texte']}, .05); border-radius: 999px; margin: 6px 8px 6px 0; padding: 0 4px; }}
.haut-secteur {{ background: alpha({p['texte']}, .05); border-radius: 999px; padding: 0 4px; margin: 3px 0; }}
button.tb, button.hb {{ border-radius: 999px; }}
/* Alt + Espace façon Spotlight */
.lanceur {{ border-radius: 22px; padding: 14px; }}
.lanceur-spotlight .lanceur-champ, .lanceur-champ, .lanceur-champ:focus-within {{ font-size: 22px; min-height: 52px; background: transparent; border: none; box-shadow: none; outline: none; }}
.lanceur-liste row:selected {{ background: alpha({p['texte']}, .07); }}
.lanceur-section {{ font-family: "{p['mono']}", monospace; font-size: 10px; letter-spacing: 1.6px; color: {p['attenue']}; }}
.lanceur-apercu {{ border-radius: 22px; }}
.timecode, .timecode-geant {{ color: {p['texte']}; background: transparent; }}
.vue-mode {{ background: {p['fond']}; }}
.miniature, picture.miniature {{ border-radius: 12px; }}
window.parametres, .fond-appli {{ background: {p['fond']}; }}
.nav {{ background: {p['fond']}; border-right: none; }}
.volet .onglet.actif {{ background: {p['carte']}; box-shadow: {o1}; }} .volet .onglet.actif label {{ color: {p['texte']}; }}
headerbar {{ background: {p['fond']}; box-shadow: none; border-bottom: 1px solid {p['bord']}; }}
"""

# --------------------------------------------------------------------------------------------- effets propres à certains thèmes
def effets(p):
    e = ""
    if p["phosphore"]: e += "label, entry text {{ text-shadow: 0 0 3px alpha({0},0.45); }}\n".format(p["texte"]).replace("{{", "{").replace("}}", "}")
    if p["fort"]: e += "label { font-weight: 600; }\n"
    if p["neon"]: e += "button.pilule, .panneau, .hero {{ box-shadow: 0 0 14px alpha({0},0.35), 0 0 2px {1}; }}\n".format(p["accent"], p["acc2"]).replace("{{", "{").replace("}}", "}")
    if p["pixel"]: e += "* { -gtk-icon-shadow: none; } label { letter-spacing: 1px; }\n"
    if p.get("liquide"):      # Verre XIII : reflet en haut des surfaces, bord lumineux, ombre douce, boutons qui « respirent »
        e += ("""
.panneau, .carte, .reglage, .hero, .studio-bloc, .tuile-mode, popover > contents, .barre, .haut {{
  border: 1px solid alpha(#ffecd6, .14); box-shadow: inset 0 1px 0 alpha(#ffffff, .10), 0 12px 32px alpha(#000000, .38); }}
.barre, .haut, .panneau, popover > contents {{
  background-image: linear-gradient(118deg, alpha({0}, .12), alpha(#c79bff, .05) 38%, alpha(#7fd3ff, .04) 64%, transparent 85%); }}
button.pilule {{ box-shadow: inset 0 1px 0 alpha(#ffffff, .35), 0 6px 18px alpha({0}, .30); }}
""".format(p["accent"]))
        if p["anim"] != "none":
            e += """
button { transition: transform 220ms cubic-bezier(.2,.8,.2,1), background 220ms ease, box-shadow 220ms ease; }
button:hover { transform: scale(1.03); }
button:active { transform: translateY(1px) scale(.99); }
.tb:hover, .hb:hover, button.plat:hover, button.onglet:hover { transform: none; }
"""
    if p["rayon"] == "0px": e += "button, entry, .reglage, .carte, .panneau, popover > contents { border-radius: 0; }\n"
    return e

# --------------------------------------------------------------------------------------------- CSS commun
def css_commun(p):
    return f"""
* {{ font-family: "{p['police']}", "IBM Plex Sans", sans-serif; }}
{effets(p)}{('.titre-astoria, .page-titre, .hero-grand, .panneau-titre, .nav-titre { font-family: Orbitron, "Space Grotesk", sans-serif; letter-spacing: 1px; }' if p['neon'] else '')}{('.page-titre, .hero-grand, .panneau-titre, .nav-titre { font-family: "Press Start 2P", "Space Grotesk", monospace; font-size: 16px; }' if p['pixel'] else '')}
label {{ color: {p['texte']}; }}
.attenue, .attenue label {{ color: {p['attenue']}; }}
.petit {{ font-size: 13px; }}
.titre-astoria {{ font-family: "Space Grotesk", "Archivo Black", sans-serif; font-weight: 600; letter-spacing: -0.3px; color: {p['accent_texte']}; }}
.accent {{ color: {p['accent_texte']}; }}
.gras {{ font-weight: 600; }}
.vue-mode {{ background: alpha({p['fond']}, .72); }}
.grand-titre {{ font-size: 26px; font-weight: 700; }}
.tuile-mode {{ background: {p['panneau_verre'] if p['verre'] else p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon']}; padding: 18px 10px; min-height: 110px; transition: background 150ms ease, border-color 150ms ease; }}
.tuile-mode:hover, .tuile-mode:focus-visible {{ background: alpha({p['accent']}, .16); border-color: {p['accent']}; }}
.tuile-plus {{ border-style: dashed; background: transparent; }}
/* mode Production : barre latérale d'icônes + tableau façon Trello */
.rail-prod {{ background: alpha({p['fond']}, .55); border-right: 1px solid {p['bord']}; padding: 16px 10px 12px 10px; min-width: 52px; }}
.rail-logo {{ font-size: 18px; margin-bottom: 8px; }}
.rail-btn {{ border-radius: 12px; padding: 9px; background: transparent; border: none; box-shadow: none; min-width: 32px; min-height: 32px; }}
.rail-btn:hover, .rail-btn:focus-visible {{ background: alpha({p['texte']}, .08); }}
.rail-surface {{ background: transparent; }}
.osd-boite {{ background: alpha({p['panneau_plein']}, .92); border: 1px solid {p['bord']}; border-radius: 999px; padding: 14px 10px; box-shadow: 0 8px 28px alpha(#000, .35); }}
.osd-pilule .osd-boite {{ padding: 10px 18px; }} .osd-ligne .osd-boite {{ border-radius: 0; padding: 4px 16px; }}
.osd-echelle trough {{ min-width: 10px; min-height: 10px; border-radius: 999px; background: alpha({p['texte']}, .14); }}
.osd-echelle highlight {{ border-radius: 999px; background: {p['accent']}; }} .osd-echelle slider {{ min-width: 0; min-height: 0; background: transparent; box-shadow: none; border: none; }}
.osd-android .osd-echelle trough {{ min-width: 44px; }} .osd-chiffre {{ font-weight: 600; font-feature-settings: "tnum"; }} .rail-apps {{ padding: 4px; border-radius: 12px; }} .rail-btn.actif {{ background: alpha({p['accent']}, .22); }}
.rail-btn.actif {{ background: alpha({p['accent']}, .24); }}
.hero-prod {{ background: {p['panneau_verre'] if p['verre'] else p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon']}; padding: 14px; }}
.surtitre {{ font-size: 13px; letter-spacing: 3px; font-weight: 700; color: {p['accent_texte']}; }}
.hero-titre {{ font-size: 28px; font-weight: 700; }}
.tuile-recent {{ background: transparent; border: none; box-shadow: none; padding: 4px; border-radius: 12px; }}
.tuile-recent:hover, .tuile-recent:focus-visible {{ background: alpha({p['accent']}, .14); }}
.badge-couv {{ background: rgba(0,0,0,.6); color: #fff; border-radius: 6px; padding: 1px 7px; font-size: 13px; font-weight: 700; }}
.colonne-kanban {{ background: alpha({p['texte']}, .045); border: 1px solid alpha({p['bord']}, .6); border-radius: {p['rayon']}; padding: 12px; }}
.badge-nb {{ background: alpha({p['texte']}, .1); border-radius: 999px; padding: 0 8px; font-size: 13px; }}
.carte-kanban {{ background: {p['panneau_verre'] if p['verre'] else p['carte']}; border: 1px solid {p['bord']}; border-radius: 12px; padding: 0; transition: border-color 150ms ease, box-shadow 150ms ease; }}
.carte-kanban:hover, .carte-kanban:focus-visible {{ border-color: {p['accent']}; box-shadow: 0 4px 16px alpha(#000, .3); }}
.etiquette-kanban {{ background: alpha({p['texte']}, .08); border-radius: 6px; padding: 1px 7px; font-size: 13px; }}
.ajout-kanban {{ background: transparent; border: 1px dashed {p['bord']}; border-radius: 12px; padding: 10px; }}
.ajout-kanban:hover {{ background: alpha({p['accent']}, .12); }}
.onglets-mode {{ background: alpha({p['texte']}, .05); border-radius: 999px; padding: 4px; }}
.onglet-mode {{ border-radius: 999px; padding: 6px 16px; background: transparent; border: none; }}
.onglet-mode.actif {{ background: {p['accent']}; }}
.onglet-mode.actif label {{ color: {p['sur_accent']}; }}
.timecode-geant {{ font-family: "{p['mono']}", monospace; font-size: 42px; font-weight: 700; color: {p['accent_texte']}; }}
.carte-jeu {{ background: {p['panneau_verre'] if p['verre'] else p['carte']}; border: 2px solid {p['bord']}; border-radius: 22px; padding: 24px; transition: all 150ms ease; }}
.carte-jeu:hover, .carte-jeu:focus-visible {{ border-color: {p['accent']}; box-shadow: 0 0 24px alpha({p['accent']}, .45); }}
.sel-mode {{ background: alpha({p['texte']}, .06); border-radius: 999px; padding: 2px; }}
.sel-mode button {{ border-radius: 999px; padding: 2px 8px; min-height: 22px; }}
.sel-mode button.actif {{ background: alpha({p['accent']}, .16); padding: 2px 12px; }}
.menu-modes .mode-actif {{ background: alpha({p['accent']}, .14); }}
.section {{ font-weight: 600; font-size: 13px; color: {p['attenue']}; margin-top: 6px; }}
button {{ transition: {p['anim']}; }}
button.pilule {{ background: {p['pilule']}; color: {p['sur_accent']}; border-radius: {'999px' if p['rayon'] != '0px' else '0'}; padding: 6px 18px; font-weight: 700; border: none; box-shadow: {p['pilule_lueur']}; }}
button.pilule label {{ color: {p['sur_accent']}; }}
button.pilule:hover {{ background: {p['accent_survol']}; }}
button.bascule-mode:checked {{ background: {p['accent']}; color: {p['sur_accent']}; font-weight: 700; }}
button.bascule-mode:checked label {{ color: {p['sur_accent']}; }}
button.pilule:disabled {{ opacity: .5; }}
button.fantome {{ background: transparent; border: 1px solid alpha({p['accent']},0.55); border-radius: 999px; padding: 4px 14px; box-shadow: none; }}
button.fantome label {{ color: {p['accent_texte']}; }}
button.fantome:hover {{ background: alpha({p['accent']},0.12); }}
button.plat {{ background: transparent; border: none; box-shadow: none; border-radius: {p['rayon_petit']}; padding: 6px 8px; }}
button.plat:hover {{ background: {p['survol']}; }}
button.danger label {{ color: #e57373; }}
entry, spinbutton, dropdown > button, .champ {{ background: {p['carte']}; color: {p['texte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; min-height: 32px; box-shadow: none; }}
entry:focus-within {{ border-color: {p['accent']}; box-shadow: 0 0 0 2px alpha({p['accent']},0.22); }}
entry text {{ color: {p['texte']}; }}
dropdown > button {{ padding: 2px 10px; }}
popover > contents {{ background: {p['panneau_plein']}; border: 1px solid alpha({p['accent']},0.30); border-radius: {p['rayon_petit']}; color: {p['texte']}; }}
popover modelbutton:hover, popover row:hover {{ background: alpha({p['accent']},0.16); }}
popover listview row:selected {{ background: alpha({p['accent']},0.22); }}
scale trough {{ background: alpha({p['texte']},0.16); min-height: 4px; border-radius: 6px; border: none; }}
scale highlight {{ background: {p['accent']}; border-radius: 6px; border: none; min-height: 4px; }}
scale slider {{ background: {p['accent']}; border: 3px solid {p['panneau_plein']}; min-width: 14px; min-height: 14px; border-radius: 50%; box-shadow: 0 0 0 1px alpha({p['accent']},0.55); margin: -7px; }}
scale highlight, scale trough {{ min-width: 4px; }}
switch {{ background: alpha({p['texte']},0.18); border-radius: 999px; border: none; min-height: 22px; }}
switch:checked {{ background: {p['accent']}; }}
switch slider {{ background: #ffffff; border-radius: 50%; min-width: 16px; min-height: 16px; margin: 3px; box-shadow: none; border: none; }}
checkbutton check:checked, radio:checked, checkbutton radio:checked {{ background: {p['accent']}; border-color: {p['accent']}; color: {p['sur_accent']}; }}
progressbar trough {{ background: alpha({p['texte']},0.14); border-radius: 6px; min-height: 6px; }}
progressbar progress {{ background: {p['accent']}; border-radius: 6px; min-height: 6px; }}
progressbar text {{ color: {p['attenue']}; }}
levelbar block.filled {{ background: {p['accent']}; }}
levelbar block.empty {{ background: alpha({p['texte']},0.14); }}
scrollbar slider {{ background: alpha({p['texte']},0.25); border-radius: 999px; min-width: 4px; }}
scrollbar {{ background: transparent; }}
calendar {{ background: transparent; border: none; color: {p['texte']}; }}
calendar > header {{ border: none; }}
calendar > grid > label.day-number:selected {{ background: {p['accent']}; color: {p['sur_accent']}; border-radius: 50%; }}
calendar > grid > label.today {{ box-shadow: inset 0 0 0 2px {p['accent']}; border-radius: 50%; }}
calendar > grid > label.other-month {{ color: alpha({p['texte']},0.5); }}
tooltip {{ background: {p['panneau_plein']}; border: 1px solid alpha({p['accent']},0.4); border-radius: 6px; color: {p['texte']}; }}
tooltip label {{ color: {p['texte']}; }}
""" + ('''
.etat-vide { min-width: 64px; min-height: 64px; border-radius: 999px; background: alpha(currentColor, .06); }
@keyframes xiii-ouvrir { from { opacity: 0; transform: translateY(8px) scale(0.985); } to { opacity: 1; transform: none; } }
window.background:not(.xiii-surface):not(.veille) > * { animation: xiii-ouvrir 190ms cubic-bezier(0.2, 0.8, 0.2, 1); }
popover > contents { animation: xiii-ouvrir 140ms ease-out; }
''' if p.get("anim", "none") != "none" else "")

# --------------------------------------------------------------------------------------------- CSS du bureau
def css_shell(cfg):
    p = palette(cfg)
    return css_couleurs(p) + css_commun(p) + f"""
window.xiii-surface {{ background: transparent; }}
.barre {{ background: {p['barre_fond'] if not p['arcenciel'] else p['panneau']}; border-top: 1px solid {p['barre_ligne']}; box-shadow: 0 -1px 0 {p['barre_ligne']}; }}
.haut {{ background: {p['barre_fond']}; border-bottom: 1px solid {p['barre_ligne']}; }}
.haut-secteur {{ border-left: 1px solid {p['bord']}; margin-left: 4px; padding-left: 4px; }}
.haut-survol {{ font-size: 13px; font-weight: 600; margin-left: 4px; }}
.pastille-nom {{ background: alpha({p['accent']},0.18); border-radius: 999px; padding: 0 8px; }}
.pastille-nom label {{ color: {p['accent_texte']}; font-weight: 700; font-size: 13px; }}
.haut-titre {{ font-weight: 600; font-size: 13px; }}
.alttab {{ padding: 18px; border-radius: 20px; }}
.tuile-grande {{ min-height: 232px; }} .tuile-grande image {{ -gtk-icon-size: 56px; }}
.etapes {{ border-radius: {p['rayon']}; }} .etape {{ padding: 14px; margin-right: 10px; border-radius: {p['rayon']}; background: alpha({p['texte']},0.03); border: 1px solid {p['bord']}; }}
.etape-num {{ min-width: 24px; min-height: 24px; border-radius: 12px; background: {p['accent']}; color: {p['sur_accent']}; font-weight: 700; font-size: 13px; }}
.etape-outil, .palette-outil, .bande-outil {{ padding: 8px 10px; border-radius: 8px; }}
.palette-champ {{ font-size: 20px; min-height: 48px; border-radius: 12px; }}
.moniteur {{ border-radius: {p['rayon']}; background: alpha(black,0.25); border: 1px solid {p['bord']}; padding: 12px; }}
.bande-outil {{ min-width: 84px; }}
.barre-pilule {{ border-radius: 999px; padding: 0 10px; }}
.barre-pilule .tb-ind.actif {{ min-width: 16px; min-height: 3px; border-radius: 2px; background: {p['accent']}; }}
.barre-tc {{ padding: 0 10px; margin: 4px 4px; border-radius: 6px; background: alpha({p['texte']},0.06); }}
.barre-tc-l {{ font-family: "{p['mono']}", monospace; font-size: 13px; font-weight: 600; }}
.barre-rec {{ color: #e5484d; font-size: 12px; }}
.alttab-carte {{ padding: 14px 10px; border-radius: 12px; border: 2px solid transparent; }}
.alttab-vide {{ border-radius: 12px; background: alpha({p['texte']},0.05); border: 1px dashed alpha({p['texte']},0.12); padding: 10px; }}
.alttab-carte.alttab-sel {{ background: alpha({p['accent']},0.18); border-color: {p['accent']}; }}
.alttab-liste {{ padding: 8px; }} .alttab-ligne {{ padding: 8px 12px; border-radius: 8px; }}
.alttab-appli {{ padding: 12px 8px; }}
.scene-barre {{ background: transparent; }}
.flash-ecran {{ background: alpha({p['accent']},0.45); }}
.lanceur {{ padding: 10px; border-radius: 12px; }} .lanceur-champ {{ font-size: 17px; min-height: 40px; }}
.lanceur-spotlight .lanceur-champ {{ font-size: 24px; min-height: 52px; }} .lanceur-apercu {{ padding: 20px; margin-left: 8px; border-radius: 12px; }}
.lanceur-section {{ padding: 8px 10px 2px; letter-spacing: 1px; font-weight: 600; }}
.lanceur-liste {{ background: transparent; }} .lanceur-liste row {{ border-radius: 12px; }} .lanceur-liste row:selected {{ background: alpha({p['accent']},0.22); }}
.scene-carte {{ padding: 8px; border-radius: 12px; background: alpha({p['fond']},0.55); border: 1px solid alpha({p['texte']},0.08); }}
.scene-carte:hover {{ background: alpha({p['accent']},0.16); border-color: alpha({p['accent']},0.6); }}
.tuile-fenetre.actif {{ border-color: {p['accent']}; }}
.haut-appli.reduite {{ opacity: .5; }}
.haut-appli.actif {{ background: alpha({p['accent']},0.18); }}
.barre-flottante .barre, .barre-dock .barre {{ border-radius: 12px; border: 1px solid alpha({p['texte']},0.10); }}
.barre-dock .barre {{ padding: 0 10px; }}
.barre-dock button.tb {{ transition: transform 150ms ease-out, background 150ms; }}
{('.barre-dock button.tb:hover { transform: scale(1.32) translateY(-7px); } .barre-dock.barre-verticale button.tb:hover { transform: scale(1.32); } .barre-dock button.tb:active { transform: scale(1.18) translateY(-3px); }' if cfg.get('dock_grossissement', True) else '')}
.barre-verticale .barre {{ padding: 8px 0; }}
window.barre-flottante, window.barre-dock {{ background: transparent; }}
.barre-petite button.tb {{ min-height: 32px; min-width: 32px; padding: 1px 4px; }} .barre-grande button.tb {{ min-height: 50px; min-width: 50px; padding: 3px 8px; }}
@keyframes xiii-rebond {{ 0% {{ transform: translateY(0); }} 30% {{ transform: translateY(-10px); }} 50% {{ transform: translateY(0); }} 65% {{ transform: translateY(-4px); }} 80% {{ transform: translateY(0); }} 100% {{ transform: translateY(0); }} }}
@keyframes xiii-rebond-cote {{ 0% {{ transform: translateX(0); }} 30% {{ transform: translateX(8px); }} 50% {{ transform: translateX(0); }} 65% {{ transform: translateX(3px); }} 80% {{ transform: translateX(0); }} 100% {{ transform: translateX(0); }} }}
button.tb.rebond {{ animation: xiii-rebond 900ms ease-in-out infinite; }} .barre-verticale button.tb.rebond {{ animation-name: xiii-rebond-cote; }}
.ile.ile-minuteur {{ border-color: alpha({p['accent']},0.8); }} .ile.ile-fini {{ border-color: alpha({p['accent']},1); background: alpha({p['accent']},0.35); }}
.ile.ile-programme {{ border-color: #e5534b; box-shadow: 0 0 0 2px alpha(#e5534b,0.55), 0 8px 28px alpha(black,0.45); }} .ile.ile-preview {{ border-color: #3fb950; }}
.ile-pastille {{ min-width: 8px; min-height: 8px; border-radius: 6px; background: #e5534b; }} .ile-pastille.preview {{ background: #3fb950; }}
.ile-chrono {{ font-family: "{p['mono']}", monospace; font-size: 13px; font-weight: 600; }}
.ile {{ background: alpha({p['panneau_plein'] if p['clair'] and p['panneau_plein'].startswith('#') else '#0c0b0a'},0.94); border-radius: 22px; padding: 6px 16px; border: 1px solid alpha({p['texte']},0.10); box-shadow: 0 8px 28px alpha(black,0.45);
        transition: padding 220ms ease, border-radius 220ms ease; }}
.ile.ile-ouverte {{ border-radius: 26px; padding: 12px 18px; }}
.ile.ile-rec {{ border-color: alpha(#e5534b,0.8); }} .ile.ile-media {{ border-color: alpha({p['accent']},0.45); }}
.ile-compacte {{ min-height: 26px; }} .ile-texte {{ font-weight: 600; font-size: 13px; }} .ile-heure {{ font-family: "{p['mono']}", monospace; font-size: 13px; color: alpha({p['texte']},0.75); }}
.ile-logo {{ font-size: 14px; }} .ile-grande {{ margin-top: 8px; margin-bottom: 4px; }}
.ile-carte {{ border-radius: 12px; padding: 4px 10px; background: alpha({p['texte']},0.07); }}
.coin-bureau {{ min-width: 8px; padding: 0; margin: 4px 0 4px 6px; border-radius: 6px; background: transparent; border-left: 1px solid alpha({p['texte']},0.18); box-shadow: none; }}
.coin-bureau:hover {{ background: alpha({p['accent']},0.35); }}
.haut-logo {{ font-family: "Space Grotesk", sans-serif; font-weight: 700; font-size: 14px; letter-spacing: 1px; color: {p['accent_texte']}; padding: 0 6px; }}
button.tb {{ background: transparent; border: none; box-shadow: none; border-radius: {p['rayon_petit']}; padding: 2px 6px; min-height: 40px; min-width: 40px; }}
button.tb:hover {{ background: {p['survol']}; }}
button.tb.actif {{ background: alpha({p['texte']},0.09); }}
button.tb.ouvert {{ background: alpha({p['accent']},0.14); }}
button.tb.rec-pastille {{ background: alpha(#e5484d,0.16); border-radius: 99px; padding: 2px 10px; min-height: 26px; }} .rec-point {{ background: #e5484d; border-radius: 99px; min-width: 9px; min-height: 9px; animation: xiii-rec 1.2s ease-in-out infinite; }} @keyframes xiii-rec {{ 50% {{ opacity: .35; }} }}
button.tb.au-dessus {{ box-shadow: inset 0 0 0 2px alpha({p['accent']},0.85); }} .epingle-badge {{ background: {p['accent']}; color: {p['fond']}; border-radius: 99px; min-width: 14px; min-height: 14px; padding: 1px; }}
button.hb {{ background: transparent; border: none; box-shadow: none; border-radius: 6px; padding: 0 8px; min-height: 26px; }}
{('button.hb { padding: 0 5px; } button.tb.tb-notif { min-height: 28px; min-width: 26px; padding: 1px 3px; }' if cfg.get('notif_petites', True) else 'button.tb.tb-notif { min-height: 34px; min-width: 32px; padding: 2px 4px; }')}
button.hb:hover {{ background: {p['survol']}; }}
button.hb.ouvert {{ background: alpha({p['accent']},0.16); }}
button.hb label {{ font-size: 13px; }}
.tb-ind {{ background: {p['attenue']}; min-height: 3px; min-width: 6px; border-radius: 2px; transition: min-width 220ms cubic-bezier(.2,.9,.3,1.2), background 220ms ease; }}
.tb-ind.actif {{ background: {p['accent']}; min-width: 16px; }}
.tb-ind.vide {{ background: transparent; }}
progressbar.tb-progres {{ min-width: 26px; }}
progressbar.indic-barre, progressbar.indic-barre > trough {{ padding: 0; margin: 0; border: none; outline: none; background-image: none; box-shadow: none; }}
progressbar.indic-barre > trough {{ min-height: 4px; min-width: 24px; border-radius: 2px; background-color: alpha({p['texte']}, .2); }}
progressbar.indic-barre > trough > progress {{ min-height: 4px; border: none; background-image: none; box-shadow: none; border-radius: 2px; background-color: {p['accent']}; }}
progressbar.tb-progres, progressbar.tb-progres > trough {{ padding: 0; margin: 0; border: none; outline: none; background-image: none; }}
progressbar.tb-progres > trough {{ min-height: 3px; min-width: 26px; background-color: alpha({p['texte']}, .15); border-radius: 2px; box-shadow: none; }}
progressbar.tb-progres > trough > progress {{ min-height: 3px; border: none; background-image: none; background-color: {p['accent']}; border-radius: 2px; box-shadow: 0 0 6px alpha({p['accent']}, .9); }}
.tb.tb-onglet {{ min-width: 150px; padding: 0 10px; }}
.tb.tb-onglet.actif {{ background: alpha({p['accent']}, .14); }}
picture.miniature {{ border-radius: {p['rayon_petit']}; border: 1px solid {p['bord']}; }}
.bureau-puce {{ padding: 10px; transition: background 150ms ease; }}
.bureau-puce.survol-depot, .bureau-puce:hover {{ background: alpha({p['accent']}, .22); border-color: {p['accent']}; }}
.horloge-h {{ font-weight: 600; font-size: 13px; }}
.horloge-d {{ font-size: 13px; color: {p['attenue']}; }}
.badge {{ background: {p['accent']}; color: {p['sur_accent']}; border-radius: 999px; font-size: 13px; font-weight: 700; min-width: 16px; min-height: 16px; padding: 0 4px; }}
.meteo-t {{ font-weight: 600; font-size: 13px; }}
.panneau {{ background: {p['panneau_verre']}; border: 1px solid alpha({p['accent']},0.28); border-radius: {p['rayon']}; box-shadow: 0 12px 40px {p['ombre']}{', ' + p['lueur'] if p['lueur'] != 'none' else ''}; padding: 16px; }}
.panneau-titre {{ font-family: "Space Grotesk", sans-serif; font-weight: 600; font-size: 18px; letter-spacing: -0.2px; color: {p['accent_texte']}; }}
.filigrane {{ font-family: "Space Grotesk", sans-serif; font-weight: 700; font-size: 64px; color: alpha({p['accent']},0.06); }}
.recherche {{ background: {p['carte']}; border-radius: 999px; border: 1px solid {p['bord']}; padding: 4px 14px; min-height: 38px; }}
.recherche:focus-within {{ border-color: {p['accent']}; box-shadow: 0 0 0 2px alpha({p['accent']},0.22); }}
.recherche text {{ color: {p['texte']}; }}
button.app {{ background: transparent; border: none; box-shadow: none; border-radius: {p['rayon_petit']}; padding: 10px 2px 8px 2px; }}
button.app:hover {{ background: {p['survol']}; }}
button.app:focus-visible {{ box-shadow: inset 0 0 0 2px alpha({p['accent']},0.7); }}
/* focus clavier : le même anneau partout (Tab) */
button:focus-visible, checkbutton:focus-visible, switch:focus-visible, dropdown:focus-visible, scale:focus-visible, row:focus-visible, flowboxchild:focus-visible {{ outline: 2px solid {p['accent']}; outline-offset: 2px; }}
.app-nom {{ font-size: 13px; }}
button.cat {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; padding: 10px; box-shadow: none; }}
button.cat:hover {{ border-color: alpha({p['accent']},0.5); background: alpha({p['accent']},0.07); }}
.cat-nom {{ font-weight: 600; font-size: 13px; }}
button.ligne {{ background: transparent; border: none; box-shadow: none; border-radius: {p['rayon_petit']}; padding: 7px 10px; }}
button.ligne:hover {{ background: {p['survol']}; }}
button.ligne.sel {{ background: alpha({p['accent']},0.15); }}
button.ligne.sel label {{ color: {p['accent_texte']}; }}
.menu-pied {{ border-top: 1px solid {p['bord']}; padding-top: 10px; }}
.avatar {{ background: alpha({p['accent']},0.18); border-radius: 50%; min-width: 34px; min-height: 34px; }}
.avatar label {{ color: {p['accent_texte']}; font-weight: 700; }}
button.tuile {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; padding: 8px 10px; min-height: 52px; box-shadow: none; }}
button.tuile:hover {{ border-color: alpha({p['accent']},0.5); }}
button.tuile.on {{ background: {p['accent']}; border-color: {p['accent']}; }}
button.tuile.on label {{ color: {p['sur_accent']}; }}
.tuile-sous {{ font-size: 13px; opacity: .75; }}
.carte {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; padding: 10px 12px; }}
{'.carte, .tuile-espace, .reglage { box-shadow: 0 1px 3px alpha(#000, .08), 0 1px 2px alpha(#000, .05); }' if p.get('clair') else ''}
.toast {{ background: {p['panneau']}; border: 1px solid alpha({p['accent']},0.30); border-radius: {p['rayon']}; box-shadow: 0 10px 30px {p['ombre']}; padding: 12px 14px; }}
.notif {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; padding: 10px 12px; }}
.notif-app {{ font-size: 13px; color: {p['attenue']}; font-weight: 600; }}
.notif-titre {{ font-weight: 600; }}
.notif-corps {{ color: {p['attenue']}; font-size: 13px; }}
.niveau {{ font-family: "{p['mono']}", monospace; font-size: 13px; color: {p['attenue']}; min-width: 38px; }}
.grand {{ font-size: 34px; font-weight: 700; }}
.meteo-grand {{ font-size: 40px; font-weight: 300; }}
.timecode {{ font-family: "{p['mono']}", monospace; font-size: 13px; font-weight: 600; color: {p['accent_texte']}; background: alpha({p['accent']},0.10); border-radius: 5px; padding: 1px 8px; }}
.voile-vue {{ background: rgba(0,0,0,0.55); }} .vue-corps > label {{ color: #fff; }} .vue-corps > label.attenue {{ color: rgba(255,255,255,.75); }}
.vue-active {{ border-color: {p['accent']}; }}
.dispo-cadre {{ background: {p['carte2']}; border: 1px solid {p['bord']}; border-radius: 6px; }}
button.dispo-zone {{ background: alpha({p['accent']},0.22); border: 1px solid alpha({p['accent']},0.45); border-radius: 6px; padding: 0; min-height: 0; min-width: 0; box-shadow: none; }}
button.dispo-zone:hover {{ background: {p['accent']}; }}
.icone-bureau {{ border-radius: {p['rayon_petit']}; padding: 6px 2px; }}
.icone-bureau:hover {{ background: rgba(255,255,255,0.10); }}
.pile-dos {{ background: rgba(255,255,255,0.16); border-radius: 12px; box-shadow: 4px -4px 0 rgba(255,255,255,0.10), 8px -8px 0 rgba(255,255,255,0.06); }}
.pile-ouverte {{ background: alpha({p['accent']},0.20); }}
.icone-bureau label {{ color: {'#1d1b19' if p['clair'] and not cfg.get('fond_dynamique') else '#ffffff'}; text-shadow: 0 1px 3px {'rgba(255,255,255,0.95)' if p['clair'] and not cfg.get('fond_dynamique') else 'rgba(0,0,0,0.9)'}; }}
button.emoji {{ font-size: 22px; padding: 2px; min-width: 36px; min-height: 36px; }}
""" + __import__("xiii.barre_tournage", fromlist=["CSS"]).CSS.format(rouge="#e5534b", acc=p["accent_texte"]) + (IMIT.css_shell(p, cfg) if p.get("imitation") else "") + css_prod(p) + css_studio(p) + GLACE.css(p)

# --------------------------------------------------------------------------------------------- CSS Paramètres
def nuit(cfg):
    """Réglages d'une fenêtre sur fond noir (régie, retour plateau, timecode…) : Studio nuit quand le bureau est clair, sinon le texte est noir sur noir."""
    return dict(cfg, theme="studionuit") if palette(cfg)["clair"] else cfg

def limiter(css, portee):
    """Le même CSS, mais valable seulement sous « portee » (une classe) : un outil hébergé dans une autre fenêtre ne la recolore plus."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S); R = []; i = 0
    while True:
        j = css.find("{", i)
        if j < 0: R.append(css[i:]); return "".join(R)
        tete = css[i:j]
        while ";" in tete: k = tete.index(";") + 1; R.append(tete[:k]); tete = tete[k:]             # @define-color…;
        n, k = 1, j + 1
        while n and k < len(css): n += {"{": 1, "}": -1}.get(css[k], 0); k += 1
        S_ = [s.strip() for s in tete.split(",") if s.strip()]
        if not tete.strip().startswith("@"): tete = ", ".join(x for s in S_ for x in ([portee + s] if s[0] in ".:" else []) + [portee + " " + s])
        R.append("\n" + tete + " " + css[j:k]); i = k

def css_parametres(cfg):
    p = palette(cfg)
    return css_commun(p) + f""".avatar-rond {{ border-radius: 999px; }}

window.parametres {{ background: {p['fond']}; }}
.nav {{ background: {p['carte2']}; border-right: 1px solid {p['bord']}; }}
.nav-titre {{ font-family: "Space Grotesk", sans-serif; font-weight: 600; font-size: 20px; letter-spacing: -0.3px; color: {p['accent_texte']}; }}
button.nav-item {{ background: transparent; border: none; box-shadow: none; border-radius: {p['rayon_petit']}; padding: 8px 10px; }}
button.nav-item:hover {{ background: {p['survol']}; }}
button.nav-item.sel {{ background: alpha({p['accent']},0.14); }}
button.nav-item.sel label {{ color: {p['accent_texte']}; font-weight: 600; }}
.nav-barre {{ background: transparent; min-width: 3px; min-height: 16px; border-radius: 2px; }}
.nav-barre.sel {{ background: {p['accent']}; }}
.page-titre {{ font-family: "Space Grotesk", sans-serif; font-weight: 600; font-size: 26px; letter-spacing: -0.5px; color: {p['accent_texte']}; }}
.fil {{ font-size: 15px; color: {p['attenue']}; }}
button.fil-lien {{ background: transparent; border: none; box-shadow: none; padding: 0 2px; }}
button.fil-lien label {{ font-family: "Space Grotesk", sans-serif; font-weight: 500; font-size: 22px; letter-spacing: -0.4px; color: {p['attenue']}; }}
button.fil-lien:hover label {{ color: {p['accent_texte']}; }}
.reglage {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; padding: {int(12 * p['densite'])}px 16px; min-height: {int(40 * p['densite'])}px; }}
button.reglage {{ box-shadow: none; }}
.volet {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; margin-bottom: 6px; }}
.volet-tete {{ background: transparent; border: none; box-shadow: none; padding: 14px 16px; border-radius: {p['rayon_petit']}; }}
.volet-tete:hover {{ background: alpha({p['texte']},0.04); }}
.volet.ouvert > .volet-tete {{ border-bottom-left-radius: 0; border-bottom-right-radius: 0; }}
.volet-corps {{ padding: 4px 16px 16px 48px; }}
.volet-corps .reglage {{ background: alpha({p['texte']},0.025); }}
.volet-sous-titre {{ margin-top: 12px; margin-bottom: 2px; font-weight: 600; letter-spacing: 0.3px; }}
.pastille-couleur {{ border: 1px solid alpha(#808080,0.35); }}
.pastilles > .pastille-couleur:first-child {{ border-radius: 6px 0 0 6px; }} .pastilles > .pastille-couleur:last-child {{ border-radius: 0 6px 6px 0; }}
.carte-style {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: {p['rayon_petit']}; padding: 12px 14px; box-shadow: none; }}
.carte-style:hover {{ border-color: alpha({p['accent']},0.5); }}
.carte-style.choisi {{ border: 2px solid {p['accent']}; background: alpha({p['accent']},0.08); }}
button.reglage:hover {{ background: alpha({p['accent']},0.06); border-color: alpha({p['accent']},0.35); }}
.reglage-titre {{ font-weight: 500; }}
.reglage-sous {{ font-size: 13px; color: {p['attenue']}; }}
.groupe {{ margin-bottom: 2px; }}
.groupe-titre {{ font-weight: 600; font-size: 13.5px; margin: 14px 0 6px 2px; }}
.hero {{ background: {p['panneau_verre'] if p['verre'] else p['carte']}; border: 1px solid {('alpha(' + p['accent'] + ',0.25)') if p['verre'] else p['bord']}; border-radius: {p['rayon']}; padding: 16px; box-shadow: {p['lueur'] if p['verre'] else 'none'}; }}
.hero-grand {{ font-family: "Space Grotesk", sans-serif; font-weight: 600; font-size: 22px; letter-spacing: -0.3px; color: {p['accent_texte']}; }}
button.pastille {{ border-radius: 50%; min-width: 30px; min-height: 30px; padding: 0; border: 2px solid transparent; box-shadow: none; }}
button.pastille.sel {{ border-color: {p['texte']}; }}
button.vignette {{ padding: 3px; border-radius: {p['rayon_petit']}; border: 2px solid transparent; background: transparent; box-shadow: none; }}
button.vignette.sel {{ border-color: {p['accent']}; }}
button.vignette:hover {{ border-color: alpha({p['accent']},0.5); }}
.apercu-theme {{ border-radius: {p['rayon_petit']}; border: 1px solid {p['bord']}; }}
.mono {{ font-family: "{p['mono']}", monospace; font-size: 13px; }}
.journal {{ font-family: "{p['mono']}", monospace; font-size: 13px; background: {p['carte2']}; color: {p['attenue']}; }}
.credit {{ font-size: 13px; color: {p['attenue']}; }}
.info-bulle {{ background: alpha({p['accent']},0.10); border: 1px solid alpha({p['accent']},0.35); border-radius: {p['rayon_petit']}; padding: 10px 14px; }}
""" + (IMIT.css_commun_imitation(p) + IMIT.css_parametres(p) if p.get("imitation") else "") + css_studio(p) + css_studio_parametres(p) + GLACE.css(p) + css_densite(p)

def unifier(css, p):
    """Une seule famille de titres et une seule à chasse fixe dans toutes les applications, celles du thème ; rien sous 11 px."""
    css = re.sub(r"""["']IBM Plex Mono["']""", '"%s"' % p["mono"], css)
    if p.get("studio"): css = re.sub(r"""["']Space Grotesk["']""", '"%s"' % p["police"], css)
    return re.sub(r"font-size: *(?:[0-9]|10)(?:\.\d+)?px", "font-size: 11px", css)

def css_densite(p):
    """Paramètres › Espacement : compact pour un petit écran, aéré pour le tactile. En normal, rien ne change."""
    if p["densite"] == 1: return ""
    h, x, l = (28, 3, 8) if p["densite"] < 1 else (44, 11, 18)
    return f"""
button.pilule, button.fantome, dropdown > button, entry, spinbutton {{ min-height: {h}px; padding-top: {x // 3}px; padding-bottom: {x // 3}px; }}
button.ligne, .ligne-tab, button.nav-item, .volet .onglet {{ padding-top: {x}px; padding-bottom: {x}px; }}
.carte, .studio-carte {{ padding: {l}px {l + 4}px; }}
"""

def css_studio_parametres(p):
    """Paramètres en Studio, façon Réglages : réglages groupés en cartes à lignes séparées, sélection en encre."""
    if not p.get("studio"): return ""
    o1 = "0 1px 2px rgba(0,0,0,.04), 0 6px 18px rgba(0,0,0,.05)" if p["clair"] else "0 1px 0 rgba(255,255,255,.04) inset, 0 8px 24px rgba(0,0,0,.4)"
    return f"""
.nav {{ background: {p['fond']}; border-right: none; }}
.nav-barre.sel {{ background: transparent; }}
.nav + separator {{ background: transparent; min-width: 0; }}
.volet .onglet.actif, .ligne-tab.choisi {{ background: {p['carte']}; box-shadow: {o1}; }}
.volet .onglet:hover {{ background: {p['survol']}; }}
button.fil-lien:hover label {{ color: {p['texte']}; }}
button.reglage:hover {{ background: {p['survol']}; border-color: {p['bord']}; }}
.groupe-studio {{ background: {p['carte']}; border: 1px solid {p['bord']}; border-radius: 14px; box-shadow: {o1}; margin-bottom: 4px; }}
.groupe-studio > .reglage {{ background: transparent; border: none; border-radius: 0; box-shadow: none; }}
.groupe-studio > .reglage + .reglage {{ border-top: 1px solid {p['bord']}; }}
.groupe-studio > .reglage:first-child {{ border-top-left-radius: 13px; border-top-right-radius: 13px; }}
.groupe-studio > .reglage:last-child {{ border-bottom-left-radius: 13px; border-bottom-right-radius: 13px; }}
.groupe-studio > button.reglage:hover {{ background: {p['survol']}; }}
.reglage {{ transition: background 300ms ease-out; }}
.reglage.trouve, .groupe-studio > .reglage.trouve {{ background: alpha({p['texte']}, .09); }}
"""

# --------------------------------------------------------------------------------------------- icônes Lucide teintées
_cache = {}
def icone(nom, taille=20, couleur=None):
    """Gdk.Texture d'une icône Lucide au trait, teintée (accent par défaut)."""
    couleur = couleur or "#f0b378"
    cle = (nom, taille, couleur)
    if cle in _cache: return _cache[cle]
    chemin = os.path.join(LUCIDE, nom + ".svg")
    try:
        svg = open(chemin).read()
    except OSError:
        svg = open(os.path.join(LUCIDE, "circle.svg")).read() if os.path.exists(os.path.join(LUCIDE, "circle.svg")) else \
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/></svg>'
    svg = svg.replace("currentColor", couleur).replace('stroke-width="2"', 'stroke-width="1.75"')
    try:
        ld = GdkPixbuf.PixbufLoader.new_with_type("svg")
        ld.set_size(taille * 2, taille * 2)
        ld.write(svg.encode()); ld.close()
        tex = Gdk.Texture.new_for_pixbuf(ld.get_pixbuf())
    except Exception:
        tex = None
    _cache[cle] = tex
    return tex

def image(nom, taille=20, couleur=None):
    from gi.repository import Gtk
    t = icone(nom, taille, couleur)
    im = Gtk.Image.new_from_paintable(t) if t else Gtk.Image.new_from_icon_name("image-missing")
    im.set_pixel_size(taille)
    return im

# --------------------------------------------------------------------------------------------- application système
def _ecrire(chemin, texte):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w") as f:
        f.write(texte)

FONDS_XIII = {"sombre": "/usr/share/xiii/wallpapers/xiii-sombre.png", "clair": "/usr/share/xiii/wallpapers/xiii-clair.png",
              "sobre": "/usr/share/xiii/wallpapers/xiii-sobre.png", "studio": "/usr/share/xiii/wallpapers/xiii-studio-clair.jpg",
              "studionuit": "/usr/share/xiii/wallpapers/xiii-studio-nuit.jpg",
              "glace": "/usr/share/xiii/wallpapers/xiii-glace-clair.jpg", "glacenuit": "/usr/share/xiii/wallpapers/xiii-glace-nuit.jpg"}

FONDS_GENERES = os.path.join(GLib.get_user_data_dir(), "xiii", "fonds-themes")

def image_verrou(src, p):
    """Image de l'écran verrouillé avec, en bas, comment déverrouiller (mot de passe, visage, empreinte)."""
    import hashlib
    cle = hashlib.md5(repr((src, p.get("texte"), os.path.getmtime(src) if os.path.exists(src) else 0)).encode()).hexdigest()[:10]
    f = os.path.join(FONDS_GENERES, "verrou-%s.png" % cle)
    if os.path.exists(f): return f
    try:
        import cairo
        from gi.repository import GdkPixbuf as GP
        pb = GP.Pixbuf.new_from_file(src); W, H = pb.get_width(), pb.get_height()
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s)
        from gi.repository import Gdk
        Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0); cr.paint()
        t = "Mot de passe   ·   ou Entrée, puis regardez la caméra ou posez le doigt"
        cr.select_font_face("IBM Plex Sans"); cr.set_font_size(H * .022)
        e = cr.text_extents(t); x, y = (W - e.width) / 2, H * .93
        cr.set_source_rgba(0, 0, 0, .55); cr.rectangle(x - H * .02, y - e.height - H * .014, e.width + H * .04, e.height + H * .03); cr.fill()
        cr.set_source_rgba(1, 1, 1, .92); cr.move_to(x, y); cr.show_text(t)
        os.makedirs(FONDS_GENERES, exist_ok=True); s.write_to_png(f)
        return f
    except Exception:
        return src

def fond_theme(cfg):
    """Fond d'écran assorti au thème : fourni (Sombre, Clair, Sobre) ou dessiné (fond du thème, lueur de l'accent, logo XIII en filigrane)."""
    t = theme_effectif(cfg)
    if t in FONDS_XIII and (cfg.get("accent", "#f0b378").lower() == "#f0b378" or t.startswith("glace")):
        return FONDS_XIII[t]
    im = IMIT.de(t)
    if im:      # Façon Windows 11 / macOS : fond dessiné (rubans bleus, collines au crépuscule)
        f = os.path.join(FONDS_GENERES, "%s.png" % t)
        if os.path.exists(f): return f
        try: return IMIT.fond(im, not t.endswith("-sombre"), f)
        except Exception: return FONDS_XIII.get("sombre")
    p = palette(cfg)
    cle = "%s-%s-%s-centre" % (t, p["fond"].lstrip("#"), p["accent"].lstrip("#"))
    f = os.path.join(FONDS_GENERES, cle + ".png")
    if os.path.exists(f): return f
    try:
        import cairo
        W, H = 2560, 1440
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s)
        fr, fg, fb = (v / 255 for v in hex_rgb(p["fond"])); ar, ag, ab = (v / 255 for v in hex_rgb(p["accent"]))
        cr.set_source_rgb(fr, fg, fb); cr.paint()
        if not p["sobre"] or p["verre"]:
            g = cairo.RadialGradient(W * .5, H * .5, 0, W * .5, H * .5, W * .5)
            g.add_color_stop_rgba(0, ar, ag, ab, .16 if not p["clair"] else .12); g.add_color_stop_rgba(1, ar, ag, ab, 0)
            cr.set_source(g); cr.paint()
        if p["arcenciel"]:
            for i, c in enumerate(("#ff595e", "#ff924c", "#ffca3a", "#8ac926", "#1982c4", "#6a4c93")):
                cr.set_source_rgba(*(v / 255 for v in hex_rgb(c)), .55); cr.rectangle(0, H - 36 + i * 6, W, 6); cr.fill()
        if p["phosphore"]:
            cr.set_source_rgba(ar, ag, ab, .045)
            for y in range(0, H, 4): cr.rectangle(0, y, W, 1)
            cr.fill()
        logo = cairo.ImageSurface.create_from_png("/usr/share/xiii/logos/xiii-orange.png")
        # logo XIII entier, au centre de l'écran, en filigrane
        lh = H * .46; k = lh / logo.get_height(); lw = logo.get_width() * k
        cr.save(); cr.translate((W - lw) / 2, (H - lh) / 2); cr.scale(k, k)
        cr.set_source_rgba(ar, ag, ab, .22 if not p["clair"] else .18); cr.mask_surface(logo, 0, 0); cr.restore()
        os.makedirs(FONDS_GENERES, exist_ok=True); s.write_to_png(f)
        return f
    except Exception:
        return FONDS_XIII.get("clair" if p["clair"] else "sombre")

def fond_par_defaut(chemin):
    return chemin in FONDS_XIII.values() or (chemin or "").startswith(FONDS_GENERES)

def fond_assorti(cfg):
    """Si le fond est un fond XIII par défaut, prend celui assorti au thème."""
    if fond_par_defaut(cfg.get("fond")):
        return fond_theme(cfg)
    return cfg.get("fond")

def couleur_dominante(chemin):
    """Couleur d'accent tirée du fond d'écran (comme Windows 11 / Android) : la teinte la plus présente parmi les
    couleurs assez vives, rendue lisible sur fond sombre comme sur fond clair."""
    try:
        from PIL import Image
        import colorsys
        im = Image.open(chemin).convert("RGB"); im.thumbnail((96, 96))
        q = im.quantize(colors=12).convert("RGB").getcolors(96 * 96) or []
        best = None
        for n, (r, g, b) in sorted(q, reverse=True):
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if s > 0.22 and 0.15 < l < 0.85: best = (h, s); break
        if not best: return None
        r, g, b = colorsys.hls_to_rgb(best[0], 0.68, min(0.85, max(0.55, best[1])))
        return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
    except Exception:
        return None


def nom_icones(cfg):
    """Thème d'icônes : XIII (cuivre) ou copie teintée à la couleur d'accent du thème ;
    sans les icônes XIII des logiciels tiers si l'utilisateur préfère leurs logos d'origine."""
    p_ = palette(cfg)
    if p_.get("imitation"):         # Fluent / WhiteSur d'abord, puis les icônes XIII teintées de l'accent du système imité
        base = IMIT.icones(p_["imitation"], not p_["clair"])
        if base:
            c2 = dict(cfg); c2["theme"] = "sombre"; c2["accent"] = p_["accent"]
            return IMIT.enveloppe(base, nom_icones(c2))
    if cfg.get("icones_style") in ("fluent", "papirus"):         # icônes au choix (Paramètres › Personnalisation), XIII en renfort
        base = IMIT.icones("onze", not p_["clair"]) if cfg["icones_style"] == "fluent" else None
        if cfg["icones_style"] == "papirus":
            base = next((n for n in (("Papirus" if p_["clair"] else "Papirus-Dark"), "Papirus") if os.path.exists("/usr/share/icons/%s/index.theme" % n)), None)
        if base:
            c2 = dict(cfg); c2["icones_style"] = "xiii"
            return IMIT.enveloppe(base, nom_icones(c2))
    A = p_["accent"].lower()
    if p_.get("glace"): A = "#465091" if p_["clair"] else "#ccd3ff"             # Glace : icônes bleu encre
    elif p_.get("studio"): A = "#3a3a3f" if p_["clair"] else "#d6d6db"      # Studio : icônes monochromes, l'accent reste aux pastilles
    tierces = cfg.get("icones_tierces", True)
    if A == "#f0b378" and tierces: return "XIII"
    nom = "XIII-accent" if tierces else "XIII-marques"
    dest = os.path.join(GLib.get_user_data_dir(), "icons", nom)
    marque = os.path.join(dest, ".accent")
    try: sig = A + "|%d" % os.path.getmtime("/usr/share/icons/XIII/scalable/apps")      # nouvelles icônes après une mise à jour → copie refaite
    except OSError: sig = A
    try:
        if open(marque).read() == sig: return nom
    except OSError:
        pass
    exclus = set()
    if not tierces:
        try: exclus = {l.strip() + ".svg" for l in open("/usr/share/xiii/icones-tierces.txt") if l.strip()}
        except OSError: pass
    import shutil
    shutil.rmtree(dest, True)
    for racine, dossiers, fichiers in os.walk("/usr/share/icons/XIII"):
        rel = os.path.relpath(racine, "/usr/share/icons/XIII"); os.makedirs(os.path.join(dest, rel), exist_ok=True)
        for f in fichiers:
            src = os.path.join(racine, f)
            if f.endswith(".svg"):
                if rel.endswith("apps") and f in exclus: continue
                txt = open(src).read().replace("#f0b378", A)
                open(os.path.join(dest, rel, f), "w").write(txt)
            elif f == "index.theme":
                open(os.path.join(dest, rel, f), "w").write(open(src).read().replace("Name=XIII", "Name=" + nom))
    open(marque, "w").write(sig)
    return nom


def couleur_pleine(c, fond="#000000"):
    """rgba(…) → #rrggbb (mélangé au fond) pour les logiciels qui n'acceptent que l'hexadécimal."""
    if c.startswith("#"): return c
    m = re.match(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)", c)
    if not m: return fond
    r, g, b = (float(x) for x in m.groups()[:3]); a = float(m.group(4) or 1)
    F = hex_rgb(fond)
    return rgb_hex(r * a + F[0] * (1 - a), g * a + F[1] * (1 - a), b * a + F[2] * (1 - a))


def css_gtk3(p):
    """Thème GTK3 complet (apps GTK3, Firefox, Thunar, écran de connexion) aux couleurs du thème XIII."""
    fond, pan, carte, tx = p["fond"], p["panneau_plein"], p["carte"], p["texte"]
    att = couleur_pleine(p["attenue"], pan); bord = couleur_pleine(p["bord"], pan); A, SA = p["accent"], p["sur_accent"]
    base = carte if p["clair"] else melange(fond, "#000000", .1) if lum(fond) > .05 else melange(fond, "#ffffff", .04)
    r = p["rayon_petit"]
    return f"""/* OS XIII — thème « {NOMS_THEMES.get(p['theme'], p['theme'])} » (généré par Paramètres XIII) */
@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained{'' if p['clair'] else '-dark'}.css");
@define-color theme_bg_color {pan};
@define-color theme_base_color {base};
@define-color theme_fg_color {tx};
@define-color theme_text_color {tx};
@define-color theme_selected_bg_color {A};
@define-color theme_selected_fg_color {SA};
@define-color insensitive_fg_color {att};
@define-color borders {bord};
@define-color accent_color {A};
* {{ font-family: "{p['police']}", "IBM Plex Sans", sans-serif; }}
window, .background {{ background-color: {pan}; color: {tx}; }}
.view, textview text, iconview, treeview.view, list, row {{ background-color: {base}; color: {tx}; }}
headerbar, .titlebar, toolbar, .toolbar {{ background: {melange(pan, fond, .5)}; color: {tx}; border-bottom: 1px solid alpha({A},0.30); box-shadow: none; }}
headerbar .title {{ font-weight: bold; color: {p['accent_texte']}; }}
label {{ color: {tx}; }}
.dim-label, label.dim-label {{ color: {att}; }}
*:selected, selection, *:selected:focus, row:selected {{ background-color: {A}; color: {SA}; }}
button {{ border-radius: {r}; background: {carte}; color: {tx}; border: 1px solid {bord}; background-image: none; box-shadow: none; text-shadow: none; }}
button:hover {{ background: alpha({A},0.14); border-color: alpha({A},0.5); }}
button.suggested-action, button.default {{ background: {A}; color: {SA}; border-color: {A}; border-radius: {'999px' if r != '0px' else '0'}; font-weight: bold; }}
entry, spinbutton, combobox button {{ background: {base}; color: {tx}; border: 1px solid {bord}; border-radius: {r}; box-shadow: none; }}
entry:focus, spinbutton:focus {{ border-color: {A}; box-shadow: inset 0 0 0 1px {A}; }}
check:checked, radio:checked, switch:checked {{ background: {A}; border-color: {A}; color: {SA}; }}
scale highlight, progressbar progress, levelbar block.filled {{ background: {A}; border-color: {A}; }}
notebook > header {{ background: {melange(pan, fond, .5)}; }}
notebook > header tab:checked {{ box-shadow: inset 0 -2px {A}; color: {p['accent_texte']}; }}
.sidebar, placessidebar, stacksidebar {{ background: {melange(pan, fond, .4)}; }}
.sidebar row:selected, placessidebar row:selected {{ background: alpha({A},0.18); color: {p['accent_texte']}; }}
menu, .menu, popover, .context-menu {{ background: {pan}; color: {tx}; border: 1px solid alpha({A},0.35); }}
menuitem:hover, menu menuitem:hover {{ background: {A}; color: {SA}; }}
tooltip, tooltip.background {{ background: {pan}; color: {tx}; border: 1px solid alpha({A},0.4); }}
link, *:link {{ color: {p['accent_texte']}; }}
scrollbar slider {{ background: alpha({tx},0.28); }}
/* Écran de connexion */
#login_window, #restart_dialog, #shutdown_dialog {{ background: alpha({pan},0.88); border: 1px solid alpha({A},0.45); border-radius: {p['rayon']}; box-shadow: 0 0 60px alpha({A},0.18); padding: 18px; }}
#panel_window {{ background: alpha({pan},0.88); border-bottom: 1px solid alpha({A},0.35); color: {tx}; }}
#login_window #login_button {{ background: {A}; color: {SA}; border-radius: 999px; font-weight: bold; }}
""" + (IMIT.css_gtk3(p) if p.get("imitation") else "")


def css_couleurs(p):
    """Couleurs nommées de GTK 4 (champs, boutons, menus de base). Dans gtk.css pour les applis, et dans le style du bureau : lui ne relit pas gtk.css."""
    pan = p["panneau_plein"]; bord = couleur_pleine(p["bord"], pan); clair = p["clair"]; A = p["accent"]; encre = p.get("studio") and not p.get("glace")
    return f"""@define-color accent_color {p['texte'] if encre else p.get('accent_lien') or p['accent_texte']};
@define-color accent_bg_color {p['texte'] if encre else A};
@define-color accent_fg_color {p['fond'] if encre else p['sur_accent']};
@define-color window_bg_color {pan};
@define-color window_fg_color {p['texte']};
@define-color view_bg_color {p['carte'] if clair else melange(p['fond'], '#000000', .1)};
@define-color view_fg_color {p['texte']};
@define-color headerbar_bg_color {melange(pan, p['fond'], .5)};
@define-color headerbar_fg_color {p['texte']};
@define-color sidebar_bg_color {melange(pan, p['fond'], .4)};
@define-color card_bg_color {p['carte']};
@define-color card_fg_color {p['texte']};
@define-color popover_bg_color {pan};
@define-color popover_fg_color {p['texte']};
@define-color dialog_bg_color {pan};
@define-color dialog_fg_color {p['texte']};
@define-color borders {bord};
"""

def appliquer_systeme(cfg):
    """Un choix, partout : apps GTK3 / GTK4, Qt (via GTK), Firefox (suit GTK), terminal, fenêtres labwc, verrouillage, icônes."""
    p = palette(cfg); A = p["accent"]; conf = GLib.get_user_config_dir(); data = GLib.get_user_data_dir()
    clair = p["clair"]; dpi = int(96 * 1024 * float(cfg.get("taille_texte", 1.0)))
    anim = "true" if cfg.get("animations", True) else "false"
    curseur = int(cfg.get("curseur_taille", 24))
    police = "%s %d" % (p["police"], 10)
    icones = nom_icones(cfg)
    imit = p.get("imitation")
    cur_theme = (IMIT.curseur(imit) if imit else None) or "XIII-curseur"
    choix = {"fluent": "Fluent-cursors", "bibata": "Bibata-Modern-Classic" if not clair else "Bibata-Modern-Ice"}.get(cfg.get("curseur_style"))
    if choix and any(os.path.isdir(os.path.join(d, choix, "cursors")) for d in ("/usr/share/icons", os.path.expanduser("~/.local/share/icons"))): cur_theme = choix
    deco_gtk, deco_gnome = IMIT.disposition_gtk(imit)
    pan = p["panneau_plein"]; att = couleur_pleine(p["attenue"], pan); bord = couleur_pleine(p["bord"], pan)
    # GTK 3 : thème complet généré
    _ecrire(f"{data}/themes/XIII-perso/gtk-3.0/gtk.css", css_gtk3(p))
    _ecrire(f"{data}/themes/XIII-perso/index.theme", "[Desktop Entry]\nType=X-GNOME-Metatheme\nName=XIII-perso\nComment=Thème XIII généré\n\n[X-GNOME-Metatheme]\nGtkTheme=XIII-perso\n")
    for v in ("3.0", "4.0"):
        _ecrire(f"{conf}/gtk-{v}/settings.ini", f"""[Settings]
gtk-theme-name={'XIII-perso' if v == '3.0' else 'Adwaita'}
gtk-application-prefer-dark-theme={'0' if clair else '1'}
gtk-icon-theme-name={icones}
gtk-font-name={police}
gtk-cursor-theme-name={cur_theme}
gtk-cursor-theme-size={curseur}
gtk-xft-dpi={dpi}
gtk-enable-animations={anim}
gtk-sound-theme-name={"XIII-feutre" if cfg.get("sons_feutres") and os.path.isdir("/usr/share/sounds/XIII-feutre") else "XIII"}
gtk-enable-event-sounds={"true" if cfg.get("sons_systeme", True) else "false"}
gtk-decoration-layout={deco_gtk}
""")
    _ecrire(f"{conf}/gtk-3.0/gtk.css", "/* OS XIII : couleurs dans ~/.local/share/themes/XIII-perso */\n")
    # GTK 4 : couleurs nommées d'Adwaita + réglages de base
    _ecrire(f"{conf}/gtk-4.0/gtk.css", f"""/* OS XIII — thème « {NOMS_THEMES.get(p['theme'], p['theme'])} » (généré par Paramètres XIII) */
{css_couleurs(p)}""")
    # Qt 5 / 6 : suivent le thème GTK
    # terminal (foot)
    def h(c): return couleur_pleine(c, pan).lstrip("#")
    _ecrire(os.path.join(conf, "foot", "xiii-couleurs.ini"), f"""[colors]
background={h(p['fond'] if not p['clair'] else melange(p['fond'], '#000000', .82))}
foreground={h(p['texte'] if not p['clair'] else '#eeeeee')}
regular1={h('#e57373')}
regular2={h('#81c784')}
regular3={h(A)}
regular4={h('#4fc3f7')}
bright3={h(p['accent_survol'])}
selection-background={h(A)}
selection-foreground={h(p['sur_accent'])}
""")
    foot = os.path.join(conf, "foot", "foot.ini")
    try: ft = open(foot).read()
    except OSError: ft = "font=IBM Plex Mono:size=11\npad=10x8\n"
    ft0 = ft
    if "xiii-couleurs.ini" not in ft:
        ft = re.sub(r"\[colors\][^\[]*", "", ft).rstrip() + "\ninclude=%s\n" % os.path.join(conf, "foot", "xiii-couleurs.ini")
    if cfg.get("police_mono"): ft = re.sub(r"(?m)^font=[^:\n]*", "font=" + cfg["police_mono"], ft)
    if ft != ft0: _ecrire(foot, ft)
    # fenêtres (labwc) : thème XIII aux couleurs du thème, ou thème complet Façon Windows 11 / macOS
    titre_fond = melange(pan, p["fond"], .5)
    bw = {"aucune": 0, "fine": 1, "marquee": 3}.get(cfg.get("fen_bordure"), 1 if p['rayon'] != '0px' else 2)
    sa = {"aucune": 0, "legere": 10, "marquee": 28}.get(cfg.get("fen_ombres"), 0 if p['rayon'] == '0px' else 18)
    si = {"aucune": 0, "legere": 5, "marquee": 16}.get(cfg.get("fen_ombres"), 0 if p['rayon'] == '0px' else 10)
    bord_actif = A if cfg.get("fen_bordure_accent", True) and not p.get("studio") else bord
    if p.get("studio"):          # Studio : barre de titre fondue dans la fenêtre, encre au lieu du citron, ombre large et douce
        titre_fond = p["carte"]; bw = {"aucune": 0, "marquee": 2}.get(cfg.get("fen_bordure"), 1)
        sa = {"aucune": 0, "legere": 12, "marquee": 36}.get(cfg.get("fen_ombres"), 28); si = {"aucune": 0, "legere": 6, "marquee": 18}.get(cfg.get("fen_ombres"), 14)
    titre_actif = titre_fond          # projet actif : sa couleur teinte la barre de titre et le bord de la fenêtre active
    if cfg.get("fen_projet", True) and cfg.get("projet_actif"):
        from .projets import couleur
        cp = couleur(cfg["projet_actif"], cfg); titre_actif = melange(titre_fond, cp, .16 if p["clair"] else .24); bord_actif = cp if bw else bord_actif
    encre = p.get("studio") and not p.get("glace"); E = p["texte"] if encre else A; SE = p["fond"] if encre else p["sur_accent"]
    if imit:
        IMIT.ecrire_theme_labwc(imit, p, _ecrire)
        _ecrire(f"{conf}/labwc/themerc-override", "# Façon %s : tout est dans ~/.local/share/themes\n" % IMIT.NOMS[imit])
    else: _ecrire(f"{conf}/labwc/themerc-override", f"""window.active.border.color: {bord_actif}
window.inactive.border.color: {bord}
window.active.title.bg.color: {titre_actif}
window.inactive.title.bg.color: {titre_fond}
window.active.label.text.color: {p['texte'] if p.get('studio') else p['accent_texte']}
window.inactive.label.text.color: {att}
window.active.button.unpressed.image.color: {p['texte'] if p.get('studio') else p['accent_texte']}
window.inactive.button.unpressed.image.color: {att}
menu.items.bg.color: {pan}
menu.items.text.color: {p['texte']}
menu.items.active.bg.color: {E}
menu.items.active.text.color: {SE}
menu.border.color: {bord if p.get('studio') else A}
osd.bg.color: {pan}
osd.border.color: {bord if p.get('studio') else A}
osd.label.text.color: {p['texte']}
window.switcher.width: 600
border.width: {bw}
window.active.shadow.size: {sa}
window.inactive.shadow.size: {si}
window.active.shadow.color: {'#3c468240' if p.get('glace') and p['clair'] else ('#0000002e' if p.get('studio') else '#00000040') if p['clair'] else '#00000080'}
window.inactive.shadow.color: {('#00000018' if p.get('studio') else '#00000022') if p['clair'] else '#00000050'}
""")
    # coins arrondis et ombres : mêmes rayons que les panneaux XIII (rc.xml › theme)
    try:
        import xml.etree.ElementTree as ET
        rc = f"{conf}/labwc/rc.xml"; t = ET.parse(rc); r = t.getroot()
        th = r.find("theme")
        if th is None: th = ET.SubElement(r, "theme")
        rayon = int(re.sub(r"\D", "", p['rayon']) or 0)
        rl = IMIT.rc_labwc(imit)
        arr = cfg.get("fen_arrondi")
        for cle, val in (("name", rl["nom"]), ("cornerRadius", str(arr) if arr not in (None, "") else rl["rayon"] or str(min(12, rayon))),
                         ("dropShadows", "no" if (rayon == 0 and not cfg.get("fen_ombres")) or cfg.get("fen_ombres") == "aucune" or _leger() else "yes")):
            e = th.find(cle)
            if e is None: e = ET.SubElement(th, cle)
            e.text = val
        # boutons de fenêtre à gauche (macOS) ou à droite, titre centré ou non
        tb = th.find("titlebar")
        if tb is None: tb = ET.SubElement(th, "titlebar")
        lay = tb.find("layout")
        if lay is None: lay = ET.SubElement(tb, "layout")
        lay.text = rl["layout"]
        b = cfg.get("fen_boutons")                       # boutons de fenêtre : à droite / à gauche, avec ou sans « réduire »
        if b in ("droite", "gauche", "droite-sans", "gauche-sans"):
            bt = "close,iconify,max" if not b.endswith("sans") else "close,max"
            lay.text = bt + ":" if b.startswith("gauche") else "icon:" + ",".join(reversed(bt.split(",")))
        sh = tb.find("showTitle")
        if sh is None: sh = ET.SubElement(tb, "showTitle")
        sh.text = "yes"
        for f in th.findall("font"):
            if f.get("place") == "ActiveWindow":
                for k_, v_ in zip(("name", "size", "weight"), rl["police"]):
                    x = f.find(k_)
                    if x is None: x = ET.SubElement(f, k_)
                    x.text = v_
        t.write(rc, encoding="unicode", xml_declaration=True)
    except Exception:
        pass
    _ecrire(f"{conf}/swaylock/config", f"""image={image_verrou(cfg.get('verrou_fond', '/usr/share/xiii/wallpapers/xiii-connexion.png'), p)}
scaling=fill
indicator-radius=90
indicator-thickness=6
inside-color={h(pan)}cc
ring-color={A.lstrip('#')}ff
key-hl-color={p['accent_survol'].lstrip('#')}ff
line-color=00000000
text-color={h(p['texte'])}ff
inside-ver-color={h(pan)}cc
ring-ver-color={A.lstrip('#')}ff
inside-wrong-color={h(pan)}cc
ring-wrong-color=e98080ff
separator-color=00000000
font={p['police']}
show-failed-attempts
""")
    env = f"{conf}/labwc/environment"
    try:
        lignes = [l for l in open(env).read().splitlines() if not l.startswith(("XCURSOR_SIZE=", "XCURSOR_THEME=", "QT_QPA_PLATFORMTHEME=", "GTK_THEME="))]
    except OSError:
        lignes = ["XKB_DEFAULT_LAYOUT=fr"]
    lignes += [f"XCURSOR_THEME={cur_theme}", f"XCURSOR_SIZE={curseur}", "QT_QPA_PLATFORMTHEME=gtk3"]
    _ecrire(env, "\n".join(l for l in lignes if l) + "\n")
    try:
        subprocess.Popen(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", "prefer-light" if clair else "prefer-dark"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", "XIII-perso"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # réduire / agrandir / fermer dans toutes les applis qui dessinent leur propre barre de titre (GTK 4, Firefox, Thunderbird…)
        subprocess.Popen(["gsettings", "set", "org.gnome.desktop.wm.preferences", "button-layout", deco_gnome], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", cur_theme], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["gsettings", "set", "org.gnome.desktop.interface", "icon-theme", icones], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    reconfigurer_labwc()


def appliquer_connexion(cfg):
    """Écran de connexion (LightDM) et animation de démarrage (Plymouth) aux couleurs du thème — droits administrateur."""
    p = palette(cfg)
    r, g, b = (v / 255 for v in hex_rgb(p["fond"]))
    data = {"css": css_gtk3(p), "fond": cfg.get("connexion_image") or (fond_assorti(cfg) if fond_par_defaut(cfg.get("fond")) else cfg.get("fond")),
            "rgb": [round(r, 3), round(g, 3), round(b, 3)], "police": p["police"],
            "flou": bool(cfg.get("connexion_flou")), "position": cfg.get("connexion_position", "centre"), "horloge": cfg.get("connexion_horloge", "%H:%M  ·  %a %d %b")}
    av = cfg.get("connexion_avatar")
    if av and os.path.exists(av):
        import pwd
        data["avatar"] = {"user": pwd.getpwuid(os.getuid()).pw_name, "image": av}
    import json, tempfile
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(data, f); f.close()
    return subprocess.run(["pkexec", "/usr/local/bin/xiii-theme-systeme", f.name]).returncode == 0


def reconfigurer_labwc():
    if os.environ.get("LABWC_PID") or os.environ.get("WAYLAND_DISPLAY"):
        try:
            subprocess.Popen(["labwc", "--reconfigure"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass
