# OS XIII — thème Relief : le neumorphisme (jour, nuit, auto). Couche de style posée après celle du Studio : la disposition ne change pas.
# Tout est taillé dans la même matière, éclairée d'en haut à gauche : ce qui se touche ressort, ce qui se remplit ou qui est choisi s'enfonce.
# La nuit suit la vidéo de tableau de bord de Matthieu : graphite, boutons orange qui luisent, lueur chaude en bas de la fenêtre.
# Une ombre seule ne suffit jamais à reconnaître un bouton : un filet, la couleur ou le texte le disent aussi.
# Application développée par Matthieu Lamotte.

JOUR = dict(fond="#e6e5e2", panneau="#e6e5e2", carte="#e6e5e2", carte2="#dddbd7", texte="#1f1e1c", attenue="#56534e", bord="rgba(80,72,60,0.16)",
            acc=None, r=18, plat=True, clair=True, police="Inter", studio=True, relief=True, acc_defaut="#b8420a", encre="#1f1e1c")
NUIT = dict(fond="#141314", panneau="#1a191a", carte="#211f20", carte2="#2a2829", texte="#f4f1ee", attenue="#b3aca6", bord="rgba(255,255,255,0.09)",
            acc=None, r=18, plat=True, police="Inter", studio=True, relief=True, acc_defaut="#ff6a1f", encre="#f4f1ee")


def css(p):
    if not p.get("relief"): return ""
    c = p["clair"]; A = p["accent"]; SA = p["sur_accent"]; T = p["texte"]; B = p["bord"]
    O, H = ("rgba(128,118,104,%s)", "rgba(255,255,255,%s)") if c else ("rgba(0,0,0,%s)", "rgba(255,255,255,%s)")          # l'ombre, et la lumière
    o = lambda a, b: O % (a if c else b); h = lambda a, b: H % (a if c else b)
    grand = f"6px 6px 14px {o('.34', '.55')}, -5px -5px 12px {h('.85', '.035')}, inset 1px 1px 0 {h('.70', '.06')}"
    petit = f"3px 3px 7px {o('.34', '.50')}, -3px -3px 6px {h('.90', '.045')}, inset 1px 1px 0 {h('.60', '.07')}"
    creux = f"inset 2px 2px 5px {o('.36', '.60')}, inset -2px -2px 5px {h('.90', '.045')}"
    face = p["fond"] if c else f"linear-gradient(155deg, #2b292a, #1c1a1b)"          # la matière : unie le jour, graphite la nuit
    touche = p["fond"] if c else "linear-gradient(155deg, #353233, #252324)"
    fort = f"linear-gradient(155deg, {p['accent_haut']}, {p['accent_bas']})"
    lueur = f"0 0 16px alpha({A}, .45), " if not c else ""
    nappe = "none" if c else f"radial-gradient(circle at 86% 108%, alpha({A}, .20), alpha({A}, .05) 42%, transparent 66%)"
    mouv = "" if p["anim"] == "none" else "button, row, switch, .tuile-mode, .carte-kanban, .reglage { transition: background 140ms ease, box-shadow 140ms ease, color 140ms ease; }"
    return f"""
/* ---------------------------------------------------------------- Relief */
window, window.parametres, .fond-appli, .vue-mode {{ background-image: {nappe}; }}
.nav, .volet > .nav, headerbar, .prod-nav, .rail-prod {{ background: transparent; }}
headerbar {{ border-bottom: 1px solid {B}; box-shadow: none; }}
/* ce qui se lit : posé sur la matière */
.carte, .notif, .tuile-mode, .hero-prod, .carte-kanban, .studio-bloc, .reglage, .widget, .carte-style, .volet-tete, .w-carte, .groupe-studio, .pile-notif, .hero, .prod-pied-carte {{
  background: {face}; border: 1px solid {B}; border-radius: 18px; box-shadow: {grand}; }}
.panneau, .toast, popover > contents {{ background: {p['panneau_plein']}; border: 1px solid {B}; border-radius: 22px; }}
.panneau {{ box-shadow: inset 1px 1px 0 {h('.80', '.08')}; }}          /* pas d'ombre portée : la fenêtre du panneau a sa taille exacte, elle serait coupée aux coins */
.volet {{ background: transparent; border: none; }}
.volet .reglage, .groupe-studio > .reglage, .pile-notif > .notif, .w-carte .w-ligne, .carte .carte, .carte .reglage {{ box-shadow: none; }}
.groupe-studio > .reglage, .pile-notif > .notif, .carte .reglage {{ background: transparent; border: none; border-radius: 0; }}
.groupe-studio > .reglage + .reglage, .pile-notif > .notif + .notif {{ border-top: 1px solid {B}; }}
.groupe-studio > .reglage:first-child {{ border-top-left-radius: 17px; border-top-right-radius: 17px; }} .groupe-studio > .reglage:last-child {{ border-bottom-left-radius: 17px; border-bottom-right-radius: 17px; }}
.tuile-mode:hover, .carte-kanban:hover, button.reglage:hover, .carte-style:hover {{ border-color: alpha({A}, .55); }}
.groupe-studio > button.reglage:hover {{ background: alpha({T}, .04); }}
.carte-style.choisi {{ border: 2px solid {A}; box-shadow: {creux}; }}
/* ce qui se touche : ressort, puis s'enfonce sous le doigt */
button.fantome, menubutton.fantome > button, dropdown > button, button.tuile, .pastille-action {{ background: {touche}; border: 1px solid {B}; box-shadow: {petit}; }}
button.fantome:hover, dropdown > button:hover, button.tuile:hover {{ background: {touche}; border-color: alpha({A}, .55); }}
button.fantome:active, button.fantome:checked, dropdown > button:active, button.tuile:active {{ box-shadow: {creux}; }}
button.pilule, menubutton.pilule > button, .prod-logo {{ background: {fort}; color: {SA}; border: 1px solid alpha({A}, .6); box-shadow: {lueur}{petit}; }}
button.pilule label, button.pilule image, menubutton.pilule > button label {{ color: {SA}; }}
button.pilule:hover, menubutton.pilule > button:hover {{ background: {p['accent_haut']}; }}
button.pilule:active {{ box-shadow: inset 2px 2px 6px rgba(0,0,0,.35); }}
button.pilule:disabled, .prod-logo, button.fantome:disabled {{ box-shadow: none; }}
columnview, listview, gridview, columnview > header, columnview > header > button, treeview.view, .view:not(textview) {{ background: transparent; box-shadow: none; }}
window .vue-choix button, window button.onglet:not(.actif), button.ligne:not(.sel), button.nav-item:not(.sel) {{ background-image: none;  border-color: transparent; box-shadow: none; }}
button.toggle:not(.pilule):not(.w-puce):not(.plat), button.plat.toggle {{ background: {touche}; border: 1px solid {B}; box-shadow: {petit}; }} button.toggle:checked:not(.w-puce) {{ background: {p['carte2']}; box-shadow: {creux}; color: {p['accent_lien']}; }}
/* ce qui se remplit : creusé */
entry, spinbutton, .champ, .recherche, textview.w-saisie, .w-saisie {{ background: {p['carte2']}; border: 1px solid {B}; box-shadow: {creux}; }}
.w-saisie textview, .w-saisie text {{ background: transparent; }}
entry, spinbutton, dropdown > button, .champ {{ border-radius: 12px; }} .recherche {{ border-radius: 999px; }}
entry:focus-within, .recherche:focus-within {{ border-color: {p['accent_lien']}; outline: none; }}
.colonne-kanban, .ligne-curseur, .w-tuile, .w-outil, .w-jour, .w-note, .w-console, .w-bus, .barre-ensemble {{ background: {p['carte2']}; border: 1px solid {B}; box-shadow: {creux}; }}
.w-ligne {{ background: transparent; border: 1px solid transparent; }}
switch {{ background: {p['carte2']}; border: 1px solid alpha({T}, .30); border-radius: 999px; box-shadow: {creux}; }} switch:checked {{ background: {fort}; border-color: {A}; }}
switch slider {{ box-shadow: 1px 1px 3px rgba(0,0,0,.35); }}
checkbutton check, checkbutton radio {{ background: {p['carte2']}; border: 1px solid alpha({T}, .38); box-shadow: {creux}; }}
checkbutton check:checked, checkbutton radio:checked, .w-carte checkbutton check:checked {{ background: {fort}; border-color: {A}; color: {SA}; }}
progressbar trough, scale trough, levelbar trough {{ background: {p['carte2']}; box-shadow: {creux}; border-radius: 999px; }}
progressbar progress, scale highlight, progressbar.w-progres progress {{ background: {fort}; }}
scale slider {{ background: {touche}; border: 1px solid alpha({T}, .25); box-shadow: {petit}; }}
/* ce qui est choisi : enfoncé, avec la couleur pour le dire */
button.ligne.sel, button.nav-item.sel, .rail-btn.actif, .prod-item.actif, .volet .onglet.actif, .ligne-tab.choisi, .lanceur-liste row:selected {{ background: {p['carte2']}; border-radius: 12px; box-shadow: {creux}; }}
button.nav-item.sel image, button.nav-item.sel label, .prod-item.actif image, .rail-btn.actif image {{ color: {p['accent_lien']}; }}
.onglet-haut.actif {{ background: {touche}; box-shadow: {petit}; }} .onglet-haut.actif label {{ color: {p['accent_lien']}; }}
.w-puce:checked {{ background: {fort}; border-color: transparent; }} .w-cran.plein {{ background: {A}; }} .w-jour.aujourdhui {{ border-color: {A}; }}
.badge, .badge-nb, .compteur, .prod-compte.compteur, .pastille-nom {{ background: {fort}; color: {SA}; }} .badge-nb label, .compteur label, .pastille-nom label {{ color: {SA}; }}
.avatar, .prod-avatar {{ background: {fort}; border: none; border-radius: 999px; color: {SA}; }} .avatar label, .prod-avatar label {{ color: {SA}; }}
button:focus-visible, checkbutton:focus-visible, switch:focus-visible, dropdown:focus-visible, scale:focus-visible, row:focus-visible, flowboxchild:focus-visible, .w-carte button:focus-visible, .prod-nav button:focus-visible {{ outline: 2px solid {p['accent_lien']}; outline-offset: 2px; }}
/* centre de contrôle */
button.tuile {{ border-radius: 18px; }} button.tuile.on {{ background: {p['carte2']}; border: 1px solid alpha({A}, .6); box-shadow: {creux}; }}
.tuile-rond {{ background: {p['carte2']}; }} button.tuile.on .tuile-rond {{ background: {fort}; }}
/* recherche */
.lanceur, .lanceur-apercu {{ border-radius: 24px; }} .lanceur-champ, .lanceur-spotlight .lanceur-champ, .lanceur-champ:focus-within {{ background: transparent; border: none; box-shadow: none; }}
.alttab-carte.alttab-sel {{ background: {p['carte2']}; border-color: {A}; box-shadow: {creux}; }} .tuile-fenetre.actif, .vue-active {{ border-color: {A}; }}
window .vue-choix {{ background: {p['carte2']}; border-radius: 999px; box-shadow: {creux}; padding: 3px; }} window .vue-choix button:not(.actif) {{ background-color: transparent; }} window .vue-choix button.actif {{ background: {touche}; box-shadow: {petit}; color: {p['accent_lien']}; }}
window .bt-liste row:selected .bt-ligne {{ background: {p['carte2']}; box-shadow: {creux}; }}
/* barres */
.haut, .barre {{ background: {p['panneau_plein']}; box-shadow: none; }} .barre {{ border-top: 1px solid {h('.90', '.08')}; }}
.barre-flottante .barre, .barre-dock .barre, .barre-pilule .barre {{ border-radius: 20px; border: 1px solid {B}; }}
.barre-droite, .haut-secteur {{ background: transparent; border: none; }}
button.tb:hover, button.hb:hover {{ background: alpha({T}, .06); }} button.tb.actif, button.tb.ouvert, button.hb.ouvert {{ background: {p['carte2']}; box-shadow: {creux}; }}
.tb-ind.actif {{ background: {A}; }}
.osd-boite, .ile {{ background: {p['panneau_plein']}; border: 1px solid {B}; }} .osd-echelle highlight {{ background: {fort}; }}
{mouv}"""
