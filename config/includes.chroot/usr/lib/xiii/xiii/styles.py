# OS XIII — feuilles de style GTK 4 et GTK 3 écrites à partir d'une palette : bureau, Paramètres, applications, mode Production, couches Studio et Glace.
# theme.py reprend tout ce qui est ici.
# Application développée par Matthieu Lamotte.
import re
from . import glace as GLACE, relief as RELIEF, imitation as IMIT
from .palettes import NOMS_THEMES, contraste, hex_rgb, lisible, lum, melange, palette, rgb_hex, rgba, sur_accent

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
.alttab-carte {{ border-radius: 10px; }}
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
.alttab {{ padding: 12px; border-radius: 18px; }}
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
.alttab-carte {{ padding: 7px 8px; border-radius: 10px; border: 2px solid transparent; }}
.alttab-vide {{ border-radius: 12px; background: alpha({p['texte']},0.05); border: 1px dashed alpha({p['texte']},0.12); padding: 4px; }}
.alttab-carte.alttab-sel {{ background: alpha({p['accent']},0.18); border-color: {p['accent']}; }}
.alttab-liste {{ padding: 6px; }} .alttab-ligne {{ padding: 5px 10px; border-radius: 8px; }}
.alttab-appli {{ padding: 8px 6px; }}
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
""" + __import__("xiii.barre_tournage", fromlist=["CSS"]).CSS.format(rouge="#e5534b", acc=p["accent_texte"]) + (IMIT.css_shell(p, cfg) if p.get("imitation") else "") + css_prod(p) + css_studio(p) + GLACE.css(p) + RELIEF.css(p)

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
""" + (IMIT.css_commun_imitation(p) + IMIT.css_parametres(p) if p.get("imitation") else "") + css_studio(p) + css_studio_parametres(p) + GLACE.css(p) + RELIEF.css(p) + css_densite(p)

def unifier(css, p):
    """Une seule famille de titres et une seule à chasse fixe dans toutes les applications, celles du thème ; rien sous 11 px."""
    css = re.sub(r"""["']IBM Plex Mono["']""", '"%s"' % p["mono"], css)
    if p.get("studio"): css = re.sub(r"""["']Space Grotesk["']""", '"%s"' % p["police"], css)
    # « @accent_bg_color » écrit en clair : dans une fenêtre sur fond noir, GTK prendrait la couleur du bureau clair (gtk.css passe avant)
    C = dict(re.findall(r"@define-color (\w+) ([^;]+);", css_couleurs(p))); css = re.sub(r"(?<!define-color )@(\w+)", lambda m: C.get(m.group(1), m.group(0)), css)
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
    pan = p["panneau_plein"]; bord = couleur_pleine(p["bord"], pan); clair = p["clair"]; A = p["accent"]; encre = p.get("studio") and not p.get("couleur_forte")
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
