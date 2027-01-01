# OS XIII — thèmes (Sombre, Clair, Sobre), couleur d'accent, CSS du bureau et des Paramètres,
# application du thème au reste du système (GTK3/4, fenêtres labwc, verrouillage).
# Application développée par Matthieu Lamotte.
import os, subprocess, re
from gi.repository import GLib, Gdk, GdkPixbuf
from . import glace as GLACE, imitation as IMIT
from .palettes import (ACCENTS, DEPARTS, LUCIDE, NOMS_THEMES, SKINS, THEMES, _ACC_FOND, _leger, accent_du_fond, contraste, hex_rgb, imitation, jour, lisible, lum, melange,
    palette, rgb_hex, rgba, skin_perso, sur_accent, theme_effectif)
from .styles import (couleur_pleine, css_commun, css_couleurs, css_densite, css_gtk3, css_parametres, css_prod, css_shell, css_studio, css_studio_parametres, effets,
    limiter, nuit, unifier)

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
              "glace": "/usr/share/xiii/wallpapers/xiii-glace-clair.jpg", "glacenuit": "/usr/share/xiii/wallpapers/xiii-glace-nuit.jpg",
              "relief": "/usr/share/xiii/wallpapers/xiii-relief-clair.jpg", "reliefnuit": "/usr/share/xiii/wallpapers/xiii-relief-nuit.jpg"}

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
    if t in FONDS_XIII and (cfg.get("accent", "#f0b378").lower() == "#f0b378" or t.startswith(("glace", "relief"))):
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
    encre = p.get("studio") and not p.get("couleur_forte"); E = p["texte"] if encre else A; SE = p["fond"] if encre else p["sur_accent"]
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
